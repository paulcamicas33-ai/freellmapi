"""Variant 2: 'When Is It Full?' - the ball grows a little on every bounce
inside a closed circle until it fills it completely."""
import math
import os
import sys

import cairo
import numpy as np

import audio as A
from engine import Ball, Ring, Shape, World, simulate
from fx import Particles, confetti
from render import (W, H, FPS, Writer, new_surface, rich_line, centered, rrect, background, vignette,
                    top_shade, bottom_shade, watermark, hsv, hexrgb, mixc, ease_back, ease_out, clamp,
                    set_font)

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
CX, CY = 540, 1000
R = 400          # container radius (px, centre of its stroke)
WALL = 10
R0 = 22
PINK = hexrgb("#FF5FA2")
WHITE = (1, 1, 1)


def make(dr, seed=2):
    rng = np.random.default_rng(seed)
    ring = Ring(0, Shape("circle", 0.0), R, 0.0, 0.0, WALL, None)
    ball = Ball((rng.uniform(-60, 60), 250), (rng.uniform(-700, 700), 1300), R0)
    w = World([ring], [ball], gravity=(0, 2100), collapse=False, breakable=False, vmax=1900, vmin=1000)
    inner = R - WALL / 2

    def grow(b, r, sp):
        if sp > 100:  # every bounce adds the same AREA (dr = % of the circle)
            b.r = inner * math.sqrt(min(1.0, (b.r / inner) ** 2 + dr / 100))
    w.on_bounce = grow
    return w, inner


def full_time(dr, limit=40):
    w, inner = make(dr)
    simulate(w, limit, stop=lambda w: w.balls[0].r >= inner - 0.5)
    return w.t if w.balls[0].r >= inner - 0.5 else None


def tune(target=23.5):
    lo, hi = 0.5, 8.0
    for _ in range(26):
        mid = (lo + hi) / 2
        ft = full_time(mid)
        if ft is None or ft > target:
            lo = mid
        else:
            hi = mid
    return hi


DR = float(os.environ.get("DR", "0.74"))  # % of area per bounce, chosen by scanning
world, INNER = make(DR)
frames = simulate(world, 34, stop=lambda w: w.balls[0].r >= INNER - 0.5)
tF = world.t
DUR = tF + 2.6
NF = int(DUR * FPS)
bounces = [e for e in world.events if e[0] == "bounce" and e[4] > 100]
btimes = np.array([e[1] for e in bounces])
# radius after each bounce (to colour / pitch it)
print(f"dr={DR:.3f}%  full at {tF:.2f}s  bounces={len(bounces)}  video {DUR:.2f}s")
fills = []
rr = R0
for e in bounces:
    rr = INNER * math.sqrt(min(1.0, (rr / INNER) ** 2 + DR / 100))
    fills.append((rr / INNER) ** 2)
fills = np.array(fills)

parts = Particles()
cols = [hexrgb(h) for h in ("#FF5FA2", "#FFC93C", "#4DD8FF", "#9B7BFF", "#5CFFB0", "#FFFFFF")]
parts.add(confetti(tF, (0, 0), 220, 5, cols, speed=(600, 1700), radius=INNER * 0.9))


def ball_col(nb):
    return hsv(0.92 + nb * 0.021, 0.62, 1.0)


def state(i):
    """Ball pos/radius at frame i (after its sub-steps), bounce count, squash."""
    t = i / FPS
    f = frames[min(i, len(frames) - 1)]
    p = f["balls"][0][0]
    nb = int(np.searchsorted(btimes, t, side="right"))
    r = R0 if nb == 0 else INNER * math.sqrt(fills[min(nb, len(fills)) - 1])
    return t, p, r, nb


def draw(i, surf, c):
    t, p, r, nb = state(i)
    full = t >= tF
    fill = (r / INNER) ** 2 if not full else 1.0
    bc = ball_col(nb)
    background(c, hexrgb("#150b1f"), hexrgb("#05040a"), glow_rgb=bc, glow_xy=(CX, CY), glow_r=760, glow_a=0.20)
    c.save()
    # shake on the final pop
    if full and t < tF + 0.45:
        a = 18 * (1 - (t - tF) / 0.45)
        rng = np.random.default_rng(i)
        c.translate(*rng.uniform(-a, a, 2))
    c.translate(CX, CY)
    # echo outlines from the last bounces (spirograph trail)
    j = nb
    for k in range(max(0, j - 26), j):
        e = bounces[k]
        age = t - e[1]
        if age > 2.2 or full:
            continue
        a = 0.55 * (1 - age / 2.2) ** 1.5
        fi = min(len(frames) - 1, int(e[1] * FPS))
        q = frames[fi]["balls"][0][0]
        rk = INNER * math.sqrt(fills[k])
        c.set_source_rgba(*ball_col(k + 1), a)
        c.set_line_width(2.5)
        c.arc(q[0], q[1], rk, 0, 2 * math.pi)
        c.stroke()
    # container
    if not full:
        g = 0.5 + 0.5 * math.exp(-max(0, t - (btimes[nb - 1] if nb else -9)) * 10)
        c.set_source_rgba(*bc, 0.18 + 0.25 * g)
        c.set_line_width(WALL * 3.5)
        c.arc(0, 0, R, 0, 2 * math.pi)
        c.stroke()
        c.set_source_rgba(*mixc(WHITE, bc, 0.25), 0.95)
        c.set_line_width(WALL)
        c.arc(0, 0, R, 0, 2 * math.pi)
        c.stroke()
        # fill-level ticks (25 / 50 / 75 %)
        for q in (0.25, 0.5, 0.75):
            rq = INNER * math.sqrt(q)
            on = fill >= q
            c.set_source_rgba(1, 1, 1, 0.22 if on else 0.08)
            c.set_line_width(2)
            c.set_dash([6, 10])
            c.arc(0, 0, rq, 0, 2 * math.pi)
            c.stroke()
        c.set_dash([])
        # the ball (squash right after a hit)
        sq = 1.0
        ang = 0.0
        if nb:
            e = bounces[nb - 1]
            age = t - e[1]
            if age < 0.09:
                sq = 1 - 0.12 * math.sin(math.pi * age / 0.09) * min(1, 60 / max(r, 1))
                q = frames[min(len(frames) - 1, int(e[1] * FPS))]["balls"][0][0]
                ang = math.atan2(q[1], q[0])
        c.save()
        c.translate(p[0], p[1])
        c.rotate(ang)
        c.scale(sq, 1 / sq)
        gr = cairo.RadialGradient(-r * 0.35, -r * 0.4, r * 0.05, 0, 0, r)
        gr.add_color_stop_rgb(0, *mixc(WHITE, bc, 0.25))
        gr.add_color_stop_rgb(0.7, *bc)
        gr.add_color_stop_rgb(1, *mixc(bc, (0, 0, 0), 0.35))
        c.set_source(gr)
        c.arc(0, 0, r, 0, 2 * math.pi)
        c.fill()
        c.restore()
        # little percentage inside the ball once it is big enough
        if r > 70:
            centered(c, f"{int(fill * 100)}%", p[0], p[1], min(150, r * 0.55), WHITE, alpha=0.95, stroke=6)
    else:
        u = t - tF
        # burst ring
        c.set_source_rgba(*bc, max(0, 1 - u / 0.7))
        c.set_line_width(40 * max(0, 1 - u / 0.7) + 2)
        c.arc(0, 0, INNER + 900 * ease_out(u / 0.7), 0, 2 * math.pi)
        c.stroke()
        c.set_source_rgba(*mixc(WHITE, bc, 0.3), 0.9)
        c.set_line_width(WALL)
        c.arc(0, 0, R, 0, 2 * math.pi)
        c.stroke()
    parts.draw(c, t)
    c.restore()
    if full and t < tF + 0.3:
        c.set_source_rgba(1, 1, 1, 0.8 * (1 - (t - tF) / 0.3) ** 2)
        c.paint()
    vignette(c, 0.5)
    top_shade(c, 520, 0.9, hexrgb("#07040c"))
    bottom_shade(c, 1440, 0.85, hexrgb("#05040a"))
    # title
    pop = 0.75 + 0.25 * ease_back(t / 0.35) if t < 0.35 else 1.0
    c.save()
    c.translate(W / 2, 290)
    c.scale(pop, pop)
    rich_line(c, [("When Is It", WHITE)], 0, -45, 96, stroke=10)
    rich_line(c, [("FULL", PINK), ("?", WHITE)], 0, 75, 128, stroke=12)
    c.restore()
    watermark(c, y=440, alpha=0.5)
    # bottom HUD: fill bar + bounce count
    bw, by = 700, 1500
    rrect(c, (W - bw) / 2, by, bw, 46, 23)
    c.set_source_rgba(1, 1, 1, 0.10)
    c.fill()
    if fill > 0.002:
        rrect(c, (W - bw) / 2, by, max(46, bw * fill), 46, 23)
        g = cairo.LinearGradient((W - bw) / 2, 0, (W + bw) / 2, 0)
        g.add_color_stop_rgb(0, *ball_col(0))
        g.add_color_stop_rgb(0.5, *ball_col(len(bounces) // 2))
        g.add_color_stop_rgb(1, *ball_col(len(bounces)))
        c.set_source(g)
        c.fill()
    lab = f"{int(fill * 100)}% FULL" if not full else "100% FULL!"
    rich_line(c, [(lab, WHITE)], W / 2, by + 36, 34, stroke=5, stroke_rgb=(0.05, 0.03, 0.08), shadow=False)
    rich_line(c, [("BOUNCES ", (0.7, 0.7, 0.8)), (f"{nb}", bc)], W / 2, by - 30, 50, stroke=6)
    if full:
        u = t - tF
        centered(c, "FULL!", W / 2, CY, 200, PINK, alpha=clamp(u / 0.12), scale=ease_back(u / 0.45), stroke=16)
        centered(c, f"after {len(bounces)} bounces", W / 2, CY + 150, 60, WHITE, alpha=clamp((u - 0.35) / 0.3), stroke=7)


def render(path, idx=None):
    surf, c = new_surface()
    if idx is not None:
        for i in idx:
            draw(i, surf, c)
            surf.write_to_png(f"{path}_{i:04d}.png")
        return
    w = Writer(path)
    for i in range(NF):
        draw(i, surf, c)
        w.write(surf)
    w.close()


def build_audio(path):
    n = int((DUR + 0.2) * A.SR)
    st = np.zeros((n, 2))
    rng = np.random.default_rng(3)
    notes = A.penta_notes(131, 660)
    last = {}
    last_any = -9
    pat = [0, 2, 4, 1, 3, 5, 2, 4]
    for k, e in enumerate(bounces):
        t = e[1]
        if t - last_any < 0.075:
            continue
        idx = min(len(notes) - 1, int(fills[k] * 8) + pat[k % len(pat)] % 5)
        if t - last.get(idx, -9) < 0.13:
            idx = (idx + 2) % len(notes)
            if t - last.get(idx, -9) < 0.13:
                continue
        last[idx] = t
        last_any = t
        f = notes[idx] * (1 + rng.uniform(-0.006, 0.006))
        pan = float(rng.uniform(-0.5, 0.5))
        vel = 0.55 + 0.25 * min(1, e[4] / 1400)
        A.place(st, A.kalimba(f, vel * 0.8), t, pan)
        A.place(st, A.marimba(f / 2 if f > 260 else f, vel * 0.35, bright=0.6), t, -pan)
        # soft rubbery 'pop' of growth
        A.place(st, A.woodblock(220 + 400 * fills[k], 0.08), t, pan)
    # rising tension in the last seconds: soft air swell + heartbeat
    env = np.zeros(n)
    s0 = int((tF - 5) * A.SR)
    env[s0:int(tF * A.SR)] = np.linspace(0, 0.05, int(tF * A.SR) - s0) ** 1.5 / 0.05 ** 0.5
    st[:, 0] += A.air(n, env, 21)
    st[:, 1] += A.air(n, env, 22)
    A.place(st, A.riser(2.0, 0.12), tF - 2.0)
    # the pop + resolution chord
    A.place(st, A.boom(0.9, 44), tF)
    A.place(st, A.crack(0.9, 0.6, seed=9), tF)
    A.place(st, A.chord([130.8, 196.0, 261.6, 329.6, 392.0, 523.3], 0.5, inst=A.marimba, roll=0.03), tF + 0.02)
    A.place(st, A.chord([523.3, 659.3], 0.3, inst=A.glass, roll=0.1), tF + 0.2)
    p = A.pad(DUR + 0.2, [87.3, 130.8, 196.0], 0.045)
    st += p[:n, None]
    st = A.reverb(st, 0.22)
    st, L = A.master(st)
    k = int(0.005 * A.SR)
    st[:k] *= np.linspace(0, 1, k)[:, None]
    st[-int(0.4 * A.SR):] *= np.linspace(1, 0, int(0.4 * A.SR))[:, None]
    A.write_wav(path, st)
    return L


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    mode = sys.argv[1] if len(sys.argv) > 1 else "render"
    if mode == "preview":
        os.makedirs(f"{OUT}/prev2", exist_ok=True)
        ts = [0.3, 2, 6, 10, 14, 18, 21, tF - 0.5, tF + 0.15, tF + 0.6, DUR - 0.1]
        render(f"{OUT}/prev2/f", [min(NF - 1, int(x * FPS)) for x in ts])
    else:
        L = build_audio(f"{OUT}/v2.wav")
        render(f"{OUT}/v2_silent.mp4")
        A.mux(f"{OUT}/v2_silent.mp4", f"{OUT}/v2.wav", f"{OUT}/02_when_is_it_full.mp4")
        print(A.ebur128(f"{OUT}/02_when_is_it_full.mp4"))
