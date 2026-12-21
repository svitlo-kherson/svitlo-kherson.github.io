"""Regression test: the guard restarts the main loop only when it is really silent.  Run:  python scripts/test_guard.py"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import guard  # noqa: E402

bad = []
NOW = 1_800_000_000


def iso(t):
    import time
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t))


def run(status, started_min_ago):
    return {"id": 1, "status": status, "run_started_at": iso(NOW - started_min_ago * 60), "created_at": iso(NOW - started_min_ago * 60)}


for name, age, active, want in (
        ("the bot wrote 5 min ago", 5, [run("in_progress", 200)], "ok"),
        ("silent 40 min, a run started 3 h ago, not yet «stuck»", 40, [run("in_progress", 180)], "wait"),
        ("silent 60 min, the run started 3 h ago: stuck", 60, [run("in_progress", 180)], "restart"),
        ("silent 60 min, the run started 10 min ago: give it time", 60, [run("in_progress", 10)], "wait"),
        ("silent 35 min, no run at all: the chain broke", 35, [], "start"),
        ("the loop ended 5 min ago and nothing runs: start at once", 5, [], "start"),
        ("the bot wrote 1 min ago, but no run at all (crashed): start", 1, [], "start"),
        ("silent 35 min, a run is queued", 35, [run("queued", 1)], "wait"),
        ("silent 2 h, a run is queued but never starts", 120, [run("pending", 100)], "start")):
    got = guard.decide(age, active, NOW)[0]
    if got != want:
        bad.append(f"{name}: {got}, want {want}")
for b in bad:
    print("✗", b)
print("guard:", "all OK" if not bad else f"{len(bad)} failed")
sys.exit(1 if bad else 0)
