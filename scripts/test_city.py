"""What gets into «Сьогодні в місті» (scripts/news.py: city_kind). Run: python scripts/test_city.py
Only news a person can act on today: light gone not by the schedule or back, water, heat, gas, transport changes.
Gifts and equipment, meetings, advice, «during long outages» in general — left out."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import news  # noqa: E402

CASES = [
    # 22.12: charging stations from a charity — was shown as «Світло не за графіком»
    ("Днями Херсонська громада отримала 12 зарядних станцій потужністю 3,8 кВт кожна від міжнародної гуманітарної організації Help – Hilfe zur "
     "Selbsthilfe в Україні.\n\nОбладнання буде передано до пунктів незламності, що дозволить посилити їхню автономність. Завдяки додатковим "
     "джерелам живлення жителі зможуть заряджати мобільні пристрої та користуватися необхідними послугами навіть під час тривалих знеструмлень.", None),
    ("Водоканал отримав 3 потужні генератори від партнерів — під час відключень світла насосні працюватимуть.", None),
    ("Пункти незламності працюють цілодобово. У разі знеструмлення приходьте зігрітися і зарядити телефон.", None),
    # real news
    ("Через пошкодження мережі знеструмлено частину Корабельного району. Енергетики вже працюють.", "power"),
    ("Енергетики відновили електропостачання в Шуменському мікрорайоні.", "power"),
    ("У Дніпровському районі немає світла після обстрілу — триває ремонт.", "power"),
    ("Через аварію на водогоні сьогодні не буде води на вулицях Перекопська та Ушакова.", "water"),
    ("🚎 Увага - зміни в роботі електротранспорту! Наразі рух тролейбусів здійснюється за маршрутами N9 та N12.", "transport"),
]


def main():
    bad = 0
    for text, want in CASES:
        got = news.city_kind(text)
        if got != want:
            bad += 1
            print(f"✗ {text[:70]!r}: {got}, want {want}")
    print("city news:", "all OK" if not bad else f"{bad} failed")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
