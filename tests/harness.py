"""테스트 하네스: 로컬 HTTP 서버 + Playwright 브라우저"""
import json, os, socket, threading, functools, http.server, socketserver, time, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FAKE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fake-firebase')

class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass

def serve():
    srv = socketserver.ThreadingTCPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=ROOT))
    srv.daemon_threads = True
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, port

def install_fake_firebase(page):
    """Firebase CDN 대신 가짜 SDK를 물려, 테스트가 실제 soso-home에 쓰지 않게 함"""
    def handler(route):
        name = 'app.js' if route.request.url.endswith('firebase-app.js') else 'firestore.js'
        route.fulfill(status=200, content_type='application/javascript',
                      body=open(os.path.join(FAKE, name), encoding='utf-8').read())
    page.route('https://www.gstatic.com/firebasejs/**', handler)

def create_accounts(page, ids=(('nayeong_family', '1234'), ('jihun', '1234'), ('daon', '1234'))):
    """첫 실행 온보딩: 부모·첫째·둘째 계정 3개를 만들고 로그인 화면까지"""
    for ident, pw in ids:
        page.fill('#suId', ident)
        page.fill('#suPw', pw)
        page.fill('#suPw2', pw)
        page.click('[data-act="setupNext"]')
        page.wait_for_timeout(250)
    page.wait_for_timeout(150)

def login_as(page, ident='jihun', pw='1234'):
    page.fill('#loginId', ident)
    page.fill('#loginPw', pw)
    page.click('[data-act="doLogin"]')
    page.wait_for_timeout(450)

def logout(page):
    for sel in ('.side [data-act="logout"]', '.topbar [data-act="logout"]'):
        if page.is_visible(sel):
            page.click(sel)
            page.wait_for_timeout(250)
            return
    # 한자 탐험 월드처럼 사이드 메뉴를 숨긴 화면에서는 앱 API로 로그아웃
    page.evaluate("KP.logout()")
    page.wait_for_timeout(250)

def to_account(page, ident='jihun', pw='1234'):
    """로그아웃 후 다른 계정으로 로그인 (아이는 계정 전환 불가)"""
    logout(page)
    login_as(page, ident, pw)

def run(flows, width=1440, height=950, mobile=False, user_agent=None, setup=None, fake_cloud=True):
    from playwright.sync_api import sync_playwright
    srv, port = serve()
    base = f'http://127.0.0.1:{port}/index.html'
    results = []
    errors = []
    with sync_playwright() as p:
        browser = p.chromium.launch(args=['--no-sandbox'])
        ctx = browser.new_context(viewport={'width': width, 'height': height},
                                  device_scale_factor=1,
                                  is_mobile=mobile, has_touch=mobile,
                                  user_agent=user_agent)
        page = ctx.new_page()
        page.on('console', lambda m: errors.append(f'[console.{m.type}] {m.text}') if m.type == 'error' else None)
        page.on('pageerror', lambda e: errors.append(f'[pageerror] {e}'))
        page.on('response', lambda r: errors.append(f'[http {r.status}] {r.url}') if r.status >= 400 else None)
        page.on('requestfailed', lambda r: errors.append(f'[requestfailed] {r.url} {r.failure}') if 'favicon' not in r.url else None)
        if fake_cloud:
            install_fake_firebase(page)
        if setup:
            setup(page, base, ctx, port)
        page.goto(base, wait_until='load')
        try:
            flows(page, base)
        finally:
            browser.close()
            srv.shutdown()
    return errors
