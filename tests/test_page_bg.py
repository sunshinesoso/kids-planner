"""페이지 배경(사용자 제공 풍경) · 집 위치 · 하단 돌담 · 집 앞 강아지/오리 · 하단 탭 제거 검증

v1.7.2:
- 집을 왼쪽으로 옮겨(배경 이미지 안에서 68px) 오른쪽 위 P/XP 박스가 현관 계단을 가리지 않는다.
- 석조 바닥 띠(돌담)는 화면에 고정되지 않고 페이지 맨 아래에 붙어 카드에 가리지 않는다.
- 집 앞 강아지·오리는 장식 레이어(클릭·스크린리더 대상 아님)이고 UI 와 겹치지 않는다.
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import run, create_accounts, login_as

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = []

SRC_W = 1672          # 원본 풍경 가로(px)
SHIFT = 0             # v1.7.3: 그림 안에서 옮기지 않는다(반사 복제 없음) — 확대·정렬은 CSS
STAIRS = (1304, 420, 1437, 530)   # 현관 계단(원본 좌표)
FIELD = os.path.join(ROOT, 'img', 'bg-page-field.jpg')


def check(name, cond, extra=''):
    R.append((bool(cond), name, extra))
    print(('PASS  ' if cond else 'FAIL  ') + name + (('   [' + str(extra) + ']') if extra and not cond else ''))


def inter(a, b):
    if not a or not b:
        return None
    x = min(a['right'], b['right']) - max(a['x'], b['x'])
    y = min(a['bottom'], b['bottom']) - max(a['y'], b['y'])
    if x > 0 and y > 0:
        return (round(x, 1), round(y, 1))
    return None


def measure(page):
    return page.evaluate("""() => {
      const kh = document.querySelector('.kh');
      const cs = getComputedStyle(kh);
      const r = (el) => { if (!el) return null; const b = el.getBoundingClientRect();
        return {x: b.x, y: b.y, width: b.width, height: b.height, bottom: b.bottom, right: b.right}; };
      const g = document.querySelector('.khground');
      const st = document.querySelector('.kh .stage');
      // 배경 그림이 화면에서 차지하는 위치 (background-position 의 %/px 계산)
      const bs = cs.backgroundSize.split(',')[0].trim();
      const bp = cs.backgroundPosition.split(',')[0].trim();
      const W = kh.clientWidth, H = kh.clientHeight;
      const fieldW = parseFloat(bs) ? W * parseFloat(bs) / 100 : W;   // "100% auto"
      const offX = bp.indexOf('%') >= 0 ? (W - fieldW) * parseFloat(bp) / 100 : parseFloat(bp);
      return {
        pageH: document.body.scrollHeight, khH: H, vh: innerHeight,
        bg: cs.backgroundImage, repeat: cs.backgroundRepeat, pad: cs.paddingBottom,
        stage: r(st), stageBg: getComputedStyle(st).backgroundImage,
        cards: r(document.querySelector('.khcards')),
        row4: r(document.querySelector('.kh .row4')),
        ground: r(g), groundPos: g ? getComputedStyle(g).position : null,
        groundBg: g ? getComputedStyle(g).backgroundImage : null,
        groundH: g ? g.getBoundingClientRect().height : 0,
        pts: r(document.querySelector('.kh .pts')),
        plate: r(document.querySelector('.kh .plate')),
        xp: r(document.querySelector('.kh .xp')),
        pets: [...document.querySelectorAll('.kh .pets img')].map(e => ({
          cls: e.className, alt: e.getAttribute('alt'), pe: getComputedStyle(e).pointerEvents,
          ...r(e) })),
        petsWrapPe: document.querySelector('.kh .pets') ? getComputedStyle(document.querySelector('.kh .pets')).pointerEvents : null,
        petsDisplay: document.querySelector('.kh .pets') ? getComputedStyle(document.querySelector('.kh .pets')).display : null,
        tabbar: document.querySelectorAll('.tabbar').length,
        fieldW: fieldW, offX: offX, W: W,
      };
    }""")


def stage_checks(page, tag, info):
    check('%s 풍경 배경 적용' % tag, 'bg-page-field.jpg' in info['bg'], info['bg'][:120])
    check('%s 잔디 타일 세로 반복' % tag, 'repeat-y' in info['repeat'], info['repeat'])
    check('%s 히어로는 배경을 비움' % tag, info['stageBg'] == 'none', info['stageBg'])
    check('%s 카드는 히어로 아래에서 시작' % tag, info['cards']['y'] >= info['stage']['bottom'] - 1,
          (info['cards']['y'], info['stage']['bottom']))
    check('%s 배경이 페이지 끝까지' % tag, info['khH'] >= info['pageH'] - 2, (info['khH'], info['pageH']))
    check('%s 아이 하단 탭 없음' % tag, info['tabbar'] == 0, info['tabbar'])

    # --- 돌담(석조 바닥 띠): 카드에 가리지 않고 페이지 맨 아래에 보인다 ---
    g = info['ground']
    check('%s 돌담은 페이지 흐름에 붙음(fixed 아님)' % tag, info['groundPos'] == 'absolute', info['groundPos'])
    check('%s 돌담 무늬는 bg-page-path' % tag, 'bg-page-path.jpg' in (info['groundBg'] or ''), info['groundBg'])
    check('%s 돌담이 카드 줄 아래에서 시작' % tag, g['y'] >= info['row4']['bottom'] - 0.5,
          (round(g['y'], 1), round(info['row4']['bottom'], 1)))
    check('%s 돌담이 페이지 맨 아래까지' % tag, abs(g['bottom'] - info['khH']) <= 1.5, (g['bottom'], info['khH']))
    check('%s 돌담 높이가 보임(>=40px)' % tag, info['groundH'] >= 40, info['groundH'])
    gap = g['y'] - info['row4']['bottom']
    check('%s 카드와 돌담 사이 잔디 여백 40px 이상' % tag, gap >= 40, round(gap, 1))

    # --- 집(현관 계단)이 P/XP 박스·이름판·경험치 바와 겹치지 않는다 ---
    s = info['stage']
    scale = info['fieldW'] / SRC_W
    yoff = info['_yoff']
    hx0 = s['x'] + info['offX'] + (STAIRS[0] - SHIFT) * scale
    hx1 = s['x'] + info['offX'] + (STAIRS[2] - SHIFT) * scale
    hy0 = s['y'] + yoff + STAIRS[1] * scale
    hy1 = s['y'] + yoff + STAIRS[3] * scale
    stairs = {'x': hx0, 'y': hy0, 'right': hx1, 'bottom': hy1, 'width': hx1 - hx0, 'height': hy1 - hy0}
    # 동물이 현관 계단과 겹치지 않는지 (건너뛰기 없음 — 모든 폭)
    ovp = [inter(p, stairs) for p in info['pets']] if info['pets'] else []
    check('%s 동물 ↔ 현관 계단 겹침 없음' % tag, all(o is None for o in ovp), ovp)
    strict = tag != '모바일390'   # 모바일은 이름판이 집 아래쪽에 겹치는 기존 구성을 그대로 둔다
    for name in (('pts', 'plate', 'xp') if strict else ('pts',)):
        ov = inter(stairs, info[name])
        check('%s 현관 계단 ↔ %s 겹침 없음' % (tag, name), ov is None,
              ((round(hx0), round(hy0), round(hx1), round(hy1)),
               info[name] and (round(info[name]['x']), round(info[name]['y']),
                               round(info[name]['right']), round(info[name]['bottom']))))
    # 집 아래끝(마당)까지 히어로가 덮는지 (집이 잘리지 않음)
    house_bottom = s['y'] + yoff + 560 * scale
    check('%s 히어로가 집 마당까지 보임' % tag, s['bottom'] >= house_bottom - 1, (round(s['bottom']), round(house_bottom)))

    # --- 강아지·오리 ---
    pets = info['pets']
    if tag == '모바일390':
        check('모바일390 동물 숨김', not pets or all(p['width'] < 1 or p['height'] < 1 for p in pets)
              or info.get('petsDisplay') == 'none', (info.get('petsDisplay'), [(p['width'], p['height']) for p in pets]))
    check('%s 집 앞 강아지·오리 2마리' % tag, len(pets) == 2 and [p['cls'] for p in pets] == ['dog', 'duck'],
          [p['cls'] for p in pets])
    check('%s 펫은 클릭 대상 아님' % tag, info['petsWrapPe'] == 'none' and all(p['pe'] == 'none' for p in pets),
          (info['petsWrapPe'], [p['pe'] for p in pets]))
    check('%s 펫 alt 비움(스크린리더 제외)' % tag, all(p['alt'] == '' for p in pets), [p['alt'] for p in pets])
    if len(pets) == 2 and pets[0]['height'] > 1:
        dog, duck = pets
        check('%s 강아지가 오리보다 큼' % tag, dog['height'] > duck['height'] + 2, (dog['height'], duck['height']))
        check('%s 펫이 히어로 안에 있음' % tag,
              all(p['y'] >= s['y'] - 1 and p['bottom'] <= s['bottom'] + 0.5 for p in pets),
              [(round(p['y']), round(p['bottom'])) for p in pets])
        for name in ('pts', 'plate', 'xp'):
            ov = [inter(p, info[name]) for p in pets]
            check('%s 펫 ↔ %s 겹침 없음' % (tag, name), all(o is None for o in ov), ov)
        ovc = [inter(p, info['cards']) for p in pets]
        check('%s 펫 ↔ 카드 겹침 없음' % tag, all(o is None for o in ovc), ovc)
    return stairs


def mirror_dup_check():
    """배경 오른쪽 끝이 '같은 그림을 좌우 반사해 채운' 흔적이 없는지(픽셀 검사).
    v1.7.2 는 오른쪽 68px(2배 해상도 136px)을 바로 안쪽 띠의 반사로 채워 집이 한 번 더 보였다."""
    from PIL import Image
    import numpy as np
    im = np.asarray(Image.open(FIELD).convert('RGB')).astype(int)
    n = 136                       # 68px × 2배 해상도
    right = im[:, im.shape[1] - n:im.shape[1]]
    inner = im[:, im.shape[1] - 2 * n:im.shape[1] - n][:, ::-1]
    same = (np.abs(right - inner).max(axis=2) <= 3).mean()
    check('오른쪽 끝 반사 복제 없음(픽셀 일치 %.1f%%)' % (same * 100), same < 0.6, '%.3f' % same)


def flows_pc(page, base):
    create_accounts(page)
    login_as(page, 'jihun'); page.wait_for_timeout(600)
    info = measure(page)
    info['_yoff'] = page.evaluate("""() => {
        const bp = getComputedStyle(document.querySelector('.kh')).backgroundPosition.split(',')[0].trim();
        // '50% -40px' → y 는 -40px, '100% 95px' → 95px
        const parts = bp.split(/\\s+/);
        const y = parts[1] || '0px';
        return parseFloat(y);
    }""")
    stage_checks(page, 'PC1440', info)
    # 상단 메뉴로 모든 화면 이동
    for label, view in [('학습월드', 'learn'), ('미션', 'missions'), ('일정', 'schedule'),
                        ('교재', 'books'), ('보상상점', 'shop')]:
        page.click('.kh .menu button:has-text("%s")' % label)
        page.wait_for_timeout(220)
        check('상단 메뉴 %s → %s' % (label, view), page.evaluate('KP.ui.view') == view,
              page.evaluate('KP.ui.view'))
        page.evaluate("KP.go('home')"); page.wait_for_timeout(180)
    for sel, view, name in [('.kh .adv-hero-bust .kp-char', 'character', '캐릭터'),
                            ('.kh .q:has-text("학습 기록")', 'growth', '학습 기록'),
                            ('.kh .q:has-text("게임 시간")', 'game', '게임 시간'),
                            ('.kh .ktop [data-act="go"][data-view="notifications"]', 'notifications', '알림'),
                            ('.kh .world:has-text("한자 탐험월드")', 'hanja', '한자 월드')]:
        page.click(sel); page.wait_for_timeout(280)
        check('홈에서 %s 이동' % name, page.evaluate('KP.ui.view') == view, page.evaluate('KP.ui.view'))
        page.evaluate("KP.go('home')"); page.wait_for_timeout(180)
    # 스크롤 끝에서도 돌담이 보이는지 (화면 캡처)
    page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
    page.wait_for_timeout(350)
    vis = page.evaluate("""() => { const g = document.querySelector('.khground').getBoundingClientRect();
        return {top: g.top, bottom: g.bottom, vh: innerHeight}; }""")
    check('PC1440 맨 아래로 스크롤하면 돌담이 화면 안', vis['top'] < vis['vh'] - 20 and vis['bottom'] <= vis['vh'] + 1, vis)


def flows_mb(page, base):
    create_accounts(page)
    login_as(page, 'jihun'); page.wait_for_timeout(700)
    info = measure(page)
    info['_yoff'] = page.evaluate("""() => {
        const bp = getComputedStyle(document.querySelector('.kh')).backgroundPosition.split(',')[0].trim();
        const parts = bp.split(/\\s+/);
        return parseFloat(parts[1] || '0px');
    }""")
    tag = '모바일390' if info['W'] < 600 else ('태블릿%d' % info['W'])
    stage_checks(page, tag, info)
    page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
    page.wait_for_timeout(350)
    vis = page.evaluate("""() => { const g = document.querySelector('.khground').getBoundingClientRect();
        return {top: g.top, bottom: g.bottom, vh: innerHeight}; }""")
    check('%s 맨 아래로 스크롤하면 돌담이 화면 안' % tag, vis['top'] < vis['vh'] - 20 and vis['bottom'] <= vis['vh'] + 1, vis)


mirror_dup_check()
errs1 = run(flows_pc, width=1440, height=950)
print('PC ERRORS', len(errs1), errs1[:3])
errs3 = run(flows_mb, width=1023, height=900)
print('TAB ERRORS', len(errs3), errs3[:3])
errs2 = run(flows_mb, width=390, height=844, mobile=True,
            user_agent='Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Mobile Safari/537.36')
print('MO ERRORS', len(errs2), errs2[:3])
ok = sum(1 for c, _, _ in R if c)
print('%d/%d 통과' % (ok, len(R)))
sys.exit(0 if ok == len(R) and not errs1 and not errs2 and not errs3 else 1)
