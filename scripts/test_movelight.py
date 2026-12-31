"""30.12.2026: a report about the light written in General is moved to «💡 Світло», counted once and answered there; talk stays.
Made-up phrases in the shape of real ones. Run: python scripts/test_movelight.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bot  # noqa: E402

TP = {"light": 8, "general": 6, "market": 10, "masters": 20, "util": 30, "move_ads": True}
bot.topics = lambda: TP
bot.is_admin = lambda c, u: u == 999
bot.admins = lambda: {999}
bot.AB_NOW.clear()
sent, broken = [], set()


def api(m, **k):
    if m in broken:
        raise RuntimeError("no")
    sent.append((m, k))
    return {"message_id": 700 + len(sent)}


bot.api = api


def say(st, text, uid=5, mid=50, **k):
    sent.clear()
    bot.handle_group({"chat": {"id": -100, "type": "supergroup"}, "from": {"id": uid, "first_name": "Оля"}, "message_id": mid, "text": text, **k}, st)
    return sent[:]


new = lambda: {"reports": [], "grp": {}, "sb": {}}  # noqa: E731
moved = lambda out: [k["message_thread_id"] for m, k in out if m == "forwardMessage"] == [8]  # noqa: E731
MOVE = ["5.2 немає світла", "6.2 є", "4.3 де світло?", "2.1", "4.3 +", "1.1 немає світла з 10 ранку", "Кулика 114", "Кулика 114 немає світла", "Кулика 114, немає", "Кулика 114 яка черга?",
        "Де є світло", "Є у когось світло в місті?", "3.1 вимкнули не за графіком", "Немає світла"]
STAY = ["На Таврійському світло не вимикають уже тиждень, а в інших районах по вісім годин сидимо без нього", "Доброго вечора, сусіди!", "Весь город без света", "Чому так???",
        "Графік нормальний, жити можна", "4.2 завів генератор...", "Два рази на день відключають, а ми що, гірші за інших?", "Є", "Підчерга 3.3 невірна, тиждень працює за графіком черги 4",
        "Кулика 114 немає води", "Дякую за світло в душі",
        "З суботи на 2 Таврійському відключили перший раз сьогодні ввечері на 45 хвилин"]
for t in MOVE:
    st = new()
    assert moved(say(st, t)) and [k["message_id"] for m, k in sent if m == "deleteMessage"] == [50], t
    assert len(st["reports"]) <= 1 and all(k.get("message_thread_id") == 8 for m, k in sent if m == "sendMessage" and "tg://user" not in k["text"]), (t, sent)
for t in STAY:
    assert not moved(say(new(), t)) and not any(m == "deleteMessage" for m, _ in sent), t

# one report, answered in the topic; the person is told where it went, once an hour, and the note goes away
st = new()
out = say(st, "5.2 немає світла")
assert [(x["s"], x["off"]) for x in st["reports"]] == [("5.2", True)]
answers = [k for m, k in out if m == "sendMessage" and k.get("message_thread_id") == 8]
notes = [k for m, k in out if m == "sendMessage" and "tg://user?id=5" in k["text"]]
fw = str(701 + [m for m, _ in out].index("forwardMessage"))
assert len(answers) == 1 and str(answers[0]["reply_parameters"]["message_id"]) == fw and len(notes) == 1 and "message_thread_id" not in notes[0], out
assert notes[0]["reply_markup"]["inline_keyboard"][0][0]["url"].endswith("/8/" + fw) and len(st["tmp_del"]) == 1
out = say(st, "3.1 немає світла", mid=51)
assert moved(out) and not any("tg://user" in k.get("text", "") for m, k in out)

st = new()
say(st, "Пол страны без света,10 городов отключили.")
assert not st["reports"]

# answers inside a talk and other topics are not touched; a failed forward is answered in place and not lost
assert not moved(say(new(), "5.2 немає", reply_to_message={"message_id": 40, "from": {"id": 7}}))
assert not moved(say(new(), "5.2 немає", message_thread_id=8, is_topic_message=True))
broken.add("forwardMessage")
st = new()
assert not any(m == "deleteMessage" for m, _ in say(st, "5.2 немає світла")) and len(st["reports"]) == 1
broken.clear()

# a moved message is still its author's: moderation in reply to it works, an answer to it is a talk between neighbours
st = new()
say(st, "5.2 немає світла")
src = {"message_id": int(fw), "from": {"id": 1, "is_bot": True, "first_name": "Bot"}, "text": "5.2 немає світла", "forward_origin": {"type": "user", "sender_user": {"id": 5, "first_name": "Оля"}}}
bot.admin_cmds._may = lambda chat, msg, right: msg["from"]["id"] == 999
out = say(st, "/mute 2", uid=999, mid=60, message_thread_id=8, is_topic_message=True, reply_to_message=src)
assert [k["user_id"] for m, k in out if m == "restrictChatMember"] == [5], out
assert bot.unmoved(st, dict(src, message_id=1))["from"]["is_bot"]

# 31.12: «закріпив повідомлення» after the bot's own pin goes; a person's message with the next number stays
bot.chat_setup.service = lambda name, mid: mid == 801
st = {}
bot.hide_pinned(st, -100, 800)
sent.clear(); bot.tmp_cleanup(st); assert not sent and len(st["svc"]) == 3
st["svc"] = [[c, m, 0] for c, m, _ in st["svc"]]
bot.tmp_cleanup(st)
assert [k["message_id"] for m, k in sent if m == "deleteMessage"] == [801] and "svc" not in st
print("move light: all OK")
