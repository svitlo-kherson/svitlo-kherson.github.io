#!/usr/bin/env python3
"""Watchdog: checks that everything keeps updating on its own, and tells the owner in Telegram if not.

  watchdog.py check        exit 1 and add lines to site_check_problems.txt if data went stale
  watchdog.py say TEXT     send TEXT to the owner(s) listed in scripts/admins.txt (needs TELEGRAM_TOKEN)
"""
import datetime, json, os, sys, urllib.parse, urllib.request
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
KYIV = ZoneInfo("Europe/Kyiv")


def problems(now):
    out = []
    try:
        cj = json.loads((ROOT / "checked.json").read_text())
        chk = datetime.datetime.strptime(cj["checked"], "%Y-%m-%d %H:%M").replace(tzinfo=KYIV)
        if now - chk > datetime.timedelta(minutes=100):
            if cj.get("fail") and "PDF" in (cj.get("err") or ""):
                out.append(f"Новий файл графіка Херсонобленерго не вдалося розібрати (останній вдалий графік — {chk:%d.%m %H:%M}; {cj.get('err')}). "
                           "Сайт показує попередній графік — треба виправити scripts/gev_parse.py")
            elif cj.get("fail"):
                out.append(f"Херсонобленерго не віддає файл графіка з {chk:%d.%m %H:%M} ({cj.get('err') or 'помилка'}). "
                           "Сайт показує останній відомий графік. Якщо файл перейменували — він знайдеться сам, коли з’явиться на ksoe.com.ua")
            else:
                out.append(f"Графік Херсонобленерго не перевірявся з {chk:%d.%m %H:%M} — оновлення зупинилось")
    except Exception as e:  # noqa: BLE001
        out.append(f"Не прочитався checked.json ({e})")
    try:
        nd = json.loads((ROOT / "news.json").read_text()).get("date")
        if now.hour >= 2 and nd != now.date().isoformat():
            out.append(f"Новини ХМВА не оновлювались (остання дата {nd})")
    except Exception as e:  # noqa: BLE001
        out.append(f"Не прочитався news.json ({e})")
    try:
        if not json.loads((ROOT / "reports.json").read_text()).get("bot"):
            out.append("Бот у Telegram не відповідає — можливо, токен змінився (секрет TELEGRAM_TOKEN)")
    except Exception:  # noqa: BLE001
        pass
    return out


def say(text):
    tok = os.environ.get("TELEGRAM_TOKEN", "").strip()
    if not tok:
        print("no TELEGRAM_TOKEN")
        return
    try:
        ids = [x.split("#")[0].strip() for x in (ROOT / "scripts" / "admins.txt").read_text().split()]
    except Exception:  # noqa: BLE001
        ids = []
    for i in filter(str.isdigit, ids):
        data = urllib.parse.urlencode({"chat_id": i, "text": text[:4000], "disable_web_page_preview": "true"}).encode()
        for _ in range(3):
            try:
                urllib.request.urlopen(f"https://api.telegram.org/bot{tok}/sendMessage", data=data, timeout=30).read()
                break
            except Exception as e:  # noqa: BLE001
                print("say failed", e)


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "say":
        say("\n".join(sys.argv[2:]))
    elif len(sys.argv) >= 2 and sys.argv[1] == "check":
        p = problems(datetime.datetime.now(KYIV))
        if p:
            with open(ROOT / "site_check_problems.txt", "a", encoding="utf-8") as f:
                f.write("".join(f"- {x}\n" for x in p))
            print("\n".join(p))
            sys.exit(1)
        print("watchdog: усе оновлюється")
    else:
        print(__doc__)
