"""«🚙 Авто»: a question about the battery, jump-starting or power from the car gets one short memo under it (not under a sale, not twice
in two hours); a checkpoint is war talk, a drone or a part for sale in «Авто» is not. Run: python scripts/test_auto.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bot  # noqa: E402

sent = []
bot.api = lambda m, **k: sent.append((m, k)) or {"message_id": 1}
TP = {"auto": 40, "market": 10, "light": 8}
bot.topics = lambda: TP
bad = []


def ask(text, th=40, st=None):
    sent.clear()
    r = bot.auto_tip(st if st is not None else {}, {"chat": {"id": -1}, "message_id": 5, "message_thread_id": th, "text": text}, TP)
    return r, [k["text"] for m, k in sent if m == "sendMessage"]


for q, want in (("Ланос 2008, зранку не заводиться, стартер ледве крутить", "Не заводиться"), ("Як правильно прикурити від іншої машини?", "прикурити"),
                ("Чи можна живити роутер від машини через інвертор?", "Живлення від машини"), ("сів акумулятор, що робити", "12,6 В")):
    r, t = ask(q)
    if not r or not t or want not in t[0]:
        bad.append((q, t[:1]))
for q in ("Продам акумулятор 60 А·год, 1500 грн", "Хто знає гарне СТО на Шуменському?", "Дякую!"):
    r, t = ask(q)
    if r or t:
        bad.append(("no memo", q))
if ask("сів акумулятор", th=10)[0]:
    bad.append("memo outside «Авто»")
st = {}
ask("сів акумулятор", st=st)
if ask("акумулятор знову сів", st=st)[0]:
    bad.append("the same memo twice in 2 hours")
if bot.war_kind({"text": "На блокпосту біля мосту черга"}, TP) != "war":
    bad.append("checkpoint")
if bot.war_kind({"text": "Продам квадрокоптер DJI", "message_thread_id": 40}, TP):
    bad.append("drone for sale in Авто")
print("auto: all OK" if not bad else "auto: FAIL\n  " + "\n  ".join(map(str, bad)))
sys.exit(1 if bad else 0)
