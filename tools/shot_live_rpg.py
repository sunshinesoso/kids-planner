"""배포 사이트 아이 화면 캡처 — 실제 Firebase에는 쓰지 않도록 가짜 SDK를 물린다.

livekid-*.png 로 저장한다. (네트워크 쓰기 없음: gstatic Firebase SDK를 테스트용 가짜로 대체)
"""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'tests'))
from harness import install_fake_firebase, create_accounts, login_as
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = os.path.join(ROOT, 'shots')
URL = 'https://sunshinesoso.github.io/kids-planner/'
bad = []


def watch(page, tag):
    page.on('console', lambda m: bad.append(tag + ' [console] ' + m.text) if m.type == 'error' else None)
    page.on('pageerror', lambda e: bad.append(tag + ' [pageerror] ' + str(e)))
    page.on('response', lambda r: bad.append(tag + ' [http %d] %s' % (r.status, r.url)) if r.status >= 400 else None)


def overflow(page):
    return page.evaluate("() => ({sw: document.documentElement.scrollWidth, iw: window.innerWidth})")


with sync_playwright() as p:
    b = p.chromium.launch(args=['--no-sandbox'])

    ctx = b.new_context(viewport={'width': 1440, 'height': 950})
    pg = ctx.new_page(); watch(pg, 'pc')
    install_fake_firebase(pg)
    pg.goto(URL, wait_until='load'); pg.wait_for_timeout(1500)
    create_accounts(pg)
    login_as(pg, 'jihun'); pg.wait_for_timeout(1200)
    print('pc app class:', pg.evaluate("document.querySelector('.app').className"))
    print('pc theme css:', pg.evaluate("getComputedStyle(document.querySelector('.hero')).borderTopWidth"))
    pg.screenshot(path=os.path.join(SHOTS, 'live-kid-rpg-home-pc.png'), full_page=True)
    for v, name in (('missions', 'missions'), ('schedule', 'schedule'), ('shop', 'shop'), ('character', 'character')):
        pg.evaluate("v => KP.go(v)", v); pg.wait_for_timeout(400)
        pg.screenshot(path=os.path.join(SHOTS, 'live-kid-rpg-%s.png' % name), full_page=True)
        print('pc', v, overflow(pg))
    # 미션 완료 버튼 문구
    pg.evaluate("KP.go('missions')"); pg.wait_for_timeout(300)
    print('mission buttons:', pg.evaluate("Array.from(document.querySelectorAll('.mrow .btn')).map(b=>b.textContent).slice(0,5)"))

    ctx2 = b.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True)
    mp = ctx2.new_page(); watch(mp, 'm')
    install_fake_firebase(mp)
    mp.goto(URL, wait_until='load'); mp.wait_for_timeout(1500)
    create_accounts(mp)
    login_as(mp, 'daon'); mp.wait_for_timeout(1200)
    mp.screenshot(path=os.path.join(SHOTS, 'live-kid-rpg-home-m.png'), full_page=True)
    mp.evaluate("KP.go('schedule')"); mp.wait_for_timeout(400)
    print('m schedule', overflow(mp))

    # 부모 폰 상단바 로그아웃
    ctx3 = b.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True)
    pp = ctx3.new_page(); watch(pp, 'pm')
    install_fake_firebase(pp)
    pp.goto(URL, wait_until='load'); pp.wait_for_timeout(1500)
    create_accounts(pp)
    login_as(pp, 'nayeong_family'); pp.wait_for_timeout(1200)
    print('parent mobile topbar:', pp.locator('.topbar button').all_inner_texts())
    pp.screenshot(path=os.path.join(SHOTS, 'live-parent-m-logout.png'), full_page=False)

    print('sw cache:', pg.evaluate("navigator.serviceWorker.getRegistrations().then(r=>r.length)"))
    b.close()

print('BAD:', len(bad))
for x in bad[:12]:
    print(' ', x)
