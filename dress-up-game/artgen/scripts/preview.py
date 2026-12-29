"""preview.py out.jpg x0,y0,x1,y1|full cols "id,id,..." ["id,..."]  - composite outfits exactly like the game does"""
import json, sys
from PIL import Image, ImageDraw
from pathlib import Path
R = Path(__file__).resolve().parent.parent.parent
m = json.load(open(R / "src/data/manifest.json", encoding="utf-8")); W, H = m["canvas"]["w"], m["canvas"]["h"]
out, crop, cols, *looks = sys.argv[1:]; ims = []
BGS = [(92, 64, 116), (238, 214, 226), (120, 150, 130)]
for i, l in enumerate(looks):
    layers = m["body"] + [x for k in l.split(",") if k in m["items"] for x in m["items"][k]["layers"]]
    hid = {t for x in layers for t in x.get("hides", [])}
    c = Image.new("RGBA", (W, H), BGS[i % 3] + (255,))
    for x in sorted((x for x in layers if x.get("tag") not in hid), key=lambda x: x["z"]):
        c.alpha_composite(Image.open(R / "public" / x["src"].lstrip("/")), (x["x"], x["y"]))
    ims.append(c.convert("RGB") if crop == "full" else c.convert("RGB").crop([int(v) for v in crop.split(",")]))
n = min(int(cols), len(ims)); w, h = ims[0].size; s = Image.new("RGB", (w * n, h * ((len(ims) + n - 1) // n)))
for i, im in enumerate(ims): s.paste(im, (i % n * w, i // n * h))
k = min(1, 1900 / s.width, 1900 / s.height); s.resize((round(s.width * k), round(s.height * k)), Image.LANCZOS).save(out, quality=91)
