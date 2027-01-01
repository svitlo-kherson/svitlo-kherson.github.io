"""«Куди звернутися?»: plain words get steps and numbers; light reports and addresses stay with the others. Run: python scripts/test_helpme.py"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import addr  # noqa: E402
import bot  # noqa: E402
import helpme as h  # noqa: E402

sent, bad = [], []
bot.api = lambda m, **k: sent.append((m, k)) or {"message_id": 1}
bot.admins = lambda: {1}
bot._news = lambda: {}
bot.forward_to_admins = lambda msg, st=None, note="": sent.append(("note", {"text": note})) or True

WANT = {
    "voda": ("немає води", "Нет воды", "нема води вже другий день", "коли дадуть воду", "у нас нема воды", "вода", "Почему нет воды?", "Без води з ранку", "води немає, Перекопська 146"),
    "teplo": ("нема опалення", "холодні батареї", "нет отопления", "коли дадуть тепло", "батареї не гріють", "холодно в квартире", "дуже холодно вдома", "замерзаємо", "де взяти обігрівач", "кому дают обогреватели", "пакунок тепла", "вдома мороз"),
    "haz": ("нема газу", "газ отключили", "чому немає газу", "газу нема третій день"), "hazpokaz": ("показники газу", "передать показания счетчика газа", "рахунок за газ", "как оплатить газ", "борг за газ"), "zapah": ("пахне газом", "запах газа в подъезде", "чую газ"),
    "truba": ("прорвало трубу", "затопили соседи", "тече труба на кухні", "каналізація забилась"),
    "lift": ("ліфт не працює", "застряг у ліфті", "не работает лифт"), "internet": ("немає інтернету", "интернет пропал"),
    "lichylnyk": ("передати показники лічильника води",),
    "pasport": ("потерял паспорт", "загубила паспорт", "вкрали документи", "паспорт утеряла", "втратив id-картку"),
    "dokumenty": ("де зробити паспорт", "як прописатися", "потрібна довідка, де взяти довідку", "цнап"),
    "subsydiia": ("нужна субсидия", "потрібна субсидія", "оформить субсидию"), "pensiia": ("не прийшла пенсія", "где моя пенсия", "пенсійне посвідчення"),
    "zyma-1000": ("коли виплатять 1000 допомоги", "зимова доплата"), "zyma-19400": ("19400 кому дають",), "vpo": ("виплати ВПО", "допомога переселенцям"),
    "zhytlo": ("вибило вікна", "єВідновлення", "повредило крышу", "компенсація за житло"), "poraneni": ("я поранений, яка допомога",),
    "narodyvsia": ("народилася дитина", "родился сын", "свідоцтво про народження"), "smert": ("помер батько", "умерла мама", "допомога на поховання", "как похоронить"),
    "bazova": ("малозабезпечена сім’я", "многодетная семья"), "shahrai": ("мене обманули шахраї", "мошенники сняли деньги", "загубила банківську картку", "вкрали гроші"),
    "predmet": ("знайшли гранату", "підозрілий предмет біля дому"), "nasylstvo": ("муж меня бьет", "чоловік б’є мене", "домашнє насильство"),
    "vazhko": ("мені дуже страшно", "потрібен психолог", "важко на душі"), "zhyttia": ("не хочу жити", "не хочу больше жить"),
    "invalidnist": ("як оформити інвалідність", "продлить инвалидность"), "taksi": ("соціальне таксі", "соцтакси"), "evakuatsiia": ("евакуація", "хочу виїхати з Херсона"),
    "znykly": ("пропал человек", "чоловік у полоні"), "bezrobittia": ("стати на облік по безробіттю", "втратила роботу"), "yuryst": ("потрібен юрист", "бесплатный адвокат"),
    "rahunok": ("передати показники світла", "показания счетчика", "долг за свет", "заплатить за свет", "оплата за електроенергію"),
    "shkola": ("школа онлайн чи офлайн", "чи працює садок", "садик", "когда откроют школы"), "hotivka": ("банкомат", "где снять деньги", "де працює банкомат"),
    "miskrada": ("телефон міськради", "горсовет", "як додзвонитися в ХМВА"),
    "napruha": ("низька напруга", "скачет напряжение", "світло блимає", "мигает свет"), "providi": ("обірвало провід", "искрит провод"), "dvir": ("не вивозять сміття", "не горит фонарь на улице", "впало дерево", "яма на дорозі"),
    "zariad": ("пункт незламності", "где зарядить телефон", "де погрітися"), "zviazok": ("немає зв’язку", "не работает связь киевстар"),
    "dopomoha": ("гуманітарна допомога", "где взять дрова", "продуктовий набір"), "tvaryna": ("зникла кішка", "нашли собаку"),
    "pohano": ("мені погано", "викликати швидку", "телефон скорой", "мамі стало погано", "болить серце", "температура у дитини", "плохо себя чувствую", "інсульт що робити"),
    "likar": ("болить зуб", "терапевт", "як записатися до лікаря", "запись к врачу", "потрібен кардіолог", "сімейний лікар", "лікар", "где принимает терапевт", "змінити лікаря"),
    "likarni": ("телефон лікарні", "номер больницы", "дитяча поліклініка"), "liky": ("де купити ліки", "какие аптеки работают", "нужен инсулин", "е-рецепт", "рецепт на антибіотик"),
    "dostupni": ("доступні ліки", "бесплатные лекарства", "безкоштовний інсулін"),
    "podatky": ("як закрити ФОП", "телефон податкової"), "skarha": ("куда жаловаться на обленерго", "куди поскаржитися", "хочу подать жалобу")}
for k, ts in WANT.items():
    if not h.alive(k):              # a payment whose term is over (city_aid.json, «until») goes away by itself
        continue
    for t in ts:
        if h.find(t) != k:
            bad.append((k, t, h.find(t)))
# not ours: light, thanks, addresses, words about the site
for t in ("немає світла", "нет света", "Ні світла ні води. 1,3", "5.2 немає", "коли дадуть світло", "Перекопська 146", "дякую", "привіт", "графік 2.3", "Адвокатська 12",
          "світла нема, без телефону", "задонатив 1000 грн", "телефон помер", "телефон умер, света нет", "скарга на графік", "хочу поскаржитися на бот", "у нас вимкнули", "2.1 нет газа",
          "Газова 5", "вулиця Водопровідна", "коли увімкнуть", "що зі світлом", "тепло дякую за бот", "/post Немає води", "робота", "1.3", "температура завтра", "яка температура", "рецепт борщу", "бот погано працює", "дуже погано зі світлом", "Очень плохо что нас не слышат", "лікую", "в лікарні немає світла"):
    if h.find(t):
        bad.append(("not ours", t, h.find(t)))
for x in {x for q in json.loads(addr.DATA.read_text(encoding="utf-8"))["queues"] for b_ in q["subs"] for b in b_["blocks"] for x in b["items"]}:
    for t in (x, x.split(" ")[0] + " 12", re.sub(r"\s\d.*$", "", x)):
        if h.find(t):
            bad.append(("a street", t, h.find(t)))

# every case has steps and at least one number, a text that Telegram takes, and a way back
for k, c in h.CASES.items():
    if not h.alive(k):
        continue
    t, kb = h.card(k)
    if "1. " not in t or not (c.get("kb") or re.search(r"📞.*\n<b>[\d(]", t)) or len(t) > 3500 or t.count("<b>") != t.count("</b>") or "None" in t:
        bad.append(("card", k, t))
    if any(len(b.get("callback_data", "").encode()) > 64 for r in kb["inline_keyboard"] for b in r) or c["g"] and c["g"] not in h.GROUPS or c["g"] and not c["b"]:
        bad.append(("buttons", k))
    if re.search(r"вул\.|просп\.|, буд", t):
        bad.append(("an address", k))
if h.aid("zyma-1000", "2027-03-01") or not h.aid("zyma-1000", "2027-02-28"):
    bad.append("a term that has passed")
for g in h.GROUPS:
    assert len(h.group(g)[1]["inline_keyboard"]) > 2, g

assert all(set(v) == {k for k, c in h.CASES.items() if c["g"] == g} for g, v in h.ORDER.items())

# the way through the bot
st = {"reports": [], "sb": {}}


def say(text, uid=5):
    sent.clear()
    bot.handle_private(st, {"chat": {"id": uid, "type": "private"}, "from": {"id": uid}, "text": text, "message_id": 3})
    return " ".join(k.get("text") or "" for _, k in sent)


def press(data):
    sent.clear()
    bot.handle_callback(st, {"id": "q", "from": {"id": 5}, "data": data, "message": {"chat": {"id": 5, "type": "private"}, "message_id": 6}})
    return sent[-1]


for t in ("/kudy", "куди звернутися", "/start help"):
    assert "Куди звернутися?" in say(t) and len(sent) == 1, t
N = __import__("phonefix").fix              # the number may have been changed by the owner with /telefon
assert N("066 040 01 32") in say("нет воды") and len(sent) == 1 and N("066 040 01 32") in say("нема води", 1)
assert "hp_c_liky" in str(sent) or say("/start likar") and "hp_c_liky" in str(sent)
assert "Загубили" in say("/start help_pasport") and "Куди звернутися?" in say("/start help_zzz")
assert N("0 800 210 160") in say("не хочу жити") and not [1 for m, _ in sent if m == "note"]
long = "Добрий день, підкажіть, будь ласка, моя мама не отримала пенсію за грудень, картка у неї стара, банк каже чекати, пошта теж нічого не знає, а нам треба ліки купувати"
assert N("0 800 503 753") in N(say(long)) and len(sent) == 1
c0 = json.dumps(st, ensure_ascii=False)
assert "жити" not in c0 and "мама" not in c0 and "zhyttia" not in c0
assert press("hp_home")[0] == "editMessageText" and "hp_g_docs" in str(press("hp_home")) and "hp_c_pasport" in str(press("hp_g_docs"))
assert "102" in press("hp_c_pasport")[1]["text"] and press("hp_n_home")[0] == "sendMessage" and "hp_home" in str(press("ci_home"))
assert press("hp_c_nothing")[1]["text"].startswith("🙋")
print("\n".join(map(str, bad)) or "ok")
sys.exit(bool(bad))
