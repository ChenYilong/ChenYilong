"""Add hand gestures to a finished mascot .riv without touching its existing content.

usage: imgvenv/bin/python -I add_gestures.py <openrive dir> <character> <in.riv> <out.riv>
(refuses to overwrite). Layers come from make_gestures.py. Adds image assets, arm and
torso images, gesture timelines and a "Gesture" state machine layer:

  Rest --talking--> Pick --random--> G1..G6 --random other gesture, on end--> ...
  Rest --talk (not talking)--> PickOnce --random--> one gesture --> Rest
  any talking gesture --talking off--> Rest

Randomness is the Rive runtime's own (LayerState flag Random + randomWeight).
"""
import json, os, sys, zlib
import cv2
import numpy as np

root, name, src, out = sys.argv[1:]
sys.path.insert(0, os.path.join(root, "scripts"))
import riv
from riv import Obj

CFG = json.load(open(os.path.join(root, "scripts/gesture.config.json")))[name]
OUTFIT = json.load(open(os.path.join(root, "scripts/outfit.config.json")))[CFG["outfit"]]
LAYERS = os.path.join(root, "layers-gesture", name)
GESTURES = list(CFG["poses"])
FRAMES = 120  # 2 s per gesture at 60 fps
RANDOM, EXIT_TIME = 1, 4
OPACITY, ROTATION = 18, 15

header, objs = riv.load(open(src, "rb").read())
assert riv.dump(header, objs) == open(src, "rb").read()


def find(pred):
    return [i for i, o in enumerate(objs) if pred(o)]


ab = find(lambda o: o.type == "Artboard")[0]
first_anim = find(lambda o: o.type == "LinearAnimation")[0]
W, H = objs[ab].p["width"], objs[ab].p["height"]
assets = find(lambda o: o.type == "ImageAsset")
images = {objs[i].p["name"]: objs[i] for i in range(ab, first_anim) if objs[i].type == "Image"}
assert "body" in images and "torso" not in images

# ---- images ----
new_assets, arm_images, torso_image = [], [], []


def add_image(layer, pivot=None, crop=True):
    im = cv2.imread(os.path.join(LAYERS, layer + ".png"), -1)
    ys, xs = np.nonzero(im[..., 3])
    x0, y0, x1, y1 = max(xs.min() - 2, 0), max(ys.min() - 2, 0), min(xs.max() + 3, im.shape[1]), min(ys.max() + 3, im.shape[0])
    if not crop:  # same placement as `body`, so the head resamples identically
        x0, y0, x1, y1 = 0, 0, im.shape[1], im.shape[0]
    w, h = int(x1 - x0), int(y1 - y0)
    png = cv2.imencode(".png", im[y0:y1, x0:x1], [cv2.IMWRITE_PNG_COMPRESSION, 9])[1].tobytes()
    index = len(assets) + len(new_assets)
    asset = Obj("ImageAsset", name=layer, assetId=zlib.crc32((CFG.get("id_seed", name) + layer).encode()) & 0x3FFFFFFF,
                width=float(w), height=float(h))
    new_assets.append((asset, Obj("FileAssetContents", bytes=png)))
    px, py = pivot if pivot else (x0 + w / 2, y0 + h / 2)
    return Obj("Image", name=layer, parentId=0, assetId=index, x=float(px), y=float(py),
               originX=float((px - x0) / w), originY=float((py - y0) / h), scaleX=1.0, scaleY=1.0, opacity=0.0)


def shoulder(side):
    return tuple(np.array(CFG["sh_" + side], float) / 2 + OUTFIT["origin"])


arms = {}  # gesture -> {side: image}
rest = {side: add_image("rest_" + side) for side in "lr"}
uppers = {}  # upper arms, drawn behind the torso so the shoulder never shows a gap
for g in GESTURES:
    sides = [s for s in "lr" if s in CFG["poses"][g]]
    arms[g] = {s: add_image("%s_%s" % (g, s), shoulder(s)) for s in sides}
    uppers[g] = {s: add_image("%s_%s_up" % (g, s), shoulder(s)) for s in sides}
torso = add_image("torso", crop=False)
arm_images = list(rest.values()) + [o for g in GESTURES for o in arms[g].values()]
upper_images = [o for g in GESTURES for o in uppers[g].values()]

# arms draw above everything, the armless torso sits where the body is
old = objs[ab:first_anim]
top = next(i for i, o in enumerate(old) if o.type == "Image")
body_at = old.index(images["body"])
comps = old[:top] + arm_images + old[top:body_at] + [torso] + upper_images + old[body_at:]
remap = {i: next(j for j, c in enumerate(comps) if c is o) for i, o in enumerate(old)}
ids = {id(o): i for i, o in enumerate(comps)}
for o in comps:
    if "parentId" in o.p and remap[o.p["parentId"]] != o.p["parentId"]:
        o.set(parentId=remap[o.p["parentId"]])
for o in objs[first_anim:]:
    for key in ("objectId", "targetId"):
        if key in o.p and remap[o.p[key]] != o.p[key]:
            o.set(**{key: remap[o.p[key]]})


# ---- timelines ----
def keyframes(obj, prop, pairs, ease):
    return [Obj("KeyedObject", objectId=ids[id(obj)]), Obj("KeyedProperty", propertyKey=prop)] + [
        Obj("KeyFrameDouble", frame=f, interpolationType=ease, value=float(v)) for f, v in pairs]


def timeline(tname, frames, active=None):
    """Every gesture timeline keys every arm, so switching never leaves a stale pose."""
    anim = [Obj("LinearAnimation", name=tname, fps=60, duration=frames, loopValue=0, speed=1.0)]
    sides = arms.get(active, {})
    shown = [images["body"]] if not active else [torso] + [sides.get(s, rest[s]) for s in "lr"]
    shown += list(uppers.get(active, {}).values())
    for obj in [images["body"], torso] + arm_images + upper_images:
        anim += keyframes(obj, OPACITY, [(0, 1 if any(obj is s for s in shown) else 0)], 0)
    for side, obj in sides.items():
        out_sign = -1 if side == "l" else 1  # start a little lowered, then swing up
        keys = [(0, 14), (9, -4), (15, 0)]
        if active == "Wave":
            keys += [(30, 7), (45, -5), (60, 7), (75, -5), (90, 7), (105, 0), (FRAMES, 0)]
        else:
            keys += [(45, 2.5), (75, -1.5), (105, 0), (112, 3), (FRAMES, 9)]
        for part in (obj, uppers[active][side]):
            anim += keyframes(part, ROTATION, [(f, np.radians(v * out_sign)) for f, v in keys], 1)
    return anim


anim_count = len(find(lambda o: o.type == "LinearAnimation"))
new_anims = timeline("GestureRest", 1)
for g in GESTURES:
    new_anims += timeline("Gesture" + g, FRAMES, g)
REST_ANIM = anim_count
ANIM = {g: anim_count + 1 + i for i, g in enumerate(GESTURES)}

# ---- state machine layer ----
machine = find(lambda o: o.type == "StateMachine")[0]


def condition_template(trigger, value=None):
    """Copy an existing condition group on `talk` or `talking` from the Mouth layer."""
    for i in find(lambda o: o.type == "TransitionViewModelCondition"):
        group = objs[i:i + 5]
        if trigger and group[4].type == "TransitionValueTriggerComparator" and group[2].p["propertyKey"] == 686:
            mouth_layer = find(lambda o: o.type == "StateMachineLayer")[1]
            if i > mouth_layer:
                return group
        if not trigger and group[4].type == "TransitionValueBooleanComparator" and group[4].p["value"] == value:
            return group
    raise SystemExit("no condition template")


TALKING = condition_template(False, True)
SILENT = condition_template(False, False)
TALK = condition_template(True)

N = len(GESTURES)
ENTRY, ANY, EXIT, REST, PICK, PICK_ONCE = range(6)
LOOP = list(range(6, 6 + N))
ONCE = list(range(6 + N, 6 + 2 * N))
exit_ms = round(FRAMES / 60 * 1000)


def go(to, *conds, exit_time=None):
    t = Obj("StateTransition", stateToId=to, duration=0, flags=0)
    if exit_time is not None:
        t.set(flags=EXIT_TIME, exitTime=exit_time)
    return [t] + [o for c in conds for o in c]


def state(anim, transitions, random=False):
    s = Obj("AnimationState", animationId=anim)
    if random:
        s.set(flags=RANDOM)
    return [s] + [o for t in transitions for o in t]


layer = [Obj("StateMachineLayer", name="Gesture"), Obj("EntryState"), *go(REST), Obj("AnyState"), Obj("ExitState")]
layer += state(REST_ANIM, [go(PICK, TALKING), go(PICK_ONCE, TALK, SILENT)])
layer += state(REST_ANIM, [go(t) for t in LOOP], random=True)
layer += state(REST_ANIM, [go(t) for t in ONCE], random=True)
for i, g in enumerate(GESTURES):  # no transition to itself, so no immediate repeat
    layer += state(ANIM[g], [go(REST, SILENT)] + [go(t, TALKING, exit_time=exit_ms) for j, t in enumerate(LOOP) if j != i],
                   random=True)
for g in GESTURES:
    layer += state(ANIM[g], [go(PICK, TALKING, exit_time=exit_ms), go(REST, SILENT, exit_time=exit_ms)])

# the new layer goes after the last layer, before the listeners
listeners = find(lambda o: o.type == "StateMachineListenerSingle")
cut = listeners[0] if listeners else len(objs)
assert cut > machine

last_contents = find(lambda o: o.type == "FileAssetContents")[-1] + 1
result = (objs[:last_contents] + [o for pair in new_assets for o in pair] + objs[last_contents:ab]
          + comps + objs[first_anim:machine] + new_anims + objs[machine:cut] + layer + objs[cut:])
data = riv.dump(header, result)
assert riv.dump(*riv.load(data)) == data
with open(out, "xb") as f:
    f.write(data)
print(out, len(data), "gestures", GESTURES)
