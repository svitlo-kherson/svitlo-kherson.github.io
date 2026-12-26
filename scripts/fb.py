#!/usr/bin/env python3
"""Facebook Page «Світло Херсон»: the same posts as the Viber channel (viber.post / viber.post_picture call mirror()).
Official Graph API, free: secrets FB_PAGE_ID and FB_PAGE_TOKEN (a Page token that never expires). Posts go out as the Page,
never as a person. Quiet no-op without the secrets. Prints only statuses, never the token or any account data."""
import json, os, time, urllib.error, urllib.parse, urllib.request

ON = True
API = "https://graph.facebook.com/v22.0/"


_PAGE = {}


def creds():
    """(page id, a token that acts as the Page). FB_PAGE_TOKEN may also be the owner's long-lived user token: then the Page's
    own token is asked for once (GET /{page}?fields=access_token) and kept in memory, never printed or saved."""
    pid, tok = os.environ.get("FB_PAGE_ID", "").strip(), os.environ.get("FB_PAGE_TOKEN", "").strip()
    if not (pid and tok):
        return pid, tok
    if tok not in _PAGE:
        _PAGE[tok] = tok
        try:
            q = urllib.parse.urlencode({"fields": "access_token", "access_token": tok})
            with urllib.request.urlopen(API + pid + "?" + q, timeout=30) as r:
                pt = json.loads(r.read().decode()).get("access_token")
            if pt:
                _PAGE[tok] = pt
        except Exception:  # noqa: BLE001
            pass
    return pid, _PAGE[tok]


def call(path, params, opener=None):
    pid, tok = creds()
    data = urllib.parse.urlencode({**params, "access_token": tok}).encode()
    req = urllib.request.Request(API + path, data=data)
    try:
        with (opener or urllib.request.urlopen)(req, timeout=40) as r:
            return json.loads(r.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        try:
            err = json.loads(e.read().decode() or "{}").get("error") or {}
        except Exception:  # noqa: BLE001
            err = {}
        return {"error": {"code": err.get("code", e.code), "type": err.get("type", "")}}


def mirror(st, text, picture=None, opener=None):
    """text: the plain text Viber got (with its site footer); picture: a public JPEG link. True when posted."""
    pid, tok = creds()
    if not (ON and pid and tok and text):
        return False
    r = (call(f"{pid}/photos", {"url": picture, "caption": text}, opener) if picture
         else call(f"{pid}/feed", {"message": text}, opener))
    if r.get("error"):
        e = r["error"]
        print("fb: post refused, code", e.get("code"), e.get("type"))
        return False
    f = st.setdefault("fb", {})
    f["n"] = f.get("n", 0) + 1
    f["t"] = int(time.time())
    return True


if __name__ == "__main__":          # Actions → «Facebook: перевірка» — checks the token without posting
    pid, tok = creds()
    if not (pid and tok):
        raise SystemExit("немає FB_PAGE_ID або FB_PAGE_TOKEN")
    q = urllib.parse.urlencode({"input_token": tok, "access_token": tok})
    try:
        with urllib.request.urlopen(API + "debug_token?" + q, timeout=30) as r:
            d = json.loads(r.read().decode()).get("data") or {}
    except urllib.error.HTTPError as e:
        raise SystemExit(f"токен не прийнято: HTTP {e.code}")
    scopes = set(d.get("scopes") or [])
    try:      # whose token it is: /me answers as the Page for a Page token (print only whether it matches, no names)
        with urllib.request.urlopen(API + "me?" + urllib.parse.urlencode({"fields": "id", "access_token": tok}), timeout=30) as r:
            me = str(json.loads(r.read().decode()).get("id", ""))
    except urllib.error.HTTPError:
        me = ""
    print("token acts as the page:", me == pid)
    print("valid:", d.get("is_valid"), "| type:", d.get("type"), "| expires:", "never" if not d.get("expires_at") else "in %d days" % ((d["expires_at"] - time.time()) // 86400))
    print("can post:", "pages_manage_posts" in scopes, "| page id matches:", str(d.get("profile_id", "")) == pid)
    if not (d.get("is_valid") and me == pid and "pages_manage_posts" in scopes):
        raise SystemExit("потрібен токен СТОРІНКИ з дозволом pages_manage_posts")
