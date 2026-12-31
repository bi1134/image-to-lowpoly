"""Draws models so that you can judge them, about 10 seconds. Run it with normal Python; it starts Blender itself.
python look.py sides out.png model.glb[@turn] ... [concept.jpg]   five sides of each model, one row per model; the last model also with its triangles, and with *_lid parts open
python look.py close out.png model.glb[@turn] ["name:az,el,x,y,z,width" ...]   close-ups; six general ones when you name none
@turn: degrees to turn a model when its front is not in the first column, for example raw.glb@90. This is not the turn of `open_high`: that one wants the front at +X.
az, el: camera direction in degrees. az 0 = front, 90 = the object's side at +x, 180 = back; el 90 = from above.
x, y, z: the point to look at, as a share of the object's own size. 0,0,0 = middle, x right, y to the back, z up, so the top front edge is 0,-.5,.5. width: how much of the longest side fits in the picture."""
import json, math, os, subprocess, sys, tempfile
SIDES = {"Front": (0, 10), "Three-quarter": (35, 20), "Side": (90, 10), "Back": (180, 10), "Above": (0, 65)}
CLOSE = ["Front, upper half:0,20,0,-.4,.25,.6", "Front, lower half:20,0,0,-.4,-.3,.6", "Right side:75,15,.4,0,.1,.6", "Left side:-75,15,-.4,0,.1,.6", "From above:20,55,0,0,.4,.7", "Back:180,20,0,.4,.1,.7"]

def draw(job):
    import bpy
    from mathutils import Matrix, Vector
    bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; col = S.collection; rz = lambda a: Matrix.Rotation(math.radians(a), 4, "Z"); models = []
    def plain(name, c):
        m = bpy.data.materials.new(name); m.use_nodes = True; m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*c, 1); return m
    for path, turn in job["models"]:
        old = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=path); bpy.context.view_layer.update(); obs = [o for o in bpy.data.objects if o not in old and o.type == "MESH"]
        P = [rz(turn) @ o.matrix_world @ v.co for o in obs for v in o.data.vertices]; lo, hi = Vector(map(min, zip(*P))), Vector(map(max, zip(*P))); size = hi - lo
        fit = Matrix.Scale(1 / max(size), 4) @ Matrix.Translation((lo + hi) / -2) @ rz(turn)
        for o, m in [(o, fit @ o.matrix_world) for o in obs]: o.parent = None; o.matrix_world = m
        models.append((obs, size / max(size))); print("MODEL", json.dumps({"file": os.path.basename(path), "triangles": sum(len(p.vertices) - 2 for o in obs for p in o.data.polygons)}))
    wire = []
    if job["wire"]:
        for o in models[-1][0]:
            for mat, thick in ((plain("clay", (.6, .6, .6)), 0), (plain("line", (.02, .02, .02)), .004)):
                d = bpy.data.objects.new("wire", o.data.copy()); col.objects.link(d); d.matrix_world = o.matrix_world; d.data.materials.clear(); d.data.materials.append(mat); wire.append(d)
                if thick: w = d.modifiers.new("w", "WIREFRAME"); w.thickness = thick / o.matrix_world.to_scale()[0]; w.use_replace = True
    # Metal shows only what it reflects, so the studio is bright above and dark below instead of one grey.
    w = bpy.data.worlds.new("w"); S.world = w; w.use_nodes = True; nt = w.node_tree; tc, sx, ramp = (nt.nodes.new("ShaderNode" + n) for n in ("TexCoord", "SeparateXYZ", "ValToRGB")); half = nt.nodes.new("ShaderNodeMapRange"); half.inputs[1].default_value = -1
    e = ramp.color_ramp.elements; e[0].position, e[0].color = .25, (.1, .1, .11, 1); e[1].position, e[1].color = .95, (1, 1, 1, 1); q = e.new(.55); q.color = (.42, .42, .45, 1)
    for a, b in ((tc.outputs["Generated"], sx.inputs[0]), (sx.outputs[2], half.inputs[0]), (half.outputs[0], ramp.inputs[0]), (ramp.outputs[0], nt.nodes["Background"].inputs[0])): nt.links.new(a, b)
    lamps = []
    for pos, wide, power in (((-2.2, -3, 3.2), 1.6, 95), ((3, -1.5, 1.2), 1.2, 28), ((1, 3, 2.6), 1.5, 45)):
        l = bpy.data.objects.new("l", bpy.data.lights.new("l", "AREA")); l.data.size = wide; l.data.energy = power; col.objects.link(l); lamps.append((l, Vector(pos)))
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); col.objects.link(cam); S.camera = cam; cam.data.type = "ORTHO"
    S.render.engine = next(n for n in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT") if n in S.render.bl_rna.properties["engine"].enum_items.keys())
    S.eevee.taa_render_samples = 32; S.view_settings.view_transform = "Standard"; S.render.film_transparent = True; S.render.resolution_x, S.render.resolution_y = job["tile"]
    axis = lambda az, el: Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)))
    def fits(size, az, el):   # the picture width that holds the whole box from this side
        a, b = math.radians(az), math.radians(el); right, up = Vector((math.cos(a), math.sin(a), 0)), axis(a, b + math.pi / 2); reach = lambda v: sum(abs(c * s) for c, s in zip(v, size))
        return 1.05 * max(reach(right), reach(up) * job["tile"][0] / job["tile"][1])
    aim = lambda o, d: d.to_track_quat("-Z", "Y").to_euler()
    for i, (kind, k, az, el, at, width) in enumerate(job["shots"]):
        obs, size = models[k]
        for o in bpy.data.objects:
            if o.type == "MESH": o.hide_render = o not in (wire if kind == "wire" else obs)
        lids = [(o, o.matrix_world.copy()) for o in obs if kind == "open" and "_lid" in o.name]
        for o, m in lids: o.matrix_world = m @ Matrix.Rotation(math.radians(-60), 4, "X")
        d = axis(math.radians(az), math.radians(el)); width = width or max(fits(size, *v) for v in SIDES.values()) * (1.4 if kind == "open" else 1)
        cam.location = Vector(p * s for p, s in zip(at, size)) + d * 5; cam.rotation_euler = aim(cam, -d); cam.data.ortho_scale = width
        for l, p in lamps: l.location = rz(az) @ p; l.rotation_euler = aim(l, -l.location)   # the light follows the camera, so every side is lit the same
        S.render.filepath = f"{job['folder']}/{i}.png"; bpy.ops.render.render(write_still=True)
        for o, m in lids: o.matrix_world = m

def main():
    from PIL import Image, ImageDraw, ImageFont
    if len(sys.argv) < 4 or sys.argv[1] not in ("sides", "close"): sys.exit(__doc__)
    mode, out, rest = sys.argv[1], sys.argv[2], sys.argv[3:]; pics = [a for a in rest if a.lower().endswith((".jpg", ".jpeg", ".png", ".webp"))]; glb = [a for a in rest if ".glb" in a.lower() and ":" not in a[2:]]; views = [a for a in rest if a not in pics + glb]
    models = [(os.path.abspath(p), float(t or 0)) for p, _, t in (a.partition("@") for a in glb)]
    for p in [m[0] for m in models] + pics:
        if not os.path.isfile(p): sys.exit(f"No such file: {p}")
    if not models: sys.exit("Name at least one .glb")
    last = len(models) - 1; name = lambda k: os.path.basename(models[k][0]); shots, labels = [], []
    if mode == "sides":
        lid = b"_lid" in open(models[last][0], "rb").read(200000); cols, tile = len(SIDES), (480, 450)
        for kind, k in [("model", k) for k in range(len(models))] + [("wire", last)] + [("open", last)] * lid:
            for side, (az, el) in SIDES.items(): shots.append((kind, k, az, el, (0, 0, .3 if kind == "open" else 0), 0)); labels.append(f"{name(k)}{dict(wire=', triangles', open=', lid open').get(kind, '')}: {side}")
    else:
        cols, tile = 3, (800, 680)
        for v in views or CLOSE:
            label, _, n = v.rpartition(":")
            try: az, el, x, y, z, width = map(float, n.split(","))
            except ValueError: sys.exit(f'Write a view as "name:az,el,x,y,z,width", not "{v}"')
            shots.append(("model", last, az, el, (x, y, z), width)); labels.append(label or n)
    from find_blender import find_blender
    blender = find_blender() or sys.exit("Blender was not found. Set BLENDER to the full path of the program.")
    with tempfile.TemporaryDirectory() as tmp:
        job = os.path.join(tmp, "job.json"); json.dump({"models": models, "shots": shots, "tile": tile, "wire": mode == "sides", "folder": tmp.replace("\\", "/")}, open(job, "w"))
        r = subprocess.run([blender, "-b", "--factory-startup", "--python-exit-code", "1", "-P", os.path.abspath(__file__), "--", job], capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode: sys.exit(r.stdout[-1500:] + r.stderr[-1500:])
        print("\n".join(l for l in r.stdout.splitlines() if l.startswith("MODEL")))
        bar, font = 30, ImageFont.load_default(18); wide = cols + (mode == "sides" and bool(pics)); rows = -(-len(shots) // cols)
        sheet = Image.new("RGB", (wide * tile[0], rows * (tile[1] + bar)), (30, 30, 34)); pen = ImageDraw.Draw(sheet)
        def put(im, c, r, label):
            x, y = c * tile[0], r * (tile[1] + bar); pen.text((x + 8, y + 4), label, (255, 255, 255), font); back = Image.new("RGB", tile, (178, 178, 182)); im.thumbnail(tile); back.paste(im, ((tile[0] - im.width) // 2, (tile[1] - im.height) // 2), im); sheet.paste(back, (x, y + bar))
        for i, label in enumerate(labels): put(Image.open(f"{tmp}/{i}.png").convert("RGBA"), i % cols, i // cols, label)
        if mode == "sides":
            for i, p in enumerate(pics[:rows]): put(Image.open(p).convert("RGBA"), cols, i, "Concept" if i == 0 else os.path.basename(p))
        sheet.save(out)
    print("SAVED", out, sheet.size)

if __name__ == "__main__":
    draw(json.load(open(sys.argv[sys.argv.index("--") + 1]))) if "--" in sys.argv else main()
