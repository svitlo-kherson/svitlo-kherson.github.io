#!/usr/bin/env python3
"""Manual one-off silent post in the Telegram channel (Actions → «📣 Разовий пост у Telegram-канал»). Only on the owner's
request. TEXT is Telegram HTML. Prints only statuses."""
import json, os, sys, urllib.error, urllib.parse, urllib.request
from pathlib import Path

tok, text = os.environ.get("TELEGRAM_TOKEN", "").strip(), os.environ.get("TEXT", "").strip()
if not tok or not text:
    sys.exit("немає TELEGRAM_TOKEN або тексту")
links = json.loads((Path(__file__).resolve().parent / "links.json").read_text(encoding="utf-8"))
chat = "@" + links["channel"].rstrip("/").split("/")[-1]
data = urllib.parse.urlencode({"chat_id": chat, "text": text, "parse_mode": "HTML", "disable_notification": "true",
                               "link_preview_options": json.dumps({"is_disabled": True})}).encode()
try:
    with urllib.request.urlopen(urllib.request.Request(f"https://api.telegram.org/bot{tok}/sendMessage", data=data), timeout=30) as r:
        res = json.loads(r.read().decode())
except urllib.error.HTTPError as e:
    res = json.loads(e.read().decode() or "{}")
print("telegram:", "OK" if res.get("ok") else res.get("description"))
sys.exit(0 if res.get("ok") else 1)
