"""«✍️ Адміністратору»: one text goes to the administrator, the answer comes back from the bot; limits, blocking; encrypted ids in admins.txt.
Run: python scripts/test_letters.py"""
import json
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import adminids  # noqa: E402
import bot  # noqa: E402
import letters as L  # noqa: E402

OWN, ANN, BOB = 111222333, 700800900, 700800901
sent, bad = [], []


def api(method, **k):
    sent.append((method, k))
    return {"message_id": 100 + len(sent)}


bot.greet = lambda chat, *a, **k: api("sendMessage", chat_id=chat, text="hello")
bot.api, bot.admins, bot._news = api, lambda: {OWN}, lambda: {}
st = {"reports": [], "sb": {}}
to = lambda c: " ".join(k.get("text") or "" for _, k in sent if k.get("chat_id") == c)  # noqa: E731


def ok(name, cond):
    if not cond:
        bad.append(f"{name}: {sent}"[:600])


def say(uid, text="", **more):
    sent.clear()
    m = {"chat": {"id": uid, "type": "private"}, "from": {"id": uid, "first_name": "Ганна"}, "message_id": 5, **more}
    bot.handle_private(st, {**m, "text": text} if text else m)


def press(uid, data, mid=6):
    sent.clear()
    bot.handle_callback(st, {"id": "q", "from": {"id": uid}, "data": data, "message": {"chat": {"id": uid, "type": "private"}, "message_id": mid}})


def letter(uid, text="У мене неправильна черга: на сайті 2.3, а вимикають як 4.1"):
    say(uid, "/start lyst")
    say(uid, text)


# ---- there
say(ANN, "✍️ Адміністратору")
ok("the bot asks for the text", "Напишіть адміністратору" in to(ANN) and not to(OWN))
say(ANN, "У мене неправильна черга: на сайті 2.3, а вимикають як 4.1 <b>")
ok("the letter comes whole, the bot does not answer it itself", "неправильна черга" in to(OWN) and "&lt;b&gt;" in to(OWN) and "Ганна" in to(OWN) and "Передали" in to(ANN) and len(sent) == 2)
kb = [b for _, k in sent if k["chat_id"] == OWN for b in k["reply_markup"]["inline_keyboard"][0]]
ok("callback data fits 64 bytes and has no open id", all(len(b["callback_data"].encode()) <= 64 and str(ANN) not in b["callback_data"] for b in kb))
reply, ban = (b["callback_data"] for b in kb)
say(ANN, "Перекопська 146")
ok("the next text is not a letter", not to(OWN))
say(BOB, "Розкажіть щось про рибалку на вихідних")
ok("not understood: said so, a button to write, nothing to the owner", "не зрозумів" in to(BOB) and "lt:w" in str(sent) and not to(OWN) and "Розкажіть" in str(st["unkq"]))
say(BOB, "Добрий день, у вас на сайті помилка")
ok("a complaint: no promise, a button to write", "адміністратора" not in to(BOB) and "lt:w" in str(sent) and not to(OWN))

# ---- and back
press(OWN, reply)
ok("the answer is asked for", sent[-1][1]["reply_markup"].get("force_reply"))
rt = {"message_id": 100 + len(sent), "text": "↩️ Напишіть відповідь."}
say(OWN, "Дякую, виправимо", reply_to_message=rt)
ok("the answer comes from the bot", "Дякую, виправимо" in to(ANN) and str(OWN) not in json.dumps([k for _, k in sent if k["chat_id"] == ANN]) and "Надіслано" in to(OWN))
for k in ("voice", "document", "contact", "video_note"):
    say(OWN, reply_to_message=rt, **{k: {"file_id": "F"}})
    ok(f"{k} is not sent", not to(ANN) and not any(m == "copyMessage" for m, _ in sent) and "Не надіслано" in to(OWN))
say(OWN, reply_to_message=rt, photo=[{"file_id": "F"}])
ok("a photo is", any(m == "copyMessage" and k["chat_id"] == ANN for m, k in sent))
press(ANN, "lt:w")
say(ANN, "Дякую вам велике, чекаю")
ok("the person answers by the button", "чекаю" in to(OWN))

# ---- what is not a letter
say(BOB, "/lyst")
press(BOB, "lt:x")
say(BOB, "Скільки коштує хліб на ринку сьогодні")
ok("cancelled", "Лист" not in to(OWN))
for t in ("немає світла", "Перекопська 146", "/zaraz", "🗓 Мій графік"):
    say(BOB, "/lyst")
    say(BOB, t)
    ok(f"«{t}» is answered by the bot", "Лист" not in to(OWN) and to(BOB))
    ok("and the waiting is over", not st["lt"]["w"])
say(BOB, "/lyst")
press(BOB, "ci_n_home")
ok("another button ends the waiting", not st["lt"]["w"])
say(BOB, "/lyst")
st["lt"]["w"][bot.who(BOB)] = time.time() - 3600
say(BOB, "Добрий вечір, маю питання щодо сайту")
ok("too late", "Лист" not in to(OWN))
for t, k in (("Дивіться https://x.ru тут", {}), ("щ" * 1600, {}), ("", {"voice": {"file_id": "F"}}), ("чуже повідомлення з каналу", {"forward_origin": {"type": "user"}})):
    say(BOB, "/lyst")
    say(BOB, t, **k)
    ok(f"not passed on: {t[:20]} {k}", not to(OWN) and to(BOB))

# ---- limit, blocking
for _ in range(5):
    letter(BOB)
say(BOB, "/lyst")
ok("five a day", "завтра" in to(BOB) and not to(OWN) and st["lt"]["n"][bot.who(BOB)][1] == 5)
press(BOB, ban)
ok("only the administrator blocks", not st["lt"].get("ban"))
press(OWN, ban)
say(ANN, "/lyst")
ok("blocked", not to(OWN) and "не передаємо" in to(ANN))
say(ANN, "Скільки коштує хліб на ринку сьогодні")
ok("blocked: other messages are not passed on either", not to(OWN))
press(OWN, ban.replace("lt:b", "lt:u"))
letter(ANN)
ok("unblocked", "Лист" in to(OWN))
ok("nothing about it is open in bot.json", "lt" not in bot.seal(st) and str(OWN) not in json.dumps(bot.seal(st)))

# ---- letters without an answer: /cherga
st["lt"].update(q={}, n={}, ban=[])
Q = lambda: st["lt"]["q"]  # noqa: E731
kb_own = lambda: [b["callback_data"] for _, k in sent if k.get("chat_id") == OWN and k.get("reply_markup") for r in k["reply_markup"].get("inline_keyboard", []) for b in r]  # noqa: E731
letter(ANN, "Не працює пошук за адресою")
ok("it waits", len(Q()) == 1 and {"lt:d:1", "lt:q:1:fix", "lt:q:1:chk", "lt:q:1:obl"} <= set(kb_own()) and all(len(x.encode()) <= 64 for x in kb_own()))
say(OWN, "/cherga")
ok("and is shown again", "Чекає на вас: 1" in to(OWN) and "Не працює пошук" in to(OWN) and "Лист без відповіді" in to(OWN))
rt = {"message_id": 100 + len(sent), "text": "✍️ Лист без відповіді"}
press(ANN, "lt:q:1:fix")
ok("only the administrator answers", not any(m == "sendMessage" for m, _ in sent) and Q())
press(OWN, "lt:q:1:chk")
ok("«Перевіримо» is sent, the letter stays", "Ми це перевіримо" in to(ANN) and Q()["1"]["chk"] and "лишився" in to(OWN))
press(OWN, "lt:q:1:chk")
ok("not twice", not to(ANN) and "Нічого не надіслано" in to(OWN))
say(OWN, "Уже працює, дякуємо", reply_to_message=rt)
ok("an answer in words to the card closes it", "Уже працює" in to(ANN) and not Q())
say(OWN, "/cherga")
ok("empty", "Нічого не чекає" in to(OWN))
for k, words in (("fix", "ми це виправимо"), ("obl", "Херсонобленерго")):
    letter(ANN, "На сайті неправильна черга, подивіться")
    press(OWN, f"lt:q:{max(Q())}:{k}")
    ok(f"ready answer {k}", words in to(ANN) and not Q() and "Надіслано" in to(OWN))
letter(ANN, "Закрийте мій лист без відповіді")
press(OWN, f"lt:d:{max(Q())}")
ok("closed silently", not to(ANN) and not Q())
letter(ANN, "Старий лист, на який забули відповісти")
Q()[max(Q())]["at"] -= 31 * 86400
say(OWN, "/cherga")
ok("a month later it is gone", "Нічого не чекає" in to(OWN))
ok("letters are not open in bot.json", "Старий лист" not in json.dumps(bot.seal(st), ensure_ascii=False))
st["lt"].update(q={}, n={})

# ---- 31.12, chosen by the owner: a question about light is answered by the bot itself, the letter goes only by the button
for t in ("Час відключення вже пройшов.  Де світло", "Когда дадут свет на Шуменском?", "Уже третю годину сидимо без світла, скільки можна"):
    st["lt"].update(q={}, n={})
    letter(ANN, t)
    ok(f"answered at once, not a letter: {t}", not to(OWN) and "Все одно надіслати" in to(ANN) and len(to(ANN)) > 150 and "lt:s" in str(sent) and not Q() and not st["lt"]["w"])
    press(ANN, "lt:s")
    ok("the button sends it whole", t in to(OWN) and "Передали" in to(ANN) and len(Q()) == 1 and st["lt"]["n"][bot.who(ANN)][1] == 1)
    press(ANN, "lt:s")
    ok("not twice", not to(OWN) and "вже передано" in to(ANN) and len(Q()) == 1)
letter(ANN, "Де світло? Час уже вийшов")
st["lt"]["ban"] = [bot.who(ANN)]
press(ANN, "lt:s")
ok("blocked: the button sends nothing", not to(OWN))
st["lt"]["ban"] = []
for t in ("Дякую за такий новий рік", "На сайті світло є, а насправді немає світла", "Чому бот пише, що світло є?", "Коли буде вода на Острові?", "У мене неправильний графік, світла немає в інший час"):
    st["lt"].update(n={})
    letter(ANN, t)
    ok(f"still a letter: {t}", t in to(OWN))
st["lt"].update(q={}, n={})

# ---- a copy of an official post that is published already
CITY = "💡 У громаді фіксуються перебої з електропостачанням через перевантаження електромережі.\n\nЗа потреби ви можете скористатися пунктами незламності. Адресу найближчого можна дізнатися за номером єдиного контакт-центру: 0800 101 102."
PLAN = "За інформацією АТ \"Херсонобленерго\" сьогодні, 01.01, планується відключення електроенергії черги 1 (підчерга 1.3), черги 4 (підчерга 4.3).\n\nОрієнтовний час відключення: з 09:30 до 12:00.\n\nДетальніше - за посиланням: https://ksoe.com.ua/disconnection/"
GRID = "Унаслідок обстрілу пошкоджено обладнання на одному з об'єктів, фахівці працюють над відновленням живлення"
news = {"posts": [{"id": 1, "text": PLAN}], "city": [{"id": 2, "kind": "power", "text": CITY}], "grid": [{"id": 3, "text": GRID}]}
bot._news = lambda: news
for t, k in ((CITY.replace("0800 101 102", "+380800101102"), {}), ("Добрий день! " + CITY, {}), (CITY.split("\n")[0], {}), (PLAN, {}), (PLAN, {"forward_origin": {"type": "channel"}})):
    st["lt"].update(q={}, n={})
    say(ANN, "/lyst")
    say(ANN, t, **k)
    ok(f"a copy is answered by the bot: {t[:40]} {k}", not to(OWN) and to(ANN) == L.NEWS_TXT and "lt:s" in str(sent) and not Q() and not st["lt"]["w"])
press(ANN, "lt:s")
ok("and goes on by the button", "планується відключення" in to(OWN) and len(Q()) == 1)
for t in (CITY + " А коли дадуть світло?", CITY + " У нас на Острові теж немає", "Орієнтовний час відключення: з 09:30 до 14:00 для підчерги 4.3", "У громаді перебої з електропостачанням, знову сидимо в темряві, зробіть щось на сайті", GRID):
    st["lt"].update(q={}, n={})
    letter(ANN, t)
    ok(f"something new is a letter: {t[-60:]}", to(OWN) and len(Q()) == 1)
news.clear()
st["lt"].update(q={}, n={})
letter(ANN, CITY)
ok("not published yet: a useful hint, it goes to the administrator", "перевантаження" in to(OWN))
st["lt"].update(q={}, n={})

# ---- 01.01: a wish to take away a підчерга, written as a letter, is done by the bot
me = bot.who(ANN)
for t in ("В мене не 5.2", "«В мене не 5.2»", "у мене не 5.2, а 6.2", "прибрати 5.2", "Приберіть 5.2 будь ласка", "А як видалити з боту чергу ? В мене там 6.2 і 5.2 , треба видалити 5.2"):
    st["lt"].update(q={}, n={}, w={})
    st["sb"] = {}
    for x in ("6.2", "5.2"):
        bot.subscribe(st, ANN, x)
    letter(ANN, t)
    ok(f"taken away, no letter: {t}", st["sb"][me]["s"] == ["6.2"] and not to(OWN) and not Q() and "Прибрав 5.2" in to(ANN) and "6.2" in to(ANN) and "Оберіть" not in to(ANN))
    press(ANN, "lt:s")
    ok(f"and goes on by the button: {t}", to(OWN) and len(Q()) == 1)
    bot.subscribe(st, ANN, "5.2")
    say(ANN, t)
    ok(f"the same without a letter: {t}", st["sb"][me]["s"] == ["6.2"] and not to(OWN) and "Прибрав 5.2" in to(ANN))
for t in ("На сайті помилка, в мене не 5.2", "У мене неправильна черга: на сайті 5.2, а вимикають як 6.2", "Видаліть моє повідомлення про чергу з чату"):
    st["lt"].update(q={}, n={}, w={})
    bot.subscribe(st, ANN, "5.2")
    letter(ANN, t)
    ok(f"about the site: a letter: {t}", to(OWN) and len(Q()) == 1 and "5.2" in st["sb"][me]["s"])
st["lt"].update(q={}, n={}, w={})
st["sb"] = {}
letter(ANN, "прибрати 5.2")
ok("no notifications at all: the administrator", len(Q()) == 1)
letter(ANN, "В мене не 5.2")
ok("not theirs anyway: help to find the right one", not to(OWN) and "у вас не 5.2" in to(ANN))
st["lt"].update(q={}, n={})

# ---- old records and admins.txt
bot.STATE = Path(tempfile.mkdtemp()) / "bot.json"
bot.STATE.write_text(json.dumps({"fw": {f"{OWN}:42": bot._enc(ANN)}}))
s2 = bot.load()
ok("old keys are replaced and still work", s2["fw"].keys() == {bot.fw_key(OWN, 42)})
f = bot.STATE.with_name("admins.txt")
f.write_text(f"# note\n{OWN}\n")
ok("no token: left as it is", not adminids.seal("", f) and adminids.ids("", f) == {OWN})
ok("sealed", adminids.seal("1:TOK", f) and str(OWN) not in f.read_text() and "# note" in f.read_text())
ok("read back, once", adminids.ids("1:TOK", f) == {OWN} and not adminids.seal("1:TOK", f) and adminids.ids("2:OTHER", f) == set())

print("\n".join(bad) if bad else "letters: all OK")
sys.exit(bool(bad))
