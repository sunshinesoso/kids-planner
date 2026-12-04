"""개발용: 아이 홈 화면 캡처 (로컬 서버 + 가짜 Firebase) — PC 1440 · 폰 390"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'tests'))
from harness import serve, install_fake_firebase, create_accounts, login_as
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = os.path.join(ROOT, 'shots')
NAME = sys.argv[1] if len(sys.argv) > 1 else 'dev-kid-home'


def main():
    srv, port = serve()
    base = f'http://127.0.0.1:{port}/index.html'
    errs = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--no-sandbox'])
        ctx = b.new_context(viewport={'width': 1440, 'height': 950})
        page = ctx.new_page()
        page.on('console', lambda m: errs.append('[console] ' + m.text) if m.type == 'error' else None)
        page.on('pageerror', lambda e: errs.append('[pageerror] ' + str(e)))
        install_fake_firebase(page)
        page.goto(base, wait_until='load')
        create_accounts(page)
        login_as(page, 'jihun'); page.wait_for_timeout(900)
        page.screenshot(path=os.path.join(SHOTS, NAME + '-pc.png'), full_page=True)

        m = b.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True)
        mp = m.new_page()
        install_fake_firebase(mp)
        mp.goto(base, wait_until='load')
        create_accounts(mp)
        login_as(mp, 'daon'); mp.wait_for_timeout(900)
        mp.screenshot(path=os.path.join(SHOTS, NAME + '-mobile.png'), full_page=True)
        b.close()
    srv.shutdown()
    print('errors:', len(errs))
    for e in errs[:20]:
        print(' ', e)


main()
