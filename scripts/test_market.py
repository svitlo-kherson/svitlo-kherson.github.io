"""«Продам · Обміняю»: humanitarian aid is never sold (removed with a note), exchange is fine; the evening post in the channel.
Run: python scripts/test_market.py"""
import datetime, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bot  # noqa: E402

bad, sent, deleted = [], [], []
bot.api = lambda m, **k: sent.append((m, k)) or {"message_id": 500 + len(sent)}
bot.try_delete = lambda c, m: deleted.append(m)
tp = dict(bot.topics(), move_ads=True, closed=[])
bot.topics = lambda: tp
M = lambda t, n, **k: dict({"chat": {"id": -1}, "from": {"id": 5, "first_name": "Оля"}, "text": t, "message_id": n,
                            "message_thread_id": tp["market"], "is_topic_message": True}, **k)
st = {}
for t in ("Продам гуманітарку: олія, крупа — 300 грн", "Гумпомощь продаю недорого, ціна 200"):
    sent.clear(); deleted.clear()
    if not bot.market_check(st, M(t, 1), tp) or deleted != [1] or "201-2" not in sent[-1][1]["text"]:
        bad.append(("hum sale", t, deleted, sent[-1:]))
for t in ("Віддам гуманітарку — набір круп, Шуменський", "Обмін: 1л олії на 7 кг вівсянки, Шуменський",
          "Продам павербанк 20000 мАг, 800 грн, Таврійський, тел 0501234567"):
    deleted.clear()
    if bot.market_check(st, M(t, 2), tp) or deleted:
        bad.append(("allowed ad removed", t))
if "0501234567" in str(st.get("mk")):
    bad.append(("phone kept in the digest", st.get("mk")))
# General: a humanitarian sale is removed, not moved
sent.clear(); deleted.clear()
g = {"chat": {"id": -1}, "from": {"id": 6, "first_name": "Іван"}, "text": "Продам гуманітарну допомогу, 500 грн", "message_id": 9}
if not bot.move_ad(st, g, tp) or deleted != [9] or any(m == "forwardMessage" for m, _ in sent):
    bad.append(("General hum sale", sent, deleted))
# the evening post
posted = []
bot.channel_name = lambda: "svitlokherson"
bot.to_channel = lambda text, **k: posted.append(text)
now = datetime.datetime.now(bot.KYIV).replace(hour=19, minute=10)
bot.market_digest(st, now)
if len(posted) != 1 or "Сусіди продають, міняють і віддають" not in posted[0] or "вівсянки" not in posted[0]:
    bad.append(("digest", posted))
bot.market_digest(st, now.replace(minute=40))
if len(posted) != 1:
    bad.append("digest twice")
s2 = {"mk": [[1, int(now.timestamp()), "одне оголошення", False]]}
posted.clear()
bot.market_digest(s2, now)
if posted:
    bad.append("digest with fewer than 3 ads")
print("\n".join(map(str, bad)) or "market: all OK")
sys.exit(1 if bad else 0)
