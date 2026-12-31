"""«Оголошення»: nothing appears without the owner's yes; no addresses, phones or authors in the open files. Run: python scripts/test_notices.py"""
import datetime
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bot  # noqa: E402
import city_pages  # noqa: E402
import notices as n  # noqa: E402

sent = []
bot.api = lambda m, **k: sent.append((m, k)) or {"message_id": 1}
bot.admins = lambda: {1}
n.OUT = Path(tempfile.mkdtemp()) / "notices.json"
out = lambda: json.loads(n.OUT.read_text(encoding="utf-8"))["items"] if n.OUT.exists() else []  # noqa: E731
to = lambda c: [k for m, k in sent if m == "sendMessage" and k["chat_id"] == c]  # noqa: E731
st = {}


def say(uid, text):
    sent.clear()
    bot.handle_private(st, {"chat": {"id": uid}, "from": {"id": uid}, "text": text, "message_id": 5})


def press(uid, data):
    sent.clear()
    bot.handle_callback(st, {"id": "q", "from": {"id": uid}, "data": data, "message": {"chat": {"id": uid}, "message_id": 6}})


T = "Дитячий велосипед, добрий стан, 1 500 грн. Таврійський."
# what is refused and what is not
for t in ("Продам", "x" * 400, "Велосипед, дзвоніть 050 123 45 67 після обіду", "Велосипед, пишіть @olena_ks у Telegram", "Велосипед, фото тут https://olx.ua/123",
          "Віддам диван, вул. Перекопська, забирати самим", "Віддам диван, Перекопська 146, забирати самим", "Віддам диван, кв. 12, третій під’їзд",
          "Потрібен майстер, після обстрілу вибило вікна", "Ставки на спорт, легкі гроші щодня", "Продам ліки від тиску, залишилися зайві", "Продам сигарети блоками, дешево",
          "Навчу заробляти на крипті, пишіть усі", "Продам патрони та зброю, недорого", "Продам диван, потрібен аванс 500 грн", "Продам велосипед, але тільки передоплата на картку"):
    assert n.problem(t), t
for t in (T, "Продам дитяче ліжко, добрий стан, 1500 грн, доставка по місту", "Напишу скрипт для вашого сайту, недорого", "Потрібен електрик: замінити патрон у люстрі. Центр.", "Віддам підставку для квітів, є доставка", "Віддам дитячі речі, 2–3 роки, чисті. Центр.", "Потрібен сантехнік: тече кран на кухні. Шуменський.", "Зимова куртка 48 розмір, майже нова, 700 грн", "Продам холодильник Samsung, 180 см, працює, 4000 грн"):
    assert not n.problem(t), (t, n.problem(t))
for k in ("sell", "give", "master"):
    press(5, f"og:k:{k}"); eg = to(5)[0]["text"].split("<i>")[1].split("</i>")[0]; assert not n.problem(eg), eg
press(5, "og:no"); assert not st["adv"]["w"]

# the whole way
say(5, "/start ogo"); assert "Безкоштовне оголошення" in to(5)[0]["text"]
press(5, "og:k:sell"); say(5, "Велосипед, дзвоніть 050 123 45 67"); assert "Телефони" in to(5)[0]["text"] and not st["adv"]["ads"]
say(5, T); i = str(st["adv"]["n"]); assert "Так побачать люди" in to(5)[0]["text"] and not to(1)
press(6, f"og:send:{i}"); assert st["adv"]["ads"][i]["s"] == "draft"                  # someone else's button
press(5, f"og:send:{i}"); assert T in to(1)[0]["text"] and not out()
press(5, f"og:y:{i}"); assert not out() and st["adv"]["ads"][i]["s"] == "owner"        # only the owner publishes
press(1, f"og:y:{i}"); assert [x["t"] for x in out()] == [T] and set(out()[0]) == {"id", "k", "t", "d"} and "на сайті" in to(5)[0]["text"]
press(1, f"og:y:{i}"); assert "Уже вирішено" in to(1)[0]["text"]
sealed = bot.seal(st); assert "adv" not in sealed and T not in json.dumps(sealed, ensure_ascii=False)
assert bot.unseal(json.loads(json.dumps(sealed)))["adv"] == json.loads(json.dumps(st["adv"]))

# an answer goes to the author only and is not kept
say(7, f"/start og_{i}"); assert T in to(7)[0]["text"] and "Не платіть наперед" in to(7)[0]["text"]
say(7, "Хочу купити, мій номер 050 765 43 21"); assert "050 765 43 21" in to(5)[0]["text"] and "Передали" in to(7)[0]["text"] and not to(1)
assert "765" not in json.dumps(st) and out() and "w" in st["adv"] and not st["adv"]["w"]
say(7, f"/start og_{i}"); say(7, "Дивіться https://scam.com/pay"); assert not to(5)
say(7, f"/start og_{i}"); say(7, "/telefony"); assert not to(5) and not st["adv"]["w"]          # a command is a command
press(7, f"og:bad:{i}"); assert "Скарга" in to(1)[0]["text"] and out()
say(5, f"/start og_{i}"); assert "ваше оголошення" in to(5)[0]["text"]
for _ in range(12):
    say(8, f"/start og_{i}"); say(8, "Ще продаєте? Мій @name")
assert not to(5) and "Спробуйте завтра" in to(8)[0]["text"]
# the author takes it off; a stranger cannot
press(7, f"og:del:{i}"); assert out()
press(5, f"og:del:{i}"); assert not out()
say(7, f"/start og_{i}"); assert "вже немає" in to(7)[0]["text"]

# limits, the ban, the term
for x in range(3):
    press(9, "og:k:give"); say(9, f"Віддам книжки для дітей, частина {x}, Центр"); press(9, f"og:send:{st['adv']['n']}"); press(1, f"og:y:{st['adv']['n']}")
assert len(out()) == 3
press(9, "og:k:give"); assert not to(9)
say(9, "/oholoshennia"); assert "Одночасно можна" in to(9)[-1]["text"]
n.tidy(st, datetime.datetime.now(bot.KYIV) + datetime.timedelta(days=29)); assert len(out()) == 3
press(1, f"og:ban:{st['adv']['n']}"); assert not out() and not st["adv"]["ads"]
say(9, "/start ogo"); assert "не приймаємо" in to(9)[0]["text"]
press(5, "og:k:sell"); say(5, T); press(5, f"og:send:{st['adv']['n']}"); press(1, f"og:y:{st['adv']['n']}"); assert out()
n.tidy(st, datetime.datetime.now(bot.KYIV) + datetime.timedelta(days=30)); assert not out()

# the page: escaped, with the link to answer
root = city_pages.ROOT; city_pages.ROOT = Path(tempfile.mkdtemp())
(city_pages.ROOT / "notices.json").write_text(json.dumps({"items": [{"id": 3, "k": "sell", "t": "Стіл <b>", "d": "2026-12-30"}]}), encoding="utf-8")
p = city_pages.oholoshennia({}, "2026-12-30", {}); assert "Стіл &lt;b&gt;" in p and "?start=og_3" in p and "Віддам</h2>" not in p
(city_pages.ROOT / "notices.json").unlink(); assert "поки немає" in city_pages.oholoshennia({}, "2026-12-30", {})
city_pages.ROOT = root
print("notices: all OK")
