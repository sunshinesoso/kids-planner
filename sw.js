/* 우리 아이 플래너 — 오프라인 캐시 (PWA) */
const CACHE = 'kids-planner-v1.5.0';
const CORE = [
  './',
  './index.html',
  './manifest.json',
  './css/app.css',
  './css/kid-rpg.css',
  './css/hanja.css',
  './js/data.js',
  './js/hanja-data.js',
  './js/hanja-strokes.js',
  './js/store.js',
  './js/ui.js',
  './js/hanja-writer.js',
  './js/views-kid.js',
  './js/views-hanja.js',
  './js/views-parent.js',
  './js/app.js',
  './img/boy.png',
  './img/hj-world.svg',
  './img/girl.png',
  './img/login_scene.jpg',
  './img/stage_clean.jpg',
  './img/kid-world.svg',
  './img/pick_boy.jpg',
  './img/pick_girl.jpg',
  './icons/icon-192.png',
  './icons/icon-512.png'
];
const SPRITES = ['armor','bow','box','boy','bunny','cape','cape_purple','chest','cloud','crown','diamond','girl','goggles','grass','hourglass','netherite','pickaxe','staff','sword','tree','wings','wolf']
  .map(n => './sprites/' + n + '.svg');

self.addEventListener('install', (e) => {
  e.waitUntil(caches.open(CACHE).then((c) => c.addAll(CORE.concat(SPRITES))).then(() => self.skipWaiting()));
});

self.addEventListener('activate', (e) => {
  e.waitUntil(caches.keys().then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k)))).then(() => self.clients.claim()));
});

self.addEventListener('fetch', (e) => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (url.origin !== location.origin) return; /* Firebase·Gemini 등 외부 요청은 그대로 */
  if (req.mode === 'navigate') {
    e.respondWith(
      fetch(req).then((res) => {
        const copy = res.clone();
        caches.open(CACHE).then((c) => c.put('./index.html', copy));
        return res;
      }).catch(() => caches.match('./index.html'))
    );
    return;
  }
  e.respondWith(
    caches.match(req).then((hit) => hit || fetch(req).then((res) => {
      const copy = res.clone();
      caches.open(CACHE).then((c) => c.put(req, copy));
      return res;
    }).catch(() => hit))
  );
});
