"""«Світло вже є, відключення закінчилось раніше»: only by what neighbours wrote after the outage began (30.12, 21:00)."""
import datetime, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import bot
K = bot.KYIV
at = lambda h, m: datetime.datetime(2026, 12, 30, h, m, tzinfo=K)
bot._queues = lambda: [{"q": q, "times": []} for q in range(1, 7)]
bot._news = lambda: {"date": "2026-12-30", "posts": [{"at": "20:48", "items": [{"subs": ["2.1"], "from": "21:00", "to": "00:00"}]}]}
bot.subs = lambda: ["2.1", "2.2"]
bot.topics = lambda: {"light": 1}
bot._chat = lambda: -100
sent, told = [], []
bot.api = lambda m, **k: sent.append(k["text"]) or {"message_id": 1}
bot.tell_subs = lambda st, sub, text, joy=False: told.append(sub)
rep = lambda n, h, m, off=False: [{"u": f"{h}{m}{off}{i}", "s": "2.1", "off": off, "t": int(at(h, m).timestamp())} for i in range(n)]
st = {"reports": rep(11, 20, 50), "web": []}
for h, m in ((21, 0), (21, 14), (21, 35), (21, 48)):
    bot.early_back(st, at(h, m))
assert not sent and not told, sent                       # «є» of 20:50 is about the time before the outage
st["reports"] += rep(3, 21, 5)
st2 = {"reports": rep(2, 21, 30), "web": []}
bot.early_back(st2, at(21, 45))
assert not sent                                          # two neighbours are not enough (TRUTH)
bot.early_back(st, at(21, 20)); bot.early_back(st, at(21, 40))
assert not sent                                          # the light was just switched off late
st["reports"] += rep(4, 21, 12, off=True) + rep(5, 22, 30)
bot.early_back(st, at(22, 32))
assert len(sent) == 1 and "світло <b>є</b>" in sent[0] and "раніше" not in sent[0] and "5)" not in sent[0] and told == ["2.1"], sent
bot.early_back(st, at(22, 40)); assert len(sent) == 1    # once per outage
print("early back ok")
