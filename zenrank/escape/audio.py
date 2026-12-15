"""Synthesised ASMR sound for ZenRank Shorts: marimba / wood notes, cracks,
soft air, bells, booms, stereo reverb, -16 LUFS mastering with a limiter."""
import math
import subprocess
import wave

import numpy as np
from scipy.ndimage import minimum_filter1d, uniform_filter1d
from scipy.signal import butter, fftconvolve, sosfilt

SR = 48000
PENTA = [0, 2, 4, 7, 9]


def penta_notes(lo=130.0, hi=660.0, root=48):
    """Major-pentatonic frequencies between lo and hi (root C3 = midi 48)."""
    out = []
    for octv in range(-1, 4):
        for s in PENTA:
            m = root + 12 * octv + s
            f = 440 * 2 ** ((m - 69) / 12)
            if lo <= f <= hi:
                out.append(f)
    return sorted(out)


def _fade(x, ms=5):
    n = min(len(x) // 2, int(SR * ms / 1000))
    if n > 0:
        x[:n] *= np.linspace(0, 1, n)
        x[-n:] *= np.linspace(1, 0, n)
    return x


def _t(d):
    return np.arange(int(d * SR)) / SR


def marimba(f, vel=1.0, dur=None, bright=1.0):
    """Soft wooden bar: fundamental + tuned 4th/10th partials + mallet thump."""
    dur = dur or min(1.6, 0.5 + 120 / f)
    t = _t(dur)
    dec = 2.2 + f / 160
    x = np.sin(2 * np.pi * f * t) * np.exp(-t * dec)
    x += 0.30 * bright * np.sin(2 * np.pi * f * 3.93 * t) * np.exp(-t * dec * 4.5)
    x += 0.07 * bright * np.sin(2 * np.pi * f * 9.6 * t) * np.exp(-t * dec * 11)
    x += 0.12 * np.sin(2 * np.pi * f * 0.5 * t) * np.exp(-t * dec * 1.5)
    n = np.random.default_rng(int(f * 10)).normal(0, 1, len(t))
    thump = sosfilt(butter(2, 900, "low", fs=SR, output="sos"), n) * np.exp(-t * 180) * 0.5
    x = (x + thump) * vel
    return _fade(x, 5)


def kalimba(f, vel=1.0):
    t = _t(1.4)
    x = np.sin(2 * np.pi * f * t) * np.exp(-t * 3.2)
    x += 0.18 * np.sin(2 * np.pi * f * 5.4 * t) * np.exp(-t * 18)
    x += 0.10 * np.sin(2 * np.pi * f * 2.0 * t) * np.exp(-t * 6)
    return _fade(x * vel, 5)


def glass(f, vel=1.0):
    t = _t(1.8)
    x = np.sin(2 * np.pi * f * t) * np.exp(-t * 2.0)
    x += 0.35 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t * 4.5)
    x += 0.15 * np.sin(2 * np.pi * f * 5.4 * t) * np.exp(-t * 9)
    return _fade(x * vel * 0.8, 5)


def woodblock(f, vel=1.0):
    t = _t(0.35)
    x = np.sin(2 * np.pi * f * 1.0 * t) * np.exp(-t * 22)
    x += 0.5 * np.sin(2 * np.pi * f * 2.3 * t) * np.exp(-t * 35)
    return _fade(x * vel, 5)


def pluck(f, vel=1.0):
    """Karplus-Strong soft string."""
    n = int(1.3 * SR)
    p = max(2, int(SR / f))
    rng = np.random.default_rng(int(f))
    buf = sosfilt(butter(1, 2500, "low", fs=SR, output="sos"), rng.uniform(-1, 1, p))
    out = np.zeros(n)
    out[:p] = buf
    for i in range(p, n):
        out[i] = 0.497 * (out[i - p] + out[i - p + 1]) if i - p + 1 < n else 0
    return _fade(out * vel * 0.9, 5)


def crack(vel=1.0, tone=1.0, seed=0):
    """Small 'crac' of a ring breaking + a soft breath."""
    rng = np.random.default_rng(seed)
    t = _t(0.06)
    n = rng.normal(0, 1, len(t))
    lo = 1800 * tone
    x = sosfilt(butter(2, [lo, min(lo * 2.6, 15000)], "band", fs=SR, output="sos"), n) * np.exp(-t * 90)
    x += 0.35 * np.sin(2 * np.pi * (1400 * tone) * t) * np.exp(-t * 140)
    t2 = _t(0.22)
    b = sosfilt(butter(2, [400, 2400], "band", fs=SR, output="sos"), rng.normal(0, 1, len(t2)))
    b *= np.sin(np.pi * np.minimum(1, t2 / 0.22)) ** 2 * 0.25
    out = np.zeros(len(t2))
    out[:len(x)] += x
    out += b
    return _fade(out * vel, 5)


def air(length, env, seed=7, lo=300, hi=3000):
    """Continuous soft 'souffle' following an envelope array (len == samples)."""
    n = np.random.default_rng(seed).normal(0, 1, length)
    x = sosfilt(butter(2, [lo, hi], "band", fs=SR, output="sos"), n)
    return x * env


def boom(vel=1.0, f0=48):
    t = _t(2.2)
    f = f0 + 40 * np.exp(-t * 9)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 2.2)
    n = np.random.default_rng(3).normal(0, 1, len(t))
    x += sosfilt(butter(2, 250, "low", fs=SR, output="sos"), n) * np.exp(-t * 6) * 0.6
    return _fade(x * vel, 5)


def heartbeat(vel=1.0):
    t = _t(0.5)
    one = np.sin(2 * np.pi * (52 + 30 * np.exp(-t * 30)) * t) * np.exp(-t * 16)
    out = one.copy()
    k = int(0.17 * SR)
    out[k:] += 0.7 * one[: len(out) - k]
    return _fade(out * vel, 5)


def riser(d=1.5, vel=1.0):
    t = _t(d)
    n = np.random.default_rng(11).normal(0, 1, len(t))
    x = np.zeros(len(t))
    # band-pass sweep by blocks
    blk = 2048
    for i in range(0, len(t), blk):
        fr = 300 + 3200 * (i / len(t)) ** 2
        seg = n[i:i + blk]
        x[i:i + blk] = sosfilt(butter(2, [fr, fr * 1.8], "band", fs=SR, output="sos"), seg)
    return _fade(x * (t / d) ** 2 * vel, 5)


def chord(freqs, vel=1.0, inst=marimba, roll=0.045):
    n = int(2.5 * SR)
    out = np.zeros(n)
    for i, f in enumerate(freqs):
        s = inst(f, vel)
        place(out, s, i * roll)
    return out


def pad(duration, freqs, vel=0.05, seed=5):
    """Very soft sustained pad (detuned sines), fades in/out."""
    t = _t(duration)
    x = np.zeros(len(t))
    rng = np.random.default_rng(seed)
    for f in freqs:
        for d in (-0.003, 0.003):
            x += np.sin(2 * np.pi * f * (1 + d) * t + rng.uniform(0, 6.28))
    lfo = 0.75 + 0.25 * np.sin(2 * np.pi * 0.13 * t)
    x *= lfo * vel / (2 * len(freqs))
    fi = int(1.0 * SR)
    x[:fi] *= np.linspace(0, 1, fi)
    x[-fi:] *= np.linspace(1, 0, fi)
    return x


def place(track, snd, at, pan=None):
    """Add mono snd into a mono or stereo (n,2) track at time `at` (s)."""
    i = int(round(at * SR))
    if i >= len(track) or i < 0:
        return
    j = min(len(track), i + len(snd))
    if track.ndim == 2:
        p = 0.0 if pan is None else max(-1, min(1, pan))
        gl, gr = math.cos((p + 1) * math.pi / 4), math.sin((p + 1) * math.pi / 4)
        track[i:j, 0] += snd[: j - i] * gl * 1.414
        track[i:j, 1] += snd[: j - i] * gr * 1.414
    else:
        track[i:j] += snd[: j - i]


def reverb(st, wet=0.22, length=1.6, seed=1):
    """Stereo convolution reverb with synthetic decaying-noise IRs."""
    out = st.copy()
    t = _t(length)
    for ch in range(2):
        rng = np.random.default_rng(seed + ch)
        ir = rng.normal(0, 1, len(t)) * np.exp(-t * 4.2)
        ir = sosfilt(butter(1, 5000, "low", fs=SR, output="sos"), ir)
        ir[: int(0.012 * SR)] = 0
        ir /= np.sqrt((ir ** 2).sum())
        out[:, ch] += wet * fftconvolve(st[:, ch], ir)[: len(st)]
    return out


def lufs(x):
    import pyloudnorm as pyln
    return pyln.Meter(SR).integrated_loudness(x)


def limiter(x, ceil_db=-1.5, look_ms=5, rel_ms=90):
    ceil = 10 ** (ceil_db / 20)
    a = np.max(np.abs(x), axis=1)
    g = np.minimum(1.0, ceil / np.maximum(a, 1e-9))
    w = int(SR * look_ms / 1000)
    g = minimum_filter1d(g, size=2 * w + 1)
    # release smoothing (one-pole, only for gain going back up)
    k = math.exp(-1 / (SR * rel_ms / 1000))
    out = np.empty_like(g)
    cur = 1.0
    for i in range(0, len(g), 64):
        blk = g[i:i + 64]
        m = blk.min()
        cur = m if m < cur else cur * k ** 64 + (1 - k ** 64) * min(1.0, m)
        out[i:i + 64] = cur
    out = uniform_filter1d(out, w)
    out = np.minimum(out, g * 1.0 + 0 * out) if False else out
    y = x * out[:, None]
    return np.clip(y, -ceil, ceil)


def master(st, target=-16.0, ceil_db=-1.5):
    """Normalise to target LUFS with a limiter; returns (signal, measured LUFS)."""
    st = st - st.mean(axis=0)
    for _ in range(4):
        L = lufs(st)
        st = st * 10 ** ((target - L) / 20)
        st = limiter(st, ceil_db)
    return st, lufs(st)


def write_wav(path, st):
    st = np.clip(st, -1, 1)
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((st * 32767).astype("<i2").tobytes())


def ebur128(path):
    """Integrated loudness + true peak as measured by ffmpeg."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af", "ebur128=peak=true",
                        "-f", "null", "-"], capture_output=True, text=True)
    txt = r.stderr
    tail = txt[txt.rfind("Summary:"):]
    out = {}
    for line in tail.splitlines():
        line = line.strip()
        if line.startswith("I:"):
            out["I"] = float(line.split()[1])
        if line.startswith("Peak:"):
            out["TP"] = float(line.split()[1])
        if line.startswith("LRA:"):
            out["LRA"] = float(line.split()[1])
    return out


def mux(video, wav, out):
    tmp = out + ".part.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", video, "-i", wav, "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-shortest",
                    "-movflags", "+faststart", tmp], check=True)
    import os
    os.replace(tmp, out)
