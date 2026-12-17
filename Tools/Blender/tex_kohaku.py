"""F4 – Kohaku textures on the shared koi UV, generated inside Blender.

Outputs (TEX_DIR): T_Koi_Kohaku_01_BaseColor.png (RGBA, alpha = fin opacity),
T_Koi_Kohaku_01_Normal.png (tangent space, OpenGL / Unity convention),
T_Koi_Kohaku_01_Mask.png (Unity URP MetallicGloss: R = metallic, A = smoothness).
Then builds M_Koi_Kohaku_01_Body / _Fin on SK_Koi_Base if that object exists.

UV layout (from build_koi_base.py): body v 0..0.70 (v = 0.70 * t, t 0 nose .. 1 tail),
u = angle around the body (0 belly, 0.5 back); fins in v 0.72..1, each fin a box whose
rows run root (bottom) -> edge (top).
"""
import bpy, os, math
import numpy as np

G = globals()
TEX_DIR = G.get('TEX_DIR') or os.path.join(os.path.dirname(bpy.data.filepath or '.'), 'textures')
RES = int(G.get('RES', 2048))
os.makedirs(TEX_DIR, exist_ok=True)

v, u = np.mgrid[0:RES, 0:RES].astype(np.float32) / (RES - 1)
t = v / 0.70
body = v < 0.70
fins = v >= 0.72

def vnoise(scale, seed, sx=None):
    r = np.random.default_rng(seed)
    sx = sx or scale
    n = r.random((scale + 3, sx + 3)).astype(np.float32)
    xs = u * sx; ys = v * scale
    x0 = xs.astype(np.int32); y0 = ys.astype(np.int32); fx = xs - x0; fy = ys - y0
    fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy)
    x0 = x0 % sx; x1 = (x0 + 1) % sx                       # wrap around the body: no seam at u = 0 / 1
    a = n[y0, x0]; b = n[y0, x1]; c = n[y0 + 1, x0]; d = n[y0 + 1, x1]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy

def fbm(seed, base=8, oct=4):
    out = np.zeros_like(u); amp = 0.5; s = base
    for i in range(oct):
        out += amp * vnoise(s, seed + i); amp *= 0.5; s *= 2
    return out

# ---------------- scales: overlapping, staggered rows (reticulated net like real koi) ----------------
# Each row is offset by half a scale. A point is covered by the scale of its own row and maybe by the
# scale one row toward the head; the head-ward scale lies on top (scales overlap from head to tail),
# so only the rear, free arc of every scale is visible. That arc draws the diamond-shaped net.
ROWS, COLS = 40.0, 24.0                      # large, clearly readable scales (reference photo)                      # scale rows per unit v, scales around the body
R = 0.78                                     # scale radius in cell units
cy = v * ROWS
row = np.floor(cy)
def local(r):
    cx = u * COLS - 0.5 * (r % 2)
    fx = cx - np.round(cx)
    fy = cy - (r + 0.5)                      # >0 toward the tail
    return fx, fy
fx0, fy0 = local(row - 1)
fx1, fy1 = local(row)
d0 = np.sqrt(fx0 ** 2 + fy0 ** 2) / R
d1 = np.sqrt(fx1 ** 2 + fy1 ** 2) / R
top = d0 < 1.0                               # head-ward scale covers this point
fx = np.where(top, fx0, fx1); fy = np.where(top, fy0, fy1); d = np.where(top, d0, d1)
# per-scale id -> small random tone, so each scale catches light a little differently (pearly look)
rsel = np.where(top, row - 1, row)
csel = np.round(u * COLS - 0.5 * (rsel % 2))
scale_rnd = np.modf(np.sin(rsel * 12.9898 + csel * 78.233) * 43758.5453)[0]
scale_rnd = np.abs(scale_rnd).astype(np.float32)
# height: rises gently toward the free (rear) edge, then drops onto the next scale
dome = np.clip((fy / R + 1) * 0.5, 0, 1) ** 1.5 * np.clip(1 - d ** 8, 0, 1)
headfade = np.clip((t - 0.15) / 0.06, 0, 1)                       # koi heads have no scales
scale_h = np.where(body, dome * headfade, 0.0)
# visible free edge: thin band just inside the rear arc
edge_band = np.clip(1 - np.abs(d - 0.92) / 0.08, 0, 1) * (fy > -0.05 * R)
# head details: gill cover (operculum) = a curved groove behind the eye, and a nostril in front of it
side_u = np.minimum(np.abs(u - 0.275), np.abs(u - 0.725))      # distance to each flank's eye line
gill_t = 0.205 - 0.18 * side_u ** 2 / 0.06                    # crescent, bowed toward the tail at mid-flank
gill = np.exp(-((t - gill_t) / 0.006) ** 2) * (side_u < 0.20) * np.clip(1 - side_u / 0.20, 0, 1) ** 0.5
nos = np.zeros_like(u)
for nu in (0.33, 0.67):
    nos = np.maximum(nos, np.exp(-(((u - nu) / 0.008) ** 2 + ((t - 0.068) / 0.006) ** 2)))
scale_edge = np.where(body, edge_band * headfade, 0.0)

# ---------------- hi (red) patches: crisp rear edge (kiwa), soft front edge (sashi) ----------------
def hi_patch(cu, ct, ru, rt, seed):
    n = vnoise(14, 100 + seed) - 0.5
    d = np.sqrt(((u - cu) / ru) ** 2 + ((t - ct) / rt) ** 2) + n * 0.35
    front = t < ct                                # toward the head
    soft = np.where(front, 0.10, 0.03)
    m = np.clip((1 - d) / soft, 0, 1)
    # sashi: white scale tips overlapping the front of the red
    m = np.where(front, m * (1 - 0.45 * scale_edge * (1 - m)), m)
    return m * body

hi = np.maximum.reduce([hi_patch(0.5, 0.055, 0.11, 0.045, 1),
                        hi_patch(0.50, 0.34, 0.19, 0.13, 2),
                        hi_patch(0.47, 0.66, 0.15, 0.10, 3)])
# keep the belly white
belly = np.clip((np.abs(u - 0.5) - 0.30) / 0.06, 0, 1)
hi = hi * (1 - belly)

WHITE = np.array([0.87, 0.86, 0.82], np.float32)      # lookdev: under 0.9 so scales keep their shape
RED = np.array([0.78, 0.055, 0.03], np.float32)
var = fbm(5, 6)[..., None]
sheen = (0.035 * scale_h * (0.6 + 0.8 * scale_rnd))[..., None]          # lighter scale centres
pearl = np.stack([0.010 * scale_rnd, 0.004 * scale_rnd, 0.016 * (1 - scale_rnd)], -1) * body[..., None]
white = WHITE * (0.96 + 0.06 * var) - 0.07 * scale_edge[..., None] + sheen + pearl
red = RED * (0.88 + 0.22 * var) * (1 - 0.14 * scale_edge[..., None]) + np.array([0.07, 0.01, 0.0]) * (scale_h * (0.5 + scale_rnd))[..., None]
col = white * (1 - hi[..., None]) + red * hi[..., None]
# faint lateral line + slightly darker back of the head
lat = np.exp(-((np.abs(u - 0.5) - 0.25) / 0.004) ** 2) * body * (t > 0.15) * (t < 0.95)
col *= (1 - 0.06 * lat)[..., None]
col = col * (1 - (0.04 * gill + 0.30 * nos) * body)[..., None]   # faint gill-cover shadow, dark nostril

# ---------------- fins: rays + opacity fading to the edge ----------------
rowf = np.clip((v - 0.72) / 0.28, 0, 1)                       # root 0 .. edge 1 (within each box)
# rays: thin bony rays running root -> edge, splitting in two near the free edge (like real koi fins)
r1 = (0.5 + 0.5 * np.cos(u * 2 * math.pi * 110)) ** 4
r2 = (0.5 + 0.5 * np.cos(u * 2 * math.pi * 220)) ** 4
split = np.clip((rowf - 0.55) / 0.25, 0, 1)
rays = r1 * (1 - split) + r2 * split
MEMB = np.array([0.83, 0.86, 0.88], np.float32)                  # clear, faintly cool membrane
fin_col = MEMB * (1 - rays[..., None]) + WHITE * 1.03 * rays[..., None] + 0.02 * var
col = np.where(fins[..., None], fin_col, col)
alpha = np.ones_like(u)
# leading ray (creature-artist): the first ray of the pectoral and dorsal fins is thick and opaque,
# and the fleshy fin root is opaque before the membrane clears toward the edge
lead = np.zeros_like(u)
for u0 in (0.30, 0.55, 0.70):                                   # dorsal, right and left pectoral boxes start at the front ray
    lead = np.maximum(lead, np.exp(-((u - u0 - 0.004) / 0.006) ** 2) * (u >= u0))
lead = np.where(fins, lead * np.clip(1.15 - rowf, 0, 1), 0)
froot = np.where(fins, np.clip(1 - rowf / 0.10, 0, 1), 0)
alpha = np.where(fins, np.clip(0.80 - 0.58 * rowf ** 1.3 + 0.30 * rays * (1 - 0.5 * rowf), 0.16, 1.0), alpha)
alpha = np.where(fins, np.maximum(alpha, np.maximum(0.95 * lead, froot)), alpha)
col = np.where(fins[..., None], col * (1 - 0.25 * lead[..., None]) + col.max(-1, keepdims=True) * 0.25 * lead[..., None], col)

# ---------------- normal map ----------------
h = scale_h * 1.0 + 0.15 * np.where(fins, rays * (1 - rowf), 0) + 0.35 * lead - 0.9 * gill * body - 0.7 * nos * body
gy, gx = np.gradient(h)
s = 2.2
nx, ny, nz = -gx * s * RES / 512, -gy * s * RES / 512, np.ones_like(h)
ln = np.sqrt(nx ** 2 + ny ** 2 + nz ** 2)
normal = np.stack([nx / ln, ny / ln, nz / ln], -1) * 0.5 + 0.5

# ---------------- mask: R metallic, A smoothness ----------------
smooth = np.where(body, 0.56 - 0.18 * scale_edge + 0.06 * scale_h * scale_rnd - 0.05 * var[..., 0], 0.50)
mask = np.zeros((RES, RES, 4), np.float32); mask[..., 3] = smooth

def save(name, rgb, a=None, colorspace='sRGB'):
    path = os.path.join(TEX_DIR, name + '.png')
    if name in bpy.data.images: bpy.data.images.remove(bpy.data.images[name])
    im = bpy.data.images.new(name, RES, RES, alpha=True)
    im.colorspace_settings.name = colorspace
    px = np.ones((RES, RES, 4), np.float32)
    px[..., :3] = np.clip(rgb[..., :3], 0, 1)
    if a is not None: px[..., 3] = np.clip(a, 0, 1)
    im.pixels.foreach_set(px.ravel())
    im.filepath_raw = path; im.file_format = 'PNG'; im.save()
    return im

img_base = save('T_Koi_Kohaku_01_BaseColor', col, alpha)
img_nrm = save('T_Koi_Kohaku_01_Normal', normal, None, 'Non-Color')
img_mask = save('T_Koi_Kohaku_01_Mask', mask[..., :3], mask[..., 3], 'Non-Color')

# ---------------- materials ----------------
def build_mat(name, fin):
    if name in bpy.data.materials: bpy.data.materials.remove(bpy.data.materials[name])
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; n = nt.nodes; l = nt.links; b = n['Principled BSDF']
    tb = n.new('ShaderNodeTexImage'); tb.image = img_base
    tn = n.new('ShaderNodeTexImage'); tn.image = img_nrm
    tm = n.new('ShaderNodeTexImage'); tm.image = img_mask
    nm = n.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 0.45
    inv = n.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0
    l.new(tb.outputs['Color'], b.inputs['Base Color'])
    l.new(tn.outputs['Color'], nm.inputs['Color']); l.new(nm.outputs['Normal'], b.inputs['Normal'])
    l.new(tm.outputs['Alpha'], inv.inputs[1]); l.new(inv.outputs['Value'], b.inputs['Roughness'])
    if 'Coat Weight' in b.inputs:
        b.inputs['Coat Weight'].default_value = 0.0 if fin else 0.30; b.inputs['Coat Roughness'].default_value = 0.1
    if fin:
        l.new(tb.outputs['Alpha'], b.inputs['Alpha'])
        if 'Transmission Weight' in b.inputs: b.inputs['Transmission Weight'].default_value = 0.25
        try: m.surface_render_method = 'BLENDED'
        except Exception: pass
        try: m.use_backface_culling = False
        except Exception: pass
    elif 'Subsurface Weight' in b.inputs:
        if 'Sheen Weight' in b.inputs: b.inputs['Sheen Weight'].default_value = 0.25; b.inputs['Sheen Tint'].default_value = (0.85, 0.9, 1.0, 1)
        b.inputs['Subsurface Weight'].default_value = 0.15; b.inputs['Subsurface Radius'].default_value = (0.004, 0.002, 0.001)
    return m

mb = build_mat('M_Koi_Kohaku_01_Body', False)
mf = build_mat('M_Koi_Kohaku_01_Fin', True)
ob = bpy.data.objects.get('SK_Koi_Base')
if ob:
    ob.data.materials[0] = mb; ob.data.materials[1] = mf
result = {'tex_dir': TEX_DIR, 'res': RES}
