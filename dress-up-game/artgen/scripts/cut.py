"""Separate a worn garment (or hair) from a render of the same figure, as clean RGBA."""
import cv2
import numpy as np
from PIL import Image

BG = np.array([150, 146, 158], "f4")


def rgba(path, size=None):
    im = Image.open(path).convert("RGBA")
    if size and im.size != size:
        a = np.asarray(im).astype("f4") / 255
        a[..., :3] *= a[..., 3:]  # resize premultiplied so edges do not pick up hidden colour
        p = cv2.resize(a, size, interpolation=cv2.INTER_CUBIC if size[0] > im.width else cv2.INTER_AREA).clip(0, 1)
        p[..., :3] = np.where(p[..., 3:] > 1e-3, p[..., :3] / np.maximum(p[..., 3:], 1e-3), 0)
        return p.clip(0, 1)
    return np.asarray(im).astype("f4") / 255


def lab(rgb):
    return cv2.cvtColor(rgb.astype("f4"), cv2.COLOR_RGB2LAB)


def refined(hi_rgb_path, lo_rgba_path, size):
    """Detail-refined colour (rendered over flat BG) with the native alpha of the first render."""
    hi = np.asarray(Image.open(hi_rgb_path).convert("RGB").resize(size, Image.LANCZOS)).astype("f4") / 255
    lo = rgba(lo_rgba_path, size)
    a = clean_alpha(lo[..., 3])
    un = (hi - (1 - a[..., None]) * BG / 255) / np.maximum(a[..., None], 0.25)
    k = np.clip((a[..., None] - 0.35) / 0.5, 0, 1)  # thin or sheer edges keep the original, uncontaminated colour
    return np.dstack([(un * k + lo[..., :3] * (1 - k)).clip(0, 1), a])


def clean_alpha(a):
    a = np.clip((a - 0.04) / 0.92, 0, 1)
    n, lb, st, _ = cv2.connectedComponentsWithStats((a > 0.15).astype("u1"), connectivity=8)
    keep = np.zeros(n, bool)
    keep[1:] = st[1:, cv2.CC_STAT_AREA] > max(60, a.size * 2e-5)
    near = cv2.dilate(keep[lb].astype("u1"), np.ones((5, 5), "u1"))
    return a * near


def skin_model(base, skin_mask):
    px = lab(base[..., :3])[skin_mask]
    return px.mean(0), np.linalg.inv(np.cov(px.T) + np.eye(3) * 6)


def skin_dist(rgb, model):
    d = lab(rgb) - model[0]
    return np.sqrt(np.einsum("...i,ij,...j->...", d, model[1], d))


def grab(rgb, fg, bg, maybe_fg, iters=4):
    """GrabCut with explicit certain/likely regions; returns a soft 0..1 mask."""
    m = np.full(rgb.shape[:2], cv2.GC_PR_BGD, "u1")
    m[maybe_fg] = cv2.GC_PR_FGD
    m[bg] = cv2.GC_BGD
    m[fg] = cv2.GC_FGD
    if (m == cv2.GC_FGD).any() and (m == cv2.GC_BGD).any():
        b, f = np.zeros((1, 65)), np.zeros((1, 65))
        cv2.grabCut((rgb[..., ::-1] * 255).astype("u1"), m, None, b, f, iters, cv2.GC_INIT_WITH_MASK)
    k = np.isin(m, (cv2.GC_FGD, cv2.GC_PR_FGD)).astype("u1")
    k = cv2.morphologyEx(k, cv2.MORPH_OPEN, np.ones((3, 3), "u1"))
    k = cv2.morphologyEx(k, cv2.MORPH_CLOSE, np.ones((5, 5), "u1"))
    n, lb, st, _ = cv2.connectedComponentsWithStats(k)
    small = np.zeros(n, bool)
    small[1:] = st[1:, cv2.CC_STAT_AREA] < 90
    k[small[lb]] = 0
    n, lb, st, _ = cv2.connectedComponentsWithStats(1 - k)  # fill pinholes
    hole = np.zeros(n, bool)
    hole[1:] = st[1:, cv2.CC_STAT_AREA] < 120
    k[hole[lb]] = 1
    return cv2.GaussianBlur(k.astype("f4"), (0, 0), 0.8)


def save_layer(arr, path, pad=2):
    """Crop to content and write PNG; returns placement on the canvas."""
    a = (arr[..., 3] * 255).round()
    ys, xs = np.where(a > 3)
    H, W = a.shape
    y0, y1, x0, x1 = max(ys.min() - pad, 0), min(ys.max() + pad + 1, H), max(xs.min() - pad, 0), min(xs.max() + pad + 1, W)
    out = (arr[y0:y1, x0:x1].clip(0, 1) * 255).round().astype("u1")
    out[out[..., 3] == 0] = 0
    Image.fromarray(out, "RGBA").save(path, compress_level=7)
    return dict(x=int(x0), y=int(y0), w=int(x1 - x0), h=int(y1 - y0))


def matte(img, t_lo=5.0, t_hi=13.0, holes=True):
    """Alpha for a figure on a flat (slightly vignetted) backdrop, with colour decontamination at the edges."""
    rgb = np.asarray(img.convert("RGB")).astype("f4") / 255
    H, W = rgb.shape[:2]
    L = lab(rgb)
    yy, xx = np.mgrid[0:H, 0:W].astype("f4")
    X = np.stack([np.ones_like(xx), xx / W, yy / H, (xx / W) ** 2, (yy / H) ** 2, xx * yy / W / H], -1)
    border = np.zeros((H, W), bool)
    b = max(8, W // 40)
    border[:b] = border[-b:] = border[:, :b] = border[:, -b:] = True

    def fit(sel, arr):
        c, *_ = np.linalg.lstsq(X[sel], arr[sel], rcond=None)
        return X @ c
    sel = border.copy()
    for _ in range(3):  # drop anything that crosses the border, then refit including the flood-filled backdrop
        bg = fit(sel, L)
        d = np.linalg.norm(L - bg, axis=-1)
        near = (d < t_lo * 1.4).astype("u1")
        n, lb = cv2.connectedComponents(near, connectivity=4)
        touch = np.unique(lb[border & (near > 0)])
        sel = np.isin(lb, touch[touch > 0])
    outside = sel
    if holes:  # enclosed gaps (between arm and waist, between locks) that match the backdrop exactly and are flat
        gx = np.abs(cv2.Sobel(L[..., 0], cv2.CV_32F, 1, 0)) + np.abs(cv2.Sobel(L[..., 0], cv2.CV_32F, 0, 1))
        n, lb, st, _ = cv2.connectedComponentsWithStats((d < t_lo).astype("u1"), connectivity=4)
        dm, gm = (np.bincount(lb.ravel(), v.ravel(), n) / np.maximum(st[:, cv2.CC_STAT_AREA], 1) for v in (d, gx))
        ok = (st[:, cv2.CC_STAT_AREA] > 40) & (dm < min(t_lo * 0.55, 2.4)) & (gm < 14)
        ok[0] = False
        outside = outside | ok[lb]
    bg_rgb = np.stack([fit(outside, rgb[..., k]) for k in range(3)], -1)
    dist_in = cv2.distanceTransform((~outside).astype("u1"), cv2.DIST_L2, 5)
    a = np.where(outside, 0, 1).astype("f4")
    band = (dist_in > 0) & (dist_in <= 3.5)
    # Reference foreground colour: the most backdrop-unlike pixel close by, on the inside.
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
    dmax = cv2.dilate(np.where(outside, 0, d).astype("f4"), k)
    a[band] = np.clip((d[band] - t_lo * 0.6) / np.maximum(np.minimum(dmax[band], 45) - t_lo * 0.6, t_hi - t_lo * 0.6), 0, 1)
    a = np.where(dist_in > 2.2, np.maximum(a, 0.92), a)
    a[dist_in > 3.5] = 1
    a = clean_alpha(a)
    fg = np.where(a[..., None] > 0.02, (rgb - (1 - a[..., None]) * bg_rgb) / np.maximum(a[..., None], 0.3), rgb).clip(0, 1)
    return np.dstack([np.where(a[..., None] < 1, fg, rgb), a])
