"""배포 사이트에서 아이 화면에 '첫째'·'둘째' 호칭이 없는지 확인 (PC + 모바일)

실제 soso-home 기록을 건드리지 않도록 Firebase CDN을 가짜 모듈로 바꿔 실행한다.
부모 화면의 '첫째 지훈 / 둘째 다온' 구분은 그대로 남아 있는지도 함께 확인한다.
"""
import os, sys
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FAKE = os.path.join(ROOT, 'tests', 'fake-firebase')
SHOTS = os.path.join(ROOT, 'shots')
URL = 'https://sunshinesoso.github.io/kids-planner/'
BANNED = ('첫째', '둘째')
KID_VIEWS = ['home', 'schedule', 'missions', 'learn', 'shop', 'character', 'game', 'growth', 'books']
HJ_TABS = ['home', 'level', 'today', 'write', 'quiz', 'review', 'dex', 'exam', 'char']

R, ERR = [], []


def check(name, cond, extra=''):
    R.append(bool(cond))
    print(('PASS  ' if cond else 'FAIL  ') + name + (('  [' + str(extra)[:300] + ']') if extra and not cond else ''))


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


def banned_hits(page):
    txt = page.evaluate('() => document.body.innerText')
    return [ln.strip() for ln in txt.split('\n') if any(b in ln for b in BANNED)]


def kid_walk(page, name, tag, mobile=False):
    ids = page.evaluate("""() => ({
        top: (document.querySelector('.topbar .tb-t') || {}).textContent || '',
        brand: (document.querySelector('.side-brand .sb-s') || {}).textContent || '',
        acct: (document.querySelector('.ks-acct b') || {}).textContent || '',
        hero: (document.querySelector('.hwho-n') || {}).textContent || ''
    })""")
    check(f'{tag} 상단바 = {name}', ids['top'].strip() == name, repr(ids['top']))
    if not mobile:
        check(f'{tag} 사이드 내 계정 = {name}', ids['acct'].strip() == name, repr(ids['acct']))
        check(f'{tag} 사이드 브랜드 = {name} 계정', ids['brand'].strip() == name + ' 계정', repr(ids['brand']))
    check(f'{tag} 홈 배너 = {name}', ids['hero'].strip() == name, repr(ids['hero']))
    check(f'{tag} 홈 첫째/둘째 없음', not banned_hits(page), banned_hits(page)[:3])
    page.screenshot(path=os.path.join(SHOTS, f'live-nfs-{tag}-home.png'), full_page=True)

    for v in KID_VIEWS[1:]:
        page.evaluate(f"window.KP.go('{v}')"); page.wait_for_timeout(300)
        check(f'{tag} {v} 첫째/둘째 없음', not banned_hits(page), banned_hits(page)[:3])
    for t in HJ_TABS:
        page.evaluate(f"window.KP.goHj('{t}')"); page.wait_for_timeout(300)
        check(f'{tag} 한자:{t} 첫째/둘째 없음', not banned_hits(page), banned_hits(page)[:3])
    page.evaluate("window.KP.go('home')"); page.wait_for_timeout(250)
    page.evaluate("window.KP.openNameEdit(KP.activeChild())"); page.wait_for_timeout(300)
    check(f'{tag} 별명 바꾸기 창 첫째/둘째 없음', not banned_hits(page), banned_hits(page)[:3])
    page.screenshot(path=os.path.join(SHOTS, f'live-nfs-{tag}-rename.png'), full_page=True)
    page.evaluate('window.KP.ui.closeModal()'); page.wait_for_timeout(250)


with sync_playwright() as p:
    b = p.chromium.launch(args=['--no-sandbox'])

    ctx = b.new_context(viewport={'width': 1440, 'height': 950})
    page = ctx.new_page(); watch(page); fake_firebase(page)
    page.goto(URL, wait_until='load'); page.wait_for_timeout(2000)
    setup_accounts(page)

    login(page, 'jihun')
    kid_walk(page, '지훈', 'jihun')
    logout(page)

    login(page, 'daon')
    kid_walk(page, '다온', 'daon')
    logout(page)

    # 부모 화면의 구분(첫째 지훈 / 둘째 다온)은 그대로 남아 있어야 함
    login(page, 'nayeong')
    sidebar = page.evaluate("() => Array.from(document.querySelectorAll('.ks-btn.parent-btn')).map(e => e.textContent.trim())")
    check('부모 사이드바 구분 유지', any('첫째' in s and '지훈' in s for s in sidebar) and any('둘째' in s and '다온' in s for s in sidebar), sidebar)
    page.screenshot(path=os.path.join(SHOTS, 'live-nfs-parent-sidebar.png'), full_page=True)
    page.click('.ks-btn.parent-btn[data-id="daon"]'); page.wait_for_timeout(400)
    check('부모 미리보기 다온 머리글 이름만', '다온' in page.inner_text('.topbar') and '둘째' not in page.inner_text('.topbar'), page.inner_text('.topbar'))
    ctx.close()

    ctx2 = b.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True,
                         user_agent='Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Mobile Safari/537.36')
    m = ctx2.new_page(); watch(m, '[m]'); fake_firebase(m)
    m.goto(URL, wait_until='load'); m.wait_for_timeout(2000)
    setup_accounts(m)
    login(m, 'daon')
    kid_walk(m, '다온', 'daon-m', mobile=True)
    check('모바일 넘침 없음', m.evaluate('document.documentElement.scrollWidth - window.innerWidth') <= 0)
    ctx2.close()
    b.close()

print(f'{sum(R)}/{len(R)} 통과')
print('오류', len(ERR))
for e in ERR[:10]:
    print(e)
sys.exit(0 if all(R) and not ERR else 1)
