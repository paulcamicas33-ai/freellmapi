"""Variant 1 'Can the Ball Escape All 1500 Rings?': ring layout + seed search.

Tunnel mechanic: every ring has one gap. For a while all the gaps are aligned in
one direction (a straight tunnel the ball shoots through). Then the tunnel SNAPS
shut: the rings swing, one after the other from the inside out (a wave), and line
up again in a NEW direction. The ball hits a wall, bounces, and has to find the
new tunnel. Zero gravity + constant speed = straight lines.
"""
import bisect
import math
import sys
import numpy as np
from engine import Ring, Shape, World, Ball, simulate, TAU

N = 1500
BASE = 255
SP = 30
SPEED = 1900.0
BOUNCES = (2, 4)    # wall hits before the new tunnel is allowed to meet the ball
RUN = (100, 210)    # rings per straight run
MISS = 0.45         # rad: while searching, the gap stays at least this far off the ball's line
OM_DODGE = 0.9
SLIDE_T = 0.45      # s during which the closing wall carries the ball round
JIT = 0.09
WAVE = 0.0025      # s of delay per ring for the snap wave (ball -> outside)
WAVE_MAX = 90      # rings beyond this snap together (they are off screen)
SNAP = 0.0         # new direction is set while the wall is closed (invisible)
WAVE_OPEN = 0.0015  # s of delay per ring when the wall opens again


def ease_snap(u):
    u = min(1.0, max(0.0, u))
    c = 1.25          # small overshoot -> 'clack'
    return 1 + (c + 1) * (u - 1) ** 3 + c * (u - 1) ** 2


class Tunnel:
    """Tunnel schedule driven by the ball (filled in while the world runs).

    OPEN   : all gaps aligned in one direction, the ball shoots through.
             After R rings the tunnel SNAPS shut in front of the ball (wave from the
             ball's ring outward) and re-aligns in a new direction.
    SEARCH : the ball hits the wall and bounces. Either the new tunnel is right behind
             it (it bounces straight into it), or the new tunnel sweeps slowly round
             until it meets the ball's line. First break -> OPEN again (sweep stops).
    """

    def __init__(self, seed, theta0):
        self.rng = np.random.default_rng(seed + 31)
        self.ch, self.ts = [], []          # snaps: (t, nb, old_base, new_base)
        self.dr, self.dts = [(0.0, 0.0, 0.0)], [0.0]   # drift pieces (t0, D0, omega)
        self.theta = theta0                # current base direction (without drift)
        self.theta0 = theta0
        self.state = "open"
        self.nb0 = 0
        self.R = int(self.rng.integers(220, 300))
        self.t_snap = -9.0
        self.log = []
        self.last_nb, self.last_break = 0, 0.0
        self.found = []
        self.slide, self.slide_t, self.last_t = 0.0, 0.0, 0.0
        self.opens = []          # time each wall opened again (aligned with self.ch)
        self.walled = False
        self.closed_shape = Shape("circle", 0.0)
        self.open_shape = None
        self.K, self.nbounce, self.last_bt, self.ev_i, self.nbs, self.om_lock = 1, 0, -9.0, 0, 0, 1.0
        self.om_now = 0.0

    def D(self, t):
        i = bisect.bisect_right(self.dts, t) - 1
        t0, d0, om = self.dr[i]
        return d0 + om * (t - t0)

    def _set_drift(self, t, om):
        self.dr.append((t, self.D(t), om))
        self.dts.append(t)

    def _count_bounces(self, w):
        for e in w.events[self.ev_i:]:
            if e[0] == "bounce" and e[1] > self.t_snap and e[4] > 150 and e[1] - self.last_bt > 0.12:
                self.nbounce += 1
                self.last_bt = e[1]
                if self.nbounce == 1:
                    self.nbs = w.nb      # rings broken before the first wall hit don't count
        self.ev_i = len(w.events)

    def hook(self, w, t):
        rng = self.rng
        if self.slide and t < self.slide_t + SLIDE_T:
            dt = t - self.last_t
            if 0 < dt < 0.1:
                a = self.slide * dt / SLIDE_T
                R = np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])
                for b in w.balls:
                    b.p = R @ b.p
                    b.v = R @ b.v
        elif self.slide:
            self.slide = 0.0
        self.last_t = t
        if w.nb != self.last_nb:
            self.last_nb, self.last_break = w.nb, t
        if self.state == "open" and t - self.last_break > 0.45 and t > 1.0:
            # stuck against a closed wall although we thought it was running: search
            self._start_search(w, t, snap=False)
        want = 0.0
        if self.state == "search":
            self._count_bounces(w)
            if self.walled and self.nbounce >= self.K:
                self.walled = False
                self.opens.append(t)       # the wall opens again, wave from the ball outward
            b = w.balls[0]
            head = math.atan2(b.v[1], b.v[0])
            gap = self.theta + self.D(t)
            d = (gap - head + math.pi / 2) % math.pi - math.pi / 2
            if self.walled:
                pass                        # solid wall: nothing moves
            elif abs(d) > 0.05:
                # now the tunnel swings round toward the ball's line and locks when it faces it
                want = -math.copysign(self.om_lock, d)
            if self.nbounce >= 1 and w.nb > self.nbs:
                self.state = "open"
                self.nb0 = w.nb
                self.R = int(rng.integers(RUN[0], RUN[1]))
                self.found.append((round(t, 2), self.nbounce, w.nb))
        if want != self.om_now:
            self._set_drift(t, want)
            self.om_now = want
        # real wall: nearest rings are swapped to a solid outline while closed
        for k in range(w.nb, min(N - 1, w.nb + 6)):
            r = w.rings[k]
            r.shape = self.closed_shape if self.is_closed(r, t) else self.open_shape
        if self.state == "open" and w.nb - self.nb0 >= self.R and w.nb < N - 80 and t - self.t_snap > 0.8:
            b = w.balls[0]
            phi = math.atan2(b.v[1], b.v[0])
            cur = self.theta + self.D(t)
            # new tunnel well off the ball's line, so it has to bounce around to find it
            psi = phi + rng.choice([-1.0, 1.0]) * rng.uniform(0.9, math.pi / 2)
            dpsi = (psi - cur + math.pi) % TAU - math.pi
            new = self.theta + dpsi
            self.ch.append((t, w.nb, self.theta, new))
            self.ts.append(t)
            self.theta = new
            self.slide = float(rng.choice([-1.0, 1.0]) * rng.uniform(0.9, 2.2))   # the closing wall carries the ball round: tunnels point all over
            self.slide_t = t
            self.log.append((round(t, 2), w.nb, "snap"))
            self._start_search(w, t, snap=True)

    def _start_search(self, w, t, snap):
        self.t_snap = t
        self.state = "search"
        self.nbs = 10 ** 9
        self.nbounce, self.last_bt = 0, -9.0
        self.ev_i = len(w.events)
        self.K = int(self.rng.integers(BOUNCES[0], BOUNCES[1] + 1)) if snap else 0
        self.walled = snap
        self.om_lock = float(self.rng.uniform(1.6, 2.2))

    def is_closed(self, ring, t):
        i = bisect.bisect_right(self.ts, t) - 1
        if i < 0:
            return False
        ts, nb, _o, _n = self.ch[i]
        d = min(max(ring.idx - nb, 0), WAVE_MAX)
        if t < ts + WAVE * d:
            return False
        if i < len(self.opens) and t >= self.opens[i] + WAVE_OPEN * d:
            return False
        return True

    def closed_age(self, ring, t):
        """seconds since this ring's wall segment slammed shut (None if open)."""
        if not self.is_closed(ring, t):
            return None
        i = bisect.bisect_right(self.ts, t) - 1
        ts, nb = self.ch[i][0], self.ch[i][1]
        return t - (ts + WAVE * min(max(ring.idx - nb, 0), WAVE_MAX))

    def angle(self, ring, t):
        d = self.D(t)
        k = ring.idx
        i = bisect.bisect_right(self.ts, t) - 1
        if i < 0:
            return self.theta0 + d
        ts, nb, old, new = self.ch[i]
        start = ts + WAVE * min(max(k - nb, 0), WAVE_MAX)
        return (new if t >= start else old) + d


def _still(t):
    return 0.0


def build(seed, tun):
    rng = np.random.default_rng(seed)
    shp = Shape("circle", float(rng.uniform(0.62, 0.78)))
    tun.open_shape = shp
    rings = []
    for k in range(N - 1):
        r = Ring(k, shp, BASE + k * SP, 0.0, 0.0, 4.0, None)
        r.angle_fn = tun.angle
        r.om = _still          # a swinging ring reflects the ball, it does not fling it sideways
        rings.append(r)
    fs = Shape("circle", float(rng.uniform(0.26, 0.34)))
    rings.append(Ring(N - 1, fs, BASE + (N - 1) * SP + 16, float(rng.uniform(0, TAU)),
                      float(rng.choice([-1, 1]) * rng.uniform(2.4, 3.6)), 9.0, None, special=True))
    return rings


def make_world(seed):
    tun = Tunnel(seed, math.pi / 2)        # first tunnel points down, where the ball goes
    ball = Ball((0.0, 0.0), (0.0, SPEED), 11.0)
    w = World(build(seed, tun), [ball], gravity=(0, 0), base=BASE, collapse_gain=11.0,
              collapse_vmax=6500.0, vmax=SPEED, vmin=SPEED, straighten=True, jitter=JIT, seed=seed)
    w.radial_bounce = True
    w.hooks = [tun.hook]
    w.tunnel = tun
    return w


def score(seed, dur=34):
    w = make_world(seed)
    simulate(w, dur, stop=lambda w: w.nb >= N)
    br = [e[1] for e in w.events if e[0] == "break"]
    if len(br) < N:
        return dict(seed=seed, n=len(br))
    tL = br[N - 2]
    tE = br[N - 1]
    hook = sum(1 for x in br if x < 1.0)
    gaps = np.diff([0.0] + br[: N - 1])
    return dict(seed=seed, tL=round(tL, 2), tE=round(tE, 2), struggle=round(tE - tL, 2), hook=hook,
                maxgap=round(float(gaps.max()), 2), stops=int((gaps > 0.4).sum()), snaps=len(w.tunnel.ch),
                kinds="".join(k[2][0] for k in w.tunnel.log))


def ok(s):
    return ("tL" in s and s["hook"] >= 25 and 16.0 <= s["tL"] <= 20.5 and 3.5 <= s["struggle"] <= 6.5
            and s["maxgap"] <= 2.8 and s["snaps"] >= 7)


if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor
    a, b = int(sys.argv[1]), int(sys.argv[2])
    with ProcessPoolExecutor(4) as ex:
        for s in ex.map(score, range(a, b), chunksize=2):
            print(("OK " if ok(s) else "   ") + str(s), flush=True)
