"""Three columns of the Telegram channel (30.12.2026, the owner chose them by the samples).
The first two go out by themselves (the owner's choice, 31.12.2026); the owner gets a silent copy with «Прибрати з каналу»:
- «Коротко про місто»: 17:00, not every day — up to three calm news items from the city and regional administrations' channels. What the filter
  is not sure about is left out: brief_line takes only the kinds of KIND and drops a post for one word of STOP anywhere in it;
- «Старий Херсон»: every second Sunday, a picture over a hundred years old (scripts/old_kherson.json, looked through beforehand);
- «Людина міста»: a person answers five questions in the bot (t.me/BOT?start=lyudyna), sees the text, agrees, then the owner decides: the button stays.
bot.json → "col" (encrypted, bot.PRIVATE): {"n", "it": {id: {"k": brief|old|man, …}}, "w": {person: {"a": answers, "c", "at"}}, "seen", "bd", "od", "oi"}.
Buttons «cl:ACTION:ID[:N]» — see tap()."""
import datetime
import html
import json
import re
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import news

ON = True
OLD = Path(__file__).resolve().parent / "old_kherson.json"
CHANNELS = (("kherson_miskrada", "Міська адміністрація"), ("khersonskaODA", "Обласна адміністрація"))
PAGES, HOURS = 10, 48                          # pages of a channel, how old a news item may be
OLD_FROM = datetime.date(2027, 1, 10)          # the first Sunday of «Старий Херсон», then every second one
B = lambda text, data: {"text": text, "callback_data": data}  # noqa: E731
KB = lambda rows: {"inline_keyboard": rows}  # noqa: E731

# ---------- «Коротко про місто»: which news is calm ----------
# anything about the war, the military, the power grid, damage, mourning, aid points, invitations to come somewhere, officials' meetings
STOP = re.compile(
    r"тривог|шахед|бпла|дрон|ворож|ворог|окупа|окупован|росі[йяї]|обстр[іи]л|поранен|постражд|загин|загибл|жалоб|останню путь|полон[іу]|безвісти|збро[йєяї]|військов|воїн|захисни|ветеран|бригад|омбр|рекрут|мобіліз|фронт|"
    r"влучан|вибух|прильот|безпілот|ракет|кинджал|артилер|атак|загроз|балісти|\bкаб\b|розмінув|мінн|електро|енерг|знеструм|світл[оа]\b|світлопост|тец\b|теплопост|опален|підстанц|інфраструктур|пошкодж|зруйн|руйнув|"
    r"евакуа|генератор|укритт|незламн|безпечн\w* прост|гуманітарн|набор[іиу]|видач|видали|пункт\w* |рятувал|поліц|дснс", re.I)
# only the first sentence is checked for these: invitations to come somewhere, officials' meetings, greetings
DULL = re.compile(
    r"запрошу|відбудеться|відбудуться|чекаємо|приходьте|долучай|реєстрац|адрес[аоу]ю|\bвул\b|вулиц|просп\.|"
    r"засідан|нарад|зустрівся|зустрілися|провів|обговорили|делегат|президент|губернатор|партнер|бажа[єю]|вітаємо з|різдв|святвеч|"
    r"вільні разом|переселен|впо\b|всинов|кібербул|насильств|самогуб|сирот|піклування", re.I)
KIND = (("💰", re.compile(r"\bвиплат|доплат|субсиді|пенсі|грн щомісяц|фінансов\w* підтримк|компенсаці", re.I)),
        ("🏅", re.compile(r"перемог|медал|чемпіон|турнір|змаган|хокей|футбол|олімпіад", re.I)),
        ("🎓", re.compile(r"науков|школяр|учн[іяюів]|студент|конкурс", re.I)),
        ("🎭", re.compile(r"концерт|вистав|бібліотек|музе[йюї]|книг[уаи]|філармоні|художн", re.I)),
        ("📄", re.compile(r"цнап|документ|соціальн\w* послуг|паспорт|\bдія\b|\bдії\b", re.I)),
        ("🩺", re.compile(r"вакцин|щеплен|доступні ліки|сімейн\w* лікар", re.I)))
CHILD = re.compile(r"^(?:Юн[аи]й?\s+)?(Учениця|Вихованка|Школярка|Спортсменка|Учень|Вихованець|Школяр|Спортсмен)\s.*?\s(?=(?:здобу|вибор|посі|перем|став|отрим|привез|привіз))")
MINOR = re.compile(r"учени[цк]|учень|учн|школяр|вихован|дитин|дівчин|хлопчик|юн[аиі]", re.I)
NAME = re.compile(r"(?<![.!?«\"]\s)(?<!^)\b[А-ЯІЇЄҐ][а-яіїєґ’']{2,}\s+[А-ЯІЇЄҐ][а-яіїєґ’']{2,}")
SCHOOL = re.compile(r"№\s*\d+|\d+-[А-ЯІЇЄ]\b")


def brief_line(text):
    """(icon, one sentence) of an official post, or None when it is not for this column."""
    import bot
    if STOP.search(text) or bot.war_kind({"text": text}, bot.topics()):
        return None
    one = next((x for x in re.split(r"\n+", text) if len(x.strip()) > 25), "")
    one = re.split(r"(?<=[а-яіїєґ»\"\d)][.!?…])\s+(?=[А-ЯІЇЄҐ«])", one)[0]
    one = re.sub(r"^[^\w«\"]+", "", one).strip()
    if DULL.search(one) or one.endswith(("?", ":")) or "http" in one:
        return None
    m = CHILD.match(one)
    if m:                                      # a child is never named, nor the school
        one = ("Юна херсонка " if m[1].endswith(("ця", "ка")) else "Юний херсонець ") + one[m.end():]
    if SCHOOL.search(one) or MINOR.search(one) and NAME.search(one):
        return None
    ic = next((i for i, rx in KIND if rx.search(one)), None)
    if not ic or not 30 <= len(one) <= 230:
        return None
    return ic, one if one[-1] in ".!…" else one + "."


def collect(seen, now, fetch=news.fetch):
    """New calm items of the last two days, the newest first, no two of one kind."""
    since = now - datetime.timedelta(hours=HOURS)

    def one(channel):
        (name, who), before, got = channel, "", []
        for _ in range(PAGES):
            try:
                page = news.posts(fetch(f"https://t.me/s/{name}{before}"))
            except Exception as e:  # noqa: BLE001
                print("bot: columns: no", name, str(e)[:80])
                break
            for i, when, text in page:
                key = f"{name}/{i}"
                line = brief_line(text) if when >= since and key not in seen else None
                if line:
                    got.append({"when": when, "u": key, "s": who, "i": line[0], "t": line[1]})
            if not page or page[0][1] < since:
                break
            before = f"?before={page[0][0]}"
        return got

    with ThreadPoolExecutor(len(CHANNELS)) as ex:      # side by side: the bot waits half as long
        got = [e for part in ex.map(one, CHANNELS) for e in part]
    out = []
    for e in sorted(got, key=lambda e: e["when"], reverse=True):
        if all(e["i"] != x["i"] for x in out):
            out.append({k: e[k] for k in ("u", "s", "i", "t")})
    return out[:3]


def brief_text(rows):
    return "🌆 <b>Коротко про місто</b>\n\n" + "\n\n".join(f"{r['i']} {html.escape(r['t'])} <a href=\"https://t.me/{r['u']}\">{r['s']}</a>" for r in rows)


# ---------- «Людина міста» ----------
QUESTIONS = ("Як вас звати? Досить лише імені.", "Чим ви займаєтеся?", "Як ви до цього прийшли?", "Яка ваша порада стане в пригоді кожному?", "За що ви любите Херсон?")
LABELS = ("", "Чим займаюся", "Як почалося", "Порада сусідам", "За що люблю Херсон")
LONG, WAIT = 350, 2 * 3600
WORK = re.compile(r"військ|служу|зсу\b|тро\b|волонтер\w* для (?:фронт|зсу)|обленерго|енергетик|електростанц|\bтец\b|підстанц|водоканал|теплоенерг|газов\w* (?:служб|господар)|комунальни[кц]|рятувальник|дснс|поліц|"
                  r"военн|служу|энергетик|электростанц|спасател|полици", re.I)
HELLO = ("👤 <b>Людина міста</b>\n\nКоротка розповідь про сусіда в нашому каналі. П’ять простих запитань, приблизно п’ять хвилин.\n\n"
         "Перед публікацією ви побачите весь текст і вирішите, чи погоджуєтеся. Прізвища, адреси, місця роботи й телефону не пишіть.")


def _say(chat, text, rows=None, **k):
    import bot
    return bot.api("sendMessage", chat_id=chat, text=text, **({"reply_markup": KB(rows)} if rows else {}), **k)


def _col(st):
    return st.setdefault("col", {})


def man_problem(text, first=False):
    import bot
    import notices
    if first and (len(text) > 25 or re.search(r"\d", text) or len(text.split()) > 2):
        return "Досить лише імені, без прізвища."
    if len(text) < 2 or not first and len(text) < 10:
        return "Напишіть, будь ласка, трохи докладніше."
    if len(text) > LONG:
        return f"Задовго: {len(text)} символів, а можна до {LONG}. Скоротіть, будь ласка."
    if notices.CONTACT.search(text):
        return "Телефони, @імена й посилання не публікуємо. Надішліть відповідь без них."
    if notices.STREET.search(text):
        return "Адресу не пишіть, це небезпечно. Надішліть відповідь без неї."
    if WORK.search(text):
        return "Про військових, рятувальників, поліцію, енергетиків і комунальників зараз не розповідаємо, щоб не наражати їх на небезпеку. Якщо це не про вас, напишіть, будь ласка, іншими словами."
    if bot.war_kind({"text": text}, bot.topics()):
        return "У відповіді є те, чого у відкритих каналах не пишемо (безпека). Надішліть, будь ласка, інакше."
    return ""


def man_text(a):
    return f"👤 <b>Людина міста: {html.escape(a[0])}</b>\n\n" + "\n\n".join(f"<b>{LABELS[i]}.</b> {html.escape(a[i])}" for i in range(1, len(QUESTIONS)))


CANCEL = [B("✖ Скасувати", "cl:no:0")]


def _ask(chat, i):
    _say(chat, f"<b>{i + 1} з {len(QUESTIONS)}.</b> {QUESTIONS[i]}", [CANCEL])


def private(st, msg):
    """A private message. True — it was about «Людина міста» and is answered."""
    import bot
    if not ON:
        return False
    chat, text = msg["chat"]["id"], (msg.get("text") or "").strip()
    h = bot.who((msg.get("from") or {}).get("id"))
    if re.match(r"/(?:start\s+)?lyudyna\s*$", text):
        c = _col(st)
        c.setdefault("w", {}).pop(h, None)
        if any(e.get("a") == h for e in c.get("it", {}).values() if e["k"] == "man" and e["s"] == "owner"):
            _say(chat, "Ваша розповідь уже чекає на перевірку. Дякуємо! 💛")
        else:
            _say(chat, HELLO, [[B("✍️ Почати", "cl:go:0")], CANCEL])
        return True
    w = ((st.get("col") or {}).get("w") or {}).get(h)
    if not w:
        return False
    if time.time() - w["at"] > WAIT or text.startswith("/") or text in bot.MENU_CMD:
        st["col"]["w"].pop(h)                  # they went on to something else
        return False
    if not text:
        _say(chat, "Надішліть, будь ласка, словами.", [CANCEL])
        return True
    text = re.sub(r"\s+", " ", text)
    why = man_problem(text, first=not w["a"])
    w["at"] = int(time.time())
    if why:
        _say(chat, "✋ " + why, [CANCEL])
        return True
    w["a"].append(text)
    if len(w["a"]) < len(QUESTIONS):
        _ask(chat, len(w["a"]))
        return True
    st["col"]["w"].pop(h)
    i = _new(st, {"k": "man", "s": "draft", "a": h, "c": bot._enc(chat), "t": man_text(w["a"])})
    _say(chat, "Так це побачать у каналі:\n\n" + st["col"]["it"][i]["t"] + "\n\nПогоджуєтеся на публікацію в нашому Telegram-каналі?",
         [[B("✅ Погоджуюся", f"cl:ok:{i}")], [B("✏️ Почати спочатку", "cl:go:0")], [B("✖ Скасувати", f"cl:no:{i}")]])
    return True


# ---------- what waits for the owner ----------
def _new(st, e):
    c = _col(st)
    c["n"] = c.get("n", 0) + 1
    c.setdefault("it", {})[str(c["n"])] = dict({"at": int(time.time())}, **e)
    return str(c["n"])


def _rows(i, e):
    top = [B(f"✖ Прибрати {n + 1}", f"cl:x:{i}:{n}") for n in range(len(e["r"]))] if e["k"] == "brief" and len(e["r"]) > 1 else []
    return ([top] if top else []) + [[B("📣 Опублікувати", f"cl:y:{i}"), B("✖ Не треба", f"cl:n:{i}")]]


OFFER = "👀 <b>Перевірте й натисніть «Опублікувати».</b> Без вас не вийде.\n\n"


def _show(chat, i, e, head=""):
    """The post exactly as it will be, with the owner's buttons."""
    import bot
    if e["k"] == "old":
        return bot.api("sendPhoto", chat_id=chat, photo=e["p"], caption=head + e["t"], reply_markup=KB(_rows(i, e)))
    return _say(chat, head + (brief_text(e["r"]) if e["k"] == "brief" else e["t"]), _rows(i, e), link_preview_options={"is_disabled": True})


def offer(st, i):
    import bot
    e, ok = st["col"]["it"][i], False
    for o in bot.admins():
        try:
            _show(o, i, e, OFFER)
            ok = True
        except Exception as ex:  # noqa: BLE001
            print("bot: column to the owner failed", str(ex)[:80])
    return ok


def run(st, now=None, fetch=news.fetch):
    """Every cycle: the evening news and the Sunday picture."""
    import bot
    now = now or datetime.datetime.now(bot.KYIV)
    c, day = st.get("col") or {}, now.date().isoformat()
    for i, e in list((c.get("it") or {}).items()):
        if now.timestamp() - e["at"] > (20 * 3600 if e["k"] == "brief" else 86400 if e["s"] == "draft" else 14 * 86400):
            c["it"].pop(i)
    for h, w in list((c.get("w") or {}).items()):
        if now.timestamp() - w["at"] > WAIT:
            c["w"].pop(h)
    if not ON or st.get("auto_off") or bot.AB_NOW:
        return
    if now.hour == 17 and now.weekday() != 5 and c.get("bd", "") < day:            # Saturday has «Тиждень у Херсоні»
        c = _col(st)
        c["bd"] = day                          # before the work: one try a day
        rows = collect(set(c.get("seen") or []), now, fetch)
        if len(rows) > 1:                      # one news item is not a post
            c["seen"] = ((c.get("seen") or []) + [r["u"] for r in rows])[-60:]
            auto(st, {"k": "brief", "r": rows})
    d = now.date()
    if now.hour == 11 and d >= OLD_FROM and (d - OLD_FROM).days % 14 == 0 and c.get("od", "") < day:
        c = _col(st)
        c["od"] = day
        pics = json.loads(OLD.read_text(encoding="utf-8")) if OLD.exists() else []
        n = c.get("oi", 0)
        if n < len(pics):                      # a picture is never repeated
            c["oi"] = n + 1
            p = pics[n]
            auto(st, {"k": "old", "p": bot.SITE + p["file"], "t": old_text(p)})


def _post(name, e):
    """The post itself, silent. → Telegram's message."""
    import bot
    if e["k"] == "old":
        return bot.api("sendPhoto", chat_id="@" + name, photo=e["p"], caption=e["t"], disable_notification=True)
    more = [[{"text": "👤 Розповісти про себе", "url": "https://t.me/svitlokherson_bot?start=lyudyna"}]] if e["k"] == "man" else None
    return _say("@" + name, brief_text(e["r"]) if e["k"] == "brief" else e["t"], more, disable_notification=True, link_preview_options={"is_disabled": True})


def auto(st, e):
    """Out without a button; one try. The owner sees it at once and can take it off with one tap."""
    import bot
    name = bot.channel_name()
    if not name:
        return
    try:
        mid = _post(name, e)["message_id"]
    except Exception as ex:  # noqa: BLE001
        print("bot: column post failed", str(ex)[:80])
        return
    bot.bump(st, "col_" + e["k"])
    what = "Коротко про місто" if e["k"] == "brief" else "Старий Херсон"
    for o in bot.admins():
        try:
            _say(o, f"✅ «{what}» вийшло в каналі: https://t.me/{name}/{mid}", [[B("🗑 Прибрати з каналу", f"cl:d:{mid}")]], disable_notification=True)
        except Exception as ex:  # noqa: BLE001
            print("bot: column to the owner failed", str(ex)[:80])


def old_text(p):
    return (f"🕰 <b>Старий Херсон</b>\n\n{html.escape(p['text'])}\n\n{html.escape(p['ask'])}\n\n"
            f"<i>{html.escape(p['credit'])}, <a href=\"{html.escape(p['page'])}\">Wikimedia Commons</a></i>")


def tap(st, cb):
    """cl:go — start the questions; cl:ok:ID — the person agrees; cl:no:ID — cancel; the owner: cl:x:ID:N, cl:y:ID, cl:n:ID."""
    import bot
    uid, chat = cb["from"]["id"], cb["message"]["chat"]["id"]
    _, act, i, n = ((cb.get("data") or "") + ":::").split(":")[:4]
    h, c = bot.who(uid), _col(st)
    it = c.setdefault("it", {})
    e = it.get(i)
    if act == "go":
        bot.answer_cb(cb)
        for x in [x for x, v in it.items() if v.get("a") == h and v["s"] == "draft"]:
            it.pop(x)
        c.setdefault("w", {})[h] = {"a": [], "at": int(time.time())}
        _ask(chat, 0)
    elif act == "no":
        bot.answer_cb(cb)
        (c.get("w") or {}).pop(h, None)
        if e and e.get("a") == h and e["s"] == "draft":
            it.pop(i)
        _say(chat, "Добре, скасовано. Нічого не зберегли.")
    elif act == "ok":
        bot.answer_cb(cb)
        if e and e.get("a") == h and e["s"] == "draft":
            e["s"], e["at"] = "owner", int(time.time())
            _say(chat, "Дякуємо! 💛 Перевіримо й напишемо вам, коли розповідь вийде.")
            offer(st, i)
    elif act == "d" and uid in bot.admins() and i.isdigit():
        try:
            bot.api("deleteMessage", chat_id="@" + bot.channel_name(), message_id=int(i))
            bot.answer_cb(cb)
            _say(chat, "🗑 Прибрано з каналу.")
        except Exception as ex:  # noqa: BLE001
            print("bot: column delete failed", str(ex)[:80])
            bot.answer_cb(cb, text="Не вдалося: бот може прибрати пост лише протягом 48 годин.")
    elif uid not in bot.admins() or not e or e["s"] != "owner":
        bot.answer_cb(cb, text="Уже вирішено або застаріло.")
    elif act == "x" and e["k"] == "brief" and n.isdigit() and int(n) < len(e["r"]) > 1:
        bot.answer_cb(cb)
        e["r"].pop(int(n))
        _show(chat, i, e)
    elif act == "n":
        bot.answer_cb(cb)
        it.pop(i)
        _say(chat, "Добре, не публікуємо.")
        _tell(e, "Дякуємо за розповідь! Цього разу вона не вийде в каналі.")
    elif act == "y":
        _publish(st, cb, i, e, chat)


def _tell(e, text):
    """The person of «Людина міста» hears what happened to the text."""
    import bot
    if e["k"] == "man":
        try:
            _say(bot._dec(e["c"]), text)
        except Exception as ex:  # noqa: BLE001
            print("bot: column answer failed", str(ex)[:80])


def _publish(st, cb, i, e, chat):
    import bot
    name = bot.channel_name()
    if not name:
        bot.answer_cb(cb, text="Немає каналу.")
        return
    e["s"] = "sent"                            # before sending: a second tap never posts twice
    try:
        r = _post(name, e)
    except Exception as ex:  # noqa: BLE001
        e["s"] = "owner"
        bot.answer_cb(cb, text="Не вийшло, спробуйте ще раз.")
        print("bot: column post failed", str(ex)[:80])
        return
    st["col"]["it"].pop(i)
    bot.answer_cb(cb)
    bot.bump(st, "col_" + e["k"])
    url = f"https://t.me/{name}/{r['message_id']}"
    _say(chat, f"✅ Опубліковано: {url}")
    _tell(e, f"💛 Ваша розповідь у каналі: {url}\n\nПередумали? Напишіть нам, і ми її приберемо.")


if __name__ == "__main__":
    import bot
    for r in collect(set(), datetime.datetime.now(bot.KYIV)):
        print(r["i"], r["t"], r["u"])
