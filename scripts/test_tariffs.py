#!/usr/bin/env python3
"""tariffs.py: reading of the sources, two readings before a new price, honest dates."""
import copy
import datetime
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import tariffs as t  # noqa: E402

D = {"tried": "", "items": {k: {"v": v, "checked": "2026-12-31"} for k, v in dict(light=4.32, light_heat=2.64, gas=7.96, gas_dist=1.944, water=15.78, sewer=14.916, heat=2002.16, heat_m2=45.32, heat_fee=33.89).items()}}
D["items"]["light"].update({"from": "2024-06-01", "until": "2027-04-30"})
D["items"]["gas"]["until"] = "2027-04-30"

LIGHT = "Категорія споживачів Тариф (коп. за 1 кВт⋅год., з ПДВ) 1 Індивідуальні та колективні побутові споживачі 432,0 2 Індивідуальні та колективні побутові споживачі, які проживають у період з 1 жовтня по 30 квітня: – за обсяг, спожитий до 2000 кВт⋅год (включно) електроенергії на місяць 264,0 – понад 2000 кВт⋅год 432,0"
GAS = 'Місячний тариф Річний тариф Україна ТОВ ГК "Нафтогаз України" 7,9600 Дніпропетровська обл. ТОВ "Yasno" 8,4600 8,4600'
DIST = "на 2027 рік: • Для побутових споживачів: 1,62 грн (без урахування ПДВ) • Для непобутових споживачів: 2,67 грн (без урахування ПДВ)"
WAT = 'в м. Херсон КП "ВУВКГ Херсона" з 1 вересня 2026 року Послуга Тариф {} Архівні тарифи КП "ВУВКГ Херсона" – водопостачання 15,780 – водовідведення 14,916'
HEAT = "а саме – 2002,16 грн/Гкал (з ПДВ). буде застосовуватися тариф – 45,32 грн. за 1 кв.м (з ПДВ) - плата за абонентське обслуговування населення – 33,89 грн. в місяць - бюджетних установ – 4596,73 грн/Гкал (з ПДВ)"
assert t.r_light(LIGHT) == {"light": 4.32, "light_heat": 2.64} and t.r_gas(GAS) == {"gas": 7.96} and t.r_dist(DIST) == {"gas_dist": 1.944}
assert t.r_gas(GAS.replace("7,9600", "9,1000 7,9600")) == {"gas": 7.96}, "monthly and yearly"
assert t.r_heat(HEAT) == {"heat": 2002.16, "heat_m2": 45.32, "heat_fee": 33.89}
assert t.r_water(WAT.format("– водопостачання 47,10 – водовідведення 34,82")) == {"water": 47.1, "sewer": 34.82}
try:
    t.r_water(WAT.format("")); raise SystemExit("the archive passed for the present price")
except ValueError:
    pass

PAGES = {"electric": LIGHT, "gas/": GAS, "814": DIST, "water": WAT.format(""), "teplogen": HEAT}
get = lambda **new: lambda u: next(new.get(k.strip("/"), x) for k, x in PAGES.items() if k in u)  # noqa: E731
d = t.update(copy.deepcopy(D), "2027-01-10", get())
assert d["items"]["light"]["checked"] == d["items"]["heat"]["checked"] == "2027-01-10" and d["items"]["water"]["checked"] == "2026-12-31" and d["tried"] == "2027-01-10"
# a new price: not at once, not after two readings of the same day, only the next day; the old term goes
up = get(electric=LIGHT.replace("432,0", "528,0"))
for day, v in (("2027-05-01", 4.32), ("2027-05-01", 4.32), ("2027-05-02", 5.28)):
    t.update(d, day, up); assert d["items"]["light"]["v"] == v, (day, v)
assert "until" not in d["items"]["light"] and d["items"]["light"]["from"] == "2027-05-01" and "5,28" in t.body("2027-05-02", d)
# a mistake of the source that is gone the next day leaves nothing
d = copy.deepcopy(D); t.update(d, "2027-01-10", up); t.update(d, "2027-01-11", get()); assert "seen" not in d["items"]["light"]
# an unbelievable number never gets to the page, the owner is told
d = copy.deepcopy(D)
for day in ("2027-01-10", "2027-01-11", "2027-01-12"):
    t.update(d, day, get(gas=GAS.replace("7,9600", "79,6000")))
assert d["items"]["gas"]["v"] == 7.96 and "незвична" in t.problems(datetime.date(2027, 1, 12), d)[0]
# sources that do not open: the old prices with the old date, the owner is told after three weeks


def dead(u):
    raise OSError("down")


d = t.update(copy.deepcopy(D), "2027-01-25", dead)
assert "Перевірено 31 грудня 2026" in t.body("2027-01-25", d) and "світло" in t.problems(datetime.date(2027, 1, 25), d)[0] and "вода" not in t.problems(datetime.date(2027, 1, 25), d)[0]
assert not t.problems(datetime.date(2027, 1, 10), D)
# terms and seasons
assert "до 30 квітня 2027" in t.body("2027-01-01", D) and "минув" not in t.body("2027-04-30", D) and "минув" in t.body("2027-05-01", D) and "до 30 квітня" not in t.body("2027-05-01", D)
assert "Електроопалення" in t.body("2027-01-01", D) and "Електроопалення" not in t.body("2027-06-01", D)
# the city's channel
now = datetime.datetime(2027, 3, 20, 12, tzinfo=t.KYIV)
d = copy.deepcopy(D)
assert not t.hint(d, [(5, now, "Без води Таврійський мікрорайон.")], now) and t.hint(d, [(6, now, "Встановлено тарифи на централізоване водопостачання.")], now) and not t.hint(d, [(6, now, "Встановлено тарифи на водопостачання.")], now)
assert any("/6" in x for x in t.problems(now.date(), d))
# the file and the calculator
j = json.loads(t.OUT.read_text(encoding="utf-8")); assert set(j["items"]) == set(t.NAMES) == set(D["items"]) and "[4.32, 30.696, 7.96, 0.162]" in t.js(D)
assert not re.search(r"['\"]\w+['\"]: nan", t.OUT.read_text(encoding="utf-8"), re.I)
print("tariffs: ok")
