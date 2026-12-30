"""«Майстри» (30.12.2026, chosen by the owner): plumbers, electricians, repairs — with the neighbours' reviews, in the bot only.

A master tells about themselves and sends their own number; the owner checks; only then people see the name and the description. The phone is shown
to one person at a time, in the private chat, after a tap — never in the chat, on the site or in the repository. Whoever took a phone is asked
once, two days later, whether the master helped; only they can leave a review, and its words appear after the owner's yes.

Links: ?start=maister — the list; ?start=maister_new — a master registers. Command /maistry. Buttons «ms:…» — see tap().
bot.json → "ms" (encrypted, bot.PRIVATE): {"n": last number, "m": {id: {k, n: name, t, p: phone, own: the number is confirmed by Telegram, a: person,
c: encrypted chat id, s: draft|owner|on, at, ask: when asked «still working?»}}, "w": {person: what the bot waits for},
"got": {person: {"c": encrypted chat id, "g": {id: {at, q: asked, v: 1|-1}}}}, "r": {number: {m, a, v, t, s: owner|on, at}}, "ban": [persons], "day": {…}}."""
import datetime
import html
import re
import time

import notices

ON = True
KINDS = {"sant": ("🚰", "Сантехнік"), "elek": ("💡", "Електрик"), "tech": ("🧺", "Ремонт техніки"), "home": ("🔨", "Дрібний ремонт, меблі"), "door": ("🪟", "Вікна, двері, замки"),
         "comp": ("💻", "Комп’ютери, телефони"), "car": ("🚚", "Перевезення, вантажники"), "other": ("🧰", "Інше")}
WORDS = {"sant": r"сантехн[іи]\w*", "elek": r"(?:електрик|электрик)(?!(?:и|у|ою|ой)\b)(?!а\w)\w*", "tech": r"(?:ремонт\w*|полагод\w*|почин\w*|почист\w*|чистк\w*|відремонт\w*|отремонт\w*|майст\w*|мастер\w*)\s+(?:по\s+|з\s+|із\s+)?(?:\w+\s+)?(?:холодильник\w*|пральн\w*|стиральн\w*|бойлер\w*|котл\w*|котел|генератор\w*|телев[іи]з\w*|плит\w*|техн[іи]к\w*|мікрохвил\w*|микроволн\w*)",
         "door": r"(?:ремонт\w*|встанов\w*|установ\w*|вставит\w*|поміня\w*|поменя\w*|майст\w*|мастер\w*|відкри\w*|відчин\w*|вскры\w*|открыть)\s+(?:по\s+)?(?:\w+\s+)?(?:вікн\w*|окн\w*|окон|две\w*|замк\w*|замок)|(?:закритт\w*|забит\w*|зашит\w*)\s+(?:вікн|вікон|окн|окон)\w*",
         "comp": r"(?:ремонт\w*|полагод\w*|почин\w*|майст\w*|мастер\w*)\s+(?:\w+\s+)?(?:комп.?ютер\w*|компьютер\w*|ноутбук\w*|телефон\w*|смартфон\w*)", "car": r"вантажник\w*|грузчик\w*|грузоперевоз\w*|вантажн\w*\s+перевез\w*|перевезти\s+(?:меблі|мебель|речі|вещи)",
         "home": r"зварюв\w*|сварщик\w*|плиточник\w*|муляр\w*|штукатур\w*|маляр\w*|столяр\w*|меблев\w*|мебельщик\w*|муж\s+на\s+час|чоловік\s+на\s+годину"}
RX = {k: re.compile(r"(?<!\w)(?:" + w + r")(?!\w)", re.I) for k, w in WORDS.items()}
ANY = re.compile(r"(?<!\w)(?:майст(?:ер(?!ськ)|р)\w*|мастер(?!ськ|ск)\w*)(?!\w)", re.I)
WAIT, ASK_AFTER, FRESH, GRACE = 1800, 2 * 86400, 90 * 86400, 10 * 86400      # seconds: an unfinished form, the question about the master, «still working?», the time to answer
PHONES_DAY, PER_PAGE, TEXT_MAX, REVIEW_MAX, LIMIT = 5, 8, 200, 200, 500     # phones a day for one person; masters on a page; letters; letters; masters in all
B = lambda text, data: {"text": text, "callback_data": data}  # noqa: E731
KB = lambda *rows: {"inline_keyboard": [list(r) for r in rows]}  # noqa: E731
CANCEL = [B("✖ Скасувати", "ms:no")]
SAFE = "⚠️ Не платіть наперед, домовтеся про ціну до роботи й нікому не кажіть код із SMS."


def _ms(st):
    return st.setdefault("ms", {})


def _say(chat, text, *rows, **k):
    import bot
    return bot.api("sendMessage", chat_id=chat, text=text, **({"reply_markup": KB(*rows)} if rows else {}), **k)


def _count(st, h, what):
    """How many times today, this one included."""
    a, day = _ms(st), datetime.date.today().isoformat()
    if (a.get("day") or {}).get("d") != day:
        a["day"] = {"d": day}
    a["day"][f"{what}:{h}"] = a["day"].get(f"{what}:{h}", 0) + 1
    return a["day"][f"{what}:{h}"]


def live(st, kind=None):
    """[(id, master)] that people see, the better reviewed first."""
    ms = [(i, e) for i, e in ((st.get("ms") or {}).get("m") or {}).items() if e["s"] == "on" and kind in (None, e["k"])]
    return sorted(ms, key=lambda x: (-(lambda r: r[0] - 2 * r[1])(rating(st, x[0])), int(x[0])))


def rating(st, i):
    """(how many it helped, how many it did not) — every person counts once."""
    vs = [g["g"][i].get("v") for g in ((st.get("ms") or {}).get("got") or {}).values() if i in g.get("g", {})]
    return vs.count(1), vs.count(-1)


def stars(st, i):
    up, down = rating(st, i)
    return " · ".join(([f"👍 {up}"] if up else []) + ([f"👎 {down}"] if down else [])) or "відгуків ще немає"


def phone(text):
    """«+38 (050) 123-45-67» → «050 123 45 67», or ""."""
    d = re.sub(r"\D", "", text or "")
    d = d[2:] if len(d) == 12 and d.startswith("38") else d
    return f"{d[:3]} {d[3:6]} {d[6:8]} {d[8:]}" if re.fullmatch(r"0(?![89]00)[3-9]\d{8}", d) else ""


# ---------- what people see ----------
def home(st):
    n = {k: len(live(st, k)) for k in KINDS}
    text = "🔧 <b>Майстри з відгуками сусідів</b>\n\n"
    if any(n.values()):
        text += "Кого шукаєте? Натисніть 👇\n\nНомер телефону бот дасть особисто вам. " + SAFE
    else:
        text += "Список щойно відкрився, майстри ще записуються.\n\nПотрібен майстер уже зараз? Подайте безплатне оголошення: майстри напишуть вам через бота.\n\nВи майстер? Додайте себе, це безплатно."
    rows = [[B(f"{ic} {name} · {n[k]}", f"ms:k:{k}")] for k, (ic, name) in KINDS.items() if n[k]]
    return text, KB(*rows, [B("📌 Подати оголошення «Шукаю майстра»", "og:k:master")], [B("🙋‍♂️ Я майстер, додати себе", "ms:new")], [B("‹ Місто", "ci_home")])


def kind_page(st, k, page=0):
    ms, (ic, name) = live(st, k), KINDS[k]
    if not ms:
        return (f"{ic} <b>{name}</b>\n\nТакого майстра у списку ще немає.\n\nПодайте безплатне оголошення «Шукаю майстра»: майстри напишуть вам через бота, номер у чаті лишати не треба.",
                KB([B("📌 Подати оголошення", "og:k:master")], [B("‹ Усі майстри", "ms:home")]))
    part = ms[page * PER_PAGE:(page + 1) * PER_PAGE]
    rows = [[B(f"{e['n']} · {stars(st, i)}"[:60], f"ms:c:{i}")] for i, e in part]
    if len(ms) > (page + 1) * PER_PAGE:
        rows.append([B("Ще ›", f"ms:k:{k}:{page + 1}")])
    return (f"{ic} <b>{name}</b>\n\n" + "\n\n".join(f"<b>{html.escape(e['n'])}</b> · {stars(st, i)}\n{html.escape(e['t'])}" for i, e in part) + "\n\nНатисніть на ім’я, щоб побачити відгуки й телефон.",
            KB(*rows, [B("‹ Усі майстри", "ms:home")]))


def card(st, i, h):
    e = _ms(st)["m"][i]
    ic, name = KINDS[e["k"]]
    rs = sorted((r for r in (_ms(st).get("r") or {}).values() if r["m"] == i and r["s"] == "on"), key=lambda r: -r["at"])[:4]
    text = f"{ic} <b>{html.escape(e['n'])}</b>, {name.lower()}\n{html.escape(e['t'])}\n\n{stars(st, i)}"
    text += "".join(f"\n\n{'👍' if r['v'] > 0 else '👎'} «{html.escape(r['t'])}»" for r in rs)
    if e["a"] == h:
        return text + "\n\n<i>Це ваша картка.</i>", KB([B("🗑 Прибрати мене зі списку", f"ms:del:{i}")], [B(f"‹ {name}", f"ms:k:{e['k']}")])
    return text, KB([B("📞 Показати телефон", f"ms:p:{i}")], [B("🚩 Поскаржитися", f"ms:bad:{i}"), B(f"‹ {name}", f"ms:k:{e['k']}")])


def show(st, chat, page=None):
    """The list or one craft as a new message."""
    import bot
    bot.bump(st, "ms")
    text, kb = kind_page(st, page) if page in KINDS else home(st)
    bot.api("sendMessage", chat_id=chat, text=text, reply_markup=kb)


def find(text):
    """A craft from plain words («потрібен сантехнік») → its key, "" — some master, None — not about masters."""
    import bot
    if not text or len(text) > 200 or text.startswith("/"):
        return None
    if re.match(r"\W*я\s+(?:сам\s+)?(?:майст|мастер|електрик|электрик|сантехн)", text, re.I):
        return ""                                  # «я електрик, хочу в список»: the list with the button «add yourself»
    k = next((k for k, rx in RX.items() if rx.search(text)), None)
    if k is None and not ANY.search(text):
        return None
    if re.search(r"світл|свет(?!л\w*\s+ок)|дяку|спасиб|енергет|энергет|аварійн|обленерго", text, re.I) and not bot.WANT_MASTER.search(text):
        return None                                # «дякуємо електрикам», «електрики вже працюють?»
    if k == "elek" and (not bot.WANT_MASTER.search(text) and not re.fullmatch(r"\W*(?:електрик|электрик)\W*", text, re.I)
                        or re.search(r"(?<!\w)(?:є|есть(?:\s+ли)?|нема\w*|нет|дали|дадуть|дадут|зникл\w*|пропал\w*|без)\s+[еэ]лектрика(?!\w)", text, re.I)):
        return None                                # «чи є електрика?» is about light
    if not bot.WANT_MASTER.search(text) and not re.fullmatch(r"\W*(?:\w+\W+){0,3}\w+\W*", text) and k is None:
        return None
    return k or ""


# ---------- a master registers ----------
def private(st, msg):
    """A private message. True — it was about the masters and is answered."""
    import bot
    if not ON:
        return False
    chat, uid, text = msg["chat"]["id"], (msg.get("from") or {}).get("id"), (msg.get("text") or "").strip()
    h, a = bot.who(uid), st.get("ms") or {}
    m = re.match(r"/(?:start\s+maister(_new)?|maistry)\s*$", text)
    if m:
        (a.get("w") or {}).pop(h, None)
        _begin(st, h, chat) if m[1] else show(st, chat)
        return True
    if text == "✖ Скасувати":                       # the button under the input field may stay after the form is over
        (a.get("w") or {}).pop(h, None)
        bot.api("sendMessage", chat_id=chat, text="Добре, скасовано.", reply_markup=bot.MENU)
        return True
    w = (a.get("w") or {}).get(h)
    if not w:
        return False
    if time.time() - w["at"] > WAIT or text.startswith("/") or text in bot.MENU_CMD:
        a["w"].pop(h)
        return False
    if text and (bot.NOLIGHT.search(text) or bot.addr_in(text) or w["s"] == "review" and bot.subs_in(bot.light_norm(text))):
        a["w"].pop(h)                              # «немає світла», an address: not an answer to the form
        return False
    w["at"] = int(time.time())
    if w["s"] == "phone":
        _phone(st, h, chat, uid, w, msg.get("contact") or {}, text)
    elif not text:
        _say(chat, "Напишіть, будь ласка, словами.", CANCEL)
    else:
        {"name": _name, "text": _about, "review": _review}[w["s"]](st, h, chat, w, re.sub(r"\s+", " ", text))
    return True


def _mine(st, h):
    return [(i, e) for i, e in ((st.get("ms") or {}).get("m") or {}).items() if e["a"] == h and e["s"] != "draft"]


def _begin(st, h, chat):
    a = st.get("ms") or {}
    if h in a.get("ban", []):
        _say(chat, "На жаль, додати вас до списку не можемо.")
        return
    mine = _mine(st, h)
    if mine:
        i, e = mine[0]
        _say(chat, f"Ви вже у списку: <b>{html.escape(e['n'])}</b>, {KINDS[e['k']][1].lower()}. " + ("Люди вас бачать." if e["s"] == "on" else "Картка чекає перевірки.") +
             f"\nВідгуки: {stars(st, i)}\n\nЩоб щось змінити, приберіть картку й додайте нову.", [B("🗑 Прибрати мене зі списку", f"ms:del:{i}")])
        return
    _say(chat, "🔧 <b>Додати себе до списку майстрів</b>\n\nБезплатно. Люди побачать ім’я, що ви вмієте, і відгуки. Телефон бот показує особисто тому, хто натисне кнопку. У чаті й на сайті його не буде.\n\n"
               "Що ви робите? Натисніть 👇\n\n<i>Газові прилади ремонтує лише Херсонгаз, таких майстрів не додаємо.</i>", *[[B(f"{ic} {n}", f"ms:nk:{k}")] for k, (ic, n) in KINDS.items()], CANCEL)


def problem(text, top):
    """Why these words cannot be shown; "" — they can. The owner looks at them anyway."""
    import bot
    if len(text) > top:
        return f"Задовго: {len(text)} символів, а можна до {top}. Скоротіть, будь ласка."
    if notices.CONTACT.search(text) or bot.HAS_PHONE.search(text):
        return "Телефони, @імена й посилання тут не потрібні. Напишіть без них."
    if notices.STREET.search(text):
        return "Адресу не пишіть, це небезпечно. Досить району."
    if bot.war_kind({"text": text}, bot.topics()):
        return "У тексті є те, чого у відкритих місцях не пишемо (безпека). Напишіть, будь ласка, інакше."
    return ""


def _name(st, h, chat, w, text):
    if not re.fullmatch(r"[^\W\d_][^\W\d_’'ʼ -]{1,24}", text) or problem(text, 25):
        _say(chat, "Напишіть лише ім’я, без прізвища й цифр. Наприклад: <i>Сергій</i>", CANCEL)
        return
    w.update(s="text", n=text[:1].upper() + text[1:])
    _say(chat, f"✍️ Що саме ви робите, у яких районах і яка приблизно ціна? До {TEXT_MAX} символів.\n\nНаприклад: <i>Крани, труби, бойлери, пральні машини. Таврійський, Шуменський. Від 300 грн.</i>", CANCEL)


def _about(st, h, chat, w, text):
    import bot
    why = "Напишіть трохи докладніше: що вмієте, де працюєте." if len(text) < 15 else problem(text, TEXT_MAX) or \
        ("Газові прилади ремонтує лише Херсонгаз. Напишіть, будь ласка, без газу." if re.search(r"(?<!\w)газ(?!он|ет|ел)\w*", text, re.I) else "")
    if why:
        _say(chat, "✋ " + why, CANCEL)
        return
    w.update(s="phone", t=text)
    bot.api("sendMessage", chat_id=chat, text="📱 Останнє: ваш телефон. Натисніть кнопку внизу «Надіслати мій номер», це найнадійніше. Або напишіть номер цифрами.",
            reply_markup={"keyboard": [[{"text": "📱 Надіслати мій номер", "request_contact": True}], [{"text": "✖ Скасувати"}]], "resize_keyboard": True, "one_time_keyboard": True})


def _phone(st, h, chat, uid, w, contact, text):
    import bot
    a = _ms(st)
    own = bool(contact) and contact.get("user_id") == uid
    p = phone(contact.get("phone_number") if contact else text)
    if not p or contact and not own:
        _say(chat, "Це не схоже на ваш номер. Натисніть «Надіслати мій номер» або напишіть його так: 050 123 45 67")
        return
    ms = a.setdefault("m", {})
    if any(e["p"] == p and e["s"] != "draft" for e in ms.values()):
        a["w"].pop(h)
        bot.api("sendMessage", chat_id=chat, text="Цей номер уже є у списку. Якщо це помилка, напишіть боту, адміністратор побачить.", reply_markup=bot.MENU)
        return
    a["w"].pop(h)
    for x in [x for x, e in ms.items() if e["a"] == h and e["s"] == "draft"]:
        ms.pop(x)
    a["n"] = a.get("n", 0) + 1
    ms[str(a["n"])] = {"k": w["k"], "n": w["n"], "t": w["t"], "p": p, "own": int(own), "a": h, "c": bot._enc(chat), "s": "draft", "at": int(time.time())}
    bot.api("sendMessage", chat_id=chat, text="Дякуємо! Ось ваша картка 👇", reply_markup=bot.MENU)
    ic, name = KINDS[w["k"]]
    _say(chat, f"{ic} <b>{html.escape(w['n'])}</b>, {name.lower()}\n{html.escape(w['t'])}\n📞 {p}\n\nНатискаючи «Погоджуюсь», ви дозволяєте показувати це людям у боті: телефон — лише тим, хто його попросить. "
               "Люди зможуть лишати відгуки. Прибрати себе можна будь-коли: /maistry.", [B("✅ Погоджуюсь, надіслати", f"ms:send:{a['n']}")], CANCEL)


# ---------- reviews ----------
def _review(st, h, chat, w, text):
    import bot
    a = _ms(st)
    why = "Напишіть кілька слів: що зробили і як." if len(text) < 5 else problem(text, REVIEW_MAX)
    if why:
        _say(chat, "✋ " + why, [B("Без слів, лише оцінка", "ms:no")])
        return
    a["w"].pop(h)
    v = (((a.get("got") or {}).get(h) or {}).get("g", {}).get(w["i"]) or {}).get("v")
    if w["i"] not in a.get("m", {}) or not v:
        return
    rs = a.setdefault("r", {})
    for x in [x for x, r in rs.items() if r["a"] == h and r["m"] == w["i"]]:          # one review of one person about one master: the last
        rs.pop(x)
    a["n"] = a.get("n", 0) + 1
    x, e = str(a["n"]), a["m"][w["i"]]
    rs[x] = {"m": w["i"], "a": h, "v": v, "t": text, "s": "owner", "at": int(time.time())}
    _say(chat, "💛 Дякуємо! Відгук з’явиться після перевірки, без вашого імені.")
    _owners(*review_card(x, rs[x], e))


def review_card(x, r, e):
    return (f"💬 <b>Відгук про майстра</b> {html.escape(e['n'])}, {KINDS[e['k']][1].lower()}\n\n{'👍' if r['v'] > 0 else '👎'} «{html.escape(r['t'])}»",
            KB([B("✅ Показати", f"ms:ry:{x}"), B("✖ Не треба", f"ms:rn:{x}")]))


def owner_card(i, e):
    return (f"🔧 <b>Новий майстер</b>\n\n{KINDS[e['k']][0]} <b>{html.escape(e['n'])}</b>, {KINDS[e['k']][1].lower()}\n{html.escape(e['t'])}\n📞 {e['p']} " +
            ("(номер підтверджено Telegram)" if e.get("own") else "(номер написано вручну: краще подзвонити й перевірити)") + "\n\nБез вашого «Додати» його ніхто не побачить.",
            KB([B("✅ Додати", f"ms:y:{i}"), B("✖ Не треба", f"ms:n:{i}")], [B("🚫 Не приймати від цієї людини", f"ms:ban:{i}")]))


def _owners(text, *rows):
    """rows — lists of buttons, or one ready keyboard."""
    import bot
    for o in bot.admins():
        try:
            bot.api("sendMessage", chat_id=o, text=text, reply_markup=rows[0] if isinstance(rows[0], dict) else KB(*rows))
        except Exception as ex:  # noqa: BLE001
            print("bot: masters, to the owner failed", str(ex)[:80])


def tap(st, cb):
    """ms:home · ms:k:KIND[:PAGE] · ms:c:ID — a card · ms:p:ID — the phone · ms:up / ms:dn / ms:nc:ID — helped / did not / did not call · ms:bad:ID · ms:no;
    a master: ms:new · ms:nk:KIND · ms:send / ms:del / ms:yes:ID; the owner: ms:y / ms:n / ms:ban / ms:off:ID · ms:ry / ms:rn / ms:rx:REVIEW."""
    import bot
    uid, chat, mid = cb["from"]["id"], cb["message"]["chat"]["id"], cb["message"]["message_id"]
    h, a = bot.who(uid), _ms(st)
    act, i, pg = ((cb.get("data") or "").split(":")[1:] + ["", ""])[:3]
    ms = a.setdefault("m", {})
    e = ms.get(i)
    bot.answer_cb(cb)
    if not ON:
        return
    if act == "home":
        bot.redraw(chat, mid, *home(st))
    elif act == "k" and i in KINDS:
        bot.redraw(chat, mid, *kind_page(st, i, int(pg) if pg.isdigit() else 0))
    elif act == "no":
        a.get("w", {}).pop(h, None)
        for x in [x for x, v in ms.items() if v["a"] == h and v["s"] == "draft"]:
            ms.pop(x)
        _say(chat, "Добре.")
    elif act == "new":
        _begin(st, h, chat)
    elif act == "nk" and i in KINDS:
        if h not in a.get("ban", []) and not _mine(st, h) and len(ms) < LIMIT:
            a.setdefault("w", {})[h] = {"s": "name", "k": i, "at": int(time.time())}
            _say(chat, "Як вас звати? Напишіть лише ім’я.", CANCEL)
    elif uid in bot.admins() and act in ("y", "n", "ban", "off", "ry", "rn", "rx"):
        _owner(st, chat, act, i, e)
    elif act in ("c", "p", "bad") and not (e and e["s"] == "on"):
        _say(chat, "Цього майстра вже немає у списку.", [B("🔧 Усі майстри", "ms:home")])
    elif act == "c":
        bot.redraw(chat, mid, *card(st, i, h))
    elif act == "p":
        _give(st, h, chat, i, e)
    elif act == "bad":
        if _count(st, h, "bad") <= 3:
            _owners(f"🚩 <b>Скарга на майстра</b>\n\n{html.escape(e['n'])}, {KINDS[e['k']][1].lower()}, {e['p']}\n{html.escape(e['t'])}\nВідгуки: {stars(st, i)}", [B("🗑 Прибрати зі списку", f"ms:off:{i}")], [B("🚫 Прибрати й більше не приймати", f"ms:ban:{i}")])
        _say(chat, "Дякуємо, перевіримо. Вас обдурили чи погрожували? Телефонуйте <b>102</b>.")
    elif act in ("up", "dn", "nc"):
        _vote(st, h, chat, act, i, e)
    elif act == "send" and e and e["a"] == h and e["s"] == "draft":
        e["s"] = "owner"
        _say(chat, "📨 Надіслали на перевірку. Напишемо вам, щойно картка з’явиться у списку.")
        _owners(*owner_card(i, e))
    elif act == "del" and e and e["a"] == h:
        _drop(a, i)
        _say(chat, "🗑 Прибрали вас зі списку разом із відгуками. Повернутися можна будь-коли: /maistry")
    elif act == "yes" and e and e["a"] == h:
        e["at"] = int(time.time())
        e.pop("ask", None)
        _say(chat, "👍 Дякуємо! Ви у списку ще на три місяці.")


def _give(st, h, chat, i, e):
    """The phone, privately. Taking it gives the right to one review."""
    import bot
    a = _ms(st)
    g = a.setdefault("got", {}).setdefault(h, {"c": bot._enc(chat), "g": {}})
    if i not in g["g"]:
        if _count(st, h, "ph") > PHONES_DAY:
            if not g["g"]:
                a["got"].pop(h)
            _say(chat, f"На день даємо до {PHONES_DAY} номерів, щоб їх не збирали шахраї. Спробуйте завтра.")
            return
        g["g"][i] = {"at": int(time.time())}
        bot.bump(st, "ms_p")
    _say(chat, f"📞 <b>{e['p']}</b>\n{html.escape(e['n'])}, {KINDS[e['k']][1].lower()}\n\nСкажіть, що знайшли його через «Світло Херсон».\n{SAFE}\n\nЗа два дні спитаю, чи допоміг майстер: так сусіди знатимуть, кому довіряти.",
         [B("👍 Допоміг", f"ms:up:{i}"), B("👎 Не допоміг", f"ms:dn:{i}")])


def _vote(st, h, chat, act, i, e):
    a = _ms(st)
    g = ((a.get("got") or {}).get(h) or {}).get("g", {}).get(i)
    if not g or not e:
        _say(chat, "Дякуємо! Цього майстра вже немає у списку.")
        return
    g["q"] = 1
    if act == "nc":
        _say(chat, "Зрозуміло, дякуємо!")
        return
    g["v"] = 1 if act == "up" else -1
    for x in [x for x, r in (a.get("r") or {}).items() if r["a"] == h and r["m"] == i and r["v"] != g["v"]]:
        a["r"].pop(x)                              # the person has changed their mind: the old words go too
    a.setdefault("w", {})[h] = {"s": "review", "i": i, "at": int(time.time())}
    _say(chat, ("💛 Чудово!" if g["v"] > 0 else "Шкода. Дякуємо, що сказали.") + f" Напишіть кілька слів для сусідів: що зробили, як швидко, чи чесна ціна. До {REVIEW_MAX} символів, без адрес і телефонів.",
         [B("Без слів, лише оцінка", "ms:no")])
    up, down = rating(st, i)
    if g["v"] < 0 and down >= 3 and down > up:
        _owners(f"👎 <b>Майстром незадоволені</b>\n\n{html.escape(e['n'])}, {KINDS[e['k']][1].lower()}, {e['p']}: {stars(st, i)}", [B("🗑 Прибрати зі списку", f"ms:off:{i}")])


def _drop(a, i):
    """A master with everything about them."""
    (a.get("m") or {}).pop(i, None)
    for x in [x for x, r in (a.get("r") or {}).items() if r["m"] == i]:
        a["r"].pop(x)
    for h in list(a.get("got") or {}):
        a["got"][h]["g"].pop(i, None)
        if not a["got"][h]["g"]:
            a["got"].pop(h)


def _owner(st, chat, act, i, e):
    import bot
    a = _ms(st)
    if act == "rx":
        (a.get("r") or {}).pop(i, None)
        _say(chat, "🗑 Відгук прибрано.")
        return
    if act in ("ry", "rn"):
        r = (a.get("r") or {}).get(i)
        if not r or r["s"] != "owner":
            _say(chat, "Уже вирішено.")
        elif act == "ry":
            r["s"] = "on"
            _say(chat, "✅ Відгук видно людям.", [B("🗑 Прибрати відгук", f"ms:rx:{i}")])
        else:
            a["r"].pop(i)
            _say(chat, "Добре, відгук не показуємо. Оцінка лишається.")
        return
    if not e or act in ("y", "n") and e["s"] != "owner":
        _say(chat, "Уже вирішено.")
        return
    to = bot._dec(e["c"])
    if act == "y":
        e.update(s="on", at=int(time.time()))
        said, tell, rows, own = "✅ Додано. Люди вже бачать картку.", "✅ Вас додано до списку майстрів. Коли людина візьме ваш номер, вона зможе лишити відгук. Прибрати себе: /maistry", [], [[B("🗑 Прибрати зі списку", f"ms:off:{i}")]]
        bot.bump(st, "ms_new")
    else:
        _drop(a, i)
        if act == "ban":
            a["ban"] = (a.get("ban", []) + [e["a"]])[-200:]
        said, tell, rows, own = "Добре, у списку його немає.", "Вашої картки у списку майстрів немає: її не прийнято або знято. Питання? Напишіть боту, адміністратор побачить.", [], []
    _say(chat, said, *own)
    try:
        _say(to, tell, *rows)
    except Exception as ex:  # noqa: BLE001
        print("bot: answer to a master failed", str(ex)[:80])


def tidy(st, now=None):
    """Every cycle: unfinished forms go; two days after the phone — the question; after three months — «still working?». By day only."""
    a = st.get("ms")
    if not a or not ON:
        return
    import bot
    now = now or datetime.datetime.now(bot.KYIV)
    t, ms = now.timestamp(), a.get("m") or {}
    for i in [i for i, e in ms.items() if e["s"] == "draft" and t - e["at"] > 86400 or e.get("ask") and t - e["ask"] > GRACE]:
        _drop(a, i)
    for h in [h for h, w in (a.get("w") or {}).items() if t - w["at"] > WAIT]:
        a["w"].pop(h)
    for h, g in list((a.get("got") or {}).items()):        # asked and silent: who called whom is not kept for ever
        for i in [i for i, x in g["g"].items() if not x.get("v") and t - x["at"] > 30 * 86400]:
            g["g"].pop(i)
        if not g["g"]:
            a["got"].pop(h)
    if not 10 <= now.hour < 19 or st.get("auto_off"):
        return
    left = 10                                      # messages in one cycle
    for i, e in list(ms.items()):
        if left and e["s"] == "on" and t - e["at"] > FRESH and not e.get("ask"):
            e["ask"], left = int(t), left - 1      # before sending: never twice
            _soft(a, e["c"], "🔧 Ви у списку майстрів уже три місяці. Ще берете замовлення? Якщо не відповісте за 10 днів, приберемо картку.", [B("✅ Так, працюю", f"ms:yes:{i}")], [B("🗑 Ні, приберіть", f"ms:del:{i}")])
    for h, g in list((a.get("got") or {}).items()):
        for i, x in list(g["g"].items()):
            if left and i in ms and not x.get("q") and not x.get("v") and t - x["at"] > ASK_AFTER:
                x["q"], left = 1, left - 1
                e = ms[i]
                if not _soft(a, g["c"], f"🔧 Ви брали номер майстра: <b>{html.escape(e['n'])}</b>, {KINDS[e['k']][1].lower()}. Допоміг?", [B("👍 Так", f"ms:up:{i}"), B("👎 Ні", f"ms:dn:{i}")], [B("Не дзвонив(ла)", f"ms:nc:{i}")]):
                    break


def _soft(a, enc, text, *rows):
    """A silent message to somebody who may have left. → was it sent."""
    import bot
    try:
        _say(bot._dec(enc), text, *rows, disable_notification=True)
        return True
    except Exception as ex:  # noqa: BLE001
        print("bot: masters message failed", str(ex)[:80])
        return False


# ---------- one time: masters are invited in their topic of the chat (the owner approved the text on 30.12.2026) ----------
INVITE_TILL = "2027-01-02"
INVITE = ("🔧 Сантехніки, електрики, майстри з ремонту! У боті відкрився список майстрів із відгуками сусідів. Додати себе безплатно: t.me/svitlokherson_bot?start=maister_new\n"
          "Ваш телефон у чаті не з’явиться: бот покаже його лише тому, хто шукає майстра.")


def invite(st, now=None):
    """Once, silently, by day. st["msi"] is set before sending: never twice."""
    import bot
    now = now or datetime.datetime.now(bot.KYIV)
    chat, topic = bot._chat(), bot.topics().get("masters")
    if not ON or st.get("msi") or not chat or not topic or st.get("auto_off") or bot.AB_NOW or now.date().isoformat() > INVITE_TILL or not 9 <= now.hour < 21:
        return
    st["msi"] = now.isoformat(timespec="minutes")
    r = bot.api("sendMessage", chat_id=chat, **bot.thr_kw(topic), text=INVITE, disable_notification=True, link_preview_options={"is_disabled": True})
    print("bot: masters invited", (r or {}).get("message_id"))
