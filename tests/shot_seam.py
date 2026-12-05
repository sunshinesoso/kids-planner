"""배경 이음매 확인 — 카드를 잠시 숨기고 풍경→잔디 타일 경계를 그대로 캡처"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import run, create_accounts, login_as

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'shots', 'v1.7.1')
os.makedirs(OUT, exist_ok=True)


def make(tag, w, h, mobile):
    def flows(page, base):
        create_accounts(page)
        login_as(page, 'jihun')
        page.wait_for_timeout(700)
        page.evaluate("""() => {
          document.querySelector('.khcards').style.visibility='hidden';
          document.querySelector('.stage').style.visibility='hidden';
          document.querySelector('.khground').style.display='none';
        }""")
        page.wait_for_timeout(200)
        page.screenshot(path=os.path.join(OUT, 'seam-%s.png' % tag), full_page=True)
        print(tag, page.evaluate("() => ({h: document.body.scrollHeight, w: innerWidth})"))
    errs = run(flows, width=w, height=h, mobile=mobile,
               user_agent=('Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Mobile Safari/537.36' if mobile else None))
    print(tag, 'ERRORS', len(errs))


make('pc', 1440, 950, False)
make('mb', 390, 844, True)
