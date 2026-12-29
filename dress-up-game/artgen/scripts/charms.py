"""Small pieces drawn by hand in code, in the finish of the letter clips: halo, springy hair clips, four-leaf clover, cross earrings.

Writes public/assets/acc_*.png, the thumbnails and the manifest entries.
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))
from clips import GOLD, LINE, MAN, PEARL, Q, WEB, Pic, bevel, disc, grow, hexa, lit, ramp, soft, star  # noqa: E402

FULL = (Q, Q, 3)
SILVER = [(0, "#3a3f55"), (.25, "#767d99"), (.5, "#b9c0d6"), (.74, "#eef2fb"), (1, "#ffffff")]
PINK = [(0, "#a8325f"), (.3, "#e8638f"), (.6, "#ff9dbb"), (.85, "#ffd9e4"), (1, "#ffffff")]
SUN = [(0, "#b56a12"), (.3, "#f0a92e"), (.6, "#ffd35c"), (.85, "#fff0b0"), (1, "#ffffff")]
LEAF = [(0, "#1c5a2c"), (.3, "#3c9441"), (.58, "#74c55c"), (.82, "#bdea8e"), (1, "#f4ffd8")]
RUBY = [(0, "#5f0a1c"), (.4, "#c81f3b"), (.75, "#ff8d92"), (1, "#fff0ee")]
S4 = 4


def shape(pts):
    m = np.zeros((Q * 2, Q * 2), "f4")
    cv2.fillPoly(m, [np.round(np.array(pts) * 2).astype("i4")], 1.0, cv2.LINE_AA)
    return cv2.resize(m, (Q, Q), interpolation=cv2.INTER_AREA)


def rounded(m, r):
    return np.clip((cv2.GaussianBlur(m, (0, 0), r) - .5) * r * 1.3 + .5, 0, 1)


def solid(p, m, stops, line=LINE, edge=9, width=26, lift=.08, gain=.95):
    p.put(np.broadcast_to(line, FULL), grow(m, edge))
    p.put(ramp(np.clip(lit(bevel(m, width)) * gain + lift, 0, 1), stops), m)


def spring(p, x0, y0, x1, y1, amp, turns, w=11, stops=GOLD):
    """A coil seen from the side: the far half of every turn is drawn first and darker."""
    n = 1400
    t = np.linspace(0, 1, n)
    d = np.array([x1 - x0, y1 - y0], "f4")
    L = np.hypot(*d)
    u, v = d / L, np.array([-d[1], d[0]]) / L
    a = 2 * np.pi * turns * t
    r = amp * (1 - .22 * t)
    pts = np.array([x0, y0]) + np.outer(t * L + 9 * np.cos(a), u) + np.outer(r * np.sin(a), v)
    near = np.cos(a) > -.05
    for side in (False, True):
        m = np.zeros((Q * 2, Q * 2), "f4")
        for i in range(n - 1):
            if near[i] == side:
                cv2.line(m, tuple(np.round(pts[i] * 2).astype(int).tolist()), tuple(np.round(pts[i + 1] * 2).astype(int).tolist()), 1.0, w * 2, cv2.LINE_AA)
        m = cv2.resize(m, (Q, Q), interpolation=cv2.INTER_AREA)
        p.put(np.broadcast_to(LINE, FULL), grow(m, 5))
        p.put(ramp(np.clip(lit(bevel(m, w * .5)) * (.95 if side else .55) + .06, 0, 1), stops), m)


def pin(p, x, y, w, stops):
    m = np.zeros((Q, Q), "f4")
    cv2.line(m, (int(x - w), int(y + 5)), (int(x + w), int(y - 5)), 1.0, 30, cv2.LINE_AA)
    solid(p, m, stops, edge=8, width=15)
    for q in (-.62, .62):
        c, u, v = disc(x + w * q, y + 5 - 5 * (q + 1), 11)
        p.put(np.broadcast_to(LINE, FULL), disc(x + w * q, y + 5 - 5 * (q + 1), 15)[0])
        p.put(ramp(.75 - .3 * u - .4 * v, PEARL), c)


def shine(p, x, y, rx, ry, turn, a=.85):
    m = np.zeros((Q, Q), "f4")
    cv2.ellipse(m, (int(x), int(y)), (int(rx), int(ry)), turn, 0, 360, 1.0, -1, cv2.LINE_AA)
    p.put(np.ones(FULL, "f4"), soft(m, 2.2) * a)


def heart(cx, cy, r):
    t = np.linspace(0, 2 * np.pi, 240)
    return np.stack([cx + r * np.sin(t) ** 3, cy - r * (13 * np.cos(t) - 5 * np.cos(2 * t) - 2 * np.cos(3 * t) - np.cos(4 * t)) / 16], 1)


def starry(cx, cy, r, turn=0.0):
    a = np.pi * np.arange(10) / 5 - np.pi / 2 + turn
    q = np.where(np.arange(10) % 2, r * .54, r)
    return np.stack([cx + q * np.cos(a), cy + q * np.sin(a)], 1)


def spring_heart():
    p = Pic()
    spring(p, 330, 560, 270, 300, 46, 5.2)
    pin(p, 334, 584, 92, PINK)
    m = rounded(shape(heart(258, 186, 128)), 7)
    solid(p, m, PINK, hexa("#7a2145"), 9, 52, .12)
    shine(p, 196, 136, 30, 17, -38)
    shine(p, 236, 112, 9, 7, 0, .7)
    return p


def spring_star():
    p = Pic()
    spring(p, 310, 560, 372, 300, 46, 5.2)
    pin(p, 306, 584, 92, SUN)
    m = rounded(shape(starry(384, 184, 158, .16)), 12)
    solid(p, m, SUN, hexa("#8a4a10"), 9, 48, .12)
    shine(p, 340, 158, 26, 13, -32)
    for x in (356, 418):  # two sleepy eyes and a smile
        e = np.zeros((Q, Q), "f4")
        cv2.ellipse(e, (x, 196), (13, 11), 0, 20, 160, 1.0, 7, cv2.LINE_AA)
        p.put(np.broadcast_to(hexa("#8a4a10"), FULL), e)
    e = np.zeros((Q, Q), "f4")
    cv2.ellipse(e, (387, 212), (10, 9), 0, 20, 160, 1.0, 6, cv2.LINE_AA)
    p.put(np.broadcast_to(hexa("#8a4a10"), FULL), e)
    for x in (334, 440):
        p.put(np.broadcast_to(hexa("#ff9b7a"), FULL), soft(disc(x, 214, 15)[0], 5) * .6)
    return p


def clover():
    p = Pic()
    spring(p, 320, 566, 320, 330, 40, 4.6, 11, LEAF)
    pin(p, 320, 588, 84, GOLD)
    line = hexa("#174a24")
    c = np.array([320., 196.])
    leaves = []
    for q in range(4):
        a = np.pi / 4 + q * np.pi / 2 + .10
        R = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
        h = heart(0, 0, 88) * [1, 1] + [0, -98]
        leaves.append(rounded(shape(h @ R.T + c), 6))
    for m in leaves:
        p.put(np.broadcast_to(line, FULL), grow(m, 9))
    yy, xx = np.mgrid[0:Q, 0:Q].astype("f4")
    for q, m in enumerate(leaves):
        a = np.pi / 4 + q * np.pi / 2 + .10
        d = np.array([np.sin(a), -np.cos(a)])
        along = ((xx - c[0]) * d[0] + (yy - c[1]) * d[1]) / 190
        side = np.abs((xx - c[0]) * d[1] - (yy - c[1]) * d[0])
        t = lit(bevel(m, 40)) * .72 + .02 + .30 * np.clip(along, 0, 1) - .10 * (q in (1, 2))
        p.put(ramp(np.clip(t, 0, 1), LEAF), m)
        band = np.exp(-((along - .52 - side / 420) / .055) ** 2)  # the pale crescent of a real clover leaf
        p.put(np.broadcast_to(hexa("#eaffc4"), FULL), m * band * .55)
        p.put(np.broadcast_to(hexa("#2f7d38"), FULL), m * np.clip(3.4 - side, 0, 1) * (along < .74) * .75)
    p.put(np.broadcast_to(line, FULL), disc(320, 196, 15)[0])
    p.put(ramp(np.full((Q, Q), .72), LEAF), disc(320, 196, 9)[0])
    b, u, v = disc(392, 128, 17)  # a drop of dew
    p.put(np.broadcast_to(hexa("#2f7d38"), FULL), soft(disc(394, 132, 19)[0], 2) * .5)
    p.put(np.clip(.78 + .2 * np.dstack([u + v] * 3) * [1, .6, .8], 0, 1).astype("f4"), b * .85)
    shine(p, 386, 121, 5, 5, 0, 1)
    shine(p, 232, 118, 20, 9, -42, .55)
    return p


def cross():
    p = Pic()
    for q, r in ((0, 34), (1, 24)):  # hook, ring
        m = np.zeros((Q, Q), "f4")
        cv2.ellipse(m, (320, 46 if q == 0 else 104), (r - 8 if q == 0 else r, r), 0, 0, 360, 1.0, 11, cv2.LINE_AA)
        solid(p, m, SILVER, edge=5, width=6)
    arm = lambda x0, y0, x1, y1, a, b: [(x0 - a * (y1 != y0), y0 - a * (x1 != x0)), (x0 + a * (y1 != y0), y0 + a * (x1 != x0)), (x1 + b * (y1 != y0), y1 + b * (x1 != x0)), (x1 - b * (y1 != y0), y1 - b * (x1 != x0))]
    m = np.max([shape(arm(320, 290, *e, 24, 40)) for e in ((320, 140), (320, 584), (176, 290), (464, 290))], 0)
    for x, y in ((320, 134), (320, 590), (170, 290), (470, 290)):
        m = np.maximum(m, disc(x, y, 27)[0])
    m = rounded(m, 4)
    solid(p, m, SILVER, hexa("#2b2f45"), 8, 20, .10)
    inner = cv2.erode(m, np.ones((25, 25), "u1"))
    p.put(ramp(np.clip(.30 + .25 * lit(bevel(inner, 8)), 0, 1), SILVER), inner * .8)
    for x, y in ((320, 134), (320, 590), (170, 290), (470, 290)):
        c, u, v = disc(x, y, 13)
        p.put(ramp(.7 - .3 * u - .4 * v, PEARL), c)
    p.put(np.broadcast_to(hexa("#2b2f45"), FULL), disc(320, 290, 50)[0])
    c, u, v = disc(320, 290, 43)
    p.put(ramp(np.clip(.36 - .34 * u - .38 * v + .3 * (np.abs(u * .7 + v) < .2), 0, 1), RUBY), c)
    shine(p, 304, 272, 11, 8, -35)
    star(p, 334, 420, 46)
    return p


def halo():
    """A ring of light floating over her head, seen from slightly below the rim."""
    W, H, s = 280, 130, 4
    yy, xx = np.mgrid[0:H * s, 0:W * s].astype("f4") / s
    cx, cy, rx, ry = 140, 62, 92, 23
    a = np.linspace(0, 2 * np.pi, 2400, endpoint=False)
    dist, ang = np.full(yy.shape, 1e3, "f4"), np.zeros(yy.shape, "f4")
    seed = np.ones(yy.shape, "u1")
    px, py = cx + rx * np.cos(a), cy + ry * np.sin(a)
    seed[np.round(py * s).astype(int), np.round(px * s).astype(int)] = 0
    dist = cv2.distanceTransform(seed, cv2.DIST_L2, 5) / s
    front = np.clip((yy - cy) / ry, -1, 1)
    r = 4.6 + 1.7 * front  # nearer the viewer, thicker
    h = np.sqrt(np.clip(1 - (dist / r) ** 2, 0, 1))
    gy, gx = np.gradient(cv2.GaussianBlur(h * r, (0, 0), 1.6))
    light = np.clip(.46 + .34 * h - 1.1 * (gy * .8 + gx * .4), 0, 1)
    light += .30 * np.exp(-((xx - cx + 44) / 16) ** 2) + .22 * np.exp(-((xx - cx - 58) / 11) ** 2)
    col = ramp(np.clip(light, 0, 1), [(0, "#c98336"), (.28, "#f0b850"), (.52, "#ffe08c"), (.76, "#fff6d2"), (1, "#ffffff")])
    body = np.clip((r - dist) * s + .5, 0, 1)
    rim = np.clip((r + 1.1 - dist) * s + .5, 0, 1)
    out = Pic.__new__(Pic)
    out.c, out.a = np.zeros(yy.shape + (3,), "f4"), np.zeros(yy.shape, "f4")
    glow = np.exp(-(np.maximum(dist - r, 0) / 9) ** 1.25) * .55 + np.exp(-(np.maximum(dist - r, 0) / 24) ** 2) * .16
    out.put(np.broadcast_to(np.array([1, .90, .62], "f4"), col.shape), np.clip(glow * np.clip(np.minimum(np.minimum(xx, W - xx), np.minimum(yy, H - yy)) / 14, 0, 1), 0, 1))
    out.put(np.broadcast_to(hexa("#d8923c"), col.shape), rim * .85)
    out.put(col, body)
    for x, y, q in ((cx - 66, cy + 15, 15), (cx + 50, cy + 19, 11), (cx + 80, cy - 11, 9)):
        u, v = np.abs(xx - x) / q, np.abs(yy - y) / q
        out.put(np.ones(col.shape, "f4"), np.clip((1 - np.sqrt(u) - np.sqrt(v)) * 5, 0, 1))
    return np.dstack([out.c * out.a[..., None], out.a]).astype("f4"), (W, H)


def fit(im, size):
    """Premultiplied float picture -> small RGBA image."""
    s = cv2.resize(cv2.GaussianBlur(im, (0, 0), max(im.shape[1] / size[0] * .26, .3)), size, interpolation=cv2.INTER_AREA)
    a = np.clip(s[..., 3], 0, 1)
    c = np.where(a[..., None] > 1e-3, s[..., :3] / np.maximum(a[..., None], 1e-3), 0)
    return Image.fromarray((np.clip(np.dstack([c, a]), 0, 1) * 255 + .5).astype("u1"))


def flat(p):
    return np.dstack([p.c * p.a[..., None], p.a]).astype("f4")


def cut(im, pad=4):
    ys, xs = np.where(im[..., 3] > .02)
    y0, y1, x0, x1 = max(ys.min() - pad, 0), ys.max() + pad, max(xs.min() - pad, 0), xs.max() + pad
    return im[y0:y1, x0:x1], (x0, y0)


def main():
    man = json.loads(MAN.read_text(encoding="utf-8"))
    items = {}
    T = lambda k: dict(thumb=f"/assets/thumbs/{k}.png")

    def pair(a, b, gap):
        h = max(a.shape[0], b.shape[0])
        pad = lambda q: np.pad(q, ((h - q.shape[0], 0), (0, 0), (0, 0)))
        return np.hstack([pad(a), np.zeros((h, gap, 4), "f4"), pad(b)])

    def thumb(k, im):
        im = cut(im)[0]
        q = 264 / max(im.shape[:2])
        fit(im, (round(im.shape[1] * q), round(im.shape[0] * q))).save(WEB / f"thumbs/{k}.png", optimize=True)

    # springy clips: x is the foot of the coil on the figure, the game sets the height by hairstyle
    foot = 582  # row of the pin on the big square
    for k, parts, size in (("acc_spring", ((spring_heart(), 332, 574), (spring_star(), 308, 690)), 104), ("acc_clover", ((clover(), 320, 634),), 124)):
        layers, big = [], []
        for i, (p, cx, x) in enumerate(parts):
            im, (ox, oy) = cut(flat(p))
            q = size / Q
            w, h = round(im.shape[1] * q), round(im.shape[0] * q)
            name = f"{k}{'_r' if i else ''}"
            fit(im, (w, h)).save(WEB / f"{name}.png", optimize=True)
            layers.append(dict(src=f"/assets/{name}.png", z=62, x=round(x - (cx - ox) * q), y=round(170 - (foot - oy) * q), w=w, h=h, bounce=[round((cx - ox) / im.shape[1], 3), round((foot - oy) / im.shape[0], 3)]))
            big.append(im)
        thumb(k, big[0] if len(big) == 1 else pair(big[0], big[1], 30))
        items[k] = dict(layers=layers, **T(k))

    im, (ox, oy) = cut(flat(cross()))
    q = 62 / im.shape[0]
    w = round(im.shape[1] * q)
    L, R = 562, 694
    canvas = np.zeros((66, R - L + w + 2, 4), "u1")
    one = np.asarray(fit(im, (w, 62)))
    canvas[2:64, 0:w] = one
    canvas[2:64, R - L:R - L + w] = one[:, ::-1]
    Image.fromarray(canvas).save(WEB / "acc_crossear.png", optimize=True)
    items["acc_crossear"] = dict(layers=[dict(src="/assets/acc_crossear.png", z=52, x=L - w // 2, y=376, w=canvas.shape[1], h=66)], **T("acc_crossear"))
    thumb("acc_crossear", pair(im, im[:, ::-1], 90))

    im, (w, h) = halo()
    fit(im, (w, h)).save(WEB / "acc_halo.png", optimize=True)
    items["acc_halo"] = dict(layers=[dict(src="/assets/acc_halo.png", z=60, x=631 - w // 2, y=56, w=w, h=h)], **T("acc_halo"))
    thumb("acc_halo", im)
    man["items"].update(items)
    MAN.write_text(json.dumps(man, indent=1), encoding="utf-8")
    print(list(items))


if __name__ == "__main__":
    main()
