"""«📄 Пенсії, виплати, документи» (the right phones under a question), «🐾 Тварини» (what to add to a lost/found post),
«💬 Балачки» (the question of the day, not on the day another prompt is there), ТЦК places removed (questions about registration stay).
Run: python scripts/test_topics2.py"""
import datetime
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bot  # noqa: E402
bot.ASK_ON = True   # the owner switched questions off on 27.12; these tests check the code still works if turned on

sent = []
bot.api = lambda m, **k: sent.append((m, k)) or {"message_id": 77}
TP = {"docs": 50, "pets": 14, "talk": 16, "school": 52, "light": 8, "market": 10}
bot.topics = lambda: TP
bot._chat = lambda: "@chat"
bad = []


def msg(text, th, **kw):
    return {"chat": {"id": -1}, "message_id": 9, "message_thread_id": th, "text": text, **kw}


def texts():
    return [k.get("text", "") for m, k in sent if m == "sendMessage"]


st = {}
sent.clear()
bot.docs_tip(st, msg("Де оформити субсидію? І пенсію чомусь не принесли", 50), TP)
t = texts()
if not t or "0 800 503 753" not in t[0] or "Моя субсидія" not in t[0]:      # 27.12: a concrete subsidy answer (DOCS_QA), not only phones
    bad.append(("docs pension", t))
sent.clear()
bot.docs_tip(st, msg("Треба зробити ID-картку і довідку", 50), TP)
if not texts() or "063 267 95 26" not in texts()[0]:
    bad.append(("docs id", texts()))
sent.clear()
if bot.docs_tip(st, msg("Де оформити субсидію? І пенсію чомусь не принесли", 50), TP) or texts():
    bad.append("the same answer twice within an hour")
if bot.docs_tip({}, msg("Дякую всім!", 50), TP):
    bad.append("docs answered a thank-you")
sent.clear()
bot.pets_help({}, msg("Загубився пес, рудий, відгукується на Рекс", 14), TP)
t = texts()
if not t or "фото" not in t[0] or "район" not in t[0]:
    bad.append(("pets missing", t))
sent.clear()
bot.pets_help({}, msg("Знайшли кошеня сьогодні зранку біля школи на Шуменському", 14, photo=[{"file_id": "x"}]), TP)
if texts() or not any(m == "setMessageReaction" for m, k in sent):
    bad.append(("pets complete", sent))
sent.clear()
st = {}
bot.chat_question(st, datetime.datetime(2026, 12, 21, 19, 30, tzinfo=bot.KYIV))       # Monday: PROMPTS asks in «Світло», so talk is free
t = texts()
if not t or "Питання дня" not in t[0] or sent[0][1].get("message_thread_id") != 16:
    bad.append(("question", sent))
sent.clear()
bot.chat_question(st, datetime.datetime(2026, 12, 21, 20, 0, tzinfo=bot.KYIV))
if texts():
    bad.append("two questions a day")
sent.clear()
bot.chat_question({}, datetime.datetime(2026, 12, 24, 19, 30, tzinfo=bot.KYIV))      # Thursday: daily_prompt asks in «Балачки»
if texts():
    bad.append("question on the day of another prompt in talk")
for t in ("ТЦК стоять біля ринку на Перекопській, обережно", "На Шуменському бус ТЦК пакують людей", "роздають повістки на Ушакова зараз"):
    if bot.war_kind({"text": t}, TP) != "tck":
        bad.append(("tck", t))
for t in ("Як стати на облік у ТЦК?", "Де знаходиться ТЦК на Перекопській, графік роботи?", "Чи можна оновити дані в Резерв+?"):
    if bot.war_kind({"text": t}, TP):
        bad.append(("tck question kept", t))
print("topics2: all OK" if not bad else "topics2: FAIL\n  " + "\n  ".join(map(str, bad)))
sys.exit(1 if bad else 0)
