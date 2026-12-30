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


def upload(path, fields, data, opener=None):
    """POST a picture as bytes (multipart/form-data): no public link needed."""
    import uuid
    pid, tok = creds()
    bd = uuid.uuid4().hex
    parts = [f"--{bd}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n".encode() for k, v in {**fields, "access_token": tok}.items()]
    parts.append(f"--{bd}\r\nContent-Disposition: form-data; name=\"source\"; filename=\"svitlo.png\"\r\nContent-Type: image/png\r\n\r\n".encode() + data + b"\r\n")
    body = b"".join(parts) + f"--{bd}--\r\n".encode()
    req = urllib.request.Request(API + path, data=body, headers={"Content-Type": f"multipart/form-data; boundary={bd}"})
    try:
        with (opener or urllib.request.urlopen)(req, timeout=60) as r:
            return json.loads(r.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        return {"error": {"code": e.code, "type": ""}}


def mirror(st, text, picture=None, opener=None, png=None):
    """text: the plain text Viber got (with its site footer); picture: a public JPEG link, or png: the picture's bytes
    (Facebook only, e.g. an announcement card). True when posted."""
    pid, tok = creds()
    if not (ON and pid and tok and text):
        return False
    r = (upload(f"{pid}/photos", {"caption": text}, png, opener) if png else
         call(f"{pid}/photos", {"url": picture, "caption": text}, opener) if picture
         else call(f"{pid}/feed", {"message": text}, opener))
    if png and r.get("error"):                              # the picture failed: the text alone, nothing is lost
        r = call(f"{pid}/feed", {"message": text}, opener)
    if r.get("error"):
        e = r["error"]
        print("fb: post refused, code", e.get("code"), e.get("type"))
        f = st.setdefault("fb", {})
        f["bad"], f["err"] = f.get("bad", 0) + 1, str(e.get("code"))      # refusals in a row: watchdog.py tells the owner
        return False
    f = st.setdefault("fb", {})
    f.pop("bad", None), f.pop("err", None)
    f["n"] = f.get("n", 0) + 1
    f["t"] = int(time.time())
    if r.get("post_id") or r.get("id"):
        f["last"] = [str(r.get("post_id") or r["id"]), f["t"]]        # the owner's /undo removes this copy too
    return True


def delete(post_id, opener=None):
    """Remove one post of the Page. True when Facebook confirmed it."""
    pid, tok = creds()
    if not (pid and tok and post_id):
        return False
    req = urllib.request.Request(API + str(post_id) + "?" + urllib.parse.urlencode({"access_token": tok}), method="DELETE")
    try:
        with (opener or urllib.request.urlopen)(req, timeout=40) as r:
            return bool(json.loads(r.read().decode() or "{}").get("success"))
    except Exception as e:  # noqa: BLE001
        print("fb: delete failed", type(e).__name__, getattr(e, "code", ""))
        return False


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
