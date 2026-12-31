#!/usr/bin/env python3
"""rates.py: a month of the NBU rate, asked once per day; a source that fails keeps the old values."""
import datetime, json, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import rates as R

calls, down = [], set()


def fake(url):
    calls.append(url)
    if any(x in url for x in down):
        raise OSError("down")
    if "bank.gov.ua" in url:
        d = datetime.datetime.strptime(url.split("date=")[1], "%Y%m%d").date() if "date=" in url else TODAY
        return [{"cc": "USD", "rate": 40 + d.day / 100, "exchangedate": f"{d:%d.%m.%Y}"}, {"cc": "EUR", "rate": 45, "exchangedate": f"{d:%d.%m.%Y}"}]
    if "privatbank" in url:
        return [{"ccy": "USD", "base_ccy": "UAH", "buy": "45.05", "sale": "45.65"}, {"ccy": "EUR", "base_ccy": "UAH", "buy": "47.6", "sale": "48.6"}]
    return [{"currencyCodeA": 840, "currencyCodeB": 980, "rateBuy": 45.2, "rateSell": 45.6}]


R.fetch = fake
R.OUT = Path(tempfile.mkdtemp()) / "rates.json"
TODAY = datetime.date(2026, 12, 31)
R.main()
a = json.loads(R.OUT.read_text())
h = a["hist"]
assert len(h["days"]) == len(h["usd"]) == len(h["eur"]) == 30 and h["days"][0] == "02.12" and h["days"][-1] == "31.12" and h["usd"][-1] == 40.31, h
assert a["banks"]["privat"]["usd"] == [45.05, 45.65] and set(a["banks_d"]) == {"privat", "mono"}
calls.clear(); R.main()
assert len(calls) == 4, calls                       # today, the day before, two banks: the month is not asked for again
TODAY = datetime.date(2027, 1, 1); calls.clear(); R.main()
h = json.loads(R.OUT.read_text())["hist"]
assert len(calls) == 4 and h["days"][0] == "03.12" and h["days"][-1] == "01.01" and len(h["days"]) == 30, (calls, h["days"])
b = json.loads(R.OUT.read_text()); down.update(("bank.gov.ua", "privatbank")); R.main()
c = json.loads(R.OUT.read_text())
assert c["hist"] == b["hist"] and c["banks"] == b["banks"]
print("rates: ok")
