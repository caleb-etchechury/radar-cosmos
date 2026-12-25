const C = 'radar-3', B = ['./', 'app.js', 'juicio.js', 'veredicto.js', 'manifest.webmanifest', 'i192.png'];
addEventListener('install', e => e.waitUntil(caches.open(C).then(c => c.addAll(B)).then(() => skipWaiting())));
addEventListener('activate', e => e.waitUntil(caches.keys().then(k => Promise.all(k.filter(x => x != C).map(x => caches.delete(x)))).then(() => clients.claim())));
// primero internet; si no hay, lo último que se guardó
addEventListener('fetch', e => { const u = new URL(e.request.url); if (e.request.method != 'GET' || u.origin != location.origin) return; const k = u.origin + u.pathname; e.respondWith(fetch(e.request, { cache: 'no-cache' }).then(r => { if (r.ok) { const d = r.clone(); caches.open(C).then(c => c.put(k, d)) } return r }).catch(() => caches.match(k).then(r => r || Response.error()))) });
