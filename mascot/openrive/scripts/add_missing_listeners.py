"""Add the look-zone listeners that are still missing, then print the count.
The "have" set lists the ones already in the project."""
import json, sys
import build, or_mcp

project = sys.argv[1]
or_mcp.connect()


def count():
    res = or_mcp.call("get_project", {"project": project})
    return json.loads(res["content"][0]["text"])["artboards"][0]["stateMachines"][0]["listeners"]


have = {("ZoneLeft", "move"), ("ZoneLeft", "down"), ("ZoneRight", "move")}
missing = [l for l in build.machine()[1] if (l["target"], l["event"]) not in have]
for listener in missing:
    res = or_mcp.call("add_listener", {"project": project, **listener})
    if res.get("isError"):
        raise SystemExit(res["content"][0]["text"])
print("added", len(missing), "total", count())
