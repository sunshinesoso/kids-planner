"""v1.7.1 확인용 390px 폰 스크린샷 — 아이콘 수정 + 자동 포인트·경험치 지급 결과 화면"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import run, create_accounts, login_as

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'shots', 'v1.7.1')
os.makedirs(OUT, exist_ok=True)


def shot(page, name, full=False):
    page.screenshot(path=os.path.join(OUT, name), full_page=full)


def play(page, wrong=0):
    for i in range(40):
        q = page.evaluate("window.KP.quiz ? {idx: KP.quiz.idx, ans: KP.quiz.questions[KP.quiz.idx].answer,"
                          " n: KP.quiz.questions[KP.quiz.idx].options.length, done: !!KP.quiz.done} : null")
        if not q or q['done']:
            return
        pick = q['ans'] if i >= wrong else (q['ans'] + 1) % q['n']
        page.click('[data-act="quizAnswer"][data-i="%d"]' % pick)
        page.wait_for_timeout(70)
        page.click('[data-act="quizNext"]')
        page.wait_for_timeout(70)


def flows(page, base):
    create_accounts(page)
    login_as(page, 'jihun')
    page.wait_for_timeout(700)

    # 1) 홈 상단 (종·설정 아이콘)
    shot(page, '01-home-top.png')
    if page.locator('.kh .ktop').count():
        page.locator('.kh .ktop').screenshot(path=os.path.join(OUT, '02-icons-ktop.png'))

    # 2) 이번 주 학습 현황 (수학 학습지 아이콘)
    if page.locator('.kh .p-learn').count():
        page.locator('.kh .p-learn').screenshot(path=os.path.join(OUT, '03-learn-panel.png'))
    page.evaluate("document.querySelector('.kh .p-learn').scrollIntoView({block:'center'})")
    page.wait_for_timeout(350)
    shot(page, '04-learn-scrolled.png')

    # 3) 미션 완료 요청 → 알림 빨간 점이 아이콘과 겹치지 않는지
    page.evaluate("KP.go('home')")
    page.wait_for_timeout(300)
    page.click('[data-act="askMission"][data-id="read"]')
    page.wait_for_timeout(600)
    shot(page, '05-home-unread.png')
    if page.locator('.kh .ktop').count():
        page.locator('.kh .ktop').screenshot(path=os.path.join(OUT, '06-icons-unread.png'))

    # 4) 학습지 80% 이상 → 결과 화면
    page.evaluate("KP.go('learn')")
    page.wait_for_timeout(300)
    page.evaluate("KP.startQuiz('worksheet', {subject:'math', unit:'m1'})")
    page.wait_for_timeout(400)
    play(page, wrong=0)
    page.wait_for_timeout(600)
    shot(page, '07-result-80up.png')

    # 5) 학습지 80% 미만 → 결과 화면
    page.evaluate("KP.quizExit()")
    page.wait_for_timeout(200)
    page.evaluate("KP.go('learn')")
    page.wait_for_timeout(250)
    page.evaluate("KP.startQuiz('worksheet', {subject:'math', unit:'m2'})")
    page.wait_for_timeout(400)
    play(page, wrong=2)
    page.wait_for_timeout(600)
    shot(page, '08-result-below80.png')

    # 6) 부모 승인 화면 (학습지 요청이 쌓이지 않는 모습)
    page.evaluate("KP.quizExit()")
    page.evaluate("KP.logout()")
    page.wait_for_timeout(400)
    login_as(page, 'nayeong_family')
    page.wait_for_timeout(500)
    page.evaluate("KP.ui.view='papprove'; KP.render()")
    page.wait_for_timeout(400)
    shot(page, '09-parent-approve.png')


errs = run(flows, width=390, height=844, mobile=True,
           user_agent='Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Mobile Safari/537.36')
print('ERRORS:', len(errs))
for e in errs[:20]:
    print(e)
