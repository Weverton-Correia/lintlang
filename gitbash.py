"""pytest plugin: make subprocess use Git Bash by full path."""
import subprocess
_p = subprocess.Popen.__init__
def init(self, args, *a, **k):
    if isinstance(args, (list, tuple)) and args and args[0] == "bash": args = [r"C:\Program Files\Git\bin\bash.exe", *args[1:]]
    return _p(self, args, *a, **k)
subprocess.Popen.__init__ = init
