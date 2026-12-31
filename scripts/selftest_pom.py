"""blender -b --factory-startup --python-exit-code 1 -P selftest_pom.py -- outdir
A box with a panel 10 mm up, a panel 8 mm down and a side 15 mm up as far as its edges. Checks the height map says so, and stays shallow at the edges."""
import runpy, sys, os; here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, here)
from lowpoly import *
out = sys.argv[sys.argv.index("--") + 1]; os.makedirs(out, exist_ok=True); H = Vector((.3, .45, .4)); UP = {(1, 0, 0): (.1, .010), (0, 1, 0): (.1, -.008), (-1, 0, 0): (.002, .015)}
bpy.ops.wm.read_factory_settings(use_empty=True); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=2); bmesh.ops.scale(bm, vec=H, verts=bm.verts); bm.normal_update()
for f in bm.faces[:]:
    n = f.normal.copy(); key = tuple(round(x) for x in n)
    if key in UP: bmesh.ops.inset_individual(bm, faces=[f], thickness=UP[key][0]); bmesh.ops.translate(bm, vec=n * UP[key][1], verts=f.verts)
me = bpy.data.meshes.new("high"); bm.to_mesh(me); high = bpy.data.objects.new("high", me); bpy.context.scene.collection.objects.link(high); m = bpy.data.materials.new("m"); m.use_nodes = True; me.materials.append(m)
L = LowPoly(); sides = [Vector(d) for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))]
for n in sides:
    a = Vector((0, 0, 1)) if not n.z else Vector((1, 0, 0)); b = n.cross(a); L.face([(n + a * i + b * j) * H for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
low = L.build(high); bake(high, low, out, "pomtest", 256); want = []
for p in low.data.polygons:
    c = [low.data.uv_layers.active.data[i].uv.copy() for i in p.loop_indices]; v = [low.data.vertices[i].co for i in p.vertices]; mid = sum(c, Vector((0, 0))) / 4; e = (c[0] + c[1]) / 2
    want.append((tuple(round(x) for x in p.normal), mid, e.lerp(mid, .005 / ((v[0] + v[1]) / 2 - p.center).length)))
png = os.path.join(out, "pomtest_height.png"); sys.argv = ["x", "--", png]; lo, hi = runpy.run_path(os.path.join(here, "pom_height.py"))["RANGE"]
im = bpy.data.images.load(png); im.colorspace_settings.name = "Non-Color"; px = np.array(im.pixels).reshape(im.size[1], im.size[0], 4)[..., 0] * (hi - lo) + lo; at = lambda u: px[int(u.y * len(px)), int(u.x * len(px))]
for side, mid, edge in want:
    asked = UP.get(side, (0, 0))[1]; assert abs(at(mid) - asked) < .0008, f"side {side} is {at(mid) * 1000:.1f} mm, wanted {asked * 1000:.0f}"
    assert abs(at(edge)) < .0035, f"side {side} is {at(edge) * 1000:.1f} mm only 5 mm from a hard edge"
print("POM SELFTEST PASS")
