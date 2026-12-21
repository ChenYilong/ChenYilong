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

# ---------- one shirt material for torso, both sleeves and collar; no belt ----------
SHIRT = np.array((204, 192, 180), np.float32)
LIGHT = np.array((-0.40, -0.55, 0.73)); LIGHT /= np.linalg.norm(LIGHT)
HALF = LIGHT + (0, 0, 1); HALF /= np.linalg.norm(HALF)
photo = img.copy()
warm = ((photo[..., 2] - photo[..., 0]) > 34).astype(np.uint8)


def hand_mask(poly):
    m = cv2.dilate((poly > 0.5).astype(np.uint8), np.ones((9, 9), np.uint8)) & warm
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
    return np.clip(gauss(largest(m).astype(np.float32), 1.0) * 1.3 - 0.15, 0, 1)


hands = np.maximum(hand_mask(other), hand_mask(fist.astype(np.float32))) * (photo.sum(2) > 90)


def ridge(path, width, height):
    line = np.zeros((H, W), np.float32)
    cv2.polylines(line, [np.array(path, np.int32)], False, 1.0, width, cv2.LINE_AA)
    g_ = gauss(line, width * 0.55)
    return g_ / max(g_.max(), 1e-6) * height


def material(mask, depth, folds=0, tint=1.0):
    dist = cv2.distanceTransform((mask > 0.5).astype(np.uint8), cv2.DIST_L2, 5)
    t_ = np.clip(dist / depth, 0, 1)
    z = gauss((np.sqrt(1 - (1 - t_) ** 2) * depth * 0.8).astype(np.float32), 5) + folds
    n_ = np.stack([-cv2.Sobel(z, cv2.CV_32F, 1, 0, ksize=3) / 8, -cv2.Sobel(z, cv2.CV_32F, 0, 1, ksize=3) / 8,
                   np.ones_like(z)], -1)
    n_ /= np.linalg.norm(n_, axis=-1, keepdims=True)
    diffuse = np.clip(n_ @ LIGHT, 0, 1).astype(np.float32)[..., None]
    spec = (np.clip(n_ @ HALF, 0, 1) ** 28).astype(np.float32)[..., None]
    under_head = 1 - 0.5 * np.clip((1200 - yg) / 125, 0, 1)[..., None]
    col = SHIRT * tint * (0.50 + 0.62 * diffuse) * under_head + spec * 22 * under_head
    return col + gauss(rng.normal(0, 1.4, (H, W)).astype(np.float32), 0.8)[..., None]


def shape(pts):
    return fill_ss(spline(pts, 16))


torso = shape([(500, 1066), (563, 1062), (628, 1066), (676, 1096), (712, 1135), (716, 1200), (708, 1265),
               (704, 1310), (712, 1366), (690, 1384), (628, 1390), (563, 1392), (498, 1390), (432, 1384),
               (414, 1350), (420, 1270), (418, 1190), (434, 1110), (466, 1082)])
sleeve_l = shape([(470, 1080), (428, 1094), (386, 1128), (348, 1188), (308, 1244), (284, 1292), (288, 1330),
                  (312, 1346), (344, 1318), (372, 1286), (418, 1264), (436, 1210), (452, 1140)])
sleeve_r = shape([(664, 1094), (700, 1106), (748, 1142), (800, 1188), (846, 1208), (880, 1228), (892, 1290),
                  (910, 1344), (896, 1376), (862, 1390), (814, 1394), (770, 1374), (740, 1334), (716, 1270),
                  (704, 1190)])
union = np.clip(torso + sleeve_l + sleeve_r, 0, 1)

# drop every old shirt pixel below the neck, keep the hands
zone = np.zeros((H, W), np.float32)
zone[1084:1384, 262:1000] = 1
zone[1068:1084, 640:1000] = 1
alpha = alpha * (1 - zone)
canvas = img.copy()

waist = ridge([(430, 1352), (500, 1364), (563, 1352), (640, 1366), (700, 1352)], 13, 5) \
    + ridge([(440, 1312), (520, 1328), (600, 1318)], 15, 3.5)


def put(colour, mask, shadow=0.0, offset=(0, 0)):
    global canvas, alpha
    if shadow:
        sh = gauss(shift_(mask, *offset), 7) * shadow * (1 - mask) * (alpha > 0.5)
        canvas = canvas * (1 - sh[..., None])
    m = mask[..., None]
    oa_ = mask + alpha * (1 - mask)
    canvas = (colour * m + canvas * (alpha * (1 - mask))[..., None]) / np.maximum(oa_, 1e-6)[..., None]
    alpha = oa_


def shift_(a_, dx, dy):
    return cv2.warpAffine(a_, np.float32([[1, 0, dx], [0, 1, dy]]), (W, H))


# ---- trousers where the belt was
keep_alpha = alpha.copy()
cols = np.median(photo[1470:1492], axis=0)
cols = gauss(cols[None].astype(np.float32), 5)[0]
tone = np.interp(np.arange(H), [1370, 1395, 1450, 1475], [0.55, 0.68, 0.98, 1.0]).astype(np.float32)
trousers = cols[None] * tone[:, None, None] + gauss(rng.normal(0, 1.4, (H, W)).astype(np.float32), 0.8)[..., None]
belt = shape([(428, 1366), (563, 1372), (702, 1366), (707, 1420), (712, 1476), (563, 1484), (414, 1476),
              (420, 1420)])
blend_w = (gauss(belt, 4) * np.clip((1478 - yg) / 18, 0, 1))[..., None]
canvas = canvas * (1 - blend_w) + trousers * blend_w
empty = (belt > 0.02) & ((keep_alpha < 0.6) | (canvas.sum(2) < 60)) & (yg < 1482)
canvas[empty] = trousers[empty] * 0.85
waistline = np.zeros((H, W), np.float32)
waistline[1366:1476, 380:735] = 1  # redraw the waist outline cleanly
alpha = keep_alpha * (1 - waistline) + waistline * np.maximum(belt, keep_alpha * (yg > 1462))
seam = np.zeros((H, W), np.float32)
cv2.line(seam, (564, 1392), (563, 1488), 1.0, 3, cv2.LINE_AA)
canvas = canvas * (1 - gauss(seam, 1.4)[..., None] * 0.35)

# ---- torso, then sleeves over it
put(material(torso, 62, waist), torso, 0.35, (0, 9))
# placket, pocket, buttons
detail = ridge([(542, 1112), (541, 1386)], 4, 1.0) + ridge([(585, 1112), (584, 1386)], 4, 1.0)
for gx in (542, 585):
    g_ = ridge([(gx, 1116), (gx - 1, 1384)], 3, 1.0)
    canvas = canvas * (1 - 0.22 * np.clip(g_ * torso, 0, 1)[..., None]) + 16 * np.clip(shift_(g_, 4, 0) * torso, 0, 1)[..., None]
pocket = [(612, 1196), (686, 1196), (685, 1272), (676, 1292), (649, 1298), (622, 1292), (613, 1272), (612, 1196)]
g_ = ridge(pocket, 3, 1.0)
canvas = canvas * (1 - 0.20 * g_[..., None]) + 14 * shift_(g_, 2, 3)[..., None]
for cy_ in (1166, 1221, 1276, 1331):
    d_ = fill_ss([(563 + 10 * np.cos(a_), cy_ + 10 * np.sin(a_)) for a_ in np.linspace(0, 2 * np.pi, 48)])
    canvas = canvas * (1 - 0.35 * gauss(shift_(d_, 2, 4), 2.5)[..., None] * (1 - d_[..., None]))
    put(material(d_, 9, tint=1.12), d_)
    for dx_ in (-3, 3):
        hole = np.zeros((H, W), np.float32)
        cv2.circle(hole, (563 + dx_, cy_), 2, 1.0, -1, cv2.LINE_AA)
        canvas = canvas * (1 - 0.45 * hole[..., None])

folds_l = ridge([(316, 1262), (356, 1286)], 9, 3.5) + ridge([(352, 1206), (408, 1238)], 12, 3) \
    + ridge([(292, 1312), (318, 1290), (352, 1270)], 9, 6)
put(material(sleeve_l, 34, folds_l), sleeve_l, 0.38, (7, 7))
folds_r = ridge([(770, 1208), (744, 1290)], 12, 3) + ridge([(818, 1232), (792, 1330)], 11, 3.5) \
    + ridge([(858, 1216), (850, 1282), (872, 1340), (906, 1356)], 10, 7)
put(material(sleeve_r, 40, folds_r), sleeve_r, 0.38, (-6, 8))

# cuffs: the same groove and lip at the end of both sleeves
for path, sleeve in (([(292, 1270), (318, 1272), (344, 1262), (366, 1244)], sleeve_l),
                     ([(846, 1214), (842, 1262), (850, 1312), (872, 1350), (904, 1366)], sleeve_r)):
    g_ = ridge(path, 4, 1.0) * sleeve
    canvas = canvas * (1 - 0.26 * g_[..., None]) + 18 * (shift_(g_, -5 if path[0][0] > 600 else 0, -5) * sleeve)[..., None]

# ---- neck and a smooth two-flap collar
neck = shape([(524, 1062), (563, 1058), (604, 1062), (588, 1088), (563, 1112), (540, 1088)])
put(np.zeros((H, W, 3), np.float32) + (52, 80, 122) * (0.55 + 0.45 * np.clip((yg - 1062) / 48, 0, 1))[..., None], neck)


def flap(sign):
    def x(v):
        return 563 + sign * v
    segs = [((x(40), 1063), (x(28), 1078), (x(14), 1094), (x(1), 1108)),
            ((x(1), 1108), (x(9), 1119), (x(19), 1132), (x(27), 1142)),
            ((x(27), 1142), (x(49), 1134), (x(72), 1123), (x(90), 1110)),
            ((x(90), 1110), (x(82), 1093), (x(70), 1078), (x(58), 1068)),
            ((x(58), 1068), (x(52), 1062), (x(45), 1061), (x(40), 1063))]
    t_ = np.linspace(0, 1, 60)[:, None]
    return fill_ss(np.concatenate([(1 - t_) ** 3 * np.array(a_, float) + 3 * (1 - t_) ** 2 * t_ * np.array(b_, float)
                                   + 3 * (1 - t_) * t_ ** 2 * np.array(c_, float) + t_ ** 3 * np.array(d_, float)
                                   for a_, b_, c_, d_ in segs]))


for sign in (-1, 1):
    f_ = flap(sign)
    canvas = canvas * (1 - 0.40 * (gauss(shift_(f_, 0, 6), 4) * (1 - f_))[..., None])
    put(material(f_, 13, tint=1.05), f_)

# ---- hands back on top, casting a little shadow
cast = gauss(shift_(hands, 4, 8), 7) * 0.30 * (1 - hands) * union
canvas = canvas * (1 - cast[..., None])
put(photo, hands)
img = canvas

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


# The rest frame is retouch.py's cartoon mouth, unchanged. The talking frames redraw the same
# mouth with the lower jaw raised (k < 1) or dropped (k > 1); the upper edge and teeth stay put.
def cubic(*segs):
    t_ = np.linspace(0, 1, 80)[:, None]
    return np.concatenate([(1 - t_) ** 3 * np.array(a_, float) + 3 * (1 - t_) ** 2 * t_ * np.array(b_, float)
                           + 3 * (1 - t_) * t_ ** 2 * np.array(c_, float) + t_ ** 3 * np.array(d_, float)
                           for a_, b_, c_, d_ in segs])


def down(a, d):
    return np.roll(a, d, axis=0)


def jaw(pts, k):
    top = cubic(((512, 852), (546, 866), (624, 850), (676, 816)))
    ty = np.interp(pts[:, 0], top[:, 0], top[:, 1])
    out_pts = pts.copy()
    out_pts[:, 1] = np.where(pts[:, 1] > ty, ty + (pts[:, 1] - ty) * k, pts[:, 1])
    return out_pts


def mouth(k):
    lay = np.zeros((H, W, 4), np.float32)
    a = fill_ss(jaw(cubic(((512, 852), (546, 866), (624, 850), (676, 816)),
                          ((676, 816), (676, 872), (634, 916), (584, 915)),
                          ((584, 915), (545, 914), (514, 886), (512, 852))), k))
    over(lay, (60, 92, 140), gauss(a, 5) * 0.5)
    over(lay, (30, 30, 84), a)
    over(lay, (10, 10, 40), gauss(np.clip(a - down(a, 14), 0, 1), 6) * a * 0.8)
    th = fill_ss(cubic(((500, 846), (546, 866), (624, 850), (690, 806)),
                       ((690, 806), (684, 836), (672, 850), (662, 856)),
                       ((662, 856), (622, 884), (558, 888), (522, 874)),
                       ((522, 874), (512, 866), (502, 856), (500, 846)))) * a
    over(lay, (226, 236, 242), th)
    over(lay, (150, 170, 196), gauss(np.clip(a - down(a, 9), 0, 1), 4) * th * 0.7)
    over(lay, (170, 188, 208), gauss(np.clip(th - down(th, -8), 0, 1), 3) * th * 0.6)
    tg = gauss(fill_ss(jaw(cubic(((546, 908), (556, 884), (612, 870), (652, 880)),
                                 ((652, 880), (636, 906), (610, 918), (584, 916)),
                                 ((584, 916), (568, 916), (554, 914), (546, 908))), k)), 1.2) * a * (1 - th)
    over(lay, (86, 88, 192), tg)
    over(lay, (140, 150, 226), gauss(np.clip(tg - down(tg, 8), 0, 1), 3) * tg * 0.7)
    lower = np.clip(gauss(down(a, 7), 2.5) - gauss(a, 1), 0, 1)
    ramp = np.clip((yg - (852 + 20 * k)) / 30, 0, 1)
    over(lay, (178, 212, 240), (lower * ramp).astype(np.float32) * 0.75)
    crease = np.zeros((H, W), np.float32)
    cv2.ellipse(crease, (676, 816), (13, 13), 0, -75, 40, 1.0, 4, cv2.LINE_AA)
    over(lay, (62, 96, 146), gauss(crease, 1.5) * 0.8)
    rgba = np.clip(lay * (1, 1, 1, 255), 0, 255).astype(np.uint8)
    rgba[rgba[..., 3] == 0] = 0
    return rgba


frames = {"rest": cv2.imread(prev + "/mouth.png", -1), "half": mouth(0.55), "open": mouth(1.3)}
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
