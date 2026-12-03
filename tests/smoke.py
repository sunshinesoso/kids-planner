import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import run, create_accounts, login_as

SHOTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'shots')
os.makedirs(SHOTS, exist_ok=True)

def flows(page, base):
    page.screenshot(path=os.path.join(SHOTS, '01-auth.png'))
    # 계정 3개 만들기 → 첫째 로그인
    create_accounts(page)
    page.screenshot(path=os.path.join(SHOTS, '02-login.png'))
    login_as(page, 'jihun')
    page.wait_for_timeout(300)
    page.screenshot(path=os.path.join(SHOTS, '03-home.png'), full_page=True)
    print(page.inner_text('.page')[:600])

errs = run(flows)
print('ERRORS:', len(errs))
for e in errs[:20]: print(e)
