"""Add jointed-arm gestures to a finished mascot .riv without touching its existing content.

usage: imgvenv/bin/python -I add_rig.py <openrive dir> <character> <in.riv> <out.riv>   (refuses to overwrite)
Art comes from make_rig.py (arms) and make_gestures.py (armless torso).

Each arm is Solo{ Rest: original cut-out | Rig: shoulder > elbow > wrist nodes }; hand shapes are a
Solo under the wrist. Only rotations and segment lengths are tweened, so state transitions blend
continuously and shapes switch without cross-fading.

  Rest --talking--> Pick --random--> gesture --random other, blended--> gesture ...
  Rest --talk (not talking)--> PickOnce --random--> one gesture --> Return --> Rest
  any talking gesture --talking off--> Return (arms glide back) --> Rest
"""
import json, os, sys, zlib
import cv2
import numpy as np

root, name, src, out = sys.argv[1:]
sys.path.insert(0, os.path.join(root, "scripts"))
import riv
from riv import Obj

CFG = json.load(open(os.path.join(root, "scripts/rig.config.json")))[name]
OLD = json.load(open(os.path.join(root, "scripts/gesture.config.json")))[name]
OUTFIT = json.load(open(os.path.join(root, "scripts/outfit.config.json")))[OLD["outfit"]]
RIG = os.path.join(root, "layers-rig", name)
META = json.load(open(os.path.join(RIG, "meta.json")))
GESTURES = list(CFG["poses"])
FRAMES, BLEND_MS, RETURN_MS = 144, 350, 350
RANDOM, EXIT_TIME, EARLY_EXIT, CUBIC = 1, 4, 32, 2
SOLO_GESTURE = "Victory"  # only the "victory" view model trigger plays this one
ROTATION, X, SCALE_X, ACTIVE = 15, 13, 16, 296

wrap = lambda a: (a + np.pi) % (2 * np.pi) - np.pi
art = lambda p: np.array(p, float) / 2 + OUTFIT["origin"]
angle_of = lambda v: float(np.arctan2(v[1], v[0]))


def joints(side, pose=None):
    """-> (a1, len1, a2, len2, a3): relative joint angles and segment lengths in artboard px."""
    rest = CFG["rest"][side]
    s = art(rest["sh"])

    def solve(elbow, wrist):
        e, w = art(elbow), art(wrist)
        a1 = angle_of(e - s)
        return a1, float(np.linalg.norm(e - s)), float(wrap(angle_of(w - e) - a1)), float(np.linalg.norm(w - e))

    a1r, l1r, a2r, l2r = solve(rest["elbow"], rest["wrist"])
    if pose is None:
        return a1r, l1r, a2r, l2r, 0.0
    a1, l1, a2, l2 = solve(pose["elbow"], pose["wrist"])
    a1, a2 = a1r + float(wrap(a1 - a1r)), a2r + float(wrap(a2 - a2r))
    if pose["hand"] == "thumb":  # the right thumbs-up fist, mirrored onto the left wrist
        direction = np.radians(pose["angle"]) + np.pi
    elif pose["hand"] == "orig":  # the figurine's own fist, turned "angle" degrees from how it rests
        direction = np.radians(pose["angle"]) + a1r + a2r
    else:
        direction = 0.0 if pose["hand"] == "front" else np.radians(pose["angle"] - 90)
    return a1, l1, a2, l2, float(wrap(direction - a1 - a2))


def mirrored(side, pose):
    if pose["hand"] in ("front", "orig", "thumb"):
        return False
    return True if pose["angle"] < -45 else False if pose["angle"] > 45 else side == "l"


def hand_key(side, pose):
    return pose["hand"] + ("_m" if mirrored(side, pose) else "")


def motion(gesture, side):
    """-> offsets (frame, da1, da2, da3 in degrees, stretch of the forearm); first and last are zero."""
    s = -1 if side == "l" else 1
    if gesture == "Wave":
        return [(f, 0, v * s, v * s * 0.6, 1) for f, v in ((0, 0), (24, 14), (48, -10), (72, 14), (96, -10), (120, 6), (144, 0))]
    if gesture == "Tap":
        return [(f, 0, v * s, 0, 1) for f, v in ((0, 0), (20, 7), (40, 0), (60, 7), (80, 0), (100, 7), (120, 0), (144, 0))]
    if gesture == "Camera":
        return [(f, 0, 0, 0, v) for f, v in ((0, 1), (30, 1.1), (60, 1), (90, 1.1), (120, 1), (144, 1))]
    if gesture == "Knock":  # three knocks of the fist into the palm
        if side == "r":
            return [(0, 0, 0, 0, 1), (144, 0, 0, 0, 1)]
        return [(f, 0, v * s, v * s * 0.5, 1) for f, v in ((0, 0), (18, 11), (30, -2), (48, 11), (60, -2), (78, 11), (90, -2), (144, 0))]
    if gesture == "Hello":  # small wave from the wrist
        return [(f, 0, v * s * 0.3, v * s, 1) for f, v in ((0, 0), (20, 18), (44, -14), (68, 18), (92, -14), (116, 12), (144, 0))]
    if gesture == "Chin":
        return [(f, 0, v * s, v * s, 1) for f, v in ((0, 0), (48, 2.5), (96, -1.5), (144, 0))]
    return [(f, v * s * 0.4, v * s, v * s * 0.5, 1) for f, v in ((0, 0), (36, -6), (72, 1.5), (108, -3), (144, 0))]


header, objs = riv.load(open(src, "rb").read())
find = lambda pred: [i for i, o in enumerate(objs) if pred(o)]
ab = find(lambda o: o.type == "Artboard")[0]
first_anim = find(lambda o: o.type == "LinearAnimation")[0]
old = objs[ab:first_anim]
images = {o.p["name"]: o for o in old if o.type == "Image"}
assert "body" in images and "torso" not in images

# ---- assets and components ----
assets, new_assets = find(lambda o: o.type == "ImageAsset"), []
asset_cache = {}


def asset(key, im):
    if key not in asset_cache:
        png = cv2.imencode(".png", im, [cv2.IMWRITE_PNG_COMPRESSION, 9])[1].tobytes()
        a = Obj("ImageAsset", name=key, assetId=zlib.crc32((CFG.get("id_seed", name) + "rig" + key).encode()) & 0x3FFFFFFF,
                width=float(im.shape[1]), height=float(im.shape[0]))
        asset_cache[key] = (len(assets) + len(new_assets), im)
        new_assets.append((a, Obj("FileAssetContents", bytes=png)))
    return asset_cache[key]


parent = {}  # id(component) -> parent component


def make(type_name, up=None, **props):
    o = Obj(type_name, name=props.pop("name"), parentId=0, **props)
    if up is not None:
        parent[id(o)] = up
    return o


def image(label, key, up, pivot=None, mirror=False, **props):
    index, im = asset(key, cv2.imread(os.path.join(RIG if key != "torso" else os.path.join(root, "layers-gesture", name), key + ".png"), -1))
    h, w = im.shape[:2]
    if pivot is not None:
        props.update(originX=float(pivot[0] / w), originY=float(pivot[1] / h))
    o = make("Image", up, name=label, assetId=index, scaleX=1.0, scaleY=-1.0 if mirror else 1.0, **props)
    o.pixels, o.pivot = im, pivot
    return o


H_, W_ = cv2.imread(os.path.join(RIG, "rest_l.png"), -1).shape[:2]
nodes, arm = [], {}
for side in "lr":
    S = side.upper()
    a1, l1, a2, l2, _ = joints(side)
    solo = make("Solo", name="Arm" + S, x=0.0, y=0.0)
    rest_node = make("Node", solo, name="Rest" + S, x=0.0, y=0.0)
    rig_node = make("Node", solo, name="Rig" + S, x=0.0, y=0.0)
    sh = art(CFG["rest"][side]["sh"])
    shoulder = make("Node", rig_node, name="Shoulder" + S, x=float(sh[0]), y=float(sh[1]), rotation=a1)
    elbow = make("Node", shoulder, name="Elbow" + S, x=l1, y=0.0, rotation=a2)
    wrist = make("Node", elbow, name="Wrist" + S, x=l2, y=0.0, rotation=0.0)
    hands = make("Solo", wrist, name="Hand" + S, x=0.0, y=0.0)
    L1, L2 = META["length"]["up_" + side], META["length"]["fore_" + side]
    up = image("Upper" + S, "up_" + side, shoulder, META["pivot"]["up_" + side], x=0.0, y=0.0)
    fore = image("Fore" + S, "fore_" + side, elbow, META["pivot"]["fore_" + side], x=0.0, y=0.0)
    up.set(scaleX=l1 / L1)
    fore.set(scaleX=l2 / L2)
    shapes = {"orig": image("Hand%s orig" % S, "hand_orig_" + side, hands, META["pivot"]["hand_orig_" + side],
                            x=0.0, y=0.0, rotation=float(-(a1 + a2)))}
    for pose in [p[side] for p in CFG["poses"].values() if side in p]:
        if pose["hand"] == "thumb":
            shapes["thumb"] = image("Hand%s thumb" % S, "hand_orig_r", hands, META["pivot"]["hand_orig_r"],
                                    mirror=True, x=0.0, y=0.0)
            continue
        key = hand_key(side, pose)
        if key not in shapes:
            shapes[key] = image("Hand%s %s" % (S, key), "hand_" + pose["hand"], hands, META["pivot"]["hand_" + pose["hand"]],
                                mirror=mirrored(side, pose), x=0.0, y=0.0)
    rest_img = image("Arm%s original" % S, "rest_" + side, rest_node, (W_ / 2, H_ / 2), x=W_ / 2, y=H_ / 2)
    arm[side] = dict(solo=solo, rest=rest_node, rig=rig_node, shoulder=shoulder, elbow=elbow, wrist=wrist,
                     hands=hands, shapes=shapes, up=up, fore=fore, rest_img=rest_img, L1=L1, L2=L2)
    nodes += [solo, rest_node, rig_node, shoulder, elbow, wrist, hands]
torso = image("torso", "torso", None, (W_ / 2, H_ / 2), x=W_ / 2, y=H_ / 2)
ease = make("CubicEaseInterpolator", None, name="ease", x1=0.42, y1=0.0, x2=0.58, y2=1.0)
del ease.p["parentId"]
del ease.p["name"]

front = [o for s in "lr" for o in arm[s]["shapes"].values()] + [arm[s]["fore"] for s in "lr"] + [arm[s]["rest_img"] for s in "lr"]
behind = [torso] + [arm[s]["up"] for s in "lr"]
top = next(i for i, o in enumerate(old) if o.type == "Image")
body_at = old.index(images["body"])
comps = old[:top] + nodes + front + old[top:body_at] + behind + old[body_at:] + [ease]
images["body"].set(opacity=0.0)  # replaced by torso + the two arms

index_of = {id(o): i for i, o in enumerate(comps)}
remap = {i: index_of[id(o)] for i, o in enumerate(old)}
for o in old:
    if "parentId" in o.p and remap[o.p["parentId"]] != o.p["parentId"]:
        o.set(parentId=remap[o.p["parentId"]])
for o in objs[first_anim:]:
    for key in ("objectId", "targetId"):
        if key in o.p and remap[o.p[key]] != o.p[key]:
            o.set(**{key: remap[o.p[key]]})
for o in comps:
    if id(o) in parent:
        o.p["parentId"] = index_of[id(parent[id(o)])]
ref = lambda o: index_of[id(o)]
for s in "lr":
    arm[s]["solo"].p["activeComponentId"] = ref(arm[s]["rest"])
    arm[s]["hands"].p["activeComponentId"] = ref(arm[s]["shapes"]["orig"])
EASE = ref(ease)


# ---- timelines ----
def track(obj, prop, pairs):
    head = [Obj("KeyedObject", objectId=ref(obj)), Obj("KeyedProperty", propertyKey=prop)]
    if prop == ACTIVE:
        return head + [Obj("KeyFrameId", frame=f, interpolationType=0, value=v) for f, v in pairs]
    return head + [Obj("KeyFrameDouble", frame=f, interpolationType=CUBIC, interpolatorId=EASE, value=float(v)) for f, v in pairs]


def timeline(tname, frames, gesture=None, resting=False):
    """Every timeline keys every rig property of both arms, so blends start and end exactly."""
    anim = [Obj("LinearAnimation", name=tname, fps=60, duration=frames, loopValue=0, speed=1.0)]
    for side in "lr":
        a = arm[side]
        pose = CFG["poses"][gesture].get(side) if gesture else None
        a1, l1, a2, l2, a3 = joints(side, pose)
        moves = motion(gesture, side) if pose else [(0, 0, 0, 0, 1)]
        anim += track(a["solo"], ACTIVE, [(0, ref(a["rest"] if resting else a["rig"]))])
        anim += track(a["hands"], ACTIVE, [(0, ref(a["shapes"][hand_key(side, pose) if pose else "orig"]))])
        anim += track(a["shoulder"], ROTATION, [(f, a1 + np.radians(d1)) for f, d1, _, _, _ in moves])
        anim += track(a["elbow"], ROTATION, [(f, a2 + np.radians(d2)) for f, _, d2, _, _ in moves])
        anim += track(a["wrist"], ROTATION, [(f, a3 + np.radians(d3)) for f, _, _, d3, _ in moves])
        anim += track(a["elbow"], X, [(0, l1)])
        anim += track(a["up"], SCALE_X, [(0, l1 / a["L1"])])
        anim += track(a["wrist"], X, [(f, l2 * k) for f, _, _, _, k in moves])
        anim += track(a["fore"], SCALE_X, [(f, l2 * k / a["L2"]) for f, _, _, _, k in moves])
    return anim


count = len(find(lambda o: o.type == "LinearAnimation"))
new_anims = timeline("GestureRest", 1, resting=True) + timeline("GestureReturn", RETURN_MS * 60 // 1000)
for g in GESTURES:
    new_anims += timeline("Gesture" + g, FRAMES, g)
REST_ANIM, RETURN_ANIM = count, count + 1
ANIM = {g: count + 2 + i for i, g in enumerate(GESTURES)}


# ---- state machine layer ----
def condition_template(trigger, value=None):
    mouth = find(lambda o: o.type == "StateMachineLayer")[1]
    for i in find(lambda o: o.type == "TransitionViewModelCondition"):
        group = objs[i:i + 5]
        if trigger and group[4].type == "TransitionValueTriggerComparator" and i > mouth and group[2].p["propertyKey"] == 686:
            return group
        if not trigger and group[4].type == "TransitionValueBooleanComparator" and group[4].p["value"] == value:
            return group
    raise SystemExit("no condition template")


TALKING, SILENT, TALK = condition_template(False, True), condition_template(False, False), condition_template(True)
POOL = [g for g in GESTURES if g != SOLO_GESTURE]
N = len(POOL)

# ---- the "victory" view model trigger, next to the existing properties ----
props = find(lambda o: o.type.startswith("ViewModelProperty"))
assert "victory" not in [objs[i].p["name"] for i in props]
VICTORY_PROP = Obj("ViewModelPropertyTrigger", name="victory")
values = find(lambda o: o.type.startswith("ViewModelInstance") and o.type != "ViewModelInstance")
VICTORY_VALUE = Obj("ViewModelInstanceTrigger", viewModelPropertyId=len(props))
VICTORY_COND = [Obj(o.type, **o.p) for o in TALK]
assert VICTORY_COND[2].p["sourcePathIds"] == bytes((0, 1))  # view model 0, property "talk"
VICTORY_COND[2].set(sourcePathIds=bytes((0, len(props))))
REST, PICK, PICK_ONCE, RETURN = 3, 4, 5, 6  # state 0 entry, 1 any, 2 exit
LOOP, ONCE, SOLO = list(range(7, 7 + N)), list(range(7 + N, 7 + 2 * N)), 7 + 2 * N
hold_ms = FRAMES * 1000 // 60


def go(to, *conds, exit_time=None, blend=0):
    # early exit: a trigger fired while a blend is running must not be lost
    t = Obj("StateTransition", stateToId=to, duration=blend, flags=EARLY_EXIT if blend else 0)
    if exit_time is not None:
        t.set(flags=t.p["flags"] | EXIT_TIME, exitTime=exit_time)
    if blend:
        t.set(interpolationType=CUBIC, interpolatorId=EASE)
    return [t] + [o for c in conds for o in c]


def victory():
    """listed first, and weighted so it also wins inside states that pick at random"""
    t = go(SOLO, VICTORY_COND, blend=BLEND_MS)
    t[0].set(randomWeight=1000000)
    return t


def state(anim, transitions, random=False, solo=True):
    if solo:
        transitions = [victory()] + transitions
    s = Obj("AnimationState", animationId=anim)
    if random:
        s.set(flags=RANDOM)
    return [s] + [o for t in transitions for o in t]


layer = [Obj("StateMachineLayer", name="Gesture"), Obj("EntryState"), *go(REST), Obj("AnyState"), Obj("ExitState")]
layer += state(REST_ANIM, [go(PICK, TALKING), go(PICK_ONCE, TALK, SILENT)])
layer += state(REST_ANIM, [go(t, blend=BLEND_MS) for t in LOOP], random=True)
layer += state(REST_ANIM, [go(t, blend=BLEND_MS) for t in ONCE], random=True)
layer += state(RETURN_ANIM, [go(PICK, TALKING), go(REST, SILENT, exit_time=RETURN_MS)])
others = lambda i: [go(t, TALKING, exit_time=hold_ms, blend=BLEND_MS) for j, t in enumerate(LOOP) if j != i]
for i, g in enumerate(POOL):
    layer += state(ANIM[g], [go(RETURN, SILENT, blend=RETURN_MS)] + others(i), random=True)
for i, g in enumerate(POOL):
    layer += state(ANIM[g], [go(RETURN, SILENT, exit_time=hold_ms, blend=RETURN_MS)] + others(i), random=True)
# V sign: always held in full, then back to the talking gestures or to rest
layer += state(ANIM[SOLO_GESTURE], [go(RETURN, SILENT, exit_time=hold_ms, blend=RETURN_MS)] + others(-1), random=True, solo=False)

machine = find(lambda o: o.type == "StateMachine")[0]
listeners = find(lambda o: o.type == "StateMachineListenerSingle")
cut = listeners[0] if listeners else len(objs)
last_contents = find(lambda o: o.type == "FileAssetContents")[-1] + 1
before = {id(objs[props[-1]]): VICTORY_PROP, id(objs[values[-1]]): VICTORY_VALUE}
insert = lambda seq: [x for o in seq for x in ([o, before[id(o)]] if id(o) in before else [o])]
result = (objs[:last_contents] + [o for pair in new_assets for o in pair] + objs[last_contents:ab]
          + comps + objs[first_anim:machine] + new_anims + objs[machine:cut] + layer + objs[cut:])
result = insert(result)
assert VICTORY_PROP in result and VICTORY_VALUE in result
data = riv.dump(header, result)
assert riv.dump(*riv.load(data)) == data
with open(out, "xb") as f:
    f.write(data)
print(out, len(data), "gestures", GESTURES)


# ---- offline preview of every pose (same transforms as the runtime) ----
def T(x, y):
    return np.array(((1, 0, x), (0, 1, y), (0, 0, 1)), float)


def R(a):
    return np.array(((np.cos(a), -np.sin(a), 0), (np.sin(a), np.cos(a), 0), (0, 0, 1)), float)


def draw(canvas, im, M):
    warped = cv2.warpAffine(im, M[:2], (W_, H_), flags=cv2.INTER_LINEAR).astype(np.float32)
    a = warped[..., 3:] / 255
    return canvas * (1 - a) + warped[..., :3] * a


def place(o, joint, sx=1.0, rot=0.0):
    return joint @ R(rot) @ np.diag((sx, o.p["scaleY"], 1)) @ T(-o.pivot[0], -o.pivot[1])


tiles = []
for g in [None] + GESTURES:
    chain = {}
    for side in "lr":
        a = arm[side]
        pose = CFG["poses"][g].get(side) if g else None
        a1, l1, a2, l2, a3 = joints(side, pose)
        sh = T(a["shoulder"].p["x"], a["shoulder"].p["y"]) @ R(a1)
        el = sh @ T(l1, 0) @ R(a2)
        chain[side] = (a, sh, el, el @ T(l2, 0) @ R(a3), l1, l2, hand_key(side, pose) if pose else "orig")
    canvas = np.full((H_, W_, 3), 119, np.float32)
    for a, sh, el, wr, l1, l2, key in chain.values():
        canvas = draw(canvas, a["up"].pixels, place(a["up"], sh, l1 / a["L1"]))
    canvas = draw(canvas, torso.pixels, np.eye(3))
    for a, sh, el, wr, l1, l2, key in (chain["r"], chain["l"]):
        canvas = draw(canvas, a["fore"].pixels, place(a["fore"], el, l2 / a["L2"]))
    for a, sh, el, wr, l1, l2, key in (chain["r"], chain["l"]):
        hand = a["shapes"][key]
        canvas = draw(canvas, hand.pixels, place(hand, wr, 1.0, hand.p.get("rotation", 0.0)))
    if g is None:  # the resting state: original cut-outs
        canvas = draw(np.full((H_, W_, 3), 119, np.float32), torso.pixels, np.eye(3))
        for side in "lr":
            canvas = draw(canvas, arm[side]["rest_img"].pixels, np.eye(3))
        tiles.append(canvas.astype(np.uint8))
        canvas = np.full((H_, W_, 3), 119, np.float32)
        for a, sh, el, wr, l1, l2, key in chain.values():
            canvas = draw(canvas, a["up"].pixels, place(a["up"], sh, l1 / a["L1"]))
        canvas = draw(canvas, torso.pixels, np.eye(3))
        for a, sh, el, wr, l1, l2, key in chain.values():
            canvas = draw(canvas, a["fore"].pixels, place(a["fore"], el, l2 / a["L2"]))
            hand = a["shapes"][key]
            canvas = draw(canvas, hand.pixels, place(hand, wr, 1.0, hand.p.get("rotation", 0.0)))
    t = canvas.astype(np.uint8)
    cv2.putText(t, g or "rig at rest", (20, 60), 0, 1.6, (255, 255, 255), 3)
    tiles.append(t)
y0 = int(art((0, -560))[1])
tiles = [t[max(y0, 0):int(art((0, 900))[1])] for t in tiles]
sheet = np.vstack([np.hstack(tiles[i:i + 4]) for i in range(0, len(tiles), 4)])
cv2.imwrite(os.path.join(RIG, "preview.png"), cv2.resize(sheet, None, fx=0.6, fy=0.6, interpolation=cv2.INTER_AREA))
