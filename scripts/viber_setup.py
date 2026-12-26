"""One-time Viber channel setup (run by .github/workflows/viber-setup.yml).
The Channels Post API needs a webhook that answers 200 before the first post. GitHub Pages cannot answer a POST, so for a minute
this run serves «200 OK» locally, opens a free Cloudflare quick tunnel (https://….trycloudflare.com, no account), registers it with
set_webhook and closes it. Prints only statuses and counts — never the token, names or ids."""
import http.server, os, re, subprocess, sys, threading, time
sys.path.insert(0, os.path.dirname(__file__))
import viber

tok = viber.token()
if not tok:
    sys.exit("VIBER_TOKEN is not set (GitHub → Settings → Secrets and variables → Actions)")

a = viber.call("get_account_info", {})
roles = [m.get("role") for m in a.get("members") or []]
print(f"account: status {a.get('status')} · members {len(roles)} · super admins {roles.count('superadmin')} · subscribers {a.get('subscribers_count', '?')}")
if a.get("status") != 0:
    sys.exit("the token was not accepted — copy it again from the channel's «Developer Tools»")


class OK(http.server.BaseHTTPRequestHandler):
    def _ok(self):
        n = int(self.headers.get("Content-Length") or 0)
        if n:
            self.rfile.read(n)
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"ok")
    do_POST = do_GET = _ok
    def log_message(self, *a):
        pass


srv = http.server.HTTPServer(("127.0.0.1", 8787), OK)
threading.Thread(target=srv.serve_forever, daemon=True).start()
cf = subprocess.Popen(["./cloudflared", "tunnel", "--no-autoupdate", "--url", "http://127.0.0.1:8787"], stderr=subprocess.PIPE, text=True)
url, t0 = None, time.time()
while time.time() - t0 < 60 and not url:
    line = cf.stderr.readline()
    m = re.search(r"https://[a-z0-9-]+\.trycloudflare\.com", line or "")
    if m:
        url = m.group(0)
if not url:
    cf.kill()
    sys.exit("the tunnel did not start")
print("tunnel: up")
ok = False
for _ in range(8):                      # the new name needs a few seconds to resolve everywhere
    time.sleep(5)
    try:
        r = viber.call("set_webhook", {"url": url + "/viber"})
    except Exception as e:  # noqa: BLE001
        print("set_webhook: error", type(e).__name__)
        continue
    print("set_webhook: status", r.get("status"), r.get("status_message", ""))
    if r.get("status") == 0:
        ok = True
        break
cf.kill()
srv.shutdown()
sys.exit(0 if ok else "set_webhook failed")
