"""배포 사이트(sunshinesoso.github.io/kids-planner)에서 한자 탐험 확인

실제 soso-home 기록을 건드리지 않도록 Firebase CDN을 가짜 모듈로 바꿔 실행한다.
"""
import os, sys, json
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
        page.click('[data-act="authShowSetup"]'); page.wait_for_timeout(300)
    for ident in ('nayeong', 'jihun', 'daon'):
        page.fill('#suId', ident); page.fill('#suPw', '1234'); page.fill('#suPw2', '1234')
        page.click('[data-act="setupNext"]'); page.wait_for_timeout(250)

def login(page, ident):
    page.fill('#loginId', ident); page.fill('#loginPw', '1234')
    page.click('[data-act="doLogin"]'); page.wait_for_timeout(600)

def overflow(page):
    return page.evaluate("Math.max(document.documentElement.scrollWidth, document.body.scrollWidth) - window.innerWidth")

with sync_playwright() as p:
    b = p.chromium.launch(args=['--no-sandbox'])

    # ---------- 데스크톱 ----------
    ctx = b.new_context(viewport={'width': 1440, 'height': 950})
    page = ctx.new_page(); watch(page, 'PC '); fake_firebase(page)
    page.goto(URL, wait_until='load'); page.wait_for_timeout(2500)
    check('배포 사이트 접속', page.title() == '우리 아이 플래너', page.title())
    check('배포된 한자 데이터 500자', page.evaluate("window.HJ && HJ.order.length") == 500,
          page.evaluate("window.HJ && HJ.order.length"))
    check('배포된 획 데이터', page.evaluate("window.HJ_STROKES && Object.keys(HJ_STROKES).length") >= 490,
          page.evaluate("window.HJ_STROKES && Object.keys(HJ_STROKES).length"))
    sw = page.evaluate("fetch('sw.js?v=1').then(r=>r.text()).then(t=>t.slice(0,300))")
    check('sw.js 캐시 v1.4.6', 'kids-planner-v1.4.6' in sw, sw[:120])

    setup_accounts(page)
    login(page, 'jihun')
    page.click('[data-view="hanja"]:visible'); page.wait_for_timeout(600)
    check('배포 한자 홈', page.is_visible('.hjx'))
    check('배포 3단 패널', page.eval_on_selector_all('.hj-panel', 'e=>e.length') == 3)
    check('배포 바로가기 8개', page.eval_on_selector_all('.hj-sc', 'e=>e.length') == 8)
    check('배포 부모 대시보드 카드 없음', '부모 대시보드' not in page.inner_text('.page'))
    check('PC 넘침 없음', overflow(page) <= 0, overflow(page))
    page.screenshot(path=os.path.join(SHOTS, 'deployed-hj-home.png'), full_page=True)

    for tab in ('level', 'today', 'write', 'review', 'dex', 'exam'):
        page.click('[data-act="hjTab"][data-tab="%s"]' % tab); page.wait_for_timeout(350)
        if tab == 'exam':
            check('배포 exam 탭', '급수 모의시험' in page.inner_text('.page'), tab)
        else:
            check('배포 %s 탭' % tab, page.is_visible('.hj-tabs button.on'), tab)
        check('배포 %s 넘침 없음' % tab, overflow(page) <= 0, overflow(page))

    page.click('[data-act="hjTab"][data-tab="today"]'); page.wait_for_timeout(300)
    page.click('.hj-tcard'); page.wait_for_timeout(500)
    check('배포 한자 카드', page.is_visible('.hj-charcard'))
    check('배포 획순 svg', page.eval_on_selector_all('.hj-svg', 'e=>e.length') >= 1)
    page.screenshot(path=os.path.join(SHOTS, 'deployed-hj-char.png'), full_page=True)

    page.click('[data-act="hjGoWrite"]'); page.wait_for_timeout(400)
    bb = page.query_selector('#hjCanvas').bounding_box()
    page.mouse.move(bb['x'] + 30, bb['y'] + 30); page.mouse.down()
    page.mouse.move(bb['x'] + 150, bb['y'] + 150, steps=10); page.mouse.up()
    page.click('[data-act="hjGrade"]'); page.wait_for_timeout(300)
    check('배포 따라쓰기 채점', '점' in page.inner_text('#hjScoreBox'), page.inner_text('#hjScoreBox'))
    page.screenshot(path=os.path.join(SHOTS, 'deployed-hj-write.png'), full_page=True)

    # 기존 화면 회귀
    page.evaluate("KP.go('schedule')"); page.wait_for_timeout(300)
    check('배포 시간표 화면', page.is_visible('.timeline'))
    page.evaluate("KP.go('learn')"); page.wait_for_timeout(300)
    check('배포 학습 놀이터', page.is_visible('.unit-grid'))
    ctx.close()

    # ---------- 모바일 ----------
    m = b.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True,
                      user_agent='Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1')
    page = m.new_page(); watch(page, 'MO '); fake_firebase(page)
    page.goto(URL, wait_until='load'); page.wait_for_timeout(2000)
    setup_accounts(page)
    login(page, 'daon'); page.wait_for_timeout(400)
    page.click('.tabbar button[data-view="hanja"]'); page.wait_for_timeout(500)
    check('모바일 한자 홈', page.is_visible('.hjx'))
    check('모바일 바로가기 8개', page.eval_on_selector_all('.hj-sc', 'e=>e.length') == 8)
    check('모바일 부모 카드 없음', '부모 대시보드' not in page.inner_text('.page'))
    check('모바일 넘침 없음', overflow(page) <= 0, overflow(page))
    for tab in ('level', 'today', 'write', 'review', 'dex', 'exam'):
        page.click('[data-act="hjTab"][data-tab="%s"]' % tab); page.wait_for_timeout(300)
        check('모바일 %s 넘침 없음' % tab, overflow(page) <= 0, overflow(page))
    page.screenshot(path=os.path.join(SHOTS, 'deployed-hj-mobile.png'), full_page=True)
    m.close()
    b.close()

print('\n=== 콘솔 오류', len(ERR), '건 ===')
for e in ERR[:20]:
    print('  ', e)
print('%d / %d 통과' % (sum(1 for r in R if r), len(R)))
