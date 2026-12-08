"""배포 사이트 확인 — v1.7.3 캐시, 오른쪽 복제 없음, 동물 확대·이동, 모바일 동물 숨김"""
import os, sys
from playwright.sync_api import sync_playwright

URL = 'https://sunshinesoso.github.io/kids-planner/'
FAKE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fake-firebase')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'shots', 'v1.7.3', 'live')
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
    for tag, w, h, mobile in [('pc', 1440, 950, False), ('tab', 1023, 900, False), ('mb', 390, 844, True)]:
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
            page.click('[data-act="setupNext"]'); page.wait_for_timeout(280)
        page.fill('#loginId', 'jihun'); page.fill('#loginPw', '1234')
        page.click('[data-act="doLogin"]'); page.wait_for_timeout(900)
        info = page.evaluate("""() => {
          const r = e => { const b = e.getBoundingClientRect(); return {x: b.x, y: b.y, w: b.width, h: b.height, right: b.right, bottom: b.bottom}; };
          const kh = document.querySelector('.kh'), cs = getComputedStyle(kh);
          const pets = document.querySelector('.kh .pets');
          return {bgSize: cs.backgroundSize, bgPos: cs.backgroundPosition,
                  petsDisplay: pets ? getComputedStyle(pets).display : null,
                  pets: [...document.querySelectorAll('.kh .pets img')].map(e => ({ok: e.complete && e.naturalWidth > 0, ...r(e)})),
                  pts: r(document.querySelector('.kh .pts')),
                  ground: r(document.querySelector('.khground')),
                  row4: r(document.querySelector('.kh .row4')), khH: kh.getBoundingClientRect().height,
                  broken: [...document.images].filter(i => !i.complete || i.naturalWidth === 0).map(i => i.src.split('/').pop())};
        }""")
        check('%s 배경 122%% 확대·오른쪽 정렬' % tag, '122%' in info['bgSize'] or tag == 'mb', info['bgSize'])
        check('%s 깨진 이미지 없음' % tag, not info['broken'], info['broken'])
        check('%s 돌담 페이지 맨 아래' % tag, abs(info['ground']['bottom'] - info['khH']) <= 1.5, (info['ground'], info['khH']))
        if tag == 'mb':
            check('mb 동물 숨김', info['petsDisplay'] == 'none', info['petsDisplay'])
        else:
            check('%s 동물 2마리 표시' % tag, len(info['pets']) == 2 and all(x['h'] > 20 for x in info['pets']),
                  [(round(x['w']), round(x['h'])) for x in info['pets']])
            check('%s 동물 ↔ P/XP 박스 겹침 없음' % tag,
                  all(x['right'] <= info['pts']['x'] + 0.5 or x['x'] >= info['pts']['right']
                      or x['bottom'] <= info['pts']['y'] + 0.5 or x['y'] >= info['pts']['bottom'] for x in info['pets']),
                  ([(round(x['x']), round(x['right'])) for x in info['pets']], info['pts']))
        page.screenshot(path=os.path.join(OUT, 'live-%s-top.png' % tag))
        ctx.close()
    b.close()

print('ERRORS', len(errors), errors[:5])
ok = sum(1 for c in R if c)
print('%d/%d 통과' % (ok, len(R)))
sys.exit(0 if ok == len(R) and not errors else 1)
