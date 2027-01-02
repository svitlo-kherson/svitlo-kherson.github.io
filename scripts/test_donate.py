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
if "10 разів" not in t or "monobank" not in kb[0][0]["url"] or "&t=" not in kb[0][0]["url"]:
    bad.append(("own number and the button", t, kb))
if bot.month_ask({"cm": "2026-12", "cn": 9}, datetime.datetime(2026, 12, 3, 9, 0, tzinfo=K))[0]:
    bad.append(("not in the first days of a month", ))
if bot.month_ask({"cm": "2026-12", "cn": 9, "dn": int(time.time()) - 86400}, d)[0]:
    bad.append(("pressed «Підтримати» recently", ))
e2 = {"cm": "2026-11", "cn": 30, "ak": "2026-11"}
if bot.month_ask(e2, d)[0] or e2["cn"] != 1:
    bad.append(("a new month starts counting again", e2))
e3 = {"cm": "2026-12", "cn": 9}
if bot.month_ask(e3, d, ask=False)[0] or e3["cn"] != 10 or "ak" in e3:
    bad.append(("before an outage: count the help, do not ask", e3))
# the light is back: ready amounts, once in 7 days per person; other messages — no ask at all
sent = []
real_api, real_dec = bot.api, bot._dec
bot.api, bot._dec = lambda m, **k: sent.append(k) or {"message_id": 1}, lambda c: 5
sj = {"sb": {"h": {"s": ["1.1"], "c": "x"}}}
bot.tell_subs(sj, "1.1", "аварія")
bot.tell_subs(sj, "1.1", "дали", joy=True)
bot.tell_subs(sj, "1.1", "дали", joy=True)
if [("reply_markup" in k) for k in sent] != [False, True, False] or sj["wk"].get("ds_light") != 1:
    bad.append(("light is back: once in 7 days", sent))
# a tap is counted by its source; old buttons still work
sc = {}
for src in ("don", "don:addr", "don:help", "don:week"):
    bot.handle_callback(sc, {"id": "1", "data": src, "from": {"id": 77}, "message": {"chat": {"id": 77, "type": "private"}, "message_id": 1}})
if {k: v for k, v in sc.get("wk", {}).items() if k.startswith("d")} != {"don": 4, "dt_old": 1, "dt_addr": 1, "dt_help": 1, "dt_week": 1}:
    bad.append(("taps by source", sc.get("wk")))
if "банці" not in bot.watch_week({}, {"mask": 1, "dt_addr": 2}):
    bad.append("owner's week: the hint about payment comments")
bot.api, bot._dec = real_api, real_dec
# the support screen: the «development» text for half of the people, always the same half; no candle anywhere
two = [bot.donate_text(uid=u) for u in range(400)]
if not 140 < sum("ставати кращим" in t for t in two) < 260 or bot.donate_text(uid=7) != bot.donate_text(uid=7) or "🕯" in "".join(two):
    bad.append("development text: about half of the people")
# urgent news and outage announcements: no «Підтримати»; the morning Viber post asks on Wednesdays only
kbs = []
real = bot.api, bot.channel_name, bot.vb, bot.topics
bot.api, bot.channel_name, bot.vb, bot.topics = lambda m, **k: kbs.append(str(k.get("reply_markup"))) or {"message_id": 1}, lambda: "x", lambda *a, **k: False, lambda: {}
bot.to_channel("t", ask=False)
bot.to_channel("t")
bot.api, bot.channel_name, bot.vb, bot.topics = real
if [bot.JAR in k for k in kbs] != [False, True]:
    bad.append(("urgent post without the jar", kbs))
asks = [bot.JAR in bot.vb_board_text("a", datetime.datetime(2027, 1, d_, 7, tzinfo=K)) for d_ in range(4, 11)]
if any(asks):                                       # ask.py has its own weekly post with a picture
    bad.append(("Viber: no money in the morning post", asks))
# «what is new» in the Sunday post of 3 January, the usual ending a week later
wk_ = []
real_tc, bot.to_channel = bot.to_channel, lambda t, **k: wk_.append(t)
for d_ in (3, 10):
    n_ = datetime.datetime(2027, 1, d_, 19, 5, tzinfo=K)
    bot.weekly_channel({"wk": {"w": n_.strftime("%G-W%V"), "ans": 40}}, n_)
bot.to_channel = real_tc
if len(wk_) != 2 or ["Що нового" in t for t in wk_] != [True, False] or wk_[0].count(bot.JAR) != 1 or "{a}" in wk_[0]:
    bad.append(("what is new", wk_))
# the New Year post: once, 31 December 11:00–13:00, silent, with the jar
calls = []
bot.channel_name = lambda: "svitlokherson"
st = {}
bot.NY_ON = False
bot._chat = lambda: "@chat"
bot.vb = lambda *a, **k: True
bot.newyear_post(st, now=datetime.datetime(2026, 12, 31, 11, 5, tzinfo=K), send=lambda m, **k: calls.append(k) or {"message_id": 1})
if calls or st:
    bad.append(("NY_ON = False must stop the post", calls))
bot.NY_ON = True
real_ab, bot.ab_line = bot.ab_line, lambda *a, **k: "🔴"          # during an accident nobody is asked for money: the post waits for its end
bot.newyear_post(st, now=datetime.datetime(2026, 12, 31, 11, 5, tzinfo=K), send=lambda m, **k: calls.append(k) or {"message_id": 1})
bot.ab_line = real_ab
if calls or st:
    bad.append(("the New Year post must wait for the end of an accident", calls))
for dt in (datetime.datetime(2026, 12, 30, 11, 30, tzinfo=K), datetime.datetime(2026, 12, 31, 10, 59, tzinfo=K),
           datetime.datetime(2026, 12, 31, 11, 5, tzinfo=K), datetime.datetime(2026, 12, 31, 12, 30, tzinfo=K), datetime.datetime(2026, 12, 31, 17, 30, tzinfo=K)):
    bot.newyear_post(st, now=dt, send=lambda m, **k: calls.append(k) or {"message_id": 1})
if [c["chat_id"] for c in calls] != ["@svitlokherson", "@chat"] or "цей чат" not in calls[1]["text"] or not all(c["disable_notification"] for c in calls) or "send.monobank.ua" not in str(calls[0]["reply_markup"]):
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
# 1 January 2027: the support post, once, Viber and Facebook only, waits for the end of an accident; the text fits under a picture
import viber
if len(viber.plain(bot.SUP_TEXT)) + len(viber.FOOT) > 760 or bot.SUP_TEXT.count(bot.JAR) != 3 or \
        not all((bot.ROOT / (bot.SUP_PIC + x)).exists() for x in (".jpeg", "-mini.jpeg", "-fb.jpeg")):
    bad.append("support post: text or pictures")
keep_, bot.SUP_ON, ps, ss = (bot.SUP_ON, bot.ab_line), True, [], {}
for hh, ab, dd in ((9, "", 1), (10, "🔴", 1), (17, "", 1), (10, "", 2)):
    bot.ab_line = lambda *a, **k: ab
    bot.support_post(ss, now=datetime.datetime(2027, 1, dd, hh, 1, tzinfo=K), post=lambda *a, **k: ps.append(k) or True)
if ps or ss:
    bad.append(("support post at a wrong time", ps))
bot.ab_line = lambda *a, **k: ""
for hh in (10, 11):
    bot.support_post(ss, now=datetime.datetime(2027, 1, 1, hh, 1, tzinfo=K), post=lambda *a, **k: ps.append(k) or True)
if len(ps) != 1:
    bad.append(("support post: once", ps))
bot.SUP_ON, bot.ab_line = keep_
# midnight: once, from 23:59 to 00:10, channel and chat, quiet; during an accident without money; never hours late
real_ab, real_mid, bot.MID_ON = bot.ab_line, bot.MID_ON, True
for ab in ("", "🔴"):
    bot.ab_line = lambda *a, **k: ab
    got, sm = [], {}
    for t_ in ((2026, 12, 31, 23, 58), (2027, 1, 1, 0, 10), (2027, 1, 1, 9, 0), (2026, 12, 30, 23, 59)):
        bot.midnight_post(sm, now=datetime.datetime(*t_, tzinfo=K), send=lambda m, **k: got.append(k) or {"message_id": 1})
    if got or sm:
        bad.append(("midnight post at a wrong time", got))
    for t_ in ((2026, 12, 31, 23, 59), (2027, 1, 1, 0, 1), (2027, 1, 1, 0, 9)):
        bot.midnight_post(sm, now=datetime.datetime(*t_, tzinfo=K), send=lambda m, **k: got.append(k) or {"message_id": 1})
    if [k["chat_id"] for k in got] != ["@svitlokherson", "@chat"] or not all(k["disable_notification"] for k in got) \
            or any(("reply_markup" in k) != (not ab) or ("20 ₴" in k["text"]) != (not ab) for k in got):
        bad.append(("midnight post", ab, got))
    got = []
    bot.midnight_post({}, now=datetime.datetime(2027, 1, 1, 0, 2, tzinfo=K), send=lambda m, **k: got.append(k) or {"message_id": 1})
    if len(got) != 2 or any("на порозі" in k["text"] or "Новий рік настав!" not in k["text"] for k in got):
        bad.append(("midnight post after midnight", got))
bot.ab_line, bot.MID_ON = real_ab, real_mid
print("\n".join(map(str, bad)) if bad else "donate: all OK")
sys.exit(1 if bad else 0)
