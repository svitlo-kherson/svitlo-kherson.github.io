#!/usr/bin/env python3
"""Numbers only, for deciding what to build: site visits per day, where people come from, which buttons they press.
No street names, no addresses, nothing about a person. Run from GitHub Actions («📊 Статистика сайту»)."""
import datetime, json, os, re, sys, urllib.parse, urllib.request

TOK = os.environ.get("GOATCOUNTER_TOKEN", "").strip()
BASE = "https://svitlo-kherson.goatcounter.com/api/v0/"


def get(kind, **q):
    req = urllib.request.Request(BASE + kind + "?" + urllib.parse.urlencode(q), headers={"Authorization": "Bearer " + TOK, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def main():
    if not TOK:
        sys.exit("no GOATCOUNTER_TOKEN")
    end = datetime.date.today() + datetime.timedelta(days=1)
    start = end - datetime.timedelta(days=21)
    t = get("stats/total", start=start.isoformat(), end=end.isoformat())
    print("== visitors per day (total %s, events %s)" % (t.get("total"), t.get("total_events")))
    for s in t.get("stats") or []:
        print(" ", s.get("day"), s.get("daily"))
    print("== where visitors come from")
    try:
        r = get("stats/toprefs", start=start.isoformat(), end=end.isoformat(), limit=30)
        for x in r.get("stats") or []:
            print("  %6s  %s" % (x.get("count"), x.get("name") or "(напряму / застосунок)"))
    except Exception as e:  # noqa: BLE001
        print("  toprefs:", e)
    print("== pages and button taps (no search texts)")
    hits, after = [], None
    for _ in range(30):
        q = dict(start=start.isoformat(), end=end.isoformat(), limit=100)
        if after:
            q["exclude_paths"] = after
        j = get("stats/hits", **q)
        hits += j.get("hits") or []
        if not j.get("more"):
            break
        after = ",".join(str(h["path_id"]) for h in hits)
        if len(after) > 3000:
            break
    rows = []
    for h in hits:
        p = str(h.get("path", ""))
        if p.startswith(("miss/", "fix/", "rep/")) or re.search(r"\d{1,3}[а-яa-z]?$", p) and p.startswith("q/"):
            continue
        rows.append((h.get("count", 0), p, h.get("event")))
    for c, p, ev in sorted(rows, reverse=True)[:80]:
        print("  %6s  %s%s" % (c, "⚡" if ev else "", p[:90]))
    print("== taps on «rep/…» (світло є / немає) in total:", sum(h.get("count", 0) for h in hits if str(h.get("path", "")).startswith("rep/")))


if __name__ == "__main__":
    main()
