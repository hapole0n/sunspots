"""The smoothed monthly sunspot number of WDC-SILSO and the table of cycles.

Months are integers counted from January of the year 0, so month arithmetic is plain subtraction.
"""

from __future__ import annotations

import csv
import hashlib
from dataclasses import dataclass
from functools import cache
from importlib import resources
from pathlib import Path

import numpy as np

SHA256 = "6556ec0b65f608a27d7c559feb0177c91c6340ca4b7b31d016dacbbeaca176e3"
DOWNLOADED = "2026-11-05"
CREDIT = "WDC-SILSO, Royal Observatory of Belgium, Brussels, CC BY-NC 4.0, doi.org/10.24414/qnza-ac80"


def month_index(text: str) -> int:
    """'1749-07' to an integer."""
    year, month = text.split("-")
    return int(year) * 12 + int(month) - 1


def month_name(index: int) -> str:
    """The inverse of `month_index`."""
    return f"{index // 12:04d}-{index % 12 + 1:02d}"


@dataclass(frozen=True)
class Series:
    """Consecutive monthly values. `start` is the month of the first one."""

    start: int
    values: np.ndarray

    def __len__(self) -> int:
        return len(self.values)

    @property
    def months(self) -> np.ndarray:
        return np.arange(self.start, self.start + len(self.values))

    @property
    def years(self) -> np.ndarray:
        """Middle of each month as a decimal year."""
        return (self.months + 0.5) / 12

    @property
    def last(self) -> int:
        return self.start + len(self.values) - 1

    def at(self, month: str | int) -> float:
        return float(self.values[(month_index(month) if isinstance(month, str) else month) - self.start])


@dataclass(frozen=True)
class Cycle:
    """One row of the table of SILSO."""

    number: int
    minimum: int
    sn_minimum: float
    maximum: int
    sn_maximum: float


def _file(name: str) -> Path:
    return Path(str(resources.files("sunspots") / "data" / name))


def parse(text: str) -> Series:
    """Reads the file of SILSO, a value of -1 means missing.

    Columns: year, month, decimal year, value, deviation, number of observations, definitive or provisional.
    """
    rows = [line.split(";") for line in text.splitlines() if line.strip()]
    months = np.array([int(r[0]) * 12 + int(r[1]) - 1 for r in rows])
    values = np.array([float(r[3]) for r in rows])
    if np.any(np.diff(months) != 1):
        raise ValueError("months are not consecutive")
    known = np.flatnonzero(values >= 0)
    if known[-1] - known[0] + 1 != len(known):
        raise ValueError("missing values inside the series")
    return Series(int(months[known[0]]), values[known[0] : known[-1] + 1])


@cache
def load(path: str | None = None) -> Series:
    """The series of the package (checksum verified) or another file in the same format."""
    file = _file("SN_ms_tot_V2.0.csv") if path is None else Path(path)
    raw = file.read_bytes()
    if path is None and hashlib.sha256(raw).hexdigest() != SHA256:
        raise ValueError(f"{file.name} is not the file downloaded on {DOWNLOADED}")
    series = parse(raw.decode("utf-8"))
    series.values.setflags(write=False)
    return series


@cache
def silso_cycles() -> tuple[Cycle, ...]:
    """Minima and maxima published by SILSO, cycles 1 to 25."""
    with _file("silso_cycles.csv").open(encoding="utf-8") as f:
        return tuple(
            Cycle(
                int(r["cycle"]),
                month_index(r["minimum"]),
                float(r["sn_minimum"]),
                month_index(r["maximum"]),
                float(r["sn_maximum"]),
            )
            for r in csv.DictReader(f)
        )
