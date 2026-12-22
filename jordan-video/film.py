"""Le film : plans, animation, caméra. Rend les images brutes ; montage.py ajoute interface et son."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from chars import *; import sets
from sets import M, Bike, baguette
FPS = 30
# ---------------------------------------------------------------- outils
E = lambda t: (lambda x: x*x*(3-2*x))(min(1, max(0, t)))
def K(t, *k, e='s'):
    """clés (temps, valeur) ; e: s=doux, l=linéaire, o=sortie, b=rebond"""
    if t <= k[0][0]: return np.array(k[0][1], float)
    for (a, u), (b, v) in zip(k, k[1:]):
        if t < b:
            x = (t-a)/(b-a); x = {'s': x*x*(3-2*x), 'l': x, 'o': 1-(1-x)**3, 'i': x**3, 'b': 1+2.7*(x-1)**3+1.7*(x-1)**2}[e]; return np.array(u, float)*(1-x)+np.array(v, float)*x
    return np.array(k[-1][1], float)
F_ = lambda *a, **k: float(K(*a, **k))
def mixf(a, b, x): return {k: tuple(np.array(a[k])*(1-x)+np.array(b[k])*x) if isinstance(a[k], tuple) else a[k]*(1-x)+b[k]*x for k in a}
def fd(m):
    m = dict(mood=m) if isinstance(m, str) else dict(m); f = dict(FACE); f.update(MOODS[m.pop('mood', 'neutre')]); f.update(m); return f
def faces(ch, t, keys, d=.13, talk=(), blink=(1.1, 2.9, 4.7)):
    cur = fd(keys[0][1])
    for a, m in keys[1:]:
        if t >= a: cur = mixf(cur, fd(m), E((t-a+.03)/(d+.09)))
    cur = dict(cur)
    for a, b in talk:
        if a <= t < b: cur['mo'] = cur['mo']*.35+.055*(.5-.5*math.cos(t*24))+.012; cur['mw'] *= 1-.18*(.5-.5*math.cos(t*15))
    for b in blink:
        x = 1-min(1, abs(t-b)/.12)
        if x > 0: cur['lid'] = tuple(l*(1-x)-.35*x for l in cur['lid'])
    ch.face(None, **cur)
def shake(t, t0, amp, dur=.5, f=15):
    if t < t0 or t > t0+dur: return V(0, 0, 0)
    k = amp*(1-(t-t0)/dur)**2; return k*V(math.sin(t*f*2.1), math.sin(t*f*1.7+1), math.sin(t*f*2.6+2))
def stride(ph, s, lift, run=0):
    """pieds, bassin et mains d'un cycle de marche/course ; ph en cycles"""
    ft, fp, hd = [], [], []
    for i, sg in enumerate((-1, 1)):
        p = (ph+.5*i) % 1
        if p < .5: y = -s+4*s*p; z = 0; a = .35*max(0, (p-.35)/.15)
        else: q = (p-.5)*2; y = s-2*s*E(q); z = lift*math.sin(pi*q); a = (.35+run*.7)*(1-q)-.35*math.sin(pi*q)*q
        ft.append((sg*.1, y, z)); fp.append(a); w = math.cos(2*pi*p)
        hd.append((sg*(.34-.04*run), -.10+w*(.22+.12*run)-.1*run, .66+.30*run-.12*run*w+.03*abs(w)))
    return dict(feet=ft, fpitch=fp, hands=hd, hip=-.02-.025*math.cos(4*pi*ph)*(1+run)+.02*run, twist=.10*math.sin(2*pi*ph+pi/2)*(1+run), curl=(.5+.4*run,)*2)
class Hold:
    """accessoire tenu : suit la main i du personnage"""
    def __init__(s, ch, i, off=(0, 0, -.085)): s.c, s.i, s.o = ch, i, V(*off); s.e = empty(ch.root)
    def up(s, rot=None):
        W, m = s.c.wrist[s.i]; R = Matrix(m) if rot is None else Euler(rot).to_matrix(); s.e.matrix_local = Matrix.Translation(W+m@s.o) @ R.to_4x4()
def show(o, v):
    for c in [o]+list(o.children_recursive): c.hide_render = not v
def cam(l, tg, lens=36, **k):
    """caméra portée : flottement lent, proportionnel à la distance"""
    t = Char.now; l, tg = V(*l), V(*tg); q = .0045*float(np.linalg.norm(tg-l)); w = lambda a, b: math.sin(t*a+b)+.6*math.sin(t*a*1.7+b*2.3)
    k['roll'] = k.get('roll', 0)+.004*w(.8, 3); camera(tuple(l+q*V(w(.9, 0), 0, w(1.1, 1))), tuple(tg+q*V(w(1.0, 2), 0, w(.75, 4))), lens, **k)
def boulanger_dylan():
    d = dylan(); w = M('#fdfbf5', rough=.8, bump=.06); h = d.head
    a = np.linspace(0, 2*pi, 100, endpoint=False); vs = []
    for r, z in [(.2, .0), (.215, .01), (.215, .10), (.225, .12), (.29, .19), (.30, .25), (.26, .32), (.15, .35), (.001, .355)]: vs.append(np.stack([r*(1+.03*np.sin(a*12)*(z > .11))*np.cos(a), r*(1+.03*np.sin(a*12)*(z > .11))*np.sin(a), 0*a+z], 1))
    mesh(np.vstack(vs), gridf(9, 100), w, h, loc=(.02, .03, .33), rot=(-.12, .14, 0))
    u = np.linspace(-1, 1, 24); vs = []
    for z in np.linspace(1.0, .40, 30): wd = .10 if z > .86 else .175; vs.append(np.stack([u*wd, -(.165+.02*(z < .62))*np.sqrt(1-.45*(u*wd/.175)**2)-.004, 0*u+z], 1))
    ob = mesh(np.vstack(vs), gridf(30, 24, False), w, d.chest); q = ob.modifiers.new('s', 'SOLIDIFY'); q.thickness = .008; return d
class Pigeon:
    def __init__(s):
        e = s.root = empty(); g = M('#8b95ad', rough=.7, noise=('#aab4c8', 14, .6)); dk = M('#59627a', rough=.7); ne = M('#3f9f8a', rough=.25, metal=.5, noise=('#8a4fc0', 9, .9)); r = M('#f2776b', rough=.5)
        s.b = empty(e, (0, 0, .17)); ball((0, .02, 0), (.088, .15, .095), g, s.b, rot=(-.3, 0, 0)); [ball((q*.078, .05, .01), (.024, .13, .065), dk, s.b, rot=(-.32, 0, q*.08)) for q in (-1, 1)]; ball((0, .19, -.05), (.05, .1, .014), dk, s.b, rot=(-.45, 0, 0))
        s.h = empty(s.b, (0, -.09, .07)); tube(spline([(0, .03, -.05), (0, -.005, .03), (0, -.01, .11)], 10), np.linspace(.07, .044, 10), ne, s.h); ball((0, -.018, .135), (.052, .06, .052), g, s.h)
        lathe([.0005, .012, .017], [0, .03, .05], M('#3a3440', rough=.4), s.h, 12, loc=(0, -.12, .122), rot=(-pi/2-.1, 0, 0)); ball((0, -.078, .137), (.018, .013, .011), M('#fff6ee'), s.h)
        s.lid = []
        for q in (-1, 1):
            ball((q*.036, -.047, .15), .021, M('#ff9a2e', rough=.15, coat=1), s.h); ball((q*.043, -.060, .151), .0115, M('#0a0708', rough=.1, coat=1), s.h); s.lid.append(ball((q*.0365, -.0475, .157), .0225, g, s.h, rot=(0, 0, 0)))
            x = q*.035; torus((q*.042, -.071, .15), .024, .0028, M('#ffc23a', metal=1, rough=.2), s.h, (pi/2, 0, q*.5)); rod((x, .02, .09), (x, .0, .008), .008, r, e); [rod((x, .0, .008), (x+math.sin(a)*.04, -.042*math.cos(a), .006), .006, r, e) for a in (-.6, 0, .6)]
        poly([(-.012, .0), (.012, .0), (.02, -.075), (0, -.098), (-.02, -.075)], .008, M('#e4322b', rough=.5), s.b, loc=(0, -.153, .10), rot=(.12, 0, 0)); poly([(-.03, .02), (.03, .02), (0, -.012)], .012, M('#fff'), s.b, loc=(0, -.148, .112))
        m = M('#7a4526', rough=.4, coat=.4); s.bag = empty(e, (.16, -.02, 0)); box((0, 0, .055), (.05, .14, .10), m, s.bag, .008); torus((0, 0, .11), .024, .005, M('#22252e'), s.bag, (0, pi/2, 0)); box((-.026, 0, .075), (.006, .02, .02), M('#ffc23a', metal=1, rough=.2), s.bag, .002)
def coin(p=None, r=.05, txt='10', **k):
    e = empty(p, **k); g = M('#ffc23a', metal=.9, rough=.22); cyl((0, 0, -.006), r, .012, g, e); torus((0, 0, .006), r*.86, r*.06, g, e); text(txt, r*.95, M('#a8690f', rough=.4), e, (0, 0, .007), (0, 0, 0), .002); return e
def star(p, r, m): return poly([((r if i % 2 == 0 else r*.45)*math.sin(i*pi/5), (r if i % 2 == 0 else r*.45)*math.cos(i*pi/5)) for i in range(10)], r*.4, m, p, r*.12)
class Dizzy:
    def __init__(s, ch): s.e = empty(ch.head, (0, 0, .45)); s.s = [star(s.e, .06, M('#ffd23f', emit=.7)) for _ in range(5)]
    def up(s, t, on=True):
        for i, o in enumerate(s.s): a = t*5+i*2*pi/5; o.location = (.3*math.cos(a), .3*math.sin(a), .03*math.sin(a*2)); o.rotation_euler = (0, 0, a+pi/2); o.hide_render = not on
class Parts:
    """particules balistiques déterministes"""
    def __init__(s, n, mk, seed=1): s.r = np.random.default_rng(seed); s.o = [mk(i, s.r) for i in range(n)]; s.u = s.r.uniform(-1, 1, (n, 6))
    def up(s, t, org, vel, spread, g=9.8, floor=None, on=True, grow=None):
        for o, u in zip(s.o, s.u):
            o.hide_render = not on or t < 0
            if t < 0: continue
            v = V(*vel)+V(*spread)*u[:3]; p = V(*org)+v*t+V(0, 0, -.5*g*t*t)
            if floor is not None: p[2] = max(p[2], floor)
            o.location = p; o.rotation_euler = tuple(u[3:]*t*7+u[3:]*3)
            if grow: o.scale = (grow(t)*(1+.4*u[3]),)*3
def puffs(n, col='#f3e6d0', seed=2): return Parts(n, lambda i, r: ball((0, 0, 0), .1, M(col, rough=1), n=10, k=14), seed)
def bill(i, r):
    e = empty(); u = np.linspace(-1, 1, 9); vs = np.vstack([np.stack([u*.11, 0*u+y, .012*np.sin(u*3)], 1) for y in (-.055, .055)]); o = mesh(vs, gridf(2, 9, False), M('#6fc27f', rough=.7), e); q = o.modifiers.new('s', 'SOLIDIFY'); q.thickness = .002; ball((0, 0, .004), (.03, .03, .006), M('#e8f7da'), e, n=8, k=14); return e
class PB(Parts):
    def up(s, *a, **k):
        super().up(*a, **k)
        for o in s.o: [setattr(c, 'hide_render', o.hide_render) for c in o.children]
# ---------------------------------------------------------------- plans : chaque fonction construit puis renvoie up(t)
G = .11       # hauteur du trottoir
def s1():
    sets.street(); door = bpy.data.objects['porte']; fuse([door]); area((-2.6, -4.4, 2.0), (-4.7, -3.05, 1.1), .7, 42, '#ffe6c4'); d = dylan(); dz = Dizzy(d); y0 = -3.05; pf = puffs(14)
    def up(t):
        d.root.rotation_mode = 'XYZ'
        if t < 2.62:      # ralenti de héros
            q = stride(.30+t*.42, .20, .17); q['hands'][0] = (-.40, -.12+.10*math.sin(t*2), .72); q['hands'][1] = tuple(K(t, (.9, q['hands'][1]), (1.5, (.26, -.30, 1.20)))); q['curl'] = (.5, .5+.5*E((t-.9)/.5)); q['point'] = (0, 2 if t > 1.2 else 0)
            q['thumb'] = (None, (0, -.2, 1)) if t > 1.1 else (None, None); x = F_(t, (0, -4.62), (2.62, -4.36), e='l'); d.pose(pos=(x, y0, G), yaw=pi/2, lean=-.08, head=(-.05, .10*math.sin(t*1.3), .22*math.sin(t*1.25+.4)), **q); a = F_(t, (0, 1.75), (1.6, 2.05), (2.45, 1.9))
            faces(d, t, [(0, dict(mood='smug', gaze=(0, .05))), (1.45, dict(mood='smug', mo=.03, teeth=1.2, ms=.05, brow=(.03, .035)))], blink=(.9,))
        else:
            a = F_(t, (2.62, 1.9), (2.74, 0), (2.80, .10), (2.88, 0), (3.45, 0), (4.0, 2.0)); f = E((t-3.75)/.42)**2; pit = 1.52*f+.07*math.sin((t-4.17)*22)*math.exp(-(t-4.17)*7)*(t > 4.17)
            d.pose(pos=(-5.0 if t < 3.4 else -4.62, y0, G+.10*f), yaw=pi/2, pitch=pit, hands=((-.27, .02, .60), (.27, .02, .60)), head=(-1.05*E((t-4.45)/.25), .12*math.sin(t*3)*(t > 4.4), 0)); d.root.scale[1] = .42+.58*E((t-4.35)/.3)
            faces(d, t, [(0, dict(mood='choc', gaze=(.12, 0))), (4.4, dict(mood='triste', gaze=(0, .2), mo=.02))], blink=(4.9,))
        door.rotation_euler = (0, 0, -a); dz.up(t, t > 4.4); pf.up(t-4.15, (-3.7, y0, .2), (0, 0, .5), (2.4, 1.6, .5), g=.6, floor=.15, on=4.15 < t < 4.9, grow=lambda u: .10*math.sin(min(1, u/.7)*pi)+.001)
        sh = shake(t, 2.72, .10)+shake(t, 4.15, .09); z = E((t-1.3)/.25)*(t < 2.62)
        if t < 2.62: cam(V(-2.45-.0*z, y0+.55-.35*t/2.6, .62+.42*z), V(-4.5, y0, 1.12+.22*z), 34+14*z, dof=2.0-.1*z, fstop=2.8, roll=.05-.04*t)
        else: k = E((t-3.7)/.5); cam(K(k, (0, (-1.75, y0+.5, 1.1)), (1, (-1.45, y0+.35, .50)))+sh, K(k, (0, (-4.6, y0, 1.2)), (1, (-3.0, y0, .55)))+sh, 31+7*E((t-4.5)/.8), roll=.04*k)
    return up
def s2a():
    sets.street(); fuse(); d = dylan(); b = Bike(); b.root.location = (-1.55, -2.0, 0); b.root.rotation_euler = (0, .0, .25); b.spin(.2); led = [o for o in d.feet[0].children if o.data and o.data.materials[0].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value > 3][0]
    tg = empty(b.root, (0, -.80, .86)); box((0, 0, 0), (.30, .012, .13), M('#fff6e4', rough=.7), tg, .004); text('À MAMIE', .068, M('#d9213c'), tg, (0, -.01, 0), ext=.002)
    def up(t):
        lk = F_(t, (0, 0), (.15, .75), (.45, .75), (.6, -.8), (.9, -.8), (1.05, 0)); g = E((t-1.0)/.2); d.pose(pos=(-1.12, -1.72, 0), yaw=-.35, lean=.12+.1*g, hipx=.0, hands=(tuple(K(g, (0, (-.30, -.2, .70)), (1, (-.36, -.42, .97)))), (.30, -.05, .62+.03*math.sin(t*9))), curl=(.3+.6*g, .5), head=(.05, 0, lk+.25*0), hip=-.03+.012*abs(math.sin(t*8)))
        faces(d, t, [(0, dict(mood='doute', gaze=(.3, 0))), (.52, dict(mood='doute', gaze=(-.35, 0))), (1.02, dict(mood='smug', mo=.03, ms=.05))], talk=[(1.05, 1.6)], blink=(.52,)); r = (t > .95) and int(t*7) % 2 == 0; led.data.materials[0] = M('#ff2a2a' if r else '#35ff7a', emit=9 if r else 5); led.scale = (.02,)*3 if r else (.009,)*3
        cam(V(-2.0+.12*t, -5.0+.25*t, 1.02), V(-1.38, -1.8, .98), 40+6*g, dof=3.2, fstop=3)
    return up
def s2b():
    sets.street(); fuse(); b = Bike(); j = dylan(); j.root.parent = b.root; m = mamie(); hc = empty(m.root); w = M('#8a4a24', rough=.3, coat=.5); a = np.linspace(0, pi, 14); tube(np.vstack([[(0, -.52, 0), (0, 0, 0)], np.stack([0*a, .30+.07*np.sin(a), -.07+.07*np.cos(a)], 1)]), .015, w, hc)
    def up(t):
        y = 12.2-5.0*t; z = E((t-1.0)/.18); b.root.location = (-.35+.06*math.sin(t*3), y, 0); b.root.rotation_euler = (0, .05*math.sin(t*6), -.06+.05*math.sin(t*3)); f = b.spin(-5*t)
        j.pose(hipy=.20, hip=.36+.01*math.sin(t*15), lean=.42-.22*(1-z), hands=((-.25, -.085, 1.02), (.25, -.085, 1.02)), thumb=((1, -.3, 0), (-1, -.3, 0)), curl=(.95, .95), elbow=((-1, .3, -.3), (1, .3, -.3)), feet=[(x*.95, yy+.05, zz+.012) for x, yy, zz in f], fyaw=(0, 0), head=(-.05+.05*z, -.05, .55*z*(1 if t < 2.0 else .4)))
        faces(j, t, [(0, dict(mood='smug', mo=.02, mw=.03, ms=0)), (1.0, dict(mood='choc', gaze=(.5, .05), mo=.10, mw=.085, teeth=1)), (2.05, dict(mood='choc', gaze=(0, .05), mo=.13, mw=.09, teeth=1))], blink=(.6,))
        gap = F_(t, (0, 7), (1.0, 2.6), (2.2, 1.15), (2.6, .8)); q = stride(t*3.1, .30, .26, 1); q['hands'][1] = (.44, -.30+.05*math.sin(t*20), 1.24+.05*math.sin(t*17)); q['curl'] = (.9, 1); m.pose(pos=(.66, y+gap, abs(math.sin(t*3.1*2*pi))*.06), yaw=-.1, lean=.40, head=(.05, .05*math.sin(t*19), .1), thumb=((0, 0, 1), (0, 0, 1)), skirt=(0, -.12), knee=((-.1, -1, -.2), (.1, -1, -.2)), **q)
        faces(m, t, [(0, dict(mood='colere', gaze=(-.2, -.05), mo=.04)), (1.1, dict(mood='colere', mo=.095, gaze=(-.25, -.05)))], talk=[(1.2, 2.3)]); W, R = m.wrist[1]; hc.matrix_local = Matrix.Translation(W+R@V(0, 0, -.08)) @ Matrix(R).to_4x4()
        sh = .012*V(math.sin(t*37), 0, math.sin(t*43)); cam(V(-1.0+.2*z, y-3.4-.1*z, .62+.45*z)+sh, V(.0+.12*z, y+.6, 1.12+.06*z)+sh, 33+6*z, dof=3.7, fstop=4, roll=.05-.13*z)
    return up
def s2c():
    sets.street(); fuse(); b = Bike(); d = dylan(); m = mamie(); b.root.location = (0, 1.2, 0)
    def up(t):
        f = b.spin(0); hp = .36; m.pose(pos=(.0, 1.2+.05, .0), k=1, hipy=.20, hip=.33, lean=.25, hands=((-.25, -.12, 1.10), (.36, -.2, 1.45+.06*math.sin(t*22))), thumb=((1, -.3, 0), (0, 0, 1)), curl=(.95, 1), feet=((-.12, -.1, .3), (.12, .1, .3)), skirt=(0, -.08)); faces(m, t, [(0, 'colere'), (.45, 'joie')])
        x = min(t/.52, 1); y = .8-4.45*x; z = .55+.75*math.sin(pi*x)-.93*x; st = E((t-.55)/.5)
        d.pose(pos=(.02, y, z-.45*st), pitch=K(x, (0, .2), (1, .12))+0., lean=.2, hands=((-.46, -.12, 1.32), (.46, -.12, 1.32)), curl=(0, 0), thumb=((1, 0, .2), (-1, 0, .2)), feet=((-.32, .25, .28), (.32, .25, .28)), fpitch=(.6, .6), head=(-.1, .25*math.sin(t*2), 0)); sq = 1-.45*(x >= 1)*math.exp(-(t-.52)*3); d.root.scale[1] = sq
        faces(d, t, [(0, dict(mood='choc', mo=.14, mw=.1, teeth=1)), (.52, dict(mood='choc', mo=.03, mw=.12, lid=(1.1, .3), gaze=(.35, .1)))]); sh = shake(t, .5, .05); cam(V(0, -4.55, 1.15)+sh, V(0, 0, 1.25)+sh, 30, roll=.06*math.sin(t*5))
    return up
def _bak(both=True):
    sets.bakery(); fuse(); bpy.context.scene.view_settings.exposure = .3; return boulanger(), dylan()
def s3a():
    b, d = _bak()
    def up(t):
        q = stride(t*1.5, .17, .1); x = F_(t, (0, -1.5), (.9, -.50), e='o'); g = E((t-.75)/.2)
        if t < .9: q['hands'][1] = (.40, -.25, 1.05)
        else: q = dict(hands=((-.42, -.22, .98), (.42, -.24, 1.0)), curl=(.05, .05), thumb=((-1, 0, .5), (1, 0, .5)))
        d.pose(pos=(x, -.45, 0), yaw=1.35, head=(-.05, 0, -.45*g), **q); faces(d, t, [(0, dict(mood='joie', gaze=(.2, 0))), (1.15, dict(mood='doute', gaze=(.35, .1), mo=0))])
        u = E((t-.28)/.17); w = .02*math.sin(t*38); b.pose(pos=(.42, 1.22, .12+.10*math.sin(pi*min(1, max(0, (t-.25)/.3)))), yaw=-.35, lean=-.08*u, hands=((-.42+w, -.12, .86+.66*u), (.42+w, -.12, .86+.66*u)), curl=(.05, .05), thumb=((1, 0, .2), (-1, 0, .2)), head=(-.05, w, -.05)); faces(b, t, [(0, 'blase'), (.28, dict(mood='choc', mo=.09, gaze=(-.25, -.1)))], talk=[(.4, 1.5)])
        z = E((t-.3)/.14); cam(V(.85-.1*t, -3.75+.9*z, 1.5), V(-.22+.02*z, .55, 1.48), 31+3*z, dof=3.4, fstop=4, roll=.03*z)
    return up
def s3b():
    b, d = _bak(); 
    def up(t):
        d.pose(pos=(-.50, -.45, 0), yaw=1.0, hands=((-.36, -.32, 1.05+.03*math.sin(t*10)), (.36, -.34, 1.06+.03*math.sin(t*10))), curl=(.05, .05), thumb=((-1, 0, .3), (1, 0, .3)), head=(-.02, .06*math.sin(t*4), -.2+.12*math.sin(t*6)*(t < .7))); faces(d, t, [(0, dict(mood='doute', gaze=(.2, .05))), (.75, dict(mood='smug', ms=.05, mo=.02, gaze=(.15, .05)))], talk=[(.1, 1.2)]); b.pose(pos=(.42, 1.22, .12), yaw=-.3, hands=((-.42, -.12, 1.5), (.42, -.12, 1.5)), curl=(.05, .05)); faces(b, t, [(0, 'choc')])
        cam(V(.55, -2.35+.18*t, 1.42), V(-.42, -.35, 1.27), 40, dof=2.1, fstop=2)
    return up
def s3c():
    b, d = _bak()
    def up(t):
        g = E(t/.2); b.pose(pos=(.42, 1.22, .12), yaw=-.25, lean=.10*g, hands=(tuple(K(g, (0, (-.42, -.12, 1.4)), (1, (-.34, -.42, .86)))), tuple(K(g, (0, (.42, -.12, 1.4)), (1, (.26, -.40, 1.16+.04*math.sin(t*9)))))), curl=(.12, .1), thumb=((1, 0, 0), (0, -.2, 1)), elbow=((-1, .3, .2), (1, .3, -.3)), head=(.06, .05*math.sin(t*5), -.18)); faces(b, t, [(0, dict(mood='choc')), (.08, dict(mood='blase', gaze=(-.3, -.1)))], talk=[(.2, 1.7)])
        k = E((t-1.55)/.17); d.pose(pos=(-.47, -.45, 0), yaw=1.25-.55*k, hands=(tuple(K(k, (0, (-.36, -.3, 1.0)), (1, (-.31, 0, .60)))), tuple(K(k, (0, (.36, -.3, 1.0)), (1, (.31, 0, .60))))), curl=(.1, .1), head=(-.02+.05*k, 0, -.35-.1*k)); faces(d, t, [(0, dict(mood='smug', gaze=(.32, .1))), (.9, dict(mood='doute', gaze=(.3, .1))), (1.55, dict(mood='choc', gaze=(.08, 0), mo=.05, mw=.04))], blink=(1.3, 2.1))
        cam(K(k, (0, (.85, -3.7+.2*t, 1.5)), (1, (.18, -2.15+.1*t, 1.35))), K(k, (0, (-.02, .55, 1.48)), (1, (-.46, -.45, 1.28))), 35+8*k, dof=3.5-1.75*k, fstop=4)
    return up
def _off():
    d = sets.office(); bpy.context.scene.view_settings.exposure = .25; sets.chair((-.46, -.78, 0), 1.45, '#ffb02e'); sets.chair((.32, .82, 0), -.1, '#2b3a55', True)
    box((.12, .02, .752), (.30, .22, .012), M('#fff9ee', rough=.6), d, .001, rot=(0, 0, .1)); text('CV', .07, M('#e4572e'), d, (.1, .08, .762), (0, 0, -.06), .001)
    lp = empty(d, (.62, .08, .75), (0, 0, .5)); al = M('#c9d0d6', metal=.7, rough=.3); box((0, 0, .01), (.36, .25, .018), al, lp, .006); box((0, -.13, .13), (.36, .012, .24), al, lp, .006, rot=(.18, 0, 0)); ball((0, -.142, .14), (.025, .004, .025), M('#ff7a1a', emit=.3), lp)
    cyl((-.62, .16, .745), .045, .1, M('#e4572e', rough=.2, coat=1), d); np_ = empty(d, (.18, -.27, .745)); poly([(-.2, 0), (.2, 0), (.18, .085), (-.18, .085)], .05, M('#2b2f3a', rough=.3), np_, .006); text('MME RIGIDE', .055, M('#ffd76a', rough=.4), np_, (0, -.03, .042), ext=.002)
    fuse(); area((-1.8, -3.0, 3.1), (-.1, 0, 1.1), 1.7, 105, '#ffe0b8'); area((2.4, -1.2, 2.6), (0, 0, 1), 1.2, 45, '#d4e4ff'); area((1.35, 2.0, 2.1), (.2, 0, 1), 1.3, 45, '#ffd9a0'); r = recruteuse(); j = dylan()
    st = Hold(r, 1); lathe([.0005, .035, .035, .012, .012, .024, .024, .0005], [-.06, -.06, -.03, -.02, .04, .05, .075, .085], M('#7a4526', rough=.3, coat=.6), st.e, 20); return r, j, st
SR = dict(pos=(.32, .72, 0), hip=-.05, hipy=.02, yaw=-.22, elbow=((-1, .2, -.4), (1, .2, -.4)), feet=((-.12, -.32, 0), (.12, -.32, 0)))
SJ = dict(pos=(-.46, -.78, 0), hip=-.10, hipy=.02, yaw=1.45, feet=((-.17, -.40, 0), (.16, -.42, 0)), elbow=((-1, .2, 0), (1, .1, -.6)))
def s4a():
    r, j, st = _off(); show(st.e, False); show(j.root, False)
    def up(t):
        r.pose(lean=.10, hands=((-.20, -.42, .84), (.22, -.40, .85+.10*abs(math.sin(t*7))*(t < .9))), curl=(.35, .8), thumb=((.6, 0, 1), (-.4, 0, 1)), head=(.05, -.10*E((t-.8)/.3), -.2), **SR); faces(r, t, [(0, dict(mood='doute', gaze=(-.25, -.02))), (.9, dict(mood='doute', gaze=(-.22, .05), brow=(-.03, .055)))], talk=[(.15, .95)]); j.pose(lean=-.12, hands=((-.25, -.36, .62), (.25, -.36, .62)), head=(0, 0, .5), **SJ); j.root.location.z = -5
        cam(V(-.28, -1.55+.10*t, 1.38), V(.24, .5, 1.22), 36+4*t, dof=1.95, fstop=2.5)
    return up
def s4b():
    r, j, st = _off(); show(st.e, False)
    def up(t):
        g = E((t-.35)/.15); r.pose(lean=.06, hands=((-.20, -.42, .84), (.22, -.40, .85)), **SR); faces(r, t, [(0, 'doute')]); j.pose(lean=-.12, hands=((-.25, -.36, .62), tuple(K(g, (0, (.25, -.36, .62)), (1, (.38, -.30, 1.14+.02*math.sin(t*12)))))), curl=(.3, .4+.6*g), point=(0, 2 if g > .5 else 0), thumb=((1, -.2, 0), (0, -.2, 1)), head=(-.06, .08*g, -.75), **SJ); faces(j, t, [(0, dict(mood='doute', gaze=(-.1, .2))), (.35, dict(mood='smug', gaze=(.02, .03), ms=.05))], talk=[(.42, 1.0)], blink=(.28, 1.3))
        k = E((t-1.0)/.17); cam(V(.30-.05*k, -2.45+.35*k, 1.27), V(-.42, -.78, 1.13+.07*k), 36+7*k, dof=1.85, fstop=2.5, roll=-.05*k)
    return up
def s4c():
    r, j, st = _off()
    def up(t):
        z = F_(t, (0, 1.15), (.28, 1.42), (.38, .87), (.6, .9), (.9, 1.0)); r.pose(lean=F_(t, (0, 0), (.28, -.1), (.38, .22), (.8, .1)), hands=((-.20, -.42, .84), (.12, -.42, z)), curl=(.35, .9), thumb=((.6, 0, 1), (-1, 0, .1)), head=(.05, 0, -.2), **SR); st.up((0, 0, 0)); faces(r, t, [(0, 'colere'), (.45, dict(mood='joie', mo=.04))])
        q = dict(SJ); u = E((t-.45)/.14); q['hip'] = -.10+.12*u*abs(math.sin(t*8)); q.pop('elbow'); j.pose(lean=-.1, hands=((-.38, -.12*u-.2, .7+.70*u), (.38, -.12*u-.2, .7+.70*u)), curl=(1, 1), thumb=((1, 0, .2), (-1, 0, .2)), head=(-.12*u, 0, -.45), **q); faces(j, t, [(0, dict(mood='smug', gaze=(.3, 0))), (.45, 'joie')]); sh = shake(t, .37, .06); cam(V(.50-.1*t, -3.75+.3*t, 1.5)+sh, V(-.10, .05, 1.12)+sh, 34+3*E((t-.4)/.17), dof=3.4, fstop=5)
    return up
def _dough():
    n, m = 60, 90; u = spherev(n, m); o = mesh(u, gridf(n, m), M('#f4dcae', rough=.55, sss=.3, noise=('#e6b873', 2.5, .55), bump=.08, bscale=8)); return o, u
def s5a():
    sets.bakery(); fuse(); bpy.context.scene.view_settings.exposure = .3; d = boulanger_dylan(); bw = lathe([.0005, .10, .19, .215, .20, .17, .0005], [0, .0, .13, .17, .165, .12, .04], M('#5b86c9', rough=.25, coat=1), None, 40, loc=(.27, .42, .91)); o, u = _dough(); o.location = (.27, .42, 1.05)
    h = Hold(d, 1, (0, 0, -.04)); sm = M('#d9a55a', rough=.9, bump=.3); ball((0, 0, -.02), (.12, .075, .17), sm, h.e, .7, .8); box((0, -.075, -.02), (.17, .012, .09), M('#fff6e4'), h.e, .004); tx = text('LEVURE', .048, M('#d9213c'), h.e, (0, -.085, -.02), ext=.002); pw = Parts(46, lambda i, r: ball((0, 0, 0), .017, M('#fff1c9', rough=1), n=6, k=8), 5)
    def up(t):
        g = E(t/.25); sh = .05*math.sin(t*26)*(t > .2); d.pose(pos=(-.10, 1.12, .12), yaw=.02, lean=.12, hands=((-.30, -.40, .90), (.44, -.34, 1.26+sh)), thumb=((1, 0, 0), (-1, 0, .2)), curl=(.2, .9), head=(.05, .10*math.sin(t*5), .1)); h.up((pi*.85*g, .35, .0)); h.e.location.z += .09
        faces(d, t, [(0, dict(mood='smug', gaze=(.1, -.15))), (.85, dict(mood='joie', gaze=(0, 0)))], talk=[(.9, 1.5)], blink=(.7,))
        for i, (p, q) in enumerate(zip(pw.o, pw.u)): c = (t*2.3+i/46) % 1; p.hide_render = t < .22; p.location = (.33+q[0]*.05-.05*c, .62+q[1]*.05-.18*c, 1.30-.24*c)
        s = .15+.05*E(t/1.8); o.scale = (s*1.1, s*1.1, s*.8+.012*math.sin(t*20)); cam(V(.45-.1*t, -1.75+.2*t, 1.55), V(.10, .9, 1.38), 36, dof=2.4, fstop=3, roll=.04)
    return up
def s5b():
    sets.bakery(); fuse(); bpy.context.scene.view_settings.exposure = .3; d = boulanger_dylan(); o, u = _dough()
    def up(t):
        s = .22+1.25*(t/1.5)**2.4; w = 1+.07*np.sin(u[:, 0]*3+t*9)*np.cos(u[:, 2]*3)+.05*np.sin(u[:, 2]*4-t*8); setv(o, u*w[:, None]); o.location = (.22+.05*s, .50, .95+.72*s); o.scale = (s, s*.62, s*.95); k = E((t-.3)/.5); p = max(0, t-.55)
        d.pose(pos=(-.12-.55*p, 1.25-.1*p, .12), yaw=-.02, lean=-.12*k, hands=((-.36, -.32, 1.0+.3*k), (.36, -.38, 1.0+.3*k)), curl=(0, 0), thumb=((1, 0, .2), (-1, 0, .2)), hbend=(-.3, -.3), head=(-.1*k, .3*p, -.1)); faces(d, t, [(0, dict(mood='joie', gaze=(.1, -.1))), (.38, dict(mood='doute', gaze=(.2, 0))), (.68, dict(mood='choc', mo=.13, mw=.08, gaze=(.1, .1)))])
        sh = .02*t*V(math.sin(t*51), 0, math.sin(t*43)); cam(V(-.15, -2.1-.6*E(t/1.5), 1.45)+sh, V(-.05, .8, 1.52)+sh, 33, dof=3, fstop=5)
    return up
def s5c():
    sets.street(-.5, False); toit = [x for x in bpy.data.objects if x.name.startswith('toit')][0]; shop = toit.parent; fuse([shop]); H = 6.3; kids = [c for c in shop.children if c.location.z > H-.05]; n, m = 90, 140; v = spherev(n, m); x, y, z = v.T; cut = np.clip(1.4-np.abs(((x*2.2+y*.9) % 1)-.5)*5, 0, 1)*(z > .25)*(np.abs(x) < .85)
    loaf = mesh(v*(1+.05*np.sin(x*9)+.09*cut)[:, None], gridf(n, m), M('#c9752a', rough=.5, noise=('#e8a552', 5, .8), bump=.35, bscale=16, mask={'soft_cut': '#ffe9b8'}), None, attrs={'soft_cut': cut*.9}); c0 = V(5.9, 2.0, 5.6)
    db = Parts(38, lambda i, r: box((0, 0, 0), tuple(r.uniform(.12, .5, 3)), M(['#4e6079', '#b8674a', '#fff3df', '#ffd98f'][i % 4], rough=.8), None, .02), 9); sm = puffs(26, '#fff3e0', 11); d = boulanger_dylan(); mm = None
    def up(t):
        a = .42; q = t-a; b = t >= a; [setattr(c, 'hide_render', b) for c in kids for c in [c]+list(c.children_recursive)]; s = 0 if not b else 1.0-math.exp(-q*4.5)*math.cos(q*10); s = max(.01, s); loaf.scale = (1.9*s, 2.5*s, 1.75*s+.0); loaf.location = c0+V(0, 0, 1.75*min(1, s)); loaf.rotation_euler = (0, -.1, .03*math.sin(t*6))
        pr = .05*math.sin(t*70)*(t < a); shop.scale = (1+pr*.4, 1, 1+pr*.5*(t > .1)); db.up(q, (5.0, 2.0, 6.6), (-1.4, 0, 5.5), (2.8, 3.4, 3.2), floor=.2, on=b); sm.up(q, (4.9, 2, 6.4), (-.4, 0, 1.0), (2.4, 3.6, 1.5), g=-.2, on=b and q < 1.3, grow=lambda u: .42*math.sin(min(1, u/1.3)*pi)+.001)
        g = E((t-1.35)/.17); d.pose(pos=(3.25, 1.5, G+.0), yaw=-pi/2-.1, lean=.05, hands=((-.42, -.1, 1.30), (.42, -.1, 1.30)), curl=(.1, .1), head=(-.45*(1-g), 0, .0), thumb=((1, 0, .2), (-1, 0, .2))); d.root.rotation_euler[2] = -pi/2*(1-0)+.15; faces(d, t, [(0, 'choc'), (1.4, dict(mood='smug', mo=.02, teeth=1.3, ms=.045, gaze=(0, 0)))])
        sh = shake(t, a, .22, .9)+.012*V(0, math.sin(t*60), math.sin(t*47))*(t < a); cam(K(g, (0, (-2.2, .7, .7)), (1, (.95, .9, 1.20)))+sh, K(g, (0, (4.4, 1.9, 4.2)), (1, (3.4, 1.5, 1.6)))+sh, 24+10*g, roll=.05)
    return up
def s6():
    sets.street(); fuse(); d = dylan(); X, Y = -3.05, -1.2; pb = PB(34, bill, 3); h = Hold(d, 0, (0, -.0, -.09)); box((0, 0, .11), (.21, .006, .29), M('#fffaf0', rough=.8), h.e, .001); text('PAIE', .055, M('#2c4a8a'), h.e, (0, -.006, .20), ext=.001); [box((0, -.005, .15-i*.03), (.15, .002, .008), M('#9aa3b8'), h.e, 0) for i in range(6)]
    H_ = [1.75, 2.85, 3.95]      # coups : loyer, impôts, abonnements
    def up(t):
        n = sum(t > a for a in H_); hit = sum(math.exp(-(t-a)*9) for a in H_ if t > a); j = (t < 1.6)*abs(math.sin(t*8)); sad = E((t-4.9)/.3)
        u = 1-min(1, n*.33); d.pose(pos=(X, Y, G+.12*j), yaw=.10, hip=-.03*n-.03*hit, lean=.05*n+.14*hit, hands=((-.37, -.28, 1.02+.24*u), (.38, -.12, .75+.70*u if n < 3 else .62)), curl=(.9, 1 if t < 1.6 else .15), thumb=((1, -.3, .4), (-1, 0, .3)), head=(.04*n-.1*hit+.0*sad, .07*math.sin(t*3)*(n > 0), .1), squash=1-.13*hit); h.up((.1, 0, .12))
        faces(d, t, [(0, dict(mood='joie', mo=.09)), (1.75, dict(mood='doute', gaze=(0, .15))), (2.85, dict(mood='choc', gaze=(0, .15), mo=.06)), (3.95, dict(mood='choc', gaze=(.0, .15), mo=.10, pupil=.4)), (5.0, dict(mood='blase', brow=(-.02, .03)))], talk=[(5.05, 6.2)], blink=(4.95, 6.0)); pb.up(t+.55, (X, Y-.1, .9), (0, 0, 4.4), (1.3, .8, 1.6), g=5, on=t < 1.8, floor=.13)
        k = n*.33+0; z = E((t-4.95)/.24); sh = sum((shake(t, a, .05, .35) for a in H_), V(0, 0, 0)); cam(V(X+.38-.1*n, Y-2.95+.28*n+.42*z, 1.30+.03*n)+sh, V(X+.02, Y, 1.42-.02*n-.03*z)+sh, 36, dof=2.7-.28*n-.4*z, fstop=3.5, roll=(.03 if n % 2 else -.03)*(n > 0))
    return up
def s7a():
    b, d = _bak(); bg = baguette(None, .70, .05, loc=(-.02, .26, .965), rot=(0, 0, .12)); tg = empty(None, (.10, .10, .91), (0, 0, -.05)); box((0, 0, .075), (.27, .012, .15), M('#24332d', rough=.9), tg, .006); text('1,20 €', .092, M('#ffe7b8'), tg, (0, -.01, .075), ext=.002)
    def up(t):
        b.pose(pos=(.10, 1.05, .12), lean=.12, hands=((-.36, -.36, .86), (.36, -.36, .86)), thumb=((1, 0, 0), (-1, 0, 0)), curl=(.1, .1), head=(.12, .05, 0)); faces(b, t, [(0, dict(mood='blase', gaze=(0, -.1)))], talk=[(.35, 1.2)]); d.pose(pos=(-2.6, -.4, 0), yaw=1.4); k = E((t-.12)/.26); cam(V(.10, -1.55+.75*k*(1-E((t-.7)/.25)), 1.18+.07*E((t-.7)/.25)), V(.05, .45, 1.0+.28*E((t-.7)/.25)), 40, dof=1.55, fstop=4)
    return up
def s7b():
    b, d = _bak(); h = Hold(d, 1, (0, 0, -.09)); c1 = coin(h.e, .045, '1', loc=(-.035, 0, .02), rot=(0, 1.3, 0)); 
    def up(t):
        g = E((t-.55)/.35); d.pose(pos=(-.50, -.45, 0), yaw=.75, lean=.06+.08*g, hands=((-.31, 0, .60), (.22, -.40, 1.02-.05*g)), curl=(.2, .12), thumb=((0, -1, .3), (1, 0, 0)), hrot=(0, 0), head=(.12-.2*g, .10*g, -.1), hip=-.04*g); faces(d, t, [(0, dict(mood='doute', gaze=(.15, -.3))), (.55, dict(mood='triste', gaze=(.1, .05), mo=.02, ms=-.05))], blink=(.5, 1.4)); h.e.hide_render = False; W, m = d.wrist[1]; h.e.matrix_local = Matrix.Translation(W+m@V(0, 0, -.09)+V(0, 0, .045)); c1.rotation_euler = (0, 0, .4); c1.location = (0, 0, 0)
        b.pose(pos=(.42, 1.22, .12), yaw=-.3); faces(b, t, [(0, 'blase')]); cam(V(.35-.1*t, -2.25+.25*t, 1.40), V(-.42, -.45, 1.20), 38, dof=1.95, fstop=2.8, roll=.05*g)
    return up
def _pig():
    sets.street(); fuse(); d = dylan(); p = Pigeon(); c = coin(None, .06, '10'); return d, p, c, (-3.35, -2.6)
def s8a():
    d, p, c, (X, Y) = _pig(); show(c, False); cup = lathe([.0005, .05, .065, .06, .045, .0005], [0, 0, .13, .13, .01, .01], M('#fff6e4', rough=.7), None, 24)
    def up(t):
        d.pose(pos=(X, Y, G), yaw=.62, hip=-.27, hipy=.10, lean=.22, hands=((-.26, -.30, .50), (.12, -.52, .55+.03*math.sin(t*9))), curl=(.3, .7), thumb=((0, -1, .3), (-1, 0, .3)), feet=((-.13, .40, .06), (.13, .34, .06)), fpitch=(1.2, 1.2), knee=((-.1, -1, -.6), (.1, -1, -.6)), head=(.12, .08*math.sin(t*4), .05)); faces(d, t, [(0, dict(mood='triste', gaze=(.05, -.25), mo=.02)), (1.25, dict(mood='choc', mo=.03, gaze=(.1, -.3)))], talk=[(.2, 1.1)]); W, m = d.wrist[1]; q = d.root.matrix_basis@Vector(W+m@V(.0, 0, -.09)); cup.location = (q[0], q[1], q[2]-.05)
        x = F_(t, (0, .95), (1.1, .52), e='l'); w = t < 1.1; p.root.location = (X+.18+x*.75, Y-.95-.08*x, G); p.root.rotation_euler = (0, 0, -pi/2-.55+.25*0); p.h.location.y = -.09+(.03*math.sin(t*22) if w else 0); p.b.rotation_euler = (.05*math.sin(t*22)*w, 0, 0); p.h.rotation_euler = (-.25*E((t-1.15)/.15), 0, 0); [setattr(l, 'rotation_euler', (0, 0, 0)) for l in p.lid]; cam(V(X+.75, Y-3.25+.2*t, .62), V(X+.30, Y-.55, .72), 37, dof=2.75, fstop=4, roll=-.02)
    return up
def s8b():
    d, p, c, (X, Y) = _pig()
    def up(t):
        p.root.location = (X, Y-1, G); p.root.rotation_euler = (0, 0, .25); p.h.rotation_euler = (.0, .30*math.sin(t*2.2), -.25+.12*math.sin(t*9)*(t < 1.3)); p.b.rotation_euler = (.02*math.sin(t*16), 0, 0); p.h.location.z = .07+.008*abs(math.sin(t*16)); g = E((t-.25)/.2); c.location = (X-.15, Y-1.20, G+.065+.35*(1-g)); c.rotation_euler = (pi/2, 0, .1+(1-g)*9)
        for l in p.lid: l.location.z = .157+.006*(1-E((t-1.0)/.17)); 
        d.pose(pos=(X-.6, Y+.4, G), yaw=.3); faces(d, t, [(0, 'choc')]); d.root.location.x = X-3; z = E((t-1.0)/.22); cam(V(X-.04, Y-2.05+.28*z, G+.26), V(X-.02, Y-1.05, G+.235+.03*z), 42+4*z, dof=.98-.28*z, fstop=6, roll=.06*z)
    return up
def s8c():
    d, p, c, (X, Y) = _pig()
    def up(t):
        g = E((t-.1)/.2); d.pose(pos=(X, Y, G), yaw=.25, hip=-.27, hipy=.10, lean=.1, hands=((-.28, -.2, .45), (.40, -.32, .72+.42*g)), curl=(.3, .8), point=(0, 0), thumb=((0, -1, .3), (-1, 0, .3)), feet=((-.13, .40, .06), (.13, .34, .06)), fpitch=(1.2, 1.2), knee=((-.1, -1, -.6), (.1, -1, -.6)), head=(-.05, .1, 0)); W, m = d.wrist[1]; q = d.root.matrix_basis@Vector(W+m@V(0, 0, -.13)); c.location = (q[0]-.02, q[1]-.03, q[2]+.05); c.rotation_euler = (pi/2, 0, .25+.3*math.sin(t*6)); faces(d, t, [(0, dict(mood='doute', gaze=(.2, .1))), (.35, dict(mood='joie', gaze=(.1, .05), mo=.05)), (.95, dict(mood='triste', gaze=(-.3, -.2)))])
        p.root.location = (X-.42, Y-.55, G); p.root.rotation_euler = (0, 0, .5); p.h.rotation_euler = (-.2, .15*math.sin(t*4), .2); cam(V(X+.20, Y-2.65+.2*t, .72), V(X-.05, Y-.15, .80), 38, dof=2.35, fstop=4)
    return up
def s9a():
    sets.street(); fuse(); d = dylan(); h = Hold(d, 1); bg = baguette(h.e, .72, .048, rot=(0, -pi/2, 0), loc=(0, 0, .16)); ry = empty(None, (-1.0, 1.6, 1.9), (0, 0, 0))
    X, Y = -.6, -1.5
    def up(t):
        g = E((t-.35)/.3); j = .22*max(0, math.sin((t-1.2)*5.2))*(t > 1.2); d.pose(pos=(X, Y, j), yaw=-.15, hands=((-.26, -.12, .66+.02*math.sin(t*4)), tuple(K(g, (0, (.25, -.35, .80)), (1, (.30, -.12, 1.56))))), curl=(1, 1), thumb=((0, -1, 0), (-1, 0, .1)), elbow=((-1.4, .4, 0), (1, .3, -.3)), head=(-.18*g, .08*math.sin(t*3), .1), feet=((-.19, 0, 0), (.19, 0, 0)), squash=1+.05*math.sin((t-1.2)*10.4)*(t > 1.2)); h.up((0, .15+.08*math.sin(t*4), 0)); faces(d, t, [(0, dict(mood='triste', gaze=(.2, -.3))), (.35, dict(mood='joie', gaze=(.05, .15), mo=.10))], blink=(.3, 2.0))
        a = -.35+.32*t; cam(V(X+2.75*math.sin(a), Y-2.75*math.cos(a), .42+.05*t), V(X, Y, 1.40), 31, dof=2.7, fstop=5, roll=.10-.07*t)
    return up
def _ride(m, b, t, y, x, bag=None, arm=None, jo='joie'):
    b.root.location = (x, y, 0); b.root.rotation_euler = (0, .03*math.sin(t*7), 0); f = b.spin(-y); k = .86; q = lambda *p: tuple(V(*p)/k); m.pose(hipy=.24, hip=.80/k-.60+.02, lean=.30, hands=(q(-.25, -.085, 1.0), arm or q(.25, -.085, 1.0)), thumb=((1, -.3, 0), (-1, -.3, 0)), curl=(.95, .95), elbow=((-1, .3, -.3), (1, .3, -.3)), feet=[q(a*.9, c+.05, e_+.02) for a, c, e_ in f], fyaw=(0, 0), skirt=(0, -.10), knee=((-.15, -1, .1), (.15, -1, .1)), head=(-.02, 0, 0))
def s9b():
    sets.street(); fuse(); d = dylan(); m = mamie(); b = Bike(); m.root.parent = b.root; h = Hold(d, 1); bg = baguette(h.e, .72, .048, rot=(0, -pi/2, 0), loc=(0, 0, .16)); bk = baguette(b.root, .72, .048, loc=(.05, -.56, 1.02), rot=(0, -1.15, .5)); X, Y = -.6, -1.5; gt = .92
    def up(t):
        y = Y+6.4*(gt-t); got = t >= gt; g = E((t-gt+.25)/.2)*(1-E((t-gt-.15)/.3)); _ride(m, b, t, y, X+1.0, arm=tuple(K(g, (0, (.25/.86, -.1, 1.16)), (1, (.25/.86, -.1, 1.16))))); 
        # la main côté Dylan attrape la baguette
        p = dict(m.p); p['hands'] = (tuple(K(g, (0, (-.25/.86, -.1, 1.16)), (1, (-.50, -.12, 1.62)))), p['hands'][1]); p.pop('k', None); m.pose(**p); faces(m, t, [(0, dict(mood='joie', gaze=(-.2, .1))), (gt+.1, dict(mood='smug', mo=.05, ms=.06))]); show(bg, not got); show(bk, got)
        d.pose(pos=(X, Y, 0), yaw=.0, hands=((-.26, -.12, .66), (.30+.10*got*math.exp(-(t-gt)*6), -.12, 1.50)), curl=(1, 1), thumb=((0, -1, 0), (-1, 0, .1)), elbow=((-1.4, .4, 0), (1, .3, -.3)), head=(-.15, 0, F_(t, (gt+.1, .1), (gt+.4, .55))), feet=((-.19, 0, 0), (.19, 0, 0)), twist=.3*got*math.exp(-max(0, t-gt)*5)); h.up((0, .1, 0)); faces(d, t, [(0, dict(mood='joie', mo=.09, lid=(-.3, -.3), low=(.0, .0))), (gt+.12, dict(mood='choc', gaze=(.2, .1), mo=.02))], blink=())
        cam(V(-.85, -5.7+.35*t, 1.15), V(-.02, -1.2, 1.12), 33+0*t, dof=4.6, fstop=6)
    return up
def s9c():
    sets.street(); fuse(); d = dylan(); X, Y = -.6, -1.5; ff = Parts(9, lambda i, r: box((0, 0, 0), (.02, .015, .01), M('#dc9440'), None, .003), 4)
    def up(t):
        k = E((t-.85)/.2); d.pose(pos=(X, Y, 0), yaw=.05, hands=((-.27, -.05, .62), tuple(K(k, (0, (.30, -.20, 1.45)), (1, (.27, -.34, 1.28))))), curl=(.6, 1-.95*k), thumb=((0, -1, 0), (-1, 0, .1)), head=(-.04+.05*k, .0, F_(t, (.3, .3), (.5, .3), (.65, -.25*0+.28), (1.1, .28), (1.25, 0)))); faces(d, t, [(0, dict(mood='choc', gaze=(.25, .3), mo=.02)), (.5, dict(mood='choc', gaze=(.30, .22), mo=0)), (1.2, dict(mood='blase', gaze=(0, 0), brow=(.02, .02)))], blink=(.45, .7, 1.22)); ff.up(t-.85, (X+.30, Y-.36, 1.36), (0, -.05, 0), (.1, .1, .1), g=3, on=t > .85); cam(V(X+.12, Y-2.15+.12*t, 1.42), V(X+.05, Y, 1.36), 36, dof=1.9, fstop=3)
    return up
def s10a():
    sets.street(); fuse(); d = dylan(); X, Y = -.6, -1.5
    def up(t):
        g = E(t/.35); d.pose(pos=(X, Y, 0), yaw=.1, hip=-.27*g, hipy=.10*g, lean=-.12*g, hands=((-.52*g-.27*(1-g), -.1, .62+.55*g), (.52*g+.27*(1-g), -.1, .62+.55*g)), curl=(.1, .1), thumb=((-1, 0, .4), (1, 0, .4)), feet=((-.15, .40*g, .06*g), (.15, .36*g, .06*g)), fpitch=(1.2*g, 1.2*g), knee=((-.15, -1, -.6*g), (.15, -1, -.6*g)), head=(-.62*g, .05*math.sin(t*2), 0)); faces(d, t, [(0, 'choc'), (.3, dict(mood='triste', mo=.15, mw=.1, ms=-.04, lid=(-.2, -.2), low=(-.1, -.1), teeth=1))], talk=()); cam(V(X+.45*math.sin(t*.35), Y-1.9-.25*t, 2.55+.45*t), V(X, Y+.05, .92), 33, roll=-.12+.09*t)
    return up
def s10b():
    sets.street(); fuse(); d = dylan(); m = mamie(); b = Bike(); m.root.parent = b.root; bk = baguette(b.root, .72, .048, loc=(.05, -.56, 1.02), rot=(0, -1.15, .5))
    def up(t):
        y = 11.5-4.6*t; q = stride(t*2.9, .30, .27, 1); d.pose(pos=(-.42, y+2.0-.15*t, abs(math.sin(t*2.9*2*pi))*.06), lean=.36, head=(-.02, .06*math.sin(t*18), .05), **q); faces(d, t, [(0, dict(mood='colere', mo=.10, gaze=(.1, 0)))], blink=()); _ride(m, b, t, y, .42); faces(m, t, [(0, dict(mood='joie', mo=.07)), (1.4, dict(mood='smug', mo=.03, ms=.05))])
        s = .010*V(math.sin(t*13), 0, math.sin(t*18)); cam(V(-.15+.25*t, y-3.6, .80+.1*t)+s, V(.0, y+1.0, 1.17)+s, 33, dof=4.2, fstop=5, roll=-.07+.05*t)
    return up
SHOTS = [('s1', 0, 5.5), ('s2a', 5.5, 7.3), ('s2b', 7.3, 9.9), ('s2c', 9.9, 11.0), ('s3a', 11.0, 12.7), ('s3b', 12.7, 14.2), ('s3c', 14.2, 16.6), ('s4a', 16.6, 18.1), ('s4b', 18.1, 19.8), ('s4c', 19.8, 21.4), ('s5a', 21.4, 23.3), ('s5b', 23.3, 24.8), ('s5c', 24.8, 27.2), ('s6', 27.2, 33.6), ('s7a', 33.6, 35.2), ('s7b', 35.2, 37.0), ('s8a', 37.0, 38.9), ('s8b', 38.9, 40.9), ('s8c', 40.9, 42.4), ('s9a', 42.4, 45.6), ('s9b', 45.6, 47.5), ('s9c', 47.5, 49.4), ('s10a', 49.4, 52.3), ('s10b', 52.3, 55.6)]
if __name__ == '__main__':
    import argparse, time; p = argparse.ArgumentParser(); p.add_argument('shot'); p.add_argument('out'); p.add_argument('-w', type=int, default=360); p.add_argument('-s', type=int, default=4); p.add_argument('--step', type=int, default=1); p.add_argument('--th', type=int, default=2); p.add_argument('--at', type=float, nargs='*'); a = p.parse_args()
    n, t0, t1 = [x for x in SHOTS if x[0] == a.shot][0]; os.makedirs(a.out, exist_ok=True); fr = [int(round((t0+x)*FPS)) for x in a.at] if a.at else [f for f in range(int(round(t0*FPS)), int(round(t1*FPS))) if f % a.step == 0]
    fr = [f for f in fr if not os.path.exists(f'{a.out}/{f:05d}.png')]
    if fr:
        reset(); setup(a.w, a.w*16//9, a.s); r = bpy.context.scene.render; r.threads_mode = 'FIXED'; r.threads = a.th; bpy.context.scene.cycles.denoising_prefilter = 'FAST' if a.w < 700 else 'ACCURATE'; r.image_settings.color_mode = 'RGB'; r.image_settings.compression = 5; up = globals()[n](); T = time.time()
        for f in fr: Char.now = f/FPS; up(f/FPS-t0); bpy.context.view_layer.update(); render(f'{a.out}/tmp_{f:05d}.png'); os.replace(f'{a.out}/tmp_{f:05d}.png', f'{a.out}/{f:05d}.png')
        print(n, len(fr), 'images, %.2f s/image' % ((time.time()-T)/len(fr)), flush=True)
