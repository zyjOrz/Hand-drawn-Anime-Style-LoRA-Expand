"""Repairs on the picked dress paintings: stray fingers painted over, a shell bodice, the bow behind the kimono.  Writes one queue file."""
import json
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageFilter

sys.path.insert(0, str(Path(__file__).parent))
import cut
import designs as D
from masks import ROOT, poly

END = ", grey background, simple background" + D.END.split("simple background")[-1]
jobs = []


def job(key, seeds, polys, look, strength, neg="", minus=(), guide=None, wipe=None, blur=5, start=None, tag=20):
    src = Image.open(ROOT / f"out/dress/{start or key}.png").convert("RGB")
    name = key.rstrip("0123456789")
    a = np.asarray(src).copy()
    m = poly(polys, minus, blur=0)
    if wipe:
        hole = np.asarray(poly(wipe, blur=0)) > 127
        a = cv2.inpaint(a, cv2.dilate(hole.astype("u1"), np.ones((5, 5), "u1")), 7, cv2.INPAINT_TELEA)
    if guide:
        a, m = guide(a, m)
    m = m.filter(ImageFilter.GaussianBlur(blur))
    m.save(ROOT / f"masks/fix_{name}.png")
    Image.fromarray(a).save(ROOT / f"out/dress/_{name}.png")
    for i, s in enumerate(seeds):
        jobs.append(dict(id=f"dress/{name}{tag + i + 1}", prompt=D.WHO + D.UPDO + look + ", grey background" + D.END, neg=neg + D.NEG, w=832, h=1216, seed=s, steps=26, cfg=5.0,
                         init=f"out/dress/_{name}.png", mask=f"masks/fix_{name}.png", strength=strength[i] if isinstance(strength, tuple) else strength))


job("moonfairy1", (3, 5), [[(216, 604), (270, 604), (280, 696), (222, 700)], [(560, 604), (622, 604), (622, 700), (566, 698)]],
    "celestial goddess dress, long wide sheer white and pale blue chiffon sleeves, smooth translucent fabric folds, soft gradient, sparkling stardust", .82, "hands, fingers, gold, holes, ",
    wipe=[[(222, 612), (264, 612), (270, 688), (228, 692)], [(566, 612), (616, 612), (616, 690), (574, 690)]])
job("mermaid3", (4, 6), [[(340, 372), (352, 352), (384, 344), (421, 356), (458, 344), (490, 352), (502, 372), (504, 440), (478, 458), (421, 466), (364, 458), (338, 440)]],
    "mermaid princess gown, strapless bodice made of two large iridescent scallop seashells, pearl trim, sea foam lace, teal and lilac shimmer, modest neckline", (1.0, .9), "cleavage, bare chest, straps, ")


def bow(a, m):
    lab = cut.lab(a.astype("f4") / 255)
    flat = np.median(lab[:14].reshape(-1, 3), 0)
    her = (np.linalg.norm((lab - flat) * [.6, 1.5, 1.5], axis=-1) > 5).astype("u1")
    her = cv2.morphologyEx(cv2.morphologyEx(her, cv2.MORPH_CLOSE, np.ones((9, 9), "u1")), cv2.MORPH_OPEN, np.ones((3, 3), "u1"))
    g = a.astype("f4") / 255
    S = 4
    big = np.zeros((a.shape[0] * S, a.shape[1] * S, 4), "f4")
    def patch(pts, c0, c1, ax):
        t = cv2.fillPoly(np.zeros(big.shape[:2], "u1"), [np.round(np.array(pts) * S).astype("i4")], 1) > 0
        ys, xs = np.where(t)
        q = np.clip(((xs / S - ax[0]) * (ax[2] - ax[0]) + (ys / S - ax[1]) * (ax[3] - ax[1])) / ((ax[2] - ax[0]) ** 2 + (ax[3] - ax[1]) ** 2), 0, 1)[:, None]
        big[ys, xs, :3] = np.array(c0) * (1 - q) + np.array(c1) * q
        big[ys, xs, 3] = 1
    for s in (1, -1):
        X = lambda p: [(421 + s * (x - 421), y) for x, y in p]
        A = lambda x0, y0, x1, y1: (421 + s * (x0 - 421), y0, 421 + s * (x1 - 421), y1)
        patch(X([(330, 520), (270, 560), (196, 690), (140, 850), (118, 940), (206, 966), (238, 850), (290, 700), (350, 580)]), (.84, .42, .54), (.97, .74, .80), A(330, 520, 150, 960))
        patch(X([(330, 540), (300, 640), (286, 780), (270, 900), (330, 910), (350, 700)]), (.72, .32, .44), (.90, .58, .68), A(330, 540, 290, 910))
        patch(X([(340, 470), (292, 392), (214, 330), (130, 316), (84, 350), (74, 420), (92, 500), (146, 556), (226, 558), (300, 520)]), (.88, .50, .60), (1.0, .82, .86), A(340, 470, 90, 380))
        patch(X([(330, 474), (260, 440), (176, 410), (112, 400), (96, 430), (120, 476), (190, 498), (270, 500)]), (.62, .24, .36), (.80, .44, .56), A(330, 474, 100, 430))
        patch(X([(340, 440), (300, 380), (240, 344), (200, 336), (250, 380), (300, 430)]), (.98, .84, .88), (1, .92, .94), A(340, 440, 200, 336))
    big = cv2.resize(big, a.shape[1::-1], interpolation=cv2.INTER_AREA)
    k = cv2.GaussianBlur(big[..., 3:], (0, 0), .8)[..., None] if big.shape[2] == 3 else big[..., 3:]
    out = np.where(her[..., None] > 0, g, g * (1 - k) + big[..., :3])
    grow = cv2.dilate((big[..., 3] > .2).astype("u1"), np.ones((25, 25), "u1"))
    mask = grow * (1 - cv2.erode(her, np.ones((3, 3), "u1")))
    return (out.clip(0, 1) * 255).round().astype("u1"), Image.fromarray(mask * 255)


job("sakura4", (4, 9), [[(0, 0), (1, 0), (1, 1)]],
    "japanese kimono, furisode, cherry blossom pattern, enormous rose pink satin obi bow tied behind her back, giant butterfly bow, huge ribbon loops sticking out behind the waist on both sides, long sash tails hanging down, glossy silk folds, cherry blossom embroidery", (.78, .68), "wings, extra sleeves, ",
    guide=bow, blur=3)
if __name__ == "__main__":
    (ROOT / "jobs/queue/13_fix__s07.json").write_text(json.dumps(jobs, indent=1), encoding="utf-8")
    print(len(jobs))
