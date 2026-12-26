"""Run the CLI in a real pseudo console (ConPTY) under several code pages."""
import pathlib, re, sys, time
from winpty import PtyProcess
exe = str(pathlib.Path(sys.executable).with_name("lintlang.exe"))
pathlib.Path("tty.md").write_text("# Demo\n\nWrite a short greeting.\n", encoding="utf-8")
for cp in (65001, 1252, 850, 437):
    p = PtyProcess.spawn(["cmd.exe", "/c", f'chcp {cp} >nul & "{exe}" scan tty.md & call echo CODE=%^errorlevel%'], dimensions=(60, 160))
    out = ""; end = time.time() + 30
    while time.time() < end:
        try: out += p.read(4096)
        except EOFError: break
    out = re.sub(r"\x1b\[[0-9;?]*[A-Za-z]|\x1b\][^\x07]*\x07", "", out)
    print(f"TTY cp{cp} | check mark: {chr(0x2705) in out} | rule line: {chr(0x2500)*5 in out} | PASS: {'PASS' in out} | traceback: {'Traceback' in out} | {re.findall(r'CODE=\S+', out)}")
