import bpy, bmesh, math, sys
from mathutils import Vector

KOI_LIVE = globals().get('KOI_LIVE', False)
OUT = globals().get('OUT', sys.argv[-1] if sys.argv[-1].startswith('/') else '/home/user/out')
if not KOI_LIVE:
    bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'; scene.unit_settings.scale_length = 1.0

Y0, Y1 = -0.25, 0.17          # nose .. tail peduncle (body length 0.42 m, total ~0.52 m)
W = 0.05                     # max half-width
N, M = 46, 24                 # rings, verts per ring

TC = 0.05                     # blunt, rounded snout (koi have no pointed nose)
def halfw(t):
    if 0 < t < TC:
        return _halfw(TC) * math.sqrt(1 - (1 - t / TC) ** 2)
    return _halfw(t)

def _halfw(t):
    if t <= 0.36:
        x = t / 0.36
        return W * (0.18 + 0.82 * math.sin(math.pi / 2 * x) ** 0.75) if t > 0 else 0.0
    x = (t - 0.36) / 0.64
    return W * (1 - 0.84 * x ** 1.5)

def halfh(t):  # taller than wide, slightly
    return (1.12 + 0.30 * min(1, t / 0.35)) * halfw(t)   # deeper body, high back (reference photo)

def zc(t):     # back line higher than belly; head slopes down to the snout
    d = max(0.0, 1 - t / 0.16)
    return 0.16 * halfh(t) - 0.014 * d * d      # forehead slopes down to a blunt snout

def ypos(t): return Y0 + (Y1 - Y0) * t

bm = bmesh.new()
uv = bm.loops.layers.uv.new('UVMap')
mat_idx = {}

def add_face(vs, uvs, mi):
    f = bm.faces.new(vs)
    f.material_index = mi
    for l, (u, v) in zip(f.loops, uvs):
        l[uv].uv = (u, v)
    return f

# ---------- body ----------
ts = [(i / N) ** 1.3 for i in range(N + 1)]   # denser rings at the head
rings = []
for i, t in enumerate(ts):
    if i == 0:
        rings.append([bm.verts.new((0, Y0, zc(0)))]); continue
    ring = []
    for j in range(M):
        a = 2 * math.pi * j / M          # a=0 at belly, pi at back
        x = math.sin(a) * halfw(t)
        z = zc(t) - math.cos(a) * halfh(t)
        # fuller belly, slightly flatter back
        if math.cos(a) > 1e-9: x *= 1.04
        ring.append(bm.verts.new((x, ypos(t), z)))
    rings.append(ring)
VB = 0.70
def buv(j, i):
    return (j / M, ts[i] * VB)
for i in range(1, N + 1):
    r0, r1 = rings[i - 1], rings[i]
    for j in range(M):
        j2 = (j + 1) % M
        if i == 1:
            add_face([r0[0], r1[j], r1[j2]] if False else [r0[0], r1[j2], r1[j]],
                     [((j + .5) / M, 0), (( j + 1) / M, ts[1] * VB), (j / M, ts[1] * VB)], 0)
        else:
            add_face([r0[j], r0[j2], r1[j2], r1[j]],
                     [buv(j, i - 1), ((j + 1) / M, ts[i - 1] * VB), ((j + 1) / M, ts[i] * VB), buv(j, i)], 0)
# tail cap (small, hidden under caudal root)
cap = rings[-1]
c = bm.verts.new((0, Y1, zc(1)))
for j in range(M):
    j2 = (j + 1) % M
    add_face([cap[j], cap[j2], c], [(0.99, 0.69), (0.995, 0.69), (0.995, 0.695)], 0)

# ---------- fins: grid between root polyline and edge polyline ----------
def resample(pts, n):
    L = [0.0]
    for a, b in zip(pts, pts[1:]): L.append(L[-1] + (Vector(b) - Vector(a)).length)
    out = []
    for k in range(n):
        s = L[-1] * k / (n - 1)
        for q in range(len(pts) - 1):
            if L[q + 1] >= s - 1e-9:
                seg = L[q + 1] - L[q] or 1
                f = (s - L[q]) / seg
                out.append(Vector(pts[q]).lerp(Vector(pts[q + 1]), f)); break
    return out

def fin(root, edge, rows, cols, box, mi=1, ruffle=0.0, waves=3.0):
    R = resample(root, cols + 1); E = resample(edge, cols + 1)
    # soft ruffle: the fin membrane waves gently between the rays, more toward the free edge
    mc = cols // 2
    nrm = (R[-1] - R[0]).cross(E[mc] - R[mc])
    nrm = nrm.normalized() if nrm.length > 1e-9 else Vector((0, 0, 0))
    def pt(r, c):
        f = r / rows
        return R[c].lerp(E[c], f) + nrm * (ruffle * f ** 1.5 * math.sin(2 * math.pi * waves * c / cols))
    grid = [[bm.verts.new(pt(r, c)) for c in range(cols + 1)] for r in range(rows + 1)]
    u0, v0, u1, v1 = box
    def fu(r, c): return (u0 + (u1 - u0) * c / cols, v0 + (v1 - v0) * r / rows)
    for r in range(rows):
        for c in range(cols):
            add_face([grid[r][c], grid[r][c + 1], grid[r + 1][c + 1], grid[r + 1][c]],
                     [fu(r, c), fu(r, c + 1), fu(r + 1, c + 1), fu(r + 1, c)], mi)

def bodypt(t, a, inset=0.92):
    return (math.sin(a) * halfw(t) * inset, ypos(t), zc(t) - math.cos(a) * halfh(t) * inset)

# caudal (vertical, forked)
zt = zc(1)
fin([(0, Y1 - 0.01, zt + 0.024), (0, Y1 - 0.01, zt - 0.024)],
    [(0, 0.218, zt + 0.070), (0, 0.262, zt + 0.098), (0, 0.300, zt + 0.104), (0, 0.282, zt + 0.050),
     (0, 0.246, zt),
     (0, 0.282, zt - 0.050), (0, 0.300, zt - 0.104), (0, 0.262, zt - 0.098), (0, 0.218, zt - 0.070)],
    6, 18, (0.0, 0.72, 0.30, 1.0), ruffle=0.004, waves=4)
# dorsal (vertical): starts at the highest point of the back, tall leading rays with a rounded
# front corner, then the edge slopes down toward the peduncle (Kodama anatomy reference)
DT = [0.30, 0.35, 0.41, 0.48, 0.55, 0.62, 0.69, 0.76]
dr = [bodypt(t, math.pi, 0.97) for t in DT]
DH = [(0.050, 0.020), (0.058, 0.014), (0.052, 0.010), (0.042, 0.008), (0.032, 0.006),
      (0.022, 0.004), (0.012, 0.002), (0.002, 0.0)]     # (height, backward sweep)
de = [(0, r[1] + sw, r[2] + h) for r, (h, sw) in zip(dr, DH)]
fin(dr, de, 4, 16, (0.30, 0.72, 0.55, 1.0), ruffle=0.0025, waves=4)

def fan(side, t0, t1, a, R, droop, sweep, rows, cols, box, spread=(-10, 115), ruffle=0.0):
    """Rounded fan fin (pectoral / pelvic): short root on the body, rays radiating to a round edge."""
    A = Vector(bodypt(t0, a, 0.95)); B = Vector(bodypt(t1, a, 0.95)); A.x *= side; B.x *= side
    mid = (A + B) / 2
    out = Vector((side * math.cos(math.radians(droop)), 0, -math.sin(math.radians(droop))))
    back = Vector((0, 1, 0))
    edge = []
    k0, k1 = spread
    for k in range(9):
        th = math.radians(k0 + (k1 - k0) * k / 8)
        r = R * (0.80 + 0.20 * math.sin(math.radians(k0 + (k1 - k0) * k / 8 + 10)))   # rounder, longest mid-fan
        p = mid + (out * math.cos(th) + back * math.sin(th)) * r + back * sweep
        edge.append(tuple(p))
    edge = [tuple(A + out * 0.004)] + edge + [tuple(B)]
    fin([tuple(A), tuple(B)], edge, rows, cols, box, ruffle=ruffle, waves=3)

# pectorals: big rounded fans behind the gills, low on the body, spread and drooping
for side, box in ((1, (0.55, 0.72, 0.70, 1.0)), (-1, (0.70, 0.72, 0.85, 1.0))):
    fan(side, 0.20, 0.235, math.pi * 0.24, 0.104, 18, 0.020, 7, 20, box, (10, 125), ruffle=0.005)
# pelvics: smaller fans under the belly, pointing down and back
for side, u in ((1, 0.85), (-1, 0.925)):
    fan(side, 0.52, 0.545, math.pi * 0.12, 0.038, 55, 0.008, 3, 8, (u, 0.72, u + 0.075, 0.86), (0, 110), ruffle=0.002)
# anal: small vertical fan near the tail
ar = [bodypt(t, 0.0, 0.97) for t in (0.74, 0.78, 0.82)]
fin(ar, [(0, ypos(0.75), ar[0][2] - 0.024), (0, ypos(0.81), ar[1][2] - 0.026), (0, ypos(0.86), ar[2][2] - 0.012)],
    2, 6, (0.85, 0.87, 1.0, 1.0))

# ---------- mouth: fleshy lip ring, terminal and angled slightly down (protrusible koi mouth) ----------
def mouth():
    tip = Vector((0, Y0, zc(0)))
    c = tip + Vector((0, -0.0005, -0.0085))           # mouth at the front underside of the snout; lips half sunk into the snout
    nrm = Vector((0, -1, -0.55)).normalized()        # opening faces forward and a little down
    ax = Vector((1, 0, 0)); ay = nrm.cross(ax).normalized()
    RX, RY, TR = 0.0098, 0.0066, 0.0027              # round, open 'O' mouth with thick fleshy lips (Obsidian photo)
    U, V = 20, 8
    grid = []
    for i in range(U):
        a = 2 * math.pi * i / U
        ctr = c + ax * (RX * math.cos(a)) + ay * (RY * math.sin(a))
        out = (ax * (math.cos(a) / RX) + ay * (math.sin(a) / RY)).normalized()
        row = []
        for j in range(V):
            b = 2 * math.pi * j / V
            row.append(bm.verts.new(ctr + out * (TR * math.cos(b)) + nrm * (TR * 1.1 * math.sin(b))))
        grid.append(row)
    for i in range(U):
        for j in range(V):
            i2, j2 = (i + 1) % U, (j + 1) % V
            # lips sample the white, scale-free snout area of the body texture
            add_face([grid[i][j], grid[i2][j], grid[i2][j2], grid[i][j2]],
                     [(0.02, 0.004), (0.03, 0.004), (0.03, 0.008), (0.02, 0.008)], 0)
    # lip skirt: joins the back of the lips to the snout, so the lips grow out of the head with no gap
    skirt = [bm.verts.new(c - nrm * 0.010 + ax * (RX * 1.12 * math.cos(2 * math.pi * i / U)) + ay * (RY * 1.2 * math.sin(2 * math.pi * i / U)))
             for i in range(U)]
    jb = V - 1                                       # lip row facing outward and back
    for i in range(U):
        i2 = (i + 1) % U
        add_face([grid[i][jb], grid[i2][jb], skirt[i2], skirt[i]],
                 [(0.02, 0.004), (0.03, 0.004), (0.03, 0.008), (0.02, 0.008)], 0)
    # dark throat, recessed inside the lips
    inner = [bm.verts.new(c + ax * (RX * 0.80 * math.cos(2 * math.pi * i / U)) + ay * (RY * 0.75 * math.sin(2 * math.pi * i / U)) + nrm * 0.0006)
             for i in range(U)]
    back = bm.verts.new(c - nrm * 0.006)
    for i in range(U):
        add_face([inner[(i + 1) % U], inner[i], back], [(0.01, 0.01), (0.03, 0.01), (0.02, 0.03)], 2)   # dark corner of T_Koi_Eye
    return c, ax, ay, nrm, RX, RY
MC, MAX, MAY, MN, MRX, MRY = mouth()

# ---------- barbels: 2 pairs of thin 3-sided cones ----------
def cone(base, tip, r, box):
    d = (Vector(tip) - Vector(base)).normalized()
    s = d.cross(Vector((0, 0, 1)));  s = s if s.length > 1e-6 else Vector((1, 0, 0)); s.normalize()
    w = d.cross(s)
    ring = [bm.verts.new(Vector(base) + (s * math.cos(k * 2.094) + w * math.sin(k * 2.094)) * r) for k in range(3)]
    tv = bm.verts.new(tip)
    for k in range(3):
        add_face([ring[k], ring[(k + 1) % 3], tv], [(box[0], box[1]), (box[2], box[1]), (box[2], box[3])], 1)
for side in (1, -1):
    # short upper pair on the upper lip, longer pair at the mouth corners
    m = MC + MAX * (side * MRX * 0.75) + MAY * (MRY * 1.05)
    cone(tuple(m), tuple(m + Vector((side * 0.004, -0.003, -0.007))), 0.0006, (0.0, 0.0, 0.01, 0.01))
    m2 = MC + MAX * (side * MRX * 1.12)
    cone(tuple(m2), tuple(m2 + Vector((side * 0.008, 0.006, -0.016))), 0.0008, (0.0, 0.0, 0.01, 0.01))   # long corner barbels

# ---------- eyes: bulging domes, pole along the outward normal, planar UV onto T_Koi_Eye ----------
# Texture (tex_eye.py): black pupil, white-silver iris ring, thin dark rim, pale skin outside.
def eye(side):
    t, ea = 0.105, math.pi * 0.55
    p = Vector(bodypt(t, ea, 0.99)); p.x *= side
    n = Vector((side * math.sin(ea) / halfw(t), -0.12 / halfw(t), -math.cos(ea) / halfh(t))).normalized()
    a1 = n.cross(Vector((0, 0, 1))).normalized(); a2 = n.cross(a1).normalized()
    R, SQ, RINGS, SEGS = 0.0100, 0.62, 8, 20
    def pt(th, ph):
        return p + n * (math.cos(th) * R * SQ) + (a1 * math.cos(ph) + a2 * math.sin(ph)) * (math.sin(th) * R)
    def puv(th, ph):
        r = 0.5 * math.sin(th) if th <= math.pi / 2 else 0.5
        return (0.5 + r * math.cos(ph), 0.5 + r * math.sin(ph))
    ths = [math.pi * 0.56 * k / RINGS for k in range(RINGS + 1)]          # front pole .. a little past the equator
    top = bm.verts.new(pt(0, 0))
    grid = [[bm.verts.new(pt(th, 2 * math.pi * j / SEGS)) for j in range(SEGS)] for th in ths[1:]]
    for j in range(SEGS):
        j2 = (j + 1) % SEGS
        ph1, ph2 = 2 * math.pi * j / SEGS, 2 * math.pi * (j + 1) / SEGS
        f = [top, grid[0][j], grid[0][j2]]
        add_face(f if side > 0 else f[::-1], [puv(0, 0), puv(ths[1], ph1), puv(ths[1], ph2)][:: (1 if side > 0 else -1)], 2)
        for k in range(RINGS - 1):
            q = [grid[k][j], grid[k + 1][j], grid[k + 1][j2], grid[k][j2]]
            uvq = [puv(ths[k + 1], ph1), puv(ths[k + 2], ph1), puv(ths[k + 2], ph2), puv(ths[k + 1], ph2)]
            add_face(q if side > 0 else q[::-1], uvq if side > 0 else uvq[::-1], 2)
for side in (1, -1):
    eye(side)

me = bpy.data.meshes.new('SK_Koi_Base')
bm.to_mesh(me); bm.free()
obj = bpy.data.objects.new('SK_Koi_Base', me)
scene.collection.objects.link(obj)

# materials
def mat(name, col, alpha=1.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = 0.45
    if alpha < 1: b.inputs['Alpha'].default_value = alpha
    return m
mb, mf, mev = mat('M_Koi_Body', (0.72, 0.72, 0.70)), mat('M_Koi_Fin', (0.80, 0.80, 0.78), 0.85), mat('M_Koi_Eye', (0.03, 0.03, 0.03))
obj.data.materials.append(mb); obj.data.materials.append(mf); obj.data.materials.append(mev)
bpy.ops.object.select_all(action='DESELECT'); obj.select_set(True); bpy.context.view_layer.objects.active = obj

# merge accidental duplicates, smooth
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.mesh.normals_make_consistent(inside=False)
bpy.ops.object.mode_set(mode='OBJECT')
bpy.ops.object.shade_smooth()
try:
    bpy.ops.object.shade_auto_smooth(angle=math.radians(50))
except Exception:
    pass

# pivot: middle of body on lateral line
obj.location = (0, 0, 0)
cx = ypos(0.45)
for v in obj.data.vertices: v.co.y -= cx
obj.data.update()

tris = sum(len(p.vertices) - 2 for p in obj.data.polygons)
dims = tuple(round(d, 3) for d in obj.dimensions)
print('TRIS', tris, 'DIMS', dims)
if not KOI_LIVE:
    bpy.ops.wm.save_as_mainfile(filepath=OUT + '/SK_Koi_Base.blend')
    bpy.ops.export_scene.fbx(filepath=OUT + '/SK_Koi_Base.fbx', use_selection=False, apply_scale_options='FBX_SCALE_ALL',
                             axis_forward='-Z', axis_up='Y', mesh_smooth_type='FACE', add_leaf_bones=False)
