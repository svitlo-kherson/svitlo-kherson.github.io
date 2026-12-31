"""«Тиждень у Херсоні» and the share button. Run: python scripts/test_city_week.py"""
import datetime
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bot  # noqa: E402
import city_week as cw  # noqa: E402

sent = []
bot.api = lambda m, **k: sent.append((m, k)) or {"message_id": 1}
D = datetime.datetime(2027, 1, 16, 18, 5, tzinfo=bot.KYIV)                      # Saturday; 22.01 is in the week ahead
st = {"wk": {"w": D.strftime("%G-W%V"), "ads": 24, "petn": 2, "msg": 503}}
for i in range(12):
    d = D - datetime.timedelta(days=11 - i)
    cw.collect(st, d, {"transport": {"d": d.date().isoformat(), "bus": ["3", "14"] + (["48"] if i == 11 else []), "trol": ["9"]}, "jobs": [{"id": 300 + i, "d": d.date().isoformat()}] + ([{"id": 311, "src": "rk", "d": d.date().isoformat()}] if i == 11 else [])})
assert len(st["cw"]["rt"]) == 7 and len(st["cw"]["jobs"]) == 8
fc = lambda: {"time": [(D.date() + datetime.timedelta(days=i)).isoformat() for i in range(8)], "temperature_2m_min": [-2.4] * 8, "temperature_2m_max": [5.6] * 8,  # noqa: E731
              "precipitation_probability_max": [0, 0, 0, 0, 80, 0, 0, 0], "weather_code": [61] * 8}
t = cw.text(st, D, fc)
for want in ("автобуси №3, №14 і тролейбуси №9.", "<b>8</b> нових вакансій у Херсоні: https://svitlo-kherson.github.io/robota.html", "<b>24</b> оголошення", "від −2° до +6°, дощ у середу", "22 січня — День Соборності", "<b>503</b> повідомлення", "загубилися"):
    assert want in t, (want, t)
assert "№48" not in t and not bot.war_kind({"text": t}, {}), t
assert "503" not in cw.text(dict(st, cw=dict(st["cw"], since=D.date().isoformat())), D, fc)       # counted for a part of the week: not told
def broken():
    raise OSError("no forecast")


assert "Транспорт" in cw.text(st, D, broken)                                  # without a forecast the post still goes out
assert cw.text({}, D, fc) == ""                                               # too little to say
cw.forecast, bot._news = fc, lambda: {}
cw.ON = False
cw.run(st, D)
assert not sent                                                               # off until the owner's yes
cw.ON = True
cw.run(st, D - datetime.timedelta(hours=1)); cw.run(st, D - datetime.timedelta(days=1))
bot.AB_NOW["why"] = "official"
cw.run(st, D)
bot.AB_NOW.clear()
assert not sent
cw.run(st, D); cw.run(st, D)
assert len(sent) == 1 and sent[0][1]["disable_notification"] and "share/url" in str(sent[0][1]["reply_markup"])
b = bot.board_kb()["inline_keyboard"][-1][0]
assert "Поділитися" in b["text"] and b["url"].startswith("https://t.me/share/url?url=https%3A%2F%2Ft.me%2F"), b

# 2.01.2027, 18:30: one invitation in the chat, only after the weekly post itself
bot._chat = lambda: "@chat"
at = lambda h, m, d=2: datetime.datetime(2027, 1, d, h, m, tzinfo=bot.KYIV)  # noqa: E731
sent.clear()
cw.chat_invite({"cw": {"d": "2026-12-26", "mid": 5}}, at(18, 40))
s2 = {"cw": {"d": "2027-01-02", "mid": 120}}
cw.chat_invite(s2, at(18, 20)); cw.chat_invite(s2, at(21, 0)); cw.chat_invite(s2, at(18, 40, 9))
bot.AB_NOW["why"] = "official"; cw.chat_invite(s2, at(18, 40)); bot.AB_NOW.clear()
assert not sent, sent
cw.chat_invite(s2, at(18, 40)); cw.chat_invite(s2, at(18, 42))
assert len(sent) == 1 and sent[0][1]["chat_id"] == "@chat" and sent[0][1]["disable_notification"] and "/120" in str(sent[0][1]["reply_markup"]), sent
print("city week: all OK")
