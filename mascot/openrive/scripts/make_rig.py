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
HAND_SCALE = 1.04

def capsule(shape, p, q, r0, r1):
    m = np.zeros(shape, np.uint8)
    p, q = np.array(p, float), np.array(q, float)
    for t in np.linspace(0, 1, 48):
        c = p + (q - p) * t
        cv2.circle(m, tuple(np.round(c * 8).astype(int)), int(round((r0 + (r1 - r0) * t) * 8)), 255, -1, cv2.LINE_AA, 3)
    return m.astype(np.float32) / 255


# Hand skeleton in wrist coordinates (2x crop units): x right, y toward the fingers, z toward the viewer.
# Drawn pointing up with the thumb on -x; add_rig.py turns and mirrors the image onto the arms.
#          knuckle (MCP)   length radius: base, tip
FINGERS = (((-70, 160, 0), 137, 29, 24),  # index  0.91 of middle
           ((-21, 172, 0), 150, 29, 24),  # middle
           ((27, 164, 0), 141, 28, 23),   # ring   0.94
           ((73, 144, 0), 112, 25, 21))   # pinky  0.75
PHALANGES = (0.47, 0.31, 0.22)

CURL = (78, 98, 50)   # bend at knuckle, middle and end joint, degrees
FLAT = (0, 0, 0)
# thumb joints: base (CMC), MCP, IP, tip. It starts low on the side of the palm.
THUMB_OUT = ((-46, 36, 8), (-100, 86, 10), (-132, 128, 14), (-150, 162, 16))
THUMB_SIDE = ((-46, 36, 8), (-98, 94, 14), (-110, 140, 22), (-108, 176, 26))
THUMB_FIST = ((-52, 48, 14), (-86, 112, 50), (-52, 142, 78), (-10, 150, 80))  # wraps over the curled fingers
THUMB_HOLD = ((-52, 48, 14), (-78, 108, 54), (-30, 120, 88), (20, 122, 86))   # holds ring and pinky down
THUMB_L = ((-46, 36, 8), (-100, 80, 16), (-144, 96, 20), (-184, 104, 20))  # square to the index
THUMB_REST = ((-46, 36, 10), (-98, 82, 14), (-126, 122, 16), (-138, 158, 16))  # short, low on the palm: the tip stays below the index finger

# per finger: (splay in degrees, + toward the pinky; bends)
HANDS = {
    "open": dict(fingers=[(-16, FLAT), (-4, FLAT), (9, FLAT), (23, FLAT)], thumb=THUMB_OUT),
    "palm": dict(fingers=[(-9, (6, 8, 6)), (-2, (10, 12, 8)), (5, (16, 16, 10)), (13, (22, 20, 12))], thumb=THUMB_OUT),
    "cup": dict(fingers=[(1, (16, 30, 20)), (0, (18, 32, 20)), (-1, (20, 34, 22)), (-3, (24, 36, 22))],
                thumb=THUMB_SIDE, yaw=38),
    "point": dict(fingers=[(-3, FLAT), (0, CURL), (2, (80, 100, 52)), (4, (82, 102, 54))], thumb=THUMB_FIST),
    "victory": dict(fingers=[(-19, FLAT), (13, FLAT), (3, CURL), (8, (80, 100, 52))], thumb=THUMB_HOLD),
    # seen from the back: the other fingers fold away from the viewer
    "tap": dict(fingers=[(-2, FLAT), (0, (48, 112, 60)), (1, (58, 112, 60)), (2, (68, 112, 60))],
                thumb=((-52, 48, -6), (-92, 108, -8), (-90, 156, -16), (-82, 190, -28)), back=True),
    # fingers together, palm forward ("hold on")
    "flat": dict(fingers=[(-3, FLAT), (-1, FLAT), (1, FLAT), (4, (2, 3, 2))], thumb=THUMB_SIDE),
    # closed fist seen from the thumb side, for knocking into the other palm
    "fist": dict(fingers=[(-2, (76, 98, 50)), (0, CURL), (1, (80, 100, 52)), (3, (84, 100, 52))], thumb=THUMB_FIST, yaw=24, scale=1.16),
    "chin": dict(fingers=[(-2, (8, 35, 30)), (0, CURL), (1, (84, 104, 52)), (2, (90, 104, 54))],
                 thumb=THUMB_L, yaw=40, back=True, scale=1.1),
    # pointing at the viewer: finger axis mostly toward +z, thumb on top
    "front": dict(fingers=[(0, (0, 10, 8)), (0, CURL), (1, (84, 100, 52)), (2, (90, 100, 54))], thumb=THUMB_REST,
                  aim=((-0.54, -0.16, 0.83), (-0.12, 0.99, 0.0)), scale=1.38, detail=True),
}


def skeleton(kind):
    """-> list of (part id, start, end, r0, r1, flatten z) capsules in 3D wrist coordinates."""
    spec = HANDS[kind]
    out = []
    bend_to = -1.0 if spec.get("back") else 1.0
    V = lambda *a: np.array(a, float)
    # palm: wrist, one metacarpal per finger, and the thumb's pad
    out.append((0, V(0, 0, 0), V(0, 74, 0), 70, 76, 0.62))
    for (mcp, _, r0, _r1) in FINGERS:
        base = V(mcp[0] * 0.45, 42, 0)
        out.append((0, base, V(*mcp), 40, r0 + 4, 0.70))
    thumb = [V(*p) for p in spec["thumb"]]
    out.append((0, V(-26, 34, 4), thumb[1] * V(0.82, 0.92, 0.6), 38, 30, 0.75))
    for i, ((mcp, length, r0, r1), (splay, bends)) in enumerate(zip(FINGERS, spec["fingers"])):
        a, total, p = np.radians(splay), 0.0, V(*mcp)
        u = V(np.sin(a), np.cos(a), 0)
        radii = np.linspace(r0, r1, 4)
        for j, (share, bend) in enumerate(zip(PHALANGES, bends)):
            total += np.radians(bend)
            d = np.cos(total) * u + np.sin(total) * V(0, 0, bend_to)
            q = p + d * length * share
            out.append((i + 1, p, q, radii[j], radii[j + 1], 1.0))
            if spec.get("detail") and i == 0:
                if j:  # knuckle swelling at the two finger joints
                    out.append((i + 1, p - d * 4, p + d * 4, radii[j] * 1.015, radii[j] * 1.015, 1.0))
                if j == 2:  # nail: a flat plate on the back of the last segment (part id 6)
                    back = (-np.sin(total) * u + np.cos(total) * V(0, 0, bend_to)) * -1
                    back = back + V(-1.0, 0, 0)  # turned toward the thumb side, where it can be seen
                    lift = back / np.linalg.norm(back) * radii[3] * 0.80
                    out.append((6, p + d * length * share * 0.38 + lift, q + d * 4 + lift, radii[3] * 0.60, radii[3] * 0.54, 0.6))
            p = q
    for j, (r0, r1) in enumerate(((40, 33), (33, 29), (29, 25))):
        out.append((5, thumb[j], thumb[j + 1], r0, r1, 1.0))
    if "aim" in spec:
        f, t = (V(*v) / np.linalg.norm(v) for v in spec["aim"])
        t = t - f * (t @ f)
        x = -t / np.linalg.norm(t)
        turn = np.column_stack([x, f, np.cross(x, f)])
    else:
        c, s = np.cos(np.radians(spec.get("yaw", 0))), np.sin(np.radians(spec.get("yaw", 0)))
        turn = np.array(((c, 0, s), (0, 1, 0), (-s, 0, c)))
    return [(n, turn @ p, turn @ q, r0, r1, flat) for n, p, q, r0, r1, flat in out]


def build_hand(kind, ramp):
    """Z-buffer of swept spheres (true finger joints and overlaps), lit once, mapped onto the original hand's tones."""
    size, o = 1300 * SS // 2, np.array((650, 700), float)  # wrist position in 2x-crop units
    scale = HAND_SCALE * HANDS[kind].get("scale", 1.0)
    k = scale * SS / 2
    persp = 1 / 520 if "aim" in HANDS[kind] else 0.0
    depth = np.full((size, size), -1e9, np.float32)
    normal = np.zeros((size, size, 3), np.float32)
    part = np.full((size, size), -1, np.int8)
    for n, p, q, r0, r1, flat in skeleton(kind):
        steps = max(int(np.linalg.norm(q - p) / 2.5), 2)
        for t in np.linspace(0, 1, steps):
            c = p + (q - p) * t
            m = 1 + c[2] * persp  # nearer parts look bigger
            cx, cy = o[0] * SS / 2 + c[0] * m * k, o[1] * SS / 2 - c[1] * m * k
            r = (r0 + (r1 - r0) * t) * m * k
            x0, x1, y0, y1 = int(cx - r) - 1, int(cx + r) + 2, int(cy - r) - 1, int(cy + r) + 2
            assert x0 >= 0 and y0 >= 0 and x1 <= size and y1 <= size, (kind, "leaves the canvas")
            dx, dy = np.arange(x0, x1) - cx, (np.arange(y0, y1) - cy)[:, None]
            h = np.sqrt(np.maximum(r * r - dx * dx - dy * dy, 0))
            z = (c[2] * k + h * flat).astype(np.float32)
            win = depth[y0:y1, x0:x1]
            top = (h > 0) & (z > win)
            win[top] = z[top]
            part[y0:y1, x0:x1][top] = n
            nv = np.dstack(np.broadcast_arrays(dx / r, dy / r, h / r / flat))
            normal[y0:y1, x0:x1][top] = nv[top]
    inside = part >= 0
    alpha = cv2.GaussianBlur(inside.astype(np.float32), (0, 0), 0.8)
    soft = cv2.GaussianBlur(normal * inside[..., None], (0, 0), 2.2 * SS / 2)
    soft /= np.maximum(np.linalg.norm(soft, axis=2, keepdims=True), 1e-6)
    d = np.where(inside, depth, 0).astype(np.float32)
    # ambient occlusion: darken what sits lower than its surroundings
    blur = lambda a: cv2.GaussianBlur(a, (0, 0), 9 * k)
    around = blur(d) / np.maximum(blur(inside.astype(np.float32)), 1e-6)
    occl = np.clip((around - d) / (26 * k), 0, 1) * inside
    # creases: where two fingers meet, and on the lower side of any overlap
    line = np.zeros((size, size), np.float32)
    w = max(int(round(3.2 * k)), 1)
    for sy, sx in ((0, w), (0, -w), (w, 0), (-w, 0), (w, w), (-w, -w), (w, -w), (-w, w)):
        other, od = np.roll(part, (sy, sx), (0, 1)), np.roll(d, (sy, sx), (0, 1))
        meet = inside & (other >= 0) & (other != part)
        over = meet & (od - d > 9 * k) & (other != 6)
        side = meet & (part > 0) & (other > 0) & ((part != 6) & (other != 6) | (part == 6))
        line = np.maximum(line, np.where(over, 1.0, np.where(side, 0.8, 0.0)))
    # joint creases on the palm side of each finger are left to the occlusion term
    line = cv2.GaussianBlur(line, (0, 0), 1.3 * SS / 2)
    value = np.clip(soft @ LIGHT, 0, 1) * (1 - 0.30 * occl)
    order = np.sort(value[inside])[:: max(1, int(inside.sum()) // 512)]
    rank = np.interp(value, order, np.linspace(30, len(ramp) - 1, len(order)))
    col = ramp[np.clip(rank.round().astype(int), 0, len(ramp) - 1)]
    col = col * (1 - 0.46 * line * inside)[..., None]
    nail = (cv2.GaussianBlur((part == 6).astype(np.float32), (0, 0), 3.0) > 0.45).astype(np.float32)  # rounded outline
    nail = cv2.GaussianBlur(nail, (0, 0), 0.9)[..., None]
    ring = np.clip(cv2.dilate((part == 6).astype(np.uint8), np.ones((3, 3), np.uint8)).astype(np.float32) - (part == 6), 0, 1)
    col = col * (1 - 0.12 * cv2.GaussianBlur(ring, (0, 0), 0.8) * inside)[..., None]
    col = col * (1 - nail) + np.minimum(col * np.array((1.04, 0.97, 1.05), np.float32) + 10, 255) * nail  # BGR: pinker, lighter
    col = cv2.dilate(col.astype(np.float32), np.ones((3, 3), np.uint8))
    noise = cv2.GaussianBlur(np.random.default_rng(3).normal(0, 1, depth.shape).astype(np.float32), (0, 0), 1.2)
    col = col + (noise * 3.0)[..., None]
    return col, alpha, o * SS / 2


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
        # segment art is sized by the original gestures only, so adding gestures leaves their sleeves unchanged
        for pose in [p[side] for g, p in c["poses"].items() if side in p and g not in c.get("extra", [])]:
            s, e, w = (np.array(q, float) for q in (c["rest"][side]["sh"], pose["elbow"], pose["wrist"]))
            lens["up"].append(np.linalg.norm(e - s) / 2)
            lens["fore"].append(np.linalg.norm(w - e) / 2)
        for part, radius, with_cuff in (("up", r, False), ("fore", int(r * 0.94), True)):
            L0 = c.get("seg_len", {}).get("%s_%s" % (part, side)) or float(np.median(lens[part]))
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
    for kind in HANDS:
        col, a, pivot = build_hand(kind, ramp)
        im, pivot = shrink(col, a, pivot, turn=kind != "front")
        save("hand_" + kind, im, pivot)
    json.dump({"pivot": meta, "length": seg_len}, open(os.path.join(out, "meta.json"), "w"), indent=1)
    print(name, "ok", {k: round(v) for k, v in seg_len.items()})


for n in sys.argv[2:]:
    build(n)
