"""30.12: names of підчерги («🏠 Дім»), «🌙 Не писати вночі» and the owner's Sunday list of what the bot did not understand.
Run: python scripts/test_names_night.py"""
import datetime
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bot  # noqa: E402

K, UID, bad, sent = bot.KYIV, 4242, [], []
bot.api = lambda m, **k: sent.append((m, k)) or {"message_id": 1}
A, B = bot.subs()[0], bot.subs()[-1]
H = bot.who(UID)
st = {"sb": {}, "reports": []}
bot.subscribe(st, UID, A)
bot.subscribe(st, UID, B)
e = st["sb"][H]
tap = lambda d: bot.handle_callback(st, {"id": "q", "data": d, "from": {"id": UID}, "message": {"message_id": 7, "chat": {"id": UID, "type": "private"}}})  # noqa: E731
at = lambda d, h, m=0: datetime.datetime(2026, 12, d, h, m, tzinfo=K)  # noqa: E731
texts = lambda: [k["text"] for m, k in sent if m == "sendMessage"]  # noqa: E731


def check(name, ok, *more):
    if not ok:
        bad.append((name, *more))


# names: pick a підчерга, pick a name, see it in the settings and in messages; remove it
tap("st_nm")
check("which підчерга", {b["callback_data"] for r in sent[-1][1]["reply_markup"]["inline_keyboard"] for b in r} == {f"st_nm_{A}", f"st_nm_{B}", "st_view"}, sent[-1])
tap(f"st_nm_{A}")
check("all the ready names", sum(b["callback_data"].startswith(f"st_nm_{A}_") for r in sent[-1][1]["reply_markup"]["inline_keyboard"] for b in r) == len(bot.NAMES) == 12)
tap(f"st_nm_{A}_1")
check("named in settings", f"{A} · 👵 Мама, {B}" in sent[-1][1]["text"], sent[-1][1]["text"])
tap("st_nm_9.9_1")
tap(f"st_nm_{A}_12")
check("foreign підчерга / wrong number ignored", st["nm"] == {H: {A: 1}}, st["nm"])
tap(f"st_nm_{B}_11")
check("a two-digit name", bot.label(st, H, B) == "📍 Інша адреса", st["nm"])
sent.clear()
bot.ask_report_sub(st, UID, UID, [A, B], off=True)
check("names on the report buttons", [r[0]["text"] for r in sent[-1][1]["reply_markup"]["inline_keyboard"]] == [f"🔌 Немає світла — {A} · 👵 Мама", f"🔌 Немає світла — {B} · 📍 Інша адреса"], sent[-1])
tap(f"st_nm_{B}_x")
s6 = {"sb": {}}
for x in bot.subs()[:7]:
    bot.subscribe(s6, UID, x)
check("six підчерги, the oldest goes", s6["sb"][H]["s"] == bot.subs()[1:7], s6)
check("names are encrypted in bot.json", "nm" not in bot.seal(st) and "held" in bot.PRIVATE and "unkq" in bot.PRIVATE)
day = lambda d: datetime.date(2026, 12, d)  # noqa: E731
ann = lambda d, a, b: [("q", day(d), {"items": [{"subs": [A], "from": a, "to": b}]}, None)]  # noqa: E731
sent.clear()
bot.notify_subs(st, ann(24, "15:00", "18:00"), at(24, 12))
check("name in an announcement", len(texts()) == 1 and f"{A} · 👵 Мама" in texts()[0], texts())

# night: useful in the morning — at 6:30, with the right day; useless by then — not at all; without the setting — as before
sent.clear()
bot.notify_subs(st, ann(25, "09:00", "12:00"), at(24, 23))
check("without the setting it comes at night", len(texts()) == 1 and "завтра" in texts()[0], texts())
tap("st_nq")
check("switched on", e.get("nq") is True and "Не писати вночі (22:00–6:30): <b>✅" in sent[-1][1]["text"])
for h, m, quiet in ((21, 59, False), (22, 0, True), (0, 0, True), (6, 29, True), (6, 30, False)):
    check(("the night's edges", h, m), bool(bot.quiet_till(e, at(24, h, m))) is quiet)
sent.clear()
bot.notify_subs(st, ann(25, "09:00", "12:00"), at(24, 23))
bot.notify_subs(st, ann(25, "03:00", "06:00"), at(25, 1))
bot.mass_send(st, H, e["c"], now=at(25, 2), text="аварія")
check("silent at night", not texts(), texts())
held = st.get("held") or []
check("one waits till 6:30 of the next day", len(held) == 1 and held[0]["at"] == at(25, 6, 30).timestamp() and "сьогодні з 09:00" in held[0]["p"]["text"], held)
real = bot.time.time
for now, n in ((at(25, 6, 0), 0), (at(25, 6, 31), 1)):
    bot.time.time = lambda now=now: now.timestamp()
    s2 = json.loads(json.dumps(st))
    bot.wake_held(s2)
    check(("in the queue at", now.hour, now.minute), len(s2.get("oq") or []) == n and len(s2.get("held") or []) == 1 - n, s2.get("oq"))
bot.time.time = lambda: at(25, 12, 5).timestamp()
s2 = json.loads(json.dumps(st))
bot.wake_held(s2)
check("too late — dropped", "oq" not in s2 and "held" not in s2)
bot.time.time = real

# a reminder of a 7:00 outage chosen for 60 minutes before: at 6:30, not at 6:00 and not lost
e["ld"] = 60
st.pop("held", None)
bot._news = lambda: {"date": "2026-12-25", "posts": [{"at": "01:00", "items": [{"subs": [A], "from": "07:00", "to": "09:00"}]}]}
sent.clear()
bot.remind_soon(st, at(25, 6, 5))
check("reminder waits", not texts() and len(st.get("held") or []) == 1 and "О 07:00 вимкнуть" in st["held"][0]["p"]["text"], st.get("held"))

# what the bot did not understand
q = {}
for t in ("Коли буде вода?", "коли буде вода", "Мій телефон 050 123 45 67, подзвоніть", "Чому на Ушакова 25а так?", "Шахед летить", "підчерга 3.2 що це", "@ivan https://x.ua"):
    bot.note_unknown(q, t)
j = " | ".join(q["unkq"])
check("no phones, houses, links, war", not any(x in j for x in ("050", "4567", "25", "ivan", "x.ua", "Шахед")) and "3.2" in j and len(q["unkq"]) == 5, q)
bot.admins = lambda: [1]
sent.clear()
bot.unknown_week(q, at(26, 20, 5))
check("only on Sunday", not sent)
bot.unknown_week(q, at(27, 20, 5))
bot.note_unknown(q, "нове питання")
bot.unknown_week(q, at(27, 20, 9))
check("one message, the frequent first, then erased", len(sent) == 1 and "• Коли буде вода? <b>×2</b>" in texts()[0].split("\n")[3] and q["unkq"] == ["нове питання"], texts(), q)

bot.unsubscribe(st, UID)
check("nothing is kept after unsubscribing", not st["nm"], st["nm"])
print("\n".join(map(str, bad)) or "names, night, unknown: all OK")
sys.exit(1 if bad else 0)
