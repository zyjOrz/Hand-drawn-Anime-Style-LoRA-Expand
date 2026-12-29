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
    for k, it in items.items():
        thumb(man, it["layers"]).save(WEB / f"thumbs/{k}.webp", quality=88, method=6)
    man["items"] = {**{k: v for k, v in man["items"].items() if not k.startswith("makeup_")}, **items}
    MAN.write_text(json.dumps(man, indent=1), encoding="utf-8")
    print({k: v["layers"] for k, v in items.items()})


if __name__ == "__main__":
    main()
