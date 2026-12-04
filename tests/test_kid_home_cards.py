"""아이 홈 전체 카드화 + 학습 놀이터 한자→한자 탐험 월드 (v1.4.8) 검증"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import run, create_accounts, login_as

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = os.path.join(ROOT, 'shots')
os.makedirs(SHOTS, exist_ok=True)

LABELS = ['오늘의 학습', '영어 탐험 월드', '한자 탐험 월드', '포인트 상점',
          '내 캐릭터', '게임시간', '나의 성장', '내 교재']
VIEWS = ['learn', 'shop', 'character', 'game', 'growth', 'books']


def shot(page, name, full=True):
    page.screenshot(path=os.path.join(SHOTS, name), full_page=full)


def overflow(page):
    return page.evaluate("""() => Math.max(
        document.documentElement.scrollWidth - document.documentElement.clientWidth,
        document.body.scrollWidth - document.body.clientWidth)""")


def home(page):
    if page.locator('.homeback button').count():
        page.click('.homeback button')
        page.wait_for_timeout(180)
    assert page.locator('.kcard').count() == 8, '홈 메뉴 카드가 8개가 아님: %d' % page.locator('.kcard').count()


def flows(page, base, tag, mobile=False):
    create_accounts(page)
    login_as(page, 'jihun')
    page.wait_for_timeout(300)

    # 1) 홈: 카드 8개 · 사이드 메뉴 숨김
    assert page.locator('.kcard').count() == 8, '카드 8개 아님: %d' % page.locator('.kcard').count()
    labels = [t.strip() for t in page.locator('.kcard b').all_inner_texts()]
    assert labels == LABELS, '카드 이름이 다름: %s' % labels
    assert page.locator('.snav').count() == 0, '홈에 사이드 메뉴(.snav)가 남아 있음'
    side_need = ['.side-brand', '.kidswitch', '.side-foot [data-act="logout"]']
    for sel in side_need:
        if mobile:
            assert not page.locator(sel).is_visible(), '%s 가 모바일에서 보임' % sel
        else:
            assert page.locator(sel).is_visible(), '%s 가 PC 홈 사이드에 없음' % sel
    if not mobile:
        assert 'v1.5.0' in page.inner_text('.side-foot'), '사이드 버전 표기가 v1.5.0가 아님'
        assert page.locator('.side-hint').count() == 0, '사이드 안내가 남아 있음'
        assert page.locator('.sched-row').count() > 0, '오늘의 일정 패널에 일정 줄이 없음'
    assert '학습지 · 오답노트' in page.inner_text('.kmenu'), '오늘의 학습 카드 설명이 다름'
    assert '영어 탐험 월드' in page.inner_text('.kmenu'), '영어 탐험 월드 카드가 없음'
    ov = overflow(page)
    assert ov <= 0, '홈 가로 넘침 %dpx' % ov
    shot(page, 'kidhome-%s.png' % tag)

    # 2) 카드 클릭 → 화면 이동 + ← 홈으로
    for view in VIEWS:
        page.click('.kcard[data-view="%s"]' % view)
        page.wait_for_timeout(180)
        assert page.locator('.homeback button').count() == 1, '%s 화면에 홈으로 버튼 없음' % view
        assert page.locator('.homeback button').is_visible(), '%s 홈으로 버튼 안 보임' % view
        assert page.locator('.kcard').count() == 0, '%s 화면에 홈 카드가 남음' % view
        if not mobile:
            assert page.locator('.snav').count() == 1, '%s 하위 화면에 사이드 메뉴가 없음' % view
        ov = overflow(page)
        assert ov <= 0, '%s 화면 가로 넘침 %dpx' % (view, ov)
        if view in ('schedule', 'game', 'books'):
            shot(page, 'kidhome-%s-%s.png' % (tag, view))
        page.click('.homeback button')
        page.wait_for_timeout(180)
        assert page.locator('.kcard').count() == 8, '%s → 홈으로 돌아오지 못함' % view

    # 3) 한자 탐험 월드 카드
    page.click('.kcard[data-view="hanja"]')
    page.wait_for_timeout(250)
    assert page.locator('.hj-quest').count() > 0, '한자 탐험 월드 홈이 열리지 않음'
    assert '한자 탐험' in page.inner_text('.h1'), '한자 탐험 제목 없음'
    if mobile:
        assert page.locator('.tabbar [data-view="home"]').is_visible(), '모바일 한자 탐험 월드에 홈 탭 없음'
    else:
        assert page.locator('.hjw-exit').count() == 1, '한자 탐험 월드 헤더에 홈 버튼 없음'
        assert page.locator('.hjw-exit').is_visible(), '한자 탐험 월드 헤더 홈 버튼 안 보임'
    ov = overflow(page)
    assert ov <= 0, '한자 탐험 화면 가로 넘침 %dpx' % ov
    shot(page, 'kidhome-%s-hanja.png' % tag)
    if mobile:
        page.click('.tabbar [data-view="home"]')
    else:
        page.click('.hjw-exit')
    page.wait_for_timeout(180)

    # 4) 오늘의 학습 → 🈶 한자 탐험 탭 → 한자 탐험 월드
    page.click('.kcard[data-view="learn"]')
    page.wait_for_timeout(200)
    tabs = page.locator('.seg [data-act="goHj"]')
    assert tabs.count() == 1, '학습 놀이터에 한자 탐험 탭이 없음'
    assert '한자 탐험' in tabs.inner_text(), '한자 탐험 탭 글자가 다름'
    shot(page, 'kidhome-%s-learn.png' % tag)
    tabs.click()
    page.wait_for_timeout(250)
    assert page.locator('.hj-quest').count() > 0, '한자 탭이 한자 탐험 월드로 이어지지 않음'
    assert '한자 탐험' in page.inner_text('.h1')
    assert page.locator('.seg [data-act="learnTab"][data-tab="hanja"]').count() == 0, '구형 한자 탭이 남음'
    ov = overflow(page)
    assert ov <= 0, '학습→한자 화면 가로 넘침 %dpx' % ov
    shot(page, 'kidhome-%s-learn-hanja.png' % tag)

    # 5) 학습 탭 나머지도 정상
    if mobile:
        page.click('.tabbar [data-view="home"]')
    else:
        page.click('.hjw-exit')
    page.wait_for_timeout(180)
    page.click('.kcard[data-view="learn"]')
    page.wait_for_timeout(150)
    page.click('.seg [data-act="learnTab"][data-tab="vocab"]')
    page.wait_for_timeout(150)
    assert page.locator('.vocab-list').count() == 1, '영단어 탭 그리기 실패'
    page.click('.seg [data-act="learnTab"][data-tab="wrong"]')
    page.wait_for_timeout(150)
    assert '오답노트' in page.inner_text('.page')


def pc(page, base):
    flows(page, base, 'pc', mobile=False)


def mob(page, base):
    flows(page, base, 'm', mobile=True)


errs_pc = run(pc, width=1440, height=950)
print('PC ERRORS:', len(errs_pc))
for e in errs_pc[:20]:
    print(e)

errs_m = run(mob, width=390, height=844, mobile=True,
             user_agent='Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Mobile Safari/537.36')
print('MOBILE ERRORS:', len(errs_m))
for e in errs_m[:20]:
    print(e)

bad = [e for e in errs_pc + errs_m if 'favicon' not in e]
print('TOTAL ISSUES:', len(bad))
assert not bad, bad[:10]
print('OK')
