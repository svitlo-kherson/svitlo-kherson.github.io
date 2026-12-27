#!/usr/bin/env python3
"""Weather warnings of the regional hydrometeorological centre (news.weather / news.warning) and how the bot uses them."""
import datetime, sys
sys.path.insert(0, ".")
import news

K = news.KYIV
W = news.warning
d = lambda s: datetime.datetime.fromisoformat(s).replace(tzinfo=K)

w = W("❗️Попередження про небезпечні метеорологічні явища на 27 грудня 2026 року:\n\nПо  Херсонській  області  та м.Херсону - Вночі та вранці туман, видимість 200-500 м (I рівень небезпечності - жовтий 🟡).\n\n🇺🇦Прогноз погоди на 27 грудня 2026 року по Херсонщині:\nХмарно.Вітер 5-10 м/с.", d("2026-12-26T13:47"))
assert w == {"day": "2026-12-27", "text": "Вночі та вранці туман, видимість 200–500 м", "level": 1, "kinds": ["fog"], "am": True}, w
w = W("❗️Попередження про небезпечні метеорологічні явища на 27 листопада 2026 року:\n\nВночі та вранці на дорогах м.Херсон - ожеледиця, по Херсонській області - місцями ожеледиця (I рівень небезпечності - жовтий 🟡).\n\n", d("2026-11-26T14:10"))
assert w["day"] == "2026-11-27" and w["kinds"] == ["ice"] and w["text"].startswith("Вночі та вранці на дорогах м.Херсон — ожеледиця"), w
w = W("‼️Попередження про небезпечне метеорологічне явище:\n\nВ найближчі 1-2 години 17 листопада 2026 року по Херсонській області та м.Херсону дощ досягне критерію значний ≥15 мм (І рівень небезпечності - жовтий🟡).\n\n#ХерсонПогода \n#попередження", d("2026-11-17T18:51"))
assert w["day"] == "2026-11-17" and w["text"] == "В найближчі 1–2 години 17 листопада дощ досягне критерію значний ≥15 мм" and w["kinds"] == ["rain"] and not w["am"], w
w = W("❗️Попередження про небезпечні метеорологічні явища на 13 листопада 2026 року:\n\nПо Херсонській області та м.Херсону - Вночі та вранці туман, видимість 200-500 м. Вдень пориви південного вітру 15-20 м/с (II рівень небезпечності - помаранчевий 🟠).", d("2026-11-12T13:51"))
assert w["level"] == 2 and w["kinds"] == ["fog", "wind"] and not w["am"] and "Вдень пориви" in w["text"], w
w = W("❗️Попередження про небезпечні метеорологічні явища на 2 січня 2027 року:\n\nПо Херсонській області та м.Херсону - На дорогах ожеледиця (I рівень небезпечності - жовтий 🟡).", d("2026-12-31T13:00"))
assert w["day"] == "2027-01-02", w
assert W("🔶Огляд агрометеорологічних умов: небезпечних явищ не було", d("2026-12-01T10:00")) is None
assert W("🇺🇦Прогноз погоди на 27 грудня: вночі та вранці туман. #попередження", d("2026-12-26T13:00")) is None
print("ok")

# the channel page: newest warning per day, only today and tomorrow
def blk(pid, iso, text):
    return (f'<div class="tgme_widget_message_wrap"><div class="tgme_widget_message" data-post="kherson_pogoda/{pid}">'
            f'<div class="tgme_widget_message_text js-message_text" dir="auto">{text.replace(chr(10), "<br/>")}</div>'
            f'<time datetime="{iso}" class="time">x</time></div></div>')
T = "❗️Попередження про небезпечні метеорологічні явища{}:\n\nПо Херсонській області та м.Херсону - {} (I рівень небезпечності - жовтий 🟡)."
page = "".join([blk(5350, "2026-12-24T11:00:00+00:00", T.format(" на 25 грудня 2026 року", "Вночі туман")),
                blk(5352, "2026-12-25T21:40:00+00:00", T.format(" на 26 грудня 2026 року", "Вночі та вранці туман")),
                blk(5356, "2026-12-26T06:00:00+00:00", T.format("", "26 грудня в першій половині дня збережеться туман з видимістю 200-500 м")),
                blk(5357, "2026-12-26T09:47:00+00:00", T.format(" на 27 грудня 2026 року", "Вночі та вранці туман, видимість 200-500 м")),
                blk(5358, "2026-12-26T10:00:00+00:00", "🇺🇦Прогноз погоди на 27 грудня 2026 року: туман")])
wx = news.weather(d("2026-12-26T14:00"), page=page)
assert [(x["id"], x["day"]) for x in wx] == [(5356, "2026-12-26"), (5357, "2026-12-27")], wx
assert wx[0]["url"] == "https://t.me/kherson_pogoda/5356" and wx[0]["at"] == "08:00" and wx[0]["am"], wx
news.fetch = lambda url: (_ for _ in ()).throw(OSError("down"))
assert news.weather(d("2026-12-26T14:00")) is None
print("ok2")

# the bot: one line in the morning board, a post of its own only for dangerous kinds, once
import bot
NJ = {"weather": [{"day": "2026-12-26", "text": "Вночі та вранці туман, видимість 200–500 м", "level": 1, "kinds": ["fog"], "am": True, "id": 5356},
                  {"day": "2026-12-27", "text": "На дорогах ожеледиця", "level": 1, "kinds": ["ice"], "am": False, "id": 5357}]}
assert bot.wx_line(d("2026-12-26T07:30"), NJ) == "🌫️ <b>Синоптики попереджають:</b> вночі та вранці туман, видимість 200–500 м."
assert bot.wx_line(d("2026-12-26T13:10"), NJ) == ""                 # a morning fog is over by the afternoon
assert [w["id"] for w in bot.wx_live(d("2026-12-26T11:00"), NJ)] == [5356]
assert [w["id"] for w in bot.wx_live(d("2026-12-26T14:00"), NJ)] == [5357]   # tomorrow's from noon
bot._news = lambda: NJ
bot.channel_name = lambda: "svitlokherson"
sent = []
bot.to_channel = lambda t, silent=False, **k: sent.append((t, silent)) or ""
st = {}
bot.weather_post(st, d("2026-12-26T09:00"))
assert not sent                                                      # fog of level I: only the morning line
bot.weather_post(st, d("2026-12-26T14:00"))
assert len(sent) == 1 and sent[0][1] and "🧊 <b>Синоптики попереджають: завтра, 27 грудня</b>\nНа дорогах ожеледиця." in sent[0][0], sent
assert "Взуття з рифленою" in sent[0][0] and "І рівень небезпечності (жовтий)" in sent[0][0] and "гідрометеорології" in sent[0][0]
bot.weather_post(st, d("2026-12-26T16:00")); assert len(sent) == 1   # once
bot.weather_post(st, d("2026-12-27T08:00")); assert len(sent) == 1   # the same warning on its day: not again
NJ["weather"][1] = dict(NJ["weather"][1], id=5360)                     # a refined warning, same day and kind: not again
bot.weather_post(st, d("2026-12-27T09:00")); assert len(sent) == 1
st2 = {}
bot.weather_post(st2, d("2026-12-26T22:30")); assert not sent[1:]    # never at night
bot.WEATHER_ON = False
bot.weather_post({}, d("2026-12-26T14:00")); assert len(sent) == 1
bot.WEATHER_ON = True
# the morning board carries the line
bot._queues = lambda: [{"q": "1", "times": [["08:00", "10:00"]]}]
bot.extras_lines = lambda st, day: []
NJ["date"] = "2026-12-26"
t = bot.board_text(d("2026-12-26T07:05"), {})
assert t.split("\n")[1] == "🌫️ <b>Синоптики попереджають:</b> вночі та вранці туман, видимість 200–500 м.", t[:200]
print("ok3")
w = W("❗️Попередження про небезпечні метеорологічні явища:\n\n27 грудня до кінця дня по Херсонській області та м.Херсону збережеться туман з видимістю 200-500м (I рівень небезпечності - жовтий 🟡).", d("2026-12-27T09:39"))
assert w["text"] == "До кінця дня збережеться туман з видимістю 200–500м" and w["day"] == "2026-12-27" and not w["am"], w
print("ok4")
