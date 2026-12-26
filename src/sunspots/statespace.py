"""A small state space model: a wave whose height and phase drift, seen through noise.

The square root of the sunspot number is a constant plus one or two damped rotations with random kicks (a second one
runs twice as fast and makes the rise steeper than the fall). A Kalman filter gives the likelihood, the parameters are
fitted by maximum likelihood on the past only. One value per half-year is used, counted back from the origin.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from scipy.optimize import minimize

STEP = 6  # months between the values that the filter sees
REFIT = 120  # months after which the parameters are estimated again


def _matrices(theta: np.ndarray, harmonics: int) -> tuple[np.ndarray, np.ndarray, np.ndarray, float]:
    """Transition, noise of the state, observation, noise of the observation. theta is unconstrained."""
    period = 14 + 16 / (1 + np.exp(-theta[0]))  # 7 to 15 years in half-years
    size = 1 + 2 * harmonics
    t, q, z = np.eye(size), np.zeros((size, size)), np.zeros(size)
    z[0] = 1.0
    for j in range(harmonics):
        rho = 1 / (1 + np.exp(-theta[1 + 2 * j]))
        angle = 2 * np.pi * (j + 1) / period
        i = 1 + 2 * j
        t[i : i + 2, i : i + 2] = rho * np.array([[np.cos(angle), np.sin(angle)], [-np.sin(angle), np.cos(angle)]])
        q[i, i] = q[i + 1, i + 1] = np.exp(theta[2 + 2 * j])
        z[i] = 1.0
    return t, q, z, float(np.exp(theta[-1]))


def kalman(y: np.ndarray, theta: np.ndarray, harmonics: int) -> tuple[float, np.ndarray, np.ndarray]:
    """Log-likelihood, state and its covariance after the last value."""
    t, q, z, r = _matrices(theta, harmonics)
    a, p = np.zeros(len(z)), np.eye(len(z)) * 50.0
    a[0] = 8.0
    total = 0.0
    for value in y:
        a = t @ a
        p = t @ p @ t.T + q
        pz = p @ z
        s = float(z @ pz) + r
        v = value - float(z @ a)
        total -= 0.5 * (np.log(2 * np.pi * s) + v * v / s)
        a = a + pz * (v / s)
        p = p - np.outer(pz, pz) / s
    return total, a, p


def fit(y: np.ndarray, harmonics: int, start: np.ndarray | None = None) -> np.ndarray:
    first = [0.0] + [3.0, -1.0] + [2.0, -2.5] * (harmonics - 1) + [-3.0]
    start = np.array(first) if start is None else start
    bounds = [(-4, 4)] + [(-2, 7), (-9, 3)] * harmonics + [(-9, 2)]
    return minimize(lambda th: -kalman(y, th, harmonics)[0], start, method="L-BFGS-B", bounds=bounds).x


@dataclass
class StochasticCycle:
    """Callable forecast. The parameters are kept for `REFIT` months, always estimated on earlier data."""

    harmonics: int = 1
    _known: dict[tuple[int, float], np.ndarray] = field(default_factory=dict, repr=False)

    def parameters(self, past: np.ndarray) -> np.ndarray:
        n = len(past) // REFIT * REFIT if len(past) >= 5 * REFIT else len(past)
        key = (n, float(past[:n].sum()))
        if key not in self._known:
            self._known[key] = fit(np.sqrt(past[:n][::-1][::STEP][::-1]), self.harmonics)
        return self._known[key]

    def __call__(self, past: np.ndarray, horizon: int) -> np.ndarray:
        theta = self.parameters(past)
        y = np.sqrt(past[::-1][::STEP][::-1])
        a = kalman(y, theta, self.harmonics)[1]
        t, _, z, _ = _matrices(theta, self.harmonics)
        knots = [y[-1]]
        for _ in range(-(-horizon // STEP)):
            a = t @ a
            knots.append(float(z @ a))
        months = np.arange(1, horizon + 1)
        return np.maximum(np.interp(months, np.arange(len(knots)) * STEP, knots), 0.0) ** 2
