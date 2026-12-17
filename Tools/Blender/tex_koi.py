"""F6 – Showa Sanshoku and Ogon (Yamabuki) textures on the shared koi UV, generated inside Blender.

Same layout, scales, fin rays and outputs as tex_kohaku.py (F4, approved); only the colour
pattern, metallic and smoothness change per variety.

Set VARIETY = 'Showa' or 'Ogon' (globals) before exec. Outputs (TEX_DIR):
T_Koi_<Variety>_01_BaseColor.png (RGBA, alpha = fin opacity), _Normal.png (OpenGL),
_Mask.png (URP MetallicGloss: R = metallic, A = smoothness).
Builds M_Koi_<Variety>_01_Body / _Fin and assigns them to SK_Koi_Base when ASSIGN is true.

UV layout (build_koi_base.py): body v 0..0.70 (v = 0.70 * t, t 0 nose .. 1 tail),
u = angle around the body (0 belly, 0.5 back, 0.25 / 0.75 the flanks).
Fin boxes in v 0.72..1, rows root (bottom) -> edge (top):
caudal u 0..0.30, dorsal 0.30..0.55, pectoral L 0.55..0.70, pectoral R 0.70..0.85,
pelvic L 0.85..0.925 / R 0.925..1.0 (v 0.72..0.86), anal 0.85..1.0 (v 0.87..1).
"""
import bpy, os, math
import numpy as np

G = globals()
VARIETY = G.get('VARIETY', 'Showa')
assert VARIETY in ('Showa', 'Ogon'), VARIETY
TEX_DIR = G.get('TEX_DIR') or os.path.join(os.path.dirname(bpy.data.filepath or '.'), 'textures')
RES = int(G.get('RES', 2048))
os.makedirs(TEX_DIR, exist_ok=True)

v, u = np.mgrid[0:RES, 0:RES].astype(np.float32) / (RES - 1)
t = v / 0.70
body = v < 0.70
fins = v >= 0.72
rowf = np.clip((v - 0.72) / 0.28, 0, 1)                       # fin root 0 .. edge 1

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

# ---------------- scales (identical to tex_kohaku.py) ----------------
ROWS, COLS = 40.0, 24.0                      # large, clearly readable scales (reference photo)
R = 0.78
cy = v * ROWS
row = np.floor(cy)
def local(r):
    cx = u * COLS - 0.5 * (r % 2)
    fx = cx - np.round(cx)
    fy = cy - (r + 0.5)
    return fx, fy
fx0, fy0 = local(row - 1)
fx1, fy1 = local(row)
d0 = np.sqrt(fx0 ** 2 + fy0 ** 2) / R
d1 = np.sqrt(fx1 ** 2 + fy1 ** 2) / R
top = d0 < 1.0
fx = np.where(top, fx0, fx1); fy = np.where(top, fy0, fy1); d = np.where(top, d0, d1)
# per-scale id -> small random tone, so each scale catches light a little differently (pearly look)
rsel = np.where(top, row - 1, row)
csel = np.round(u * COLS - 0.5 * (rsel % 2))
scale_rnd = np.abs(np.modf(np.sin(rsel * 12.9898 + csel * 78.233) * 43758.5453)[0]).astype(np.float32)
dome = np.clip((fy / R + 1) * 0.5, 0, 1) ** 1.5 * np.clip(1 - d ** 8, 0, 1)
headfade = np.clip((t - 0.15) / 0.06, 0, 1)
scale_h = np.where(body, dome * headfade, 0.0)
edge_band = np.clip(1 - np.abs(d - 0.92) / 0.08, 0, 1) * (fy > -0.05 * R)
# head details: gill cover (operculum) = a curved groove behind the eye, and a nostril in front of it
side_u = np.minimum(np.abs(u - 0.275), np.abs(u - 0.725))      # distance to each flank's eye line
gill_t = 0.205 - 0.18 * side_u ** 2 / 0.06                    # crescent, bowed toward the tail at mid-flank
gill = np.exp(-((t - gill_t) / 0.006) ** 2) * (side_u < 0.20) * np.clip(1 - side_u / 0.20, 0, 1) ** 0.5
nos = np.zeros_like(u)
for nu in (0.33, 0.67):
    nos = np.maximum(nos, np.exp(-(((u - nu) / 0.008) ** 2 + ((t - 0.068) / 0.006) ** 2)))
scale_edge = np.where(body, edge_band * headfade, 0.0)

var = fbm(5, 6)[..., None]
# rays: thin bony rays running root -> edge, splitting in two near the free edge (like real koi fins)
_r1 = (0.5 + 0.5 * np.cos(u * 2 * math.pi * 110)) ** 4
_r2 = (0.5 + 0.5 * np.cos(u * 2 * math.pi * 220)) ** 4
_split = np.clip((rowf - 0.55) / 0.25, 0, 1)
rays = _r1 * (1 - _split) + _r2 * _split
sheen = (0.035 * scale_h * (0.6 + 0.8 * scale_rnd))[..., None]          # lighter scale centres
pearl = np.stack([0.010 * scale_rnd, 0.004 * scale_rnd, 0.016 * (1 - scale_rnd)], -1) * body[..., None]

def blob(cu, ct, ru, rt, seed, soft_front=0.10, soft_back=0.03, warp=0.35):
    """Soft-edged patch in body space; crisp rear edge (kiwa), soft front edge (sashi)."""
    n = vnoise(14, 100 + seed) - 0.5
    du = (u - cu + 0.5) % 1.0 - 0.5                     # wraps around the body
    dd = np.sqrt((du / ru) ** 2 + ((t - ct) / rt) ** 2) + n * warp
    front = t < ct
    soft = np.where(front, soft_front, soft_back)
    m = np.clip((1 - dd) / soft, 0, 1)
    return np.where(front, m * (1 - 0.45 * scale_edge * (1 - m)), m) * body

WHITE = np.array([0.87, 0.86, 0.82], np.float32)      # lookdev: under 0.9 so scales keep their shape

if VARIETY == 'Showa':
    # Showa Sanshoku: sumi (black) is the base colour and wraps down past the lateral line;
    # hi (red) on the head with a dark diagonal stripe (menware) and in patches along the back;
    # white (shiroji) in between; black at the root of each pectoral fin (motoguro).
    RED = np.array([0.76, 0.055, 0.028], np.float32)
    SUMI = np.array([0.018, 0.020, 0.024], np.float32)

    hi = np.maximum.reduce([
        blob(0.50, 0.07, 0.20, 0.075, 11, warp=0.25),        # head
        blob(0.40, 0.33, 0.17, 0.085, 12, warp=0.55),                    # shoulder, left of the spine
        blob(0.56, 0.55, 0.16, 0.080, 13, warp=0.55),                    # mid back, right
        blob(0.48, 0.82, 0.12, 0.050, 14, warp=0.55),                    # before the tail
    ])
    white = np.maximum.reduce([
        blob(0.56, 0.21, 0.12, 0.045, 21, 0.05, 0.05, 0.6),   # white between head and shoulder
        blob(0.47, 0.70, 0.10, 0.040, 23, 0.05, 0.05, 0.6),
    ])
    # sumi: big organic patches from low-frequency noise, biased toward the back and flanks and
    # thinning toward the belly, so the black wraps down the sides like a real Showa
    side = np.abs(u - 0.5)                                    # 0 spine .. 0.5 belly
    bias = np.clip(1 - np.abs(side - 0.16) / 0.30, 0, 1) * 0.30 - np.clip((side - 0.36) / 0.10, 0, 1) * 0.35
    field = 0.60 * vnoise(11, 31, 9) + 0.28 * vnoise(22, 32, 18) + 0.12 * vnoise(44, 33, 36) + bias
    sumi = np.clip((field - G.get('SUMI_TH', 0.63)) / 0.035, 0, 1) * body * np.clip((t - 0.15) / 0.04, 0, 1) * np.clip((0.97 - t) / 0.06, 0, 1)
    # menware: diagonal sumi stripe splitting the red head (from behind one eye toward the nose)
    head = body & (t < 0.16)
    du = (u - 0.5)
    stripe = np.exp(-((du - (0.11 - 0.9 * t)) / 0.022) ** 2) * np.clip((t - 0.025) / 0.03, 0, 1)
    menware = np.where(head, np.clip(stripe * 1.3, 0, 1), 0)
    # white areas stay clean; red keeps some sumi crossing it (Showa sumi runs through the hi)
    sumi_all = np.maximum(sumi * (1 - white) * (1 - 0.75 * hi), menware)
    # sumi sits under the scales: let the white scale edges show faintly through the black
    sumi_all = sumi_all * (1 - 0.18 * scale_edge * (1 - sumi))
    white_c = WHITE * (0.96 + 0.06 * var) - 0.07 * scale_edge[..., None] + sheen + pearl
    red_c = RED * (0.88 + 0.22 * var) * (1 - 0.14 * scale_edge[..., None]) + np.array([0.07, 0.01, 0.0]) * (scale_h * (0.5 + scale_rnd))[..., None]
    sumi_c = SUMI * (0.8 + 0.5 * var) + 0.03 * scale_edge[..., None] + 0.4 * sheen
    col = white_c * (1 - hi[..., None]) + red_c * hi[..., None]
    col = col * (1 - sumi_all[..., None]) + sumi_c * sumi_all[..., None]
    # fins: white with faint rays; motoguro on the pectorals; sumi streaks at the dorsal and tail roots
    MEMB = np.array([0.83, 0.86, 0.88], np.float32)
    fin_col = MEMB * (1 - rays[..., None]) + WHITE * 1.03 * rays[..., None] + 0.02 * var
    pect = fins & (u >= 0.55) & (u < 0.85)
    moto = np.where(pect, np.clip((0.45 - rowf) / 0.12 + 0.25 * (vnoise(9, 41) - 0.5), 0, 1), 0)
    dors = fins & (u >= 0.30) & (u < 0.55)
    dstreak = np.where(dors, np.clip((0.30 - rowf) / 0.15, 0, 1) * (vnoise(6, 42, 30) > 0.45), 0)
    caud = fins & (u < 0.30)
    cstreak = np.where(caud, np.clip((0.22 - rowf) / 0.12, 0, 1) * (vnoise(5, 43, 20) > 0.5), 0)
    finsumi = np.maximum.reduce([moto, dstreak * 0.9, cstreak * 0.8])[..., None]
    fin_col = fin_col * (1 - finsumi) + SUMI * 1.2 * finsumi
    col = np.where(fins[..., None], fin_col, col)
    metal = np.zeros_like(u)
    smooth = np.where(body, 0.56 - 0.18 * scale_edge + 0.06 * scale_h * scale_rnd - 0.05 * var[..., 0] + 0.06 * sumi_all, 0.50)
    fin_alpha_base = 0.80
else:
    # Ogon Yamabuki: one solid metallic yellow-gold, brightest along the back, clean head,
    # scale edges catching light (fukurin), glossy fins.
    GOLD = np.array([1.00, 0.74, 0.12], np.float32)
    DEEP = np.array([0.96, 0.54, 0.05], np.float32)
    back = np.clip(1 - np.abs(u - 0.5) / 0.30, 0, 1)                 # 1 on the spine
    belly_l = np.clip((np.abs(u - 0.5) - 0.30) / 0.15, 0, 1)
    g = DEEP + (GOLD - DEEP) * (0.55 + 0.45 * back[..., None]) * (0.95 + 0.1 * var)
    g = g * (1 - 0.18 * belly_l[..., None]) + np.array([0.06, 0.05, 0.03]) * belly_l[..., None]
    # fukurin: scale rims a touch lighter than the scale centres
    g = g + np.array([0.06, 0.05, 0.015]) * scale_edge[..., None]
    g = g + np.array([0.07, 0.05, 0.0]) * (scale_h * scale_rnd)[..., None]      # random scales glint brighter
    col = g
    fin_col = (GOLD * 0.92) * (1 - rays[..., None]) + GOLD * 1.04 * rays[..., None] + 0.02 * var
    col = np.where(fins[..., None], fin_col, col)
    metal = np.where(body, 0.62 - 0.12 * belly_l, 0.40)
    smooth = np.where(body, 0.74 - 0.10 * scale_edge - 0.04 * var[..., 0], 0.55)
    fin_alpha_base = 0.84

# faint lateral line
lat = np.exp(-((np.abs(u - 0.5) - 0.25) / 0.004) ** 2) * body * (t > 0.15) * (t < 0.95)
col = col * (1 - 0.06 * lat)[..., None]
col = col * (1 - (0.04 * gill + 0.30 * nos) * body)[..., None]   # faint gill-cover shadow, dark nostril

alpha = np.ones_like(u)
# leading ray (creature-artist): the first ray of the pectoral and dorsal fins is thick and opaque,
# and the fleshy fin root is opaque before the membrane clears toward the edge
lead = np.zeros_like(u)
for u0 in (0.30, 0.55, 0.70):                                   # dorsal, right and left pectoral boxes start at the front ray
    lead = np.maximum(lead, np.exp(-((u - u0 - 0.004) / 0.006) ** 2) * (u >= u0))
lead = np.where(fins, lead * np.clip(1.15 - rowf, 0, 1), 0)
froot = np.where(fins, np.clip(1 - rowf / 0.10, 0, 1), 0)
alpha = np.where(fins, np.clip(fin_alpha_base - 0.58 * rowf ** 1.3 + 0.30 * rays * (1 - 0.5 * rowf), 0.16, 1.0), alpha)
alpha = np.where(fins, np.maximum(alpha, np.maximum(0.95 * lead, froot)), alpha)
col = np.where(fins[..., None], col * (1 - 0.25 * lead[..., None]) + col.max(-1, keepdims=True) * 0.25 * lead[..., None], col)
if VARIETY == 'Showa':
    alpha = np.where(fins, np.maximum(alpha, finsumi[..., 0] * 0.95), alpha)   # black fin roots are opaque

# ---------------- normal map ----------------
h = scale_h * 1.0 + 0.15 * np.where(fins, rays * (1 - rowf), 0) + 0.35 * lead - 0.9 * gill * body - 0.7 * nos * body
gy, gx = np.gradient(h)
s = 2.2
nx, ny, nz = -gx * s * RES / 512, -gy * s * RES / 512, np.ones_like(h)
ln = np.sqrt(nx ** 2 + ny ** 2 + nz ** 2)
normal = np.stack([nx / ln, ny / ln, nz / ln], -1) * 0.5 + 0.5

mask_rgb = np.stack([metal, np.zeros_like(u), np.zeros_like(u)], -1)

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

P = 'T_Koi_%s_01_' % VARIETY
img_base = save(P + 'BaseColor', col, alpha)
img_nrm = save(P + 'Normal', normal, None, 'Non-Color')
img_mask = save(P + 'Mask', mask_rgb, smooth, 'Non-Color')

def build_mat(name, fin):
    if name in bpy.data.materials: bpy.data.materials.remove(bpy.data.materials[name])
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; n = nt.nodes; l = nt.links; b = n['Principled BSDF']
    tb = n.new('ShaderNodeTexImage'); tb.image = img_base
    tn = n.new('ShaderNodeTexImage'); tn.image = img_nrm
    tm = n.new('ShaderNodeTexImage'); tm.image = img_mask
    nm = n.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 0.45
    inv = n.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0
    sep = n.new('ShaderNodeSeparateColor')
    l.new(tb.outputs['Color'], b.inputs['Base Color'])
    l.new(tn.outputs['Color'], nm.inputs['Color']); l.new(nm.outputs['Normal'], b.inputs['Normal'])
    l.new(tm.outputs['Alpha'], inv.inputs[1]); l.new(inv.outputs['Value'], b.inputs['Roughness'])
    l.new(tm.outputs['Color'], sep.inputs['Color']); l.new(sep.outputs[0], b.inputs['Metallic'])
    if 'Coat Weight' in b.inputs:
        b.inputs['Coat Weight'].default_value = 0.0 if fin else 0.30; b.inputs['Coat Roughness'].default_value = 0.1
    if fin:
        l.new(tb.outputs['Alpha'], b.inputs['Alpha'])
        if 'Transmission Weight' in b.inputs: b.inputs['Transmission Weight'].default_value = 0.25
        try: m.surface_render_method = 'BLENDED'
        except Exception: pass
        try: m.use_backface_culling = False
        except Exception: pass
    elif 'Subsurface Weight' in b.inputs and VARIETY != 'Ogon':
        if 'Sheen Weight' in b.inputs: b.inputs['Sheen Weight'].default_value = 0.25; b.inputs['Sheen Tint'].default_value = (0.85, 0.9, 1.0, 1)
        b.inputs['Subsurface Weight'].default_value = 0.15; b.inputs['Subsurface Radius'].default_value = (0.004, 0.002, 0.001)
    return m

mb = build_mat('M_Koi_%s_01_Body' % VARIETY, False)
mf = build_mat('M_Koi_%s_01_Fin' % VARIETY, True)
ob = bpy.data.objects.get('SK_Koi_Base')
if ob and G.get('ASSIGN', True):
    ob.data.materials[0] = mb; ob.data.materials[1] = mf
result = {'variety': VARIETY, 'tex_dir': TEX_DIR, 'res': RES}
