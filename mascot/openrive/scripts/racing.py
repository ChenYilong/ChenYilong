"""Red leather racing jacket, drawn over the same pattern pieces as the denim one.

Used by make_outfit.py ("style": "racing") and make_red.py. Coordinates are the 2x crop coordinates
of outfit.config.json. Reference photos: assets/mascot_red_*.
"""
import os
import cv2
import numpy as np

WHITE = np.array((238, 240, 242), np.float32)  # BGR
ZIP_DARK, ZIP_METAL = np.array((26, 24, 30), np.float32), np.array((170, 176, 184), np.float32)
CREST_PHOTO = "../assets/mascot_red_Aime-Leon-Dore-x-Porsche-Leather-Red-Jacket.webp"
CREST_OUTLINE = [(184, 350), (243, 343), (301, 350), (299, 440), (283, 481), (243, 510), (204, 481), (187, 440)]

# wordmark as polylines in a 1 x 1 box
ARC = lambda cx, cy, rx, ry, a0, a1: [(cx + rx * np.cos(t), cy + ry * np.sin(t)) for t in np.radians(np.linspace(a0, a1, 12))]
LETTERS = {
    "P": [[(0, 1), (0, 0), (0.75, 0)] + ARC(0.75, 0.27, 0.25, 0.27, -90, 90) + [(0, 0.54)]],
    "O": [[(0.25, 0), (0.75, 0)] + ARC(0.75, 0.5, 0.25, 0.5, -90, 90) + [(0.25, 1)] + ARC(0.25, 0.5, 0.25, 0.5, 90, 270)],
    "R": [[(0, 1), (0, 0), (0.75, 0)] + ARC(0.75, 0.27, 0.25, 0.27, -90, 90) + [(0, 0.54)], [(0.55, 0.54), (1, 1)]],
    "S": [[(1, 0), (0.25, 0)] + ARC(0.25, 0.25, 0.25, 0.25, 270, 90) + [(0.75, 0.5)] + ARC(0.75, 0.75, 0.25, 0.25, -90, 90) + [(0, 1)]],
    "C": [[(1, 0), (0.25, 0)] + ARC(0.25, 0.5, 0.25, 0.5, 270, 90) + [(1, 1)]],
    "H": [[(0, 0), (0, 1)], [(1, 0), (1, 1)], [(0, 0.5), (1, 0.5)]],
    "E": [[(1, 0), (0, 0), (0, 1), (1, 1)], [(0, 0.5), (0.8, 0.5)]],
}


def stripes(t):
    """rib knit across the band, t = 0..1: white stripes on red. -> True where white"""
    return ((t > 0.20) & (t < 0.40)) | ((t > 0.62) & (t < 0.82))


def crest(root, height):
    """the crest cut out of the reference photo, BGR + alpha, "height" pixels tall"""
    from PIL import Image
    photo = cv2.cvtColor(np.array(Image.open(os.path.join(root, CREST_PHOTO)).convert("RGB")), cv2.COLOR_RGB2BGR)
    m = np.zeros(photo.shape[:2], np.uint8)
    cv2.fillPoly(m, [np.array(CREST_OUTLINE, np.int32)], 255, cv2.LINE_AA)
    x, y, w, h = cv2.boundingRect(m)
    im = np.dstack([photo[y:y + h, x:x + w], m[y:y + h, x:x + w]]).astype(np.float32)
    im[..., :3] = np.clip((im[..., :3] - 8) * 1.18, 0, 255)  # the photo is dim
    return cv2.resize(im, (int(round(w * height / h)), int(height)), interpolation=cv2.INTER_AREA)


def decal(canvas, art, centre, angle=0.0):
    """alpha-composite "art" onto a float BGR image, turned "angle" degrees clockwise about its centre"""
    h, w = art.shape[:2]
    M = cv2.getRotationMatrix2D((w / 2, h / 2), -angle, 1.0)
    M[:, 2] += (centre[0] - w / 2, centre[1] - h / 2)
    warped = cv2.warpAffine(art, M, (canvas.shape[1], canvas.shape[0]))
    a = warped[..., 3:] / 255
    return canvas * (1 - a) + warped[..., :3] * a


def details(canvas, cover, c, red, fabric, mask, root, S=2):
    """Everything on top of the four leather panels. fabric() and mask() draw on the caller's canvas."""
    h, w = cover.shape
    out = canvas
    lines = np.zeros((h, w), np.float32)

    def stroke(layer, pts, width, value=1.0):
        m = np.zeros((h, w), np.uint8)
        cv2.polylines(m, [np.round(np.array(pts, float) * 8).astype(np.int32)], False, 255, width, cv2.LINE_AA, 3)
        return np.maximum(layer, m.astype(np.float32) / 255 * value)

    def put(color, a):
        nonlocal out
        a = a[..., None]
        out = out * (1 - a) + color * a

    # leather seams: yoke, sleeve panels and slanted welt pockets, each a dark groove with a lit lip
    seams = [[(330, 215), (470, 232), (600, 262)], [(760, 262), (900, 232), (990, 215)],
             [(410, 470), (470, 590)], [(940, 470), (880, 590)]]
    for p in seams:
        lines = stroke(lines, p, 4)
    put(np.array((12, 8, 70), np.float32), lines * cover * 0.75)
    put(np.array((120, 110, 250), np.float32), np.roll(lines, -4, 0) * cover * 0.22)
    # soft folds in glossy leather
    for p in c["jacket_creases"]:
        dark = cv2.GaussianBlur(stroke(np.zeros((h, w), np.float32), p, 12), (0, 0), 6)
        put(np.array((10, 6, 60), np.float32), dark * cover * 0.55)
        put(np.array((130, 120, 255), np.float32), np.roll(dark, -12, 0) * cover * 0.45)
    # zip tape and teeth down both open fronts
    for p in c["plackets"]:
        put(ZIP_DARK, stroke(np.zeros((h, w), np.float32), p, 16) * cover)
        pts = np.array(p, float)
        seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
        teeth = np.zeros((h, w), np.uint8)
        for d in np.arange(4, seg[-1], 9):
            cv2.circle(teeth, (int(np.interp(d, seg, pts[:, 0])), int(np.interp(d, seg, pts[:, 1]))), 3, 255, -1, cv2.LINE_AA)
        put(ZIP_METAL, teeth.astype(np.float32) / 255 * cover)
    # wordmark, split by the open front
    letters = np.zeros((h, w), np.float32)
    for text, x in (("POR", 432), ("SCHE", 756)):
        for i, ch in enumerate(text):
            for line in LETTERS[ch]:
                letters = stroke(letters, [(x + i * 46 + px * 35, 298 + py * 36) for px, py in line], 9)
    put(WHITE, letters * cover)
    # striped rib hem and cuffs
    wrist = None
    for poly in c["bands"] + c["cuffs"]:
        m = mask(poly)
        if np.mean(np.array(poly)[:, 0]) > 900 and poly in c["cuffs"]:
            # raised thumbs-up arm: the cuff wraps the wrist, so its stripes follow the hand outline
            hand = (mask(c["hands"][0]) > 0.5).astype(np.uint8)
            wrist = (m, cv2.distanceTransform(1 - hand, cv2.DIST_L2, 5))
            continue
        pts = np.array(poly, float)
        ys, xs = np.nonzero(m > 0.01)
        cols = np.arange(xs.min(), xs.max() + 1)
        inside = m[:, cols] > 0.5
        top = np.where(inside.any(0), inside.argmax(0), ys.min()).astype(float)
        bottom = np.where(inside.any(0), h - 1 - inside[::-1].argmax(0), ys.max()).astype(float)
        yy = np.arange(h)[:, None]
        t = (yy - top[None, :]) / np.maximum(bottom - top, 1)[None, :]
        band = np.where(stripes(t)[..., None], WHITE, red * 0.92)
        rib = 1 - 0.14 * ((cols // 7) % 2)[None, :, None]
        shade = (1.0 - 0.30 * np.clip(np.abs(t - 0.45) * 2 - 0.3, 0, 1))[..., None]
        cover[:] = np.maximum(cover, m)
        a = m[:, cols][..., None]
        out[:, cols] = out[:, cols] * (1 - a) + band * rib * shade * a
    if wrist:
        m, d = wrist
        t = np.clip(d / 70, 0, 1)
        band = np.where(stripes(t)[..., None], WHITE, red * 0.92) * (1.0 - 0.28 * np.clip(t * 2 - 1, 0, 1))[..., None]
        m = m * (d < 74)
        cover[:] = np.maximum(cover, m)
        out = out * (1 - m[..., None]) + band * m[..., None]
    # folded collar
    for poly in c["collar"]:
        m = mask(poly)
        cover[:] = np.maximum(cover, m)
        shadow = cv2.GaussianBlur(np.roll(m, 8, 0), (0, 0), 6)
        put(np.array((8, 4, 40), np.float32), shadow * (1 - m) * cover * 0.6)
        edge = stroke(np.zeros((h, w), np.float32), poly + [poly[0]], 4)
        d = cv2.distanceTransform((m > 0.5).astype(np.uint8), cv2.DIST_L2, 5)
        lift = 0.72 + 0.36 * np.clip(d / 26, 0, 1)
        put(np.clip(red * lift[..., None], 0, 255), m)
        put(np.array((14, 8, 80), np.float32), edge * 0.8)
    # crest on the viewer-right upper sleeve
    art = crest(root, 104)
    spot = np.zeros((h, w, 4), np.float32)
    y0, x0 = 196, 1036
    spot[y0:y0 + art.shape[0], x0:x0 + art.shape[1]] = art
    a = (spot[..., 3] / 255 * cover)[..., None]
    out = out * (1 - a) + spot[..., :3] * a
    return out
