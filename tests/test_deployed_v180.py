"""배포 사이트 확인 — v1.8.0 캐시, 코인·다이아 히어로, 다이아 상점, 즉시 구매, 부모 알림"""
import os, sys
from playwright.sync_api import sync_playwright

URL = 'https://sunshinesoso.github.io/kids-planner/'
FAKE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fake-firebase')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'shots', 'v1.8.0', 'live')
os.makedirs(OUT, exist_ok=True)
errors, R = [], []


def check(name, cond, extra=''):
    R.append(bool(cond))
    print(('PASS  ' if cond else 'FAIL  ') + name + (('  [' + str(extra) + ']') if extra and not cond else ''))


def fake_firebase(page):
    def handler(route):
        name = 'app.js' if route.request.url.endswith('firebase-app.js') else 'firestore.js'
        route.fulfill(status=200, content_type='application/javascript',
                      body=open(os.path.join(FAKE, name), encoding='utf-8').read())
    page.route('https://www.gstatic.com/firebasejs/**', handler)


with sync_playwright() as p:
    b = p.chromium.launch(args=['--no-sandbox'])
    for tag, w, h, mobile in [('pc', 1440, 950, False), ('mb', 390, 844, True)]:
        ctx = b.new_context(viewport={'width': w, 'height': h}, is_mobile=mobile, has_touch=mobile,
                            user_agent=('Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Mobile Safari/537.36' if mobile else None))
        page = ctx.new_page()
        page.on('console', lambda m: errors.append('[console.%s] %s' % (m.type, m.text)) if m.type == 'error' else None)
        page.on('pageerror', lambda e: errors.append('[pageerror] %s' % e))
        fake_firebase(page)
        page.goto(URL, wait_until='load'); page.wait_for_timeout(700)
        sw = page.evaluate("() => fetch('sw.js?cb=' + Date.now()).then(r => r.text())")
        if tag == 'pc':
            check('배포 sw.js 캐시 v1.10.0', "'kids-planner-v1.10.0'" in sw, sw[:80])
        if page.is_visible('[data-act="authShowSetup"]'):
            page.click('[data-act="authShowSetup"]'); page.wait_for_timeout(400)
        for ident in ('nayeong', 'jihun', 'daon'):
            page.fill('#suId', ident); page.fill('#suPw', '1234'); page.fill('#suPw2', '1234')
            page.click('[data-act="setupNext"]'); page.wait_for_timeout(260)
        page.fill('#loginId', 'jihun'); page.fill('#loginPw', '1234')
        page.click('[data-act="doLogin"]'); page.wait_for_timeout(900)
        info = page.evaluate("""() => {
          const rows = [...document.querySelectorAll('.kh .pts .row')].map(r => ({
            title: r.getAttribute('title'), icon: (r.querySelector('img') || {}).getAttribute('src') || ''}));
          return {rows, broken: [...document.images].filter(i => !i.complete || i.naturalWidth === 0).map(i => i.src.split('/').pop())};
        }""")
        check('%s 히어로 코인(P)·다이아(D) 두 줄' % tag,
              len(info['rows']) == 2 and '코인' in info['rows'][0]['title'] and '다이아' in info['rows'][1]['title'], info['rows'])
        check('%s 깨진 이미지 없음' % tag, not info['broken'], info['broken'])
        page.evaluate("Store.state.children.jihun.d = 10; Store.save(); KP.go('shop')"); page.wait_for_timeout(500)
        main = page.inner_text('.main')
        check('%s 다이아 상점 표시' % tag, '다이아 상점' in main)
        check('%s 다이아 아이템 4종' % tag, page.evaluate("Store.state.shop.filter(i => i.currency === 'd').length") >= 4)
        page.evaluate("KP.ui.shopCat = 'deco'; KP.render()"); page.wait_for_timeout(300)
        page.click('[data-act="openItem"][data-id="diaHat"]'); page.wait_for_timeout(300)
        page.click('[data-act="doBuy"]'); page.wait_for_timeout(400)
        s = page.evaluate('Store.state')
        check('%s 다이아 즉시 구매·차감' % tag, s['children']['jihun']['d'] == 5 and 'diaHat' in s['children']['jihun']['inventory'],
              (s['children']['jihun']['d'], s['children']['jihun']['inventory']))
        check('%s 승인 대기 0건' % tag, not any(r['status'] == 'pending' for r in s['requests']))
        page.screenshot(path=os.path.join(OUT, 'live-%s-shop.png' % tag))
        ctx.close()
    b.close()

print('ERRORS', len(errors), errors[:5])
ok = sum(1 for c in R if c)
print('%d/%d 통과' % (ok, len(R)))
sys.exit(0 if ok == len(R) and not errors else 1)
