"""Koi eye texture + material, shared by all fish.

T_Koi_Eye.png (256 px): planar map of the eye dome built in build_koi_base.eye(), centre (0.5, 0.5),
dome rim at radius 0.5. From the centre out: black pupil, white-silver iris ring with fine radial
streaks, a thin dark outer rim, where the dome meets the head. Everything outside the disc is black: the dark throat
inside the mouth samples that corner.
Alpha = smoothness (0.95 eye, 0.15 throat). Builds M_Koi_Eye (glossy, wet) and puts it in slot 2 of SK_Koi_Base.
"""
import bpy, os, math
import numpy as np

G = globals()
TEX_DIR = G.get('TEX_DIR') or os.path.join(os.path.dirname(bpy.data.filepath or '.'), 'textures')
RES = 256
os.makedirs(TEX_DIR, exist_ok=True)

y, x = (np.mgrid[0:RES, 0:RES].astype(np.float32) + 0.5) / RES
dx, dy = x - 0.5, y - 0.5
rr = np.sqrt(dx ** 2 + dy ** 2) / 0.5                     # 0 centre .. 1 dome rim
ang = np.arctan2(dy, dx)

def band(a, b, soft=0.015):
    return np.clip((rr - a) / soft + 0.5, 0, 1) * np.clip((b - rr) / soft + 0.5, 0, 1)

PUPIL = np.array([0.008, 0.010, 0.014])
IRIS = np.array([0.86, 0.89, 0.92])                       # white with a cool silver tint
RIM = np.array([0.10, 0.11, 0.13])
SKIN = np.array([0.86, 0.84, 0.80])

streak = 0.5 + 0.5 * np.cos(ang * 48 + 3 * np.sin(ang * 7))
iris = IRIS * (0.90 + 0.10 * streak[..., None]) * (0.92 + 0.08 * ((rr - 0.54) / 0.36)[..., None])
col = np.zeros((RES, RES, 3), np.float32) + PUPIL
col = np.where(band(0.54, 0.90)[..., None] > 0, col * (1 - band(0.54, 0.90)[..., None]) + iris * band(0.54, 0.90)[..., None], col)
rim = band(0.90, 1.10)[..., None]
col = col * (1 - rim) + RIM * rim
col = np.where((rr > 1.02)[..., None], PUPIL, col)          # outside the disc: dark (throat)

name = 'T_Koi_Eye'
if name in bpy.data.images: bpy.data.images.remove(bpy.data.images[name])
im = bpy.data.images.new(name, RES, RES, alpha=True)
px = np.ones((RES, RES, 4), np.float32); px[..., :3] = col
# alpha = smoothness: wet and glossy on the eye, matte in the dark throat (outside the disc)
px[..., 3] = np.where(rr > 1.02, 0.15, 0.95)
im.pixels.foreach_set(px.ravel())
im.filepath_raw = os.path.join(TEX_DIR, name + '.png'); im.file_format = 'PNG'; im.save()

mname = 'M_Koi_Eye'
if mname in bpy.data.materials:
    m = bpy.data.materials[mname]; m.node_tree.nodes.clear() if m.use_nodes else None
else:
    m = bpy.data.materials.new(mname)
m.use_nodes = True
nt = m.node_tree; n = nt.nodes; l = nt.links
for nd in list(n): n.remove(nd)
out = n.new('ShaderNodeOutputMaterial'); b = n.new('ShaderNodeBsdfPrincipled'); tx = n.new('ShaderNodeTexImage'); tx.image = im
l.new(tx.outputs['Color'], b.inputs['Base Color']); l.new(b.outputs['BSDF'], out.inputs['Surface'])
inv = n.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0
l.new(tx.outputs['Alpha'], inv.inputs[1]); l.new(inv.outputs['Value'], b.inputs['Roughness'])
if 'Coat Weight' in b.inputs:
    l.new(tx.outputs['Alpha'], b.inputs['Coat Weight']); b.inputs['Coat Roughness'].default_value = 0.02
ob = bpy.data.objects.get('SK_Koi_Base')
if ob and len(ob.data.materials) > 2:
    ob.data.materials[2] = m
result_eye = {'tex': im.filepath_raw}
