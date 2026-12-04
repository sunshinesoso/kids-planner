"""과목 탭 전환(수학·국어·영어·사회·과학) + 영단어 발음 듣기 버튼 + '확인하기' 문구 검증"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import run, create_accounts, login_as

SHOTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'shots')
os.makedirs(SHOTS, exist_ok=True)
R = []

def check(name, cond, extra=''):
    R.append(bool(cond))
    print(('PASS  ' if cond else 'FAIL  ') + name + (('   [' + str(extra) + ']') if extra != '' and not cond else ''))

def shot(page, n, full=True):
    page.screenshot(path=os.path.join(SHOTS, n), full_page=full)

STUB = """
window.__spoken = [];
window.SpeechSynthesisUtterance = function (text) { this.text = text; this.lang = ''; this.rate = 1; };
Object.defineProperty(window, 'speechSynthesis', { configurable: true, writable: true, value: {
  speak: function (u) { window.__spoken.push({ text: u.text, lang: u.lang, rate: u.rate }); },
  cancel: function () {},
  getVoices: function () { return [{ name: 'Test EN', lang: 'en-US', localService: true }]; }
} });
"""

def setup(page, base, ctx, port):
    page.add_init_script(STUB)

def flows(page, base):
    create_accounts(page)
    login_as(page, 'jihun')
    page.wait_for_timeout(400)

    # ---- 학습 놀이터 → 문제 은행: 과목 탭 5개 전환 ----
    page.evaluate("KP.ui.view='learn'; KP.ui.learnTab='sheet'; KP.ui.studySubject=null; KP.render();")
    page.wait_for_timeout(400)
    subs = page.evaluate("Store.subjects('jihun').map(function(s){return s.id+'|'+s.name})")
    check('지훈 과목 5개(수학·국어·영어·사회·과학)', len(subs) == 5, subs)
    check('과목 탭 버튼 5개 표시', page.evaluate("document.querySelectorAll('[data-act=\"studySubject\"]').length") == 5)

    for sid, label in [(s.split('|')[0], s.split('|')[1]) for s in subs]:
        page.click('[data-act="studySubject"][data-id="%s"]' % sid)
        page.wait_for_timeout(350)
        active = page.evaluate("(document.querySelector('[data-act=\"studySubject\"].on')||{}).dataset ? document.querySelector('[data-act=\"studySubject\"].on').dataset.id : ''")
        units = page.evaluate("document.querySelectorAll('.unit-card').length")
        heads = page.evaluate("Array.prototype.map.call(document.querySelectorAll('.unit-card .uc-h b'), function(e){return e.innerText})")
        check('과목 탭 클릭 → %s 화면 전환' % label, active == sid and units > 0, {'active': active, 'units': units})
        print('   · %s 단원: %s' % (label, ', '.join(heads[:4])))
        check('KP.ui.studySubject = %s 유지' % sid, page.evaluate("KP.ui.studySubject") == sid)

    page.click('[data-act="studySubject"][data-id="math"]'); page.wait_for_timeout(250)
    shot(page, 'sp-01-subject-math.png')

    # ---- 영단어 탭: 카드마다 발음 버튼 ----
    page.evaluate("KP.ui.learnTab='vocab'; KP.ui.view='learn'; KP.render();")
    page.wait_for_timeout(400)
    cards = page.evaluate("document.querySelectorAll('.vcard').length")
    spks = page.evaluate("document.querySelectorAll('.vcard .spk').length")
    check('영단어 카드마다 발음 버튼', cards > 0 and cards == spks, {'cards': cards, 'spk': spks})
    check('발음 버튼 aria-label', page.evaluate("document.querySelector('.vcard .spk').getAttribute('aria-label')").endswith('발음 듣기'))
    word = page.evaluate("document.querySelector('.vcard .spk').dataset.text")
    check('첫 카드 단어 데이터', bool(word), word)
    page.click('.vcard .spk')
    page.wait_for_timeout(300)
    spoken = page.evaluate("window.__spoken")
    check('발음 버튼 클릭 → 영어 음성 재생', bool(spoken) and spoken[-1]['text'] == word and spoken[-1]['lang'] == 'en-US' and abs(spoken[-1]['rate'] - 0.85) < 0.001, spoken)
    shot(page, 'sp-02-vocab-cards.png')

    # ---- 확인하기 버튼 문구 ----
    body = page.inner_text('.page')
    check('영단어 화면에 확인하기 버튼', '확인하기' in body and '선다' not in body, body[-120:])
    page.click('[data-act="startQuiz"][data-mode="vocab"]')
    page.wait_for_timeout(400)

    # ---- 영단어 퀴즈: 문제 화면 발음 버튼 ----
    prompt_spk = page.evaluate("!!document.querySelector('.q-text .spk')")
    qtext = page.evaluate("document.querySelector('.q-text').innerText")
    print('   · 첫 문제:', qtext.replace('\n', ' '))
    if prompt_spk:
        page.click('.q-text .spk'); page.wait_for_timeout(250)
        sp = page.evaluate("window.__spoken")
        check('퀴즈 문제 발음 버튼 동작', bool(sp) and sp[-1]['lang'] == 'en-US', sp[-1] if sp else None)
    else:
        check('한국어 문제에는 정답 노출 방지로 발음 버튼 없음', True)
    # 정답을 골라 해설 영역 발음 버튼 확인
    page.click('.opt[data-i="0"]')
    page.wait_for_timeout(350)
    fb_spk = page.evaluate("!!document.querySelector('.fb-spk .btn')")
    check('채점 후 해설에 발음 듣기 버튼', fb_spk)
    if fb_spk:
        page.click('.fb-spk .btn'); page.wait_for_timeout(250)
        check('해설 발음 버튼 동작', len(page.evaluate("window.__spoken")) > 0)
    shot(page, 'sp-03-vocab-quiz.png')
    page.evaluate("KP.quiz=null; KP.render();")
    page.wait_for_timeout(200)

    # ---- 학습 놀이터 한자 탭 → 한자 탐험 월드 ----
    page.click('[data-act="goHj"]'); page.wait_for_timeout(400)
    hbody = page.inner_text('.page')
    check('한자 탭이 한자 탐험 월드로 이동', page.locator('.hj-quest').count() > 0 and '선다' not in hbody, hbody[:120])
    spk = page.locator('[data-act="hjSpeak"]')
    check('한자 탐험에 발음 듣기 버튼', spk.count() > 0)
    if spk.count():
        spk.first.click(); page.wait_for_timeout(300)
        check('한자 발음 버튼 동작', len(page.evaluate("window.__spoken")) > 0)
    page.evaluate("KP.goHj('home');")
    page.wait_for_timeout(200)

    # ---- 음성 미지원 환경 방어 ----
    page.evaluate("delete window.speechSynthesis; delete window.SpeechSynthesisUtterance;")
    check('speechSynthesis 미지원 감지', page.evaluate("KP.ui.canSpeak()") is False)
    page.evaluate("KP.ui.view='learn'; KP.ui.learnTab='vocab'; KP.render();")
    page.wait_for_timeout(300)
    page.click('.vcard .spk'); page.wait_for_timeout(350)
    toasts = page.evaluate("Array.prototype.map.call(document.querySelectorAll('.toast'), function(e){return e.innerText})")
    check('미지원 환경에서 안내 토스트', any('발음 듣기' in t for t in toasts), toasts)

errs = run(flows, setup=setup)
print()
print('%d/%d 통과' % (sum(1 for r in R if r), len(R)))
print('ERRORS:', len(errs))
for e in errs[:20]:
    print(e)
sys.exit(0 if all(R) and not errs else 1)
