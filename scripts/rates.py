#!/usr/bin/env python3
"""Exchange rates for the page -> rates.json.

  usd, eur, usd_prev, eur_prev, date  - official NBU rate (and the day before)
  banks.privat.usd = [buy, sell]      - PrivatBank, cash in branches
  banks.mono.usd   = [buy, sell]      - monobank, card
  banks_d.<bank>             - the day the bank last answered (an old answer is not shown as today's)
  hist = {days: ["01.12", ...], usd: [...], eur: [...]} - the NBU rate for the last 30 days, for the small chart
  "buy" is what the bank pays you for 1 USD, "sell" is what you pay the bank.

Every source is optional: if one fails, the others (or the old values) stay.
Writes the file only when something changed. Never fails the job.
"""
import datetime, json, sys, urllib.request
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "rates.json"
UA = {"User-Agent": "svitlo-kherson/1.0"}


def fetch(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
        return json.load(r)


def nbu(date=None):
    url = "https://bank.gov.ua/NBUStatService/v1/statdirectory/exchange?json"
    if date:
        url += f"&date={date:%Y%m%d}"
    rows = fetch(url)
    out = {x["cc"]: float(x["rate"]) for x in rows if x.get("cc") in ("USD", "EUR")}
    day = next((x["exchangedate"] for x in rows if x.get("cc") == "USD"), None)
    if "USD" not in out or "EUR" not in out or not day:
        raise ValueError("NBU: no USD/EUR")
    return day, out


def privat():
    rows = fetch("https://api.privatbank.ua/p24api/pubinfo?exchange&json&coursid=5")
    out = {}
    for x in rows:
        cc = str(x.get("ccy", "")).upper()
        if cc in ("USD", "EUR") and str(x.get("base_ccy", "UAH")).upper() == "UAH":
            out[cc.lower()] = [round(float(x["buy"]), 2), round(float(x["sale"]), 2)]
    if "usd" not in out:
        raise ValueError("PrivatBank: no USD")
    return out


def mono():
    rows = fetch("https://api.monobank.ua/bank/currency")
    code = {840: "usd", 978: "eur"}
    out = {}
    for x in rows:
        if x.get("currencyCodeB") == 980 and x.get("currencyCodeA") in code and x.get("rateBuy") and x.get("rateSell"):
            out[code[x["currencyCodeA"]]] = [round(float(x["rateBuy"]), 2), round(float(x["rateSell"]), 2)]
    if "usd" not in out:
        raise ValueError("monobank: no USD")
    return out


def history(old, day, now, days=30):
    """The last 30 days: what is already saved stays, only the missing days are asked for. A failure keeps the old chart."""
    have = {d: (u, e) for d, u, e in zip(old.get("iso") or [], old.get("usd") or [], old.get("eur") or [])}
    have[day.isoformat()] = (round(now["USD"], 4), round(now["EUR"], 4))
    want = [day - datetime.timedelta(days=i) for i in range(days - 1, -1, -1)]
    for d in want:
        if d.isoformat() not in have:
            _, v = nbu(d)
            have[d.isoformat()] = (round(v["USD"], 4), round(v["EUR"], 4))
    return {"iso": [d.isoformat() for d in want], "days": [f"{d:%d.%m}" for d in want],
            "usd": [have[d.isoformat()][0] for d in want], "eur": [have[d.isoformat()][1] for d in want]}


def main():
    try:
        old = json.loads(OUT.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        old = {}
    data = dict(old)
    try:
        day, now = nbu()
        d = datetime.datetime.strptime(day, "%d.%m.%Y").date()
        _, prev = nbu(d - datetime.timedelta(days=1))
        data.update({"date": day,
                     "usd": round(now["USD"], 4), "usd_prev": round(prev["USD"], 4),
                     "eur": round(now["EUR"], 4), "eur_prev": round(prev["EUR"], 4)})
        try:
            data["hist"] = history(old.get("hist") or {}, d, now)
        except Exception as e:  # noqa: BLE001
            print(f"NBU history: skipped ({e})")
    except Exception as e:  # noqa: BLE001
        print(f"NBU: skipped ({e})")
    banks, seen = dict(old.get("banks") or {}), dict(old.get("banks_d") or {})
    for name, fn in (("privat", privat), ("mono", mono)):
        try:
            banks[name] = fn()
            seen[name] = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
        except Exception as e:  # noqa: BLE001
            print(f"{name}: skipped ({e})")
    if banks:
        data["banks"] = banks
    if seen:
        data["banks_d"] = seen
    if data == old:
        print("rates: no change")
        return 0
    OUT.write_text(json.dumps(data, ensure_ascii=False) + "\n", encoding="utf-8")
    print("rates:", data)
    return 0


if __name__ == "__main__":
    sys.exit(main())
