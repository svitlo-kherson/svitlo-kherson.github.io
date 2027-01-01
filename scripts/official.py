#!/usr/bin/env python3
"""Official pages are watched for the owner: payments, phone numbers, the price of water (01.01.2027, asked by the owner).

  python scripts/official.py          # once a day, 10:00–20:00: read the pages, write official.json, tell the owner what changed
  python scripts/official.py try      # read everything now, print, write and send nothing

Nothing here changes a text for people: the owner gets a message with links and decides. What is watched:
  - the pages our payment cards point to (city_aid.json → src): an amount in hryvnias that appeared or is gone;
  - headlines of the Pension Fund (country and Kherson) and of the Ministry of social policy, only about payments we have or may need;
  - phone numbers: the government's list of hotlines and the pages above; a number of ours that stood there and is gone;
  - posts of the city and of the region saying that a number has changed;
  - once a quarter: a reminder to look at the price of water and at the city's list of phones. Neither can be read by a script.
A change counts after two readings on different days, so a broken page is not news. The first reading only remembers.
"""
import concurrent.futures as cf
import datetime
import html
import json
import os
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "official.json"
KYIV = ZoneInfo("Europe/Kyiv")
WAIT, ALL = 60, 720           # seconds for one page; for all of them together. The Pension Fund answers in 9–20 s, so this runs in its own
                              # workflow (official.yml): in the main loop the bot and the announcements would wait
SILENT = 21                   # days without a successful reading before the owner is told
KEEP = 400                    # headlines and posts remembered

UKC = "https://ukc.gov.ua/a-dovidkova-informatsiya-a/kontakts-ovv/"
CITY_LIST = "https://miskrada-ks.gov.ua/news/vazhlyvi-kontakty/"      # Cloudflare lets no script in; the owner opens it once a quarter
WATER = "https://t.me/s/kherson_miskrada?q=" + urllib.parse.quote("тариф вода")
LISTS = {"https://www.pfu.gov.ua/prestsentr/novini/": "Пенсійний фонд", "https://www.pfu.gov.ua/ks/category/prestsentr/novini/": "Пенсійний фонд, Херсонщина",
         "https://www.msp.gov.ua/press-center/news": "Мінсоцполітики"}
CHANNELS = {"kherson_miskrada": "Міська рада", "khersonskaODA": "Обласна адміністрація"}
ASK = ("новий номер", "номер телефону", "гаряча лінія")
HOSTS = ("www.kmu.gov.ua", "www.pfu.gov.ua", "www.msp.gov.ua", "khoda.gov.ua")      # the cited sites with pages of plain text


def text(page):
    page = re.sub(r"<(script|style|noscript)\b.*?</\1>", " ", page, flags=re.S | re.I)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", page))).strip()


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; svitlo-kherson/1.0)"})
    with urllib.request.urlopen(req, timeout=WAIT) as r:
        return r.read(6_000_000).decode("utf-8", "replace")


# ---------- what is read from a page ----------
MON = r"(?:січня|лютого|березня|квітня|травня|червня|липня|серпня|вересня|жовтня|листопада|грудня)"
END = re.compile(r'class="[^"]*btn-print|Версія для друку|Поділитись новиною|Вас також може зацікавити|class="navigation"|<footer\b')
SUM = re.compile(r"(\d{1,3}(?:[\s\u00a0]\d{3})+|\d+)(?:[.,]\d+)?\s*(тис\.?|тисяч\w*|млн|млрд|мільйон\w*|мільярд\w*)?\s*(?:грн|гривень|гривні|гривня|гривню|₴)", re.I)


def article(page):
    """The text of the article itself, without the menu and «read also»: a new headline there is not a change of the page."""
    page = re.sub(r"<(script|style|noscript|svg)\b.*?</\1>", " ", page, flags=re.S | re.I)
    m = next((x for rx in ('class="editor-content"', 'class="content_single_post"', "<h1") if (x := re.search(rx, page))), None)
    if not m:
        raise ValueError("no article on the page")
    page = page[page.index(">", m.start()) + 1:]
    e = END.search(page)
    return text(page[:page.rfind("<", 0, e.start() + 1)] if e else page)


def sums(t):
    """The amounts of an article in hryvnias, «100 тисяч гривень» and «100 000 грн» are one. Millions are budgets, not payments."""
    out = set()
    for n, k in SUM.findall(t):
        k = k.lower()
        if not k.startswith("м"):
            v = int(re.sub(r"\D", "", n)) * (1000 if k else 1)
            if v >= 100:
                out.add(v)
    return sorted(out)


def has(num, t):
    """Is the number on the page, however it is written: «0-800-505-201», «+38 (099) 25-35-491»."""
    d = re.sub(r"\D", "", num)
    d = d[2:] if len(d) == 12 and d.startswith("380") else d
    sep = r"[\s()\u00a0\u2010-\u2013.-]{0,3}" if len(d) > 6 else r"[\u2010-\u2013-]?"
    return bool(re.search(r"(?<!\d)(?:\+?38" + sep + ")?" + sep.join(d) + r"(?!\d)", t))


def ours():
    """{number: name}. Three-digit numbers never change, short numbers of banks are found in any text."""
    import city_pages
    out = {}
    for rows in city_pages.phones().values():
        for name, _, num, _ in rows:
            out.setdefault(num, name)
    for it in cards():
        for name, _, num, _ in it.get("tel", []):
            out.setdefault(num, name)
    return {n: a for n, a in out.items() if len(n) > 5 or (len(n) == 4 and n[0] == "1")}


def cards():
    return [i for s in json.loads((ROOT / "scripts/city_aid.json").read_text(encoding="utf-8"))["sections"] for i in s["items"]]


def cited():
    """{page: names of our cards}"""
    out = {}
    for it in cards():
        for _, u in it["src"]:
            if urlsplit(u).netloc in HOSTS:
                out.setdefault(u, []).append(it["t"])
    return out


# ---------- headlines and posts ----------
TOPIC = re.compile(r"пенсі[йяїю]|індексац|субсиді|пільг|допомог|доплат|виплат|\bВПО\b|переселен|інвалідн|народженн|компенсац|єВідновлен|зимов\w+ підтримк|прожитков", re.I)
CHANGE = re.compile(r"змін[юиа]|розмір|підвищ|збільш|зрост|індексац|продовж|граничн|уряд|кабмін|запровад|припин|скасу|нов[іаеу]\s|затверд|\b(?:з|із|до)\s+\d{1,2}\s+" + MON, re.I)
SKIP = re.compile(r"фінансуван|профінанс|статистичн|кількіст|графік прийому|зустріч|нарад|семінар|форум|ідентифікац|чорнобил|закупів|бюджетних коштів|механізм", re.I)


def headlines(page):
    """[(address, headline)] of a news list; addresses of articles only, not of the menu."""
    out = {}
    for u, t in re.findall(r'<a\b[^>]*href="([^"#?]+)"[^>]*>(.*?)</a>', page, re.S):
        t = text(t)
        if u.startswith("/press-center/news/"):
            u = "https://www.msp.gov.ua" + u
        elif not (re.match(r"https://www\.pfu\.gov\.ua/(?:ks/)?\d+-", u) and re.search(r"\d{1,2}\s+" + MON + r"\s+20\d\d$", t, re.I)):
            continue
        t = re.sub(r"^\d\d[./]\d\d[./]\d{4}\s*|\s*\d{1,2}\s+" + MON + r"\s+20\d\d$", "", t, flags=re.I)
        if len(t) > 15:
            out.setdefault(u, t)
    return list(out.items())


def matters(t):
    return bool(TOPIC.search(t) and CHANGE.search(t) and not SKIP.search(t))


NEWNUM = re.compile(r"(?:нов(?:ий|і|ого|ому|им)|змін(?:ив|ено|ився|илися|а|ює)\w*)\s+(?:[\w’'-]+\s+){0,2}(?:номер|телефон)|(?:номер|телефон)\w*\s+(?:[\w’'-]+\s+){0,3}(?:змін(?:ив|ено|ил|ює)|(?:тимчасово\s+)?не\s+працю)|(?:попередній|старий)\s+номер", re.I)
NOTNUM = re.compile(r"ЕСОЗ|eSIM|автентиф|газет|журнал|доступ[ау]? до|рахун", re.I)


def said(t):
    """The line of a post that says a phone number has changed, or «»."""
    if not re.search(r"\d[\d\s()-]{2,}\d", t):
        return ""
    return next((x.strip() for x in t.split("\n") if NEWNUM.search(x) and not NOTNUM.search(x)), "")


# ---------- a day ----------
def jobs():
    c = cited()
    j = {u: "card" for u in c} | {UKC: "tel"} | {u: "list" for u in LISTS}
    return j | {f"https://t.me/s/{ch}?q=" + urllib.parse.quote(q): "post" for ch in CHANNELS for q in ASK}


def load(urls, get):
    """{address: page or the exception}, never longer than ALL seconds."""
    def go(u):
        try:
            return get(u)
        except Exception:  # noqa: BLE001
            return get(u)                  # once more: a slow site is not a dead one
    pools, fs = {}, {}
    for u in urls:                         # one at a time from one site
        h = urlsplit(u).netloc
        pools[h] = pools.get(h) or cf.ThreadPoolExecutor(1)
        fs[pools[h].submit(go, u)] = u
    done, late = cf.wait(fs, timeout=ALL)
    for ex in pools.values():
        ex.shutdown(wait=False, cancel_futures=True)
    return {fs[f]: f.exception() or f.result() for f in done} | {fs[f]: TimeoutError("late") for f in late}


def twice(p, key, now, day):
    """A new value of p[key] counts on the second day it is read. Returns the old value when it has just changed."""
    w = key + "?"
    if key not in p:
        p[key] = now
    elif now == p[key]:
        p.pop(w, None)
    elif (p.get(w) or {}).get("v") == now and p[w]["d"] < day:
        old, p[key] = p[key], now
        p.pop(w)
        return old
    elif (p.get(w) or {}).get("v") != now:
        p[w] = {"v": now, "d": day}
    return None


def uah(v):
    return f"{v:,}".replace(",", "\u00a0") + "\u00a0₴"


def update(d, day, get=fetch):
    """Reads everything, changes `d`, returns the lines for the owner."""
    import news
    c, nums, kind, out, now = cited(), ours(), jobs(), [], datetime.date.fromisoformat(day)
    pages, seen = d.setdefault("pages", {}), d.setdefault("seen", [])
    for u in [u for u in pages if u not in kind]:
        del pages[u]                       # the card points elsewhere now
    for u, got in load(kind, get).items():
        k, first, p = kind[u], u not in pages, pages.setdefault(u, {"ok": day})
        who = "«" + "», «".join(c[u]) + "»" if u in c else LISTS.get(u) or ("гарячі лінії уряду" if u == UKC else CHANNELS[urlsplit(u).path.split("/")[-1]])
        try:
            if isinstance(got, Exception):
                raise got
            if k == "card":
                t = article(got)
                if len(t) < 60:
                    raise ValueError("empty article")
                new = sums(t)
                old = twice(p, "sum", new, day)
                if old is not None:
                    gone, come = [uah(x) for x in old if x not in new], [uah(x) for x in new if x not in old]
                    out.append(f"💰 Виплати: змінилися суми на сторінці про {who}." + (" Зникло: " + ", ".join(gone) + "." if gone else "") + (" З’явилося: " + ", ".join(come) + "." if come else "") + "\n" + u)
            elif k == "tel":
                t = text(got)
            elif k == "list":
                rows = headlines(got)
                if not rows:
                    raise ValueError("no headlines")
                for a, h in rows:
                    if a not in seen:
                        seen.append(a)
                        if not first and matters(h):
                            out.append(f"💰 {who}: {h}\n{a}")
            else:
                if "tgme_widget_message" not in got:
                    raise ValueError("no posts")
                for pid, when, t in news.posts(got):
                    a = u.split("?")[0].replace("/s/", "/") + f"/{pid}"
                    if a not in seen and (now - when.date()).days <= 7 and said(t):
                        seen.append(a)
                        if not first:
                            out.append(f"📞 {who} пише про зміну номера: «{said(t)[:200]}»\n{a}")
            if k in ("card", "tel"):
                tel = sorted(n for n in nums if has(n, t))
                if k == "tel" and not tel:
                    raise ValueError("no numbers")
                was = sorted(n for n in p.get("tel", []) if n in nums)      # a number taken off our site is not looked for any more
                p["tel"] = was if "tel" in p else tel
                p["tel"] = sorted(set(p["tel"]) | set(tel))                   # a number of ours that has appeared there
                old = twice(p, "tel", tel, day)
                if old is not None:
                    out.append("📞 Телефони: на офіційній сторінці більше немає номера " + ", ".join(f"{nums[n]} {n}" for n in old if n not in tel) + f". Перевірте, чи він діє\n{u}")
            p["ok"] = day
        except Exception as e:  # noqa: BLE001
            print(f"official: {u} skipped ({type(e).__name__}: {str(e)[:80]})")
            if first:
                del pages[u]               # never read: the first good reading only remembers
                d.setdefault("never", {}).setdefault(u, day)
            last = p["ok"] if not first else d["never"][u]
            if (now - datetime.date.fromisoformat(last)).days > SILENT and u not in d.setdefault("mute", []):
                d["mute"].append(u)
                out.append(f"🔎 Понад {SILENT} день не вдається прочитати сторінку ({who}). Відкрийте її й перевірте самі\n{u}")
        else:
            d.get("never", {}).pop(u, None)
            if u in d.get("mute", []):
                d["mute"].remove(u)
    del seen[:-KEEP]
    q = f"{now.year}-{(now.month + 2) // 3}"
    if d.setdefault("quarter", q) != q:
        d["quarter"] = q
        out.append("💧 Новий квартал: перевірте ціну на воду, автоматично її прочитати ніде. Новини міста про тарифи:\n" + WATER + "\nАбо спитайте у водоканалі: 095 640 09 07. Наша ціна: https://svitlo-kherson.github.io/taryfy.html#water")
        out.append("📞 Заразом звірте телефони зі списком міськради, скриптам її сайт не відкривається:\n" + CITY_LIST + "\nНаші: https://svitlo-kherson.github.io/telefony.html\nВиправити номер: команда /telefon у боті")
    d["tried"] = day
    return out


def message(lines):
    return ("🔎 Офіційні джерела: є що перевірити\n\n" + "\n\n".join(lines[:12]) + (f"\n\nІ ще {len(lines) - 12}, вони прийдуть завтра" if len(lines) > 12 else "")
            + "\n\nНа сайті нічого не змінено. Якщо треба виправити, напишіть у проєкт.")


def main(args, now=None, get=fetch, say=None):
    now = now or datetime.datetime.now(KYIV)
    day = now.date().isoformat()
    d = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    if args[:1] == ["try"]:
        print("\n".join(update(d, day, get)) or "нічого нового")
        for u, p in d["pages"].items():
            print(p["ok"], p.get("sum", ""), p.get("tel", ""), u[:110])
        return
    if not 10 <= now.hour < 20:
        return
    todo = d.get("todo", [])
    if d.get("tried") != day:
        todo = todo + [x for x in update(d, day, get) if x not in todo]
    elif not todo or d.get("sent") == day:
        return
    if todo and d.get("sent") != day:
        if say is None:
            import watchdog
            say = watchdog.say
        if say(message(todo)):             # not delivered: the lines wait for the next time
            todo, d["sent"] = todo[12:], day
    d["todo"] = todo
    OUT.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("official: read", len(d["pages"]), "pages, waiting lines:", len(todo))


if __name__ == "__main__":
    main(sys.argv[1:])
    sys.stdout.flush()
    os._exit(0)                            # a page that is still being read is not waited for
