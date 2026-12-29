"""One post to pin, once: 30.12.2026 from 14:00 (till 19:00, not during an accident), Viber and Facebook only, each with its own text.
The owner saw both texts and approved them on 30.12.2026. Pinning itself is done by hand in the apps."""
import datetime

DAY = datetime.date(2026, 12, 30)
VIBER = """💡 Світло Херсон — корисне для міста щодня

Тут ви знайдете:
🔌 коли вимкнуть і коли мають дати світло
📢 нові оголошення ХМВА
🏛 історії про Херсон, загадки для дітей, поради для дому

🏠 Графік саме для вашого будинку. Напишіть вулицю й номер:
https://svitlo-kherson.github.io/

📖 Наш Херсон — почитати разом із дітьми та батьками:
https://svitlo-kherson.github.io/misto.html

🔔 Хочете попередження лише про свою підчергу? Telegram-бот: @svitlokherson_bot

📤 Перешліть це рідним і сусідам: комусь сьогодні дуже потрібен графік.

💛 Ми працюємо безкоштовно й без реклами. Підтримати:
https://send.monobank.ua/jar/57vSCo5spS"""
FACEBOOK = """💡 Коли дадуть світло саме у вашому будинку?

Напишіть вулицю й номер — і побачите свій графік:
https://svitlo-kherson.github.io/

А ще в нас є «Наш Херсон»: історії міста, загадки для дітей, ігри без світла й поради, як не попастися шахраям:
https://svitlo-kherson.github.io/misto.html

Де нас читати:
🟣 Viber: https://invite.viber.com/?g2=AQB%2FCafxS2BYfFesjlQpraY%2BtUFzSINk3oXebYWlwuo0UwhoU4nTjBDJvcm4jKc0
🔵 Telegram: https://t.me/svitlokherson
💬 Чат сусідів: https://t.me/svitlo_kherson_chat

📤 Поширте, будь ласка: хтось із ваших друзів зараз сидить без світла й не знає, до котрої години.

💛 Сервіс безкоштовний і без реклами. Підтримати: https://send.monobank.ua/jar/57vSCo5spS"""


def pin_post(st, now=None):
    import bot
    import fb
    import viber
    now = now or datetime.datetime.now(bot.KYIV)
    if now.date() != DAY or not 14 <= now.hour < 19 or st.get("pin30") or st.get("auto_off") or bot.AB_NOW.get("why"):
        return
    st["pin30"] = {}                            # first: never twice, whatever happens below
    for name, send in (("viber", lambda: viber.post(st, VIBER, mirror_fb=False)), ("fb", lambda: fb.mirror(st, FACEBOOK))):
        try:
            st["pin30"][name] = bool(send())
        except Exception as e:  # noqa: BLE001
            st["pin30"][name] = False
            print("bot: pin post", name, "failed", type(e).__name__)
