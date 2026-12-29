// Offline copy of the whole game. FILES and VERSION are filled in by the build (see vite.config.ts).
const FILES = __FILES__
const VERSION = '__VERSION__'
const PREFIX = `moonlit-atelier:${self.registration.scope}:`
const CACHE = PREFIX + VERSION
const LIST = new URL('__files.json', self.registration.scope).href
const at = (path) => new URL(path, self.registration.scope).href

/** Files that did not change since the last version are taken from it instead of being downloaded again. */
async function lastVersion() {
  for (const key of await caches.keys()) {
    if (!key.startsWith(PREFIX) || key === CACHE) continue
    const cache = await caches.open(key)
    const list = await cache.match(LIST)
    if (list) return { cache, files: await list.json() }
  }
}

async function fill() {
  const cache = await caches.open(CACHE)
  const old = await lastVersion()
  const queue = Object.entries(FILES)
  const worker = async () => {
    for (let next = queue.shift(); next; next = queue.shift()) {
      const [path, hash] = next
      const url = at(path)
      if (await cache.match(url)) continue
      let res = old && old.files[path] === hash ? await old.cache.match(url) : undefined
      if (!res) {
        res = await fetch(url, { cache: 'no-cache' })
        if (!res.ok) throw new Error(`${res.status} ${path}`)
      }
      await cache.put(url, res)
    }
  }
  await Promise.all(Array.from({ length: 5 }, worker))
  await cache.put(LIST, new Response(JSON.stringify(FILES)))
}

self.addEventListener('install', (e) => e.waitUntil(fill()))
self.addEventListener('activate', (e) => e.waitUntil((async () => {
  for (const key of await caches.keys()) if (key.startsWith(PREFIX) && key !== CACHE) await caches.delete(key)
  await self.clients.claim()
})()))
self.addEventListener('message', (e) => { if (e.data === 'use-new-version') self.skipWaiting() })
self.addEventListener('fetch', (e) => {
  const { request } = e
  if (request.method !== 'GET' || !request.url.startsWith(self.registration.scope)) return
  e.respondWith((async () => {
    const cache = await caches.open(CACHE)
    const hit = await cache.match(request.mode === 'navigate' ? at('./') : request, { ignoreVary: true })
    return hit ?? fetch(request)
  })())
})
