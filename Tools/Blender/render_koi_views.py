import bpy, math, sys
from mathutils import Vector
src, out = sys.argv[-2], sys.argv[-1]
bpy.ops.wm.open_mainfile(filepath=src)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 24
sc.render.resolution_x, sc.render.resolution_y = 900, 640
sc.render.film_transparent = False
w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (0.80, 0.87, 0.88, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 1.0
sun = bpy.data.objects.new('Sun', bpy.data.lights.new('Sun', 'SUN')); sun.data.energy = 3.5
sun.rotation_euler = (math.radians(20), math.radians(10), math.radians(30)); sc.collection.objects.link(sun)
cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = 'ORTHO'
def look(pos, target=(0, 0, 0)):
    cam.location = pos
    d = Vector(target) - Vector(pos)
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
C = (0, 0.06, 0)
views = {'top': ((0, 0.06, 1.0), 0.66), 'side': ((1.0, 0.06, 0), 0.66), 'front': ((0, -1.0, 0), 0.30), 'three_quarter': ((0.7, -0.5, 0.55), 0.66)}
for name, (pos, scale) in views.items():
    cam.data.ortho_scale = scale
    if name == 'top':
        cam.location = pos; cam.rotation_euler = (0, 0, math.radians(-90))
    else:
        look(pos, C if name != 'front' else (0,0,0))
    sc.render.filepath = f'{out}/view_{name}.png'
    bpy.ops.render.render(write_still=True)
