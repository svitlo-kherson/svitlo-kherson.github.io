"""Private chat with the bot (27.12): «4.3 немає», «Не має», «Тільки що зникло» are reports, not «незрозуміло»; «Що ти мовчиш?» / «Ало» /
«Яка причина?» get what is known for the person's підчерга. Run: python scripts/test_shortoff.py"""
import sys, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bot  # noqa: E402

bad, sent, calls = [], [], []
bot.api = lambda m, **k: sent.append((m, k)) or {"message_id": 1}
bot.forward_to_admins = lambda *a, **k: calls.append(("fwd", a[2] if len(a) > 2 else "")) or True
bot.nolight_answer = lambda st, msg, chat, uid, text, **k: calls.append(("off", text)) or True
st = {"sb": {}, "reports": [], "grp": {}}


def priv(t, uid=77):
    bot.handle_private(st, {"chat": {"id": uid, "type": "private"}, "from": {"id": uid, "first_name": "Т"}, "text": t, "message_id": 5})


for t, want in (("4.3 немає", "4.3 немає світла"), ("6.2 немає.", "6.2 немає світла"), ("Не має", "немає світла"),
                ("Тільки що зникло", "немає світла"), ("Уже вимкнули", "немає світла")):
    calls.clear()
    priv(t)
    if ("off", want) not in calls:
        bad.append((t, calls))
st["reports"].append({"u": bot.who(78), "s": "5.2", "off": True, "t": int(time.time())})
bot.count_off = lambda st_, sb: 52
bot.sched_now = lambda sb, now=None: ("on", "21:00", "sched")
for t in ("Що ти мовчиш", "Ало", "Яка причина?"):
    sent.clear(); calls.clear()
    priv(t, 78)
    m = [k["text"] for mm, k in sent if mm == "sendMessage"]
    if not m or "52" not in m[-1] or "1549" not in m[-1] or any(c[0] == "fwd" for c in calls):
        bad.append(("impatient", t, m[-1:] if m else m, calls))
# 27.12 evening: more of what people wrote to the bot
assert bot.NOLIGHT.search("А ты как думаешь почему нету света")
for t in ("Чи є зараз світло на будь якій черзі взагалі?", "де є світло?", "В яких чергах є світло", "Есть ли где-то свет в городе?"):
    assert bot.CITY_Q.search(t), t
for t in ("Перекопська 146", "4.3 немає", "Чи буде світло о 18?", "коли дадуть світло"):
    assert not bot.CITY_Q.search(t), t
import addr
assert addr.sentence_candidates("світла немає після 18-ї години") == []
assert addr.find_in_sentence("немає світла з 17 години, Перекопська 146")["num"] == "146"
assert addr.find_any("бородина 5", sentence=True) is None                  # not «Сорокіна»
print("shortoff 27.12 evening ok")

# 27.12 night: status questions get an answer, not «незрозуміло»
for t in ("Где свет?", "Свет дадут сегодня?", "А світло буде?", "Що зі світлом?", "Что со светом?", "2.1 что со светом?", "Почему отключили", "Авария?", "Це аварія?", "Доколе"):
    assert bot.STATUS_Q.search(t), t
for t in ("Перекопська 146", "4.3 немає", "Ушакова 75 светла нет", "Дякую"):
    assert not bot.STATUS_Q.search(t), t
_t = "3 1 теж не має світла"
assert bot.SUB_SP.sub(lambda m_: m_.group(0).replace(f"{m_.group(1)} {m_.group(2)}", f"{m_.group(1)}.{m_.group(2)}"), _t, count=1).startswith("3.1 ")
print("\n".join(map(str, bad)) or "short off: all OK")
sys.exit(1 if bad else 0)
