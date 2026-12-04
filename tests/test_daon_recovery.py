"""둘째(다온) 계정 진입 복구 경로 검증: 빠진 계정 안내 → 설정에서 만들기 → 로그인, 그리고 렌더 오류 안내"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import run, create_accounts, login_as, logout

SHOTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'shots')
os.makedirs(SHOTS, exist_ok=True)
R = []

def check(name, cond, extra=''):
    R.append(bool(cond))
    print(('PASS  ' if cond else 'FAIL  ') + name + (('   [' + str(extra) + ']') if extra != '' and not cond else ''))

def shot(page, n, full=True):
    page.screenshot(path=os.path.join(SHOTS, n), full_page=full)

def to_auth(page):
    page.evaluate("KP.quiz=null; KP.session={role:null,childId:null}; try{localStorage.removeItem('kp-session')}catch(e){}; KP.ui.mode='auth'; KP.ui.authView=''; KP.render();")
    page.wait_for_timeout(400)

def flows(page, base):
    create_accounts(page)

    # ---- 1) 다온 계정이 사라진 상태(동기화 덮어쓰기 등) 재현 ----
    page.evaluate("Store.state.accounts.daon=null; Store.save({cloud:false});")
    to_auth(page)
    body = page.inner_text('#app')
    check('계정이 빠지면 로그인 화면 유지(부모 계정 있음)', page.is_visible('#loginId'))
    check('빠진 계정 안내 문구 표시', '아직 없는 계정' in body and '다온' in body, body[:300])
    check('빠진 계정 만들기 버튼', '빠진 계정 만들기' in body)

    page.fill('#loginId', 'daon'); page.fill('#loginPw', '1234')
    page.click('[data-act="doLogin"]'); page.wait_for_timeout(2500)
    err = page.inner_text('#loginErr') if page.is_visible('#loginErr') else ''
    print('   · 다온 로그인 실패 안내:', err.replace('\n', ' ')[:120])
    check('없는 계정은 이유를 분명히 안내', '없는 아이디' in err or '계정 관리' in err, err)
    check('서버 탓으로만 안내하지 않음', '가족 기록이 아직 없어요' not in err, err)
    shot(page, 'rc-01-missing-daon.png')

    # ---- 2) 부모 로그인 → 설정에서 다온 계정 만들기 ----
    login_as(page, 'nayeong_family'); page.wait_for_timeout(600)
    page.evaluate("KP.ui.view='psettings'; KP.render();"); page.wait_for_timeout(400)
    body = page.inner_text('#app')
    check('설정 계정 관리에 계정 없음 표시', '계정이 없어요' in body, body[-300:])
    check('다온 계정 만들기 버튼', page.evaluate("!!document.querySelector('[data-act=\"saveAcct\"][data-who=\"daon\"]')"))
    page.fill('#acctId_daon', 'daon'); page.fill('#acctPw_daon', '1234')
    page.click('[data-act="saveAcct"][data-who="daon"]'); page.wait_for_timeout(800)
    check('계정 만들기 후 저장됨', page.evaluate("Store.account('daon') && Store.account('daon').pw.length===64"), page.evaluate("Store.account('daon')"))
    shot(page, 'rc-02-settings-create.png')

    # ---- 3) 다시 로그인: 다온 들어가짐 ----
    logout(page)
    login_as(page, 'daon'); page.wait_for_timeout(700)
    check('새로 만든 다온 계정으로 로그인', page.evaluate("KP.ui.mode") == 'kid' and page.evaluate("KP.ui.childId") == 'daon')
    check('다온 홈이 실제로 그려짐', '오늘 미션' in page.inner_text('.page'), page.inner_text('.page')[:120])
    shot(page, 'rc-03-daon-home.png')

    # ---- 4) 비밀번호만 틀렸을 때 안내 ----
    logout(page)
    page.fill('#loginId', 'daon'); page.fill('#loginPw', '9999')
    page.click('[data-act="doLogin"]'); page.wait_for_timeout(2500)
    err = page.inner_text('#loginErr') if page.is_visible('#loginErr') else ''
    print('   · 비밀번호 오류 안내:', err.replace('\n', ' ')[:120])
    check('비밀번호 오류는 그렇게 안내', '비밀번호가 맞지 않아요' in err and '계정 관리' in err, err)

    # ---- 5) 부모 화면 '아이 화면' 버튼 → 아이 골라 들어가기 ----
    login_as(page, 'nayeong_family'); page.wait_for_timeout(600)
    page.evaluate("KP.pickKidScreen()"); page.wait_for_timeout(400)
    body = page.inner_text('.modal')
    check('아이 화면 고르기: 첫째, 둘째 모두', '지훈 화면' in body and '다온 화면' in body, body[:200])
    shot(page, 'rc-05-kid-picker.png')
    page.click('.modal [data-act="parentToKid"][data-id="daon"]'); page.wait_for_timeout(500)
    check('고른 다온 화면 바로 열림', page.evaluate("KP.ui.mode") == 'kid' and page.evaluate("KP.ui.childId") == 'daon')
    check('다온 홈 내용 표시', '오늘 미션' in page.inner_text('.page'))
    page.evaluate("KP.backToParent()"); page.wait_for_timeout(300)
    check('부모 화면으로 복귀', page.evaluate("KP.ui.mode") == 'parent')
    page.evaluate("KP.pickKidScreen()"); page.wait_for_timeout(300)
    page.click('.modal [data-act="parentToKid"][data-id="jihun"]'); page.wait_for_timeout(400)
    check('첫째 화면도 동일하게 열림', page.evaluate("KP.ui.childId") == 'jihun')
    page.evaluate("KP.backToParent()"); page.wait_for_timeout(300)

    # ---- 6) 화면 그리기 오류 시 안내 카드 ----
    page.evaluate("(function(){window.__origKidHome = KP.views.kidHome; KP.views.kidHome = function(){ throw new Error('테스트용 오류'); }; KP.session={role:'parent',childId:'daon'}; KP.ui.mode='kid'; KP.ui.childId='daon'; KP.ui.view='home'; KP.render();})()")
    page.wait_for_timeout(300)
    body = page.inner_text('#app')
    check('오류 시 빈 화면 대신 안내 카드', '잠시 문제가 생겼어요' in body and '테스트용 오류' in body, body[:200])
    shot(page, 'rc-06-render-error.png')
    page.evaluate("KP.views.kidHome = window.__origKidHome; document.querySelector('[data-act=\"goHome\"]').click();")
    page.wait_for_timeout(400)
    check('홈으로 가기 누르면 정상 화면', '오늘 미션' in page.inner_text('.page') and '잠시 문제가 생겼어요' not in page.inner_text('#app'))
    shot(page, 'rc-07-home-after-error.png')

errs = run(flows)
print()
print('%d/%d 통과' % (sum(1 for r in R if r), len(R)))
print('ERRORS:', len(errs))
for e in errs[:20]:
    print(e)
sys.exit(0 if all(R) and not errs else 1)
