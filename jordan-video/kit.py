"""Outils de base Blender : matières, maillages numpy, tubes, objets arrondis."""
import bpy, math, os
import numpy as np
from mathutils import Vector, Matrix, Euler
HERE = os.path.dirname(os.path.abspath(__file__))
pi = math.pi
V = lambda *a: np.array(a, float)

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _mats.clear(); _fonts.clear()

def lin(h):
    if not isinstance(h, str): return tuple(h) + (1,)
    h = h.lstrip('#'); h = ''.join(x*2 for x in h) if len(h) == 3 else h; c = [int(h[i:i+2], 16)/255 for i in (0, 2, 4)]
    return tuple(x/12.92 if x < .04045 else ((x+.055)/1.055)**2.4 for x in c) + (1,)

_mats = {}
def mat(col, rough=.55, sss=0, metal=0, emit=0, noise=None, bump=0, bscale=60, coat=0, alpha=1, trans=0, mask=None, sheen=0, blend=None):
    """noise=(couleur2, échelle, quantité) ; mask={attribut: couleur} colore selon un attribut de sommet."""
    key = repr((col, rough, sss, metal, emit, noise, bump, bscale, coat, alpha, trans, mask, sheen))
    if key in _mats: return _mats[key]
    m = bpy.data.materials.new('m'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = lin(col); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal; b.inputs['Coat Weight'].default_value = coat
    b.inputs['Sheen Weight'].default_value = sheen; b.inputs['Transmission Weight'].default_value = trans
    b.inputs['Alpha'].default_value = alpha
    if sss:
        b.inputs['Subsurface Weight'].default_value = sss; b.inputs['Subsurface Radius'].default_value = (1, .35, .2)
        b.inputs['Subsurface Scale'].default_value = .03
    if emit:
        b.inputs['Emission Color'].default_value = lin(col); b.inputs['Emission Strength'].default_value = emit
    out = None
    def mix(fac, a, colb):
        n = nt.nodes.new('ShaderNodeMix'); n.data_type = 'RGBA'
        nt.links.new(fac, n.inputs[0])
        if a is None: n.inputs[6].default_value = lin(col)
        else: nt.links.new(a, n.inputs[6])
        n.inputs[7].default_value = lin(colb); return n.outputs[2]
    if noise or bump:
        tc = nt.nodes.new('ShaderNodeTexCoord')
    if noise:
        n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = noise[1]; n.inputs['Detail'].default_value = 3
        nt.links.new(tc.outputs['Object'], n.inputs['Vector'])
        r = nt.nodes.new('ShaderNodeMapRange'); r.inputs[1].default_value = .35; r.inputs[2].default_value = .7; r.inputs[4].default_value = noise[2]
        nt.links.new(n.outputs[0], r.inputs[0]); out = mix(r.outputs[0], None, noise[0])
    for a, c in (mask or {}).items():
        at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = a
        r = nt.nodes.new('ShaderNodeMapRange')
        if a.startswith('soft'): r.inputs[1].default_value = 0; r.inputs[2].default_value = 1
        else: r.inputs[1].default_value = .44; r.inputs[2].default_value = .56
        nt.links.new(at.outputs['Fac'], r.inputs[0]); out = mix(r.outputs[0], out, c)
    if out: nt.links.new(out, b.inputs['Base Color'])
    if bump:
        n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = bscale; n.inputs['Detail'].default_value = 2
        nt.links.new(tc.outputs['Object'], n.inputs['Vector'])
        bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = .02
        nt.links.new(n.outputs[0], bp.inputs['Height']); nt.links.new(bp.outputs[0], b.inputs['Normal'])
    _mats[key] = m; return m

def link(ob, parent=None, loc=None, rot=None, scale=None):
    bpy.context.scene.collection.objects.link(ob)
    if parent: ob.parent = parent
    if loc is not None: ob.location = loc
    if rot is not None: ob.rotation_euler = rot
    if scale is not None: ob.scale = scale if hasattr(scale, '__len__') else (scale,)*3
    return ob

def empty(parent=None, loc=(0, 0, 0), rot=(0, 0, 0), scale=1): return link(bpy.data.objects.new('e', None), parent, loc, rot, scale)

def mesh(verts, faces, m, parent=None, smooth=True, attrs=None, **kw):
    me = bpy.data.meshes.new('g'); me.from_pydata(np.asarray(verts).tolist(), [], faces); me.materials.append(m)
    if smooth: me.shade_smooth()
    for k, a in (attrs or {}).items():
        me.attributes.new(k, 'FLOAT', 'POINT').data.foreach_set('value', np.asarray(a, np.float32).ravel())
    return link(bpy.data.objects.new('g', me), parent, **kw)

def setv(ob, verts):
    ob.data.vertices.foreach_set('co', np.asarray(verts, np.float32).ravel()); ob.data.update()

_gf = {}
def gridf(n, m, wrap=True, caps=False):
    k = (n, m, wrap, caps)
    if k not in _gf:
        f = [(i*m+j, i*m+(j+1) % m, (i+1)*m+(j+1) % m, (i+1)*m+j) for i in range(n-1) for j in range(m if wrap else m-1)]
        if caps: f += [tuple(range(m))[::-1], tuple((n-1)*m+j for j in range(m))]
        _gf[k] = f
    return _gf[k]

def tubev(path, rad, m=16, flat=1.0, up=None):
    """Sommets d'un tube le long de path (n,3), rayon rad (n) ; flat écrase selon la 2e direction."""
    P = np.asarray(path, float); n = len(P); r = np.broadcast_to(rad, n)
    T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None] + 1e-9
    u = np.array(up if up is not None else ([0, -1, 0] if abs(T[0][1]) < .8 else [0, 0, 1]), float)
    a = np.linspace(0, 2*pi, m, endpoint=False); out = np.empty((n, m, 3))
    for i in range(n):
        u = u - T[i]*u.dot(T[i]); u /= np.linalg.norm(u) + 1e-9; w = np.cross(T[i], u)
        out[i] = P[i] + r[i]*(np.cos(a)[:, None]*w + flat*np.sin(a)[:, None]*u)
    return out.reshape(-1, 3)

def capr(n, r0, r1, l, k=None):
    """profil de rayon avec bouts arrondis, l = longueur"""
    s = np.linspace(0, l, n); r = np.linspace(r0, r1, n)
    e = np.sqrt(np.clip(1-(1-np.clip(s/r0, 0, 1))**2, 0, 1)); e2 = np.sqrt(np.clip(1-(1-np.clip((l-s)/r1, 0, 1))**2, 0, 1))
    return np.maximum(r*e*e2, .0004)

def tube(path, rad, m, parent=None, seg=12, cap=True, flat=1, up=None, **kw):
    P = np.asarray(path, float)
    return mesh(tubev(P, rad, seg, flat, up), gridf(len(P), seg, True, cap), m, parent, **kw)

def rod(a, b, r, m, parent=None, seg=12):
    return tube([a, b], r, m, parent, seg)

def bez(a, b, c, n=20):
    t = np.linspace(0, 1, n)[:, None]; return (1-t)**2*np.array(a) + 2*t*(1-t)*np.array(b) + t*t*np.array(c)

def spline(pts, n=30):
    """Catmull-Rom"""
    p = np.array(pts, float); p = np.vstack([2*p[0]-p[1], p, 2*p[-1]-p[-2]]); out = []
    for s in np.linspace(0, len(p)-3-1e-6, n):
        i = int(s); t = s-i; a, b, c, d = p[i:i+4]
        out.append(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    return np.array(out)

def spherev(n=32, m=48, e1=1.0, e2=1.0):
    """super-ellipsoïde unité ; e<1 = plus carré"""
    ph = np.linspace(-pi/2, pi/2, n)[:, None]; th = np.linspace(0, 2*pi, m, endpoint=False)[None]
    pw = lambda x, e: np.sign(x)*np.abs(x)**e
    c = pw(np.cos(ph), e1)
    return np.stack([c*pw(np.cos(th), e2), c*pw(np.sin(th), e2), np.broadcast_to(pw(np.sin(ph), e1), (n, m))], -1).reshape(-1, 3)

def ball(loc, r, m, parent=None, e1=1, e2=1, n=24, k=32, rot=None, **kw):
    return mesh(spherev(n, k, e1, e2), gridf(n, k), m, parent, loc=loc, scale=r, rot=rot, **kw)

def box(loc, size, m, parent=None, bevel=.02, rot=None, seg=3):
    x, y, z = [s/2 for s in size]
    vs = [(sx*x, sy*y, sz*z) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    ob = mesh(vs, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], m, parent, loc=loc, rot=rot, smooth=bevel > 0)
    if bevel:
        b = ob.modifiers.new('b', 'BEVEL'); b.width = min(bevel, min(size)*.49); b.segments = seg; b.harden_normals = True
    return ob

def cyl(loc, r, h, m, parent=None, r2=None, rot=None, seg=40, bev=.01):
    r2 = r if r2 is None else r2; bev = min(bev, h*.4, r*.4)
    z = [0, 0, bev*.3, bev, h-bev, h-bev*.3, h, h]; R = [0.0005, r-bev, r-bev*.3, r, r2, r2-bev*.3, max(r2-bev, .0005), .0005]
    return lathe(R, z, m, parent, seg, loc=loc, rot=rot)

def lathe(R, Z, m, parent=None, seg=40, attrs=None, **kw):
    a = np.linspace(0, 2*pi, seg, endpoint=False)
    vs = [(r*math.cos(t), r*math.sin(t), z) for r, z in zip(R, Z) for t in a]
    return mesh(vs, gridf(len(R), seg), m, parent, attrs=attrs, **kw)

def torus(loc, R, r, m, parent=None, rot=None, n=48, k=12, arc=2*pi, scale=None):
    full = arc > 6.28; a = np.linspace(0, arc, n, endpoint=not full); b = np.linspace(0, 2*pi, k, endpoint=False)
    vs = [((R+r*math.cos(t))*math.cos(s), (R+r*math.cos(t))*math.sin(s), r*math.sin(t)) for s in a for t in b]
    f = gridf(n, k) + ([((n-1)*k+j, (n-1)*k+(j+1) % k, (j+1) % k, j) for j in range(k)] if full else [])
    return mesh(vs, f, m, parent, loc=loc, rot=rot, scale=scale)

def poly(pts, depth, m, parent=None, bevel=.0, **kw):
    """polygone (x,z) extrudé selon y"""
    n = len(pts); vs = [(x, -depth/2, z) for x, z in pts] + [(x, depth/2, z) for x, z in pts]
    f = [tuple(range(n)), tuple(range(2*n-1, n-1, -1))] + [(i, n+i, n+(i+1) % n, (i+1) % n) for i in range(n)]
    ob = mesh(vs, f, m, parent, smooth=False, **kw)
    if bevel: b = ob.modifiers.new('b', 'BEVEL'); b.width = bevel; b.segments = 3
    return ob

def dup(ob, parent=None, loc=None, rot=None, scale=None):
    o = ob.copy(); return link(o, parent or ob.parent, loc, rot, scale)

_fonts = {}
def text(s, size, m, parent=None, loc=(0, 0, 0), rot=(pi/2, 0, 0), ext=.01, font='LilitaOne.ttf', align='CENTER', gap=1.0):
    if font not in _fonts: _fonts[font] = bpy.data.fonts.load(f'{HERE}/fonts/{font}')
    c = bpy.data.curves.new('t', 'FONT'); c.body = s; c.size = size; c.font = _fonts[font]; c.extrude = ext
    c.align_x = align; c.align_y = 'CENTER'; c.space_line = gap; c.materials.append(m)
    return link(bpy.data.objects.new('t', c), parent, loc, rot)

def aim(ob, target, roll=0):
    d = Vector(target) - ob.location; q = d.to_track_quat('-Z', 'Y')
    ob.rotation_euler = (q.to_matrix() @ Matrix.Rotation(roll, 3, 'Z')).to_euler()

def camera(loc, target, lens=35, dof=None, fstop=2.0, roll=0):
    s = bpy.context.scene
    if not s.camera: s.camera = link(bpy.data.objects.new('cam', bpy.data.cameras.new('cam')))
    c = s.camera; c.location = loc; c.data.sensor_fit = 'VERTICAL'; c.data.sensor_height = 36; c.data.lens = lens; c.data.clip_start = .02
    aim(c, target, roll); c.data.dof.use_dof = dof is not None
    if dof is not None: c.data.dof.focus_distance = dof; c.data.dof.aperture_fstop = fstop
    return c

def sun(rot, energy, col, angle=.12):
    l = bpy.data.lights.new('s', 'SUN'); l.energy = energy; l.color = lin(col)[:3]; l.angle = angle
    return link(bpy.data.objects.new('s', l), rot=rot)

def area(loc, target, size, energy, col='#ffffff'):
    l = bpy.data.lights.new('a', 'AREA'); l.energy = energy; l.color = lin(col)[:3]; l.size = size; l.shape = 'DISK'
    o = link(bpy.data.objects.new('a', l), loc=loc); aim(o, target); return o

def world(top, horizon, strength=1.0):
    w = bpy.data.worlds.new('w'); bpy.context.scene.world = w; w.use_nodes = True; nt = w.node_tree; bg = nt.nodes['Background']
    tc = nt.nodes.new('ShaderNodeTexCoord'); sp = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Generated'], sp.inputs[0])
    r = nt.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].color = lin(horizon); r.color_ramp.elements[1].color = lin(top)
    r.color_ramp.elements[0].position = .02; r.color_ramp.elements[1].position = .5
    nt.links.new(sp.outputs[2], r.inputs[0]); nt.links.new(r.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = strength

def setup(w, h, samples=24, exposure=0):
    s = bpy.context.scene; r = s.render; r.engine = 'CYCLES'; r.resolution_x = w; r.resolution_y = h; r.resolution_percentage = 100
    c = s.cycles; c.samples = samples; c.use_adaptive_sampling = True; c.adaptive_threshold = .05; c.use_denoising = True
    c.denoiser = 'OPENIMAGEDENOISE'; c.max_bounces = 5; c.diffuse_bounces = 2; c.glossy_bounces = 2; c.transmission_bounces = 4
    c.transparent_max_bounces = 6; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 4
    r.use_persistent_data = True; s.cycles.use_light_tree = False; r.image_settings.file_format = 'PNG'
    s.view_settings.view_transform = 'Khronos PBR Neutral'; s.view_settings.exposure = exposure

def render(path): bpy.context.scene.render.filepath = path; bpy.ops.render.render(write_still=True)

def fuse(keep=()):
    """fusionne tous les objets fixes présents en un seul maillage (gros gain de temps par image) ; keep = racines à laisser mobiles"""
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); held = set()
    for k in keep: held |= {k.name}|{c.name for c in k.children_recursive}
    A = dict(v=[], f=[], ls=[], n=[], mi=[]); mats = []; nv = nl = 0; gone = []
    for o in list(bpy.context.scene.objects):
        if o.type not in ('MESH', 'FONT') or o.name in held or o.hide_render: continue
        m = o.data.materials[0] if o.data.materials else None
        if m is None: continue
        nd = m.node_tree.nodes; sc = o.matrix_world.to_scale(); unit_ = max(abs(x-1) for x in sc) < .02
        if any(n.type == 'ATTRIBUTE' for n in nd) or (not unit_ and any(n.type == 'TEX_COORD' for n in nd)): continue
        ev = o.evaluated_get(dg); me = ev.to_mesh(); n = len(me.vertices); l = len(me.loops); p = len(me.polygons)
        if not p: ev.to_mesh_clear(); continue
        co = np.empty(n*3, np.float32); me.vertices.foreach_get('co', co); li = np.empty(l, np.int32); me.loops.foreach_get('vertex_index', li); ls = np.empty(p, np.int32); me.polygons.foreach_get('loop_start', ls); no = np.empty(l*3, np.float32); me.corner_normals.foreach_get('vector', no)
        W = np.array(o.matrix_world); R = np.linalg.inv(W[:3, :3]).T; no = no.reshape(-1, 3)@R.T; no /= np.linalg.norm(no, axis=1)[:, None]+1e-12
        if m not in mats: mats.append(m)
        A['v'].append(co.reshape(-1, 3)@W[:3, :3].T+W[:3, 3]); A['f'].append(li+nv); A['ls'].append(ls+nl); A['n'].append(no); A['mi'].append(np.full(p, mats.index(m), np.int32)); nv += n; nl += l; ev.to_mesh_clear(); gone.append(o)
    me = bpy.data.meshes.new('fixe'); v, f, ls, no, mi = (np.concatenate(A[k]) for k in ('v', 'f', 'ls', 'n', 'mi')); me.vertices.add(nv); me.vertices.foreach_set('co', v.astype(np.float32).ravel()); me.loops.add(nl); me.loops.foreach_set('vertex_index', f); me.polygons.add(len(ls)); me.polygons.foreach_set('loop_start', ls)
    for m in mats: me.materials.append(m)
    me.polygons.foreach_set('material_index', mi); me.update(calc_edges=True); me.polygons.foreach_set('use_smooth', np.ones(len(ls), bool)); me.normals_split_custom_set(no); link(bpy.data.objects.new('fixe', me))
    for o in gone:
        if o.children: o.hide_render = True
        else: bpy.data.objects.remove(o)
