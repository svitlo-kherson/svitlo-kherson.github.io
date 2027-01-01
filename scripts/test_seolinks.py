"""Every page people may look for is in the sitemap and has a plain link in index.html, without running its script.
1.01.2027: Google knew 3 pages of 16, the home page and the two it linked to in plain HTML; the rest were linked only by the script.
Run: python scripts/test_seolinks.py"""
import datetime, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
import seo_day  # noqa: E402

home = re.sub(r"<(script|style)\b.*?</\1>", "", (ROOT / "index.html").read_text(encoding="utf-8"), flags=re.S)
links = set(re.findall(r'<a [^>]*href="([a-z-]+\.html)[#"]', home))
site = set(re.findall(r"github\.io/([a-z-]+\.html)</loc>", seo_day.sitemap(datetime.date(2027, 1, 3))))
bad = []
for f in sorted(ROOT.glob("*.html")):
    t = f.read_text(encoding="utf-8")
    if f.name == "index.html" or re.search(r'name="robots" content="noindex', t):
        continue
    if f.name not in links:
        bad.append(f"{f.name}: немає звичайного посилання внизу головної (nav.allp)")
    if f.name not in site and f.name != "privacy.html":
        bad.append(f"{f.name}: немає в seo_day.sitemap")
if 'href="cherha/"' not in home:
    bad.append("cherha/: немає посилання внизу головної")
bad += [f"{x}: посилання є, сторінки немає" for x in sorted(links | site) if not (ROOT / x).exists()]
print("\n".join(bad) or "seo links: all OK")
sys.exit(1 if bad else 0)
