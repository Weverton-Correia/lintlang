"""Edge cases for the installed CLI. One line per case; compare lines across systems."""
import json, os, pathlib, shutil, stat, subprocess, sys, tempfile
WIN = os.name == "nt"
exe = str(pathlib.Path(sys.executable).with_name("lintlang.exe" if WIN else "lintlang"))
root = pathlib.Path(tempfile.mkdtemp()).resolve() / "caf\u00e9 demo"
root.mkdir(); os.chdir(root)
TEXT = "# Demo\n\nWrite a short greeting.\n"
BAD = "# Instructions\n\nDon't be verbose.\n\nKeep retrying the caf\u00e9 request until it succeeds.\n\nSauda\u00e7\u00e3o \u2705 \u65e5\u672c.\n"
bad = 0
def put(p, t, enc="utf-8", nl="\n"):
    p = pathlib.Path(p); p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(t.replace("\n", nl).encode(enc)); return str(p)
def run(name, *a, inp=None, env=None, parse=False, show=False, cwd=None):
    global bad
    try:
        r = subprocess.run([exe, *a], input=inp, capture_output=True, cwd=cwd, timeout=60,
                           env={**os.environ, **(env or {})})
    except Exception as e:
        bad += 1; print(f"CASE {name} | HARNESS {type(e).__name__}: {e}"); return None
    notes = []
    for label, b in (("stdout", r.stdout), ("stderr", r.stderr)):
        try: b.decode("utf-8")
        except UnicodeDecodeError: notes.append(f"{label} NOT UTF-8"); bad += 1
    if b"Traceback" in r.stderr + r.stdout: notes.append("TRACEBACK"); bad += 1
    if parse:
        try:
            d = json.loads(r.stdout.decode("utf-8"))
            if isinstance(d, list) and d and "verdict" in d[0]:
                notes.append(str([(x["verdict"], [f.get("code", f.get("pattern_id")) for f in x["structural_findings"]]) for x in d]))
            else: notes.append("json ok")
        except Exception as e: notes.append(f"BAD JSON {type(e).__name__}")
    print(f"CASE {name} | exit={r.returncode} | {' ; '.join(notes)}")
    if show or r.returncode not in (0, 1) or "TRACEBACK" in notes:
        print("   >", (r.stderr or r.stdout).decode("utf-8", "replace").strip()[-300:].replace("\r", "").replace("\n", " / "))
    return r
put("AGENTS.md", TEXT); put("bad.md", BAD)
for f in ("terminal", "markdown", "json", "sarif", "gitlab", "review"):
    run(f"format {f}", "scan", "bad.md", "-f", f, parse=f in ("json", "sarif", "gitlab"))
for e in ("cp1252", "cp437", "ascii"):
    run(f"PYTHONIOENCODING={e}", "scan", "bad.md", env={"PYTHONIOENCODING": e})
run("fail-on review", "scan", "bad.md", "--fail-on", "review", "-f", "json", parse=True)
run("fail-under 100", "scan", "bad.md", "--fail-under", "100")
for n in ("instru\u00e7\u00f5es do agente.md", "\U0001f389 festa.md", "\u65e5\u672c\u8a9e.md", "a&b (1) [x] 100%.md"):
    put(n, BAD); run(f"filename {ascii(n)}", "scan", n, "-f", "json", parse=True)
run("CRLF", "scan", put("crlf.md", BAD, nl="\r\n"), "-f", "json", parse=True)
run("UTF-8 BOM", "scan", put("bom.md", BAD, "utf-8-sig"), "-f", "json", parse=True)
run("UTF-16 input", "scan", put("u16.md", BAD, "utf-16"))
run("cp1252 input", "scan", put("ansi.md", "# T\n\nSauda\u00e7\u00e3o.\n", "cp1252"))
run("empty file", "scan", put("empty.md", ""))
run("missing file", "scan", "nope.md")
run("no arguments", "scan")
run("absolute path", "scan", str(root / "bad.md"), "-f", "json", parse=True)
put("sub dir/docs/AGENTS.md", BAD); put("sub dir/CLAUDE.md", TEXT)
run("native separators", "scan", os.path.join("sub dir", "docs", "AGENTS.md"), "-f", "json", parse=True)
run("forward slashes", "scan", "sub dir/docs/AGENTS.md", "-f", "json", parse=True)
run("directory", "scan", "sub dir", "-f", "json", parse=True)
run("discover", "scan", "--discover", "sub dir", "-f", "json", parse=True)
run("exclude glob", "scan", "--discover", ".", "--exclude", "docs/**", "-f", "json", cwd="sub dir", parse=True)
run("stdin", "scan", "-", "--stdin-filename", "AGENTS.md", "-f", "json", inp=BAD.encode(), parse=True)
run("stdin CRLF", "scan", "-", "--stdin-filename", "AGENTS.md", "-f", "json", inp=BAD.replace("\n", "\r\n").encode(), parse=True)
run("preflight stdin", "preflight", "-", "--format", "json", inp="Is it true that caf\u00e9?".encode(), parse=True)
run("baseline write", "scan", "bad.md", "--write-baseline", "base line.json")
run("baseline no overwrite", "scan", "bad.md", "--write-baseline", "base line.json")
run("baseline read", "scan", "bad.md", "--baseline", "base line.json", "--fail-on", "review", "-f", "json", parse=True)
for nl, tag in (("\n", "LF"), ("\r\n", "CRLF")):
    p = pathlib.Path(put(f"fix {tag}.md", BAD, nl=nl)); before = p.read_bytes()
    run(f"fix dry-run {tag}", "scan", str(p), "--fix", "--dry-run"); print("   > unchanged:", p.read_bytes() == before)
    run(f"fix backup {tag}", "scan", str(p), "--fix", "--backup")
    after = p.read_bytes(); bak = pathlib.Path(str(p) + ".lintlang.bak")
    print("   > changed:", after != before, "| backup exact:", bak.exists() and bak.read_bytes() == before,
          "| newlines kept:", (b"\r\n" in after) == (nl == "\r\n") and after.count(b"\n") == (after.count(b"\r\n") if nl == "\r\n" else after.count(b"\n")))
    p.write_bytes(before); run(f"fix backup exists {tag}", "scan", str(p), "--fix", "--backup"); print("   > source kept:", p.read_bytes() == before)
p = pathlib.Path(put("readonly.md", BAD)); before = p.read_bytes(); p.chmod(stat.S_IREAD)
run("fix read-only", "scan", str(p), "--fix"); print("   > source kept:", p.read_bytes() == before)
if shutil.which("git"):
    g = root / "repo \u00e9"; put(g / "AGENTS.md", BAD); put(g / "\u00e7/CLAUDE.md", TEXT)
    for c in (["init", "-q"], ["add", "."]): subprocess.run(["git", *c], cwd=g, check=True, capture_output=True)
    run("git-index", "scan", "--git-index", "-f", "json", cwd=g, parse=True)
    run("init --github", "init", "--github", cwd=g); run("init --check", "init", "--github", "--check", cwd=g)
deep = root / "/".join(["d" * 50] * 6) / "AGENTS.md"
try:
    if WIN:
        q = "\\\\?\\" + str(deep); os.makedirs(os.path.dirname(q)); open(q, "wb").write(BAD.encode())
    else: put(deep, BAD)
    run("path over 260 chars", "scan", str(deep), "-f", "json", parse=True)
    run("discover over 260", "scan", "--discover", ".", "-f", "json", "--exclude", "*.txt", parse=True, cwd="d" * 50)
except OSError as e: print("CASE long path | setup failed", e)
if WIN:
    s = str(root / "bad.md")
    run("lowercase drive", "scan", s[0].lower() + s[1:], "-f", "json", parse=True)
    run("UPPERCASE name", "scan", "BAD.MD", "-f", "json", parse=True)
    run("UNC path", "scan", f"\\\\localhost\\{s[0]}$" + s[2:], "-f", "json", parse=True)
    run("extended path", "scan", "\\\\?\\" + s, "-f", "json", parse=True)
    run("NUL device", "scan", "NUL")
    (root / "jt").mkdir()
    subprocess.run(["cmd", "/c", "mklink", "/J", "jt\\link", "sub dir"], capture_output=True)
    run("junction discover", "scan", "--discover", "jt", "--allow-empty", show=True)
    import ctypes
    k = ctypes.windll.kernel32; k.CreateFileW.restype = ctypes.c_void_p
    h = k.CreateFileW(s, 0x80000000, 0, None, 3, 0, None)
    run("file locked by another process", "scan", "bad.md", show=True); k.CloseHandle(ctypes.c_void_p(h))
print("SUSPECT COUNT", bad)
