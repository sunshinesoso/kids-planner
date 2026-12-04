"""아이 별명(표시 이름) 변경 — 부모 설정·아이 직접 변경, 모든 화면 반영 검증"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import run, create_accounts, login_as, logout

SHOTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'shots')
os.makedirs(SHOTS, exist_ok=True)
R = []


def check(name, cond, extra=''):
    R.append((bool(cond), name, extra))
    print(('PASS  ' if cond else 'FAIL  ') + name + (('   [' + str(extra) + ']') if extra and not cond else ''))


def shot(page, n):
    page.screenshot(path=os.path.join(SHOTS, n), full_page=True)


def go(page, view):
    page.evaluate("KP.ui.mode='parent'; KP.ui.view='%s'; KP.render();" % view)
    page.wait_for_timeout(250)


def flows(page, base):
    create_accounts(page)
    login_as(page, 'nayeong_family')

    # 승인 목록 검증용 요청 하나 만들기
    page.evaluate("""() => {
      var id = Store.missions('jihun')[0].id;
      Store.requestMission('jihun', id);
      Store.save();
    }""")

    # --- 부모: 설정에서 첫째 별명 변경 ---
    go(page, 'psettings')
    check('[부모] 자녀 별명 입력칸 있음', page.is_visible('#kidName_jihun') and page.is_visible('#kidName_daon'))
    check('[부모] 기본 별명 지훈', page.input_value('#kidName_jihun') == '지훈')
    page.fill('#kidName_jihun', '복돌이')
    page.click('[data-act="saveKidName"][data-who="jihun"]')
    page.wait_for_timeout(300)
    check('[부모] 별명 저장됨(Store)', page.evaluate("Store.state.children.jihun.name") == '복돌이')
    check('[부모] 저장 후 입력칸 유지', page.input_value('#kidName_jihun') == '복돌이')
    check('[부모] 설정 하단 안내도 반영', '복돌이' in page.inner_text('#app'))
    shot(page, 'nick-01-parent-settings.png')

    go(page, 'pdash')
    body = page.inner_text('#app')
    check('[부모] 대시보드 카드에 별명', '복돌이' in body)
    check('[부모] 대시보드 옛 이름 없음', '지훈' not in body)
    shot(page, 'nick-02-parent-dash.png')

    for v, nm in (('papprove', '승인 목록'), ('plearn', '학습 관리'), ('preport', '리포트'), ('pschedule', '일정 관리')):
        go(page, v)
        t = page.inner_text('#app')
        check('[부모] %s 화면에 별명' % nm, '복돌이' in t, t[:80].replace('\n', ' '))
        check('[부모] %s 화면에 옛 이름 없음' % nm, '지훈' not in t)

    # 아이 화면(부모 미리보기)
    page.evaluate("KP.viewAsKid('jihun')")
    page.wait_for_timeout(300)
    check('[아이 화면] 상단 이름 별명', '복돌이' in page.inner_text('.hero'))
    check('[아이 화면] 인사말 별명', '복돌이' in page.inner_text('.hero'))
    shot(page, 'nick-03-kid-home-nick.png')
    page.evaluate("KP.go('character')"); page.wait_for_timeout(250)
    check('[아이 화면] 캐릭터 화면 별명', '복돌이' in page.inner_text('#app'))
    page.evaluate("KP.backToParent()"); page.wait_for_timeout(250)

    # 로그인 화면 안내문
    page.evaluate("KP.logout()"); page.wait_for_timeout(300)
    check('[로그인] 안내문에 별명', '복돌이' in page.inner_text('#app'))

    # --- 아이 본인이 직접 변경 ---
    login_as(page, 'daon')
    page.wait_for_timeout(300)
    check('[아이] 홈 상단 연필 버튼', page.is_visible('[data-act="editName"]'))
    page.click('[data-act="editName"]')
    page.wait_for_timeout(250)
    check('[아이] 별명 모달 열림', page.is_visible('#kidNameInput'))
    check('[아이] 모달 기본값 다온', page.input_value('#kidNameInput') == '다온')
    shot(page, 'nick-04-kid-edit-modal.png')
    page.fill('#kidNameInput', '콩이')
    page.click('[data-act="saveKidName"][data-who="daon"]')
    page.wait_for_timeout(350)
    check('[아이] 본인 별명 저장', page.evaluate("Store.state.children.daon.name") == '콩이')
    check('[아이] 모달 닫힘', page.query_selector('#kidNameInput') is None)
    check('[아이] 상단 이름 즉시 반영', '콩이' in page.inner_text('.hero'))
    page.evaluate("KP.go('shop')"); page.wait_for_timeout(250)
    check('[아이] 상점 화면 이름', '콩이' in page.inner_text('#app'))
    shot(page, 'nick-05-kid-shop-renamed.png')
    page.evaluate("KP.go('home')"); page.wait_for_timeout(250)

    # 남의 별명은 못 바꿈 (액션 직접 호출)
    before = page.evaluate("Store.state.children.jihun.name")
    page.evaluate("""() => {
      var i = document.createElement('input'); i.id='kidName_jihun'; i.value='침입'; document.body.appendChild(i);
      var b = document.createElement('button'); b.setAttribute('data-act','saveKidName'); b.setAttribute('data-who','jihun');
      document.body.appendChild(b); b.click();
    }""")
    page.wait_for_timeout(250)
    check('[아이] 형제 별명 변경 차단', page.evaluate("Store.state.children.jihun.name") == before)
    check('[아이] 차단 안내 토스트', page.query_selector('#toasts') is not None and '내 별명만' in page.inner_text('#toasts'))

    # 빈 값·10자 초과 거부
    page.evaluate("KP.openNameEdit('daon')"); page.wait_for_timeout(200)
    page.fill('#kidNameInput', '   ')
    page.click('[data-act="saveKidName"][data-who="daon"]'); page.wait_for_timeout(200)
    check('[검증] 빈 별명 거부', page.evaluate("Store.state.children.daon.name") == '콩이')
    page.evaluate("document.getElementById('kidNameInput').value='12345678901'")
    page.click('[data-act="saveKidName"][data-who="daon"]'); page.wait_for_timeout(200)
    check('[검증] 11자 거부', page.evaluate("Store.state.children.daon.name") == '콩이')
    check('[검증] 거부 후 모달 유지', page.is_visible('#kidNameInput'))
    page.fill('#kidNameInput', '콩이')
    page.click('[data-act="closeModal"]'); page.wait_for_timeout(200)

    # 새로고침 후 유지
    page.reload(); page.wait_for_timeout(700)
    role = page.evaluate("KP.session && KP.session.role")
    check('새로고침 후 세션 유지(다온)', role == 'daon', role)
    if role != 'daon':
        login_as(page, 'daon'); page.wait_for_timeout(300)
    check('새로고침 후 별명 유지', page.evaluate("Store.state.children.daon.name") == '콩이')
    check('새로고침 화면에 콩이', '콩이' in page.inner_text('#app'))

    # 부모 화면에서도 두 별명 확인
    page.evaluate("KP.logout()"); page.wait_for_timeout(300)
    login_as(page, 'nayeong_family')
    go(page, 'psettings')
    check('[부모] 첫째 별명 유지', page.input_value('#kidName_jihun') == '복돌이')
    check('[부모] 둘째 별명 유지', page.input_value('#kidName_daon') == '콩이')
    shot(page, 'nick-06-parent-both.png')


def main():
    errors = list(run(flows, width=1440, height=950))
    print('\n--- 데스크톱 오류 %d건 ---' % len(errors))
    for e in errors[:20]:
        print(e)
    check('데스크톱 콘솔/페이지/HTTP 오류 0건', len(errors) == 0, errors[:5])

    print('\n=== 모바일 (390x844) ===')
    errors2 = list(run(flows, width=390, height=844, mobile=True,
                       user_agent='Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1'))
    print('\n--- 모바일 오류 %d건 ---' % len(errors2))
    for e in errors2[:20]:
        print(e)
    check('모바일 콘솔/페이지/HTTP 오류 0건', len(errors2) == 0, errors2[:5])

    fails = [r for r in R if not r[0]]
    print('\n결과: %d/%d 통과, 실패 %d' % (len(R) - len(fails), len(R), len(fails)))
    for f in fails:
        print('FAILED:', f[1], f[2])
    return 0 if not fails else 1


if __name__ == '__main__':
    sys.exit(main())
