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
    return (1.05 + 0.15 * min(1, t / 0.4)) * halfw(t)

def zc(t):     # back line higher than belly; head slopes down to the snout
    d = max(0.0, 1 - t / 0.16)
    return 0.12 * halfh(t) - 0.010 * d * d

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

def fin(root, edge, rows, cols, box, mi=1):
    R = resample(root, cols + 1); E = resample(edge, cols + 1)
    grid = [[bm.verts.new(R[c].lerp(E[c], r / rows)) for c in range(cols + 1)] for r in range(rows + 1)]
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
fin([(0, Y1 - 0.01, zt + 0.022), (0, Y1 - 0.01, zt - 0.022)],
    [(0, 0.215, zt + 0.06), (0, 0.272, zt + 0.078), (0, 0.255, zt + 0.03), (0, 0.232, zt),
     (0, 0.255, zt - 0.03), (0, 0.272, zt - 0.078), (0, 0.215, zt - 0.06)],
    5, 14, (0.0, 0.72, 0.30, 1.0))
# dorsal (vertical, along back): long base from mid-back almost to the peduncle,
# tall leading rays, then a slightly concave edge sloping down to the rear (real koi shape)
DT = [0.34, 0.40, 0.47, 0.54, 0.61, 0.68, 0.74, 0.80]
dr = [bodypt(t, math.pi, 0.97) for t in DT]
DH = [(0.040, 0.012), (0.044, 0.006), (0.034, 0.004), (0.025, 0.003), (0.018, 0.002),
      (0.012, 0.0015), (0.007, 0.001), (0.0015, 0.0)]   # (height, backward sweep)
de = [(0, r[1] + 0.012 + sw, r[2] + h) for r, (h, sw) in zip(dr, DH)]
de[0] = (0, dr[0][1] + 0.016, dr[0][2] + 0.040)          # leading ray leans back
fin(dr, de, 4, 14, (0.30, 0.72, 0.55, 1.0))
# pectorals (spread sideways, drooping) – large, visible from above
for side, box in ((1, (0.55, 0.72, 0.70, 1.0)), (-1, (0.70, 0.72, 0.85, 1.0))):
    t0, t1 = 0.20, 0.25
    a = math.pi * 0.28
    A = Vector(bodypt(t0, a)); B = Vector(bodypt(t1, a)); A.x *= side; B.x *= side
    o = lambda dx, dy, dz: (A.x + side * dx, A.y + dy, A.z + dz)
    edge = [o(0.014, -0.006, -0.004), o(0.048, 0.004, -0.012), o(0.070, 0.030, -0.018),
            o(0.066, 0.060, -0.020), o(0.040, 0.074, -0.016), tuple(B)]
    fin([tuple(A), tuple(B)], edge, 4, 10, box)
# pelvics (smaller, under belly)
for side, u in ((1, 0.85), (-1, 0.925)):
    a = math.pi * 0.14
    A = Vector(bodypt(0.52, a)); B = Vector(bodypt(0.56, a)); A.x *= side; B.x *= side
    o = lambda dx, dy, dz: (A.x + side * dx, A.y + dy, A.z + dz)
    fin([tuple(A), tuple(B)], [o(0.008, 0.004, -0.010), o(0.022, 0.022, -0.016), o(0.016, 0.038, -0.012), tuple(B)],
        3, 6, (u, 0.72, u + 0.075, 0.86))
# anal (vertical, small, rear belly)
ar = [bodypt(t, 0.0, 0.97) for t in (0.74, 0.80, 0.85)]
fin(ar, [(0, ypos(0.76), ar[0][2] - 0.020), (0, ypos(0.83), ar[1][2] - 0.016), (0, ypos(0.87), ar[2][2] - 0.002)],
    2, 6, (0.85, 0.87, 1.0, 1.0))

# ---------- mouth: fleshy lip ring, terminal and angled slightly down (protrusible koi mouth) ----------
def mouth():
    tip = Vector((0, Y0, zc(0)))
    c = tip + Vector((0, -0.0010, -0.0080))            # mouth sits at the front underside of the snout
    nrm = Vector((0, -1, -0.40)).normalized()        # opening faces forward and a little down
    ax = Vector((1, 0, 0)); ay = nrm.cross(ax).normalized()
    RX, RY, TR = 0.0078, 0.0042, 0.0021              # mouth half-width, half-height, lip thickness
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
    # dark throat, recessed inside the lips
    inner = [bm.verts.new(c + ax * (RX * 0.85 * math.cos(2 * math.pi * i / U)) + ay * (RY * 0.8 * math.sin(2 * math.pi * i / U)) + nrm * 0.0008)
             for i in range(U)]
    back = bm.verts.new(c - nrm * 0.003)
    for i in range(U):
        add_face([inner[(i + 1) % U], inner[i], back], [(0.021, 0.001), (0.029, 0.001), (0.025, 0.009)], 2)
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
    cone(tuple(m), tuple(m + Vector((side * 0.003, -0.002, -0.004))), 0.0005, (0.0, 0.0, 0.01, 0.01))
    m2 = MC + MAX * (side * MRX * 1.12)
    cone(tuple(m2), tuple(m2 + Vector((side * 0.005, 0.002, -0.008))), 0.0006, (0.0, 0.0, 0.01, 0.01))

me = bpy.data.meshes.new('SK_Koi_Base')
bm.to_mesh(me); bm.free()
obj = bpy.data.objects.new('SK_Koi_Base', me)
scene.collection.objects.link(obj)

# eyes (separate small spheres, joined)
eyes = []
for side in (1, -1):
    t = 0.10
    p = Vector(bodypt(t, math.pi * 0.56, 0.97)); p.x *= side
    bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=6, radius=0.0055, location=p)
    e = bpy.context.active_object; e.name = 'eye'; eyes.append(e)

# materials
def mat(name, col, alpha=1.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = 0.45
    if alpha < 1: b.inputs['Alpha'].default_value = alpha
    return m
mb, mf, mev = mat('M_Koi_Body', (0.72, 0.72, 0.70)), mat('M_Koi_Fin', (0.80, 0.80, 0.78), 0.85), mat('M_Koi_Eye', (0.03, 0.03, 0.03))
obj.data.materials.append(mb); obj.data.materials.append(mf); obj.data.materials.append(mev)
for e in eyes:
    e.data.materials.clear(); e.data.materials.append(mev)
    for lp in e.data.uv_layers.active.data: lp.uv = (lp.uv.x * 0.01 + 0.02, lp.uv.y * 0.01)

bpy.ops.object.select_all(action='DESELECT')
for e in eyes: e.select_set(True)
obj.select_set(True); bpy.context.view_layer.objects.active = obj
bpy.ops.object.join()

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
