"""페이지 배경(사용자 제공 풍경) · 하단 탭 제거 · 상단 메뉴 이동 검증"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import run, create_accounts, login_as

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = []


def check(name, cond, extra=''):
    R.append((bool(cond), name, extra))
    print(('PASS  ' if cond else 'FAIL  ') + name + (('   [' + str(extra) + ']') if extra and not cond else ''))


def base_checks(page, tag):
    info = page.evaluate("""() => {
      const kh = document.querySelector('.kh');
      const cs = getComputedStyle(kh);
      const stage = document.querySelector('.kh .stage').getBoundingClientRect();
      const cards = document.querySelector('.khcards').getBoundingClientRect();
      return {bg: cs.backgroundImage, repeat: cs.backgroundRepeat, khH: kh.getBoundingClientRect().height,
              stageH: stage.height, cardsTop: cards.top, pageH: document.body.scrollHeight,
              tabbar: document.querySelectorAll('.tabbar').length,
              stageBg: getComputedStyle(document.querySelector('.kh .stage')).backgroundImage};
    }""")
    check('%s 풍경 배경 적용' % tag, 'bg-page-field.jpg' in info['bg'], info['bg'][:120])
    check('%s 잔디 타일 세로 반복' % tag, 'repeat-y' in info['repeat'], info['repeat'])
    check('%s 히어로는 배경을 비움' % tag, info['stageBg'] == 'none', info['stageBg'])
    check('%s 카드는 히어로 아래에서 시작' % tag, info['cardsTop'] >= info['stageH'] - 1,
          (info['cardsTop'], info['stageH']))
    check('%s 배경이 페이지 끝까지' % tag, info['khH'] >= info['pageH'] - 2, (info['khH'], info['pageH']))
    check('%s 아이 하단 탭 없음' % tag, info['tabbar'] == 0, info['tabbar'])
    return info


def flows_pc(page, base):
    create_accounts(page)
    login_as(page, 'jihun'); page.wait_for_timeout(600)
    info = base_checks(page, 'PC')
    # 집이 카드에 가리지 않는지: 히어로 높이가 배경 집 아래끝(약 29% 지점)보다 큰지
    img_h = page.evaluate("""() => { const w = document.querySelector('.kh').clientWidth;
        return w * 800 / 1672; }""")
    house_bottom = img_h * 0.6125 - 40
    check('PC 히어로가 집 아래끝보다 아래', info['stageH'] >= house_bottom, (info['stageH'], house_bottom))
    # 상단 메뉴로 모든 화면 이동
    for label, view in [('학습월드', 'learn'), ('미션', 'missions'), ('일정', 'schedule'),
                        ('교재', 'books'), ('보상상점', 'shop')]:
        page.click('.kh .menu button:has-text("%s")' % label)
        page.wait_for_timeout(220)
        check('상단 메뉴 %s → %s' % (label, view), page.evaluate('KP.ui.view') == view,
              page.evaluate('KP.ui.view'))
        page.evaluate("KP.go('home')"); page.wait_for_timeout(180)
    # 홈 카드·아이콘으로 나머지 화면
    for sel, view, name in [('.kh .hchar', 'character', '캐릭터'),
                            ('.kh .q:has-text("학습 기록")', 'growth', '학습 기록'),
                            ('.kh .q:has-text("게임 시간")', 'game', '게임 시간'),
                            ('.kh .ktop [data-act="go"][data-view="notifications"]', 'notifications', '알림'),
                            ('.kh .world:has-text("한자 탐험월드")', 'hanja', '한자 월드')]:
        page.click(sel); page.wait_for_timeout(280)
        check('홈에서 %s 이동' % name, page.evaluate('KP.ui.view') == view, page.evaluate('KP.ui.view'))
        page.evaluate("KP.go('home')"); page.wait_for_timeout(180)


def flows_mb(page, base):
    create_accounts(page)
    login_as(page, 'jihun'); page.wait_for_timeout(600)
    info = base_checks(page, '모바일')
    check('모바일 페이지가 세로로 길다', info['pageH'] > 1200, info['pageH'])


errs1 = run(flows_pc, width=1440, height=950)
print('PC ERRORS', len(errs1), errs1[:3])
errs2 = run(flows_mb, width=390, height=844, mobile=True,
            user_agent='Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Mobile Safari/537.36')
print('MO ERRORS', len(errs2), errs2[:3])
ok = sum(1 for c, _, _ in R if c)
print('%d/%d 통과' % (ok, len(R)))
sys.exit(0 if ok == len(R) and not errs1 and not errs2 else 1)
