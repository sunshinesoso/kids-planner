"""한자 탐험월드 — 2026-12-08 시안 반영 검증 (PC · 모바일)

LD_LIBRARY_PATH=/workspace/.local/chromedeps/lib python3 tests/test_hjworld.py
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import run, create_accounts, login_as, to_account

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = os.path.join(ROOT, 'shots', 'hjworld')
os.makedirs(SHOTS, exist_ok=True)
R = []


def check(name, cond, extra=''):
    R.append((bool(cond), name, extra))
    print(('PASS  ' if cond else 'FAIL  ') + name + (('   [' + str(extra)[:300] + ']') if extra and not cond else ''))


def shot(page, n, full=False):
    page.screenshot(path=os.path.join(SHOTS, n), full_page=full)


def overflow(page):
    return page.evaluate("Math.max(document.documentElement.scrollWidth, document.body.scrollWidth) - window.innerWidth")


def start(page, ident='jihun'):
    create_accounts(page)
    login_as(page, ident)
    page.wait_for_timeout(500)
    page.evaluate("KP.go('hanja')")
    page.wait_for_timeout(700)


def pc_flow(page, base):
    start(page, 'jihun')
    check('PC 새 한자 홈', page.is_visible('.hjw2 .screen'))
    check('PC 상단 메뉴 6개', page.eval_on_selector_all('.hjw2 .menu .m', 'e=>e.length') == 6)
    check('PC 학습월드 메뉴 활성', page.eval_on_selector_all('.hjw2 .menu .m.on span', 'e=>e.map(x=>x.textContent)') == ['학습월드'],
          page.eval_on_selector_all('.hjw2 .menu .m.on span', 'e=>e.map(x=>x.textContent)'))
    check('PC 모바일 탭바 숨김', not page.is_visible('.hjw2 .mtabbar'))
    check('PC 앱 사이드바 없음', not page.is_visible('.app.hjfullapp > .side'))
    check('PC 앱 상단바 없음', not page.is_visible('.app.hjfullapp > .main > .topbar'))
    check('PC 히어로 캐릭터', page.is_visible('.hjw2 .hchar .kp-char'))
    check('PC 팻말 그림', page.eval_on_selector('.hjw2 .htitle img', 'e=>e.complete && e.naturalWidth>0'))
    name = page.evaluate("Store.meta('jihun').name")
    check('PC 이름판에 저장된 이름', name in page.inner_text('.hjw2 .plate'), page.inner_text('.hjw2 .plate'))
    check('PC 레벨 표시', 'Lv.' in page.inner_text('.hjw2 .pt-lv'))
    check('PC 코인·다이아', page.eval_on_selector_all('.hjw2 .w-row', 'e=>e.length') == 2)

    check('PC 카드 3장', page.eval_on_selector_all('.hjw2 .cards > .card', 'e=>e.length') == 3)
    check('PC 카드 사이 횃불 2개', page.eval_on_selector_all('.hjw2 .ftorch', 'e=>e.length') == 2)
    ratio = page.eval_on_selector('.hjw2 .card-main', 'e=>{const r=e.getBoundingClientRect();return r.width/r.height}')
    check('PC 가운데 카드 비율 896/689', abs(ratio - 896 / 689) < 0.02, round(ratio, 4))
    pos = page.evaluate("""() => {
      const q = s => document.querySelector('.hjw2 ' + s).getBoundingClientRect();
      const a = q('.card-today'), b = q('.card-main'), c = q('.card-more');
      return {at:a.top, bt:b.top, ct:c.top, al:a.left, bl:b.left, cl:c.left,
              ah:a.height, bh:b.height, ch:c.height};
    }""")
    check('PC 카드 3열 가로 배치', pos['al'] < pos['bl'] < pos['cl'], pos)
    check('PC 좌우 카드가 가운데보다 낮음', pos['ah'] < pos['bh'] and pos['ch'] < pos['bh'], pos)

    list_len = page.evaluate("(Store.hjDay('jihun').chars||[]).length")
    check('PC 오늘의 한자 줄 수', page.eval_on_selector_all('.hjw2 .ct-row', 'e=>e.length') == min(5, list_len),
          (page.eval_on_selector_all('.hjw2 .ct-row', 'e=>e.length'), list_len))
    check('PC 진행 점 = 한자 수', page.eval_on_selector_all('.hjw2 .mj-dots i', 'e=>e.length') == list_len)
    check('PC 안내 문구', ('오늘은 %d개의 한자를 배워요!' % list_len) in page.inner_text('.hjw2 .ct-sub'),
          page.inner_text('.hjw2 .ct-sub'))

    # ---- 5단계: 2 한자 익히기 ----
    page.click('.hjw2 .mj-steps .st:nth-child(2)')
    page.wait_for_timeout(300)
    check('2단계 획순 판', page.is_visible('.hjw2 .mj-panel .sp-board'))
    check('2단계 획 타일 10개', page.eval_on_selector_all('.hjw2 .mj-panel .tile', 'e=>e.length') == 10,
          page.eval_on_selector_all('.hjw2 .mj-panel .tile', 'e=>e.length'))
    check('2단계 탭 3개', page.eval_on_selector_all('.hjw2 .mj-tabs .tb', 'e=>e.length') == 3)
    shot(page, 'pc-02-한자익히기.png')

    page.click('.hjw2 .mj-tabs .tb[data-tab="info"]')
    page.wait_for_timeout(250)
    inf = page.inner_text('.hjw2 .mj-panel')
    check('기본 정보 판', '헷갈리는 한자' in inf and '총획' in inf, inf[:120])
    chips = page.eval_on_selector_all('.hjw2 .ip-chip', 'els=>els.map(e=>{const r=e.getBoundingClientRect();const p=e.closest(".info-panel").getBoundingClientRect();return r.right<=p.right+1 && r.bottom<=p.bottom+1})')
    check('헷갈리는 한자 칩이 판 안에', all(chips) if chips else True, chips)
    shot(page, 'pc-03-기본정보.png')

    page.click('.hjw2 .mj-tabs .tb[data-tab="word"]')
    page.wait_for_timeout(250)
    check('예문·단어 판', page.eval_on_selector_all('.hjw2 .ip-word', 'e=>e.length') >= 1)
    page.click('.hjw2 .mj-tabs .tb[data-tab="stroke"]')
    page.wait_for_timeout(250)

    page.click('.hjw2 .mj-panel .tile[data-stroke="5"]')
    page.wait_for_timeout(250)
    check('획 타일 눌러 5획', page.inner_text('.hjw2 .sp-num').startswith('5 /'), page.inner_text('.hjw2 .sp-num'))
    page.eval_on_selector('#hjwRange', "e=>{e.value=7; e.dispatchEvent(new Event('input',{bubbles:true}))}")
    page.wait_for_timeout(250)
    check('슬라이더로 7획', page.inner_text('.hjw2 .sp-num').startswith('7 /'), page.inner_text('.hjw2 .sp-num'))
    check('슬라이더 획 타일 강조', page.eval_on_selector_all('.hjw2 .tile.on b', 'e=>e.map(x=>x.textContent)') == ['7'],
          page.eval_on_selector_all('.hjw2 .tile.on b', 'e=>e.map(x=>x.textContent)'))
    before = page.inner_text('.hjw2 .sp-num')
    page.click('.hjw2 .sp-play')
    page.wait_for_timeout(1400)
    check('획순 재생 애니메이션', page.inner_text('.hjw2 .sp-num') != before, (before, page.inner_text('.hjw2 .sp-num')))

    hanja1 = page.inner_text('.hjw2 .mj-hanja')
    page.click('.hjw2 .mj-next')
    page.wait_for_timeout(300)
    hanja2 = page.inner_text('.hjw2 .mj-hanja')
    check('다음 한자로 이동', hanja1 != hanja2, (hanja1, hanja2))
    check('다음 한자 진행 점 이동', page.eval_on_selector_all('.hjw2 .mj-dots i.on', 'e=>e.length') == 1)
    page.click('.hjw2 .mj-prev')
    page.wait_for_timeout(300)
    check('이전 한자로 복귀', page.inner_text('.hjw2 .mj-hanja') == hanja1)

    # ---- 3 종합 퀴즈 ----
    page.click('.hjw2 .mj-steps .st:nth-child(3)')
    page.wait_for_timeout(300)
    check('3단계 퀴즈 보기 4개', page.eval_on_selector_all('.hjw2 .cards .qz-opt', 'e=>e.length') == 4,
          page.eval_on_selector_all('.hjw2 .cards .qz-opt', 'e=>e.length'))
    pick = page.eval_on_selector('.hjw2 .mj-hanja', 'e=>e.textContent')
    answer = page.evaluate("c => HJ.chars[c].e", pick)
    page.eval_on_selector_all('.hjw2 .cards .qz-opt', """(els, ans) => {
      const b = els.find(e => e.dataset.pick === ans) || els[0]; b.click();
    }""", answer)
    page.wait_for_timeout(300)
    check('3단계 퀴즈 채점 표시', '정답' in page.inner_text('.hjw2 .cards .mj-panel'),
          page.inner_text('.hjw2 .cards .mj-panel')[-80:])
    shot(page, 'pc-04-퀴즈.png')
    page.click('.hjw2 .hjw-cta')
    page.wait_for_timeout(500)
    check('전체 퀴즈 화면 열림', page.is_visible('.quiz-card'))
    check('전체 퀴즈는 기존 화면', page.is_visible('.hjworld .hjw-top'))
    page.click('[data-act="hjExitQuiz"]')
    page.wait_for_timeout(400)

    # ---- 4 쓰기 연습 ----
    page.click('.hjw2 .mj-steps .st:nth-child(4)')
    page.wait_for_timeout(300)
    check('4단계 쓰기 캔버스', page.is_visible('.hjw2 .cards .hjw-canvas'))
    bb = page.query_selector('.hjw2 .cards .hjw-canvas').bounding_box()
    page.mouse.move(bb['x'] + bb['width'] * 0.3, bb['y'] + bb['height'] * 0.3)
    page.mouse.down()
    page.mouse.move(bb['x'] + bb['width'] * 0.7, bb['y'] + bb['height'] * 0.7, steps=12)
    page.mouse.up()
    page.click('[data-act="hjwWriteGrade"]')
    page.wait_for_timeout(400)
    check('4단계 채점 결과', '점' in page.inner_text('.hjw2 .wp-msg') or page.is_visible('.hjw2 .done-steps'),
          page.inner_text('.hjw2 .body') if page.query_selector('.hjw2 .body') else '')
    shot(page, 'pc-05-쓰기.png')

    # ---- 5 학습 완료 ----
    page.evaluate("KP.hjWorld.state.manual=true; KP.hjWorld.state.step=5; KP.render()")
    page.wait_for_timeout(300)
    check('5단계 완료 판', page.is_visible('.hjw2 .cards .done-steps'))
    check('5단계 체크 5개', page.eval_on_selector_all('.hjw2 .cards .done-ck', 'e=>e.length') == 5,
          page.eval_on_selector_all('.hjw2 .cards .done-ck', 'e=>e.length'))
    shot(page, 'pc-06-완료.png')

    # ---- 보상·부모 알림 경로 (도감 넣기 → 미션 완료 요청) ----
    page.evaluate("""() => {
      const d = Store.hjDay('jihun'); d.learn = 1; d.quiz = 1; d.write = 1; d.score = 8; d.total = 10;
      Store.hjState('jihun').learned = {}; Store.save({cloud:false});
      KP.render();
    }""")
    page.wait_for_timeout(200)
    page.evaluate("KP.hjWorld.state.manual=true; KP.hjWorld.state.step=5; KP.render()")
    page.wait_for_timeout(200)
    if page.query_selector('[data-act="hjwFinish"]'):
        page.click('[data-act="hjwFinish"]')
        page.wait_for_timeout(500)
    st = page.evaluate("Store.missionState('jihun','hanja') ? Store.missionState('jihun','hanja').state : ''")
    check('도감 넣기 → 부모 승인 요청 생성', st in ('pending', 'done'), st)
    check('도감에 한자 저장', page.evaluate("Object.keys(Store.hjState('jihun').learned).length") >= 1)

    # ---- 추가 학습 6 + 학습 기록 ----
    page.evaluate("KP.ui.hjTab='home'; KP.hjWorld.state.manual=false; KP.render()")
    page.wait_for_timeout(300)
    check('추가 학습 버튼 6개', page.eval_on_selector_all('.hjw2 .more-hit', 'e=>e.length') == 6)
    check('학습 기록 칸', page.is_visible('.hjw2 .more-record'))
    cases = [('review', '[data-act="hjTab"][data-tab="review"]'), ('level', '[data-act="hjTab"][data-tab="level"]'),
             ('dex', '[data-act="hjTab"][data-tab="dex"]'), ('write', '[data-act="hjGoWrite"]'),
             ('game', '[data-act="hjSub"][data-sub="game"]')]
    for feat, back in cases:
        page.evaluate("KP.ui.hjSub=''; KP.go('hanja'); KP.ui.hjTab='home'; KP.render()")
        page.wait_for_timeout(200)
        page.click('.hjw2 .more-hit[data-feat="%s"]' % feat)
        page.wait_for_timeout(450)
        check('추가 학습 %s 이동' % feat, page.is_visible('.hjworld .hjw-top') and not page.is_visible('.hjw2'), feat)
        check('추가 학습 %s 넘침 없음' % feat, overflow(page) <= 0, overflow(page))
    page.evaluate("KP.ui.hjSub=''; KP.go('hanja'); KP.ui.hjTab='home'; KP.render()")
    page.wait_for_timeout(200)
    page.click('.hjw2 .more-hit[data-feat="quiz"]')
    page.wait_for_timeout(450)
    check('추가 학습 문장 퀴즈', page.is_visible('.quiz-card'))
    page.click('[data-act="hjExitQuiz"]')
    page.wait_for_timeout(300)

    # ---- 상단 아이콘·학습 기록 칸 ----
    page.evaluate("KP.ui.hjSub=''; KP.go('hanja'); KP.ui.hjTab='home'; KP.render()")
    page.wait_for_timeout(300)
    page.click('.hjw2 .more-record')
    page.wait_for_timeout(450)
    check('학습 기록 칸 → 나의 성장', page.is_visible('.hjw2') is False and page.evaluate("KP.ui.view") == 'growth',
          page.evaluate("KP.ui.view"))
    page.evaluate("KP.go('hanja')")
    page.wait_for_timeout(300)
    page.click('.hjw2 .tico [data-act="go"][data-view="notifications"]')
    page.wait_for_timeout(450)
    check('알림 아이콘 → 알림', page.evaluate("KP.ui.view") == 'notifications', page.evaluate("KP.ui.view"))
    page.evaluate("KP.go('hanja')")
    page.wait_for_timeout(300)
    page.click('.hjw2 .tico [data-act="kidSettings"]')
    page.wait_for_timeout(400)
    check('설정 아이콘 → 설정 창', page.is_visible('.modal, .cm-wrap, [data-act="cmOk"]'), page.inner_text('.modal')[:60] if page.query_selector('.modal') else '')
    if page.query_selector('[data-act="closeModal"]'):
        page.click('[data-act="closeModal"]')
        page.wait_for_timeout(250)

    page.evaluate("KP.go('hanja')")
    page.wait_for_timeout(300)

    # ---- 기존 한자 화면(급수·도감·모의시험·쓰기) 회귀 ----
    page.evaluate("KP.ui.hjSub=''; KP.go('hanja'); KP.ui.hjTab='level'; KP.render()")
    page.wait_for_timeout(400)
    check('급수 화면 로드맵', page.is_visible('.hj-road'))
    page.click('[data-act="hjStartDiag"]')
    page.wait_for_timeout(400)
    check('급수 진단 퀴즈 시작', page.is_visible('.quiz-card'))
    page.click('[data-act="hjExitQuiz"]')
    page.wait_for_timeout(300)

    page.evaluate("KP.go('hanja'); KP.ui.hjTab='dex'; KP.render()")
    page.wait_for_timeout(400)
    check('도감 한자 타일', page.eval_on_selector_all('.hj-dextile', 'e=>e.length') > 0)
    page.eval_on_selector('.hj-dextile', 'e=>e.click()')
    page.wait_for_timeout(400)
    check('도감에서 한자 카드 열림', page.is_visible('.hj-charcard'))

    page.evaluate("KP.ui.hjChar=null; KP.go('hanja'); KP.ui.hjTab='exam'; KP.render()")
    page.wait_for_timeout(400)
    page.click('[data-act="hjStartExam"]')
    page.wait_for_timeout(400)
    check('모의시험 시작', page.is_visible('.quiz-card'))
    for i in range(14):
        if page.query_selector('.quiz-result'):
            break
        if page.query_selector('#hjExamCanvas'):
            bb2 = page.query_selector('#hjExamCanvas').bounding_box()
            page.mouse.move(bb2['x'] + 10, bb2['y'] + 10)
            page.mouse.down()
            page.mouse.move(bb2['x'] + 60, bb2['y'] + 60, steps=6)
            page.mouse.up()
            page.click('[data-act="hjExamShow"]')
            page.wait_for_timeout(120)
        elif page.query_selector('[data-act="hjPick"]'):
            page.click('[data-act="hjPick"][data-i="0"]')
            page.wait_for_timeout(100)
        page.click('[data-act="hjNext"]')
        page.wait_for_timeout(100)
    check('모의시험 결과', page.is_visible('.quiz-result'))
    page.click('[data-act="hjExitQuiz"]')
    page.wait_for_timeout(300)

    page.evaluate("KP.go('hanja'); KP.ui.hjTab='write'; KP.render()")
    page.wait_for_timeout(400)
    check('쓰기 화면 캔버스', page.is_visible('#hjCanvas'))
    bb3 = page.query_selector('#hjCanvas').bounding_box()
    page.mouse.move(bb3['x'] + bb3['width'] * 0.3, bb3['y'] + bb3['height'] * 0.3)
    page.mouse.down()
    page.mouse.move(bb3['x'] + bb3['width'] * 0.7, bb3['y'] + bb3['height'] * 0.7, steps=10)
    page.mouse.up()
    page.click('[data-act="hjGrade"]')
    page.wait_for_timeout(300)
    check('쓰기 채점', '점' in page.inner_text('#hjScoreBox'), page.inner_text('#hjScoreBox'))

    # ---- 다른 화면 회귀 ----
    for v, sel in [('home', '.kh'), ('learn', '.unit-grid'), ('schedule', '.timeline'),
                   ('missions', '.mlist, .miss-list'), ('shop', '.shop-grid, .shopcard'), ('character', '.char-stage, .kc-stage')]:
        page.evaluate("KP.go('%s')" % v)
        page.wait_for_timeout(350)
        check('회귀 %s 화면' % v, page.evaluate("document.querySelector('.page') && document.querySelector('.page').textContent.length > 40"))
        check('회귀 %s 넘침 없음' % v, overflow(page) <= 0, overflow(page))
    shot(page, 'pc-home.png')
    check('PC 넘침 없음', overflow(page) <= 0, overflow(page))


def mobile_flow(page, base):
    start(page, 'daon')
    check('모바일 새 한자 홈', page.is_visible('.hjw2 .screen'))
    check('모바일 상단 메뉴 숨김', not page.is_visible('.hjw2 .menu'))
    check('모바일 하단 탭바 고정', page.eval_on_selector('.hjw2 .mtabbar', 'e=>getComputedStyle(e).position') == 'fixed')
    tab = page.eval_on_selector('.hjw2 .mtabbar', 'e=>{const r=e.getBoundingClientRect();return {b:r.bottom, h:innerHeight}}')
    check('모바일 탭바가 화면 아래에 붙음', abs(tab['b'] - tab['h']) <= 1, tab)
    check('모바일 탭 6개', page.eval_on_selector_all('.hjw2 .mtabbar .mt', 'e=>e.length') == 6)
    check('모바일 학습월드 활성', page.eval_on_selector_all('.hjw2 .mtabbar .mt.on span', 'e=>e.map(x=>x.textContent)') == ['학습월드'])
    check('모바일 팻말이 히어로 안 가운데', page.eval_on_selector('.hjw2 .m-banner', """e=>{
      const r=e.getBoundingClientRect(), h=e.closest('.hero').getBoundingClientRect();
      return Math.abs((r.left+r.right)/2 - (h.left+h.right)/2) < 3;
    }"""))
    check('모바일 이름 바', page.evaluate("Store.meta('daon').name") in page.inner_text('.hjw2 .m-bar'))
    order = page.eval_on_selector_all('.hjw2 .mcards > section', 'els=>els.map(e=>e.className)')
    check('모바일 카드 순서', order[0].find('m-steps') >= 0 and order[1].find('m-today') >= 0 and order[2].find('m-mainc') >= 0 and order[3].find('m-more') >= 0, order)
    list_len = page.evaluate("(Store.hjDay('daon').chars||[]).length")
    check('모바일 한자 칩 = 오늘 한자 수', page.eval_on_selector_all('.hjw2 .mt-chip', 'e=>e.length') == list_len)
    check('모바일 단계 알약 5개', page.eval_on_selector_all('.hjw2 .ms', 'e=>e.length') == 5)
    shot(page, 'mb-01-홈.png')

    page.click('.hjw2 .ms:nth-child(2)')
    page.wait_for_timeout(300)
    check('모바일 획순 판', page.is_visible('.hjw2 .mm-board'))
    check('모바일 획 타일 10개', page.eval_on_selector_all('.hjw2 .mm-tile', 'e=>e.length') == 10,
          page.eval_on_selector_all('.hjw2 .mm-tile', 'e=>e.length'))
    shot(page, 'mb-02-한자익히기.png')
    page.click('.hjw2 .mm-tabs [data-tab="info"]')
    page.wait_for_timeout(250)
    check('모바일 기본 정보', '부수' in page.inner_text('.hjw2 .mm-info'))
    page.click('.hjw2 .mm-tabs [data-tab="word"]')
    page.wait_for_timeout(250)
    check('모바일 예문·단어', page.eval_on_selector_all('.hjw2 .mm-word', 'e=>e.length') >= 1)
    page.click('.hjw2 .mm-tabs [data-tab="stroke"]')
    page.wait_for_timeout(200)
    page.click('.hjw2 .mm-tile[data-stroke="3"]')
    page.wait_for_timeout(250)
    check('모바일 획 이동', page.inner_text('.hjw2 .mm-board .num').startswith('3 /'), page.inner_text('.hjw2 .mm-board .num'))
    h1 = page.inner_text('.hjw2 .mm-box .hz')
    page.click('.hjw2 .mcards [data-act="hjwNext"]')
    page.wait_for_timeout(300)
    check('모바일 다음 한자', page.inner_text('.hjw2 .mm-box .hz') != h1)

    page.click('.hjw2 .ms:nth-child(3)')
    page.wait_for_timeout(300)
    check('모바일 3단계 퀴즈', page.eval_on_selector_all('.hjw2 .mcards .qz-opt', 'e=>e.length') == 4)
    shot(page, 'mb-03-퀴즈.png')
    page.click('.hjw2 .ms:nth-child(4)')
    page.wait_for_timeout(300)
    check('모바일 4단계 쓰기 캔버스', page.is_visible('.hjw2 .mcards .hjw-canvas'))
    bb = page.query_selector('.hjw2 .mcards .hjw-canvas').bounding_box()
    page.touchscreen.tap(bb['x'] + bb['width'] / 2, bb['y'] + bb['height'] / 2)
    shot(page, 'mb-04-쓰기.png')
    page.click('.hjw2 .ms:nth-child(5)')
    page.wait_for_timeout(300)
    check('모바일 5단계 완료', page.is_visible('.hjw2 .mcards .done-steps'))
    shot(page, 'mb-05-완료.png')

    # 마지막 카드가 하단 탭바에 가리지 않는지 (문서 끝까지 스크롤)
    page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
    page.wait_for_timeout(400)
    last = page.eval_on_selector('.hjw2 .m-more', 'e=>e.getBoundingClientRect().bottom')
    bar = page.eval_on_selector('.hjw2 .mtabbar', 'e=>e.getBoundingClientRect().top')
    check('마지막 카드가 탭바 위', last <= bar + 1, (last, bar))
    shot(page, 'mb-06-아래.png')

    check('모바일 넘침 없음', overflow(page) <= 0, overflow(page))

    # 추가 학습 → 복습 화면, 다시 홈
    page.evaluate("window.scrollTo(0,0); KP.ui.hjSub=''; KP.go('hanja'); KP.ui.hjTab='home'; KP.render()")
    page.wait_for_timeout(300)
    page.click('.hjw2 .m-more-grid [data-feat="review"]')
    page.wait_for_timeout(450)
    check('모바일 복습 이동', page.is_visible('.hjworld .hjw-top'))
    check('모바일 복습 넘침 없음', overflow(page) <= 0, overflow(page))
    page.click('[data-act="hjTab"][data-tab="home"]')
    page.wait_for_timeout(400)
    check('복습에서 한자 홈 복귀', page.is_visible('.hjw2'))

    page.evaluate("KP.go('home')")
    page.wait_for_timeout(400)
    check('모바일 아이 홈 회귀', page.is_visible('.kh'))
    check('모바일 홈 넘침 없음', overflow(page) <= 0, overflow(page))


def e2e_flow(page, base):
    """오늘 학습 5단계를 실제로 끝까지 — 보상 지급·부모 알림까지"""
    start(page, 'jihun')
    check('처음엔 1단계', page.eval_on_selector('.hjw2 .cards .mj-steps .st.now .st-pill', 'e=>e.textContent') == '오늘의 한자')
    page.click('.hjw2 .cards .hjw-cta')          # 한자 익히기 시작
    page.wait_for_timeout(300)
    check('한자 익히기로 이동', page.eval_on_selector('.hjw2 .cards .mj-steps .st.now .st-pill', 'e=>e.textContent') == '한자 익히기')
    page.click('.hjw2 .cards .mj-steps .st:nth-child(3)')
    page.wait_for_timeout(400)
    check('3단계로 넘어가면 오늘 한자 익힘 기록', page.evaluate("Store.hjDay('jihun').learn") == 1)
    page.click('.hjw2 .cards .hjw-cta')          # 전체 퀴즈
    page.wait_for_timeout(500)
    check('전체 퀴즈 10문제', page.evaluate("KP.hjq && KP.hjq.questions.length") == 10)
    for i in range(20):
        if page.query_selector('.quiz-result'):
            break
        if page.query_selector('#hjExamCanvas'):
            bb = page.query_selector('#hjExamCanvas').bounding_box()
            page.mouse.move(bb['x'] + 10, bb['y'] + 10)
            page.mouse.down()
            page.mouse.move(bb['x'] + 70, bb['y'] + 70, steps=6)
            page.mouse.up()
            page.click('[data-act="hjExamShow"]')
            page.wait_for_timeout(100)
        elif page.query_selector('[data-act="hjPick"]'):
            ans = page.evaluate("()=>{const q=KP.hjq;return q.questions[q.idx].answer}")
            page.click('[data-act="hjPick"][data-i="%d"]' % ans)
            page.wait_for_timeout(100)
        page.click('[data-act="hjNext"]')
        page.wait_for_timeout(100)
    check('퀴즈 결과 화면', page.is_visible('.quiz-result'))
    page.click('[data-act="hjExitQuiz"]')
    page.wait_for_timeout(500)
    check('퀴즈 기록 저장', page.evaluate("Store.hjDay('jihun').quiz") == 1)
    check('퀴즈 뒤 한자 홈 복귀', page.is_visible('.hjw2'))
    page.click('.hjw2 .cards .mj-steps .st:nth-child(4)')
    page.wait_for_timeout(300)
    page.click('[data-act="hjwWriteShow"]')      # 정답 보기 = 쓰기 완료 기록
    page.wait_for_timeout(500)
    check('쓰기 완료 기록', page.evaluate("Store.hjDay('jihun').write") == 1)
    check('완료 단계로 이동', page.evaluate("KP.hjWorld.state.step") == 5)
    page.click('.hjw2 .cards [data-act="hjwFinish"]')
    page.wait_for_timeout(600)
    check('도감 넣기 기록', page.evaluate("Store.hjDay('jihun').add") == 1)
    check('오늘 퀘스트 모두 완료', page.evaluate("Store.hjQuests('jihun').all"))
    check('한자 미션 보상 지급', page.evaluate("Store.missionState('jihun','hanja').state") in ('done', 'auto'))
    notif = page.evaluate("JSON.stringify(Store.state.notifications.filter(n=>n.forChild==='jihun'||n.childId==='jihun').map(n=>n.text))")
    check('부모 알림 기록', '한자' in notif, notif[:200])
    check('포인트 지급', page.evaluate("Store.child('jihun').p") > 0)
    shot(page, 'pc-07-5단계완료.png')
    check('e2e 넘침 없음', overflow(page) <= 0, overflow(page))


if __name__ == '__main__':
    only = sys.argv[1] if len(sys.argv) > 1 else 'all'
    ua = 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1'
    if only in ('all', 'pc'):
        errs = run(pc_flow, width=1440, height=900)
        print('\n=== PC 콘솔 오류', len(errs), '건 ===')
        for e in errs[:20]:
            print('  ', e)
        check('PC 콘솔 오류 0', len(errs) == 0, errs[:3])
    if only in ('all', 'e2e'):
        errs = run(e2e_flow, width=1440, height=900)
        print('\n=== 5단계 콘솔 오류', len(errs), '건 ===')
        for e in errs[:20]:
            print('  ', e)
        check('5단계 콘솔 오류 0', len(errs) == 0, errs[:3])
    if only in ('all', 'mb'):
        errs = run(mobile_flow, width=390, height=844, mobile=True, user_agent=ua)
        print('\n=== 모바일 콘솔 오류', len(errs), '건 ===')
        for e in errs[:20]:
            print('  ', e)
        check('모바일 콘솔 오류 0', len(errs) == 0, errs[:3])
    ok = sum(1 for r in R if r[0])
    print('\n%d / %d 통과' % (ok, len(R)))
    for r in R:
        if not r[0]:
            print('  FAIL', r[1], r[2])
