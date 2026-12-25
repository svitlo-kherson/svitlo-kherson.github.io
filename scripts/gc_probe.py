"""Diagnostics for GoatCounter reads (run by hand: gc-probe.yml). Prints only status, counts and the SHAPE of answers — no data."""
import datetime, json, os, time, urllib.error, urllib.parse, urllib.request
tok = os.environ.get("GOATCOUNTER_TOKEN", "").strip()
B = "https://svitlo-kherson.goatcounter.com/api/v0/"
def get(path, q):
    t = time.time()
    try:
        with urllib.request.urlopen(urllib.request.Request(B + path + "?" + urllib.parse.urlencode(q), headers={"Authorization": "Bearer " + tok,
                                    "Content-Type": "application/json"}), timeout=60) as r:
            return json.load(r), f"200 {time.time()-t:.1f}s"
    except urllib.error.HTTPError as e:
        return None, f"HTTP {e.code}"
    except Exception as e:  # noqa: BLE001
        return None, type(e).__name__
def shape(x, d=0):
    if isinstance(x, dict):
        return "{" + ", ".join(f"{k}: {shape(v, d+1)}" for k, v in list(x.items())[:12]) + "}"
    if isinstance(x, list):
        return f"[{len(x)}× {shape(x[0], d+1) if x else ''}]"
    return type(x).__name__
now = datetime.datetime.now(datetime.timezone.utc)
# 1. the list of paths, paged with «after»
ids, after, pages, kinds = [], None, 0, {}
for _ in range(40):
    j, s = get("paths", [("limit", "200")] + ([("after", str(after))] if after else []))
    if not j:
        print("paths", s); break
    pages += 1
    if pages == 1:
        print("paths shape:", shape(j), s)
    for p in j.get("paths") or []:
        k = str(p.get("path", "")).split("/")[0]
        kinds[k] = kinds.get(k, 0) + 1
        if str(p.get("path", "")).startswith(("miss/", "rep/")) and len(ids) < 40:
            ids.append(p["id"])
        after = p["id"]
    if not j.get("more"):
        break
print("paths: pages", pages, "by kind", {k: v for k, v in kinds.items() if k in ("miss", "fix", "rep")}, "total", sum(kinds.values()))
# 2. stats for some of them by include_paths, 14 days
start = (now - datetime.timedelta(days=14)).strftime("%Y-%m-%dT%H:00:00Z")
j, s = get("stats/hits", [("start", start), ("limit", "100")] + [("include_paths", str(i)) for i in ids])
print("hits include_paths:", s, "n", len((j or {}).get("hits") or []), "shape:", shape(j) if j else "-")
j, s = get("stats/hits", [("start", (now - datetime.timedelta(hours=3)).strftime("%Y-%m-%dT%H:00:00Z")), ("limit", "100"), ("daily", "false")] + [("include_paths", str(i)) for i in ids[:5]])
print("hits 3h:", s, "shape:", shape(j) if j else "-")

j, s = get("stats/hits", [("start", start), ("limit", "100"), ("include_paths", ",".join(map(str, ids)))])
print("hits include_paths comma:", s, "n", len((j or {}).get("hits") or []), "more", (j or {}).get("more"))
miss = [p for p in ids][:40]
j, s = get("stats/hits", [("start", (now - datetime.timedelta(hours=26)).strftime("%Y-%m-%dT%H:00:00Z")), ("limit", "100"), ("include_paths", ",".join(map(str, ids)))])
if j:
    hs = j.get("hits") or []
    print("hits 26h comma:", s, "n", len(hs), "days per hit", [len(h.get("stats") or []) for h in hs][:5], "hourly sums", [sum(sum(d.get("hourly") or []) for d in h.get("stats") or []) for h in hs][:8], "counts", [h.get("count") for h in hs][:8])

# which hour index do taps land in? the path itself says the Kyiv 10-minute slot («rep/off/6.2/2512-1840»)
rep = []
after = None
for _ in range(40):
    j, s_ = get("paths", [("limit", "200")] + ([("after", str(after))] if after else []))
    if not j: break
    for p in j.get("paths") or []:
        if str(p.get("path", "")).startswith("rep/"): rep.append(p["id"])
        after = p["id"]
    if not j.get("more"): break
j, s_ = get("stats/hits", [("start", (now - datetime.timedelta(hours=30)).strftime("%Y-%m-%dT%H:00:00Z")), ("limit", "100"), ("include_paths", ",".join(map(str, rep[-60:])))])
for h in (j or {}).get("hits", [])[:12]:
    slot = str(h.get("path", "")).rsplit("/", 1)[-1]
    nz = [(d.get("day"), i) for d in h.get("stats") or [] for i, v in enumerate(d.get("hourly") or []) if v]
    print("tz check: Kyiv slot", slot, "→ nonzero (day, hour)", nz)
