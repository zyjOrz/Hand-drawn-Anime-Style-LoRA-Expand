"""App icon from the game's own layers: icon.py out.jpg  - three candidates | icon.py final N  - writes public/icons"""
import json
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter
ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT.parent / "public"
MAN = json.loads((ROOT.parent / "src/data/manifest.json").read_text(encoding="utf-8"))
LOOKS = [("scene_palace", ["dress_phoenix", "hair_updo", "acc_phoenixpin"], (631, 312, 222)),
         ("scene_garden", ["dress_peony", "hair_raven", "acc_garland", "acc_pearlear"], (631, 330, 215)),
         ("scene_garden", ["dress_swan", "hair_silver", "acc_wings", "acc_tiara", "acc_sapphire"], (631, 325, 235))]
S = 1024


def figure(ids):
    items = [MAN["items"][i] for i in ids]
    hide = {h for it in items for l in it["layers"] for h in l.get("hides", [])}
    layers = [l for l in MAN["body"] if l.get("part", l.get("id")) not in hide and Path(l["src"]).stem not in hide] + [l for it in items for l in it["layers"]]
    im = Image.new("RGBA", (MAN["canvas"]["w"], MAN["canvas"]["h"]))
    for l in sorted(layers, key=lambda l: l["z"]):
        im.alpha_composite(Image.open(WEB / l["src"].lstrip("/")).convert("RGBA"), (l["x"], l["y"]))
    return im


def icon(scene, ids, view, pad=1.0):
    """view = centre x, centre y and half width on the figure canvas; pad > 1 leaves room for round masks"""
    cx, cy, r = view[0], view[1], view[2] * pad
    bg = Image.open(WEB / MAN["scenes"][scene]["src"].lstrip("/")).convert("RGB")
    w = round(bg.width * 0.8)
    x = (bg.width - w) // 2
    bg = bg.crop((x, round(bg.height * .02), x + w, round(bg.height * .02) + w)).resize((S, S), Image.LANCZOS).filter(ImageFilter.GaussianBlur(9))
    bg = ImageEnhance.Brightness(bg).enhance(0.92).convert("RGBA")
    yy, xx = np.mgrid[0:S, 0:S] / S
    glow = np.clip(1 - np.hypot(xx - .5, yy - .42) / .62, 0, 1) ** 1.4 * 0.55
    bg.alpha_composite(Image.fromarray(np.dstack([np.full((S, S), 255), np.full((S, S), 226), np.full((S, S), 240), glow * 255]).astype("u1"), "RGBA"))
    pad_px = 400
    f = figure(ids)
    big = Image.new("RGBA", (f.width + 2 * pad_px, f.height + 2 * pad_px))
    big.paste(f, (pad_px, pad_px))
    f = big.crop([round(v + pad_px) for v in (cx - r, cy - r, cx + r, cy + r)]).resize((S, S), Image.LANCZOS)
    shade = Image.new("RGBA", (S, S), (38, 18, 56, 0))
    shade.putalpha(f.getchannel("A").filter(ImageFilter.GaussianBlur(26)).point(lambda v: round(v * .5)))
    bg.alpha_composite(shade)
    bg.alpha_composite(f)
    return bg.convert("RGB")


if __name__ == "__main__":
    if sys.argv[1] == "final":
        scene, ids, view = LOOKS[int(sys.argv[2])]
        out = WEB / "icons"
        out.mkdir(exist_ok=True)
        full, safe = icon(scene, ids, view), icon(scene, ids, view, 1.22)
        for n, im, s in (("icon-192", full, 192), ("icon-512", full, 512), ("maskable-512", safe, 512), ("apple-touch-icon", full, 180)):
            im.resize((s, s), Image.LANCZOS).quantize(256, dither=Image.Dither.FLOYDSTEINBERG).save(out / f"{n}.png", optimize=True) if s <= 192 and n != "apple-touch-icon" else im.resize((s, s), Image.LANCZOS).save(out / f"{n}.png", optimize=True)
    else:
        sheet = Image.new("RGB", (3 * 560, 860), (236, 232, 240))
        for i, (scene, ids, view) in enumerate(LOOKS):
            for pad, size, (x, y), rad in ((1, 512, (24, 20), .225), (1.22, 230, (24, 580), .5), (1, 120, (300, 620), .225), (1, 60, (450, 650), .225)):
                im = icon(scene, ids, view, pad).resize((size, size), Image.LANCZOS)
                m = Image.new("L", (size * 4, size * 4))
                ImageDraw.Draw(m).rounded_rectangle((0, 0, size * 4 - 1, size * 4 - 1), rad * size * 4, fill=255)
                sheet.paste(im, (i * 560 + x, y), m.resize((size, size), Image.LANCZOS))
        sheet.save(sys.argv[1], quality=92)
