import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import run

SHOTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'shots')
os.makedirs(SHOTS, exist_ok=True)

def shot(page, name, full=False):
    page.screenshot(path=os.path.join(SHOTS, name), full_page=full)

def flows(page, base):
    shot(page, '01-auth.png')
    page.fill('#signId', 'nayeong_family')
    page.fill('#signPw', '1234')
    page.fill('#signPw2', '1234')
    page.click('[data-act="doSignup"]')
    page.wait_for_timeout(300)
    shot(page, '02-pick.png', full=True)
    page.click('[data-act="pickChild"][data-id="jihun"]')
    page.wait_for_timeout(300)

    # 일정
    page.click('.snav-item[data-view="schedule"]'); page.wait_for_timeout(200)
    shot(page, '04-schedule.png', full=True)

    # 학습 탭
    page.click('.snav-item[data-view="learn"]'); page.wait_for_timeout(200)
    shot(page, '05-learn.png', full=True)
    page.click('[data-act="learnTab"][data-tab="vocab"]'); page.wait_for_timeout(200)
    shot(page, '06-vocab.png', full=True)
    page.click('[data-act="learnTab"][data-tab="hanja"]'); page.wait_for_timeout(200)
    shot(page, '07-hanja.png', full=True)

    # 상점
    page.click('.snav-item[data-view="shop"]'); page.wait_for_timeout(200)
    shot(page, '08-shop.png', full=True)

    # 캐릭터
    page.click('.snav-item[data-view="character"]'); page.wait_for_timeout(200)
    shot(page, '09-character.png', full=True)

    # 게임
    page.click('.snav-item[data-view="game"]'); page.wait_for_timeout(200)
    shot(page, '10-game.png', full=True)

    # 성장
    page.click('.snav-item[data-view="growth"]'); page.wait_for_timeout(200)
    shot(page, '11-growth.png', full=True)

    # 부모
    page.click('.topbar [data-act="pickParent"]') if page.is_visible('.topbar') else page.click('[data-act="pickParent"]')
    page.wait_for_timeout(300)
    shot(page, '12-pdash.png', full=True)

errs = run(flows)
print('ERRORS:', len(errs))
for e in errs[:30]: print(e)
