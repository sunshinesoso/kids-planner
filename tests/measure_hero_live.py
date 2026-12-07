"""아이 홈 히어로 배치 측정 — 캐릭터·이름판·경험치·펫의 실제 위치와 겹침을 잰다.

사용:
  LD_LIBRARY_PATH=/workspace/libs/usr/lib/x86_64-linux-gnu python3 preview-login/tools/measure_hero.py [폭...]

각 폭·아이마다 다음을 출력한다.
  - .adv-hero-bust / .kp-char / .plate / .xp / .adv-hero-pet 의 사각형
  - 캐릭터 그림의 실제 불투명 영역(그림 상자 기준 %)을 화면 좌표로 환산한 bbox
  - 캐릭터·이름판·경험치·펫 사이의 겹침 넓이와 화면 밖으로 나간 정도
"""
import sys, os, json
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)            # work/kids-planner
sys.path.insert(0, ROOT)
from harness import serve, install_fake_firebase, create_accounts, login_as   # noqa: E402

BASE = '/index.html'

DECO_JS = """() => {
  const S = Store.state;
  const j = S.children.jihun, d = S.children.daon;
  j.inventory = ['crown','goggles','diaOutfit','wolf','diaTitle','diaFrame'];
  j.equipped = {hat:'crown', eyes:'goggles', outfit:'diaOutfit', pet:'wolf', title:'diaTitle', frame:'diaFrame', weapon:'', armor:'', cape:''};
  d.inventory = ['bunny','goggles','diaHat','diaOutfit','boxPet','diaTitle','diaFrame'];
  d.equipped = {hat:'bunny', eyes:'', outfit:'diaOutfit', pet:'boxPet', title:'', frame:'diaFrame', weapon:'', armor:'', cape:''};
  Store.save({cloud:false});
}"""

MEASURE_JS = """(id) => {
  const R = el => { if (!el) return null; const b = el.getBoundingClientRect();
    return {x:+b.x.toFixed(1), y:+b.y.toFixed(1), w:+b.width.toFixed(1), h:+b.height.toFixed(1), r:+b.right.toFixed(1), b:+b.bottom.toFixed(1)}; };
  const hero = document.querySelector('.kh .hero');
  const wrap = document.querySelector('.kh .hero .adv-hero-bust');
  const kp = document.querySelector('.kh .hero .adv-hero-bust .kp-char');
  const img = document.querySelector('.kh .hero .adv-hero-bust .kc-body-img');
  let art = null, artPct = null;
  if (img && kp) {
    try {
      const c = document.createElement('canvas'); c.width = img.naturalWidth; c.height = img.naturalHeight;
      const g = c.getContext('2d'); g.drawImage(img, 0, 0);
      const W = c.width, H = c.height, cut = Math.round(H * 0.575);
      const data = g.getImageData(0, 0, W, H).data;
      let x0 = W, x1 = -1, y0 = cut, y1 = -1;
      for (let y = 0; y < cut; y++) for (let x = 0; x < W; x++) {
        if (data[(y * W + x) * 4 + 3] > 200) { if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; }
      }
      const b = kp.getBoundingClientRect();
      artPct = {x0:+(x0/W*100).toFixed(1), x1:+((x1+1)/W*100).toFixed(1), y0:+(y0/H*100).toFixed(1), y1:+((y1+1)/H*100).toFixed(1)};
      art = {x:+(b.x + b.width * x0/W).toFixed(1), y:+(b.y + b.height * y0/H).toFixed(1),
             r:+(b.x + b.width * (x1+1)/W).toFixed(1), b:+(b.y + b.height * (y1+1)/H).toFixed(1)};
      art.w = +(art.r - art.x).toFixed(1); art.h = +(art.b - art.y).toFixed(1);
    } catch (e) { art = {err: String(e)}; }
  }
  const rest = {plate: R(document.querySelector('.kh .plate')), ptitle: R(document.querySelector('.kh .plate .ptitle')),
    xp: R(document.querySelector('.kh .xp')), pet: R(document.querySelector('.kh .hero .adv-hero-pet')),
    pts: R(document.querySelector('.kh .pts'))};
  const layers = {};
  ['kc-hat', 'kc-eyes', 'kc-title', 'kc-armor', 'kc-cape', 'kc-weapon'].forEach(k => {
    const el = document.querySelector('.kh .hero .adv-hero-bust .' + k);
    if (el) layers[k] = R(el);
  });
  window.__m = {hero: R(hero), wrap: R(wrap), kp: R(kp), art, artPct, layers, ...rest, vw: innerWidth,
    scrollW: document.documentElement.scrollWidth, clientW: document.documentElement.clientWidth};
  return window.__m;
}"""


def inter(a, b):
    if not a or not b or 'err' in a:
        return 0
    w = min(a['r'], b['r']) - max(a['x'], b['x'])
    h = min(a['b'], b['b']) - max(a['y'], b['y'])
    return round(max(0, w) * max(0, h), 1)


def run(width, height, ident, out_dir=None):
    from playwright.sync_api import sync_playwright
    srv, port = serve()
    url = f'http://127.0.0.1:{port}{BASE}'
    mobile = width <= 560
    with sync_playwright() as p:
        browser = p.chromium.launch(args=['--no-sandbox'])
        ctx = browser.new_context(viewport={'width': width, 'height': height}, device_scale_factor=1,
                                  is_mobile=mobile, has_touch=mobile)
        page = ctx.new_page()
        errs = []
        page.on('pageerror', lambda e: errs.append(str(e)))
        install_fake_firebase(page)
        page.goto(url, wait_until='load')
        page.wait_for_timeout(300)
        create_accounts(page)
        page.evaluate(DECO_JS)
        login_as(page, ident)
        page.wait_for_timeout(3200)
        m = page.evaluate(MEASURE_JS, ident)
        if out_dir:
            os.makedirs(out_dir, exist_ok=True)
            page.screenshot(path=os.path.join(out_dir, f'measure-{ident}-{width}.png'))
        browser.close()
    srv.shutdown()
    return m, errs


def report(width, ident, m, errs):
    art = m['art']
    print(f"\n== {ident} @ {width}px  (hero {m['hero']['w']}x{m['hero']['h']})")
    if errs:
        print('  JS errors:', errs[:3])
    if not m['wrap']:
        print('  !! .adv-hero-bust 없음'); return
    for k in ('wrap', 'kp', 'plate', 'pts', 'xp', 'pet'):
        v = m[k]
        print('  %-6s' % k, 'none' if not v else f"x{v['x']:7.1f} w{v['w']:6.1f} y{v['y']:7.1f} h{v['h']:6.1f} right{v['r']:7.1f} bottom{v['b']:7.1f}")
    if art and 'err' not in art:
        print('  art   ', f"x{art['x']:7.1f} w{art['w']:6.1f} h{art['h']:6.1f} right{art['r']:7.1f}  ({m['artPct']})")
    else:
        print('  art   ', art)
    p = m['plate']; x = m['xp']; pet = m['pet']; pts = m.get('pts')
    if art and 'err' not in art:
        print('  gap art→plate', round(p['x'] - art['r'], 1) if p else None,
              '| pet→plate', round(p['x'] - pet['r'], 1) if pet and pet['w'] and p else None,
              '| plate→pts', round(pts['x'] - p['r'], 1) if pts and p else None)
        print('  overlap art/plate', inter(art, p), '| art/pts', inter(art, pts), '| plate/pts', inter(p, pts),
              '| art/xp', inter(art, x), '| plate/xp', inter(p, x), '| pts/xp', inter(pts, x),
              '| pet/art', inter(pet, art), '| pet/plate', inter(pet, p), '| pet/xp', inter(pet, x),
              '| pet/pts', inter(pet, pts))
        print('  art left off-screen', round(max(0, -art['x']), 1),
              '| plate off-screen', round(max(0, -p['x']) + max(0, p['r'] - m['vw']), 1) if p else None,
              '| pts off-screen', round(max(0, -pts['x']) + max(0, pts['r'] - m['vw']), 1) if pts else None,
              '| pet off-screen', round(max(0, -pet['x']), 1) if pet and pet['w'] else None)
        print('  plate bottom', p['b'], '| pts bottom', pts['b'] if pts else None,
              '| same baseline', (abs(p['b'] - pts['b']) < 1) if pts else None)
    if m['ptitle']:
        print('  ptitle', m['ptitle'])
    w = m['wrap']
    for k, v in (m.get('layers') or {}).items():
        flag = ''
        if v['y'] < w['y'] - 0.5:
            flag = '  <-- 위로 잘림 %.1fpx' % (w['y'] - v['y'])
        print('  layer %-10s' % k, f"x{v['x']:7.1f} y{v['y']:7.1f} w{v['w']:6.1f} h{v['h']:6.1f}" + flag)
    print('  page scrollWidth', m.get('scrollW'), 'clientWidth', m.get('clientW'),
          '' if (m.get('scrollW') or 0) <= (m.get('clientW') or 0) else '  <-- 가로 스크롤 생김')


if __name__ == '__main__':
    widths = [int(a) for a in sys.argv[1:]] or [1440]
    shots = os.path.join(ROOT, 'shots', 'hero-measure')
    for w in widths:
        h = 844 if w <= 560 else 900
        for ident in ('jihun', 'daon'):
            m, e = run(w, h, ident, shots)
            report(w, ident, m, e)
