"""Calendar files for the phone (scripts/ics.py): valid lines (≤75 octets, CRLF), the hours of the schedule for 7 days, ХМВА's
announcement instead of the schedule today, an outage across midnight. Run: python scripts/test_ics.py"""
import datetime
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ics  # noqa: E402

bad = []
data = {"queues": [{"q": 5, "times": [["03:00", "06:00"], ["21:00", "00:00"]], "subs": [{"id": "5.1"}]}]}
today = datetime.date(2026, 12, 21)
news = {"date": "2026-12-21", "posts": [{"items": [{"subs": ["5.1"], "from": "04:15", "to": "06:30"}]}]}
txt = ics.build(data, news, "5.1", today)
lines = txt.split("\r\n")
if any(len(x.encode("utf-8")) > 75 for x in lines):
    bad.append("a line longer than 75 octets")
if "\n" in txt.replace("\r\n", ""):
    bad.append("a bare LF")
ev = txt.count("BEGIN:VEVENT")
if ev != 14:                                          # today: the announced 04:15–06:30 + 21:00–24:00 possible; 6 more days × 2
    bad.append(f"{ev} events, want 14")
un = txt.replace("\r\n ", "")
if "DTSTART:20261221T021500Z" not in un or "Немає світла (оголошення ХМВА)" not in un:
    bad.append("today's announcement is missing")
if "DTSTART:20261221T010000Z" in un:
    bad.append("the schedule's 03:00 is shown although ХМВА announced 04:15 instead")
if "DTSTART:20261221T190000Z" not in un or "DTEND:20261221T220000Z" not in un:
    bad.append("21:00–24:00 (across midnight) is wrong")
if txt.count("BEGIN:VALARM") != ev:
    bad.append("no reminder")
print("ics: all OK" if not bad else "ics: FAIL\n  " + "\n  ".join(bad))
sys.exit(1 if bad else 0)
