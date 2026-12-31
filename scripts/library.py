"""Finds and downloads real scanned materials from Poly Haven (CC0: free for any use).
python -I library.py find sheet.png wood oak            thumbnails of the textures whose name or tags hold all the words
python -I library.py get folder oak_veneer_01 [2k]      colour.jpg, height.jpg and rough.jpg, checked against the site's checksums"""
import hashlib, io, json, os, sys, time, urllib.request as web
from concurrent.futures import ThreadPoolExecutor
def fetch(url):
    for i in range(6):
        try: return web.urlopen(web.Request(url, headers={"User-Agent": "image-to-lowpoly/1.0"}), timeout=40).read()
        except Exception as e: error = e; time.sleep(1)
    raise error
if sys.argv[1] == "find":
    from PIL import Image, ImageDraw
    out, *words = sys.argv[2:]; found = [k for k, v in json.loads(fetch("https://api.polyhaven.com/assets?t=textures")).items() if all(w.lower() in " ".join([k, v["name"], *v["categories"], *v["tags"]]).lower() for w in words)][:35]
    if not found: sys.exit("nothing found; use fewer or other words")
    thumb = lambda k: Image.open(io.BytesIO(fetch(f"https://cdn.polyhaven.com/asset_img/thumbs/{k}.png?height=256"))).convert("RGB").resize((256, 256))
    with ThreadPoolExecutor(8) as pool: pictures = list(pool.map(thumb, found))
    sheet = Image.new("RGB", (256 * 7, 276 * ((len(found) + 6) // 7))); d = ImageDraw.Draw(sheet)
    for i, (k, p) in enumerate(zip(found, pictures)): sheet.paste(p, (i % 7 * 256, i // 7 * 276 + 20)); d.text((i % 7 * 256 + 4, i // 7 * 276 + 4), k, fill="white")
    sheet.save(out); print(len(found), "found:", *found)
else:
    folder, name, *size = sys.argv[2:]; files = json.loads(fetch(f"https://api.polyhaven.com/files/{name}")); os.makedirs(folder, exist_ok=True)
    for theirs, ours in (("Diffuse", "colour"), ("Displacement", "height"), ("Rough", "rough")):
        f = files[theirs][(size or ["2k"])[0]]["jpg"]; data = fetch(f["url"]); assert hashlib.md5(data).hexdigest() == f["md5"], f"{theirs} arrived damaged"
        open(os.path.join(folder, ours + ".jpg"), "wb").write(data); print(f"{ours}.jpg {len(data) / 1e6:.1f} MB")
    open(os.path.join(folder, "SOURCE.txt"), "w").write(f"https://polyhaven.com/a/{name}  CC0\n")
