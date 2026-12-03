import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import run
SHOTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'shots')

def flows(page, base):
    page.fill('#signId', 'nayeong_family'); page.fill('#signPw', '1234'); page.fill('#signPw2', '1234')
    page.click('[data-act="doSignup"]'); page.wait_for_timeout(300)
    page.click('[data-act="pickChild"][data-id="jihun"]'); page.wait_for_timeout(300)
    page.evaluate("""() => {
      const S = Store.state; const c = S.children.jihun;
      c.inventory = ['crown','armor','sword','capeRed','wolf','wings','goggles','bunny','staff'];
      c.equipped = {hat:'crown', weapon:'sword', armor:'armor', cape:'capeRed', pet:'wolf'};
      Store.save(); KP.go('character');
    }""")
    page.wait_for_timeout(500)
    page.locator('.stage').screenshot(path=os.path.join(SHOTS, 'eq-stage-jihun4.png'))
    page.screenshot(path=os.path.join(SHOTS, 'eq-jihun-v3.png'), full_page=True)
    page.evaluate("KP.switchKid('daon')"); page.wait_for_timeout(300)
    page.evaluate("""() => {
      const c = Store.state.children.daon;
      c.inventory = ['goggles','wings','bow','bunny'];
      c.equipped = {hat:'goggles', weapon:'bow', armor:'', cape:'wings', pet:''};
      Store.save(); KP.go('character');
    }""")
    page.wait_for_timeout(500)
    page.locator('.stage').screenshot(path=os.path.join(SHOTS, 'eq-stage-daon4.png'))

errs = run(flows)
print('errs', errs)
