"""Assemble each mascot's arms and hands in the pose of the layout draft.

Sleeves are the source rig's forearm and upper arm textures (a sleeve longer than one sprite is an upper arm
cross-faded into a forearm). Hands are silhouettes traced on the draft and moulded in the rig's own skin colours,
with soft grooves and no outline. Positions are mascot artboard pixels; `mapped` takes draft pixels onto them
(draft chin on mascot chin, draft head tilt removed, head sizes matched).
"""
import json, math, os
import cv2
import numpy as np
import riv

SIZE, PAD = (1400, 1500), 250
SS = 2
CHIN = np.array((467.0, 755.0))  # mascot chin, artboard px
LIGHT = np.array((-0.45, -0.55, 0.70))
LIGHT /= np.linalg.norm(LIGHT)
# chin, head tilt, scale in the draft crops (red: x 174-494, y 398-792; blue: x 832-1092, y 515-824)
ALIGN = dict(mascot_red=((202, 288), -17, 3.3), mascot_blue=((90, 203), 24, 4.1))
# sleeve sprite -> pivot at its elbow end; WRIST: pivot to wrist
PIVOT = dict(fore_l=(56, 56), fore_r=(56, 57), up_l=(60, 60), up_r=(60, 61))
WRIST = dict(fore_l=123, fore_r=99)


def sprites(path):
    """-> {asset name: premultiplied float BGRA} of a mascot .riv"""
    _, objs = riv.load(open(path, "rb").read())
    out = {}
    for a, contents in zip(objs, objs[1:]):
        if a.type == "ImageAsset":
            name = a.p["name"].removesuffix(".png")
            if name in PIVOT:
                im = cv2.imdecode(np.frombuffer(contents.p["bytes"], np.uint8), cv2.IMREAD_UNCHANGED).astype(np.float32)
                im[..., :3] *= im[..., 3:] / 255
                out[name] = im
    return out


def warp(im, pivot, at, angle, sx=1.0, sy=1.0, mirror=False):
    """sprite on an empty canvas: its pivot at `at`, its +x axis turned `angle` degrees clockwise"""
    a = math.radians(angle)
    M = np.array(((math.cos(a), -math.sin(a)), (math.sin(a), math.cos(a)))) @ np.diag((sx, -sy if mirror else sy))
    t = np.array(at, float) + PAD - M @ pivot
    pad = cv2.copyMakeBorder(im, 2, 2, 2, 2, cv2.BORDER_CONSTANT)
    return cv2.warpAffine(pad, np.column_stack((M, t - M @ (2, 2))), SIZE, flags=cv2.INTER_CUBIC)


def over(canvas, top):
    canvas *= 1 - np.clip(top[..., 3:], 0, 255) / 255
    canvas += top


def sleeve(art, side, elbow, wrist, width=0.9, mirror=False, cuff=True):
    """a sleeve ending in the knit cuff / denim cuff just past `wrist`"""
    d = np.subtract(wrist, elbow).astype(float)
    length, angle = np.linalg.norm(d), math.degrees(math.atan2(d[1], d[0]))
    u = d / length
    if not cuff:  # an upper arm behind the body: no cuff to show at the shoulder
        return warp(art["up_" + side], PIVOT["up_" + side], elbow, angle, max(1.0, length / 200), width, mirror)
    fore, reach = art["fore_" + side], WRIST["fore_" + side]
    joint = np.subtract(wrist, u * reach)  # the forearm's own elbow end
    top = warp(fore, PIVOT["fore_" + side], joint, angle, 1, width, mirror)
    rest = length - reach
    if rest < 15:
        return top
    up = art["up_" + side]
    sx = max(1.0, (rest + 40) / 200)
    under = warp(up, PIVOT["up_" + side], elbow, angle, sx, width, mirror)
    # cross-fade the forearm in, so that no rounded sprite end shows mid-sleeve
    ys, xs = np.mgrid[0:SIZE[1], 0:SIZE[0]].astype(np.float32)
    along = (xs - PAD - joint[0]) * u[0] + (ys - PAD - joint[1]) * u[1]
    w = np.clip((along + 40) / 60, 0, 1)[..., None]
    both = np.minimum(under[..., 3:], top[..., 3:]) > 1
    mix = under * (1 - w) + top * w
    return np.where(both, mix, under + top * (1 - np.clip(under[..., 3:], 0, 255) / 255))


def mapped(name, points):
    chin, tilt, scale = ALIGN[name]
    t = math.radians(-tilt)
    R = np.array(((math.cos(t), -math.sin(t)), (math.sin(t), math.cos(t))))
    return [CHIN + scale * R @ np.subtract(p, chin) for p in points]


def grow(points, k=1.1, about=(128, 300)):
    """enlarge a traced shape about the wrist, so the cheek hand covers more of the face"""
    return [(about[0] + k * (x - about[0]), about[1] + k * (y - about[1])) for x, y in points]


def skin_ramp(openrive, name):
    load = lambda n: json.load(open(os.path.join(openrive, "scripts", n)))
    old = load("gesture.config.json")[name]
    outfit = load("outfit.config.json")[old["outfit"]]
    body = cv2.imread(os.path.join(openrive, old["body"]), -1)
    mask = np.zeros(body.shape[:2], np.uint8)
    for poly in outfit["hands"]:
        pts = np.array(poly, float) / 2 + outfit["origin"]
        cv2.fillPoly(mask, [np.round(pts * 8).astype(np.int32)], 255, cv2.LINE_AA, 3)
    px = body[(cv2.erode(mask, np.ones((9, 9), np.uint8)) > 128) & (body[..., 3] > 250)][:, :3].astype(np.float32)
    order = np.argsort(px @ np.array((0.11, 0.59, 0.3), np.float32))
    ramp = np.array([px[order[int(q * (len(order) - 1))]] for q in np.linspace(0.04, 0.985, 256)])
    return cv2.GaussianBlur(ramp.reshape(256, 1, 3), (1, 0), sigmaX=0.1, sigmaY=4).reshape(256, 3)


def spline(points, closed, n=10):
    """Catmull-Rom through the points"""
    p = list(points)
    p = [p[-1]] + p + p[:2] if closed else [p[0]] + p + [p[-1]]
    out = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        a, b, c, d = (np.array(v, float) for v in (a, b, c, d))
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(out if closed else out + [np.array(points[-1], float)])


def moulded(canvas, ramp, outline, creases, fingers=(), longer=()):
    """a skin silhouette with rounded edges, soft grooves and a soft shadow, on a premultiplied canvas"""
    H, W = SIZE[1] * SS, SIZE[0] * SS
    at = lambda pts, closed: np.round((spline(pts, closed) + PAD) * SS * 8).astype(np.int32)
    mask = np.zeros((H, W), np.uint8)
    for shape in (outline, *fingers):  # one at a time: overlapping polygons filled together cancel out
        cv2.fillPoly(mask, [at(shape, True)], 255, cv2.LINE_AA, 3)
    lines = np.zeros((H, W), np.uint8)
    for line in creases:
        cv2.polylines(lines, [at(line, False)], False, 255, 3 * SS, cv2.LINE_AA, 3)
    lit = mask.copy()
    for shape in longer:
        cv2.fillPoly(lit, [at(shape, True)], 255, cv2.LINE_AA, 3)
    inside = lit > 127
    d = cv2.distanceTransform((inside & (lines < 128)).astype(np.uint8), cv2.DIST_L2, 5)
    R = 30 * SS
    big = cv2.distanceTransform(inside.astype(np.uint8), cv2.DIST_L2, 5)
    h = np.sqrt(np.maximum(R * R - np.maximum(R - d, 0) ** 2, 0)) * 0.6 + np.sqrt(big * R) * (0.3 if longer else 0.7)  # 0.7: the cheek hand
    h = cv2.GaussianBlur(h.astype(np.float32), (0, 0), 3 * SS)
    gx, gy = cv2.Sobel(h, cv2.CV_32F, 1, 0, scale=0.125), cv2.Sobel(h, cv2.CV_32F, 0, 1, scale=0.125)
    normal = np.dstack((-gx, -gy, np.ones_like(h)))
    normal /= np.linalg.norm(normal, axis=2, keepdims=True)
    value = np.clip(normal @ LIGHT.astype(np.float32), 0, 1)
    col = ramp[np.clip((35 + value * 215).astype(int), 0, 255)].astype(np.float32)
    col *= (1 - 0.38 * cv2.GaussianBlur(lines.astype(np.float32) / 255, (0, 0), 1.2 * SS))[..., None]
    alpha = mask.astype(np.float32) / 255
    small = lambda a: cv2.resize(a, SIZE, interpolation=cv2.INTER_AREA)
    top = np.dstack((small(col * alpha[..., None]), small(alpha) * 255))
    drop = cv2.GaussianBlur(np.roll(top[..., 3], (8, 6), (0, 1)), (0, 0), 7) / 255 * 0.3
    canvas[..., :3] *= 1 - (drop * (1 - top[..., 3] / 255))[..., None]
    over(canvas, top)


# The hand propping the cheek, traced on the draft.
CHEEK = grow([(113, 300), (101, 292), (90, 283), (83, 271), (85, 260), (93, 252), (106, 250), (113, 254),
              (115, 262), (121, 270), (133, 275), (143, 285), (147, 295), (144, 303), (130, 305)])
GROOVES = [grow(line) for line in ([(99, 254), (95, 263), (98, 273)], [(108, 256), (103, 265), (105, 274)],
                                   [(90, 262), (89, 270), (93, 277)])]

# A hand gripping the shoulder from behind, seen from the front: the knuckles on top, four separate fingers
# hooked down the shirt and the thumb at the side nearer the mascot's middle. About 100 units wide.
PALM = [(-34, 6), (0, -3), (34, 6), (49, 24), (47, 44), (30, 54), (0, 57), (-30, 54), (-41.5, 46), (-43, 24)]
THUMB = [(36, 8), (49, 12), (58, 21), (63, 32), (61, 40), (55, 43), (48, 38), (40, 34)]


def hooked(x, length, lean, wide=1.0):
    """one finger hanging from x and bent hard: out to a raised knuckle, then hooked back into the cloth,
    its tip `lean` towards the middle of the hand -> (outline, knuckle, tip)"""
    knuckle, end = 44 + length * 0.55, 44 + length * 0.92
    mid = x + lean * 0.15
    # a rounded tip: no points crowded between knuckle and tip, where they folded the edge into nicks
    outline = [(x - 11.5, 34), (x + 11.5, 34), (x + 11, knuckle - 14), (mid + 12, knuckle), (x + 9 + lean, end - 9),
               (x + 5.5 + lean, end - 1.5), (x - 5.5 + lean, end - 1.5), (x - 9 + lean, end - 9), (mid - 12, knuckle),
               (x - 11, knuckle - 14)]
    outline = [(x + wide * (px - x), py) for px, py in outline]
    return outline, (mid, knuckle), (x + lean, end - 5)


FINGERS = [hooked(-36.6, 38, 0, 0.47), hooked(-16.5, 60, 0), hooked(9.7, 60, 0), hooked(35.9, 50, 0)]
SPLITS = [[(-29.6, 36), (-29.6, 56), (-29.6, 76)]] + [[(x, 36), (x, 60), (x, 92), (x, 140)] for x in (-3.4, 22.8)]


REACH = 28


def run_on(shape, dx, dy):
    """the shape with its far end carried on by (dx, dy)"""
    end = max(y for _, y in shape)
    return [(x + dx, y + dy) if y > end - 10 else (x, y) for x, y in shape]


def gripping(at, size, turn=0, mirror=False, fingers=FINGERS, thumb=THUMB):
    """that hand, `size` per 100 units, centred on `at`, turned clockwise -> moulded()'s arguments"""
    t = math.radians(turn)
    R = np.array(((math.cos(t), -math.sin(t)), (math.sin(t), math.cos(t))))
    side = -1 if mirror else 1
    # the back of the hand reaches further down the shirt: more of it rests on the cloth, the wrist stays put
    down = lambda y: y + REACH * min(max((y - 6) / 40, 0), 1)
    move = lambda pts: [tuple(at + size / 100 * R @ (side * p[0], down(p[1]) - 48)) for p in pts]
    return dict(outline=move(PALM), creases=[move(line) for line in SPLITS],
                fingers=[move(shape) for shape, _, _ in fingers] + [move(thumb)],
                longer=[move(run_on(shape, 0, 45)) for shape, _, _ in fingers] + [move(run_on(thumb, 14, 22))])


# Painted in this order. "back" lies behind the mascot (upper arms, shoulder to elbow), "parts" in front.
def red():
    hand = lambda pts: mapped("mascot_red", pts)
    elbow_l, wrist_l = (80, 915), (232, 728)    # the draft's propping forearm
    elbow_r, wrist_r = (665, 1005), (305, 1022)  # lying arm, kept below the chest lettering
    # fingers straight on from the lying arm, parallel to it
    turn = math.degrees(math.atan2(wrist_r[1] - elbow_r[1], wrist_r[0] - elbow_r[0])) - 90
    straight = [hooked(x, length, 0, wide) for x, length, wide in ((-36.6, 38, 0.47), (-16.5, 60, 1), (9.7, 60, 1), (35.9, 50, 1))]
    thumb = [(36, 8), (52, 14), (61, 30), (63, 52), (59, 58), (53, 55), (50, 40), (40, 34)]  # straight, beside them
    g = gripping((245, 1025), 115, turn, mirror=True, fingers=straight, thumb=thumb)
    lying = (g["outline"], g["creases"], g["fingers"], g["longer"])
    return dict(
        back=[("sleeve", "r", elbow_r, (560, 840), dict(cuff=False)), ("sleeve", "l", elbow_l, (330, 845), dict(cuff=False))],
        parts=[
            ("sleeve", "l", elbow_r, wrist_r, dict(width=0.85, mirror=True)),
            ("moulded", *lying),  # under the elbow
            ("sleeve", "r", elbow_l, wrist_l, {}),
            ("moulded", hand(CHEEK), [hand(line) for line in GROOVES]),
        ])


def blue():
    """the draft's left hand and arm, and their exact mirror image about the mascot's own midline"""
    crop = lambda pts: mapped("mascot_blue", [(28 + u / 14, 190 + v / 14) for u, v in pts])
    centre = crop([(420, 450)])[0]
    left = lambda pts: [np.array((305 + (p[0] - centre[0]), 898 + (p[1] - centre[1]))) for p in crop(pts)]
    mirror = lambda p: np.array((2 * CHIN[0] - p[0], p[1]))
    g = gripping((304, 987), 190)  # backs of the hands along the shoulder edge
    flip = lambda pts: [mirror(p) for p in pts]
    one = (g["outline"], g["creases"], g["fingers"], g["longer"])
    two = (flip(g["outline"]), [flip(c) for c in g["creases"]], [flip(f) for f in g["fingers"]],
           [flip(f) for f in g["longer"]])
    wrist, elbow, shoulder = left([(110, 290)])[0], np.array((75.0, 948.0)), np.array((320.0, 855.0))
    wrist = wrist + (0, 80)
    return dict(
        back=[("sleeve", "l", elbow, shoulder, dict(cuff=False)),
              ("sleeve", "l", mirror(elbow), mirror(shoulder), dict(mirror=True, cuff=False))],
        parts=[("sleeve", "l", elbow, wrist, {}), ("sleeve", "l", mirror(elbow), mirror(wrist), dict(mirror=True)),
               ("moulded", *one), ("moulded", *two)])


POSES = {"mascot_red": red, "mascot_blue": blue}
SOURCE = {"mascot_red": "mascot_red-openrive.v2.riv", "mascot_blue": "mascot_blue-openrive.v14.riv"}


def paint(openrive, name, layer="parts"):
    """-> (BGRA, (x, y) of its top left corner in mascot artboard pixels)"""
    art = sprites(os.path.join(openrive, SOURCE[name]))
    ramp = skin_ramp(openrive, name)
    canvas = np.zeros((SIZE[1], SIZE[0], 4), np.float32)
    for kind, *args in POSES[name]()[layer]:
        if kind == "moulded":
            moulded(canvas, ramp, *args)
        else:
            *args, options = args
            over(canvas, np.clip(sleeve(art, *args, **options), 0, 255))
    a = np.clip(canvas[..., 3], 0, 255)
    bgr = np.clip(canvas[..., :3] * 255 / np.maximum(a[..., None], 1e-3), 0, 255)
    img = np.dstack((bgr, a)).round().astype(np.uint8)
    img[img[..., 3] == 0] = 0
    ys, xs = np.nonzero(img[..., 3])
    x0, y0 = xs.min(), ys.min()
    return img[y0:ys.max() + 1, x0:xs.max() + 1], (int(x0) - PAD, int(y0) - PAD)
