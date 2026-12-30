"""Cut the worn pieces (body, dresses, hair, shoes) out of renders that share one figure."""
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageFilter

import cut
import make_masks
from masks import poly

ROOT = Path(__file__).resolve().parent.parent
Z = dict(hair_back=10, body=20, feet=21, shoes=25, dress=30, hair_front=50)


def disk(r):
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))


def unmix(a, m, flat, reach, hi=30.0, gain=1.0):
    """Sheer cloth lets the grey backdrop through: turn that grey back into transparency near the outer edge.

    Every pixel is read as cloth*alpha + backdrop*(1-alpha), with the cloth colour taken from solid cloth close by."""
    lo = hi * 0.27
    rgb = a[..., :3]
    d = np.linalg.norm((cut.lab(rgb) - cut.lab(flat.reshape(1, 1, 3).astype("f4"))) * [0.55, 1.5, 1.5], axis=-1)
    inside = m > 0.5
    depth = cv2.distanceTransform(inside.astype("u1"), cv2.DIST_L2, 5)
    solid = inside & (d > hi) & (depth > 2)
    if solid.sum() < 500:
        return a, m
    w = solid.astype("f4")
    num, den = np.zeros_like(rgb), np.zeros_like(w)
    for sig, k in ((5, 1.0), (14, 0.05), (40, 0.002)):  # nearest solid cloth wins, wider rings only fill in
        bw = cv2.GaussianBlur(w, (0, 0), sig)
        num += k * cv2.GaussianBlur(rgb * w[..., None], (0, 0), sig)
        den += k * bw
    F = num / np.maximum(den, 1e-6)[..., None]
    v = F - flat
    t = ((rgb - flat) * v).sum(-1) / np.maximum((v * v).sum(-1), 1e-3)
    t = cv2.GaussianBlur(np.clip(t, 0, 1).astype("f4"), (0, 0), 0.8)
    near = np.clip((reach - depth) / (reach * 0.4), 0, 1) * np.clip((hi - d) / (hi - lo) * gain, 0, 1)
    al = 1 - near * (1 - np.clip((t - 0.06) / 0.86, 0, 1))
    al = np.where(den > 1e-6, al, 1)
    out = a.copy()
    clean = ((rgb - flat * (1 - al[..., None])) / np.maximum(al[..., None], 0.2)).clip(0, 1)
    k = np.clip(al, 0, 1)[..., None]
    out[..., :3] = np.where(al[..., None] < 0.995, clean * k + F * (1 - k), rgb)
    return out, m * al


def pic(cfg, name):
    size = tuple(cfg["canvas"])
    return Image.open(ROOT / "out" / f"{name}.png").convert("RGB").resize(size, Image.LANCZOS)


def zone(cfg, name, blur=0):
    """Named polygon group from the config, scaled to the canvas, 0..1."""
    size = tuple(cfg["canvas"])
    add, minus = make_masks.CUT.get(name) or make_masks.Z[name]
    m = poly(add, minus, 0)
    m = np.asarray(m.resize(size, Image.BICUBIC)).astype("f4") / 255
    m = (m > 0.5).astype("f4")
    return cv2.GaussianBlur(m, (0, 0), blur) if blur else m


def own_zone(cfg, kind, key, over=()):
    """The painted area of this piece, grown a little because soft mask edges let paint spread."""
    add, minus = make_masks.Z[key if key in make_masks.Z else kind]
    size = tuple(cfg["canvas"])
    def grow(im, r):
        m = (np.asarray(im.resize(size, Image.BICUBIC)) > 127).astype("u1")
        px = round((r - 1) / 2 * size[0] / 832)
        return (cv2.dilate(m, disk(px)) if px else m) > 0
    z = grow(poly(add, blur=0), 9)
    solid = base(cfg)["rgba"][..., 3] > 0.5
    for s in minus:
        if s in over:
            continue
        p = grow(poly([s], blur=0), 1)
        z &= ~(p if s is make_masks.FACE else p & solid)
    return z


_base = {}


def base(cfg):
    if not _base:
        a = cut.matte(pic(cfg, cfg["base"]))
        K = a.shape[1] / 832  # a stray smudge on the painted forearm
        spot = cv2.ellipse(np.zeros(a.shape[:2], "u1"), (round(514 * K), round(477 * K)), (round(10 * K), round(14 * K)), 0, 0, 360, 1, -1)
        a[..., :3] = cv2.inpaint((a[..., :3] * 255).astype("u1"), spot, 9, cv2.INPAINT_TELEA).astype("f4") / 255
        skin = (zone(cfg, "skin") > 0.5) & (a[..., 3] > 0.98)
        _base.update(rgba=a, skin=skin, model=cut.skin_model(a, skin))
        L = cut.lab(a[..., :3])
        area = np.asarray(poly([[(343,350),(499,350),(499,440),(488,470),(520,690),(300,690),(354,470),(343,440)]], blur=0).resize(tuple(cfg["canvas"]), Image.NEAREST)) > 127
        sl = area & (a[..., 3] > 0.5) & (cv2.GaussianBlur(L[..., 2], (0, 0), 1.2) < 1.6)
        sl = cv2.morphologyEx(cv2.morphologyEx(sl.astype("u1"), cv2.MORPH_OPEN, disk(2)), cv2.MORPH_CLOSE, disk(8))
        n, lb, st, _ = cv2.connectedComponentsWithStats(sl)
        sl = (lb == 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))).astype("u1")
        n, lb, st, _ = cv2.connectedComponentsWithStats(1 - sl)
        for i in range(1, n):
            if st[i, cv2.CC_STAT_AREA] < 9000:
                sl[lb == i] = 1
        _base["slip"] = sl
        _base["body_skin"] = (a[..., 3] > 0.6) & (cut.skin_dist(a[..., :3], _base["model"]) < 3.4) & (zone(cfg, "torso") < 0.5)
    return _base


def cut_body(cfg, layer):
    b = base(cfg)
    a = b["rgba"].copy()
    feet = zone(cfg, "feet", 8.0)
    scalp = zone(cfg, "scalp") > 0.5
    hair = scalp & (zone(cfg, "features") < 0.5) & (cut.skin_dist(a[..., :3], b["model"]) > 4.2)
    hair = cv2.morphologyEx(hair.astype("u1"), cv2.MORPH_CLOSE, np.ones((7, 7), "u1"))
    ears = np.asarray(poly([[(363, 229), (367, 227), (372, 229), (379, 240), (385, 255), (378, 253), (370, 247), (365, 240)], [(474, 226), (470, 226), (465, 230), (458, 250), (455, 256), (462, 253), (469, 246), (474, 239), (475, 231)]], blur=0).resize((a.shape[1], a.shape[0]), Image.BICUBIC)) > 127
    hair[ears] = 0
    # The plain figure's own hair goes; bare forehead skin continues underneath so any hairline can sit on it.
    brow = (zone(cfg, "forehead") > 0.5) & (np.mgrid[0:a.shape[0], 0:1][0] < 194 * a.shape[1] / 832)
    gone = cv2.dilate(hair, disk(2)) > 0
    tone = np.median(a[(zone(cfg, "face") > 0.5) & (cut.skin_dist(a[..., :3], b["model"]) < 1.6)][:, :3], 0)
    patch = cv2.GaussianBlur((gone & brow).astype("f4"), (0, 0), 1.0)[..., None]
    a[..., :3] = a[..., :3] * (1 - patch) + tone * patch
    a[..., 3] *= 1 - cv2.GaussianBlur((hair.astype(bool) & ~brow).astype("f4"), (0, 0), 0.8)
    # Parts that some clothes replace live on their own layers. Both sides stay solid across each seam.
    body, out, arms = a.copy(), [], 0
    for tag, w in (("feet", feet), ("upperarm", zone(cfg, "upperarm", 3.0)), ("forearm", zone(cfg, "forearm", 3.0)), ("hand", zone(cfg, "hand", 3.0))):
        part = a.copy()
        part[..., 3] *= np.clip(w * 2.4, 0, 1)
        if tag != "feet":  # keep the slip and the waist out of the arm layers
            part[..., 3] *= cv2.GaussianBlur((zone(cfg, "torso") < 0.5).astype("f4"), (0, 0), 0.8)
            w = w * (zone(cfg, "torso") < 0.5)
            arms = arms + w
        body[..., 3] *= np.clip((1 - w) * 2.4, 0, 1)
        if tag == "hand":  # her right hand is a piece of its own: a gripping hand can take its place
            half, right = a.shape[1] // 2, part.copy()
            right[:, half:, 3], part[:, :half, 3] = 0, 0
            out.append(layer(right, "hand_l", Z["feet"], tag="hand hand_l"))
        out.append(layer(part, tag, Z["feet"], tag=tag))
    body[..., 3] *= np.clip((1 - arms) * 2.4, 0, 1)  # nothing of the arms stays behind where two parts meet
    w = np.clip((np.mgrid[0:a.shape[0], 0:1][0] * 832 / a.shape[1] - 850) / 8, 0, 1)  # calves, for shoes that bring their own
    part = body.copy()
    part[..., 3] *= np.clip(w * 2.4, 0, 1)
    body[..., 3] *= np.clip((1 - w) * 2.4, 0, 1)
    out.append(layer(part, "shin", Z["body"], tag="shin"))
    # The slip is its own layer: any dress takes it off, so it can never show at a waist or a neckline.
    w = cv2.GaussianBlur(cv2.dilate(b["slip"], disk(3)).astype("f4"), (0, 0), 1.0)
    part = body.copy()
    part[..., 3] *= np.clip(w * 2, 0, 1)
    body[..., 3] *= np.clip((1 - w) * 1.6, 0, 1)
    out.append(layer(part, "slip", Z["feet"], tag="slip"))
    return [layer(body, "body", Z["body"])] + out


def cut_dress(cfg, key, c, layer):
    b = base(cfg)
    src = pic(cfg, c["src"])
    a = cut.matte(src, c.get("t_lo", 4.0), holes=c.get("holes", True))
    z = own_zone(cfg, "dress", key, make_masks.HANDS if c.get("cover_hands") else ())
    ab = b["rgba"][..., 3]
    sd = cut.skin_dist(a[..., :3], b["model"])
    diff = np.linalg.norm(cut.lab(a[..., :3]) - cut.lab(b["rgba"][..., :3]), axis=-1)
    on = a[..., 3] > 0.5
    keep_skin = b["body_skin"] & (sd < c.get("skin", 2.4))
    if c.get("cover_hands"):
        keep_skin &= zone(cfg, "hand") < 0.5
    # Backdrop showing between sleeves, arms and waist: same colour as the flat backdrop, smooth, never over the body.
    raw = cut.lab(np.asarray(src).astype("f4") / 255)
    flat_ = np.median(np.concatenate([raw[:14].reshape(-1, 3), raw[-14:, :60].reshape(-1, 3)]), 0)
    gd = np.linalg.norm((raw - flat_) * [0.5, 1.6, 1.6], axis=-1)
    # Over the body this is only possible close to its outline; further in, the same tint is cloth (a green ribbon, say).
    loosely = cv2.distanceTransform((ab > 0.5).astype("u1"), cv2.DIST_L2, 5) < (900 if c.get("gap_free") else c.get("gap_rim", 0) * src.width / 832)
    seed = cv2.morphologyEx(((gd < c.get("gap", 9)) & ((ab < 0.05) | loosely)).astype("u1"), cv2.MORPH_OPEN, disk(2))
    reach = ((gd < c.get("gap", 9) * 2.1) & ((ab < 0.3) | loosely)).astype("u1")  # then follow the same tint into its soft edges
    for i in range(9):
        seed = cv2.dilate(seed, disk(1) if i % 2 else np.ones((3, 3), "u1")) & reach
    gap = seed > 0
    # Shadow cast on the floor: the backdrop's own tint, only darker, low in the picture and reaching the outside.
    low = np.mgrid[0:src.height, 0:1][0] > c.get("floor", 1060) * src.width / 832
    tint = np.abs(raw[..., 1:] - flat_[1:]).max(-1)
    floor = (low & (tint < 4.5) & (raw[..., 0] < flat_[0] + 3) & (raw[..., 0] > flat_[0] - 46)).astype("u1")
    floor = cv2.morphologyEx(floor, cv2.MORPH_OPEN, disk(2))
    out_ = cv2.dilate((a[..., 3] < 0.1).astype("u1"), disk(4))
    n, lb = cv2.connectedComponents(floor, connectivity=4)
    hit = np.unique(lb[(out_ > 0) & (floor > 0)])
    gap |= cv2.dilate(np.isin(lb, hit[hit > 0]).astype("u1"), disk(2)) > 0
    slip = (ab > 0.9) & ~b["body_skin"] & (zone(cfg, "torso") > 0.5)  # where the plain slip was, any cloth is the new dress
    # The plain slip must never peek out: wherever it was, the picture (cloth or painted skin) belongs to the dress.
    under = (ab > 0.5) & (b["slip"] > 0.5)
    under = (cv2.dilate(under.astype("u1"), disk(7)) > 0) & (gd > c.get("under_gap", 13)) & (raw[..., 0] > c.get("under_dark", 0))
    if c.get("no_pale"):  # coloured gowns: a pale cool rim there is still the slip, not the gown
        LL = cut.lab(cv2.GaussianBlur(a[..., :3], (0, 0), 0.8))
        rim = (LL[..., 2] < 0.5) & (LL[..., 0] > 48) & (np.abs(LL[..., 1]) < 6) & (cv2.distanceTransform(((ab > 0.5) & (b["slip"] > 0)).astype("u1"), cv2.DIST_L2, 5) < 26)
        rim = cv2.dilate(rim.astype("u1"), disk(1)) > 0
        under &= ~rim
        z = z & ~(rim & (zone(cfg, "torso") > 0.5) & (np.mgrid[0:src.height, 0:1][0] < 560 * src.width / 832))
    z, slip, keep_skin = z | under, slip | under, keep_skin & ~under
    if c.get("whole_to"):  # pale lace and sheer sleeves look like skin; down to this line everything painted is the dress
        whole = z & on & (np.mgrid[0:src.height, 0:1][0] < c["whole_to"] * src.width / 832)
        slip, keep_skin = slip | whole, keep_skin & ~whole
    fg = z & on & ((ab < 0.05) | (sd > c.get("sure", 5.5)) | slip) & ~gap
    bg = ~z | (a[..., 3] < 0.08) | (keep_skin & (diff < 9)) | gap
    if c.get("legs_from"):  # short skirts: the render's own legs go, the figure's stay
        L = cut.lab(cv2.GaussianBlur(a[..., :3], (0, 0), 1.0))
        way = np.asarray(poly([[(318,600),(526,600),(520,930),(330,930)]], blur=0).resize(src.size, Image.NEAREST)) > 127
        leg = (L[..., 1] > c.get("leg_a", 2.2)) & (L[..., 2] > 1.0) & (np.mgrid[0:src.height, 0:1][0] > c["legs_from"] * src.width / 832) & way
        leg = cv2.dilate(cv2.morphologyEx(leg.astype("u1"), cv2.MORPH_OPEN, disk(2)), disk(4)) > 0
        fg, bg = fg & ~leg, bg | leg
    for name, val in (("force", True), ("drop", False)):
        for s in c.get(name, []):
            m = np.asarray(poly([s], blur=0).resize(src.size, Image.NEAREST)) > 127
            fg, bg = (fg | (m & on), bg & ~m) if val else (fg & ~m, bg | m)
    for s in c.get("cloth", []):  # pale cloth that a colour test takes for skin: inside this outline all of it is the gown
        m = np.asarray(poly([s], blur=0).resize(src.size, Image.NEAREST)) > 127
        fg, bg, z, keep_skin, gap = fg | m, bg & ~m, z | m, keep_skin & ~m, gap & ~m
        a[..., 3] = np.where(m, 1, a[..., 3])
    for s in c.get("drop_grey", []):  # a patch of lit floor seen under the hem
        m = np.asarray(poly([s], blur=0).resize(src.size, Image.NEAREST)) > 127
        soft = cv2.GaussianBlur(a[..., :3], (0, 0), 2.0)
        m &= np.hypot(*(cut.lab(soft)[..., i] for i in (1, 2))) < 13
        m = cv2.morphologyEx(cv2.morphologyEx(m.astype("u1"), cv2.MORPH_OPEN, disk(3)), cv2.MORPH_CLOSE, disk(6)) > 0
        fg, bg = fg & ~m, bg | m
    if c.get("open"):  # thigh skin painted right below the hem belongs to the dress: the plain slip would show there
        top = np.asarray(poly([c["open"]], blur=0).resize(src.size, Image.NEAREST)) > 127
        top &= np.mgrid[0:src.height, 0:1][0] < (c.get("keep_to", (686, 700))[1] + 2) * src.width / 832
        fg, bg, keep_skin = fg | (top & on), bg & ~top, keep_skin & ~top
    sure_ = None
    if c.get("trace"):  # pale dresses: the outline is traced by hand down to trace_to, colours only settle its rim
        whole = isinstance(c["trace"][0][0], list)  # several outlines: they cover the whole gown, behind her own hands
        shape_ = np.asarray(poly(c["trace"] if whole else [c["trace"]], blur=0).resize(src.size, Image.BICUBIC)) > 127
        if whole:
            shape_ &= ~((zone(cfg, "hand") > 0.5) & (ab > 0.4) & ~slip)
        part_ = np.mgrid[0:src.height, 0:1][0] < c["trace_to"] * src.width / 832
        sure_, near_ = part_ & (cv2.erode(shape_.astype("u1"), disk(3)) > 0), cv2.dilate(shape_.astype("u1"), disk(3)) > 0
        fg, bg = fg & (near_ | ~part_) | sure_, (bg & ~sure_) | (part_ & ~near_)
        z, keep_skin, gap = z | (part_ & near_), keep_skin & ~sure_, gap & ~sure_
    ys, xs = np.where(z)
    box = np.s_[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    m = np.zeros(z.shape, "f4")
    m[box] = cut.grab(np.ascontiguousarray(a[box][..., :3]), fg[box], bg[box], (z & on & ~keep_skin)[box], 2)
    m *= 1 - cv2.GaussianBlur(gap.astype("f4"), (0, 0), 0.7)
    if sure_ is not None:
        m = np.where(sure_, 1, m)
        a[..., 3] = np.where(sure_, 1, a[..., 3])
        if whole:  # a smooth cut along the traced line, a hair inside it
            line_ = np.clip((cv2.GaussianBlur(shape_.astype("f4"), (0, 0), 2.4) - 0.58) * 4 + 0.5, 0, 1)
            m, a[..., 3] = np.where(part_, line_, m), np.where(part_, 1, a[..., 3])
            a[..., :3] = np.where((part_ & near_)[..., None], np.asarray(src).astype("f4") / 255, a[..., :3])
    round_ = np.clip((cv2.GaussianBlur(m, (0, 0), 4.0) - 0.5) * 5 + 0.5, 0, 1)  # hems: calm the ragged line where cloth met shadow
    m = np.where(low, round_, m)
    if c.get("sheer", 34):
        flat_rgb = np.median(np.asarray(src).astype("f4")[-14:, :60].reshape(-1, 3) / 255, 0)
        a, m = unmix(a, m, flat_rgb, c.get("sheer", 34))
    if c.get("glare"):  # blown-out highlights take on the colour of the cloth
        L = cut.lab(a[..., :3])
        w = np.clip((L[..., 0] - 82) / 12, 0, 1) * np.clip((13 - np.hypot(L[..., 1], L[..., 2])) / 6, 0, 1) * (np.mgrid[0:src.height, 0:1][0] > 560 * src.width / 832)
        w = cv2.GaussianBlur(w.astype("f4"), (0, 0), 1.0)[..., None]
        a[..., :3] *= 1 - w * (1 - np.array(c["glare"], "f4"))
    if c.get("shoulders"):  # closed collars: no stray hair of the painted figure, and cloth over all of the bare shoulders
        yy, xx = np.mgrid[0:src.height, 0:src.width] * 832 / src.width
        spot = (yy > 284) & (yy < 332) & (xx > 318) & (xx < 516) & ((xx < 399) | (xx > 440))
        dark = cv2.dilate((spot & (cut.lab(a[..., :3])[..., 0] < c["shoulders"])).astype("u1"), disk(3)) > 0
        m = np.where(dark, 0, m)
        have = a.copy()
        have[..., 3] *= m
        col, near_ = bleed(have, 40)
        col = cv2.GaussianBlur(col, (0, 0), 9)
        need = (ab > 0.5) & (yy > 304) & (yy < 345) & ((xx < 396) | (xx > 445)) & near_
        need = cv2.GaussianBlur(need.astype("f4"), (0, 0), 0.9) * (1 - have[..., 3])
        a[..., :3] = a[..., :3] * (1 - need[..., None]) + col * need[..., None]
        m, a[..., 3] = np.maximum(m, need), np.maximum(a[..., 3], need)
    art = a.copy()
    art[..., 3] = cut.clean_alpha(a[..., 3] * m)
    if c.get("arms"):  # sleeves that end on bare skin bring their own shoulder, so cloth and skin always meet cleanly
        own = zone(cfg, "upperarm", 2.0) * z * ~gap
        m = np.maximum(m, own)
    a[..., 3] = cut.clean_alpha(a[..., 3] * m)
    if not c.get("cover_hands"):  # specks of her painted fingers: unseen under the figure's own hand, but not under one that holds something
        near = zone(cfg, "hand") > 0.5
        n, lb, st, _ = cv2.connectedComponentsWithStats((a[..., 3] > 0.05).astype("u1"))
        specks = [i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] < 4000 and (near & (lb == i)).any()]
        a[..., 3][cv2.dilate(np.isin(lb, specks).astype("u1"), disk(2)) > 0] = 0
        own = near & (ab > 0.3) & (cut.skin_dist(cv2.GaussianBlur(a[..., :3], (0, 0), 1.0), b["model"]) < 3.0) & (np.mgrid[0:src.height, 0:src.width][1] < src.width // 2)
        a[..., 3] *= 1 - cv2.GaussianBlur(own.astype("f4"), (0, 0), 1.0) * c.get("fingers", 1)
    if c.get("melt"):  # [y0, y1, outline]: painted skin above a neckline fades into the figure's own
        y0, y1, q = c["melt"]
        m = cv2.GaussianBlur((np.asarray(poly([q], blur=0).resize(src.size, Image.BICUBIC)) > 127).astype("f4"), (0, 0), 1.0)
        a[..., 3] *= 1 - m * np.clip((y1 - np.mgrid[0:src.height, 0:1][0] * 832 / src.width) / (y1 - y0), 0, 1)
    hides = c.get("hides", []) + ["slip"]
    out = []
    for i, (q, back_) in enumerate(c.get("hands_on", [])):  # painted hands become pieces of their own, and the sleeve goes on behind them
        px = lambda t, blur: cv2.GaussianBlur((np.asarray(poly([t], blur=0).resize(src.size, Image.BICUBIC)) > 127).astype("f4"), (0, 0), blur)
        m, sleeve = px(q, 1.0), px(back_, 1.0)
        wide = cv2.dilate((m > 0.3).astype("u1"), disk(4)) > 0
        own = a.copy()
        own[..., 3] *= np.clip(cv2.GaussianBlur(cv2.dilate((m > 0.5).astype("u1"), disk(2)).astype("f4"), (0, 0), 0.8), 0, 1)
        out.append(layer(own, f"{key}_hand{i or ''}", Z["dress"] + 1, **({} if i else dict(tag="hand_l"))))
        rest = a.copy()
        rest[..., 3] = np.where(wide, 0, a[..., 3] * (sleeve > 0.5))
        col = cv2.GaussianBlur(bleed(rest, 60)[0], (0, 0), 5)
        w = cv2.GaussianBlur(wide.astype("f4"), (0, 0), 1.0)[..., None]
        a[..., :3] = a[..., :3] * (1 - w) + col * w
        a[..., 3] = a[..., 3] * (1 - w[..., 0]) + sleeve * w[..., 0]
        art = a.copy()
    if c.get("mend"):  # the skirt behind her right hand, shown when a closed hand takes that hand's place
        way_ = np.asarray(poly(c["mend"], blur=0).resize(src.size, Image.BICUBIC)) > 127
        good_ = a.copy()
        good_[..., 3] = np.where(cv2.dilate(way_.astype("u1"), disk(5)) > 0, 0, cv2.erode(a[..., 3], disk(3)))
        col_, _ = bleed(good_, 60)
        out.append(layer(np.dstack([cv2.GaussianBlur(col_, (0, 0), 6), cv2.GaussianBlur(way_.astype("f4"), (0, 0), 1.6)]), f"{key}_fill", Z["dress"] + 1, tag="fill"))
    if c.get("under_hem"):  # where the render's legs stood in front of the back petals, the petals continue
        yy = np.mgrid[0:src.height, 0:1][0] * 832 / src.width
        part = a.copy()
        part[..., 3] = np.where(leg | (cut.lab(a[..., :3])[..., 0] > 84), 0, a[..., 3])
        col, _ = bleed(part, 8)
        xx = np.arange(src.width)[None] * 832 / src.width
        edge = c["under_hem"] + 3.0 * np.sin(xx / 5.2)
        part[..., :3] = cv2.GaussianBlur(col, (0, 0), 3)
        part[..., 3] = cv2.GaussianBlur(cv2.dilate(leg.astype("u1"), disk(4)).astype("f4"), (0, 0), 0.8) * np.clip((edge - yy) * 1.5, 0, 1)
        out.append(layer(part, f"{key}_back", 15))
    if c.get("open"):
        # Open skirts: the lining moves behind the figure and is painted on where the render had its own legs and shoes.
        k = src.width / 832
        shape = lambda q: np.asarray(poly([q], blur=0).resize(src.size, Image.BICUBIC)) > 127
        way, legs = shape(c["open"]), cv2.dilate(shape(c["legs"]).astype("u1"), disk(5)) > 0
        warm = cut.lab(cv2.GaussianBlur(a[..., :3], (0, 0), 1.0))  # painted skin that strays past the traced legs is no lining either
        legs |= cv2.dilate((way & (warm[..., 2] > c.get("lining_b", 99))).astype("u1"), disk(6)) > 0
        yy = np.mgrid[0:src.height, 0:1][0] / k
        y0, y1 = c.get("keep_to", (686, 700))  # thigh skin above the slip's hem stays with the dress
        gone = cv2.GaussianBlur(way.astype("f4"), (0, 0), 0.9) * np.clip((yy - y0) / (y1 - y0), 0, 1)
        pure = a.copy()
        pure[..., 3] = np.where(way & ~legs, a[..., 3], 0)
        col, _ = bleed(pure, 8)
        small = tuple(v // 4 for v in src.size)
        near_way = cv2.dilate(way.astype("u1"), disk(8)) > 0
        al = cv2.inpaint((cv2.resize(np.where(way, a[..., 3], 0), small) * 255).astype("u1"), cv2.resize((legs & way | (near_way & ~way)).astype("u1"), small, interpolation=cv2.INTER_NEAREST), 6, cv2.INPAINT_TELEA)
        al = np.clip((cv2.resize(al, src.size, interpolation=cv2.INTER_CUBIC).astype("f4") / 255 - 0.35) / 0.3, 0, 1)
        al = np.where(near_way, np.maximum(al, np.clip((c.get("solid_to", 1112) - yy) / 6, 0, 1)), al)
        al = al * np.clip((c.get("lining_end", 1300) - yy) / 5, 0, 1)
        fillin = cv2.GaussianBlur((legs | ~way).astype("f4"), (0, 0), 1.5)[..., None]
        lining = a.copy()
        lining[..., :3] = a[..., :3] * (1 - fillin) + cv2.GaussianBlur(col, (0, 0), 7) * c.get("lining", 0.9) * fillin
        lining[..., 3] = np.where(legs | ~way, al, a[..., 3]) * cv2.GaussianBlur(near_way.astype("f4"), (0, 0), 1.0)
        out.append(layer(lining, f"{key}_back", 15))
        if c.get("hem"):  # bare thigh above the slip's hem: the figure's own legs simply continue up to the cloth
            hx, hy = np.array(c["hem"], "f4").T
            line_y = np.interp(np.arange(src.width) / k, hx, hy)[None]
            bare = way & (yy > line_y) & (yy < y1 + 2)
            row = round((y1 + 4) * k)
            legs_up = np.repeat(np.median(b["rgba"][row - 2:row + 3], 0)[None], src.height, 0)
            shade_ = 1 - 0.30 * np.exp(-np.maximum(yy - line_y, 0) / 7.0)[..., None] * np.array([0.7, 1.0, 0.95], "f4")
            w_ = np.clip((cv2.GaussianBlur(bare.astype("f4"), (0, 0), 2.6) - 0.5) * 3.4 + 0.5, 0, 1)[..., None] if c.get("cloth") or c.get("trace") or c.get("smooth") else cv2.GaussianBlur(bare.astype("f4"), (0, 0), 0.8)[..., None]
            a[..., :3] = a[..., :3] * (1 - w_) + legs_up[..., :3] * shade_ * w_
            a[..., 3] = a[..., 3] * (1 - w_[..., 0]) + legs_up[..., 3] * w_[..., 0]
        a[..., 3] = cut.clean_alpha(a[..., 3] * (1 - gone))
        skin_ = cv2.GaussianBlur((legs & way).astype("f4"), (0, 0), 0.8)
        fa = (a[..., 3] * (1 - skin_))[..., None]
        art = np.dstack([lining[..., :3] * (1 - fa) + a[..., :3] * fa, np.maximum(lining[..., 3], fa[..., 0])])
    return out + [layer(a, key, Z["dress"], **(dict(hides=hides) if hides else {}))], art


def bleed(a, px):
    """Extend colour and coverage inwards so nothing gaps when a layer sits underneath another."""
    solid = (a[..., 3] > 0.6).astype("u1")
    _, lab_ = cv2.distanceTransformWithLabels(1 - solid, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    ys, xs = np.where(solid > 0)
    lut = np.zeros((lab_.max() + 1, 2), int)
    lut[lab_[ys, xs]] = np.stack([ys, xs], 1)
    near = lut[lab_]
    fill = a[near[..., 0], near[..., 1], :3]
    return cv2.GaussianBlur(fill, (0, 0), 2.0), cv2.distanceTransform(1 - solid, cv2.DIST_L2, 5) < px


def comb(rgb, hole, good, slope, reach=90):
    """Fill marked pixels along the direction the strands run (slope = sideways step per row), so locks stay locks."""
    h, w = hole.shape
    ys, xs = np.where(hole)
    out = rgb.copy()
    got = []
    for sign in (-1, 1):
        col, dist = np.zeros((len(ys), 3), "f4"), np.full(len(ys), np.inf, "f4")
        for t in range(1, reach):
            todo = np.isinf(dist)
            if not todo.any():
                break
            y = np.clip(ys + sign * t, 0, h - 1)
            x = np.clip(np.round(xs + sign * t * slope[ys, xs]).astype(int), 0, w - 1)
            hit = todo & good[y, x]
            col[hit], dist[hit] = rgb[y[hit], x[hit]], t
        got.append((col, dist))
    (c0, d0), (c1, d1) = got
    w0, w1 = 1 / d0, 1 / d1
    ok = (w0 + w1) > 0
    f = (c0 * w0[:, None] + c1 * w1[:, None]) / np.maximum(w0 + w1, 1e-6)[:, None]
    out[ys[ok], xs[ok]] = f[ok]
    soft = cv2.GaussianBlur(out, (0, 0), 0.9)
    k = cv2.GaussianBlur(hole.astype("f4"), (0, 0), 1.2)[..., None]
    return out * (1 - k) + soft * k


def lashes(cfg):
    """The figure's own lashes and brows as ink, to be drawn over locks that fall across the outer corner of an eye."""
    a = base(cfg)["rgba"][..., :3]
    K = a.shape[1] / 832
    lash = [[(377.5, 214), (384, 211), (394, 212), (394, 224), (384, 230), (379, 230), (376.5, 226)], [(460.5, 214), (455, 211), (445, 212), (445, 224), (455, 230), (459, 230), (461.5, 226)]]
    brow = [[(378, 203), (396, 199), (412, 202), (411, 208), (396, 207), (379, 211)], [(428, 202), (444, 199), (462, 205), (462, 211), (444, 207), (428, 208)]]
    size = (a.shape[1], a.shape[0])
    z = sum(cv2.GaussianBlur((np.asarray(poly(g, blur=0).resize(size, Image.BICUBIC)) > 127).astype("f4"), (0, 0), 0.6 * K) * v for g, v in ((lash, 1.0), (brow, 0.55)))
    skin = np.median(a[round(243 * K):round(250 * K), round(392 * K):round(410 * K)].reshape(-1, 3), 0)
    lum = a @ np.array([0.3, 0.59, 0.11], "f4")
    s_l, d_l = float(skin @ [0.3, 0.59, 0.11]), 0.22
    ink = np.clip((s_l - 0.10 - lum) / (s_l - 0.10 - d_l), 0, 1) ** 0.8
    ink = cv2.GaussianBlur(ink.astype("f4"), (0, 0), 0.5)
    return np.clip(ink * z, 0, 1), np.clip((a - skin * (1 - ink[..., None])) / np.maximum(ink[..., None], 0.35), 0, 1)


def face_door(cfg, img, c):
    """The opening the hair leaves for her face, found instead of traced: skin that hangs together with the untouched middle."""
    b = base(cfg)
    K = img.width / 832
    rgb = np.asarray(img).astype("f4") / 255
    yy, xx = np.mgrid[0:img.height, 0:img.width].astype("f4") / K
    shape = lambda q: np.asarray(poly([q], blur=0).resize(img.size, Image.BICUBIC)) > 127
    core = shape([(385, 211), (454, 211), (457, 236), (447, 260), (421, 280), (396, 260), (382, 236)])
    sd = cut.skin_dist(cv2.GaussianBlur(rgb, (0, 0), 0.8), b["model"])
    d = np.linalg.norm(cut.lab(rgb) - cut.lab(b["rgba"][..., :3]), axis=-1)
    room = shape([(352, 160), (488, 160), (490, 236), (468, 246), (457, 256), (445, 270), (437, 277), (421, 287), (404, 278), (392, 266), (382, 252), (374, 246), (350, 236)])
    m = ((sd < c.get("door_sd", 4.2)) | (cv2.GaussianBlur(d.astype("f4"), (0, 0), 1.0) < 6)) & room | core
    r = lambda v: disk(max(round(v * K), 1))
    m = cv2.morphologyEx(cv2.morphologyEx(m.astype("u1"), cv2.MORPH_OPEN, r(.7)), cv2.MORPH_CLOSE, r(2.2)) | core
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, r(1.6))
    n, lb = cv2.connectedComponents(m)
    m = lb == lb[round(245 * K), round(421 * K)]
    n, lb, st, _ = cv2.connectedComponentsWithStats((~m).astype("u1"), connectivity=4)
    m |= np.isin(lb, [i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] < 900 * K * K])
    return cv2.GaussianBlur(m.astype("f4"), (0, 0), 1.6) > 0.5


def tug(im, rows, hold=()):
    """Move a painted line onto the figure's own, smoothly: [x, still above y, painted y, hers] in figure units."""
    K = im.width / 832
    yy, xx = (np.mgrid[0:im.height, 0:im.width] / K).astype("f4")
    x_, *cols = np.array(rows, "f4").T
    top, s_, t_ = (cv2.GaussianBlur(np.interp(xx[:1], x_, v).astype("f4"), (0, 0), 1.67 * K) for v in cols)
    up = np.clip((yy - top) / np.maximum(t_ - top, 1), 0, 1)
    dn = np.clip((yy - t_) / 130, 0, 1)
    d = (t_ - s_) * up * (1 - dn * dn * (3 - 2 * dn))
    for l_, r_, y0, y1, to in hold:  # what the painted neck covered, taken from the lock beside it
        xx = np.where((xx > l_) & (xx < r_) & (yy > y0) & (yy < y1), to + (xx - to) * 0.12, xx).astype("f4")
    return Image.fromarray(cv2.remap(np.asarray(im.convert("RGB")), (xx * K).astype("f4"), ((yy - d) * K).astype("f4"), cv2.INTER_CUBIC))


def cut_hair(cfg, key, c, layer):
    b = base(cfg)
    src = pic(cfg, c["src"])
    if c.get("patch"):  # small slips of the brush, closed from what is around them
        hole_ = (np.asarray(poly(c["patch"], blur=0).resize(src.size, Image.BICUBIC)) > 127).astype("u1")
        src = Image.fromarray(cv2.inpaint(np.asarray(src.convert("RGB")).copy(), hole_, 7, cv2.INPAINT_TELEA))
    if c.get("stretch"):  # the painting's shoulders sit higher than hers: the locks above run on down to hers
        src = tug(src, c["stretch"], c.get("hold", []))
    if c.get("wash"):  # painted fingers in front of the hair, washed over with the hair around them
        im_ = np.asarray(src.convert("RGB")).astype("f4") / 255
        hole_ = (np.asarray(poly(c["wash"], blur=0).resize(src.size, Image.BICUBIC)) > 127).astype("f4")
        w_ = (cut.lab(im_)[..., 2] < c.get("wash_b", -6)) * (1 - cv2.dilate(hole_, disk(3)))
        f_ = cv2.GaussianBlur(np.dstack([im_ * w_[..., None], w_]).astype("f4"), (0, 0), 12 * src.width / 832)
        g_ = cv2.GaussianBlur(hole_, (0, 0), 2.0)[..., None]
        src = Image.fromarray(np.round((im_ * (1 - g_) + f_[..., :3] / np.maximum(f_[..., 3:], 1e-4) * g_) * 255).clip(0, 255).astype("u1"))
    a = cut.matte(src, c.get("t_lo", 6.5))
    if c.get("key"):  # a tail that swings away from her encloses pieces of backdrop: take that colour out everywhere
        lo, hi = c["key"]
        raw = np.asarray(src).astype("f4") / 255
        bg_ = np.median(raw[:12].reshape(-1, 3), 0)
        lr = cut.lab(raw)
        k_ = np.clip((np.linalg.norm(lr - cut.lab(bg_[None, None])[0, 0], axis=-1) - lo) / (hi - lo), 0, 1)
        if c.get("violet"):  # fine violet strands: how violet a pixel is tells how much of it is hair
            off_ = cv2.dilate((b["rgba"][..., 3] > 0.5).astype("u1"), disk(3)) == 0
            v_ = np.clip((lr[..., 1] - lr[..., 2] - c["violet"][0]) / (c["violet"][1] - c["violet"][0]), 0, 1)
            k_ = np.where(off_ & (lr[..., 0] < 82), np.minimum(k_, v_), k_)
        a[..., :3] = np.where((k_ < 1)[..., None], np.clip((raw - bg_ * (1 - k_[..., None])) / np.maximum(k_[..., None], .25), 0, 1), a[..., :3])
        a[..., 3] = np.minimum(a[..., 3], k_)
    if c.get("pale_out"):  # white light painted along the outside of dark hair
        l_ = cut.lab(np.asarray(src).astype("f4") / 255)
        w_ = np.clip((l_[..., 0] - 60) / 8, 0, 1) * np.clip((16 - np.hypot(l_[..., 1], l_[..., 2])) / 6, 0, 1) * (cv2.dilate((b["rgba"][..., 3] > 0.5).astype("u1"), disk(3)) == 0)
        a[..., 3] *= 1 - cv2.GaussianBlur(cv2.dilate(w_.astype("f4"), disk(2)), (0, 0), 0.8)
    for q in c.get("solid", []):  # traced locks whose rim is too close to the backdrop for the colour key
        a[..., 3] = np.maximum(a[..., 3], cv2.GaussianBlur((np.asarray(poly([q], blur=0).resize(src.size, Image.BICUBIC)) > 127).astype("f4"), (0, 0), 1.0))
    z = own_zone(cfg, "hair", key)
    z |= (zone(cfg, "scalp") > 0.5) & (np.mgrid[0:src.height, 0:1][0] < 262 * src.width / 832)
    K = src.width / 832
    door = None
    if c.get("face"):  # the opening the hair leaves for the face, traced from the painting or found by its skin
        door = face_door(cfg, src, c) if c["face"] == "auto" else np.asarray(poly([c["face"]], blur=0).resize(src.size, Image.BICUBIC)) > 127
        door = cv2.GaussianBlur(door.astype("f4"), (0, 0), 1.6) > 0.5
        yy0, xx0 = np.mgrid[0:src.height, 0:src.width] / K
        band = (yy0 > 203) & (yy0 < 238) & (xx0 > 335) & (xx0 < 505) & (a[..., 3] > 0.5) & ~door
        LL = cv2.GaussianBlur(cut.lab(a[..., :3])[..., 0].astype("f4"), (0, 0), 0.8)
        thin = np.maximum(cv2.morphologyEx(LL, cv2.MORPH_BLACKHAT, disk(8)), cv2.morphologyEx(LL, cv2.MORPH_TOPHAT, disk(8)) * c.get("pale_lash", 0))
        rim = cv2.distanceTransform((a[..., 3] > 0.5).astype("u1"), cv2.DIST_L2, 5) < c.get("rim", 6) * K
        out_of = cv2.distanceTransform((~door).astype("u1"), cv2.DIST_L2, 5) / K
        hole = band & ~rim & (thin > c.get("lash", 4)) & (yy0 > 207)
        hole |= band & (out_of < c.get("near", 7)) & (yy0 > c.get("near_y", 209)) & (yy0 < 235)
        hole |= band & (out_of < 16) & (cut.skin_dist(a[..., :3], b["model"]) < 2.2)
        hole = cv2.dilate(hole.astype("u1"), disk(3)) > 0
        hole &= band & (out_of < c.get("reach", 999))
        good = (a[..., 3] > 0.9) & ~hole & (out_of > 1.2)
        sl, sr = c.get("comb", (0, 0))
        a[..., :3] = comb(a[..., :3], hole, good, np.where(xx0 < 420, sl, sr).astype("f4"))
        tone = np.percentile(a[good & band][:, :3], 8, axis=0) * 0.86
        line_ = np.clip(1.5 - out_of, 0, 1) * np.clip((yy0 - 204) / 6, 0, 1) * np.clip((242 - yy0) / 6, 0, 1) * (a[..., 3] > 0.5) * 0.62
        a[..., :3] = a[..., :3] * (1 - line_[..., None]) + tone * line_[..., None]
    face = door if door is not None else zone(cfg, "core") > 0.5
    # Long painted lashes that cross the temples: repaint just those thin lines from the locks around them.
    lz = zone(cfg, "lash") > 0.5
    g = cv2.GaussianBlur((cut.lab(a[..., :3])[..., 0]).astype("f4"), (0, 0), 0.7)
    thin = np.maximum(cv2.morphologyEx(g, cv2.MORPH_BLACKHAT, disk(6)), cv2.morphologyEx(g, cv2.MORPH_TOPHAT, disk(6)) * c.get("pale_lash", 0))
    rim = cv2.distanceTransform((a[..., 3] > 0.5).astype("u1"), cv2.DIST_L2, 5) < 9 * src.width / 832  # the hair's own outline stays as painted
    line = cv2.dilate((lz & ~face & ~rim & (thin > c.get("lash", 5))).astype("u1"), disk(2))
    y0, y1, x0, x1 = (round(v * src.width / 832) for v in (190, 256, 335, 505))
    box = np.s_[y0:y1, x0:x1]
    if door is None:
        a[box][..., :3] = cv2.inpaint(np.ascontiguousarray((a[box][..., :3] * 255).astype("u1")), np.ascontiguousarray(line[box]), 5, cv2.INPAINT_TELEA).astype("f4") / 255
    ab = b["rgba"][..., 3] > 0.5
    scalp = zone(cfg, "scalp") > 0.5
    head = zone(cfg, "head") > 0.5
    on = a[..., 3] > 0.5
    L = cut.lab(a[..., :3])
    # The hair's own colours, learned where nothing else can be: outside the body, above the brow.
    sure = z & on & (~ab | scalp) & ~face & (cut.skin_dist(a[..., :3], b["model"]) > 3.0)
    px = L[sure]
    mean, inv = px.mean(0), np.linalg.inv(np.cov(px.T) + np.eye(3) * 12)
    d = L - mean
    hd = np.sqrt(np.einsum("...i,ij,...j->...", d, inv, d))
    sd = cut.skin_dist(a[..., :3], b["model"])
    diff = np.linalg.norm(L - cut.lab(b["rgba"][..., :3]), axis=-1)
    # Backdrop seen through loops of hair.
    bgc = cut.lab(np.asarray(src).astype("f4") / 255)
    ring = np.median(bgc[:12].reshape(-1, 3), 0)
    gap = (np.linalg.norm(bgc - ring, axis=-1) < c.get("gap", 11)) & ~ab & (cv2.GaussianBlur(hd, (0, 0), 1.2) > c.get("gap_hd", 1.6))
    yy = np.mgrid[0:src.height, 0:1][0] / K
    chin = yy > 298
    # The render's arm can sit a little outside the figure's: that rim of skin is not hair, the locks close over it.
    off = cv2.distanceTransform((~ab).astype("u1"), cv2.DIST_L2, 5)
    rim_skin = ~ab & (off < 12 * K) & chin & (sd < 4.5) & (hd > sd)
    rim_skin = (cv2.dilate(cv2.morphologyEx(rim_skin.astype("u1"), cv2.MORPH_OPEN, disk(1)), disk(4)) > 0) & ~ab & (off < 13 * K)
    if c.get("rim_skin"):
        a[..., 3] = np.where(rim_skin, 0, a[..., 3])
        on = on & ~rim_skin
    likely = z & on & ~gap & (hd < sd) & (diff > 8)
    fg = likely & (hd < 2.2) & (sd > 3.2) & ~face
    slip = ab & chin & ~b["body_skin"] & (diff < 20) & (np.abs(L[..., 0] - mean[0]) > 12) & (hd > 2.4)
    if c.get("l_max"):  # dark locks over the white slip: nothing pale on the body belongs to them
        slip |= ab & chin & (L[..., 0] > c["l_max"])
    bg = ~z | face | (a[..., 3] < 0.08) | gap | (ab & (diff < 5) & ~scalp) | slip
    for name, val in (("force", True), ("drop", False)):
        for s in c.get(name, []):
            m = np.asarray(poly([s], blur=0).resize(src.size, Image.NEAREST)) > 127
            fg, bg = (fg | (m & on), bg & ~m) if val else (fg & ~m, bg | m)
    traced = None
    if c.get("trace"):  # pale braids over pale cloth: the lock is outlined by hand, only its rim is left to the colours
        shape = np.asarray(poly(c["trace"] if isinstance(c["trace"][0][0], (list, tuple)) else [c["trace"]], blur=0).resize(src.size, Image.BICUBIC)) > 127
        sure_in, reach_ = cv2.erode(shape.astype("u1"), disk(4)) > 0, cv2.dilate(shape.astype("u1"), disk(4)) > 0
        body_ = yy > c.get("trace_from", 325)
        fg, bg = (fg & ~body_) | (sure_in & body_), (bg & ~body_) | (body_ & ~reach_)
        likely = np.where(body_, reach_, likely)
        traced = body_ & sure_in, body_ & reach_
    m = cut.grab(a[..., :3], fg, bg, likely)
    if traced:
        m = np.where(traced[0], 1, m)
    # Away from the figure everything that is not backdrop is hair, so the soft matte alone keeps every fine strand.
    free = cv2.distanceTransform((~ab).astype("u1"), cv2.DIST_L2, 5)
    loose = cv2.GaussianBlur((z & ~(gap & (a[..., 3] < 0.6))).astype("f4"), (0, 0), 0.7)
    for s in c.get("drop", []):
        loose *= 1 - cv2.GaussianBlur((np.asarray(poly([s], blur=0).resize(src.size, Image.BICUBIC)) > 127).astype("f4"), (0, 0), 1.3)
    t = np.clip((free - 3) / 4, 0, 1)
    m = np.where(traced[1], m, m * (1 - t) + loose * t) if traced else m * (1 - t) + loose * t
    # Shiny highlights on the crown are hair too: close every hole that does not touch the face.
    k = (m > 0.5).astype("u1")
    n, lb, st, _ = cv2.connectedComponentsWithStats(((k == 0) & scalp).astype("u1"), connectivity=4)
    shut = (st[:, cv2.CC_STAT_AREA] < 3200) & (st[:, cv2.CC_STAT_TOP] + st[:, cv2.CC_STAT_HEIGHT] < 200 * K)
    shut[0] = False
    m = np.maximum(m, cv2.GaussianBlur((shut[lb] & on).astype("f4"), (0, 0), 0.8))
    # On the body only real locks count, not slivers of the figure's own outline.
    near_ab = cv2.dilate(ab.astype("u1"), disk(4)) > 0
    k = ((m > 0.5) & (near_ab & chin)).astype("u1")
    core = cv2.morphologyEx(k, cv2.MORPH_OPEN, disk(c.get("lock", 3)))
    for _ in range(6):
        core = cv2.dilate(core, disk(1)) & k
    m = np.where(near_ab & chin & ~(traced[1] if traced else np.False_), m * cv2.GaussianBlur(core.astype("f4"), (0, 0), 0.8), m)
    inner_face = (zone(cfg, "features") > 0.5) & (yy > 204)  # beside the eyes only unmistakable hair may cover skin
    if door is None:
        m = m * (1 - cv2.GaussianBlur((inner_face & ((sd < 5) | (hd > 2))).astype("f4"), (0, 0), 0.8))
    else:
        m = np.where(head & (yy > 170) & (yy < c.get("door_to", 243)) & (out_of < 14) & ~gap, 1.0, m) * (1 - cv2.GaussianBlur(door.astype("f4"), (0, 0), 0.8))
    if c.get("tips"):  # let long front locks end in a point: [x at y0, x at y1, y0, y1, half width]
        xx = np.arange(src.width)[None] / K
        tip = np.zeros(m.shape, "f4")
        for xa, xb, ya, yb, hw in c["tips"]:
            q = (yy - ya) / (yb - ya)
            keep_ = np.clip((hw * np.clip(1 - q, 0, 1) ** 0.75 - np.abs(xx - (xa + (xb - xa) * q))) * K / 2 + 0.5, 0, 1)
            tip = np.maximum(tip, np.where(q < 0, 1, keep_))
        m = np.where(near_ab & chin, m * tip, m)
    if c.get("front_to"):  # locks in front of the shoulders taper off here
        fade = np.clip((c["front_to"] - yy) / 16, 0, 1)
        m = np.where(cv2.dilate(ab.astype("u1"), disk(3)) > 0, m * fade, m)
    if c.get("sheer", 60):
        a0_, m0_ = a.copy(), m.copy()
        a, m = unmix(a, m, np.median(np.asarray(src).astype("f4")[-14:, :60].reshape(-1, 3) / 255, 0), c.get("sheer", 60), hi=c.get("sheer_hi", 26), gain=c.get("sheer_gain", 1.8))
        if traced:  # the traced lock is solid
            m = np.where(traced[1], m0_, m)
            a = np.where(traced[1][..., None], a0_, a)
    a[..., 3] = cut.clean_alpha(a[..., 3] * m)
    if c.get("tidy"):  # crumbs that hang on nothing
        n, lb, st, _ = cv2.connectedComponentsWithStats((a[..., 3] > 0.2).astype("u1"))
        good_ = np.isin(lb, [i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] > c["tidy"]]).astype("u1")
        a[..., 3] *= cv2.GaussianBlur(cv2.dilate(good_, disk(2)).astype("f4"), (0, 0), 0.8)
    # Split by depth: over the head and chest in front, everything beyond the body's outline behind.
    body = cv2.dilate(ab.astype("u1"), np.ones((3, 3), "u1")) > 0
    inner = (body | head)
    if c.get("to_back"):  # hair that falls behind her shoulders stays behind whatever she wears there
        off_ = np.asarray(poly(c["to_back"], blur=0).resize(src.size, Image.BICUBIC)) > 127
        inner = inner & ~off_
    front, back = a.copy(), a.copy()
    lead = inner | (cv2.dilate(((a[..., 3] > 0.5) & ab & chin).astype("u1"), disk(5)) > 0)  # locks stay whole where they cross the outline
    if c.get("to_back"):
        lead &= ~off_
    if traced:
        lead |= traced[1]
    front[..., 3] *= np.clip(cv2.GaussianBlur(lead.astype("f4"), (0, 0), 1.0) * 1.5, 0, 1)
    col, near = bleed(a * np.dstack([np.ones_like(yy + ab * 0.0)] * 3 + [(~inner) | (head & ~chin)]), c.get("tuck", 90 if c.get("seam") else 26))
    hair_px = a[..., 3] > 0.6
    to_hair = cv2.distanceTransform((~hair_px).astype("u1"), cv2.DIST_L2, 5)
    to_body = cv2.distanceTransform((~ab).astype("u1"), cv2.DIST_L2, 5)
    seam = bool(c.get("seam")) & ~inner & (yy > c.get("seam_from", 225)) & (yy < c.get("seam_to", 9999)) & (to_hair < (18 if c.get("rim_skin") else 11)) & (to_body < (20 if c.get("rim_skin") else 11))  # the thin gap left between painted hair and the figure
    if c.get("seam") is not False and not c.get("seam_from"):
        seam |= (to_hair < 7) & (to_body < 7) & (yy > 225) & (yy < 300) & ~hair_px & ~ab
    if c.get("no_seam"):  # outside the painted outline nothing is filled
        seam &= ~(np.asarray(poly(c["no_seam"], blur=0).resize(src.size, Image.BICUBIC)) > 127)
    skull = zone(cfg, "skull") > 0.5
    nape = zone(cfg, "nape") > 0.5
    if isinstance(c.get("nape"), list):  # hair behind the neck, kept inside this style's own outline
        nape = np.asarray(poly(c["nape"], blur=0).resize(src.size, Image.BICUBIC)) > 127
    under = (near & ab & chin & (zone(cfg, "backfill") > 0.5)) | seam | skull | (nape if c.get("nape", True) else False)
    # Behind her forearms too, wherever hair hangs on both sides: other sleeves leave that spot open.
    thick = cv2.GaussianBlur(((a[..., 3] > 0.5) & ~ab).astype("f4"), (0, 0), 13 * K) / np.maximum(cv2.GaussianBlur((~ab).astype("f4"), (0, 0), 13 * K), 1e-3)
    behind = cv2.dilate((ab & ((zone(cfg, "forearm") > 0.5) | (zone(cfg, "hand") > 0.5))).astype("u1"), disk(3)) > 0
    under |= behind & (thick > c.get("behind", 0.62)) & (to_hair < 70)
    ua = cv2.GaussianBlur(under.astype("f4"), (0, 0), 1.2)
    shade = col * c.get("shade", 0.84)
    # Temples: continue the painted locks right up to the cheek instead of a flat patch.
    y0, y1, x0, x1 = (round(v * K) for v in (170, 296, 345, 494))
    box = np.s_[y0:y1, x0:x1]
    known = (hair_px & (cut.skin_dist(a[..., :3], b["model"]) > 3) & (hd < 2.6))[box]
    crop = (a[box][..., :3] * 255).astype("u1")
    fill = cv2.inpaint(np.ascontiguousarray(crop), (~cv2.erode(known.astype("u1"), disk(2)).astype(bool)).astype("u1"), 4, cv2.INPAINT_TELEA)
    shade[box] = fill.astype("f4") / 255 * 0.96
    ba = np.where(inner, 0, a[..., 3])[..., None]
    low = np.clip((yy - 300) / 30, 0, 1)[..., None] * (ua[..., None] > 0)  # hidden hair keeps to one quiet tone instead of streaks
    tone = np.median(a[hair_px & (yy > 300) & ~ab][:, :3], 0) if (hair_px & (yy > 300) & ~ab).sum() > 5000 else None
    if tone is not None and c.get("ombre"):  # hair that changes colour on its way down: the quiet tone changes with it
        w_ = (hair_px & ~ab & (yy > 200)).astype("f4")
        row_ = cv2.GaussianBlur(np.dstack([(a[..., :3] * w_[..., None]).sum(1)[:, None], w_.sum(1)[:, None]]).astype("f4"), (1, 0), sigmaX=0.1, sigmaY=16 * K)
        tone = row_[..., :3] / np.maximum(row_[..., 3:], 1)
    if tone is not None:
        shade = shade * (1 - low) + (cv2.GaussianBlur(shade, (0, 0), 16) * 0.5 + tone * c.get("shade", 0.84) * 0.5) * low
    al = ba + ua[..., None] * (1 - ba)
    shut = cv2.morphologyEx((al[..., 0] > 0.5).astype("u1"), cv2.MORPH_CLOSE, disk(7)) > 0  # hairline between painted and hidden hair
    join = cv2.GaussianBlur((shut & (cv2.dilate(under.astype("u1"), disk(6)) > 0) & (to_body < 9) & (yy > 300)).astype("f4"), (0, 0), 0.9)[..., None]
    ua = np.maximum(ua, join[..., 0])
    al = np.maximum(ba + ua[..., None] * (1 - ba), join * (shut[..., None]))
    back[..., :3] = np.where(al > 1e-3, (a[..., :3] * ba + shade * ua[..., None] * (1 - ba)) / np.maximum(al, 1e-3), 0)
    back[..., 3] = al[..., 0]
    if c.get("see_through"):  # openings between dark locks where the backdrop still shows: [from lightness, to lightness, below y]
        l0, l1, low_y = c["see_through"]
        lb_ = cut.lab(back[..., :3])
        pale = np.clip((lb_[..., 0] - l0) / (l1 - l0), 0, 1) * np.clip((1.5 - lb_[..., 1]) / 2, 0, 1) * (yy > low_y)
        back[..., :3] = back[..., :3] * (1 - pale[..., None]) + tone * pale[..., None]
        back[..., 3] *= 1 - pale
    if door is not None:
        ink, tint_ = lashes(cfg)
        front[..., :3] = front[..., :3] * (1 - ink[..., None]) + tint_ * ink[..., None]
    # Soft contact shadow of the fringe and side locks on the face and neck.
    r = round(6 * K)
    drop = np.roll(front[..., 3], (r, round(1.5 * K)), (0, 1))
    skinny = cv2.GaussianBlur((ab & (yy < 330) & ((zone(cfg, "features") > 0.5) | b["body_skin"])).astype("f4"), (0, 0), 1.2)
    sh = cv2.GaussianBlur(drop, (0, 0), 2.4 * K) * skinny * np.clip((330 - yy) / 30, 0, 1) * 0.34
    fa = front[..., 3]
    al = fa + sh * (1 - fa)
    front[..., :3] = np.where(al[..., None] > 1e-3, (front[..., :3] * fa[..., None] + np.array([0.62, 0.36, 0.40], "f4") * (sh * (1 - fa))[..., None]) / np.maximum(al, 1e-3)[..., None], 0)
    front[..., 3] = al
    return [layer(back, f"{key}_back", Z["hair_back"]), layer(front, key, Z["hair_front"])], a


def cut_modern(cfg, key, c, layer):
    """Closed modern clothes: from the collar down the whole picture is the dress, sleeves and hands included.
    What shows below the hem (her legs, a coat's lining) goes under the shoes and melts into the figure's own legs."""
    b = base(cfg)
    src = pic(cfg, c["src"])
    a = cut.matte(src, c.get("t_lo", 4.0), holes=True)
    k = src.width / 832
    yy, xx = np.mgrid[0:src.height, 0:src.width] / k
    raw = cut.lab(np.asarray(src).astype("f4") / 255)
    flat_ = np.median(raw[:14].reshape(-1, 3), 0)
    gd = np.linalg.norm((raw - flat_) * [0.5, 1.6, 1.6], axis=-1)
    gap = (cv2.morphologyEx(((gd < c.get("gap", 7)) & (b["rgba"][..., 3] < 0.05)).astype("u1"), cv2.MORPH_OPEN, disk(1)) > 0).astype("f4")
    a[..., 3] *= 1 - cv2.GaussianBlur(gap, (0, 0), 0.7)
    y0 = c.get("collar", 300)
    a[..., 3] *= np.clip((yy - y0) / 7, 0, 1)
    shape = lambda ps: np.asarray(poly([[(x, y) for x, y in p] for p in ps], blur=0).resize(src.size, Image.BICUBIC)) > 127
    hands = shape(c["hands"]) if c.get("hands") else np.zeros(gap.shape, bool)  # below the cuffs only what the figure itself has
    own = cv2.GaussianBlur((b["rgba"][..., 3] > 0.5).astype("f4"), (0, 0), 0.8)
    a[..., 3] = np.where(hands, np.minimum(a[..., 3], own), a[..., 3])
    if c.get("drop"):
        a[..., 3] *= 1 - cv2.GaussianBlur(shape(c["drop"]).astype("f4"), (0, 0), 1.0)
    L = cut.lab(a[..., :3])
    if c.get("tint"):  # [gain r, g, b] on the pale beige cloth only
        lo, hi = c.get("tint_l", (30, 45))
        w = np.clip((L[..., 0] - lo) / (hi - lo), 0, 1) * np.clip((L[..., 2] - c.get("tint_b", 3)) / 3, 0, 1) * (cut.skin_dist(a[..., :3], b["model"]) > c.get("tint_skin", 3.0))
        w = cv2.GaussianBlur((w * ~hands * ~shape(c.get("tint_not", [[(0, 0), (1, 0), (1, 1)]]))).astype("f4"), (0, 0), 1.6)[..., None]
        a[..., :3] = np.clip(a[..., :3] * (1 - w + w * np.array(c["tint"], "f4")), 0, 1)
    art = a.copy()
    leg = cv2.GaussianBlur(shape([c["below"]]).astype("f4"), (0, 0), 0.8)
    legs = a.copy()
    skin = cut.skin_dist(cv2.GaussianBlur(a[..., :3], (0, 0), 1.0), b["model"]) < c.get("skin", 7)
    skin = cv2.dilate((skin & (b["rgba"][..., 3] > 0.3)).astype("u1"), disk(3)) > 0
    f0, f1 = c.get("fade", (720, 760))
    keep = np.where(skin | (yy > f1 + 60) & (b["rgba"][..., 3] > 0.3), np.clip((f1 - yy) / (f1 - f0), 0, 1), 1 if c.get("lining") else np.clip((f1 - yy) / (f1 - f0), 0, 1))
    legs[..., 3] = cut.clean_alpha(legs[..., 3] * keep * (cv2.dilate((leg > 0.02).astype("u1"), disk(3)) > 0))
    a[..., 3] = cut.clean_alpha(a[..., 3] * (1 - leg))
    if c.get("lining"):  # behind her legs the lining simply goes on
        back = legs.copy()
        back[..., 3] = np.where(skin, 0, legs[..., 3])
        col, near_ = bleed(back, 240)
        back[..., :3] = np.where((skin | (back[..., 3] < 0.9))[..., None], cv2.GaussianBlur(col, (0, 0), 5), back[..., :3])
        back[..., 3] = np.where((yy > np.interp(np.arange(src.width) / k, *np.array(c["below"][:6], "f4").T)[None]) & near_, 1, back[..., 3]) * (leg > 0.02) * np.clip((c["lining"] + 3 - yy) / 2, 0, 1)
        out = [layer(back, f"{key}_back", 15)]
        row = round(f1 * k)  # the render bent her legs a little, so the figure's own thighs run on up to the hem instead
        legs = np.repeat(np.median(b["rgba"][row - 2:row + 3], 0)[None], src.height, 0)
        hem = np.interp(np.arange(src.width) / k, *np.array(c["below"][:6], "f4").T)[None]
        legs[..., :3] *= 1 - 0.32 * np.exp(-np.maximum(yy - hem, 0) / 8.0)[..., None] * np.array([0.7, 1.0, 0.95], "f4")
        legs[..., 3] *= np.clip((f1 - yy) / (f1 - f0), 0, 1) * (yy > hem - 6) * (np.abs(xx - 423) < 108)
    else:
        out = []
    art[..., 3] = cut.clean_alpha(np.maximum(a[..., 3], 0 if not c.get("lining") else out and back[..., 3]))
    if c.get("lining"):
        fa = a[..., 3:]
        dark = back.copy()  # no pale ghost of her legs on the shelf picture
        dark[..., 3] = np.where(cut.lab(back[..., :3])[..., 0] > 34, 0, back[..., 3])
        art[..., :3] = cv2.GaussianBlur(bleed(dark, 9)[0], (0, 0), 4) * (1 - fa) + a[..., :3] * fa
    if c.get("bare"):  # nor her hands
        art[..., 3] *= 1 - cv2.GaussianBlur(shape(c["bare"]).astype("f4"), (0, 0), 0.8)
    art[..., 3] *= 1 - cv2.GaussianBlur((hands | (shape(make_masks.HANDS) & (cut.skin_dist(a[..., :3], b["model"]) < 5))).astype("f4"), (0, 0), 1.0)
    out.append(layer(legs, f"{key}_legs", 21))
    if c.get("bare"):  # the hand below her right cuff, so that a gripping one can replace it
        m = shape(c["bare"][:1])
        own = a.copy()
        own[..., 3] *= cv2.GaussianBlur(cv2.dilate(m.astype("u1"), disk(3)).astype("f4"), (0, 0), 0.8)
        a[..., 3] *= 1 - cv2.GaussianBlur(m.astype("f4"), (0, 0), 0.8)
        out.append(layer(own, f"{key}_hand", Z["dress"] - 1, tag="hand_l"))
    return out + [layer(a, key, Z["dress"], hides=["slip", "upperarm", "forearm", "hand"])], art


def cut_shoes(cfg, key, c, layer):
    b = base(cfg)
    img = pic(cfg, c.get("under", c["src"]))
    if c.get("box"):  # close-up detail render, set back into its place on the figure
        k = img.width / 832
        x0, y0, x1, y1 = (round(v * k) for v in c["box"])
        near = Image.open(ROOT / "out" / f"{c['src']}.png").convert("RGB").resize((x1 - x0, y1 - y0), Image.LANCZOS)
        soft = Image.new("L", near.size, 0)
        soft.paste(255, (10, 10, near.width - 10, near.height))
        img.paste(near, (x0, y0), soft.filter(ImageFilter.GaussianBlur(4)))
    a = cut.matte(img, c.get("t_lo", 4.0))
    a[..., 3] *= np.clip(zone(cfg, c.get("zone", "feet"), c.get("zone_soft", 8.0)) * 2.4, 0, 1)
    raw = cut.lab(np.asarray(img).astype("f4") / 255)  # the little shadow under the soles goes
    flat_ = np.median(raw[-14:, :60].reshape(-1, 3), 0)
    sole = (np.abs(raw[..., 1:] - flat_[1:]).max(-1) < 4.5) & (raw[..., 0] < flat_[0] + 3) & (raw[..., 0] > flat_[0] - 40) & (np.mgrid[0:a.shape[0], 0:1][0] > 1130 * a.shape[1] / 832)
    a[..., 3] *= 1 - cv2.GaussianBlur(cv2.dilate(cv2.morphologyEx(sole.astype("u1"), cv2.MORPH_OPEN, disk(1)), disk(1)).astype("f4"), (0, 0), 0.7)
    if c.get("drop"):  # a bit of lit floor left beside a toe
        a[..., 3] *= 1 - np.asarray(poly([[tuple(p) for p in q] for q in c["drop"]], blur=0).resize(img.size, Image.BICUBIC)).astype("f4") / 255
    art = a.copy()  # shown worn: the ankles melt away upwards
    art[..., 3] *= np.clip((np.mgrid[0:a.shape[0], 0:1][0] * 832 / a.shape[1] - 1047) / 26, 0, 1)
    if c.get("lean"):  # the painted calves start a little off the figure's knees: ease them over  [[x, by], ...] down to a height
        yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]].astype("f4") * 832 / a.shape[1]
        by = np.interp(xx, *np.array(c["lean"][0], "f4").T) * np.clip((c["lean"][1] - yy) / (c["lean"][1] - 846), 0, 1) ** 1.5
        a[..., :3] *= a[..., 3:]
        a = cv2.remap(a, (xx + by).astype("f4") * a.shape[1] / 832, yy * a.shape[1] / 832, cv2.INTER_LINEAR)
        a[..., :3] /= np.maximum(a[..., 3:], 1e-3)
        a = a.clip(0, 1)
    if c.get("shin"):
        a[..., 3] *= np.clip((np.mgrid[0:a.shape[0], 0:1][0] * 832 / a.shape[1] - c["shin"][0]) / c["shin"][1], 0, 1)
    return [layer(a, key, Z["shoes"], hides=["feet", "shin"] if c.get("shin") else ["feet"])], art


GAPS = [[(322, 380), (372, 380), (372, 500), (330, 650), (250, 640)], [(470, 380), (524, 380), (595, 640), (512, 650), (470, 500)]]


def thighs(cfg, k, top=606, seam=702):
    """Her legs carried on upwards under a short skirt: the plain slip covers them there, so the rows below it are stretched up along both outlines."""
    a = base(cfg)["rgba"]
    H, W = a.shape[:2]
    out = np.zeros_like(a)
    on = a[..., 3] > 0.5
    fit = []
    rows = np.arange(round(705 * k), round(742 * k))
    for lo, hi in ((300, 420), (424, 540)):
        e = []
        for y in rows:
            x = np.where(on[y, round(lo * k):round(hi * k)])[0] + round(lo * k)
            e.append((x.min(), x.max()))
        e = np.array(e, "f4")
        fit.append([np.polyfit(rows, e[:, i], 1) for i in (0, 1)])
    yy, xx = np.mgrid[0:H, 0:W].astype("f4")
    ys = (seam + 2) * k + (seam * k - yy) * 0.45
    band = (yy >= top * k) & (yy < seam * k)
    for (fl, fr), side in zip(fit, (-1, 1)):
        turn, wider = (seam * k - v * k * (1 - np.exp(-(seam * k - yy) / (v * k))) for v in (14, 27))  # the outline straightens as it goes up
        l, r, ls, rs = (np.polyval(f, v) for f, v in ((fl, turn), (fr, wider if side > 0 else turn), (fl, ys), (fr, ys)))
        sx = ls + (xx - l) / (r - l) * (rs - ls)
        p = cv2.remap(np.dstack([a[..., :3] * a[..., 3:], a[..., 3]]), sx.astype("f4"), ys.astype("f4"), cv2.INTER_LINEAR, borderValue=0)
        p *= (band & ((xx - 421.5 * k) * side > -2 * k))[..., None]
        out = p + out * (1 - p[..., 3:])
    out[..., :3] /= np.maximum(out[..., 3:], 1e-3)
    return out


def cut_laid(cfg, key, c, layer):
    """Clothes laid over the unchanged figure: whatever the painting changed is the piece, so skin, hands and feet that
    stayed as they were keep coming from the figure itself and every seam falls where both pictures are the same."""
    b = base(cfg)
    img = pic(cfg, c["src"])
    if c.get("tug"):  # painted shoulders a little lower than hers
        img = tug(img, c["tug"])
    size, k = img.size, img.width / 832
    yy, xx = np.mgrid[0:size[1], 0:size[0]].astype("f4") / k
    rgb = np.asarray(img).astype("f4") / 255
    L = cut.lab(rgb)
    first = Image.open(ROOT / "out" / f"{c.get('first', c['src'])}.png").convert("RGB")
    first = np.asarray(tug(first, c["tug"]) if c.get("tug") else first).astype("f4") / 255
    plain = np.asarray(Image.open(ROOT / "out/base/c.png").convert("RGB")).astype("f4") / 255
    d = np.linalg.norm(cut.lab(first) - cut.lab(plain), axis=-1)
    d = cv2.resize(cv2.GaussianBlur(d, (0, 0), 0.8), size, interpolation=cv2.INTER_CUBIC)
    shape = lambda ps: np.asarray(poly([[(x, y) for x, y in p] for p in ps], blur=0).resize(size, Image.BICUBIC)) > 127 if ps else np.zeros(d.shape, bool)
    new = (d > c.get("change", 5)).astype("u1")
    new = cv2.morphologyEx(cv2.morphologyEx(new, cv2.MORPH_CLOSE, disk(4)), cv2.MORPH_OPEN, disk(1))
    n, lb, st, _ = cv2.connectedComponentsWithStats(new)
    new = np.isin(lb, [i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] > c.get("speck", 400)])
    painted = cv2.resize(np.asarray(Image.open(ROOT / "masks" / f"{c.get('mask', key)}.png").convert("L")), size, interpolation=cv2.INTER_LINEAR) > 8
    gone = np.zeros(d.shape, bool)  # her own arm steps aside for a sleeve, so there the painting stands alone
    for q in c.get("hides", []):
        if q in ("upperarm", "forearm", "hand"):
            gone |= (zone(cfg, q, 0) > 0.5) & (zone(cfg, "torso") < 0.5)
    slip = cv2.dilate(b["slip"], disk(5)) > 0  # her slip always comes off, so there the painting has to stand in even where it did not change
    new = (new & painted | slip | gone | shape(c.get("add"))) & ~shape(c.get("keep"))  # keep: her own skin although the painting touched it
    w = np.clip(cv2.GaussianBlur(cv2.dilate(new.astype("u1"), disk(4)).astype("f4"), (0, 0), 2.0) * 1.6, 0, 1)
    bare_legs = None
    if c.get("short"):  # under a short skirt her own legs run on up to the hem, whatever the painter made of them
        room = shape([[(318, 600), (516, 600), (516, 760), (318, 760)]]) | (yy >= 760) & (xx > 300) & (xx < 540)
        pale = (cut.skin_dist(cv2.GaussianBlur(rgb, (0, 0), 1.0), b["model"]) < 9) & (L[..., 1] > 1) & (L[..., 2] > 0) & (L[..., 0] > 45) & room & ~shape(c.get("cloth"))
        pale = cv2.morphologyEx(cv2.morphologyEx(pale.astype("u1"), cv2.MORPH_OPEN, disk(2)), cv2.MORPH_CLOSE, disk(4))
        n, lb, st, _ = cv2.connectedComponentsWithStats(pale)
        pale = np.isin(lb, [i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] > 1500]).astype("u1")
        pale = cv2.dilate(pale, np.ones((1, 11), "u1")) > 0
        cols = np.where((pale & (yy < 694) & (yy > 604)).any(0))[0]  # the hem: where painted skin begins in every column, carried on sideways
        hem = np.interp(np.arange(size[0]), cols, np.argmax((pale & (yy > 604))[:, cols], 0).astype("f4"))
        hem = cv2.GaussianBlur(hem[None].astype("f4"), (0, 0), 1.5 * k)[0]
        below = np.clip(yy * k - hem[None] + 1, 0, 1)
        leg_ = thighs(cfg, k)
        leg_[..., 3] *= np.clip(yy * k - hem[None] + 5 * k, 0, 1)
        pale |= (yy > 701) & (b["rgba"][..., 3] > 0.5) | (below > 0.5) & (leg_[..., 3] > 0.5)
        bare_legs = pale
        w = w * (1 - cv2.GaussianBlur(pale.astype("f4"), (0, 0), 0.8))
        new &= ~pale
    a = cut.matte(img, c.get("t_lo", 4.0), holes=c.get("holes", True))
    m = a[..., 3]
    flat = np.median(rgb[:14].reshape(-1, 3), 0)
    own = b["rgba"][..., 3]
    n, lb, st, _ = cv2.connectedComponentsWithStats((m < 0.5).astype("u1"), connectivity=4)
    within = np.bincount(lb.ravel(), (own > 0.5).ravel(), n) / np.maximum(st[:, cv2.CC_STAT_AREA], 1)
    false = np.isin(lb, [i for i in range(1, n) if within[i] > 0.7])  # grey cloth in the middle of her is not a gap
    false = cv2.dilate(false.astype("u1"), disk(4)) > 0
    m, a[..., :3] = np.where(false, 1, m), np.where(false[..., None], rgb, a[..., :3])
    # the narrow gaps beside her waist are shaded, so the backdrop there is told by its hue
    F = cut.lab(flat.reshape(1, 1, 3).astype("f4"))[0, 0]
    dark = F[0] - L[..., 0]
    gd = np.hypot(*np.moveaxis(L[..., 1:] - F[1:] * np.clip(1 - dark / 90, 0.3, 1)[..., None], -1, 0))
    gap = ((gd < c.get("gap", 4)) & (dark > -5) & (dark < c.get("gap_dark", 42)) & (cv2.dilate(((own > 0.5) & ~slip & ~gone).astype("u1"), disk(1)) == 0) & shape(c.get("gaps", GAPS))).astype("u1")
    gap = cv2.morphologyEx(gap, cv2.MORPH_OPEN, disk(2))
    hollow = (cv2.dilate(gap, disk(4)) > 0) & slip  # a waist slimmer than the slip was: nothing belongs there
    m = m * (1 - cv2.GaussianBlur(cv2.dilate(gap, disk(2)).astype("f4"), (0, 0), 0.8))
    # Her shadow on the backdrop, along the outline: the same hue as the backdrop, only darker or paler.
    if c.get("tinge", 5):
        like = (gd < c.get("tinge", 5)) & (dark > -7) & (dark < c.get("gap_dark", 42)) & (cv2.dilate(((own > 0.5) & ~slip & ~gone).astype("u1"), disk(1)) == 0)
        out_ = (m < 0.1).astype("u1")
        for _ in range(round(c.get("tinge_far", 16) * k)):
            out_ = np.where(like, cv2.dilate(out_, disk(1)), out_)
        shade_ = cv2.dilate(((out_ > 0) & (m > 0.05)).astype("u1"), disk(1)).astype("f4")
        m = m * (1 - cv2.GaussianBlur(shade_, (0, 0), 0.7))
    # Fingers the painter moved: her own hand is in place, so painted skin around it goes and cloth closes behind it.
    behind = None
    if "hand" not in c.get("hides", []):
        flesh = (cut.skin_dist(cv2.GaussianBlur(rgb, (0, 0), 1.0), b["model"]) < c.get("flesh", 7)) & (L[..., 1] > 0) & (L[..., 2] > 0) & ~shape(c.get("cloth"))
        wrist = cv2.dilate(((zone(cfg, "forearm", 0) > 0.5) & gone).astype("u1"), disk(5)) > 0  # painted skin runs on a little under her hand
        arm = ((zone(cfg, "upperarm", 0) > 0.5) | (zone(cfg, "forearm", 0) > 0.5)) & (own > 0.5) & ~gone
        leg = (yy > 701) & (own > 0.5) if c.get("short") else np.zeros(d.shape, bool)
        paw = (cv2.dilate(shape(make_masks.HANDS).astype("u1"), disk(6)) > 0) & ~wrist
        ring = ((cv2.dilate(arm.astype("u1"), disk(round(6 * k))) > 0) | (cv2.dilate(leg.astype("u1"), disk(round(15 * k))) > 0)) & (own < 0.5) & ~paw & ~wrist
        hers = paw & (own > 0.5)
        stray = hers | ((paw | ring) & flesh & (m > 0.05))
        stray |= (cv2.dilate(stray.astype("u1"), disk(2)) > 0) & (paw | ring) & (own < 0.5)
        mend = shape(c.get("mend")) & (own < 0.5) & (cut.skin_dist(rgb, b["model"]) < 14)
        mend = (cv2.dilate(mend.astype("u1"), disk(3)) > 0) & (own < 0.5) | (close_ := shape(c.get("close_up")) & ((own < 0.5) | (b["slip"] > 0) & (leg_[..., 3] < 0.5 if c.get("short") else False)))  # close_up: whatever the painting shows there
        stray |= mend
        if bare_legs is not None:
            stray |= (cv2.dilate(bare_legs.astype("u1"), disk(3)) > 0) & (own < 0.5) & (leg_[..., 3] < 0.5) & (yy * k > hem[None] + 2 * k)
        bare = (own > 0.5) & ~new
        cloth = (m > 0.5) & ~stray & ~(cv2.dilate(bare.astype("u1"), disk(2)) > 0)
        r = round(c.get("close", 11) * k)
        shut = cv2.morphologyEx(np.pad(cloth.astype("u1"), r), cv2.MORPH_CLOSE, disk(r))[r:-r, r:-r] > 0
        shut |= (cv2.dilate(cloth.astype("u1"), disk(round(c.get("run", 10) * k))) > 0) & stray & ~hers  # cloth that ran up to a painted arm runs up to hers
        shut |= mend
        shut = cv2.morphologyEx(((shut & (stray | bare)) | cloth).astype("u1"), cv2.MORPH_OPEN, disk(3)) > 0
        shut |= close_
        col, near = bleed(np.dstack([a[..., :3], (cv2.erode(cloth.astype("u1"), disk(2)) > 0).astype("f4")]), 40)
        patch = shut & (near | close_) & stray
        a[..., :3] = np.where(patch[..., None], col, a[..., :3])
        m = np.where(patch, 1, np.where(stray & ~hers | (paw & ~hers & ~shut), 0, m))
        w = np.where(patch & ~hers, 1, np.where(hers, 0, w))
        under = patch & hers & (xx < 421)
        if under.sum() > 400:  # the skirt behind her open hand, for when a closed one takes its place
            under = cv2.dilate(under.astype("u1"), disk(2)).astype("f4")
            behind = layer(np.dstack([cv2.GaussianBlur(col, (0, 0), 4), cv2.GaussianBlur(under, (0, 0), 1.2)]), f"{key}_fill", Z["dress"] + 1, tag="fill")
        if c.get("behind_hand"):  # the same, outlined by hand where the skirt is feathers, leaves or bows
            wide, _ = bleed(np.dstack([a[..., :3], (cv2.erode(cloth.astype("u1"), disk(4)) > 0).astype("f4")]), 150)
            behind = layer(np.dstack([cv2.GaussianBlur(wide, (0, 0), 4), cv2.GaussianBlur(shape(c["behind_hand"]).astype("f4"), (0, 0), 1.2)]), f"{key}_fill", Z["dress"] + 1, tag="fill")
    if c.get("even", 1.1):  # calm the ragged outline
        m = np.where(cv2.dilate((m < 0.5).astype("u1"), disk(3)) > 0, np.clip((cv2.GaussianBlur(m, (0, 0), c.get("even", 1.1)) - 0.5) * 1.7 + 0.5, 0, 1), m)
    if c.get("sheer"):  # figure units over which thin cloth lets the backdrop through
        inner = np.where((own > 0.5) & ~new, 0, m)
        a, m2 = unmix(a, inner, flat, c["sheer"] * k, c.get("sheer_hi", 30.0), c.get("sheer_gain", 1.0))
        m = np.where(shape(c.get("solid")), m, np.minimum(m, np.maximum(m2, (inner < 0.5) * m)))
    m = m * (1 - cv2.GaussianBlur(shape(c.get("drop")).astype("f4"), (0, 0), 0.9))
    if c.get("rim"):  # dark cloth keeps its own colour right up to the edge
        inside = cv2.distanceTransform((m > 0.5).astype("u1"), cv2.DIST_L2, 5)
        col, near = bleed(np.dstack([a[..., :3], ((inside > c["rim"]) & (own < 0.5)).astype("f4")]), c["rim"] * 3)
        mix = np.clip((c["rim"] + 1 - inside) / 2, 0, 1) * near * (own < 0.5)
        a[..., :3] = a[..., :3] * (1 - mix[..., None]) + col * mix[..., None]
    al = cut.clean_alpha(m) * w
    # Where the painting is slimmer than the figure her own outline would show: let the cloth run on to cover it.
    hides = list(c.get("hides", []))
    leak = new & (own > 0.4) & (m < 0.9) & ~gone & ~shape(c.get("drop")) & ~hollow
    if leak.any():
        col, near = bleed(np.dstack([a[..., :3], (al > 0.98).astype("f4")]), c.get("reach", 26))
        fill = cv2.GaussianBlur((leak & near).astype("f4"), (0, 0), 0.8)
        a[..., :3] = np.where((al > 0.98)[..., None], a[..., :3], a[..., :3] * al[..., None] + col * (1 - al[..., None]))
        al = np.maximum(al, np.where(own > 0.4, 1, own) * fill)
    n, lb, st, _ = cv2.connectedComponentsWithStats((al > 0.04).astype("u1"))  # specks between painted fingers, unseen only while her own open hand lies there
    near = cv2.dilate(shape(make_masks.HANDS).astype("u1"), disk(6)) > 0
    specks = [i for i in np.unique(lb[near]) if i and st[i, cv2.CC_STAT_AREA] < 4500]
    al = np.where(cv2.dilate(np.isin(lb, specks).astype("u1"), disk(2)) > 0, 0, al) if specks else al
    beyond = None
    if c.get("behind_legs"):  # a bow or train that ends at her legs goes on behind them
        wide, _ = bleed(np.dstack([a[..., :3], (cv2.erode((al > 0.98).astype("u1"), disk(4)) > 0) & (own < 0.5)]).astype("f4"), 260)
        beyond = layer(np.dstack([cv2.GaussianBlur(wide, (0, 0), 6) * c.get("behind_shade", 0.86), cv2.GaussianBlur(shape(c["behind_legs"]).astype("f4"), (0, 0), 1.0)]), f"{key}_back", 15)
    plain_al = al
    if bare_legs is not None:
        r = round(9 * k)
        dim = cv2.GaussianBlur(np.vstack([np.zeros((r, size[0]), "f4"), al[:-r]]), (0, 0), 3.5 * k)[..., None] * 0.42  # the skirt's shadow on them
        leg_[..., :3] *= 1 - dim * np.array([0.42, 0.62, 0.60], "f4")
        k_ = (leg_[..., 3] * (1 - al))[..., None]
        o_ = al[..., None] + k_
        a[..., :3] = np.where(o_ > 1e-3, (a[..., :3] * al[..., None] + leg_[..., :3] * k_) / np.maximum(o_, 1e-3), 0)
        al = o_[..., 0]
    out = a.copy()
    out[..., 3] = al
    art = out.copy()  # shelf picture: the cloth without bare arms, legs and neck
    art[..., 3] = plain_al
    skin = cut.skin_dist(cv2.GaussianBlur(rgb, (0, 0), 1.0), b["model"]) < c.get("skin", 4.0)
    kept = cv2.erode((b["body_skin"] & (own > 0.5) & (d < 3)).astype("u1"), disk(2))  # white cloth looks like skin, so only what borders on her own skin counts
    n, lb, st, _ = cv2.connectedComponentsWithStats(kept)
    kept = np.isin(lb, [i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] > 1500]).astype("u1")
    by = cv2.distanceTransform((kept == 0).astype("u1"), cv2.DIST_L2, 5) < c.get("beside", 9) * k
    skin = cv2.morphologyEx((skin & (own > 0.4) & (by | shape(c.get("bare"))) & ~shape(c.get("cloth"))).astype("u1"), cv2.MORPH_OPEN, disk(2))
    n, lb, st, _ = cv2.connectedComponentsWithStats(skin)
    skin = np.isin(lb, [i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] > 500])
    skin = cv2.dilate(skin.astype("u1"), disk(2)) > 0
    skin |= shape(make_masks.HANDS) & (own > 0.3) & (cut.skin_dist(rgb, b["model"]) < 9)
    art[..., 3] *= 1 - cv2.GaussianBlur(skin.astype("f4"), (0, 0), 0.9)
    art[..., 3] = cut.clean_alpha(art[..., 3])
    core = cv2.morphologyEx((art[..., 3] > 0.5).astype("u1"), cv2.MORPH_OPEN, disk(c.get("thin", 5)))  # stray outlines of her legs
    n, lb, st, _ = cv2.connectedComponentsWithStats(core)
    core = np.isin(lb, [i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] > 1500]).astype("u1")
    art[..., 3] *= cv2.GaussianBlur(cv2.dilate(core, disk(c.get("thin", 5) + 8)).astype("f4"), (0, 0), 1.0)
    if c.get("cloth"):  # cloth so pale that it was taken for her own skin
        w_ = cv2.GaussianBlur((shape(c["cloth"]) & (own > 0.5) & (art[..., 3] < 0.98)).astype("f4"), (0, 0), 0.8)
        art[..., :3] = np.where((art[..., 3] < 0.98)[..., None] & (w_ > 0)[..., None], rgb, art[..., :3])
        art[..., 3] = np.maximum(art[..., 3], w_)
    for q, tone in c.get("lining", []):  # the inside of the gown seen through an open neckline
        w_ = (cv2.GaussianBlur(shape([q]).astype("f4"), (0, 0), 1.0) * (1 - art[..., 3]))[..., None]
        o_ = art[..., 3:] + w_
        art = np.dstack([np.where(o_ > 1e-3, (art[..., :3] * art[..., 3:] + np.array(tone, "f4") / 255 * w_) / np.maximum(o_, 1e-3), 0), o_])
    art[..., 3] *= 1 - shape(c.get("shelf_drop"))
    n, lb, st, _ = cv2.connectedComponentsWithStats((art[..., 3] > 0.35).astype("u1"))  # no loose scraps on the shelf
    if n > 2:
        big = [i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] > c.get("scrap", 0.14) * st[1:, cv2.CC_STAT_AREA].max()]
        art[..., 3] *= cv2.GaussianBlur(cv2.dilate(np.isin(lb, big).astype("u1"), disk(3)).astype("f4"), (0, 0), 0.8)
    more = []
    for i, d in enumerate(c.get("with", [])):  # sheer parts drawn with code: fins, a floating shawl
        e = np.asarray(Image.open(ROOT / "out" / f"{d['src']}.png").convert("RGBA")).astype("f4") / 255
        more.append(layer(e, f"{key}_{d['as']}", d["z"]))
        top, low = (e, art) if d["z"] > Z["dress"] else (art, e)
        o = top[..., 3:] + low[..., 3:] * (1 - top[..., 3:])
        art = np.dstack([np.where(o > 1e-4, (top[..., :3] * top[..., 3:] + low[..., :3] * low[..., 3:] * (1 - top[..., 3:])) / np.maximum(o, 1e-4), 0), o])
    if c.get("open_hand"):  # her painted open hand on its own, so that a closed one can take its place; the sleeve goes on behind it
        w_ = cv2.GaussianBlur(shape(c["open_hand"]).astype("f4"), (0, 0), 0.7)
        paw_ = np.dstack([out[..., :3], out[..., 3] * w_])
        near_ = cv2.dilate((w_ > 0.02).astype("u1"), disk(4)) > 0
        inside_ = cv2.erode((shape(c["sleeve"]) & (out[..., 3] > 0.98)).astype("u1"), disk(6)) > 0
        col, near = bleed(np.dstack([out[..., :3], (inside_ & (cv2.dilate(near_.astype("u1"), disk(5)) == 0)).astype("f4")]), 90)
        behind_ = cv2.GaussianBlur(shape(c["sleeve"]).astype("f4"), (0, 0), 0.8)
        out = np.dstack([np.where(near_[..., None], cv2.GaussianBlur(col, (0, 0), 3), out[..., :3]), np.where(near_, behind_, out[..., 3])])
        more.insert(0, layer(paw_, f"{key}_hand", Z["dress"], tag="open"))
    return [layer(out, key, Z["dress"], hides=["slip"] + hides)] + ([behind] if behind else []) + ([beyond] if beyond else []) + more, art
