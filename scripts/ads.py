"""Paid advertising (30.12.2026, asked for by the owner «на майбутнє»): built, checked, and SWITCHED OFF. While ON is False people see nothing
of it anywhere: every line below returns "", ads.json does not exist, the page does not load ads_site.js. The owner can already try it: /reklama in the bot.

Four places: "site" — one card under «🏙️ Місто»; "am" — one line in the morning post (Telegram, Viber, Facebook); "bot" — one line in the bot's
menu «Місто»; "post" — a post of its own in the channels, once a week for each advertiser. Never in the answer about light, in personal
messages, in urgent posts, during an accident, on holidays and memorial days, in one text with a request for support, in the neighbours' chat.
Always with the word «Реклама» (the law «Про рекламу», art. 9). No addresses and no hours of a meeting: a place where people gather is not published.

/reklama — the owner writes one message (name, text, link or phone), ticks the places and the term, sees how it will look, presses «Поставити».
Buttons «rk:…». bot.json → "rk" (encrypted, bot.PRIVATE): {"n", "off": paused, "w": {person: what the bot waits for}, "ads": {id: {n, t, c, p, d0, d1, s, sent}}}.
ads.json — only what is on the site now.

  python scripts/ads.py switch     # turns it on: ON, the page's script, and every «без реклами» in the texts, which would stop being true. See ARCHITECTURE.md
"""
import datetime
import html
import json
import re
import sys
import time
from pathlib import Path

ON = False
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "ads.json"
PLACES = {"site": "Блок на сайті", "am": "Рядок у ранковому пості", "bot": "Рядок у боті, меню «Місто»", "post": "Окремий пост раз на тиждень"}
TERMS = (7, 14, 30)
NAME, TEXT, WAIT, SAME = 40, 140, 1800, 3          # letters, letters, seconds the bot waits for the text, advertisers in one place at a time
POST_DAYS, WEEK_POSTS = (0, 1, 3, 4, 5), 2          # not on Wednesday and Sunday: those days ask for support; posts of all advertisers a week
NO_ADS = ((2, 24), (4, 26), (5, 8), (5, 18), (6, 6), (8, 29), (11, 11))      # days of memory, the Kakhovka dam, the liberation of Kherson
BANNED = re.compile(
    r"(?<!\w)(?:казино|ставк[аиу]|букмекер\w*|слот[иів]*|лотере\w*|кредит\w*|мікропозик\w*|позик\w*|займ\w*|крипт\w*|біткоїн\w*|інвестиц\w*|інвестув\w*|форекс|"
    r"алкогол\w*|горілк\w*|самогон\w*|пив[ао]|вин[ао]|тютюн\w*|сигарет\w*|вейп\w*|кальян\w*|зброя|зброю|зброї|патрон\w*|наркот\w*|ліки|ліків|таблет\w*|антибіотик\w*|"
    r"ворож\w*|екстрасенс\w*|інтим\w*|ескорт\w*|парті[яїю]|депутат\w*|вибор(?:и|ів|ах)|передоплат\w*|пасивн\w+ дохід|легк\w+ заробіт\w*|заробіт\w+ без)(?!\w)", re.I)
MEET = re.compile(r"(?<!\w)(?:адрес[аиу]|чекаємо вас|приходьте|завітайте|відкриття|ярмар\w*|розпродаж\w*|роздач\w*|роздаємо|зустріч\w*|концерт\w*|черг[аи] до)(?!\w)", re.I)
LINK = re.compile(r"https://[a-z0-9-]+(?:\.[a-z0-9-]+)+(?:/[\w\-./?=&%+@~]*)?", re.I)
PHONE = re.compile(r"\+?[\d\s()-]{9,20}")
B = lambda text, data: {"text": text, "callback_data": data}  # noqa: E731
HOW = ("✍️ Надішліть рекламу одним повідомленням, три рядки:\n\n<i>Назва\nКороткий текст, до 140 символів\nПосилання https://… або телефон</i>\n\n"
       "Без адреси й без «приходьте о 12:00»: місця, де збираються люди, не публікуємо. Район можна.")


def _rk(st):
    return st.setdefault("rk", {})


def _today(now=None):
    import bot
    return (now or datetime.datetime.now(bot.KYIV)).date()


# ---------- the text ----------
def parse(text):
    """→ ({"n": name, "t": text, "c": link or phone}, "") or (None, why not)."""
    import bot
    import notices
    rows = [re.sub(r"\s+", " ", x).strip() for x in (text or "").split("\n") if x.strip()]
    if len(rows) < 3:
        return None, "Потрібно три рядки: назва, текст, посилання або телефон."
    n, t, c = rows[0], " ".join(rows[1:-1]), rows[-1]
    if not LINK.fullmatch(c) and not (PHONE.fullmatch(c) and 10 <= len(re.sub(r"\D", "", c)) <= 12):
        return None, "Останній рядок — посилання, що починається з https://, або номер телефону."
    if len(n) > NAME or len(t) > TEXT:
        return None, f"Задовго: назва до {NAME} символів (зараз {len(n)}), текст до {TEXT} (зараз {len(t)})."
    both = n + ". " + t
    if "🕯" in both:
        return None, "Без свічки, будь ласка."
    if notices.STREET.search(both) or notices.CONTACT.search(t):
        return None, "У тексті є адреса, телефон або посилання. Адресу не публікуємо, контакт — лише в останньому рядку."
    if BANNED.search(both):
        return None, "Таку рекламу не беремо: азартні ігри, позики, крипта, алкоголь, тютюн, ліки, зброя, політика, передоплати, «легкий заробіток»."
    if MEET.search(both):
        return None, "Не кличемо людей в одне місце: без «приходьте», відкриттів, ярмарків і роздач. Напишіть, як замовити чи зателефонувати."
    if bot.war_kind({"text": both}, bot.topics()):
        return None, "У тексті є те, чого не публікуємо з міркувань безпеки. Напишіть інакше."
    return {"n": n, "t": t, "c": c}, ""


def _href(c):
    if c.startswith("https://"):
        return c
    d = re.sub(r"\D", "", c)
    return "tel:+" + ("38" + d if len(d) == 10 else d)


def inline(e, plain=False):
    """One line: «Реклама · Назва. Текст. Контакт». Telegram does not take tel: links, but makes a phone number tappable itself."""
    t = re.sub(r"(?<![.!?…])$", ".", e["t"])
    if plain:
        return f"Реклама · {e['n']}. {t} {e['c']}"
    c = f'<a href="{html.escape(e["c"])}">Докладніше</a>' if e["c"].startswith("https://") else html.escape(e["c"])
    return f"<i>Реклама</i> · <b>{html.escape(e['n'])}</b>. {html.escape(t)} {c}"


def post_text(e):
    return f"<i>Реклама</i>\n\n<b>{html.escape(e['n'])}</b>\n{html.escape(e['t'])}\n\n{html.escape(e['c'])}"


# ---------- what is shown ----------
def live(st, place, day):
    """The advertisers of this place on this day, the oldest first."""
    r, d = st.get("rk") or {}, day.isoformat()
    if not ON or r.get("off"):
        return []
    return [(i, e) for i, e in sorted((r.get("ads") or {}).items(), key=lambda x: int(x[0])) if e["s"] == "on" and not e.get("try") and place in e["p"] and e["d0"] <= d <= e["d1"]]


def quiet(st, day):
    """No advertising at all: an accident, the owner's «/auto off», a holiday or a memorial day."""
    import bot
    holodomor = day.month == 11 and day.weekday() == 5 and 22 <= day.day <= 28          # the fourth Saturday of November
    return bool(bot.AB_NOW or st.get("auto_off") or day.isoformat() in bot.HOLIDAYS or holodomor or (day.month, day.day) in NO_ADS)


def line(st, place="am", now=None, plain=False):
    """The line of today for the morning post or the bot's menu; several advertisers take turns by days. "" — nothing to show."""
    if not ON:
        return ""
    try:
        day = _today(now)
        xs = live(st, place, day)
        if not xs or quiet(st, day) or plain and day.weekday() in (2, 6):       # Viber and Facebook ask for support on these days
            return ""
        return "\n\n" + inline(xs[day.toordinal() % len(xs)][1], plain)
    except Exception as e:  # noqa: BLE001
        print("ads: line failed", type(e).__name__)              # the morning post and the menu go without it
        return ""


def publish(st, now=None):
    """ads.json for the site. Switched off or nothing to show — no such file."""
    day = _today(now)
    xs = [{"id": int(i), "n": e["n"], "t": e["t"], "u": _href(e["c"]), "c": "" if e["c"].startswith("https://") else e["c"], "to": e["d1"]} for i, e in live(st, "site", day)]
    if not xs or quiet(st, day):
        OUT.unlink(missing_ok=True)
        return
    new = json.dumps({"items": xs}, ensure_ascii=False, indent=1) + "\n"
    if not OUT.exists() or OUT.read_text(encoding="utf-8") != new:
        OUT.write_text(new, encoding="utf-8", newline="\n")


def run(st, now=None):
    """Every two minutes: the site's file, the posts of their own, what has ended."""
    import bot
    r = st.get("rk")
    if not r:
        return
    now = now or datetime.datetime.now(bot.KYIV)
    day, t = now.date(), now.timestamp()
    for h in [h for h, w in (r.get("w") or {}).items() if t - w["at"] > WAIT]:
        r["w"].pop(h)
    ads = r.get("ads") or {}
    if not ON:
        for e in ads.values():
            e["try"] = 1                          # put while it is switched off: a trial, it must not come out by itself later
    for i in [i for i, e in ads.items() if e["s"] == "draft" and t - e["at"] > 86400 or e["s"] == "on" and e["d1"] < (day - datetime.timedelta(days=60)).isoformat()]:
        ads.pop(i)
    publish(st, now)
    if not ON or r.get("off"):
        return
    for i, e in ads.items():
        if e["s"] == "on" and e["d1"] < day.isoformat() and not e.get("told"):
            e["told"] = 1
            _owner(f"📣 Реклама «{html.escape(e['n'])}» закінчилася {_d(e['d1'])}, її прибрано. Окремих постів було: {len(e['sent'])}.")
    if quiet(st, day) or day.weekday() not in POST_DAYS or not 12 <= now.hour < 17:
        return
    week = day.strftime("%G-W%V")
    sent = [x for e in ads.values() for x in e["sent"]]
    if day.isoformat() in sent or sum(datetime.date.fromisoformat(x).strftime("%G-W%V") == week for x in sent) >= WEEK_POSTS:
        return
    for i, e in live(st, "post", day):
        if len(e["sent"]) <= (day - datetime.date.fromisoformat(e["d0"])).days // 7:       # one for each week that has begun
            e["sent"].append(day.isoformat())             # before sending: never twice
            _post(st, e)
            return


def _post(st, e):
    import bot
    import viber
    name = bot.channel_name()
    if name:
        try:
            bot.api("sendMessage", chat_id="@" + name, text=post_text(e), disable_notification=True, link_preview_options={"is_disabled": True})
        except Exception as ex:  # noqa: BLE001
            print("ads: channel post failed", str(ex)[:80])
    viber.post(st, post_text(e), foot=False)              # and Facebook with it


# ---------- the owner's side ----------
def _d(iso):
    return f"{iso[8:]}.{iso[5:7]}"


def _say(chat, text, *rows):
    import bot
    return bot.api("sendMessage", chat_id=chat, text=text, link_preview_options={"is_disabled": True}, **({"reply_markup": {"inline_keyboard": [list(r) for r in rows]}} if rows else {}))


def _owner(text):
    import bot
    for a in bot.admins():
        try:
            _say(a, text)
        except Exception as e:  # noqa: BLE001
            print("ads: owner not told", str(e)[:80])


def home(st, chat):
    r = st.get("rk") or {}
    head = "🔒 Показ вимкнено: люди нічого не бачать. Можна спробувати, як усе виглядатиме." if not ON else "⏸ На паузі: людям не показуємо." if r.get("off") else "🟢 Показ увімкнено."
    xs = [(i, e) for i, e in (r.get("ads") or {}).items() if e["s"] == "on" and e["d1"] >= _today().isoformat()]
    _say(chat, f"📣 <b>Реклама</b>\n{head}" + "".join(f"\n\n<b>{html.escape(e['n'])}</b>, {_d(e['d0'])}–{_d(e['d1'])}\n{', '.join(PLACES[p].lower() for p in e['p'])}" for i, e in xs),
         [B("➕ Нова реклама", "rk:new")], *[[B(f"🗑 Прибрати: {e['n'][:30]}", f"rk:del:{i}")] for i, e in xs],
         *([[B("▶️ Показувати знову", "rk:go") if r.get("off") else B("⏸ Прибрати всю рекламу зараз", "rk:stop")]] if ON else []))


def private(st, msg):
    """The owner's private message. True — it was about advertising."""
    import bot
    uid, chat, text = (msg.get("from") or {}).get("id"), msg["chat"]["id"], (msg.get("text") or "").strip()
    if uid not in bot.admins():
        return False
    h = bot.who(uid)
    if re.fullmatch(r"/reklama(?:@\w+)?", text):
        (st.get("rk") or {}).get("w", {}).pop(h, None)
        home(st, chat)
        return True
    w = ((st.get("rk") or {}).get("w") or {}).get(h)
    if not w:
        return False
    if time.time() - w["at"] > WAIT or not text or text.startswith("/") or text in bot.MENU_CMD:
        _rk(st)["w"].pop(h)
        return False
    e, why = parse(text)
    if why:
        w["at"] = int(time.time())
        _say(chat, "✋ " + why, [B("✖ Скасувати", "rk:no")])
        return True
    r = _rk(st)
    r["w"].pop(h)
    r["n"] = r.get("n", 0) + 1
    r.setdefault("ads", {})[str(r["n"])] = dict(e, p=["site"], days=TERMS[0], s="draft", at=int(time.time()), sent=[], d0="", d1="")
    _say(chat, *_choose(str(r["n"]), r["ads"][str(r["n"])]))
    return True


def _choose(i, e):
    text = f"📣 <b>{html.escape(e['n'])}</b>\n{html.escape(e['t'])}\n{html.escape(e['c'])}\n\nДе показувати і скільки днів?"
    return (text, *[[B(("✅ " if p in e["p"] else "▫️ ") + n, f"rk:p:{i}:{p}")] for p, n in PLACES.items()],
            [B(("✅ " if d == e["days"] else "") + f"{d} днів", f"rk:d:{i}:{d}") for d in TERMS],
            [B("👀 Показати, як виглядатиме", f"rk:see:{i}")], [B("📣 Поставити з сьогодні", f"rk:ok:{i}")], [B("✖ Скасувати", f"rk:del:{i}")])


def tap(st, cb):
    import bot
    uid, chat, mid = cb["from"]["id"], cb["message"]["chat"]["id"], cb["message"]["message_id"]
    bot.answer_cb(cb)
    if uid not in bot.admins():
        return
    act, i, x = ((cb.get("data") or "")[3:].split(":") + ["", ""])[:3]
    r = _rk(st)
    ads = r.setdefault("ads", {})
    e = ads.get(i)
    if act == "new":
        r.setdefault("w", {})[bot.who(uid)] = {"at": int(time.time())}
        _say(chat, HOW, [B("✖ Скасувати", "rk:no")])
    elif act == "no":
        r.get("w", {}).pop(bot.who(uid), None)
        _say(chat, "Добре, скасовано.")
    elif act in ("stop", "go"):
        r["off"] = act == "stop"
        publish(st)
        _say(chat, "⏸ Рекламу прибрано. На сайті зникне за кілька хвилин, із ранкового посту теж. Окремі пости, що вже вийшли, лишаються." if r["off"] else "▶️ Реклама знову показується.")
    elif not e:
        _say(chat, "Цієї реклами вже немає.")
    elif act == "p" and x in PLACES and e["s"] == "draft":
        e["p"] = [p for p in PLACES if (p in e["p"]) != (p == x)]
        text, *rows = _choose(i, e)
        bot.redraw(chat, mid, text, {"inline_keyboard": rows})
    elif act == "d" and x.isdigit() and int(x) in TERMS and e["s"] == "draft":
        e["days"] = int(x)
        text, *rows = _choose(i, e)
        bot.redraw(chat, mid, text, {"inline_keyboard": rows})
    elif act == "see":
        _say(chat, "👀 <b>Рядок у ранковому пості й у боті:</b>\n\n" + inline(e))
        _say(chat, post_text(e))
        _say(chat, "Перше — рядок, друге — окремий пост. На сайті буде картка з тими самими словами під розділом «Місто». Бачите це лише ви.")
    elif act == "ok" and e["s"] == "draft":
        day = _today()
        d1 = (day + datetime.timedelta(days=e["days"] - 1)).isoformat()
        full = [PLACES[p] for p in e["p"] if sum(p in o["p"] and o["s"] == "on" and o["d1"] >= day.isoformat() for o in ads.values()) >= SAME]
        if not e["p"] or full:
            _say(chat, "Оберіть хоча б одне місце." if not e["p"] else f"Уже {SAME} рекламодавці: {', '.join(full)}. Приберіть одного або зніміть позначку.")
            return
        e.update(s="on", d0=day.isoformat(), d1=d1, **({} if ON else {"try": 1}))
        publish(st)
        _say(chat, f"✅ Стоїть до {_d(d1)}." if ON else "✅ Збережено як пробу. 🔒 Показ вимкнено, тому люди цього не бачать.", [B("🗑 Прибрати", f"rk:del:{i}")])
    elif act == "del":
        ads.pop(i)
        publish(st)
        _say(chat, "🗑 Прибрано.")


# ---------- turning it on ----------
# every place that promises «без реклами»: with advertising on it would be a lie. (what stands in the files, what it becomes)
WORDS = [
    (r"(безкоштовн(?:о|ий|і)) (?:і|й) без реклами", r"\1"), (r"(безкоштовн(?:о|ий)), без реклами", r"\1"),
    ("Без реклами, грантів і фірм", "Без грантів і великих фірм"),
    ("живе лише на підтримці тих, кому допомагає: без реклами й без платних функцій", "безкоштовний для всіх, і ваша підтримка дає час на нове"),
    ("живуть лише на підтримці тих, кому допомагають: без реклами й платних функцій", "безкоштовні для всіх, і ваша підтримка дає час на нове"),
    ("Без реклами й платних функцій. Так і залишиться, поки", "Без платних функцій. Так і залишиться, поки"),
    ("Бот і сайт — без реклами, їх робить", "Бот і сайт безкоштовні, їх робить"),
    ("Сайт і бот — без реклами, працюють на ваших донатах", "Сайт і бот безкоштовні, ваша підтримка дає час на нове"),
    ("Це повідомлення і бот без реклами — тримаються на донатах сусідів", "Це повідомлення і бот безкоштовні, їх підтримують сусіди"),
    ("Один Херсонець, у вільний час, без реклами.", "Один Херсонець, у вільний час."),
    ("Без реклами: щодня перевіряє", "Безкоштовно: щодня перевіряє"), ("Без реклами і безкоштовно.", "Безкоштовно для всіх."),
    ("Ми не продаємо дані й не показуємо реклами.", "Ми не продаємо дані. Реклама на сайті й у каналах завжди має позначку «Реклама» і не використовує даних про вас."),
]
TEXT_FILES = ("index.html", "privacy.html", "scripts/privacy.txt", "misto.html", "scripts/bot.py", "scripts/city_pages.py", "scripts/misto.py", "scripts/pin_post.py")       # chat_setup and channel_promo say it about the chat: no advertising goes there, so it stays true
TAG = '<script defer src="ads_site.js"></script>\n'


def switch(root=ROOT):
    """ON = True, the script on the page, no «без реклами» in the texts. Raises when something has changed and cannot be done whole."""
    todo = {}
    for f in TEXT_FILES:
        t = (root / f).read_text(encoding="utf-8")
        for a, b in WORDS:
            t = re.sub(a, b, t, flags=re.I if a.startswith("(") else 0)
        if f == "index.html" and TAG not in t:
            i = t.rindex("</body>")
            t = t[:i] + TAG + t[i:]
        if f == "scripts/bot.py":                           # the bot's description in Telegram is set anew
            t = re.sub(r"^META_V = (\d+)", lambda m: f"META_V = {int(m[1]) + 1}", t, count=1, flags=re.M)
        left = re.search(r".{0,40}без\s+реклам.{0,20}", t, re.I)
        if left:
            raise ValueError(f"{f}: лишилося «{left[0]}» — додайте заміну у WORDS")
        todo[f] = t
    me = (root / "scripts/ads.py").read_text(encoding="utf-8")
    todo["scripts/ads.py"] = re.sub(r"^ON = False$", "ON = True", me, count=1, flags=re.M)
    for f, t in todo.items():
        (root / f).write_text(t, encoding="utf-8", newline="\n")
    return list(todo)


if __name__ == "__main__":
    if sys.argv[1:] == ["switch"]:
        print("увімкнено, змінено:", ", ".join(switch()))
        print("Далі: python scripts/city_pages.py, тести, закріплені пости й описи каналів вручну (ARCHITECTURE.md, «Платна реклама»).")
    else:
        print("реклама", "увімкнена" if ON else "вимкнена")
