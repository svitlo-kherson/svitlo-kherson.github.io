"""«🎯 Чи збігався графік зі словами сусідів» (accuracy.py). Run: python scripts/test_accuracy.py"""
import datetime
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import accuracy  # noqa: E402
import bot  # noqa: E402

bot._queues = lambda: [{"q": 1, "times": [["09:00", "12:00"], ["18:00", "21:00"]]}, {"q": 2, "times": [["12:00", "15:00"]]},
                       {"q": 3, "times": [["06:00", "09:00"]]}, {"q": 4, "times": [["09:00", "12:00"]]}]
NEWS = {}
bot._news = lambda: NEWS
bot.ANN_H.clear()
bot.AB_NOW = {}
D = datetime.datetime(2027, 1, 3, tzinfo=bot.KYIV)          # a Sunday


def at(h, m=0, d=0):
    return D + datetime.timedelta(days=d, hours=h, minutes=m)


def ann(*w, d=D):
    NEWS.clear()
    NEWS.update({"date": d.date().isoformat(), "ann_d": d.date().isoformat(),
                 "posts": [{"at": "06:00", "items": [{"subs": s, "from": a, "to": b} for s, a, b in w]}]})


def say(st, t, sub, off, n, who="u"):
    """n people write it at the moment t and the bot sees it at once."""
    st["reports"] = [r for r in st["reports"] if t.timestamp() - r["t"] < bot.KEEP]
    st["reports"] += [{"u": f"{who}{i}", "s": sub, "off": off, "t": int(t.timestamp())} for i in range(n)]
    accuracy.note(st, t)


def new():
    st = {"reports": [], "web": []}
    accuracy.note(st, at(0, 0, -1))
    return st


ann((["1.1", "1.2"], "09:00", "12:00"), (["2.1"], "12:00", "15:00"))
st = new()
say(st, at(9, 5), "1.1", False, 5, "x")           # the first minutes of an outage: light is only being switched, not a mistake
say(st, at(9, 30), "1.1", True, 4)                # confirmed
say(st, at(10, 30), "1.2", False, 5)              # announced «немає», but there is light
say(st, at(12, 10), "1.1", True, 4)               # ten minutes after the end: too early to blame
say(st, at(12, 50), "1.1", True, 6)               # not given back
say(st, at(13, 50), "1.1", True, 9)               # …the same mistake goes on
say(st, at(13, 55), "3.1", True, 3)               # nothing explains it
say(st, at(16, 30), "4.1", True, 2)               # two people are not enough
say(st, at(11, 30, 0), "2.1", True, 1)
say(st, at(18, 30), "1.3", False, 3)              # in the schedule, not announced: «точно невідомо»
assert "u0" in json.dumps(st["cmp"]["p"]), "until the hour is closed it is known who wrote"
accuracy.note(st, at(20, 50))
c = st["cmp"]
assert not c["p"] and not any(isinstance(v, str) and v.startswith("u") for x in c["c"] for v in x), c
g = accuracy.gather(c, 0)
assert g["ok"] == 1 and not g["acc"], g
assert [x[0] for x in g["light"]] == ["1.2"] and g["light"][0][4:] == ["ann", "09:00–12:00"], g
assert [(x[0], x[3], x[4]) for x in g["dark"]] == [("1.1", 9, "after"), ("3.1", 3, "on")], g
assert g["dark"][0][2] - g["dark"][0][1] == 3600, g
assert g["unk"] == [0, 1], g
n = len(c["c"])
accuracy.note(st, at(20, 52))
assert len(c["c"]) == n, "the same reports are not counted twice"

# one person changes their mind within the hour: the last word; people who disagree are nobody's mistake
st = new()
say(st, at(16, 10), "4.1", True, 3)
st["reports"] = []
say(st, at(16, 40), "4.1", False, 3)
say(st, at(16, 45), "2.1", True, 3)
say(st, at(16, 46), "2.1", False, 3, "v")
accuracy.note(st, at(18, 0))
g = accuracy.gather(st["cmp"], 0)
assert not g["dark"] and not g["light"] and g["n"] == 2, g

# ХМВА announced it after it had begun
ann()
st = new()
say(st, at(16, 20), "4.1", True, 4)
ann((["4.1"], "16:00", "18:00"))
accuracy.note(st, at(17, 50))
assert accuracy.gather(st["cmp"], 0)["dark"][0][4] == "told", st["cmp"]

# a big accident is not a mistake of the schedule: three черги at once, or an official post
ann()
st = new()
for m, s in enumerate(("4.1", "3.1", "2.1")):
    say(st, at(17, 10 + m), s, True, 5)
accuracy.note(st, at(19, 0))
g = accuracy.gather(st["cmp"], 0)
assert not g["dark"] and len(g["acc"]) == 1, g
st = new()
bot.AB_NOW = {"why": "official"}
say(st, at(17, 10), "4.1", True, 5)
bot.AB_NOW = {}
accuracy.note(st, at(19, 0))
g = accuracy.gather(st["cmp"], 0)
assert not g["dark"] and len(g["acc"]) == 1, g
assert "Великі аварії" in accuracy.report(st, at(20, 1))

# the same подчерга three days: worth a look; an old check is forgotten; the text fits one message
st = new()
st["cmp"]["from"] = 0
h = lambda d, hh: int(at(hh, 0, d).timestamp())  # noqa: E731
st["cmp"]["c"] = [[h(-d, 14), "4.2", "on", "", 7, 0] for d in range(3)]
assert "4.2 розходиться 3 дні" in accuracy.report(st, at(20, 1))
st["cmp"]["c"] = [[h(-d, hh), f"{q}.{s}", k, "18:00", 20, 0] for d in range(7) for hh, k in ((1, "on"), (6, "late"), (11, "early"), (16, "told"))
                  for q in (1, 2) for s in (1, 2, 3)]
text = accuracy.report(st, at(20, 1))
assert len(text) < 4000, len(text)
st["cmp"]["c"] = [[h(-9, 14), "4.2", "on", "", 7, 0]]
accuracy.note(st, at(20, 1))
assert not st["cmp"]["c"]
assert "Замало відповідей" in accuracy.report(st, at(20, 1))

# once, on Sunday from 20:00, to the owner only; kept encrypted
sent = []
bot.admins = lambda: [1]
bot.api = lambda m, **k: sent.append((m, k))
accuracy.weekly(st, at(19, 59))
accuracy.weekly(st, at(21, 0, -1))
assert not sent
accuracy.weekly(st, at(20, 1))
accuracy.weekly(st, at(20, 3))
assert len(sent) == 1 and sent[0][1]["chat_id"] == 1, sent
bot.handle_admin(1, "/zvirka", st)
assert len(sent) == 2 and "Чи збігався" in sent[1][1]["text"]
assert "cmp" in bot.PRIVATE and "cmp" not in bot.seal(st) and bot.unseal(bot.seal(st))["cmp"] == st["cmp"]
print("accuracy: all OK")
