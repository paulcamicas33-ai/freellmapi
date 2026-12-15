"""Particles computed analytically from events (no state): shards, confetti, sparks."""
import math
import bisect
import numpy as np
import cairo

G = 1500.0


class Burst:
    """A set of ballistic particles born at time t0."""

    def __init__(self, t0, pos, vel, col, life, length, width, spin, kind="line"):
        self.t0 = t0
        self.pos = np.asarray(pos, float)
        self.vel = np.asarray(vel, float)
        self.col = col
        self.life = np.asarray(life, float)
        self.len = np.asarray(length, float)
        self.wid = np.asarray(width, float)
        self.spin = np.asarray(spin, float)
        self.ang0 = np.arctan2(self.vel[:, 1], self.vel[:, 0]) + math.pi / 2
        self.kind = kind
        self.tmax = t0 + float(self.life.max())


def ring_shards(t0, S, angle, gap, col, n, seed, speed=(150, 420), life=(0.5, 0.95), length=26, ox=0, oy=0):
    rng = np.random.default_rng(seed)
    a = angle + gap / 2 + rng.uniform(0, 2 * math.pi - gap, n)
    pos = np.stack([np.cos(a) * S, np.sin(a) * S], 1)
    sp = rng.uniform(*speed, n)
    tang = rng.uniform(-120, 120, n)
    vel = np.stack([np.cos(a) * sp - np.sin(a) * tang, np.sin(a) * sp + np.cos(a) * tang], 1)
    vel[:, 1] -= rng.uniform(0, 250, n)
    b = Burst(t0, pos + [ox, oy], vel, col, rng.uniform(*life, n), rng.uniform(0.6, 1.2, n) * length,
              rng.uniform(3, 5, n), rng.uniform(-9, 9, n))
    b.ang0 = a + math.pi / 2
    return b


def confetti(t0, center, n, seed, cols, speed=(500, 1500), life=(1.6, 2.6), radius=0):
    rng = np.random.default_rng(seed)
    a = rng.uniform(0, 2 * math.pi, n)
    sp = rng.uniform(*speed, n)
    pos = np.stack([np.cos(a) * radius, np.sin(a) * radius], 1) + center
    vel = np.stack([np.cos(a) * sp, np.sin(a) * sp - 500], 1)
    b = Burst(t0, pos, vel, [cols[i % len(cols)] for i in range(n)], rng.uniform(*life, n),
              rng.uniform(14, 26, n), rng.uniform(8, 13, n), rng.uniform(-14, 14, n), kind="rect")
    return b


class Particles:
    def __init__(self, drag=1.6):
        self.bursts = []
        self.drag = drag

    def add(self, b):
        self.bursts.append(b)

    def draw(self, c, t):
        for b in self.bursts:
            if not (b.t0 <= t <= b.tmax):
                continue
            dt = t - b.t0
            k = self.drag
            f = (1 - math.exp(-k * dt)) / k  # drag-integrated displacement factor
            p = b.pos + b.vel * f + np.array([0, 0.5 * G]) * dt * dt
            age = dt / b.life
            alive = age < 1
            for i in np.nonzero(alive)[0]:
                a = 1 - age[i] ** 2
                col = b.col if isinstance(b.col, tuple) else b.col[i]
                ang = b.ang0[i] + b.spin[i] * dt
                L = b.len[i] * (1 - 0.4 * age[i])
                x, y = p[i]
                c.save()
                c.translate(x, y)
                c.rotate(ang)
                c.set_source_rgba(*col, a)
                if b.kind == "rect":
                    sx = abs(math.cos(dt * 6 + i))  # flutter
                    c.rectangle(-L / 2, -b.wid[i] / 2 * (0.3 + sx), L, b.wid[i] * (0.3 + sx))
                    c.fill()
                else:
                    c.set_line_width(b.wid[i])
                    c.set_line_cap(cairo.LINE_CAP_ROUND)
                    c.move_to(-L / 2, 0)
                    c.line_to(L / 2, 0)
                    c.stroke()
                c.restore()
