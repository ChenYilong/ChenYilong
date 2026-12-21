"""Pin the lid y keys to the rest position (undoes the v4 experiment)."""
import sys
import build, or_mcp

or_mcp.connect()
ops = []
for name, starts in (("BlinkIdle", [72, 318, 480, 760]), ("Blink", [0])):
    frames = sorted({t + d for t in starts for d in (0, 5, 7, 12)} | {0})
    ops += [build.keys(name, "lid_" + s, "y", [(f, cy - top - 2) for f in frames])
            for s, (_, cy, top) in build.EYES.items()]
build.plan(sys.argv[1], ops)
print("keyed", len(ops))
