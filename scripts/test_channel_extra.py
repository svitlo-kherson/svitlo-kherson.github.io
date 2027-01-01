"""Viber «⏰ in 30 minutes», the weekly «how to» and safety tip, the month in numbers: when, once, off until switched on."""
import datetime, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import bot, viber
K = bot.KYIV
day = datetime.datetime(2026, 12, 26, tzinfo=K)
at = lambda h, m: day + datetime.timedelta(hours=h, minutes=m)
news = {"date": "2026-12-26", "posts": [
    {"at": "07:00", "items": [{"subs": ["3.1", "6.2"], "from": "06:00", "to": "09:00"}]},
    {"at": "09:06", "items": [{"subs": ["1.1", "4.2"], "from": "09:00", "to": "12:00"}]},
    {"at": "11:32", "items": [{"subs": ["2.1", "5.1"], "from": "12:00", "to": "15:00"}]},
    {"at": "11:40", "items": [{"subs": ["3.2"], "from": "15:00", "to": "18:00"}]}]}
out = []
viber.post = lambda st, t, **k: out.append(t) or True
st = {}
viber.HU_ON = False                                                   # the switch works
assert viber.headsup(st, news, at(14, 35)) == 0 and not out          # off until the owner says yes
viber.HU_ON = True
assert viber.headsup(st, news, at(14, 35)) == 1
assert "О 15:00" in out[-1] and "вимкнуть світло — черги 3" in out[-1] and "мають дати світло — черги 2, 5" in out[-1], out[-1]
assert viber.headsup(st, news, at(14, 40)) == 0                       # once
assert viber.headsup(st, news, at(11, 35)) == 1 and "О 12:00" in out[-1] and "мають дати світло — черги 1, 4" in out[-1]
# 08:35 → «О 09:00»: an outage of 1, 4 and light for 3, 6 — posted although ХМВА announced it only at 09:06? it is not known yet
st2 = {}
n0 = len(out)
viber.headsup(st2, {"date": "2026-12-26", "posts": news["posts"][:1]}, at(8, 35))
assert "мають дати світло — черги 3, 6" in out[-1] and len(out) == n0 + 1
assert viber.headsup({}, news, at(22, 30)) == 0                       # not at night
assert viber.headsup({}, news, at(14, 57)) == 0                       # too late (less than 5 min)
# weekly / monthly
posted = []
bot.to_channel = lambda t, **k: posted.append(t) or ""
bot.channel_name = lambda: "svitlokherson"
mon = datetime.datetime(2026, 12, 28, 10, 5, tzinfo=K)
st = {}
bot.STATS_ON = True      # off since 01.01.2027 (test_stats_off.py): the code must still work if it is switched on
bot.HOWTO_ON = bot.MONTH_ON = False
bot.weekly_extra(st, mon); assert not posted                          # the switch works
bot.HOWTO_ON = bot.MONTH_ON = True
bot.weekly_extra(st, mon); assert len(posted) == 1 and "Як дізнатися свою підчергу" in posted[0]
bot.weekly_extra(st, mon); assert len(posted) == 1                    # once
bot.weekly_extra(st, mon + datetime.timedelta(days=7)); assert len(posted) == 2 and posted[0] != posted[1]      # another use of the site next time
st["hist"] = {f"2026-12-{d:02d}": {"1.1": 360, "2.1": 180} for d in range(21, 31)}
bot.weekly_extra(st, datetime.datetime(2027, 1, 1, 12, 5, tzinfo=K))
assert "Грудень у цифрах" in posted[-1] and "черга 1: 6,0 год" in posted[-1], posted[-1]
st["auto_off"] = 1
n = len(posted); bot.weekly_extra(st, datetime.datetime(2027, 1, 11, 10, 5, tzinfo=K)); assert len(posted) == n
print("ok")
