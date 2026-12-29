"""Robes: long sleeves that cover the hands.  Paint over the odd hands, then repaint only the cuffs."""
import json, sys
from pathlib import Path
import cv2, numpy as np
from PIL import Image
sys.path.insert(0, str(Path(__file__).parent))
import designs as D
from masks import poly, ROOT
read = lambda p: np.asarray(Image.open(ROOT / p).convert("RGB")).astype("f4")
soft = lambda q, b: (np.asarray(poly([q], blur=b)).astype("f4") / 255)[..., None]
JOB = dict(
    phoenix=dict(clear=[[(150,640),(206,624),(214,655),(224,690),(224,722),(150,722)], [(652,630),(642,655),(624,692),(636,734),(712,734),(712,650)]],
                 fill=[([(206,608),(262,600),(276,640),(286,700),(262,718),(228,692),(214,652)], (104,38,46)), ([(566,600),(632,600),(653,612),(645,640),(628,680),(606,716),(575,716),(563,650)], (104,38,46))]),
    jade=dict(clear=[[(200,664),(228,654),(244,692),(244,728),(200,728)]],
              fill=[([(230,626),(262,620),(278,668),(270,692),(248,692),(234,656)], (226,230,236)), ([(550,640),(584,634),(614,622),(624,660),(588,726),(550,732)], (222,227,234))]))
AREA = [[(150,596),(290,596),(300,740),(150,740)], [(545,596),(712,596),(712,740),(540,740)]]
jobs = []
for k, c in JOB.items():
    im = read(f"out/dress/{k}9.png"); flat = np.median(im[-12:, :50].reshape(-1, 3), 0)
    for q, col in c["fill"]: w = soft(q, 2); im = im * (1 - w) + np.array(col, "f4") * w
    for q in c["clear"]: w = soft(q, 1.5); im = im * (1 - w) + flat * w
    im += np.random.default_rng(1).normal(0, 3, im.shape)
    Image.fromarray(im.clip(0, 255).astype("u1")).save(ROOT / f"out/fix_{k}8.png")
    poly(AREA, blur=5).save(ROOT / "masks/cuffs.png")
    look = D.DRESS[k]
    for s in (1, 2):
        jobs.append(dict(id=f"dress/{k}8{s}", prompt="wide long sleeves, sleeves past fingers, hands hidden inside sleeves, flowing cloth cuffs, " + look + ", grey background" + D.END,
                         neg="hands, fingers, fingernails, bare arms, holding, " + D.NEG, w=832, h=1216, seed=s, steps=30, cfg=5.5, init=f"out/fix_{k}8.png", mask="masks/cuffs.png", strength=0.62))
(ROOT / "jobs/sleeves.json").write_text(json.dumps(jobs, indent=1), encoding="utf-8")
