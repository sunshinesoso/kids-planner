import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import run

SHOTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'shots')
os.makedirs(SHOTS, exist_ok=True)

def flows(page, base):
    page.screenshot(path=os.path.join(SHOTS, '01-auth.png'))
    # 가족 계정 만들기
    page.fill('#signId', 'nayeong_family')
    page.fill('#signPw', '1234')
    page.fill('#signPw2', '1234')
    page.click('[data-act="doSignup"]')
    page.wait_for_timeout(400)
    page.screenshot(path=os.path.join(SHOTS, '02-pick.png'))
    # 첫째 입장
    page.click('[data-act="pickChild"][data-id="jihun"]')
    page.wait_for_timeout(400)
    page.screenshot(path=os.path.join(SHOTS, '03-home.png'), full_page=True)
    print(page.inner_text('.page')[:600])

errs = run(flows)
print('ERRORS:', len(errs))
for e in errs[:20]: print(e)
