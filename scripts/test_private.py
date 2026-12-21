"""The bot in a private chat: just «5.2» shows the schedule (not a «no light» report, unless the bot has just asked which підчерга);
an address the file writes in several підчерги shows where exactly; an unknown street says so. Run: python scripts/test_private.py"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import addr  # noqa: E402
import bot  # noqa: E402

sent = []
bot.api = lambda m, **k: sent.append((m, k)) or {"message_id": 1, "ok": True}
bot.admins = lambda: set()
bad = []
st = {"reports": []}


def say(t, uid=1):
    sent.clear()
    bot.handle_private(st, {"chat": {"id": uid, "type": "private"}, "from": {"id": uid, "first_name": "T"}, "message_id": 1, "text": t, "date": 0})
    return [re.sub(r"<[^>]+>", "", k.get("text") or "") for m, k in sent if m == "sendMessage"]


subs = bot.subs()
if subs:
    s0 = subs[0]
    t = say(s0)
    if not t or "Підчерга " + s0 not in t[0] or st["reports"]:
        bad.append(("plain підчерга must show the schedule, not report", t[:1], st["reports"]))
    say("світла нема", uid=2)
    say(s0, uid=2)
    if not any(r["s"] == s0 and r["off"] for r in st["reports"]):
        bad.append("after «світла нема» the підчерга is the report")
# several places in the file — find a real one from the data, so the test follows the schedule file
amb = None
for r in addr.rows():
    m = re.match(r"^(\d+)", (r["houses"] or "").strip())
    if m and "(" not in r["street"] and not re.search(r"\d", r["street"]):
        q = f"{r['street']} {m.group(1)}"
        if addr.find_any(q, sentence=True) is None and len({o[2] for o in addr.options(q)}) >= 2:
            amb = q
            break
if amb:
    t = say(amb, uid=3)
    if not t or "кількох місцях" not in t[0] or not any(k.get("reply_markup") for m, k in sent):
        bad.append(("several places", amb, t[:1]))
t = say("Абракадабрська 7", uid=4)
if not t or "Не знайшов" not in t[0]:
    bad.append(("unknown street", t[:1]))
if addr.pretty("ВазоваІ") != "Вазова І." or addr.pretty("ШевченкаТГ") != "Шевченка Т.Г." or addr.pretty("Перекопська") != "Перекопська":
    bad.append("pretty")
print("private: all OK" if not bad else "private: FAIL\n  " + "\n  ".join(map(str, bad)))
sys.exit(1 if bad else 0)
