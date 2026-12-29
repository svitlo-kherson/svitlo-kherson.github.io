#!/usr/bin/env python3
"""Runs every scripts/test_*.py, several at a time (one per processor core), and prints how long each took.
A test that fails or hangs adds a line to site_check_problems.txt (the text of the alert) as soon as it ends.

  python scripts/run_tests.py                    # all tests
  python scripts/run_tests.py test_addr.py …     # only these
"""
import concurrent.futures as cf
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LIMIT = 360                                              # seconds for one test file
SLOW = ("test_newfile.py", "test_universal.py", "test_formats.py", "test_spell.py", "test_addr.py")    # started first, so none of them is left for the end


def run(path):
    t = time.monotonic()
    try:
        r = subprocess.run([sys.executable, str(path)], cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=LIMIT)
        out, why = r.stdout, "" if r.returncode == 0 else "не пройшов"
    except subprocess.TimeoutExpired as e:
        out, why = e.stdout or b"", f"обірвано: не вклався у {LIMIT} с"
    return path, out.decode("utf-8", "replace").rstrip(), why, time.monotonic() - t


def main(names):
    tests = [ROOT / "scripts" / Path(n).name for n in names] or sorted((ROOT / "scripts").glob("test_*.py"))
    tests.sort(key=lambda p: SLOW.index(p.name) if p.name in SLOW else len(SLOW))
    bad, t = 0, time.monotonic()
    with cf.ThreadPoolExecutor(os.cpu_count() or 2) as ex:
        for f in cf.as_completed([ex.submit(run, p) for p in tests]):
            path, out, why, sec = f.result()
            print(f"== scripts/{path.name} ({sec:.0f} с){' ✗ ' + why if why else ''}\n{out}", flush=True)
            if why:
                bad += 1
                with open(ROOT / "site_check_problems.txt", "a", encoding="utf-8") as pf:
                    pf.write(f"- тест scripts/{path.name} {why}\n")
    print(f"тестів: {len(tests)}, не пройшло: {bad}, разом {time.monotonic() - t:.0f} с")
    return 1 if bad or not tests else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
