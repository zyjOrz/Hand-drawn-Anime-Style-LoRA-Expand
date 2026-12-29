"""Headwear, wings, faces and hand-held things for the costume sets.  Writes masks and jobs/costume_*.json."""
import json
import sys
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageFilter
sys.path.insert(0, str(Path(__file__).parent))
from masks import ROOT, poly
WHO = "1girl, solo, adult woman, mature female, straight-on, facing viewer, looking at viewer, "
LOOK = WHO + "gentle smile, amber eyes, dark brown hair, hair slicked back, low bun, forehead, bare shoulders, "
END = ", grey background, simple background, soft lighting, delicate lineart, painterly shading, game character illustration"
NEG = "child, loli, frame, border, veil, multiple views, text, holding, hands, "
HEAD, TOP = (300, 60, 540, 350), (260, 0, 580, 290)
BAND = [(352, 188), (346, 150), (362, 112), (392, 94), (421, 88), (450, 94), (480, 112), (496, 150), (490, 188), (470, 178), (455, 164), (421, 156), (387, 164), (372, 178)]
EARS = [[(336, 168), (322, 66), (352, 62), (402, 112), (396, 138), (364, 152)], [(506, 168), (520, 66), (490, 62), (440, 112), (446, 138), (478, 152)]]
WORN = dict(
    horns=(HEAD, 4, EARS, "close-up portrait, " + LOOK + "demon horns, two elegant curved black horns with crimson tips, ridged glossy horns growing from head, symmetrical"),
    witchhat=(TOP, 3, [[(268, 178), (330, 120), (366, 4), (520, 4), (512, 120), (574, 178), (556, 206), (480, 176), (421, 160), (362, 176), (286, 206)]],
              "close-up portrait, " + LOOK + "wearing a large witch hat, deep indigo purple wizard hat, wide brim, gold star and moon embroidery, golden ribbon band, bent pointed tip, magic"),
    laurel=(HEAD, 4, [BAND], "close-up portrait, " + LOOK + "wearing a golden laurel wreath, gold olive leaves crown, thin metallic leaves, greek goddess, jewelry"),
    lotus=(HEAD, 4, [BAND], "close-up portrait, " + LOOK + "wearing an ancient egyptian gold headband, golden circlet with turquoise and lapis inlay, blue lotus flower ornament in the center, jewelry"),
)
FACE = [[(377, 199), (461, 199), (466, 212), (467, 238), (456, 260), (438, 275), (421, 281), (403, 275), (385, 260), (372, 238), (373, 212)]]
LOOKS = dict(
    smile="eyes closed, both eyes closed, happy closed eyes, curved eyelashes, joyful, open mouth smile, soft blush, peach eyeshadow, coral lips",
    wink="one eye closed, wink, playful smile, teasing, green eyes, sparkling eye, pink eyeshadow, long eyelashes, glossy pink lips",
    shy="embarrassed, shy, heavy blush on cheeks, averted gaze, looking to the side, small wavy mouth, raised eyebrows, pink eyes, pink eyeshadow",
    cool="half-closed eyes, cold expression, aloof, expressionless, closed mouth, silver grey eyes, dark smoky eyeshadow, sharp eyeliner, mauve lips",
    devil="smirk, one small fang, mischievous, half-lidded eyes, glowing crimson eyes, slit pupils, black and red eyeshadow, winged eyeliner, dark red lips",
    tear="teary eyes, tears, one tear rolling down cheek, sad, sorrowful raised eyebrows, glossy blue eyes, trembling lips, pale blue eyeshadow",
    star="star-shaped pupils, sparkling eyes, excited, wide eyes, open mouth, big happy smile, bright blue eyes, golden glitter eyeshadow, coral lips",
    pout="pout, puffed cheeks, annoyed, v-shaped eyebrows, looking at viewer, orange eyes, blush, peach eyeshadow, pink lips",
)
WINGS = dict(
    angelwings=[(20, 60), (812, 60), (816, 620), (740, 900), (560, 860), (421, 620), (280, 860), (100, 900), (16, 620)],
    demonwings=[(10, 80), (822, 80), (822, 640), (740, 860), (560, 800), (421, 600), (280, 800), (100, 860), (10, 640)],
)
WINGP = dict(
    angelwings="angel, huge white feathered angel wings on back, spread wings, long layered feathers, soft pale gold light on feather tips, symmetrical, majestic",
    demonwings="demon, huge black bat wings on back, spread dragon wings, dark crimson red membrane, black bony frame, sharp claws at tips, symmetrical, majestic",
)
STILL = ", no humans, still life, item focus, single object, centered, simple background, white background, delicate lineart, painterly shading, ornate, game item icon"
PROPS = dict(
    sword=(576, 1216, "a long elegant fantasy sword, longsword, slender silver blade, ornate golden winged crossguard, blue sapphire gem, dark blue leather grip, vertical, blade pointing down, straight, front view"),
    wand=(576, 1216, "a magical girl wand, magic wand, long thin rose gold rod, big golden star on top with pink crystal, small white wings, pink ribbon bow, vertical, straight, front view"),
    staff=(576, 1216, "a long wizard staff, dark twisted wooden staff, large glowing violet crystal held by golden crescent moon on top, vertical, straight, front view"),
    bouquet=(832, 832, "a bouquet of flowers, pink and cream roses, baby's breath, green leaves, wrapped in cream paper, satin ribbon bow, front view"),
    book=(832, 832, "a closed ancient spell book, deep purple leather cover, gold corners, golden moon and star emblem, ribbon bookmark, glowing, front view"),
)


def write(name, jobs):
    (ROOT / f"jobs/{name}.json").write_text(json.dumps(jobs, indent=1), encoding="utf-8")
    print(name, len(jobs))


base = Image.open(ROOT / "out/base/hi.png").convert("RGB")
k = base.width / 832


def close(name, box, z, shapes, prompt, seeds, neg="", soft=6):
    size = tuple((box[i + 2] - box[i]) * z for i in (0, 1))
    src = ROOT / f"out/worn/_{box[0]}_{box[1]}.png"
    if not src.exists():
        base.crop([round(v * k) for v in box]).resize(size, Image.LANCZOS).save(src)
    size = Image.open(src).size
    poly(shapes, blur=0).crop(box).resize(size, Image.BICUBIC).filter(ImageFilter.GaussianBlur(soft)).save(ROOT / f"masks/worn_{name}.png")
    return [dict(id=f"worn/{name}{s}", prompt=prompt + END, neg=NEG + neg, w=size[0], h=size[1], seed=s, steps=22, cfg=5.5,
                 init=str(src.relative_to(ROOT)).replace("\\", "/"), mask=f"masks/worn_{name}.png", strength=1.0) for s in seeds]


if __name__ == "__main__":
    write("costume_head", [j for n, (box, z, sh, p) in WORN.items() for j in close(n, box, z, sh, p, (1, 2, 3), "" if n == "horns" else "animal ears, horns, halo, ")])
    face = [j for n, p in LOOKS.items() for j in close("face", HEAD, 4, FACE, "close-up portrait, " + WHO + p + ", detailed eyes, dark brown hair, hair slicked back, low bun, forehead, bare shoulders", (1, 2), "animal ears, horns, halo, hat, ", 8)]
    for i, j in enumerate(face):
        j["id"] = f"face/{list(LOOKS)[i // 2]}{i % 2 + 1}"
    write("costume_face", face)
    grown = cv2.dilate(np.load(ROOT / "masks/body.npy").astype("u1"), np.ones((3, 3), "u1")) > 0
    jobs = []
    for n, sh in WINGS.items():
        area = np.asarray(poly([sh], blur=0)) > 127
        Image.fromarray(((area & ~grown) * 255).astype("u1")).filter(ImageFilter.GaussianBlur(2)).save(ROOT / f"masks/worn_{n}.png")
        jobs += [dict(id=f"worn/{n}{s}", prompt=LOOK + "full body, standing, white strapless short dress, " + WINGP[n] + END, neg=NEG + "animal ears, halo, two girls, extra arms, animal, ",
                      w=832, h=1216, seed=s, steps=22, cfg=5.5, init="out/base/c.png", mask=f"masks/worn_{n}.png", strength=1.0) for s in (1, 2, 3)]
    write("costume_wings", jobs)
    write("costume_props", [dict(id=f"acc/{n}{s}", prompt=p + STILL, neg="1girl, person, face, head, hand, mannequin, doll, multiple views, multiple items, text, box, stand, shadow, ", w=w, h=h, seed=s, steps=20)
                            for n, (w, h, p) in PROPS.items() for s in (1, 2, 3)])
