"""Retouch assets/mascot_blue.png and render the OpenRive layers.

usage: imgvenv/bin/python -I make_layers_mascot_blue.py <mascot dir>
Writes <mascot dir>/openrive/layers-mascot_blue/. Coordinates are measured on
mascot_blue.png (934x1556) and live in mascot_blue.config.json.
"""
import json, os, sys
import cv2
import numpy as np

root = sys.argv[1]
cfg = json.load(open(os.path.join(root, "openrive/scripts/mascot_blue.config.json")))
out = os.path.join(root, "openrive/layers-mascot_blue")
os.makedirs(out, exist_ok=True)
src = cv2.imread(os.path.join(root, "assets/mascot_blue.png"), -1)
H, W = src.shape[:2]
img = src[..., :3].astype(np.float32)
alpha = src[..., 3].astype(np.float32) / 255
rng = np.random.default_rng(5)
S = 4
K, MID = cfg["K"], cfg["mid"]


def gauss(a, s):
    return cv2.GaussianBlur(a, (0, 0), s)


def poly(pts):
    m = np.zeros((H * S, W * S), np.uint8)
    cv2.fillPoly(m, [np.round(np.array(pts, float) * S).astype(np.int32)], 255, cv2.LINE_AA)
    return cv2.resize(m, (W, H), interpolation=cv2.INTER_AREA).astype(np.float32) / 255


def rect(x0, y0, x1, y1):
    m = np.zeros((H, W), np.uint8)
    m[y0:y1, x0:x1] = 1
    return m


def circle(cx, cy, r):
    m = np.zeros((H, W), np.uint8)
    cv2.circle(m, (cx, cy), r, 1, -1)
    return m


def lum(a):
    return cv2.cvtColor(np.clip(a, 0, 255).astype(np.uint8), cv2.COLOR_BGR2GRAY).astype(np.float32)


# black palette shared by hair, brows and eyes (BGR)
SHADOW, MAIN, LIGHT = np.array((12, 10, 10.)), np.array((34, 30, 29.)), np.array((92, 86, 84.))


def to_black(a, mask):
    """Remap the luminance under mask onto the black palette, keeping the sculpting."""
    L = lum(a)
    lo, mid, hi = np.percentile(L[mask > 0.5], (4, 55, 99))
    pos = [lo, mid, hi]
    cols = np.stack([SHADOW, MAIN, LIGHT])
    return np.stack([np.interp(L, pos, cols[:, i]) for i in range(3)], -1).astype(np.float32)


# ---------- brows: take the sculpted originals before the strip is removed ----------
bx0, by0, bx1, by1 = cfg["strip"]
dark = ((lum(img) < 105) & (rect(bx0, by0, bx1, by1) > 0)).astype(np.uint8)
dark = cv2.morphologyEx(dark, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
n, lab, st, _ = cv2.connectedComponentsWithStats(dark)
brow = np.isin(lab, 1 + np.argsort(st[1:, 4])[-2:]).astype(np.uint8)
brow = cv2.morphologyEx(brow, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)))
a = np.clip((gauss(brow.astype(np.float32), 1.6) - 0.5) * 2.4 + 0.5, 0, 1)
# the right brow mirrors the left one about the line between the eyes
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
left = a * (xx < MID)
mx = (2 * MID - xx).astype(np.float32)
a = np.maximum(left, cv2.remap(left, mx, yy, cv2.INTER_LINEAR))
col = to_black(img, left)
col = np.where((xx >= MID)[..., None], cv2.remap(col, mx, yy, cv2.INTER_LINEAR), col)
shadow = gauss(np.roll(np.roll(a, 4, 0), 1, 1), 3) * 0.35 * (1 - a)
ba = a + shadow
brows = np.dstack([(col * a[..., None] + np.array((60, 95, 135.)) * shadow[..., None]) / np.maximum(ba, 1e-6)[..., None],
                   ba * 255])

# ---------- skin surfaces: forehead strip, pale patch with clip art, baked eyes ----------
nose = poly(cfg["nose"])
grain = gauss(rng.normal(0, 1.1, (H, W)).astype(np.float32), 0.8)[..., None]


def surface(dst, mask, avoid, ring=36, order=3, feather=3.0):
    """Replace mask with a polynomial surface fitted to the clean skin around it."""
    around = cv2.dilate(mask, np.ones((ring, ring), np.uint8)) & (1 - mask) & (1 - avoid) & (alpha > 0.99)
    ry, rx = np.where(around)
    ty, tx = np.where(cv2.dilate(mask, np.ones((15, 15), np.uint8)))
    cx, cy, s = rx.mean(), ry.mean(), max(np.ptp(rx), np.ptp(ry)) / 2

    def basis(x, y):
        u, v = (x - cx) / s, (y - cy) / s
        return np.stack([u ** i * v ** j for i in range(order + 1) for j in range(order + 1 - i)], 1)

    A, b = basis(rx, ry), dst[ry, rx]
    keep = np.ones(len(ry), bool)
    for _ in range(5):
        coef = np.linalg.lstsq(A[keep], b[keep], rcond=None)[0]
        err = np.abs(A @ coef - b).sum(1)
        keep = err < max(9, np.percentile(err, 80))
    fill = dst.copy()
    fill[ty, tx] = basis(tx, ty) @ coef
    # seamless edges: spread the boundary mismatch smoothly across the hole (membrane fill)
    base = dst.copy()
    base[ty, tx] = basis(tx, ty) @ coef
    hole = cv2.dilate(mask, np.ones((9, 9), np.uint8)) > 0
    clean = (~hole) & (avoid == 0) & (alpha > 0.99)
    px, py = np.arange(W), np.arange(H)
    X_, Y_ = np.meshgrid(px, py)
    poly_all = dst.copy()
    y0, y1, x0, x1 = max(ty.min() - 20, 0), ty.max() + 20, max(tx.min() - 20, 0), tx.max() + 20
    sub = (slice(y0, y1), slice(x0, x1))
    poly_all[sub] = (basis(X_[sub].ravel(), Y_[sub].ravel()) @ coef).reshape(poly_all[sub].shape)
    res = gauss(dst - poly_all, 1.5)[sub]
    known = clean[sub] & (np.abs(res).max(2) < 22)
    r_ = np.where(known[..., None], res, 0).astype(np.float32)
    have = known.astype(np.float32)
    for sigma in (48, 24, 12, 6, 3, 1.5):
        for _ in range(12):
            num, den = gauss(r_ * have[..., None], sigma), gauss(have, sigma)
            est = num / np.maximum(den, 1e-6)[..., None]
            r_ = np.where(known[..., None], res, est).astype(np.float32)
            have = np.where(known, 1.0, np.minimum(den * 4, 1.0)).astype(np.float32)
    fill = poly_all.copy()
    fill[sub] += r_
    w = np.clip(gauss(hole.astype(np.float32), feather), 0, 1)[..., None]
    return dst * (1 - w) + (fill + grain) * w


eyes = np.zeros((H, W), np.uint8)
for e in cfg["eyes"].values():
    eyes |= circle(e["x"], e["y"], e["r"] + 26)
hairish = cv2.dilate(((lum(img) < 110) & (alpha > 0.5)).astype(np.uint8), np.ones((5, 5), np.uint8))
remnants = rect(150, 390, 168, 428)  # brow hairs sticking out of the strip
strip = cv2.dilate(rect(bx0, by0, bx1, by1) | remnants, np.ones((5, 5), np.uint8)) & (alpha > 0.99)
img = surface(img, strip.astype(np.uint8), eyes | (hairish & (1 - strip)), ring=44)
for e in cfg["eyes"].values():
    img = surface(img, circle(e["x"], e["y"], e["r"] + 24), eyes, ring=30, order=2, feather=2.0)

patch = (poly(cfg["patch"]) > 0.5).astype(np.uint8) | rect(*cfg["nose_square"])
keep_nose = (nose > 0.5).astype(np.uint8)
original = img.copy()
img = surface(img, patch & (1 - keep_nose), keep_nose | eyes, ring=40)
under = np.zeros((H, W), np.float32)
ux, uy = cfg["nose_base"]
cv2.ellipse(under, (ux, uy), (25, 6), 0, 0, 360, 1.0, -1, cv2.LINE_AA)
under = gauss(under, 3.5)[..., None] * (1 - nose[..., None]) * 0.3
img = img * (1 - under) + np.array((70, 105, 150.)) * under
soft_nose = gauss(nose, 0.9)[..., None]
img = img * (1 - soft_nose) + original * soft_nose

# ---------- pasted patches on the lower fist and sleeve ----------
skin_hole = rect(*cfg["fist_patch"])
hand = np.clip((gauss(poly(cfg["fist_outline"]), 6) - 0.5) * 8 + 0.5, 0, 1)  # round the corners
skin = ((alpha > 0.99) & (hand > 0.99) & (lum(img) > 130)).astype(np.uint8)
ring = cv2.dilate(skin_hole, np.ones((25, 25), np.uint8)) & (1 - cv2.dilate(skin_hole, np.ones((3, 3), np.uint8)))
filled = surface(img, skin_hole, 1 - (skin & ring), ring=25, order=2, feather=2.0)
img = np.where((hand > 0)[..., None], filled, img)
crease = np.zeros((H, W), np.float32)
cv2.polylines(crease, [np.array(cfg["fist_crease"])], False, 1.0, 3, cv2.LINE_AA)
crease = gauss(crease, 1.3)[..., None] * 0.55
img = img * (1 - crease) + np.array((70, 108, 160.)) * crease
box = rect(cfg["fist_patch"][0], cfg["fist_patch"][1], cfg["fist_patch"][2] + 8, cfg["fist_patch"][3])
alpha = np.where(box > 0, hand, alpha)
sx0, sy0, sx1, sy1 = cfg["sleeve_spot"]
img = cv2.inpaint(np.clip(img, 0, 255).astype(np.uint8), rect(sx0, sy0, sx1, sy1), 4, cv2.INPAINT_TELEA).astype(np.float32)

# ---------- hair: brown to black ----------
hsv = cv2.cvtColor(np.clip(img, 0, 255).astype(np.uint8), cv2.COLOR_BGR2HSV)
b, g, r = img[..., 0], img[..., 1], img[..., 2]
cand = ((lum(img) < 96) & (r - b < 62) & (alpha > 0.02) & (yy < cfg["hair_bottom"])).astype(np.uint8)
cand &= 1 - (poly(cfg["face"]) > 0.5).astype(np.uint8)
n, lab, st, _ = cv2.connectedComponentsWithStats(cand)
hair = np.isin(lab, 1 + np.where(st[1:, 4] > 400)[0]).astype(np.uint8)
hair = cv2.morphologyEx(hair, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
# pale specular flecks inside the hair are hair too (ears stay: they are warm and bright)
closed = cv2.morphologyEx(hair, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (23, 23)))
ear = ((r - b > 62) & (lum(img) > 135)).astype(np.uint8)
face_in = (poly(cfg["face"]) > 0.5).astype(np.uint8)
black = to_black(img, hair.astype(np.float32))
flecks = closed & (1 - hair) & (1 - ear) & (1 - face_in) & (alpha > 0.02).astype(np.uint8)
soft = gauss(flecks.astype(np.float32), 2.5)[..., None]  # mute the glare, without blocky edges
black = (black * (1 - 0.45 * soft) + MAIN * 0.45 * soft).astype(np.float32)
hair = hair | flecks
w = gauss(hair.astype(np.float32), 0.8)[..., None]
img = img * (1 - w) + black * w

# pull the cut-out edge in by one pixel to drop the pale fringe
alpha = np.minimum(alpha, gauss(cv2.erode(alpha, np.ones((3, 3), np.uint8)), 0.6))
body = np.dstack([np.clip(img, 0, 255), alpha * 255])


def save(name, rgba):
    rgba = np.clip(rgba + 0.5, 0, 255).astype(np.uint8)
    rgba[rgba[..., 3] == 0] = 0
    cv2.imwrite(os.path.join(out, name), rgba)


save("body.png", body)
save("brows.png", brows)

# ---------- mouth: cut from the original art, so outline and position match it exactly ----------
x0, y0, x1, y1 = cfg["mouth_box"]
orig = src[..., :3].astype(np.float32)
ol, roi = lum(orig), rect(x0, y0, x1, y1) > 0
ob, og, orr = orig[..., 0], orig[..., 1], orig[..., 2]
ink = (roi & ((ol < 120) | ((orr - og > 90) & (orr > 150)))).astype(np.uint8)  # outline and tongue
n, lab, st, _ = cv2.connectedComponentsWithStats(ink)
ink = np.isin(lab, 1 + np.where(st[1:, 4] > 80)[0]).astype(np.uint8)
core = np.zeros_like(ink)  # fill what the outline encloses (teeth)
cv2.drawContours(core, cv2.findContours(ink, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], -1, 1, -1)
rim = cv2.dilate(core, np.ones((3, 3), np.uint8)) & (1 - core)
inner = core & (1 - cv2.erode(core, np.ones((3, 3), np.uint8)))
tan = float(np.median(ol[cv2.dilate(core, np.ones((9, 9), np.uint8)) - cv2.dilate(core, np.ones((5, 5), np.uint8)) > 0]))
matte = np.clip((tan - ol) / (tan - 12), 0, 1)  # anti-aliased edge of the black line on the tan patch
m_a = np.where(core > 0, 1.0, 0.0).astype(np.float32)
m_a = np.where((inner > 0) | (rim > 0), matte, m_a).astype(np.float32)
m_c = np.where((((inner > 0) | (rim > 0)) & (matte < 0.999))[..., None], 0.0, orig).astype(np.float32)
mouth = np.dstack([m_c * m_a[..., None], m_a])  # premultiplied
px_, py_ = np.array(cfg["mouth_top"], np.float32).T  # lower edge of the upper lip
top = np.interp(np.arange(W), px_, py_).astype(np.float32)[None, :]
LINE = 8  # width of the black outline in the source art


def squash(k, F=4, pad=24):
    """Jaw raised: squash everything below the upper lip, redraw the line at full width (4x supersampled)."""
    bx0, by0, bx1, by1 = x0 - pad, y0 - pad, x1 + pad, y1 + pad
    size = ((bx1 - bx0) * F, (by1 - by0) * F)
    m = cv2.resize(mouth[by0:by1, bx0:bx1].astype(np.float32), size, interpolation=cv2.INTER_CUBIC)
    m[..., 3] = m[..., 3].clip(0, 1)
    m[..., :3] = m[..., :3].clip(0, 255 * m[..., 3:])
    X, Y = np.meshgrid(np.arange(size[0], dtype=np.float32), np.arange(size[1], dtype=np.float32))
    xs = bx0 + (X[0] + 0.5) / F - 0.5
    curve = np.interp(xs, px_, py_).astype(np.float32)[None, :]
    curve = cv2.GaussianBlur(curve, (0, 0), 14 * F, borderType=cv2.BORDER_REPLICATE)  # no corners at the vertices
    t = (curve - by0) * F
    warped = cv2.remap(m, X, np.where(Y > t, t + (Y - t) / k, Y).astype(np.float32), cv2.INTER_LINEAR)
    smooth = np.clip((gauss(warped[..., 3], 2.2 * F) - 0.5) * 3 * F + 0.5, 0, 1)
    disc = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * LINE * F + 1,) * 2)
    inside = gauss(cv2.erode((smooth > 0.5).astype(np.uint8), disc).astype(np.float32), 0.5 * F)[..., None]
    colour = warped[..., :3] / np.maximum(warped[..., 3:], 1e-6)
    lined = np.dstack([colour * inside * smooth[..., None], smooth]).astype(np.float32)
    keep = np.clip((t + 2 * F - Y) / (4 * F) + 0.5, 0, 1)[..., None]  # upper lip and corner hook stay original
    res = m * keep + lined * (1 - keep)
    full = np.zeros((H, W, 4), np.float32)
    full[by0:by1, bx0:bx1] = cv2.resize(res.astype(np.float32), (bx1 - bx0, by1 - by0), interpolation=cv2.INTER_AREA)
    return full


for name, k in (("rest", 0.22), ("half", 0.6), ("open", 1.0)):
    f = mouth.copy() if k == 1 else squash(k)  # open is the source art, untouched
    f = np.dstack([f[..., :3] / np.maximum(f[..., 3:], 1e-6), f[..., 3] * 255])
    save("mouth_%s.png" % name, f)
ys_, xs_ = np.where(m_a > 0.5)
print("mouth bbox source", xs_.min(), ys_.min(), xs_.max(), ys_.max())


# ---------- eye parts ----------
def crop_disc(e, r):
    """Skin circle cut from the retouched body, so closed eyes match exactly."""
    pad = 2
    d = 2 * (r + pad)
    x0, y0 = e["x"] - r - pad, e["y"] - r - pad
    X, Y = np.meshgrid(np.arange(d) + 0.5 - d / 2, np.arange(d) + 0.5 - d / 2)
    a = np.clip(r - np.hypot(X, Y) + 0.5, 0, 1)
    return np.dstack([img[y0:y0 + d, x0:x0 + d], a * 255])


def ramp(t, cols):
    return np.stack([np.interp(t, (0, 0.4, 1), [c[i] for c in cols]) for i in range(3)], -1)


for s, e in cfg["eyes"].items():
    save("cover_%s.png" % s, crop_disc(e, e["r"] + 5))
    save("lid_%s.png" % s, crop_disc(e, cfg["lid_r"]))
    r = e["r"]
    d = 2 * r + 4
    X, Y = np.meshgrid((np.arange(d * S) + 0.5) / S - d / 2, (np.arange(d * S) + 0.5) / S - d / 2)
    a = (np.hypot(X, Y) <= r).astype(np.float32)
    col = ramp(np.clip(np.hypot(X + 28 * K, Y + 36 * K) / (120 * K), 0, 1), [LIGHT, MAIN, SHADOW])
    disc = cv2.resize(np.dstack([col * a[..., None], a * 255]).astype(np.float32), (d, d), interpolation=cv2.INTER_AREA)
    disc[..., :3] /= np.maximum(disc[..., 3:] / 255, 1e-6)
    save("disc_%s.png" % s, disc)

gw, gh = 70, 58
X, Y = np.meshgrid((np.arange(gw * S) + 0.5) / S - gw / 2, (np.arange(gh * S) + 0.5) / S - gh / 2)
a = (((X / (22 * K)) ** 2 + (Y / (15 * K)) ** 2) <= 1).astype(np.float32)
a = cv2.resize(gauss(a, 5 * K * S) * 0xb8, (gw, gh), interpolation=cv2.INTER_AREA)
for s in cfg["eyes"]:
    save("glint_%s.png" % s, np.dstack([np.full((gh, gw, 3), 255.0), a]))

lw, lh = 150, 84
p = np.array([(-78, 8), (-40, 48), (40, 48), (78, 8)], np.float32) * K
t = np.linspace(0, 1, 400)[:, None]
pts = ((1 - t) ** 3) * p[0] + 3 * ((1 - t) ** 2) * t * p[1] + 3 * (1 - t) * t * t * p[2] + t ** 3 * p[3]
line = np.zeros((lh * S, lw * S), np.uint8)
cv2.polylines(line, [((pts + (lw / 2, lh / 2)) * S).astype(np.int32)], False, 255, int(11 * K * S))
line = cv2.resize(line, (lw, lh), interpolation=cv2.INTER_AREA).astype(np.float32)
for s in cfg["eyes"]:
    save("lidline_%s.png" % s, np.dstack([np.full((lh, lw, 3), (24, 35, 58), np.float32), line]))

# ---------- size check and previews ----------
for name, pts_ in (("thumbs-up hand", cfg["thumb_outline"]), ("other hand", cfg["fist_outline"])):
    mask = poly(pts_) > 0.5
    ys, _ = np.where(mask)
    print(f"{name}: area {int(mask.sum())} top {ys.min()} centre-y {int(ys.mean())}")
for name in ("rest", "open"):
    comp = body[..., :3].copy()
    for layer in (brows, cv2.imread(os.path.join(out, "mouth_%s.png" % name), -1).astype(np.float32)):
        k = layer[..., 3:] / 255
        comp = comp * (1 - k) + layer[..., :3] * k
    k = body[..., 3:] / 255
    cv2.imwrite(os.path.join(out, "preview_%s.png" % name), (comp * k + 255 * (1 - k)).astype(np.uint8))
