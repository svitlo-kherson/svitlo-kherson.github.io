"""Donation asks that come at the right moment, not everywhere (bot.month_ask; the site's «you check here N-th day» line
is tested in site_check). Once a month, only after the bot really helped (4+ messages), never to someone who pressed
«Підтримати» in the last 60 days. Run: python scripts/test_donate.py"""
import datetime
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bot  # noqa: E402

bad = []
K = bot.KYIV
e = {}
d = datetime.datetime(2026, 12, 10, 9, 0, tzinfo=K)
got = [bool(bot.month_ask(e, d)[0]) for _ in range(6)]
if got != [False, False, False, True, False, False]:
    bad.append(("once, after the 4th message", got))
t, kb = bot.month_ask({"cm": "2026-12", "cn": 9}, d)
if "10 разів" not in t or kb[0][0]["callback_data"] != "don":
    bad.append(("own number and the button", t, kb))
if bot.month_ask({"cm": "2026-12", "cn": 9}, datetime.datetime(2026, 12, 3, 9, 0, tzinfo=K))[0]:
    bad.append(("not in the first days of a month", ))
if bot.month_ask({"cm": "2026-12", "cn": 9, "dn": int(time.time()) - 86400}, d)[0]:
    bad.append(("pressed «Підтримати» recently", ))
e2 = {"cm": "2026-11", "cn": 30, "ak": "2026-11"}
if bot.month_ask(e2, d)[0] or e2["cn"] != 1:
    bad.append(("a new month starts counting again", e2))
# the New Year post: once, 31 December 11:00–13:00, silent, with the jar
calls = []
bot.channel_name = lambda: "svitlokherson"
st = {}
bot.NY_ON = False
bot.newyear_post(st, now=datetime.datetime(2026, 12, 31, 11, 5, tzinfo=K), send=lambda m, **k: calls.append(k) or {"message_id": 1})
if calls or st:
    bad.append(("NY_ON = False must stop the post", calls))
bot.NY_ON = True
for dt in (datetime.datetime(2026, 12, 30, 11, 30, tzinfo=K), datetime.datetime(2026, 12, 31, 10, 59, tzinfo=K),
           datetime.datetime(2026, 12, 31, 11, 5, tzinfo=K), datetime.datetime(2026, 12, 31, 12, 30, tzinfo=K), datetime.datetime(2026, 12, 31, 17, 30, tzinfo=K)):
    bot.newyear_post(st, now=dt, send=lambda m, **k: calls.append(k) or {"message_id": 1})
if len(calls) != 1 or calls[0]["chat_id"] != "@svitlokherson" or not calls[0]["disable_notification"] or "send.monobank.ua" not in str(calls[0]["reply_markup"]):
    bad.append(("new year post", len(calls)))
# «💛 Подякувати» under a report only when the light is back
if "monobank" in str(bot.after_report("1.1", True, {})[1]) or "monobank" not in str(bot.after_report("1.1", False, {})[1]):
    bad.append(("thank-you button only when the light is back", ))
# the Christmas greeting: waits for XM_ON; then once, 25 December 10:00–12:00, silent
calls = []
st = {}
bot.XM_ON = False
bot.xmas_post(st, now=datetime.datetime(2026, 12, 25, 10, 5, tzinfo=K), send=lambda m, **k: calls.append(k) or {"message_id": 1})
bot.XM_ON = True
late = []
bot.xmas_post({}, now=datetime.datetime(2026, 12, 25, 14, 40, tzinfo=K), send=lambda m, **k: late.append(k) or {"message_id": 1})
if len(late) != 1:
    bad.append(("christmas post still goes out later that day if 10:00 was missed", len(late)))
for dt in (datetime.datetime(2026, 12, 24, 10, 5, tzinfo=K), datetime.datetime(2026, 12, 25, 10, 5, tzinfo=K), datetime.datetime(2026, 12, 25, 11, 30, tzinfo=K)):
    bot.xmas_post(st, now=dt, send=lambda m, **k: calls.append(k) or {"message_id": 1})
if len(calls) != 1 or not calls[0]["disable_notification"] or "Різдвом" not in calls[0]["text"]:
    bad.append(("christmas post", len(calls)))
print("\n".join(map(str, bad)) if bad else "donate: all OK")
sys.exit(1 if bad else 0)
