"""Musique et bruitages originaux, 100 % synthétisés (numpy)."""
import numpy as np, wave, math, os
from scipy.signal import butter, sosfilt
SR = 44100; DUR = 55.6; N = int(DUR*SR); rng = np.random.default_rng(3)
T = lambda d: np.arange(int(d*SR))/SR
f0 = lambda n: 440*2**((n-69)/12)
def flt(x, lo=None, hi=None):
    if lo: x = sosfilt(butter(2, lo, 'high', fs=SR, output='sos'), x)
    if hi: x = sosfilt(butter(2, hi, 'low', fs=SR, output='sos'), x)
    return x
nz = lambda d: rng.normal(0, 1, int(d*SR))
def adsr(n, a=.005, r=.05):
    e = np.ones(n); i, j = max(1, int(a*SR)), max(1, int(r*SR)); e[:i] *= np.linspace(0, 1, i)[:n]; e[-j:] *= np.linspace(1, 0, j)[-n:]; return e
def swp(f1, f2, d, k='sine', dec=0):
    t = T(d); f = f1*(f2/f1)**(t/d); p = 2*np.pi*np.cumsum(f)/SR; w = np.sin(p) if k == 'sine' else np.tanh(3*np.sin(p)); return w*np.exp(-dec*t)*adsr(len(t), .004, .03)
def pluck(n, d, br=.5):
    f = f0(n); t = T(d); return sum(np.sin(2*np.pi*f*k*t)*np.exp(-t*(3+k*3.5))*br**(k-1)/k**.3 for k in range(1, 7))*adsr(len(t), .002, .02)
def brass(n, d):
    f = f0(n); t = T(d); v = 1+.004*np.sin(2*np.pi*5.5*t)*(t > .15); s = sum(np.sin(2*np.pi*f*k*np.cumsum(v)/SR)/k for k in range(1, 10)); return flt(s*adsr(len(t), .025, .07), hi=2600)*.6
kick = lambda: np.sin(2*np.pi*np.cumsum(46+120*np.exp(-T(.3)*30))/SR)*np.exp(-T(.3)*10)
snare = lambda: flt(nz(.18), 1200)*np.exp(-T(.18)*24)*.5+np.sin(2*np.pi*195*T(.18))*np.exp(-T(.18)*28)*.5
hat = lambda o=0: flt(nz(.05+.12*o), 7000)*np.exp(-T(.05+.12*o)*(70-50*o))*.35
clap = lambda: sum(np.pad(flt(nz(.12), 900, 6000)*np.exp(-T(.12)*32), (int(k*.011*SR), int((2-k)*.011*SR))) for k in range(3))*.4
def put(b, x, t, g=1.0):
    i = int(t*SR); j = min(len(b), i+len(x))
    if 0 <= i < j: b[i:j] += x[:j-i]*g
# ---------------- musique
def groove(d, bpm=112, root=45, mode='funk', lead=True):
    b = np.zeros(int(d*SR)+SR); bt = 60/bpm; ch = {'funk': [0, 0, 5, 7], 'tense': [0, 1, 0, 1], 'sad': [0, -4, 5, 7]}[mode]; n = int(d/bt)+1
    for q in range(n):
        t = q*bt; r = root+ch[(q//4) % 4]
        if mode != 'sad':
            if q % 2 == 0: put(b, kick(), t, .85)
            put(b, kick(), t+bt*.75, .45) if q % 4 == 1 else None
            if q % 2: put(b, snare(), t, .5); put(b, clap(), t, .35)
            for k in range(4): put(b, hat(k == 2), t+k*bt/4+(bt*.04 if k % 2 else 0), .5 if k % 2 == 0 else .28)
        for off, iv, ln in ((0, 0, .3), (.75, 12, .12), (1.5 if 0 else .5, 7 if q % 2 else 0, .18)):
            x = np.tanh(2.2*np.sin(2*np.pi*f0(r+iv-12)*T(ln*1.2)))*np.exp(-T(ln*1.2)*6); put(b, flt(x*adsr(len(x), .004, .03), hi=700), t+off*bt, .5)
        if mode == 'funk':      # guitare étouffée en contretemps
            for iv in (12, 15 if ch[(q//4) % 4] == 0 else 16, 19, 22): put(b, pluck(r+iv, .11, .6), t+bt*.5, .11)
        if lead and mode == 'funk':
            mel = [24, None, 27, 29, None, 27, 24, 22, 24, None, 19, None, 22, 24, None, None]; m = mel[q % 16]
            if m is not None: put(b, pluck(root+m, .35, .75), t, .22); put(b, pluck(root+m+12, .2, .5), t+bt/2, .07)
        if mode == 'tense': put(b, pluck(root+24+(q % 2), .2), t, .2); put(b, pluck(root+27-(q % 2), .15), t+bt/2, .16)
        if mode == 'sad' and q % 2 == 0:
            for i, iv in enumerate((12, 15, 19, 24)): put(b, pluck(r+iv, 1.6, .4), t+i*bt/2, .22)
    return b[:int(d*SR)]
def fanfare():
    b = np.zeros(int(3.2*SR)); s = .135; mel = [(65, 2), (69, 1), (67, 1), (72, 2), (70, 1), (74, 3), (72, 1), (77, 1), (76, 1), (81, 3), (77, 6)]; q = 0
    for n, l in mel:
        for iv, g in ((0, .34), (-5 if n > 70 else -12, .2), (-12, .2)): put(b, brass(n+iv, l*s*.95), q*s, g)
        q += l
    for k in range(11): put(b, snare(), k*.27, .3); put(b, kick(), k*.27, .5) if k % 2 == 0 else None
    return b
def build():
    m, x = np.zeros(N), np.zeros(N); F = lambda s, t, g=1.0: put(x, s, t, g)
    def mus(a, b, s, g=1.0):
        s = s[:int((b-a)*SR)].copy(); s *= adsr(len(s), .01, .05); put(m, s, a, g)
    whoosh = lambda d=.4: flt(nz(d), 300, 3500)*np.sin(np.pi*T(d)/d)**2*.7
    boom = lambda: (np.pad(kick()*1.1, (0, int(.6*SR)))+flt(nz(.9), hi=260)[:int(.3*SR)+int(.6*SR)]*np.exp(-T(.9)[:int(.3*SR)+int(.6*SR)]*5)*1.8)
    boing = lambda d=.5: np.sin(2*np.pi*np.cumsum(190+140*np.sin(2*np.pi*13*T(d))*np.exp(-T(d)*5)+160*T(d))/SR)*np.exp(-T(d)*5)
    pop = lambda f=500: swp(f, f*2.2, .09, dec=20); ding = lambda n=88, d=.9: (np.sin(2*np.pi*f0(n)*T(d))+.4*np.sin(2*np.pi*f0(n)*2.76*T(d)))*np.exp(-T(d)*5)*.5
    beep = lambda f=1900: np.sign(np.sin(2*np.pi*f*T(.07)))*.22*adsr(int(.07*SR), .002, .01)
    fail = lambda: np.concatenate([brass(n, .26)*(1-.0*i) for i, n in enumerate((58, 57, 56))]+[brass(55, .9)*(1+.5*np.sin(2*np.pi*6*T(.9)))*.7])
    step = lambda: flt(nz(.06), 200, 1500)*np.exp(-T(.06)*60)*.6; bell = lambda: ding(93, .5)+np.pad(ding(93, .38), (int(.12*SR), 0))[:int(.5*SR)]
    def voice(d, base, sp=9, seed=1):      # charabia de jeu : syllabes synthétiques, pas une vraie voix
        r = np.random.default_rng(seed); o = np.zeros(int(d*SR))
        for i in range(int(d*sp)):
            l = .085; t = T(l); f = base*2**(r.uniform(-3, 4)/12); p = 2*np.pi*np.cumsum(f*(1+.12*np.sin(np.pi*t/l)))/SR; s = np.tanh(2*np.sin(p)+.7*np.sin(2*p)); s = flt(s, 250, r.uniform(900, 2300)); put(o, s*np.sin(np.pi*t/l)**.6, i/sp, .33)
        return o
    # 1 porte
    slow = groove(2.7, 78, 45, 'funk', False); mus(0, 2.62, slow, .9); [F(boom(), t, .35) for t in (.02, 1.2)]; F(whoosh(.5), 1.25, .5); F(ding(96), 1.55, .5); [F(pop(330+90*i), .25+.13*i, .5) for i in range(3)]
    F(whoosh(.2), 2.55, .9); F(boom(), 2.72, 1.3); F(flt(nz(.25), 500, 4000)*np.exp(-T(.25)*18), 2.72, .9); cr = T(.75); F(np.sin(2*np.pi*np.cumsum(420+160*np.sin(2*np.pi*3.1*cr)+90*np.sign(np.sin(2*np.pi*31*cr)))/SR)*.16*np.sin(np.pi*cr/.75), 3.4); F(swp(900, 180, .35), 3.82, .35); F(boom(), 4.16, 1.1); [F(ding(98+i % 3*3, .3), 4.45+i*.14, .22) for i in range(6)]; F(ding(76), 4.75, .4); F(ding(83), 4.87, .4)
    # 2 vélo
    mus(5.5, 9.9, groove(4.4, 124, 45, 'funk'), .85); [F(whoosh(.18), t, .4) for t in (5.6, 5.98, 6.4)]; F(voice(.55, 150, seed=2), 6.55, .8); [F(beep(), 6.47+.28*i, .9) for i in range(3)]; F(bell(), 7.35, .5); [F(flt(nz(.02), 2000)*.25, 7.3+i*.075) for i in range(12)]
    F(whoosh(.3), 8.25, .9); F(brass(62, .18), 8.32, .5); F(brass(56, .35), 8.32, .5); F(voice(1.15, 330, 10, 3), 8.5, .85); [F(step(), 8.3+i*.16, .9) for i in range(10)]; F(boing(.6), 9.88, .8); F(swp(300, 1100, .4), 9.92, .3); F(flt(nz(.2), 200, 1800)*np.exp(-T(.2)*16), 10.42, 1.2); F(boom(), 10.42, .8); F(swp(700, 260, .5, 'tri'), 10.5, .18)
    # 3 boulangerie
    F(ding(91, .8), 11.05, .7); F(ding(87, .8), 11.2, .6); F(swp(400, 1300, .25), 11.27, .4); F(brass(66, .25), 11.28, .4); F(voice(.95, 210, 11, 4), 11.4, .75); mus(12.7, 15.7, groove(3.1, 104, 45, 'funk', False), .6); F(voice(1.15, 150, 8, 5), 12.8, .8); F(voice(1.4, 125, 8, 6), 14.4, .8); F(whoosh(.2), 15.65, .8); F(boom(), 15.75, .7); F(brass(51, .7), 15.75, .5)
    # 4 entretien
    mus(16.6, 18.2, groove(1.7, 100, 45, 'tense'), .6); [F(flt(nz(.015), 2500)*.35, 16.65+i*.22) for i in range(5)]; F(voice(.75, 240, 8, 7), 16.75, .75); mus(18.4, 19.1, groove(.8, 112, 45, 'funk'), .7); F(voice(.6, 150, 8, 8), 18.5, .85); F(whoosh(.15), 19.05, .6); F(ding(100, .5), 19.15, .5); F(swp(220, 420, .18), 19.95, .3); F(boom(), 20.18, 1.3); F(clap(), 20.18, .9); [F(brass(n, .5), 20.3, .3) for n in (60, 64, 67, 72)]; mus(20.3, 23.3, groove(3.1, 124, 45, 'funk'), .75)
    # 5 levure
    [F(flt(nz(.05), 3000)*np.exp(-T(.05)*50)*.35, 21.6+i*.11) for i in range(14)]; F(voice(.6, 150, 8, 9), 22.3, .8); mus(23.3, 24.8, groove(1.5, 150, 47, 'tense'), .8); F(swp(60, 320, 1.6, 'tri'), 23.45, .22); [F(swp(120+30*i, 260+50*i, .12), 23.6+.2*i-.01*i*i, .5) for i in range(7)]; F(flt(nz(.45), hi=300)*np.linspace(.3, 1.4, int(.45*SR)), 24.78, .9)
    F(boom(), 25.2, 1.7); F(flt(nz(1.3), 80, 2500)*np.exp(-T(1.3)*3.2), 25.2, 1.0); [F(flt(nz(.07), 300, 2500)*np.exp(-T(.07)*45), 25.9+.13*i+.03*(i % 3), .5) for i in range(8)]; F(whoosh(.2), 26.1, .7); F(ding(95), 26.3, .5); F(boing(.4), 26.3, .4)
    # 6 paie
    mus(27.2, 28.95, groove(1.8, 128, 48, 'funk'), .9); F(ding(96), 27.25, .6); F(ding(100), 27.35, .6); [F(ding(90+i % 5*2, .15), 27.5+i*.06, .22) for i in range(22)]
    for i, t in enumerate((28.95, 30.05, 31.15)):
        F(boom(), t, 1.1); F(brass(56-2*i, .4), t, .5); F(brass(50-2*i, .4), t, .5); [F(beep(1500-22*k-150*i)*.6, t+.08+.03*k) for k in range(20)]; F(clap(), t, .7)
    F(ding(70, 1.2), 32.0, .5); F(voice(1.15, 140, 7, 10), 32.3, .85)
    # 7 baguette
    F(whoosh(.18), 33.72, .7); F(ding(98), 33.88, .8); F(ding(103), 33.96, .6); F(voice(.8, 125, 8, 11), 34.0, .75); [F(ding(104-3*i, .2), 35.4+.14*i, .3) for i in range(3)]; F(fail(), 35.75, .5)
    # 8 pigeon
    mus(37.0, 42.4, groove(5.4, 84, 45, 'sad'), .75); F(voice(.9, 150, 7, 12), 37.2, .7)
    coo = lambda: np.concatenate([np.sin(2*np.pi*np.cumsum((f+25*np.sin(2*np.pi*28*T(d))))/SR)*np.sin(np.pi*T(d)/d)*.6 for f, d in ((330, .16), (420, .28), (350, .2))])
    [F(step()*.5, 37.1+i*.14) for i in range(8)]; F(coo(), 38.2, .8); F(ding(99, .6), 39.2, .8); F(ding(104, .6), 39.28, .7); F(coo(), 39.35, .9); F(coo()*1, 40.1, .9); F(whoosh(.15), 39.9, .5); F(brass(50, .5), 40.0, .5); F(ding(100, .8), 41.2, .7); F(brass(53, .35), 41.85, .35)
    # 9 victoire puis vol
    F(whoosh(.35), 42.65, .7); mus(42.75, 46.0, fanfare(), 1.0); [F(ding(96+i*2 % 9, .25), 43.8+i*.17, .15) for i in range(12)]; mus(45.6, 46.5, groove(1, 124, 48, 'funk'), .7); F(bell(), 45.75, .9); F(bell(), 46.15, .9); F(whoosh(.35), 46.35, 1.2); sc = T(.35); F(np.interp(np.cumsum(2+7*np.exp(-sc*6))/SR*1.0 % 1, [0, 1], [-.5, .5])*0+flt(nz(.35), 400, 3000)*np.sin(2*np.pi*np.cumsum(60*np.exp(-sc*7))/SR), 46.52, .9); F(voice(.5, 340, 11, 13), 46.6, .6)
    wind = T(1.9); F(flt(nz(1.9), 300, 900)*(.5+.5*np.sin(wind*4))*.35, 47.4); [F(flt(nz(.03), 2500)*.4, 48.1+.07*i) for i in range(5)]; F(swp(500, 380, .15), 48.6, .3)
    # 10 échec, mission 2
    F(boom(), 49.42, 1.5); F(fail(), 49.55, .8); mus(50.9, 52.3, groove(1.4, 84, 41, 'sad'), .6); F(swp(80, 700, .5, 'tri'), 51.8, .2); F(boom(), 52.3, 1.5); [F(brass(n, .35), 52.32, .3) for n in (57, 64, 69)]; mus(52.3, 55.6, groove(3.3, 140, 45, 'funk'), 1.0); [F(step(), 52.4+i*.172, .7) for i in range(18)]; F(bell(), 53.3, .7); F(bell(), 54.6, .7); F(boom(), 55.2, 1.2)
    env = np.ones(N); k = np.abs(x); w = int(.05*SR); lv = np.sqrt(np.convolve(k**2, np.ones(w)/w, 'same')); env = 1/(1+2.2*lv); out = np.tanh(1.25*(m*.55*env+x*.62)); out *= .89/np.abs(out).max(); out[-int(.12*SR):] *= np.linspace(1, 0, int(.12*SR)); return out
def write(path, voix=None):
    s = build()
    if voix is not None: s = np.tanh(s*np.where(np.abs(voix) > 0, .45, 1)+voix); s *= .89/np.abs(s).max()
    d = int(.009*SR); st = np.stack([s, .82*s+.18*np.concatenate([np.zeros(d), s[:-d]])], 1)
    with wave.open(path, 'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st*32767).astype('<i2').tobytes())
if __name__ == '__main__': import sys; write(sys.argv[1])
