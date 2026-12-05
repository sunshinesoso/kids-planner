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
    shot(page, 'm1-login.png')
    login_as(page, 'daon'); page.wait_for_timeout(300)
    check('아이 화면 하단 탭 없음', page.locator('.tabbar').count() == 0)
    check('상단 메뉴 6개로 이동', page.locator('.kh .menu button').count() == 6)
    shot(page, 'm2-home.png')
    check('홈 가로 넘침 없음', overflow(page) <= 0, overflow(page))

    views = [('schedule', 'm3-schedule'), ('missions', 'm4-missions'), ('learn', 'm5-learn'), ('shop', 'm6-shop'), ('character', 'm7-character'), ('game', 'm8-game'), ('growth', 'm9-growth'), ('books', 'm10-books')]
    for v, n in views:
        page.click('.tabbar button[data-view="%s"]' % v) if page.query_selector('.tabbar button[data-view="%s"]' % v) else page.evaluate("KP.go('%s')" % v)
        page.wait_for_timeout(250)
        check('모바일 %s 넘침 없음' % v, overflow(page) <= 0, overflow(page))
        shot(page, n + '.png')

    # 다온 학습지 풀이
    page.evaluate("KP.go('learn')"); page.wait_for_timeout(200)
    page.click('[data-act="startQuiz"][data-mode="worksheet"]'); page.wait_for_timeout(250)
    shot(page, 'm11-quiz.png', full=False)
    for i in range(8):
        if page.query_selector('.quiz-result'):
            break
        ans = page.evaluate("KP.quiz.questions[KP.quiz.idx].answer")
        page.click('[data-act="quizAnswer"][data-i="%d"]' % ans); page.wait_for_timeout(120)
        page.click('[data-act="quizNext"]'); page.wait_for_timeout(120)
    check('다온 학습지 완료', page.is_visible('.quiz-result'))
    shot(page, 'm12-result.png')
    page.click('[data-act="quizExit"]'); page.wait_for_timeout(200)

    # 다온 영단어
    page.click('[data-act="learnTab"][data-tab="vocab"]'); page.wait_for_timeout(200)
    check('다온 영단어 3개', page.evaluate('Store.vocabToday("daon").words.length') == 3)
    shot(page, 'm13-vocab.png')

    # 부모 모바일
    to_account(page, 'nayeong_family'); page.wait_for_timeout(300)
    shot(page, 'm14-pdash.png')
    check('부모 모바일 넘침 없음', overflow(page) <= 0, overflow(page))
    for v, n in [('papprove', 'm15-approve'), ('pshop', 'm16-shop'), ('pschedule', 'm17-schedule')]:
        page.evaluate("KP.ui.view='%s'; KP.render()" % v); page.wait_for_timeout(250)
        check('부모 모바일 %s 넘침 없음' % v, overflow(page) <= 0, overflow(page))
        shot(page, n + '.png')

    # 폰에서 둘째 화면 들어가기 (상단 아이 화면 버튼 → 곳 선택)
    page.evaluate("KP.ui.view='pdash'; KP.ui.pchild='jihun'; KP.render()"); page.wait_for_timeout(300)
    check('모바일 상단 아이 화면 버튼', page.is_visible('.topbar [data-act="pickKidScreen"]'))
    page.click('.topbar [data-act="pickKidScreen"]'); page.wait_for_timeout(300)
    check('아이 화면 고르기에 첫째·둘째', '다온 화면' in page.inner_text('.modal') and '지훈 화면' in page.inner_text('.modal'))
    shot(page, 'm18-kid-picker.png')
    page.click('.modal [data-act="parentToKid"][data-id="daon"]'); page.wait_for_timeout(400)
    check('폰에서 둘째 화면 열림', page.evaluate("KP.ui.mode") == 'kid' and page.evaluate("KP.ui.childId") == 'daon')
    check('둘째 홈 내용 보임', '오늘의 미션' in page.inner_text('.page'))
    check('둘째 화면 넘침 없음', overflow(page) <= 0, overflow(page))
    shot(page, 'm19-daon.png')
    page.click('.kh-preview [data-act="backToParent"]'); page.wait_for_timeout(300)
    check('폰에서 부모 화면 복귀', page.evaluate("KP.ui.mode") == 'parent')

    # 폰 영단어 발음 버튼
    page.evaluate("KP.session={role:'parent',childId:'daon'}; KP.ui.mode='kid'; KP.ui.childId='daon'; KP.ui.view='learn'; KP.ui.learnTab='vocab'; KP.render()")
    page.wait_for_timeout(300)
    check('폰 영단어 발음 버튼', page.evaluate("document.querySelectorAll('.vcard .spk').length") > 0)
    check('폰 영단어 화면 넘침 없음', overflow(page) <= 0, overflow(page))
    shot(page, 'm20-vocab-speak.png')

errs = run(flows, width=390, height=844, mobile=True,
           user_agent='Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Mobile Safari/537.36')
print(f'{sum(1 for c,_,_ in R if c)}/{len(R)} 통과')
print('콘솔/페이지 오류:', len(errs))
for e in errs[:20]: print(e)
