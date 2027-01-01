"""A picture of today's hours for one підчерга — the same as the site's «🖼 Картинка графіка», for the bot to send.
PNG 1080×1410: the підчерга (and the address), «now», 24 hours (by half an hour), what ХМВА announced / what the schedule says, the site.
Uses only Pillow and the fonts kept next to this file. The sign, the strips and the evening city are in brand.py. Run: python scripts/card.py 3.2  (writes card-3.2.png)."""
import datetime
import io
import json
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

from PIL import Image, ImageDraw, ImageFont

import brand
import mova
import phonefix

ROOT = Path(__file__).resolve().parent.parent
FONTS = Path(__file__).resolve().parent / "fonts"
KYIV = ZoneInfo("Europe/Kyiv")
W, H = 1080, 1410
VB = 1.47          # Viber (phone screenshots of 1.01.2027): every channel picture stands in one frame, 1.47 times taller than wide; what does not fit is cut off
INK, YEL, ORG, WHITE, GREY = "#141519", "#ffd23f", "#f2a541", "#ffffff", "#3b3d44"
DAYS = ["Понеділок", "Вівторок", "Середа", "Четвер", "П'ятниця", "Субота", "Неділя"]
MONTHS = ["січня", "лютого", "березня", "квітня", "травня", "червня", "липня", "серпня", "вересня", "жовтня", "листопада", "грудня"]


def _font(size, bold=False):
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    for p in (FONTS / ("Rubik-Bold.ttf" if bold else "Rubik-Regular.ttf"), FONTS / name, Path("/usr/share/fonts/truetype/dejavu") / name):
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


def viber_fit(im):
    """The last guard before Viber: a picture of any other shape gets margins in the colour of its edge, so nothing is cut off."""
    w, h = im.size
    if abs(h / w - VB) < .02:
        return im
    nw, nh = (w, round(w * VB)) if h / w < VB else (round(h / VB), h)
    out = Image.new("RGB", (nw, nh), im.getpixel((0, h // 2)))
    out.paste(im, ((nw - w) // 2, (nh - h) // 2))
    return out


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
    brand.top(img, 150, right=f"{DAYS[now.weekday()]}, {now.day} {MONTHS[now.month - 1]}")
    d.rounded_rectangle((64, 196, W - 64, 446), 36, fill=INK)
    d.text((104, 226), "Підчерга для адреси" if address else "Підчерга", font=_font(40, True), fill=YEL)
    if address:
        d.text((104, 284), address[:34] + ("…" if len(address) > 34 else ""), font=_font(34), fill="#e9e6da")
    f = _font(150, True)
    tw = d.textlength(sub, font=f)
    d.text((W - 104 - tw, 262), sub, font=f, fill=YEL)
    d.rounded_rectangle((64, 480, W - 64, 630), 30, fill="#2a2c33" if off_now else YEL)
    d.text((W / 2, 530), "Зараз світла немає" if off_now else "Зараз світло є", font=_font(56, True), fill=YEL if off_now else INK, anchor="mm")
    # when it changes
    k0 = nm // 30
    nxt = next((k for k in range(k0 + 1, 48) if (state(k) != "off" if off_now else state(k) in ("off", "mb"))), None)
    if nxt is None and not off_now:
        d.text((W / 2, 592), "сьогодні більше відключень не видно", font=_font(36), fill=GREY, anchor="mm")
    if nxt is not None:
        word = "увімкнуть орієнтовно о " if off_now else ("наступне можливе — о " if state(nxt) == "mb" else "вимкнуть о ")
        d.text((W / 2, 592), mova.ob(word + _T(nxt * 30)), font=_font(36), fill="#f2efe4" if off_now else GREY, anchor="mm")
    d.text((W / 2, 684), "Години сьогодні", font=_font(38, True), fill=INK, anchor="mm")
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
                d.text((x + cw / 2, y + ch / 2), "×", font=_font(52, True), fill=YEL, anchor="mm")
            elif a == b == "mb":
                d.text((x + cw / 2, y + ch / 2), "?", font=_font(40, True), fill=INK, anchor="mm")
            if hr == nm // 60:
                d.rounded_rectangle((x - 4, y - 4, x + cw + 4, y + ch + 4), 16, outline="#d9480f", width=6)
            d.text((x + cw / 2, y + ch + 30), f"{hr:02d}", font=_font(26), fill=GREY, anchor="mm")
    leg = [(YEL, "світло є"), (INK, "немає")] + ([(ORG, "може бути (графік)")] if ad else [])
    lx, y = (W + 48 - sum(94 + d.textlength(t, font=_font(28)) for _, t in leg)) / 2, 1056
    for c, t in leg:
        d.rounded_rectangle((lx, y, lx + 34, y + 34), 8, fill=c)
        d.text((lx + 46, y + 17), t, font=_font(28), fill=GREY, anchor="lm")
        lx += 46 + d.textlength(t, font=_font(28)) + 48
    lst = ",  ".join(f"{_T(a)}–{_T(b)}" for a, b in (an if ad else segs))
    pl = ",  ".join(f"{_T(a)}–{_T(b)}" for a, b in segs)

    def fit(text, y, size, bold):
        s = size
        while d.textlength(text, font=_font(s, bold)) > W - 128 and s > 26:
            s -= 2
        d.text((W / 2, y), text, font=_font(s, bold), fill=INK, anchor="ma")
    if ad and not an:
        fit(f"ХМВА поки не оголошувала для {sub}.", 1130, 38, True)
        fit(("За графіком можливо: " + pl) if pl else "За графіком відключень немає", 1186, 34, False)
    else:
        fit("ХМВА оголосила без світла:" if ad else "Без світла за графіком:", 1130, 38, True)
        fit(lst or "відключень немає", 1186, 44, True)
    brand.foot(img, 140, note="Графік за адресою: ")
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


def _hm(m):
    return "24:00" if m >= 1440 else f"{m // 60:02d}:{m % 60:02d}"


def tomorrow_groups(rows, ann):
    """Rows with the same hours told once: «1.1 · 1.2» instead of two lines (by черга the rows stay as they are)."""
    if not ann:
        return [(lab.replace(" черга", ""), off, mb) for lab, off, mb in rows]
    out = []
    for lab, off, mb in rows:
        for g in out:
            if g[1] == off and g[2] == mb and g[0][0].split(".")[0] == lab.split(".")[0]:
                g[0].append(lab)
                break
        else:
            out.append(([lab], off, mb))
    return [((g[0][0].split(".")[0] if len(g[0]) == 3 else " · ".join(g[0])), g[1], g[2]) for g in out]   # all three: «2 черга»


def render_tomorrow(day=None, data=None, news=None, title="Завтра"):
    """Tomorrow for the whole city, wide enough that Telegram shows it whole: one line per черга (or group of підчерги once
    ХМВА announced) with the hours written out in big digits, and a thin 24-hour strip under them."""
    day = day or (datetime.datetime.now(KYIV) + datetime.timedelta(days=1)).date()
    data = data if data is not None else json.loads((ROOT / "data.json").read_text(encoding="utf-8"))
    if news is None:
        try:
            news = json.loads((ROOT / "news.json").read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            news = {}
    rows, ann = tomorrow_rows(data, news, day)
    groups = tomorrow_groups(rows, ann)
    WW = 1280
    rh = 112 if len(groups) <= 6 else 92
    top = 276
    HH = top + rh * len(groups) + 220
    HH = max(HH, 960)
    img = Image.new("RGB", (WW, HH), "#fffaf0")
    d = ImageDraw.Draw(img)
    brand.top(img, 116)
    d.text((WW / 2, 172), f"{title}, {DAYS[day.weekday()].lower()}, {day.day} {MONTHS[day.month - 1]}", font=_font(58, True), fill=INK, anchor="mm")
    d.text((WW / 2, 232), "Коли ХМВА оголосила відключення" if ann else "Коли може не бути світла — за графіком", font=_font(36), fill=GREY, anchor="mm")
    x_lab, x_t = 56, 320

    def fit(text, size, bold, maxw):
        while size > 22 and d.textlength(text, font=_font(size, bold)) > maxw:
            size -= 2
        return _font(size, bold)
    lines_all = ["   ".join(f"{_hm(a)}–{_hm(b)}" for a, b in segs) for _, off, mb in groups for segs in (off, mb) if segs]
    wmax = max([d.textlength(x, font=_font(44, True)) for x in lines_all] + [1])
    room0 = WW - 56 - x_t - (d.textlength("можливо: ", font=_font(30)) if ann else 0)
    same = max(22, min(44, int(44 * room0 / wmax)))         # one size for every row: a short row is not bigger than a long one
    for i, (lab, off, mb) in enumerate(groups):
        y = top + i * rh
        if i % 2 == 0:
            d.rounded_rectangle((32, y - 6, WW - 32, y + rh - 14), 18, fill="#fff0c7")
        big = len(lab) <= 2
        lab_t = f"{lab} черга" if big else lab
        d.text((x_lab, y + (rh - 20) / 2), lab_t, font=fit(lab_t, 46 if big else 36, True, x_t - x_lab - 20), fill=INK, anchor="lm")
        parts = [("🔌", "без світла", off, INK)] if off else []
        if mb:
            parts.append(("", "можливо", mb, "#b5530f"))
        x = x_t
        ty = y + (rh - 20) / 2 - (14 if len(parts) > 1 else 0)
        if not parts:
            d.text((x, ty), "без відключень", font=_font(40, True), fill="#2e7d32", anchor="lm")
        for k, (_, word, segs, col) in enumerate(parts):
            line = "   ".join(f"{_hm(a)}–{_hm(b)}" for a, b in segs)
            yy = ty + k * 40
            room = WW - 56 - x
            if ann:
                w0 = d.textlength(word + ": ", font=_font(30))
                d.text((x, yy), word + ": ", font=_font(30), fill=col, anchor="lm")
                d.text((x + w0, yy), line, font=fit(line, same if len(parts) == 1 else min(same, 34), True, room - w0), fill=col, anchor="lm")
            else:
                d.text((x, yy), line, font=fit(line, same, True, room), fill=col, anchor="lm")
    yb = top + rh * len(groups) + 20
    if ann:
        t_ = "Без світла — за оголошенням ХМВА. «Можливо» — інші години графіка."
        d.text((WW / 2, yb), t_, font=fit(t_, 30, False, WW - 112), fill=GREY, anchor="ma")
    else:
        t_ = "Точний час буде в оголошенні ХМВА — бот і сайт покажуть його одразу."
        d.text((WW / 2, yb), t_, font=fit(t_, 30, False, WW - 112), fill=GREY, anchor="ma")
    brand.foot(img, 130, note="Графік за адресою: ")
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return buf.getvalue()


def render_announce_tall(items, day, at=""):
    """The same announcement, TALL for Viber (it shows a picture in a tall frame and cuts the sides of a wide one):
    big hours, then each черга on its line and its підчерги under it."""
    W = 900
    rows = []
    for it in items:
        if not (it.get("subs") and it.get("from")):
            continue
        byq = {}
        for x in it["subs"]:
            byq.setdefault(x.split(".")[0], []).append(x)
        rows.append((f"{it['from']} – {it.get('to', '')}", [(q, byq[q]) for q in sorted(byq, key=lambda q: int(q) if q.isdigit() else 99)]))
    need = 420 + sum(166 + 118 * len(qs) for _, qs in rows) + 170
    W = max(W, round(need / VB))                               # a long list: wider too, so the shape stays the one Viber shows whole
    H = round(W * VB)
    k = min(1.5, 1 + (H - need) / max(1, need - 590) * .8)     # a short list: bigger letters instead of an empty place
    img = Image.new("RGB", (W, H), "#fffaf0")
    d = ImageDraw.Draw(img)
    brand.top(img, 130)
    d.text((W / 2, 190), "ХМВА оголосила", font=_font(66, True), fill=INK, anchor="mm")
    d.text((W / 2, 262), "відключення", font=_font(66, True), fill=INK, anchor="mm")
    y = 336
    d.text((W / 2, y), f"{DAYS[day.weekday()]}, {day.day} {MONTHS[day.month - 1]}" + (mova.ob(f" · о {at}") if at else ""), font=_font(36), fill=GREY, anchor="mm")
    y += 44
    y += max(0, (H - 160 - y - (need - 590) * k) / 2)
    for t, qs in rows:
        d.rounded_rectangle((36, y, W - 36, y + 120 * k), 24, fill=INK)
        d.text((W // 2, y + 28 * k), "без світла", font=_font(round(32 * k)), fill="#f6f4ec", anchor="mm")
        d.text((W // 2, y + 78 * k), t, font=_font(round(64 * k), True), fill=YEL, anchor="mm")
        y += 146 * k
        for q, subs in qs:
            d.text((W // 2, y + 28 * k), f"{q} черга", font=_font(round(54 * k), True), fill=INK, anchor="mm")
            d.text((W // 2, y + 82 * k), ("підчерги " if len(subs) > 1 else "підчерга ") + ", ".join(subs), font=_font(round(40 * k)), fill=GREY, anchor="mm")
            y += 118 * k
        y += 20 * k
    brand.foot(img, 160, note="Графік за адресою: ")
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return buf.getvalue()


def render_announce(items, day, at=""):
    """One ХМВА announcement as a picture for Facebook (a text post there is a small grey line nobody sees):
    big hours, then each черга with its підчерги. items: [{"subs": [...], "from": "12:00", "to": "15:00"}]."""
    W = 1200
    rows = []
    for it in items:
        if not (it.get("subs") and it.get("from")):
            continue
        byq = {}
        for x in it["subs"]:
            byq.setdefault(x.split(".")[0], []).append(x)
        rows.append((f"{it['from']} – {it.get('to', '')}", [(q, byq[q]) for q in sorted(byq, key=lambda q: int(q) if q.isdigit() else 99)]))
    H = 290 + sum(122 + 64 * len(qs) for _, qs in rows) + 150
    img = Image.new("RGB", (W, max(H, 630)), "#fffaf0")
    d = ImageDraw.Draw(img)
    brand.top(img, 110)
    d.text((W / 2, 168), "ХМВА оголосила відключення", font=_font(58, True), fill=INK, anchor="mm")
    d.text((W / 2, 228), f"{DAYS[day.weekday()]}, {day.day} {MONTHS[day.month - 1]}" + (mova.ob(f" · оголошення о {at}") if at else ""), font=_font(34), fill=GREY, anchor="mm")
    y = 276
    for t, qs in rows:
        d.rounded_rectangle((40, y, W - 40, y + 84), 20, fill=INK)
        d.text((76, y + 42), "без світла", font=_font(34), fill="#f6f4ec", anchor="lm")
        d.text((W - 76, y + 42), t, font=_font(56, True), fill=YEL, anchor="rm")
        y += 108
        for q, subs in qs:
            d.text((76, y + 26), f"{q} черга", font=_font(44, True), fill=INK, anchor="lm")
            d.text((330, y + 26), ("підчерги " if len(subs) > 1 else "підчерга ") + ", ".join(subs), font=_font(38), fill=GREY, anchor="lm")
            y += 64
        y += 14
    brand.foot(img, 124, note="Графік за адресою: ")
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return buf.getvalue()


def render_tomorrow_tall(day=None, data=None, news=None, title="Завтра"):
    """The same as render_tomorrow, but TALL (1 : 1.47) for Viber: Viber shows a picture in a tall frame and cuts off the sides
    of a wide one (27.12: the черга numbers were cut). Each черга: its name on one line, its hours under it."""
    day = day or (datetime.datetime.now(KYIV) + datetime.timedelta(days=1)).date()
    data = data if data is not None else json.loads((ROOT / "data.json").read_text(encoding="utf-8"))
    if news is None:
        try:
            news = json.loads((ROOT / "news.json").read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            news = {}
    rows, ann = tomorrow_rows(data, news, day)
    groups = tomorrow_groups(rows, ann)
    WW, top = 900, 300
    tmp = ImageDraw.Draw(Image.new("RGB", (10, 10)))

    def fit(text, size, bold, maxw):
        while size > 22 and tmp.textlength(text, font=_font(size, bold)) > maxw:
            size -= 2
        return _font(size, bold)
    F = 38                                                     # one big size for every time; a long row goes on two lines
    w0m = tmp.textlength("без світла: ", font=_font(28))

    def chunks(segs):
        out, cur = [], []
        for a, b in segs:
            t = f"{_hm(a)}–{_hm(b)}"
            if cur and tmp.textlength("  ".join(cur + [t]), font=_font(F, True)) > WW - 88 - w0m:
                out.append(cur); cur = []
            cur.append(t)
        return out + ([cur] if cur else [])
    while True:                                                # a long list: wider too, so the shape stays the one Viber shows whole
        layout = [[(w, c, ch) for w, segs, c in (("без світла", off, INK), ("можливо", mb, "#b5530f")) if segs for ch in [chunks(segs)]]
                  for _, off, mb in groups]
        heights = [76 + 50 * max(1, sum(len(ch) for _, _, ch in L)) for L in layout]
        HH = round(WW * VB)
        if top + sum(heights) + 240 <= HH:
            break
        WW += 20
    gap = min(40, (HH - 240 - top - sum(heights)) // max(1, len(heights)))      # a short list: the rows stand freer
    heights = [h + gap for h in heights]
    img = Image.new("RGB", (WW, HH), "#fffaf0")
    d = ImageDraw.Draw(img)
    brand.top(img, 130)
    t1 = f"{title}, {DAYS[day.weekday()].lower()}, {day.day} {MONTHS[day.month - 1]}"
    d.text((WW / 2, 186), t1, font=fit(t1, 54, True, WW - 88), fill=INK, anchor="mm")
    t2 = "Коли ХМВА оголосила відключення" if ann else "Коли може не бути світла — за графіком"
    d.text((WW / 2, 244), t2, font=fit(t2, 36, False, WW - 88), fill=GREY, anchor="mm")
    y = top
    for i, ((lab, off, mb), h) in enumerate(zip(groups, heights)):  # noqa: B007
        if i % 2 == 0:
            d.rounded_rectangle((24, y - 8, WW - 24, y + h - 18), 18, fill="#fff0c7")
        big = len(lab) <= 2
        lab_t = f"{lab} черга" if big else ("Підчерги " if "·" in lab or "," in lab else "Підчерга ") + lab
        d.text((44, y + 22), lab_t, font=fit(lab_t, 44 if big else 36, True, WW - 88), fill=INK, anchor="lm")
        yy = y + 22 + 54
        if not layout[i]:
            d.text((44, yy), "без відключень", font=_font(38, True), fill="#2e7d32", anchor="lm")
        for word, col, ch in layout[i]:
            d.text((44, yy), word + ": ", font=_font(28), fill=col, anchor="lm")
            for k, part in enumerate(ch):
                d.text((44 + w0m, yy), "  ".join(part), font=_font(F, True), fill=col, anchor="lm")
                yy += 50
        y += h
    yb = y + 10
    t_ = "Без світла — за оголошенням ХМВА. «Можливо» — інші години графіка." if ann else "Точний час буде в оголошенні ХМВА — бот і сайт покажуть його одразу."
    d.text((WW / 2, yb), t_, font=fit(t_, 28, False, WW - 88), fill=GREY, anchor="ma")
    brand.foot(img, 160, note="Графік за адресою: ")
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return buf.getvalue()


def render_alarm(kind, now, subs=(), tall=False):
    """The red picture over an accident post (30.12.2026): text can't be coloured in Telegram or Viber, a picture can. The same red as
    the bar on the site. kind «city» — «Аварійні відключення» (ab_channel), «subs» — «Світла немає не за графіком» (big_acc_channel).
    tall: for Viber (it cuts the sides of a wide one); wide: Telegram and Facebook. No reason and no source here: they can change
    while the post is up, the text under the picture says them."""
    RED, DARK = "#c62828", "#8e1b1b"
    W, H = (900, round(900 * VB)) if tall else (1200, 675)
    img = Image.new("RGB", (W, H), RED)
    d = ImageDraw.Draw(img)

    def fit(text, size, bold, maxw):
        while size > 22 and d.textlength(text, font=_font(size, bold)) > maxw:
            size -= 2
        return _font(size, bold)
    if kind == "city":
        lines, sub = ["Аварійні", "відключення", "в Херсоні"], "Графік зараз може не діяти"
    else:
        lines, sub = ["Світла немає", "не за графіком"], ("Підчерги: " if len(subs) > 1 else "Підчерга ") + ", ".join(subs) if subs else "Так пишуть сусіди"
    m = 56
    foot, town = (230, 96) if tall else (146, 50)
    # a dark town: no window is lit; the lines are centred between the date and the roofs
    brand.paste(img, 0, H - foot - town, brand.city(W, town, house=DARK, lit="#6f1414", dim="#6f1414"))
    when, f = f"{now.day} {MONTHS[now.month - 1]}, {now:%H:%M}", _font(44 if tall else 38, True)
    bh = 120 if tall else 84                                       # a lightning bolt, drawn: the font has no colour emoji
    x = (W - d.textlength(when, font=f) - bh * .65 - 20) / 2
    y = 100 if tall else 60
    big = brand.night(bh, bh, RED, RED).resize((bh * 4, bh * 4))
    brand.bolt(ImageDraw.Draw(big), bh * 2, bh * 2, bh * 4, YEL)
    img.paste(big.resize((bh, bh), Image.LANCZOS).crop((round(bh * .17), 0, round(bh * .83), bh)), (round(x), round(y - bh / 2)))
    d.text((x + bh * .65 + 20, y), when, font=f, fill=WHITE, anchor="lm")
    size = min(fit(t, 116 if tall else 86 if len(lines) > 2 else 112, True, W - 2 * m).size for t in lines)
    step, fs = size * 1.12, fit(sub, 50 if tall else 42, True, W - 2 * m)
    a, b = y + bh / 2, H - foot - town
    y = a + (b - a - step * len(lines) - fs.size * 1.3) / 2 + step / 2
    for t in lines:
        d.text((W / 2, y), t, font=_font(size, True), fill=WHITE, anchor="mm")
        y += step
    d.text((W / 2, y - step / 2 + fs.size * .75), sub, font=fs, fill=YEL, anchor="mm")
    d.rectangle((0, H - foot, W, H), fill=DARK)
    ph, site = phonefix.fix("Херсонобленерго: 1549, (0552) 48-06-20"), "Ваша підчерга: svitlo-kherson.github.io"
    d.text((W / 2, H - foot * 0.68), ph, font=fit(ph, 42, True, W - 2 * m), fill=WHITE, anchor="mm")
    d.text((W / 2, H - foot * 0.30), site, font=fit(site, 36, False, W - 2 * m), fill=WHITE, anchor="mm")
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
