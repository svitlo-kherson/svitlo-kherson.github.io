"""Weekly rubrics for the Telegram channel, Viber and Facebook: one useful picture post a day at most, so that the page is worth
reading also when the outages end. bot.py calls run(st, bot) from its loop (city_rubrics).

  Tuesday   12-14  jobs     vacancies of the week with the pay (news.json → jobs)
  Thursday  12-14  tip      a short home tip with numbers; every second week — a quiz instead (the answer comes on Friday)
  Friday    12-14  weekend  the weather for Saturday and Sunday (+ the quiz answer)
  Saturday  11-13  light    hours without light this week, by черга (bot.json → hist)
  Sunday    12-14  street / phone, in turn: how a street was called before / one phone number worth keeping
(Monday «how to find your підчерга», Wednesday safety and the Sunday evening totals are older posts of bot.py.)

Rules: once each; never while the owner stopped the automatic posts or emergency outages are on; nothing when there is too little data;
one call to action per post, a donation only on Saturday. To stop one rubric, take it out of ON."""
import datetime
import html
import io
import json
import re
import urllib.request

ON = {"jobs", "tip", "weekend", "light", "street", "phone"}
SLOTS = {1: ("jobs", 12, 14), 3: ("tip", 12, 14), 4: ("weekend", 12, 14), 5: ("light", 11, 13), 6: ("sunday", 12, 14)}
LIMIT = 700          # Viber takes 768 characters under a picture, the site's address is added to them
BG, SOFT = "#fffaf0", "#efe8d8"

SHARE = "📤 Перешліть рідним і сусідам — раптом стане в пригоді."
FOLLOW = "🔔 Підпишіться, щоб не пропустити: щотижня — корисне про місто, без реклами й політики."

# Numbers are approximate on purpose. 20 000 mAh × 3,7 V = 74 Wh, about 60 Wh of them reach the device.
# The fridge and freezer hours are the usual food-safety advice (USDA): 4 h closed; a full freezer 48 h, a half-full one 24 h.
TIPS = [
    ("Скільки працює роутер від павербанка?", "≈ 6 годин",
     "Павербанк на 20 000 mAh віддає близько 60 Вт·год, а роутер бере приблизно 10 Вт. Потрібен кабель-перехідник на напругу вашого роутера: вона написана на його блоці живлення."),
    ("Скільки холодильник тримає холод без світла?", "≈ 4 години",
     "Якщо не відчиняти дверцята. Повна морозилка — до 48 годин, напівпорожня — до 24. Пляшки з водою в морозилці допоможуть тримати холод довше."),
    ("Скільки разів павербанк зарядить телефон?", "≈ 3 рази",
     "Це для павербанка на 20 000 mAh і звичайного смартфона. Частина енергії завжди втрачається на перетворення, тому виходить менше, ніж здається з напису."),
    ("Скільки світитиме USB-лампа від павербанка?", "≈ 12 годин",
     "Лампа на 5 Вт і павербанк на 20 000 mAh. Поставте її так, щоб світло падало на білу стелю чи стіну, — у кімнаті стане рівно й видно."),
    ("Скільки заряджається павербанк?", "4–9 годин",
     "На 20 000 mAh: близько 4–5 годин від швидкої зарядки на 20 Вт і 8–9 — від звичайної на 10 Вт. Світло дають ненадовго? Швидка зарядка має сенс."),
    ("Скільки проживе газовий котел від акумулятора?", "≈ 4 години",
     "Акумулятор 12 В, 100 А·год (свинцевий) і котел з насосом на 100–150 Вт. Інвертор потрібен із «чистою синусоїдою». Підключення — справа майстра."),
    ("Що з’їдає найбільше світла на кухні?", "Те, що гріє",
     "Чайник, духовка й плита беруть близько 2000 Вт і більше. Закип’ятіть рівно стільки води, скільки треба, а решту залийте в термос."),
    ("Скільки економить LED-лампа?", "у 6 разів менше",
     "Лампа на 10 Вт світить як стара на 60 Вт. Якщо горить 5 годин на день, за місяць це 1,5 кВт·год замість 9."),
    ("Телефон швидко сідає на морозі?", "Тримайте в теплі",
     "Холод тимчасово зменшує заряд батареї. Носіть телефон у внутрішній кишені. А заряджайте вже в теплі: на морозі літієві батареї заряджати шкідливо."),
    ("Зв’язок ледь ловить?", "Пишіть SMS",
     "Коротке SMS часто проходить тоді, коли дзвінок зривається. Домовтеся з рідними про просте слово, наприклад «я вдома»."),
    ("Як довше зберегти заряд телефона?", "Менше яскравості",
     "Екран забирає найбільше. Зменште яскравість, увімкніть режим енергозбереження, а там, де немає зв’язку, — режим польоту."),
    ("Немає лампи, є телефон і пляшка?", "Буде світильник",
     "Покладіть телефон ліхтариком догори й поставте зверху прозору пляшку з водою. Світло розсіється на всю кімнату."),
    ("Ноутбук замість павербанка?", "Так, можна",
     "Заряджений ноутбук може підживити телефон через USB. Закрийте програми й зменште яскравість екрана, щоб вистачило надовше."),
    ("Світло дали. Що вмикати першим?", "Техніку по черзі",
     "Спершу холодильник і зарядки, за кілька хвилин — решту. Коли все стартує одразу, може вибити автомат."),
    ("Що робити з технікою під час відключення?", "Витягти з розетки",
     "Телевізор, комп’ютер, мікрохвильовку краще вимкнути з розетки: коли світло повертається, напруга може стрибнути."),
    ("Скільки світла бере холодильник?", "≈ 1 кВт·год на день",
     "Старі моделі — більше. Допоможіть йому: відсуньте від батареї, не ставте гаряче й перевірте, чи щільно зачиняються дверцята."),
]

# (before, now, a note). Sources: Суспільне Херсон, 16.10.2023 and 11.01.2024; Укрінформ, 16.10.2023.
STREETS = [
    ("Воронцовська", "Ратушна", ""),
    ("Потьомкінська", "Михайла Грушевського", "Михайло Грушевський — український історик, його портрет є на купюрі 50 гривень."),
    ("Суворова", "Європейська і Католицька", "Вулицю поділили надвоє: пішохідна частина стала Європейською, а проїзна, до Театральної, — Католицькою."),
    ("Пушкінська", "Арнаутська", ""),
    ("Гагаріна", "Старомлинна", ""),
    ("Ломоносова", "Святомиколаївська", ""),
    ("Карбишева", "Каштанова", ""),
    ("Чернишевського", "Юрія Керпатенка", "Юрій Керпатенко — головний диригент Херсонської філармонії."),
    ("Московська", "Студентська", ""),
    ("Волгоградська", "Маріупольська", "Це мікрорайон «Янтарний»."),
    ("Площа 200-річчя Херсона", "Збройних Сил України", ""),
    ("Площа 40-річчя Перемоги", "Нескорених", ""),
    ("Адмірала Макарова", "Віталія Новицького", ""),
    ("Олександрівська", "Героїв Рятувальників", ""),
    ("Парк Маргелова", "Придніпровський", ""),
]

# The numbers are those of bot.py (PHONES, DOCS) and of the site's «Корисні телефони»; test_rubrics.py compares them.
NUMBERS = [
    ("Немає світла не за графіком", "(0552) 48-06-20", "Аварійна Херсонобленерго. Є ще лінія «Струм» — 1549, цілодобово."),
    ("Запах газу", "104", "Не вмикайте світло й не користуйтеся вогнем. Перекрийте газ, відчиніть вікна, вийдіть і телефонуйте вже з вулиці."),
    ("Немає води", "066 040 01 32", "Водоканал. Назвіть адресу й скажіть, відколи немає води."),
    ("Холодні батареї", "067 174 88 42", "Тепло й гаряча вода. Спершу спитайте сусідів: якщо холодно в усіх — так і скажіть."),
    ("Пенсія й субсидія", "0 800 503 753", "Пенсійний фонд. Підготуйте паспорт і податковий номер — можуть спитати."),
    ("Паспорт і довідки", "063 267 95 26", "ЦНАП Херсон: паспорт, ID-картка, реєстрація місця проживання. Спершу уточніть, які документи взяти."),
    ("Юрист безплатно", "0 800 213 103", "Безоплатна правова допомога: спадщина, житло, документи, виплати."),
    ("Шукаю роботу", "0 800 219 730", "Центр зайнятості: вакансії, навчання, допомога по безробіттю."),
]


# ---------- pictures: square, so that neither Viber (cuts the sides) nor Facebook (cuts the top) spoils them ----------
def _wrap(d, text, font, width):
    out, line = [], ""
    for w in text.split():
        t = f"{line} {w}".strip()
        if line and d.textlength(t, font=font) > width:
            out.append(line)
            line = w
        else:
            line = t
    return out + ([line] if line else [])


def _fit(d, text, width, lines, size, low, bold=True):
    """The biggest font with which text takes no more than so many lines, none of them wider than width."""
    import card
    while True:
        f = card._font(size, bold)
        ls = _wrap(d, text, f, width)
        if size <= low or (len(ls) <= lines and all(d.textlength(x, font=f) <= width for x in ls)):
            return f, ls, size
        size -= 4


def _base(kicker):
    import card
    from PIL import Image, ImageDraw
    img = Image.new("RGB", (1080, 1080), BG)
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, 1080, 130), fill=card.INK)
    d.text((60, 66), kicker, font=card._font(44, True), fill=card.YEL, anchor="lm")
    d.rectangle((0, 980, 1080, 1080), fill=card.INK)
    d.text((60, 1031), "Світло Херсон", font=card._font(36, True), fill=card.YEL, anchor="lm")
    d.text((1020, 1031), "svitlo-kherson.github.io", font=card._font(32), fill="#ffffff", anchor="rm")
    return img, d


def _png(img):
    b = io.BytesIO()
    img.save(b, "PNG")
    return b.getvalue()


def pic_big(kicker, title, big, note=""):
    """A question or a title, the answer in a yellow box, a line under it."""
    import card
    img, d = _base(kicker)
    f, ls, s = _fit(d, title, 960, 3, 72, 44)
    y = 185
    for x in ls:
        d.text((60, y), x, font=f, fill=card.INK)
        y += round(s * 1.25)
    top = max(y + 35, 440)
    d.rounded_rectangle((60, top, 1020, top + 250), 36, fill=card.YEL)
    f, ls, s = _fit(d, big, 880, 1, 120, 76)                 # one line if it can be big, else two smaller ones that fit the box
    if len(ls) > 1 or d.textlength(ls[0], font=f) > 880:
        f, ls, s = _fit(d, big, 880, 2, 84, 44)
    yy = top + 125 - round(s * 1.15 * (len(ls) - 1) / 2)
    for x in ls:
        d.text((540, yy), x, font=f, fill=card.INK, anchor="mm")
        yy += round(s * 1.15)
    if note:
        f, ls, s = _fit(d, note, 960, 4, 42, 30, bold=False)
        y = top + 285
        for x in ls:
            d.text((60, y), x, font=f, fill=card.GREY)
            y += round(s * 1.35)
    return _png(img)


def pic_rows(kicker, title, rows):
    """rows: (big text, small text) — vacancies, days of the weather, answers of the quiz."""
    import card
    img, d = _base(kicker)
    f, ls, s = _fit(d, title, 960, 3, 62, 40)
    y = 170
    for x in ls:
        d.text((60, y), x, font=f, fill=card.INK)
        y += round(s * 1.25)
    y += 25
    h = min(200, (955 - y) // max(1, len(rows)))
    for a, b in rows:
        d.rounded_rectangle((60, y, 1020, y + h - 16), 24, fill=SOFT)
        mid = y + (h - 16) // 2
        fa, la, _ = _fit(d, a, 900, 1, 46, 24)
        d.text((90, mid - (24 if b else 0)), la[0], font=fa, fill=card.INK, anchor="lm")
        if b:
            fb, lb, _ = _fit(d, b, 900, 1, 36, 22, bold=False)
            d.text((90, mid + 28), lb[0], font=fb, fill=card.GREY, anchor="lm")
        y += h
    return _png(img)


def pic_bars(kicker, title, bars):
    """bars: (label, hours)."""
    import card
    img, d = _base(kicker)
    f, ls, s = _fit(d, title, 960, 2, 58, 40)
    y = 170
    for x in ls:
        d.text((60, y), x, font=f, fill=card.INK)
        y += round(s * 1.25)
    y += 25
    h, top = (955 - y) // len(bars), max(v for _, v in bars) or 1
    for lab, v in bars:
        mid = y + h // 2
        d.text((60, mid), lab, font=card._font(38, True), fill=card.INK, anchor="lm")
        d.rounded_rectangle((280, mid - 32, 840, mid + 32), 18, fill=SOFT)
        if v:
            d.rounded_rectangle((280, mid - 32, 280 + max(40, round(560 * v / top)), mid + 32), 18, fill=card.INK if v == top else card.ORG)
        d.text((1020, mid), f"{round(v)} год", font=card._font(40, True), fill=card.INK, anchor="rm")
        y += h
    return _png(img)


# ---------- the posts: each returns (picture, text) or None when there is nothing worth saying ----------
def _hist_week(st, last, back=0):
    """Average hours without light by черга for 7 days up to `last` (minus back days), and how many days are known."""
    days = [(last - datetime.timedelta(days=i + back)).isoformat() for i in range(7)]
    got = [(st.get("hist") or {})[x] for x in days if (st.get("hist") or {}).get(x)]
    sums = {}
    for v in got:
        by = {}
        for sub, m in v.items():
            by.setdefault(sub.split(".")[0], []).append(m)
        for q, ms in by.items():
            sums[q] = sums.get(q, 0) + sum(ms) / len(ms) / 60
    return sums, len(got)


def light(st, now, bot):
    last = now.date() - datetime.timedelta(days=1)
    cur, n = _hist_week(st, last)
    if n < 6 or not cur:
        return None
    r = st.setdefault("rub", {})
    if not any(round(v) for v in cur.values()):
        if r.get("calm"):                                  # said once, not every quiet week
            return None
        r["calm"] = True
        return (pic_big("Світло за тиждень", "Планових відключень цього тижня", "не було", "За графіком і оголошеннями ХМВА"),
                "💡 <b>Тиждень без планових відключень!</b>\n\nЗа графіком і оголошеннями ХМВА світло не вимикали жодній черзі.\n\n" + SHARE)
    r.pop("calm", None)
    avg = sum(cur.values()) / len(cur)
    prev, pn = _hist_week(st, last, 7)
    lines = [f"💡 <b>Скільки не було світла за тиждень</b>\n\nУ середньому — <b>{round(avg)} год</b> на чергу за {n} днів."]
    hi, lo = max(cur.values()), min(cur.values())

    def names(x):
        qs = [q for q in sorted(cur) if round(cur[q]) == round(x)]
        return ("черга " if len(qs) == 1 else "черги ") + ", ".join(qs)
    if round(hi) != round(lo):
        lines.append(f"Найдовше — {names(hi)}: {round(hi)} год. Найменше — {names(lo)}: {round(lo)} год.")
    if pn == n and prev:
        diff = round(avg) - round(sum(prev.values()) / len(prev))
        lines.append("Стільки ж, як минулого тижня." if not diff else f"Це на {abs(diff)} год {'більше' if diff > 0 else 'менше'}, ніж минулого тижня.")
    lines.append("<i>Рахуємо за оголошеннями ХМВА й графіком, без аварій.</i>")
    lines.append(f"\n💛 Рахуємо для вас безкоштовно й без реклами. Підтримати: {bot.JAR}\n{SHARE}")
    a = last - datetime.timedelta(days=6)
    pic = pic_bars("Світло за тиждень", f"Скільки годин не було світла, {a.day:02d}.{a.month:02d}–{last.day:02d}.{last.month:02d}",
                   [(f"Черга {q}", cur[q]) for q in sorted(cur)])
    return pic, "\n".join(lines)


def _pay(t):
    """«15642 -31284 грн» → «15 642 – 31 284 грн»."""
    nums = [int(re.sub(r"\D", "", x)) for x in re.findall(r"\d[\d\s\u00a0]*", t or "")]
    nums = [x for x in nums if x >= 1000]
    if not nums:
        return "", 0
    f = lambda x: f"{x:,}".replace(",", " ")  # noqa: E731
    s = " – ".join(f(x) for x in nums[:2])
    return ("до " if len(nums) == 1 and re.match(r"\s*до\b", t) else "") + s + " грн", max(nums)


def jobs(st, now, bot):
    since = (now.date() - datetime.timedelta(days=10)).isoformat()
    r = st.setdefault("rub", {})
    seen, rows, used = set(r.get("jobs", [])), [], {}
    for j in bot._news().get("jobs") or []:
        pay, top = _pay(j.get("pay"))
        title = re.sub(r"\s*\([^)]*\)", "", j.get("title") or "").strip(" .,;")
        if pay and title and j.get("id") not in seen and (j.get("d") or "") >= since:
            rows.append((top, title[0].upper() + title[1:], pay, j))
    rows.sort(key=lambda x: -x[0])
    pick = []
    for x in rows:                                          # not more than two of one employer
        org = x[3].get("org")
        if len(pick) < 5 and used.get(org, 0) < 2:
            used[org] = used.get(org, 0) + 1
            pick.append(x)
    if len(pick) < 3:
        return None
    r["jobs"] = (r.get("jobs", []) + [x[3]["id"] for x in pick])[-60:]

    def short(t, n=60):
        return t if len(t) <= n else re.sub(r"\s+(?:з|та|і|й|із|для|на|в|у)$", "", t[:n].rsplit(" ", 1)[0]) + "…"
    text = ("💼 <b>Робота в Херсоні: вакансії тижня</b>\n\n" + "\n".join(f"• {html.escape(short(t))} — <b>{p}</b>" for _, t, p, _ in pick) +
            "\n\nУсі вакансії й контакти: https://t.me/robotaKS\nЗарплати — як в оголошеннях, уточнюйте в роботодавця.\n\n"
            "📤 Знаєте, хто шукає роботу? Перешліть.")
    return pic_rows("Робота в Херсоні", "Вакансії тижня", [(short(t, 36), p) for _, t, p, _ in pick]), text


def _next(st, key, items):
    r = st.setdefault("rub", {})
    i = r.get(key, 0) % len(items)
    r[key] = i + 1
    return items[i]


def tip(st, now, bot):
    r = st.setdefault("rub", {})
    if now.isocalendar()[1] % 2 == 0:
        i = r.get("quiz", 0) % len(bot.QUIZ)
        r["quiz"] = i + 1
        q, opts, right, why = bot.QUIZ[i]
        k = i % len(opts)                                   # the right answer is not always the first one
        order = opts[k:] + opts[:k]
        good = "АБВГД"[order.index(opts[right])]
        r["ans"] = {"d": now.date().isoformat(), "q": q, "a": f"{good}. {opts[right]}", "why": why}
        rows = [f"{'АБВГД'[n]}. {o}" for n, o in enumerate(order)]
        return (pic_rows("Вікторина", q, [(x, "") for x in rows]),
                f"🧠 <b>Вікторина для всієї родини</b>\n\n{html.escape(q)}\n\n" + "\n".join(html.escape(x) for x in rows) +
                "\n\nЯк думаєте? Відповідь — завтра.\n📤 Перешліть другу: хто вгадає?")
    title, big, why = _next(st, "tip", TIPS)
    return (pic_big("Корисно знати", title, big, re.split(r"(?<=[.!?])\s", why)[0]),
            f"🔋 <b>{title}</b>\n\n<b>{big[0].upper() + big[1:]}.</b> {why}\n\n<i>Числа приблизні: усе залежить від вашої техніки.</i>\n\n{SHARE}")


def _forecast():
    u = ("https://api.open-meteo.com/v1/forecast?latitude=46.6354&longitude=32.6169&timezone=Europe%2FKyiv&forecast_days=4"
         "&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max,wind_speed_10m_max")
    with urllib.request.urlopen(u, timeout=20) as r:
        return json.loads(r.read().decode())["daily"]


def weekend(st, now, bot, fetch=None):
    a = st.setdefault("rub", {}).get("ans") or {}
    ans = ""
    if a.get("d") == (now.date() - datetime.timedelta(days=1)).isoformat():
        ans = f"🧠 <b>Відповідь на вчорашню вікторину</b>\n{html.escape(a['q'])}\n<b>{html.escape(a['a'])}</b>. {html.escape(a['why'])}"
    rows, sign = [], lambda x: f"+{x}" if x > 0 else str(x)
    try:
        d = (fetch or _forecast)()
        for i, day in enumerate(d["time"]):
            wd = datetime.date.fromisoformat(day).weekday()
            if wd in (5, 6):
                rows.append({"n": ("Субота", "Неділя")[wd - 5], "lo": round(d["temperature_2m_min"][i]), "hi": round(d["temperature_2m_max"][i]),
                             "w": bot.WMO.get(d["weather_code"][i], ""), "p": d["precipitation_probability_max"][i] or 0,
                             "v": d["wind_speed_10m_max"][i] or 0})
    except Exception as e:  # noqa: BLE001
        print("rubrics: no forecast", type(e).__name__)
    if len(rows) != 2:
        return (None, ans) if ans else None
    tell = lambda x: f"{sign(x['lo'])}…{sign(x['hi'])}°" + (f", {x['w']}" if x["w"] else "")  # noqa: E731
    adv = []
    if abs(rows[0]["hi"] - rows[1]["hi"]) >= 2:
        adv.append(f"Тепліше буде в {'суботу' if rows[0]['hi'] > rows[1]['hi'] else 'неділю'}.")
    if any(x["p"] >= 50 for x in rows):
        adv.append("Можливі опади — візьміть парасольку.")
    if any(x["lo"] <= 0 and x["hi"] >= -3 for x in rows):
        adv.append("Уночі й уранці може бути слизько.")
    if any(x["v"] >= 40 for x in rows):
        adv.append("Сильний вітер: приберіть речі з балкона.")
    if any(x["hi"] >= 30 for x in rows):
        adv.append("Спека: пийте воду й не виходьте на сонце вдень.")
    text = ("🌤 <b>Погода на вихідні</b>\n\n" + "\n".join(f"<b>{x['n']}</b>: {html.escape(tell(x))}" for x in rows) +
            ("\n\n" + " ".join(adv) if adv else "") + "\n<i>Прогноз: Open-Meteo</i>\n\n" + (ans or FOLLOW))
    return pic_rows("Вихідні в Херсоні", "Погода на вихідні", [(f"{x['n']}: {sign(x['lo'])}…{sign(x['hi'])}°", x["w"]) for x in rows]), text


def street(st, now, bot):
    old, new, note = _next(st, "street", STREETS)
    kind = "парк" if old.startswith("Парк") else "площа" if old.startswith("Площа") else "вулиця"
    name = old.split(" ", 1)[1] if kind != "вулиця" else old
    q = f"{kind} {name}"
    where = "" if kind == "парк" else "\n\n🔎 На нашому сайті можна шукати і за старою, і за новою назвою."
    return (pic_big("Місто й назви", f"Як тепер називається {q}?", new, note or "А як називаєте ви — по-старому чи по-новому?"),
            f"🏛 <b>Як тепер називається {q}?</b>\n\nТепер це — <b>{new}</b>." + (f"\n{note}" if note else "") + where +
            "\n\n💬 А як називаєте ви — по-старому чи по-новому?\n📤 Перешліть тим, хто давно не був у Херсоні.")


def phone(st, now, bot):
    what, num, why = _next(st, "phone", NUMBERS)
    return (pic_big("Збережіть собі", what, num, why),
            f"☎️ <b>{what}: {num}</b>\n\n{why}\n\n📌 Збережіть номер у телефоні зараз, щоб потім не шукати.\n{SHARE}")


def sunday(st, now, bot):
    order = ("street", "phone") if now.isocalendar()[1] % 2 == 0 else ("phone", "street")
    name = next((x for x in order if x in ON), None)
    return globals()[name](st, now, bot) if name else None


def run(st, bot, now=None, send=None):
    """Called every two minutes; posts the rubric of the day once."""
    now = now or datetime.datetime.now(bot.KYIV)
    name, a, b = SLOTS.get(now.weekday(), ("", 0, 0))
    chan, today = bot.channel_name(), now.date().isoformat()
    if not name or not a <= now.hour < b or not chan or not (name in ON or name == "sunday"):
        return
    r = st.setdefault("rub", {})
    if r.get("d") == today or st.get("auto_off") or bot.AB_NOW or st.get("vb_pic"):
        return                                              # emergency outages or another picture on its way: later, within the slot
    r["d"] = today                                          # before sending: a failure must not repeat the post
    got = globals()[name](st, now, bot)
    if not got:
        return
    png, text = got
    if not png:
        bot.to_channel(text, silent=True)
    else:
        row = [{"text": "🏠 Мій графік", "url": bot.SITE}]
        if bot.links().get("chat"):
            row.append({"text": "💬 Чат сусідів", "url": bot.links()["chat"]})
        res = (send or bot.send_photo)("@" + chan, png, caption=text, name=f"svitlo-{name}-{today}.png",
                                       reply_markup={"inline_keyboard": [row, [{"text": "❤️ Підтримати", "url": bot.JAR}]]})
        if isinstance(res, dict) and res.get("message_id"):
            bot.POSTS.append(res["message_id"])
        import viber
        bot.vb_pic_queue(st, png, viber.plain(text), now.date(), now, prefix="rub-" + name)
    st["posts"] = (st.get("posts", []) + bot.POSTS)[-20:]
    bot.POSTS.clear()
