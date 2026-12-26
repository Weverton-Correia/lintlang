"""Links, scale, concurrency and odd Windows paths. One line per case."""
import concurrent.futures as cf, json, os, pathlib, platform, struct, subprocess, sys, tempfile, time
WIN = os.name == "nt"
exe = str(pathlib.Path(sys.executable).with_name("lintlang.exe" if WIN else "lintlang"))
top = pathlib.Path(tempfile.mkdtemp()).resolve(); repo = top / "repo"; repo.mkdir(); (repo / ".git").mkdir(); os.chdir(repo)
T = "# T\n\nAlways retry forever until the export succeeds.\n"
print("ENV", platform.platform(), platform.machine(), sys.version.split()[0], struct.calcsize("P") * 8, "bit")
def go(*a, **k): return subprocess.run([exe, *a], capture_output=True, encoding="utf-8", errors="replace", timeout=90, **k)
def paths(r, fmt):
    try: d = json.loads(r.stdout)
    except ValueError: return "NOT JSON"
    if fmt == "sarif": return [x["locations"][0]["physicalLocation"]["artifactLocation"]["uri"] for x in d["runs"][0]["results"]]
    if fmt == "gitlab": return [x["location"]["path"] for x in d]
    return [(x["file"], len(x["structural_findings"])) for x in d]
def show(name, r, fmt="json", extra=""):
    tb = " TRACEBACK" if "Traceback" in r.stdout + r.stderr else ""
    print(f"MORE {name} | exit={r.returncode} | {paths(r, fmt)}{tb} {extra}| {r.stderr.strip()[-150:]!r}")
(repo / "real").mkdir(); (repo / "real/AGENTS.md").write_text(T); (top / "out").mkdir(); (top / "out/AGENTS.md").write_text(T)
def link(kind, dst, src):
    if kind == "junction": subprocess.run(["cmd", "/c", "mklink", "/J", str(dst), str(src)], check=True, capture_output=True)
    else: os.symlink(src, dst, target_is_directory=True)
for kind in (["symlink", "junction"] if WIN else ["symlink"]):
    for tag, src in (("in", repo / "real"), ("out", top / "out")):
        d = repo / f"{kind}-{tag}"
        try: link(kind, d, src)
        except Exception as e: print("MORE setup", kind, tag, repr(e)); continue
        for fmt in ("json", "sarif", "gitlab"): show(f"dir {kind} {tag} {fmt}", go("scan", f"{d.name}/AGENTS.md", "-f", fmt), fmt)
show("discover ignores links", go("scan", "--discover", ".", "-f", "json"))
big = repo / "big.md"; big.write_text("# T\n\n" + "Write a short greeting for the user today.\n" * 20000)
t = time.time(); r = go("scan", "big.md", "-f", "json"); show("big file", r, extra=f"{big.stat().st_size//1024} KiB "); print(f"TIME big file {time.time()-t:.1f}s")
many = repo / "many"
for i in range(500): (many / f"d{i}").mkdir(parents=True); (many / f"d{i}/AGENTS.md").write_text(T)
t = time.time(); r = go("scan", "--discover", "many", "-f", "json"); n = json.loads(r.stdout)
print(f"MORE 500 files | exit={r.returncode} | rows={len(n)}"); print(f"TIME 500 files {time.time()-t:.1f}s")
with cf.ThreadPoolExecutor(4) as ex: rs = list(ex.map(lambda _: go("scan", "real/AGENTS.md", "-f", "json"), range(16)))
print(f"MORE 16 parallel runs | exits={sorted({x.returncode for x in rs})} | distinct outputs={len({x.stdout for x in rs})}")
(repo / "race.md").write_text("# Instructions\n\nDon't be verbose.\n")
with cf.ThreadPoolExecutor(4) as ex: rs = list(ex.map(lambda _: go("scan", "race.md", "--fix", "--backup"), range(4)))
print(f"MORE parallel --fix --backup | traceback={any('Traceback' in x.stderr for x in rs)} | backup intact={(repo/'race.md.lintlang.bak').read_text().endswith('verbose.' + chr(10))} | leftovers={[p.name for p in repo.iterdir() if p.name.startswith(('race', '.race', 'tmp')) and p.name not in ('race.md', 'race.md.lintlang.bak')]}")
if WIN:
    show("alternate data stream", go("scan", "real/AGENTS.md::$DATA", "-f", "json"))
    show("trailing dot", go("scan", "real/AGENTS.md.", "-f", "json"))
    show("mixed separators", go("scan", ".\\real/..\\real\\AGENTS.md", "-f", "sarif"), "sarif")
    show("UPPERCASE sarif", go("scan", "REAL\\agents.md", "-f", "sarif"), "sarif")
    for dev in ("CON.md", "AUX"): 
        try: show(f"device {dev}", go("scan", dev, "-f", "json", stdin=subprocess.DEVNULL))
        except subprocess.TimeoutExpired: print(f"MORE device {dev} | HANG over 90s")
    subprocess.run(["subst", "X:", str(repo)], check=True)
    show("subst drive", go("scan", "X:\\real\\AGENTS.md", "-f", "sarif", cwd="X:\\"), "sarif"); subprocess.run(["subst", "X:", "/D"])
