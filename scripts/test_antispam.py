"""No spam and no recordings: in the bot's private chat voice/audio/files/forwards get a plain answer and are NOT passed to the owner;
the owner gets at most 5 messages a day from one person and nothing with links; in the neighbours' chat voice/audio/round videos/files
are removed without a strike. Run: python scripts/test_antispam.py"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bot  # noqa: E402

sent = []
bot.api = lambda m, **k: sent.append((m, k)) or {"message_id": 1, "ok": True}
bot.admins = lambda: {999}
bot.is_admin = lambda chat, uid: uid == 999
bad = []
st = {"reports": []}


def priv(uid=5, **extra):
    sent.clear()
    m = {"chat": {"id": uid, "type": "private"}, "from": {"id": uid, "first_name": "T"}, "message_id": 3, "date": 0}
    m.update(extra)
    bot.handle_private(st, m)
    return sent[:]


to_owner = lambda out: [k for m, k in out if k.get("chat_id") == 999 or m == "forwardMessage"]  # noqa: E731

for kind in ("voice", "audio", "video_note", "document", "photo"):
    out = priv(**{kind: {"file_id": "x"}})
    if to_owner(out):
        bad.append(f"private {kind}: must not reach the owner")
    if not any("тільки" in (k.get("text") or "") for m, k in out):
        bad.append(f"private {kind}: the person gets a plain answer")
out = priv(text="Купуйте дешево", forward_origin={"type": "user", "sender_user": {"id": 1}})
if to_owner(out):
    bad.append("a forwarded message must not reach the owner")
out = priv(text="Перекопська 146", forward_origin={"type": "channel", "chat": {"id": -1}})
if to_owner(out):
    bad.append("a forward from a channel must not reach the owner")

# links are not logged, and no more than 5 a day from one person; a private message is never sent to the owner by itself
msg = {"chat": {"id": 7}, "from": {"id": 7, "first_name": "A"}, "text": "незрозуміле питання"}
if bot.forward_to_admins(dict(msg, text="заробіток тут https://x.ru"), st):
    bad.append("links must not reach the owner")
n = sum(1 for _ in range(8) if bot.forward_to_admins(dict(msg), st, "не зрозумів"))
if n != 5:
    bad.append(f"one person: 5 messages a day to the owner, got {n}")
if not bot.forward_to_admins(dict(msg, **{"from": {"id": 8, "first_name": "B"}}), st):
    bad.append("another person is still counted")
if to_owner(sent):
    bad.append("an ordinary private message must not reach the owner")

# the neighbours' chat: recordings and files removed, no read-only strike for that
for kind in ("voice", "audio", "video_note", "video", "document"):
    sent.clear()
    bot.handle_group({"chat": {"id": -100, "type": "supergroup"}, "from": {"id": 42, "first_name": "N"}, "message_id": 11,
                      "date": 0, kind: {"file_id": "x"}}, st)
    if not any(m == "deleteMessage" for m, k in sent):
        bad.append(f"chat {kind}: removed")
    if any(m == "restrictChatMember" for m, k in sent):
        bad.append(f"chat {kind}: no read-only for this")
sent.clear()
bot.handle_group({"chat": {"id": -100, "type": "supergroup"}, "from": {"id": 999}, "message_id": 12, "date": 0, "voice": {"file_id": "x"}}, st)
if any(m == "deleteMessage" for m, k in sent):
    bad.append("the owner may still send a voice message")

# 30.12, evening: ordinary words that used to be deleted as ads, and ads that must still go
def chat(text, thread=None, **k):
    sent.clear()
    m = {"chat": {"id": -100, "type": "supergroup"}, "from": {"id": 43, "first_name": "N"}, "message_id": 13, "date": 0, "text": text, **k}
    if thread:
        m.update(message_thread_id=thread, is_topic_message=True)
    st["grp"] = {}
    bot.handle_group(m, st)
    return any(x == "deleteMessage" for x, _ in sent)


tp = bot.topics()
url = lambda t, u: {"text": t, "entities": [{"type": "url", "offset": len(t[:t.index(u)].encode("utf-16-le")) // 2, "length": len(u)}]}  # noqa: E731
men = lambda t, u: {"text": t, "entities": [{"type": "mention", "offset": len(t[:t.index(u)].encode("utf-16-le")) // 2, "length": len(u)}]}  # noqa: E731
for t in ("Нарешті свет заработал", "Ура, интернет заработал!", "Когда заработает котельная?", "заработная плата задерживается", "Чи є доставка води по місту?", "виставка в музеї коли?",
          "звернувся в директора школи", "скрипт на сайті не працює", "слотів у цнап немає", "Ставки по кредиту зросли", "НЕМАЄ СВІТЛА НА ШУМЕНСЬКОМУ З САМОГО РАНКУ"):
    if chat(t):
        bad.append(f"ordinary words removed: {t}")
for t, th in (("Потрібен водій. Заробітна плата 20000, Шуменський", "jobs"), ("Продам павербанк 800 грн, пишите в личку", "market"), ("Продам холодильник, доставка по місту", "market")):
    if chat(t, tp[th]):
        bad.append(f"an ad by our own rules removed: {t}")
if chat("Пиши в личку, підкажу", reply_to_message={"message_id": 1, "from": {"id": 8}}):
    bad.append("an answer to a neighbour «пиши в личку» stays")
for k in (men("💡 Напишіть боту @svitlokherson_bot, він підкаже", "@svitlokherson_bot"), url("💡 Графік є на svitlo-kherson.github.io", "svitlo-kherson.github.io")):
    if chat(**k):
        bad.append(f"our own link removed: {k['text']}")
for k in (url("svitlo-kherson.github.io і ще https://x.ru/a", "https://x.ru/a"), men("Пишіть @reklama_tut", "@reklama_tut")):
    if not chat(**k):
        bad.append(f"a foreign link next to ours must go: {k['text']}")
for t in ("Легкий заробіток, пишіть", "Заработок от 5000 в день", "Можно заработать дома", "Купи крипту зараз", "Криптовалюта дохід", "Ставки на спорт", "Казино бонус", "сайт знайомств",
          "Нужны люди, пишите в личку", "інвестиції, дохід 20%", "купити закладки", "КУПУЙТЕ ВСІ НАШІ ТОВАРИ НАЙДЕШЕВШЕ В МІСТІ"):
    if not chat(t):
        bad.append(f"an ad left: {t}")
notes = lambda: [k["text"] for m, k in sent if m == "sendMessage"]  # noqa: E731
chat("Заработок от 5000 в день")
if len(notes()) != 1 or "схоже на рекламу" not in notes()[0]:
    bad.append(f"a removed ad gets its explanation: {notes()}")
st["grp"] = {}
for i in range(3):          # the same report again during an accident is not spam
    sent.clear()
    bot.handle_group({"chat": {"id": -100, "type": "supergroup"}, "from": {"id": 44}, "message_id": 20 + i, "date": 0, "text": "5.2 досі немає світла", "message_thread_id": tp["light"], "is_topic_message": True}, st)
    if any(x == "deleteMessage" for x, _ in sent):
        bad.append("a repeated report about the light stays")

src = (Path(__file__).resolve().parent / "chat_setup.py").read_text(encoding="utf-8")
for p in ("can_send_audios", "can_send_voice_notes", "can_send_video_notes", "can_send_videos", "can_send_documents"):
    if f'"{p}": False' not in src:
        bad.append(f"chat permissions: {p} must be off")

import bot as _b  # noqa: E402
if any(re.search(r"пісн", q, re.I) for q in _b.QUESTIONS):
    bad.append("no song questions in «Балачки»")

if bad:
    for b in bad:
        print("FAIL", b)
    sys.exit(1)
print("OK: голосові, аудіо, файли й переслане — не до власника і не в чат; власнику ≤5 на день від людини, без посилань")
