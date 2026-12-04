"""개발용: 여러 화면 폭에서 한자 홈 캡처"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'tests'))
from harness import serve, install_fake_firebase, create_accounts, login_as
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = os.path.join(ROOT, 'shots')
srv, port = serve()
base = f'http://127.0.0.1:{port}/index.html'
with sync_playwright() as p:
    b = p.chromium.launch(args=['--no-sandbox'])
    for w, h in [(1280, 900), (1024, 800), (768, 900)]:
        ctx = b.new_context(viewport={'width': w, 'height': h})
        page = ctx.new_page(); install_fake_firebase(page)
        page.goto(base, wait_until='load'); create_accounts(page)
        login_as(page, 'jihun'); page.wait_for_timeout(500)
        page.click('[data-view="hanja"]:visible'); page.wait_for_timeout(700)
        page.screenshot(path=os.path.join(SHOTS, 'hjw-%d-home.png' % w), full_page=True)
        print(w, 'overflow', page.evaluate("Math.max(document.documentElement.scrollWidth, document.body.scrollWidth) - window.innerWidth"))
    b.close()
srv.shutdown()
