"""«Світло за тиждень»: seven whole days or nothing. Run: python scripts/test_week.py"""
import datetime
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bot  # noqa: E402

now = datetime.datetime(2026, 12, 31, 22, 0, tzinfo=bot.KYIV)
day = lambda i: (now.date() - datetime.timedelta(days=i)).isoformat()  # noqa: E731
st = {"hist": {day(i): {s: 60 * (i + 1) for s in bot.subs()} for i in range(9)}}
w = bot.week_all(st, now)
assert (w["from"], w["to"]) == (day(6), day(0)) and set(w["m"]) == set(bot.subs()) and set(w["m"].values()) == {60 * 28}, w
assert bot.week_all(st, now + datetime.timedelta(days=1))["to"] == day(0)            # before 21:00 yesterday is the last whole day
assert bot.week_all(st, now + datetime.timedelta(days=2)) == {}                       # old numbers are not shown
del st["hist"][day(3)]
assert bot.week_all({"hist": dict(list(st["hist"].items())[:6])}, now) == {} == bot.week_all(st, now)
print("week: all OK")
