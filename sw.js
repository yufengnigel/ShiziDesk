const VERSION = "42fefe4167603433", SHELL = ["index.html","icon.png","scan.svg","notices.txt","assets/index-CN6UlJQ1.css","assets/index-DlzjyxFW.js"];
// Scope the cache: github.io shares one origin across projects by the same owner.
const base = new URL(self.registration.scope)
const prefix = 'shizidesk:' + base.pathname + ':'
const id = prefix + VERSION
self.addEventListener('install', (event) => {
  event.waitUntil(caches.open(id).then((cache) => cache.addAll(SHELL)))
})
self.addEventListener('activate', (event) => {
  event.waitUntil(
    (async () => {
      for (const key of await caches.keys()) {
        if (key.startsWith(prefix) && key !== id) await caches.delete(key)
      }
      await self.clients.claim()
    })()
  )
})
self.addEventListener('fetch', (event) => {
  const { request } = event
  const url = new URL(request.url)
  if (request.method !== 'GET' || url.origin !== base.origin || !url.pathname.startsWith(base.pathname))
    return
  const path = url.pathname.slice(base.pathname.length) || 'index.html'
  if (!SHELL.includes(path) && !/^engine\/[\w.\-]+\.(mjs|json|wasm|onnx)$/.test(path)) return
  event.respondWith(
    (async () => {
      const cache = await caches.open(id)
      const key = new URL(path, base).href
      const hit = await cache.match(key)
      if (hit) return hit
      const response = await fetch(request)
      if (response.ok && response.status === 200 && !response.redirected) {
        try {
          await cache.put(key, response.clone())
        } catch {
          /* A full cache must not block recognition. */
        }
      }
      return response
    })()
  )
})
