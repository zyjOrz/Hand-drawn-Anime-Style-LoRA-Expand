"""Second pass for hair: repaint only the rim around the face, so fringe and side locks flow over the temples."""
import json, sys
from pathlib import Path
import cv2, numpy as np
from PIL import Image, ImageFilter
sys.path.insert(0, str(Path(__file__).parent))
import cut, designs as D, make_masks as M
from masks import poly, ROOT
CORE = [(385,211),(454,211),(457,236),(447,260),(421,280),(396,260),(382,236)]
KEYS = sys.argv[1:] or "raven silver rose honey updo lilac".split()
ring = poly([[(352,150),(488,150),(492,250),(470,292),(368,292),(348,250)]], [CORE, M.NECK], blur=3)
ring.save(ROOT / "masks/hair_edge.png")
base = np.asarray(Image.open(ROOT / "out/base/c.png").convert("RGB")).astype("f4") / 255
near = np.asarray(poly([M.FACE], blur=0).filter(ImageFilter.MaxFilter(17))) > 127
inside = np.asarray(poly([M.CUT["features"][0][0]], blur=0)) > 127
jobs = []
for k in KEYS:
    im = np.asarray(Image.open(ROOT / f"out/hair/{k}1.png").convert("RGB")).astype("f4") / 255
    same = np.linalg.norm(cut.lab(im) - cut.lab(base), axis=-1) < 16
    dark = cut.lab(base)[..., 0] < 62
    old = (near & ~inside & same & dark).astype("u1")
    old = cv2.dilate(old, np.ones((3, 3), "u1")) * (~inside)
    skin = cut.lab(base)[..., 0] > 80  # do not smear face colour into the locks
    unknown = ((old > 0) | (near & skin)).astype("u1")
    fill = cv2.inpaint((im * 255).astype("u1"), unknown, 4, cv2.INPAINT_TELEA)
    out = np.where(old[..., None] > 0, fill, (im * 255).astype("u1")).astype("u1")
    Image.fromarray(out).save(ROOT / f"out/hair_edge_{k}.png")
    jobs.append(dict(id=f"hair/{k}3", prompt=D.WHO + D.HAIR[k] + ", strapless white short slip dress, bare shoulders, grey background" + D.END,
                     neg="hat, hair ornament, jewelry, earrings, " + D.NEG, w=832, h=1216, seed=11, steps=30, cfg=5.0,
                     init=f"out/hair_edge_{k}.png", mask="masks/hair_edge.png", strength=0.58))
(ROOT / ("jobs/hair_edge_%s.json" % KEYS[0] if sys.argv[1:] else "jobs/hair_edge.json")).write_text(json.dumps(jobs, indent=1), encoding="utf-8")
