"""Things she holds, painted on pale paper: the paper that touches the picture's edge (or a listed hole) goes, white wings and petals stay."""
import sys
from pathlib import Path
import cv2
import numpy as np
from PIL import Image
sys.path.insert(0, str(Path(__file__).parent))
import cut
from masks import ROOT

THINGS = dict(  # source, crop, how far from the paper colour still counts as paper, holes in the piece (crop pixels)
    sword=("sword3", (405, 0, 576, 1216), 5, []), wand=("wand1", None, 4, []), staff=("staff3", None, 5, []), bouquet=("bouquet2", None, 4, []), book=("book3", None, 5, [(123, 340)]), plush=("plush2", None, 4, []),
)
CUT_OFF = dict(plush=[  # its shadow on the paper
    [(577, 649), (589, 669), (611, 681), (647, 690), (682, 691), (713, 684), (739, 669), (758, 636), (799, 633), (799, 698), (624, 751), (551, 831), (478, 822), (420, 786), (420, 755), (434, 775), (453, 790), (474, 800), (496, 803), (520, 802), (546, 791), (568, 772), (582, 746), (589, 717), (588, 695), (577, 662)],
    [(147, 722), (171, 751), (193, 767), (223, 773), (254, 768), (290, 748), (327, 722), (351, 703), (410, 714), (414, 735), (418, 751), (362, 751), (238, 793), (147, 786)]], wand=[
    [(400, 640), (560, 600), (560, 920), (370, 920), (372, 700)],  # one ribbon stays short, so it never lies across her arm
    [(0, 100), (164, 100), (163, 253), (167, 263), (221, 312), (193, 358), (190, 425), (0, 425)], [(576, 100), (440, 100), (443, 253), (432, 265), (376, 312), (413, 358), (410, 400), (430, 425), (576, 425)],  # a plain star: no wings
    [(140, 120), (205, 130), (238, 222), (243, 238), (234, 245), (170, 253), (140, 230)], [(430, 120), (445, 120), (440, 252), (382, 246), (366, 234), (371, 222), (393, 190), (400, 140)]])
SHAFT = dict(staff=(560, 930, 3.9))  # a plain stretch of rod that is drawn out


def key(name):
    src, crop, far, holes = THINGS[name]
    im = Image.open(ROOT / f"out/acc/{src}.png").convert("RGB")
    im = im.crop(crop) if crop else im
    a = np.asarray(im).astype("f4") / 255
    h, w = a.shape[:2]
    L = cut.lab(cv2.GaussianBlur(a, (0, 0), .8))
    yy, xx = np.mgrid[0:h, 0:w]
    u, v = xx / w - .5, yy / h - .5
    G = np.stack([np.ones_like(u), u, v, u * u, v * v, u * v], -1).astype("f4")
    rim = np.minimum(np.minimum(xx, w - 1 - xx), np.minimum(yy, h - 1 - yy)) < 14
    ok = rim & (np.linalg.norm(L - np.median(L[rim], 0), axis=-1) < 8)
    for _ in range(2):  # the paper is a little darker towards the corners
        q = np.linalg.lstsq(G[ok][::7], L[ok][::7], rcond=None)[0]
        d = np.linalg.norm((L - G @ q) * [.8, 1.4, 1.4], axis=-1)
        n, lb = cv2.connectedComponents((d < far).astype("u1"), connectivity=4)
        hit = np.unique(lb[rim & (d < far)])
        ok = np.isin(lb, hit[hit > 0])
    paper = ok.copy()
    for x, y in holes:
        paper |= lb == lb[y, x] if lb[y, x] else False
    paper = cv2.morphologyEx(paper.astype("u1"), cv2.MORPH_OPEN, np.ones((3, 3), "u1"))
    solid = 1 - paper
    for q in CUT_OFF.get(name, []):
        cv2.fillPoly(solid, [np.array(q, "i4")], 0)
    n, lb, st, _ = cv2.connectedComponentsWithStats(solid)
    solid = np.isin(lb, [i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] > 500]).astype("u1")
    core = cv2.erode(solid, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
    al = np.clip((cv2.GaussianBlur(solid.astype("f4"), (0, 0), 1.1) - .5) * 2.4 + .1, 0, 1)
    _, lab = cv2.distanceTransformWithLabels(1 - core, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    ys, xs = np.where(core > 0)
    lut = np.zeros((lab.max() + 1, 2), int)
    lut[lab[ys, xs]] = np.stack([ys, xs], 1)
    near = lut[lab]
    fill = cv2.GaussianBlur(a[near[..., 0], near[..., 1]], (0, 0), .8)
    rgb = np.where((core > 0)[..., None], a, np.minimum(a, fill) * .6 + fill * .4)
    if name in SHAFT:
        y0, y1, more = SHAFT[name]
        p = np.dstack([rgb * al[..., None], al]).astype("f4")
        p = np.vstack([p[:y0], cv2.resize(p[y0:y1], (w, round((y1 - y0) * more)), interpolation=cv2.INTER_CUBIC), p[y1:]]).clip(0, 1)
        al = p[..., 3]
        rgb = p[..., :3] / np.maximum(p[..., 3:], 1e-3)
    out = Image.fromarray((np.dstack([rgb, al]).clip(0, 1) * 255).round().astype("u1"), "RGBA")
    out.save(ROOT / f"out/acc/{name}_cut.png")
    return out


if __name__ == "__main__":
    for n in sys.argv[1:] or THINGS:
        im = key(n)
        print(n, im.size, im.getchannel("A").point(lambda v: 255 if v > 12 else 0).getbbox())
