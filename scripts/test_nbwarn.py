"""«Зараз світло є» never stands alone when ≥5 neighbours of the підчерга wrote «немає» this hour (site and bot say the same)."""
import datetime, json, sys, pathlib, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import bot
tmp = pathlib.Path(tempfile.mkdtemp()) / "reports.json"
bot.OUT = tmp
now = datetime.datetime(2026, 12, 25, 17, 56, tzinfo=bot.KYIV)
bot._news = lambda: {"date": "2026-12-25", "posts": []}
for subs, warn in [({"5.1": {"off": 5, "on": 0, "last": "17:45"}}, True), ({"5.1": {"off": 5, "on": 3, "last": "17:45"}}, False),
                   ({"5.1": {"off": 4, "on": 0, "last": "17:45"}}, False), ({}, False)]:
    tmp.write_text(json.dumps({"subs": subs}), encoding="utf-8")
    t = bot.status_text("5.1", now)
    first = t.split("\n")[1]
    if warn:
        assert "За графіком світло" in first and "написали, що світла немає" in t and "48-06-20" in t, t[:300]
    else:
        assert "написали, що світла немає" not in t, t[:300]
tmp.write_text(json.dumps({"subs": {"5.1": {"off": 9, "on": 0, "last": "18:20", "after": "18:00"}}}), encoding="utf-8")
t = bot.status_text("5.1", now.replace(hour=18, minute=30))
assert "після 18:00 світло, схоже, не повернули" in t and "аварію" not in t.split("\n")[2], t[:300]
print("ok")
