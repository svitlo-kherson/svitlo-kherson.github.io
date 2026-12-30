#!/usr/bin/env python3
"""Manual, read-only: the public posts of the Facebook Page and whether comments are open, to look them over for wartime safety.
Prints the Page's own public posts and only COUNTS of comments and visitors' posts: never people's words, names or the token."""
import json, os, sys, urllib.error, urllib.parse, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fb  # noqa: E402

pid, tok = fb.creds()
if not (pid and tok):
    sys.exit("немає ключа")


def get(path, **p):
    try:
        with urllib.request.urlopen(fb.API + path + "?" + urllib.parse.urlencode({**p, "access_token": tok}), timeout=40) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        err = json.loads(e.read().decode() or "{}").get("error") or {}
        print("refused:", path.replace(pid, "PAGE").split("/")[-1], sorted(p), err.get("code"), (err.get("message") or "")[:200].replace(tok, "***"))
        return {}


posts, after = [], None
while True:
    d = get(f"{pid}/posts", fields="id,created_time,message,is_published", limit=50, **({"after": after} if after else {}))
    posts += d.get("data") or []
    after = ((d.get("paging") or {}).get("cursors") or {}).get("after")
    if not (d.get("paging") or {}).get("next") or not after or len(posts) >= 1000:
        break
print("POSTS", len(posts))
for p in posts:
    if p.get("is_published") is False:
        continue
    print("=====", p["created_time"], p["id"].split("_")[-1])
    print(p.get("message") or "(no text)")
print("COMMENTS")
for p in posts:
    d = get(p["id"], fields="comments.limit(0).summary(total_count,can_comment)")
    print(p["id"].split("_")[-1], (d.get("comments") or {}).get("summary"))
    if not d:
        break
d = get(f"{pid}/visitor_posts", fields="created_time", limit=50)
print("VISITOR POSTS", len(d["data"]) if "data" in d else "unknown")
