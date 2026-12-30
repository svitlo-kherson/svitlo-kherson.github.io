"""«немає» from a scheduled (announced) outage do not become «Світла немає не за графіком» once that outage is over."""
import datetime, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import bot
K = bot.KYIV
bot._queues = lambda: []                       # only the announcements here; the schedule: test_pastend.py
day = datetime.datetime(2026, 12, 25, tzinfo=K)
bot._news = lambda: {"date": "2026-12-25", "posts": [{"items": [{"subs": ["3.1", "3.2", "3.3", "6.1", "6.2", "6.3"], "from": "15:00", "to": "18:00"}]}]}
ts = lambda h, m: (day + datetime.timedelta(hours=h, minutes=m)).timestamp()
st = {"reports": [{"u": f"a{i}", "s": "6.2", "off": True, "t": int(ts(17, 30 + i))} for i in range(6)]
      + [{"u": f"b{i}", "s": "5.1", "off": True, "t": int(ts(17, 30 + i))} for i in range(6)]}
off, on = bot.live_users(st, "6.2", ts(17, 50))
assert len(off) == 6, off                       # during the outage they count (the site shows it as «за графіком»)
off, on = bot.live_users(st, "6.2", ts(18, 5))
assert len(off) == 0, off                       # after 18:00 they are gone
st["reports"].append({"u": "c", "s": "6.2", "off": True, "t": int(ts(18, 3))})
off, on = bot.live_users(st, "6.2", ts(18, 5))
assert len(off) == 1, off                       # a new «немає» after 18:00 counts
off, on = bot.live_users(st, "5.1", ts(18, 5))
assert len(off) == 6, off                       # other підчерги untouched
bot._news = lambda: {"date": "2026-12-24", "posts": [{"items": [{"subs": ["6.2"], "from": "15:00", "to": "18:00"}]}]}
off, on = bot.live_users({"reports": st["reports"][:6]}, "6.2", ts(18, 5))
assert len(off) == 6, off                       # yesterday's announcement does not apply
print("ok")
