"""Turn renders into game layers: public/assets/** and src/data/manifest.json.  usage: build.py [id ...]"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))
import cut  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT, WEB = ROOT / "out", ROOT.parent / "public/assets"
CFG = json.loads((ROOT / "jobs/pieces.json").read_text(encoding="utf-8"))
SIZE = tuple(CFG["canvas"])
K = SIZE[0] / 832
Z = dict(back=5, hair_back=10, body=20, feet=21, shoes=25, dress=30, neck=40, hair_front=50, ears=52, head=60, hand=70)
MAN = ROOT.parent / "src/data/manifest.json"


def thumb(arr, path, box=None, size=264):
    im = Image.fromarray((arr.clip(0, 1) * 255).round().astype("u1"), "RGBA")
    if box:
        im = im.crop([round(v * K) for v in box])
    bb = im.getchannel("A").point(lambda v: 255 if v > 12 else 0).getbbox()
    im = im.crop(bb)
    im.thumbnail((size, size), Image.LANCZOS)
    im.save(path, optimize=True)


def pair(art, gap):
    """Shelf picture of a left/right pair: the empty middle (her head) is taken out."""
    on = np.where(art[..., 3].max(0) > 0.1)[0]
    mid = (on[0] + on[-1]) // 2
    l, r = on[on < mid], on[on >= mid]
    h = np.ptp(np.where(art[..., 3].max(1) > 0.1)[0])
    return np.hstack([art[:, l[0]:l[-1] + 2], np.zeros((art.shape[0], max(round(h * gap), 1), 4), "f4"), art[:, r[0] - 1:r[-1] + 2]])


def layer(arr, name, z, **extra):
    p = WEB / f"{name}.png"
    p.parent.mkdir(parents=True, exist_ok=True)
    pos = cut.save_layer(arr, p)
    return dict(src=f"/assets/{name}.png", z=z, **pos, **extra)


def worn(c):
    """Accessory painted on the figure itself: lifted off and put back exactly where it was."""
    from wear import BOX, lift
    box = BOX[c["worn"]]
    a = lift(c["src"], box, **c.get("lift", {}))
    if c.get("sat"):
        g = (a[..., :3] @ np.array([0.3, 0.59, 0.11], "f4"))[..., None]
        a[..., :3] = (g + (a[..., :3] - g) * c["sat"]).clip(0, 1)
    if not c.get("lift", {}).get("glow"):  # lamplight has to fade out softly
        a[..., 3] = cut.clean_alpha(a[..., 3])
    x0, y0, x1, y1 = (round(v * K) for v in box)
    p = a.copy()
    p[..., :3] *= p[..., 3:]
    p = cv2.resize(p, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA)
    if c.get("shift") or c.get("grow"):  # small move / scale about the box centre, figure units
        dx, dy = c.get("shift", (0, 0))
        M = cv2.getRotationMatrix2D((p.shape[1] / 2, p.shape[0] / 2), c.get("turn", 0), c.get("grow", 1))
        M[:, 2] += (dx * K, dy * K)
        p = cv2.warpAffine(p, M, (p.shape[1], p.shape[0]), flags=cv2.INTER_CUBIC).clip(0, 1)
    canvas = np.zeros((SIZE[1], SIZE[0], 4), "f4")
    p[..., :3] = np.where(p[..., 3:] > 1e-3, p[..., :3] / np.maximum(p[..., 3:], 1e-3), 0)
    canvas[y0:y1, x0:x1] = p
    if c.get("cord"):  # the silk cord it hangs from: [x, y, x, y, half width]
        ax, ay, bx, by, hw = c["cord"]
        yy, xx = np.mgrid[0:SIZE[1], 0:SIZE[0]].astype("f4") / K
        t = np.clip((yy - ay) / (by - ay), 0, 1)
        cx = ax + (bx - ax) * t + 0.9 * np.sin(t * np.pi)
        al = np.clip((hw - np.abs(xx - cx)) * K + 0.5, 0, 1) * ((yy >= ay) & (yy <= by))
        tone = np.array([.62, .16, .13], "f4") * (1.25 - 0.5 * np.clip((xx - cx) / hw * 0.5 + 0.5, 0, 1))[..., None]
        out = al + canvas[..., 3] * (1 - al)
        canvas[..., :3] = (tone * al[..., None] + canvas[..., :3] * (canvas[..., 3] * (1 - al))[..., None]) / np.maximum(out, 1e-3)[..., None]
        canvas[..., 3] = out
    return canvas.clip(0, 1), a


def wings(c):
    """Wings were painted behind the figure: key them off the backdrop and let them run on underneath her."""
    import pieces
    im = Image.open(OUT / f"{c['src']}.png").convert("RGB").resize(SIZE, Image.LANCZOS)
    rgb = np.asarray(im).astype("f4") / 255
    ab = pieces.base(CFG)["rgba"][..., 3]
    zone = np.asarray(Image.open(ROOT / "masks/worn_wings.png").convert("L").resize(SIZE, Image.BICUBIC)) > 90
    L = cut.lab(rgb)
    yy, xx = np.mgrid[0:SIZE[1], 0:SIZE[0]] / K
    flat = np.median(L[:24].reshape(-1, 3), 0)
    d = np.linalg.norm((L - flat) * [0.7, 1.5, 1.5], axis=-1)
    hair = (L[..., 0] < 46) | ((yy < 330) & (np.abs(xx - 421) < 92) & (L[..., 0] < 62) & (L[..., 1] > 1))
    body = cv2.dilate(((ab > 0.4) | hair).astype("u1"), pieces.disk(5)) > 0
    lit = ((cv2.GaussianBlur(L[..., 0], (0, 0), 0.8) > c.get("edge", 82)) & zone & ~body).astype("u1")  # the bright rim draws the outline, its painted glow stays out
    lit = cv2.morphologyEx(lit, cv2.MORPH_CLOSE, pieces.disk(5))
    n, lb, st, _ = cv2.connectedComponentsWithStats(((lit == 0) & ~body).astype("u1"), connectivity=4)
    for q in range(1, n):  # blue cells enclosed by veins
        if st[q, cv2.CC_STAT_AREA] < 60000 and st[q, 0] > 0:
            lit[lb == q] = 1
    lit = cv2.morphologyEx(lit, cv2.MORPH_OPEN, pieces.disk(3))
    n, lb, st, _ = cv2.connectedComponentsWithStats(lit)
    lit = np.isin(lb, [q for q in range(1, n) if st[q, cv2.CC_STAT_AREA] > 1500])
    px, py = np.meshgrid(np.arange(SIZE[0]), np.arange(SIZE[1]))
    mid = round(421 * K)
    root = np.zeros(body.shape, "u1")  # where the wing runs on behind her, traced by hand (canvas pixels, her left side)
    for q in c["root"]:
        cv2.fillPoly(root, [np.array(q, "i4")], 1)
    root = root > 0
    lit &= (px >= mid) & (py < 1090) & ~((px < 748) & (py < 470)) & ~cv2.dilate(root.astype("u1"), pieces.disk(1)).astype(bool)
    n, lb, st, _ = cv2.connectedComponentsWithStats((lit | root).astype("u1"))
    solid = np.isin(lb, [q for q in range(1, n) if st[q, cv2.CC_STAT_AREA] > 20000])  # upper and lower wing
    al = np.clip((cv2.GaussianBlur(solid.astype("f4"), (0, 0), 2.4) - 0.42) / 0.36, 0, 1)
    wide = cv2.dilate(((ab > 0.4) | hair).astype("u1"), pieces.disk(9)) > 0
    dull = root & (np.hypot(L[..., 1] - flat[1], L[..., 2] - flat[2]) < 9) & (L[..., 0] < 80)  # backdrop or her shadow showing in the gaps
    wide |= cv2.dilate(cv2.morphologyEx(dull.astype("u1"), cv2.MORPH_OPEN, pieces.disk(1)), pieces.disk(4)) > 0
    fill, _ = pieces.bleed(np.dstack([rgb, (solid & ~wide).astype("f4")]), 400)
    seen = cv2.GaussianBlur((~wide).astype("f4"), (0, 0), 3)[..., None]
    col = rgb * seen + cv2.GaussianBlur(fill, (0, 0), 9) * (1 - seen)
    rim = cv2.morphologyEx(solid.astype("u1"), cv2.MORPH_ERODE, pieces.disk(3)) == 0  # no grey from the backdrop along the outline
    inner, _ = pieces.bleed(np.dstack([col, (solid & ~rim).astype("f4")]), 24)
    col = np.where((rim | ~solid)[..., None], inner, col)
    half = np.dstack([col, al])
    half[:, :mid] = 0
    flip = np.zeros_like(half)
    flip[:, 2 * mid - SIZE[0]:mid] = half[:, mid:][:, ::-1]  # the other wing had her shadow on it, so this one serves for both
    arr = half + flip
    col, al = arr[..., :3], arr[..., 3]
    arr = np.dstack([col, al * c.get("opacity", 0.94)])
    halo = cv2.GaussianBlur(al, (0, 0), 12) * 0.22 * (1 - al)  # a breath of light along the edges
    out = arr[..., 3] + halo * (1 - arr[..., 3])
    arr[..., :3] = (arr[..., :3] * arr[..., 3:] + np.array([.86, .90, 1.0], "f4") * (halo * (1 - arr[..., 3]))[..., None]) / np.maximum(out, 1e-3)[..., None]
    arr[..., 3] = out
    return arr.clip(0, 1), arr.clip(0, 1)


def tail(c):
    """Tails were painted behind the figure: key them off the backdrop and let them run on underneath her."""
    import pieces
    rgb = np.asarray(Image.open(OUT / f"{c['src']}.png").convert("RGB").resize(SIZE, Image.LANCZOS)).astype("f4") / 255
    L = cut.lab(rgb)
    mid = round(421 * K)
    py, px = np.mgrid[0:SIZE[1], 0:SIZE[0]]
    her, off = (pieces.base(CFG)["rgba"][..., 3] > 0.3).astype("u1"), np.zeros(SIZE[::-1], "u1")
    for p in c.get("also", []):  # her arm sits a little differently in this painting
        cv2.fillPoly(her, [np.array(p, "i4")], 1)
    for p in c.get("drop", []):  # shaded backdrop
        cv2.fillPoly(off, [np.array(p, "i4")], 1)
    her = cv2.dilate(her, pieces.disk(7)) > 0
    her |= (py < 480) & (py >= c.get("head", [0, 160])[0]) & (np.abs(px - mid) < c.get("head", [0, 160])[1])
    u, v = px / SIZE[0] - .5, py / SIZE[1] - .5  # the backdrop drifts a little from corner to corner
    G = np.stack([np.ones_like(u), u, v, u * u, v * v, u * v], -1).astype("f4")
    clear = ~her & (np.linalg.norm(L - np.median(L[:24].reshape(-1, 3), 0), axis=-1) < 7)
    q = np.linalg.lstsq(G[clear][::97], L[clear][::97], rcond=None)[0]
    d = np.linalg.norm((L - G @ q) * [0.8, 1.5, 1.5], axis=-1)
    x0, y0, x1, y1 = c["zone"]
    zone = (px >= x0) & (px < x1) & (py >= y0) & (py < y1) & (off == 0)
    on = ((d > c.get("edge", 9)) & zone & ~her).astype("u1")
    hole = cv2.morphologyEx(on, cv2.MORPH_CLOSE, pieces.disk(2))
    n, lb, st, _ = cv2.connectedComponentsWithStats(((hole == 0) & ~her).astype("u1"), connectivity=4)
    for i in range(1, n):  # soft shading close to the backdrop colour
        if st[i, cv2.CC_STAT_AREA] < 900:
            on[lb == i] = 1
    n, lb, st, _ = cv2.connectedComponentsWithStats(on * zone.astype("u1"))
    solid = np.isin(lb, [i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] > 1200])
    deep = cv2.morphologyEx(solid.astype("u1"), cv2.MORPH_ERODE, pieces.disk(2)) > 0
    al = np.where(deep, 1, np.clip((d - 5) / 11, 0, 1) * cv2.dilate(solid.astype("u1"), pieces.disk(2))) * ~her
    root = np.zeros(her.shape, "u1")  # where it runs on behind her (canvas pixels)
    for p in c["root"]:
        cv2.fillPoly(root, [np.array(p, "i4")], 1)
    under = (root > 0) & (her | (cv2.dilate(her.astype("u1"), pieces.disk(3)) > 0))
    deep &= d > c.get("edge", 9)
    fill, _ = pieces.bleed(np.dstack([rgb, (deep & ~her).astype("f4")]), 400)
    col = np.where((under | deep)[..., None], rgb * (~under)[..., None] + cv2.GaussianBlur(fill, (0, 0), 3) * under[..., None], fill)
    col = np.where((~deep & ~under)[..., None], fill * .55 + np.minimum(rgb, fill) * .45, col)  # keep the drawn outline, lose the grey
    al = np.maximum(al, cv2.GaussianBlur(under.astype("f4"), (0, 0), 1) * (root > 0)).astype("f4")
    seam = cv2.dilate(her.astype("u1"), pieces.disk(9)) > 0  # no steps where the hidden part joins on
    al = np.where(seam, np.clip((cv2.GaussianBlur(al, (0, 0), 3.2) - .34) / .32, 0, 1), al)
    a = np.dstack([col, al]).astype("f4")
    if c.get("lift"):  # fur lying in deep shade comes up to the colour of the rest
        l = cut.lab(a[..., :3])
        t = np.interp(l[..., 0], *c["lift"]).astype("f4")
        k = np.clip(t / np.maximum(l[..., 0], 1), 1, 2.2)
        tip = np.clip((np.hypot(l[..., 1], l[..., 2]) - 21) / 7, 0, 1)
        l[..., 1:] *= (np.clip(1.08 - (k - 1) * .75, .5, 1) * (1 - tip) + 1.18 * tip)[..., None]
        l[..., 0] = t
        a[..., :3] = cv2.cvtColor(l.astype("f4"), cv2.COLOR_LAB2RGB).clip(0, 1)
    art = a.copy()  # shelf picture: only what shows beside her
    art[..., 3] *= 1 - np.clip(cv2.GaussianBlur((her & (root > 0) & (px < c.get("show", 0))).astype("f4"), (0, 0), 2) * 1.6, 0, 1)
    if c.get("mirror"):  # wings: the better half serves for both sides
        half = a if c["mirror"] == "left" else a[:, ::-1]  # as seen by the viewer; the figure's middle is not the canvas middle
        off_ = 0 if c["mirror"] == "left" else SIZE[0] - 2 * mid
        half = np.roll(half, -off_, 1)
        half[:, mid:] = 0
        flip = np.zeros_like(half)
        w_ = min(mid, SIZE[0] - mid)
        flip[:, mid:mid + w_] = half[:, mid - w_:mid][:, ::-1]
        a = half + flip
        gone = np.clip(cv2.GaussianBlur((her & (root > 0)).astype("f4"), (0, 0), 2) * 1.6, 0, 1)
        gone = np.roll(gone if c["mirror"] == "left" else gone[:, ::-1], -off_, 1)
        art = half.copy()
        art[..., 3] *= 1 - gone
        art = pair(np.hstack([art[:, :mid], art[:, :mid][:, ::-1]]), 0.03)
    if c.get("fan"):  # the painter's best side serves for both, and one more stands up behind her
        a[:, :mid] = 0
        flip = np.zeros_like(a)
        flip[:, 2 * mid - SIZE[0]:mid] = a[:, mid:][:, ::-1]
        one, (sx, sy, tx, ty, turn, grow) = np.zeros(her.shape, "u1"), c["fan"]["put"]
        cv2.fillPoly(one, [np.array(c["fan"]["one"], "i4")], 1)
        up = a.copy()
        up[..., 3] *= cv2.GaussianBlur(one.astype("f4"), (0, 0), 1.2)
        up[..., :3] *= up[..., 3:]
        art = np.zeros((1400, 1400, 4), "f4")
        for g in (-104, 104, -78, 78, -52, 52, -26, 26, 0):  # nine of them, spread like a fan
            t = cv2.warpAffine(up[:, ::-1] if g < 0 else up, cv2.getRotationMatrix2D((SIZE[0] - sx if g < 0 else sx, sy), turn - g if g >= 0 else -turn - g, 1) + np.array([[0, 0, 700 - (SIZE[0] - sx if g < 0 else sx)], [0, 0, 760 - sy]]), (1400, 1400), flags=cv2.INTER_CUBIC).clip(0, 1)
            art = t + art * (1 - t[..., 3:])
        art[..., :3] /= np.maximum(art[..., 3:], 1e-3)
        M = cv2.getRotationMatrix2D((sx, sy), turn, grow)
        M[:, 2] += (tx - sx, ty - sy)
        up = cv2.warpAffine(up, M, SIZE, flags=cv2.INTER_CUBIC).clip(0, 1)
        half = a + flip
        o = half[..., 3:]
        both = half[..., :3] * o + up[..., :3] * (1 - o)
        al = (o + up[..., 3:] * (1 - o))
        a = np.dstack([both / np.maximum(al, 1e-3), al])
    a[..., 3] = cut.clean_alpha(a[..., 3])
    halo = cv2.GaussianBlur(a[..., 3], (0, 0), 9) * c.get("halo", 0.16) * (1 - a[..., 3])  # a breath of light so dark fur reads at night
    o = a[..., 3] + halo
    a[..., :3] = (a[..., :3] * a[..., 3:] + np.array([1, .95, .92], "f4") * halo[..., None]) / np.maximum(o, 1e-3)[..., None]
    a[..., 3] = o
    a = a.clip(0, 1).astype("f4")
    return a, art


def place(c):
    """Accessory art -> figure canvas. cx, cy, w in 832-wide figure units; rot in degrees."""
    if c.get("worn"):
        return worn(c)
    if c.get("wings"):
        return wings(c)
    if c.get("tail"):
        return tail(c)
    im = Image.open(OUT / f"{c['src']}.png").convert("RGBA")
    if c.get("crop"):
        im = im.crop(c["crop"])
    a = np.asarray(im).astype("f4") / 255
    a[..., 3] = cut.clean_alpha(a[..., 3])
    if c.get("erase"):
        a[..., 3] *= 1 - np.asarray(Image.open(ROOT / c["erase"]).convert("L").resize(im.size), "f4") / 255
    if c.get("sat"):  # calm loud colours down to the rest of the wardrobe
        g = (a[..., :3] @ np.array([0.3, 0.59, 0.11], "f4"))[..., None]
        a[..., :3] = (g + (a[..., :3] - g) * c["sat"]).clip(0, 1)
    ys, xs = np.where(a[..., 3] > 0.05)
    a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    if c.get("flip"):
        a = a[:, ::-1]
    a = np.ascontiguousarray(a)
    art = a.copy()
    a[..., :3] *= a[..., 3:]
    h, w = a.shape[:2]
    canvas = np.zeros((SIZE[1], SIZE[0], 4), "f4")
    for cx, cy, tw, rot, mirror in c["at"]:
        s = tw * K / w
        src = cv2.GaussianBlur(a, (0, 0), 0.42 / s) if s < 0.7 else a
        ax, ay = c.get("anchor", (0.5, 0.5))
        r = np.deg2rad(rot)
        sx = -s if mirror else s
        M = np.array([[np.cos(r) * sx, -np.sin(r) * s, 0], [np.sin(r) * sx, np.cos(r) * s, 0]], "f4")
        M[:, 2] = np.array([cx * K, cy * K]) - M[:, :2] @ np.array([ax * w, ay * h])
        p = cv2.warpAffine(src, M, SIZE, flags=cv2.INTER_CUBIC, borderValue=(0, 0, 0, 0)).clip(0, 1)
        canvas = p + canvas * (1 - p[..., 3:])
    al = canvas[..., 3:]
    canvas[..., :3] = np.where(al > 1e-3, canvas[..., :3] / np.maximum(al, 1e-3), 0)
    return canvas.clip(0, 1), art


def scene(name, c):
    im = Image.open(OUT / f"{c['src']}.png").convert("RGB")
    (WEB / "scenes").mkdir(parents=True, exist_ok=True)
    im.save(WEB / f"scenes/{name}.webp", quality=90, method=6)
    t = im.crop((0, round(im.height * .1), im.width, round(im.height * .1 + im.width * 1.08))).resize((250, 270), Image.LANCZOS)
    t.save(WEB / f"scenes/{name}_t.webp", quality=86)
    return dict(src=f"/assets/scenes/{name}.webp", thumb=f"/assets/scenes/{name}_t.webp")


def portrait(layers):
    im = Image.new("RGBA", SIZE)
    man = json.loads(MAN.read_text(encoding="utf-8"))
    for x in sorted(man["body"] + layers, key=lambda x: x["z"]):
        im.alpha_composite(Image.open(WEB.parent / x["src"].lstrip("/")), (x["x"], x["y"]))
    a = np.asarray(im).copy()
    yy, xx = np.mgrid[0:SIZE[1], 0:SIZE[0]] / K
    fade = np.clip((349 - yy) / 34, 0, 1) * np.clip((xx - 262) / 24, 0, 1) * np.clip((580 - xx) / 24, 0, 1)
    a[..., 3] = (a[..., 3] * fade).astype("u1")
    return a


def one(k):
    from pieces import cut_dress, cut_hair, cut_laid, cut_modern, cut_shoes
    cv2.setNumThreads(2)
    c, kind = CFG["items"][k], k.split("_")[0]
    if c.get("drawn"):  # drawn with code on the figure's own canvas (drawn.py, shawl.py, veil.py): nothing to cut
        load = lambda n: np.asarray(Image.open(OUT / f"acc/{n}.png").convert("RGBA")).astype("f4") / 255
        layers = [layer(load(d["src"]), k if not i else f"{k}_{d.get('as', i)}", d["z"], **({"tag": d["tag"]} if d.get("tag") else {})) for i, d in enumerate(c["drawn"])]
        art = np.zeros((SIZE[1], SIZE[0], 4), "f4")
        for d in sorted((d for d in c["drawn"] if d.get("shelf", True)), key=lambda d: d["z"]):
            a = load(d["src"])
            o = a[..., 3:] + art[..., 3:] * (1 - a[..., 3:])
            art[..., :3] = np.where(o > 1e-4, (a[..., :3] * a[..., 3:] + art[..., :3] * art[..., 3:] * (1 - a[..., 3:])) / np.maximum(o, 1e-4), 0)
            art[..., 3:] = o
        if c.get("grip"):
            import grip
            layers.append(layer(grip.fist(), "grip", 29, hides=["hand_l"]))
    elif kind == "acc":
        back = None
        if c.get("cutout"):
            from headgear import cutout
            arr, back, art = cutout(c)
        else:
            arr, art = place(c)
        z = c.get("z", Z.get(c["slot"]))
        if c.get("split"):  # one layer per ear, so they can close in on a narrower hairstyle
            half = round(421 * K)
            l, r = arr.copy(), arr.copy()
            l[:, half:], r[:, :half] = 0, 0
            layers = [layer(l, k, z), layer(r, f"{k}_r", z)]
        else:
            layers = [layer(arr, k, z)] + ([layer(back, f"{k}_back", 8)] if back is not None else [])
        if c.get("grip"):  # her closed hand, painted once, goes over whatever she holds
            import grip
            hand = grip.fist()
            layers = [layer(arr, k, 28), layer(hand, "grip", 29, hides=["hand_l"])]
        if c.get("swap"):  # the same tail on her other side, for hair that falls over this one
            m = 2 * round(421 * K)
            other = np.zeros_like(arr)
            other[:, :m] = arr[:, :m][:, ::-1]
            alt = [layer(other, f"{k}_l", Z[c["slot"]])]
        if c["slot"] == "ears" or c.get("split"):
            art = pair(art, 0.32)
        if c.get("wings"):  # just the painted wings, without the part tucked behind her
            root = np.zeros(SIZE[::-1], "u1")
            for q in c["root"]:
                q = np.array(q, "i4")
                cv2.fillPoly(root, [q], 1)
                cv2.fillPoly(root, [np.stack([2 * round(421 * K) - q[:, 0], q[:, 1]], 1)], 1)
            art = art.copy()
            art[..., 3] *= cv2.GaussianBlur((cv2.dilate(root, np.ones((13, 13), "u1")) == 0).astype("f4"), (0, 0), 3)
            art[..., 3] = np.clip(art[..., 3] * 1.1 - 0.12, 0, 1)
            art[..., :3] = np.clip((art[..., :3] - 0.5) * 1.25 + 0.42, 0, 1)
            art = pair(art, 0.03)
    else:
        layers, art = dict(hair=cut_hair, dress=cut_modern if c.get("modern") else cut_laid if c.get("laid") else cut_dress, shoes=cut_shoes)[kind](CFG, k, c, layer)
    (WEB / "thumbs").mkdir(parents=True, exist_ok=True)
    if kind == "hair":  # hair is shown worn: a small portrait that melts away below the shoulders
        art = np.asarray(portrait(layers)).astype("f4") / 255
        c = dict(c, thumb=[262, 62 if k not in ("hair_updo", "hair_violet") else 34, 580, 352])
    thumb(art, WEB / f"thumbs/{k}.png", c.get("thumb"))
    return dict(layers=layers, **(dict(alt=alt) if c.get("swap") else {}), thumb=f"/assets/thumbs/{k}.png")


def main():
    only = set(sys.argv[1:])
    old = json.loads(MAN.read_text(encoding="utf-8")) if MAN.exists() else {}
    man = dict(canvas=dict(w=SIZE[0], h=SIZE[1]), body=old.get("body", []), items=old.get("items", {}), scenes=old.get("scenes", {}))
    man["items"] = {k: v for k, v in man["items"].items() if "/_dev/" not in v["thumb"]}
    from pieces import cut_body
    want = lambda k: not only or k in only
    if want("body"):
        man["body"] = cut_body(CFG, layer)
    todo = [k for k in CFG["items"] if want(k)]
    if todo:
        with ProcessPoolExecutor(min(3, len(todo))) as ex:
            for k, entry in zip(todo, ex.map(one, todo)):
                man["items"][k] = entry
                print("built", k, flush=True)
    for k, c in CFG["scenes"].items():
        if want(k):
            man["scenes"][k] = scene(k, c)
            print("built", k, flush=True)
    MAN.write_text(json.dumps(man, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
