"""Split a probe result into PNG frames and a json report. usage: python3 -I save_probe.py <result> <dir>"""
import base64, json, os, sys
raw, out = sys.argv[1:]
s = open(raw).read()
try:
    d = json.loads(s)
except ValueError:
    d = json.loads(s[s.index("{"):s.rindex("}") + 1])
for name, data in d.pop("shots").items():
    open(os.path.join(out, name + ".png"), "wb").write(base64.b64decode(data))
json.dump(d, open(os.path.join(out, "test-result.json"), "w"), indent=1)
print(json.dumps({k: v for k, v in d.items() if k != "contents"}))
print([a["name"] for a in d["contents"]["artboards"]])
