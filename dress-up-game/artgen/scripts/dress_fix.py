"""Local repairs before the detail pass: leftover white slip at the bust sides, and extra hands painted at wide cuffs."""
import json, sys
from pathlib import Path
import cv2, numpy as np
from PIL import Image
sys.path.insert(0, str(Path(__file__).parent))
import cut, designs as D, make_masks as M
from masks import poly, ROOT
PICK = dict(peony=3, midnight=3, gold=3, lavender=3, phoenix=3, jade=2, mage=1)
ERASE = dict(
    phoenix=[[(146,640),(196,634),(206,650),(204,668),(214,700),(214,722),(146,722)], [(694,722),(628,722),(632,690),(640,662),(636,650),(645,634),(700,640)]],
    jade=[[(200,676),(262,684),(262,770),(196,770)], [(612,664),(640,642),(700,660),(700,760),(608,760)]],
    mage=[[(150,628),(180,608),(214,600),(229,606),(229,628),(212,650),(200,700),(150,710)], [(602,600),(612,594),(645,604),(690,650),(690,700),(645,700),(622,650),(602,628)]])
FILL = dict(phoenix=[([(204,612),(272,612),(276,722),(252,724),(212,662)], (292,676)), ([(569,606),(634,608),(630,662),(592,724),(566,722)], (556,676))],
            mage=[([(212,604),(268,618),(270,738),(212,738),(211,680)], (232,725)), ([(574,618),(620,616),(621,690),(620,728),(574,728),(571,640)], (610,715))])
AREA = [[(140,600),(300,600),(300,770),(140,770)], [(545,600),(705,600),(705,770),(545,770)]]
read = lambda p: np.asarray(Image.open(ROOT / p).convert("RGB")).astype("f4") / 255
sel = lambda ps, b=0: np.asarray(poly(ps, blur=b)).astype("f4") / 255
disk = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
base = read("out/base/c.png"); BA = np.load(ROOT / "masks/body.npy"); LB = cut.lab(base)
skin = BA & (LB[..., 2] > 3.0); slip = BA & (LB[..., 1] < 3) & (LB[..., 2] < 2.5) & (LB[..., 0] > 55) & (sel([[(343,350),(499,350),(499,440),(488,470),(520,690),(300,690),(354,470),(343,440)]]) > .5)
jobs = []
for k, n in PICK.items():
    if sys.argv[1:] and k not in sys.argv[1:]: continue
    im = read(f"out/dress/{k}{n}.png"); out = (im * 255).astype("u1"); mask = np.zeros(BA.shape, "f4")
    if k in ERASE:
        flat = np.median(im[-12:, :50].reshape(-1, 3), 0)
        w = sel(ERASE[k], 1.5)[..., None]; im2 = im * (1 - w) + flat * w
        for patch, (px, py) in FILL.get(k, []):
            w = sel([patch], 2.5)[..., None]; im2 = im2 * (1 - w) + np.median(im[py-8:py+8, px-8:px+8].reshape(-1, 3), 0) * w
        hand = cv2.GaussianBlur((BA & (sel(M.HANDS) > .5)).astype("f4"), (0, 0), 0.8)[..., None]
        out = ((im2 * (1 - hand) + base * hand) * 255).round().astype("u1")
        mask = np.where(cv2.erode((hand[..., 0] > .5).astype("u1"), disk(1)) > 0, 0, sel(AREA)); st = 0.68
    else:
        S = slip & (np.linalg.norm(cut.lab(im) - LB, axis=-1) < 13)
        S = cv2.morphologyEx(S.astype("u1"), cv2.MORPH_OPEN, disk(1)) > 0
        S = cv2.dilate(S.astype("u1"), disk(3)) > 0
        cloth = (sel([M.GOWN]) > .5) & ~S & ~(cut.lab(im)[..., 0] > 88) & (np.linalg.norm(cut.lab(im) - LB, axis=-1) > 16) & BA & ~skin
        # nearest cloth in the same row keeps the bodice's own bands of colour
        for y in np.where(S.any(1))[0]:
            xs = np.where(cloth[y])[0]
            if len(xs) < 4: continue
            for x in np.where(S[y] & BA[y])[0]:
                i = np.argsort(np.abs(xs - x))[:14]
                sh = 0.72 + 0.28 * LB[y, x, 0] / 100
                out[y, x] = (np.median(im[y, xs[i]], 0) * 255 * sh).astype("u1")
        S &= BA
        out = np.where(S[..., None], cv2.GaussianBlur(out, (0, 0), 1.6), out)
        mask = cv2.dilate(S.astype("u1"), disk(6)).astype("f4"); st = 0.6
        print(k, "leftover slip pixels", int(S.sum()))
        if S.sum() < 150: st = 0
    Image.fromarray(out).save(ROOT / f"out/fix_{k}.png")
    Image.fromarray((cv2.GaussianBlur(mask, (0, 0), 3) * 255).astype("u1")).save(ROOT / f"masks/fix_{k}.png")
    if st:
        jobs.append(dict(id=f"dress/{k}9", prompt=D.WHO + D.UPDO + D.DRESS[k] + ", grey background" + D.END, neg="extra hands, extra arms, extra fingers, white bra, " + D.NEG,
                         w=832, h=1216, seed=5, steps=30, cfg=5.0, init=f"out/fix_{k}.png", mask=f"masks/fix_{k}.png", strength=st))
(ROOT / "jobs/dress_fix.json").write_text(json.dumps(jobs, indent=1), encoding="utf-8"); print([j["id"] for j in jobs])
