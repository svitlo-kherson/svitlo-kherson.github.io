"""01.01.2027, the owner's word: no totals of our own about the past light. Run: python scripts/test_stats_off.py"""
import datetime
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import admin_panel  # noqa: E402
import bot  # noqa: E402

K = bot.KYIV
assert bot.STATS_ON is False
posted, sent = [], []
bot.to_channel = lambda t, **k: posted.append(t) or ""
bot.channel_name = lambda: "svitlokherson"
bot.api = lambda m, **k: sent.append((m, k)) or {"message_id": 1}
bot.mass_send = lambda *a, **k: sent.append(("mass", k))
hist = {(datetime.date(2027, 1, 31) - datetime.timedelta(days=i)).isoformat(): {s: 300 for s in bot.subs()} for i in range(14)}
fact = {"n": 7, "on": 5, "early": 0, "late": 2, "lm": 40, "acc": 1}
me = bot.who(5)
st = {"hist": hist, "reports": [], "sb": {me: {"c": bot._enc(5), "s": ["1.1"], "wk": True}}}
bot.weekly_extra(st, datetime.datetime(2027, 2, 1, 12, 5, tzinfo=K))                      # the month
assert not any("у цифрах" in t for t in posted), posted
posted.clear()
bot.week_counters = lambda *a: {"ans": 50, "rep": 10, "acc": 3}
bot.facts = lambda *a: {"1.1": fact}
bot.weekly_channel(st, datetime.datetime(2027, 1, 31, 19, 5, tzinfo=K))                   # Sunday: the post is there, without the totals
assert len(posted) == 1 and "Підсумки тижня" in posted[0] and not any(w in posted[0] for w in ("не було світла", "справджувався", "аварій:")), posted
bot.weekly_personal(st, datetime.datetime(2027, 1, 31, 18, 30, tzinfo=K))
assert not sent, sent
assert bot.fact_line(fact) == ""
text, kb = bot.settings_view(st["sb"][me], st, me)
assert "тиждень" not in json.dumps(kb, ensure_ascii=False) and "Підсумок тижня" not in text, text
assert "\n\nОголошення ХМВА" in text, text
plan = json.dumps([str(x) for x in admin_panel.week({"sb": {}, "grp": {}, "reports": []}, datetime.datetime(2027, 1, 31, 6, tzinfo=K), 3)], ensure_ascii=False)
assert "у цифрах" not in plan and "Підсумок тижня в каналі" in plan, plan
html = (Path(__file__).resolve().parent.parent / "index.html").read_text(encoding="utf-8")
assert not any(w in html for w in ("Світло за тиждень", "Скільки годин не було", "світло давали вчасно"))
print("stats off: all OK")
