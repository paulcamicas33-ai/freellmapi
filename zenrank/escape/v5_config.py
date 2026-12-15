"""Variant 5 (ZenRank ranking): 5 balls share one stack of rings. Each ring is
credited to the ball that breaks it. Every few seconds the ball with the fewest
rings is eliminated (rank 5, 4, 3, 2); the last ball standing breaks the final
ring and takes #1."""
import math
import sys
import numpy as np
from engine import Ring, Shape, World, Ball, simulate, TAU

NR = 150
BASE = 190
SP = 30
BR = 10.5
ELIM = [5.0, 9.5, 14.0, 18.5]
NAMES = ["RED", "BLUE", "GREEN", "YELLOW", "PURPLE"]


def build(seed):
    rng = np.random.default_rng(seed)
    rings = []
    k = 0
    phase = float(rng.uniform(0, TAU))
    om = 1.5
    while k < NR - 1:
        L = int(rng.integers(6, 22))         # short aligned bands -> small cascades
        om = float(-np.sign(om) * rng.uniform(1.3, 2.6))
        phase += float(rng.choice([-1, 1]) * rng.uniform(0.8, 2.4))
        shp = Shape("circle", float(rng.uniform(0.6, 0.85)))
        for j in range(L):
            if k >= NR - 1:
                break
            rings.append(Ring(k, shp, BASE + k * SP, phase, om, 4.0, None))
            k += 1
    rings.append(Ring(NR - 1, Shape("circle", float(rng.uniform(0.32, 0.4))), BASE + (NR - 1) * SP + 12,
                      float(rng.uniform(0, TAU)), float(rng.choice([-1, 1]) * rng.uniform(2.2, 3.2)), 9.0, None,
                      special=True))
    balls = []
    for j in range(5):
        a = j / 5 * TAU + rng.uniform(-0.2, 0.2)
        balls.append(Ball((math.cos(a) * 70, math.sin(a) * 70), (rng.uniform(-600, 600), rng.uniform(-700, 200)),
                          BR, name=NAMES[j]))
    return World(rings, balls, gravity=(0, 1400), base=BASE, collapse_gain=8, collapse_vmax=2500,
                 vmax=1350, vmin=560)


def run(seed, dur=32.0, full=False):
    w = build(seed)
    elim = []
    score = [0] * 5
    seen = [0]

    def rec(world, snap):
        t = world.t
        evs = [e for e in world.events if e[0] == "break"]
        for e in evs[seen[0]:]:
            score[world.balls.index(e[2])] += 1
        seen[0] = len(evs)
        snap["score"] = list(score)
        for n, te in enumerate(ELIM):
            if len(elim) == n and t >= te:
                alive = [j for j, b in enumerate(world.balls) if b.alive]
                lo = min(alive, key=lambda j: (score[j], -math.hypot(*world.balls[j].p)))
                tie = sum(1 for j in alive if score[j] == score[lo]) > 1
                world.balls[lo].alive = False
                elim.append((t, lo, score[lo], tie))
    frames = simulate(w, dur, record=rec, stop=None if full else (lambda w: w.nb >= NR))
    return w, frames, elim, score


def score_seed(seed):
    w, fr, elim, sc = run(seed)
    br = [e[1] for e in w.events if e[0] == "break"]
    if len(br) < NR:
        return None
    tE = br[-1]
    tL = br[-2]
    ties = sum(1 for e in elim if e[3])
    alive = [j for j, b in enumerate(w.balls) if b.alive]
    return dict(seed=seed, tL=round(tL, 2), tE=round(tE, 2), ties=ties, final=sorted(sc), winner=alive,
                first=round(br[0], 2), last_elim_before=br[len(br) - 1] > ELIM[-1] + 2)


if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor
    a, b = int(sys.argv[1]), int(sys.argv[2])
    with ProcessPoolExecutor(4) as ex:
        for s in ex.map(score_seed, range(a, b), chunksize=2):
            if s and 21 <= s["tE"] <= 27 and s["ties"] == 0:
                print(s, flush=True)
