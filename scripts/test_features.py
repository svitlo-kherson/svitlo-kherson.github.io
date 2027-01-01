"""Telegram features: the search in any chat (inline), the picture of the day, the morning message (opt-in), the personal week,
«Ви допомогли сусідам», the children's quiz. Run: python scripts/test_features.py"""
import datetime
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bot  # noqa: E402
bot.ASK_ON = True   # the owner switched questions off on 27.12; these tests check the code still works if turned on
import card  # noqa: E402

K = bot.KYIV
sent = []
bot.api = lambda m, **k: sent.append((m, k)) or {"message_id": 1, "ok": True}
photos = []
bot.send_photo = lambda chat, png, caption="", reply_markup=None, name="": photos.append((chat, len(png), caption))
bot.topics = lambda: {"school": 52, "talk": 16, "light": 8}
bot._chat = lambda: "@chat"
bad = []
subs = bot.subs()
s0 = subs[0] if subs else "1.1"

# inline
r = bot.inline_results(s0)
if len(r) != 1 or s0 not in r[0]["title"] or "message_text" not in r[0]["input_message_content"]:
    bad.append(("inline підчерга", r[:1]))
r = bot.inline_results("Перекопська 146")
if not r or "підчерга" not in r[0]["title"] or r[0]["id"] == "hint":
    bad.append(("inline address", [x["title"] for x in r]))
r = bot.inline_results("абракадабра")
if [x["id"] for x in r] != ["hint"]:
    bad.append(("inline hint", r))
if any(len(x["id"]) > 64 for x in bot.inline_results("Шевченка 52")):
    bad.append("inline id too long")
# picture
png = card.render(s0, now=datetime.datetime(2026, 12, 21, 13, 0, tzinfo=K), address="Перекопська 146")
if png[:8] != b"\x89PNG\r\n\x1a\n" or len(png) < 20000:
    bad.append(("card png", len(png)))
bot.send_card(1, s0)
if not photos or photos[0][1] < 20000:
    bad.append(("send_card", photos))
# morning: only those who asked, once a day
uid_on, uid_off = 1001, 1002
st = {"sb": {bot.who(uid_on): {"c": bot._enc(uid_on), "s": [s0], "mo": True}, bot.who(uid_off): {"c": bot._enc(uid_off), "s": [s0]}}, "reports": []}
sent.clear()
bot.morning_digest(st, datetime.datetime(2026, 12, 22, 6, 35, tzinfo=K))
bot.morning_digest(st, datetime.datetime(2026, 12, 22, 6, 50, tzinfo=K))
m = [k for x, k in sent if x == "sendMessage"]
if len(m) != 1 or m[0]["chat_id"] != uid_on or "Доброго ранку" not in m[0]["text"] or s0 not in m[0]["text"]:
    bad.append(("morning", m))
sent.clear()
bot.morning_digest(st, datetime.datetime(2026, 12, 22, 9, 0, tzinfo=K))
if sent:
    bad.append("morning outside 6:30–7:30")
# week: history then Sunday
bot.STATS_ON = True      # off since 01.01.2027 (test_stats_off.py): the code must still work if it is switched on
for d in range(15, 22):
    bot.hist_record(st, datetime.datetime(2026, 12, d, 22, 0, tzinfo=K))
sent.clear()
bot.weekly_personal(st, datetime.datetime(2026, 12, 20, 18, 30, tzinfo=K))
if any(x == "sendMessage" for x, k in sent):
    bad.append("the week is sent only to those who switch it on")
for u_ in (uid_on, uid_off):
    st["sb"][bot.who(u_)]["wk"] = True
    st["sb"][bot.who(u_)].pop("wkd", None)
sent.clear()
bot.weekly_personal(st, datetime.datetime(2026, 12, 20, 18, 30, tzinfo=K))
m = [k for x, k in sent if x == "sendMessage"]
if len(m) != 2 or not all("Ваш тиждень" in k["text"] and "год" in k["text"] for k in m):
    bad.append(("week", [k.get("text", "")[:80] for k in m]))
st["sb"][bot.who(uid_off)]["wk"] = False
st["sb"][bot.who(uid_on)].pop("wkd", None)
st["sb"][bot.who(uid_off)].pop("wkd", None)
sent.clear()
bot.weekly_personal(st, datetime.datetime(2026, 12, 27, 18, 30, tzinfo=K))
if [k["chat_id"] for x, k in sent if x == "sendMessage"] != [uid_on]:
    bad.append("week opt-out")
# thanks
st2 = {}
for _ in range(4):
    bot.count_reporter(st2, 2001)
bot.count_reporter(st2, 2002)
st2["rc"][bot.who(2001)]["m"] = st2["rc"][bot.who(2002)]["m"] = "2026-12"
sent.clear()
bot.monthly_thanks(st2, datetime.datetime(2027, 1, 1, 11, 30, tzinfo=K))
bot.monthly_thanks(st2, datetime.datetime(2027, 1, 1, 12, 0, tzinfo=K))
m = [k for x, k in sent if x == "sendMessage"]
if len(m) != 1 or m[0]["chat_id"] != 2001 or "4 рази" not in m[0]["text"] or "грудні" not in m[0]["text"]:
    bad.append(("thanks", m))
# quiz: Saturday, once, a real quiz with the right answer
sent.clear()
st3 = {}
bot.weekly_quiz(st3, datetime.datetime(2026, 12, 26, 11, 15, tzinfo=K))
bot.weekly_quiz(st3, datetime.datetime(2026, 12, 26, 12, 15, tzinfo=K))
p = [k for x, k in sent if x == "sendPoll"]
if len(p) != 1 or p[0].get("type") != "quiz" or p[0].get("message_thread_id") != 52 or not p[0].get("explanation"):
    bad.append(("quiz", p))
for q, o, right, why in bot.QUIZ:
    if not (0 <= right < len(o) <= 10) or len(q) > 280 or len(why) > 200:
        bad.append(("quiz item", q))
# the picture button is in the answer keyboard
if not any(b.get("callback_data") == f"pic_{s0}" for row in bot.status_kb(s0)["inline_keyboard"] for b in row):
    bad.append("no picture button")
print("features: all OK" if not bad else "features: FAIL\n  " + "\n  ".join(map(str, bad)))
sys.exit(1 if bad else 0)
