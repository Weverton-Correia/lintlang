"""SARIF and GitLab output from substituted and mapped drives, plus 8.3 names."""
import ctypes, json, os, pathlib, shutil, subprocess, sys, tempfile
exe = shutil.which("lintlang")
top = pathlib.Path(tempfile.mkdtemp()).resolve(); repo = top / "a long repository name"; (repo / "real").mkdir(parents=True); (repo / ".git").mkdir()
(repo / "real/AGENTS.md").write_text("# T\n\nAlways retry forever until the export succeeds.\n")
def go(name, src, cwd):
    for fmt in ("json", "sarif", "gitlab"):
        r = subprocess.run([exe, "scan", src, "-f", fmt], cwd=cwd, capture_output=True, encoding="utf-8")
        try:
            d = json.loads(r.stdout)
            p = {"json": lambda: [x["file"] for x in d], "gitlab": lambda: [x["location"]["path"] for x in d],
                 "sarif": lambda: [x["locations"][0]["physicalLocation"]["artifactLocation"]["uri"] for x in d["runs"][0]["results"]]}[fmt]()
        except ValueError: p = "NOT JSON"
        print(f"DRIVE {sys.argv[1]} {name} {fmt} | exit={r.returncode} | {p} | {r.stderr.strip()[-90:]}")
go("plain relative", "real\\AGENTS.md", repo)
subprocess.run(["subst", "X:", str(repo)], check=True)
go("subst relative", "real\\AGENTS.md", "X:\\"); go("subst absolute", "X:\\real\\AGENTS.md", "X:\\")
s = str(repo); unc = f"\\\\localhost\\{s[0]}$" + s[2:]
m = subprocess.run(["net", "use", "Y:", unc], capture_output=True, text=True); print("net use", m.returncode, m.stderr.strip()[:100])
if m.returncode == 0:
    go("mapped relative", "real\\AGENTS.md", "Y:\\"); go("mapped absolute", "Y:\\real\\AGENTS.md", "Y:\\"); subprocess.run(["net", "use", "Y:", "/D", "/Y"], capture_output=True)
b = ctypes.create_unicode_buffer(400); ctypes.windll.kernel32.GetShortPathNameW(s, b, 400); print("short name differs:", b.value != s)
if b.value != s: go("8.3 absolute", b.value + "\\real\\AGENTS.md", repo); go("8.3 cwd", "real\\AGENTS.md", b.value)
subprocess.run(["subst", "X:", "/D"])
