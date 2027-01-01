"""Bad language in the neighbours' chat (bot.bad_words): swearing → deleted + a note that disappears (the 3rd time in a week —
7 days read-only); calling a person or the admins names → deleted + 24 hours read-only (the 2nd time — 7 days) and a copy to the
owner with «🔇 7 днів» / «⛔ Заблокувати назавжди». No false alarms on ordinary words. Run: python scripts/test_badwords.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bot  # noqa: E402

bad = []
sent = []
bot.api = lambda m, **k: sent.append((m, k)) or {"message_id": 99}
bot.admins = lambda: {999}
bot.topics = lambda: {"light": 8, "talk": 16}
bot.is_admin = lambda c, u: u == 1
bot._chat = lambda: -100
GOOD = ["сукня", "Сукачова", "тебе", "ребята, хто знає коли дадуть", "употреблять", "хлеба", "небо", "себе", "застрахуй", "худий",
        "хутір", "підрахунок", "охорона", "йогурт", "бляха вже третю годину", "ти не знаєш, коли дадуть світло?", "адмін, дякую за бота",
        "ви молодці", "уродженець Херсона, ви знаєте", "Перекопська 146 немає світла", "Лебедєва 5", "Требухова", "Небесної сотні"]
for w in GOOD:
    if bot.MAT.search(w) or (bot.INSULT.search(w) and bot.ADDR.search(w)):
        bad.append(("false alarm", w))
for w in ["бля, знову нема світла", "нахуй такий графік", "пиздець", "заєбали вже", "йобаний графік", "ахуєть", "сука"]:
    if not bot.MAT.search(w):
        bad.append(("missed", w))


def say(uid, text, thread=8, reply=None):
    sent.clear()
    m = {"chat": {"id": -100, "type": "supergroup"}, "from": {"id": uid, "first_name": "Олег"}, "message_id": 500, "message_thread_id": thread, "text": text}
    if reply:
        m["reply_to_message"] = {"message_id": 400, "from": {"id": reply}}
    bot.handle_group(m, st)
    return [m_ for m_, _ in sent], sent[:]


st = {"reports": [], "sb": {}, "grp": {}}
calls, s1 = say(5, "бля, знову нема світла")
if "deleteMessage" not in calls or "restrictChatMember" in calls or not any("без лайки" in k.get("text", "") for m, k in s1):
    bad.append(("swearing: delete + note", calls))
say(5, "пиздець")
calls, _ = say(5, "заєбали")
if "restrictChatMember" not in calls:
    bad.append(("3rd swearing in a week: 7 days", calls))
calls, s4 = say(6, "админ гандон")
owner = [k for m, k in s4 if m == "sendMessage" and k.get("chat_id") == 999]
if "restrictChatMember" not in calls or not owner or "mz:ban:6" not in str(owner[0].get("reply_markup")):
    bad.append(("insult: 24h + owner with buttons", calls))
until = [k["until_date"] for m, k in s4 if m == "restrictChatMember"][0]
calls, s5 = say(7, "ти дебіл", reply=8)
calls, s6 = say(7, "ти дебіл ще раз", reply=8)
u5 = [k["until_date"] for m, k in s5 if m == "restrictChatMember"][0]
u6 = [k["until_date"] for m, k in s6 if m == "restrictChatMember"][0]
if not (u6 - u5 > 5 * 86400 and abs((until - u5)) < 100):
    bad.append(("2nd insult: 7 days instead of 24h", u5, u6))
# 01.01, the owner's choice: a rude word about nobody in the chat stays and nobody is silenced
def raw(text, **rt):
    sent.clear()
    bot.handle_group({"chat": {"id": -100, "type": "supergroup"}, "from": {"id": 20, "first_name": "Олег"}, "message_id": 600, "message_thread_id": 8, "text": text,
                      **({"reply_to_message": rt} if rt else {})}, {"reports": [], "sb": {}, "grp": {}})
    return [m_ for m_, _ in sent]


ROOT = {"message_id": 8, "from": {"id": 77}, "forum_topic_created": {"name": "Світло"}}
PERSON, BOT = {"message_id": 400, "from": {"id": 8}}, {"message_id": 401, "from": {"id": 9, "is_bot": True}}
for text, rt, hit in (("Цікаво, де сидить цей ідіот що вимикає світло?", {}, False), ("Цікаво, де сидить цей ідіот що вимикає світло?", ROOT, False),
                      ("Цікаво, де сидить цей ідіот що вимикає світло?", PERSON, False), ("Сволочи, опять выключили", ROOT, False), ("Ідіоти в обленерго", BOT, False),
                      ("Ви бачили, який ідіот вимикає світло?", ROOT, False), ("дебіл", PERSON, True), ("ти ідіот", ROOT, True), ("ви всі ідіоти", ROOT, True),
                      ("ти ж той ідіот, що пише про світло", PERSON, True), ("адмін клоун", ROOT, True)):
    got = raw(text, **rt)
    if ("restrictChatMember" in got) != hit or ("deleteMessage" in got) != hit:
        bad.append(("who the rude word is about", text, rt, got))
if "deleteMessage" not in raw("бля, який ідіот вимкнув світло", **ROOT) or "restrictChatMember" in raw("бля, який ідіот вимкнув світло", **ROOT):
    bad.append(("swearing is still removed, without silence",))
calls, _ = say(9, "4.3 немає світла")
if "deleteMessage" in calls or "restrictChatMember" in calls:
    bad.append(("ordinary message untouched", calls))
calls, _ = say(1, "бля")             # an admin
if "deleteMessage" in calls:
    bad.append(("admins are not moderated", calls))
# the owner's buttons
sent.clear()
bot.handle_callback(st, {"id": "q", "data": "mz:ban:6", "from": {"id": 999}, "message": {"message_id": 1, "chat": {"id": 999, "type": "private"}}})
if not any(m == "banChatMember" and k.get("user_id") == 6 for m, k in sent):
    bad.append(("owner: ban", [m for m, _ in sent]))
sent.clear()
bot.handle_callback(st, {"id": "q", "data": "mz:ban:6", "from": {"id": 5}, "message": {"message_id": 1, "chat": {"id": 5, "type": "private"}}})
if any(m == "banChatMember" for m, _ in sent):
    bad.append(("only the owner can ban", ))
print("\n".join(map(str, bad)) if bad else "bad words: all OK")
sys.exit(1 if bad else 0)
