#!/usr/bin/env python3
"""Read-only health check of the Telegram side: bot, channel, chat, rights, descriptions. Changes nothing."""
import json, os, sys, urllib.error, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOK = os.environ.get("TELEGRAM_TOKEN", "").strip()


def call(m, **p):
    data = urllib.parse.urlencode({k: json.dumps(v) if isinstance(v, (list, dict)) else v for k, v in p.items()}).encode()
    for _ in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(f"https://api.telegram.org/bot{TOK}/{m}", data=data), timeout=30) as r:
                return json.loads(r.read().decode()).get("result")
        except urllib.error.HTTPError as e:
            return {"error": json.loads(e.read().decode() or "{}").get("description")}
        except Exception as e:  # noqa: BLE001
            err = str(e)
    return {"error": err}


def main():
    if not TOK:
        sys.exit("Немає секрету TELEGRAM_TOKEN")
    links = json.loads((ROOT / "scripts" / "links.json").read_text(encoding="utf-8"))
    me = call("getMe")
    print("БОТ:", me)
    print("webhook:", call("getWebhookInfo"))
    print("назва:", call("getMyName"), "| короткий опис:", call("getMyShortDescription"))
    print("команди:", [c["command"] for c in call("getMyCommands") or []])
    print("кнопка меню:", call("getChatMenuButton"))
    for k in ("channel", "chat"):
        ch = "@" + links[k].rstrip("/").split("/")[-1]
        c = call("getChat", chat_id=ch)
        print(f"\n== {k} {ch}")
        if isinstance(c, dict) and c.get("error"):
            print("  ПОМИЛКА:", c["error"]); continue
        print("  назва:", c.get("title"), "| форум:", c.get("is_forum"), "| учасників:", call("getChatMemberCount", chat_id=ch))
        print("  опис:", (c.get("description") or "")[:300].replace("\n", " / "))
        pm = c.get("pinned_message") or {}
        print("  закріплено:", pm.get("message_id"), (pm.get("text") or pm.get("caption") or "")[:120].replace("\n", " / "))
        print("  дозволи учасникам:", c.get("permissions"))
        m = call("getChatMember", chat_id=ch, user_id=me["id"])
        print("  права бота:", m.get("status"), {x: m.get(x) for x in ("can_delete_messages", "can_restrict_members", "can_pin_messages",
                                                                       "can_manage_topics", "can_post_messages", "can_edit_messages", "can_invite_users") if x in m})


if __name__ == "__main__":
    main()
