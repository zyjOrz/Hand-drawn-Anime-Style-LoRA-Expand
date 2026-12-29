"""Shared helpers: polygon masks on the 832x1216 figure canvas and overlay previews."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
ROOT = Path(__file__).resolve().parent.parent
W, H = 832, 1216

def poly(shapes, minus=(), blur=6, size=(W, H)):
    """shapes: list of point lists, or ('ellipse', x0, y0, x1, y1)"""
    im = Image.new("L", size, 0); d = ImageDraw.Draw(im)
    for group, val in ((shapes, 255), (minus, 0)):
        for s in group:
            d.ellipse(s[1:], fill=val) if s[0] == "ellipse" else d.polygon([tuple(p) for p in s], fill=val)
    return im.filter(ImageFilter.GaussianBlur(blur)) if blur else im

def flat(img, color=(214, 208, 220)):
    bg = Image.new("RGBA", img.size, color + (255,)); bg.alpha_composite(img.convert("RGBA")); return bg.convert("RGB")

def sheet(paths, out, cols=4, h=900, crop=None, bg=(214, 208, 220)):
    ims = []
    for p in paths:
        im = Image.open(p)
        if crop: im = im.crop(crop)
        im = flat(im, bg) if im.mode == "RGBA" else im.convert("RGB")
        ims.append(im.resize((round(im.width * h / im.height), h), Image.LANCZOS))
    w = max(i.width for i in ims); rows = (len(ims) + cols - 1) // cols
    s = Image.new("RGB", (w * min(cols, len(ims)), h * rows), "white"); d = ImageDraw.Draw(s)
    for i, (im, p) in enumerate(zip(ims, paths)):
        s.paste(im, (i % cols * w, i // cols * h)); d.text((i % cols * w + 6, i // cols * h + 4), Path(p).stem, fill=(200, 0, 60))
    s.save(out, quality=90)

if __name__ == "__main__":  # masks.py out.jpg cols height files...
    sheet(sys.argv[4:], sys.argv[1], int(sys.argv[2]), int(sys.argv[3]))
