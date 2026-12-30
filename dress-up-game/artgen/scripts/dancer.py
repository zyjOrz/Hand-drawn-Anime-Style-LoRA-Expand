"""A covered desert-dance costume: a flat colour guide on the figure, the painter does the rest."""
import json
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageFilter

sys.path.insert(0, str(Path(__file__).parent))
import designs as D
import make_masks as M
from masks import ROOT, poly

S = 4
a = cv2.resize(np.asarray(Image.open(ROOT / "out/base/c.png").convert("RGB")).copy(), None, fx=S, fy=S, interpolation=cv2.INTER_CUBIC).astype("f4") / 255
rng = np.random.default_rng(3)


def lay(pts, top, low=None, al=1.0, folds=0):
    low = low or top
    m = cv2.fillPoly(np.zeros(a.shape[:2], "u1"), [np.round(np.array(pts) * S).astype("i4")], 1) > 0
    ys, xs = np.where(m)
    q = ((ys - ys.min()) / max(np.ptp(ys), 1))[:, None]
    c = np.array(top) * (1 - q) + np.array(low) * q
    if folds:  # pleats run from the waist outwards
        u = (xs / S - 421) / (90 + (ys / S - 540) * .36)
        c = c * (1 + .16 * np.sin(u * folds) + .08 * np.sin(u * folds * 2.3 + 1))[:, None]
    a[ys, xs] = a[ys, xs] * (1 - al) + c * al


mir = lambda p: [(842 - x, y) for x, y in p]
RED, DEEP, GOLD, LIGHT = (.80, .10, .13), (.52, .05, .10), (.90, .66, .26), (.98, .86, .54)
for f in (lambda p: p, mir):  # sheer veils that fall from the arms
    lay(f([(330, 356), (318, 420), (300, 500), (262, 590), (250, 700), (196, 860), (150, 960), (236, 930), (292, 780), (318, 640), (336, 520), (345, 420)]), (.90, .22, .24), (.96, .50, .42), .62)
lay([(332, 556), (510, 556), (560, 700), (636, 920), (704, 1100), (724, 1184), (600, 1204), (421, 1210), (242, 1204), (118, 1184), (138, 1100), (206, 920), (282, 700)], RED, DEEP, 1, 24)
lay([(392, 566), (450, 566), (470, 760), (492, 1000), (504, 1206), (338, 1206), (350, 1000), (372, 760)], (.93, .26, .20), (.74, .10, .12), 1, 30)
for k in (0, 1):  # gold hem
    lay([(118 + 6 * k, 1166 + 14 * k), (242, 1186 + 14 * k), (421, 1192 + 14 * k), (600, 1186 + 14 * k), (724 - 6 * k, 1166 + 14 * k), (722, 1174 + 14 * k), (600, 1195 + 14 * k), (421, 1200 + 14 * k), (242, 1195 + 14 * k), (120, 1174 + 14 * k)], GOLD)
lay([(388, 566), (396, 566), (376, 760), (356, 1000), (346, 1200), (336, 1200), (346, 1000), (368, 760)], GOLD)
lay(mir([(388, 566), (396, 566), (376, 760), (356, 1000), (346, 1200), (336, 1200), (346, 1000), (368, 760)]), GOLD)
lay([(346, 352), (384, 340), (421, 350), (458, 340), (496, 352), (504, 410), (490, 450), (484, 500), (512, 566), (421, 590), (330, 566), (358, 500), (352, 450), (338, 410)], RED, (.62, .06, .10))
for f in (lambda p: p, mir):
    lay(f([(330, 352), (352, 340), (366, 356), (350, 392), (318, 400), (312, 372)]), RED, DEEP)
    lay(f([(312, 396), (350, 392), (349, 404), (311, 408)]), GOLD, LIGHT)
    lay(f([(250, 596), (272, 604), (266, 620), (243, 611)]), GOLD, LIGHT)
lay([(346, 352), (384, 340), (421, 350), (458, 340), (496, 352), (497, 362), (458, 351), (421, 361), (384, 351), (345, 362)], GOLD, LIGHT)
lay([(372, 312), (421, 326), (470, 312), (482, 326), (456, 344), (421, 352), (386, 344), (360, 326)], GOLD, LIGHT)
lay([(328, 540), (421, 560), (514, 540), (520, 574), (421, 602), (322, 574)], GOLD, LIGHT)
for x in np.linspace(334, 508, 16):  # coins and red stones on the belt
    y = 588 - abs(x - 421) * .16 + 10
    lay([(x + 5 * np.cos(t), y + 6 * np.sin(t)) for t in np.linspace(0, 6.28, 14)], LIGHT, GOLD)
for x in np.linspace(352, 490, 7):
    y = 578 - abs(x - 421) * .16
    lay([(x + 5 * np.cos(t), y + 6 * np.sin(t)) for t in np.linspace(0, 6.28, 14)], (.75, .05, .12), (.45, .02, .08))
lay([(421 + 12 * np.cos(t), 470 + 60 * np.sin(t)) for t in np.linspace(0, 6.28, 24)], GOLD, LIGHT, .8)
im = Image.fromarray((cv2.resize(a, None, fx=1 / S, fy=1 / S, interpolation=cv2.INTER_AREA).clip(0, 1) * 255).astype("u1"))
im.save(ROOT / "out/dress/_dancer.png")
m = poly([M.FULL, [(372, 306), (470, 306), (486, 330), (356, 330)]], M.HANDS + [M.THROAT], blur=5)
m.save(ROOT / "masks/dress_dancer.png")
look = ("arabian nights royal dance costume, crimson red and gold, fitted red satin bodice covering chest and stomach, dense gold embroidery, wide ornate gold collar necklace, broad gold filigree waist belt with rows of hanging gold coins, "
        "fine gold chains and dark red gems, long layered red silk skirt covering legs, floor-length skirt with gold brocade hem, gold armlets, translucent red veils hanging from arms, sparkling metalwork, elegant")
jobs = [dict(id=f"dress/dancer{10 + i}", prompt=D.WHO + D.UPDO + look + ", grey background" + D.END, neg="bikini, midriff, navel, bare legs, thighs, slit, shoes, " + D.NEG, w=832, h=1216, seed=s, steps=26, cfg=5.0,
             init="out/dress/_dancer.png", mask="masks/dress_dancer.png", strength=st) for i, (s, st) in enumerate(((2, .74), (5, .82), (8, .88)))]
(ROOT / "jobs/queue/13_gown__s07.json").write_text(json.dumps(jobs, indent=1), encoding="utf-8")
