"""Neighbours talk: «Що кажуть сусіди з 6.3» buttons (no light, the light should be back), the chat question
«мають дати світло — у вас є?» with one-tap answers, and the one quiet note about «👋 Знайомства й дружба».
Run: python scripts/test_chatask.py"""
import datetime
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bot  # noqa: E402

K = bot.KYIV
sent = []
bot.api = lambda m, **k: sent.append((m, k)) or {"message_id": 500 + len(sent)}
bot.topics = lambda: {"light": 8, "talk": 16, "meet": 40}
bot._chat = lambda: "@chat"
bot.links = lambda: {"channel": "https://t.me/svitlokherson", "chat": "https://t.me/svitlo_kherson_chat"}
sub_ids = bot.subs()
S = "6.3" if "6.3" in sub_ids else sub_ids[-1]
S2 = "1.2" if "1.2" in sub_ids else sub_ids[0]
bad = []
urls = lambda kb: [b.get("url", "") for row in kb["inline_keyboard"] for b in row]  # noqa: E731

# 1. «no light» answers invite into the «Світло» topic; in the chat itself they do not
t, kb = bot.after_report(S, True, {"reports": []})
if "https://t.me/svitlo_kherson_chat/8" not in urls(kb) or not any(f"сусіди з {S}" in b.get("text", "") for r in kb["inline_keyboard"] for b in r):
    bad.append(("after_report invite", kb))
t, kb = bot.after_report(S, True, {"reports": []}, invite=False)
if "https://t.me/svitlo_kherson_chat/8" in urls(kb):
    bad.append(("invite in the chat", kb))
t, kb = bot.after_report(S, False, {"reports": []})
if "https://t.me/svitlo_kherson_chat/8" in urls(kb):
    bad.append(("invite when the light is back", kb))

# 3. the chat question when an announced outage ends
day = "2026-12-24"
news = {"date": day, "posts": [{"at": "20:00", "items": [{"from": "12:00", "to": "15:00", "subs": [S, S2]},
                                                         {"from": "15:00", "to": "18:00", "subs": [S2]}]}]}
bot._news = lambda: news
st = {"reports": [], "sb": {}}
sent.clear()
bot.chat_back_ask(st, datetime.datetime(2026, 12, 24, 14, 55, tzinfo=K))
if sent:
    bad.append(("asked too early", sent))
bot.chat_back_ask(st, datetime.datetime(2026, 12, 24, 15, 3, tzinfo=K))
msgs = [k for m, k in sent if m == "sendMessage"]
if len(msgs) != 1 or msgs[0].get("message_thread_id") != 8 or not msgs[0].get("disable_notification"):
    bad.append(("chat question", msgs))
else:
    txt = msgs[0]["text"]
    cbs = [b["callback_data"] for r in msgs[0]["reply_markup"]["inline_keyboard"] for b in r]
    if "15:00" not in txt or S not in txt or S2 in txt or cbs != [f"cv1_{S}", f"cv0_{S}"]:
        bad.append(("only the підчерга whose outage ended (not the one that goes on)", txt, cbs))
bot.chat_back_ask(st, datetime.datetime(2026, 12, 24, 15, 6, tzinfo=K))
if len([1 for m, k in sent if m == "sendMessage"]) != 1:
    bad.append(("asked twice", sent))
mid = st["cv"]["mid"]

# votes: a pop-up, the post shows counts, one answer per person, reports go to the site
sent.clear()
cb = lambda uid, data, m=mid: {"id": "x", "data": data, "from": {"id": uid}, "message": {"message_id": m, "chat": {"id": -100, "type": "supergroup"}}}  # noqa: E731
bot.handle_callback(st, cb(11, f"cv1_{S}"))
bot.handle_callback(st, cb(12, f"cv1_{S}"))
bot.handle_callback(st, cb(13, f"cv0_{S}"))
bot.handle_callback(st, cb(13, f"cv0_{S}"))           # the same tap again: no new edit
if any(m == "sendMessage" for m, k in sent):
    bad.append(("vote wrote a message into the chat", sent))
pops = [k.get("text", "") for m, k in sent if m == "answerCallbackQuery"]
edits = [k["text"] for m, k in sent if m == "editMessageText"]
if len(pops) != 4 or "світло є" not in pops[0] or len(edits) != 3 or f"{S} — 💡 світло є" not in edits[-1]:
    bad.append(("votes", pops, edits[-1:] if edits else edits))
if sum(1 for r in st["reports"] if r["s"] == S) != 3 or sum(1 for r in st["reports"] if r["off"]) != 1:
    bad.append(("reports", st["reports"]))
sent.clear()
bot.handle_callback(st, cb(14, f"cv1_{S}", m=mid - 1))
if [k.get("text") for m, k in sent if m == "answerCallbackQuery"] != ["Це питання вже неактуальне 🙂"] or any(m == "editMessageText" for m, k in sent):
    bad.append(("old question", sent))

# not pushy: once a day — a second outage ending the same day gets no second question; nothing at night
news["posts"][0]["items"].append({"from": "17:00", "to": "20:00", "subs": [S]})
sent.clear()
bot.chat_back_ask(st, datetime.datetime(2026, 12, 24, 20, 2, tzinfo=K))
if any(m == "sendMessage" for m, k in sent):
    bad.append(("a second question the same day", [m for m, k in sent]))
# not pushy: a 3rd question the same day is not asked, nor one sooner than 4 hours after the previous
st_g = {"reports": [], "sb": {}, "cv": {"t0": int(datetime.datetime(2026, 12, 24, 11, 3, tzinfo=K).timestamp()), "mid": 1, "gone": 1},
        "cv_asked": ["2026-12-24|11:00"]}
news["posts"][0]["items"].append({"from": "10:00", "to": "13:00", "subs": [S2]})
sent.clear()
bot.chat_back_ask(st_g, datetime.datetime(2026, 12, 24, 13, 3, tzinfo=K))
if any(m == "sendMessage" for m, k in sent):
    bad.append(("asked 2 hours after the previous", sent))
news["posts"][0]["items"].append({"from": "18:00", "to": "20:30", "subs": [S2]})
sent.clear()
bot.chat_back_ask(st, datetime.datetime(2026, 12, 24, 20, 32, tzinfo=K))
if any(m == "sendMessage" for m, k in sent):
    bad.append(("3rd question a day", sent))
news["posts"][0]["items"].append({"from": "18:00", "to": "21:00", "subs": [S]})
sent.clear()
bot.chat_back_ask({"reports": [], "sb": {}}, datetime.datetime(2026, 12, 24, 21, 3, tzinfo=K))
if any(m == "sendMessage" for m, k in sent):
    bad.append(("asked late in the evening", sent))
sent.clear()
bot.chat_back_ask(st, datetime.datetime(2026, 12, 24, 23, 30, tzinfo=K))
if not (st.get("cv") or {}).get("gone") or any(m == "sendMessage" for m, k in sent):
    bad.append(("old question removed (after 3 hours)", sent, st.get("cv")))

# remind_back (private) carries the neighbours' button too
st = {"sb": {bot.who(77): {"c": bot._enc(77), "s": [S]}}, "reports": []}
news = {"date": day, "posts": [{"at": "20:00", "items": [{"from": "12:00", "to": "15:00", "subs": [S]}]}]}
sent.clear()
bot.remind_back(st, datetime.datetime(2026, 12, 24, 15, 2, tzinfo=K))
m = [k for mm, k in sent if mm == "sendMessage"]
if not m or "https://t.me/svitlo_kherson_chat/8" not in urls(m[0]["reply_markup"]):
    bad.append(("remind_back invite", m))
news["posts"][0]["items"].append({"from": "16:00", "to": "18:00", "subs": [S]})
sent.clear()
bot.remind_back(st, datetime.datetime(2026, 12, 24, 18, 2, tzinfo=K))
if any(mm == "sendMessage" for mm, k in sent):
    bad.append(("remind_back twice a day", sent))

# «👋 Знайомства й дружба»: one quiet note, by day only
st = {}
sent.clear()
bot.meet_hello(st, datetime.datetime(2026, 12, 24, 8, 0, tzinfo=K))
bot.meet_hello(st, datetime.datetime(2026, 12, 24, 11, 0, tzinfo=K))
bot.meet_hello(st, datetime.datetime(2026, 12, 24, 12, 0, tzinfo=K))
m = [k for mm, k in sent if mm == "sendMessage"]
if len(m) != 1 or not m[0].get("disable_notification") or "https://t.me/svitlo_kherson_chat/40" not in urls(m[0]["reply_markup"]):
    bad.append(("meet hello", m))
cs = (Path(__file__).resolve().parent / "chat_setup.py").read_text(encoding="utf-8")
if '("meet", "👋 Знайомства й дружба"' not in cs or "18+" not in cs or "шахраї" not in cs:
    bad.append(("meet topic in chat_setup",))

# the bot was busy and the tap is too old to answer: the reply still comes (it used to be lost)
def api_late(m, **k):
    if m == "answerCallbackQuery":
        raise RuntimeError("HTTP 400: Bad Request: query is too old and response timeout expired")
    sent.append((m, k))
    return {"message_id": 700 + len(sent)}
old_api, bot.api = bot.api, api_late
sent.clear()
bot.handle_callback({"reports": [], "sb": {}}, {"id": "y", "data": f"off_{S}", "from": {"id": 55},
                                                "message": {"message_id": 3, "chat": {"id": 55, "type": "private"}}})
if not any(m == "sendMessage" for m, k in sent):
    bad.append(("late tap lost the reply", sent))
# a network hiccup while editing a pinned summary: no new pinned message
def api_net(m, **k):
    if m == "editMessageText":
        raise RuntimeError("<urlopen error [Errno 104] Connection reset by peer>")
    sent.append((m, k))
    return {"message_id": 800 + len(sent)}
bot.api = api_net
day = datetime.datetime(2026, 12, 24, 12, 0, tzinfo=K)
stb = {"reports": [], "sb": {}, "grp": {}, "lb": {"d": "2026-12-24", "mid": 5, "h": "x"},
       "tb": {"util": {"d": "2026-12-24", "mid": 6, "h": "x"}, "warm": {"d": "2026-12-24", "mid": 7, "h": "x"}}, "ub_dirty": 1}
bot.topics = lambda: {"light": 8, "util": 30, "warm": 32}
sent.clear()
bot.light_board(stb, day)
bot.topic_boards(stb, day)
if any(m in ("sendMessage", "pinChatMessage", "deleteMessage") for m, k in sent):
    bad.append(("reposted on a network error", [m for m, k in sent]))
bot.api = old_api
print("chatask: all OK" if not bad else "chatask: FAIL\n  " + "\n  ".join(map(str, bad)))
sys.exit(1 if bad else 0)
