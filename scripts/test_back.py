"""«💡 Написати мені, коли дадуть світло»: the button shows only while the light is off; the bot writes once at the time,
waits if ХМВА extended the outage, the answer «Так, є» is a neighbour report, the «thank you» line is at most weekly.
Run: python scripts/test_back.py"""
import datetime
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bot  # noqa: E402

KY = bot.KYIV
sent = []
bot.api = lambda m, **k: sent.append((m, k)) or {"message_id": 1, "ok": True}
bot.admins = lambda: set()
bad = []
sub = "6.2"
news = {"date": "2026-12-21", "posts": [{"items": [{"subs": ["6.1", "6.2", "6.3"], "from": "15:00", "to": "18:00"}]}]}
bot._news = lambda: news
bot.announced = lambda s, key="posts": [("15:00", "18:00")] if s.startswith("6.") else []
bot.ann_day = lambda now=None: True
bot.subs = lambda: ["6.1", "6.2", "6.3", "1.1"]
at = lambda h, m: datetime.datetime(2026, 12, 21, h, m, tzinfo=KY)  # noqa: E731

if bot.off_until(sub, at(16, 0)) != "18:00":
    bad.append(("off now → until 18:00", bot.off_until(sub, at(16, 0))))
if bot.off_until(sub, at(19, 0)) is not None:
    bad.append("light is on → no time")
if bot.off_until("1.1", at(16, 0)) is not None:
    bad.append("ХМВА announces today, 1.1 not announced → no button")

st = {"reports": []}
t = bot.back_ask(st, 7, 7, sub, at(16, 0))
if "18:00" not in t or "bk" not in st:
    bad.append(("ask remembered", t, st))
e0 = next(iter(st["bk"].values()))
if e0["c"] in ("7", 7) or bot._dec(e0["c"]) != 7:   # the chat id is never kept in the clear (bot.json is public)
    bad.append(("chat id must be encrypted", dict(e0)))
sent.clear()
if bot.back_notify(st, at(17, 30)) or sent:
    bad.append("too early: nothing yet")
bot.announced = lambda s, key="posts": [("15:00", "19:00")] if s.startswith("6.") else []   # ХМВА extended it
bot.back_notify(st, at(18, 5))
if sent or "bk" not in st:
    bad.append(("extended: wait for 19:00", sent))
bot.announced = lambda s, key="posts": [("15:00", "19:00")] if s.startswith("6.") else []
bot.back_notify(st, at(19, 2))
msgs = [re.sub(r"<[^>]+>", "", k.get("text", "")) for m, k in sent if m == "sendMessage"]
if len(msgs) != 1 or "мали дати" not in msgs[0] or sent[0][1].get("chat_id") != 7:
    bad.append(("one message at the new time to the right chat", sent))
if "bk" in st:
    bad.append("asked once — forgotten after")
sent.clear()
bot.back_notify(st, at(19, 30))
if sent:
    bad.append("never twice")

# the answer «Так, є» is a report that the light is back; «Подякувати» at most once a week
cb = lambda d: {"id": "1", "data": d, "message": {"chat": {"id": 7}}, "from": {"id": 7}}  # noqa: E731
sent.clear()
bot.handle_callback(st, cb("bkon_" + sub))
if not any(r["s"] == sub and not r["off"] for r in st["reports"]):
    bad.append(("«Так, є» must be a report", st["reports"]))
first = [k for m, k in sent if m == "sendMessage"]
if not first or "reply_markup" not in first[-1]:
    bad.append("first time: a gentle «Подякувати» button")
sent.clear()
bot.handle_callback(st, cb("bkon_" + sub))
again = [k for m, k in sent if m == "sendMessage"]
if not again or "reply_markup" in again[-1] or "None" in str(again[-1]):
    bad.append(("second time the same week: no donate line", again))

# the keyboard: the button only while the light is off
bot.announced = lambda s, key="posts": [("15:00", "18:00")] if s.startswith("6.") else []
real_now = bot.datetime.datetime
kb_texts = lambda: [b["text"] for r in bot.status_kb(sub)["inline_keyboard"] for b in r]  # noqa: E731
orig = bot.off_until
bot.off_until = lambda s, now=None: orig(s, at(16, 0))
if not any("коли дадуть світло" in x for x in kb_texts()):
    bad.append("no light → the button is there")
if "на сайті" not in bot.status_kb(sub)["inline_keyboard"][-1][0]["text"]:
    bad.append("the site button stays last (other answers replace it)")
bot.off_until = lambda s, now=None: orig(s, at(19, 0))
if any("коли дадуть світло" in x for x in kb_texts()):
    bad.append("light on → no button")

# the pinned «Світло зараз» in the chat: three neighbours say «є» well after the outage began → the board says so (the same rule as the post)
bot.announced = lambda s, key="posts": [("15:00", "18:00")] if s.startswith("6.") else []
bot.subs = lambda: ["6.2"]
now = at(16, 30)
ts = now.timestamp()
st2 = {"reports": [{"u": "a", "s": "6.2", "off": False, "t": int(ts - 600)}]}
txt = bot.light_board_text(st2, now)
if "пишуть сусіди" in txt or "немає до 18:00" not in txt:
    bad.append(("one neighbour is not enough", txt.splitlines()[2]))
st2["reports"] += [{"u": u, "s": "6.2", "off": False, "t": int(ts - 300)} for u in "bc"]
txt = bot.light_board_text(st2, now)
if "пишуть сусіди" not in txt or "(3)" not in txt:
    bad.append(("three neighbours are seen on the board", txt.splitlines()[2]))
st3 = {"reports": [{"u": u, "s": "6.2", "off": False, "t": int(ts - 3 * 3600 + i)} for i, u in enumerate("ab")]}
if "пишуть сусіди" in bot.light_board_text(st3, now):
    bad.append("«є» from before the outage began does not count")
st4 = {"reports": []}
bot.add_report(st4, 9, "6.2", False)
if not st4.get("lb_dirty"):
    bad.append("a report makes the pinned board update soon")

if bad:
    for b in bad:
        print("FAIL", b)
    sys.exit(1)
print("OK: «напишу, коли дадуть світло» — кнопка, одне повідомлення вчасно, продовжене відключення, звіт сусідам")
