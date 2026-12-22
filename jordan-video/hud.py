"""Interface de jeu (originale) et sous-titres, dessinés en 2D par-dessus le rendu. Repère 1080x1920."""
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
import os, math
F = os.path.dirname(os.path.abspath(__file__))+'/fonts/LilitaOne.ttf'; _f = {}
font = lambda s: _f.setdefault(int(s), ImageFont.truetype(F, int(s)))
NAVY, CREAM, ORANGE, YEL, RED, GREEN = (30, 27, 58), (255, 246, 228), (255, 118, 40), (255, 208, 63), (235, 52, 66), (76, 200, 120)

def label(t, size, fill=CREAM, stroke=0, sc=NAVY, sh=0):
    f = font(size); b = f.getbbox(t, stroke_width=stroke); p = 6+sh; im = Image.new('RGBA', (b[2]-b[0]+2*p, b[3]-b[1]+2*p)); d = ImageDraw.Draw(im); xy = (p-b[0], p-b[1])
    if sh: d.text((xy[0], xy[1]+sh), t, font=f, fill=sc+(255,), stroke_width=stroke, stroke_fill=sc+(255,))
    d.text(xy, t, font=f, fill=fill+(255,), stroke_width=stroke, stroke_fill=sc+(255,)); return im

def put(im, el, cx, cy, s=1, rot=0, a=1, anchor='c'):
    if s <= .01 or a <= 0: return
    if s != 1: el = el.resize((max(1, int(el.width*s)), max(1, int(el.height*s))), Image.LANCZOS)
    if rot: el = el.rotate(rot, Image.BICUBIC, expand=True)
    if a < 1: el = el.copy(); el.putalpha(el.getchannel('A').point(lambda v: int(v*a)))
    x = cx-(el.width/2 if anchor == 'c' else 0 if anchor == 'l' else el.width); im.alpha_composite(el, (max(0, int(x)), max(0, int(cy-el.height/2)))) if x > -el.width else None

def panel(w, h, fill, edge=NAVY, r=22, e=6, sk=0, sh=8):
    S = 2; im = Image.new('RGBA', ((w+16)*S, (h+16+sh)*S)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([4*S, (4+sh)*S, (w+4)*S, (h+4+sh)*S], r*S, fill=(20, 16, 40, 150)); d.rounded_rectangle([4*S, 4*S, (w+4)*S, (h+4)*S], r*S, fill=edge+(255,)); d.rounded_rectangle([(4+e)*S, (4+e)*S, (w+4-e)*S, (h+4-e)*S], (r-e)*S, fill=fill+(255,))
    return im.resize((w+16, h+16+sh), Image.LANCZOS)

def hud(im, mission='ACHETER DU PAIN', num=1, money='0,00 €', dignity=1.0, dflash=0, mflash=0, shake=0, a=1):
    """haut d'écran : y 165-345, marges 60 px (hors zones TikTok/Shorts)"""
    L = Image.new('RGBA', im.size); x0 = 60+shake
    p = panel(560, 92, NAVY, ORANGE); put(L, p, x0, 215, anchor='l'); b = panel(74, 74, ORANGE, CREAM, 18, 5, sh=0); put(L, b, x0+12, 212, anchor='l'); put(L, label(str(num), 52), x0+57, 211)
    put(L, label('MISSION', 24, YEL), x0+104, 187, anchor='l'); t = label(mission, 42); put(L, t, x0+104, 224, min(1, 440/t.width), anchor='l')
    p = panel(330, 92, CREAM, NAVY); put(L, p, 1020-shake, 215, anchor='r'); c = Image.new('RGBA', (124, 124)); d = ImageDraw.Draw(c); d.ellipse([2, 2, 122, 122], fill=NAVY+(255,)); d.ellipse([10, 10, 114, 114], fill=YEL+(255,)); d.ellipse([24, 24, 100, 100], outline=(214, 150, 20, 255), width=6); c = c.resize((62, 62), Image.LANCZOS); put(L, c, 730-shake, 211); put(L, label('€', 34, (170, 105, 10)), 730-shake, 210)
    t = label(money, 48, tuple(int(NAVY[i]*(1-mflash)+RED[i]*mflash) for i in range(3))); put(L, t, 986-shake, 211, min(1, 210/t.width), anchor='r')
    # dignité
    y = 312; put(L, panel(960, 58, NAVY, NAVY, 20, 4), x0-0, y, anchor='l'); put(L, label('DIGNITÉ', 32, CREAM), x0+26, y-4, anchor='l'); W = 690; bar = Image.new('RGBA', (W, 34)); d = ImageDraw.Draw(bar); d.rounded_rectangle([0, 0, W-1, 33], 12, fill=(70, 64, 110, 255)); w = int(W*max(0, dignity))
    col = GREEN if dignity > .6 else ORANGE if dignity > .3 else RED
    if dflash: col = tuple(int(c*(1-dflash)+255*dflash) for c in col)
    if w > 12: d.rounded_rectangle([0, 0, w, 33], 12, fill=col+(255,)); d.rounded_rectangle([6, 5, w-6, 12], 4, fill=tuple(int(c*.6+255*.4) for c in col)+(255,)) if w > 30 else None
    for i in range(1, 10): d.rectangle([W*i/10-1, 0, W*i/10+1, 34], fill=NAVY+(255,))
    put(L, bar, x0+164, y-4, anchor='l'); put(L, label(f'{int(round(dignity*100))}%', 32, CREAM), x0+938, y-4, anchor='r')
    if a < 1: L.putalpha(L.getchannel('A').point(lambda v: int(v*a)))
    im.alpha_composite(L)

def subtitle(im, text, s=1, who=None, y=1330, size=78, col=(255, 255, 255), hi=()):
    """gros sous-titre centré, zone sûre x 90-930, bas < 1450 ; hi = mots en jaune"""
    f = font(size); lines = []; cur = ''
    for par in text.split('\n'):
        cur = ''
        for w in par.split():
            t = (cur+' '+w).strip()
            if f.getlength(t) > 840 and cur: lines.append(cur); cur = w
            else: cur = t
        lines.append(cur)
    h = int(size*1.12); L = Image.new('RGBA', (1000, h*len(lines)+80)); d = ImageDraw.Draw(L)
    for pas in (0, 1):
        for i, l in enumerate(lines):
            x = 500-f.getlength(l)/2; yy = 30+i*h
            for w in l.split():
                c = YEL if w.strip('.,!?«»') in hi else col
                if pas == 0: d.text((x, yy+7), w, font=f, fill=NAVY+(255,), stroke_width=11, stroke_fill=NAVY+(255,))
                else: d.text((x, yy), w, font=f, fill=c+(255,))
                x += f.getlength(w+' ')
    put(im, L, 510, y, s)
    if who:
        t = label(who, 36, NAVY); p = panel(t.width+26, 56, YEL, NAVY, 16, 5, sh=4); p.alpha_composite(t, ((p.width-t.width)//2, (p.height-t.height)//2-3)); put(im, p, 510, y-(h*len(lines))/2*s-34, s, 2)

def title(im, s=1, k=0, dy=640):
    """carton titre du début ; tout tient entre x 60 et 1020"""
    for t, sz, y, c, r in (('SI UN EX-BANDIT ENTRAIT', 112, 470, CREAM, 2.5), ('DANS LA', 84, 578, CREAM, 2.5), ('VIE ACTIVE', 176, 700, YEL, 2.5)):
        e = label(t, sz, c, 13, NAVY, 10); put(im, e, 540, y+dy, s*min(1, 950/e.width), r)
