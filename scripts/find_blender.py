"""python find_blender.py    prints the path of Blender. Set BLENDER to choose one."""
import glob, os, re, shutil, sys

PLACES = ("C:/Program Files/Blender Foundation/Blender */blender.exe", "C:/Program Files (x86)/Steam/steamapps/common/Blender/blender.exe",
          "/Applications/Blender.app/Contents/MacOS/Blender", "/snap/bin/blender")


def find_blender():
    chosen = os.environ.get("BLENDER")
    if chosen:
        return chosen.replace("\\", "/") if os.path.isfile(chosen) else None
    newest = lambda path: [int(n) for n in re.findall(r"\d+", path)]
    found = [p for place in PLACES for p in sorted(glob.glob(place), key=newest, reverse=True)]
    path = shutil.which("blender") or next(iter(found), None)
    return path and path.replace("\\", "/")


if __name__ == "__main__":
    print(find_blender() or sys.exit("Blender was not found. Set BLENDER to the full path of the program."))
