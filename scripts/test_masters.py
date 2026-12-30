"""«Майстри»: nobody appears without the owner's yes; the phone only by a tap in private; reviews only from those who took it. Run: python scripts/test_masters.py"""
import datetime
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bot  # noqa: E402
import masters as m  # noqa: E402

sent, blocked = [], set()


def api(method, **k):
    if k.get("chat_id") in blocked:
        raise RuntimeError("403 blocked")
    sent.append((method, k))
    return {"message_id": 1}


bot.api = api
bot.admins = lambda: {1}
bot._news = lambda: {}
to = lambda c: [k for _, k in sent if k.get("chat_id") == c]  # noqa: E731
st = {"reports": [], "sb": {}}
PH = "050 123 45 67"


def say(uid, text="", **more):
    sent.clear()
    bot.handle_private(st, {"chat": {"id": uid, "type": "private"}, "from": {"id": uid}, "text": text, "message_id": 5, **more})
    return " ".join(k.get("text") or "" for k in to(uid))


def press(uid, data):
    sent.clear()
    bot.handle_callback(st, {"id": "q", "from": {"id": uid}, "data": data, "message": {"chat": {"id": uid, "type": "private"}, "message_id": 6}})
    return " ".join(k.get("text") or "" for k in to(uid))


# words
for t, k in (("потрібен сантехнік", "sant"), ("Ищу электрика", "elek"), ("ремонт холодильника", "tech"), ("полагодити пральну машину", "tech"), ("нужен мастер", ""), ("потрібні вантажники", "car"),
             ("вставити вікно", "door"), ("сантехник", "sant"), ("де знайти майстра?", "")):
    assert m.find(t) == k, (t, m.find(t))
for t in ("дякую електрикам", "електрики вже працюють? коли дадуть світло", "нема електрики", "чи є електрика?", "зникла електрика", "немає світла", "Перекопська 146", "вікна вибило", "дякуємо майстрам, світло є", "привіт", "Майстерська 5", "нема воды"):
    assert m.find(t) is None, (t, m.find(t))
assert m.phone("+38 (050) 123-45-67") == m.phone("0501234567") == PH and not m.phone("12345") and not m.phone("0 800 501 720")

# the empty list
assert "щойно відкрився" in say(5, "/maistry") and "ще немає" in say(5, "потрібен сантехнік") and "og:k:master" in str(sent)
assert "102" in say(5, "майстер шахрай, вкрав гроші")

# a master registers
A = "Крани, труби, бойлери. Таврійський, Шуменський. Від 300 грн."
assert "Що ви робите" in say(7, "/start maister_new"); assert "Як вас звати" in press(7, "ms:nk:sant")
assert "лише ім’я" in say(7, "Сергій 0501234567") and "Що саме" in say(7, "сергій")
for t in ("Крани, дзвоніть 050 123 45 67 будь-коли", "Крани й труби, вул. Перекопська", "Ремонт газових колонок і котлів", "х" * 300, "Крани"):
    assert "✋" in say(7, t), t
assert "ваш телефон" in say(7, A) and "request_contact" in str(sent)
assert "не схоже" in say(7, contact={"phone_number": "+380671112233", "user_id": 99}) and "не схоже" in say(7, "123")
assert PH in say(7, contact={"phone_number": "380501234567", "user_id": 7}) and not to(1)
i = str(st["ms"]["n"])
press(8, f"ms:send:{i}"); assert st["ms"]["m"][i]["s"] == "draft"
press(7, f"ms:send:{i}"); assert PH in to(1)[0]["text"] and "підтверджено" in to(1)[0]["text"]
assert "вже немає" in press(5, f"ms:p:{i}") and not m.live(st)                # not yet approved
press(7, f"ms:y:{i}"); press(5, f"ms:y:{i}"); assert not m.live(st)          # only the owner
press(1, f"ms:y:{i}"); assert m.live(st) and "додано" in to(7)[0]["text"]
assert "вже у списку" in say(7, "/start maister_new")
sealed = json.dumps(bot.seal(json.loads(json.dumps(st))), ensure_ascii=False)
assert PH not in sealed and "Сергій" not in sealed and '"ms": {"n"' not in sealed

# people look: the phone is nowhere but in the answer to the tap
for x in (say(5, "/maistry"), press(5, "ms:home"), press(5, "ms:k:sant"), press(5, f"ms:c:{i}"), say(5, "нужен сантехник")):
    assert "123 45" not in x and x
assert "Сергій" in press(5, "ms:k:sant") and "відгуків ще немає" in press(5, "ms:k:sant")
press(6, f"ms:up:{i}"); assert m.rating(st, i) == (0, 0)                     # did not take the phone: no vote
assert PH in press(5, f"ms:p:{i}") and "Не платіть наперед" in to(5)[0]["text"] and not to(1)

# the question two days later, once, by day
day = lambda d, hh=12: (datetime.datetime.now(bot.KYIV) + datetime.timedelta(days=d)).replace(hour=hh)  # noqa: E731
sent.clear(); m.tidy(st, day(1)); m.tidy(st, day(4, 21)); assert not sent
m.tidy(st, day(4)); assert "Допоміг?" in to(5)[0]["text"] and to(5)[0]["disable_notification"]
sent.clear(); m.tidy(st, day(5)); assert not sent
assert "Чудово" in press(5, f"ms:up:{i}") and m.rating(st, i) == (1, 0)
assert "✋" in say(5, "Дзвоніть йому 050 123 45 67")
say(5, "Швидко полагодив кран, ціна чесна"); assert "Швидко" in to(1)[0]["text"]
x = str(st["ms"]["n"]); assert "Швидко" not in press(6, f"ms:c:{i}") and "👍 1" in press(6, f"ms:c:{i}")
press(6, f"ms:ry:{x}"); assert st["ms"]["r"][x]["s"] == "owner"
press(1, f"ms:ry:{x}"); assert "Швидко" in press(6, f"ms:c:{i}")
press(5, f"ms:dn:{i}"); assert m.rating(st, i) == (0, 1) and "Швидко" not in press(6, f"ms:c:{i}")
say(5, "5.2 немає світла"); assert not st["ms"]["w"] and "ms:r" not in str(sent)
assert say(5, "Перекопська 146") and "Напишіть" not in to(5)[0]["text"][:12]
for u in (21, 22):
    press(u, f"ms:p:{i}"); press(u, f"ms:dn:{i}")
assert "незадоволені" in to(1)[0]["text"]
press(6, f"ms:bad:{i}"); assert "Скарга" in to(1)[0]["text"]

# phones are not collected
for n in range(8):
    st["ms"]["m"][str(900 + n)] = {"k": "elek", "n": "Н", "t": "Проводка", "p": f"067 000 00 0{n}", "a": f"h{n}", "c": "", "s": "on", "at": int(time.time())}
got = [press(30, f"ms:p:{900 + n}") for n in range(8)]
assert sum("067" in g for g in got) == m.PHONES_DAY and "завтра" in got[-1] and "067 000 00 00" in press(30, "ms:p:900")
for n in range(8):
    m._drop(st["ms"], str(900 + n))
assert bot.who(30) not in st["ms"]["got"]
# the same number twice, a typed number, cancel
press(9, "ms:nk:elek"); say(9, "Іван"); say(9, "Розетки, проводка, щитки"); assert "уже є" in say(9, PH)
press(9, "ms:nk:elek"); say(9, "Іван"); say(9, "Розетки, проводка, щитки"); assert "067 765 43 21" in say(9, "067-765-43-21"); press(9, f"ms:send:{st['ms']['n']}"); assert "вручну" in to(1)[0]["text"]
press(1, f"ms:ban:{st['ms']['n']}"); assert "не можемо" in say(9, "/start maister_new")
press(10, "ms:nk:elek"); assert "скасовано" in say(10, "✖ Скасувати") and "скасовано" in say(10, "✖ Скасувати") and bot.who(10) not in st["ms"]["w"]
press(10, "ms:nk:elek"); assert "Телефони" in say(10, "/telefony") or "телефони" in say(10, "/telefony")

# three months: still working? No answer — off the list; the master leaves by one tap, with the reviews
sent.clear(); m.tidy(st, day(91)); assert "Ще берете" in to(7)[0]["text"]
press(7, f"ms:yes:{i}"); assert "ask" not in st["ms"]["m"][i]
blocked.add(7); st["ms"]["m"][i]["at"] = int(day(-1).timestamp()); m.tidy(st, day(95)); m.tidy(st, day(106)); assert not m.live(st) and not st["ms"]["got"] and not st["ms"]["r"]
blocked.clear()
st["ms"]["m"]["5000"] = {"k": "sant", "n": "О", "t": "Крани", "p": PH, "a": bot.who(7), "c": "", "s": "on", "at": int(time.time())}
press(8, "ms:del:5000"); assert m.live(st); press(7, "ms:del:5000"); assert not m.live(st)
# the invitation: once, in the masters' topic, by day
bot._chat, bot.topics, bot.AB_NOW = (lambda: -100), (lambda: {"masters": 20}), {}
d = datetime.datetime(2026, 12, 30, 16, 40, tzinfo=bot.KYIV)
sent.clear(); m.invite(st, d.replace(hour=22)); m.invite(st, d.replace(year=2027, month=2, day=3)); assert not sent
m.invite(st, d); m.invite(st, d); assert len(sent) == 1 and sent[0][1]["message_thread_id"] == 20 and "maister_new" in sent[0][1]["text"]
print("masters: all OK")
