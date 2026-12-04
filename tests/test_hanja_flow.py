import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import run, create_accounts, login_as

SHOTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'shots')
R = []
def check(name, cond, extra=''):
    R.append((bool(cond), name, extra))
    print(('PASS  ' if cond else 'FAIL  ') + name + (('   [' + str(extra) + ']') if extra and not cond else ''))
def shot(page, n, full=True):
    page.screenshot(path=os.path.join(SHOTS, n), full_page=full)

def flows(page, base):
    create_accounts(page); login_as(page, 'jihun'); page.wait_for_timeout(400)
    page.evaluate("KP.goHj('today')"); page.wait_for_timeout(300)

    # 1) 익히기 → 도감 → 퀴즈 → 쓰기(정답 보기) → 5퀘스트 완료
    page.click('[data-act="hjStartLearn"]'); page.wait_for_timeout(300)
    page.click('[data-act="hjBack"]'); page.wait_for_timeout(200)
    page.evaluate("KP.goHj('today')"); page.wait_for_timeout(250)
    page.click('[data-act="hjAddToday"]'); page.wait_for_timeout(250)
    page.click('[data-act="hjStartTodayQuiz"]'); page.wait_for_timeout(300)
    for i in range(30):
        if page.query_selector('.quiz-result'):
            break
        if page.query_selector('[data-act="hjPick"]'):
            ans = page.evaluate("KP.hjq.questions[KP.hjq.idx].answer")
            page.click('[data-act="hjPick"][data-i="%d"]' % ans); page.wait_for_timeout(90)
        page.click('[data-act="hjNext"]'); page.wait_for_timeout(90)
    page.click('[data-act="hjExitQuiz"]'); page.wait_for_timeout(250)
    page.evaluate("KP.goHj('write')"); page.wait_for_timeout(300)
    page.click('[data-act="hjReplayWrite"]'); page.wait_for_timeout(300)
    q = page.evaluate("JSON.stringify(Store.hjQuests('jihun'))")
    print('   quests:', q)
    check('5퀘스트 완료', page.evaluate("Store.hjQuests('jihun').all") is True, q)
    reqs = page.evaluate("Store.state.requests.filter(r=>r.missionId==='hanja').length")
    check('한자 미션 완료 요청 생성', reqs == 1, reqs)
    page.evaluate("KP.goHj('home')"); page.wait_for_timeout(300)
    shot(page, 'hjf01-home-done.png')

    # 2) 복습: 배운 날을 3일 전으로 돌려 기한 도래
    page.evaluate("""(function(){var h=Store.hjState('jihun');
      Object.keys(h.learned).forEach(function(c){h.learned[c].at='2026-12-01'; h.learned[c].last='2026-12-01'; h.learned[c].box=0;});
      Store.save();})()""")
    page.evaluate("KP.goHj('review')"); page.wait_for_timeout(300)
    due = page.evaluate("Store.hjDueList('jihun').length")
    check('복습 대기 생김', due == 5, due)
    shot(page, 'hjf02-review-due.png')
    page.click('[data-act="hjStartReview"]'); page.wait_for_timeout(300)
    for i in range(25):
        if page.query_selector('.quiz-result'):
            break
        if page.query_selector('[data-act="hjPick"]'):
            page.click('[data-act="hjPick"][data-i="0"]'); page.wait_for_timeout(80)
        page.click('[data-act="hjNext"]'); page.wait_for_timeout(80)
    check('복습 결과', page.is_visible('.quiz-result'))
    saved = page.evaluate("Object.keys(Store.hjState('jihun').reviews).length")
    check('복습 기록 저장', saved == 1, saved)
    page.click('[data-act="hjExitQuiz"]'); page.wait_for_timeout(200)

    # 3) 급수 진단
    page.evaluate("KP.goHj('level')"); page.wait_for_timeout(250)
    page.click('[data-act="hjStartDiag"]'); page.wait_for_timeout(300)
    for i in range(20):
        if page.query_selector('.quiz-result'):
            break
        if page.query_selector('[data-act="hjPick"]'):
            page.click('[data-act="hjPick"][data-i="0"]'); page.wait_for_timeout(70)
        page.click('[data-act="hjNext"]'); page.wait_for_timeout(70)
    check('진단 결과', page.is_visible('.quiz-result'))
    diag = page.evaluate("JSON.stringify(Store.hjState('jihun').diag)")
    print('   diag:', diag)
    check('진단 저장', page.evaluate("!!Store.hjState('jihun').diag"))
    page.click('[data-act="hjExitQuiz"]'); page.wait_for_timeout(200)
    page.evaluate("KP.goHj('level')"); page.wait_for_timeout(250)
    shot(page, 'hjf03-level-diag.png')

    # 4) 획 데이터 없는 敎
    page.evaluate("KP.goHj('today'); KP.ui.hjChar='敎'; KP.render()"); page.wait_for_timeout(300)
    check('敎 카드 안내', page.is_visible('.hj-board-md.noanim'))
    page.evaluate("KP.goHj('write'); KP.ui.hjWriteChar='敎'; KP.render()"); page.wait_for_timeout(300)
    cv = page.query_selector('#hjCanvas').bounding_box()
    page.mouse.move(cv['x'] + 40, cv['y'] + 40); page.mouse.down()
    page.mouse.move(cv['x'] + 140, cv['y'] + 140, steps=8); page.mouse.up()
    page.wait_for_timeout(100)
    page.click('[data-act="hjGrade"]'); page.wait_for_timeout(250)
    check('敎 모양 채점', '점' in page.inner_text('#hjScoreBox'), page.inner_text('#hjScoreBox'))

    # 5) 실전 50문항
    page.evaluate("KP.goHj('exam'); KP.ui.hjExamFull=true; KP.ui.hjExamLv='8급'; KP.render()"); page.wait_for_timeout(250)
    page.click('[data-act="hjStartExam"]'); page.wait_for_timeout(300)
    n = page.evaluate("KP.hjq.questions.length")
    check('8급 실전 50문항', n == 50, n)
    types = page.evaluate("JSON.stringify(KP.hjq.questions.reduce((a,q)=>{a[q.type]=(a[q.type]||0)+1;return a},{}))")
    print('   types:', types)
    shot(page, 'hjf04-exam50.png')

    # 6) 부모가 급수·목표 바꾸기
    page.evaluate("KP.logout()"); page.wait_for_timeout(200)
    login_as(page, 'nayeong_family'); page.wait_for_timeout(350)
    page.evaluate("KP.ui.view='phanja'; KP.ui.pchild='jihun'; KP.render()"); page.wait_for_timeout(300)
    page.click('[data-act="phjLevel"][data-lv="7급Ⅱ"]'); page.wait_for_timeout(300)
    check('부모가 급수 변경', page.evaluate("Store.hjState('jihun').level") == '7급Ⅱ')
    page.click('[data-act="phjGoal"][data-lv="6급"]'); page.wait_for_timeout(300)
    check('부모가 목표 변경', page.evaluate("Store.hjState('jihun').goal") == '6급')
    shot(page, 'hjf05-parent.png')

if __name__ == '__main__':
    errs = run(flows, width=1440, height=950)
    print('\n=== 콘솔 오류', len(errs), '건 ===')
    for e in errs[:20]:
        print('  ', e)
    ok = sum(1 for r in R if r[0])
    print('\n%d / %d 통과' % (ok, len(R)))
    for r in R:
        if not r[0]:
            print('  FAIL', r[1], r[2])
