"""Turn the large layers into WebP (alpha kept exactly) so that the whole wardrobe stays small enough to keep offline."""
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
from PIL import Image
ROOT = Path(__file__).resolve().parents[2]
MAN = ROOT / "src/data/manifest.json"
man = json.loads(MAN.read_text(encoding="utf-8"))
parts = [man["body"], *(v.get("layers", []) for v in man["items"].values()), *(v.get("alt", []) for v in man["items"].values())]


def slim(src):
    p = ROOT / "public" / src.lstrip("/")
    w = p.with_suffix(".webp")
    if p.suffix != ".png" or not p.exists() or p.stat().st_size < 30_000:
        return src, 0, 0
    im = Image.open(p).convert("RGBA")
    im.save(w, quality=93, alpha_quality=100, method=5)
    x, y = (np.asarray(i).astype("f4") for i in (im, Image.open(w).convert("RGBA")))
    if (np.abs(x - y)[..., :3].max(-1) * x[..., 3]).sum() > 3 * x[..., 3].sum():  # fine jewellery keeps every pixel
        im.save(w, lossless=True, quality=70, method=5)
    b, a = p.stat().st_size, w.stat().st_size
    if a > b * 0.9:
        w.unlink()
        return src, b, b
    p.unlink()
    return src[:-4] + ".webp", b, a


names = sorted({layer["src"] for part in parts for layer in part})
with ThreadPoolExecutor(6) as pool:
    done = dict(zip(names, pool.map(slim, names)))
for part in parts:
    for layer in part:
        layer["src"] = done[layer["src"]][0]
MAN.write_text(json.dumps(man, indent=1), encoding="utf-8")
print(f"{sum(d[1] for d in done.values()) / 1e6:.1f} MB -> {sum(d[2] for d in done.values()) / 1e6:.1f} MB")
