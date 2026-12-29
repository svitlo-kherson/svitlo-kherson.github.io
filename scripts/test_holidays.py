"""Holiday posts (bot.holiday_post) and the four Sunday endings (bot.sunday_ask): once, quiet, not during an accident, and never
two requests for money on the same day. Run: python scripts/test_holidays.py"""
import datetime
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bot  # noqa: E402
import viber  # noqa: E402

bad, calls, vb = [], [], []
K = bot.KYIV
bot.channel_name = lambda: "svitlokherson"
bot._chat = lambda: "@chat"
bot.vb = lambda t, *a, **k: vb.append(t) or True
acc = [""]
bot.ab_line = lambda *a, **k: acc[0]


def at(d, h, m=5):
    return datetime.datetime(*map(int, d.split("-")), h, m, tzinfo=K)


def send(m, **k):
    calls.append(k)
    return {"message_id": 1}


# each day: once, to the channel and the chat, without sound, with the sums and the comment
for d in bot.HOLIDAYS:
    calls.clear(), vb.clear()
    st = {}
    acc[0] = ""
    bot.holiday_post(st, at(d, 9), send)
    acc[0] = "🔴"
    bot.holiday_post(st, at(d, 10), send)
    if calls or st:
        bad.append((d, "before 10:00 or during an accident", calls))
    acc[0] = ""
    for h in (12, 13, 16):
        bot.holiday_post(st, at(d, h), send)
    if [c["chat_id"] for c in calls] != ["@svitlokherson", "@chat"] or len(vb) != 1 or not all(c["disable_notification"] for c in calls):
        bad.append((d, "once, everywhere, quietly", [c["chat_id"] for c in calls], len(vb)))
    if "a=20&t=" not in calls[0]["reply_markup"]["inline_keyboard"][0][0]["url"]:
        bad.append((d, "the payment comment"))
calls.clear()
bot.holiday_post({}, at("2027-02-24", 11), send)
bot.holiday_post({"auto_off": 1}, at("2027-03-01", 11), send)
bot.holiday_post({}, at("2027-03-01", 18), send)
if calls:
    bad.append(("other days, /auto off, late evening", calls))
if [datetime.date.fromisoformat(d).weekday() for d in ("2027-05-02", "2027-05-09")] != [6, 6]:
    bad.append("Easter and Mother's day are Sundays")
# one failed chat does not stop the other
calls.clear()


def broken(m, **k):
    calls.append(k["chat_id"])
    raise RuntimeError("x")


bot.holiday_post({}, at("2027-03-01", 11), broken)
if len(calls) != 2:
    bad.append(("a failure in the channel must not stop the chat", calls))
# Sunday: four different endings in four weeks; the channel and the chat never say the same
sun = [at("2027-01-03", 19) + datetime.timedelta(days=7 * i) for i in range(5)]
ch = [bot.sunday_ask(x, bot.DN_CHAN, 434) for x in sun]
ct = [bot.sunday_ask(x, bot.DN_CHAT, 434, shift=2) for x in sun]
if len(set(ch[:4])) != 4 or ch[4] != ch[0] or any(a.split("<")[0] == b.split("<")[0] for a, b in zip(ch, ct)):
    bad.append(("rotation", ch, ct))
if not any("<b>434</b> запитання" in t for t in ch) or any("<b>0</b>" in bot.sunday_ask(x, bot.DN_CHAN, 0) for x in sun):
    bad.append(("the real number, never a zero", ch))
nums = {n: next(t for t in (bot.sunday_ask(x, "x", n) for x in sun) if "відповів" in t) for n in (1, 11, 22, 25, 112)}
if [("запитань" in nums[n]) for n in (1, 11, 22, 25, 112)] != [False, True, False, True, True]:
    bad.append(("plural", nums))
if "&amp;" in viber.plain(ch[1]) or "monobank" not in " ".join(viber.plain(t) for t in ch):
    bad.append(("Viber text", [viber.plain(t) for t in ch]))
# a holiday on Sunday: the evening does not ask for money again
if "monobank" in bot.sunday_ask(at("2027-05-02", 19), "x", 50):
    bad.append("two requests on Easter")
sent = []
bot.api = lambda m, **k: sent.append(k) or {"message_id": 1}
bot.remind_donate({}, at("2027-05-02", 19))
if sent:
    bad.append(("the chat reminder on Easter", sent))
bot.remind_donate({}, at("2027-01-10", 19))
if len(sent) != 1:
    bad.append(("the chat reminder on an ordinary Sunday", sent))
# the whole Sunday post
got = []
bot.to_channel = lambda t, **k: got.append((t, k))
now = at("2027-01-10", 19)
bot.weekly_channel({"wk": {"w": now.strftime("%G-W%V"), "ans": 40}}, now)
if len(got) != 1 or not got[0][1].get("silent") or "Підсумки тижня" not in got[0][0]:
    bad.append(("weekly post", got))
# 1 March 2027 is a Monday: the holiday post, not «how to find your підчерга» at the same hour
got.clear()
bot.weekly_extra({}, at("2027-03-01", 10))
if got:
    bad.append(("1 March 10:00: a second post", got))
import sunday  # noqa: E402

ran = []
sunday.run = lambda st, now=None, send=None: ran.append(now.date().isoformat())
bot.sunday_post({}, at("2027-05-02", 12))
bot.sunday_post({}, at("2027-01-10", 12))
if ran != ["2027-01-10"]:
    bad.append(("Easter: no second daytime post", ran))
print("\n".join(map(str, bad)) if bad else "holidays: all OK")
sys.exit(1 if bad else 0)
