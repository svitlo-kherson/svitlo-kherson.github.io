"""A picture of today's hours for one підчерга — the same as the site's «🖼 Картинка графіка», for the bot to send.
PNG 1080×1350: the підчерга (and the address), «now», 24 hours (by half an hour), what ХМВА announced / what the schedule says, the site.
Uses only Pillow and the DejaVu fonts kept next to this file. Run: python scripts/card.py 3.2  (writes card-3.2.png)."""
import datetime
import io
import json
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
FONTS = Path(__file__).resolve().parent / "fonts"
KYIV = ZoneInfo("Europe/Kyiv")
W, H = 1080, 1350
INK, YEL, ORG, WHITE, GREY = "#141519", "#ffd23f", "#f2a541", "#ffffff", "#3b3d44"
DAYS = ["Понеділок", "Вівторок", "Середа", "Четвер", "П'ятниця", "Субота", "Неділя"]
MONTHS = ["січня", "лютого", "березня", "квітня", "травня", "червня", "липня", "серпня", "вересня", "жовтня", "листопада", "грудня"]


def _font(size, bold=False):
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    for p in (FONTS / name, Path("/usr/share/fonts/truetype/dejavu") / name):
        if p.exists():
            return ImageFont.truetype(str(p), size)
    return ImageFont.load_default()


def _m(hm):
    h, m = hm.split(":")[:2]
    return int(h) * 60 + int(m)


def _iv(a, b):
    x, y = _m(a), _m(b)
    return (x, y + 1440 if y <= x else y)


def _split(segs):
    out = []
    for x, y in segs:
        if y > 1440:
            out += [(x, 1440), (0, y - 1440)]
        else:
            out.append((x, y))
    return out


def _T(m):
    return f"{(m // 60) % 24:02d}:{m % 60:02d}" if m < 1440 else "24:00"


def hours(data, news, sub, now):
    """(schedule windows, announced windows, is it a day of ХМВА announcements) for today, in minutes."""
    q = next((x for x in data.get("queues", []) if str(x.get("q")) == sub.split(".")[0]), {})
    segs = _split([_iv(a, b) for a, b in q.get("times") or []])
    ad = news.get("date") == now.date().isoformat() and any(
        it.get("subs") for p in news.get("posts", []) if not p.get("cancel") for it in p.get("items") or [])
    an = []
    if ad:
        for p in news.get("posts", []):
            if p.get("cancel"):
                continue
            for it in p.get("items") or []:
                ss = it.get("subs") or []
                if (sub in ss or sub.split(".")[0] in ss) and it.get("from") and it.get("to"):
                    an.append(_iv(it["from"], it["to"]))
        an = _split(list(dict.fromkeys(an)))
    return segs, an, ad


def render(sub, now=None, data=None, news=None, address=""):
    now = now or datetime.datetime.now(KYIV)
    data = data if data is not None else json.loads((ROOT / "data.json").read_text(encoding="utf-8"))
    if news is None:
        try:
            news = json.loads((ROOT / "news.json").read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            news = {}
    segs, an, ad = hours(data, news, sub, now)
    nm = now.hour * 60 + now.minute
    cov = lambda w, m: any(a <= m < b for a, b in w)  # noqa: E731
    mb = [s for s in segs if not any(p < s[1] and s[0] < r for p, r in an)] if ad else []

    def state(k):                      # k: a half hour of the day
        m = k * 30 + 15
        if cov(an, m) or (not ad and cov(segs, m)):
            return "off"
        if ad and k * 30 + 30 > nm and cov(mb, m):
            return "mb"
        return "on"
    off_now = state(nm // 30) == "off"

    img = Image.new("RGB", (W, H), WHITE)
    d = ImageDraw.Draw(img)
    for y in range(H):                                                   # white → light yellow
        t = y / H
        d.line([(0, y), (W, y)], fill=(255, int(255 - 12 * t), int(255 - 59 * t)))
    d.text((64, 56), "Світло Херсон", font=_font(48, True), fill=INK)
    d.text((64, 120), f"{DAYS[now.weekday()]}, {now.day} {MONTHS[now.month - 1]}", font=_font(34), fill=GREY)
    d.rounded_rectangle((64, 196, W - 64, 446), 36, fill=INK)
    d.text((104, 226), "Підчерга для адреси" if address else "Підчерга", font=_font(40, True), fill=YEL)
    if address:
        d.text((104, 284), address[:34] + ("…" if len(address) > 34 else ""), font=_font(34), fill="#e9e6da")
    f = _font(150, True)
    tw = d.textlength(sub, font=f)
    d.text((W - 104 - tw, 262), sub, font=f, fill=YEL)
    d.rounded_rectangle((64, 480, W - 64, 630), 30, fill="#2a2c33" if off_now else YEL)
    d.text((104, 500), "Зараз світла немає" if off_now else "Зараз світло є", font=_font(50, True), fill=YEL if off_now else INK)
    # when it changes
    k0 = nm // 30
    nxt = next((k for k in range(k0 + 1, 48) if (state(k) != "off" if off_now else state(k) in ("off", "mb"))), None)
    if nxt is None and not off_now:
        d.text((104, 570), "сьогодні більше відключень не видно", font=_font(36), fill=GREY)
    if nxt is not None:
        word = "увімкнуть орієнтовно о " if off_now else ("наступне можливе — о " if state(nxt) == "mb" else "вимкнуть о ")
        d.text((104, 570), word + _T(nxt * 30), font=_font(36), fill="#f2efe4" if off_now else GREY)
    d.text((64, 664), "Години сьогодні", font=_font(36, True), fill=INK)
    cw, ch = (W - 128 - 11 * 10) / 12, 92
    col = {"off": INK, "mb": ORG, "on": YEL}
    for r in range(2):
        for i in range(12):
            hr = r * 12 + i
            x, y = 64 + i * (cw + 10), 730 + r * (ch + 64)
            a, b = state(hr * 2), state(hr * 2 + 1)
            if a == b:
                d.rounded_rectangle((x, y, x + cw, y + ch), 14, fill=col[a])
            else:
                d.rounded_rectangle((x, y, x + cw / 2 - 2, y + ch), 10, fill=col[a])
                d.rounded_rectangle((x + cw / 2 + 2, y, x + cw, y + ch), 10, fill=col[b])
            if a == b == "off":
                d.text((x + cw / 2, y + ch / 2), "✕", font=_font(40, True), fill=YEL, anchor="mm")
            elif a == b == "mb":
                d.text((x + cw / 2, y + ch / 2), "?", font=_font(40, True), fill=INK, anchor="mm")
            if hr == nm // 60:
                d.rounded_rectangle((x - 4, y - 4, x + cw + 4, y + ch + 4), 16, outline="#d9480f", width=6)
            d.text((x + cw / 2, y + ch + 30), f"{hr:02d}", font=_font(26), fill=GREY, anchor="mm")
    lx, y = 64, 1056
    for c, t in [(YEL, "світло є"), (INK, "немає")] + ([(ORG, "може бути (графік)")] if ad else []):
        d.rounded_rectangle((lx, y, lx + 34, y + 34), 8, fill=c)
        d.text((lx + 46, y + 17), t, font=_font(28), fill=GREY, anchor="lm")
        lx += 46 + d.textlength(t, font=_font(28)) + 48
    lst = ",  ".join(f"{_T(a)}–{_T(b)}" for a, b in (an if ad else segs))
    pl = ",  ".join(f"{_T(a)}–{_T(b)}" for a, b in segs)

    def fit(text, y, size, bold):
        s = size
        while d.textlength(text, font=_font(s, bold)) > W - 128 and s > 26:
            s -= 2
        d.text((64, y), text, font=_font(s, bold), fill=INK)
    if ad and not an:
        fit(f"ХМВА поки не оголошувала для {sub}.", 1130, 38, True)
        fit(("За графіком можливо: " + pl) if pl else "За графіком відключень немає", 1186, 34, False)
    else:
        fit("ХМВА оголосила без світла:" if ad else "Без світла за графіком:", 1130, 38, True)
        fit(lst or "відключень немає", 1186, 44, True)
    d.text((64, 1280), "Свою чергу за адресою — svitlo-kherson.github.io", font=_font(28), fill=GREY)
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return buf.getvalue()


def tomorrow_rows(data, news, day):
    """[(label, off, maybe)] for the picture of tomorrow: by підчерга when ХМВА already announced tomorrow
    (announced = no light, the rest of the schedule = maybe), otherwise by черга (the schedule = maybe)."""
    nx = news.get("next") or {}
    items = [it for p in nx.get("posts", []) if not p.get("cancel") for it in p.get("items") or []
             if it.get("subs") and it.get("from") and it.get("to")] if nx.get("date") == day.isoformat() else []
    qs = {str(x.get("q")): _split([_iv(a, b) for a, b in x.get("times") or []]) for x in data.get("queues", [])}
    if not items:
        return [(f"{q} черга", [], qs.get(q, [])) for q in sorted(qs)], False
    rows = []
    for q in sorted(qs):
        for k in (1, 2, 3):
            sub = f"{q}.{k}"
            an = _split(list(dict.fromkeys(_iv(it["from"], it["to"]) for it in items if sub in it["subs"] or q in it["subs"])))
            mb = [s_ for s_ in qs.get(q, []) if not any(a < s_[1] and s_[0] < b for a, b in an)]
            rows.append((sub, an, mb))
    return rows, True


def render_tomorrow(day=None, data=None, news=None):
    """1080×1350: tomorrow for the whole city — one row per черга (or підчерга, once ХМВА announced), 24 hours each."""
    day = day or (datetime.datetime.now(KYIV) + datetime.timedelta(days=1)).date()
    data = data if data is not None else json.loads((ROOT / "data.json").read_text(encoding="utf-8"))
    if news is None:
        try:
            news = json.loads((ROOT / "news.json").read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            news = {}
    rows, ann = tomorrow_rows(data, news, day)
    img = Image.new("RGB", (W, H), WHITE)
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / H
        d.line([(0, y), (W, y)], fill=(255, int(255 - 12 * t), int(255 - 59 * t)))
    d.text((64, 52), "Світло Херсон", font=_font(46, True), fill=INK)
    d.text((64, 114), f"Завтра: {DAYS[day.weekday()].lower()}, {day.day} {MONTHS[day.month - 1]}", font=_font(40, True), fill=INK)
    d.text((64, 170), "ХМВА оголосила відключення" if ann else "Коли може не бути світла — за графіком", font=_font(32), fill=GREY)
    LIGHT = "#fff1bd"                                  # paler than the card's yellow: «може не бути» must stand out
    lw = 150 if ann else 190
    x0, top = 64 + lw, 290
    cw = (W - 64 - x0) / 24
    rh = min(150, (1130 - top) / max(1, len(rows)))
    gap = 4 if rh < 60 else 10
    for h in range(0, 25, 3):
        d.text((x0 + h * cw, top - 26), f"{h:02d}", font=_font(26 if rh < 60 else 28), fill=GREY, anchor="mm")
    cov = lambda w, m: any(a <= m < b for a, b in w)  # noqa: E731
    for i, (lab, off, mb) in enumerate(rows):
        y = top + i * rh
        if ann and i and lab.endswith(".1"):
            d.line([(64, y - gap / 2), (W - 64, y - gap / 2)], fill="#d8d2bd", width=2)
        d.text((64, y + (rh - gap) / 2), lab, font=_font(30 if rh < 60 else 38, True), fill=INK, anchor="lm")
        for h in range(24):
            m = h * 60 + 30
            c = INK if cov(off, m) else ORG if cov(mb, m) else LIGHT
            x = x0 + h * cw
            d.rectangle((x + 1, y, x + cw - 1, y + rh - gap), fill=c)
    y = 1160
    lx = 64
    for c, t in [(LIGHT, "світло є"), (INK, "немає (ХМВА)")] * (1 if ann else 0) + [(ORG, "можливо (графік)")] + ([] if ann else [(LIGHT, "світло є")]):
        d.rounded_rectangle((lx, y, lx + 34, y + 34), 8, fill=c, outline="#d8c98f")
        d.text((lx + 46, y + 17), t, font=_font(28), fill=GREY, anchor="lm")
        lx += 46 + d.textlength(t, font=_font(28)) + 44
    d.text((64, 1226), "Точний час — в оголошенні ХМВА: бот і сайт покажуть його одразу." if not ann else
           "Час орієнтовний — диспетчер може змінити.", font=_font(27), fill=GREY)
    d.text((64, 1280), "Свою підчергу за адресою — svitlo-kherson.github.io", font=_font(28), fill=GREY)
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return buf.getvalue()


if __name__ == "__main__":
    if sys.argv[1:2] == ["tomorrow"]:
        Path("card-tomorrow.png").write_bytes(render_tomorrow())
        print("card tomorrow")
        sys.exit(0)
    s = sys.argv[1] if len(sys.argv) > 1 else "3.2"
    Path(f"card-{s}.png").write_bytes(render(s, address=" ".join(sys.argv[2:])))
    print("card", s)
