import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import run, create_accounts, login_as
R=[]
def check(n,c,e=''):
    R.append((bool(c),n,e)); print(('PASS  ' if c else 'FAIL  ')+n+(('   ['+str(e)+']') if e and not c else ''))

def flows(page, base):
    create_accounts(page)
    login_as(page, 'nayeong_family'); page.wait_for_timeout(300)
    page.evaluate("KP.ui.view='pschedule'; KP.render()"); page.wait_for_timeout(300)
    # 이 테스트는 방학 루틴(미션 연결)을 다룬다 — 학기 중 시간표가 기본이라 방학 탭으로 전환
    page.click('[data-act="schedMode"][data-mode="vacation"]'); page.wait_for_timeout(300)

    # 블록 추가
    n0 = page.evaluate("Store.routine('jihun', new Date().getDay()).length")
    page.click('[data-act="blkAdd"]'); page.wait_for_timeout(250)
    n1 = page.evaluate("Store.routine('jihun', new Date().getDay()).length")
    check('일정 블록 추가', n1 == n0 + 1, (n0, n1))

    # 마지막 블록 시간/이름/미션 편집
    last = n1 - 1
    page.locator('input[data-change="blkTime"]').nth(last).fill('16:30')
    page.locator('input[data-change="blkTime"]').nth(last).press('Tab')
    page.wait_for_timeout(250)
    page.locator('input[data-change="blkTitle"]').nth(last).fill('방과후 수업')
    page.locator('input[data-change="blkTitle"]').nth(last).press('Tab')
    page.wait_for_timeout(250)
    page.locator('select[data-change="blkMission"]').nth(last).select_option('doyo')
    page.wait_for_timeout(300)
    blk = page.evaluate("Store.routine('jihun', new Date().getDay())")[-1]
    check('블록 시간·이름 수정', blk['time'] == '16:30' and blk['title'] == '방과후 수업', blk)
    check('블록 미션 연결', blk['missionId'] == 'doyo', blk)

    # 순서 위로
    order_before = page.evaluate("Store.routine('jihun', new Date().getDay()).map(b=>b.title).slice(-2)")
    page.locator('[data-act="blkUp"]').nth(last).click(); page.wait_for_timeout(250)
    order_after = page.evaluate("Store.routine('jihun', new Date().getDay()).map(b=>b.title).slice(-2)")
    check('블록 순서 바꾸기', order_before != order_after, (order_before, order_after))
    page.locator('[data-act="blkDel"]').nth(n1-1).click(); page.wait_for_timeout(250)
    check('블록 삭제', page.evaluate("Store.routine('jihun', new Date().getDay()).length") == n0)

    # 다온 루틴 보기
    page.click('[data-act="pchild"][data-id="daon"]'); page.wait_for_timeout(250)
    check('아이별 루틴 분리', page.evaluate("KP.ui.pchild") == 'daon')

    # 교재 진도 수정
    page.evaluate("KP.ui.view='pbooks'; KP.ui.pchild='jihun'; KP.render()"); page.wait_for_timeout(250)
    inp = page.locator('input[data-change="bookField"][data-field="cur"]').first
    inp.fill('25'); inp.press('Tab'); page.wait_for_timeout(300)
    check('교재 진도 저장', page.evaluate("Store.books('jihun')[0].cur") == 25, page.evaluate("Store.books('jihun')[0]"))
    check('진행률 반영', '31%' in page.inner_text('.page'))

    # 미션 포인트 수정 → 아이 요청에 반영
    page.evaluate("KP.ui.view='pshop'; KP.render()"); page.wait_for_timeout(250)
    mp = page.locator('input[data-change="missionP"]').first
    mp.fill('45'); mp.press('Tab'); page.wait_for_timeout(300)
    check('미션 포인트 저장', page.evaluate("Store.missions('jihun')[0].p") == 45)
    page.evaluate("KP.ui.mode='kid'; KP.ui.childId='jihun'; KP.ui.view='missions'; KP.render()"); page.wait_for_timeout(250)
    page.click('[data-act="askMission"][data-id="read"]'); page.wait_for_timeout(250)
    # v1.8.0: 부모 승인 없이 바로 지급 — 기록은 status 'auto' 로 남는다
    check('새 포인트로 자동 지급', page.evaluate("Store.state.requests.filter(r=>r.childId==='jihun'&&r.missionId==='read')[0].p") == 45,
          page.evaluate("Store.state.requests.filter(r=>r.childId==='jihun')[0]"))

    # 새 아이템 추가
    page.evaluate("KP.ui.mode='parent'; KP.ui.view='pshop'; KP.render()"); page.wait_for_timeout(250)
    page.click('[data-act="addItem"]'); page.wait_for_timeout(200)
    page.fill('#niName', '황금 삽'); page.fill('#niPrice', '1300')
    page.click('[data-act="saveItem"]'); page.wait_for_timeout(300)
    check('새 아이템 추가', any(i['name'] == '황금 삽' for i in page.evaluate("Store.state.shop")))
    check('새 아이템 가격', [i for i in page.evaluate("Store.state.shop") if i['name'] == '황금 삽'][0]['price'] == 1300)

    # 판매 OFF
    page.click('[data-act="toggleSell"][data-id="crown"]'); page.wait_for_timeout(250)
    check('판매 OFF 저장', [i for i in page.evaluate("Store.state.shop") if i['id']=='crown'][0]['sell'] == False)
    page.evaluate("KP.ui.mode='kid'; KP.ui.childId='jihun'; KP.ui.view='shop'; KP.render()"); page.wait_for_timeout(250)
    check('아이 상점에서 판매 중지 표시', '판매 안 함' in page.inner_text('.shop-grid'))

    # 백업 JSON
    data = page.evaluate("Store.exportJson().length")
    check('JSON 백업 생성', data > 1000, data)

errs = run(flows)
print(f'{sum(1 for c,_,_ in R if c)}/{len(R)} 통과')
print('오류', len(errs))
for e in errs[:10]: print(e)
