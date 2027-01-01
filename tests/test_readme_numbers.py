"""Numbers quoted in the two README files, each next to its place in results.json."""

import json
import re
from pathlib import Path

import pytest

from sunspots.cli import DEFAULT
from sunspots.models import ALL

ROOT = Path(__file__).resolve().parents[1]
RESULTS = json.loads((ROOT / "results.json").read_text(encoding="utf-8"))
MONTHS = ("12", "24", "36", "60")


def one(v: float) -> str:
    """One digit, halves away from zero, like a person rounds the two digits of results.json."""
    return f"{abs(v) + 1e-9:.1f}"


def text(name: str) -> str:
    t = (ROOT / name).read_text(encoding="utf-8").replace("**", "")
    return re.sub(r"(?<=\d),(?=\d)", ".", t)


@pytest.mark.parametrize("name", ["README.md", "README.pl.md"])
def test_table_of_methods(name):
    rows = [[c.strip() for c in line.strip("|\n ").split("|")] for line in text(name).splitlines() if line[:1] == "|"]
    rows = [r[1:] for r in rows if len(r) == 7 and re.fullmatch(r"\d+\.\d", r[1])]
    dev, test = (RESULTS["forecasts"][p]["methods"] for p in ("development", "test"))
    expected = [
        [dev[m]["error"]["value"], test[m]["error"]["value"], *(test[m]["by_month"][h] for h in MONTHS)] for m in ALL
    ]
    # the page rounds the measured value, results.json has it rounded to two digits already
    assert [[float(v) for v in row] for row in rows] == [pytest.approx(row, abs=0.0551) for row in expected]


@pytest.mark.parametrize("name", ["README.md", "README.pl.md"])
def test_other_numbers(name):
    f, p, c = RESULTS["forecasts"], RESULTS["periods"], RESULTS["cycles"]
    chosen = f["test"]["methods"][f["chosen_on_development"]]
    two = f["test"]["chosen_against_mean_cycle_by_month"]["24"]
    now, months = f["now"], c["months_until_certain"]
    silso = f["test"]["with_dates_of_silso"]
    wanted = [
        *(one(v) for v in f["test"]["chosen_against_mcnish_lincoln"].values()),
        *(one(v) for v in silso["chosen_against_mean_cycle"].values()),
        *(one(silso["error"][m]) for m in ("mean_cycle", "mcnish_lincoln")),
        str(silso["months_with_shown_advantage"]),
        *(one(v) for v in chosen["against_mean_cycle"].values()),
        *(one(v) for v in two.values()),
        str(f["test"]["months_with_shown_advantage"]),
        str(f["test"]["months_with_shown_advantage"] + 1),
        one(f["test"]["mean_cycle_with_minima_known_at_once"]),
        one(100 * f["band"]["covered_on_test"]) + "%",
        one(f["test"]["mean_of_truth"]),
        str(f["test"]["origins"]),
        str(f["development"]["origins"]),
        *(f"{now[k][i]:.0f}" for i in (11, 23) for k in ("forecast", "low", "high")),
        f"{now['high'][59]:.0f}",
        one(RESULTS["data"]["last_value"]),
        *(str(months[k][n]) for k in ("minimum", "maximum") for n in ("least", "most")),
        *(f"{x['years']:.2f}" for x in p["peaks"][:3]),
        *(one(x["ratio"]) for x in p["peaks"][:3]),
        one(p["slow_wave"]["years"]),
        one(p["slow_wave"]["ratio"]),
        one(p["ratio_needed_95"]),
        f"{100 * p['slow_wave']['power_of_highest_peak']:.0f}%",
        *(f"{c['length_years'][k]:.2f}" for k in ("mean", "standard_error")),
        *(one(c["length_years"][k]) for k in ("shortest", "longest")),
        *(
            f"{c['correlations'][k][v]:.2f}"
            for k in ("rise_and_height", "length_and_next_height")
            for v in ("r", "low", "high")
        ),
        f"{c['correlations']['minimum_and_height']['r']:.2f}",
        str(c["maxima_same_month"]),
        str(c["minima_same_month"]),
    ]
    t = text(name)
    assert [w for w in wanted if not re.search(rf"(?<![\d.]){re.escape(w)}(?!\d)", t)] == []


@pytest.mark.parametrize(("name", "words"), [("README.md", "seven cycles"), ("README.pl.md", "siedem cykli")])
def test_first_screen_names_the_strongest_rival(name, words):
    """The paragraph with the main number: the simple rules, the method that is as good, and how small the test is."""
    test = RESULTS["forecasts"]["test"]
    main = next(part for part in text(name).split("\n\n") if one(test["methods"][DEFAULT]["error"]["value"]) in part)
    assert "1949" in main and words in " ".join(main.split())
    assert str(test["origins"]) in main and len(test["cycles"]) == 7
    for rival in ("mcnish_lincoln", "mean_cycle", "last_cycle"):
        assert one(test["methods"][rival]["error"]["value"]) in main


def test_method_was_chosen_without_the_test():
    f = RESULTS["forecasts"]
    dev = {m: v["error"]["value"] for m, v in f["development"]["methods"].items()}
    assert min(dev, key=dev.get) == f["chosen_on_development"] == DEFAULT
    assert sum(v < 0 for v in f["test"]["chosen_against_mean_cycle_by_cycle"].values()) == 6
    assert f["test"]["chosen_against_mean_cycle_by_cycle"]["20"] > 0
    # the dates of SILSO do not change the choice, nor the sign of the advantage
    assert f["test"]["with_dates_of_silso"]["chosen_on_development"] == DEFAULT
    assert f["test"]["with_dates_of_silso"]["chosen_against_mean_cycle"]["high"] < 0
