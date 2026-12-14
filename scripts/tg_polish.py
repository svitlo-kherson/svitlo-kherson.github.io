#!/usr/bin/env python3
"""One-off: a clear name and description for the neighbours' chat (needs the «change info» right for the bot)."""
import json, os, sys, urllib.error, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOK = os.environ.get("TELEGRAM_TOKEN", "").strip()
TITLE = "Світло Херсон 💬 Чат сусідів"
DESC = ("💬 Чат сусідів Херсона: де є і немає світла, продам · куплю · обміняю, майстри, оренда, попутки, допомога.\n"
        "📅 Графік за адресою: svitlo-kherson.github.io\n📣 Новини: @svitlokherson\nБез реклами — бот прибирає спам.")


def call(m, **p):
    data = urllib.parse.urlencode(p).encode()
    try:
        with urllib.request.urlopen(urllib.request.Request(f"https://api.telegram.org/bot{TOK}/{m}", data=data), timeout=30) as r:
            res = json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        res = json.loads(e.read().decode() or "{}")
    print(m, "OK" if res.get("ok") else res.get("description"))
    return res


if __name__ == "__main__":
    if not TOK:
        sys.exit("Немає секрету TELEGRAM_TOKEN")
    assert len(DESC) <= 255, len(DESC)
    chat = "@" + json.loads((ROOT / "scripts" / "links.json").read_text())["chat"].rstrip("/").split("/")[-1]
    call("setChatTitle", chat_id=chat, title=TITLE)
    call("setChatDescription", chat_id=chat, description=DESC)
