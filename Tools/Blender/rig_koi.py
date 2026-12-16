"""F3 – rig + Koi_Swim_Slow for SK_Koi_Base.

Run inside Blender:  exec(open(r'<this file>').read(), {'KOI_DIR': r'<scripts folder>', ...})
Builds the base mesh, an armature (spine chain + fins), skin weights and a looping slow-swim action.
Optional globals: PREVIEW_MAT_BLEND (a .blend to append Kohaku preview materials from),
OUT_BLEND, OUT_FBX, OUT_VIDEO, DO_VIDEO.
"""
import bpy, math, os
from mathutils import Vector

G = globals()
HERE = G.get('KOI_DIR') or os.path.dirname(os.path.abspath(__file__))

# ---------- fresh scene + base mesh ----------
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
for coll in (bpy.data.meshes, bpy.data.armatures, bpy.data.actions, bpy.data.materials, bpy.data.lights, bpy.data.cameras, bpy.data.worlds):
    for d in list(coll):
        if d.users == 0 or (coll is bpy.data.actions):
            coll.remove(d)
scene = bpy.context.scene
scene.render.fps = 24
g = {'KOI_LIVE': True, 'OUT': '', '__name__': 'koi_build'}
exec(open(os.path.join(HERE, 'build_koi_base.py'), encoding='utf-8').read(), g)
mesh_ob = bpy.data.objects['SK_Koi_Base']

# ---------- armature ----------
# spine joints along the fish (head -Y .. tail +Y), z = lateral line
J = [-0.19, -0.125, -0.07, -0.02, 0.03, 0.08, 0.13, 0.18, 0.225, 0.275, 0.335]
SPINE = ['Head', 'Spine_01', 'Spine_02', 'Spine_03', 'Spine_04', 'Spine_05', 'Spine_06', 'Spine_07', 'Tail_01', 'Tail_02']

arm_data = bpy.data.armatures.new('SK_Koi_Rig')
arm = bpy.data.objects.new('SK_Koi_Rig', arm_data)
scene.collection.objects.link(arm)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode='EDIT')
eb = arm_data.edit_bones
root = eb.new('Root'); root.head = (0, 0.0, -0.06); root.tail = (0, 0.06, -0.06)
prev = None
for i, name in enumerate(SPINE):
    b = eb.new(name); b.head = (0, J[i], 0); b.tail = (0, J[i + 1], 0); b.roll = 0
    b.parent = prev or root; b.use_connect = prev is not None
    prev = b
# head bone points backward from nose so the chain is continuous; spine_03 is the "chest" where fins attach
fins = {
    'Pectoral_L': ((0.040, -0.085, -0.025), (0.095, -0.045, -0.040), 'Spine_02'),
    'Pectoral_R': ((-0.040, -0.085, -0.025), (-0.095, -0.045, -0.040), 'Spine_02'),
    'Pelvic_L': ((0.020, 0.040, -0.045), (0.045, 0.070, -0.055), 'Spine_05'),
    'Pelvic_R': ((-0.020, 0.040, -0.045), (-0.045, 0.070, -0.055), 'Spine_05'),
    'Dorsal': ((0, 0.0, 0.050), (0, 0.10, 0.070), 'Spine_04'),
}
for name, (h, tl, par) in fins.items():
    b = eb.new(name); b.head = h; b.tail = tl; b.parent = eb[par]; b.roll = 0
bpy.ops.object.mode_set(mode='OBJECT')

# ---------- weights ----------
me = mesh_ob.data
vg = {n: mesh_ob.vertex_groups.new(name=n) for n in SPINE + list(fins)}
fin_verts = set()
for p in me.polygons:
    if p.material_index == 1:
        fin_verts.update(p.vertices)

def spine_weights(y):
    # piecewise-linear blend between neighbouring bone centres
    centres = [(J[i] + J[i + 1]) / 2 for i in range(len(SPINE))]
    if y <= centres[0]: return {SPINE[0]: 1.0}
    if y >= centres[-1]: return {SPINE[-1]: 1.0}
    for i in range(len(centres) - 1):
        if centres[i] <= y <= centres[i + 1]:
            f = (y - centres[i]) / (centres[i + 1] - centres[i])
            f = f * f * (3 - 2 * f)
            return {SPINE[i]: 1 - f, SPINE[i + 1]: f}

for v in me.vertices:
    x, y, z = v.co
    w = spine_weights(y)
    if v.index in fin_verts:
        fin_bone, k = None, 0.0
        if y < -0.02 and abs(x) > 0.03 and z < 0.0:
            fin_bone = 'Pectoral_L' if x > 0 else 'Pectoral_R'; k = min(1.0, (abs(x) - 0.03) / 0.04)
        elif 0.02 < y < 0.10 and abs(x) > 0.012 and z < -0.03:
            fin_bone = 'Pelvic_L' if x > 0 else 'Pelvic_R'; k = min(1.0, (abs(x) - 0.012) / 0.02)
        elif z > 0.045 and -0.02 < y < 0.16:
            fin_bone = 'Dorsal'; k = min(1.0, (z - 0.045) / 0.025) * 0.6
        if fin_bone:
            w = {b: wt * (1 - k) for b, wt in w.items()}; w[fin_bone] = k
    for b, wt in w.items():
        if wt > 1e-4:
            vg[b].add([v.index], wt, 'REPLACE')

mesh_ob.parent = arm
mod = mesh_ob.modifiers.new('Armature', 'ARMATURE'); mod.object = arm

# ---------- Koi_Swim_Slow: travelling body wave, loops every 48 frames ----------
FR = 48
AMP = [0.035, 0.025, 0.035, 0.05, 0.065, 0.085, 0.11, 0.14, 0.19, 0.24]   # rad, grows toward the tail
PHASE = 0.62                                                              # wave lag per bone

def make_action(name, frames, amp_scale, fin_amp):
    # drop any earlier copies (name, name.001, ...) so re-runs never pile up duplicate clips
    for a in [a for a in bpy.data.actions if a.name == name or a.name.startswith(name + '.')]:
        a.use_fake_user = False
        bpy.data.actions.remove(a)
    act = bpy.data.actions.new(name); act.use_fake_user = True
    arm.animation_data_create(); arm.animation_data.action = act
    for pb in arm.pose.bones: pb.rotation_mode = 'XYZ'
    for f in range(0, frames + 1, 2):
        ph = 2 * math.pi * f / frames
        for i, n in enumerate(SPINE):
            pb = arm.pose.bones[n]
            sgn = -1 if n == 'Head' else 1
            pb.rotation_euler = (0, 0, sgn * amp_scale * AMP[i] * math.sin(ph - PHASE * i))
            pb.keyframe_insert('rotation_euler', index=2, frame=f + 1)
        for n, s in (('Pectoral_L', 1), ('Pectoral_R', -1)):
            pb = arm.pose.bones[n]
            pb.rotation_euler = (0, s * fin_amp * math.sin(ph), s * 0.5 * fin_amp * math.sin(ph + 1.2))
            pb.keyframe_insert('rotation_euler', frame=f + 1)
        for n, s in (('Pelvic_L', 1), ('Pelvic_R', -1)):
            pb = arm.pose.bones[n]
            pb.rotation_euler = (0, s * 0.6 * fin_amp * math.sin(ph + 2.0), 0)
            pb.keyframe_insert('rotation_euler', frame=f + 1)
        pb = arm.pose.bones['Dorsal']
        pb.rotation_euler = (0, 0, 0.5 * amp_scale * AMP[4] * math.sin(ph - PHASE * 4.5))
        pb.keyframe_insert('rotation_euler', index=2, frame=f + 1)
    # seamless loop
    fcs = act.fcurves if hasattr(act, 'fcurves') else [fc for l in act.layers for s in l.strips for cb in s.channelbags for fc in cb.fcurves]
    for fc in fcs:
        fc.modifiers.new('CYCLES')
        for kp in fc.keyframe_points: kp.interpolation = 'BEZIER'
    return act

swim = make_action('Koi_Swim_Slow', FR, 1.0, 0.22)
scene.frame_start, scene.frame_end = 1, FR + 1   # last frame == first, so the exported take loops seamlessly

# ---------- optional preview material (Kohaku) ----------
src = G.get('PREVIEW_MAT_BLEND')
if src and os.path.exists(src):
    with bpy.data.libraries.load(src, link=False) as (df, dt):
        dt.materials = [m for m in df.materials if m in ('M_Koi_Kohaku_Body', 'M_Koi_Kohaku_Fin', 'M_Koi_Eye_Wet')]
    mats = {m.name: m for m in dt.materials if m}
    if len(mats) == 3:
        me.materials[0] = mats['M_Koi_Kohaku_Body']; me.materials[1] = mats['M_Koi_Kohaku_Fin']; me.materials[2] = mats['M_Koi_Eye_Wet']

# ---------- F6: jaw bone + remaining clips (Swim_Fast, Idle_Hover, Eat_Surface, Weak_Drift) ----------
clips_py = os.path.join(HERE, 'clips_koi.py')
if os.path.exists(clips_py):
    gc = {'__name__': 'koi_clips'}
    exec(open(clips_py, encoding='utf-8').read(), gc)

result = {'bones': len(arm_data.bones), 'groups': len(mesh_ob.vertex_groups), 'action': swim.name,
          'actions': [a.name for a in bpy.data.actions]}

# ---------- save / export ----------
if G.get('OUT_BLEND'):
    bpy.ops.wm.save_as_mainfile(filepath=G['OUT_BLEND'])
if G.get('OUT_FBX'):
    bpy.ops.object.select_all(action='DESELECT'); arm.select_set(True); mesh_ob.select_set(True)
    bpy.ops.export_scene.fbx(filepath=G['OUT_FBX'], use_selection=True, apply_scale_options='FBX_SCALE_ALL',
                             axis_forward='-Z', axis_up='Y', add_leaf_bones=False, bake_anim=True,
                             bake_anim_use_all_actions=True, bake_anim_use_nla_strips=False, bake_anim_force_startend_keying=True)

# ---------- optional turntable-free motion preview video ----------
if G.get('DO_VIDEO') and G.get('OUT_VIDEO'):
    world = bpy.data.worlds.new('Studio'); scene.world = world; world.use_nodes = True
    world.node_tree.nodes['Background'].inputs[0].default_value = (0.20, 0.34, 0.36, 1)
    sun = bpy.data.objects.new('Sun', bpy.data.lights.new('Sun', 'SUN')); sun.data.energy = 3.0
    sun.rotation_euler = (math.radians(30), 0, math.radians(30)); scene.collection.objects.link(sun)
    cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam')); scene.collection.objects.link(cam); scene.camera = cam
    cam.location = (0.42, -0.42, 0.55); cam.data.lens = 50
    cam.rotation_euler = (Vector((0, 0.05, 0)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE'
    scene.render.resolution_x, scene.render.resolution_y = 1280, 720
    scene.frame_end = FR * 3
    if hasattr(scene.render.image_settings, 'media_type'): scene.render.image_settings.media_type = 'VIDEO'
    scene.render.image_settings.file_format = 'FFMPEG'
    scene.render.ffmpeg.format = 'MPEG4'; scene.render.ffmpeg.codec = 'H264'; scene.render.ffmpeg.constant_rate_factor = 'HIGH'
    scene.render.filepath = G['OUT_VIDEO']
    bpy.ops.render.render(animation=True)
    scene.frame_end = FR
    result['video'] = G['OUT_VIDEO']
