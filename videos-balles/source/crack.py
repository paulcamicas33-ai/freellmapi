"""Test « anneau épais qui craque » : chaque choc fissure l'anneau à l'endroit de l'impact,
seule la zone ×2 (qui tourne) fait se dédoubler une balle. Pas de musique, bruits uniquement."""
import math, subprocess, sys, time, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops
from engine import W, H, FPS, SR, text_c, write_wav
from asmr import col, fmt, glass, boom, PENTA

CX, CY = 540, 1000
SUB = 8
DT = 1.0 / (FPS * SUB)

CFG = dict(slug="test3_anneau-qui-craque-zone-x2", R_in=330, thick=95, sectors=24, dmax=480, levels=10,
           zones=2, zone_deg=28, zone_speed=0.9, cap=600, r0=24, rb=12, gravity=450, vmin=700, vmax=950,
           hue0=0.55, hue_step=0.085, root_hz=262.0, hits_rms=0.075, bg_top=(14, 16, 30), bg_bot=(2, 2, 6),
           title=["Touche une zone ×2 = se dédouble", "Combien avant que l'anneau explose ?"],
           target=(20, 36), seed=7)


def simulate(c, seed, t_max):
    rng = np.random.default_rng(seed)
    a0 = rng.uniform(0, 2 * math.pi)
    P = np.array([[0.0, -40.0]]); V = np.array([[math.cos(a0) * 850, math.sin(a0) * 850]])
    G = np.array([0]); Rb = np.array([float(c["r0"])])
    NS = c["sectors"]; dmg = np.zeros(NS)
    hz = math.radians(c["zone_deg"]) / 2
    t = 0.0; frames = []; ev = []; broke = None; inside = True
    while t < t_max:
        for _ in range(SUB):
            t += DT
            V[:, 1] += c["gravity"] * DT
            P += V * DT
            if not inside:
                continue
            d = np.hypot(P[:, 0], P[:, 1])
            out = np.where(d + Rb > c["R_in"])[0]
            if not len(out):
                continue
            zc = c["zone_speed"] * t
            nP, nV, nG, nR = [], [], [], []
            for i in out:
                n = P[i] / d[i]
                vn = V[i] @ n
                if vn > 0: V[i] -= 2 * vn * n
                P[i] = n * (c["R_in"] - Rb[i] - 0.5)
                s = math.hypot(*V[i]); V[i] *= min(c["vmax"], max(c["vmin"], s)) / s
                a = math.atan2(n[1], n[0])
                sec = int((a % (2 * math.pi)) / (2 * math.pi) * NS) % NS
                inzone = any(abs((a - zc - 2 * math.pi * z / c["zones"] + math.pi) % (2 * math.pi) - math.pi) < hz
                             for z in range(c["zones"]))
                if not inzone:
                    dmg[sec] += 1; dmg[(sec + 1) % NS] += 0.35; dmg[sec - 1] += 0.35
                ev.append(("hit", t, int(G[i]), float(P[i, 0]), float(P[i, 1]), sec, inzone))
                if inzone and len(P) + len(nP) < c["cap"]:
                    th = rng.choice([-1, 1]) * rng.uniform(0.4, 0.9)
                    cs, sn = math.cos(th), math.sin(th)
                    nV.append([V[i, 0] * cs - V[i, 1] * sn, V[i, 0] * sn + V[i, 1] * cs])
                    nP.append(P[i] - n * 3); nG.append(G[i] + 1); nR.append(c["rb"])
                    ev.append(("double", t, int(G[i]) + 1, float(P[i, 0]), float(P[i, 1]), sec, True))
            if nP:
                P = np.vstack([P, nP]); V = np.vstack([V, nV])
                G = np.concatenate([G, nG]); Rb = np.concatenate([Rb, nR])
            if dmg.max() >= c["dmax"]:
                broke = t; inside = False
                bs = int(dmg.argmax())
                ev.append(("break", t, 0, 0, 0, bs, False))
                n = P / np.maximum(1, np.hypot(P[:, 0], P[:, 1]))[:, None]
                V += n * 450
        frames.append(dict(P=P.copy(), G=G.copy(), Rb=Rb.copy(), dmg=dmg.copy(), t=t, inside=inside))
        if broke is not None and t > broke + 3.3:
            break
    return dict(frames=frames, events=ev, broke=broke, n_final=len(P),
                hits=sum(1 for e in ev if e[0] == "hit"), doubles=sum(1 for e in ev if e[0] == "double"))


def pick(c, lo, hi, tries=30):
    best = None
    for s in ([c['seed']] if 'seed' in c else range(tries)):
        r = simulate(c, s, hi + 1); r["seed"] = s
        print("  seed", s, "casse", r["broke"] and round(r["broke"], 1), "balles", r["n_final"], flush=True)
        if r["broke"] is not None and lo <= r["broke"] <= hi:
            return r
        if r["broke"] is not None and (best is None or abs(r["broke"] - (lo + hi) / 2) < abs(best["broke"] - (lo + hi) / 2)):
            best = r
    return best


# ------------------------------------------------------------------ son
def tk(rng, vol=0.5):
    """petit craquement sec (pierre/glace qui se fend)"""
    n = int(0.09 * SR); t = np.arange(n) / SR
    x = rng.standard_normal(n) * np.exp(-t / 0.006)
    x = x - np.convolve(x, np.ones(3) / 3, mode="same")
    x += 0.5 * np.sin(2 * np.pi * rng.uniform(140, 220) * t) * np.exp(-t / 0.02)
    return vol * x


def marimba(f, vol=1.0):
    """pluck chaud de marimba/kalimba : fondamentale + partiel à 4x qui meurt vite, attaque douce"""
    n = int(0.42 * SR); t = np.arange(n) / SR
    env = (1 - np.exp(-t / 0.0025)) * np.exp(-t / 0.11)
    s = np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * f * 4 * t) * np.exp(-t / 0.03) + 0.12 * np.sin(2 * np.pi * f * 2 * t)
    return vol * env * s


def chime(f, vol=0.5):
    n = int(0.35 * SR); t = np.arange(n) / SR
    env = (1 - np.exp(-t / 0.003)) * np.exp(-t / 0.12)
    return vol * env * (np.sin(2 * np.pi * f * t) + 0.5 * np.sin(2 * np.pi * f * 1.5 * t) + 0.25 * np.sin(2 * np.pi * f * 2 * t))


def audio(c, res, total):
    rng = np.random.default_rng(5)
    n = int(total * SR) + 3 * SR
    hb = np.zeros(n); fx = np.zeros(n)
    win = SR // 100; buckets = {}
    for e in res["events"]:
        if e[0] == "hit" and not e[6]:
            buckets.setdefault(int(e[1] * SR) // win, []).append(e)
    bank = {}
    for b, evs in buckets.items():
        sel = evs if len(evs) <= 3 else [evs[i] for i in rng.choice(len(evs), 3, replace=False)]
        for e in sel:
            k = e[5] % 10
            if k not in bank:
                o, s = divmod(k, 5); bank[k] = marimba(c["root_hz"] * 2 ** ((PENTA[s] + 12 * o) / 12))
            sg = bank[k] * 0.5 / math.sqrt(len(sel)) * rng.uniform(0.75, 1.0)
            o = b * win + int(rng.uniform(0, win)); hb[o:o + len(sg)] += sg[:n - o]
    L = int(0.08 * SR)
    env = np.sqrt(np.convolve(hb ** 2, np.ones(L) / L, mode="same")) + 1e-6
    hb *= np.convolve(np.minimum(1, c["hits_rms"] / env), np.ones(L) / L, mode="same")
    # dédoublements : petit carillon clair qui monte avec la génération (limité)
    last = -1.0
    for e in res["events"]:
        if e[0] == "double" and e[1] - last > 0.06:
            last = e[1]
            f = c["root_hz"] * 2 * 2 ** (PENTA[e[2] % 5] / 12 + (e[2] // 5 % 2))
            sg = chime(f, 0.16); o = int(e[1] * SR); fx[o:o + len(sg)] += sg[:n - o]
    # craquements : à chaque nouveau niveau de fissure
    NS, Lv, dmax = c["sectors"], c["levels"], c["dmax"]
    lvl = np.zeros(NS, int); dmg = np.zeros(NS); lastc = -1.0
    for e in res["events"]:
        if e[0] == "hit" and not e[6]:
            s = e[5]
            for ss, w in ((s, 1), ((s + 1) % NS, 0.35), ((s - 1) % NS, 0.35)):
                dmg[ss] += w
                nl = level(dmg[ss], dmax, Lv)
                if nl > lvl[ss]:
                    lvl[ss] = nl
                    if e[1] - lastc > 0.05:
                        lastc = e[1]
                        sg = tk(rng, 0.07 + 0.03 * nl); o = int(e[1] * SR); fx[o:o + len(sg)] += sg[:n - o]
        if e[0] == "break":
            o = int(e[1] * SR)
            hb[o:] *= np.exp(-np.arange(n - o) / (0.2 * SR))
            for sg in (glass(rng, 2.6, 0.85, 110), boom(1.0, 1.8)):
                fx[o:o + len(sg)] += sg[:n - o]
    fx *= 0.85 / max(1e-6, np.max(np.abs(fx)))
    out = (hb + fx)[:int(total * SR)]
    return out / max(1.0, np.max(np.abs(out)) / 0.95)


def level(d, dmax, L):
    # racine : les fissures apparaissent vite puis grandissent lentement
    return min(L, int(math.ceil(L * min(1, d / dmax) ** 0.4 - 1e-9)))


# ------------------------------------------------------------------ rendu
def crack_geom(rng, c):
    NS, L = c["sectors"], c["levels"]
    Ri, T = c["R_in"], c["thick"]
    geo = []
    for s in range(NS):
        a = (s + rng.uniform(0.25, 0.75)) / NS * 2 * math.pi
        main = [(Ri - 2, a)]
        for l in range(1, L + 1):
            main.append((Ri + T * l / L * 1.04, main[-1][1] + rng.uniform(-0.045, 0.045)))
        br = []
        for l0 in range(1, L - 1, 2):
            r0, a0 = main[l0]; side = rng.choice([-1, 1]); pts = [(r0, a0)]
            ln = rng.integers(3, 6)
            for j in range(1, ln):
                pts.append((r0 + T * 0.09 * j, a0 + side * (0.035 * j + rng.uniform(0, 0.02))))
            br.append((l0, pts))
        geo.append((main, br))
    return geo


def polar(r, a, ox, oy):
    return (CX + ox + r * math.cos(a), CY + oy + r * math.sin(a))


def render(c, res, out, wav):
    rng = np.random.default_rng(11)
    frames = res["frames"]; total = len(frames) / FPS
    write_wav(wav, audio(c, res, total))
    top, bot = np.array(c["bg_top"], float), np.array(c["bg_bot"], float)
    yy = np.linspace(0, 1, H)[:, None, None]
    bg = Image.fromarray((top * (1 - yy) + bot * yy).repeat(W, 1).astype(np.uint8))
    geo = crack_geom(rng, c)
    Ri, T, NS, Lv = c["R_in"], c["thick"], c["sectors"], c["levels"]
    Rm = Ri + T / 2
    ev = [e for e in res["events"] if e[0] in ("hit", "double", "break")]
    ei = 0; sparks = []; chips = []; frags = []; shake = 0.0; flash = 0.0; nd = 0
    proc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                             "-r", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "medium", "-crf", "19",
                             "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart",
                             out], stdin=subprocess.PIPE)
    prev_lvl = np.zeros(NS, int)
    for fr in frames:
        t = fr["t"]
        while ei < len(ev) and ev[ei][1] <= t:
            e = ev[ei]; ei += 1
            if e[0] == "double":
                nd += 1
                if len(sparks) < 300:
                    for _ in range(6):
                        a = rng.uniform(0, 2 * math.pi)
                        sparks.append([CX + e[3], CY + e[4], math.cos(a) * 260, math.sin(a) * 260, 0.4, e[2]])
            elif e[0] == "break":
                shake, flash = 28, 0.6
                bs = e[5]
                for j in range(40):
                    a = 2 * math.pi * j / 40
                    near = abs(((a - (bs + 0.5) / NS * 2 * math.pi) + math.pi) % (2 * math.pi) - math.pi)
                    sp = rng.uniform(300, 650) + 500 * max(0, 1 - near / 1.2)
                    frags.append([CX + Rm * math.cos(a), CY + Rm * math.sin(a), math.cos(a) * sp, math.sin(a) * sp - 150,
                                  a + math.pi / 2, rng.uniform(-6, 6), 2 * math.pi * Rm / 40 * 0.85, t])
        lv = np.array([level(x, c["dmax"], Lv) for x in fr["dmg"]])
        grew = np.where(lv > prev_lvl)[0]
        for s in grew:
            if len(chips) < 250:
                r, a = geo[s][0][min(lv[s], Lv)]
                for _ in range(2):
                    chips.append([CX + r * math.cos(a), CY + r * math.sin(a), rng.uniform(-90, 90), rng.uniform(-200, 0), 1.2])
        prev_lvl = lv
        img = bg.copy(); d = ImageDraw.Draw(img)
        ox, oy = (rng.uniform(-shake, shake), rng.uniform(-shake, shake)) if shake > 0.5 else (0, 0)
        shake *= 0.86
        worst = fr["dmg"].max() / c["dmax"]
        if fr["inside"]:
            # anneau épais : la couleur rougit avec les dégâts
            p = min(1, worst)
            base = (int(205 + 40 * p), int(215 - 120 * p), int(230 - 150 * p))
            if p > 0.85:
                jit = rng.uniform(-2.5, 2.5); ox += jit; oy += jit
            d.ellipse([CX + ox - Ri - T, CY + oy - Ri - T, CX + ox + Ri + T, CY + oy + Ri + T], fill=base)
            d.ellipse([CX + ox - Ri, CY + oy - Ri, CX + ox + Ri, CY + oy + Ri], fill=(8, 9, 18))
            # zone ×2 qui tourne
            zd = c["zone_deg"] / 2
            for z in range(c["zones"]):
                zc = math.degrees(c["zone_speed"] * t) + 360 * z / c["zones"]
                d.arc([CX + ox - Ri - 2, CY + oy - Ri - 2, CX + ox + Ri + 2, CY + oy + Ri + 2], zc - zd, zc + zd,
                      fill=(60, 255, 150), width=26)
                za = math.radians(zc); zx, zy = polar(Ri - 62, za, ox, oy)
                text_c_at(d, zx, zy, "×2", 44, (60, 255, 150))
            # fissures
            for s in range(NS):
                l = lv[s]
                if l <= 0: continue
                main, br = geo[s]
                pts = [polar(r, a, ox, oy) for r, a in main[:l + 1]]
                d.line(pts, fill=(20, 10, 15), width=3 + l // 2, joint="curve")
                for l0, bp in br:
                    if l > l0:
                        k = min(len(bp), l - l0 + 1)
                        d.line([polar(r, a, ox, oy) for r, a in bp[:k]], fill=(30, 15, 20), width=2 + l // 4, joint="curve")
        # éclats qui tombent
        keep = []
        for ch in chips:
            ch[4] -= 1 / FPS
            if ch[4] <= 0: continue
            ch[0] += ch[2] / FPS; ch[1] += ch[3] / FPS; ch[3] += 1000 / FPS
            d.rectangle([ch[0] - 3 + ox, ch[1] - 3 + oy, ch[0] + 3 + ox, ch[1] + 3 + oy], fill=(200, 205, 220))
            keep.append(ch)
        chips = keep
        keep = []
        for f in frags:
            if t - f[7] > 2.4: continue
            f[0] += f[2] / FPS; f[1] += f[3] / FPS; f[3] += 900 / FPS; f[4] += f[5] / FPS
            hl = f[6] / 2; dx, dy = math.cos(f[4]) * hl, math.sin(f[4]) * hl
            d.line([(f[0] - dx + ox, f[1] - dy + oy), (f[0] + dx + ox, f[1] + dy + oy)], fill=(235, 120, 90), width=int(T * 0.8))
            keep.append(f)
        frags = keep
        keep = []
        for s in sparks:
            s[4] -= 1 / FPS
            if s[4] <= 0: continue
            s[0] += s[2] / FPS; s[1] += s[3] / FPS
            d.ellipse([s[0] - 4 + ox, s[1] - 4 + oy, s[0] + 4 + ox, s[1] + 4 + oy], fill=(120, 255, 170))
            keep.append(s)
        sparks = keep
        P, Gn, Rb = fr["P"], fr["G"], fr["Rb"]
        for j in range(len(P)):
            x, y, r = CX + P[j, 0] + ox, CY + P[j, 1] + oy, Rb[j]
            if -40 < x < W + 40 and -40 < y < H + 40:
                d.ellipse([x - r, y - r, x + r, y + r], fill=col(c["hue0"] + Gn[j] * c["hue_step"]), outline=(255, 255, 255), width=2)
        small = img.resize((W // 4, H // 4), Image.BILINEAR).filter(ImageFilter.GaussianBlur(6))
        img = ImageChops.add(img, ImageChops.multiply(small.resize((W, H), Image.BILINEAR), Image.new("RGB", (W, H), (120, 120, 120))))
        if flash > 0.02:
            img = Image.blend(img, Image.new("RGB", (W, H), (255, 255, 255)), flash); flash *= 0.8
        d = ImageDraw.Draw(img)
        text_c(d, 150, c["title"][0], 64, fill=(120, 255, 170))
        text_c(d, 235, c["title"][1], 54, fill=(255, 225, 120))
        text_c(d, 1555, f"Balles : {fmt(len(P))}", 70)
        sol = max(0.0, 1 - min(1, worst) ** 0.4) if fr["inside"] else 0.0
        bx, by, bw, bh = 190, 1650, 700, 34
        d.rounded_rectangle([bx, by, bx + bw, by + bh], 17, outline=(255, 255, 255), width=4)
        if sol > 0:
            d.rounded_rectangle([bx + 6, by + 6, bx + 6 + (bw - 12) * sol, by + bh - 6], 11, fill=col(0.33 * sol, 0.85, 1))
        text_c(d, 1725, f"Solidité de l'anneau : {int(math.ceil(sol * 100))} %", 44, fill=col(0.33 * sol, 0.85, 1))
        if res["broke"] is not None and t > res["broke"] + 0.4:
            text_c(d, 470, "L'ANNEAU A EXPLOSÉ !", 86, fill=(255, 235, 90))
            text_c(d, 575, f"{fmt(res['n_final'])} balles · {fmt(res['hits'])} chocs", 54)
        proc.stdin.write(img.tobytes())
    proc.stdin.close(); proc.wait()
    return total


def text_c_at(d, x, y, s, size, fill):
    from engine import font
    f = font(size)
    w = d.textlength(s, font=f)
    d.text((x - w / 2, y - size * 0.6), s, font=f, fill=fill, stroke_width=4, stroke_fill=(0, 0, 0))


if __name__ == "__main__":
    OUT = "/home/user/freellmapi/videos-balles/tests-asmr"
    t0 = time.time()
    res = pick(CFG, *CFG["target"])
    print("seed", res["seed"], "casse", round(res["broke"], 1), "balles", res["n_final"], "chocs", res["hits"], flush=True)
    if "--sim" not in sys.argv:
        tot = render(CFG, res, f"{OUT}/{CFG['slug']}.mp4", f"/tmp/claude-0/s/359537608595/scratchpad/balles/{CFG['slug']}.wav")
        print(f"durée {tot:.1f}s rendu {time.time() - t0:.0f}s")
