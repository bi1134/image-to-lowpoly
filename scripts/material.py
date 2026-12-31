"""Replaces the 3D AI's blurry colours on a baked low-poly GLB with a sharp material picture, board by board. Shape, bolts and edges stay.
python material.py name_low.glb out.glb recipe.json          (numpy and Pillow only, no Blender)

recipe.json, paths relative to it:
{"size": 2048,
 "layers": [
   {"on": "nonmetal",                      nonmetal, metal or all: split by the baked metalness map
    "picture": "wood.jpg",                 grain runs left to right; leave out to only change the colour
    "pieces": [[8, 205], [275, 505]],      rows of the picture that hold one clean board each, used in turn
    "height": "h.jpg", "rough": "r.jpg",   the other maps of a library scan; without them the script guesses both from the colour
    "metres": 0.8,                         size of a library scan on the model; then it repeats at that size and "pieces" is not used
    "turn": false,                         true when the grain in the picture runs up and down
    "grain": "xz",                         direction of the grain in the GLB, first one that fits a face: x = width, y = up, z = depth
    "boards": "auto",                      auto keeps the baked boards and finds their edges. A number makes new boards about that wide in metres and
                                           removes the baked grooves; use it for round things. 0 = no boards
    "gap": 1,                              width of the dark line between boards; 1 is about 5 mm on a model of 1 metre
    "contrast": 1,                         strength of the grain; library scans are often too even, try 1.5 to 2.5
    "color": [85, 45, 44],                 middle colour wanted, 0-255
    "bumps": 4.5,                          depth of the grain in the normal map
    "shadow": 0.5,                         0 to 1, dark colour in everything that is lower than its surroundings
    "contact": 0.5,                        0 to 1, nonmetal only: shadow on the wood beside the metal
    "edge": 0.3,                           0 to 1, metal only: worn light line along the border of the metal
    "marks": {"picture": "concept.png",    small holes, chips and stains cut from a picture and spread over the model
              "scale": 1130,               pixels per metre in that picture
              "middle": [[281, 848, 84, 110]],   centre x, centre y, width, height of each mark; the grain must run up and down there
              "side": [[751, 1080, 78, 176]],    the same for marks that touch the gap on their left; they go to the board edges
              "count": 60, "depth": 3}},   how many in all, and the depth of the darkest part in millimetres. No triangle moves
   {"on": "metal", "color": [118, 107, 78]}],
 "black": [[823, 713, 19, 10]]}            deep holes such as a keyhole: centre and half size on a 1024 map"""
import io, json, os, struct, sys, numpy as np
from PIL import Image, ImageFilter

class Glb:
    def __init__(self, path):
        b = open(path, "rb").read(); assert b[:4] == b"glTF", f"{path} is not a GLB"
        n = struct.unpack("<I", b[12:16])[0]; self.j = json.loads(b[20:20 + n]); self.bin = b[28 + n:]; self.new = {}
        self.image = {i["name"].split("_")[-1]: k for k, i in enumerate(self.j["images"])}
        assert {"basecolor", "normal", "orm"} <= set(self.image), "needs the basecolor, normal and orm textures that lowpoly.export writes"
    def view(self, i): v = self.j["bufferViews"][i]; o = v.get("byteOffset", 0); return self.bin[o:o + v["byteLength"]]
    def array(self, i):
        a = self.j["accessors"][i]; k = {"SCALAR": 1, "VEC2": 2, "VEC3": 3}[a["type"]]; t = {5121: "u1", 5123: "<u2", 5125: "<u4", 5126: "<f4"}[a["componentType"]]
        return np.frombuffer(self.view(a["bufferView"]), t, a["count"] * k, a.get("byteOffset", 0)).reshape(-1, k)
    def picture(self, key, size):
        d = self.view(self.j["images"][self.image[key]]["bufferView"]); return np.asarray(Image.open(io.BytesIO(d)).convert("RGB").resize((size, size), Image.LANCZOS), np.float32) / 255
    def put(self, key, a):
        q = io.BytesIO(); to_image(a).save(q, "JPEG", quality=93, subsampling=0); i = self.j["images"][self.image[key]]; i["mimeType"] = "image/jpeg"; self.new[i["bufferView"]] = q.getvalue()
    def save(self, path):
        body = b""; views = [self.new.get(i) or self.view(i) for i in range(len(self.j["bufferViews"]))]
        for v, d in zip(self.j["bufferViews"], views): v["byteOffset"], v["byteLength"] = len(body), len(d); body += d + b"\0" * (-len(d) % 4)
        self.j["buffers"] = [{"byteLength": len(body)}]; h = json.dumps(self.j).encode(); h += b" " * (-len(h) % 4)
        open(path, "wb").write(struct.pack("<4sII", b"glTF", 2, 28 + len(h) + len(body)) + struct.pack("<I4s", len(h), b"JSON") + h + struct.pack("<I4s", len(body), b"BIN\0") + body)

to_image = lambda a: Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8))
def ramp(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

def charts(glb, size):
    """Every flat piece of the texture: its triangles as (3D points, texture points in pixels), biggest piece first."""
    out = []
    for nd in glb.j["nodes"]:
        if "mesh" not in nd: continue
        for q in glb.j["meshes"][nd["mesh"]]["primitives"]:
            P, T, I = glb.array(q["attributes"]["POSITION"]), glb.array(q["attributes"]["TEXCOORD_0"]) * size, glb.array(q["indices"]).reshape(-1, 3)
            boss = list(range(len(I)))
            def top(i):
                while boss[i] != i: i = boss[i]
                return i
            seen = {}
            for i, t in enumerate(I):
                for a in t:
                    k = (*np.round(T[a], 1), *np.round(P[a], 4)); j = seen.setdefault(k, i); boss[top(i)] = top(j)   # joined in 3D and in the texture
            g = {}
            for i, t in enumerate(I): g.setdefault(top(i), []).append((P[t], T[t]))
            out += g.values()
    area = lambda c: np.prod(np.ptp(np.concatenate([t for _, t in c]), 0))   # by outline: stacked inside faces must not add up
    return sorted(out, key=area, reverse=True)   # inside faces reuse a smaller part of an outer piece, so they must come later

def layout(glb, size, grain):
    """For every texel: number of its piece (0 = none), metres along the grain, metres across it, and whether it lies on the model (the rest is margin)."""
    axes = [np.eye(3)["xyz".index(a)] for a in grain]; piece = np.zeros((size, size), np.int16); along, across = np.zeros((2, size, size), np.float32); todo = []
    for n, chart in enumerate(charts(glb, size), 1):
        solved = []
        for p, t in chart:   # M: metres in 3D per pixel right and per pixel down
            e, s = np.array([p[1] - p[0], p[2] - p[0]], float), np.array([t[1] - t[0], t[2] - t[0]], float); D = np.linalg.det(s)
            if abs(D) > 1e-6: solved.append((t, np.linalg.solve(s, e), D))
        if not solved: continue
        normal = sum(np.cross(*M) * abs(D) for _, M, D in solved); normal /= np.linalg.norm(normal) + 1e-9; axis = next((a for a in axes if abs(a @ normal) < .75), axes[-1])
        d = sum(M @ axis * abs(D) for _, M, D in solved); d /= np.linalg.norm(d) + 1e-9; scale = sum(np.linalg.norm(M, axis=1).mean() * abs(D) for _, M, D in solved) / sum(abs(D) for *_, D in solved)
        todo += [(n, t, np.sign(D), d, scale) for t, _, D in solved]
    for pad in (1, 14 * size // 2048):   # all pieces first, then their margins, so that no old colour shows from far away
        inside = piece > 0
        for n, t, turn, d, scale in todo:
            x0, y0 = np.maximum(np.floor(t.min(0)).astype(int) - pad, 0); x1, y1 = np.minimum(np.ceil(t.max(0)).astype(int) + pad + 1, size)
            if x1 <= x0 or y1 <= y0: continue
            X, Y = np.meshgrid(np.arange(x0, x1) + .5, np.arange(y0, y1) + .5); near = np.full(X.shape, 9e9)
            for i in range(3):   # distance in pixels to each side
                a, e = t[i], t[(i + 1) % 3] - t[i]; near = np.minimum(near, turn * (e[0] * (Y - a[1]) - e[1] * (X - a[0])) / (np.linalg.norm(e) + 1e-9))
            m = (near > -pad) & (piece[y0:y1, x0:x1] == 0); piece[y0:y1, x0:x1][m] = n
            along[y0:y1, x0:x1][m] = ((X * d[0] + Y * d[1]) * scale)[m]; across[y0:y1, x0:x1][m] = ((Y * d[0] - X * d[1]) * scale)[m]
    return piece, along, across, inside

def edges(v, dark, boards):
    """Where one board ends and the next begins, in metres across the grain."""
    lo, hi = np.percentile(v, [.2, 99.8])
    if boards != "auto": return list(np.linspace(lo, hi, max(1, round((hi - lo) / boards)) + 1)[1:-1]) if boards else []
    step = .002; i = ((v - lo) / step).astype(int); n = int((hi - lo) / step) + 1; row = np.full(n, np.nan)
    for j in range(n):
        s = dark[i == j]
        if len(s) > 30: row[j] = np.median(s)
    if np.isnan(row).all(): return []
    row = np.where(np.isnan(row), np.nanmedian(row), row); around = np.array([np.median(row[max(0, j - 14):j + 15]) for j in range(n)]); dip = (around - row) / np.maximum(around, 1e-3); out = []
    for j in np.argsort(-dip):
        x = lo + j * step
        if dip[j] < .10: break
        if lo + .03 < x < hi - .03 and all(abs(x - o) > .045 for o in out): out.append(float(x))
    return sorted(out)

def flat(im):   # removes light painted into the picture, keeps the grain
    g = im.mean(-1); s = to_image(g).resize((64, 64)).filter(ImageFilter.GaussianBlur(8)); l = np.asarray(s.resize(im.shape[1::-1], Image.BICUBIC), np.float32) / 255
    return im / np.maximum(l, .02)[..., None] * g.mean()

def soften(a, r):   # blur without rounding to 256 steps, which Pillow would do
    n = max(1, int(r * 2.5)); k = np.exp(-np.arange(-n, n + 1) ** 2 / (2 * r * r)); k = (k / k.sum()).astype(np.float32); a = np.pad(a, n, "edge"); h, w = a.shape
    a = sum(q * a[i:h - 2 * n + i] for i, q in enumerate(k)); return sum(q * a[:, i:w - 2 * n + i] for i, q in enumerate(k)).astype(np.float32)

def sample(a, x, y):   # smooth lookup, mirrored at the borders
    h, w = a.shape[:2]; x = np.abs((x + 1) % 2 - 1) * (w - 1.001); y = np.abs((y + 1) % 2 - 1) * (h - 1.001); i, j = x.astype(int), y.astype(int); fx, fy = (x - i)[:, None], (y - j)[:, None]
    return (a[j, i] * (1 - fx) + a[j, i + 1] * fx) * (1 - fy) + (a[j + 1, i] * (1 - fx) + a[j + 1, i + 1] * fx) * fy

def stamp(layer, folder, allowed, piece, along, across, gap, side, px, color, height, want, rng):
    """Puts the marks into the colour and the height. Only what differs from the board around a mark is copied."""
    k = layer["marks"]; im = np.asarray(Image.open(os.path.join(folder, k["picture"])).convert("RGB"), np.float32) / 255; cuts = [(b, 0) for b in k.get("middle", [])] + [(b, 1) for b in k.get("side", [])]; put = []
    deep = k.get("depth", 3) / 1000 / px / (layer.get("bumps", 4.5) * len(color) / 2048)   # millimetres to the unit of the height
    for i in range(k["count"]):
        (cx, cy, w, h), edge = cuts[rng.integers(len(cuts))] if i >= len(cuts) else cuts[i]; W, H = w / k["scale"], h / k["scale"]
        ok = np.flatnonzero(allowed & ((gap > W * .3) & (gap < W * .4) if edge else gap > W * .45))
        if not len(ok): continue
        spots = np.stack(np.unravel_index(rng.choice(ok, 12), piece.shape), 1); y, x = max(spots.tolist(), key=lambda q: min([np.hypot(q[0] - a, q[1] - b) for a, b in put], default=0)); put.append((y, x))
        R = int(np.hypot(W, H) / px / 2) + 2; box = np.s_[max(0, y - R):y + R, max(0, x - R):x + R]; flip = side[y, x] if edge else rng.choice([-1, 1]); u, v = (across[box] - across[y, x]) * flip / W * 2, (along[y, x] - along[box]) / H * 2
        cut = im[cy - h // 2:cy + h // 2, cx - w // 2:cx + w // 2]; pure = np.ptp(cut, -1) / np.maximum(cut.max(-1), .05); pure = pure / np.median(pure) if np.median(pure) > .1 else pure * 0 + 1; cut = cut / np.maximum(np.median(cut.reshape(-1, 3), 0), .02); m = (piece[box] == piece[y, x]) & (np.maximum(abs(u), abs(v)) < 1)
        t = sample(cut, (u[m] + 1) / 2, (v[m] + 1) / 2); fade = 1 - ramp(.65, 1, np.hypot(u[m], v[m])); new = want * np.minimum(t, 1.8); grey = 0
        if layer["on"] == "nonmetal": grey = ramp(.25, .6, 1 - sample(pure[..., None], (u[m] + 1) / 2, (v[m] + 1) / 2)[:, 0]); new += (new.mean(-1, keepdims=True) - new) * grey[:, None]   # worn wood stays grey, whatever the wood colour
        a = ramp(.08, .3, np.abs(t - 1).max(-1)) * fade; color[box][m] = color[box][m] * (1 - a[:, None]) + new * a[:, None]; height[box][m] -= np.clip(np.clip(1 - t.mean(-1), 0, 1) + .5 * grey, 0, 1) * a * deep
    print(layer["on"], "marks", len(put)); return len(put)

def apply(glb, recipe, folder):
    size = recipe.get("size", 2048); base, normal, orm = (glb.picture(k, size) for k in ("basecolor", "normal", "orm")); old, metal = base.copy(), orm[..., 2].copy(); depth = np.zeros_like(metal)
    for layer in recipe["layers"]:
        mask = {"nonmetal": np.clip((.55 - metal) / .3, 0, 1), "metal": np.clip((metal - .25) / .3, 0, 1), "all": np.ones_like(metal)}[layer["on"]]; want = np.array(layer["color"], np.float32) / 255
        if "picture" not in layer:
            now = np.median(old[(mask > .9) & (old.sum(-1) > .05)], 0); base = base * (1 + (want / np.maximum(now, .01) - 1) * mask[..., None]); print(layer["on"], "colour", (now * 255).astype(int).tolist(), "->", layer["color"]); continue
        def read(name): a = np.asarray(Image.open(os.path.join(folder, layer[name])).convert("RGB"), np.float32) / 255; return a.transpose(1, 0, 2) if layer.get("turn") else a
        im = read("picture"); real = layer.get("metres"); pieces = [im] if real else [flat(im[a:b]) for a, b in layer.get("pieces", [[0, len(im)]])]; pieces = [p / np.maximum(np.median(p.reshape(-1, 3), 0), .02) for p in pieces]
        relief, rough = (read(k) if k in layer else None for k in ("height", "rough")); assert real or relief is None and rough is None, 'a scan with height or rough also needs "metres"'
        piece, along, across, inside = layout(glb, size, layer.get("grain", "xz")); mask = mask * (piece > 0); rng = np.random.default_rng(layer.get("seed", 4)); used = 0
        color, height, gap = np.zeros_like(base), np.zeros_like(metal), np.full_like(metal, 9); shine = np.full_like(metal, .62); fresh = np.zeros_like(metal); side = np.ones_like(metal)
        for n in range(1, piece.max() + 1):
            m = (piece == n) & (mask > 0); sure = m & inside & (mask > .9)
            if sure.sum() < 400: continue
            v = across[sure]; boards = layer.get("boards", "auto"); new = boards not in ("auto", 0); fresh[m] = new
            cut = edges(v, orm[..., 0][sure] * .6 + old[sure].sum(-1) * .8, boards); ends = np.percentile(v, [.2, 99.8]) if new else (-9e9, 9e9) 
            u0, u1 = np.percentile(along[sure], [.2, 99.8])
            print(f"piece {n}: {u1 - u0:.2f} long, {np.ptp(v):.2f} across, {len(cut) + 1} boards")
            for lo, hi in zip([-9e9, *cut], [*cut, 9e9]):
                b = m & (across >= lo) & (across < hi)
                if not b.any(): continue
                u, v = along[b], across[b]; left, right = v - max(lo, ends[0]), min(hi, ends[1]) - v; gap[b] = np.maximum(np.minimum(left, right), 0); side[b] = np.where(left < right, 1, -1); a, z = max(lo, v.min()), min(hi, v.max()); p = pieces[used % len(pieces)]; used += 1
                part = min(1, (u1 - u0) / max(z - a, .10) / (p.shape[1] / p.shape[0]))   # a short board uses a part of the picture, so the grain is not squeezed
                x = (u - u0) / (u1 - u0) * part + rng.random() * (1 - part); x = 1 - x if rng.random() < .5 else x; y = (z - v) / max(z - a, .10)
                if real: x, y = u / real + rng.random() * 2, v / real + rng.random() * 2
                t = sample(p, x, y); t = np.minimum(t * np.maximum(t.mean(-1, keepdims=True), .01) ** (layer.get("contrast", 1) - 1), 1.45); light = t.mean(-1); shade = rng.uniform(.93, 1.07); color[b] = want * t * (shade if boards else 1); height[b] = np.clip(light - 1, -.8, .35); shine[b] = np.clip(.62 - .18 * (light - 1), .4, .85)
                if relief is not None: height[b] = (sample(relief, x, y)[:, 0] - relief.mean()) * 1.2
                if rough is not None: shine[b] = np.clip(sample(rough, x, y)[:, 0] - np.median(rough) + .60, .35, .9)
        done = mask * (color.sum(-1) > 0); w = done[..., None]
        px = float(np.median(np.hypot(*np.gradient(along))[inside]))
        if "marks" in layer: stamp(layer, folder, inside & (mask > .9), piece, along, across, gap, side, px, color, height, want, rng)
        gap = gap / layer.get("gap", 1); line, worn = 1 - ramp(.0015, .0055, gap), ramp(.004, .007, gap) * (1 - ramp(.008, .016, gap))   # dark gap, then a lighter worn edge
        soft = np.asarray(to_image(orm[..., 0]).filter(ImageFilter.GaussianBlur(size / 80)), np.float32) / 255; orm[..., 0] += (soft - orm[..., 0]) * fresh * done
        normal += (np.array([.5, .5, 1], np.float32) - normal) * (fresh * done)[..., None]; height -= .8 * line * fresh
        color = np.clip(color, 0, 1) * ((ramp(0, .02, gap) * .18 + .82) * (1 + .22 * worn) * (1 - .85 * line) * np.clip(orm[..., 0] * 1.25, .35, 1) ** .5)[..., None]
        if "shadow" in layer: dark = 1 - layer["shadow"] * np.clip((soften(height, 7 * size / 2048) - height) * 1.6, 0, .8); color *= dark[..., None]; orm[..., 0] *= 1 + (dark - 1) * done
        if "contact" in layer: color *= (1 - layer["contact"] * np.clip(1.8 * soften(metal, 9 * size / 2048), 0, 1))[..., None]
        if "edge" in layer: color *= (1 + 3 * layer["edge"] * np.clip(1 - soften(metal, 3 * size / 2048) - .12, 0, .5))[..., None]
        depth += height * done * layer.get("bumps", 4.5) * size / 2048 * px * 1000
        base = base * (1 - w) + color * w; dy, dx = np.gradient(height * done); k = layer.get("bumps", 4.5) * size / 2048
        N = normal * 2 - 1; N[..., 0] -= dx * k * done; N[..., 1] += dy * k * done; normal = N / np.linalg.norm(N, axis=-1, keepdims=True) * .5 + .5
        orm[..., 1] = orm[..., 1] * (1 - done) + shine * done; orm[..., 2] *= 1 - done * (layer["on"] == "nonmetal")
    y, x = np.mgrid[:size, :size] * 1024 / size
    for cx, cy, hw, hh in recipe.get("black", []):
        r = min(hw, hh); hole = 1 - ramp(-1, 1.5, np.hypot(np.maximum(abs(x - cx) - hw + r, 0), np.maximum(abs(y - cy) - hh + r, 0)) - r); base *= 1 - .93 * hole[..., None]; orm[..., 2] *= 1 - hole; orm[..., 1] = np.maximum(orm[..., 1], hole * .9)
    glb.put("basecolor", base); glb.put("normal", normal); glb.put("orm", orm); return base, depth

if __name__ == "__main__":
    src, out, recipe = sys.argv[1:4]; assert os.path.abspath(src) != os.path.abspath(out), "write to a new file, so the bake can be used again"
    g = Glb(src); base, depth = apply(g, json.load(open(recipe, encoding="utf-8")), os.path.dirname(os.path.abspath(recipe))); g.save(out)
    name = os.path.splitext(out)[0]; to_image(base).resize((1024, 1024)).save(name + "-colour.png"); to_image(.5 + depth / 16).save(name + "-height.png")   # middle grey = the flat surface, black = 8 mm lower
    print(out, "%.1f MB" % (os.path.getsize(out) / 1e6))
