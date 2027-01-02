"""The chat topics «💧 Вода, тепло, газ» (reports counted by street, an alert from 3 neighbours) and «🔋 Як зарядитися» (official info only).
Safety: the bot never repeats an address in the chat. Run: python scripts/test_topics.py"""
import datetime
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bot  # noqa: E402

sent = []
bot.api = lambda m, **k: sent.append((m, k)) or {"message_id": 700 + len(sent)}
bot.topics = lambda: {"util": 30, "warm": 32, "light": 8, "general": 6}
bot._chat = lambda: "@chat"
bot.is_admin = lambda c, u: False
st = {"reports": [], "sb": {}, "grp": {}}
bad = []


def say(uid, text, th):
    sent.clear()
    bot.handle_group({"chat": {"id": -100}, "message_id": uid * 100 + len(text), "message_thread_id": th,
                      "from": {"id": uid, "first_name": "K"}, "text": text}, st)
    out = [k.get("text", "") for m, k in sent if m == "sendMessage"]
    if any(re.search(r"Перекопськ|Ушаков", x) for x in out if "Записав" in x or "⚠️" in x):
        bad.append(("street repeated", out))
    return out


r = say(1, "Перекопська 20 — немає води з ранку", 30)
if not r or "немає води" not in r[0] or "066 040 01 32" not in r[0]:
    bad.append(("water", r))
say(2, "на Перекопській теж нема води", 30)
r = say(3, "Перекопська 146 води немає", 30)
if not any("Схоже, немає води" in x for x in r):
    bad.append(("alert from 3", r))
r = say(4, "Ушакова 75 немає гарячої води", 30)
if not r or "гарячої води" not in r[0] or "067 174 88 42" not in r[0]:
    bad.append(("hot water", r))
r = say(5, "немає опалення", 30)
if not r or "вулицю" not in r[0]:
    bad.append(("ask street", r))
r = say(6, "Коли дадуть воду?", 30)
if r:
    bad.append(("question recorded", r))
r = say(1, "Перекопська — дали воду", 30)
if not r or "вода знову є" not in r[0]:
    bad.append(("water back", r))
# 02.01: a street with a slip, two orders of the same name in the file; «49» is a part of the name
for t, want in (("Костя Годієнка немає води .", "гордієнка"), ("Кости Гордиенко нет воды", "гордієнка"), ("Гордієнка Костя немає води", "гордієнка"),
                ("49 гвардейской нет воды", "49гвардійської"), ("Немає води зранку", ""), ("нет воды опять третий день", ""), ("в доме нет воды", "")):
    got = bot.ut_street(t).lower()
    if want not in got or bool(want) != bool(got):
        bad.append(("ut_street", t, got))
if bot.ut_street("Костя Годієнка немає води") != bot.ut_street("Гордієнка Костя нема води"):
    bad.append(("one street, two records",))
st3 = {"reports": [], "sb": {}, "grp": {}}
st, keep = st3, st
r = say(8, "49 гвардейской нет воды", 30)
if not r or "на вашій вулиці немає води" not in r[0] or re.search("49|вард", r[0]):
    bad.append(("recorded, the street is not named", r))
say(9, "немає води", 30)
r = say(9, "Костя Гордієнка", 30)
if not r or "на вашій вулиці немає води" not in r[0] or "ордієнк" in r[0] or len(st["ut"]["water"]) != 2:
    bad.append(("the street after the question", r, st.get("ut")))
say(10, "Костя Гордієнка 12а немає води", 30)
if len(st["ut"]["water"]) != 2:
    bad.append(("two orders of the words, one street", st["ut"]))
if say(9, "Костя Гордієнка", 30):
    bad.append(("once",))


def priv(uid, text):
    sent.clear()
    bot.handle_private(st, {"chat": {"id": uid, "type": "private"}, "from": {"id": uid, "first_name": "K"}, "message_id": 3, "text": text})
    return "\n".join(k.get("text", "") for m, k in sent if m == "sendMessage")


# 02.01, the owner's yes: in private only this person is told whether the neighbours of the same street write the same
bot.forward_to_admins = lambda *a, **k: True
st = {"reports": [], "sb": {}, "grp": {}}
for uid, text, want in ((21, "Гордієнка, немає води", "поки про це не писали"), (22, "Костя Годієнка немає води", "пише ще один сусід"), (23, "кости гордиенко 12 нет воды", "пишуть ще кілька сусідів"),
                        (21, "Гордієнка, немає води", "пишуть ще кілька сусідів"), (24, "на Гордієнка дали воду", "вода знову є"), (25, "Гордієнка, немає води", "Що вода є, пише ще один сусід"),
                        (26, "Гордієнка немає газу", "поки про це не писали")):
    r = priv(uid, text)
    if want not in r or re.search(r"ордієнк|ордиенк|\b12\b|\b[2-9] сус", r):
        bad.append(("private water", text, r))
r = priv(27, "немає води")
if "Водоканал" not in r or "вулицю" not in r or "пишуть ще кілька сусідів" not in priv(27, "Гордієнка") or "підчерг" not in priv(27, "Гордієнка"):
    bad.append(("private: the street after the question", r, sent))
for text in ("запах газу на Перекопській", "Перекопська 146 немає світла", "тарифи на воду", "Чи є вода на Перекопській?"):
    if "Записав: <b>на вашій вулиці" in priv(28, text):
        bad.append(("private: not about the street", text))
for text in ("чи є вода?", "Чи є вода на Гордієнка?", "чи є газ в місті?"):
    if "Світло зараз" in priv(29, text) or not sent:
        bad.append(("water asked, light answered", text))
st = keep
now = datetime.datetime.now(bot.KYIV)
for fn in (bot.util_board_text, bot.warm_board_text):
    t = fn(st, now)
    if len(t) > 3800 or t.count("<b>") != t.count("</b>"):
        bad.append((fn.__name__, len(t)))
u = bot.util_board_text(st, now)
if "немає води: кілька сусідів" not in u or re.search(r"Перекопськ|Ушаков", u.split("✍️")[0]):
    bad.append(("util board: counts, no streets", u[:400]))
sent.clear()
bot.topic_boards(st, now)
if len([1 for m, k in sent if m == "sendMessage"]) != 2:
    bad.append(("boards", [m for m, k in sent]))
sent.clear()
bot.links = lambda: {"channel": "https://t.me/ch", "chat": "https://t.me/chat"}
bot.new_topics_hello(st)
bot.new_topics_hello(st)
h = [k.get("text", "") for m, k in sent if m == "sendMessage"]
if len(h) != 1 or "https://t.me/chat/30" not in h[0] or "Що працює" in h[0]:
    bad.append(("hello", h))
st2 = {"nt_hello": 1, "tb": {"open": {"mid": 1826}}}
sent.clear()
bot.new_topics_hello(st2)
bot.new_topics_hello(st2)
if [(m, k.get("message_id")) for m, k in sent] != [("editMessageText", 1828)] or "open" in st2["tb"]:
    bad.append(("hello fix", sent))
# a new day after midnight: the pinned summaries are only edited quietly at night; the new message comes at 7
K = bot.KYIV
day1 = datetime.datetime(2026, 12, 22, 21, 0, tzinfo=K)
stn = {"reports": [], "sb": {}, "grp": {}}
sent.clear()
bot.topic_boards(stn, day1)
bot.light_board(stn, day1)
sent.clear()
stn["ub_dirty"] = 1
night = datetime.datetime(2026, 12, 23, 0, 42, tzinfo=K)
bot.topic_boards(stn, night)
bot.light_board(stn, night)
if any(m in ("sendMessage", "pinChatMessage", "deleteMessage") for m, k in sent):
    bad.append(("night: new board posted", [m for m, k in sent]))
sent.clear()
stn["ub_dirty"] = 1
morning = datetime.datetime(2026, 12, 23, 7, 5, tzinfo=K)
bot.topic_boards(stn, morning)
bot.light_board(stn, morning)
if len([1 for m, k in sent if m == "sendMessage"]) != 3:
    bad.append(("morning: new boards", [m for m, k in sent]))
print("topics: all OK" if not bad else "topics: FAIL\n  " + "\n  ".join(map(str, bad)))
sys.exit(1 if bad else 0)
