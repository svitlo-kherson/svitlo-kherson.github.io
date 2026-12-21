#!/usr/bin/env python3
"""Сторож головного циклу (workflow guard.yml, кожні 10 хв). Без людей і без Claude.

Головний цикл gpv-update.yml комітить щось кожні 2–15 хв («Повідомлення людей», «Перевірено …»). Якщо від бота
нічого не було понад STALE хв:
  • запуску циклу немає (обірвався ланцюжок) — запускає gpv-update.yml заново;
  • запуск є, але мовчить понад STUCK хв (завис) — зупиняє його й запускає заново.
Власнику пише лише тоді, коли сам не впорався (цикл мовчить понад GIVEUP хв) — і не частіше, ніж раз на 3 год
(повідомлення про довгу зупинку надсилає й site-check → watchdog.py).

  guard.py              перевірити й виправити (потрібні GH_TOKEN, GITHUB_REPOSITORY; git-історія з комітами бота)
  guard.py --dry        лише сказати, що зробив би
"""
import calendar, json, os, subprocess, sys, time

STALE, STUCK, GIVEUP = 30, 45, 90          # хвилини
BOT = "gpv-bot"
WF = "gpv-update.yml"


def gh(*a):
    return subprocess.run(["gh", "api", *a], capture_output=True, text=True, check=True).stdout


def last_bot_commit():
    """Unix time of the newest commit of the bot on origin/main (any kind: messages, checks, schedule)."""
    for depth in ("--depth=50", "--depth=400"):     # a shallow checkout (site-check.yml) may hold no commit of the bot: fetch more
        subprocess.run(["git", "fetch", "-q", depth, "origin", "main"], check=False)
        out = subprocess.run(["git", "log", "-1", f"--author={BOT}", "--format=%ct", "origin/main"], capture_output=True, text=True).stdout.strip()
        if out.isdigit():
            return int(out)
    return 0


def runs(repo):
    js = json.loads(gh(f"repos/{repo}/actions/workflows/{WF}/runs?per_page=20"))
    return [r for r in js.get("workflow_runs", []) if r.get("status") in ("in_progress", "queued", "pending", "waiting", "requested")]


def ts(iso):
    return calendar.timegm(time.strptime(iso, "%Y-%m-%dT%H:%M:%SZ"))


def decide(age_min, active, now):
    """→ ('ok' | 'start' | 'restart' | 'wait', run to cancel or None). Pure: tested in test_guard.py."""
    if not active:
        return "start", None                     # the loop always runs (each run queues the next): none at all → the chain broke
    if age_min <= STALE:
        return "ok", None
    running = [r for r in active if r.get("status") == "in_progress"]
    if not running:
        if active and age_min <= STUCK:
            return "wait", None                  # a run is queued and should start by itself
        return "start", None                     # the chain broke (or a queued run never starts): start one
    r = min(running, key=lambda x: x.get("run_started_at") or x.get("created_at") or "")
    started = ts(r.get("run_started_at") or r["created_at"])
    if age_min > STUCK and (now - started) / 60 > STUCK:
        return "restart", r                      # it runs, but says nothing for too long: stuck
    return "wait", None


def main():
    dry = "--dry" in sys.argv
    repo = os.environ.get("GITHUB_REPOSITORY", "svitlo-kherson/svitlo-kherson.github.io")
    now = time.time()
    last = last_bot_commit()
    if not last:
        print("guard: не знайшов жодного коміту бота в історії — нічого не роблю")
        return
    age = (now - last) / 60
    active = runs(repo)
    what, r = decide(age, active, now)
    print(f"guard: останній коміт бота {age:.0f} хв тому; активних запусків {len(active)} → {what}")
    if dry or what in ("ok", "wait"):
        pass
    else:
        if what == "restart" and r:
            gh("-X", "POST", f"repos/{repo}/actions/runs/{r['id']}/cancel")
            time.sleep(20)
        gh("-X", "POST", f"repos/{repo}/actions/workflows/{WF}/dispatches", "-f", "ref=main")
        print("guard: запустив цикл заново")
    if age > GIVEUP and not dry and int(now // 60) % 180 < 10:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import watchdog
        watchdog.say(f"⚠️ Світло Херсон: бот і графік мовчать уже {age / 60:.1f} год. Сторож перезапускав цикл, але не допомогло. "
                     f"Дивіться Actions: https://github.com/{repo}/actions/workflows/{WF}")


if __name__ == "__main__":
    main()
