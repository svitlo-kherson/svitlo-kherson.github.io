"""31.12 review: the morning message repeats nothing and names no past hours; the evening summary counts and ends accidents honestly;
the midnight wishes ask for no money while neighbours sit without light."""
import datetime, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import bot
K = bot.KYIV
at = lambda d, h, m=0: datetime.datetime(2026, 12, d, h, m, tzinfo=K)
bot._queues = lambda: [{"q": 3, "times": [["06:00", "09:00"], ["15:00", "18:00"]]}, {"q": 4, "times": [["00:00", "03:00"], ["09:00", "12:00"], ["18:00", "21:00"]]},
                       {"q": 5, "times": [["03:00", "06:00"]]}, {"q": 6, "times": []}]
NEWS = {"date": "2026-12-31", "posts": [{"items": [{"subs": ["3.1", "3.2"], "from": "06:00", "to": "09:00"}]}]}
bot._news = lambda: NEWS
d = lambda s: bot.day_lines(s, at(31, 6, 30))
assert d("3.2") == ["📢 ХМВА оголосила: <b>06:00–09:00</b>", "За графіком ще можливо: <b>15:00–18:00</b>"], d("3.2")
assert d("4.3") == ["За графіком ще можливо: <b>09:00–12:00, 18:00–21:00</b>"], d("4.3")
assert "більше немає" in d("5.1")[0] and "відключень немає" in d("6.1")[0]
assert [bot._msgs(n) for n in (1, 183, 11, 12, 158, 22)] == ["повідомлення", "повідомлення", "повідомлень", "повідомлень", "повідомлень", "повідомлення"]

bot.topics, bot._chat, bot.links = (lambda: {"light": 1}), (lambda: -100), (lambda: {"channel": "https://t.me/x", "chat": ""})
bot.channel_name = lambda: "x"
sent = []
bot.api = lambda m, **k: sent.append(k) or {"message_id": 1}
bot.AB_NOW = {}
st = {"day": {"d": "2026-12-31", "n": 183, "acc": [["3.3", "13:02", "", 15], ["2.2", "13:02", "15:03", 1]]}}
bot.evening_summary(st, at(31, 21, 0))
t = sent[0]["text"]
assert "• <b>3.3</b> — з 13:00, далі нових повідомлень не було (багато сусідів)" in t and "• <b>2.2</b> — з 13:00 до 15:00 (один сусід)" in t and "183" not in t and "Дякуємо всім" in t, t

for n, asks in ((0, True), (9, False)):
    sent.clear()
    st = {"web": [], "reports": [{"u": f"a{i}", "s": "3.1", "off": True, "t": int(at(31, 23, 45).timestamp()) + i} for i in range(n)]}
    bot.midnight_post(st, at(31, 23, 59))
    assert sent and all(("20 ₴" in x["text"]) == asks == ("reply_markup" in x) for x in sent), (n, sent)
print("day lines ok")
