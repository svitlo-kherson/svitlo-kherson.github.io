"""30.12: in a rush (an outage) people waited minutes for the bot: every call opened a new connection, taps were handled strictly one by one,
long jobs left nobody to answer, and one dropped getUpdates cost 10 s. Run: python scripts/test_rush.py"""
import http.client
import http.server
import json
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bot  # noqa: E402

bad, conns, calls, plan = [], set(), [], []


class H(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def do_POST(self):
        self.rfile.read(int(self.headers["Content-Length"]))
        conns.add(self.client_address)
        calls.append(self.path.rsplit("/", 1)[1])
        code, body = plan.pop(0) if plan else (200, {"ok": True, "result": 1})
        if code == "drop":
            self.close_connection = True
            return
        b = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)
        if code == 201:                       # answered, then the server closes the idle connection without saying so
            self.close_connection = True

    def log_message(self, *a):
        pass


srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
srv.daemon_threads = True
threading.Thread(target=srv.serve_forever, daemon=True).start()
bot.http.client.HTTPSConnection = lambda host, timeout=None: http.client.HTTPConnection("127.0.0.1", srv.server_address[1], timeout=timeout)
bot.TOKEN = "t"
slept = []


class T:
    def sleep(self, s):
        slept.append(s)

    def __getattr__(self, k):
        return getattr(time, k)


bot.time = T()

for _ in range(5):
    bot.api("sendMessage", chat_id=1, text="x")
if len(conns) != 1:
    bad.append(("one connection for all calls", len(conns)))
plan[:] = [(201, {"ok": True, "result": 1})]
bot.api("sendMessage", chat_id=1, text="x")
time.sleep(0.2)
n = len(calls)
if bot.api("sendMessage", chat_id=1, text="x") != 1 or len(calls) != n + 1 or slept:
    bad.append(("a connection closed while idle is reopened at once, one message", len(calls) - n, slept))
plan[:] = [(400, {"ok": False, "description": "Bad Request: message is not modified"})]
try:
    bot.api("editMessageText", chat_id=1, text="x")
    bad.append("an error must be raised")
except RuntimeError as e:
    if "not modified" not in str(e) or "400" not in str(e):
        bad.append(("Telegram's own words are kept", str(e)))
plan[:] = [(429, {"ok": False, "description": "Too Many Requests: retry after 3", "parameters": {"retry_after": 3}})]
if bot.api("sendMessage", chat_id=1, text="x") != 1 or slept != [3]:
    bad.append(("waits as Telegram asks", slept))

# taps that came together: «loading» stops on all of them before the first one is handled; pop-ups are left to their code
log, real = [], bot.api


def api(m, **k):
    if m == "getUpdates":
        return ups
    log.append((m, k.get("callback_query_id")))
    return {"message_id": 1}


bot.api = api
tap = lambda i, d: {"update_id": i, "callback_query": {"id": str(i), "data": d, "from": {"id": i}, "message": {"chat": {"id": i, "type": "private"}}}}  # noqa: E731
ups = [tap(1, "pick"), tap(2, "pick"), tap(3, "pick"), tap(4, "st_x")]
bot.settings_tap = lambda st, cb, data: log.append(("settings", cb["id"], "_acked" in cb))
st = {"offset": 0, "reports": [], "sb": {}}
bot.serve(st, 0)
if sorted(log[:3]) != [("answerCallbackQuery", str(i)) for i in (1, 2, 3)] or [x[0] for x in log[3:]] != ["sendMessage"] * 3 + ["settings"] or log[-1][2]:
    bad.append(("taps are acknowledged first, once", log))
if st["offset"] != 5:
    bad.append(("offset", st["offset"]))

# a long job does not leave people waiting: they are answered right after it, before the next job
order, ups = [], []
bot.serve = lambda s, t: order.append("people") or bot.LOOK.update(t=time.time()) or [1]
bot.LOOK["t"] = time.time() - 10


def slow(s):
    order.append("slow")


def broken(s):
    order.append("broken")
    raise ValueError("x")


def last(s):
    order.append("last")


if bot.run_jobs({}, (slow, broken, last)) is not True or order != ["slow", "people", "broken", "last"]:
    bad.append(("people between the jobs", order))

print("\n".join(map(str, bad)) or "rush: all OK")
sys.exit(1 if bad else 0)
