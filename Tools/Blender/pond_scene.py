"""KOI POND preview scene: three MVP koi (Kohaku, Showa Sanshoku, Ogon) in a daylight pond.

Run inside Blender:  exec(open(r'<this file>').read())
Needs build_koi_base.py in the same folder. Patterns are painted procedurally on the shared UV.
"""
import bpy, math, os, random
import numpy as np
from mathutils import Vector

HERE = globals().get('KOI_DIR') or os.path.dirname(os.path.abspath(__file__))
RENDER_DIR = globals().get('RENDER_DIR') or os.path.join(os.path.dirname(HERE), 'renders')
os.makedirs(RENDER_DIR, exist_ok=True)
random.seed(7)

# ---------------- clean scene ----------------
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
for coll in (bpy.data.meshes, bpy.data.materials, bpy.data.images, bpy.data.lights, bpy.data.cameras):
    for d in list(coll):
        if d.users == 0:
            coll.remove(d)
scene = bpy.context.scene

# ---------------- base mesh ----------------
g = {'KOI_LIVE': True, 'OUT': RENDER_DIR, '__name__': 'koi_build'}
exec(open(os.path.join(HERE, 'build_koi_base.py'), encoding='utf-8').read(), g)
base = bpy.data.objects['SK_Koi_Base']

# ---------------- pattern textures (numpy, on shared UV) ----------------
RES = 1024
vv, uu = np.mgrid[0:RES, 0:RES].astype(np.float32) / (RES - 1)   # vv rows = V, uu cols = U
t = vv / 0.70                                                    # body length param (0 nose .. 1 tail)
body = vv < 0.70
rng = np.random.default_rng(3)

def smooth_noise(scale, seed):
    r = np.random.default_rng(seed)
    n = r.random((scale + 3, scale + 3)).astype(np.float32)
    xs = uu * scale; ys = vv * scale
    x0 = xs.astype(int); y0 = ys.astype(int); fx = xs - x0; fy = ys - y0
    fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy)
    a = n[y0, x0]; b = n[y0, x0 + 1]; c = n[y0 + 1, x0]; d = n[y0 + 1, x0 + 1]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy

N1 = smooth_noise(24, 1) * 0.6 + smooth_noise(60, 2) * 0.4

def blob(cu, ct, ru, rt, wobble=0.35, seed=0):
    """soft-edged patch in (u, t) space; returns 0..1 mask"""
    n = smooth_noise(18, 10 + seed)
    d = np.sqrt(((uu - cu) / ru) ** 2 + ((t - ct) / rt) ** 2) + (n - 0.5) * wobble
    return np.clip((1.0 - d) / 0.06, 0, 1) * body

def stripe(u0, t0, u1, t1, w):
    p = np.stack([uu, t], -1); a = np.array([u0, t0], np.float32); b = np.array([u1, t1], np.float32)
    ab = b - a; h = np.clip(((p - a) @ ab) / (ab @ ab), 0, 1)
    d = np.linalg.norm(p - (a + h[..., None] * ab), axis=-1)
    return np.clip((w - d) / 0.01, 0, 1) * body

def finrow():  # 0 at fin root, 1 at fin edge (fins live in v 0.72..1 with rows along v in each box)
    return np.clip((vv - 0.72) / 0.28, 0, 1)

def lerp(c0, c1, m):
    return c0 * (1 - m[..., None]) + c1 * m[..., None]

def col(*rgb): return np.array(rgb, np.float32)

WHITE, RED, BLACK = col(0.92, 0.90, 0.85), col(0.72, 0.06, 0.03), col(0.015, 0.015, 0.018)
GOLD = col(0.95, 0.66, 0.16)

def kohaku():
    img = np.broadcast_to(WHITE, (RES, RES, 3)).copy()
    hi = np.maximum.reduce([blob(0.5, 0.055, 0.11, 0.045, seed=1),
                            blob(0.50, 0.34, 0.19, 0.13, seed=2),
                            blob(0.47, 0.66, 0.15, 0.10, seed=3)])
    img = lerp(img, RED * (0.9 + 0.2 * N1[..., None]), hi)
    img = lerp(img, WHITE * 0.97, finrow() * (vv >= 0.72))
    return img

def showa():
    img = np.broadcast_to(BLACK, (RES, RES, 3)).copy()
    red = np.maximum.reduce([blob(0.5, 0.06, 0.20, 0.07, 0.25, 4), blob(0.40, 0.32, 0.12, 0.09, seed=5),
                             blob(0.58, 0.56, 0.11, 0.08, seed=6)])
    wht = np.maximum.reduce([blob(0.63, 0.22, 0.08, 0.07, seed=7), blob(0.55, 0.42, 0.07, 0.06, seed=8),
                             blob(0.40, 0.72, 0.06, 0.08, seed=9), blob(0.28, 0.50, 0.07, 0.10, seed=11)])
    img = lerp(img, RED * (0.9 + 0.2 * N1[..., None]), red)
    img = lerp(img, WHITE, wht)
    img = lerp(img, BLACK, stripe(0.56, 0.0, 0.46, 0.12, 0.018))            # menware
    fins = vv >= 0.72
    r = finrow()
    moto = np.clip((r - 0.30) / 0.15, 0, 1)                                 # black root -> white
    finc = lerp(BLACK, WHITE * 0.95, moto)
    pect = fins & (uu >= 0.55) & (uu < 0.85)
    img[pect] = finc[pect]
    other = fins & ~pect
    img[other] = lerp(BLACK, WHITE * 0.9, np.clip(r * 1.6, 0, 1))[other]
    return img

def ogon():
    img = np.broadcast_to(GOLD, (RES, RES, 3)).copy()
    img = img * (0.92 + 0.16 * N1[..., None])
    return img

def to_image(name, arr):
    if name in bpy.data.images:
        bpy.data.images.remove(bpy.data.images[name])
    im = bpy.data.images.new(name, RES, RES, alpha=False)
    rgba = np.ones((RES, RES, 4), np.float32); rgba[..., :3] = np.clip(arr, 0, 1)
    im.pixels.foreach_set(rgba.ravel())
    im.pack()
    return im

# ---------------- materials ----------------
def koi_material(name, img, metallic=0.0, rough=0.32, fin=False):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nodes = nt.nodes; links = nt.links
    b = nodes['Principled BSDF']
    tex = nodes.new('ShaderNodeTexImage'); tex.image = img; tex.interpolation = 'Cubic'
    links.new(tex.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Metallic'].default_value = metallic
    b.inputs['Roughness'].default_value = rough
    if 'Coat Weight' in b.inputs:
        b.inputs['Coat Weight'].default_value = 0.0 if fin else 0.5
        b.inputs['Coat Roughness'].default_value = 0.08
    if 'Subsurface Weight' in b.inputs and not metallic:
        b.inputs['Subsurface Weight'].default_value = 0.12
        b.inputs['Subsurface Radius'].default_value = (0.004, 0.002, 0.001)
    if fin:
        b.inputs['Alpha'].default_value = 0.72
        if 'Transmission Weight' in b.inputs: b.inputs['Transmission Weight'].default_value = 0.35
        try: m.surface_render_method = 'BLENDED'
        except Exception: pass
    else:
        # scales: fine voronoi bump on UV
        uv = nodes.new('ShaderNodeTexCoord')
        mp = nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (70, 110, 1)
        vor = nodes.new('ShaderNodeTexVoronoi'); vor.feature = 'DISTANCE_TO_EDGE'
        bump = nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.12; bump.inputs['Distance'].default_value = 0.0004
        links.new(uv.outputs['UV'], mp.inputs['Vector']); links.new(mp.outputs['Vector'], vor.inputs['Vector'])
        links.new(vor.outputs['Distance'], bump.inputs['Height']); links.new(bump.outputs['Normal'], b.inputs['Normal'])
    return m

def eye_material():
    m = bpy.data.materials.new('M_Koi_Eye_Wet'); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.01, 0.01, 0.012, 1); b.inputs['Roughness'].default_value = 0.05
    if 'Coat Weight' in b.inputs: b.inputs['Coat Weight'].default_value = 1.0
    return m

EYE = eye_material()
FISH = [
    ('Koi_Kohaku', kohaku(), 0.0, 0.30),
    ('Koi_Showa', showa(), 0.0, 0.28),
    ('Koi_Ogon', ogon(), 0.85, 0.22),
]

# poses in the pond: (x, y, z, heading deg, bend deg, scale)
POSES = [(-0.05, 0.10, -0.13, 205, 28, 1.00),
         (0.30, -0.22, -0.19, 120, -22, 0.92),
         (-0.38, -0.30, -0.16, 70, 18, 0.85)]

fish_objs = []
for (name, arr, metal, rough), (x, y, z, hd, bend, sc) in zip(FISH, POSES):
    img = to_image('T_' + name + '_BaseColor', arr)
    ob = base.copy(); ob.data = base.data.copy(); ob.name = name
    scene.collection.objects.link(ob)
    ob.data.materials.clear()
    ob.data.materials.append(koi_material('M_' + name + '_Body', img, metal, rough))
    ob.data.materials.append(koi_material('M_' + name + '_Fin', img, metal * 0.6, 0.35, fin=True))
    ob.data.materials.append(EYE)
    # gentle swimming curve
    piv = bpy.data.objects.new(name + '_BendAxis', None); scene.collection.objects.link(piv)
    piv.parent = ob; piv.rotation_euler = (0, 0, math.radians(90))
    md = ob.modifiers.new('SwimBend', 'SIMPLE_DEFORM'); md.deform_method = 'BEND'
    md.origin = piv; md.deform_axis = 'Z'; md.angle = math.radians(bend)
    ob.location = (x, y, z); ob.rotation_euler = (0, 0, math.radians(hd)); ob.scale = (sc, sc, sc)
    fish_objs.append(ob)
base.hide_render = True; base.hide_viewport = True

# ---------------- pond ----------------
def add_plane(name, size, z, mat):
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, z))
    p = bpy.context.active_object; p.name = name; p.scale = (size[0], size[1], 1)
    p.data.materials.append(mat); return p

# bottom: pebbles + moss
mb = bpy.data.materials.new('M_Pond_Bottom'); mb.use_nodes = True
nt = mb.node_tree; n = nt.nodes; l = nt.links; b = n['Principled BSDF']
tc = n.new('ShaderNodeTexCoord')
vor = n.new('ShaderNodeTexVoronoi'); vor.inputs['Scale'].default_value = 140; vor.inputs['Randomness'].default_value = 0.9
noi = n.new('ShaderNodeTexNoise'); noi.inputs['Scale'].default_value = 14; noi.inputs['Detail'].default_value = 6
ramp = n.new('ShaderNodeValToRGB')
ramp.color_ramp.elements[0].color = (0.05, 0.05, 0.04, 1); ramp.color_ramp.elements[1].color = (0.30, 0.27, 0.21, 1)
moss = n.new('ShaderNodeValToRGB')
moss.color_ramp.elements[0].position = 0.45; moss.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1)
moss.color_ramp.elements[1].position = 0.65; moss.color_ramp.elements[1].color = (1, 1, 1, 1)
mix = n.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.inputs['B'].default_value = (0.05, 0.10, 0.03, 1)
bmp = n.new('ShaderNodeBump'); bmp.inputs['Strength'].default_value = 0.6
l.new(tc.outputs['Object'], vor.inputs['Vector']); l.new(tc.outputs['Object'], noi.inputs['Vector'])
l.new(vor.outputs['Color'], ramp.inputs['Fac']); l.new(noi.outputs['Fac'], moss.inputs['Fac'])
l.new(moss.outputs['Color'], mix.inputs['Factor']); l.new(ramp.outputs['Color'], mix.inputs['A'])
shade = n.new('ShaderNodeMapRange'); shade.inputs['From Max'].default_value = 0.55
shade.inputs['To Min'].default_value = 1.0; shade.inputs['To Max'].default_value = 0.25
dark = n.new('ShaderNodeMix'); dark.data_type = 'RGBA'; dark.blend_type = 'MULTIPLY'; dark.inputs['Factor'].default_value = 1.0
inv = n.new('ShaderNodeMapRange'); inv.inputs['From Max'].default_value = 0.55; inv.inputs['To Min'].default_value = 0.0; inv.inputs['To Max'].default_value = 1.0
l.new(vor.outputs['Distance'], shade.inputs['Value']); l.new(vor.outputs['Distance'], inv.inputs['Value'])
l.new(mix.outputs['Result'], dark.inputs['A']); l.new(shade.outputs['Result'], dark.inputs['B'])
l.new(dark.outputs['Result'], b.inputs['Base Color']); l.new(inv.outputs['Result'], bmp.inputs['Height'])
l.new(bmp.outputs['Normal'], b.inputs['Normal']); b.inputs['Roughness'].default_value = 0.8
add_plane('Pond_Bottom', (6.0, 4.5), -0.38, mb)

# water surface
mw = bpy.data.materials.new('M_Pond_Water'); mw.use_nodes = True
nt = mw.node_tree; n = nt.nodes; l = nt.links; b = n['Principled BSDF']
b.inputs['Base Color'].default_value = (0.45, 0.78, 0.72, 1)
b.inputs['Roughness'].default_value = 0.02; b.inputs['IOR'].default_value = 1.333
b.inputs['Transmission Weight'].default_value = 1.0
tc = n.new('ShaderNodeTexCoord')
wav = n.new('ShaderNodeTexNoise'); wav.inputs['Scale'].default_value = 9; wav.inputs['Detail'].default_value = 3
bmp = n.new('ShaderNodeBump'); bmp.inputs['Strength'].default_value = 0.06
l.new(tc.outputs['Object'], wav.inputs['Vector']); l.new(wav.outputs['Fac'], bmp.inputs['Height'])
l.new(bmp.outputs['Normal'], b.inputs['Normal'])
try:
    mw.surface_render_method = 'BLENDED'
    mw.use_raytrace_refraction = True
except Exception:
    pass
add_plane('Pond_Water', (6.0, 4.5), 0.0, mw)

# lily pads + a few stones at the rim
mpad = bpy.data.materials.new('M_LilyPad'); mpad.use_nodes = True
pb = mpad.node_tree.nodes['Principled BSDF']
pb.inputs['Base Color'].default_value = (0.025, 0.11, 0.02, 1); pb.inputs['Roughness'].default_value = 0.45
if 'Specular IOR Level' in pb.inputs: pb.inputs['Specular IOR Level'].default_value = 0.15
for (x, y, r, rot) in [(0.62, 0.38, 0.11, 20), (0.78, 0.18, 0.08, 140), (-0.70, 0.45, 0.10, 260), (0.48, 0.55, 0.06, 80)]:
    bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=r, depth=0.004, location=(x, y, 0.004))
    pad = bpy.context.active_object; pad.name = 'LilyPad'; pad.rotation_euler = (0, 0, math.radians(rot))
    pad.data.materials.append(mpad)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='DESELECT'); bpy.ops.object.mode_set(mode='OBJECT')
    for v in pad.data.vertices:  # notch
        a = math.atan2(v.co.y, v.co.x)
        if abs(a) < 0.18 and v.co.length > 1e-4: v.co.x *= 0.05; v.co.y *= 0.05

mstone = bpy.data.materials.new('M_Stone'); mstone.use_nodes = True
sb = mstone.node_tree.nodes['Principled BSDF']; sb.inputs['Base Color'].default_value = (0.16, 0.155, 0.14, 1)
sb.inputs['Roughness'].default_value = 0.9
for (x, y, s) in [(-1.35, 0.95, 0.28), (1.40, -0.75, 0.32), (-1.5, -0.55, 0.22), (1.3, 1.05, 0.2)]:
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=s, location=(x, y, -0.05))
    st = bpy.context.active_object; st.name = 'Stone'; st.scale = (1.3, 1.0, 0.55)
    for v in st.data.vertices: v.co *= 0.85 + 0.3 * random.random()
    st.data.materials.append(mstone); bpy.ops.object.shade_smooth()

# ---------------- light & world ----------------
world = bpy.data.worlds.new('Japanese_Daylight'); scene.world = world; world.use_nodes = True
wn = world.node_tree.nodes; bg = wn['Background']
try:
    sky = wn.new('ShaderNodeTexSky')
    try: sky.sky_type = 'NISHITA'
    except Exception: pass
    sky.sun_elevation = math.radians(48); sky.sun_rotation = math.radians(35)
    world.node_tree.links.new(sky.outputs['Color'], bg.inputs['Color']); bg.inputs['Strength'].default_value = 0.18
except Exception:
    bg.inputs['Color'].default_value = (0.75, 0.86, 0.95, 1)
sun = bpy.data.objects.new('Sun', bpy.data.lights.new('Sun', 'SUN'))
sun.data.energy = 3.2; sun.data.angle = math.radians(1.5); sun.data.color = (1.0, 0.97, 0.9)
sun.rotation_euler = (math.radians(42), 0, math.radians(35)); scene.collection.objects.link(sun)

# ---------------- cameras ----------------
def make_cam(name, loc, target, lens):
    c = bpy.data.objects.new(name, bpy.data.cameras.new(name)); scene.collection.objects.link(c)
    c.location = loc; c.data.lens = lens
    c.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return c
camA = make_cam('Camera_A', (0.05, -1.25, 0.85), (0, -0.02, -0.15), 36)     # ~34 deg down, from the pond edge
camTop = make_cam('Camera_Top', (0.0, -0.25, 1.55), (0, -0.08, -0.15), 45)

# ---------------- render ----------------
scene.render.engine = 'CYCLES'
prefs = bpy.context.preferences.addons.get('cycles')
dev = 'CPU'
if prefs:
    cp = prefs.preferences
    for kind in ('OPTIX', 'CUDA', 'HIP', 'ONEAPI', 'METAL'):
        try:
            cp.compute_device_type = kind; cp.refresh_devices()
            if any(d.type == kind for d in cp.devices):
                for d in cp.devices: d.use = True
                dev = 'GPU'; break
        except Exception:
            continue
scene.cycles.device = dev
scene.cycles.samples = int(globals().get('SAMPLES', 96)); scene.cycles.use_denoising = True
scene.cycles.max_bounces = 8; scene.cycles.transmission_bounces = 8; scene.cycles.transparent_max_bounces = 12
scene.render.resolution_x, scene.render.resolution_y = 1600, 1000
scene.render.resolution_percentage = int(globals().get('PCT', 100))
scene.view_settings.view_transform = 'AgX' if 'AgX' in [v for v in ('AgX',)] else 'Filmic'
scene.view_settings.exposure = -0.3
try: scene.view_settings.look = 'AgX - Medium High Contrast'
except Exception: pass

RENDER = globals().get('DO_RENDER', True)
outs = []
if RENDER:
    for cam, fname in ((camA, 'koi_pond_cameraA.png'), (camTop, 'koi_pond_top.png')):
        scene.camera = cam
        scene.render.filepath = os.path.join(RENDER_DIR, fname)
        bpy.ops.render.render(write_still=True)
        outs.append(scene.render.filepath)
scene.camera = camA
result = {'device': dev, 'renders': outs}
