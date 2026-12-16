/* ============================================================
   우리 아이 플래너 — 앱 시작, 화면 전환, 동작
   ============================================================ */
(function (global) {
  'use strict';
  var S = global.Store, D = global.DATA, U = global.KP.ui;
  var esc = U.esc, pct = U.pct, won = U.won;
  var KP = global.KP;

  KP.ui = Object.assign({
    mode: 'auth', view: 'home', childId: 'jihun',
    learnTab: 'sheet', shopCat: 'all', studySubject: null,
    schedDow: null, schedMode: 'semester', approveTab: 'pending', pchild: 'jihun', pdow: null,
    setupStep: 0, setup: {},
    authView: '', authProbe: '', remoteAccounts: 0, probeError: ''
  }, KP.ui || {});

  KP.quiz = KP.quiz || null;

  /* 역할 정보 — 아이 이름은 저장된 별명을 그때그때 읽어 옴 */
  function roleInfo(role) {
    if (role === 'parent') return { icon: '🔐', label: '부모(관리자)', short: '부모' };
    var m = S.meta(role);
    if (!m) return { icon: '👤', label: role, short: role };
    return { icon: role === 'jihun' ? '🧒' : '👧', label: m.label + ' ' + m.name, short: m.name, roleLabel: m.label };
  }
  KP.roleInfo = roleInfo;/* views-parent 설정 화면에서도 사용 */

  var NAV_KID = [
    ['home', '🏠', '홈'],
    ['schedule', '📅', '오늘의 일정'],
    ['missions', '📋', '데일리 미션'],
    ['learn', '📚', '학습 놀이터'],
    ['hanja', '🈶', '한자 탐험'],
    ['shop', '🛒', '포인트 상점'],
    ['character', '🧑‍🎨', '내 캐릭터'],
    ['game', '🎮', '게임시간'],
    ['growth', '📈', '나의 성장'],
    ['books', '📗', '내 교재']
  ];
  var NAV_PARENT = [
    ['pdash', '📊', '대시보드'],
    ['papprove', '✅', '보상 승인'],
    ['pmission', '🎯', '미션 관리'],
    ['pschedule', '📅', '일정 관리'],
    ['plearn', '📚', '학습 관리'],
    ['phanja', '🈶', '한자 관리'],
    ['pbooks', '📗', '교재 관리'],
    ['pshop', '🏷️', '상점·가격'],
    ['preport', '📈', '리포트'],
    ['psettings', '⚙️', '설정']
  ];
  var TITLES = {
    home: '홈', schedule: '오늘의 일정', missions: '데일리 미션', learn: '학습 놀이터', hanja: '한자 탐험', shop: '포인트 상점',
    character: '내 캐릭터', game: '게임시간', growth: '나의 성장', books: '내 교재',
    pdash: '대시보드', papprove: '보상 승인', pmission: '미션 관리', pschedule: '일정 관리', plearn: '학습 관리',
    pbooks: '교재 관리', pshop: '상점·가격', preport: '리포트', psettings: '설정', phanja: '한자 관리'
  };

  /* ---------------- 세션 ---------------- */
  var SESSION_KEY = 'kidsPlanner.session';
  KP.session = KP.session || { role: null, childId: null };
  function saveSession() {
    try {
      localStorage.setItem(SESSION_KEY, JSON.stringify({
        role: KP.session.role, childId: KP.session.childId, at: Date.now()
      }));
    } catch (e) {}
  }
  function clearSession() { try { localStorage.removeItem(SESSION_KEY); } catch (e) {} }
  function readSession() {
    try {
      var raw = localStorage.getItem(SESSION_KEY);
      if (!raw) return null;
      var s = JSON.parse(raw);
      if (!s || !s.at || !s.role) return null;
      if (Date.now() - s.at > 1000 * 60 * 60 * 24 * 30) return null;
      return s;
    } catch (e) { return null; }
  }
  function roleIsParent() { return KP.session.role === 'parent'; }

  /* 지금 화면에 보이는 아이 — 아이 로그인은 자기 계정, 부모는 고른 아이(미리보기).
     두 값(S.state.ui.childId / KP.ui.childId)이 어긋나도 항상 한 아이로만 따라가게 함 */
  KP.activeChild = function () {
    if (KP.session && KP.session.role && KP.session.role !== 'parent') return KP.session.role;
    return KP.ui.childId || (S.state.ui && S.state.ui.childId) || 'jihun';
  };

  /* ---------------- 일정 모드 (학기 중 / 방학) ----------------
     부모·아이 화면이 같은 설정을 보도록 KP.ui.schedMode 하나로 움직인다. */
  function schedMode() { return KP.ui.schedMode === 'vacation' ? 'vacation' : 'semester'; }
  function schedDay(childId, dow) {
    if (schedMode() === 'vacation') {
      S.state.routines[childId] = S.state.routines[childId] || {};
      S.state.routines[childId][dow] = S.state.routines[childId][dow] || [];
      return S.state.routines[childId][dow];
    }
    return S.semester(childId, dow);
  }
  function schedDow() {
    return KP.ui.pdow === null || KP.ui.pdow === undefined ? U.todayDow() : KP.ui.pdow;
  }
  KP.schedMode = schedMode;
  KP.schedDay = schedDay;

  /* ---------------- 렌더 ---------------- */
  function renderErrorCard(e) {
    var msg = (e && (e.message || e.toString())) || '알 수 없는 오류';
    try { if (global.console && console.error) console.warn('[render]', e); } catch (e1) {}
    return '<div class="app"><div class="main"><div class="page">' +
      '<div class="page-head"><div class="ph-t"><div class="eyebrow">화면을 그리지 못했어요</div>' +
      '<div class="h1" style="font-size:22px">잠시 문제가 생겼어요</div>' +
      '<div class="sub">아래 버튼을 누르면 홈으로 돌아가요. 계속 이러면 부모 계정에서 설정 → 백업으로 데이터를 저장한 뒤 알려 주세요.</div></div></div>' +
      '<div class="card pad-lg"><div class="hint" style="word-break:break-all;line-height:1.6">' + esc(msg) + '</div>' +
        '<div style="display:flex;gap:8px;margin-top:10px;flex-wrap:wrap">' +
          '<button class="btn" data-act="goHome">홈으로 가기</button>' +
          '<button class="btn ghost" data-act="reloadApp">다시 불러오기</button>' +
          (KP.session && KP.session.role ? '<button class="btn ghost" data-act="logout">로그아웃</button>' : '') +
        '</div></div></div></div></div>';
  }

  KP.render = function (opts) {
    var app = document.getElementById('app');
    if (!app) return;
    var route = [KP.ui.mode, KP.ui.view, KP.ui.learnTab || '', KP.ui.hjTab || '', KP.ui.hjSub || '', KP.ui.studySubject || ''].join('|');
    var keep = (opts && opts.keepScroll) || (KP._lastRoute === route);
    var prevY = keep ? (window.scrollY || document.documentElement.scrollTop || 0) : 0;
    KP._lastRoute = route;
    stopTimer();
    try {
      if (KP.ui.mode === 'auth') { app.innerHTML = authScreen(); bindAuth(); }
      else {
        /* 아이 계정은 자기 화면에만 머무름 */
        if (KP.ui.mode === 'kid' && KP.session.role && KP.session.role !== 'parent') {
          KP.ui.childId = KP.session.role;
        }
        app.innerHTML = shell(KP.ui.mode === 'parent' ? 'parent' : 'kid');
      }
    } catch (e) {
      app.innerHTML = renderErrorCard(e);
    }
    window.scrollTo(0, prevY);
    startTimer();
    try { if (KP.hjAfter) KP.hjAfter(); } catch (e) {}
    try { if (KP.khAfter) KP.khAfter(); } catch (e) {}
  };

  /* ---------------- 클라우드 상태 표시 ---------------- */
  function cloudCode() {
    return (S.cloud && typeof S.cloud.baseCode === 'function') ? S.cloud.baseCode() : 'soso-kids';
  }
  function cloudChipInfo() {
    var C = S.cloud;
    if (!C) return { text: '사용 안 함', state: 'off' };
    if (C.isOff && C.isOff()) return { text: '자동 동기화 꺼짐', state: 'off' };
    var st = C.status;
    if (st === 'on') return { text: '자동 연결됨', state: 'on' };
    if (st === 'connecting') return { text: '연결 중…', state: 'warn' };
    if (st === 'error') return { text: '연결 오류', state: 'bad' };
    return { text: '대기 중', state: 'off' };
  }
  function cloudLine() {
    var info = cloudChipInfo();
    return '<div class="cloudline">☁️ <span class="chip" data-cloud-chip data-state="' + info.state + '">' + info.text + '</span>' +
      '<span class="cl-t">가족 코드 <code>' + esc(cloudCode()) + '</code></span></div>';
  }
  KP.cloudCode = cloudCode;
  KP.cloudChipInfo = cloudChipInfo;
  KP.paintCloud = function () {
    var info = cloudChipInfo();
    document.querySelectorAll('[data-cloud-chip]').forEach(function (el) {
      el.textContent = info.text;
      el.setAttribute('data-state', info.state);
    });
    var box = document.querySelector('[data-sync-msg]');
    if (box && S.cloud) {
      var msg = S.cloud.message || '';
      var when = S.cloud.lastSyncAt ? '마지막 동기화 ' + U.timeAgo(S.cloud.lastSyncAt) : '';
      box.innerHTML = '<div>' + esc(msg) + '</div>' + (when ? '<div class="hint">' + when + '</div>' : '');
    }
  };

  /* ---------------- 로그인 / 계정 만들기 ----------------
     새 디자인(모험의 시작): 배경 사진 위에 나무 간판·돌기둥 랜턴 카드를 얹고,
     왼쪽 지훈이·오른쪽 다온이가 로그인 창을 마주 본다. 두 아이는 공통 캐릭터 렌더러
     (js/char-renderer.js)로 그려서 상점에서 산 꾸미기가 로그인 화면에도 그대로 보인다. */
  var AIC = {
    user: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="8" r="4"/><path d="M4.5 20c1.4-3.6 4.2-5.2 7.5-5.2s6.1 1.6 7.5 5.2"/></svg>',
    lock: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><rect x="4.5" y="10.5" width="15" height="10" rx="2.5"/><path d="M8 10.5V8a4 4 0 0 1 8 0v2.5"/><circle cx="12" cy="15.5" r="1.4" fill="currentColor" stroke="none"/></svg>',
    eye: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M2.5 12S6 5.8 12 5.8 21.5 12 21.5 12 18 18.2 12 18.2 2.5 12 2.5 12Z"/><circle cx="12" cy="12" r="3.2"/></svg>',
    eyeOff: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M4 4l16 16"/><path d="M9.6 6.4A9.9 9.9 0 0 1 12 6c6 0 9.5 6 9.5 6a17 17 0 0 1-3.3 4"/><path d="M6.2 8.2A16.6 16.6 0 0 0 2.5 12S6 18 12 18c1 0 1.9-.2 2.7-.5"/><path d="M9.9 9.9a3.2 3.2 0 0 0 4.3 4.3"/></svg>',
    key: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="8" cy="8" r="4"/><path d="M11 11l8.5 8.5M16.5 16.5 19 14M14 14l2-2"/></svg>',
    shield: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M12 3.2 20 6v5.4c0 4.6-3.3 7.7-8 9.4-4.7-1.7-8-4.8-8-9.4V6l8-2.8Z"/><circle cx="12" cy="10.6" r="2.1"/><path d="M8.6 16.4c.7-1.7 1.9-2.5 3.4-2.5s2.7.8 3.4 2.5"/></svg>'
  };

  /* 공통 캐릭터 렌더러가 없으면(구 캐시) 예전 그림으로 대신한다 */
  function charHTML(id, opts) {
    if (KP.char && typeof KP.char.render === 'function') return KP.char.render(id, opts || {});
    return '<img src="img/hero-' + (id === 'daon' ? 'girl' : 'boy') + '.png" alt="" style="height:' +
      ((opts && opts.h) || 260) + 'px">';
  }
  function petOr(id, fallback, cls) {
    var eq = KP.char ? KP.char.equipped(id) : {};
    var pet = KP.char ? KP.char.item(eq.pet) : null;
    if (pet && pet.icon) return '<img class="' + cls + ' adv-pet" src="' + pet.icon + '" alt="">';
    return '<img class="' + cls + '" src="' + fallback + '" alt="">';
  }

  function advShell(inner) {
    return '<div class="adv-auth">' +
      '<div class="adv-scene">' +
        '<div class="adv-side adv-left" aria-hidden="true"><div class="adv-group">' +
          '<img class="adv-chest" src="img/chest.png" alt="">' +
          '<div class="adv-kid">' + charHTML('jihun', { showTitle: false, noPet: true, alt: '지훈 캐릭터' }) + '</div>' +
          petOr('jihun', 'img/pet-dog.png', 'adv-dog') +
        '</div></div>' +
        '<div class="adv-center">' +
          '<a class="adv-logo" href="#" data-act="advReload" aria-label="Kids Planner"><img src="img/logo.png" alt="Kids Planner"></a>' +
          '<div class="adv-banner"><b>우리 아이의 학습 모험 월드</b></div>' +
          '<div class="adv-card">' +
            '<span class="adv-pillar l" aria-hidden="true"><i class="adv-lantern"><b class="rf"></b><b class="bs"></b></i></span>' +
            '<span class="adv-pillar r" aria-hidden="true"><i class="adv-lantern"><b class="rf"></b><b class="bs"></b></i></span>' +
            '<div class="adv-panel" data-auth-body>' + inner + '</div>' +
          '</div>' +
        '</div>' +
        '<div class="adv-side adv-right" aria-hidden="true"><div class="adv-group">' +
          '<div class="adv-kid">' + charHTML('daon', { showTitle: false, noPet: true, alt: '다온 캐릭터' }) + '</div>' +
          petOr('daon', 'img/pet-duck.png', 'adv-duck') +
        '</div></div>' +
        '<div class="adv-ground" aria-hidden="true"></div>' +
      '</div></div>';
  }

  function advSyncLine() {
    var info = cloudChipInfo();
    var on = info.state === 'on' || info.state === 'warn';
    return '<div class="adv-sync"><span class="dot' + (on ? '' : ' off') + '"></span>' + esc(info.text) +
      '<code>' + esc(cloudCode()) + '</code><span style="color:#c2ad8b">·</span>' +
      '<button type="button" class="adv-import" data-act="openImport">다른 가족 코드로 불러오기</button></div>';
  }

  function authScreen() {
    var missing = S.accountsMissing();
    if (!missing.length) return loginScreen();
    if (KP.ui.authView === 'setup') return setupScreen();
    if (KP.ui.authView === 'login') return loginScreen();
    /* 부모·첫째 계정이 있으면 로그인 화면 + 만들기 안내(둘째만 빠진 경우) */
    if (missing.indexOf('parent') < 0 && missing.indexOf('jihun') < 0) return loginScreen();
    if (KP.ui.authProbe === 'checking') return probeScreen();
    if (KP.ui.authProbe === 'none') { KP.ui.authView = 'setup'; return setupScreen(); }
    KP.ui.authView = 'login';
    return loginScreen();
  }

  function probeScreen() {
    return advShell(
      '<div class="adv-title"><span class="crown" aria-hidden="true">☁️</span>가족 기록을 찾는 중…</div>' +
      '<div class="adv-sub">서버(soso-home)에 저장된 가족 기록이 있는지 살펴봐요</div>' +
      '<div class="adv-progress"><div class="adv-cc">☁️</div><div class="adv-bar"><i></i></div>' +
      '<div class="adv-note">기록이 있으면 계정을 새로 만들지 않고 바로 로그인해요</div></div>' +
      advSyncLine()
    );
  }

  function loginScreen() {
    var probeNote = '';
    if (KP.ui.authProbe === 'found') {
      probeNote = '<div class="adv-note good">☁️ 서버에 가족 기록이 있어요' +
        (KP.ui.remoteAccounts ? ' (계정 ' + KP.ui.remoteAccounts + '개)' : '') +
        ' · 아이디를 넣으면 이 기기로 내려와요</div>';
    } else if (KP.ui.authProbe === 'error') {
      var perr = String(KP.ui.probeError || '');
      var isRule = /규칙|permission/i.test(perr);
      probeNote = '<div class="adv-note warn">☁️ 서버에 연결하지 못했어요' +
        (perr ? ' · ' + esc(perr.replace(' 아래 규칙을 콘솔에 게시해 주세요.', '')) : '') + '<br>' +
        (isRule ? '보호자 기기에서 설정 → 기기 간 자동 동기화의 규칙을 게시하면 바로 연결돼요.<br>' : '') +
        '이미 계정이 있으면 그대로 로그인해 보세요.</div>';
    }
    var miss = S.accountsMissing().filter(function (w) { return w !== 'parent'; });
    var missNote = miss.length
      ? '<div class="adv-note warn">⚠️ 이 기기에 아직 없는 계정: <b>' + miss.map(function (w) {
          return esc(S.meta(w).name);
        }).join(' · ') + '</b> — 보호자 계정으로 들어가 설정 → 계정 관리에서 만들 수 있어요</div>'
      : '';

    return advShell('' +
      '<div class="adv-title"><span class="crown" aria-hidden="true">👑</span>모험을 시작할까요?<span class="crown" aria-hidden="true">👑</span></div>' +
      '<div class="adv-sub">공부하고, 미션을 완료하고, 보상을 모아봐요!</div>' +
      '<div class="adv-form" role="form" aria-label="로그인">' +
        '<div class="adv-input">' + AIC.user +
          '<input id="loginId" autocomplete="username" placeholder="아이디를 입력하세요" aria-label="아이디">' +
        '</div>' +
        '<div class="adv-input">' + AIC.lock +
          '<input id="loginPw" type="password" autocomplete="current-password" placeholder="비밀번호를 입력하세요" aria-label="비밀번호">' +
          '<button type="button" class="adv-eye" id="advEye" aria-label="비밀번호 보기" aria-pressed="false">' + AIC.eye + '</button>' +
        '</div>' +
        '<div id="loginErr" role="alert"></div>' +
        '<button type="button" class="adv-go" data-act="doLogin"><span class="tri" aria-hidden="true"></span>모험 시작하기</button>' +
      '</div>' +
      '<div class="adv-links">' +
        '<button type="button" data-act="advFindId">아이 계정 찾기</button><span>|</span>' +
        '<button type="button" data-act="advFindPw">비밀번호 찾기</button>' +
      '</div>' +
      '<div class="adv-two">' +
        '<button type="button" class="adv-btn yellow" data-act="advCreate">' + AIC.key +
          (S.accountsMissing().length ? '빠진 계정 만들기' : '계정 만들기') + '</button>' +
        '<button type="button" class="adv-btn blue" data-act="advParentLogin">' + AIC.shield + '보호자 로그인</button>' +
      '</div>' +
      '<div class="adv-note" id="advHint">아이와 보호자 계정이 따로 있어요 · 보호자는 승인·관리 · <b>' +
        esc(S.meta('jihun').name + '·' + S.meta('daon').name) + '</b>는 자기 화면만 볼 수 있어요</div>' +
      probeNote + missNote + advSyncLine()
    );
  }

  function setupScreen() {
    var roles = S.accountsMissing();
    if (KP.ui.setupStep >= roles.length) KP.ui.setupStep = 0;
    var step = KP.ui.setupStep || 0;
    var role = roles[step];
    if (!role) return loginScreen();
    var info = roleInfo(role);
    var draft = (KP.ui.setup && KP.ui.setup[role]) || {};
    var existing = S.account(role);
    var sugId = draft.id || (existing && existing.id) || (role === 'parent' ? (S.state.family.id || '') : role);
    var fresh = roles.length === 3 && step === 0;
    var steps = roles.map(function (r, i) {
      var cls = i < step ? 'done' : i === step ? 'on' : '';
      return '<span class="' + cls + '">' + (i + 1) + '. ' + esc(roleInfo(r).short) + '</span>';
    }).join('');

    return advShell('' +
      '<div class="adv-title"><span class="crown" aria-hidden="true">👑</span>' + (fresh ? '가족 계정 만들기' : '계정 만들기') + '</div>' +
      '<div class="adv-sub">' + esc(info.label) + ' 계정의 아이디와 비밀번호를 정해 주세요</div>' +
      '<div class="adv-steps">' + steps + '</div>' +
      '<div class="adv-form">' +
        '<div class="adv-field"><label for="suId">' + esc(info.label) + ' 아이디</label>' +
          '<div class="adv-input">' + AIC.user +
            '<input id="suId" value="' + esc(sugId) + '" placeholder="영문·숫자 4자 이상" autocomplete="off">' +
          '</div></div>' +
        '<div class="adv-field"><label for="suPw">비밀번호</label>' +
          '<div class="adv-input">' + AIC.lock +
            '<input id="suPw" type="password" value="' + esc(draft.pw || '') + '" placeholder="4자 이상" autocomplete="new-password">' +
          '</div></div>' +
        '<div class="adv-field"><label for="suPw2">비밀번호 확인</label>' +
          '<div class="adv-input">' + AIC.lock +
            '<input id="suPw2" type="password" value="' + esc(draft.pw || '') + '" placeholder="한 번 더" autocomplete="new-password">' +
          '</div></div>' +
        '<div id="suErr" role="alert"></div>' +
        '<div class="adv-two">' +
          (step > 0 ? '<button type="button" class="adv-btn yellow" data-act="setupBack">← 이전</button>' : '') +
          '<button type="button" class="adv-btn blue" data-act="setupNext" style="grid-column:' + (step > 0 ? 'auto' : '1 / -1') + '">' +
            (step === roles.length - 1 ? '계정 만들기 완료' : '다음') + '</button>' +
        '</div>' +
      '</div>' +
      '<div class="adv-links"><button type="button" data-act="authShowLogin">← 이미 계정이 있어요 (로그인)</button></div>' +
      '<div class="adv-note">아이디는 서로 겹치지 않게 정해 주세요 · 비밀번호는 해시로만 저장돼요</div>' +
      advSyncLine()
    );
  }

  /* 비밀번호 보기 토글 — 로그인 화면을 그릴 때마다 다시 붙인다 */
  function bindAuth() {
    var eye = document.getElementById('advEye');
    var pw = document.getElementById('loginPw');
    if (!eye || !pw || eye.getAttribute('data-bound') === '1') return;
    eye.setAttribute('data-bound', '1');
    eye.addEventListener('click', function () {
      var on = pw.type === 'password';
      pw.type = on ? 'text' : 'password';
      eye.classList.toggle('on', on);
      eye.setAttribute('aria-pressed', on ? 'true' : 'false');
      eye.innerHTML = on ? AIC.eyeOff : AIC.eye;
      pw.focus();
    });
  }

  function setupDraftSave(role) {
    var id = ((document.getElementById('suId') || {}).value || '').trim();
    var pw = (document.getElementById('suPw') || {}).value || '';
    if (!id && !pw) return;
    KP.ui.setup = KP.ui.setup || {};
    KP.ui.setup[role] = { id: id, pw: pw };
  }

  KP.setupBack = function () {
    var roles = S.accountsMissing();
    setupDraftSave(roles[KP.ui.setupStep || 0]);
    KP.ui.setupStep = Math.max(0, (KP.ui.setupStep || 0) - 1);
    KP.render();
  };

  KP.setupNext = function () {
    var roles = S.accountsMissing();
    var role = roles[KP.ui.setupStep || 0];
    if (!role) { KP.ui.setupStep = 0; KP.render(); return; }
    var id = ((document.getElementById('suId') || {}).value || '').trim();
    var pw = (document.getElementById('suPw') || {}).value || '';
    var pw2 = (document.getElementById('suPw2') || {}).value || '';
    var err = document.getElementById('suErr');
    function fail(msg) { if (err) err.innerHTML = '<div class="form-error">' + msg + '</div>'; }
    if (id.length < 4) return fail('아이디를 4자 이상으로 정해 주세요.');
    if (/\s/.test(id)) return fail('아이디에는 띄어쓰기를 넣을 수 없어요.');
    var taken = ['parent', 'jihun', 'daon'].some(function (w) {
      if (w === role) return false;
      var a = S.account(w);
      if (a && a.id.toLowerCase() === id.toLowerCase()) return true;
      var d = KP.ui.setup && KP.ui.setup[w];
      return !!(d && d.id && d.id.toLowerCase() === id.toLowerCase());
    });
    if (taken) return fail('이미 쓰고 있는 아이디예요. 다른 아이디로 정해 주세요.');
    if (pw.length < 4) return fail('비밀번호를 4자 이상으로 정해 주세요.');
    if (pw !== pw2) return fail('비밀번호가 서로 달라요. 다시 확인해 주세요.');

    KP.ui.setup = KP.ui.setup || {};
    KP.ui.setup[role] = { id: id, pw: pw };

    if ((KP.ui.setupStep || 0) < roles.length - 1) {
      KP.ui.setupStep = (KP.ui.setupStep || 0) + 1;
      KP.render();
      return;
    }

    /* 마지막 단계: 해시해서 세 계정을 한 번에 저장 */
    var jobs = roles.map(function (r) {
      return S.hashText(KP.ui.setup[r].pw).then(function (h) {
        return { who: r, id: KP.ui.setup[r].id, pw: h };
      });
    });
    Promise.all(jobs).then(function (list) {
      list.forEach(function (x) {
        S.state.accounts[x.who] = {
          id: x.id, pw: x.pw, role: x.who === 'parent' ? 'parent' : 'kid', createdAt: new Date().toISOString()
        };
      });
      var p = S.account('parent');
      if (p) { S.state.family.id = p.id; S.state.family.pw = p.pw; }
      S.save();
      KP.ui.setup = {}; KP.ui.setupStep = 0;
      KP.session = { role: null, childId: null };
      clearSession();
      KP.ui.mode = 'auth';
      KP.ui.authView = 'login';
      KP.ui.authProbe = 'found';
      KP.render();
      U.toast('계정 3개를 만들었어요. 이제 각자 아이디로 로그인해요');
    });
  };

  function enterAs(who, opts) {
    if (who === 'parent') {
      KP.session = { role: 'parent', childId: KP.ui.childId || S.state.ui.childId || 'jihun' };
      KP.ui.mode = 'parent'; KP.ui.view = 'pdash';
    } else {
      KP.session = { role: who, childId: who };
      S.state.ui.childId = who;
      S.save({ cloud: false });
      KP.ui.mode = 'kid'; KP.ui.view = 'home';
    }
    KP.quiz = null;
    KP.ui.authView = '';
    saveSession();
    KP.render();
    U.toast(roleInfo(who).short + ' 계정으로 들어왔어요' + (opts && opts.remote ? ' · 서버 기록을 불러왔어요' : ''));
  }

  KP.doLogin = function () {
    var id = ((document.getElementById('loginId') || {}).value || '').trim();
    var pw = (document.getElementById('loginPw') || {}).value || '';
    var err = document.getElementById('loginErr');
    var btn = document.querySelector('[data-act="doLogin"]');
    function fail(msg) { if (err) err.innerHTML = '<div class="form-error">' + esc(msg) + '</div>'; }
    function note(msg) { if (err) err.innerHTML = '<div class="hint" style="text-align:center">' + esc(msg) + '</div>'; }
    function busy(on, label) {
      if (!btn) return;
      btn.disabled = !!on;
      btn.textContent = on ? (label || '확인 중…') : '모험 시작하기';
    }
    if (!id || !pw) return fail('아이디와 비밀번호를 입력해 주세요.');
    busy(true);
    /* 1) 이 기기에 저장된 계정 먼저 확인 */
    var who = S.accountById(id);
    var local = who ? S.hashText(pw).then(function (h) {
      var acct = S.account(who);
      return (acct && acct.pw === h) ? who : null;
    }) : Promise.resolve(null);

    local.then(function (okWho) {
      if (okWho) { busy(false); enterAs(okWho); return; }
      var known = who;
      function explain() {
        if (known) {
          fail(roleInfo(known).short + ' 계정의 비밀번호가 맞지 않아요. 부모 계정으로 들어가 설정 → 계정 관리에서 비밀번호를 다시 정해 줄 수 있어요.');
        } else {
          fail('이 기기에 없는 아이디예요. 아이디 또는 비밀번호가 맞지 않아요. 부모 계정으로 들어가 설정 → 계정 관리에서 계정을 만들어 주세요.');
        }
      }
      /* 2) 이 기기에 없으면 서버(families/가족 코드)의 가족 기록에서 확인 */
      if (!S.cloud || (S.cloud.isOff && S.cloud.isOff()) || typeof S.cloud.loginRemote !== 'function') {
        busy(false);
        return explain();
      }
      note('☁️ 서버에서 가족 계정을 확인하고 있어요…');
      /* 이 기기에 가족 계정이 하나라도 있으면, 서버 기록이 더 최신일 때만 인정 */
      var hasLocal = S.accountsMissing().length < 3;
      S.cloud.loginRemote(id, pw, { requireNewer: hasLocal || !!who }).then(function (res) {
        busy(false);
        enterAs(res.role, { remote: true });
      }).catch(function (e) {
        busy(false);
        explain();
      });
    });
  };

  /* ---------------- 다른 기기에서 불러오기 (온보딩·로그인 공통) ---------------- */
  KP.openImport = function () {
    U.modal({
      title: '📥 다른 가족 코드로 불러오기',
      body: '<div class="hint" style="line-height:1.65;margin-bottom:8px">가족 코드만 확인하면 돼요. Firebase 설정(soso-home)은 앱에 이미 들어 있어요. 부모 기기의 <b>설정 → 기기 간 자동 동기화</b>에 보이는 코드를 그대로 넣어 주세요.</div>' +
        '<div class="field"><label>가족 코드</label><input class="input" id="impCode" value="' + esc(cloudCode()) + '" placeholder="soso-kids" autocomplete="off"></div>' +
        '<div class="field"><label>firebaseConfig (비워 두면 기본 soso-home 사용)</label><textarea class="input" id="impConfig" rows="4" placeholder="기본 설정을 쓰면 비워 두세요"></textarea></div>' +
        '<div id="impStatus" class="hint" style="margin-top:4px"></div>',
      footer: '<button class="btn ghost" data-act="closeModal">취소</button><button class="btn" data-act="doImport">불러오기</button>'
    });
  };

  KP.doImport = function () {
    var code = (document.getElementById('impCode') || {}).value || '';
    var cfg = (document.getElementById('impConfig') || {}).value || '';
    var st = document.getElementById('impStatus');
    if (!S.cloud || typeof S.cloud.pullOnce !== 'function') {
      if (st) st.textContent = '지금은 불러오기를 쓸 수 없어요.';
      return;
    }
    if (st) { st.style.color = ''; st.textContent = 'Firebase에서 불러오는 중이에요…'; }
    S.cloud.pullOnce(code, cfg).then(function () {
      U.closeModal();
      try { S.cloud.connect({ force: true }); } catch (e) {}
      KP.session = { role: null, childId: null };
      KP.ui.mode = 'auth'; KP.ui.view = 'home'; KP.ui.setupStep = 0; KP.ui.setup = {}; KP.quiz = null;
      KP.ui.authView = 'login'; KP.ui.authProbe = 'found';
      KP.render();
      U.toast('가족 데이터를 불러왔어요 · 기존 계정으로 로그인하세요');
    }).catch(function (err) {
      if (st) { st.style.color = '#c0392b'; st.textContent = (err && err.message) || '불러오지 못했어요. 잠시 후 다시 해 주세요.'; }
    });
  };

  /* ---------------- 계정 전환 (부모만) ---------------- */
  KP.viewAsKid = function (id) {
    if (!roleIsParent()) { U.toast('부모 계정으로만 볼 수 있어요'); return; }
    U.closeModal();
    KP.ui.mode = 'kid'; KP.ui.childId = id; KP.ui.view = 'home'; KP.quiz = null;
    S.state.ui.childId = id;   /* 아이 화면들이 읽는 값 — 미리보기 때 다른 아이 화면이 보이지 않게 */
    KP.session.childId = id;
    S.save({ cloud: false });
    saveSession(); KP.render();
  };
  KP.parentToKid = KP.viewAsKid;
  KP.backToParent = function () {
    if (!roleIsParent()) { U.toast('부모 계정으로만 들어갈 수 있어요'); return; }
    KP.ui.mode = 'parent'; KP.ui.view = 'pdash';
    saveSession(); KP.render();
  };
  KP.switchKid = function (id) {
    if (!roleIsParent()) { U.toast('내 계정으로만 들어올 수 있어요. 로그아웃 후 다시 로그인해 주세요'); return; }
    KP.ui.childId = id; KP.ui.view = 'home'; KP.quiz = null;
    S.state.ui.childId = id;
    KP.session.childId = id;
    S.save({ cloud: false });
    saveSession(); KP.render();
  };
  KP.pickParent = function () {
    if (!roleIsParent()) { U.toast('부모 계정으로만 들어갈 수 있어요'); return; }
    KP.ui.mode = 'parent'; KP.ui.view = 'pdash'; saveSession(); KP.render();
  };
  /* 상단 '아이 화면' — 류·둘째 골라 들어가기 (폰에서도 아이별로 열 수 있게) */
  KP.pickKidScreen = function () {
    if (!roleIsParent()) { U.toast('부모 계정으로만 볼 수 있어요'); return; }
    var body = '<div class="hint" style="margin-bottom:10px">누구 화면으로 볼까요? 나간 뒤에는 ← 부모 화면으로 돌아오면 돼요.</div>' +
      ['jihun', 'daon'].map(function (cid) {
        var m = S.meta(cid), c = S.child(cid);
        return '<button class="btn wide" style="justify-content:flex-start;gap:10px;margin-bottom:8px" data-act="parentToKid" data-id="' + cid + '">' +
          '<img src="' + m.avatar + '" alt="" style="height:30px">' +
          '<span style="display:flex;flex-direction:column;align-items:flex-start;line-height:1.3"><b>' + esc(m.label + ' ' + m.name) + ' 화면</b>' +
          '<span class="hint" style="font-size:11px">Lv.' + c.level + ' · ' + won(c.p) + 'P</span></span></button>';
      }).join('');
    U.modal({ title: '아이 화면 보기', body: body, footer: '<button class="btn ghost" data-act="closeModal">닫기</button>' });
  };

  /* ---------------- 앱 셸 ---------------- */
  function shell(mode) {
    var isParent = mode === 'parent';
    var nav = isParent ? NAV_PARENT : NAV_KID;
    var view = KP.ui.view;
    var id = KP.ui.childId;
    var kidHome = !isParent && view === 'home';   /* 아이 홈에서는 사이드 메뉴 대신 홈 카드 */
    var pending = S.pending().length;
    var pUnread = isParent ? S.autoUnread().length : 0;
    var sideNav = nav.map(function (n) {
      var on = n[0] === view;
      var cnt = n[0] === 'papprove' && pending ? '<span class="cnt">' + pending + '</span>' : '';
      return '<button class="snav-item ' + (on ? 'on' : '') + '" data-act="go" data-view="' + n[0] + '"><span class="ic">' + n[1] + '</span>' + n[2] + cnt + '</button>';
    }).join('');

    var parentSession = KP.session.role === 'parent';
    var preview = !isParent && parentSession;   /* 부모가 자녀 화면 미리보기 중 */
    var switchBlock;
    if (parentSession) {
      switchBlock = '<div class="kidswitch"><div class="ks-l">' + (preview ? '자녀 화면 미리보기' : '아이 화면으로 보기') + '</div><div class="ks-btns parent">' +
        ['jihun', 'daon'].map(function (cid) {
          var m = S.meta(cid);
          var on = preview && cid === id;
          return '<button class="ks-btn parent-btn' + (on ? ' on' : '') + '" data-act="switchToKid" data-id="' + cid + '">' + m.label + ' ' + m.name + ' 화면</button>';
        }).join('') + '</div>' +
        (preview ? '<button class="btn ghost sm wide" style="margin-top:8px" data-act="backToParent">← 부모 화면으로</button>' : '') +
        '</div>';
    } else {
      var mine = S.meta(id), myAcc = S.account(KP.session.role) || { id: '' };
      switchBlock = '<div class="kidswitch"><div class="ks-l">내 계정</div>' +
        '<div class="ks-acct"><img src="' + mine.avatar + '" alt=""><div><b>' + esc(mine.name) + '</b>' +
        '<div class="hint">' + esc(myAcc.id) + ' 계정으로 로그인 중</div></div></div>' +
        '<div class="hint" style="margin-top:6px">다른 계정으로 들어가려면 로그아웃해요</div></div>';
    }

    var brand = '<div class="side-brand"><div class="logo"><img class="g" src="sprites/grass.svg" alt=""><img class="d" src="sprites/diamond.svg" alt=""></div>' +
      '<div><div class="sb-t">우리 아이 플래너</div><div class="sb-s">' +
        (isParent ? '부모 관리 화면' : preview ? '부모 미리보기' : esc(S.meta(id).name) + ' 계정') + '</div></div></div>';

    var footChips = isParent ?
      '<div class="sf-row"><span class="sf-chip">승인 대기 ' + pending + '건</span><span class="sf-chip gold">' + won(S.state.children.jihun.p + S.state.children.daon.p) + ' P</span></div>' :
      '<div class="sf-row"><span class="sf-chip"><span class="lv" style="font-size:10px">LV.' + S.child(id).level + '</span></span>' +
      '<span class="sf-chip gold">' + won(S.child(id).p) + ' P</span></div>';

    var content = '';
    var VIEW_ALIAS = { home: 'kidHome', schedule: 'kidSchedule', missions: 'kidMissions', learn: 'kidLearn', hanja: 'hjMain', shop: 'kidShop', character: 'kidCharacter', game: 'kidGame', growth: 'kidGrowth', books: 'kidBooks', notifications: 'kidNotifications' };
    var fn = KP.views[VIEW_ALIAS[view] || view];
    if (typeof fn === 'function') content = fn();
    else content = '<div class="empty"><div class="em">🧭</div>화면을 찾지 못했어요</div>';

    var mobileNav = isParent ?
      [['pdash', '📊', '대시보드'], ['papprove', '✅', '승인'], ['pmission', '🎯', '미션'], ['pschedule', '📅', '일정'], ['plearn', '📚', '학습'], ['phanja', '🈶', '한자'], ['psettings', '⚙️', '설정']] : [];
    /* 아이 화면은 상단 6메뉴·홈 카드로 모두 이동하므로 하단 탭을 두지 않는다 */
    var tabbarHTML = isParent ? '<nav class="tabbar">' + mobileNav.map(function (n) {
      var on = n[0] === view;
      return '<button class="' + (on ? 'on' : '') + '" data-act="go" data-view="' + n[0] + '"><span class="ic">' + n[1] + '</span>' + n[2] + '</button>';
    }).join('') + '</nav>' : '';

    /* 아이 홈은 승인된 RPG 시안대로 사이드바·상단바 없이 화면 전체를 쓴다.
       모바일 하단 탭은 그대로 남겨 다른 화면으로 쉽게 돌아갈 수 있게 한다. */
    if (kidHome) {
      return '<div class="app khapp">' +
        '<div class="main">' +
          '<div class="page khpage">' + content + '</div>' +
          tabbarHTML +
        '</div></div>';
    }
    /* 한자 탐험월드 — 2026-12-08 시안처럼 로고·6메뉴·종/설정을 화면 안에 직접 그리므로
       사이드바와 앱 상단바 없이 화면 전체를 쓴다. 부모 미리보기도 같은 화면을 쓰고,
       돌아가기(↩)와 아이 전환은 한자 화면 상단·왼쪽 아래에 있다. */
    var hjFull = !isParent && view === 'hanja';
    if (hjFull) {
      return '<div class="app hjfullapp">' +
        '<div class="main">' +
          '<div class="page hjfullpage">' + content + '</div>' +
          tabbarHTML +
        '</div></div>';
    }

    /* 한자 탐험 월드는 화면을 꽉 채워 보여 줌 (부모 미리보기 때는 사이드 메뉴 유지) */
    return '<div class="app' + (!isParent && view !== 'hanja' ? ' kidworld' : '') + (!isParent && view === 'hanja' && !preview ? ' hjfull' : '') + '">' +
      '<aside class="side">' + brand + switchBlock +
        (kidHome ? '' : '<div class="snav">' + sideNav + '</div>') +
        '<div class="side-foot">' + footChips +
          '<button class="logout" data-act="logout">↩ 로그아웃</button>' +
          '<div class="logout" style="font-size:10px;opacity:.7">우리 아이 플래너 v1.10.0</div>' +
        '</div>' +
      '</aside>' +
      '<div class="main">' +
        '<div class="topbar"><div class="tb-t">' + (isParent ? '부모 관리' : esc(S.meta(id).name) + (preview ? ' · 미리보기' : '')) + '</div>' +
          '<div class="tb-r">' + (isParent ? '<button class="btn xs notifbtn" data-act="pgo" data-view="pnotif" aria-label="알림">🔔' + (pUnread ? '<b class="nbadge">' + pUnread + '</b>' : '') + '</button><span class="tb-chip">승인 ' + pending + '</span><button class="btn xs gold" data-act="pickKidScreen">아이 화면</button><button class="btn xs ghost" data-act="logout">로그아웃</button>' :
            '<span class="tb-chip">LV.' + S.child(id).level + '</span><span class="tb-chip">' + won(S.child(id).p) + 'P</span>' +
            (preview ? '<button class="btn xs" data-act="backToParent">부모 화면</button>' : '<button class="btn xs ghost" data-act="logout">로그아웃</button>')) +
          '</div></div>' +
        '<div class="page' + (!isParent && view === 'hanja' ? ' hjpage' : '') + '">' +
          (!isParent && view !== 'home' && view !== 'hanja' ? '<div class="homeback"><button class="btn ghost sm" data-act="go" data-view="home">← 홈으로</button></div>' : '') +
          content + '</div>' +
        tabbarHTML +
      '</div></div>';
  }

  /* ---------------- 이동 ---------------- */
  var KID_VIEWS = ['home', 'schedule', 'missions', 'learn', 'hanja', 'shop', 'character', 'game', 'growth', 'books', 'notifications'];
  KP.go = function (view) {
    /* 아이는 자기 화면 안에서만 이동 */
    if (KP.ui.mode === 'kid' && !roleIsParent() && KID_VIEWS.indexOf(view) < 0) return;
    KP.ui.view = view;
    if (view !== 'learn') KP.quiz = null;
    if (view !== 'hanja') { KP.hjq = null; KP.ui.hjChar = null; }
    KP.render();
  };
  KP.logout = function () {
    clearSession();
    KP.session = { role: null, childId: null };
    KP.ui.mode = 'auth'; KP.ui.view = 'home'; KP.quiz = null;
    KP.render();
  };

  /* ---------------- 아이 홈 설정 (사이드바 없이도 설정·로그아웃 가능) ---------------- */
  KP.openKidSettings = function () {
    var id = KP.activeChild();
    var m = S.meta(id), c = S.child(id);
    if (!m || !c) return;
    var isParentSession = KP.session.role === 'parent';
    var body = '<div style="display:flex;align-items:center;gap:10px">' +
      '<img src="' + m.avatar + '" alt="" style="height:44px">' +
      '<div><b style="font-size:15px">' + esc(m.name) + '</b>' +
      '<div class="hint">LV.' + c.level + ' · ' + won(c.p) + 'P · ' + esc(m.grade) + '</div></div></div>' +
      '<div style="display:flex;flex-direction:column;gap:8px;margin-top:14px">' +
        '<button class="btn wide" data-act="goClose" data-view="character">🧑‍🎨 내 캐릭터 보기</button>' +
        '<button class="btn wide" data-act="editName" data-id="' + id + '">✏️ 별명 바꾸기</button>' +
        (isParentSession ?
          '<button class="btn wide" data-act="pickKidScreen">👧 다른 아이 화면 보기</button>' +
          '<button class="btn gold wide" data-act="backToParent">← 부모 화면으로</button>' : '') +
        '<button class="btn ghost wide" data-act="logout">↩ 로그아웃</button>' +
      '</div>' +
      '<div class="hint" style="margin-top:12px">우리 아이 플래너 v1.10.0 · 가족 코드 <b>' + esc(cloudCode()) + '</b></div>';
    U.modal({ title: '⚙️ 설정', body: body, footer: '<button class="btn ghost" data-act="closeModal">닫기</button>' });
  };

  /* ---------------- 아이 별명 바꾸기 ---------------- */
  KP.canEditName = function (id) {
    return KP.session.role === 'parent' || KP.session.role === id;
  };
  KP.openNameEdit = function (id) {
    var m = S.meta(id);
    if (!m) return;
    if (!KP.canEditName(id)) { U.toast('내 별명만 바꿀 수 있어요'); return; }
    var cur = (S.child(id) || {}).name || m.name;
    U.modal({
      title: '✏️ 별명 바꾸기',
      body: '<div class="field"><label>별명</label>' +
        '<input class="input" id="kidNameInput" maxlength="10" value="' + esc(cur) + '" placeholder="예: ' + esc(m.name) + '" autocomplete="off"></div>' +
        '<div class="hint" style="margin-top:2px">1~10자. 홈·상점·캐릭터·리포트 등 모든 화면에 이 별명으로 보여요.</div>',
      footer: '<button class="btn ghost" data-act="closeModal">취소</button><button class="btn" data-act="saveKidName" data-who="' + id + '">저장</button>',
      onMount: function () {
        var el = document.getElementById('kidNameInput');
        if (el) { el.focus(); el.select(); }
      }
    });
  };

  /* ---------------- 액션 ---------------- */
  var ACTIONS = {
    closeModal: function () { U.closeModal(); },
    setupNext: function () { KP.setupNext(); },
    setupBack: function () { KP.setupBack(); },
    doLogin: function () { KP.doLogin(); },
    advReload: function () { KP.ui.authView = 'login'; KP.render(); },
    advCreate: function () {
      if (S.accountsMissing().length) { KP.ui.authView = 'setup'; KP.ui.setupStep = 0; KP.render(); return; }
      U.modal({
        title: '👨‍👩‍👧‍👦 계정 만들기',
        body: '<div class="hint" style="line-height:1.7">이 기기에는 부모·' + esc(S.meta('jihun').name + '·' + S.meta('daon').name) +
          ' 계정 3개가 이미 있어요.<br>빠진 계정이 있으면 <b>보호자 계정으로 로그인 → 설정 → 계정 관리</b>에서 아이디와 비밀번호를 새로 정할 수 있어요.</div>',
        footer: '<button class="btn ghost" data-act="closeModal">닫기</button><button class="btn" data-act="advParentLogin">보호자 로그인</button>'
      });
    },
    advParentLogin: function () {
      var hint = document.getElementById('advHint');
      if (hint) {
        hint.className = 'adv-note good';
        hint.innerHTML = '🛡️ <b>보호자 계정</b> 아이디와 비밀번호를 넣으면 승인·관리 화면으로 들어가요';
      }
      var id = document.getElementById('loginId');
      if (id) id.focus();
    },
    advFindId: function () {
      var rows = ['parent', 'jihun', 'daon'].map(function (w) {
        var a = S.account(w);
        var m = S.meta(w);
        var name = w === 'parent' ? '보호자' : m.name;
        return '<div class="acct-row"><b style="min-width:64px">' + esc(name) + '</b>' +
          (a ? '<span style="font-weight:900;color:#3b2a66">' + esc(a.id) + '</span>'
             : '<span class="hint">이 기기에는 아직 없어요</span>') + '</div>';
      }).join('');
      U.modal({
        title: '🔎 이 기기에 있는 계정',
        body: rows + '<div class="hint" style="margin-top:10px;line-height:1.6">비밀번호는 보여 줄 수 없어요. 아이디가 기억나지 않으면 보호자 계정으로 들어가 <b>설정 → 계정 관리</b>에서 확인해 주세요.</div>',
        footer: '<button class="btn ghost" data-act="closeModal">닫기</button>'
      });
    },
    advFindPw: function () {
      U.modal({
        title: '🔑 비밀번호를 잊었어요',
        body: '<div class="hint" style="line-height:1.75">' +
          '① <b>보호자 계정</b>으로 들어가면 <b>설정 → 계정 관리</b>에서 아이 계정의 비밀번호를 새로 정할 수 있어요.<br>' +
          '② 아이 비밀번호만 잊었다면 보호자 계정으로 위 방법을 쓰면 돼요.<br>' +
          '③ 보호자 비밀번호까지 잊었다면 이 기기에서는 다시 정할 수 없어요. 가족 기록은 서버에 그대로 남아 있어요.</div>' +
          '<div class="notice"><div>☁️ 기록은 지워지지 않아요 — 다시 들어오면 학습 기록·포인트가 그대로예요</div></div>',
        footer: '<button class="btn ghost" data-act="closeModal">닫기</button>' +
          '<button class="btn" data-act="openImport">다른 가족 코드로 불러오기</button>'
      });
    },
    switchToKid: function (d) { KP.viewAsKid(d.id); },
    pickParent: function () { KP.pickParent(); },
    switchKid: function (d) { KP.switchKid(d.id); },
    parentToKid: function (d) { KP.parentToKid(d.id); },
    pickKidScreen: function () { KP.pickKidScreen(); },
    backToParent: function () { U.closeModal(); KP.backToParent(); },
    logout: function () { U.closeModal(); KP.logout(); },
    go: function (d) { KP.go(d.view); },
    goClose: function (d) { U.closeModal(); KP.go(d.view); },
    pgo: function (d) {
      if (!roleIsParent()) return;
      KP.ui.mode = 'parent'; KP.ui.view = d.view; KP.render();
    },
    learnTab: function (d) { KP.ui.learnTab = d.tab; KP.ui.studySubject = null; KP.quiz = null; KP.ui.view = 'learn'; KP.render(); },
    goLearn: function (d) { KP.ui.learnTab = d.tab || 'sheet'; KP.quiz = null; KP.ui.view = 'learn'; KP.render(); },
    schedDow: function (d) { KP.ui.schedDow = Number(d.dow); KP.render(); },
    pdow: function (d) { KP.ui.pdow = Number(d.dow); KP.render(); },
    pchild: function (d) { KP.ui.pchild = d.id; KP.render(); },
    phjLevel: function (d) {
      var id = KP.ui.pchild || 'jihun';
      S.hjSetLevel(id, d.lv, S.hjState(id).goal);
      U.toast(S.meta(id).name + ' · ' + d.lv + '부터 배워요');
      KP.render();
    },
    phjGoal: function (d) {
      var id = KP.ui.pchild || 'jihun';
      S.hjSetLevel(id, S.hjState(id).level, d.lv);
      U.toast('목표를 ' + d.lv + '(으)로 정했어요');
      KP.render();
    },
    goHj: function (d) { KP.goHj(d && d.tab ? d.tab : 'home'); },
    missionAdd: function () { openMissionForm(null); },
    missionEdit: function (d) { openMissionForm(d.id); },
    missionSave: function (d) {
      var el = function (id) { return document.getElementById(id) || {}; };
      var target = el('msTarget').value || (KP.ui.pchild || 'jihun');
      var data = {
        title: el('msTitle').value || '',
        target: el('msGoal').value || '매일 1회',
        icon: el('msIcon').value || '⭐',
        p: el('msP').value,
        xp: el('msXP').value
      };
      var res = d.id ? S.updateMission(KP.ui.pchild || 'jihun', d.id, data) : S.addMission(target, data);
      if (res.error) { U.toast(res.error); return; }
      U.closeModal();
      U.toast(d.id ? '미션을 저장했어요' : '데일리 미션을 추가했어요');
      KP.render();
    },
    missionToggle: function (d) {
      var res = S.toggleMission(KP.ui.pchild || 'jihun', d.id);
      if (res.error) { U.toast(res.error); return; }
      U.toast(res.off ? '아이 화면에서 잠시 껐어요' : '다시 아이 화면에 보여요');
      KP.render();
    },
    missionDelete: function (d) {
      var m = (S.allMissions(KP.ui.pchild || 'jihun') || []).filter(function (x) { return x.id === d.id; })[0];
      U.confirm({ title: '미션 삭제', body: '<b>' + esc(m ? m.title : '이 미션') + '</b>을(를) 지울까요?<br>오늘 기록된 완료 상태도 함께 사라져요.', ok: '삭제', danger: true }).then(function (ok) {
        if (!ok) return;
        var cid = KP.ui.pchild || 'jihun';
        S.deleteMission(cid, d.id);
        try { S.setMissionState(cid, d.id, null); S.save(); } catch (e) {}
        U.toast('미션을 삭제했어요');
        KP.render();
      });
    },
    bookAdd: function () { openBookForm(); },
    bookSave: function () {
      var el = function (id) { return document.getElementById(id) || {}; };
      var res = S.addBook(KP.ui.pchild || 'jihun', {
        title: el('bkTitle').value || '', subject: el('bkSubject').value || '기타',
        unit: el('bkUnit').value || '', cur: el('bkCur').value, total: el('bkTotal').value,
        unitLabel: el('bkLabel').value || '쪽'
      });
      if (res.error) { U.toast(res.error); return; }
      U.closeModal(); U.toast('교재를 추가했어요 · 아이 화면 내 교재에 바로 보여요'); KP.render();
    },
    bookDelete: function (d) {
      U.confirm({ title: '교재 삭제', body: '<b>' + esc(d.title || '이 교재') + '</b>를 목록에서 지울까요?<br>포인트·학습 기록은 그대로 남아요.', ok: '삭제', danger: true }).then(function (ok) {
        if (!ok) return;
        var res = S.deleteBook(KP.ui.pchild || 'jihun', Number(d.i));
        if (res.error) { U.toast(res.error); return; }
        U.toast('교재를 삭제했어요'); KP.render();
      });
    },
    askMission: function (d) {
      var id = KP.activeChild();
      var req = S.requestMission(id, d.id);
      if (req) {
        U.toast('완료! +' + req.p + 'P +' + req.xp + 'XP 받았어요 · 부모님께 알림이 갔어요');
        KP.render();
      } else {
        U.toast('이미 완료한 미션이에요');
      }
    },
    readNotif: function () { S.markRead(KP.activeChild()); KP.render(); },
    startQuiz: function (d) {
      var mode = d.mode;
      if (mode === 'worksheet') KP.startQuiz(mode, { subject: d.subject, unit: d.unit });
      else KP.startQuiz(mode);
    },
    studySubject: function (d) { KP.ui.studySubject = d.id; KP.render(); },
    quizAnswer: function (d) { KP.answerQuiz(Number(d.i)); },
    speak: function (d) { U.speak(d.text); },
    quizNext: function () { KP.quizNext(); },
    quizExit: function () { KP.quizExit(); },
    quizRetry: function () { KP.quizRetry(); },
    shopCat: function (d) { KP.ui.shopCat = d.id; KP.render(); },
    openItem: function (d) { KP.openItem(d.id); },
    doBuy: function (d) { KP.doBuy(d.id); },
    equip: function (d) {
      var id = KP.activeChild(), c = S.child(id);
      if (c.equipped[d.slot] === d.id) S.unequip(id, d.slot);
      else S.equip(id, d.slot, d.id);
      KP.render();
    },
    unequip: function (d) { S.unequip(KP.activeChild(), d.slot); KP.render(); },
    gameStart: function () {
      var id = KP.activeChild();
      if (S.gameStart(id)) { U.toast('게임 시작! 부모님께 알림이 갔어요'); KP.render(); }
    },
    gameStop: function () {
      var id = KP.activeChild();
      var s = S.gameStop(id);
      if (s) { U.toast(s.minutes + '분 사용으로 기록했어요'); KP.render(); }
    },
    manualGame: function () { openManualGame(); },
    approve: function (d) {
      var res = S.approve(d.id);
      if (res.error) U.toast(res.error);
      else U.toast('승인했어요. 포인트를 지급했어요');
      KP.render();
    },
    reject: function (d) { openReject(d.id); },
    approveAll: function () {
      var list = S.pending();
      var ok = 0, fail = 0;
      list.forEach(function (r) { var res = S.approve(r.id); if (res.error) fail++; else ok++; });
      U.toast(ok + '건 승인' + (fail ? ' · ' + fail + '건 실패' : ''));
      KP.render();
    },
    approveTab: function (d) { KP.ui.approveTab = d.tab; KP.render(); },
    pmarkNotif: function () {
      var n = S.markAutoRead();
      U.toast(n ? n + '건 확인했어요' : '확인할 알림이 없어요');
      KP.render();
    },
    blkAdd: function () {
      var id = KP.ui.pchild, dow = schedDow();
      var arr = schedDay(id, dow);
      arr.push({ id: 'b' + Date.now().toString(36) + Math.random().toString(36).slice(2, 5), time: '', end: '', title: schedMode() === 'vacation' ? '새 일정' : '새 시간표', missionId: '' });
      S.save(); KP.render();
    },
    blkDel: function (d) {
      var id = KP.ui.pchild, dow = schedDow();
      schedDay(id, dow).splice(Number(d.i), 1); S.save(); KP.render();
    },
    blkUp: function (d) {
      var id = KP.ui.pchild, dow = schedDow();
      var arr = schedDay(id, dow), i = Number(d.i);
      if (i <= 0) return;
      var t = arr[i - 1]; arr[i - 1] = arr[i]; arr[i] = t;
      S.save(); KP.render();
    },
    blkDown: function (d) {
      var id = KP.ui.pchild, dow = schedDow();
      var arr = schedDay(id, dow), i = Number(d.i);
      if (i >= arr.length - 1) return;
      var t = arr[i + 1]; arr[i + 1] = arr[i]; arr[i] = t;
      S.save(); KP.render();
    },
    copyDay: function () { openCopyDay(); },
    schedMode: function (d) {
      KP.ui.schedMode = d.mode === 'vacation' ? 'vacation' : 'semester';
      KP.render();
    },
    blkSample: function () {
      var id = KP.ui.pchild, dow = schedDow();
      if (schedMode() === 'vacation') {
        S.state.routines[id][dow] = JSON.parse(JSON.stringify(D.ROUTINES[id][dow] || []));
        S.save(); U.toast('방학 기본 루틴을 불러왔어요');
      } else {
        S.state.semester[id][dow] = JSON.parse(JSON.stringify(D.SEMESTER[id][dow] || []));
        S.save(); U.toast('학기 중 기본 시간표를 불러왔어요');
      }
      KP.render();
    },
    saveGemini: function () { KP.saveGemini(); },
    aiGenerate: function () { KP.generateAI(); },
    editName: function (d) { KP.openNameEdit(d.id || KP.session.childId); },
    kidSettings: function () { KP.openKidSettings(); },
    goMath: function () {
      KP.ui.learnTab = 'sheet'; KP.ui.studySubject = 'math'; KP.quiz = null;
      KP.ui.view = 'learn'; KP.render();
    },
    openImport: function () { KP.openImport(); },
    doImport: function () { KP.doImport(); },
    saveKidName: function (d) {
      var who = d.who;
      if (!KP.canEditName(who)) { U.toast('내 별명만 바꿀 수 있어요'); return; }
      var el = document.getElementById('kidNameInput') || document.getElementById('kidName_' + who);
      if (!el) return;
      var res = S.setChildName(who, el.value);
      if (res.error) { U.toast(res.error); return; }
      U.closeModal();
      U.toast('별명을 "' + res.name + '"로 저장했어요');
      KP.render();
    },
    delUnit: function (d) {
      var id = KP.ui.pchild;
      U.confirm({ title: 'AI 문제 삭제', body: '이 단원의 AI 문제를 지울까요?', ok: '삭제', danger: true }).then(function (ok) {
        if (!ok) return;
        try { delete S.state.customQuestions[id][d.subject][d.unit]; } catch (e) {}
        S.save(); KP.render();
      });
    },
    toggleSell: function (d) {
      var it = S.state.shop.filter(function (x) { return x.id === d.id; })[0];
      if (!it) return;
      it.sell = it.sell === false;
      S.save(); KP.render();
    },
    addItem: function () { KP.addItem(); },
    saveItem: function () { KP.saveItem(); },
    backup: function () { U.download('우리아이플래너_백업_' + S.today() + '.json', S.exportJson()); U.toast('백업 파일을 내려받았어요'); },
    resetAll: function () {
      U.confirm({ title: '모든 데이터 초기화', body: '미션·포인트·학습 기록·계정이 모두 지워져요. 되돌릴 수 없습니다.<br>먼저 백업을 받아 두세요.', ok: '초기화', danger: true }).then(function (ok) {
        if (!ok) return;
        S.reset(); clearSession();
        KP.session = { role: null, childId: null };
        KP.ui.mode = 'auth'; KP.ui.setupStep = 0; KP.ui.setup = {}; KP.render();
      });
    },
    saveFirebase: function () {
      var code = ((document.getElementById('fbCode') || {}).value || '').trim();
      var text = (document.getElementById('fbConfig') || {}).value || '';
      var cfg = S.cloud.parseConfig(text);
      if (text.trim() && !cfg) { U.toast('firebaseConfig를 읽지 못했어요. 콘솔에서 통째로 복사해 붙여넣거나, 비워 두면 기본 설정을 써요.'); return; }
      S.state.settings.firebase = {
        config: cfg || null,
        code: code || '',
        enabled: true, auto: true, off: false,
        lastSyncAt: S.state.settings.firebase.lastSyncAt || ''
      };
      S.save({ cloud: false });
      if (S.cloud.unsub) { try { S.cloud.unsub(); } catch (e) {} }
      S.cloud.ref = null;
      S.cloud.connect({ force: true });
      U.toast('자동 동기화를 다시 시작했어요');
      KP.render();
    },
    firebaseOff: function () { ACTIONS.toggleSync(); },
    toggleSync: function () {
      var C = S.cloud;
      if (!C.isOff()) {
        U.confirm({ title: '자동 동기화 끄기', body: '이 기기에서만 기록하게 돼요. 다른 기기와 더 이상 자동으로 맞춰지지 않아요.', ok: '끄기', danger: true }).then(function (ok) {
          if (!ok) return;
          S.state.settings.firebase.off = true;
          S.state.settings.firebase.enabled = false;
          S.save({ cloud: false });
          if (C.unsub) { try { C.unsub(); } catch (e) {} }
          C.ref = null;
          C.setStatus('off', '자동 동기화가 꺼져 있어요');
          U.toast('자동 동기화를 껐어요');
          KP.render();
        });
        return;
      }
      S.state.settings.firebase.off = false;
      S.state.settings.firebase.enabled = true;
      S.state.settings.firebase.auto = true;
      S.save({ cloud: false });
      C.connect({ force: true });
      U.toast('자동 동기화를 다시 켰어요');
      KP.render();
    },
    syncNow: function () {
      if (S.cloud.isOff()) { U.toast('자동 동기화가 꺼져 있어요 · 아래에서 다시 켜 주세요'); return; }
      S.cloud.syncNow().then(function (res) {
        if (res && res.connecting) U.toast('연결을 시작했어요 · 잠시 뒤 상태를 확인해 주세요');
        else U.toast('지금 동기화했어요');
        KP.paintCloud();
      }).catch(function (e) {
        U.toast((e && e.message) || '동기화하지 못했어요');
        KP.paintCloud();
        if (KP.ui.mode === 'parent' && KP.ui.view === 'psettings') KP.render();
      });
    },
    openFamilyCode: function () {
      U.modal({
        title: '👨‍👩‍👧 가족 코드',
        body: '<div class="hint" style="line-height:1.6">같은 코드를 쓰는 기기끼리 같은 기록을 봐요. 기본값은 <b>' + esc(S.cloud.baseCode()) + '</b>이고, 바꾸면 Firestore 보안 규칙의 코드도 같이 바꿔 주세요.</div>' +
          '<div class="field"><label>가족 코드</label><input class="input" id="familyCodeInput" value="' + esc(S.cloud.baseCode()) + '" autocomplete="off"></div>' +
          '<div class="hint">영문·숫자·- 3자 이상. 바꾼 뒤 새 코드로 다시 동기화돼요.</div>',
        footer: '<button class="btn ghost" data-act="closeModal">취소</button><button class="btn" data-act="saveFamilyCode">저장 후 연결</button>'
      });
    },
    saveFamilyCode: function () {
      var el = document.getElementById('familyCodeInput');
      var code = String((el && el.value) || '').trim();
      if (!/^[A-Za-z0-9_-]{3,40}$/.test(code)) { U.toast('가족 코드는 영문·숫자·- 3자 이상으로 정해 주세요'); return; }
      S.state.settings.firebase.code = code;
      S.state.settings.firebase.enabled = true;
      S.state.settings.firebase.auto = true;
      S.state.settings.firebase.off = false;
      S.save({ cloud: false });
      if (S.cloud.unsub) { try { S.cloud.unsub(); } catch (e) {} }
      S.cloud.ref = null;
      S.cloud.connect({ force: true });
      U.closeModal();
      U.toast('가족 코드를 ' + code + '(으)로 바꿨어요 · 다시 연결 중');
      KP.render();
    },
    copyRules: function () {
      var text = S.cloud.rulesText(S.cloud.baseCode());
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text).then(function () { U.toast('보안 규칙을 복사했어요'); }).catch(function () { U.toast('아래 규칙을 직접 선택해 복사해 주세요'); });
      } else U.toast('아래 규칙을 직접 선택해 복사해 주세요');
    },
    authShowSetup: function () { KP.ui.authView = 'setup'; KP.ui.setupStep = 0; KP.render(); },
    goHome: function () {
      KP.quiz = null;
      if (KP.session && KP.session.role) {
        KP.ui.mode = KP.session.role === 'parent' ? 'parent' : 'kid';
        KP.ui.childId = KP.session.childId || KP.session.role;
        KP.ui.view = KP.session.role === 'parent' ? 'pdash' : 'home';
      }
      KP.render();
    },
    reloadApp: function () { try { location.reload(); } catch (e) {} },
    authShowLogin: function () { KP.ui.authView = 'login'; KP.render(); },
    saveAcct: function (d) {
      var who = d && d.who;
      if (!roleIsParent()) { U.toast('부모 계정으로만 바꿀 수 있어요'); return; }
      if (['parent', 'jihun', 'daon'].indexOf(who) < 0) return;
      var id = ((document.getElementById('acctId_' + who) || {}).value || '').trim();
      var pw = (document.getElementById('acctPw_' + who) || {}).value || '';
      var acct = S.account(who);
      var isNew = !acct;
      if (id.length < 4) { U.toast('아이디는 4자 이상으로 정해 주세요'); return; }
      if (/\s/.test(id)) { U.toast('아이디에는 띄어쓰기를 넣을 수 없어요'); return; }
      var dup = ['parent', 'jihun', 'daon'].some(function (w) {
        if (w === who) return false;
        var a = S.account(w);
        return !!(a && a.id.toLowerCase() === id.toLowerCase());
      });
      if (dup) { U.toast('다른 계정이 쓰는 아이디예요'); return; }
      if (isNew && !pw) { U.toast('새 계정은 비밀번호도 정해 주세요'); return; }
      if (pw && pw.length < 4) { U.toast('비밀번호는 4자 이상으로 정해 주세요'); return; }
      function apply(h) {
        if (isNew) {
          S.state.accounts[who] = { id: id, pw: h, role: who === 'parent' ? 'parent' : 'kid', createdAt: new Date().toISOString() };
          if (who === 'parent') { S.state.family.id = id; S.state.family.pw = h; }
          S.save();
          U.toast(roleInfo(who).label + ' 계정을 새로 만들었어요 · 이제 그 아이디로 로그인해요');
          KP.render();
          return;
        }
        acct.id = id;
        if (h) acct.pw = h;
        if (who === 'parent') {
          S.state.family.id = id;
          if (h) S.state.family.pw = h;
        }
        S.save();
        U.toast(roleInfo(who).label + ' 계정을 저장했어요' + (h ? ' · 새 비밀번호로 로그인해요' : ''));
        KP.render();
      }
      if (pw) S.hashText(pw).then(apply);
      else apply(null);
    }
  };

  var MISSION_ICONS = ['⭐', '📖', '🔤', '🈶', '✏️', '🧹', '🎹', '🏃', '🎨', '🧮', '🗣️', '🛏️', '🥕', '🎯', '🧺', '🐶', '🎵', '🧩'];

  function openMissionForm(editId) {
    var id = KP.ui.pchild || 'jihun';
    var m = editId ? (S.allMissions(id).filter(function (x) { return x.id === editId; })[0] || null) : null;
    var icons = MISSION_ICONS.map(function (ic) {
      return '<option value="' + ic + '"' + (m && m.icon === ic ? ' selected' : '') + '>' + ic + '</option>';
    }).join('');
    var who = m ? '' : '<div class="field"><label>누구에게 추가할까요?</label><select class="select" id="msTarget">' +
      '<option value="' + id + '">' + esc(S.meta(id).label + ' ' + S.meta(id).name) + '만</option>' +
      '<option value="both">' + esc(S.meta('jihun').name + '·' + S.meta('daon').name) + ' 둘 다</option></select></div>';
    U.modal({
      title: m ? '🎯 데일리 미션 수정' : '🎯 데일리 미션 추가',
      body: who +
        '<div class="field"><label>미션 이름</label><input class="input" id="msTitle" maxlength="20" value="' + esc(m ? m.title : '') + '" placeholder="예: 수학 문제집 2장 풀기" autocomplete="off"></div>' +
        '<div class="field"><label>목표 (아이 화면에 보이는 설명)</label><input class="input" id="msGoal" maxlength="24" value="' + esc(m ? m.target : '매일 1회') + '" placeholder="예: 매일 1장" autocomplete="off"></div>' +
        '<div class="grid" style="grid-template-columns:1fr 1fr 1fr;gap:8px">' +
          '<div class="field"><label>아이콘</label><select class="select" id="msIcon">' + icons + '</select></div>' +
          '<div class="field"><label>보상 P</label><input class="input" id="msP" type="number" min="0" step="5" value="' + (m ? m.p : 30) + '"></div>' +
          '<div class="field"><label>보상 XP</label><input class="input" id="msXP" type="number" min="0" step="5" value="' + (m ? m.xp : 10) + '"></div>' +
        '</div>' +
        '<div class="hint">아이가 [완료 요청]을 보내면 보상 승인 목록에 뜨고, 승인하면 P·XP가 지급돼요. 추가하면 아이 화면 데일리 미션에 바로 보여요.</div>',
      footer: '<button class="btn ghost" data-act="closeModal">취소</button><button class="btn" data-act="missionSave" data-id="' + (m ? m.id : '') + '">' + (m ? '저장' : '추가') + '</button>',
      onMount: function () {
        var el = document.getElementById('msTitle');
        if (el) { el.focus(); el.select(); }
      }
    });
  }

  function openBookForm() {
    var id = KP.ui.pchild || 'jihun';
    var subjects = ['수학', '국어', '영어', '과학', '사회', '한자', '기타'];
    U.modal({
      title: '📗 교재 추가 — ' + S.meta(id).label + ' ' + S.meta(id).name,
      body: '<div class="field"><label>교재 이름</label><input class="input" id="bkTitle" maxlength="30" placeholder="예: 빨간펜 수학 6-1" autocomplete="off"></div>' +
        '<div class="grid" style="grid-template-columns:1fr 1fr;gap:8px">' +
          '<div class="field"><label>과목</label><select class="select" id="bkSubject">' + subjects.map(function (s) { return '<option>' + s + '</option>'; }).join('') + '</select></div>' +
          '<div class="field"><label>단위</label><select class="select" id="bkLabel"><option>쪽</option><option>강</option><option>Unit</option><option>장</option></select></div>' +
        '</div>' +
        '<div class="grid" style="grid-template-columns:1fr 1fr;gap:8px">' +
          '<div class="field"><label>지금까지 한 양</label><input class="input" id="bkCur" type="number" min="0" value="0"></div>' +
          '<div class="field"><label>전체 양</label><input class="input" id="bkTotal" type="number" min="1" value="100"></div>' +
        '</div>' +
        '<div class="field"><label>지금 단원 (선택)</label><input class="input" id="bkUnit" maxlength="40" placeholder="예: 3단원 분수의 나눗셈" autocomplete="off"></div>' +
        '<div class="hint">추가하면 아이 화면 [내 교재]에 바로 나오고, 진도는 언제든 고칠 수 있어요.</div>',
      footer: '<button class="btn ghost" data-act="closeModal">취소</button><button class="btn" data-act="bookSave">추가</button>',
      onMount: function () {
        var el = document.getElementById('bkTitle');
        if (el) el.focus();
      }
    });
  }

  function openReject(reqId) {
    U.modal({
      title: '요청 거절',
      body: '<div class="hint">아이에게 보일 거절 사유를 적어 주세요. (비워도 돼요)</div>' +
        '<input class="input" id="rejectReason" placeholder="예: 오늘은 책을 조금 더 읽고 다시 신청해요">',
      footer: '<button class="btn ghost" data-act="closeModal">취소</button><button class="btn danger" data-act="rejectOk" data-id="' + reqId + '">거절하기</button>'
    });
    setTimeout(function () {
      var b = document.querySelector('[data-act="rejectOk"]');
      if (b) b.onclick = function () {
        var reason = (document.getElementById('rejectReason') || {}).value || '';
        S.reject(reqId, reason);
        U.closeModal(); U.toast('거절하고 사유를 보냈어요'); KP.render();
      };
    }, 30);
  }

  function openManualGame() {
    var id = KP.activeChild();
    var left = S.gameLeft(id);
    U.modal({
      title: '게임시간 직접 기록',
      body: '<div class="hint">방금 한 게임 시간을 직접 적어 주세요. (남은 시간 ' + left + '분)</div>' +
        '<div class="field"><label>사용한 시간</label><input class="input" id="mgMin" type="number" min="1" max="' + left + '" value="20"><em class="hint">분</em></div>' +
        '<div class="field"><label>무엇을 했나요? (선택)</label><input class="input" id="mgMemo" placeholder="예: 마인크래프트"></div>',
      footer: '<button class="btn ghost" data-act="closeModal">취소</button><button class="btn green" data-act="mgOk">기록하기</button>'
    });
    setTimeout(function () {
      var b = document.querySelector('[data-act="mgOk"]');
      if (b) b.onclick = function () {
        var min = Number((document.getElementById('mgMin') || {}).value) || 0;
        var memo = (document.getElementById('mgMemo') || {}).value || '';
        var res = S.gameAddManual(id, min, memo);
        U.closeModal();
        if (res.error) { U.toast(res.error); return; }
        U.toast('게임시간을 기록했어요. 부모님께 알림이 갔어요');
        KP.render();
      };
    }, 30);
  }

  function openCopyDay() {
    var id = KP.ui.pchild, dow = schedDow();
    var names = ['일', '월', '화', '수', '목', '금', '토'];
    U.modal({
      title: '다른 요일로 복사',
      body: '<div class="hint">' + names[dow] + '요일 ' + (schedMode() === 'vacation' ? '방학 루틴' : '학기 중 시간표') + '을 어느 요일에 똑같이 넣을까요?</div>' +
        '<div class="daytab" style="flex-wrap:wrap;margin-top:8px">' + names.map(function (n, i) {
          return i === dow ? '' : '<button data-copy="' + i + '">' + n + '</button>';
        }).join('') + '</div>',
      footer: '<button class="btn ghost" data-act="closeModal">닫기</button>'
    });
    setTimeout(function () {
      document.querySelectorAll('[data-copy]').forEach(function (b) {
        b.onclick = function () {
          var t = Number(b.getAttribute('data-copy'));
          var src = JSON.parse(JSON.stringify(schedDay(id, dow) || []));
          if (schedMode() === 'vacation') {
            S.state.routines[id][t] = src;
          } else {
            S.state.semester[id] = S.state.semester[id] || {};
            S.state.semester[id][t] = src;
          }
          S.save(); U.closeModal(); U.toast(names[t] + '요일에 복사했어요'); KP.render();
        };
      });
    }, 30);
  }

  /* ---------------- 변경(change) 이벤트 ---------------- */
  document.addEventListener('change', function (e) {
    var el = e.target.closest('[data-change]');
    if (!el) return;
    var act = el.getAttribute('data-change');
    var d = el.dataset;
    if (act === 'blkTime' || act === 'blkEnd' || act === 'blkTitle' || act === 'blkMission') {
      var id = KP.ui.pchild, dow = schedDow();
      var b = (schedDay(id, dow) || [])[Number(d.i)];
      if (!b) return;
      if (act === 'blkTime') b.time = el.value;
      if (act === 'blkEnd') b.end = el.value;
      if (act === 'blkTitle') b.title = el.value;
      if (act === 'blkMission') b.missionId = el.value;
      S.save(); KP.render();
    }
    if (act === 'setNum') {
      var cid = KP.ui.pchild;
      var r = S.setDailyRate(cid, d.key, el.value);
      if (r.error) U.toast(r.error);
      KP.render();
    }
    if (act === 'missionField') {
      var mcid = KP.ui.pchild || 'jihun';
      var patch = {};
      patch[d.field] = (d.field === 'p' || d.field === 'xp') ? Number(el.value) : el.value;
      var mr = S.updateMission(mcid, d.id, patch);
      if (mr.error) { U.toast(mr.error); return; }
      KP.render();
    }
    if (act === 'studyReward') {
      var cid2 = KP.ui.pchild;
      S.state.settings.studyReward[cid2][d.key] = Math.max(0, Number(el.value) || 0);
      S.save(); KP.render();
    }
    if (act === 'shopPrice') {
      var it = S.state.shop.filter(function (x) { return x.id === d.id; })[0];
      if (it) { it.price = Math.max(0, Number(el.value) || 0); S.save(); KP.render(); }
    }
    if (act === 'missionP' || act === 'missionXp') {
      var mid = KP.ui.pchild;
      var m = S.missions(mid)[Number(d.i)];
      if (m) { if (act === 'missionP') m.p = Math.max(0, Number(el.value) || 0); else m.xp = Math.max(0, Number(el.value) || 0); S.save(); KP.render(); }
    }
    if (act === 'bookField') {
      var bid = KP.ui.pchild;
      var bk = S.books(bid)[Number(d.i)];
      if (bk) {
        if (d.field === 'cur') bk.cur = Math.max(0, Number(el.value) || 0);
        else if (d.field === 'total') bk.total = Math.max(1, Number(el.value) || 1);
        else bk[d.field] = el.value;
        bk.updatedAt = new Date().toISOString();
        S.save(); KP.render();
      }
    }
  });

  /* 복원 파일 */
  document.addEventListener('change', function (e) {
    if (e.target && e.target.id === 'restoreFile') {
      var file = e.target.files && e.target.files[0];
      if (!file) return;
      var reader = new FileReader();
      reader.onload = function () {
        U.confirm({ title: '백업 복원', body: '지금 데이터를 백업 파일 내용으로 바꿀까요?', ok: '복원' }).then(function (ok) {
          if (!ok) return;
          try {
            S.importJson(reader.result);
            U.toast('백업을 복원했어요. 계정으로 다시 로그인해 주세요');
            clearSession(); KP.session = { role: null, childId: null };
            KP.ui.mode = 'auth'; KP.ui.setupStep = 0; KP.ui.setup = {}; KP.render();
          } catch (err) { U.toast('복원하지 못했어요. 백업 파일을 확인해 주세요.'); }
        });
      };
      reader.readAsText(file);
    }
  });

  /* ---------------- 클릭 ---------------- */
  document.addEventListener('click', function (e) {
    var el = e.target.closest('[data-act]');
    if (!el) return;
    var act = el.getAttribute('data-act');
    if (act === 'cmOk' || act === 'cmCancel' || act === 'pinSetOk' || act === 'rejectOk' || act === 'mgOk') return; /* 모달에서 직접 바인딩 */
    var fn = ACTIONS[act];
    if (!fn) return;
    e.preventDefault();
    fn(Object.assign({}, el.dataset), el, e);
  });

  /* ---------------- 게임 타이머 ---------------- */
  var timerId = null;
  function stopTimer() { if (timerId) { clearInterval(timerId); timerId = null; } }
  function startTimer() {
    if (KP.ui.mode !== 'kid') return;
    var id = KP.ui.childId, c = S.child(id);
    if (!c.game.running) return;
    var left = S.gameLeft(id);
    timerId = setInterval(function () {
      var el = document.querySelector('.game-hero .gh-num');
      if (!el) return;
      var started = new Date(c.game.running.startAt).getTime();
      var elSec = Math.floor((Date.now() - started) / 1000);
      var mm = Math.floor(elSec / 60), ss = elSec % 60;
      el.innerHTML = ('0' + mm).slice(-2) + '<small>분</small> ' + ('0' + ss).slice(-2) + '<small>초</small>';
      if (mm >= left) {
        S.gameStop(id);
        U.toast('게임시간을 다 썼어요. 자동으로 종료했어요');
        KP.render();
      }
    }, 1000);
  }

  /* ---------------- 클라우드 콜백 ---------------- */
  global.KP_CLOUD_STATUS = function (st, msg) {
    KP.paintCloud();
  };
  global.KP_CLOUD_APPLIED = function () {
    if (S.accountsMissing().length) {
      clearSession(); KP.session = { role: null, childId: null };
      KP.ui.mode = 'auth';
      if (!KP.ui.authView) KP.ui.authView = 'login';
    } else {
      KP.ui.authProbe = 'found';
      if (KP.session.role && KP.session.role !== 'parent' && !S.account(KP.session.role)) {
        clearSession(); KP.session = { role: null, childId: null }; KP.ui.mode = 'auth'; KP.ui.authView = 'login';
      }
    }
    var quiet = (KP.ui.mode === 'auth') || !!document.querySelector('.modal-bg');
    KP.render();
    if (!quiet) U.toast('다른 기기의 기록을 불러왔어요');
  };

  /* ---------------- 시작 ---------------- */
  function probeRemote() {
    KP.ui.authProbe = 'checking';
    KP.ui.probeError = '';
    if (!S.cloud || typeof S.cloud.probeFamily !== 'function') {
      KP.ui.authProbe = 'error';
      KP.render();
      return;
    }
    S.cloud.probeFamily().then(function (res) {
      KP.ui.authProbe = (res && res.exists) ? 'found' : 'none';
      KP.ui.remoteAccounts = (res && res.accounts) || 0;
    }).catch(function (err) {
      KP.ui.authProbe = 'error';
      KP.ui.probeError = (err && err.message) || '';
    }).then(function () {
      if (KP.ui.mode === 'auth') KP.render();
    });
  }

  function boot() {
    S.load();
    var missing = S.accountsMissing();
    if (missing.length) {
      /* 이 기기에 계정이 없음 → 서버에 가족 기록이 있는지 먼저 확인하고,
         있을 때만 로그인 화면, 없을 때만 계정 만들기로 안내 */
      KP.ui.mode = 'auth'; KP.ui.setupStep = 0; KP.ui.setup = {};
      KP.ui.authView = '';
      KP.ui.authProbe = 'checking';
    } else {
      var sess = readSession();
      var okRole = sess && sess.role && (sess.role === 'parent' || S.account(sess.role));
      if (okRole) {
        KP.session = { role: sess.role, childId: sess.role === 'parent' ? (sess.childId || 'jihun') : sess.role };
        KP.ui.mode = sess.role === 'parent' ? 'parent' : 'kid';
        KP.ui.childId = KP.session.childId;
        KP.ui.view = sess.role === 'parent' ? 'pdash' : 'home';
      } else {
        KP.ui.mode = 'auth';
      }
    }
    KP.render();
    document.addEventListener('keydown', function (e) {
      if (e.key !== 'Enter') return;
      if (KP.ui.mode !== 'auth') return;
      if (document.getElementById('loginPw')) KP.doLogin();
      else if (document.getElementById('suPw2')) KP.setupNext();
    });
    /* 설정을 붙여넣지 않아도 앱을 열면 자동으로 soso-home에 연결 */
    if (S.cloud && !S.cloud.isOff()) S.cloud.connect();
    if (missing.length) probeRemote();

    if ('serviceWorker' in navigator) {
      window.addEventListener('load', function () {
        navigator.serviceWorker.register('sw.js').catch(function () { /* 오프라인 캐시는 없어도 동작 */ });
      });
    }
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();

  KP.ACTIONS = ACTIONS;
  /* 한자 탐험 화면의 액션은 views-hanja.js 에서 미리 등록해 둔다 */
  if (KP.hjActions) Object.assign(ACTIONS, KP.hjActions);
})(window);
