"""The moonlight collection: headwear, faces, props and leg wear.  Writes masks and render jobs."""
import json
import sys
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageFilter
sys.path.insert(0, str(Path(__file__).parent))
from masks import ROOT, poly
import costume as C
from costume import BAND, END, FACE, HEAD, LOOK, STILL, TOP, WHO
NEG = "child, loli, frame, border, multiple views, text, holding, hands, "
LEGS = (320, 676, 524, 1216)
BRIM = (221, 0, 621, 300)
flip = lambda p: [(842 - x, y) for x, y in p]
RABBIT = [(384, 124), (366, 146), (350, 150), (334, 96), (318, 30), (324, 2), (352, 0), (376, 26), (392, 76), (402, 112)]
ANTLER = [(392, 128), (374, 142), (352, 118), (296, 100), (268, 60), (264, 4), (370, 2), (392, 60)]
ELF = [(378, 224), (372, 252), (358, 252), (338, 238), (314, 204), (306, 180), (330, 186), (356, 200), (370, 212)]
CLOSE = dict(  # box, zoom, where to paint, prompt, extra negative words
    bunnyears=(TOP, 3, [RABBIT, flip(RABBIT)], "close-up portrait, " + LOOK + "rabbit ears, long fluffy white bunny ears standing up, soft pink inner ear, white fur, animal ear fluff", "horns, halo, hat, veil, "),
    antlers=(TOP, 3, [ANTLER, flip(ANTLER)], "close-up portrait, " + LOOK + "deer antlers, elegant branching golden brown antlers growing from head, small white and pink flowers and green leaves wound around the antlers, symmetrical, forest spirit", "animal ears, halo, hat, veil, "),
    crystal=(TOP, 3, [[(346, 172), (338, 120), (344, 40), (498, 40), (504, 120), (496, 172), (470, 160), (421, 148), (372, 160)]], "close-up portrait, " + LOOK + "wearing a tall crystal crown, ice blue and clear crystal spires, faceted quartz points, silver filigree base, sparkling, queen, jewelry", "animal ears, horns, halo, veil, "),
    bigbow=(BRIM, 3, [[(398, 132), (300, 160), (276, 120), (282, 30), (330, 10), (421, 46), (512, 10), (560, 30), (566, 120), (542, 160), (444, 132)]], "close-up portrait, " + LOOK + "one enormous satin ribbon bow on top of head, huge oversized rose red bow headband, glossy satin, soft folds, white lace edge, pearl in the center", "animal ears, horns, halo, veil, two bows, "),
    moonbrow=(HEAD, 4, [[(352, 206), (350, 168), (372, 146), (421, 138), (470, 146), (492, 168), (490, 206), (476, 184), (446, 176), (436, 204), (406, 204), (396, 176), (366, 184)]], "close-up portrait, " + LOOK + "silver forehead chain, delicate head chain, forehead jewel, golden crescent moon pendant on forehead, small pale blue teardrop gem, thin silver chain across forehead, pearls, moon goddess, jewelry", "animal ears, horns, halo, crown, bindi, "),
    huadian=(HEAD, 4, [[(400, 148), (442, 148), (446, 194), (421, 202), (396, 194)]], "close-up portrait, " + LOOK + "huadian, forehead mark, red lotus flower painted on forehead, red and gold flower facial mark, tang dynasty makeup, elegant", "animal ears, horns, halo, jewelry, "),
    fairymask=(HEAD, 4, [[(346, 190), (330, 150), (372, 168), (421, 198), (470, 168), (512, 150), (496, 190), (500, 236), (478, 262), (440, 256), (421, 240), (402, 256), (364, 262), (342, 236)]], "close-up portrait, " + LOOK + "wearing a venetian masquerade mask, butterfly shaped eye mask, blue and violet butterfly wings, gold filigree edge, small crystals, eyes visible through mask", "animal ears, horns, halo, hat, "),
    elfears=(HEAD, 4, [ELF, flip(ELF)], "close-up portrait, " + LOOK + "elf, long pointed elf ears, pointy ears pointing outward and up, soft pink ear tips, small gold ear cuff", "animal ears, horns, halo, hat, "),
)
LEGWEAR = dict(
    stockings="close-up of legs, long slender legs, standing, wearing white lace thigh-high stockings, sheer white stockings with floral lace pattern, wide scalloped lace band at top of thighs, feet in stockings",
    ballet="close-up of legs, long slender bare legs, standing, pink satin ballet ribbons laced criss-cross around the calves and ankles, ribbon wrapped from ankles to below the knees, small ribbon bows, bare feet",
)
FACES = dict(
    hetero="heterochromia, left eye bright blue, right eye rose pink, large sparkling eyes, gentle closed-mouth smile, pink and blue shimmer eyeshadow, glossy pink lips",
    goldslit="golden yellow eyes, slit pupils, cat eyes, vertical pupils, glowing eyes, sharp winged eyeliner, gold and red eyeshadow, confident slight smile, dark red lips",
    icemole="ice blue eyes, pale blue eyes, clear sparkling eyes, mole under eye, beauty mark under left eye, calm gentle expression, silver blue eyeshadow, soft pink lips",
    serene="eyes closed, both eyes closed, serene, peaceful, long eyelashes, gentle closed mouth smile, soft pink eyeshadow, rosy lips",
    heart="small red heart painted on cheek under eye, heart facial mark, rose pink eyes, sweet smile, pink glitter eyeshadow, glossy red lips",
    frost="white eyelashes, silver grey eyes, white eyebrows, pale skin, frosted white eyeshadow, ethereal, calm expression, pale pink lips, albino",
    tipsy="tipsy, drunk, heavy red blush across nose and cheeks, half-closed eyes, dreamy watery amber eyes, soft open smile, flushed face, peach eyeshadow, red lips",
)
THINGS = dict(
    moonback=(1024, 1024, "one giant ornate golden crescent moon, large open crescent, thin elegant curve, engraved gold filigree, tiny diamonds, small hanging stars on fine gold chains, clouds of gold, luminous, front view"),
    plush=(832, 832, "a cute plush bunny toy, stuffed rabbit doll, soft cream white fur, long floppy ears, pale blue ribbon bow around neck, button eyes, sitting, front view"),
    mic=(576, 1216, "a vintage microphone on a tall slim microphone stand, sparkling silver and pink microphone, thin silver pole, small star charm, pink ribbon bow, round base, full length, vertical, straight, front view"),
    paperbrella=(1024, 1024, "an open chinese oil-paper umbrella, inside view from below, bamboo ribs radiating, pale pink and cream paper with painted plum blossoms, round canopy, no handle, centered, top view"),
    clearbrella=(1024, 1024, "an open transparent clear plastic umbrella, clear vinyl dome umbrella, thin white ribs, water droplets, pale blue rim, see-through, round canopy, centered, top view"),
)


def write(name, jobs, order):
    (ROOT / f"jobs/queue/{order}_{name}__s07.json").write_text(json.dumps(jobs, indent=1), encoding="utf-8")
    print(name, len(jobs))


def ready(box, z):
    size = tuple((box[i + 2] - box[i]) * z // 8 * 8 for i in (0, 1))
    src = ROOT / f"out/worn/_{box[0]}_{box[1]}.png"
    if not src.exists():
        C.base.crop([round(v * C.k) for v in box]).resize(size, Image.LANCZOS).save(src)


if __name__ == "__main__":
    seeds = (1, 2, 3)
    jobs = []
    for n, (box, z, shapes, prompt, neg) in CLOSE.items():
        ready(box, z)
        for j in C.close(n, box, z, shapes, prompt, seeds):
            j["neg"] = NEG + neg
            jobs.append(j)
    write("close", jobs, 30)
    face = []
    for n, p in FACES.items():
        for j in C.close("face", HEAD, 4, FACE, "close-up portrait, " + WHO + p + ", detailed eyes, dark brown hair, hair slicked back, low bun, forehead, bare shoulders", seeds, "animal ears, horns, halo, hat, ", 8):
            j["id"] = f"face/{n}{j['seed']}"
            face.append(j)
    write("face", face, 40)
    ready(LEGS, 3)
    jobs = []
    for n, p in LEGWEAR.items():
        jobs += C.close(n, LEGS, 3, [[(326, 690), (520, 690), (512, 1216), (328, 1216)]], p, seeds, "shoes, high heels, panties, skirt, dress, face, upper body, extra legs, ", 6)
    for j in jobs:
        j["prompt"] = j["prompt"].replace("facing viewer, ", "")
        j["neg"] = j["neg"].replace("holding, hands, ", "")
    write("legs", jobs, 50)
    write("things", [dict(id=f"acc/{n}{s}", prompt=p + STILL, neg="1girl, person, face, head, hand, mannequin, doll joints, multiple views, multiple items, text, box, shadow, ", w=w, h=h, seed=s, steps=22)
                     for n, (w, h, p) in THINGS.items() for s in seeds], 35)
