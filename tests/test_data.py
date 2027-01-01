import hashlib
from itertools import pairwise

import numpy as np
import pytest

from sunspots import data


def test_file_is_the_one_from_silso():
    raw = data._file("SN_ms_tot_V2.0.csv").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == data.SHA256


def test_range_and_known_values():
    s = data.load()
    assert (len(s), data.month_name(s.start), data.month_name(s.last)) == (3322, "1749-07", "2026-04")
    assert s.at("1958-03") == 285.0 == s.values.max()  # the highest smoothed value on record
    assert s.at("1810-07") == 0.0


def test_statistics_agree_with_the_coursework():
    # coursework/report_sun/wyniki/statystyki_calosc.csv, computed in November with pandas
    x = data.load().values
    assert x.mean() == pytest.approx(82.126671, abs=1e-6)
    assert np.median(x) == pytest.approx(72.9)
    assert x.std(ddof=1) == pytest.approx(62.974344, abs=1e-6)


@pytest.mark.parametrize("month", ["1749-01", "1749-12", "2026-04"])
def test_month_names_go_both_ways(month):
    assert data.month_name(data.month_index(month)) == month


def test_gap_and_missing_month_are_refused():
    row = "{};{:02d};0;{};0;0;1"
    with pytest.raises(ValueError, match="consecutive"):
        data.parse("\n".join([row.format(2000, 1, 5.0), row.format(2000, 3, 5.0)]))
    with pytest.raises(ValueError, match="missing"):
        data.parse("\n".join(row.format(2000, m, v) for m, v in ((1, 5.0), (2, -1), (3, 6.0))))


def test_table_of_cycles():
    t = data.silso_cycles()
    assert [c.number for c in t] == list(range(1, 26))
    assert all(a.minimum < a.maximum < b.minimum for a, b in pairwise(t))
