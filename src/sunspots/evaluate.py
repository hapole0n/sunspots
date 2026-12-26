"""Rolling origin: go back to a month, forecast five years, compare, move on.

The methods are compared on the development part, which ends with cycle 18. The test part begins with cycle 19 in
April 1954. No forecast of the development part reaches into the test part.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .data import Series, month_index, silso_cycles
from .models import ALL, Forecast

HORIZON = 60
EVERY = 3  # months between origins
FIRST = month_index("1850-01")
TEST = month_index("1954-04")


@dataclass(frozen=True)
class Part:
    """Forecast errors (forecast minus truth): one row per origin, one column per month ahead."""

    origins: np.ndarray
    cycle: np.ndarray
    errors: dict[str, np.ndarray]

    def mae(self, name: str, months: int | slice = slice(None)) -> float:
        e = np.abs(self.errors[name])
        return float(e[:, months - 1].mean() if isinstance(months, int) else e[:, months].mean())


def origins(series: Series, part: str) -> np.ndarray:
    if part == "development":
        return np.arange(FIRST, TEST - HORIZON, EVERY)
    return np.arange(TEST, series.last - HORIZON + 1, EVERY)


def run(series: Series, part: str, methods: dict[str, Forecast] | None = None) -> Part:
    methods = ALL if methods is None else methods
    when = origins(series, part)
    errors = {name: np.empty((len(when), HORIZON)) for name in methods}
    for i, origin in enumerate(when):
        k = origin - series.start + 1
        past, future = series.values[:k].copy(), series.values[k : k + HORIZON]
        for name, method in methods.items():
            errors[name][i] = method(past, HORIZON) - future
    starts = np.array([c.minimum for c in silso_cycles()])
    return Part(when, np.searchsorted(starts, when, side="right"), errors)


def by_cycle(part: Part, name: str, against: str | None = None) -> dict[int, float]:
    """Mean absolute error in each cycle, or the difference to another method."""
    e = np.abs(part.errors[name]).mean(1)
    if against:
        e = e - np.abs(part.errors[against]).mean(1)
    return {int(c): float(e[part.cycle == c].mean()) for c in np.unique(part.cycle)}


def interval(part: Part, name: str, against: str | None = None, months=slice(None), draws=5000, seed=1749) -> dict:
    """95% interval from drawing whole cycles again. Neighbouring origins share their targets, cycles hardly do."""
    e = np.abs(part.errors[name][:, months])
    if against:
        e = e - np.abs(part.errors[against][:, months])
    e = e.reshape(len(e), -1).mean(1)
    groups = [e[part.cycle == c] for c in np.unique(part.cycle)]
    total, count = np.array([g.sum() for g in groups]), np.array([len(g) for g in groups])
    pick = np.random.default_rng(seed).integers(0, len(groups), (draws, len(groups)))
    means = total[pick].sum(1) / count[pick].sum(1)
    low, high = np.quantile(means, [0.025, 0.975])
    return {"value": float(e.mean()), "low": float(low), "high": float(high)}


def band(part: Part, name: str, coverage: float = 0.8) -> np.ndarray:
    """Quantiles of truth minus forecast for each month ahead, shape (2, HORIZON)."""
    tail = (1 - coverage) / 2
    return np.quantile(-part.errors[name], [tail, 1 - tail], axis=0)


def covered(part: Part, name: str, limits: np.ndarray) -> np.ndarray:
    """Share of the origins, for each month ahead, where the truth lay inside the band."""
    miss = -part.errors[name]
    return ((miss >= limits[0]) & (miss <= limits[1])).mean(0)
