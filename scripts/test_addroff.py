"""01.01.2027: a house number does not stay in the open chat, the person gets the підчерга at once; and nobody is shown how many people wrote.
Run: python scripts/test_addroff.py"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bot  # noqa: E402

sent, bad = [], []
TP = {"light": 8, "market": 10, "masters": 20, "jobs": 26, "util": 30, "ideas": 40, "docs": 50, "pets": 14}
bot.api = lambda m, **k: sent.append((m, k)) or {"message_id": 900 + len(sent), "ok": True}
bot.topics = lambda: TP
bot.is_admin = lambda c, u: False
bot.sched_now = lambda sub, now=None: ("on", "23:00", "sched")
if not bot.subs():
    sys.exit(0)


def say(text, thread=8, edit=False):
    sent.clear()
    st = {"reports": [], "grp": {}, "sb": {}}
    msg = {"chat": {"id": -100, "type": "supergroup"}, "from": {"id": 5, "first_name": "Оля"}, "message_id": 50, "text": text, **({"message_thread_id": thread} if thread else {})}
    (bot.handle_edit if edit else bot.handle_group)(msg, st)
    return st, any(m == "deleteMessage" and k["message_id"] == 50 for m, k in sent), [k["text"] for m, k in sent if m == "sendMessage"]


for t in ("Кулика 114", "Кулика 114 немає світла", "у нас на Ушакова 25 кв 7 немає світла", "Перекопська 146, 2.3 нема", "яка черга на Садовій 5?", "вул. Садова 32а — дали"):
    for th in (None, 8):
        st, gone, out = say(t, th)
        if not gone or len(out) != 1 or any(x in out[0] for x in re.findall(r"(?<![.\d])\d{2,}", t)) or "Оля" not in out[0] or any(m == "forwardMessage" for m, _ in sent) or len(st["tmp_del"]) != 1:
            bad.append(("removed and answered", t, th, gone, out))
st, _, out = say("Кулика 114 немає світла")
if len(st["reports"]) != 1 or not st["reports"][0]["off"] or not re.search(r"ваша підчерга — <b>\d\.\d</b>", out[0]):
    bad.append(("the word is counted", st["reports"], out))
if say("Кулика 114 яка черга?")[0]["reports"] or say("Кулика 114 немає води")[0]["reports"]:
    bad.append("a question or water became a report about light")
st, gone, out = say("Перекопська 146 — немає води", 30)
if not gone or "води" not in out[0] or "146" in "".join(out):
    bad.append(("water", out))
if not say("Кулика 114", edit=True)[1]:
    bad.append("edited")
for t, th in (("4.3 немає світла", 8), ("Кулика — дали світло", 8), ("Кулика о 12 дали", 8), ("до 21:00 на Покришева не буде?", 8), ("2 Таврійський без світла", 8), ("Таврійський 3 мікрорайон без світла", 8),
              ("200 річчя Херсона немає", 8), ("на Ушакова дали 15 хв тому", 8), ("сьогодні 3 години без світла", None), ("Продам шафу, самовивіз Кулика 114, 900 грн", 10),
              ("ЦНАП на Ушакова 25 працює?", 50), ("Загубився кіт, Кулика 114", 14), ("49 Гвардійської дивізії без світла", 8), ("З суботи на 2 Таврійському відключили перший раз на 45 хвилин", 8), ("дякую, 5.2 є вже 10 хвилин", 8)):
    if say(t, th)[1] and th != None or say(t, th)[1] and any("номер будинку" in x for x in say(t, th)[2]):  # noqa: E711
        bad.append(("must stay", t, say(t, th)[2]))

# numbers: the public file answers every question as the real counts do
Q = lambda o, n: (o > n, n > o, o >= 2 and o > n, n >= 2 and n > o, o >= 5 and o > 2 * n, n >= 5 and n > 2 * o, o >= 10 and o > n, n >= 2 and n > 2 * o)  # noqa: E731
for o in range(40):
    for n in range(40):
        r = bot.rough(o, n)
        if Q(o, n) != Q(*r) or max(r) > 10:
            bad.append(("rough", o, n, r))
if re.search(r"\d", bot.neigh(1) + bot.neigh(3) + bot.neigh(43)) or re.search(r"43|28", bot.big_text([("6.2", 43, "18:00"), ("3.1", 28, "")], "18:43")):
    bad.append("a number of people in a text")
if (bot.near_time("17:08"), bot.near_time("23:50"), bot.near_time("")) != ("близько 17:00", "близько 00:00", ""):
    bad.append("near_time")
print("addroff: all OK" if not bad else "addroff: FAIL\n  " + "\n  ".join(map(str, bad)))
sys.exit(1 if bad else 0)
