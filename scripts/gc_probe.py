"""Diagnostics for GoatCounter reads (run by hand: gc-probe.yml). Prints only status, number of paths and time — no data."""
import datetime, json, os, time, urllib.error, urllib.parse, urllib.request
tok = os.environ.get("GOATCOUNTER_TOKEN", "").strip()
API = "https://svitlo-kherson.goatcounter.com/api/v0/stats/hits"
now = datetime.datetime.now(datetime.timezone.utc)
for days in (1, 3, 7, 14):
    for flt in ("", "miss/", "rep/"):
        start = (now - datetime.timedelta(days=days)).strftime("%Y-%m-%dT%H:00:00Z")
        q = urllib.parse.urlencode([("start", start), ("limit", "100")] + ([("filter", flt)] if flt else []))
        t = time.time()
        try:
            with urllib.request.urlopen(urllib.request.Request(API + "?" + q, headers={"Authorization": "Bearer " + tok,
                                        "Content-Type": "application/json"}), timeout=60) as r:
                j = json.load(r)
            hits = j.get("hits") or []
            kinds = {}
            for h in hits:
                k = str(h.get("path", "")).split("/")[0] if h.get("event") else "page"
                kinds[k] = kinds.get(k, 0) + 1
            print(f"{days:>2} d filter={flt or '-':6} → 200, {len(hits)} paths {kinds}, more={j.get('more')}, {time.time()-t:.1f}s")
        except urllib.error.HTTPError as e:
            print(f"{days:>2} d filter={flt or '-':6} → HTTP {e.code}, {time.time()-t:.1f}s")
        except Exception as e:  # noqa: BLE001
            print(f"{days:>2} d filter={flt or '-':6} → {type(e).__name__}: {str(e)[:60]}, {time.time()-t:.1f}s")
        time.sleep(1)
