"""Admin commands: /del /mute /unmute /ban in the chat, /stan /edit /undo /chat and the second look at risky posts in private.
Run: python scripts/test_admin.py"""
import datetime
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import admin_cmds  # noqa: E402
import bot  # noqa: E402
import fb  # noqa: E402

OWN, MOD, WEAK, ANN = 999, 1, 2, 5
sent, bad, fail = [], [], {}
PERM = {"can_send_messages": True, "can_send_photos": True, "can_send_videos": False, "can_invite_users": True, "can_pin_messages": False}
ADMINS = [{"user": {"id": OWN}, "status": "creator"}, {"user": {"id": MOD}, "status": "administrator", "can_delete_messages": True, "can_restrict_members": True},
          {"user": {"id": WEAK}, "status": "administrator", "can_pin_messages": True}]
mid = [100]


def api(m, **k):
    sent.append((m, k))
    if m in fail:
        raise RuntimeError(fail[m])
    if m == "getChatAdministrators":
        return ADMINS
    if m == "getChat":
        return {"permissions": dict(PERM)}
    if m == "getChatMember":
        return {r: True for r in ("can_post_messages", "can_edit_messages", "can_delete_messages", "can_restrict_members", "can_pin_messages", "can_manage_topics")}
    mid[0] += 1
    return {"message_id": mid[0]}


tmp = Path(tempfile.mkdtemp())
bot.api, bot.admins, bot._chat, bot.channel_name = api, lambda: {OWN}, lambda: "@chat", lambda: "kanal"
bot.OWNER, bot.ALERT, bot.TOKEN = tmp / "owner.json", tmp / "alert.json", "123456789012:abc"
bot.topics = lambda: {"news": 18, "light": 8}
bot.vb = lambda *a, **k: False
bot.MISS_LOG = tmp / "miss.log"


def ok(name, cond):
    if not cond:
        bad.append((name, [(m, {a: str(b)[:90] for a, b in k.items()}) for m, k in sent][-6:]))


def did(m, **want):
    return [k for x, k in sent if x == m and all(k.get(a) == b for a, b in want.items())]


def chat(text, uid=MOD, reply=None, **k):
    sent.clear()
    bot._admins.clear()
    r = {"message_id": 70, "from": {"id": ANN, "first_name": "Ганна"}, "text": "купіть <тут>"} if reply is None else reply
    bot.handle_group({"chat": {"id": -100, "type": "supergroup"}, "message_id": 80, "message_thread_id": 8, "from": {"id": uid, "first_name": "М"}, "text": text,
                      **({"reply_to_message": r} if r else {}), **k}, st)


def say(text="", uid=OWN, **k):
    sent.clear()
    bot.handle_private(st, {"chat": {"id": uid, "type": "private"}, "message_id": 5, "from": {"id": uid, "first_name": "В"}, **({"text": text} if text else {}), **k})


def tap(data, uid=OWN):
    sent.clear()
    bot.handle_callback(st, {"id": "q", "data": data, "from": {"id": uid}, "message": {"message_id": 1, "chat": {"id": uid, "type": "private"}}})


def button(i=0):
    return [k["reply_markup"]["inline_keyboard"][0][i]["callback_data"] for m, k in sent if "reply_markup" in k and "inline_keyboard" in k["reply_markup"]][-1]


def text():
    return "\n".join(k.get("text", "") for m, k in sent if m == "sendMessage")


st = bot.CUR_ST = {"reports": [], "sb": {}, "grp": {}}

# ---- the chat
chat("/del")
ok("/del removes both", did("deleteMessage", message_id=70) and did("deleteMessage", message_id=80))
ok("/del: nothing said in the chat, names escaped", all(k["chat_id"] == OWN for k in did("sendMessage")) and "&lt;тут&gt;" in text())
for t, h in (("/mute", 24), ("/mute 3", 3), ("/mute 7d", 168), ("/mute 7д", 168), ("/mute 999d", 720), ("/mute@svitlokherson_bot 2", 2)):
    chat(t)
    r = did("restrictChatMember", user_id=ANN)
    ok(t, r and abs(r[0]["until_date"] - datetime.datetime.now().timestamp() - h * 3600) < 5)
tap(button())
ok("mute: the owner's undo", did("restrictChatMember", user_id=ANN)[0]["permissions"] == PERM)
chat("/unmute")
ok("/unmute gives the chat's permissions", did("restrictChatMember", user_id=ANN)[0]["permissions"] == PERM)
chat("/ban")
ok("/ban", did("banChatMember", user_id=ANN) and did("deleteMessage", message_id=70))
b = button()
tap(b, uid=ANN)
ok("undo is the owner's only", not did("unbanChatMember"))
tap(b)
ok("unban", did("unbanChatMember", user_id=ANN, only_if_banned=True))
for uid in (ANN, WEAK):
    for c in ("/del", "/ban", "/mute"):
        chat(c, uid=uid)
        ok(f"{c} from {uid}: no rights", not did("banChatMember") and not did("restrictChatMember") and not did("deleteMessage", message_id=70))
chat("/ban@other_bot")
ok("another bot's command", not did("banChatMember") and not did("deleteMessage"))
for r in (False, {"message_id": 8, "from": {"id": OWN}, "forum_topic_created": {"name": "x"}}, {"message_id": 8, "from": {"id": ANN}}):
    chat("/del", reply=r)
    ok("a topic is never deleted", [k["message_id"] for k in did("deleteMessage")] == [80])
for r in ({"message_id": 70, "from": {"id": WEAK}}, {"message_id": 70, "from": {"id": 7, "is_bot": True}}, {"message_id": 70, "from": {"id": 7}, "sender_chat": {"id": -5}}):
    chat("/ban", reply=r)
    ok("admins, bots and channels stay", not did("banChatMember"))
anon = {"uid": 1087968824, "sender_chat": {"id": -100}}
chat("/ban", **anon)
ok("anonymous, but no admin is anonymous", not did("banChatMember"))
ADMINS[0]["is_anonymous"] = True
chat("/ban", **anon)
ok("the anonymous owner", did("banChatMember"))
ADMINS[2]["is_anonymous"] = True
chat("/ban", **anon)
ok("an anonymous admin without the right may be the sender", not did("banChatMember"))

# ---- Telegram did not give the list of admins: they are still admins
bot._admins.clear()
bot.is_admin(-100, MOD)
bot._admins[-100] = (0, bot._admins[-100][1])
fail["getChatAdministrators"] = "timed out"
ok("the old list is kept", bot.is_admin(-100, MOD) and not bot.is_admin(-100, ANN))
bot._admins.clear()
ok("no list yet: the owner", bot.is_admin(-100, OWN) and not bot.is_admin(-100, ANN))
fail.clear()

# ---- posts
say("/post Завтра весь день тихо")
ok("an ordinary post goes at once", did("sendMessage", chat_id="@kanal") and len(st["own"]) == 1)
post, copy = st["own"][0]["m"], st["cfw"][-1][2]
say("/edit Завтра <увесь> день тихо")
e = did("editMessageText", chat_id="@kanal", message_id=post)
ok("/edit", e and e[0]["text"] == "Завтра &lt;увесь&gt; день тихо" and e[0]["reply_markup"]["inline_keyboard"])
ok("/edit: the chat copy is replaced", did("forwardMessage", message_id=post, message_thread_id=18) and did("deleteMessage", message_id=copy))
say("/undo")
ok("/undo: the own post and its copy", did("deleteMessage", chat_id="@kanal", message_id=post) and did("deleteMessage", chat_id="@svitlo_kherson_chat") and post not in st["posts"] and not st["own"])
st["posts"] = [55]
say("/undo")
ok("/undo asks about an automatic post", not did("deleteMessage") and st["posts"] == [55])
fail["deleteMessage"] = "timed out"
b = button()
tap(b)
ok("not removed: still in the list", st["posts"] == [55] and "ще раз" in text())
fail["deleteMessage"] = "Bad Request: message can't be deleted"
tap(b)
ok("older than 48 hours: said plainly", st["posts"] == [55] and "48 годин" in text())
fail.clear()
tap(b)
ok("removed by the button", did("deleteMessage", message_id=55) and st["posts"] == [])
say("/news Воду дали")
say("/edit Воду дали всюди")
ok("/edit news: the site too", json.loads(bot.OWNER.read_text())["items"][-1]["text"] == "Воду дали всюди" and did("editMessageText")[0]["text"].startswith("📢 "))

# ---- the second look
for t in ("/post Приліт на Перекопській 5", "/news Пошкоджено підстанцію", "/alert 6 На Шуменському стоїть бтр", "/poll Чули вибух? | Так | Ні", "/edit Шахеди летять"):
    say(t)
    ok("held: " + t, not did("sendMessage", chat_id="@kanal") and not did("sendPoll") and not did("editMessageText") and "Ще не опубліковано" in text())
ok("the site is not touched while it waits", not bot.ALERT.exists() and "підстанцію" not in bot.OWNER.read_text())
say("/post Приліт на Перекопській 5")
go, no = button(0), button(1)
ok("what waits is encrypted", "apend" not in bot.seal(st) and "Перекопській" not in json.dumps(bot.seal(st), ensure_ascii=False))
tap(go, uid=ANN)
ok("only the owner confirms", not did("sendMessage", chat_id="@kanal"))
tap(go)
ok("confirmed", len(did("sendMessage", chat_id="@kanal")) == 1)
tap(go)
ok("a second tap", not did("sendMessage", chat_id="@kanal"))
say(photo=[{"file_id": "F"}])
ok("a photo alone is never posted at once", not did("sendPhoto") and "фото" in text())
tap(button(1))
ok("not needed", not did("sendPhoto") and not [v for v in st["apend"].values() if v["p"]])
say(photo=[{"file_id": "F"}], caption="/post Ялинка")
tap(button(0))
ok("a confirmed photo", did("sendPhoto", photo="F", caption="Ялинка") and st["own"][-1]["p"])
say("/edit Ялинка 2")
ok("/edit a photo's words", did("editMessageCaption", caption="Ялинка 2"))
say("/alert off")
ok("/alert off is never held", "Червону смугу прибрано" in text())

# ---- answers to people
st["fw"] = {bot.fw_key(OWN, 42): bot._enc(ANN)}
rt = {"message_id": 42, "text": "✉️ Ганна: «дякую»"}
say(photo=[{"file_id": "F"}], reply_to_message=rt)
ok("a photo as an answer goes to the person", did("copyMessage", chat_id=ANN, message_id=5) and not did("sendPhoto") and "Ще не" not in text())
say("Дякуємо!", reply_to_message=rt)
ok("a text as an answer", did("sendMessage", chat_id=ANN))
say("/stats", reply_to_message=rt)
ok("a command is not sent to the person", not did("sendMessage", chat_id=ANN) and "Статистика" in text())
say("Дякуємо!", reply_to_message={**rt, "message_id": 41})
ok("a forgotten person: said plainly", "Не надіслано" in text())

# ---- /stan, /chat, menus
say("/stan")
ok("/stan", "Графік перевірено" in text() or "Є проблеми" in text())
say("/stan", uid=ANN)
ok("/stan is the owner's", "Права бота" not in text() and not did("getChatMember"))
say("/chat off 3")
p = did("setChatPermissions")
ok("/chat off", p and not p[0]["permissions"]["can_send_messages"] and p[0]["permissions"]["can_invite_users"] and st["chat_off"]["p"] == PERM)
say("/chat off")
ok("twice: the first permissions are kept", st["chat_off"]["p"] == PERM)
sent.clear()
admin_cmds.chat_reopen(st)
ok("not yet", not sent)
fail["setChatPermissions"] = "timed out"
try:
    admin_cmds.chat_reopen(st, st["chat_off"]["until"] + 1)
except RuntimeError:
    pass
ok("not opened: tried again later", "chat_off" in st)
fail.clear()
admin_cmds.chat_reopen(st, st["chat_off"]["until"] + 1)
ok("opens by itself", did("setChatPermissions")[-1]["permissions"] == PERM and "chat_off" not in st)
sent.clear()
admin_cmds.menus()
ok("menus", {k["scope"]["type"] for k in did("setMyCommands")} == {"chat", "chat_administrators"} and all(len(k["commands"]) <= 100 for k in did("setMyCommands")))
ok("every owner command works", all(c == "help" or c in ("post", "news", "alert", "poll", "undo", "edit", "stan", "stats", "chat", "miss", "auto", "links", "admin", "cherga", "plan", "stop", "start_all", "bans", "telefon", "rist") for c, _ in admin_cmds.OWNER_MENU))

# ---- Facebook
fb.creds = lambda: ("1", "t")
fb.call = lambda *a, **k: {"id": "1_77"}
f = {}
fb.mirror(f, "x")
admin_cmds.remember(f, "post", [9], None, None)
admin_cmds.remember(f, "post", [10], None, f["fb"]["last"])
ok("the Facebook copy belongs to its own post only", f["own"][0].get("f") == "1_77" and "f" not in f["own"][1])

print("\n".join(map(str, bad)) if bad else "admin commands: all OK")
sys.exit(1 if bad else 0)
