"""mascot_red = mascot_blue with the denim jacket replaced by the red racing jacket.

usage: python -I make_red.py <openrive dir> <mascot_blue.riv> <mascot_red.riv>   (refuses to overwrite)
Run first: make_outfit.py, make_gestures.py and make_rig.py for mascot_red. This adds what the generators
cannot (striped cuffs and the crest on the arm segments), then copies the blue .riv and replaces only the
jacket images; skeleton, hands, animations and state machine are kept byte for byte. Needs Pillow with
AVIF/WebP support to read the reference photo.
"""
import json, os, sys
import cv2
import numpy as np

root, src, out = sys.argv[1:]
sys.path.insert(0, os.path.join(root, "scripts"))
import racing, riv

rig = os.path.join(root, "layers-rig", "mascot_red")
CFG = json.load(open(os.path.join(root, "scripts/rig.config.json")))["mascot_red"]
META = json.load(open(os.path.join(rig, "meta.json")))
read = lambda p: cv2.imread(p, -1)
# the finished segments are written here, so the make_rig.py output is never painted twice
final = os.path.join(root, "layers-red", "mascot_red")
save = lambda p, im: cv2.imwrite(os.path.join(final, os.path.basename(p)), im, [cv2.IMWRITE_PNG_COMPRESSION, 9])

# striped rib cuffs at the wrist end of each forearm
for side in "lr":
    path = os.path.join(rig, "fore_%s.png" % side)
    im = read(path).astype(np.float32)
    # the thumbs-up hand (right) covers the wrist end, so its stripes sit further up the sleeve
    x0 = int(round(META["pivot"]["fore_" + side][0] + META["length"]["fore_" + side])) - (56 if side == "r" else 34)
    xs = np.arange(x0, im.shape[1])
    t = np.clip((xs - x0) / 46.0, 0, 1)
    lum = im[:, x0 - 40:x0 - 6, 2].mean(1)  # how the tube is lit across its width
    shade = np.clip(lum / np.percentile(lum[lum > 0], 90), 0.4, 1.08)[:, None, None]
    band = np.where(racing.stripes(t)[None, :, None], racing.WHITE, np.array((30, 20, 176), np.float32))
    band = np.broadcast_to(band, (im.shape[0], len(xs), 3)) * shade
    band = band * (1 - 0.12 * ((np.arange(im.shape[0]) // 4) % 2))[:, None, None]  # ribs
    im[:, x0:, :3] = np.where(im[:, x0:, 3:] > 0, band, 0)
    im[:, x0:x0 + 3, :3] *= 0.6  # seam where the cuff is sewn on
    save(path, np.clip(im + 0.5, 0, 255).astype(np.uint8))

# crest on the upper arm that carries it, upright when the arm rests
path = os.path.join(rig, "up_r.png")
im = read(path).astype(np.float32)
sh, elbow = (np.array(CFG["rest"]["r"][k], float) for k in ("sh", "elbow"))
angle = np.degrees(np.arctan2(*(elbow - sh)[::-1]))
px, cy = META["pivot"]["up_r"]
spot = (px + 0.45 * META["length"]["up_r"], cy - 18)
im[..., :3] = racing.decal(im[..., :3], racing.crest(root, 52), spot, -angle)
save(path, np.clip(im + 0.5, 0, 255).astype(np.uint8))

# the cuff drawn with the thumbs-up hand lies over the forearm, so it gets its own stripes along the wrist
path = os.path.join(rig, "hand_orig_r.png")
im = read(path).astype(np.float32)
b, g, r = (im[..., i] for i in range(3))
cloth = (im[..., 3] > 0) & (g < 0.4 * r) & (b < 0.45 * r)
dist = cv2.distanceTransform((~((im[..., 3] > 128) & ~cloth)).astype(np.uint8), cv2.DIST_L2, 5)
white = cloth & (((dist >= 4) & (dist < 9)) | ((dist >= 13) & (dist < 18)))
shade = np.clip(r / np.percentile(r[cloth], 90), 0.55, 1.05)[..., None]
im[..., :3] = np.where(white[..., None], racing.WHITE * shade, im[..., :3])
save(path, np.clip(im + 0.5, 0, 255).astype(np.uint8))

# every jacket image: (asset name in the .riv) -> (blue file, red file)
swaps = {"body": ("layers-navy/mascot_blue/body.png", "layers-red/mascot_red/body.png"),
         "torso": ("layers-gesture/mascot_blue/torso.png", "layers-gesture/mascot_red/torso.png")}
for key in ("rest_l", "rest_r", "up_l", "up_r", "fore_l", "fore_r", "hand_orig_l", "hand_orig_r"):
    folder = "layers-red/mascot_red" if key in ("up_r", "fore_l", "fore_r", "hand_orig_r") else "layers-rig/mascot_red"
    swaps[key] = ("layers-rig/mascot_blue/%s.png" % key, "%s/%s.png" % (folder, key))

header, objs = riv.load(open(src, "rb").read())
decode = lambda b: cv2.imdecode(np.frombuffer(b, np.uint8), -1)
done, name = [], None
for o in objs:
    if o.type == "ImageAsset":
        name = o.p["name"]
    elif o.type == "FileAssetContents" and name in swaps:
        blue, red = (read(os.path.join(root, p)) for p in swaps[name])
        old = decode(o.p["bytes"])
        assert old.shape == blue.shape == red.shape, (name, old.shape, blue.shape, red.shape)
        assert np.abs(old.astype(int) - blue.astype(int)).mean() < 1, name + " in the source .riv is not the blue layer"
        o.set(bytes=open(os.path.join(root, swaps[name][1]), "rb").read())
        done.append(name)
with open(out, "xb") as f:
    f.write(riv.dump(header, objs))
print(out, "replaced", done, "not embedded:", sorted(set(swaps) - set(done)))
