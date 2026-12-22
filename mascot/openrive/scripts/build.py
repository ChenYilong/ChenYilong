"""Position the imported layers and build the animations in OpenRive.

usage: OPENRIVE_MCP=http://127.0.0.1:<port>/api/mcp python3 -I -c \
  'import sys; sys.path.insert(0,"."); import build; build.main("<project id>")'
Run once, on a blank project that already has the images from make_layers.py.
"""
import or_mcp

AB = "mascot"
SM = "State Machine 1"
EYES = {"l": (321.5, 642.5, 97), "r": (837.0, 648.0, 98)}
FULL = ["body", "brows", "mouth_rest", "mouth_half", "mouth_open"]
W, H, K = 1176, 1800, 1.0  # artboard size and face scale (mascot2 defaults)


def configure(cfg):
    """Use another character, e.g. configure(json.load(open("mascot_blue.config.json")))."""
    global W, H, K, EYES
    W, H, K = cfg["W"], cfg["H"], cfg["K"]
    EYES = {s: (e["x"], e["y"], cfg["lid_r"]) for s, e in cfg["eyes"].items()}


def gx(v):
    return round(v * K, 1)


def plan(project, ops):
    for i in range(0, len(ops), 100):
        res = or_mcp.call("apply_edit_plan", {"project": project, "operations": ops[i:i + 100]})
        if res.get("isError"):
            raise SystemExit(res["content"][0]["text"])


def props(obj, **kw):
    return {"op": "set_properties", "object": obj, "properties": kw}


def keys(timeline, obj, prop, pairs, ease="hold"):
    return {"op": "add_keyframes", "artboard": AB, "timeline": timeline, "object": obj, "property": prop,
            "keys": [{"frame": f, "value": v, "ease": ease} for f, v in pairs]}


def timeline(name, frames, loop="oneShot"):
    return {"op": "add_timeline", "artboard": AB, "name": name, "fps": 60, "duration": frames / 60, "loop": loop}


def layout():
    ops = [props(n, x=W / 2, y=H / 2, scaleX=1, scaleY=1) for n in FULL]
    ops += [props("mouth_half", opacity=0), props("mouth_open", opacity=0)]
    for s, (cx, cy, top) in EYES.items():
        ops += [
            props("cover_" + s, x=cx, y=cy, scaleX=1, scaleY=1),
            props("disc_" + s, x=cx, y=cy, scaleX=1, scaleY=1),
            props("glint_" + s, x=cx - gx(20), y=cy - gx(36), scaleX=1, scaleY=1),
            # the lid grows downward from its top edge (2px image padding)
            props("lid_" + s, x=cx, y=cy - top - 2, originY=0, scaleX=1, scaleY=0),
            props("lidline_" + s, x=cx, y=cy, scaleX=1, scaleY=1, opacity=0),
        ]
    zones = [("ZoneDown", 588, 1290, 1176, 1020), ("ZoneMiddleY", 588, 650, 1176, 260),
             ("ZoneUp", 588, 260, 1176, 520), ("ZoneRight", 951, 900, 450, 1800),
             ("ZoneCenterX", 588, 900, 276, 1800), ("ZoneLeft", 225, 900, 450, 1800)]
    ops += [{"op": "add_shape", "artboard": AB, "kind": "rectangle", "name": n, "x": x * W / 1176, "y": y * H / 1800,
             "width": w * W / 1176, "height": h * H / 1800, "fill": "#00000000"} for n, x, y, w, h in zones]
    return ops


def eye_keys(name, starts):
    ops = []
    for s in EYES:
        line, lid = [(0, 0)], [(0, 0)]
        for t in starts:
            line += [(t + 4, 1), (t + 9, 0)]
            lid += [(t, 0), (t + 5, 1), (t + 7, 1), (t + 12, 0)]
        lid = sorted(dict(lid).items())
        ops += [keys(name, "lidline_" + s, "opacity", line),
                keys(name, "lid_" + s, "scaleY", lid, "linear")]
    return ops


# mouth changes of one 96-frame phrase: frame -> visible layer
PHRASE = [(0, "half"), (6, "open"), (18, "rest"), (26, "half"), (34, "open"), (46, "rest"),
          (54, "open"), (64, "half"), (70, "open"), (82, "rest")]
BROWS = [(4, 0), (8, -16), (16, -16), (20, 0), (32, 0), (36, -16), (44, -16), (48, 0), (52, 0),
         (56, -16), (62, -16), (66, 0), (68, 0), (72, -16), (80, -16), (84, 0)]


def mouth_keys(name, offsets):
    seq, brows = [(0, "rest")], [(0, H / 2)]
    for o in offsets:
        seq += [(o + f, m) for f, m in PHRASE]
        brows += [(o, H / 2)] + [(o + f, H / 2 + gx(v)) for f, v in BROWS]
    seq = sorted(dict(seq).items())
    brows = sorted(dict(brows).items())
    ops = [keys(name, "mouth_" + m, "opacity", [(f, 1 if v == m else 0) for f, v in seq])
           for m in ("rest", "half", "open")]
    # brows ramp between keys, like the cloud file
    return ops + [keys(name, "brows", "y", brows, "linear")]


def animations():
    ops = [timeline("BlinkIdle", 960, "loop"), timeline("Blink", 12),
           timeline("MouthIdle", 642, "loop"), timeline("Phrase", 96), timeline("Talking", 96, "loop")]
    ops += eye_keys("BlinkIdle", [72, 318, 480, 760]) + eye_keys("Blink", [0])
    ops += mouth_keys("MouthIdle", [150, 546]) + mouth_keys("Phrase", [0]) + mouth_keys("Talking", [0])
    for name, dx in (("LookL", -42), ("LookC", -20), ("LookR", 2)):
        ops.append(timeline(name, 1))
        ops += [keys(name, "glint_" + s, "x", [(0, cx + gx(dx))]) for s, (cx, _, _) in EYES.items()]
    for name, dy in (("LookU", -52), ("LookM", -36), ("LookD", -20)):
        ops.append(timeline(name, 1))
        ops += [keys(name, "glint_" + s, "y", [(0, cy + gx(dy))]) for s, (_, cy, _) in EYES.items()]
    return ops


def machine():
    ops = [{"op": "add_property", "artboard": AB, "type": t, "name": n, **({} if t == "trigger" else {"value": v})}
           for n, t, v in (("blink", "trigger", None), ("talk", "trigger", None), ("talking", "boolean", False),
                           ("lookX", "number", 0), ("lookY", "number", 0))]

    def state(layer, tl):
        return {"op": "add_state", "artboard": AB, "stateMachine": SM, "layer": layer, "timeline": tl}

    def go(layer, a, b, **kw):
        return {"op": "add_transition", "artboard": AB, "stateMachine": SM, "layer": layer, "from": a, "to": b, **kw}

    def when(prop, value=None):
        return {"conditions": [{"property": prop, **({} if value is None else {"op": "==", "value": value})}]}

    ops += [state("Blink", "BlinkIdle"), state("Blink", "Blink"),
            go("Blink", "any", "Blink", **when("blink")),
            go("Blink", "Blink", "BlinkIdle", exitTimeMs=200),
            state("Mouth", "MouthIdle"), state("Mouth", "Phrase"), state("Mouth", "Talking"),
            go("Mouth", "any", "Talking", **when("talking", True)),
            go("Mouth", "any", "Phrase", conditions=[{"property": "talk"}, {"property": "talking", "op": "==", "value": False}]),
            go("Mouth", "Talking", "MouthIdle", **when("talking", False)),
            go("Mouth", "Phrase", "MouthIdle", exitTimeMs=1600)]
    for layer, prop, states in (("LookX", "lookX", (("LookC", 0), ("LookL", -1), ("LookR", 1))),
                                ("LookY", "lookY", (("LookM", 0), ("LookU", -1), ("LookD", 1)))):
        ops += [state(layer, t) for t, _ in states]
        ops += [go(layer, "any", t, durationMs=150, **when(prop, v)) for t, v in states]
    zones = (("ZoneDown", "lookY", 1), ("ZoneMiddleY", "lookY", 0), ("ZoneUp", "lookY", -1),
             ("ZoneRight", "lookX", 1), ("ZoneCenterX", "lookX", 0), ("ZoneLeft", "lookX", -1))
    listeners = [{"artboard": AB, "stateMachine": SM, "target": zone, "event": e,
                  "name": zone + " " + e, "actions": [{"property": prop, "value": v}]}
                 for zone, prop, v in zones for e in ("move", "down")]
    return ops, listeners


LAYERS = {"Blink": "Layer 1", "Mouth": "Layer 2", "LookX": "Layer 3", "LookY": "Layer 4"}


def connect_machine(project):
    """Needs the four layers: add three in the editor's state machine panel first."""
    ops, listeners = machine()
    for op in ops:
        if "layer" in op:
            op["layer"] = LAYERS[op["layer"]]
    ops.insert(0, {"op": "delete_objects", "objects": ["Timeline 1"]})
    plan(project, ops)
    for listener in listeners:  # add_listener is not allowed inside apply_edit_plan
        res = or_mcp.call("add_listener", {"project": project, **listener})
        if res.get("isError"):
            raise SystemExit(res["content"][0]["text"])


def main(project):
    or_mcp.connect()
    plan(project, layout())
    plan(project, animations())
    connect_machine(project)
    print("built")
