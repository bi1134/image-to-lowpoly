"""python selftest_material.py box_low.glb       (the box that selftest.py writes)
Puts a striped picture on the box and checks, in 3D, that the stripes follow the asked direction on every side and that the metal and size rules hold."""
import json, os, sys, tempfile, numpy as np; from PIL import Image
from material import Glb, apply, charts
src = sys.argv[1]; d = tempfile.mkdtemp(); rows = (np.random.default_rng(1).random((64, 1)) * 200 + 30).repeat(256, 1).repeat(4, 0)
Image.fromarray(np.stack([rows] * 3, -1).astype(np.uint8)).save(os.path.join(d, "stripes.png"))
for extra in ({}, {"metres": .5}):
    g = Glb(src); base, _ = apply(g, {"size": 512, "layers": [{"on": "nonmetal", "picture": "stripes.png", "grain": "xz", "boards": 0, "color": [120, 120, 120], **extra}]}, d); rng = np.random.default_rng(2); sides = 0
    for chart in charts(g, 512):
        P, C = [], []
        for p, t in chart:
            w = rng.dirichlet((1, 1, 1), 1500); w = w[w.min(1) > .06]; q = (w @ t).astype(int); P.append(w @ p); C.append(base[q[:, 1], q[:, 0], 0])
        P, C = np.concatenate(P), np.concatenate(C); thin = np.ptp(P, 0).argmin(); assert np.ptp(P, 0)[thin] < 1e-3, "this side is not flat"
        grain = 0 if thin != 0 else 2; across = 3 - thin - grain; o = P[:, across].argsort(); near = np.abs(np.diff(P[o, across])) < 5e-4
        assert C.std() > .05, "no stripes"; assert np.median(np.abs(np.diff(C[o]))[near]) < C.std() * .25, f"stripes run the wrong way on the side facing {'xyz'[thin]}"; sides += 1
    assert sides == 6, sides
Image.new("RGB", (64, 64), (128, 128, 128)).save(os.path.join(d, "plain.png")); g = Glb(src); base, _ = apply(g, {"size": 1024, "layers": [{"on": "nonmetal", "picture": "plain.png", "boards": .3, "gap": 3, "color": [120, 120, 120]}]}, d)
for chart in charts(g, 1024):   # the dark lines at the outer edges must lie on the model, not in the margin around it
    P, C = [], []
    for p, t in chart: w = rng.dirichlet((1, 1, 1), 20000); q = (w @ t).astype(int); P.append(w @ p); C.append(base[q[:, 1], q[:, 0], 0])
    P, C = np.concatenate(P), np.concatenate(C); thin = np.ptp(P, 0).argmin(); v = P[:, 3 - thin - (0 if thin != 0 else 2)]; rim = np.minimum(v - v.min(), v.max() - v) < .004
    assert np.median(C[rim]) < np.median(C) * .5, "no dark line at the edge of the outer board"
y, x = np.mgrid[:200, :200]; Image.fromarray(np.where(np.hypot(x - 100, y - 100) < 20, 13, 128).astype(np.uint8)).convert("RGB").save(os.path.join(d, "hole.png"))
def holes(count): g = Glb(src); return apply(g, {"size": 1024, "layers": [{"on": "nonmetal", "picture": "plain.png", "boards": 0, "color": [120, 120, 120], "marks": {"picture": "hole.png", "scale": 2000, "middle": [[100, 100, 90, 90]], "count": count, "depth": 3}}]}, d)
(a, flat), (b, low) = holes(0), holes(12); hit = low < -1   # shallow, dark, and nothing changes beside the marks
assert abs(flat).max() < .01 and 2.4 < -low.min() < 3.1, f"marks are {-low.min():.2f} mm deep, wanted about 2.7"; assert 6 < hit.sum() / (np.pi * (.01 / .6 * 1024 * .3) ** 2) < 40 and b[hit].mean() < a[hit].mean() * .5; assert (abs(a - b).max(-1) > .01).mean() < .02, "marks changed the plain wood"
g = Glb(src); before = g.picture("basecolor", 256)
try: apply(g, {"size": 256, "layers": [{"on": "nonmetal", "picture": "stripes.png", "height": "stripes.png", "color": [9, 9, 9]}]}, d); sys.exit("a scan without its size was accepted")
except AssertionError: pass
out = os.path.join(d, "o.glb"); g = Glb(src); apply(g, {"size": 256, "layers": [{"on": "nonmetal", "color": [60, 90, 120]}]}, d); g.save(out); n = Glb(out)
assert (n.array(0) == g.array(0)).all() and n.picture("basecolor", 256).shape == before.shape; print("MATERIAL SELFTEST PASS")
