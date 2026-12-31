"""Clean parts from a few numbers, for a prop whose detailed AI model is damaged. One call per part makes both the smooth shape to bake from and the
low-poly part over it. Every part is baked on its own, so no part picks up the colour of its neighbour. Example: examples/potion.py.
X = front, Y = width, Z = up, in the units of the detailed model."""
from lowpoly import *
pi = math.pi

def curve(P, n=8, closed=False):
    """Soft curve through the points."""
    P = [Vector(p) for p in P]; k = len(P); at = (lambda i: P[i % k]) if closed else (lambda i: P[max(0, min(k - 1, i))]); out = []
    for i in range(k if closed else k - 1):
        a, b, c, d = (at(i + j) for j in (-1, 0, 1, 2)); out += [.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3) for t in (j / n for j in range(n))]
    return out + ([] if closed else [P[-1]])

def rounded(P, r, n=5):
    """Straight lines through the points, with every corner between them rounded by r."""
    P = [Vector(p) for p in P]; out = [P[0]]
    for a, b, c in zip(P, P[1:], P[2:]):
        q = min(r, (a - b).length * .45, (c - b).length * .45); s, e = b + (a - b).normalized() * q, b + (c - b).normalized() * q; out += [s * (1 - t) ** 2 + b * 2 * t * (1 - t) + e * t * t for t in (j / n for j in range(n + 1))]
    return out + [P[-1]]

def facing(at, tilt=0, toward=0):
    """Place for a part made around 0,0,0: moved to `at`, its top leaning `tilt` degrees toward the direction `toward` (0 = front, 90 = +Y)."""
    return Matrix.Translation(at) @ Matrix.Rotation(math.radians(toward), 4, "Z") @ Matrix.Rotation(math.radians(tilt), 4, "Y")

class Prop:
    """limit: most triangles for the whole prop. `finish` prints them per part."""
    def __init__(self, limit=600): self.limit = limit; self.L = LowPoly(); self.mats = {}; self.names = []; self.V, self.F, self.M, self.G = [], [], [], []
    def material(self, name, color, rough, metal=0): self.mats[name] = ([(c / 12.92 if c < .04045 else ((c + .055) / 1.055) ** 2.4) for c in (v / 255 for v in color)], rough, metal); return name
    def _group(self, name, on):
        if on is not None: return self.names.index(on)
        if name not in self.names: self.names.append(name)
        return self.names.index(name)
    def _smooth(self, rows, mat, g, place, closed):   # rows of points, each row a ring; the next row lies further along the part
        n, o = len(rows[0]), len(self.V); self.V += [place @ Vector(p) for r in rows for p in r]; m = len(rows)
        for r in range(m if closed else m - 1):
            for c in range(n): d, s = (c + 1) % n, (r + 1) % m; self.F.append((o + r * n + c, o + r * n + d, o + s * n + d, o + s * n + c)); self.M.append(mat); self.G.append(g)
    def _low(self, rows, g, place, wide):   # the same rows with few points; `wide` columns share one piece of the texture
        n = len(rows[0]); rows = [[place @ Vector(p) for p in r] for r in rows]; L = self.L
        for c0 in range(0, n, wide):
            cols = range(c0, min(n, c0 + wide)); mid = (cols[0] + cols[-1] + 1) / 2; v = 0; L.charts.append([]); chart = len(L.charts) - 1
            for a, b in zip(rows, rows[1:]):
                w, z = ((sum((r[(c + 1) % n] - r[c]).length for c in cols) / len(cols)) for r in (a, b)); h = sum((b[c] - a[c]).length for c in cols) / len(cols)
                for c in cols:
                    d = (c + 1) % n; q = [(a[c], ((c - mid) * w, v)), (a[d], ((c + 1 - mid) * w, v)), (b[d], ((c + 1 - mid) * z, v + h)), (b[c], ((c - mid) * z, v + h))]
                    if w < 1e-5: q.pop(0)
                    if z < 1e-5: q.pop()
                    if len(q) > 2: L.face([p for p, _ in q], 0, g + 1, 1, [t for _, t in q], chart)
                v += h
    def turned(self, name, mat, side, sides=16, soft=False, round=.01, detail=None, place=None, on=None, wide=None, spin=0):
        """Round part. side: (radius, height) points from the bottom, up the outside, and over the top. Radius 0 closes an end; leave an end open where another part hides it.
        soft: the side is one soft curve through the points; else its corners are rounded by `round`. detail: a finer `side`, only for the bake (a coin's raised edge).
        sides: corners of the low poly, 6 for small feet to 20 for a big body. on="part": baked onto that part and no triangles of its own."""
        g = self._group(name, on); place = place or Matrix(); P = [(r, z, 0) for r, z in detail or side]; P = curve(P) if soft else rounded(P, round); m = 144 if max(r for r, _ in side) > .15 else 48
        ring = lambda r, z, n, k=1: [(r * k * math.cos(2 * pi * (i / n) + math.radians(spin)), r * k * math.sin(2 * pi * (i / n) + math.radians(spin)), z) for i in range(n)]
        self._smooth([ring(max(p.x, 0), p.y, m) for p in P], mat, g, place, False)
        if on is None: self._low([ring(r, z, sides, 2 / (1 + math.cos(pi / sides))) for r, z in side], g, place, wide or max(1, sides // 6))   # corners a little outside and sides a little inside the round shape
    def tube(self, name, mat, path, thick, sides=5, steps=8, closed=False, place=None, on=None):
        """Bent rod, ring or handle along the points of `path`. steps: pieces of the low poly along the whole path. closed: the path is a loop."""
        g = self._group(name, on); place = place or Matrix(); fine = curve(path, 12, closed); at = [0]
        for a, b in zip(fine, fine[1:] + fine[:1] * closed): at.append(at[-1] + (b - a).length)
        loop = fine + fine[:1] * closed; pick = []
        for i in range(steps + (not closed)): d = at[-1] * i / steps; j = max(1, next((k for k, x in enumerate(at) if x >= d - 1e-9), len(at) - 1)); pick.append(loop[j - 1].lerp(loop[j], (d - at[j - 1]) / max(at[j] - at[j - 1], 1e-9)))
        def rows(P, n, k):
            out = []; k2 = len(P); side = None
            for i, p in enumerate(P):
                d = ((P[(i + 1) % k2] if closed or i < k2 - 1 else p) - (P[i - 1] if closed or i else p)).normalized(); side = (side - d * side.dot(d)).normalized() if side else d.orthogonal().normalized(); up = d.cross(side); out.append([p + (side * math.cos(2 * pi * c / n) + up * math.sin(2 * pi * c / n)) * thick * k for c in range(n)])
            return out
        self._smooth(rows(fine, 24, 1), mat, g, place, closed)
        if on is None: low = rows(pick, sides, 2 / (1 + math.cos(pi / sides))); self._low(low + low[:1] * closed, g, place, sides)
    def box(self, name, mat, size, round=.01, place=None, on=None, skip=""):
        """Block around 0,0,0 with rounded edges. skip: sides that nobody sees and that get no triangles, such as "-x -z"."""
        g = self._group(name, on); place = place or Matrix(); b = bmesh.new(); bmesh.ops.create_cube(b, size=1); bmesh.ops.scale(b, vec=size, verts=b.verts); bmesh.ops.bevel(b, geom=b.edges[:], offset=round, segments=4, profile=.5, affect="EDGES"); o = len(self.V); b.verts.ensure_lookup_table()
        self.V += [place @ v.co for v in b.verts]; self.F += [tuple(o + v.index for v in f.verts) for f in b.faces]; self.M += [mat] * len(b.faces); self.G += [g] * len(b.faces); b.free()
        for i, a in enumerate("xyz"):
            for s in (-1, 1):
                if on is not None or ("-" if s < 0 else "+") + a in skip.split(): continue
                n, u = Vector(), Vector(); n[i], u[(i + 1) % 3] = s, 1; w = n.cross(u); self.L.face([place @ Vector(q * z / 2 for q, z in zip(n + u * x + w * y, size)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], 0, g + 1)
    def finish(self, outdir, name, size=2048, soft=50):
        """Builds, bakes and writes name_low.glb and name_high.glb. soft: edges below this angle shade round."""
        t = bpy.data.meshes.new("high"); t.from_pydata(self.V, [], self.F); t.validate(); high = bpy.data.objects.new("high", t); bpy.context.scene.collection.objects.link(high); t.shade_smooth(); assert len(t.polygons) == len(self.F), "a part folds onto itself"
        mat = bpy.data.materials.new("source"); mat.use_nodes = True; N = mat.node_tree; bsdf = N.nodes["Principled BSDF"]; t.materials.append(mat)
        for key, val in (("Base Color", lambda m: (*m[0], 1)), ("Roughness", lambda m: (m[1],) * 3 + (1,)), ("Metallic", lambda m: (m[2],) * 3 + (1,))):
            c = t.color_attributes.new(key, "FLOAT_COLOR", "CORNER"); c.data.foreach_set("color", np.repeat(np.array([val(self.mats[m]) for m in self.M], np.float32), [len(f) for f in self.F], 0).ravel()); a = N.nodes.new("ShaderNodeAttribute"); a.attribute_name = key; N.links.new(a.outputs["Color"], bsdf.inputs[key])
        for f in self.L.bm.faces: f.normal_update()
        low = self.L.build(high, gap=.006, check=False); L = low.data; tag = [d.value - 1 for d in L.attributes["tag"].data]; piece = [d.value for d in L.attributes["chart"].data]; total = sum(len(p.vertices) - 2 for p in L.polygons)
        print("TRIANGLES", json.dumps({n: sum(len(p.vertices) - 2 for p, g in zip(L.polygons, tag) if g == i) for i, n in enumerate(self.names)}), "total", total, "limit", self.limit)
        if total > self.limit: sys.exit(f"{total} triangles is over the limit of {self.limit}. Give the biggest parts fewer sides or rows, or bake small parts onto another part (on=).")
        for i, n in enumerate(self.names):   # a part whose points run the wrong way is inside out
            tree = BVHTree.FromPolygons(self.V, [f for f, g in zip(self.F, self.G) if g == i]); own = [p for p, g in zip(L.polygons, tag) if g == i]; size_ = sum(p.area for p in own); bad = sum(p.area for p in own if p.normal.dot(tree.find_nearest(p.center)[1]) < 0)
            back = sum(((self.V[f[0]] - self.V[f[1]]).cross(self.V[f[2]] - self.V[f[1]])).dot(self.V[f[0]] - mid) for mid in [sum((self.V[k] for f, g in zip(self.F, self.G) if g == i for k in f[:1]), Vector()) / max(1, self.G.count(i))] for f, g in zip(self.F, self.G) if g == i)
            if bad > .2 * size_ or back > 0: sys.exit(f"{n} is inside out: give the points of `side` from the bottom, up the outside, and over the top")
        faces = {}
        for p in L.polygons:
            for e in p.edge_keys: faces.setdefault(e, []).append(p)
        for e in L.edges: q = faces[tuple(sorted(e.vertices))]; e.use_edge_sharp = not (len(q) == 2 and tag[q[0].index] == tag[q[1].index] and (piece[q[0].index] == piece[q[1].index] or q[0].normal.angle(q[1].normal, 9) < math.radians(soft)))   # a hard edge inside one piece of the texture shows as a thin line
        S = bpy.context.scene; S.render.engine = "CYCLES"; pr = bpy.context.preferences.addons["cycles"].preferences; S.cycles.samples = 64
        for kind in ("OPTIX", "CUDA", "HIP", "METAL", "ONEAPI"):
            try: pr.compute_device_type = kind; pr.get_devices()
            except TypeError: continue
            for d in pr.devices: d.use = d.type == kind
            if any(d.use for d in pr.devices): S.cycles.device = "GPU"; break
        shade = t.color_attributes.new("shade", "FLOAT_COLOR", "POINT"); t.color_attributes.active_color = shade; low.hide_render = True; bpy.context.view_layer.objects.active = high; high.select_set(True); bpy.ops.object.bake(type="AO", target="VERTEX_COLORS"); low.hide_render = False   # shadow between the parts, while they are still together
        def apart(k):   # every part far away from the others, so a bake ray finds only its own part
            for mesh, group in ((t, self.G), (L, tag)):
                move = np.zeros(len(mesh.vertices), np.float32)
                for p, g in zip(mesh.polygons, group): move[list(p.vertices)] = g * 5 * k
                co = np.empty(len(mesh.vertices) * 3, np.float32); mesh.vertices.foreach_get("co", co); co[0::3] += move; mesh.vertices.foreach_set("co", co); mesh.update()
        together = np.empty(len(t.vertices) * 3, np.float32), np.empty(len(L.vertices) * 3, np.float32); [m.vertices.foreach_get("co", c) for m, c in zip((t, L), together)]
        shell = bpy.data.objects.new("cage", L.copy()); S.collection.objects.link(shell); shell.hide_render = True; lift = np.zeros(len(L.vertices), np.float32)
        for i in range(len(self.names)):   # the bake rays of a part start just outside everything that sticks out of it, such as a stud
            own = [p for p, g in zip(L.polygons, tag) if g == i]; tree = BVHTree.FromPolygons([v.co for v in L.vertices], [p.vertices for p in own]); need = 0
            for k in {k for f, g in zip(self.F, self.G) if g == i for k in f}: c, n, _, _ = tree.find_nearest(self.V[k]); need = max(need, (self.V[k] - c).dot(n))
            for p in own:
                for k in p.vertices: lift[k] = max(lift[k], (need + .004) / max(.4, p.normal.dot(L.vertices[k].normal)))
        for v, q, d in zip(shell.data.vertices, L.vertices, lift): v.co = q.co + q.normal * float(d)
        apart(1); shell.data.vertices.foreach_get("co", (co := np.empty(len(lift) * 3, np.float32))); move = np.zeros(len(lift), np.float32)
        for p, g in zip(L.polygons, tag): move[list(p.vertices)] = g * 5
        co[0::3] += move; shell.data.vertices.foreach_set("co", co); shell.data.update(); out = bake(high, low, outdir, name, size=size, cage="cage")
        im = bpy.data.images.new("shade", size, size); im.colorspace_settings.name = "Non-Color"; n = out.node_tree.nodes.new("ShaderNodeTexImage"); n.image = im; out.node_tree.nodes.active = n; a = N.nodes.new("ShaderNodeAttribute"); a.attribute_name = "shade"; em = N.nodes.new("ShaderNodeEmission"); surf = next(q for q in N.nodes if q.type == "OUTPUT_MATERIAL").inputs["Surface"]
        N.links.new(a.outputs["Color"], em.inputs[0]); N.links.new(em.outputs[0], surf); S.cycles.samples = 4; bpy.ops.object.bake(type="EMIT", use_selected_to_active=True, use_cage=True, cage_object="cage", margin=12, margin_type="EXTEND"); N.links.new(bsdf.outputs[0], surf); out.node_tree.nodes.remove(n)
        orm = bpy.data.images[f"{name}_orm"]; a, b = (np.empty(size * size * 4, np.float32) for _ in "ab"); orm.pixels.foreach_get(a); im.pixels.foreach_get(b); a[0::4] = np.clip(b[0::4], .15, 1); orm.pixels.foreach_set(a); orm.update(); orm.save()
        for m, c in zip((t, L), together): m.vertices.foreach_set("co", c); m.update()
        bpy.data.objects.remove(shell)
        export(high, low, out, outdir, name, [(name, None)]); return low
