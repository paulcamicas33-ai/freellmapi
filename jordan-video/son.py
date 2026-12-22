"""Bande-son originale : partition écrite par code, jouée par de vrais instruments échantillonnés.
Banque : FluidR3 GM (Frank Wen, licence MIT). Lecteur : FluidSynth.   apt-get install fluidsynth fluid-soundfont-gm ; pip install mido"""
import numpy as np, wave, math, os, subprocess, tempfile, mido
from scipy.signal import butter, sosfilt
from scipy.ndimage import maximum_filter1d, uniform_filter1d
SR = 44100; DUR = 55.6; N = int(DUR*SR); SF = '/usr/share/sounds/sf2/FluidR3_GM.sf2'
class Score:
    """1 tick = 1 ms ; un canal par instrument"""
    def __init__(s, inst):      # nom: (programme GM, volume, panoramique)
        s.ev = []; s.ch = {}; free = [c for c in range(16) if c != 9]
        for n, (p, vol, pan) in inst.items():
            c = 9 if n.startswith('kit') else free.pop(0); s.ch[n] = c; s.ev += [(0, 0, mido.Message('program_change', channel=c, program=p)), (0, 0, mido.Message('control_change', channel=c, control=7, value=vol)), (0, 0, mido.Message('control_change', channel=c, control=10, value=pan)), (0, 0, mido.Message('control_change', channel=c, control=91, value=45))]
            if c != 9: s.ev += [(0, 1, mido.Message('control_change', channel=c, control=k, value=v)) for k, v in ((101, 0), (100, 0), (6, 12), (38, 0))]      # pitch bend +-12
    def n(s, i, t, p, d=.2, v=80):
        c = s.ch[i]; t = max(0, t)
        for q in (p if isinstance(p, (list, tuple)) else (p,)): s.ev += [(t, 3, mido.Message('note_on', channel=c, note=int(q), velocity=int(min(127, max(1, v))))), (t+d, 2, mido.Message('note_off', channel=c, note=int(q)))]
    def bend(s, i, t, d, f):    # f(x) en demi-tons, x de 0 à 1
        for k in range(int(d/.012)+1): s.ev.append((t+k*.012, 2.5, mido.Message('pitchwheel', channel=s.ch[i], pitch=int(max(-8191, min(8191, f(min(1, k*.012/d))*8192/12))))))
        s.ev.append((t+d+.35, 2.6, mido.Message('pitchwheel', channel=s.ch[i], pitch=0)))
    def render(s, gain):
        m = mido.MidiFile(ticks_per_beat=500); tr = mido.MidiTrack(); m.tracks.append(tr); tr.append(mido.MetaMessage('set_tempo', tempo=500000)); last = 0
        for t, _, e in sorted(s.ev, key=lambda q: (int(round(q[0]*1000)), q[1])): k = int(round(t*1000)); tr.append(e.copy(time=k-last)); last = k
        with tempfile.TemporaryDirectory() as d:
            m.save(d+'/a.mid'); subprocess.run(['fluidsynth', '-ni', '-q', '-F', d+'/a.wav', '-O', 's16', '-r', str(SR), '-g', str(gain), '-o', 'synth.reverb.room-size=0.35', '-o', 'synth.reverb.level=0.35', '-o', 'synth.chorus.active=0', SF, d+'/a.mid'], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            with wave.open(d+'/a.wav') as w: a = np.frombuffer(w.readframes(w.getnframes()), '<i2').reshape(-1, 2)/32768
        assert np.abs(a).max() < .99, 'niveau trop fort dans fluidsynth'
        o = np.zeros((N, 2)); k = min(N, len(a)); o[:k] = a[:k]; return o
G6, E7, Am, D7 = (55, 59, 62, 64), (56, 59, 62, 64), (57, 60, 64, 67), (54, 57, 60, 62)
THEME = [[(74, 1), (76, .5), (74, .5), (71, 1), (67, 1)], [(68, .5), (71, .5), (74, 1), (76, 1), (None, 1)], [(72, 1), (76, .5), (74, .5), (72, 1), (69, 1)], [(66, .5), (69, .5), (72, 1), (74, 1), (None, 1)]]
BASS = [(43, 38), (40, 47), (45, 40), (38, 45)]
def swing(m, a, b, bpm, lead='accordeon', bar0=0, vel=1., drums=True, button=True):
    """thème bistrot : contrebasse, pompe de guitare, balais, mélodie ; s'arrête net à b (accord final si button)"""
    bt = 60/bpm; sw = lambda x: int(x)*bt+(.64 if x % 1 else 0)*bt; n = int((b-a)/bt+1e-6)
    for q in range(n):
        t = a+q*bt; br = (q//4+bar0) % 4; k = q % 4
        if button and q >= n-1: break
        m.n('basse', t, BASS[br][0] if k == 0 else BASS[br][1] if k == 2 else 0, bt*.8, 88*vel) if k % 2 == 0 else None
        m.n('guitare', t, (G6, E7, Am, D7)[br], bt*(.22 if k % 2 else .35), (70 if k % 2 else 48)*vel)
        if drums: m.n('kit', t, 42 if k % 2 else 36, .1, (48 if k % 2 else 52)*vel); m.n('kit', t, 38, .1, 46*vel) if k % 2 else None; m.n('kit', t+.64*bt, 42, .1, 26*vel) if k % 2 else None
    if lead:
        x = 0
        while x < n:
            for p, d in THEME[(int(x)//4+bar0) % 4]:
                t = a+sw(x)
                if p and t < b-(bt if button else .05): m.n(lead, t, p, min(d*bt*.86, b-t), (84 if x % 1 == 0 else 74)*vel)
                x += d
    if button: t = a+(n-1)*bt; m.n('basse', t, 43, .25, 95*vel); m.n('guitare', t, G6, .2, 85*vel); m.n(lead or 'pizz', t, (67, 71, 79), .22, 84*vel)
def music():
    m = Score(dict(accordeon=(21, 84, 74), guitare=(25, 74, 40), basse=(32, 100, 64), clarinette=(71, 88, 52), pizz=(45, 104, 56), basson=(70, 92, 72), cordes=(48, 84, 64), cor=(60, 92, 50), trompette=(56, 84, 76), trombone=(57, 90, 48), violon=(40, 88, 60), trem=(44, 80, 64), glock=(9, 62, 84), timbales=(47, 100, 64), tuba=(58, 90, 60), kit=(40, 84, 64)))
    # 1. entrée de héros, coupée net par la porte
    m.n('cordes', 0, (43, 50, 55, 59), 1.28, 78); m.n('cordes', 1.3, (48, 55, 60, 64), 1.32, 90)
    for t, p, d in ((0, 62, .42), (.45, 67, .2), (.66, 67, .62), (1.3, 72, .42), (1.75, 71, .2), (1.96, 74, .68)): m.n('cor', t, p, d, 96)
    for t in (0, .66, 1.3): m.n('timbales', t, 43 if t < 1 else 48, .5, 80)
    [m.n('timbales', 2.05+i*.07, 50, .07, 45+6*i) for i in range(8)]
    for i, p in enumerate((67, 71, 74, 79)): m.n('pizz', 4.66+i*.11, p, .15, 80)
    # 2. vélo puis poursuite
    swing(m, 5.5, 8.3, 128, button=False)
    bt = .1875
    for i in range(8):
        t = 8.3+i*bt; m.n('basse', t, (40, 47)[i % 2], .13, 92); m.n('guitare', t+bt/2, (52, 55, 59, 64), .06, 70); m.n('kit', t, 38 if i % 2 else 36, .1, 62)
    for i, p in enumerate((76, 75, 76, 79, 78, 76, 75, 71, 76, 78, 79, 81, 82, 81, 83)): m.n('clarinette', 8.3+i*bt/2, p, .085, 84)
    # 3. boulangerie : pas de loup
    P = [(55, 62), (54, 62), (52, 59), (50, 57)]
    for i in range(10):
        t = 11.75+i*.38; a, b = P[i//2 % 4]; m.n('pizz', t, a if i % 2 == 0 else (b, b+4), .2, 76)
        if t > 12.6: m.n('basson', t+(0 if i % 2 == 0 else .19), (55, 59, 58, 62, 59, 57, 54, 50, 54, 55)[i], .15, 74)
    # 4. entretien
    for i in range(4): m.n('pizz', 16.7+i*.36, (52, 55, 51, 54)[i], .18, 70)
    for i, p in enumerate((67, 71, 74)): m.n('guitare', 18.45+i*.16, (p-12, p, p+4), .13, 78)
    for i, (p, c) in enumerate((((67, 71, 74), .12), ((67, 71, 74, 79), .75))): m.n('trompette', 20.32+.16*i, p, c, 88); m.n('trombone', 20.32+.16*i, (43, 55, 59), c, 84)
    swing(m, 21.4, 23.3, 128, 'clarinette', vel=.9)
    # 5. la pâte monte
    for i in range(9): m.n('trem', 23.3+i*.205, (55+i, 58+i, 61+i), .22, 50+8*i); m.n('pizz', 23.3+i*.205, 43+i, .12, 70+4*i)
    for i, p in enumerate((62, 59, 55)): m.n('basson', 26.3+.2*i, p, .14, 80)
    # 6. la paie, puis les trois coups
    swing(m, 27.2, 28.9, 140, 'accordeon', button=False); [m.n('glock', 27.25+i*.107, 79+(0, 4, 7, 12)[i % 4], .1, 60) for i in range(14)]
    for i, t in enumerate((28.95, 30.05, 31.15)):
        r = 50-2*i; m.n('trombone', t, (r, r+3, r+6), .45, 104); m.n('tuba', t, r-12, .5, 104); m.n('timbales', t, r-7, .6, 104); m.n('trem', t+.5, (r+12, r+15), .5, 44)
    for t, p, d in ((32.25, 57, .3), (32.6, 60, .15), (32.8, 59, .15), (33.0, 55, .45)): m.n('basson', t, p, d, 78)
    # 7. il manque dix centimes
    for i in range(4): m.n('pizz', 34.0+i*.36, (55, 59, 62, 66)[i], .2, 66)
    for i, (p, d) in enumerate(((58, .27), (57, .27), (56, .27), (55, .85))): m.n('trombone', 35.72+i*.3, p, d, 88); m.n('tuba', 35.72+i*.3, p-12, d, 70)
    m.bend('trombone', 36.65, .8, lambda x: .45*math.sin(x*28)*min(1, x*3)-1.3*x**3)
    # 8. la supplique, violon et guitare
    for i, c in enumerate(((52, 59, 64, 67), (57, 60, 64, 69), (47, 57, 63, 66), (52, 59, 64, 67))):
        for k, p in enumerate(c): m.n('guitare', 37.05+i*.96+k*.21, p, .5, 58)
    for t, p, d in ((37.05, 71, .7), (37.8, 76, .6), (38.45, 74, .2), (38.68, 72, .3)): m.n('violon', t, p, d, 82)
    m.n('trombone', 39.98, (40, 47), .5, 88); m.n('timbales', 39.98, 40, .5, 80); m.n('trem', 40.05, (52, 55, 58), .75, 60)
    for i, p in enumerate((67, 71, 74, 79)): m.n('pizz', 41.15+i*.09, p, .12, 76)
    m.n('basson', 41.95, 55, .12, 84); m.n('basson', 42.12, 49, .22, 84)
    # 9. victoire
    F = [(0, 67, .3), (.32, 71, .14), (.48, 74, .3), (.8, 72, .14), (.96, 76, .3), (1.28, 74, .14), (1.44, 79, .6), (2.08, 78, .14), (2.24, 81, .3), (2.56, 79, .34)]
    for t, p, d in F: m.n('trompette', 42.75+t, (p, p-5 if p != 72 else 67), d, 100); m.n('cor', 42.75+t, p-12, d, 90)
    for i, (c, b) in enumerate((((55, 59, 62), 43), ((57, 60, 64), 45), ((55, 59, 62), 43), ((54, 57, 62), 38), ((55, 59, 62), 43))): m.n('trombone', 42.75+i*.64, c, .5, 74); m.n('tuba', 42.75+i*.64, b, .4, 90); m.n('timbales', 42.75+i*.64, b, .3, 78); m.n('kit', 42.75+i*.64+.32, 38, .1, 70)
    m.n('kit', 42.75, 49, 1, 80); swing(m, 45.62, 46.5, 128, 'accordeon', button=False, drums=False)
    for t, p in ((47.75, 55), (48.35, 54), (48.95, 50)): m.n('basson', t, p, .22, 66)
    # 10. échec, puis mission 2
    m.n('timbales', 49.42, 38, 1, 112); m.n('tuba', 49.42, 38, .9, 100); m.n('trombone', 49.42, (50, 53, 57), .8, 98)
    for i, (p, d) in enumerate(((57, .3), (55, .3), (53, .3), (50, .9))): m.n('basson', 50.45+i*.36, p, d, 82); m.n('pizz', 50.45+i*.36, p-12, .2, 70)
    m.n('kit', 52.3, 49, 1, 84); m.n('trompette', 52.3, (67, 71, 74), .14, 90); swing(m, 52.3, 55.2, 168, 'accordeon', vel=1.05, button=False)
    m.n('trompette', 55.17, (71, 74, 79), .22, 96); m.n('trombone', 55.17, (43, 55, 59), .22, 92); m.n('basse', 55.17, 43, .22, 100); m.n('accordeon', 55.17, (67, 71, 79), .22, 90); m.n('kit', 55.17, 36, .2, 90)
    return m.render(.55)
def effects():
    x = Score(dict(siffle=(78, 70, 64), clochette=(112, 84, 64), glock=(9, 84, 70), xylo=(13, 96, 60), timb=(47, 110, 64), souffle=(119, 74, 64), foudre=(127, 100, 64), mer=(122, 70, 64), oca=(79, 84, 60), bloc=(115, 90, 60), foule=(126, 74, 64), taiko=(116, 104, 64), harpe=(46, 90, 64), pizz=(45, 100, 64), kit=(0, 100, 64)))
    def boum(t, v=100): v *= .74; x.n('taiko', t, 45, .5, v); x.n('kit', t, 36, .2, v); x.n('kit', t, 41, .3, v*.8)
    def ressort(t, d=.45, v=90): x.n('timb', t, 50, d, v); x.bend('timb', t, d, lambda q: 9*q+2.5*math.sin(q*30)*(1-q))
    def glisse(t, d, a, b, v=70): x.n('siffle', t, 76, d, v); x.bend('siffle', t, d, lambda q: a+(b-a)*q)
    def sonnette(t, v=80): [x.n('clochette', t+k*.055, 88, .05, v-(k % 2)*15) for k in range(6)]
    pas = lambda t, v=50, i=0: x.n('kit', t, 76+i % 2, .06, v)
    caisse = lambda t: (x.n('kit', t, 54, .1, 60), x.n('glock', t+.05, 91, .4, 88), x.n('glock', t+.13, 96, .6, 92))
    x.n('glock', 1.55, 96, .5, 60)
    boum(2.72, 118); x.n('kit', 2.72, 37, .1, 110); x.n('kit', 2.73, 39, .1, 60); glisse(3.75, .38, 8, -9, 66); boum(4.16, 100); x.n('kit', 4.16, 58, .4, 70); [x.n('glock', 4.3+i*.09, 88+(i*5) % 9, .1, 48) for i in range(4)]
    [x.n('glock', 6.5+i*.2, 98, .06, 58) for i in range(3)]; sonnette(7.35, 70)
    [pas(8.3+i*.14, 58, i) for i in range(11)]; ressort(9.86, .5); boum(10.42, 108); x.n('kit', 10.42, 55, .5, 80)
    sonnette(11.05, 60); x.n('kit', 11.3, 58, .4, 62); x.n('timb', 15.72, 38, .5, 96)
    [pas(16.66+i*.36, 44, i) for i in range(4)]; x.n('glock', 19.1, 100, .4, 62); boum(20.18, 116); x.n('foule', 20.4, 60, .95, 62)
    [x.n('kit', 21.65+i*.12, 70, .05, 50) for i in range(12)]; [x.n('xylo', 23.35+i*.17, 55+i*2, .08, 60+3*i) for i in range(9)]
    boum(25.2, 124); x.n('foudre', 25.2, 40, 1.0, 104); x.n('kit', 25.2, 57, 1.2, 96); [x.n('kit', 25.85+i*.11, (43, 41, 45, 77)[i % 4], .1, 60-4*i) for i in range(6)]; x.n('glock', 26.25, 91, .3, 56)
    caisse(27.24); [x.n('kit', t, 39, .1, 66) for t in (28.95, 30.05, 31.15)]; [x.n('xylo', t+.12+.05*k, 84-3*k-2*i, .05, 62) for i, t in enumerate((28.95, 30.05, 31.15)) for k in range(7)]
    caisse(33.86); [x.n('glock', 35.35+.11*i, 98-4*i, .1, 60) for i in range(3)]
    [pas(37.15+i*.15, 34, i) for i in range(6)]
    def cou(t): x.n('oca', t, 60, .5, 84); x.bend('oca', t, .5, lambda q: 2.5*math.sin(q*3.14)+.6*math.sin(q*75))
    cou(38.2); x.n('glock', 39.15, 100, .5, 84); cou(39.35); x.n('glock', 41.2, 100, .5, 88); x.n('glock', 41.27, 103, .5, 80)
    for i in range(9): x.n('harpe', 42.45+i*.035, (55, 59, 62, 67, 71, 74, 79, 83, 86)[i], .3, 72)
    sonnette(45.72, 88); sonnette(46.15, 92); glisse(46.5, .35, -6, 9, 76); x.n('kit', 46.55, 39, .1, 70)
    [x.n('kit', 48.1+i*.09, 77, .05, 34) for i in range(3)]; x.n('pizz', 48.7, 43, .2, 70)
    boum(49.42, 118); boum(52.3, 100); [pas(52.45+i*.172, 46, i) for i in range(15)]; sonnette(53.35, 72); sonnette(54.5, 72); boum(55.17, 90)
    return x.render(.55)
def limit(s, ceil=.7, look=.006, rel=.2):
    """baisse le volume autour des pics ; ne déforme jamais l'onde"""
    w = int(look*SR); pk = maximum_filter1d(np.abs(s).max(1), 2*w+1); g = np.minimum(1, ceil/np.maximum(pk, 1e-6)); blk = 64; gb = g[:len(g)//blk*blk].reshape(-1, blk).min(1); k = 1-math.exp(-blk/SR/rel); c = 1.
    for i, v in enumerate(gb): c = v if v < c else c+(v-c)*k; gb[i] = c
    g = np.minimum(np.interp(np.arange(len(s)), np.arange(len(gb))*blk+blk/2, gb), g); return s*uniform_filter1d(g, w)[:, None]
def build(voix=None):
    m, x = music(), effects(); r = lambda a: np.sqrt((a**2).mean()); m *= .085/r(m); x *= .075/r(x)
    lv = np.sqrt(np.maximum(uniform_filter1d((x**2).sum(1), int(.15*SR)), 0)); s = m*uniform_filter1d(1/(1+1.6*lv), int(.1*SR))[:, None]+x
    if voix is not None: s = s*np.where(uniform_filter1d(np.abs(voix), int(.2*SR)) > .01, .4, 1)[:, None]+.6*voix[:, None]
    s = limit(sosfilt(butter(2, 40, 'high', fs=SR, output='sos'), s, axis=0), .7); s[-int(.12*SR):] *= np.linspace(1, 0, int(.12*SR))[:, None]; return s
def write(path, voix=None):
    s = build(voix)
    with wave.open(path, 'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((s*32767).astype('<i2').tobytes())
if __name__ == '__main__': import sys; write(sys.argv[1])
