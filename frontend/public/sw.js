// Ücretsiz sunucu uykudan 15 saniye ve üstünde uyanıyor. Site bu sırada tarayıcıdaki kopyadan açılır.
const CACHE = 'sinav-asistani-v24';
const SHELL = '/';
const WAIT_MS = 1500;

const assetsIn = (html) => [...html.matchAll(/\/assets\/[^"']+/g)].map((m) => m[0]);

// Sunucu uyanırken barındırıcı kendi bekleme sayfasını gönderebilir; yalnızca bizim sayfamız saklanır.
async function freshShell(request) {
  const response = await fetch(request);
  const html = await response.clone().text();
  if (!response.ok || !html.includes('id="root"')) throw new Error('not the app');
  return { response, html };
}

async function saveShell({ response, html }) {
  const cache = await caches.open(CACHE);
  const wanted = assetsIn(html);
  const old = await cache.match(SHELL);
  // Yeni sayfa ancak bütün dosyaları hazırsa saklanır, yarım sürüm kalmaz.
  await Promise.all(wanted.map(async (url) => (await cache.match(url)) || cache.add(url)));
  if (old && (await old.text()) !== html) {
    const keep = new Set(wanted);
    for (const request of await cache.keys()) {
      const { pathname } = new URL(request.url);
      if (pathname.startsWith('/assets/') && !keep.has(pathname)) await cache.delete(request);
    }
  }
  await cache.put(SHELL, response);
}

async function openPage(event) {
  const network = freshShell(event.request);
  const copy = network.then(({ response, html }) => ({ response: response.clone(), html }));
  event.waitUntil(copy.then(saveShell).catch(() => {}));
  const cached = await (await caches.open(CACHE)).match(SHELL);
  if (!cached) return network.then((n) => n.response).catch(() => fetch(event.request));
  const late = new Promise((resolve) => { setTimeout(() => resolve(cached), WAIT_MS); });
  return Promise.race([network.then((n) => n.response).catch(() => cached), late]);
}

// Dosya adları içeriğe göre değişir, bu yüzden saklanan dosya hep günceldir.
async function openAsset(request) {
  const cache = await caches.open(CACHE);
  const cached = await cache.match(request);
  if (cached) return cached;
  const response = await fetch(request);
  if (response.ok) await cache.put(request, response.clone());
  return response;
}

self.addEventListener('install', (event) => {
  self.skipWaiting();
  event.waitUntil(freshShell(SHELL).then(saveShell).catch(() => {}));
});

self.addEventListener('activate', (event) => {
  event.waitUntil((async () => {
    for (const key of await caches.keys()) if (key !== CACHE) await caches.delete(key);
    await self.clients.claim();
  })());
});

self.addEventListener('fetch', (event) => {
  const { request } = event;
  const url = new URL(request.url);
  if (request.method !== 'GET' || url.origin !== self.location.origin) return;
  if (request.mode === 'navigate' && url.pathname === '/') event.respondWith(openPage(event));
  else if (url.pathname.startsWith('/assets/')) event.respondWith(openAsset(request));
});
