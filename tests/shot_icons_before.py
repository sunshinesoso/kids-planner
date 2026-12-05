"""아이 홈 390px — 종·설정 아이콘과 학습 현황 아이콘 확인용 스크린샷"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import run, create_accounts, login_as

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = os.path.join(ROOT, 'shots')
os.makedirs(SHOTS, exist_ok=True)


def flows(page, base):
    create_accounts(page)
    login_as(page, 'jihun'); page.wait_for_timeout(500)
    page.screenshot(path=os.path.join(SHOTS, 'icons-top.png'))
    el = page.locator('.kh .ktop')
    if el.count():
        el.screenshot(path=os.path.join(SHOTS, 'icons-ktop.png'))
    ll = page.locator('.kh .p-learn')
    if ll.count():
        ll.screenshot(path=os.path.join(SHOTS, 'icons-learn.png'))


errs = run(flows, width=390, height=844, mobile=True,
           user_agent='Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Mobile Safari/537.36')
print('ERRORS:', len(errs))
for e in errs[:20]:
    print(e)
