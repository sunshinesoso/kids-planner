# -*- coding: utf-8 -*-
"""시안 요소들의 실제 픽셀 위치·크기를 재서 잘림 여부를 확인한다."""
import functools
import http.server
import json
import pathlib
import threading

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent

SIZES = [(1440, 900), (1180, 820), (1024, 800), (900, 800), (390, 844), (360, 800)]

JS = """() => {
  const r = el => { const b = el.getBoundingClientRect();
    return {x: Math.round(b.x), y: Math.round(b.y), w: Math.round(b.width), h: Math.round(b.height),
            right: Math.round(b.right), bottom: Math.round(b.bottom)}; };
  const out = {vw: innerWidth, docW: document.documentElement.scrollWidth};
  out.menu = [...document.querySelectorAll('.menu a')].map(a => ({t: a.textContent.trim(), ...r(a)}));
  out.menuBox = r(document.querySelector('.menu'));
  out.logo = r(document.querySelector('.logo'));
  out.ktop = r(document.querySelector('.ktop'));
  out.quad = [...document.querySelectorAll('.q')].map(a => ({t: a.textContent.trim(), ...r(a)}));
  out.qimg = r(document.querySelector('.q img'));
  out.stage = r(document.querySelector('.stage'));
  out.plate = r(document.querySelector('.plate'));
  out.top = r(document.querySelector('.top'));
  return out;
}"""


def serve(directory):
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(directory))
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, srv.server_address[1]


def main():
    srv, port = serve(ROOT)
    with sync_playwright() as p:
        b = p.chromium.launch()
        for w, h in SIZES:
            ctx = b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=1,
                                is_mobile=(w < 500), has_touch=(w < 500))
            pg = ctx.new_page()
            pg.goto(f'http://127.0.0.1:{port}/index.html', wait_until='networkidle')
            pg.wait_for_timeout(400)
            d = pg.evaluate(JS)
            print(f'=== {w}x{h}  docW={d["docW"]} vw={d["vw"]}')
            print(' top', d['top'], 'logo', d['logo'], 'menuBox', d['menuBox'], 'ktop', d['ktop'])
            for m in d['menu']:
                print('   menu', m['t'], m['x'], m['w'], 'right', m['right'])
            print(' stage', d['stage'], 'plate', d['plate'], 'qimg', d['qimg'])
            for q in d['quad']:
                print('   quad', q['t'], q['x'], q['y'], q['w'], q['h'])
            ctx.close()
        b.close()
    srv.shutdown()


if __name__ == '__main__':
    main()
