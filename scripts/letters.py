"""«✍️ Адміністратору» (31.12.2026): a person writes one message to the administrator and gets the answer here, from the bot.

/lyst, the button of the menu, «Написати адміністратору» on the site (?start=lyst) → the next text goes to the administrator whole, whatever it
is about, with the buttons «Відповісти» and «Заблокувати». The answer is sent by bot.owner_reply as a new message of the bot.
bot.json → "lt" (encrypted, bot.PRIVATE): {"w": {person: since when the bot waits for the text}, "n": {person: [day, letters]}, "ban": [persons]}
Buttons: lt:w — write (once more), lt:x — cancel; for the administrator lt:r:ID — answer, lt:b:ID / lt:u:ID — block / unblock (ID encrypted)."""
import datetime
import html
import re
import time

WAIT, PER_DAY, LONG = 30 * 60, 5, 1500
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
    if not _pass_on(st, msg, chat, text):
        _say(chat, "⚠️ Не вдалося передати. Спробуйте ще раз трохи пізніше.")
        return True
    day, n = _count(st, h)
    cnt = {k: v for k, v in (lt.get("n") or {}).items() if v[0] == day}
    st["lt"]["n"] = {**cnt, h: [day, n + 1]}
    _say(chat, "✅ <b>Передали адміністратору.</b>\nЯкщо потрібна відповідь, вона прийде сюди.")
    return not bot.helpme.hot(text)                    # danger, violence: the phones of help at once too, not only the letter


def _kb(code, ban=False):
    return {"inline_keyboard": [[B("↩️ Відповісти", "lt:r:" + code), B("✅ Розблокувати", "lt:u:" + code) if ban else B("🚫 Заблокувати", "lt:b:" + code)]]}


def _pass_on(st, msg, chat, text):
    import bot
    u = msg.get("from") or {}
    name = ((u.get("first_name") or "") + (f" @{u['username']}" if u.get("username") else "")).strip() or "Людина"
    code, sent = bot._enc(chat), False
    for a in bot.admins():
        try:
            r = bot.api("sendMessage", chat_id=a, text=f"✍️ <b>Лист адміністратору</b>\n\n<b>{html.escape(name)}</b>: «{html.escape(text)}»", reply_markup=_kb(code))
            bot.fw_add(st, a, r, chat)
            sent = True
        except Exception as e:  # noqa: BLE001
            print("bot: letter not passed on", str(e)[:80])
    return sent


def tap(st, cb):
    import bot
    bot.answer_cb(cb)
    chat, mid, uid = cb["message"]["chat"]["id"], cb["message"]["message_id"], cb["from"]["id"]
    _, act, code = (cb["data"] + ":").split(":", 2)
    code = code.rstrip(":")
    if act == "w":
        begin(st, bot.who(uid), chat)
    elif act == "x":
        drop(st, bot.who(uid))
        bot.api("editMessageText", chat_id=chat, message_id=mid, text="Добре, скасовано.")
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
            bot.api("editMessageReplyMarkup", chat_id=chat, message_id=mid, reply_markup=_kb(code, act == "b"))
