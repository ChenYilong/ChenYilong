"""Compose a portrait photo with mascot_red (left) and mascot_blue (right) into one .riv.

usage: imgvenv/bin/python -I build.py <portrait.jpg> <out.riv>   (refuses to overwrite)

The output embeds the portrait: keep it out of git (write it under private/).
The two source .riv files are only read. In the copies the rig arms are hidden and arms posed
like the draft (rig sleeve textures, moulded hands) are laid over the shoulders, so talking moves the face only.
"""
import json, math, os, sys
import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OPENRIVE = os.path.join(HERE, "..", "openrive")
sys.path.insert(0, os.path.join(OPENRIVE, "scripts"))
sys.path.insert(0, HERE)
import riv
import arms
from riv import Obj

portrait_path, out = sys.argv[1:]
LAYOUT = json.load(open(os.path.join(HERE, "layout.json")))

def split(name, spec):
    """-> (header, assets [(ImageAsset, contents)], view model, instance, artboard objects)"""
    header, objs = riv.load(open(os.path.join(OPENRIVE, spec["riv"]), "rb").read())
    vm = next(i for i, o in enumerate(objs) if o.type == "ViewModel")
    inst = next(i for i, o in enumerate(objs) if o.type == "ViewModelInstance")
    ab = next(i for i, o in enumerate(objs) if o.type == "Artboard")
    assert objs[0].type == "Backboard" and (vm - 1) % 2 == 0
    assets = [(objs[i], objs[i + 1]) for i in range(1, vm, 2)]
    assert all(a.type == "ImageAsset" and c.type == "FileAssetContents" for a, c in assets)

    board = objs[ab:]
    for o in board:
        if o.type == "Solo" and o.p["name"] in ("ArmL", "ArmR"):
            o.set(opacity=0.0)  # the rig arms give way to the draft pose
    board[0].set(name=name, height=float(spec["crop_height"]))  # crop at the shoulder line
    return header, assets, objs[vm:inst], objs[inst:ab], board


header, assets, blobs = None, [], {}
view_model, instances, boards = None, [], []
for name, spec in LAYOUT["mascots"].items():
    header, mine, vm, inst, board = split(name, spec)
    remap = []
    for a, contents in mine:  # the two files share most textures: embed each once
        data = contents.p["bytes"]
        if data not in blobs:
            blobs[data] = len(assets)
            a.set(assetId=1000 + len(assets))
            assets.append((a, contents))
        remap.append(blobs[data])
    for o in board:
        if o.type == "Image":
            o.set(assetId=remap[o.p["assetId"]])
    view_model = view_model or vm
    assert [o.p["name"] for o in vm[1:]] == [o.p["name"] for o in view_model[1:]]
    inst[0].set(name=name)
    instances += inst
    boards.append((name, spec, board))

# ---- the posed art: arms in front of each mascot, shoulders behind it ----
art = {}
for name, spec, board in boards:
    for layer in ("parts", "back"):
        im, (x0, y0) = arms.paint(OPENRIVE, name, layer)
        art[name, layer] = (len(assets), x0 + im.shape[1] / 2, y0 + im.shape[0] / 2)
        assets.append((Obj("ImageAsset", name=name + "_" + layer, assetId=2000 + len(assets), width=float(im.shape[1]), height=float(im.shape[0])),
                       Obj("FileAssetContents", bytes=cv2.imencode(".png", im)[1].tobytes())))


def overlay(name, layer):
    """one arm image in the mascot's own coordinates, appended to the host"""
    at = len(host)
    index, x, y = art[name, layer]
    host.append(Obj("Node", name=name + " " + layer, parentId=0, **place(LAYOUT["mascots"][name])))
    host.append(Obj("Image", name=name + " " + layer + " art", parentId=at, assetId=index, x=float(x), y=float(y)))


# ---- portrait asset, unaltered apart from scaling to the artboard ----
W, H = LAYOUT["artboard"]
photo = cv2.imread(portrait_path)
assert abs(photo.shape[1] / photo.shape[0] - W / H) < 0.01
jpg = cv2.imencode(".jpg", cv2.resize(photo, (W, H), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 92])[1].tobytes()
portrait_index = len(assets)
assets.append((Obj("ImageAsset", name="portrait", assetId=999, width=float(W), height=float(H)),
               Obj("FileAssetContents", bytes=jpg)))

# ---- shoulders: the portrait's own pixels again, drawn over the mascots so their arms rest on the shoulder line ----
def shoulders(img):
    """-> (BGRA crop, x0, y0). Shirt is found by brightness; `overlap` px of arm stay visible below its edge."""
    cfg = LAYOUT["shoulders"]
    x0, y0, x1, y1 = cfg["region"]
    shirt = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)[y0:y1, x0:x1] > cfg["threshold"]
    shirt = cv2.morphologyEx(shirt.astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    top = np.array([np.argmax(c) if c.any() else y1 - y0 for c in shirt.T], np.float32)
    top = cv2.GaussianBlur(np.median(np.lib.stride_tricks.sliding_window_view(np.pad(top, 7, "edge"), 15), axis=1)
                           .astype(np.float32).reshape(1, -1), (15, 1), 0).ravel()
    rows = np.arange(y1 - y0, dtype=np.float32)[:, None]
    alpha = np.clip((rows - top - cfg["overlap"]) / 3 + 0.5, 0, 1)
    return np.dstack((img[y0:y1, x0:x1], (alpha * 255).astype(np.uint8))), x0, y0


decoded = cv2.imdecode(np.frombuffer(jpg, np.uint8), cv2.IMREAD_COLOR)
over, ox, oy = shoulders(decoded)
over_index = len(assets)
assets.append((Obj("ImageAsset", name="shoulders", assetId=998, width=float(over.shape[1]), height=float(over.shape[0])),
               Obj("FileAssetContents", bytes=cv2.imencode(".png", over)[1].tobytes())))

# ---- host view model: one "mascot Data" instance per mascot, so each talks on its own ----
host_vm = [Obj("ViewModel", name="duo Data")]
host_vm += [Obj("ViewModelPropertyViewModel", name=n, viewModelReferenceId=0) for n, _, _ in boards]
host_inst = [Obj("ViewModelInstance", viewModelId=1, name="Instance")]
host_inst += [Obj("ViewModelInstanceViewModel", viewModelPropertyId=i, propertyValue=i) for i in range(len(boards))]

def place(spec):
    """"anchor" is where the bottom middle of the cropped mascot sits; it leans by "tilt" degrees about that point."""
    t, k = math.radians(spec["tilt"]), spec["scale"]
    ax, ay = 467 * k, spec["crop_height"] * k
    return dict(x=spec["anchor"][0] - (ax * math.cos(t) - ay * math.sin(t)), y=spec["anchor"][1] - (ax * math.sin(t) + ay * math.cos(t)),
                rotation=t, scaleX=float(k), scaleY=float(k))


# ---- host artboard; earlier components draw on top ----
host = [Obj("Artboard", name="duo", width=float(W), height=float(H), clip=True, viewModelId=1)]
for i, (name, spec, _) in enumerate(boards):  # on top of the shoulders, in that mascot's own coordinates
    overlay(name, "parts")
host.append(Obj("Image", name="shoulders", parentId=0, assetId=over_index,
                x=ox + over.shape[1] / 2, y=oy + over.shape[0] / 2))
for i, (name, spec, _) in enumerate(boards):
    at = len(host)
    host.append(Obj("NestedArtboard", name=name, parentId=0, artboardId=i + 1, **place(spec), dataBindPathIds=bytes((1, i))))
    host.append(Obj("NestedStateMachine", parentId=at, animationId=0))
for name, _, _ in boards:
    overlay(name, "back")
host.append(Obj("Image", name="portrait", parentId=0, assetId=portrait_index, x=W / 2, y=H / 2))
host += [Obj("StateMachine", name="State Machine 1"), Obj("StateMachineLayer", name="Layer 1"),
         Obj("EntryState"), Obj("AnyState"), Obj("ExitState")]

result = ([Obj("Backboard")] + [o for pair in assets for o in pair] + view_model + instances
          + host_vm + host_inst + host + [o for _, _, b in boards for o in b])
data = riv.dump(header, result)
assert riv.dump(*riv.load(data)) == data
with open(out, "xb") as f:
    f.write(data)
print(out, len(data), "assets", len(assets))
