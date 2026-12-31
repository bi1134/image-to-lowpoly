"""python cutout.py picture.jpg out.png     removes a plain light background, for to3d_local.sh. Look at the result: slits become holes in the model."""
import sys, numpy as np; from PIL import Image, ImageDraw, ImageFilter
im = Image.open(sys.argv[1]).convert("RGB"); a = np.asarray(im, np.float32); W, H = im.size
m = Image.fromarray((((a.max(-1) - a.min(-1) < 26) & (a.mean(-1) > 105)) * 255).astype(np.uint8)).copy()   # without the copy the fill does nothing
for p in ((0, 0), (W - 1, 0), (0, H - 1), (W - 1, H - 1), (W // 2, H - 4)):
    if m.getpixel(p) == 255: ImageDraw.floodfill(m, p, 128)
k = Image.fromarray(((np.asarray(m) != 128) * 255).astype(np.uint8)).filter(ImageFilter.MedianFilter(7)).filter(ImageFilter.MaxFilter(17)).filter(ImageFilter.MinFilter(17))   # drop specks, then close slits
ys, xs = np.nonzero(np.asarray(k)); ImageDraw.floodfill(k, (int(np.median(xs)), int(np.median(ys))), 128)
k = Image.fromarray(((np.asarray(k) == 128) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(.8)); im.putalpha(k); im.save(sys.argv[2]); print(sys.argv[2], "object covers %.0f%% of the picture" % (np.asarray(k).mean() / 2.55))
