"""코인(P)·다이아(D) 분리 테스트 (v1.8.0)

① 학습지 4~5단계 세트 100% → +2D · 80% → +1D · 1~3단계만이면 D 없음
② 난이도 단계 상승 → +3D (한 번만)
③ 한자·영단어 확인 퀴즈 만점 → +2D (같은 날 한 번)
④ 7일 연속 출석 → +5D (한 번)
⑤ 다이아 상점 구매 즉시 차감 · 부족하면 차단(음수 없음) · 부모 알림만
⑥ 착용한 꾸미기(모자·칭호·테두리)가 히어로·캐릭터에 보임
⑦ 기존 코인·게임시간 흐름 유지
⑧ 콘솔 오류 0
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import run, create_accounts, login_as, to_account

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = os.path.join(ROOT, 'shots', 'v1.8.0')
R = []


def check(name, cond, extra=''):
    R.append((bool(cond), name, extra))
    print(('PASS  ' if cond else 'FAIL  ') + name + (('   [' + str(extra) + ']') if extra and not cond else ''))


def st(page):
    return page.evaluate('Store.state')


def d_of(page, cid='jihun'):
    return page.evaluate("Store.state.children['%s'].d || 0" % cid)


def play(page, wrong=0):
    """지금 열린 퀴즈를 끝까지 푼다. wrong 만큼 일부러 틀린다."""
    n = page.evaluate('KP.quiz.questions.length')
    for i in range(n):
        ans = page.evaluate('KP.quiz.questions[KP.quiz.idx].answer')
        opts = page.evaluate('KP.quiz.questions[KP.quiz.idx].options.length')
        pick = ans if i >= wrong else (ans + 1) % opts
        page.click('[data-act="quizAnswer"][data-i="%d"]' % pick)
        page.wait_for_timeout(50)
        page.click('[data-act="quizNext"]')
        page.wait_for_timeout(50)


def flows(page, base):
    create_accounts(page)
    login_as(page, 'jihun'); page.wait_for_timeout(500)

    # ---------- ① 학습지 4~5단계: 100% → +2D ----------
    page.evaluate("""() => { const pr = Store.progressOf('jihun','m1'); pr.stage = 4; pr.highRuns = 0; Store.save(); }""")
    page.evaluate("KP.go('learn'); KP.startQuiz('worksheet', {subject:'math', unit:'m1'})")
    page.wait_for_timeout(300)
    play(page, wrong=0)
    page.wait_for_timeout(400)
    d1 = d_of(page)
    check('① 4단계 100% → +2D', d1 == 2, d1)
    check('① 결과 화면에 💎 표시', '💎' in page.inner_text('.quiz-card'), page.inner_text('.quiz-card')[:200])
    page.screenshot(path=os.path.join(SHOTS, 'result-worksheet-dia.png'))
    page.click('[data-act="quizExit"]'); page.wait_for_timeout(200)

    # 80% → +1D
    page.evaluate("""() => { const pr = Store.progressOf('jihun','m1'); pr.stage = 4; pr.highRuns = 1; Store.save(); }""")
    page.evaluate("KP.go('learn'); KP.startQuiz('worksheet', {subject:'math', unit:'m1'})")
    page.wait_for_timeout(300)
    play(page, wrong=1)
    page.wait_for_timeout(400)
    d2 = d_of(page)
    check('① 4단계 80% → +1D', d2 == d1 + 1, (d1, d2))
    page.click('[data-act="quizExit"]'); page.wait_for_timeout(200)

    # 1~3단계만 → D 없음
    page.evaluate("""() => { const pr = Store.progressOf('jihun','m1'); pr.stage = 2; pr.highRuns = 0; Store.save(); }""")
    page.evaluate("KP.go('learn'); KP.startQuiz('worksheet', {subject:'math', unit:'m1'})")
    page.wait_for_timeout(300)
    play(page, wrong=0)
    page.wait_for_timeout(400)
    d3 = d_of(page)
    check('① 2단계 100% → D 없음', d3 == d2, (d2, d3))
    page.click('[data-act="quizExit"]'); page.wait_for_timeout(200)

    # ---------- ② 단계 상승 → +3D ----------
    page.evaluate("""() => { const pr = Store.progressOf('jihun','m1'); pr.stage = 2; pr.highRuns = 2; Store.save(); }""")
    page.evaluate("KP.go('learn'); KP.startQuiz('worksheet', {subject:'math', unit:'m1'})")
    page.wait_for_timeout(300)
    play(page, wrong=0)
    page.wait_for_timeout(500)
    d4 = d_of(page)
    check('② 단계 상승 → +3D', d4 == d3 + 3, (d3, d4))
    check('② 상승한 단계 저장', page.evaluate("Store.progressOf('jihun','m1').stage") == 3)
    # 같은 단계 상승 보상은 다시 지급되지 않는다
    page.evaluate("Store.addDiamond('jihun','stageup:jihun:m1:3',3,'중복')")
    check('② 단계 상승 보상 중복 지급 없음', d_of(page) == d4, d_of(page))
    page.click('[data-act="quizExit"]'); page.wait_for_timeout(200)

    # ---------- ③ 한자·영단어 만점 → +2D ----------
    d5 = d_of(page)
    page.evaluate("KP.go('learn'); KP.startQuiz('vocab')")
    page.wait_for_timeout(300)
    play(page, wrong=0)
    page.wait_for_timeout(500)
    check('③ 영단어 만점 → +2D', d_of(page) == d5 + 2, (d5, d_of(page)))
    d6 = d_of(page)
    page.evaluate("KP.go('learn'); KP.startQuiz('vocab')")
    page.wait_for_timeout(300)
    play(page, wrong=0)
    page.wait_for_timeout(400)
    check('③ 같은 날 두 번째 만점은 D 없음', d_of(page) == d6, (d6, d_of(page)))
    page.click('[data-act="quizExit"]'); page.wait_for_timeout(200)

    # ---------- ④ 7일 연속 → +5D ----------
    page.evaluate("""() => {
      const S = Store, days = [];
      const d = new Date();
      for (let i = 1; i <= 6; i++) { const x = new Date(d); x.setDate(x.getDate() - i);
        days.push(x.getFullYear() + '-' + String(x.getMonth()+1).padStart(2,'0') + '-' + String(x.getDate()).padStart(2,'0')); }
      const ms = S.missions('jihun').map(m => m.id);
      days.forEach(day => { S.state.missionStatus[day] = S.state.missionStatus[day] || {};
        S.state.missionStatus[day]['jihun'] = {};
        ms.forEach(id => { S.state.missionStatus[day]['jihun'][id] = { state: 'done', at: new Date().toISOString() }; }); });
      ms.forEach(id => { const cur = S.missionState('jihun', id); if (!cur) S.claimMission('jihun', id); });
      S.save();
    }""")
    page.wait_for_timeout(500)
    streak = page.evaluate("Store.streak('jihun')")
    d7 = d_of(page)
    check('④ 7일 연속 스트릭', streak >= 7, streak)
    check('④ 7일 연속 → +5D', d7 >= d6 + 5, (d6, d7))
    page.evaluate("Store.checkStreakDiamond('jihun')")
    check('④ 7일 연속 보상 중복 없음', d_of(page) == d7, d_of(page))
    page.evaluate("KP.go('home')"); page.wait_for_timeout(300)
    page.screenshot(path=os.path.join(SHOTS, 'hero-dia-pc.png'), clip={'x': 0, 'y': 0, 'width': 1440, 'height': 490})

    # ---------- ⑤ 다이아 상점 구매 ----------
    page.evaluate("KP.go('shop')"); page.wait_for_timeout(300)
    check('⑤ 다이아 상점 구역 표시', '다이아 상점' in page.inner_text('.main'), page.inner_text('.main')[:200])
    check('⑤ 다이아 4종 이상', page.evaluate(
        "Store.state.shop.filter(i => i.currency === 'd').length") >= 4)
    page.evaluate("KP.ui.shopCat = 'deco'; KP.render()"); page.wait_for_timeout(250)
    page.screenshot(path=os.path.join(SHOTS, 'shop-dia-pc.png'), full_page=True)

    page.evaluate("""() => { const c = Store.state.children.jihun; c.d = 5; c.inventory = c.inventory.filter(x => x !== 'diaHat'); c.equipped.hat=''; Store.save(); }""")
    page.evaluate("KP.render()"); page.wait_for_timeout(200)
    page.click('[data-act="openItem"][data-id="diaHat"]'); page.wait_for_timeout(250)
    page.screenshot(path=os.path.join(SHOTS, 'buy-modal-dia.png'))
    page.click('[data-act="doBuy"]'); page.wait_for_timeout(350)
    s = st(page)
    check('⑤ 다이아 구매 즉시 차감', s['children']['jihun']['d'] == 0, s['children']['jihun']['d'])
    check('⑤ 다이아 아이템 지급', 'diaHat' in s['children']['jihun']['inventory'])
    check('⑤ 구매 기록은 auto', any(r['type'] == 'shop' and r.get('status') == 'auto' for r in s['requests']))
    check('⑤ 승인 대기 0건', not any(r['status'] == 'pending' for r in s['requests']))
    check('⑤ 부모 알림에 구매 내역', any('diaHat' in '' or '무지개 왕관' in n['text'] for n in s['notifications'] if n['childId'] == 'parent'))

    # 잔액 부족 → 차단, 음수 없음
    page.evaluate("""() => { Store.state.children.jihun.d = 0; Store.save(); KP.render(); }""")
    page.wait_for_timeout(200)
    page.click('[data-act="openItem"][data-id="diaFrame"]'); page.wait_for_timeout(250)
    page.click('[data-act="doBuy"]'); page.wait_for_timeout(300)
    s = st(page)
    check('⑤ 다이아 부족 시 차단', s['children']['jihun']['d'] == 0 and 'diaFrame' not in s['children']['jihun']['inventory'],
          (s['children']['jihun']['d'], s['children']['jihun']['inventory']))
    check('⑤ 잔액 음수 없음', s['children']['jihun']['d'] >= 0)

    # ---------- ⑥ 착용 반영 (모자·칭호·테두리) ----------
    page.evaluate("""() => { const c = Store.state.children.jihun;
      ['diaTitle','diaFrame'].forEach(id => { if (c.inventory.indexOf(id) < 0) c.inventory.push(id); });
      Store.equip('jihun','hat','diaHat'); Store.equip('jihun','title','diaTitle'); Store.equip('jihun','frame','diaFrame');
      Store.save(); KP.go('home'); }""")
    page.wait_for_timeout(400)
    home = page.evaluate("""() => ({title: (document.querySelector('.kh .plate .ptitle') || {}).textContent || '',
        framed: !!document.querySelector('.kh .plate.framed')})""")
    check('⑥ 히어로 이름판에 칭호', '용감한 탐험가' in home['title'], home)
    check('⑥ 히어로 이름판 테두리', home['framed'])
    page.screenshot(path=os.path.join(SHOTS, 'hero-deco-pc.png'), clip={'x': 0, 'y': 0, 'width': 1440, 'height': 490})
    page.evaluate("KP.go('character')"); page.wait_for_timeout(350)
    ch = page.evaluate("""() => ({tag: (document.querySelector('.char-holder .kc-title') || {}).textContent || '',
        framed: !!document.querySelector('.char-holder.framed'),
        hat: !!document.querySelector('.char-holder .kc-hat img')})""")
    check('⑥ 캐릭터에 칭호', '용감한 탐험가' in ch['tag'], ch)
    check('⑥ 캐릭터에 테두리', ch['framed'])
    check('⑥ 캐릭터에 모자', ch['hat'])
    page.screenshot(path=os.path.join(SHOTS, 'character-deco-pc.png'), full_page=True)

    # ---------- ⑦ 코인·게임시간 흐름 유지 ----------
    page.evaluate("""() => { const it = Store.state.shop.filter(i => i.id === 'game30')[0]; it.price = 100;
      Store.state.children.jihun.p = 500; Store.state.children.jihun.game.granted = 0; Store.save(); KP.render(); }""")
    page.evaluate("KP.ui.shopCat = 'all'; KP.go('shop')"); page.wait_for_timeout(300)
    check('⑦ 코인 상점 구역 표시', '코인 상점' in page.inner_text('.main'))
    page.click('[data-act="openItem"][data-id="game30"]'); page.wait_for_timeout(250)
    page.click('[data-act="doBuy"]'); page.wait_for_timeout(350)
    s = st(page)
    check('⑦ 코인 구매 즉시 차감', s['children']['jihun']['p'] == 400, s['children']['jihun']['p'])
    check('⑦ 게임시간 충전', s['children']['jihun']['game']['granted'] == 30, s['children']['jihun']['game']['granted'])
    check('⑦ 게임 30분 남음', page.evaluate("Store.gameLeft('jihun')") == 30, page.evaluate("Store.gameLeft('jihun')"))

    # 히어로 박스가 코인(P)·다이아(D) 두 줄인지
    page.evaluate("KP.go('home')"); page.wait_for_timeout(300)
    rows = page.evaluate("""() => [...document.querySelectorAll('.kh .pts .row')].map(r => ({
        title: r.getAttribute('title'), icon: (r.querySelector('img') || {}).getAttribute('src') || '',
        val: (r.querySelector('b') || {}).textContent}))""")
    check('히어로 박스 = 코인(P) 위 · 다이아(D) 아래', len(rows) == 2 and '코인' in rows[0]['title']
          and '다이아' in rows[1]['title'] and 'ic-gem' in rows[1]['icon'], rows)

    # ---------- 부모 화면 ----------
    to_account(page, 'nayeong_family'); page.wait_for_timeout(400)
    dash = page.inner_text('.kid-cards')
    check('부모 자녀 카드에 D 표시', '💎' in dash and ' D' in dash, dash[:120])
    page.evaluate("KP.go('pnotif')"); page.wait_for_timeout(300)
    notif = page.inner_text('.main')
    check('부모 알림에 구매 내역', '무지개 왕관' in notif, notif[:300])
    page.screenshot(path=os.path.join(SHOTS, 'parent-notif-pc.png'), full_page=True)
    page.evaluate("Store.autoUnread().length"); page.wait_for_timeout(100)
    page.evaluate("KP.go('papprove')"); page.wait_for_timeout(300)
    check('부모 승인 화면 대기 0', '승인할 일 0건' in page.inner_text('.main') or '승인 기다리는 요청이 없어요' in page.inner_text('.main'),
          page.inner_text('.main')[:200])
    page.screenshot(path=os.path.join(SHOTS, 'parent-approve-pc.png'), full_page=True)


def flows_mb(page, base):
    create_accounts(page)
    login_as(page, 'jihun'); page.wait_for_timeout(500)
    page.evaluate("""() => { const c = Store.state.children.jihun; c.d = 12; Store.save(); }""")
    page.evaluate("KP.go('home')"); page.wait_for_timeout(300)
    rows = page.evaluate("""() => [...document.querySelectorAll('.kh .pts .row')].map(r => ({
        title: r.getAttribute('title'), icon: (r.querySelector('img') || {}).getAttribute('src') || '',
        val: (r.querySelector('b') || {}).textContent}))""")
    check('모바일 히어로 코인·다이아 두 줄', len(rows) == 2 and '코인' in rows[0]['title'] and '다이아' in rows[1]['title']
          and 'ic-gem' in rows[1]['icon'], rows)
    page.screenshot(path=os.path.join(SHOTS, 'hero-mb.png'))
    page.evaluate("KP.go('shop')"); page.wait_for_timeout(350)
    page.screenshot(path=os.path.join(SHOTS, 'shop-mb.png'), full_page=True)


os.makedirs(SHOTS, exist_ok=True)
errs1 = run(flows, width=1440, height=950)
print('PC ERRORS', len(errs1), errs1[:3])
errs2 = run(flows_mb, width=390, height=844, mobile=True,
            user_agent='Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Mobile Safari/537.36')
print('MO ERRORS', len(errs2), errs2[:3])
ok = sum(1 for c, _, _ in R if c)
print('%d/%d 통과' % (ok, len(R)))
sys.exit(0 if ok == len(R) and not errs1 and not errs2 else 1)
