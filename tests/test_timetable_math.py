"""학기 중 시간표 + 세로 분수 검증 (데스크톱)

- 지훈·다온 학기 중 시간표(월~금)가 데이터대로 보이는지
- 부모 일정 관리에서 학기 중/방학 전환·시간 수정이 되는지
- 문제·보기·해설·오답노트의 분수가 세로 분수(.frac)로 그려지는지
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import run, create_accounts, login_as, to_account

SHOTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'shots')
os.makedirs(SHOTS, exist_ok=True)

FAILS = []

def shot(page, name, full=False):
    page.screenshot(path=os.path.join(SHOTS, name), full_page=full)

def check(label, cond, extra=''):
    if cond:
        print('PASS', label)
    else:
        print('FAIL', label, '|', str(extra)[:400])
        FAILS.append(label)

def rows(page):
    return page.eval_on_selector_all('.timeline .tl-row', """els => els.map(e => ({
        t: (e.querySelector('.tt') || {}).textContent || '',
        title: (e.querySelector('.tl-t') || {}).textContent || ''
    }))""")

def pick_day(page, dow):
    page.click(f'[data-act="schedDow"][data-dow="{dow}"]')
    page.wait_for_timeout(180)

def pick_mode(page, mode):
    page.click(f'[data-act="schedMode"][data-mode="{mode}"]')
    page.wait_for_timeout(180)

def flows(page, base):
    # ---------- 로그인 ----------
    create_accounts(page)
    login_as(page, 'jihun')
    page.wait_for_timeout(400)

    body = page.inner_text('.page')
    check('아이 홈에 오늘의 일정 패널', '오늘의 일정' in body and page.locator('.sched-row').count() > 0
          and page.locator('[data-view="schedule"]:visible').count() >= 1, body[:300])
    shot(page, 'tt-01-jihun-home.png', full=True)

    # ---------- 지훈 학기 중 시간표 ----------
    page.click('[data-view="schedule"]:visible'); page.wait_for_timeout(250)
    r1 = rows(page)
    check('지훈 월요일 9블록', len(r1) == 9, r1)
    check('지훈 월 아침활동 08:30~08:50', r1 and r1[0]['t'].replace(' ', '') == '08:30~08:50' and '아침활동' in r1[0]['title'], r1[0] if r1 else None)
    check('지훈 월 점심 12:00~12:50', any(x['t'].replace(' ', '') == '12:00~12:50' and '점심' in x['title'] for x in r1), r1)
    check('지훈 월 6교시 13:40~14:20 · 하교', any(x['t'].replace(' ', '') == '13:40~14:20' and '6교시' in x['title'] for x in r1) and any('하교' in x['title'] for x in r1), r1)
    shot(page, 'tt-02-jihun-mon.png', full=True)

    pick_day(page, 2)
    r2 = rows(page)
    check('지훈 화 영어 방과후 15:50~16:30', any(x['t'].replace(' ', '') == '15:50~16:30' and '영어' in x['title'] for x in r2), r2)
    shot(page, 'tt-03-jihun-tue.png', full=True)

    pick_day(page, 3)
    r3 = rows(page)
    check('지훈 수 블럭수업 10:30~11:50', any(x['t'].replace(' ', '') == '10:30~11:50' and '블럭' in x['title'] for x in r3), r3)
    check('지훈 수 5교시 12:00~12:40', any(x['t'].replace(' ', '') == '12:00~12:40' and '5교시' in x['title'] for x in r3), r3)
    check('지훈 수 요리 방과후 15:00~16:20', any(x['t'].replace(' ', '') == '15:00~16:20' and '요리' in x['title'] for x in r3), r3)
    shot(page, 'tt-04-jihun-wed.png', full=True)

    pick_day(page, 4)
    r4 = rows(page)
    check('지훈 목 영어 방과후 15:50~16:30', any(x['t'].replace(' ', '') == '15:50~16:30' for x in r4), r4)
    pick_day(page, 5)
    r5 = rows(page)
    check('지훈 금 방과후 없음', not any('방과후' in x['title'] for x in r5), r5)
    shot(page, 'tt-05-jihun-fri.png', full=True)

    # 방학 루틴 전환
    pick_mode(page, 'vacation')
    rv = rows(page)
    check('방학 루틴으로 전환(기상 08:00)', any('기상' in x['title'] for x in rv), rv[:3])
    shot(page, 'tt-06-jihun-vacation.png', full=True)
    pick_mode(page, 'semester')
    pick_day(page, 1)

    # ---------- 학습: 분수 문제 ----------
    page.click('[data-view="learn"]:visible'); page.wait_for_timeout(200)
    page.click('[data-act="startQuiz"][data-mode="worksheet"][data-subject="math"][data-unit="m1"]')
    page.wait_for_timeout(300)
    frac = page.eval_on_selector('.q-text', """el => {
        const f = el.querySelectorAll('.frac');
        const num = el.querySelector('.frac .fnum');
        return { count: f.length, num: num && num.textContent, den: num && num.nextElementSibling.textContent,
                 bar: num ? getComputedStyle(num).borderBottomWidth : '',
                 label: f.length ? f[0].getAttribute('aria-label') : '' };
    }""")
    check('문제에 세로 분수(.frac) 표시', frac['count'] > 0 and frac['den'], frac)
    check('분수 가로선(테두리) 있음', frac['bar'] not in ('', '0px'), frac)
    opt = page.eval_on_selector_all('.opt', """els => els.map(e => ({ frac: e.querySelectorAll('.frac').length, txt: e.textContent }))""")
    check('보기에도 세로 분수', any(o['frac'] > 0 for o in opt), opt)
    shot(page, 'tt-07-quiz-question.png', full=True)

    # 일부러 틀린 답을 골라 해설 확인
    ans = page.evaluate('window.KP.quiz.questions[window.KP.quiz.idx].answer')
    wrong = 0 if ans != 0 else 1
    page.click(f'[data-act="quizAnswer"][data-i="{wrong}"]')
    page.wait_for_timeout(250)
    fb = page.eval_on_selector('.feedback', """el => ({ frac: el.querySelectorAll('.frac').length, txt: el.textContent })""")
    check('해설에 세로 분수', fb['frac'] > 0, fb)
    check('해설에 / 분수 표기 남지 않음', '/' not in fb['txt'].replace('정답', ''), fb['txt'])
    shot(page, 'tt-08-quiz-feedback.png', full=True)

    # 5문제 끝까지 (오답노트용) — 첫 문제는 이미 풀었으니 다음부터
    page.click('[data-act="quizNext"]')
    page.wait_for_timeout(200)
    for i in range(4):
        if page.query_selector('.quiz-result'):
            break
        ans = page.evaluate('window.KP.quiz.questions[window.KP.quiz.idx].answer')
        wrong = 0 if ans != 0 else 1
        page.click(f'[data-act="quizAnswer"][data-i="{wrong}"]')
        page.wait_for_timeout(140)
        page.click('[data-act="quizNext"]')
        page.wait_for_timeout(200)
    check('5문제 결과 화면', page.query_selector('.quiz-result') is not None, page.inner_text('.page')[:200])
    shot(page, 'tt-09-quiz-result.png', full=True)

    page.click('[data-act="quizExit"]'); page.wait_for_timeout(200)
    page.click('[data-act="learnTab"][data-tab="wrong"]'); page.wait_for_timeout(250)
    wq = page.eval_on_selector_all('.wrong-item', """els => els.map(e => ({ frac: e.querySelectorAll('.frac').length, txt: e.textContent }))""")
    check('오답노트에 세로 분수', bool(wq) and any(w['frac'] > 0 for w in wq), wq[:2])
    shot(page, 'tt-10-wrongnote.png', full=True)

    # 다른 페이지에 '선다' 표현이 남아 있지 않은지
    page.click('[data-view="learn"]:visible'); page.wait_for_timeout(150)
    for tab in ('sheet', 'vocab', 'wrong'):
        page.click(f'[data-act="learnTab"][data-tab="{tab}"]'); page.wait_for_timeout(120)
        t = page.inner_text('.page')
        check('학습 탭(' + tab + ')에 선다 표현 없음', '선다' not in t, t[:200])
    page.click('[data-act="goHj"]'); page.wait_for_timeout(300)
    hb = page.inner_text('.page')
    check('한자 탭 → 한자 탐험 월드, 선다 표현 없음', page.locator('.hj-quest').count() > 0 and '선다' not in hb, hb[:200])

    # ---------- 다온 시간표 ----------
    to_account(page, 'daon')
    page.click('[data-view="schedule"]:visible'); page.wait_for_timeout(250)
    d1 = rows(page)
    check('다온 월 4교시 후 점심', any(x['t'].replace(' ', '') == '11:20~12:00' and '4교시' in x['title'] for x in d1) and any('점심' in x['title'] for x in d1), d1)
    check('다온 월 맞춤수업·돌봄', any('맞춤수업' in x['title'] and '13:40' in (x['t'] + x['title']) for x in d1), d1)
    check('다온 월 미술학원 14:00~14:55', any(x['t'].replace(' ', '') == '14:00~14:55' and '미술학원' in x['title'] for x in d1), d1)
    check('다온 월 도보 귀가 15:10', any('도보 귀가' in x['title'] and '15:10' in x['t'] for x in d1), d1)
    shot(page, 'tt-11-daon-mon.png', full=True)

    pick_day(page, 2)
    d2 = rows(page)
    check('다온 화 5교시 12:10~12:50', any(x['t'].replace(' ', '') == '12:10~12:50' and '5교시' in x['title'] for x in d2), d2)
    check('다온 화 돌봄 14:40 마침', any('돌봄' in x['title'] for x in d2), d2)
    shot(page, 'tt-12-daon-tue.png', full=True)

    pick_day(page, 3)
    d3 = rows(page)
    check('다온 수 요리부 13:20~14:40', any(x['t'].replace(' ', '') == '13:20~14:40' and '요리' in x['title'] for x in d3), d3)
    check('다온 수 돌봄 15:10 마침', any('돌봄' in x['title'] and '15:10' in x['t'] for x in d3), d3)
    shot(page, 'tt-13-daon-wed.png', full=True)

    pick_day(page, 4)
    d4 = rows(page)
    check('다온 목 미술학원 15:00~15:55', any(x['t'].replace(' ', '') == '15:00~15:55' and '미술학원' in x['title'] for x in d4), d4)
    check('다온 목 귀가 16:10', any('도보 귀가' in x['title'] and '16:10' in x['t'] for x in d4), d4)
    shot(page, 'tt-14-daon-thu.png', full=True)

    pick_day(page, 5)
    d5 = rows(page)
    check('다온 금 바둑 13:20~14:40', any(x['t'].replace(' ', '') == '13:20~14:40' and '바둑' in x['title'] for x in d5), d5)
    check('다온 금 돌봄 14:40 마침', any('돌봄' in x['title'] for x in d5), d5)
    shot(page, 'tt-15-daon-fri.png', full=True)

    # ---------- 부모: 일정 관리 ----------
    to_account(page, 'nayeong_family')
    page.click('[data-view="pschedule"]:visible'); page.wait_for_timeout(300)
    shot(page, 'tt-16-parent-semester.png', full=True)
    check('부모 일정 관리 학기 중 탭', '학기 중' in page.inner_text('.page'), '')
    ends = page.eval_on_selector_all('[data-change="blkEnd"]', 'els => els.length')
    check('부모 시간표에 끝 시간 입력칸', ends > 0, ends)

    # 끝 시간 수정 → 저장 확인 (월요일)
    page.click('[data-act="pdow"][data-dow="1"]'); page.wait_for_timeout(200)
    page.fill('[data-change="blkEnd"]', '08:55')
    page.press('[data-change="blkEnd"]', 'Tab')
    page.wait_for_timeout(350)
    saved = page.evaluate('window.Store.state.semester.jihun[1][0].end')
    check('부모가 고친 끝 시간이 저장됨', saved == '08:55', saved)

    # 아이 화면에 그대로 반영되는지
    page.click('.ks-btn.parent-btn[data-id="jihun"]'); page.wait_for_timeout(250)
    page.click('[data-view="schedule"]:visible'); page.wait_for_timeout(250)
    pick_day(page, 1)
    k1 = rows(page)
    check('아이 화면에 고친 시간 반영', k1 and k1[0]['t'].replace(' ', '') == '08:30~08:55', k1[0] if k1 else None)
    page.click('[data-act="backToParent"]'); page.wait_for_timeout(250)
    page.click('[data-view="pschedule"]:visible'); page.wait_for_timeout(250)
    page.click('[data-act="pdow"][data-dow="1"]'); page.wait_for_timeout(180)

    # 블록 추가·삭제
    before = page.eval_on_selector_all('[data-change="blkTitle"]', 'els => els.length')
    page.click('[data-act="blkAdd"]'); page.wait_for_timeout(250)
    after = page.eval_on_selector_all('[data-change="blkTitle"]', 'els => els.length')
    check('블록 추가', after == before + 1, (before, after))
    page.click('[data-act="blkDel"] >> nth=-1'); page.wait_for_timeout(250)
    after2 = page.eval_on_selector_all('[data-change="blkTitle"]', 'els => els.length')
    check('블록 삭제', after2 == before, (before, after2))

    # 방학 탭
    pick_mode(page, 'vacation')
    check('부모 일정 관리 방학 탭', '방학' in page.inner_text('.page'), '')
    shot(page, 'tt-17-parent-vacation.png', full=True)
    pick_mode(page, 'semester')

    # 다온 선택 후 수요일
    page.click('[data-act="pchild"][data-id="daon"]'); page.wait_for_timeout(180)
    page.click('[data-act="pdow"][data-dow="3"]'); page.wait_for_timeout(180)
    ptxt = page.inner_text('.page')
    check('부모 다온 수요일 요리부 보임', '요리' in ptxt, ptxt[:300])
    shot(page, 'tt-18-parent-daon-wed.png', full=True)

    # 다른 기기(기존 저장본) 마이그레이션 확인
    mig = page.evaluate("""() => {
        const old = JSON.parse(JSON.stringify(window.Store.state));
        delete old.semester;
        const m = window.Store.migrate(old);
        return !!(m.semester && m.semester.jihun && m.semester.jihun[1] && m.semester.jihun[1].length === 9);
    }""")
    check('예전 저장본에 학기 중 시간표 자동 채움', mig, mig)

    # □ 표기 확인
    qbox = page.evaluate("""() => {
        const qs = window.DATA.BANK.jihun.math.units[0].questions;
        const withBox = qs.filter(q => q.q.indexOf('□') >= 0);
        const anyWord = qs.some(q => (q.q + (q.explain||'')).indexOf('어떤 수') >= 0);
        return { n: withBox.length, anyWord, sample: withBox[0] ? withBox[0].q + ' / ' + withBox[0].explain : '' };
    }""")
    check('문제에 □ 표기 사용', qbox['n'] >= 2 and not qbox['anyWord'], qbox)
    print('   □ 예시:', qbox['sample'])


errs = run(flows)
print('ERRORS:', len(errs))
for e in errs[:15]:
    print(' ', e)
print('FAILED CHECKS:', len(FAILS))
for f in FAILS:
    print(' -', f)
sys.exit(1 if FAILS or errs else 0)
