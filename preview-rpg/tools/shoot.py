# -*- coding: utf-8 -*-
"""미리보기 시안을 실제 브라우저로 렌더링해서 PNG로 저장한다.

PC  : 1440x900 (device_scale_factor 2 → 2880x1800)
모바일: 390x844 (device_scale_factor 2 → 780x1688), 전체 화면도 함께
"""
import functools
import http.server
import os
import socket
import threading
import pathlib

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = pathlib.Path('/workspace/downloads')
SHOTS = [
    ('index.html', 1440, 900, '우리아이플래너_실제적용_PC시안.png', False),
    ('index.html', 390, 844, '우리아이플래너_실제적용_모바일시안_첫화면.png', False),
    ('index.html', 390, 844, '우리아이플래너_모바일시안_전체.png', True),
    ('daon.html', 1440, 900, '우리아이플래너_다온_PC시안.png', False),
    ('daon.html', 390, 844, '우리아이플래너_다온_모바일시안.png', False),
    ('daon.html', 390, 844, '우리아이플래너_다온_모바일시안_전체.png', True),
]


def serve(directory):
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(directory))
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, srv.server_address[1]


def main():
    srv, port = serve(ROOT)
    with sync_playwright() as p:
        b = p.chromium.launch()
        for page_name, w, h, out_name, full in SHOTS:
            ctx = b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2,
                                is_mobile=(w < 500), has_touch=(w < 500))
            pg = ctx.new_page()
            pg.goto(f'http://127.0.0.1:{port}/{page_name}', wait_until='networkidle')
            pg.wait_for_timeout(900)
            pg.screenshot(path=str(OUT / out_name), full_page=full)
            print(out_name, pg.viewport_size, 'full' if full else '')
            ctx.close()
        b.close()
    srv.shutdown()


if __name__ == '__main__':
    main()
