"""Site taps («Як у вас зараз?» → GoatCounter «rep/off/5.3/2512-1650») count as neighbours' reports; the «how now?» follow-up."""
import datetime, sys, pathlib, time
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import bot
K = bot.KYIV
now = datetime.datetime(2026, 12, 25, 16, 55, tzinfo=K)
T = now.timestamp()
pages = [{"hits": [
    {"path_id": 1, "path": "rep/off/5.3/2512-1640", "event": True, "count": 3},
    {"path_id": 2, "path": "rep/off/5.3/2512-1650", "event": True, "count": 30},      # capped
    {"path_id": 3, "path": "rep/on/2.1/2512-1630", "event": True, "count": 2},
    {"path_id": 4, "path": "rep/off/5.3/2512-1440", "event": True, "count": 5},       # too old
    {"path_id": 5, "path": "rep/off/9.9/2512-1650", "event": True, "count": 5},       # not a підчерга
    {"path_id": 6, "path": "miss/вазоваа", "event": True, "count": 5}], "more": False}]
st = {"reports": []}
bot.web_reports(st, now=T, fetch=lambda excl: pages[0])
assert sorted((r["s"], r["off"], r["n"]) for r in st["web"]) == [("2.1", False, 2), ("5.3", True, 3), ("5.3", True, 30)], st["web"]
off, on = bot.live_users(st, "5.3", T)
assert len(off) == 3 + bot.WEB_CAP, len(off)
assert len(bot.live_users(st, "5.3", T, web=False)[0]) == 0
assert len(bot.live_users(st, "2.1", T)[1]) == 2
st2 = dict(st, web_t=0)
bot.web_reports(st2, now=T + 30, fetch=lambda excl: {"hits": [], "more": False})     # too soon after the last read? no: web_t reset
st["web_t"] = int(T)
bot.web_reports(st, now=T + 30, fetch=lambda excl: (_ for _ in ()).throw(AssertionError("read too often")))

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
