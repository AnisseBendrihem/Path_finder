/* PathFinder hors ligne : on sert toujours la version du reseau quand il repond,
   et la derniere copie connue sinon. Les chemins deja calcules restent dans le navigateur. */
const CACHE = "pathfinder-1";

self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", e => e.waitUntil(
    caches.keys().then(keys => Promise.all(keys.filter(k => k !== CACHE).map(k => caches.delete(k)))).then(() => self.clients.claim())
));

self.addEventListener("fetch", e => {
    const url = new URL(e.request.url);
    if (e.request.method !== "GET" || url.origin !== location.origin) return;
    // la connexion 42 et le profil lu sur l'intra ne passent jamais par le cache
    if (url.pathname.startsWith("/auth/") || url.pathname === "/api/me" || url.pathname === "/api/auth") return;
    e.respondWith(
        fetch(e.request).then(r => {
            if (r.ok) { const copy = r.clone(); caches.open(CACHE).then(c => c.put(e.request, copy)); }
            return r;
        }).catch(() => caches.match(e.request).then(r => r || Response.error()))
    );
});
