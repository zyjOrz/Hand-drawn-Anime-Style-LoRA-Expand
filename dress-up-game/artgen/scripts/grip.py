"""A hand closed around a rod, for the things she holds upright: a rough fist is drawn onto the close-up, the painter does the rest."""
import json
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageFilter
from masks import ROOT, poly
BOX, S = (120, 560, 360, 850), 4
P = lambda x, y: (round((x - BOX[0]) * S * 16), round((y - BOX[1]) * S * 16))
AXIS = (238, 656, -0.12)  # the rod runs through here, this far to the left per unit up


FIST = [(254.7, 611.8), (248, 617.7), (239.7, 627), (235, 631), (230, 635.8), (225, 640.2), (223.2, 643), (223.7, 646.8), (224.7, 653.5), (225.5, 661), (226, 666), (225.9, 669), (228, 671.7), (234.7, 673.3), (243, 674.2), (246.4, 673.6),
        (250, 668.5), (252.2, 666.4), (253.3, 663), (255.7, 660), (256.3, 656.4), (256.8, 655), (256.3, 646), (261.3, 642.7), (265.5, 637.7), (269.7, 629.3), (274.7, 618.5), (275.7, 615.6)]


def fist(pick="grip4"):
    """The painted hand alone, on the figure's canvas."""
    from headgear import cutout
    return cutout(dict(worn="hand", src=pick, cutout=[FIST]))[0]


def main():
    base = Image.open(ROOT / "out/base/hi.png").convert("RGB")
    k = base.width / 832
    a = np.asarray(base.crop([round(v * k) for v in BOX]).resize(((BOX[2] - BOX[0]) * S, (BOX[3] - BOX[1]) * S), Image.LANCZOS)).copy()
    flat = np.median(a[:200, :200].reshape(-1, 3), 0)
    gone = np.zeros(a.shape[:2], "u1")
    cv2.fillPoly(gone, [np.array([P(*q) for q in [(212, 636), (229, 634), (240, 628), (262, 638), (272, 634), (272, 700), (212, 700)]]) // 16], 255)
    a[gone > 0] = flat
    skin, line, shade = (253, 236, 230), (120, 72, 70), (224, 168, 160)
    cx, cy, lean = AXIS
    rod = lambda y: cx + (y - cy) * -lean
    q = np.array([P(rod(570) - 4.5, 570), P(rod(570) + 4.5, 570), P(rod(845) + 4.5, 845), P(rod(845) - 4.5, 845)])
    cv2.fillPoly(a, [q], (96, 66, 62), cv2.LINE_AA, 4)
    q[1], q[2] = P(rod(570) + 1, 570), P(rod(845) + 1, 845)
    cv2.fillPoly(a, [q], (150, 108, 88), cv2.LINE_AA, 4)
    palm = np.array([P(*v) for v in [(230, 634), (243, 624), (262, 618), (272, 622), (268, 636), (256, 646), (253, 664), (246, 676), (232, 676), (224, 660), (224, 644)]])
    cv2.fillPoly(a, [palm], skin, cv2.LINE_AA, 4)
    cv2.polylines(a, [palm], True, line, 3, cv2.LINE_AA, 4)
    for i in range(3, -1, -1):  # four fingers, one above the other, closed over the rod
        c, ax = P(237.5 + i * .6, 644 + i * 8.6), (round((15 - i * .9) * S * 16), round(5.2 * S * 16))
        cv2.ellipse(a, c, ax, 6, 0, 360, skin, -1, cv2.LINE_AA, 4)
        cv2.ellipse(a, c, ax, 6, 0, 360, line, 3, cv2.LINE_AA, 4)
        cv2.ellipse(a, (c[0], c[1] + 100), (ax[0] - 120, ax[1] - 120), 6, 20, 160, shade, 6, cv2.LINE_AA, 4)
    im = Image.fromarray(a).filter(ImageFilter.GaussianBlur(1))
    im.save(ROOT / "out/worn/_grip.png")
    m = poly([[(208, 630), (232, 622), (256, 612), (280, 616), (278, 650), (268, 700), (210, 704)]], blur=0).crop(BOX).resize(im.size, Image.BICUBIC).filter(ImageFilter.GaussianBlur(8))
    m.save(ROOT / "masks/worn_grip.png")
    text = "close-up of a hand, clenched fist gripping a thin wooden rod, fingers wrapped around a staff, holding staff upright, four fingers, slender feminine hand, short nails, bare arm, pale skin, white dress, grey background, simple background, soft lighting, delicate lineart, painterly shading, game character illustration"
    jobs = [dict(id=f"worn/grip{i + 1}", prompt=text, neg="child, loli, frame, border, text, extra fingers, bad hands, deformed hand, open hand, extra hands, two hands, blood, glove, ring, long nails, ",
                 w=im.width, h=im.height, seed=i + 1, steps=26, cfg=5.0, init="out/worn/_grip.png", mask="masks/worn_grip.png", strength=s) for i, s in enumerate((.62, .72, .8, .62, .72, .8))]
    (ROOT / "jobs/grip.json").write_text(json.dumps(jobs, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
