"""Four made-up faces from one: the painted face is recoloured in place, so every variant sits exactly on her.

Writes public/assets/makeup_<k>.png (only the pixels that change), the thumbnails and the manifest entries.
"""
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
WEB = ROOT / "public/assets"
MAN = ROOT / "src/data/manifest.json"
X, Y, W, H = 560, 280, 152, 150  # the face on the figure canvas
S = 8  # masks are drawn this much larger, then averaged down

IRIS = [((34.0, 61.4), (10.0, 13.0)), ((103.7, 60.6), (9.7, 12.6))]
# eye openings: under the lash line, down to the lower lid
OPEN = [[(12.5, 62), (17, 55), (24, 50.5), (33, 49), (41, 51), (46, 55.5), (47.5, 60), (45.5, 69), (39, 73.5), (33, 74.5), (24, 73), (17, 68.5)],
        [(90, 60), (92, 55), (97, 51), (104, 49), (112, 50), (119, 54), (123.5, 60), (120, 67), (113, 72), (104, 73), (96, 70), (92, 66)]]
# eye shadow: from the inner corner over the crease and out past the last lash
LID = [[(49, 56), (44, 46), (33, 39), (20, 38), (8, 43), (1, 52), (2, 60), (9, 63), (14, 58), (22, 50), (33, 46.5), (43, 50)],
       [(88, 56), (93, 46), (104, 39), (117, 38), (128, 43), (135, 51), (135, 59), (128, 63), (123, 58), (116, 50), (105, 46.5), (95, 50)]]
UNDER = [[(7, 62), (14, 63), (21, 70), (29, 75), (24, 77), (13, 73)], [(130, 62), (123, 63), (117, 70), (109, 75), (114, 77), (125, 73)]]
LIPS = [(57.5, 111.4), (62, 112), (65.5, 111.3), (68.6, 112.4), (71.6, 111.3), (75.5, 112), (79.8, 111.4), (76.8, 115.0), (72.6, 117.9), (68.6, 118.7), (64, 117.9), (60.2, 115.0)]
CHEEK = [((29, 86.5), (13, 6.5)), ((110, 85.5), (13, 6.5))]
GLIMMER = [(17, 45.5, 1.0), (25, 42.2, .7), (10.5, 50, .8), (33, 41.6, .55), (121, 45.5, 1.0), (112, 42.2, .7), (127, 50, .8), (104, 41.6, .55)]

hexa = lambda h: np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], "f4") / 255
LOOKS = dict(
    teal=dict(iris=["#0a2232", "#0d5a72", "#17a3ad", "#6fe3d2", "#ffffff"], shadow="#7cc7bf", wing="#3f98a0", blush="#ff9f86", lips="#ee7f74", gloss=.5, k=(.40, .34, .40, .70)),
    violet=dict(iris=["#1e0f33", "#54298e", "#8f52d6", "#d3b0ff", "#ffffff"], shadow="#b08ad0", wing="#74489e", blush="#f58fb4", lips="#c95b8c", gloss=.45, k=(.40, .32, .40, .74)),
    red=dict(iris=["#2b0610", "#8a1024", "#dd2f43", "#ff9d8c", "#ffffff"], shadow="#e39a86", wing="#b0484a", blush="#f58a83", lips="#c4243a", gloss=.4, k=(.46, .34, .38, .86)),
)


def poly(pts, blur=0.0):
    m = np.zeros((H * S, W * S), "f4")
    cv2.fillPoly(m, [np.round(np.array(pts) * S).astype("i4")], 1.0, cv2.LINE_AA)
    if blur:
        m = cv2.GaussianBlur(m, (0, 0), blur * S)
    return cv2.resize(m, (W, H), interpolation=cv2.INTER_AREA)


def oval(c, r, blur):
    m = np.zeros((H * S, W * S), "f4")
    cv2.ellipse(m, tuple(int(v * S) for v in c), tuple(int(v * S) for v in r), 0, 0, 360, 1.0, -1, cv2.LINE_AA)
    return cv2.resize(cv2.GaussianBlur(m, (0, 0), blur * S), (W, H), interpolation=cv2.INTER_AREA)


def tint(img, col, a):
    """Colour like powder: it stains the skin and keeps every painted line."""
    skin = np.array([0.975, 0.925, 0.900], "f4")
    return img * (1 - a[..., None]) + np.clip(img * hexa(col) / skin, 0, 1) * a[..., None]


def paint(face, L):
    out = face.copy()
    lum = face @ np.array([.299, .587, .114], "f4")
    hole = np.max([poly(p, .35) for p in OPEN], 0)
    ks, kw, kb, kl = L["k"]
    lid = np.max([poly(p, 3.0) for p in LID], 0)
    outer = np.clip((np.abs(np.mgrid[0:H, 0:W][1] - 68.7) - 26) / 34, 0, 1)
    ink = np.clip((lum - .30) / .35, 0, 1)  # the lashes stay as they were drawn
    skin = (1 - hole) * (.25 + .75 * ink)
    out = tint(out, L["shadow"], np.clip(lid * 1.25, 0, 1) * ks * (.55 + .45 * outer) * skin)
    out = tint(out, L["wing"], np.clip(lid * 1.2, 0, 1) * outer ** 1.6 * kw * skin)
    out = tint(out, L["shadow"], np.max([poly(p, 1.8) for p in UNDER], 0) * ks * .7 * skin)
    out = tint(out, L["blush"], np.max([oval(c, r, 6.5) for c, r in CHEEK], 0) * kb * (1 - hole))
    # lips: the tint follows the painted shape and keeps its shine
    lips = poly(LIPS, .75)
    shine = np.clip((lum - .93) / .06, 0, 1) * L["gloss"] * poly([(64, 114), (74, 114), (74, 118.4), (64, 118.4)], .6)
    out = tint(out, L["lips"], lips * kl * (1 - shine))
    # irises: darkness decides the new colour, so the pupil, the starlight and the rim stay where they were
    ramp = np.array([hexa(h) for h in L["iris"]])
    at = [0.0, .30, .58, .84, 1.0]
    new = np.stack([np.interp(np.clip((lum - .10) / .87, 0, 1), at, ramp[:, i]) for i in range(3)], -1).astype("f4")
    iris = np.max([oval(c, r, .55) for c, r in IRIS], 0) * hole
    grey = 1 - np.clip((face.max(-1) - face.min(-1)) / .10, 0, 1)
    iris *= 1 - .55 * grey * np.clip((lum - .72) / .12, 0, 1) * np.clip(1 - iris * .4, 0, 1)
    out = out * (1 - iris[..., None]) + new * iris[..., None]
    for x, y, a in GLIMMER:
        g = np.zeros((H, W), "f4")
        g[int(y), int(x)] = 1
        g = cv2.GaussianBlur(g, (0, 0), .62)
        out = out + (1 - out) * (g / g.max() * a * .75)[..., None]
    return np.clip(out, 0, 1)


# faces with an expression of their own: painted anew inside the outline of her features, then laid over the original
FACES = json.loads((ROOT / "artgen/jobs/faces.json").read_text(encoding="utf-8")) if (ROOT / "artgen/jobs/faces.json").exists() else {}
BOX = (450, 90, 810, 525)  # the close-up on the figure canvas
EDGE = [(566, 300), (690, 300), (697, 318), (699, 357), (683, 389), (656, 412), (631, 420), (605, 412), (579, 389), (560, 357), (561, 318)]


def expression(body, c):
    """The new features, their skin brought to exactly the tone around them."""
    x0, y0, x1, y1 = BOX
    new = np.asarray(Image.open(ROOT / f"artgen/out/face/{c['src']}.png").convert("RGB").resize((x1 - x0, y1 - y0), Image.LANCZOS)).astype("f4") / 255
    old = body[y0:y1, x0:x1]
    here = lambda q: np.array([(x - x0, y - y0) for x, y in q], "i4")
    if c.get("clean"):  # stray strands across the cheek: the skin around them closes over
        w = np.zeros(new.shape[:2], "f4")
        cv2.fillPoly(w, [here(q) for q in c["clean"]], 1.0)
        smooth = cv2.GaussianBlur(cv2.medianBlur(np.round(new * 255).astype("u1"), 21).astype("f4") / 255, (0, 0), 2)
        w = cv2.GaussianBlur(w, (0, 0), 1.2)[..., None]
        new = new * (1 - w) + smooth * w
    if c.get("cover"):  # a thick lock in front of the cheek: bare skin from around it
        w = np.zeros(new.shape[:2], "f4")
        cv2.fillPoly(w, [here(q) for q in c["cover"]], 1.0)
        lit = ((new @ np.array([.299, .587, .114], "f4") > .87) & (new[..., 0] > new[..., 2]) & (w < .5)).astype("f4")
        f = cv2.GaussianBlur(np.dstack([new * lit[..., None], lit]).astype("f4"), (0, 0), 9)
        w = cv2.GaussianBlur(w, (0, 0), 1.0)[..., None]
        new = new * (1 - w) + f[..., :3] / np.maximum(f[..., 3:], 1e-3) * w
    for x, y, rx, ry in c.get("crimson", []):  # pink irises turn red
        yy, xx = np.mgrid[0:new.shape[0], 0:new.shape[1]]
        L = cv2.cvtColor(new, cv2.COLOR_RGB2LAB)
        w = np.clip((1.12 - np.hypot((xx + x0 - x) / rx, (yy + y0 - y) / ry)) * 6, 0, 1) * np.clip((L[..., 1] - 8) / 14, 0, 1)
        L[..., 2] = L[..., 2] * (1 - w) + L[..., 1] * .62 * w
        L[..., 0] *= 1 - .16 * w
        new = np.clip(cv2.cvtColor(L.astype("f4"), cv2.COLOR_LAB2RGB), 0, 1)
    for x, y, h in c.get("tears", []):  # a tear on its way down: a wet trail and a drop with a point of light
        k = 8
        trail, drop, light = (np.zeros((new.shape[0] * k, new.shape[1] * k), "f4") for _ in range(3))
        at = lambda u, v: (round((u - x0) * k), round((v - y0) * k))
        cv2.fillPoly(trail, [np.array([at(x - 1.3, y), at(x + 1.3, y), at(x + .8, y + h), at(x - .8, y + h)], "i4")], 1.0)
        cv2.fillPoly(drop, [np.array([at(x + 3.1 * np.sin(t) * np.sin(t / 2) ** 1.3, y + h + 3.6 - 5.2 * np.cos(t)) for t in np.linspace(0, 2 * np.pi, 60)], "i4")], 1.0)
        cv2.ellipse(light, at(x - 1, y + h + 5), (round(.8 * k), round(1.3 * k)), 0, 0, 360, 1.0, -1)
        rim = np.clip(drop - cv2.erode(drop, np.ones((7, 7), "u1")), 0, 1)
        for g, tone, o in ((trail, (1, 1, 1), .42), (drop, (.86, .94, 1), .55), (rim, (.55, .66, .84), .62), (light, (1, 1, 1), .95)):
            w = cv2.resize(cv2.GaussianBlur(g, (0, 0), 2.6), new.shape[1::-1], interpolation=cv2.INTER_AREA)[..., None] * o
            new = new * (1 - w) + np.array(tone, "f4") * w
    new = new.astype("f4")
    m = np.zeros(new.shape[:2], "f4")
    cv2.fillPoly(m, [np.array([(x - x0, y - y0) for x, y in c.get("edge", EDGE)], "i4")], 1.0, cv2.LINE_AA)
    core = cv2.erode(m, np.ones((9, 9), "u1"))
    ring = (m > .5) & (core < .5) & (old[..., 3] > .9) & (np.abs(new - old[..., :3]).max(-1) < .09)
    new = np.clip(new + np.median((old[..., :3] - new)[ring], 0), 0, 1)
    if c.get("sat"):
        g = (new @ np.array([.3, .59, .11], "f4"))[..., None]
        new = np.clip(g + (new - g) * c["sat"], 0, 1)
    a = np.clip(cv2.GaussianBlur(m, (0, 0), 3.2) * 1.25 - .12, 0, 1) * old[..., 3]
    return np.round(new * 255).astype("u1"), np.round(a * 255).astype("u1"), x0, y0


def layer(man, o):
    im = Image.new("RGBA", (man["canvas"]["w"], man["canvas"]["h"]))
    for x in sorted(man["body"] + o, key=lambda x: x["z"]):
        if x.get("tag") != "slip":
            im.alpha_composite(Image.open(WEB.parent / x["src"].lstrip("/")).convert("RGBA"), (x["x"], x["y"]))
    return im


def thumb(man, own):
    """A close-up in an oval, with the dark hair framing the colours."""
    x0, y0, w = 545, 252, 182
    im = layer(man, own + man["items"]["hair_raven"]["layers"]).crop((x0, y0, x0 + w, y0 + w))
    a = np.asarray(im.resize((264, 264), Image.LANCZOS)).copy()
    yy, xx = np.mgrid[0:264, 0:264].astype("f4")
    d = np.hypot((xx - 131.5) / 128, (yy - 131.5) / 131)
    a[..., 3] = (a[..., 3] * np.clip((1 - d) / .012, 0, 1)).astype("u1")
    return Image.fromarray(a)


def main():
    man = json.loads(MAN.read_text(encoding="utf-8"))
    b = next(x for x in man["body"] if x["src"].endswith("/body.png"))
    base = np.asarray(Image.open(WEB / "body.png").convert("RGBA"))[Y - b["y"]:Y - b["y"] + H, X - b["x"]:X - b["x"] + W]
    face = base[..., :3].astype("f4") / 255
    items = {"makeup_natural": dict(layers=[], thumb="/assets/thumbs/makeup_natural.webp")}
    for k, L in LOOKS.items():
        new = np.round(paint(face, L) * 255).astype("u1")
        moved = (np.abs(new.astype("i4") - base[..., :3]).max(-1) > 0) & (base[..., 3] > 0)
        moved = cv2.dilate(moved.astype("u1"), np.ones((3, 3), "u1")) > 0
        a = np.where(moved, base[..., 3], 0).astype("u1")
        ys, xs = np.where(a > 0)
        x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
        Image.fromarray(np.dstack([new, a])[y0:y1, x0:x1]).save(WEB / f"makeup_{k}.png", optimize=True)
        items[f"makeup_{k}"] = dict(layers=[dict(src=f"/assets/makeup_{k}.png", z=22, x=int(X + x0), y=int(Y + y0), w=int(x1 - x0), h=int(y1 - y0))], thumb=f"/assets/thumbs/makeup_{k}.webp")
    whole = np.zeros((man["canvas"]["h"], man["canvas"]["w"], 4), "f4")
    art = np.asarray(Image.open(WEB / "body.png").convert("RGBA")).astype("f4") / 255
    whole[b["y"]:b["y"] + b["h"], b["x"]:b["x"] + b["w"]] = art
    for k, c in FACES.items():
        new, a, x0, y0 = expression(whole, c)
        ys, xs = np.where(a > 0)
        l, t, u, v = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
        Image.fromarray(np.dstack([new, a])[t:v, l:u]).save(WEB / f"makeup_{k}.png", optimize=True)
        items[f"makeup_{k}"] = dict(layers=[dict(src=f"/assets/makeup_{k}.png", z=22, x=int(x0 + l), y=int(y0 + t), w=int(u - l), h=int(v - t))], thumb=f"/assets/thumbs/makeup_{k}.webp")
    for k, it in items.items():
        thumb(man, it["layers"]).save(WEB / f"thumbs/{k}.webp", quality=88, method=6)
    man["items"] = {**{k: v for k, v in man["items"].items() if not k.startswith("makeup_")}, **items}
    MAN.write_text(json.dumps(man, indent=1), encoding="utf-8")
    print({k: v["layers"] for k, v in items.items()})


if __name__ == "__main__":
    main()
