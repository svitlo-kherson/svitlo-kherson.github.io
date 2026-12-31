"""30.12, three things the owner chose: the chat remembers a person's підчерга («нема» is enough after «5.1 нет света»), a підчерга where
light is not in every house is called so, and people who look for a master are asked not to leave a phone for everybody.
Run: python scripts/test_mine.py"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bot  # noqa: E402

bad, sent = [], []
bot.api = lambda m, **k: (sent.append((m, k)), {"message_id": 100 + len(sent)})[1]
bot.forward_to_admins = lambda *a, **k: True
bot.AB_NOW = {}
bot._news = lambda: {}
bot.windows_over = lambda *a, **k: []      # the real schedule must not drop the reports of this test
bot.sched_now = lambda sub, now=None: ("on", "18:00", "sched")
bot.ended_recently = lambda sub, now=None, mins=40: ""
bot.topics = lambda: TP
bot.is_admin = lambda chat, uid: False
TP = {"light": 8, "general": 6, "talk": 16, "util": 1816, "masters": 20, "help": 12, "market": 10}
now = int(time.time())


def check(what, ok, *more):
    if not ok:
        bad.append((what,) + more)


def say(st, text, uid=5, thread=8, reply=None, later=True):
    sent.clear()
    if later and bot.who(uid) in st["grp"]:
        st["grp"][bot.who(uid)]["lr"] = 0
    m = {"chat": {"id": -1}, "from": {"id": uid}, "text": text, "message_id": 50, "message_thread_id": thread}
    if reply:
        m["reply_to_message"] = reply
    bot.light_reply(st, m, TP)
    return [k["text"] for mm, k in sent if mm == "sendMessage"]


new = lambda: {"sb": {}, "reports": [], "grp": {}}  # noqa: E731
mine = lambda st, uid=5: [(r["s"], r["off"]) for r in st["reports"] if r["u"] == bot.who(uid)]  # noqa: E731

# ---- the remembered підчерга
st = new()
say(st, "5.1 нет света")
st["reports"].clear()
st["lrb"] = {}
a = say(st, "Світла досі нема")
check("«нема» alone", mine(st) == [("5.1", True)] and len(a) == 1 and "пам’ятаю" in a[0] and "Прикро" not in a[0], mine(st), a)
say(st, "Тільки що дали!")
check("«дали» alone", mine(st) == [("5.1", False)], mine(st))
say(st, "4.2")                                          # «Якщо зараз інша — напишіть її»
check("the correction moves the report", mine(st) == [("4.2", False)] and bot.own_sub(st, bot.who(5)) == "4.2", mine(st), st["cs"])
for t, rt in (("на Північному нема", None), ("у мами дали", None), ("Немає?", None), ("нема", {"message_id": 40, "from": {"id": 6}})):
    st = new()
    st["cs"] = {bot.who(5): {"5.1": now}}
    say(st, t, reply=rt)
    check("not about the writer's home", not mine(st), t, mine(st))
st = new()
say(st, "нема", uid=9)
check("nobody's підчерга is guessed", not st["reports"])
st["cs"] = {bot.who(5): {"5.1": now, "4.2": now - 86400}}
say(st, "нема")
check("two підчерги in a week: ask", not mine(st))
st["cs"] = {bot.who(5): {"5.1": now - 40 * 86400}}
check("30 days", bot.own_sub(st, bot.who(5)) == "")
st = new()
st["cs"] = {bot.who(5): {"3.1": now}}
say(st, "Где свет 3.1 ?")
say(st, "Его нет", later=False)
check("the answer a minute after the question counts", mine(st) == [("3.1", True)], mine(st))
st = new()
st["sb"] = {bot.who(5): {"c": "x", "s": ["6.2"]}}
a = say(st, "нема")
check("the private subscription is never named in the chat", not any("6.2" in x for x in a) and not mine(st), a)
st = new()
say(st, "5.1 нет света")
st["reports"].clear()
say(st, "нема")
pub = bot.seal(st)
check("only encrypted in the public file", "cs" not in pub and "csw" not in pub and "cs" not in json.dumps(pub["grp"]), list(pub))
bot.forget(st, bot.who(5))
check("/vidpys forgets", not st["cs"] and not st["csw"])


# ---- light not in every house
def rows(*x):
    return {**new(), "reports": [{"u": f"p{i}", "s": "2.1", "off": o, "t": now - 60 * m} for i, (o, m) in enumerate(x)]}


N, Y = True, False
check("divided", bot.split_sub(rows((N, 40), (Y, 35), (N, 30), (Y, 20), (N, 10)), "2.1") == (2, 3))
check("light came back after one stray «є»", bot.split_sub(rows((Y, 48), *[(N, 47 - i) for i in range(33)], (Y, 1)), "2.1") is None)
check("light came back", bot.split_sub(rows((N, 40), (N, 35), (N, 30), (Y, 20), (Y, 10)), "2.1") is None)
check("went off again", bot.split_sub(rows((Y, 40), (Y, 35), (N, 20), (N, 10), (N, 5)), "2.1") is None)
check("one voice is not enough", bot.split_sub(rows((N, 40), (Y, 35), (N, 30), (N, 10)), "2.1") is None)
st = rows((N, 40), (Y, 35), (N, 30), (Y, 20), (N, 10))
a = say(st, "Где свет 2.1?")
check("the answer says so", len(a) == 1 and "не в усіх" in a[0], a)
b = bot.light_board_text(st)
check("the board says so", any("2.1" in x and "не в усіх" in x for x in b.split("\n")) and "2.1</b> — відключення не оголошували" not in b, b)
check("the city answer says so", "Не в усіх будинках однаково: 2.1" in bot.city_chat_text(st))


# ---- masters
def tip(text, thread=20, st=None, uid=5):
    sent.clear()
    m = {"chat": {"id": -1}, "from": {"id": uid}, "text": text, "message_id": 50}
    if thread:
        m["message_thread_id"] = thread
    return bot.master_tip(st if st is not None else new(), m, TP), [k["text"] for mm, k in sent]


for t in ("Нужен электрик. Поделитесь пожалуйста контактом.", "чи є в когось номер електрика, що зможе замінити автомат?", "Шукаю сантехніка, Таврійський",
          "Порадьте майстра по котлах"):
    check("a search gets the tip", tip(t)[0], t)
for t in ("Я електрик, 066 111 22 33", "Послуги електрика, недорого. Телефонуйте!", "Пропоную послуги сантехніка", "Дякую, електрик уже був", "Немає електрики?",
          "Хто знає, чому нема електрики"):
    check("no tip", not tip(t)[0], t, sent)
check("a phone in the question", "Редагувати" in tip("Потрібен електрик, 066 111 22 33")[1][0] and "Редагувати" not in tip("Потрібен електрик")[1][0])
check("not in the light topic", not tip("Нужен электрик", thread=8)[0])
st = new()
check("once in 12 hours", tip("Потрібен електрик", st=st)[0] and not tip("Потрібен електрик терміново", st=st)[0])

print("\n".join(map(str, bad)) or "mine: all OK")
sys.exit(1 if bad else 0)
