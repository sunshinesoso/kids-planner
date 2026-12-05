# -*- coding: utf-8 -*-
"""여러 화면 폭에서 히어로 배경/강아지 위치가 UI와 겹치지 않는지 확인하는 스크립트.

각 폭에서 .stage 를 캡처해 work/scratch-rpg/out/ 아래에 저장하고,
겹침 여부를 판단할 수 있도록 강아지 예상 좌표를 함께 출력한다.
"""
import functools
import http.server
import pathlib
import threading

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = pathlib.Path('/workspace/work/scratch-rpg/out')
WIDTHS = [(1440, 900), (1180, 900), (1024, 900), (900, 900), (768, 900), (420, 900), (360, 900)]


def serve(directory):
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(directory))
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, srv.server_address[1]


def main():
    srv, port = serve(ROOT)
    with sync_playwright() as p:
        b = p.chromium.launch()
        for w, h in WIDTHS:
            ctx = b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2,
                                is_mobile=(w < 500), has_touch=(w < 500))
            pg = ctx.new_page()
            pg.goto(f'http://127.0.0.1:{port}/index.html', wait_until='networkidle')
            pg.wait_for_timeout(600)
            stage = pg.locator('.stage').bounding_box()
            info = pg.evaluate('''() => {
                const q = s => { const e = document.querySelector(s); if(!e) return null;
                    const r = e.getBoundingClientRect(); return [Math.round(r.left), Math.round(r.top), Math.round(r.right), Math.round(r.bottom)]; };
                return {xp: q('.xp'), pts: q('.pts'), plate: q('.plate'), ch: q('.hchar'), top: q('.top'),
                        sw: document.documentElement.scrollWidth, iw: window.innerWidth};
            }''')
            print(w, 'stage', stage and {k: round(v) for k, v in stage.items()}, info)
            pg.screenshot(path=str(OUT / f'w{w}.png'), clip={'x': 0, 'y': 0, 'width': w, 'height': 340})
            ctx.close()
        b.close()
    srv.shutdown()


if __name__ == '__main__':
    main()
