"""Facebook mirror: silent without secrets; text → /feed, picture → /photos; refusals print only codes."""
import io, json, os, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import fb
fb.urllib.request.urlopen = lambda *a, **k: (_ for _ in ()).throw(OSError("offline"))   # no page-token lookup in tests
os.environ.pop("FB_PAGE_ID", None); os.environ.pop("FB_PAGE_TOKEN", None)
assert fb.mirror({}, "x") is False
os.environ["FB_PAGE_ID"] = "123"; os.environ["FB_PAGE_TOKEN"] = "SECRET"
seen = []
class R(io.BytesIO):
    def __enter__(self): return self
    def __exit__(self, *a): return False
def op(req, timeout=0):
    seen.append((req.full_url, req.data.decode())); return R(b'{"id":"1"}')
st = {}
assert fb.mirror(st, "Привіт", opener=op) and seen[-1][0].endswith("/123/feed") and "message=" in seen[-1][1]
assert fb.mirror(st, "Підпис", "https://x/y.jpeg", opener=op) and seen[-1][0].endswith("/123/photos") and "caption=" in seen[-1][1]
assert st["fb"]["n"] == 2
import urllib.error
def bad(req, timeout=0):
    raise urllib.error.HTTPError(req.full_url, 400, "x", {}, io.BytesIO(b'{"error":{"code":190,"type":"OAuthException","message":"token SECRET"}}'))
import contextlib
out = io.StringIO()
with contextlib.redirect_stdout(out):
    assert fb.mirror(st, "t", opener=bad) is False
assert "190" in out.getvalue() and "SECRET" not in out.getvalue()
print("ok")
