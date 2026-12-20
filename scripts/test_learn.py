"""Regression test: the bot learns spellings from people and fixes typos of existing streets by itself.  Run:  python scripts/test_learn.py"""
import json
import pathlib
import sys
import tempfile
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import addr  # noqa: E402
import bot  # noqa: E402

bad = []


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
    st["missn"] = {"перекопьскка": {"u": ["a", "b"], "d": "2026-12-20", "nk": "перекопскка"},
                   "абракадабрська": {"u": ["a", "b"], "d": "2026-12-20", "nk": "абракадабрска"}}
    bot.triage_misses(st)
    check("the typo is learned", addr.learned().get("перекопскка") == "Перекопська")
    check("the unknown street is not learned", "абракадабрска" not in addr.learned())
    check("the owner is told what the bot could not fix", any("абракадабрська" in (p.get("text") or "") for m, p in sent if m == "sendMessage"))
    out = bot.misses_out(st)
    check("misses.json says what happened", {x["q"]: x["status"] for x in out["streets"]}.get("перекопьскка") == "learned")
    for b in bad:
        print("✗", b)
    print("learning:", "all OK" if not bad else f"{len(bad)} failed")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
