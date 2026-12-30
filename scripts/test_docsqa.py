"""«Пенсії, виплати, документи»: the most asked questions get a concrete answer, others the phone list. Run: python scripts/test_docsqa.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bot  # noqa: E402

bad, sent = [], []
bot.api = lambda m, **k: sent.append(k) or {"message_id": 1}
tp = dict(bot.topics(), closed=[])
for t, want in (("Як отримати пенсійне посвідчення онлайн?", "Дія"), ("Де оформити субсидію?", "Моя субсидія"),
                ("як стати на облік ВПО?", "Допомога для ВПО"), ("компенсація за зруйновану квартиру куди?", "єВідновлення"),
                ("де зробити паспорт?", "ЦНАП Херсон")):
    sent.clear()
    bot.docs_tip({}, {"chat": {"id": -1}, "message_id": 1, "message_thread_id": tp["docs"], "is_topic_message": True, "text": t}, tp)
    if not sent or want not in sent[0]["text"]:
        bad.append((t, sent[:1]))
# 27.12: water meter readings — the vodokanal's own ways (from its poster), only when it is about water
assert bot.METER_RX.search("Як передати показники лічильника води?") and bot.METER_RX.search("показники водолічильника")
assert not bot.METER_RX.search("передати показники лічильника світла")
_m = bot.DOCS_QA[-1][1]
assert "095 640 09 07" in _m and "@GKH_IN_UA_BOT" in _m and "water.kherson.ua/new_cabinet/" in _m
_w = bot.war_free("❗️Унаслідок російського обстрілу об’єкта критичної інфраструктури знеструмлено частину міста. Відновлення триватиме до завтра.")
_c = bot.city_text({"kind": "power", "text": "Унаслідок обстрілу знеструмлено частину міста. Пошкоджено підстанцію. Відновлення триватиме до завтра. Світла немає в Центрі."})
assert _c == "Частина міста без світла. Світла немає в Центрі.", _c                       # 30.12: no damage, no repair terms
assert "Відновлено електропостачання о 14:20." in bot.city_text({"kind": "power", "text": "Відновлено електропостачання о 14:20."})
assert "до 18:00" in bot.city_text({"kind": "water", "text": "Ремонт на мережі, води не буде до 18:00."})     # other services as before
# 30.12: «без світла» only in news about light
_f = lambda k, t: bot.city_text({"kind": k, "text": t})  # noqa: E731
assert _f("water", "Унаслідок обстрілу пошкоджено водогін. Води не буде до 18:00.") == "Води не буде до 18:00."
assert _f("heat", "Через обстріл без опалення частина будинків.") == "Є офіційне повідомлення про теплопостачання."
assert _f("transport", "Через атаку дронів змінено маршрут №9.") == "Є офіційне повідомлення про роботу транспорту."
assert _f("power", "Через обстріл частина міста знеструмлена.").startswith("Частина міста без світла.")
assert "обстріл" not in _w and "Відновлення триватиме до завтра." in _w

print("\n".join(map(str, bad)) or "docs qa: all OK")
sys.exit(1 if bad else 0)
