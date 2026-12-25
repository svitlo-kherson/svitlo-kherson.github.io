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
