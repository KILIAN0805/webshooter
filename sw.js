// Offline-Speicher fuer die Webshooter-Seite.
// Seite und Modelle: zuerst Netz (immer aktuell), ohne Netz aus dem Speicher.
// three.js vom CDN: aus dem Speicher (aendert sich nie). Firebase: nie speichern.
const C = 'webshooter-v12';
const CDN = [
  'https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js',
  'https://cdn.jsdelivr.net/npm/three@0.128.0/examples/js/controls/OrbitControls.js',
  'https://cdn.jsdelivr.net/npm/three@0.128.0/examples/js/loaders/STLLoader.js',
  'https://cdn.jsdelivr.net/npm/three@0.128.0/examples/js/loaders/OBJLoader.js',
  'https://cdn.jsdelivr.net/npm/three@0.128.0/examples/js/loaders/GLTFLoader.js'
];
self.addEventListener('install', e => {
  e.waitUntil((async () => {
    const c = await caches.open(C);
    await c.addAll(['./', 'index.html', 'modelle/liste.json', 'manifest.webmanifest', 'icon-192.png', ]).catch(() => {});
    for (const u of CDN) { try { const res = await fetch(new Request(u, { mode: 'no-cors' })); await c.put(u, res); } catch (x) {} }
    try {
      const l = await (await fetch('modelle/liste.json', { cache: 'no-store' })).json();
      for (const m of l) { try { await c.add(m.file); } catch (x) {} }
    } catch (x) {}
    self.skipWaiting();
  })());
});
self.addEventListener('activate', e => {
  e.waitUntil((async () => {
    for (const k of await caches.keys()) if (k.startsWith('webshooter-') && k !== C) await caches.delete(k);
    await self.clients.claim();
  })());
});
self.addEventListener('fetch', e => {
  const r = e.request; if (r.method !== 'GET') return;
  const u = new URL(r.url);
  if (u.hostname.includes('firebase') || u.hostname.includes('googleapis.com') && !u.hostname.startsWith('fonts')) return;
  if (u.hostname.includes('api.github.com')) return;
  if (u.origin !== location.origin) {
    e.respondWith(caches.match(r).then(h => h || fetch(r).then(res => { const cl = res.clone(); caches.open(C).then(c => c.put(r, cl)); return res; })));
    return;
  }
  if (/\.(usdz|zip|step|stl|3mf|obj)$/i.test(u.pathname)) return;   // grosse Downloads nicht speichern
  e.respondWith(fetch(r, { cache: 'no-cache' }).then(res => {
    if (res.ok) { const cl = res.clone(); caches.open(C).then(c => c.put(r, cl)); }
    return res;
  }).catch(() => caches.match(r, { ignoreSearch: true }).then(h => h || caches.match('index.html'))));
});
