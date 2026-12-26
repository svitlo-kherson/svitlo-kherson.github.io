#!/usr/bin/env python3
"""One-off (approved by the owner 26.12.2026): «Світло Херсон тепер і у Viber» — silently in the channel and once in the neighbours' chat.
Prints only statuses."""
import json, os, sys, urllib.error, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOK = os.environ.get("TELEGRAM_TOKEN", "").strip()


def call(m, **p):
    data = urllib.parse.urlencode({k: json.dumps(v, ensure_ascii=False) if isinstance(v, (list, dict)) else v
                                   for k, v in p.items()}).encode()
    try:
        with urllib.request.urlopen(urllib.request.Request(f"https://api.telegram.org/bot{TOK}/{m}", data=data), timeout=30) as r:
            res = json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        res = json.loads(e.read().decode() or "{}")
    print(m, "OK" if res.get("ok") else res.get("description"))
    return res


def main():
    if not TOK:
        sys.exit("Немає секрету TELEGRAM_TOKEN")
    links = json.loads((ROOT / "scripts" / "links.json").read_text(encoding="utf-8"))
    vb = links["viber"]
    text = ("🟣 <b>Світло Херсон тепер і у Viber</b>\n\n"
            "Там те саме: оголошення ХМВА, нагадування за 30 хвилин до відключення й увімкнення, графік на завтра картинкою.\n\n"
            f"👉 <a href=\"{vb}\">Підписатися у Viber</a>\n\n"
            "Перешліть батькам, бабусям і сусідам, у кого Viber 💛")
    kb = {"inline_keyboard": [[{"text": "📳 Підписатися у Viber", "url": vb}]]}
    for chat in ("@" + links["channel"].rstrip("/").split("/")[-1], "@" + links["chat"].rstrip("/").split("/")[-1]):
        call("sendMessage", chat_id=chat, text=text, parse_mode="HTML", disable_notification=True,
             link_preview_options={"is_disabled": True}, reply_markup=kb)


if __name__ == "__main__":
    main()
