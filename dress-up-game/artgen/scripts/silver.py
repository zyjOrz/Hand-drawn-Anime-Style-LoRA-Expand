"""Silver hair: the well-placed head of one render joined to the fuller lengths of another, and lifted off the backdrop."""
import json, sys
from pathlib import Path
import cv2, numpy as np
from PIL import Image
sys.path.insert(0, str(Path(__file__).parent))
import cut
from masks import ROOT
r = lambda p: np.asarray(Image.open(ROOT / p).convert("RGB")).astype("f4") / 255
top, low, guide, base = r("out/hair/silver3.png"), r("out/hair/silver2.png"), r("out/hair_guide_silver.png"), r("out/base/c.png")
body = cv2.dilate(np.load(ROOT / "masks/body.npy").astype("u1"), np.ones((3, 3), "u1")) > 0
yy = np.mgrid[0:1216, 0:832][0]
w = np.clip((yy - 318) / 40, 0, 1)[..., None]
im = top * (1 - w) + low * w
im = np.where(body[..., None] & (yy > 330)[..., None], top, im)
S = cut.lab(im)  # shoulders and hands of the second render that stick out beside the figure
flesh = ~body & (yy > 285) & (S[..., 1] > 2.2) & (S[..., 2] > -2)
flesh = cv2.dilate(cv2.morphologyEx(flesh.astype("u1"), cv2.MORPH_OPEN, np.ones((2, 2), "u1")), np.ones((7, 7), "u1")) > 0
shy = cv2.GaussianBlur(cv2.inpaint((im * 255).astype("u1"), (flesh | body).astype("u1"), 5, cv2.INPAINT_TELEA), (0, 0), 1).astype("f4") / 255
im = np.where((flesh & ~body)[..., None], np.where((yy < 372)[..., None], top, shy), im)
L = cut.lab(im); bg = np.median(L[-14:, :60].reshape(-1, 3), 0)
hair = ~body & (yy > 250) & (yy < 1000) & ((L[..., 2] < bg[2] - 2.5) | (L[..., 0] > bg[0] + 7))
hair = cv2.morphologyEx(cv2.morphologyEx(hair.astype("u1"), cv2.MORPH_CLOSE, np.ones((5, 5), "u1")), cv2.MORPH_OPEN, np.ones((3, 3), "u1"))
k = cv2.GaussianBlur(hair.astype("f4"), (0, 0), 1.2)
L[..., 0] += k * np.clip(86 - L[..., 0], 0, 30) * 0.62; L[..., 1] += k * 1.5; L[..., 2] -= k * 1.5
out = cv2.cvtColor(L, cv2.COLOR_LAB2RGB).clip(0, 1)
Image.fromarray((out * 255).astype("u1")).save(ROOT / "out/hair/silver4.png")
