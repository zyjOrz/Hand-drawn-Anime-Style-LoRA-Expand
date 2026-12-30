"""Three more pieces drawn with code: the crystal crown, the butterfly mask and the starlit microphone.  usage: regalia.py [name...]"""
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from drawn import GOLD, MOONSTONE, PEARL, SAPPHIRE, SILVER, Sheet, chain, drop, fivestar, small_moon, swag, tone

ICE = np.array([[.36, .46, .82], [.56, .72, .97], [.78, .90, 1], [.94, .98, 1], [1, 1, 1]], "f4")
RUBY = np.array([[.30, .02, .08], [.62, .05, .14], [.88, .16, .22], [1, .62, .58], [1, 1, 1]], "f4")
ROSEGOLD = np.array([[.40, .18, .22], [.68, .38, .42], [.93, .66, .66], [1, .88, .86], [1, .99, .97]], "f4")


def spire(s, foot, lean, long, wide, seed=0):
    """A clear crystal: three long faces that meet in a point, brighter towards the tip."""
    up, side = np.array([np.sin(lean), -np.cos(lean)]), np.array([np.cos(lean), np.sin(lean)])
    P = lambda x, y: tuple(np.array(foot, "f4") + side * x * wide + up * y * long)
    tip, neck = P(.10, 1), .70 + .06 * np.sin(seed * 2.1)
    faces = [([P(-.78, 0), P(-1, neck - .05), P(-.32, neck + .04), P(-.26, 0)], .80), ([P(-.26, 0), P(-.32, neck + .04), P(.42, neck - .02), P(.34, 0)], .60), ([P(.34, 0), P(.42, neck - .02), P(1, neck - .09), P(.78, 0)], .38),
             ([P(-1, neck - .05), tip, P(-.32, neck + .04)], .94), ([P(-.32, neck + .04), tip, P(.42, neck - .02)], .76), ([P(.42, neck - .02), tip, P(1, neck - .09)], .50)]
    rim = [P(-.78, 0), P(-1, neck - .05), tip, P(1, neck - .09), P(.78, 0)]
    for q, t in faces:
        W = s.around(q)
        v = ((s.xx[W] / s.s + s.o[0] - foot[0]) * up[0] + (s.yy[W] / s.s + s.o[1] - foot[1]) * up[1]) / long
        g = t + .16 * (v - .5) + .10 * np.sin(v * 9 + seed)
        s.over(tone(g, ICE), s.poly(q, W) * np.clip(.66 + .22 * (1 - v) + .10 * t, 0, .95), W)
    s.wire(rim, .34, ICE * np.array([.72, .74, .9], "f4"), closed=True)
    for a, b, r in ((P(-.26, 0), P(-.32, neck + .04), .22), (P(.34, 0), P(.42, neck - .02), .20), (P(-.32, neck + .04), tip, .24), (P(.42, neck - .02), tip, .20), (P(-1, neck - .05), P(-.32, neck + .04), .18), (P(-.32, neck + .04), P(.42, neck - .02), .18), (P(.42, neck - .02), P(1, neck - .09), .18)):
        s.wire([a, b], r, np.ones((5, 3), "f4"))
    a, b = P(-.62, neck * .25), P(-.68, neck * .82)  # a long gleam
    s.wire([a, b], .5, np.ones((5, 3), "f4"))


def glint(s, c, r):
    for a in (0, np.pi / 2):
        d = np.array([np.cos(a), np.sin(a)]) * r
        s.wire([np.array(c) - d, np.array(c), np.array(c) + d], [.06, r * .14, .06], np.ones((5, 3), "f4"))


def crystal():
    s = Sheet(330, 20, 512, 170, ss=6)
    foot = lambda x: (421 + x, 137 - (x / 56) ** 2 * 13)
    for x, lean, long, wide in ((-51, -.46, 27, 4.4), (51, .46, 27, 4.4), (-45, -.36, 41, 5.4), (45, .36, 41, 5.4), (-24, -.20, 41, 5.0), (24, .20, 41, 5.0), (-10, -.09, 48, 5.0), (10, .09, 48, 5.0), (-34, -.27, 60, 6.6), (34, .27, 60, 6.6), (0, 0, 84, 8.8)):
        spire(s, foot(x), lean, long, wide, x)
    for x, lean, long, wide in ((-41, -.55, 17, 3.2), (41, .55, 17, 3.2), (-28, -.05, 20, 3.4), (28, .05, 20, 3.4), (-16, -.32, 24, 3.8), (16, .32, 24, 3.8), (-6, .2, 22, 3.4), (6, -.2, 22, 3.4)):
        spire(s, foot(x), lean, long, wide, x + 3)
    arc = lambda dy, w=57: [(421 + x, 137 + dy - (x / 56) ** 2 * 13) for x in np.linspace(-w, w, 60)]
    s.wire(arc(1.2), 1.7, SILVER)
    s.wire(arc(7.4, 55), 1.15, SILVER)
    for i, x in enumerate(np.linspace(-50, 50, 21)):
        y = foot(x)[1] + 4.4
        s.ball((421 + x, y), 1.75, PEARL) if i % 2 else s.gem(drop((421 + x, y), 1.8, 2.6), SAPPHIRE)
    for d in (-1, 1):  # silver scrolls and two strings of drops in front
        for a, b, sag in ((3, 27, 5), (27, 51, 4)):
            chain(s, swag((421 + d * a, foot(a)[1] + 8.4), (421 + d * b, foot(b)[1] + 8.4), sag), step=1.5, r=.26, bead=.55)
            m = (a + b) / 2
            s.gem(drop((421 + d * m, foot(m)[1] + 8.4 + sag + 3.4), 1.6, 2.9), ICE)
    s.cast(drop((421, 146), 5.4, 7.6), 1.3, SILVER)
    s.gem(drop((421, 146.6), 3.7, 5.6), SAPPHIRE)
    for c, r in (((421.6, 62), 6), ((384, 82), 4), ((459, 86), 3.4), ((406, 104), 2.6), ((440, 112), 2.4)):
        glint(s, c, r)
    s.save("crystal")


def curve(p, n=12):
    from scipy.interpolate import CubicSpline
    p = np.array(p, "f4")
    d = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
    return CubicSpline(d, p)(np.linspace(0, d[-1], n * len(p))).astype("f4")


def fairymask():
    s = Sheet(320, 140, 522, 290, ss=7)
    INK = np.array([[.05, .02, .09], [.17, .06, .22], [.36, .13, .38], [.66, .34, .60], [.98, .86, .95]], "f4")
    for d in (-1, 1):
        X = lambda p: np.array([(421 + d * x * .90, 220 + (y - 220) * .86) for x, y in p], "f4")
        upper = curve([(3, 214), (9, 203), (22, 193), (40, 181), (60, 170), (78, 163), (87, 166), (86, 180), (79, 194), (73, 206), (67, 217)])
        lower = curve([(67, 217), (72, 228), (70, 242), (60, 252), (47, 253), (35, 247), (25, 239), (14, 231), (5, 224), (3, 214)])
        wing = X(np.vstack([upper, lower[1:-1]]))
        t = np.linspace(0, 2 * np.pi, 80, endpoint=False)
        cx, cy = 25.2, 224.6
        eye = X([(cx + 18.6 * np.cos(z) * (1 + .06 * np.cos(z)), cy + (13.8 if np.sin(z) < 0 else 12.2) * np.sin(z) - 2.4 * np.cos(z) - 1.0 * np.cos(z) ** 2) for z in t])
        W = s.around(wing)
        m = np.clip(s.poly(wing, W) - s.poly(eye, W), 0, 1)
        px, py = (s.xx[W] / s.s + s.o[0] - 421) * d / .90, (s.yy[W] / s.s + s.o[1] - 220) / .86 + 220
        far = np.hypot(px - 8, py - 216) / 82
        inside = cv2.distanceTransform((m > .5).astype("u1"), cv2.DIST_L2, 5) / s.s
        tint = .30 + .34 * np.exp(-((far - .42) / .24) ** 2) - .26 * np.exp(-inside / 2.6) + .05 * np.sin(px * .5 + py * .3)
        s.over(tone(tint, INK), cv2.GaussianBlur(m, (0, 0), .9) * np.clip(.98 - .22 * np.exp(-((far - .45) / .25) ** 2), 0, 1), W)
        for a, b, bend in (((12, 206), (84, 168), -4), ((28, 207.5), (82, 188), -2), ((40, 211), (74, 205), -1), ((43, 224), (71, 232), 1), ((36, 234), (60, 251), 2), ((24, 235.6), (40, 249), 1)):  # veins
            q = np.array([(a[0] + (b[0] - a[0]) * v, a[1] + (b[1] - a[1]) * v + bend * np.sin(np.pi * v)) for v in np.linspace(0, 1, 24)])
            s.wire(X(q), np.linspace(.52, .26, 24))
        for a, b in (((55, 181), (62, 196)), ((66, 175), (74, 190)), ((56, 207), (62, 196)), ((58, 228), (54, 246)), ((44, 190), (50, 203))):  # cross veins
            s.wire(X([a, ((a[0] + b[0]) / 2 + 2, (a[1] + b[1]) / 2), b]), .22)
        s.wire(wing, .92, closed=True)
        s.wire(eye, .84, closed=True)
        for v in np.linspace(.36, .97, 9):  # a hem of small pearls just inside the rim
            i = int(v * (len(upper) - 1))
            p = upper[i] + (np.array([30, 212]) - upper[i]) * .085
            s.ball(X([p])[0], 1.0 if i % 2 else .8, PEARL)
        for p, w, h in (((71, 176), 2.6, 4.2), ((62, 187.5), 1.8, 3), ((63, 240), 2.2, 3.4), ((52, 246), 1.5, 2.4)):
            s.cast(drop(X([p])[0], w + .9, h + 1.1), .7)
            s.gem(drop(X([p])[0], w, h), RUBY)
        s.wire(X(curve([(2, 205), (5, 196), (11, 188), (18, 185), (20, 188), (17, 190)], 8)), np.linspace(.6, .3, 48))  # feelers
        chain(s, swag(X([(64, 252)])[0], X([(47, 254)])[0], 6), step=1.4, r=.2, bead=.42)
        s.gem(drop(X([(55.5, 262.5)])[0], 1.7, 3.0), RUBY)
    s.cast(drop((421, 213), 3.8, 9.6), 1.2)
    s.gem(drop((421, 214.4), 2.4, 5.4), RUBY)
    s.ball((421, 202.6), 1.8)
    s.save("fairymask")


def mic():
    """Held like the wand: the handle runs through her closed hand."""
    s = Sheet(170, 440, 306, 750, ss=5)
    a, b = np.array([240.2, 704.0]), np.array([229.0, 548.0])  # foot and neck of the handle
    ax = (b - a) / np.hypot(*(b - a))
    sd = np.array([-ax[1], ax[0]]) * -1
    P = lambda x, y: tuple(a + sd * x + ax * y)
    L = np.hypot(*(b - a))
    body = [P(-4.6, 0), P(-5.8, L * .4), P(-8.8, L * .93), P(-9.4, L), P(9.4, L), P(8.8, L * .93), P(5.8, L * .4), P(4.6, 0)]
    W = s.around(body)
    m = s.poly(body, W)
    rx, ry = s.xx[W] / s.s + s.o[0] - a[0], s.yy[W] / s.s + s.o[1] - a[1]
    u, v = rx * sd[0] + ry * sd[1], (rx * ax[0] + ry * ax[1]) / L
    w = np.interp(v, [0, .4, .93, 1], [4.6, 5.8, 8.8, 9.4])
    r = np.clip(u / w, -1, 1)
    glit = np.random.default_rng(5).random(m.shape)
    glit = cv2.GaussianBlur((glit > .9975).astype("f4"), (0, 0), 1.4) * 7
    PINK = np.array([[.44, .22, .44], [.74, .44, .66], [.98, .72, .86], [1, .90, .96], [1, 1, 1]], "f4")
    s.over(tone(.62 - .34 * r ** 2 - .10 * r + .42 * np.exp(-((r + .42) / .16) ** 2) + glit * .4, PINK), cv2.GaussianBlur(m, (0, 0), .8), W)
    s.wire(body, .35, PINK * .55, closed=True)
    for y, wd, rr in ((0, 5.4, 2.0), (L * .08, 5.4, .9), (L * .90, 9.2, 1.1), (L, 11, 2.6)):
        s.wire([P(-wd, y), P(0, y - .8), P(wd, y)], rr, SILVER)
    s.cast(fivestar(P(0, L * .81), 7.0), 1.6)
    c, R = np.array(P(0, L + 21.5)), 22.0                          # the head: a silver net over a round grille
    q = [(c[0] + R * np.sin(t), c[1] - R * 1.06 * np.cos(t)) for t in np.linspace(0, 2 * np.pi, 80, endpoint=False)]
    W = s.around(q)
    m = s.poly(q, W)
    u, v = (s.xx[W] / s.s + s.o[0] - c[0]) / R, (s.yy[W] / s.s + s.o[1] - c[1]) / (R * 1.06)
    z = np.sqrt(np.clip(1 - u * u - v * v, 0, 1))
    lon, lat = np.arctan2(u, z + 1e-3), np.arcsin(np.clip(v, -1, 1))
    net = np.maximum(np.cos((lon + lat) * 13), np.cos((lon - lat) * 13)) ** 1
    t = .30 + .42 * (.35 * z - .5 * u - .62 * v) + .26 * np.clip(net * 3 - 1.7, 0, 1) - .10
    s.over(tone(t, SILVER), cv2.GaussianBlur(m, (0, 0), .8), W)
    s.wire(q, .4, SILVER * .6, closed=True)
    hoop = [(c[0] + R * 1.03 * np.cos(t) * sd[0] + 3.4 * np.sin(t) * ax[0], c[1] + R * 1.03 * np.cos(t) * sd[1] + 3.4 * np.sin(t) * -ax[1] * -1) for t in np.linspace(0, np.pi, 30)]
    s.wire(hoop, 1.5)
    s.ball(c + (0, 3.5), 2.2, MOONSTONE)
    small_moon(s, c + (18.5, -18.5), 10.4, 8.5, 4.9, np.deg2rad(40), 1.7)
    s.cast(fivestar(c + (-18, -21), 8.6, -.2), 2)
    s.cast(fivestar(c + (-28, -7), 4.6, .3), 1.2)
    for d, sag, ln in ((-1, 8, 42), (1, 11, 33)):                    # ribbons of beads at the neck
        k = np.array(P(d * 9.2, L * .92))
        for i in range(ln // 3):
            y = i * 3.1
            s.ball((k[0] + d * (sag * np.sin(min(i / 9, 1) * 1.5) + 1), k[1] + y), .85 if i % 3 else 1.25, PEARL if i % 3 else ROSEGOLD)
        s.cast(fivestar((k[0] + d * (sag + 1), k[1] + ln + 2.5), 3.3), .8)
    glint(s, c + (-8, -9.5), 6)
    s.save("mic")


ALL = dict(crystal=crystal, fairymask=fairymask, mic=mic)
if __name__ == "__main__":
    for n in sys.argv[1:] or ALL:
        ALL[n]()
