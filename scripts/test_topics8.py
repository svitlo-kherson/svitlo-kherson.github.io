"""30.12.2026: 18 topics of the chat → 8. What the bot does when the nine topics are deleted, and the one-time clean-up itself. Run: python scripts/test_topics8.py"""
import json
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bot  # noqa: E402
import chat_setup as cs  # noqa: E402

BASE = {"general": 6, "light": 8, "market": 10, "help": 12, "pets": 14, "talk": 16, "news": 18, "masters": 20, "rent": 22, "ride": 24, "jobs": 26, "util": 1816, "auto": 1859, "docs": 1868,
        "school": 1870, "meet": 2322, "ideas": 2592, "warm": 6066, "closed": ["meet", "school"], "move_ads": True, "news_closed": True, "open_removed": True, "safety_v2": True,
        "v3": True, "v4": True, "v5": True, "v6": True, "v7": True}

# ---------- the clean-up ----------
cs.TOPICS = Path(tempfile.mkdtemp()) / "topics.json"
cs.TOK = "x"
calls, fail = [], set()


def call(m, **k):
    calls.append((m, k))
    if m in fail:
        return {"ok": False, "description": "no rights"}
    if m == "getForumTopicIconStickers":
        return {"ok": True, "result": []}
    return {"ok": True, "result": {"id": 1, "message_id": 5, "is_forum": True, "title": "x"}}


cs.call = call
deleted = lambda: [k["message_thread_id"] for m, k in calls if m == "deleteForumTopic"]  # noqa: E731
cs.TOPICS.write_text(json.dumps(BASE))
fail.add("editForumTopic"); cs.main(); assert not deleted()                       # no new home — nothing is deleted
fail.clear(); fail.add("deleteForumTopic"); calls.clear(); cs.main()
now = json.loads(cs.TOPICS.read_text()); assert not now.get("gone") and not now["v8"]
fail.clear(); calls.clear(); cs.main()
assert sorted(deleted()) == sorted(BASE[k] for k in ("help", "pets", "rent", "ride", "auto", "docs", "ideas", "school", "meet", "talk"))
assert not {BASE[k] for k in ("light", "market", "news", "masters", "jobs", "util", "warm")} & set(deleted()) and not any(m == "createForumTopic" for m, _ in calls)
new = json.loads(cs.TOPICS.read_text()); assert new["v8"] and new["v9"] and new["v10"] and new["v11"] and new["v12"] and "talk" in new["gone"] and new["channel_v1"] and "talk" in new["closed"] and "pets" not in new["closed"], new
calls.clear(); cs.main(); assert not deleted() and not any(m in ("closeForumTopic", "setChatTitle", "createForumTopic") for m, _ in calls)      # once
assert len(cs.CHANNEL_ABOUT) <= 255 and all(len(r) < 4000 for *_, r in cs.PLAN)

# ---------- the bot after it ----------
root = Path(tempfile.mkdtemp()); (root / "scripts").mkdir()
(root / "scripts" / "topics.json").write_text(json.dumps(new))
(root / "scripts" / "links.json").write_text((bot.ROOT / "scripts" / "links.json").read_text(encoding="utf-8"), encoding="utf-8")
bot.ROOT = root
sent = []
bot.api = lambda m, **k: sent.append((m, k)) or {"message_id": 77}
tp = bot.topics()
assert tp["rent"] == tp["ride"] == tp["pets"] == 10 and all(bot.topic_thread(k, tp) is None for k in ("help", "auto", "docs", "ideas", "school", "meet", "talk"))
assert bot.chat_topic("pets").endswith("/10") and bot.chat_topic("light").endswith("/8") and not bot.chat_topic("docs")[-1].isdigit()


def write(text, thread=None, **k):
    sent.clear()
    m = {"chat": {"id": -5}, "from": {"id": 3, "first_name": "Оля"}, "message_id": 50, "text": text, **k}
    if thread:
        m.update(message_thread_id=thread, is_topic_message=True)
    return m


for t in ("Здам квартиру на Таврійському, дві кімнати", "Загубився кіт, рудий, Шуменський", "Шукаю попутку до Миколаєва на завтра", "Продам велосипед дитячий"):
    assert bot.move_ad({}, write(t), tp) and [k["message_thread_id"] for m, k in sent if m == "forwardMessage"] == [10], t
    assert "Оголошення" in [k["text"] for m, k in sent if m == "sendMessage"][0]
for t, want in (("Загубився кіт, рудий, Шуменський", 0), ("Здам квартиру на Таврійському, дві кімнати", 0), ("Продам велосипед дитячий, підвезу", 1), ("Павербанк 20000, 800 грн", 1)):
    st = {}
    assert not bot.market_check(st, write(t, 10), tp) and len(st.get("mk", [])) == want, t      # a lost cat is not «neighbours sell»
assert bot.pets_help({}, write("Загубився кіт, рудий", 10), tp) and "додайте" in sent[0][1]["text"]
assert not bot.photo_off(write("", 10, photo=[1]), tp) and bot.photo_off(write("", 8, photo=[1]), tp)
assert bot.docs_tip({}, write("Де оформити субсидію?"), tp) and not sent[0][1].get("message_thread_id")       # answered in General
# 30.12, evening: icons; only what the page calls a service message is deleted
json.dump({**new, "v12": False}, cs.TOPICS.open("w")); calls.clear()
stickers = {"ok": True, "result": [{"emoji": e, "custom_emoji_id": "id" + e[0]} for e in ("📣", "💡", "🛒", "🏠", "💼", "⚡️")]}
cs.call = lambda m, **k: stickers if m == "getForumTopicIconStickers" else dict(call(m, **k), result={"id": 1, "message_id": 7000, "is_forum": True, "username": "c"})
cs.service = lambda name, mid: mid in (6098, 6995)
real, time.sleep = time.sleep, lambda s: None
cs.main(); time.sleep = real
ed = {k["message_thread_id"]: k for m, k in calls if m == "editForumTopic"}
assert ed[18]["name"] == "Новини міста" and ed[10] == {"chat_id": ed[10]["chat_id"], "message_thread_id": 10, "name": "Оголошення", "icon_custom_emoji_id": "id🛒"}, ed
assert ed[6066]["icon_custom_emoji_id"] == "id⚡" and "icon_custom_emoji_id" not in ed[1816] and len(ed) == 7
assert [k["message_id"] for m, k in calls if m == "deleteMessage"] == [7000, 6098, 6995] and json.loads(cs.TOPICS.read_text())["v12"]
assert all(w in next(r for k, _, _, r in cs.PLAN if k == "market") for w in ("Продам", "оренда", "попутки", "тварин"))      # the short name: the rule tells what belongs there
print("topics 8: all OK")
