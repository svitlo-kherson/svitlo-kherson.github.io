#!/usr/bin/env python3
"""Manual one-off post on the Facebook Page (Actions → «📘 Разовий пост у Facebook»): text, optionally a JPEG from the repo.
Only on the owner's request. Prints only statuses."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fb  # noqa: E402

RAW = "https://raw.githubusercontent.com/svitlo-kherson/svitlo-kherson.github.io/main/"
pic, text = os.environ.get("PIC", "").strip(), os.environ.get("TEXT", "").strip()
if not text:
    sys.exit("немає тексту")
ok = fb.mirror({}, text, RAW + pic if pic else None)
print("facebook:", "OK" if ok else "не вийшло")
sys.exit(0 if ok else 1)
