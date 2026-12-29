"""Round portraits of the three story leads, cut from out/men."""
from pathlib import Path
from PIL import Image
ROOT = Path(__file__).resolve().parents[2]
PICK = dict(adrian=("adrian9", 428, 352), yun=("yun33", 376, 424), julian=("julian21", 424, 376))  # file, middle of the face
for k, (f, x, y) in PICK.items():
    im = Image.open(ROOT / f"artgen/out/men/{f}.png").convert("RGB")
    r = 318
    y = max(y, r)
    im.crop((x - r, y - r, x + r, y + r)).resize((300, 300), Image.LANCZOS).save(ROOT / f"public/assets/story/{k}.webp", quality=88, method=6)
