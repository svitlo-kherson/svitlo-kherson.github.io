/* The living header of the city pages (31.12, the owner: «хочу, щоб динамічно змінювалось і щоб інтерактивно»). Source of city-live.js: node scripts/live.js
   What changes by itself: the sky and the moon or the sun by the hour, who is out in the street (morning, day, evening; at night only a cat), and each page has a passer-by of its own.
   A tap on the moon or the sun: the next time of the day.
   A tap on the city: one warm line, which goes away by itself or on a tap on an empty place. Drawn only: nothing about the traffic or the light of today. */
(() => {
  const s = document.querySelector('header .skl'), H = document.querySelector('header'); if (!s) return;
  const root = document.documentElement, page = (document.body.className.match(/k-(\w+)/) || [])[1] || 'misto', el = (c, p, t = 'div') => { const x = document.createElement(t); x.className = c; p.append(x); return x; };
  window.XMAS = root.classList.contains('xmas');      /* the city Christmas tree (headTree of the main page) goes with the holiday look, till 14 January */
  const css = document.createElement('style'); css.textContent = HCSS; document.head.append(css);
  const hour = () => +new Intl.DateTimeFormat('en-GB', {timeZone: 'Europe/Kyiv', hour: '2-digit', hourCycle: 'h23'}).format(new Date());
  const sky = document.createElement('div'); sky.className = 'hsky'; sky.setAttribute('aria-hidden', 'true'); H.prepend(sky);
  const l = el('hlv', s), b = el('hsay', s); b.setAttribute('role', 'status'); s.removeAttribute('aria-hidden'); l.setAttribute('aria-hidden', 'true'); s.classList.add('live');

  const r1 = x => x.replace(/(\d?\.\d)00/g, '$1');
  const cart = (N, load) => (x => r1(`<svg viewBox="0 0 44 30" width="44" height="30"><g transform="translate(12 28.500) scale(1.350)">${x.replace(/^<svg[^>]*>|<\/svg>$/g, '')}</g>${load}</svg>`));
  const CAST = {
    /* each page has its own: [width, height, seconds, drawing] */
    misto: (N, C) => [30, 28, 34, r1(`<svg viewBox="0 0 30 28" width="30" height="28"><g fill="none" stroke="${N ? '#c6cce6' : '#2d3650'}" stroke-width="1.300"><circle cx="6" cy="21.500" r="5"/><circle cx="23" cy="21.500" r="5"/><path d="M6 21.500l5 -8h9l3 8M11 13.500l4 8l5 -8M20 13.500l-1 -4h3M9 12h4"/></g><path d="M12 11l3 5l-1 5" fill="none" stroke="#23283a" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/><path d="M11.500 11.500q-1 -6 3 -8l2 1.500l3.500 4" fill="none" stroke="${C[2]}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/><circle cx="16.500" cy="1.900" r="1.900" fill="#d0a189"/></svg>`)],
    voda: (N, C) => [46, 30, 80, cart(N, `<path d="M17 13L27 19" stroke="#8a8fa6" stroke-width="1.500"/><path d="M26 15h14l-1.500 10h-11z" fill="${N ? '#4b86c4' : '#3f8ed8'}"/><path d="M27 17h12" stroke="#fff" stroke-opacity=".7" stroke-width="1.400"/><circle cx="33" cy="26.500" r="2.500" fill="#15171f"/>`)(fsMan({c: C[1], h: '#2a3350'}, N))],
    taryfy: (N, C) => [46, 30, 88, cart(N, `<path d="M17 13L27 19" stroke="#8a8fa6" stroke-width="1.500"/><path d="M26 15h14l-1.500 10h-11z" fill="${N ? '#4b86c4' : '#3f8ed8'}"/><path d="M27 17h12" stroke="#fff" stroke-opacity=".7" stroke-width="1.400"/><circle cx="33" cy="26.500" r="2.500" fill="#15171f"/>`)(fsMan({c: C[1], h: '#2a3350'}, N))],
    transport: (N, C, lit) => [82, 24, 24, fsBus(0, N, lit)],
    robota: (N, C) => [46, 30, 60, cart(N, `<path d="M2 11.500h37M2 14.500h37M7 11.500v3M14 11.500v3M21 11.500v3M28 11.500v3M35 11.500v3" fill="none" stroke="${N ? '#c39a5c' : '#a8752f'}" stroke-width="1.300"/>`)(fsMan({c: C[4], h: '#e0a83c'}, N))],
    vyplaty: (N, C) => [46, 30, 96, r1(`<svg viewBox="0 0 44 30" width="44" height="30"><path d="M4 27.500L12 13.500" stroke="#8a8fa6" stroke-width="1.400"/><path d="M1.500 16.500h7.500v9h-7.500z" fill="${N ? '#8a5564' : '#a3485c'}"/><path d="M1.500 19.500h7.500" stroke="#fff" stroke-opacity=".5"/><circle cx="4.500" cy="27" r="1.900" fill="#15171f"/><g transform="translate(16 28.500) scale(1.350)">${fsMan({c: C[0], k: 1, h: '#d8cfc0'}, N).replace(/^<svg[^>]*>|<\/svg>$/g, '')}</g></svg>`)],
    telefony: (N, C) => [46, 30, 70, cart(N, `<path d="M7 16.500h8v7h-8z" fill="${N ? '#3f64a8' : '#2f62b8'}"/><path d="M7 16.500l4 3.500l4 -3.500" fill="none" stroke="#fff" stroke-opacity=".8"/>`)(fsMan({c: C[1], k: 1, h: '#2f4d86'}, N))],
    svitlo: (N, C) => [46, 30, 74, cart(N, `<path d="M16 14l10 1" stroke="${C[3]}" stroke-width="2.2" stroke-linecap="round"/><path d="M27 14v3" stroke="#3a3f55" stroke-width="1.3"/><circle cx="27" cy="21" r="8" fill="#ffd977" opacity=".3"/><path d="M24 17h6v8h-6z" fill="#ffe9a0" stroke="#3a3f55" stroke-width="1.3"/>`)(fsMan({c: C[3], h: '#2a3350'}, N))],
    lift: (N, C) => [46, 30, 86, cart(N, `<path d="M16 15l7 3" stroke="${C[4]}" stroke-width="2.2" stroke-linecap="round"/><path d="M20 19h9v9h-9z" fill="#c98a4e"/><path d="M22 19q2.5 -5 5 0" fill="none" stroke="#8a5628" stroke-width="1.3"/><path d="M26 19l1 -4M24 19l-1 -3" stroke="#4f9350" stroke-width="1.6"/>`)(fsMan({c: C[4], k: 1, h: '#a34a4c'}, N))],
    oholoshennia: (N, C) => [46, 30, 66, cart(N, `<path d="M15 14Q19 9 24 5" fill="none" stroke="#dfe6f5" stroke-opacity=".7" stroke-width=".7"/><circle cx="25" cy="4.500" r="4" fill="#e2574c"/><circle cx="31" cy="7" r="3.700" fill="#f0b93a"/><path d="M15 14L30.500 10.500" fill="none" stroke="#dfe6f5" stroke-opacity=".7" stroke-width=".7"/>`)(fsMan({c: C[2], k: 1, z: .8}, N))],
    kalendar: (N, C) => [46, 30, 74, cart(N, `<path d="M17 14L24 21" stroke="#8a6a48" stroke-width="1.600"/><path d="M23 19.500h17l-1.500 5h-14z" fill="${N ? '#7a5638' : '#a06e42'}"/><path d="M26 19.500q-3 -3 -2 -6q3 2 2 6q0 -5 4 -7q1 5 -4 7M33 19.500q-3 -3 -2 -6q3 2 2 6q0 -5 4 -7q1 5 -4 7" fill="${N ? '#4f8f5c' : '#3f9350'}"/>`)(fsMan({c: C[2], h: '#e0a83c'}, N))],
    arkhiv: (N, C) => [46, 30, 88, cart(N, `<path d="M17 14L25 14" stroke="${C[1]}" stroke-width="2.2" stroke-linecap="round"/><path d="M24 9h11v8H24z" fill="${N ? '#7a5638' : '#8a5a34'}"/><path d="M35 10.5h4v5h-4z" fill="#23283a"/><circle cx="39" cy="13" r="1.6" fill="#bfe3ff"/><path d="M30 17l-5 11.5M30 17v11.5M30 17l5 11.5" stroke="#6a4a34" stroke-width="1.3"/>`)(fsMan({c: C[1], h: '#3a3f55'}, N))],
    privacy: (N, C) => [46, 34, 82, `<svg viewBox="0 -4 44 34" width="44" height="34">${cart(N, `<path d="M16 15L37 -3" stroke="#a88a5c" stroke-width="1.2" stroke-linecap="round"/><path d="M37 -3V9" stroke="#dfe6f5" stroke-opacity=".6" stroke-width=".6"/><path d="M33.5 11q3.5 -4 7 0q-3.5 4 -7 0zM40 11l3 -2v4z" fill="${N ? '#a9b8dc' : '#7f9ab8'}"/><path d="M17 15l3 5" stroke="${C[3]}" stroke-width="2.2" stroke-linecap="round"/><path d="M16.5 20h7l-1 6h-5z" fill="${N ? '#4b86c4' : '#3f8ed8'}"/>`)(fsMan({c: C[3], h: '#5a6a3e'}, N)).replace(/^<svg[^>]*>|<\/svg>$/g, '')}</svg>`],
    nema: (N, C) => [46, 30, 70, cart(N, `<path d="M4.5 9h4.5v9H4.5z" fill="${N ? '#4f7a58' : '#5a8a4c'}"/><path d="M15 14.5l6 -1" stroke="${C[2]}" stroke-width="2.2" stroke-linecap="round"/><path d="M20 8l4 1.5l4 -1.5l4 1.5v9l-4 -1.5l-4 1.5l-4 -1.5z" fill="${N ? '#dcd6c4' : '#fff6dc'}" stroke="#8a7a58" stroke-width=".7"/><path d="M22 15l3 -3l3 2l2 -3" fill="none" stroke="#d2473c" stroke-width="1.1"/>`)(fsMan({c: C[2], h: '#d9b25c'}, N))],
    haz: (N, C) => [46, 30, 78, cart(N, `<path d="M17 14L24 19" stroke="#8a6a48" stroke-width="1.6"/><path d="M23 19h17l-2 6H25z" fill="${N ? '#7a5638' : '#a06e42'}"/><path d="M24 19q0 -6 7.5 -6t7.5 6z" fill="${N ? '#c9a05c' : '#e0b060'}"/><path d="M28 15.500l1.5 2M32 14.500l1.5 2" stroke="#8a5628" stroke-width="1"/>`)(fsMan({c: C[0], k: 1, h: '#e6e0d0'}, N))],
    teplo: (N, C) => [46, 30, 92, cart(N, `<path d="M17 14L24 20" stroke="#8a6a48" stroke-width="1.6"/><path d="M22 24.5h19" stroke="${N ? '#7a5638' : '#94663c'}" stroke-width="2.2" stroke-linecap="round"/><g fill="${N ? '#8a6a48' : '#cf9f68'}" stroke="${N ? '#5c4a3c' : '#94663c'}" stroke-width=".9"><circle cx="26" cy="21" r="2.7"/><circle cx="31.6" cy="21" r="2.7"/><circle cx="37.2" cy="21" r="2.7"/><circle cx="28.8" cy="16.3" r="2.7"/><circle cx="34.4" cy="16.3" r="2.7"/></g>`)(fsMan({c: C[4], h: '#7a3f4a'}, N))],
    retsepty: (N, C) => [46, 30, 84, cart(N, `<path d="M17 14L25 21" stroke="#8a6a48" stroke-width="1.600"/><g fill="${N ? '#4f8f5c' : '#4f9350'}" stroke="${N ? '#1c4a30' : '#24613a'}" stroke-width=".8"><circle cx="28" cy="17.500" r="3.600"/><circle cx="35" cy="17.500" r="3.600"/><circle cx="31.500" cy="13" r="3.600"/></g><path d="M23.500 20h17l-2 4.500h-13z" fill="${N ? '#7a5638' : '#94663c'}"/><circle cx="32" cy="26.300" r="2.500" fill="#15171f"/>`)(fsMan({c: C[3], h: '#c9b07a'}, N))]
  };
  const SAY = {...HSAY,
    man: HSAY.man, cat: ['Кіт вийшов на обхід. Усе спокійно', 'Мур. Місто відпочиває'],
    misto: ['Рівне місто, рівний степ: сідай і їдь', 'А хто вчив вас їздити на велосипеді?'], haz: ['Пиріжки гарячі, щойно з духовки!', 'Чайник на плиті? Не забудьте про нього'], svitlo: ['Ліхтарик узяв, сусідам посвітив', 'У вікнах світиться, і на душі тепліше'], lift: ['Сходами вгору: сам собі спортзал', 'Допоможіть сусідці донести сумку'], teplo: ['Гарячий чай гріє і руки, і розмову', 'Загляньте до сусідки: чи тепло їй?'], taryfy: ['Полічимо разом, і стане спокійніше', 'Копійка гривню береже'], voda: ['Вода з собою ніколи не зайва', 'Про сусіда теж не забудьте'], transport: ['А ви пам’ятаєте свій маршрут до школи?', 'Передайте за проїзд, будь ласка!'],
    robota: ['Золоті руки завжди в ціні', 'Майстер з драбиною: зараз усе полагодить'], vyplaty: ['На базар і назад. Кравчучка пам’ятає все', 'Бабусю, давайте допоможемо!'], telefony: ['Вам лист! Паперовий, справжній', 'Кому давно не дзвонили? Наберіть'],
    oholoshennia: ['Тримай міцніше, бо полетить!', 'Яка ваша найкраща іграшка з дитинства?'], kalendar: ['Везу розсаду. Що садитимете?', 'Земля любить терплячих'], arkhiv: ['Увага, зараз вилетить пташка!', 'А де лежить ваш старий фотоальбом?'], privacy: ['Клювало зранку. Буде юшка!', 'Є улов! А якого розміру, то секрет'], nema: ['Здається, ми звернули не туди', 'Перепрошую, а де тут центр?'], retsepty: ['Кавуни! Солодкі, херсонські!', 'Постукайте: дзвенить, значить стиглий']};
  const PH = h => h < 5 || h > 21 ? 'night' : h < 9 ? 'morn' : h < 16 ? 'day' : 'eve';
  const HI = {night: 'Тихої ночі, Херсоне!', morn: 'Доброго ранку, Херсоне!', day: 'Доброго дня, Херсоне!', eve: 'Доброго вечора, Херсоне!'};
  /* the sky: top, middle, the edge behind the houses */
  const SK = {d: {morn: ['#a9d2f2', '#d9ecf8', '#ffdfb8'], day: ['#a8d6f7', '#cbe6f9', '#eef7fd'], eve: ['#b9d6ee', '#e9e6ea', '#ffcf9a']}, n: {night: ['#0a0f2a', '#131a42', '#27315f'], morn: ['#10173c', '#2a2c62', '#8d5a72'], day: ['#0d1230', '#19214c', '#27315f'], eve: ['#0e1434', '#251f55', '#7d4766']}};
  SK.d.night = SK.d.eve;

  let t = 0, n = {}, key = '', turn = -1, now = 'day';
  const hide = () => { clearTimeout(t); b.classList.remove('on'); }, say = x => { b.textContent = x; b.classList.add('on'); clearTimeout(t); t = setTimeout(hide, 6000); };
  const draw = () => {
    const th = root.dataset.theme, N = th ? th === 'dark' : matchMedia('(prefers-color-scheme:dark)').matches, h = turn < 0 ? hour() : (N ? [19, 0, 6] : [7, 12, 18])[turn], p = PH(h), k = s.clientHeight / 150, W = Math.round(s.clientWidth / k), q = [N, h, W].join(); if (q === key || !W) return; key = q; now = p; sky._n = N;
    const c = SK[N ? 'n' : 'd'][p]; H.style.background = `linear-gradient(${c[0]},${c[1]} 52%,${c[2]} 94%)`;
    /* the moon and the sun rise on the left and set on the right, so they are never behind the words */
    const f = N ? ((h + 8) % 24) / 15 : (h - 5) / 14, g = Math.min(1, Math.max(0, f)), left = g < .5, y = 42 - 16 * (left ? g : 1 - g) * 2;      /* px: beside the button, above the title, which can be as wide as the screen */
    let o = `<i class="${N ? 'mn' : 'sn'}" data-f="hi" style="${left ? 'left' : 'right'}:max(-7px,calc(50% - 400px));top:${Math.round(y)}px"></i>`;
    if (N) for (let i = 0; i < 26; i++) o += `<i class="hst" style="left:${(i * 61.8 + 4) % 100}%;top:${(i * i * 7 + i * 13 + 5) % 64}%;animation-delay:-${i % 7 * .8}s;--z:${1.4 + i % 3 * .7}px"></i>`;
    else for (let i = 0; i < 3; i++) o += `<i class="hcl" style="top:${[5, 22, 46][i]}%;animation-duration:${[90, 130, 110][i]}s;animation-delay:-${[20, 95, 60][i]}s;--z:${[1, .7, .85][i]}"></i>`;
    sky.innerHTML = o;
    const G = 128, wd = Math.max(1, W / 576), mv = (f, y, w, h, d, at, rev, x) => `<i class="fm${rev ? ' rv' : ''}" data-f="${f}" style="top:${y}px;width:${w}px;height:${h}px;--w:${w}px;animation-duration:${Math.round(d * wd)}s;animation-delay:-${(d * wd * at).toFixed(1)}s;--at:${at}">${x}</i>`;
    const C = N ? ['#7a6488', '#5679a0', '#a0525c', '#64897a', '#a08258'] : ['#7b5a78', '#3f6f96', '#a34a4c', '#5a7f68', '#9a7850'];
    const kid = {c: C[4], h: '#c0504a', b: 1, z: .8}, M = {morn: [{c: C[2], k: 1, w: {x: 6.5, z: .66, c: C[4], h: '#c0504a', b: 1}}, {c: C[1], h: '#2a3350', b: 1}, kid], day: [{c: C[0], k: 1, b: 1}, {c: C[4], h: '#33384c'}, {c: C[2], k: 1, w: {x: 6.5, z: .66, c: C[4], h: '#c0504a'}}], eve: [{c: C[1], h: '#2a3350', w: {x: -6, c: C[2], k: 1}}, {c: C[3], h: '#5a3a2e', dog: 1}, {c: C[0], k: 1}]}[p];
    let m = '';
    if (p === 'night') m = mv('cat', G - 11, 30, 18, 46, .52, 0, `<svg viewBox="0 0 30 18" width="30" height="18"><g fill="${N ? '#c98a4e' : '#b87434'}"><path d="M7 8q6 -2.500 12 -.5q1 -4.500 2 -6l1.500 2h2l1.500 -2q1.500 3 .5 5.500q-1.500 2 -3.500 2q-1 4 -4 4.500q-6 1 -11 0q-3 -1.500 -1 -5.500z"/><path d="M8 9q-5 -1 -4.500 -7" fill="none" stroke="${N ? '#c98a4e' : '#b87434'}" stroke-width="1.800" stroke-linecap="round"/></g><g stroke="${N ? '#a86f3a' : '#96602c'}" stroke-width="1.900" stroke-linecap="round"><path class="fla" d="M9 12v4.500"/><path class="flb" d="M11 12v4.500"/><path class="fla" d="M18 12v4.500"/><path class="flb" d="M20 12v4.500"/></g></svg>`.replace(/(\d?\.\d)00/g, '$1'));
    else {
      const x = (CAST[page] || CAST.misto)(N, C, N); m = mv('trol', G - 31, 92, 41, 20, .62, 0, fsBus(1, N, N)) + mv(CAST[page] ? page : 'misto', G + 7 - x[1], x[0], x[1], x[2], .3, page === 'transport' ? 1 : 0, x[3]);
      for (let i = 0, c = Math.min(9, Math.round(3 * wd)); i < c; i++) m += mv('man', G - 14, 34, 23, 74 + i * 7 % 19, (i * .37 + .12) % 1, i % 2, fsMan({z: 1.4, ...M[i % 3]}, N));
      if (!N) m += mv('', 34, 34, 20, 40, .2, 0, `<svg viewBox="0 0 34 20" width="34" height="20"><path d="M2 10q5 -6 8 0q4 -6 9 -1M20 15q3.500 -4 6 0q3 -4 6 -.5" fill="none" stroke="#fff" stroke-width="1.700" stroke-linecap="round"/></svg>`.replace(/(\d\.\d)00/g, '$1'));
    }
    l.style.width = W + 'px'; l.style.setProperty('--W', W + 'px'); l.innerHTML = headTree(W, G, N, N, C) + m;
  };
  draw(); setInterval(draw, 6e4);
  addEventListener('resize', () => { clearTimeout(draw.t); draw.t = setTimeout(draw, 200); });
  new MutationObserver(draw).observe(root, {attributes: true, attributeFilter: ['data-theme', 'class']});
  document.addEventListener('click', e => { const m = !e.target.closest('a') && H.contains(e.target) && sky.querySelector('[data-f]').getBoundingClientRect(); if (m && Math.abs(e.clientX - m.left - 22) < 28 && Math.abs(e.clientY - m.top - 22) < 28) { /* a tap on the moon or the sun: the next time of the day */ const o = sky._n ? ['eve', 'night', 'morn'] : ['morn', 'day', 'eve']; turn = (o.indexOf(now) + 1) % 3; draw(); say(HI[now]); } else if (!s.contains(e.target)) hide(); });
  s.addEventListener('click', e => {
    const R = s.getBoundingClientRect(), f = e.target.closest('[data-f]'), k = R.height / 150, u = (e.clientX - R.left - R.width / 2) / k;
    if (b.classList.contains('on') && !f && e.clientY - R.top < R.height * .42) return hide();
    const z = f && f.dataset.f || headZone(u), q = SAY[z]; n[z] = (n[z] || 0) + 1; say(q[(n[z] - 1) % q.length]);
    s.querySelectorAll('.hgl').forEach(x => x.remove()); const g = el('hgl', s, 'i'); g.style.left = e.clientX - R.left + 'px'; g.style.top = e.clientY - R.top + 'px';
  });
  if (window.IntersectionObserver) new IntersectionObserver(e => { const q = !e[e.length - 1].isIntersecting; l.classList.toggle('stop', q); sky.classList.toggle('stop', q); }).observe(s);
  try { if (sessionStorage.getItem('gpv-hi') !== page) { sessionStorage.setItem('gpv-hi', page); say(HI[PH(hour())].replace(', Херсоне', '') + (window.XMAS ? ' Торкніться ялинки' : ' Торкніться міста')); } } catch (e) {}
})();
