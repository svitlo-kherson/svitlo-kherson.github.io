"""gc_get: retries a dropped connection once; drops «filter» if GoatCounter refuses it; site_lessons asks only for miss/ and fix/."""
import io, json, sys, pathlib, urllib.error, http.client
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import bot
bot.time.sleep = lambda s: None
calls = []
class R(io.BytesIO):
    def __enter__(self): return self
    def __exit__(self, *a): return False
def opener(seq):
    def f(req, timeout=0):
        calls.append(req.full_url)
        x = seq.pop(0)
        if isinstance(x, Exception):
            raise x
        return R(json.dumps(x).encode())
    return f
bot.urllib.request.urlopen = opener([http.client.RemoteDisconnected("Remote end closed connection without response"), {"hits": [], "more": False}])
assert bot.gc_get("start=x&filter=miss%2F", "t") == {"hits": [], "more": False} and len(calls) == 2
calls.clear()
bot.urllib.request.urlopen = opener([urllib.error.HTTPError("u", 400, "bad", {}, None), {"hits": [1]}])
assert bot.gc_get("start=x&filter=rep%2F&limit=100", "t") == {"hits": [1]} and "filter" not in calls[1] and not bot.GC_FILTER[0]
bot.GC_FILTER[0] = True
calls.clear()
bot.urllib.request.urlopen = opener([urllib.error.HTTPError("u", 401, "no", {}, None)])
try:
    bot.gc_get("start=x", "t"); raise SystemExit("401 must not be retried")
except urllib.error.HTTPError:
    assert len(calls) == 1
calls.clear()
bot.urllib.request.urlopen = opener([OSError("x"), OSError("x")])
try:
    bot.gc_get("start=x", "t"); raise SystemExit("must give up after 2")
except OSError:
    assert len(calls) == 2
print("ok")
# site_lessons: after a failure it tries again in 20 minutes (not in 3 hours); success clears the error
import datetime
now = datetime.datetime(2026, 12, 25, 21, 2, tzinfo=bot.KYIV)
st = {}
def bad(excl): raise OSError("Remote end closed connection without response")
bot.site_lessons(st, now, fetch=bad)
assert st["site_r"]["ok"] is False and st["site_s"] is None
n = []
bot.site_lessons(st, now + datetime.timedelta(minutes=5), fetch=lambda e: n.append(1) or {"hits": [], "more": False})
assert not n                                         # too soon
bot.site_lessons(st, now + datetime.timedelta(minutes=21), fetch=lambda e: n.append(1) or {"hits": [], "more": False})
assert n and st["site_r"]["ok"] is True and "site_retry" not in st, st
print("ok")
# an old failure recorded before the retry timer existed: the next call tries at once, even in the same 3-hour slot
st = {"site_s": "2026-12-25-7", "site_r": {"ok": False, "n": 2}}
n = []
bot.site_lessons(st, now + datetime.timedelta(minutes=30), fetch=lambda e: n.append(1) or {"hits": [], "more": False})
assert n and st["site_r"]["ok"]
n.clear(); bot.site_lessons(st, now + datetime.timedelta(minutes=40), fetch=lambda e: n.append(1) or {"hits": [], "more": False})
assert not n                                         # ok now: once per slot again
print("ok2")
