"""27.12: General becomes «Загальне»; five quiet topics closed (their bot posts go to General); ads in General are moved to their topic.
Run: python scripts/test_topics3.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bot  # noqa: E402

bad, sent = [], []
bot.api = lambda m, **k: sent.append((m, k)) or {"message_id": 77}
tp = dict(bot.topics(), move_ads=True, closed=["talk", "meet", "school", "docs", "auto"])
bot.topics = lambda: tp
st = {}


def M(t, **k):
    return dict({"chat": {"id": -1}, "from": {"id": 5, "first_name": "Ігор"}, "text": t, "message_id": 9}, **k)


# an ad in General → forwarded into «Продам», original deleted, a short note that removes itself
deleted = []
bot.try_delete = lambda c, m: deleted.append(m)
if not bot.move_ad(st, M("Продам блок безперебійного живлення, 2000 грн"), tp):
    bad.append("ad not moved")
fw = [k for m, k in sent if m == "forwardMessage"]
if not fw or fw[0]["message_thread_id"] != tp["market"] or deleted != [9] or not st.get("tmp_del"):
    bad.append(("move", fw, deleted, st.get("tmp_del")))
note = [k for m, k in sent if m == "sendMessage"]
if not note or "Ігор" not in note[0]["text"] or "message_thread_id" in note[0]:
    bad.append(("note", note))
# not moved: light reports, replies in a conversation, messages already in a topic, when switched off
for msg in (M("5.2 нет света"), M("Продам генератор", reply_to_message={"message_id": 3}),
            M("Продам генератор", is_topic_message=True, message_thread_id=tp["market"]), M("Пропал свет на Ушакова")):
    if bot.ad_kind(msg, tp):
        bad.append(("moved by mistake", msg["text"]))
if bot.ad_kind(M("Продам генератор"), dict(tp, move_ads=False)):
    bad.append("moves before chat_setup switched it on")
# closed topics → General
if bot.topic_thread("talk", tp) is not None or bot.topic_thread("market", tp) != tp["market"]:
    bad.append("topic_thread")
sent.clear()
st2 = {"dtip": {}}
if not bot.docs_tip(st2, M("Підкажіть, де оформити субсидію?"), tp) or "message_thread_id" in sent[-1][1]:
    bad.append(("docs tip in General", sent[-1:]))
sent.clear()
if bot.docs_tip({}, M("Судячи з усього, світла не буде"), tp):
    bad.append("docs tip on a non-question in General")
import datetime  # noqa: E402
now = datetime.datetime(2026, 12, 28, 19, 30, tzinfo=bot.KYIV)
bot.prompt_day = lambda n: False
sent.clear()
bot.chat_question({}, now)
cq = [k for m, k in sent if m == "sendMessage"]
if not cq or "message_thread_id" in cq[0]:
    bad.append(("question of the day must go to General", cq))
print("\n".join(map(str, bad)) or "topics v3: all OK")
sys.exit(1 if bad else 0)
