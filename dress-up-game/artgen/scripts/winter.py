"""Red scarf, ears and tails, painted onto the figure like the first accessories.  Writes masks and jobs/winter.json."""
import json
import sys
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageFilter
sys.path.insert(0, str(Path(__file__).parent))
from masks import ROOT, poly
LOOK = "1girl, solo, adult woman, mature female, straight-on, facing viewer, looking at viewer, gentle smile, amber eyes, dark brown hair, hair slicked back, low bun, forehead, bare shoulders, "
END = ", grey background, simple background, soft lighting, delicate lineart, painterly shading, game character illustration"
NEG = "child, loli, frame, border, halo, hat, veil, multiple views, text, holding, hands, "
HEAD, NECK = (300, 60, 540, 350), (300, 200, 540, 490)
CLOSE = dict(
    scarf=(NECK, [[(366, 268), (476, 268), (500, 312), (488, 346), (470, 356), (474, 470), (420, 476), (410, 360), (366, 352), (344, 318)]],
           "upper body, " + LOOK + "white strapless dress, wearing a thick red knitted scarf, chunky knit red scarf wrapped around neck, one end hanging down in front, fringe, soft wool, crimson"),
    foxears=(HEAD, [[(336, 168), (322, 66), (352, 62), (402, 112), (396, 138), (364, 152)], [(506, 168), (520, 66), (490, 62), (440, 112), (446, 138), (478, 152)]],
             "close-up portrait, " + LOOK + "fox ears, large fluffy orange fox ears, white inner fur, dark ear tips, animal ear fluff"),
    catears=(HEAD, [[(336, 168), (322, 66), (352, 62), (402, 112), (396, 138), (364, 152)], [(506, 168), (520, 66), (490, 62), (440, 112), (446, 138), (478, 152)]],
             "close-up portrait, " + LOOK + "cat ears, black cat ears, pink inner ear, soft white ear fluff, small red ribbon and tiny gold bell on one ear"),
)
SIDE = [(440, 560), (560, 330), (640, 250), (812, 250), (822, 960), (640, 1000), (440, 860)]
TAILS = dict(
    foxtail=([SIDE], "one huge fluffy fox tail, single big fox tail raised beside her, curving upward, orange fur, cream white tail tip, soft detailed fur, glossy"),
    cattail=([SIDE], "one long slender black cat tail, single black cat tail raised beside her, elegant s-curve, curled tip, soft short fur, red satin ribbon bow with a gold bell tied on the tail"),
    ninetails=([[(8, 150), (300, 150), (421, 60), (542, 150), (824, 150), (824, 1090), (560, 1090), (421, 760), (282, 1090), (8, 1090)]],
               "kitsune, nine tails, many huge fluffy white fox tails fanned out behind her, symmetrical fan of tails, white fur with rose gold tips, soft detailed fur, majestic, glossy"),
)
jobs = []
base = Image.open(ROOT / "out/base/hi.png").convert("RGB")
k = base.width / 832
for name, (box, shapes, prompt) in CLOSE.items():
    size = tuple((box[i + 2] - box[i]) * 4 for i in (0, 1))
    src = ROOT / f"out/worn/_{box[0]}_{box[1]}.png"
    if not src.exists():
        base.crop([round(v * k) for v in box]).resize(size, Image.LANCZOS).save(src)
    poly(shapes, blur=0).crop(box).resize(size, Image.BICUBIC).filter(ImageFilter.GaussianBlur(6)).save(ROOT / f"masks/worn_{name}.png")
    for s in (1, 2, 3):
        jobs.append(dict(id=f"worn/{name}{s}", prompt=prompt + END, neg=NEG + ("" if "ears" in name else "animal ears, horns, "), w=size[0], h=size[1], seed=s, steps=22, cfg=5.5,
                         init=str(src.relative_to(ROOT)).replace("\\", "/"), mask=f"masks/worn_{name}.png", strength=1.0))
grown = cv2.dilate(np.load(ROOT / "masks/body.npy").astype("u1"), np.ones((3, 3), "u1")) > 0
for name, (shapes, prompt) in TAILS.items():
    area = np.asarray(poly(shapes, blur=0)) > 127
    Image.fromarray(((area & ~grown) * 255).astype("u1")).filter(ImageFilter.GaussianBlur(2)).save(ROOT / f"masks/worn_{name}.png")
    for s in (1, 2, 3):
        jobs.append(dict(id=f"worn/{name}{s}", prompt=LOOK + "full body, standing, white strapless short dress, " + prompt + END, neg=NEG + "animal ears, horns, wings, two girls, extra arms, animal, ",
                         w=832, h=1216, seed=s, steps=22, cfg=5.5, init="out/base/c.png", mask=f"masks/worn_{name}.png", strength=1.0))
(ROOT / "jobs/winter.json").write_text(json.dumps(jobs, indent=1), encoding="utf-8")
print(len(jobs), "jobs")
