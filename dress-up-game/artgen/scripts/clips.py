"""Twenty-six letter hair clips from one template: a bevelled gold letter on a pearl pin, finished in metal, nacre or crystal.

Letter shapes: ref/letters.png (Cormorant Garamond Bold, OFL), 640 px cells, 13 to a row.
Writes public/assets/clip_<x>.png (worn size), thumbs/clip_<x>.webp and the manifest entries.
"""
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
WEB = ROOT / "public/assets"
MAN = ROOT / "src/data/manifest.json"
Q = 640            # the clip is built on a large square and scaled down
WORN = 84          # its side on the figure canvas
TILT = 11

hexa = lambda h: np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], "f4") / 255
GOLD = [(0, "#5a3414"), (.22, "#9a6428"), (.45, "#d6a24e"), (.66, "#f7dc97"), (.84, "#fff6d8"), (1, "#ffffff")]
PEARL = [(0, "#8f7486"), (.25, "#c9aebc"), (.5, "#efdfe4"), (.75, "#fffaf6"), (1, "#ffffff")]
LINE = hexa("#4a2a22")
# gem colours, darkest to lightest
GEMS = dict(
    rose=["#7c1f45", "#d8527f", "#ffa9c4", "#fff0f5"], sapphire=["#132a6e", "#2f62c9", "#8fc0ff", "#f0f8ff"], amethyst=["#3b1a72", "#8449c9", "#c9a4ff", "#f8f0ff"],
    emerald=["#0c4a3c", "#1f9a78", "#8fe6c4", "#f0fff8"], ruby=["#5f0a1c", "#c81f3b", "#ff8d92", "#fff0ee"], aqua=["#0b4a5e", "#25a5b8", "#9cecee", "#f0ffff"], topaz=["#7a3c08", "#e08a1e", "#ffd27a", "#fffaea"])
ORDER = list(GEMS)


def ramp(t, stops):
    at = [s[0] for s in stops]
    cs = np.array([hexa(s[1]) for s in stops])
    return np.stack([np.interp(np.clip(t, 0, 1), at, cs[:, i]) for i in range(3)], -1).astype("f4")


def bevel(mask, width, round_=1.0):
    """Light from the upper left over a raised shape."""
    d = cv2.distanceTransform((mask > .5).astype("u1"), cv2.DIST_L2, 5)
    h = np.sqrt(np.clip(1 - (1 - np.clip(d / width, 0, 1)) ** 2, 0, 1)) * width
    h = cv2.GaussianBlur(h.astype("f4"), (0, 0), max(width * .16 * round_, .8))
    gx, gy = cv2.Sobel(h, cv2.CV_32F, 1, 0, ksize=3) / 8, cv2.Sobel(h, cv2.CV_32F, 0, 1, ksize=3) / 8
    n = np.dstack([-gx, -gy, np.ones_like(h)])
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return n


def lit(n, l=(-.5, -.68, .54)):
    l = np.array(l) / np.linalg.norm(l)
    return (n @ l).astype("f4")


class Pic:
    def __init__(self):
        self.c = np.zeros((Q, Q, 3), "f4")
        self.a = np.zeros((Q, Q), "f4")

    def put(self, col, a):
        a = a[..., None]
        old = self.a[..., None]
        out = a + old * (1 - a)
        self.c = np.where(out > 1e-4, (col * a + self.c * old * (1 - a)) / np.maximum(out, 1e-4), 0)
        self.a = out[..., 0]


def soft(m, s=1.0):
    return cv2.GaussianBlur(m.astype("f4"), (0, 0), s)


def disc(x, y, r):
    yy, xx = np.mgrid[0:Q, 0:Q].astype("f4")
    return np.clip(r - np.hypot(xx - x, yy - y) + .5, 0, 1), (xx - x) / r, (yy - y) / r


def grow(m, r):
    return cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1)))


def gem_fill(mask, cols):
    """Cut crystal: flat facets, each a little lighter or darker, brighter towards the lower right."""
    rng = np.random.default_rng(5)
    pts = np.stack([rng.uniform(80, 560, 110), rng.uniform(40, 520, 110)], 1).astype("f4")
    yy, xx = np.mgrid[0:Q, 0:Q].astype("f4")
    d = (xx[..., None] - pts[:, 0]) ** 2 + (yy[..., None] - pts[:, 1]) ** 2
    near = np.argmin(d, -1)
    t = np.clip(.42 + rng.uniform(-.26, .34, 110)[near] + (xx - 320) / 1500 + (yy - 250) / 1300, 0, 1)
    return cv2.GaussianBlur(ramp(t, list(zip((0, .4, .75, 1), cols))), (0, 0), 1.2)


def star(p, x, y, r):
    yy, xx = np.mgrid[0:Q, 0:Q].astype("f4")
    u, v = np.abs(xx - x) / r, np.abs(yy - y) / r
    s = np.clip(1 - (np.sqrt(u) + np.sqrt(v)), 0, 1)
    p.put(np.ones((Q, Q, 3), "f4"), np.clip(s * 5, 0, 1) * (p.a > .3))


def clip(i, cell):
    finish, gem = ("crystal", "pearl", "metal")[i % 3], GEMS[ORDER[i % len(ORDER)]]
    p = Pic()
    # the letter, set on the pin: same cap height for all, wide letters a little narrower
    ys, xs = np.where(cell > 100)
    g = cell[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    h = 420 if chr(65 + i) in "QJ" else 372  # these two reach below the line
    w = min(g.shape[1] * h / g.shape[0], 430)
    g = cv2.resize(g, (round(w), round(h)), interpolation=cv2.INTER_CUBIC)
    L = np.zeros((Q, Q), "f4")
    x0, y0 = round(320 - w / 2), 62
    L[y0:y0 + g.shape[0], x0:x0 + g.shape[1]] = g.astype("f4") / 255
    L = grow(L, 13)
    L = np.clip((cv2.GaussianBlur(L, (0, 0), 4) - .5) * 3 + .5, 0, 1)

    # the pin with its pearls
    bar = np.zeros((Q, Q), "f4")
    cv2.line(bar, (74, 497), (566, 497), 1, 26, cv2.LINE_AA)
    p.put(np.broadcast_to(LINE, (Q, Q, 3)), grow(bar, 7))
    p.put(ramp(lit(bevel(bar, 13)) * .85 + .1, GOLD), bar)
    row = [(118, 26), (196, 33), (320, 0), (444, 33), (522, 26), (270, 29), (370, 29)]
    for x, r in row:
        if not r:
            continue
        m, u, v = disc(x, 497, r)
        p.put(np.broadcast_to(LINE, (Q, Q, 3)), disc(x, 497, r + 7)[0])
        z = np.sqrt(np.clip(1 - u * u - v * v, 0, 1))
        s = .30 + .62 * np.clip(-.45 * u - .6 * v + .6 * z, 0, 1) + .22 * np.clip(.5 * u + .6 * v - .35, 0, 1)
        p.put(ramp(s, PEARL), m)
        p.put(np.ones((Q, Q, 3), "f4"), soft(disc(x - r * .34, 497 - r * .4, r * .22)[0], 2))
    # a cut stone in the middle of the row
    yy, xx = np.mgrid[0:Q, 0:Q].astype("f4")
    dia = lambda r: np.clip(r - (np.abs(xx - 320) + np.abs(yy - 497) * .82) + .5, 0, 1)
    p.put(np.broadcast_to(LINE, (Q, Q, 3)), dia(60))
    p.put(ramp(lit(bevel(dia(52), 10)) * .85 + .12, GOLD), dia(52))
    f = .30 + .5 * (yy < 497) * (xx < 320) + .30 * (yy >= 497) * (xx >= 320) + .12 * (yy < 497) * (xx >= 320)
    p.put(ramp(f, list(zip((0, .4, .75, 1), gem))), dia(38))

    # the letter itself
    p.put(np.broadcast_to(LINE, (Q, Q, 3)), grow(L, 8))
    n = bevel(L, 15)
    p.put(ramp(np.clip(lit(n) * .92 + .06, 0, 1), GOLD), L)
    inner = np.clip((cv2.GaussianBlur(cv2.erode(L, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (17, 17))), (0, 0), 1.5) - .5) * 3 + .5, 0, 1)
    if finish == "crystal":
        p.put(gem_fill(inner, gem), inner)
        p.put(np.ones((Q, Q, 3), "f4"), inner * np.clip(lit(bevel(inner, 9)) - .72, 0, 1) * 2.2)
    elif finish == "pearl":
        t = .60 + .32 * np.sin(yy / 74 + xx / 118) * .5 + .5 * (lit(bevel(inner, 11)) - .54)
        col = ramp(t, PEARL)
        glow = np.stack([np.sin(yy / 60 + xx / 90 + q) for q in (0, 2.1, 4.2)], -1) * .035
        p.put(np.clip(col + glow, 0, 1), inner)
    else:
        sheen = .52 + .42 * np.exp(-(((xx + yy * .8 - 560) / 74) ** 2)) - .12 * (yy / Q)
        p.put(ramp(sheen, GOLD), inner)
        # small stones along the strokes, evenly spaced
        d = cv2.distanceTransform((inner > .5).astype("u1"), cv2.DIST_L2, 5)
        spots = []
        for y, x in sorted(zip(*np.where(d > 11)), key=lambda q: -d[q[0], q[1]]):
            if all((x - a) ** 2 + (y - b) ** 2 > 48 ** 2 for a, b in spots):
                spots.append((x, y))
        for x, y in spots:
            p.put(np.broadcast_to(hexa("#7a4a1c"), (Q, Q, 3)), disc(x, y, 14)[0])
            m, u, v = disc(x, y, 11.5)
            p.put(ramp(.45 - .3 * u - .4 * v, list(zip((0, .4, .75, 1), gem))), m)
    for x, y, r in ((x0 + w * .2, y0 + 34, 62), (x0 + w * .82, y0 + h - 44, 44)):
        yy_, xx_ = np.where(L > .6)
        j = np.argmin((xx_ - x) ** 2 + (yy_ - y) ** 2)
        star(p, xx_[j], yy_[j], r)
    im = np.dstack([p.c * p.a[..., None], p.a]).astype("f4")
    M = cv2.getRotationMatrix2D((320, 320), TILT, 1.0)
    im = cv2.warpAffine(im, M, (Q, Q), flags=cv2.INTER_CUBIC)
    return im


def small(im, size):
    s = cv2.resize(cv2.GaussianBlur(im, (0, 0), Q / size * .28), (size, size), interpolation=cv2.INTER_AREA)
    a = np.clip(s[..., 3], 0, 1)
    c = np.where(a[..., None] > 1e-3, s[..., :3] / np.maximum(a[..., None], 1e-3), 0)
    return Image.fromarray((np.clip(np.dstack([c, a]), 0, 1) * 255 + .5).astype("u1"))


def one(i):
    cv2.setNumThreads(1)
    k = f"clip_{chr(97 + i)}"
    sheet = np.asarray(Image.open(ROOT / "artgen/ref/letters.png").convert("L"))
    im = clip(i, sheet[i // 13 * 640:(i // 13 + 1) * 640, i % 13 * 640:(i % 13 + 1) * 640])
    small(im, WORN).save(WEB / f"{k}.png", optimize=True)
    small(im, 200).save(WEB / f"thumbs/{k}.webp", quality=88, method=6)
    return k, dict(layers=[dict(src=f"/assets/{k}.png", z=61, x=0, y=0, w=WORN, h=WORN)], thumb=f"/assets/thumbs/{k}.webp")


def main():
    man = json.loads(MAN.read_text(encoding="utf-8"))
    with ProcessPoolExecutor(5) as ex:
        items = dict(ex.map(one, range(26)))
    man["items"] = {**{k: v for k, v in man["items"].items() if not k.startswith("clip_")}, **items}
    MAN.write_text(json.dumps(man, indent=1), encoding="utf-8")
    print(len(items), "clips")


if __name__ == "__main__":
    main()
