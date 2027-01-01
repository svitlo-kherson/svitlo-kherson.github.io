"""👥 Houses missing from the file: neighbours press «✋ У мене 6.2»; after 3 different people (and few saying otherwise) the bot answers
everyone from that house with it; the codes stored for a house can not be linked to anything else; the site gets the result.
Also «🌙 Завтра» from 20:00. Run: python scripts/test_houses.py"""
import datetime
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bot  # noqa: E402

sent = []
bot.api = lambda m, **k: sent.append((m, k)) or {"message_id": 1, "ok": True}
bot.admins = lambda: set()
bad = []
st = {"reports": []}
ADDR = "Бериславське шосе 2Б"


def ask(uid, text=ADDR):
    sent.clear()
    r = bot.addr_answer(uid, text, st)
    return r, [k for m, k in sent if m == "sendMessage"]


def press(uid, data):
    sent.clear()
    bot.handle_callback(st, {"id": "1", "data": data, "message": {"chat": {"id": uid}}, "from": {"id": uid}})
    return [re.sub(r"<[^>]+>", "", k.get("text", "")) for m, k in sent if m == "sendMessage"]


r, out = ask(101)
btns = [b.get("callback_data") for row in out[-1]["reply_markup"]["inline_keyboard"] for b in row]
if r != "nf" or "hv_3.1" not in btns or "hv_6.2" not in btns:
    bad.append(("house not in the file: «✋ У мене …» buttons", r, btns))
if "Знаєте свою підчергу" not in out[-1]["text"]:
    bad.append("the answer asks who knows their підчерга")

press(101, "hv_6.2")
for uid in (102,):
    ask(uid)
    press(uid, "hv_6.2")
r, out = ask(105)
if r != "nf":
    bad.append("two people are not enough")
ask(103)
t = press(103, "hv_6.2")
if not t or "відповідатиме" not in t[0]:
    bad.append(("the third: «тепер бот відповідатиме»", t))
r, out = ask(104)
if not isinstance(r, dict) or r.get("sub") != "6.2" or "підказали сусіди" not in out[-1]["text"]:
    bad.append(("after 3 people: answered with 6.2", r, out[-1]["text"][:200] if out else None))

# one person can not vote twice; a later vote replaces the earlier one
ask(101)
press(101, "hv_6.2")
import addr  # noqa: E402
k = bot.house_key(addr.street_only("Бериславське"), "2Б")
if sum(len(v) for v in st["hv"][k].values()) != 3:
    bad.append(("one vote per person", st["hv"][k]))
# disagreement: if many say otherwise, no answer from neighbours
for uid in (201, 202):
    ask(uid)
    press(uid, "hv_3.1")
if bot.house_hint(st, k):
    bad.append(("3 vs 2: not sure any more", st["hv"][k]))

# privacy: the codes stored for a house are not the person's usual code (bot.json is public)
allcodes = {c for v in st["hv"].values() for lst in v.values() for c in lst} | set(st.get("hsp", {}))
if allcodes & {bot.who(u) for u in (101, 102, 103, 104, 105, 201, 202)}:
    bad.append("house votes must not use the person's usual code")

# a press without having asked about a house
t = press(999, "hv_6.2")
if not t or "ще раз" not in t[0]:
    bad.append("a vote without an address: ask to write it again")

# the site gets confirmed houses
st2 = {"hv": {"x|1": {"6.2": ["a", "b", "c"]}, "y|2": {"1.1": ["a"]}}}
if {k_: bot.house_hint(st2, k_) for k_ in st2["hv"]} != {"x|1": ("6.2", 3), "y|2": None}:
    bad.append("house_hint")
src = (Path(__file__).resolve().parent.parent / "index.html").read_text(encoding="utf-8")
if "REP.houses" not in src or "houseKey" not in src:
    bad.append("the site reads the neighbours' houses")

# 🌙 tomorrow, from 20:00
at = lambda h: datetime.datetime(2026, 12, 21, h, 30, tzinfo=bot.KYIV)  # noqa: E731
bot._queues = lambda: [{"q": 6, "times": [["06:00", "09:00"], ["21:00", "00:00"]]}]
bot.announced = lambda s, key="posts": []
if bot.evening_line("6.2", at(19)):
    bad.append("before 20:00 no evening line")
ev = bot.evening_line("6.2", at(21))
if "Завтра" not in ev or "21:00–24:00" not in ev:
    bad.append(("evening: tomorrow by the schedule", ev))
bot.announced = lambda s, key="posts": [("07:00", "10:00")] if key == "next" else []
if "ХМВА оголосила" not in bot.evening_line("6.2", at(21)) or "07:00–10:00" not in bot.evening_line("6.2", at(21)):
    bad.append("evening: tomorrow's announcement first")
if "Завтра" not in bot.status_parts("6.2", at(21))[0]:
    bad.append("the evening line is in the short answer, not folded away")

# the owner's week, Sunday from 20:00, once
bot.admins = lambda: {999}
sun = datetime.datetime(2026, 12, 27, 20, 15, tzinfo=bot.KYIV)
st3 = {"wk": {"w": sun.strftime("%G-W%V"), "ans": 40, "nf": 3, "don": 2}, "sb": {"a": {}}, "members": {"chat": 270, "channel": 90}}
for u in (1, 2, 2, 3):
    bot.seen_person(st3, u, sun)
sent.clear()
bot.weekly_owner(st3, datetime.datetime(2026, 12, 27, 19, 0, tzinfo=bot.KYIV))
if sent:
    bad.append("owner's week: not before 20:00")
bot.weekly_owner(st3, sun)
txt = " ".join(re.sub(r"<[^>]+>", "", k.get("text", "")) for m, k in sent if k.get("chat_id") == 999)
for want in ("Людей писали боту: 3", "Відповідей за адресою: 40", "Подякувати»: 2", "Адрес не знайшов: 3", "Збоїв не було"):
    if want not in txt:
        bad.append(("owner's week", want, txt[:300]))
sent.clear()
bot.weekly_owner(st3, sun + datetime.timedelta(hours=1))
if sent:
    bad.append("owner's week: once")
if any(bot.who(u) in st3["wku"]["h"] for u in (1, 2, 3)):
    bad.append("people of the week: only codes that change every week")

# a house missing from the file: the bot names the підчерга of the neighbours on the same side, like the site («Кольцова 51»)
import addr as _a  # noqa: E402
hs = _a.street_only("Кольцова")
if any(r["street"].startswith("Сторчеуса") for r in hs):
    g = bot.neighbour_guess(hs, "53")
    if not g or g[0] != "2.1" or "49" not in g[1] or "55" not in g[1]:
        bad.append(("neighbours of Кольцова 53", g))
    # 01.01.2027: 51 was in the December files, always apart from 49 and 55, and the file dropped it: no guess by the neighbours
    if bot.neighbour_guess(hs, "51") or bot.neighbour_guess(_a.street_only("Космічна"), "45"):
        bad.append("Кольцова 51, Космічна 45: no guess")
    _, o51 = ask(909, "Кольцова 51")
    if "вгадувати не буду" not in o51[-1]["text"] or "айімовірніше" in o51[-1]["text"] or "48-06-20" not in o51[-1]["text"]:
        bad.append(("the answer for Кольцова 51", o51[-1]["text"]))
page = (Path(__file__).resolve().parent.parent / "index.html").read_text(encoding="utf-8")
if json.loads(re.search(r"const WAS_APART=(\{.*?\});", page).group(1)) != bot.WAS_APART:
    bad.append("WAS_APART: the site and the bot have different lists")
hs = _a.street_only("Перекопська")
if hs and bot.neighbour_guess(hs, "999"):
    bad.append("no neighbours of Перекопська 999 — no guess")
# a Russian spelling gives the same choice of places as the Ukrainian one («молодежная 3» = «молодіжна 3»)
if _a.options("молодіжна 3") and _a.options("молодежная 3") != _a.options("молодіжна 3"):
    bad.append(("молодежная 3 vs молодіжна 3", _a.options("молодежная 3")))

if bad:
    for b in bad:
        print("FAIL", b)
    sys.exit(1)
print("OK: сусіди підказують підчергу будинку, якого немає у файлі (3 людини), «🌙 Завтра» з 20:00")
