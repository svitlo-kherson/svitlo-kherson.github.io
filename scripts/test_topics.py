"""The new chat topics: «💧 Вода, тепло, газ» (reports by street, an alert from 3 neighbours), «🔋 Де зарядитися» and «🏪 Що працює»
(tips into a pinned summary; phones, @names and links cut out). Run: python scripts/test_topics.py"""
import datetime
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bot  # noqa: E402

sent = []
bot.api = lambda m, **k: sent.append((m, k)) or {"message_id": 700 + len(sent)}
bot.topics = lambda: {"util": 30, "warm": 32, "open": 34, "light": 8, "general": 6}
bot._chat = lambda: "@chat"
bot.is_admin = lambda c, u: False
st = {"reports": [], "sb": {}, "grp": {}}
bad = []


def say(uid, text, th):
    sent.clear()
    bot.handle_group({"chat": {"id": -100}, "message_id": uid * 100 + len(text), "message_thread_id": th,
                      "from": {"id": uid, "first_name": "K"}, "text": text}, st)
    return [k.get("text", "") for m, k in sent if m == "sendMessage"]


r = say(1, "Перекопська 20 — немає води з ранку", 30)
if not r or "немає води" not in r[0] or "066 040 01 32" not in r[0]:
    bad.append(("water", r))
say(2, "на Перекопській теж нема води", 30)
r = say(3, "Перекопська 146 води немає", 30)
if not any("схоже, немає води" in x for x in r):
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
say(7, "Аптека на Перекопській 10 працює, є генератор, до 19:00, тел 050 123 45 67 @shop", 34)
if not st.get("open") or "050" in st["open"][-1]["x"] or "@shop" in st["open"][-1]["x"]:
    bad.append(("open tip", st.get("open")))
say(8, "Кафе на Суворова 5 — можна зарядити телефон, є генератор", 32)
if not st.get("warm"):
    bad.append("warm tip")
now = datetime.datetime.now(bot.KYIV)
for fn in (bot.util_board_text, bot.warm_board_text, bot.open_board_text):
    t = fn(st, now)
    if len(t) > 3800 or t.count("<b>") != t.count("</b>"):
        bad.append((fn.__name__, len(t)))
u = bot.util_board_text(st, now)
if "Перекопська" not in u or "Ушакова" not in u.replace("Незалежності", "Ушакова"):
    bad.append(("util board", u[:400]))
if "Аптеки" not in bot.open_board_text(st, now):
    bad.append("open board")
sent.clear()
bot.topic_boards(st, now)
if len([1 for m, k in sent if m == "sendMessage"]) != 3:
    bad.append(("boards", [m for m, k in sent]))
sent.clear()
bot.links = lambda: {"channel": "https://t.me/ch", "chat": "https://t.me/chat"}
bot.new_topics_hello(st)
bot.new_topics_hello(st)
h = [k.get("text", "") for m, k in sent if m == "sendMessage"]
if len(h) != 1 or "https://t.me/chat/30" not in h[0]:
    bad.append(("hello", h))
print("topics: all OK" if not bad else "topics: FAIL\n  " + "\n  ".join(map(str, bad)))
sys.exit(1 if bad else 0)
