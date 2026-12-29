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


def place(c):
    """Accessory art -> figure canvas. cx, cy, w in 832-wide figure units; rot in degrees."""
    if c.get("worn"):
        return worn(c)
    if c.get("wings"):
        return wings(c)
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
    from pieces import cut_dress, cut_hair, cut_shoes
    cv2.setNumThreads(2)
    c, kind = CFG["items"][k], k.split("_")[0]
    if kind == "acc":
        arr, art = place(c)
        layers = [layer(arr, k, Z[c["slot"]])]
        if c["slot"] == "ears":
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
        layers, art = dict(hair=cut_hair, dress=cut_dress, shoes=cut_shoes)[kind](CFG, k, c, layer)
    (WEB / "thumbs").mkdir(parents=True, exist_ok=True)
    if kind == "hair":  # hair is shown worn: a small portrait that melts away below the shoulders
        art = np.asarray(portrait(layers)).astype("f4") / 255
        c = dict(c, thumb=[262, 62 if k not in ("hair_updo", "hair_violet") else 34, 580, 352])
    thumb(art, WEB / f"thumbs/{k}.png", c.get("thumb"))
    return dict(layers=layers, thumb=f"/assets/thumbs/{k}.png")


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
