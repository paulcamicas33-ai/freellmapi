"""Moteur de Shorts « balle qui cherche la sortie » : physique, son, rendu, encodage."""
import math, random, subprocess, wave, colorsys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

W, H, FPS, SR = 1080, 1920, 60, 44100
CX, CY = 540, 1000
SUB = 10                      # sous-pas physiques par image
DT = 1.0 / (FPS * SUB)
FONT = "/usr/share/fonts/opentype/inter/Inter-Black.otf"
FONT_B = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"


def midi_hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def hsv(h, s=0.85, v=1.0):
    r, g, b = colorsys.hsv_to_rgb(h % 1.0, s, v)
    return (int(r * 255), int(g * 255), int(b * 255))


def wrap(a):
    return (a + math.pi) % (2 * math.pi) - math.pi


# ----------------------------------------------------------------- physique
def simulate(cfg, seed, t_max=60.0):
    rng = random.Random(seed)
    n = cfg["rings"]
    r0, r1 = cfg["r_min"], cfg["r_max"]
    rings = []
    for i in range(n):
        r = r0 + (r1 - r0) * (i / max(1, n - 1))
        om = cfg["spin"] * (1 + 0.15 * i) * (1 if (i % 2 == 0 or not cfg.get("alt_spin", True)) else -1)
        rings.append(dict(r=r, g0=rng.uniform(-math.pi, math.pi), om=om,
                          gap=math.radians(cfg["gap_deg"]) / 2, alive=True, hue=(i / max(1, n)) * 0.8))
    th = cfg.get("thick", 10)
    p = np.array([CX + rng.uniform(-40, 40), CY + rng.uniform(-60, 0)], float)
    ang = rng.uniform(0, 2 * math.pi)
    sp = cfg.get("v0", 700)
    v = np.array([math.cos(ang) * sp, math.sin(ang) * sp])
    br = cfg["ball_r"]
    g = cfg.get("gravity", 1400)
    e = cfg.get("rest", 1.0)
    grow = cfg.get("speed_grow", 1.0)
    vmax = cfg.get("vmax", 2600)
    vmin = cfg.get("vmin", 500)
    active, passing = 0, False
    bounces, events, frames = 0, [], []
    spin_ang, spin_vel = 0.0, 2.0
    counter = cfg.get("exp_total", 0)
    level = 0
    escaped_t = None
    t, step = 0.0, 0
    c = np.array([CX, CY], float)
    while t < t_max:
        v[1] += g * DT
        p += v * DT
        spin_ang += spin_vel * DT
        if active < n:
            ring = rings[active]
            R = ring["r"]
            d = p - c
            dist = math.hypot(*d)
            gap = ring["gap"]
            if cfg.get("evolve"):
                gap = 0.0 if level < cfg["evolve_levels"] - 1 else math.radians(cfg["gap_deg"]) / 2
            if cfg.get("exp_total"):
                gap = 0.0
            if dist + br >= R - th / 2:
                a = math.atan2(d[1], d[0])
                gc = ring["g0"] + ring["om"] * t
                allow = gap - math.asin(min(1.0, br / R)) * 0.9
                if passing or (allow > 0 and abs(wrap(a - gc)) < allow):
                    passing = True
                    if dist - br > R + th / 2:
                        ring["alive"] = False
                        events.append(dict(t=t, kind="break", ring=active, pos=p.copy()))
                        active += 1
                        passing = False
                        if active >= n:
                            escaped_t = t
                else:
                    nrm = d / dist
                    vn = v @ nrm
                    if vn > 0:
                        tang = np.array([-nrm[1], nrm[0]])
                        spin_vel = -(v @ tang) / max(br, 1) * 0.6
                        v = v - (1 + e) * vn * nrm
                        v *= grow
                        s = math.hypot(*v)
                        if s > vmax:
                            v *= vmax / s
                        if s < vmin:
                            v *= vmin / max(s, 1e-6)
                        bounces += 1
                        ev = dict(t=t, kind="bounce", ring=active, pos=p.copy(), n=bounces)
                        if cfg.get("exp_total"):
                            take = 2 ** (bounces - 1)
                            counter = max(0, counter - take)
                            ev["counter"] = counter
                            if counter == 0:
                                ring["alive"] = False
                                events.append(ev)
                                events.append(dict(t=t, kind="break", ring=active, pos=p.copy()))
                                active += 1
                                escaped_t = t
                                ev = None
                        if cfg.get("evolve") and ev is not None:
                            lv = min(cfg["evolve_levels"] - 1, bounces // cfg["evolve_every"])
                            if lv != level:
                                level = lv
                                br = cfg["ball_r"] + lv * cfg.get("evolve_grow", 6)
                                ev["level"] = lv
                        if ev is not None:
                            events.append(ev)
                        if cfg.get("break_on_hit"):
                            ring["alive"] = False
                            events.append(dict(t=t, kind="break", ring=active, pos=p.copy()))
                            active += 1
                            if active >= n:
                                escaped_t = t
                    p = c + nrm * (R - th / 2 - br - 0.5)
            elif passing and dist + br < R - th / 2:
                passing = False
        step += 1
        t += DT
        if step % SUB == 0:
            frames.append(dict(p=p.copy(), br=br, spin=spin_ang, active=active, level=level,
                               counter=counter, bounces=bounces))
        if escaped_t is not None and t > escaped_t + cfg.get("tail", 1.2):
            break
    return dict(frames=frames, events=events, rings=rings, escaped=escaped_t, seed=seed)


def _short_gaps(res, thr):
    e = res["escaped"]
    h = np.array([x["t"] for x in res["events"] if x["kind"] == "bounce" and (e is None or x["t"] <= e)])
    return int((np.diff(h) < thr).sum()) if len(h) > 1 else 0


def pick_seed(cfg, lo, hi, tries=400):
    """Graine dont la sortie tombe dans [lo, hi]. Si cfg['min_gap'] est donné,
    préfère celle qui a le moins de rebonds trop rapprochés (0 = idéal)."""
    best, good = None, None
    thr = cfg.get("min_gap")
    for s in range(tries):
        res = simulate(cfg, s, t_max=hi + 2)
        if res["escaped"] is not None and lo <= res["escaped"] <= hi:
            if thr is None:
                return res
            k = _short_gaps(res, thr)
            if good is None or k < good[0]:
                good = (k, res)
            if k == 0:
                break
            continue
        if res["escaped"] is not None and (best is None or abs(res["escaped"] - (lo + hi) / 2) < abs(best["escaped"] - (lo + hi) / 2)):
            best = res
    return good[1] if good else best


# ----------------------------------------------------------------- son
def _env(n, attack=0.004, decay=3.0):
    t = np.arange(n) / SR
    return (1 - np.exp(-t / attack)) * np.exp(-t * decay)


def note(m, dur=1.3, vol=0.5, bright=1.0):
    f = midi_hz(m)
    n = int(dur * SR)
    t = np.arange(n) / SR
    w = np.zeros(n)
    for k, a in ((1, 1.0), (2, 0.45 * bright), (3, 0.22 * bright), (4, 0.1 * bright), (5, 0.05 * bright)):
        if f * k < SR / 2:
            w += a * np.sin(2 * np.pi * f * k * t) * np.exp(-t * (2.5 + 1.6 * k))
    return vol * w * _env(n, decay=1.2)


def tick(vol=0.12):
    n = int(0.04 * SR)
    t = np.arange(n) / SR
    return vol * np.sin(2 * np.pi * 2400 * t) * np.exp(-t * 120)


def shatter(m, vol=0.35, rng=None):
    rng = rng or np.random.default_rng(0)
    n = int(0.9 * SR)
    t = np.arange(n) / SR
    w = np.zeros(n)
    for semi in (12, 16, 19, 24):
        w += np.sin(2 * np.pi * midi_hz(m + semi) * t) * np.exp(-t * 5)
    noise = rng.standard_normal(n) * np.exp(-t * 30)
    noise = np.convolve(noise, np.ones(6) / 6, mode="same") - noise  # passe-haut grossier
    return vol * (0.25 * w + 0.6 * noise)


def fanfare(root=60, vol=0.6):
    n = int(3.2 * SR)
    out = np.zeros(n)
    for i, semi in enumerate((0, 4, 7, 12, 16, 19, 24)):
        s = note(root + semi, dur=2.8, vol=vol * 0.5)
        o = int(i * 0.07 * SR)
        out[o:o + len(s)] += s[:n - o]
    t = np.arange(n) / SR
    out += vol * 0.6 * np.sin(2 * np.pi * 55 * t) * np.exp(-t * 3)
    return out


def bruh(vol=0.9):
    """Son « bruh » original : glissando grave en dents de scie, roulé (brrr)."""
    n = int(1.1 * SR)
    t = np.arange(n) / SR
    f = 170 * np.exp(-t * 1.4) + 55
    ph = 2 * np.pi * np.cumsum(f) / SR
    w = np.zeros(n)
    for k in range(1, 14):
        form = np.exp(-((f * k - 650) / 380) ** 2) + 0.35 * np.exp(-((f * k - 1200) / 300) ** 2) + 0.3 / k
        w += form * np.sin(k * ph) / k ** 0.3
    am = 0.65 + 0.35 * np.sin(2 * np.pi * 26 * t)
    env = (1 - np.exp(-t / 0.02)) * np.clip((1.1 - t) / 0.35, 0, 1)
    return vol * w / np.max(np.abs(w)) * am * env


def pop(vol=0.5):
    n = int(0.09 * SR)
    t = np.arange(n) / SR
    f = 900 * np.exp(-t * 18) + 300
    return vol * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 45)


def whoosh(vol=0.7):
    n = int(1.4 * SR)
    t = np.arange(n) / SR
    noise = np.random.default_rng(7).standard_normal(n)
    noise = np.convolve(noise, np.ones(30) / 30, mode="same")
    boom = np.sin(2 * np.pi * 50 * t) * np.exp(-t * 4)
    return vol * (noise / np.max(np.abs(noise)) * np.sin(np.pi * np.clip(t / 0.9, 0, 1)) * 0.6 + boom)


def load_music(cfg, res, n):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(cfg.get("music_start", 0)), "-i", cfg["music"],
                          "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"], capture_output=True, check=True).stdout
    song = np.frombuffer(raw, np.float32).astype(float)
    song = song / max(1e-6, np.max(np.abs(song))) * cfg.get("music_gain", 0.8)
    song = np.tile(song, 3)
    out = np.zeros(n)
    hits = sorted(e["t"] for e in res["events"] if e["kind"] == "bounce")
    esc = res["escaped"]
    seg_max = cfg.get("seg_max", 0.4)
    fin, fout = int(0.004 * SR), int(0.06 * SR)
    cur = 0
    # chaque rebond relance le morceau là où il s'était arrêté
    for i, t in enumerate(hits):
        if esc is not None and t > esc:
            break
        nxt = hits[i + 1] if i + 1 < len(hits) else (esc if esc is not None else t + seg_max)
        if esc is not None:
            nxt = min(nxt, esc)
        L = int(max(0.06, min(seg_max, 0.7 * (nxt - t))) * SR)
        seg = song[cur:cur + L].copy()
        cur += L
        if len(seg) == 0:
            break
        seg[:fin] *= np.linspace(0, 1, min(fin, len(seg)))
        k = min(fout, len(seg))
        seg[-k:] *= np.linspace(1, 0, k)
        o = int(t * SR)
        out[o:o + len(seg)] += seg[: max(0, n - o)]
    # à la sortie : le morceau joue librement (sauf la vidéo BRUH)
    if esc is not None and not cfg.get("bruh"):
        o = int(esc * SR)
        rest = song[cur:cur + (n - o)].copy()
        fo = min(int(1.8 * SR), len(rest))
        rest[-fo:] *= np.linspace(1, 0, fo)
        out[o:o + len(rest)] += rest
    return out


def build_audio(cfg, res, total):
    n = int(total * SR) + SR
    out = np.zeros(n)
    mel = cfg["melody"]
    rng = np.random.default_rng(1)
    mi = 0

    def put(sig, t):
        o = int(t * SR)
        if o >= n:
            return
        out[o:o + len(sig)] += sig[:n - o]

    note_on = cfg.get("note_on", "bounce")
    if cfg.get("sfx_only"):
        for ev in res["events"]:
            if ev["kind"] == "bounce":
                if not cfg.get("music"):
                    put(pop(), ev["t"])
            else:
                put(shatter(72, vol=0.35, rng=rng), ev["t"])
        if res["escaped"] is not None:
            put(bruh() if cfg.get("bruh") else whoosh(), res["escaped"] + (0.05 if cfg.get("bruh") else 0))
        out = np.tanh(out * 1.1)
        out /= max(1e-6, np.max(np.abs(out))) / cfg.get("sfx_peak", 0.5)
        out = out[: int(total * SR)]
        if cfg.get("music"):
            out = out + load_music(cfg, res, len(out))
            out = np.tanh(out * 1.05)
            out /= max(1e-6, np.max(np.abs(out))) / 0.95
        return out
    for ev in res["events"]:
        if ev["kind"] == "bounce":
            if note_on == "bounce":
                put(note(mel[mi % len(mel)], vol=0.55, bright=cfg.get("bright", 1.0)), ev["t"])
                if cfg.get("bass"):
                    put(note(mel[mi % len(mel)] - 24, vol=0.25, bright=0.3), ev["t"])
                mi += 1
            else:
                put(tick(), ev["t"])
            if ev.get("level") is not None:
                put(fanfare(60 + 2 * ev["level"], vol=0.25)[: int(0.9 * SR)], ev["t"])
        else:
            last = ev["ring"] == len(res["rings"]) - 1
            if note_on == "break":
                put(note(mel[mi % len(mel)], dur=1.6, vol=0.6), ev["t"])
                mi += 1
            if not last:
                put(shatter(mel[(mi - 1) % len(mel)] if mi else 60, vol=0.22, rng=rng), ev["t"])
    if res["escaped"] is not None:
        if cfg.get("bruh"):
            put(bruh(), res["escaped"] + 0.05)
        else:
            put(fanfare(cfg.get("root", 60)), res["escaped"])
    out = np.tanh(out * 1.1)
    out /= max(1e-6, np.max(np.abs(out))) / 0.92
    return out[: int(total * SR)]


def write_wav(path, sig):
    data = (sig * 32767).astype(np.int16)
    st = np.stack([data, data], axis=1)
    with wave.open(path, "wb") as f:
        f.setnchannels(2)
        f.setsampwidth(2)
        f.setframerate(SR)
        f.writeframes(st.tobytes())


# ----------------------------------------------------------------- rendu
_fonts = {}


def font(size, path=FONT):
    k = (size, path)
    if k not in _fonts:
        _fonts[k] = ImageFont.truetype(path, size)
    return _fonts[k]


def text_c(d, y, s, size, fill=(255, 255, 255), path=FONT, stroke=8, max_w=980):
    while size > 16 and d.textlength(s, font=font(size, path)) > max_w:
        size -= 4
    f = font(size, path)
    w = d.textlength(s, font=f)
    d.text(((W - w) / 2, y), s, font=f, fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0))
    return size


def background(top, bot):
    g = np.linspace(0, 1, H)[:, None, None]
    a = np.array(top)[None, None, :] * (1 - g) + np.array(bot)[None, None, :] * g
    img = np.repeat(a, W, axis=1).astype(np.uint8)
    return Image.fromarray(img, "RGB")


def poly_pts(cx, cy, r, sides, ang, star=False):
    pts = []
    k = sides * 2 if star else sides
    for i in range(k):
        rr = r if (not star or i % 2 == 0) else r * 0.45
        a = ang + 2 * math.pi * i / k - math.pi / 2
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    return pts


def render(cfg, res, out_mp4, wav_path):
    frames = res["frames"]
    tail_card = cfg.get("card", 2.6)
    n_sim = len(frames)
    total_frames = n_sim + int(tail_card * FPS)
    total = total_frames / FPS
    write_wav(wav_path, build_audio(cfg, res, total))
    bg = background(cfg["bg_top"], cfg["bg_bot"])
    th = cfg.get("thick", 10)
    ev_b = [e for e in res["events"] if e["kind"] == "bounce"]
    ev_k = [e for e in res["events"] if e["kind"] == "break"]
    rings = res["rings"]
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", wav_path,
                           "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
                           "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out_mp4],
                          stdin=subprocess.PIPE)
    trail = []
    # particules précalculées par cassure
    parts = []
    for j, e in enumerate(ev_k):
        rr = random.Random(j)
        ring = rings[e["ring"]]
        col = hsv(ring["hue"] + cfg.get("hue0", 0))
        lst = []
        for _ in range(cfg.get("n_parts", 46)):
            a = rr.uniform(0, 2 * math.pi)
            sp = rr.uniform(150, 650)
            lst.append((CX + ring["r"] * math.cos(a), CY + ring["r"] * math.sin(a),
                        math.cos(a) * sp, math.sin(a) * sp - 200, rr.uniform(4, 10)))
        parts.append((e["t"], col, lst))
    bi = 0
    hue = cfg.get("hue0", 0)
    flash = 0.0
    for fi in range(total_frames):
        t = fi / FPS
        st = frames[min(fi, n_sim - 1)]
        while bi < len(ev_b) and ev_b[bi]["t"] <= t:
            hue += 0.07
            flash = 1.0
            bi += 1
        flash *= 0.85
        img = bg.copy()
        d = ImageDraw.Draw(img)
        # anneaux
        if cfg.get("exp_total"):
            ring = rings[0]
            if ring["alive"] or t < (res["escaped"] or 1e9):
                frac = st["counter"] / cfg["exp_total"]
                band = int(round(cfg.get("exp_band", 34) * frac))
                for k in range(band):
                    r = ring["r"] + k * 6
                    col = hsv(cfg.get("hue0", 0) + k * 0.025, 0.8, 0.95)
                    d.ellipse([CX - r, CY - r, CX + r, CY + r], outline=col, width=3)
        else:
            for i, ring in enumerate(rings):
                if i < st["active"]:
                    continue
                gc = ring["g0"] + ring["om"] * t
                gap = ring["gap"]
                if cfg.get("evolve"):
                    gap = 0.0 if st["level"] < cfg["evolve_levels"] - 1 else math.radians(cfg["gap_deg"]) / 2
                col = hsv(ring["hue"] + cfg.get("hue0", 0), 0.75, 1.0)
                r = ring["r"]
                box = [CX - r, CY - r, CX + r, CY + r]
                if gap <= 0:
                    d.ellipse(box, outline=col, width=th)
                else:
                    a0 = math.degrees(gc + gap)
                    a1 = math.degrees(gc - gap) + 360
                    d.arc(box, a0, a1, fill=col, width=th)
        # particules
        for (t0, col, lst) in parts:
            age = t - t0
            if 0 <= age < 1.4:
                fade = 1 - age / 1.4
                c2 = tuple(int(cc * fade + 10 * (1 - fade)) for cc in col)
                for (x, y, vx, vy, s) in lst:
                    px = x + vx * age
                    py = y + vy * age + 700 * age * age
                    ss = s * fade
                    d.ellipse([px - ss, py - ss, px + ss, py + ss], fill=c2)
        # traînée + balle
        bx, by = st["p"]
        br = st["br"]
        trail.append((bx, by, br))
        trail = trail[-cfg.get("trail", 14):]
        bcol = hsv(hue)
        for k, (tx, ty, tr) in enumerate(trail[:-1]):
            f = (k + 1) / len(trail)
            c2 = tuple(int(cc * f * 0.6) for cc in bcol)
            rr = tr * (0.4 + 0.6 * f)
            d.ellipse([tx - rr, ty - rr, tx + rr, ty + rr], fill=c2)
        shape = cfg.get("shape")
        if cfg.get("evolve"):
            shape = cfg["evolve_shapes"][st["level"]]
        if shape in (None, 0, "circle"):
            d.ellipse([bx - br, by - br, bx + br, by + br], fill=bcol, outline=(255, 255, 255), width=3)
        else:
            star = shape == "star"
            sides = 5 if star else int(shape)
            d.polygon(poly_pts(bx, by, br * 1.15, sides, st["spin"], star), fill=bcol, outline=(255, 255, 255), width=3)
        # glow
        small = img.resize((W // 4, H // 4), Image.BILINEAR).filter(ImageFilter.GaussianBlur(5))
        img = ImageChops.add(img, small.resize((W, H), Image.BILINEAR), scale=1.6)
        d = ImageDraw.Draw(img)
        # textes
        y = 150
        for line in cfg["title"]:
            text_c(d, y, line, cfg.get("title_size", 74))
            y += cfg.get("title_size", 74) + 18
        hud = cfg.get("hud")
        escaped = res["escaped"] is not None and t >= res["escaped"]
        if hud == "rings":
            left = len(rings) - st["active"]
            text_c(d, 1560, f"Anneaux restants : {left}", 58, fill=(255, 235, 120), path=FONT_B, stroke=6)
        elif hud == "bounces":
            text_c(d, 1560, f"Rebonds : {st['bounces']}", 58, fill=(255, 235, 120), path=FONT_B, stroke=6)
        elif hud == "exp":
            text_c(d, 1540, f"{st['counter']:,}".replace(",", " ") + " anneaux", 72, fill=(255, 235, 120), stroke=7)
            if st["bounces"]:
                text_c(d, 1640, f"Ce rebond en casse x{2 ** (st['bounces'] - 1):,}".replace(",", " "), 46, path=FONT_B, stroke=5)
        elif hud == "level":
            names = cfg["evolve_names"]
            text_c(d, 1540, f"Forme {st['level'] + 1}/{cfg['evolve_levels']} : {names[st['level']]}", 60,
                   fill=(255, 235, 120), path=FONT_B, stroke=6)
            text_c(d, 1630, f"Rebonds : {st['bounces']}", 46, path=FONT_B, stroke=5)
        elif hud == "notes":
            text_c(d, 1560, f"Notes jouées : {st['active']}/{len(rings)}", 58, fill=(255, 235, 120), path=FONT_B, stroke=6)
        if cfg.get("timer") and not escaped:
            left = max(0.0, (res["escaped"] if cfg["timer"] == "auto" else cfg["timer"]) - t)
            text_c(d, 1650, f"{left:0.1f} s", 84, fill=(255, 120, 120) if left < 5 else (255, 255, 255), stroke=8)
        if escaped:
            age = t - res["escaped"]
            if cfg.get("bruh"):
                if age < 2.4:
                    sz = int(240 + 40 * math.sin(age * 30) * max(0, 1 - age))
                    text_c(d, 820, "BRUH", sz, fill=(255, 255, 255), stroke=14)
                else:
                    text_c(d, 860, cfg["reveal"][0], 80, fill=(255, 235, 120), stroke=8)
            elif age > 0.25:
                yy = 760
                for k, line in enumerate(cfg["reveal"]):
                    text_c(d, yy, line, 96 if k == 0 else 64, fill=(255, 235, 120) if k == 0 else (255, 255, 255),
                           path=FONT if k == 0 else FONT_B, stroke=9)
                    yy += 120 if k == 0 else 84
        if cfg.get("credit"):
            text_c(d, 1840, cfg["credit"], 30, fill=(200, 200, 200), path=FONT_B, stroke=3)
        ff.stdin.write(img.tobytes())
    ff.stdin.close()
    ff.wait()
    return total
