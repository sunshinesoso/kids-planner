"""개발용: 아이 화면 9개를 PC·폰으로 캡처 (로컬 서버 + 가짜 Firebase)"""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'tests'))
from harness import serve, install_fake_firebase, create_accounts, login_as
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = os.path.join(ROOT, 'shots')
NAME = sys.argv[1] if len(sys.argv) > 1 else 'rpg'
VIEWS = ['home', 'schedule', 'missions', 'learn', 'shop', 'character', 'game', 'growth', 'books']
ONLY = sys.argv[2].split(',') if len(sys.argv) > 2 else VIEWS


def shoot(browser, width, height, mobile, suffix):
    ctx = browser.new_context(viewport={'width': width, 'height': height},
                              is_mobile=mobile, has_touch=mobile)
    page = ctx.new_page()
    errs = []
    page.on('console', lambda m: errs.append('[console] ' + m.text) if m.type == 'error' else None)
    page.on('pageerror', lambda e: errs.append('[pageerror] ' + str(e)))
    install_fake_firebase(page)
    page.goto(f'http://127.0.0.1:{PORT}/index.html', wait_until='load')
    create_accounts(page)
    login_as(page, 'jihun')
    page.wait_for_timeout(700)
    out = []
    for v in ONLY:
        page.evaluate("v => KP.go(v)", v)
        page.wait_for_timeout(350)
        path = os.path.join(SHOTS, f'{NAME}-{suffix}-{v}.png')
        page.screenshot(path=path, full_page=True)
        # 가로 넘침 검사
        over = page.evaluate("""() => {
          const d = document.documentElement;
          const bad = [];
          document.querySelectorAll('.page *').forEach(el => {
            const r = el.getBoundingClientRect();
            if (r.right > window.innerWidth + 1 && r.width > 1) bad.push(el.className || el.tagName);
          });
          return {sw: d.scrollWidth, iw: window.innerWidth, bad: bad.slice(0, 5)};
        }""")
        out.append((v, over))
    ctx.close()
    return out, errs


with sync_playwright() as p:
    srv, PORT = serve()
    b = p.chromium.launch(args=['--no-sandbox'])
    r1, e1 = shoot(b, 1440, 950, False, 'pc')
    r2, e2 = shoot(b, 390, 844, True, 'm')
    b.close()
    srv.shutdown()

for tag, rows in (('PC', r1), ('M', r2)):
    for v, o in rows:
        flag = 'OVERFLOW' if o['sw'] > o['iw'] + 1 or o['bad'] else 'ok'
        print(tag, v, flag, o['sw'], o['iw'], o['bad'])
print('errors', len(e1), len(e2))
for e in (e1 + e2)[:10]:
    print(' ', e)
