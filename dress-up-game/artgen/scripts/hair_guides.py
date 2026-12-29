"""Rough colour guides for each hairstyle. They only tell the painter where hair goes; none of these pixels ship."""
import sys
from pathlib import Path
import cv2, numpy as np
from PIL import Image
sys.path.insert(0, str(Path(__file__).parent))
import cut, make_masks
from masks import poly, ROOT, W, H
base = np.asarray(Image.open(ROOT / "out/base/c.png").convert("RGB")).astype("f4") / 255
alpha = cut.matte(Image.open(ROOT / "out/base/c.png"))[..., 3]
model = cut.skin_model(base, (np.asarray(poly(make_masks.CUT["skin"][0], blur=0)) > 0) & (alpha > .98))
M = lambda shapes, b=0: np.asarray(poly(shapes, blur=b)).astype("f4") / 255
scalp = (M(make_masks.CUT["scalp"][0]) > 0) & (M(make_masks.CUT["features"][0]) == 0) & (cut.skin_dist(base, model) > 4.2) & (alpha > .5)
rng = np.random.default_rng(4)
streak = cv2.GaussianBlur(rng.standard_normal((H, W)).astype("f4"), (0, 0), sigmaX=1.6, sigmaY=34); streak /= streak.std()
def mir(p): return [(842 - x, y) for x, y in p]
BANGS = [(350,172),(384,140),(421,130),(458,140),(492,172),(487,216),(474,206),(462,212),(448,196),(434,212),(421,200),(406,212),(392,196),(380,212),(368,206),(355,216)]
SWEEP = [(350,172),(384,136),(421,128),(458,138),(492,172),(490,250),(478,238),(470,208),(440,190),(405,176),(384,196),(372,222),(364,250),(352,250)]
LOCK = [(346,176),(364,206),(368,262),(364,340),(352,430),(336,430),(340,330),(340,240)]
LONG = [(340,150),(502,150),(546,300),(612,520),(655,770),(585,905),(520,800),(322,800),(257,905),(187,770),(230,520),(296,300)]
SLIM = [(340,150),(502,150),(532,300),(566,520),(600,780),(548,930),(505,800),(337,800),(294,930),(242,780),(276,520),(310,300)]
PUFF = [(330,140),(512,140),(572,260),(618,400),(630,560),(585,690),(520,640),(322,640),(257,690),(212,560),(224,400),(270,260)]
def ring(cx, cy, rx, ry, t):
    im = np.zeros((H, W), "u1"); cv2.ellipse(im, (cx, cy), (rx, ry), 0, 0, 360, 255, t); return im.astype("f4") / 255
def braid():
    im = np.zeros((H, W), "f4")
    for i in range(11):
        t = i / 10; x, y = int(488 + 16 * np.sin(t * 2.6)), int(285 + 330 * t); r = int(27 - 11 * t)
        e = np.zeros((H, W), "u1"); cv2.ellipse(e, (x, y), (r, 23), 24 if i % 2 else -24, 0, 360, 255, -1); im = np.maximum(im, e / 255. * (0.82 if i % 2 else 1))
    return im
# a high ponytail: it rises from the knot, turns over and falls behind her left shoulder
TAIL = [(424,122),(420,92),(436,58),(474,40),(522,48),(572,84),(612,146),(640,230),(664,330),(684,440),(690,550),(676,660),(640,770),(596,850),(604,770),(584,820),(590,720),(566,640),(572,540),(560,440),(552,340),(536,260),(512,190),(484,140),(456,128)]
KNOT = [(418,134),(424,104),(446,92),(470,100),(476,126),(456,142)]
LOCKS_L = [(346,176),(362,206),(364,262),(360,318),(352,352),(346,318),(346,240)]
LOCKS_R = [(496,176),(480,206),(478,262),(482,318),(490,352),(496,318),(496,240)]
S = {  # colour, behind-the-body shapes, in-front shapes, extra coverage maps
    "raven": ((52,42,52), [LONG], [BANGS, LOCK, mir(LOCK)], []),
    "silver": ((208,209,226), [SLIM], [SWEEP, LOCK, mir(LOCK)], []),
    "rose": ((226,150,172), [PUFF], [SWEEP, LOCK, mir(LOCK)], []),
    "honey": ((222,182,118), [], [SWEEP], [braid]),
    "updo": ((46,38,48), [], [SWEEP, [(345,180),(362,215),(362,380),(352,540),(338,540),(340,320)], [(497,180),(480,215),(480,380),(490,540),(504,540),(502,320)], ("ellipse",372,92,470,150)],
             [lambda: ring(385,78,25,46,17), lambda: ring(457,78,25,46,17), lambda: ring(421,64,20,46,15)]),
    "violet": ((112,80,162), [TAIL], [SWEEP, LOCKS_L, LOCKS_R, KNOT], []),
    "lilac": ((184,158,216), [[(336,150),(421,100),(506,150),(520,236),(508,308),(334,308),(322,236)]], [BANGS, [(338,170),(366,206),(370,262),(362,306),(334,304),(326,236)], [(504,170),(476,206),(472,262),(480,306),(508,304),(516,236)]], []),
}
for k, (col, back, front, extra) in S.items():
    if sys.argv[1:] and k not in sys.argv[1:]:
        continue
    f = np.maximum.reduce([M(front, 0), scalp.astype("f4")] + [e() for e in extra])
    b = (M(back, 0) if back else np.zeros((H, W), "f4")) * (alpha < .5)
    m = cv2.GaussianBlur(np.maximum(f, b), (0, 0), 1.6)
    keep = M(make_masks.CUT["face"][0]) * 0 + 1
    c = np.array(col, "f4") / 255
    shade = np.where(b > f, 0.74, 1.0) + 0.09 * streak
    # soft highlight band across the crown
    yy = np.arange(H)[:, None]; shade = shade + 0.16 * np.exp(-((yy - 158) / 11.) ** 2) * (f > 0)
    out = base * (1 - m[..., None]) + (c * shade[..., None]).clip(0, 1) * m[..., None]
    Image.fromarray((out.clip(0, 1) * 255).round().astype("uint8")).save(ROOT / f"out/hair_guide_{k}.png")
print("guides:", ", ".join(S))
