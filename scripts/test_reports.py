"""Regression test for the reports of neighbours («немає світла» / «світло є»).  Run:  python scripts/test_reports.py"""
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import bot  # noqa: E402
bot._news = lambda: {}                  # no announcement: «є» written before an announced outage does not count (test_beforeann.py)
bot.windows_over = lambda *a, **k: []   # today's real announcements and schedule must not change these synthetic cases (tested in test_annended.py, test_pastend.py)

T = int(time.time())


def rows(*items):
    return {"reports": [{"u": u, "s": "5.2", "off": off, "t": T - age} for u, off, age in items]}


def main():
    bad = []

    def check(name, got, want):
        if got != want:
            bad.append(f"{name}: expected {want}, got {got}")

    # five people without light 25 minutes ago; one says «світло є» — not enough, they still count
    check("one «on» does not close", bot.count_off(rows(*[(f"a{i}", True, 1500) for i in range(5)], ("b0", False, 60)), "5.2"), 5)
    # two different neighbours say «світло є» later — the earlier «немає» are over
    check("two «on» close the earlier «off»", bot.count_off(rows(*[(f"a{i}", True, 1500) for i in range(5)], ("b0", False, 120), ("b1", False, 60)), "5.2"), 0)
    # a new «немає» after the «світло є» counts again (the outage came back)
    check("new «off» after «on» counts", bot.count_off(rows(*[(f"a{i}", True, 1500) for i in range(5)], ("b0", False, 300), ("b1", False, 240), ("c0", True, 30)), "5.2"), 1)
    # an old report (more than the window) never counts
    check("old report ignored", bot.count_off(rows(("a0", True, 4000)), "5.2"), 0)
    off, on = bot.live_users(rows(("a0", True, 500), ("b0", False, 100), ("b1", False, 50)), "5.2")
    check("live users", (len(off), len(on)), (0, 2))
    for b in bad:
        print("✗", b)
    print("reports:", "all OK" if not bad else f"{len(bad)} failed")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
