"""Interface, sous-titres, effets 2D, puis encodage. usage : montage.py images/ son.wav sortie.mp4 [-w 1080] [--step 1]"""
import sys, os, math, argparse, subprocess; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hud import *; import hud as HU; from PIL import ImageEnhance
import numpy as np
END = 55.6; C = lambda x: min(1, max(0, x))
def back(x): x = C(x); return 1+2.7*(x-1)**3+1.7*(x-1)**2
def eo(x): x = C(x); return 1-(1-x)**3
# début, fin, texte, qui, mots en jaune, taille
SUB = [(6.5, 7.3, 'Je l\'emprunte.', 'DYLAN', ('emprunte',), 92), (7.4, 8.25, 'Trop facile.', 'DYLAN', ('facile',), 92), (8.4, 9.9, 'MON VÉLO, VOYOU !', 'MAMIE, 90 ANS', ('VÉLO',), 92),
 (11.35, 12.65, 'PRENEZ TOUT !', 'LE BOULANGER', ('TOUT',), 104), (12.8, 14.15, 'Non… juste\nune baguette.', 'DYLAN', ('baguette',), 88), (14.35, 16.55, 'Pour acheter du pain,\nil faut un salaire.', 'LE BOULANGER', ('salaire',), 78),
 (16.7, 18.05, 'Vos qualités ?', 'MME RIGIDE', ('qualités',), 96), (18.45, 19.75, 'Je cours vite.', 'DYLAN', ('vite',), 104),
 (21.5, 22.15, 'Un peu de levure…', None, ('levure…',), 80), (22.2, 23.25, 'TOUTE la levure.', 'DYLAN', ('TOUTE',), 92), (26.25, 27.15, 'Il est bien levé.', 'DYLAN', ('levé',), 88),
 (32.25, 33.55, 'Et c\'est moi\nle voleur ?', 'DYLAN', ('voleur',), 96), (34.0, 35.15, '1,20 €, monsieur.', 'LE BOULANGER', ('1,20', '€'), 88), (35.6, 36.95, 'Il manque\n10 centimes.', None, ('10', 'centimes'), 92),
 (37.15, 38.85, '10 centimes,\nmonsieur le pigeon ?', 'DYLAN', ('pigeon',), 80), (39.3, 39.9, 'Je prête.', 'LE PIGEON', ('prête',), 96), (39.95, 40.88, 'À 300 % d\'intérêts.', 'LE PIGEON', ('300', '%'), 86),
 (43.0, 45.5, 'MA BAGUETTE !', 'DYLAN', ('BAGUETTE',), 104), (46.62, 47.5, 'Merci mon petit !', 'MAMIE, 90 ANS', ('Merci',), 88), (48.6, 49.38, '…', 'DYLAN', (), 110)]
DIG = [(0, 1), (2.74, .9), (4.17, .85), (8.4, .75), (10.42, .65), (15.75, .55), (25.2, .45), (30.05, .38), (31.15, .30), (36.0, .22), (40.0, .12), (46.55, 0)]
MON = [(0, 0), (27.35, 1400), (28.95, 650), (30.05, 338), (31.15, 1.10), (41.2, 1.20), (42.45, 0)]
TAX = [(28.95, 'LOYER', '-750 €'), (30.05, 'IMPÔTS', '-312 €'), (31.15, 'ABOS OUBLIÉS', '-336,90 €')]
def track(tab, t, d):
    v = tab[0][1]
    for a, x in tab[1:]:
        if t >= a: v = v+(x-v)*eo((t-a)/d)
    return v
def eur(v): s = f'{v:,.2f}'.replace(',', ' ').replace('.', ','); return s+' €'
def grade(im):
    """étalonnage : retire la dominante orange et calme les teintes trop pures, sans ternir le reste"""
    a = np.asarray(im.convert('RGB')).astype(np.float32)/255*np.array([.97, 1., 1.07], np.float32)
    L = (a@np.array([.30, .59, .11], np.float32))[..., None]; c = a-L; k = np.abs(c).max(2, keepdims=True); a = L+c*.93/(1+.55*k)
    return Image.fromarray((np.clip(a, 0, 1)*255+.5).astype(np.uint8))
def frame(im, t):
    """im : rendu brut ; tout est composé en 1080x1920"""
    im = grade(im).resize((1080, 1920), Image.LANCZOS)
    if 49.4 <= t < 52.3:      # échec : la couleur s'en va
        im = ImageEnhance.Color(im).enhance(1-.88*C((t-49.4)/.5)); im = ImageEnhance.Brightness(im).enhance(.78)
    w = max([1-(t-a)/.13 for a in (2.73, 4.16, 20.18, 25.2, 49.42, 52.3) if 0 <= t-a < .13]+[0])
    if w > 0: im = Image.blend(im, Image.new('RGB', im.size, (255, 250, 235)), .4*w)
    r = max([1-(t-a)/.3 for a in (28.95, 30.05, 31.15) if 0 <= t-a < .3]+[0])
    if r > 0: im = Image.blend(im, Image.new('RGB', im.size, RED), .16*r)
    im = im.convert('RGBA')
    # titre (dès la première image)
    if t < 2.62:
        for i, (s, sz, y, c) in enumerate((('SI UN EX-BANDIT ENTRAIT', 112, 1110, CREAM), ('DANS LA', 84, 1218, CREAM), ('VIE ACTIVE', 176, 1340, YEL))):
            a = 1 if i == 0 and t < .2 else back((t-.13*i+.12)/.28); o = eo((t-2.4)/.2); e = label(s, sz, c, 13, NAVY, 10); put(im, e, 540, y+o*700, a*min(1, 950/e.width)*(1+.03*math.sin(t*5)*(i == 2)), 2.5+1.2*math.sin(t*4+i)*(i == 2))
    # interface
    if t > 4.7 and t < 49.4:
        dv = track(DIG, t, .35); hit = max([math.exp(-(t-a)*6) for a, _ in DIG[1:] if t >= a]+[0]); mh = max([math.exp(-(t-a)*4) for a, *_ in TAX if t >= a]+[0]); HU.hud(im, money=eur(track(MON, t, .75)), dignity=dv, dflash=hit*.7, mflash=mh, shake=int(14*hit*math.sin(t*70)), a=C((t-4.7)/.2))
    def card(a, b, l1, l2, c1=YEL, c2=CREAM, y=880, bg=NAVY, ed=ORANGE, big=112):
        if not a <= t < b: return
        k = back((t-a)/.25)*(1-eo((t-b+.15)/.15)); p = panel(940, 330, bg, ed, 40, 10); put(im, p, 540, y, k, 2); u = back((t-a-.12)/.2)*(1-eo((t-b+.15)/.15)); e = label(l1, 74, c1); put(im, e, 540, y-78, u, 2); n = max(1, int(len(l2)*C((t-a-.25)/.35))); e = label(l2, big, c2); f = min(1, 860/e.width); e = label(l2[:n], big*f, c2); put(im, e, 540, y+48, 1 if t > a+.2 and k > .8 else 0, 2)
    card(4.62, 5.5, 'MISSION 1', 'ACHETER DU PAIN', y=545); card(49.75, 52.28, 'MISSION 1', 'ÉCHOUÉE', CREAM, RED, y=620, ed=RED, big=190); card(52.55, 55.6+.2, 'MISSION 2', 'RETROUVER LA MAMIE', y=1290)
    # tampon embauché
    if 20.18 <= t < 21.4:
        k = 1+1.6*(1-eo((t-20.18)/.12)); L = Image.new('RGBA', (900, 260)); d = ImageDraw.Draw(L); d.rounded_rectangle([10, 10, 889, 249], 34, fill=CREAM+(245,), outline=(30, 150, 80, 255), width=16); e = label('EMBAUCHÉ !', 150, (30, 150, 80)); L.alpha_composite(e, ((900-e.width)//2, (260-e.height)//2)); put(im, L, 540, 1290, k, 9)
    if 27.35 <= t < 28.9: e = label('+1 400 €', 210, GREEN, 15, NAVY, 12); put(im, e, 540, 1290, back((t-27.35)/.25)*(1+.04*math.sin(t*16)), 3)
    for i, (a, n, v) in enumerate(TAX):
        if a <= t < 32.05:
            y = 1010+i*165+(1-eo((t-a)/.1))*-60; k = 1+.7*(1-eo((t-a)/.14)); p = panel(860, 140, CREAM, RED, 26, 9); e = label(n, 58, NAVY); p.alpha_composite(e, (44, 82-e.height//2)); q = label(v, 74, RED); p.alpha_composite(q, (840-q.width, 82-q.height//2)); put(im, p, 520, y, k, (-1.5, 1.2, -1)[i])
    if 41.2 <= t < 42.4: e = label('+0,10 €', 150, GREEN, 13, NAVY, 10); put(im, e, 540, 1330-60*eo((t-41.2)/1.2), back((t-41.2)/.2)); e = label('dette : 0,40 €', 62, RED, 9, CREAM); put(im, e, 540, 1420-40*eo((t-41.2)/1.2), back((t-41.7)/.2), -2)
    for a, b, s, who, hi, sz in SUB:
        if a <= t < b: HU.subtitle(im, s, .55+.45*back((t-a)/.16), who, 1490 if a == 34.0 else 1330, sz, hi=hi)
    return im.convert('RGB')
def voices():
    """dossier voix/ : un fichier par réplique, 01.wav, 02.m4a… dans l'ordre des sous-titres"""
    d = os.path.dirname(os.path.abspath(__file__))+'/voix'
    if not os.path.isdir(d): return None
    o = np.zeros(int(END*44100)); n = 0
    for f in sorted(os.listdir(d)):
        if not f[:2].isdigit() or not 1 <= int(f[:2]) <= len(SUB): continue
        x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f'{d}/{f}', '-ac', '1', '-ar', '44100', '-f', 'f32le', '-'], capture_output=True, check=True).stdout, np.float32); i = int(SUB[int(f[:2])-1][0]*44100); x = x[:len(o)-i]; o[i:i+len(x)] += x/(np.abs(x).max()+1e-6)*.9; n += 1
    return o if n else None
if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('src'); p.add_argument('out'); p.add_argument('-w', type=int, default=1080); p.add_argument('--step', type=int, default=1); p.add_argument('--at', type=float, nargs='*'); p.add_argument('--part'); a = p.parse_args(); W, H = a.w, a.w*16//9
    get = lambda f: Image.open(f'{a.src}/{f:05d}.png')
    if a.at:
        S = Image.new('RGB', (270*len(a.at), 480))
        for i, t in enumerate(a.at): f = int(round(t*30))//a.step*a.step; S.paste(frame(get(f), f/30).resize((270, 480), Image.LANCZOS), (270*i, 0))
        S.save(a.out); sys.exit()
    k, n = map(int, a.part.split('/')); tot = int(round(END*30)); fr = list(range(0, tot, a.step)); fr = fr[len(fr)*k//n:len(fr)*(k+1)//n]
    q = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(30/a.step), '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p', a.out], stdin=subprocess.PIPE)
    for f in fr: q.stdin.write(frame(get(f), f/30).resize((W, H), Image.LANCZOS).tobytes())
    q.stdin.close(); assert q.wait() == 0
