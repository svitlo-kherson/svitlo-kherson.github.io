"""War safety in the neighbours' chat: messages about strikes, explosions and drones, addresses of places where people gather,
and shared locations are removed; ordinary talk about light, water, sales stays. Run: python scripts/test_safety.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bot  # noqa: E402

TP = {"market": 10, "masters": 20, "jobs": 26, "light": 8, "util": 30}
WAR = ["Прилетіло на Шуменський", "был прилет на Северном", "Чути вибухи", "Взрыв в районе Таврийского", "Дрон летить на Корабели",
       "над Перекопською кружляє дрон", "Шахеди над містом", "КАБи по Острову", "Обстріл Корабельного району", "мінометний обстріл зранку",
       "бахнуло десь біля ринку", "Гупає з лівого", "виходи з лівого берега", "Працює ППО", "fpv над Житлоселищем", "ракета пролетіла"]
GATHER = ["Пункт незламності на Ушакова 45 працює до 20:00", "Укриття є в школі 20, приходьте", "Видача гуманітарки на Перекопській 10 о 9:00",
          "Завтра роздача хліба біля АТБ на Кулика", "черга за водою на вул. Садовій"]
OK = ["Перекопська 20, 2.3 — немає світла з 14:10", "Дали світло на Кулика 114", "Коли дадуть світло?", "Бахнув трансформатор на Ушакова, світла нема",
      "вибило автомат, лампочка вибухнула", "Продам павербанк 20000 мА·год, 800 грн", "немає води на Перекопській", "Де найближчий пункт незламності?",
      "Добрий день, сусіди!", "У нас немає світла третій день", "Хто знає, працює аптека?", "Купила ракетку для бадмінтону", "кабель розірвало вітром"]
bad = []
for t in WAR:
    if bot.war_kind({"text": t}, TP) != "war":
        bad.append(("war", t))
for t in GATHER:
    if bot.war_kind({"text": t}, TP) != "gather":
        bad.append(("gather", t))
for t in OK:
    if bot.war_kind({"text": t}, TP):
        bad.append(("ok", t, bot.war_kind({"text": t}, TP)))
if bot.war_kind({"text": "Продам дрон DJI Mini", "message_thread_id": 10}, TP):
    bad.append("drone sale in market")
if bot.war_kind({"location": {"latitude": 46.6, "longitude": 32.6}}, TP) != "geo":
    bad.append("geo")

# in the chat: removed, one calm note (not twice in a row), the note removed by itself later
sent = []
bot.api = lambda m, **k: sent.append((m, k)) or {"message_id": 900 + len(sent)}
bot.topics = lambda: TP
bot.is_admin = lambda c, u: False
st = {}
for i, t in enumerate(["Прилетіло на Шуменський", "Вибухи на Таврійському"]):
    bot.handle_group({"chat": {"id": -100}, "message_id": 50 + i, "message_thread_id": 8, "from": {"id": 7}, "text": t}, st)
dels = [k["message_id"] for m, k in sent if m == "deleteMessage"]
notes = [k for m, k in sent if m == "sendMessage"]
if dels != [50, 51] or len(notes) != 1 or notes[0].get("message_thread_id") != 8 or "ворог" not in notes[0]["text"]:
    bad.append(("chat", sent))
sent.clear()
st["tmp_del"][0][2] = 0
bot.tmp_cleanup(st)
if [m for m, k in sent] != ["deleteMessage"] or st["tmp_del"]:
    bad.append(("cleanup", sent))
print("safety: all OK" if not bad else "safety: FAIL\n  " + "\n  ".join(map(str, bad)))
sys.exit(1 if bad else 0)
