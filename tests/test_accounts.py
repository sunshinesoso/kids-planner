"""개별 계정(부모·첫째·둘째) 로그인 분리 테스트 — 데스크톱 1440 / 모바일 390"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import run

SHOTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'shots')
os.makedirs(SHOTS, exist_ok=True)
R = []
def check(name, cond, extra=''):
    R.append(bool(cond))
    print(('PASS  ' if cond else 'FAIL  ') + name + (('   [' + str(extra) + ']') if extra and not cond else ''))
def st(page):
    return page.evaluate("JSON.parse(JSON.stringify(window.Store.state))")

def fill_step(page, ident, pw):
    page.fill('#suId', ident)
    page.fill('#suPw', pw)
    page.fill('#suPw2', pw)
    page.click('[data-act="setupNext"]')
    page.wait_for_timeout(250)

def create_accounts(page, parent=('nayeong', '1111'), jihun=('jihun', '2222'), daon=('daon', '3333')):
    fill_step(page, *parent)
    fill_step(page, *jihun)
    fill_step(page, *daon)

def login(page, ident, pw):
    page.fill('#loginId', ident)
    page.fill('#loginPw', pw)
    page.click('[data-act="doLogin"]')
    page.wait_for_timeout(450)

def logout(page):
    for sel in ('.side [data-act="logout"]', '.topbar [data-act="logout"]'):
        if page.is_visible(sel):
            page.click(sel)
            page.wait_for_timeout(250)
            return
    # 아이 홈은 사이드바가 없으므로 설정 모달 대신 앱 API로 로그아웃
    page.evaluate("KP.logout()")
    page.wait_for_timeout(250)

def desktop(page, base):
    # ---------- 1. 첫 실행 온보딩 ----------
    page.screenshot(path=os.path.join(SHOTS, 'acct-01-setup-parent.png'))
    check('첫 실행: 계정 만들기 화면', page.is_visible('#suId'))
    check('첫 단계는 부모 계정', '부모' in page.inner_text('.auth-body'))
    check('단계 표시 3개', page.evaluate("document.querySelectorAll('.auth-steps span').length") == 3)

    # 중복 아이디 거부
    page.fill('#suId', 'nayeong'); page.fill('#suPw', '1111'); page.fill('#suPw2', '1111')
    page.click('[data-act="setupNext"]'); page.wait_for_timeout(200)
    page.fill('#suId', 'nayeong'); page.fill('#suPw', '2222'); page.fill('#suPw2', '2222')
    page.click('[data-act="setupNext"]'); page.wait_for_timeout(250)
    check('아이디 중복 거부', page.is_visible('.form-error') and '이미 쓰고 있는' in page.inner_text('#suErr'))
    # 짧은 비밀번호 거부
    page.fill('#suId', 'jihun'); page.fill('#suPw', '12'); page.fill('#suPw2', '12')
    page.click('[data-act="setupNext"]'); page.wait_for_timeout(250)
    check('짧은 비밀번호 거부', '4자 이상' in page.inner_text('#suErr'))
    # 정상 입력
    page.fill('#suPw', '2222'); page.fill('#suPw2', '2222')
    page.click('[data-act="setupNext"]'); page.wait_for_timeout(250)
    check('두 번째 단계는 둘째 다온', '다온' in page.inner_text('.auth-body'))
    page.screenshot(path=os.path.join(SHOTS, 'acct-02-setup-step2.png'))
    fill_step(page, 'daon', '3333')

    check('계정 3개 만든 뒤 로그인 화면', page.is_visible('#loginId'))
    page.screenshot(path=os.path.join(SHOTS, 'acct-03-login.png'))
    s = st(page)
    accs = s.get('accounts') or {}
    check('부모 계정 저장', accs.get('parent', {}).get('id') == 'nayeong', accs.get('parent', {}).get('id'))
    check('첫째 계정 저장', accs.get('jihun', {}).get('id') == 'jihun')
    check('둘째 계정 저장', accs.get('daon', {}).get('id') == 'daon')
    check('비밀번호는 SHA-256 해시 64자', all(len(accs.get(k, {}).get('pw', '')) == 64 for k in ('parent', 'jihun', 'daon')),
          [len(accs.get(k, {}).get('pw', '')) for k in ('parent', 'jihun', 'daon')])
    check('평문 비밀번호 미저장', '1111' not in page.evaluate("localStorage.getItem('kidsPlanner.v1')"))

    # ---------- 2. 첫째 로그인 → 첫째 홈 직행 ----------
    login(page, 'jihun', '2222')
    check('첫째 로그인 → 첫째 홈', page.evaluate("KP.ui.mode") == 'kid' and page.evaluate("KP.ui.childId") == 'jihun',
          (page.evaluate("KP.ui.mode"), page.evaluate("KP.ui.childId")))
    check('첫째 화면에 지훈 표시', '지훈' in page.inner_text('.kh .plate'))
    check('아이 화면에 부모 전환 버튼 없음', page.query_selector('[data-act="pickParent"]') is None)
    check('아이 화면에 다른 아이 전환 버튼 없음', page.query_selector('.ks-btn, [data-act="switchToKid"]') is None)
    check('아이 홈에 내 이름·학년 표시', '지훈' in page.inner_text('.kh .plate') and '학년' in page.inner_text('.kh .plate'))
    page.screenshot(path=os.path.join(SHOTS, 'acct-04-jihun-home.png'), full_page=False)

    # 다른 아이/부모로 넘어가기 시도 → 막힘
    page.evaluate("KP.viewAsKid('daon')"); page.wait_for_timeout(200)
    check('첫째가 둘째 화면 전환 차단', page.evaluate("KP.ui.childId") == 'jihun' and page.evaluate("KP.ui.mode") == 'kid')
    page.evaluate("KP.pickParent()"); page.wait_for_timeout(200)
    check('첫째가 부모 화면 진입 차단', page.evaluate("KP.ui.mode") == 'kid')
    page.evaluate("KP.switchKid('daon')"); page.wait_for_timeout(200)
    check('첫째가 switchKid 차단', page.evaluate("KP.ui.childId") == 'jihun')
    page.evaluate("KP.go('pdash')"); page.wait_for_timeout(200)
    check('첫째가 부모 메뉴 이동 차단', page.evaluate("KP.ui.view") == 'home')
    check('차단 후 화면 그대로', page.evaluate("KP.ui.mode") == 'kid' and page.evaluate("KP.ui.childId") == 'jihun')

    # 새로고침해도 첫째 세션 유지
    page.reload(wait_until='networkidle'); page.wait_for_timeout(300)
    check('새로고침 후 첫째 홈 유지', page.evaluate("KP.ui.mode") == 'kid' and page.evaluate("KP.ui.childId") == 'jihun')
    logout(page)

    # ---------- 3. 둘째 로그인 → 둘째 홈 직행 ----------
    login(page, 'daon', '3333')
    check('둘째 로그인 → 둘째 홈', page.evaluate("KP.ui.mode") == 'kid' and page.evaluate("KP.ui.childId") == 'daon')
    check('둘째 화면에 다온 표시', '다온' in page.inner_text('.kh .plate'))
    check('둘째도 부모 버튼 없음', page.query_selector('[data-act="pickParent"]') is None)
    page.screenshot(path=os.path.join(SHOTS, 'acct-05-daon-home.png'), full_page=False)
    logout(page)

    # 잘못된 비밀번호
    login(page, 'daon', '9999')
    check('틀린 비밀번호 거부', page.is_visible('.form-error') and '맞지 않아요' in page.inner_text('#loginErr'))
    login(page, 'daon', '3333')

    # ---------- 4. 부모 로그인 → 부모 대시보드 ----------
    logout(page)
    login(page, 'nayeong', '1111')
    check('부모 로그인 → 부모 대시보드', page.evaluate("KP.ui.mode") == 'parent' and page.evaluate("KP.ui.view") == 'pdash')
    check('대시보드 두 아이 카드', page.evaluate("document.querySelectorAll('.kid-card').length") == 2)
    page.screenshot(path=os.path.join(SHOTS, 'acct-06-parent-dash.png'), full_page=False)

    # 자녀 화면 미리보기 → 복귀
    page.click('[data-act="parentToKid"][data-id="daon"]'); page.wait_for_timeout(250)
    check('부모가 둘째 화면 미리보기', page.evaluate("KP.ui.mode") == 'kid' and page.evaluate("KP.ui.childId") == 'daon')
    check('미리보기 표시', '미리보기' in page.inner_text('.kh-preview'))
    check('미리보기에서 부모 복귀 버튼', page.is_visible('.kh-preview [data-act="backToParent"]'))
    page.click('.kh-preview [data-act="backToParent"]'); page.wait_for_timeout(250)
    check('부모 화면 복귀', page.evaluate("KP.ui.mode") == 'parent' and page.evaluate("KP.ui.view") == 'pdash')

    # ---------- 5. 계정 관리: 둘째 비밀번호 변경 ----------
    page.click('[data-view="psettings"]:visible'); page.wait_for_timeout(300)
    check('설정에 계정 관리 3줄', page.evaluate("document.querySelectorAll('.acct-row').length") == 3)
    check('아이 계정 아이디 보임', page.evaluate("document.getElementById('acctId_jihun').value") == 'jihun')
    page.screenshot(path=os.path.join(SHOTS, 'acct-07-parent-settings.png'), full_page=True)
    page.fill('#acctPw_daon', '4444')
    page.click('[data-act="saveAcct"][data-who="daon"]'); page.wait_for_timeout(400)
    check('둘째 새 비밀번호 해시 저장', st(page)['accounts']['daon']['pw'] != accs['daon']['pw'] and
          len(st(page)['accounts']['daon']['pw']) == 64)

    # 아이디 변경
    page.fill('#acctId_daon', 'daon2')
    page.click('[data-act="saveAcct"][data-who="daon"]'); page.wait_for_timeout(350)
    check('둘째 아이디 변경', st(page)['accounts']['daon']['id'] == 'daon2')

    logout(page)
    login(page, 'daon', '3333')
    check('변경 전 둘째 비밀번호 거부', page.is_visible('#loginId'))
    login(page, 'daon2', '4444')
    check('바뀐 아이디·비밀번호로 둘째 로그인', page.evaluate("KP.ui.mode") == 'kid' and page.evaluate("KP.ui.childId") == 'daon')
    logout(page)


def mobile(page, base):
    page.screenshot(path=os.path.join(SHOTS, 'acct-m1-setup.png'))
    check('모바일: 계정 만들기 화면', page.is_visible('#suId'))
    check('모바일: 가로 넘침 없음(온보딩)', page.evaluate("document.documentElement.scrollWidth - window.innerWidth") <= 0,
          page.evaluate("document.documentElement.scrollWidth - window.innerWidth"))
    create_accounts(page, ('mom1', '1111'), ('jh01', '2222'), ('dn01', '3333'))
    check('모바일: 로그인 화면', page.is_visible('#loginId'))
    login(page, 'dn01', '3333')
    check('모바일: 둘째 로그인 → 둘째 홈', page.evaluate("KP.ui.mode") == 'kid' and page.evaluate("KP.ui.childId") == 'daon')
    check('모바일: 하단탭 없음(상단 메뉴로 이동)', page.locator('.tabbar').count() == 0)
    check('모바일: 부모 버튼 없음', page.query_selector('[data-act="pickParent"]') is None)
    check('모바일: 가로 넘침 없음(아이 홈)', page.evaluate("document.documentElement.scrollWidth - window.innerWidth") <= 0)
    page.screenshot(path=os.path.join(SHOTS, 'acct-m2-daon-home.png'))
    logout(page)
    login(page, 'mom1', '1111')
    check('모바일: 부모 로그인 → 대시보드', page.evaluate("KP.ui.mode") == 'parent')
    check('모바일: 가로 넘침 없음(부모)', page.evaluate("document.documentElement.scrollWidth - window.innerWidth") <= 0)
    page.screenshot(path=os.path.join(SHOTS, 'acct-m3-parent.png'))


def migration(page, base):
    """기존 가족 공용 계정(localStorage) → 부모 계정으로 이어받고, 아이 계정만 추가 설정"""
    page.evaluate("""async () => {
        localStorage.clear();
        const h = await Store.hashText('1234');
        localStorage.setItem('kidsPlanner.v1', JSON.stringify({
          v: 1,
          family: { id: 'old_family', pw: h, name: '나영님네', pin: '' },
          children: { jihun: { id: 'jihun', p: 120, xp: 30, level: 1 }, daon: { id: 'daon', p: 40, xp: 5, level: 1 } }
        }));
      }""")
    page.reload(wait_until='networkidle'); page.wait_for_timeout(400)
    check('기존 계정: 부모는 유지, 첫째부터 설정', page.is_visible('#suId') and '지훈' in page.inner_text('.auth-body'))
    check('기존 계정: 단계 2개', page.evaluate("document.querySelectorAll('.auth-steps span').length") == 2)
    s = st(page)
    check('기존 가족 아이디가 부모 계정으로 이관', (s.get('accounts') or {}).get('parent', {}).get('id') == 'old_family')
    fill_step(page, 'jh11', '2222')
    fill_step(page, 'dn11', '3333')
    check('아이 계정 추가 후 로그인 화면', page.is_visible('#loginId'))
    login(page, 'old_family', '1234')
    check('기존 부모 비밀번호로 로그인', page.evaluate("KP.ui.mode") == 'parent')
    s = st(page)
    check('마이그레이션 후 기존 데이터 유지', s['children']['jihun']['p'] == 120 and s['children']['daon']['p'] == 40)
    logout(page)
    login(page, 'jh11', '2222')
    check('새로 만든 첫째 계정 로그인', page.evaluate("KP.ui.childId") == 'jihun')


if __name__ == '__main__':
    print('===== 데스크톱 1440 =====')
    errs1 = run(desktop, width=1440, height=950)
    print('===== 모바일 390 =====')
    errs2 = run(mobile, width=390, height=844, mobile=True,
                user_agent='Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Mobile Safari/537.36')
    print('===== 기존 계정 마이그레이션 =====')
    errs3 = run(migration, width=1440, height=950)
    errors = errs1 + errs2 + errs3
    print('\n%d/%d 통과' % (sum(R), len(R)))
    print('콘솔·페이지 오류', len(errors))
    for e in errors[:20]:
        print(e)
    sys.exit(0 if all(R) and not errors else 1)
