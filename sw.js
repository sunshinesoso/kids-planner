/* 우리 아이 플래너 — 오프라인 캐시 (PWA) */
const CACHE = 'kids-planner-v1.10.0';
const CORE = [
  './',
  './index.html',
  './manifest.json',
  './css/app.css',
  './css/kid-rpg.css',
  './css/kid-home.css',
  './css/hanja.css',
  './css/hj-world.css',
  './css/char.css',
  './css/login.css',
  './fonts/Jua-Regular.subset.woff2',
  './fonts/BlackHanSans-Regular.subset.woff2',
  './fonts/GmarketSansMedium.subset.woff2',
  './fonts/GmarketSansBold.subset.woff2',
  './js/data.js',
  './js/gen.js',
  './js/hanja-data.js',
  './js/hanja-strokes.js',
  './js/store.js',
  './js/ui.js',
  './js/hanja-writer.js',
  './js/views-kid.js',
  './js/views-hanja.js',
  './js/hj-world.js',
  './js/views-parent.js',
  './js/char-renderer.js',
  './js/app.js',
  './img/boy.png',
  './img/hj-world.svg',
  './img/hj/bg-world.jpg',
  './img/hj/bg-brick.jpg',
  './img/hj/fg-grass.webp',
  './img/hj/fg-torch.webp',
  './img/hj/banner-title.webp',
  './img/hj/card-today.webp',
  './img/hj/card-main.webp',
  './img/hj/card-more.webp',
  './img/girl.png',
  './img/login_scene.jpg',
  './img/stage_clean.jpg',
  './img/kid-world.svg',
  './img/pick_boy.jpg',
  './img/pick_girl.jpg',
  './img/logo.png',
  './img/coin.png',
  './img/chest.png',
  './img/frame-name.png',
  './img/frame-xp.png',
  './img/frame-pts.png',
  './img/title-sched.png',
  './img/title-blue.png',
  './img/title-wood.png',
  './img/ic-target.png',
  './img/ic-bars.png',
  './img/ic-bell.png',
  './img/ic-gear.png',
  './img/ic-gem.png',
  './img/ic-hanja.png',
  './img/ic-abc.png',
  './img/ic-math.png',
  './img/ic-reading.png',
  './img/ic-textbooks.png',
  './img/ic-chart.png',
  './img/ic-chest2.png',
  './img/ic-pad2.png',
  './img/nav-home.png',
  './img/nav-learn.png',
  './img/nav-mission.png',
  './img/nav-sched.png',
  './img/nav-book.png',
  './img/nav-shop.png',
  './img/world-hanja.jpg',
  './img/world-english.jpg',
  './img/world-math.jpg',
  './img/world-frame.png',
  './img/world-go.png',
  './img/bg-page.jpg',
  './img/bg-page-field.jpg',
  './img/bg-page-grass.jpg',
  './img/bg-page-path.jpg',
  './img/pet-dog.png',
  './img/pet-duck.png',
  './sprites/rainbow.svg',
  './sprites/outfit.svg',
  './sprites/title.svg',
  './sprites/frame.svg',
  './img/hero-boy.png',
  './img/hero-girl.png',
  './img/char-jihun.png',
  './img/char-daon.png',
  './img/outfit-jihun.png',
  './img/outfit-daon.png',
  './img/login-bg.jpg',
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
