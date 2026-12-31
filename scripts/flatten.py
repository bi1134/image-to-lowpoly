"""Cuts pieces of one material (boards, panels) out of a picture, flattens them and stacks them into one square reference picture.
python flatten.py picture.jpg ref.jpg "x,y x,y x,y x,y" ["x,y ..." ...]
Corners in picture pixels, in this order: start of the grain left side, end of the grain left side, end right side, start right side. The grain then runs left to right."""
import sys, numpy as np; from PIL import Image
src, out, *quads = sys.argv[1:]; im = Image.open(src).convert("RGB"); assert quads, "give at least one piece"
W, H = 1024, 1024 // len(quads); sheet = Image.new("RGB", (W, H * len(quads)))
for i, text in enumerate(quads):
    q = [tuple(map(float, p.split(","))) for p in text.split()]; assert len(q) == 4, f"need 4 corners: {text}"
    A, b = [], []
    for (x, y), (X, Y) in zip([(0, 0), (W, 0), (W, H), (0, H)], q): A += [[x, y, 1, 0, 0, 0, -X * x, -X * y], [0, 0, 0, x, y, 1, -Y * x, -Y * y]]; b += [X, Y]
    sheet.paste(im.transform((W, H), Image.PERSPECTIVE, np.linalg.solve(np.array(A), np.array(b)), Image.BICUBIC), (0, i * H))
sheet.save(out, quality=95); print(out, "middle colour", [int(v) for v in np.median(np.asarray(sheet).reshape(-1, 3), 0)])
