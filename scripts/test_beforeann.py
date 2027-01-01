"""«Є», written before an announced outage began, is not about the light in it (01.01, 21:13); an accident of yesterday says «учора» in the summary."""
import datetime, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import bot
K = bot.KYIV
at = lambda h, m=0, d=1: datetime.datetime(2027, 1, d, h, m, tzinfo=K).timestamp()
bot._news = lambda: {"date": "2027-01-01", "posts": [{"at": "20:48", "items": [{"subs": ["2.1"], "from": "21:00", "to": "00:00"}]}]}
bot._queues = lambda: [{"q": q, "times": [["21:00", "00:00"]] if q == 2 else []} for q in range(1, 7)]
rep = lambda s, n, t, off=False: [{"u": f"{s}{off}{t}{i}", "s": s, "off": off, "t": int(t)} for i in range(n)]
on = lambda s, t, st: len(bot.live_users(st, s, t)[1])
st = {"web": [], "reports": rep("2.1", 3, at(20, 40)) + rep("2.3", 3, at(20, 40)) + rep("1.1", 3, at(20, 40))}
assert on("2.1", at(20, 59), st) == 3                       # before it begins they count
st["reports"] += rep("2.1", 2, at(21, 5))
assert on("2.1", at(21, 13), st) == 0                       # in it they do not, nor do its first minutes
assert on("2.3", at(21, 13), st) == 3 and on("1.1", at(21, 13), st) == 3          # nothing announced for these
st["reports"] += rep("2.1", 2, at(21, 20)) + rep("2.1", 4, at(20, 50), True)
assert on("2.1", at(21, 30), st) == 2                       # light is on although it was announced: still said
st["reports"] = rep("2.1", 4, at(20, 50), True)
assert len(bot.live_users(st, "2.1", at(21, 13))[0]) == 4   # «немає» is not touched
# the summary of 1 January
sent = []
bot.topics, bot._chat = lambda: {"light": 8}, lambda: 1
bot.api = lambda m, **k: sent.append(k.get("text", "")) or {"message_id": 1}
day = {"d": "2027-01-01", "acc": [["1.3", "учора 21:30", "", 5, ""], ["4.3", "13:30", "14:30", 7, ""], ["5.1", "13:30", "13:31", 7, ""]]}
bot.evening_summary({"reports": [], "day": day}, datetime.datetime(2027, 1, 1, 21, 0, tzinfo=K))
t = "\n".join(sent)
assert "1.3</b> — з 21:30 учора, далі нових" in t and "4.3</b> — з 13:30 до 14:30" in t and "5.1</b> — з 13:30 недовго" in t, t
print("before the announced outage: ok")
