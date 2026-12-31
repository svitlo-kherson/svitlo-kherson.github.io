"""Questions about the new pages of the site, typed to the bot in private (01.01.2027, chosen by the owner): fuel, tariffs, weather,
recipes, the household calendar. A short question gets the answer itself and one button to the page. Prices are read from the same
files as the site; an old price is not shown. Asked by plain_answer in bot.py. Test: test_cityask.py"""
import html
import json
import re

W = r"(?<!\w)(?:%s)\w*"
FUEL = re.compile(W % "пальн|палив|топлив|бензин|дизел|солярк|автогаз|(?:а|a)-?9[25]", re.I)
TAR = re.compile(W % "тариф" + r"|(?:ціна|ціни|цена|цены|скільки\s+кошту\w+|сколько\s+стоит|почому|почем)\s+(?:(?:на|за|зараз|сейчас|куб|кіловат\w*|киловат\w*)\s+)*(?:світл|свет|електр|элект|газ|вод|опален|отоплен|тепл)", re.I)
WX = re.compile(r"^\W*(?:яка\s+|какая\s+)?(?:(?:сьогодні|сегодня|завтра|зараз|сейчас)\s+)?(?:погода|прогноз\s+погоди|прогноз\s+погоды)(?:\s+(?:сьогодні|сегодня|зараз|сейчас|(?:на\s+)?завтра|на\s+(?:тиждень|неделю)|(?:у|в)\s+херсон[іе]))*\W*$", re.I)
REC = re.compile(W % "рецепт" + r"|(?<!\w)(?:що|что|як|как)\s+(?:(?:мені|мне|сьогодні|сегодня|можна|можно)\s+)?(?:приготувати|приготовить|зварити|сварить|спекти|испечь|засолити|засолить|готувати|готовить)(?!\w)", re.I)
KAL = re.compile(r"(?<!\w)(?:посівн\w+\s+)?календар\w*|(?<!\w)порад[аи]\s+(?:дня|на\s+сьогодні)|(?<!\w)(?:коли|когда)\s+(?:\w+\s+)?(?:сіяти|сеять|садити|сажать|саджати|висаджувати)(?!\w)", re.I)
NOT = re.compile(r"(?<!\w)(?:прода|купл|віддам|отдам|загуб|потеря|вкра|украл|немає|нема|нет|запах|пахне|пахнет|субсид|борг|долг|лічильник|счетчик|показник|показани)\w*", re.I)
RU = {"блин": "млин", "пирог": "пиріг", "пирож": "пиріж", "рыб": "риб", "мяс": "м’яс", "куриц": "кур", "огур": "огір", "печен": "печив", "хлеб": "хліб", "икр": "ікр", "оливье": "олів", "фасол": "квасол", "тыкв": "гарбуз", "запеканк": "запіканк", "холодец": "холодець", "винегрет": "вінегрет", "вареник": "вареник", "сырник": "сирник", "варень": "варенн", "арбуз": "кавун", "баклажан": "синеньк"}
KIND = (("fuel", FUEL), ("tar", TAR), ("wx", WX), ("rec", REC), ("kal", KAL))


def kind(text):
    t = (text or "").strip()
    if not t or len(t) > 70 or t.startswith("/") or NOT.search(t):
        return None
    return next((k for k, rx in KIND if rx.search(t)), None)


def _site(page, label):
    import bot
    return {"inline_keyboard": [[{"text": label, "url": bot.SITE + page}]]}


def fuel_text(today):
    import fuel
    import tariffs
    d = fuel.load()
    if not fuel.body(today.isoformat(), d):
        return ""
    return ("⛽ <b>Ціни на пальне</b>\nСередні в області, на заправках буває трохи інша.\n\n" +
            "\n".join(f"{n}: <b>{tariffs.f(d['v'][k])} ₴</b>" for k, n in fuel.KINDS if k in d["v"]) + f"\n\nЗа літр, станом на {tariffs.day(d['d'])}.")


def tariff_text():
    import bot
    import tariffs
    v = {k: x["v"] for k, x in json.loads((bot.ROOT / "tariffs.json").read_text(encoding="utf-8"))["items"].items()}
    return ("💵 <b>Тарифи в Херсоні</b>\n\n" + "\n".join(f"{i} {n}: <b>{tariffs.f(p)} ₴</b> {u}" for i, n, p, u in (
        ("⚡", "Світло", v["light"], "за кВт·год"), ("🔥", "Газ", v["gas"], "за куб"), ("💧", "Вода зі стоками", v["water"] + v["sewer"], "за куб"), ("♨️", "Тепло", v["heat"], "за Гкал"))) +
        "\n\nНа сторінці порахуєте, скільки вийде за місяць.")


def find_recipes(text):
    """[recipe] whose name has the asked dish: «рецепт борща» → every борщ, at most five"""
    import recipes
    skip = re.compile(r"^(?:рецепт|приготу|пригото|звари|сварит|спект|испеч|засол|готу|готов|мені|мне|сьогодн|сегодн|можна|можно|бабус|домашн|смачн|вкусн|просто)", re.I)
    ws = [w for w in re.findall(r"[а-яіїєґ’'ʼё]{4,}", text.lower()) if not skip.match(w)]
    if not ws:
        return []
    st = [next((u for r, u in RU.items() if w.startswith(r)), w[:max(4, len(w) - 2)]) for w in ws]
    # every word first («зелений борщ»), then any of them
    for need in (all, any):
        out = [r for s in recipes.load() for r in s["items"] if need(re.search(r"(?<!\w)" + re.escape(x), r["t"].lower()) for x in st)]
        if out:
            return out[:5]
    return []


def recipe_answer(text, today):
    import bot
    import recipes
    xs = find_recipes(text)
    if xs:
        return "🍲 <b>Ось що є:</b>", {"inline_keyboard": [[{"text": r["t"], "url": f"{bot.SITE}retsepty.html#{r['id']}"}] for r in xs] + [[{"text": "Усі рецепти", "url": bot.SITE + "retsepty.html"}]]}
    r = recipes.of_day(today)
    return (f"🍲 <b>Рецепти наших бабусь</b>\n\nСьогодні радимо: <b>{html.escape(r['t'])}</b>. Або оберіть своє: борщі, пироги, торти, соління.",
            {"inline_keyboard": [[{"text": r["t"], "url": f"{bot.SITE}retsepty.html#{r['id']}"}], [{"text": "Усі рецепти", "url": bot.SITE + "retsepty.html"}]]})


def answer(st, text, now):
    """(topic, text, keyboard) or None: not a question about these pages, or there is nothing fresh to say"""
    k, today = kind(text), now.date()
    if k == "fuel":
        t = fuel_text(today)
        return (k, t, _site("taryfy.html#palne", "Докладніше на сайті")) if t else None
    if k == "tar":
        return k, tariff_text(), _site("taryfy.html", "💵 Усі тарифи й калькулятор")
    if k == "wx":
        import bot
        w = st.get("wx") or {}                       # today's line is there from the morning: no waiting for the weather service
        t = w["line"] if w.get("d") == today.isoformat() and w.get("line") else bot.weather_line(st)
        return k, t or "🌡 Свіжого прогнозу зараз немає.", _site("", "Погода на тиждень на сайті")
    if k == "rec":
        return (k, *recipe_answer(text, today))
    if k == "kal":
        import kalendar
        n, t = kalendar.tip_today(today)
        return k, f"📅 <b>{html.escape(n)}</b>\n{html.escape(t)}", {"inline_keyboard": [*_site("kalendar.html", "📅 Листок на сьогодні")["inline_keyboard"], *_site("kalendar.html#posiv", "🌱 Що й коли сіяти")["inline_keyboard"]]}
    return None
