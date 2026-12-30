#!/usr/bin/env python3
"""One-off: the avatars of the channel, the chat and the bot (scripts/brand.py; the owner's yes on 30.12.2026).
First the present ones are saved to OLD (the workflow keeps them as an artifact): without a saved copy nothing is replaced.
Run by hand: Actions → «🎨 Аватарки Telegram». To put an old picture back: Telegram → the channel → Edit → photo."""
import io
import json
import os
import sys
import urllib.error
import urllib.request
import uuid
from pathlib import Path

import brand

TOK = os.environ.get("TELEGRAM_TOKEN", "").strip()
OLD = Path(os.environ.get("OLD_DIR", "old_avatars"))
API = "https://api.telegram.org"


def call(m, files=None, **p):
    p = p or {"_": "1"}                                        # Telegram refuses a multipart body with no fields
    b = uuid.uuid4().hex
    body = b"".join(f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{json.dumps(v) if isinstance(v, dict) else v}\r\n'.encode() for k, v in p.items())
    for k, v in (files or {}).items():
        body += f'--{b}\r\nContent-Disposition: form-data; name="{k}"; filename="{k}.jpg"\r\nContent-Type: image/jpeg\r\n\r\n'.encode() + v + b"\r\n"
    req = urllib.request.Request(f"{API}/bot{TOK}/{m}", data=body + f"--{b}--\r\n".encode(), headers={"Content-Type": f"multipart/form-data; boundary={b}"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            res = json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        res = json.loads(e.read().decode() or "{}")
    print(m, "OK" if res.get("ok") else res)
    return res


def keep(kind, chat):
    """Save the present photo. True — it is saved or there was none."""
    r = call("getChat", chat_id=chat)
    if not r.get("ok"):
        return False
    ph = r["result"].get("photo")
    if not ph:
        print(kind, "— фото не було")
        return True
    f = call("getFile", file_id=ph["big_file_id"])
    if not f.get("ok"):
        return False
    with urllib.request.urlopen(f"{API}/file/bot{TOK}/{f['result']['file_path']}", timeout=60) as r:
        data = r.read()
    OLD.mkdir(exist_ok=True)
    (OLD / f"{kind}.jpg").write_bytes(data)
    print(kind, "— стару збережено,", len(data), "байт")
    return True


def jpg(kind):
    b = io.BytesIO()
    brand.avatar(kind).save(b, "JPEG", quality=95, subsampling=0)
    return b.getvalue()


def main():
    links = json.loads((Path(__file__).resolve().parent / "links.json").read_text(encoding="utf-8"))
    at = {k: "@" + links[k].rstrip("/").split("/")[-1] for k in ("channel", "chat")}
    me = call("getMe")["result"]["id"]
    good = []
    for kind, chat in (("channel", at["channel"]), ("chat", at["chat"]), ("bot", me)):
        saved = keep(kind, chat)
        if not saved and kind != "bot":                       # the bot may not be able to ask about itself: then its photos
            good.append(False)
            continue
        if not saved:
            r = call("getUserProfilePhotos", user_id=me, limit=1)
            ph = (r.get("result") or {}).get("photos") or []
            if not r.get("ok"):
                good.append(False)
                continue
            if ph:
                f = call("getFile", file_id=ph[0][-1]["file_id"])["result"]["file_path"]
                OLD.mkdir(exist_ok=True)
                (OLD / "bot.jpg").write_bytes(urllib.request.urlopen(f"{API}/file/bot{TOK}/{f}", timeout=60).read())
        if kind == "bot":
            r = call("setMyProfilePhoto", {"pic": jpg(kind)}, photo={"type": "static", "photo": "attach://pic"})
        else:
            r = call("setChatPhoto", {"photo": jpg(kind)}, chat_id=chat)
        good.append(bool(r.get("ok")))
        print(kind, "— нова аватарка" if good[-1] else "— НЕ поставлено")
    return all(good)


if __name__ == "__main__":
    if not TOK:
        sys.exit("Немає секрету TELEGRAM_TOKEN")
    sys.exit(0 if main() else 1)
