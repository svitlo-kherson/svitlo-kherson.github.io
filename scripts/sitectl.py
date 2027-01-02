"""The site from the bot's /admin (02.01.2027): «📌 Оголошення на сайті» and «🙈 Розділи сайту».

site.json: {"note": {"t": text, "at": "2027-01-02T11:00+02:00", "until": the same or null}, "hide": ["retsepty", …]}; the page reads it (site.js).
The announcement is only on the main page, under the address field: it goes to no channel (/news and /alert do that). Nothing is shown before the
owner's button. A hidden section leaves the main page and the menus of all pages; its own page still opens by a direct link.
st["sn"] (encrypted, bot.PRIVATE): w — waiting for the text since, d — the text shown to the owner, by — whose chat."""
import datetime
import html
import json
import re
import time
from pathlib import Path

FILE = Path(__file__).resolve().parent.parent / "site.json"
WAIT, LONG = 30 * 60, 300
TERMS = [("На добу", 1), ("На 3 дні", 3), ("На тиждень", 7), ("Поки не зніму", 0)]
# The keys are also in site.js. The light, the queues, the phones and the address field are not here: they always stay.
PARTS = [("На головній", [("today", "Сьогодні (весь блок)"), ("quiz", "Питання дня"), ("finds", "Знахідка дня"), ("wish", "Побажання дня"), ("wxw", "Погода"),
                          ("fxw", "Курс валют"), ("trk", "Посилка"), ("porady", "Поради")]),
         ("Сторінки", [("voda", "Вода"), ("haz", "Газ"), ("teplo", "Опалення"), ("lift", "Ліфт"), ("transport", "Транспорт"), ("robota", "Робота"),
                       ("vyplaty", "Виплати"), ("taryfy", "Тарифи"), ("palne", "Пальне"), ("oholoshennia", "Оголошення"), ("retsepty", "Рецепти"),
                       ("kalendar", "Календар"), ("misto", "Історії")])]
NAMES = {k: n for _, r in PARTS for k, n in r}


def _now():
    import bot
    return datetime.datetime.now(bot.KYIV)


def read():
    try:
        j = json.loads(FILE.read_text(encoding="utf-8"))
        return {"note": j.get("note") or None, "hide": [k for k in j.get("hide") or [] if k in NAMES]}
    except FileNotFoundError:
        return {"note": None, "hide": []}


def write(j):
    FILE.write_text(json.dumps(j, ensure_ascii=False) + "\n", encoding="utf-8")


def note():
    """The announcement that is on the site now, or None."""
    n = read()["note"]
    return n if n and (not n.get("until") or datetime.datetime.fromisoformat(n["until"]) > _now()) else None


def _till(n):
    return f"до {datetime.datetime.fromisoformat(n['until']):%d.%m, %H:%M}" if n.get("until") else "поки не знімете"


def _say(chat, text, *rows):
    import admin_panel
    return admin_panel._say(chat, text, *rows)


# ---------- the announcement ----------
def begin(st, chat):
    st["sn"] = {"w": int(time.time()), "by": chat}
    _say(chat, f"✍️ Напишіть текст оголошення одним повідомленням, до {LONG} знаків.\n\nСпершу покажу, як вийде. На сайті нічого не з’явиться без вашої кнопки.", [("✖ Скасувати", "ad:nt:no")])


def show(st, chat, arg=""):
    """«📌 Оголошення на сайті» or /note ТЕКСТ."""
    st.pop("sn", None)
    if arg:
        return preview(st, chat, arg)
    n = note()
    if not n:
        return begin(st, chat)
    _say(chat, f"📌 <b>Зараз на головній</b> ({_till(n)}):\n\n<blockquote>{html.escape(n['t'])}</blockquote>", [("✏️ Новий текст", "ad:nt:new"), ("✖ Зняти з сайту", "ad:nt:off")])


def private(st, msg):
    """The next message after «Напишіть текст». A command or a button of the menu ends the waiting and is read as usual."""
    import bot
    w, chat, text = st.get("sn") or {}, msg["chat"]["id"], (msg.get("text") or "").strip()
    if not w.get("w") or w["by"] != chat:
        return False
    if time.time() - w["w"] > WAIT or text.startswith("/") or text in bot.MENU_CMD:
        st.pop("sn")
        return False
    if not text:
        _say(chat, "Потрібен текст: фото в оголошенні не показую.", [("✖ Скасувати", "ad:nt:no")])
        return True
    preview(st, chat, text)
    return True


def preview(st, chat, text):
    import admin_cmds
    import bot
    text = re.sub(r"\n{3,}", "\n\n", re.sub(r"[ \t]+", " ", text)).strip()
    if len(text) > LONG:
        st["sn"] = {"w": int(time.time()), "by": chat}
        return _say(chat, f"Задовгий текст: {len(text)} знаків, а вміститься {LONG}. Надішліть коротший.", [("✖ Скасувати", "ad:nt:no")])
    st["sn"] = {"d": text, "t": int(time.time()), "by": chat}
    kind = bot.war_kind({"text": text}, bot.topics())
    _say(chat, "👀 <b>Так буде на головній</b>, під пошуком адреси:\n\n<blockquote>📌 <b>Оголошення</b>\n" + html.escape(text) + "</blockquote>\n\n" +
         (f"⚠️ У тексті є те, чого ми не публікуємо: {admin_cmds.WHY.get(kind, 'небезпечне')}. Краще змініть його.\n\n" if kind else "") +
         ("Воно замінить те, що стоїть зараз.\n\n" if note() else "") + "Ще не опубліковано. На скільки поставити?",
         *[[(f"✅ {n}", f"ad:nt:{d}") for n, d in TERMS[i:i + 2]] for i in (0, 2)], [("✏️ Інший текст", "ad:nt:new"), ("✖ Скасувати", "ad:nt:no")])


def _note_tap(st, chat, k):
    import bot
    w = st.pop("sn", None) or {}
    if k == "new":
        return begin(st, chat)
    if k == "no":
        return _say(chat, "Добре, нічого не змінюю.")
    j = read()
    if k == "off":
        was, j["note"] = note(), None
        write(j)
        return _say(chat, "✅ Оголошення знято. На сайті зникне за 1–3 хв." if was else "Оголошення на сайті вже немає.")
    if not w.get("d") or w["by"] != chat or time.time() - w["t"] > WAIT:
        return _say(chat, "Цей текст уже не чекає. Почніть ще раз: /admin")
    now, days = _now(), int(k)
    j["note"] = {"t": w["d"], "at": now.isoformat(timespec="minutes"), "until": (now + datetime.timedelta(days=days)).isoformat(timespec="minutes") if days else None}
    write(j)
    _say(chat, f"✅ Опубліковано, {_till(j['note'])}. На сайті з’явиться за 1–3 хв.\n🌐 {bot.SITE}", [("✖ Зняти з сайту", "ad:nt:off")])


# ---------- the sections ----------
def parts():
    """→ (text, buttons)."""
    import admin_panel
    off, rows = read()["hide"], []
    for _, items in PARTS:
        b = [(("🙈 " if k in off else "✅ ") + n, f"ad:sh:{k}") for k, n in items]
        rows += [b[i:i + 2] for i in range(0, len(b), 2)]
    if off:
        rows.append([("↩️ Показати все", "ad:sh:all")])
    return ("🙈 <b>Розділи сайту</b>\n\n✅ видно, 🙈 сховано. Натисніть на розділ, щоб змінити. На сайті це видно за 1–3 хв.\n\n" +
            ("Сховано: " + ", ".join(NAMES[k] for k in off) if off else "Зараз видно все.") +
            "\n\n<i>Схований розділ зникає з головної й з меню. Сама сторінка лишається: відкриється за прямим посиланням і з бота. "
            "Пошук адреси, «Світло зараз», черги й телефони сховати не можна.</i>"), admin_panel._kb(*rows)


def tap(st, cb, act, k):
    import bot
    chat = cb["message"]["chat"]["id"]
    if act == "nt":
        return _note_tap(st, chat, k)
    j = read()
    if k == "all":
        j["hide"] = []
    elif k in NAMES:
        j["hide"] = [x for x in j["hide"] if x != k] if k in j["hide"] else j["hide"] + [k]
    write(j)
    bot.redraw(chat, cb["message"]["message_id"], *parts())


def command(st, chat):
    import bot
    text, kb = parts()
    bot.api("sendMessage", chat_id=chat, text=text, reply_markup=kb)
