"""Finding the solar cycles in the smoothed series, and what can be said about them.

The search walks along the series once and never looks ahead: a minimum counts as found in the month in which the
series has risen far enough above it. That month (`confirmed`) is what a forecast is allowed to know.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .data import Series

RISE = 1.6  # a turning point needs a move of this size on the scale of sqrt(SN) ...
SPACING = 30  # ... and must be this many months after the previous turning point


@dataclass(frozen=True)
class Turn:
    """A minimum or a maximum. All fields are positions in the series, not dates."""

    kind: str
    position: int
    confirmed: int


def turning_points(values: np.ndarray, rise: float = RISE, spacing: int = SPACING) -> list[Turn]:
    """Alternating minima and maxima. The square root makes weak and strong cycles comparable.

    When neighbouring months have the same value, the middle one is taken. That matters for the ten months
    without a single spot in 1810.
    """
    x = np.sqrt(np.maximum(values, 0.0))
    turns: list[Turn] = []
    kind, best = _first_direction(x, rise)
    for i in range(best, len(x)):
        if x[i] < x[best] if kind == "minimum" else x[i] > x[best]:
            best = i
        far = abs(x[i] - x[best]) > rise
        late = not turns or best - turns[-1].position >= spacing
        if far and late:
            flat = best
            while x[flat + 1] == x[best]:
                flat += 1
            turns.append(Turn(kind, (best + flat) // 2, i))
            part = x[flat : i + 1]
            kind = "maximum" if kind == "minimum" else "minimum"
            best = flat + int(part.argmax() if kind == "maximum" else part.argmin())
    return turns


def _first_direction(x: np.ndarray, rise: float) -> tuple[str, int]:
    """Whether the series begins on the way up or down, and the month from which the search starts."""
    low = high = 0
    for i in range(len(x)):
        low, high = (i if x[i] < x[low] else low), (i if x[i] > x[high] else high)
        if x[i] - x[low] > rise:
            return "maximum", i
        if x[high] - x[i] > rise:
            return "minimum", i
    return "minimum", len(x)


@dataclass(frozen=True)
class CycleStats:
    """One cycle from its minimum to the month before the next one. The last cycle has no length yet."""

    number: int
    minimum: int
    maximum: int
    amplitude: float
    rise: int
    length: int | None
    mean: float


def describe(series: Series, first_number: int = 1) -> list[CycleStats]:
    """Cycles found in the series. The first complete minimum (1755) starts cycle 1."""
    turns = turning_points(series.values)
    minima = [t.position for t in turns if t.kind == "minimum"]
    maxima = [t.position for t in turns if t.kind == "maximum"]
    out = []
    for i, a in enumerate(minima):
        b = minima[i + 1] if i + 1 < len(minima) else None
        tops = [m for m in maxima if m > a and (b is None or m < b)]
        if not tops:
            continue
        part = series.values[a:b]
        out.append(
            CycleStats(
                first_number + i,
                series.start + a,
                series.start + tops[0],
                float(series.values[tops[0]]),
                tops[0] - a,
                None if b is None else b - a,
                float(part.mean()),
            )
        )
    return out


def correlation(x: np.ndarray, y: np.ndarray, draws: int = 10000, seed: int = 1749) -> dict:
    """Pearson's r with a 95% bootstrap interval over the cycles and a permutation p value (two-sided)."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    rng = np.random.default_rng(seed)

    def r(a: np.ndarray, b: np.ndarray) -> np.ndarray:
        a, b = a - a.mean(-1, keepdims=True), b - b.mean(-1, keepdims=True)
        return (a * b).sum(-1) / np.sqrt((a**2).sum(-1) * (b**2).sum(-1))

    pick = rng.integers(0, len(x), (draws, len(x)))
    with np.errstate(invalid="ignore"):
        boot = r(x[pick], y[pick])
    shuffled = r(np.broadcast_to(x, (draws, len(x))), rng.permuted(np.tile(y, (draws, 1)), axis=1))
    value = float(r(x, y))
    return {
        "n": len(x),
        "r": value,
        "low": float(np.nanquantile(boot, 0.025)),
        "high": float(np.nanquantile(boot, 0.975)),
        "p": float((1 + (np.abs(shuffled) >= abs(value) - 1e-12).sum()) / (draws + 1)),
    }
