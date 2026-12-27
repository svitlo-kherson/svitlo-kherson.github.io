#!/usr/bin/env python3
"""Facebook: announcements as a picture (bytes upload), the wide picture for the day cards, text fallback."""
import io, json, os, sys, datetime
sys.path.insert(0, ".")
os.environ["FB_PAGE_ID"], os.environ["FB_PAGE_TOKEN"] = "123", "tok"
import fb, card
fb._PAGE["tok"] = "tok"                     # no real call for the page token
calls = []


class R:
    def __init__(self, d): self.d = d
    def read(self): return json.dumps(self.d).encode()
    def __enter__(self): return self
    def __exit__(self, *a): return False


def opener(req, timeout=0):
    calls.append((req.full_url, req.headers.get("Content-type", ""), req.data[:300]))
    return R({"id": "1"})


png = card.render_announce([{"subs": ["2.1", "2.2", "5.1"], "from": "12:00", "to": "15:00"}], datetime.date(2026, 12, 27), "11:15")
assert png[:4] == b"\x89PNG"
st = {}
assert fb.mirror(st, "📢 ХМВА оголосила", png=png, opener=opener)
u, ct, body = calls[-1]
assert u.endswith("123/photos") and ct.startswith("multipart/form-data") and b'name="caption"' in body, (u, ct)
assert st["fb"]["n"] == 1
# the picture refused → the text alone
calls.clear()
def op2(req, timeout=0):
    calls.append(req.full_url)
    if "photos" in req.full_url:
        import urllib.error
        raise urllib.error.HTTPError(req.full_url, 400, "x", {}, io.BytesIO(b"{}"))
    return R({"id": "2"})
assert fb.mirror(st, "текст", png=png, opener=op2) and calls[-1].endswith("123/feed"), calls
# viber passes the Facebook picture on
import viber
got = []
viber.token = lambda: "t"; viber.ON = True
viber.sender = lambda *a, **k: "S"
viber.call = lambda *a, **k: {"status": 0}
fb.mirror = lambda st, text, picture=None, opener=None, png=None: got.append((picture, png is not None)) or True
assert viber.post_picture({}, "https://x/a.jpeg", "т", fb_url="https://x/a-fb.jpeg") and got[-1] == ("https://x/a-fb.jpeg", False)
assert viber.post({}, "т", fb_png=png) and got[-1] == (None, True)
print("ok")
