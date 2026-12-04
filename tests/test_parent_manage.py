"""부모 화면: 데일리 미션 추가·수정·삭제·숨김 / 하루 학습량 / 교재 추가·삭제"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import run, create_accounts, login_as, to_account

SHOTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'shots')
R = []
def check(name, cond, extra=''):
    R.append((bool(cond), name, extra))
    print(('PASS  ' if cond else 'FAIL  ') + name + (('   [' + str(extra) + ']') if extra and not cond else ''))
def shot(page, n, full=True):
    page.screenshot(path=os.path.join(SHOTS, n), full_page=full)
def overflow(page):
    return page.evaluate("Math.max(document.documentElement.scrollWidth, document.body.scrollWidth) - window.innerWidth")

def flows(page, base):
    page.on('pageerror', lambda e: print('PAGEERROR', e))
    create_accounts(page)
    to_account(page, 'nayeong_family'); page.wait_for_timeout(400)

    # ---------- 1. 미션 관리 페이지 ----------
    page.click('[data-view="pmission"]:visible'); page.wait_for_timeout(400)
    check('미션 관리 페이지', page.is_visible('.ms-row'))
    n0 = page.eval_on_selector_all('.ms-row', 'e=>e.length')
    check('기본 미션 5개', n0 == 5, n0)
    shot(page, 'pm01-missions.png')

    # 추가 (둘 다)
    page.click('[data-act="missionAdd"]'); page.wait_for_timeout(300)
    check('미션 추가 모달', page.is_visible('#msTitle'))
    page.fill('#msTitle', '수학 문제집 2장')
    page.fill('#msGoal', '매일 2장')
    page.select_option('#msTarget', 'both')
    page.select_option('#msIcon', '🧮')
    page.fill('#msP', '40'); page.fill('#msXP', '15')
    shot(page, 'pm02-add.png', full=False)
    page.click('[data-act="missionSave"]'); page.wait_for_timeout(400)
    n1 = page.evaluate("Store.allMissions('jihun').length")
    n2 = page.evaluate("Store.allMissions('daon').length")
    check('지훈·다온 둘 다 추가', n1 == 6 and n2 == 6, (n1, n2))
    check('추가한 미션 보상', page.evaluate("Store.state.missions.jihun[5].p") == 40)
    shot(page, 'pm03-added.png')

    # 아이 화면 반영
    page.evaluate("KP.parentToKid('jihun')"); page.wait_for_timeout(350)
    page.evaluate("KP.go('missions')"); page.wait_for_timeout(300)
    check('아이 미션 목록에 보임', '수학 문제집 2장' in page.inner_text('.mlist'))
    shot(page, 'pm04-kid-missions.png')
    page.click('[data-act="askMission"][data-id^="ms_"]'); page.wait_for_timeout(300)
    check('새 미션 완료 요청', page.evaluate("Store.state.requests.some(r=>r.missionId.indexOf('ms_')===0)") is True)

    # 수정 (지훈)
    page.click('[data-act="backToParent"]'); page.wait_for_timeout(300)
    page.evaluate("KP.ui.view='pmission'; KP.render()"); page.wait_for_timeout(300)
    row = page.query_selector('.ms-row:nth-child(6)') or page.query_selector_all('.ms-row')[-1]
    page.evaluate("""(function(){
      var el = document.querySelectorAll('.ms-row')[5].querySelector('[data-field="title"]');
      el.value = '수학 문제집 3장'; el.dispatchEvent(new Event('change', {bubbles:true}));
    })()""")
    page.wait_for_timeout(350)
    check('미션 이름 수정', page.evaluate("Store.allMissions('jihun')[5].title") == '수학 문제집 3장',
          page.evaluate("Store.allMissions('jihun')[5].title"))
    page.evaluate("""(function(){
      var el = document.querySelectorAll('.ms-row')[5].querySelector('[data-field="p"]');
      el.value = 55; el.dispatchEvent(new Event('change', {bubbles:true}));
    })()""")
    page.wait_for_timeout(350)
    check('보상 P 수정', page.evaluate("Store.allMissions('jihun')[5].p") == 55,
          page.evaluate("Store.allMissions('jihun')[5].p"))

    # 숨기기 → 아이 화면에서 빠짐
    page.evaluate("""(function(){
      var b = document.querySelectorAll('.ms-row')[5].querySelector('[data-act="missionToggle"]');
      b.click();
    })()""")
    page.wait_for_timeout(350)
    check('숨김 상태', page.evaluate("!!Store.allMissions('jihun')[5].off"))
    checking = page.evaluate("Store.missions('jihun').length")
    check('아이 목록에서 빠짐', checking == 5, checking)
    shot(page, 'pm05-hidden.png')
    # 다시 보이기
    page.evaluate("""(function(){
      var b = document.querySelectorAll('.ms-row')[5].querySelector('[data-act="missionToggle"]');
      b.click();
    })()""")
    page.wait_for_timeout(300)
    check('다시 보이기', page.evaluate("Store.missions('jihun').length") == 6)

    # ---------- 2. 하루 학습량 ----------
    def setnum(key, val):
        return page.evaluate("""(function(){var el=document.querySelector('[data-change="setNum"][data-key="%s"]'); if(!el) return 'no'; el.value=%s; el.dispatchEvent(new Event('change',{bubbles:true})); return 'ok';})()""" % (key, val))
    check('영단어 입력칸', setnum('vocabPerDay', 4) == 'ok')
    page.wait_for_timeout(300)
    check('한자 입력칸', setnum('hanjaPerDay', 8) == 'ok')
    page.wait_for_timeout(300)
    check('학습지 입력칸', setnum('worksheetPerDay', 8) == 'ok')
    page.wait_for_timeout(300)
    check('영단어 4개 설정', page.evaluate("Store.state.settings.vocabPerDay.jihun") == 4)
    check('한자 8자 설정', page.evaluate("Store.state.settings.hanjaPerDay.jihun") == 8)
    check('학습지 8문제 설정', page.evaluate("Store.state.settings.worksheetPerDay.jihun") == 8)
    check('오늘 영단어 4개 반영', page.evaluate("Store.vocabToday('jihun').words.length") == 4,
          page.evaluate("Store.vocabToday('jihun').words.length"))
    check('오늘 한자 8자 반영', page.evaluate("Store.hjDay('jihun').chars.length") == 8,
          page.evaluate("Store.hjDay('jihun').chars.length"))
    check('학습지 8문제 반영', page.evaluate("Store.state.settings.worksheetPerDay.jihun") == 8)
    shot(page, 'pm06-rates.png')
    check('부모 미션 페이지 넘침 없음', overflow(page) <= 0, overflow(page))

    # 아이 화면 확인
    page.evaluate("KP.parentToKid('jihun')"); page.wait_for_timeout(300)
    page.evaluate("KP.go('learn')"); page.wait_for_timeout(300)
    page.evaluate("KP.ui.learnTab='sheet'; KP.render()"); page.wait_for_timeout(250)
    check('아이 학습지 버튼 8문제', '8문제 풀기' in page.inner_text('.unit-grid'), page.inner_text('.unit-grid')[:120])
    page.evaluate("KP.go('learn'); KP.ui.learnTab='vocab'; KP.render()"); page.wait_for_timeout(250)
    check('아이 영단어 4개', page.evaluate("Store.vocabToday('jihun').words.length") == 4)
    page.click('[data-act="startQuiz"][data-mode="worksheet"]') if page.query_selector('[data-act="startQuiz"][data-mode="worksheet"]') else None
    page.evaluate("KP.goHj('today')"); page.wait_for_timeout(250)
    check('아이 한자 8자', page.eval_on_selector_all('.hj-tcard', 'e=>e.length') == 8,
          page.eval_on_selector_all('.hj-tcard', 'e=>e.length'))
    shot(page, 'pm07-kid-hanja8.png')

    # ---------- 3. 교재 추가·삭제 ----------
    page.click('[data-act="backToParent"]'); page.wait_for_timeout(300)
    page.evaluate("KP.ui.view='pbooks'; KP.ui.pchild='jihun'; KP.render()"); page.wait_for_timeout(300)
    b0 = page.eval_on_selector_all('.card.pad', 'e=>e.length')
    page.click('[data-act="bookAdd"]'); page.wait_for_timeout(300)
    page.fill('#bkTitle', '기적의 계산법 6학년')
    page.select_option('#bkSubject', '수학')
    page.select_option('#bkLabel', '쪽')
    page.fill('#bkCur', '20'); page.fill('#bkTotal', '120')
    page.fill('#bkUnit', '1단원 분수')
    shot(page, 'pm08-book-add.png', full=False)
    page.click('[data-act="bookSave"]'); page.wait_for_timeout(400)
    check('교재 추가', page.evaluate("Store.books('jihun').some(b=>b.title==='기적의 계산법 6학년')") is True)
    shot(page, 'pm09-books.png')
    page.evaluate("KP.parentToKid('jihun')"); page.wait_for_timeout(300)
    page.evaluate("KP.go('books')"); page.wait_for_timeout(300)
    check('아이 내 교재에 보임', '기적의 계산법 6학년' in page.inner_text('.page'))
    shot(page, 'pm10-kid-books.png')

    page.click('[data-act="backToParent"]'); page.wait_for_timeout(250)
    page.evaluate("KP.ui.view='pbooks'; KP.ui.pchild='jihun'; KP.render()"); page.wait_for_timeout(300)
    idx = page.evaluate("Store.books('jihun').findIndex(b=>b.title==='기적의 계산법 6학년')")
    page.evaluate("""(function(){
      var btns = document.querySelectorAll('[data-act="bookDelete"]');
      for (var i=0;i<btns.length;i++) if (btns[i].getAttribute('data-i')=='%d') { btns[i].click(); return; }
    })()""" % idx)
    page.wait_for_timeout(300)
    page.click('.modal-bg [data-act="cmOk"]') if page.query_selector('.modal-bg [data-act="cmOk"]') else None
    page.wait_for_timeout(400)
    check('교재 삭제', page.evaluate("Store.books('jihun').some(b=>b.title==='기적의 계산법 6학년')") is False)
    check('기존 교재 유지', page.evaluate("Store.books('jihun').length") >= 1, page.evaluate("Store.books('jihun').length"))

if __name__ == '__main__':
    errs = run(flows, width=1440, height=950)
    print('\n=== 콘솔 오류', len(errs), '건 ===')
    for e in errs[:20]:
        print('  ', e)
    ok = sum(1 for r in R if r[0])
    print('\n%d / %d 통과' % (ok, len(R)))
    for r in R:
        if not r[0]:
            print('  FAIL', r[1], r[2])
