import numpy as np
import pytest

from sunspots import evaluate, models, statespace
from sunspots.data import load, silso_cycles

WAVES = [m for m in models.ALL if not m.startswith("state") and m not in ("persistence", "average")]


@pytest.mark.parametrize("name", WAVES)
def test_perfectly_regular_sun_is_forecast_exactly(name):
    t = np.arange(2400 + 60)
    x = 60 - 60 * np.cos(2 * np.pi * t / 132)
    np.testing.assert_allclose(models.ALL[name](x[:2400], 60), x[2400:], atol=0.5)


@pytest.mark.parametrize("name", list(models.ALL))
def test_future_does_not_reach_a_forecast(name):
    # the same month twice: with the true future behind it, and with nonsense behind it
    s = load()
    k = 1500
    seen = []

    def spy(past, horizon):
        seen.append(past.copy())
        return models.ALL[name](past, horizon)

    other = s.values.copy()
    other[k:] = 500 - other[k:]
    a, b = spy(s.values[:k], 60), spy(other[:k], 60)
    np.testing.assert_array_equal(a, b)
    assert len(seen[0]) == k and a.shape == (60,) and (a >= 0).all()


def test_rolling_origin_hands_over_only_the_past():
    s = load()
    longest = []

    def spy(past, horizon):
        longest.append(s.start + len(past) - 1)
        return np.zeros(horizon)

    part = evaluate.run(s, "test", {"spy": spy})
    assert longest == part.origins.tolist()
    first = int(part.origins[0]) - s.start
    np.testing.assert_allclose(part.errors["spy"][0], -s.values[first + 1 : first + 61])


def test_development_ends_before_the_test_begins():
    s = load()
    dev, test = evaluate.origins(s, "development"), evaluate.origins(s, "test")
    assert dev[-1] + evaluate.HORIZON < test[0] == silso_cycles()[18].minimum
    assert test[-1] + evaluate.HORIZON <= s.last


def test_mean_cycle_against_a_plain_calculation():
    # minimum of 1964-10 is confirmed long before 1970-01: average what followed the 19 earlier minima
    s = load()
    k = 1970 * 12 - s.start + 1
    m = models.minima(s.values[:k])
    phase = k - 1 - m[-1]
    expected = np.mean([s.values[a + phase + 12] for a in m[:-1]])
    assert models.mean_cycle(s.values[:k], 12)[-1] == pytest.approx(expected)


def test_kalman_filter_against_the_joint_normal_density():
    from scipy.stats import multivariate_normal

    theta = np.array([0.0, 2.0, -1.0, -1.5])
    y = np.array([7.0, 9.0, 8.5, 6.0, 5.0])
    t, q, z, r = statespace._matrices(theta, 1)
    mean, cov = np.array([8.0, 0, 0]), np.eye(3) * 50.0
    states, covs = [], []
    for _ in y:
        mean, cov = t @ mean, t @ cov @ t.T + q
        states.append(mean)
        covs.append(cov)
    joint = np.array(
        [
            [z @ (np.linalg.matrix_power(t, abs(i - j)) @ covs[min(i, j)]) @ z + (r if i == j else 0) for j in range(5)]
            for i in range(5)
        ]
    )
    expected = multivariate_normal([z @ m for m in states], joint).logpdf(y)
    assert statespace.kalman(y, theta, 1)[0] == pytest.approx(expected)


def test_band_covers_its_own_errors():
    e = np.random.default_rng(0).normal(3, 1, (1000, 60))
    part = evaluate.Part(np.arange(1000), np.ones(1000, int), {"m": e})
    assert evaluate.covered(part, "m", evaluate.band(part, "m")).mean() == pytest.approx(0.8, abs=0.01)


def test_interval_needs_different_cycles():
    e = np.tile(np.r_[np.ones(50), 3 * np.ones(50)][:, None], 60)
    part = evaluate.Part(np.arange(100), np.repeat([1, 2], 50), {"m": e})
    i = evaluate.interval(part, "m")
    assert (i["value"], i["low"], i["high"]) == (2.0, 1.0, 3.0)
