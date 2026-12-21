"""Second pass on top of retouch.py. Usage: python -I compose.py <assets_dir> <retouch_out_dir> <out_dir>
Outputs: body.png (cut-out character, transparent background, raised thumbs-up arm),
mouth_rest.png / mouth_half.png / mouth_open.png (own vector-drawn frames), preview_*.png."""
import sys
import cv2
import numpy as np

assets, prev, out = sys.argv[1:4]
src = cv2.imread(assets + "/mascot2.jpg").astype(np.float32)
m1 = cv2.imread(assets + "/mascot1.jpg")
img = cv2.imread(prev + "/base_nohand.png").astype(np.float32)
H, W = img.shape[:2]
S = 4
rng = np.random.default_rng(11)


def gauss(a, s):
    return cv2.GaussianBlur(a, (0, 0), s)


def fill_ss(pts):
    m = np.zeros((H * S, W * S), np.uint8)
    cv2.fillPoly(m, [np.round(np.array(pts, float) * S).astype(np.int32)], 255, cv2.LINE_AA)
    return cv2.resize(m, (W, H), interpolation=cv2.INTER_AREA).astype(np.float32) / 255


def spline(pts, n=24):
    p = np.array(pts, float)
    t = np.linspace(0, 1, n, endpoint=False)[:, None]
    seg = []
    for i in range(len(p)):
        a0, a1, a2, a3 = p[i - 1], p[i], p[(i + 1) % len(p)], p[(i + 2) % len(p)]
        seg.append(0.5 * (2 * a1 + (a2 - a0) * t + (2 * a0 - 5 * a1 + 4 * a2 - a3) * t ** 2
                          + (3 * a1 - a0 - 3 * a2 + a3) * t ** 3))
    return np.concatenate(seg)


def largest(mask):
    n, lab, st, _ = cv2.connectedComponentsWithStats(mask.astype(np.uint8))
    return (lab == 1 + np.argmax(st[1:, 4])).astype(np.uint8)


# ---------- smooth the skin between nose and mouth ----------
nose = spline([(573, 657), (586, 700), (603, 760), (598, 769), (573, 772), (547, 769), (542, 761), (559, 702)])
nose_a = fill_ss(nose)
region = np.zeros((H, W), np.uint8)
cv2.ellipse(region, (576, 815), (150, 95), 0, 0, 360, 1, -1)
cv2.ellipse(region, (576, 735), (62, 62), 0, 0, 360, 1, -1)
around = cv2.dilate(region, np.ones((40, 40), np.uint8)) & (1 - region)
yy, xx = np.where(around)
ty, tx = np.where(region)


def basis(x, y):
    u, v = (x - 576) / 150.0, (y - 800) / 100.0
    return np.stack([u ** i * v ** j for i in range(4) for j in range(4 - i)], 1)


coef = np.linalg.lstsq(basis(xx, yy), img[yy, xx], rcond=None)[0]
fill = img.copy()
fill[ty, tx] = basis(tx, ty) @ coef
fill += gauss(rng.normal(0, 1.0, (H, W)).astype(np.float32), 0.8)[..., None]
w = gauss(region.astype(np.float32), 7)[..., None]
orig_nose = img.copy()
img = img * (1 - w) + fill * w
shade = np.clip(gauss(np.roll(nose_a, 6, axis=0), 6) - nose_a, 0, 1)[..., None] * 0.35
img = img * (1 - shade) + np.array((80, 118, 165), np.float32) * shade
img = img * (1 - nose_a[..., None]) + orig_nose * nose_a[..., None]

# ---------- cut out: only background connected to the border is removed ----------
left = np.median(src[:, 4:60], axis=1)
right = np.median(src[:, W - 60:W - 4], axis=1)
left, right = gauss(left[:, None].astype(np.float32), 9)[:, 0], gauss(right[:, None].astype(np.float32), 9)[:, 0]
t = np.linspace(0, 1, W, dtype=np.float32)[None, :, None]
bg = left[:, None] * (1 - t) + right[:, None] * t
diff = np.abs(gauss(img, 0.8) - bg).max(2)
candidate = (diff < 11).astype(np.uint8)
n, lab = cv2.connectedComponents(candidate, connectivity=4)
border = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
outside = np.isin(lab, border[border > 0])
# enclosed pockets of background (between the legs, arm and torso)
for i in range(1, n):
    comp = lab == i
    if i not in border and comp.sum() > 250 and np.where(comp)[0].min() > 1100 and diff[comp].mean() < 6:
        outside |= comp
fg = largest(~outside)
fg = cv2.morphologyEx(fg, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))

# drop the hanging right arm entirely (it is replaced below)
# smooth the ragged fingertips of the pointing hand
box = (slice(1340, 1450), slice(285, 470))
fg[box] = cv2.morphologyEx(fg[box], cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11)))
arm_old = fill_ss([(703, 1098), (726, 1180), (724, 1262), (708, 1284), (707, 1340), (716, 1390), (720, 1430),
                   (742, 1585), (960, 1585), (960, 1100)])
alpha = np.clip(gauss(fg.astype(np.float32), 0.9) * 2.4 - 1.25, 0, 1) * (1 - arm_old)  # pulled 1px inwards
# decontaminate: pull edge colours from inside the figure
core = cv2.erode((alpha > 0.95).astype(np.uint8), np.ones((5, 5), np.uint8)).astype(np.float32)
inner = cv2.blur(img * core[..., None], (9, 9)) / np.maximum(cv2.blur(core, (9, 9)), 1e-4)[..., None]
have = cv2.blur(core, (9, 9)) > 0.02
edge = (core == 0) & have & (alpha > 0)
mix = np.where(edge[..., None], 0.85, 0.0).astype(np.float32)
img = img * (1 - mix) + inner * mix

# ---------- raised thumbs-up arm (sleeve, cuff and hand from mascot1, sleeve recoloured) ----------
half = np.array([(190, 335), (260, 375), (340, 450), (392, 480), (400, 440), (430, 415), (478, 378),
                 (508, 312), (545, 294), (578, 312), (582, 360), (622, 418), (658, 486), (642, 562),
                 (602, 630), (548, 688), (522, 722), (472, 756), (402, 768), (330, 757), (268, 722),
                 (218, 662), (188, 610), (176, 560), (174, 500), (172, 420)], float)
arm_pts = half / 2 + (520, 620)
hand_pts = np.array([(455, 82), (503, 97), (512, 185), (548, 232), (626, 362), (612, 452), (548, 562),
                     (455, 658), (372, 702), (292, 690), (232, 622), (212, 522), (224, 420), (250, 338),
                     (272, 290), (332, 238), (392, 140)], float) / 3 + (640, 740)
h1, w1 = m1.shape[:2]


def mask1(pts):
    m = np.zeros((h1 * S, w1 * S), np.uint8)
    cv2.fillPoly(m, [np.round(pts * S).astype(np.int32)], 255, cv2.LINE_AA)
    return cv2.resize(m, (w1, h1), interpolation=cv2.INTER_AREA).astype(np.float32) / 255


bg1 = np.median(m1[760:1000, 900:930].reshape(-1, 3), axis=0)
notbg = (np.abs(m1.astype(np.float32) - bg1).max(2) > 13).astype(np.uint8)
notbg = cv2.morphologyEx(notbg, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
a1 = mask1(arm_pts) * np.maximum(notbg, (mask1(hand_pts) > 0.5).astype(np.uint8))  # skin is near the bg colour
a1 = largest(a1 > 0.5).astype(np.float32)
a1 = cv2.erode(cv2.morphologyEx(a1, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8)), np.ones((3, 3), np.uint8))
hand1 = gauss(mask1(hand_pts), 1.0)

lab1 = cv2.cvtColor(m1, cv2.COLOR_BGR2LAB).astype(np.float32)
lab2 = cv2.cvtColor(src.astype(np.uint8), cv2.COLOR_BGR2LAB).astype(np.float32)
ref_skin = lab2[1440:1490, 800:850].reshape(-1, 3).mean(0)
ref_shirt = np.median(lab2[1285:1345, 790:850].reshape(-1, 3), axis=0)
skin_m = (hand1 > 0.9) & (a1 > 0)
cloth_m = (hand1 < 0.5) & (a1 > 0)
red = cloth_m & (cv2.morphologyEx((lab1[..., 1] > 140).astype(np.uint8), cv2.MORPH_CLOSE,
                                  np.ones((7, 7), np.uint8)) > 0)
cream = cloth_m & ~red
skin = lab1 + (ref_skin - lab1[skin_m].mean(0)) * 0.6
cloth = lab1.copy()
cloth[..., 0] = np.where(red, (lab1[..., 0] - np.median(lab1[..., 0][red])) * 0.9 + ref_shirt[0] * 0.96,
                         (lab1[..., 0] - np.median(lab1[..., 0][cream])) * 0.95 + ref_shirt[0] * 0.93)
cloth[..., 0] = gauss(np.maximum(cv2.medianBlur(cloth[..., 0].astype(np.float32), 5), ref_shirt[0] * 0.74), 0.8)
cloth[..., 1:] = ref_shirt[1:]
stray_red = cv2.dilate((lab1[..., 1] > 152).astype(np.uint8), np.ones((3, 3), np.uint8))  # cuff inside the hand outline
hw = (gauss(hand1, 1.2) * (1 - stray_red))[..., None]
arm = cv2.cvtColor(np.clip(skin * hw + cloth * (1 - hw), 0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR)

SCALE, SRC_SHOULDER, DST_SHOULDER = 1.27, (615, 828), (700, 1172)
M = np.float32([[SCALE, 0, DST_SHOULDER[0] - SCALE * SRC_SHOULDER[0]],
                [0, SCALE, DST_SHOULDER[1] - SCALE * SRC_SHOULDER[1]]])
arm = cv2.warpAffine(arm, M, (W, H), flags=cv2.INTER_LANCZOS4).astype(np.float32)
arm = np.clip(arm + (arm - gauss(arm, 1.4)) * 0.6, 0, 255)  # recover the softness from upscaling
aa = cv2.warpAffine(a1, M, (W, H), flags=cv2.INTER_LINEAR)
aa = np.clip(gauss(aa, 0.8), 0, 1)
# feather only the shoulder end so it grows out of the shirt
yg, xg = np.mgrid[0:H, 0:W].astype(np.float32)
grow = np.clip((xg - 690) / 16, 0, 1)
fade = np.clip((yg - 1255) / 45, 0, 1)
aa *= grow + (1 - grow) * fade
# the head shades the top of the shoulder: match the shirt's own falloff
dusk = np.clip((1250 - yg) / 120, 0, 1) * np.clip((800 - xg) / 100, 0, 1)
arm = arm * (1 - 0.5 * dusk[..., None]) + np.array((10, 20, 34), np.float32) * 0.5 * dusk[..., None] * 0.4

shadow = gauss(np.roll(np.roll(aa, 9, axis=0), -4, axis=1), 8) * 0.28 * alpha
img = img * (1 - shadow[..., None])
oa = aa + alpha * (1 - aa)
img = (arm * aa[..., None] + img * (alpha * (1 - aa))[..., None]) / np.maximum(oa, 1e-6)[..., None]
alpha = oa
box = (slice(1085, 1185), slice(672, 790))  # round the shoulder where the new sleeve starts
soft = gauss(alpha, 6)[box]
alpha[box] = np.clip((soft - 0.5) * 7 + 0.5, 0, 1)
hole = (gauss(alpha, 0.5)[box] > 0.05) & (img[box].sum(2) == 0)
img[box][hole] = img[1135, 690]

# size check: the thumbs-up hand must be higher and larger than the pointing hand
fist = cv2.warpAffine(mask1(hand_pts), M, (W, H)) > 0.5
other = fill_ss([(303, 1292), (338, 1270), (384, 1283), (432, 1294), (452, 1318), (446, 1330),
                 (412, 1336), (405, 1372), (384, 1408), (356, 1430), (322, 1418), (300, 1370),
                 (296, 1330)]) > 0.5
for name, m in (("thumbs-up hand", fist), ("other hand", other)):
    ys, xs = np.where(m)
    print(f"{name}: area {int(m.sum())} top {ys.min()} centre-y {int(ys.mean())} box {np.ptp(xs)}x{np.ptp(ys)}")

body = np.dstack([np.clip(img, 0, 255), alpha * 255]).astype(np.uint8)
body[body[..., 3] == 0] = 0
cv2.imwrite(out + "/body.png", body, [cv2.IMWRITE_PNG_COMPRESSION, 9])

# ---------- mouth frames: front-facing smile drawn from curves ----------
CX = 576


def over(layer, color, a):
    a = a[..., None]
    oa_ = a + layer[..., 3:] * (1 - a)
    layer[..., :3] = (np.array(color, np.float32) * a + layer[..., :3] * layer[..., 3:] * (1 - a)) / np.maximum(oa_, 1e-6)
    layer[..., 3:] = oa_


def down(a, d):
    return np.roll(a, d, axis=0)


# palette taken from the nose, so the mouth is modelled by light and shade, not by a lip colour
skin_under = img.copy()
deep = np.percentile(img[752:772, 556:592].reshape(-1, 3), 8, axis=0)  # underside of the nose
side = np.median(img[730:750, 586:596].reshape(-1, 3), axis=0)         # shaded face of the nose
light = np.array((-0.45, -0.70, 0.56)); light /= np.linalg.norm(light)


def shade_of(mask, depth, blur):
    """Rounded relief from a mask: returns lit-minus-flat shading in [-1, 1]."""
    dist = cv2.distanceTransform((mask > 0.5).astype(np.uint8), cv2.DIST_L2, 5)
    t_ = np.clip(dist / depth, 0, 1)
    z = gauss((np.sqrt(1 - (1 - t_) ** 2) * depth * 0.85).astype(np.float32), blur)
    nx = -cv2.Sobel(z, cv2.CV_32F, 1, 0, ksize=3) / 8
    ny = -cv2.Sobel(z, cv2.CV_32F, 0, 1, ksize=3) / 8
    n_ = np.stack([nx, ny, np.ones_like(z)], -1)
    n_ /= np.linalg.norm(n_, axis=-1, keepdims=True)
    return (n_ @ light - light[2]).astype(np.float32)


def modelled(base_colour, rel):
    up, dn = np.maximum(rel, 0)[..., None], np.minimum(rel, 0)[..., None]
    return np.clip(base_colour * (1 + 0.55 * dn + 0.42 * up), 0, 255)


def mouth(w, cy, top, in_top, in_bot, bot, tongue):
    """Lips and tongue only, no teeth. w half width, cy corner height, in_* opening, tongue height."""
    lay = np.zeros((H, W, 4), np.float32)
    xl, xr = CX - w, CX + w
    lip_h = bot - cy
    outer = fill_ss(spline([(xl, cy), (CX - w * .56, top + 1), (CX - w * .17, top - 3), (CX, top),
                            (CX + w * .17, top - 3), (CX + w * .56, top + 1), (xr, cy),
                            (CX + w * .60, cy + lip_h * .74), (CX, bot), (CX - w * .60, cy + lip_h * .74)]))
    inner = fill_ss(spline([(xl + 8, cy + 1), (CX - w * .46, in_top), (CX, in_top + 2), (CX + w * .46, in_top),
                            (xr - 8, cy + 1), (CX + w * .48, cy + (in_bot - cy) * .76), (CX, in_bot),
                            (CX - w * .48, cy + (in_bot - cy) * .76)])) * outer
    ring = np.clip(outer * (1 - inner), 0, 1)
    # soft shadow the lips throw on the chin, like the one under the nose
    cast = np.clip(gauss(down(outer, 7), 5) - outer, 0, 1)
    over(lay, deep * 0.5 + side * 0.5, cast * 0.45)
    over(lay, side, np.clip(gauss(outer, 3) - outer, 0, 1) * 0.3)
    # one continuous relief: upper lip turned away from the light, lower lip catching it
    lift = np.clip((yg - cy + 6) / 30, 0, 1)
    rel = gauss(shade_of(ring, 10, 2.6), 1.2) * 0.6 - 0.15 + 0.2 * lift
    soft_ring = np.clip(gauss(ring, 1.1), 0, 1)
    over(lay, modelled(skin_under * 0.95 + side * 0.05, rel), soft_ring)
    depth_t = np.clip((yg - in_top) / max(in_bot - in_top, 1), 0, 1)[..., None]
    over(lay, deep * (0.72 + 0.38 * depth_t), inner)
    over(lay, deep * 0.55, np.clip(inner - down(inner, 9), 0, 1) * inner * 0.8)
    if tongue:
        tg = fill_ss(spline([(CX - w * .56, in_bot + 4), (CX - w * .36, in_bot - tongue), (CX, in_bot - tongue + 4),
                             (CX + w * .36, in_bot - tongue), (CX + w * .56, in_bot + 4), (CX, in_bot + 12)]))
        tg = gauss(tg, 0.8) * inner
        over(lay, modelled(side * 0.62 + deep * 0.38, shade_of(tg, 14, 2.0)), tg)
        groove = np.zeros((H, W), np.float32)
        cv2.line(groove, (CX, int(in_bot - tongue + 8)), (CX, int(in_bot - 4)), 1.0, 3, cv2.LINE_AA)
        over(lay, deep, gauss(groove, 1.8) * tg * 0.5)
    for sx in (-1, 1):  # smile creases at both corners
        c = np.zeros((H, W), np.float32)
        cv2.line(c, (CX + sx * (w + 1), cy - 7), (CX + sx * (w + 8), cy + 4), 1.0, 4, cv2.LINE_AA)
        over(lay, side * 0.75 + deep * 0.25, gauss(c, 1.6) * 0.7)
    rgba = np.clip(lay * (1, 1, 1, 255), 0, 255).astype(np.uint8)
    rgba[rgba[..., 3] == 0] = 0
    return rgba


frames = {"rest": mouth(76, 806, 796, 813, 843, 866, 20), "half": mouth(74, 806, 796, 815, 820, 846, 0),
          "open": mouth(66, 810, 795, 815, 880, 904, 34)}
brows = cv2.imread(prev + "/brows.png", -1).astype(np.float32)
for name, f in frames.items():
    cv2.imwrite(f"{out}/mouth_{name}.png", f, [cv2.IMWRITE_PNG_COMPRESSION, 9])
    comp = np.clip(img, 0, 255).astype(np.float32)
    for layer in (brows, f.astype(np.float32)):
        k = layer[..., 3:] / 255
        comp = comp * (1 - k) + layer[..., :3] * k
    for tag, colour in (("", (40, 40, 40)), ("_magenta", (255, 0, 255))):
        if tag and name != "rest":
            continue
        flat = comp * alpha[..., None] + np.array(colour, np.float32) * (1 - alpha[..., None])
        cv2.imwrite(f"{out}/preview_{name}{tag}.png", flat.astype(np.uint8))
