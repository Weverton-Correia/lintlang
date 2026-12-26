"""Candidate fix: on a Windows host resolve real paths instead of comparing text."""
import pathlib, re, sys
p = pathlib.Path(sys.argv[1]) / "src/lintlang/sarif.py"; t = p.read_text(encoding="utf-8")
old = "    if _WINDOWS_ABSOLUTE.match(source_text) or _WINDOWS_ABSOLUTE.match(root_text):\n"
new = '    if os.name != "nt" and (_WINDOWS_ABSOLUTE.match(source_text) or _WINDOWS_ABSOLUTE.match(root_text)):\n'
assert t.count(old) == 1; t = t.replace(old, new)
if not re.search(r"^import os$", t, re.M): t = re.sub(r"^import ", "import os\nimport ", t, count=1, flags=re.M)
p.write_text(t, encoding="utf-8", newline="\n"); print("patched")
