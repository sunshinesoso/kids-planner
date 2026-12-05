import sys, os, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import run, create_accounts, login_as, to_account

SHOTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'shots')
os.makedirs(SHOTS, exist_ok=True)
R = []
def check(name, cond, extra=''):
    R.append((bool(cond), name, extra))
    print(('PASS  ' if cond else 'FAIL  ') + name + (('   [' + str(extra) + ']') if extra and not cond else ''))
def st(page):
    return page.evaluate("JSON.parse(JSON.stringify(window.Store.state))")
def shot(page, n, full=True):
    page.screenshot(path=os.path.join(SHOTS, n), full_page=full)
def nav(page, view):
    page.click('[data-view="%s"]:visible' % view)
    page.wait_for_timeout(250)

def answer_quiz(page, wrong_idx=None):
    """현재 퀴즈를 끝까지 풀고 결과 화면까지"""
    for i in range(30):
        if page.query_selector('.quiz-result'):
            return
        q = page.evaluate("window.KP.quiz ? {idx: KP.quiz.idx, ans: KP.quiz.questions[KP.quiz.idx].answer, n: KP.quiz.questions[KP.quiz.idx].options.length, done: KP.quiz.done} : null")
        if not q or q.get('done'):
            return
        pick = q['ans'] if (wrong_idx is None or i != wrong_idx) else (q['ans'] + 1) % q['n']
        page.click('[data-act="quizAnswer"][data-i="%d"]' % pick)
        page.wait_for_timeout(80)
        page.click('[data-act="quizNext"]')
        page.wait_for_timeout(80)

def answer_hj_quiz(page):
    """한자 탐험 오늘의 퀴즈를 끝까지"""
    for i in range(40):
        q = page.evaluate("window.KP.hjq ? {idx: KP.hjq.idx, ans: KP.hjq.questions[KP.hjq.idx].answer, done: !!KP.hjq.done} : null")
        if not q or q.get('done'):
            return
        page.click('[data-act="hjPick"][data-i="%d"]' % q['ans'])
        page.wait_for_timeout(70)
        page.click('[data-act="hjNext"]')
        page.wait_for_timeout(70)

def flows(page, base):
    # ---------- 계정 3개 만들고 첫째 로그인 ----------
    create_accounts(page)
    login_as(page, 'jihun'); page.wait_for_timeout(300)
    s = st(page)
    check('계정 3개 생성', all(s['accounts'].get(k) for k in ('parent', 'jihun', 'daon')) and
          s['accounts']['parent']['id'] == 'nayeong_family', s['accounts'].get('parent'))

    # ---------- 1. 미션 요청 → 부모 승인 ----------
    page.click('[data-act="askMission"][data-id="read"]'); page.wait_for_timeout(250)
    s = st(page)
    check('미션 완료 요청 생성', len(s['requests']) == 1 and s['requests'][0]['status'] == 'pending')
    check('아이 화면 승인 대기 표시', page.is_visible('.kh .mrow.wait'))
    to_account(page, 'nayeong_family'); page.wait_for_timeout(300)
    check('부모 대시보드 진입', 'pdash' == page.evaluate('KP.ui.view'))
    page.click('[data-view="papprove"]:visible'); page.wait_for_timeout(250)
    shot(page, 'p1-approve.png')
    page.click('[data-act="approve"]'); page.wait_for_timeout(300)
    s = st(page)
    check('부모 승인 → P 30 지급', s['children']['jihun']['p'] == 30, s['children']['jihun']['p'])
    check('부모 승인 → XP 10 지급', s['children']['jihun']['xp'] == 10)
    check('거래 원장 기록', len(s['ledger']) == 1 and s['ledger'][0]['p'] == 30 and s['ledger'][0]['kind'] == 'mission')
    check('미션 상태 done', s['missionStatus'][s['ui']['day']]['jihun']['read']['state'] == 'done')
    check('둘째 데이터 분리(포인트 0)', s['children']['daon']['p'] == 0 and s['children']['daon']['xp'] == 0 and len(s['children']['daon']['inventory']) == 0)

    # ---------- 2. 학습지 풀이 (4문제 정답, 1문제 오답) ----------
    page.evaluate("KP.parentToKid('jihun')"); page.wait_for_timeout(250)
    nav(page, 'learn')
    page.click('[data-act="startQuiz"][data-mode="worksheet"]'); page.wait_for_timeout(250)
    check('퀴즈 시작', page.is_visible('.quiz-card'))
    shot(page, 'p2-quiz.png', full=False)
    page.click('[data-act="quizAnswer"][data-i="%d"]' % page.evaluate('KP.quiz.questions[0].answer'))
    page.wait_for_timeout(150)
    check('즉시 채점 + 해설 표시', page.is_visible('.feedback.ok') and page.is_visible('.fb-ex'))
    shot(page, 'p3-feedback.png', full=False)
    page.click('[data-act="quizNext"]'); page.wait_for_timeout(150)
    answer_quiz(page, wrong_idx=1)
    page.wait_for_timeout(300)
    check('학습지 결과 화면', page.is_visible('.quiz-result'))
    shot(page, 'p4-result.png', full=False)
    s = st(page)
    check('학습지 시도 기록', len(s['attempts']) == 1 and s['attempts'][0]['total'] == 5)
    check('오답노트 자동 저장', len(s['wrongNotes']) == 1 and s['wrongNotes'][0]['count'] == 1)
    check('학습지 80% → 포인트 즉시 지급', s['children']['jihun']['p'] == 30 + 50, s['children']['jihun']['p'])
    check('학습지 80% → 경험치 즉시 지급', s['children']['jihun']['xp'] == 10 + 20, s['children']['jihun']['xp'])
    check('학습지 원장에 P·XP 함께 기록',
          s['ledger'][0]['kind'] == 'study' and s['ledger'][0]['p'] == 50 and s['ledger'][0]['xp'] == 20, s['ledger'][0])
    check('학습지 승인 요청(pending)은 만들지 않음',
          not any(r['type'] == 'study' and r['status'] == 'pending' for r in s['requests']), s['requests'][:2])
    check('학습지 자동 지급 기록(auto) 1건', len([r for r in s['requests'] if r.get('status') == 'auto']) == 1, s['requests'][:2])

    # 오답노트 화면
    page.click('[data-act="quizExit"]'); page.wait_for_timeout(200)
    page.click('[data-act="learnTab"][data-tab="wrong"]'); page.wait_for_timeout(200)
    check('오답노트·취약점 화면', '많이 틀리는 단원' in page.inner_text('.page'))
    shot(page, 'p5-wrong.png')

    # ---------- 3. 영단어 + 한자 퀴즈 ----------
    page.click('[data-act="learnTab"][data-tab="vocab"]'); page.wait_for_timeout(200)
    page.click('[data-act="startQuiz"][data-mode="vocab"]'); page.wait_for_timeout(200)
    answer_quiz(page); page.wait_for_timeout(250)
    s = st(page)
    check('영단어 완료 → 미션 요청', any(r.get('missionId') == 'vocab' for r in s['requests']))
    page.click('[data-act="quizExit"]'); page.wait_for_timeout(150)
    # 학습 놀이터의 한자 탭 → 한자 탐험 월드 (구형 한자 탭 대체)
    page.click('[data-act="goHj"]'); page.wait_for_timeout(250)
    check('한자 탭 → 한자 탐험 월드', page.locator('.hj-quest').count() > 0)
    page.click('[data-act="hjStartTodayQuiz"]'); page.wait_for_timeout(250)
    answer_hj_quiz(page); page.wait_for_timeout(250)
    s = st(page)
    hj_day = s['children']['jihun']['hanja2']['days'][s['ui']['day']]
    check('한자 퀴즈 기록 저장', hj_day['quiz'] == 1 and hj_day['total'] > 0, hj_day)
    page.click('[data-act="hjExitQuiz"]'); page.wait_for_timeout(150)
    # 한자 일일 퀘스트 5개를 끝내면 한자 미션 완료 요청이 생김
    page.click('[data-act="hjStartLearn"]'); page.wait_for_timeout(200)
    for _ in range(8):
        if page.locator('[data-act="hjAddToday"]').count():
            break
        page.click('[data-act="hjBack"]'); page.wait_for_timeout(120)
    page.click('[data-act="hjAddToday"]'); page.wait_for_timeout(200)
    page.click('[data-act="hjGoWrite"]'); page.wait_for_timeout(250)
    page.click('[data-act="hjReplayWrite"]'); page.wait_for_timeout(250)
    s = st(page)
    check('한자 퀘스트 완료 → 미션 요청', any(r.get('missionId') == 'hanja' for r in s['requests']),
          s['children']['jihun']['hanja2']['days'][s['ui']['day']])

    # ---------- 4. 부모: 가격 조정 → 교환 → 승인 → 게임시간 ----------
    to_account(page, 'nayeong_family'); page.wait_for_timeout(250)
    nav(page, 'pshop')
    inp = page.locator('input[data-change="shopPrice"][data-id="game30"]')
    inp.fill('100'); inp.press('Tab'); page.wait_for_timeout(250)
    s = st(page)
    check('게임 30분 가격 수정', [i for i in s['shop'] if i['id'] == 'game30'][0]['price'] == 100)
    shot(page, 'p6-prices.png')
    # 승인 대기 모두 승인 (영단어·한자 미션 요청 — 학습지 80% 보상은 이미 자동 지급됨)
    nav(page, 'papprove')
    page.click('[data-act="approveAll"]'); page.wait_for_timeout(400)
    s = st(page)
    check('일괄 승인 처리', all(r['status'] == 'approved' for r in s['requests'] if r['type'] in ('study', 'mission') and not r.get('auto')))
    check('학습지 요청은 승인 목록에 없음', not any(r['type'] == 'study' and r['status'] == 'pending' for r in s['requests']), s['requests'][:2])
    check('학습지 보상 반영', s['children']['jihun']['p'] == 30 + 50 + 30 + 20, s['children']['jihun']['p'])

    page.evaluate("KP.parentToKid('jihun')"); page.wait_for_timeout(200)
    nav(page, 'shop')
    bal = page.inner_text('.bal')
    check('아이 상점에 새 가격 반영', '100 P' in page.inner_text('.shop-grid'), bal)
    page.click('[data-act="openItem"][data-id="game30"]'); page.wait_for_timeout(200)
    check('아이템 상세 모달', page.is_visible('.modal'))
    shot(page, 'p7-buy-modal.png', full=False)
    page.click('[data-act="doBuy"]'); page.wait_for_timeout(250)
    s = st(page)
    check('교환 요청 생성', any(r['type'] == 'shop' and r['itemId'] == 'game30' for r in s['requests']))

    to_account(page, 'nayeong_family'); page.wait_for_timeout(200)
    nav(page, 'papprove')
    page.click('[data-act="approve"]'); page.wait_for_timeout(300)
    s = st(page)
    check('교환 승인 → 포인트 차감', s['children']['jihun']['p'] == 130 - 100, s['children']['jihun']['p'])
    check('교환 승인 → 게임시간 충전', s['children']['jihun']['game']['granted'] == 30, s['children']['jihun']['game']['granted'])

    page.evaluate("KP.parentToKid('jihun')"); page.wait_for_timeout(200)
    nav(page, 'game')
    check('게임 남은 시간 30분', '30' in page.inner_text('.game-hero'))
    page.click('[data-act="gameStart"]'); page.wait_for_timeout(1600)
    page.click('[data-act="gameStop"]'); page.wait_for_timeout(300)
    s = st(page)
    check('게임 시작/종료 기록', len(s['children']['jihun']['game']['sessions']) == 1 and s['children']['jihun']['game']['sessions'][0]['minutes'] >= 1)
    page.click('[data-act="manualGame"]'); page.wait_for_timeout(200)
    page.fill('#mgMin', '5'); page.click('[data-act="mgOk"]'); page.wait_for_timeout(300)
    s = st(page)
    check('직접 기록 추가', len(s['children']['jihun']['game']['sessions']) == 2 and s['children']['jihun']['game']['sessions'][0]['manual'])
    check('게임 사용 시간 차감', page.evaluate('Store.gameLeft("jihun")') < 30)
    shot(page, 'p8-game.png')

    # ---------- 5. 캐릭터 아이템 구매 → 장착 ----------
    to_account(page, 'nayeong_family'); page.wait_for_timeout(200)
    nav(page, 'pshop')
    inp = page.locator('input[data-change="shopPrice"][data-id="crown"]')
    inp.fill('10'); inp.press('Tab'); page.wait_for_timeout(200)
    page.evaluate("KP.parentToKid('jihun')"); page.wait_for_timeout(200)
    nav(page, 'shop')
    page.click('[data-act="openItem"][data-id="crown"]'); page.wait_for_timeout(200)
    page.click('[data-act="doBuy"]'); page.wait_for_timeout(200)
    to_account(page, 'nayeong_family'); page.wait_for_timeout(200)
    nav(page, 'papprove')
    page.click('[data-act="approve"]'); page.wait_for_timeout(250)
    s = st(page)
    check('아이템 인벤토리 추가', 'crown' in s['children']['jihun']['inventory'])
    check('첫 구매 시 바로 장착', s['children']['jihun']['equipped']['hat'] == 'crown', s['children']['jihun']['equipped'])
    page.evaluate("KP.parentToKid('jihun')"); page.wait_for_timeout(200)
    nav(page, 'character')
    shot(page, 'p9-character.png')
    check('캐릭터에 장착 반영', page.is_visible('.eq.hat img'))
    shot(page, 'p10-character-equipped.png')
    page.click('[data-act="unequip"][data-slot="hat"]'); page.wait_for_timeout(250)
    s = st(page)
    check('장착 해제', s['children']['jihun']['equipped']['hat'] == '' and not page.is_visible('.eq.hat'))
    page.click('[data-act="equip"][data-slot="hat"][data-id="crown"]'); page.wait_for_timeout(250)
    s = st(page)
    check('다시 장착', s['children']['jihun']['equipped']['hat'] == 'crown')

    # ---------- 6. 모든 미션 완료 보너스 ----------
    nav(page, 'missions')
    page.click('[data-act="askMission"][data-id="doyo"]'); page.wait_for_timeout(150)
    page.click('[data-act="askMission"][data-id="tidy"]'); page.wait_for_timeout(150)
    to_account(page, 'nayeong_family'); page.wait_for_timeout(200)
    nav(page, 'papprove')
    page.click('[data-act="approveAll"]'); page.wait_for_timeout(400)
    s = st(page)
    check('전체 완료 보너스 지급', any(l['kind'] == 'bonus' for l in s['ledger']))
    check('보너스 게임시간 지급', s['children']['jihun']['game']['granted'] == 60, s['children']['jihun']['game']['granted'])
    check('둘째 데이터 그대로', s['children']['daon']['p'] == 0 and len(s['children']['daon']['game']['sessions']) == 0)

    # ---------- 7. 계정 관리: 둘째 비밀번호 변경 ----------
    nav(page, 'psettings')
    check('설정에 계정 관리', page.evaluate("document.querySelectorAll('.acct-row').length") == 3)
    page.fill('#acctPw_daon', '5678')
    page.click('[data-act="saveAcct"][data-who="daon"]'); page.wait_for_timeout(400)
    s = st(page)
    check('둘째 비밀번호 변경 저장', len(s['accounts']['daon']['pw']) == 64 and s['accounts']['daon']['pw'] != s['accounts']['jihun']['pw'])
    page.evaluate("KP.logout()"); page.wait_for_timeout(300)
    page.fill('#loginId', 'daon'); page.fill('#loginPw', '1234')
    page.click('[data-act="doLogin"]'); page.wait_for_timeout(400)
    check('변경 전 비밀번호 거부', page.is_visible('#loginErr') and page.evaluate('KP.ui.mode') == 'auth')
    page.fill('#loginPw', '5678'); page.click('[data-act="doLogin"]'); page.wait_for_timeout(400)
    check('바뀐 비밀번호로 둘째 로그인', page.evaluate('KP.ui.mode') == 'kid' and page.evaluate('KP.ui.childId') == 'daon')

    # ---------- 8. 새로고침 후 데이터 유지 ----------
    page.reload(wait_until='networkidle'); page.wait_for_timeout(500)
    s = st(page)
    check('새로고침 후 데이터 유지', s['children']['jihun']['inventory'] == ['crown'] and s['children']['jihun']['level'] >= 1)
    check('새로고침 후 둘째 세션 유지', page.evaluate('KP.ui.mode') == 'kid' and page.evaluate('KP.ui.childId') == 'daon')

errs = run(flows)
print('\n=== 기능 테스트 ===')
ok = 0
for c, name, extra in R:
    print(('PASS  ' if c else 'FAIL  ') + name + (('   [' + str(extra) + ']') if extra and not c else ''))
    ok += 1 if c else 0
print(f'{ok}/{len(R)} 통과')
print('콘솔/페이지 오류:', len(errs))
for e in errs[:20]: print(e)
