"""Lift an accessory off the close-up it was painted on: whatever is neither hair, skin, slip nor backdrop is the jewel."""
import sys
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, str(Path(__file__).parent))
import cut
from masks import ROOT, poly
BOX = dict(top=(260, 0, 580, 290), head=(300, 60, 540, 350), neck=(300, 200, 540, 490), hand=(120, 560, 360, 850), bow=(221, 0, 621, 298.667), crown=(260, 0, 580, 288))


def disk(r):
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))


def model(L, m):
    px = L[m]
    c = np.median(px, 0)
    px = px[np.linalg.norm(px - c, axis=1) < 26]
    return px.mean(0), np.linalg.inv(np.cov(px.T) + np.eye(3) * 7)


def dist(L, mo):
    d = L - mo[0]
    return np.sqrt(np.einsum("...i,ij,...j->...", d, mo[1], d))


def lift(name, box, under=("hair", "bg", "skin"), t=3.4, sure=5.2, least=260, only=None, drop=(), hold=(), fill=900, soft=0.8,
         local=False, vivid=0, skinhue=False, light=None, glow=0, strands=None, gem=None, traced=None, red=None):
    im = Image.open(ROOT / f"out/worn/{name}.png").convert("RGB")
    x0, y0, x1, y1 = box
    k = im.width / (x1 - x0)
    ref = np.asarray(Image.open(ROOT / f"out/worn/_{x0}_{y0}.png").convert("RGB")).astype("f4") / 255
    a = np.asarray(im).astype("f4") / 255
    zone = np.asarray(Image.open(ROOT / f"masks/worn_{name.rstrip('0123456789')}.png").convert("L")) > 40
    shape = lambda ps: np.asarray(poly([[((x - x0) * k, (y - y0) * k) for x, y in p] for p in ps], blur=0, size=im.size)) > 127
    if only:
        zone &= shape(only)
    L, R = cut.lab(cv2.GaussianBlur(a, (0, 0), 0.7)), cut.lab(ref)
    back = np.median(R[:40, :40].reshape(-1, 3), 0) if box != BOX["neck"] else np.median(R[:40, :40].reshape(-1, 3), 0)
    yy, xx = np.mgrid[0:im.height, 0:im.width] / k
    yy, xx = yy + y0, xx + x0
    is_bg = np.linalg.norm((R - back) * [0.6, 1.4, 1.4], axis=-1) < 7
    seed = dict(bg=is_bg, hair=(R[..., 0] < 46) & (np.abs(R[..., 1]) < 14) & (R[..., 2] < 16) & (yy < 300) & ~is_bg,
                skin=(R[..., 0] > 60) & (R[..., 1] > 2.5) & (R[..., 2] > 2.5), slip=(R[..., 0] > 62) & (R[..., 2] < 2) & (yy > 345) & ~is_bg)
    C = np.hypot(L[..., 1], L[..., 2])
    if traced or red:  # ears: traced by hand where they grow out of the hair, keyed off the backdrop elsewhere; red wool: its own colour is the key
        if red:
            h = zone & (L[..., 1] > red[0]) & (L[..., 1] > red[1] * L[..., 0])
        else:
            h = shape(traced) & (np.linalg.norm((L - back) * [0.7, 1.5, 1.5], axis=-1) > t)
        h = cv2.morphologyEx(cv2.morphologyEx(h.astype("u1"), cv2.MORPH_OPEN, disk(1)), cv2.MORPH_CLOSE, disk(2))
        n, lb, st, _ = cv2.connectedComponentsWithStats(1 - h, connectivity=4)
        for i in range(1, n):
            if st[i, cv2.CC_STAT_AREA] < fill:
                h[lb == i] = 1
        n, lb, st, _ = cv2.connectedComponentsWithStats(h)
        h = np.isin(lb, [i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] >= least]).astype("u1")
        core = cv2.erode(h, disk(2))
        f = cv2.GaussianBlur(np.dstack([a * core[..., None], core]).astype("f4"), (0, 0), 3)  # the outermost line takes its colour from inside
        rgb = np.where((core > 0)[..., None], a, f[..., :3] / np.maximum(f[..., 3:], 1e-3))
        return np.dstack([rgb, np.clip(cv2.GaussianBlur(h.astype("f4"), (0, 0), 1.3) * 2 - 0.9, 0, 1)])
    if strands:  # a fine chain on bare skin, traced by hand: cool metal stays, warm skin between the links goes
        m = Image.new("L", im.size)
        pen = ImageDraw.Draw(m)
        for ps, hw in strands:
            q = [((x - x0) * k, (y - y0) * k) for x, y in ps]
            pen.line(q, fill=255, width=round(2 * hw * k), joint="curve")
        m = cv2.GaussianBlur(np.asarray(m).astype("f4") / 255, (0, 0), 1.6)
        b = cut.lab(cv2.GaussianBlur(a, (0, 0), 0.6))
        m *= np.clip((8.5 - b[..., 2]) / 4.5, 0, 1) * np.clip((11 - b[..., 1]) / 4, 0, 1) * np.clip((b[..., 1] + 3.6) / 2.4, 0, 1)
        m = np.maximum(m, cv2.GaussianBlur(shape([gem]).astype("f4"), (0, 0), 1.2) * np.clip((4 - b[..., 2]) / 6, 0, 1))
        rgb = np.clip(a * 1.04, 0, 1)
        dark = cv2.GaussianBlur(np.roll(m, (4, 2), (0, 1)), (0, 0), 2.6) * 0.38  # its small shadow on the skin
        out = m + dark * (1 - m)
        return np.dstack([(rgb * m[..., None] + np.array([.62, .42, .46], "f4") * (dark * (1 - m))[..., None]) / np.maximum(out, 1e-3)[..., None], out])
    if light:  # silver filigree over dark hair: brightness itself is the matte
        al = np.clip((cut.lab(a)[..., 0] - light[0]) / (light[1] - light[0]), 0, 1) * cv2.GaussianBlur(zone.astype("f4"), (0, 0), 1.0)
        dark = np.median(a[zone & (L[..., 0] < light[0])], 0)
        rgb = np.clip((a - dark * (1 - al[..., None])) / np.maximum(al[..., None], 0.35), 0, 1)
        rim = cv2.GaussianBlur(al, (0, 0), 2.2) * 0.55  # a hair-fine shadow keeps it readable on pale hair
        out = al + rim * (1 - al)
        return np.dstack([(rgb * al[..., None] + np.array([.30, .27, .40], "f4") * (rim * (1 - al))[..., None]) / np.maximum(out, 1e-3)[..., None], out])
    each = {u: dist(L, model(R, seed[u])) for u in under if seed[u].sum() > 400}
    d = np.min(list(each.values()), axis=0)
    if local:  # over open backdrop only the backdrop counts, so black tails and tips survive
        far = cv2.erode(is_bg.astype("u1"), disk(5)) > 0
        d = np.where(far, each["bg"], d)
    fg, bg = zone & (d > sure), ~zone | (d < t * 0.62)
    if vivid:  # glow on the backdrop is pale, the metal is not
        haze = (C < vivid) & (L[..., 0] > 47) & (L[..., 0] < 74)
        fg, bg, d = fg & ~haze, bg | haze, np.where(haze, 0, d)
    if skinhue:  # shadows on the skin keep the skin's own hue
        flesh = (L[..., 0] > 40) & (((L[..., 1] > 4.5) & (L[..., 2] > 3)) | ((L[..., 1] > 5) & (L[..., 2] < -4) & (C < 40)))
        if hold:
            flesh &= ~shape(hold)
        fg, bg, d = fg & ~flesh, bg | flesh, np.where(flesh, 0, d)
    if hold:
        fg |= shape(hold) & zone
        bg &= ~shape(hold)
    if drop:
        fg &= ~shape(drop)
        bg |= shape(drop)
    fg = cv2.morphologyEx(fg.astype("u1"), cv2.MORPH_OPEN, np.ones((2, 2), "u1")) > 0
    ys, xs = np.where(zone)
    b = np.s_[max(ys.min() - 8, 0):ys.max() + 8, max(xs.min() - 8, 0):xs.max() + 8]
    m = np.zeros(zone.shape, "f4")
    m[b] = cut.grab(np.ascontiguousarray(a[b]), fg[b], bg[b], (zone & (d > t))[b], 3)
    h = (m > 0.5).astype("u1")
    n, lb, st, _ = cv2.connectedComponentsWithStats(1 - h, connectivity=4)  # facets that look like skin inside the jewel
    for i in range(1, n):
        if st[i, cv2.CC_STAT_AREA] < fill:
            h[lb == i] = 1
    n, lb, st, _ = cv2.connectedComponentsWithStats(cv2.dilate(h, disk(3)))
    keep = np.isin(lb, [i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] >= least])
    m = np.maximum(m, cv2.GaussianBlur(h.astype("f4"), (0, 0), soft) * (h > 0)) * keep
    m = cv2.GaussianBlur(m, (0, 0), soft)
    m = np.clip(m, 0, 1)
    if glow:  # lamplight around the lantern
        ys, xs = np.where(m > 0.5)
        r = np.hypot(xx - xs.mean() / k - x0, yy - ys.mean() / k - y0) / 100
        halo = np.clip(1 - r, 0, 1) ** 2 * glow  # fades to nothing before the edge of the picture
        out = m + halo * (1 - m)
        return np.dstack([(a * m[..., None] + np.array([1, .80, .50], "f4") * (halo * (1 - m))[..., None]) / np.maximum(out, 1e-3)[..., None], out])
    return np.dstack([a, m])


if __name__ == "__main__":  # wear.py out.jpg head|neck|hand names...  - what the lift keeps, on three backdrops
    out, kind, *names = sys.argv[1:]
    rows = []
    for n in names:
        r = lift(n, BOX[kind])
        src = r[..., :3]
        al = r[..., 3:]
        rows.append(np.hstack([src] + [src * al + np.array(c, "f4") * (1 - al) for c in ((.93, .84, .88), (.24, .17, .32))]))
    im = Image.fromarray((np.vstack([np.hstack(rows[i:i + 2]) for i in range(0, len(rows) - len(rows) % 2, 2)] or rows) * 255).clip(0, 255).astype("u1"))
    im.thumbnail((1900, 1900))
    im.save(out, quality=90)
