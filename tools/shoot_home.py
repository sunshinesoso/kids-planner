"""아이 홈 새 디자인을 여러 폭에서 캡쳐하고 잘림을 잰다."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tests'))
from harness import run, create_accounts, login_as, logout

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = os.path.join(ROOT, 'shots')
os.makedirs(SHOTS, exist_ok=True)


def shot(page, name, full=True):
    page.screenshot(path=os.path.join(SHOTS, name), full_page=full)
    print('shot', name)


def measure(page):
    return page.evaluate("""() => {
      const out = {overflow: Math.max(document.documentElement.scrollWidth - window.innerWidth, 0)};
      const clip = sel => [...document.querySelectorAll(sel)].map(e => {
        const r = e.getBoundingClientRect();
        return {t: (e.innerText||'').trim(), l: Math.round(r.left), r: Math.round(r.right), w: Math.round(r.width),
                inside: r.left >= -0.5 && r.right <= window.innerWidth + 0.5};
      });
      out.menu = clip('.kh .menu button');
      out.quad = clip('.kh .q');
      out.worlds = clip('.kh .world .tag');
      out.missionScroll = (() => { const m=document.querySelector('.kh .mlist'); return m? {ch:m.clientHeight, sh:m.scrollHeight}:null; })();
      out.char = (() => { const c=document.querySelector('.kh .hchar'); if(!c) return null; const r=c.getBoundingClientRect(); return {h:Math.round(r.height), top:Math.round(r.top), bottom:Math.round(r.bottom)}; })();
      return out;
    }""")


def flows(page, base, w, tag):
    create_accounts(page)
    login_as(page, 'jihun')
    page.wait_for_timeout(400)
    print(tag, 'JIHUN', measure(page))
    shot(page, 'live-%s-jihun.png' % tag)
    # 미션 스크롤: 아래로
    if page.locator('.kh .mlist').count():
        page.evaluate("document.querySelector('.kh .mlist').scrollTop = 200")
        page.wait_for_timeout(150)
        shot(page, 'live-%s-jihun-scrolled.png' % tag)
    logout(page)
    login_as(page, 'daon')
    page.wait_for_timeout(400)
    print(tag, 'DAON', measure(page))
    shot(page, 'live-%s-daon.png' % tag)


for w, h, tag, mobile in [(1440, 950, 'pc', False), (1023, 900, 'tab', False),
                          (390, 844, 'mb', True)]:
    errs = run(lambda page, base: flows(page, base, w, tag), width=w, height=h, mobile=mobile,
               user_agent=('Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Mobile Safari/537.36' if mobile else None))
    bad = [e for e in errs if 'favicon' not in e]
    print(tag, 'ERRORS', len(bad))
    for e in bad[:12]:
        print('   ', e)
