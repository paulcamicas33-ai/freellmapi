"""Variant 3 duel: two arenas, x4 balls vs x5 balls, 50 lines (rings) each."""
import math
import sys
import numpy as np
from engine import Ring, Shape, World, Ball, simulate, TAU

LINES = 50
BASE = 150
SP = 27
BR = 9.0


def arena(seed, nballs):
    rng = np.random.default_rng(seed)
    rings = []
    for k in range(LINES):
        g = float(rng.uniform(0.55, 0.85))
        om = float(rng.choice([-1, 1]) * rng.uniform(1.0, 2.6))
        rings.append(Ring(k, Shape("circle", g), BASE + k * SP, float(rng.uniform(0, TAU)), om, 4.0, None))
    balls = []
    for j in range(nballs):
        a = j / nballs * TAU + rng.uniform(-0.3, 0.3)
        balls.append(Ball((math.cos(a) * 60, math.sin(a) * 60), (rng.uniform(-500, 500), rng.uniform(-700, 300)), BR))
    return World(rings, balls, gravity=(0, 1400), base=BASE, collapse_gain=8, collapse_vmax=900,
                 vmax=1300, vmin=520)


def race(seed, dur=34):
    a = arena(seed * 2 + 1, 4)
    b = arena(seed * 2 + 2, 5)
    simulate(a, dur, stop=lambda w: w.nb >= LINES)
    simulate(b, dur, stop=lambda w: w.nb >= LINES)
    ta = [e[1] for e in a.events if e[0] == "break"]
    tb = [e[1] for e in b.events if e[0] == "break"]
    return a, b, ta, tb


def score(seed):
    _, _, ta, tb = race(seed)
    fa = ta[-1] if len(ta) >= LINES else 99
    fb = tb[-1] if len(tb) >= LINES else 99
    tw = min(fa, fb)
    if tw > 60:
        return None
    winner = "x4" if fa < fb else "x5"
    la = sum(1 for x in ta if x <= tw)
    lb = sum(1 for x in tb if x <= tw)
    # lead changes on a 0.25 s grid
    lead = []
    for t in np.arange(1, tw, 0.25):
        ca = sum(1 for x in ta if x <= t)
        cb = sum(1 for x in tb if x <= t)
        if ca != cb:
            lead.append(ca > cb)
    changes = sum(1 for i in range(1, len(lead)) if lead[i] != lead[i - 1])
    loser = min(la, lb)
    return dict(seed=seed, tw=round(tw, 2), winner=winner, loser=loser, changes=changes,
                first_break=round(min(ta[0], tb[0]), 2))


if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor
    a, b = int(sys.argv[1]), int(sys.argv[2])
    with ProcessPoolExecutor(4) as ex:
        for s in ex.map(score, range(a, b), chunksize=2):
            if s and 20 <= s["tw"] <= 27 and s["loser"] >= 45:
                print(s, flush=True)
