import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import run

def flows(page, base):
    page.fill('#signId', 'nayeong_family'); page.fill('#signPw', '1234'); page.fill('#signPw2', '1234')
    page.click('[data-act="doSignup"]'); page.wait_for_timeout(300)
    page.click('[data-act="pickChild"][data-id="jihun"]'); page.wait_for_timeout(300)
    # 인벤토리에 왕관 강제 지급 (상점 흐름은 다른 테스트에서 검증)
    page.evaluate("Store.state.children.jihun.inventory.push('crown'); Store.save(); KP.go('character')")
    page.wait_for_timeout(300)
    print('BEFORE', page.evaluate("document.querySelectorAll('[data-act=equip]').length"))
    page.click('[data-act="equip"][data-slot="hat"][data-id="crown"]'); page.wait_for_timeout(300)
    print('EQUIPPED', page.evaluate("Store.state.children.jihun.equipped"))
    print('UNEQUIP COUNT', page.evaluate("document.querySelectorAll('[data-act=unequip]').length"))
    print(page.inner_text('.slots')[:300])

errs = run(flows)
print(errs)
