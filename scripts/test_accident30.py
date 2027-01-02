"""30.12, 17:00: the whole region went dark. What the bot missed in the chat that evening, ten accident posts in three minutes made one,
and ordinary questions in private that went to the owner although the bot has the answer. Run: python scripts/test_accident30.py"""
import datetime
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bot  # noqa: E402
bot.TRUTH = False   # the rules before 30.12.2026, 21:49 (the switch stays); the new ones: test_truth.py

bad, sent = [], []
bot.api = lambda m, **k: (sent.append((m, k)), {"message_id": 100 + len(sent)})[1]
bot.forward_to_admins = lambda *a, **k: sent.append(("note", {})) or True
bot.mass_send = lambda *a, **k: None
bot.AB_NOW = {}
bot._news = lambda: {}
bot.sched_now = lambda sub, now=None: ("on", "23:00", "sched")
bot.ended_recently = lambda sub, now=None, mins=40: ""
bot.near_off = lambda k, now: False
TP = {"light": 8, "general": 6, "talk": 16, "market": 10}
bot.topics, bot._chat, bot.admins = lambda: TP, lambda: -1, lambda: {1}


def check(what, ok, *more):
    if not ok:
        bad.append((what,) + more)


for t in ("1.3 пропав", "4.3 Света -", "2.2 зник", "5.1 ---"):
    check("off", bot.light_state(t, True) == (True, False), t)
for t in ("2.2 е", "1,2 світло е.", "1.2 е світло", "світло вже е 1.2", "4.3 єєєє", "5,2 світло далі..."):                 # the person says there is light; the bot answered «схоже на аварію»
    check("on", bot.light_state(t, True) == (False, True), t)
check("not on", bot.light_state("3.1 і далі", True) == (False, False))


def chat(text, thread=8, st=None):
    sent.clear()
    st = st if st is not None else {"reports": [], "grp": {}}
    m = {"chat": {"id": -1}, "from": {"id": 5}, "text": text, "message_id": 50}
    if thread:
        m["message_thread_id"] = thread
    bot.light_reply(st, m, TP)
    return " ".join(k.get("text", "") for mm, k in sent if mm == "sendMessage")


# news about other places is not a report: no «Прикро, допишіть підчергу»
for t in ("💡 Миколаївщина, Херсонщина та частково Дніпропетровщина залишились без світла", "Ник.сосед,Днепр,,херс,часть без света"):
    check("elsewhere", chat(t) == "", t, sent)
for t in ("Начебто все місто без світла", "Мегаполисы  могут быть без света, а Херсон давно превратился в село", "Так написали ж , що світла немає в місті, аварія"):
    check("the whole city", chat(t) == "", t, sent)
# a village in one підчерга needs no house number; a street in the city still does
st = {"reports": [], "grp": {}}
check("village", "2.3" in chat("Чорнобаївка дали світло", 8, st) and [(x["s"], x["off"]) for x in st["reports"]] == [("2.3", False)], sent)
for t in ("На острове нет света", "Таврический нет света", "Центр немає світла"):
    check("a district", "допишіть" in chat(t), t, sent)
check("a street", "номер будинку" in chat("Кулика світла немає"), sent)
# the greeting promises an answer to a bare підчерга or address in the general talk
for t, sb in (("5.3", "5.3"), ("Черга 3.2", "3.2"), ("Перекопська 146", "Перекопська")):
    for th in (None, 6):
        check("bare", sb in chat(t, th), t, th, sent)
for t in ("5.3 грн", "до 5.3", "дякую", "Ушакова"):
    check("not bare", chat(t, None) == "", t, sent)
check("not in the ads", chat("5.3", 10) == "")
check("a district is not another city", "допишіть" in chat("На Дніпровському нема світла"))
check("with a підчерга it is a report", "1.1" in chat("1.1 немає світла, і Миколаїв без світла"))
# «where is there light» is answered in the general talk too, once in half an hour
for t in ("Хоть где есть свет", "Где свет есть"):
    for th in (None, 8):
        check("where", "в місті" in chat(t, th), t, th)
st = {"reports": [], "grp": {}}
chat("Где свет есть", None, st)
check("once", chat("Хоть где есть свет", None, st) == "")
check("not in the ads", chat("Где свет есть", 10) == "")
bot.AB_NOW = {"why": "official"}
check("official", "аварійні" in chat("Где свет есть") and "відключень немає" not in sent[-1][1]["text"])
bot.AB_NOW = {}

# nobody answers the emergency line
st = {}
m = {"chat": {"id": -1}, "from": {"id": 5}, "text": "На аварійне не связи,даже не набирается", "message_id": 50, "message_thread_id": 8}
sent.clear()
check("busy", bot.busy_line(st, m, TP) and "1549" in sent[-1][1]["text"] and not bot.busy_line(st, m, TP))
for t in ("5.2 нет света", "Ага аварійне рівно о 17.00", "дзвонила в обленерго, сказали чекати", "1549 подзвоніть"):
    check("not busy", not bot.BUSY_LINE.search(t), t)

# the accident posts: one message, edited
now = datetime.datetime(2026, 12, 30, 17, 2, tzinfo=bot.KYIV)
time.time = lambda: now.timestamp()      # one clock for the bot and the reports: with the real one this failed from midnight till 16:02
st = {"reports": [{"u": f"{s}{i}", "s": s, "off": True, "t": int(time.time())} for s in ("4.3", "2.1", "5.1") for i in range(4)], "sb": {}}
sent.clear()
bot.accidents(st, now)
posts, edits = [k for mm, k in sent if mm == "sendMessage"], [k for mm, k in sent if mm == "editMessageText"]
check("one post", len(posts) == 1 and len(edits) == 2 and all(s in edits[-1]["text"] for s in ("2.1", "4.3", "5.1")), posts, edits)
check("same message", len({st["acc"][s]["mid"] for s in ("2.1", "4.3", "5.1")}) == 1 and not st["lrm"])
sent.clear()
bot.accidents(st, now)
check("nothing twice", not sent, sent)
st["reports"] = [{"u": f"b{i}", "s": "2.1", "off": False, "t": int(time.time()) + 1} for i in range(4)] + [r for r in st["reports"] if r["s"] != "2.1"]
bot.accidents(st, now)
check("the end of one", len(sent) == 1 and "2.1" in sent[0][1]["text"] and "світло дали" in sent[0][1]["text"], sent)


def private(text, st=None):
    sent.clear()
    bot.handle_private(st or {"reports": [], "sb": {}}, {"chat": {"id": 77, "type": "private"}, "from": {"id": 77}, "text": text, "message_id": 5})
    return " ".join(k.get("text", "") for mm, k in sent if mm == "sendMessage")


for t, want in (("дать объявление", "Безкоштовне оголошення"), ("продам холодильник", "Безкоштовне оголошення"), ("здам квартиру", "Оголошення"), ("вакансії водій", "Вакансії"),
                ("как ходит 14 маршрутка", "транспорт"), ("курс доллара", "НБУ"), ("не можу додзвонитися на аварійну", "1549"), ("гаряча лінія", "Куди звернутися"),
                ("я електрик, хочу в список", "Майстри"), ("вызвать электрика на дом", "Електрик"), ("викликати швидку", "103")):
    got = private(t)
    check("private", want.lower() in got.lower() and ("note", {}) not in sent, t, got[:90])
today = datetime.datetime.now(bot.KYIV).date().isoformat()
check("weather", private("погода", {"reports": [], "sb": {}, "wx": {"d": today, "line": "🌡 +1"}}) == "🌡 +1")
check("an address stays an address", "оголошення для сусідів" not in private("Перекопська 146"))

print("accident30:", "all OK" if not bad else bad)
sys.exit(1 if bad else 0)
