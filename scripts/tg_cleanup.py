#!/usr/bin/env python3
"""One-off clean-up before people come: removes test posts in the channel (keeps the pinned «чат сусідів» post)
and test messages in the chat (keeps the topics and their pinned rules)."""
import json, os, sys, urllib.error, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOK = os.environ.get("TELEGRAM_TOKEN", "").strip()


def call(m, **p):
    data = urllib.parse.urlencode({k: json.dumps(v, ensure_ascii=False) if isinstance(v, (list, dict)) else v
                                   for k, v in p.items()}).encode()
    try:
        with urllib.request.urlopen(urllib.request.Request(f"https://api.telegram.org/bot{TOK}/{m}", data=data), timeout=30) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        try:
            return json.loads(e.read().decode() or "{}")
        except Exception:  # noqa: BLE001
            return {"ok": False, "description": str(e)}
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "description": str(e)}


def last_id(chat):
    """The newest message id: post a silent dot and remove it at once."""
    r = call("sendMessage", chat_id=chat, text="·", disable_notification=True)
    if not r.get("ok"):
        print("  не вдалося дізнатися останній номер:", r.get("description"))
        return 0
    mid = r["result"]["message_id"]
    call("deleteMessage", chat_id=chat, message_id=mid)
    return mid


def wipe(chat, ids, keep):
    gone = 0
    for i in ids:
        if i in keep:
            continue
        if call("deleteMessage", chat_id=chat, message_id=i).get("ok"):
            gone += 1
    return gone


def main():
    if not TOK:
        sys.exit("Немає секрету TELEGRAM_TOKEN")
    links = json.loads((ROOT / "scripts" / "links.json").read_text(encoding="utf-8"))
    topics = json.loads((ROOT / "scripts" / "topics.json").read_text(encoding="utf-8"))
    ch = "@" + links["channel"].rstrip("/").split("/")[-1]
    chat = "@" + links["chat"].rstrip("/").split("/")[-1]

    pin = (call("getChat", chat_id=ch).get("result", {}).get("pinned_message") or {}).get("message_id")
    top = last_id(ch)
    print(f"Канал {ch}: останній номер {top}, закріплений пост {pin} — залишаємо")
    print("  прибрано:", wipe(ch, range(1, top), {pin}))

    tids = [v for v in topics.values() if isinstance(v, int)]
    first, end = min(tids), max(tids) + 1                 # rules of «Загальне» … rule of the last topic
    keep = set(range(first, end + 1))
    top = last_id(chat)
    print(f"Чат {chat}: останній номер {top}, теми й правила {first}–{end} — залишаємо")
    print("  прибрано:", wipe(chat, range(1, top), keep))


if __name__ == "__main__":
    main()
