"""배포 사이트 확인 — v1.7.1 캐시, 풍경 배경, 아이콘, 자동 지급/부모 알림, 하단 탭 제거"""
import os, sys
from playwright.sync_api import sync_playwright

URL = 'https://sunshinesoso.github.io/kids-planner/'
FAKE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fake-firebase')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'shots', 'v1.7.1')
os.makedirs(OUT, exist_ok=True)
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


def setup_accounts(page):
    if page.is_visible('[data-act="authShowSetup"]'):
        page.click('[data-act="authShowSetup"]'); page.wait_for_timeout(400)
    for ident in ('nayeong', 'jihun', 'daon'):
        page.fill('#suId', ident); page.fill('#suPw', '1234'); page.fill('#suPw2', '1234')
        page.click('[data-act="setupNext"]'); page.wait_for_timeout(250)
    page.wait_for_timeout(200)


def play(page, wrong=0):
    for i in range(40):
        q = page.evaluate("window.KP.quiz ? {ans: KP.quiz.questions[KP.quiz.idx].answer,"
                          " n: KP.quiz.questions[KP.quiz.idx].options.length, done: !!KP.quiz.done} : null")
        if not q or q['done']:
            return
        pick = q['ans'] if i >= wrong else (q['ans'] + 1) % q['n']
        page.click('[data-act="quizAnswer"][data-i="%d"]' % pick); page.wait_for_timeout(70)
        page.click('[data-act="quizNext"]'); page.wait_for_timeout(70)


with sync_playwright() as p:
    b = p.chromium.launch(args=['--no-sandbox'])
    for tag, w, h, mobile in [('pc', 1440, 950, False), ('mb', 390, 844, True)]:
        ctx = b.new_context(viewport={'width': w, 'height': h}, is_mobile=mobile, has_touch=mobile,
                            user_agent=('Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Mobile Safari/537.36' if mobile else None))
        page = ctx.new_page()
        page.on('console', lambda m, t=tag: errors.append(t + ' ' + m.text) if m.type == 'error' else None)
        page.on('pageerror', lambda e, t=tag: errors.append(t + ' ' + str(e)))
        page.on('response', lambda r, t=tag: errors.append(t + ' HTTP %s %s' % (r.status, r.url)) if r.status >= 400 else None)
        fake_firebase(page)
        page.goto(URL, wait_until='load'); page.wait_for_timeout(1200)
        ver = page.evaluate("() => (document.querySelector('.logout') || {}).textContent || ''")
        setup_accounts(page)
        page.fill('#loginId', 'jihun'); page.fill('#loginPw', '1234')
        page.click('[data-act="doLogin"]'); page.wait_for_timeout(1500)
        info = page.evaluate("""() => {
          const kh = document.querySelector('.kh');
          return {bg: getComputedStyle(kh).backgroundImage,
                  tabbar: document.querySelectorAll('.tabbar').length,
                  menu: document.querySelectorAll('.kh .menu button').length,
                  icons: [...document.querySelectorAll('.kh .ktop img')].map(i => i.getAttribute('src')),
                  learn: document.querySelector('.kh .p-learn img[src*="ic-math"]') ? true : false};
        }""")
        check('%s 배포: 풍경 배경' % tag, 'bg-page-field.jpg' in info['bg'], info['bg'][:90])
        check('%s 배포: 하단 탭 없음' % tag, info['tabbar'] == 0, info['tabbar'])
        check('%s 배포: 상단 메뉴 6개' % tag, info['menu'] == 6, info['menu'])
        check('%s 배포: 종·설정 아이콘' % tag, info['icons'] == ['img/ic-bell.png', 'img/ic-gear.png'], info['icons'])
        check('%s 배포: 수학 학습지 아이콘' % tag, info['learn'])
        page.screenshot(path=os.path.join(OUT, 'live-%s-home.png' % tag), full_page=(tag == 'mb'))
        if tag == 'mb':
            page.evaluate("KP.go('learn')"); page.wait_for_timeout(400)
            page.evaluate("KP.startQuiz('worksheet', {subject:'math', unit:'m1'})"); page.wait_for_timeout(500)
            play(page); page.wait_for_timeout(800)
            res = page.inner_text('.quiz-result')
            check('배포: 결과 배지 P·XP', '포인트 +50P · 경험치 +20 바로 지급' in res, res[:200])
            page.screenshot(path=os.path.join(OUT, 'live-mb-result.png'))
            st = page.evaluate("() => JSON.parse(JSON.stringify(Store.state))")
            auto = [r for r in st['requests'] if r.get('status') == 'auto']
            check('배포: auto 기록 1건·pending 0', len(auto) == 1 and not [r for r in st['requests'] if r['status'] == 'pending'], st['requests'][:1])
            check('배포: 부모 알림 생성', len([n for n in st['notifications'] if n.get('kind') == 'autoStudy']) == 1)
        page.evaluate("KP.logout()") if False else None
        ctx.close()
    b.close()

ok = sum(1 for r in R if r)
print('%d/%d 통과' % (ok, len(R)))
print('오류', len(errors))
for e in errors[:8]:
    print(e)
sys.exit(0 if ok == len(R) and not errors else 1)
