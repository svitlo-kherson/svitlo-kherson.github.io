"""The Sunday post (12-14, one picture) for the Telegram channel, Viber and Facebook: in turn
    jobs    vacancies of the week with the pay (news.json → jobs); too few — the next one in turn
    street  how a street is called now
    phone   one phone number worth keeping
and two short pieces of other posts: weekend_text() under Friday's riddle (rubric.py), light_text() in the Sunday evening totals
(bot.weekly_channel). The other days belong to rubric.py and bot.weekly_extra.

Never while there is an accident (bot.AB_NOW), with /auto off, on the 1st or on a day with a greeting. To stop one kind, take it out of ON."""
import datetime
import html
import io
import json
import re
import urllib.request

ON = ("jobs", "street", "phone")          # the order of the turn
FROM, TILL = 12, 14
LIMIT = 700          # Viber takes 768 characters under a picture, the site's address is added to them
BG, SOFT = "#fffaf0", "#efe8d8"

SHARE = "📤 Перешліть рідним і сусідам — раптом стане в пригоді."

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

# The numbers are those of bot.py (PHONES, DOCS) and of the site's «Корисні телефони»; test_sunday.py compares them.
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


# ---------- pieces of other posts: plain additions, "" when there is nothing to say ----------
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


def light_text(st, now):
    """Hours without light by черга for the seven days up to yesterday; a week without outages is mentioned once."""
    last = now.date() - datetime.timedelta(days=1)
    cur, n = _hist_week(st, last)
    if n < 6 or not cur:
        return ""
    r = st.setdefault("sun", {})
    if not any(round(v) for v in cur.values()):
        if r.get("calm"):
            return ""
        r["calm"] = True
        return "\n\n💡 <b>Тиждень без планових відключень!</b>"
    r.pop("calm", None)
    avg = sum(cur.values()) / len(cur)
    prev, pn = _hist_week(st, last, 7)
    out = "\n\n💡 <b>Скільки не було світла за тиждень</b> (за графіком і оголошеннями ХМВА, без аварій):\n"
    out += "\n".join(f"• Черга <b>{q}</b>: {round(cur[q])} год" for q in sorted(cur))
    if pn == n and prev:
        diff = round(avg) - round(sum(prev.values()) / len(prev))
        out += "\n" + ("У середньому стільки ж, як минулого тижня." if not diff else
                       f"У середньому на {abs(diff)} год {'більше' if diff > 0 else 'менше'}, ніж минулого тижня.")
    return out


def _forecast():
    u = ("https://api.open-meteo.com/v1/forecast?latitude=46.6354&longitude=32.6169&timezone=Europe%2FKyiv&forecast_days=4"
         "&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max,wind_speed_10m_max")
    with urllib.request.urlopen(u, timeout=10) as r:
        return json.loads(r.read().decode())["daily"]


def weekend_text(fetch=None):
    """Saturday and Sunday, for the Friday post."""
    import bot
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
        print("sunday: no forecast", type(e).__name__)
    if len(rows) != 2:
        return ""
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
    return ("\n\n🌤 <b>Погода на вихідні</b>\n" + "\n".join(f"<b>{x['n']}</b>: {html.escape(tell(x))}" for x in rows) +
            ("\n" + " ".join(adv) if adv else "") + "\n<i>Прогноз: Open-Meteo</i>")


# ---------- the Sunday posts: each returns (picture, text) or None when there is nothing worth saying ----------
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
    r = st.setdefault("sun", {})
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
            "\n\nУсі вакансії й контакти: https://svitlo-kherson.github.io/robota.html\nЗарплати — як в оголошеннях, уточнюйте в роботодавця.\n\n"
            "📤 Знаєте, хто шукає роботу? Перешліть.")
    return pic_rows("Робота в Херсоні", "Вакансії тижня", [(short(t, 36), p) for _, t, p, _ in pick]), text


def _next(st, key, items):
    r = st.setdefault("sun", {})
    i = r.get(key, 0) % len(items)
    r[key] = i + 1
    return items[i]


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


def run(st, now=None, send=None):
    """Called every two minutes; one post on a Sunday."""
    import bot
    import rubric
    import viber
    now = now or datetime.datetime.now(bot.KYIV)
    day, chan = now.date(), bot.channel_name()
    if day.weekday() != 6 or not FROM <= now.hour < TILL or not chan or not ON or day.day == 1 or (day.month, day.day) in rubric.GREETING:
        return
    if day.isoformat() in bot.HOLIDAYS:                     # the holiday post is today's one; this kind keeps its turn for the next Sunday
        return
    r = st.setdefault("sun", {})
    if r.get("d") == day.isoformat() or st.get("auto_off") or bot.AB_NOW.get("why") or st.get("vb_pic"):
        return                                              # an accident or another picture on its way: later, within the two hours
    r["d"] = day.isoformat()                                # before sending: a failure must not repeat the post
    got, name = None, ""
    for _ in ON:
        name = ON[r.get("n", 0) % len(ON)]
        r["n"] = r.get("n", 0) + 1
        got = {"jobs": jobs, "street": street, "phone": phone}[name](st, now, bot)
        if got:
            break
    if not got:
        return
    png, text = got
    row = [{"text": "🏠 Мій графік", "url": bot.SITE}]
    if bot.links().get("chat"):
        row.append({"text": "💬 Чат сусідів", "url": bot.links()["chat"]})
    res = (send or bot.send_photo)("@" + chan, png, caption=text, name=f"svitlo-{name}-{day.isoformat()}.png",
                                   reply_markup={"inline_keyboard": [row, [{"text": "❤️ Підтримати", "url": bot.JAR}]]})
    if isinstance(res, dict) and res.get("message_id"):
        bot.POSTS.append(res["message_id"])
    bot.vb_pic_queue(st, png, viber.plain(text), day, now, prefix="sun-" + name)
    st["posts"] = (st.get("posts", []) + bot.POSTS)[-20:]
    bot.POSTS.clear()
