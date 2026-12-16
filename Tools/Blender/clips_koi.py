"""F6 – remaining koi clips + jaw bone, on an existing SK_Koi_Rig / SK_Koi_Base (from rig_koi.py).

Adds (idempotent, safe to re-run):
  * Jaw bone under Head, weighted to the lower lip, throat floor and chin, so the mouth can open.
  * Koi_Swim_Fast   24 f (1 s) loop  – bigger, quicker body wave, fins held close.
  * Koi_Idle_Hover  72 f (3 s) loop  – body almost still, pectorals scull, tail sways a little.
  * Koi_Eat_Surface 48 f (2 s) loop  – nose tilted up toward the surface, two gulps per loop.
  * Koi_Weak_Drift  96 f (4 s) loop  – slow, low wave, fins drooping; no rolling or tilting
                                       (Fish Design: no heavy imagery for a weak fish).
Koi_Swim_Slow is left untouched. All clips loop: the last key equals the first.
Path, speed and depth stay in Unity (steering); clips only animate the body.
"""
import bpy, math
import numpy as np
from mathutils import Vector

arm = bpy.data.objects['SK_Koi_Rig']
mesh_ob = bpy.data.objects['SK_Koi_Base']
me = mesh_ob.data
SPINE = ['Head', 'Spine_01', 'Spine_02', 'Spine_03', 'Spine_04', 'Spine_05', 'Spine_06', 'Spine_07', 'Tail_01', 'Tail_02']
AMP = [0.035, 0.025, 0.035, 0.05, 0.065, 0.085, 0.11, 0.14, 0.19, 0.24]   # same wave shape as Swim_Slow
PHASE = 0.62

# ---------------- jaw ----------------
co = np.array([v.co[:] for v in me.vertices])
throat = set()
for p in me.polygons:
    if p.material_index == 2: throat.update(p.vertices)
th = co[sorted(throat)]
C = Vector(th[th[:, 1] < -0.17].mean(0))                 # centre of the dark throat = mouth centre
NRM = Vector((0, -1, -0.65)).normalized()                # mouth opening direction (build_koi_base.mouth)
UP = NRM.cross(Vector((1, 0, 0))).normalized()           # up across the mouth

bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode='EDIT')
eb = arm.data.edit_bones
if 'Jaw' in eb: eb.remove(eb['Jaw'])
jaw = eb.new('Jaw')
jaw.head = C + Vector((0, 0.007, 0.001))                 # hinge just behind the mouth
jaw.tail = C + Vector((0, -0.004, -0.004))               # points forward-down along the lower lip
jaw.roll = 0; jaw.parent = eb['Head']
bpy.ops.object.mode_set(mode='OBJECT')

vg = mesh_ob.vertex_groups.get('Jaw') or mesh_ob.vertex_groups.new(name='Jaw')
vg.remove(list(range(len(me.vertices))))
for v in me.vertices:
    p = v.co - C
    d = p.length
    below = -p.dot(UP)
    w = min(1.0, max(0.0, below / 0.0025)) * min(1.0, max(0.0, (0.011 - d) / 0.004))
    w = min(w, 0.98)                    # keep a little of the old weights so re-runs can renormalise
    if w > 1e-3:
        others = [(g.group, g.weight) for g in v.groups if mesh_ob.vertex_groups[g.group].name != 'Jaw']
        tot = sum(wt for _, wt in others)
        if tot <= 0: continue
        for gi, wt in others:           # renormalise the body bones to (1 - w), the jaw takes w
            mesh_ob.vertex_groups[gi].add([v.index], wt / tot * (1 - w), 'REPLACE')
        vg.add([v.index], w, 'REPLACE')

# ---------------- clips ----------------
def make_clip(name, frames, amp_scale, fin_amp, fin_phase_speed=1, tail_bias=1.0,
              pitch=0.0, pect_droop=0.0, jaw_open=0.0, gulps=0):
    for a in [a for a in bpy.data.actions if a.name == name or a.name.startswith(name + '.')]:
        a.use_fake_user = False; bpy.data.actions.remove(a)
    act = bpy.data.actions.new(name); act.use_fake_user = True
    arm.animation_data_create(); arm.animation_data.action = act
    pb_all = arm.pose.bones
    for pb in pb_all:
        pb.rotation_mode = 'XYZ'; pb.rotation_euler = (0, 0, 0); pb.location = (0, 0, 0)
    for f in range(0, frames + 1, 2):
        ph = 2 * math.pi * f / frames
        for i, n in enumerate(SPINE):
            pb = pb_all[n]
            sgn = -1 if n == 'Head' else 1
            k = amp_scale * (1 + (tail_bias - 1) * i / (len(SPINE) - 1))
            pb.rotation_euler = (0, 0, sgn * k * AMP[i] * math.sin(ph - PHASE * i))
            pb.keyframe_insert('rotation_euler', index=2, frame=f + 1)
        r = pb_all['Root']
        r.rotation_euler = (-pitch, 0, 0)                 # negative X = nose up
        r.keyframe_insert('rotation_euler', index=0, frame=f + 1)
        fp = ph * fin_phase_speed
        for n, s in (('Pectoral_L', 1), ('Pectoral_R', -1)):
            pb = pb_all[n]
            pb.rotation_euler = (pect_droop, s * fin_amp * math.sin(fp), s * 0.5 * fin_amp * math.sin(fp + 1.2))
            pb.keyframe_insert('rotation_euler', frame=f + 1)
        for n, s in (('Pelvic_L', 1), ('Pelvic_R', -1)):
            pb = pb_all[n]
            pb.rotation_euler = (0, s * 0.6 * fin_amp * math.sin(fp + 2.0), 0)
            pb.keyframe_insert('rotation_euler', frame=f + 1)
        pb = pb_all['Dorsal']
        pb.rotation_euler = (0, 0, 0.5 * amp_scale * AMP[4] * math.sin(ph - PHASE * 4.5))
        pb.keyframe_insert('rotation_euler', index=2, frame=f + 1)
        pb = pb_all['Jaw']
        open_ = 0.0
        if gulps:
            g = (0.5 - 0.5 * math.cos(ph * gulps)) ** 1.5   # 0 closed .. 1 open, `gulps` times per loop
            open_ = jaw_open * g
        pb.rotation_euler = (open_, 0, 0)                   # positive X = lower lip drops
        pb.keyframe_insert('rotation_euler', index=0, frame=f + 1)
    fcs = act.fcurves if hasattr(act, 'fcurves') else [fc for l in act.layers for s in l.strips for cb in s.channelbags for fc in cb.fcurves]
    for fc in fcs:
        fc.modifiers.new('CYCLES')
        for kp in fc.keyframe_points: kp.interpolation = 'BEZIER'
    return act

clips = [
    make_clip('Koi_Swim_Fast', 24, 1.45, 0.08, tail_bias=1.15),
    make_clip('Koi_Idle_Hover', 72, 0.22, 0.32, fin_phase_speed=2),
    make_clip('Koi_Eat_Surface', 48, 0.30, 0.22, pitch=math.radians(18), jaw_open=0.75, gulps=2),
    make_clip('Koi_Weak_Drift', 96, 0.45, 0.06, pect_droop=0.15),
]
# Swim_Slow (rig_koi.py) does not key Root or Jaw. Unity fills unkeyed bones from the model's
# default pose, so give it flat zero keys on both, and leave the rig in a neutral pose for export.
slow = bpy.data.actions.get('Koi_Swim_Slow')
if slow:
    arm.animation_data.action = slow
    for pb in arm.pose.bones:
        pb.rotation_euler = (0, 0, 0)
    for n in ('Root', 'Jaw'):
        for f in (1, int(slow.frame_range[1])):
            arm.pose.bones[n].keyframe_insert('rotation_euler', index=0, frame=f)
bpy.context.scene.frame_set(1)
for pb in arm.pose.bones:
    pb.rotation_euler = (0, 0, 0)
result_clips = {a.name: tuple(a.frame_range) for a in clips}
