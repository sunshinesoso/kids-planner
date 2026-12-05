"""배포 사이트(sunshinesoso.github.io/kids-planner)에서 새 홈을 확인 캡쳐한다.
실제 가족 데이터(soso-kids)는 건드리지 않도록 Firebase SDK를 가짜로 물린다."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tests'))

URL = 'https://sunshinesoso.github.io/kids-planner/'
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = os.path.join(ROOT, 'shots')
FAKE = os.path.join(ROOT, 'tests', 'fake-firebase')


def install_fake(page):
    def handler(route):
        name = 'app.js' if route.request.url.endswith('firebase-app.js') else 'firestore.js'
        route.fulfill(status=200, content_type='application/javascript',
                      body=open(os.path.join(FAKE, name), encoding='utf-8').read())
    page.route('https://www.gstatic.com/firebasejs/**', handler)


SEED = """() => {
  KP.ui.schedMode = 'vacation';
  const extra = [
    {title:'도요새 학습지 1장', target:'매일 1장', icon:'📘', p:30, xp:10, id:'doyo2'},
    {title:'줄넘기 100개', target:'매일', icon:'🏃', p:15, xp:10, id:'jump'},
    {title:'일기 쓰기', target:'매일', icon:'📔', p:20, xp:10, id:'diary2'},
    {title:'방 정리하기', target:'매일', icon:'🧹', p:20, xp:10, id:'tidy2'}
  ];
  const ids = Store.missions('%(kid)s').map(m => m.id);
  extra.forEach(m => { if (ids.indexOf(m.id) < 0) Store.addMission('%(kid)s', m); });
  Store.missions('%(kid)s').slice(0,3).forEach(m => Store.setMissionState('%(kid)s', m.id, 'done'));
  const c = Store.child('%(kid)s');
  c.level = %(lv)d; c.xp = %(xp)d; c.p = %(p)d;
  const blocks = KP.schedDay('%(kid)s', new Date().getDay()).filter(b => b.time);
  blocks.slice(0,2).forEach(b => { if (b.missionId) Store.setMissionState('%(kid)s', b.missionId, 'done'); });
  Store.save({cloud:false}); KP.render();
}"""

KIDS = {'jihun': dict(lv=12, xp=1020, p=2430), 'daon': dict(lv=6, xp=414, p=1180)}


def fill_step(page, ident, pw):
    page.fill('#suId', ident); page.fill('#suPw', pw); page.fill('#suPw2', pw)
    page.click('[data-act="setupNext"]'); page.wait_for_timeout(300)


def login(page, ident, pw):
    page.fill('#loginId', ident); page.fill('#loginPw', pw)
    page.click('[data-act="doLogin"]'); page.wait_for_timeout(700)


from playwright.sync_api import sync_playwright

errors = []
with sync_playwright() as p:
    b = p.chromium.launch(args=['--no-sandbox'])
    for w, h, tag, mobile in [(1440, 950, 'pc', False), (1023, 900, 'tab', False), (390, 844, 'mb', True)]:
        for kid, vals in KIDS.items():
            ctx = b.new_context(viewport={'width': w, 'height': h}, is_mobile=mobile, has_touch=mobile,
                                device_scale_factor=1,
                                user_agent=('Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Mobile Safari/537.36' if mobile else None))
            page = ctx.new_page()
            page.on('console', lambda m: errors.append('[console] ' + m.text) if m.type == 'error' else None)
            page.on('pageerror', lambda e: errors.append('[pageerror] ' + str(e)))
            install_fake(page)
            page.goto(URL, wait_until='load'); page.wait_for_timeout(2200)
            if not page.is_visible('#suId') and page.is_visible('[data-act="authShowSetup"]'):
                page.click('[data-act="authShowSetup"]'); page.wait_for_timeout(400)
            fill_step(page, 'nayeong', '1234'); fill_step(page, 'jihun', '1234'); fill_step(page, 'daon', '1234')
            login(page, kid, '1234')
            page.evaluate(SEED % dict(kid=kid, **vals))
            page.wait_for_timeout(900)
            page.evaluate("document.querySelectorAll('#toasts *').forEach(t=>t.remove())")
            page.wait_for_timeout(150)
            path = os.path.join(SHOTS, 'dep-%s-%s.png' % (tag, kid))
            page.screenshot(path=path)
            print(path)
            # 미션 카드 스크롤 상태
            page.evaluate("() => { const m=document.querySelector('.kh .mlist'); if (m) m.scrollTop = 130; }")
            page.wait_for_timeout(300)
            page.screenshot(path=os.path.join(SHOTS, 'dep-%s-%s-scroll.png' % (tag, kid)))
            page.evaluate("() => { const m=document.querySelector('.kh .mlist'); if (m) m.scrollTop = 0; }")
            if mobile:
                page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                page.wait_for_timeout(400)
                page.screenshot(path=os.path.join(SHOTS, 'dep-%s-%s-bottom.png' % (tag, kid)))
            ctx.close()
    b.close()

print('ERRORS', len(errors))
for e in errors[:10]:
    print(' ', e)
