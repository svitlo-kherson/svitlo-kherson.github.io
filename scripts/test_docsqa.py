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
print("\n".join(map(str, bad)) or "docs qa: all OK")
sys.exit(1 if bad else 0)
