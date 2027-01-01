"""5단계 문제 은행 · 자동 포인트/경험치 테스트

① 80% 이상이면 포인트(P)·경험치(XP)를 함께 즉시 지급하고 부모 승인 요청을 만들지 않음
② 80% 미만이면 지급 없음
③ 같은 단원 80% 3회 → 단계 상승, 다음 세트는 경험치가 늘어남
④ 단계별로 문제가 다르게 출제됨 (문제은행 5단계 + 변형 문제)
⑤ 콘솔 오류 0건 · 생성기 200회 검사
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import run, create_accounts, login_as

R = []


def check(name, cond, extra=''):
    R.append((bool(cond), name, extra))
    print(('PASS  ' if cond else 'FAIL  ') + name + (('   [' + str(extra) + ']') if extra and not cond else ''))


def st(page):
    return page.evaluate("JSON.parse(JSON.stringify(window.Store.state))")


def go_learn(page):
    page.evaluate("KP.parentToKid('jihun')")
    page.wait_for_timeout(150)
    if page.evaluate("KP.ui.view") != 'learn':
        page.click('[data-view="learn"]:visible')
        page.wait_for_timeout(200)
    if page.evaluate("KP.ui.learnTab || 'sheet'") != 'sheet':
        page.click('[data-act="learnTab"][data-tab="sheet"]')
        page.wait_for_timeout(150)


def start_unit(page, unit='m1'):
    """학습지 탭에서 특정 단원 퀴즈 시작"""
    page.evaluate("KP.startQuiz('worksheet', {subject:'math', unit:'%s'})" % unit)
    page.wait_for_timeout(200)


def play(page, wrong=0):
    """현재 퀴즈를 끝까지 (앞에서 wrong 문제만 틀림)"""
    for i in range(40):
        q = page.evaluate("window.KP.quiz ? {idx: KP.quiz.idx, ans: KP.quiz.questions[KP.quiz.idx].answer,"
                          " n: KP.quiz.questions[KP.quiz.idx].options.length, done: !!KP.quiz.done} : null")
        if not q or q['done']:
            return
        pick = q['ans'] if i >= wrong else (q['ans'] + 1) % q['n']
        page.click('[data-act="quizAnswer"][data-i="%d"]' % pick)
        page.wait_for_timeout(60)
        page.click('[data-act="quizNext"]')
        page.wait_for_timeout(60)


def study_rows(s):
    """kind='study' 원장 — 새 규칙에서는 P와 XP가 함께 찍힌다"""
    return [l for l in s['ledger'] if l['kind'] == 'study']


def study_reqs(s):
    """부모 승인을 기다리는 학습지 요청 — 자동 지급(status:'auto')은 제외"""
    return [r for r in s['requests'] if r['type'] == 'study' and r['status'] == 'pending']


def auto_reqs(s):
    return [r for r in s['requests'] if r.get('status') == 'auto']


def flows(page, base):
    create_accounts(page)
    login_as(page, 'jihun')
    page.wait_for_timeout(400)
    go_learn(page)

    # ---------- ④-1 단계 표시 & 처음 단계는 1단계 ----------
    card = page.inner_text('.unit-grid')
    check('단원 카드에 현재 단계 표시', '1단계 · 기초·연산' in card, card[:200])
    check('단원 카드에 80% 달성 횟수 표시', '80% 0회' in card)

    start_unit(page, 'm1')
    q1 = page.evaluate("() => ({stage: KP.quiz.stage, sub: KP.quiz.subtitle, stages: KP.quiz.questions.map(q => q.stage),"
                       " gen: KP.quiz.questions.filter(q => q.gen).length, n: KP.quiz.questions.length})")
    check('퀴즈 상단에 현재 단계 이름', '1단계 · 기초·연산' in q1['sub'], q1['sub'])
    check('학습지 5문제 출제', q1['n'] == 5, q1['n'])
    check('1단계 세트는 1~2단계에서 출제', set(q1['stages']) <= {1, 2} and 1 in q1['stages'], q1['stages'])
    check('숫자 변형 문제가 섞여 나옴', q1['gen'] >= 1, q1['gen'])
    check('문제 칩에 단계 표시', '1단계' in page.inner_text('.q-meta'), page.inner_text('.q-meta')[:120])

    # ---------- ① 100% → 포인트·경험치 즉시 지급 ----------
    play(page)
    page.wait_for_timeout(250)
    s = st(page)
    rows = study_rows(s)
    check('① 80% 이상 → 원장에 P·XP 함께 기록',
          len(rows) == 1 and rows[0]['p'] == 50 and rows[0]['xp'] == 20, rows)
    check('① 지급 XP = 기본 20 (1단계)', rows and rows[0]['xp'] == 20, rows and rows[0]['xp'])
    check('① 지급 P = 학습지 1세트 포인트 50', rows and rows[0]['p'] == 50, rows and rows[0]['p'])
    check('① 아이 포인트에 바로 반영', s['children']['jihun']['p'] == 50, s['children']['jihun']['p'])
    check('① 경험치에 바로 반영', s['children']['jihun']['xp'] == 20, s['children']['jihun']['xp'])
    check('① 승인 요청을 만들지 않음', len(study_reqs(s)) == 0, study_reqs(s))
    check('① 자동 지급 기록 1건', len(auto_reqs(s)) == 1, auto_reqs(s))
    check('① 승인 대기 전체 0건', len([r for r in s['requests'] if r['status'] == 'pending']) == 0, s['requests'])
    res = page.inner_text('.quiz-result')
    check('① 결과 화면에 P·XP 즉시 지급 배지',
          ('🪙 +50P' in res and '+20XP' in res) or ('포인트 +50P · 경험치 +20 바로 지급' in res), res[:400])
    check('① 결과 화면에 승인 요청 카드 없음', '승인 요청' not in res, res[-300:])
    s = st(page)
    check('① 진행 상태 highRuns 1 · stage 1', s['progress']['jihun']['m1'] == {'highRuns': 1, 'stage': 1},
          s['progress']['jihun']['m1'])

    # ---------- ② 80% 미만 → 지급 없음 ----------
    page.click('[data-act="quizExit"]')
    page.wait_for_timeout(200)
    start_unit(page, 'm1')
    play(page, wrong=2)          # 3/5 = 60%
    page.wait_for_timeout(250)
    s2 = st(page)
    check('② 80% 미만이면 원장에 추가 없음', len(study_rows(s2)) == len(rows), study_rows(s2))
    check('② 80% 미만이면 포인트 그대로', s2['children']['jihun']['p'] == 50, s2['children']['jihun']['p'])
    check('② 80% 미만이면 승인 요청도 없음', len(study_reqs(s2)) == 0, study_reqs(s2))
    check('② 80% 미만이면 highRuns 그대로', s2['progress']['jihun']['m1']['highRuns'] == 1,
          s2['progress']['jihun']['m1'])
    res2 = page.inner_text('.quiz-result')
    check('② 80% 미만 안내 문구', '80% 넘으면 포인트·경험치를 바로 받아요' in res2, res2[:300])
    check('② 80% 미만엔 배지 없음', '바로 지급!' not in res2, res2[:200])

    # ---------- ③ 3회 달성 → 단계 상승 ----------
    page.evaluate("() => { Store.state.progress.jihun.m1 = {highRuns: 2, stage: 1}; Store.save(); }")
    page.click('[data-act="quizExit"]')
    page.wait_for_timeout(200)
    start_unit(page, 'm1')
    play(page)
    page.wait_for_timeout(300)
    s3 = st(page)
    pr = s3['progress']['jihun']['m1']
    check('③ 3회째에 단계 상승', pr['highRuns'] == 3 and pr['stage'] == 2, pr)
    check('③ 세트 경험치는 그 단계 기준(1단계 20)', study_rows(s3)[0]['xp'] == 20, study_rows(s3)[0])
    res3 = page.inner_text('.quiz-result')
    check('③ 단계 상승 알림 표시', '난이도가 2단계 · 개념·기본' in res3 and '올라갔어요' in res3, res3[:400])

    page.click('[data-act="quizExit"]')
    page.wait_for_timeout(200)
    start_unit(page, 'm1')
    q4 = page.evaluate("() => ({stage: KP.quiz.stage, sub: KP.quiz.subtitle})")
    check('③ 다음 세트는 2단계로 시작', q4['stage'] == 2 and '2단계 · 개념·기본' in q4['sub'], q4)
    play(page)
    page.wait_for_timeout(250)
    s4 = st(page)
    check('③ 2단계 경험치는 23 (20 × 1.15)', study_rows(s4)[0]['xp'] == 23, study_rows(s4)[0])

    # ---------- ④-2 5단계 출제 ----------
    page.evaluate("() => { Store.state.progress.jihun.m1 = {highRuns: 12, stage: 5}; Store.save(); }")
    page.click('[data-act="quizExit"]')
    page.wait_for_timeout(200)
    start_unit(page, 'm1')
    q5 = page.evaluate("() => ({stage: KP.quiz.stage, sub: KP.quiz.subtitle,"
                       " stages: KP.quiz.questions.map(q => q.stage)})")
    check('④ 5단계 세트는 4~5단계 위주', q5['stage'] == 5 and min(q5['stages']) >= 4, q5)
    check('④ 5단계 이름 표시', '5단계 · 최상위 심화' in q5['sub'], q5['sub'])
    check('④ 단계마다 문제가 다르게 출제', set(q5['stages']) != set(q1['stages']), (q1['stages'], q5['stages']))
    page.click('[data-act="quizExit"]')
    page.wait_for_timeout(150)

    # ---------- ③-2 최근 출제 제외 ----------
    page.evaluate("() => { Store.state.progress.jihun.m1 = {highRuns: 0, stage: 1}; Store.save(); }")
    page.evaluate("KP.state = null; Store.state.recentQuiz = []; Store.save();")
    start_unit(page, 'm1')
    first = page.evaluate("KP.quiz.questions.map(q => q.qid)")
    page.evaluate("KP.quizExit()")
    page.wait_for_timeout(100)
    start_unit(page, 'm1')
    second = page.evaluate("KP.quiz.questions.map(q => q.qid)")
    check('최근 출제 문제는 다음 세트에서 피함', len(set(first) & set(second)) == 0, (first, second))
    check('최근 출제 목록 40개까지만 저장', page.evaluate("Store.state.recentQuiz.length") <= 40,
          page.evaluate("Store.state.recentQuiz.length"))
    page.evaluate("KP.quizExit()")
    page.wait_for_timeout(100)

    # ---------- ④-3 생성기 200회 검사 ----------
    gen = page.evaluate("""() => {
      const units = ['m1','m2','m3','m4','m5','m6','m7','m8','m9','m10','d-m1','d-m2','d-m3','d-m4','d-m5','d-m6','d-m7','d-m8','d-m9'];
      const fails = []; let count = 0;
      units.forEach(u => {
        KP.gen.list(u).forEach(tpl => {
          for (let i = 0; i < 200; i++) {
            let v;
            count++;
            try { v = KP.gen.make(tpl, 1 + Math.floor(Math.random() * 1000000000)); }
            catch (e) { fails.push([tpl.id, '생성실패', String(e && e.message)]); continue; }
            if (v.options.length < 4) fails.push([tpl.id, '보기수', v.q]);
            if (new Set(v.options).size !== v.options.length) fails.push([tpl.id, '보기중복', v.q, v.options]);
            if (v.options[v.answer] !== v.correct) fails.push([tpl.id, '정답인덱스', v.q, v.options, v.answer, v.correct]);
            if (String(v.explain).indexOf(v.correct) < 0) fails.push([tpl.id, '해설수치', v.q, v.explain, v.correct]);
            if (!(v.stage >= 1 && v.stage <= 5)) fails.push([tpl.id, '단계', v.stage]);
            if (!v.qid || !/^gen\\|/.test(v.qid)) fails.push([tpl.id, 'qid', v.qid]);
          }
        });
      });
      return { count, fails: fails.slice(0, 12), total: fails.length,
               tpls: units.map(u => u + ':' + KP.gen.list(u).length) };
    }""")
    tpl_total = page.evaluate("KP.gen.templates.length")
    check('④ 생성기 200회 × %d템플릿 검사' % tpl_total, gen['total'] == 0, gen['fails'])
    check('④ 생성기 검사 표본 수', gen['count'] == 200 * tpl_total, gen['count'])
    print('   템플릿:', gen['tpls'])

    # ---------- ⑤ 마이그레이션/Firebase 동기화 필드 ----------
    old = page.evaluate("""() => {
      const s = JSON.parse(JSON.stringify(Store.state));
      delete s.progress; delete s.recentQuiz; delete s.settings;
      s.settings = { gemini: { key: '', model: 'x' }, firebase: { config: null, code: '', enabled: true } };
      const m = Store.migrate(s);
      return { progress: typeof m.progress, recent: Array.isArray(m.recentQuiz),
               payload: !!Store.cloud.payload().state.progress };
    }""")
    check('⑤ 기존 계정에 progress·recentQuiz 기본값', old['progress'] == 'object' and old['recent'], old)
    check('⑤ 동기화 데이터에 progress 포함', old['payload'], old)

    # ---------- ⑥ 부모 화면 ----------
    page.evaluate("KP.parentToKid('jihun')")
    page.wait_for_timeout(150)
    page.evaluate("KP.logout()")
    page.wait_for_timeout(200)
    login_as(page, 'nayeong_family')
    page.wait_for_timeout(300)
    page.click('[data-view="plearn"]:visible')
    page.wait_for_timeout(250)
    body = page.inner_text('.page')
    check('⑥ 부모 학습 관리에 단계·80% 횟수', '단계 ·' in body and '80%' in body, body[:200])
    check('⑥ 부모 학습 관리에 자동 지급 안내', '부모 승인 없이' in body, body[:300])
    check('⑥ 부모 화면에 변형 문제 표시', '변형' in body, body[:200])


errs = run(flows)
print('\n=== 5단계 · 자동 포인트/경험치 테스트 ===')
ok = 0
for c, name, extra in R:
    print(('PASS  ' if c else 'FAIL  ') + name + (('   [' + str(extra) + ']') if extra and not c else ''))
    ok += 1 if c else 0
print('%d/%d 통과' % (ok, len(R)))
print('콘솔/페이지 오류:', len(errs))
for e in errs[:20]:
    print(e)
check('⑤ 콘솔 오류 0건', len(errs) == 0, errs[:5])
sys.exit(0 if ok == len(R) and not errs else 1)
