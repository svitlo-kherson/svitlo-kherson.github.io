#!/usr/bin/env python3
"""Create the topics of the neighbours' chat and pin a short, friendly rule in each (run from GitHub Actions)."""
import json, os, sys, urllib.error, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOPICS = ROOT / "scripts" / "topics.json"
TOK = os.environ.get("TELEGRAM_TOKEN", "").strip()
SITE = "https://svitlo-kherson.github.io/"

# (key, name, icon colour from the allowed Telegram set, pinned rule)
PLAN = [
    ("news", "Новини міста", 16749490,
     "📢 <b>Новини міста</b>\n\nТут — термінові новини про світло, воду, газ і зміни графіка. Писати сюди може тільки адміністрація; обговорюйте в «💡 Світло»."),
    ("light", "Світло: де є, де немає", 16766590,
     "💡 <b>Світло: де є, де немає</b>\n\nПишіть коротко: <b>підчерга + що сталося</b>.\n"
     "Наприклад: «2.3 — немає світла» або «2.3 — дали».\n\n"
     "🏠 Номер будинку тут не пишіть, його бачать усі: бот прибере таке повідомлення й назве вашу підчергу.\n"
     f"📅 Не знаєте підчергу? Знайдіть за адресою на сайті {SITE} або напишіть адресу боту в особисті: @svitlokherson_bot\n"
     "🔌 Немає світла не за графіком? Натисніть у боті @svitlokherson_bot свою підчергу — коли повідомить багато сусідів, сайт покаже це всім.\n\n"
     "ℹ️ Ми не Херсонобленерго — світло не вимикаємо, а збираємо графік і повідомлення сусідів. "
     "Заявка про аварію: <b>1549</b> або <b>(0552) 48-06-20</b>."),
    ("util", "Вода, тепло, газ", 7322096,
     "💧 <b>Вода, тепло, газ</b>\n\nПишіть коротко: <b>вулиця (без номера будинку) — що сталося</b>.\nНаприклад: «Перекопська — немає води», «Ушакова — дали опалення».\n\n"
     "Бот підкаже, куди дзвонити, і порахує, скільки сусідів без води, тепла чи газу. Адрес у підсумку не показує.\n\n"
     "🛡 Про прильоти, вибухи й пошкодження тут не пишемо: під час воєнного стану так безпечніше для всіх.\n\n"
     "📞 Водоканал 066 040 01 32 · Тепло 067 174 88 42 · Херсонгаз 050 396 75 10 · запах газу 104"),
    ("warm", "Як зарядитися й зігрітися", 16766590,
     "🔋 <b>Як зарядитися й зігрітися</b>\n\n📍 Пункти незламності — на офіційній мапі в застосунку <b>Дія</b> (працює й без інтернету).\n"
     "☎️ Гаряча лінія Херсонської ОВА: <b>0 800 101 102</b>.\n\n"
     "🛡 Адрес пунктів незламності, укриттів і місць, де збираються люди, у чаті не пишемо: під час воєнного стану так безпечніше для всіх. "
     "Тому тема лише для читання; питання — у «💬 Загальне»."),
    ("market", "Оголошення", 7322096,
     "🛒 <b>Оголошення сусідів</b>\n\nПродам · куплю · обміняю · віддам · оренда · попутки · загубилися чи знайшлися тварини.\n\n"
     "Одне оголошення — одне повідомлення:\n"
     "<b>Що:</b> павербанк 20 000 мА·год\n<b>Ціна:</b> 800 грн, обмін або віддам\n<b>Район:</b> Шуменський\n<b>Контакт:</b> пишіть в особисті\n\n"
     "🏠 Оренда: здам чи шукаю, кімнат, район, ціна.\n"
     "🚗 Попутка: звідки й куди, коли, скільки місць.\n"
     "🐾 Тварини: прикмети, район, коли бачили.\n\n"
     "📷 Фото можна, але без вулиць і будинків.\n"
     "🚫 <b>Гуманітарну допомогу не продаємо</b> — за це кримінальна відповідальність (ст. 201-2 ККУ). Її можна лише віддати.\n"
     "🚫 Без посилань на сайти й канали і без повторів частіше ніж раз на день. Бот видаляє спам.\n\n"
     "📣 Щовечора кілька свіжих оголошень бачать і в каналі @svitlokherson."),
    ("help", "🤝 Допомога сусідам", 9367192,
     "🤝 <b>Допомога сусідам</b>\n\nПотрібна допомога або можете допомогти: зарядити телефон, принести воду, підвезти, посидіти з літньою людиною.\n\n"
     "Пишіть: <b>що потрібно + район + як зв’язатися</b>.\n\n"
     "☎️ Екстрено — 112. Аварія світла — Херсонобленерго (0552) 48-06-20."),
    ("pets", "🐾 Загубилися / знайшлися тварини", 16749490,
     "🐾 <b>Загубилися / знайшлися тварини</b>\n\nФото, район, коли бачили, як зв’язатися. Поділіться з сусідами — так знаходять найшвидше 💛"),
    ("masters", "Майстри й послуги", 16478047,
     "🔧 <b>Майстри й послуги</b>\n\nЕлектрик, сантехнік, ремонт техніки, генераторів, перевезення.\n\n"
     "<b>Шукаю:</b> що потрібно + район\n<b>Пропоную:</b> що вмію + район + ціна. Телефон — в особисті, не в чаті.\n\n"
     "Одне оголошення на день. Без посилань — бот видаляє."),
    ("rent", "🏠 Оренда житла", 9367192,
     "🏠 <b>Оренда житла</b>\n\n<b>Здам / Шукаю</b> · кімнат · район · ціна · чи є генератор/укриття поруч · контакт.\n\n"
     "Одне оголошення на день. Без посилань і агентств-спамерів."),
    ("ride", "🚗 Попутки й підвезти", 7322096,
     "🚗 <b>Попутки й підвезти</b>\n\n<b>Звідки → куди · коли · скільки місць · контакт</b>.\nНаприклад: «Херсон → Миколаїв, завтра 8:00, 2 місця»."),
    ("jobs", "Робота", 16766590,
     "💼 <b>Робота</b>\n\nВакансії й пошук роботи в Херсоні: що за робота · район · оплата · контакт.\n"
     "Офіційні вакансії міста — на сайті svitlo-kherson.github.io (блок «Вакансії»).\n\n"
     "🚫 «Робота вдома», «легкі гроші», криптосхеми — видаляються."),
    ("docs", "📄 Пенсії, виплати, документи", 9367192,
     "📄 <b>Пенсії, виплати, документи</b>\n\nПитайте про пенсію, субсидію, виплати переселенцям, паспорт і ID-картку, довідки, податки, роботу.\n"
     "Пишіть просто, як є: «Де оформити субсидію?», «Як отримувати пенсію на пошті?»\n\n"
     "🤖 Бот одразу підкаже телефон, куди звернутися, а сусіди — як це було в них.\n\n"
     "🔒 Не пишіть тут номер паспорта, ІПН, картки чи пенсійного посвідчення — ніколи і нікому."),
    ("school", "🎒 Діти й школа", 13338331,
     "🎒 <b>Діти й школа</b>\n\nОнлайн-уроки, гуртки, поради батькам і бабусям-дідусям.\n\n"
     "📚 <b>Як вчитися, коли немає світла</b>\n"
     "• Подивіться графік своєї підчерги на тиждень і плануйте уроки на години зі світлом: svitlo-kherson.github.io\n"
     "• Коли світло є — завантажте завдання й відео наперед, зарядіть телефон і павербанк.\n"
     "• Пропустили урок через світло чи тривогу — напишіть учителю: майже завжди можна надіслати завдання пізніше.\n"
     "• Телефон — у режим енергозбереження, яскравість менше.\n"
     "• Тривога — спершу укриття, урок почекає.\n\n"
     "🔒 Не публікуйте фото дітей, номер школи й класу — бережімо дітей."),
    ("auto", "🚙 Авто: ремонт і поради автоелектрика", 16478047,
     "🚙 <b>Авто: ремонт і поради автоелектрика</b>\n\nПитайте й радьте: не заводиться, сів акумулятор, проводка, генератор, стартер, світло, прикурити, "
     "як живити роутер чи телефон від машини, де нормальне СТО.\n\n"
     "Пишіть: <b>марка · рік · двигун · що сталося</b>.\nНаприклад: «Ланос 2008, 1.5 — зранку не заводиться, стартер ледве крутить».\n\n"
     "🤖 На питання про акумулятор, прикурювання й живлення від авто бот одразу підкаже коротку пам’ятку.\n"
     "🔧 Пропонуєте ремонт — можна, одне оголошення на день, без посилань.\n\n"
     "🛡 Не пишемо про блокпости, техніку військових, рух дронів і обстріли доріг: під час воєнного стану так безпечніше для всіх."),
    ("meet", "👋 Знайомства й дружба", 16749490,
     "👋 <b>Знайомства й дружба</b> · 18+\n\nПознайомитися з сусідами, знайти друзів, компанію для прогулянок, шахів, риболовлі чи просто поговорити.\n\n"
     "Напишіть про себе: <b>ім’я · вік · район · що любите · кого шукаєте</b>.\n"
     "Наприклад: «Олена, 45, Таврійський. Люблю сад і кіно, шукаю подруг для прогулянок».\n\n"
     "🔒 Номер телефону, адресу й місце зустрічі тут не пишіть — домовляйтеся в особистих.\n"
     "⚠️ Новий знайомий просить гроші, номер картки, код з SMS чи перейти за посиланням — це шахраї.\n"
     "🚫 Без непристойного, реклами й посилань — бот видаляє."),
    ("ideas", "🛠 Ідеї, побажання, помилки", 9367192,
     "🛠 <b>Ідеї, побажання, помилки</b>\n\nТут пишіть розробнику сайту й бота «Світло Херсон»:\n"
     "• чого не вистачає, що додати чи змінити;\n"
     "• пошук не знайшов вашу вулицю чи будинок — напишіть, як саме шукали;\n"
     "• щось показано неправильно: підчерга, години, телефон;\n"
     "• будь-що, що зробить сервіс зручнішим.\n\n"
     "Кожне повідомлення тут бачить розробник 💛 Номер будинку й телефон тут не пишіть: адресу надішліть боту в особисті."),
    ("talk", "💬 Балачки", 13338331,
     "💬 <b>Балачки</b>\n\nПросто поговорити з сусідами. Будьмо чемними: без сварок, політики й образ. Реклама й посилання — видаляються."),
]
GENERAL = ("👋 <b>Вітаємо в чаті сусідів «Світло Херсон»!</b>\n\n"
           "💬 <b>Тут, у «Загальному»</b> — питання, допомога й просто поговорити. Немає світла? Пишіть у «💡 Світло»: бот скаже, це за графіком чи аварія.\n\n"
           "Оголошення — у темах (бот сам перенесе, якщо напишете тут):\n"
           "🛒 Оголошення (продам, оренда, попутки, тварини) · 🔧 Майстри · 💼 Робота · 💧 Вода, тепло, газ\n\n"
           "🤝 Потрібна допомога чи порада — пишіть просто тут. Ідеї й помилки — боту @svitlokherson_bot\n\n"
           f"📅 Графік відключень за адресою: {SITE}\n"
           "📣 Термінові новини — у каналі @svitlokherson\n\n"
           "🙏 Запросіть сусідів і рідних — що більше нас, то точніше видно, де немає світла.\n"
           "Без реклами, спаму й сварок — бот видаляє такі повідомлення.\n"
           "\n🛡 <b>Під час воєнного стану тут не пишемо:</b>\n"
           "• про прильоти, вибухи, дрони, пошкодження й роботу рятувальників;\n"
           "• про військових, техніку, блокпости, ТЦК і захисні сітки;\n"
           "• адреси укриттів, пунктів незламності й місць, де збираються люди.\n"
           "📷 Фото — лише в темі «Оголошення», без вулиць і будинків.\n"
           "🤐 Без лайки, образ, голосових і відео.\n"
           "Бот прибирає такі повідомлення, навіть виправлені. Потрібна допомога — 112.")


# 27.12: people write in General — it becomes «Загальне», five quiet topics are closed (history stays, the bot posts their things in General)
GENERAL_NAME = "Загальне: питання, балачки"       # 30.12, the owner's choice: the light has its own topic
# 30.12, 21:50: names without an emoji (Telegram drew «?» for it in the bubble), the emoji is the topic's icon. Bots may use only Telegram's own set
# (run the workflow with recover=icons to see it); it has no water, so «Вода, тепло, газ» keeps the bubble with its first letter
ICONS = {"news": "📣", "light": "💡", "market": "🛒", "masters": "🏠", "jobs": "💼", "warm": "⚡"}
SERVICE_V12 = [6058, 6068, 6079, 6098, 6556, 6557]       # «закріпив», «тему закрито/перейменовано» of 30.12, each looked at on t.me; the ones that open a topic stay
CLOSE_V3 = ["talk", "meet", "school", "docs", "auto"]
# 30.12: 18 topics → 8. The owner chose to delete the nine where people wrote 0–2 messages in 16 days; «Балачки» is only closed, its history stays
GONE_V8 = ["help", "pets", "rent", "ride", "auto", "docs", "ideas", "school", "meet"]
CHANNEL_NAME = "Світло Херсон · місто щодня"
CHANNEL_ABOUT = ("Щодня: світло, погода, транспорт, місто, робота.\n\n"
                 "📅 Графік за адресою: svitlo-kherson.github.io\n💬 Чат: @svitlo_kherson_chat\n🤖 Немає світла? @svitlokherson_bot\n\n"
                 "ℹ️ Неофіційний канал, робить один Херсонець у вільний час. Це не ХМВА і не Херсонобленерго.")
CLOSE_NOTE = ("🔒 <b>Тему закрито, щоб усе було в одному місці.</b>\n\n"
              "Пишіть, будь ласка, у «💬 Загальне» — там вас побачать більше сусідів. Бот і там підкаже телефони й відповість 💛")


def service(chat_name, mid):
    """Is this message a service one («тему перейменовано»)? By its public page; when in doubt — no: a person's message must not be deleted."""
    try:
        with urllib.request.urlopen(f"https://t.me/{chat_name}/{mid}?embed=1&mode=tme", timeout=15) as r:
            page = r.read().decode("utf-8", "replace")
    except OSError:
        return False
    return "Service message" in page and "tgme_widget_message_text" not in page


def call(m, **p):
    if "text" in p:
        p.setdefault("parse_mode", "HTML")
        p.setdefault("link_preview_options", {"is_disabled": True})
    data = urllib.parse.urlencode({k: json.dumps(v, ensure_ascii=False) if isinstance(v, (list, dict)) else v
                                   for k, v in p.items()}).encode()
    import time
    res = {}
    for attempt in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(f"https://api.telegram.org/bot{TOK}/{m}", data=data), timeout=30) as r:
                res = json.loads(r.read().decode())
            break
        except urllib.error.HTTPError as e:
            res = json.loads(e.read().decode() or "{}")
            break
        except Exception as e:  # noqa: BLE001  (connection reset etc. — try again)
            print(m, "мережа:", e, "— ще раз")
            time.sleep(3 + attempt * 3)
    print(m, "OK" if res.get("ok") else res.get("description"))
    return res


def main():
    if not TOK:
        sys.exit("Немає секрету TELEGRAM_TOKEN")
    links = json.loads((ROOT / "scripts" / "links.json").read_text(encoding="utf-8"))
    name = links.get("chat", "").rstrip("/").split("/")[-1]
    chat = "@" + name
    info = call("getChat", chat_id=chat).get("result", {})
    me = call("getMe")["result"]
    mem = call("getChatMember", chat_id=chat, user_id=me["id"]).get("result", {})
    print("чат:", info.get("title"), "| теми ввімкнені:", info.get("is_forum"),
          "| прив’язаний канал:", info.get("linked_chat_id"), "| бот може керувати темами:", mem.get("can_manage_topics"), "| закріплювати:", mem.get("can_pin_messages"))
    try:
        done = json.loads(TOPICS.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        done = {}
    if not info.get("is_forum"):
        print("\n⚠️ У чаті не ввімкнені «Теми». Чат → ✏️ → «Теми» (Topics) → увімкнути. Потім запустіть ще раз.")
        if not done.get("general"):
            r = call("sendMessage", chat_id=chat, text=GENERAL)
            if r.get("ok"):
                call("pinChatMessage", chat_id=chat, message_id=r["result"]["message_id"], disable_notification=True)
                done["general"] = r["result"]["message_id"]
        TOPICS.write_text(json.dumps(done, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        return
    if os.environ.get("RECOVER") == "icons":            # only look: which topic icons Telegram offers
        print("значки:", " ".join(x.get("emoji", "") for x in call("getForumTopicIconStickers").get("result", [])))
        return
    save = lambda: TOPICS.write_text(json.dumps(done, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    lost = [k for k in os.environ.get("RECOVER", "").split(",") if k and not done.get(k)]
    if lost:            # topics a crashed run created but did not save: find them (reopen on an open topic changes nothing)
        start = max([v for v in done.values() if isinstance(v, int)] + [1]) + 1
        found = []
        for tid in range(start, start + 40):
            r = call("reopenForumTopic", chat_id=chat, message_thread_id=tid)
            if r.get("ok") or "TOPIC_NOT_MODIFIED" in str(r.get("description")):
                found.append(tid)
        print("знайдено тем:", found)
        for k, tid in zip(lost, found):
            done[k] = tid
            call("pinChatMessage", chat_id=chat, message_id=tid + 1, disable_notification=True)
        save()
    for key, title, color, rule in PLAN:
        if done.get(key):
            print("вже є:", title)
            continue
        r = call("createForumTopic", chat_id=chat, name=title, icon_color=color)
        if not r.get("ok"):
            continue
        tid = r["result"]["message_thread_id"]
        done[key] = tid
        save()
        m = call("sendMessage", chat_id=chat, message_thread_id=tid, text=rule)
        if m.get("ok"):
            call("pinChatMessage", chat_id=chat, message_id=m["result"]["message_id"], disable_notification=True)
        if key == "warm":                  # official info only: read-only from the start
            call("closeForumTopic", chat_id=chat, message_thread_id=tid)
    if not done.get("general"):
        r = call("sendMessage", chat_id=chat, text=GENERAL)
        if r.get("ok"):
            call("pinChatMessage", chat_id=chat, message_id=r["result"]["message_id"], disable_notification=True)
            done["general"] = r["result"]["message_id"]
    if done.get("news") and not done.get("news_closed"):
        if call("closeForumTopic", chat_id=chat, message_thread_id=done["news"]).get("ok"):
            done["news_closed"] = True
    # safety (v2): no addresses of places where people gather; «🏪 Що працює» removed, «🔋» read-only with official info only
    if done.get("open") and not done.get("open_removed"):
        r = call("deleteForumTopic", chat_id=chat, message_thread_id=done["open"])
        if r.get("ok") or "TOPIC_ID_INVALID" in str(r.get("description")):
            done.pop("open", None)
            done["open_removed"] = True
            save()
    rules = {k: (t, rule) for k, t, _, rule in PLAN}
    if not done.get("safety_v2"):
        for k in ("util", "warm"):
            if not done.get(k):
                continue
            if k == "warm":
                call("editForumTopic", chat_id=chat, message_thread_id=done[k], name=rules[k][0])
                call("closeForumTopic", chat_id=chat, message_thread_id=done[k])
            r = call("editMessageText", chat_id=chat, message_id=done[k] + 1, text=rules[k][1])     # the rule pinned right after the topic was made
            print("правило", k, "оновлено" if r.get("ok") else r.get("description"))
        if done.get("general"):
            call("editMessageText", chat_id=chat, message_id=done["general"], text=GENERAL)
        done["safety_v2"] = True
        save()
    import hashlib
    gh = hashlib.sha256(GENERAL.encode()).hexdigest()[:12]
    if done.get("general") and done.get("general_h") != gh:
        r = call("editMessageText", chat_id=chat, message_id=done["general"], text=GENERAL)
        if r.get("ok") or "not modified" in str(r.get("description")):
            done["general_h"] = gh
            save()
    if not done.get("v3"):
        call("editGeneralForumTopic", chat_id=chat, name=GENERAL_NAME)
        closed = []
        for k in CLOSE_V3:
            if not done.get(k):
                continue
            call("sendMessage", chat_id=chat, message_thread_id=done[k], text=CLOSE_NOTE, disable_notification=True)
            r = call("closeForumTopic", chat_id=chat, message_thread_id=done[k])
            if r.get("ok") or "NOT_MODIFIED" in str(r.get("description")):
                closed.append(k)
        if done.get("light"):
            r = call("editMessageText", chat_id=chat, message_id=done["light"] + 1, text=rules["light"][1])
            print("правило light", "оновлено" if r.get("ok") else r.get("description"))
        done["closed"], done["move_ads"], done["v3"] = closed, True, True
        save()
    if done.get("v3") and not done.get("v4"):
        # 27.12, 15:20: the owner reopened «Балачки», «Пенсії», «Авто» — their «тему закрито» notes go, the bot posts there again
        for mid in (3983, 3985):          # the notes in «Пенсії» and «Авто» (the one in «Балачки» was already removed by hand)
            call("deleteMessage", chat_id=chat, message_id=mid)
        done["closed"] = [k for k in done.get("closed", []) if k in ("school", "meet")]
        done["v4"] = True
        save()
    if done.get("market") and not done.get("v5"):
        # 27.12: exchange is welcome, humanitarian aid is never sold — the pinned rule of «Продам · Обміняю» says so
        r = call("editMessageText", chat_id=chat, message_id=done["market"] + 1, text=rules["market"][1])
        print("правило market", "оновлено" if r.get("ok") or "not modified" in str(r.get("description")) else r.get("description"))
        if r.get("ok") or "not modified" in str(r.get("description")):
            done["v5"] = True
            save()
    if not done.get("v6"):
        # 28.12, 03:17: the owner approved deleting the bot's night «схоже на аварію» posts (1.2, 5.2, 5.3) — the whole city was dark
        for mid in (4399, 4423, 4432):
            r = call("deleteMessage", chat_id=chat, message_id=mid)
            print("видалено", mid, "OK" if r.get("ok") else r.get("description"))
        done["v6"] = True
        save()
    if done.get("rent") and not done.get("v7"):
        # 30.12: photos only in «Продам» and «Тварини» — «Оренда» no longer asks for them
        r = call("editMessageText", chat_id=chat, message_id=done["rent"] + 1, text=rules["rent"][1])
        print("правило rent", "оновлено" if r.get("ok") or "not modified" in str(r.get("description")) else r.get("description"))
        if r.get("ok") or "not modified" in str(r.get("description")):
            done["v7"] = True
            save()
    if done.get("market") and not done.get("v8"):
        ok = lambda r: r.get("ok") or "not modified" in str(r.get("description")).lower() or "NOT_MODIFIED" in str(r.get("description"))  # noqa: E731
        named = ok(call("editForumTopic", chat_id=chat, message_thread_id=done["market"], name=rules["market"][0]))
        ruled = ok(call("editMessageText", chat_id=chat, message_id=done["market"] + 1, text=rules["market"][1]))
        if done.get("warm"):
            call("editMessageText", chat_id=chat, message_id=done["warm"] + 1, text=rules["warm"][1])
        if named and ruled:                  # the new home is ready — only then the old topics go
            gone = done.setdefault("gone", [])
            for k in GONE_V8:
                if k in gone or not done.get(k):
                    continue
                r = call("deleteForumTopic", chat_id=chat, message_thread_id=done[k])
                if r.get("ok") or "TOPIC_ID_INVALID" in str(r.get("description")):
                    gone.append(k)
                    save()
            if done.get("talk") and "talk" not in done.get("closed", []):
                call("sendMessage", chat_id=chat, message_thread_id=done["talk"], text=CLOSE_NOTE, disable_notification=True)
                if ok(call("closeForumTopic", chat_id=chat, message_thread_id=done["talk"])):
                    done["closed"] = done.get("closed", []) + ["talk"]
            done["closed"] = sorted(set(done.get("closed", [])) | {k for k in gone if k not in ("rent", "ride", "pets")})
            done["v8"] = len(gone) == len(GONE_V8) and "talk" in done["closed"]
        save()
    if done.get("v8") and not done.get("v9") and done.get("talk"):
        # 30.12, evening: the owner chose to delete the closed «Балачки» with its messages (Telegram can hide only General)
        r = call("deleteForumTopic", chat_id=chat, message_thread_id=done["talk"])
        if r.get("ok") or "TOPIC_ID_INVALID" in str(r.get("description")):
            done["gone"] = done.get("gone", []) + ["talk"]
            done["v9"] = True
            save()
    if done.get("v9") and not done.get("v10"):
        # 30.12, 21:37: the owner chose to part the topics — General without «світло» in its name, «Новини» read-only again (it was found open)
        ok = lambda r: r.get("ok") or "not modified" in str(r.get("description")).lower() or "NOT_MODIFIED" in str(r.get("description"))  # noqa: E731
        a = ok(call("editGeneralForumTopic", chat_id=chat, name=GENERAL_NAME))
        b = ok(call("closeForumTopic", chat_id=chat, message_thread_id=done["news"]))
        print("v10: назва", bool(a), "новини закрито", bool(b))
        done["v10"] = bool(a and b)
        save()
    if done.get("v10") and not done.get("v11"):
        # 30.12, 21:43: the owner approved the new pinned rule of «Майстри» (the one of General goes by its hash above)
        r = call("editMessageText", chat_id=chat, message_id=done["masters"] + 1, text=rules["masters"][1])
        print("v11: правило masters", "оновлено" if r.get("ok") else r.get("description"))
        done["v11"] = bool(r.get("ok") or "not modified" in str(r.get("description")).lower())
        save()
    if done.get("v11") and not done.get("v12"):
        # 30.12, 21:53: icons, «Новини міста» and «Оголошення» (the owner's yes), then the traces of it go from the list of topics
        ok = lambda r: r.get("ok") or "not modified" in str(r.get("description")).lower() or "NOT_MODIFIED" in str(r.get("description"))  # noqa: E731
        ids = {x.get("emoji", "").replace("\ufe0f", ""): x.get("custom_emoji_id") for x in call("getForumTopicIconStickers").get("result", [])}
        good = [ok(call("editGeneralForumTopic", chat_id=chat, name=GENERAL_NAME))]
        for k in ("news", "light", "util", "warm", "market", "masters", "jobs"):
            icon = ids.get(ICONS.get(k))
            good.append(ok(call("editForumTopic", chat_id=chat, message_thread_id=done[k], name=rules[k][0], **({"icon_custom_emoji_id": icon} if icon else {}))))
            print("v12:", k, bool(good[-1]), "значок" if icon else "без значка")
        good.append(ok(call("editMessageText", chat_id=chat, message_id=done["news"] + 1, text=rules["news"][1])))
        probe = call("sendMessage", chat_id=chat, text="🔧", disable_notification=True)
        if probe.get("ok"):
            last = probe["result"]["message_id"]
            call("deleteMessage", chat_id=chat, message_id=last)
            import time
            time.sleep(3)
            name = info.get("username")
            for mid in SERVICE_V12 + list(range(last - 20, last)):
                if name and service(name, mid):
                    print("v12: службове", mid, bool(call("deleteMessage", chat_id=chat, message_id=mid).get("ok")))
        done["v12"] = all(good)
        save()
    if done.get("v12") and not done.get("v13"):          # the pins of the morning of 31.12; from now on bot.hide_pinned does it
        for mid in (6650, 6653, 6655):
            if info.get("username") and service(info["username"], mid):
                print("v13: службове", mid, bool(call("deleteMessage", chat_id=chat, message_id=mid).get("ok")))
        done["v13"] = True
        save()
    if done.get("v13") and not done.get("v14"):
        # 01.01: a house number does not stay in the chat — the pinned rule of «Світло» asked for one (the owner's yes)
        r = call("editMessageText", chat_id=chat, message_id=done["light"] + 1, text=rules["light"][1])
        print("v14: правило light", "оновлено" if r.get("ok") else r.get("description"))
        done["v14"] = bool(r.get("ok") or "not modified" in str(r.get("description")).lower())
        save()
    if done.get("v14") and not done.get("v15"):
        # 01.01: the owner's calmer wording of why no addresses («під час воєнного стану так безпечніше»); General goes by its hash above
        good = []
        for k in ("util", "warm"):
            r = call("editMessageText", chat_id=chat, message_id=done[k] + 1, text=rules[k][1])
            good.append(bool(r.get("ok") or "not modified" in str(r.get("description")).lower()))
            print("v15: правило", k, "оновлено" if r.get("ok") else r.get("description"))
        done["v15"] = all(good)
        save()
    if not done.get("channel_v1"):
        ch = "@" + links["channel"].rstrip("/").split("/")[-1]
        same = lambda r: r.get("ok") or "not modified" in str(r.get("description")).lower()  # noqa: E731
        a = same(call("setChatTitle", chat_id=ch, title=CHANNEL_NAME))
        b = same(call("setChatDescription", chat_id=ch, description=CHANNEL_ABOUT))
        done["channel_v1"] = bool(a and b)
        save()
    if not done.get("channel_v2"):
        # 01.01.2027: the channel says it is not official (the owner's yes)
        r = call("setChatDescription", chat_id="@" + links["channel"].rstrip("/").split("/")[-1], description=CHANNEL_ABOUT)
        print("channel_v2: опис каналу", "оновлено" if r.get("ok") else r.get("description"))
        done["channel_v2"] = bool(r.get("ok") or "not modified" in str(r.get("description")).lower())
        save()
    if not done.get("channel_v3"):
        # 01.01.2027: one Khersoner makes it (the owner's words)
        r = call("setChatDescription", chat_id="@" + links["channel"].rstrip("/").split("/")[-1], description=CHANNEL_ABOUT)
        print("channel_v3: опис каналу", "оновлено" if r.get("ok") else r.get("description"))
        done["channel_v3"] = bool(r.get("ok") or "not modified" in str(r.get("description")).lower())
        save()
    # members: may write, send photos and videos, invite; may NOT send voice/audio/round videos/files (spam, other people's
    # recordings, wartime safety), create topics, pin, change the chat, send polls or link previews
    call("setChatPermissions", chat_id=chat, use_independent_chat_permissions=True, permissions={
        "can_send_messages": True, "can_send_audios": False, "can_send_documents": False, "can_send_photos": True,
        "can_send_videos": False, "can_send_video_notes": False, "can_send_voice_notes": False, "can_send_polls": False,
        "can_send_other_messages": True, "can_add_web_page_previews": False, "can_change_info": False,
        "can_invite_users": True, "can_pin_messages": False, "can_manage_topics": False})
    TOPICS.write_text(json.dumps(done, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("\nГотово:", done)


if __name__ == "__main__":
    main()
