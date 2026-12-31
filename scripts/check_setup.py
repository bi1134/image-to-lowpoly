"""python check_setup.py    says which parts this skill still needs. It never prints a key."""
import importlib.util, os, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from find_blender import find_blender

NEED = {"gradio_client": "gradio_client", "huggingface_hub": "huggingface_hub", "PIL": "pillow", "numpy": "numpy"}


def main():
    ready = True

    def line(ok, name, fix, required=True):
        nonlocal ready
        ready = ready and (ok or not required)
        print(f"{'OK      ' if ok else 'MISSING ' if required else 'OPTIONAL'}  {name}" + ("" if ok else f"\n            {fix}"))

    line(sys.version_info >= (3, 10), f"Python {sys.version.split()[0]}", "Install Python 3.10 or newer: https://www.python.org/downloads/")
    missing = [package for module, package in NEED.items() if not importlib.util.find_spec(module)]
    line(not missing, "Python packages", f'Run: "{sys.executable}" -m pip install {" ".join(missing)}')

    blender = find_blender()
    version = subprocess.run([blender, "--version"], capture_output=True, text=True).stdout.split("\n")[0].strip() if blender else ""
    line(bool(version), version or "Blender", "Install it from https://www.blender.org/download/, or set BLENDER to the full path of the program")

    logged_in = False
    if "huggingface_hub" not in missing:
        from huggingface_hub import get_token
        logged_in = bool(get_token())
    line(logged_in, "Hugging Face login (makes the detailed 3D model)", "Make a free account and a Read token at https://huggingface.co/settings/tokens, then run: hf auth login")

    keys = [bool(os.environ.get(k, "").strip()) for k in ("FREE_IMAGE_CF_ACCOUNT", "FREE_IMAGE_CF_TOKEN")]
    line(all(keys), "Cloudflare keys (about 95 pictures a day, and editing pictures)",
         "Only one of the two keys is set." if any(keys) else "Without them: about 3 pictures a day, or bring your own picture. The README shows how to get them.", required=any(keys))

    local = os.environ.get("TRELLIS_DIR", "")
    line(os.path.isfile(os.path.join(local, "trellis-cli.exe")), "3D model on your own graphics card", "Only for when the free online limit is used up. See the README.", required=False)
    print("\nReady." if ready else "\nNot ready. Fix the lines marked MISSING.")
    return 0 if ready else 1


if __name__ == "__main__":
    sys.exit(main())
