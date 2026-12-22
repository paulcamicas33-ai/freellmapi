"""Personnages originaux entièrement paramétriques : une pose = un dict, un visage = un dict."""
from kit import *
from mathutils.bvhtree import BVHTree
ss = lambda x, a, b: (lambda t: t*t*(3-2*t))(np.clip((np.asarray(x, float)-a)/(b-a), 0, 1))
g2 = lambda x, z, cx, cz, r: np.exp(-((x-cx)**2+(z-cz)**2)/r**2)
R3 = lambda x=0, y=0, z=0: np.array(Euler((x, y, z)).to_matrix())
sdf = lambda d, k=.03: np.clip(np.asarray(d)/k+.5, 0, 1)
unit = lambda v: v/(np.linalg.norm(v)+1e-9)

FACE = dict(brow=(0, 0), browa=(0, 0), lid=(.55, .55), low=(-.62, -.62), tilt=(0, 0), gaze=(0, 0), mw=.075, mo=.0, ms=.0, ma=0.0, mx=0.0, teeth=1.0, tongue=1.0, pupil=1.0, puff=0)
POSE = dict(pos=(0, 0, 0), yaw=0, hip=0, lean=0, side=0, twist=0, head=(0, 0, 0), hoff=(0, 0, 0),
            hands=(None, None), hrot=(0, 0), hbend=(0, 0), thumb=(None, None), elbow=(None, None), curl=(.35, .35), point=(0, 0),
            feet=((-.115, 0, 0), (.115, 0, 0)), fpitch=(0, 0), fyaw=(-.18, .18), knee=(None, None), squash=1)
MOODS = dict(
    neutre={}, smug=dict(brow=(-.004, .035), browa=(-.12, .12), lid=(.22, .34), ms=.022, ma=.026, mw=.085, mx=.012, low=(-.5, -.5)),
    joie=dict(brow=(.03, .03), ms=.05, mo=.075, mw=.115, lid=(.6, .6), low=(-.3, -.3)),
    choc=dict(brow=(.034, .034), browa=(.15, .15), lid=(1.1, 1.1), low=(-.95, -.95), mo=.12, mw=.05, ms=-.01, pupil=.55, teeth=.4),
    colere=dict(brow=(-.03, -.03), browa=(-.45, -.45), lid=(.3, .3), tilt=(-.3, -.3), mo=.06, mw=.1, ms=-.035),
    triste=dict(brow=(.02, .02), browa=(.45, .45), lid=(.35, .35), tilt=(.25, .25), ms=-.035, mw=.06),
    blase=dict(brow=(.0, .0), lid=(.08, .08), low=(-.45, -.45), ms=-.012, mw=.06),
    doute=dict(brow=(-.02, .04), browa=(-.25, .05), lid=(.25, .5), ms=-.012, ma=.015, mw=.055),
)

def ik(a, b, l1, l2, pole):
    d = b-a; L = np.linalg.norm(d); D = min(L, (l1+l2)*.998); u = d/(L+1e-9); b = a+u*D
    c = (l1*l1+D*D-l2*l2)/(2*l1*D+1e-9); c = np.clip(c, -1, 1); h = l1*math.sqrt(1-c*c)
    p = unit(pole-u*pole.dot(u)); return a+u*l1*c+p*h, b

class Char:
    ARM = (.26, .24); LEG = (.27, .27)
    def __init__(s, **o):
        s.o = dict(skin='#c98a5e', skin2='#a4623f', iris='#5a3218', hair='#1d120d', brow='#1d120d', top='#f6f4ee', bottom='#ff7a1a', shoe='#22252e',
                   outfit='tank', hairdo='curls', k=1.0, belly=0, nose=(.05, .055, .045), eye=1.0, headk=1.0, sleeve=None, browr=.016, lash=False, socks=True, shoeS=1.0); s.o.update(o); o = s.o
        s.root = empty(); s.root.scale = (o['k'],)*3
        s.skin = mat(o['skin'], .5, sss=.25, noise=(o['skin2'], 5, .22), bump=.04, bscale=90)
        s.f = dict(FACE); s.p = dict(POSE)
        s.legs_long = o['outfit'] in ('suit', 'apron'); s.skirt = o['outfit'] == 'dress'
        s._torso(); s._limbs(); s._head(); s.pose()

    # ------------------------------------------------ torse
    def _torso(s):
        o = s.o; b = o['belly']; n, m = 170, 200
        z = np.concatenate([np.linspace(.54, 1.0, 100), 1.0+.16*np.sin(np.linspace(0, pi/2, 71))[1:]])
        w = np.interp(z, [.54, .6, .7, .82, .95, 1.02, 1.06, 1.09, 1.12, 1.16], [.10, .135, .155+b*.8, .165+b*.7, .195+b*.3, .205, .19, .15, .1, .072])
        d = np.interp(z, [.54, .62, .72, .82, .95, 1.03, 1.09, 1.13, 1.16], [.085, .112, .128+b*1.3, .13+b*1.2, .135+b*.5, .125, .1, .078, .065])
        ker = np.hanning(9); ker /= ker.sum()
        w = np.convolve(np.pad(w, 4, 'edge'), ker, 'valid'); d = np.convolve(np.pad(d, 4, 'edge'), ker, 'valid')
        a = np.linspace(0, 2*pi, m, endpoint=False); pw = lambda x, e: np.sign(x)*np.abs(x)**e
        X = w[:, None]*pw(np.cos(a), .85); Y = d[:, None]*pw(np.sin(a), .85)-b*.5*np.exp(-((z-.75)/.14)**2)[:, None]*(np.sin(a) < 0)*np.abs(np.sin(a)); Z = np.repeat(z[:, None], m, 1)
        ax = np.abs(X); at = {}; up = 0
        if o['outfit'] == 'tank':
            neck = .9+3.2*np.maximum(X, 0)**2*4*.25+3.2*np.minimum(X, 0)**2       # encolure en U
            neck = np.where(Y < 0, .905, .97)+9*X**2
            arm = 1.03-ss(ax, .125, .175)*.10-ss(ax, .165, .2)*.06
            sd = np.minimum(neck-Z, np.where(ax > .115, arm-Z, 1)); strap = np.minimum(ax-.078, .128-ax)*1.4
            sd = np.maximum(sd, np.where(Z > .9, strap, -1)); sd = np.where(ax > .128, np.minimum(sd, arm-Z), sd)
            t = ss(sd, -.006, .006); at['top'] = sdf(sd); up = .009*t
            hem = np.exp(-((sd-.012)/.005)**2); at['soft_hem'] = np.clip(hem, 0, 1)*.55
            wr = .004*np.sin(Z*70+np.sin(X*20)*2.2)*np.exp(-((Z-.68)/.09)**2)*t; up = up+wr
            m_ = {'top': o['top'], 'soft_hem': '#c9c4b8'}
        else:
            t = (Z < 1.115).astype(float); at['top'] = sdf(1.115-Z); m_ = {'top': o['top']}; up = .012*ss(1.115-Z, -.004, .008)
            if o['outfit'] == 'suit':
                v = .055+.0*Z; vw = np.clip((Z-.80)*.30, 0, .09)
                sh = ((ax < vw) & (Y < 0)); at['shirt'] = sdf(vw-ax)*(Y < 0); lap = sdf(vw+.045*ss(Z, .8, .98)-ax)*(Y < 0)
                at['lapel'] = lap; m_.update({'lapel': o.get('lapel', '#1d2745'), 'shirt': '#f4f1ea'}); up = up+.006*lap-.004*at['shirt']
            if o['outfit'] == 'apron':
                ap = np.minimum(np.where(Z > .84, .105-ax, .18+b-ax), .99-Z); at['ap'] = sdf(ap)*(Y < 0); m_['ap'] = '#fbf7ee'; up = up+.007*at['ap']
            if o['outfit'] == 'dress':
                bt = ss(.012-ax, -.003, .003)*(Y < 0); at['btn'] = bt; m_['btn'] = o.get('btn', '#e9d9f2'); up = up+.004*bt
        q = np.stack([X, Y, Z], -1); L = np.stack([X/w[:, None]**2, (Y/d[:, None]**2), 0*Z+.0], -1); L /= np.linalg.norm(L, axis=-1, keepdims=True)
        L[..., 2] = ss(Z, 1.02, 1.12)*1.3; L /= np.linalg.norm(L, axis=-1, keepdims=True)
        q = q+L*np.asarray(up)[..., None]
        s.t0 = q.reshape(-1, 3)
        mt = mat(o['skin'], .62, sss=.12, noise=(o['skin2'], 5, .22), bump=.05, bscale=140, mask=m_)
        s.torso = mesh(s.t0, gridf(n, m, True, True), mt, s.root, attrs=at)
        s.chest = empty(s.root)
        if o['outfit'] == 'tank':
            gold = mat('#ffc23a', .22, metal=1)
            bv = BVHTree.FromPolygons(s.t0.tolist(), gridf(n, m)); P = []
            for i in range(64):
                a = 2*pi*i/64; c = V(0, 0, 1.105-.075*max(0, math.cos(a))**1.6+.02*max(0, -math.cos(a))); d = V(math.sin(a), -math.cos(a), 0)
                h_ = bv.ray_cast(Vector(c+d*.5), Vector(-d)); P.append(np.array(h_[0])+d*.006 if h_[0] else c+d*.08); ball(P[-1], .0095, gold, s.chest, n=8, k=10)
            box(P[0]+V(0, -.006, -.024), (.034, .012, .034), gold, s.chest, .004, rot=(-.35, pi/4, 0))
        if o['outfit'] == 'suit':
            for z_ in (.79, .72): ball((0, -.147-b*.9, z_), (.012, .006, .012), mat('#0e1018', .3), s.chest, n=8, k=12)
            if o.get('tie'): s.tie = mesh(*s._tie(), mat(o['tie'], .5, bump=.1), s.chest, smooth=False)
        if o['outfit'] == 'apron':
            box((0, -.155-b*1.0, .93), (.075, .006, .03), mat('#e4572e', .5), s.chest, .004, rot=(.05, 0, 0))
        if o['outfit'] == 'dress':
            for z_ in np.linspace(.68, 1.04, 5): ball((0, -.143-b*.6, z_), (.011, .007, .011), mat('#fff6e0', .25), s.chest, n=8, k=12)

    def _tie(s):
        p = [(-.02, 1.095), (.02, 1.095), (.014, 1.06), (.032, .86), (0, .81), (-.032, .86), (-.014, 1.06)]
        y = lambda z: -.108-.055*np.clip((1.1-z)/.2, 0, 1)
        return [(x, y(z), z) for x, z in p]+[(x, y(z)+.01, z) for x, z in p], [tuple(range(7)), tuple(range(13, 6, -1))]+[(i, 7+i, 7+(i+1) % 7, (i+1) % 7) for i in range(7)]

    # ------------------------------------------------ membres
    def _limbs(s):
        o = s.o; s.n = 90 if o.get('tattoo') else 34; z = np.zeros((s.n, 3)); z[:, 2] = -np.linspace(0, .5, s.n); t = np.linspace(0, 1, s.n)
        s.ra = np.interp(t, [0, .12, .3, .48, .62, .8, 1], [.045, .066, .057, .044, .047, .038, .031])
        sl = o['sleeve']; at = {}
        if sl: at = {'top': np.repeat(ss(sl[0]-t, -.02, .02), 20)}; s.ra = s.ra+.013*ss(sl[0]-t, -.02, .02); ma = mat(o['skin'], .6, sss=.12, bump=.05, bscale=140, mask={'top': sl[1]})
        elif o.get('tattoo'):      # tatouage : frise en zigzag
            T, A = np.meshgrid(t, np.arange(20)/20*2*pi, indexing='ij'); zz = .24+.022*np.abs(((A*5/pi) % 2)-1)-.011
            at = {'tat': np.maximum.reduce([np.clip(1-np.abs(T-c)/w, 0, 1) for c, w in ((zz, .02), (.185, .018), (.30, .018))])}; ma = mat(o['skin'], .5, sss=.2, noise=(o['skin2'], 5, .22), bump=.04, bscale=90, mask={'tat': '#27304f'})
        else: ma = s.skin
        s.arms = [mesh(tubev(z, s.ra, 20), gridf(s.n, 20, True, True), ma, s.root, attrs=at) for _ in 'LR']
        # jambes
        pants = s.legs_long
        s.rl = np.interp(t, [0, .2, .45, .55, .72, .9, 1], [.085, .08, .06, .058, .06, .042, .04])
        if pants: s.rl = np.interp(t, [0, .3, 1], [.1, .088, .072]); ml = mat(o['bottom'], .75, bump=.08, bscale=120); at = {}
        elif o['socks']:
            sk = ss(t, .66, .69); s.rl = s.rl+.008*sk+.004*np.exp(-((t-.69)/.02)**2)
            st = sum(np.exp(-((t-c)/.016)**4) for c in (.745, .795)); at = {'sock': np.repeat(sk, 20), 'band': np.repeat(st, 20)}
            ml = mat(o['skin'], .6, sss=.12, noise=(o['skin2'], 5, .22), bump=.04, mask={'sock': '#fbfaf6', 'band': o.get('band', '#e4322b')})
        else: ml = mat(o.get('tights', '#d9b79a'), .6); at = {}
        s.legs = [mesh(tubev(z, s.rl, 20), gridf(s.n, 20, True, True), ml, s.root, attrs=at) for _ in 'LR']
        # short : bassin + deux jambes larges
        s.ns = 18; bm = mat(o['bottom'], .7, bump=.12, bscale=110, sheen=.2, mask={'side': o.get('stripe', '#fff4e2')}) if o['outfit'] == 'tank' else mat(o['bottom'], .75, bump=.08, bscale=120)
        s.short = []
        if o['outfit'] == 'tank':
            t2 = np.linspace(0, 1, s.ns); a = np.arange(32)/32*2*pi
            s.rs = np.interp(t2, [0, .12, .35, .97, 1], [.07, .094, .108, .125, .119])
            for i in (0, 1):
                sg = -1 if i == 0 else 1
                side = np.clip(np.exp(-((((a-(0 if sg > 0 else pi)+pi) % (2*pi))-pi)/.24)**4), 0, 1)
                s.short.append(mesh(np.zeros((s.ns*32, 3)), gridf(s.ns, 32), bm, s.root, attrs={'side': np.tile(side, s.ns)}))
        if not s.skirt:
            s.pelv = ball((0, 0, 0), (.178+o['belly']*.8, .142+o['belly']*1.2, .095), bm, s.root, .75, .85)
            if o['outfit'] == 'tank':
                s.belt = empty(s.root); torus((0, 0, .055), 1, .1, mat('#e8640c', .7), s.belt, scale=(.172, .138, .17))
                for sg in (-1, 1): tube(spline([(sg*.008, -.152, .05), (sg*.022, -.162, .0), (sg*.026, -.157, -.045)], 10), .0045, mat('#fff4e2', .7), s.belt)
        else:
            m, k = 26, 96; z = np.linspace(.70, .20, m); a = np.arange(k)/k*2*pi; tt = np.linspace(0, 1, m)
            r = np.interp(tt, [0, .3, 1], [.165+o['belly'], .2+o['belly'], .26+o['belly']])
            R = r[:, None]*(1+.055*tt[:, None]*np.sin(a*11))
            s.sk0 = np.stack([R*np.cos(a), R*np.sin(a)*.85, np.repeat(z[:, None], k, 1)], -1)
            dots = (np.sin(a*12)[None]*np.sin(tt*24)[:, None]); at = {'dot': ss(dots, .45, .75), 'hem': np.repeat(ss(tt, .93, .95), k)}
            s.sk = mesh(s.sk0.reshape(-1, 3), gridf(m, k), mat(o['bottom'], .8, mask={'dot': '#ffd9e6', 'hem': '#fff3f7'}), s.root, attrs=at)
        # pieds
        s.feet = []; sc = o['shoeS']
        for sg in (-1, 1):
            f = empty(s.root); s.feet.append(f)
            if o['outfit'] == 'tank':     # claquettes-chaussettes
                ball((0, -.055, .058), (.056, .118, .04), mat('#fbfaf6', .85, bump=.12, bscale=160), f, .9, .8)
                ball((0, .02, .075), (.046, .056, .05), mat('#fbfaf6', .85, bump=.12, bscale=160), f)
                ball((0, -.05, .018), (.07, .145, .019), mat('#1b1e27', .6), f, .35, .75)
                ball((0, -.05, .008), (.072, .147, .008), mat('#ff7a1a', .6), f, .35, .75)
                a = np.linspace(-.08, pi+.08, 22); P = np.stack([.069*np.cos(a), np.full(22, 0.), .02+.088*np.sin(a)], 1)
                vs = []; 
                for y, rr in ((-.125, 1), (-.12, 1.09), (-.035, 1.13), (-.03, 1.04)): vs.append(P*[rr, 1, rr]+[0, y, 0])
                v = np.stack(vs, 1).reshape(-1, 3); mesh(v, gridf(22, 4), mat('#1b1e27', .45), f)
                if o.get('tag') and sg == -1:      # bracelet électronique
                    torus((0, .025, .165), .056, .011, mat('#22252e', .5), f, scale=(1, 1, 1.5)); box((-.066, .02, .165), (.03, .062, .05), mat('#2f3442', .35), f, .008); ball((-.083, .02, .172), .009, mat('#35ff7a', emit=5), f, n=8, k=10)
                box((0, -.08, .118), (.05, .05, .006), mat('#ff7a1a', .5), f, .003, rot=(.1, 0, 0))
            else:
                c = mat(o['shoe'], .35 if s.legs_long else .8, coat=.3 if s.legs_long else 0, bump=.0)
                ball((0, -.055, .042), (.056*sc, .125*sc, .042*sc), c, f, .8, .8); ball((0, .015, .05), (.05*sc, .058*sc, .045*sc), c, f)
                ball((0, -.045, .01), (.06*sc, .132*sc, .012), mat('#2a2220', .7), f, .4, .8)
                if s.skirt: ball((0, -.14*sc, .085*sc), .03, mat('#fff3f7', 1, bump=.5), f)
        # mains
        s.hands = [mesh(s._hand(sg, .35, 0), s.hf, s.skin, s.root) for sg in (-1, 1)]
        if sl:
            s.cuffs = []
        if o.get('watch'): pass

    def _hand(s, sg, curl, point):
        """repère local : doigts -Z, pouce -Y, paume vers -sg*X"""
        N, M = 12, 12; vs = [spherev(12, 20, .8, .8)*[.026, .046, .048]+[0, .0, -.045]]; fs = [(12, 20)]
        inn = -sg
        for i, y in enumerate((-.031, 0, .031)):
            c = curl if not (point and i == 0) else 0.0
            L = [.034, .032, .026]; p = np.array([0, y, -.082]); a = .12+.0*c; P = [p-[0, 0, -.018], p]; fan = (y*(1-c)*2.2)
            for l in L:
                a += c*1.55; p = p+l*np.array([inn*math.sin(a), fan, -math.cos(a)]); P.append(p)
            vs.append(tubev(spline(P, N), capr(N, .0185, .0165, .105), M)); fs.append((N, M))
        c = curl*(.4 if point > 1 else 1); P = [(0, -.025, -.02), (inn*.012, -.052, -.04), (inn*(.02+.03*c), -.07+.035*c, -.068), (inn*(.022+.036*c), -.074+.06*c, -.094+.012*c)]
        vs.append(tubev(spline(P, N), capr(N, .021, .017, .1), M)); fs.append((N, M))
        if not hasattr(s, 'hf'):
            s.hf = []; b = 0
            for n, m in fs: s.hf += [tuple(i+b for i in f) for f in gridf(n, m, True, True)]; b += n*m
        return np.vstack(vs)

    # ------------------------------------------------ tête
    def _head(s):
        o = s.o; h = s.head = empty(s.root); s.hk = o['headk']; h.scale = (s.hk,)*3
        n, m = 200, 260; u = spherev(n, m, .9, 1); x, y, z = u.T; jaw = o.get('jaw', .8)
        w = .285*(1-(1-jaw)*ss(-z, -.1, 1)); X = x*w*(1+.05*np.exp(-((z+.25)/.3)**2)); Y = y*.27; Z = z*.33*np.where(z < 0, .95, 1)
        fr = ss(-y, 0, .6)
        ck = o.get('cheek', .02); Y = Y-fr*(ck*(g2(X, Z, .15, -.075, .08)+g2(X, Z, -.15, -.075, .08))+.022*g2(X, Z, 0, -.285, .08)-.018*(g2(X, Z, .1, .045, .07)+g2(X, Z, -.1, .045, .07)))
        nx, ny, nz_ = o['nose']; k_ = nx/.05
        ball_ = lambda cx, cz, rx, rz, h: h*np.sqrt(np.clip(1-((X-cx)/rx)**2-((Z-cz)/rz)**2, 0, 1))
        soft = lambda cx, cz, rx, rz, h: h*np.exp(-(((X-cx)/rx)**2+((Z-cz)/rz)**2)**2.2)
        Y0 = Y; Y = Y-(y < 0)*np.logaddexp.reduce([70*soft(0, -.052, nx*1.05, nz_*1.15, ny*2.3), 70*soft(nx*.85, -.062, nx*.62, nz_*.75, ny*1.2), 70*soft(-nx*.85, -.062, nx*.62, nz_*.75, ny*1.2), 70*soft(0, .01, nx*.62, .085, ny*1.0)], axis=0)/70+(y < 0)*math.log(4)/70
        s.h0 = np.stack([X, Y, Z], 1); f = gridf(n, m); s.bvh = BVHTree.FromPolygons(s.h0.tolist(), f)
        nz = np.sin(X*55)*np.sin(Y*47+1)*np.sin(Z*60)*.012
        at = {}; mk = {}
        ang = np.abs(np.arctan2(X, -Y))      # 0 = face, pi = nuque
        if o['hairdo'] in ('curls', 'beanie'):
            line = np.interp(ang, [0, .75, .95, 1.15, 1.35, 1.9, 3.2], [.235, .22, .13, .10, -.02, -.10, -.16])
            at['hair'] = sdf(Z-line+nz*.5)
            fade = ss(Z-line, .0, .12); at['hair'] = at['hair']*(.0+1); at['soft_fade'] = (1-fade)*at['hair']*.55
            be = np.maximum(ss(ang, 1.12, 1.22)*(1-ss(ang, 1.42, 1.5))*ss(.05-Z, 0, .02), 0)*ss(Z, -.22, -.18)
            chin = ss(-Z-.262-.35*X**2, -.008, .008)*(Y < -.02)*(np.abs(X) < .3); jawl = ss(-Z-(.10+.165*(1-ss(ang, .5, 1.3))), -.01, .01)*ss(ang, .55, .65)*(1-ss(ang, 1.42, 1.5))*0
            mo = np.exp(-(((np.abs(X)-.045)/.05)**4))*np.exp(-(((Z+.118+.5*np.abs(X)**1.6))/.011)**4)*(Y < 0)
            at['soft_beard'] = np.clip(np.maximum.reduce([be*.8, chin*.62, mo*0]), 0, 1); mk = {'hair': o['hair'], 'soft_fade': '#6b452f', 'soft_beard': '#2a1912'}
        at['soft_blush'] = np.clip(fr*(g2(X, Z, .17, -.085, .06)+g2(X, Z, -.17, -.085, .06)), 0, 1)*o.get('blush', .35); at['soft_nose'] = np.clip(fr*g2(X, Z, 0, -.055, .05), 0, 1)*(.12 if 'nosec' not in o else .5); mk = {'soft_nose': o.get('nosec', o['skin2']), 'soft_blush': o.get('blushc', '#d9603f'), **mk}
        if o.get('wrinkle'):
            wr = sum(np.exp(-(((Z-c-.015*np.cos(X*22)))/.0035)**2)*(np.abs(X) < .13) for c in (.17, .2))+sum(np.exp(-((np.hypot(np.abs(X)-.02, Z+.15)-r_)/.004)**2)*(np.abs(X) > .085)*(Z < -.07)*(Z > -.2) for r_ in (.105, .128))
            wr = wr*(Y < 0); at['soft_wr'] = np.clip(wr, 0, 1)*.5; mk['soft_wr'] = '#9c5a45'
        s.hm = mesh(s.h0, f, mat(o['skin'], .5, sss=.25, noise=(o['skin2'], 5, .16), bump=.03, bscale=110, mask=mk), h, attrs=at)
        s.fc = empty(h)
        # oreilles, nez, cou
        for sg in (-1, 1):
            e = empty(h, (sg*.272, .02, -.01), (0, sg*.12, sg*-.45)); ball((0, 0, 0), (.026, .05, .07), s.skin, e); torus((sg*.012, 0, .004), .043, .011, s.skin, e, (pi/2, 0, pi/2), scale=(.85, 1.25, 1))
            ball((sg*.02, -.0, -.004), (.012, .026, .04), mat(o['skin2'], .7), e)
            if o['outfit'] == 'tank' and sg == 1: ball((sg*.02, -.012, -.066), .014, mat('#dff4ff', .05, metal=.6), e)
            if o.get('pearl'): ball((sg*.02, -.012, -.075), .018, mat('#fff6ea', .15, coat=1), e)
        s.neck = mesh(tubev([(0, 0, 0), (0, 0, .1)], .07, 24), gridf(8, 24), s.skin, s.root) if 0 else tube(np.linspace((0, 0, 0), (0, 0, .2), 8), .07, s.skin, s.root, 24)
        # yeux
        s.eyes = []; E = o['eye']; s.er = .078*E; ex = .1
        lidm = mat(o.get('lid', o['skin']), .5, sss=.2, noise=(o['skin2'], 5, .22)); lash = mat('#1a0f0c', .6)
        for sg in (-1, 1):
            y0 = s.fy(sg*ex, .045); p = empty(h, (sg*ex, y0+.028, .045), (0, 0, sg*.2), (1, .85, 1.12))
            em = s._eyemat(); eb = mesh(spherev(32, 48), gridf(32, 48), em, p, scale=s.er)
            ph = np.linspace(0, pi/2, 16); th = np.linspace(0, 2*pi, 48, endpoint=False)
            hemi = np.array([(math.cos(t)*math.cos(q), math.sin(t)*math.cos(q), math.sin(q)) for q in ph for t in th])
            lids = []
            for k in (0, 1):
                l = empty(p); mesh(hemi*[1, 1, 1 if k == 0 else -1]*s.er*1.07, gridf(16, 48), lidm, l)
                a = np.linspace(pi, 2*pi, 30); r = s.er*1.075; P = np.stack([r*np.cos(a), r*np.sin(a), 0*a], 1)
                rr = (.0105 if o['lash'] else .0055) if k == 0 else .003
                tube(P, rr*np.sin(np.linspace(.15, pi-.15, 30))**.5, lash if k == 0 else mat(o['skin2'], .6), l, 8)
                if o['lash'] and k == 0:
                    for q in (.12, .3, .5): 
                        a_ = pi+q if sg < 0 else 2*pi-q; d = V(math.cos(a_), math.sin(a_), 0)
                        tube([d*r, d*(r+.014)+V(0, 0, .006), d*(r+.028)+V(0, 0, .02)], np.array([.005, .004, .0008]), lash, l, 6)
                lids.append(l)
            s.eyes.append((em, lids))
        # sourcils, bouche
        bm = mat(o['brow'], .85, bump=.4, bscale=130); s.brows = [mesh(np.zeros((16*12, 3)), gridf(16, 12, True, True), bm, h) for _ in 'LR']
        s.mn = (9, 37); z0 = np.zeros((9*37, 3))
        s.mouth = mesh(z0, gridf(9, 37, False), mat('#4a0f12', .6), h); s.teeth = mesh(z0, gridf(9, 37, False), mat('#fffdf6', .25, coat=.3), h)
        s.tong = mesh(z0, gridf(9, 37, False), mat('#e0606a', .45), h); s.lip = mesh(np.zeros((73*10, 3)), gridf(73, 10), mat(o.get('lip', o['skin2']), .45, sss=.2), h)
        s._hair(h)

    def cap(s, h, m, k, top, bot, opening, flare):
        n, q = 50, 90; z = np.concatenate([[top], np.linspace(top*.985, bot, n-1)]); vs = []
        for zz in z:
            c = math.sqrt(max(0, 1-(zz/top if zz > 0 else zz/.42)**2)); kk = k+flare*ss(-zz, -.1, .25); a = opening(zz); t_ = np.linspace(a, 2*pi-a, q)
            vs += [(.285*kk*c*math.sin(w), -.275*kk*c*math.cos(w)+.012, zz) for w in t_]
        ob = mesh(vs, gridf(n, q, False), m, h); z_ = ob.modifiers.new('s', 'SOLIDIFY'); z_.thickness = .03; z_.offset = -.5
        b = ob.modifiers.new('b', 'BEVEL'); b.width = .012; b.segments = 3; b.limit_method = 'ANGLE'; b.angle_limit = 1

    def fy(s, x, z):
        r = s.bvh.ray_cast(Vector((x, -1, z)), Vector((0, 1, 0))); return r[0].y if r[0] else -.05

    def _eyemat(s):
        m = bpy.data.materials.new('eye'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; N = nt.nodes.new; Lk = nt.links.new
        b.inputs['Roughness'].default_value = .12; b.inputs['Coat Weight'].default_value = 1; b.inputs['Coat Roughness'].default_value = .03
        tc = N('ShaderNodeTexCoord'); no = N('ShaderNodeVectorMath'); no.operation = 'NORMALIZE'; Lk(tc.outputs['Object'], no.inputs[0])
        def dist(name):
            d = N('ShaderNodeVectorMath'); d.operation = 'DISTANCE'; d.name = name; Lk(no.outputs[0], d.inputs[0]); return d.outputs['Value']
        def step(v, name, r, soft=.03, inv=True):
            q = N('ShaderNodeMapRange'); q.name = name; Lk(v, q.inputs[0]); q.inputs[1].default_value = r-soft; q.inputs[2].default_value = r+soft
            q.inputs[3].default_value = 1; q.inputs[4].default_value = 0; return q.outputs[0]
        def mix(f, a, c):
            q = N('ShaderNodeMix'); q.data_type = 'RGBA'; Lk(f, q.inputs[0]); q.inputs[7].default_value = lin(c)
            if isinstance(a, str): q.inputs[6].default_value = lin(a)
            else: Lk(a, q.inputs[6])
            return q.outputs[2]
        g = dist('g'); hl = dist('h'); c = mix(step(g, 'r0', .52), '#fbf8f2', '#2a150b'); c = mix(step(g, 'r1', .46, .05), c, s.o['iris']); c = mix(step(g, 'r2', .26), c, '#070405')
        c2 = mix(step(hl, 'r3', .11), c, '#ffffff'); Lk(c2, b.inputs['Base Color'])
        e = step(hl, 'r4', .11); mu = N('ShaderNodeMath'); mu.operation = 'MULTIPLY'; Lk(e, mu.inputs[0]); mu.inputs[1].default_value = 1.2
        b.inputs['Emission Color'].default_value = (1, 1, 1, 1); Lk(mu.outputs[0], b.inputs['Emission Strength']); return m

    def _hair(s, h):
        o = s.o; rng = np.random.default_rng(4); hd = o['hairdo']; m = mat(o['hair'], .5, bump=.6, bscale=70, sheen=.4)
        def blobs(pts, r, mt, jit=.25):
            u = spherev(10, 12); vs = []; fs = []; f0 = gridf(10, 12)
            for i, p in enumerate(pts): vs.append(u*r*(1+rng.uniform(-jit, jit))*[1, 1, .9]+p); fs += [tuple(k+i*120 for k in f) for f in f0]
            return mesh(np.vstack(vs), fs, mt, h)
        if hd == 'curls':      # boucles : petits ressorts sur le dessus, dégradé sur les côtés
            u = spherev(26, 60); u = u[u[:, 2] > .46]; vs = []; fs = []; b = 0
            gold = (1+5**.5)/2; N = 330
            for i in range(N):
                zc = 1-(i+.5)/N*.62; a = 2*pi*i/gold; r = math.sqrt(1-zc*zc); d = V(r*math.cos(a), r*math.sin(a), zc)
                if zc < .70 and d[1] < -.3 and abs(d[0]) < .8: continue
                p = d*[.275, .262, .322]; H = rng.uniform(.055, .085)*(.65+.5*zc); t = np.linspace(0, 1, 16); q = Vector(d).to_track_quat('Z', 'Y').to_matrix(); q = np.array(q)
                ph = rng.uniform(0, 6.28); w = 2*pi*rng.uniform(1.2, 1.7); rr = .017*(1-.25*t)
                L = np.stack([rr*np.cos(w*t+ph), rr*np.sin(w*t+ph), H*t], 1); P = L@q.T+p
                vs.append(tubev(P, capr(16, .0125, .0105, .11), 8)); fs += [tuple(k+b for k in f) for f in gridf(16, 8, True, True)]; b += 128
            mesh(np.vstack(vs), fs, mat(o['hair'], .38, sheen=.3), h)
        if hd == 'beanie':      # cagoule roulée en bonnet, trous des yeux encore visibles
            n_, q_ = 90, 260; w_ = np.linspace(0, 2*pi, q_, endpoint=False); aw = np.abs((w_+pi) % (2*pi)-pi)
            ed_ = np.interp(aw, np.linspace(0, pi, 9), [.252, .243, .205, .155, .11, .075, .05, .035, .03]); vs = []; ho = []; ri = []
            for t in np.linspace(0, 1, n_):
                z = .412+(ed_-.412)*t**1.5; c = np.clip(1-(z/.413)**2, 0, 1)**.42; k_ = 1+.009*np.sin(w_*52)*min(1, t*3); x = .318*c*k_*np.sin(w_); y = -.306*c*k_*np.cos(w_)
                vs.append(np.stack([x, y, z], 1)); d_ = np.hypot((np.abs(x)-.078)/.05, (z-.338)/.022); fr_ = y < 0; ho.append(sdf(1-d_, .5)*fr_); ri.append(np.clip(1-np.abs(d_-1.12)/.36, 0, 1)*fr_)
            mesh(np.vstack(vs), gridf(n_, q_), mat('#4a3f7a', .95, bump=.35, bscale=120, sheen=.4, mask={'ho': '#17131f', 'ri': '#ff7a1a'}), h, attrs={'ho': np.vstack(ho), 'ri': np.vstack(ri)})
            a = np.linspace(0, 2*pi, 260); e_ = np.interp(np.abs((a+pi) % (2*pi)-pi), aw[:131], ed_[:131]); vs = []
            for b_ in np.linspace(0, 2*pi, 14, endpoint=False):
                rr = (1+.05*np.sin(a*52)*(math.cos(b_) > 0)); c = np.sqrt(np.clip(1-(e_/.43)**2, 0, 1)); vs.append(np.stack([(.316*c+.021*math.cos(b_)*rr)*np.sin(a), -(.304*c+.021*math.cos(b_)*rr)*np.cos(a), e_+.03*math.sin(b_)], 1))
            v = np.stack(vs, 1).reshape(-1, 3); mesh(v, gridf(260, 14), mat('#3a3163', .95, bump=.35, bscale=120, sheen=.4), h)
        if hd == 'granny':
            pts = []
            for i in range(420):
                zc = 1-(i+.5)/420*1.35; a = i*2.39996; r = math.sqrt(1-zc*zc); d = V(r*math.cos(a), r*math.sin(a), zc)
                if d[1] < -.3 and zc < .62-.25*abs(d[0]): continue
                pts.append(d*[.292, .285, .335])
            blobs(pts, .042, m); blobs([V(0, .06, .40)+.085*unit(V(*rng.normal(size=3))) for _ in range(60)], .042, m)
        if hd == 'bob':
            s.cap(h, mat(o['hair'], .3, bump=.12, bscale=25, coat=.2), 1.13, .36, -.27, lambda z: np.interp(z, [-.3, -.2, 0, .13, .2, .235, .26], [.72, .8, .86, .8, .55, .2, 0]), .1)
        if hd == 'toque':
            w = mat('#fdfbf5', .8, bump=.06); lathe([.262, .272, .272, .268], [0, .005, .115, .12], w, h, 60, loc=(0, .025, .165), rot=(-.12, 0, 0))
            a = np.linspace(0, 2*pi, 120, endpoint=False); Z = np.linspace(0, 1, 24); vs = []
            for t in Z: 
                r = .262+.075*math.sin(min(t*1.15, 1)*pi*.62)**1.0 if t < .8 else (.262+.075*.95)*math.cos((t-.8)/.2*pi/2)**.6
                r = max(r, .001); vs += [(r*(1+.035*math.sin(q*14)*(1-t*.6))*math.cos(q), r*(1+.035*math.sin(q*14)*(1-t*.6))*math.sin(q), .11+.2*t**.8) for q in a]
            mesh(vs, gridf(24, 120), w, h, loc=(0, .025, .165), rot=(-.12, 0, 0))
            s.cap(h, m, 1.045, .3, -.1, lambda z: np.interp(z, [-.1, .0, .12, .3], [1.75, 1.35, 1.2, 1.1]), 0)
        if hd in ('curls', 'beanie'):
            for sg in (-1, 1):
                q = np.linspace(0, 1, 20); xs = sg*(.010+.066*q); zs = -.117-.020*q**1.8
                tube([(x, s.fy(x, z)-.001, z) for x, z in zip(xs, zs)], .0078*np.interp(q, [0, .1, .5, 1], [.5, 1, .85, .08]), mat(o['hair'], .8, bump=.4, bscale=130), h, 10, flat=.55, up=(0, -1, 0))
        if o.get('stache'):
            for sg in (-1, 1):
                P = spline([(sg*.004, s.fy(0, -.105)-.03, -.1), (sg*.05, s.fy(.05, -.105)-.025, -.108), (sg*.105, s.fy(.1, -.11)-.02, -.118), (sg*.15, s.fy(.15, -.09)-.02, -.085)], 18)
                tube(P, np.interp(np.linspace(0, 1, 18), [0, .3, .7, 1], [.02, .032, .02, .002]), m, h, 14)
        if o.get('glasses'):
            gm = mat(o['glasses'], .25, coat=.5)
            for sg in (-1, 1):
                y = s.fy(.1, .045)-.058; torus((sg*.103, y, .035), .093, .0085, gm, h, (pi/2, 0, sg*.12)); tube(spline([(sg*.194, y+.01, .045), (sg*.27, y+.12, .05), (sg*.275, .03, .045)], 10), .007, gm, h, 8)
            tube(spline([(-.018, y+.002, .05), (0, y-.008, .062), (.018, y+.002, .05)], 8), .008, gm, h, 8)

    # ------------------------------------------------ mise à jour
    def face(s, mood=None, **k):
        f = dict(FACE); f.update(MOODS.get(mood, {})); f.update(k); s.f = f; h = s.head
        for i, sg in enumerate((-1, 1)):
            em, lids = s.eyes[i]; gx, gz = f['gaze']; d = unit(V(gx-sg*.13, -1, gz)); nt = em.node_tree.nodes
            nt['g'].inputs[1].default_value = d; nt['h'].inputs[1].default_value = unit(d+V(-.17, 0, .2)); q = f['pupil']
            for n, r, sf in (('r0', .54, .03), ('r1', .47, .05), ('r2', .27, .03)): nt[n].inputs[1].default_value = r*q-sf; nt[n].inputs[2].default_value = r*q+sf
            t = f['tilt'][i]*sg
            lids[0].rotation_euler = Euler((-f['lid'][i], 0, 0)).to_matrix().to_euler(); lids[1].rotation_euler = (-f['low'][i], 0, 0)
            lids[0].rotation_euler = (Matrix.Rotation(t, 3, 'Y') @ Matrix.Rotation(-f['lid'][i], 3, 'X')).to_euler()
            # sourcil
            u = np.linspace(0, 1, 16); bz = .150+f['brow'][i]; a = f['browa'][i]*1.0      # a>0 : intérieur vers le haut
            x = .035+.135*u; z = bz+.028*np.sin(u*pi*.85)*(1-.3*abs(a))+a*(.55-u)*.12-.012*u; P = np.array([(sg*xx, s.fy(sg*xx, min(zz, .27))-.012, zz) for xx, zz in zip(x, z)])
            r = s.o['browr']*np.interp(u, [0, .12, .6, 1], [.55, 1, .95, .15]); setv(s.brows[i], tubev(P, r, 12, .75, up=[0, -1, 0]))
        # bouche
        w, o_, sm, ma, mx = f['mw'], f['mo'], f['ms'], f['ma'], f['mx']; n = 37; t = np.linspace(-1, 1, n); zc = -.165
        mid = zc+sm*(t*t-.35)*1.3+ma*t*.8; e = np.sqrt(np.clip(1-np.abs(t)**2.4, 0, 1)); up = mid+o_*.42*e+.0015; lo = mid-o_*.75*e-.0015; x = mx+w*t
        def patch(ob, a, b, off, xs=x):
            k = np.linspace(0, 1, 9)[:, None]; Z = b*(1-k)+a*k; Xs = np.broadcast_to(xs, Z.shape)
            setv(ob, [(p, s.fy(p, q)-off, q) for p, q in zip(Xs.ravel(), Z.ravel())])
        if o_ > .004:
            patch(s.mouth, up, lo, .003); T = np.minimum(.026*f['teeth'], (up-lo)*.55)*(e > .25); patch(s.teeth, up-.001, up-T-.0005, .006)
            tx = mx+w*.62*t; te = np.interp(tx, x, lo); hgt = o_*.42*np.sqrt(np.clip(1-t*t, 0, 1))*f['tongue']; patch(s.tong, np.minimum(te+hgt, np.interp(tx, x, up)-.002), te+.0, .0045, tx)
        for ob in (s.mouth, s.teeth, s.tong): ob.hide_render = o_ <= .004
        bx = np.concatenate([x, x[::-1][1:]]); bz = np.concatenate([up, lo[::-1][1:]]); P = np.array([(p, s.fy(p, q)-.004, q) for p, q in zip(bx, bz)])
        lr = s.o.get('lipr', .0085); setv(s.lip, tubev(P+[0, 0, 0], lr*np.interp(np.abs(np.concatenate([t, t[::-1][1:]])), [0, .8, 1], [1, .85, .6]), 10, .8, up=[0, -1, 0]))
        return s

    now = 0.      # horloge du film, réglée à chaque image
    def idle(s, p):
        """respiration et petits balancements permanents : personne n'est jamais totalement figé"""
        if not hasattr(s, 'ph'): Char.count = getattr(Char, 'count', 0)+1; s.ph = Char.count*1.9
        t, h = Char.now, s.ph; p = dict(p); br = math.sin(t*2.6+h); sw = math.sin(t*1.25+h*2)+.5*math.sin(t*2.1+h)
        p['hip'] = p['hip']+.004*br; p['lean'] = p['lean']+.010*br; p['side'] = p['side']+.012*sw; p['twist'] = p['twist']+.018*math.sin(t*1.05+h)
        a = p['head']; p['head'] = (a[0]+.018*math.sin(t*2.6+h-.7), a[1]+.022*sw, a[2]+.030*math.sin(t*.95+h))
        p['hands'] = tuple((q[0]+.004*sw, q[1]+.004*math.cos(t*1.7+h+i), q[2]+.007*math.sin(t*2.6+h-.5+i*.4)) for i, q in enumerate(p['hands'])) if p['hands'] is not None and all(q is not None for q in p['hands']) else p['hands']; return p
    def pose(s, **k):
        p = dict(POSE); p.update(k); s.p = p; p = s.idle(p); o = s.o; S = s.root; sq = p['squash']; K = o['k']
        S.location = p['pos']; S.rotation_euler = (p.get('pitch', 0), p.get('roll', 0), p['yaw']); S.scale = (K/math.sqrt(sq), K/math.sqrt(sq), K*sq)
        hz = .60+p['hip']; H = V(p.get('hipx', 0), p.get('hipy', 0), hz)
        rot = lambda t: R3(p['lean']*t, p['side']*t, p['twist']*t)
        q = s.t0-V(0, 0, .60); lv = np.clip(q[:, 2]/.45, 0, 1); n = 170; Q = np.empty_like(q)
        for i in range(n): a = slice(i*200, (i+1)*200); Q[a] = q[a]@rot(lv[i*200]).T
        setv(s.torso, Q+H); C = rot(1); tr = Matrix.Translation(H) @ Matrix(C).to_4x4() @ Matrix.Translation((0, 0, -.60)); s.chest.matrix_local = tr
        ch = lambda v: C@(V(*v)-V(0, 0, .60))+H
        # tête
        nb = ch((0, .0, 1.11)); up = C@V(0, 0, 1); hr = R3(*p['head']); nk = nb+up*.075+V(*p['hoff']); hc = nk+hr@V(0, -.03, .285*s.hk)
        s.head.matrix_local = Matrix.Translation(hc) @ Matrix(hr).to_4x4() @ Matrix.Scale(s.hk, 4)
        setv(s.neck, tubev(np.linspace(nb-up*.05, nk+hr@V(0, 0, .09), 8), np.linspace(.074, .068, 8), 24))
        # bras
        s.wrist = []
        for i, sg in enumerate((-1, 1)):
            A = ch((sg*.158, .0, 1.03)); T = p['hands'][i]; T = V(sg*.29, -.04, hz+.02) if T is None else V(*T)
            pole = p['elbow'][i]; pole = V(sg*.5, .9, -.3) if pole is None else V(*pole); E, W = ik(A, T, *s.ARM, pole)
            c = bez(A+(E-A)*.0, E, W, s.n); lin_ = np.vstack([np.linspace(A, E, s.n//2, endpoint=False), np.linspace(E, W, s.n-s.n//2)]); pth = .35*c+.65*lin_
            for _ in range(3): pth[1:-1] = (pth[:-2]+pth[1:-1]*2+pth[2:])/4
            setv(s.arms[i], tubev(pth, s.ra, 20)); d = unit(W-E); th = p['thumb'][i]; th = V(0, -1, .5) if th is None else V(*th)
            y = -unit(th-d*th.dot(d)); z = -d; xx = np.cross(y, z); M = np.stack([xx, y, z], 1)@R3(0, p['hbend'][i]*sg, p['hrot'][i])
            s.hands[i].matrix_local = Matrix.Translation(W) @ Matrix(M).to_4x4(); setv(s.hands[i], s._hand(sg, p['curl'][i], p['point'][i])*1.12); s.wrist.append((W, M))
        # jambes
        for i, sg in enumerate((-1, 1)):
            F = V(*p['feet'][i]); pit = p['fpitch'][i]; fy = p['fyaw'][i]; fr = R3(0, 0, fy)@R3(pit, 0, 0); s.feet[i].matrix_local = Matrix.Translation(F) @ Matrix(fr).to_4x4()
            A = H+V(sg*.088, 0, -.02); an = F+fr@V(0, .025, .085); kn = p['knee'][i]; kn = V(sg*.25, -1, .1) if kn is None else V(*kn); E, W = ik(A, an, *s.LEG, kn)
            pth = np.vstack([np.linspace(A, E, s.n//2, endpoint=False), np.linspace(E, an, s.n-s.n//2)])
            for _ in range(3): pth[1:-1] = (pth[:-2]+pth[1:-1]*2+pth[2:])/4
            setv(s.legs[i], tubev(pth, s.rl, 20))
            if s.short:
                Q = np.array([np.interp(np.linspace(0, .50, s.ns), np.linspace(0, 1, s.n), pth[:, j]) for j in range(3)]).T; setv(s.short[i], tubev(Q, s.rs, 32, 1.0))
        if not s.skirt:
            s.pelv.location = H+V(0, 0, -.005); s.pelv.rotation_euler = (p['lean']*.25, 0, 0)
            if o['outfit'] == 'tank': s.belt.location = H; s.belt.rotation_euler = (p['lean']*.3, 0, 0)
        else:
            q = s.sk0.copy(); t = np.linspace(0, 1, 26)[:, None]; mv = p.get('skirt', (0, 0)); q[..., 2] += (hz-.60)*(1-t); kn = p.get('sit', 0)
            q[..., 0] += H[0]*(1-t)+mv[0]*t**1.5; q[..., 1] += H[1]*(1-t)+mv[1]*t**1.5; setv(s.sk, q.reshape(-1, 3))
        return s

def dylan(): return Char(hairdo='beanie', tattoo=True, tag=True)
def mamie(): return Char(skin='#f0c0a0', skin2='#d98f74', iris='#4f86b8', hair='#e9e2f2', brow='#cfc6d8', top='#a779d6', bottom='#d94f7e', shoe='#ff9ec4', outfit='dress', hairdo='granny', k=.86,
    belly=.03, nose=(.055, .06, .045), nosec='#eda88c', sleeve=(.93, '#a779d6'), socks=False, glasses='#c22f4e', wrinkle=True, blush=.75, blushc='#ef7a78', pearl=True, jaw=.86, cheek=.03, eye=.92, lash=True, lip='#cf3f55', browr=.012, shoeS=1.1)
def boulanger(): return Char(skin='#eeb592', skin2='#cf7a5c', iris='#3f6b3a', hair='#7a3f1d', brow='#7a3f1d', top='#7fb0cf', bottom='#4a5a78', shoe='#2b2b33', outfit='apron', hairdo='toque', k=1.06, belly=.085,
    nose=(.066, .066, .055), nosec='#e8967a', sleeve=(.55, '#7fb0cf'), stache=True, blush=.7, jaw=.92, cheek=.03, browr=.02, eye=.92)
def recruteuse(): return Char(skin='#8a5638', skin2='#6a3a24', iris='#3b2112', hair='#2a1a3d', brow='#22130f', top='#2c4a8a', lapel='#223a70', bottom='#223a70', shoe='#15161c', outfit='suit', hairdo='bob', k=1.0,
    nose=(.043, .045, .038), sleeve=(.95, '#2c4a8a'), glasses='#ffb02e', lash=True, lip='#b8324a', lipr=.01, jaw=.76, browr=.012, blush=.3, pearl=True)
