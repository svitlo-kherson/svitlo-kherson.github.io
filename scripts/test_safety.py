"""War safety in the neighbours' chat: messages about strikes, explosions and drones, addresses of places where people gather,
and shared locations are removed; ordinary talk about light, water, sales stays. Run: python scripts/test_safety.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bot  # noqa: E402

TP = {"market": 10, "masters": 20, "jobs": 26, "light": 8, "util": 30, "pets": 14, "auto": 40}
WAR = ["Прилетіло на Шуменський", "был прилет на Северном", "Чути вибухи", "Взрыв в районе Таврийского", "Дрон летить на Корабели",
       "над Перекопською кружляє дрон", "Шахеди над містом", "КАБи по Острову", "Обстріл Корабельного району", "мінометний обстріл зранку",
       "бахнуло десь біля ринку", "Гупає з лівого", "виходи з лівого берега", "Працює ППО", "fpv над Житлоселищем", "ракета пролетіла"]
GATHER = ["Пункт незламності на Ушакова 45 працює до 20:00", "Укриття є в школі 20, приходьте", "Видача гуманітарки на Перекопській 10 о 9:00",
          "Завтра роздача хліба біля АТБ на Кулика", "черга за водою на вул. Садовій"]
OK = ["Перекопська 20, 2.3 — немає світла з 14:10", "Дали світло на Кулика 114", "Коли дадуть світло?", "Бахнув трансформатор на Ушакова, світла нема",
      "вибило автомат, лампочка вибухнула", "Продам павербанк 20000 мА·год, 800 грн", "немає води на Перекопській", "Де найближчий пункт незламності?",
      "Добрий день, сусіди!", "У нас немає світла третій день", "Хто знає, працює аптека?", "Купила ракетку для бадмінтону", "кабель розірвало вітром"]
# 30.12, points 1–3 (made-up phrases)
WAR += ["ракетна небезпека", "БПЛА над центром", "безпілотник над містом", "Мопед летить", "мопеди над Шуменським", "птичка висить над двором", "пташка кружляє над Островом",
        "удар по центру", "бьют по Острову", "стріляють з того берега", "стреляют", "молния упала во дворе", "прил ёт", "при.літ на острові", "п р и л і т",
        "пр1літ", "Рій fрv", "бахнув кабель і вибух на Шуменському", "вибух, генератор заглох", "чули? що це було?", "дуже гучно на Таврійському"]
MIL = ["Колона військових їде по Перекопській", "На Ушакова стоїть техніка ЗСУ", "Військові заселились у будинок на Садовій 5", "танк проехал по улице", "БТР біля школи 20",
       "наші хлопці стоять у дворі на Кулика 10", "антидронові сітки натягнули на Перекопській", "Сітки на дорозі вже повісили", "генератор ЗСУ стоїть біля лікарні",
       "волонтери привезли допомогу військовим на Садову 5", "військова частина на Садовій", "военные едут в сторону моста"]
DAMAGE = ["Пошкоджена підстанція на Садовій, ремонтують", "попали в подстанцию", "Подстанция горит на Садовой", "Приїхали ремонтні бригади на підстанцію",
          "Знищили будинок на Ушакова 5", "Згорів будинок після пожежі", "швидка і ДСНС працюють на Кулика", "рятувальники на Садовій 12", "поранені на Садовій", "є загиблі",
          "вибило вікна в домі", "пожежа на Садовій", "горить дім на Кулика"]
GATHER += ["Багато людей біля пошти на Ушакова 25", "Черга в банк на Ушакова 25", "эвакуация автобус в 9:00 от площади", "Зустрічаємось о 18 біля фонтану"]
GEO = ["46.6354, 32.6169", "46,63541 32,61690", "https://maps.app.goo.gl/x"]
TCKS = ["Перевіряють документи на мосту", "ТЦК стоять біля ринку, без документів не ходіть", "Блокпост і ТЦК ловлять на зупинці"]
OK += ["Горить світло в будинку на Садовій 5", "світло горить у школі", "Згорів холодильник, хто ремонтує?", "вдома згорів чайник", "у квартирі згорів автомат", "Дякуємо ЗСУ за захист!",
       "Слава ЗСУ", "військові, що стоять на захисті, дякуємо вам", "Де оформити військовий облік?", "пенсія військовим — які документи?", "Авіаторів, Військове містечко 12 немає світла",
       "Мопед не заводиться, що робити?", "стріляє в боці, який лікар?", "ударило струмом від розетки", "б'є струмом пральна машина", "Доброго ранку, раненько ви!",
       "Січових стрільців 10 немає світла", "Танкістів 5 — коли дадуть?", "ребята, привіт", "швидко дали світло на Кулика", "який телефон швидкої?", "черга 5.2 немає світла",
       "яка черга на Садовій 5?", "удар по кишені ці ціни", "вода дуже холодна", "сусіди гучно слухають музику", "збір грошей на ліки", "трансформатор згорів на Ушакова",
       "Дали воду о 14:30", "у нас 2.3, Перекопська 20", "застібка молнія зламалась", "магазин відкритий?", "вул.Садова 5 кв.3 немає світла", "а в 5 й є світло", "Кіт поранений, де ветеринар?", "компенсація за зруйновану квартиру куди?",
       "Ракетна 12 немає світла"]
# 30.12, evening: found by replaying the chat
OK += ["підкажіть підчергу за адресою вул. Садова 32а", "Яка черга за адресою Перекопська 20", "какая очередь за адресом ул. Садовая 5", "Черга за графіком 2.1 на вул. Садова 5, а світла немає",
       "Коли збираються дати світло на вул. Перекопській 20?", "Приехали энергетики, наши ребята молодцы"]
GATHER += ["Завтра збираємося на площі", "черга за хлібом біля магазину", "Збираються люди біля школи"]
MIL += ["Наші хлопці заїхали, стоять біля школи"]
# 01.01: what the check of 1 January found (made-up phrases)
MIL += ["За мостом стоїть наша техніка", "де наші стоять, знає хтось?"]
WAR += ["де було гучно?", "Громко было сейчас", "чути було сильно на Таврійському", "гул над містом", "Летить щось над Таврійським"]
DAMAGE += ["Всё в дыму на Острове"]
GATHER += ["завтра збираємось на площі о 12"]
CRIT = ["Генератор стоїть в лікарні на Кримській", "насосна станція без світла", "Водоканал без світла, води нема", "У лікарні нема світла", "больница на генераторе"]
OK += ["у нас біля лікарні нема світла, 4.3", "Який номер водоканалу?", "Продам генератор, 9000 грн", "Генератор у квартирі вмикати не можна?", "Котельня не гріє, холодно в будинку",
       "немає світла, як записатися в лікарню?", "наша вулиця без світла", "де наші сусіди з 4.3?", "Яка черга за адресою Кримська 20?"]
bad = []
for name, texts in (("crit", CRIT), ("mil", MIL), ("damage", DAMAGE), ("geo", GEO), ("tck", TCKS)):
    for t in texts:
        k = bot.war_kind({"text": t}, TP)
        if not k or name in ("geo", "mil", "crit") and k != name:
            bad.append((name, t, k))
if bot.war_kind({"text": "ось", "quote": {"text": "Прилетіло на Шуменський"}}, TP) != "war":
    bad.append("quoted text")
if bot.war_kind({"text": "Продам іграшковий танк", "message_thread_id": 10}, TP) or bot.war_kind({"text": "Продам мопед, 9000 грн", "message_thread_id": 10}, TP):
    bad.append("ads")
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
if dels != [50, 51] or len(notes) != 1 or notes[0].get("message_thread_id") != 8 or "воєнного стану" not in notes[0]["text"]:
    bad.append(("chat", sent))
sent.clear()
st["tmp_del"][0][2] = 0
bot.tmp_cleanup(st)
if [m for m, k in sent] != ["deleteMessage"] or st["tmp_del"]:
    bad.append(("cleanup", sent))
# 30.12: an edited message is checked too, without answers; photos stay only in «Продам» and «Тварини»; every kind has its note
for m, gone in ((dict(text="Прилетіло на Шуменський"), 1), (dict(text="привіт, сусіди"), 0), (dict(photo=[{}]), 1), (dict(photo=[{}], message_thread_id=10), 0)):
    sent.clear()
    st = {"mk": [[70, 0, "x", False]]}
    bot.handle_edit({"chat": {"id": -100, "type": "supergroup"}, "message_id": 70, "message_thread_id": 8, "from": {"id": 7}, **m}, st)
    if [k["message_id"] for x, k in sent if x == "deleteMessage"] != [70] * gone or bool(st["mk"]) == bool(gone) or not gone and sent:
        bad.append(("edit", m, sent[:]))
seen = []
bot.handle_edit = lambda m, st: seen.append(m)
bot.api = lambda m, **k: ([{"update_id": 1, "edited_message": {"chat": {"id": -1, "type": "supergroup"}}}] if m == "getUpdates" and "edited_message" in k["allowed_updates"] else
                          sent.append((m, k)) or {"message_id": 1})
bot.serve({"offset": 0}, 0)
if not seen:
    bad.append("edited_message is not asked for or not handled")
for th, cap, gone in ((8, "", 1), (None, "", 1), (10, "", 0), (14, "", 0), (None, "Продам шафу", 0), (20, "ремонт", 1)):
    if bot.photo_off({"photo": [{}], "caption": cap, **({"message_thread_id": th} if th else {})}, dict(TP, move_ads=True)) != bool(gone):
        bad.append(("photo", th, cap))
for k in ("war", "mil", "damage", "gather", "tck", "crit", "geo", "photo", "audio"):
    if not bot.SAFE_NOTE.get(k):
        bad.append(("note", k))
# 01.01.2027: «Про сайт» promises that the consequences of strikes and the work of the power crews are not shown — the same rules on the site (WARRX, BROKENRX)
for kd, text, want in (("heat", "Надійшла допомога жителям, які внаслідок пошкодження ТЕЦ лишилися без опалення. Маємо 1000 пакунків.", "Маємо 1000 пакунків."),
                       ("water", "Через пошкодження труби немає води на Ушакова.", "Через пошкодження труби немає води на Ушакова."),
                       ("power", "У громаді перебої зі світлом. Фахівці з’ясовують причини.", "У громаді перебої зі світлом.")):
    if bot.city_text({"kind": kd, "text": text}) != want:
        bad.append(("city_text", kd, bot.city_text({"kind": kd, "text": text})))
print("safety: all OK" if not bad else "safety: FAIL\n  " + "\n  ".join(map(str, bad)))
sys.exit(1 if bad else 0)
