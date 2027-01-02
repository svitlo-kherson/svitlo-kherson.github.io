"""Regression test: bot.json (public) never shows which street or house a person wrote about, and nothing is lost by it.
Run:  python scripts/test_sealed.py"""
import datetime
import json
import pathlib
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import bot  # noqa: E402
import spell  # noqa: E402

bad = []


def check(name, cond):
    if not cond:
        bad.append(name)


tmp = pathlib.Path(tempfile.mkdtemp())
bot.TOKEN = "1:test-token-for-the-sealed-records"
bot.STATE, bot.OUT, bot.MISSES = tmp / "bot.json", tmp / "reports.json", tmp / "misses.json"
spell.FILE = tmp / "queries.json"
bot.api = lambda m, **p: {"message_id": 1}
STREET = "Шмуцбергська"

# 1) a file from before the encryption: read as it is, saved without streets, every count kept
a, b = bot.who(1), bot.who(2)
old = {"offset": 5, "reports": [{"u": a, "s": "2.3", "off": True, "t": bot.time.time()}], "lrm": {"70": "2.3"}, "ask": {a: {"c": "x", "s": "2.3", "t": 1}}, "askn": {a: ["2026-12-31", 1]}, "gpend": {}, "mk": [], "web": [], "acc": {}, "day": {"d": "2026-12-31", "n": 1}, "cv": {"mid": 1, "v": {a: ["2.3", True]}}, "sb": {a: {"c": "x", "s": ["2.3"]}},
       "missn": {"шмуцбергська": {"u": [a], "d": bot.datetime.datetime.now(bot.KYIV).date().isoformat(), "nk": "шмуцбергска"}},
       "lastmiss": {a: {"nk": "шмуцбергска", "t": 1.5}}, "learn": {"шмуцбергска": {STREET: [a]}}, "ren": {"шмуцбергска": {STREET: [a], "_d": "2026-12-22"}},
       "ut": {"water": {STREET: {"off": {a: 1}, "on": {}}}}, "hsp": {"c1": {"k": "шмуцбергська|1", "t": 1}},
       "hv": {"шмуцбергська|1": {"2.3": ["c1"]}}, "oq": [{"p": {"text": "x"}, "x": 1, "to": [["h", "c"]]}], "nf": ["2026-12-16|шмуцбергська 4"], "lt": {"ban": [a]}, "sn": {"d": "текст", "t": 1, "by": 999}, "cmp": {"from": 1, "p": {"0|1.1|on": {"c1": [1, 2, "on", ""]}}},
       "found": {"шмуцбергській": [STREET, 2]},
       "nm": {a: {"2.3": 0}}, "rk": {"n": 1, "ads": {}}, "held": [{"p": {"text": "x"}, "at": 1, "x": 2, "to": [["h", "c"]]}], "unkq": ["шмуцбергська — що це?"], "tip": {"7": {"t": "термос", "a": "h"}}, "ct": {"h": {"c": "x", "t": ["ut"]}}, "pl": {"9": {"t": "пост на 18:00", "p": None, "at": 1, "by": 1}}, "bans": {"5": {"k": "ban", "u": 0, "n": "Ганна", "w": "", "at": 1}}, "warn": {a: [1]}, "apend": {"8": {"t": "/post чернетка", "p": None, "at": 1}}, "cs": {a: {"2.3": 5}}, "col": {"n": 1, "it": {"1": {"k": "man", "s": "owner", "a": "h", "c": "x", "t": "розповідь", "at": 1}}}, "csw": {a: ["2.3", True, 5]}, "mvl": {"9": 5}, "ms": {"n": 1, "m": {"1": {"k": "sant", "n": "Сергій", "t": "крани", "p": "050 123 45 67", "a": "h", "c": "x", "s": "on", "at": 1}}}, "adv": {"n": 1, "ads": {"1": {"k": "sell", "t": "велосипед", "a": "h", "c": "x", "s": "owner", "at": 1}}}}
bot.STATE.write_text(json.dumps(old, ensure_ascii=False), encoding="utf-8")
st = bot.load()
bot.write_out(st, "")
txt = bot.STATE.read_text(encoding="utf-8")
check("no street in the public file", "шмуцберг" not in txt.lower() and "\\u0448" not in txt.lower())
check("the private fields are not in the public file", not set(bot.PRIVATE) & set(json.loads(txt)))
check("saving does not change the records in memory", st["missn"] == old["missn"] and "prv" not in st)
st = bot.load()
check("everything is read back", all(st[k] == old[k] for k in bot.PRIVATE) and st["sb"] == old["sb"] and st["offset"] == 5)

# 2) nothing new → the file does not change (no empty commits)
bot.write_out(st, "")
check("the same records give the same file", bot.STATE.read_text(encoding="utf-8") == txt)

# 3) the counting goes on across restarts: the same person is one, a second person brings the street to misses.json
bot.note_miss(st, 1, STREET)
check("the same person counts once", st["missn"]["шмуцбергська"]["u"] == [a])
bot.note_miss(st, 2, STREET)
bot.FOUND["шмуцбергській"] = STREET
bot.write_out(st, "")
check("during the day neither street file is touched", not bot.MISSES.exists() and not spell.FILE.exists())
st = bot.load()
check("the found street waits, counted", st["found"] == {"шмуцбергській": [STREET, 3]} and not bot.FOUND)
bot.publish_streets(st, bot.datetime.datetime.now(bot.KYIV) + datetime.timedelta(days=1))
q = json.loads(spell.FILE.read_text(encoding="utf-8"))["q"]
check("the next day it is in queries.json without the exact count and the day", [(e["to"], e["n"]) for e in q.values()] == [(STREET, 2)] and "d" not in next(iter(q.values())) and not st["found"])
rows = json.loads(bot.MISSES.read_text(encoding="utf-8"))["streets"]
check("two people: the street is in misses.json", [(r["q"], "users" in r, "last" in r) for r in rows] == [("шмуцбергська", False, False)])
check("both are remembered", bot.load()["missn"]["шмуцбергська"]["u"] == [a, b])

# one person's street stays out of misses.json also when the day's files are written
st["missn"]["шмуцбергська"]["u"] = [a]
bot.publish_streets(st, bot.datetime.datetime.now(bot.KYIV) + datetime.timedelta(days=2))
check("one person is not published", not json.loads(bot.MISSES.read_text(encoding="utf-8"))["streets"])

# 4) another token cannot read the records, and the bot goes on
bot.TOKEN = "2:another"
st = bot.load()
check("another token reads nothing", not any(st.get(k) for k in bot.PRIVATE) and st["offset"] == 5)

print("OK" if not bad else "FAILED: " + "; ".join(bad))
sys.exit(1 if bad else 0)
