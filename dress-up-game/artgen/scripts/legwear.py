"""Lace stockings and ballet ribbons, laid over the very legs they are worn on, once for every pair of shoes.
usage: legwear.py [stockings|ballet]  -> out/acc/<name>_<shoes|bare>.png"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))
import cut
import pieces

ROOT = pieces.ROOT
MAN = json.loads((ROOT.parent / "src/data/manifest.json").read_text(encoding="utf-8"))
CFG = json.loads((ROOT / "jobs/pieces.json").read_text(encoding="utf-8"))
K, SIZE = 1.5, (1248, 1824)
X0, Y0, X1, Y1 = 284, 680, 560, 1200  # everything happens in this part of the figure (figure units)
SHOES = [k for k in MAN["items"] if k.startswith("shoes_")]


def legs(shoes):
    """Her legs exactly as the game shows them in these shoes."""
    worn = MAN["items"][shoes]["layers"] if shoes else []
    hid = {h for l in worn for h in l.get("hides", [])}
    im = Image.new("RGBA", SIZE)
    for l in sorted([b for b in MAN["body"] if not set(b.get("tag", "").split()) & hid and b.get("tag") != "slip"] + worn, key=lambda l: l["z"]):
        im.alpha_composite(Image.open(ROOT.parent / "public" / l["src"].lstrip("/")).convert("RGBA"), (l["x"], l["y"]))
    return np.asarray(im.crop([round(v * K) for v in (X0, Y0, X1, Y1)])).astype("f4") / 255


def sides(a):
    """For both legs: middle and half width in every row (figure units), smooth even where shoes interrupt the outline."""
    on = a[..., 3] > .5
    out = []
    for s in (0, 1):
        ys = np.arange(690, 1178, 2)
        mid = np.interp(ys, [690, 760, 830, 880, 930, 1000, 1050, 1090, 1130, 1175], ([364, 373, 384, 380, 378, 387, 396, 405, 409, 405] if not s else [463, 455, 439, 450, 456, 458, 456, 454, 450, 444]))
        c, w = [], []
        for y, m in zip(ys, mid):
            row = on[int((y - Y0) * K)]
            x = int((m - X0) * K)
            near = np.where(row[max(x - 60, 0):x + 60])[0]
            if len(near) and not row[x]:
                x = max(x - 60, 0) + int(near[np.argmin(np.abs(near - min(x, 60)))])
            l = r = x
            stop = int((417 - X0) * K) if y < 1090 else int(((421 if s else 429) - X0) * K)
            while l > 0 and row[l] and (not s or l > stop - 14):
                l -= 1
            while r < len(row) - 1 and row[r] and (s or r < stop + 14):
                r += 1
            c.append((l + r) / 2 / K + X0), w.append(max((r - l) / 2 / K, 4))
        sm = lambda v: cv2.GaussianBlur(np.array(v, "f4")[:, None], (1, 9), 0, sigmaY=2.2)[:, 0]
        out.append((ys, sm(c), sm(w)))
    return out


def fields():
    yy, xx = np.mgrid[0:round((Y1 - Y0) * K), 0:round((X1 - X0) * K)].astype("f4") / K
    return xx + X0, yy + Y0


def skin_of(a, shoes, model):
    yy = np.mgrid[0:a.shape[0], 0:1][0] / K + Y0
    d = cut.skin_dist(cv2.GaussianBlur(a[..., :3], (0, 0), .8), model)
    L = cut.lab(a[..., :3])
    m = (a[..., 3] > .4) & (yy > 688)
    if shoes:  # skin and its painted shadow: warm, neither blue nor strongly coloured
        warm = (L[..., 1] > 1.5) & (L[..., 1] < 17) & (L[..., 2] > -4) & (L[..., 2] < 17) & (L[..., 0] > 48) & ((L[..., 1] > 3.4) | (d < 5))
        if shoes in ("shoes_gold", "shoes_sandal"):
            warm &= L[..., 2] - L[..., 1] < 6.5
        warm = cv2.morphologyEx(cv2.morphologyEx(warm.astype("u1"), cv2.MORPH_OPEN, pieces.disk(1)), cv2.MORPH_CLOSE, pieces.disk(3)) > 0
        n, lb, st, _ = cv2.connectedComponentsWithStats((warm & m).astype("u1"))
        big = np.isin(lb, [i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] > 260])
        edge = cv2.dilate(big.astype("u1"), pieces.disk(3)) > 0  # and the ink line round it
        m &= big | (edge & (L[..., 0] < 55) & (yy < 1040))
        m |= (yy < 852) & (a[..., 3] > .4) & (yy > 688)
    return cv2.GaussianBlur(m.astype("f4"), (0, 0), .7) * a[..., 3]


def own(shoes):
    """Shoes that bring their own calves set the legs a little differently."""
    return sides(legs(shoes if shoes in ("shoes_loafer", "shoes_sandal", "shoes_boots") else None))


def split(two, yy):
    (ys, c0, w0), (_, c1, w1) = two
    return np.interp(yy[:, 0], ys, ((c0 + w0) + (c1 - w1)) / 2)[:, None]


def frame(leg, xx, yy):
    ys, c, w = leg
    cx, hw = np.interp(yy[:, 0], ys, c)[:, None], np.interp(yy[:, 0], ys, w)[:, None]
    s = np.clip((xx - cx) / hw, -1, 1)
    return np.arcsin(s), hw, np.abs((xx - cx) / hw)


def bloom(X, Y, r, petals=5):
    t, rr = np.arctan2(Y, X), np.hypot(X, Y)
    return np.clip((r * (.52 + .48 * np.abs(np.cos(t * petals / 2)) ** .7) - rr) * K + .5, 0, 1) - .6 * np.clip((r * .2 - np.abs(rr - r * .32)) * K + .3, 0, 1)


def stockings(shoes, model):
    a = legs(shoes)
    xx, yy = fields()
    skin = skin_of(a, shoes, model)
    out = np.zeros((*a.shape[:2], 4), "f4")
    lum = cv2.GaussianBlur(a[..., :3] @ np.array([.3, .59, .11], "f4"), (0, 0), .7)
    two = own(shoes)
    for i, leg in enumerate(two):
        th, hw, r = frame(leg, xx, yy)
        mine = (xx < split(two, yy)) == (i == 0)
        top = 737 + 3.5 * np.sin(th * 1.0) + (2 if i else 0)
        v, u = yy - top, th * hw * .98  # down the leg and round it
        step = 15.5
        q = (u / step) % 1 - .5
        scal = 3.6 * (1 - np.sqrt(np.clip(1 - (2 * q) ** 2, 0, 1)))
        e = v - scal
        inside = np.clip(e * K + .5, 0, 1)
        shade = np.clip((lum - .30) / .60, 0, 1) ** .8
        col = np.array([.70, .66, .78], "f4") * (1 - shade[..., None]) + np.array([.995, .985, .99], "f4") * shade[..., None]
        sheer = .66 + .26 * np.clip((r - .55) / .4, 0, 1) ** 1.5 + .08 * np.clip((yy - 1100) / 40, 0, 1)
        # rows of small blossoms woven into the leg
        row = np.floor(v / 21)
        X, Y = ((u / 19 + .5 * (row % 2)) % 1 - .5) * 19, (v / 21 - row - .5) * 21
        weave = np.maximum(bloom(X, Y, 4.6), 0) * np.clip((v - 34) / 6, 0, 1) * np.clip((1085 - yy) / 40, 0, 1)
        dots = np.clip((.95 - np.hypot(np.abs(X) - 9.5, Y)) * K + .5, 0, 1) * np.clip((v - 34) / 6, 0, 1) * np.clip((1085 - yy) / 40, 0, 1)
        al = np.maximum(sheer, .96 * np.maximum(weave, dots * .8))
        col = col + (1 - col) * (.55 * np.maximum(weave, dots))[..., None]
        # the lace band
        band = np.clip((33 - v) / 1.2, 0, 1)
        X = q * step
        X2 = X - np.sign(X) * step / 2
        pat = np.maximum(bloom(X, e - 10.6, 5.6), 0)
        for s in (-1, 1):
            lx, ly = X - s * 6.6, e - 18.2
            p, w = lx * .7 + ly * s * .71, -lx * s * .71 + ly * .7
            pat = np.maximum(pat, np.clip((1 - (p / 3.7) ** 2 - (w / 1.5) ** 2) * 2 + .4, 0, 1))
        pat = np.maximum(pat, bloom(X2, e - 22.4, 3.9))
        pat = np.maximum(pat, np.clip((1.1 - np.abs(e - .9)) * K + .5, 0, 1))
        pat = np.maximum(pat, np.clip((.9 - np.abs(v - 31.6)) * K + .5, 0, 1))
        net = (np.abs(np.sin((X + e) * 1.55)) < .24) | (np.abs(np.sin((X - e) * 1.55)) < .24)
        pat = cv2.GaussianBlur(np.maximum(pat, .55 * net).astype("f4"), (0, 0), .55)
        al = al * (1 - band) + band * np.clip(.20 + pat * .95 + .25 * np.clip((r - .6) / .4, 0, 1), 0, .98)
        relief = np.clip(.95 + .6 * (pat - cv2.GaussianBlur(pat, (0, 0), 1.4)), .84, 1.02)[..., None]
        col = np.where(band[..., None] > .5, col * relief + (1 - col) * .35 * pat[..., None], col)
        # a narrow satin ribbon threaded under the band
        rb = np.clip((2.3 - np.abs(v - 35.6)) * K + .5, 0, 1)
        sat = np.array([.84, .86, .98], "f4") * (.90 + .16 * np.cos(th * 1.4))[..., None]
        col, al = np.where(rb[..., None] > .5, sat.clip(0, 1), col), np.maximum(al, rb)
        m = inside * skin * mine
        out[..., :3] = np.where(mine[..., None], col.clip(0, 1), out[..., :3])
        out[..., 3] = np.where(mine, al * m, out[..., 3])
    return out


SATIN = np.array([[.66, .34, .46], [.90, .58, .68], [.99, .78, .83], [1, .92, .94]], "f4")


def satin(t):
    t = np.clip(t, 0, 1) * 3
    i = np.minimum(t.astype(int), 2)
    f = (t - i)[..., None]
    return SATIN[i] * (1 - f) + SATIN[i + 1] * f


def ballet(shoes, model):
    a = legs(shoes)
    xx, yy = fields()
    skin = skin_of(a, shoes, model)
    out = np.zeros((*a.shape[:2], 4), "f4")

    def lay(col, al, m):
        al = (al * m)[..., None]
        o = al + out[..., 3:] * (1 - al)
        out[..., :3] = np.where(o > 1e-4, (col * al + out[..., :3] * out[..., 3:] * (1 - al)) / np.maximum(o, 1e-4), 0)
        out[..., 3:] = o
    two = own(shoes)
    for i, leg in enumerate(two):
        th, hw, r = frame(leg, xx, yy)
        mine = (xx < split(two, yy)) == (i == 0)
        m = skin * mine
        f = th / np.pi + .5  # 0 at her outer edge .. 1
        if i:
            f = 1 - f
        dim = .80 if i else 1.0  # the far leg stands in shade
        rows = [(912, 44), (956, 44), (1000, 43), (1043, 38), (1081, 34)] + ([(1115, 28)] if not shoes else [])
        def strand(y0, h, way, half):
            c = y0 + h * (f if way > 0 else 1 - f)
            slope = h / (np.pi * hw) * np.maximum(1 / np.sqrt(np.maximum(1 - np.minimum(r, .97) ** 2, .05)), 1)
            d = (yy - c) / np.sqrt(1 + slope ** 2)
            al = np.clip((half - np.abs(d)) * K + .5, 0, 1)
            sh = np.clip(1 - np.maximum(np.abs(d - 1.4) - half, 0) / 2.4, 0, 1) * (1 - al)
            lay(np.array([.45, .20, .28], "f4") * np.ones((*al.shape, 1), "f4"), sh * .30, m)
            t = (.72 + .22 * np.cos(th * 1.15 - .5) - .16 * (d / half) ** 2 + .10 * np.sin(d / half * 2.2) - .30 * np.clip(r - .8, 0, 1) * 5 * .4)
            col = satin(t) * dim
            rim = np.clip(1 - np.abs(np.abs(d) - half + .7) / .5, 0, 1)
            lay((col + (1 - col) * (.45 * rim)[..., None]).clip(0, 1), al, m)
        for n, (y0, h) in enumerate(rows):
            strand(y0, h, 1 if n % 2 else -1, 3.7)
            strand(y0, h, -1 if n % 2 else 1, 3.7)
        for y0 in (903, 911):
            strand(y0, 3.0, 1, 4.0)
    # the bows below her knees
    from drawn import Sheet
    s = Sheet(300, 860, 540, 1010)
    ramp = np.vstack([SATIN[:1] * .9, SATIN]).astype("f4")
    for bx, by, d in ((352.5, 909, -1), (483.5, 909, 1)):
        for k, pts in enumerate(([(0, 0), (5, 14), (3, 30), (8, 46), (13, 44), (10, 28), (11, 13), (3, -1)], [(0, 0), (-3, 13), (-7, 26), (-5, 39), (0, 38), (-1, 25), (3, 12), (3, 0)])):
            s.cast([(bx + d * x, by + y) for x, y in pts], 1.6, ramp)
        for sx, sy in ((1, 1), (-1, 1)):
            loop = [(0, -1), (6, -9), (14, -12), (20, -8), (21, 0), (17, 6), (9, 6), (0, 2)]
            s.cast([(bx + sx * x * .86, by + y * .95 + (1.5 if sx * d < 0 else 0)) for x, y in loop], 2.6, ramp)
            s.cast([(bx + sx * x * .86, by + y * .95) for x, y in [(4, -2), (11, -7), (16, -5), (15, 0), (9, 2)]], 1.6, ramp * .82)
        s.cast([(bx + 3.6 * np.cos(t), by - .5 + 4.4 * np.sin(t)) for t in np.linspace(0, 2 * np.pi, 20, endpoint=False)], 1.8, ramp)
    import os
    s.save(f"_bows{os.getpid()}")
    b = np.asarray(Image.open(ROOT / "out/acc" / f"_bows{os.getpid()}.png").crop([round(v * K) for v in (X0, Y0, X1, Y1)])).astype("f4") / 255
    if shoes not in ("shoes_boots", "shoes_sandal"):
        lay(b[..., :3], b[..., 3], 1)
    return out


def one(job):
    name, sh = job
    cv2.setNumThreads(2)
    a = globals()[name](sh, pieces.base(CFG)["model"])
    im = Image.new("RGBA", SIZE)
    im.paste(Image.fromarray((a.clip(0, 1) * 255).round().astype("u1"), "RGBA"), (round(X0 * K), round(Y0 * K)))
    im.save(ROOT / f"out/acc/{name}_{sh[6:] if sh else 'bare'}.png")


if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor
    names = [n for n in sys.argv[1:] if n in ("stockings", "ballet")] or ["stockings", "ballet"]
    only = [n for n in sys.argv[1:] if n not in names]
    with ProcessPoolExecutor(4) as ex:
        list(ex.map(one, [(n, s) for n in names for s in [None] + SHOES if not only or (s[6:] if s else "bare") in only]))
