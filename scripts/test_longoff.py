"""«Світла немає вже другу добу»: the bot answers with whom to call (not only «записали»); search finds «академіка Тарле», typos.
Run: python scripts/test_longoff.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import addr  # noqa: E402
import bot  # noqa: E402

bad = []
sent = []
bot.api = lambda m, **k: sent.append((m, k)) or {"message_id": 1}
bot.forward_to_admins = lambda *a, **k: None
for t in ("нет света уже вторые сутки", "світла немає вже другу добу", "21 нет света уже вторие сутки", "немає світла з учора",
          "нет света весь день", "світла нема вже 10 годин", "нет света уже 2 дня", "Перекопська 146 нет света вторые сутки"):
    if not bot.LONG_OFF.search(t):
        bad.append(("not long", t))
for t in ("немає світла", "світло буде о 15?", "нет света по графику", "Перекопська 146"):
    if bot.LONG_OFF.search(t):
        bad.append(("long by mistake", t))
for text in ("Перекопська 146 світла немає вже другу добу", "нет света уже вторые сутки"):
    sent.clear()
    bot.nolight_answer({"sb": {}, "reports": []}, {"text": text}, 5, 5, text)
    m = [k["text"] for mm, k in sent if mm == "sendMessage"]
    if not m or "48-06-20" not in m[-1] or "1549" not in m[-1] or "0 800 101 102" not in m[-1]:
        bad.append(("long answer", text, m[-1][-200:] if m else m))
sent.clear()
bot.nolight_answer({"sb": {}, "reports": []}, {"text": "x"}, 5, 5, "Перекопська 146 світла немає")
if "1549" in sent[-1][1]["text"]:
    bad.append(("long block on an ordinary report",))
# the street search
for q, want in (("академика тарле", "Тарле"), ("поркишева", "Покришева"), ("мозолевс кого", "МозолевськогоБ(Фрунзе)"),
                ("олесандрівська", "Героїв Рятувальників (Олександрівська)")):
    got = {r["street"] for r in addr.street_only(q)}
    if want not in got:
        bad.append(("street_only", q, sorted(got)[:3]))
for q, sub in (("академіка тарле 5", "2.2"), ("поркишева 10", "5.3"), ("мозолевс кого 5", "5.1")):
    r = addr.find(q)
    if not r or r.get("sub") != sub:
        bad.append(("find", q, r))
if addr.street_only("гетьманський") or addr.find("висмикнули 5"):
    bad.append(("a made-up street found",))

# renamed streets: never a look-alike by one word; a number that is part of the name; «черга 2»
for q in ("Латиських стрільців 10", "Отаманська 10", "2-а Комарова 5", "Херсонських льотчиків 5", "у нас на Латиських стрільців 10 нема світла"):
    if addr.find_any(q, sentence=True):
        bad.append(("a renamed street that is not in the file got a look-alike", q, addr.find_any(q, sentence=True)))
for q, sub in (("Романа Набєгова 5", "3.2"), ("Льва Толстого 5", "3.2"), ("Адмірала Макарова 5", "4.2"), ("Валентини Крицак 5", "3.1"),
               ("Січових стрільців 10", "6.3"), ("Феофана Василевського 5", "4.2")):
    r = addr.find_any(q, sentence=True)
    if not r or r.get("sub") != sub:
        bad.append(("renamed street", q, r))
for q in ("200-річчя Херсона", "28-ї армії", "40років Жовтня"):
    if not addr.street_only(q):
        bad.append(("a number in the street name", q))
sent.clear()
bot.handle_private({"sb": {}, "reports": [], "grp": {}}, {"chat": {"id": 7, "type": "private"}, "from": {"id": 7, "first_name": "T"}, "text": "черга 2", "message_id": 1})
m = [k for mm, k in sent if mm == "sendMessage"]
if not m or "Черга 2" not in m[0]["text"] or not all(b["callback_data"].startswith("g_2.") for r in m[0]["reply_markup"]["inline_keyboard"] for b in r):
    bad.append(("черга 2", m[:1]))
print("longoff: all OK" if not bad else "longoff: FAIL\n  " + "\n  ".join(map(str, bad)))
sys.exit(1 if bad else 0)
