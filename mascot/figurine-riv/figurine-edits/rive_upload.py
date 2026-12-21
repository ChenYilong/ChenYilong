"""Usage: python -I rive_upload.py <file> <asset_name> ...  (pairs). Uploads to the local Rive MCP."""
import base64
import json
import sys
import urllib.request

URL = "http://127.0.0.1:9791/mcp"
opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def post(body, sid=None):
    headers = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
    if sid:
        headers["mcp-session-id"] = sid
    r = opener.open(urllib.request.Request(URL, json.dumps(body).encode(), headers), timeout=60)
    return r.headers.get("mcp-session-id"), r.read().decode()


sid, _ = post({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
    "protocolVersion": "2025-11-25", "capabilities": {}, "clientInfo": {"name": "upload-script", "version": "1"}}})
for path, name in zip(sys.argv[1::2], sys.argv[2::2]):
    data = base64.b64encode(open(path, "rb").read()).decode()
    ext = path.rsplit(".", 1)[1]
    _, reply = post({"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "upload_asset", "arguments": {
        "file": f"data:application/octet-stream;name={name}.{ext};base64,{data}", "name": name}}}, sid)
    print(name, reply[:600])
