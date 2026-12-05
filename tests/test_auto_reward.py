"""학습지 80% 이상 자동 지급 · 부모 알림(앱 안) 테스트

① 80% 이상 → status:'auto' 기록 1건 · pending 0건, 과목·단원·단계·정답률 필드 확인
② 부모 화면 알림/배지에 노출 (상단 종 배지 + 알림 목록 + 대시보드 카드)
③ '모두 확인' 후 읽음 처리 · 배지 감소
④ 80% 미만은 기록도 알림도 없음
⑤ 콘솔 오류 0 · 기존 승인 흐름(미션) 그대로
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import run, create_accounts, login_as, logout

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = os.path.join(ROOT, 'shots', 'v1.7.1')
os.makedirs(SHOTS, exist_ok=True)
R = []


def check(name, cond, extra=''):
    R.append((bool(cond), name, extra))
    print(('PASS  ' if cond else 'FAIL  ') + name + (('   [' + str(extra) + ']') if extra and not cond else ''))


def st(page):
    return page.evaluate("JSON.parse(JSON.stringify(window.Store.state))")


def play(page, wrong=0):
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


def flows(page, base):
    create_accounts(page)
    login_as(page, 'jihun')
    page.wait_for_timeout(400)

    # ---------- ① 80% 이상 → auto 기록 ----------
    page.evaluate("KP.go('learn')")
    page.wait_for_timeout(250)
    page.evaluate("KP.startQuiz('worksheet', {subject:'math', unit:'m1'})")
    page.wait_for_timeout(350)
    play(page)
    page.wait_for_timeout(400)
    s = st(page)
    autos = [r for r in s['requests'] if r.get('status') == 'auto']
    check('① status:auto 기록 1건', len(autos) == 1, s['requests'])
    check('① pending 0건', len([r for r in s['requests'] if r['status'] == 'pending']) == 0, s['requests'])
    a = autos[0] if autos else {}
    check('① auto:true', a.get('auto') is True, a)
    check('① type=study·title', a.get('type') == 'study' and a.get('title') == '학습지 완료 · 수학', a.get('title'))
    check('① subjectName=수학', a.get('subjectName') == '수학', a.get('subjectName'))
    check('① unitName 있음', bool(a.get('unitName')), a.get('unitName'))
    check('① stage=1 · stageName=기초·연산', a.get('stage') == 1 and a.get('stageName') == '기초·연산', (a.get('stage'), a.get('stageName')))
    check('① total 5 · correct 5 · accuracy 100',
          a.get('total') == 5 and a.get('correct') == 5 and a.get('accuracy') == 100, a)
    check('① p=50 · xp=20', a.get('p') == 50 and a.get('xp') == 20, (a.get('p'), a.get('xp')))
    check('① detail 한 줄 요약', a.get('detail') == (a.get('unitName') or '') + ' · 1단계 기초·연산 · 5문제 중 5문제(100%)', a.get('detail'))
    _res = page.inner_text('.quiz-result')
    check('① 아이 화면 배지 문구', ('🪙 +50P' in _res and '+20XP' in _res) or '포인트 +50P · 경험치 +20 바로 지급' in _res, _res[:200])

    # ---------- ② 부모 알림 ----------
    pn = [n for n in s['notifications'] if n.get('kind') == 'autoStudy']
    check('② 부모 알림 1건 생성', len(pn) == 1, pn)
    txt = pn[0]['text'] if pn else ''
    for piece in ('자동 지급', '수학', a.get('unitName') or 'x', '1단계 기초·연산', '100%', '+50P', '+20XP', '승인 필요 없음'):
        check('② 알림 문구에 "%s"' % piece, piece in txt, txt)
    check('② 부모 알림은 미확인 상태', pn and pn[0]['read'] is False, pn)

    page.evaluate("KP.quizExit()")
    page.evaluate("KP.logout()")
    page.wait_for_timeout(300)
    login_as(page, 'nayeong_family')
    page.wait_for_timeout(500)

    check('② 부모 상단 종 배지 1', page.inner_text('.notifbtn .nbadge').strip() == '1',
          page.inner_text('.notifbtn'))
    page.screenshot(path=os.path.join(SHOTS, '10-parent-dash-auto.png'), full_page=True)
    check('② 대시보드에 오늘 자동 지급 카드', '오늘 자동 지급 1건' in page.inner_text('.page'), page.inner_text('.page')[:300])

    page.click('.notifbtn')
    page.wait_for_timeout(350)
    check('② 알림 목록 진입', page.evaluate("KP.ui.view") == 'pnotif')
    body = page.inner_text('.page')
    check('② 알림 목록에 과목·단원·단계', '수학' in body and (a.get('unitName') or 'x') in body
          and '1단계 기초·연산' in body, body[:400])
    check('② 알림 목록에 승인 필요 없음', '승인 필요 없음' in body, body[:400])
    check('② 알림 목록에 승인 버튼 없음', page.locator('[data-act="approve"]').count() == 0)
    page.screenshot(path=os.path.join(SHOTS, '11-parent-notif.png'), full_page=True)

    # ---------- ③ 읽음 처리 ----------
    page.click('[data-act="pmarkNotif"]')
    page.wait_for_timeout(400)
    s2 = st(page)
    a2 = [r for r in s2['requests'] if r.get('status') == 'auto'][0]
    check('③ readAt 기록', bool(a2.get('readAt')), a2.get('readAt'))
    check('③ 부모 알림 read 처리', all(n['read'] for n in s2['notifications'] if n['childId'] == 'parent'))
    check('③ 배지 사라짐', page.locator('.notifbtn .nbadge').count() == 0,
          page.inner_text('.notifbtn') if page.locator('.notifbtn').count() else '')
    check('③ 새 알림 → 확인함 표시', '확인함' in page.inner_text('.page'))

    # ---------- ⑤ 기존 승인 흐름 유지 ----------
    page.evaluate("KP.parentToKid('jihun')")
    page.wait_for_timeout(300)
    page.evaluate("KP.go('home')")
    page.wait_for_timeout(250)
    page.click('[data-act="askMission"][data-id="read"]')
    page.wait_for_timeout(350)
    s3 = st(page)
    check('⑤ 미션 완료도 자동 지급(auto) — v1.8.0', any(r['type'] == 'mission' and r['status'] == 'auto' for r in s3['requests']), s3['requests'][:2])
    logout(page)
    page.wait_for_timeout(300)
    login_as(page, 'nayeong_family')
    page.wait_for_timeout(400)
    page.evaluate("KP.ui.view='papprove'; KP.render()")
    page.wait_for_timeout(300)
    check('⑤ 승인 대기 0건(모두 자동)', page.locator('[data-act="approve"]').count() == 0)
    s4 = st(page)
    check('⑤ 미션 보상 이미 지급됨', s4['children']['jihun']['p'] == 50 + 30, s4['children']['jihun']['p'])

    # ---------- ④ 80% 미만 → 기록·알림 없음 ----------
    before_auto = len([r for r in s4['requests'] if r.get('status') == 'auto'])
    before_nt = len([n for n in s4['notifications'] if n.get('kind') == 'autoStudy'])
    page.evaluate("KP.parentToKid('jihun')")
    page.wait_for_timeout(300)
    page.evaluate("KP.go('learn')")
    page.wait_for_timeout(250)
    page.evaluate("KP.startQuiz('worksheet', {subject:'math', unit:'m2'})")
    page.wait_for_timeout(350)
    play(page, wrong=2)
    page.wait_for_timeout(400)
    s5 = st(page)
    check('④ 80% 미만은 auto 기록 없음',
          len([r for r in s5['requests'] if r.get('status') == 'auto']) == before_auto, s5['requests'])
    check('④ 80% 미만은 부모 알림 없음',
          len([n for n in s5['notifications'] if n.get('kind') == 'autoStudy']) == before_nt, s5['notifications'])
    check('④ 80% 미만 안내 문구', '80% 넘으면 포인트·경험치를 바로 받아요' in page.inner_text('.quiz-result'))


errs = run(flows, width=390, height=844, mobile=True,
           user_agent='Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Mobile Safari/537.36')
print('\n=== 자동 지급 · 부모 알림 테스트 ===')
ok = sum(1 for c, _, _ in R if c)
for c, name, extra in R:
    if not c:
        print('FAIL  ' + name + '   [' + str(extra) + ']')
print('%d/%d 통과' % (ok, len(R)))
print('콘솔/페이지 오류:', len(errs))
for e in errs[:10]:
    print(e)
sys.exit(0 if ok == len(R) and not errs else 1)
