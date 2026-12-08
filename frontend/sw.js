const CACHE_NAME = "ektheto-v50";
const APP_SHELL = [
  "/",
  "/index.html",
  "/styles.css",
  "/app.js",
  "/manifest.json",
  "/config.js",
  "/assets/ektheto-mascot-teach.png",
  "/assets/ektheto-mascot-celebrate.png",
  "/assets/ektheto-mascot-study.png",
  "/assets/ektheto-mascot-think.png",
  "/assets/ektheto-mascot-support.png",
  "/assets/ektheto-mascot-angola.png",
  "/assets/ektheto-mascot-trust.png",
  "/assets/zip-cover-art.jpg",
  "/assets/zip-slide-verify.jpg",
  "/assets/zip-slide-investigate.jpg",
  "/assets/zip-slide-session.jpg",
  "/assets/zip-wordmark.png",
  "/assets/world-map.svg",
  "/assets/icon-192.png",
  "/assets/icon-512.png",
];

async function precache() {
  const cache = await caches.open(CACHE_NAME);
  // A single missing asset must not abort the whole installation, otherwise
  // the app loses offline support entirely.
  await Promise.all(
    APP_SHELL.map((asset) =>
      cache.add(new Request(asset, { cache: "reload" })).catch(() => undefined)
    )
  );
}

self.addEventListener("install", (event) => {
  event.waitUntil(precache().then(() => self.skipWaiting()));
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches
      .keys()
      .then((keys) => Promise.all(keys.filter((key) => key !== CACHE_NAME).map((key) => caches.delete(key))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (event) => {
  const request = event.request;
  if (request.method !== "GET") return;

  const url = new URL(request.url);
  if (url.origin !== self.location.origin) return;
  if (url.pathname.startsWith("/api/")) return;

  if (url.pathname === "/config.js") {
    event.respondWith(
      fetch(request, { cache: "no-store" })
        .then(async (response) => {
          if (response.ok) await (await caches.open(CACHE_NAME)).put(request, response.clone());
          return response;
        })
        .catch(async () => (await caches.match(request)) || new Response("window.EKTHETO_API_BASE_URL = '';", {
          status: 200,
          headers: { "Content-Type": "application/javascript; charset=utf-8" },
        }))
    );
    return;
  }

  // Fetch the application shell from the server first so users receive fixes
  // after a refresh; keep the cached copy available for offline use.
  if (["/app.js", "/styles.css"].includes(url.pathname)) {
    event.respondWith(
      fetch(request)
        .then((response) => {
          if (response.ok) {
            const copy = response.clone();
            caches.open(CACHE_NAME).then((cache) => cache.put(request, copy));
          }
          return response;
        })
        .catch(async () => (await caches.match(request)) || Response.error())
    );
    return;
  }

  if (request.mode === "navigate") {
    event.respondWith(
      fetch(request)
        .then((response) => {
          const copy = response.clone();
          caches.open(CACHE_NAME).then((cache) => cache.put("/index.html", copy));
          return response;
        })
        .catch(async () => (await caches.match("/index.html")) || (await caches.match("/")) || Response.error())
    );
    return;
  }

  event.respondWith(
    caches.match(request).then((cached) => {
      if (cached) return cached;
      return fetch(request)
        .then((response) => {
          if (response.ok) {
            const copy = response.clone();
            caches.open(CACHE_NAME).then((cache) => cache.put(request, copy));
          }
          return response;
        })
        .catch(() => cached || Response.error());
    })
  );
});
