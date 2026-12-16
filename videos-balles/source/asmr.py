"""Vidéos tests « bruits satisfaisants » (sans musique).
mode "multiply" : chaque rebond peut créer une balle, l'anneau perd des PV et finit par exploser.
mode "double"   : anneaux à trous ; chaque anneau cassé double le nombre de balles.
"""
import math, subprocess, colorsys, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops
from engine import W, H, FPS, SR, FONT, FONT_B, text_c, write_wav

CX, CY = 540, 1010
SUB = 8
DT = 1.0 / (FPS * SUB)


def col(h, s=0.75, v=1.0):
    r, g, b = colorsys.hsv_to_rgb(h % 1.0, s, v)
    return (int(r * 255), int(g * 255), int(b * 255))


# ------------------------------------------------------------------ simulation
def simulate(cfg, seed):
    rng = np.random.default_rng(seed)
    mode = cfg["mode"]
    g = cfg.get("gravity", 500.0)
    vmin, vmax = cfg.get("vmin", 650.0), cfg.get("vmax", 1000.0)
    cap = cfg.get("cap", 1000)
    a0 = rng.uniform(0, 2 * math.pi)
    P = np.array([[0.0, -60.0]]); V = np.array([[math.cos(a0) * 800, math.sin(a0) * 800]])
    G = np.array([0]); Rb = np.array([cfg.get("r0", 20.0)])
    if mode == "multiply":
        radii = [cfg["R"]]; gaps = [0.0]; spins = [0.0]
        hp0 = cfg["hp"]; hp = hp0
    else:
        K = cfg["rings"]
        radii = list(np.linspace(cfg["r_in"], cfg["r_out"], K))
        gaps = [math.radians(cfg["eff_in"] * cfg.get("eff_k", 0.5) ** i) / 2 for i in range(K)]
        spins = [cfg["spin"] * (1 if i % 2 == 0 else -1) * (1 + 0.15 * i) for i in range(K)]
        hp0 = hp = 0
    k = 0  # anneau qui contient les balles (None = libres)
    t = 0.0
    frames, events = [], []
    broke_at = None
    t_end = cfg.get("t_max", 60.0)
    while t < t_end:
        for _ in range(SUB):
            t += DT
            V[:, 1] += g * DT
            P += V * DT
            if k is None:
                continue
            R = radii[k]
            d = np.hypot(P[:, 0], P[:, 1])
            out = np.where(d + Rb > R)[0]
            if len(out) == 0:
                continue
            ang_ring = spins[k] * t
            new_P, new_V, new_G, new_R = [], [], [], []
            broke = False
            for i in out:
                n = P[i] / d[i]
                if gaps[k] > 0:
                    a = math.atan2(n[1], n[0]) - ang_ring
                    a = (a + math.pi) % (2 * math.pi) - math.pi
                    if abs(a - math.pi / 2) < gaps[k]:
                        broke = True
                        continue
                vn = V[i] @ n
                if vn > 0:
                    V[i] -= 2 * vn * n
                P[i] = n * (R - Rb[i] - 0.5)
                s = math.hypot(*V[i])
                s2 = min(vmax, max(vmin, s))
                V[i] *= s2 / s
                events.append(("hit", t, int(G[i]), float(P[i, 0]), float(P[i, 1]), k))
                if mode == "multiply":
                    hp -= 1
                    if len(P) + len(new_P) < cap and rng.random() < max(cfg["p_lo"], cfg["p_hi"] / (1 + len(P) / cfg["p_n"])):
                        th = rng.choice([-1, 1]) * rng.uniform(0.35, 1.0)
                        c, s_ = math.cos(th), math.sin(th)
                        new_V.append([V[i, 0] * c - V[i, 1] * s_, V[i, 0] * s_ + V[i, 1] * c])
                        new_P.append(P[i] - n * 2); new_G.append(G[i] + 1); new_R.append(cfg.get("rb", 11.0))
            if new_P:
                P = np.vstack([P, new_P]); V = np.vstack([V, new_V])
                G = np.concatenate([G, new_G]); Rb = np.concatenate([Rb, new_R])
            if mode == "multiply" and hp <= 0 and broke_at is None:
                broke_at = t; events.append(("break", t, 0, 0, 0, k)); k = None
                n = P / np.maximum(1, np.hypot(P[:, 0], P[:, 1]))[:, None]
                V += n * 500
            elif broke:
                events.append(("ring", t, k, 0, 0, len(P)))
                # doublement : chaque balle reçoit une jumelle
                m = min(len(P), cap - len(P))
                if m > 0:
                    th = rng.uniform(0.3, 0.8, m) * rng.choice([-1, 1], m)
                    c, s_ = np.cos(th), np.sin(th)
                    nv = np.stack([V[:m, 0] * c - V[:m, 1] * s_, V[:m, 0] * s_ + V[:m, 1] * c], 1)
                    P = np.vstack([P, P[:m]]); V = np.vstack([V, nv])
                    G = np.concatenate([G, G[:m] + 1]); Rb = np.concatenate([Rb, np.full(m, cfg.get("rb", 11.0))])
                    Rb[:] = np.maximum(cfg.get("rb_min", 7.0), Rb * cfg.get("shrink", 0.93))
                k = k + 1 if k + 1 < len(radii) else None
                if k is None:
                    broke_at = t; events[-1] = ("break", t, len(radii) - 1, 0, 0, len(P))
                    n = P / np.maximum(1, np.hypot(P[:, 0], P[:, 1]))[:, None]
                    V += n * 500
        frames.append(dict(P=P.copy(), G=G.copy(), Rb=Rb.copy(), k=k, hp=hp, t=t))
        if broke_at is not None and t > broke_at + cfg.get("outro", 3.2):
            break
    return dict(frames=frames, events=events, broke=broke_at, hp0=hp0, radii=radii, gaps=gaps, spins=spins,
                hits=sum(1 for e in events if e[0] == "hit"), n_final=len(P))


def pick(cfg, lo, hi, tries=40):
    best = None
    for s in ([cfg["seed"]] if "seed" in cfg else range(tries)):
        r = simulate(dict(cfg, t_max=hi + 1), s)
        r["seed"] = s
        if r["broke"] is not None and lo <= r["broke"] <= hi:
            return r
        if r["broke"] is not None and (best is None or abs(r["broke"] - (lo + hi) / 2) < abs(best["broke"] - (lo + hi) / 2)):
            best = r
        print("  seed", s, "casse", r["broke"] and round(r["broke"], 1), "balles", r["n_final"], flush=True)
    return best


# ------------------------------------------------------------------ son
PENTA = [0, 2, 4, 7, 9]


def dwip(f, vol=1.0):
    n = int(0.13 * SR); t = np.arange(n) / SR
    fr = f * (1 + 0.45 * np.exp(-t / 0.012))
    ph = 2 * np.pi * np.cumsum(fr) / SR
    env = (1 - np.exp(-t / 0.0015)) * np.exp(-t / 0.045)
    s = (np.sin(ph) + 0.18 * np.sin(2 * ph)) * env
    return vol * s


def crackle(rng, dur=0.35, vol=0.6, bass=70):
    n = int(dur * SR); out = np.zeros(n); t = np.arange(n) / SR
    for _ in range(45):
        o = int(rng.uniform(0, dur * 0.8) * SR); L = int(0.004 * SR)
        c = rng.standard_normal(L) * np.exp(-np.arange(L) / (0.001 * SR))
        out[o:o + L] += c[:n - o] * rng.uniform(0.3, 1)
    out = out - np.convolve(out, np.ones(4) / 4, mode="same")
    out += 0.8 * np.sin(2 * np.pi * bass * t) * np.exp(-t * 14)
    return vol * out


def glass(rng, dur=1.6, vol=0.8, n_tink=40):
    n = int(dur * SR); t = np.arange(n) / SR; out = np.zeros(n)
    noise = rng.standard_normal(n) * np.exp(-t * 9)
    out += 0.7 * (noise - np.convolve(noise, np.ones(5) / 5, mode="same"))
    for _ in range(n_tink):
        o = int(abs(rng.normal(0, 0.25)) * SR)
        if o >= n - 100: continue
        f = rng.uniform(2200, 6500); L = int(0.25 * SR); tt = np.arange(L) / SR
        s = np.sin(2 * np.pi * f * tt) * np.exp(-tt * rng.uniform(15, 35)) * rng.uniform(0.1, 0.35)
        out[o:o + L] += s[:n - o]
    return vol * out


def boom(vol=1.0, dur=1.2):
    n = int(dur * SR); t = np.arange(n) / SR
    f = 38 + 60 * np.exp(-t * 18)
    return vol * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 3.5)


def bloop(vol=0.6):
    n = int(0.22 * SR); t = np.arange(n) / SR
    f = 380 * 2 ** (t / 0.22 * 1.3)
    return vol * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * t / 0.22) ** 0.6


def build_audio(cfg, res, total):
    rng = np.random.default_rng(7)
    n = int(total * SR) + 3 * SR
    hits_bus = np.zeros(n); fx = np.zeros(n)
    root = cfg.get("root_hz", 880.0)
    bank = {}
    def pitch(idx):
        if idx not in bank:
            o, s = divmod(min(idx, 9), 5)
            bank[idx] = dwip(root * 2 ** ((PENTA[s] + 12 * o) / 12))
        return bank[idx]
    win = SR // 100
    buckets = {}
    for e in res["events"]:
        if e[0] == "hit":
            buckets.setdefault(int(e[1] * SR) // win, []).append(e)
    for b, evs in buckets.items():
        sel = evs if len(evs) <= 3 else [evs[i] for i in rng.choice(len(evs), 3, replace=False)]
        gain = 0.5 / math.sqrt(len(sel))
        for e in sel:
            key = e[2] if cfg["mode"] == "multiply" else e[5] + (e[2] % 2)
            sg = pitch(key) * gain * rng.uniform(0.75, 1.0)
            o = b * win + int(rng.uniform(0, win))
            hits_bus[o:o + len(sg)] += sg[:n - o]
    # limiteur doux : les chocs ne dépassent jamais un niveau confortable
    L = int(0.08 * SR)
    env = np.sqrt(np.convolve(hits_bus ** 2, np.ones(L) / L, mode="same")) + 1e-6
    target = cfg.get("hits_rms", 0.11)
    gain = np.minimum(1.0, target / env)
    gain = np.convolve(gain, np.ones(L) / L, mode="same")
    hits_bus *= gain
    lp = np.convolve(hits_bus, np.ones(5) / 5, mode='same'); hits_bus = 0.35 * hits_bus + 0.65 * lp
    hp0 = res["hp0"]
    if cfg["mode"] == "multiply":
        hits = [e[1] for e in res["events"] if e[0] == "hit"]
        for c in cfg.get("cracks", []):
            idx = int(hp0 * c) - 1
            if idx < len(hits):
                sg = crackle(rng, vol=0.55); o = int(hits[idx] * SR); fx[o:o + len(sg)] += sg[:n - o]
    for e in res["events"]:
        o = int(e[1] * SR)
        if e[0] == "ring":
            for sg in (glass(rng, 1.0, 0.28, 20), bloop(0.3)):
                fx[o:o + len(sg)] += sg[:n - o]
        if e[0] == "break":
            hits_bus[o:] *= np.exp(-np.arange(n - o) / (0.25 * SR))
            for sg in (glass(rng, 2.6, 0.9, 120), boom(1.0, 1.8)):
                fx[o:o + len(sg)] += sg[:n - o]
    fx *= 0.85 / max(1e-6, np.max(np.abs(fx)))
    out = (hits_bus + fx)[:int(total * SR)]
    return out / max(1.0, np.max(np.abs(out)) / 0.95)


# ------------------------------------------------------------------ rendu
def fmt(n):
    return f"{n:,}".replace(",", " ")


def crack_paths(rng, R, count):
    paths = []
    for _ in range(count):
        a = rng.uniform(0, 2 * math.pi); pts = []
        r = R + rng.uniform(-6, 6)
        for j in range(7):
            aa = a + j * rng.uniform(0.02, 0.05) * rng.choice([-1, 1])
            rr = r + rng.uniform(-14, 14)
            pts.append((CX + rr * math.cos(aa), CY + rr * math.sin(aa)))
        paths.append(pts)
    return paths


def render(cfg, res, out_mp4, wav):
    rng = np.random.default_rng(3)
    frames = res["frames"]; total = len(frames) / FPS
    write_wav(wav, build_audio(cfg, res, total))
    top, bot = np.array(cfg["bg_top"], float), np.array(cfg["bg_bot"], float)
    yy = np.linspace(0, 1, H)[:, None, None]
    bg = Image.fromarray((top * (1 - yy) + bot * yy).repeat(W, 1).astype(np.uint8))
    radii, gaps, spins = res["radii"], res["gaps"], res["spins"]
    hp0 = res["hp0"]; cracks = cfg.get("cracks", [])
    paths = crack_paths(rng, radii[0], 4 * len(cracks)) if cfg["mode"] == "multiply" else []
    frags = []  # [x, y, vx, vy, ang, va, len, color, t0]
    sparks = []
    hit_ev = [e for e in res["events"] if e[0] == "hit"]
    ring_ev = [e for e in res["events"] if e[0] in ("ring", "break")]
    hi = 0; ri = 0; nhits = 0; shake = 0.0; flash = 0.0
    proc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                             "-r", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "medium", "-crf", "19",
                             "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart",
                             out_mp4], stdin=subprocess.PIPE)
    for fi, fr in enumerate(frames):
        t = fr["t"]
        while hi < len(hit_ev) and hit_ev[hi][1] <= t:
            e = hit_ev[hi]; hi += 1; nhits += 1
            if len(sparks) < 400 and rng.random() < (1.0 if nhits < 300 else 0.15):
                for _ in range(2):
                    a = rng.uniform(0, 2 * math.pi)
                    sparks.append([CX + e[3], CY + e[4], math.cos(a) * 160, math.sin(a) * 160, 0.35, e[2]])
        while ri < len(ring_ev) and ring_ev[ri][1] <= t:
            e = ring_ev[ri]; ri += 1
            R = radii[e[2]]
            big = e[0] == "break"
            shake = 26 if big else 10; flash = 0.55 if big else 0.25
            nf = 46 if big else 30
            for j in range(nf):
                a = 2 * math.pi * j / nf + rng.uniform(-0.05, 0.05)
                sp = rng.uniform(250, 700) * (1.4 if big else 1)
                frags.append([CX + R * math.cos(a), CY + R * math.sin(a), math.cos(a) * sp, math.sin(a) * sp - 200,
                              a + math.pi / 2, rng.uniform(-8, 8), 2 * math.pi * R / nf * 0.8, ring_color(cfg, e[2], hp0, 0), t])
        img = bg.copy(); d = ImageDraw.Draw(img)
        ox, oy = (rng.uniform(-shake, shake), rng.uniform(-shake, shake)) if shake > 0.5 else (0, 0)
        shake *= 0.86
        k = fr["k"]
        # anneaux
        if k is not None:
            for i in range(k, len(radii)):
                R = radii[i]; c = ring_color(cfg, i, hp0, fr["hp"])
                th = cfg.get("thick", 12)
                if gaps[i] > 0:
                    rot = math.degrees(spins[i] * t) + 90
                    gd = math.degrees(gaps[i]) + math.degrees(math.asin(min(1, float(fr["Rb"].mean()) / R)))
                    d.arc([CX + ox - R, CY + oy - R, CX + ox + R, CY + oy + R], rot + gd, rot + 360 - gd, fill=c, width=th)
                else:
                    wob = 0
                    if cfg["mode"] == "multiply" and fr["hp"] < hp0 * 0.25:
                        wob = rng.uniform(-3, 3)
                    d.ellipse([CX + ox - R - wob, CY + oy - R - wob, CX + ox + R + wob, CY + oy + R + wob], outline=c, width=th)
            if cfg["mode"] == "multiply":
                lost = 1 - fr["hp"] / hp0
                for ci, c in enumerate(cracks):
                    if lost >= c:
                        for p in paths[ci * 4:(ci + 1) * 4]:
                            d.line([(x + ox, y + oy) for x, y in p], fill=(20, 10, 10), width=5)
        # fragments
        keep = []
        for f in frags:
            age = t - f[8]
            if age > 2.2: continue
            f[0] += f[2] / FPS; f[1] += f[3] / FPS; f[3] += 900 / FPS; f[4] += f[5] / FPS
            hl = f[6] / 2
            dx, dy = math.cos(f[4]) * hl, math.sin(f[4]) * hl
            d.line([(f[0] - dx + ox, f[1] - dy + oy), (f[0] + dx + ox, f[1] + dy + oy)], fill=f[7], width=cfg.get("thick", 12))
            keep.append(f)
        frags = keep
        # étincelles
        keep = []
        for s in sparks:
            s[4] -= 1 / FPS
            if s[4] <= 0: continue
            s[0] += s[2] / FPS; s[1] += s[3] / FPS
            c = col(cfg["hue0"] + s[5] * cfg.get("hue_step", 0.09), 0.5, 1.0)
            r = 3
            d.ellipse([s[0] - r + ox, s[1] - r + oy, s[0] + r + ox, s[1] + r + oy], fill=c)
            keep.append(s)
        sparks = keep
        # balles
        P, Gn, Rb = fr["P"], fr["G"], fr["Rb"]
        for j in range(len(P)):
            x, y, r = CX + P[j, 0] + ox, CY + P[j, 1] + oy, Rb[j]
            if -50 < x < W + 50 and -50 < y < H + 50:
                d.ellipse([x - r, y - r, x + r, y + r], fill=col(cfg["hue0"] + Gn[j] * cfg.get("hue_step", 0.09)),
                          outline=(255, 255, 255), width=2 if r > 9 else 1)
        # lueur
        small = img.resize((W // 4, H // 4), Image.BILINEAR).filter(ImageFilter.GaussianBlur(6))
        img = ImageChops.add(img, ImageChops.multiply(small.resize((W, H), Image.BILINEAR), Image.new("RGB", (W, H), (150, 150, 150))))
        if flash > 0.02:
            img = Image.blend(img, Image.new("RGB", (W, H), (255, 255, 255)), flash); flash *= 0.8
        d = ImageDraw.Draw(img)
        # textes
        text_c(d, 150, cfg["title"][0], 70)
        text_c(d, 240, cfg["title"][1], 54, fill=(255, 225, 120))
        nb = len(P)
        if cfg["mode"] == "multiply":
            pct = max(0, fr["hp"]) / hp0
            text_c(d, 1560, f"Balles : {fmt(nb)}", 66)
            bx, by, bw, bh = 190, 1660, 700, 34
            d.rounded_rectangle([bx, by, bx + bw, by + bh], 17, outline=(255, 255, 255), width=4)
            if pct > 0:
                d.rounded_rectangle([bx + 6, by + 6, bx + 6 + (bw - 12) * pct, by + bh - 6], 11, fill=hp_col(pct))
            text_c(d, 1735, f"Anneau : {int(math.ceil(pct * 100))} %", 46, fill=hp_col(pct))
        else:
            left = len(radii) - (k if k is not None else len(radii))
            text_c(d, 1560, f"Balles : {fmt(nb)}", 66)
            text_c(d, 1660, f"Anneaux restants : {left}", 50, fill=(255, 225, 120))
        if res["broke"] is not None and t > res["broke"] + 0.4:
            text_c(d, 470, cfg["reveal"][0].format(hits=fmt(res["hits"]), n=fmt(res["n_final"])), 92, fill=(255, 235, 90))
            text_c(d, 580, cfg["reveal"][1].format(hits=fmt(res["hits"]), n=fmt(res["n_final"])), 54)
        proc.stdin.write(img.tobytes())
    proc.stdin.close(); proc.wait()
    return total


def hp_col(p):
    return col(0.33 * p, 0.85, 1.0)


def ring_color(cfg, i, hp0, hp):
    if cfg["mode"] == "multiply":
        p = max(0, hp) / hp0
        return col(0.33 * p * 0.5 + 0.0, 0.25 + 0.6 * (1 - p), 1.0) if p < 0.999 else (235, 235, 245)
    return col(cfg["hue0"] + 0.5 * i / cfg.get("rings", 1), 0.7, 1.0)


TESTS = [
    dict(mode="multiply", slug="test1_chaque-rebond-cree-une-balle", R=430, hp=5200, p_hi=0.7, p_lo=0.1, p_n=12, cap=1100, r0=22, rb=11,
         gravity=500, vmin=650, vmax=950, thick=16, cracks=[0.25, 0.5, 0.75, 0.9], hue0=0.55, hue_step=0.083,
         root_hz=740.0, bg_top=(12, 14, 34), bg_bot=(2, 2, 8),
         title=["Chaque rebond peut", "créer une nouvelle balle"],
         reveal=["L'ANNEAU A CÉDÉ !", "{hits} rebonds · {n} balles"], target=(28, 38)),
    dict(mode="double", slug="test2_chaque-anneau-casse-double-les-balles", rings=10, r_in=170, r_out=470,
         eff_in=60, eff_k=0.56, spin=0.9, cap=1024, r0=20, rb=16, rb_min=6, shrink=0.88,
         gravity=500, vmin=650, vmax=950, thick=10, hue0=0.92, hue_step=0.07,
         root_hz=196.0, seed=4, hits_rms=0.075, bg_top=(30, 8, 30), bg_bot=(4, 0, 6),
         title=["1 balle. 10 anneaux.", "Chaque anneau cassé double les balles"],
         reveal=["1 → {n} !", "Tu pensais en avoir combien ?"], target=(28, 40)),
]

if __name__ == "__main__":
    import time, os
    OUT = "/home/user/freellmapi/videos-balles/tests-asmr"
    os.makedirs(OUT, exist_ok=True)
    for cfg in TESTS:
        if len(sys.argv) > 1 and not any(cfg["slug"].startswith(a) for a in sys.argv[1:]):
            continue
        t0 = time.time()
        res = pick(cfg, *cfg["target"])
        print(cfg["slug"], "seed", res["seed"], "casse à", round(res["broke"], 1), "balles", res["n_final"], "rebonds", res["hits"], flush=True)
        if "--sim" in sys.argv:
            continue
        tot = render(cfg, res, f"{OUT}/{cfg['slug']}.mp4", f"/tmp/claude-0/s/359537608595/scratchpad/balles/{cfg['slug']}.wav")
        print(cfg["slug"], f"durée {tot:.1f}s rendu {time.time() - t0:.0f}s", flush=True)
