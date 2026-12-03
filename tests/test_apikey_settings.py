"""Gemini API 키 입력이 부모 '설정'으로 이동했는지 검증 (데스크톱·모바일)"""
import sys, os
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


def overflow(page):
    return page.evaluate("Math.max(document.documentElement.scrollWidth, document.body.scrollWidth) - window.innerWidth")


def go_parent_view(page, view):
    page.evaluate("KP.ui.mode='parent'; KP.ui.view='%s'; KP.render();" % view)
    page.wait_for_timeout(250)


def flows(page, base):
    create_accounts(page)
    login_as(page, 'nayeong_family')

    # --- 학습 관리: 키 미설정 상태 ---
    go_parent_view(page, 'plearn')
    check('[미설정] 학습 관리에 키 입력칸 없음', page.query_selector('#gemKey') is None)
    body = page.inner_text('#app')
    check('[미설정] 안내 문구 표시', '설정에서 Gemini API 키를 먼저 입력해 주세요' in body)
    check('[미설정] 설정으로 이동 버튼', page.is_visible('button.btn[data-act="go"][data-view="psettings"]'))
    check('[미설정] 문제 생성 폼 숨김', page.query_selector('#aiSubject') is None)
    shot(page, 'key-01-plearn-unset.png')

    # 안내 버튼 → 설정 화면
    page.click('button.btn[data-act="go"][data-view="psettings"]')
    page.wait_for_timeout(300)
    check('안내 버튼으로 설정 이동', page.is_visible('#gemKey'))
    check('설정 화면 제목', '계정 · 데이터' in page.inner_text('#app'))
    check('[설정] 미설정 배지', '미설정' in page.inner_text('.set-grid'))
    shot(page, 'key-02-settings-unset.png')

    # 키 저장
    page.fill('#gemKey', 'AIzaTESTKEY1234567890')
    page.click('[data-act="saveGemini"]')
    page.wait_for_timeout(300)
    check('저장 후 연결됨 배지', '연결됨' in page.inner_text('.set-grid'))
    check('저장된 키 유지', page.input_value('#gemKey') == 'AIzaTESTKEY1234567890')
    stored = page.evaluate("Store.state.settings.gemini.key")
    check('Store에 키 저장', stored == 'AIzaTESTKEY1234567890', stored)
    shot(page, 'key-03-settings-connected.png')

    # --- 학습 관리: 키 연결 상태 ---
    go_parent_view(page, 'plearn')
    check('[연결됨] 학습 관리에 키 입력칸 없음', page.query_selector('#gemKey') is None)
    check('[연결됨] 연결됨 배지', '연결됨' in page.inner_text('#app'))
    for sel, nm in (('#aiSubject', '과목'), ('#aiUnit', '단원'), ('#aiCount', '문제 수'), ('#aiLevel', '난이도')):
        check('[연결됨] %s 선택 가능' % nm, page.is_visible(sel))
    check('[연결됨] AI 문제 생성 버튼', page.is_visible('[data-act="aiGenerate"]'))
    check('[연결됨] 안내 문구 사라짐', '설정에서 Gemini API 키를 먼저 입력해 주세요' not in page.inner_text('#app'))
    shot(page, 'key-04-plearn-connected.png')

    # 새로고침 후에도 유지 (localStorage)
    page.reload()
    page.wait_for_timeout(600)
    logged = page.evaluate("KP.session && KP.session.role")
    check('새로고침 후 부모 세션 유지', logged == 'parent', logged)
    if logged != 'parent':
        login_as(page, 'nayeong_family'); page.wait_for_timeout(300)
    go_parent_view(page, 'plearn')
    check('새로고침 후 연결됨 유지', page.is_visible('[data-act="aiGenerate"]') and page.query_selector('#gemKey') is None)

    # 실제 생성 흐름(네트워크 대신 스텁 응답): 키가 설정 화면에 있어도 학습 관리에서 생성됨
    page.evaluate("""() => {
      window.fetch = function () {
        return Promise.resolve({ ok: true, json: function () {
          return Promise.resolve({ candidates: [{ content: { parts: [{ text: '[{\"q\":\"1+1은?\",\"options\":[\"1\",\"2\",\"3\"],\"answer\":1,\"explain\":\"2\"}]' }] } }] });
        } });
      };
    }""")
    page.fill('#aiUnit', '설정이동 테스트단원')
    page.click('[data-act="aiGenerate"]')
    page.wait_for_timeout(700)
    added = page.evaluate("!!(Store.state.customQuestions.jihun && Store.state.customQuestions.jihun.math && Object.keys(Store.state.customQuestions.jihun.math).length)")
    check('[연결됨] AI 문제 생성 동작(문제 은행 추가)', added)
    check('[연결됨] 만든 단원이 화면에 표시', '설정이동 테스트단원' in page.inner_text('#app'))

    # 키 비우고 저장 → 다시 잠김
    go_parent_view(page, 'psettings')
    page.fill('#gemKey', '')
    page.click('[data-act="saveGemini"]')
    page.wait_for_timeout(300)
    check('키 비우면 미설정 배지', '미설정' in page.inner_text('.set-grid'))
    go_parent_view(page, 'plearn')
    check('키 비우면 생성 폼 숨김', page.query_selector('#aiSubject') is None)
    check('키 비우면 안내 버튼 복귀', page.is_visible('button.btn[data-act="go"][data-view="psettings"]'))
    shot(page, 'key-05-plearn-unset-again.png')

    check('가로 넘침 없음', overflow(page) <= 0, overflow(page))


def main():
    errors = list(run(flows, width=1440, height=950))
    print('\n--- 데스크톱 오류 %d건 ---' % len(errors))
    for e in errors[:20]:
        print(e)
    check('데스크톱 콘솔/페이지/HTTP 오류 0건', len(errors) == 0, errors[:5])

    print('\n=== 모바일 (390x844) ===')
    R2_start = len(R)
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
