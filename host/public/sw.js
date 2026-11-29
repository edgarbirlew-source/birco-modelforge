// ModelForge service worker, v5.
// Network first for everything: pages, scripts, lists and models always come from the server when the phone is online,
// so a new deploy shows on the next load. The cache is only a fallback for when the phone is offline.
// Old caches (mf-assets-v2 and earlier, which served models cache-first) are deleted on activate.
const CACHE = 'mf-v5';
self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', e => e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== CACHE).map(k => caches.delete(k)))).then(() => self.clients.claim())));
self.addEventListener('fetch', e => {
  const r = e.request, u = new URL(r.url);
  if (r.method !== 'GET' || u.origin !== location.origin || /^\/(api|login|logout|oauth|owner-review|\.well-known)(\/|$)/.test(u.pathname)) return;
  // ask the server every time (cheap: unchanged files answer 304), so a copy the phone kept in its own cache is never used instead
  const net = r.mode === 'navigate' || u.pathname.startsWith('/vendor/') ? r : new Request(r, { cache: 'no-cache' });
  e.respondWith(fetch(net).then(res => {
    if (res.ok && !res.redirected && res.type === 'basic' && !/\bno-store\b/i.test(res.headers.get('Cache-Control') || '')) { const copy = res.clone(); e.waitUntil(caches.open(CACHE).then(c => c.put(r, copy)).catch(() => {})); }
    return res;
  }).catch(async err => { const hit = await caches.match(r); if (hit) return hit; throw err; }));
});
