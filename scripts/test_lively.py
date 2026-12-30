"""«Спасибі сусідові», the weekly question and «Порада тижня». Run: python scripts/test_lively.py"""
import datetime
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bot  # noqa: E402
import lively  # noqa: E402

sent, bad = [], []
bot.api = lambda m, **k: sent.append((m, k)) or {"message_id": 500 + len(sent)}
bot.is_admin = lambda c, u: u == 1
bot.admins = lambda: {1}
bot._chat = lambda: "@chat"
bot.channel_name = lambda: "chan"
bot.links = lambda: {"chat": "https://t.me/chat", "channel": "https://t.me/chan"}


def ok(what, cond):
    if not cond:
        bad.append((what, sent[-3:]))


at = lambda d, h=18, m=5: datetime.datetime(2027, 1, d, h, m, tzinfo=bot.KYIV)  # noqa: E731
posts = lambda: [k for m, k in sent if m == "sendMessage"]  # noqa: E731

st = {}
for d in range(1, 32):
    for h in (17, 18, 19):
        for m in (0, 30):
            lively.weekly_talk(st, at(d, h, m))
ok("Tuesdays and Fridays once, not on 1 January", [k["text"] for k in posts()] ==
   [lively.QUESTIONS[0], lively.THANKS, lively.QUESTIONS[1], lively.THANKS, lively.QUESTIONS[2], lively.THANKS, lively.QUESTIONS[3], lively.THANKS])
ok("silent, in General", all(k["disable_notification"] and "message_thread_id" not in k for k in posts()))
sent.clear()
bot.AB_NOW["why"] = "neigh"
lively.weekly_talk({}, at(5))
bot.AB_NOW.clear()
lively.weekly_talk({"auto_off": 1}, at(5))
ok("not in an accident, not with /auto off", not sent)

tip = {"message_id": 77, "from": {"id": 5}, "text": "Термос із чаєм звечора — і зранку тепло. Мій номер 050 123 45 67, @olena"}
cmd = lambda uid=1, src=tip, **k: {"chat": {"id": -100, "type": "supergroup"}, "message_id": 80, "from": {"id": uid}, "text": "/porada", "reply_to_message": src, **k}  # noqa: E731
cb = lambda data, uid, chat=-100: {"id": "q", "from": {"id": uid}, "data": data, "message": {"chat": {"id": chat}, "message_id": 1}}  # noqa: E731

st = {}
bot.handle_group(cmd(uid=9), st)
ok("a neighbour's /porada asks nobody", "tip" not in st and not any("reply_markup" in k for k in posts()))
sent.clear()
bot.handle_group(cmd(), st)
ok("the author is asked", any(k["text"] == lively.ASK and k["reply_parameters"]["message_id"] == 77 for k in posts()) and sent[0][0] == "deleteMessage")
ok("no phone or name kept", "050" not in st["tip"]["77"]["t"] and "@" not in st["tip"]["77"]["t"])
ok("kept encrypted", "tip" not in bot.seal(st))
sent.clear()
bot.handle_callback(st, cb("pr_y:77", 6))
ok("only the author answers", st["tip"]["77"]["s"] == "ask" and not posts())
bot.handle_callback(st, cb("pr_p:77", 1, 1))
ok("no post before the author's yes", not any(k.get("chat_id") == "@chan" for k in posts()))
bot.handle_callback(st, cb("pr_y:77", 5))
ok("the owner sees it, the channel does not", any(k["chat_id"] == 1 and "Термос" in k["text"] for k in posts()) and not any(k["chat_id"] == "@chan" for k in posts()))
bot.handle_callback(st, cb("pr_p:77", 5, 5))
ok("only the owner publishes", not any(k["chat_id"] == "@chan" for k in posts()))
for _ in range(2):
    bot.handle_callback(st, cb("pr_p:77", 1, 1))
ok("published once", sum(k["chat_id"] == "@chan" for k in posts()) == 1 and not st["tip"])

for src in ({"message_id": 78, "from": {"id": 5}, "text": "Прилетіло на Шуменський, ховайтеся"}, {"message_id": 79, "from": {"id": 5}, "text": "ок"},
            {"message_id": 81, "from": {"id": 6, "is_bot": True}, "text": "Довга порада від бота, не людини"}):
    st = {}
    bot.handle_group(cmd(src=src), st)
    ok("not asked", not st.get("tip"))
st = {}
bot.handle_group(cmd(uid=1087968824, sender_chat={"id": -100}), st)
ok("an anonymous admin may too", st.get("tip"))
bot.handle_callback(st, cb("pr_n:77", 5))
ok("«Ні» forgets the tip", not st["tip"])
bot.handle_group(cmd(), st)
lively.drop_old(st, st["tip"]["77"]["at"] + 4 * 86400)
ok("unanswered: forgotten", not st["tip"])
ok("texts pass the chat's own safety filter", not any(bot.war_kind({"text": t}, {}) for t in lively.QUESTIONS + [lively.THANKS]))
# the invitation: once, only to those not in the channel, by day, not in an accident; a refused one waits, a blocked one is removed
import tempfile  # noqa: E402
bot.STATE = Path(tempfile.mkdtemp()) / "bot.json"
got, limit = [], [0]


def api(m, **k):
    u = k.get("user_id") or k.get("chat_id")
    if m == "getChatMember":
        if u == 3:
            raise RuntimeError("HTTP 400: Bad Request: PARTICIPANT_ID_INVALID")
        return {"status": "member" if u == 1 else "left"}
    if u == 4:
        raise RuntimeError("HTTP 403: Forbidden: bot was blocked by the user")
    if u == 5 and not limit[0]:
        limit[0] = 1
        raise RuntimeError("HTTP 429: Too Many Requests")
    got.append((u, k["disable_notification"]))
    return {"message_id": 1}


bot.api = api
st = {"sb": {f"h{i}": {"c": bot._enc(i)} for i in range(1, 7)}}
on = lambda h, d=30: datetime.datetime(2026, 12, d, h, 5, tzinfo=bot.KYIV)  # noqa: E731
for t in (on(9), on(20), datetime.datetime(2027, 1, 2, 12, 0, tzinfo=bot.KYIV)):
    lively.invite(st, t)
bot.AB_NOW["why"] = "official"
lively.invite(st, on(12))
bot.AB_NOW.clear()
ok("invite: not now", not got)
for _ in range(4):
    lively.invite(st, on(12))
ok("invite: once, the right people", got == [(2, True), (3, True), (5, True), (6, True)] and "h4" not in st["sb"] and st["invc"] == {"sent": 4, "in": 1, "no": 1})
print("lively: all OK" if not bad else "lively: FAIL\n  " + "\n  ".join(map(str, bad)))
sys.exit(1 if bad else 0)
