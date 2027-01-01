"""Measures everything that the README says and returns it as plain numbers for `results.json`."""

from __future__ import annotations

from functools import partial

import numpy as np

from . import evaluate, models, spectrum
from .cycles import correlation, describe, turning_points
from .data import DOWNLOADED, SHA256, load, month_name, silso_cycles
from .models import ALL, SIMPLE

SHOWN = (6, 12, 24, 36, 48, 60)
REFERENCE = "mean_cycle"


def r(x: float, digits: int = 2) -> float:
    return round(float(x), digits)


def data() -> dict:
    s = load()
    x = s.values
    return {
        "source": "WDC-SILSO, SN_ms_tot_V2.0",
        "downloaded": DOWNLOADED,
        "sha256": SHA256,
        "values": len(x),
        "first": month_name(s.start),
        "last": month_name(s.last),
        "last_value": r(x[-1], 1),
        "mean": r(x.mean()),
        "median": r(np.median(x), 1),
        "deviation": r(x.std(ddof=1)),
        "highest": r(x.max(), 1),
        "highest_month": month_name(s.start + int(x.argmax())),
        "months_without_spots": int((x == 0).sum()),
    }


def cycles() -> dict:
    s = load()
    found, table = describe(s), silso_cycles()
    turns = turning_points(s.values)
    delay = {k: [t.confirmed - t.position for t in turns if t.kind == k] for k in ("minimum", "maximum")}
    whole = [c for c in found if c.length]
    length = np.array([c.length for c in whole]) / 12
    top = [c.amplitude for c in found]
    apart = {c.number: c.minimum - t.minimum for c, t in zip(found, table, strict=True) if c.minimum != t.minimum}
    pairs = {
        "rise_and_height": correlation([c.rise for c in found], top),
        "length_and_next_height": correlation([c.length for c in whole], top[1:]),
        "length_and_height": correlation([c.length for c in whole], top[:-1]),
        "height_and_next_height": correlation(top[:-1], top[1:]),
        "minimum_and_height": correlation([s.at(c.minimum) for c in found], top),
    }
    return {
        "found": len(found),
        "maxima_same_month": sum(c.maximum == t.maximum for c, t in zip(found, table, strict=True)),
        "minima_same_month": sum(c.minimum == t.minimum for c, t in zip(found, table, strict=True)),
        "minima_apart_months": {str(k): v for k, v in apart.items()},
        "length_years": {
            "cycles": len(length),
            "mean": r(length.mean()),
            "standard_error": r(length.std(ddof=1) / len(length) ** 0.5),
            "shortest": r(length.min()),
            "longest": r(length.max()),
        },
        "months_until_certain": {
            k: {"least": min(v), "median": float(np.median(v)), "most": max(v)} for k, v in delay.items()
        },
        "correlations": {k: {n: v if n == "n" else r(v, 4) for n, v in c.items()} for k, c in pairs.items()},
        "table": [
            {
                "cycle": c.number,
                "minimum": month_name(c.minimum),
                "maximum": month_name(c.maximum),
                "height": r(c.amplitude, 1),
                "rise_months": c.rise,
                "length_months": c.length,
                "mean": r(c.mean, 1),
            }
            for c in found
        ],
    }


def periods() -> dict:
    s = load()
    years, values = spectrum.yearly(s)
    a = spectrum.analyse(values)
    f, slow = a.frequency, (a.frequency >= 1 / 140) & (a.frequency <= 1 / 60)
    ratio = a.power / a.red
    at = np.flatnonzero(slow)[a.power[slow].argmax()]
    acf = spectrum.autocorrelation(s.values, 180)
    k = 60 + int(acf[60:].argmax())
    grow = {int(y): r(spectrum.strongest_period(values[years <= y])) for y in range(1789, 2026, 10)}
    return {
        "years": len(values),
        "resolution_per_year": r(1 / len(values), 5),
        "memory_of_red_noise": r(a.phi, 3),
        "ratio_needed_95": r(a.level95),
        "peaks": [{"years": r(p.period), "ratio": r(p.ratio, 1), "p": r(p.p, 5)} for p in a.peaks],
        "slow_wave": {
            "years": r(1 / f[at], 1),
            "ratio": r(ratio[at]),
            "power_of_highest_peak": r(a.power[at] / a.power.max(), 3),
        },
        "strongest_period_with_data_until": grow,
        "autocorrelation": {"best_lag_months": k, "value": r(acf[k], 3)},
    }


def minima_at_once(past: np.ndarray) -> list[int]:
    """Every minimum in the month in which it happens. Nobody can know that, it shows what the delay costs."""
    s = load()
    return [m for m in models.minima(s.values) if m < len(past)]


def minima_of_silso(past: np.ndarray) -> list[int]:
    """The dates of the table for those minima that the search is certain of by now."""
    start = load().start
    return [c.minimum - start for c in silso_cycles()][: len(models.minima(past))]


def _months_ahead(part: evaluate.Part, name: str) -> int:
    """Months from the first one on in which the interval of the difference to the mean cycle stays below zero."""
    highs = (evaluate.interval(part, name, REFERENCE, slice(h, h + 1))["high"] for h in range(evaluate.HORIZON))
    return next((h for h, v in enumerate(highs) if v >= 0), evaluate.HORIZON)


def _with_dates_of_silso(dev: evaluate.Part, test: evaluate.Part, chosen: str) -> dict:
    """The comparison again with the minima of the table. Three methods depend on them, the others do not."""
    s = load()
    names = ("last_cycle", "mean_cycle", "mcnish_lincoln")
    methods = {m: partial(getattr(models, m), find=minima_of_silso) for m in names}
    again = {}
    for title, part in (("development", dev), ("test", test)):
        new = evaluate.run(s, title, methods).errors
        again[title] = evaluate.Part(part.origins, part.cycle, part.errors | new)
    test = again["test"]
    return {
        "chosen_on_development": min((m for m in ALL if m not in SIMPLE), key=again["development"].mae),
        "error": {m: r(test.mae(m)) for m in names},
        "chosen_against_mean_cycle": {k: r(v) for k, v in evaluate.interval(test, chosen, REFERENCE).items()},
        "months_with_shown_advantage": _months_ahead(test, chosen),
    }


def forecasts() -> dict:
    s = load()
    dev, test = evaluate.run(s, "development"), evaluate.run(s, "test")
    chosen = min((m for m in ALL if m not in SIMPLE), key=dev.mae)
    limits = evaluate.band(dev, chosen)
    out: dict = {
        "months_ahead": evaluate.HORIZON,
        "chosen_on_development": chosen,
        "unit": "mean absolute error of the smoothed sunspot number",
    }
    for title, part in (("development", dev), ("test", test)):
        out[title] = {
            "origins": len(part.origins),
            "first_origin": month_name(int(part.origins[0])),
            "last_origin": month_name(int(part.origins[-1])),
            "cycles": [int(c) for c in np.unique(part.cycle)],
            "mean_of_truth": r(np.mean([s.values[o - s.start + 1 : o - s.start + 61].mean() for o in part.origins]), 1),
            "methods": {
                m: {
                    "error": {k: r(v) for k, v in evaluate.interval(part, m).items()},
                    "against_mean_cycle": {k: r(v) for k, v in evaluate.interval(part, m, REFERENCE).items()},
                    "by_month": {str(h): r(part.mae(m, h)) for h in SHOWN},
                }
                for m in ALL
            },
        }
    out["test"]["chosen_against_mean_cycle_by_cycle"] = {
        str(k): r(v) for k, v in evaluate.by_cycle(test, chosen, REFERENCE).items()
    }
    out["test"]["chosen_against_mean_cycle_by_month"] = {
        str(h): {k: r(v) for k, v in evaluate.interval(test, chosen, REFERENCE, slice(h - 1, h)).items()} for h in SHOWN
    }
    out["test"]["months_with_shown_advantage"] = _months_ahead(test, chosen)
    out["test"]["chosen_against_mcnish_lincoln"] = {
        k: r(v) for k, v in evaluate.interval(test, chosen, "mcnish_lincoln").items()
    }
    share = evaluate.covered(test, chosen, limits)
    out["band"] = {
        "promised": 0.8,
        "covered_on_test": r(share.mean(), 3),
        "covered_by_month": {str(h): r(share[h - 1], 3) for h in SHOWN},
    }
    at_once = evaluate.run(s, "test", {REFERENCE: partial(models.mean_cycle, find=minima_at_once)})
    out["test"]["mean_cycle_with_minima_known_at_once"] = r(at_once.mae(REFERENCE))
    out["test"]["with_dates_of_silso"] = _with_dates_of_silso(dev, test, chosen)
    out["now"] = now(chosen, np.quantile(-np.vstack([dev.errors[chosen], test.errors[chosen]]), [0.1, 0.9], axis=0))
    return out


def now(chosen: str, limits: np.ndarray) -> dict:
    """The next five years. The band comes from all errors since 1850, the test part included."""
    s = load()
    line = ALL[chosen](s.values, evaluate.HORIZON)
    mean = ALL[REFERENCE](s.values, evaluate.HORIZON)
    months = [month_name(s.last + 1 + i) for i in range(evaluate.HORIZON)]
    low = int(line.argmin())
    return {
        "from": month_name(s.last),
        "months_since_minimum": len(s) - 1 - models.minima(s.values)[-1],
        "month": months,
        "forecast": [r(v, 1) for v in line],
        "low": [r(max(v, 0), 1) for v in line + limits[0]],
        "high": [r(max(v, 0), 1) for v in line + limits[1]],
        "mean_cycle": [r(v, 1) for v in mean],
        "lowest": {"month": months[low], "value": r(line[low], 1)},
    }


PARTS = {"data": data, "cycles": cycles, "periods": periods, "forecasts": forecasts}
