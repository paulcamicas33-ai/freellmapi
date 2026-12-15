"""ZenRank escape engine: 2D physics for 'can the ball escape' Shorts.

Rings are closed outlines (circle, square, triangle, star...) with one gap,
expressed in unit space and placed on screen by a rotation angle and a size
(px). Balls bounce off them with an exact segment/capsule test against the
moving wall (rotation + shrinking are taken into account in the reflection).
Everything is deterministic: same parameters -> same video.
"""
import math
import numpy as np

TAU = 2 * math.pi


# ---------------------------------------------------------------- shapes
def outline(kind, n=144):
    """Closed outline in unit space (circumradius 1), as (m,2) array, plus inradius."""
    if kind == "circle":
        a = np.linspace(0, TAU, n, endpoint=False)
        return np.stack([np.cos(a), np.sin(a)], 1), 1.0
    if kind in ("square", "triangle", "hexagon", "pentagon"):
        k = {"triangle": 3, "square": 4, "pentagon": 5, "hexagon": 6}[kind]
        a = -math.pi / 2 + np.arange(k) * TAU / k
        if kind == "square":
            a = a + math.pi / 4
        return np.stack([np.cos(a), np.sin(a)], 1), math.cos(math.pi / k)
    if kind == "star":
        k, ri = 5, 0.55
        a = -math.pi / 2 + np.arange(2 * k) * math.pi / k
        r = np.where(np.arange(2 * k) % 2 == 0, 1.0, ri)
        # inradius of a concave star = distance to the inner edges' closest point
        p = np.stack([np.cos(a) * r, np.sin(a) * r], 1)
        A, B = p, np.roll(p, -1, 0)
        D = B - A
        t = np.clip(-(A * D).sum(1) / (D * D).sum(1), 0, 1)
        inr = np.min(np.hypot(*(A + t[:, None] * D).T))
        return p, inr
    raise ValueError(kind)


def _resample(poly, n):
    """Resample a closed polygon into n points evenly spaced along the perimeter."""
    P = np.vstack([poly, poly[:1]])
    seg = np.hypot(*np.diff(P, axis=0).T)
    cum = np.concatenate([[0], np.cumsum(seg)])
    L = cum[-1]
    s = np.linspace(0, L, n, endpoint=False)
    i = np.searchsorted(cum, s, side="right") - 1
    f = (s - cum[i]) / seg[i]
    return P[i] + (P[i + 1] - P[i]) * f[:, None], L


class Shape:
    """Unit outline with a gap. gap is given as (center angle, angular width) as
    seen from the centre: the gap removes the part of the outline in that wedge."""

    def __init__(self, kind, gap_width, n=None, gap_center=0.0):
        """gap_center: direction (rad, unit frame) of the gap, so nested shapes can
        keep the same orientation while their gaps sit at different places."""
        self.kind = kind
        self.gap_center = gap_center
        base, self.inr = outline(kind)
        if gap_center:
            base = base @ rot(-gap_center).T
        n = n or (144 if kind == "circle" else 240)
        if kind == "circle":
            self.closed = base
        else:
            self.closed, _ = _resample(base, n)
        self.gap_width = gap_width
        ang = np.arctan2(self.closed[:, 1], self.closed[:, 0])
        # open polyline: keep points outside the gap wedge centred at angle 0
        keep = np.abs(np.angle(np.exp(1j * ang))) >= gap_width / 2
        if gap_width <= 0:
            P = np.vstack([self.closed, self.closed[:1]])
        else:
            # rotate the list so it starts right after the gap, then cut the gap
            order = np.argsort(np.mod(ang - gap_width / 2, TAU))
            pts = self.closed[order]
            a2 = np.mod(np.arctan2(pts[:, 1], pts[:, 0]) - gap_width / 2, TAU)
            pts = pts[a2 <= TAU - gap_width]
            # exact end points on the gap edges
            e0 = self._ray_hit(gap_width / 2)
            e1 = self._ray_hit(-gap_width / 2)
            P = np.vstack([e0, pts, e1])
        if gap_center:
            Rg = rot(gap_center).T
            P = P @ Rg
            self.closed = self.closed @ Rg
        self.A = P[:-1].copy()
        self.B = P[1:].copy()
        self.D = self.B - self.A
        self.L2 = np.maximum((self.D * self.D).sum(1), 1e-12)
        self.path = P  # for drawing (unit space)

    def _ray_hit(self, a):
        d = np.array([math.cos(a), math.sin(a)])
        C = np.vstack([self.closed, self.closed[:1]])
        best = None
        for i in range(len(C) - 1):
            p, q = C[i], C[i + 1]
            e = q - p
            M = np.array([[d[0], -e[0]], [d[1], -e[1]]])
            det = np.linalg.det(M)
            if abs(det) < 1e-12:
                continue
            tt, u = np.linalg.solve(M, p)
            if tt > 0 and -1e-9 <= u <= 1 + 1e-9:
                if best is None or tt < best:
                    best = tt
        return d * best

    def inside(self, q):
        """Point-in-closed-outline test (unit space)."""
        if self.kind == "circle":
            return q[0] * q[0] + q[1] * q[1] < 1.0
        x, y = q
        P = self.closed
        Q = np.roll(P, -1, 0)
        cond = (P[:, 1] > y) != (Q[:, 1] > y)
        xi = P[:, 0] + (y - P[:, 1]) * (Q[:, 0] - P[:, 0]) / (Q[:, 1] - P[:, 1] + 1e-15)
        return bool(np.count_nonzero(cond & (x < xi)) % 2)

    def closest(self, q):
        """Closest point on the open (gapped) outline to q, unit space."""
        t = np.clip(((q - self.A) * self.D).sum(1) / self.L2, 0, 1)
        P = self.A + t[:, None] * self.D
        d2 = ((q - P) ** 2).sum(1)
        i = int(np.argmin(d2))
        return P[i], d2[i]


def rot(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s], [s, c]])


class Ring:
    def __init__(self, idx, shape, rho, angle0, omega, width, color, special=False):
        self.idx = idx
        self.shape = shape
        self.rho = rho          # nominal size (px) before the collapse offset
        self.angle0 = angle0    # gap direction at t=0
        self.omega = omega      # rad/s
        self.width = width      # stroke width (px)
        self.color = color
        self.special = special
        self.broken_at = None
        self.angle_fn = None   # optional f(ring, t) -> angle (scripted tunnels)

    def angle(self, t):
        if self.angle_fn is not None:
            return self.angle_fn(self, t)
        return self.angle0 + self.omega * t

    def om(self, t):
        if self.angle_fn is not None:
            h = 1e-3
            return (self.angle_fn(self, t + h) - self.angle_fn(self, t - h)) / (2 * h)
        return self.omega


class Ball:
    def __init__(self, pos, vel, r, color=(1, 1, 1), name=""):
        self.p = np.array(pos, float)
        self.v = np.array(vel, float)
        self.r = r
        self.color = color
        self.name = name
        self.alive = True
        self.last_hit = -1.0


class World:
    """Rings centred at the origin. size_k(t) = rho_k - offset(t) (+ base).
    collapse=True: when the innermost ring breaks, all rings shrink so that the
    next one comes to `base` px (they slide toward the ball, pushing it)."""

    def __init__(self, rings, balls, gravity=(0, 1500), base=None, collapse=True,
                 collapse_gain=7.0, collapse_vmax=2500.0, restitution=1.0,
                 vmax=1500.0, vmin=550.0, breakable=True, scale_mode=False, straighten=False,
                 jitter=0.0, seed=0):
        self.rings = rings
        self.balls = balls
        self.g = np.array(gravity, float)
        self.collapse = collapse
        self.base = base if base is not None else rings[0].rho
        self.offset = rings[0].rho - self.base   # current px offset
        self.offset_v = 0.0
        self.gain = collapse_gain
        self.cvmax = collapse_vmax
        self.e = restitution
        self.vmax = vmax
        self.vmin = vmin
        self.breakable = breakable
        # scale_mode: rings shrink by a common SCALE factor exp(ls) instead of
        # a common px offset (keeps nested polygons in proportion: infinite tunnel)
        self.scale_mode = scale_mode
        # straighten: when the ball breaks a ring it heads straight out (radially),
        # so it shoots through aligned gaps in a straight line.
        # jitter: small random deflection (rad) on wall bounces so the ball 'searches'.
        self.straighten = straighten
        self.jitter = jitter
        self.rng = np.random.default_rng(seed)
        self.ls = 0.0
        self.ls_v = 0.0
        self.nb = 0   # number of broken rings (innermost intact = rings[nb])
        self.t = 0.0
        self.events = []
        self.on_bounce = None  # callback(ball, ring, speed)

    def size(self, ring):
        if self.scale_mode:
            return ring.rho * math.exp(self.ls)
        return ring.rho - self.offset

    def target_ls(self):
        if self.nb >= len(self.rings):
            return self.ls
        r = self.rings[self.nb]
        base = self.base_fn(r) if getattr(self, "base_fn", None) else self.base
        return math.log(base / r.rho)

    def target_offset(self):
        if self.nb >= len(self.rings):
            return self.offset
        r = self.rings[self.nb]
        base = self.base_fn(r) if getattr(self, "base_fn", None) else self.base
        return r.rho - base

    def step(self, dt):
        t = self.t
        for h in getattr(self, "hooks", ()):
            h(self, t)
        # collapse dynamics (offset grows toward target)
        if self.collapse and self.scale_mode:
            d = self.target_ls() - self.ls       # <= 0 (shrinking)
            v = max(-self.cvmax, min(0.0, self.gain * d))
            self.ls_v = v
            self.ls += v * dt
        elif self.collapse:
            gap = self.target_offset() - self.offset
            v = max(0.0, min(self.cvmax, self.gain * gap))
            self.offset_v = v
            self.offset += v * dt
        for b in self.balls:
            if not b.alive:
                continue
            b.v += self.g * dt
            b.p += b.v * dt
            self._collide(b, t + dt)
            sp = math.hypot(*b.v)
            if sp > self.vmax:
                b.v *= self.vmax / sp
        if len(self.balls) > 1:
            self._ball_ball()
        self.t = t + dt

    def _ball_ball(self):
        bs = [b for b in self.balls if b.alive]
        for i in range(len(bs)):
            for j in range(i + 1, len(bs)):
                a, b = bs[i], bs[j]
                d = b.p - a.p
                dist = math.hypot(*d)
                m = a.r + b.r
                if 1e-9 < dist < m:
                    n = d / dist
                    over = m - dist
                    a.p -= n * over / 2
                    b.p += n * over / 2
                    rel = (b.v - a.v) @ n
                    if rel < 0:
                        a.v += rel * n
                        b.v -= rel * n
                        self.events.append(("clack", self.t, a, b, -rel))

    def candidate_rings(self, b):
        """Rings near the ball (by size)."""
        d = math.hypot(*b.p)
        out = []
        start = self.nb if self.breakable else 0
        for k in range(start, len(self.rings)):
            r = self.rings[k]
            if r.broken_at is not None:
                continue
            S = self.size(r)
            if S * r.shape.inr - b.r - r.width > d:
                # ball well inside this ring: no outer ring can touch it either
                # if they are concentric and larger
                if k > start + 3:
                    break
                continue
            if d - b.r - r.width > S:
                continue
            out.append(r)
        return out

    def _collide(self, b, t):
        for r in self.candidate_rings(b):
            S = self.size(r)
            th = r.angle(t)
            R = rot(th)
            q = (R.T @ b.p) / S
            c, d2 = r.shape.closest(q)
            dist = math.sqrt(d2) * S
            rr = b.r + r.width / 2
            if dist < rr:
                diff = (q - c)
                nl = diff / (np.linalg.norm(diff) + 1e-12)
                n = R @ nl
                cw = R @ c * S
                # wall velocity at contact: rotation + radial shrink
                if self.scale_mode:
                    rate = self.ls_v
                else:
                    rate = (-self.offset_v / S) if self.collapse else 0.0
                vw = r.om(t) * np.array([-cw[1], cw[0]]) + rate * cw
                b.p += n * (rr - dist)
                vrel = b.v - vw
                vn = vrel @ n
                if vn < 0:
                    e = self.e
                    b.v = b.v - (1 + e) * vn * n
                    if getattr(self, "radial_bounce", False):
                        # bounce straight back toward the centre (+ a small random tilt):
                        # the ball keeps flying in straight lines and never drifts away
                        pr = math.hypot(*b.p)
                        if pr > 1e-6 and (-b.p / pr) @ n > 0.5:
                            a = self.rng.uniform(-self.jitter, self.jitter)
                            if getattr(self, 'turn', 0.0):      # axis change after a tunnel snap: kept for a few
                                self.turn_val, self.turn_until, self.turn = self.turn, t + 0.12, 0.0   # steps, because the
                            if t < getattr(self, 'turn_until', -1.0):    # ball touches the moving wall repeatedly
                                a += self.turn_val
                            b.v = rot(a) @ (-b.p / pr) * max(math.hypot(*b.v), self.vmin)
                    elif self.jitter:
                        a = self.rng.uniform(-self.jitter, self.jitter)
                        v2 = rot(a) @ b.v
                        if v2 @ n > 0.25 * math.hypot(*v2):
                            b.v = v2
                    sp = math.hypot(*b.v)
                    if sp < self.vmin:
                        b.v *= self.vmin / max(sp, 1e-6)
                    self.events.append(("bounce", t, b, r, -vn))
                    if self.on_bounce:
                        self.on_bounce(b, r, -vn)
        if self.breakable and self.nb < len(self.rings):
            r = self.rings[self.nb]
            S = self.size(r)
            q = (rot(r.angle(t)).T @ b.p) / S
            if not r.shape.inside(q):
                r.broken_at = t
                self.events.append(("break", t, b, r, b.p.copy(), S, r.angle(t)))
                self.nb += 1
                if self.straighten:
                    d = math.hypot(*b.p)
                    if d > 1e-6:
                        b.v = b.p / d * max(math.hypot(*b.v), self.vmin)
                # the ball may already be past the next rings too (cascade)
                self._collide(b, t)


def simulate(world, duration, fps=30, sub=30, stop=None, record=None):
    """Run the world, returning per-frame snapshots."""
    frames = []
    dt = 1.0 / (fps * sub)
    nfr = int(round(duration * fps))
    for f in range(nfr):
        snap = {
            "t": world.t, "offset": world.offset, "ls": world.ls, "nb": world.nb,
            "balls": [(b.p.copy(), b.v.copy(), b.r, b.alive) for b in world.balls],
            "sub": [],
        }
        for s in range(sub):
            world.step(dt)
            if s % 10 == 9:
                snap["sub"].append([b.p.copy() for b in world.balls])
        if record:
            record(world, snap)
        frames.append(snap)
        if stop and stop(world):
            break
    return frames
