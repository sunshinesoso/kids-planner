import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import run, create_accounts, login_as, to_account

SHOTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'shots')
os.makedirs(SHOTS, exist_ok=True)
R = []
def check(name, cond, extra=''):
    R.append((bool(cond), name, extra))
    print(('PASS  ' if cond else 'FAIL  ') + name + (('   [' + str(extra) + ']') if extra and not cond else ''))
def shot(page, n, full=True):
    page.screenshot(path=os.path.join(SHOTS, n), full_page=full)
def overflow(page):
    return page.evaluate("Math.max(document.documentElement.scrollWidth, document.body.scrollWidth) - window.innerWidth")

def flows(page, base):
    create_accounts(page)
    login_as(page, 'daon'); page.wait_for_timeout(400)
    check('폰 상단 메뉴로 한자 이동', page.locator('.kh .menu button').count() == 6)
    shot(page, 'hjm01-home.png')

    page.evaluate("KP.go('hanja')"); page.wait_for_timeout(600)
    check('폰 한자 새 홈', page.is_visible('.hjw2 .screen'))
    check('폰 상단 메뉴 숨김', not page.is_visible('.hjw2 .menu'))
    check('폰 하단 탭바', page.eval_on_selector('.hjw2 .mtabbar', 'e=>getComputedStyle(e).position') == 'fixed')
    check('폰 부모 대시보드 없음', '부모 대시보드' not in page.inner_text('.page'))
    check('폰 홈 넘침 없음', overflow(page) <= 0, overflow(page))
    # 카드 세로 배치 확인
    tops = page.eval_on_selector_all('.hjw2 .mcards > section', 'els=>els.map(e=>Math.round(e.getBoundingClientRect().top))')
    check('폰 카드 세로로 쌓임', tops[0] < tops[1] < tops[2] < tops[3], tops)
    shot(page, 'hjm02-hjhome.png')

    for tab, name in [('level', 'hjm03-level'), ('today', 'hjm04-today'), ('write', 'hjm05-write'),
                      ('review', 'hjm06-review'), ('dex', 'hjm07-dex'), ('exam', 'hjm08-exam')]:
        page.evaluate("KP.go('hanja'); KP.ui.hjTab='%s'; KP.render()" % tab); page.wait_for_timeout(350)
        check('폰 %s 넘침 없음' % tab, overflow(page) <= 0, overflow(page))
        shot(page, name + '.png')

    page.evaluate("KP.go('hanja'); KP.ui.hjTab='today'; KP.render()"); page.wait_for_timeout(300)
    page.click('.hj-tcard'); page.wait_for_timeout(400)
    check('폰 한자 카드 넘침 없음', overflow(page) <= 0, overflow(page))
    shot(page, 'hjm09-char.png')

    page.click('[data-act="hjGoWrite"]'); page.wait_for_timeout(400)
    check('폰 쓰기 캔버스', page.is_visible('#hjCanvas'))
    check('폰 쓰기 넘침 없음', overflow(page) <= 0, overflow(page))
    # 손가락으로 긋기
    box = page.query_selector('#hjCanvas').bounding_box()
    cx, cy = box['x'] + box['width'] / 2, box['y'] + box['height'] / 2
    page.touchscreen.tap(cx, cy)
    page.wait_for_timeout(150)
    shot(page, 'hjm10-write.png')

    page.evaluate("KP.go('hanja'); KP.ui.hjTab='exam'; KP.render()"); page.wait_for_timeout(300)
    page.click('[data-act="hjStartExam"]'); page.wait_for_timeout(400)
    check('폰 시험 시작', page.is_visible('.quiz-card'))
    check('폰 시험 넘침 없음', overflow(page) <= 0, overflow(page))
    shot(page, 'hjm11-quiz.png')
    for i in range(14):
        if page.query_selector('.quiz-result'):
            break
        if page.query_selector('#hjExamCanvas'):
            bb = page.query_selector('#hjExamCanvas').bounding_box()
            page.mouse.move(bb['x'] + 10, bb['y'] + 10)
            page.mouse.down()
            page.mouse.move(bb['x'] + 60, bb['y'] + 60, steps=6)
            page.mouse.up()
            page.click('[data-act="hjExamShow"]'); page.wait_for_timeout(150)
        elif page.query_selector('[data-act="hjPick"]'):
            page.click('[data-act="hjPick"][data-i="0"]'); page.wait_for_timeout(120)
        page.click('[data-act="hjNext"]'); page.wait_for_timeout(120)
    check('폰 시험 결과', page.is_visible('.quiz-result'))
    shot(page, 'hjm12-result.png')
    page.click('[data-act="hjExitQuiz"]'); page.wait_for_timeout(200)

    # 기존 화면 회귀 (폰)
    for v, n in [('home', 'hjm13-home2'), ('learn', 'hjm14-learn'), ('schedule', 'hjm15-schedule'), ('missions', 'hjm16-missions')]:
        page.evaluate("KP.go('%s')" % v); page.wait_for_timeout(300)
        check('폰 %s 넘침 없음' % v, overflow(page) <= 0, overflow(page))

    # 부모 폰
    to_account(page, 'nayeong_family'); page.wait_for_timeout(400)
    page.evaluate("KP.ui.view='phanja'; KP.render()"); page.wait_for_timeout(400)
    check('폰 부모 한자 넘침 없음', overflow(page) <= 0, overflow(page))
    shot(page, 'hjm17-parent.png')

if __name__ == '__main__':
    errs = run(flows, width=390, height=844, mobile=True,
               user_agent='Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1')
    print('\n=== 콘솔 오류', len(errs), '건 ===')
    for e in errs[:30]:
        print('  ', e)
    ok = sum(1 for r in R if r[0])
    print('\n%d / %d 통과' % (ok, len(R)))
    for r in R:
        if not r[0]:
            print('  FAIL', r[1], r[2])
