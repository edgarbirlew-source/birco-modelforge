// ModelForge service worker: pages always come from the network; models and photos are cached after the first load.
const CACHE = 'mf-assets-v2';
self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', e => e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== CACHE).map(k => caches.delete(k)))).then(() => self.clients.claim())));
self.addEventListener('fetch', e => {
  const u = new URL(e.request.url);
  if (e.request.method !== 'GET' || u.origin !== location.origin || !/^\/(generator|workbench|models)\/(m|img|data)\//.test(u.pathname)) return;
  e.respondWith(caches.open(CACHE).then(async c => {
    const hit = await c.match(e.request); if (hit) return hit;
    const r = await fetch(e.request); if (r.ok && !r.redirected) c.put(e.request, r.clone()); return r;
  }));
});
