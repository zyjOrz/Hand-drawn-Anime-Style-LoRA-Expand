"""High-resolution figure: refined body + separately repainted face, blended on the shared canvas."""
import cv2, numpy as np
from PIL import Image
from masks import ROOT
body = np.asarray(Image.open(ROOT / "out/hi/base_c.png").convert("RGB")).astype("f4") / 255
face = Image.open(ROOT / "out/hi/face1.png").convert("RGB")
f = np.asarray(face).astype("f4") / 255
# soften the hard white dot on the nose into a small highlight
g = f.mean(-1); yy, xx = np.mgrid[0:f.shape[0], 0:f.shape[1]]; s = f.shape[1] / 640
spot = ((g > .985) & (np.hypot(xx - 329 * s, yy - 422 * s) < 24 * s)).astype("u1")
spot = cv2.dilate(spot, np.ones((9, 9), "u1"))
heal = cv2.inpaint((f * 255).astype("u1"), spot, 9, cv2.INPAINT_TELEA).astype("f4") / 255
w = cv2.GaussianBlur(spot.astype("f4"), (0, 0), 5)[..., None] * 0.86
f = f * (1 - w) + heal * w
x0, y0, x1, y1 = 474, 168, 774, 468
small = cv2.resize(f, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA)
small = np.clip(small + 0.35 * (small - cv2.GaussianBlur(small, (0, 0), 1.0)), 0, 1)
m = np.zeros((y1 - y0, x1 - x0), "f4"); cv2.ellipse(m, (150, 118), (118, 150), 0, 0, 360, 1, -1); m = cv2.GaussianBlur(m, (0, 0), 7)[..., None]
r = body[y0:y1, x0:x1]
# match skin tone where they meet (cheek ring)
ring = (m[..., 0] > .35) & (m[..., 0] < .65) & (r.mean(-1) > .7) & (small.mean(-1) > .7)
small = np.clip(small + (np.median(r[ring], 0) - np.median(small[ring], 0)) * 0.8, 0, 1) if ring.sum() > 50 else small
body[y0:y1, x0:x1] = r * (1 - m) + small * m
Image.fromarray((body * 255).round().astype("u1")).save(ROOT / "out/base/hi.png")
