"""Variant 3: 'x4 vs x5 - Which Breaks All Lines First?' (two arenas, 4 vs 5 balls)."""
import bisect
import math
import os
import sys

import cairo
import numpy as np

import audio as A
from engine import simulate
from fx import Particles, ring_shards, confetti
from render import (W, H, FPS, Writer, new_surface, rich_line, centered, rrect, background, vignette,
                    glow_ball, hsv, hexrgb, mixc, ease_back, ease_out, ease_in_out, clamp, set_font,
                    text_width, watermark)
from v3_config import arena, LINES, BASE, SP

SEED = 95
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
WHITE = (1, 1, 1)
RED = hexrgb("#FF4D5E")
BLUE = hexrgb("#3DB8FF")
YEL = hexrgb("#FFD84A")

TEAMS = []
for name, nb, col, cy, y0, y1, hue0, hue1, seed in (
        ("×4", 4, RED, 800, 470, 1112, 0.97, 1.10, SEED * 2 + 1),
        ("×5", 5, BLUE, 1430, 1118, 1760, 0.50, 0.66, SEED * 2 + 2)):
    w = arena(seed, nb)
    fr = simulate(w, 32.0)
    br = [e for e in w.events if e[0] == "break"]
    TEAMS.append(dict(name=name, n=nb, col=col, cy=cy, y0=y0, y1=y1, hue=(hue0, hue1), world=w, frames=fr,
                      breaks=br, bt=[e[1] for e in br]))
fin = [T["bt"][LINES - 1] if len(T["bt"]) >= LINES else 99 for T in TEAMS]
WIN = int(np.argmin(fin))
TW = fin[WIN]
DUR = TW + 2.6
NF = int(DUR * FPS)
FREEZE = int(TW * FPS)
print(f"winner {TEAMS[WIN]['name']} at {TW:.2f}s, other at {fin[1 - WIN]:.2f}s, video {DUR:.2f}s")


def rcol(T, k):
    h0, h1 = T["hue"]
    return hsv(h0 + (h1 - h0) * k / LINES, 0.72, 1.0)


for ti, T in enumerate(TEAMS):
    P = Particles()
    for e in T["breaks"]:
        if e[1] > TW + 0.01:
            continue
        r = e[3]
        P.add(ring_shards(e[1], e[5], e[6], r.shape.gap_width, rcol(T, r.idx), 9, r.idx * 7 + ti,
                          speed=(120, 380), length=20))
    if ti == WIN:
        P.add(confetti(TW, (0, 0), 140, 4, [YEL, WHITE, T["col"], mixc(T["col"], WHITE, 0.5)],
                       speed=(400, 1200), radius=BASE))
    T["parts"] = P


def zoom_series(T):
    need = []
    w = T["world"]
    for f in T["frames"]:
        nb = f["nb"]
        S = w.rings[min(nb, LINES - 1)].rho - f["offset"] if nb < LINES else BASE
        bd = max([math.hypot(*b[0]) for b in f["balls"]] + [0])
        need.append(min(1.0, 285.0 / max(S + 14, bd + 26)))
    z, cur = [], need[0]
    for i, nd in enumerate(need):
        tgt = min(need[i:i + 6])
        cur = cur + (tgt - cur) * (0.35 if tgt < cur else 0.08)
        cur = min(cur, nd)
        z.append(cur)
    return z


for T in TEAMS:
    T["zoom"] = zoom_series(T)


def count(T, t):
    return bisect.bisect_right(T["bt"], min(t, TW))


def draw_arena(c, T, ti, i, t):
    fi = min(i, FREEZE) if ti != WIN else min(i, len(T["frames"]) - 1)
    tt = fi / FPS
    f = T["frames"][fi]
    w = T["world"]
    nb, off = f["nb"], f["offset"]
    c.save()
    c.rectangle(0, T["y0"], W, T["y1"] - T["y0"])
    c.clip()
    cc = rcol(T, min(nb, LINES - 1))
    g = cairo.RadialGradient(540, T["cy"], 0, 540, T["cy"], 600)
    base_dark = mixc(T["col"], (0, 0, 0), 0.86)
    g.add_color_stop_rgb(0, *mixc(cc, (0, 0, 0), 0.72))
    g.add_color_stop_rgb(1, *base_dark)
    c.set_source(g)
    c.paint()
    z = T["zoom"][fi]
    if ti == WIN and t >= TW:
        z *= 1 + 0.2 * ease_out((t - TW) / 0.8)
    c.translate(540, T["cy"])
    c.scale(z, z)
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    for k in range(nb, LINES):
        r = w.rings[k]
        S = r.rho - off
        if S * z > 700:
            break
        d = k - nb
        col = rcol(T, k)
        a = 1.0 if d == 0 else max(0.3, 0.85 - 0.08 * d)
        ang = r.angle(tt)
        gp = r.shape.gap_width
        c.set_source_rgba(*col, a * 0.18)
        c.set_line_width(14)
        c.arc(0, 0, S, ang + gp / 2, ang + 2 * math.pi - gp / 2)
        c.stroke()
        c.set_source_rgba(*mixc(col, WHITE, 0.3 if d == 0 else 0), a)
        c.set_line_width(6 if d == 0 else 4)
        c.arc(0, 0, S, ang + gp / 2, ang + 2 * math.pi - gp / 2)
        c.stroke()
    T["parts"].draw(c, t if ti == WIN else min(t, TW))
    # balls with trails
    for bi, b in enumerate(w.balls):
        pts = []
        for fj in range(max(0, fi - 4), fi + 1):
            pts += [s[bi] for s in T["frames"][fj]["sub"]]
        pts = pts[-12:]
        for j, p in enumerate(pts):
            u = (j + 1) / max(1, len(pts))
            c.set_source_rgba(*mixc(T["col"], WHITE, 0.4), 0.3 * u)
            c.arc(p[0], p[1], b.r * (0.3 + 0.6 * u), 0, 2 * math.pi)
            c.fill()
        p = f["balls"][bi][0]
        glow_ball(c, p[0], p[1], b.r * 1.0, T["col"], glow=2.8)
    c.restore()
    # dim the loser once the race is over
    if ti != WIN and t >= TW:
        u = clamp((t - TW) / 0.4)
        c.set_source_rgba(0, 0, 0, 0.55 * u)
        c.rectangle(0, T["y0"], W, T["y1"] - T["y0"])
        c.fill()


def hud(c, T, ti, t):
    n = count(T, t)
    x0, y0 = 50, T["y0"] + 26
    # badge
    rrect(c, x0, y0, 150, 96, 30)
    c.set_source_rgba(*T["col"], 0.95)
    c.fill()
    centered(c, T["name"], x0 + 75, y0 + 48, 66, WHITE, stroke=0)
    # counter
    rrect(c, x0 + 166, y0 + 8, 300, 80, 26)
    c.set_source_rgba(0.03, 0.03, 0.06, 0.78)
    c.fill()
    rich_line(c, [(f"{n}", mixc(T["col"], WHITE, 0.35)), (f"/{LINES}", WHITE)], x0 + 166 + 150, y0 + 66, 54,
              shadow=False)
    # lead tag
    other = TEAMS[1 - ti]
    if t < TW and n > count(other, t):
        a = 0.85
        rrect(c, W - 50 - 190, y0 + 14, 190, 66, 22)
        c.set_source_rgba(*YEL, a)
        c.fill()
        centered(c, "LEADS", W - 50 - 95, y0 + 47, 38, (0.1, 0.08, 0.02), stroke=0)
    # progress bar under the arena
    bw = W - 100
    by = T["y1"] - 30
    rrect(c, 50, by, bw, 14, 7)
    c.set_source_rgba(1, 1, 1, 0.12)
    c.fill()
    if n:
        rrect(c, 50, by, max(14, bw * n / LINES), 14, 7)
        c.set_source_rgba(*T["col"], 0.95)
        c.fill()


def draw(i, surf, c):
    t = i / FPS
    c.set_source_rgb(0.02, 0.02, 0.04)
    c.paint()
    for ti, T in enumerate(TEAMS):
        draw_arena(c, T, ti, i, t)
    # top title area
    c.set_source_rgb(0.02, 0.02, 0.04)
    c.rectangle(0, 0, W, 470)
    c.fill()
    g = cairo.LinearGradient(0, 0, W, 0)
    g.add_color_stop_rgba(0, *RED, 0.22)
    g.add_color_stop_rgba(1, *BLUE, 0.22)
    c.set_source(g)
    c.rectangle(0, 0, W, 470)
    c.fill()
    pop = 0.75 + 0.25 * ease_back(t / 0.35) if t < 0.35 else 1.0
    c.save()
    c.translate(W / 2, 300)
    c.scale(pop, pop)
    rich_line(c, [("×4", RED), ("  vs  ", WHITE), ("×5", BLUE)], 0, -40, 118, stroke=10)
    rich_line(c, [("Which Breaks ", WHITE), ("All Lines", YEL), (" First?", WHITE)], 0, 70, 62, stroke=8)
    c.restore()
    watermark(c, y=440, alpha=0.5)
    for ti, T in enumerate(TEAMS):
        hud(c, T, ti, t)
    # VS divider
    c.set_source_rgb(0.02, 0.02, 0.04)
    c.rectangle(0, 1112, W, 6)
    c.fill()
    c.arc(540, 1115, 44, 0, 2 * math.pi)
    c.set_source_rgb(0.05, 0.05, 0.09)
    c.fill_preserve()
    c.set_source_rgba(1, 1, 1, 0.5)
    c.set_line_width(3)
    c.stroke()
    centered(c, "VS", 540, 1115, 36, WHITE, stroke=0)
    # result
    if t >= TW:
        u = t - TW
        Wt, Lt = TEAMS[WIN], TEAMS[1 - WIN]
        if u < 0.25:
            c.set_source_rgba(1, 1, 1, 0.6 * (1 - u / 0.25) ** 2)
            c.rectangle(0, Wt["y0"], W, Wt["y1"] - Wt["y0"])
            c.fill()
        centered(c, f"{Wt['name']} WINS!", W / 2, Wt["cy"], 150, YEL, alpha=clamp(u / 0.12),
                 scale=ease_back(u / 0.45), stroke=14)
        centered(c, f"so close... {count(Lt, TW)}/{LINES}", W / 2, Lt["cy"], 76, WHITE,
                 alpha=clamp((u - 0.4) / 0.3), scale=ease_back((u - 0.4) / 0.4) if u > 0.4 else 0.01, stroke=9)
    # final-line tension marker
    for T in TEAMS:
        n = count(T, t)
        if n >= LINES - 3 and t < TW:
            a = 0.6 + 0.4 * math.sin(t * 12)
            centered(c, f"{LINES - n} LEFT", W - 50 - 95, T["y1"] - 70, 40, YEL, alpha=a, stroke=5)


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
    rng = np.random.default_rng(4)
    notes = A.penta_notes(131, 660)
    for ti, T in enumerate(TEAMS):
        pan = -0.45 if ti == 0 else 0.45
        inst = A.marimba if ti == 0 else A.kalimba
        off = 0 if ti == 0 else 2
        last, last_any = {}, -9
        bnc = [e for e in T["world"].events if e[0] == "bounce" and e[4] > 160 and e[1] < TW]
        for e in bnc:
            t = e[1]
            if t - last_any < 0.12:
                continue
            k = count(T, t)
            idx = min(len(notes) - 1, off + int(k / LINES * 7) + int(rng.integers(0, 3)))
            if t - last.get(idx, -9) < 0.13:
                continue
            last[idx] = t
            last_any = t
            A.place(st, inst(notes[idx] * (1 + rng.uniform(-0.006, 0.006)), 0.42), t, pan)
        runs = A.penta_notes(262, 660)
        for j, e in enumerate(T["breaks"]):
            t = e[1]
            if t > TW + 0.001:
                break
            A.place(st, A.crack(0.22, 1.0 + 0.3 * ti, seed=j + 50 * ti), t, pan)
            f = runs[min(len(runs) - 1, j * len(runs) // LINES)]
            A.place(st, A.glass(f, 0.16) if ti else A.woodblock(f, 0.18), t + 0.01, pan)
        # ball-ball clacks (soft, throttled)
        lc = -9
        for e in T["world"].events:
            if e[0] == "clack" and e[1] < TW and e[4] > 250 and e[1] - lc > 0.15:
                A.place(st, A.woodblock(600 + 80 * ti, 0.05), e[1], pan)
                lc = e[1]
    # tension: heartbeat when someone has 3 lines left
    t3 = min(T["bt"][LINES - 4] for T in TEAMS)
    tt, gap = t3, 0.7
    while tt < TW - 0.1:
        A.place(st, A.heartbeat(0.5), tt)
        gap = max(0.42, gap * 0.92)
        tt += gap
    A.place(st, A.riser(1.4, 0.1), TW - 1.4)
    A.place(st, A.boom(0.85, 46), TW)
    A.place(st, A.chord([130.8, 164.8, 196.0, 261.6, 329.6, 392.0], 0.5, roll=0.03), TW + 0.02)
    A.place(st, A.chord([523.3, 659.3], 0.28, inst=A.glass, roll=0.1), TW + 0.2)
    p = A.pad(DUR + 0.2, [73.4, 110.0, 146.8], 0.045)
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
        os.makedirs(f"{OUT}/prev3", exist_ok=True)
        ts = [0.3, 1, 4, 8, 12, 16, 20, 23, TW - 0.3, TW + 0.2, TW + 0.8, DUR - 0.1]
        render(f"{OUT}/prev3/f", [min(NF - 1, int(x * FPS)) for x in ts])
    else:
        build_audio(f"{OUT}/v3.wav")
        render(f"{OUT}/v3_silent.mp4")
        A.mux(f"{OUT}/v3_silent.mp4", f"{OUT}/v3.wav", f"{OUT}/03_x4_vs_x5.mp4")
        print(A.ebur128(f"{OUT}/03_x4_vs_x5.mp4"))
