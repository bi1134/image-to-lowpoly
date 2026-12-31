"""Build a low-poly mesh by hand and bake a detailed GLB onto it. Import from a per-asset script run by headless Blender.
Coordinates are those of the detailed GLB in Blender: X = front, Y = width, Z = up. See examples/chest.py."""
import bpy, bmesh, sys, math, json, os, numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

def open_high(path, turn=0):   # turn: degrees about Z that bring the front to +X
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=path); bpy.context.view_layer.update()
    ms = [o for o in bpy.data.objects if o.type == "MESH"]
    assert len(ms) == 1 and len(ms[0].data.materials) == 1, "expected one mesh with one material; join them first"
    h = ms[0]; h.data.transform(Matrix.Rotation(math.radians(turn), 4, "Z") @ h.matrix_world); h.data.update(); h.parent = None; h.matrix_world = Matrix(); bpy.context.view_layer.update(); h.name = "high"; return h

def _pack(sizes, gap):
    order = sorted(range(len(sizes)), key=lambda i: -max(sizes[i]) * min(sizes[i]) ** .3)
    def attempt(k):
        free = [(0, 0, 1, 1)]; out = {}
        for i in order:
            w, h = sizes[i][0] * k + gap, sizes[i][1] * k + gap; best = None
            for F in free:
                for rot, (a, b) in enumerate(((w, h), (h, w))):
                    if a <= F[2] and b <= F[3]:
                        m = min(F[2] - a, F[3] - b)
                        if best is None or m < best[0]: best = (m, F[0], F[1], a, b, rot)
            if not best: return None
            _, x, y, a, b, rot = best; out[i] = (x, y, rot); new = []
            for X, Y, W, H in free:
                if x >= X + W or x + a <= X or y >= Y + H or y + b <= Y: new.append((X, Y, W, H)); continue
                new += [q for q in ((X, Y, x - X, H), (x + a, Y, X + W - x - a, H), (X, Y, W, y - Y), (X, y + b, W, Y + H - y - b)) if q[2] > 1e-4 and q[3] > 1e-4]
            free = [q for i1, q in enumerate(new) if not any(i1 != i2 and q[0] >= z[0] and q[1] >= z[1] and q[0] + q[2] <= z[0] + z[2] and q[1] + q[3] <= z[1] + z[3] and (q != z or i1 > i2) for i2, z in enumerate(new))]
        return out
    lo, hi = 0, 8
    for _ in range(18):
        m = (lo + hi) / 2; lo, hi = (m, hi) if attempt(m) else (lo, m)
    return attempt(lo), lo

class LowPoly:
    """Every face()/strip() call is one flat piece of the texture. Corners run anticlockwise seen from outside.
    part: which exported object the face joins (0, 1, ...). tag: your own mark, to find a face again after the bake."""
    def __init__(self):
        self.bm = bmesh.new(); I = self.bm.faces.layers.int; self.part, self.tag, self.chart = I.new("part"), I.new("tag"), I.new("chart")
        self.uv = self.bm.loops.layers.uv.new("UVMap"); self.charts = []; self.walls = []
    def face(self, pts, part=0, tag=0, k=1, uv=None, c=None):   # k < 1 gives a rarely seen face fewer pixels
        f = self.bm.faces.new([self.bm.verts.new(q) for q in pts]); f[self.part] = part; f[self.tag] = tag
        if uv is None:   # project onto the face's own plane, Z up
            f.normal_update(); n = f.normal; up = Vector((0, 0, 1)) if abs(n.z) < .7 else Vector((1, 0, 0)); u = up.cross(n).normalized(); v = n.cross(u)
            uv = [(Vector(q).dot(u) * k, Vector(q).dot(v) * k) for q in pts]; self.charts.append([]); c = len(self.charts) - 1
        f[self.chart] = c; self.charts[c] += uv
        for l, t in zip(f.loops, uv): l[self.uv].uv = t
        return f
    def strip(self, a, b, part=0, tag=0):   # curved band between two point rows, unrolled flat
        self.charts.append([]); c = len(self.charts) - 1; W = sum((Vector(x) - Vector(y)).length for x, y in zip(a, b)) / len(a); d = 0
        made = []
        for i in range(len(a) - 1):
            e = d + ((Vector(a[i + 1]) - Vector(a[i])).length + (Vector(b[i + 1]) - Vector(b[i])).length) / 2
            made.append(self.face([a[i], b[i], b[i + 1], a[i + 1]], part, tag, 1, [(0, d), (W, d), (W, e), (0, e)], c)); d = e
        return made
    def wall(self, pts, like, part=0):
        """Thin side wall of a raised piece. pts[0], pts[1] is the edge it shares with the face `like`. Not baked: the bake would look under
        the neighbouring surface and come out black. It mirrors the texture of `like` across that edge instead."""
        self.walls.append((pts, part, [l.vert.co.copy() for l in like.loops], like))
    def boss(self, poly, x0, x1, part=0, skip=()):   # raised plate on the front: outline in (y, z), from x0 out to x1
        top = self.face([(x1, y, z) for y, z in poly], part)
        for i in range(len(poly)):
            if i not in skip:
                (y, z), (v, w) = poly[i], poly[(i + 1) % len(poly)]; self.wall([(x1, v, w), (x1, y, z), (x0, y, z), (x0, v, w)], top, part)
    @staticmethod
    def _mirror(pts, co, uv):
        a, b = Vector(pts[0]), Vector(pts[1]); e = (b - a).normalized(); c = sum(co, Vector()) / len(co) - a; into = (c - e * c.dot(e)).normalized()   # across the shared edge, into `like`
        i = max(range(1, len(co) - 1), key=lambda i: (co[i] - co[0]).cross(co[i + 1] - co[0]).length); p, q = co[i] - co[0], co[i + 1] - co[0]; out = []
        for v in pts:
            d = Vector(v) - a; t = d.dot(e); w = a + e * t + into * (d - e * t).length - co[0]
            pp, pq, qq, wp, wq = p.dot(p), p.dot(q), q.dot(q), w.dot(p), w.dot(q); k = pp * qq - pq * pq; s, r = (wp * qq - wq * pq) / k, (wq * pp - wp * pq) / k
            out.append(list(uv[0] + (uv[i] - uv[0]) * s + (uv[i + 1] - uv[0]) * r))
        return out
    def build(self, high, gap=.010, check=True):   # check: look for faces that are inside out
        box = [(min(x for x, _ in c), min(y for _, y in c), max(x for x, _ in c), max(y for _, y in c)) for c in self.charts]
        where, k = _pack([(q[2] - q[0], q[3] - q[1]) for q in box], gap); bm = self.bm
        for f in bm.faces:
            x, y, rot = where[f[self.chart]]; q = box[f[self.chart]]
            for l in f.loops:
                u, v = (l[self.uv].uv.x - q[0]) * k, (l[self.uv].uv.y - q[1]) * k
                if rot: u, v = (q[3] - q[1]) * k - v, u
                l[self.uv].uv = (x + gap / 2 + u, y + gap / 2 + v)
        walls = [([list(q) for q in pts], part, self._mirror(pts, co, [l[self.uv].uv.copy() for l in like.loops])) for pts, part, co, like in self.walls]
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bm.normal_update()
        for f in bm.faces: f.smooth = True
        for e in bm.edges: e.smooth = len({f[self.chart] for f in e.link_faces}) == 1   # hard edge wherever the texture is cut
        tree = BVHTree.FromPolygons([v.co for v in high.data.vertices], [p.vertices for p in high.data.polygons]); odd = []
        for f in bm.faces if check else ():
            c = f.calc_center_median(); n = f.normal * .07   # inside-out: the object is in front of the face and nothing is behind it
            if tree.ray_cast(c + n, n)[0] and not tree.ray_cast(c - n, -n)[0]: odd.append([round(x, 2) for x in c])
        low = bpy.data.objects.new("low", bpy.data.meshes.new("low")); bpy.context.scene.collection.objects.link(low); bm.to_mesh(low.data); bm.free()
        U = low.data.uv_layers.active.data; cover = 0
        for p in low.data.polygons:
            v = [U[i].uv for i in p.loop_indices]; cover += abs(sum(v[i].x * v[i - 1].y - v[i - 1].x * v[i].y for i in range(len(v)))) / 2
        print("INFO", json.dumps({"uv_cover": round(cover, 3), "inside_out_at": odd}))
        assert .4 < cover <= 1, "bad texture layout"
        low["walls"] = json.dumps(walls); low["cover"] = cover; low["rot"] = [int(where[i][2]) for i in range(len(self.charts))]; low["odd"] = len(odd); return low

def _comb(px, low, size, r):
    """Smooths normal and shadow along the grain (each piece's horizontal), so grooves stay and ripples, nicks and dents go. Metal is left alone."""
    U = low.data.uv_layers.active.data; ids = low.data.attributes["chart"].data; chart = np.full((size, size), -1)
    for p in low.data.polygons:
        v = [U[i].uv * size for i in p.loop_indices]; x0, x1 = int(min(q.x for q in v)), int(max(q.x for q in v)) + 1; y0, y1 = int(min(q.y for q in v)), int(max(q.y for q in v)) + 1
        X, Y = np.meshgrid(np.arange(x0, x1) + .5, np.arange(y0, y1) + .5); side = [(b.x - a.x) * (Y - a.y) - (b.y - a.y) * (X - a.x) for a, b in zip(v, v[1:] + v[:1])]
        inside = np.all([s >= 0 for s in side], 0) | np.all([s <= 0 for s in side], 0); chart[y0:y1, x0:x1][inside] = ids[p.index].value
    soft = px["metal"][..., 0] < .5
    for _ in range(4): soft = soft & np.roll(soft, 1, 0) & np.roll(soft, -1, 0) & np.roll(soft, 1, 1) & np.roll(soft, -1, 1)   # keep the wood right beside metal as baked
    for i, rot in enumerate(low["rot"]):
        ys, xs = np.where((chart == i) & soft)
        if len(ys) < 400: continue
        box = slice(ys.min(), ys.max() + 1), slice(xs.min(), xs.max() + 1); m = ((chart == i) & soft)[box]
        for key, ch in (("normal", 3), ("ao", 3)):
            a = px[key][box][..., :ch]; mm = m
            if rot: a, mm = a.swapaxes(0, 1), m.T
            b = np.where(mm[..., None], a, np.nan); pad = np.pad(b, ((0, 0), (r, r), (0, 0)), constant_values=np.nan); out = a.copy()
            for y in range(len(b)):
                if mm[y].any(): out[y, mm[y]] = np.nanmedian(np.lib.stride_tricks.sliding_window_view(pad[y], 2 * r + 1, 0)[mm[y]], -1)
            px[key][box][..., :ch] = out.swapaxes(0, 1) if rot else out

def _heal(px, passes=28):
    """Fills pixels that saw the hollow inside of the detailed model (no light reaches them at all) from their good neighbours."""
    bad = px["ao"][..., 0] < .02
    for _ in range(2): bad = bad | np.roll(bad, 1, 0) | np.roll(bad, -1, 0) | np.roll(bad, 1, 1) | np.roll(bad, -1, 1)
    h, w = bad.shape; bad = bad.ravel(); here = np.flatnonzero(bad)
    around = lambda i: np.stack([(i - w) % (h * w), (i + w) % (h * w), i - i % w + (i - 1) % w, i - i % w + (i + 1) % w])
    for _ in range(passes):   # only pixels beside the last filled ones can change, so the whole picture is not gone over again
        near = around(here); ok = ~bad[near]; n = ok.sum(0); hit = n > 0; here, near, ok, n = here[hit], near[:, hit], ok[:, hit].astype(np.float32), n[hit].astype(np.float32)
        if not len(here): break
        for v in px.values(): f = v.reshape(-1, v.shape[-1]); f[here] = sum(f[i] * k[:, None] for i, k in zip(near, ok)) / n[:, None]
        bad[here] = False; here = np.unique(around(here)); here = here[bad[here]]

def bake(high, low, outdir, name, size=1024, reach=.035, comb=0, cage=None):
    """Bakes colour, normal and ORM into outdir and returns the low-poly material. reach: how far the shapes may differ.
    comb: for planks, half the length in pixels to smooth along the grain; 0 = off.
    cage: name of a copy of `low` that lies just outside `high`; the rays then start there and reach is not used."""
    os.makedirs(outdir, exist_ok=True); S = bpy.context.scene; S.render.engine = "CYCLES"; pr = bpy.context.preferences.addons["cycles"].preferences; dev = "CPU"
    for t in ("OPTIX", "CUDA", "HIP", "METAL", "ONEAPI"):
        try:
            pr.compute_device_type = t; pr.get_devices()
            for d in pr.devices: d.use = d.type == t
            if any(d.use for d in pr.devices): S.cycles.device = "GPU"; dev = t; break
        except TypeError: pass
    mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; low.data.materials.append(mat)
    hm = high.data.materials[0].node_tree; hp = next(n for n in hm.nodes if n.type == "BSDF_PRINCIPLED"); ho = next(n for n in hm.nodes if n.type == "OUTPUT_MATERIAL")
    em = hm.nodes.new("ShaderNodeEmission"); px = {}
    for o in bpy.data.objects: o.select_set(o in (high, low))
    bpy.context.view_layer.objects.active = low
    def one(key, socket=None, kind="EMIT", samples=8, srgb=False):
        im = bpy.data.images.new(f"{name}_{key}", size, size, alpha=False); im.colorspace_settings.name = "sRGB" if srgb else "Non-Color"
        n = nt.nodes.new("ShaderNodeTexImage"); n.image = im; nt.nodes.active = n
        for l in list(em.inputs["Color"].links): hm.links.remove(l)
        if socket:
            i = hp.inputs[socket]
            if i.is_linked: hm.links.new(i.links[0].from_socket, em.inputs["Color"])
            else: v = i.default_value; em.inputs["Color"].default_value = tuple(v) if hasattr(v, "__len__") else (v, v, v, 1)
        hm.links.new(em.outputs[0] if socket else hp.outputs[0], ho.inputs["Surface"]); S.cycles.samples = samples
        bpy.ops.object.bake(type=kind, use_selected_to_active=True, margin=12, margin_type="EXTEND", normal_space="TANGENT", **(dict(use_cage=True, cage_object=cage) if cage else dict(cage_extrusion=reach, max_ray_distance=reach * 2.6)))
        a = np.empty(size * size * 4, np.float32); im.pixels.foreach_get(a); px[key] = a.reshape(size, size, 4); nt.nodes.remove(n); return im
    color = one("basecolor", "Base Color", srgb=True); normal = one("normal", None, "NORMAL", 16); one("rough", "Roughness"); one("metal", "Metallic"); one("ao", None, "AO", 64)
    hm.links.new(hp.outputs[0], ho.inputs["Surface"])
    black = float((px["basecolor"][..., :3].sum(-1) == 0).mean()); _heal(px); color.pixels.foreach_set(px["basecolor"].ravel()); color.update()
    if comb: _comb(px, low, size, comb)
    # limit steep slopes: on a flat low-poly face they only show as grey edge lines
    n = px["normal"]; d = n[..., :3] * 2 - 1; xy = np.linalg.norm(d[..., :2], axis=-1); d[..., :2] *= np.minimum(1, .72 / np.maximum(xy, 1e-6))[..., None]
    d[..., 2] = np.sqrt(np.clip(1 - (d[..., :2] ** 2).sum(-1), 0, 1)); n[..., :3] = d * .5 + .5; normal.pixels.foreach_set(n.ravel()); normal.update()
    orm = bpy.data.images.new(f"{name}_orm", size, size, alpha=False); orm.colorspace_settings.name = "Non-Color"; a = np.ones((size, size, 4), np.float32)
    for c, key in enumerate(("ao", "rough", "metal")): a[..., c] = px[key][..., 0]
    orm.pixels.foreach_set(a.ravel()); orm.update()
    for im in (color, normal, orm): im.filepath_raw = os.path.join(outdir, im.name + ".png"); im.file_format = "PNG"; im.save()
    spare = 1 - low["cover"]
    print("INFO", json.dumps({"device": dev, "black_pixels": round(black, 3), "unused_space": round(spare, 3)}))
    if black > spare + .01: print("WARNING: the bake missed some of the surface; the low poly is too far from the detailed shape there")
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"); L = nt.links.new
    def tex(im): n = nt.nodes.new("ShaderNodeTexImage"); n.image = im; return n
    L(tex(color).outputs[0], b.inputs["Base Color"]); nm = nt.nodes.new("ShaderNodeNormalMap"); L(tex(normal).outputs[0], nm.inputs["Color"]); L(nm.outputs[0], b.inputs["Normal"])
    sp = nt.nodes.new("ShaderNodeSeparateColor"); L(tex(orm).outputs[0], sp.inputs[0]); L(sp.outputs[1], b.inputs["Roughness"]); L(sp.outputs[2], b.inputs["Metallic"])
    g = bpy.data.node_groups.new("glTF Material Output", "ShaderNodeTree"); g.interface.new_socket("Occlusion", in_out="INPUT", socket_type="NodeSocketFloat"); gn = nt.nodes.new("ShaderNodeGroup"); gn.node_tree = g; L(sp.outputs[0], gn.inputs[0])
    bm = bmesh.new(); bm.from_mesh(low.data); uvl = bm.loops.layers.uv.active; part = bm.faces.layers.int["part"]
    for pts, p, uv in json.loads(low["walls"]):
        f = bm.faces.new([bm.verts.new(q) for q in pts]); f[part] = p; f.smooth = False
        for l, t in zip(f.loops, uv): l[uvl].uv = t
    bm.to_mesh(low.data); bm.free()
    return mat

def export(high, low, mat, outdir, name, parts):
    """parts: [(object name, pivot or None), ...] in part order; later parts are children of the first.
    Writes <name>_low.glb and <name>_high.glb, lined up: front = +Z in glTF, standing on the ground. Also a .blend."""
    bm = bmesh.new(); bm.from_mesh(low.data); bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
    turn = Matrix.Rotation(-math.pi / 2, 4, "Z") @ Matrix.Translation((0, 0, -min(v.co.z for v in bm.verts))); objs = []
    for i, (n, pivot) in enumerate(parts):
        c = bm.copy(); k = c.faces.layers.int["part"]; bmesh.ops.delete(c, geom=[f for f in c.faces if f[k] != i], context="FACES")
        p = turn @ Vector(pivot or (0, 0, 0)) if pivot else Vector(); me = bpy.data.meshes.new(n); c.to_mesh(me); c.free(); me.transform(Matrix.Translation(-p) @ turn)
        assert me.polygons, f"part {i} ({n}) has no faces"; me.materials.clear(); me.materials.append(mat)
        o = bpy.data.objects.new(n, me); bpy.context.scene.collection.objects.link(o); o.location = p; objs.append(o)
    bm.free(); high.data.transform(turn); bpy.data.objects.remove(low)
    for o in objs[1:]: o.parent = objs[0]
    tris = {o.name: len(o.data.polygons) for o in objs}; print("INFO", json.dumps({"tris": tris, "total": sum(tris.values()), "high_tris": len(high.data.polygons)}))
    for sel, f in ((objs, "low"), ([high], "high")):
        for o in bpy.data.objects: o.select_set(o in sel)
        bpy.ops.export_scene.gltf(filepath=os.path.join(outdir, f"{name}_{f}.glb"), use_selection=True, export_tangents=f == "low")
    bpy.data.orphans_purge(); bpy.ops.wm.save_as_mainfile(filepath=os.path.join(outdir, name + ".blend"), compress=True)
