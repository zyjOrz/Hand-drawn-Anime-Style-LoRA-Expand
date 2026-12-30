"""Finishing touches drawn onto picked dress paintings before their detail pass: the enormous bow behind the kimono,
shells and pearls on the mermaid's bodice, coins and stones on the dancer's belt.  usage: obi.py [name...]"""
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))
import cut
from drawn import GOLD, PEARL, SAPPHIRE, Sheet, chain, drop, flower, swag, tone
from masks import ROOT

ROSE = np.array([[.55, .17, .30], [.80, .36, .50], [.96, .62, .72], [1.0, .82, .87], [1, .95, .96]], "f4")
BLUSH = np.array([[.72, .42, .52], [.90, .66, .74], [.99, .84, .88], [1, .94, .95], [1, .99, .99]], "f4")


def smooth(pts, n=240):
    from scipy.interpolate import CubicSpline
    p = np.array(pts, "f4")
    d = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(np.vstack([p, p[:1]]), axis=0).T))])
    return CubicSpline(d, np.vstack([p, p[:1]]), bc_type="periodic")(np.linspace(0, d[-1], n, endpoint=False)).astype("f4")


def silk(s, pts, knot, seed, ramp, pleats=5.0, base=.62, turn=.30, sprigs=0, rim=True, sharp=False):
    """A piece of gathered silk: pleats run out from the knot, the far edge rolls over and catches the light."""
    q = np.array(pts, "f4") if sharp else smooth(pts)
    W = s.around(q)
    m = s.poly(q, W)
    c = s.px(knot)
    dx, dy = s.xx[W] - c[0], s.yy[W] - c[1]
    th, rr = np.arctan2(dy, dx), np.hypot(dx, dy) / s.s
    mid = np.arctan2(*(np.mean(q, 0) - np.array(knot))[::-1])
    th = (th - mid + np.pi) % (2 * np.pi) - np.pi
    span = np.percentile(np.abs(th[m > .5]), 98)
    reach = rr[m > .5].max()
    u, v = th / span, rr / reach
    rng = np.random.default_rng(seed)
    ph = rng.uniform(0, 6.3, 3)
    z = np.sin(u * pleats * 1.6 + ph[0] + .5 * np.sin(v * 4 + ph[2])) + .55 * np.sin(u * pleats * 3.1 + ph[1] + v * 1.2)
    fade = np.exp(-(v / .62) ** 2)
    d = cv2.distanceTransform((m > .5).astype("u1"), cv2.DIST_L2, 5) / s.s
    roll = np.exp(-((d - 9) / 6) ** 2) * np.clip(v * 1.6 - .5, 0, 1)
    t = base + .15 * z * (.55 + .45 * fade) - .30 * np.exp(-(v / .20) ** 2) + turn * roll - .07 * np.exp(-(d / 2.2) ** 2) - .10 * u * np.sin(mid)
    s.over(tone(t, ramp), cv2.GaussianBlur(m, (0, 0), .8), W)
    if sprigs:
        got = []
        for _ in range(900):
            p = np.array([rng.uniform(q[:, 0].min(), q[:, 0].max()), rng.uniform(q[:, 1].min(), q[:, 1].max())])
            k = np.round(s.px(p) - np.array([W[1].start, W[0].start])).astype(int)
            r = rng.uniform(6.5, 13)
            if not (0 <= k[0] < m.shape[1] and 0 <= k[1] < m.shape[0]) or d[k[1], k[0]] < r * .9 or v[k[1], k[0]] < .34 or any(np.hypot(*(p - g)) < r + h + 7 for g, h in got):
                continue
            got.append((p, r))
            flower(s, p, r, rng.uniform(0, 6), (1, .97, .97) if len(got) % 3 else (1, .84, .88), .9, (.93, .52, .62))
            if len(got) >= sprigs:
                break
    if rim:
        s.wire(q, .8, GOLD, closed=True)
    line = np.vstack([ROSE[:1] * .55] * 5)
    s.wire(q, .55, line, closed=True) if not rim else None


def bow():
    s = Sheet(20, 250, 822, 1010, ss=3)
    for d in (-1, 1):
        X = lambda p: [(421 + d * x, y) for x, y in p]
        k = (421 + d * 20, 486)
        silk(s, X([(34, 520), (92, 560), (150, 650), (206, 790), (262, 940), (218, 922), (172, 974), (138, 830), (96, 700), (40, 590)]), k, 4, ROSE, 5, .58, 0, 7, sharp=True)
        silk(s, X([(34, 500), (112, 530), (210, 590), (322, 690), (300, 716), (306, 770), (196, 690), (112, 620), (50, 556)]), k, 9, BLUSH, 5, .60, 0, 6, sharp=True)
        # the loop is a wide tube of silk: pinched at the knot, open at its outer end
        silk(s, X([(30, 474), (84, 422), (160, 372), (240, 346), (312, 348), (352, 380), (368, 460), (364, 550), (342, 612), (300, 622), (222, 598), (140, 556), (72, 512)]), k, 7, ROSE, 8, .62, .05, 15)
        tilt = np.deg2rad(-7)
        e = lambda w, h, dx=0: X([(334 + dx + w * np.cos(z) * np.cos(tilt) - h * np.sin(z) * np.sin(tilt), 482 + w * np.cos(z) * np.sin(tilt) + h * np.sin(z) * np.cos(tilt)) for z in np.linspace(0, 2 * np.pi, 40, endpoint=False)])
        silk(s, e(27, 134), k, 3, BLUSH, 3, .70, .05, 0)
        silk(s, e(18, 121, -2), k, 11, ROSE, 6, .47, -.06, 0, rim=False)
    return s.a, s


def under(name, art, out):
    """Puts the drawn piece behind her: only bare backdrop is painted over."""
    im = np.asarray(Image.open(ROOT / f"out/dress/{name}.png").convert("RGB")).astype("f4") / 255
    a = cut.matte(Image.open(ROOT / f"out/dress/{name}.png").convert("RGB"), 4.0)[..., 3]
    full = np.zeros((1216, 832, 4), "f4")
    s, sheet = art
    p = s.copy()
    p[..., :3] *= p[..., 3:]
    x, y = np.round(sheet.o).astype(int)
    h, w = round(sheet.shape[0] / sheet.s), round(sheet.shape[1] / sheet.s)
    p = cv2.resize(p, (w, h), interpolation=cv2.INTER_AREA)
    full[y:y + h, x:x + w] = p
    k = full[..., 3:] * (1 - a[..., None])
    c = np.where(full[..., 3:] > 1e-3, full[..., :3] / np.maximum(full[..., 3:], 1e-3), 0)
    res = im * (1 - k) + c * k
    sh = cv2.GaussianBlur(np.roll(a, 7, 0), (0, 0), 6)[..., None] * k * .30  # her shadow on it
    Image.fromarray(((res * (1 - sh)).clip(0, 1) * 255).round().astype("u1")).save(ROOT / f"out/dress/{out}.png")


def upon(name, sheet, out, im=None):
    im = np.asarray(Image.open(ROOT / f"out/dress/{name}.png").convert("RGB") if im is None else im).astype("f4") / 255
    p = sheet.a.copy()
    p[..., :3] *= p[..., 3:]
    x, y = np.round(sheet.o).astype(int)
    h, w = round(sheet.shape[0] / sheet.s), round(sheet.shape[1] / sheet.s)
    p = cv2.resize(p, (w, h), interpolation=cv2.INTER_AREA)
    im[y:y + h, x:x + w] = im[y:y + h, x:x + w] * (1 - p[..., 3:]) + p[..., :3]
    Image.fromarray((im.clip(0, 1) * 255).round().astype("u1")).save(ROOT / f"out/dress/{out}.png")


SHELL = np.array([[.34, .36, .62], [.60, .62, .86], [.84, .84, .98], [.98, .93, .99], [1, 1, 1]], "f4")
AQUA = np.array([[.10, .36, .48], [.30, .64, .72], [.62, .90, .90], [.90, 1, .98], [1, 1, 1]], "f4")


def shell(s, c, r, turn, ramp):
    """A scallop: ribs fan out from the hinge, the rim is wavy."""
    n = 9
    a = np.linspace(-1.12, 1.12, 120)
    rad = r * (1 + .055 * np.cos(a / 2.24 * 2 * np.pi * n)) * (1 - .10 * (a / 1.12) ** 4)
    out = np.stack([np.sin(a) * rad, -np.cos(a) * rad + r * .42], 1)
    ears = np.array([(r * .34, r * .36), (r * .30, r * .60), (-r * .30, r * .60), (-r * .34, r * .36)])
    R = np.array([[np.cos(turn), -np.sin(turn)], [np.sin(turn), np.cos(turn)]])
    q = np.vstack([out, ears]) @ R.T + np.array(c)
    W = s.around(q)
    m = s.poly(q, W)
    h = np.array([0, r * .42]) @ R.T + np.array(c)
    p = s.px(h)
    dx, dy = s.xx[W] - p[0], s.yy[W] - p[1]
    th = (np.arctan2(dx, -dy) - turn + np.pi) % (2 * np.pi) - np.pi
    v = np.hypot(dx, dy) / s.s / r
    t = .60 + .24 * np.sin(th / 2.24 * 2 * np.pi * n + .9) * np.clip(v * 1.6, 0, 1) + .16 * np.cos(v * 13) * .45 + .16 * (v - .5) - .14 * np.sin(th)
    s.over(tone(t, ramp), cv2.GaussianBlur(m, (0, 0), .8), W)
    s.wire(q, r * .028 + .28, ramp * np.array([.70, .66, .80], "f4"), closed=True)
    s.ball(h, r * .11, PEARL)


def tail(name):
    """Blue at the bodice runs into sea green at the hem, and scales shimmer over hips and thighs."""
    im = np.asarray(Image.open(ROOT / f"out/dress/{name}.png").convert("RGB")).astype("f4") / 255
    a = cut.matte(Image.open(ROOT / f"out/dress/{name}.png").convert("RGB"), 4.0)[..., 3]
    spot = cv2.ellipse(np.zeros((1216, 832), "u1"), (424, 525), (9, 14), 0, 0, 360, 1, -1)   # a dimple the satin should not have
    im = cv2.inpaint((im * 255).astype("u1"), spot, 5, cv2.INPAINT_TELEA).astype("f4") / 255
    y, x = np.mgrid[0:1216, 0:832].astype("f4")
    r, g, b = im[..., 0], im[..., 1], im[..., 2]
    cloth = np.clip((b - r) / .035, 0, 1) * a                               # skin is redder than it is blue
    cloth = cv2.GaussianBlur(cloth, (0, 0), 1.2) * np.clip((y - 395) / 40, 0, 1)
    pale = np.clip((r - g + .06) / .06, 0, 1) * cloth                       # lilac and white, not the train
    lum = im @ np.array([.30, .55, .15], "f4")
    yy, half = [], []
    for row in range(626, 1000, 4):
        k = np.where(np.convolve(pale[row, 300:560] > .4, np.ones(3), "same") > 1)[0]
        if len(k) > 30:
            yy.append((row, (k.min() + k.max()) / 2 + 300)); half.append((k.max() - k.min()) / 2)
    yy = np.array(yy)
    cx = np.polyval(np.polyfit(yy[:, 0], yy[:, 1], 3), y)
    R = np.maximum(np.polyval(np.polyfit(yy[:, 0], half, 4), np.clip(y, 626, 990)), 30) + 4
    u = np.arcsin(np.clip((x - cx) / R, -.98, .98)) / (np.pi / 2)           # wraps round her
    w, h, n = 1 / 5.5, 11.0, 5.5
    v = (y + 9 * u * u) / h
    best, shade = np.full(x.shape, 9.0, "f4"), np.zeros(x.shape, "f4")
    done = np.zeros(x.shape, bool)
    for back in (2, 1, 0):                                                  # the row above covers the one below
        k = np.floor(v) - back
        off = (k % 2) * .5
        c = np.round(u * n - off) + off
        d = np.hypot((u * n - c) / .62, (v - k) / 1.62)
        hit = (d < 1) & ~done
        shade[hit] = (.30 * np.clip((d - .70) / .24, 0, 1) - .26 * np.clip((d - .93) / .07, 0, 1) - .10 * (1 - d) + .05)[hit]
        done |= hit
    belt = 572 + 50 * np.clip(1 - np.abs(x - 421) / 88, 0, 1)
    on = np.clip((y - belt - 5) / 8, 0, 1) * np.clip((985 - y) / 190, 0, 1) * cv2.erode(pale, np.ones((3, 3)))
    f = np.clip((y - 430) / 420, 0, 1) ** .8                                # how far the colour has turned
    t = np.clip(lum - .16 * f + shade * on * .62, 0, 1)
    sea = np.array([[.04, .20, .34], [.10, .46, .58], [.36, .78, .80], [.78, .97, .93], [1, 1, 1]], "f4")
    sky = np.array([[.14, .20, .46], [.32, .46, .78], [.58, .74, .94], [.87, .94, 1], [1, 1, 1]], "f4")
    col = tone(t, sky) * (1 - f[..., None]) + tone(t, sea) * f[..., None]
    glow = np.clip(np.sin(u * 5 + y / 46) * .5 + .5, 0, 1)[..., None] * on[..., None] * .16
    col = col * (1 - glow) + np.array([.90, .82, 1], "f4") * glow           # a breath of lilac, like mother of pearl
    k = (pale * (.55 + .35 * f))[..., None]
    return ((im * (1 - k) + col * k).clip(0, 1) * 255).round().astype("u1")


def mermaid():
    s = Sheet(320, 350, 522, 640, ss=4)
    for d in (-1, 1):
        x = lambda v: 421 + d * v
        for a, b, sag in (((x(3), 440), (x(62), 424), 13), ((x(3), 446), (x(56), 446), 15)):
            q = swag(a, b, sag)
            L = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(q, axis=0).T))])
            for at in np.arange(2, L[-1], 4.1):
                s.ball((np.interp(at, L, q[:, 0]), np.interp(at, L, q[:, 1])), 1.95, PEARL)
        shell(s, (x(66), 374), 10, d * .5, AQUA)
        shell(s, (x(17), 424), 11, d * .75, AQUA)
        s.ball((x(55), 369), 2.6, PEARL)
        shell(s, (x(80), 552), 15, d * .5, AQUA)
        shell(s, (x(64), 566), 10, d * -.1, SHELL)
    shell(s, (421, 424), 19, 0, SHELL)
    s.ball((421, 436), 4.2, PEARL)
    s.ball((421, 446), 3.2, PEARL)
    s.ball((421, 453.6), 2.4, PEARL)
    shell(s, (421, 592), 16, 0, SHELL)
    for k in range(3):  # pearls dropping from the middle of the belt
        s.ball((421, 612 + k * 8.2), 3.4 - k * .6, PEARL)
    return s


def bare_arms(name):
    """The painting tinted one forearm: both get their plain skin back."""
    im = np.asarray(Image.open(ROOT / f"out/dress/{name}.png").convert("RGB")).copy()
    base = Image.open(ROOT / "out/base/c.png").convert("RGB")
    a = cut.matte(base, 4.0)[..., 3] > .5
    m = np.zeros(a.shape, "u1")
    m[484:700] = a[484:700]
    n, lab = cv2.connectedComponents(m)
    arms = np.isin(lab, [i for i in range(1, n) if not (lab[484:700, 380:460] == i).any()]).astype("f4")
    arms = cv2.GaussianBlur(cv2.erode(arms, np.ones((3, 3))), (0, 0), .8)[..., None] * np.clip((np.arange(1216) - 484) / 10, 0, 1)[:, None, None]
    return im * (1 - arms) + np.asarray(base) * arms


def oval(c, a, b, n=16):
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    return np.stack([c[0] + a * np.sin(t), c[1] - b * np.cos(t)], 1)


def coin(s, c, r):
    q = oval(c, r, r, 30)
    W = s.around(q)
    m = s.poly(q, W)
    s.metal(m, r * .30, relief=s.disc(c, r * .42, W) * .9, W=W)
    s.wire(q, .22, GOLD * .45, closed=True)


def dancer():
    s = Sheet(200, 300, 640, 800, ss=4)
    for d in (-1, 1):
        a, tip = np.array([419 + d * 85, 585.0]), np.array([419.0, 635.0])
        low = swag(a + (0, 8), tip + (d * 3, 34), 20)
        chain(s, low, 1.9, .4, .8)
        for f in np.linspace(.12, .88, 7):
            q = low[int(f * 39)]
            s.gem(drop((q[0], q[1] + 7.5), 2.9, 5.4), RUBY if round(f * 100) % 2 else SAPPHIRE) if abs(f - .5) < .01 else coin(s, q + (0, 5.4), 3.6)
        for f in np.linspace(.03, .93, 9):  # a fringe of coins under the belt
            q = a + (tip - a) * f
            coin(s, q + (0, 5.6), 4.6)
        q = np.array([419 + d * 48, 588.0])
        s.cast(oval(q, 6.4, 8.4, 30), 1.6)
        s.gem(oval(q, 4.4, 6.2, 10), SAPPHIRE)
    q = np.array([419.0, 610.0])
    s.cast(oval(q, 10.6, 13.6, 36), 2.2)
    s.gem(oval(q, 7.8, 10.6, 12), SAPPHIRE)
    s.cast(drop((419, 652), 5.4, 10.4), 1.4)
    s.gem(drop((419, 653), 3.5, 7.2), RUBY)
    for d, x0, y0, x1, y1 in ((-1, 251, 597, 277, 608.5), (1, 590.5, 595.5, 564, 607.5)):
        for k in range(3):
            o = np.array([-d * -1.8 * k * 0 + d * 2.4 * k, 5.2 * k])
            s.wire(swag((x0 + o[0], y0 + o[1]), (x1 + o[0], y1 + o[1]), 2.4), 1.5 if k != 1 else 1.0)
    return s


RUBY = np.array([[.30, .02, .08], [.62, .05, .14], [.88, .16, .22], [1, .62, .58], [1, 1, 1]], "f4")


def loose(s, name):
    s.save(name)


JOBS = dict(
    bow=lambda: loose(bow()[1], "obi_bow"),
    shells=lambda: loose(mermaid(), "shells"),
    sakura=lambda: under("sakura4", bow(), "sakura31"),
    mermaid=lambda: upon("mermaid21", mermaid(), "mermaid31", tail("mermaid21")),
    dancer=lambda: upon("dancer11", dancer(), "dancer31", bare_arms("dancer11")))

if __name__ == "__main__":
    for k in sys.argv[1:] or JOBS:
        JOBS[k]()
