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
def mm(ps): return [mir(p) for p in ps]
def curls(boxes, seed):  # round locks, lighter and darker by turns
    def f():
        im = np.zeros((H, W), "f4"); r = np.random.default_rng(seed)
        for x0, y0, x1, y1, n in boxes:
            for i in range(n):
                e = np.zeros((H, W), "u1"); cv2.ellipse(e, (int(r.uniform(x0, x1)), int(r.uniform(y0, y1))), (int(r.uniform(16, 26)), int(r.uniform(20, 34))), int(r.uniform(-30, 30)), 0, 360, 255, -1); im = np.maximum(im, e / 255. * r.uniform(.78, 1))
        return im * (alpha < .5)
    return f
def plait():  # a loose braid over her right shoulder
    im = np.zeros((H, W), "f4")
    for i in range(13):
        t = i / 12; x, y = int(350 - 14 * np.sin(t * 2.4)), int(280 + 420 * t); r = int(33 - 14 * t)
        e = np.zeros((H, W), "u1"); cv2.ellipse(e, (x, y), (r, 27), 26 if i % 2 else -26, 0, 360, 255, -1); im = np.maximum(im, e / 255. * (0.82 if i % 2 else 1))
    return im
TWIN = [(462,128),(486,100),(530,96),(584,124),(630,190),(664,300),(690,440),(700,580),(676,720),(640,820),(628,740),(600,790),(606,680),(584,560),(566,430),(548,300),(524,210),(496,160)]
WAVES = [(336,140),(506,140),(560,230),(606,340),(596,420),(636,520),(618,610),(640,690),(590,770),(520,720),(322,720),(252,770),(202,690),(224,610),(206,520),(246,420),(236,340),(282,230)]
LAKE = [(340,150),(502,150),(552,320),(620,560),(690,820),(748,1060),(770,1170),(560,1190),(520,900),(322,900),(282,1190),(72,1170),(94,1060),(152,820),(222,560),(290,320)]
SHEET = [(336,140),(506,140),(540,260),(556,420),(570,600),(572,744),(500,744),(342,744),(270,744),(272,600),(286,420),(302,260)]
GLAM = [(330,140),(506,132),(576,230),(626,350),(618,440),(650,540),(620,640),(560,700),(520,620),(322,600),(262,640),(212,560),(226,460),(212,370),(262,250)]
JAW = [(342,176),(364,206),(368,262),(366,304),(336,304),(334,240)]
PONY = [(842 - x, y) for x, y in [(424,122),(420,92),(436,58),(474,36),(524,50),(570,96),(600,180),(622,300),(640,440),(652,600),(654,760),(640,860),(604,800),(596,700),(586,560),(574,420),(560,300),(536,210),(500,150),(456,128)]]
PART = [(350,176),(376,140),(421,126),(466,140),(492,176),(492,250),(480,240),(470,206),(446,180),(424,166),(402,180),(376,206),(362,240),(350,250)]
WISP = [(350,178),(362,206),(362,262),(356,330),(346,366),(342,330),(346,250)]
S = {  # colour, behind-the-body shapes, in-front shapes, extra coverage maps
    "raven": ((52,42,52), [LONG], [BANGS, LOCK, mir(LOCK)], []),
    "silver": ((208,209,226), [SLIM], [SWEEP, LOCK, mir(LOCK)], []),
    "rose": ((226,150,172), [PUFF], [SWEEP, LOCK, mir(LOCK)], []),
    "honey": ((222,182,118), [], [SWEEP], [braid]),
    "updo": ((46,38,48), [], [SWEEP, [(345,180),(362,215),(362,380),(352,540),(338,540),(340,320)], [(497,180),(480,215),(480,380),(490,540),(504,540),(502,320)], ("ellipse",372,92,470,150)],
             [lambda: ring(385,78,25,46,17), lambda: ring(457,78,25,46,17), lambda: ring(421,64,20,46,15)]),
    "violet": ((112,80,162), [TAIL], [SWEEP, LOCKS_L, LOCKS_R, KNOT], []),
    "sakura": ((244,184,204), [TWIN, mir(TWIN)], [BANGS, LOCKS_L, LOCKS_R], []),
    "sunny": ((238,212,152), [WAVES], [PART, LOCK, mir(LOCK)], []),
    "ice": (((226,238,248), (110,176,230), 300, 1080), [LAKE], [SWEEP, LOCK, mir(LOCK)], []),
    "hime": ((40,34,44), [SHEET], [BANGS, JAW, mir(JAW)], []),
    "latte": ((186,158,142), [], [PART, WISP, mir(WISP), ("ellipse",372,26,470,122)], []),
    "wine": ((122,34,52), [GLAM], [mir(SWEEP), LOCK, mir(LOCK)], []),
    "bunbun": ((232,232,242), [[(330,150),(512,150),(538,260),(540,380),(500,420),(342,420),(302,380),(304,260)]], [BANGS, LOCKS_L, LOCKS_R, ("ellipse",316,58,402,142), ("ellipse",440,58,526,142)], []),
    "ink": ((38,32,42), [PONY], [PART, LOCKS_L, LOCKS_R, mir(KNOT)], []),
    "mint": ((160,214,188), [[(326,140),(516,140),(560,240),(570,360),(540,430),(302,430),(272,360),(282,240)]], [BANGS, LOCKS_L, LOCKS_R], [curls([(262,200,320,430,16),(522,200,580,430,16)], 3)]),
    "frost": ((214,216,230), [], [PART, LOCKS_R], [plait]),
    "lilac": ((184,158,216), [[(336,150),(421,100),(506,150),(520,236),(508,308),(334,308),(322,236)]], [BANGS, [(338,170),(366,206),(370,262),(362,306),(334,304),(326,236)], [(504,170),(476,206),(472,262),(480,306),(508,304),(516,236)]], []),
}
for k, (col, back, front, extra) in S.items():
    if sys.argv[1:] and k not in sys.argv[1:]:
        continue
    f = np.maximum.reduce([M(front, 0), scalp.astype("f4")] + [e() for e in extra])
    b = (M(back, 0) if back else np.zeros((H, W), "f4")) * (alpha < .5)
    m = cv2.GaussianBlur(np.maximum(f, b), (0, 0), 1.6)
    keep = M(make_masks.CUT["face"][0]) * 0 + 1
    c = np.array(col, "f4") / 255 if not isinstance(col[0], tuple) else (lambda t: (np.array(col[0], "f4") * (1 - t) + np.array(col[1], "f4") * t) / 255)(np.clip((np.arange(H)[:, None, None] - col[2]) / (col[3] - col[2]), 0, 1))
    shade = np.where(b > f, 0.74, 1.0) + 0.09 * streak
    # soft highlight band across the crown
    yy = np.arange(H)[:, None]; shade = shade + 0.16 * np.exp(-((yy - 158) / 11.) ** 2) * (f > 0)
    out = base * (1 - m[..., None]) + (c * shade[..., None]).clip(0, 1) * m[..., None]
    Image.fromarray((out.clip(0, 1) * 255).round().astype("uint8")).save(ROOT / f"out/hair_guide_{k}.png")
print("guides:", ", ".join(S))
