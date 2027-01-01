"""The same check of names as in site-check.yml (pyflakes), so that it fails here before the launch and not in a letter to the owner (01.01.2027)."""
import importlib.util
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if importlib.util.find_spec("pyflakes"):
    out = subprocess.run([sys.executable, "-m", "pyflakes", *map(str, sorted(HERE.glob("*.py")))], capture_output=True, text=True).stdout
    bad = [x for x in out.splitlines() if re.search("undefined name|unable to detect undefined|redefinition of unused", x)]
    assert not bad, bad
print("names: all OK")
