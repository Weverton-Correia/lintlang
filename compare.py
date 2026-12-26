import json, pathlib, sys
out = []
for name in ("console.json", "module.json"):
    raw = pathlib.Path(name).read_bytes()
    enc = "utf-16" if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig"
    try:
        json.loads(raw.decode("utf-8")); plain = "yes"
    except ValueError as e:
        plain = f"no ({type(e).__name__})"
    data = json.loads(raw.decode(enc)); out.append(data)
    print(name, "encoding:", enc, "| plain UTF-8 parse:", plain,
          "|", [(r["file"], r["verdict"], len(r["structural_findings"])) for r in data])
print("parsed JSON equal:", out[0] == out[1])
sys.exit(out[0] != out[1])
