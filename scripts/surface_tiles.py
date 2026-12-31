# Makes the repeating surface maps for the browser. Each JPEG holds bump direction in red/green and light/dark detail in blue. Usage: python env/tiles.py preview/surface
import sys, numpy as np
from PIL import Image, ImageDraw, ImageFilter
OUT = sys.argv[1]; N = 1024; R = np.random.default_rng(5); fy, fx = np.meshgrid(np.fft.fftfreq(N)*N, np.fft.fftfreq(N)*N, indexing="ij")
def noise(lo, hi, slope=1., ax=1., ay=1.):      # repeating noise with details between lo and hi per tile; ax/ay stretch it; result has mean 0, spread 1
    f = np.hypot(fx*ax, fy*ay); w = np.where((f >= lo) & (f <= hi), np.maximum(f, 1)**-slope, 0); a = np.fft.ifft2(np.fft.fft2(R.standard_normal((N, N)))*w).real; return (a-a.mean())/a.std()
def cells(n, warp=0.):                            # repeating cracks: distance to the nearest edge between n random cells, in tile units
    p = R.random((n, 2)); y, x = np.mgrid[0:N, 0:N]/N; x = x+noise(2, 60, 1.2)*warp; y = y+noise(2, 60, 1.2)*warp; a = np.full((N, N), 9.); b = a.copy()
    for px, py in p: d = np.hypot((x-px+.5) % 1-.5, (y-py+.5) % 1-.5); b = np.minimum(b, np.maximum(a, d)); a = np.minimum(a, d)
    return b-a
sm = lambda x, a, b: (lambda t: t*t*(3-2*t))(np.clip((x-a)/(b-a), 0, 1))
def save(name, h, shade, metres, depth):          # h: height 0..1 = depth metres
    k = depth*N/metres; dx = (np.roll(h, -1, 1)-np.roll(h, 1, 1))/2*k; dy = (np.roll(h, -1, 0)-np.roll(h, 1, 0))/2*k; l = np.sqrt(dx*dx+dy*dy+1); shade = shade-shade.mean()
    a = np.dstack([-dx/l*.5+.5, dy/l*.5+.5, np.clip(shade*.5+.5, 0, 1)]); Image.fromarray((a*255+.5).astype(np.uint8)).save(f"{OUT}/{name}.jpg", quality=90, subsampling=0); print(name, "slope", round(float(np.hypot(dx, dy).mean()), 3), "shade spread", round(float(shade.std()), 3)); return a
y, x = np.mgrid[0:N, 0:N]/N; T = {}
# concrete, 2.4 m: boards of the old mould, sand grain, air holes, hairline cracks, stains running down
g = noise(60, 480, .5); m = noise(4, 60, 1.1); board = np.abs((y*8) % 1-.5)*2; line = sm(board, .955, .995)*sm(noise(2, 12, 1.), -1.2, .3); per = np.repeat(R.standard_normal(8), N//8)[:, None]
pit = sm(noise(26, 60, .6), 1.9, 2.5)+.7*sm(noise(60, 130, .5), 2.3, 2.9); cr = sm(cells(7, .018), .0065, .001)*sm(noise(2, 8, 1.), .1, .7); run = noise(3, 90, 1.1, 1, 9)
T["concrete"] = save("concrete", .5+.035*g+.07*m-.45*pit-.35*cr-.30*line+.03*per, .10*g+.13*m-.75*pit-.75*cr-.38*line+.09*per+.17*run, 2.4, .012)
# paving stone, 1.6 m
g = noise(80, 500, .4); m = noise(5, 80, 1.); chip = sm(noise(10, 50, .9), 1.4, 1.9); cr = sm(cells(9, .02), .007, .001)*sm(noise(2, 7, 1.), .2, .8)
T["stone"] = save("stone", .5+.05*g+.12*m-.25*chip-.4*cr, .13*g+.15*m-.16*chip-.7*cr, 1.6, .012)
# bark, 1.6 m: long upright plates with deep splits
q = noise(3, 60, 1.3, 1, 5); rid = 1-np.abs(q)/1.4; f2 = noise(8, 110, 1.2, 1, 5); fine = noise(50, 350, .7, 1, 1.8); split = sm(np.abs(noise(3, 40, 1.4, 1, 5)), .17, .0)
T["bark"] = save("bark", .55+.16*rid+.10*f2+.03*fine-.40*split, .16*rid+.17*f2+.10*fine-.55*split, 1.6, .030)
# moss, 0.7 m: small cushions
c = cells(90, .006); cu = sm(c, 0, .07); g = noise(40, 260, .8); m = noise(4, 40, 1.)
T["moss"] = save("moss", .35+.35*cu+.10*g+.08*m, .34*cu+.20*g+.12*m, .7, .010)
# old paint, 1.4 m: scratches, chips, runs
g = noise(120, 500, .3); m = noise(4, 50, 1.1); im = Image.new("L", (N*2, N*2)); d = ImageDraw.Draw(im)
for _ in range(240): p = R.random(2)*N*2; a = R.normal(0, .5) if R.random() < .6 else R.random()*6.3; L = R.exponential(70)+12; d.line([tuple(p), tuple(p+L*np.array([np.cos(a), np.sin(a)]))], fill=int(R.uniform(60, 220)), width=2)
s = np.asarray(im, float)/255; s = np.maximum(np.maximum(s[:N, :N], s[N:, :N]), np.maximum(s[:N, N:], s[N:, N:])); chip = sm(noise(8, 120, 1.), 2.05, 2.25)
T["paint"] = save("paint", .6+.015*g+.05*m-.25*s-.45*chip, .045*g+.10*m-.30*s-.75*chip+.13*noise(3, 80, 1.1, 1, 8), 1.4, .005)
# one leaf, base at the bottom: outline in alpha, veins and folds as light/dark
n = 256; v, u = np.mgrid[0:n, 0:n]; t = (1-(v+.5)/n)*1.14-.06; u = ((u+.5)/n*2-1)*.40/.31; wd = .93*np.sin(np.pi*np.clip(t, 0, 1)**.72)**.85*(1+.035*np.sin(t*95)); al = sm(wd-np.abs(u), -.012, .012)*sm(t, .0, .02); al = np.maximum(al, (np.abs(u) < .022)*(t < .1))
mid = np.exp(-(u/.022)**2); k = t*9-np.abs(u)*3.4; vein = np.exp(-(((k+.5) % 1-.5)/.075)**2)*(np.abs(u) < wd*.92)*(1-np.abs(u)*.5); net = np.asarray(Image.fromarray((R.random((40, 40))*255).astype(np.uint8)).resize((n, n), 3), float)/255-.5
sh = .62+.20*sm((k+.5) % 1, 0, .9)-.10*np.abs(u)+.24*mid+.17*vein+.10*net-.22*sm(np.abs(u)/np.maximum(wd, .01), .82, 1.); Image.fromarray((np.dstack([np.clip(sh, 0, 1)]*3+[al])*255).astype(np.uint8), "RGBA").save(f"{OUT}/leaf.png", optimize=True)
# one fern leaflet on a triangle (base 0..1 at the bottom, tip at the top middle): small round lobes along a rib
t = 1-(v+.5)/n; w = np.abs((np.mgrid[0:n, 0:n][1]+.5)/n*2-1); edge = np.maximum(1-t, .01); k = (t*11-w*2.2) % 1; al = sm(edge*(.30+.68*np.sin(np.pi*np.clip(k, 0, 1))**.55)-w, -.02, .02); al = np.maximum(al, w < .05); al[w > edge] = .62      # outside the triangle: the average, so far-away ferns keep their fullness
fs = .55+.25*k*(1-w)+.30*np.exp(-(w/.05)**2)+.18*np.exp(-((k-.5)/.10)**2)-.10*w; Image.fromarray((np.dstack([np.clip(fs, 0, 1)]*3+[al])*255).astype(np.uint8), "RGBA").save(f"{OUT}/fern.png", optimize=True)
if len(sys.argv) > 2:                             # a picture to check them by eye, lit from the upper left, each tile shown twice across
    S = []
    for k_, a in T.items(): nx, ny = a[..., 0]*2-1, a[..., 1]*2-1; l = np.clip((-.5*nx+.6*ny+.62*np.sqrt(np.clip(1-nx*nx-ny*ny, 0, 1))), 0, 1); q = np.clip(l*.62*2**((a[..., 2]-.5)*2.4), 0, 1); S.append(np.tile(q, (1, 2))[::2, ::2])
    lf = np.zeros((512, 1024)); z = np.dstack([sh*al]); lf[128:384, 100:356] = z[..., 0]; Image.fromarray((np.vstack([np.hstack([S[0], S[1]]), np.hstack([S[2], S[3]]), np.hstack([S[4], lf])])*255).astype(np.uint8)).save(sys.argv[2])
