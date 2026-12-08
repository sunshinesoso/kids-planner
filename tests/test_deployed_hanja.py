"""배포 사이트(sunshinesoso.github.io/kids-planner)에서 한자 탐험월드 확인

실제 soso-home 기록을 건드리지 않도록 Firebase CDN을 가짜 모듈로 바꿔 실행한다.
LD_LIBRARY_PATH=/workspace/.local/chromedeps/lib python3 tests/test_deployed_hanja.py
"""
import os, sys
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FAKE = os.path.join(ROOT, 'tests', 'fake-firebase')
SHOTS = os.path.join(ROOT, 'shots')
URL = 'https://sunshinesoso.github.io/kids-planner/'
os.makedirs(SHOTS, exist_ok=True)

R = []
ERR = []


def check(name, cond, extra=''):
    R.append(bool(cond))
    print(('PASS  ' if cond else 'FAIL  ') + name + (('  [' + str(extra)[:300] + ']') if extra and not cond else ''))


def watch(page, tag=''):
    page.on('console', lambda m: ERR.append(tag + '[console.error] ' + m.text) if m.type == 'error' else None)
    page.on('pageerror', lambda e: ERR.append(tag + '[pageerror] ' + str(e)))


def fake_firebase(page):
    def handler(route):
        name = 'app.js' if route.request.url.endswith('firebase-app.js') else 'firestore.js'
        route.fulfill(status=200, content_type='application/javascript',
                      body=open(os.path.join(FAKE, name), encoding='utf-8').read())
    page.route('https://www.gstatic.com/firebasejs/**', handler)


def setup_accounts(page):
    if not page.is_visible('#suId') and page.is_visible('[data-act="authShowSetup"]'):
        page.click('[data-act="authShowSetup"]')
        page.wait_for_timeout(300)
    for ident in ('nayeong', 'jihun', 'daon'):
        page.fill('#suId', ident)
        page.fill('#suPw', '1234')
        page.fill('#suPw2', '1234')
        page.click('[data-act="setupNext"]')
        page.wait_for_timeout(250)


def login(page, ident):
    page.fill('#loginId', ident)
    page.fill('#loginPw', '1234')
    page.click('[data-act="doLogin"]')
    page.wait_for_timeout(700)


def overflow(page):
    return page.evaluate("Math.max(document.documentElement.scrollWidth, document.body.scrollWidth) - window.innerWidth")


with sync_playwright() as p:
    b = p.chromium.launch(args=['--no-sandbox'])

    # ---------- 데스크톱 ----------
    ctx = b.new_context(viewport={'width': 1440, 'height': 950})
    page = ctx.new_page()
    watch(page, 'PC ')
    fake_firebase(page)
    page.goto(URL, wait_until='load')
    page.wait_for_timeout(2500)
    check('배포 사이트 접속', page.title() == '우리 아이 플래너', page.title())
    check('배포된 한자 데이터 500자', page.evaluate("window.HJ && HJ.order.length") == 500)
    check('배포된 획 데이터', page.evaluate("window.HJ_STROKES && Object.keys(HJ_STROKES).length") >= 490)
    sw = page.evaluate("fetch('sw.js?v=1').then(r=>r.text())")
    check('sw.js 캐시 v1.10.0', 'kids-planner-v1.10.0' in sw, sw[:120])
    check('sw.js 에 새 화면 파일', './css/hj-world.css' in sw and './js/hj-world.js' in sw and './img/hj/card-main.webp' in sw)

    setup_accounts(page)
    login(page, 'jihun')
    page.evaluate("KP.go('hanja')")
    page.wait_for_timeout(900)
    check('배포 한자 새 홈', page.is_visible('.hjw2 .screen'))
    check('배포 카드 3장', page.eval_on_selector_all('.hjw2 .cards > .card', 'e=>e.length') == 3)
    check('배포 상단 메뉴 6개', page.eval_on_selector_all('.hjw2 .menu .m', 'e=>e.length') == 6)
    check('배포 카드 배경 그림 로드', page.eval_on_selector('.hjw2 .card-main', 'e=>getComputedStyle(e).backgroundImage').find('card-main.webp') > 0)
    check('배포 PC 넘침 없음', overflow(page) <= 0, overflow(page))
    page.screenshot(path=os.path.join(SHOTS, 'deployed-hj-home.png'))

    page.click('.hjw2 .cards .mj-steps .st:nth-child(2)')
    page.wait_for_timeout(600)
    check('배포 2단계 획 타일 10개', page.eval_on_selector_all('.hjw2 .cards .tile', 'e=>e.length') == 10,
          page.eval_on_selector_all('.hjw2 .cards .tile', 'e=>e.length'))
    check('배포 획순 SVG', page.eval_on_selector_all('.hjw2 .cards .sp-glyph svg', 'e=>e.length') == 1)
    page.screenshot(path=os.path.join(SHOTS, 'deployed-hj-char.png'))

    page.click('.hjw2 .cards .mj-tabs .tb[data-tab="info"]')
    page.wait_for_timeout(400)
    check('배포 기본 정보 판', '헷갈리는 한자' in page.inner_text('.hjw2 .cards .mj-panel'))

    for tab, sel in [('review', '.hj-cols, .hj-boxes'), ('level', '.hj-road'), ('dex', '.hj-dextile'),
                     ('write', '#hjCanvas'), ('exam', '.hj-lvlbtns, .page-head')]:
        page.evaluate("KP.ui.hjSub=''; KP.go('hanja'); KP.ui.hjTab='%s'; KP.render()" % tab)
        page.wait_for_timeout(500)
        if sel == '#hjCanvas':
            check('배포 %s 탭' % tab, page.is_visible('#hjCanvas'), tab)
        else:
            check('배포 %s 탭' % tab, page.is_visible('.hjworld .hjw-top'), tab)
        check('배포 %s 넘침 없음' % tab, overflow(page) <= 0, overflow(page))

    # 기존 화면 회귀
    page.evaluate("KP.go('home')")
    page.wait_for_timeout(400)
    check('배포 아이 홈', page.is_visible('.kh'))
    page.evaluate("KP.go('learn')")
    page.wait_for_timeout(400)
    check('배포 학습 놀이터', page.is_visible('.unit-grid'))
    check('배포 PC 콘솔 오류 0', len([e for e in ERR if e.startswith('PC')]) == 0, ERR[:3])
    ctx.close()

    # ---------- 모바일 ----------
    m = b.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True,
                      user_agent='Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1')
    page = m.new_page()
    watch(page, 'MO ')
    fake_firebase(page)
    page.goto(URL, wait_until='load')
    page.wait_for_timeout(2000)
    setup_accounts(page)
    login(page, 'daon')
    page.evaluate("KP.go('hanja')")
    page.wait_for_timeout(800)
    check('모바일 한자 새 홈', page.is_visible('.hjw2 .screen'))
    check('모바일 하단 탭바', page.eval_on_selector('.hjw2 .mtabbar', 'e=>getComputedStyle(e).position') == 'fixed')
    check('모바일 상단 메뉴 숨김', not page.is_visible('.hjw2 .menu'))
    check('모바일 단계 알약 5개', page.eval_on_selector_all('.hjw2 .ms', 'e=>e.length') == 5)
    check('모바일 넘침 없음', overflow(page) <= 0, overflow(page))
    page.screenshot(path=os.path.join(SHOTS, 'deployed-hj-mobile.png'))
    check('모바일 콘솔 오류 0', len([e for e in ERR if e.startswith('MO')]) == 0, ERR[:3])
    m.close()
    b.close()

print('\n=== 콘솔 오류', len(ERR), '건 ===')
for e in ERR[:20]:
    print('  ', e)
print('%d / %d 통과' % (sum(1 for r in R if r), len(R)))
