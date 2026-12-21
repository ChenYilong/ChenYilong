"""Build the OpenRive image layers.

usage: imgvenv/bin/python -I make_layers.py <mascot dir>
Copies body/brows/mouth layers and renders the eye parts (same geometry and
colours as the cloud file) into <mascot dir>/openrive/layers/.
"""
import os, shutil, sys
import cv2
import numpy as np

root = sys.argv[1]
src = os.path.join(root, "figurine-riv/figurine-edits/out2")
out = os.path.join(root, "openrive/layers")
os.makedirs(out, exist_ok=True)
S = 4  # supersampling


def rgb(h):
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32)


def ramp(t, stops):
    pos = [p for p, _ in stops]
    cols = np.stack([rgb(c) for _, c in stops])
    return np.stack([np.interp(t, pos, cols[:, i]) for i in range(3)], -1)


def grid(w, h):
    xs = (np.arange(w * S) + 0.5) / S - w / 2
    ys = (np.arange(h * S) + 0.5) / S - h / 2
    return np.meshgrid(xs, ys)


def save(name, color, alpha, w, h):
    im = np.dstack([color[..., ::-1], alpha * 255]).astype(np.float32)
    # premultiplied downsample, so edges keep their colour
    a = im[..., 3:] / 255
    pm = cv2.resize(np.dstack([im[..., :3] * a, a]), (w, h), interpolation=cv2.INTER_AREA)
    a = pm[..., 3:]
    col = pm[..., :3] / np.maximum(a, 1e-6)
    cv2.imwrite(os.path.join(out, name), np.clip(np.dstack([col, a * 255]) + 0.5, 0, 255).astype(np.uint8))


def ellipse(name, w, h, paint):
    pad = 2
    X, Y = grid(w + 2 * pad, h + 2 * pad)
    alpha = (((X / (w / 2)) ** 2 + (Y / (h / 2)) ** 2) <= 1).astype(np.float32)
    save(name, paint(X, Y), alpha, w + 2 * pad, h + 2 * pad)


def linear(half, stops):
    return lambda X, Y: ramp(np.clip((X + half) / (2 * half), 0, 1), stops)


def disc(X, Y):
    t = np.clip(np.hypot(X + 28, Y + 36) / 120, 0, 1)
    return ramp(t, [(0, "54565c"), (.4, "1d1e22"), (1, "0a0a0c")])


COVER_L = [(0, "e2c2a1"), (.5, "dbbc9c"), (1, "dab998")]
COVER_R = [(0, "d6b38f"), (.5, "ccab88"), (1, "bf9a77")]
ellipse("cover_l.png", 181, 180, linear(91, COVER_L))
ellipse("cover_r.png", 184, 183, linear(92, COVER_R))
ellipse("lid_l.png", 196, 194, linear(98, COVER_L))
ellipse("lid_r.png", 198, 196, linear(99, COVER_R))
ellipse("disc_l.png", 170, 169, disc)
ellipse("disc_r.png", 173, 173, disc)

# glint: 44x30 white ellipse, alpha 0xb8, soft edge
W, H = 84, 70
X, Y = grid(W, H)
a = (((X / 22) ** 2 + (Y / 15) ** 2) <= 1).astype(np.float32)
a = cv2.GaussianBlur(a, (0, 0), 5 * S) * (0xb8 / 255)
for n in ("glint_l.png", "glint_r.png"):
    save(n, np.full(a.shape + (3,), 255, np.float32), a, W, H)

# closed-eye line: cubic (-78,8) (-40,48) (40,48) (78,8), width 11
W, H = 180, 100
p = np.array([(-78, 8), (-40, 48), (40, 48), (78, 8)], np.float32)
t = np.linspace(0, 1, 400)[:, None]
pts = ((1 - t) ** 3) * p[0] + 3 * ((1 - t) ** 2) * t * p[1] + 3 * (1 - t) * t * t * p[2] + t ** 3 * p[3]
m = np.zeros((H * S, W * S), np.uint8)
q = ((pts + (W / 2, H / 2)) * S).astype(np.int32)
cv2.polylines(m, [q], False, 255, 11 * S)
for n in ("lidline_l.png", "lidline_r.png"):
    save(n, np.broadcast_to(rgb("3a2318"), m.shape + (3,)), m / 255, W, H)

for s, d in [("body_black_hair.png", "body.png"), ("brows_black_v2.png", "brows.png"),
             ("mouth_rest.png", "mouth_rest.png"), ("mouth_half.png", "mouth_half.png"),
             ("mouth_open.png", "mouth_open.png")]:
    shutil.copyfile(os.path.join(src, s), os.path.join(out, d))
print(sorted(f for f in os.listdir(out) if not f.startswith("._")))
