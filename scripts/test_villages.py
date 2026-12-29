#!/usr/bin/env python3
"""A village that the schedule file does not have («Антонівка, Садова 5») never gets the підчерга of a city street with the same name:
not in the answer, not in a «немає світла» report, not as a learned spelling. Run: python scripts/test_villages.py"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import addr  # noqa: E402
import bot  # noqa: E402

sent, bad = [], []
bot.api = lambda m, **k: sent.append((m, k)) or {"message_id": 1, "ok": True}
bot.admins = lambda: set()
learned = []
bot.learn_alias = lambda nk, canon: learned.append((nk, canon)) or True


def texts():
    return [re.sub(r"<[^>]+>", "", k.get("text", "")) for m, k in sent if m == "sendMessage"]


if len(addr._novil()) < 30:
    bad.append(("NOVIL is not read from index.html", len(addr._novil())))
VIL = [v for v in ("Антонівка", "Сонячне", "Садове", "Комишани") if addr.gone_village(v)]
if not VIL:
    print("villages: all of them are in the file now — nothing to check")
for v in VIL:
    for t in (f"{v}, Садова 5", f"{v}, вул. Садова 5", f"с. {v} Піонерська 5", f"{v} Перекопська 146", f"Добрий день, {v}, Перекопська 146, коли дадуть світло"):
        r = addr.find_any(t, sentence=True)
        if r or addr.options(t) or addr.find_loose(t):
            bad.append((t, r))
    st = {"reports": []}
    sent.clear()
    if bot.addr_answer(1, f"{v}, Садова 5", st) != "nf" or not texts() or v not in texts()[0] or re.search(r"підчерга \d\.\d", texts()[0]):
        bad.append(("answer", v, texts()))
    sent.clear()
    if not bot.street_answer(1, v) or v not in texts()[0]:
        bad.append(("only the village", v, texts()))
    for sub in ({}, {"1": ["4.1"]}):                       # also for a person with a subscription: not their підчерга
        st = {"reports": [], "subs": sub}
        sent.clear()
        bot.nolight_answer(st, {"chat": {"id": 1}, "from": {"id": 1}, "text": ""}, 1, 1, f"{v}, Садова 5 немає світла")
        if st["reports"] or not texts() or v not in texts()[0]:
            bad.append(("report", v, st["reports"], texts()))
    st = {}
    bot.note_miss(st, 1, f"{v} Піонерська", f"{v} Піонерська 5")
    if st.get("missn") or st.get("lastmiss"):
        bad.append(("a lesson from a village", v, st))
    for h in ("a", "b", "c", "d"):
        bot.lesson(st, h, bot.norm_key(f"{v} Піонерська"), "Піонерська")
    if learned:
        bad.append(("learned", learned))
# city streets and the villages of the file work as before
for t in ("Перекопська 146", "Приозерна 5", "Піонерська 5"):
    if not addr.find_any(t):
        bad.append((t, "not found"))
if addr.village("Степанівка, Шкільна 5") and addr.gone_village("Степанівка, Шкільна 5"):
    bad.append("a village of the file")
for r in addr.rows():
    if addr.gone_village(r["street"]) or addr.gone_village(f"{r['street']} 5"):
        bad.append(("a street of the file taken for a village", r["street"]))
if bad:
    print("PROBLEMS:", *bad, sep="\n  ")
    sys.exit(1)
print("villages: all OK")
