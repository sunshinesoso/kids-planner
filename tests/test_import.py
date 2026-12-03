"""첫 실행·로그인 화면의 '다른 기기 데이터 불러오기(Firebase)'(UI + pullOnce 로직) 검증"""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import run, create_accounts, login_as

SHOTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'shots')
os.makedirs(SHOTS, exist_ok=True)
R = []


def check(name, cond, extra=''):
    R.append((bool(cond), name, extra))
    print(('PASS  ' if cond else 'FAIL  ') + name + (('   [' + str(extra) + ']') if extra and not cond else ''))


def shot(page, n):
    page.screenshot(path=os.path.join(SHOTS, n), full_page=True)


def flows(page, base):
    # 1) 부모 기기처럼 계정 3개를 만들고, 그 상태를 '다른 기기' 데이터로 저장
    create_accounts(page)
    page.wait_for_timeout(200)
    remote = page.evaluate("JSON.stringify(Store.state)")

    # 2) 새 기기: 초기화 후 첫 실행(온보딩) 화면
    page.evaluate("localStorage.clear()")
    page.reload()
    page.wait_for_timeout(700)
    check('[온보딩] 계정 만들기 화면', page.is_visible('#suId'))
    check('[온보딩] 불러오기 버튼 있음', page.is_visible('[data-act="openImport"]'))
    check('[온보딩] 안내 문구', '다른 기기 데이터 불러오기' in page.inner_text('#app'))
    shot(page, 'imp-01-onboarding.png')

    page.click('[data-act="openImport"]')
    page.wait_for_timeout(250)
    check('[모달] 가족 코드 입력', page.is_visible('#impCode'))
    check('[모달] firebaseConfig 입력', page.is_visible('#impConfig'))
    check('[모달] 불러오기 버튼', page.is_visible('[data-act="doImport"]'))
    shot(page, 'imp-02-modal.png')

    # 빈 값 검증
    page.click('[data-act="doImport"]')
    page.wait_for_timeout(300)
    check('[검증] firebaseConfig 없으면 안내', 'firebaseConfig' in page.inner_text('#impStatus'))
    page.fill('#impCode', 'nayeong-home-1')
    page.click('[data-act="doImport"]')
    page.wait_for_timeout(300)
    check('[검증] firebaseConfig 형식 오류 안내', 'firebaseConfig' in page.inner_text('#impStatus'))

    # 3) Firebase 대신 가족 데이터를 돌려주는 스텁으로 실제 가져오기 흐름 검증
    page.evaluate("""(remote) => {
      window.__connectCalled = 0;
      Store.cloud.fetchFamily = function () { return Promise.resolve(JSON.parse(remote)); };
      Store.cloud.connect = function () { window.__connectCalled++; };
    }""", remote)
    page.fill('#impCode', 'nayeong-home-1')
    page.fill('#impConfig', 'const firebaseConfig = { apiKey: "k", projectId: "p", appId: "a" };')
    page.click('[data-act="doImport"]')
    page.wait_for_timeout(700)

    check('[불러오기] 로그인 화면으로 전환', page.is_visible('#loginId'))
    check('[불러오기] 계정 만들기 화면 사라짐', page.query_selector('#suId') is None)
    check('[불러오기] 계정 3개 복원', page.evaluate("['parent','jihun','daon'].every(w=>!!Store.account(w))"))
    check('[불러오기] 비밀번호 해시 유지', page.evaluate("Store.account('parent').pw.length") == 64)
    check('[불러오기] Firebase 설정 저장', page.evaluate("Store.state.settings.firebase.code") == 'nayeong-home-1')
    check('[불러오기] 동기화 켜짐', page.evaluate("Store.state.settings.firebase.enabled") is True)
    check('[불러오기] 실시간 동기화 연결 호출', page.evaluate("window.__connectCalled") == 1)
    check('[불러오기] 이 기기 deviceId 유지', page.evaluate("Store.state.meta.deviceId") != json.loads(remote)['meta']['deviceId'])
    check('[불러오기] 로그인 화면 안내', '로그인' in page.inner_text('#app'))
    shot(page, 'imp-03-after-import-login.png')

    # 4) 기존 계정으로 로그인 → 데이터 그대로
    login_as(page, 'nayeong_family')
    page.wait_for_timeout(400)
    check('[복원] 부모 로그인', page.evaluate("KP.session.role") == 'parent')
    check('[복원] 데이터 유지(미션 은행)', page.evaluate("Store.missions('jihun').length") > 0)
    shot(page, 'imp-04-parent-dashboard.png')

    # 5) 새로고침 후에도 유지
    page.reload(); page.wait_for_timeout(800)
    check('[복원] 새로고침 후 로그인 유지', page.evaluate("KP.session.role") == 'parent')
    check('[복원] 새로고침 후 계정 유지', page.evaluate("!!Store.account('daon')"))

    # 6) 아이 로그인도 그대로
    page.evaluate("KP.logout()"); page.wait_for_timeout(300)
    login_as(page, 'daon')
    page.wait_for_timeout(300)
    check('[복원] 둘째 로그인', page.evaluate("KP.session.role") == 'daon')
    check('[복원] 둘째 홈 표시', page.is_visible('.hud'))
    shot(page, 'imp-05-kid-home.png')


# 가짜 firebaseConfig(projectId 'p')로 테스트하므로, 브라우저 종료 시 Firestore 연결이 끊기며
# 남는 requestfailed는 앱 오류가 아니에요. 콘솔 오류·페이지 오류·HTTP 오류만 엄격히 봅니다.
def hard_errors(errors):
    return [e for e in errors if 'firestore.googleapis.com' not in e]


def main():
    errors = list(run(flows, width=1440, height=950))
    print('\n--- 데스크톱 오류 %d건 (Firestore 테스트 연결 끊김 %d건 제외) ---' % (len(errors), len(errors) - len(hard_errors(errors))))
    for e in errors[:20]:
        print(e)
    check('데스크톱 콘솔/페이지/HTTP 오류 0건', len(hard_errors(errors)) == 0, hard_errors(errors)[:5])

    print('\n=== 모바일 (390x844) ===')
    errors2 = list(run(flows, width=390, height=844, mobile=True,
                       user_agent='Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1'))
    print('\n--- 모바일 오류 %d건 (Firestore 테스트 연결 끊김 %d건 제외) ---' % (len(errors2), len(errors2) - len(hard_errors(errors2))))
    for e in errors2[:20]:
        print(e)
    check('모바일 콘솔/페이지/HTTP 오류 0건', len(hard_errors(errors2)) == 0, hard_errors(errors2)[:5])

    fails = [r for r in R if not r[0]]
    print('\n결과: %d/%d 통과, 실패 %d' % (len(R) - len(fails), len(R), len(fails)))
    for f in fails:
        print('FAILED:', f[1], f[2])
    return 0 if not fails else 1


if __name__ == '__main__':
    sys.exit(main())
