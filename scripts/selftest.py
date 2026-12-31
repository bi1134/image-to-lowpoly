"""blender -b --factory-startup --python-exit-code 1 -P selftest.py -- outdir
Bakes a rounded box with a different colour on each side onto a 12-triangle box, then checks each side got its own colour."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lowpoly import *
out = sys.argv[sys.argv.index("--") + 1]; os.makedirs(out, exist_ok=True); src = os.path.join(out, "src.glb")
SIDES = {(1, 0, 0): (1, 0, 0), (-1, 0, 0): (0, 1, 0), (0, 1, 0): (0, 0, 1), (0, -1, 0): (1, 1, 0), (0, 0, 1): (0, 1, 1), (0, 0, -1): (1, 0, 1)}
side = lambda n: max(SIDES, key=lambda d: Vector(d).dot(n)); H = (.3, .45, .4)
bpy.ops.wm.read_factory_settings(use_empty=True); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=2); bmesh.ops.scale(bm, vec=H, verts=bm.verts)
bmesh.ops.bevel(bm, geom=bm.edges[:], offset=.02, segments=3, affect="EDGES"); uv = bm.loops.layers.uv.new("UVMap"); bm.normal_update(); keys = list(SIDES)
for f in bm.faces:
    for l in f.loops: l[uv].uv = ((keys.index(side(f.normal)) + .5) / 6, .5)
im = bpy.data.images.new("c", 96, 16); im.pixels = [v for _ in range(16) for x in range(96) for v in (*SIDES[keys[x // 16]], 1)]; im.pack()
bm.transform(Matrix.Rotation(-math.pi / 2, 4, "Z"))   # face the wrong way, so open_high has to turn it back
me = bpy.data.meshes.new("s"); bm.to_mesh(me); o = bpy.data.objects.new("s", me); bpy.context.scene.collection.objects.link(o)
m = bpy.data.materials.new("s"); m.use_nodes = True; t = m.node_tree.nodes.new("ShaderNodeTexImage"); t.image = im; m.node_tree.links.new(t.outputs[0], m.node_tree.nodes["Principled BSDF"].inputs["Base Color"]); me.materials.append(m)
bpy.ops.export_scene.gltf(filepath=src)

high = open_high(src, 90); assert (high.dimensions - Vector(H) * 2).length < 1e-3, high.dimensions
def box(flip=None):
  L = LowPoly()
  for d in SIDES:
    n = Vector(d); a = Vector((0, 0, 1)) if not d[2] else Vector((1, 0, 0)); b = n.cross(a); h = Vector(H)
    L.face([(n + a * i + b * j) * h for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))][::-1 if d == flip else 1], int(d == (0, 0, 1)))
  return L.build(high)
bad = box((0, 1, 0)); assert bad["odd"] == 1, "a flipped face was not noticed"; bpy.data.objects.remove(bad)
low = box(); assert low["odd"] == 0; mat = bake(high, low, out, "box", 256); im = bpy.data.images["box_basecolor"]; U = low.data.uv_layers.active.data
for p in low.data.polygons:
    u = sum((U[i].uv for i in p.loop_indices), Vector((0, 0))) / 4; i = (int(u.y * 256) * 256 + int(u.x * 256)) * 4; got = im.pixels[i:i + 3]; want = SIDES[side(p.normal)]
    assert all(abs(g - w) < .1 for g, w in zip(got, want)), (tuple(p.normal), got, want)
export(high, low, mat, out, "box", [("box_body", None), ("box_lid", (-.3, 0, .4))])
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=os.path.join(out, "box_low.glb")); bpy.context.view_layer.update()
lid = bpy.data.objects["box_lid"]; assert lid.parent.name == "box_body" and (lid.matrix_world.translation - Vector((0, .3, .8))).length < 1e-3, lid.matrix_world.translation
print("SELFTEST PASS")
