"""v1.7.2 배경·펫·돌담 확인용 스크린샷 + 좌표 측정 — PC 1440 · 태블릿 1023 · 모바일 390

사용:
    python3 tests/shot_v173.py pc1440 1440 950
    python3 tests/shot_v173.py all
"""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import run, create_accounts, login_as

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'shots', 'v1.7.3')
os.makedirs(OUT, exist_ok=True)

MEASURE = """() => {
  const kh = document.querySelector('.kh');
  const cs = getComputedStyle(kh);
  const r = (el) => { if (!el) return null; const b = el.getBoundingClientRect();
    return {x: Math.round(b.x), y: Math.round(b.y), w: Math.round(b.width), h: Math.round(b.height),
            bottom: Math.round(b.bottom), right: Math.round(b.right)}; };
  const g = document.querySelector('.khground');
  return {
    vw: innerWidth, vh: innerHeight, pageH: document.body.scrollHeight, scrollY: scrollY,
    khH: Math.round(kh.getBoundingClientRect().height),
    bgSize: cs.backgroundSize, bgPos: cs.backgroundPosition, bgRepeat: cs.backgroundRepeat,
    overscroll: cs.overscrollBehaviorY,
    stage: r(document.querySelector('.kh .stage')),
    hero: r(document.querySelector('.kh .hero')),
    plate: r(document.querySelector('.kh .plate')),
    xp: r(document.querySelector('.kh .xp')),
    pts: r(document.querySelector('.kh .pts')),
    ktop: r(document.querySelector('.kh .ktop')),
    cards: r(document.querySelector('.khcards')),
    row3: r(document.querySelector('.kh .row3')),
    row4: r(document.querySelector('.kh .row4')),
    ground: r(g), groundPos: g ? getComputedStyle(g).position : null,
    groundBg: g ? getComputedStyle(g).backgroundImage.slice(0, 90) : null,
    pets: [...document.querySelectorAll('.kh .pets img, .kh .pet')].map(e => ({cls: e.className, ...r(e)})),
    padBottom: getComputedStyle(kh).paddingBottom,
  };
}"""


def make(tag, w, h, mobile):
    def flows(page, base):
        create_accounts(page)
        login_as(page, 'jihun')
        page.wait_for_timeout(900)
        print('==', tag, 'TOP', json.dumps(page.evaluate(MEASURE), ensure_ascii=False))
        page.screenshot(path=os.path.join(OUT, 'top-%s.png' % tag))
        page.screenshot(path=os.path.join(OUT, 'full-%s.png' % tag), full_page=True)
        page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        page.wait_for_timeout(400)
        print('==', tag, 'BOTTOM', json.dumps(page.evaluate(MEASURE), ensure_ascii=False))
        page.screenshot(path=os.path.join(OUT, 'bottom-%s.png' % tag))
        # 히어로 확대
        page.evaluate("window.scrollTo(0, 0)")
        page.wait_for_timeout(250)
        try:
            page.locator('.kh .stage').screenshot(path=os.path.join(OUT, 'hero-%s.png' % tag))
        except Exception as e:
            print('hero shot fail', e)
        # 사용 가능한 영역만 (좌우 끝 잘라) 히어로 확대
        page.evaluate("document.querySelector('.kh .stage').scrollIntoView()")
        page.wait_for_timeout(200)
        box = page.evaluate("""() => { const b = document.querySelector('.kh .stage').getBoundingClientRect();
            return {x: b.x, y: Math.max(0,b.y), w: b.width, h: Math.min(b.height, innerHeight - Math.max(0,b.y))}; }""")
        page.screenshot(path=os.path.join(OUT, 'hero2-%s.png' % tag),
                        clip={'x': box['x'], 'y': box['y'], 'width': box['w'], 'height': box['h']})
        errs = page.evaluate("() => window.__errs || []")
        print(tag, 'INPAGE ERRORS', errs)
    errs = run(flows, width=w, height=h, mobile=mobile,
               user_agent=('Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Mobile Safari/537.36' if mobile else None))
    print(tag, 'ERRORS:', len(errs), errs[:6])


if __name__ == '__main__':
    which = sys.argv[1] if len(sys.argv) > 1 else 'all'
    if which in ('all', 'pc1440'):
        make('pc1440', 1440, 950, False)
    if which in ('all', 'tab1023'):
        make('tab1023', 1023, 900, False)
    if which in ('all', 'mb390'):
        make('mb390', 390, 844, True)
