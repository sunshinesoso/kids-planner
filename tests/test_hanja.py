import sys, os, json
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

def draw(page, sel):
    box = page.query_selector(sel).bounding_box()
    cx, cy = box['x'] + box['width'] / 2, box['y'] + box['height'] / 2
    w = box['width'] * 0.28
    page.mouse.move(cx - w, cy - w)
    page.mouse.down()
    for i in range(12):
        page.mouse.move(cx - w + (2 * w) * i / 11, cy - w + (2 * w) * i / 11)
        page.wait_for_timeout(8)
    page.mouse.up()
    page.wait_for_timeout(60)

def flows(page, base):
    create_accounts(page)
    login_as(page, 'jihun'); page.wait_for_timeout(400)
    check('한자 데이터 로드', page.evaluate("window.HJ && HJ.order.length") == 500,
          page.evaluate("window.HJ && HJ.order.length"))
    check('획 데이터 500자 중 499', page.evaluate("Object.keys(HJ_STROKES).length") >= 490,
          page.evaluate("Object.keys(HJ_STROKES).length"))

    # 홈
    page.click('[data-view="hanja"]:visible'); page.wait_for_timeout(500)
    check('한자 홈 대시보드', page.is_visible('.hjx'))
    check('3단 패널', page.eval_on_selector_all('.hj-panel', 'els=>els.length') == 3)
    check('퀘스트 5개', page.eval_on_selector_all('.hj-quest', 'els=>els.length') == 5)
    check('프로필 카드', page.is_visible('.hj-prof'))
    check('오늘의 학습 현황 5줄', page.eval_on_selector_all('.hs-row', 'els=>els.length') == 5)
    check('바로가기 8개', page.eval_on_selector_all('.hj-sc', 'els=>els.length') == 8)
    check('부모 대시보드 카드 없음', '부모 대시보드' not in page.inner_text('.page'))
    check('오늘의 한자 학습 카드', page.is_visible('.hjl-char'))
    check('쓰기 캔버스', page.is_visible('#hjHomeCanvas'))
    shot(page, 'hj01-home.png')
    check('PC 홈 넘침 없음', overflow(page) <= 0, overflow(page))
    # 홈에서 바로 따라쓰기 채점
    bb = page.query_selector('#hjHomeCanvas').bounding_box()
    page.mouse.move(bb['x'] + 30, bb['y'] + 30); page.mouse.down()
    page.mouse.move(bb['x'] + 120, bb['y'] + 120, steps=8); page.mouse.up(); page.wait_for_timeout(80)
    page.click('[data-act="hjHomeGrade"]'); page.wait_for_timeout(300)
    check('홈 쓰기 채점', '점' in page.inner_text('#hjHomeScore'), page.inner_text('#hjHomeScore'))
    shot(page, 'hj01b-home-grade.png')
    # 사자성어 · 게임 진입
    page.click('[data-act="hjSub"][data-sub="idiom"]'); page.wait_for_timeout(350)
    check('사자성어 화면', page.is_visible('.hj-idgrid'))
    page.click('.hj-idcard'); page.wait_for_timeout(300)
    check('사자성어 뜻 보기', page.evaluate("Object.keys(Store.hjState('jihun').idioms).length") >= 1)
    shot(page, 'hj01c-idiom.png')
    page.click('[data-act="hjSub"][data-sub=""]'); page.wait_for_timeout(350)
    page.click('[data-act="hjSub"][data-sub="game"]'); page.wait_for_timeout(300)
    page.click('[data-act="hjGameStart"]'); page.wait_for_timeout(400)
    check('한자 게임 시작', page.is_visible('#hjGameTime'))
    page.click('[data-act="hjGamePick"][data-i="0"]'); page.wait_for_timeout(200)
    check('게임 문제 넘어감', page.is_visible('.quiz-card'))
    page.click('[data-act="hjGameStop"]'); page.wait_for_timeout(300)
    check('게임 결과', '문제' in page.inner_text('.page'))
    page.evaluate("KP.ui.hjSub=''; KP.render()"); page.wait_for_timeout(300)

    # 급수
    page.click('[data-act="hjTab"][data-tab="level"]'); page.wait_for_timeout(300)
    shot(page, 'hj02-level.png')
    check('급수 로드맵 7개', page.eval_on_selector_all('.hj-node', 'els=>els.length') == 7)
    check('급수 넘침 없음', overflow(page) <= 0, overflow(page))

    # 오늘의 한자
    page.click('[data-act="hjTab"][data-tab="today"]'); page.wait_for_timeout(300)
    shot(page, 'hj03-today.png')
    n = page.eval_on_selector_all('.hj-tcard', 'els=>els.length')
    check('오늘 한자 5자', n == 5, n)

    # 한자 카드
    page.click('.hj-tcard'); page.wait_for_timeout(500)
    check('한자 카드 열림', page.is_visible('.hj-charcard'))
    check('단어 목록 있음', page.eval_on_selector_all('.hj-word', 'els=>els.length') >= 1)
    check('헷갈리는 한자 있음', page.eval_on_selector_all('.hj-ctile', 'els=>els.length') >= 1)
    check('획순 svg 있음', page.eval_on_selector_all('.hj-svg', 'els=>els.length') >= 1)
    shot(page, 'hj04-char.png')
    page.click('[data-act="hjStep"][data-step="2"]'); page.wait_for_timeout(300)
    shot(page, 'hj05-char-step.png')
    page.click('[data-act="hjStep"][data-step="0"]'); page.wait_for_timeout(250)

    # 따라쓰기
    page.click('[data-act="hjGoWrite"]'); page.wait_for_timeout(500)
    check('쓰기 화면', page.is_visible('#hjCanvas'))
    shot(page, 'hj06-write.png')
    draw(page, '#hjCanvas'); draw(page, '#hjCanvas')
    page.click('[data-act="hjGrade"]'); page.wait_for_timeout(300)
    check('채점 결과 표시', '점' in (page.inner_text('#hjScoreBox') or ''), page.inner_text('#hjScoreBox'))
    shot(page, 'hj07-write-graded.png')

    # 도감 넣기
    page.click('[data-act="hjTab"][data-tab="today"]'); page.wait_for_timeout(300)
    page.click('[data-act="hjAddToday"]'); page.wait_for_timeout(300)
    check('도감에 5자', page.evaluate("Store.hjCounts('jihun').total") == 5, page.evaluate("Store.hjCounts('jihun').total"))

    # 오늘 퀴즈
    page.click('[data-act="hjStartTodayQuiz"]'); page.wait_for_timeout(400)
    check('오늘 퀴즈 시작', page.is_visible('.quiz-card'))
    shot(page, 'hj08-quiz.png')
    for i in range(30):
        if page.query_selector('.quiz-result'):
            break
        if page.query_selector('[data-act="hjPick"]'):
            ans = page.evaluate("KP.hjq.questions[KP.hjq.idx].answer")
            page.click('[data-act="hjPick"][data-i="%d"]' % ans); page.wait_for_timeout(120)
        page.click('[data-act="hjNext"]'); page.wait_for_timeout(120)
    check('오늘 퀴즈 결과', page.is_visible('.quiz-result'))
    shot(page, 'hj09-quiz-result.png')
    page.click('[data-act="hjExitQuiz"]'); page.wait_for_timeout(250)

    # 복습 (오늘 배운 한자는 내일부터 → 비어 있음)
    page.click('[data-act="hjTab"][data-tab="review"]'); page.wait_for_timeout(300)
    shot(page, 'hj10-review.png')
    check('복습 칸 4개', page.eval_on_selector_all('.hj-box', 'els=>els.length') == 4)

    # 도감
    page.click('[data-act="hjTab"][data-tab="dex"]'); page.wait_for_timeout(400)
    shot(page, 'hj11-dex.png')
    check('도감 타일 있음', page.eval_on_selector_all('.hj-dextile', 'els=>els.length') > 0)
    check('도감 전체 500자', (lambda: (page.click('[data-act="hjDexLv"][data-lv="all"]'), page.wait_for_timeout(400), page.eval_on_selector_all('.hj-dextile', 'els=>els.length'))[-1])() == 500)
    check('도감 넘침 없음', overflow(page) <= 0, overflow(page))

    # 모의시험 (미니 10문항)
    page.click('[data-act="hjTab"][data-tab="exam"]'); page.wait_for_timeout(300)
    shot(page, 'hj12-exam.png')
    page.click('[data-act="hjStartExam"]'); page.wait_for_timeout(400)
    check('시험 시작', page.is_visible('.quiz-card'))
    wrote = 0
    for i in range(30):
        if page.query_selector('.quiz-result'):
            break
        if page.query_selector('#hjExamCanvas'):
            draw(page, '#hjExamCanvas')
            page.click('[data-act="hjExamGrade"]'); page.wait_for_timeout(250)
            wrote += 1
        elif page.query_selector('[data-act="hjPick"]'):
            ans = page.evaluate("KP.hjq.questions[KP.hjq.idx].answer")
            page.click('[data-act="hjPick"][data-i="%d"]' % ans); page.wait_for_timeout(100)
        page.click('[data-act="hjNext"]'); page.wait_for_timeout(120)
    check('쓰기 문제 있었음', wrote >= 1, wrote)
    check('시험 결과', page.is_visible('.quiz-result'))
    shot(page, 'hj13-exam-result.png')
    check('시험 기록 저장', page.evaluate("Store.hjState('jihun').exams.length") >= 1)
    page.click('[data-act="hjExitQuiz"]'); page.wait_for_timeout(250)

    # 부모 화면
    to_account(page, 'nayeong_family'); page.wait_for_timeout(400)
    page.click('[data-view="phanja"]:visible'); page.wait_for_timeout(400)
    check('부모 한자 관리', page.is_visible('.hj-dexsum'))
    shot(page, 'hj14-parent.png')
    check('부모 한자 넘침 없음', overflow(page) <= 0, overflow(page))

    # 기존 화면 회귀
    for v, n in [('pschedule', 'hj15-pschedule'), ('papprove', 'hj16-papprove')]:
        page.evaluate("KP.ui.view='%s'; KP.render()" % v); page.wait_for_timeout(250)
        check('부모 %s 넘침 없음' % v, overflow(page) <= 0, overflow(page))

def after(page):
    print('\n콘솔/네트워크 오류:', len(page))
    for e in page[:20]:
        print('  ', e)

if __name__ == '__main__':
    errs = run(flows, width=1440, height=950)
    print('\n=== 콘솔 오류', len(errs), '건 ===')
    for e in errs[:30]:
        print('  ', e)
    ok = sum(1 for r in R if r[0])
    print('\n%d / %d 통과' % (ok, len(R)))
    for r in R:
        if not r[0]:
            print('  FAIL', r[1], r[2])
