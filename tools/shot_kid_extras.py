"""개발용: 학습 탭·퀴즈·상점 모달·부모 모바일 상단바·한자 캡처"""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'tests'))
from harness import serve, install_fake_firebase, create_accounts, login_as
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = os.path.join(ROOT, 'shots')
NAME = sys.argv[1] if len(sys.argv) > 1 else 'rpgx'


def shot(page, name, full=True):
    page.screenshot(path=os.path.join(SHOTS, f'{NAME}-{name}.png'), full_page=full)


with sync_playwright() as p:
    srv, PORT = serve()
    base = f'http://127.0.0.1:{PORT}/index.html'
    b = p.chromium.launch(args=['--no-sandbox'])

    # --- PC 아이 ---
    ctx = b.new_context(viewport={'width': 1440, 'height': 950})
    page = ctx.new_page()
    errs = []
    page.on('console', lambda m: errs.append('[console] ' + m.text) if m.type == 'error' else None)
    page.on('pageerror', lambda e: errs.append('[pageerror] ' + str(e)))
    install_fake_firebase(page)
    page.goto(base, wait_until='load')
    create_accounts(page)
    login_as(page, 'jihun')
    page.wait_for_timeout(600)

    page.evaluate("KP.ui.learnTab='vocab'; KP.go('learn')"); page.wait_for_timeout(350)
    shot(page, 'pc-vocab')

    page.evaluate("KP.ui.learnTab='wrong'; KP.go('learn')"); page.wait_for_timeout(350)
    shot(page, 'pc-wrong')

    page.evaluate("KP.ui.learnTab='sheet'; KP.go('learn')"); page.wait_for_timeout(300)
    page.click('[data-act="startQuiz"]'); page.wait_for_timeout(400)
    shot(page, 'pc-quiz')
    page.click('.opt'); page.wait_for_timeout(300)
    shot(page, 'pc-quiz-answered')
    page.click('[data-act="quizExit"]'); page.wait_for_timeout(300)

    page.evaluate("KP.go('shop')"); page.wait_for_timeout(350)
    page.click('.item .buy'); page.wait_for_timeout(400)
    shot(page, 'pc-shop-modal', full=False)
    page.evaluate("KP.ui.modal && 0")
    try:
        page.click('[data-act="closeModal"]')
    except Exception:
        pass

    # 아이 폰
    m = b.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True)
    mp = m.new_page()
    install_fake_firebase(mp)
    mp.goto(base, wait_until='load')
    create_accounts(mp)
    login_as(mp, 'daon'); mp.wait_for_timeout(700)
    shot(mp, 'm-home')
    mp.evaluate("KP.go('learn')"); mp.wait_for_timeout(350)
    shot(mp, 'm-learn')

    # 부모 PC + 폰 (상단바 로그아웃 버튼)
    pctx = b.new_context(viewport={'width': 1440, 'height': 950})
    bp = pctx.new_page()
    install_fake_firebase(bp)
    bp.goto(base, wait_until='load')
    create_accounts(bp)
    login_as(bp, 'nayeong_family'); bp.wait_for_timeout(700)
    shot(bp, 'pc-parent')

    bpm = b.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True)
    bmp = bpm.new_page()
    install_fake_firebase(bmp)
    bmp.goto(base, wait_until='load')
    create_accounts(bmp)
    login_as(bmp, 'nayeong_family'); bmp.wait_for_timeout(800)
    shot(bmp, 'm-parent', full=False)
    print('topbar buttons:', bmp.locator('.topbar button').all_inner_texts())

    # 한자 (kidworld 미적용 확인)
    page.evaluate("KP.go('hanja')"); page.wait_for_timeout(600)
    shot(page, 'pc-hanja')
    print('app classes:', page.evaluate("document.querySelector('.app').className"))

    b.close(); srv.shutdown()
print('errors', len(errs))
for e in errs[:10]:
    print(' ', e)
