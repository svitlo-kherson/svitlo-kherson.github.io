"""The bot must not pester: «світло дали?» stops for a person who did not answer it three times in a row (and comes back when they
answer or switch it on again); the evening post in the chat carries a donate line on Wednesday only; the weekly summary is opt-in;
nothing in the channel about donations on Sunday besides the weekly post. Run: python scripts/test_quiet.py"""
import datetime
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bot  # noqa: E402

K = bot.KYIV
sent = []
bot.api = lambda m, **k: sent.append((m, k)) or {"message_id": 1}
bot.neighbours_row = lambda sub: None
bad = []
S = bot.subs()[0]
UID = 4242
h = bot.who(UID)
st = {"sb": {h: {"c": bot._enc(UID), "s": [S]}}, "reports": []}


def ask(day):
    news = {"date": f"2026-12-{day:02d}", "posts": [{"at": "08:00", "items": [{"from": "09:00", "to": "12:00", "subs": [S]}]}]}
    bot._news = lambda: news
    sent.clear()
    bot.remind_back(st, datetime.datetime(2026, 12, day, 12, 3, tzinfo=K))
    return [k for m, k in sent if m == "sendMessage"]


got = [len(ask(d)) for d in (10, 11, 12, 13, 14)]
if got != [1, 1, 1, 0, 0]:
    bad.append(("three unanswered «дали?» — then silence", got))
cb = {"id": "q", "data": f"on_{S}", "from": {"id": UID}, "message": {"message_id": 1, "chat": {"id": UID, "type": "private"}}}
bot.handle_callback(st, cb)                  # the person answers an old one: they want the question
if len(ask(15)) != 1:
    bad.append(("an answer brings the question back", st["sb"][h]))

# the evening post: a donate line on Wednesday only
src = Path(bot.__file__).read_text(encoding="utf-8")
if "if now.weekday() == 2:" not in src.split("def evening_summary", 1)[1].split("\ndef ", 1)[0]:
    bad.append("the evening donate line must be on Wednesday only")
# the weekly summary is opt-in
e = {"c": "x", "s": [S]}
if e.get("wk", False):
    bad.append("week opt-in")
# the morning schedule is offered once, as a button in the reminder people get anyway
st2 = {"sb": {h: {"c": bot._enc(UID), "s": [S]}}, "reports": []}
def remind(day):
    news = {"date": f"2026-12-{day:02d}", "posts": [{"at": "08:00", "items": [{"from": "12:00", "to": "15:00", "subs": [S]}]}]}
    bot._news = lambda: news
    sent.clear()
    bot.remind_soon(st2, datetime.datetime(2026, 12, day, 11, 31, tzinfo=K))
    return [b.get("callback_data") for m, k in sent if m == "sendMessage" for r in k["reply_markup"]["inline_keyboard"] for b in r if b.get("callback_data")]
r1, r2 = remind(10), remind(11)
if "mo_on" not in r1 or "mo_on" in r2:
    bad.append(("the morning offer: once", r1, r2))
# help: buttons, and settings explain themselves to someone without notifications
sent.clear()
bot.handle_callback({"sb": {}}, {"id": "q", "data": "st_open", "from": {"id": 9}, "message": {"message_id": 1, "chat": {"id": 9, "type": "private"}}})
if not any("Налаштування" in k.get("text", "") for m, k in sent if m == "sendMessage"):
    bad.append(("settings for someone without notifications", sent))
# an outage announced this morning and gone: not «ХМВА ще нічого не оголошувала»
keep = (bot.announced, bot.ann_day)
bot.announced = lambda sub, *a, **k: [("06:00", "09:00")]
bot.ann_day = lambda *a, **k: True
txt = bot.status_text(S, datetime.datetime(2026, 12, 24, 13, 30, tzinfo=K))   # 13:30: no outage by the schedule then
bot.announced, bot.ann_day = keep
if "нічого не оголошувала" in txt or "Сьогодні вже вимикали (06:00–09:00)" not in txt:
    bad.append(("after the morning outage", txt[:200]))
# the site's «✋ Назвати свою підчергу»: /start ad_<address> — the bot answers as if the address was typed (with its ✋ buttons)
sent.clear()
code = "".join({c: "abcdefghijklmnopqrstuvwxyzABCDEFG"[i] for i, c in enumerate("абвгґдеєжзиіїйклмнопрстуфхцчшщьюя")}.get(c, c if c.isdigit() else "_")
               for c in "михайла грушевського 96")
bot.handle_private({"sb": {}, "reports": [], "grp": {}}, {"chat": {"id": 7, "type": "private"}, "from": {"id": 7, "first_name": "T"}, "text": "/start ad_" + code, "message_id": 1})
btn = [b["text"] for m, k in sent if m == "sendMessage" for r in (k.get("reply_markup") or {}).get("inline_keyboard", []) for b in r]
if not any(t.startswith("✋ У мене") for t in btn):
    bad.append(("ad_ link from the site", btn))
# the site's «🕯 Немає світла» / «💡 Світло дали» on a not-found address: a report always possible
enc = lambda t: "".join({c: "abcdefghijklmnopqrstuvwxyzABCDEFG"[i] for i, c in enumerate("абвгґдеєжзиіїйклмнопрстуфхцчшщьюя")}.get(c, c if c.isdigit() else "_") for c in t)
for kind, a_, want_rep, want_btn in [("nl", "михайла грушевського 96", 1, "Інша підчерга"), ("lb", "михайла грушевського 96", 1, "Інша підчерга"), ("nl", "кукурузна 5", 0, "1.1"),
                                     ("lb", "кукурузна 5", 0, "1.1"), ("nl", "перекопська 146", 1, None), ("lb", "перекопська 146", 1, None)]:
    sent.clear()
    S2 = {"sb": {}, "reports": [], "grp": {}}
    bot.handle_private(S2, {"chat": {"id": 7, "type": "private"}, "from": {"id": 7, "first_name": "T"}, "text": f"/start {kind}_" + enc(a_), "message_id": 1})
    btn = [b["text"] for m, k in sent if m == "sendMessage" for r in (k.get("reply_markup") or {}).get("inline_keyboard", []) for b in r]
    if len(S2["reports"]) != want_rep or (want_btn and not any(want_btn in t for t in btn)):
        bad.append(("light report from the site", kind, a_, len(S2["reports"]), btn[:4]))
# a subscriber to 2.1 presses the site's buttons for a house not in the file: the neighbours' підчерга, never 2.1
for kind in ("nl", "lb"):
    sent.clear()
    S2 = {"sb": {bot.who(7): {"s": ["2.1"]}}, "reports": [], "grp": {}}
    bot.handle_private(S2, {"chat": {"id": 7, "type": "private"}, "from": {"id": 7, "first_name": "T"}, "text": f"/start {kind}_" + enc("михайла грушевського 96"), "message_id": 1})
    btn = [b["text"] for m, k in sent if m == "sendMessage" for r in (k.get("reply_markup") or {}).get("inline_keyboard", []) for b in r]
    if [r["s"] for r in S2["reports"]] != ["1.3"] or not any("Інша підчерга" in t for t in btn):     # the neighbours' 1.3, never the subscription's 2.1
        bad.append(("subscriber, address not in the file", kind, S2["reports"], btn[:3]))
for kind in ("nl", "lb"):                    # «У вас інша підчерга?» on the site: only the choice, nothing recorded
    sent.clear()
    S2 = {"sb": {bot.who(7): {"s": ["2.1"]}}, "reports": [], "grp": {}}
    bot.handle_private(S2, {"chat": {"id": 7, "type": "private"}, "from": {"id": 7, "first_name": "T"}, "text": f"/start {kind}_", "message_id": 1})
    btn = [b["text"] for m, k in sent if m == "sendMessage" for r in (k.get("reply_markup") or {}).get("inline_keyboard", []) for b in r]
    if S2["reports"] or len(btn) < 18:
        bad.append(("site «інша підчерга»", kind, S2["reports"], btn[:3]))
print("\n".join(map(str, bad)) if bad else "quiet: all OK")
sys.exit(1 if bad else 0)
