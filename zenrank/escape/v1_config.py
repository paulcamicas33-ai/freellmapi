"""Variant 1 'Can the Ball Escape All 1500 Rings?': ring layout + seed search."""
import math
import sys
import numpy as np
from engine import Ring, Shape, World, Ball, simulate, TAU

N = 1500
BASE = 255
SP = 30
SPEED = 1400.0   # constant ball speed (no gravity: straight lines)
JIT = 0.22
OM_LO, OM_HI = 0.6, 1.4


def build(seed):
    rng = np.random.default_rng(seed)
    shp = Shape("circle", float(rng.uniform(0.75, 0.95)))
    rings = []
    k = 0
    om = float(rng.choice([-1, 1]) * rng.uniform(0.6, 1.0))
    phase = math.pi / 2 - om * 0.35 + rng.uniform(-0.3, 0.3)
    first = True
    while k < N - 1:
        L = int(rng.integers(140, 300)) if not first else int(rng.integers(90, 160))
        if not first:
            om = -np.sign(om) * rng.uniform(OM_LO, OM_HI)
            phase += rng.choice([-1, 1]) * rng.uniform(0.6, 2.0)
        delta = 0.0   # gaps perfectly aligned: straight radial tunnels
        first = False
        for j in range(L):
            if k >= N - 1:
                break
            rings.append(Ring(k, shp, BASE + k * SP, phase + j * delta, float(om), 4.0, None))
            k += 1
    fs = Shape("circle", float(rng.uniform(0.26, 0.34)))
    rings.append(Ring(N - 1, fs, BASE + (N - 1) * SP + 16, float(rng.uniform(0, TAU)),
                      float(rng.choice([-1, 1]) * rng.uniform(2.4, 3.6)), 9.0, None, special=True))
    return rings


def make_world(seed):
    rng = np.random.default_rng(seed + 999)
    ball = Ball((0.0, 0.0), (0.0, SPEED), 11.0)
    return World(build(seed), [ball], gravity=(0, 0), base=BASE, collapse_gain=11.0,
                 collapse_vmax=6500.0, vmax=SPEED, vmin=SPEED, straighten=True, jitter=JIT, seed=seed)


def score(seed, dur=34):
    w = make_world(seed)
    simulate(w, dur, stop=lambda w: w.nb >= N)
    br = [e[1] for e in w.events if e[0] == "break"]
    if len(br) < N:
        return None
    tL = br[N - 2]
    tE = br[N - 1]
    hook = sum(1 for x in br if x < 1.0)
    gaps = np.diff([0.0] + br[: N - 1])
    return dict(seed=seed, tL=round(tL, 2), tE=round(tE, 2), struggle=round(tE - tL, 2), hook=hook,
                maxgap=round(float(gaps.max()), 2), stops=int((gaps > 0.4).sum()))


def ok(s):
    return (s and s["hook"] >= 25 and 17.5 <= s["tL"] <= 21.5 and 3.8 <= s["struggle"] <= 6.5
            and s["maxgap"] <= 3.3 and s["stops"] >= 6)


if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor
    a, b = int(sys.argv[1]), int(sys.argv[2])
    with ProcessPoolExecutor(4) as ex:
        for s in ex.map(score, range(a, b), chunksize=4):
            if s and s["hook"] >= 10 and s["tL"] < 26:
                print(("OK " if ok(s) else "   ") + str(s), flush=True)
