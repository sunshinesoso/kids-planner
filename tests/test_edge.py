import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import run, create_accounts, login_as, to_account

R=[]
def check(n,c,e=''):
    R.append((bool(c),n,e)); print(('PASS  ' if c else 'FAIL  ')+n+(('   ['+str(e)+']') if e and not c else ''))

def flows(page, base):
    create_accounts(page)
    login_as(page, 'jihun'); page.wait_for_timeout(300)

    # 레벨업
    page.evaluate("Store.addLedger('jihun',{p:0,xp:250,kind:'test',note:'xp test'}); Store.save()")
    s = page.evaluate("JSON.parse(JSON.stringify(Store.state.children.jihun))")
    check('레벨업 계산', s['level'] == 2 and s['xp'] == 150, (s['level'], s['xp']))

    # 포인트 부족 교환 차단
    r = page.evaluate("Store.requestShop('jihun','game30',1)")
    check('포인트 부족 시 교환 차단', 'error' in r, r)

    # 거절 → 사유 알림 + 미션 초기화
    page.evaluate("Store.setMissionState('jihun','tidy',null); KP.go('missions')")
    page.wait_for_timeout(200)
    page.click('[data-act="askMission"][data-id="tidy"]'); page.wait_for_timeout(200)
    to_account(page, 'nayeong_family'); page.wait_for_timeout(200)
    page.evaluate("KP.ui.view='papprove'; KP.render()"); page.wait_for_timeout(200)
    page.click('[data-act="reject"]'); page.wait_for_timeout(200)
    page.fill('#rejectReason','오늘은 장난감을 다 정리하고 다시 신청해요')
    page.click('[data-act="rejectOk"]'); page.wait_for_timeout(300)
    s = page.evaluate("JSON.parse(JSON.stringify(Store.state))")
    check('거절 사유 저장', any(r.get('reason','').startswith('오늘은') for r in s['requests']))
    check('거절 시 미션 상태 초기화', not (s['missionStatus'].get(s['ui']['day'],{}).get('jihun',{}).get('tidy')))
    check('거절 알림 생성', any('거절' in n['text'] for n in s['notifications'] if n['childId']=='jihun'))

    # 오답 다시 풀기
    page.evaluate("""() => {
      const S = Store.state;
      S.children.jihun.p = 0;
      Store.recordAttempt('jihun','math','dummy',[
        {qid:'t|1', q:'테스트 문제', options:['A','B','C','D'], answer:0, chosen:2, ok:false, explain:'해설', subjectName:'수학', q: '테스트 문제'}]);
      Store.save();
      KP.ui.childId='jihun'; KP.ui.mode='kid';
    }""")
    page.wait_for_timeout(200)
    before = page.evaluate("Store.wrongList('jihun').length")
    page.evaluate("KP.ui.view='learn'; KP.ui.learnTab='wrong'; KP.startQuiz('wrong')")
    page.wait_for_timeout(300)
    for i in range(5):
        if page.query_selector('.quiz-result'): break
        ans = page.evaluate("KP.quiz.questions[KP.quiz.idx].answer")
        page.click('[data-act="quizAnswer"][data-i="%d"]' % ans); page.wait_for_timeout(120)
        page.click('[data-act="quizNext"]'); page.wait_for_timeout(120)
    after = page.evaluate("Store.wrongList('jihun').length")
    check('오답 다시 풀기 → 해결 처리', before == 1 and after == 0, (before, after))

    # AI 키 없음 → 설정 안내 (키 입력칸 대신)
    page.evaluate("KP.ui.mode='parent'; KP.ui.view='plearn'; KP.render()"); page.wait_for_timeout(300)
    check('Gemini 키 없으면 설정 안내', '설정에서 Gemini API 키를 먼저 입력해 주세요' in page.inner_text('#app'))
    check('키 없으면 생성 버튼 없음', page.query_selector('[data-act="aiGenerate"]') is None)
    check('키 없으면 학습 관리에 키 입력칸 없음', page.query_selector('#gemKey') is None)

    # 키 저장 후 생성 폼 노출 (실제 API 호출은 하지 않음 — 단원 빈 값 검증까지만)
    page.evaluate("Store.state.settings.gemini.key='AIzaTESTONLY'; Store.save(); KP.render();")
    page.wait_for_timeout(250)
    check('키 있으면 생성 버튼 노출', page.query_selector('[data-act="aiGenerate"]') is not None)
    page.click('[data-act="aiGenerate"]'); page.wait_for_timeout(250)
    txt = page.inner_text('#aiStatus')
    check('단원 비우면 안내', '단원 이름' in txt, txt)
    page.evaluate("Store.state.settings.gemini.key=''; Store.save(); KP.render();")

    # firebaseConfig 파서
    cfg = page.evaluate("Store.cloud.parseConfig('const firebaseConfig = { apiKey: \"k\", projectId: \"p\", appId: \"a\" };')")
    check('firebaseConfig 파싱', cfg and cfg.get('projectId') == 'p', cfg)

    # 서비스워커 등록/캐시
    page.wait_for_timeout(1200)
    sw = page.evaluate("navigator.serviceWorker.getRegistrations().then(r=>r.length)")
    check('서비스워커 등록', sw >= 1, sw)
    cached = page.evaluate("caches.keys().then(k=>k)")
    check('오프라인 캐시 생성', any('kids-planner' in k for k in cached), cached)

    # 다온 데이터 분리 (미션 상태/알림/오답)
    s = page.evaluate("JSON.parse(JSON.stringify(Store.state))")
    check('다온 미션 상태 비어 있음', not s['missionStatus'].get(s['ui']['day'],{}).get('daon'))
    check('다온 오답 없음', len([w for w in s['wrongNotes'] if w['childId']=='daon'])==0)

errs = run(flows)
print(f'{sum(1 for c,_,_ in R if c)}/{len(R)} 통과')
print('오류', len(errs))
for e in errs[:10]: print(e)
