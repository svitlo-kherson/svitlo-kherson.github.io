"""02.01.2027: the light went off in the whole city → the site gets the neighbours' words at once, not at the end of the cycle."""
import json, pathlib, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import bot
f = pathlib.Path(tempfile.mkdtemp()) / "reports.json"
def words(**subs):
    f.write_text(json.dumps({"subs": {k[1:].replace("_", "."): {"off": a, "on": b} for k, (a, b) in subs.items()}}))
    return bot.neigh_words(f)
assert bot.neigh_words(f) == {}                                       # no file yet
calm = words(s2_1=(0, 2), s2_2=(0, 2), s5_2=(1, 0))
assert calm == {"2.1": "on", "2.2": "on"}, calm
few = words(s2_1=(1, 2), s2_2=(2, 1), s4_2=(5, 0))                     # 13:36
assert few == {"2.2": "off", "4.2": "off"} and not bot.surge(calm, few), few
many = words(s2_1=(10, 1), s2_2=(10, 2), s4_2=(10, 0), s1_1=(5, 0))   # 13:38
assert bot.surge(calm, many)
assert not bot.surge(many, many) and not bot.surge(many, {})          # nothing new; the words only grew old
back = words(s2_1=(1, 5), s2_2=(0, 5), s4_2=(2, 5), s1_1=(5, 0))
assert bot.surge(many, back)                                          # the light is back: at once too

# wait() really stops: 13:38, the cycle has 120 s, the words of the whole city came after 51 s
class T:
    t = 1000.0
    def time(self): return T.t
    def sleep(self, s): T.t += s
    def __getattr__(self, n): return getattr(real, n)
import time as real
bot.OUT, bot.time, bot.TOKEN = f, T(), "x"
words(s2_1=(0, 2))
def serve(st, timeout):
    T.t += 17
    return [1]
def out(st, me):
    words(**({"s2_1": (0, 2)} if T.t < 1030 else {"s2_1": (10, 1), "s2_2": (10, 2), "s4_2": (10, 0)}))
bot.serve, bot.write_out, bot.load, bot.api = serve, out, lambda: {"offset": 0, "acc_t": 9e9, "lb_t": 9e9}, lambda *a, **k: {"username": "b"}
for n in ("wake_held", "set_meta", "members", "acc_bar", "keep_copies", "midnight_post", "support_post", "remind_soon", "remind_back", "chat_back_ask", "back_notify", "light_board"):
    setattr(bot, n, lambda *a, **k: None)
bot.run_jobs, bot.adminids.seal, bot.admin_panel.run = lambda *a: False, lambda *a: None, lambda *a: None
bot.wait(120)
assert 1050 < T.t < 1070, T.t
words(s2_1=(10, 1), s2_2=(10, 2), s4_2=(10, 0)); T.t = 2000.0          # already on the site: the cycle runs to its end
bot.wait(120)
assert T.t >= 2118, T.t
f.write_text(json.dumps({"subs": {}})); T.t = 3000.0                   # the red bar appears: at once too
bot.write_out = lambda st, me: f.write_text(json.dumps({"subs": {}, **({"acc": {"why": "official"}} if T.t > 3010 else {})}))
bot.wait(120)
assert 3050 < T.t < 3070, T.t
print("ok")
