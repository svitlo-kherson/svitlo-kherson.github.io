"""What must not be written in an open chat in wartime, beyond bot.WAR_HARD (30.12.2026, points 1–3 of the owner's list):
the military and their equipment, drones under other names, the consequences of strikes, rescuers at work, crowds, coordinates,
and the same words split or written with look-alike letters. bot.war_kind calls kind(); the kinds are the keys of bot.SAFE_NOTE.
Also official(): official news about light without the damage and the repair terms (point 6).
Every new word goes together with an example in scripts/test_safety.py — both what is removed and ordinary talk that must stay."""
import re

I = re.I
B, E = r"(?<![\w])", r"(?![\w])"
NEAR = r"(?:біля|возле|коло|поруч|рядом|навпроти|напротив)"

# ---------- the same words, hidden ----------
_LAT = str.maketrans("aceiopxykmthbACEIOPXYKMTHB", "асеіорхукмтнвАСЕІОРХУКМТНВ")
_CYR = str.maketrans("асеіорхукмтнвАСЕІОРХУКМТНВ", "aceiopxykmthbACEIOPXYKMTHB")
_DIG = str.maketrans("103", "іоз")


def variants(text):
    """The text and, when they differ, its readings with split words joined and look-alike letters and digits put back."""
    t = re.sub(r"(?<![^\W\d_])(?:[^\W\d_][ .\-_*·]+){3,}[^\W\d_](?![^\W\d_])", lambda m: re.sub(r"[ .\-_*·]+", "", m[0]), text)
    t = re.sub(r"(?<=[^\W\d_])[.*_|/\\·](?=[^\W\d_])", "", t)
    out = [text]
    for table in (_LAT, _CYR):
        def fix(m, table=table):
            w = m[0]
            if table is _LAT and re.search(r"[а-яіїєґё]", w, I):
                w = re.sub(r"(?<=[^\W\d_])[103](?=[^\W\d_])", lambda d: d[0].translate(_DIG), w)
            return w.translate(table) if re.search(r"[a-z]", w, I) and re.search(r"[а-яіїєґё]", w, I) else w
        v = re.sub(r"\w+", fix, t)
        if v not in out:
            out.append(v)
    return out


# ---------- places written as numbers or a map link ----------
COORD = re.compile(r"(?<!\d)4[5-7][.,]\d{3,}\D{1,6}3[1-5][.,]\d{3,}|(?<!\d)4[5-7]\s*°|(?:maps\.app\.goo\.gl|goo\.gl/maps|google\.[a-z.]+/maps|maps\.google|openstreetmap\.org|"
                   r"maps\.apple|waze\.com|what3words)", I)

# ---------- strikes and drones under other names ----------
WAR = re.compile("|".join((
    B + r"пр[иі]л\s*[іеё]т\w*",
    B + r"(?:бпла|безп[іи]лотник\w*|бесп[иі]лотник\w*)" + E,
    B + r"(?:по|ви|вы)?(?:стріля|стреля)\w*(?!\w|\s+(?:в|у)\s+(?:боц|бок|спин|вус|уш|ног|серц|серд|голов))",
    B + r"(?:постріл\w*|выстрел\w*)" + E,
    B + r"удар(?:и|ом|ів|ы|ов)?\s+по\s+(?!кишен|карман|гаманц|кошельк|бюджет|голов|нерв)\w+",
    B + r"(?:після|від|внаслідок|унаслідок|через|после|от|из-за|в\s+результате)\s+(?:\w+\s+)?удар(?:у|ів|а|ов)" + E + r"(?!\s+(?:струм|ток|молні|блискав))",
    B + r"(?:б['’ʼ]?ють|бьют|б['’ʼ]є|бьет|бьёт|луплять|лупят|лупить|лупит|криють|кроют|гатять|накрива(?:ють|ют))\s+(?:\w+\s+)?по\s+(?!кишен|карман|гаманц|нерв|здоров|ног|голов|бюджет)\w+",
    B + r"мопед\w*\s+(?:\w+\s+)?(?:летить|летит|летять|летят|гуде|гудит|над|кружля\w*|кружит)" + E,
    B + r"(?:летить|летит|летять|летят|чути|слышно|чую)\s+(?:\w+\s+)?мопед\w*",
    B + r"(?:птичк|пташк|птах|птиц)\w*\s+(?:\w+\s+)?(?:висить|висит|кружля\w*|кружит|зависл\w*|над)" + E,
    B + r"молн[іи][яії]\s+(?:летить|летит|летять|впала|упала|прилет\w*)" + E,
    B + r"(?:чули|слышали|чуєте|слышите)" + E + r".{0,25}(?:що|шо|что)\s+(?:це|это|то)?\s*(?:було|было)" + E,
)), I | re.S)
LOUD = re.compile(B + r"(?i:дуже\s+|очень\s+)?(?i:гучно|громко)\s+(?i:на|в|у|біля|возле|над)\s+[А-ЯІЇЄҐ]")
BOOM = re.compile(B + r"(?:вибух|вибухи|вибухів|вибуху|взрыв|взрывы|взрывов|взрыва)" + E, I)     # the noun: its own part of the sentence must be about wiring

# ---------- the military, their equipment and protection ----------
MIL_WHO = (B + r"(?:військові|військових|військовим|військовими|военные|военных|военным|военными|вояк\w*|солдат(?!ськ|ск)\w*|бійц\w*|бойц(?!овськ)\w*|морпіх\w*|морпех\w*|десантник\w*|"
           r"(?:зсу|всу)|нацгвард\w*|тероборон\w*|наш\w*\s+(?:хлопц\w*|ребят\w*|парн\w*))" + E)
MOVE = re.compile(B + r"(?:їде|їдуть|їхал\w*|їздять|їхав|едет|едут|ехал\w*|ездят|проїхал\w*|проехал\w*|заїхал\w*|заехал\w*|виїхал\w*|выехал\w*|приїхал\w*|приехал\w*|пішли|пошли|йдуть|идут|"
                  r"(?:стоять|стоїть|стоят|стоит|стояли)(?!\s+(?:на\s+(?:захист|сторож|обліку|учет|страж)|за\s+(?:нас|вас|україн|украин)))|заселил\w*|заселяют\w*|живуть|живут|жили|мешкають|"
                  r"розмістил\w*|разместил\w*|базуют\w*|базируют\w*|сидять|сидят|ночують|ночуют|окопал\w*|копають|копают|привезли|привозять|перекидають|перебрасыв\w*|" + NEAR + r"|колон\w*|позиці\w*|позици\w*)" + E, I)
MIL_SOFT = re.compile(r"облік|учет|учёт|пенсі|пенси|виплат|выплат|документ|квит|билет|служб|госпітал|госпитал|родин|семь|сім", I)
WHO = re.compile(MIL_WHO, I)
OURS, CREW = re.compile(r"наш", I), re.compile(B + r"(?:енергетик|энергетик|електрик|электрик|обленерго|облэнерго|сантехн|водоканал|комунальн|коммунальн)\w*", I)     # «наші хлопці-енергетики приїхали»
GEAR = re.compile("|".join((
    B + r"(?:танк(?:и|ів|ом|ами|а|ов)?|бтр\w*|бмп\w*|бронетехн\w*|бронемашин\w*|гаубиц\w*|хаймарс\w*|himars|петр[іи]от\w*|patriot|зенітк\w*|зенитк\w*|боєприпас\w*|боеприпас\w*|снаряд(?:и|ів|ы|ов|ами)?)" + E,
    B + r"(?:військов\w*|воєнн\w*|военн\w*)\s+(?:технік\w*|техник\w*|машин\w*|вантажівк\w*|колон\w*|частин\w*|част(?:ь|и)|об.?єкт\w*|объект\w*)" + E,
    B + r"(?:технік\w*|техник\w*|склад\w*|база|базу|базі|штаб\w*|позиці\w*|позици\w*|генератор\w*|машин\w*)\s+(?:зсу|всу|військових|военных)" + E,
    B + r"(?:бліндаж\w*|блиндаж\w*|окопи|окопів|окопы|окопов)" + E,
    B + r"(?:антидрон\w*|антідрон\w*|протидрон\w*)",
    B + r"(?:сітк|сетк)\w*\s+(?:\w+\s+)?(?:над|на)\s+(?:дорог|дороз|вулиц|улиц|трас)\w*",
)), I)
GEAR_CAPS = re.compile(B + r"(?:САУ|РСЗВ|РСЗО|РЕБ|РЭБ)" + E)
CHECK = re.compile(B + r"(?:перевіря\w*|проверя\w*)\s+(?:\w+\s+)?документ\w*.{0,30}?" + B + r"(?:мост\w*|міст|дороз\w*|дорог\w*|виїзд\w*|в['’ʼ]?їзд\w*|выезд\w*|въезд\w*|трас\w*|зупин\w*|остановк\w*|вулиц\w*|улиц\w*|ринк\w*|рынк\w*|зараз|сейчас|" + NEAR + ")" + E, I)
CATCH = re.compile(B + r"(?:ловлять|ловить|ловят|пакують|пакуют|бусифік\w*|людолов\w*|катаються|катаются|(?:стоять|стоїть|стоят|стоит)(?!\s+на\s+(?:облік|учет|учёт)))" + E, I)

# ---------- consequences of strikes ----------
HIT = (r"(?:пошкодж\w*|поврежд\w*|повредил\w*|знищ\w*|уничтож\w*|зруйн\w*|разруш\w*|рознес\w*|разнес\w*|розбит\w*|разбит\w*|розбил\w*|разбил\w*|згорі\w*|сгоре\w*|палає|полыхает|"
       r"горить|горит|горіл\w*|горел\w*)")
GRID = r"(?:підстанц\w*|п[оі]дстанц\w*|тец|тэц|електростанц\w*|электростанц\w*|котельн\w*|насосн\w*\s+станц\w*|критичн\w*\s+[іи]нфраструктур\w*|енергооб.?єкт\w*|энергообъект\w*)"
WORKS = r"(?:ремонт\w*|бригад\w*|рятувальник\w*|віднов\w*|восстан\w*|попал\w*|потрап\w*|вибух\w*|взорв\w*|бахн\w*)"
HOUSE = r"(?:будинок|будинки|будинків|дім|дом|домов|хату|хата|квартиру|квартира|школу|школа|лікарню|лікарня|больницу|больница|садок|магазин|склад|гараж|дах|крышу|крыша|церкву|церква|ринок|рынок)"
WIRE = r"(?!кабел|провод|щит|лін|лин|лічил|счетч|замок|чайник|телев|холод|автомат)"
DAMAGE = re.compile("|".join((
    B + r"(?:поранен(?:ий|а|і|их|о|ого|им)|раненый|раненые|раненых|ранен|ранены|загибл\w*|погибш\w*|загинул\w*|погибл\w*|загинув)" + E,
    B + HIT + E + r"\s+(?:" + WIRE + r"\w+\s+)?" + HOUSE + E,
    B + HOUSE + r"\s+(?:\w+\s+)?" + HIT + E,
    B + r"(?:вибит\w*|выбит\w*|вибило|выбило|вилетіли|вылетели)\s+(?:\w+\s+)?(?:вікн|окн|шибк|скл|стекл|стёкл)\w*",
    B + r"(?:вікн|окн|шибк|стекл|стёкл)\w*\s+(?:\w+\s+)?(?:вибил\w*|выбил\w*|вибит\w*|выбит\w*|вилетіли|вылетели)" + E,
    B + r"(?:уламк|обломк)\w*",
)), I)
LAMP = re.compile(r"світл|свет|ламп|ліхтар|фонар", I)
GRID_HIT = re.compile(B + GRID + E + r"[^.!?\n]{0,60}?" + B + "(?:" + HIT + "|" + WORKS + ")" + E + "|" + B + "(?:" + HIT + "|" + WORKS + ")" + E + r"[^.!?\n]{0,60}?" + B + GRID + E, I)
FIRE = re.compile(B + r"(?:пожежа|пожежу|пожар|дим|дым)\s+(?:\w+\s+)?(?:на|в|у|над|" + NEAR + r")\s+\w+", I)
RESCUE = re.compile("|".join((
    B + r"(?:рятувальник\w*|спасател\w*|дснс|гсчс|мчс|вибухотехнік\w*|взрывотехник\w*|сапер\w*|сапёр\w*|пожежник\w*|пожарники|пожарные|пожежн\w*\s+машин\w*|пожарн\w*\s+машин\w*)" + E +
    r"[^.!?\n]{0,40}?" + B + r"(?:на|в|у|працю\w*|работа\w*|приїхал\w*|приехал\w*|їде|їдуть|едет|едут|стоять|стоїть|стоят|стоит|" + NEAR + r")" + E,
    B + r"(?:швидк(?:а|і|их)|скорая|скорые|скорых)" + E + r"[^.!?\n]{0,25}?" + B + r"(?:стоїть|стоять|стоит|стоят|працю\w*|работа\w*|дснс|" + NEAR + r")" + E,
)), I)
HELP = re.compile(r"компенсац|віднов|страхов|документ|заяв|виплат|выплат", I)     # «компенсація за зруйновану квартиру — куди?»: a question without an address
ANIMAL = re.compile(B + r"(?:кіт|кот|кош|кіш|киц|кошен|котен|пес|пёс|соба|цуцен|щен|тварин|животн|птах|птиц|голуб|їжа|еж)\w*", I)

# ---------- people gathered at a place ----------
CROWD = re.compile("|".join((
    B + r"(?:(?:багато|много|купа|куча|повно|полно)\s+(?:людей|народу|народа|машин)|натовп\w*|толп[аыу]|скупченн\w*|скоплени\w*)" + E + r"[^.!?\n]{0,30}?" + B + r"(?:на|в|у|" + NEAR + r")\s+\w+",
    B + r"(?:черг|очеред)[аиіуьей]*\s+(?:в|у|до|на|" + NEAR + r")\s+(?:банк|пошт|почт|аптек|магазин|атб|сільпо|банкомат|лікарн|больниц|цнап|пенсійн|пенсион|ринк|рынк|заправк|азс)\w*",
    B + r"(?:евакуац\w*|эвакуац\w*|евакуаційн\w*)" + E + r"[^.!?\n]{0,50}?(?:\d{1,2}[:.]\d{2}|" + B + r"(?:від|от|з|с|" + NEAR + r")\s+(?:площ|вокзал|зупин|остановк|школ|ринк|рынк)\w*)",
    B + r"(?:зустріча[єю]мо?с[ьяю]\w*|встречаемся|збір|сбор)\s+(?:[^.!?\n]{0,20}?)" + B + r"(?:о|об|в|у|на|" + NEAR + r")\s+(?:\d{1,2}|площ\w*|фонтан\w*|парк\w*|школ\w*|зупин\w*|ринк\w*)",
)), I)


def _boom(text, wiring):
    return any(BOOM.search(x) and not wiring.search(x) for x in re.split(r"[,.;!?\n]+|\s+(?:і|й|та|и)\s+", text))


def kind(text, place, wiring, selling=False, pets=False):
    """'geo', 'war', 'mil', 'tck', 'damage', 'gather' or None. place, wiring — bot.PLACE and bot.ELEC; selling — a topic with ads."""
    if COORD.search(text):
        return "geo"
    if WAR.search(text) or LOUD.search(text) or _boom(text, wiring):
        return "war"
    if any(not (OURS.match(m[0]) and CREW.search(text)) for m in WHO.finditer(text)) and (MOVE.search(text) or place.search(text) and not MIL_SOFT.search(text)):
        return "mil"
    if (GEAR.search(text) or GEAR_CAPS.search(text)) and not (selling and re.search(r"іграшк|игруш|модел", text, I)):
        return "mil"
    if CHECK.search(text):
        return "tck"
    if GRID_HIT.search(text) or RESCUE.search(text) or FIRE.search(text):
        return "damage"
    m = DAMAGE.search(text)
    if m and not (re.search(r"гор", m[0], I) and LAMP.search(text)) and not (ANIMAL.search(text) and re.search(r"ран|гиб|гин", m[0], I)) and not selling and not pets \
            and not (HELP.search(text) and not re.search(r"\d", text)):
        return "damage"
    if CROWD.search(text):
        return "gather"
    return None


# ---------- official news about light: who has no light and when stays, what was hit and when it will be mended goes ----------
_BROKEN = re.compile(r"пошкодж|зруйн|руйнуван|знищ|влучан|влучил|критичн\w*\s+інфраструктур|енергооб.?єкт|об.?єкт\w*\s+(?:енергетик|інфраструктур)|енергетичн\w*\s+(?:інфраструктур|об.?єкт)|підстанц|"
                     r"електропередач|складн\w*\s+аварі|наслідк\w*", I)
_REPAIR = re.compile(r"(?:ремонт|віднов|усун|ліквід|полагод|лагод|заживл|аварійн\w*\s+(?:робот|бригад))\w*", I)
_TERM = re.compile(r"триватим|трива[єю]|щонайменше|орієнтовн|очіку|планує|планують|прогноз|завтра|до\s+(?:ранку|вечора|кінця|\d)|протягом|упродовж|годин|діб|доб[иу]|тижн|працю|робот|бригад|\d{1,2}[:.]\d{2}", I)
_DONE = re.compile(r"(?:відновлено|відновили|повернули|повернуто|заживлено|заживили)(?!\w)", I)


def official(text):
    """The sentences without damage and repair terms; "" when nothing is left. «Світло відновлено о 14:20» stays: it is not a term."""
    keep = [x for x in re.split(r"(?<=[.!?…])\s+|\n+", text or "")
            if x.strip() and not _BROKEN.search(x) and not (_REPAIR.search(x) and _TERM.search(x) and not _DONE.search(x))]
    return " ".join(x.strip() for x in keep) if len(keep) < len([x for x in re.split(r"(?<=[.!?…])\s+|\n+", text or "") if x.strip()]) else text
