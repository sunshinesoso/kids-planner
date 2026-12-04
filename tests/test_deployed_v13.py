"""배포 사이트(sunshinesoso.github.io/kids-planner)에서 학기 중 시간표·세로 분수·둘째 화면 진입 확인

실제 soso-home 기록을 건드리지 않도록 Firebase CDN을 가짜 모듈로 바꿔 실행한다.
"""
import os, sys
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FAKE = os.path.join(ROOT, 'tests', 'fake-firebase')
SHOTS = os.path.join(ROOT, 'shots')
URL = 'https://sunshinesoso.github.io/kids-planner/'
os.makedirs(SHOTS, exist_ok=True)

R = []
ERR = []

def check(name, cond, extra=''):
    R.append(bool(cond)); print(('PASS  ' if cond else 'FAIL  ') + name + (('  [' + str(extra)[:300] + ']') if extra and not cond else ''))

def watch(page, tag=''):
    page.on('console', lambda m: ERR.append(tag + '[console.error] ' + m.text) if m.type == 'error' else None)
    page.on('pageerror', lambda e: ERR.append(tag + '[pageerror] ' + str(e)))

def fake_firebase(page):
    def handler(route):
        name = 'app.js' if route.request.url.endswith('firebase-app.js') else 'firestore.js'
        route.fulfill(status=200, content_type='application/javascript',
                      body=open(os.path.join(FAKE, name), encoding='utf-8').read())
    page.route('https://www.gstatic.com/firebasejs/**', handler)

def setup_accounts(page):
    if not page.is_visible('#suId') and page.is_visible('[data-act="authShowSetup"]'):
        page.click('[data-act="authShowSetup"]'); page.wait_for_timeout(300)
    for ident in ('nayeong', 'jihun', 'daon'):
        page.fill('#suId', ident); page.fill('#suPw', '1234'); page.fill('#suPw2', '1234')
        page.click('[data-act="setupNext"]'); page.wait_for_timeout(250)

def login(page, ident):
    page.fill('#loginId', ident); page.fill('#loginPw', '1234')
    page.click('[data-act="doLogin"]'); page.wait_for_timeout(600)

def logout(page):
    for sel in ('.side [data-act="logout"]', '.topbar [data-act="logout"]'):
        if page.is_visible(sel):
            page.click(sel); break
    page.wait_for_timeout(400)

with sync_playwright() as p:
    b = p.chromium.launch(args=['--no-sandbox'])

    # ---------- 데스크톱 ----------
    ctx = b.new_context(viewport={'width': 1440, 'height': 950})
    page = ctx.new_page(); watch(page); fake_firebase(page)
    page.goto(URL, wait_until='load'); page.wait_for_timeout(2000)
    check('배포 사이트 접속', page.title() == '우리 아이 플래너', page.title())
    check('배포된 data.js에 학기 중 시간표', page.evaluate("!!(window.DATA && window.DATA.SEMESTER)"))
    check('배포된 ui.js에 세로 분수 포매터', page.evaluate("typeof KP.ui.math === 'function'"))

    setup_accounts(page)
    login(page, 'jihun')
    page.click('.snav-item[data-view="schedule"]'); page.wait_for_timeout(300)
    page.click('[data-act="schedDow"][data-dow="1"]'); page.wait_for_timeout(250)
    rows = page.eval_on_selector_all('.timeline .tl-row', "e => e.map(x => x.textContent)")
    check('배포: 지훈 월요일 9블록', len(rows) == 9, rows[:3])
    check('배포: 아침활동 08:30~08:50', rows and '08:30 ~ 08:50' in rows[0], rows[0] if rows else None)
    page.screenshot(path=os.path.join(SHOTS, 'live-v13-jihun-mon.png'), full_page=True)

    sem_body = page.inner_text('.page')
    check('배포: 학기 중 일정에 부모 관리화면 안내 없음',
          not any(b in sem_body for b in ('부모님이 고쳐', '일정 관리에서', '부모님이 입력', '관리화면')), sem_body[:200])

    page.click('[data-act="schedMode"][data-mode="vacation"]'); page.wait_for_timeout(250)
    v = page.eval_on_selector_all('.timeline .tl-row', "e => e.map(x => x.textContent)")
    check('배포: 방학 루틴 전환', any('기상' in x for x in v), v[:2])
    vac_body = page.inner_text('.page')
    check('배포: 방학 루틴 새 안내 문구', '오늘도 하나씩 해 봐요!' in vac_body, vac_body[:200])
    check('배포: 방학 루틴에 부모 관리화면 안내 없음', '부모님이 고쳐' not in vac_body, vac_body[:200])
    page.click('[data-act="schedMode"][data-mode="semester"]'); page.wait_for_timeout(200)

    page.click('.snav-item[data-view="books"]'); page.wait_for_timeout(250)
    books_body = page.inner_text('.page')
    check('배포: 내 교재 새 안내 문구', '한눈에 확인해요' in books_body and '부모님이 입력' not in books_body, books_body[:200])

    page.click('.snav-item[data-view="learn"]'); page.wait_for_timeout(250)
    page.click('[data-act="startQuiz"][data-mode="worksheet"][data-subject="math"][data-unit="m1"]')
    page.wait_for_timeout(350)
    frac = page.eval_on_selector('.q-text', "el => el.querySelectorAll('.frac').length")
    check('배포: 문제에 세로 분수', frac > 0, frac)
    body = page.inner_text('.page')
    check("배포: '선다' 문구 없음(문제 화면)", '선다' not in body, body[:200])
    page.screenshot(path=os.path.join(SHOTS, 'live-v13-quiz.png'), full_page=True)
    page.click('[data-act="quizExit"]'); page.wait_for_timeout(200)

    box = page.evaluate("window.DATA.BANK.jihun.math.units[0].questions.filter(q=>q.q.indexOf('□')>=0).length")
    check('배포: □ 표기 문제 포함', box >= 2, box)
    logout(page)

    login(page, 'nayeong')
    page.click('.snav-item[data-view="pschedule"]'); page.wait_for_timeout(350)
    check('배포: 부모 일정 관리 학기 중', '학기 중' in page.inner_text('.page'))
    page.screenshot(path=os.path.join(SHOTS, 'live-v13-parent-schedule.png'), full_page=True)
    page.evaluate('window.KP.backToParent()'); page.wait_for_timeout(200)
    page.evaluate("KP.ui.view='pdash'; KP.render()"); page.wait_for_timeout(300)
    page.click('.ks-btn.parent-btn[data-id="daon"]'); page.wait_for_timeout(400)
    ids = page.evaluate("({kp: KP.ui.childId, st: Store.state.ui.childId, hud:(document.querySelector('.hud .hn')||{}).textContent})")
    check('배포: 둘째 다온 화면 진입(사이드바)', ids['kp'] == 'daon' and ids['st'] == 'daon' and '다온' in ids['hud'], ids)
    page.click('.snav-item[data-view="schedule"]'); page.wait_for_timeout(300)
    page.click('[data-act="schedDow"][data-dow="1"]'); page.wait_for_timeout(250)
    d = page.eval_on_selector_all('.timeline .tl-row', "e => e.map(x => x.textContent)")
    check('배포: 다온 월요일 미술학원', any('미술학원' in x for x in d), d[:3])
    page.screenshot(path=os.path.join(SHOTS, 'live-v13-daon.png'), full_page=True)
    page.wait_for_timeout(1500)
    cached = page.evaluate('caches.keys()')
    check('배포: 새 캐시 버전(v1.3.1)', any('v1.3.1' in k for k in cached), cached)
    ctx.close()

    # ---------- 모바일 ----------
    ctx2 = b.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True,
                         user_agent='Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Mobile Safari/537.36')
    m = ctx2.new_page(); watch(m, '[m]'); fake_firebase(m)
    m.goto(URL, wait_until='load'); m.wait_for_timeout(2000)
    setup_accounts(m)
    login(m, 'nayeong')
    m.click('[data-act="pickKidScreen"]'); m.wait_for_timeout(350)
    m.screenshot(path=os.path.join(SHOTS, 'live-v13k-pick.png'))
    m.click('.modal [data-act="parentToKid"][data-id="daon"]'); m.wait_for_timeout(450)
    ids2 = m.evaluate("({kp: KP.ui.childId, st: Store.state.ui.childId, top:(document.querySelector('.topbar .tb-t')||{}).textContent})")
    check('모바일 배포: 둘째 다온 화면', ids2['kp'] == 'daon' and ids2['st'] == 'daon' and '다온' in ids2['top'], ids2)
    m.click('.tabbar button[data-view="schedule"]'); m.wait_for_timeout(350)
    m.click('[data-act="schedDow"][data-dow="3"]'); m.wait_for_timeout(250)
    dm = m.eval_on_selector_all('.timeline .tl-row', "e => e.map(x => x.textContent)")
    check('모바일 배포: 다온 수요일 요리부', any('요리' in x for x in dm), dm[:3])
    check('모바일 배포: 넘침 없음', m.evaluate('document.documentElement.scrollWidth - window.innerWidth') <= 0)
    m.screenshot(path=os.path.join(SHOTS, 'live-v13k-daon-schedule.png'), full_page=True)
    ctx2.close()
    b.close()

print(f'{sum(R)}/{len(R)} 통과')
print('오류', len(ERR))
for e in ERR[:10]:
    print(e)
sys.exit(0 if all(R) and not ERR else 1)
