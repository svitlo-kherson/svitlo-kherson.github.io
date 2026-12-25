"""Regression tests for the parser of ХМВА announcements (scripts/news.py).  Run:  python scripts/test_news.py
Every format that once went wrong stays here, so that it can not break again."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import news  # noqa: E402

CASES = [
    # the list of підчерги with «;» — 17.12.2026, only 2.3 was read before (2.1 and 2.2 looked like «no outage» on the site and in the bot)
    ('черги 2 (підчерги 2.1; 2.2; 2.3).\n\nОрієнтовний час відключення: з 12:00 до 15:00.', [(["2.1", "2.2", "2.3"], "12:00", "15:00")]),
    ('черги 2 (підчерги 2.1;2.2;2.3). Орієнтовний час відключення: з 12:00 до 15:00.', [(["2.1", "2.2", "2.3"], "12:00", "15:00")]),
    ('черги 2 (підчерги 2.1, 2.2; 2.3). Орієнтовний час: з 12:00 до 15:00.', [(["2.1", "2.2", "2.3"], "12:00", "15:00")]),
    ('підчерги 1.1; 1.2 з 9:00 до 12:00; підчерга 2.1 з 12:00 до 15:00.', [(["1.1", "1.2"], "09:00", "12:00"), (["2.1"], "12:00", "15:00")]),
    # the usual formats
    ('черги 1 (підчерги 1.1, 1.2, 1.3).\n\nОрієнтовний час відключення: з 9:00 до 12:00.', [(["1.1", "1.2", "1.3"], "09:00", "12:00")]),
    ('черги 6 (підчерги 6.1).\n\nОрієнтовний час відключення: з 8:00 до 10:00.', [(["6.1"], "08:00", "10:00")]),
]


def main():
    bad = 0
    for text, want in CASES:
        got = [(i["subs"], i["from"], i["to"]) for i in news.parse(text)]
        if got != want:
            bad += 1
            print("✗", text[:60].replace("\n", " "), "\n   expected", want, "\n   got     ", got)
    # city news: transport restored («Відновили роботу…») is news too, not only «призупинено»
    for text, want in [("UPD: 🚎Відновили роботу два тролейбусні маршрути - N9 і N12.\n\nПрацює три одиниці електротранспорту.", "transport"),
                       ("🚎 До уваги херсонців!\n\nНаразі в місті тимчасово призупинено рух тролейбусів.", "transport"),
                       ("До уваги жителів Херсона! Через знеструмлення дочасно припинив роботу електротранспорт. Прошу поставитися з розумінням.", "transport"),
                       ("Масштабне знеструмлення в Херсоні, світла немає в більшості районів. Тимчасово зупинено тролейбуси.", "power"),
                       ("Протягом найближчих 3-4 годин частина Херсона залишатиметься без електропостачання. Наразі фахівці проводять відновлювальні роботи.", "power"),
                       ("Відбулася нарада щодо тарифів на воду.", None)]:
        if news.city_kind(text) != want:
            bad += 1
            print("✗ city", text[:50], news.city_kind(text))
    print("news parser:", "all OK" if not bad else f"{bad} failed")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
