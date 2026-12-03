import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import run
SHOTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'shots')
def flows(page, base):
    page.fill('#signId','nayeong_family'); page.fill('#signPw','1234'); page.fill('#signPw2','1234')
    page.click('[data-act="doSignup"]'); page.wait_for_timeout(300)
    page.click('[data-act="pickParent"]'); page.wait_for_timeout(300)
    page.screenshot(path=os.path.join(SHOTS,'pp0-dash.png'), full_page=True)
    for v,n in [('papprove','pp1-approve'),('pschedule','pp2-schedule'),('plearn','pp3-learn'),('pbooks','pp4-books'),('pshop','pp5-shop'),('preport','pp6-report'),('psettings','pp7-settings')]:
        page.evaluate("KP.ui.view='%s'; KP.render()" % v); page.wait_for_timeout(300)
        page.screenshot(path=os.path.join(SHOTS, n+'.png'), full_page=True)
    page.evaluate("KP.render()")
errs = run(flows)
print('errs', errs)
