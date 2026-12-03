import os, sys
from playwright.sync_api import sync_playwright

URL = 'https://sunshinesoso.github.io/kids-planner/'
SHOTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'shots')
os.makedirs(SHOTS, exist_ok=True)
errors = []
R = []
def check(name, cond, extra=''):
    R.append(bool(cond)); print(('PASS  ' if cond else 'FAIL  ') + name + (('  [' + str(extra) + ']') if extra and not cond else ''))

with sync_playwright() as p:
    b = p.chromium.launch(args=['--no-sandbox'])
    # ---------- 데스크톱 ----------
    ctx = b.new_context(viewport={'width': 1440, 'height': 950})
    page = ctx.new_page()
    page.on('console', lambda m: errors.append('[console.error] ' + m.text) if m.type == 'error' else None)
    page.on('pageerror', lambda e: errors.append('[pageerror] ' + str(e)))
    page.on('response', lambda r: errors.append('[http %s] %s' % (r.status, r.url)) if r.status >= 400 else None)
    page.goto(URL, wait_until='networkidle')
    check('배포 사이트 접속', page.title().startswith('우리 아이 플래너'), page.title())
    page.screenshot(path=os.path.join(SHOTS, 'live-01-auth.png'))
    check('가족 계정 화면', page.is_visible('#signId'))
    page.fill('#signId', 'nayeong_family'); page.fill('#signPw', '1234'); page.fill('#signPw2', '1234')
    page.click('[data-act="doSignup"]'); page.wait_for_timeout(400)
    check('가족 선택 화면', page.is_visible('.pick-grid'))
    page.screenshot(path=os.path.join(SHOTS, 'live-02-pick.png'))
    page.click('[data-act="pickChild"][data-id="jihun"]'); page.wait_for_timeout(400)
    check('아이 홈 표시', '오늘 미션' in page.inner_text('.page'))
    page.screenshot(path=os.path.join(SHOTS, 'live-03-home.png'), full_page=True)
    check('홈 캐릭터 이미지 로드', page.evaluate("document.querySelector('.hero .himg img').naturalWidth > 0"))
    # 학습지
    page.click('.snav-item[data-view="learn"]'); page.wait_for_timeout(300)
    page.click('[data-act="startQuiz"][data-mode="worksheet"]'); page.wait_for_timeout(300)
    page.screenshot(path=os.path.join(SHOTS, 'live-04-quiz.png'))
    for i in range(8):
        if page.query_selector('.quiz-result'):
            break
        ans = page.evaluate("KP.quiz.questions[KP.quiz.idx].answer")
        page.click('[data-act="quizAnswer"][data-i="%d"]' % ans); page.wait_for_timeout(130)
        page.click('[data-act="quizNext"]'); page.wait_for_timeout(130)
    check('학습지 5문제 채점', page.is_visible('.quiz-result'))
    page.screenshot(path=os.path.join(SHOTS, 'live-05-result.png'))
    page.click('[data-act="quizExit"]'); page.wait_for_timeout(200)
    # 상점
    page.click('.snav-item[data-view="shop"]'); page.wait_for_timeout(300)
    check('상점 아이템 18개', page.evaluate("document.querySelectorAll('.shop-grid .item').length") == 18, page.evaluate("document.querySelectorAll('.shop-grid .item').length"))
    page.screenshot(path=os.path.join(SHOTS, 'live-06-shop.png'), full_page=True)
    # 부모 승인
    page.click('.side [data-act="pickParent"]'); page.wait_for_timeout(300)
    page.click('.snav-item[data-view="papprove"]'); page.wait_for_timeout(300)
    check('학습지 보상 요청 도착', page.is_visible('[data-act="approve"]'))
    page.screenshot(path=os.path.join(SHOTS, 'live-07-approve.png'))
    page.click('[data-act="approve"]'); page.wait_for_timeout(300)
    check('승인 후 포인트 지급', page.evaluate("Store.child('jihun').p") >= 50, page.evaluate("Store.child('jihun').p"))
    # PWA
    page.wait_for_timeout(1500)
    check('서비스워커 등록', page.evaluate("navigator.serviceWorker.getRegistrations().then(r=>r.length)") >= 1)
    ctx.close()

    # ---------- 모바일 ----------
    ctx2 = b.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True,
                         user_agent='Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Mobile Safari/537.36')
    m = ctx2.new_page()
    m.on('console', lambda x: errors.append('[m console] ' + x.text) if x.type == 'error' else None)
    m.on('pageerror', lambda e: errors.append('[m pageerror] ' + str(e)))
    m.goto(URL, wait_until='networkidle')
    m.fill('#signId', 'nayeong_family'); m.fill('#signPw', '1234'); m.fill('#signPw2', '1234')
    m.click('[data-act="doSignup"]'); m.wait_for_timeout(400)
    m.click('[data-act="pickChild"][data-id="daon"]'); m.wait_for_timeout(400)
    check('모바일 하단탭', m.is_visible('.tabbar'))
    check('모바일 가로 넘침 없음', m.evaluate("document.documentElement.scrollWidth - window.innerWidth") <= 0, m.evaluate("document.documentElement.scrollWidth - window.innerWidth"))
    m.screenshot(path=os.path.join(SHOTS, 'live-08-mobile-home.png'))
    m.click('.tabbar button[data-view="shop"]'); m.wait_for_timeout(300)
    m.screenshot(path=os.path.join(SHOTS, 'live-09-mobile-shop.png'))
    check('모바일 상점 넘침 없음', m.evaluate("document.documentElement.scrollWidth - window.innerWidth") <= 0)
    ctx2.close()
    b.close()

print(f'{sum(R)}/{len(R)} 통과')
print('오류', len(errors))
for e in errors[:15]: print(e)
