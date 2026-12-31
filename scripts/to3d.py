"""python to3d.py image.png out.glb   -> textured GLB from one image, on a free Hugging Face app (it removes the background itself)."""
import os, shutil, sys, time
from gradio_client import Client, handle_file
from huggingface_hub import get_token
src, out = sys.argv[1:3]
if os.path.exists(out): sys.exit(f"{out} already exists; pick a new name")
if not get_token(): sys.exit("Not logged in to Hugging Face. The user must run `hf auth login` themselves.")
t = time.time()
# 512 on purpose: 1024 ran out of memory on the free GPU and fell back to a broken low-detail mesh
try: r = Client("Upsampler/trellis-2", token=get_token(), verbose=False).predict(image=handle_file(src), seed=11, resolution="512", decimation_target=100000, texture_size=2048, api_name="/image_to_glb")
except Exception as e: sys.exit(f"The 3D app refused or failed: {str(e)[:300]}")
shutil.copy(r if isinstance(r, str) else r.get("path") or r.get("value"), out)
print("model:", out, round(time.time() - t), "s")
