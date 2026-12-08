/* Service worker KryptoPortfela: aplikacja działa offline,
 * a nowa wersja instaluje się w tle i czeka na potwierdzenie użytkownika.
 * Przy każdej zmianie plików aplikacji podnieś VERSION (razem z APP_VERSION w js/core.js). */
const VERSION = '3.1.0';
const SHELL_CACHE = 'kryptoportfel-shell-' + VERSION;
const IMG_CACHE = 'kryptoportfel-img';
const SHELL = [
  './', './index.html', './style.css', './manifest.webmanifest',
  './js/vendor/qrcode.js', './js/vendor/wallet-lib.js', './js/core.js', './js/portfolio.js', './js/trade.js', './js/wallets.js',
  './js/account.js', './js/exchange.js', './js/mywallet.js', './js/main.js',
  './icons/icon.svg', './icons/icon-192.png', './icons/icon-512.png',
];

self.addEventListener('install', (e) => {
  e.waitUntil(caches.open(SHELL_CACHE).then((c) => c.addAll(SHELL)));
});

self.addEventListener('activate', (e) => {
  e.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => k.startsWith('kryptoportfel-shell-') && k !== SHELL_CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim()),
  );
});

self.addEventListener('message', (e) => {
  if (e.data === 'skipWaiting') self.skipWaiting();
});

self.addEventListener('fetch', (e) => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);

  // pliki aplikacji: najpierw z pamięci (działa offline)
  if (url.origin === self.location.origin && url.pathname.includes('/api/')) return; // konta i giełda – zawsze sieć
  if (url.origin === self.location.origin) {
    e.respondWith(
      caches.match(req, { ignoreSearch: req.mode === 'navigate' }).then((hit) => hit || fetch(req)),
    );
    return;
  }
  // logotypy monet: zapamiętaj, żeby były widoczne offline
  if (req.destination === 'image') {
    e.respondWith(
      caches.open(IMG_CACHE).then(async (c) => {
        const hit = await c.match(req);
        if (hit) return hit;
        const res = await fetch(req);
        if (res.ok || res.type === 'opaque') c.put(req, res.clone());
        return res;
      }),
    );
  }
  // zapytania do API idą zawsze do sieci (ostatnie kursy aplikacja trzyma sama)
});
