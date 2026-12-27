"""The one approved water-meter post: 28.12 from 10:00, once, quiet, channel + Viber/Facebook."""
import sys, datetime, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import bot
sent, vbs = [], []
bot.channel_name = lambda: "svitlokherson"
bot.vb = lambda t, st=None: vbs.append(t)
send = lambda m, **k: sent.append((m, k)) or {"message_id": 9}
st, K = {}, bot.KYIV
bot.water_post(st, datetime.datetime(2026, 12, 28, 9, 59, tzinfo=K), send); assert not sent
bot.water_post(st, datetime.datetime(2026, 12, 28, 10, 1, tzinfo=K), send)
assert len(sent) == 1 and sent[0][1]["disable_notification"] and len(vbs) == 1 and "095 640 09 07" in sent[0][1]["text"]
bot.water_post(st, datetime.datetime(2026, 12, 28, 11, 0, tzinfo=K), send); assert len(sent) == 1
bot.water_post({}, datetime.datetime(2026, 12, 29, 10, 30, tzinfo=K), send); assert len(sent) == 1
print("water post: all OK")
