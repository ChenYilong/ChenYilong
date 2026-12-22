"""Paint a denim jacket, white V-neck tee and jeans over the body layer.

usage: imgvenv/bin/python -I make_outfit.py <openrive dir> [entry ...]
Reads each character's body.png (never modifies it) and writes
layers-denim/<name>/body.png (or the entry's "out" dir).
Optional entry keys: "jacket" [r,g,b] colour, "pants": "plain" (white, no detail). Alpha, head, hands and shoes stay unchanged.
All coordinates are 2x crop coordinates: image = point / 2 + origin.
Generic trucker-jacket design: no brand tab, patch or lettering.
"""
import json, os, sys
import cv2
import numpy as np

root = sys.argv[1]
sys.path.insert(0, os.path.join(root, "scripts"))
import racing
cfg = json.load(open(os.path.join(root, "scripts/outfit.config.json")))
S = 2  # supersampling


def bgr(r, g, b):
    return np.array((b, g, r), np.float32)


JACKET, JEANS, TEE = bgr(78, 116, 160), bgr(48, 74, 114), bgr(240, 239, 236)
WHITE = bgr(246, 246, 244)
THREAD, COPPER = bgr(212, 154, 78), bgr(178, 112, 72)
LIGHT = np.array((-0.45, -0.55, 0.70), np.float32)
LIGHT /= np.linalg.norm(LIGHT)


def paint(name, c):
    src = cv2.imread(os.path.join(root, c["body"]), -1)
    H, W = src.shape[:2]
    ox, oy = c["origin"]
    jacket = bgr(*c["jacket"]) if "jacket" in c else JACKET
    x1, y1 = min(W, ox + c["size"][0] // 2), min(H, oy + c["size"][1] // 2)
    crop = src[oy:y1, ox:x1].astype(np.float32)
    h, w = (y1 - oy) * S, (x1 - ox) * S
    base = cv2.resize(crop[..., :3], (w, h), interpolation=cv2.INTER_CUBIC)
    canvas = base.copy()
    cover = np.zeros((h, w), np.float32)
    rng = np.random.default_rng(7)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    grain = cv2.GaussianBlur(rng.normal(0, 1, (h, w)).astype(np.float32), (0, 0), 1.0)
    twill = np.sin((xx + yy * 1.7) * 0.9) * 0.35 + grain * 1.6

    def mask(pts):
        m = np.zeros((h, w), np.uint8)
        cv2.fillPoly(m, [np.round(np.array(pts, float) * 8).astype(np.int32)], 255, cv2.LINE_AA, 3)
        return m.astype(np.float32) / 255

    def blend(color, a):
        nonlocal canvas
        a = a[..., None]
        canvas = canvas * (1 - a) + color * a

    def fabric(m, color, radius, texture=5.0, depth=1.0):
        """Fill m as a rounded vinyl part lit from the upper left."""
        nonlocal cover
        d = cv2.distanceTransform((m > 0.5).astype(np.uint8), cv2.DIST_L2, 5)
        t = np.clip(d / radius, 0, 1)
        height = cv2.GaussianBlur(np.sqrt(1 - (1 - t) ** 2) * radius * depth, (0, 0), 7)
        gx = cv2.Sobel(height, cv2.CV_32F, 1, 0, ksize=3) / 8
        gy = cv2.Sobel(height, cv2.CV_32F, 0, 1, ksize=3) / 8
        n = np.dstack([-gx, -gy, np.ones_like(gx)])
        n /= np.linalg.norm(n, axis=2, keepdims=True)
        lam = np.clip(n @ LIGHT, 0, 1)
        shade = 0.40 + 0.80 * lam
        spec = np.clip(n @ LIGHT, 0, 1) ** 14 * 26
        col = color * shade[..., None] + (spec + twill * texture)[..., None]
        blend(np.clip(col, 0, 255), m)
        cover = np.maximum(cover, m)

    def stroke(pts, width, color, alpha=1.0, soft=0.0, clip=None):
        """Draw a polyline, working only inside its bounding box."""
        pts = np.array(pts, float)
        pad = int(width + 4 * soft) + 3
        x0, y0 = np.maximum(pts.min(0).astype(int) - pad, 0)
        x1, y1 = np.minimum(pts.max(0).astype(int) + pad, (w, h))
        if x1 <= x0 or y1 <= y0:
            return
        m = np.zeros((y1 - y0, x1 - x0), np.uint8)
        cv2.polylines(m, [np.round((pts - (x0, y0)) * 8).astype(np.int32)], False, 255, width, cv2.LINE_AA, 3)
        m = m.astype(np.float32) / 255
        if soft:
            m = cv2.GaussianBlur(m, (0, 0), soft)
        area = (slice(y0, y1), slice(x0, x1))
        a = (m * alpha * (cover if clip is None else clip)[area])[..., None]
        canvas[area] = canvas[area] * (1 - a) + color * a

    def dashes(pts, width=3, on=11, off=6):
        pts = np.array(pts, float)
        seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
        for s in np.arange(0, seg[-1], on + off):
            t = np.linspace(s, min(s + on, seg[-1]), 4)
            p = np.stack([np.interp(t, seg, pts[:, 0]), np.interp(t, seg, pts[:, 1])], 1)
            stroke(p, width, THREAD, 0.95)

    def offset(pts, d):
        pts = np.array(pts, float)
        t = np.gradient(pts, axis=0)
        t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-9
        return pts + np.stack([-t[:, 1], t[:, 0]], 1) * d

    def dense(pts, step=6):
        pts = np.array(pts, float)
        out = [pts[0]]
        for a, b in zip(pts[:-1], pts[1:]):
            n = max(int(np.linalg.norm(b - a) / step), 1)
            out += [a + (b - a) * i / n for i in range(1, n + 1)]
        return np.array(out)

    def seam(pts, stitch=(7,)):
        p = dense(pts)
        stroke(p, 8, bgr(10, 18, 34), 0.45, soft=2.5)
        stroke(p, 3, bgr(18, 30, 52), 0.85)
        stroke(offset(p, -3), 3, bgr(170, 200, 232), 0.28, soft=1.0)  # washed ridge
        for d in stitch:
            dashes(offset(p, d))

    def crease(pts, dark=0.38, width=13):
        p = dense(pts)
        stroke(p, width, bgr(6, 12, 24), dark, soft=width / 2.2)
        stroke(offset(p, -width * 0.8), width, bgr(160, 192, 228), dark * 0.55, soft=width / 2.2)

    def panel(pts, color, radius, drop=6):
        """A raised piece (collar, pocket flap, band) with a soft cast shadow."""
        m = mask(pts)
        shadow = cv2.GaussianBlur(np.roll(np.roll(m, drop, 0), drop // 3, 1), (0, 0), 5)
        blend(bgr(6, 12, 24), shadow * (1 - m) * cover * 0.45)
        fabric(m, color, radius, depth=0.8)
        loop = dense(list(pts) + [pts[0]])
        stroke(loop, 3, bgr(18, 30, 52), 0.7)
        inner = cv2.erode((m > 0.5).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15)))
        for cnt in cv2.findContours(inner, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0]:
            if len(cnt) > 20:
                dashes(np.r_[cnt[:, 0], cnt[:1, 0]])

    def button(x, y, r=13):
        shadow = np.zeros((h, w), np.float32)
        cv2.circle(shadow, (int(x + 3), int(y + 4)), r, 1.0, -1, cv2.LINE_AA)
        blend(bgr(6, 12, 24), cv2.GaussianBlur(shadow, (0, 0), 3) * 0.55)
        rr = np.hypot(xx - x, yy - y)
        disc = np.clip(r - rr + 0.5, 0, 1)
        lit = np.clip(1 - np.hypot(xx - (x - r * 0.35), yy - (y - r * 0.4)) / (r * 1.7), 0, 1)
        col = COPPER * (0.55 + 0.9 * lit)[..., None] + (lit ** 4 * 90)[..., None]
        ring = np.clip(1.5 - np.abs(rr - r * 0.55), 0, 1)
        col = col * (1 - 0.35 * ring[..., None])
        blend(np.clip(col, 0, 255), disc)

    # --- hands: traced outline refined by GrabCut, always painted back on top
    keep = np.zeros((h, w), np.float32)
    bg8 = np.clip(base, 0, 255).astype(np.uint8)
    for hand in c["hands"]:
        m = (mask(hand) > 0.5).astype(np.uint8)
        k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (21, 21))
        gc = np.full((h, w), cv2.GC_BGD, np.uint8)
        gc[cv2.dilate(m, k) > 0] = cv2.GC_PR_BGD
        gc[m > 0] = cv2.GC_PR_FGD
        gc[cv2.erode(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (41, 41))) > 0] = cv2.GC_FGD
        cv2.setRNGSeed(3)
        cv2.grabCut(bg8, gc, None, np.zeros((1, 65)), np.zeros((1, 65)), 6, cv2.GC_INIT_WITH_MASK)
        fg = np.isin(gc, (cv2.GC_FGD, cv2.GC_PR_FGD)).astype(np.uint8)
        # warm skin only, so cuff and shirt pixels inside the outline are repainted
        b, g, r = base[..., 0], base[..., 1], base[..., 2]
        skin = ((r - b > c["skin_rb"]) & (g - b > c.get("skin_gb", 8)) & (r > 60)).astype(np.uint8)
        fg &= cv2.morphologyEx(skin, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
        fg = cv2.morphologyEx(fg, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
        keep = np.maximum(keep, cv2.GaussianBlur(fg.astype(np.float32), (0, 0), 1.2))

    # --- jeans, or plain white trousers
    if c.get("pants") == "plain":
        # the old navy trousers reach past the traced outline; take those pixels too
        m = mask(c["jeans"])
        near = cv2.dilate((m > 0.5).astype(np.uint8), np.ones((61, 61), np.uint8))
        b, r = base[..., 0], base[..., 2]
        navy = ((b - r > 14) & (r < 120)).astype(np.uint8) & near
        navy |= (base.max(axis=2) < 70).astype(np.uint8) & cv2.dilate((m > 0.5).astype(np.uint8), np.ones((17, 17), np.uint8))
        navy = cv2.dilate(navy, np.ones((7, 7), np.uint8)).astype(np.float32)
        # never below the hem, so the shoes stay as they were
        low = np.where((m > 0.5).any(0), h - 1 - np.argmax(m[::-1] > 0.5, axis=0), 0).astype(np.float32)
        low = cv2.dilate(low[None, :], np.ones((1, 61), np.uint8))[0]
        navy[yy > low[None, :] + 2] = 0
        union = cv2.morphologyEx(np.maximum(m, navy), cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
        fabric(union, WHITE, 60, texture=0.6, depth=0.8)
    else:
        fabric(mask(c["jeans"]), JEANS, 85)
        for p in c["jeans_creases"]:
            crease(p)
        for p in c["jeans_fades"]:
            stroke(dense(p), 46, bgr(150, 184, 222), 0.22, soft=20)
        for p in c["jeans_seams"]:
            seam(p, (7, 14))
        for p in c["hems"]:
            panel(p, JEANS * 1.12, 26)
        panel(c["waist"], JEANS * 1.06, 18)
        for x, y in c["waist_buttons"]:
            button(x, y, 12)

    # --- tee under the open jacket
    tee = mask(c["tee"])
    fabric(tee, TEE, 70, texture=1.2, depth=0.7)
    for p in c["tee_creases"]:
        stroke(dense(p), 15, bgr(150, 150, 158), 0.35, soft=7)
    stroke(dense(c["tee_neck"]), 13, bgr(212, 210, 206), 1.0)
    stroke(offset(dense(c["tee_neck"]), 8), 3, bgr(150, 148, 146), 0.7)

    # --- jacket: two front halves and two sleeves
    for key, radius in (("torso_l", 70), ("torso_r", 70), ("sleeve_l", 62), ("sleeve_r", 62)):
        m = mask(c[key])
        edge = cv2.GaussianBlur(np.roll(m, 5, 0), (0, 0), 6)
        blend(bgr(6, 12, 24), edge * (1 - m) * cover * 0.4)
        fabric(m, jacket, radius)
    if c.get("style") == "racing":
        canvas = racing.details(canvas, cover, c, jacket, fabric, mask, root)
    for p in [] if c.get("style") == "racing" else c["jacket_creases"]:
        crease(p)
    for p in [] if c.get("style") == "racing" else c["seams"]:
        seam(p)
    for p in [] if c.get("style") == "racing" else c["plackets"]:
        seam(p, (9, 17))
    for p in [] if c.get("style") == "racing" else c["bands"] + c["cuffs"]:
        panel(p, jacket * 0.95, 20)
    for p in [] if c.get("style") == "racing" else c["flaps"] + c["collar"]:
        panel(p, jacket * 1.08, 24)
    for x, y in [] if c.get("style") == "racing" else c["buttons"]:
        button(x, y)

    # --- soft contact shadows under the chin and around the hands
    chin = cv2.GaussianBlur(mask(c["chin"]), (0, 0), 16)
    blend(bgr(20, 14, 16), chin * cover * 0.5)
    cast = cv2.GaussianBlur(np.roll(np.roll(keep, 10, 0), -4, 1), (0, 0), 7)
    blend(bgr(6, 12, 24), cast * cover * 0.45)

    cover = cover * (1 - keep) * (1 - mask(c["protect"]))
    a = cover[..., None]
    rgb = cv2.resize((canvas * a).astype(np.float32), (x1 - ox, y1 - oy), interpolation=cv2.INTER_AREA)
    a = cv2.resize(a.astype(np.float32), (x1 - ox, y1 - oy), interpolation=cv2.INTER_AREA)[..., None]
    a[a < 1 / 255] = 0
    mixed = rgb + crop[..., :3] * (1 - a)
    out = src.copy()
    region = out[oy:y1, ox:x1]
    change = (a[..., 0] > 0) & (region[..., 3] > 0)
    region[..., :3][change] = np.clip(mixed + 0.5, 0, 255).astype(np.uint8)[change]
    assert np.array_equal(out[..., 3], src[..., 3])
    d = os.path.join(root, c.get("out", "layers-denim/" + name))
    os.makedirs(d, exist_ok=True)
    cv2.imwrite(os.path.join(d, "body.png"), out, [cv2.IMWRITE_PNG_COMPRESSION, 9])
    changed = np.any(out != src, axis=2)
    ys, xs = np.where(changed)
    print(name, "changed", int(changed.sum()), "bbox", xs.min(), ys.min(), xs.max(), ys.max())


for name in sys.argv[2:] or cfg:
    c = cfg[name]
    paint(name, c)
