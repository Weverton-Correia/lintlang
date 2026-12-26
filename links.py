"""Which path do reports give for a finding in a symlinked file?"""
import json, os, pathlib, subprocess, sys, tempfile
exe = str(pathlib.Path(sys.executable).with_name("lintlang.exe" if os.name == "nt" else "lintlang"))
top = pathlib.Path(tempfile.mkdtemp()).resolve(); repo = top / "repo"; repo.mkdir(); (repo / ".git").mkdir(); os.chdir(repo)
text = "# T\n\nAlways retry forever until the export succeeds.\n"
(repo / "real.md").write_text(text); (top / "outside.md").write_text(text)
(repo / "alias.md").symlink_to(repo / "real.md"); (repo / "escape.md").symlink_to(top / "outside.md")
for name in ("real.md", "alias.md", "escape.md"):
    for fmt in ("sarif", "gitlab"):
        r = subprocess.run([exe, "scan", name, "-f", fmt], capture_output=True, encoding="utf-8")
        try:
            d = json.loads(r.stdout)
            p = [x["locations"][0]["physicalLocation"]["artifactLocation"]["uri"] for x in d["runs"][0]["results"]] if fmt == "sarif" else [x["location"]["path"] for x in d]
        except Exception as e: p = repr(e)
        print(f"LINK {name} {fmt} | exit={r.returncode} | path={p} | {r.stderr.strip()[-160:]}")
