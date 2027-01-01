"""«Графік і насправді»: from what neighbours wrote, the bot learns when light really came back after each outage (early / on time /
late) and shows one plain line on the site, in the bot's answer and in the Sunday post. Run: python scripts/test_facts.py"""
import datetime
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bot  # noqa: E402

K = bot.KYIV
bad = []
bot.STATS_ON = True      # off since 01.01.2027 (test_stats_off.py): the code must still work if it is switched on
bot.subs = lambda: ["3.2", "5.1"]


def sched(sub, now):
    m = now.hour * 60 + now.minute
    if sub == "3.2" and 9 * 60 <= m < 12 * 60:
        return ("sched", "09:00", "12:00")
    if sub == "5.1" and (m >= 22 * 60 or m < 60):
        return ("ann", "22:00", "01:00")
    return ("on", "", "sched")


bot.sched_now = sched
st = {"reports": []}
day0 = datetime.datetime(2026, 12, 10, tzinfo=K)
for d in range(7):
    base = day0 + datetime.timedelta(days=d)
    for hh in range(8, 14):                              # 08:00 … 13:59, every 10 minutes
        for mm in range(0, 60, 10):
            now = base.replace(hour=hh, minute=mm)
            t = now.timestamp()
            if (hh, mm) == (9, 20):
                st["reports"] += [{"u": "a", "s": "3.2", "off": True, "t": int(t)}, {"u": "b", "s": "3.2", "off": True, "t": int(t)}]
            back = (12, 0) if d < 5 else (12, 40)       # 5 days on time, 2 days 40 minutes late
            if (hh, mm) == back:
                st["reports"] += [{"u": "c", "s": "3.2", "off": False, "t": int(t) + 120}, {"u": "d", "s": "3.2", "off": False, "t": int(t) + 300}]
            bot.time.time = lambda t=t: t
            bot.fact_track(st, now)
# an outage across midnight, light back at 00:50 — 10 minutes early
n1 = datetime.datetime(2026, 12, 16, 23, 0, tzinfo=K)
bot.time.time = lambda: n1.timestamp()
bot.fact_track(st, n1)
n2 = datetime.datetime(2026, 12, 17, 0, 55, tzinfo=K)
st["reports"] += [{"u": "x", "s": "5.1", "off": False, "t": int(n2.timestamp()) - 300}, {"u": "y", "s": "5.1", "off": False, "t": int(n2.timestamp()) - 200}]
for mm in (55, 59):
    n = n2.replace(minute=mm)
    bot.time.time = lambda n=n: n.timestamp()
    bot.fact_track(st, n)
n3 = datetime.datetime(2026, 12, 17, 2, 0, tzinfo=K)
bot.time.time = lambda: n3.timestamp()
bot.fact_track(st, n3)
st["fx"]["acc"].append(["2026-12-15", "3.2"]) if "acc" in st["fx"] else st["fx"].setdefault("acc", []).append(["2026-12-15", "3.2"])
f = bot.facts(st, datetime.datetime(2026, 12, 17, 9, 0, tzinfo=K))
e = f.get("3.2") or {}
if (e.get("n"), e.get("on"), e.get("late"), e.get("lm"), e.get("acc")) != (7, 5, 2, 40, 1):
    bad.append(("3.2", e, st["fx"].get("done")))
if "5.1" in f:
    bad.append(("5.1 has only one outage — too few to show", f["5.1"]))
done51 = [x for x in st["fx"]["done"] if x[1] == "5.1"]
if done51 != [["2026-12-16", "5.1", "on", -10]]:
    bad.append(("across midnight", done51))
line = bot.fact_line(e)
if line != "📊 За тиждень, зі слів сусідів: світло давали вчасно 5 разів з 7, пізніше — 2 (в середньому на 40 хв), аварій не за графіком — 1.":
    bad.append(("line", line))
if st["fx"]["w"]:
    bad.append(("windows left open", st["fx"]["w"]))
wk = bot.week_facts_text(st, datetime.datetime(2026, 12, 17, 9, 0, tzinfo=K))
if "Черга <b>3</b>: вчасно 5 з 7" not in wk or "40 хв" not in wk:
    bad.append(("week", wk))
print("facts: all OK" if not bad else "facts: FAIL\n  " + "\n  ".join(map(str, bad)))
sys.exit(1 if bad else 0)
