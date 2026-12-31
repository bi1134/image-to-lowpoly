"""blender -b --factory-startup -P measure.py -- detailed.glb [steps] [turn]
turn: the same degrees you give open_high(). Prints where the surface is, times 1000, seen from the front, left/right end and top. Columns and rows are positions in thousandths."""
import bpy, sys, math
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index("--") + 1:]; N = int(a[1]) if len(a) > 1 else 15; R = Matrix.Rotation(math.radians(float(a[2]) if len(a) > 2 else 0), 4, "Z")
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0]); bpy.context.view_layer.update()
V, F = [], []
for o in bpy.data.objects:
    if o.type == "MESH": n = len(V); V += [R @ o.matrix_world @ v.co for v in o.data.vertices]; F += [[n + i for i in p.vertices] for p in o.data.polygons]
lo = [min(c) for c in zip(*V)]; hi = [max(c) for c in zip(*V)]; tree = BVHTree.FromPolygons(V, F); k = lambda x: round(x * 1000)
print("BOX min", [k(x) for x in lo], "max", [k(x) for x in hi])
at = lambda ax: [lo[ax] + (hi[ax] - lo[ax]) * (i + .5) / N for i in range(N)]
def table(name, look, sign, col, row):   # look along one axis; rows top to bottom
    print(f"== {name}: {'xyz'[look]} of the surface; columns {'xyz'[col]}, rows {'xyz'[row]}"); print("      ", *[f"{k(c):5d}" for c in at(col)])
    for r in reversed(at(row)):
        cells = []
        for c in at(col):
            p = Vector(); p[look] = sign * 10; p[col] = c; p[row] = r; d = Vector(); d[look] = -sign; h = tree.ray_cast(p, d)[0]; cells.append("    -" if h is None else f"{k(h[look]):5d}")
        print(f"{k(r):5d}:", *cells)
table("FRONT", 0, 1, 1, 2); table("BACK", 0, -1, 1, 2); table("END +Y", 1, 1, 0, 2); table("END -Y", 1, -1, 0, 2); table("TOP", 2, 1, 1, 0)
