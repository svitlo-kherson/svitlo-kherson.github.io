"""The channel's columns: nothing without the owner's button, nothing dangerous, no children's names. Run: python scripts/test_columns.py"""
import datetime
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bot  # noqa: E402
import columns as c  # noqa: E402

sent = []
bot.api = lambda m, **k: sent.append((m, k)) or {"message_id": 9}
bot.admins = lambda: {1}
bot.AB_NOW = False
CH = "@" + bot.channel_name()
to = lambda x: [k for m, k in sent if m in ("sendMessage", "sendPhoto") and k["chat_id"] == x]  # noqa: E731
btn = lambda k: [b["callback_data"] for r in k["reply_markup"]["inline_keyboard"] for b in r if "callback_data" in b]  # noqa: E731
st = {}


def say(uid, text):
    sent.clear()
    bot.handle_private(st, {"chat": {"id": uid}, "from": {"id": uid}, "text": text, "message_id": 5})


def press(uid, data):
    sent.clear()
    bot.handle_callback(st, {"id": "q", "from": {"id": uid}, "data": data, "message": {"chat": {"id": uid}, "message_id": 6}})


# ---------- which news is calm ----------
KARATE = "Учениця 6-А класу Херсонського ліцею №20 Олена Прикладна здобула бронзову медаль на змаганнях із карате.\n\nВітаємо!"
HOCKEY = "🏒 Херсонський хокейний клуб «Дніпро» завершив рік перемогою над «Шершнями».\n\nСуперники першими відкрили рахунок."
MONEY = "⚡️Додаткова адресна підтримка: по 1 000 грн щомісяця для найбільш вразливих українців\n\nКошти надійдуть автоматично."
assert c.brief_line(KARATE) == ("🏅", "Юна херсонка здобула бронзову медаль на змаганнях із карате."), c.brief_line(KARATE)
assert c.brief_line(HOCKEY)[0] == "🏅" and c.brief_line(MONEY) == ("💰", MONEY[2:].split("\n")[0] + ".")
for t in ("Унаслідок обстрілу пошкоджено школу, учні навчаються онлайн і беруть участь у конкурсах.",
          "Завтра о 12:00 відбудеться концерт у міській бібліотеці, запрошуємо всіх охочих мешканців.",
          "Видача продуктових наборів: пенсіонери можуть отримати допомогу за паспортом щодня.",
          "Триває ремонт на ТЕЦ, компенсації мешканцям виплатять до кінця місяця.",
          "Наші воїни здобули перемогу на турнірі з футболу серед військових частин області.",
          "Юна спортсменка Олена Прикладна з Херсона перемогла на турнірі з шахів серед дітей.",
          "Команда ліцею №20 здобула перемогу на міському турнірі з шахів серед школярів.",
          "Хочете отримати виплату, але не знаєте, з чого почати?", "Сьогодні в місті гарна погода й багато усмішок."):
    assert c.brief_line(t) is None, (t, c.brief_line(t))

NOW = datetime.datetime(2027, 1, 5, 17, 5, tzinfo=bot.KYIV)


def fetch(url):
    if "khersonskaODA" in url:
        raise OSError("closed")
    rows = [(1, NOW - datetime.timedelta(days=5), MONEY), (2, NOW - datetime.timedelta(hours=30), MONEY), (3, NOW - datetime.timedelta(hours=9), HOCKEY),
            (4, NOW - datetime.timedelta(hours=5), "❗️Загроза ударних БпЛА! Перемога буде за нами, тримаймося разом."), (5, NOW - datetime.timedelta(hours=2), KARATE)]
    return "".join(f'<div class="tgme_widget_message_wrap"><div data-post="kherson_miskrada/{i}"></div><div class="tgme_widget_message_text">{t}</div><time datetime="{w.isoformat()}"></time></div>'.replace("\n", "<br/>") for i, w, t in rows)


c.run(st, NOW.replace(hour=16), fetch); assert not sent
c.run(dict(st, auto_off=True), NOW, fetch); assert not sent
c.run(st, NOW, fetch)
m = to(1)[0]; assert not to(CH) and "Юна херсонка" in m["text"] and "1 000 грн" in m["text"] and "Дніпро" not in m["text"] and "БпЛА" not in m["text"], m["text"]
i = btn(m)[-1].split(":")[2]
sent.clear(); c.run(st, NOW, fetch); assert not sent                                     # once a day
press(5, f"cl:y:{i}"); assert not to(CH)                                                 # a stranger
press(1, f"cl:x:{i}:0"); assert not to(CH) and "Юна херсонка" not in to(1)[0]["text"] and "1 000 грн" in to(1)[0]["text"]
press(1, f"cl:y:{i}"); assert "1 000 грн" in to(CH)[0]["text"] and to(CH)[0]["disable_notification"] and "reply_markup" not in to(CH)[0] and "Опубліковано" in to(1)[0]["text"]
press(1, f"cl:y:{i}"); assert not to(CH)                                                 # a second tap
sent.clear(); c.run(st, NOW + datetime.timedelta(days=1), fetch); assert not to(1)       # only one new item is left: no post
fresh = {}
c.run(fresh, NOW, fetch); assert fresh["col"]["it"]
c.run(fresh, NOW.replace(hour=3) + datetime.timedelta(days=3), fetch); assert not fresh["col"]["it"]       # stale news goes

# ---------- «Людина міста» ----------
A = ["Олена", "Ремонтую швейні машинки й шию на замовлення.", "Почалося з бабусиної машинки, яку я розібрала в десять років.", "Змащуйте машинку раз на пів року, і вона переживе всіх.", "За людей, які завжди підкажуть і допоможуть."]
say(5, "/start lyudyna"); assert "П’ять простих запитань" in to(5)[0]["text"]
press(5, "cl:go:0"); assert "1 з 5" in to(5)[0]["text"]
for bad in ("Олена Прикладна Іванівна", "Олена, 45"):
    say(5, bad); assert "Досить лише імені" in to(5)[0]["text"]
say(5, A[0])
for bad in ("Служу у війську, зв’язківець", "Працюю електриком в обленерго вже двадцять років", "Шию на Перекопській 146, заходьте", "Шию на замовлення, 050 123 45 67", "Після обстрілу лагоджу вікна сусідам", "x" * 400):
    say(5, bad); assert "✋" in to(5)[0]["text"] and len(next(iter(st["col"]["w"].values()))["a"]) == 1, bad
for a in A[1:]:
    say(5, a)
m = to(5)[0]; assert all(a in m["text"] for a in A) and "Погоджуєтеся" in m["text"] and not to(1) and not to(CH)
i = btn(m)[0].split(":")[2]
press(1, f"cl:y:{i}"); assert not to(CH)                                                 # the person has not agreed yet
press(6, f"cl:ok:{i}"); assert not to(1)
press(5, f"cl:ok:{i}"); assert A[1] in to(1)[0]["text"] and not to(CH)
sealed = bot.seal(st); assert "col" not in sealed and "швейні" not in json.dumps(sealed, ensure_ascii=False)
press(1, f"cl:y:{i}"); assert A[1] in to(CH)[0]["text"] and "у каналі" in to(5)[0]["text"]
press(5, "cl:go:0"); say(5, "/telefony"); assert not st["col"]["w"]                       # a command is a command
press(5, "cl:go:0"); press(5, "cl:no:0"); assert not st["col"]["w"] and "скасовано" in to(5)[0]["text"]

# ---------- «Старий Херсон» ----------
import tempfile  # noqa: E402
c.OLD = Path(tempfile.mkdtemp()) / "o.json"
c.OLD.write_text(json.dumps([{"file": "img/old/1.jpg", "text": "1855 рік.", "ask": "Впізнаєте?", "credit": "Автор", "page": "https://commons.wikimedia.org/x"}]), encoding="utf-8")
sun = lambda d: datetime.datetime(2027, 1, d, 11, 3, tzinfo=bot.KYIV)  # noqa: E731
for d, want in ((3, 0), (10, 1), (10, 0), (17, 0), (24, 0)):                              # the only picture is not repeated
    sent.clear(); c.run(st, sun(d), fetch); assert len(to(1)) == want, (d, sent)
    if want:
        i = btn(to(1)[0])[0].split(":")[2]
        press(1, f"cl:y:{i}"); assert to(CH)[0]["photo"].endswith("img/old/1.jpg") and "👀" not in to(CH)[0]["caption"]
for p in json.loads((Path(__file__).resolve().parent / "old_kherson.json").read_text(encoding="utf-8")):
    assert (Path(__file__).resolve().parent.parent / p["file"]).exists() and p["credit"] and p["page"].startswith("https://commons.wikimedia.org/") and len(c.old_text(p)) < 1000, p
print("columns: all OK")
