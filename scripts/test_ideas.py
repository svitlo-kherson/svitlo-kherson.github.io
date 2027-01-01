"""The chat topic «🛠 Ідеї, побажання, помилки»: every message goes to the owner with a link to answer in the chat, and the
person gets a 👍 so they see it was read. Run: python scripts/test_ideas.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bot  # noqa: E402

bad = []
sent = []
bot.api = lambda m, **k: sent.append((m, k)) or {"message_id": 1}
bot.admins = lambda: {999}
bot.topics = lambda: {"ideas": 4000, "light": 8}
bot.is_admin = lambda c, u: False
st = {"reports": [], "sb": {}, "grp": {}}
bot.handle_group({"chat": {"id": -100, "type": "supergroup"}, "from": {"id": 5, "first_name": "Ніна"}, "message_id": 77,
                  "message_thread_id": 4000, "text": "Не знаходить вулицю Залаегерсег 12, додайте будь ласка"}, st)
to_owner = [k for m, k in sent if m == "sendMessage" and k.get("chat_id") == 999]
if not to_owner or "Залаегерсег" not in to_owner[0]["text"] or "/4000/77" not in to_owner[0]["text"]:
    bad.append(("to the owner with a link", to_owner))
if not any(m == "deleteMessage" for m, k in sent) or "12" in sent[-1][1].get("text", ""):
    bad.append(("the address goes after the owner has it", [m for m, _ in sent]))
sent.clear()
bot.handle_group({"chat": {"id": -100, "type": "supergroup"}, "from": {"id": 6, "first_name": "Іван"}, "message_id": 78,
                  "message_thread_id": 8, "text": "Перекопська 20 немає світла"}, st)
if any(k.get("chat_id") == 999 and "Ідеї" in k.get("text", "") for m, k in sent):
    bad.append(("other topics are not sent as ideas", ))
# the one quiet post about the topic in the general topic: once, not at night, with a button into the topic
import datetime  # noqa: E402
calls = []
bot._chat = lambda: "@svitlo_kherson_chat"
bot.links = lambda: {"chat": "https://t.me/svitlo_kherson_chat"}
st2 = {}
for h in (23, 20, 21):
    bot.ideas_hello(st2, now=datetime.datetime(2026, 12, 24, h, 0, tzinfo=bot.KYIV), send=lambda m, **k: calls.append(k) or {"message_id": 1})
if len(calls) != 1 or "message_thread_id" in calls[0] or "/4000" not in str(calls[0]["reply_markup"]) or not calls[0]["disable_notification"]:
    bad.append(("ideas hello", calls))
print("\n".join(map(str, bad)) if bad else "ideas topic: all OK")
sys.exit(1 if bad else 0)
