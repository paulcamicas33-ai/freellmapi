"""Variant 4: 'Can the Ball Escape All 200 Shapes?' - squares, triangles, stars, pastel."""
import bisect
import math
import os
import sys

import cairo
import numpy as np

import audio as A
from engine import simulate, rot
from fx import Particles, Burst, confetti
from render import (W, H, FPS, Writer, new_surface, rich_line, centered, rrect, hexrgb, mixc, ease_back,
                    ease_out, ease_in_out, clamp, set_font, watermark)
import v4_config as C

SEED = int(os.environ.get("SEED", "29"))
NT = int(os.environ.get("NT", "200"))
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
CX, CY = 540, 1010
INK = hexrgb("#2B2140")
PINK = hexrgb("#FF6FA5")
PASTEL = {"square": [hexrgb(h) for h in ("#FFB3C7", "#FFC9A8", "#FFD6E0")],
          "triangle": [hexrgb(h) for h in ("#9FE3C8", "#B5EAD7", "#8FD9E8")],
          "star": [hexrgb(h) for h in ("#C7B6F2", "#B9C6FF", "#E2C2FF")],
          "circle": [hexrgb("#FFC857")]}
WHITE = (1, 1, 1)

world = C.make_world(SEED, NT)
frames = simulate(world, 34.0)
breaks = [e for e in world.events if e[0] == "break"]
bt = [e[1] for e in breaks]
if len(bt) >= NT:
    tL, tE = bt[NT - 2], bt[NT - 1]
else:
    tL, tE = 99, 99
DUR = min(34.0, tE + 2.5)
NF = int(DUR * FPS)
print(f"seed {SEED}: last shape at {tL:.2f}s, escape {tE:.2f}s, video {DUR:.2f}s, breaks {len(bt)}")


def col(r):
    pal = PASTEL[r.shape.kind]
    return pal[r.idx % len(pal)]


def outline_pts(r, S, ang):
    R = rot(ang)
    return (r.shape.path * S) @ R.T


parts = Particles(drag=2.2)
for e in breaks:
    r, S, ang = e[3], e[5], e[6]
    P = outline_pts(r, S, ang)
    rng = np.random.default_rng(r.idx)
    n = 22 if r.special else 7
    idx = rng.integers(0, len(P) - 1, n)
    pos = P[idx]
    d = pos / (np.linalg.norm(pos, axis=1, keepdims=True) + 1e-9)
    sp = rng.uniform(200, 520 if r.special else 380, n)
    vel = d * sp[:, None] + rng.normal(0, 60, (n, 2))
    b = Burst(e[1], pos, vel, mixc(col(r), INK, 0.12), rng.uniform(0.5, 0.95, n), rng.uniform(18, 30, n),
              rng.uniform(5, 7, n), rng.uniform(-8, 8, n))
    seg = P[np.minimum(idx + 1, len(P) - 1)] - P[idx]
    b.ang0 = np.arctan2(seg[:, 1], seg[:, 0])
    parts.add(b)
parts.add(confetti(tE, (0, 0), 180, 8, [c for v in PASTEL.values() for c in v] + [PINK], radius=280))


def zoom_series():
    need = []
    for f in frames:
        nb, sc = f["nb"], math.exp(f["ls"])
        if nb < NT:
            S = world.rings[nb].rho * sc
        else:
            S = 400
        bd = max([math.hypot(*s[0]) for s in f["sub"]] + [math.hypot(*f["balls"][0][0])])
        need.append(min(1.0, 485.0 / max(0.62 * S, bd + 90)))
    z, cur = [], need[0]
    for i, nd in enumerate(need):
        tgt = min(need[i:i + 6])
        cur = cur + (tgt - cur) * (0.35 if tgt < cur else 0.07)
        z.append(min(cur, nd))
    return z


ZOOM = zoom_series()


def draw(i, surf, c):
    t = i / FPS
    f = frames[min(i, len(frames) - 1)]
    nb, sc = f["nb"], math.exp(f["ls"])
    cur = world.rings[min(nb, NT - 1)]
    cc = col(cur)
    # light pastel background that slowly shifts with the current shape colour
    g = cairo.LinearGradient(0, 0, 0, H)
    g.add_color_stop_rgb(0, *mixc(hexrgb("#FFF6EE"), cc, 0.10))
    g.add_color_stop_rgb(1, *mixc(hexrgb("#F1E9FF"), cc, 0.22))
    c.set_source(g)
    c.paint()
    rg = cairo.RadialGradient(CX, CY, 0, CX, CY, 700)
    rg.add_color_stop_rgba(0, 1, 1, 1, 0.7)
    rg.add_color_stop_rgba(1, 1, 1, 1, 0)
    c.set_source(rg)
    c.paint()
    z = ZOOM[min(i, len(ZOOM) - 1)]
    if tL <= t < tE + 0.1:
        z *= 1 + 0.18 * ease_in_out((t - tL) / 1.3)
    elif t >= tE:
        z *= 1.18 - 0.18 * ease_in_out((t - tE) / 0.9)
    shake = 0
    if tE <= t < tE + 0.45:
        shake = 14 * (1 - (t - tE) / 0.45)
    rng = np.random.default_rng(i)
    sx, sy = rng.uniform(-shake, shake, 2) if shake else (0, 0)
    c.save()
    c.translate(CX + sx, CY + sy)
    c.scale(z, z)
    c.set_line_join(cairo.LINE_JOIN_ROUND)
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    vis = []
    for k in range(nb, NT):
        r = world.rings[k]
        S = r.rho * sc
        if S * z * r.shape.inr > 1150 or k - nb > 60:
            break
        vis.append((k, r, S))
    for k, r, S in reversed(vis):
        d = k - nb
        P = outline_pts(r, S, r.angle(t))
        a = 1.0 if d == 0 else max(0.5, 0.95 - 0.025 * d)
        cl = col(r)
        # soft shadow
        c.move_to(*(P[0] + [0, 6]))
        for p in P[1:]:
            c.line_to(*(p + [0, 6]))
        c.set_source_rgba(*INK, 0.08 * a)
        c.set_line_width(r.width + 2)
        c.stroke()
        c.move_to(*P[0])
        for p in P[1:]:
            c.line_to(*p)
        if r.special:
            c.set_source_rgba(*cl, 0.35 + 0.15 * math.sin(t * 9))
            c.set_line_width(30)
            c.stroke_preserve()
        c.set_source_rgba(*(mixc(cl, INK, 0.25) if d == 0 else mixc(cl, INK, 0.08)), a)
        c.set_line_width(r.width * (1.4 if d == 0 else 1.0) / max(z, 0.55))
        c.stroke()
    parts.draw(c, t)
    if tE <= t < tE + 1.0:
        u = (t - tE)
        c.set_source_rgba(*PINK, 0.8 * (1 - u))
        c.set_line_width(24 * (1 - u) + 2)
        c.arc(0, 0, 300 + 1100 * ease_out(u), 0, 2 * math.pi)
        c.stroke()
    # trail + ball
    pts = []
    for fj in range(max(0, i - 5), i + 1):
        pts += [s[0] for s in frames[min(fj, len(frames) - 1)]["sub"]]
    pts = pts[-15:]
    b = world.balls[0]
    for j, p in enumerate(pts):
        u = (j + 1) / len(pts)
        c.set_source_rgba(*PINK, 0.28 * u)
        c.arc(p[0], p[1], b.r * (0.3 + 0.6 * u), 0, 2 * math.pi)
        c.fill()
    p = f["balls"][0][0]
    c.set_source_rgba(*INK, 0.15)
    c.arc(p[0] + 3, p[1] + 6, b.r, 0, 2 * math.pi)
    c.fill()
    gr = cairo.RadialGradient(p[0] - 4, p[1] - 5, 1, p[0], p[1], b.r)
    gr.add_color_stop_rgb(0, 1, 0.85, 0.92)
    gr.add_color_stop_rgb(1, *PINK)
    c.set_source(gr)
    c.arc(p[0], p[1], b.r, 0, 2 * math.pi)
    c.fill()
    c.restore()
    if tE <= t < tE + 0.3:
        c.set_source_rgba(1, 1, 1, 0.8 * (1 - (t - tE) / 0.3) ** 2)
        c.paint()
    # top band for the title
    tg = cairo.LinearGradient(0, 0, 0, 560)
    tg.add_color_stop_rgba(0, 1, 0.98, 0.96, 0.95)
    tg.add_color_stop_rgba(0.65, 1, 0.98, 0.96, 0.75)
    tg.add_color_stop_rgba(1, 1, 0.98, 0.96, 0)
    c.set_source(tg)
    c.rectangle(0, 0, W, 560)
    c.fill()
    pop = 0.75 + 0.25 * ease_back(t / 0.35) if t < 0.35 else 1.0
    c.save()
    c.translate(W / 2, 300)
    c.scale(pop, pop)
    rich_line(c, [("Can the Ball Escape", INK)], 0, -40, 84, stroke=10, stroke_rgb=WHITE, shadow=False)
    rich_line(c, [("All ", INK), (f"{NT} Shapes", PINK), ("?", INK)], 0, 62, 94, stroke=10, stroke_rgb=WHITE,
              shadow=False)
    c.restore()
    set_font(c, 34)
    c.set_source_rgba(*INK, 0.45)
    ext = c.text_extents("@zenrank")
    c.move_to((W - ext.x_advance) / 2, 425)
    c.show_text("@zenrank")
    # counter pill with the current shape icon
    shown = min(NT, nb + 1) if t < tE else NT
    pw, ph, py = 640, 118, 1500
    bump = 1 + 0.22 * max(0.0, 1 - (t - tE) / 0.5) if t >= tE else 1.0
    c.save()
    c.translate(W / 2, py)
    c.scale(bump, bump)
    rrect(c, -pw / 2, -ph / 2, pw, ph, ph / 2)
    c.set_source_rgba(1, 1, 1, 0.92)
    c.fill_preserve()
    c.set_source_rgba(*mixc(cc, INK, 0.2), 1)
    c.set_line_width(5)
    c.stroke()
    # icon of current shape
    if t < tE:
        ic = world.rings[min(nb, NT - 1)]
        Pi = (ic.shape.closed * 34) @ rot(t * 1.2).T + [-pw / 2 + 80, 0]
        c.move_to(*Pi[0])
        for q in Pi[1:]:
            c.line_to(*q)
        c.close_path()
        c.set_source_rgb(*col(ic))
        c.fill_preserve()
        c.set_source_rgb(*mixc(col(ic), INK, 0.4))
        c.set_line_width(3)
        c.stroke()
    lab = [("SHAPE ", mixc(INK, WHITE, 0.35)), (f"{shown}", PINK), (f" / {NT}", INK)] if t < tE else \
        [(f"{NT} / {NT} ", PINK), ("ESCAPED", INK)]
    rich_line(c, lab, 30 if t < tE else 0, 22, 58, shadow=False)
    c.restore()
    if tL <= t < tE:
        u = t - tL
        centered(c, "LAST ONE!", W / 2, 590, 76, PINK, alpha=clamp(u / 0.3),
                 scale=ease_back(u / 0.4) * (1 + 0.04 * math.sin(t * 10)), stroke=10, stroke_rgb=WHITE)
    if t >= tE:
        u = t - tE
        centered(c, "ESCAPED!", W / 2, CY, 168, PINK, alpha=clamp(u / 0.12), scale=ease_back(u / 0.45), stroke=16,
                 stroke_rgb=WHITE)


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
    rng = np.random.default_rng(9)
    notes = A.penta_notes(131, 660)
    inst = {"square": A.marimba, "triangle": A.kalimba, "star": A.glass, "circle": A.glass}
    last, last_any = {}, -9
    pat = [0, 2, 4, 2, 1, 3, 5, 3]
    pi = 0
    for e in world.events:
        if e[0] != "bounce" or e[4] < 150 or e[1] >= DUR:
            continue
        t, r = e[1], e[3]
        if t - last_any < 0.11:
            continue
        prog = r.idx / NT
        k = min(len(notes) - 1, int(prog * 7) + pat[pi % len(pat)])
        if r.special:
            k = min(len(notes) - 1, [10, 12, 9, 11][pi % 4])
        pi += 1
        if t - last.get(k, -9) < 0.13:
            continue
        last[k] = t
        last_any = t
        pan = float(np.clip(e[2].p[0] / 500, -0.7, 0.7))
        A.place(st, inst[r.shape.kind](notes[k] * (1 + rng.uniform(-0.006, 0.006)), 0.5), t, pan)
    runs = A.penta_notes(262, 660)
    lb, chain = -9, 0
    for j, e in enumerate(breaks):
        t, r = e[1], e[3]
        if r.special:
            continue
        if t - lb > 0.3:
            chain = 0
        if t - lb >= 0.07:
            A.place(st, A.crack(0.16, 0.8, seed=j), t, 0.2)
            A.place(st, A.woodblock(runs[chain % len(runs)], 0.11), t, -0.2)
            chain += 1
            lb = t
    tt, gap = tL + 0.2, 0.85
    while tt < tE - 0.15:
        A.place(st, A.heartbeat(0.5), tt)
        gap = max(0.48, gap * 0.94)
        tt += gap
    A.place(st, A.riser(1.5, 0.1), tE - 1.5)
    A.place(st, A.boom(0.85, 48), tE)
    A.place(st, A.crack(0.7, 0.7, seed=3), tE)
    A.place(st, A.chord([146.8, 185.0, 220.0, 293.7, 370.0, 440.0], 0.5, roll=0.035), tE + 0.02)
    A.place(st, A.chord([587.3, 659.3], 0.28, inst=A.glass, roll=0.11), tE + 0.2)
    p = A.pad(DUR + 0.2, [73.4, 110.0, 164.8], 0.045)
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
        os.makedirs(f"{OUT}/prev4", exist_ok=True)
        ts = [float(x) for x in sys.argv[2:]] or [0.3, 1, 3, 6, 9, 12, 15, tL - 0.5, tL + 1, tE + 0.15, tE + 0.6, DUR - 0.1]
        render(f"{OUT}/prev4/f", [min(NF - 1, int(x * FPS)) for x in ts])
    else:
        build_audio(f"{OUT}/v4.wav")
        render(f"{OUT}/v4_silent.mp4")
        A.mux(f"{OUT}/v4_silent.mp4", f"{OUT}/v4.wav", f"{OUT}/04_escape_shapes_pastel.mp4")
        print(A.ebur128(f"{OUT}/04_escape_shapes_pastel.mp4"))
