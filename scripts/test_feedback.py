"""«Допомогло / Не те»: where the buttons are and are not, one count per tap, no text and no person kept. Run: python scripts/test_feedback.py"""
import datetime
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bot  # noqa: E402
import feedback as f  # noqa: E402
import helpme  # noqa: E402

bad, sent = [], []
bot.api = lambda m, **k: (sent.append((m, k)), {"message_id": 100 + len(sent)})[1]
bot.forward_to_admins = lambda *a, **k: True
bot.admins = lambda: {1}
bot._news = lambda: {}
UID = 987654321


def check(what, ok, *more):
    if not ok:
        bad.append((what,) + more)


def ask(text, st=None):
    sent.clear()
    bot.handle_private(st if st is not None else {"reports": [], "sb": {}}, {"chat": {"id": UID, "type": "private"}, "from": {"id": UID}, "text": text, "message_id": 5})
    return [b["callback_data"] for _, k in sent for r in (k.get("reply_markup") or {}).get("inline_keyboard", []) for b in r if b.get("callback_data", "").startswith("fb_")]


for t, topic in (("Перекопська 146", "addr"), ("немає води", "hp_voda"), ("загубила паспорт", "hp_pasport"), ("банкомат", "hp_hotivka"), ("курс доллара", "rate"),
                 ("здам квартиру", "market"), ("де світло 2.1", "imp"), ("вода є?", "water"), ("чи ходять автобуси", "transport")):
    check("buttons", ask(t) == [f"fb_y_{topic}", f"fb_n_{topic}"], t, ask(t))
for t in ("не хочу жити", "муж бьет", "мені погано", "дуже страшно", "знайшов міну", "мене обманули шахраї", "померла мама", "я поранений", "оформить инвалидность", "дякую", "2.1 немає світла"):
    check("no buttons", not ask(t), t, ask(t))
for k, c in helpme.CASES.items():
    kb = f.add("hp_" + k, {"inline_keyboard": []})["inline_keyboard"]
    check("a name", bool(kb) == (not c.get("hot") and k not in f.SILENT) and all(len(b["callback_data"].encode()) <= 64 for r in kb for b in r), k)

st = {"reports": [], "sb": {}}
kb = f.add("hp_voda", helpme.card("voda")[1])


def tap(data, mid=7, markup=None):
    sent.clear()
    bot.handle_callback(st, {"id": "1", "data": data, "from": {"id": UID}, "message": {"message_id": mid, "chat": {"id": UID}, "reply_markup": markup or kb}})


tap("fb_y_hp_voda")
edit = [k for m, k in sent if m == "editMessageReplyMarkup"]
check("thanks", len(edit) == 1 and edit[0]["reply_markup"]["inline_keyboard"][-1][0]["callback_data"] == "fb_ok"
      and edit[0]["reply_markup"]["inline_keyboard"][:-1] == kb["inline_keyboard"][:-1], edit)
tap("fb_y_hp_voda")                                    # a double tap
tap("fb_n_hp_voda", 8)
check("another way", any("/kudy" in k.get("text", "") for m, k in sent if m == "sendMessage"))
for x in ("fb_y_made_up", "fb_y_hp_zhyttia", "fb_ok", "fb_n_hp_"):
    tap(x, 9)
check("counts", {k: v for k, v in st["wk"].items() if k != "w"} == {"fy_hp_voda": 1, "fn_hp_voda": 1}, st["wk"])
check("nobody is kept", str(UID) not in json.dumps(st) and bot.who(UID) not in json.dumps(st) and set(st) <= {"reports", "sb", "wk"}, st)
w = f.week({"w": "2026-W53", "fy_hp_voda": 7, "fn_hp_voda": 1, "fn_addr": 3, "fy_addr": 9, "fn_made_up": 5, "ans": 4})
check("the week", "<b>16</b>" in w and "<b>4</b>" in w and w.index("Адреса й графік — 3 з 12") < w.index("Немає води — 1 з 8") and f.week({"ans": 3}) == "", w)
sun = datetime.datetime(2027, 1, 3, 20, 5, tzinfo=bot.KYIV)
sent.clear()
bot.weekly_owner({"wk": {"w": sun.strftime("%G-W%V"), "fy_addr": 2}}, sun)
check("to the owner", any("допомогла" in k.get("text", "") for _, k in sent), sent)

print("feedback:", "all OK" if not bad else bad)
sys.exit(1 if bad else 0)
