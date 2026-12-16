// Service worker minimum: cuma untuk syarat install PWA + cache aset statik (font/ikon).
// SENGAJA tak cache "/" (index.html, no-store) dan "/api/*": status aircond mesti
// sentiasa live, dan JS lama tersangkut dalam cache pernah jadi bug (lihat PROGRESS.md).
const CACHE = "aircond-static-v1";

self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", (e) => {
  e.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (e) => {
  const url = new URL(e.request.url);
  const isAsset = e.request.method === "GET" && url.origin === location.origin &&
    (url.pathname.startsWith("/static/fonts/") || url.pathname.startsWith("/static/icons/"));
  if (!isAsset) return;  // selebihnya terus ke rangkaian
  e.respondWith(
    caches.match(e.request).then((hit) => hit || fetch(e.request).then((res) => {
      const copy = res.clone();
      caches.open(CACHE).then((c) => c.put(e.request, copy));
      return res;
    }))
  );
});
