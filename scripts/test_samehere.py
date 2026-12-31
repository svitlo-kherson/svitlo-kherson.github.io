"""«6.3 без світла з 16:20» — «3,3 так же»: a reply that says «the same here» is a report too (30.12, 23:59)."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import bot
bot.api = lambda m, **k: {"message_id": 1}
bot.AB_NOW = {}
bot._news = lambda: {}
bot.windows_over = lambda *a, **k: []
bot.sched_now = lambda sub, now=None: ("on", "18:00", "sched")
bot.is_admin = lambda chat, uid: False
TP = {"light": 8, "general": 6, "talk": 16}


def got(text, to):
    st = {"sb": {}, "reports": [], "grp": {}}
    bot.light_reply(st, {"chat": {"id": -1}, "from": {"id": 5}, "text": text, "message_id": 50, "message_thread_id": 8,
                         "reply_to_message": {"message_id": 40, "from": {"id": 6}, "text": to}}, TP)
    return [(r["s"], r["off"]) for r in st["reports"]]


OFF = "Черга 6.3 без світла з 16:20.\nПро нас взагалі забули?"
for t in ("3,3 так же", "3.3 теж", "у нас 3.3 тоже.", "3.3 так само"):
    assert got(t, OFF) == [("3.3", True)], (t, got(t, OFF))
assert got("3.3 теж", "6.3 світло є") == [("3.3", False)]
for t, to in (("3.3 теж?", "Коли вже весна"), ("3,3", OFF), ("3.3 так же дали?", OFF)):
    assert ("3.3", True) not in got(t, to), (t, got(t, to))
print("same here ok")
