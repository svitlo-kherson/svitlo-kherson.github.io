#!/usr/bin/env python3
"""One-off, on the owner's request only: delete ONE recent post of the Facebook page whose text contains MATCH exactly
(e.g. a duplicate). Refuses if 0 or more than 1 post of the last 100 match. The log shows only counts, never text or ids."""
import json, os, sys, urllib.parse, urllib.request
sys.path.insert(0, os.path.dirname(__file__))
import fb

match = os.environ.get("MATCH", "").strip()
pid, tok = fb.creds()
if not (match and pid and tok):
    print("fb-del: nothing to do (no text or no key)"); sys.exit(1)
q = urllib.parse.urlencode({"fields": "id,message", "limit": 100, "access_token": tok})
with urllib.request.urlopen(fb.API + pid + "/posts?" + q, timeout=40) as r:
    posts = json.loads(r.read().decode()).get("data") or []
hits = [p for p in posts if match in (p.get("message") or "")]
print(f"fb-del: checked {len(posts)} posts, matching {len(hits)}")
if len(hits) != 1:
    print("fb-del: not deleted (must match exactly one post)"); sys.exit(1)
req = urllib.request.Request(fb.API + hits[0]["id"] + "?" + urllib.parse.urlencode({"access_token": tok}), method="DELETE")
try:
    with urllib.request.urlopen(req, timeout=40) as r:
        ok = json.loads(r.read().decode() or "{}").get("success")
except urllib.error.HTTPError as e:
    ok = False
    print(f"fb-del: refused ({e.code})")
print("fb-del: deleted" if ok else "fb-del: not deleted")
sys.exit(0 if ok else 1)
