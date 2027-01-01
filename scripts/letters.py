"""«✍️ Адміністратору» (31.12.2026): a person writes one message to the administrator and gets the answer here, from the bot.

/lyst, the button of the menu, «Написати адміністратору» on the site (?start=lyst) → the next text goes to the administrator whole, whatever it
is about, with the buttons «Відповісти» and «Заблокувати». The answer is sent by bot.owner_reply as a new message of the bot.
A letter waits in /cherga until it is answered, closed with «Закрити» or KEEP days old; QUICK — ready answers, one tap sends them.
bot.json → "lt" (encrypted, bot.PRIVATE): {"w": {person: since when the bot waits for the text}, "n": {person: [day, letters]}, "ban": [persons],
"q": {number: {"c": ID encrypted, "h": person, "nm": name, "t": text, "at": when, "chk": 1 — «Перевіримо» was sent}}}
"p": {person: [text, when]} — what the bot answered itself (LIGHT_SELF, NEWS_SELF, _drop_sub), kept a day for «Все одно надіслати».
Buttons: lt:s — send that text to the administrator all the same, lt:w — write (once more), lt:x — cancel; for the administrator lt:r:ID — answer, lt:b:ID / lt:u:ID — block / unblock (ID encrypted),
lt:d:N — close, lt:q:N:K — a ready answer."""
import datetime
import difflib
import html
import re
import time

WAIT, PER_DAY, LONG = 30 * 60, 5, 1500
KEEP, OPEN_MAX = 30, 60                            # days a letter waits for an answer; letters kept at a time
QUICK_ON = True                                    # the texts were approved by the owner 31.12.2026
QUICK = {"fix": ("✅ Виправимо", "Дякуємо, що написали! Ви маєте рацію, ми це виправимо."),
         "chk": ("🔎 Перевіримо", "Дякуємо за повідомлення! Ми це перевіримо."),        # the letter stays in /cherga
         "obl": ("⚡ До обленерго", "Дякуємо, що написали! Світло вмикає й вимикає Херсонобленерго, ми цього зробити не можемо. Зателефонуйте їм: (0552) 48-06-20 або 1549.")}
LIGHT_SELF = True                                  # chosen by the owner 31.12.2026: a question about light is answered by the bot at once
NEWS_SELF = True                                   # a copy of an official post that is published already: thanks at once
NEWS_TXT = "Дякуємо! Це повідомлення ми вже опублікували. Якщо помітите щось нове про світло, пишіть."
ASKS_LIGHT = re.compile(r"(?<!\w)(?:де|где|коли|когда|чому|почему)\s+(?:\w+\s+){0,3}?(?:світл|свет)|(?:світл|свет)\w*\s+(?:\w+\s+)?(?:де|где|коли|когда)(?!\w)|"
                        r"(?<!\w)(?:коли|когда)\s+(?:вже\s+|уже\s+)?(?:дадуть|дадут|увімкн|ввімкн|включ)", re.I)
# about the site, the bot or the schedule itself: that is for the administrator
OURS = re.compile(r"(?<!\w)(?:сайт|бот|додат|прилож|помил|ошиб|неправ|невірн|неверн|не\s+збіга|не\s+совпад|чат|канал|груп|підпис|подпис|сповіщ|уведом|реклам|адмін|админ|донат|кнопк)", re.I)
# 01.01: «В мене не 5.2», «прибрати 5.2» written as a letter: the bot does it itself. About the site, a mistake or a message: for the administrator
NOT_DROP = re.compile(r"(?<!\w)(?:сайт|помил|ошиб|неправ|невірн|неверн|канал|чат|груп|графік|график|повідомлен|сообщен|оголошен|объявлен|комент|виправ|исправ)", re.I)
B = lambda text, data: {"text": text, "callback_data": data}  # noqa: E731
CANCEL = {"inline_keyboard": [[B("✕ Скасувати", "lt:x")]]}
WRITE = {"inline_keyboard": [[B("✍️ Адміністратору", "lt:w")]]}
AGAIN = {"inline_keyboard": [[B("✍️ Відповісти", "lt:w")]]}


def banned(st, h):
    return h in (st.get("lt") or {}).get("ban", [])


def drop(st, h):
    """The person went on to something else: the next text is not a letter."""
    ((st.get("lt") or {}).get("w") or {}).pop(h, None)


def _say(chat, text, kb=None):
    import bot
    bot.api("sendMessage", chat_id=chat, text=text, **({"reply_markup": kb} if kb else {}))


def begin(st, h, chat):
    if banned(st, h):
        return _say(chat, "На жаль, ваші повідомлення адміністратору більше не передаємо.")
    day, n = _count(st, h)
    if n >= PER_DAY:
        return _say(chat, f"Сьогодні ви вже надіслали {PER_DAY} повідомлень адміністратору. Напишіть, будь ласка, завтра.")
    for k in ("adv", "ms", "col", "rk"):               # an unfinished form of another part must not take the letter
        ((st.get(k) or {}).get("w") or {}).pop(h, None)
    st.setdefault("lt", {}).setdefault("w", {})[h] = int(time.time())
    _say(chat, "✍️ <b>Напишіть адміністратору</b>\n\nОпишіть усе одним повідомленням. Якщо потрібна відповідь, вона прийде сюди.\n\n"
               "<i>Адміністратор побачить ваш текст та ім’я в Telegram.</i>", CANCEL)


def _count(st, h):
    import bot
    day = datetime.datetime.now(bot.KYIV).date().isoformat()
    d, n = ((st.get("lt") or {}).get("n") or {}).get(h) or (day, 0)
    return day, n if d == day else 0


def _other(text):
    """«немає світла», «Перекопська 146» and nothing more: the bot itself answers that, at once."""
    import bot
    return len(text.split()) <= 3 and bool(bot.NOLIGHT.search(text) or re.search(r"\d", text) and bot.addr_in(text))


def _light(text):
    """A short question or complaint about light only: the bot knows as much as the administrator, and answers at once."""
    import bot
    return LIGHT_SELF and len(text.split()) <= 15 and not OURS.search(text) and not bot.helpme.hot(text) and bool(ASKS_LIGHT.search(text) or bot.NOLIGHT.search(text))


def _words(text):
    """The words and numbers, without links and phone numbers (people copy those in many forms)."""
    text = re.sub(r"(?:https?://|www\.|t\.me/)\S+", " ", text.lower().replace("\u02bc", "'").replace("’", "'"))
    return re.findall(r"\d+(?:[.:]\d+)*|[^\W\d_]+(?:'[^\W\d_]+)*", re.sub(r"(?<![\d.:])\+?\d[\d\s()-]{8,}\d(?![.:]?\d)", " ", text))


def _known(text):
    """The letter is a copy (whole or a part) of an official post that the site shows now. Nothing of the person's own is in it: two words
    at most («Добрий день»), no other numbers. A question, another hour or a place added to the copy is for the administrator."""
    import bot
    w = _words(text)
    if not NEWS_SELF or len(w) < 8 or "?" in text or bot.helpme.hot(text):
        return False
    nj = bot._news() or {}
    for p in [*(nj.get("posts") or []), *((nj.get("next") or {}).get("posts") or []), *(nj.get("city") or [])]:
        own = set(range(len(w)))
        for b in difflib.SequenceMatcher(None, w, _words(p.get("text") or ""), autojunk=False).get_matching_blocks():
            if b.size >= 3:
                own -= set(range(b.a, b.a + b.size))
        if len(own) <= 2 and not any(w[i][0].isdigit() for i in own):
            return True
    return False


def _hold(st, chat, h, text, say):
    """The bot has an answer of its own: the letter is kept for a day and goes on only by the button."""
    p = {k: v for k, v in (st["lt"].get("p") or {}).items() if time.time() - v[1] < 86400}
    st["lt"]["p"] = {**p, h: [text[:LONG], int(time.time())]}
    _say(chat, say, {"inline_keyboard": [[B("✍️ Все одно надіслати", "lt:s")]]})


def _answer_light(st, msg, chat, h, text):
    import bot
    uid = msg["from"]["id"]
    if ASKS_LIGHT.search(text) or not bot.nolight_answer(st, msg, chat, uid, text):
        bot.impatient_answer(st, chat, uid, text, city=True)
    _hold(st, chat, h, text, "Потрібен саме адміністратор? Натисніть «Все одно надіслати».")


def _drop_sub(st, msg, chat, h, text):
    """A wish to take a підчерга out of the notifications. True — done (or the bot showed the buttons)."""
    import bot
    uid = msg["from"]["id"]
    if len(text.split()) > 20 or NOT_DROP.search(text) or bot.helpme.hot(text):
        return False
    if not bot.drop_answer(st, chat, uid, text) and not (len(text.split()) <= 8 and bot.notsub_answer(st, msg, chat, uid, text)):
        return False
    _hold(st, chat, h, text, "Потрібен саме адміністратор? Натисніть «Все одно надіслати».")
    return True


def private(st, msg):
    """A private message. True — it was a letter (or the wish to write one) and is answered."""
    import bot
    chat, h = msg["chat"]["id"], bot.who((msg.get("from") or {}).get("id"))
    text = (msg.get("text") or "").strip()
    if re.match(r"/(?:start\s+)?lyst\s*$", bot.MENU_CMD.get(text, text)):
        begin(st, h, chat)
        return True
    lt = st.get("lt") or {}
    since = (lt.get("w") or {}).get(h)
    if not since:
        return False
    if time.time() - since > WAIT or text.startswith("/") or text in bot.MENU_CMD or text and _other(text):
        drop(st, h)
        return False
    if text and not banned(st, h) and _known(text):    # before the checks below: official posts come forwarded and with links
        drop(st, h)
        _hold(st, chat, h, text, NEWS_TXT)
        return True
    if not text or any(msg.get(k) for k in ("forward_origin", "forward_from", "forward_from_chat")):
        _say(chat, "Напишіть, будь ласка, своїми словами: фото, голосові й переслані повідомлення не передаємо.", CANCEL)
        return True
    if len(text) > LONG:
        _say(chat, f"Задовге повідомлення. Вкладіться, будь ласка, у {LONG} знаків.", CANCEL)
        return True
    rest = bot.OK_LINKS.sub(" ", text)
    if bot.SPAM.search(rest) or bot.SPAM_PM.search(rest):
        _say(chat, "Посилання й рекламу не передаємо. Опишіть, будь ласка, словами.", CANCEL)
        return True
    drop(st, h)
    if banned(st, h):
        return True
    if _drop_sub(st, msg, chat, h, text):
        return True
    if _light(text):
        _answer_light(st, msg, chat, h, text)
        return True
    if not _send(st, msg, chat, h, text):
        return True
    return not bot.helpme.hot(text)                    # danger, violence: the phones of help at once too, not only the letter


def _send(st, msg, chat, h, text):
    if not _pass_on(st, msg, chat, text):
        _say(chat, "⚠️ Не вдалося передати. Спробуйте ще раз трохи пізніше.")
        return False
    day, n = _count(st, h)
    cnt = {k: v for k, v in (st["lt"].get("n") or {}).items() if v[0] == day}
    st["lt"]["n"] = {**cnt, h: [day, n + 1]}
    _say(chat, "✅ <b>Передали адміністратору.</b>\nЯкщо потрібна відповідь, вона прийде сюди.")
    return True


def _send_all_the_same(st, cb, chat, mid):
    """The tap under the bot's own answer. A second tap finds nothing and sends nothing."""
    import bot
    h = bot.who(cb["from"]["id"])
    text, at = ((st.get("lt") or {}).get("p") or {}).get(h) or ("", 0)
    if banned(st, h) or not text or time.time() - at > 86400:
        return _say(chat, "Це повідомлення вже передано або воно застаріло. Щоб написати нове, натисніть кнопку.", WRITE)
    if _count(st, h)[1] >= PER_DAY:
        return begin(st, h, chat)                      # says that five letters a day is the limit
    if _send(st, {"from": cb["from"]}, chat, h, text):
        st["lt"]["p"].pop(h, None)
        bot.api("editMessageReplyMarkup", chat_id=chat, message_id=mid, reply_markup={"inline_keyboard": []})


def _kb(code, ban=False, n=""):
    """n — the letter's number while it waits for an answer."""
    rows = [[B("↩️ Відповісти", "lt:r:" + code), B("✅ Розблокувати", "lt:u:" + code) if ban else B("🚫 Заблокувати", "lt:b:" + code)]]
    if n and not ban:
        q = [B(QUICK[k][0], f"lt:q:{n}:{k}") for k in QUICK] if QUICK_ON else []
        rows += [q[i:i + 2] for i in range(0, len(q), 2)]
        rows.append([B("☑️ Закрити без відповіді", f"lt:d:{n}")])
    return {"inline_keyboard": rows}


# ---------- the letters that wait for an answer ----------
def _keep(st, code, h, name, text):
    """→ the letter's number. Written down before it is shown, so that it cannot be missed among the messages."""
    lt = st.setdefault("lt", {})
    q = {k: e for k, e in (lt.get("q") or {}).items() if time.time() - e["at"] < KEEP * 86400}
    n = str(max([int(k) for k in q] + [0]) + 1)
    q[n] = {"c": code, "h": h, "nm": name, "t": text, "at": int(time.time())}
    lt["q"] = dict(list(q.items())[-OPEN_MAX:])
    return n


def done(st, h):
    """The person has got an answer (or is blocked): their letters wait no more."""
    lt = st.get("lt") or {}
    if lt.get("q"):
        lt["q"] = {k: e for k, e in lt["q"].items() if e["h"] != h}


def answered(st, chat):
    import bot
    done(st, bot.who(chat))


def waiting(st):
    """[(when, send)] for /cherga."""
    return [(e["at"], lambda chat, n=n, e=e: _show(st, chat, n, e)) for n, e in ((st.get("lt") or {}).get("q") or {}).items() if time.time() - e["at"] < KEEP * 86400]


def _show(st, chat, n, e):
    import bot
    d = int((time.time() - e["at"]) // 86400)
    when = f"{datetime.datetime.fromtimestamp(e['at'], bot.KYIV):%d.%m %H:%M}" + (f", чекає {d} дн." if d else "")
    r = bot.api("sendMessage", chat_id=chat, disable_notification=True, reply_markup=_kb(e["c"], n=n),
                text=f"✍️ <b>Лист без відповіді</b> · {when}" + ("\n🔎 Ви відповіли «Перевіримо»" if e.get("chk") else "") + f"\n\n<b>{html.escape(e['nm'])}</b>: «{html.escape(e['t'])}»")
    bot.fw_add(st, chat, r, bot._dec(e["c"]))


def _pass_on(st, msg, chat, text):
    import bot
    u = msg.get("from") or {}
    name = ((u.get("first_name") or "") + (f" @{u['username']}" if u.get("username") else "")).strip() or "Людина"
    code, sent = bot._enc(chat), False
    n = _keep(st, code, bot.who(u.get("id")), name, text)
    for a in bot.admins():
        try:
            r = bot.api("sendMessage", chat_id=a, text=f"✍️ <b>Лист адміністратору</b>\n\n<b>{html.escape(name)}</b>: «{html.escape(text)}»", reply_markup=_kb(code, n=n))
            bot.fw_add(st, a, r, chat)
            sent = True
        except Exception as e:  # noqa: BLE001
            print("bot: letter not passed on", str(e)[:80])
    if not sent:                                       # the person is told to try again: not twice in the list
        st["lt"]["q"].pop(n, None)
    return sent


def tap(st, cb):
    import bot
    bot.answer_cb(cb)
    chat, mid, uid = cb["message"]["chat"]["id"], cb["message"]["message_id"], cb["from"]["id"]
    _, act, code = (cb["data"] + ":").split(":", 2)
    code = code.rstrip(":")
    if act == "w":
        begin(st, bot.who(uid), chat)
    elif act == "s":
        _send_all_the_same(st, cb, chat, mid)
    elif act == "x":
        drop(st, bot.who(uid))
        bot.api("editMessageText", chat_id=chat, message_id=mid, text="Добре, скасовано.")
    elif uid in bot.admins() and act in ("q", "d"):
        _finish(st, chat, mid, act, *(code.split(":") + [""])[:2])
    elif uid in bot.admins():
        to = bot._dec(code)
        if not to:
            return _say(chat, "⚠️ Це повідомлення задавнє: бот уже не може визначити, від кого воно.")
        if act == "r":
            r = bot.api("sendMessage", chat_id=chat, text="↩️ <b>Напишіть відповідь.</b> Людина отримає її від бота.", reply_to_message_id=mid,
                        reply_markup={"force_reply": True, "input_field_placeholder": "Ваша відповідь"})
            bot.fw_add(st, chat, r, to)
        elif act in "bu":
            ban = [x for x in st.setdefault("lt", {}).get("ban", []) if x != bot.who(to)]
            st["lt"]["ban"] = ban + [bot.who(to)] if act == "b" else ban
            if act == "b":
                done(st, bot.who(to))
            bot.api("editMessageReplyMarkup", chat_id=chat, message_id=mid, reply_markup=_kb(code, act == "b"))


def _finish(st, chat, mid, act, n, k):
    """«Закрити» or a ready answer. A second tap, or a letter answered already, sends nothing."""
    import bot
    q = (st.get("lt") or {}).get("q") or {}
    e = q.get(n)
    if not e or act == "q" and (k not in QUICK or not QUICK_ON or e.get("chk") and k == "chk"):
        return _say(chat, "На цей лист уже відповіли або його закрито. Нічого не надіслано.")
    if act == "d":
        q.pop(n)
        bot.api("editMessageReplyMarkup", chat_id=chat, message_id=mid, reply_markup=_kb(e["c"]))
        return _say(chat, "☑️ Лист закрито. Людині нічого не надіслано.")
    to = bot._dec(e["c"])
    if not to:
        q.pop(n)
        return _say(chat, "⚠️ Це повідомлення задавнє: бот уже не може визначити, від кого воно.")
    try:
        bot.to_person(to, html.escape(QUICK[k][1]))
    except Exception as ex:  # noqa: BLE001
        return _say(chat, f"⚠️ Не вдалося надіслати: людина, мабуть, зупинила бота.\n<code>{html.escape(str(ex)[:200])}</code>")
    if k == "chk":
        e["chk"] = 1
    else:
        q.pop(n)
    bot.api("editMessageReplyMarkup", chat_id=chat, message_id=mid, reply_markup=_kb(e["c"], n=n if k == "chk" else ""))
    _say(chat, f"✅ Надіслано людині: «{html.escape(QUICK[k][1])}»" + ("\n\nЛист лишився в /cherga, поки не напишете, що вийшло." if k == "chk" else ""))
