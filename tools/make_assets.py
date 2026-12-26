"""Draws every picture of the README from the data and from results.json.

    pip install -e ".[pictures]"
    python tools/make_assets.py              # everything
    python tools/make_assets.py banner       # one picture
    python tools/make_assets.py --films out  # the moving pictures also as mp4 (needs ffmpeg)

The drawing kit in tools/style draws windows of a 1995 desktop without antialiasing. The contents are smooth.
"""

from __future__ import annotations

import io
import json
import subprocess
import sys
from pathlib import Path
from subprocess import PIPE

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "style")]

import numpy as np  # noqa: E402
from okna import BLACK, NAVY, WHITE, Box, Screen, font  # noqa: E402
from ostre import Ostry  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402
from sun import Sun  # noqa: E402
from wykres import GOLD, GRAY, TEAL, okno, plt  # noqa: E402
from wykres import NAVY as NAVY_HEX  # noqa: E402
from wykres import RED as RED_HEX  # noqa: E402

from sunspots import evaluate, spectrum  # noqa: E402
from sunspots.data import load, month_index, silso_cycles  # noqa: E402
from sunspots.models import ALL, TITLES  # noqa: E402

OUT = ROOT / "docs" / "assets"
FILMS: list[Path] = []  # folder for full films in mp4, set by --films
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
PAPER, LINES, INK = (250, 246, 228), (222, 206, 170), (176, 24, 24)
CREDIT = "data: WDC-SILSO, CC BY-NC"
S = load()
CYCLES = silso_cycles()
STARTS = np.array([c.minimum for c in CYCLES])


def results() -> dict:
    return json.loads((ROOT / "results.json").read_text(encoding="utf-8"))


def date(month: int) -> str:
    return f"{MONTHS[month % 12]} {month // 12}"


def cycle_and_phase(month: int) -> tuple[int, float]:
    """Number of the cycle and the part of it that has passed. Before 1755 it is cycle 0."""
    n = int(np.searchsorted(STARTS, month, side="right"))
    a = STARTS[n - 1] if n else STARTS[0] - 133
    b = STARTS[n] if n < len(STARTS) else a + 132
    return n, (month - a) / (b - a)


# films ---------------------------------------------------------------------------------------------------------------
def mp4(shots: list[Image.Image], ms: list[int], path: Path, fps: int = 25) -> None:
    """The same film as H.264."""
    path.parent.mkdir(parents=True, exist_ok=True)
    w, h = (v // 2 * 2 for v in shots[0].size)
    size = ["-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(fps), "-i", "-"]
    how = ["-an", "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart"]
    run = subprocess.Popen(["ffmpeg", "-v", "error", "-y", *size, *how, "-map_metadata", "-1", path], stdin=PIPE)
    end = sent = 0
    for im, d in zip(shots, ms, strict=True):
        end += d
        raw = im.crop((0, 0, w, h)).tobytes()
        while sent * 1000 / fps < end:
            run.stdin.write(raw)
            sent += 1
    run.stdin.close()
    if run.wait():
        raise RuntimeError(f"ffmpeg could not write {path}")


def save_webp(shots: list[np.ndarray], name: str, ms: list[int], quality: int = 80) -> None:
    """Animated WebP in full colour, and mp4 when --films was given."""
    ims = []
    while shots:  # frees the arrays on the way, the frames of the banner take 700 MB
        ims.append(Image.fromarray(shots.pop(0)))
    path = OUT / f"{name}.webp"
    path.parent.mkdir(parents=True, exist_ok=True)
    more = {"quality": quality, "method": 4, "kmax": 40, "sharp_yuv": True}
    ims[0].save(path, save_all=True, append_images=ims[1:], duration=ms, loop=0, **more)
    for folder in FILMS:
        mp4(ims, ms, folder / f"{name}.mp4")
    print(name, len(ims), "frames,", round(sum(ms) / 1000, 1), "s,", round(path.stat().st_size / 1e6, 2), "MB")


def picture(fig, w: int, h: int) -> Image.Image:
    """A figure as a picture for a box of w x h units."""
    buffer = io.BytesIO()
    fig.savefig(buffer, dpi=2 * w / fig.get_size_inches()[0], format="png")
    plt.close(fig)
    return Image.open(buffer).convert("RGB").resize((2 * w, 2 * h), Image.LANCZOS)


def framed(im: Image.Image, title: str, icon: str, status: list[str]) -> np.ndarray:
    """One picture of 2w x 2h pixels in a window."""
    w, h = im.width // 2, im.height // 2
    s = Ostry(w + 28, h + 8 + 12 + 26 + 21)
    c = s.window(8, 8, w + 12, s.h - 16, title, icon, status=status)
    s.foto(Box(c.x + 2, c.y + 1, w, h), im)
    return s.gotowa()


# chart recorder ------------------------------------------------------------------------------------------------------
def smooth_line(d: ImageDraw.ImageDraw, x: np.ndarray, y: np.ndarray, colour, width: int) -> None:
    d.line(list(zip(x.tolist(), y.tolist(), strict=True)), fill=colour, width=width, joint="curve")


def recorder(month: int, w: int, h: int, span: int = 84 * 12, top: float = 300.0) -> Image.Image:
    """Paper that runs to the left under a pen. `span`: months between the left edge and the pen."""
    k = 2  # drawn larger, then reduced, so the lines are smooth
    W, H = 2 * w * k, 2 * h * k
    im = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(im)
    small = ImageFont.truetype(str(ROOT / "tools/style/fonts/LiberationSans-Regular.ttf"), 22 * k)
    pen, foot, head = W - 26 * k, H - 34 * k, 10 * k

    def px(m):
        return pen - (month - np.asarray(m, float)) / span * (pen)

    def py(v):
        return foot - np.asarray(v, float) / top * (foot - head)

    for v in (0, 100, 200, 300):
        d.line([(0, py(v)), (W, py(v))], fill=LINES, width=k * 2)
        if v:
            d.text((6 * k, py(v) + 3 * k), str(v), font=small, fill=(150, 128, 88))
    first = (month - span) // 12
    for year in range(first, month // 12 + 6):
        if year % 10 == 0:
            x = float(px(year * 12))
            d.line([(x, head), (x, foot)], fill=LINES, width=k * (2 if year % 20 else 3))
            if year % 20 == 0 and 30 * k < x < W - 30 * k:
                d.text((x, foot + 5 * k), str(year), font=small, fill=(110, 92, 60), anchor="ma")
    a, b = max(S.start, month - span - 12), month
    m = np.arange(a, b + 1)
    if len(m) > 1:
        x, y = px(m), py(S.values[a - S.start : b + 1 - S.start])
        fill = Image.new("L", (W, H), 0)
        ImageDraw.Draw(fill).polygon([(x[0], foot), *zip(x, y, strict=True), (x[-1], foot)], fill=46)
        im.paste(Image.new("RGB", (W, H), (242, 150, 40)), (0, 0), fill)
        d = ImageDraw.Draw(im)
        smooth_line(d, x, y, INK, 5 * k)
    y = float(py(S.values[b - S.start]))
    r = 8 * k
    d.line([(pen, y), (W, y)], fill=(70, 70, 70), width=4 * k)
    d.ellipse([pen - r, y - r, pen + r, y + r], fill=(40, 40, 40), outline=(255, 255, 255), width=2 * k)
    return im.resize((2 * w, 2 * h), Image.LANCZOS)


def name_window(s: Screen, lines: list[str], facts, status) -> None:
    """The window with the name, laid out as in the other repositories of this account."""
    c = s.window(10, 10, 262, 236, "sunspots", "sun", menu=["File", "View", "Help"], status=status)
    s.text(c.x + 10, c.y + 4, "Sunspots", "h1", NAVY)
    s.lines(c.x + 11, c.y + 4 + int(font("h1").size) + 12, lines, "lead", step=19)
    y = c.b - 20 * len(facts) - 2
    for i, (icon, text) in enumerate(facts):
        s.icon(icon, c.x + 11, y + i * 20, 16)
        s.text(c.x + 34, y + 2 + i * 20, text, "ui")


def banner() -> None:
    """Every 14th month from 1749 to 2026: the Sun with as many spots as the number says, and the curve."""
    base = Ostry(840, 280)
    facts = [("sun", "3322 months, 25 cycles"), ("chart", "forecasts since 1850, tested"), ("info", CREDIT)]
    name_window(
        base, ["The Sun since 1749,", "month by month,", "and what comes next."], facts, ["spots drawn from the data"]
    )
    tasks = [("sun", "sunspots"), ("globe", "Sun"), ("chart", "recorder")]
    months = np.arange(S.last, S.start, -14)[::-1]
    side = 188
    sun, shots = Sun(2 * side, turn=8), []
    for m in months:
        n, phase = cycle_and_phase(int(m))
        v = S.at(int(m))
        disc = Image.fromarray(sun.frame(v, phase))
        g, spots = sun.drawn
        s = base.copy()
        c = s.window(282, 10, side + 18, 236, "Sun", "sun", active=True, status=[f"{g} groups", f"{spots} spots"])
        s.rect(Box(c.x + 1, c.y + 1, c.w - 2, c.h - 2), (10, 12, 24))
        s.foto(Box(c.x + (c.w - side) // 2, c.y + (c.h - side) // 2, side, side), disc)
        x = 282 + side + 28
        c = s.window(
            x, 10, 830 - x, 236, "Sunspot number", "chart", status=[f"cycle {n}" if n else "before cycle 1", CREDIT]
        )
        head = Box(c.x + 1, c.y + 1, c.w - 2, 34)
        s.rect(head, WHITE)
        s.text(head.x + 8, head.y + 5, date(int(m)), "h2", BLACK)
        s.text(head.r - 8, head.y + 5, f"{v:.0f}", "h2", INK, anchor="ra")
        b = Box(c.x + 1, head.b, c.w - 2, c.b - head.b - 1)
        s.foto(b, recorder(int(m), b.w, b.h))
        s.taskbar(tasks, clock=str(m // 12), active=1)
        shots.append(s.gotowa())
    save_webp(shots, "banner", [100] * (len(shots) - 1) + [2500], quality=74)


def three_suns() -> None:
    """The weakest, the strongest and the present cycle at the same distance from their minimum."""
    chosen = (6, 19, 25)
    side, w = 200, 226
    suns = [Sun(2 * side, seed=3 + i, turn=6) for i in range(3)]
    shots = []
    for t in range(0, 133, 2):
        s = Ostry(3 * w + 4 * 10, 360)
        for i, n in enumerate(chosen):
            c0 = CYCLES[n - 1]
            last = STARTS[n] - 1 if n < len(STARTS) else S.last
            m = min(c0.minimum + t, last)
            v = S.at(m)
            running = c0.minimum + t <= last
            end = STARTS[n] - c0.minimum if n < 25 else 132
            disc = Image.fromarray(suns[i].frame(v, min(t, m - c0.minimum) / end))
            x = 10 + i * (w + 10)
            word = {6: "weakest", 19: "strongest", 25: "present"}[n]
            c = s.window(x, 10, w, 340, f"Cycle {n}, the {word}", "sun", status=[date(m), f"number {v:.0f}"])
            s.rect(Box(c.x + 1, c.y + 1, c.w - 2, side + 6), (10, 12, 24))
            s.foto(Box(c.x + (c.w - side) // 2, c.y + 4, side, side), disc)
            b = Box(c.x + 1, c.y + side + 8, c.w - 2, c.b - c.y - side - 10)
            s.foto(b, small_curve(n, m - c0.minimum, b.w, b.h, running))
        shots.append(s.gotowa())
    save_webp(shots, "three_suns", [130] * (len(shots) - 1) + [2000], quality=76)


def small_curve(n: int, t: int, w: int, h: int, running: bool) -> Image.Image:
    k = 2
    W, H = 2 * w * k, 2 * h * k
    im = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(im)
    small = ImageFont.truetype(str(ROOT / "tools/style/fonts/LiberationSans-Regular.ttf"), 20 * k)
    foot, head = H - 30 * k, 8 * k
    for year in range(0, 12, 2):
        x = 14 * k + year * 12 / 134 * (W - 28 * k)
        d.line([(x, head), (x, foot)], fill=LINES, width=2 * k)
        d.text((x, foot + 4 * k), f"{year} y" if year else "0", font=small, fill=(110, 92, 60), anchor="ma")
    a = CYCLES[n - 1].minimum - S.start
    m = np.arange(0, t + 1)
    x, y = 14 * k + m / 134 * (W - 28 * k), foot - S.values[a : a + t + 1] / 300 * (foot - head)
    if t:
        smooth_line(d, x, y, INK if running else (120, 120, 120), 5 * k)
    r = 7 * k
    d.ellipse([x[-1] - r, y[-1] - r, x[-1] + r, y[-1] + r], fill=(40, 40, 40))
    return im.resize((2 * w, 2 * h), Image.LANCZOS)


# polar plot ----------------------------------------------------------------------------------------------------------
def clock() -> None:
    """One turn is 11.03 years, the mean length of a cycle. The distance from the middle is the sunspot number."""
    turn = results()["cycles"]["length_years"]["mean"] * 12
    side, k = 420, 2
    W = 2 * side * k
    middle, scale = W / 2, W * 0.46 / 300
    colours = plt.get_cmap("plasma")(np.linspace(0.05, 0.88, 26))[:, :3] * 255
    months = S.months
    angle = 2 * np.pi * (months - STARTS[0]) / turn
    x, y = middle + S.values * scale * np.sin(angle), middle - S.values * scale * np.cos(angle)
    number = np.array([cycle_and_phase(int(m))[0] for m in months])
    label = ImageFont.truetype(str(ROOT / "tools/style/fonts/LiberationSans-Regular.ttf"), 22 * k)
    paper = Image.new("RGB", (W, W), (255, 255, 255))
    d = ImageDraw.Draw(paper)
    for v in (100, 200, 300):
        r = v * scale
        d.ellipse([middle - r, middle - r, middle + r, middle + r], outline=(205, 205, 205), width=2 * k)
        d.text((middle + 4 * k, middle - r + 3 * k), str(v), font=label, fill=(130, 130, 130))
    for year in range(11):
        t = 2 * np.pi * year * 12 / turn
        r = 300 * scale
        d.line([(middle, middle), (middle + r * np.sin(t), middle - r * np.cos(t))], fill=(225, 225, 225), width=2 * k)
        r *= 1.045
        d.text(
            (middle + r * np.sin(t), middle - r * np.cos(t)), f"{year} y", font=label, fill=(90, 90, 90), anchor="mm"
        )
    shots, step = [], 15
    ends = [*range(step, len(months), step), len(months) - 1]
    done = 0
    for e in ends:
        d = ImageDraw.Draw(paper)
        c = tuple(int(v) for v in colours[number[e]])
        smooth_line(d, x[max(done - 1, 0) : e + 1], y[max(done - 1, 0) : e + 1], c, 4 * k)
        done = e
        im = paper.copy()
        r = 10 * k
        ImageDraw.Draw(im).ellipse([x[e] - r, y[e] - r, x[e] + r, y[e] + r], fill=(30, 30, 30))
        im = im.resize((2 * side, 2 * side), Image.LANCZOS)
        n = int(number[e])
        name = f"cycle {n}" if n else "before cycle 1"
        shots.append(
            framed(im, "One turn is 11.03 years", "sun", [date(int(months[e])), name, f"number {S.values[e]:.0f}"])
        )
    save_webp(shots, "clock", [80] * (len(shots) - 1) + [3000], quality=80)


# spectrum ------------------------------------------------------------------------------------------------------------
def growing_spectrum() -> None:
    """The periodogram while the series grows from 30 to 277 years."""
    years, values = spectrum.yearly(S)
    shots = []
    ends = [*range(1779, 2025, 4), 2025]
    level = results()["periods"]["ratio_needed_95"]
    for e in ends:
        x = values[years <= e]
        f, p = spectrum.periodogram(x)
        red = spectrum.red_spectrum(f, spectrum.lag_one(x), x.var())
        fig, (a, b) = plt.subplots(2, 1, figsize=(7.2, 4.6), height_ratios=[1, 2.1])
        a.fill_between(years, values, color=GOLD, alpha=0.25, lw=0)
        a.plot(years, values, color="#c8c8c8", lw=1)
        a.plot(years[years <= e], x, color=NAVY_HEX, lw=1.4)
        a.set(xlim=(1745, 2030), ylim=(0, 300), ylabel="number")
        s = 1000
        b.plot(f, p / s, color=NAVY_HEX, lw=1.8, label="yearly values")
        b.plot(f, red / s, color=GRAY, lw=1.4, label="red noise, expected")
        if e == 2025:
            b.plot(f, red * level / s, color=RED_HEX, lw=1.4, ls="--", label="red noise, 95% of its highest peaks")
        best = spectrum.strongest_period(x)
        k = np.abs(f - 1 / best).argmin()
        b.annotate(
            f"{best:.1f} years", (f[k], p[k] / s), (f[k] + 0.012, p[k] / s), va="center", weight="bold", color=NAVY_HEX
        )
        ticks = [100, 50, 20, 11, 8, 6, 5, 4]
        b.set_xticks([1 / t for t in ticks], [str(t) for t in ticks])
        b.set(xlim=(0, 0.26), ylim=(0, 215), xlabel="period, years", ylabel="power, thousands")
        b.legend(loc="upper right", fontsize=9)
        im = picture(fig, 576, 368)
        shots.append(
            framed(im, "The 11 year peak grows with the data", "scope", [f"1749 to {e}", f"{len(x)} years", CREDIT])
        )
    save_webp(shots, "spectrum", [150] * (len(shots) - 1) + [4000], quality=82)


# forecasts -----------------------------------------------------------------------------------------------------------
def rolling() -> None:
    """The chosen method in the test part, one forecast every six months, misses included."""
    r = results()["forecasts"]
    chosen = r["chosen_on_development"]
    dev = evaluate.run(S, "development", {chosen: ALL[chosen]})
    limits = evaluate.band(dev, chosen)
    months = evaluate.origins(S, "test")[::2]
    shots, misses = [], []
    first, last = 1950, 2027
    for o in months:
        k = int(o) - S.start + 1
        past, truth = S.values[:k], S.values[k : k + 60]
        line, mean = ALL[chosen](past, 60), ALL["mean_cycle"](past, 60)
        misses.append(np.abs(line - truth).mean())
        t = S.years[k : k + 60]
        fig, ax = plt.subplots(figsize=(7.2, 3.6))
        ax.plot(S.years, S.values, color="#bdbdbd", lw=1.4)
        ax.fill_between(
            t, np.maximum(line + limits[0], 0), np.maximum(line + limits[1], 0), color=GOLD, alpha=0.45, lw=0
        )
        ax.plot(S.years[:k], past, color=NAVY_HEX, lw=2)
        ax.plot(t, mean, color=TEAL, lw=1.6, ls="--")
        ax.plot(t, line, color=RED_HEX, lw=2.4)
        ax.axvline(S.years[k - 1], color="#000000", lw=0.8)
        ax.set(xlim=(first, last), ylim=(0, 340), ylabel="smoothed sunspot number")
        names = ["what really came", "80% band", "given to the method", "mean cycle", "autoregression"]
        handles = [ax.lines[0], ax.collections[0], ax.lines[1], ax.lines[2], ax.lines[3]]
        ax.legend(handles, names, ncols=5, loc="upper center", fontsize=8, columnspacing=1.0, handlelength=1.5)
        status = [
            f"from {date(int(o))}",
            f"this forecast: off by {misses[-1]:.0f}",
            f"mean so far {np.mean(misses):.0f}",
        ]
        shots.append(framed(picture(fig, 576, 288), "Five years ahead, again and again", "chart", status))
    save_webp(shots, "rolling", [170] * (len(shots) - 1) + [2500], quality=80)


def errors() -> None:
    r = results()["forecasts"]
    chosen, test = r["chosen_on_development"], evaluate.run(S, "test")
    fig, (a, b) = plt.subplots(1, 2, figsize=(9.6, 4.0), width_ratios=[1.55, 1])
    t = np.arange(1, 61)
    look = {
        "persistence": (GRAY, ":"),
        "average": (GRAY, "--"),
        "last_cycle": (GOLD, "-"),
        "mean_cycle": (TEAL, "-"),
        "mcnish_lincoln": ("#7a3b96", "-"),
        chosen: (RED_HEX, "-"),
    }
    for m, (colour, style) in look.items():
        a.plot(
            t, np.abs(test.errors[m]).mean(0), color=colour, ls=style, lw=2.6 if m == chosen else 1.7, label=TITLES[m]
        )
    a.set(
        xlim=(0, 61), ylim=(0, 125), xlabel="months ahead", ylabel="mean absolute error", title="Test, cycles 19 to 25"
    )
    a.set_xticks(range(0, 61, 12))
    a.legend(fontsize=8, loc="upper left")
    d = r["test"]["chosen_against_mean_cycle_by_cycle"]
    v = np.array(list(d.values()))
    b.bar(list(d), v, color=[RED_HEX if x > 0 else TEAL for x in v], width=0.7)
    b.axhline(0, color="black", lw=0.8)
    b.set(xlabel="cycle in which the forecast started", ylabel="error minus error of the mean cycle")
    b.set_title("Below zero: better than the mean cycle", fontsize=10)
    okno(fig, OUT / "errors.png", "Errors of the forecasts", "chart", [f"{r['test']['origins']} forecasts", CREDIT])


def next_years() -> None:
    n = results()["forecasts"]["now"]
    t = (np.array([month_index(m) for m in n["month"]]) + 0.5) / 12
    fig, ax = plt.subplots(figsize=(8.6, 3.7))
    ax.fill_between(t, n["low"], n["high"], color=GOLD, alpha=0.45, lw=0, label="80% of the earlier errors")
    ax.plot(S.years, S.values, color=NAVY_HEX, lw=2.2, label="SILSO, smoothed")
    ax.plot(t, n["mean_cycle"], color=TEAL, lw=1.8, ls="--", label="mean cycle")
    ax.plot(t, n["forecast"], color=RED_HEX, lw=2.4, label="autoregression")
    ax.set(xlim=(2008, 2032), ylim=(0, 200), ylabel="smoothed sunspot number")
    ax.legend(loc="upper left", ncols=2, fontsize=9)
    okno(fig, OUT / "next_years.png", "April 2026 to April 2031", "sun", [f"last value {date(S.last)}", CREDIT])


def rise() -> None:
    c = results()["cycles"]
    k = c["correlations"]
    rows = c["table"]
    fig, (a, b) = plt.subplots(1, 2, figsize=(9.6, 3.9), sharey=True)
    h = [x["height"] for x in rows]
    pairs = [
        (a, [x["rise_months"] for x in rows], h, rows, "rise_and_height", "months from minimum to maximum"),
        (
            b,
            [x["length_months"] for x in rows[:-1]],
            h[1:],
            rows[1:],
            "length_and_next_height",
            "months, length of the cycle before",
        ),
    ]
    for ax, x, y, names, key, label in pairs:
        slope, start = np.polyfit(x, y, 1)
        ends = np.array([min(x), max(x)])
        ax.plot(ends, start + slope * ends, color=GOLD, lw=2)
        ax.scatter(x, y, s=170, color=NAVY_HEX, zorder=3)
        done: list[tuple[float, float]] = []
        for p, q, z in zip(x, y, names, strict=True):
            twin = next((o for o in done if abs(o[0] - p) < 1 and abs(o[1] - q) < 5), None)
            done.append((p, q))
            place = {"color": "white", "ha": "center"} if twin is None else {"color": NAVY_HEX, "ha": "left"}
            ax.text(p if twin is None else p + 1.4, q, str(z["cycle"]), va="center", fontsize=8, weight="bold", **place)
        r = k[key]
        ax.set(xlabel=label, ylim=(50, 310))
        ax.set_title(f"r = {r['r']:.2f}, 95% interval {r['low']:.2f} to {r['high']:.2f}")
    a.set_ylabel("height of the cycle")
    okno(fig, OUT / "rise.png", "Which cycles become strong", "chart", ["the number in the dot is the cycle", CREDIT])


PICTURES = {f.__name__: f for f in (banner, three_suns, clock, growing_spectrum, rolling, errors, next_years, rise)}


def main(args: list[str]) -> None:
    if "--films" in args:
        i = args.index("--films")
        FILMS.append(Path(args[i + 1]))
        args = args[:i] + args[i + 2 :]
    for name in args or PICTURES:
        PICTURES[name]()


if __name__ == "__main__":
    main(sys.argv[1:])
