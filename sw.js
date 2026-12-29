// Offline support: always try the network first (bypassing the browser cache),
// fall back to the last saved copy only when there is no internet.
const C = 'grafik-v189';
const DATA = './data.json';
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
  const key = u.pathname.endsWith('/data.json') ? DATA : (e.request.mode === 'navigate' && !/\/(privacy|misto)\.html$/.test(u.pathname) ? './' : u.pathname);
  e.respondWith(
    fetch(new Request(u.href, { cache: 'no-cache', credentials: 'same-origin' })).then(r => {
      if (r.ok) { const cp = r.clone(); caches.open(C).then(c => c.put(key, cp)); }
      return r;
    }).catch(() => caches.match(key, { ignoreSearch: true }))
  );
});
