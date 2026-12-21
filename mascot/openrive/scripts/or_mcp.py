"""Call the local OpenRive MCP server (loopback only).

usage:
  or_mcp.py schema <tool> [...]        print input schemas
  or_mcp.py call <tool> <args.json|->  call a tool; "-" reads JSON from stdin
  or_mcp.py export <project> <out.riv> export (refuses to overwrite)
"""
import base64, json, os, sys, urllib.request

URL = os.environ.get("OPENRIVE_MCP", "http://127.0.0.1:64390/api/mcp")
_session = None


def rpc(method, params, rid=1):
    global _session
    headers = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
    if _session:
        headers["mcp-session-id"] = _session
    body = json.dumps({"jsonrpc": "2.0", "id": rid, "method": method, "params": params}).encode()
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open(urllib.request.Request(URL, body, headers), timeout=120) as r:
        _session = r.headers.get("mcp-session-id") or _session
        text = r.read().decode()
    if text.startswith("event:") or text.startswith("data:"):
        text = [l[5:] for l in text.splitlines() if l.startswith("data:")][-1]
    return json.loads(text)


def connect():
    rpc("initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                       "clientInfo": {"name": "client", "version": "1"}})


def call(tool, args):
    res = rpc("tools/call", {"name": tool, "arguments": args}, 2)
    if "error" in res:
        raise SystemExit(json.dumps(res["error"]))
    return res["result"]


def main():
    cmd = sys.argv[1]
    connect()
    if cmd == "schema":
        tools = {t["name"]: t for t in rpc("tools/list", {}, 2)["result"]["tools"]}
        for n in sys.argv[2:]:
            print(n, json.dumps(tools[n]["inputSchema"].get("properties")))
    elif cmd == "call":
        src = sys.stdin if sys.argv[3] == "-" else open(sys.argv[3])
        res = call(sys.argv[2], json.load(src))
        for c in res.get("content", []):
            print(c.get("text", "<%s block>" % c.get("type")))
        if res.get("isError"):
            sys.exit(1)
    elif cmd == "export":
        out = sys.argv[3]
        if os.path.exists(out):
            raise SystemExit("refusing to overwrite " + out)
        res = call("export_riv", {"project": sys.argv[2]})
        data = (res.get("structuredContent") or {}).get("dataBase64")
        for c in res.get("content", []):
            if not data and c.get("text", "").startswith("{"):
                data = json.loads(c["text"]).get("dataBase64")
        if not data:
            raise SystemExit(json.dumps(res)[:2000])
        with open(out, "xb") as f:
            f.write(base64.b64decode(data))
        print(out, os.path.getsize(out))


if __name__ == "__main__":
    main()
