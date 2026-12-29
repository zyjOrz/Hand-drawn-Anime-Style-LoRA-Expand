"""Accessories are painted straight onto close-ups of the figure, so size, angle and light already fit.  Writes jobs/worn.json."""
import json
import sys
from pathlib import Path
from PIL import Image, ImageFilter
sys.path.insert(0, str(Path(__file__).parent))
from masks import ROOT, poly

HEAD, NECK, HANDL = (300, 60, 540, 350), (300, 200, 540, 490), (120, 560, 360, 850)
LOOK = "1girl, solo, adult woman, mature female, straight-on, facing viewer, looking at viewer, gentle smile, amber eyes, dark brown hair, hair slicked back, low bun, forehead, bare shoulders, "
END = ", grey background, simple background, soft lighting, delicate lineart, painterly shading, game character illustration"
NEG = "child, loli, frame, border, animal ears, horns, halo, hat, veil, multiple views, text, holding, hands, "
BAND = [(352, 188), (346, 150), (362, 112), (392, 94), (421, 88), (450, 94), (480, 112), (496, 150), (490, 188), (470, 178), (455, 164), (421, 156), (387, 164), (372, 178)]
P = dict(
    tiara=(HEAD, [BAND], "close-up portrait, " + LOOK + "wearing a delicate silver tiara, pearl tiara, sparkling diamonds, silver filigree, jewelry"),
    phoenixpin=(HEAD, [[(338, 170), (318, 112), (350, 72), (421, 61), (492, 72), (524, 112), (504, 170), (472, 178), (455, 162), (421, 156), (387, 162), (370, 178)], [(336, 165), (362, 170), (360, 235), (356, 325), (328, 325)], [(506, 165), (480, 170), (482, 235), (486, 325), (514, 325)]],
                "close-up portrait, " + LOOK + "wearing an ornate gold phoenix crown, chinese gold hair ornament, gold hairpins, red gems, red bead tassels hanging beside face"),
    garland=(HEAD, [BAND], "close-up portrait, " + LOOK + "wearing a flower crown, head wreath, pink roses, white small flowers, green leaves"),
    butterfly=(HEAD, [[(440, 98), (500, 98), (514, 150), (508, 206), (478, 206), (470, 178), (440, 158)]], "close-up portrait, " + LOOK + "wearing a butterfly hair ornament, large blue purple crystal butterfly hairpin on side of head, silver chain, pearls"),
    pearlear=(HEAD, [[(354, 246), (374, 248), (382, 256), (386, 276), (384, 306), (352, 306)], [(486, 246), (468, 248), (458, 256), (454, 276), (456, 306), (488, 306)]], "close-up portrait, " + LOOK + "wearing pearl earrings, dangling pearl drop earrings, gold"),
    jadeear=(HEAD, [[(354, 246), (374, 248), (382, 256), (386, 276), (384, 340), (352, 340)], [(486, 246), (468, 248), (458, 256), (454, 276), (456, 340), (488, 340)]], "close-up portrait, " + LOOK + "wearing jade earrings, dangling green jade earrings, long green tassel earrings, gold"),
    sapphire=(NECK, [[(396, 296), (446, 296), (474, 326), (462, 372), (421, 398), (380, 372), (368, 326)]], "upper body, " + LOOK + "collarbone, white strapless dress, wearing a sapphire necklace, large blue sapphire pendant, silver chain, diamonds, jewelry"),
    choker=(NECK, [[(394, 286), (448, 286), (450, 314), (438, 334), (404, 334), (392, 314)]], "upper body, " + LOOK + "collarbone, white strapless dress, wearing a black lace choker, pink rose on choker, neck ribbon"),
    lantern=(HANDL, [[(170, 694), (232, 692), (232, 674), (248, 674), (248, 692), (306, 694), (306, 842), (170, 842)]], "close-up of a hand, holding a round glowing palace lantern hanging from hand by a string, small paper lantern, lotus pattern, warm light, gold frame, red tassel, bare arm, white dress"),
)
jobs = []
(ROOT / "out/worn").mkdir(parents=True, exist_ok=True)
base = Image.open(ROOT / "out/base/hi.png").convert("RGB")
k = base.width / 832
for name, (box, shapes, prompt) in P.items():
    size = tuple((box[i + 2] - box[i]) * 4 for i in (0, 1))
    src = ROOT / f"out/worn/_{box[0]}_{box[1]}.png"
    base.crop([round(v * k) for v in box]).resize(size, Image.LANCZOS).save(src)
    m = poly(shapes, blur=0).crop(box).resize(size, Image.BICUBIC).filter(ImageFilter.GaussianBlur(6))
    m.save(ROOT / f"masks/worn_{name}.png")
    for s in (1, 2, 3):
        jobs.append(dict(id=f"worn/{name}{s}", prompt=prompt + END, neg=NEG, w=size[0], h=size[1], seed=s, steps=22, cfg=5.5,
                         init=str(src.relative_to(ROOT)).replace("\\", "/"), mask=f"masks/worn_{name}.png", strength=1.0))
import numpy as np
body = np.load(ROOT / "masks/body.npy")
area = np.asarray(poly([[(20, 90), (812, 90), (800, 560), (740, 860), (560, 860), (421, 620), (280, 860), (92, 860), (32, 560)]], blur=0)) > 127
import cv2
grown = cv2.dilate(body.astype("u1"), np.ones((3, 3), "u1")) > 0
Image.fromarray(((area & ~grown) * 255).astype("u1")).filter(ImageFilter.GaussianBlur(2)).save(ROOT / "masks/worn_wings.png")
for s in (1, 2, 3):
    jobs.append(dict(id=f"worn/wings{s}", prompt=LOOK + "full body, standing, white strapless short dress, fairy, large fairy wings, translucent iridescent butterfly wings on back, spread wings, pink and pale blue glowing wings" + END,
                     neg=NEG + "feathered wings, two girls, ", w=832, h=1216, seed=s, steps=22, cfg=5.5, init="out/base/c.png", mask="masks/worn_wings.png", strength=1.0))
(ROOT / "jobs/worn.json").write_text(json.dumps(jobs, indent=1), encoding="utf-8")
hall = json.loads((ROOT / "jobs/scene_hi.json").read_text(encoding="utf-8"))
p = json.loads((ROOT / "jobs/scene_fix.json").read_text(encoding="utf-8"))[0]
(ROOT / "jobs/scene_hi2.json").write_text(json.dumps([dict(hall[0], id="scene/palace_hi", init="out/scene/palace_t6.png", prompt=p["prompt"], neg=p.get("neg", ""))], indent=1), encoding="utf-8")
print(len(jobs))
