"""최종 확인용 캡쳐 — 시안과 같은 데이터(미션 7개·일정·완료 상태)로 채워 PC/태블릿/모바일을 찍는다."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tests'))
from harness import run, create_accounts, login_as, logout

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = os.path.join(ROOT, 'shots')
os.makedirs(SHOTS, exist_ok=True)

SEED = """() => {
  KP.ui.schedMode = 'vacation';
  const extra = [
    {title:'도요새 학습지 1장', target:'매일 1장', icon:'📘', p:30, xp:10, id:'doyo2'},
    {title:'줄넘기 100개', target:'매일', icon:'🏃', p:15, xp:10, id:'jump'},
    {title:'일기 쓰기', target:'매일', icon:'📔', p:20, xp:10, id:'diary2'},
    {title:'방 정리하기', target:'매일', icon:'🧹', p:20, xp:10, id:'tidy2'}
  ];
  const ids = Store.missions('jihun').map(m => m.id);
  extra.forEach(m => { if (ids.indexOf(m.id) < 0) Store.addMission('jihun', m); });
  const ms = Store.missions('jihun');
  ms.slice(0, 3).forEach(m => Store.setMissionState('jihun', m.id, 'done'));
  const c = Store.child('jihun');
  c.level = 12; c.xp = 1020; c.p = 2430;
  /* 오늘 일정 3개 완료 */
  const blocks = KP.schedDay('jihun', new Date().getDay()).filter(b => b.time);
  blocks.slice(0, 2).forEach(b => { if (b.missionId) Store.setMissionState('jihun', b.missionId, 'done'); });
  Store.save({cloud:false});
  KP.render();
}"""

SEED_DAON = SEED.replace("'jihun'", "'daon'").replace("c.level = 12; c.xp = 1020; c.p = 2430;",
                                                     "c.level = 6; c.xp = 1224; c.p = 1180;")


def shot(page, name, full=True):
    page.screenshot(path=os.path.join(SHOTS, name), full_page=full)
    print('shot', name)


def measure(page, tag):
    data = page.evaluate("""() => {
      const box = sel => [...document.querySelectorAll(sel)].map(e => {
        const r = e.getBoundingClientRect();
        const t = e.querySelector('span') || e;
        const rg = document.createRange(); rg.selectNodeContents(t);
        const tw = rg.getBoundingClientRect().width;
        return {l: Math.round(r.left), r: Math.round(r.right), w: Math.round(r.width),
                textW: Math.round(tw), fit: r.left >= -0.5 && r.right <= innerWidth + 0.5 && tw <= r.width - 8};
      });
      const m = document.querySelector('.kh .mlist');
      return {
        overflow: Math.max(document.documentElement.scrollWidth - innerWidth, 0),
        menu: box('.kh .menu button'), quad: box('.kh .q'),
        mission: m ? {ch: m.clientHeight, sh: m.scrollHeight} : null,
        dogBg: getComputedStyle(document.querySelector('.kh .stage')).backgroundImage,
        char: (() => { const c = document.querySelector('.kh .hchar'); const r = c.getBoundingClientRect();
                       return {top: Math.round(r.top), bottom: Math.round(r.bottom), h: Math.round(r.height)}; })()
      };
    }""")
    print(tag, data)


def flows(page, base, tag, kid):
    create_accounts(page)
    login_as(page, kid)
    page.wait_for_timeout(300)
    page.evaluate(SEED if kid == 'jihun' else SEED_DAON)
    page.wait_for_timeout(500)
    measure(page, tag + '-' + kid)
    shot(page, 'final-%s-%s.png' % (tag, kid))
    # 미션 카드 스크롤 아래로
    page.evaluate("""() => { const m=document.querySelector('.kh .mlist'); if (m) m.scrollTop = 140; }""")
    page.wait_for_timeout(250)
    shot(page, 'final-%s-%s-scrolled.png' % (tag, kid))
    page.evaluate("""() => { const m=document.querySelector('.kh .mlist'); if (m) m.scrollTop = 0; }""")


for w, h, tag, mobile in [(1440, 950, 'pc', False), (1023, 900, 'tab', False), (390, 844, 'mb', True)]:
    for kid in ('jihun', 'daon'):
        errs = run(lambda page, base: flows(page, base, tag, kid), width=w, height=h, mobile=mobile,
                   user_agent=('Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Mobile Safari/537.36' if mobile else None))
        bad = [e for e in errs if 'favicon' not in e]
        print(tag, kid, 'ERRORS', len(bad))
        for e in bad[:8]:
            print('   ', e)
