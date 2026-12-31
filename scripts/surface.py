"""blender -b --factory-startup -P surface.py -- model.glb out.png
Grey close-ups under low side light, to find dents and lumps: both ends, front, back. Works on detailed and low-poly GLBs."""
import bpy, sys, math
from mathutils import Matrix, Vector
src, out = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=src); bpy.context.view_layer.update()
S = bpy.context.scene; col = S.collection; ms = [o for o in bpy.data.objects if o.type == "MESH"]
for m in {s.material for o in ms for s in o.material_slots}:
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    for k, v in (("Base Color", (.55, .55, .55, 1)), ("Roughness", .45), ("Metallic", 0)):
        for l in list(b.inputs[k].links): m.node_tree.links.remove(l)
        b.inputs[k].default_value = v
P = [o.matrix_world @ v.co for o in ms for v in o.data.vertices]; lo = Vector(map(min, zip(*P))); hi = Vector(map(max, zip(*P))); step = (hi - lo).length * .82
for i, a in enumerate((0, 90, 180, 270)):
    T = Matrix.Translation(((i % 2 - .5) * step, 0, (.5 - i // 2) * step)) @ Matrix.Rotation(math.radians(a), 4, "Z") @ Matrix.Translation(-(lo + hi) / 2)
    for o in ms: d = bpy.data.objects.new("v", o.data); col.objects.link(d); d.matrix_world = T @ o.matrix_world
for o in ms: o.hide_render = True
c = bpy.data.objects.new("c", bpy.data.cameras.new("c")); col.objects.link(c); S.camera = c; c.data.type = "ORTHO"; c.data.ortho_scale = step * 2; c.location = (0, -20, 0); c.rotation_euler = (math.pi / 2, 0, 0)
for r, e in (((25, 0, 50), 4), ((80, 0, -60), .8)):
    l = bpy.data.objects.new("l", bpy.data.lights.new("l", "SUN")); l.data.energy = e; l.data.use_shadow = False; l.rotation_euler = [math.radians(x) for x in r]; col.objects.link(l)
w = bpy.data.worlds.new("w"); S.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.12, .12, .13, 1)
S.render.engine = next(e for e in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT") if e in S.render.bl_rna.properties["engine"].enum_items.keys())
S.view_settings.view_transform = "Standard"; S.render.resolution_x = S.render.resolution_y = 1500; S.render.filepath = out; bpy.ops.render.render(write_still=True)
