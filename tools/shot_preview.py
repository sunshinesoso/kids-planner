"""미리보기(preview-rpg)를 여러 폭에서 캡쳐한다."""
import sys, os, functools, http.server, socketserver, threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'shots')
os.makedirs(OUT, exist_ok=True)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve(dirpath):
    srv = socketserver.ThreadingTCPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=dirpath))
    srv.daemon_threads = True
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, port


def main():
    from playwright.sync_api import sync_playwright
    srv, port = serve(os.path.join(ROOT, 'preview-rpg'))
    base = 'http://127.0.0.1:%d/' % port
    sizes = [(1440, 950, 'pc'), (1023, 900, 'tab'), (390, 844, 'mb')]
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--no-sandbox'])
        for page_name in ('index.html', 'daon.html'):
            tag = 'jihun' if page_name == 'index.html' else 'daon'
            for w, h, name in sizes:
                mobile = w < 500
                ctx = b.new_context(viewport={'width': w, 'height': h}, is_mobile=mobile, has_touch=mobile,
                                    device_scale_factor=1)
                pg = ctx.new_page()
                pg.goto(base + page_name, wait_until='load')
                pg.wait_for_timeout(500)
                path = os.path.join(OUT, 'pv-%s-%s.png' % (tag, name))
                pg.screenshot(path=path)
                print(path)
                ctx.close()
        b.close()
    srv.shutdown()


if __name__ == '__main__':
    main()
