"""테스트 하네스: 로컬 HTTP 서버 + Playwright 브라우저"""
import json, os, socket, threading, functools, http.server, socketserver, time, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass

def serve():
    srv = socketserver.ThreadingTCPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=ROOT))
    srv.daemon_threads = True
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, port

def run(flows, width=1440, height=950, mobile=False, user_agent=None):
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
        page.goto(base, wait_until='networkidle')
        try:
            flows(page, base)
        finally:
            browser.close()
            srv.shutdown()
    return errors
