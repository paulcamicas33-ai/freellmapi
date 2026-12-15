"""Variant 4: nested shapes (squares, triangles, stars) with gaps, pastel palette."""
import math
import sys
import numpy as np
from engine import Ring, Shape, World, Ball, simulate, TAU, outline

SPMIN = 34.0       # min perpendicular distance between nested outlines (px)
FREE = 235.0       # inradius of the innermost shape once it has collapsed (px)
TYPES = ["square", "triangle", "star"]
INR = {k: outline(k)[1] for k in TYPES}


def build(seed, n_total=200):
    rng = np.random.default_rng(seed)
    rings = []
    rho = FREE / INR["square"]
    k = 0
    ti = 0
    prev_circ = None
    prev_kind = "square"
    while k < n_total - 1:
        kind = TYPES[ti % 3]
        inr = INR[kind]
        L = int(rng.integers(38, 60))
        if k + L > n_total - 1:
            L = n_total - 1 - k
        om = float((1 if ti % 2 == 0 else -1) * rng.uniform(1.4, 2.4))
        a0 = float(rng.uniform(0, TAU))
        gw = {"square": 0.85, "triangle": 0.75, "star": 0.80}[kind]
        gc0 = float(rng.uniform(0, TAU))
        if ti == 0:   # hook: first gaps face the falling ball
            gc0 = math.pi / 2 - a0 - om * 0.45 + float(rng.uniform(-0.2, 0.2))
        delta = 0.0 if ti == 0 else float(rng.choice([0.0, 0.0, 0.02, -0.02]))
        if prev_circ is not None:
            # contain the previous band's last shape, measured when IT is the innermost one
            pin = INR[prev_kind]
            rho = prev_circ * (1 + SPMIN * pin / FREE) / inr
        for j in range(L):
            shp = Shape(kind, gw, gap_center=gc0 + j * delta)
            rings.append(Ring(k, shp, rho, a0, om, 6.0, None))
            prev_circ = rho
            rho *= 1 + SPMIN / FREE                  # same spacing once collapsed
            k += 1
        prev_kind = kind
        ti += 1
    # final: a big circle (the 'exit door'), small gap, fast
    fin = Shape("circle", float(rng.uniform(0.30, 0.38)))
    rings.append(Ring(n_total - 1, fin, prev_circ * (1 + (SPMIN + 10) * INR[prev_kind] / FREE), float(rng.uniform(0, TAU)),
                      float(rng.choice([-1, 1]) * rng.uniform(2.2, 3.2)), 10.0, None, special=True))
    return rings


def make_world(seed, n_total=200):
    rng = np.random.default_rng(seed + 77)
    rings = build(seed, n_total)
    ball = Ball((rng.uniform(-40, 40), rng.uniform(-60, 0)), (rng.uniform(-400, 400), 600), 13.0)
    w = World(rings, [ball], gravity=(0, 1500), base=FREE, collapse_gain=9.0, collapse_vmax=5.0,
              vmax=1450, vmin=620, scale_mode=True)
    w.base_fn = lambda r: FREE / r.shape.inr if r.shape.kind != "circle" else FREE + 25
    w.ls = math.log(w.base_fn(rings[0]) / rings[0].rho)
    return w


def score(args):
    seed, n_total = args
    w = make_world(seed, n_total)
    simulate(w, 32, stop=lambda w: w.nb >= n_total)
    br = [e[1] for e in w.events if e[0] == "break"]
    if len(br) < n_total:
        return dict(seed=seed, n=len(br))
    tL, tE = br[-2], br[-1]
    gaps = np.diff([0.0] + br[:-1])
    return dict(seed=seed, n=n_total, tL=round(tL, 2), tE=round(tE, 2), struggle=round(tE - tL, 2),
                hook=sum(1 for x in br if x < 1.2), maxgap=round(float(gaps.max()), 2))


if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor
    a, b, n = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
    with ProcessPoolExecutor(4) as ex:
        for s in ex.map(score, [(x, n) for x in range(a, b)], chunksize=2):
            if "tL" in s:
                print(("OK " if 16 <= s["tL"] <= 21 and 3.5 <= s["struggle"] <= 6.5 and s["hook"] >= 3
                       and s["maxgap"] < 3.5 else "   ") + str(s), flush=True)
            else:
                print("   ", s, flush=True)
