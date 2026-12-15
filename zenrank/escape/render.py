"""Cairo drawing helpers + ffmpeg pipe for ZenRank Shorts (1080x1920, 30 fps)."""
import colorsys
import math
import os
import subprocess

import cairo
import numpy as np

W, H, FPS = 1080, 1920, 30
FONT = "Poppins"


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def ease_out(t):
    t = clamp(t)
    return 1 - (1 - t) ** 3


def ease_in_out(t):
    t = clamp(t)
    return t * t * (3 - 2 * t)


def ease_back(t, c=1.9):
    t = clamp(t)
    return 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2


def hexrgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def hsv(h, s, v):
    return colorsys.hsv_to_rgb(h % 1.0, s, v)


def mixc(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


class Writer:
    """Streams cairo surfaces to an H.264 mp4 (written to .part then renamed)."""

    def __init__(self, path, w=W, h=H, fps=FPS, crf=17, preset="medium"):
        self.path = path
        self.tmp = path + ".part.mp4"
        self.p = subprocess.Popen(
            ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra",
             "-s", f"{w}x{h}", "-r", str(fps), "-i", "-", "-c:v", "libx264", "-preset", preset,
             "-crf", str(crf), "-pix_fmt", "yuv420p", "-r", str(fps), "-movflags", "+faststart", self.tmp],
            stdin=subprocess.PIPE)

    def write(self, surf):
        surf.flush()
        self.p.stdin.write(bytes(surf.get_data()))

    def close(self):
        self.p.stdin.close()
        if self.p.wait() != 0:
            raise RuntimeError("ffmpeg failed")
        os.replace(self.tmp, self.path)


def new_surface(w=W, h=H):
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    c = cairo.Context(s)
    c.set_antialias(cairo.ANTIALIAS_BEST)
    return s, c


def set_font(c, size, weight=cairo.FONT_WEIGHT_BOLD):
    c.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, weight)
    c.set_font_size(size)


def text_width(c, s):
    return c.text_extents(s).x_advance


def rich_line(c, parts, cx, y, size, stroke=0.0, stroke_rgb=(0, 0, 0), alpha=1.0, shadow=True):
    """parts=[(text, rgb), ...] drawn as one centred line, baseline y."""
    set_font(c, size)
    total = sum(text_width(c, s) for s, _ in parts)
    x = cx - total / 2
    for s, col in parts:
        if shadow:
            c.move_to(x + size * 0.03, y + size * 0.05)
            c.text_path(s)
            c.set_source_rgba(0, 0, 0, 0.45 * alpha)
            c.fill()
        c.move_to(x, y)
        c.text_path(s)
        if stroke > 0:
            c.set_source_rgba(*stroke_rgb, alpha)
            c.set_line_width(stroke)
            c.set_line_join(cairo.LINE_JOIN_ROUND)
            c.stroke_preserve()
        c.set_source_rgba(*col, alpha)
        c.fill()
        x += text_width(c, s)
    return total


def centered(c, s, cx, cy, size, rgb, alpha=1.0, scale=1.0, stroke=0.0, stroke_rgb=(0, 0, 0)):
    """Text centred on (cx, cy) with optional scale (for pops)."""
    if scale <= 0.01 or alpha <= 0.005:
        return
    c.save()
    c.translate(cx, cy)
    c.scale(scale, scale)
    set_font(c, size)
    ext = c.text_extents(s)
    x = -ext.x_advance / 2
    y = -(ext.y_bearing + ext.height / 2)
    c.move_to(x + size * 0.03, y + size * 0.05)
    c.text_path(s)
    c.set_source_rgba(0, 0, 0, 0.45 * alpha)
    c.fill()
    c.move_to(x, y)
    c.text_path(s)
    if stroke:
        c.set_source_rgba(*stroke_rgb, alpha)
        c.set_line_width(stroke)
        c.set_line_join(cairo.LINE_JOIN_ROUND)
        c.stroke_preserve()
    c.set_source_rgba(*rgb, alpha)
    c.fill()
    c.restore()


def rrect(c, x, y, w, h, r):
    c.new_sub_path()
    c.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    c.close_path()


def background(c, top, bottom, glow_rgb=None, glow_xy=(540, 1000), glow_r=900, glow_a=0.25):
    g = cairo.LinearGradient(0, 0, 0, H)
    g.add_color_stop_rgb(0, *top)
    g.add_color_stop_rgb(1, *bottom)
    c.set_source(g)
    c.paint()
    if glow_rgb:
        r = cairo.RadialGradient(*glow_xy, 0, *glow_xy, glow_r)
        r.add_color_stop_rgba(0, *glow_rgb, glow_a)
        r.add_color_stop_rgba(1, *glow_rgb, 0)
        c.set_source(r)
        c.paint()


def vignette(c, strength=0.55):
    r = cairo.RadialGradient(W / 2, H / 2, H * 0.28, W / 2, H / 2, H * 0.75)
    r.add_color_stop_rgba(0, 0, 0, 0, 0)
    r.add_color_stop_rgba(1, 0, 0, 0, strength)
    c.set_source(r)
    c.paint()


def glow_ball(c, x, y, r, rgb, core=(1, 1, 1), glow=2.6, glow_a=0.55):
    g = cairo.RadialGradient(x, y, r * 0.6, x, y, r * glow)
    g.add_color_stop_rgba(0, *rgb, glow_a)
    g.add_color_stop_rgba(1, *rgb, 0)
    c.set_source(g)
    c.arc(x, y, r * glow, 0, 2 * math.pi)
    c.fill()
    g = cairo.RadialGradient(x - r * 0.35, y - r * 0.35, r * 0.1, x, y, r)
    g.add_color_stop_rgb(0, *core)
    g.add_color_stop_rgb(1, *mixc(core, rgb, 0.55))
    c.set_source(g)
    c.arc(x, y, r, 0, 2 * math.pi)
    c.fill()


def top_shade(c, h=560, a=0.85, rgb=(0, 0, 0)):
    g = cairo.LinearGradient(0, 0, 0, h)
    g.add_color_stop_rgba(0, *rgb, a)
    g.add_color_stop_rgba(0.6, *rgb, a * 0.6)
    g.add_color_stop_rgba(1, *rgb, 0)
    c.set_source(g)
    c.rectangle(0, 0, W, h)
    c.fill()


def bottom_shade(c, y0=1380, a=0.8, rgb=(0, 0, 0)):
    g = cairo.LinearGradient(0, y0, 0, H)
    g.add_color_stop_rgba(0, *rgb, 0)
    g.add_color_stop_rgba(0.45, *rgb, a * 0.7)
    g.add_color_stop_rgba(1, *rgb, a)
    c.set_source(g)
    c.rectangle(0, y0, W, H - y0)
    c.fill()


def watermark(c, y=1700, alpha=0.55, x=None):
    set_font(c, 34)
    s = "@zenrank"
    w = text_width(c, s)
    c.move_to((W - w) / 2 if x is None else x, y)
    c.set_source_rgba(1, 1, 1, alpha)
    c.show_text(s)


def to_png(surf, path):
    surf.write_to_png(path)
