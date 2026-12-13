"""배포 사이트 v1.7.0 실제 검증 — 5단계 문제 은행 · 자동 경험치

https://sunshinesoso.github.io/kids-planner/ 에서
① 캐시 버전 v1.7.0 · gen.js 로드 ② 수학 7단원 × 26문제(4/4/6/6/6)
③ 학습지 80% → 경험치 즉시 지급 · 승인 요청 xp 0 ④ 폰 화면 넘침 없음 ⑤ 콘솔 오류 0
"""
import os, sys
from playwright.sync_api import sync_playwright

URL = 'https://sunshinesoso.github.io/kids-planner/'
FAKE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fake-firebase')
errors, R = [], []


def check(name, cond, extra=''):
    R.append(bool(cond))
    print(('PASS  ' if cond else 'FAIL  ') + name + (('  [' + str(extra) + ']') if extra and not cond else ''))


def fake_firebase(page):
    def handler(route):
        name = 'app.js' if route.request.url.endswith('firebase-app.js') else 'firestore.js'
        route.fulfill(status=200, content_type='application/javascript',
                      body=open(os.path.join(FAKE, name), encoding='utf-8').read())
    page.route('https://www.gstatic.com/firebasejs/**', handler)


def watch(page, tag=''):
    page.on('console', lambda m: errors.append(tag + m.text) if m.type == 'error' else None)
    page.on('pageerror', lambda e: errors.append(tag + str(e)))


def setup(page, tag=''):
    if not page.is_visible('#suId') and page.is_visible('[data-act="authShowSetup"]'):
        page.click('[data-act="authShowSetup"]')
        page.wait_for_timeout(400)
    for ident in ('nayeong', 'jihun', 'daon'):
        page.fill('#suId', ident)
        page.fill('#suPw', '1234')
        page.fill('#suPw2', '1234')
        page.click('[data-act="setupNext"]')
        page.wait_for_timeout(280)
    page.wait_for_timeout(200)


def login(page, ident):
    page.fill('#loginId', ident)
    page.fill('#loginPw', '1234')
    page.click('[data-act="doLogin"]')
    page.wait_for_timeout(800)


with sync_playwright() as p:
    b = p.chromium.launch(args=['--no-sandbox'])

    # ---------- PC ----------
    ctx = b.new_context(viewport={'width': 1440, 'height': 950})
    page = ctx.new_page()
    watch(page)
    fake_firebase(page)
    page.goto(URL, wait_until='load')
    page.wait_for_timeout(2500)
    check('배포 사이트 접속', page.title() == '우리 아이 플래너', page.title())

    sw = page.evaluate("fetch('sw.js').then(r => r.text())")
    check('캐시 버전 v1.9.0', "kids-planner-v1.10.0" in sw, sw[:80])
    check('gen.js 배포됨', page.evaluate("typeof KP.gen === 'object' && typeof KP.gen.make === 'function'"))
    bank = page.evaluate("""() => {
      const out = {};
      [['jihun',['m1','m2','m3','m4','m5']],['daon',['d-m1','d-m2','d-m3']]].forEach(([cid, units]) => {
        units.forEach(uid => {
          const u = Store.findUnit(cid, 'math', uid);
          const cnt = {};
          u.questions.forEach(q => { cnt[q.stage] = (cnt[q.stage]||0)+1; });
          out[uid] = { n: u.questions.length, cnt: cnt };
        });
      });
      return { bank: out, tpl: KP.gen.templates.length };
    }""")
    ok_units = all(v['n'] == 26 and v['cnt'].get('1') == 4 and v['cnt'].get('2') == 4 and
                   v['cnt'].get('3') == 6 and v['cnt'].get('4') == 6 and v['cnt'].get('5') == 6
                   for v in bank['bank'].values())
    check('수학 7단원 × 26문제(4/4/6/6/6)', ok_units and len(bank['bank']) == 7, bank['bank'])
    check('숫자 변형 템플릿 23개', bank['tpl'] == 23, bank['tpl'])

    setup(page)
    login(page, 'jihun')
    check('첫째 로그인', page.evaluate("KP.ui.childId") == 'jihun')
    page.evaluate("() => { KP.ui.view = 'learn'; KP.ui.learnTab = 'sheet'; KP.render(); }")
    page.wait_for_timeout(400)
    card = page.inner_text('.unit-grid')
    check('단원 카드에 단계 표시', '1단계 · 기초·연산' in card, card[:150])
    page.evaluate("KP.startQuiz('worksheet', {subject:'math', unit:'m1'})")
    page.wait_for_timeout(400)
    q = page.evaluate("() => ({sub: KP.quiz.subtitle, n: KP.quiz.questions.length, gen: KP.quiz.questions.filter(x=>x.gen).length})")
    check('퀴즈 상단 단계 이름', '1단계 · 기초·연산' in q['sub'], q)
    check('변형 문제 포함 출제', q['gen'] >= 1 and q['n'] == 5, q)
    for i in range(12):
        cur = page.evaluate("window.KP.quiz && !KP.quiz.done ? {ans: KP.quiz.questions[KP.quiz.idx].answer} : null")
        if not cur:
            break
        page.click('[data-act="quizAnswer"][data-i="%d"]' % cur['ans'])
        page.wait_for_timeout(120)
        page.click('[data-act="quizNext"]')
        page.wait_for_timeout(120)
    page.wait_for_timeout(400)
    res = page.inner_text('.quiz-result')
    check('결과 화면 경험치 배지', '경험치 +20 바로 지급' in res, res[:200])
    state = page.evaluate("() => ({ledger: Store.state.ledger.filter(l=>l.kind==='study'&&l.xp>0).length,"
                           " req: Store.state.requests.filter(r=>r.type==='study').map(r=>r.xp),"
                           " pr: Store.state.progress.jihun.m1})")
    check('경험치 원장 기록', state['ledger'] == 1, state)
    check('승인 요청 xp 0', state['req'] == [0], state['req'])
    check('진행 상태 저장', state['pr'] == {'highRuns': 1, 'stage': 1}, state['pr'])
    page.screenshot(path=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'shots', 'live-v170-quiz.png'))
    page.wait_for_timeout(2000)
    caches_keys = page.evaluate("caches.keys()")
    check('서비스워커 캐시 v1.7.0 적용', any('v1.7.0' in k for k in caches_keys), caches_keys)
    ctx.close()

    # ---------- 모바일 ----------
    ctx2 = b.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True,
                         user_agent='Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 '
                                    '(KHTML, like Gecko) Chrome/120 Mobile Safari/537.36')
    m = ctx2.new_page()
    watch(m, '[m] ')
    fake_firebase(m)
    m.goto(URL, wait_until='load')
    m.wait_for_timeout(2200)
    setup(m)
    login(m, 'daon')
    m.evaluate("() => { KP.ui.view = 'learn'; KP.ui.learnTab = 'sheet'; KP.render(); }")
    m.wait_for_timeout(300)
    m.evaluate("KP.startQuiz('worksheet', {subject:'math', unit:'d-m3'})")
    m.wait_for_timeout(400)
    check('모바일 학습지 시작', m.is_visible('.quiz-card'))
    check('모바일 넘침 없음', m.evaluate("document.documentElement.scrollWidth - window.innerWidth") <= 0)
    check('모바일 단계 칩', '단계' in m.inner_text('.q-meta'), m.inner_text('.q-meta')[:80])
    ctx2.close()
    b.close()

print('%d/%d 통과' % (sum(R), len(R)))
print('오류', len(errors))
for e in errors[:15]:
    print(e)
sys.exit(0 if all(R) and not errors else 1)
