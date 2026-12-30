"""The bridal veil: sheer tulle with a lace border, drawn with code so that hair and scenery show through.
usage: veil.py  -> out/acc/veil_back.png (behind her), veil_front.png (over the hair), veil_comb.png"""
import cv2
import numpy as np
from scipy.interpolate import CubicSpline

from drawn import GOLD, PEARL, SILVER, Sheet, flower
from shawl import K, SS, H, W, over, save, sparkle

R = K * SS


def outline(pts):
    p = np.array(pts, "f4")
    d = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(np.vstack([p, p[:1]]), axis=0).T))])
    f = CubicSpline(d, np.vstack([p, p[:1]]), bc_type="periodic")
    return f(np.linspace(0, d[-1], 900, endpoint=False))


def cloth(dst, pts, fold, lace=24, start=None, dense=1.0, seed=2, sprigs=0):
    """pts: outline; fold(x, y) -> pleat phase and how gathered it is; lace: border width; start: (y0, y1) where the border begins."""
    q = outline(pts) * R
    m = np.zeros((H, W), "u1")
    cv2.fillPoly(m, [np.round(q * 16).astype("i4")], 1, cv2.LINE_8, 4)
    ys, xs = np.where(m)
    pad = 12
    y0, y1, x0, x1 = max(ys.min() - pad, 0), min(ys.max() + pad, H), max(xs.min() - pad, 0), min(xs.max() + pad, W)
    m = m[y0:y1, x0:x1]
    yy, xx = (np.mgrid[y0:y1, x0:x1] / R).astype("f4")
    # distance to the hem, and how far along the hem the nearest point lies
    L = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(q, axis=0).T))]) / R
    seed_ = np.ones(m.shape, "u1")
    fine = np.linspace(0, L[-1], int(L[-1] * R))
    ex, ey = np.interp(fine, L, q[:, 0]) - x0, np.interp(fine, L, q[:, 1]) - y0
    ix, iy = np.clip(np.round(ex).astype(int), 0, m.shape[1] - 1), np.clip(np.round(ey).astype(int), 0, m.shape[0] - 1)
    along = np.zeros(m.shape, "f4")
    along[iy, ix] = fine
    seed_[iy, ix] = 0
    dist, lab = cv2.distanceTransformWithLabels(seed_, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    look = np.zeros(lab.max() + 1, "f4")
    look[lab[iy, ix]] = along[iy, ix]
    a, d = look[lab], dist / R * np.where(m > 0, 1, -1)
    step = 26.0
    n = max(round(L[-1] / step), 1)
    step = L[-1] / n
    u = (a / step) % 1 - .5  # -.5 .. .5 inside one repeat
    has = np.ones(m.shape, "f4") if start is None else np.clip((yy - start[0]) / (start[1] - start[0]), 0, 1)
    k = lace / 24
    scallop = 4.6 * k * (1 - np.sqrt(np.clip(1 - (2 * u) ** 2, 0, 1)))
    inside = np.clip((d - scallop * has) * R + .5, 0, 1)
    ph, tight = fold(xx, yy)
    z = np.sin(ph) + .6 * np.sin(ph * 2.3 + 1.3) + .4 * np.sin(ph * .47 + .4)
    dz = np.cos(ph) + .7 * np.cos(ph * 2.3 + 1.3)
    crease = np.clip(1 - np.abs(z - .7) / .28, 0, 1) ** 2
    al = dense * (.17 + .07 * z / 2 + .20 * crease) + .22 * tight
    lit = np.clip(.5 + .3 * dz, 0, 1)
    col = np.array([.90, .90, .965], "f4") * (1 - lit[..., None]) + np.array([1, 1, 1], "f4") * lit[..., None]
    if lace:
        e = d - scallop
        X, Y = u * step, e
        def bloom(cx, cy, r, petals=5, turn=0.0):
            t, rr = np.arctan2(Y - cy, X - cx) + turn, np.hypot(X - cx, Y - cy)
            edge = r * (.52 + .48 * np.abs(np.cos(t * petals / 2)) ** .7)
            return np.clip((edge - rr) * R + .5, 0, 1) - .55 * np.clip((r * .20 - np.abs(rr - r * .30)) * R + .3, 0, 1)
        X2 = X - np.sign(X) * step / 2
        pat = np.maximum(bloom(0, 11.5 * k, 6.4 * k), 0)
        for s in (-1, 1):  # leaves either side of each blossom
            lx, ly = X - s * 9.0 * k, Y - 7.6 * k
            v, w = lx * .84 + ly * s * -.54, lx * s * .54 + ly * .84
            pat = np.maximum(pat, np.clip((1 - (v / (4.6 * k)) ** 2 - (w / (1.7 * k)) ** 2) * 2.2 * k + .4, 0, 1))
        pat = np.maximum(pat, np.clip((2.1 * k - np.hypot(X2, Y - 14.5 * k)) * R + .5, 0, 1))
        pat = np.maximum(pat, np.clip((1.1 * k - np.hypot(X2, Y - 19.5 * k)) * R + .5, 0, 1))
        pat = np.maximum(pat, np.clip((.55 - np.abs(np.hypot(X, Y - 11.5 * k) - 9.6 * k)) * R + .5, 0, 1) * (Y > 9 * k) * .8)
        pat = np.maximum(pat, np.clip((1.0 - np.abs(e - .9)) * R + .5, 0, 1))
        net = (np.abs(np.sin((X + Y) * 1.9)) < .22) | (np.abs(np.sin((X - Y) * 1.9)) < .22)
        zone = np.clip((24 * k - e) / 5, 0, 1) * (e > 0)
        pat = np.maximum(pat, .42 * cv2.GaussianBlur(net.astype("f4"), (0, 0), .7) * zone)
        pat = cv2.GaussianBlur(pat.astype("f4"), (0, 0), .6) * has * (e > -.6)
        al = np.maximum(al + .07 * zone * has, pat * .92)
        relief = np.clip(.93 + .5 * (pat - cv2.GaussianBlur(pat, (0, 0), 1.6)), .80, 1)[..., None]
        col = np.where(pat[..., None] > .25, np.array([1, .995, .99], "f4") * relief, col)
    else:
        al = np.maximum(al, .8 * np.clip((.9 - np.abs(d - .8)) * R + .5, 0, 1))
    over(dst[y0:y1, x0:x1], col.astype("f4"), np.clip(al * inside, 0, 1).astype("f4"))
    rng = np.random.default_rng(seed)
    for _ in range(sprigs):  # little embroidered sprigs and seed pearls strewn over the tulle
        i = rng.integers(0, len(ys))
        px, py = xs[i] / R, ys[i] / R
        if d[ys[i] - y0, xs[i] - x0] < lace + 6 or start and py < start[1]:
            continue
        r = rng.uniform(1.1, 3.6)
        yb, xb = int((py - r) * R), int((px - r) * R)
        v, h = np.mgrid[yb:yb + int(2 * r * R) + 2, xb:xb + int(2 * r * R) + 2].astype("f4") / R
        t, rr = np.arctan2(v - py, h - px) + r * 3, np.hypot(v - py, h - px)
        g = np.clip((r * (.5 + .5 * np.abs(np.cos(2.5 * t)) ** .7 if r > 2 else .55) - rr) * R + .5, 0, 1) * .85
        over(dst[yb:yb + g.shape[0], xb:xb + g.shape[1]], np.ones((*g.shape, 3), "f4"), g.astype("f4"))


def comb():
    """Pearls, silver leaves and small white blossoms along the crown of her head."""
    s = Sheet(330, 90, 512, 220)
    arc = lambda t: np.array([421 + 66 * np.sin(t), 178 - 58 * np.cos(t)])
    for r in (0, 4.6):
        s.wire([arc(t) + [0, r] for t in np.linspace(-1.02, 1.02, 60)], .7, SILVER)
    for i, t in enumerate(np.linspace(-.98, .98, 29)):
        out = np.array([np.sin(t), -np.cos(t)])
        side = np.array([np.cos(t), np.sin(t)])
        p = arc(t)
        if i % 2:
            tip = p + out * (10 + 5 * np.cos(t * 1.4)) + side * (3.2 if t > 0 else -3.2)
            mid = (p + tip) / 2
            s.wire([p, mid - out * 1, mid + out * 1.5, tip], [.5, 1.9, 1.7, .3], SILVER)
        s.ball(p + np.array([0, 2.3]), 1.75, PEARL)
    for t, r in ((-.92, 6.2), (-.62, 7.6), (-.30, 6.4), (0, 9.0), (.30, 6.4), (.62, 7.6), (.92, 6.2)):
        out = np.array([np.sin(t), -np.cos(t)])
        p = arc(t) + out * 2.6
        flower(s, p + [.4, 1.0], r * 1.04, t * 2, (.74, .74, .86), .55, (.7, .7, .82))
        flower(s, p, r, t * 2, (1, 1, 1), 1, (.90, .90, .97))
        flower(s, p, r * .62, t * 2 + .6, (1, .99, .98), 1, (.93, .91, .97))
        s.ball(p, r * .22, PEARL)
        s.ball(p + out * (r + 3.6), 1.35, PEARL)
    s.save("veil_comb")


def main():
    back, front = np.zeros((H, W, 4), "f4"), np.zeros((H, W, 4), "f4")
    top = (421, 116)

    def fan(xx, yy):
        t = np.clip((yy - 116) / 1080, 0, 1)
        half = 58 + 300 * t ** .72
        s = (xx - 421) / half
        return s * 21 + 1.6 * np.sin(t * 6 + s * 2), np.clip(1 - t * 4.5, 0, 1) * .8
    cloth(back, [(421, 118), (372, 126), (340, 158), (322, 220), (296, 330), (250, 470), (192, 640), (130, 830), (72, 1010), (34, 1130), (52, 1178), (140, 1196), (280, 1206), (421, 1208), (562, 1206), (702, 1196), (790, 1178), (808, 1130), (770, 1010), (712, 830), (650, 640), (592, 470), (546, 330), (520, 220), (502, 158), (470, 126)],
          fan, start=(250, 420), sprigs=230)
    for sgn in (-1, 1):  # a short tier that falls over the hair on both sides of her face
        x = lambda v: 421 + sgn * v

        def side(xx, yy, sgn=sgn):
            t = np.clip((yy - 130) / 420, 0, 1)
            s = ((xx - 421) * sgn - 34 - 46 * t) / (22 + 60 * t)
            return s * 9.5 + 1.2 * np.sin(t * 5 + s), np.clip(1 - t * 3.4, 0, 1)
        cloth(front, [(x(30), 124), (x(52), 140), (x(74), 178), (x(94), 240), (x(122), 320), (x(154), 400), (x(178), 470), (x(180), 520), (x(152), 548), (x(118), 556), (x(88), 536), (x(76), 480), (x(74), 400), (x(72), 320), (x(66), 240), (x(54), 176), (x(34), 142)],
              side, lace=17, start=(250, 330), dense=.86, seed=7 + sgn, sprigs=60)
    save(back, "veil_back")
    save(front, "veil_front")
    comb()


if __name__ == "__main__":
    main()
