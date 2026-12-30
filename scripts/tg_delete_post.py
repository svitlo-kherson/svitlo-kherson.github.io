#!/usr/bin/env python3
"""One-off: delete channel post(s) and their copies in the chat «Новини» topic.

  POSTS="12 14" python3 scripts/tg_delete_post.py
The chat copies the bot remembers (bot.json → cfw) are deleted by their numbers. A copy it does not remember is found by forwarding recent chat messages silently to the owner and reading where they came from
(each such copy is removed right away)."""
import json, os, sys, urllib.error, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOK = os.environ.get("TELEGRAM_TOKEN", "").strip()


def call(m, **p):
    data = urllib.parse.urlencode({k: json.dumps(v) if isinstance(v, (dict, list)) else v for k, v in p.items()}).encode()
    try:
        with urllib.request.urlopen(urllib.request.Request(f"https://api.telegram.org/bot{TOK}/{m}", data=data), timeout=30) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        return json.loads(e.read().decode() or "{}")
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "description": str(e)}


def main():
    want = {int(x) for x in os.environ.get("POSTS", "").split() if x.isdigit()}
    if not TOK or not want:
        sys.exit("Потрібні TELEGRAM_TOKEN і POSTS")
    links = json.loads((ROOT / "scripts" / "links.json").read_text())
    ch = links["channel"].rstrip("/").split("/")[-1]
    chat = "@" + links["chat"].rstrip("/").split("/")[-1]
    admin = next(int(x.split("#")[0]) for x in (ROOT / "scripts" / "admins.txt").read_text().split() if x.split("#")[0].isdigit())
    for m in sorted(want):
        r = call("deleteMessage", chat_id="@" + ch, message_id=m)
        print(f"канал #{m}:", "видалено" if r.get("ok") else r.get("description"))
    try:
        known = [x for x in json.loads((ROOT / "bot.json").read_text(encoding="utf-8")).get("cfw", []) if x[0] in want and x[2]]
    except Exception:  # noqa: BLE001
        known = []
    for m, c, mid in known:
        r = call("deleteMessage", chat_id=c, message_id=mid)
        print(f"чат #{mid} (копія поста #{m}):", "видалено" if r.get("ok") else r.get("description"))
        want.discard(m)
    if not want:
        return
    top = call("sendMessage", chat_id=chat, text="·", disable_notification=True)
    last = top.get("result", {}).get("message_id", 0)
    if last:
        call("deleteMessage", chat_id=chat, message_id=last)
    found = 0
    for i in range(last - 1, max(0, last - 120), -1):
        f = call("forwardMessage", chat_id=admin, from_chat_id=chat, message_id=i, disable_notification=True)
        if not f.get("ok"):
            continue
        msg = f["result"]
        call("deleteMessage", chat_id=admin, message_id=msg["message_id"])
        o = msg.get("forward_origin") or {}
        if o.get("type") == "channel" and (o.get("chat") or {}).get("username", "").lower() == ch.lower() and o.get("message_id") in want:
            r = call("deleteMessage", chat_id=chat, message_id=i)
            print(f"чат #{i} (копія поста #{o['message_id']}):", "видалено" if r.get("ok") else r.get("description"))
            found += 1
            if found == len(want):
                break


if __name__ == "__main__":
    main()
