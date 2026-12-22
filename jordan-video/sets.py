"""Décors : rue, boulangerie, bureau, vélo de mamie."""
from kit import *
RNG = np.random.default_rng(7)
def M(c, **k): return mat(c, **k)

def croissant(p, loc, rot=0, s=1):
    a = np.linspace(-2.1, 2.1, 40); r = .032*np.cos(a/2.1*pi/2)**.7*(1+.13*np.abs(np.sin(a*4.2)))+.003
    return tube(np.stack([.06*np.sin(a), -.06*np.cos(a), 0*a+.025], 1), r, M('#c8701f', rough=.35, noise=('#e9a94f', 30, .7), coat=.4), p, 14, loc=loc, rot=(0, 0, rot), scale=s)

def baguette(p=None, L=.62, r=.036, **k):
    n, m = 120, 28; t = np.linspace(-1, 1, n); a = np.arange(m)/m*2*pi; R = r*np.sqrt(np.clip(1-np.abs(t)**5, 0, 1))+.0005; vs = []; sl = []; fl = []
    for ti, ri in zip(t, R):
        ph = ti*L/2/.095+.9*np.sin(a)*np.sign(1); d = np.abs((ph % 1)-.5)*2; up = np.clip(np.cos(a), 0, 1)
        g = np.clip((d-.55)/.25, 0, 1)*np.clip((up-.45)/.25, 0, 1)*(abs(ti) < .9)
        rr = ri*(1+.10*(g > .2)*(1-g)-.13*g+.03*np.sin(ti*9+a)); vs.append(np.stack([np.full(m, ti*L/2), rr*np.sin(a), rr*np.cos(a)*.9], 1)); sl.append(g)
    return mesh(np.vstack(vs), gridf(n, m, True, True), M('#b8651f', rough=.5, noise=('#dc9440', 18, .8), bump=.25, bscale=70, mask={'soft_cut': '#f6dca6'}), p, attrs={'soft_cut': np.vstack(sl)*.9}, **k)

def boule(p, loc, r=.1):
    n, m = 40, 60; v = spherev(n, m); x, y, z = v.T; g = np.maximum(np.exp(-(x/.09)**2), np.exp(-(y/.09)**2))*(z > .35)*(np.hypot(x, y) < .7)
    return mesh(v*(1-.07*g[:, None])*[1, 1, .68], gridf(n, m), M('#a85a1e', rough=.6, noise=('#d99a55', 9, .8), bump=.3, bscale=50, mask={'soft_cut': '#fbe9c6'}), p, attrs={'soft_cut': g*.85}, loc=loc, scale=r)

def plant(p, loc, s=1, pot='#d9653b', n=16, col='#3f8f4a'):
    e = empty(p, loc, scale=s); cyl((0, 0, 0), .1, .2, M(pot, rough=.6), e, r2=.13); ball((0, 0, .19), (.118, .118, .02), M('#3b2a20', rough=1), e, n=8, k=20)
    for i in range(n):
        a = i*2.4; h = RNG.uniform(.3, .55); o = RNG.uniform(.12, .28); t = np.linspace(0, 1, 12); P = bez((0, 0, .18), (o*.2*math.cos(a), o*.2*math.sin(a), .2+h), (o*1.2*math.cos(a), o*1.2*math.sin(a), .16+h*.85), 12)
        tube(P, .035*np.sin(np.clip(t, .02, .99)*pi)**.8+.002, M(col, rough=.45, noise=('#7cc25a', 6, .6)), e, 8, flat=.18, up=(math.cos(a), math.sin(a), .3))
    return e

def tree(p, loc, s=1):
    e = empty(p, loc, scale=s); tube(spline([(0, 0, 0), (.03, 0, .8), (-.02, .02, 1.7), (.02, 0, 2.3)], 14), np.linspace(.1, .06, 14), M('#7a5539', bump=.5, bscale=18, rough=.9), e)
    u = spherev(24, 32); vs = []; fs = []; b = 0
    for i in range(26):
        d = RNG.normal(size=3); d /= np.linalg.norm(d); r = RNG.uniform(.32, .55); w = u*r*(1+.06*np.sin(u[:, :1]*17+i)*np.sin(u[:, 1:2]*15)*np.sin(u[:, 2:]*16)); vs.append(w+d*[.62, .62, .5]+[0, 0, 2.75]); fs += [tuple(k+b for k in f) for f in gridf(24, 32)]; b += len(u)
    mesh(np.vstack(vs), fs, M('#5fa346', rough=.8, noise=('#a8cf52', 3, .8), bump=.9, bscale=14), e)
    torus((0, 0, .02), .33, .03, M('#4a4f58', rough=.5), e, scale=(1, 1, .6)); cyl((0, 0, 0), .31, .015, M('#6b4a34', rough=1), e)

# ------------------------------------------------------------------ RUE (axe Y ; chaussée |x|<2)
_w = {}
def window(p, x, z, frame, shut, w=.62, h=1.05, flowers=False, balcony=False):
    e = empty(p, (x, 0, z)); f = M(frame, rough=.5)
    box((0, .01, h/2), (w+.16, .1, h+.16), M('#fff3df', rough=.7), e, .015); box((0, -.03, h/2), (w, .06, h), M('#4d6f8c', rough=.08, coat=1), e, .005)
    for a in (-1, 1): box((a*w/4, -.065, h/2), (.03, .03, h), f, e, .006) if 0 else None
    for q in (0, -w/2+.02, w/2-.02): box((q, -.065, h/2), (.045, .04, h), f, e, .008)
    for q in (.02, h*.62, h-.02): box((0, -.065, q), (w, .04, .045), f, e, .008)
    for a in (-1, 1): 
        c = M(['#ffe9c9', '#f7d6d0', '#fff6e6'][int(RNG.integers(3))], rough=.9); poly([(a*w*.46, .06), (a*w*.2, .06), (a*w*.1, h*.55), (a*w*.04, h-.05), (a*w*.46, h-.05)][::a], .008, c, e, loc=(0, -.058, 0)) if RNG.random() < .7 else None
    if shut:
        for a in (-1, 1):
            s = empty(e, (a*(w/2+.09+w*.24), -.06, h/2), (0, 0, a*.12)); sm = M(shut, rough=.6); box((0, 0, 0), (w*.48, .035, h+.05), sm, s, .01)
            for i in range(9): box((0, -.022, -h*.42+i*h*.105), (w*.38, .02, .05), sm, s, .008, rot=(.5, 0, 0), seg=1)
    box((0, -.09, -.06), (w+.26, .2, .06), M('#fff3df', rough=.7), e, .015)
    if flowers:
        box((0, -.2, .02), (w, .16, .14), M('#b5522e', rough=.7), e, .02)
        for i in range(16): ball((RNG.uniform(-w*.46, w*.46), -.2+RNG.uniform(-.08, .06), .13+RNG.uniform(0, .08)), RNG.uniform(.035, .055), M(['#e8364f', '#ff7fa8', '#ffd23f', '#4c9a48', '#4c9a48'][i % 5], rough=.8), e, n=8, k=10)
    if balcony:
        k = M('#2b2f3a', rough=.4); box((0, -.24, -.07), (w+.5, .46, .06), M('#fff3df'), e, .015); W = (w+.46)/2
        for z_ in (.05, .5): tube([(-W, -.02, z_), (-W, -.44, z_), (W, -.44, z_), (W, -.02, z_)], .014, k, e, 8)
        for i in range(12): rod((-W+2*W*i/11, -.44, 0), (-W+2*W*i/11, -.44, .5), .009, k, e, 6)

def house(p, x, w, floors, col, shut='#4f9d8f', roof='#5b6b80', door='#c8452f', shop=False, H=1.65, frame='#ffffff', hero=False):
    e = empty(p, (x, 0, 0)); h0 = 2.9; tot = h0+floors*H; wall = M(col, rough=.85, noise=('#ffffff', 1.3, .12), bump=.12, bscale=26)
    if hero:      # vraie ouverture pour la porte animée
        a, b_ = -w/2, -w/2+.95
        box(((a+b_-.5)/2, 1.5, 1.1), (b_-.5-a, 3, 2.2), wall, e, 0); box(((b_+.5+w/2)/2, 1.5, 1.1), (w/2-b_-.5, 3, 2.2), wall, e, 0); box((0, 1.5, (tot+2.2)/2), (w-.01, 3, tot-2.2), wall, e, 0); box((b_, 2.9, 1.1), (1.2, .1, 2.2), M('#e0a060', rough=.9, emit=.15), e, 0)
    else: box((0, 1.5, tot/2), (w-.01, 3, tot), wall, e, .02)
    e.name = 'house'; rf = []; tr = M('#fff3df', rough=.7)
    box((0, -.03, h0-.08), (w, .14, .12), tr, e, .02); box((0, -.08, tot+.02), (w+.04, .3, .16), tr, e, .03)
    for a in (-1, 1):
        for i in range(int(tot/.36)): box((a*(w/2-.1), -.01, .2+i*.36), (.2 if i % 2 else .3, .05, .3), tr, e, .015, seg=1)
    if hero: box((.95/2+.29, -.02, .2), (w-1.53, .08, .4), M('#b7a893', rough=.9, bump=.2), e, .015)
    elif not shop: box((0, -.02, .2), (w, .08, .4), M('#b7a893', rough=.9, bump=.2), e, .015)
    n = max(2, int(w/1.45)); b = RNG.random() < .5
    for f in range(floors):
        for i in range(n): window(e, (i-(n-1)/2)*w/n, h0+.32+f*H, frame, None if b and f == 0 else shut, flowers=RNG.random() < .45 and not (b and f == 0), balcony=b and f == 0)
    rm = M(roof, rough=.6, bump=.1); ro = poly([(-w/2, 0), (w/2, 0), (w/2-.25, 1.1), (-w/2+.25, 1.1)], 2.6, rm, e, loc=(0, 1.4, tot+.1), rot=(-.0, 0, 0))
    for i in range(n): 
        d = empty(e, ((i-(n-1)/2)*w/n, .02, tot+.12)); box((0, .1, .42), (.62, .5, .84), tr, d, .02); box((0, -.16, .42), (.42, .03, .58), M('#4d6f8c', rough=.08, coat=1), d, .01); poly([(-.4, .84), (.4, .84), (0, 1.12)], .62, rm, d, loc=(0, .1, 0))
    for a in (-.3, .3): 
        box((a*w, 1.4, tot+1.5), (.4, .4, .9), M('#b8674a', bump=.3), e, .02); [cyl((a*w+q, 1.4, tot+1.95), .06, .22, M('#c8553a'), e) for q in (-.1, .1)]
    if shop: ro.name = 'toit'; return e
    dx = -w/2+.95; dm = M(door, rough=.35, coat=.3)
    dr = empty(e, (dx, 0, 0)); 0
    if hero:
        for a in (-1, 1): box((a*.54, -.03, 1.1), (.1, .14, 2.3), tr, dr, .015)
        box((0, -.03, 2.25), (1.18, .14, .1), tr, dr, .015); lf = empty(dr, (-.48, -.09, 0)); lf.name = 'porte'; box((0, -.2, .05), (1.3, .5, .1), M('#cfc2ae', bump=.2), dr, .02); dr = empty(lf, (.48, .09, 0))
    else: box((0, -.02, 1.15), (1.16, .12, 2.3), tr, dr, .02)
    box((0, -.05, 1.08+.03*hero), (.95 if hero else .92, .07, 2.12), dm, dr, .012)
    for a in (-1, 1):
        for z, hh in ((.5, .6), (1.4, .85)): box((a*.215, -.105, z), (.3, .03, hh), dm, dr, .012)
    ball((.36, -.15, 1.0), .035, M('#ffc23a', metal=1, rough=.2), dr); 0 if hero else box((0, -.2, .05), (1.3, .5, .1), M('#cfc2ae', bump=.2), dr, .02)
    if not hero: box((.78, -.04, 1.65), (.17, .03, .13), M('#2b5fb0', rough=.3), dr, .01); text(str(int(RNG.integers(2, 60))), .1, M('#fff'), dr, (.78, -.06, 1.65), ext=.002) if not hero else None
    for i in range(n-1): window(e, dx+1.35+i*1.25, .95, frame, shut, flowers=RNG.random() < .7) if dx+1.35+i*1.25+.55 < w/2 else None
    return e

def bakery_front(p, x, w=4.4):
    e = house(p, x, w, 2, '#ffd98f', shut='#d9573b', roof='#4e6079', shop=True); wd = M('#b8391f', rough=.35, coat=.4); cr = M('#fff3df', rough=.5); au = M('#ffc23a', rough=.3, metal=.6)
    box((0, -.07, 1.35), (w-.1, .16, 2.7), wd, e, .02); box((-.75, -.12, 1.35), (2.5, .12, 1.75), M('#ffdf9e', rough=.6, emit=.55), e, .01)
    for q in (-2.0, -.75, .5): box((q, -.2, 1.35), (.07, .06, 1.8), wd, e, .012)
    for z in (.47, 2.23): box((-.75, -.2, z), (2.57, .1, .09), wd, e, .012)
    box((-.75, -.3, .55), (2.4, .3, .05), M('#8a5a34'), e, .01)
    for i in range(7): baguette(e, .8, .05, loc=(-1.75+i*.12, -.26, .98), rot=(0, -1.35, .3))
    for i in range(4): boule(e, (-.55+i*.24, -.3, .65), .12); croissant(e, (-.5+i*.24, -.3, 1.12), .4*i, 1.4)
    box((-.2, -.3, 1.08), (1.1, .24, .025), M('#8a5a34'), e, .008)
    box((1.3, -.1, 1.15), (1.1, .14, 2.3), wd, e, .02); box((1.3, -.18, 1.35), (.74, .05, 1.5), M('#ffdf9e', rough=.15, emit=.35, coat=1), e, .01); rod((.98, -.27, .95), (.98, -.27, 1.5), .02, au, e)
    box((0, -.2, 2.62), (w-.05, .2, .52), M('#a02f18', rough=.35, coat=.4), e, .03); text('BOULANGERIE', .42, M('#ffd76a', rough=.3, metal=.3), e, (0, -.33, 2.61), ext=.02)
    n = 14; W = (w-.3)/n
    for i in range(n):      # store rayé
        x_ = -w/2+.15+W*(i+.5); m_ = M('#fff6e4' if i % 2 else '#ff6a3a', rough=.8); P = [(-.12, 2.34), (-.6, 2.17), (-1.0, 1.92), (-1.0, 1.76)]
        a = np.linspace(-1, 1, 7); vs = [(x_+t*W/2, y, z-(.05*(1-t*t) if j == 3 else 0)) for j, (y, z) in enumerate(P) for t in a]; o = mesh(vs, gridf(4, 7, False), m_, e, smooth=False); s = o.modifiers.new('s', 'SOLIDIFY'); s.thickness = .012
    s = empty(e, (w/2-.2, -.55, 3.35)); rod((0, .5, .3), (0, -.3, .3), .018, M('#2b2f3a'), s); cyl((0, -.02, 0), .27, .06, M('#ffd76a', rough=.4), s, rot=(0, pi/2, 0)); 
    for a in (.035, .095): pass
    c = croissant(s, (-.0, 0, 0), 0, 2.2); c.rotation_euler = (0, -pi/2, 0); c.location = (-.03, 0, 0)
    ch = empty(e, (.3, -1.25, 0), (0, 0, .15)); 
    for a in (-1, 1): box((0, a*.16, .42), (.52, .03, .84), M('#8a5a34'), ch, .01, rot=(a*.2, 0, 0))
    box((0, -.185, .44), (.44, .012, .66), M('#26332e', rough=.9), ch, .005, rot=(-.2, 0, 0)); text('BAGUETTE\n1,20 €', .105, M('#fff6e4', rough=.9), ch, (0, -.2, .48), (pi/2-.2, 0, 0), .002)
    return e

def lamp(p, loc, side=1):
    e = empty(p, loc); k = M('#2b3a40', rough=.4); lathe([.12, .12, .07, .045, .035, .035, .05, .03], [0, .12, .2, .4, .5, 2.9, 2.95, 3.0], k, e, 16)
    lathe([.05, .12, .15, .15], [3.0, 3.05, 3.4, 3.42], M('#fff0c9', rough=.2, emit=.6), e, 6); lathe([.19, .15, .05, .02, .03, .001], [3.4, 3.5, 3.6, 3.66, 3.7, 3.74], k, e, 6)

def car(p, loc, rot, col='#4fb3bf'):
    e = empty(p, loc, (0, 0, rot)); b = M(col, rough=.2, coat=1); g = M('#33475a', rough=.05, coat=1); cr = M('#e9eef0', rough=.15, metal=1)
    ball((0, 0, .52), (.72, 1.55, .3), b, e, .45, .4); ball((0, .12, .92), (.6, .92, .42), b, e, .5, .5); ball((0, .12, .94), (.612, .8, .3), g, e, .4, .5); ball((0, .1, .94), (.52, .94, .29), g, e, .4, .45)
    for a in (-1, 1):
        for y in (-.95, .98):
            cyl((a*.6-.09, y, .29), .29, .18, M('#1d1f25', rough=.8), e, rot=(0, pi/2, 0)); ball((a*.71, y, .29), (.03, .15, .15), cr, e)
        ball((a*.46, -1.5, .56), (.13, .06, .13), M('#fff6d9', rough=.05, emit=.4), e); ball((a*.5, 1.5, .56), (.1, .05, .09), M('#d92c2c', rough=.1), e)
    for y in (-1.53, 1.53): ball((0, y, .36), (.68, .08, .06), cr, e, .5, .4)
    box((0, -1.62, .37), (.4, .02, .1), M('#fff'), e, .005); text('PA-1N-33', .08, M('#1a1a1a'), e, (0, -1.632, .37), ext=.001)

def street(sz=.42, tree1=True):
    world('#5fa8f0', '#ffe6c4', .75); sun((.82, 0, sz), 4.3, '#ffdfae', .1)
    box((0, 16, -.05), (4.4, 60, .1), M('#8d8791', rough=.95, noise=('#a39a9e', 2, .7), bump=.35, bscale=70), None, 0)
    for i in range(16): box((0, -9+i*3.2, .003), (.12, 1.5, .008), M('#fff3df', rough=.8), None, 0)
    for i in range(8): box((-1.75+i*.5, 6.2, .004), (.28, 2.2, .008), M('#fff9ee', rough=.8), None, 0)
    for s in (-1, 1):
        box((s*2.12, 16, .06), (.16, 60, .14), M('#d9d0c4', rough=.8, bump=.2), None, .02); box((s*3.4, 16, .05), (2.45, 60, .12), M('#e2c9a4', rough=.9, noise=('#cbb08d', 1.2, .6)), None, 0)
        q = M('#c9ad88', rough=1)
        for i in range(1, 5): box((s*(2.2+i*.48), 10, .112), (.014, 40, .004), q, None, 0)
        for i in range(60): box((s*3.4, -9+i*.6, .112), (2.4, .014, .004), q, None, 0)
    L = empty(None, (-4.6, 0, .11), (0, 0, pi/2)); R = empty(None, (4.6, 0, .11), (0, 0, -pi/2))
    y = -8.4
    for w, f, c, s, d in ((4.4, 2, '#f7b48a', '#4f9d8f', '#2f6f8f'), (4.2, 2, '#fff0cf', '#5b86c9', '#d9573b'), (4.6, 3, '#f59a83', '#fff3df', '#3f7f5f'), (3.6, 2, '#bfe0d0', '#e0704f', '#8a4a9a'), (4.4, 3, '#ffd37a', '#4f9d8f', '#2f6f8f'), (4, 2, '#f7b7b7', '#5b86c9', '#d9573b'), (5, 3, '#fff0cf', '#e0704f', '#3f7f5f')): house(L, y+w/2, w, f, c, s, door=d, hero=(-4.1 < y < -3.9)); y += w
    y = 8.4      # rotation -90° : x local = -Y monde
    for w, f, c, s, d in ((4, 2, '#cfe3f2', '#e0704f', '#d9573b'), (4.2, 3, '#ffc9a0', '#4f9d8f', '#8a4a9a'), (4.4, 0, 'B', '', ''), (4.2, 3, '#d9c7ee', '#fff3df', '#2f6f8f'), (4.4, 2, '#fff0cf', '#4f9d8f', '#d9573b'), (4.2, 3, '#f59a83', '#5b86c9', '#3f7f5f'), (5, 2, '#bfe0d0', '#e0704f', '#8a4a9a')):
        bakery_front(R, y-w/2) if c == 'B' else house(R, y-w/2, w, f, c, s, door=d); y -= w
    for i, y in enumerate((-3, 3.4, 10, 17)): lamp(None, (-2.5, y if y > 0 else -6.5, .1)); (tree(None, (2.65, y+4.4, .1), .95) if tree1 or i else None); tree(None, (-2.65, y+3.1, .1), .85)
    lamp(None, (2.55, 4.6, .1)); lamp(None, (2.55, 13, .1)); car(None, (1.45, 11.5, 0), 0); car(None, (-1.45, 14.5, 0), pi, '#e8b23a')
    # fond : église et collines
    c = empty(None, (0, 34, 0)); st = M('#ffe3bd', rough=.9); box((0, 0, 3), (5, 5, 6), st, c, .05); poly([(-2.9, 6), (2.9, 6), (0, 8.6)], 5.2, M('#c8674a'), c); box((0, -2.6, 5), (1.9, 1.9, 10), st, c, .05); lathe([1.45, .001], [10, 13.6], M('#5b6b80'), c, 4, rot=(0, 0, pi/4), loc=(0, -2.6, 0))
    cyl((0, -3.52, 8.3), .62, .1, M('#fff'), c, rot=(pi/2, 0, 0)); rod((0, -3.66, 8.3), (0, -3.66, 8.75), .04, M('#222'), c); rod((0, -3.66, 8.3), (.3, -3.66, 8.2), .04, M('#222'), c); ball((0, -3.4, 1.2), (.6, .3, 1.5), M('#7a4a2c'), c)
    for x, r in ((-14, 11), (12, 13), (2, 9)): ball((x, 60, -4), (r*1.4, 6, r), M('#9cc48a', rough=1, noise=('#7fb27a', .3, .8)), None)
    for i in range(9):
        cl = empty(None, (-24+i*6.3, 70, 19+5*math.sin(i*2.3))); 
        for k in range(5): ball((k*1.6-3, 0, .5*math.sin(k*2+i)), (1.9, 1, 1.05-.2*abs(k-2)), M('#ffffff', rough=1, emit=.25), cl, n=16, k=20)
    bin_ = empty(None, (2.6, -.6, .11)); cyl((0, 0, 0), .19, .62, M('#3f8f5f', rough=.4), bin_, r2=.22); torus((0, 0, .63), .21, .025, M('#2b6b45', rough=.4), bin_)
    b = empty(None, (-2.75, 2.2, .11), (0, 0, pi/2))
    for i in range(4): box((0, -.18+i*.12, .45), (1.4, .09, .035), M('#a8683a', bump=.2), b, .01)
    for i in range(3): box((0, .27, .6+i*.13), (1.4, .03, .09), M('#a8683a', bump=.2), b, .01)
    for a in (-.6, .6): tube([(a, -.2, 0), (a, -.18, .42), (a, .2, .42), (a, .3, .95)], .022, M('#2b3a40'), b)

# ------------------------------------------------------------------ VÉLO (roule vers -Y)
class Bike:
    def __init__(s, col='#ff8fb8'):
        e = s.root = empty(); c = M(col, rough=.2, coat=1); k = M('#eef2f3', rough=.15, metal=1); t = M('#f3e6cf', rough=.7); s.w = []
        for y in (-.52, .5):
            w = empty(e, (0, y, .33), (0, 0, 0)); s.w.append(w); torus((0, 0, 0), .305, .026, t, w, (0, pi/2, 0), 64, 14); torus((0, 0, 0), .278, .012, k, w, (0, pi/2, 0), 64, 10); cyl((-.04, 0, 0), .025, .08, k, w, rot=(0, pi/2, 0), seg=16)
            for i in range(16): a = i*pi/8; rod((.012*(-1)**i, 0, 0), (0, .275*math.cos(a), .275*math.sin(a)), .0028, k, w, 5)
            a = np.linspace(.15, pi-.1, 24) if y < 0 else np.linspace(.0, pi-.35, 24); tube(np.stack([0*a, y+.35*np.cos(a), .33+.35*np.sin(a)], 1), .035, c, e, 10, flat=.25)
        B = (0, .06, .28); P = lambda a, b, r=.02: rod(a, b, r, c, e)
        P(B, (0, .2, .78), .022); tube(spline([(0, -.36, .74), (0, -.2, .45), B], 16), .024, c, e); tube(spline([(0, -.37, .66), (0, -.16, .37), B], 16), .02, c, e)
        for a in (-.05, .05): P((a, .5, .33), (0, .17, .66), .012); P((a, .5, .33), (a*.3, .06, .28), .012); tube([(a*.9, -.40, .70), (a, -.45, .5), (a, -.52, .33)], .015, c, e)
        P((0, -.41, .62), (0, -.35, .86), .024); rod((0, -.35, .86), (0, -.33, .98), .014, k, e)
        tube(spline([(-.25, -.10, .98), (-.24, -.22, 1.02), (-.1, -.33, 1.0), (.1, -.33, 1.0), (.24, -.22, 1.02), (.25, -.10, .98)], 40), .013, k, e)
        for a in (-1, 1): rod((a*.25, -.18, 1.005), (a*.25, -.06, .965), .02, M('#8a5a34', rough=.6), e)
        rod((0, .2, .76), (0, .215, .86), .014, k, e); ball((0, .23, .88), (.1, .15, .045), M('#8a5a34', rough=.45), e, .8, .8); ball((0, .12, .885), (.045, .13, .03), M('#8a5a34', rough=.45), e)
        ball((.0, -.45, .8), (.045, .055, .045), k, e); ball((0, -.487, .8), (.036, .022, .036), M('#fff3c0', emit=.6), e); ball((.12, -.32, 1.035), .032, k, e)
        # panier en osier
        b = empty(e, (0, -.58, .80)); wm = M('#c9944f', rough=.8, bump=.5, bscale=60)
        for i in range(7): q = .115+.006*i; torus((0, 0, i*.032), 1, .055, wm, b, n=40, k=8, scale=(q*1.25, q, .2))
        cyl((0, 0, -.005), .115, .012, wm, b).scale = (1.2, 1, 1)
        for i in range(24): a = i*pi/12; rod((.143*math.cos(a), .115*math.sin(a), 0), (.19*math.cos(a), .152*math.sin(a), .2), .006, wm, b, 6)
        s.basket = b
        for i, (x, y, cc) in enumerate(((-.09, .02, '#ff5a7a'), (.0, -.05, '#ffd23f'), (.1, .03, '#ffffff'), (.03, .08, '#a779d6'), (-.03, .0, '#ff9a3a'))):
            for j in range(6): a = j*pi/3; ball((x+.028*math.cos(a), y+.028*math.sin(a), .24+.02*(i % 2)), (.02, .02, .011), M(cc, rough=.7), b, n=8, k=10)
            ball((x, y, .248+.02*(i % 2)), .016, M('#ffb02e'), b, n=8, k=10); ball((x*.8, y, .17), (.06, .05, .05), M('#4c9a48', bump=.8), b, n=10, k=12)
        s.crank = empty(e, B); cyl((.03, 0, 0), .075, .012, k, s.crank, rot=(0, pi/2, 0)); s.ped = []
        for a in (-1, 1): rod((a*.055, 0, 0), (a*.06, 0, -a*.14), .011, k, s.crank); q = empty(s.crank, (a*.11, 0, -a*.14)); box((0, 0, 0), (.1, .08, .022), M('#22252e'), q, .006); s.ped.append(q)
    def spin(s, d):
        for w in s.w: w.rotation_euler = (d/.33, 0, 0)
        th = d/.33*.5; s.crank.rotation_euler = (th, 0, 0); out = []
        for i, a in enumerate((-1, 1)): s.ped[i].rotation_euler = (-th, 0, 0); z, y = -a*.14*math.cos(th), a*.14*math.sin(th); out.append(((a*.11, .06+y, .28+z)))
        return out

# ------------------------------------------------------------------ BOULANGERIE
def bakery():
    world('#fff1e0', '#ffe8cc', .4); wood = M('#b87840', rough=.5, noise=('#8f5426', 4, .7), bump=.12, bscale=12); wd2 = M('#8a5028', rough=.5, noise=('#a8683a', 5, .7)); br = M('#ffc23a', metal=1, rough=.25)
    fl = [M('#f0dcc0', rough=.35, coat=.2), M('#c9653f', rough=.35, coat=.2)]
    for i in range(-6, 7):
        for j in range(-9, 6): box((i*.5, j*.5, -.02), (.49, .49, .04), fl[(i+j) % 2], None, .006, seg=1)
    box((0, 2.75, 1.8), (6.4, .1, 3.6), M('#ffecc8', rough=.85, bump=.1, bscale=20)); [box((s*3.15, -1, 1.8), (.1, 7.6, 3.6), M('#ffe0b8', rough=.85)) for s in (-1, 1)]; box((0, -.8, 3.6), (6.4, 7.6, .1), M('#fff0d6', rough=.9))
    tl = [M('#fff6e6', rough=.12, coat=1), M('#f7e8cf', rough=.12, coat=1)]
    for i in range(26):
        for j in range(5): box((-3+i*.24+(.12 if j % 2 else 0), 2.68, .1+j*.24), (.23, .03, .23), tl[(i*7+j*3) % 2], None, .008, seg=1)
    # étagères et pains
    sh = empty(None, (0, 2.48, 0))
    for z in (1.42, 1.92, 2.42): box((0, 0, z), (4.6, .42, .045), wood, sh, .01)
    for x in (-2.3, -.78, .78, 2.3): box((x, .02, 1.95), (.06, .4, 1.3), wood, sh, .01)
    box((0, 0, 2.68), (4.8, .5, .1), wd2, sh, .02)
    b0 = baguette(sh, .62, .046, loc=(9, 9, 9)); bo = boule(sh, (9, 9, 9), .12); cr = croissant(sh, (9, 9, 9), 0, 1.3)
    for k in range(3):       # paniers de baguettes debout
        x = -1.9+k*.4; lathe([.13, .17, .175, .165, .125], [0, .26, .27, .26, .01], M('#c9944f', rough=.8, bump=.6, bscale=50), sh, 24, loc=(x, 0, 1.45))
        for i in range(6): a = i*pi/3; dup(b0, loc=(x+.07*math.cos(a), .07*math.sin(a), 1.72), rot=(.12*math.sin(a)*-1, -pi/2+.14*math.cos(a), RNG.uniform(0, 3)), scale=(.62, 1, 1))
    for i in range(5): dup(bo, loc=(-.55+i*.275, -.02, 1.52), rot=(0, 0, i))
    for i in range(3): dup(bo, loc=(-.4+i*.29, -.02, 1.67), rot=(0, 0, i+.5), scale=.105)
    for i in range(4):
        for j in range(3): dup(b0, loc=(1.52, -.12+i*.09+(j % 2)*.04, 1.49+j*.075), rot=(RNG.uniform(0, 3)*0, 0, RNG.uniform(-.03, .03)))
    for z, x0 in ((1.945, -2.1), (1.945, 1.0)):
        for i in range(5):
            for j in range(2): dup(cr, loc=(x0+i*.25, -.1+j*.17, z), rot=(0, 0, RNG.uniform(-.4, .4)))
    for i in range(4): dup(b0, loc=(0, -.13+i*.09, 2.0), rot=(0, 0, RNG.uniform(-.04, .04))); dup(b0, loc=(.02, -.09+i*.08, 2.07), rot=(0, 0, .03)) if i < 3 else None
    for x, c in ((-1.9, '#d9573b'), (-1.6, '#5b86c9'), (-1.3, '#ffc23a'), (1.2, '#4f9d8f'), (1.5, '#d9573b'), (1.85, '#ffc23a')): cyl((x, 0, 2.445), .09, .17, M(c, rough=.3, coat=.5), sh); cyl((x, 0, 2.61), .08, .03, wd2, sh)
    # ardoise
    bd = empty(None, (0, 2.62, 3.08)); box((0, 0, 0), (3.5, .06, .66), wd2, bd, .015); box((0, -.03, 0), (3.36, .02, .53), M('#24332d', rough=.95), bd, 0); text('AU BON PAIN QUOTIDIEN' if 0 else 'LA MIE DOREE'.replace('OREE', 'ORÉE'), .24, M('#ffe7b8', rough=.9), bd, (0, -.045, .08), ext=.002); text('BAGUETTE 1,20 €   ·   CRÉDIT : NON', .115, M('#ffffff', rough=.9), bd, (0, -.045, -.15), ext=.002)
    # comptoir vitrine
    c = empty(None, (0, .55, 0)); box((0, 0, .42), (4.4, .75, .84), wood, c, .02); box((0, 0, .88), (4.5, .85, .06), M('#fff1dc', rough=.15, coat=.6, noise=('#e6cfae', 3, .5)), c, .015); box((0, -.02, .05), (4.42, .8, .1), wd2, c, .01)
    for i in range(8): box((-1.92+i*.55, -.385, .45), (.47, .03, .6), M('#c98a4e', rough=.45, noise=('#a8683a', 5, .6)), c, .012)
    gl = M('#eaf6ff', rough=.02, alpha=.14, coat=1); v = empty(c, (-1.25, -.05, .91))
    box((0, 0, .02), (1.75, .6, .03), M('#fff6e6'), v, .005); box((0, 0, .42), (1.8, .62, .025), M('#fff6e6', rough=.2), v, .008); box((0, -.3, .21), (1.78, .012, .4), gl, v, 0); [rod((s*.88, y, 0), (s*.88, y, .42), .014, br, v) for s in (-1, 1) for y in (-.29, .29)]
    for i in range(6): dup(cr, v, (-.72+i*.2, -.13, .035), (0, 0, .2), 1.35); dup(cr, v, (-.72+i*.2, .08, .035), (0, 0, -.1), 1.35)
    for i in range(3): 
        t = empty(v, (.55+.0*i, -.14+i*.16, .035)); 
    for i in range(4): x, y = .5+.2*(i % 2), -.12+.22*(i//2); cyl((x, y, .035), .075, .05, M('#d99a4e', rough=.5), v, r2=.09); [ball((x+.045*math.cos(a), y+.045*math.sin(a), .1), .027, M('#d9213c', rough=.12, coat=1), v, n=10, k=12) for a in np.arange(6)*pi/3]; ball((x, y, .11), .03, M('#fff', rough=.6), v, n=8, k=10)
    # caisse
    k = empty(c, (1.15, .02, .91)); m = M('#d9573b', rough=.3, coat=.6); box((0, 0, .06), (.46, .4, .12), m, k, .02); box((0, .06, .2), (.42, .24, .2), m, k, .03, rot=(-.35, 0, 0)); box((0, .12, .4), (.3, .06, .14), m, k, .02); box((0, .085, .4), (.25, .01, .09), M('#12332a', rough=.1, emit=0), k, 0); box((0, .155, .4), (.25, .01, .09), M('#12332a'), k, 0); text('1,20', .08, M('#7dffb0', emit=2), k, (0, .078, .4), ext=.001)
    for i in range(12): box((-.12+(i % 4)*.08, -.045-.0*i+(i//4)*.055, .25+(i//4)*.022), (.055, .035, .03), M('#fff6e6', rough=.3), k, .008, rot=(-.35, 0, 0))
    cyl((.6, -.15, .91), .055, .1, M('#7fb0cf', rough=.2, coat=1), c); 
    for i in range(5): rod((.6, -.15, .95), (.6+.05*math.cos(i*1.3), -.15+.05*math.sin(i*1.3), 1.14), .006, M('#ffc23a'), c)
    for x in (-1.75, 1.75):      # suspensions
        rod((x, .2, 2.55), (x, .2, 3.6), .008, M('#22252e'), None); lathe([.03, .06, .2, .21, .2, .05], [.2, .19, .0, -.01, .005, .17], M('#d9573b', rough=.3, coat=.5), None, 32, loc=(x, .2, 2.4)); ball((x, .2, 2.42), .06, M('#fff0c9', emit=6), None); area((x, .2, 2.36), (x, .2, 0), .28, 24, '#ffe9cc')
    for s in (-1, 1): plant(None, (s*2.7, .6, 0), 1.5)
    area((-2.6, -3.6, 2.9), (0, 1, 1.0), 1.8, 135, '#fff1de'); area((2.6, -2.6, 2.0), (0, .5, 1.1), 1.6, 60, '#cfe0ff')

# ------------------------------------------------------------------ BUREAU
def office():
    world('#ffe9cf', '#ffe2bd', .4); wal = M('#8fc0b5', rough=.9, bump=.08, bscale=30); wh = M('#fff6e6', rough=.6)
    for i in range(-7, 8): box((i*.42, 0, -.02), (.41, 9, .04), M(['#b8834e', '#a97442', '#c49160'][i % 3], rough=.4, noise=('#8f5a2e', 3, .5), coat=.2), None, .005, seg=1)
    box((0, 2.3, 1.7), (6, .1, 3.4), wal); [box((s*2.75, -1, 1.7), (.1, 6.6, 3.4), M('#a5cfc4', rough=.9)) for s in (-1, 1)]; box((0, -1, 3.4), (6, 6.8, .1), wh)
    box((0, 2.22, .5), (6, .05, 1.0), M('#e9d6b4', rough=.6), None, .01); box((0, 2.19, 1.02), (6, .07, .06), wh, None, .015); box((0, 2.19, .07), (6, .07, .14), wh, None, .015)
    for i in range(12): box((-2.6+i*.48, 2.185, .55), (.02, .02, .84), wh, None, .005)
    # fenêtre + stores
    w = empty(None, (1.35, 2.22, 1.95)); box((0, 0, 0), (1.7, .1, 1.5), wh, w, .02); box((0, -.04, 0), (1.52, .04, 1.32), M('#bfe4ff', emit=1.1), w, 0)
    for i in range(5): box((-.6+i*.3, -.062, -.45+.12*(i % 2)), (.24, .01, .5+.24*(i % 3)), M('#ffd9b0', emit=.8), w, 0)
    for i in range(15): box((0, -.13, .62-i*.062), (1.5, .07, .008), M('#fff3df', rough=.5), w, .002, rot=(.5, 0, 0), seg=1)
    for s in (-.5, .5): rod((s, -.13, .66), (s, -.13, -.28), .004, wh, w)
    # affiches
    def poster(x, z, W, H, bg, t, st, tc='#fff6e6', rz=0):
        p = empty(None, (x, 2.23, z), (0, rz, 0)); box((0, 0, 0), (W, .04, H), M('#3a2a22', rough=.4), p, .01); box((0, -.022, 0), (W-.07, .01, H-.07), M(bg, rough=.5), p, 0); text(t, st, M(tc, rough=.6), p, (0, -.03, -H*.27), ext=.002, gap=.9); return p
    p = poster(-1.45, 2.05, 1.05, 1.3, '#2c4a8a', 'SOURIEZ,\nC\'EST\nOBLIGATOIRE', .125); ball((0, -.03, .3), (.24, .02, .24), M('#ffd23f', rough=.5), p); [ball((s*.085, -.05, .36), (.025, .01, .045), M('#22252e'), p, n=8, k=12) for s in (-1, 1)]; a = np.linspace(pi+.3, 2*pi-.3, 16); tube(np.stack([.14*np.cos(a), 0*a-.052, .29+.11*np.sin(a)], 1), .013, M('#22252e'), p, 8)
    p = poster(-.35, 2.3, .72, .72, '#e8743b', 'EMPLOYÉ\nDU MOIS', .1, rz=.06); text('?', .34, M('#fff6e6'), p, (0, -.03, .13), ext=.003)
    cyl((-.35, 2.24, 1.55), .2, .05, M('#22252e'), None, rot=(pi/2, 0, 0)); cyl((-.35, 2.2, 1.55), .175, .012, M('#fff6e6'), None, rot=(pi/2, 0, 0)); rod((-.35, 2.18, 1.55), (-.35, 2.18, 1.68), .009, M('#22252e'), None); rod((-.35, 2.18, 1.55), (-.26, 2.18, 1.5), .012, M('#22252e'), None)
    # classeur, plante, fontaine
    f = empty(None, (-2.25, 1.85, 0)); [box((0, 0, .26+i*.42), (.6, .6, .4), M('#7f95a8', rough=.35, coat=.2), f, .015) for i in range(3)]; [box((0, -.32, .32+i*.42), (.2, .03, .035), M('#e9eef0', metal=1, rough=.2), f, .008) for i in range(3)]
    for i in range(6): box((-.12, 0, 1.31+i*.045), (.32, .24, .04), M(['#e4572e', '#fff6e6', '#ffc23a', '#5b86c9'][i % 4]), f, .004, rot=(0, 0, RNG.uniform(-.25, .25)))
    plant(f, (.16, .05, 1.28), .8, '#ffc23a', 12); plant(None, (2.25, 1.75, 0), 2.0, '#fff1dc', 20)
    wf = empty(None, (.35, 1.95, 0)); box((0, 0, .5), (.34, .34, 1.0), wh, wf, .03); lathe([.05, .06, .15, .16, .155, .16, .16, .1, .001], [1.0, 1.05, 1.12, 1.25, 1.3, 1.35, 1.5, 1.55, 1.56], M('#8fd0ff', rough=.05, alpha=.55, coat=1), wf, 32); [box((s*.06, -.18, .82), (.035, .03, .05), M(c), wf, .006) for s, c in ((-1, '#3b82d9'), (1, '#d9213c'))]
    # tapis, bureau
    cyl((0, -.35, .0), 1.75, .015, M('#d9653b', rough=1, bump=.5, bscale=90), None); cyl((0, -.35, .004), 1.5, .015, M('#f3dcb4', rough=1, bump=.5, bscale=90), None)
    d = empty(None, (0, 0, 0)); wd = M('#a8683a', rough=.35, noise=('#84491f', 4, .7), coat=.3); box((0, 0, .72), (1.7, .72, .05), wd, d, .015); box((0, .1, .4), (1.5, .03, .55), wd, d, .008)
    for s in (-1, 1): box((s*.72, 0, .35), (.18, .62, .7), wd, d, .015)
    return d

def chair(loc, rot, col='#e4572e', big=False):
    e = empty(None, loc, (0, 0, rot)); c = M(col, rough=.8, bump=.2, bscale=90); k = M('#2b2f3a', rough=.3, metal=.6); ball((0, 0, .43), (.26, .25, .055), c, e, .5, .5); b = ball((0, .25, .82 if big else .74), (.26 if big else .23, .055, .36 if big else .22), c, e, .5, .5, rot=(-.1, 0, 0)); rod((0, .22, .43), (0, .26, .65), .02, k, e)
    if big:
        cyl((0, 0, .1), .03, .3, k, e)
        for i in range(5): a = i*2*pi/5; rod((0, 0, .1), (.27*math.cos(a), .27*math.sin(a), .06), .02, k, e); ball((.27*math.cos(a), .27*math.sin(a), .03), .03, k, e, n=8, k=10)
    else:
        for x in (-.2, .2):
            for y in (-.19, .19): rod((x, y, .42), (x*1.15, y*1.15, 0), .016, k, e)
    return e
