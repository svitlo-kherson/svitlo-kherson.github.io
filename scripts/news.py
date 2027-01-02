#!/usr/bin/env python3
"""Today's outage announcements from the public Telegram channel of the Kherson
city military administration (ХМВА) -> news.json.

Reads the channel's public web page https://t.me/s/kherson_miskrada (no login,
no bot), keeps today's posts (Kyiv time) about planned power outages and pulls
out which черги / підчерги and from-to times, e.g.

  "… відключення електроенергії черги 1 (підчерга 1.3). Орієнтовний час
   відключення: з 09:40 до 11:00."
  -> {"subs": ["1.3"], "from": "09:40", "to": "11:00"}

news.json:
  {"date": "2026-12-10", "source": "https://t.me/kherson_miskrada",
   "posts": [{"id": 85382, "url": ..., "at": "07:34", "text": "...",
              "items": [{"subs": ["1.3"], "from": "09:40", "to": "11:00"}],
              "cancel": false}],
   "next": {"date": "2026-12-11", "posts": [...]}}   # announced for tomorrow

If a post can't be parsed, it is still kept (items empty) so the page can show
its text. Any network or format error leaves the old file untouched.
"""
import datetime, html, json, re, sys, urllib.request
from pathlib import Path
from zoneinfo import ZoneInfo

CHANNEL = "kherson_miskrada"
URL = f"https://t.me/s/{CHANNEL}"
OUT = Path(__file__).resolve().parent.parent / "news.json"
KYIV = ZoneInfo("Europe/Kyiv")

OUTAGE = re.compile(r"відключен\w*\s+(електро|світла)|знеструмлен|графік\w*\s+відключ", re.I)
QUEUE = re.compile(r"(?:\b|під)черг\w*", re.I)
SUBID = re.compile(r"\b([1-6])\.([1-9])\b")
# "з 09:40 до 11:00", "з 8 до 12 години", or a bare "11:30–15:00"
TIME = re.compile(r"(?:з|із|від)\s*(\d{1,2})(?:[:.](\d{2}))?\s*(?:год\w*\.?)?\s*(?:до|по|-|–|—)\s*(\d{1,2})(?:[:.](\d{2}))?"
                  r"|(?<![\d.:])(\d{1,2})[:.](\d{2})\s*(?:-|–|—|до)\s*(\d{1,2})[:.](\d{2})(?!\d)", re.I)
SUBRANGE = re.compile(r"\b([1-6])\.([1-9])\s*[–—-]\s*([1-6])\.([1-9])\b")
LIST = r"[1-6](?![.\d])(?:\s*(?:,|та|і|й)\s*[1-6](?![.\d]))*"
WHOLE_AFTER = re.compile(r"\bчерг\w*\s*№?\s*(" + LIST + ")", re.I)
WHOLE_BEFORE = re.compile(r"(?<![\d.])(" + LIST + r")\s+черг", re.I)
MONTHS = ["січня", "лютого", "березня", "квітня", "травня", "червня", "липня", "серпня",
          "вересня", "жовтня", "листопада", "грудня"]
CITY = [("water", re.compile(r"водопостачан|водопровід|водогін|водогон|без води|подач\w* води|водоканал|немає води|нема води|не буде води", re.I)),
        ("heat", re.compile(r"теплопостачан|опаленн|теплоенерго|гаряч\w* вод|не буде тепла|без тепла", re.I)),
        ("gas", re.compile(r"газопостачан|газопровод|газмереж|херсонгаз|подач\w* газу|без газу|немає газу|газ\w* відключ|відключ\w* газ|не буде газу", re.I)),
        ("transport", re.compile(r"електротранспорт|тролейбус|трамва|автобус|маршрут\w* №|громадськ\w* транспорт|рух транспорту", re.I))]
# less urgent but useful: shown as one short line at the bottom of the city card
INFO = [("aid", re.compile(r"гуманітарн\w*\s+(?:допомог|набор)|видач\w*\s+(?:гуманітар|продуктов|набор|допомог|хліб|ліків|дров|брикет)|продуктов\w*\s+набор|гігієнічн\w*\s+набор|безкоштовн\w*\s+(?:обід|харчуван|хліб)", re.I)),
        ("pay", re.compile(r"виплат|пенсі[йїя]|субсиді|грошов\w*\s+допомог|компенсаці|соціальн\w*\s+допомог", re.I))]


def info_kind(text):
    if DANGER.search(text) or OUTAGE.search(text) and QUEUE.search(text) or city_kind(text):
        return None
    return next((k for k, rx in INFO if rx.search(text)), None)


# a city post is shown only when it is about a disruption or a change people must know about,
# not e.g. a meeting about water tariffs
CHANGE = {"transport": re.compile(r"змін|не курсу|курсуватим|тимчасово|припин|віднов|запуска|запусти|об.?їзд|перекрит|продовж|повернул|вийшл\w* на маршрут", re.I)}
DISRUPT = re.compile(r"відсутн|немає|нема\b|пошкодж|відключ|без (?:води|тепла|газу|опалення)|перебо|аварі|ремонт|припин|обмеж|тиск|не буде|віднов|подач\w* (?:води|тепла|газу)|графік подачі", re.I)
# light gone not by the schedule (accident, attack on the grid) or brought back — no черги in the text
POWER = re.compile(r"перебо\w*\s+(?:зі?|із|в|у)\s+(?:світл|електропостач|електроенерг|енергопостач)|без (?:світла|електропостач\w*|електроенерг\w*|енергопостач\w*|електрики)|знеструмл"
                   r"|аварійн\w*\s+відключ|відключ\w*\s+(?:світла|електро)|(?:відновл|відновил|повертаю|повернул)\w*\s+(?:електропостач|світл|подач\w*\s+електро|енергопостач)"
                   r"|(?:світло|електропостачання|енергопостачання)\b[^.!?\n]{0,40}?(?:віднов|поверн|поверта)"
                   r"|(?:немає|нема|відсутн\w*|зникл\w*|пропал\w*|вимкнул\w*)\s+(?:світл|електр|напруг)"
                   r"|(?:світло|електроенергі\w|напруг\w)\s+(?:зникл|пропал|вимкнул|відсутн|немає)", re.I)


# safety tips and how-to posts mention outages in general — they are not news about light gone right now
ADVICE = re.compile(r"генератор|безпечн|користуйтес|порад|рекоменд|правил[аио]|інструкц|пам[ʼ'’]?ятк|як\s+(?:підготуватис|діяти|вберегт|пережит)", re.I)


def cut(text, n):
    if len(text) <= n:
        return text
    t = text[:n]
    sp = t.rfind(" ")
    return (t[:sp] if sp > n * 0.7 else t).rstrip(" ,.;:-—🔸🔹") + "…"


# meetings, partners, reports, plans — not news a person must act on today
NOT_NEWS = re.compile(r"зустріл|зустріч|делегаці|партнер|обговорил|меморандум|нарад|засідан|візит|подяк|вітаю|тариф|грант|"
                      r"презентац|форум|конференц|робоч\w* поїздк|інвестиц|стратегі|програм\w* розвитк|"
                      # interviews, talk shows, deputies, sessions: someone speaking about the situation, nothing to act on
                      r"в\s+е[тф]ері|на\s+е[тф]ірі|е[тф]ір\w*\s+(?:суспільн|телемарафон|каналу|радіо)|інтерв.?ю|розпові\w*\s+про|у\s+відео\b|"
                      r"більше\s*[-–—:]?\s*(?:у|в)\s+відео|дивіться\s+відео|брифінг|пресконференц|прес-конференц|депутат|сесі[яїюі]\b|"
                      r"звітува|підсумк\w*\s+(?:тижня|року|місяця|роботи)|відзнач\w*\s+(?:працівник|нагород)|нагородил", re.I)


# equipment, gifts, aid received — useful to know, but nothing happened to the light, water or gas today
GOT = re.compile(r"(?:громад\w*|місто|херсон\w*|комунальник\w*|водоканал\w*|жител\w*|мешканц\w*)\s+(?:отримал|отримав|отримує|отримають|отримуватимуть)|пакунк\\w*\\s+тепла|(?:газов\\w*|електричн\\w*)\\s+нагрівач|обігрівач\\w*\\s+(?:для|передал|отримал)|благодійн\\w*\\s+фонд|парті\\w*\\s+допомог|отримал\w*\s+(?:\d+\s+)?(?:генератор|зарядн|станці|обладнан|котельн)"
                 r"|обладнанн\w*\s+(?:буде\s+)?передан|передал\w*\s+(?:\d+\s+)?(?:генератор|зарядн|обладнан)|зарядн\w*\s+станці|гуманітарн\w*\s+організац|від\s+міжнародн|донор\w*|придбал|закупил", re.I)
# «during long outages», «in case of an outage»: outages in general, not light gone now
GENERIC = re.compile(r"(?:під\s+час|у\s+разі|в\s+разі|в\s+умовах|у\s+випадку|на\s+випадок|для|навіть\s+під\s+час|після)\s+(?:\w+\s+){0,2}$", re.I)


def power_now(text):
    """Light gone (or back) now: a POWER phrase that is not «during long outages» and the like."""
    return any(not GENERIC.search(text[max(0, m.start() - 40):m.start()]) for m in POWER.finditer(text))


def city_kind(text):
    if NOT_NEWS.search(text[:500]) or GOT.search(text[:600]):
        return None
    if routes(text):             # the daily «на маршрутах курсують…» post: shown in «Транспорт сьогодні», not as news
        return None
    trn = dict(CITY).get("transport")
    parts = re.split(r"(?<=[.!?…])\s+|\n+", text)
    if trn and any(trn.search(x) and CHANGE["transport"].search(x) for x in parts) and \
            not power_now(" ".join(x for x in parts if not trn.search(x))):   # light at homes told separately: that is the news
        return "transport"       # «через знеструмлення припинив роботу електротранспорт»: about transport, not about light at home
    if power_now(text) and not QUEUE.search(text) and not ADVICE.search(text) and not re.search(r"графік\w* погодинн", text, re.I):
        return "power"
    # the service and what happened to it must be in the same sentence
    for sent in re.split(r"(?<=[.!?…])\s+|\n+", text):
        for k, rx in CITY:
            if rx.search(sent) and (CHANGE.get(k) or DISRUPT).search(sent):
                return k
    return None
# damage to the grid («влучання в об'єкт критичної інфраструктури… тривають відновлювальні роботи»): its text is never shown
# (no posts about strikes), only its time goes to news.json "grid" — the bot's red bar «аварійні відключення» counts it
GRID = re.compile(r"критичн\w*\s+інфраструктур|енергооб.?єкт|об.?єкт\w*\s+енергетик|енергетичн\w*\s+(?:інфраструктур|об.?єкт)|підстанці|"
                  r"лін\w*\s+електропередач|енергосистем", re.I)
GRID_HIT = re.compile(r"пошкодж|відновлювальн|ремонтн\w*\s+робот|незламност|знеструм|без\s+світла|аварійн", re.I)


def grid_hit(text):
    return bool(GRID.search(text) and GRID_HIT.search(text))


# posts about attacks are left out on purpose: this page is not an alert service
DANGER = re.compile(r"шахед|дрон|бпла|тривог|обстріл|ракет|загроз|вибух|укритт|артилер|каб\b|fpv|атак\w*|окупант|ворог\w*", re.I)
WHOLE = re.compile(r"\bчерг[аиі]?\s*№?\s*([1-6])(?![.\d])", re.I)


# other official channels: only their city news (light, water, gas, heat) are taken
EXTRA = {"yaroslavshanko": 10_000_000, "khersonskaODA": 20_000_000}
# the regional administration writes about the whole oblast: take only posts about the city itself
CITY_ONLY = {"khersonskaODA"}
IN_CITY = re.compile(r"\bХерсон(і|а|ом|у)?\b|\bм\.\s*Херсон", re.I)


def fetch(url=URL):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (svitlo-kherson)",
                                               "Accept-Language": "uk,en;q=0.8"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", "replace")


def text_of(fragment):
    t = re.sub(r"<br\s*/?>", "\n", fragment)
    t = re.sub(r"<[^>]+>", "", t)
    return html.unescape(t).replace("\xa0", " ").strip()


def posts(page):
    """[(id, datetime_kyiv, text)] from the channel's web page."""
    out = []
    for block in re.split(r'(?=<div class="tgme_widget_message_wrap)', page)[1:]:
        m = re.search(r'data-post="[^"/]+/(\d+)"', block)
        t = re.search(r'<div class="tgme_widget_message_text[^"]*"[^>]*>(.*?)</div>', block, re.S)
        d = re.search(r'<time[^>]+datetime="([^"]+)"', block)
        if not (m and t and d):
            continue
        try:
            when = datetime.datetime.fromisoformat(d.group(1)).astimezone(KYIV)
        except ValueError:
            continue
        out.append((int(m.group(1)), when, text_of(t.group(1))))
    return out


def subs_in(chunk):
    """Sub-queues named nearest before a time: 1.3 -> ["1.3"]; "черга 2" alone -> ["2"]."""
    chunk = re.sub(r";\s*(?=\d\s*[.,]\s*\d)", ", ", chunk)    # «підчерги 2.1; 2.2; 2.3» is one list, not three sentences
    for seg in reversed([x for x in re.split(r"\n+|(?<=[.!?;])\s+", chunk) if x.strip()]):
        got = subs_one(seg)
        if got:
            return got
    return []


def subs_one(chunk):
    """Sub-queues named in a piece of text: "1.3", "1.1–1.3", "черги 2 та 3", "1 та 2 черги"."""
    # ХМВА typo (29.12.2026): «(підчерги 2,1, 2.2)» — comma inside a subqueue number; leave «черги 1, 2, 3» alone
    chunk = re.sub(r"підчерг\w*\s*\([^)]*\)|підчерг\w*\s+[1-6.,;:\sтаій\-–—]+",
                   lambda m: re.sub(r"(?<![\d.,])([1-6]),([1-9])(?![\d.])", r"\1.\2", m.group(0)), chunk, flags=re.I)
    found = []
    for a, b, c, d in SUBRANGE.findall(chunk):
        if a == c and b <= d:
            found += [f"{a}.{x}" for x in range(int(b), int(d) + 1)]
    rest = SUBRANGE.sub(" ", chunk)
    found += [f"{a}.{b}" for a, b in SUBID.findall(rest)]
    if found:
        return list(dict.fromkeys(found))
    whole = []
    for rx in (WHOLE_AFTER, WHOLE_BEFORE):
        for grp in rx.findall(chunk):
            whole += re.findall(r"[1-6]", grp)
    return list(dict.fromkeys(whole))


def parse(text):
    """[{"subs": [...], "from": "HH:MM", "to": "HH:MM"}] in the order they appear."""
    items, last = [], 0
    ms = list(TIME.finditer(text))
    for k, m in enumerate(ms):
        g = m.groups()
        h1, m1, h2, m2 = g[0:4] if g[0] is not None else g[4:8]
        # "з 1 по 5 грудня" is a date range, not hours: bare numbers count only with "год"
        bare = m1 is None and m2 is None and not re.match(r"\s*год", text[m.end():], re.I)
        if bare or int(h1) > 24 or int(h2) > 24 or int(m1 or 0) > 59 or int(m2 or 0) > 59:
            last = m.end()
            continue
        subs = subs_in(text[last:m.start()])
        if not subs and items:          # "…з 08:00 до 11:00 та з 14:00 до 17:00" — same subs
            subs = items[-1]["subs"]
        if not subs:                    # "з 09:00 до 12:00 … підчерг 5.1 та 5.2" — named after the time
            end = ms[k + 1].start() if k + 1 < len(ms) else len(text)
            after = re.split(r"(?<=[.!?;])\s|\n", text[m.end():end])[0]
            subs = subs_one(after)
        if subs:
            items.append({"subs": list(dict.fromkeys(subs)),
                          "from": f"{int(h1):02d}:{m1 or '00'}",
                          "to": f"{int(h2):02d}:{m2 or '00'}"})
        last = m.end()
    return items


def for_day(text, posted):
    """Which day the post is about: "сьогодні, 10.12" / "завтра" / its own date.
    A date is a dd.mm within a week of the post (so "з 10.30 до 12.00" is never
    taken for a date); "завтра" without a date means the next day."""
    base = posted.date()
    d = _for_day(text, posted)
    # «сьогодні, 14.12» posted on the 15th is a typo in the date: the word wins
    if re.search(r"\bсьогодні\b", text, re.I) and not re.search(r"\bзавтра\b", text, re.I) and d != base:
        return base
    if re.search(r"\bзавтра\b", text, re.I) and not re.search(r"\bсьогодні\b", text, re.I) and d < base + datetime.timedelta(days=1):
        return base + datetime.timedelta(days=1)
    return d


def _for_day(text, posted):
    base = posted.date()
    for m in re.finditer(r"(?<![\d.:])(\d{1,2})\.(\d{2})(?:\.(\d{2,4}))?(?![\d:])", text):
        if re.search(r"(?:з|із|від|до|по|о|об)\s*$", text[max(0, m.start() - 5):m.start()], re.I):
            continue
        for y in (base.year, base.year + 1, base.year - 1):
            try:
                d = datetime.date(y, int(m.group(2)), int(m.group(1)))
            except ValueError:
                break
            if abs((d - base).days) <= 7:
                return d
    m = re.search(r"\b(\d{1,2})\s+(" + "|".join(MONTHS) + r")\b", text, re.I)
    if m:
        for y in (base.year, base.year + 1, base.year - 1):
            try:
                d = datetime.date(y, MONTHS.index(m.group(2).lower()) + 1, int(m.group(1)))
            except ValueError:
                break
            if abs((d - base).days) <= 7:
                return d
    if re.search(r"\bзавтра\b", text, re.I):
        return base + datetime.timedelta(days=1)
    return base


ROUTE_LINE = re.compile(r"[^\w]*((?:\d{1,3}[а-яґєіїa-z]?\s*[,;]\s*)*\d{1,3}[а-яґєіїa-z]?)[\s.]*", re.I)


def routes(text):
    """Daily «на маршрутах курсують…» post -> {"bus": [...], "trol": [...], "nb": 28, "nt": 6} or None."""
    if not re.search(r"маршрут", text, re.I) or not re.search(r"курсу|рух\w* (?:автобус|тролейбус)|діють", text, re.I):
        return None
    mode, bus, trol = None, [], []
    for line in text.splitlines():
        low = line.lower()
        last = max((low.rfind(w), k) for w, k in (("автобус", "bus"), ("тролейбус", "trol")))
        if last[0] >= 0:
            mode = last[1]
            continue
        m = ROUTE_LINE.fullmatch(line.strip())
        if m and mode:
            got = [x.strip() for x in re.split(r"[,;]", m.group(1)) if x.strip()]
            (bus if mode == "bus" else trol).extend(got)
    if not bus and not trol:
        return None
    nb = re.search(r"(\d+)\s+автобус", text, re.I)
    nt = re.search(r"(\d+)\s+тролейбус", text, re.I)
    # «❗️ на 11-му маршруті тимчасово збільшено інтервал…» — a note people should see, shown with the routes
    notes = [re.sub(r"^[\s❗️⚠️!‼️]+|#\w+", "", ln).strip() for ln in text.splitlines()
             if re.match(r"\s*(?:❗|⚠|‼)", ln) or re.search(r"звертаємо увагу|тимчасово|не курсу|змін", ln, re.I)]
    notes = [n for n in notes if len(n) > 10 and not re.search(r"курсують\s+\d+", n, re.I)]
    out = {"bus": bus, "trol": trol, "nb": int(nb.group(1)) if nb else None, "nt": int(nt.group(1)) if nt else None}
    if notes:
        out["note"] = cut(" ".join(notes), 220)
    return out


JOBS_CH = "robotaKS"     # official vacancies of Kherson city community (ХМВА, city council, municipal companies)


def job(text):
    """One vacancy post -> {"org", "title", "pay"} or None."""
    t = re.search(r"Назва вакансії\s*:\s*([^\n]+)", text, re.I)
    if not t:
        return None
    org = next((ln for ln in text.splitlines() if ln.strip()), "")
    org = re.sub(r"^[^\w«\"]+", "", org).strip()
    pay = re.search(r"(?:Розмір заробітної плати|Заробітна плата|Зарплата)\s*:\s*([^\n]+)", text, re.I)
    pay = pay.group(1).strip() if pay else ""
    m = re.match(r"(?:орієнтовно\s+)?([\d\s ]+(?:[,.]\d+)?(?:\s*[-–]\s*[\d\s ]+(?:[,.]\d+)?)?)\s*грн", pay, re.I)
    extra = " + надбавки" if m and "+" in pay else ""
    pay = (re.sub(r"[,.]00\b", "", re.sub(r"\s+", " ", m.group(1))).strip() + " грн" + extra) if m else cut(pay, 60)
    return {"org": cut(org, 90), "title": cut(t.group(1).strip().rstrip("."), 110), "pay": pay}


def jobs(now):
    try:
        page = fetch(f"https://t.me/s/{JOBS_CH}")
    except Exception as e:  # noqa: BLE001
        print(f"news: jobs skipped ({e})")
        return None
    out = []
    for pid, when, text in posts(page):
        j = job(text)
        if j and when >= now - datetime.timedelta(days=14):
            out.append(dict(j, id=pid, url=f"https://t.me/{JOBS_CH}/{pid}", d=f"{when:%Y-%m-%d}"))
    out.sort(key=lambda x: x["id"], reverse=True)
    return out[:8]


# «Рекрутинг Херсон та область» (the owner's choice, 30.12): one vacancy per post; only the city of Kherson, no villages and no Odesa
JOBS_RK = "rekruterkherson"
RK_NO = re.compile(r"військов\w*\s+частин|прикордон|оборонн|мобілізац|вибухотехн|державної\s+таємниц|(?<!\w)(?:ТЦК|ЗСУ)(?!\w)|бригад[аиуі]\w*\s+(?:ЗСУ|НГУ|ТрО)|батальйон", re.I)
RK_KIND = [(r"комунальн\w+\s+некомерційн\w+\s+підприємств\w+", "КНП"), (r"(?:міськ\w+\s+)?комунальн\w+\s+підприємств\w+", "КП"),
           (r"приватн\w+\s+підприємств\w+", "ПП"), (r"товариств\w+\s+з\s+обмежен\w+\s+відповідальніст\w+", "ТОВ"),
           (r"акціонерн\w+\s+товариств\w+", "АТ"), (r"державн\w+\s+установ\w+", "ДУ"), (r"благодійн\w+\s+організаці\w+", "БО"),
           (r"фермерськ\w+\s+господарств\w+", "ФГ")]


def _case(t):
    """«ХЕРСОНСЬКИЙ ЦЕНТР МОЗ УКРАЇНИ» → «Херсонський центр МОЗ України»."""
    t = re.sub(r"\s+", " ", t).strip(" .,:;-–")
    if sum(c.isupper() for c in t) > sum(c.islower() for c in t):
        t = re.sub(r"(?<!\w)(?:херсон|україн|миколаїв|таврі)", lambda m: m[0].capitalize(), t.lower())
        t = re.sub(r"(?<!\w)(?:мвс|моз|дснс|нову)(?!\w)", lambda m: m[0].upper() if m[0] != "нову" else m[0], t)
    return t[:1].upper() + t[1:]


def rk_org(line):
    """The employer as it is called, not «У КОМУНАЛЬНЕ ПІДПРИЄМСТВО … потрібен:». The name of a private person is not repeated."""
    t = re.sub(r"\s*(?:потріб\w*|шукає\w*)\b.*$", "", re.sub(r"^[^\w«\"“]+", "", line), flags=re.I)
    t = re.sub(r"\s*📍.*$", "", re.sub(r"^(?:у|в|до)\s+", "", t, flags=re.I))
    if re.search(r"водопровідно", t, re.I):
        return "Херсонський водоканал"
    if re.match(r"(?:фізичн\w+\s+особ\w+|ФОП)(?!\w)", t, re.I):
        m = re.search(r"\(([^)]{3,60})\)", t)
        return "ФОП" + (", " + re.sub(r"[\"“”«»]", "", _case(m[1])).lower() if m else "")
    q = re.search(r"[\"“«](.+)[\"”»]", t)
    if q:
        kind = next((k for rx, k in RK_KIND if re.search(rx, t[:q.start()], re.I)), "")
        if not kind:
            kind = t[:q.start()].strip() if len(t[:q.start()].strip()) <= 4 else ""
        return cut((kind + " " if kind else "") + "«" + _case(re.sub(r"[\"“”«»]", "", q[1])) + "»", 90)
    if re.search(r"надзвичайних\s+ситуацій", t, re.I):
        return "ДСНС у Херсонській області"
    t = re.sub(r"міністерства\s+внутрішніх\s+справ(?:\s+України)?", "МВС", t, flags=re.I)
    t = _case(t)                                                # «міську раду» → «міська рада»
    t = re.sub(r"(ськ|ков|жавн)у(?!\w)", r"\1а", t) if re.search(r"(?:раду|адміністрацію|гімназію|лікарню|школу)(?!\w)", t) else t
    for a, b in (("раду", "рада"), ("адміністрацію", "адміністрація"), ("гімназію", "гімназія"), ("лікарню", "лікарня"), ("школу", "школа")):
        t = re.sub(rf"(?<!\w){a}(?!\w)", b, t)
    return cut(t.replace("Херсонська району", "Херсонська районна"), 90)


def rk_job(text):
    """One post of the recruiters -> {"org", "title", "pay"}; None when it is not Kherson itself, not a vacancy, or defence work."""
    loc = re.search(r"Локація\s*:?\s*([^\n]+)", text, re.I)
    t = re.search(r"Посада\s*/?\s*професія\s*:\s*([^\n]+)", text, re.I)
    if not loc or not t or not re.match(r"(?:м\.\s*)?Херсон(?!\w)", loc[1].strip(), re.I) or RK_NO.search(text.split("Вимоги", 1)[0]):
        return None
    org = next((ln for ln in text.splitlines() if "🏢" in ln), "")
    pay = re.search(r"З\s*/\s*пл\.?\s*:?\s*([^\n]+)", text, re.I)
    pay = re.sub(r"[,.]00\b", "", pay[1]) if pay else ""
    m = re.match(r"\s*((?:від|до)\s+)?(\d[\d\s\u00a0]*)(?:\s*[-–]\s*(\d[\d\s\u00a0]*))?\s*(?:грн|₴)", pay, re.I)
    num = lambda x: f"{int(re.sub(chr(92) + 'D', '', x)):,}".replace(",", " ")  # noqa: E731
    pay = ((m[1] or "").lower() + " – ".join(num(x) for x in sorted((x for x in (m[2], m[3]) if x), key=lambda x: int(re.sub(r"\D", "", x)))) + " грн") if m else ""
    title = re.sub(r"\s+", " ", re.sub(r"[*_]+", "", t[1])).strip(" .,;")
    return {"org": rk_org(org), "title": cut(title[:1].lower() + title[1:] if not title[:2].isupper() else title, 110), "pay": pay} if title else None


def _stems(t):
    return {w[:5] for w in re.findall(r"[^\W\d_]{4,}", (t or "").lower().replace("водопровідно", "водоканал"))}


def same_job(a, b):
    """The same place of work told twice: one employer and the same trade."""
    oa, ob = _stems(a.get("org")), _stems(b.get("org"))
    wa, wb = [re.findall(r"[^\W\d_]{3,}", (x.get("title") or "").lower().replace("e", "е")) for x in (a, b)]
    return bool(oa and ob and len(oa & ob) >= .6 * min(len(oa), len(ob)) and wa and wb and wa[0] == wb[0] and
                (len(wa) < 2 or len(wb) < 2 or wa[0] not in ("головний", "провідний", "начальник", "судовий", "лікар", "інспектор") or wa[1:3] == wb[1:3]))


def rk_jobs(now, city, old):
    """Vacancies of the recruiters' channel that the city channel does not have. The page shows about 20 posts and the villages push
    Kherson off it, so the ones found earlier stay for two weeks; the first time a few older pages are read too."""
    since = (now - datetime.timedelta(days=14)).date().isoformat()
    got = {j["id"]: j for j in old if j.get("src") == "rk" and j.get("d", "") >= since}
    first, url = not got, f"https://t.me/s/{JOBS_RK}"
    try:
        for _ in range(4 if first else 1):
            ps = posts(fetch(url))
            for pid, when, text in ps:
                got.pop(pid, None)                              # the post was edited: the new text counts
                j = rk_job(text)
                if j and f"{when:%Y-%m-%d}" >= since:
                    got[pid] = dict(j, id=pid, url=f"https://t.me/{JOBS_RK}/{pid}", d=f"{when:%Y-%m-%d}", src="rk")
            if not ps:
                break
            url = f"https://t.me/s/{JOBS_RK}?before={min(p[0] for p in ps)}"
    except Exception as e:  # noqa: BLE001
        print(f"news: recruiters skipped ({e})")
    out = []
    for j in sorted(got.values(), key=lambda x: x["id"], reverse=True):
        if not any(same_job(j, x) for x in city + out):
            out.append(j)
    return out[:16]


# official warnings of dangerous weather (Херсонський обласний центр з гідрометеорології): «❗️Попередження про небезпечні
# метеорологічні явища на 27 грудня 2026 року: По Херсонській області та м.Херсону - Вночі та вранці туман, видимість 200-500 м
# (I рівень небезпечності - жовтий 🟡).» -> {"day": "2026-12-27", "text": "Вночі та вранці туман, видимість 200–500 м", "level": 1, ...}
METEO_CH = "kherson_pogoda"
WARN = re.compile(r"Попередження\s+про\s+небезпечн", re.I)
LEVEL = re.compile(r"\(?\s*\b([IІ]{1,3})\s*рів\w*\s+небезпечност\w*[^)]*\)?", re.I)
WKINDS = [("ice", r"ожеледиц|ожеледь|налипанн|мокрого снігу"), ("snow", r"сніг|хуртовин|заметіл|завірюх"),
          ("frost", r"мороз|заморозк"), ("storm", r"гроз|\bград|шквал"), ("heat", r"спек|пожежн\w* небезпек"),
          ("fog", r"туман"), ("wind", r"вітр|вітер"), ("rain", r"дощ|злив")]
SEVERE = {"ice", "snow", "frost", "storm", "heat"}          # these get their own post in the channels; the rest — one line


def warning(text, when):
    """One warning post -> dict or None (forecasts, radiation reports, reviews are not warnings)."""
    head = re.split(r"🇺🇦|Прогноз погоди|#", text)[0]
    if not WARN.search(head):
        return None
    day = when.date()
    m = re.search(r"\b(\d{1,2})\s+(" + "|".join(MONTHS) + r")", head, re.I)
    if m:
        try:
            day = datetime.date(when.year, MONTHS.index(m.group(2).lower()) + 1, int(m.group(1)))
            if day < when.date() - datetime.timedelta(days=60):
                day = day.replace(year=when.year + 1)
        except ValueError:
            pass
    body = head.split(":", 1)[1] if ":" in head else head
    body = re.sub(r"\s+", " ", body)
    lv = LEVEL.search(body)
    level = len(lv.group(1)) if lv else 1
    body = LEVEL.sub(" ", body)
    body = re.sub(r"(?:^|\s)(?:по|у|в)\s+Херсонськ\w+\s+област\w+\s+та\s+м\.\s*Херсон\w*\s*(?:[-–—]\s*)?", " ", body, flags=re.I)
    body = re.sub(r"\s+20\d\d\s+року", "", body)
    body = re.sub(r"(\d)\s*-\s*(\d)", r"\1–\2", body)
    body = re.sub(r"\s+-\s+", " — ", body)
    body = re.sub(r"\s+([.,])", r"\1", body).strip(" .;—-")
    body = re.sub(r"\s{2,}", " ", body)
    if len(body) < 5:
        return None
    body = re.sub(r"^\d{1,2}\s+(?:" + "|".join(MONTHS) + r")\s+(?=\S)", "", body, flags=re.I) or body   # «27 грудня до кінця дня…»: the date
    body = body[0].upper() + body[1:]                                                                   # is shown anyway
    low = body.lower()
    kinds = [k for k, rx in WKINDS if re.search(rx, low)]
    am = bool(re.search(r"вночі|вранці|першій половині|до ранку", low)) and not re.search(r"вдень|ввечері|протягом доби|другій половині|по обіді", low)
    return {"day": day.isoformat(), "text": cut(body, 220), "level": min(level, 3), "kinds": kinds, "am": am}


def weather(now, page=None):
    """Warnings for today and tomorrow, the newest post per day (a refined warning replaces the earlier one). None: no answer."""
    try:
        page = page if page is not None else fetch(f"https://t.me/s/{METEO_CH}")
    except Exception as e:  # noqa: BLE001
        print(f"news: weather skipped ({e})")
        return None
    today = now.date()
    days = (today.isoformat(), (today + datetime.timedelta(days=1)).isoformat())
    best = {}
    for pid, when, text in posts(page):
        w = warning(text, when)
        if w and w["day"] in days and (w["day"] not in best or best[w["day"]]["id"] < pid):
            best[w["day"]] = dict(w, id=pid, url=f"https://t.me/{METEO_CH}/{pid}", at=f"{when:%H:%M}", d=f"{when:%Y-%m-%d}")
    return [best[d] for d in sorted(best)]


def city_order(p, today=""):
    """The later word last. Two posts of one minute: «UPD» changes what the other says, and the main channel comes after a repost in another one."""
    return (p.get("d") or today, p.get("at") or "", bool(re.match(r"\W*UPD\b", p.get("text") or "", re.I)), -(p["id"] // 10_000_000), p["id"])


TROL = ("4", "9", "11", "12")       # the trolleybus routes of the city
TROL_RE = re.compile(r"тролейбус|електротранспорт|🚎", re.I)
TROL_STOP = re.compile(r"призупин|зупинен|припин|не\s+(?:курсу|працю|здійсню|рухат|їзд)", re.I)
TROL_DONE = re.compile(r"віднов(?!лення)|запрац|запущен|запустил", re.I)
TROL_GO = re.compile(r"працю|курсу|здійсню|рухат|їзд|[ву]\s+роботі", re.I)


def trol_said(text, trol):
    """What one post says: {"all": "stop" | "go" | "", "stop": {routes}, "go": {routes}, "done": it is about the movement restored}.
    Sentence by sentence: «призупинено рух на 11-му маршруті» is about route 11 only, and about the others nothing was said."""
    t = re.sub(r"\d{1,2}:\d{2}", " ", " ".join((text or "").split()))
    t = re.sub(r"(?<=\d)\s*[-–—]\s*\d+", " ", t)                       # «9 - 2»: two trolleybuses on route 9
    t = re.sub(r"\bза\s+\d+\s+маршрут|\d+\s*(?:одиниц|тролейбус|машин|вагон|годин|хв|січ|лют|берез|квіт|трав|черв|лип|серп|верес|жовт|листоп|груд)\w*", " ", t, flags=re.I)
    out = {"all": "", "stop": set(), "go": set(), "done": False}
    for s in re.split(r"[.!?;]+(?=\s|$)", t):
        parts = s.split(",") if TROL_STOP.search(s) and (TROL_DONE.search(s) or TROL_GO.search(TROL_STOP.sub(" ", s))) else [s]
        for x in parts:
            if re.search(r"повідомимо|буде\s+віднов|плану[юєв]|очіку", x, re.I) or re.search(r"автобус", x, re.I) and not TROL_RE.search(x):
                continue
            nums = {n for n in re.findall(r"(?<!\d)\d{1,2}(?!\d)", x) if n in TROL or n in trol}
            stop, done = bool(TROL_STOP.search(x)), bool(TROL_DONE.search(x))
            if stop:
                if re.search(r"(?<!\w)(?:о?крім|за винятком)(?!\w)", x, re.I) and nums:
                    nums = set(trol) - nums
                if nums:
                    out["stop"] |= nums
                elif not re.search(r"частково|маршрут\w*\s*№?\s*\d", x, re.I):
                    out["all"] = "stop"
            elif nums and (done or TROL_GO.search(x)):
                out["go"] |= nums
                out["done"] |= done
            elif done and not re.search(r"частково|поступово|електропостач|світл", x, re.I):
                out["all"], out["done"] = "go", True
            elif done:
                out["done"] = True
    return out


def trol_state(nj, today):
    """The trolleybuses after all of today's posts that are newer than the morning list, in their order:
    {"at": the last word, "off": {route: the time when it was said that it stands}, "wait": [routes of which nobody said yet that they go again],
     "add": [routes that started after the list]}. {} when nothing was said. Used by transport.html and, through news.json, by the main page."""
    t = (nj or {}).get("transport") or {}
    t = t if t.get("d") == today else {}
    trol, off, whole, wait, add, at = list(t.get("trol") or []), {}, set(), set(), set(), ""
    ps = [p for p in (nj or {}).get("city") or [] if p.get("kind") == "transport" and p.get("d") == today and (p.get("at") or "") > (t.get("at") or "") and TROL_RE.search(p.get("text") or "")]
    for p in sorted(ps, key=lambda p: p.get("at") or ""):               # one minute: the order of the list (city_order)
        s, when = trol_said(p["text"], trol), p.get("at") or ""
        if not (s["all"] or s["stop"] or s["go"]):
            continue
        at, every = when, set(trol) | add
        if s["all"] == "stop":
            off, whole, wait = {x: when for x in every}, set(every), set()
        if s["all"] == "go" and not s["go"]:
            off, whole, wait = {}, set(), set()
        go, stop = s["go"] - s["stop"], s["stop"]
        add |= go - set(trol)
        if s["all"] != "stop" and not stop and (len(go) > 1 or s["done"]) and go:              # «відновлено на 9-му та 12-му», «працюють 9 і 12»: the others are not named
            wait |= {x for x in every - go if x in whole} if off or wait else every - go
        for x in go | wait:
            off.pop(x, None)
        wait -= go | stop
        for x in stop & every:
            off[x] = when
        whole = (whole & set(off)) - stop
    if not at:
        return {}
    k = lambda x: (int(re.match(r"\d+", x)[0]), x)  # noqa: E731
    return {"at": at, "off": {x: off[x] for x in sorted(off, key=k)}, "wait": sorted(wait, key=k), "add": sorted(add, key=k)}


def reparsed(p):
    """A post kept from the earlier file: read its text again, so an improved parser fixes it too (not only fresh posts)."""
    if p.get("cancel") or not p.get("text"):
        return p
    its = parse(p["text"])
    return dict(p, items=its) if its else p


def ann_last(nj):
    """The last day for which ХМВА announced outages, «» when unknown."""
    nj = nj or {}
    return nj.get("ann_d") or (nj.get("date") if any(p.get("items") and not p.get("cancel") for p in nj.get("posts") or []) else "") or ""


def main():
    try:
        page = fetch()
    except Exception as e:  # noqa: BLE001
        print(f"news: skipped ({e})")
        return 0
    now = datetime.datetime.now(KYIV)
    today = now.date()
    tomorrow = today + datetime.timedelta(days=1)
    recent = now - datetime.timedelta(hours=12)   # city news stay on the page across midnight
    keep, city, nxt = [], [], []
    trn = None
    info = []

    def take_info(ch, off, pid, when, text):
        k = info_kind(text)
        if k and when >= now - datetime.timedelta(hours=24):
            info.append({"id": off + pid, "url": f"https://t.me/{ch}/{pid}", "at": f"{when:%H:%M}", "d": f"{when:%Y-%m-%d}",
                         "kind": k, "text": cut(text, 300)})

    grid = []

    def take_grid(ch, off, pid, when, text):
        if grid_hit(text) and when >= now - datetime.timedelta(hours=6):
            grid.append({"id": off + pid, "d": f"{when:%Y-%m-%d}", "at": f"{when:%H:%M}"})

    def take_routes(ch, pid, when, text):
        nonlocal trn
        r = routes(text)
        if r and when.date() == today and (not trn or (trn["d"], trn["at"]) <= (f"{when:%Y-%m-%d}", f"{when:%H:%M}")):
            trn = dict(r, url=f"https://t.me/{ch}/{pid}", at=f"{when:%H:%M}", d=f"{when:%Y-%m-%d}")
    for ch, off in EXTRA.items():
        try:
            for pid, when, text in posts(fetch(f"https://t.me/s/{ch}")):
                if ch in CITY_ONLY and not IN_CITY.search(text):
                    continue
                take_routes(ch, pid, when, text)
                take_info(ch, off, pid, when, text)
                take_grid(ch, off, pid, when, text)
                if OUTAGE.search(text) and QUEUE.search(text):
                    # the same outage announcement can come from another official channel first
                    day = for_day(text, when)
                    its = parse(text)
                    if its and day in (today, tomorrow):
                        (keep if day == today else nxt).append({
                            "id": off + pid, "url": f"https://t.me/{ch}/{pid}", "at": f"{when:%H:%M}",
                            "posted": f"{when:%d.%m}", "text": cut(text, 600), "items": its,
                            "cancel": bool(re.search(r"скасован|не відбудет|не буде відключ", text, re.I))})
                    continue
                kind = city_kind(text)
                if kind and when >= recent and (not DANGER.search(text) or kind == "power"):
                    city.append({"id": off + pid, "url": f"https://t.me/{ch}/{pid}", "at": f"{when:%H:%M}", "d": f"{when:%Y-%m-%d}",
                                 "kind": kind, "text": cut(text, 500)})
        except Exception as e:  # noqa: BLE001
            print(f"news: {ch} skipped ({e})")
    for pid, when, text in posts(page):
        take_routes(CHANNEL, pid, when, text)
        take_info(CHANNEL, 0, pid, when, text)
        take_grid(CHANNEL, 0, pid, when, text)
        if when >= recent and (not DANGER.search(text) or city_kind(text) == "power") and not (OUTAGE.search(text) and QUEUE.search(text)):
            kind = city_kind(text)
            if kind:
                city.append({"id": pid, "url": f"https://t.me/{CHANNEL}/{pid}", "at": f"{when:%H:%M}", "d": f"{when:%Y-%m-%d}",
                             "kind": kind, "text": cut(text, 500)})
        if not OUTAGE.search(text) or not QUEUE.search(text):
            continue
        day = for_day(text, when)
        if day not in (today, tomorrow):
            continue
        (keep if day == today else nxt).append({
            "id": pid, "url": f"https://t.me/{CHANNEL}/{pid}", "at": f"{when:%H:%M}",
            "posted": f"{when:%d.%m}", "text": cut(text, 600), "items": parse(text),
            "cancel": bool(re.search(r"скасован|не відбудет|не буде відключ", text, re.I))})
    try:
        old = json.loads(OUT.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        old = None
    # the channel is busy (air alerts), so a morning post can scroll off the page
    # within an hour: keep today's posts found earlier
    if old and old.get("date") == today.isoformat():
        seen = {p["id"] for p in keep}
        keep += [reparsed(p) for p in old.get("posts", []) if p.get("id") not in seen]
    if old:
        def fresh_city(p):
            try:
                t = datetime.datetime.fromisoformat(f'{p.get("d") or old.get("date")}T{p["at"]}').replace(tzinfo=KYIV)
            except Exception:  # noqa: BLE001
                return False
            return t >= recent
        seen = {p["id"] for p in city}
        city += [dict(p, d=p.get("d") or old.get("date")) for p in old.get("city", [])
                 if p.get("id") not in seen and city_kind(p.get("text", "")) and fresh_city(p)]
    old_next = (old or {}).get("next") or {}
    if old_next.get("date") == today.isoformat():      # yesterday's "завтра" is today now
        seen = {p["id"] for p in keep}
        keep += [reparsed(p) for p in old_next.get("posts", []) if p.get("id") not in seen]
    elif old_next.get("date") == tomorrow.isoformat():
        seen = {p["id"] for p in nxt}
        nxt += [reparsed(p) for p in old_next.get("posts", []) if p.get("id") not in seen]
    def dedupe(lst):
        """One announcement per outage: the same підчерги and hours (from any official channel) count once — the earliest."""
        lst.sort(key=lambda p: (p.get("posted", ""), p["at"], p["id"] >= 10_000_000, p["id"]))   # same minute: the main channel wins
        seen, out = set(), []
        for p in lst:
            sig = (p.get("cancel"), json.dumps(p.get("items"), sort_keys=True, ensure_ascii=False))
            if sig in seen:
                continue
            seen.add(sig)
            out.append(p)
        return sorted(out, key=lambda p: (p.get("posted", ""), p["at"], p["id"]))
    seen_ids = set()
    keep = [p for p in keep if not (p["id"] in seen_ids or seen_ids.add(p["id"]))]
    seen_ids = set()
    nxt = [p for p in nxt if not (p["id"] in seen_ids or seen_ids.add(p["id"]))]
    nxt = dedupe(nxt)
    keep = dedupe(keep)
    city.sort(key=lambda p: city_order(p, today.isoformat()))
    # the same news is often posted in both channels: keep the first one
    seen_t, uniq = set(), []
    for p in city:
        k = re.sub(r"\W+", "", p["text"].lower())[:90]
        if k not in seen_t:
            seen_t.add(k)
            uniq.append(p)
    city = uniq
    ot = (old or {}).get("transport")
    if ot and ot.get("d") == today.isoformat() and (not trn or (ot["d"], ot["at"]) > (trn["d"], trn["at"])):
        trn = ot
    seen = {p["id"] for p in info}
    for p in (old or {}).get("info", []):
        try:
            t = datetime.datetime.fromisoformat(f'{p["d"]}T{p["at"]}').replace(tzinfo=KYIV)
        except Exception:  # noqa: BLE001
            continue
        if p.get("id") not in seen and t >= now - datetime.timedelta(hours=24) and info_kind(p.get("text", "")):
            info.append(p)
    info.sort(key=lambda p: (p["d"], p["at"]), reverse=True)
    seen_t, uniq = set(), []
    for p in info:
        k = re.sub(r"\W+", "", p["text"].lower())[:90]
        if k not in seen_t:
            seen_t.add(k)
            uniq.append(p)
    info = uniq[:4]
    seen = {g["id"] for g in grid}             # keep the ones found earlier (the busy channel scrolls them off the page)
    for g in (old or {}).get("grid", []):
        try:
            t = datetime.datetime.fromisoformat(f'{g["d"]}T{g["at"]}').replace(tzinfo=KYIV)
        except Exception:  # noqa: BLE001
            continue
        if g.get("id") not in seen and t >= now - datetime.timedelta(hours=6):
            grid.append(g)
    grid = sorted(grid, key=lambda g: (g["d"], g["at"]))[-6:]
    jb = jobs(now)
    if jb is None:                                  # the channel did not answer: keep what we had
        jb = [j for j in (old or {}).get("jobs", []) if j.get("src") != "rk" and j.get("d", "") >= (today - datetime.timedelta(days=14)).isoformat()]
    jb = jb + rk_jobs(now, jb, (old or {}).get("jobs", []))      # one list for the site and the bot: the city's first, then «src»: "rk"
    wx = weather(now)
    if wx is None:                                  # the weather channel did not answer: keep what is still ahead
        wx = [w for w in (old or {}).get("weather", []) if w.get("day", "") >= today.isoformat()]
    data = {"date": today.isoformat(), "source": f"https://t.me/{CHANNEL}", "posts": keep, "city": city[-12:],
            "next": {"date": tomorrow.isoformat(), "posts": nxt}, "transport": trn, "info": [], "jobs": jb, "weather": wx, "grid": grid}
    if trn:
        trn = {k: v for k, v in trn.items() if k != "now"}
        now_t = trol_state(dict(data, transport=trn), today.isoformat())
        data["transport"] = dict(trn, now=now_t) if now_t else trn      # which trolleybuses stand now: the main page reads it ready
    last = today.isoformat() if any(p["items"] and not p.get("cancel") for p in keep) else ann_last(old)
    if last:
        data["ann_d"] = last                        # the last day with announced outages: until today's first one the schedule is only «possible»
    # «Корисне в місті» (payments, aid) is switched off: officials' posts there were mostly meetings, not help people can use
    if old == data:
        print("news: no change")
        return 0
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("news:", len(keep), "posts today", [p["items"] for p in keep], "| tomorrow:",
          [p["items"] for p in nxt], "| city:", [p["kind"] for p in city])
    return 0


if __name__ == "__main__":
    sys.exit(main())
