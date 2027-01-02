"""/rist — the visitors of the site day by day (growth.visitors). Run: python scripts/test_rist.py"""
import datetime
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import admin_panel as ap  # noqa: E402
import bot  # noqa: E402
import growth  # noqa: E402
import viber  # noqa: E402

bad, sent, asked = [], [], []
viber.subscribers = lambda *a: None
bot.greet = lambda chat: None
bot.api, bot.admins = lambda m, **k: sent.append((m, k)) or {"message_id": 1}, lambda: {1}
now = datetime.datetime(2027, 1, 2, 10, 34, tzinfo=bot.KYIV)
hours = lambda *v: list(v) + [0] * (24 - len(v))  # noqa: E731
DAYS = {"2027-01-02": hours(*[10] * 10, 7), "2027-01-01": [8] * 24, "2026-12-26": [10] * 24, "2026-12-25": [100] * 24, "2026-12-19": [5] * 24}


def ok(name, cond):
    if not cond:
        bad.append(name)


def gc(kind, q):
    asked.append((kind, q))
    return {"hits": [{"path": "/", "stats": [{"day": d, "hourly": h, "daily": sum(h)} for d, h in DAYS.items()]}]}


st = {"members": {"channel": 147, "chat": 618}, "sb": {"a": {}}, "gr": {"n": {"channel": 140, "chat": 618, "sb": 1}}}
t = growth.visitors(st, now, gc)
for want in ("Сьогодні до 10:34: <b>107</b>", "До 10:00 сьогодні 100, учора 80 (+25%)", "пт 01.01: <b>192</b>", "сб 26.12: <b>240</b>", "чт 31.12: <b>0</b>",
             "У середньому за день: <b>62</b>", "Тижнем раніше: 360 (-83%)", "Найкращий день за місяць: 25 грудня, 2\u00a0400", "Різних людей за добу видно з 3 січня", "Канал: <b>147</b> (+7)", "Чат сусідів: <b>618</b> (без змін)"):
    ok(want, want in t)
ok("one question, a month, one path", len(asked) == 1 and "start=2026-12-03" in asked[0][1] and "end=2027-01-03" in asked[0][1] and f"include_paths={growth.GC_HOME}" in asked[0][1])
ok("at midnight nothing to compare yet", "учора" not in growth.visitors(st, now.replace(hour=0), gc))
for broken in (lambda *a: 1 / 0, lambda *a: {"hits": []}):
    t = growth.visitors(st, now, broken)
    ok("the counter is silent: said so, no zeros, subscribers stay", "не відповідає" in t and "Сьогодні" not in t and "<b>147</b>" in t)
# different people: the site's own marks, from 3 January
wk = lambda d: f"day/{d.isoweekday() % 7}/"  # noqa: E731
START = growth.UNIQ_FROM


def both(kind, q):
    if "path_by_name" not in q:
        return {"hits": [{"path": "/", "stats": [{"day": (START + datetime.timedelta(days=n)).isoformat(), "hourly": [9] * 24} for n in range(-14, 16)]}]}
    asked.append(q)
    ds = [START + datetime.timedelta(days=n) for n in range(15)]
    return {"hits": [{"path": wk(d) + str(b), "stats": [{"day": d.isoformat(), "hourly": hours(5 if d < ds[7] else 10)}, {"day": (d + datetime.timedelta(days=1)).isoformat(), "hourly": hours(99)}]} for d in ds for b in (0, 7)]}


at = lambda d: datetime.datetime(2027, 1, d, 10, 34, tzinfo=bot.KYIV)  # noqa: E731
t = growth.visitors(st, at(5), both)
ok("people and visits", "пн 04.01: <b>10</b> людей, 216 заходів" in t and "сб 02.01: <b>216</b> заходів" in t and "до 10:34: <b>10</b> людей" in t and "Різних людей за день" not in t)
ok("one week", "Різних людей за день у середньому: <b>10</b>" in growth.visitors(st, at(10), both))
t = growth.visitors(st, at(17), both)
ok("two weeks are compared", "Різних людей за день у середньому: <b>20</b>\nТижнем раніше: 10 (+100%)" in t)
ok("the question is short enough", len(asked[-1]) < 1500 and asked[-1].count("day%2F") == 70)
t = growth.visitors(st, at(9), lambda k, q: {"hits": []} if "path_by_name" in q else both(k, q))
ok("no marks: visits only, said so", "зараз не сказав" in t and "</b> людей" not in t and "<b>216</b>" in t)
ok("not in the weekly list of taps", growth.NOISE.search("day/3/7"))
real, growth.visitors = growth.visitors, lambda st_, n: "ТАК"
bot.handle_private(st, {"chat": {"id": 1, "type": "private"}, "message_id": 5, "from": {"id": 1, "first_name": "В"}, "text": "/rist"})
ok("the command", any(k.get("text") == "ТАК" for _, k in sent))
sent.clear()
ap.tap(st, {"message": {"message_id": 1, "chat": {"id": 1}}}, "m", "rist")
ok("the button", any(k.get("text") == "ТАК" for _, k in sent))
sent.clear()
bot.handle_private(st, {"chat": {"id": 7, "type": "private"}, "message_id": 5, "from": {"id": 7, "first_name": "Л"}, "text": "/rist"})
ok("the owner's only", not any(k.get("text") == "ТАК" for _, k in sent))

for b in bad:
    print("✗", b)
print("test_rist:", "ok" if not bad else f"{len(bad)} problems")
sys.exit(1 if bad else 0)
