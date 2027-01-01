"""Regression test: how the bot reads people's words about light.  Run:  python scripts/test_bot_phrases.py
«Світла нема» in all the ways people write it (uk/ru, short, with typos) must be seen as «no light»,
questions and chatter must not. Add every phrase that the bot once missed."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import bot  # noqa: E402

OFF = ["немає світла", "нема світла", "світла нема", "світла нету", "світло зникло", "світло пропало", "вимкнули світло", "відключили світло",
       "відключили електрику", "електрики нема", "нет света", "света нет", "света нету", "свет отключили", "свет выключили", "зникло світло",
       "сидимо без світла", "знову вимкнули світло", "світло знову вимкнули", "опять отключили свет", "погасло світло", "світло згасло", "вимкнули",
       "знову нема", "у нас темно", "струму нема", "світла все ще нема", "світла досі нема", "немає електрики", "Світло ще не дали", "чому нема світла"]
ON = ["світло є", "є світло", "дали світло", "світло дали", "увімкнули світло", "світло з'явилось", "з'явилось світло", "включили свет", "свет дали",
      "світло повернулось", "ура світло", "ура! є світло", "дали вже", "вже є світло", "світло ввімкнули", "з'явилося світло", "дали!", "свет появился"]
NEITHER = ["світло моргає", "напруга низька", "світло блимає", "лампочка перегоріла", "які новини?", "Коли дадуть світло?", "чи є світло у вас?",
           "в кого є світло?", "немає хліба", "світла вам усім", "дякую за світло", "темно на вулиці", "Кулика 114", "2.3", "привіт",
           "як вимкнути телефон", "телефон вимкнули", "дали пенсію", "дали зарплату", "у нас є світло? дайте знати", "хто дав світло?",
           "нема нічого цікавого", "купила світло для кухні"]


def off(t):
    return bool(bot.NOLIGHT.search(t))


def on(t):
    return bool(bot.ONLIGHT.search(t)) and not bot.NOT_ON.search(t)


def main():
    bad = [("off", t) for t in OFF if not off(t)] + [("on", t) for t in ON if not on(t)] + [("noise", t) for t in NEITHER if off(t) or on(t)]
    import bot as _b                               # Telegram refuses longer texts: «Що вміє цей бот?» ≤ 512, the short one ≤ 120
    if len(_b.DESCRIPTION) > 512 or len(_b.SHORT_DESCRIPTION) > 120:
        bad.append(("bot description too long", f"{len(_b.DESCRIPTION)}/512, {len(_b.SHORT_DESCRIPTION)}/120"))
    if "Неофіційн" not in _b.DESCRIPTION + _b.WELCOME:
        bad.append(("unofficial", "the bot must say it is unofficial"))
    import chat_setup
    from pathlib import Path
    if len(chat_setup.CHANNEL_ABOUT) > 255:         # Telegram's limit for the description of a channel
        bad.append(("channel description too long", str(len(chat_setup.CHANNEL_ABOUT))))
    root = Path(__file__).resolve().parent.parent
    bad += [("no «Про сайт»", f.name) for f in [*root.glob("*.html"), *(root / "cherha").glob("*.html")] if "pro-sait" not in f.read_text(encoding="utf-8")]
    for kind, t in bad:
        print("✗", kind, "—", t)
    print("bot phrases:", "all OK" if not bad else f"{len(bad)} failed")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
