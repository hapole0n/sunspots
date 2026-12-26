"""Forecasts of the smoothed sunspot number, simple ones first.

Every function gets the values up to the origin and returns the next `horizon` months. Nothing else goes in, so a
forecast cannot use the future. Minima are the ones that were confirmed by then (see `cycles`).
"""

from __future__ import annotations

from collections.abc import Callable

import numpy as np

from . import statespace
from .cycles import turning_points

Forecast = Callable[[np.ndarray, int], np.ndarray]
Minima = Callable[[np.ndarray], list[int]]
MEAN_CYCLE = 132  # months, used only while fewer than two minima are known


def persistence(past: np.ndarray, horizon: int) -> np.ndarray:
    """Nothing changes."""
    return np.full(horizon, past[-1])


def average(past: np.ndarray, horizon: int) -> np.ndarray:
    """Mean of everything so far."""
    return np.full(horizon, past.mean())


def minima(past: np.ndarray) -> list[int]:
    """Positions of the minima that are certain at the end of `past`."""
    return [t.position for t in turning_points(past) if t.kind == "minimum"]


def last_cycle(past: np.ndarray, horizon: int, find: Minima = minima) -> np.ndarray:
    """The previous cycle again, laid so that the minima agree."""
    m = find(past)
    shift = m[-1] - m[-2] if len(m) > 1 else MEAN_CYCLE
    target = np.arange(len(past), len(past) + horizon) - shift
    while target[-1] >= len(past):
        target = np.where(target >= len(past), target - shift, target)
    return past[target]


def _after_minima(past: np.ndarray, horizon: int, find: Minima = minima) -> tuple[np.ndarray, int]:
    """What followed each earlier minimum (rows, missing months are NaN) and the months since the last one."""
    m = find(past)
    phase = len(past) - 1 - m[-1]
    rows = np.full((len(m) - 1, phase + horizon + 1), np.nan)
    for row, start in zip(rows, m[:-1], strict=True):
        part = past[start : start + len(row)]
        row[: len(part)] = part
    return rows, phase


def mean_cycle(past: np.ndarray, horizon: int, find: Minima = minima) -> np.ndarray:
    """Mean of what followed the earlier minima at the same distance from the minimum."""
    rows, phase = _after_minima(past, horizon, find)
    return np.nanmean(rows[:, phase + 1 :], axis=0)


def mcnish_lincoln(past: np.ndarray, horizon: int, find: Minima = minima) -> np.ndarray:
    """Mean cycle plus the present departure from it, weakened by a regression over the earlier cycles (1949)."""
    rows, phase = _after_minima(past, horizon, find)
    mean = np.nanmean(rows, axis=0)
    away = rows - mean
    now = away[:, [phase]]
    use = np.isfinite(away[:, phase + 1 :]) & np.isfinite(now)
    top = np.where(use, away[:, phase + 1 :] * now, 0.0).sum(0)
    bottom = np.where(use, now**2, 0.0).sum(0)
    slope = np.divide(top, bottom, out=np.zeros(horizon), where=(bottom > 0) & (use.sum(0) > 2))
    return np.maximum(mean[phase + 1 :] + slope * (past[-1] - mean[phase]), 0.0)


def autoregression(depth: int, step: int = 6) -> Forecast:
    """Linear regression of the value h months later on the present value and on values `step` months apart."""
    lags = np.arange(0, depth + 1, step)

    def forecast(past: np.ndarray, horizon: int) -> np.ndarray:
        rows = np.arange(depth, len(past) - horizon)
        x = np.column_stack([np.ones(len(rows)), past[rows[:, None] - lags]])
        y = past[rows[:, None] + np.arange(1, horizon + 1)]
        coefficients = np.linalg.lstsq(x, y, rcond=None)[0]
        return np.maximum(np.concatenate([[1.0], past[len(past) - 1 - lags]]) @ coefficients, 0.0)

    return forecast


SIMPLE: dict[str, Forecast] = {
    "persistence": persistence,
    "average": average,
    "last_cycle": last_cycle,
    "mean_cycle": mean_cycle,
}

FITTED: dict[str, Forecast] = {
    "mcnish_lincoln": mcnish_lincoln,
    "autoregression_24": autoregression(24),
    "autoregression_60": autoregression(60),
    "autoregression_132": autoregression(132),
    "state_space_1": statespace.StochasticCycle(harmonics=1),
    "state_space_2": statespace.StochasticCycle(harmonics=2),
}

ALL = SIMPLE | FITTED

TITLES = {
    "persistence": "Nothing changes",
    "average": "Mean of all months so far",
    "last_cycle": "Last cycle again",
    "mean_cycle": "Mean cycle",
    "mcnish_lincoln": "Mean cycle, corrected (McNish-Lincoln)",
    "autoregression_24": "Autoregression, 2 years",
    "autoregression_60": "Autoregression, 5 years",
    "autoregression_132": "Autoregression, 11 years",
    "state_space_1": "State space, one wave",
    "state_space_2": "State space, two waves",
}
