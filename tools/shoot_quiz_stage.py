"""5단계 문제 은행 · 자동 경험치 화면 캡처 (PC 1440 / 모바일 390)

downloads/ 에 저장:
  quiz-stage-pc-1440.png        문제 풀이 화면(단계 표시)
  quiz-xp-badge-pc-1440.png     결과 화면(경험치 자동 지급 배지)
  quiz-stage-up-pc-1440.png     단계 상승 토스트 + 결과
  quiz-stage-mobile-390.png     폰 문제 풀이 화면
  quiz-xp-badge-mobile-390.png  폰 결과 화면
"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'tests'))
from harness import run, create_accounts, login_as

OUT = '/workspace/downloads'
os.makedirs(OUT, exist_ok=True)


def play(page, stop_before_last=False, wrong=0):
    n = page.evaluate("KP.quiz.questions.length")
    for i in range(n):
        if stop_before_last and i == n - 1:
            return
        q = page.evaluate("() => ({ans: KP.quiz.questions[KP.quiz.idx].answer,"
                          " n: KP.quiz.questions[KP.quiz.idx].options.length})")
        pick = q['ans'] if i >= wrong else (q['ans'] + 1) % q['n']
        page.click('[data-act="quizAnswer"][data-i="%d"]' % pick)
        page.wait_for_timeout(120)
        page.click('[data-act="quizNext"]')
        page.wait_for_timeout(120)


def shot(page, name, full=True):
    page.screenshot(path=os.path.join(OUT, name), full_page=full)
    print('saved', os.path.join(OUT, name))


def pc(page, base):
    create_accounts(page)
    login_as(page, 'jihun')
    page.wait_for_timeout(500)
    page.evaluate("KP.parentToKid('jihun')")
    page.wait_for_timeout(200)
    page.evaluate("() => { KP.ui.view = 'learn'; KP.ui.learnTab = 'sheet'; KP.render(); }")
    page.wait_for_timeout(300)
    page.evaluate("KP.startQuiz('worksheet', {subject:'math', unit:'m1'})")
    page.wait_for_timeout(2900)   # 남아 있는 토스트가 사라질 때까지
    # 문제 풀이 화면 (단계 표시 + 보기 하나 고른 상태)
    page.click('[data-act="quizAnswer"][data-i="0"]')
    page.wait_for_timeout(300)
    shot(page, 'quiz-stage-pc-1440.png')

    # 결과 화면 (경험치 자동 지급)
    page.evaluate("() => { Store.state.progress.jihun.m1 = {highRuns: 1, stage: 2}; Store.save(); }")
    page.evaluate("KP.startQuiz('worksheet', {subject:'math', unit:'m1'})")
    page.wait_for_timeout(300)
    play(page)
    page.wait_for_timeout(400)
    shot(page, 'quiz-xp-badge-pc-1440.png')

    # 단계 상승 토스트 (3회째)
    page.evaluate("() => { Store.state.progress.jihun.m1 = {highRuns: 2, stage: 1}; Store.save(); }")
    page.evaluate("KP.quizExit()")
    page.wait_for_timeout(200)
    page.evaluate("KP.startQuiz('worksheet', {subject:'math', unit:'m1'})")
    page.wait_for_timeout(300)
    play(page, stop_before_last=True)
    q = page.evaluate("() => ({ans: KP.quiz.questions[KP.quiz.idx].answer})")
    page.click('[data-act="quizAnswer"][data-i="%d"]' % q['ans'])
    page.wait_for_timeout(200)
    page.click('[data-act="quizNext"]')
    page.wait_for_timeout(450)
    shot(page, 'quiz-stage-up-pc-1440.png')
    print('toast:', page.is_visible('.toast'))


def mobile(page, base):
    create_accounts(page)
    login_as(page, 'daon')
    page.wait_for_timeout(700)
    page.evaluate("() => { KP.ui.view = 'learn'; KP.ui.learnTab = 'sheet'; KP.render(); }")
    page.wait_for_timeout(300)
    page.evaluate("KP.startQuiz('worksheet', {subject:'math', unit:'d-m3'})")
    page.wait_for_timeout(500)
    page.click('[data-act="quizAnswer"][data-i="0"]')
    page.wait_for_timeout(300)
    shot(page, 'quiz-stage-mobile-390.png', full=False)
    page.evaluate("(() => { const q = KP.quiz; q.answers = []; for (let i = 0; i < q.questions.length; i++)"
                  " q.answers.push({qid:q.questions[i].qid, q:q.questions[i].q, options:q.questions[i].options,"
                  " answer:q.questions[i].answer, chosen:q.questions[i].answer, ok:true, explain:q.questions[i].explain});"
                  " q.idx = q.questions.length - 1; q.answered = true; KP.quizNext(); })()")
    page.wait_for_timeout(500)
    shot(page, 'quiz-xp-badge-mobile-390.png', full=False)


errs = run(pc, width=1440, height=950)
print('PC errors', errs[:5])
errs2 = run(mobile, width=390, height=844, mobile=True,
            user_agent='Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1')
print('MOBILE errors', errs2[:5])
