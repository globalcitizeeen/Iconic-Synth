"""Model D hard-surface model for Taller Model D.

Run headless:
  /Applications/Blender.app/Contents/MacOS/Blender --factory-startup -b --python blender/model_d.py -- <out_dir> [--render]

Geometry is authored in centimetres using the web viewer's axes (x right, y up, z toward the
viewer) and converted to Blender axes with B(). A root empty scales everything to metres, so
the exported GLB has real-world size. Each customizable part carries a `zone` custom property
(exported as glTF extras -> three.js userData.zone) and a material named zone_<key>.

Structure follows the original instrument: an open wooden tray (sloped side cheeks, front
board, low back wall, floor), a sloped name board behind the keys, a left-hand controller
block, and a hinged aluminium wedge module carrying the control panel with a wooden top trim.
"""
import bpy, bmesh, math, json, sys, os, struct, base64

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT_DIR = os.path.abspath(ARGS[0]) if ARGS and not ARGS[0].startswith('--') else os.getcwd()
RENDER = '--render' in ARGS

# ---------------------------------------------------------------- reset
for ob in list(bpy.data.objects): bpy.data.objects.remove(ob, do_unlink=True)
for coll in (bpy.data.meshes, bpy.data.materials, bpy.data.cameras, bpy.data.lights):
    for d in list(coll): coll.remove(d)
scene = bpy.context.scene
COL = scene.collection

def B(x, y, z):
    """web-viewer coords (cm) -> Blender coords"""
    return (x, -z, y)

# ---------------------------------------------------------------- materials
def lin(c):
    c = c / 255
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

def hexlin(h):
    return tuple(lin(int(h[i:i + 2], 16)) for i in (1, 3, 5))

def material(name, color, rough=.5, metal=0., alpha=1., coat=0., emit=0.):
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    bsdf = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    def s(k, v):
        if bsdf and k in bsdf.inputs:
            try: bsdf.inputs[k].default_value = v
            except Exception: pass
    rgb = hexlin(color)
    s('Base Color', (*rgb, 1)); s('Roughness', rough); s('Metallic', metal); s('Alpha', alpha); s('Coat Weight', coat)
    if emit:
        s('Emission Color', (*rgb, 1)); s('Emission Strength', emit)
    m.diffuse_color = (*rgb, alpha)
    m.roughness = rough
    m.metallic = metal
    if alpha < 1:
        for attr, val in (('surface_render_method', 'BLENDED'), ('blend_method', 'BLEND')):
            try: setattr(m, attr, val); break
            except Exception: pass
    return m

WALNUT = '#7a4a2b'
M = {
    'cheeks': material('zone_cheeks', WALNUT, .5, coat=.25),
    'rail': material('zone_rail', WALNUT, .5, coat=.25),
    'body': material('zone_body', WALNUT, .5, coat=.25),
    'nameboard': material('zone_nameboard', WALNUT, .5, coat=.25),
    'trim': material('zone_trim', WALNUT, .5, coat=.25),
    'panelCase': material('zone_panelCase', '#c4c5c3', .35, metal=.85),
    'panel': material('zone_panel', '#2b2d31', .75),
    'legend': material('zone_legend', '#ebe8e0', .6, alpha=0.),
    'knob': material('zone_knob', '#141414', .4, coat=.4),
    'cap': material('zone_cap', '#cfd0d0', .3, metal=1.),
    'pointer': material('zone_pointer', '#f2efe6', .5),
    'rockerA': material('zone_rockerA', '#4b8fbf', .4, coat=.3),
    'rockerB': material('zone_rockerB', '#e5532c', .4, coat=.3),
    'wheels': material('zone_wheels', '#e6e0cf', .45),
    'lamp': material('zone_lamp', '#ff3b1f', .2, emit=2.),
    'white_key': material('fixed_white_key', '#f1ece0', .32, coat=.4),
    'black_key': material('fixed_black_key', '#121212', .3, coat=.7),
    'felt': material('fixed_felt', '#0c0c0c', 1.),
    'felt_red': material('fixed_felt_red', '#5a1a17', 1.),
    'dark': material('fixed_dark', '#0b0b0b', .6),
    'interior': material('fixed_interior', '#151311', .8),
    'metal': material('fixed_metal', '#c9c9c9', .28, metal=1.),
    'label': material('fixed_label', '#dcdad3', .55),
    'cream': material('fixed_cream', '#e6e0cf', .4, coat=.3),
    'badge': material('fixed_badge', '#101010', .35, metal=.2),
    'decal': material('decal_name', '#000000', .7, alpha=0.),
    'fuse_red': material('fixed_fuse_red', '#b3241d', .45, coat=.3),
    'fuse_grey': material('fixed_fuse_grey', '#8b8d90', .5, coat=.2),
    'plate_blue': material('fixed_plate_blue', '#22409a', .4, metal=.3),
    'rocker_black': material('fixed_rocker_black', '#141414', .3, coat=.7),
    'jewel': material('fixed_jewel', '#3d0b08', .15, coat=.8),
}

# ---------------------------------------------------------------- object helpers
def link(ob, parent=None, zone=None):
    COL.objects.link(ob)
    if parent is not None: ob.parent = parent
    if zone: ob['zone'] = zone
    return ob

def bm_object(name, bm, mat, parent=None, zone=None):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    me.materials.append(mat)
    return link(bpy.data.objects.new(name, me), parent, zone)

def box_uv(ob, grain='x'):
    """World-unit box projection (1 UV unit = 1 cm). Grain runs along x or z (depth)."""
    me = ob.data
    bm = bmesh.new(); bm.from_mesh(me)
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.z), abs(n.y)  # web axes
        for l in f.loops:
            X, Y, Z = l.vert.co.x, l.vert.co.z, -l.vert.co.y
            if ay >= ax and ay >= az:
                u, v = (X, Z) if grain == 'x' else (Z, X)
            elif ax >= az:
                u, v = (Z, Y)
            else:
                u, v = (X, Y)
            l[uv].uv = (u, v)
    bm.to_mesh(me); bm.free()

def finalize(ob, width=0., segs=3, grain='x', angle=30, smooth=True):
    if width > 0:
        md = ob.modifiers.new('Bevel', 'BEVEL')
        md.width = width; md.segments = segs
        md.limit_method = 'ANGLE'; md.angle_limit = math.radians(angle)
        try: md.harden_normals = True
        except Exception: pass
        dg = bpy.context.evaluated_depsgraph_get()
        ev = ob.evaluated_get(dg)
        me2 = bpy.data.meshes.new_from_object(ev, preserve_all_data_layers=True, depsgraph=dg)
        old = ob.data
        ob.modifiers.clear(); ob.data = me2
        bpy.data.meshes.remove(old)
    if smooth:
        for p in ob.data.polygons: p.use_smooth = True
    box_uv(ob, grain)
    return ob

def _prism(a_pts, b_pts, bm):
    a = [bm.verts.new(B(*p)) for p in a_pts]
    b = [bm.verts.new(B(*p)) for p in b_pts]
    fs = [bm.faces.new(a), bm.faces.new(b)]
    n = len(a)
    for i in range(n):
        j = (i + 1) % n
        fs.append(bm.faces.new((a[i], a[j], b[j], b[i])))
    bmesh.ops.recalc_face_normals(bm, faces=fs)
    return bm

def prism_xz(pts, y0, y1, bm=None):
    """Footprint in web (x, z), extruded along y."""
    return _prism([(x, y0, z) for x, z in pts], [(x, y1, z) for x, z in pts], bm or bmesh.new())

def prism_zy(pts, x0, x1, bm=None):
    """Profile in web (z, y), extruded along x."""
    return _prism([(x0, y, z) for z, y in pts], [(x1, y, z) for z, y in pts], bm or bmesh.new())

def box(x0, x1, y0, y1, z0, z1, bm=None):
    return prism_xz([(x0, z0), (x1, z0), (x1, z1), (x0, z1)], y0, y1, bm)

def solid(name, bm, mat, parent=None, zone=None, bevel=0., segs=3, grain='x', angle=30, smooth=True):
    return finalize(bm_object(name, bm, mat, parent, zone), bevel, segs, grain, angle, smooth)

class Geo:
    """Vertex/face accumulator for parametric parts (knobs, wheels, jacks). Every part is a closed solid whose faces
    share their vertices, so the normals all point outward (single-sided materials never show a part's inside)."""
    def __init__(self): self.v, self.f, self.s, self.uv = [], [], [], {}
    def _add(self, verts, faces, smooth, T):
        base = len(self.v)
        self.v += [T(p) for p in verts]
        self._faces(base, faces, smooth)
        return base
    def _faces(self, base, faces, smooth):
        self.f += [tuple(i + base for i in fc) for fc in faces]
        self.s += [smooth] * len(faces)
    def _prism(self, T, a, b, smooth_sides):
        n = len(a)
        base = self._add(a + b, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], smooth_sides, T)
        self._faces(base, [tuple(range(n)), tuple(range(n, 2 * n))], False)
    def cyl(self, T, r0, r1, y0, y1, seg=48, ribs=0, amp=0., smooth=True, sx=1., sz=1., oz=0.):
        R = (lambda r, t: r * (1 + amp * math.cos(ribs * t))) if ribs else (lambda r, t: r)
        ring = lambda r, y: [(R(r, t) * math.cos(t) * sx, y, R(r, t) * math.sin(t) * sz + oz) for t in (2 * math.pi * i / seg for i in range(seg))]
        self._prism(T, ring(r0, y0), ring(r1, y1), smooth)
    def box(self, T, x0, x1, y0, y1, z0, z1):
        self._prism(T, [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], [(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], False)
    def profile(self, T, pts_zy, x0, x1, smooth_sides=False):
        """Profile in (z, y), extruded along x."""
        self._prism(T, [(x0, y, z) for z, y in pts_zy], [(x1, y, z) for z, y in pts_zy], smooth_sides)
    def profile_xy(self, T, pts_xy, z0, z1, smooth_sides=False):
        """Profile in (x, y), extruded along z."""
        self._prism(T, [(x, y, z0) for x, y in pts_xy], [(x, y, z1) for x, y in pts_xy], smooth_sides)
    def lathe(self, T, prof, seg=64, shape=None, smooth=True, top=False, bottom=False, uv=False):
        """Surface of revolution about y, rings sharing vertices so the profile shades smoothly.
        prof: [(radius, y) | (radius, y, False)] bottom to top; shape(t) scales the radius of the rings
        not marked False, by direction (t = angle in the x-z plane). top / bottom close the end rings."""
        sh = shape or (lambda t: 1.)
        ts = [2 * math.pi * i / seg for i in range(seg)]
        # a third value weighs the shape on that ring: False / 0 = round, 1 = full shape, in between = blended
        k = lambda p, t: 1. + (p[2] if len(p) > 2 else 1.) * (sh(t) - 1.)
        rings = [[(p[0] * k(p, t) * math.cos(t), p[1], p[0] * k(p, t) * math.sin(t)) for t in ts] for p in prof]
        verts = [v for r in rings for v in r]
        faces = [(k * seg + i, k * seg + (i + 1) % seg, (k + 1) * seg + (i + 1) % seg, (k + 1) * seg + i) for k in range(len(rings) - 1) for i in range(seg)]
        f0 = len(self.f)
        base = self._add(verts, faces, smooth, T)
        if uv: self._wrap_uv(f0, rings, seg)
        if top: self._faces(base, [tuple(range((len(rings) - 1) * seg, len(rings) * seg))], False)
        if bottom: self._faces(base, [tuple(range(seg))], False)
    def rings(self, T, rings, smooth=True, top=False, bottom=False):
        """Surface through rings of equal length (bottom to top), each a closed loop of (x, y, z) points."""
        n = len(rings[0])
        faces = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(len(rings) - 1) for i in range(n)]
        f0 = len(self.f)
        base = self._add([v for r in rings for v in r], faces, smooth, T)
        self._wrap_uv(f0, rings, n)
        if top: self._faces(base, [tuple(range((len(rings) - 1) * n, len(rings) * n))], False)
        if bottom: self._faces(base, [tuple(range(n))], False)
    def _wrap_uv(self, f0, rings, n):
        """UVs for the side faces just added from f0 on (1 unit = 1 cm): u runs round the turn, v along the rings."""
        ru = max(math.hypot(p[0], p[2]) for r in rings for p in r)
        vs = [0.]
        for a, b in zip(rings, rings[1:]): vs.append(vs[-1] + sum(math.dist(p, q) for p, q in zip(a, b)) / n)
        us = [2 * math.pi * ru * i / n for i in range(n + 1)]
        for k in range(len(rings) - 1):
            for i in range(n):
                fi = f0 + k * n + i   # by vertex, since building may flip a face and reorder its corners
                self.uv[fi] = dict(zip(self.f[fi], [(us[i], vs[k]), (us[i + 1], vs[k]), (us[i + 1], vs[k + 1]), (us[i], vs[k + 1])]))
    def dot(self, T, c, nrm, r, seg=16, depth=.012, lift=.004):
        """A small round paint dot centred on c, lying on a surface of normal nrm (a short closed cylinder)."""
        l = math.sqrt(sum(v * v for v in nrm)); n = [v / l for v in nrm]
        a = [1., 0., 0.] if abs(n[0]) < .9 else [0., 0., 1.]
        u = [a[1] * n[2] - a[2] * n[1], a[2] * n[0] - a[0] * n[2], a[0] * n[1] - a[1] * n[0]]
        lu = math.sqrt(sum(v * v for v in u)); u = [v / lu for v in u]
        w = [n[1] * u[2] - n[2] * u[1], n[2] * u[0] - n[0] * u[2], n[0] * u[1] - n[1] * u[0]]
        ring = lambda h: [tuple(c[j] + n[j] * h + r * (math.cos(t) * u[j] + math.sin(t) * w[j]) for j in range(3)) for t in (2 * math.pi * i / seg for i in range(seg))]
        self._prism(T, ring(-depth), ring(lift), True)
    def build(self, name, mat, parent=None, zone=None, grain='x', crease=35):
        me = bpy.data.meshes.new(name)
        me.from_pydata([B(*p) for p in self.v], [], self.f)
        me.update()
        bm = bmesh.new(); bm.from_mesh(me)
        for f, sm in zip(bm.faces, self.s): f.smooth = sm
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        # folds sharper than `crease` stay crisp; gentler ones (a lathe's profile, flutes) shade smoothly
        for e in bm.edges:
            if len(e.link_faces) == 2 and e.calc_face_angle(0.) > math.radians(crease): e.smooth = False
        bm.to_mesh(me); bm.free()
        me.materials.append(mat)
        ob = link(bpy.data.objects.new(name, me), parent, zone)
        box_uv(ob, grain)
        if self.uv:
            bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
            uv = bm.loops.layers.uv.verify()
            for fi, uvs in self.uv.items():
                for l in bm.faces[fi].loops: l[uv].uv = uvs[l.vert.index]
            bm.to_mesh(me); bm.free()
        return ob

def disc_uv(ob):
    """Per-disc UVs for the knob caps: each cap gets (0..1, 0..1) across its own face, centred on its axis, so the
    page can lay the concentric grain of spun aluminium on every cap."""
    bm = bmesh.new(); bm.from_mesh(ob.data)
    uv = bm.loops.layers.uv.verify()
    seen = set()
    for f0 in bm.faces:
        if f0.index in seen: continue
        isl, st = [], [f0]; seen.add(f0.index)
        while st:
            f = st.pop(); isl.append(f)
            for e in f.edges:
                for g in e.link_faces:
                    if g.index not in seen: seen.add(g.index); st.append(g)
        vs = {v for f in isl for v in f.verts}
        xs = [v.co.x for v in vs]; zs = [-v.co.y for v in vs]
        cx, cz = (min(xs) + max(xs)) / 2, (min(zs) + max(zs)) / 2; r = max(max(xs) - min(xs), max(zs) - min(zs)) / 2 or 1.
        for f in isl:
            for l in f.loops: l[uv].uv = ((l.vert.co.x - cx) / (2 * r) + .5, (-l.vert.co.y - cz) / (2 * r) + .5)
    bm.to_mesh(ob.data); bm.free()
    return ob

def T_at(px, py, pz, s=1., rot=0.):
    """Uniform scale, rotation about y, translation (web coords)."""
    c, sn = math.cos(rot), math.sin(rot)
    def T(p):
        x, y, z = p[0] * s, p[1] * s, p[2] * s
        return (x * c + z * sn + px, y + py, -x * sn + z * c + pz)
    return T

def T_frame(O, ex, ey, ez):
    """Local (a, b, c) -> O + a*ex + b*ey + c*ez (web coords)."""
    def T(p):
        return tuple(O[i] + p[0] * ex[i] + p[1] * ey[i] + p[2] * ez[i] for i in range(3))
    return T

def decal(name, T, x0, x1, c0, c1, off, mat, parent=None, zone=None, normal=None):
    """Quad in a local frame (a across, c along), lifted `off` along local b.
    UVs span 0..1; v (Blender) = 0 at c0, which glTF/three.js shows as the top of a canvas."""
    bm = bmesh.new()
    pts = [(x0, off, c0), (x1, off, c0), (x1, off, c1), (x0, off, c1)]
    vs = [bm.verts.new(B(*T(p))) for p in pts]
    f = bm.faces.new(vs)
    f.normal_update()
    if normal is not None:
        nb = B(*normal)
        if f.normal.dot(nb) < 0: f.normal_flip()
    uv = bm.loops.layers.uv.verify()
    for l in f.loops:
        i = vs.index(l.vert)
        a, _, c = pts[i]
        l[uv].uv = ((a - x0) / (x1 - x0), (c - c0) / (c1 - c0))
    return bm_object(name, bm, mat, parent, zone)


def _ray_exit(poly, a):
    """How far a ray from the origin at angle a (x = cos, z = sin) runs before it leaves the polygon (0 if it misses)."""
    dx, dz = math.cos(a), math.sin(a); best = 0.
    for i in range(len(poly)):
        (x0, z0), (x1, z1) = poly[i], poly[(i + 1) % len(poly)]
        ex, ez = x1 - x0, z1 - z0
        den = dx * ez - dz * ex
        if abs(den) < 1e-12: continue
        t = (x0 * ez - z0 * ex) / den; s = (x0 * dz - z0 * dx) / den
        if t > 0 and -1e-9 <= s <= 1 + 1e-9: best = max(best, t)
    return best

# the pointer knob's footprint seen from above (local x, z; it points to -z): a round hub, a narrow nose that carries
# the white line, and a wide tail that flares out to a fishtail notch, as on the RANGE and WAVEFORM knobs
P_HUB = .6
P_NOSE = [(-.2, -.25), (.2, -.25), (.1, -1.0), (-.1, -1.0)]
P_TAIL = [(-.3, .25), (.3, .25), (.5, .97), (0., .83), (-.5, .97)]
def _p_outline():
    r = lambda a: max(P_HUB, _ray_exit(P_NOSE, a), _ray_exit(P_TAIL, a))
    angs = {round(2 * math.pi * i / 96, 6) for i in range(96)}
    for x, z in P_NOSE + P_TAIL:                                  # the corners, so they stay crisp
        if math.hypot(x, z) > P_HUB: angs.add(round(math.atan2(z, x) % (2 * math.pi), 6))
    N = 7200                                                      # where a fin's side leaves the hub
    prev = r(0.) > P_HUB + 1e-6
    for i in range(1, N + 1):
        a = 2 * math.pi * i / N; cur = r(a) > P_HUB + 1e-6
        if cur != prev:
            lo, hi = 2 * math.pi * (i - 1) / N, a
            for _ in range(40):
                mid = (lo + hi) / 2
                if (r(mid) > P_HUB + 1e-6) == prev: lo = mid
                else: hi = mid
            angs.add(round((hi if cur else lo) % (2 * math.pi), 6))
        prev = cur
    angs = sorted(a for a in angs)
    out = [angs[0]]
    for a in angs[1:]:
        if a - out[-1] > 1e-4: out.append(a)
    return [(a, r(a)) for a in out]
P_OUTLINE = None

def knob(gk, gc, gp, T, kind):
    """Black bakelite knob, its spun-aluminium cap and its white index, in cm (local y = the knob's axis; it points
    to -z, 12 o'clock, before it is turned).
    s: the common knob; b: the large tuning knob of oscillators 2 and 3 - a glossy flared skirt and a fluted body
    (broad round lobes between narrow concave flutes that run out into little scoops just above the skirt), the
    aluminium disc set into the top, and two white dots, one on the top ring and one on the skirt.
    p: the pointer knob of the rotary switches - the same skirt under a round hub with a narrow nose (and the white
    line along it) and a wide fishtail tail."""
    global P_OUTLINE
    # Sizes from a straight-on photo of a real panel (scaled by the RANGE-WAVEFORM spacing): skirts of about 24.4 mm
    # (common), 26 mm (pointer) and 31 mm (tuning), each just inside the first ticks of its printed scale. The three
    # stand about as tall as one another: the tuning knob is wider, not much taller. Each is drawn on the same 22 mm
    # base and widened about its axis only, so the heights stay as set here.
    if kind == 'l':
        # LFO RATE on the left-hand plate, as on the current Model D: no skirt, the fluted body (8 lobes) standing
        # straight on the plate with a slight foot, a wide aluminium cap, and one white dot low on the front lobe
        H, CAP, n, d = 1.6, .7, 8, .12
        flute = lambda t: 1. - d * ((1. - math.cos(n * (t + math.pi / 2))) / 2.) ** 1.6
        gk.lathe(T, [(1.04, 0., .55), (1.04, .05, .8), (1.0, .13, 1), (.99, .5, 1), (.98, H - .16, 1), (.965, H - .07, 1),
                     (.94, H - .022, 1), (.9, H, 1), (CAP + .05, H, 0), (CAP + .012, H - .012, 0), (CAP + .005, H - .05, 0)],
                 n * 10, shape=flute, top=True, bottom=True, uv=True)
        gc.lathe(T, [(CAP, H - .05), (CAP, H - .002), (CAP - .014, H + .009), (CAP - .035, H + .012)], 56, top=True, uv=True)
        gp.dot(T, (0., .3, -.99), (0., 0., -1.), .05)
        return
    sr = {'s': 1.22, 'p': 1.30, 'b': 1.55}[kind] / 1.10
    T0 = T
    T = lambda p: T0((p[0] * sr, p[1], p[2] * sr))
    SK = [(1.10, 0., 0), (1.10, .035, 0), (1.093, .062, 0), (1.072, .088, 0), (1.03, .13, 0), (.975, .195, 0)]   # the skirt: thin rim, then a cone
    if kind == 'p':
        H, CAP = 1.45, .44
        gk.lathe(T, SK + [(.9, .27, 0), (.56, .40, 0)], 64, top=True, uv=True)
        if P_OUTLINE is None: P_OUTLINE = _p_outline()
        def E(a, r):                                              # the height of the top at radius r in direction a
            if r <= P_HUB + 1e-6: return H
            f = min(1., (r - P_HUB) / .4)
            return H - (H - .52) * f if math.sin(a) < 0 else H - .04 - .24 * f   # nose (to -z) or tail
        ring = lambda fr, fy: [(fr(a, r) * math.cos(a), fy(a, r), fr(a, r) * math.sin(a)) for a, r in P_OUTLINE]
        gk.rings(T, [ring(lambda a, r: r, lambda a, r: .06),
                     ring(lambda a, r: r, lambda a, r: E(a, r) - .045),
                     ring(lambda a, r: r - .012, lambda a, r: E(a, r) - .012),
                     ring(lambda a, r: r - .045, lambda a, r: E(a, r - .045)),
                     ring(lambda a, r: .55, lambda a, r: H),
                     ring(lambda a, r: CAP + .03, lambda a, r: H),
                     ring(lambda a, r: CAP + .008, lambda a, r: H - .015),
                     ring(lambda a, r: CAP + .004, lambda a, r: H - .05)], top=True, bottom=True)
        gc.lathe(T, [(CAP, H - .05), (CAP, H - .002), (CAP - .012, H + .008), (CAP - .03, H + .011)], 48, top=True, uv=True)
        # the white line: from the cap down the nose to its tip, painted on the slope
        rt = 1.0 - .045; yt = H - (H - .52) * (rt - P_HUB) / .4
        gp.profile(T, [(-(CAP + .02), H + .004), (-.55, H + .004), (-rt, yt + .004), (-rt, yt - .012), (-.55, H - .012), (-(CAP + .02), H - .012)], -.032, .032)
        return
    s = 1.
    n, d = (9, .115) if kind == 'b' else (8, .13)                  # lobes and flute depth
    H, CAP, RB = (1.65 if kind == 'b' else 1.45), .638, .935         # the cap: 0.58 of the skirt, as in the photo
    t0 = -math.pi / 2                                             # a lobe faces the index
    flute = lambda t: 1. - d * ((1. - math.cos(n * (t - t0))) / 2.) ** 1.6
    # the skirt turns on its own (it needs fewer facets); the body starts inside its cone
    gk.lathe(T, [(p[0] * s, p[1] * s, 0) for p in SK] + [(.93 * s, .245 * s, 0), (.7 * s, .3 * s, 0)], 64, top=True, uv=True)
    prof = [(.96 * s, .2 * s, .3), (RB * s, .275 * s, .45), (.925 * s, .33 * s, .8), (.92 * s, .42 * s, 1),
        (.91 * s, H - .16 * s, 1), (.9 * s, H - .08 * s, 1), (.877 * s, H - .025 * s, 1),
        (.84 * s, H, 1), (CAP + .05 * s, H, 0), (CAP + .012 * s, H - .012 * s, 0), (CAP + .005 * s, H - .05 * s, 0)]
    gk.lathe(T, prof, n * 10, shape=flute, top=True, uv=True)
    gc.lathe(T, [(CAP, H - .05 * s), (CAP, H - .002 * s), (CAP - .014 * s, H + .009 * s), (CAP - .035 * s, H + .012 * s)], 56, top=True, uv=True)
    # the index: two white dots toward 12 o'clock, one on the top ring by the cap, one on the skirt's cone
    gp.dot(T, (0., H, -(CAP + .1 * s)), (0., 1., 0.), .045 * s)
    (r0, y0), (r1, y1) = (1.072 * s, .088 * s), (1.03 * s, .13 * s)
    nr, ny = (y1 - y0), (r0 - r1)
    gp.dot(T, (0., (y0 + y1) / 2, -(r0 + r1) / 2), (0., ny, -nr), .045 * s)

def arc(cz, cy, r, a0, a1, n):
    """Points (z, y) on a circular arc, angles in degrees, both ends included."""
    return [(cz + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


# ---------------------------------------------------------------- dimensions
OUT = 36.2            # half of the outer width
CT = 1.9              # cheek / board thickness
IN = OUT - CT         # half of the inner width (34.3)
ZF = 20.3             # front face of the tray (its back face, ZB, follows from the folded module: see the tray)
# the tilting module, measured on the original (its other sizes are with the module, below)
PL = 17.4                     # panel length (hinge -> top end), local -z
MX, ET = 32.6, .5             # half width of the module, thickness of the aluminium side plates
TT, TD, TH = 2.2, 2.2, .6     # wood trim: thickness along the panel, depth it covers behind the face, height above it
# the whole module is scaled so it fills the case: its side plates stand 1.8 mm off the side boards, as on the
# original (every part keeps the panel's measured proportions; the page works in the module's own units)
PS = (IN - .18) / MX

# ---------------------------------------------------------------- root
root = bpy.data.objects.new('ModelD', None); link(root)
root.scale = (.01, .01, .01)

# ---------------------------------------------------------------- tray: cheeks, front board, back wall, floor
# side boards, cut as on the original: a short front end just above the front board, a gentle slope up to the
# hinge line, then a level top to the back (heights measured on a side-on photo of the instrument)
CH_F, CH_B, CH_K = 6.5, 9.4, -1.0        # front height (the white keys' top), back height, where the slope meets the level top (z)
cheek_top = lambda z: CH_B if z <= CH_K else CH_B - (CH_B - CH_F) * (z - CH_K) / (ZF - CH_K)   # the side boards' top line
# the module hinges where the side boards level off and folds down flat into the tray, closing the case: laid flat,
# its wood trim ends flush with the tray's back and its top is level with the side boards' (the panel sits that
# much lower, inside the wooden frame), so the tray's depth and the hinge's height follow from the module
ZB = CH_K - (PL + TT) * PS               # back face of the tray
HY = CH_B - TH * PS                      # height of the hinge axis
cheek = [(ZF, 0.), (ZF, CH_F), (CH_K, CH_B), (ZB, CH_B), (ZB, 0.)]
for side, (x0, x1) in (('L', (-OUT, -IN)), ('R', (IN, OUT))):
    solid(f'cheek_{side}', prism_zy(cheek, x0, x1), M['cheeks'], root, 'cheeks', .3, 3, grain='z')
# the front board sits a hair behind the side boards' end grain, so the joint reads as a fine shadow line
solid('front_board', box(-IN, IN, 0., 5.5, ZF - CT, ZF - .2), M['rail'], root, 'rail', .3, 3)
# the back wall stops just under the folded module's trim, which rests over it
solid('back_wall', box(-IN, IN, 0., HY - TD * PS - .04, ZB, ZB + CT), M['body'], root, 'body', .25, 3)
solid('floor', box(-IN, IN, 0., 1.2, ZB + CT, ZF - CT), M['body'], root, 'body', .1, 1)
# the black plinth the case stands on, set well in from every edge
solid('base_felt', box(-OUT + 1.2, OUT - 1.2, -.4, 0., ZB + 1.2, ZF - 1.2), M['felt'], root, smooth=False)

# ---------------------------------------------------------------- keybed, keys, felt
KX0, KX1 = -26.6, IN - .1
KW = (KX1 - KX0) / 26
KZ0, KZ1 = 4.0, 18.2          # key back / front
solid('keybed', box(KX0 - .1, IN, 1.2, 5.25, 3.6, ZF - CT), M['felt'], root, smooth=False)
solid('felt_strip', box(KX0 - .1, IN, 5.25, 7.4, 3.55, 3.95), M['felt_red'], root, smooth=False)
NOTES = ['F', 'G', 'A', 'B', 'C', 'D', 'E']
has_black = lambda i: i < 25 and NOTES[i % 7] in ('F', 'G', 'A', 'C', 'D')
BW, CLR, KFRONT = 1.3, .07, 13.6
bmw = bmesh.new()
for i in range(26):
    L, R = KX0 + KW * i + .06, KX0 + KW * (i + 1) - .06
    Rb = (KX0 + KW * (i + 1) - BW / 2 - CLR) if has_black(i) else R
    Lb = (KX0 + KW * i + BW / 2 + CLR) if (i > 0 and has_black(i - 1)) else L
    pts = [(L, KZ1), (R, KZ1), (R, KFRONT)]
    if Rb != R: pts.append((Rb, KFRONT))
    pts += [(Rb, KZ0), (Lb, KZ0)]
    if Lb != L: pts.append((Lb, KFRONT))
    pts.append((L, KFRONT))
    prism_xz(pts, 5.3, 7.3, bmw)
solid('keys_white', bmw, M['white_key'], root, None, .05, 2, angle=40)
bmb = bmesh.new()
for i in range(25):
    if not has_black(i): continue
    c = KX0 + KW * (i + 1)
    v = [bmb.verts.new(B(*p)) for p in (
        (c - BW / 2, 5.8, KZ0), (c + BW / 2, 5.8, KZ0), (c + BW / 2, 5.8, 13.4), (c - BW / 2, 5.8, 13.4),
        (c - .52, 8.2, KZ0), (c + .52, 8.2, KZ0), (c + .52, 8.2, 12.7), (c - .52, 8.2, 12.7))]
    fs = [bmb.faces.new([v[k] for k in f]) for f in ((0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))]
    bmesh.ops.recalc_face_normals(bmb, faces=fs)
solid('keys_black', bmb, M['black_key'], root, None, .08, 2, angle=40)

# ---------------------------------------------------------------- name board (sloped, behind the keys) + badge
# Fixed name board: part of the case, it never folds. As on the original its top runs flush with the side
# boards' sloping top line, from the hinge down toward the keys, and ends in a thin rounded lip that just covers
# the back ends of the black keys (so it hides neither the keys nor the wheels); under the lip it is cut away to
# clear them. The control module hinges on its back edge and, folded down, lies flush with it.
NB_Y0, NB_Z0 = 7.5, CH_K                        # underside, back edge (the hinge line, where the side boards level off)
NB_Y1 = cheek_top(NB_Z0)                        # top at the hinge, level with the side boards
NB_ZF, NB_LIP = 4.4, .2                         # front of the lip (the black keys end at 4.0), lip radius (thickness 2r)
NB_YF = cheek_top(NB_ZF - NB_LIP)               # top at the front, still on the side boards' line
nb_profile = ([(NB_Z0, NB_Y0), (NB_Z0, NB_Y1), (NB_ZF - NB_LIP, NB_YF)]
              + arc(NB_ZF - NB_LIP, NB_YF - NB_LIP, NB_LIP, 90, -90, 8)[1:]
              + [(3.8, NB_YF - 2 * NB_LIP), (3.8, NB_Y0)])
solid('name_board', prism_zy(nb_profile, -IN, IN), M['nameboard'], root, 'nameboard', .25, 3, angle=40)
solid('under_board', box(-IN + .05, IN - .05, 1.2, NB_Y0, NB_Z0 + .1, 3.6), M['interior'], root, smooth=False)
# frame on the board's sloping top: a = x, b = out of the face, c = down the slope (0 at the back edge, toward the keys)
_d = (NB_ZF - NB_LIP - NB_Z0, NB_YF - NB_Y1); _l = math.hypot(*_d); _d = (_d[0] / _l, _d[1] / _l)
NB_FRAME = T_frame((0., NB_Y1, NB_Z0), (1., 0., 0.), (0., _d[0], -_d[1]), (0., _d[1], _d[0]))
# the badge: a black plate about 7.6 x 3.3 cm toward the right end, as on the original
gb = Geo(); gb.box(NB_FRAME, 21.6, 29.2, 0., .1, 1.15, 4.45); gb.build('badge', M['badge'], root)
decal('name_plate', NB_FRAME, 21.9, 28.9, 1.3, 4.3, .115, M['decal'], root, 'nameplate', normal=(0., _d[0], -_d[1]))

# ---------------------------------------------------------------- left-hand controller block
LX0, LX1 = -IN, KX0 - .1
CP = 7.8                     # top of the left-hand panel: a touch above the white keys, as on the original
solid('controller_block', box(LX0, LX1, 1.2, CP - .25, 3.6, ZF - CT), M['body'], root, 'body', .25, 3)
solid('controller_plate', box(LX0 + .3, LX1 - .3, CP - .25, CP, 3.9, ZF - CT - .3), M['panel'], root, 'panel', .05, 1)
WX = (-32.2, -28.6); WZ = 12.9
gs, gw, gm, gc2, gsc = Geo(), Geo(), Geo(), Geo(), Geo()
# the wheels, as on the current Model D: about 44 square-cut grip teeth round the rim (wider than the gaps between
# them, 2 mm deep), a flat rim band on each face and a deep dish inside it
teeth = lambda t: 1. - .065 * (1. - math.tanh(9. * (math.cos(44 * t) + .3))) / 2.
for x in WX:
    gs.box(lambda p: p, x - .95, x + .95, CP - .05, CP + .05, WZ - 3.1, WZ + 3.1)
    Tw = lambda p, x=x: (p[1] + x, p[0] + CP - 1.15, p[2] + WZ)
    gw.lathe(Tw, [(2.3, -.34, 0), (2.42, -.62, 0), (2.48, -.65, 0), (2.94, -.65, 0), (3.2, -.65, 1), (3.2, .65, 1),
                  (2.94, .65, 0), (2.48, .65, 0), (2.42, .62, 0), (2.3, .34, 0)], 528, shape=teeth, top=True, bottom=True)
gm.box(lambda p: p, WX[0] - .72, WX[0] + .72, CP + 2.03, CP + 2.11, WZ - .1, WZ + .1)
# LFO RATE knob at the back of the plate, and the GLIDE and DECAY levers beside it (as on the current Model D)
gk2, gc2b, gp2 = Geo(), Geo(), Geo()
knob(gk2, gc2b, gp2, T_at(-32.6, CP - .01, 6.7, 1., math.radians(30)), 'l')   # just in front of the name board's lip
# GLIDE (behind) and DECAY (in front): small white levers lying across the plate over the MOD wheel, each in a dark
# slot, flat on the left and curling up toward the right end (next to its ON)
LEV_X = -28.75
_lev = [(-.95, -.03), (.95, -.03), (.95, .63), (.925, .665)] + [(u, .28 + .385 * ((u + .15) / 1.05) ** 2) for u in (.9 - .15 * i for i in range(8))] \
       + [(-.9, .28), (-.95, .25)]
for z in (6.2, 7.9):
    gs.box(lambda p: p, LEV_X - 1.01, LEV_X + 1.01, CP - .05, CP + .045, z - .33, z + .33)
    gc2.profile_xy(lambda p, z=z: (p[0] + LEV_X, p[1] + CP, p[2] + z), _lev, -.27, .27, smooth_sides=True)
for x, z in ((LX0 + .8, 4.4), (LX1 - .8, 4.4), (LX0 + .8, ZF - CT - .8), (LX1 - .8, ZF - CT - .8), (-30.4, 9.3), (-30.4, 16.4)):
    gsc.cyl(lambda p, x=x, z=z: (p[0] + x, p[1] + CP, p[2] + z), .22, .2, 0, .06, 20)
gs.build('wheel_slots', M['dark'], root)
gw.build('wheels', M['wheels'], root, 'wheels')
gm.build('pitch_center_mark', M['dark'], root, 'wheels')
gc2.build('glide_decay_switches', M['cream'], root)
gk2.build('lfo_knob', M['knob'], root, 'knob'); disc_uv(gc2b.build('lfo_cap', M['cap'], root, 'cap')); gp2.build('lfo_pointer', M['pointer'], root, 'pointer')
gsc.build('controller_screws', M['dark'], root)
decal('legend_wheels', lambda p: (p[0], p[1], p[2]), LX0 + .3, LX1 - .3, 3.9, ZF - CT - .3, CP + .005, M['legend'], root, 'legend', normal=(0., 1., 0.))

# ---------------------------------------------------------------- tilting module (aluminium box + panel + wood trim)
# Local frame: the pivot sits on the panel's bottom edge (hinge); the panel face is the plane y = 0,
# running from the hinge (z = 0) to the top end (z = -PL); the housing lies behind it (y < 0).
# Side profile, as on the original: a box of constant depth, so each side plate is an even band from the
# hinge to the top and never tapers. The top end is square to the panel: the wood trim caps its front part
# and the jack strip fills the rest; a rounded bend turns it into the long rear plate, which runs parallel to
# the panel down to a short, square bottom under the hinge. Thin side plates stand just proud of the face.
# PL, MX, ET, TT, TD, TH and the scale PS are set with the dimensions, since the tray is sized from them.
FX = 31.6                     # half width of the printed area (legend and controls)
D = 7.0                       # depth of the box, behind the panel face
RB, RF = 1.4, .5              # radius of the rear bend (top end -> rear plate) and of the bottom corner
SH = .2                       # sheet thickness of the shell
LIP = .12                     # side plates stand this much proud of the panel face
pivot = bpy.data.objects.new('panel_pivot', None); link(pivot, root)
pivot.location = B(0, HY, NB_Z0)      # hinge just behind the name board's back edge, low enough to fold flush
pivot.scale = (PS, PS, PS)

side_profile = ([(0., LIP), (-PL, LIP)] + arc(-PL + RB, -D + RB, RB, 180, 270, 10) + arc(-RF, -D + RF, RF, 270, 360, 5))
for side, (x0, x1) in (('L', (-MX, -MX + ET)), ('R', (MX - ET, MX))):
    solid(f'module_side_{side}', prism_zy(side_profile, x0, x1), M['panelCase'], pivot, 'panelCase', .1, 2, angle=40)

def shell_pairs(t):
    """The shell's path (z, y) from under the trim, round the bend and the rear plate, to the bottom under the hinge,
    as (outer, inner) pairs, `t` in from the outside."""
    out = [((-PL, -TD), (-PL + t, -TD))]
    for (zo, yo), (zi, yi) in zip(arc(-PL + RB, -D + RB, RB, 180, 270, 10), arc(-PL + RB, -D + RB, RB - t, 180, 270, 10)):
        out.append(((zo, yo), (zi, yi)))
    for (zo, yo), (zi, yi) in zip(arc(-RF, -D + RF, RF, 270, 360, 5), arc(-RF, -D + RF, RF - t, 270, 360, 5)):
        out.append(((zo, yo), (zi, yi)))
    out.append(((0., 0.), (-t, 0.)))
    return out

def shell_mesh(pairs, x0, x1):
    bm = bmesh.new()
    O = [(bm.verts.new(B(x0, y, z)), bm.verts.new(B(x1, y, z))) for (z, y), _ in pairs]
    I = [(bm.verts.new(B(x0, y, z)), bm.verts.new(B(x1, y, z))) for _, (z, y) in pairs]
    fs = []
    for i in range(len(pairs) - 1):
        fs.append(bm.faces.new((O[i][0], O[i + 1][0], O[i + 1][1], O[i][1])))      # outside
        fs.append(bm.faces.new((I[i][0], I[i][1], I[i + 1][1], I[i + 1][0])))      # inside
        fs.append(bm.faces.new((O[i][0], I[i][0], I[i + 1][0], O[i + 1][0])))      # end at x0
        fs.append(bm.faces.new((O[i][1], O[i + 1][1], I[i + 1][1], I[i][1])))      # end at x1
    for k in (0, -1):
        fs.append(bm.faces.new((O[k][0], O[k][1], I[k][1], I[k][0])))
    bmesh.ops.recalc_face_normals(bm, faces=fs)
    return bm

solid('module_shell', shell_mesh(shell_pairs(SH), -MX + ET, MX - ET), M['panelCase'], pivot, 'panelCase', .03, 1, angle=40)
solid('panel_face', box(-MX + ET, MX - ET, -.25, 0., -PL, -.25), M['panel'], pivot, 'panel', .02, 1)
# black lining inside the box (shows through when the case is made see-through)
lining = [(-PL + SH + .03, -.25)] + [inn for _, inn in shell_pairs(SH + .03)[:-1]] + [(-SH - .03, -.25)]
solid('module_interior', prism_zy(lining, -MX + ET + .02, MX - ET - .02), M['interior'], pivot, smooth=False)
# the trim runs from side board to side board, half a millimetre short of each, past the side plates under it, so
# its ends meet the boards as one closed frame (as on the original). Its edges are rounded exactly like the side
# boards' (the same radius once the module's scale is undone), so folded down its back and top run on with theirs
TW = (IN - .05) / PS
solid('panel_trim', box(-TW, TW, -TD, TH, -PL - TT, -PL), M['trim'], pivot, 'trim', .3 / PS, 3)
# fasteners: four black screws on the trim's face (measured on the original), two on each side plate near the top end
gts = Geo()
for x in (-28.55, -9.5, 9.5, 28.55):
    T = lambda p, x=x: (p[0] + x, p[1] + TH, p[2] - PL - TT / 2)
    gts.cyl(T, .27, .25, 0, .04, 24); gts.cyl(T, .25, .13, .04, .1, 24)
for sgn in (-1, 1):
    for y, z in ((-3.0, -PL + 1.0), (-D + 1.75, -PL + 1.0)):
        T = lambda p, y=y, z=z, sgn=sgn: (sgn * (MX + p[1]), y + p[0], z + p[2])
        gts.cyl(T, .24, .22, 0, .03, 24); gts.cyl(T, .22, .1, .03, .08, 24)
gts.build('module_screws', M['dark'], pivot)
# piano hinge along the panel's bottom edge: a chrome barrel of short knuckles on the pivot axis, and the fixed
# leaf on the name board
ghk = Geo()
n_k = int(2 * (MX - ET) / 1.0)
kl = 2 * (MX - ET) / n_k
for i in range(n_k):
    xa = -MX + ET + i * kl
    ghk.cyl(lambda p, xa=xa: (p[1] + xa, p[0], p[2]), .2, .2, .03, kl - .03, 20)
ghk.build('piano_hinge', M['metal'], pivot)
# the fixed leaf on the name board's back face, rising from the barrel (it shows in the step above the folded panel)
glf = Geo(); glf.box(lambda p: p, -(MX - ET) * PS, (MX - ET) * PS, HY, HY + .4, NB_Z0 - .03, NB_Z0); glf.build('hinge_leaf', M['metal'], root)

# ---------------------------------------------------------------- the control panel, measured on the original
# Panel coordinates are millimetres on the printed face: u from its left edge (632 mm wide), v down from its top
# edge (171.5 mm, to the hinge). The web page uses the same numbers to name each control and print the legend.
FACE_Y = 0.
P = lambda u, v: ((u - 316.) / 10., -PL + v / 10.)          # panel mm -> module (x, z) in cm
decal('legend_panel', lambda p: p, -FX, FX, -PL, -.25, FACE_Y + .006, M['legend'], pivot, 'legend', normal=(0., 1., 0.))


# name: (u, v, kind) - the page reads the same names
KNOBS = {'tune': (43.2, 55.5, 's'), 'glide': (20.7, 102.3, 's'), 'modMix': (62.5, 102.5, 's'),
         'range1': (123.6, 31.5, 'p'), 'range2': (123.6, 78., 'p'), 'range3': (123.6, 125., 'p'),
         'freq2': (164.4, 78., 'b'), 'freq3': (164.4, 125., 'b'),
         'wave1': (206.7, 31.5, 'p'), 'wave2': (206.7, 78., 'p'), 'wave3': (206.7, 125., 'p'),
         'mix1': (248.4, 34., 's'), 'mix2': (248.4, 80., 's'), 'mix3': (248.4, 126., 's'), 'mixExt': (331.2, 57., 's'), 'mixNoise': (331.2, 103., 's'),
         'cutoff': (425.7, 34., 's'), 'emphasis': (467.1, 34., 's'), 'amount': (508.8, 34., 's'),
         'fA': (425.7, 77., 's'), 'fD': (467.1, 77., 's'), 'fS': (508.8, 77., 's'),
         'lA': (425.7, 126., 's'), 'lD': (467.1, 126., 's'), 'lS': (508.8, 126., 's'),
         'volume': (550.1, 34., 's'), 'phones': (550.3, 126., 's')}
ANG = [-40, 20, 95, -120, 60, 0, 130, -60, 30, -95, 110, -20, 75, -140, 45, 10, -75, 100, -30, 140, -110, 55, 0, -50, 85, 25, -100, 65, -10, 120]
gk, gc, gp = Geo(), Geo(), Geo()
for i, (u, v, kind) in enumerate(KNOBS.values()):
    x, z = P(u, v)
    knob(gk, gc, gp, T_at(x, FACE_Y - .01, z, 1., -math.radians(ANG[i % len(ANG)])), kind)
gk.build('knobs', M['knob'], pivot, 'knob')
disc_uv(gc.build('knob_caps', M['cap'], pivot, 'cap'))
gp.build('knob_pointers', M['pointer'], pivot, 'pointer')

# rockers: L = landscape paddle that rocks left/right (most of them), P = portrait paddle that rocks up/down.
# Colours as on the original: light blue (mixer and output), orange (modulation and keyboard), black (power and
# the two modulation source selectors). `on` is the starting pose: a landscape paddle is on with its right end
# pressed (next to its ON), a portrait one with its top end pressed.
ROCKERS = {'oscMod': (87.2, 56.5, 'L', 'B', True), 'osc3Ctl': (95.5, 126., 'P', 'B', True),
           'modSrc1': (20.8, 135., 'L', 'K', False), 'modSrc2': (62.7, 135., 'L', 'K', False),
           'on1': (289.3, 34., 'L', 'A', True), 'onExt': (289.3, 57., 'L', 'A', False), 'on2': (289.3, 80., 'L', 'A', True),
           'onNoise': (289.3, 103., 'L', 'A', False), 'on3': (289.3, 126., 'L', 'A', True), 'white': (361.3, 103.3, 'P', 'A', True),
           'filterMod': (391., 33.8, 'L', 'B', False), 'kb1': (391., 55.8, 'L', 'B', True), 'kb2': (391., 77.5, 'L', 'B', False),
           'main': (586.5, 34.2, 'L', 'A', True), 'a440': (551., 80., 'L', 'A', False), 'power': (620.5, 125.5, 'P', 'K', True)}
TILT = .13
PAD_LO, PAD_HI, PAD_MID = .40, .60, .12
def paddle(W, base=.02):
    """Across-section of a paddle, as on the original: two flat facets that fall from the ends to a short flat floor
    in the middle, with crisp folds between them (no curve), so the tilted paddle shows one end raised and the
    other lying almost level. The top corners are just eased."""
    h, c, e = W / 2, PAD_MID * W, .03
    return [(-h, base), (-h, PAD_HI - e), (-h + e, PAD_HI), (-c, PAD_LO), (c, PAD_LO), (h - e, PAD_HI), (h, PAD_HI - e), (h, base)]
def paddle_y(u, W):
    """Height of the paddle's top at u across it."""
    h, c = W / 2, PAD_MID * W
    return PAD_LO + (PAD_HI - PAD_LO) * max(0., (abs(u) - c) / (h - .03 - c))
gr, grA, grB, grK, gmk = Geo(), Geo(), Geo(), Geo(), Geo()
for name, (u, v, orient, col, on) in ROCKERS.items():
    X, Z = P(u, v)
    big = name == 'power'
    # sizes measured on a straight-on photo of a real panel: landscape paddles about 22 x 8.6 mm (the black
    # selectors 21.5 x 8.5), portrait ones 9.2 x 22 mm, POWER a small 6.2 x 15 mm paddle; each sits in a thin dark
    # frame about half a millimetre wider
    W, Dp = (2.15, .85) if col == 'K' and orient == 'L' else ((.62, 1.5) if big else ((2.24, .86) if orient == 'L' else (.92, 2.2)))
    FR = .06
    if orient == 'L':
        th = -TILT if on else TILT                       # on: the left end stands up
        c, s_ = math.cos(th), math.sin(th)
        Tr = lambda p, X=X, Z=Z, c=c, s_=s_: (p[0] * c - (p[1] - .1) * s_ + X, p[0] * s_ + (p[1] - .1) * c + .1 + FACE_Y, p[2] + Z)
        (grA if col == 'A' else grB if col == 'B' else grK).profile_xy(Tr, paddle(W), -Dp / 2, Dp / 2, smooth_sides=False)
        gr.box(T_at(X, FACE_Y - .02, Z), -W / 2 - FR, W / 2 + FR, 0., .08, -Dp / 2 - FR, Dp / 2 + FR)
        if col == 'K':                                   # the white mark across the selector's left half, on its facet
            ya, yb = paddle_y(-.6, W), paddle_y(-.5, W)
            gmk.profile_xy(Tr, [(-.6, ya - .02), (-.5, yb - .02), (-.5, yb + .012), (-.6, ya + .012)], -Dp / 2 + .1, Dp / 2 - .1)
    else:
        th = TILT if on else -TILT                       # on: the bottom end (toward the hinge) stands up
        c, s_ = math.cos(th), math.sin(th)
        Tr = lambda p, X=X, Z=Z, c=c, s_=s_: (p[0] + X, p[2] * s_ + (p[1] - .1) * c + .1 + FACE_Y, p[2] * c - (p[1] - .1) * s_ + Z)
        (grA if col == 'A' else grB if col == 'B' else grK).profile(Tr, paddle(Dp), -W / 2, W / 2, smooth_sides=False)
        gr.box(T_at(X, FACE_Y - .02, Z), -W / 2 - FR, W / 2 + FR, 0., .08, -Dp / 2 - FR, Dp / 2 + FR)
gr.build('rocker_housings', M['dark'], pivot)
grA.build('rockers_mixer', M['rockerA'], pivot, 'rockerA')
grB.build('rockers_control', M['rockerB'], pivot, 'rockerB')
grK.build('rockers_black', M['rocker_black'], pivot)
gmk.build('rocker_marks', M['cream'], pivot)

# pilot lamp (POWER): a faceted red jewel in a chrome bezel; OVERLOAD: a dark jewel in a black bezel
gl, glb, gol, golb = Geo(), Geo(), Geo(), Geo()
T = T_at(*(lambda x, z: (x, FACE_Y - .01, z))(*P(620.5, 92.)))
glb.lathe(T, [(.56, 0.), (.56, .12), (.5, .2), (.42, .22)], 48, top=True, bottom=True)
gl.lathe(T, [(.36, .16), (.36, .3), (.29, .44), (.13, .53)], 10, smooth=False, top=True, bottom=True)
T = T_at(*(lambda x, z: (x, FACE_Y - .01, z))(*P(361.3, 57.2)))
golb.lathe(T, [(.64, 0.), (.64, .1), (.56, .16), (.46, .17)], 48, top=True, bottom=True)
gol.lathe(T, [(.42, .1), (.42, .22), (.32, .34), (.12, .4)], 10, smooth=False, top=True, bottom=True)
glb.build('lamp_bezel', M['metal'], pivot)
gl.build('lamp', M['lamp'], pivot, 'lamp')
golb.build('overload_bezel', M['dark'], pivot)
gol.build('overload_lamp', M['jewel'], pivot)

# PHONES: a 1/4" jack with its hex nut and washer
gpj, gph = Geo(), Geo()
T = T_at(*(lambda x, z: (x, FACE_Y - .01, z))(*P(587.5, 125.5)))
gpj.cyl(T, .78, .78, 0., .04, 40); gpj.cyl(T, .62, .62, .04, .22, 6); gpj.cyl(T, .44, .42, .22, .3, 32)
gph.cyl(T, .31, .31, .24, .31, 32)
gpj.build('phones_jack', M['metal'], pivot)
gph.build('phones_hole', M['dark'], pivot)

# rear of the module, as on the original: the connector strip on the square top end, under the trim, with its
# printed label band below; screws just past the bend; a field of vent holes in the long rear plate
# frames on the shell's outer surface: a runs along x, b points outward, c runs away from the trim / the bend
BAND = T_frame((0., -TD, -PL), (1., 0., 0.), (0., 0., -1.), (0., -1., 0.))
PLATE = T_frame((0., -D, -PL + RB), (1., 0., 0.), (0., -1., 0.), (0., 0., 1.))
CJ = 1.3                                    # connectors' centre line on the strip
gjr, gjrh, gfu, gso, glab, grs, gpin, gred, ggry, gblu = (Geo() for _ in range(10))
at = lambda x, c=CJ: (lambda p: BAND((p[0] + x, p[1], p[2] + c)))
# seen from behind, left to right (+x to -x): voltage switch, two accessory sockets, mains cord, fuses, octal
# socket, serial plate, audio in/out, XLR output, label, data plate, the three control inputs and the S-trig socket
gso.box(at(30.7), -.45, .45, 0., .22, -.75, .75); gpin.box(at(30.7), -.18, .18, .22, .42, -.3, .1)
for x in (28.6, 25.9):
    gso.box(at(x), -1.1, 1.1, 0., .32, -.75, .75)
    for i in range(3):
        for j in range(2):
            gjrh.box(at(x + (i - 1) * .62, CJ + (j - .5) * .55), -.17, .17, .3, .34, -.14, .14)
gso.cyl(at(23.5), .62, .55, 0., .35, 32)
gfu.cyl(at(20.9), .62, .62, 0., .25, 48); gred.cyl(at(20.9), .55, .5, .25, .75, 48, ribs=18, amp=.03)
gfu.cyl(at(16.8), .62, .62, 0., .25, 48); ggry.cyl(at(16.8), .55, .5, .25, .7, 48, ribs=18, amp=.03)
gso.cyl(at(12.7), .78, .78, 0., .45, 40); gpin.cyl(at(12.7), .82, .82, 0., .08, 40)
for k in range(8):
    a = 2 * math.pi * k / 8
    gpin.cyl(at(12.7 + .45 * math.cos(a), CJ + .45 * math.sin(a)), .07, .07, .45, .55, 10)
gblu.box(at(9.7), -1.75, 1.75, 0., .03, -.8, .8)
for x in (5.9, 3.1, -20.2, -22.3, -24.4):
    gjr.cyl(at(x), .55, .55, 0., .15, 6); gjrh.cyl(at(x), .26, .26, -.05, .18, 24)
gso.cyl(at(-1.6), .8, .8, 0., .3, 40); gpin.cyl(at(-1.6), .62, .62, .3, .42, 40)
for k in range(5):
    a = math.pi * (.15 + .7 * k / 4)
    gjrh.cyl(at(-1.6 + .3 * math.cos(a), CJ - .3 * math.sin(a)), .06, .06, .38, .44, 8)
glab.box(at(-5.7), -2.85, 2.85, 0., .03, -.75, .75)
gjrh.cyl(at(-11.3, CJ - .4), .16, .16, 0., .05, 16); gjrh.cyl(at(-13.6, CJ - .4), .16, .16, 0., .05, 16)
gso.box(at(-16.4), -2.45, 2.45, 0., .04, -.8, .8)
gso.cyl(at(-27.1), .75, .75, 0., .25, 40)
gjrh.cyl(at(-27.4), .1, .1, .2, .3, 10); gjrh.cyl(at(-26.8), .1, .1, .2, .3, 10)
glab.box(lambda p: BAND(p), -MX + ET + .3, MX - ET - .3, 0., .03, 2.35, 3.05)
for x in (-29.0, -14.5, 0., 14.5, 29.0):
    grs.cyl(lambda p, x=x: PLATE((p[0] + x, p[1], p[2] + .9)), .3, .28, 0., .06, 24)
    grs.cyl(lambda p, x=x: PLATE((p[0] + x, p[1], p[2] + .9)), .28, .14, .06, .11, 24)
for row, c in enumerate((5.0, 6.15, 7.3)):
    for i in range(6 - (row % 2)):
        x = -13.0 - 2.1 * i - (1.05 if row % 2 else 0.)
        gjrh.cyl(lambda p, x=x, c=c: PLATE((p[0] + x, p[1], p[2] + c)), .48, .48, -.01, .012, 28)
gjr.build('rear_jacks', M['metal'], pivot); gjrh.build('rear_jack_holes', M['dark'], pivot)
gfu.build('rear_fuses', M['dark'], pivot); gso.build('rear_sockets', M['dark'], pivot)
gpin.build('rear_pins', M['metal'], pivot); gred.build('rear_fuse_red', M['fuse_red'], pivot)
ggry.build('rear_fuse_grey', M['fuse_grey'], pivot); gblu.build('rear_serial_plate', M['plate_blue'], pivot)
glab.build('rear_label_band', M['label'], pivot); grs.build('rear_screws', M['metal'], pivot)

# display angle for standalone viewers (the web page drives this rotation)
pivot.rotation_euler = (math.radians(64), 0, 0)

# ---------------------------------------------------------------- export
os.makedirs(OUT_DIR, exist_ok=True)
glb = os.path.join(OUT_DIR, 'model-d.glb')
blend = os.path.join(OUT_DIR, 'blender', 'model-d.blend')
os.makedirs(os.path.dirname(blend), exist_ok=True)
kw_export = dict(filepath=glb, export_format='GLB', use_selection=False, export_apply=True, export_extras=True, export_yup=True)
try:
    bpy.ops.export_scene.gltf(**kw_export)
except TypeError:
    kw_export.pop('export_extras', None)
    bpy.ops.export_scene.gltf(**kw_export)
# the web page loads an embedded glTF saved as .json (artifact hosting does not serve .glb)
with open(glb, 'rb') as fh: data = fh.read()
jlen = struct.unpack_from('<I', data, 12)[0]
doc = json.loads(data[20:20 + jlen])
blen = struct.unpack_from('<I', data, 20 + jlen)[0]
binchunk = data[28 + jlen:28 + jlen + blen]
doc['buffers'][0]['uri'] = 'data:application/octet-stream;base64,' + base64.b64encode(binchunk).decode()
with open(os.path.join(OUT_DIR, 'model-d.json'), 'w') as fh: json.dump(doc, fh, separators=(',', ':'))
bpy.ops.wm.save_as_mainfile(filepath=blend)

stats = {'objects': len([o for o in bpy.data.objects if o.type == 'MESH']),
         'verts': sum(len(o.data.vertices) for o in bpy.data.objects if o.type == 'MESH'),
         'tris': sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in bpy.data.objects if o.type == 'MESH'),
         'glb_bytes': os.path.getsize(glb), 'glb': glb, 'blend': blend}

# ---------------------------------------------------------------- preview renders
if RENDER:
    scene.render.engine = 'BLENDER_WORKBENCH'
    sh = scene.display.shading
    sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'
    for attr, val in (('show_shadows', True), ('show_cavity', True), ('show_specular_highlight', True)):
        try: setattr(sh, attr, val)
        except Exception: pass
    scene.render.resolution_x, scene.render.resolution_y = 1400, 900
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); link(cam)
    cam.data.sensor_fit = 'VERTICAL'; cam.data.angle = math.radians(26)
    tgt = bpy.data.objects.new('tgt', None); link(tgt)
    con = cam.constraints.new('TRACK_TO'); con.target = tgt; con.track_axis = 'TRACK_NEGATIVE_Z'; con.up_axis = 'UP_Y'
    scene.camera = cam
    views = {'front': ((0, 46, 128), (0, 12, 0)), 'three_quarter': ((70, 62, 104), (0, 11, 0)),
             'side': ((130, 22, 4), (0, 10, 0)), 'rear': ((-40, 52, -118), (0, 12, 0)),
             'front_left': ((-62, 34, 92), (-6, 12, 0))}
    stats['previews'] = []
    for name, (p, t) in views.items():
        cam.location = [v * .01 for v in B(*p)]
        tgt.location = [v * .01 for v in B(*t)]
        scene.render.filepath = os.path.join(OUT_DIR, 'blender', f'preview_{name}.png')
        bpy.ops.render.render(write_still=True)
        stats['previews'].append(scene.render.filepath)

print('MODEL_D_STATS ' + json.dumps(stats))
