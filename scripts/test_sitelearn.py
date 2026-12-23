"""The site's searches teach the bot too (GoatCounter events «miss/…» and «fix/…/…», read every 3 hours by bot.site_lessons):
a typo that two visitors fixed the same way becomes a rule for everybody (learned.json, read by the site and the bot); a street
that is not in the file is never learned; a renaming needs three visitors; nothing is read without GOATCOUNTER_TOKEN; a network
error changes nothing. Run: python scripts/test_sitelearn.py"""
import datetime
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import addr  # noqa: E402
import bot  # noqa: E402

tmp = Path(tempfile.mkdtemp())
bot.LEARNED = addr.LEARNED = tmp / "learned.json"
bot.LEARNED.write_text('{"aliases": {}}', encoding="utf-8")
bot.api = lambda *a, **k: {"message_id": 1}
bot.admins = lambda: []
bad = []
now = datetime.datetime(2026, 12, 24, 10, 5, tzinfo=bot.KYIV)
f_street = next(r["street"] for r in addr.rows() if r["street"] == "Перекопська")

pages = [{"hits": [{"path_id": 1, "path": "/", "event": False, "count": 900},
                   {"path_id": 2, "path": "miss/перикопська", "event": True, "count": 3},
                   {"path_id": 3, "path": f"fix/перикопська/{f_street}", "event": True, "count": 2}], "more": True},
         {"hits": [{"path_id": 4, "path": "fix/кукурузна/Перекопська", "event": True, "count": 1},           # one visitor: not a rule
                   {"path_id": 5, "path": "fix/вигадана/Нема_такої_вулиці", "event": True, "count": 9},     # not a street of the file
                   {"path_id": 6, "path": "miss/123", "event": True, "count": 5}], "more": False}]
calls = []


def fetch(excl):
    calls.append(list(excl))
    return pages[len(calls) - 1]


st = {}
bot.site_lessons(st, now=now, fetch=fetch)
learned = json.loads(bot.LEARNED.read_text(encoding="utf-8"))["aliases"]
if learned.get(bot.norm_key("перикопська")) != "Перекопська":
    bad.append(("a typo fixed by two visitors is not learned", learned))
if any("кукурузн" in k or "вигадан" in k for k in learned):
    bad.append(("learned from one visitor / a street not in the file", learned))
if calls[1] != [1, 2, 3]:
    bad.append(("pages: the next page must exclude what was read", calls))
e = st.get("missn", {}).get("перикопська")
if not e or len([u for u in e["u"] if u.startswith("site")]) != 3:
    bad.append(("site misses must reach misses.json (3 visitors)", e))
if "123" in st.get("missn", {}):
    bad.append(("numbers are never a street", st["missn"]))
# the same 3-hour slot again: not read twice; the counts are «visitors in 14 days», so a re-read replaces, never adds
bot.site_lessons(st, now=now, fetch=fetch)
if len(calls) != 2:
    bad.append(("read twice in one slot", len(calls)))
pages[:] = [{"hits": [{"path_id": 2, "path": "miss/перикопська", "event": True, "count": 3}], "more": False}]
calls.clear()
bot.site_lessons(st, now=now + datetime.timedelta(hours=3), fetch=fetch)
if len(st["missn"]["перикопська"]["u"]) != 3:
    bad.append(("a re-read must not add visitors", st["missn"]["перикопська"]))
# a network error changes nothing; no token — nothing is read
st2 = {}
bot.site_lessons(st2, now=now, fetch=lambda excl: (_ for _ in ()).throw(OSError("down")))
if st2.get("missn"):
    bad.append(("network error", st2))
import os  # noqa: E402
os.environ.pop("GOATCOUNTER_TOKEN", None)
st3 = {}
bot.site_lessons(st3, now=now)
if st3:
    bad.append(("no token: must do nothing", st3))
print("\n".join(map(str, bad)) if bad else "site lessons: all OK")
sys.exit(1 if bad else 0)
