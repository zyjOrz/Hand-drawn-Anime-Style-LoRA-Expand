"""Headwear cut out along hand-traced outlines (figure units), with the inside of a hat's brim as a second piece behind the hair."""
import sys
from pathlib import Path
import cv2
import numpy as np
from PIL import Image
sys.path.insert(0, str(Path(__file__).parent))
import cut
from masks import ROOT, poly
from wear import BOX, disk

W, H, K = 1248, 1824, 1.5
MID = 421


def read(c):
    box = BOX[c["worn"]]
    a = np.asarray(Image.open(ROOT / f"out/worn/{c['src']}.png").convert("RGB")).astype("f4") / 255
    k = a.shape[1] / (box[2] - box[0])
    shape = lambda ps: (np.asarray(poly([[((x - box[0]) * k, (y - box[1]) * k) for x, y in q] for q in ps], blur=0, size=a.shape[1::-1])) > 127).astype("u1")
    return a, shape, k, box


def bleed(rgb, ok, soft):
    """Colour of the nearest good pixel."""
    _, lab = cv2.distanceTransformWithLabels(1 - ok, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    ys, xs = np.where(ok > 0)
    lut = np.zeros((lab.max() + 1, 2), int)
    lut[lab[ys, xs]] = np.stack([ys, xs], 1)
    q = lut[lab]
    return cv2.GaussianBlur(rgb[q[..., 0], q[..., 1]], (0, 0), soft)


def onto(rgb, al, box):
    x0, y0, x1, y1 = (round(v * K) for v in box)
    p = cv2.resize(np.dstack([rgb * al[..., None], al]).astype("f4"), (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA)
    out = np.zeros((H, W, 4), "f4")
    out[y0:y1, x0:x1, :3] = p[..., :3] / np.maximum(p[..., 3:], 1e-3)
    out[y0:y1, x0:x1, 3] = p[..., 3]
    return out.clip(0, 1)


def cutout(c):
    a, shape, k, box = read(c)
    m = shape(c["cutout"])
    if c.get("refine"):
        r = round(c["refine"] * k)
        ys, xs = np.where(cv2.dilate(m, disk(r * 3)))
        b = np.s_[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        g = cut.grab(np.ascontiguousarray(a[b]), cv2.erode(m, disk(r))[b] > 0, cv2.dilate(m, disk(r))[b] == 0, m[b] > 0, 3)
        m = np.zeros_like(m)
        m[b] = g > .5
    if c.get("key"):  # the outline is only rough: inside it the backdrop's own colour is what goes
        L = cut.lab(cv2.GaussianBlur(a, (0, 0), .7))
        flat = np.median(L[:30, :60].reshape(-1, 3), 0)
        g = (m & (np.linalg.norm((L - flat) * [.7, 1.5, 1.5], axis=-1) > c["key"])).astype("u1")
        n, lb, st, _ = cv2.connectedComponentsWithStats((1 - g) * m, connectivity=4)
        g[np.isin(lb, [i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] < c.get("close", 60)])] = 1
        n, lb, st, _ = cv2.connectedComponentsWithStats(g)
        m = np.isin(lb, [i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] > c.get("least", 200)]).astype("u1")
    for q, tone in c.get("under", []):  # what the painting left open is closed underneath
        w = shape([q]) & (1 - m)
        a = np.where(cv2.dilate(w, disk(1))[..., None] * (1 - cv2.erode(m, disk(2)))[..., None] > 0, np.array(tone, "f4"), a).astype("f4")
        m |= w
    if c.get("soft"):  # fine lace: a thinner rim
        al = np.clip((cv2.GaussianBlur(m.astype("f4"), (0, 0), c["soft"]) - .4) * 2.2, 0, 1)
        core = cv2.erode(m, disk(1))
    else:
        al = np.clip((cv2.GaussianBlur(m.astype("f4"), (0, 0), 1.7) - .42) * 2.4, 0, 1)
        core = cv2.erode(m, disk(3))
    rgb = np.where((core > 0)[..., None], a, bleed(a, core, 1.2))
    L = cut.lab(rgb)
    if c.get("ink"):  # rims where the backdrop shimmered through: dark horn again
        w = np.clip((14 - np.hypot(L[..., 1], L[..., 2])) / 5, 0, 1) * np.clip((L[..., 0] - 22) / 8, 0, 1) * np.clip((70 - L[..., 0]) / 6, 0, 1)
        w = cv2.GaussianBlur(w.astype("f4"), (0, 0), 1.2)[..., None]
        rgb = rgb * (1 - w) + (rgb * .42 + np.array([.05, .02, .05], "f4")) * w
    for q, tone, l0 in c.get("tint", []):  # blown-out light takes on colour
        w = cv2.GaussianBlur(shape([q]).astype("f4"), (0, 0), 3) * np.clip((L[..., 0] - l0) / 12, 0, 1)
        rgb = rgb * (1 - w[..., None] * (1 - np.array(tone, "f4")))
    if c.get("gold"):  # pale and shaded leaves both come back to warm gold
        L = cut.lab(rgb)
        w = np.clip((14 - np.abs(L[..., 1])) / 8, 0, 1) * np.clip((L[..., 2] + 6) / 8, 0, 1)
        w = np.maximum(w, shape(c["gold"]).astype("f4")) if c["gold"] is not True else w
        l = np.interp(L[..., 0], [0, 25, 45, 70, 92, 100], [0, 30, 60, 78, 90, 96])
        L = np.dstack([l, np.interp(l, [0, 40, 70, 90, 100], [8, 14, 9, 2, 0]), np.interp(l, [0, 40, 70, 90, 100], [10, 38, 48, 30, 12])]).astype("f4")
        rgb = rgb * (1 - w[..., None]) + cv2.cvtColor(L, cv2.COLOR_LAB2RGB).clip(0, 1) * w[..., None]
    if c.get("sat"):
        g = (rgb @ np.array([.3, .59, .11], "f4"))[..., None]
        rgb = (g + (rgb - g) * c["sat"]).clip(0, 1)
    top = onto(rgb, al, box)
    if c.get("mirror"):
        mid = round(MID * K)
        half = top.copy()
        top[:, mid:] = 0
        n = min(mid, W - mid)
        top[:, mid:mid + n] += half[:, mid - n:mid][:, ::-1]
    if c.get("each"):  # each horn grows out of its own foot
        s, *feet = c["each"]
        half, out = round(MID * K), np.zeros_like(top)
        for i, (x, y) in enumerate(feet):
            p = top.copy()
            p[:, half:] *= i
            p[:, :half] *= 1 - i
            p[..., :3] *= p[..., 3:]
            M = np.array([[s, 0, x * K * (1 - s)], [0, s, y * K * (1 - s)]], "f4")
            p = cv2.warpAffine(p, M, (W, H), flags=cv2.INTER_CUBIC).clip(0, 1)
            out += p
        top = np.dstack([out[..., :3] / np.maximum(out[..., 3:], 1e-3), out[..., 3]]).clip(0, 1)
    if c.get("size"):  # smaller, about the middle of the hairline
        n, x, y = c["size"]
        p = top.copy()
        p[..., :3] *= p[..., 3:]
        p = cv2.warpAffine(cv2.GaussianBlur(p, (0, 0), .4), np.array([[n, 0, x * K * (1 - n)], [0, n, y * K * (1 - n)]], "f4"), (W, H), flags=cv2.INTER_CUBIC).clip(0, 1)
        top = np.dstack([p[..., :3] / np.maximum(p[..., 3:], 1e-3), p[..., 3]]).clip(0, 1)
    if c.get("lotus"):
        top = lotus(top, *c["lotus"])
    back = None
    if c.get("behind"):
        m = shape(c["behind"])
        ok = cv2.erode(m, disk(3)) & (1 - cv2.dilate(shape(c["fill"]), disk(3))) & (1 - cv2.dilate(shape(c["cutout"]), disk(2)))
        rgb = np.where((ok > 0)[..., None], a, bleed(a, ok, 7))
        dark = cv2.GaussianBlur(shape(c["fill"]).astype("f4"), (0, 0), 16)[..., None]  # it gets darker towards her head
        back = onto(rgb * (1 - .45 * dark), np.clip((cv2.GaussianBlur(m.astype("f4"), (0, 0), 1.7) - .42) * 2.4, 0, 1), box)
    art = top if back is None else np.dstack([(top[..., :3] * top[..., 3:] + back[..., :3] * back[..., 3:] * (1 - top[..., 3:])) / np.maximum(o := top[..., 3:] + back[..., 3:] * (1 - top[..., 3:]), 1e-3), o])
    return top.astype("f4"), back, art.astype("f4")


def lotus(top, cx, cy, w):
    """A blue lotus in the middle of the band, in the finish of the clips."""
    from charms import FULL, SUN, Pic, flat, grow, hexa, rounded, shape, shine, solid
    from clips import disc
    blue = [(0, "#1f2f86"), (.3, "#3f63d2"), (.6, "#7fa8ff"), (.85, "#cfe0ff"), (1, "#ffffff")]
    p = Pic()

    def petal(turn, r, wide):
        t = np.linspace(-1, 1, 60)
        s = np.concatenate([t, t[::-1]])
        side = np.concatenate([np.ones(60), -np.ones(60)])
        y = -(s + 1) / 2 * r
        x = side * wide * np.sin(np.pi * ((s + 1) / 2) ** .72) ** .9
        a = np.deg2rad(turn)
        return np.stack([320 + x * np.cos(a) - y * np.sin(a), 470 + x * np.sin(a) + y * np.cos(a)], 1)

    for turn, r, wide in ((-82, 250, 46), (82, 250, 46), (-56, 300, 56), (56, 300, 56), (-29, 340, 62), (29, 340, 62), (0, 368, 66), (-44, 210, 46), (44, 210, 46), (-16, 236, 50), (16, 236, 50)):
        solid(p, rounded(shape(petal(turn, r, wide)), 4), blue, hexa("#1a2560"), 6, 40, .10)
    solid(p, disc(320, 468, 44)[0], SUN, hexa("#8a4a10"), 7, 30, .12)
    shine(p, 304, 452, 12, 8, -30)
    s = w * K / 560
    p = cv2.GaussianBlur(flat(p), (0, 0), .4 / s)
    M = np.array([[s, 0, cx * K - 320 * s], [0, s, cy * K - 470 * s]], "f4")
    p = cv2.warpAffine(p, M, (W, H), flags=cv2.INTER_CUBIC).clip(0, 1)
    o = p[..., 3:] + top[..., 3:] * (1 - p[..., 3:])
    return np.dstack([(p[..., :3] + top[..., :3] * top[..., 3:] * (1 - p[..., 3:])) / np.maximum(o, 1e-3), o]).clip(0, 1)
