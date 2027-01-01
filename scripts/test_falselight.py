"""29.12: real chat messages that were recorded the wrong way round («немає» → «світло є»), and an accident that the channel later
called «за графіком, а не аварія» although light had gone 45 minutes before the window. Run: python scripts/test_falselight.py"""
import datetime
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import addr  # noqa: E402
import bot  # noqa: E402

bad = []
OFF, ON, NONE = (True, False), (False, True), (False, False)
for t, want in (
        ("5.1 у нас таким не появился свет", OFF), ("1.2 по графику есть а так нету", OFF), ("4.2 має,але немає", OFF),
        ("5.1 так і не з'явилось світло", OFF), ("6.2 досі не дали", OFF), ("5.2 свет не включили", OFF), ("1.1 нет", OFF),
        ("1.1 світло було з 17.00 до 17.15 і все нема знов", OFF), ("6.2 має та не має", OFF), ("6.2 нету", OFF),
        ("Підскажіть кто знає 4.2 світло є чи нема (Нафтовиків/Богуна)", NONE), ("4.2 є світло чи ні?", NONE),
        ("3.1 дали світло?", NONE), ("Чи є світло в 3.1", NONE), ("Где свет 3.1 ?", NONE),
        ("4.2 свет есть", ON), ("4.2 дали", ON), ("2.1 свет дали! Надеюсь он хоть немного побудет у нас в гостях)", ON),
        ("Дали свет 5.2", ON), ("4. 2 світло є, і так завжди", ON), ("1.1 дали свет на сколько неизвестно", ON),
        ("4.3 світло є, а води нема", ON), ("5.1 світла не було добу, дали світло", ON), ("4.2 не було, дали", ON)):
    if bot.light_state(t, True) != want:
        bad.append(("light_state", t, bot.light_state(t, True)))
if bot.still_off("Не дали пенсію"):
    bad.append("still_off outside light")

# addresses
if addr.find_any("Когда по графику,то понятно. А когда должны были дать в 12 и до сих пор нет,тут вопрос", sentence=True):
    bad.append("«дать в 12» is not a house")
a, b = addr.find_any("49 ХГД 3 будинок", sentence=True), addr.find_any("49 Гвардійської Херсонської дивізії 3")
if not a or not b or a["sub"] != b["sub"]:
    bad.append(("49 ХГД", a, b))

# the correction: true only when the outage explains the reports
day = datetime.datetime(2026, 12, 29, tzinfo=bot.KYIV)
at = lambda h, m: day + datetime.timedelta(hours=h, minutes=m)  # noqa: E731
real = bot.sched_now
bot.sched_now = lambda sub, now=None: ("ann", "18:00", "21:00")
before = bot.big_fix_text([("1.1", 15, "")], at(18, 2), at(17, 28).timestamp())
inside = bot.big_fix_text([("1.1", 15, "")], at(18, 40), at(18, 5).timestamp())
if "не аварія" in before or "ще до цього" not in before or "18:00 до 21:00" not in before:
    bad.append(("before", before))
if "це за графіком, а не аварія" not in inside:
    bad.append(("inside", inside))
if bot.before_window(("ann", "00:00", "03:00"), at(23, 55).timestamp(), at(24, 10)) or \
        not bot.before_window(("ann", "00:00", "03:00"), at(23, 0).timestamp(), at(24, 10)):
    bad.append("window across midnight")

# the chat: the same words, end to end
sent = []
bot.api = lambda m, **k: (sent.append((m, k)), {"message_id": 100 + len(sent)})[1]
bot.forward_to_admins = lambda msg, st=None, note="": sent.append(("note", note))
bot.AB_NOW = {}
bot._news = lambda: {}
bot.sched_now = lambda sub, now=None: ("on", "00:00", "sched")


def say(text, uid=1, st=None):
    st = st if st is not None else {"sb": {}, "reports": [], "grp": {}}
    sent.clear()
    bot.light_reply(st, {"chat": {"id": -1}, "from": {"id": uid}, "text": text, "message_id": uid, "message_thread_id": 8}, {"light": 8})
    return st


if [r["off"] for r in say("1.2 по графику есть а так нету")["reports"]] != [True]:
    bad.append("1.2 must be «немає»")
if say("Підскажіть кто знає 4.2 світло є чи нема")["reports"]:
    bad.append("a question is not a report")
for t in ("Ну есть момент", "Мне дали минуту назад буквально", "Вимкнули не о 18.00, а о 17.15"):
    say(t)
    if sent:
        bad.append(("small talk answered", t, sent))
say("на Північному нема")
if not sent:
    bad.append("a short «нема» still gets the question about the підчерга")

bot.windows_over = lambda *a, **k: []      # an outage of the real schedule that has just ended must not drop the reports of this test

why, bot.why_dark = bot.why_dark, lambda *a, **k: ("", "", "")      # the same for the board: 01.01, 12:10, a real outage that ended at 12:00 changed its words
# the pinned board does not say «є» for a підчерга whose neighbours sit in the dark
now = time.time()
st = {"sb": {}, "reports": [{"u": f"a{i}", "s": "1.1", "off": True, "t": int(now) - 60} for i in range(4)]}
rows = [x for x in bot.light_board_text(st).split("\n") if "<b>" in x and "1.1" in x]
if not rows or any(x.startswith("💡") for x in rows) or not any("пишуть, що немає" in x for x in rows):
    bad.append(("board", rows))
bot.why_dark = why

# «Сусіди дізналися»: not a question
if bot.light_info(st, {"chat": {"id": -1}, "message_id": 5, "message_thread_id": 8, "text": "5.2 А как это работает? Сначала график, потом авария?"}, {"light": 8}):
    bad.append("a question became news")

# the owner's note after the end of an outage
bot.ended_recently = lambda sub, now=None, mins=40: "21:00"
sent.clear()
bot.nolight_answer({"sb": {}, "reports": []}, {"text": "4.2 Світла нема"}, 5, 5, "4.2 Світла нема")
if not any(m == "note" and "закінчилось о 21:00" in k for m, k in sent):
    bad.append(("note", [k for m, k in sent if m == "note"]))

print("\n".join(map(str, bad)) or "false light: all OK")
sys.exit(1 if bad else 0)
