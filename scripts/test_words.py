"""30.12: a thousand chat messages of 28–30.12 were read again: what the bot missed («5.3 дали», «1.1немає», «6.1-»), read the wrong way
round («дали и выключили», «у всіх дали, крім нас», «пишут, есть свет») or answered with a made-up address.
Run: python scripts/test_words.py"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import addr  # noqa: E402
import bot  # noqa: E402

bad = []
OFF, ON, NONE = (True, False), (False, True), (False, False)
for t, want in (
        ("1.1немає", OFF), ("6.1нету", OFF), ("1.1вимкнули", OFF), ("Нет света2.2", OFF), (".5.2 світла немає", OFF), ("6.1-", OFF), ("4.2 -", OFF),
        ("5.2 виключили свет", OFF), ("5.2 выключили", OFF), ("3,3 рубанули", OFF), ("4.2 тоже так откл", OFF), ("6.1 минус свет", OFF),
        ("4,2 немаэ с 16,20", OFF), ("Немааааак 5.1", OFF), ("Черга 3.1 без 💡", OFF), ("Ні світла ні води. 1,3", OFF),
        ("5.2 дали и виключили через 5 минут", OFF), ("5.2 дали на 5 минут и виключили", OFF), ("1.3 включили в 12.30 выключили в 16.00", OFF),
        ("4.3 світло було 1 годину, знов виключили", OFF), ("2.1 немає, на 2 години дали за добу", OFF), ("2.1 у всіх дали, крім нас", OFF),
        ("6.2 і не вмикали від учора", OFF), ("3.1 3.2 нет, есть хоть какая-то информация?", OFF), ("3.1 немає за графіком", OFF),
        ("5.3 є", ON), ("5.3 🥳💡є", ON), ("2.1 есть", ON), ("Черга 4.1света пришла", ON), ("5.2 з'явився, дякую енергетикам", ON),
        ("4:3 свет есть", ON), ("5.2 дали 5 минут назад", ON), ("3.1 дали з затримкою 45хв", ON), ("4.3 не було, дали", ON),
        ("Пишут 5.2 есть свет", NONE), ("интересно, в каком месте дали свет 2.1", NONE), ("3.1 не у всіх є світло", NONE),
        ("2.1 на 4 минуты дали за сутки", NONE), ("1.1 есть свет у кого то?", NONE), ("Який час у вас немає світла?", NONE),
        ("4.2 світло є, по графіку немає відключень?", NONE), ("3.3 вода есть", NONE), ("2.1 нет газа", NONE), ("Вам и написали, график есть", NONE),
        # 31.12
        ("3.3 света нет , сегодня включили в 8 00 , холодно", OFF), ("5.1 світла немає з вечора, сьогодні дали о 8", ON),
        ("5.2 нема світла північний не весь включили, чому комусь в 23 дали,а нам ні", OFF), ("3.3+", ON), ("4.2 світло +", ON), ("1.3 тоже минус", OFF),
        ("Слов нет. Праздник. Нахер тот свет", NONE), ("Сил немає, 5.2 світла нема", OFF), ("Підчерга 6 3,світла немає,кожен день", OFF)):
    if bot.light_state(t, True) != want:
        bad.append(("light_state", t, bot.light_state(t, True)))
if bot.subs_in("з 16.30 нема") or bot.subs_in(".5.2 нема") != ["5.2"] or bot.subs_in("Підчерга 6 3,світла немає") != ["6.3"] or bot.subs_in("черга 1 3, 4 немає"):
    bad.append("subs_in")

# addresses that nobody wrote
for t in ("а у нас 4 минуты и все", "Только очередь 1 без света", "У вас хоть 4 минути було"):
    if addr.find_any(t, sentence=True):
        bad.append(("not an address", t, addr.find_any(t, sentence=True)))
for t in ("У нас первый раз включили", "Это да, у людей уже больше суток нет"):
    if bot.street_hint(t):
        bad.append(("not a street", t))
for t, want in (("зі вчора з 17:50", True), ("У нас по графику с 18 до 21", True), ("Его нет с 19", True), ("За полтора суток 8 минут света", True),
                ("Перекопська 146", False), ("Перекопська 146 немає з 18", False), ("28 Армії 5", False), ("200-річчя Херсона", False), ("Садова 5 до 21", False)):
    if bot.no_house(t) != want:
        bad.append(("no_house", t, not want))

# end to end
sent = []
bot.api = lambda m, **k: (sent.append((m, k)), {"message_id": 100 + len(sent)})[1]
bot.forward_to_admins = lambda msg, st=None, note="": sent.append(("note", {"text": note})) or True
bot.AB_NOW = {}
bot._news = lambda: {}
LATER = f"{(time.gmtime().tm_hour + 6) % 24:02d}:00"      # the next outage is hours away at any time of the run (1.01: at 17:30 «18:00» meant «switched off a little early»)
bot.sched_now = lambda sub, now=None: ("on", LATER, "sched")
bot.ended_recently = lambda sub, now=None, mins=40: ""
TP = {"light": 8, "general": 6, "talk": 16, "util": 1816}
now = int(time.time())


def chat(text, thread=8, st=None, reply=None):
    st = st if st is not None else {"sb": {}, "reports": [], "grp": {}}
    sent.clear()
    m = {"chat": {"id": -1}, "from": {"id": 5}, "text": text, "message_id": 50}
    if thread:
        m["message_thread_id"] = thread
    if reply:
        m["reply_to_message"] = reply
    bot.light_reply(st, m, TP)
    return st, [k.get("text", "") for mm, k in sent if mm == "sendMessage"]


def private(text):
    sent.clear()
    st = {"sb": {}, "reports": []}
    bot.handle_private(st, {"chat": {"id": 77, "type": "private"}, "from": {"id": 77}, "text": text, "message_id": 5})
    return [(r["s"], r["off"]) for r in st["reports"]], " ".join(k.get("text", "") for mm, k in sent if mm == "sendMessage")


many = {"sb": {}, "grp": {}, "reports": [{"u": f"a{i}", "s": "6.2", "off": True, "t": now - 60} for i in range(5)]}
_, a = chat("Где свет 6.2?", st=many)
if len(a) != 1 or "багато сусідів" not in a[0] or "має бути світло" in a[0] or "1549" not in a[0]:
    bad.append(("where is the light, neighbours wrote «немає»", a))
if [r for r in many["reports"] if r["u"] == bot.who(5)]:
    bad.append("a question became a report")
_, a = chat("Напишіть будь ласка де зараз є світло!", st={"sb": {}, "grp": {}, "reports": list(many["reports"])})
if len(a) != 1 or "Прикро" in a[0] or "немає: 6.2\n" not in a[0]:
    bad.append(("the whole city", a))
# «вода» topic: «1.1 немає» there is about water; the general talk: about light
if chat("6.2 немає", thread=1816)[0]["reports"] or not chat("6.2 немає", thread=None)[0]["reports"] or not chat("5.3 дали", thread=16)[0]["reports"]:
    bad.append("topics")
# two neighbours talk
if chat("нету(", reply={"message_id": 40, "from": {"id": 6}})[1]:
    bad.append("the bot cut into a talk")
if not chat("нету(", reply={"message_id": 8, "from": {"id": 6}})[1]:
    bad.append("the first message of the topic is not a neighbour's")
_, a = chat("Тільки що дали світло")
if len(a) != 1 or "Прикро" in a[0]:
    bad.append(("«дали» is no reason for «Прикро»", a))
bot.ended_recently = lambda sub, now=None, mins=40: "18:00"
_, a = chat("6.2 немає")
if "15–40" not in a[0] or "аварійне" in a[0]:
    bad.append(("ten minutes after the end of an outage", a))
bot.ended_recently = lambda sub, now=None, mins=40: ""

for t, want in (("1.1немає", [("1.1", True)]), ("5.3 дали", [("5.3", False)]), ("5.3 є", [("5.3", False)]), ("1.1 так і немає", [("1.1", True)]),
                ("2.1 2.2 нету", [("2.1", True), ("2.2", True)]), ("2.1 у всіх дали, крім нас", [("2.1", True)]), ("Пишут 5.2 есть свет", [])):
    got, a = private(t)
    if got != want or "Не знайшов" in a or "адміністратору" in a:
        bad.append(("private", t, got, a[:80]))
for t in ("1.1 чекати світло, чи ні?", "5.2 дайте світла"):
    got, a = private(t)
    if got or "адміністратору" in a or t[:3] not in a:
        bad.append(("private question", t, got, a[:80]))
if "Не знайшов" in private("зі вчора з 17:50")[1]:
    bad.append("a time is not an address")

print("\n".join(map(str, bad)) or "words: all OK")
sys.exit(1 if bad else 0)
