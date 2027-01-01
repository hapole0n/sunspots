import numpy as np
import pytest

from sunspots.cycles import correlation, describe, turning_points
from sunspots.data import load, silso_cycles


def test_all_25_maxima_are_those_of_silso():
    assert [c.maximum for c in describe(load())] == [c.maximum for c in silso_cycles()]


def test_minima_differ_only_where_several_months_have_the_same_value():
    s = load()
    apart = [(c.minimum, t.minimum) for c, t in zip(describe(s), silso_cycles(), strict=True) if c.minimum != t.minimum]
    assert len(apart) == 3
    assert all(s.at(a) == s.at(b) and abs(a - b) <= 3 for a, b in apart)


def test_search_never_looks_ahead():
    # what is found in a shortened series is exactly what the whole series says up to that month
    x = load().values
    every = turning_points(x)
    for end in range(400, len(x), 97):
        assert turning_points(x[:end]) == [t for t in every if t.confirmed < end]


def test_pure_wave():
    t = np.arange(1200)
    x = 50 - 50 * np.cos(2 * np.pi * t / 120)
    turns = turning_points(x)
    assert [p.position for p in turns if p.kind == "maximum"][:3] == [60, 180, 300]
    assert [p.position for p in turns if p.kind == "minimum"][-2:] == [960, 1080]


def test_correlation_of_a_line_and_of_noise():
    x = np.arange(20.0)
    assert correlation(x, -2 * x, 500)["r"] == pytest.approx(-1)
    noise = np.random.default_rng(1).standard_normal((2, 200))
    c = correlation(*noise, 500)
    assert c["low"] < 0 < c["high"] and c["p"] > 0.05
