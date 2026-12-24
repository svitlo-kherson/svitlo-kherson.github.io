"""Seeing what works (December changes): the bot's automatic chat posts and how people answer them (auto_mark/auto_answer),
the one-time channel invite for subscribers (channel_invite) and the owner's Sunday summary (auto_week/watch_week).
Numbers only — no texts of people. Run: python scripts/test_watch.py"""
import datetime
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bot  # noqa: E402

bad = []
K = bot.KYIV
st = {}
bot.auto_mark(st, "prompt", 500, 12)
bot.auto_mark(st, "greet", 501)
got = [bot.auto_answer(st, {"message_id": 600, "message_thread_id": 12, "text": "у нас є світло"}),           # same topic, after the prompt
       bot.auto_answer(st, {"message_id": 601, "message_thread_id": 6, "reply_to_message": {"message_id": 501}}),  # a reply to the hello
       bot.auto_answer(st, {"message_id": 602, "message_thread_id": 8, "text": "щось інше"})]
if got != ["prompt", "greet", None]:
    bad.append(("answers counted", got))
c = bot.week_counters(st, datetime.datetime.now(K), False)
if c.get("ar_prompt") != 1 or c.get("ar_greet") != 1:
    bad.append(("counters", c))
st["amid"]["500"][1] = int(time.time()) - 4 * 3600
if bot.auto_answer(st, {"message_id": 603, "message_thread_id": 12}) is not None:
    bad.append(("a message 4 hours later is not an answer", ))
for i in range(80):
    bot.auto_mark(st, "cv", 1000 + i)
if len(st["amid"]) > 60:
    bad.append(("only the last 60 posts are kept", len(st["amid"])))
txt = bot.auto_week({"ap_prompt": 7, "ar_prompt": 0, "ap_greet": 5, "ar_greet": 3})
if "ніхто не відповів" not in txt or "постів <b>5</b>, відповідей <b>3</b>" not in txt:
    bad.append(("auto_week", txt))
if "Ідеї" not in bot.watch_week({}, {"ideas": 4, "chi": 10}):
    bad.append(("watch_week", ))
# the channel invite: once, not to channel members, not at night
calls = []
keep = bot.api
bot.channel_name = lambda: "svitlokherson"
bot.api = lambda m, **k: calls.append(k) or {"status": "left"}
e = {}
day = datetime.datetime(2026, 12, 26, 10, 0, tzinfo=K)
t1, kb1 = bot.channel_invite({}, e, 5, day)
t2, kb2 = bot.channel_invite({}, e, 5, day)
if not t1 or "t.me/svitlokherson" not in str(kb1) or t2:
    bad.append(("invite once", t1, t2))
bot.api = lambda m, **k: {"status": "member"}
e2 = {}
if bot.channel_invite({}, e2, 6, day)[0] or not e2.get("chi"):
    bad.append(("members are not invited", e2))
if bot.channel_invite({}, {}, 7, datetime.datetime(2026, 12, 26, 22, 30, tzinfo=K))[0]:
    bad.append(("not at night", ))
bot.api = keep
print("\n".join(map(str, bad)) if bad else "watch: all OK")
sys.exit(1 if bad else 0)
