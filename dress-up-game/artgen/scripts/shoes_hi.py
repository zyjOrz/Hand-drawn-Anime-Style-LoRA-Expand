"""Recolour two pairs, then a close-up detail pass for every pair of shoes."""
import json, sys
from pathlib import Path
import cv2, numpy as np
from PIL import Image
sys.path.insert(0, str(Path(__file__).parent))
import cut, designs as D
from masks import ROOT
BOX = [312, 1000, 532, 1216]
PICK = dict(glass=1, rose=1, phoenix=1, midnight=2, gold=1)
RAMP = dict(rose=((176, 74, 110), (255, 206, 218)), midnight=((26, 34, 88), (150, 172, 246)))
jobs = []
for k, n in PICK.items():
    im = np.asarray(Image.open(ROOT / f"out/shoes/{k}{n}.png").convert("RGB")).astype("f4") / 255
    if k in RAMP:
        L = cut.lab(im); base = np.asarray(Image.open(ROOT / "out/base/c.png").convert("RGB")).astype("f4") / 255
        bg = np.median(L[-14:, :60].reshape(-1, 3), 0)
        pale = (L[..., 1] < 4.5) & (L[..., 2] < 3.2) & (np.linalg.norm(L - bg, axis=-1) > 9) & (np.linalg.norm(L - cut.lab(base), axis=-1) > 5)
        pale[:1040] = False
        pale = cv2.morphologyEx(cv2.morphologyEx(pale.astype("u1"), cv2.MORPH_CLOSE, np.ones((3, 3), "u1")), cv2.MORPH_OPEN, np.ones((2, 2), "u1"))
        w = cv2.GaussianBlur(pale.astype("f4"), (0, 0), 0.7)[..., None]
        t = np.clip((L[..., 0] - 45) / 54, 0, 1)[..., None] ** 1.6
        lo, hi = (np.array(c, "f4") / 255 for c in RAMP[k])
        dark = np.clip(L[..., 0] / 45, 0, 1)[..., None]
        im = im * (1 - w) + ((lo * (1 - t) + hi * t) * dark) * w
    Image.fromarray((im * 255).astype("u1")).save(ROOT / f"out/fix_shoes_{k}.png")
    jobs.append(dict(id=f"hi/shoes_{k}", mode="tile", init=f"out/fix_shoes_{k}.png", crop=BOX, scale=4, tile=1024, strength=0.38, seed=3, steps=26, cfg=5.0,
                     prompt="close-up of feet, wearing " + D.SHOES[k] + ", bare legs, standing, front view, grey background, simple background, soft lighting, delicate lineart, painterly shading, game character illustration",
                     neg="barefoot, extra toes, face, floor, cast shadow, " + D.NEG))
(ROOT / "jobs/shoes_hi.json").write_text(json.dumps(jobs, indent=1), encoding="utf-8")
