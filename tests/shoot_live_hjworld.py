"""라이브 사이트 한자 탐험월드 스크린샷 — downloads/라이브_한자탐험월드_PC·모바일.png

실제 가족 기록을 건드리지 않도록 Firebase CDN을 가짜 모듈로 바꿔 실행한다.
LD_LIBRARY_PATH=/workspace/.local/chromedeps/lib python3 tests/shoot_live_hjworld.py
"""
import os, sys, shutil
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FAKE = os.path.join(ROOT, 'tests', 'fake-firebase')
SHOTS = os.path.join(ROOT, 'shots', 'live-hjworld')
DOWNLOAD = os.path.join(os.path.dirname(os.path.dirname(ROOT)), 'downloads')
URL = 'https://sunshinesoso.github.io/kids-planner/'
os.makedirs(SHOTS, exist_ok=True)
os.makedirs(DOWNLOAD, exist_ok=True)


def fake_firebase(page):
    def handler(route):
        name = 'app.js' if route.request.url.endswith('firebase-app.js') else 'firestore.js'
        route.fulfill(status=200, content_type='application/javascript',
                      body=open(os.path.join(FAKE, name), encoding='utf-8').read())
    page.route('https://www.gstatic.com/firebasejs/**', handler)


def setup_accounts(page):
    page.wait_for_timeout(2500)
    if not page.is_visible('#suId') and page.is_visible('[data-act="authShowSetup"]'):
        page.click('[data-act="authShowSetup"]')
        page.wait_for_timeout(400)
    for ident in ('nayeong', 'jihun', 'daon'):
        page.fill('#suId', ident)
        page.fill('#suPw', '1234')
        page.fill('#suPw2', '1234')
        page.click('[data-act="setupNext"]')
        page.wait_for_timeout(300)


def login(page, ident):
    page.fill('#loginId', ident)
    page.fill('#loginPw', '1234')
    page.click('[data-act="doLogin"]')
    page.wait_for_timeout(900)


def shoot(name, width, height, ident, mobile=False):
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--no-sandbox'])
        ctx = b.new_context(viewport={'width': width, 'height': height}, device_scale_factor=1,
                            is_mobile=mobile, has_touch=mobile,
                            user_agent='Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1' if mobile else None)
        page = ctx.new_page()
        fake_firebase(page)
        page.goto(URL, wait_until='load')
        setup_accounts(page)
        login(page, ident)
        page.evaluate("KP.go('hanja')")
        page.wait_for_timeout(1800)
        page.wait_for_timeout(4000)      # 토스트가 사라질 때까지
        path = os.path.join(SHOTS, name)
        page.screenshot(path=path)
        print('shot', path, 'view', page.evaluate("KP.ui.view"),
              'overflow', page.evaluate("Math.max(document.documentElement.scrollWidth, document.body.scrollWidth) - window.innerWidth"))
        b.close()
    return path


if __name__ == '__main__':
    pc = shoot('live-hj-pc-1440.png', 1440, 900, 'jihun')
    mb = shoot('live-hj-mb-390.png', 390, 844, 'daon', mobile=True)
    shutil.copyfile(pc, os.path.join(DOWNLOAD, '라이브_한자탐험월드_PC.png'))
    shutil.copyfile(mb, os.path.join(DOWNLOAD, '라이브_한자탐험월드_모바일.png'))
    print('copied to downloads')
