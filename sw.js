// Atlas Explorers: High Seas offline support.
// Change VERSION whenever you upload a new index.html so phones pick up the update.
const VERSION = "highseas-v2";
const CORE = [
  "./",
  "index.html",
  "manifest.json",
  "icon-192.png",
  "icon-512.png",
  "icon-maskable-512.png",
  "apple-touch-icon.png",
  "favicon-32.png",
  "icon.svg"
];

// Download fresh copies (skipping the browser's own short-term cache) so an update is really new.
self.addEventListener("install", event => {
  event.waitUntil(
    caches.open(VERSION)
      // Save each file on its own, so one missing icon can't stop the game installing or working offline.
      .then(cache => Promise.all(CORE.map(u =>
        fetch(new Request(u, { cache: "reload" }))
          .then(res => { if (res.ok) return cache.put(u, res); })
          .catch(() => {}))))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", event => {
  event.waitUntil(
    caches.keys()
      // Atlas Explorers shares this website and its cache storage: only ever delete High Seas' own old caches
      .then(keys => Promise.all(keys.filter(k => k.startsWith("highseas-") && k !== VERSION).map(k => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

// Serve from the cache first so the game opens instantly and offline,
// then refresh the cached copy in the background when online.
self.addEventListener("fetch", event => {
  const req = event.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  // The "Check for updates" button always asks the website directly.
  // The admin page is never cached (and never swapped for the game).
  if (url.pathname.endsWith("/sw.js") || url.pathname.endsWith("/cloud.json") || url.pathname.endsWith("/admin.html")) return;
  // other pages and documents on the site (privacy policy, licence notices) open as themselves, never as the game
  if (req.mode === "navigate" && /\.(html|txt|md)$/i.test(url.pathname) && !/\/index\.html$/i.test(url.pathname)) return;
  const isFont = url.hostname === "fonts.googleapis.com" || url.hostname === "fonts.gstatic.com";
  if (url.origin !== self.location.origin && !isFont) return;

  event.respondWith(
    caches.open(VERSION).then(async cache => {
      const key = req.mode === "navigate" ? "index.html" : req;
      const cached = await cache.match(key, { ignoreSearch: req.mode === "navigate" });
      const network = fetch(req)
        .then(res => {
          if (res && (res.ok || res.type === "opaque")) cache.put(key, res.clone());
          return res;
        })
        .catch(() => cached);
      return cached || network;
    })
  );
});
