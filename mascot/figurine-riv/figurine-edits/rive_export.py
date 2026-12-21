"""Usage: python -I rive_export.py <out.riv>. Exports the open Rive document; refuses to overwrite."""
import base64
import json
import os
import sys
import urllib.request

URL = "http://127.0.0.1:9791/mcp"
opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def post(body, sid=None):
    headers = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
    if sid:
        headers["mcp-session-id"] = sid
    r = opener.open(urllib.request.Request(URL, json.dumps(body).encode(), headers), timeout=120)
    return r.headers.get("mcp-session-id"), r.read().decode()


sid, _ = post({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
    "protocolVersion": "2025-11-25", "capabilities": {}, "clientInfo": {"name": "export-script", "version": "1"}}})
_, reply = post({"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "export_file", "arguments": {
    "format": "riv", "destination": os.path.dirname(os.path.abspath(sys.argv[1])), "inline_base64": True}}}, sid)


def find(node):
    """Locate the longest string in the reply that decodes to a Rive file."""
    if isinstance(node, dict):
        for v in node.values():
            r = find(v)
            if r:
                return r
    elif isinstance(node, list):
        for v in node:
            r = find(v)
            if r:
                return r
    elif isinstance(node, str):
        if node.startswith("{"):
            return find(json.loads(node))
        if node.startswith("UklWR"):  # base64 of "RIVE"
            return base64.b64decode(node)


data = find(json.loads(reply[reply.index("{"):]))
if not data:
    sys.exit("no riv in reply: " + reply[:600])
with open(sys.argv[1], "xb") as f:
    f.write(data)
i, n = 0, 0
while (i := data.find(b"\xff\xd8\xff", i)) >= 0:
    n, i = n + 1, i + 3
print(len(data), "bytes; JPEG:", n, "PNG:", data.count(b"\x89PNG"), "Canva-source bytes:",
      open(sys.argv[2], "rb").read()[2000:2064] in data)
