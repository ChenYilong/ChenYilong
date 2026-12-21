"""Art for the jointed arm rig: sleeve segments textured from the original sleeve,
hands shaded with the original hand's colour ramp, and the original arms as cut-outs.

usage: imgvenv/bin/python -I make_rig.py <openrive dir> <character> [...]
Needs layers-gesture/<character>/torso.png (make_gestures.py). Writes layers-rig/<character>/.
Images are in artboard pixels; config points are the 2x crop coordinates of outfit.config.json.
"""
import json, os, sys
import cv2
import numpy as np

root = sys.argv[1]
CFG = json.load(open(os.path.join(root, "scripts/rig.config.json")))
OLD = json.load(open(os.path.join(root, "scripts/gesture.config.json")))
OUTFIT = json.load(open(os.path.join(root, "scripts/outfit.config.json")))
LIGHT = np.array((-0.45, -0.55, 0.70), np.float32)
LIGHT /= np.linalg.norm(LIGHT)
SS = 2  # supersampling relative to artboard pixels
HAND_SCALE = 1.0

# hand parts in wrist coordinates (2x crop units), fingers to -y: (start, end, r0, r1)
PALM = [(-84, -30), (-100, -135), (-72, -182), (72, -182), (100, -135), (84, -30), (46, 6), (-46, 6)]


def curled(skip=()):
    xs = (-66, -22, 24, 68)
    return [((x, -128), (x * 1.04, -186), 38, 34) for i, x in enumerate(xs) if i not in skip]


THUMB_ACROSS = ((-86, -70), (26, -122), 46, 37)
HANDS = {
    "open": [((-64, -150), (-110, -240), 40, 33), ((-24, -170), (-36, -280), 41, 35), ((28, -170), (40, -276), 41, 35),
             ((70, -148), (108, -228), 37, 31), ((-70, -80), (-156, -142), 46, 34)],
    "palm": [((-58, -160), (-70, -238), 39, 32), ((-14, -175), (-20, -262), 40, 34), ((34, -172), (40, -254), 40, 34),
             ((74, -145), (90, -216), 36, 30), ((-70, -70), (-148, -156), 45, 34)],
    "point": curled({0}) + [((-58, -150), (-66, -292), 43, 33), THUMB_ACROSS],
    "victory": curled({0, 1}) + [((-56, -158), (-102, -296), 41, 32), ((-4, -170), (28, -302), 41, 32), THUMB_ACROSS],
    "chin": curled() + [((-68, -104), (-56, -212), 48, 39)],  # loose fist, short thumb up under the chin
    "cup": [((-58, -165), (-44, -262), 40, 31), ((-14, -180), (4, -280), 41, 32), ((32, -176), (52, -268), 40, 31),
            ((74, -150), (94, -228), 36, 28), ((-78, -75), (-122, -168), 44, 32)],
    "tap": curled({0}) + [((-58, -150), (-62, -288), 42, 31), THUMB_ACROSS],
}


def capsule(shape, p, q, r0, r1):
    m = np.zeros(shape, np.uint8)
    p, q = np.array(p, float), np.array(q, float)
    for t in np.linspace(0, 1, 48):
        c = p + (q - p) * t
        cv2.circle(m, tuple(np.round(c * 8).astype(int)), int(round((r0 + (r1 - r0) * t) * 8)), 255, -1, cv2.LINE_AA, 3)
    return m.astype(np.float32) / 255


def dome(m, radius):
    d = cv2.distanceTransform((m > 0.5).astype(np.uint8), cv2.DIST_L2, 5)
    t = np.clip(d / max(radius, 1), 0, 1)
    return np.sqrt(1 - (1 - t) ** 2) * radius


def build_hand(kind, ramp):
    """Height field with stacked parts, lit once, then mapped onto the original hand's tones."""
    size, o = 1000 * SS // 2, np.array((250, 390), float)  # wrist position in 2x-crop units
    shape = (size, size)
    px = lambda p: (np.array(p, float) * (HAND_SCALE * (1.3 if kind == "front" else 1.0)) + o) * SS / 2
    scale = HAND_SCALE * (1.3 if kind == "front" else 1.0)
    k = scale * SS / 2
    height, alpha, occl = np.zeros(shape, np.float32), np.zeros(shape, np.float32), np.ones(shape, np.float32)

    def part(m, radius, z, shadow=0.32):
        nonlocal height, alpha, occl
        ring = cv2.GaussianBlur(m, (0, 0), 7 * SS / 2)
        occl = occl * (1 - np.clip(ring * 1.8, 0, 1) * (1 - m) * alpha * shadow)
        occl = occl * (1 - m) + m
        height = height * (1 - m) + np.maximum(height * 0.6, dome(m, radius) + z * k) * m
        alpha = alpha * (1 - m) + m

    if kind == "front":  # seen head-on: index fingertip pointing at the viewer
        part(capsule(shape, px((0, 10)), px((0, -70)), 70 * k, 90 * k), 80 * k, 0)
        part(capsule(shape, px((0, -110)), px((0, -125)), 112 * k, 112 * k), 100 * k, 6)
        for i, x in enumerate((-48, 14, 70)):
            part(capsule(shape, px((x, -96)), px((x + 8, -46)), 38 * k, 34 * k), 36 * k, 40 + i)
        part(capsule(shape, px((-98, -150)), px((-40, -96)), 44 * k, 36 * k), 40 * k, 55)
        part(capsule(shape, px((-20, -168)), px((-20, -172)), 60 * k, 60 * k), 58 * k, 105, 0.45)
    else:
        parts = HANDS[kind]
        fingers, thumb = parts[:-1], parts[-1]
        fist = kind in ("point", "victory", "chin", "tap")
        palm = np.zeros(shape, np.uint8)
        cv2.fillPoly(palm, [np.round(np.array([px(p) for p in PALM]) * 8).astype(np.int32)], 255, cv2.LINE_AA, 3)
        palm = np.maximum(palm.astype(np.float32) / 255, capsule(shape, px((0, -15)), px((0, -108)), 78 * k, 94 * k))
        if not fist:
            for s, e, r0, r1 in fingers:
                part(capsule(shape, px(s), px(e), r0 * k, r1 * k), r0 * k, 0)
        part(palm, 82 * k, 0, 0.16)
        if fist:
            for s, e, r0, r1 in fingers:
                if e[1] > -200:  # curled: knuckle roll over the palm
                    part(capsule(shape, px((s[0], -126)), px((e[0], -180)), r0 * k, r1 * k), r0 * k, 30)
                else:  # extended
                    part(capsule(shape, px(s), px(e), r0 * k, r1 * k), r0 * k, 22)
        s, e, r0, r1 = thumb
        part(capsule(shape, px(s), px(e), r0 * k, r1 * k), r0 * k, 48)
    soft = cv2.GaussianBlur(height, (0, 0), 3.2 * SS / 2)
    gx, gy = cv2.Sobel(soft, cv2.CV_32F, 1, 0, ksize=3) / 8, cv2.Sobel(soft, cv2.CV_32F, 0, 1, ksize=3) / 8
    n = np.dstack([-gx, -gy, np.ones_like(gx)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    value = np.clip(n @ LIGHT, 0, 1) * cv2.GaussianBlur(occl, (0, 0), 2.0)
    inside = alpha > 0.5
    order = np.sort(value[inside])
    rank = np.interp(value, order[:: max(1, len(order) // 512)], np.linspace(0, len(ramp) - 1, len(order[:: max(1, len(order) // 512)])))
    col = ramp[np.clip(rank.round().astype(int), 0, len(ramp) - 1)]
    noise = cv2.GaussianBlur(np.random.default_rng(3).normal(0, 1, shape).astype(np.float32), (0, 0), 1.2)
    col = col + (noise * 3.0)[..., None]
    return col, alpha, px((0, 0))


def shrink(col, a, pivot, turn=False):
    """premultiplied 2x supersample -> artboard-pixel BGRA cropped, plus pivot in that image."""
    if turn:  # draw pointing up, store pointing +x (thumb to -y)
        col, a = np.rot90(col, -1), np.rot90(a, -1)
        pivot = np.array((a.shape[1] - pivot[1], pivot[0]))
    ys, xs = np.nonzero(a > 0.004)
    x0, y0 = max(int(xs.min()) - 4, 0) // SS * SS, max(int(ys.min()) - 4, 0) // SS * SS
    x1, y1 = (int(xs.max()) + 4 + SS) // SS * SS, (int(ys.max()) + 4 + SS) // SS * SS
    col, a = col[y0:y1, x0:x1], a[y0:y1, x0:x1]
    w, h = a.shape[1] // SS, a.shape[0] // SS
    am = cv2.resize(a, (w, h), interpolation=cv2.INTER_AREA)
    cm = cv2.resize(col * a[..., None], (w, h), interpolation=cv2.INTER_AREA) / np.maximum(am[..., None], 1e-4)
    out = np.dstack([np.clip(cm, 0, 255), am * 255]).round().astype(np.uint8)
    out[out[..., 3] == 0] = 0
    return out, ((pivot[0] - x0) / SS, (pivot[1] - y0) / SS)


def build(name):
    c, o = CFG[name], OUTFIT[OLD[name]["outfit"]]
    body = cv2.imread(os.path.join(root, OLD[name]["body"]), -1)
    torso = cv2.imread(os.path.join(root, "layers-gesture", name, "torso.png"), -1)
    H, W = body.shape[:2]
    origin = np.array(o["origin"], float)
    img = lambda p: np.array(p, float) / 2 + origin
    out = os.path.join(root, "layers-rig", name)
    os.makedirs(out, exist_ok=True)
    meta = {}

    def save(key, im, pivot):
        cv2.imwrite(os.path.join(out, key + ".png"), im)
        meta[key] = [float(pivot[0]), float(pivot[1])]

    def region(polys):
        m = np.zeros((H, W), np.uint8)
        for p in polys:
            cv2.fillPoly(m, [np.round(img(p) * 8).astype(np.int32)], 255, cv2.LINE_AA, 3)
        return m

    # original arms: every body pixel the armless torso does not reproduce
    hands = o["hands"]  # thumbs-up (right) hand first
    changed = (np.abs(body.astype(int) - torso.astype(int)).max(2) > 1) & ((body[..., 3] > 0) | (torso[..., 3] > 0))
    mid = int(img((np.mean([c["rest"][s]["sh"][0] for s in "lr"]), 0))[0])
    for side, hand_poly, sleeve in (("l", hands[1], o["sleeve_l"]), ("r", hands[0], o["sleeve_r"])):
        half = np.zeros((H, W), bool)
        half[:, :mid] = side == "l"
        half[:, mid:] = side == "r"
        own = changed & half
        cut = body.copy()
        cut[~own] = 0
        cv2.imwrite(os.path.join(out, "rest_%s.png" % side), cut)  # full artboard size
        # the original hand on its own, pivot at the wrist
        m = cv2.dilate(region([hand_poly]), np.ones((7, 7), np.uint8))
        h = body.copy()
        h[..., 3] = (h[..., 3] * (m / 255.0)).round().astype(np.uint8)
        h[h[..., 3] == 0] = 0
        ys, xs = np.nonzero(h[..., 3])
        x0, y0 = xs.min() - 1, ys.min() - 1
        w = img(c["rest"][side]["wrist"])
        save("hand_orig_" + side, h[y0:ys.max() + 2, x0:xs.max() + 2], w - (x0, y0))

    def sample_sleeve(tex_axis, radius_crop, sleeve_poly, flat=0.0):
        p0, p1 = img(tex_axis[0]), img(tex_axis[1])
        length = np.linalg.norm(p1 - p0)
        d = (p1 - p0) / length
        n = np.array((-d[1], d[0]))
        r = int(round(radius_crop / 2))
        ss, us = np.meshgrid(np.arange(int(length)), np.arange(-r, r + 1))
        mx = (p0[0] + d[0] * ss + n[0] * us).astype(np.float32)
        my = (p0[1] + d[1] * ss + n[1] * us).astype(np.float32)
        strip = cv2.remap(body, mx, my, cv2.INTER_LINEAR).astype(np.float32)
        mask = cv2.remap(cv2.erode(region([sleeve_poly]), np.ones((5, 5), np.uint8)), mx, my, cv2.INTER_NEAREST) > 128
        mask &= strip[..., 3] > 250
        for j in range(strip.shape[1]):  # fill holes across the tube from the nearest sleeve pixel
            ok = np.nonzero(mask[:, j])[0]
            if len(ok):
                near = ok[np.abs(np.arange(2 * r + 1)[:, None] - ok[None, :]).argmin(1)]
                strip[:, j] = strip[near, j]
        good = np.nonzero(mask.sum(0) > r)[0]
        band = strip[:, good[(good > length * 0.22) & (good < length * 0.74)], :3]
        cuff = strip[:, good[good > good.max() - int(length * 0.15)], :3] if c["cuff_tex"] else None
        lit_up = band[r + 1:].mean() >= band[:r].mean()
        if not lit_up:  # make +y the lit side
            band = band[::-1]
            cuff = None if cuff is None else cuff[::-1]
        # even out the profile so the far side is shaded like a tube, not like the jacket seam
        u = np.abs(np.arange(-r, r + 1)) / r
        rim = (0.55 + 0.45 * np.sqrt(np.clip(1 - u ** 2, 0, 1)) ** 0.6)[:, None, None]
        mean_row = band.mean((0, 1))
        band = band * 0.8 + mean_row * rim * 0.2
        # "flat": drop along-arm detail that mirrored tiling would turn into zig-zags
        band = band * (1 - flat) + band.mean(1, keepdims=True) * flat
        return band * c.get("gain", 1.0), cuff, r

    def segment(length_px, radius, with_cuff, band, cuff):
        pad = radius + 2
        wlen = int(round(length_px))
        size = (2 * radius + 5, wlen + 2 * pad)
        a = capsule((size[0] * SS, size[1] * SS), (pad * SS, (radius + 2) * SS), ((pad + wlen) * SS, (radius + 2) * SS), radius * SS, radius * SS)
        a = cv2.resize(a, (size[1], size[0]), interpolation=cv2.INTER_AREA)
        tile = np.concatenate([band, band[:, ::-1]], 1)
        tex = np.tile(tile, (1, size[1] // tile.shape[1] + 2, 1))[:, : size[1]]
        if with_cuff:
            end = pad + wlen + radius // 3
            if cuff is not None:
                cw = cuff.shape[1]
                tex[:, max(end - cw, 0):end] = cuff[:, -min(cw, end):]
                tex[:, end:] = cuff[:, -1:]
            else:
                tex[:, end - 34:] *= 0.97
                for off in range(end - 34, end, 6):  # ribbed cuff
                    tex[:, off:off + 2] *= 0.88
        tex = cv2.resize(tex, (size[1], size[0]))
        yy, xx = np.mgrid[0:size[0], 0:size[1]].astype(np.float32)
        cy = radius + 2
        dist = np.hypot(xx - np.clip(xx, pad, pad + wlen), yy - cy)
        side_shade = 1 - c.get("shade", 0.34) * np.clip((dist / radius - 0.55) / 0.45, 0, 1) ** 1.5
        under = np.where(yy < cy, 1 - c.get("shade", 0.34) * 0.4 * np.clip((cy - yy) / radius, 0, 1), 1.0)
        tex = tex * (side_shade * under)[..., None]
        im = np.dstack([np.clip(tex, 0, 255), a * 255]).round().astype(np.uint8)
        im[im[..., 3] == 0] = 0
        return im, (pad, cy)

    seg_len = {}
    for side in "lr":
        own = side == "r" and "tex_r" in c
        band, cuff, r = sample_sleeve(c["tex_r" if own else "tex"], c.get("r_r", c["r"]) if side == "r" else c["r"],
                                      o["sleeve_r" if own else "sleeve_l"], c.get("flat_r", 0.0) if own else 0.0)
        lens = {"up": [], "fore": []}
        for pose in [p[side] for p in c["poses"].values() if side in p]:
            s, e, w = (np.array(q, float) for q in (c["rest"][side]["sh"], pose["elbow"], pose["wrist"]))
            lens["up"].append(np.linalg.norm(e - s) / 2)
            lens["fore"].append(np.linalg.norm(w - e) / 2)
        for part, radius, with_cuff in (("up", r, False), ("fore", int(r * 0.94), True)):
            L0 = float(np.median(lens[part]))
            im, pivot = segment(L0, radius, with_cuff, band, cuff)
            if side == "r":  # lit side is -y on arms pointing right
                im, pivot = im[::-1], (pivot[0], im.shape[0] - pivot[1])
            save("%s_%s" % (part, side), np.ascontiguousarray(im), pivot)
            seg_len["%s_%s" % (part, side)] = L0

    # hands, coloured with the tone ramp of the figurine's own hands
    m = cv2.erode(region(hands), np.ones((9, 9), np.uint8))
    px = body[(m > 128) & (body[..., 3] > 250)][:, :3].astype(np.float32)
    lum = px @ np.array((0.11, 0.59, 0.3), np.float32)
    order = np.argsort(lum)
    ramp = np.array([px[order[int(q * (len(order) - 1))]] for q in np.linspace(0.04, 0.985, 256)])
    ramp = cv2.GaussianBlur(ramp.reshape(256, 1, 3), (1, 0), sigmaX=0.1, sigmaY=4).reshape(256, 3)
    for kind in list(HANDS) + ["front"]:
        col, a, pivot = build_hand(kind, ramp)
        im, pivot = shrink(col, a, pivot, turn=kind != "front")
        save("hand_" + kind, im, pivot)
    json.dump({"pivot": meta, "length": seg_len}, open(os.path.join(out, "meta.json"), "w"), indent=1)
    print(name, "ok", {k: round(v) for k, v in seg_len.items()})


for n in sys.argv[2:]:
    build(n)
