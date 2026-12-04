"""학기 중 시간표 + 세로 분수 — 모바일(390px) 확인"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import run, create_accounts, login_as, to_account

SHOTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'shots')
os.makedirs(SHOTS, exist_ok=True)
FAILS = []

def shot(page, name, full=False):
    page.screenshot(path=os.path.join(SHOTS, name), full_page=full)

def check(label, cond, extra=''):
    if cond:
        print('PASS', label)
    else:
        print('FAIL', label, '|', str(extra)[:300])
        FAILS.append(label)

MOBILE_UA = 'Mozilla/5.0 (Linux; Android 14; SM-S911N) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Mobile Safari/537.36'

def flows(page, base):
    create_accounts(page)
    login_as(page, 'jihun')
    page.wait_for_timeout(350)

    # 일정 탭 (모바일 하단탭)
    page.click('.tabbar button[data-view="schedule"]'); page.wait_for_timeout(300)
    page.click('[data-act="schedDow"][data-dow="2"]'); page.wait_for_timeout(250)
    rows = page.eval_on_selector_all('.timeline .tl-row', """els => els.map(e => (e.querySelector('.tt').textContent||'') + ' ' + (e.querySelector('.tl-t').textContent||''))""")
    check('모바일 지훈 화요일 10블록(영어 방과후 포함)', len(rows) == 10, rows)
    check('모바일 영어 방과후 보임', any('15:50' in r and '영어' in r for r in rows), rows)
    # 화면 밖으로 넘치지 않는지
    over = page.evaluate('document.documentElement.scrollWidth - document.documentElement.clientWidth')
    check('가로 넘침 없음(일정)', over <= 1, over)
    shot(page, 'tt-m1-schedule.png', full=True)

    # 학습 → 분수 문제
    page.click('.tabbar button[data-view="learn"]'); page.wait_for_timeout(250)
    page.click('[data-act="startQuiz"][data-mode="worksheet"][data-subject="math"][data-unit="m2"]')
    page.wait_for_timeout(300)
    # m2는 소수 문제 → 분수가 없을 수 있어 m1로 다시
    page.click('[data-act="quizExit"]'); page.wait_for_timeout(200)
    page.click('[data-act="startQuiz"][data-mode="worksheet"][data-subject="math"][data-unit="m1"]')
    page.wait_for_timeout(350)
    frac = page.eval_on_selector('.q-text', "el => el.querySelectorAll('.frac').length")
    check('모바일 문제에 세로 분수', frac > 0, frac)
    over2 = page.evaluate('document.documentElement.scrollWidth - document.documentElement.clientWidth')
    check('가로 넘침 없음(문제)', over2 <= 1, over2)
    shot(page, 'tt-m2-quiz.png', full=True)

    ans = page.evaluate('window.KP.quiz.questions[window.KP.quiz.idx].answer')
    page.click(f'[data-act="quizAnswer"][data-i="{0 if ans != 0 else 1}"]')
    page.wait_for_timeout(250)
    shot(page, 'tt-m3-quiz-feedback.png', full=True)
    check('모바일 해설에 세로 분수', page.eval_on_selector('.feedback', "el => el.querySelectorAll('.frac').length") > 0, '')

    # 부모 일정 관리
    to_account(page, 'nayeong_family')
    page.wait_for_timeout(300)
    page.click('.tabbar button[data-view="pschedule"]'); page.wait_for_timeout(300)
    over3 = page.evaluate('document.documentElement.scrollWidth - document.documentElement.clientWidth')
    check('가로 넘침 없음(부모 일정)', over3 <= 1, over3)
    check('부모 일정 학기 중', '학기 중' in page.inner_text('.page'), '')
    shot(page, 'tt-m4-parent-schedule.png', full=True)
    page.click('[data-act="schedMode"][data-mode="vacation"]'); page.wait_for_timeout(250)
    shot(page, 'tt-m5-parent-vacation.png', full=True)

errs = run(flows, width=390, height=844, mobile=True, user_agent=MOBILE_UA)
print('ERRORS:', len(errs))
for e in errs[:10]:
    print(' ', e)
print('FAILED CHECKS:', len(FAILS))
for f in FAILS:
    print(' -', f)
sys.exit(1 if FAILS or errs else 0)
