"""blender -b name_lowpoly/name.blend --python-exit-code 1 -P pom_height.py -- out.png [--marks name_low-height.png] [--metal-min -0.006]
Height map for POM: how far the detailed model lies above or below the low poly, along the low poly's surface. Prints the entry for models.json.
--marks: the -height.png of material.py, when the material was replaced. The old bumps of the non-metal parts go, and the new marks come in.
--metal-min: metal deeper than this many metres counts as a hole in the detailed model and becomes flat. For bands that lie on top."""
import argparse, bpy, bmesh, json, os, sys, numpy as np
p = argparse.ArgumentParser(); p.add_argument("out"); p.add_argument("--marks"); p.add_argument("--metal-min", type=float, default=-9); a = p.parse_args(sys.argv[sys.argv.index("--") + 1:])
out, marks, size = a.out, a.marks, 1024
S = bpy.context.scene; S.render.engine = "CYCLES"; S.cycles.device = "CPU"; S.cycles.samples = 1; S.render.bake.margin = 12
high = bpy.data.objects["high"]; lows = [o for o in bpy.data.objects if o.type == "MESH" and o != high]; assert lows, "no low poly in this file"

def pixels(im, n=size):
    if tuple(im.size) != (n, n): im.scale(n, n)
    a = np.empty(n * n * 4, np.float32); im.pixels.foreach_get(a); return a.reshape(n, n, 4)
def soften(a, r):   # three box blurs
    for _ in range(3):
        for ax in (0, 1):
            c = np.cumsum(np.pad(a, [(r + 1, r) if i == ax else (0, 0) for i in (0, 1)], mode="edge"), ax, dtype=np.float64); n = a.shape[ax]
            a = (np.take(c, range(2 * r + 1, 2 * r + 1 + n), ax) - np.take(c, range(n), ax)) / (2 * r + 1)
    return a

orm = next((i for i in bpy.data.images if i.name.endswith("_orm")), None); assert orm, "no baked _orm picture; run bake() of lowpoly.py first"
metal = pixels(orm.copy())[..., 2]; bm = bmesh.new()
for o in lows:   # one mesh of all parts, closed as in the bake
    me = o.data.copy(); me.transform(o.matrix_world); bm.from_mesh(me)
bmesh.ops.delete(bm, geom=[f for f in bm.faces if not f.smooth], context="FACES")   # walls and faces added after the bake borrow the texture of others
uv = bm.loops.layers.uv.active; hard = [(l[uv].uv.copy(), l.link_loop_next[uv].uv.copy(), l.edge.calc_length()) for f in bm.faces for l in f.loops if not l.edge.smooth]
me = bpy.data.meshes.new("pom"); bm.to_mesh(me); bm.free(); low = bpy.data.objects.new("pom", me); S.collection.objects.link(low)
mat = bpy.data.materials.new("pom"); mat.use_nodes = True; me.materials.clear(); me.materials.append(mat); im = bpy.data.images.new("pom", size, size, float_buffer=True); im.colorspace_settings.name = "Non-Color"
t = mat.node_tree.nodes.new("ShaderNodeTexImage"); t.image = im; mat.node_tree.nodes.active = t
FAR = max(low.dimensions) * 4   # moves every position above zero, because light cannot be negative; 0 then means nothing was hit

def show(o, what):
    n = o.data.materials[0].node_tree; g, a, e = (n.nodes.new("ShaderNode" + k) for k in ("NewGeometry", "VectorMath", "Emission")); a.inputs[1].default_value = (FAR,) * 3
    n.links.new(g.outputs[what], a.inputs[0]); n.links.new(a.outputs[0], e.inputs[0]); n.links.new(e.outputs[0], next(x for x in n.nodes if x.type == "OUTPUT_MATERIAL").inputs[0])
def bake(from_high, margin=12):
    for o in bpy.data.objects: o.select_set(o == low or from_high and o == high)
    bpy.context.view_layer.objects.active = low; k = dict(cage_extrusion=reach, max_ray_distance=reach * 2.6) if from_high else {}
    bpy.ops.object.bake(type="EMIT", use_selected_to_active=from_high, margin=margin, margin_type="EXTEND", **k); return pixels(im)[..., :3].copy()

big = max(low.dimensions); reach = .035 * big; most = .025 * big   # deeper than this POM smears, and it is usually a hit on the wrong surface
high.hide_render = low.hide_render = False
show(low, "Position"); inside = bake(False, 0).sum(-1) > FAR; P = bake(False); show(low, "True Normal"); N = bake(False) - FAR; show(high, "Position"); Q = bake(True)
used = P.sum(-1) > FAR; hit = used & (Q.sum(-1) > FAR); H = np.where(hit, ((Q - P) * N).sum(-1), 0); good = hit & (abs(H) < most); missed = 1 - float(good[used].mean())
for r in (2, 8, 30):   # fill bad spots from their neighbours
    w = soften(good.astype(np.float32), r); fill = soften(np.where(good, H, 0), r) / np.maximum(w, 1e-6); near = ~good & used & (w > .02); H = np.where(near, fill, H); good = good | near
H = np.where(good & ((metal < .5) | (H > a.metal_min)), H, 0)
if marks:
    soft = (metal < .1) & used; w = soften(soft.astype(np.float32), 15); smooth = np.where(used, soften(H * soft, 15) / np.maximum(w, 1e-3), 0); m = np.clip((metal - .3) / .4, 0, 1)
    pic = bpy.data.images.load(os.path.abspath(marks)); pic.colorspace_settings.name = "Non-Color"; H = np.where(used, smooth * (1 - m) + H * m, 0) + (pixels(pic)[..., 0] - .5) * .016 * (1 - m)
if hard:   # beside a hard edge the map rises and falls slowly, or the ray hits outside the texture piece and shows a dark strip at the corner
    px = float(np.median([n / max((b - a).length * size, 1e-6) for a, b, n in hard])); far = np.full((size, size), 1e3, np.float32)
    for a, b, _ in hard:
        n = int((b - a).length * size * 2) + 2; q = np.linspace(tuple(a), tuple(b), n) * size - .5
        for d in (0, 1):
            for e in (0, 1): i = np.clip(np.floor(q).astype(int) + (d, e), 0, size - 1); far[i[:, 1], i[:, 0]] = 0
    for _ in range(int(most / px / .5) + 1):   # distance to the nearest hard edge in pixels, never across the border of a piece
        for d in (1, -1):
            for ax in (0, 1): far = np.where(inside == np.roll(inside, d, ax), np.minimum(far, np.roll(far, d, ax) + 1), far)
    H = np.clip(H, -.5 * px * far, .5 * px * far)   # the shader's ray never runs flatter than 1.8 sideways for 1 down
lo, hi = min(float(np.percentile(H[used], .2)), -.001 * big), max(float(np.percentile(H[used], 99.8)), .001 * big); rgba = np.ones((size, size, 4), np.float32); rgba[..., :3] = np.clip((H - lo) / (hi - lo), 0, 1)[..., None]
o = bpy.data.images.new("height", size, size, alpha=False); o.colorspace_settings.name = "Non-Color"; o.pixels.foreach_set(rgba.ravel()); o.filepath_raw = os.path.abspath(out); o.file_format = "PNG"; o.save()
RANGE = [round(lo, 4), round(hi, 4)]
print("INFO", json.dumps({"no_match": round(missed, 3)})); print("POM", json.dumps({"height": os.path.basename(out), "range": RANGE}))
