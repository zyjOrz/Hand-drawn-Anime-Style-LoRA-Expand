"""Pieces drawn with code instead of paint: fine gold wire needs lines sharper than the painter can make.  usage: drawn.py [name ...]"""
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

OUT = Path(__file__).resolve().parent.parent / "out/acc"
K, SS = 1.5, 5
GOLD = np.array([[.27, .15, .08], [.55, .34, .17], [.84, .62, .34], [.98, .86, .62], [1.0, .985, .90]], "f4")


def tone(t, ramp=GOLD):
    t = np.clip(t, 0, 1) * (len(ramp) - 1)
    i = np.minimum(t.astype(int), len(ramp) - 2)
    f = (t - i)[..., None]
    return ramp[i] * (1 - f) + ramp[i + 1] * f


class Sheet:
    """A patch of the figure canvas (figure units) at high resolution."""
    def __init__(self, x0, y0, x1, y1, ss=SS):
        self.o, self.s, self.ss = np.array([x0, y0], "f4"), K * ss, ss
        self.shape = (round((y1 - y0) * self.s), round((x1 - x0) * self.s))
        self.a = np.zeros((*self.shape, 4), "f4")
        self.yy, self.xx = np.mgrid[0:self.shape[0], 0:self.shape[1]].astype("f4")

    def px(self, p):
        return (np.asarray(p, "f4") - self.o) * self.s

    def over(self, col, al, w=(slice(None), slice(None))):
        al, a = np.clip(al, 0, 1)[..., None], self.a[w]
        o = al + a[..., 3:] * (1 - al)
        a[..., :3] = np.where(o > 1e-4, (col * al + a[..., :3] * a[..., 3:] * (1 - al)) / np.maximum(o, 1e-4), 0)
        a[..., 3:] = o

    def window(self, lo, hi, m):
        x0, y0 = np.maximum(np.floor(lo - m), 0).astype(int)
        x1, y1 = np.minimum(np.ceil(hi + m).astype(int) + 1, self.shape[::-1])
        return slice(y0, max(y1, y0)), slice(x0, max(x1, x0))

    def wire(self, pts, r, ramp=GOLD, light=(-.55, -.83), edge=.55, closed=False):
        """A round wire of radius r (or one radius per point) along a line."""
        pts = np.asarray(pts, "f4")
        rs = np.broadcast_to(np.asarray(r, "f4"), len(pts))
        p, rr = self.px(pts), rs * self.s
        if closed:
            p, rr = np.vstack([p, p[:1]]), np.append(rr, rr[0])
        W = self.window(p.min(0), p.max(0), rr.max() + 3)
        XX, YY = self.xx[W], self.yy[W]
        best = np.full(XX.shape, 9.0, "f4")
        nx, ny = np.zeros(XX.shape, "f4"), np.zeros(XX.shape, "f4")
        p = p - np.array([W[1].start, W[0].start], "f4")
        for (ax, ay), (bx, by), ra, rb in zip(p[:-1], p[1:], rr[:-1], rr[1:]):
            m = max(ra, rb) + 2
            x0, x1 = int(max(min(ax, bx) - m, 0)), int(min(max(ax, bx) + m + 1, XX.shape[1]))
            y0, y1 = int(max(min(ay, by) - m, 0)), int(min(max(ay, by) + m + 1, XX.shape[0]))
            if x1 <= x0 or y1 <= y0:
                continue
            X, Y = XX[y0:y1, x0:x1] - W[1].start, YY[y0:y1, x0:x1] - W[0].start
            dx, dy = bx - ax, by - ay
            t = np.clip(((X - ax) * dx + (Y - ay) * dy) / max(dx * dx + dy * dy, 1e-6), 0, 1)
            ux, uy, w = X - ax - t * dx, Y - ay - t * dy, ra + (rb - ra) * t
            d = np.hypot(ux, uy) / np.maximum(w, .4)
            b = best[y0:y1, x0:x1]
            sel = d < b
            b[sel] = d[sel]
            nx[y0:y1, x0:x1][sel], ny[y0:y1, x0:x1][sel] = (ux / np.maximum(w, .4))[sel], (uy / np.maximum(w, .4))[sel]
        lit = nx * light[0] + ny * light[1]
        t = .56 + .46 * lit - edge * np.clip(best, 0, 1) ** 5 * .5
        self.over(tone(t, ramp), (best < 1).astype("f4"), W)

    def ball(self, c, r, ramp=GOLD):
        q, rr = self.px(c), r * self.s
        W = self.window(q, q, rr + 2)
        u, v = (self.xx[W] - q[0]) / rr, (self.yy[W] - q[1]) / rr
        d = np.hypot(u, v)
        t = .74 - .5 * d ** 2.4 - .12 * v + .5 * np.exp(-((u + .36) ** 2 + (v + .42) ** 2) / .12)
        self.over(tone(t, ramp), (d < 1).astype("f4"), W)

    def metal(self, shape, bevel, ramp=GOLD, relief=None, light=(-.55, -.83), flat=.60, gain=.55, W=None):
        """A cast piece: `shape` is a mask (of the window W), its rim is bevelled, `relief` stands out of its face."""
        W = W or (slice(0, self.shape[0]), slice(0, self.shape[1]))
        d = cv2.distanceTransform((shape > .5).astype("u1"), cv2.DIST_L2, 5)
        h = np.sin(np.clip(d / (bevel * self.s), 0, 1) * np.pi / 2) * bevel * self.s
        if relief is not None:
            h = h + relief * self.s * .9
        h = cv2.GaussianBlur(h.astype("f4"), (0, 0), 1.0)
        gx, gy = cv2.Sobel(h, cv2.CV_32F, 1, 0, scale=1 / 8), cv2.Sobel(h, cv2.CV_32F, 0, 1, scale=1 / 8)
        n = 1 / np.sqrt(1 + gx * gx + gy * gy)
        t = flat + gain * (-(gx * -light[0] + gy * -light[1]) * n) - .22 * (1 - n)
        self.over(tone(t, ramp), cv2.GaussianBlur(shape.astype("f4"), (0, 0), .7), W)

    def disc(self, c, r, W=(slice(None), slice(None))):
        q = self.px(c)
        return np.clip(r * self.s - np.hypot(self.xx[W] - q[0], self.yy[W] - q[1]) + .5, 0, 1)

    def poly(self, pts, W):
        m = np.zeros((W[0].stop - W[0].start, W[1].stop - W[1].start), "u1")
        cv2.fillPoly(m, [np.round((self.px(pts) - np.array([W[1].start, W[0].start])) * 16).astype("i4")], 1, cv2.LINE_8, 4)
        return m.astype("f4")

    def around(self, pts):
        q = self.px(pts)
        return self.window(q.min(0), q.max(0), 4)

    def cast(self, pts, bevel, ramp=GOLD):
        W = self.around(pts)
        self.metal(self.poly(pts, W), bevel, ramp, W=W)

    def gem(self, pts, ramp):
        """A faceted stone inside the outline pts."""
        W = self.around(pts)
        m, c = self.poly(pts, W), np.mean(pts, 0)
        p = np.asarray(pts, "f4")
        full = lambda v: np.full(m.shape, v, "f4")
        for i in range(len(p)):
            a, b = p[i], p[(i + 1) % len(p)]
            n = (a + b) / 2 - c
            n = n / max(np.hypot(*n), 1e-3)
            self.over(tone(full(.55 + .33 * (n[0] * -.55 + n[1] * -.83)), ramp), self.poly([a, b, c], W) * m, W)
        self.over(tone(full(.80), ramp), self.poly(c + (p - c) * .52, W) * .75, W)
        q = self.px(c + (p[0] - c) * .3)
        r = np.hypot(*(p[0] - c)) * self.s * .28
        self.over(np.ones((*m.shape, 3), "f4"), np.exp(-(((self.xx[W] - q[0]) / r) ** 2 + ((self.yy[W] - q[1]) / r) ** 2)) * .8 * m, W)

    def save(self, name):
        p = self.a.copy()
        p[..., :3] *= p[..., 3:]
        h, w = self.shape
        p = cv2.resize(p, (w // self.ss, h // self.ss), interpolation=cv2.INTER_AREA)
        p[..., :3] = np.where(p[..., 3:] > 1e-3, p[..., :3] / np.maximum(p[..., 3:], 1e-3), 0)
        full = np.zeros((1824, 1248, 4), "f4")
        x, y = np.round(self.o * K).astype(int)
        full[y:y + p.shape[0], x:x + p.shape[1]] = p
        Image.fromarray((full.clip(0, 1) * 255).round().astype("u1"), "RGBA").save(OUT / f"{name}.png")


PEARL = np.array([[.52, .45, .55], [.78, .72, .80], [.94, .91, .93], [1, .99, .98], [1, 1, 1]], "f4")


def lens(cx, cy, w, h, flip):
    """A soft, slightly lifted oval."""
    t = np.linspace(0, 2 * np.pi, 160, endpoint=False)
    x, y = np.cos(t), np.sin(t)
    n = 2.35
    x, y = np.sign(x) * np.abs(x) ** (2 / n), np.sign(y) * np.abs(y) ** (2 / n)
    y = y - .07 * x * flip * (y < 0) - .05 * x * flip
    x = x * (1 - .07 * np.clip(y, 0, 1))
    return np.stack([cx + x * w / 2, cy + y * h / 2], 1)


def glasses():
    s = Sheet(330, 196, 512, 330)
    left, right = lens(395, 226.5, 33, 28.5, -1), lens(444.5, 226, 33, 28.5, 1)
    for q, f in ((left, 0), (right, 1)):  # the glass: nearly nothing, and a slanting gleam
        m = np.zeros(s.shape, "u1")
        cv2.fillPoly(m, [np.round(s.px(q)).astype("i4")], 1)
        c = s.px(q.mean(0))
        u = ((s.xx - c[0]) * .8 + (s.yy - c[1]) * .6) / s.s
        v = (s.yy - c[1]) / s.s
        gleam = .30 * (np.abs(u + 7.5) < 2.3) + .17 * (np.abs(u + 2.7) < .8)
        gleam = cv2.GaussianBlur(gleam.astype("f4"), (0, 0), 1.6) * np.clip((9 - v) / 16, 0, 1)
        s.over(np.array([1, .99, .95], "f4"), m * (.045 + gleam + .10 * np.clip((-v - 6) / 9, 0, 1)))
    bridge = [(411.2 + 17 * t, 221.6 - 4.6 * np.sin(np.pi * t)) for t in np.linspace(0, 1, 24)]
    s.wire(bridge, .74)
    s.wire([(409.6 + 20.2 * t, 214.7 - 1.3 * np.sin(np.pi * t)) for t in np.linspace(0, 1, 20)], .5)
    for q in (left, right):
        s.wire(q, .82, closed=True)
    for x, y, d in ((411.6, 229.5, 1), (428.0, 229.2, -1)):  # nose pads
        s.wire([(x - d * .6, y - 3), (x + d * 1.6, y - 1.2), (x + d * 1.4, y + 2.8)], .42)
    for hx, hy, d in ((378.9, 219.6, -1), (460.9, 218.6, 1)):  # hinges, temples and a chain that hangs in two soft arcs
        s.wire([(hx, hy), (hx + d * 2.6, hy - 1.4), (hx + d * 5.6, hy + .6), (hx + d * 8.4, hy + 5)], [.95, .8, .6, .45])
        s.ball((hx + d * .4, hy - .2), 1.35)
    s.save("glasses")
    c = Sheet(330, 196, 512, 352)
    for hx, hy, d in ((373.6, 220.4, -1), (466.4, 219.4, 1)):
        t = np.linspace(0, 1, 60)
        p0, p1, p2, p3 = np.array([hx, hy]), np.array([hx + d * 3, hy + 42]), np.array([hx + d * 9, hy + 88]), np.array([hx + d * 24, hy + 92])
        q = ((1 - t) ** 3)[:, None] * p0 + (3 * (1 - t) ** 2 * t)[:, None] * p1 + (3 * (1 - t) * t ** 2)[:, None] * p2 + (t ** 3)[:, None] * p3
        L = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(q, axis=0).T))])
        at = np.arange(0, L[-1], 2.05)
        P = np.stack([np.interp(at, L, q[:, 0]), np.interp(at, L, q[:, 1])], 1)
        for i, z in enumerate(P[:-1]):
            c.wire([z, P[i + 1]], .34)
            if i % 2 == 0:
                c.ball(z, .74)
        for i in range(7, len(P), 9):
            c.ball(P[i], 1.75, PEARL)
    c.save("glasses_chain")


SILVER = np.array([[.42, .48, .60], [.66, .73, .84], [.86, .91, .97], [.97, .99, 1], [1, 1, 1]], "f4")
BAMBOO = np.array([[.36, .20, .12], [.60, .38, .22], [.83, .62, .40], [.95, .82, .62], [1, .95, .84]], "f4")
HAND, HUB = np.array([238.0, 654.0]), np.array([300.0, 214.0])  # the pole runs from her fist to the middle of the canopy


class Canopy:
    """An open umbrella seen from the inside: every pixel gets its place on the cloth (which panel, how far out)."""
    def __init__(self, s, ribs, scallop, rx=228, ry=206, shift=.09):
        self.s, self.ribs, self.rx, self.ry = s, ribs, rx, ry
        ax = HUB - HAND
        ax = ax / np.hypot(*ax)
        self.up, self.right = ax, np.array([-ax[1], ax[0]])
        self.mid = HUB - ax * shift * ry
        self.h = np.array([0, -shift])
        X, Y = s.xx / s.s + s.o[0] - self.mid[0], s.yy / s.s + s.o[1] - self.mid[1]
        u, v = (X * self.right[0] + Y * self.right[1]) / rx, -(X * ax[0] + Y * ax[1]) / ry
        du, dv = u - self.h[0], v - self.h[1]
        self.th = np.arctan2(dv, du)
        r = np.maximum(np.hypot(du, dv), 1e-5)
        hd = (self.h[1] * dv) / r
        edge = -hd + np.sqrt(np.maximum(hd * hd + 1 - self.h[1] ** 2, 0))
        f = (self.th / (2 * np.pi) + 1) * ribs + .5
        self.panel, self.frac = np.floor(f).astype(int) % ribs, f - np.floor(f)
        self.scallop = scallop
        self.rho = r / (edge * (1 - scallop * np.sin(np.pi * self.frac)))
        self.reach = edge

    def at(self, rho, th):
        """Figure position of a point on the cloth."""
        d = np.array([np.cos(th), np.sin(th)])
        hd = self.h @ d
        q = self.h + d * rho * (-hd + np.sqrt(hd * hd + 1 - self.h @ self.h))
        return self.mid + self.right * q[0] * self.rx - self.up * q[1] * self.ry

    def rib(self, i):
        return 2 * np.pi * (i - .5) / self.ribs


def band(x, a, b, soft):
    return np.clip((x - a) / soft + .5, 0, 1) * np.clip((b - x) / soft + .5, 0, 1)


def flower(s, c, r, turn, col, al, heart=(1, .86, .55)):
    q, rr = s.px(c), r * s.s
    W = s.window(q, q, rr * 1.3)
    u, v = s.xx[W] - q[0], s.yy[W] - q[1]
    th, d = np.arctan2(v, u) + turn, np.hypot(u, v) / rr
    pet = np.abs(np.cos(th * 2.5)) ** .55 * (1 - .10 * np.clip(np.abs(np.cos(th * 2.5)) - .93, 0, 1) / .07)
    m = np.clip((pet - d) * rr * .7 + .5, 0, 1)
    shade = np.clip(.80 + .30 * d, 0, 1)[..., None]
    s.over(np.array(col, "f4") * shade + (1 - shade) * np.array(heart, "f4"), m * al, W)
    s.over(np.broadcast_to(np.array(heart, "f4"), (*d.shape, 3)), np.clip((.17 - d) * rr + .5, 0, 1) * al, W)


def pole(s, ramp, r, top, low, hook):
    ax = (HUB - HAND) / np.hypot(*(HUB - HAND))
    a, b = HUB + ax * top, HAND - ax * low
    s.wire([a, b], r, ramp)
    if hook:
        q, w = [], -np.array([-ax[1], ax[0]])  # a crook that turns outwards
        for t in np.linspace(0, np.pi * 1.05, 26):
            q.append(b - ax * np.sin(t) * 15 + w * (1 - np.cos(t)) * 12)
        s.wire(np.vstack([[b + ax * 30], q]), np.append(r * 1.9, np.linspace(r * 1.9, r * 1.7, 26)), ramp)
        s.wire([b + ax * 29, b + ax * 33], r * 2.2, SILVER)


def clearbrella():
    s = Sheet(48, 0, 560, 470)
    c = Canopy(s, 8, .055)
    inside = np.clip((1 - c.rho) * 160 + .5, 0, 1)
    white, sky, lilac = (np.array(v, "f4") for v in ([1, 1, 1], [.78, .92, 1], [.93, .86, 1]))
    m = (.5 + .5 * np.sin(c.th * 2 + 1.1))[..., None]
    s.over(sky * m + lilac * (1 - m), inside * (.13 + .15 * np.clip(c.rho, 0, 1) ** 3))
    # each panel is a gore of clear film with its own reflections
    face = .55 + .45 * np.cos(2 * np.pi * (c.panel + .5) / 8 - np.pi * 1.25)
    gleam = band(c.frac, .14, .34, .12) * band(c.rho, .42, .90, .3) * .34 + band(c.frac, .40, .44, .04) * band(c.rho, .50, .82, .2) * .26
    s.over(white, inside * gleam * (.35 + .65 * face))
    low = band(c.frac, .70, .92, .12) * band(c.rho, .12, .97, .2) * .12
    s.over(np.array([.55, .70, .92], "f4"), inside * low)
    s.over(np.array([.80, .92, 1], "f4"), inside * band(c.rho, .945, 1.2, .006) * .62)
    s.over(white, inside * band(c.rho, .987, 1.2, .006) * .95)
    s.over(white, inside * band(c.rho, .937, .945, .004) * .8)
    for i in range(8):  # a printed ring of small white flowers
        for j, (f, rho, r) in enumerate([(.5, .80, 8.4), (.24, .835, 5), (.76, .835, 5), (.37, .875, 2.8), (.63, .875, 2.8), (.10, .885, 2.4), (.90, .885, 2.4)]):
            flower(s, c.at(rho, c.rib(i) + f * 2 * np.pi / 8), r, i * 1.3 + j, (1, 1, 1), .82, (.72, .87, 1))
    ax = c.up
    run = HUB - ax * 74
    for i in range(8):
        th = c.rib(i)
        s.wire([c.at(.52, th), run], .5, SILVER)
    for i in range(8):
        th = c.rib(i)
        s.wire([c.at(t, th) for t in np.linspace(.02, 1.0, 16)], .8, SILVER)
        s.ball(c.at(1.015, th), 2.1, SILVER)
    rng = np.random.default_rng(5)
    for _ in range(120):  # rain on the film
        p, r = c.at(np.sqrt(rng.uniform(.03, .82)), rng.uniform(0, 2 * np.pi)), rng.choice([.9, 1.2, 1.7, 2.5], p=[.35, .35, .2, .1])
        q, rr = s.px(p), r * s.s
        W = s.window(q, q, rr * 1.4)
        u, v = (s.xx[W] - q[0]) / rr, (s.yy[W] - q[1]) / (rr * 1.18)
        d = np.hypot(u, v)
        on = np.clip((1 - d) * rr + .5, 0, 1)
        s.over(np.array([.62, .78, .96], "f4"), on * (.16 + .42 * np.clip(-v * .7 + d * .5, 0, 1)), W)
        s.over(white, on * np.clip(.9 * band(d, .72, 1.1, .2) * (v > -.1) + np.exp(-((u + .3) ** 2 + (v + .35) ** 2) / .05), 0, 1), W)
    s.ball(HUB, 4.4, SILVER)
    s.ball(run, 3.6, SILVER)
    s.save("clearbrella_top")
    p = Sheet(180, 190, 330, 790)
    pole(p, SILVER, 1.75, 2, 78, True)
    p.save("clearbrella_pole")


def paperbrella():
    """The bare canopy with its bamboo; the painter lays the blossoms on top (see oilpaper.py)."""
    n = 28
    s = Sheet(48, 0, 560, 470)
    c = Canopy(s, n, .010)
    inside = np.clip((1 - c.rho) * 160 + .5, 0, 1)
    ivory, blush, rose, wine = (np.array(v, "f4") for v in ([1, .965, .90], [1, .86, .85], [.93, .56, .60], [.62, .17, .24]))
    k = np.clip(c.rho, 0, 1)[..., None]
    paper = np.where(k < .62, ivory + (blush - ivory) * (k / .62) ** 1.4, blush + (rose - blush) * np.clip((k - .62) / .34, 0, 1) ** 1.3)
    paper = paper * (1 - .10 * np.abs(c.frac - .5) * 2)[..., None]  # the paper sags a little between two ribs
    paper = paper * (.965 + .045 * np.cos(c.th + np.pi * .75))[..., None]  # lit from the upper left
    glow = np.exp(-((c.rho - .28) / .34) ** 2)[..., None] * .22
    paper = paper + (np.array([1, .95, .80], "f4") - paper) * glow
    s.over(paper.clip(0, 1), inside)
    s.over(wine, inside * band(c.rho, .968, 1.2, .005))
    s.over(np.array([.98, .82, .52], "f4"), inside * band(c.rho, .950, .960, .004))
    s.over(np.array([.98, .82, .52], "f4"), inside * band(c.rho, .30, .306, .004) * .9)
    rng = np.random.default_rng(12)
    bark = np.array([[.30, .13, .13], [.45, .22, .20], [.58, .33, .28], [.70, .46, .38], [.8, .6, .5]], "f4")
    for a0, way in ((2.75, 1), (1.05, -1), (4.35, 1), (5.75, -1)):  # four plum branches painted on the paper
        path = [c.at(.93 - .36 * t + .05 * np.sin(t * 7), a0 + way * .85 * t) for t in np.linspace(0, 1, 26)]
        s.wire(path, np.linspace(1.5, .45, 26), bark, edge=.2)
        for j in (7, 13, 19):
            q0 = path[j]
            out = c.at(min(.92, .93 - .36 * j / 25 + rng.choice([-.17, .15])), a0 + way * (.85 * j / 25 + .16))
            s.wire([q0, (q0 + out) / 2 + rng.uniform(-3, 3, 2), out], [.7, .5, .35], bark, edge=.2)
            flower(s, out, rng.uniform(4.6, 6.2), rng.uniform(0, 6), (.98, .80, .83), .96, (.80, .24, .34))
        for j in (3, 6, 10, 12, 16, 20, 23, 25):
            off = rng.uniform(-6, 6, 2)
            big = rng.uniform(5.2, 9.2)
            flower(s, path[j] + off, big, rng.uniform(0, 6), [(1, .90, .90), (.96, .66, .72), (.86, .36, .46)][rng.integers(0, 3)], .97, (.72, .16, .28))
        for _ in range(9):  # loose petals and buds
            q = c.at(rng.uniform(.45, .92), a0 + way * rng.uniform(-.1, 1.0))
            s.ball(q, rng.uniform(1.0, 1.9), np.array([[.70, .22, .32], [.86, .42, .50], [.95, .66, .70], [1, .85, .86], [1, .95, .95]], "f4"))
    run = HUB - c.up * 66
    for i in range(n):
        th = c.rib(i)
        s.wire([c.at(t, th) for t in np.linspace(.03, .985, 12)], np.linspace(1.15, .75, 12), BAMBOO)
    for i in range(n):
        s.wire([c.at(.46, c.rib(i)), run], .62, BAMBOO)
    ring = [c.at(.46, a) for a in np.linspace(0, 2 * np.pi, 80, endpoint=False)]
    s.wire(ring, .7, np.array([[.45, .08, .12], [.72, .16, .22], [.88, .30, .34], [.96, .55, .55], [1, .8, .8]], "f4"), closed=True)
    s.ball(HUB, 6.2, BAMBOO)
    s.ball(run, 5, BAMBOO)
    s.save("paperbrella_top")
    p = Sheet(180, 190, 330, 800)
    pole(p, BAMBOO, 2.1, 2, 96, False)
    ax = c.up
    end = HAND - ax * 96
    p.wire([HAND - ax * 40, end], 2.7, BAMBOO)
    p.ball(end, 3.6, GOLD)
    red = np.array([[.36, .05, .09], [.62, .11, .17], [.82, .22, .28], [.95, .5, .5], [1, .8, .8]], "f4")
    q = [end + np.array([0, 1.0]) * v + np.array([1.8 * np.sin(v / 7), 0]) for v in np.linspace(2, 20, 12)]
    p.wire(q, .7, red)
    p.ball(q[-1], 2.6, red)
    for d in np.linspace(-1, 1, 11):
        p.wire([q[-1] + (d * .8, 1), q[-1] + (d * 2.7, 12), q[-1] + (d * 3.1, 25 - 2 * d * d)], .5, red)
    p.save("paperbrella_pole")


SAPPHIRE = np.array([[.10, .22, .50], [.28, .50, .84], [.55, .78, .98], [.82, .94, 1], [1, 1, 1]], "f4")


def crescent(s, c, r, cut, shift, turn=0.0, W=(slice(None), slice(None))):
    """Moon of radius r at c; the bite of radius `cut` sits `shift` away from the middle, `turn` radians from straight up."""
    c = np.array(c, "f4")
    b = c + shift * np.array([np.sin(turn), -np.cos(turn)])
    return np.clip(s.disc(c, r, W) - s.disc(b, cut, W), 0, 1)


def small_moon(s, c, r, cut, shift, turn, bevel):
    W = s.around([(c[0] - r, c[1] - r), (c[0] + r, c[1] + r)])
    s.metal(crescent(s, c, r, cut, shift, turn, W), bevel, W=W)


def fivestar(c, r, turn=0.0, inner=.46):
    return [(c[0] + np.sin(a + turn) * d, c[1] - np.cos(a + turn) * d) for a, d in ((i * np.pi / 5, r if i % 2 == 0 else r * inner) for i in range(10))]


def drop(c, w, h):
    t = np.linspace(0, 2 * np.pi, 14, endpoint=False)
    return [(c[0] + w * np.sin(a) * np.sin(a / 2) ** .9, c[1] - h * np.cos(a)) for a in t]


def chain(s, pts, step=1.7, r=.32, bead=.62, pearls=0):
    p = np.asarray(pts, "f4")
    L = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
    at = np.arange(0, L[-1] + .01, step)
    q = np.stack([np.interp(at, L, p[:, 0]), np.interp(at, L, p[:, 1])], 1)
    s.wire(q, r)
    for i, z in enumerate(q):
        if pearls and i % pearls == pearls // 2:
            s.ball(z, bead * 2.1, PEARL)
        elif i % 2 == 0:
            s.ball(z, bead)


def swag(a, b, sag, n=40):
    t = np.linspace(0, 1, n)[:, None]
    return np.array(a, "f4") * (1 - t) + np.array(b, "f4") * t + np.array([0, 1.0]) * sag * 4 * t * (1 - t)


MOONSTONE = np.array([[.38, .52, .80], [.62, .78, .97], [.84, .93, 1], [.97, .99, 1], [1, 1, 1]], "f4")


def spiral(c, r, turns, a0, way, n=46):
    t = np.linspace(0, 1, n)
    rr, a = r * (1 - t) ** .85, a0 + way * turns * 2 * np.pi * t
    return np.stack([c[0] + rr * np.cos(a), c[1] + rr * np.sin(a)], 1)


def moonback():
    """The great golden crescent that stands behind her, open towards the upper right."""
    s = Sheet(20, 0, 822, 760, ss=3)
    c, r, cut, shift, turn = np.array([421.0, 356.0]), 344.0, 300.0, 82.0, np.deg2rad(17)
    up = np.array([np.sin(turn), -np.cos(turn)])
    b = c + up * shift
    m = crescent(s, c, r, cut, shift, turn)
    edge = lambda a: c + r * np.array([np.sin(a), -np.cos(a)])  # a: angle from straight up, clockwise
    def across(a, f):
        """Point on the body at angle a, f from the outer rim (0) to the inner one (1)."""
        d = np.array([np.sin(a), -np.cos(a)])
        k = shift * (d @ up)
        q = k + np.sqrt(max(k * k + cut * cut - shift * shift, 0))
        return c + d * (r + (q - r) * f), r - q
    # soft light around it
    halo = cv2.GaussianBlur(cv2.resize(m, None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA), (0, 0), 14)
    s.over(np.array([1, .88, .58], "f4") * np.ones((*s.shape, 1), "f4"), np.clip(cv2.resize(halo, s.shape[::-1]) * .62, 0, .5))
    # engraving: rows of fine lines and dots cut into the face
    rel = np.zeros(s.shape, "f4")
    q0, q1 = s.px(c), s.px(b)
    do, di = r - np.hypot(s.xx - q0[0], s.yy - q0[1]) / s.s, np.hypot(s.xx - q1[0], s.yy - q1[1]) / s.s - cut
    line = lambda d, at, w: np.clip(1 - np.abs(d - at) / w, 0, 1)
    rel -= 1.1 * line(do, 9.5, 1.0) + 1.1 * line(di, 8.5, 1.0) + .7 * line(do, 13.2, .7) + .7 * line(di, 12, .7)
    face = np.clip(np.minimum(do - 14, di - 13) / 1.5, 0, 1)
    ang = np.arctan2(s.xx - q0[0], -(s.yy - q0[1]))
    s.metal(m, 5.0, relief=rel)
    lo, hi = turn + np.pi - 2.0, turn + np.pi + 2.0
    dark = np.array([.42, .25, .10], "f4")
    s.over(dark * np.ones((*s.shape, 1), "f4"), m * face * .15)
    sheen = np.exp(-(((ang - (turn - np.pi * .62) + np.pi) % (2 * np.pi) - np.pi) / .34) ** 2) + .8 * np.exp(-(((ang - (turn + np.pi * .56) + np.pi) % (2 * np.pi) - np.pi) / .22) ** 2)
    s.over(np.array([1, .95, .78], "f4") * np.ones((*s.shape, 1), "f4"), m * sheen * (.34 - .12 * face))  # long soft reflections
    # a raised vine that winds from horn to horn, a tendril curling in every bend and leaves along it
    waves, A = 9, np.linspace(lo + .06, hi - .06, 700)
    phase = (A - A[0]) / (A[-1] - A[0]) * waves * np.pi
    mids, wide = zip(*(across(x, .5) for x in A))
    mids, wide = np.array(mids), np.array(wide)
    free = np.maximum(wide - 27, 0)
    rad = np.stack([np.sin(A), -np.cos(A)], 1)
    vine = mids + rad * (free * .30 * np.sin(phase))[:, None]
    leaf = lambda p, d, l, w: s.cast([p + d * l * t + np.array([-d[1], d[0]]) * w * k * np.sin(np.pi * t ** .8) for t, k in [(x, 1) for x in np.linspace(0, 1, 9)] + [(x, -1) for x in np.linspace(1, 0, 9)][1:-1]], .9)
    tan = np.gradient(vine, axis=0)
    tan /= np.hypot(*tan.T)[:, None]
    for i in range(waves):
        j = int(np.argmin(np.abs(phase - (i + .5) * np.pi)))
        rr = free[j] * .40
        if rr < 3:
            continue
        sg = 1 if i % 2 == 0 else -1
        e = int(np.argmin(np.abs(phase - (i + .16) * np.pi)))
        n0 = np.array([-tan[e][1], tan[e][0]])
        n0 = n0 if n0 @ rad[e] * -sg > 0 else -n0
        o = vine[e] + n0 * rr
        a0 = np.arctan2(-n0[1], -n0[0])
        way = 1 if np.array([-np.sin(a0), np.cos(a0)]) @ tan[e] > 0 else -1
        q = spiral(o, rr, 1.75, a0, way, 60)
        s.wire(q, np.linspace(1.7, .6, len(q)))
        s.ball(o, max(rr * .15, 1.1))
        for t, side in ((.18, 1), (.40, -1), (.62, 1), (.84, -1)):
            k = min(int(np.argmin(np.abs(phase - (i + t) * np.pi))), len(A) - 1)
            n = np.array([-tan[k][1], tan[k][0]]) * side
            d = tan[k] * .72 + n * .70
            leaf(vine[k], d / np.hypot(*d), rr * .52, rr * .15)
    s.wire(vine[::4], np.interp(free[::4], [0, 40, 100], [.5, 1.2, 1.9]))
    # stones set along the broad middle
    for i, a in enumerate(np.linspace(turn + np.pi - 1.16, turn + np.pi + 1.16, 9)):
        p, wide = across(a, .115)
        k = 6.6 - abs(i - 4) * .5
        s.cast([p + (np.cos(t) * (k + 2.4), np.sin(t) * (k + 2.4)) for t in np.linspace(0, 2 * np.pi, 40, endpoint=False)], 1.8)
        s.ball(p, k, MOONSTONE)
        for t in np.linspace(0, 2 * np.pi, 12, endpoint=False):
            s.ball(p + np.array([np.cos(t), np.sin(t)]) * (k + 3.6), .95)
    # small beads along the outer rim
    for a in np.linspace(lo - .28, hi + .28, 118):
        p, wide = across(a, 0)
        if wide > 9:
            s.ball(p, 1.5)
    # stars, drops and little moons that hang from the horns on fine chains
    for a, f, long, kind in ((hi - .06, .9, 78, 1), (hi - .24, .95, 46, 0), (hi - .44, .97, 104, 2), (1.82, .02, 62, 2), (2.02, .02, 104, 0), (2.22, .02, 58, 1), (-1.98, .02, 60, 2), (-2.2, .02, 112, 0)):
        p, _ = across(a, f)
        chain(s, [p, p + (0, long)], step=2.2, r=.42, bead=.85, pearls=13)
        e = p + (0, long)
        s.ball(e, 1.6)
        if kind == 0:
            s.cast(fivestar(e + (0, 11), 10), 2.6)
        elif kind == 1:
            small_moon(s, e + (0, 11), 10, 8.6, 4.2, -.7, 1.8)
            s.gem(drop(e + (0, 29), 2.6, 4.4), SAPPHIRE)
        else:
            s.gem(drop(e + (0, 11), 4.6, 8.2), SAPPHIRE)
    for p, k in ((across(lo - .30, .5)[0], 9), (across(turn + np.pi - .62, .12)[0], 12), (across(turn + np.pi + .72, .2)[0], 10), (c + r * np.array([np.sin(hi + .30), -np.cos(hi + .30)]), 8)):
        q, R_ = s.px(p), k * s.s
        W = s.window(q, q, R_ * 1.6)
        u, v = (s.xx[W] - q[0]) / R_, (s.yy[W] - q[1]) / R_
        g = np.exp(-(u * 7) ** 2 - (v * 1.7) ** 2) + np.exp(-(u * 1.7) ** 2 - (v * 7) ** 2) + .4 * np.exp(-(u * u + v * v) * 5)
        s.over(np.array([1, .99, .93], "f4") * np.ones((*g.shape, 1), "f4"), np.clip(g, 0, 1), W)
    s.save("moonback")


def moonbrow():
    s = Sheet(340, 130, 502, 236)
    for d in (-1, 1):
        x = lambda v: 421 + d * v
        chain(s, swag((x(56), 170.5), (x(8), 176), 5), pearls=9)
        chain(s, swag((x(54), 176), (x(26), 180), 6.5), step=1.5, r=.26, bead=.5)
        chain(s, swag((x(26), 180), (x(3), 187), 4.5), step=1.5, r=.26, bead=.5)
        for v, y in ((26, 180.6), (44, 179.6)):
            chain(s, [(x(v), y), (x(v), y + 4)], step=1.4, r=.24, bead=.42)
            s.gem(drop((x(v), y + 7.4), 1.9, 3.0), SAPPHIRE)
    small_moon(s, (421, 177.5), 10.2, 8.7, 4.4, 0, 1.5)
    s.ball((421, 174.4), 4.5)
    s.ball((421, 174.4), 3.6, MOONSTONE)
    for v in (-6.6, 0, 6.6):
        s.ball((421 + v, 185.2 - abs(v) * .42), .75, PEARL)
    chain(s, [(421, 188), (421, 191.4)], step=1.2, r=.26, bead=.45)
    s.gem(drop((421, 197.6), 3.3, 5.6), SAPPHIRE)
    s.ball((421, 191.6), .95)
    s.save("moonbrow")


def petal(c, a, l, w, tip=.55):
    """A leaf-shaped outline starting at c and pointing to a (radians, 0 = up)."""
    d, n = np.array([np.sin(a), -np.cos(a)]), np.array([np.cos(a), np.sin(a)])
    t = np.linspace(0, 1, 16)
    h = w * np.sin(np.pi * t ** tip) * (1 - .12 * t)
    q = np.array(c) + d * (l * t)[:, None]
    return np.vstack([q + n * h[:, None], (q - n * h[:, None])[::-1][1:-1]])


def huadian():
    """A flower painted on her brow."""
    s = Sheet(360, 140, 482, 280, ss=8)
    red, wine, gold = (np.array(v, "f4") for v in ([.93, .27, .30], [.66, .06, .14], [.95, .74, .36]))
    def paint(pts, inner, outer, c, r, al=.96):
        W = s.around(pts)
        q = s.px(c)
        k = np.clip(np.hypot(s.xx[W] - q[0], s.yy[W] - q[1]) / (r * s.s), 0, 1)[..., None]
        s.over(inner * (1 - k) + outer * k, cv2.GaussianBlur(s.poly(pts, W), (0, 0), .9) * al, W)
    o = np.array([421, 191.5])
    for a, l, w in ((-1.12, 11.5, 2.5), (1.12, 11.5, 2.5), (-.62, 15, 3.1), (.62, 15, 3.1), (0, 19, 3.7)):
        paint(petal(o - [0, .5], a, l + 1.5, w + 1.0), gold, gold, o, 20)
        paint(petal(o - [0, 1.2], a, l, w), wine, red, o, l)
    for a, l in ((-.62, 8), (.62, 8), (0, 10.5)):  # fine gold veins
        d = np.array([np.sin(a), -np.cos(a)])
        s.wire([o + d * 3, o + d * l], [.42, .16])
    s.ball(o + [0, .6], 1.7)
    for y, r in ((3.9, 1.15), (6.9, .8)):
        s.ball(o + [0, y], r, np.vstack([wine, wine, red, red, [1, .8, .8]]))
    for y, r in ((-22.6, 1.05), (-25.4, .7)):
        s.ball(o + [0, y], r)
    for d in (-1, 1):
        for v, y in ((13.4, -7.8), (8.6, -16.2)):
            s.ball(o + [d * v, y], .8)
    s.save("huadian")


ALL = dict(huadian=huadian, moonback=moonback, moonbrow=moonbrow, glasses=glasses, clearbrella=clearbrella, paperbrella=paperbrella)
if __name__ == "__main__":
    for n in sys.argv[1:] or ALL:
        ALL[n]()
