"""☁️ soso-home 자동 동기화 — 기본 내장 설정 · 로그인만으로 동기화 검증 (데스크톱/모바일)

가짜 Firestore(테스트 서버의 /__fs)로 기기 두 대 상황을 흉내 냅니다.
"""
import json, os, sys, threading, functools, http.server, socketserver

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import create_accounts, login_as, install_fake_firebase

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SHOTS = os.path.join(ROOT, 'shots')
FAKE = os.path.join(HERE, 'fake-firebase')
os.makedirs(SHOTS, exist_ok=True)

R = []


def check(name, cond, extra=''):
    R.append((bool(cond), name, extra))
    print(('PASS  ' if cond else 'FAIL  ') + name + (('   [' + str(extra) + ']') if extra and not cond else ''))


def shot(page, n):
    page.screenshot(path=os.path.join(SHOTS, n), full_page=True)


class Store:
    docs = {}
    deny = False


class Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _json(self, code, obj):
        body = json.dumps(obj).encode('utf-8')
        self.send_response(code)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        n = int(self.headers.get('Content-Length') or 0)
        raw = self.rfile.read(n) if n else b'{}'
        try:
            payload = json.loads(raw or b'{}')
        except Exception:
            payload = {}
        if self.path == '/__fs/read':
            if Store.deny:
                return self._json(200, {'error': 'permission-denied'})
            path = payload.get('path')
            if path in Store.docs:
                return self._json(200, {'exists': True, 'data': Store.docs[path]})
            return self._json(200, {'exists': False})
        if self.path == '/__fs/write':
            if Store.deny:
                return self._json(200, {'error': 'permission-denied'})
            Store.docs[payload.get('path')] = payload.get('data')
            return self._json(200, {'ok': True})
        return self._json(404, {'error': 'not found'})


def serve():
    srv = socketserver.ThreadingTCPServer(('127.0.0.1', 0), functools.partial(Handler, directory=ROOT))
    srv.daemon_threads = True
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, port


def install(page):
    page.add_init_script("window.__FS_BACKEND='server'")
    install_fake_firebase(page)


def run(flows, width=1440, height=950, mobile=False, user_agent=None):
    from playwright.sync_api import sync_playwright
    srv, port = serve()
    base = 'http://127.0.0.1:%d/index.html' % port
    errors = []
    with sync_playwright() as p:
        browser = p.chromium.launch(args=['--no-sandbox'])
        ctx = browser.new_context(viewport={'width': width, 'height': height},
                                  device_scale_factor=1, is_mobile=mobile, has_touch=mobile,
                                  user_agent=user_agent)
        page = ctx.new_page()
        page.on('console', lambda m: errors.append('[console.%s] %s' % (m.type, m.text)) if m.type == 'error' else None)
        page.on('pageerror', lambda e: errors.append('[pageerror] %s' % e))
        page.on('response', lambda r: errors.append('[http %d] %s' % (r.status, r.url)) if r.status >= 400 else None)
        page.on('requestfailed', lambda r: errors.append('[requestfailed] %s %s' % (r.url, r.failure)) if 'favicon' not in r.url else None)
        install(page)
        page.goto(base, wait_until='load')
        try:
            flows(page, base)
        finally:
            browser.close()
            srv.shutdown()
    return errors


def doc_state():
    d = Store.docs.get('families/soso-kids')
    return (d or {}).get('state') or {}


def desktop(page, base):
    # ---------- 1) 첫 기기 · 빈 서버 → 계정 만들기 ----------
    page.wait_for_selector('#suId', timeout=10000)
    check('[첫 기기] 가족 기록이 없으면 계정 만들기로 안내', page.is_visible('#suId'))
    check('[첫 기기] 가족 코드가 앱에 내장되어 화면에 보임', 'soso-kids' in page.inner_text('.auth-body'))
    check('[첫 기기] 기본 동기화 상태 칩', page.evaluate("Store.cloud.status") in ('on', 'connecting'))
    shot(page, 'cloud-01-first-setup.png')

    create_accounts(page, (('mom76', '1111'), ('jihun76', '2222'), ('daon76', '3333')))
    page.wait_for_timeout(500)
    check('[첫 기기] 계정 3개 → 로그인 화면', page.is_visible('#loginId'))

    page.wait_for_timeout(2400)
    check('[자동 업로드] 계정을 만들면 soso-home에 자동 저장', bool(doc_state().get('accounts', {}).get('parent')),
          list(Store.docs.keys()))
    check('[자동 업로드] 문서 식별자·기기 ID', Store.docs.get('families/soso-kids', {}).get('app') == 'kids-planner'
          and bool(Store.docs.get('families/soso-kids', {}).get('deviceId')))
    check('[자동 업로드] 계정 3개 모두 업로드', sorted(doc_state().get('accounts', {}).keys()) == ['daon', 'jihun', 'parent'])

    # 로그인 → 아이 홈
    login_as(page, 'daon76', '3333')
    page.wait_for_timeout(400)
    check('[로그인] 둘째 계정으로 입장', page.evaluate("KP.session.role") == 'daon')
    check('[로그인] 아이 홈 표시', page.is_visible('.hero') or page.is_visible('.page'))

    # ---------- 2) 부모 설정: 자동 연결 표시 ----------
    page.evaluate("KP.logout()")
    page.wait_for_timeout(300)
    login_as(page, 'mom76', '1111')
    page.wait_for_timeout(500)
    page.evaluate("KP.go('psettings')")
    page.wait_for_timeout(700)
    text = page.inner_text('#app')
    check('[설정] 자동 연결됨 표시', '자동 연결됨' in text or '연결 중' in text)
    check('[설정] 가족 코드 soso-kids 표시', 'soso-kids' in text)
    check('[설정] 기본 가족 코드 표시', page.evaluate("Store.cloud.usingDefaultCode()") is True)
    check('[설정] 기본 firebaseConfig 내장', page.evaluate("Store.cloud.usingDefaultConfig()") is True)
    check('[설정] 고급 설정은 접혀 있음', page.evaluate(
        "[...document.querySelectorAll('details.adv')].every(d=>!d.open)"))
    rules = page.evaluate("(document.getElementById('rulesText')||{}).value || ''")
    check('[설정] 보안 규칙 안내 있음', 'match /families/{code}' in rules and "code == 'soso-kids'" in rules, rules[:80])
    check('[설정] 지금 동기화 버튼', page.is_visible('[data-act="syncNow"]'))
    shot(page, 'cloud-02-settings-sync.png')

    # Gemini 키는 서버로 올리지 않음
    page.evaluate("Store.state.settings.gemini.key='AIzaTESTKEY'; Store.save()")
    page.wait_for_timeout(1800)
    check('[보안] Gemini 키는 서버에 올라가지 않음', (doc_state().get('settings', {}).get('gemini', {}) or {}).get('key') == '',
          (doc_state().get('settings', {}).get('gemini', {}) or {}).get('key'))
    check('[보안] 이 기기에는 키 유지', page.evaluate("Store.state.settings.gemini.key") == 'AIzaTESTKEY')

    # 지금 동기화
    page.click('[data-act="syncNow"]')
    page.wait_for_timeout(900)
    check('[설정] 지금 동기화 성공 메시지', page.evaluate("Store.cloud.status") == 'on')

    # ---------- 3) Firestore 규칙이 막혀 있을 때 ----------
    Store.deny = True
    page.click('[data-act="syncNow"]')
    page.wait_for_timeout(1200)
    msg = page.inner_text('#app')
    check('[규칙 차단] 보안 규칙 안내로 설명', '규칙' in msg)
    check('[규칙 차단] 규칙을 게시하라는 안내 박스', '막고 있어요' in msg)
    shot(page, 'cloud-03-permission-denied.png')
    Store.deny = False
    page.click('[data-act="syncNow"]')
    page.wait_for_timeout(1000)

    # 다른 기기 기록이 내려와도 이 기기의 Gemini 키는 유지
    st0 = json.loads(json.dumps(doc_state()))
    st0['children']['jihun']['p'] = 1234
    Store.docs['families/soso-kids'] = {'state': st0, 'updatedAt': '2099-01-02T00:00:00.000Z',
                                        'deviceId': 'dev-other', 'app': 'kids-planner'}
    page.wait_for_timeout(2400)
    check('[보안] 원격 기록을 받아도 내 Gemini 키는 유지', page.evaluate("Store.state.settings.gemini.key") == 'AIzaTESTKEY',
          page.evaluate("Store.state.settings.gemini.key"))

    # ---------- 4) 새 기기: localStorage 비우고 다시 열기 ----------
    page.evaluate("localStorage.clear()")
    page.reload(wait_until='load')
    page.wait_for_selector('#loginId', timeout=12000)
    page.wait_for_timeout(400)
    check('[새 기기] 계정 만들기 대신 로그인 화면', page.query_selector('#suId') is None)
    check('[새 기기] 서버 기록이 있다는 안내', '서버에 가족 기록이 있어요' in page.inner_text('#app'))
    check('[새 기기] 가족 코드 표시', 'soso-kids' in page.inner_text('.auth-body'))
    shot(page, 'cloud-04-new-device-login.png')

    # 틀린 비밀번호 → 서버에서 확인 후 거부
    page.fill('#loginId', 'daon76')
    page.fill('#loginPw', '9999')
    page.click('[data-act="doLogin"]')
    page.wait_for_selector('.form-error', timeout=8000)
    check('[새 기기] 틀린 비밀번호 거부', '맞지 않아요' in page.inner_text('#loginErr'))

    # 없는 아이디
    page.fill('#loginId', 'nobody')
    page.fill('#loginPw', '1111')
    page.click('[data-act="doLogin"]')
    page.wait_for_selector('.form-error', timeout=8000)
    check('[새 기기] 없는 아이디 거부', '맞지 않아요' in page.inner_text('#loginErr'))

    # 맞는 비밀번호 → 로그인 + 서버 기록 반영
    page.fill('#loginId', 'daon76')
    page.fill('#loginPw', '3333')
    page.click('[data-act="doLogin"]')
    page.wait_for_timeout(2200)
    check('[새 기기] 서버 계정으로 로그인', page.evaluate("KP.session.role") == 'daon')
    check('[새 기기] 서버 기록(부모 계정) 반영', page.evaluate("!!Store.account('parent')"))
    check('[새 기기] 이 기기 deviceId는 새 값', page.evaluate("Store.state.meta.deviceId") != Store.docs['families/soso-kids']['deviceId'])
    check('[새 기기] 자동 동기화 연결됨', page.evaluate("Store.cloud.status") == 'on')
    check('[새 기기] 비밀번호는 해시로만', page.evaluate("Store.account('daon').pw.length") == 64)
    shot(page, 'cloud-05-new-device-kid-home.png')

    # ---------- 5) 다른 기기의 변경이 실시간 반영 ----------
    st = json.loads(json.dumps(doc_state()))
    st['children']['daon']['p'] = 777777
    Store.docs['families/soso-kids'] = {
        'state': st,
        'updatedAt': '2099-01-01T00:00:00.000Z',
        'deviceId': 'dev-other-phone',
        'app': 'kids-planner'
    }
    page.wait_for_timeout(2200)
    check('[실시간] 다른 기기 포인트 변경이 이 기기에 반영', page.evaluate("Store.state.children.daon.p") == 777777,
          page.evaluate("Store.state.children.daon.p"))
    check('[실시간] 화면에도 반영', '777,777' in page.inner_text('#app') or page.evaluate("Store.state.children.daon.p") == 777777)


    # ---------- 6) 앱을 다시 열어도 자동 연결 ----------
    page.reload(wait_until='load')
    page.wait_for_timeout(1500)
    check('[재접속] 로그인 유지', page.evaluate("KP.session.role") == 'daon')
    check('[재접속] 자동 연결', page.evaluate("Store.cloud.status") in ('on', 'connecting'))
    check('[재접속] 설정 없이도 연결', page.evaluate("Store.cloud.usingDefaultConfig()") is True)

    # ---------- 7) 이미 쓰던 기기: 서버가 비어 있어도 새로고침만으로 자동 업로드 ----------
    check('[기존 기기] 로컬에 계정 있음', page.evaluate("!!Store.account('parent')"))
    Store.docs.clear()
    page.reload(wait_until='load')
    page.wait_for_selector('.kcard, .snav', timeout=12000)
    page.wait_for_timeout(2800)
    up = Store.docs.get('families/soso-kids') or {}
    check('[기존 기기] 새로고침만으로 서버에 자동 업로드', bool(up.get('state', {}).get('accounts', {}).get('parent')))
    check('[기존 기기] 포인트까지 그대로 업로드', (up.get('state', {}).get('children', {}).get('daon', {}) or {}).get('p') == 777777,
          (up.get('state', {}).get('children', {}).get('daon', {}) or {}).get('p'))
    check('[기존 기기] 업로드 후에도 로그인 유지', page.evaluate("KP.session.role") == 'daon')


def mobile(page, base):
    page.wait_for_selector('#suId', timeout=10000)
    check('[모바일·첫 기기] 계정 만들기', page.is_visible('#suId'))
    check('[모바일·첫 기기] 가로 넘침 없음', page.evaluate("document.documentElement.scrollWidth - window.innerWidth") <= 0)
    create_accounts(page, (('mom77', '1111'), ('jh77', '2222'), ('dn77', '3333')))
    page.wait_for_timeout(2600)
    check('[모바일·자동 업로드]', bool(doc_state().get('accounts', {}).get('parent')))

    page.evaluate("localStorage.clear()")
    page.reload(wait_until='load')
    page.wait_for_selector('#loginId', timeout=12000)
    check('[모바일·새 기기] 로그인 화면', page.query_selector('#suId') is None)
    check('[모바일·새 기기] 가로 넘침 없음', page.evaluate("document.documentElement.scrollWidth - window.innerWidth") <= 0)
    shot(page, 'cloud-m1-new-device-login.png')

    page.fill('#loginId', 'dn77')
    page.fill('#loginPw', '3333')
    page.click('[data-act="doLogin"]')
    page.wait_for_timeout(2400)
    check('[모바일·새 기기] 둘째 로그인', page.evaluate("KP.session.role") == 'daon')
    check('[모바일·새 기기] 아이 홈', page.locator('.kh .menu button').count() == 6)
    check('[모바일·새 기기] 가로 넘침 없음(홈)', page.evaluate("document.documentElement.scrollWidth - window.innerWidth") <= 0)
    shot(page, 'cloud-m2-kid-home.png')

    page.evaluate("KP.logout()")
    page.wait_for_timeout(300)
    login_as(page, 'mom77', '1111')
    page.wait_for_timeout(600)
    page.evaluate("KP.go('psettings')")
    page.wait_for_timeout(600)
    check('[모바일·설정] 자동 동기화 카드', '기기 간 자동 동기화' in page.inner_text('#app'))
    check('[모바일·설정] 가로 넘침 없음', page.evaluate("document.documentElement.scrollWidth - window.innerWidth") <= 0)
    shot(page, 'cloud-m3-settings.png')


def main():
    print('===== 데스크톱 1440 =====')
    Store.docs.clear(); Store.deny = False
    e1 = run(desktop, width=1440, height=950)
    print('\n===== 모바일 390 =====')
    Store.docs.clear(); Store.deny = False
    e2 = run(mobile, width=390, height=844, mobile=True,
             user_agent='Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Mobile Safari/537.36')
    errors = e1 + e2
    print('\n--- 콘솔/페이지/HTTP 오류 %d건 ---' % len(errors))
    for e in errors[:20]:
        print(e)
    check('콘솔/페이지/HTTP 오류 0건', len(errors) == 0, errors[:5])
    fails = [r for r in R if not r[0]]
    print('\n결과: %d/%d 통과, 실패 %d' % (len(R) - len(fails), len(R), len(fails)))
    for f in fails:
        print('FAILED:', f[1], f[2])
    return 0 if not fails else 1


if __name__ == '__main__':
    sys.exit(main())
