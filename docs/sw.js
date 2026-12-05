const CACHE_NAME = 'zpevnik-v1';

const ASSETS_TO_CACHE = [
  './',
  './index.html',
  './style.css',
  './zpevnikHT.js',
  './songs.json',
  './manifest.json',
  './icons/icon-192.png',
  './icons/icon-512.png'
];

// 1. Instalace: stažení všech souborů do mezipaměti telefonu
self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => cache.addAll(ASSETS_TO_CACHE))
  );
  // Okamžitá aktivace nové verze bez čekání na zavření všech karet
  self.skipWaiting();
});

// 2. Aktivace: smazání starých verzí cache po aktualizaci zpěvníku
self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(
        keys
          .filter((key) => key !== CACHE_NAME)
          .map((key) => caches.delete(key))
      )
    )
  );
  self.clients.claim();
});

// 3. Obsluha požadavků (strategie Cache-First pro okamžitý start bez signálu)
self.addEventListener('fetch', (event) => {
  event.respondWith(
    caches.match(event.request).then((cachedResponse) => {
      return cachedResponse || fetch(event.request);
    })
  );
});