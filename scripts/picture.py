"""Usage: python picture.py "prompt" out.png [ratio] [seed] [--ref=picture.png ...]
--ref: up to 4 pictures to edit or copy a character from (Cloudflare only). Call them "image 1", "image 2" in the prompt.
Free images. Uses Cloudflare (FLUX.2 klein 4B) if FREE_IMAGE_CF_ACCOUNT and FREE_IMAGE_CF_TOKEN are set,
otherwise Hugging Face (Z-Image Turbo, no account)."""
import base64, io, json, os, random, re, sys, urllib.error, urllib.request as u, uuid

CF = "https://api.cloudflare.com/client/v4/accounts/{}/ai/run/@cf/black-forest-labs/flux-2-klein-4b"
HF = "https://tongyi-mai-z-image-turbo.hf.space"  # shortcut: one public host, add another Space if it goes away
SIZES = {"1:1": "1024x1024", "9:7": "1152x896", "7:9": "896x1152", "4:3": "1152x864", "3:4": "864x1152",
         "3:2": "1248x832", "2:3": "832x1248", "16:9": "1280x720", "9:16": "720x1280", "21:9": "1344x576", "9:21": "576x1344"}


def small_png(path):   # Cloudflare takes input pictures only below 512x512
    from PIL import Image
    im = Image.open(path).convert("RGB"); im.thumbnail((511, 511)); out = io.BytesIO(); im.save(out, "PNG")
    return out.getvalue()


def cloudflare(prompt, ratio, seed, account, token, refs=()):
    width, height = SIZES[ratio].split("x")
    mark = uuid.uuid4().hex
    fields = {"prompt": prompt, "width": width, "height": height, "seed": seed}
    body = "".join(f'--{mark}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n' for k, v in fields.items()).encode()
    for i, path in enumerate(refs):
        body += f'--{mark}\r\nContent-Disposition: form-data; name="input_image_{i}"; filename="{i}.png"\r\nContent-Type: image/png\r\n\r\n'.encode() + small_png(path) + b"\r\n"
    req = u.Request(CF.format(account), body + f"--{mark}--\r\n".encode(),
                    {"Authorization": f"Bearer {token}", "Content-Type": f"multipart/form-data; boundary={mark}"})
    return base64.b64decode(json.load(u.urlopen(req, timeout=120))["result"]["image"])


def hugging_face(prompt, ratio, seed):
    data = [prompt, f"{SIZES[ratio]} ( {ratio} )", seed, 8, 3.0, False, []]
    req = u.Request(f"{HF}/gradio_api/call/generate", json.dumps({"data": data}).encode(),
                    {"Content-Type": "application/json"})
    event = json.load(u.urlopen(req, timeout=30))["event_id"]
    reply = u.urlopen(f"{HF}/gradio_api/call/generate/{event}", timeout=170).read().decode()
    url = re.search(r'"url":\s*"([^"]+)"', reply)
    if not url:
        sys.exit(f"No image came back (often the daily free limit). Server said: {reply[-400:]}")
    return u.urlopen(url[1], timeout=60).read()


def main(prompt, out, ratio="1:1", seed=None, refs=()):
    if ratio not in SIZES:
        sys.exit(f"Unknown ratio {ratio}. Use one of: {', '.join(SIZES)}")
    stem = os.path.splitext(out)[0]
    for path in (stem + ".png", stem + ".jpg"):
        if os.path.exists(path):
            sys.exit(f"{path} already exists. Pick a new name.")
    seed = int(seed) if seed else random.randrange(1, 2**31)
    account, token = (os.environ.get(k, "").strip() for k in ("FREE_IMAGE_CF_ACCOUNT", "FREE_IMAGE_CF_TOKEN"))
    if bool(account) != bool(token):
        sys.exit("Set both FREE_IMAGE_CF_ACCOUNT and FREE_IMAGE_CF_TOKEN, or neither.")
    if refs and not token:
        sys.exit("Input pictures need the Cloudflare keys.")
    if len(refs) > 4:
        sys.exit("Use at most 4 input pictures.")
    name = "Cloudflare" if token else "Hugging Face"
    try:
        image = cloudflare(prompt, ratio, seed, account, token, refs) if token else hugging_face(prompt, ratio, seed)
    except urllib.error.HTTPError as e:
        sys.exit(f"{name} refused ({e.code}): {e.read().decode(errors='replace')[:400]}")
    # The server picks the format, so name the file after what it really is.
    ext = ".png" if image.startswith(b"\x89PNG") else ".jpg" if image.startswith(b"\xff\xd8") else None
    if not ext:
        sys.exit(f"{name} did not return a PNG or JPEG.")
    with open(stem + ext, "xb") as f:
        f.write(image)
    print(f"{os.path.abspath(stem + ext)}  {SIZES[ratio]}  seed={seed}  {name}")


if __name__ == "__main__":
    refs = [a[6:] for a in sys.argv[1:] if a.startswith("--ref=")]
    args = [a for a in sys.argv[1:] if not a.startswith("--ref=")]
    if not 2 <= len(args) <= 4:
        sys.exit(__doc__)
    main(*args, refs=refs)
