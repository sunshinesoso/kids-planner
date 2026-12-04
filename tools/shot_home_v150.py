"""v1.5.0 아이 홈(8카드 + 하루 일정) 로컬 캡처 — 가짜 Firebase, 실제 기록 안 건드림"""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tests'))
from harness import serve, install_fake_firebase, create_accounts, login_as
from playwright.sync_api import sync_playwright

SHOTS = os.path.join(ROOT, 'shots')
os.makedirs(SHOTS, exist_ok=True)
MOBILE_UA = ('Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 '
             '(KHTML, like Gecko) Chrome/120 Mobile Safari/537.36')


def clean(page):
    page.evaluate("() => { var t = document.getElementById('toasts'); if (t) t.remove(); }")
    page.wait_for_timeout(120)


srv, port = serve()
base = 'http://127.0.0.1:%d/index.html' % port
errs = []
with sync_playwright() as p:
    b = p.chromium.launch(args=['--no-sandbox'])

    ctx = b.new_context(viewport={'width': 1440, 'height': 950}, device_scale_factor=1)
    page = ctx.new_page()
    page.on('console', lambda m: errs.append('[console] ' + m.text) if m.type == 'error' else None)
    page.on('pageerror', lambda e: errs.append('[pageerror] ' + str(e)))
    install_fake_firebase(page)
    page.goto(base, wait_until='load')
    create_accounts(page)
    login_as(page, 'jihun')
    page.wait_for_timeout(1200)
    clean(page)
    print('PC cards:', page.eval_on_selector_all('.kcard b', 'els => els.map(e => e.textContent)'))
    print('PC cols:', page.evaluate("getComputedStyle(document.querySelector('.kmenu')).gridTemplateColumns"))
    print('PC overflow:', page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth"))
    page.screenshot(path=os.path.join(SHOTS, 'local-v150-home-pc.png'), full_page=True)

    m = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=1,
                      is_mobile=True, has_touch=True, user_agent=MOBILE_UA)
    mp = m.new_page()
    mp.on('pageerror', lambda e: errs.append('[pageerror-m] ' + str(e)))
    install_fake_firebase(mp)
    mp.goto(base, wait_until='load')
    create_accounts(mp)
    login_as(mp, 'daon')
    mp.wait_for_timeout(1200)
    clean(mp)
    print('M cards:', mp.eval_on_selector_all('.kcard b', 'els => els.map(e => e.textContent)'))
    print('M cols:', mp.evaluate("getComputedStyle(document.querySelector('.kmenu')).gridTemplateColumns"))
    print('M overflow:', mp.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth"))
    hgt = mp.evaluate('() => Math.ceil(document.documentElement.scrollHeight)')
    mp.set_viewport_size({'width': 390, 'height': max(844, min(hgt + 8, 2600))})
    mp.wait_for_timeout(400)
    clean(mp)
    print('M overflow after resize:', mp.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth"))
    mp.screenshot(path=os.path.join(SHOTS, 'local-v150-home-m.png'), full_page=False)

    b.close()
srv.shutdown()
print('errors:', len(errs))
for e in errs[:10]:
    print(' ', e)
