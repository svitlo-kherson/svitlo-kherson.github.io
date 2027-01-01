"""«Немає», written during an outage, does not count once it is over: midnight (31.12, 00:14), unannounced hours of the schedule, the public counts."""
import datetime, json, pathlib, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import bot
K = bot.KYIV
at = lambda d, h, m=0: datetime.datetime(2026, 12, d, h, m, tzinfo=K).timestamp()
NEWS = {"date": "2026-12-30", "posts": [{"at": "20:48", "items": [{"subs": ["2.2", "5.3", "6.1"], "from": "21:00", "to": "00:00"}]}]}
bot._news = lambda: NEWS
bot._queues = lambda: [{"q": q, "times": [["18:00", "21:00"]] if q in (1, 4) else [["21:00", "00:00"]] if q in (2, 5) else []} for q in range(1, 7)]
rep = lambda s, n, t, off=True, w="": [{"u": f"{s}{off}{w}{i}", "s": s, "off": off, "t": int(t)} for i in range(n)]
st = {"web": []}
bot.ann_remember(st)
assert st["annh"] == {"2026-12-30": [[["2.2", "5.3", "6.1"], "21:00", "00:00"]]}
NEWS = {"date": "2026-12-31", "posts": []}                   # after midnight; a restart: only the saved state is left
bot.ANN_H.clear()
bot.ann_remember(st)
now = at(31, 0, 14)
st["reports"] = rep("2.2", 2, at(30, 23, 45)) + rep("5.3", 17, at(30, 23, 50)) + rep("5.3", 6, at(31, 0, 5), w="n") + rep("6.1", 9, at(30, 23, 40)) + rep("3.1", 6, at(30, 23, 50))
n = lambda s, t=now: len(bot.live_users(st, s, t)[0])
assert (n("2.2"), n("5.3"), n("6.1"), n("3.1")) == (0, 6, 0, 6)       # 6.1: off by the announcement only; 3.1 had no outage
assert bot.after_end("5.3", now) == "24:00" and bot.after_end("3.1", now) == ""
assert bot.ended_recently("6.1", datetime.datetime.fromtimestamp(now, K)) == "24:00"
# the schedule's hours that ХМВА did not announce: still counted while they last, not after
st["reports"] = rep("4.3", 40, at(30, 20, 45)) + rep("4.3", 5, at(30, 21, 3), w="n")
assert n("4.3", at(30, 21, 5)) == 5
st["reports"] = st["reports"][:40]
assert n("4.3", at(30, 20, 55)) == 40
# reports.json: no line for a підчерга with nothing left, «last» only of what counts
st["reports"] = rep("2.2", 2, at(30, 23, 45)) + rep("5.3", 17, at(30, 23, 50)) + rep("5.3", 6, at(31, 0, 5), w="n")
bot.OUT = pathlib.Path(tempfile.mkdtemp()) / "reports.json"
bot.STATE = bot.OUT.with_name("bot.json")        # write_out writes the state too: never over the real bot.json
real, bot.time.time = bot.time.time, lambda: now
try:
    bot.write_out(st, "b")
finally:
    bot.time.time = real
out = json.loads(bot.OUT.read_text(encoding="utf-8"))["subs"]
assert out == {"5.3": {"off": 5, "on": 0, "last": "00:00", "after": "24:00"}}, out
print("past the end ok")
