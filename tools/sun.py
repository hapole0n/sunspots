"""A drawn Sun that carries as many spots as the sunspot number says.

The number is defined as ten for every group plus one for every spot, times a factor of the observer. The drawing takes
the factor as one: groups g and spots s are chosen so that 10 g + s is the rounded number. Below 11 the disc is empty.
Places, sizes and shapes are drawn at random. Only the usual latitude is taken from what is known about the Sun: high at
the beginning of a cycle, close to the equator at its end.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

SKY = np.array([10.0, 12.0, 24.0])


def count(number: float) -> tuple[int, int]:
    """Groups and spots with 10 g + s = round(number), about six spots to a group."""
    n = round(number)
    if n < 11:
        return 0, 0
    g = max(1, round(n / 16))
    while n - 10 * g < g:
        g -= 1
    return g, n - 10 * g


@dataclass
class Group:
    longitude: float
    latitude: float
    weight: float
    spots: np.ndarray  # rows: offset in longitude, offset in latitude, radius (degrees)


@dataclass
class Sun:
    """`size` is the side of the picture in pixels. Call `frame` once for every step."""

    size: int
    seed: int = 1749
    turn: float = 7.0  # degrees between two frames
    groups: list[Group] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.rng = np.random.default_rng(self.seed)
        n = self.size
        self.radius = n * 0.46
        y, x = (np.mgrid[:n, :n] - (n - 1) / 2) / self.radius
        d2 = x**2 + y**2
        self.inside = np.clip((1 - np.sqrt(d2)) * self.radius + 0.5, 0, 1)
        self.x, self.y, self.z = x, -y, np.sqrt(np.clip(1 - d2, 0, 1))
        noise = self.rng.standard_normal((n, n))
        f = np.hypot(np.fft.fftfreq(n)[:, None], np.fft.rfftfreq(n)[None])
        grain = np.fft.irfft2(np.fft.rfft2(noise) * np.exp(-((f - 0.11) ** 2) / 0.0025), (n, n))
        light = (0.42 + 0.58 * self.z) * (1 + 0.022 * grain / grain.std())
        ramp = np.stack([255 * light**0.35, 214 * light**0.95, 92 * light**1.7], -1)
        out = np.clip(np.sqrt(d2) - 1, 0, None)
        fade = np.exp(-14 * out) * np.clip(1 - out / 0.08, 0, 1)  # dark again before the edge of the picture
        glow = fade[..., None] * np.array([110.0, 52.0, 10.0])
        self.bare = np.clip(ramp, 0, 255)
        self.sky = SKY + glow

    def _new(self, phase: float) -> Group:
        r = self.rng
        middle = 27 - 20 * min(max(phase, 0), 1)
        m = 120
        spots = np.column_stack([r.normal(0, 4.2, m), r.normal(0, 1.7, m), r.uniform(0.5, 1.15, m)])
        spots[0] = (4.5, -0.5, r.uniform(1.7, 3.0))
        spots[1] = (-4.0, 0.6, r.uniform(1.2, 2.2))
        latitude = r.choice([-1, 1]) * np.clip(r.normal(middle, 4.5), 2, 42)
        return Group(r.uniform(-68, 62), float(latitude), float(r.lognormal(0, 0.6)), spots)

    def frame(self, number: float, phase: float) -> np.ndarray:
        """Picture for a sunspot number. `phase`: 0 at the minimum, 1 at the next one."""
        g, s = count(number)
        for group in self.groups:
            group.longitude += self.turn
        self.groups = [a for a in self.groups if a.longitude < 72]
        while len(self.groups) > g:
            self.groups.pop(int(self.rng.integers(len(self.groups))))
        while len(self.groups) < g:
            self.groups.append(self._new(phase))
        dark = np.ones((self.size, self.size))
        if g:
            w = np.array([a.weight for a in self.groups])
            share = np.ones(g, int) + np.floor((s - g) * w / w.sum()).astype(int)
            for i in np.argsort(-w)[: s - share.sum()]:
                share[i] += 1
            for a, k in zip(self.groups, share, strict=True):
                for lon, lat, radius in a.spots[np.arange(min(k, len(a.spots)))]:
                    self._spot(dark, a.longitude + lon, a.latitude + lat * np.sign(a.latitude), radius)
        self.drawn = (g, s)
        disc = self.bare * dark[..., None] ** np.array([1.0, 1.35, 1.6])
        k = self.inside[..., None]
        return np.clip(disc * k + self.sky * (1 - k), 0, 255).astype(np.uint8)

    def _spot(self, dark: np.ndarray, longitude: float, latitude: float, radius: float) -> None:
        lon, lat, a = np.radians([longitude, latitude, radius])
        c = np.array([np.cos(lat) * np.sin(lon), np.sin(lat), np.cos(lat) * np.cos(lon)])
        if c[2] < 0.1:
            return
        middle, reach = (self.size - 1) / 2, int(a * self.radius * 1.5) + 2
        i, j = round(middle - c[1] * self.radius), round(middle + c[0] * self.radius)
        part = np.s_[max(i - reach, 0) : i + reach + 1, max(j - reach, 0) : j + reach + 1]
        d = np.sqrt((self.x[part] - c[0]) ** 2 + (self.y[part] - c[1]) ** 2 + (self.z[part] - c[2]) ** 2)
        soft = 1.2 / self.radius
        outer, inner = np.clip((a - d) / soft + 0.5, 0, 1), np.clip((0.52 * a - d) / soft + 0.5, 0, 1)
        dark[part] = np.minimum(dark[part], 1 - 0.42 * outer - 0.44 * inner)
