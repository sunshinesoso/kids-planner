"""배포 사이트(v1.5.0) 아이 홈 라이브 검증·캡처 — 가짜 Firebase로 실제 soso-kids 기록은 건드리지 않음"""
import os, sys, json
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FAKE = os.path.join(ROOT, 'tests', 'fake-firebase')
SHOTS = os.path.join(ROOT, 'shots')
URL = 'https://sunshinesoso.github.io/kids-planner/'
os.makedirs(SHOTS, exist_ok=True)
MOBILE_UA = ('Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 '
             '(KHTML, like Gecko) Chrome/120 Mobile Safari/537.36')

R = []
def check(name, cond, extra=''):
    R.append(bool(cond))
    print(('PASS  ' if cond else 'FAIL  ') + name + (('  [' + str(extra) + ']') if extra and not cond else ''))

def fake_firebase(page):
    def handler(route):
        name = 'app.js' if route.request.url.endswith('firebase-app.js') else 'firestore.js'
        route.fulfill(status=200, content_type='application/javascript',
                      body=open(os.path.join(FAKE, name), encoding='utf-8').read())
    page.route('https://www.gstatic.com/firebasejs/**', handler)

def clean(page):
    page.evaluate("() => { var t = document.getElementById('toasts'); if (t) t.remove(); }")
    page.wait_for_timeout(120)

def setup_accounts(page):
    if not page.is_visible('#suId') and page.is_visible('[data-act="authShowSetup"]'):
        page.click('[data-act="authShowSetup"]'); page.wait_for_timeout(300)
    for ident in ('nayeong', 'jihun', 'daon'):
        page.fill('#suId', ident); page.fill('#suPw', '1234'); page.fill('#suPw2', '1234')
        page.click('[data-act="setupNext"]'); page.wait_for_timeout(250)

def login(page, ident):
    page.fill('#loginId', ident); page.fill('#loginPw', '1234')
    page.click('[data-act="doLogin"]'); page.wait_for_timeout(700)

CARDS = ['오늘의 학습', '영어 탐험 월드', '한자 탐험 월드', '포인트 상점',
         '내 캐릭터', '게임시간', '나의 성장', '내 교재']

errors = []
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch(args=['--no-sandbox'])

    # ---------------- PC 1440 (지훈) ----------------
    ctx = b.new_context(viewport={'width': 1440, 'height': 950}, device_scale_factor=1)
    page = ctx.new_page()
    page.on('console', lambda m: errors.append('[pc console] ' + m.text) if m.type == 'error' else None)
    page.on('pageerror', lambda e: errors.append('[pc pageerror] ' + str(e)))
    fake_firebase(page)
    page.goto(URL, wait_until='load'); page.wait_for_timeout(2400)
    check('PC 접속·제목', page.title() == '우리 아이 플래너', page.title())
    setup_accounts(page); login(page, 'jihun')
    page.wait_for_timeout(1200); clean(page)
    cp = ctx.cookies()
    swcache = page.evaluate("""async () => {
        try { const r = await navigator.serviceWorker.ready; await new Promise(s=>setTimeout(s,600));
              const k = await caches.keys(); return k.join(','); } catch(e) { return 'ERR ' + e; } }""")
    check('서비스워커 캐시 v1.5.0', 'kids-planner-v1.5.0' in str(swcache), swcache)
    check('본문 v1.5.0 표기', 'v1.5.0' in page.inner_text('.side-foot'), page.inner_text('.side-foot'))
    cards = page.eval_on_selector_all('.kcard b', 'els => els.map(e => e.textContent)')
    check('PC 메뉴 카드 8개·순서', cards == CARDS, cards)
    cols = page.evaluate("getComputedStyle(document.querySelector('.kmenu')).gridTemplateColumns")
    check('PC 4열 그리드', len(cols.split()) == 4, cols)
    check('PC 가로 넘침 없음', page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth") == 0,
          page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth"))
    ms = page.eval_on_selector_all('.kr-panel .mlist .mrow .mi-t b', 'els => els.map(e => e.textContent)')
    check('PC 미션 3개(영단어·한자 없음)', len(ms) == 3 and not any('영단어' in x or '한자' in x for x in ms), ms)
    sched = page.eval_on_selector_all('.sched-day .sched-row', 'els => els.length')
    check('PC 하루 일정 전체 표시(3개 이상)', sched >= 3, sched)
    check('PC 미션 전체 보기 링크 없음', page.locator('button.linkish:has-text("미션 전체 보기")').count() == 0)
    check('PC 배너 중복 칩 없음', page.locator('.hstat:has-text("오늘 미션")').count() == 0)
    page.screenshot(path=os.path.join(SHOTS, 'live-v150-home-pc.png'), full_page=True)
    ctx.close()

    # ---------------- 모바일 390 (다온) ----------------
    m = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=1,
                      is_mobile=True, has_touch=True, user_agent=MOBILE_UA)
    mp = m.new_page()
    mp.on('console', lambda mm: errors.append('[m console] ' + mm.text) if mm.type == 'error' else None)
    mp.on('pageerror', lambda e: errors.append('[m pageerror] ' + str(e)))
    fake_firebase(mp)
    mp.goto(URL, wait_until='load'); mp.wait_for_timeout(2400)
    setup_accounts(mp); login(mp, 'daon')
    mp.wait_for_timeout(1200); clean(mp)
    mcards = mp.eval_on_selector_all('.kcard b', 'els => els.map(e => e.textContent)')
    check('모바일 메뉴 카드 8개·순서', mcards == CARDS, mcards)
    mcols = mp.evaluate("getComputedStyle(document.querySelector('.kmenu')).gridTemplateColumns")
    check('모바일 2열 그리드', len(mcols.split()) == 2, mcols)
    check('모바일 가로 넘침 없음', mp.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth") == 0,
          mp.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth"))
    mms = mp.eval_on_selector_all('.kr-panel .mlist .mrow .mi-t b', 'els => els.map(e => e.textContent)')
    check('모바일 미션 3개(다온: 책15·도요새·장난감)', len(mms) == 3, mms)
    msched = mp.eval_on_selector_all('.sched-day .sched-row', 'els => els.length')
    check('모바일 하루 일정 표시', msched >= 3, msched)
    hgt = mp.evaluate('() => Math.ceil(document.documentElement.scrollHeight)')
    mp.set_viewport_size({'width': 390, 'height': max(844, min(hgt + 8, 3000))})
    mp.wait_for_timeout(500); clean(mp)
    check('모바일 확장 후 넘침 없음', mp.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth") == 0)
    mp.screenshot(path=os.path.join(SHOTS, 'live-v150-home-m.png'), full_page=False)
    m.close()
    b.close()

print('\n=== 오류 %d 건 ===' % len(errors))
for e in errors[:15]:
    print(' ', e)
print('%d / %d 통과' % (sum(R), len(R)))
