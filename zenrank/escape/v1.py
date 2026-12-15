"""Variant 1: 'Can the Ball Escape All 1500 Rings?' (classic, collapsing rings)."""
import bisect
import math
import os
import sys

import numpy as np
import cairo

import audio as A
from engine import simulate
from fx import Particles, ring_shards, confetti
from render import (W, H, FPS, Writer, new_surface, rich_line, centered, rrect, background, vignette,
                    glow_ball, top_shade, bottom_shade, watermark, hsv, hexrgb, mixc, ease_back, ease_out,
                    ease_in_out, clamp, set_font, text_width)
from v1_config import make_world, N, BASE, SP, SNAP

SEED = 94
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
CX, CY = 540, 1010
GOLD = hexrgb("#FFC93C")
WHITE = (1, 1, 1)


def ring_col(k):
    if k == N - 1:
        return GOLD
    return hsv(0.55 + k / N * 1.35, 0.58, 1.0)


# ------------------------------------------------------------------ simulate
world = make_world(SEED)
frames = simulate(world, 31.0)
events = world.events
breaks = [e for e in events if e[0] == "break"]
btimes = [e[1] for e in breaks]
tL, tE = btimes[N - 2], btimes[N - 1]
DUR = tE + 2.4
NF = int(DUR * FPS)
frames = frames[:NF]
bounces = [e for e in events if e[0] == "bounce" and e[1] < DUR]
print(f"reach last ring {tL:.2f}s, escape {tE:.2f}s, video {DUR:.2f}s, bounces {len(bounces)}")

# ------------------------------------------------------------------ particles
parts = Particles()
last = -1
for e in breaks:
    t, r, S, ang = e[1], e[3], e[5], e[6]
    if r.idx == N - 1:
        parts.add(ring_shards(t, S, ang, r.shape.gap_width, GOLD, 60, 7, speed=(300, 900), life=(0.9, 1.6), length=34))
        continue
    n = 5 if t - last > 0.03 else 2
    last = t
    parts.add(ring_shards(t, S, ang, r.shape.gap_width, ring_col(r.idx), n, r.idx))
conf_cols = [hexrgb(h) for h in ("#FFC93C", "#FF5E7E", "#4DD8FF", "#9B7BFF", "#5CFFB0", "#FFFFFF")]
parts.add(confetti(tE, (0, 0), 170, 3, conf_cols, radius=270))


def _auto_zoom():
    """Camera: zoom out smoothly when the ball runs ahead of the collapsing rings."""
    need = []
    for f in frames:
        nb, off = f["nb"], f["offset"]
        S = world.rings[min(nb, N - 1)].rho - off if nb < N else 300
        bd = max([math.hypot(*p[0]) for p in f["sub"]] + [math.hypot(*f["balls"][0][0])])
        V = max(S + 22, bd + 70)
        need.append(min(1.0, 470.0 / V))
    z = []
    cur = need[0]
    for i, nd in enumerate(need):
        # look-ahead so the camera starts pulling out before the ball gets there
        ahead = min(need[i:i + 6])
        tgt = ahead
        cur = cur + (tgt - cur) * (0.35 if tgt < cur else 0.07)
        cur = min(cur, nd)
        z.append(cur)
    return z


ZOOM = None


def zoom_at(t):
    global ZOOM
    if ZOOM is None:
        ZOOM = _auto_zoom()
    i = min(len(ZOOM) - 1, int(t * FPS))
    zf = 1.0
    if t >= tL and t < tE + 0.1:
        zf = 1.0 + 0.32 * ease_in_out((t - tL) / 1.4)
    if t >= tE:
        zf = 1.32 - 0.32 * ease_in_out((t - tE) / 0.9)
    return ZOOM[i] * zf


def shake_at(t, i):
    j = bisect.bisect_right(btimes, t)
    i0 = bisect.bisect_left(btimes, t - 0.12)
    n = j - i0
    amp = min(7.0, n * 0.35)
    if tE <= t < tE + 0.5:
        amp = 16 * (1 - (t - tE) / 0.5)
    rng = np.random.default_rng(i)
    return rng.uniform(-amp, amp, 2)


def draw(i, surf, c):
    t = i / FPS
    snap = frames[i]
    nb, off = snap["nb"], snap["offset"]
    cur = min(nb, N - 1)
    ccol = ring_col(cur)
    background(c, hexrgb("#060914"), hexrgb("#110b22"), glow_rgb=ccol, glow_xy=(CX, CY), glow_r=820, glow_a=0.16)
    z = zoom_at(t)
    sx, sy = shake_at(t, i)
    c.save()
    c.translate(CX + sx, CY + sy)
    c.scale(z, z)
    rings = world.rings
    # rings: glow pass then line pass (outer first)
    vis = []
    for k in range(nb, N):
        r = rings[k]
        S = r.rho - off
        if S * z > 1250 or k - nb > 140:
            break
        vis.append((k, r, S))
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    for k, r, S in reversed(vis):
        d = k - nb
        a = 0.95 if d == 0 else max(0.18, 0.85 - d * 0.03)
        col = ring_col(k)
        ang = r.angle(t)
        if not r.special:
            # rings swinging shut flash white for a split second
            age = world.tunnel.closed_age(r, t)
            sw = 0.0 if age is None else max(0.0, 1.0 - age / 0.16)
            if sw > 0.05:
                col = mixc(col, WHITE, 0.7 * sw)
                a = min(1.0, a + 0.4 * sw)
        closed = (not r.special) and world.tunnel.is_closed(r, t)
        g = 0.0 if closed else (r.shape.gap_width if r.shape.gap_width > 0 else world.tunnel.open_shape.gap_width)
        if r.special:
            pulse = 0.5 + 0.5 * math.sin(t * 9)
            c.set_source_rgba(*GOLD, 0.18 + 0.12 * pulse)
            c.set_line_width(34)
            c.arc(0, 0, S, ang + g / 2, ang + 2 * math.pi - g / 2)
            c.stroke()
        c.set_source_rgba(*col, a * 0.16)
        c.set_line_width(r.width * 3.2)
        c.arc(0, 0, S, ang + g / 2, ang + 2 * math.pi - g / 2)
        c.stroke()
        c.set_source_rgba(*mixc(col, WHITE, 0.35 if d == 0 else 0.0), a)
        c.set_line_width(r.width * (1.5 if d == 0 and not r.special else 1.0))
        c.arc(0, 0, S, ang + g / 2, ang + 2 * math.pi - g / 2)
        c.stroke()
    parts.draw(c, t)
    # shockwave
    if tE <= t < tE + 1.0:
        u = (t - tE) / 1.0
        c.set_source_rgba(*GOLD, 0.9 * (1 - u))
        c.set_line_width(26 * (1 - u) + 2)
        c.arc(0, 0, 271 + 1100 * ease_out(u), 0, 2 * math.pi)
        c.stroke()
    # ball trail
    pts = []
    for fj in range(max(0, i - 6), i + 1):
        pts += frames[fj]["sub"] and [s[0] for s in frames[fj]["sub"]]
    pts = pts[-18:]
    ball = world.balls[0]
    for j, p in enumerate(pts):
        u = (j + 1) / len(pts)
        c.set_source_rgba(*mixc(ccol, WHITE, 0.5), 0.35 * u)
        c.arc(p[0], p[1], ball.r * (0.35 + 0.6 * u), 0, 2 * math.pi)
        c.fill()
    bp = snap["balls"][0][0]
    glow_ball(c, bp[0], bp[1], ball.r, mixc(ccol, WHITE, 0.2))
    c.restore()

    # flash
    if tE <= t < tE + 0.35:
        c.set_source_rgba(1, 1, 1, 0.75 * (1 - (t - tE) / 0.35) ** 2)
        c.paint()
    vignette(c, 0.5)
    top_shade(c, 560, 0.92, hexrgb("#05070f"))
    bottom_shade(c, 1420, 0.85, hexrgb("#05070f"))

    # title (2 lines, keyword in colour)
    pop = 0.75 + 0.25 * ease_back(t / 0.35) if t < 0.35 else 1.0
    c.save()
    c.translate(W / 2, 300)
    c.scale(pop, pop)
    rich_line(c, [("Can the Ball Escape", WHITE)], 0, -40, 84, stroke=10, stroke_rgb=(0, 0, 0))
    rich_line(c, [("All ", WHITE), ("1500 Rings", GOLD), ("?", WHITE)], 0, 60, 92, stroke=10, stroke_rgb=(0, 0, 0))
    c.restore()
    watermark(c, y=420, alpha=0.5)

    # counter pill + progress bar
    shown = min(N, nb + 1) if t < tE else N
    mil = max([m for m in (250, 500, 750, 1000, 1250) if m <= nb] or [0])
    tm = next((e[1] for e in breaks if e[3].idx == mil - 1), -9) if mil else -9
    bump = 1 + 0.18 * max(0.0, 1 - (t - tm) / 0.4) if mil else 1.0
    if tE <= t:
        bump = 1 + 0.25 * max(0.0, 1 - (t - tE) / 0.5)
    pw, ph, py = 620, 118, 1500
    c.save()
    c.translate(W / 2, py)
    c.scale(bump, bump)
    rrect(c, -pw / 2, -ph / 2, pw, ph, ph / 2)
    c.set_source_rgba(0.04, 0.05, 0.1, 0.82)
    c.fill_preserve()
    c.set_source_rgba(*(GOLD if t >= tL else ccol), 0.9)
    c.set_line_width(4)
    c.stroke()
    lab = "RING " if t < tE else ""
    num = f"{shown}"
    set_font(c, 62)
    parts_ = [(lab, (0.75, 0.78, 0.9)), (num, GOLD if t >= tL else mixc(ccol, WHITE, 0.3)), (" / 1500", WHITE)]
    if t >= tE:
        parts_ = [("1500 / 1500 ", GOLD), ("ESCAPED", WHITE)]
    rich_line(c, parts_, 0, 22, 58 if t >= tE else 62, shadow=False)
    c.restore()
    # progress bar
    bw = 620
    prog = shown / N
    rrect(c, (W - bw) / 2, 1585, bw, 14, 7)
    c.set_source_rgba(1, 1, 1, 0.12)
    c.fill()
    if prog > 0:
        rrect(c, (W - bw) / 2, 1585, max(14, bw * prog), 14, 7)
        g = cairo.LinearGradient((W - bw) / 2, 0, (W + bw) / 2, 0)
        for s in range(6):
            g.add_color_stop_rgb(s / 5, *ring_col(int(s / 5 * (N - 2))))
        c.set_source(g)
        c.fill()

    # final ring label
    if tL <= t < tE:
        u = t - tL
        a = clamp(u / 0.3)
        sc = ease_back(u / 0.4) * (1 + 0.04 * math.sin(t * 10))
        centered(c, "FINAL RING", W / 2, 560, 74, GOLD, alpha=a, scale=sc, stroke=9)
    if t >= tE:
        u = t - tE
        centered(c, "ESCAPED!", W / 2, CY, 168, GOLD, alpha=clamp(u / 0.15), scale=ease_back(u / 0.45), stroke=14)


def render(path, frames_idx=None):
    surf, c = new_surface()
    if frames_idx is not None:
        for i in frames_idx:
            draw(i, surf, c)
            surf.write_to_png(f"{path}_{i:04d}.png")
        return
    w = Writer(path)
    for i in range(NF):
        draw(i, surf, c)
        w.write(surf)
    w.close()


# ------------------------------------------------------------------ audio
def build_audio(path):
    n = int((DUR + 0.2) * A.SR)
    st = np.zeros((n, 2))
    rng = np.random.default_rng(1)
    notes = A.penta_notes(261, 1320)   # an octave higher than before: brighter, less boomy
    pattern = [0, 2, 1, 3, 2, 4, 3, 1]
    last_note_t = {}
    pi = 0
    last_any = -9
    part_t = [0.0] + [f[0] for f in world.tunnel.found if f[0] < tL]
    part_nb = [0] + [f[2] for f in world.tunnel.found if f[0] < tL]
    for e in bounces:
        t, b, r, sp = e[1], e[2], e[3], e[4]
        if sp < 150 or t - last_any < 0.11:
            continue
        last_any = t
        pj = bisect.bisect_right(part_t, t) - 1
        prog = min(1.0, (r.idx - part_nb[pj]) / 240.0)   # the melody restarts low at every new tunnel
        if t >= tL:     # final ring: tense alternation high/low
            k = [11, 9, 12, 10][pi % 4]
        else:
            k = min(len(notes) - 1, int(prog * 8) + pattern[pi % len(pattern)])
        pi += 1
        if t - last_note_t.get(k, -9) < 0.13:
            k = max(0, k - 2) if k > 2 else k + 2
            if t - last_note_t.get(k, -9) < 0.13:
                continue
        last_note_t[k] = t
        f = notes[k] * (1 + rng.uniform(-0.007, 0.007))
        vel = 0.45 + 0.45 * min(1.0, sp / 1900)
        pan = float(np.clip(b.p[0] / 400, -0.8, 0.8))
        A.place(st, A.marimba(f, vel, bright=1.3), t, pan)
        A.place(st, A.glass(f * 2, 0.10 * vel), t, -pan)
    # the beat drops each time the ball breaks into a new tunnel (the music starts over)
    for (tf, _nbn, _nbr) in world.tunnel.found:
        if tf >= tL:
            continue
        A.place(st, A.boom(0.55, 70), tf, 0.0)
        A.place(st, A.chord([261.6, 329.6, 392.0, 523.3], 0.28, inst=A.marimba, roll=0.03), tf + 0.01)
        A.place(st, A.chord([1046.5, 1318.5], 0.16, inst=A.glass, roll=0.05), tf + 0.06)
    # ring breaks: crack + rising pentatonic run, throttled
    run = A.penta_notes(523, 1760)     # bright rising 'ting' run as the ball shoots off
    lastb = -9
    chain = 0
    rate_env = np.zeros(n)
    for e in breaks:
        t, r = e[1], e[3]
        if r.idx == N - 1:
            continue
        rate_env[int(t * A.SR)] += 1
        if t - lastb > 0.25:
            chain = 0
        if t - lastb >= 0.07:
            f = run[chain % len(run)]
            pan = float(np.clip(e[4][0] / 400, -0.7, 0.7))
            A.place(st, A.crack(0.05, 1.5 + 0.05 * (chain % 7), seed=r.idx), t, pan)
            A.place(st, A.glass(f, 0.13), t, -pan)
            A.place(st, A.kalimba(f, 0.08), t, pan)
            chain += 1
            lastb = t
    # tunnel snaps shut: a quick rising 'zip' of wood clicks, then a dry clack when it locks
    zipn = A.penta_notes(523, 1320)
    for (ts, nbs, _o, _n) in world.tunnel.ch:
        if ts >= tL:
            continue
        for j in range(6):
            A.place(st, A.woodblock(zipn[min(len(zipn) - 1, 2 + j)], 0.045 + 0.008 * j), ts + j * 0.035, 0.3 * (j % 2 * 2 - 1))
        A.place(st, A.woodblock(392.0, 0.16), ts + SNAP, 0.0)
        A.place(st, A.crack(0.05, 0.7, seed=int(ts * 100)), ts + SNAP, 0.0)
        A.place(st, A.boom(0.35, 90), ts + 0.02, 0.0)
    # soft air following the break rate
    from scipy.ndimage import uniform_filter1d
    envr = uniform_filter1d(rate_env, int(0.35 * A.SR)) * A.SR * 0.35
    envr = np.clip(envr / 30, 0, 1) ** 0.7 * 0.03
    airx = A.air(n, envr)
    st[:, 0] += airx
    st[:, 1] += A.air(n, envr, seed=8)
    # tension: heartbeat during the final ring
    tt = tL + 0.2
    gap = 0.85
    while tt < tE - 0.15:
        A.place(st, A.heartbeat(0.55), tt)
        gap = max(0.48, gap * 0.94)
        tt += gap
    A.place(st, A.riser(1.6, 0.10), tE - 1.6)
    # resolution: big chord + low hit + bell
    A.place(st, A.boom(0.9, 46), tE)
    A.place(st, A.crack(0.8, 0.8, seed=5), tE)
    A.place(st, A.chord([130.8, 164.8, 196.0, 261.6, 329.6, 392.0], 0.55, roll=0.035), tE + 0.02)
    A.place(st, A.chord([523.3, 659.3], 0.30, inst=A.glass, roll=0.12), tE + 0.18)
    A.place(st, A.chord([196.0, 261.6, 329.6, 392.0, 523.3], 0.25, inst=A.kalimba, roll=0.07), tE + 0.6)
    # very soft pad underneath
    p = A.pad(DUR + 0.2, [65.4, 98.0, 146.8], 0.05)
    st[:, 0] += p[:n]
    st[:, 1] += p[:n]
    st = A.reverb(st, 0.2)
    st, L = A.master(st)
    # 5 ms fade at both ends (no clicks)
    k = int(0.005 * A.SR)
    st[:k] *= np.linspace(0, 1, k)[:, None]
    st[-int(0.4 * A.SR):] *= np.linspace(1, 0, int(0.4 * A.SR))[:, None]
    A.write_wav(path, st)
    return L


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    mode = sys.argv[1] if len(sys.argv) > 1 else "render"
    if mode == "preview":
        ts = [float(x) for x in sys.argv[2:]] or [0.3, 0.8, 3, 7, 11, 15, 19, tL + 0.5, tL + 3, tE + 0.1, tE + 0.5, DUR - 0.1]
        os.makedirs(f"{OUT}/prev1", exist_ok=True)
        render(f"{OUT}/prev1/f", [min(NF - 1, int(x * FPS)) for x in ts])
    else:
        L = build_audio(f"{OUT}/v1.wav")
        print("LUFS (pyloudnorm)", round(L, 2))
        render(f"{OUT}/v1_silent.mp4")
        A.mux(f"{OUT}/v1_silent.mp4", f"{OUT}/v1.wav", f"{OUT}/01_escape_1500_rings.mp4")
        print(A.ebur128(f"{OUT}/01_escape_1500_rings.mp4"))
