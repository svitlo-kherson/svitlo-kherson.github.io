"""Calendar files for the phone: ics/<підчерга>.ics — the hours without light for the next 7 days.
Today and tomorrow: what ХМВА announced (when it did), otherwise the schedule of Херсонобленерго. A reminder 30 minutes before.
The bot writes them on every loop (write_all); a file changes only when the hours or the date change, so the commit is rare.
Phones subscribe once (webcal://…) and the calendar updates by itself. Run: python scripts/ics.py  (writes the files)."""
import datetime
import json
import re
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "ics"
KYIV = ZoneInfo("Europe/Kyiv")
SITE = "https://svitlo-kherson.github.io/"
DAYS = 7


def _m(hm):
    h, m = (hm or "0:0").split(":")[:2]
    return int(h) * 60 + int(m)


def _announced(posts, sub):
    out = []
    for p in posts or []:
        if p.get("cancel"):
            continue
        for it in p.get("items") or []:
            ss = it.get("subs") or []
            if (sub in ss or sub.split(".")[0] in ss) and it.get("from") and it.get("to"):
                out.append((it["from"], it["to"]))
    return list(dict.fromkeys(out))


def _any_items(posts):
    return any(it.get("subs") for p in posts or [] if not p.get("cancel") for it in p.get("items") or [])


def windows(data, news, sub, today):
    """[(start datetime, end datetime, announced?)] for DAYS days from today."""
    q = next((x for x in data.get("queues", []) if str(x.get("q")) == sub.split(".")[0]), None)
    times = [tuple(t) for t in (q or {}).get("times") or []]
    news = news or {}
    nxt = news.get("next") or {}
    out = []
    for i in range(DAYS):
        day = today + datetime.timedelta(days=i)
        src, ann = times, False
        if i == 0 and news.get("date") == day.isoformat() and _any_items(news.get("posts")):
            src, ann = _announced(news.get("posts"), sub), True
        elif i == 1 and nxt.get("date") == day.isoformat() and _any_items(nxt.get("posts")):
            src, ann = _announced(nxt.get("posts"), sub), True
        midnight = datetime.datetime(day.year, day.month, day.day, tzinfo=KYIV)

        def iv(a, b):
            x, y = _m(a), _m(b)
            return (x, y + 1440 if y <= x else y)
        got = [iv(a, b) for a, b in src]
        rows = [(x, y, ann) for x, y in got]
        if ann:                       # the schedule's hours that ХМВА has not announced (yet) stay as «possible»
            rows += [(x, y, False) for x, y in (iv(a, b) for a, b in times) if not any(x < y2 and x2 < y for x2, y2 in got)]
        for x, y, an in sorted(rows):
            out.append((midnight + datetime.timedelta(minutes=x), midnight + datetime.timedelta(minutes=y), an))
    return out


def _fold(line):
    """RFC 5545: lines of at most 75 octets, continued with a space."""
    b = line.encode("utf-8")
    if len(b) <= 75:
        return line
    parts, cur = [], ""
    for ch in line:
        if len((cur + ch).encode("utf-8")) > (75 if not parts else 74):
            parts.append(cur)
            cur = ""
        cur += ch
    parts.append(cur)
    return "\r\n ".join(parts)


def _esc(t):
    return t.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def _z(dt):
    return dt.astimezone(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def build(data, news, sub, today):
    stamp = f"{today:%Y%m%d}T000000Z"
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Svitlo Kherson//UK", "CALSCALE:GREGORIAN", "METHOD:PUBLISH",
             f"X-WR-CALNAME:Світло · підчерга {sub}", "X-WR-TIMEZONE:Europe/Kyiv",
             f"X-WR-CALDESC:{_esc('Години без світла для підчерги ' + sub + ' (Херсон). Точний час — на ' + SITE)}",
             "REFRESH-INTERVAL;VALUE=DURATION:PT1H", "X-PUBLISHED-TTL:PT1H"]
    for a, b, ann in windows(data, news, sub, today):
        title = "🕯 Немає світла (оголошення ХМВА)" if ann else "🕯 Можливе відключення світла"
        desc = (f"Підчерга {sub}. " + ("Так оголосила ХМВА. Час орієнтовний." if ann else
                "За графіком Херсонобленерго. Точний час буде в оголошенні ХМВА.") + f" Перевірити: {SITE}?q={sub}")
        lines += ["BEGIN:VEVENT", f"UID:{sub}-{a:%Y%m%d%H%M}-{'a' if ann else 's'}@svitlo-kherson.github.io", f"DTSTAMP:{stamp}",
                  f"DTSTART:{_z(a)}", f"DTEND:{_z(b)}", f"SUMMARY:{_esc(title)}", f"DESCRIPTION:{_esc(desc)}", f"URL:{SITE}?q={sub}",
                  "TRANSP:TRANSPARENT", "BEGIN:VALARM", "ACTION:DISPLAY", f"DESCRIPTION:{_esc('Через 30 хвилин можливе відключення світла')}",
                  "TRIGGER:-PT30M", "END:VALARM", "END:VEVENT"]
    lines.append("END:VCALENDAR")
    return "\r\n".join(_fold(x) for x in lines) + "\r\n"


def write_all(now=None):
    """Writes ics/<sub>.ics for every підчерга; returns how many files changed."""
    now = now or datetime.datetime.now(KYIV)
    data = json.loads((ROOT / "data.json").read_text(encoding="utf-8"))
    try:
        news = json.loads((ROOT / "news.json").read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        news = {}
    subs = [s["id"] for q in data.get("queues", []) for s in q.get("subs", [])] or [str(q["q"]) for q in data.get("queues", [])]
    OUT.mkdir(exist_ok=True)
    changed = 0
    for sub in subs:
        if not re.fullmatch(r"\d{1,2}(\.\d{1,2})?", sub):
            continue
        p = OUT / f"{sub}.ics"
        txt = build(data, news, sub, now.date())
        old = p.read_bytes().decode("utf-8") if p.exists() else None
        if old != txt:
            p.write_bytes(txt.encode("utf-8"))
            changed += 1
    for p in OUT.glob("*.ics"):              # a підчерга that is no longer in the file
        if p.stem not in subs:
            p.unlink()
            changed += 1
    return changed


if __name__ == "__main__":
    print("ics: changed", write_all())
