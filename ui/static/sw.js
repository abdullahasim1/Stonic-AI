// =========================================================
// STONIC AI - SERVICE WORKER (PWA)
// =========================================================

const CACHE_NAME = "stonic-ai-v1";
const STATIC_ASSETS = [
  "/",
  "/static/css/style.css",
  "/static/js/dashboard.js",
  "/static/js/modules/state.js",
  "/static/js/modules/chat_terminal.js",
  "/static/js/modules/websocket.js",
  "/static/js/modules/voice_assistant.js",
  "/static/js/modules/phone_control.js",
  "/static/js/modules/camera_control.js",
  "/static/manifest.json",
  "/static/assets/icon-192.png",
  "/static/assets/icon-512.png",
];

// Install - cache static assets
self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => {
      console.log("[SW] Caching static assets");
      return cache.addAll(STATIC_ASSETS);
    })
  );
  self.skipWaiting();
});

// Activate - clean old caches
self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys().then((keys) => {
      return Promise.all(
        keys.filter((key) => key !== CACHE_NAME).map((key) => caches.delete(key))
      );
    })
  );
  self.clients.claim();
});

// Fetch - network first, fallback to cache
self.addEventListener("fetch", (event) => {
  const { request } = event;

  // Skip non-GET requests
  if (request.method !== "GET") return;

  // Skip API calls and WebSocket
  if (request.url.includes("/api/") || request.url.includes("/ws")) return;

  event.respondWith(
    fetch(request)
      .then((response) => {
        // Clone and cache successful responses
        if (response.status === 200) {
          const responseClone = response.clone();
          caches.open(CACHE_NAME).then((cache) => {
            cache.put(request, responseClone);
          });
        }
        return response;
      })
      .catch(() => {
        // Fallback to cache
        return caches.match(request).then((cached) => {
          return cached || new Response("Offline", { status: 503 });
        });
      })
  );
});

// Push notifications
self.addEventListener("push", (event) => {
  const data = event.data ? event.data.json() : {};
  const title = data.title || "Stonic AI";
  const body = data.body || "Stonic is thinking of you...";
  const icon = "/static/assets/icon-192.png";

  event.waitUntil(
    self.registration.showNotification(title, {
      body,
      icon,
      badge: icon,
      vibrate: [100, 50, 100],
      data: data.url || "/",
    })
  );
});

// Notification click
self.addEventListener("notificationclick", (event) => {
  event.notification.close();
  event.waitUntil(
    clients.matchAll({ type: "window" }).then((clientList) => {
      if (clientList.length > 0) {
        clientList[0].focus();
      } else {
        clients.openWindow(event.notification.data || "/");
      }
    })
  );
});
