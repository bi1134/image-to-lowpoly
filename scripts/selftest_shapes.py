"""blender -b --factory-startup --python-exit-code 1 -P selftest_shapes.py -- outdir
Builds touching parts in different colours, checks that each kept its own colour and faces outward, and that a reversed part and too many triangles are refused."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shapes import *
out = sys.argv[sys.argv.index("--") + 1]; os.makedirs(out, exist_ok=True); COLOR = {"ball": (200, 40, 40), "band": (40, 200, 40), "loop": (40, 40, 200), "block": (200, 200, 40), "dot": (40, 200, 200)}
def make(limit=600, flip=False):
    bpy.ops.wm.read_factory_settings(use_empty=True); P = Prop(limit); [P.material(n, c, .5) for n, c in COLOR.items()]
    P.turned("ball", "ball", [(0, -.3), (.2, -.22), (.3, 0), (.2, .22), (0, .3)], 12, soft=True); side = [(.27, -.03), (.32, -.03), (.32, .03), (.27, .03)]; P.turned("band", "band", side[::-1] if flip else side, 12)
    P.tube("loop", "loop", [(.42 + .1 * math.cos(a), 0, .1 * math.sin(a)) for a in (0, pi / 2, pi, pi * 1.5)], .02, closed=True, place=facing((0, 0, 0), 0, 90)); P.box("block", "block", (.1, .1, .1), place=facing((0, 0, .33)))
    P.turned("dot", "dot", [(.05, -.02), (.05, .01), (0, .02)], place=facing((.255 * math.cos(pi / 6), .255 * math.sin(pi / 6), .16), 58, 30), on="ball"); return P   # the dot lies in the middle of one piece of the texture
for bad in (dict(limit=100), dict(flip=True)):
    try: make(**bad).finish(out, "t", 128)
    except SystemExit as e: print("refused as it should:", e)
    else: raise AssertionError(f"accepted {bad}")
make().finish(out, "t", 512); bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=os.path.join(out, "t_low.glb"))
o = next(o for o in bpy.data.objects if o.type == "MESH"); m = o.data; im = next(i for i in bpy.data.images if "basecolor" in i.name); w, h = im.size; px = np.array(im.pixels[:]).reshape(h, w, 4); uv = m.uv_layers.active.data; seen = {n: 0 for n in COLOR}
for p in m.polygons:
    u = sum((uv[i].uv for i in p.loop_indices), Vector((0, 0))) / 3; c = px[min(h - 1, int(u.y * h)), min(w - 1, int(u.x * w)), :3] * 255; n = min(COLOR, key=lambda k: sum(abs(a - b) for a, b in zip(COLOR[k], c)))
    assert sum(abs(a - b) for a, b in zip(COLOR[n], c)) < 40, ("a mixed colour", c); seen[n] += 1
dot = np.abs(px[..., :3] * 255 - np.array(COLOR["dot"])).sum(-1) < 60; ys, xs = np.where(dot); fill = dot.sum() / (np.ptp(ys) + 1) / (np.ptp(xs) + 1); print("the dot fills", round(float(fill), 2)); assert fill > .7, "the baked dot is not a full disc"   # a disc fills .79 of its box
print(seen); assert seen["block"] == 12 and seen["loop"] == 8 * 5 * 2 and seen["band"] == 12 * 3 * 2 and seen["dot"] > 0, seen
print("SHAPES SELFTEST PASS")
