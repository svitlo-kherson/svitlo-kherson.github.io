#!/usr/bin/env python3
"""Fetch the official NBU exchange rate (USD, EUR) and write rates.json.

rates.json: {"date": "10.12.2026", "usd": 41.95, "usd_prev": 41.90,
             "eur": 48.70, "eur_prev": 48.80}

"prev" is the rate of the day before. Writes the file only when something
changed. Any network or format error leaves the old file untouched and exits 0,
so a hiccup at the bank never breaks the schedule update.
"""
import datetime, json, sys, urllib.request
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "rates.json"
API = "https://bank.gov.ua/NBUStatService/v1/statdirectory/exchange?json"


def get(date=None):
    url = API + (f"&date={date:%Y%m%d}" if date else "")
    req = urllib.request.Request(url, headers={"User-Agent": "svitlo-kherson/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        rows = json.load(r)
    out = {x["cc"]: float(x["rate"]) for x in rows if x.get("cc") in ("USD", "EUR")}
    day = next((x["exchangedate"] for x in rows if x.get("cc") == "USD"), None)
    if "USD" not in out or "EUR" not in out or not day:
        raise ValueError("no USD/EUR in answer")
    return day, out


def main():
    try:
        day, now = get()
        d = datetime.datetime.strptime(day, "%d.%m.%Y").date()
        _, prev = get(d - datetime.timedelta(days=1))
    except Exception as e:  # noqa: BLE001
        print(f"NBU rates: skipped ({e})")
        return 0
    data = {"date": day,
            "usd": round(now["USD"], 4), "usd_prev": round(prev["USD"], 4),
            "eur": round(now["EUR"], 4), "eur_prev": round(prev["EUR"], 4)}
    old = None
    try:
        old = json.loads(OUT.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        pass
    if old == data:
        print("NBU rates: no change")
        return 0
    OUT.write_text(json.dumps(data, ensure_ascii=False) + "\n", encoding="utf-8")
    print("NBU rates:", data)
    return 0


if __name__ == "__main__":
    sys.exit(main())
