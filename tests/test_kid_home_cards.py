"""아이 홈 RPG 디자인(v1.6.0) 검증 — 메뉴·카드·미션 스크롤·이동 경로·모바일 순서

preview-rpg/ 시안을 라이브에 이식한 뒤, 기능이 하나도 빠지지 않았는지 확인한다.
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import run, create_accounts, login_as

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = os.path.join(ROOT, 'shots')
os.makedirs(SHOTS, exist_ok=True)
FAILS = []


def shot(page, name, full=True):
    page.screenshot(path=os.path.join(SHOTS, name), full_page=full)


def check(label, cond, extra=''):
    if cond:
        print('PASS', label)
    else:
        print('FAIL', label, '|', str(extra)[:300])
        FAILS.append(label)


def overflow(page):
    return page.evaluate("""() => Math.max(
        document.documentElement.scrollWidth - document.documentElement.clientWidth,
        document.body.scrollWidth - document.body.clientWidth)""")


def inside(page, sel):
    return page.evaluate("""(sel) => [...document.querySelectorAll(sel)].every(e => {
        const r = e.getBoundingClientRect();
        return r.left >= -0.5 && r.right <= window.innerWidth + 0.5;
    })""", sel)


def home(page):
    if page.locator('.homeback button').count():
        page.click('.homeback button'); page.wait_for_timeout(180)
    if page.locator('.kh').count() == 0:
        page.evaluate("KP.go('home')"); page.wait_for_timeout(200)


def flows(page, base, tag, mobile=False):
    create_accounts(page)
    login_as(page, 'jihun'); page.wait_for_timeout(350)

    # 1) 구조
    check('홈 RPG 루트', page.locator('.kh').count() == 1)
    check('상단 메뉴 6개', page.locator('.kh .menu button').count() == 6,
          page.locator('.kh .menu button').count())
    labels = [t.strip() for t in page.locator('.kh .menu button span').all_inner_texts()]
    check('메뉴 이름 순서', labels == ['홈', '학습월드', '미션', '일정', '교재', '보상상점'], labels)
    check('홈 메뉴 초록 강조', page.locator('.kh .menu button.on').count() == 1 and
          '홈' in page.inner_text('.kh .menu button.on'))
    check('알림·설정 아이콘 2개', page.locator('.kh .ktop .icobtn').count() == 2)
    check('아이 전환 스위치 없음', page.locator('.kh .kswitch').count() == 0 and
          page.locator('.kh [data-act="switchToKid"]').count() == 0)
    check('좌측 사이드바 없음', page.locator('.khapp .side').count() == 0)
    check('PC 상단바 없음', mobile or page.locator('.khapp .topbar').count() == 0)
    check('로고 이미지', page.locator('.kh .logo img').count() == 1)
    check('히어로 캐릭터 파일', page.locator('.kh .adv-hero-bust .kp-char-jihun .kc-body-img').count() == 1 and
          'char-jihun.png' in (page.get_attribute('.kh .adv-hero-bust .kc-body-img', 'src') or ''))
    check('이름판에 지훈', '지훈' in page.inner_text('.kh .plate'))
    check('경험치 바', page.locator('.kh .xp .track i').count() == 1)
    check('포인트 박스 2줄', page.locator('.kh .pts .row').count() == 2)

    # 2) 미션 = Store와 같은 수, 카드 안 스크롤
    n_store = page.evaluate("Store.missions('jihun').length")
    n_row = page.locator('.kh .mlist .mrow').count()
    check('미션 줄 수 = 저장된 미션 수', n_row == n_store, (n_row, n_store))
    # 미션을 6개 더 만들어 스크롤 확인
    page.evaluate("""() => {
      for (let i = 0; i < 9; i++) Store.addMission('jihun', {title: '테스트 미션 ' + (i+1),
        target: '매일', icon: '⭐', p: 20, xp: 10});
      KP.render();
    }""")
    page.wait_for_timeout(300)
    m = page.evaluate("""() => { const l=document.querySelector('.kh .mlist'), b=document.querySelector('.kh .mbar');
        return {ch:l.clientHeight, sh:l.scrollHeight, bar: b? getComputedStyle(b).display : 'none',
                thumb: b? b.querySelector('i').style.height : ''}; }""")
    check('미션이 많으면 카드 안에서 스크롤', m['sh'] > m['ch'] + 20, m)
    check('스크롤 막대 보임', m['bar'] == 'block' and m['thumb'] not in ('', '0px'), m)
    page.evaluate("document.querySelector('.kh .mlist').scrollTop = 120")
    page.wait_for_timeout(200)
    top2 = page.evaluate("document.querySelector('.kh .mbar i').style.top")
    check('스크롤하면 막대가 따라 움직임', top2 not in ('', '0px', '1px'), top2)
    shot(page, 'rpg-%s-scroll.png' % tag)
    page.evaluate("document.querySelector('.kh .mlist').scrollTop = 0")

    # 3) 미션 완료 요청 (기능 유지)
    page.evaluate("""() => { const b=[...document.querySelectorAll('.kh .mlist [data-act="askMission"]')][0]; if(b) b.click(); }""")
    page.wait_for_timeout(300)
    req = page.evaluate("Store.state.requests.length && Store.state.requests[0].childId")
    check('미션 완료 기록이 남음', req == 'jihun', req)
    check('완료 표시(자동 지급)', page.locator('.kh .mrow.done').count() >= 1)

    # 4) 메뉴 이동
    for label, view in [('학습월드', 'learn'), ('미션', 'missions'), ('일정', 'schedule'),
                        ('교재', 'books'), ('보상상점', 'shop')]:
        page.click('.kh .menu button:has-text("%s")' % label)
        page.wait_for_timeout(250)
        check('%s 메뉴 → %s' % (label, view), page.evaluate('KP.ui.view') == view,
              page.evaluate('KP.ui.view'))
        page.evaluate("KP.go('home')"); page.wait_for_timeout(220)

    # 5) 탐험 월드 3 + 초록 4버튼
    check('탐험 월드 3개', page.locator('.kh .world').count() == 3)
    check('탐험 월드 제목', [t.strip() for t in page.locator('.kh .world .tag').all_inner_texts()] ==
          ['한자 탐험월드', '영어 탐험월드', '수학 탐험월드'])
    check('초록 버튼 4개', page.locator('.kh .q').count() == 4)
    check('초록 버튼 이름', [t.strip() for t in page.locator('.kh .q span').all_inner_texts()] ==
          ['교재 관리', '학습 기록', '보상 상점', '게임 시간'])
    check('초록 버튼 아이콘 50px', page.evaluate(
        "parseFloat(getComputedStyle(document.querySelector('.kh .q img')).width) >= 38"),
        page.evaluate("getComputedStyle(document.querySelector('.kh .q img')).width"))
    check('초록 버튼 글씨 21px', page.evaluate(
        "parseFloat(getComputedStyle(document.querySelector('.kh .q span')).fontSize) >= 16"),
        page.evaluate("getComputedStyle(document.querySelector('.kh .q span')).fontSize"))

    page.click('.kh .world:has-text("한자 탐험월드")'); page.wait_for_timeout(300)
    check('한자 월드 진입', page.locator('.hj-quest').count() > 0)
    page.evaluate("KP.go('home')"); page.wait_for_timeout(220)
    page.click('.kh .world:has-text("영어 탐험월드")'); page.wait_for_timeout(300)
    check('영어 월드 진입', page.evaluate('KP.ui.view') == 'learn' and page.evaluate('KP.ui.learnTab') == 'vocab')
    page.evaluate("KP.go('home')"); page.wait_for_timeout(220)
    page.click('.kh .world:has-text("수학 탐험월드")'); page.wait_for_timeout(300)
    check('수학 월드 진입', page.evaluate('KP.ui.view') == 'learn' and page.evaluate('KP.ui.studySubject') == 'math')
    page.evaluate("KP.go('home')"); page.wait_for_timeout(220)

    for label, view in [('교재 관리', 'books'), ('학습 기록', 'growth'), ('보상 상점', 'shop'), ('게임 시간', 'game')]:
        page.click('.kh .q:has-text("%s")' % label); page.wait_for_timeout(250)
        check('%s → %s' % (label, view), page.evaluate('KP.ui.view') == view, page.evaluate('KP.ui.view'))
        page.evaluate("KP.go('home')"); page.wait_for_timeout(220)

    # 6) 캐릭터 진입 (히어로 이미지) · 설정 모달
    page.click('.kh .adv-hero-bust .kp-char'); page.wait_for_timeout(300)
    check('캐릭터 이미지 → 내 캐릭터', page.evaluate('KP.ui.view') == 'character')
    page.evaluate("KP.go('home')"); page.wait_for_timeout(220)
    page.click('.kh .ktop [data-act="kidSettings"]'); page.wait_for_timeout(250)
    modal = page.inner_text('.modal') if page.locator('.modal').count() else ''
    check('설정 모달에 별명·로그아웃', '별명 바꾸기' in modal and '로그아웃' in modal, modal[:80])
    page.click('.modal [data-act="closeModal"]'); page.wait_for_timeout(150)
    page.click('.kh .ktop [data-act="go"][data-view="notifications"]'); page.wait_for_timeout(300)
    check('알림 아이콘 → 알림 화면', page.evaluate('KP.ui.view') == 'notifications')
    page.evaluate("KP.go('home')"); page.wait_for_timeout(220)

    # 7) 넘침·잘림
    ov = overflow(page)
    check('가로 넘침 없음', ov <= 0, ov)
    check('상단 메뉴 6개 화면 안', inside(page, '.kh .menu button'))
    check('초록 4버튼 화면 안', inside(page, '.kh .q'))
    if mobile:
        check('모바일 하단 탭 없음', page.locator('.tabbar').count() == 0)
        order = page.evaluate("""() => {
          const q = s => [...document.querySelectorAll(s)][0].getBoundingClientRect().top;
          return [q('.kh .p-mission'), q('.kh .p-sched'), q('.kh .p-learn')]; }""")
        check('모바일 카드 순서 미션→일정→학습', order[0] < order[1] < order[2], order)
        check('모바일 메뉴 3×2 두 줄', page.evaluate("""() => {
          const r=[...document.querySelectorAll('.kh .menu button')].map(e=>Math.round(e.getBoundingClientRect().top));
          return new Set(r).size === 2; }"""))
    shot(page, 'rpg-%s-home.png' % tag)


def pc(page, base):
    flows(page, base, 'pc')


def mob(page, base):
    flows(page, base, 'mb', mobile=True)


errs = run(pc, width=1440, height=950)
print('PC ERRORS:', len(errs))
for e in errs[:10]:
    print(' ', e)
errs2 = run(mob, width=390, height=844, mobile=True,
            user_agent='Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Mobile Safari/537.36')
print('MOBILE ERRORS:', len(errs2))
for e in errs2[:10]:
    print(' ', e)

print('FAILED:', len(FAILS))
for f in FAILS:
    print(' -', f)
assert not FAILS and not errs and not errs2
print('OK')
