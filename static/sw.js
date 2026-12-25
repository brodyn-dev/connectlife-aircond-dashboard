// Minimal service worker: only to satisfy PWA install and cache static assets (fonts/icons).
// It deliberately does NOT cache "/" (index.html, no-store) or "/api/*": air conditioner
// status must always be live, and stale JS stuck in a cache has been a bug before (see PROGRESS.md).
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
      if (res.ok && !res.redirected) {  // never keep a login page or an error in place of an asset
        const copy = res.clone();
        caches.open(CACHE).then((c) => c.put(e.request, copy));
      }
      return res;
    }))
  );
});
