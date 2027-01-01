#!/usr/bin/env python3
"""Average fuel prices in Kherson region: fuel.json, shown on taryfy.html (01.01.2027, chosen by the owner).

  python scripts/fuel.py          # once a day: read Minfin (the data are of the consulting group A-95)
  python scripts/fuel.py force

Only the average of the region goes on the site, never a station or its address. A price that jumped by more than a quarter waits until the
next day says the same; no fresh numbers for a week: the block goes away by itself. An error of the source changes nothing."""
import datetime
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tariffs  # noqa: E402

OUT = tariffs.ROOT / "fuel.json"
URL = "https://index.minfin.com.ua/ua/markets/fuel/reg/hersonskaya/"
KINDS = [("a95", "Бензин А-95"), ("a92", "Бензин А-92"), ("dp", "Дизельне паливо"), ("gas", "Газ для авто")]
RX = {"a95": r"Бензин А-95 (\d+,\d\d)", "a92": r"Бензин А-92 (\d+,\d\d)", "dp": r"Дизельне паливо (\d+,\d\d)", "gas": r"Газ авто\W?мобільний (\d+,\d\d)"}
OLD = 7           # days: an older price is not shown


def read(t):
    """(day of the prices, {kind: price}) from the text of the page"""
    m = re.search(r"Середні ціни на пальне на (\d\d)\.(\d\d)\.(\d{4}) \(Херсонська обл\.\)(.{0,600}?)За інформацією", t)
    if not m:
        raise ValueError("no table of the region")
    got = {k: tariffs.num(x[1]) for k, rx in RX.items() if (x := re.search(rx, m[4]))}
    if "a95" not in got or not all(15 < v < 400 for v in got.values()):
        raise ValueError(f"odd prices {got}")
    return f"{m[3]}-{m[2]}-{m[1]}", got


def merge(old, d, got):
    """The new state; a jump of more than a quarter is kept aside until another day repeats it."""
    was = old.get("v") or {}
    jump = [k for k, v in got.items() if k in was and abs(v / was[k] - 1) > .25]
    if jump:
        w = old.get("wait") or {}
        same = w.get("d", d) < d and all(k in w["v"] and abs(w["v"][k] / got[k] - 1) < .1 for k in jump)
        if not same:
            return {**old, "wait": w if w.get("d") == d else {"d": d, "v": got}}
    return {"d": d, "v": got}


def update(old, today, get=tariffs.fetch):
    new = dict(old)
    try:
        d, got = read(tariffs.text(get(URL)))
        if d <= today and d >= (old.get("d") or ""):
            new = merge(old, d, got)
    except Exception as e:  # noqa: BLE001
        print(f"fuel: skipped ({type(e).__name__}: {str(e)[:80]})")
    return {**new, "tried": today}


def load():
    try:
        return json.loads(OUT.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return {}


def body(today, d=None):
    """The block of the page «Тарифи»; "" when there is nothing fresh."""
    d = load() if d is None else d
    if not d.get("v") or (datetime.date.fromisoformat(today) - datetime.date.fromisoformat(d["d"])).days > OLD:
        return ""
    rows = "".join(f'<li><span>{n}</span><b>{tariffs.f(d["v"][k])}\u00a0₴</b><small>за літр</small></li>' for k, n in KINDS if k in d["v"])
    return (f'<h2 id="palne">Пальне</h2><p>Середня ціна в області, на заправках буває трохи інша.</p><article><ul class="tr fu">{rows}</ul>'
            f'<p class="when">Станом на {tariffs.day(d["d"])}<br><a href="{URL}" target="_blank" rel="noopener">Мінфін, за даними групи «А-95»</a></p></article>')


def card(today, d=None):
    """The wide tile at the top of the page, next to the other prices"""
    d = load() if d is None else d
    if not body(today, d) or "a95" not in d["v"]:
        return ""
    # petrol and diesel: six tiles on the page, no row with one thing (01.01); without the price of diesel the petrol takes the whole row
    def one(n, k, u, wide=""):
        return f'<a class="box t-fuel" href="#palne"{wide}><span class="ico">⛽</span><b>{n}</b><strong>{tariffs.f(d["v"][k])}\u00a0₴</strong><small>{u}</small></a>'
    return one("Бензин", "a95", "А-95 за літр") + one("Дизель", "dp", "за літр") if d["v"].get("dp") else one("Бензин", "a95", "А-95 за літр", ' style="grid-column:1/-1"')


def main():
    today = datetime.datetime.now(tariffs.KYIV).date().isoformat()
    old = load()
    if old.get("tried") == today and "force" not in sys.argv:
        return 0
    new = update(old, today)
    OUT.write_text(json.dumps(new, ensure_ascii=False) + "\n", encoding="utf-8")
    print("fuel:", new)
    return 0


if __name__ == "__main__":
    sys.exit(main())
