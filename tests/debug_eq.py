import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import run

def flows(page, base):
    page.fill('#signId', 'nayeong_family'); page.fill('#signPw', '1234'); page.fill('#signPw2', '1234')
    page.click('[data-act="doSignup"]'); page.wait_for_timeout(300)
    page.click('[data-act="pickChild"][data-id="jihun"]'); page.wait_for_timeout(300)
    page.evaluate("""() => {
      const c = Store.state.children.jihun;
      c.inventory = ['crown','armor','sword','capeRed','wolf'];
      c.equipped = {hat:'crown', weapon:'sword', armor:'armor', cape:'capeRed', pet:'wolf'};
      Store.save(); KP.go('character');
    }""")
    page.wait_for_timeout(400)
    print(page.evaluate("""() => {
      const h = document.querySelector('.char-holder');
      const hat = document.querySelector('.eq.hat');
      const cr = h.getBoundingClientRect(), hr = hat.getBoundingClientRect();
      const cs = getComputedStyle(hat);
      return {holder:[cr.top,cr.height,cr.width], hat:[hr.top,hr.height,hr.width], top:cs.top, height:cs.height, pos:cs.position, parent:hat.parentElement.className};
    }"""))

errs = run(flows)
print(errs)
