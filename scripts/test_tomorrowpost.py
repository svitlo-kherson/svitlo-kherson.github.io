"""The evening picture «Завтра» in the channel (bot.tomorrow_channel + card.render_tomorrow): once a day at 20:00, silent,
not at night, not with auto_off; by черга before ХМВА announced tomorrow, by підчерга after. Run: python scripts/test_tomorrowpost.py"""
import datetime
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bot  # noqa: E402
import card  # noqa: E402

bad = []
K = bot.KYIV
sent = []
bot.channel_name = lambda: "svitlokherson"


def send(chat, png, caption="", reply_markup=None, name=""):
    sent.append((chat, png[:8], caption))
    return {"message_id": len(sent)}


import json  # noqa: E402
real_news = bot._news
ann_day = {"date": "2026-12-24", "next": {"date": "2026-12-25", "posts": [{"items": [{"subs": ["1.1"], "from": "06:00", "to": "09:00"}]}]}}
# nothing announced for tomorrow: no post at all (27.12 — the empty evening post was noise)
bot._news = lambda: {"date": "2026-12-24"}
st = {}
for h, m in ((20, 5), (21, 0), (21, 55), (23, 0)):
    bot.tomorrow_channel(st, now=datetime.datetime(2026, 12, 24, h, m, tzinfo=K), send=send)
if sent or st.get("tmc_d") != "2026-12-24":
    bad.append(("no announcement → no post, the day is closed at 21:50", [(c, cap[:60]) for c, _, cap in sent], st))
# announced at 20:40: one post then, once
st = {}
bot.tomorrow_channel(st, now=datetime.datetime(2026, 12, 24, 20, 5, tzinfo=K), send=send)
bot._news = lambda: ann_day
for h, m in ((20, 40), (21, 10), (23, 0)):
    bot.tomorrow_channel(st, now=datetime.datetime(2026, 12, 24, h, m, tzinfo=K), send=send)
bot._news = real_news
if len(sent) != 1 or sent[0][0] != "@svitlokherson" or sent[0][1] != b"\x89PNG\r\n\x1a\n" or "Завтра, 25 грудня" not in sent[0][2] or "вже оголосила" not in sent[0][2]:
    bad.append(("once, after ХМВА announced", [(c, cap[:60]) for c, _, cap in sent]))
sent.clear()
bot.tomorrow_channel({"auto_off": 1}, now=datetime.datetime(2026, 12, 25, 20, 5, tzinfo=K), send=send)
if sent:
    bad.append(("auto_off", sent))
data = {"queues": [{"q": q, "times": [["06:00", "09:00"]]} for q in range(1, 7)]}
day = datetime.date(2026, 12, 25)
rows, ann = card.tomorrow_rows(data, {}, day)
if ann or len(rows) != 6 or rows[0][2] != [(360, 540)]:
    bad.append(("by черга", rows[:2]))
nx = {"next": {"date": "2026-12-25", "posts": [{"items": [{"subs": ["1.1"], "from": "06:00", "to": "09:00"}]}]}}
rows, ann = card.tomorrow_rows(data, nx, day)
if not ann or len(rows) != 18 or rows[0] != ("1.1", [(360, 540)], []) or rows[1] != ("1.2", [], [(360, 540)]):
    bad.append(("by підчерга", rows[:2]))
# the bot's transport answer: the newest change of the day on top, the morning routes below
keep = bot._news
bot._news = lambda: {"transport": {"d": "2026-12-24", "at": "08:26", "bus": ["3", "4"], "trol": ["4", "9", "11", "12"]},
                     "city": [{"kind": "transport", "d": "2026-12-24", "at": "11:02", "text": "🚎 До уваги херсонців!\n\nНаразі призупинено рух тролейбусів."},
                              {"kind": "transport", "d": "2026-12-24", "at": "13:02", "text": "UPD: 🚎Відновили роботу два тролейбусні маршрути - N9 і N12."}]}
tt = bot.transport_text(datetime.datetime(2026, 12, 24, 14, 0, tzinfo=K))
bot._news = keep
if not tt.startswith("⚠️ <b>Зміни о 13:02:</b> Відновили") or "Зранку (о 08:26)" not in tt or "призупинено" in tt:
    bad.append(("transport answer", tt[:200]))
print("\n".join(map(str, bad)) if bad else "tomorrow post: all OK")
sys.exit(1 if bad else 0)
