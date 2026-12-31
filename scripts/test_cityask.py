"""Short questions about fuel, tariffs, recipes, the calendar and the weather; «Сповіщення» asks for the address first. Run: python scripts/test_cityask.py"""
import datetime
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import addr  # noqa: E402
import bot  # noqa: E402
import cityask as c  # noqa: E402
import fuel  # noqa: E402

sent, UID = [], 4242
bot.api = lambda m, **k: sent.append((m, k)) or {"message_id": 500 + len(sent)}
bot.admins = lambda: {1}
now = datetime.datetime.now(bot.KYIV)
fuel.load = lambda: {"d": now.date().isoformat(), "v": {"a95": 74.52, "gas": 55.7}}
st = {"reports": [], "wx": {"t": now.timestamp(), "d": now.date().isoformat(), "line": "🌡 Погода: 0…+3°"}}


def say(text, uid=UID):
    sent.clear()
    bot.handle_private(st, {"chat": {"id": uid, "type": "private"}, "from": {"id": uid, "first_name": "Т"}, "text": text, "message_id": 1})
    return json.dumps([k for m, k in sent if m == "sendMessage"], ensure_ascii=False)


def press(data):
    sent.clear()
    bot.handle_callback(st, {"id": "q", "data": data, "from": {"id": UID}, "message": {"message_id": 77, "chat": {"id": UID, "type": "private"}}})
    return json.dumps([k for m, k in sent if m == "sendMessage"], ensure_ascii=False)


for q, want in (("бензин", "74,52"), ("Топливо", "74,52"), ("ціна бензину", "74,52"), ("скільки коштує дизель?", "55,70"), ("тарифи", "за кВт·год"), ("скільки коштує світло", "за кВт·год"), ("почем газ", "за куб"),
                ("рецепт борща", "#borshch"), ("рецепт голубців", "Голубці"), ("рецепт", "Усі рецепти"), ("що приготувати сьогодні?", "Усі рецепти"), ("календар", "kalendar.html#posiv"), ("коли садити помідори", "kalendar.html#posiv"),
                ("погода", "0…+3°"), ("погода на завтра", "Погода на тиждень"), ("какая погода", "0…+3°")):
    for uid in (UID, 1):                            # the owner asks too
        r = say(q, uid)
        assert want in r and len(sent) == 1, (q, uid, r[:400])
fuel.load = lambda: {"d": "2026-01-01", "v": {"a95": 74.52}}
assert "74,52" not in say("бензин")                    # an old price is never told
for q in ("продам бензин", "немає газу", "запах газу", "субсидія на газ", "загубив календар", "немає світла", "3.1", "Перекопська 146", "світло є", "коли дадуть світло", "графік", "вода", "не працює тролейбус"):
    assert c.kind(q) is None, q
bad = {r["street"] for r in addr.rows() if c.kind(r["street"] + " 5") or c.kind(r["street"])}
assert not bad, bad                                    # a street is a street

# «Сповіщення»: a new person writes the address and is subscribed at once
h = bot.who(UID)
r = say("🔔 Сповіщення")
assert "свою адресу" in r and "pk_sub" in r and "sub_1.1" not in r and "sub_1.1" in press("pk_sub")
r = say("Перекопська 146")
assert "Готово" in r and "Перекопська 146 — підчерга <b>5.1" in r and st["sb"][h]["s"] == ["5.1"] and h not in st["psub"], r
r = say("🔔 Сповіщення")                               # the second time: what is on
assert "Ваші сповіщення" in r and "Додати підчергу" in r
r = say("Перекопська 146")                             # just an address afterwards is just an address
assert "Готово" not in r and "підчерга <b>5.1" in r, r
press("st_sub")
assert "Готово" in say("2.3") and st["sb"][h]["s"] == ["5.1", "2.3"]
bot.unsubscribe(st, UID)
say("/pidpys")
assert "Готово" not in say("🗓 Мій графік") and "Готово" not in say("5.1")      # moved on to something else
say("/pidpys")
assert "Готово" not in say("Перекопська 10") and "Готово" in say("Перекопська 146")      # the house is not in the file: ask on
bot.unsubscribe(st, UID)
# «Немає світла»: the address is the report
r = say("🔌 Немає світла")
assert "Де немає світла" in r and "pick" in r and "off_1.1" not in r and "off_1.1" in press("pick")
say("Перекопська 146")
assert [x["s"] for x in st["reports"] if x["off"]] == ["5.1"], st["reports"]
print("city questions: all OK")
