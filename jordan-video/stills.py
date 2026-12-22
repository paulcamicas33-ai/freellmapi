import sys; sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from chars import *; import sets, hud
from PIL import Image

def s1():      # gros plan : Jordan, sortie de héros
    sets.street(); j = jordan(); j.pose(pos=(-2.95, -.6, .11), yaw=.18, lean=-.05, hands=((-.40, -.10, .66), (.27, -.30, 1.16)), thumb=((0, -1, .3), (0, -.2, 1)), curl=(.6, 1), point=(0, 2), elbow=(None, (.8, .2, -.5)), head=(-.04, .07, .1))
    area((-4.1, -2.6, 1.7), (-2.95, -.7, 1.35), .8, 16, '#ffd9b0'); j.face('smug', gaze=(.12, .02)); camera((-2.50, -2.45, 1.46), (-2.93, -.6, 1.30), 45, dof=1.56, fstop=5)
def s2():      # rue : vol du vélo, mamie sprinte derrière
    sets.street(); b = sets.Bike(); b.root.location = (-.35, -1.0, 0); b.root.rotation_euler = (0, 0, -.12); f = b.spin(.55); fw = lambda p: p
    j = jordan(); H = (0, .23, .33); j.root.parent = b.root
    j.pose(pos=(0, 0, 0), hipy=.20, hip=.36, lean=.42, hands=((-.25, -.085, 1.02), (.25, -.085, 1.02)), thumb=((1, -.3, 0), (-1, -.3, 0)), curl=(.95, .95), elbow=((-1, .3, -.3), (1, .3, -.3)), feet=[(x*.95, y+.05, z+.012) for x, y, z in f], fyaw=(0, 0), head=(.0, -.05, .28))
    j.face('choc', gaze=(.5, .05), mo=.1, mw=.085, teeth=1)
    m = mamie(); m.pose(pos=(.62, .55, .06), yaw=-.1, lean=.42, hands=((-.34, -.42, .98), (.44, -.30, 1.22)), curl=(.9, 1), thumb=((0, 0, 1), (0, 0, 1)), feet=((-.1, .32, .30), (.1, -.32, .04)), fpitch=(1.0, -.5), knee=((-.1, -1, -.2), (.1, -1, -.2)), head=(.05, .06, .1), skirt=(0, -.13), twist=.25)
    m.face('colere', mo=.095, mw=.1, gaze=(-.25, -.05))
    W = m.wrist[1]; e = empty(m.root); e.matrix_local = Matrix.Translation(W[0]) @ Matrix(W[1]).to_4x4(); w = mat('#8a4a24', .3, coat=.5); a = np.linspace(0, pi, 14); tube(np.vstack([[(0, -.52, -.07), (0, 0, -.07)], np.stack([0*a, .30+.07*np.sin(a)+.0, -.07-.07+.07*np.cos(a)], 1)]), .015, w, e)
    camera((-1.0, -4.9, 1.0), (.12, -.35, 1.22), 37, dof=4.1, fstop=2.8, roll=-.07)
def s3():      # boulangerie
    bpy.context.scene.view_settings.exposure = .3
    sets.bakery(); b = boulanger(); b.pose(pos=(.42, 1.22, .12), yaw=-.18, lean=.10, hands=((-.34, -.42, .86), (.26, -.40, 1.18)), curl=(.12, .1), thumb=((1, 0, 0), (0, -.2, 1)), hrot=(0, 0), elbow=((-1, .3, .2), (1, .3, -.3)), head=(.08, .06, -.22)); b.face('blase', gaze=(-.32, -.12), mo=.045, ms=-.01, mw=.055, brow=(.0, .04))
    j = jordan(); j.pose(pos=(-.47, -.45, 0), yaw=1.25, lean=.03, hands=((-.32, -.25, .80), (.33, -.28, .84)), curl=(.05, .05), thumb=((-1, -.4, 0), (1, -.4, 0)), head=(-.02, -.06, -.42), feet=((-.12, 0, 0), (.13, -.05, 0)))
    j.face('choc', gaze=(.32, .1), mo=.06, mw=.04, lid=(.95, .95), pupil=.8)
    camera((.85, -3.7, 1.5), (-.02, .55, 1.50), 35, dof=3.5, fstop=4)
def s4():      # entretien
    bpy.context.scene.view_settings.exposure = .25
    d = sets.office(); sets.chair((-.46, -.78, 0), 1.45, '#ffb02e'); sets.chair((.32, .82, 0), -.1, '#2b3a55', True)
    M = sets.M; box((.12, .02, .752), (.30, .22, .012), M('#fff9ee', rough=.6), d, .001, rot=(0, 0, .1)); box((.115, .03, .761), (.30, .22, .008), M('#fff', rough=.6), d, .001, rot=(0, 0, -.06)); text('CV', .07, M('#e4572e'), d, (.1, .08, .768), (0, 0, -.06), .001); [box((.12, .0-i*.028, .7665), (.2, .006, .001), M('#8a93a8'), d, 0, rot=(0, 0, -.06)) for i in range(4)]
    lp = empty(d, (.62, .08, .75), (0, 0, .5)); box((0, 0, .01), (.36, .25, .018), M('#c9d0d6', metal=.7, rough=.3), lp, .006); box((0, -.13, .13), (.36, .012, .24), M('#c9d0d6', metal=.7, rough=.3), lp, .006, rot=(.18, 0, 0)); ball((0, -.142, .14), (.025, .004, .025), M('#ff7a1a', emit=.3), lp)
    cyl((-.62, .16, .745), .045, .1, M('#e4572e', rough=.2, coat=1), d); torus((-.675, .16, .797), .028, .009, M('#e4572e', rough=.2, coat=1), d, (pi/2, 0, 0)); ball((-.62, .16, .835), (.038, .038, .004), M('#3a1f12', rough=.1), d)
    np_ = empty(d, (.18, -.27, .745)); poly([(-.2, 0), (.2, 0), (.18, .085), (-.18, .085)], .05, M('#2b2f3a', rough=.3), np_, .006); text('MME RIGIDE', .055, M('#ffd76a', rough=.4), np_, (0, -.03, .042), ext=.002)
    cyl((-.36, .2, .745), .04, .09, M('#5b86c9', rough=.3), d); [rod((-.36, .2, .76), (-.36+.03*math.cos(i*1.6), .2+.03*math.sin(i*1.6), .92), .005, M(['#ffc23a', '#e4322b', '#4c9a48', '#22252e'][i]), d) for i in range(4)]
    r = recruteuse(); r.pose(pos=(.32, .72, 0), hip=-.05, hipy=.02, yaw=-.22, lean=.06, hands=((-.20, -.42, .84), (.22, -.40, .85)), curl=(.35, .8), thumb=((.6, 0, 1), (-.4, 0, 1)), elbow=((-1, .2, -.4), (1, .2, -.4)), feet=((-.12, -.32, 0), (.12, -.32, 0)), head=(.06, 0, -.22)); r.face('doute', gaze=(-.25, -.02), mo=.03, mw=.045)
    W = r.wrist[1]; e = empty(r.root); e.matrix_local = Matrix.Translation(W[0]) @ Matrix(W[1]).to_4x4(); rod((-.02, -.10, -.02), (-.03, .06, -.13), .007, M('#ffc23a', rough=.3), e)
    j = jordan(); j.pose(pos=(-.46, -.78, 0), hip=-.10, hipy=.02, yaw=1.45, lean=-.12, hands=((-.25, -.36, .62), (.42, -.28, 1.18)), curl=(.3, .95), point=(0, 0), thumb=((1, -.2, 0), (0, 0, 1)), elbow=((-1, .2, 0), (1, .1, -.6)), feet=((-.17, -.40, 0), (.16, -.42, 0)), head=(-.06, .08, -.45)); j.face('smug', gaze=(.34, .05), mo=.05, ms=.045, mw=.1, ma=.02)
    area((-1.8, -3.0, 3.1), (-.1, 0, 1.1), 1.7, 105, '#ffe0b8'); area((2.4, -1.2, 2.6), (0, 0, 1), 1.2, 45, '#d4e4ff'); area((1.35, 2.0, 2.1), (.2, 0, 1), 1.3, 45, '#ffd9a0')
    camera((.50, -3.75, 1.5), (-.10, .05, 1.12), 35, dof=3.4, fstop=4)

def overlay(n, im):
    im = im.convert('RGBA').resize((1080, 1920), Image.LANCZOS)
    if n == 1: hud.title(im)
    if n == 2: hud.hud(im, dignity=.8); hud.subtitle(im, 'MON VÉLO, VOYOU !', who='MAMIE, 90 ANS', hi=('VÉLO',), size=92)
    if n == 3: hud.hud(im, dignity=.6); hud.subtitle(im, 'Pour acheter du pain,\nil faut un salaire.', who='LE BOULANGER', hi=('salaire',))
    if n == 4: hud.hud(im, dignity=.6); hud.subtitle(im, 'Je cours vite.', who='JORDAN', hi=('vite',), size=104)
    return im.convert('RGB')

if __name__ == '__main__':
    n, w, spp, out, th = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]), sys.argv[4], int(sys.argv[5])
    reset(); setup(w, w*16//9, spp); bpy.context.scene.render.threads_mode = 'FIXED'; bpy.context.scene.render.threads = th
    import time; t = time.time(); [s1, s2, s3, s4][n-1](); t1 = time.time(); render(f'{out}/r{n}.png'); print(n, 'build %.1f render %.1f' % (t1-t, time.time()-t1)); overlay(n, Image.open(f'{out}/r{n}.png')).save(f'{out}/s{n}.png')
