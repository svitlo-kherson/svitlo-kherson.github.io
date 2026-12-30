"""Regression test: the bot learns spellings from people and fixes typos of existing streets by itself.  Run:  python scripts/test_learn.py"""
import datetime
import pathlib
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import addr  # noqa: E402
import bot  # noqa: E402

bad = []
DAY = (datetime.datetime.now(bot.KYIV).date() - datetime.timedelta(days=2)).isoformat()      # misses are kept for 14 days: a fixed date would fail later


def check(name, cond):
    if not cond:
        bad.append(name)


def main():
    tmp = pathlib.Path(tempfile.mkdtemp())
    bot.LEARNED = addr.LEARNED = tmp / "learned.json"
    bot.MISSES = tmp / "misses.json"
    sent = []
    bot.api = lambda m, **p: (sent.append((m, p)) or {"message_id": len(sent)})
    st = {"reports": [], "users": {}}

    def say(t, uid):
        bot.handle_private(st, {"text": t, "from": {"id": uid, "first_name": "T"}, "chat": {"id": uid, "type": "private"}, "message_id": 9})

    # 1) «Перекопщина 146» is not found (the ordinary typo search cannot fix it); right after, the same person writes «Перекопська 146».
    #    One person is not enough…
    check("nothing is found for the made-up spelling", addr.find_any("Перекопщина 146") is None)
    say("Перекопщина 146", 5001)
    say("Перекопська 146", 5001)
    check("one person does not make a rule", not addr.learned())
    # …two different people are
    say("Перекопщина 150", 5002)
    say("Перекопська 150", 5002)
    check("two people make a rule", addr.learned().get("перекопщина") == "Перекопська")
    r = addr.find_any("Перекопщина 146")
    check("the learned spelling is found", bool(r) and r["street"] == "Перекопська" and r.get("learned"))
    # 2) two unrelated streets are NOT a lesson
    for uid, wrong, right in ((5003, "Дубова 3", "Перекопська 146"), (5004, "Дубова 4", "Перекопська 146")):
        say(wrong, uid)
        say(right, uid)
    check("unrelated streets are not learned", "дубова" not in addr.learned())
    # 3) the 3-hourly triage: a typo of a street that exists (two people) is fixed by itself, a street that does not exist is left for the owner
    st["missn"] = {"перекопьскка": {"u": ["a", "b"], "d": DAY, "nk": "перекопскка"},
                   "абракадабрська": {"u": ["a", "b"], "d": DAY, "nk": "абракадабрска"}}
    bot.triage_misses(st)
    check("the typo is learned", addr.learned().get("перекопскка") == "Перекопська")
    check("the unknown street is not learned", "абракадабрска" not in addr.learned())
    check("the owner is told what the bot could not fix", any("абракадабрська" in (p.get("text") or "") for m, p in sent if m == "sendMessage"))
    out = bot.misses_out(st)
    check("misses.json says what happened", {x["q"]: x["status"] for x in out["streets"]}.get("перекопьскка") == "learned")
    # 4) an old (renamed) name does not look like the new one: it is learned only from RENAME_MIN different people, all going to one street
    owner = next(iter(bot.admins()), None)
    check("the owner's id is known (scripts/admins.txt)", owner is not None)
    for i, uid in enumerate((5101, 5102)):
        say(f"Гнилоплюйська {5 + i}", uid)
        say(f"Перекопська {146 + 4 * i}", uid)
    check("two people do not teach a rename", "гнилоплюиська" not in addr.learned() and "гнилоплюйська" not in addr.learned())
    sent.clear()
    say("Гнилоплюйська 7", 5103)
    say("Перекопська 146", 5103)
    lk = [k for k, v in addr.learned().items() if k.startswith("гнилоплю")]
    check("three people teach a rename", len(lk) == 1 and addr.learned()[lk[0]] == "Перекопська")
    r = addr.find_any("Гнилоплюйська 146")
    check("the old name is found as the new one", bool(r) and r["sub"] == (addr.find_any("Перекопська 146") or {}).get("sub"))
    undo = [b["callback_data"] for m, p in sent if m == "sendMessage" and p.get("chat_id") == owner
            for row in (p.get("reply_markup") or {}).get("inline_keyboard", []) for b in row if b.get("callback_data", "").startswith("lx:")]
    check("the owner is told, with an undo button", len(undo) == 1)
    if undo and owner:
        bot.handle_callback(st, {"id": "1", "data": undo[0], "from": {"id": 777}, "message": {"chat": {"id": 777}}})
        check("a stranger's press changes nothing", bool(lk) and lk[0] in addr.learned())
        bot.handle_callback(st, {"id": "2", "data": undo[0], "from": {"id": owner}, "message": {"chat": {"id": owner}}})
        check("the owner's undo removes the rule", not [k for k in addr.learned() if k.startswith("гнилоплю")])
        say("Гнилоплюйська 8", 5104)
        say("Перекопська 150", 5104)
        check("an undone rename is not learned again", not [k for k in addr.learned() if k.startswith("гнилоплю")])
    # 5) a lane (провулок) missing from the file is never tied to a street, however many people
    for uid in (5201, 5202, 5203, 5204):
        say(f"провулок Абракадабрський {uid % 10 + 1}", uid)
        say("Перекопська 146", uid)
    check("a lane is not learned as a street", not [k for k in addr.learned() if k.startswith("абракадабр")])
    for uid in (5301, 5302, 5303, 5304):          # …nor when it is written without the word «провулок» («Шмуцбергський 3»)
        say(f"Шмуцбергський {uid % 10 + 1}", uid)
        say("Перекопська 146", uid)
    check("a masculine (lane) name is not learned as a street", not [k for k in addr.learned() if k.startswith("шмуцберг")])
    # 6) the owner's buttons under the 3-hourly note: «this is street X»
    sent.clear()
    st["tri_s"] = ""
    st["missn"]["шмуцбергська"] = {"u": ["a", "b"], "d": DAY, "nk": "шмуцбергска"}
    st.setdefault("ren", {})["шмуцбергска"] = {"Перекопська": ["x"], "_d": DAY}
    bot.triage_misses(st)
    la = [b["callback_data"] for m, p in sent if m == "sendMessage" and p.get("chat_id") == owner
          for row in (p.get("reply_markup") or {}).get("inline_keyboard", []) for b in row if b.get("callback_data", "").startswith("la:")
          and "шмуцберг" in b["text"]]
    check("the note offers what people wrote next as a button", bool(la))
    if la and owner:
        bot.handle_callback(st, {"id": "3", "data": la[0], "from": {"id": owner}, "message": {"chat": {"id": owner}}})
        check("the owner's button makes the rule", addr.learned().get("шмуцбергска") == "Перекопська")
        check("misses.json shows the owner's answer", st["missn"]["шмуцбергська"].get("s") == "learned (owner)")
    bot.handle_callback(st, {"id": "4", "data": "lx:99999", "from": {"id": owner or 1}, "message": {"chat": {"id": 1}}})   # a stale button: no crash
    for b in bad:
        print("✗", b)
    print("learning:", "all OK" if not bad else f"{len(bad)} failed")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
