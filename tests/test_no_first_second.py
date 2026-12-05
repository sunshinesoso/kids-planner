"""아이 화면 전체에서 '첫째'·'둘째' 호칭이 사라지고 이름(별명)만 나오는지 전수 검증

검사 대상(지훈·다온 각각, 데스크톱 + 모바일):
  아이 홈(배너·사이드 '내 계정'·상단바) / 일정 / 미션 / 학습(4탭·퀴즈) /
  한자 탐험 월드(8탭) / 상점 / 캐릭터 / 게임 / 성장 / 교재 / 별명 바꾸기 창
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import run, create_accounts, login_as, logout

SHOTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'shots')
os.makedirs(SHOTS, exist_ok=True)
FAILS = []

BANNED = ('첫째', '둘째')
KID_VIEWS = ['home', 'schedule', 'missions', 'learn', 'hanja', 'shop', 'character', 'game', 'growth', 'books']
HJ_TABS = ['home', 'level', 'today', 'write', 'quiz', 'review', 'dex', 'exam', 'char']
LEARN_TABS = ['sheet', 'vocab', 'wrong', 'study']


def check(label, cond, extra=''):
    if cond:
        print('PASS', label)
    else:
        print('FAIL', label, '|', str(extra)[:300])
        FAILS.append(label)


def body_text(page):
    return page.evaluate("() => document.body.innerText")


def no_banned(page, where):
    txt = body_text(page)
    hits = [b for b in BANNED if b in txt]
    if hits:
        # 어떤 문장에 들어 있는지 뽑아 두면 원인 찾기 쉬움
        lines = [ln.strip() for ln in txt.split('\n') if any(b in ln for b in BANNED)]
        check(where + ' — 첫째/둘째 없음', False, lines[:4])
    else:
        check(where + ' — 첫째/둘째 없음', True)
    return txt


def header_ids(page):
    return page.evaluate("""() => ({
        top: (document.querySelector('.topbar .tb-t') || {}).textContent || '',
        brand: (document.querySelector('.side-brand .sb-s') || {}).textContent || '',
        acct: (document.querySelector('.ks-acct b') || {}).textContent || '',
        hero: (document.querySelector('.kh .plate .nm') || {}).textContent || ''
    })""")


def walk_kid(page, kid_id, kid_name, where):
    """한 아이 화면의 모든 화면을 돌며 첫째/둘째 미노출 확인"""
    ids = header_ids(page)
    check(f'{where} 홈 이름판 이름만', ids['hero'].strip().startswith(kid_name), repr(ids['hero']))
    no_banned(page, where + ' 홈')
    page.screenshot(path=os.path.join(SHOTS, f'nfs-{kid_id}-{where}-home.png'), full_page=True)

    # 하위 화면 (아이 홈은 사이드바가 없으므로 일정 화면에서 상단바·사이드를 확인)
    page.evaluate("window.KP.go('schedule')")
    page.wait_for_timeout(320)
    ids2 = header_ids(page)
    check(f'{where} 상단바 이름만', ids2['top'].strip().startswith(kid_name) and '미리보기' not in ids2['top'], ids2['top'])
    check(f'{where} 사이드 계정 이름만', ids2['acct'].strip() == kid_name, repr(ids2['acct']))
    check(f'{where} 사이드 브랜드 부제', ids2['brand'].strip() == kid_name + ' 계정', repr(ids2['brand']))
    page.evaluate("window.KP.go('home')")
    page.wait_for_timeout(250)

    for v in KID_VIEWS[1:]:
        page.evaluate(f"window.KP.go('{v}')")
        page.wait_for_timeout(320)
        no_banned(page, f'{where} {v}')
        if v in ('schedule', 'missions', 'learn', 'shop', 'character', 'growth', 'books'):
            page.screenshot(path=os.path.join(SHOTS, f'nfs-{kid_id}-{where}-{v}.png'), full_page=True)

    # 한자 탐험 월드 탭 8개
    for t in HJ_TABS:
        page.evaluate(f"window.KP.goHj('{t}')")
        page.wait_for_timeout(320)
        no_banned(page, f'{where} 한자:{t}')
    page.screenshot(path=os.path.join(SHOTS, f'nfs-{kid_id}-{where}-hanja.png'), full_page=True)

    # 학습 놀이터 탭 4개
    for t in LEARN_TABS:
        page.evaluate(f"window.KP.go('learn'); window.KP.ui.learnTab = '{t}'; window.KP.render();")
        page.wait_for_timeout(300)
        no_banned(page, f'{where} 학습:{t}')

    # 학습 퀴즈 한 판
    page.evaluate("window.KP.go('learn'); window.KP.startQuiz('vocab');")
    page.wait_for_timeout(450)
    no_banned(page, f'{where} 학습 퀴즈')

    # 별명 바꾸기 창 (아이가 직접 여는 창 — 첫째/둘째 없이 '별명'만)
    page.evaluate(f"window.KP.go('home')")
    page.wait_for_timeout(250)
    page.evaluate(f"window.KP.openNameEdit('{kid_id}')")
    page.wait_for_timeout(300)
    txt = no_banned(page, f'{where} 별명 바꾸기 창')
    check(f'{where} 별명 창 제목', '별명 바꾸기' in txt, txt[:200])
    page.screenshot(path=os.path.join(SHOTS, f'nfs-{kid_id}-{where}-rename.png'), full_page=True)
    page.evaluate("window.KP.ui.closeModal()")
    page.wait_for_timeout(200)


def make_flows(suffix, kid_id, kid_name):
    def flows(page, base):
        create_accounts(page)
        login_as(page, kid_id)
        page.wait_for_timeout(500)
        walk_kid(page, kid_id, kid_name, suffix)
        # 로그인 화면(아이가 매번 보는 화면)에도 첫째/둘째가 없어야 함
        logout(page)
        page.wait_for_timeout(400)
        txt = no_banned(page, suffix + ' 로그인 화면')
        check(suffix + ' 로그인 안내 문구', '계정이 따로 있어요' in txt, txt[:200])
        page.screenshot(path=os.path.join(SHOTS, f'nfs-{kid_id}-{suffix}-login.png'))
    return flows


UA = 'Mozilla/5.0 (Linux; Android 14; SM-S911N) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Mobile Safari/537.36'
all_errs = []
for kid_id, kid_name in (('jihun', '지훈'), ('daon', '다온')):
    errs = run(make_flows('PC', kid_id, kid_name))
    print(f'DESKTOP {kid_id} ERRORS:', len(errs))
    for e in errs[:8]:
        print('  ', e)
    all_errs += errs
    errs2 = run(make_flows('MO', kid_id, kid_name), width=390, height=844, mobile=True, user_agent=UA)
    print(f'MOBILE {kid_id} ERRORS:', len(errs2))
    for e in errs2[:8]:
        print('  ', e)
    all_errs += errs2

print('FAILED CHECKS:', len(FAILS))
for f in FAILS:
    print(' -', f)
sys.exit(1 if FAILS or all_errs else 0)
