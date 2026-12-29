"""The painter kept lifting the sailor skirt: a plain pleated one is drawn over it here, and only its finish is left to the painter."""
import json
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageFilter
from masks import ROOT, poly
S = 4
im = np.asarray(Image.open(ROOT / "out/dress/sailor6.png").convert("RGB")).astype("f4")
base = np.asarray(Image.open(ROOT / "out/base/c.png").convert("RGB")).astype("f4")
H, W = im.shape[:2]
sel = lambda ps, b=0: np.asarray(poly(ps, blur=b)).astype("f4")[..., None] / 255
SLEEVES = [[(300, 400), (346, 400), (339, 470), (336, 480), (330, 500), (318, 520), (304, 557), (300, 575), (291, 592), (258, 592), (250, 540), (270, 470)],
           [(492, 400), (560, 400), (586, 520), (590, 595), (556, 604), (545, 602), (533, 566), (526, 546), (510, 505), (497, 478)]]
HANDS = [[(262, 586), (290, 584), (284, 604), (272, 640), (264, 655), (264, 680), (250, 684), (233, 688), (220, 665), (224, 640), (240, 628), (256, 605)],
         [(551, 586), (578, 582), (583, 604), (600, 618), (618, 630), (620, 662), (608, 676), (590, 664), (574, 656), (559, 632), (556, 605)]]
TOP = [(361, 451), (375, 451), (394, 453), (420, 455), (448, 460), (482, 465)]
LEFT = [(361, 451), (352, 470), (330, 505), (308, 555), (297, 612), (289, 670), (283, 738)]
RIGHT = [(482, 465), (488, 472), (507, 510), (530, 566), (541, 612), (549, 670), (555, 738)]
hem = lambda t: 738 + 9 * np.sin(np.pi * t)
arc = lambda q, n: np.stack([np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(q)), [p[i] for p in q]) for i in (0, 1)], 1)


def main():
    keep = np.clip(sel(SLEEVES, .8) + sel(HANDS, .8), 0, 1)
    under = sel([[(200, 440), (361, 451), (394, 453), (448, 460), (482, 465), (640, 440), (640, 862), (200, 862)]], .6) * (1 - keep)
    out = im * (1 - under) + base * under
    flat = np.median(base[-12:, :50].reshape(-1, 3), 0)
    side = under * (sel([[(200, 560), (300, 560), (296, 690), (200, 690)], [(536, 560), (640, 560), (640, 690), (544, 690)]], .6))
    out = out * (1 - side) + flat * side
    big = cv2.resize(out, (W * S, H * S), interpolation=cv2.INTER_CUBIC)
    n, rows = 13, 60
    L, R, T = arc(LEFT, rows), arc(RIGHT, rows), arc(TOP, 200)
    lit, mid, dark, ink = (88, 94, 142), (66, 71, 116), (36, 39, 76), (22, 23, 50)

    def line(t):  # one fold from the waist to the hem
        k = np.linspace(0, 1, rows)[:, None]
        p = L * (1 - t) + R * t
        p[:, 1] += (np.interp(t, np.linspace(0, 1, 200), T[:, 1]) - (L[0, 1] * (1 - t) + R[0, 1] * t)) * (1 - k[:, 0]) + (hem(t) - 738) * k[:, 0] ** 2
        return p

    P = lambda p: np.round(p * S * 16).astype("i4")
    at = lambda i: .5 - .5 * np.cos(np.pi * i / n) * (.35) - .325 * (1 - 2 * i / n) if 0 < i < n else (0 if i <= 0 else 1)
    for i in range(n):
        a, b = line(at(i)), line(at(i + 1))
        w = b - a
        cv2.fillPoly(big, [P(np.vstack([a, b[::-1]]))], mid, cv2.LINE_AA, 4)
        cv2.fillPoly(big, [P(np.vstack([a + w * .10, (a + w * .58)[::-1]]))], lit, cv2.LINE_AA, 4)
        cv2.fillPoly(big, [P(np.vstack([a + w * .80, b[::-1]]))], dark, cv2.LINE_AA, 4)
        cv2.polylines(big, [P(b)], False, ink, 5, cv2.LINE_AA, 4)
        cv2.polylines(big, [P(np.vstack([a[-1], b[-1] + [0, -1.5]]))], False, ink, 6, cv2.LINE_AA, 4)
    band = np.array([line(t)[0] for t in np.linspace(0, 1, 40)])
    low = np.array([line(t)[3] for t in np.linspace(0, 1, 40)])
    cv2.fillPoly(big, [P(np.vstack([band, low[::-1]]))], dark, cv2.LINE_AA, 4)
    for q in (LEFT, RIGHT):
        cv2.polylines(big, [P(np.array(q, "f4"))], False, ink, 6, cv2.LINE_AA, 4)
    new = cv2.resize(big, (W, H), interpolation=cv2.INTER_AREA)
    out = new * (1 - keep) + im * keep
    top = sel([[(200, 0), (640, 0), (640, 465), (482, 465), (448, 460), (420, 455), (394, 453), (361, 451), (200, 440)]], .5)
    out = im * top + out * (1 - top)
    Image.fromarray(out.clip(0, 255).round().astype("u1")).save(ROOT / "out/fix_sailor.png")
    m = np.clip(sel([[(270, 446), (361, 449), (394, 451), (448, 458), (482, 463), (570, 446), (575, 762), (268, 762)]]) - np.clip(sel(SLEEVES) + sel(HANDS), 0, 1), 0, 1)
    Image.fromarray((m[..., 0] * 255).astype("u1")).filter(ImageFilter.GaussianBlur(3)).save(ROOT / "masks/fix_sailor.png")
    j = [x for x in json.loads((ROOT / "jobs/costume_dress3.json").read_text(encoding="utf-8")) if x["id"] == "dress/sailor6"][0]
    text = j["prompt"].split("dark navy blue pleated skirt")[0] + "plain dark navy blue pleated skirt, straight even pleats, skirt hanging straight down, knee-length skirt, neat" + ", bare legs" + j["prompt"].split("bare legs", 1)[1]
    jobs = [dict(j, id=f"dress/sailor{i}", prompt=text, neg="skirt lift, lifted skirt, wind, skirt hold, torn, high-low skirt, slit, " + j["neg"], seed=i, steps=28, init="out/fix_sailor.png", mask="masks/fix_sailor.png", strength=s) for i, s in ((11, .45), (12, .55), (13, .65), (14, .55))]
    (ROOT / "jobs/sailor_fix.json").write_text(json.dumps(jobs, indent=1), encoding="utf-8")


main()


def hands():
    """Her own clean hands go back below the cuffs of the chosen picture."""
    a = np.asarray(Image.open(ROOT / "out/dress/sailor11.png").convert("RGB")).astype("f4")
    below = [[(200, 596), (258, 590), (274, 594), (291, 595), (294, 604), (288, 650), (281, 715), (200, 715)],
             [(640, 588), (590, 592), (580, 597), (568, 603), (556, 606), (547, 606), (550, 660), (556, 715), (640, 715)]]
    m = sel(below, 1.0)
    out = Image.fromarray((a * (1 - m) + base * m).round().astype("u1"))
    out.save(ROOT / "out/dress/sailor15.png")


hands()
