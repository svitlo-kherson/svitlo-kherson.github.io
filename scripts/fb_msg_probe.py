#!/usr/bin/env python3
"""One-off: can the Page token read Messenger conversations (pages_messaging)? Prints statuses and counts only."""
import json, sys, urllib.error, urllib.parse, urllib.request
sys.path.insert(0, __import__("os").path.dirname(__file__))
import fb

pid, tok = fb.creds()
if not (pid and tok):
    print("немає ключа"); raise SystemExit(0)
for what, path, f in (("розмови", f"{pid}/conversations", {"platform": "messenger", "fields": "updated_time,message_count", "limit": "5"}),
                      ("повідомлення", f"{pid}/conversations", {"platform": "messenger", "fields": "messages.limit(1){created_time}", "limit": "2"})):
    q = urllib.parse.urlencode({**f, "access_token": tok})
    try:
        with urllib.request.urlopen(fb.API + path + "?" + q, timeout=30) as r:
            d = json.loads(r.read().decode())
        print(what, "OK, штук:", len(d.get("data") or []))
    except urllib.error.HTTPError as e:
        err = (json.loads(e.read().decode() or "{}").get("error") or {})
        print(what, "ПОМИЛКА", err.get("code"), err.get("error_subcode"), (err.get("message") or "")[:160].replace(tok, "***"))
