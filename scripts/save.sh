#!/usr/bin/env bash
# Commit what the updaters changed and push, retrying if the branch moved.
# Always records the time of this check in checked.json, so the page can say
# "перевірено о 23:20".
set -u
NOW=$(TZ=Europe/Kyiv date '+%Y-%m-%d %H:%M')
git config user.name "gpv-bot"
git config user.email "41898282+github-actions[bot]@users.noreply.github.com"

PAGES="voda.html transport.html robota.html vyplaty.html telefony.html oholoshennia.html retsepty.html taryfy.html teplo.html haz.html svitlo.html lift.html"      # city pages made from the news: they go with the commit of the news
python3 scripts/phonefix.py || echo "телефони на сторінках не оновились"      # the numbers the owner changed with /telefon
python3 scripts/city_pages.py || git checkout -q -- $PAGES

# "light": only today's announcements were checked — commit only if they changed,
# so the site isn't rebuilt every 5 minutes for nothing
if [ "${1:-}" = "light" ]; then
  [ -n "$(git status --porcelain -- news.json tg.json reports.json bot.json alert.json owner.json mode.json misses.json learned.json queries.json notices.json ads.json phones.json site.json scripts/admins.txt ics img/vb index.html $PAGES)" ] || exit 0
  git add news.json index.html $PAGES; for f in tg.json reports.json bot.json alert.json owner.json mode.json misses.json learned.json queries.json notices.json phones.json site.json scripts/admins.txt; do [ -f "$f" ] && git add "$f"; done
  [ -d ics ] && git add -A ics
  git add -A -- ads.json 2>/dev/null || true      # comes and goes with the advertising (ads.py)
  [ -d img/vb ] && git add -A img/vb
  if git diff --cached --quiet -- news.json; then LM="Повідомлення людей $NOW"; else LM="Оголошення ХМВА $NOW"; fi
  git commit -q -m "$LM" || exit 0
  for i in 1 2 3 4 5; do
    if git push -q; then echo "news saved"; exit 0; fi
    sleep $((i * 5)); git pull -q --rebase || { git rebase --abort; git reset -q --hard origin/main; exit 1; }
  done
  exit 1
fi
python3 scripts/misto.py || echo "сторінка «Наш Херсон» не оновилась"      # a new text every day (rubric.py)
python3 scripts/finds.py || { echo "«Знахідка дня» не оновилась"; git checkout -q -- scripts/finds.json; }      # the photo of the day (from 11.01.2027)
python3 scripts/kalendar.py || { echo "календар не оновився"; git checkout -q -- kalendar.html kalendar.json; }      # a new leaf every day
python3 scripts/cherha.py || { echo "сторінки підчерг не оновились"; git checkout -q -- cherha; git clean -fdq cherha; }      # a page for every підчерга, changes with the schedule
MSG="Перевірено $NOW"
if ! git diff --quiet -- data.json index.html || [ -n "$(git status --porcelain -- next.json)" ]; then
  MSG="ГПВ: оновлено графік $NOW"
elif [ -n "$(git status --porcelain -- rates.json)" ]; then
  MSG="Курс НБУ, перевірено $NOW"
fi
# the updater leaves .gpv_fail when it could not get the schedule file this time
[ -f .gpv_fail ] && { GPVOK=0; GPVERR="$(cat .gpv_fail)"; }
if [ "${GPVOK:-1}" = "1" ]; then
  echo "{\"checked\": \"$NOW\"}" > checked.json
else
  # the schedule file could not be downloaded: keep the time of the last real check, note the failure
  python3 - "$NOW" "${GPVERR:-}" <<'PY'
import json, sys
try:
    c = json.load(open("checked.json"))
except Exception:
    c = {}
c = {"checked": c.get("checked", sys.argv[1]), "fail": sys.argv[1], "err": sys.argv[2][:120]}
open("checked.json", "w").write(json.dumps(c, ensure_ascii=False) + "\n")
PY
  if [ "$MSG" = "Перевірено $NOW" ]; then
    case "${GPVERR:-}" in
      *PDF*|*incompletely*) MSG="Новий файл графіка не розібрано $NOW" ;;      # the file came, but it could not be read
      *) MSG="Файл графіка недоступний $NOW" ;;
    esac
  fi
fi
git add -A cherha
git add data.json index.html checked.json misto.html misto-arkhiv.html kalendar.html kalendar.json scripts/finds.json $PAGES
[ -f img/find.jpg ] && git add img/find.jpg
[ -f sitemap.xml ] && git add sitemap.xml
[ -f rates.json ] && git add rates.json
[ -f phones.json ] && git add phones.json
[ -f site.json ] && git add site.json
[ -f tariffs.json ] && git add tariffs.json
[ -f fuel.json ] && git add fuel.json
[ -f tg.json ] && git add tg.json
[ -f news.json ] && git add news.json
for f in gev.json gev.pdf gev.xls gev.txt; do [ -f "$f" ] && git add "$f"; done
git add -A -- next.json 2>/dev/null || true
[ -f .pdfcheck ] && git add .pdfcheck      # which schedule files the owner was already told about: once per file, not once per run
git commit -q -m "$MSG" || exit 0

for i in 1 2 3 4 5; do
  if git push -q; then echo "$MSG"; exit 0; fi
  sleep $((i * 5))
  git pull -q --rebase || { git rebase --abort; git reset -q --hard origin/main; exit 1; }
done
exit 1
