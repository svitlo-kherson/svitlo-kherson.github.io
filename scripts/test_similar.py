"""The bot is not certain about the street: buttons with look-alike streets, a tap answers as if that address was typed.
Latin letters and the English keyboard («Perekopska 146», «Gthtrjgcmrf 146») are read as on the site; ordinary words are left alone."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import addr  # noqa: E402
import bot  # noqa: E402

bad, sent = [], []
bot.api = lambda method, **k: (sent.append((method, k)), {"message_id": 1})[1]
bot.admins = lambda: set()
bot.forward_to_admins = lambda *a, **k: True


def say(text, st):
    sent.clear()
    bot.handle_private(st, {"chat": {"id": 5, "type": "private"}, "from": {"id": 5}, "text": text, "message_id": 1})
    return [k for m, k in sent if m == "sendMessage"]


def buttons(ms):
    return [b for k in ms for row in (k.get("reply_markup") or {}).get("inline_keyboard", []) for b in row]


def main():
    st = {"reports": [], "sb": {}}
    # a house written in two підчерги: the buttons are the answer, /miss must not call it «адреса не визначена»
    logged = []
    bot.miss_log = lambda kind, text: logged.append((kind, text))
    bot.forward_to_admins = lambda msg, st_=None, note="": bot.miss_log("адреса", msg.get("text", "")) or True
    for q in ("200 років херсона буд.7", "Ушакова 5", "Абракадабрська 5"):
        say(q, st)
    two = len({o[2] for o in addr.options("200 років херсона буд.7")}) > 1
    if two and any("200" in t for _, t in logged) or not any("Абра" in t for _, t in logged):
        bad.append(f"/miss: {logged}")
    if "ушакова" in (st.get("missn") or {}) or not st.get("missn"):
        bad.append(f"вулиця, яку знайдено, потрапила в ненайдені: {list(st.get('missn') or {})}")
    bot.forward_to_admins = lambda *a, **k: True
    st = {"reports": [], "sb": {}}
    known = addr.find("Перекопська 146")
    # Latin letters, the wrong keyboard
    for q in ("Perekopska 146", "Gthtrjgcmrf 146", "perekopskaya 146", "Kherson, Perekopska 146"):
        r = addr.find_any(addr.from_keys(q))
        if known and (r or {}).get("sub") != known["sub"]:
            bad.append(f"«{q}» → {addr.from_keys(q)} → {r}")
    if known and not any(f"<b>{known['sub']}</b>" in k["text"] and "Перекопська 146" in k["text"] for k in say("Perekopska 146", st)):
        bad.append(f"the bot on «Perekopska 146»: {[k['text'][:120] for k in say('Perekopska 146', st)]}")
    for q in ("Hello world", "Thank you", "svitla nema", "help me 5", "/start abcd", "https://t.me/abcd", "monobank", "Good morning", "2.3"):
        if addr.from_keys(q) != q:
            bad.append(f"«{q}» became «{addr.from_keys(q)}»")
    # look-alikes: buttons, and a tap works
    names = addr.similar("Шевчука", "5")
    if any(r["street"].startswith("Шевченка") for r in addr.rows()) and not addr.find_any("Шевчука 5"):
        bs = [b for b in buttons(say("Шевчука 5", st)) if b.get("callback_data", "").startswith("as:")]
        if not names or [b["callback_data"] for b in bs] != [f"as:{n} 5" for n in names]:
            bad.append(f"«Шевчука 5»: buttons {bs}, similar {names}")
        if any(len(b["callback_data"].encode()) > 64 for b in bs):
            bad.append("a button is longer than Telegram allows")
        for b in bs[:1]:
            sent.clear()
            bot.handle_callback(st, {"id": "1", "data": b["callback_data"], "from": {"id": 5}, "message": {"chat": {"id": 5, "type": "private"}, "message_id": 2}})
            if not any("підчерг" in k.get("text", "") for m, k in sent if m == "sendMessage"):
                bad.append(f"a tap on {b['callback_data']}: {sent}")
    # a real street that the file lacks was typed right: no look-alikes
    for q in ("Ігоря Шпака", "Привокзальна", "Привокзална"):
        if not addr.file_has(q) and addr.similar(q, "5"):
            bad.append(f"«{q}»: {addr.similar(q, '5')}")
    for q in ("Абракадабра", "привіт", "Купив хліба"):
        if addr.similar(q, "5"):
            bad.append(f"«{q}»: {addr.similar(q, '5')}")
    for x in bad:
        print("✗", x)
    print("similar streets, latin:", "all OK" if not bad else f"{len(bad)} problem(s)")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
