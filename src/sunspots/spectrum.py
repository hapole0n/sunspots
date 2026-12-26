"""Periodogram of the yearly values and its significance against red noise.

The published series is a 13-month running mean, so neighbouring months share most of their days. One value a year
(July, which covers about January to December) has almost no overlap, and a first-order autoregression, the usual
model of red noise, can be fitted to it.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .data import Series

PAD = 8  # zero padding: a smoother curve, the resolution stays 1 / length


def yearly(series: Series) -> tuple[np.ndarray, np.ndarray]:
    """Years and the smoothed value of July."""
    first = (6 - series.start) % 12
    values = series.values[first::12]
    return (series.start + first) // 12 + np.arange(len(values)), values


def periodogram(x: np.ndarray, pad: int = PAD) -> tuple[np.ndarray, np.ndarray]:
    """Frequency in 1/year (without zero) and power, scaled so that white noise of variance 1 has power 1 on average."""
    x = np.asarray(x, float)
    x = x - x.mean(-1, keepdims=True)
    n = x.shape[-1]
    power = np.abs(np.fft.rfft(x, n * pad)) ** 2 / n
    return np.fft.rfftfreq(n * pad)[1:], power[..., 1:]


def lag_one(x: np.ndarray) -> np.ndarray:
    x = x - x.mean(-1, keepdims=True)
    return (x[..., 1:] * x[..., :-1]).sum(-1) / (x**2).sum(-1)


def red_spectrum(f: np.ndarray, phi: np.ndarray, variance: np.ndarray) -> np.ndarray:
    """Expected power of a first-order autoregression."""
    phi, variance = np.asarray(phi)[..., None], np.asarray(variance)[..., None]
    return variance * (1 - phi**2) / (1 + phi**2 - 2 * phi * np.cos(2 * np.pi * f))


@dataclass(frozen=True)
class Peak:
    period: float
    ratio: float  # power divided by the red noise expected at this frequency
    p: float  # chance that red noise has a peak that high anywhere in the searched range


@dataclass(frozen=True)
class Spectrum:
    frequency: np.ndarray
    power: np.ndarray
    red: np.ndarray
    level95: float  # ratio that red noise exceeds anywhere in 5% of the simulations
    phi: float
    peaks: tuple[Peak, ...]


def analyse(
    x: np.ndarray, draws: int = 4000, seed: int = 1749, periods: tuple[float, float] = (2.5, 140), top: int = 6
) -> Spectrum:
    """Peaks of the periodogram, compared with simulated red noise of the same length, memory and variance.

    The p value belongs to the highest ratio in the whole range, so the number of tried frequencies is accounted for.
    Every simulated series goes through the same steps, its own fit included.
    """
    x = np.asarray(x, float)
    n = len(x)
    f, power = periodogram(x)
    phi = float(lag_one(x))
    red = red_spectrum(f, phi, x.var())
    inside = (f >= 1 / periods[1]) & (f <= 1 / periods[0])
    rng = np.random.default_rng(seed)
    highest = []
    for size in np.full(-(-draws // 500), 500):
        noise = rng.standard_normal((size, n + 200))
        for i in range(1, n + 200):
            noise[:, i] += phi * noise[:, i - 1]
        noise = noise[:, 200:]
        p = periodogram(noise)[1]
        ratio = p / red_spectrum(f, lag_one(noise), noise.var(-1))
        highest.append(ratio[:, inside].max(1))
    top_noise = np.concatenate(highest)
    ratio = power / red
    k = np.flatnonzero((ratio[1:-1] > ratio[:-2]) & (ratio[1:-1] >= ratio[2:])) + 1
    k = k[inside[k]]
    k = k[np.argsort(-ratio[k])][:top]
    peaks = tuple(
        Peak(float(1 / f[i]), float(ratio[i]), float((1 + (top_noise >= ratio[i]).sum()) / (len(top_noise) + 1)))
        for i in k
    )
    return Spectrum(f, power, red, float(np.quantile(top_noise, 0.95)), phi, peaks)


def strongest_period(x: np.ndarray, periods: tuple[float, float] = (5.0, 25.0)) -> float:
    """Period of the highest power in a range of periods."""
    f, power = periodogram(x)
    inside = np.flatnonzero((f >= 1 / periods[1]) & (f <= 1 / periods[0]))
    return float(1 / f[inside[power[inside].argmax()]])


def autocorrelation(x: np.ndarray, lags: int) -> np.ndarray:
    """r(0) to r(lags), divided by the sum of squares of the whole series."""
    x = np.asarray(x, float) - np.mean(x)
    n = len(x)
    s = np.abs(np.fft.rfft(x, 2 * n)) ** 2
    r = np.fft.irfft(s)[: lags + 1]
    return r / r[0]
