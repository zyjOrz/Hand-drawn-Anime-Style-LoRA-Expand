"""The moon fairy's floating shawl: a long strip of sheer silk, drawn with code so that the scene really shows through it.
usage: shawl.py  -> out/acc/shawl_front.png, out/acc/shawl_back.png"""
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

OUT = Path(__file__).resolve().parent.parent / "out/acc"
K, SS = 1.5, 2
W, H = 1248 * SS, 1824 * SS
WHITE, ICE, DEEP = (np.array(v, "f4") for v in ([.97, .985, 1.0], [.70, .85, 1.0], [.40, .58, .94]))


def curve(pts, n):
    """Smooth path through the points (Catmull-Rom), evenly spaced.  Each point: x, y, half width (its sign is the side we see)."""
    p = np.array(pts, "f4")
    p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for i in range(1, len(p) - 2):
        t = np.linspace(0, 1, 60, endpoint=False)[:, None]
        a, b, c, d = p[i - 1:i + 3]
        out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    q = np.vstack(out + [p[-2][None]])
    L = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(q[:, :2], axis=0).T))])
    at = np.linspace(0, L[-1], n)
    return np.stack([np.interp(at, L, q[:, k]) for k in range(3)], 1), L[-1]


def over(dst, col, al):
    o = al[..., None] + dst[..., 3:] * (1 - al[..., None])
    dst[..., :3] = np.where(o > 1e-4, (col * al[..., None] + dst[..., :3] * dst[..., 3:] * (1 - al[..., None])) / np.maximum(o, 1e-4), 0)
    dst[..., 3:] = o


def strip(dst, pts, seed, tint=(0, 1), ends=(0, 0), dense=1.0):
    n = 520
    q, length = curve(pts, n)
    c, w = q[:, :2], q[:, 2]
    d = np.gradient(c, axis=0)
    d /= np.maximum(np.hypot(*d.T), 1e-5)[:, None]
    nrm = np.stack([-d[:, 1], d[:, 0]], 1)
    rng = np.random.default_rng(seed)
    f = rng.uniform(1.1, 3.4, 4)
    ph, sp = rng.uniform(0, 6.28, 4), rng.uniform(-1, 1, 4) * 2.2
    cuts = [0] + [i for i in range(1, n) if (w[i] > 0) != (w[i - 1] > 0)] + [n - 1]
    for a, b in zip(cuts[:-1], cuts[1:]):  # between two twists the strip shows one side
        if b - a < 3:
            continue
        lo, hi = max(a - 1, 0), min(b + 2, n)
        T, S, M = np.zeros((H, W), "f4"), np.zeros((H, W), "f4"), np.zeros((H, W), "u1")
        ww = np.maximum(np.abs(w), 1.1)
        m = 28
        ss = np.linspace(-1, 1, m + 1)
        P = (c[:, None] + nrm[:, None] * (ww[:, None] * ss)[..., None]) * K * SS
        for i in range(lo, hi - 1):
            for j in range(m):
                quad = np.round(np.array([P[i, j], P[i, j + 1], P[i + 1, j + 1], P[i + 1, j]]) * 16).astype("i4")
                cv2.fillConvexPoly(T, quad, float(i) / n, cv2.LINE_8, 4)
                cv2.fillConvexPoly(S, quad, float(ss[j] + 1 / m), cv2.LINE_8, 4)
                cv2.fillConvexPoly(M, quad, 1, cv2.LINE_8, 4)
        ys, xs = np.where(M)
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        T, S, M = T[y0:y1, x0:x1], S[y0:y1, x0:x1], M[y0:y1, x0:x1].astype("f4")
        den = np.maximum(cv2.GaussianBlur(M, (0, 0), 3), 1e-3)
        T, S = cv2.GaussianBlur(T * M, (0, 0), 3) / den, cv2.GaussianBlur(S * M, (0, 0), 3) / den
        half = np.interp(T, np.linspace(0, 1, n), ww).astype("f4")
        side = 1 if w[(a + b) // 2] > 0 else -1
        s = S * side
        z, dz = np.zeros_like(S), np.zeros_like(S)
        for k in range(4):  # long soft pleats that wander from edge to edge
            arg = np.pi * f[k] * s * (1 + .25 * np.sin(T * 5 + ph[k])) + ph[k] + sp[k] * T * length / 210
            z += np.sin(arg) / (1 + k * .5)
            dz += np.cos(arg) / (1 + k * .3)
        z /= 2.3
        crease = np.clip(1 - np.abs(z + .15) / .16, 0, 1) ** 2
        lit = np.clip(.5 + .42 * dz / 2.4, 0, 1)
        mix = np.clip(tint[0] + (tint[1] - tint[0]) * T + .20 * (1 - lit) + (.16 if side < 0 else 0), 0, 1.25)[..., None]
        col = np.where(mix < .5, WHITE + (ICE - WHITE) * mix * 2, ICE + (DEEP - ICE) * (mix - .5) * 2)
        col = col + (1 - col) * (.55 * np.clip(lit - .55, 0, 1) * 2)[..., None]
        turned = np.clip(1 - half / 15, 0, 1)  # seen edge-on more silk lies behind each point
        al = dense * (.30 + .20 * np.clip(z, -1, 1) + .22 * crease + .12 * (1 - lit)) + .34 * turned
        rim = (1 - np.abs(S)) * half
        hem = np.clip(1.7 - np.abs(rim - .75), 0, 1)
        al = np.clip(np.maximum(al, .88 * hem), 0, .95)
        col = col + (np.array([1, 1, 1], "f4") - col) * (hem * .75)[..., None]
        thread = np.clip(1.1 - np.abs(rim - 5.2) * 1.5, 0, 1) * (half > 12) * (.55 + .45 * np.sin(T * length / 2.6))
        col = col + (np.array([1, .93, .72], "f4") - col) * (thread * .8)[..., None]  # a line of gold stitches
        al = np.maximum(al, thread * .62)
        fade = np.clip((T * length - 0) / max(ends[0], 1e-3), 0, 1) * np.clip((length - T * length) / max(ends[1], 1e-3), 0, 1)
        over(dst[y0:y1, x0:x1], col.astype("f4"), (cv2.GaussianBlur(M, (0, 0), .8) * al * fade).astype("f4"))
    return q


def sparkle(dst, spots):
    for x, y, r in spots:
        X, Y, R = x * K * SS, y * K * SS, r * K * SS * 3
        x0, y0 = int(X - R), int(Y - R)
        yy, xx = np.mgrid[y0:int(Y + R) + 1, x0:int(X + R) + 1].astype("f4")
        u, v = np.abs(xx - X) / R, np.abs(yy - Y) / R
        g = np.exp(-(u * 9) ** 2 - (v * 2.4) ** 2) + np.exp(-(u * 2.4) ** 2 - (v * 9) ** 2) + .35 * np.exp(-(u ** 2 + v ** 2) * 14)
        w = (slice(y0, y0 + g.shape[0]), slice(x0, x0 + g.shape[1]))
        over(dst[w], np.broadcast_to(np.array([1, .99, .94], "f4"), (*g.shape, 3)), np.clip(g, 0, 1).astype("f4"))


def save(a, name):
    p = a.copy()
    p[..., :3] *= p[..., 3:]
    p = cv2.resize(p, (1248, 1824), interpolation=cv2.INTER_AREA)
    p[..., :3] = np.where(p[..., 3:] > 1e-3, p[..., :3] / np.maximum(p[..., 3:], 1e-3), 0)
    Image.fromarray((p.clip(0, 1) * 255).round().astype("u1"), "RGBA").save(OUT / f"{name}.png")


def main():
    back, front = np.zeros((H, W, 4), "f4"), np.zeros((H, W, 4), "f4")
    # behind her: from one elbow up in a wide arch over her head and down to the other
    strip(back, [(318, 500, 16), (262, 452, 22), (196, 372, 27), (176, 262, 22), (228, 150, 14), (330, 84, 24), (448, 66, 27), (566, 104, 15), (640, 204, 20), (662, 330, 27), (606, 436, 24), (528, 500, 16)], 3, tint=(.34, .5), dense=1.0)
    sparkle(back, [(214, 330, 3.2), (300, 100, 4), (505, 78, 3.4), (652, 280, 3.8)])
    # in front: over each forearm, out to the side and down in long waves
    strip(front, [(322, 470, 9), (300, 512, 17), (238, 552, 24), (164, 610, 25), (112, 704, 10), (116, 800, -15), (150, 892, -20), (128, 984, -8), (70, 1060, 20), (40, 1140, 22), (92, 1196, 9)], 11, tint=(.02, 1.02), ends=(10, 46))
    strip(front, [(516, 470, 9), (540, 510, 16), (606, 540, 24), (690, 590, 27), (742, 684, 12), (728, 776, -16), (690, 862, -22), (706, 960, -9), (770, 1034, 18), (800, 1118, 23), (748, 1190, 9)], 23, tint=(.02, 1.02), ends=(10, 46))
    sparkle(front, [(196, 580, 3.6), (128, 770, 3), (136, 930, 3.8), (58, 1100, 3), (650, 566, 3.2), (734, 720, 3.8), (692, 900, 3), (782, 1070, 3.8)])
    save(back, "shawl_back")
    save(front, "shawl_front")


if __name__ == "__main__":
    main()
