"""배경·하단탭 변경 확인용 스크린샷 — PC 1440 · 태블릿 1023 · 모바일 390"""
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
        page.wait_for_timeout(900)
        page.screenshot(path=os.path.join(OUT, 'bg-%s-top.png' % tag))
        page.screenshot(path=os.path.join(OUT, 'bg-%s-full.png' % tag), full_page=True)
        page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        page.wait_for_timeout(500)
        page.screenshot(path=os.path.join(OUT, 'bg-%s-bottom.png' % tag))
        info = page.evaluate("""() => {
            const kh = document.querySelector('.kh');
            const st = kh.getBoundingClientRect();
            return {pageH: document.body.scrollHeight, khH: st.height,
                    tabbar: document.querySelectorAll('.tabbar').length,
                    bg: getComputedStyle(kh).backgroundImage.slice(0, 120)};
        }""")
        print('==', tag, info)
    errs = run(flows, width=w, height=h, mobile=mobile,
               user_agent=('Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Mobile Safari/537.36' if mobile else None))
    print(tag, 'ERRORS:', len(errs), errs[:5])


make('pc1440', 1440, 950, False)
make('tab1023', 1023, 900, False)
make('mb390', 390, 844, True)
