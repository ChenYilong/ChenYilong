"""Split the arms off a character's body layer and draw one arm layer per gesture.

usage: imgvenv/bin/python -I make_gestures.py <openrive dir> <character> [...]
Writes layers-gesture/<character>/{torso,rest_l,rest_r,<Gesture>_<side>}.png (full artboard size)
and preview.png. Never modifies the source layers. Coordinates are the 2x crop
coordinates of outfit.config.json: image = point / 2 + origin.
Gesture timing and shapes were read off a reference video; all art is drawn here.
"""
import json, os, sys
import cv2
import numpy as np

root = sys.argv[1]
CFG = json.load(open(os.path.join(root, "scripts/gesture.config.json")))
OUTFIT = json.load(open(os.path.join(root, "scripts/outfit.config.json")))
LIGHT = np.array((-0.45, -0.55, 0.70), np.float32)
LIGHT /= np.linalg.norm(LIGHT)
THREAD = np.array((78, 154, 212), np.float32)  # BGR


class Canvas:
    """2x canvas over the whole artboard plus a margin; premultiplied colour + alpha."""

    def __init__(self, h, w, origin):
        self.H, self.W = h, w
        self.off = np.array(origin, np.float32) * 2  # point -> 2x image
        self.c = np.zeros((h * 2, w * 2, 3), np.float32)
        self.a = np.zeros((h * 2, w * 2), np.float32)
        self.centre = 0.0  # crop x of the body axis, set by the caller

    def xy(self, pts):
        return np.array(pts, np.float32) + self.off

    def mask(self, pts):
        m = np.zeros(self.a.shape, np.uint8)
        cv2.fillPoly(m, [np.round(self.xy(pts) * 8).astype(np.int32)], 255, cv2.LINE_AA, 3)
        return m.astype(np.float32) / 255

    def capsule(self, p, q, r0, r1):
        m = np.zeros(self.a.shape, np.uint8)
        p, q = self.xy([p, q])
        for t in np.linspace(0, 1, 40):
            c = p + (q - p) * t
            cv2.circle(m, tuple(np.round(c * 8).astype(int)), int(round((r0 + (r1 - r0) * t) * 8)), 255, -1, cv2.LINE_AA, 3)
        return m.astype(np.float32) / 255

    def paint(self, m, color, a=None):
        a = m if a is None else a
        self.c = self.c * (1 - a[..., None]) + color * a[..., None]
        self.a = self.a * (1 - a) + a

    def solid(self, m, color, radius, grain=0.0, edge=0.0):
        """Fill m as a rounded vinyl part lit from the upper left."""
        ys, xs = np.nonzero(m > 0.01)
        if not len(xs):
            return
        y0, y1, x0, x1 = max(ys.min() - 30, 0), ys.max() + 30, max(xs.min() - 30, 0), xs.max() + 30
        sub = m[y0:y1, x0:x1]
        d = cv2.distanceTransform((sub > 0.5).astype(np.uint8), cv2.DIST_L2, 5)
        t = np.clip(d / radius, 0, 1)
        height = cv2.GaussianBlur(np.sqrt(1 - (1 - t) ** 2) * radius * 0.9, (0, 0), 6)
        gx = cv2.Sobel(height, cv2.CV_32F, 1, 0, ksize=3) / 8
        gy = cv2.Sobel(height, cv2.CV_32F, 0, 1, ksize=3) / 8
        n = np.dstack([-gx, -gy, np.ones_like(gx)])
        n /= np.linalg.norm(n, axis=2, keepdims=True)
        lam = np.clip(n @ LIGHT, 0, 1)
        col = color * (0.46 + 0.74 * lam)[..., None] + (lam ** 16 * 22)[..., None]
        if grain:
            noise = np.random.default_rng(7).normal(0, 1, sub.shape).astype(np.float32)
            col = col + (cv2.GaussianBlur(noise, (0, 0), 1.0) * grain * 3)[..., None]
        if edge:  # soft contact line so overlapping parts stay readable
            ring = cv2.GaussianBlur((sub > 0.5).astype(np.float32), (0, 0), 5)
            shadow = np.clip(ring * 1.6, 0, 1) * (1 - sub) * self.a[y0:y1, x0:x1] * edge
            self.c[y0:y1, x0:x1] *= (1 - shadow)[..., None]
        a = sub[..., None]
        self.c[y0:y1, x0:x1] = self.c[y0:y1, x0:x1] * (1 - a) + np.clip(col, 0, 255) * a
        self.a[y0:y1, x0:x1] = self.a[y0:y1, x0:x1] * (1 - sub) + sub

    def line(self, pts, width, color, alpha, dash=False):
        m = np.zeros(self.a.shape, np.uint8)
        p = self.xy(pts)
        if dash:
            for a, b in zip(p[:-1], p[1:]):
                n = int(np.linalg.norm(b - a) // 17)
                for i in range(n):
                    s, e = a + (b - a) * i / n, a + (b - a) * (i + 0.62) / n
                    cv2.line(m, tuple(np.round(s * 8).astype(int)), tuple(np.round(e * 8).astype(int)), 255, width, cv2.LINE_AA, 3)
        else:
            cv2.polylines(m, [np.round(p * 8).astype(np.int32)], False, 255, width, cv2.LINE_AA, 3)
        m = m.astype(np.float32) / 255 * alpha * np.clip(self.a, 0, 1)
        if not dash:
            m = cv2.GaussianBlur(m, (0, 0), 2.5)
        self.c = self.c * (1 - m[..., None]) + color * m[..., None]

    def image(self):
        a = cv2.resize(self.a, (self.W, self.H), interpolation=cv2.INTER_AREA)
        c = cv2.resize(self.c, (self.W, self.H), interpolation=cv2.INTER_AREA)
        c = c / np.maximum(a[..., None], 1e-4)
        out = np.dstack([np.clip(c, 0, 255), np.clip(a * 255, 0, 255)]).round().astype(np.uint8)
        out[out[..., 3] == 0] = 0
        return out


# hand parts in wrist coordinates, fingers pointing to -y: (start, end, r0, r1)
# chunky vinyl proportions, matched to the figurine's own fists
PALM = [(-82, -40), (-98, -135), (-70, -180), (70, -180), (98, -135), (82, -40), (45, 0), (-45, 0)]


def fist_fingers(skip):
    xs = (-64, -22, 24, 68)
    return [((x, -125), (x * 1.04, -185), 37, 34) for i, x in enumerate(xs) if i not in skip]


HANDS = {
    "open": [((-66, -145), (-112, -236), 40, 35), ((-24, -165), (-36, -275), 41, 37),
             ((28, -165), (40, -272), 41, 37), ((68, -145), (108, -228), 37, 33),
             ((-70, -80), (-156, -140), 46, 36)],
    "palm": [((-58, -155), (-70, -234), 39, 33), ((-12, -170), (-18, -258), 40, 35),
             ((36, -168), (44, -250), 40, 35), ((72, -140), (90, -214), 36, 31),
             ((-70, -70), (-146, -154), 45, 35)],
    "point": fist_fingers({0}) + [((-58, -150), (-66, -292), 43, 36), ((-80, -68), (30, -122), 47, 38)],
    "victory": fist_fingers({0, 1}) + [((-56, -155), (-100, -292), 41, 34), ((-4, -165), (26, -298), 41, 34),
                                       ((-80, -68), (30, -122), 47, 38)],
}


def rot(p, deg, at, scale):
    t = np.radians(deg)
    x, y = p[0] * scale, p[1] * scale
    return (at[0] + x * np.cos(t) - y * np.sin(t), at[1] + x * np.sin(t) + y * np.cos(t))


def draw_hand(cv, wrist, kind, angle, k, skin):
    # thumb up on sideways hands, towards the head on raised ones
    side = 1 if wrist[0] > cv.centre else -1
    flip = 1 if angle > 45 else -1 if angle < -45 else side

    def at(p):
        return rot((p[0] * flip, p[1]), angle, wrist, k)

    fingers = HANDS[kind]
    thumb = fingers[-1]
    for s, e, r0, r1 in fingers[:-1]:
        cv.solid(cv.capsule(at(s), at(e), r0 * k, r1 * k), skin, r0 * k * 1.15, edge=0.35)
    palm = cv.mask([at(p) for p in PALM])
    palm = np.maximum(palm, cv.capsule(at((0, -20)), at((0, -105)), 76 * k, 92 * k))
    if kind in ("point", "victory"):  # curled fingers sit on top of the palm
        cv.solid(palm, skin, 70 * k, edge=0.3)
        for s, e, r0, r1 in fingers[:-1]:
            length = e[1] - s[1]
            if length > -100:
                cv.solid(cv.capsule(at((s[0], -118)), at((e[0], -176)), r0 * k, r1 * k), skin, r0 * k, edge=0.4)
    else:
        cv.solid(palm, skin, 80 * k, edge=0.18)
        cv.line([at((-42, -62)), at((-5, -88)), at((45, -112))], 6, skin * 0.62, 0.5)
    s, e, r0, r1 = thumb
    cv.solid(cv.capsule(at(s), at(e), r0 * k, r1 * k), skin, r0 * k * 1.2, edge=0.4)


def draw_arm(cv, up, shoulder, pose, k, cloth, skin, denim, sleeve=1.0):
    s, e, w = (np.array(p, np.float32) for p in (shoulder, pose["elbow"], pose["wrist"]))
    grain = 0.9 if denim else 0.25
    hand_k, k = k, k * sleeve
    d = (w - e) / np.linalg.norm(w - e)
    cuff0 = w - d * 58 * k
    neck = w - d * 22 * k
    cv.solid(cv.capsule(neck, w + d * 18 * k, 56 * k, 60 * k), skin, 60 * k)
    cv.solid(cv.capsule(e, neck, 100 * k, 88 * k), cloth, 100 * k, grain, edge=0.35)
    up.solid(up.capsule(s, e, 84 * k, 98 * k), cloth, 100 * k, grain)
    fore = cv.capsule(e + d * 20 * k, neck, 98 * k, 88 * k)
    cv.solid(fore, cloth, 98 * k, grain)
    band = cv.capsule(cuff0, neck, 94 * k, 94 * k)
    cv.solid(band, cloth * 1.04, 40 * k, grain, edge=0.35)
    n = np.array((-d[1], d[0]))
    for t, bend in ((0.18, 16), (0.34, -12)):
        c = e + (w - e) * t
        cv.line([c - n * 76 * k, c + d * bend * k, c + n * 76 * k], 9, cloth * 0.62, 0.55)
    if denim:
        for off in (-34, 34):
            cv.line([cuff0 + n * off * 2.6 * k, cuff0 + d * 2, cuff0 - n * off * 2.6 * k], 3, THREAD, 0.9, True)
        up.line([s - n * 62 * k, e - n * 62 * k], 3, THREAD, 0.9, True)
        cv.line([e - n * 62 * k, cuff0 - n * 46 * k], 3, THREAD, 0.9, True)
    draw_hand(cv, tuple(w + d * 8 * k), pose["hand"], pose["angle"], hand_k * 1.02, skin)


def over(base, layer):
    a = layer[..., 3:].astype(np.float32) / 255
    ba = base[..., 3:].astype(np.float32) / 255
    oa = a + ba * (1 - a)
    c = (layer[..., :3] * a + base[..., :3] * ba * (1 - a)) / np.maximum(oa, 1e-4)
    return np.dstack([c, oa * 255]).round().astype(np.uint8)


def smooth(pts, n=12):
    """Catmull-Rom curve through pts."""
    p = np.array([pts[0]] + list(pts) + [pts[-1]], float)
    out = []
    for i in range(1, len(p) - 2):
        a, b, c, d = p[i - 1:i + 3]
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(out + [p[-2]])


def build(name):
    c = CFG[name]
    o = OUTFIT[c["outfit"]]
    body = cv2.imread(os.path.join(root, c["body"]), -1)
    H, W = body.shape[:2]
    origin = o["origin"]
    out = os.path.join(root, "layers-gesture", name)
    os.makedirs(out, exist_ok=True)

    def img(p):
        return np.array(p, float) / 2 + origin

    def region(polys, grow):
        m = np.zeros((H, W), np.uint8)
        for p in polys:
            cv2.fillPoly(m, [np.round(img(p) * 8).astype(np.int32)], 255, cv2.LINE_AA, 3)
        return cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (grow, grow)))

    # the outfit config lists the thumbs-up (right) hand first
    hands = o["hands"]
    arm_r = region([o["sleeve_r"], hands[0]], 13)
    arm_l = region([o["sleeve_l"], hands[1]] + c.get("arm_l_extra", []), 13)

    def sample(p, r=7):
        x, y = img(p).astype(int)
        return np.median(body[y - r:y + r, x - r:x + r, :3].reshape(-1, 3), 0).astype(np.float32)

    cloth = np.mean([sample(p) for p in c["cloth"]], 0).astype(np.float32) * c.get("cloth_gain", 1.0)
    skin = sample(c["skin"], 12)

    # torso: remove both arms, then rebuild the flanks behind them
    both = np.maximum(arm_l, arm_r).astype(np.float32) / 255
    cv = Canvas(H, W, origin)
    lo, ro = smooth(c["torso_l"][1:-1]), smooth(c["torso_r"][1:-1])
    for side, curve in (("torso_l", lo), ("torso_r", ro)):
        inner = [c[side][-1], c[side][0]]
        cv.solid(cv.mask(list(curve) + inner), cloth, 110 if c["denim"] else 60, 0.9 if c["denim"] else 0.25)
    if c["denim"]:
        for curve, inset in ((lo, 22), (ro, -22)):
            cv.line(curve[8:-8] + (inset, 0), 3, THREAD, 0.9, True)
    flank = cv.image()
    if "extend" in c:  # plain shirt: carry the original shading sideways, row by row
        for side, x_crop, curve in zip((0, 1), c["extend"], (lo, ro)):
            x = int(x_crop / 2 + origin[0])
            column = np.median(body[:, x - 6:x + 7, :3], 1).astype(np.float32)
            column = cv2.GaussianBlur(column.reshape(H, 1, 3), (1, 0), sigmaX=0.1, sigmaY=3).reshape(H, 3)
            edge_x = np.interp(np.arange(H), curve[:, 1] / 2 + origin[1], curve[:, 0] / 2 + origin[0])
            xs = np.arange(W)[None, :]
            d = (xs - edge_x[:, None]) * (1 if side == 0 else -1)  # distance inside the outline
            shade = 0.62 + 0.38 * np.clip(d / 34, 0, 1) ** 0.5
            paint = np.clip(column[:, None, :] * shade[..., None], 0, 255)
            half = (xs < x) if side == 0 else (xs > x)
            half = np.broadcast_to(half, (H, W))
            flank[..., :3][half] = paint[half].astype(np.uint8)
    # smooth silhouette between shoulders and waist, no ragged leftovers of the arms
    outline = region([np.vstack([lo, ro[::-1]])], 1).astype(np.float32) / 255
    y0, y1 = (int(v / 2 + origin[1]) for v in c["clip_y"])
    band = np.zeros((H, W), np.float32)
    band[y0:y1] = 1
    soft = cv2.GaussianBlur(cv2.dilate(both, np.ones((9, 9), np.uint8)), (0, 0), 3)
    paint_a = np.maximum(soft, band * (1 - body[..., 3] / 255.0)) * outline * (flank[..., 3] / 255.0)
    original = body.copy()
    original[..., 3] = (original[..., 3] * (1 - band * (1 - outline))).round().astype(np.uint8)
    original[..., 3] = (original[..., 3] * (1 - both * (1 - outline))).round().astype(np.uint8)
    flank[..., 3] = (paint_a * 255).round().astype(np.uint8)
    torso = over(original, flank)
    torso[torso[..., 3] == 0] = 0

    rest = {}
    for side, m in (("l", arm_l), ("r", arm_r)):
        r = body.copy()
        r[..., 3] = (r[..., 3] * (m / 255.0)).round().astype(np.uint8)
        r[r[..., 3] == 0] = 0
        rest[side] = r

    def save(fname, im):
        cv2.imwrite(os.path.join(out, fname + ".png"), im)

    save("torso", torso)
    for side in "lr":
        save("rest_" + side, rest[side])
    tiles = [body, over(over(torso, rest["l"]), rest["r"])]
    for g, sides in c["poses"].items():
        uppers, fronts = [], []
        for side in "lr":
            if side in sides:
                cv, up = Canvas(H, W, origin), Canvas(H, W, origin)
                cv.centre = (c["sh_l"][0] + c["sh_r"][0]) / 2
                draw_arm(cv, up, c["sh_" + side], sides[side], c["scale"], cloth, skin, c["denim"], c.get("sleeve", 1.0))
                front, behind = cv.image(), up.image()
                save(g + "_" + side, front)
                save(g + "_" + side + "_up", behind)
                uppers.append(behind)
                fronts.append(front)
            else:
                fronts.append(rest[side])
        comp = np.zeros_like(torso)
        for layer in uppers + [torso] + fronts:
            comp = over(comp, layer)
        tiles.append(comp)
    flat = []
    for t in tiles:
        a = t[..., 3:] / 255.0
        flat.append((t[..., :3] * a + 120 * (1 - a)).astype(np.uint8))
    sheet = np.vstack([np.hstack(flat[:4]), np.hstack(flat[4:8])])
    cv2.imwrite(os.path.join(out, "preview.png"), cv2.resize(sheet, None, fx=0.4, fy=0.4, interpolation=cv2.INTER_AREA))
    print(name, "cloth", cloth.round().tolist(), "skin", skin.round().tolist())


for n in sys.argv[2:]:
    build(n)
