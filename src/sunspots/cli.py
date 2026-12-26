"""Command line: sunspots cycles | spectrum | forecast | reproduce | experiments."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from . import __version__, evaluate, experiments, spectrum
from .cycles import describe
from .data import CREDIT, load, month_name
from .models import ALL, TITLES

DEFAULT = "autoregression_132"


def show_cycles(args: argparse.Namespace) -> None:
    print("cycle  minimum  maximum  height  rise   length   mean")
    for c in describe(load(args.file)):
        length = f"{c.length:4d} mo" if c.length else "running"
        print(
            f"{c.number:5d}  {month_name(c.minimum)}  {month_name(c.maximum)}  {c.amplitude:6.1f}"
            f"  {c.rise:2d} mo  {length}  {c.mean:5.1f}"
        )


def show_spectrum(args: argparse.Namespace) -> None:
    years, values = spectrum.yearly(load(args.file))
    a = spectrum.analyse(values)
    print(f"{len(values)} yearly values, {years[0]} to {years[-1]}, red noise with memory {a.phi:.2f}")
    print("period   times the noise   chance in red noise")
    for p in a.peaks:
        print(f"{p.period:5.1f} y   {p.ratio:15.1f}   {p.p:.4f}")


def show_forecast(args: argparse.Namespace) -> None:
    s = load(args.file)
    months = args.months
    line, mean = ALL[args.method](s.values, months), ALL["mean_cycle"](s.values, months)
    print(f"{TITLES[args.method]}, from {month_name(s.last)} ({s.values[-1]:.1f})")
    print("month    forecast  mean cycle")
    for i in range(args.step - 1, months, args.step):
        print(f"{month_name(s.last + 1 + i)}  {line[i]:8.1f}  {mean[i]:10.1f}")


def reproduce(args: argparse.Namespace) -> None:
    part = evaluate.run(load(args.file), "test")
    print(f"{len(part.origins)} forecasts of five years, cycles 19 to 25, mean absolute error")
    print(f"{'':40s}  mean   1 y   2 y   3 y   5 y")
    for m in ALL:
        row = "".join(f"{part.mae(m, h):6.1f}" for h in (12, 24, 36, 60))
        print(f"{TITLES[m]:40s}{part.mae(m):6.1f}{row}")


def run_experiments(args: argparse.Namespace) -> None:
    file = Path(args.output)
    results = json.loads(file.read_text(encoding="utf-8")) if file.exists() else {}
    for name in args.part or experiments.PARTS:
        print("measuring", name, flush=True)
        results[name] = experiments.PARTS[name]()
    text = json.dumps(results, indent=1, ensure_ascii=False)
    file.write_text(text + "\n", encoding="utf-8", newline="\n")


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(prog="sunspots", description=__doc__, epilog=f"Data: {CREDIT}")
    p.add_argument("--version", action="version", version=__version__)
    p.add_argument("--file", help="another file of SILSO in the format of SN_ms_tot_V2.0.csv")
    sub = p.add_subparsers(required=True)
    sub.add_parser("cycles", help="table of the cycles").set_defaults(run=show_cycles)
    sub.add_parser("spectrum", help="periods and their significance").set_defaults(run=show_spectrum)
    q = sub.add_parser("forecast", help="forecast from the last month of the file")
    q.add_argument("--method", choices=list(ALL), default=DEFAULT)
    q.add_argument("--months", type=int, default=60, choices=range(1, 133), metavar="1-132")
    q.add_argument("--step", type=int, default=6, help="print every n-th month")
    q.set_defaults(run=show_forecast)
    sub.add_parser("reproduce", help="the table of the README").set_defaults(run=reproduce)
    q = sub.add_parser("experiments", help="measure everything again")
    q.add_argument("part", nargs="*", choices=[*experiments.PARTS, []])
    q.add_argument("--output", default="results.json")
    q.set_defaults(run=run_experiments)
    args = p.parse_args(argv)
    try:
        args.run(args)
        sys.stdout.flush()
    except BrokenPipeError:  # the reader has enough, for example `sunspots cycles | head`
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())


if __name__ == "__main__":
    main()
