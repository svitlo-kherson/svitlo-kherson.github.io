#!/usr/bin/env python3
"""Counts only: how often «Підтримати» on the site is pressed — by place, text and day, next to how often people got an answer.
Nothing about a person. Run from GitHub Actions («📊 Статистика сайту»). GoatCounter sometimes returns the list of paths incomplete
(PR 77), so the list is asked for several times and joined; the totals are then read by path id."""
import collections, datetime, json, os, re, sys, time, urllib.parse, urllib.request

TOK = os.environ.get("GOATCOUNTER_TOKEN", "").strip()
BASE = "https://svitlo-kherson.goatcounter.com/api/v0/"
WANT = re.compile(r"донат|подякувати|баночк|підтримали|fab-donate|fab-close|fab-chat|^event-пошук-знайшли-адресу$|^event-пошук-черга$|^click-запам-ятали|gps")


def get(kind, **q):
    for k in range(3):
        try:
            req = urllib.request.Request(BASE + kind + "?" + urllib.parse.urlencode(q), headers={"Authorization": "Bearer " + TOK})
            with urllib.request.urlopen(req, timeout=40) as r:
                return json.load(r)
        except OSError as e:
            if k == 2:
                raise
            print("  retry", kind, type(e).__name__)
            time.sleep(3)


def paths():
    ids, sizes = {}, []
    for _ in range(4):
        after, n = None, 0
        for _ in range(60):
            j = get("paths", limit=200, **({"after": after} if after else {}))
            for x in j.get("paths") or []:
                after, n = x["id"], n + 1
                p = str(x.get("path", ""))
                if p == "/" or x.get("event") and WANT.search(p):
                    ids[p] = x["id"]
            if not j.get("more") or not after:
                break
            time.sleep(.3)
        sizes.append(n)
    print("== paths listed in each try:", sizes, "· wanted:", len(ids))
    print("== id of «/»:", ids.get("/"))       # growth.GC_HOME
    return ids


def main():
    if not TOK:
        sys.exit("no GOATCOUNTER_TOKEN")
    ids = paths()
    end = datetime.date.today() + datetime.timedelta(days=1)
    start = end - datetime.timedelta(days=22)
    by, hours, tot = collections.defaultdict(dict), collections.Counter(), {}
    two = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))      # the last two days by hour (Kyiv, as set in GoatCounter): visits, answers, blocks seen, jar taps
    lst = list(ids.items())
    for k in range(0, len(lst), 20):
        j = get("stats/hits", start=start.isoformat(), end=end.isoformat(), limit=100, include_paths=",".join(str(i) for _, i in lst[k:k + 20]))
        for h in j.get("hits") or []:
            p = h["path"]
            tot[p] = h.get("count", 0)
            for s in h.get("stats") or []:
                by[p][s["day"]] = s.get("daily", 0)
                kind = "візити" if p == "/" else "відповідь" if "пошук-знайшли" in p else "показано" if "показано" in p else "натиснули" if "донат-v" in p else ""
                if kind and s["day"] >= (end - datetime.timedelta(days=2)).isoformat():
                    for i, v in enumerate(s.get("hourly") or []):
                        two[s["day"]][kind][i] += v
                if re.search("донат-v|fab-donate|нагадування$", p):
                    for i, v in enumerate(s.get("hourly") or []):
                        hours[i] += v
        time.sleep(.3)
    print("== totals for 21 days")
    for p, c in sorted(tot.items(), key=lambda x: -x[1]):
        print("  %6s  %s" % (c, p))
    print("== asked but no numbers:", sorted(set(ids) - set(tot)))
    print("== by day:")
    for p in sorted(tot, key=lambda p: -tot[p]):
        print(" ", p, " ".join(f"{d[5:]}:{n}" for d, n in sorted(by[p].items()) if n))
    for d in sorted(two):
        for kind, c in two[d].items():
            print(f"== {d} {kind}, по годинах Києва:", {i: v for i, v in sorted(c.items()) if v}, "разом", sum(c.values()))
    print("== donate taps by hour:", dict(sorted(hours.items())))
    don = ",".join(str(i) for p, i in ids.items() if "донат-v" in p)
    for name, inc in (("everyone", str(ids.get("/", ""))), ("donate taps", don)):
        for kind in ("stats/sizes", "stats/systems"):
            try:
                j = get(kind, start=start.isoformat(), end=end.isoformat(), limit=10, include_paths=inc)
                print("==", kind, name, {x.get("name") or x.get("id"): x.get("count") for x in j.get("stats") or []})
            except Exception as e:  # noqa: BLE001
                print("==", kind, name, "failed", type(e).__name__, getattr(e, "code", ""))


if __name__ == "__main__":
    main()
