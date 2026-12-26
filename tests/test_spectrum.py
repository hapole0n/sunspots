import numpy as np
import pytest

from sunspots import spectrum
from sunspots.data import load


def test_one_value_a_year_is_july():
    s = load()
    years, values = spectrum.yearly(s)
    assert (years[0], years[-1]) == (1749, 2025)
    assert values[1958 - 1749] == s.at("1958-07")


def test_parseval():
    x = np.random.default_rng(0).standard_normal(64)
    f, p = spectrum.periodogram(x, pad=1)
    assert len(f) == 32
    assert 2 * p[:-1].sum() + p[-1] == pytest.approx(64 * x.var())


def test_known_period_is_found():
    t = np.arange(280)
    x = np.sin(2 * np.pi * t / 10.7) + np.random.default_rng(3).standard_normal(280)
    a = spectrum.analyse(x, draws=500)
    assert a.peaks[0].period == pytest.approx(10.7, abs=0.15)
    assert a.peaks[0].p < 0.01


def test_red_noise_alone_is_rarely_significant():
    rng = np.random.default_rng(5)
    hits = 0
    for seed in range(20):
        x = np.zeros(400)
        e = rng.standard_normal(400)
        for i in range(1, 400):
            x[i] = 0.8 * x[i - 1] + e[i]
        hits += spectrum.analyse(x[120:], draws=500, seed=seed).peaks[0].p < 0.05
    assert hits <= 4


def test_autocorrelation_agrees_with_the_definition_and_the_coursework():
    x = load().values
    r = spectrum.autocorrelation(x, 130)
    c = x - x.mean()
    assert r[126] == pytest.approx((c[126:] * c[:-126]).sum() / (c**2).sum())
    assert r[126] == pytest.approx(0.647330, abs=1e-6)  # coursework/report_sun/wyniki/acf.csv
