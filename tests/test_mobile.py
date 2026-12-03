import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import run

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
    page.fill('#signId', 'nayeong_family'); page.fill('#signPw', '1234'); page.fill('#signPw2', '1234')
    page.click('[data-act="doSignup"]'); page.wait_for_timeout(300)
    shot(page, 'm1-pick.png')
    page.click('[data-act="pickChild"][data-id="daon"]'); page.wait_for_timeout(300)
    check('모바일 하단 탭바 표시', page.is_visible('.tabbar'))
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
    page.click('.topbar [data-act="pickParent"]'); page.wait_for_timeout(300)
    shot(page, 'm14-pdash.png')
    check('부모 모바일 넘침 없음', overflow(page) <= 0, overflow(page))
    for v, n in [('papprove', 'm15-approve'), ('pshop', 'm16-shop'), ('pschedule', 'm17-schedule')]:
        page.evaluate("KP.ui.view='%s'; KP.render()" % v); page.wait_for_timeout(250)
        check('부모 모바일 %s 넘침 없음' % v, overflow(page) <= 0, overflow(page))
        shot(page, n + '.png')

errs = run(flows, width=390, height=844, mobile=True,
           user_agent='Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Mobile Safari/537.36')
print(f'{sum(1 for c,_,_ in R if c)}/{len(R)} 통과')
print('콘솔/페이지 오류:', len(errs))
for e in errs[:20]: print(e)
