"""Retouch a copy of mascot2.jpg. Usage: python -I retouch.py <assets_dir> <out_dir>
Outputs: base_nohand.png, base.png, brows.png, mouth.png, preview.png (all 1176x1800)."""
import sys
import cv2
import numpy as np

assets, out = sys.argv[1], sys.argv[2]
src = cv2.imread(assets + "/mascot2.jpg").astype(np.float32)
m1 = cv2.imread(assets + "/mascot1.jpg")
H, W = src.shape[:2]
rng = np.random.default_rng(7)
img = src.copy()
S = 4  # supersampling for drawn shapes


def grain(h, w, amp):
    g = rng.normal(0, amp, (h, w)).astype(np.float32)
    return cv2.GaussianBlur(g, (0, 0), 0.7)[..., None]


def blend(dst, fill, mask, feather):
    a = cv2.GaussianBlur(mask.astype(np.float32), (0, 0), feather)[..., None]
    return dst * (1 - a) + fill * a


def interp_rows(dst, mask, left_of, right_of, smooth=4):
    """Fill mask row by row, interpolating between samples left and right of it."""
    fill = dst.copy()
    ys = np.where(mask.any(1))[0]
    lo, hi = [], []
    spans = []
    for y in ys:
        xs = np.where(mask[y])[0]
        x0, x1 = xs[0], xs[-1]
        spans.append((y, x0, x1))
        lo.append(np.median(src_ref[y, x0 - left_of[1]:x0 - left_of[0]], axis=0))
        hi.append(np.median(src_ref[y, x1 + right_of[0]:x1 + right_of[1]], axis=0))
    lo = cv2.GaussianBlur(np.array(lo, np.float32)[:, None], (1, 0), sigmaX=0.1, sigmaY=smooth)[:, 0]
    hi = cv2.GaussianBlur(np.array(hi, np.float32)[:, None], (1, 0), sigmaX=0.1, sigmaY=smooth)[:, 0]
    for i, (y, x0, x1) in enumerate(spans):
        t = np.linspace(0, 1, x1 - x0 + 1, dtype=np.float32)[:, None]
        fill[y, x0:x1 + 1] = lo[i] * (1 - t) + hi[i] * t
    return fill


def rect(x0, y0, x1, y1):
    m = np.zeros((H, W), np.uint8)
    m[y0:y1, x0:x1] = 1
    return m


def bezier(points, n=80):
    """Closed path from a list of cubic segments [(p0,p1,p2,p3), ...]."""
    res = []
    for p0, p1, p2, p3 in points:
        t = np.linspace(0, 1, n)[:, None]
        res.append((1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * np.array(p1)
                   + 3 * (1 - t) * t ** 2 * np.array(p2) + t ** 3 * np.array(p3))
    return np.concatenate(res)


def cubic(*segs):
    return bezier([tuple(np.array(p, float) for p in s) for s in segs])


def fill_ss(pts, x0, y0, w, h):
    m = np.zeros((h * S, w * S), np.uint8)
    cv2.fillPoly(m, [np.round((pts - [x0, y0]) * S).astype(np.int32)], 255, cv2.LINE_AA)
    return cv2.resize(m, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32) / 255


def over(rgba, color, alpha):
    """Source-over onto a float BGRA layer (colour 0-255, alpha 0-1)."""
    a = alpha[..., None]
    oa = a + rgba[..., 3:] * (1 - a)
    rgb = (np.array(color, np.float32) * a + rgba[..., :3] * rgba[..., 3:] * (1 - a)) / np.maximum(oa, 1e-6)
    rgba[..., :3], rgba[..., 3:] = rgb, oa


def shift(a, dx, dy):
    return cv2.warpAffine(a, np.float32([[1, 0, dx], [0, 1, dy]]), (a.shape[1], a.shape[0]))


def gauss(a, s):
    return cv2.GaussianBlur(a, (0, 0), s)


# ---------- 1. forehead: remove the pasted photo strip ----------
x0, x1, y0, y1 = 222, 964, 389, 546
top = gauss(np.median(src[378:388, x0:x1], axis=0)[None], 9)[0]
bot = gauss(np.median(src[546:552, x0:x1], axis=0)[None], 9)[0]
t = np.linspace(0, 1, y1 - y0, dtype=np.float32)[:, None, None]
fill = img.copy()
fill[y0:y1, x0:x1] = top[None] * (1 - t) + bot[None] * t + grain(y1 - y0, x1 - x0, 1.6)
img = blend(img, fill, rect(x0, y0, x1, y1), 1.2)

src_u8 = np.clip(img, 0, 255).astype(np.uint8)
grey = cv2.cvtColor(src_u8, cv2.COLOR_BGR2GRAY)
tails = (rect(172, 446, 232, 546) | rect(954, 446, 994, 550))
local = cv2.medianBlur(grey, 61)
tails &= ((np.abs(grey.astype(np.int16) - local) > 7).astype(np.uint8))
tails = cv2.dilate(tails, np.ones((13, 13), np.uint8))
img = cv2.inpaint(src_u8, tails, 6, cv2.INPAINT_TELEA).astype(np.float32)
img = blend(img, cv2.GaussianBlur(img, (0, 0), 11) + grain(H, W, 1.5), rect(958, 462, 992, 545), 5.0)

# ---------- 2. lower face: remove the pale blob and clip-art mouth ----------
def surface_fill(dst, mask, nose, ring=34, order=3):
    """Fill mask with a polynomial skin surface fitted to the clean ring around it."""
    around = cv2.dilate(mask, np.ones((ring, ring), np.uint8)) & (1 - mask) & (1 - nose)
    yy, xx = np.where(around)
    ty, tx = np.where(mask)

    def basis(x, y):
        u, v = (x - W / 2) / 300.0, (y - 850) / 120.0
        return np.stack([u ** i * v ** j for i in range(order + 1) for j in range(order + 1 - i)], 1)

    A, b = basis(xx, yy), dst[yy, xx]
    keep = np.ones(len(yy), bool)
    for _ in range(4):
        coef = np.linalg.lstsq(A[keep], b[keep], rcond=None)[0]
        err = np.abs(A @ coef - b).sum(1)
        keep = err < max(12, np.percentile(err, 85))
    fill = dst.copy()
    fill[ty, tx] = basis(tx, ty) @ coef
    return fill + grain(H, W, 1.5)


nose = np.zeros((H, W), np.uint8)
cv2.fillPoly(nose, [np.array([(573, 652), (608, 764), (590, 772), (539, 774), (543, 742)])], 1)
mask = np.zeros((H, W), np.uint8)
cv2.fillPoly(mask, [np.array([(300, 830), (330, 790), (400, 772), (425, 722), (545, 722), (552, 752),
                              (540, 778), (602, 776), (640, 758), (740, 766), (835, 776), (858, 850),
                              (850, 920), (790, 950), (600, 958), (420, 952), (330, 920)])], 1)
mask &= 1 - nose
img = blend(img, surface_fill(img, mask, nose), mask, 3.0)
img = np.where(cv2.GaussianBlur(nose.astype(np.float32), (0, 0), 0.8)[..., None] > 0.5, src, img)
under = np.zeros((H, W), np.float32)
cv2.ellipse(under, (573, 776), (30, 7), 0, 0, 360, 1.0, -1, cv2.LINE_AA)
under = cv2.GaussianBlur(under, (0, 0), 4)[..., None] * (1 - nose[..., None]) * 0.3
img = img * (1 - under) + np.array((70, 105, 150), np.float32) * under

# ---------- 3. shirt: placket, collar notch, buttons ----------
src_ref = img.copy()
mask = rect(490, 1122, 630, 1386)
mask[1186:1310, 608:] = 0  # keep the chest pocket edge
fill = interp_rows(img, mask, (3, 12), (3, 12), smooth=3) + grain(H, W, 1.8)
img = blend(img, fill, mask, 4.0)
bg_colour = np.median(src[1100:1140, 40:140].reshape(-1, 3), axis=0)
bites = (np.abs(img - bg_colour).sum(2) < 70).astype(np.uint8) & rect(478, 1140, 640, 1378)
bites = cv2.dilate(bites, np.ones((7, 7), np.uint8))
img = cv2.inpaint(np.clip(img, 0, 255).astype(np.uint8), bites, 5, cv2.INPAINT_TELEA).astype(np.float32)
# collar opening: shirt-coloured backing, then a shadowed neck V
src_ref = img.copy()
mask = rect(504, 1096, 610, 1126)
bg_colour = np.median(src[1100:1140, 40:140].reshape(-1, 3), axis=0)
notch = (np.abs(src - bg_colour).sum(2) < 45).astype(np.uint8) & rect(490, 1085, 630, 1135)
notch = cv2.dilate(notch, np.ones((5, 5), np.uint8))
shirt_col = np.median(img[1135:1150, 520:600].reshape(-1, 3), axis=0)
img = blend(img, np.broadcast_to(shirt_col * 0.9, img.shape) + grain(H, W, 1.8), notch, 1.0)
v = cubic(((530, 1096), (548, 1090), (578, 1090), (594, 1097)),
          ((594, 1097), (584, 1108), (572, 1120), (562, 1128)),
          ((562, 1128), (553, 1119), (540, 1107), (530, 1096)))
a = fill_ss(v, 0, 0, W, H)
neck = np.zeros((H, W, 3), np.float32) + (46, 68, 104)
neck *= (0.45 + 0.4 * np.clip((np.arange(H) - 1092) / 55, 0, 1))[:, None, None]
img = img * (1 - a[..., None]) + neck * a[..., None]

layer = np.zeros((H, W, 4), np.float32)
for x in (541, 584):  # placket edges: soft groove plus highlight
    line = np.zeros((H, W), np.float32)
    cv2.line(line, (x + 1, 1150), (x - 1, 1378), 1.0, 3, cv2.LINE_AA)
    over(layer, (105, 92, 80), gauss(line, 1.6) * 0.55)
    over(layer, (245, 238, 230), gauss(shift(line, 3, 0), 1.4) * 0.45)
for cy in (1166, 1221, 1276, 1331):
    def disc(cx, cy_, r):
        m = np.zeros((H * 1, W * 1), np.float32)
        cv2.circle(m, (int(cx * 16), int(cy_ * 16)), int(r * 16), 1.0, -1, cv2.LINE_AA, 4)
        return m
    d = disc(562, cy, 9)
    over(layer, (80, 68, 58), gauss(disc(564, cy + 3, 9.5), 2.5) * 0.45)
    over(layer, (222, 218, 210), d)
    over(layer, (250, 249, 245), gauss(disc(559.5, cy - 3, 4), 1.6) * d * 0.9)
    for dx in (-2.6, 2.6):
        over(layer, (125, 115, 105), disc(562 + dx, cy, 1.5) * 0.8)
img = img * (1 - layer[..., 3:]) + layer[..., :3] * layer[..., 3:]

# ---------- 4. belt: rebuild under the brown rectangle, add buckle ----------
src_ref = img.copy()
mask = rect(482, 1383, 650, 1456)
fill = interp_rows(img, mask, (3, 14), (3, 14), smooth=1.2) + grain(H, W, 1.6)
img = blend(img, fill, mask, 4.0)


def rrect(cx, cy, w, h, r):
    m = np.zeros((H, W), np.uint8)
    cv2.rectangle(m, (cx - w // 2 + r, cy - h // 2), (cx + w // 2 - r, cy + h // 2), 255, -1)
    cv2.rectangle(m, (cx - w // 2, cy - h // 2 + r), (cx + w // 2, cy + h // 2 - r), 255, -1)
    for sx in (-1, 1):
        for sy in (-1, 1):
            cv2.circle(m, (cx + sx * (w // 2 - r), cy + sy * (h // 2 - r)), r, 255, -1, cv2.LINE_AA)
    return m.astype(np.float32) / 255


layer = np.zeros((H, W, 4), np.float32)
outer, inner = rrect(563, 1400, 50, 32, 8), rrect(563, 1400, 30, 16, 4)
ring = gauss(np.clip(outer - inner, 0, 1), 0.6)
over(layer, (10, 18, 30), gauss(shift(outer, 2, 4), 3) * 0.5)
over(layer, (92, 150, 188), ring)
over(layer, (190, 232, 250), gauss(np.clip(ring - shift(ring, 0, 4), 0, 1), 1) * 0.9)
over(layer, (40, 82, 120), gauss(np.clip(ring - shift(ring, 0, -4), 0, 1), 1) * 0.8)
prong = np.zeros((H, W), np.float32)
cv2.line(prong, (549, 1400), (572, 1400), 1.0, 5, cv2.LINE_AA)
over(layer, (120, 180, 215), prong)
fly = np.zeros((H, W), np.float32)
cv2.line(fly, (564, 1424), (563, 1486), 1.0, 3, cv2.LINE_AA)
over(layer, (12, 22, 40), gauss(fly, 1.3) * 0.5)
img = img * (1 - layer[..., 3:]) + layer[..., :3] * layer[..., 3:]
soft = cv2.GaussianBlur(img, (0, 0), 6) + grain(H, W, 1.6)
img = blend(img, soft, rect(478, 1428, 655, 1464), 3.0)
base_nohand = np.clip(img, 0, 255).astype(np.uint8)

# ---------- 5. thumbs-up hand (from mascot1) on the viewer-right arm ----------
poly3 = np.array([(455, 82), (503, 97), (512, 185), (548, 232), (626, 362), (612, 452), (548, 562),
                  (455, 658), (372, 702), (292, 690), (232, 622), (212, 522), (224, 420), (250, 338),
                  (272, 290), (332, 238), (392, 140)], float)
pts = poly3 / 3 + [640, 740]
hx0, hy0, hw, hh = 690, 750, 180, 250
patch = m1[hy0:hy0 + hh, hx0:hx0 + hw]
alpha = fill_ss(pts, hx0, hy0, hw, hh)
alpha = np.clip((cv2.GaussianBlur(alpha, (0, 0), 3.5) - 0.62) * 5 + 0.5, 0, 1).astype(np.float32)
# match skin tone to the figurine's own hand (LAB mean)
ref = src[1440:1490, 800:850].astype(np.uint8)
lab_ref = cv2.cvtColor(ref, cv2.COLOR_BGR2LAB).reshape(-1, 3).astype(np.float32).mean(0)
lab = cv2.cvtColor(patch, cv2.COLOR_BGR2LAB).astype(np.float32)
lab += (lab_ref - lab[alpha > 0.9].mean(0)) * 0.7
patch = cv2.cvtColor(np.clip(lab, 0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR)
scale = 1.08
size = (int(hw * scale), int(hh * scale))
patch = cv2.resize(patch, size, interpolation=cv2.INTER_CUBIC).astype(np.float32)
alpha = cv2.resize(alpha, size)

# erase the old hanging hand (plain background behind it)
old = np.zeros((H, W), np.uint8)
cv2.fillPoly(old, [np.array([(790, 1374), (868, 1362), (892, 1392), (908, 1440), (904, 1500),
                             (872, 1548), (820, 1550), (796, 1520), (792, 1480), (738, 1478),
                             (736, 1446), (756, 1412)])], 1)
bg = np.zeros_like(img)
src_ref = src
left = np.median(src[:, 1100:1140], axis=1)
bg[:] = gauss(left[:, None].astype(np.float32), 12)[:H]
bg += grain(H, W, 1.2)
img = blend(img, bg, old, 1.5)

# place the fist: wrist (lower-left of the patch) tucks under the cuff
px, py = 748, 1232
canvas = np.zeros((H, W, 3), np.float32)
ca = np.zeros((H, W), np.float32)
canvas[py:py + size[1], px:px + size[0]] = patch
ca[py:py + size[1], px:px + size[0]] = alpha
shadow = gauss(shift(ca, 3, 7), 7) * 0.22
img = img * (1 - shadow[..., None])
img = img * (1 - ca[..., None]) + canvas * ca[..., None]
base = np.clip(img, 0, 255).astype(np.uint8)

# ---------- 6. brows: whole original outline (body + tails), smooth vinyl ----------
bx0, bx1, by0, by1 = 229, 958, 395, 540  # inside the pasted photo strip
L = cv2.cvtColor(src[by0:by1, bx0:bx1].astype(np.uint8), cv2.COLOR_BGR2GRAY).astype(np.float32)
skin = cv2.morphologyEx(L, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (101, 101)),
                        borderType=cv2.BORDER_REFLECT)
skin = gauss(skin, 14)
xs = np.arange(bx0, bx1, dtype=np.float32)
haze = np.clip((xs - 820) / 60, 0, 1)  # right tip was photographed under a pale blue glare
matte = (skin - L) / np.maximum(skin, 1) > 0.33 - 0.12 * haze
matte[:5] = matte[-5:] = False
ell = lambda n: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (n, n))
body = np.zeros((H, W), np.uint8)
body[by0:by1, bx0:bx1] = matte
body = cv2.morphologyEx(body, cv2.MORPH_CLOSE, ell(13))
body = cv2.morphologyEx(body, cv2.MORPH_OPEN, ell(9))
n, lab, stats, _ = cv2.connectedComponentsWithStats(body)
body = np.isin(lab, 1 + np.argsort(stats[1:, 4])[-2:]).astype(np.uint8)  # the two brows
# the tails that reach past the photo strip are part of the same brows
dark = (cv2.cvtColor(src.astype(np.uint8), cv2.COLOR_BGR2GRAY) < 125).astype(np.uint8)
for box, side in ((rect(172, 446, 229, 546), 0), (rect(959, 462, 994, 550), 1)):
    tail = cv2.morphologyEx(dark & box, cv2.MORPH_OPEN, ell(3))
    n, lab, stats, _ = cv2.connectedComponentsWithStats(tail)
    tail = (lab == 1 + np.argmax(stats[1:, 4])).astype(np.uint8)
    half = rect(0, 0, W // 2, H) if side == 0 else rect(W // 2, 0, W, H)
    end = body & half & (rect(0, 0, 278, H) if side == 0 else rect(912, 0, W, H))
    joined = np.zeros((H, W), np.uint8)
    cv2.fillConvexPoly(joined, cv2.convexHull(cv2.findNonZero(tail | (end & (
        rect(0, 0, 250, H) if side == 0 else rect(938, 0, W, H))))), 1)
    # bridge only above the tail's underside, so its downward hook stays
    yy, xx = np.where(tail)
    if side == 0:
        hook = np.array([(176, 470), (262, 430), (262, 490), (226, 494), (205, 515), (190, 546), (174, 546)])
    else:
        hook = np.array([(994, 480), (920, 430), (920, 495), (950, 500), (968, 520), (980, 552), (994, 552)])
    keep = np.zeros((H, W), np.uint8)
    cv2.fillPoly(keep, [hook], 1)
    body |= tail | (joined & keep)
# smooth away the hair-level bumps, keep the overall shape (tail tips get a lighter pass)
body = cv2.morphologyEx(body, cv2.MORPH_CLOSE, ell(19))
ends = (rect(0, 0, 236, H) | rect(952, 0, W, H)).astype(np.float32)
ends = gauss(ends, 5)
# the sparse inner ends fall under the darkness threshold: extend them to where the hairs stop
for tip, x_end, y_end in ((462, 492, 498), (694, 662, 503)):
    near = body & rect(tip - 22, 440, tip + 22, 545)
    pts = np.concatenate([np.argwhere(near)[:, ::-1], [(x_end, y_end - 7), (x_end, y_end + 7)]]).astype(np.int32)
    cv2.fillConvexPoly(body, cv2.convexHull(pts), 1)

# turn each brow outline into one clean sculpted curve: smooth along the contour
def smooth_contour(c, sigma):
    k = int(3 * sigma)
    g = np.exp(-0.5 * (np.arange(-k, k + 1) / sigma) ** 2)
    g /= g.sum()
    return np.stack([np.convolve(np.pad(c[:, d], k, mode="wrap"), g, "valid") for d in (0, 1)], 1)


a = np.zeros((H, W), np.float32)
for c in cv2.findContours(body, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0]:
    c = c[:, 0].astype(float)
    broad, fine = smooth_contour(c, 17), smooth_contour(c, 6)
    w = np.clip((np.abs(fine[:, 0] - W / 2) - 342) / 26, 0, 1)[:, None]  # keep tail tips and hooks
    a = np.maximum(a, fill_ss(broad * (1 - w) + fine * w, 0, 0, W, H))

# the right brow is the mirror image of the left one (axis: midline between the eyes)
left = a * (np.arange(W) < 580)
a = np.maximum(left, cv2.remap(left, 1160 - np.mgrid[0:H, 0:W][1].astype(np.float32),
                               np.mgrid[0:H, 0:W][0].astype(np.float32), cv2.INTER_LINEAR))

# same material as the sculpted hair: rounded bevel, soft key light from upper left
dist = cv2.distanceTransform((a > 0.5).astype(np.uint8), cv2.DIST_L2, 5)
R = 17.0
t = np.clip(dist / R, 0, 1)
z = gauss((np.sqrt(np.clip(1 - (1 - t) ** 2, 0, 1)) * R).astype(np.float32), 3.0)
nx = -cv2.Sobel(z, cv2.CV_32F, 1, 0, ksize=3) / 8
ny = -cv2.Sobel(z, cv2.CV_32F, 0, 1, ksize=3) / 8
normal = np.stack([nx, ny, np.ones_like(z)], -1)
normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
light = np.array((-0.35, -0.75, 0.56)); light /= np.linalg.norm(light)
half_v = light + (0, 0, 1); half_v /= np.linalg.norm(half_v)
diffuse = np.clip(normal @ light, 0, 1).astype(np.float32)[..., None]
spec = (np.clip(normal @ half_v, 0, 1) ** 24).astype(np.float32)[..., None]
hair = np.median(src[250:262, 990:1030].reshape(-1, 3), axis=0)
hair = np.clip(hair, (22, 28, 46), (40, 50, 76))
col = hair * (0.45 + 0.95 * diffuse) + spec * np.array((48, 56, 68), np.float32)
col = col + grain(H, W, 1.4)
brows = np.zeros((H, W, 4), np.float32)
over(brows, (50, 78, 120), gauss(shift(a, 2, 6), 4) * 0.45 * (1 - a))  # contact shadow
oa = a[..., None] + brows[..., 3:] * (1 - a[..., None])
brows[..., :3] = (col * a[..., None] + brows[..., :3] * brows[..., 3:] * (1 - a[..., None])) / np.maximum(oa, 1e-6)
brows[..., 3:] = oa

# ---------- 7. mouth: same smile, figurine shading, separate layer ----------
mouth = np.zeros((H, W, 4), np.float32)
open_ = cubic(((512, 852), (546, 866), (624, 850), (676, 816)),
              ((676, 816), (676, 872), (634, 916), (584, 915)),
              ((584, 915), (545, 914), (514, 886), (512, 852)))
a = fill_ss(open_, 0, 0, W, H)
over(mouth, (60, 92, 140), gauss(a, 5) * 0.5)  # recessed rim in the vinyl
over(mouth, (30, 30, 84), a)
over(mouth, (10, 10, 40), gauss(np.clip(a - shift(a, 0, 14), 0, 1), 6) * a * 0.8)
teeth = cubic(((500, 846), (546, 866), (624, 850), (690, 806)),
              ((690, 806), (684, 836), (672, 850), (662, 856)),
              ((662, 856), (622, 884), (558, 888), (522, 874)),
              ((522, 874), (512, 866), (502, 856), (500, 846)))
th = fill_ss(teeth, 0, 0, W, H) * a
over(mouth, (226, 236, 242), th)
over(mouth, (150, 170, 196), gauss(np.clip(a - shift(a, 0, 9), 0, 1), 4) * th * 0.7)
over(mouth, (170, 188, 208), gauss(np.clip(th - shift(th, 0, -8), 0, 1), 3) * th * 0.6)
tongue = cubic(((546, 908), (556, 884), (612, 870), (652, 880)),
               ((652, 880), (636, 906), (610, 918), (584, 916)),
               ((584, 916), (568, 916), (554, 914), (546, 908)))
tg = gauss(fill_ss(tongue, 0, 0, W, H), 1.2) * a
over(mouth, (86, 88, 192), tg)
over(mouth, (140, 150, 226), gauss(np.clip(tg - shift(tg, 0, 8), 0, 1), 3) * tg * 0.7)
lower = np.clip(gauss(shift(a, 0, 7), 2.5) - gauss(a, 1), 0, 1)
ramp = np.clip((np.arange(H) - 872) / 30, 0, 1).astype(np.float32)[:, None]
over(mouth, (178, 212, 240), lower * ramp * 0.75)  # lower-lip highlight
crease = np.zeros((H, W), np.float32)
cv2.ellipse(crease, (676, 816), (13, 13), 0, -75, 40, 1.0, 4, cv2.LINE_AA)
over(mouth, (62, 96, 146), gauss(crease, 1.5) * 0.8)


def save_layer(name, l):
    rgba = l.copy()
    rgba[..., 3] *= 255
    rgba[rgba[..., 3] < 1] = 0  # keeps the PNG small
    cv2.imwrite(f"{out}/{name}", np.clip(rgba, 0, 255).astype(np.uint8))


prev = base.astype(np.float32)
for l in (brows, mouth):
    prev = prev * (1 - l[..., 3:]) + l[..., :3] * l[..., 3:]
cv2.imwrite(out + "/base_nohand.png", base_nohand)
cv2.imwrite(out + "/base.png", base)
cv2.imwrite(out + "/base.jpg", base, [cv2.IMWRITE_JPEG_QUALITY, 93])
save_layer("brows.png", brows)
save_layer("mouth.png", mouth)
cv2.imwrite(out + "/preview.png", np.clip(prev, 0, 255).astype(np.uint8))
