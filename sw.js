// Offline support: always try the network first (bypassing the browser cache),
// fall back to the last saved copy when there is no internet, the server fails,
// or — for the page itself — the network is too slow (mobile internet during an outage):
// after SLOW ms the saved page opens, and the fresh one is still saved for the next time. «Too slow» means the whole page
// (250 KB), not its first byte: on a weak connection the first byte is quick and the rest takes 5 to 10 seconds (01.01.2027).
// The data files are never swapped for old ones because of slowness: the page asks for them itself.
const C = 'grafik-v199';
const DATA = './data.json';
const SLOW = 1500;
self.addEventListener('install', e => {
  e.waitUntil(caches.open(C).then(c => c.addAll(['./', DATA, './manifest.webmanifest', './icon-192.png'])));
  self.skipWaiting();
});
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== C).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});
self.addEventListener('fetch', e => {
  const u = new URL(e.request.url);
  if (e.request.method !== 'GET' || u.origin !== location.origin) return;
  const key = u.pathname.endsWith('/data.json') ? DATA : (e.request.mode === 'navigate' && !/\/(privacy|misto|misto-arkhiv|voda|transport|robota|vyplaty|telefony|oholoshennia|retsepty|taryfy|teplo|haz|svitlo|lift|kalendar)\.html$|\/cherha\//.test(u.pathname) ? './' : u.pathname);
  const saved = () => caches.match(key, { ignoreSearch: true });
  // the neighbours' words are about this minute: an old copy would pass for a new one (02.01.2027); the page keeps its own with the time
  if (u.pathname.endsWith('/reports.json')) { e.respondWith(fetch(new Request(u.href, { cache: 'no-store', credentials: 'same-origin' }))); return; }
  const net = fetch(new Request(u.href, { cache: 'no-cache', credentials: 'same-origin' })).then(r => {
    if (r.ok) { const cp = r.clone(); e.waitUntil(caches.open(C).then(c => c.put(key, cp)).catch(() => {})); }
    return r;
  });
  const answer = net.then(r => r.status >= 500 ? saved().then(c => c || r) : r, () => saved().then(c => c || Response.error()));
  if (e.request.mode !== 'navigate') { e.respondWith(answer); return; }
  e.waitUntil(answer.catch(() => {}));       // keep downloading after the saved page is shown
  const whole = answer.then(r => r.clone().arrayBuffer().then(() => r));
  const late = new Promise(ok => setTimeout(ok, SLOW)).then(saved);
  e.respondWith(saved().then(c => c ? Promise.race([whole.catch(() => c), late.then(s => s || c)]) : answer));
});
