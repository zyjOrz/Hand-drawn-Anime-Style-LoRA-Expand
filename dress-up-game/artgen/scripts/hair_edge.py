"""Second pass for hair: repaint only the rim around the face, so fringe and side locks flow over the temples."""
import json, sys
from pathlib import Path
import cv2, numpy as np
from PIL import Image, ImageFilter
sys.path.insert(0, str(Path(__file__).parent))
import cut, designs as D, make_masks as M
from masks import poly, ROOT
CORE = [(385,211),(454,211),(457,236),(447,260),(421,280),(396,260),(382,236)]
PICK = dict((a.split("=") + ["1"])[:2] for a in (sys.argv[1:] or "raven silver rose honey updo lilac".split()))  # name=seed of the picked painting
KEYS = list(PICK)
PALE = "ice bunbun sunny frost latte".split()
ring = poly([[(352,150),(488,150),(492,250),(470,292),(368,292),(348,250)]], [CORE, M.NECK], blur=3)
ring.save(ROOT / "masks/hair_edge.png")
base = np.asarray(Image.open(ROOT / "out/base/c.png").convert("RGB")).astype("f4") / 255
near = np.asarray(poly([M.FACE], blur=0).filter(ImageFilter.MaxFilter(17))) > 127
inside = np.asarray(poly([M.CUT["features"][0][0]], blur=0)) > 127
jobs = []
for k in KEYS:
    im = np.asarray(Image.open(ROOT / f"out/hair/{k}{PICK[k]}.png").convert("RGB")).astype("f4") / 255
    same = np.linalg.norm(cut.lab(im) - cut.lab(base), axis=-1) < 16
    dark = cut.lab(base)[..., 0] < 62
    old = (near & ~inside & same & dark).astype("u1")
    old = cv2.dilate(old, np.ones((3, 3), "u1")) * (~inside)
    skin = cut.lab(base)[..., 0] > 80  # do not smear face colour into the locks
    unknown = ((old > 0) | (near & skin)).astype("u1")
    fill = cv2.inpaint((im * 255).astype("u1"), unknown, 4, cv2.INPAINT_TELEA)
    out = np.where(old[..., None] > 0, fill, (im * 255).astype("u1")).astype("u1")
    if k in PALE:  # stray lashes and brows painted over pale locks: close the thin dark lines above and beside the eyes
        L = cut.lab(out.astype("f4") / 255)[..., 0]
        shut = cv2.morphologyEx(L, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13)))
        yy, xx = np.mgrid[:1216, :832]
        line = (shut - L > 22) & (L < 68) & (np.asarray(ring) > 60) & (yy < 236) & ((yy < 197) | (np.abs(xx - 421) > 45))
        out = cv2.inpaint(out, cv2.dilate(line.astype("u1"), np.ones((5, 5), "u1")), 4, cv2.INPAINT_TELEA)
    mask = "masks/hair_edge.png"
    if k == "ink":  # the painting came with a crown: put hair and backdrop there instead, and have it repainted
        crown = [(364,140),(364,112),(378,100),(398,92),(418,70),(434,66),(462,84),(494,106),(494,150),(478,146),(452,128),(414,120),(388,128),(372,146)]
        air = [(429,70),(440,96),(456,112),(474,125),(486,144),(520,150),(520,60),(440,50)]
        s = lambda q: (np.asarray(poly([q], blur=1.2)).astype("f4") / 255)[..., None]
        c_ = s(crown)
        out = out * (1 - c_) + (np.array([46., 38, 54]) * (1 - s(air)) + np.array([136., 148, 144]) * s(air)) * c_
        out = out.astype("u1")
        mask = "masks/hair_edge_ink.png"
        wide = np.maximum(np.asarray(ring), np.asarray(poly([crown], blur=4).filter(ImageFilter.MaxFilter(9))))
        Image.fromarray(wide).save(ROOT / mask)
    Image.fromarray(out).save(ROOT / f"out/hair_edge_{k}.png")
    jobs.append(dict(id=f"hair/{k}9", prompt=D.WHO + D.HAIR[k] + ", strapless white short slip dress, bare shoulders, grey background" + D.END,
                     neg="hat, hair ornament, jewelry, earrings, " + D.NEG, w=832, h=1216, seed=11, steps=30, cfg=5.0,
                     init=f"out/hair_edge_{k}.png", mask=mask, strength=0.66 if k == "ink" else 0.58))
(ROOT / "jobs/hair_edge.json").write_text(json.dumps(jobs, indent=1), encoding="utf-8")
