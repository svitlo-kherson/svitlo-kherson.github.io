"""«Оголошення» (30.12.2026, chosen by the owner): sell, give away, need a master. A person writes to the bot, the owner checks, and only then
the notice appears on oholoshennia.html. No addresses, phones, names or links in it: people answer through the bot, and the answer goes
only to the author. The author or the owner takes a notice off with one tap; after 30 days it goes by itself.

Links: t.me/BOT?start=ogo — a new notice; ?start=og_ID — answer to one. Buttons «og:…» — see tap().
bot.json → "adv" (encrypted, bot.PRIVATE): {"n": last number, "ads": {id: {k, t, a: person, c: encrypted chat id, s: draft|owner|on, d, at}},
"w": {person: what the bot waits for}, "ban": [persons], "day": {"d": date, person: count}}. notices.json — what the site shows, nothing about the authors."""
import datetime
import html
import json
import re
import time
from pathlib import Path

ON = True
OUT = Path(__file__).resolve().parent.parent / "notices.json"
KINDS = {"sell": ("🛒", "Продам"), "give": ("🎁", "Віддам"), "master": ("🔧", "Шукаю майстра")}
MIN, MAX, KEEP, WAIT = 15, 300, 30, 1800           # letters, letters, days on the site, seconds the bot waits for the text
MINE, PER_DAY, ANSWERS = 3, 3, 8                   # one person: notices at a time, sent a day, answers a day
STREET = re.compile(r"(?<!\w)(?:вул|вулиц\w*|ул|улиц\w*|просп\w*|пров|провул\w*|переул\w*|бульв\w*|бул|шосе|шоссе)(?:\.|\s)\s*[«\"]?[А-ЯІЇЄҐа-яіїєґ]|(?<!\w)(?:кв|квартира|буд|будинок|під[’'ʼ]?їзд|поверх)\.?\s*№?\s*\d+|"
                    r"[А-ЯІЇЄҐ][а-яіїєґ’'ʼ-]{2,}(?:ськ|цьк|зьк|ов|ев|єв)\w{1,3}\s*,?\s*\d{1,3}\s?[а-гА-Г]?(?![\w\d]|\s*(?:грн|₴|кг|см|мм|м|шт|л|розмір\w*|р|рок\w*)(?!\w))")
CONTACT = re.compile(r"https?://|www\.|t\.me/|@\w{3,}|(?:\+?38)?[\s(-]*0\d{2}[\s)-]*\d{2,3}[\s-]*\d{2}[\s-]*\d{2,3}|\w+\.(?:com|ua|net|org)(?!\w)", re.I)
MONEY = re.compile(r"(?<!\w)(?:передопл|предопл|аванс(?:ом|у|ы|и|а)?(?!\w)|CVV|крипт|ставк|казино|збро[яюїє]|патрон(?:и|ів|ы|ов)(?!\w)|наркот|тютюн|сигарет|алкогол|самогон|"
                   r"лік(?:и|ів|ами)(?!\w)|лекарств|таблетк)", re.I)       # whole words: «доставка» is not «ставка», «скрипт» is not «крипта»
B = lambda text, data: {"text": text, "callback_data": data}  # noqa: E731
KB = lambda *rows: {"inline_keyboard": [list(r) for r in rows]}  # noqa: E731
CANCEL = [B("✖ Скасувати", "og:no")]
START = ("📌 <b>Безкоштовне оголошення для сусідів</b>\n\nЩо у вас? Натисніть 👇\n\n"
         "Оголошення з’явиться на сайті після перевірки. Адресу й телефон не пишіть: люди відповідатимуть через бота, їх побачите тільки ви.")


def _adv(st):
    return st.setdefault("adv", {})


def _say(chat, text, *rows, **k):
    import bot
    return bot.api("sendMessage", chat_id=chat, text=text, **({"reply_markup": KB(*rows)} if rows else {}), **k)


def _count(st, h, what):
    """How many times today, this one included."""
    a, day = _adv(st), datetime.date.today().isoformat()
    if (a.get("day") or {}).get("d") != day:
        a["day"] = {"d": day}
    a["day"][f"{what}:{h}"] = a["day"].get(f"{what}:{h}", 0) + 1
    return a["day"][f"{what}:{h}"]


def problem(text):
    """Why this text cannot be a notice; "" — it can. The owner looks at it anyway."""
    import bot
    if len(text) < MIN:
        return "Напишіть трохи докладніше: що це, у якому стані, скільки коштує."
    if len(text) > MAX:
        return f"Задовго: {len(text)} символів, а можна до {MAX}. Скоротіть, будь ласка."
    if CONTACT.search(text):
        return "Телефони, @імена й посилання прибираємо: люди напишуть вам через бота. Надішліть текст без них."
    if STREET.search(text):
        return "Адресу не пишіть, це небезпечно. Досить району, наприклад «Таврійський». Надішліть текст без адреси."
    if bot.war_kind({"text": text}, bot.topics()):
        return "У тексті є те, чого у відкритих місцях не пишемо (безпека). Надішліть, будь ласка, інакше."
    if MONEY.search(text):
        return "Такі оголошення не приймаємо: без передоплат, ліків, алкоголю, тютюну й зброї."
    return ""


def private(st, msg):
    """A private message. True — it was about the notices and is answered."""
    import bot
    if not ON:
        return False
    chat, uid, text = msg["chat"]["id"], (msg.get("from") or {}).get("id"), (msg.get("text") or "").strip()
    h, a = bot.who(uid), st.get("adv") or {}
    m = re.match(r"/(?:start\s+(ogo|og_(\d{1,6}))|(oholoshennia|ogoloshennya))\s*$", text)
    if m:
        (st.get("adv") or {}).get("w", {}).pop(h, None)
        if m[2]:
            _ask_answer(st, h, chat, m[2])
        else:
            _begin(st, h, chat)
        return True
    w = (a.get("w") or {}).get(h)
    if not w:
        return False
    if time.time() - w["at"] > WAIT or text.startswith("/") or text in bot.MENU_CMD:
        a["w"].pop(h)                              # they went on to something else
        return False
    if not text:
        _say(chat, "Надішліть, будь ласка, словами: фото й голосові тут не приймаємо.", CANCEL)
        return True
    (_text if w["s"] == "text" else _answer)(st, h, chat, w, text)
    return True


def _begin(st, h, chat):
    a = st.get("adv") or {}
    if h in a.get("ban", []):
        _say(chat, "На жаль, ваші оголошення більше не приймаємо.")
        return
    mine = [(i, e) for i, e in (a.get("ads") or {}).items() if e["a"] == h and e["s"] != "draft"]
    if mine:
        _say(chat, "Ваші оголошення:\n\n" + "\n\n".join(f"{KINDS[e['k']][0]} {html.escape(e['t'])}\n<i>{'на сайті' if e['s'] == 'on' else 'чекає перевірки'}</i>" for _, e in mine),
             *[[B(f"🗑 Прибрати: {e['t'][:24]}…", f"og:del:{i}")] for i, e in mine])
    if len(mine) >= MINE:
        _say(chat, f"Одночасно можна мати {MINE} оголошення. Приберіть одне, щоб додати нове.")
        return
    _say(chat, START, *[[B(f"{ic} {n}", f"og:k:{k}")] for k, (ic, n) in KINDS.items()], CANCEL)


def _text(st, h, chat, w, text):
    a = _adv(st)
    text = re.sub(r"\s+", " ", text).strip()
    why = problem(text)
    if why:
        w["at"] = int(time.time())
        _say(chat, "✋ " + why, CANCEL)
        return
    a["w"].pop(h, None)
    ads = a.setdefault("ads", {})
    for i in [i for i, e in ads.items() if e["a"] == h and e["s"] == "draft"]:
        ads.pop(i)
    a["n"] = a.get("n", 0) + 1
    import bot
    ads[str(a["n"])] = {"k": w["k"], "t": text, "a": h, "c": bot._enc(chat), "s": "draft", "at": int(time.time())}
    ic, n = KINDS[w["k"]]
    _say(chat, f"Так побачать люди:\n\n{ic} <b>{n}.</b> {html.escape(text)}\n\nНадіслати на перевірку?", [B("✅ Надіслати", f"og:send:{a['n']}")], [B("✏️ Написати інакше", f"og:k:{w['k']}")], CANCEL)


def _ask_answer(st, h, chat, i):
    e = ((st.get("adv") or {}).get("ads") or {}).get(i)
    if not e or e["s"] != "on":
        _say(chat, "Цього оголошення вже немає. Можливо, речі знайшли господаря 🙂")
        return
    if e["a"] == h:
        _say(chat, "Це ваше оголошення. Прибрати його?", [B("🗑 Прибрати", f"og:del:{i}")], CANCEL)
        return
    _adv(st).setdefault("w", {})[h] = {"s": "re", "i": i, "at": int(time.time())}
    ic, n = KINDS[e["k"]]
    _say(chat, f"{ic} <b>{n}.</b> {html.escape(e['t'])}\n\n✍️ Напишіть одним повідомленням, що хочете сказати автору, і <b>залиште свій телефон або @ім’я</b>, інакше вам не зможуть відповісти. "
               "Побачить тільки автор.\n\n⚠️ Не платіть наперед і нікому не кажіть код із SMS.", CANCEL, [B("🚩 Поскаржитися на оголошення", f"og:bad:{i}")])


def _answer(st, h, chat, w, text):
    import bot
    a = _adv(st)
    a["w"].pop(h, None)
    e = (a.get("ads") or {}).get(w["i"])
    if not e or e["s"] != "on":
        _say(chat, "Цього оголошення вже немає.")
        return
    if bot.war_kind({"text": text}, bot.topics()) or re.search(r"https?://|t\.me/|\w+\.(?:com|ua|net|org)/", text, re.I):
        _say(chat, "Таке повідомлення передати не можемо: без посилань і без того, що стосується безпеки міста.")
        return
    if h in a.get("ban", []) or _count(st, h, "re") > ANSWERS:
        _say(chat, "На сьогодні досить відповідей. Спробуйте завтра.")
        return
    try:
        _say(bot._dec(e["c"]), f"📬 <b>Відповідь на ваше оголошення</b>\n<i>{html.escape(e['t'][:80])}</i>\n\n{html.escape(text[:800])}\n\n"
             "⚠️ Не платіть наперед і нікому не кажіть код із SMS.", [B("🗑 Уже неактуально, прибрати", f"og:del:{w['i']}")])
    except Exception as ex:  # noqa: BLE001
        if bot.stopped(ex):                        # the author is not here any more: nobody would answer
            a["ads"].pop(w["i"], None)
            publish(st)
        _say(chat, "Не вдалося передати: автор не на зв’язку.")
        return
    bot.bump(st, "og_re")
    _say(chat, "✅ Передали автору. Він відповість вам сам, на залишений контакт.")


def tap(st, cb):
    """og:k:KIND — the kind is chosen; og:send:ID; og:del:ID — the author; og:bad:ID — a complaint; og:no — cancel; og:y / og:n / og:off / og:ban:ID — the owner."""
    import bot
    uid, chat = cb["from"]["id"], cb["message"]["chat"]["id"]
    h, a = bot.who(uid), _adv(st)
    _, act, i = (cb.get("data") or "").split(":")[:3] if (cb.get("data") or "").count(":") > 1 else ("og", (cb.get("data") or "")[3:], "")
    ads = a.setdefault("ads", {})
    e = ads.get(i)
    bot.answer_cb(cb)
    if act == "no":
        a.get("w", {}).pop(h, None)
        for x in [x for x, v in ads.items() if v["a"] == h and v["s"] == "draft"]:
            ads.pop(x)
        _say(chat, "Добре, скасовано.")
    elif act == "k" and i in KINDS:
        if h in a.get("ban", []) or sum(v["a"] == h and v["s"] != "draft" for v in ads.values()) >= MINE:
            return
        a.setdefault("w", {})[h] = {"s": "text", "k": i, "at": int(time.time())}
        eg = {"sell": "Дитячий велосипед, 6–9 років, добрий стан, 1 500 грн. Таврійський.", "give": "Віддам дитячі речі, 2–3 роки, чисті. Центр.", "master": "Потрібен сантехнік: тече кран на кухні. Шуменський."}[i]
        _say(chat, f"✍️ Напишіть одним повідомленням, до {MAX} символів.\n\nНаприклад: <i>{eg}</i>\n\nБез адреси й телефону.", CANCEL)
    elif act == "send" and e and e["a"] == h and e["s"] == "draft":
        if _count(st, h, "ad") > PER_DAY:
            _say(chat, f"Сьогодні вже було {PER_DAY} оголошення. Спробуйте завтра.")
            return
        e["s"] = "owner"
        _say(chat, "📨 Надіслали на перевірку. Напишемо вам, щойно оголошення з’явиться на сайті.")
        for o in bot.admins():
            try:
                t, kb = owner_card(i, e)
                bot.api("sendMessage", chat_id=o, text=t, reply_markup=kb)
            except Exception as ex:  # noqa: BLE001
                print("bot: notice to the owner failed", str(ex)[:80])
    elif act == "del" and e and e["a"] == h:
        ads.pop(i)
        publish(st)
        _say(chat, "🗑 Прибрали. Дякуємо, що сказали!")
    elif act == "bad" and e and e["s"] == "on":
        a.get("w", {}).pop(h, None)
        if _count(st, h, "bad") <= 3:
            for o in bot.admins():
                _say(o, f"🚩 <b>Скарга на оголошення</b>\n\n{html.escape(e['t'])}", [B("🗑 Зняти", f"og:off:{i}")], [B("🚫 Зняти й не приймати від цієї людини", f"og:ban:{i}")])
        _say(chat, "Дякуємо, перевіримо.")
    elif uid in bot.admins() and act in ("y", "n", "off", "ban"):
        _owner(st, chat, act, i, e)


def owner_card(i, e):
    return (f"📌 <b>Нове оголошення</b>\n\n{KINDS[e['k']][0]} <b>{KINDS[e['k']][1]}.</b> {html.escape(e['t'])}\n\nБез вашого «Опублікувати» на сайт не потрапить.",
            KB([B("✅ Опублікувати", f"og:y:{i}"), B("✖ Не треба", f"og:n:{i}")], [B("🚫 Не приймати від цієї людини", f"og:ban:{i}")]))


def _owner(st, chat, act, i, e):
    import bot
    a = _adv(st)
    if not e or act == "y" and e["s"] != "owner" or act == "n" and e["s"] != "owner":
        _say(chat, "Уже вирішено.")
        return
    to, said = bot._dec(e["c"]), ""
    if act == "y":
        e.update(s="on", d=datetime.datetime.now(bot.KYIV).date().isoformat())
        said, tell = "✅ Опубліковано. На сайті з’явиться за кілька хвилин.", f"✅ Ваше оголошення на сайті: {bot.SITE}oholoshennia.html\nСтоятиме {KEEP} днів. Продали чи віддали раніше? Приберіть його кнопкою."
        rows, own = [[B("🗑 Прибрати", f"og:del:{i}")]], [[B("🗑 Зняти з сайту", f"og:off:{i}")]]
        bot.bump(st, "og")
    else:
        a["ads"].pop(i)
        if act == "ban":
            a["ban"] = (a.get("ban", []) + [e["a"]])[-200:]
            for x in [x for x, v in a["ads"].items() if v["a"] == e["a"]]:
                a["ads"].pop(x)
        said, tell, rows, own = "Добре, на сайті його немає.", "Ваше оголошення не опубліковано або знято. Правила прості: без адрес, телефонів, передоплат і заборонених товарів.", [], []
    publish(st)
    _say(chat, said, *own)
    try:
        _say(to, tell, *rows, link_preview_options={"is_disabled": True})
    except Exception as ex:  # noqa: BLE001
        print("bot: notice answer failed", str(ex)[:80])


def publish(st):
    """notices.json for the site: only what the owner has approved, and nothing about who wrote it."""
    ads = (st.get("adv") or {}).get("ads") or {}
    items = [{"id": int(i), "k": e["k"], "t": e["t"], "d": e["d"]} for i, e in ads.items() if e["s"] == "on"]
    new = json.dumps({"items": sorted(items, key=lambda x: -x["id"])}, ensure_ascii=False, indent=1) + "\n"
    if not OUT.exists() or OUT.read_text(encoding="utf-8") != new:
        OUT.write_text(new, encoding="utf-8", newline="\n")


def tidy(st, now=None):
    """Every cycle: what is older than 30 days, drafts and questions left without an answer go."""
    a = st.get("adv")
    if not a:
        return
    import bot
    now = now or datetime.datetime.now(bot.KYIV)
    old, t = (now.date() - datetime.timedelta(days=KEEP)).isoformat(), now.timestamp()
    ads = a.get("ads") or {}
    for i in [i for i, e in ads.items() if e["s"] == "on" and e["d"] <= old or e["s"] == "draft" and t - e["at"] > 86400 or e["s"] == "owner" and t - e["at"] > 14 * 86400]:
        ads.pop(i)
    for h in [h for h, w in (a.get("w") or {}).items() if t - w["at"] > WAIT]:
        a["w"].pop(h)
    publish(st)
