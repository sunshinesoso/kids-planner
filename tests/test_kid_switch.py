"""부모 화면에서 둘째 다온 화면으로 들어가는 모든 경로 검증 (데스크톱 + 모바일)

경로: ① 사이드바 '둘째 다온 화면' ② 대시보드 '둘째 화면 보기' ③ 상단 '아이 화면' 선택창
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import run, create_accounts, login_as, to_account

SHOTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'shots')
os.makedirs(SHOTS, exist_ok=True)
FAILS = []

def shot(page, name, full=False):
    page.screenshot(path=os.path.join(SHOTS, name), full_page=full)

def check(label, cond, extra=''):
    if cond:
        print('PASS', label)
    else:
        print('FAIL', label, '|', str(extra)[:300])
        FAILS.append(label)

def state_ids(page):
    return page.evaluate("""() => ({
        kp: window.KP.ui.childId,
        st: window.Store.state.ui.childId,
        sess: window.KP.session.childId,
        role: window.KP.session.role,
        hud: (document.querySelector('.kh .plate .nm') || {}).textContent || '',
        top: (document.querySelector('.topbar .tb-t') || document.querySelector('.kh .plate .nm') || {}).textContent || ''
    })""")

def assert_daon(page, where):
    ids = state_ids(page)
    check(where + ' → childId=daon', ids['kp'] == 'daon' and ids['st'] == 'daon', ids)
    check(where + ' → 화면 머리글에 다온', '다온' in ids['hud'] and '지훈' not in ids['hud'], ids['hud'])
    return ids

def desktop(page, base):
    create_accounts(page)
    login_as(page, 'nayeong_family'); page.wait_for_timeout(400)

    # ① 사이드바
    page.click('.ks-btn.parent-btn[data-id="daon"]'); page.wait_for_timeout(350)
    assert_daon(page, '사이드바 다온')
    shot(page, 'sw-01-sidebar-daon.png', full=True)

    # 다온 화면 머리글·일정 확인 (오늘은 금요일 → 바둑 방과후)
    page.click('[data-view="schedule"]:visible'); page.wait_for_timeout(300)
    page.click('[data-act="schedDow"][data-dow="5"]'); page.wait_for_timeout(250)
    rows = page.eval_on_selector_all('.timeline .tl-row', "els => els.map(e => e.textContent)")
    check('다온 금요일 시간표(바둑·돌봄)', any('바둑' in r for r in rows) and any('돌봄' in r for r in rows), rows[:3])
    shot(page, 'sw-02-daon-schedule.png', full=True)

    # 다온 미션 완료 요청 → 요청이 daon으로 들어가는지
    page.click('[data-view="missions"]:visible'); page.wait_for_timeout(250)
    btn = page.query_selector('[data-act="askMission"]')
    if btn:
        btn.click(); page.wait_for_timeout(300)
        who = page.evaluate('window.Store.state.requests[0] && window.Store.state.requests[0].childId')
        check('미션 완료 요청이 다온 것으로 기록', who == 'daon', who)

    # ② 대시보드 '둘째 화면 보기'
    page.click('[data-act="backToParent"]:visible'); page.wait_for_timeout(300)
    check('부모 화면 복귀', '부모' in page.inner_text('.topbar') or page.query_selector('[data-view="pdash"]:visible') is not None, '')
    page.click('[data-act="parentToKid"][data-id="daon"]'); page.wait_for_timeout(350)
    assert_daon(page, '대시보드 다온 버튼')
    page.click('[data-act="backToParent"]:visible'); page.wait_for_timeout(250)

    # ③ 아이 선택창 (데스크톱은 상단바가 숨겨져 있어 같은 함수로 열고, 모달 버튼은 실제 클릭)
    page.evaluate('window.KP.pickKidScreen()'); page.wait_for_timeout(300)
    shot(page, 'sw-03-pick-modal.png', full=True)
    page.click('.modal [data-act="parentToKid"][data-id="daon"]'); page.wait_for_timeout(350)
    assert_daon(page, "상단 '아이 화면' 다온")
    shot(page, 'sw-04-topbar-daon.png', full=True)

    # 지훈 → 다온 연속 전환 (아이 홈에는 전환 스위치가 없으므로 설정 → 다른 아이 화면 보기)
    def switch_via_settings(cid):
        page.click('.kh [data-act="kidSettings"]'); page.wait_for_timeout(250)
        page.click('.modal [data-act="pickKidScreen"]'); page.wait_for_timeout(250)
        page.click('.modal [data-act="parentToKid"][data-id="%s"]' % cid); page.wait_for_timeout(350)
    switch_via_settings('jihun')
    ids = state_ids(page)
    check('지훈으로 전환', ids['kp'] == 'jihun' and ids['st'] == 'jihun' and '지훈' in ids['hud'], ids)
    switch_via_settings('daon')
    assert_daon(page, '지훈→다온 재전환')

    # 새로고침해도 부모 대시보드로 돌아오고 아이 선택이 어긋나지 않는지
    page.reload(wait_until='load'); page.wait_for_timeout(600)
    ids = state_ids(page)
    check('새로고침 후 부모 세션 유지', ids['role'] == 'parent', ids)

def mobile(page, base):
    create_accounts(page)
    login_as(page, 'nayeong_family'); page.wait_for_timeout(450)

    # 모바일 상단 '아이 화면'
    page.click('[data-act="pickKidScreen"]'); page.wait_for_timeout(300)
    shot(page, 'sw-m1-pick.png', full=True)
    page.click('.modal [data-act="parentToKid"][data-id="daon"]'); page.wait_for_timeout(400)
    ids = state_ids(page)
    check('모바일 상단 선택창 → 다온', ids['kp'] == 'daon' and ids['st'] == 'daon' and '다온' in ids['top'], ids)
    shot(page, 'sw-m2-daon-home.png', full=True)

    page.click('.tabbar button[data-view="schedule"]'); page.wait_for_timeout(300)
    page.click('[data-act="schedDow"][data-dow="1"]'); page.wait_for_timeout(250)
    rows = page.eval_on_selector_all('.timeline .tl-row', "els => els.map(e => e.textContent)")
    check('모바일 다온 월요일(미술학원 14:00)', any('미술학원' in r and '14:00' in r for r in rows), rows[:3])
    over = page.evaluate('document.documentElement.scrollWidth - document.documentElement.clientWidth')
    check('모바일 다온 일정 가로 넘침 없음', over <= 1, over)
    shot(page, 'sw-m3-daon-schedule.png', full=True)

    # 부모 화면으로 돌아가 다시 다온
    page.click('[data-act="backToParent"]:visible'); page.wait_for_timeout(300)
    page.click('[data-act="pickKidScreen"]'); page.wait_for_timeout(250)
    page.click('.modal [data-act="parentToKid"][data-id="daon"]'); page.wait_for_timeout(350)
    ids = state_ids(page)
    check('모바일 재진입도 다온', ids['kp'] == 'daon' and ids['st'] == 'daon', ids)

errs = run(desktop)
print('DESKTOP ERRORS:', len(errs))
for e in errs[:10]:
    print(' ', e)

UA = 'Mozilla/5.0 (Linux; Android 14; SM-S911N) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Mobile Safari/537.36'
errs2 = run(mobile, width=390, height=844, mobile=True, user_agent=UA)
print('MOBILE ERRORS:', len(errs2))
for e in errs2[:10]:
    print(' ', e)

print('FAILED CHECKS:', len(FAILS))
for f in FAILS:
    print(' -', f)
sys.exit(1 if FAILS or errs or errs2 else 0)
