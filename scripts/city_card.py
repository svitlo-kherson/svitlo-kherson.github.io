"""The picture over a short city news post (transport, water, gas, heat, light) in Viber and Facebook (02.01.2027): the scene of the site's
section, big words, the colour of the topic. Telegram keeps the text. The words are made from the official text and must never say more than
it does: «один маршрут стоїть» is not «тролейбуси не ходять». When in doubt the picture only names the topic («Зміни в роботі тролейбусів»),
the details are in the text under it. Red is for accidents (card.render_alarm) and is not used here.

  python scripts/city_card.py OUT_DIR      draws samples
The scenes (scripts/city_scenes/*.jpg, 1260×700) are img/p/transport|voda|haz|teplo|svitlo.svg drawn by a browser."""
import datetime
import io
import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance

import brand
import card

SCENES = Path(__file__).resolve().parent / "city_scenes"
# topic: (colour of the plate, its name, where the main thing of the scene is, 0–1 from the left)
LOOK = {"transport": ("#1f5fae", "Транспорт", .42), "water": ("#0a7c93", "Вода", .70), "gas": ("#5f48a6", "Газ", .50),
        "heat": ("#8a5414", "Тепло", .50), "power": ("#2b3040", "Світло", .74)}
WITH = {"water": ("Перебої з водою", "Воду повернули", "Новина про воду"), "gas": ("Перебої з газом", "Газ повернули", "Новина про газ"),
        "heat": ("Перебої з опаленням", "Опалення повернули", "Новина про опалення"), "power": ("Перебої зі світлом", "Світло повернули", "Новина про світло")}
SERVICE = {"water": r"\bвод[аиіоу]|водопостач|водоканал", "gas": r"\bгаз", "heat": r"опален|тепл", "power": r"світл|електропостач|електроенерг|знеструм"}

# a sentence with any of these is not turned into a claim: a plan, a condition, an exception, a part, another day
UNSURE = re.compile(r"\bкрім\b|окрім|за винятком|\bлише\b|\bтільки\b|частков|планов|планує|\bзавтра|\bякщо\b|\bможе\b|можлив|\bбуде\b|\bбудуть\b|"
                    r"\bпісля\b|\bвчора|\bне\s+(?:припин|призупин|відновлен)|\bраніше\b|поступово", re.I)
STOP = re.compile(r"призупинен|призупиня|припинен|припиня|припинив|припинил|\bне\s+(?:працю|ход|курсу|здійсню)", re.I)
BACK = re.compile(r"\bвідновлено\b|\bвідновлен(?:ий|а)\b|\bвідновив(?:ся)?\b|\bвідновил[аи](?:ся|сь)?\b|\bвідновлює(?:ться)?\b|\bвідновлюють(?:ся)?\b", re.I)
GONE = re.compile(r"перебо[їй]|\bбез\s+(?:вод|газ|опален|тепл|світл|електр)|відключен|вимкнен|відсутн|знеструмлен|призупинен|припинен|\bнемає\b", re.I)
TROL, BUS = re.compile(r"тролейбус|електротранспорт", re.I), re.compile(r"автобус|маршрутк|маршрутн\w+ таксі", re.I)


def _said(text):
    return [s for s in re.split(r"(?<=[.!?…])\s+|\n+", text or "") if re.search(r"\w", s)]


def _numbers(s):
    """The routes named in a sentence; None — there is a number nobody can be sure about; [] — no routes are named."""
    s = re.sub(r"\b\d{1,2}[:.]\d\d\b", " ", s)                                   # 15:00, 02.01
    has = re.search(r"маршрут", s, re.I)
    left = re.findall(r"(?<![\w.])(?:№|N)?\s?(\d+)(?!\w)", s)
    if not has:
        return None if left else []
    if not left or any(int(x) > 99 for x in left) or re.search(r"\d+\s+(?:одиниц|тролейбус|автобус|машин|хвилин|годин|" + "|".join(card.MONTHS) + ")", s, re.I):
        return None                                                             # «на маршруті» without its number: one route, not all
    return sorted({int(x) for x in left})


def _list(ns):
    ns = [f"№{n}" for n in ns]
    return ns[0] if len(ns) == 1 else ", ".join(ns[:-1]) + " і " + ns[-1]


def _transport(text):
    trol, bus = bool(TROL.search(text)), bool(BUS.search(text))
    one, many = ("Тролейбус", "Тролейбуси") if trol and not bus else ("Автобус", "Автобуси") if bus and not trol else ("", "")
    plain = {"Тролейбус": "Зміни в роботі тролейбусів", "Автобус": "Зміни в роботі автобусів"}.get(one, "Зміни в роботі транспорту"), ""
    stop, back = [], []
    for s in _said(text):
        x, y = bool(STOP.search(s)), bool(BACK.search(s))
        if not x and not y:
            continue
        ns = _numbers(s)
        if (x and y) or UNSURE.search(s) or ns is None:
            return plain
        (stop if x else back).append((ns, s))
    if not stop and not back and not re.search(r"\bзмін", text, re.I):
        return "Новина про транспорт", ""
    if not one or bool(stop) == bool(back) or len(stop or back) != 1:
        return plain
    ns, s = (stop or back)[0]
    who, pl = (f"{one if len(ns) == 1 else many} {_list(ns)}", len(ns) > 1) if ns else (many, True)
    if len(ns) > 5:
        return plain
    if back:
        return f"{who} знову {'ходять' if pl else 'ходить'}", "ok"
    if re.search(r"дочасн", s, re.I):
        return f"{who} сьогодні {'закінчують' if pl else 'закінчує'} раніше", "stop"
    return f"{who} тимчасово не {'ходять' if pl else 'ходить'}", "stop"


def headline(kind, text):
    """(big words for the picture, its mark: «stop» — something does not work, «ok» — it works again, «» — neither is certain)."""
    if kind == "transport":
        return _transport(text)
    if kind not in WITH:
        return "Новина міста", ""
    gone, back, maybe = False, False, False
    for s in _said(text):
        if not re.search(SERVICE[kind], s, re.I):
            continue
        y, x = bool(BACK.search(s)), bool(GONE.search(s))
        if (x or y) and (UNSURE.search(s) or x and y):
            maybe = True
        gone, back = gone or x, back or y
    bad, good, news = WITH[kind]
    if maybe or gone == back:
        return news, ""
    return (bad, "stop") if gone else (good, "ok")


def _scene(kind, w, h, mark):
    """The scene cut to w×h around its main thing; a little greyer when something does not work."""
    im = Image.open(SCENES / f"{kind if kind in LOOK else 'power'}.jpg").convert("RGB")
    k = max(w / im.width, h / im.height)
    im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
    x = min(max(0, round(im.width * LOOK.get(kind, LOOK["power"])[2] - w / 2)), im.width - w)
    im = im.crop((x, (im.height - h) // 2, x + w, (im.height - h) // 2 + h))
    return ImageEnhance.Color(im).enhance(.35) if mark == "stop" else im


def _mark(img, cx, cy, r, mark):
    """«!» on yellow or a tick on green, drawn: the font has no such signs."""
    if not mark:
        return
    q = 4
    n = round(r * 2 * q)
    im = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d, u = ImageDraw.Draw(im), n / 100
    d.ellipse((0, 0, n - 1, n - 1), fill="#ffffff")
    d.ellipse((7 * u, 7 * u, 93 * u, 93 * u), fill=card.YEL if mark == "stop" else "#1f9d55")
    if mark == "stop":
        d.rounded_rectangle((44 * u, 22 * u, 56 * u, 59 * u), round(6 * u), fill=card.INK)
        d.ellipse((43 * u, 66 * u, 57 * u, 80 * u), fill=card.INK)
    else:
        d.line([(28 * u, 52 * u), (44 * u, 68 * u), (73 * u, 35 * u)], fill="#ffffff", width=round(11 * u), joint="curve")
    im = im.resize((round(r * 2), round(r * 2)), Image.LANCZOS)
    brand.paste(img, cx - r, cy - r, im)


def _wrap(d, text, size, maxw, maxh, least=30):
    """The biggest letters with which the words fit the place: (lines, size)."""
    while True:
        f, lines = card._font(size, True), [""]
        for w in re.sub(r"\b(і|з|зі|не) ", "\\1\u00a0", text).split(" "):
            t = (lines[-1] + " " + w).strip()
            if d.textlength(t, font=f) <= maxw or not lines[-1]:
                lines[-1] = t
            else:
                lines.append(w)
        if size <= least or (len(lines) * size * 1.16 <= maxh and max(d.textlength(x, font=f) for x in lines) <= maxw):
            return lines, size
        size -= 2


def _words(d, text, box, size):
    x1, y1, x2, y2 = box
    lines, size = _wrap(d, text, size, x2 - x1, y2 - y1)
    y = (y1 + y2) / 2 - (len(lines) - 1) * size * .58
    for t in lines:
        d.text(((x1 + x2) / 2, y), t, font=card._font(size, True), fill="#ffffff", anchor="mm")
        y += size * 1.16


def render(items, now, tall=False):
    """items: [(kind, big words, mark)] → PNG. One piece of news: its scene and big words; several: a row for each."""
    W, H = (900, round(900 * card.VB)) if tall else (1200, 675)
    img = Image.new("RGB", (W, H), brand.INK2)
    top, foot = (130, 160) if tall else (92, 112)
    when = f"{now.day} {card.MONTHS[now.month - 1]}, {now:%H:%M}"
    brand.top(img, top, right="" if tall else when)
    d = ImageDraw.Draw(img)
    a, b = top, H - foot
    if len(items) == 1:
        kind, words, mark = items[0]
        colour = LOOK.get(kind, LOOK["power"])[0]
        if tall:
            cut = a + 500
            img.paste(_scene(kind, W, 500, mark), (0, a))
            d.rectangle((0, cut, W, b), fill=colour)
            d.text((W / 2, b - 52), when, font=card._font(40), fill="#e6ecf7", anchor="mm")
            _words(d, words, (44, cut + 70, W - 44, b - 92), 112)
            _mark(img, W / 2, cut, 62, mark)
        else:
            cut = 560
            img.paste(_scene(kind, cut, b - a, mark), (0, a))
            d.rectangle((cut, a, W, b), fill=colour)
            _words(d, words, (cut + 76, a + 24, W - 30, b - 24), 84)
            _mark(img, cut, (a + b) / 2, 50, mark)
    else:
        items = items[:4]
        if tall:
            d.rectangle((0, a, W, a + 84), fill=brand.INK2)
            d.text((W / 2, a + 42), when, font=card._font(40), fill="#e6ecf7", anchor="mm")
            a += 84
        step, pw = (b - a) / len(items), 300 if tall else 330
        for i, (kind, words, mark) in enumerate(items):
            y1, y2 = round(a + step * i), round(a + step * (i + 1))
            d.rectangle((0, y1, W, y2), fill=LOOK.get(kind, LOOK["power"])[0])
            img.paste(_scene(kind, pw, y2 - y1, mark), (0, y1))
            r = min(44, step * .28)
            _words(d, words, (pw + r + 20, y1 + 10, W - 24, y2 - 10), 68)
            _mark(img, pw, (y1 + y2) / 2, r, mark)
            if i:
                d.line((0, y1, W, y1), fill="#ffffff", width=4)
    brand.foot(img, foot, note="Графік за адресою: ")
    out = io.BytesIO()
    img.save(out, "PNG")
    return out.getvalue()


def items(news):
    """[(kind, plain text)] → what render() draws, the same words only once."""
    return list(dict.fromkeys((k, *headline(k, t)) for k, t in news))


if __name__ == "__main__":
    out = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    t = datetime.datetime(2027, 1, 2, 12, 52)
    ONE = {"11": ("transport", "Наразі тимчасово призупинено рух електротранспорту на 11-му маршруті."),
           "nazad": ("transport", "Відновлено рух тролейбусів на 9-му та 12-му маршрутах."),
           "voda": ("water", "Через аварію частина міста без водопостачання."), "gaz": ("gas", "Газопостачання відновлено."),
           "teplo": ("heat", "Перебої з теплопостачанням у частині будинків."), "svitlo": ("power", "У громаді фіксуються перебої з електропостачанням.")}
    for name, x in {**{k: [v] for k, v in ONE.items()}, "razom": [ONE["11"], ONE["voda"], ONE["gaz"]]}.items():
        for tall in (True, False):
            (out / f"{name}-{'viber' if tall else 'facebook'}.png").write_bytes(render(items(x), t, tall))
