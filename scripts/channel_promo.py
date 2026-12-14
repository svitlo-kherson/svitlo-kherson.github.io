#!/usr/bin/env python3
"""One-off: post «we have a neighbours' chat» in the channel, pin it, add the chat link to the channel description."""
import json, os, sys, urllib.error, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOK = os.environ.get("TELEGRAM_TOKEN", "").strip()
SITE = "https://svitlo-kherson.github.io/"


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
    ch = "@" + links["channel"].rstrip("/").split("/")[-1]
    chat = links["chat"]
    text = ("💬 <b>У нас є чат сусідів!</b>\n\n"
            "💡 <b>Світло</b> — де є, де немає (вулиця + підчерга)\n"
            "🛒 <b>Продам · Куплю · Обміняю · Віддам</b> — генератори, павербанки, речі, послуги\n"
            "🤝 <b>Допомога сусідам</b> — зарядити телефон, принести воду, підвезти\n"
            "🐾 <b>Тварини</b> — загубилися / знайшлися\n"
            "💬 <b>Балачки</b> — просто поговорити\n\n"
            "Без реклами й спаму — бот прибирає. Запросіть сусідів і рідних 🙏")
    pinned = (call("getChat", chat_id=ch).get("result", {}).get("pinned_message") or {}).get("text", "")
    r = {} if "чат сусідів" in pinned else call("sendMessage", chat_id=ch, text=text, parse_mode="HTML", link_preview_options={"is_disabled": True},
             reply_markup={"inline_keyboard": [[{"text": "💬 Зайти в чат сусідів", "url": chat}],
                                               [{"text": "📅 Графік за адресою", "url": SITE}]]})
    if r.get("ok"):
        mid = r["result"]["message_id"]
        print("пост:", f"https://t.me/{ch[1:]}/{mid}")
        call("pinChatMessage", chat_id=ch, message_id=mid, disable_notification=True)
    info = call("getChat", chat_id=ch).get("result", {})
    full = ("💡 Термінові новини про світло в Херсоні: аварії, зміни графіка, повернення світла.\n\n"
            "📅 Графік за адресою: svitlo-kherson.github.io\n"
            "💬 Чат сусідів: t.me/" + chat.rstrip("/").split("/")[-1] + "\n"
            "🤖 Повідомити, що немає світла: @svitlokherson_bot")
    if (info.get("description") or "") != full:
        call("setChatDescription", chat_id=ch, description=full[:255])
    print("опис:", call("getChat", chat_id=ch).get("result", {}).get("description"))


if __name__ == "__main__":
    main()
