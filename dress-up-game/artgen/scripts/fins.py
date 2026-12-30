"""Sheer fins for the mermaid gown, drawn with code so that the sea shows through them.  -> out/acc/fins_back.png"""
import cv2
import numpy as np

from shawl import H, K, SS, W, over, save, sparkle

R = K * SS


def fin(dst, root, angles, lengths, rays, seed, tint, bend=0.0, wave=1.0):
    """Rays spread from `root` between two angles (degrees, 0 = up, clockwise); the skin between them hangs in shallow arcs."""
    rng = np.random.default_rng(seed)
    a = np.deg2rad(np.linspace(*angles, rays))
    ln = np.interp(np.linspace(0, 1, rays), np.linspace(0, 1, len(lengths)), lengths) * (1 + rng.uniform(-.05, .05, rays))
    n = 90
    t = np.linspace(0, 1, n)
    def ray(ang, l):
        turn = ang + bend * t ** 1.4
        step = np.stack([np.sin(turn), -np.cos(turn)], 1) * (l / (n - 1))
        return np.array(root, "f4") + np.vstack([[0, 0], np.cumsum(step, 0)[:-1]])
    m = 14
    U, V, M = np.zeros((H, W), "f4"), np.zeros((H, W), "f4"), np.zeros((H, W), "u1")
    lines = []
    for i in range(rays - 1):
        cols = []
        for j in range(m + 1):
            f = j / m
            sag = 1 - .075 * np.sin(np.pi * f) * wave
            cols.append(ray(a[i] * (1 - f) + a[i + 1] * f, (ln[i] * (1 - f) + ln[i + 1] * f) * sag))
        lines.append(cols[0])
        for j in range(m):
            for k in range(0, n - 1):
                q = np.round(np.array([cols[j][k], cols[j + 1][k], cols[j + 1][k + 1], cols[j][k + 1]]) * R * 16).astype("i4")
                cv2.fillConvexPoly(U, q, i + (j + .5) / m, cv2.LINE_8, 4)
                cv2.fillConvexPoly(V, q, (k + .5) / n, cv2.LINE_8, 4)
                cv2.fillConvexPoly(M, q, 1, cv2.LINE_8, 4)
    lines.append(ray(a[-1], ln[-1]))
    ys, xs = np.where(M)
    y0, y1, x0, x1 = max(ys.min() - 8, 0), min(ys.max() + 9, H), max(xs.min() - 8, 0), min(xs.max() + 9, W)
    U, V, M = U[y0:y1, x0:x1], V[y0:y1, x0:x1], M[y0:y1, x0:x1].astype("f4")
    f = U - np.floor(U)
    TEAL, AQUA, LILAC, PINK = (np.array(v, "f4") for v in ([.12, .55, .62], [.50, .92, .88], [.70, .86, 1.0], [.92, .84, 1.0]))
    v = V[..., None]
    col = np.where(v < .45, TEAL + (AQUA - TEAL) * v / .45, np.where(v < .78, AQUA + (LILAC - AQUA) * (v - .45) / .33, LILAC + (PINK - LILAC) * (v - .78) / .22))
    fold = .5 + .5 * np.cos(2 * np.pi * f)
    lit = .5 + .5 * np.sin(2 * np.pi * f + .8)
    col = col * (.86 + .14 * lit[..., None]) + (1 - col) * (.30 * lit * V)[..., None]
    band = np.clip(np.sin(V * 46 + np.sin(U * 2.1) * 1.2), 0, 1) ** 6 * .12 * np.clip(V * 3, 0, 1)  # growth lines
    al = .46 - .16 * V + .20 * fold + band
    edge = np.clip((V - .965) / .02, 0, 1)
    al = np.maximum(al, .85 * edge)
    col = col + (1 - col) * (edge * .8 + band * 2)[..., None]
    over(dst[y0:y1, x0:x1], (col * tint).clip(0, 1).astype("f4"), (cv2.GaussianBlur(M, (0, 0), .8) * al.clip(0, .95)).astype("f4"))
    # the rays themselves
    line = np.zeros((H, W), "u1")
    for p in lines:
        for k in range(n - 1):
            w = max(int(round((2.0 - 1.5 * k / n) * SS)), 1)
            cv2.line(line, tuple(np.round(p[k] * R * 16).astype(int)), tuple(np.round(p[k + 1] * R * 16).astype(int)), 255, w, cv2.LINE_AA, 4)
    l = cv2.GaussianBlur(line[y0:y1, x0:x1].astype("f4") / 255, (0, 0), .7)
    over(dst[y0:y1, x0:x1], np.broadcast_to(np.array([.90, 1.0, 1.0], "f4"), (*l.shape, 3)), l * .72)


def main():
    a = np.zeros((H, W, 4), "f4")
    for s in (-1, 1):
        x = lambda v: 421 + s * v
        g = lambda *q: tuple(s * v for v in q)
        fin(a, (x(66), 600), g(52, 158), [250, 330, 380, 400, 330], 9, 5, 1.0, bend=s * .55)
        fin(a, (x(70), 560), g(38, 118), [150, 215, 238, 190], 8, 8, 1.0, bend=s * -.45)
    sparkle(a, [(140, 560, 3.4), (96, 720, 4), (170, 800, 3), (700, 556, 3.4), (742, 700, 4), (664, 812, 3), (240, 460, 2.6), (604, 456, 2.8)])
    save(a, "fins_back")


if __name__ == "__main__":
    main()
