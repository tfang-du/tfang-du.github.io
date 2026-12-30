// An earlier site at this address installed a service worker that kept copies of
// its pages. Browsers that still have it fetch this file as its update. This
// version clears those copies, removes itself and reloads the open pages.
// No page on this site registers a service worker. Keep this file in place.
self.addEventListener("install", () => self.skipWaiting());

self.addEventListener("activate", (event) => {
  event.waitUntil((async () => {
    for (const key of await caches.keys()) await caches.delete(key);
    await self.clients.claim();
    const pages = await self.clients.matchAll({ type: "window" });
    await self.registration.unregister();
    for (const page of pages) {
      // Refresh the browser's own cache first, so the reload can't bring back an
      // old page that would register the worker again.
      await fetch(page.url, { cache: "reload" }).catch(() => {});
      page.navigate(page.url).catch(() => {});
    }
  })());
});
