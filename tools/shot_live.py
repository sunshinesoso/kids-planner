"""배포 사이트 라이브 화면 캡처 (가짜 Firebase로 실제 기록은 건드리지 않음)"""
import os, sys
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FAKE = os.path.join(ROOT, 'tests', 'fake-firebase')
SHOTS = os.path.join(ROOT, 'shots')
URL = 'https://sunshinesoso.github.io/kids-planner/'
os.makedirs(SHOTS, exist_ok=True)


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


with sync_playwright() as p:
    b = p.chromium.launch(args=['--no-sandbox'])
    ctx = b.new_context(viewport={'width': 1440, 'height': 950})
    page = ctx.new_page(); fake_firebase(page)
    page.goto(URL, wait_until='load'); page.wait_for_timeout(2200)
    setup_accounts(page); login(page, 'jihun')
    page.click('[data-view="hanja"]:visible'); page.wait_for_timeout(900)
    page.evaluate("document.querySelectorAll('.toast').forEach(e=>e.remove())")
    page.screenshot(path=os.path.join(SHOTS, 'live-hj-home-pc.png'), full_page=True)
    page.evaluate("KP.go('home')"); page.wait_for_timeout(500)
    page.evaluate("document.querySelectorAll('.toast').forEach(e=>e.remove())")
    page.screenshot(path=os.path.join(SHOTS, 'live-kid-home-pc.png'), full_page=True)
    ctx.close()

    m = b.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True,
                      user_agent='Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1')
    page = m.new_page(); fake_firebase(page)
    page.goto(URL, wait_until='load'); page.wait_for_timeout(2000)
    setup_accounts(page); login(page, 'daon')
    page.click('.tabbar button[data-view="hanja"]'); page.wait_for_timeout(900)
    page.evaluate("document.querySelectorAll('.toast').forEach(e=>e.remove())")
    page.screenshot(path=os.path.join(SHOTS, 'live-hj-home-mobile.png'), full_page=True)
    m.close()
    b.close()
print('done')
