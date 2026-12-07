"""로그인 화면 시안 스크린샷 — preview-login/index.html
사용: LD_LIBRARY_PATH=/workspace/libs/usr/lib/x86_64-linux-gnu python3 preview-login/tools/shoot.py
"""
import sys, os, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)                 # work/kids-planner
sys.path.insert(0, ROOT)
from harness import serve, install_fake_firebase, create_accounts, login_as   # noqa: E402

SHOTS = os.path.join(ROOT, 'shots', 'live-apply')
os.makedirs(SHOTS, exist_ok=True)
DOWN = os.path.join(os.path.dirname(os.path.dirname(ROOT)), 'downloads')   # /workspace/downloads
BASE = '/index.html'

DECO_JS = """() => {
  const S = Store.state;
  const j = S.children.jihun, d = S.children.daon;
  j.inventory = ['crown','goggles','diaOutfit','wolf','diaTitle','diaFrame'];
  j.equipped = {hat:'crown', eyes:'goggles', outfit:'diaOutfit', pet:'wolf', title:'diaTitle', frame:'diaFrame', weapon:'', armor:'', cape:''};
  d.inventory = ['bunny','goggles','diaHat','diaOutfit','boxPet','diaTitle','diaFrame'];
  d.equipped = {hat:'__DAON_HAT__', eyes:'', outfit:'diaOutfit', pet:'boxPet', title:'', frame:'diaFrame', weapon:'', armor:'', cape:''};
  Store.save({cloud:false});
}"""


def shoot(name, width, height, flow, mobile=False, fake_cloud=True, copy_as=None):
    from playwright.sync_api import sync_playwright
    srv, port = serve()
    url = f'http://127.0.0.1:{port}{BASE}'
    errs = []
    with sync_playwright() as p:
        browser = p.chromium.launch(args=['--no-sandbox'])
        ctx = browser.new_context(viewport={'width': width, 'height': height}, device_scale_factor=1,
                                  is_mobile=mobile, has_touch=mobile)
        page = ctx.new_page()
        page.on('pageerror', lambda e: errs.append(f'[pageerror] {e}'))
        page.on('console', lambda m: errs.append(f'[console.{m.type}] {m.text}') if m.type == 'error' else None)
        if fake_cloud:
            install_fake_firebase(page)
        page.goto(url, wait_until='load')
        flow(page, url)
        path = os.path.join(SHOTS, name)
        page.screenshot(path=path, full_page=False)
        browser.close()
        srv.shutdown()
    if copy_as:
        os.makedirs(DOWN, exist_ok=True)
        shutil.copyfile(path, os.path.join(DOWN, copy_as))
    print('shot', name, 'errs', errs)
    return errs


def f_default(page, url):
    create_accounts(page)
    page.wait_for_timeout(3200)


def f_deco(hat_daon):
    def flow(page, url):
        create_accounts(page)
        page.wait_for_timeout(200)
        page.evaluate(DECO_JS.replace('__DAON_HAT__', hat_daon))
        page.evaluate("() => { KP.logout(); }")
        page.wait_for_timeout(3300)
    return flow


def f_hero(page, url):
    create_accounts(page)
    page.evaluate(DECO_JS.replace('__DAON_HAT__', 'bunny'))
    login_as(page, 'jihun')
    page.wait_for_timeout(3400)


def f_hero_daon(page, url):
    create_accounts(page)
    page.evaluate(DECO_JS.replace('__DAON_HAT__', 'bunny'))
    login_as(page, 'daon')
    page.wait_for_timeout(3400)


def f_hero_plain(page, url):
    create_accounts(page)
    login_as(page, 'jihun')
    page.wait_for_timeout(3400)


def f_character(page, url):
    create_accounts(page)
    page.evaluate(DECO_JS.replace('__DAON_HAT__', 'bunny'))
    login_as(page, 'jihun')
    page.wait_for_timeout(2600)
    page.evaluate("() => KP.go('character')")
    page.wait_for_timeout(700)


def f_setup(page, url):
    page.wait_for_timeout(2600)


def f_findid(page, url):
    create_accounts(page)
    page.wait_for_timeout(3200)
    page.click('[data-act="advFindId"]')
    page.wait_for_timeout(400)


if __name__ == '__main__':
    only = sys.argv[1] if len(sys.argv) > 1 else 'all'
    if only in ('all', 'default'):
        shoot('login-default-pc1440.png', 1440, 900, f_default, copy_as='아이플래너_새캐릭터_로그인_PC.png')
        shoot('login-default-mb390.png', 390, 844, f_default, mobile=True, copy_as='아이플래너_새캐릭터_로그인_모바일.png')
    if only in ('all', 'deco'):
        shoot('login-deco-pc1440.png', 1440, 900, f_deco('bunny'), copy_as='아이플래너_새캐릭터_꾸미기로그인_PC.png')
        shoot('login-deco-rainbow-pc1440.png', 1440, 900, f_deco('diaHat'))
        shoot('login-deco-mb390.png', 390, 844, f_deco('bunny'), mobile=True)
    if only in ('all', 'hero'):
        shoot('hero-deco-pc1440.png', 1440, 900, f_hero, copy_as='아이플래너_새캐릭터_아이홈히어로_PC.png')
        shoot('hero-deco-mb390.png', 390, 844, f_hero, mobile=True, copy_as='아이플래너_새캐릭터_아이홈히어로_모바일.png')
        shoot('hero-daon-pc1440.png', 1440, 900, f_hero_daon, copy_as='아이플래너_새캐릭터_아이홈히어로_다온_PC.png')
        shoot('hero-daon-mb390.png', 390, 844, f_hero_daon, mobile=True, copy_as='아이플래너_새캐릭터_아이홈히어로_다온_모바일.png')
        shoot('hero-plain-pc1440.png', 1440, 900, f_hero_plain)
    if only in ('all', 'extra'):
        shoot('character-deco-pc1440.png', 1440, 900, f_character)
        shoot('login-setup-pc1440.png', 1440, 900, f_setup)
        shoot('login-findid-pc1440.png', 1440, 900, f_findid)
        shoot('login-default-tab1024.png', 1024, 900, f_default)
        shoot('login-default-tab900.png', 900, 900, f_default)
        shoot('login-default-pc1920.png', 1920, 1000, f_default)

def extra():
    shoot('live-login-1024.png', 1024, 900, f_default)
    shoot('live-login-900.png', 900, 900, f_default)
    shoot('live-login-360.png', 360, 800, f_default, mobile=True)
    shoot('live-login-deco-mb390.png', 390, 844, f_deco('bunny'), mobile=True)
    shoot('live-hero-360-jihun.png', 360, 800, f_hero, mobile=True)
    shoot('live-hero-390-daon.png', 390, 844, f_hero_daon, mobile=True)
    shoot('live-character-deco.png', 1440, 950, f_character)
