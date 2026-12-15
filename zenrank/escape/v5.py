"""Variant 5 (ZenRank ranking): 'Which Ball Breaks the Most Rings?'
5 balls share the rings; each ring goes to the ball that breaks it. Every 4.5 s
the ball with the fewest rings is out (rank 5 -> 2); the last one breaks the final
ring and takes #1. The ranking on the left fills from 5 up to 1."""
import bisect
import math
import os
import sys

import cairo
import numpy as np

import audio as A
from fx import Particles, ring_shards, confetti, Burst
from render import (W, H, FPS, Writer, new_surface, rich_line, centered, rrect, background, vignette,
                    glow_ball, top_shade, bottom_shade, watermark, hexrgb, mixc, ease_back, ease_out,
                    ease_in_out, clamp, set_font)
import v5_config as C

SEED = 118
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
CX, CY = 660, 1010
WHITE = (1, 1, 1)
GOLD = hexrgb("#FFC93C")
COLS = [hexrgb(h) for h in ("#FF4D5E", "#3DB8FF", "#4BE38A", "#FFD43B", "#B07BFF")]
NAMES = C.NAMES

world, frames, elim, final_score = C.run(SEED, 32.0, full=True)
breaks = [e for e in world.events if e[0] == "break"]
bt = [e[1] for e in breaks]
tE = bt[-1]
tL = bt[-2]
WINNER = [j for j in range(5) if j not in [e[1] for e in elim]][0]
final_score = list(frames[int(tE * FPS) + 1]['score'])
DUR = tE + 2.6
NF = int(DUR * FPS)
frames = frames[:NF] if len(frames) >= NF else frames
print(f"final ring at {tE:.2f}s, winner {NAMES[WINNER]}, elim {[(round(e[0],2), NAMES[e[1]], e[2]) for e in elim]},"
      f" scores {final_score}, video {DUR:.2f}s")
ELIM_T = {e[1]: e[0] for e in elim}
RANK = {e[1]: 5 - n for n, e in enumerate(elim)}
RANK[WINNER] = 1
bidx = {id(b): j for j, b in enumerate(world.balls)}


def frame(i):
    return frames[min(i, len(frames) - 1)]


def slot_xy(rank):
    return 150, 640 + (rank - 1) * 150


parts = Particles()
for e in breaks:
    j = bidx[id(e[2])]
    r = e[3]
    if r.special:
        parts.add(ring_shards(e[1], e[5], e[6], r.shape.gap_width, GOLD, 60, 7, speed=(300, 900), life=(0.9, 1.6),
                              length=34))
    else:
        parts.add(ring_shards(e[1], e[5], e[6], r.shape.gap_width, mixc(COLS[j], WHITE, 0.25), 6, r.idx))
for t0, j, sc, _ in elim:
    p = frame(int(t0 * FPS))["balls"][j][0]
    parts.add(confetti(t0, p, 40, j + 11, [COLS[j], WHITE], speed=(200, 700), life=(0.6, 1.1)))
parts.add(confetti(tE, (0, 0), 170, 3, COLS + [GOLD, WHITE], radius=230))


def zoom_series():
    need, z = [], []
    for f in frames:
        nb, off = f["nb"], f["offset"]
        S = world.rings[min(nb, C.NR - 1)].rho - off if nb < C.NR else 250
        bd = max([math.hypot(*b[0]) for b in f["balls"] if b[3]] + [0])
        need.append(min(1.0, 360.0 / max(S + 16, bd + 40)))
    cur = need[0]
    for i, nd in enumerate(need):
        tgt = min(need[i:i + 6])
        cur = cur + (tgt - cur) * (0.35 if tgt < cur else 0.07)
        z.append(min(cur, nd))
    return z


ZOOM = zoom_series()


def scores_at(i):
    return frame(i).get("score", [0] * 5)


def draw(i, surf, c):
    t = i / FPS
    f = frame(i)
    nb, off = f["nb"], f["offset"]
    sc = scores_at(i)
    background(c, hexrgb("#081016"), hexrgb("#0c0a18"), glow_rgb=hexrgb("#2a6f86"), glow_xy=(CX, CY), glow_r=700,
               glow_a=0.18)
    z = ZOOM[min(i, len(ZOOM) - 1)]
    if tL <= t < tE + 0.1:
        z *= 1 + 0.25 * ease_in_out((t - tL) / 1.3)
    elif t >= tE:
        z *= 1.25 - 0.25 * ease_in_out((t - tE) / 0.9)
    c.save()
    c.translate(CX, CY)
    c.scale(z, z)
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    for k in range(min(nb, C.NR), C.NR):
        r = world.rings[k]
        S = r.rho - off
        if S * z > 1250 or k - nb > 60:
            break
        d = k - nb
        a = 0.95 if d == 0 else max(0.22, 0.8 - 0.035 * d)
        ang = r.angle(t)
        g = r.shape.gap_width
        col = GOLD if r.special else mixc(hexrgb("#BFD3E6"), hexrgb("#7FA7C9"), min(1, d / 12))
        if r.special:
            c.set_source_rgba(*GOLD, 0.25 + 0.12 * math.sin(t * 9))
            c.set_line_width(32)
            c.arc(0, 0, S, ang + g / 2, ang + 2 * math.pi - g / 2)
            c.stroke()
        c.set_source_rgba(*col, a)
        c.set_line_width(r.width * (1.5 if d == 0 and not r.special else 1.0))
        c.arc(0, 0, S, ang + g / 2, ang + 2 * math.pi - g / 2)
        c.stroke()
    parts.draw(c, t)
    if tE <= t < tE + 1.0:
        u = t - tE
        c.set_source_rgba(*GOLD, 0.9 * (1 - u))
        c.set_line_width(24 * (1 - u) + 2)
        c.arc(0, 0, 260 + 1000 * ease_out(u), 0, 2 * math.pi)
        c.stroke()
    for j, b in enumerate(world.balls):
        alive = f["balls"][j][3]
        if not alive:
            continue
        pts = []
        for fj in range(max(0, i - 5), i + 1):
            pts += [s[j] for s in frame(fj)["sub"]]
        pts = pts[-14:]
        for q, p in enumerate(pts):
            u = (q + 1) / max(1, len(pts))
            c.set_source_rgba(*COLS[j], 0.32 * u)
            c.arc(p[0], p[1], b.r * (0.3 + 0.6 * u), 0, 2 * math.pi)
            c.fill()
        p = f["balls"][j][0]
        glow_ball(c, p[0], p[1], b.r * 1.15, COLS[j], core=mixc(WHITE, COLS[j], 0.35), glow=2.8, glow_a=0.6)
    c.restore()
    if tE <= t < tE + 0.3:
        c.set_source_rgba(1, 1, 1, 0.7 * (1 - (t - tE) / 0.3) ** 2)
        c.paint()
    vignette(c, 0.45)
    top_shade(c, 560, 0.92, hexrgb("#060a10"))
    bottom_shade(c, 1430, 0.85, hexrgb("#060a10"))

    # title
    pop = 0.75 + 0.25 * ease_back(t / 0.35) if t < 0.35 else 1.0
    c.save()
    c.translate(W / 2, 290)
    c.scale(pop, pop)
    rich_line(c, [("Which Ball Breaks", WHITE)], 0, -40, 84, stroke=10)
    rich_line(c, [("the ", WHITE), ("Most Rings", GOLD), ("?", WHITE)], 0, 62, 92, stroke=10)
    c.restore()
    watermark(c, y=430, alpha=0.5)

    # elimination timer
    nxt = next((te for te in C.ELIM if te > t), None)
    if nxt is not None:
        prev = max([0.0] + [te for te in C.ELIM if te <= t])
        u = (t - prev) / (nxt - prev)
        bw = 520
        rrect(c, (W - bw) / 2, 478, bw, 16, 8)
        c.set_source_rgba(1, 1, 1, 0.12)
        c.fill()
        rrect(c, (W - bw) / 2, 478, max(16, bw * (1 - u)), 16, 8)
        c.set_source_rgba(*mixc(hexrgb("#FF4D5E"), GOLD, 1 - u), 0.95)
        c.fill()
        left = nxt - t
        a = 1.0 if left > 1.5 else 0.6 + 0.4 * math.sin(t * 14)
        rich_line(c, [("NEXT OUT IN ", (0.8, 0.82, 0.9)), (f"{left:.1f}s", WHITE)], W / 2, 540, 40, shadow=False,
                  alpha=a)
    elif t < tE:
        a = 0.6 + 0.4 * math.sin(t * 10)
        rich_line(c, [("LAST BALL: ", (0.85, 0.85, 0.9)), ("BREAK THE FINAL RING", GOLD)], W / 2, 540, 38,
                  shadow=False, alpha=a)

    # ranking panel (fills from #5 up to #1)
    px, py, pw, ph = 28, 575, 250, 760
    rrect(c, px, py, pw, ph, 28)
    c.set_source_rgba(0.03, 0.05, 0.08, 0.72)
    c.fill_preserve()
    c.set_source_rgba(1, 1, 1, 0.12)
    c.set_line_width(2)
    c.stroke()
    for rank in range(1, 6):
        sx, sy = slot_xy(rank)
        owner = next((j for j, rk in RANK.items() if rk == rank), None)
        tin = ELIM_T.get(owner, tE) if owner is not None else 99
        filled = t >= tin + 0.55
        centered(c, f"#{rank}", 72, sy, 46, GOLD if rank == 1 else (0.75, 0.78, 0.88), stroke=0)
        if not filled:
            c.set_source_rgba(1, 1, 1, 0.18)
            c.set_line_width(3)
            c.set_dash([10, 10])
            c.arc(150, sy, 26, 0, 2 * math.pi)
            c.stroke()
            c.set_dash([])
            continue
        u = clamp((t - tin - 0.55) / 0.3)
        glow_ball(c, 150, sy, 22 * ease_back(u), COLS[owner], core=mixc(WHITE, COLS[owner], 0.35), glow=2.2)
        final = sc[owner] if owner != WINNER else final_score[owner]
        centered(c, f"{final}", 222, sy, 46, WHITE, alpha=u, stroke=0)
        if rank == 1:
            # crown
            c.save()
            c.translate(150, sy - 42)
            c.move_to(-22, 8)
            c.line_to(-22, -10)
            c.line_to(-11, 0)
            c.line_to(0, -16)
            c.line_to(11, 0)
            c.line_to(22, -10)
            c.line_to(22, 8)
            c.close_path()
            c.set_source_rgba(*GOLD, u)
            c.fill()
            c.restore()
    centered(c, "RINGS", 222, py + ph - 30, 26, (0.6, 0.65, 0.75), stroke=0)
    # flying icon from the arena to its slot
    for j, rk in RANK.items():
        tin = ELIM_T.get(j, tE)
        if tin <= t < tin + 0.55:
            u = ease_in_out((t - tin) / 0.55)
            p = frame(int(tin * FPS))["balls"][j][0]
            zz = ZOOM[min(int(tin * FPS), len(ZOOM) - 1)]
            x0, y0 = CX + p[0] * zz, CY + p[1] * zz
            x1, y1 = slot_xy(rk)
            x = x0 + (x1 - x0) * u
            y = y0 + (y1 - y0) * u - 160 * math.sin(math.pi * u)
            glow_ball(c, x, y, 14 + 10 * u, COLS[j], core=mixc(WHITE, COLS[j], 0.35))
    # live score chips
    cw, cy0 = 176, 1520
    for j in range(5):
        x = 50 + j * (cw + 20) + cw / 2 - 40
        out = j in ELIM_T and t >= ELIM_T[j]
        rrect(c, x - cw / 2 + 40, cy0 - 40, cw, 80, 26)
        c.set_source_rgba(*(mixc(COLS[j], (0, 0, 0), 0.55) if not out else (0.12, 0.12, 0.15)), 0.9)
        c.fill()
        c.arc(x - cw / 2 + 78, cy0, 16, 0, 2 * math.pi)
        c.set_source_rgba(*(COLS[j] if not out else (0.35, 0.35, 0.4)), 1)
        c.fill()
        val = sc[j] if not out else final_score[j]
        rich_line(c, [(f"{val}", WHITE if not out else (0.5, 0.5, 0.55))], x + 70, cy0 + 17, 46, shadow=False)
        if out:
            c.set_source_rgba(1, 0.3, 0.35, 0.9)
            c.set_line_width(5)
            c.move_to(x - cw / 2 + 64, cy0 - 14)
            c.line_to(x - cw / 2 + 92, cy0 + 14)
            c.move_to(x - cw / 2 + 92, cy0 - 14)
            c.line_to(x - cw / 2 + 64, cy0 + 14)
            c.stroke()
    # 'X OUT' callouts
    for te, j, s_, _ in elim:
        if te <= t < te + 1.1:
            u = t - te
            centered(c, f"{NAMES[j]} OUT", CX, 760, 82, COLS[j], alpha=clamp(1 - (u - 0.8) / 0.3),
                     scale=ease_back(u / 0.35), stroke=10)
    if t >= tE:
        u = t - tE
        centered(c, f"{NAMES[WINNER]} IS #1", CX, CY, 110, COLS[WINNER], alpha=clamp(u / 0.12),
                 scale=ease_back(u / 0.45), stroke=12)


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
    rng = np.random.default_rng(5)
    notes = A.penta_notes(130, 660)
    inst = [A.marimba, A.glass, A.kalimba, A.woodblock, A.pluck]
    gain = [0.5, 0.42, 0.5, 0.45, 0.55]
    reg = [0, 3, 2, 4, 1]
    pans = [-0.6, -0.3, 0.0, 0.3, 0.6]
    cache = {}

    def snd(j, k):
        if (j, k) not in cache:
            cache[(j, k)] = inst[j](notes[k], gain[j])
        return cache[(j, k)]

    last_any = -9
    last = {}
    for e in world.events:
        if e[0] != "bounce" or e[4] < 160 or e[1] >= DUR:
            continue
        t = e[1]
        j = bidx[id(e[2])]
        if t - last_any < 0.11:
            continue
        k = min(len(notes) - 1, reg[j] + int(rng.integers(0, 5)) + int(min(1, t / tE) * 3))
        if t - last.get((j, k), -9) < 0.13:
            continue
        last[(j, k)] = t
        last_any = t
        A.place(st, snd(j, k) * (1 + 0 * rng.uniform()), t, pans[j])
    lb = -9
    for e in breaks:
        t = e[1]
        j = bidx[id(e[2])]
        if e[3].special:
            continue
        if t - lb >= 0.07:
            A.place(st, A.crack(0.14, 1.0, seed=e[3].idx), t, pans[j])
            k = min(len(notes) - 1, 7 + reg[j] % 5)
            A.place(st, snd(j, k) * 0.5, t + 0.01, pans[j])
            lb = t
    for te, j, s_, _ in elim:
        A.place(st, A.boom(0.35, 60), te)
        A.place(st, A.chord([notes[6], notes[4], notes[2]], 0.3, inst=inst[j], roll=0.07), te + 0.05, )
        A.place(st, A.riser(1.0, 0.05), te - 1.0)
    tt, gap = tL + 0.2, 0.85
    while tt < tE - 0.15:
        A.place(st, A.heartbeat(0.5), tt)
        gap = max(0.48, gap * 0.94)
        tt += gap
    A.place(st, A.riser(1.5, 0.1), tE - 1.5)
    A.place(st, A.boom(0.9, 46), tE)
    A.place(st, A.crack(0.7, 0.8, seed=5), tE)
    A.place(st, A.chord([130.8, 164.8, 196.0, 261.6, 329.6, 392.0], 0.5, roll=0.035), tE + 0.02)
    A.place(st, A.chord([523.3, 659.3], 0.28, inst=A.glass, roll=0.11), tE + 0.2)
    p = A.pad(DUR + 0.2, [65.4, 98.0, 146.8], 0.045)
    st += p[:n, None]
    st = A.reverb(st, 0.2)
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
        os.makedirs(f"{OUT}/prev5", exist_ok=True)
        ts = [float(x) for x in sys.argv[2:]] or [0.3, 3, 5.2, 5.9, 9, 10.2, 14.3, 18.8, 21, tE + 0.2, tE + 0.9,
                                                    DUR - 0.1]
        render(f"{OUT}/prev5/f", [min(NF - 1, int(x * FPS)) for x in ts])
    else:
        build_audio(f"{OUT}/v5.wav")
        render(f"{OUT}/v5_silent.mp4")
        A.mux(f"{OUT}/v5_silent.mp4", f"{OUT}/v5.wav", f"{OUT}/05_ranking_most_rings.mp4")
        print(A.ebur128(f"{OUT}/05_ranking_most_rings.mp4"))
