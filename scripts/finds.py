"""«Знахідка дня» (31.12.2026, the owner chose it by a sample): a photo of Ukrainian nature and a line about the sky. It fills itself.
Photos: quality images of the contest «Вікі любить Землю» on Wikimedia Commons, under free licences: the author, the licence and a link are always
shown and the picture is not altered. Only regions far from the front (REGION) and the same place by the coordinates (near()); no aerial shots, nothing
about the war. What the filter is not sure about is left out. The sky (day length, the moon) is computed here, without the network.

- the site: a block in the section «Місто» (<!--FIND-->), a new photo every day from START; save.sh runs this file, the photo of the day is img/find.jpg;
- Telegram: a topic of the neighbours' chat, DAYS at HOUR, the same photo; the bot makes the topic itself on the first day; the owner gets a silent copy
  with «Прибрати». Switch: ON.
scripts/finds.json: {"items": [{f, t, r, a, l, m}], "day": {"d", "f"}, "used": {f: date}, "col", "try": days of the last good look for new photos and of the last try, "skip": [looked at and refused by hand]}.
bot.json → "fnd": {"d": day of the last post, "tid": the topic, "no": [photos the owner removed]}.

  python scripts/finds.py [2027-01-11]          the site for this day
  python scripts/finds.py collect               look for new photos now"""
import datetime
import hashlib
import html
import json
import math
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from zoneinfo import ZoneInfo

ON = True
START = datetime.date(2027, 1, 11)
DAYS, HOUR, TILL = (0, 2, 4), 15, 18
TOPIC = "Знахідка дня"
REST = 730                                     # days before a photo may come again: two years, as the owner asked
ROOT = Path(__file__).resolve().parent.parent
FILE, PIC, INDEX, BOT = ROOT / "scripts" / "finds.json", ROOT / "img" / "find.jpg", ROOT / "index.html", ROOT / "bot.json"
KYIV = ZoneInfo("Europe/Kyiv")
E = html.escape
MONTHS = ["січня", "лютого", "березня", "квітня", "травня", "червня", "липня", "серпня", "вересня", "жовтня", "листопада", "грудня"]
UA = {"User-Agent": "photo-of-the-day/1.0 (one request at a time)"}

# ---------- which photos ----------
# the first digits of the nature site's number: regions far from the front, everything else is refused
REGION = {"05": "Вінницька область", "07": "Волинська область", "18": "Житомирська область", "21": "Закарпатська область", "26": "Івано-Франківська область",
          "32": "Київська область", "46": "Львівська область", "56": "Рівненська область", "61": "Тернопільська область", "68": "Хмельницька область",
          "71": "Черкаська область", "73": "Чернівецька область", "80": "Київ"}
BAD = re.compile(
    r"війн|воєн|військ|солдат|боєць|бійц|окоп|бункер|\bдот\b|\bдзот|\bтанк|зброя|полігон|окупа|росі[йяї]|російськ|радян|ссср|срср|партизан|битв|\bупа\b|козак.*бит|революц|майдан|"
    r"могил|цвинтар|кладовищ|поховал|мертв|смерт|тліну|загибл|пам['’ʼ]?ятник|хрест|монаст|церкв|\bлавр|собор|каплич|"
    r"\bміст\b|мост[уиі]|вокзал|залізнич|електростанц|\bгес\b|\bгаес\b|гребл|дамб|вишк|антен|радар|аеродром|летовищ|завод|кар['’ʼ]?єр|шахт|прикордон|кордон|"
    r"повітря|з висоти|з неба|згори|\bдрон|квадрокоптер|аерофото|полюва|чапаєв|чапаїв|ленін|комуніс|політ|президент", re.I)
ADMIN = re.compile(r"район|р-н|міськрада|міська рада|лісництв|\bкв\.|\bвул\.|область|обл\.|сільськ|\bсмт\b|урочищ|\bс\.|\bм\.|\bДП\b|\d{3}|\bвид\.", re.I)
LICENCE = re.compile(r"CC BY(?:-SA)? [234]\.0")
SEASON = tuple((re.compile(w, re.I), m) for w, m in ((r"взимку|\bзим|морозн|\bсніг(?!ур)", 1), (r"весн", 4), (r"\bліт[оані]|влітку", 7), (r"осін|восени", 10)))
UKR = re.compile(r"[а-щьюяєіїґ'’ʼ\-«»(),.:—– ]+", re.I)
RUS = re.compile(r"[ыэъё]|[внтк]ая\b|[внтк]ие\b|\bи\b|\bиз\b", re.I)


def near(lat, lon):
    """Coordinates of the west and the centre of the country, away from the sea, the front and the eastern and northern border."""
    return 47.9 <= lat <= 51.6 and 22.0 <= lon <= 32.2 and not (lon > 29.0 and lat > 51.0)


def _clean(s):
    s = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]|]*)\]\]", r"\1", s)
    s = re.sub(r"\{\{\s*(?:wu|w|вікі)\s*\|(?:[^{}|]*\|)*([^{}|]*)\}\}", r"\1", s, flags=re.I)
    s = html.unescape(re.sub(r"<[^>]+>|'''?|\{\{[^{}]*\}\}", " ", s))
    return re.sub(r"\s+([,.])", r"\1", re.sub(r"\s+", " ", s)).strip(" .,;")


def _caption(s):
    """A caption a person can read: Ukrainian words only, no lists of districts and forest squares."""
    s = re.sub(r"\s*\([^)]*[A-Za-z][^)]*\)|\s*\((?:\d+|cropped)\)", "", s)
    s = re.sub(r"[\s,.–-]*\d[\d.\s-]*$", "", s).strip(" .,;–-")
    if re.search(r"(?:^|\s)(?:ім|кв|м|с|р|оз|ур|г|б|та|і|й|у|в|на|з)$", s, re.I) or not UKR.fullmatch(s) or RUS.search(s) or ADMIN.search(s) or not 9 <= len(s) <= 130 or len(re.findall(r"[а-яіїєґ]{3,}", s, re.I)) < 2:
        return ""
    return s[0].upper() + s[1:]


def item(p):
    """A photo of the API's answer → the record for finds.json, or (None, why not)."""
    i = (p.get("imageinfo") or [{}])[0]
    ex = {k: str(v.get("value", "")) for k, v in (i.get("extmetadata") or {}).items()}
    raw = (((p.get("revisions") or [{}])[0].get("slots") or {}).get("main") or {}).get("content", "")
    title = re.sub(r"\.\w+$", "", p["title"].split(":", 1)[1])
    n = re.search(r"NaturalHeritageSite\s*\|\s*(?:1\s*=\s*)?(\d\d)-\d", raw)
    at = (p.get("coordinates") or [{}])[0]
    if not n or n[1] not in REGION or not at.get("lat") or not near(at["lat"], at["lon"]):
        return None, "район"
    if not LICENCE.fullmatch(ex.get("LicenseShortName", "")) or i.get("mime") != "image/jpeg":
        return None, "ліцензія"
    if i.get("width", 0) < 1200 or not 0.9 <= i["width"] / max(1, i["height"]) <= 2.1:
        return None, "формат"
    d = re.search(r"\{\{\s*uk\s*\|\s*(?:1\s*=)?((?:[^{}]|\{\{[^{}]*\}\})*)\}\}", raw)
    desc = _clean(d[1]) if d else ""
    if BAD.search(title + " " + desc):
        return None, "слова"
    t = _caption(title) or _caption(desc.split(". ")[0])
    if not t:
        return None, "підпис"
    m = re.search(r"\b(?:19|20)\d\d-(\d\d)-\d\d", raw[raw.find("date"):][:200])
    m = int(m[1]) if m else 0
    said = next((v for rx, v in SEASON if rx.search(t)), 0)      # «взимку» in the caption is surer than the date of the file
    if said and (not m or min((m - said) % 12, (said - m) % 12) > 2):
        m = said
    if not 1 <= m <= 12:
        return None, "дата"
    a = _clean(re.sub(r"<[^>]+>", "", ex.get("Artist", "")))
    if not 2 <= len(a) <= 60:
        return None, "автор"
    return {"f": p["title"].split(":", 1)[1].replace(" ", "_"), "t": t, "r": REGION[n[1]], "a": a, "l": ex["LicenseShortName"], "m": m}, ""


def thumb(f):
    h, q = hashlib.md5(f.encode()).hexdigest(), urllib.parse.quote(f)
    return f"https://thumb.wikimedia.org/wikipedia/commons/thumb/{h[0]}/{h[:2]}/{q}/960px-{q}"


def page(f):
    return "https://commons.wikimedia.org/wiki/File:" + urllib.parse.quote(f)


def licence(name):
    kind, n = re.fullmatch(r"CC (BY(?:-SA)?) (\d\.\d)", name).groups()
    return f"https://creativecommons.org/licenses/{kind.lower()}/{n}/deed.uk"


def get(url, limit=15, tries=6):
    """Wikimedia answers 429 «come back in a second» when many ask from one network: wait as long as it says and ask again."""
    for n in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=limit) as r:
                return r.read()
        except urllib.error.HTTPError as ex:
            wait = str(ex.headers.get("Retry-After") or 3)
            if ex.code != 429 or n == tries - 1 or not wait.isdigit() or int(wait) > 10:
                raise
            time.sleep(max(3, int(wait)))


def load():
    return json.loads(FILE.read_text(encoding="utf-8"))


def save(d):
    FILE.write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")).replace('{"f":', '\n{"f":') + "\n", encoding="utf-8")


def collect(d, year, fetch=get, end=40):
    """New photos of the last contests: one page after another, no hurry; an error only means «next week»."""
    have, said, new, t = {x["f"] for x in d["items"]} | set(d.get("skip") or []), {x["t"] for x in d["items"]}, 0, time.time()
    for y in (year, year - 1, year - 2):
        more = {}
        while time.time() - t < end:
            q = dict(action="query", format="json", formatversion=2, generator="categorymembers", gcmtitle=f"Category:Quality images from Wiki Loves Earth {y} in Ukraine",
                     gcmtype="file", gcmlimit=25, prop="imageinfo|revisions|coordinates", colimit=50, rvprop="content", rvslots="main", iiprop="extmetadata|size|mime",
                     iiextmetadatafilter="LicenseShortName|Artist", maxlag=5, **more)
            j = json.loads(fetch("https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(q)))
            for p in (j.get("query") or {}).get("pages") or []:
                x = item(p)[0]
                if x and x["f"] not in have and x["t"] not in said:
                    have.add(x["f"])
                    said.add(x["t"])
                    d["items"].append(x)
                    new += 1
            more = j.get("continue") or {}
            if not more:
                break
            time.sleep(3)
    return new


# ---------- the sky over Kherson ----------
LAT = 46.64


def day_minutes(d):
    """From sunrise to sunset, in minutes: the sun's upper edge, with refraction."""
    n = (d - datetime.date(2000, 1, 1)).days
    g = math.radians((357.529 + 0.98560028 * n) % 360)
    lon = math.radians((280.459 + 0.98564736 * n + 1.915 * math.sin(g) + 0.020 * math.sin(2 * g)) % 360)
    dec = math.asin(math.sin(math.radians(23.439)) * math.sin(lon))
    c = (math.sin(math.radians(-0.833)) - math.sin(math.radians(LAT)) * math.sin(dec)) / (math.cos(math.radians(LAT)) * math.cos(dec))
    return round(math.degrees(math.acos(c)) * 8)


def _phase(k):
    """Meeus, the main terms: the moment of phase k (whole — new moon, .5 — full moon), Kyiv time; a few minutes of error."""
    t = k / 1236.85
    jd = 2451550.09766 + 29.530588861 * k + 0.00015437 * t * t
    s, m, f = (math.radians(x) for x in (2.5534 + 29.10535670 * k, 201.5643 + 385.81693528 * k, 160.7108 + 390.67050284 * k))
    new = k == int(k)
    jd += (-0.40720 if new else -0.40614) * math.sin(m) + (0.17241 if new else 0.17302) * math.sin(s) + (0.01608 if new else 0.01614) * math.sin(2 * m) + \
        (0.01039 if new else 0.01043) * math.sin(2 * f) + 0.0074 * math.sin(m - s) - 0.0051 * math.sin(m + s) + 0.0021 * math.sin(2 * s)
    return (datetime.datetime(2000, 1, 1, 12, tzinfo=datetime.timezone.utc) + datetime.timedelta(days=jd - 2451545.0, seconds=-70)).astimezone(KYIV)


def moon(d):
    k = math.floor((d - datetime.date(2000, 1, 6)).days / 29.530588861) - 1
    while _phase(k).date() < d:
        k += 0.5
    when, what = _phase(k).date(), "новий місяць" if k == int(k) else "повний місяць"
    return f"Сьогодні {what}." if when == d else f"{what.capitalize()} буде {when.day} {MONTHS[when.month - 1]}."


def plural(n, one, few, many):
    return one if n % 10 == 1 and n % 100 != 11 else few if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14) else many


def sky(d):
    m, was = day_minutes(d), day_minutes(d - datetime.timedelta(days=7))
    h, mm, diff = m // 60, m % 60, m - was
    mins = lambda n: f"{n} {plural(n, 'хвилину', 'хвилини', 'хвилин')}"  # noqa: E731
    long = f"День триває {h} {plural(h, 'годину', 'години', 'годин')}" + (f" {mins(mm)}" if mm else "")
    return long + (f", на {mins(abs(diff))} {'довше' if diff > 0 else 'коротше'}, ніж тиждень тому. " if diff else ", як і тиждень тому. ") + moon(d)


# ---------- the photo of the day ----------
def pick(d, day, no=()):
    """The season's photos (the month of the shot, one month around), nothing twice in REST days (two years). Winter photos are fewer than winter
    days, so each year has its own half of the list: the second winter gets its share too. Not the same author as yesterday when there is a choice."""
    gap = lambda m: min((m - day.month) % 12, (day.month - m) % 12)  # noqa: E731
    used, last = d.get("used") or {}, (d.get("day") or {}).get("f")
    who = next((x["a"] for x in d["items"] if x["f"] == last), "")
    rest = (day - datetime.timedelta(days=REST)).isoformat()
    ok = [x for x in d["items"] if x["f"] not in no and x["f"] != last]
    fresh = [x for x in ok if used.get(x["f"], "") < rest]
    half = [x for x in fresh if int(hashlib.md5(x["f"].encode()).hexdigest(), 16) % 2 == (day.year + (day.month > 6)) % 2]      # a year from July to June: one winter whole
    fresh = half or fresh
    close = min((max(1, gap(x["m"])) for x in fresh), default=9)
    pool = [x for x in fresh if gap(x["m"]) <= close] or ok
    return min(pool, key=lambda x: (used.get(x["f"], ""), x["a"] == who, gap(x["m"]), hashlib.md5(x["f"].encode()).hexdigest()), default=None)


def removed():
    try:
        return json.loads(BOT.read_text(encoding="utf-8")).get("fnd", {}).get("no") or []
    except Exception:  # noqa: BLE001
        return []


def block(x, day):
    return (f'<div class="fnd" id="znakhidka"><h3>{TOPIC}</h3><img src="img/find.jpg?{day.isoformat()}" alt="{E(x["t"])}" loading="lazy" decoding="async" onerror="this.remove()">'
            f'<b>{E(x["t"])}</b><p>{E(x["r"])}</p><p><strong>Небо {day.day} {MONTHS[day.month - 1]}.</strong> {E(sky(day))}</p>'
            f'<small>Фото: {E(x["a"])}<br><a href="{E(page(x["f"]))}" target="_blank" rel="noopener">Вікісховище</a> · '
            f'<a href="{licence(x["l"])}" target="_blank" rel="noopener">{x["l"]}</a></small></div>')


def put(text):
    old = INDEX.read_text(encoding="utf-8")
    new = re.sub(r"<!--FIND-->.*?<!--/FIND-->", lambda m: f"<!--FIND-->{text}<!--/FIND-->", old, count=1, flags=re.S)
    if new != old:
        INDEX.write_text(new, encoding="utf-8")


def site(day, fetch=get):
    """Once a day a new photo and its block; when the photo cannot be fetched, yesterday's block stays and the next run tries again."""
    if not ON or day < START:
        put("")
        return
    d, no = load(), removed()
    now = d.get("day") or {}
    if now.get("d") != day.isoformat() or now.get("f") in no:
        for _ in range(3):
            x = pick(d, day, no)
            if not x:
                return
            try:
                pic = fetch(thumb(x["f"]))
            except Exception as ex:  # noqa: BLE001
                if getattr(ex, "code", 0) != 404:
                    print("finds: no photo", str(ex)[:80])
                    return
                no = [*no, x["f"]]                # the file was deleted or renamed there: take another
                continue
            if pic[:2] == b"\xff\xd8" and len(pic) > 5000:
                break
            print("finds: not a photo")
            return
        else:
            return
        PIC.write_bytes(pic)
        d["day"] = {"d": day.isoformat(), "f": x["f"]}
        d.setdefault("used", {})[x["f"]] = day.isoformat()
        save(d)
        put(block(x, day))
    if d.get("try", "") < day.isoformat() and d.get("col", "") <= (day - datetime.timedelta(days=7)).isoformat():
        d["try"] = day.isoformat()                # one try a day until it works, then a week's rest
        try:
            print("finds: new photos", collect(d, day.year))
            d["col"] = day.isoformat()
        except Exception as ex:  # noqa: BLE001
            print("finds: collect failed", str(ex)[:80])
        save(d)


# ---------- Telegram ----------
def text(x, day):
    return (f"<b>{E(x['t'])}</b>\n{E(x['r'])}\n\n<b>Небо {day.day} {MONTHS[day.month - 1]}.</b> {E(sky(day))}\n\n"
            f"Фото: {E(x['a'])}, <a href=\"{E(page(x['f']))}\">Вікісховище</a>, <a href=\"{licence(x['l'])}\">{x['l']}</a>")


def _owner(what, rows=None):
    import bot
    for o in bot.admins():
        try:
            bot.api("sendMessage", chat_id=o, text=what, disable_notification=True, **({"reply_markup": {"inline_keyboard": rows}} if rows else {}))
        except Exception as ex:  # noqa: BLE001
            print("bot: finds to the owner failed", str(ex)[:80])


def run(st, now=None):
    """Every cycle: today's photo of the site goes to its topic of the chat, silent; one try a day."""
    import bot
    import rubric
    now = now or datetime.datetime.now(bot.KYIV)
    day, iso, f = now.date(), now.date().isoformat(), st.get("fnd") or {}
    if not ON or day < START or now.weekday() not in DAYS or not HOUR <= now.hour < TILL or f.get("d", "") >= iso:
        return
    if st.get("auto_off") or bot.AB_NOW or rubric.memory_day(day):
        return
    d = load()
    x = next((x for x in d["items"] if x["f"] == (d.get("day") or {}).get("f")), None)
    if (d.get("day") or {}).get("d") != iso or not x or x["f"] in (f.get("no") or []) or not PIC.exists():
        return                                    # the site has no new photo today yet
    chat = bot._chat()
    if not chat:
        return
    f = st.setdefault("fnd", {})
    f["d"] = iso                                  # before sending: one try a day
    try:
        if not f.get("tid"):
            f["tid"] = bot.api("createForumTopic", chat_id=chat, name=TOPIC, icon_color=9367192)["message_thread_id"]
        mid = bot.send_photo(chat, PIC.read_bytes(), text(x, day), name="foto.jpg", thread=f["tid"])["message_id"]
    except Exception as ex:  # noqa: BLE001
        print("bot: finds failed", str(ex)[:120])
        if re.search(r"thread not found|TOPIC_(?:DELETED|ID_INVALID)", str(ex), re.I):
            f.pop("tid", None)                    # the topic was deleted by hand: a new one next time
        _owner(f"⚠️ «{TOPIC}» сьогодні не вийшла в чаті. Наступна спроба за розкладом.")
        return
    bot.bump(st, "finds")
    _owner(f"✅ «{TOPIC}» вийшла в чаті: https://t.me/{chat.lstrip('@')}/{f['tid']}/{mid}", [[{"text": "🗑 Прибрати", "callback_data": f"fd:{mid}"}]])


def tap(st, cb):
    """fd:MESSAGE — the owner takes a photo off: from the chat now, from the site within a quarter of an hour, and it never comes back."""
    import bot
    mid = (cb.get("data") or "").split(":")[-1]
    if cb["from"]["id"] not in bot.admins() or not mid.isdigit():
        bot.answer_cb(cb)
        return
    try:
        bot.api("deleteMessage", chat_id=bot._chat(), message_id=int(mid))
    except Exception as ex:  # noqa: BLE001
        print("bot: finds delete failed", str(ex)[:80])
        bot.answer_cb(cb, text="Не вдалося: бот може прибрати пост лише протягом 48 годин.")
        return
    bot.answer_cb(cb)
    day = load().get("day") or {}
    f = st.setdefault("fnd", {})
    if day.get("f") and day["d"] == f.get("d"):
        f["no"] = [*(f.get("no") or []), day["f"]]
    bot.api("sendMessage", chat_id=cb["message"]["chat"]["id"], text="🗑 Прибрано. На сайті фото зміниться за чверть години.")


if __name__ == "__main__":
    a = sys.argv[1] if len(sys.argv) > 1 else ""
    if a == "collect":
        D = load()
        print("нових фото:", collect(D, datetime.datetime.now(KYIV).year), "усього:", len(D["items"]))
        save(D)
    else:
        site(datetime.date.fromisoformat(a) if a else datetime.datetime.now(KYIV).date())
