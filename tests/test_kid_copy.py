"""아이 화면 문구 검증 — 부모 관리화면 안내 멘트 제거

- 아이 화면 어디에도 '부모님이 고쳐 주세요 / 부모님이 일정 관리에서 / 부모님이 입력해요 / 관리화면' 문구가 없어야 함
- 오늘의 일정(학기 중/방학)·내 교재의 새 안내 문구가 보여야 함
- 승인 안내(부모님 승인·완료 버튼)는 남아 있어야 함
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import run, create_accounts, login_as, to_account

SHOTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'shots')
os.makedirs(SHOTS, exist_ok=True)

FAILS = []
BANNED = ['부모님이 고쳐', '일정 관리에서', '부모님이 입력', '관리화면', '관리 화면에서']
VIEWS = ['home', 'schedule', 'missions', 'learn', 'shop', 'character', 'game', 'growth', 'books']


def check(label, cond, extra=''):
    if cond:
        print('PASS', label)
    else:
        print('FAIL', label, '|', str(extra)[:400])
        FAILS.append(label)


def shot(page, name, full=True):
    page.screenshot(path=os.path.join(SHOTS, name), full_page=full)


def go(page, view):
    sel = f'[data-view="{view}"]:visible'
    if page.locator(sel).count():
        page.click(sel)
    elif view == 'home' and page.locator('.homeback button').count():
        page.click('.homeback button')   # 홈에서는 사이드 메뉴 대신 ← 홈으로
    page.wait_for_timeout(220)
    return page.inner_text('.page')


def banned_in(text):
    return [b for b in BANNED if b in text]


def scan_all(page, who):
    hits = {}
    for v in VIEWS:
        body = go(page, v)
        bad = banned_in(body)
        if bad:
            hits[v] = bad
    check(f'{who}: 9개 화면에 관리화면 안내 문구 없음', not hits, hits)


def flows(page, base):
    create_accounts(page)
    login_as(page, 'jihun')
    page.wait_for_timeout(450)

    # 홈
    home = page.inner_text('.page')
    check('아이 홈에 관리화면 문구 없음', not banned_in(home), banned_in(home))

    # 오늘의 일정 — 학기 중(기본)
    body = go(page, 'schedule')
    check('학기 중 일정: 관리화면 문구 없음', not banned_in(body), banned_in(body))
    check('학기 중 일정: 안내 줄(tl-note) 없음', page.query_selector('.tl-note') is None,
          page.query_selector('.tl-note') and page.inner_text('.tl-note'))
    check('학기 중 일정: 아이 눈높이 설명', '학교 시간표와 방과후·학원 시간이에요' in body, body[:300])
    shot(page, 'kc-01-kid-schedule-semester.png')

    # 방학 루틴
    page.click('[data-act="schedMode"][data-mode="vacation"]')
    page.wait_for_timeout(250)
    body = page.inner_text('.page')
    check('방학 루틴: 관리화면 문구 없음', not banned_in(body), banned_in(body))
    check('방학 루틴: 새 설명 문구', '방학 동안의 하루 루틴이에요. 오늘도 하나씩 해 봐요!' in body, body[:300])
    note = page.inner_text('.tl-note') if page.query_selector('.tl-note') else ''
    check('방학 루틴: 완료 버튼 안내는 유지', '완료' in note and '포인트' in note and '완료 요청' not in note, note)
    shot(page, 'kc-02-kid-schedule-vacation.png')
    page.click('[data-act="schedMode"][data-mode="semester"]')
    page.wait_for_timeout(200)

    # 내 교재
    body = go(page, 'books')
    check('내 교재: 관리화면 문구 없음', not banned_in(body), banned_in(body))
    check('내 교재: 새 설명 문구', '내가 풀고 있는 교재와 진행률을 한눈에 확인해요.' in body, body[:300])
    shot(page, 'kc-03-kid-books.png')

    # 승인 안내는 남아 있는지 (데일리 미션)
    body = go(page, 'missions')
    check('데일리 미션: 승인 안내 유지', '부모님' in body and '완료' in body, body[:400])

    # 전체 아이 화면 스캔
    scan_all(page, '지훈')

    # 둘째 화면도 확인
    to_account(page, 'daon')
    page.wait_for_timeout(400)
    scan_all(page, '다온')
    body = go(page, 'books')
    check('다온 내 교재: 새 설명 문구', '내가 풀고 있는 교재와 진행률을 한눈에 확인해요.' in body, body[:300])


if __name__ == '__main__':
    run(flows, width=1440, height=950)
    print('FAILED CHECKS:', len(FAILS))
    sys.exit(1 if FAILS else 0)
