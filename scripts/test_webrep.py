"""Site taps («Як у вас зараз?» → GoatCounter «rep/off/5.3/2512-1650») count as neighbours' reports; the «how now?» follow-up."""
import datetime, sys, pathlib, time
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import bot
K = bot.KYIV
now = datetime.datetime(2026, 12, 25, 16, 55, tzinfo=K)
T = now.timestamp()
paths = {"paths": [{"id": 1, "path": "rep/off/5.3", "event": True, "title": ""}, {"id": 2, "path": "rep/on/2.1", "event": True, "title": ""},
                   {"id": 3, "path": "rep/off/9.9", "event": True, "title": ""}, {"id": 4, "path": "miss/вазоваа", "event": True, "title": ""},
                   {"id": 5, "path": "rep/off/5.3/2512-1650", "event": True, "title": ""}, {"id": 6, "path": "/", "event": False, "title": ""}],
         "more": False}
hourly = lambda d: [d.get(h, 0) for h in range(24)]
hits = {"hits": [
    {"path_id": 1, "path": "rep/off/5.3", "count": 33, "stats": [{"day": "2026-12-25", "hourly": hourly({15: 3, 16: 30}), "daily": 33}]},
    {"path_id": 2, "path": "rep/on/2.1", "count": 2, "stats": [{"day": "2026-12-25", "hourly": hourly({14: 5, 16: 2}), "daily": 7}]}],
    "more": False}
asked = []
def fetch(kind, q):
    asked.append((kind, q))
    return paths if kind == "paths" else hits
T2 = now.replace(minute=20).timestamp()     # 16:20: the 15:00 hour still counts (its taps are 15:45 → 35 min ago)
st = {"reports": []}
bot.web_reports(st, now=T2, fetch=fetch)
assert [k for k, _ in asked] == ["paths", "hits"] and "include_paths=1%2C2" in asked[1][1] and "exclude_paths" not in asked[1][1], asked
assert sorted((r["s"], r["off"], r["n"]) for r in st["web"]) == [("2.1", False, 2), ("5.3", True, 3), ("5.3", True, 30)], st["web"]
off, on = bot.live_users(st, "5.3", T2)
assert len(off) == 3 + bot.WEB_CAP, len(off)                        # this hour capped
assert len(bot.live_users(st, "5.3", T2, web=False)[0]) == 0
assert len(bot.live_users(st, "2.1", T2)[1]) == 2                     # 14:00 is too old
st["web_t"] = int(T2)
bot.web_reports(st, now=T2 + 30, fetch=lambda k, q: (_ for _ in ()).throw(AssertionError("read too often")))
asked.clear(); st["web_t"] = 0
bot.web_reports(st, now=T2 + 300, fetch=fetch)
assert [k for k, _ in asked] == ["hits"], asked                      # the list of paths is kept for 30 minutes

# 31.12, 09:30: a tap keeps the time it was made (between two readings); it does not move on with the clock, and is counted once
at = lambda h, m: datetime.datetime(2026, 12, 31, h, m, tzinfo=K).timestamp()
seq = lambda n9, n10=0: lambda k, q: paths if k == "paths" else {"hits": [{"path_id": 2, "path": "rep/on/2.1", "stats": [{"day": "2026-12-31", "hourly": hourly({9: n9, 10: n10})}]}], "more": False}
s3 = {"reports": []}
for m, n in ((0, 0), (2, 0), (4, 2), (30, 2), (32, 3)):
    bot.web_reports(s3, now=at(9, m), fetch=seq(n))
assert [(r["n"], r["t"]) for r in s3["web"]] == [(2, at(9, 3)), (1, at(9, 31))], s3["web"]
bot.web_reports(s3, now=at(10, 1), fetch=seq(4, 1))
assert [(r["n"], r["h"]) for r in s3["web"]][2:] == [(1, at(9, 0)), (1, at(10, 0))] and s3["web"][2]["t"] < at(10, 0) <= s3["web"][3]["t"], s3["web"]
assert len(bot.live_users(s3, "2.1", at(10, 2))[1]) == 5 and len(bot.live_users(s3, "2.1", at(10, 20))[1]) == 3
bot.web_reports(s3, now=at(10, 5), fetch=seq(0, 0))                        # an incomplete answer takes nothing away and adds nothing later
bot.web_reports(s3, now=at(10, 9), fetch=seq(4, 1))
assert sum(r["n"] for r in s3["web"]) == 5, s3["web"]

# 30.12: the list of paths comes incomplete — what was known stays; the taps' own ids are written in the code and do not need the list
s2 = {"gcp": {"t": 0, "p": {"miss/вазоваа": 4, "fix/a/Б": 7}}}
assert bot.gc_paths(s2, "", fetch=lambda q: {"paths": [{"id": 9, "path": "miss/нова", "event": True}], "more": False}) == {"miss/вазоваа": 4, "fix/a/Б": 7, "miss/нова": 9}
assert set(bot.GC_REP) == {f"rep/{k}/{q}.{n}" for k in ("off", "on") for q in range(1, 7) for n in (1, 2, 3)} and len(set(bot.GC_REP.values())) == 36
real, urls, tok = bot.gc_get, [], bot.os.environ.get("GOATCOUNTER_TOKEN")
bot.gc_get = lambda q, t, kind="stats/hits", tries=2: urls.append((kind, q)) or {"hits": [{"path_id": bot.GC_REP["rep/off/5.3"], "stats": hits["hits"][0]["stats"]}]}
bot.os.environ["GOATCOUNTER_TOKEN"] = "t"
s2 = {"gcp": {"t": T2, "p": {}}}
bot.web_reports(s2, now=T2)
assert [k for k, _ in urls] == ["stats/hits"] and sum(r["n"] for r in s2["web"]) == 33, (urls, s2)
bot.gc_get = real
bot.os.environ.pop("GOATCOUNTER_TOKEN") if tok is None else bot.os.environ.update(GOATCOUNTER_TOKEN=tok)

# follow-up an hour after an accident report, once, only by day, not during a scheduled outage
sent = []
bot.api = lambda m, **k: sent.append(k) or {"message_id": 1}
bot.sched_now = lambda sub, now=None: ("on", "18:00", "sched")
bot._key = lambda: b"k" * 32
st = {"reports": [], "sb": {}}
bot.add_report(st, 111, "5.3", True)
h = bot.who(111)
st["ask"][h]["t"] = int(T - 65 * 60)
assert bot.acc_followup(st, now) == 1 and "Як зараз" in sent[0]["text"] and sent[0]["chat_id"] == 111
assert bot.acc_followup(st, now) == 0                                   # once
bot.add_report(st, 222, "5.3", True); st["ask"][bot.who(222)]["t"] = int(T - 65 * 60)
bot.add_report(st, 222, "5.3", False)                                   # said «є» meanwhile — not asked
assert bot.acc_followup(st, now) == 0
bot.add_report(st, 333, "5.3", True); st["ask"][bot.who(333)]["t"] = int(T - 65 * 60)
assert bot.acc_followup(st, now.replace(hour=22)) == 0                  # not at night
bot.sched_now = lambda sub, now=None: ("ann", "15:00", "18:00")
assert bot.acc_followup(st, now) == 0                                   # scheduled outage: remind_back asks at its end
print("ok")
