"""아이콘 전후 비교용 스크린샷 — 토스트가 사라진 뒤 학습 현황 카드와 상단 아이콘만 캡처"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import run, create_accounts, login_as

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'shots', 'v1.7.1')
os.makedirs(OUT, exist_ok=True)


def flows(page, base):
    create_accounts(page)
    login_as(page, 'jihun')
    page.wait_for_timeout(4200)          # 계정 생성 토스트가 사라질 때까지
    page.locator('.kh .ktop').screenshot(path=os.path.join(OUT, 'icon-top-icons.png'))
    page.locator('.kh .p-learn').screenshot(path=os.path.join(OUT, 'icon-learn-panel.png'))
    page.evaluate("document.querySelector('.kh .p-learn').scrollIntoView({block:'center'})")
    page.wait_for_timeout(600)
    page.screenshot(path=os.path.join(OUT, 'icon-learn-scrolled.png'))
    # 알림 배지와 종이 겹치지 않는지: 미션 요청을 만들어 unread 배지 표시
    page.evaluate("KP.go('home')")
    page.wait_for_timeout(400)
    page.click('[data-act="askMission"][data-id="read"]')
    page.wait_for_timeout(4200)
    page.locator('.kh .ktop').screenshot(path=os.path.join(OUT, 'icon-top-icons-unread.png'))


errs = run(flows, width=390, height=844, mobile=True,
           user_agent='Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Mobile Safari/537.36')
print('ERRORS:', len(errs), errs[:5])
