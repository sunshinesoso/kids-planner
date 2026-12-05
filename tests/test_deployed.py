"""배포 사이트(sunshinesoso.github.io/kids-planner) 개별 계정 로그인 검증"""
import os, sys
from playwright.sync_api import sync_playwright

URL = 'https://sunshinesoso.github.io/kids-planner/'
SHOTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'shots')
os.makedirs(SHOTS, exist_ok=True)
errors = []
R = []
def check(name, cond, extra=''):
    R.append(bool(cond)); print(('PASS  ' if cond else 'FAIL  ') + name + (('  [' + str(extra) + ']') if extra and not cond else ''))

def install_fake_firebase(page):
    """배포 사이트여도 실제 가족 데이터(soso-kids)를 건드리지 않도록 Firebase SDK를 가짜로 물린다.
       (계정 생성·로그인 화면을 검증하기 위해 서버에 가족이 없는 상태로 만든다)"""
    fake = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fake-firebase')
    def handler(route):
        name = 'app.js' if route.request.url.endswith('firebase-app.js') else 'firestore.js'
        route.fulfill(status=200, content_type='application/javascript',
                      body=open(os.path.join(fake, name), encoding='utf-8').read())
    page.route('https://www.gstatic.com/firebasejs/**', handler)


def watch(page, tag=''):
    page.on('console', lambda m: errors.append(tag + '[console.error] ' + m.text) if m.type == 'error' else None)
    page.on('pageerror', lambda e: errors.append(tag + '[pageerror] ' + str(e)))

def fill_step(page, ident, pw):
    page.fill('#suId', ident); page.fill('#suPw', pw); page.fill('#suPw2', pw)
    page.click('[data-act="setupNext"]'); page.wait_for_timeout(300)

def login(page, ident, pw):
    page.fill('#loginId', ident); page.fill('#loginPw', pw)
    page.click('[data-act="doLogin"]'); page.wait_for_timeout(700)

def logout(page):
    for sel in ('.side [data-act="logout"]', '.topbar [data-act="logout"]'):
        if page.is_visible(sel):
            page.click(sel); page.wait_for_timeout(400); return
    page.evaluate("KP.logout()")
    page.wait_for_timeout(400)

with sync_playwright() as p:
    b = p.chromium.launch(args=['--no-sandbox'])

    # ---------- 데스크톱 ----------
    ctx = b.new_context(viewport={'width': 1440, 'height': 950})
    page = ctx.new_page(); watch(page); install_fake_firebase(page)
    page.goto(URL, wait_until='load'); page.wait_for_timeout(2500)
    check('배포 사이트 접속', page.title() == '우리 아이 플래너', page.title())
    if not page.is_visible('#suId') and page.is_visible('[data-act="authShowSetup"]'):
        page.click('[data-act="authShowSetup"]'); page.wait_for_timeout(400)
    page.screenshot(path=os.path.join(SHOTS, 'live-01-setup.png'))
    check('첫 실행 계정 만들기 화면', page.is_visible('#suId'))
    check('첫 실행에 다른 기기 불러오기 버튼', page.is_visible('[data-act="openImport"]'))
    page.click('[data-act="openImport"]'); page.wait_for_timeout(400)
    check('불러오기 모달 입력칸', page.is_visible('#impCode') and page.is_visible('#impConfig'))
    page.click('[data-act="closeModal"]'); page.wait_for_timeout(200)
    check('부모 → 지훈 → 다온 3단계', page.evaluate("document.querySelectorAll('.auth-steps span').length") == 3)
    fill_step(page, 'nayeong', '1234')
    fill_step(page, 'jihun', '1234')
    fill_step(page, 'daon', '1234')
    check('3개 계정 생성 후 로그인 화면', page.is_visible('#loginId'))
    page.screenshot(path=os.path.join(SHOTS, 'live-02-login.png'))
    check('계정 3개 저장', page.evaluate("['parent','jihun','daon'].every(k=>Store.account(k)&&Store.account(k).pw.length===64)"))

    login(page, 'jihun', '1234')
    check('첫째 로그인 → 첫째 홈 직행', page.evaluate("KP.ui.mode") == 'kid' and page.evaluate("KP.ui.childId") == 'jihun')
    check('첫째 홈에 부모 버튼 없음', page.query_selector('[data-act="pickParent"]') is None)
    check('첫째 화면에 오늘의 미션', '오늘의 미션' in page.inner_text('.page'))
    check('첫째 홈 RPG 메뉴 6개', page.locator('.kh .menu button').count() == 6)
    check('첫째 홈 아이 전환 스위치 없음', page.locator('.kswitch').count() == 0 and page.locator('[data-act="switchToKid"]').count() == 0)
    check('첫째 홈 초록 4버튼', page.locator('.kh .q').count() == 4)
    check('첫째 홈 탐험월드 3개', page.locator('.kh .world').count() == 3)
    page.screenshot(path=os.path.join(SHOTS, 'live-03-jihun.png'), full_page=True)
    page.evaluate("KP.viewAsKid('daon')"); page.wait_for_timeout(200)
    check('첫째가 둘째 화면 차단', page.evaluate("KP.ui.childId") == 'jihun')
    logout(page)

    login(page, 'daon', '1234')
    check('둘째 로그인 → 둘째 홈 직행', page.evaluate("KP.ui.childId") == 'daon')
    page.screenshot(path=os.path.join(SHOTS, 'live-04-daon.png'))
    logout(page)

    login(page, 'nayeong', '1234')
    check('부모 로그인 → 부모 대시보드', page.evaluate("KP.ui.mode") == 'parent' and page.evaluate("KP.ui.view") == 'pdash')
    page.screenshot(path=os.path.join(SHOTS, 'live-05-pdash.png'), full_page=True)
    page.click('[data-view="psettings"]:visible'); page.wait_for_timeout(400)
    check('설정 계정 관리 3줄', page.evaluate("document.querySelectorAll('.acct-row').length") == 3)
    check('설정에 Gemini API 키 입력칸', page.is_visible('#gemKey'))
    check('설정에 Gemini 연결 상태 배지', '미설정' in page.inner_text('.set-grid'))
    check('설정에 자동 동기화 카드', '기기 간 자동 동기화' in page.inner_text('.set-grid'))
    check('가족 코드 soso-kids 기본 표시', 'soso-kids' in page.inner_text('.set-grid'))
    check('기본 firebaseConfig 내장', page.evaluate("Store.cloud.usingDefaultConfig()") is True)
    page.fill('#kidName_daon', '콩이')
    page.click('[data-act="saveKidName"][data-who="daon"]'); page.wait_for_timeout(500)
    check('배포 사이트에서 둘째 별명 변경', page.evaluate("Store.state.children.daon.name") == '콩이')
    page.evaluate("KP.ui.view='plearn'; KP.render();"); page.wait_for_timeout(400)
    check('학습 관리에 키 입력칸 없음', page.query_selector('#gemKey') is None)
    check('학습 관리에 설정 이동 안내', '설정으로 이동' in page.inner_text('#app'))
    page.evaluate("KP.ui.view='psettings'; KP.render();"); page.wait_for_timeout(300)
    page.fill('#acctPw_daon', '5678')
    page.click('[data-act="saveAcct"][data-who="daon"]'); page.wait_for_timeout(600)
    check('배포 사이트에서 둘째 비밀번호 변경', page.evaluate("Store.account('daon').pw.length") == 64)
    page.screenshot(path=os.path.join(SHOTS, 'live-06-settings.png'), full_page=True)
    logout(page)
    login(page, 'daon', '1234')
    check('변경 전 비밀번호 거부', page.is_visible('#loginId'))
    login(page, 'daon', '5678')
    check('바뀐 비밀번호로 둘째 로그인', page.evaluate("KP.ui.childId") == 'daon')
    logout(page)

    page.wait_for_timeout(1800)
    check('서비스워커 등록', page.evaluate("navigator.serviceWorker.getRegistrations().then(r=>r.length)") >= 1)
    cached = page.evaluate("caches.keys()")
    check('새 캐시 버전(v1.6.0) 적용', any('v1.6.0' in k for k in cached), cached)
    ctx.close()

    # ---------- 모바일 ----------
    ctx2 = b.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True,
                         user_agent='Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Mobile Safari/537.36')
    m = ctx2.new_page(); watch(m, '[m]'); install_fake_firebase(m)
    m.goto(URL, wait_until='load'); m.wait_for_timeout(2500)
    if not m.is_visible('#suId') and m.is_visible('[data-act="authShowSetup"]'):
        m.click('[data-act="authShowSetup"]'); m.wait_for_timeout(400)
    check('모바일: 계정 만들기 화면', m.is_visible('#suId'))
    fill_step(m, 'mom1', '1234'); fill_step(m, 'jh01', '1234'); fill_step(m, 'dn01', '1234')
    check('모바일: 로그인 화면', m.is_visible('#loginId'))
    login(m, 'dn01', '1234')
    check('모바일: 둘째 로그인', m.evaluate("KP.ui.childId") == 'daon')
    check('모바일: 별명 연필 버튼', m.is_visible('[data-act="editName"]'))
    check('모바일: 하단탭 없음', m.locator('.tabbar').count() == 0)
    check('모바일: 부모 버튼 없음', m.query_selector('[data-act="pickParent"]') is None)
    check('모바일: 넘침 없음', m.evaluate("document.documentElement.scrollWidth - window.innerWidth") <= 0)
    m.screenshot(path=os.path.join(SHOTS, 'live-07-mobile.png'))
    ctx2.close()
    b.close()

print(f'{sum(R)}/{len(R)} 통과')
print('오류', len(errors))
for e in errors[:15]: print(e)
sys.exit(0 if all(R) and not errors else 1)
