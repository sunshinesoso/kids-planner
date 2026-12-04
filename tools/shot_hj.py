"""개발용: 한자 탐험 월드 화면 캡처 (로컬 서버 + 가짜 Firebase)"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'tests'))
from harness import serve, install_fake_firebase, create_accounts, login_as
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = os.path.join(ROOT, 'shots')

def main():
    which = sys.argv[1] if len(sys.argv) > 1 else 'all'
    srv, port = serve()
    base = f'http://127.0.0.1:{port}/index.html'
    errs = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--no-sandbox'])
        ctx = b.new_context(viewport={'width': 1440, 'height': 950}, device_scale_factor=1)
        page = ctx.new_page()
        page.on('console', lambda m: errs.append('[console] ' + m.text) if m.type == 'error' else None)
        page.on('pageerror', lambda e: errs.append('[pageerror] ' + str(e)))
        install_fake_firebase(page)
        page.goto(base, wait_until='load')
        create_accounts(page)
        login_as(page, 'jihun'); page.wait_for_timeout(500)
        page.click('[data-view="hanja"]:visible'); page.wait_for_timeout(700)
        if which in ('all', 'home'):
            page.screenshot(path=os.path.join(SHOTS, 'dev-hj-home.png'), full_page=True)
        if which in ('all', 'sub'):
            for tab, name in [('level', 'dev-hj-level'), ('today', 'dev-hj-today'), ('write', 'dev-hj-write'),
                              ('review', 'dev-hj-review'), ('dex', 'dev-hj-dex'), ('exam', 'dev-hj-exam')]:
                page.click('[data-act="hjTab"][data-tab="%s"]' % tab); page.wait_for_timeout(400)
                page.screenshot(path=os.path.join(SHOTS, name + '.png'), full_page=True)
            page.click('[data-act="hjTab"][data-tab="home"]'); page.wait_for_timeout(300)
            page.click('[data-act="hjSub"][data-sub="idiom"]'); page.wait_for_timeout(350)
            page.screenshot(path=os.path.join(SHOTS, 'dev-hj-idiom.png'), full_page=True)
            page.click('[data-act="hjSub"][data-sub=""]'); page.wait_for_timeout(300)
            page.click('.hjl-char'); page.wait_for_timeout(500)
            page.screenshot(path=os.path.join(SHOTS, 'dev-hj-char.png'), full_page=True)
            page.click('[data-act="hjBack"]'); page.wait_for_timeout(300)
            page.click('[data-act="hjStartTodayQuiz"]'); page.wait_for_timeout(500)
            page.screenshot(path=os.path.join(SHOTS, 'dev-hj-quiz.png'), full_page=True)
        # 폰
        if which in ('all', 'mobile'):
            m = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=1, is_mobile=True, has_touch=True)
            mp = m.new_page()
            install_fake_firebase(mp)
            mp.goto(base, wait_until='load')
            create_accounts(mp)
            login_as(mp, 'daon'); mp.wait_for_timeout(500)
            mp.click('.tabbar [data-view="hanja"]'); mp.wait_for_timeout(700)
            mp.screenshot(path=os.path.join(SHOTS, 'dev-hj-mobile.png'), full_page=True)
        b.close()
    srv.shutdown()
    print('errors:', len(errs))
    for e in errs[:20]: print(' ', e)

main()
