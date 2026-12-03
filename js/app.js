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
    schedDow: null, approveTab: 'pending', pchild: 'jihun', pdow: null,
    authTab: 'login', pinBuf: ''
  }, KP.ui || {});

  KP.quiz = KP.quiz || null;

  var NAV_KID = [
    ['home', '🏠', '홈'],
    ['schedule', '📅', '오늘의 일정'],
    ['missions', '📋', '데일리 미션'],
    ['learn', '📚', '학습 놀이터'],
    ['shop', '🛒', '포인트 상점'],
    ['character', '🧑‍🎨', '내 캐릭터'],
    ['game', '🎮', '게임시간'],
    ['growth', '📈', '나의 성장'],
    ['books', '📗', '내 교재']
  ];
  var NAV_PARENT = [
    ['pdash', '📊', '대시보드'],
    ['papprove', '✅', '보상 승인'],
    ['pschedule', '📅', '일정 관리'],
    ['plearn', '📚', '학습 관리'],
    ['pbooks', '📗', '교재 관리'],
    ['pshop', '🏷️', '상점·가격'],
    ['preport', '📈', '리포트'],
    ['psettings', '⚙️', '설정']
  ];
  var TITLES = {
    home: '홈', schedule: '오늘의 일정', missions: '데일리 미션', learn: '학습 놀이터', shop: '포인트 상점',
    character: '내 캐릭터', game: '게임시간', growth: '나의 성장', books: '내 교재',
    pdash: '대시보드', papprove: '보상 승인', pschedule: '일정 관리', plearn: '학습 관리',
    pbooks: '교재 관리', pshop: '상점·가격', preport: '리포트', psettings: '설정'
  };

  /* ---------------- 세션 ---------------- */
  var SESSION_KEY = 'kidsPlanner.session';
  function saveSession() {
    try { localStorage.setItem(SESSION_KEY, JSON.stringify({ mode: KP.ui.mode, childId: KP.ui.childId, at: Date.now() })); } catch (e) {}
  }
  function clearSession() { try { localStorage.removeItem(SESSION_KEY); } catch (e) {} }
  function readSession() {
    try {
      var raw = localStorage.getItem(SESSION_KEY);
      if (!raw) return null;
      var s = JSON.parse(raw);
      if (!s || !s.at || Date.now() - s.at > 1000 * 60 * 60 * 24 * 30) return null;
      return s;
    } catch (e) { return null; }
  }

  /* ---------------- 렌더 ---------------- */
  KP.render = function () {
    var app = document.getElementById('app');
    if (!app) return;
    stopTimer();
    if (KP.ui.mode === 'auth') { app.innerHTML = authScreen(); }
    else if (KP.ui.mode === 'pick') { app.innerHTML = pickScreen(); }
    else if (KP.ui.mode === 'parent') { app.innerHTML = shell('parent'); }
    else { app.innerHTML = shell('kid'); }
    window.scrollTo(0, 0);
    startTimer();
  };

  /* ---------------- 로그인 ---------------- */
  function authScreen() {
    var f = S.state.family;
    var first = !f.pw;
    var tab = first ? 'signup' : KP.ui.authTab;
    return '<div class="auth-screen"><div class="auth-card">' +
      '<div class="auth-hero"><div class="auth-sign"><div class="cloudlogo">우리 아이 <span>플래너</span></div>' +
      '<div class="cloudsub">공부와 생활을 게임처럼!</div></div></div>' +
      '<div class="auth-body">' +
        (first ? '<div class="auth-note" style="text-align:left;background:#f4efff;border:1px solid #e2d8fa;border-radius:10px;padding:10px 12px">처음 오셨네요! 가족 계정을 만들면 시작할 수 있어요.<br>아이 1명 = 계정 1개 · 첫째·둘째 데이터는 완전히 분리돼요.</div>' :
          '<div class="auth-tabs"><button class="' + (tab === 'login' ? 'on' : '') + '" data-act="authTab" data-tab="login">로그인</button><button class="' + (tab === 'signup' ? 'on' : '') + '" data-act="authTab" data-tab="signup">가족 계정 만들기</button></div>') +
        (tab === 'login' ?
          '<div class="field"><label>가족 아이디</label><input class="input" id="loginId" value="' + esc(f.id) + '" autocomplete="username"></div>' +
          '<div class="field"><label>비밀번호</label><input class="input" id="loginPw" type="password" autocomplete="current-password" placeholder="비밀번호"></div>' +
          '<div id="loginErr"></div>' +
          '<button class="btn wide" data-act="doLogin">로그인</button>' +
          '<div class="auth-note">아이 1명 = 계정 1개 · 첫째·둘째는 따로 저장돼요</div>'
          :
          '<div class="field"><label>가족 아이디</label><input class="input" id="signId" value="' + esc(f.id) + '" placeholder="영문·숫자 4자 이상"></div>' +
          '<div class="field"><label>비밀번호</label><input class="input" id="signPw" type="password" placeholder="4자 이상"></div>' +
          '<div class="field"><label>비밀번호 확인</label><input class="input" id="signPw2" type="password" placeholder="한 번 더"></div>' +
          '<div id="signErr"></div>' +
          '<button class="btn green wide" data-act="doSignup">가족 계정 만들기</button>' +
          '<div class="auth-note">이 기기의 브라우저에만 저장돼요. 폰과 PC를 같이 쓰려면 설정에서 동기화를 켜 주세요.</div>'
        ) +
      '</div></div></div>';
  }

  KP.authTab = function (tab) { KP.ui.authTab = tab; KP.render(); setTimeout(function () { var el = document.getElementById(tab === 'login' ? 'loginId' : 'signId'); if (el) el.focus(); }, 50); };

  KP.doLogin = function () {
    var id = ((document.getElementById('loginId') || {}).value || '').trim();
    var pw = (document.getElementById('loginPw') || {}).value || '';
    var err = document.getElementById('loginErr');
    if (!id || !pw) { if (err) err.innerHTML = '<div class="form-error">아이디와 비밀번호를 입력해 주세요.</div>'; return; }
    global.Store.hashText(pw).then(function (h) {
      if (id !== S.state.family.id || h !== S.state.family.pw) {
        if (err) err.innerHTML = '<div class="form-error">아이디 또는 비밀번호가 맞지 않아요.</div>';
        return;
      }
      KP.ui.mode = 'pick'; saveSession(); KP.render();
    });
  };

  KP.doSignup = function () {
    var id = ((document.getElementById('signId') || {}).value || '').trim();
    var pw = (document.getElementById('signPw') || {}).value || '';
    var pw2 = (document.getElementById('signPw2') || {}).value || '';
    var err = document.getElementById('signErr');
    function fail(msg) { if (err) err.innerHTML = '<div class="form-error">' + msg + '</div>'; }
    if (id.length < 4) return fail('아이디를 4자 이상으로 정해 주세요.');
    if (pw.length < 4) return fail('비밀번호를 4자 이상으로 정해 주세요.');
    if (pw !== pw2) return fail('비밀번호가 서로 달라요. 다시 확인해 주세요.');
    global.Store.hashText(pw).then(function (h) {
      S.state.family.id = id;
      S.state.family.pw = h;
      S.save();
      KP.ui.mode = 'pick'; saveSession(); KP.render();
      U.toast('가족 계정을 만들었어요!');
    });
  };

  /* ---------------- 가족 선택 ---------------- */
  function pickScreen() {
    var kids = ['jihun', 'daon'].map(function (id) {
      var c = S.child(id), m = S.meta(id), need = S.xpNeed(c);
      var done = S.doneCount(id), total = S.missions(id).length;
      return '<button class="pick-card" data-act="pickChild" data-id="' + id + '">' +
        '<div class="pc-img"><img src="' + m.pick + '" alt=""></div>' +
        '<div class="pc-name">' + m.label + ' ' + m.name + ' <span class="lv">LV.' + c.level + '</span></div>' +
        '<div class="pc-meta">' + m.grade + ' · ' + c.xp + ' / ' + need + ' XP</div>' +
        '<div class="pc-bar bar gold"><i style="width:' + pct(c.xp, need) + '%"></i></div>' +
        '<div class="pc-pt">' + won(c.p) + ' P · 오늘 미션 ' + done + '/' + total + '</div>' +
        '</button>';
    }).join('');
    return '<div class="pick-screen"><div class="pick-wrap">' +
      '<div class="pick-head"><div class="logo"><img class="lg" src="sprites/grass.svg" alt=""></div>' +
        '<div class="pick-title">우리 아이 플래너</div>' +
        '<div class="pick-sub">누구의 모험을 시작할까요? 아이마다 포인트·인벤토리가 따로 저장돼요.</div></div>' +
      '<div class="pick-grid">' + kids +
        '<button class="pick-card parent" data-act="pickParent">' +
          '<div class="pc-img">🔐</div>' +
          '<div class="pc-name">부모(관리자)</div>' +
          '<div class="pc-meta">승인 · 가격 조정 · 리포트</div>' +
          (S.state.family.pin ? '<div class="pc-pt" style="color:#ffd76a">PIN 잠금 사용 중</div>' : '<div class="pc-pt" style="color:#bdb0e8">PIN 잠금 꺼짐</div>') +
        '</button>' +
      '</div>' +
      '<div class="pick-foot">아이 화면은 아이 계정으로만 입장 · 부모는 승인·관리만 해요</div>' +
      '<div class="pick-foot"><button class="linkish" data-act="logout">로그아웃</button></div>' +
      '</div></div>';
  }

  KP.pickChild = function (id) {
    KP.ui.childId = id;
    KP.ui.view = 'home';
    KP.quiz = null;
    S.state.ui.childId = id;
    S.save({ cloud: false });
    KP.ui.mode = 'kid'; saveSession(); KP.render();
    if (S.unread(id).length) U.toast(S.unread(id).length + '개의 새 알림이 있어요');
  };

  KP.pickParent = function () {
    if (S.state.family.pin) {
      askPin(function () { KP.ui.mode = 'parent'; KP.ui.view = 'pdash'; saveSession(); KP.render(); });
      return;
    }
    KP.ui.mode = 'parent'; KP.ui.view = 'pdash'; saveSession(); KP.render();
  };

  function askPin(onOk) {
    KP.ui.pinBuf = '';
    U.modal({
      title: '부모님 PIN',
      body: '<div class="hint" style="text-align:center">4자리를 입력해 주세요</div>' +
        '<div class="pin-dots" id="pinDots"><i></i><i></i><i></i><i></i></div>' +
        '<div id="pinErr"></div>' +
        '<div class="pinpad">' + [1, 2, 3, 4, 5, 6, 7, 8, 9].map(function (n) { return '<button data-pin="' + n + '">' + n + '</button>'; }).join('') +
        '<button data-pin="clear">지움</button><button data-pin="0">0</button><button data-pin="close">✕</button></div>',
      onMount: function (bg) {
        function draw() {
          bg.querySelectorAll('#pinDots i').forEach(function (d, i) { d.className = i < KP.ui.pinBuf.length ? 'on' : ''; });
        }
        bg.querySelectorAll('[data-pin]').forEach(function (b) {
          b.onclick = function () {
            var v = b.getAttribute('data-pin');
            if (v === 'clear') KP.ui.pinBuf = '';
            else if (v === 'close') { U.closeModal(); return; }
            else if (KP.ui.pinBuf.length < 4) KP.ui.pinBuf += v;
            draw();
            if (KP.ui.pinBuf.length === 4) {
              if (KP.ui.pinBuf === S.state.family.pin) { U.closeModal(); onOk(); }
              else {
                var e = bg.querySelector('#pinErr');
                if (e) e.innerHTML = '<div class="form-error" style="text-align:center">PIN이 맞지 않아요</div>';
                KP.ui.pinBuf = ''; setTimeout(draw, 150);
              }
            }
          };
        });
      }
    });
  }

  /* ---------------- 앱 셸 ---------------- */
  function shell(mode) {
    var isParent = mode === 'parent';
    var nav = isParent ? NAV_PARENT : NAV_KID;
    var view = KP.ui.view;
    var id = KP.ui.childId;
    var pending = S.pending().length;
    var sideNav = nav.map(function (n) {
      var on = n[0] === view;
      var cnt = n[0] === 'papprove' && pending ? '<span class="cnt">' + pending + '</span>' : '';
      return '<button class="snav-item ' + (on ? 'on' : '') + '" data-act="go" data-view="' + n[0] + '"><span class="ic">' + n[1] + '</span>' + n[2] + cnt + '</button>';
    }).join('');

    var switchBlock = isParent ?
      '<div class="kidswitch"><div class="ks-l">아이 화면으로 보기</div><div class="ks-btns parent">' +
        ['jihun', 'daon'].map(function (cid) {
          var m = S.meta(cid);
          return '<button class="ks-btn parent-btn" data-act="parentToKid" data-id="' + cid + '">' + m.label + ' ' + m.name + ' 화면</button>';
        }).join('') + '</div></div>' :
      '<div class="kidswitch"><div class="ks-l">누구로 볼까요?</div><div class="ks-btns">' +
        ['jihun', 'daon'].map(function (cid) {
          var c = S.child(cid), m = S.meta(cid);
          return '<button class="ks-btn ' + (cid === id ? 'on' : '') + '" data-act="switchKid" data-id="' + cid + '"><img src="' + m.avatar + '" alt=""><span>' + m.label + '</span><small>LV.' + c.level + ' · ' + won(c.p) + 'P</small></button>';
        }).join('') +
        '</div><div class="ks-btns parent" style="margin-top:6px"><button class="ks-btn parent-btn" data-act="pickParent">🔐 부모(관리자)</button></div></div>';

    var brand = '<div class="side-brand"><div class="logo"><img class="g" src="sprites/grass.svg" alt=""><img class="d" src="sprites/diamond.svg" alt=""></div>' +
      '<div><div class="sb-t">우리 아이 플래너</div><div class="sb-s">' + (isParent ? '부모 관리 화면' : '공부와 생활을 게임처럼') + '</div></div></div>';

    var footChips = isParent ?
      '<div class="sf-row"><span class="sf-chip">승인 대기 ' + pending + '건</span><span class="sf-chip gold">' + won(S.state.children.jihun.p + S.state.children.daon.p) + ' P</span></div>' :
      '<div class="sf-row"><span class="sf-chip"><span class="lv" style="font-size:10px">LV.' + S.child(id).level + '</span></span>' +
      '<span class="sf-chip gold">' + won(S.child(id).p) + ' P</span></div>';

    var content = '';
    var VIEW_ALIAS = { home: 'kidHome', schedule: 'kidSchedule', missions: 'kidMissions', learn: 'kidLearn', shop: 'kidShop', character: 'kidCharacter', game: 'kidGame', growth: 'kidGrowth', books: 'kidBooks' };
    var fn = KP.views[VIEW_ALIAS[view] || view];
    if (typeof fn === 'function') content = fn();
    else content = '<div class="empty"><div class="em">🧭</div>화면을 찾지 못했어요</div>';

    var mobileNav = isParent ?
      [['pdash', '📊', '대시보드'], ['papprove', '✅', '승인'], ['pschedule', '📅', '일정'], ['pshop', '🏷️', '가격'], ['psettings', '⚙️', '설정']] :
      [['home', '🏠', '홈'], ['schedule', '📅', '일정'], ['missions', '📋', '미션'], ['learn', '📚', '학습'], ['shop', '🛒', '상점']];

    return '<div class="app">' +
      '<aside class="side">' + brand + switchBlock +
        '<div class="snav">' + sideNav + '</div>' +
        '<div class="side-foot">' + footChips +
          '<button class="logout" data-act="logout">↩ 로그아웃</button>' +
          '<div class="logout" style="font-size:10px;opacity:.7">우리 아이 플래너 v1.0</div>' +
        '</div>' +
      '</aside>' +
      '<div class="main">' +
        '<div class="topbar"><div class="tb-t">' + (isParent ? '부모 관리' : S.meta(id).label + ' ' + S.meta(id).name) + '</div>' +
          '<div class="tb-r">' + (isParent ? '<span class="tb-chip">승인 ' + pending + '</span><button class="btn xs gold" data-act="parentToKid" data-id="jihun">아이 화면</button>' :
            '<span class="tb-chip">LV.' + S.child(id).level + '</span><span class="tb-chip">' + won(S.child(id).p) + 'P</span><button class="btn xs ghost" data-act="pickParent">부모</button>') +
          '</div></div>' +
        '<div class="page">' + content + '</div>' +
        '<nav class="tabbar">' + mobileNav.map(function (n) {
          var on = n[0] === view;
          return '<button class="' + (on ? 'on' : '') + '" data-act="go" data-view="' + n[0] + '"><span class="ic">' + n[1] + '</span>' + n[2] + '</button>';
        }).join('') + '</nav>' +
      '</div></div>';
  }

  /* ---------------- 이동 ---------------- */
  KP.go = function (view) {
    KP.ui.view = view;
    if (view !== 'learn') KP.quiz = null;
    KP.render();
  };
  KP.switchKid = function (id) {
    KP.ui.childId = id; KP.ui.view = 'home'; KP.quiz = null;
    S.state.ui.childId = id; S.save({ cloud: false });
    saveSession(); KP.render();
  };
  KP.parentToKid = function (id) {
    KP.ui.mode = 'kid'; KP.ui.childId = id; KP.ui.view = 'home';
    saveSession(); KP.render();
  };
  KP.logout = function () {
    clearSession(); KP.ui.mode = 'auth'; KP.ui.authTab = 'login'; KP.quiz = null; KP.render();
  };

  /* ---------------- 액션 ---------------- */
  var ACTIONS = {
    closeModal: function () { U.closeModal(); },
    authTab: function (d) { KP.authTab(d.tab); },
    doLogin: function () { KP.doLogin(); },
    doSignup: function () { KP.doSignup(); },
    pickChild: function (d) { KP.pickChild(d.id); },
    pickParent: function () { KP.pickParent(); },
    switchKid: function (d) { KP.switchKid(d.id); },
    parentToKid: function (d) { KP.parentToKid(d.id); },
    logout: function () { KP.logout(); },
    go: function (d) { KP.go(d.view); },
    pgo: function (d) { KP.ui.mode = 'parent'; KP.ui.view = d.view; KP.render(); },
    learnTab: function (d) { KP.ui.learnTab = d.tab; KP.ui.studySubject = null; KP.quiz = null; KP.ui.view = 'learn'; KP.render(); },
    goLearn: function (d) { KP.ui.learnTab = d.tab || 'sheet'; KP.quiz = null; KP.ui.view = 'learn'; KP.render(); },
    schedDow: function (d) { KP.ui.schedDow = Number(d.dow); KP.render(); },
    pdow: function (d) { KP.ui.pdow = Number(d.dow); KP.render(); },
    pchild: function (d) { KP.ui.pchild = d.id; KP.render(); },
    askMission: function (d) {
      var id = S.state.ui.childId;
      var req = S.requestMission(id, d.id);
      if (req) { U.toast('완료 요청을 보냈어요! 부모님 확인을 기다려요'); KP.render(); }
    },
    readNotif: function () { S.markRead(S.state.ui.childId); KP.render(); },
    startQuiz: function (d) {
      var mode = d.mode;
      if (mode === 'worksheet') KP.startQuiz(mode, { subject: d.subject, unit: d.unit });
      else KP.startQuiz(mode);
    },
    quizAnswer: function (d) { KP.answerQuiz(Number(d.i)); },
    quizNext: function () { KP.quizNext(); },
    quizExit: function () { KP.quizExit(); },
    quizRetry: function () { KP.quizRetry(); },
    shopCat: function (d) { KP.ui.shopCat = d.id; KP.render(); },
    openItem: function (d) { KP.openItem(d.id); },
    doBuy: function (d) { KP.doBuy(d.id); },
    equip: function (d) {
      var id = S.state.ui.childId, c = S.child(id);
      if (c.equipped[d.slot] === d.id) S.unequip(id, d.slot);
      else S.equip(id, d.slot, d.id);
      KP.render();
    },
    unequip: function (d) { S.unequip(S.state.ui.childId, d.slot); KP.render(); },
    gameStart: function () {
      var id = S.state.ui.childId;
      if (S.gameStart(id)) { U.toast('게임 시작! 부모님께 알림이 갔어요'); KP.render(); }
    },
    gameStop: function () {
      var id = S.state.ui.childId;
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
    blkAdd: function () {
      var id = KP.ui.pchild, dow = KP.ui.pdow === null || KP.ui.pdow === undefined ? U.todayDow() : KP.ui.pdow;
      S.state.routines[id][dow] = S.state.routines[id][dow] || [];
      S.state.routines[id][dow].push({ id: S.uid('b'), time: '', title: '새 일정', missionId: '' });
      S.save(); KP.render();
    },
    blkDel: function (d) {
      var id = KP.ui.pchild, dow = KP.ui.pdow === null || KP.ui.pdow === undefined ? U.todayDow() : KP.ui.pdow;
      S.state.routines[id][dow].splice(Number(d.i), 1); S.save(); KP.render();
    },
    blkUp: function (d) {
      var id = KP.ui.pchild, dow = KP.ui.pdow === null || KP.ui.pdow === undefined ? U.todayDow() : KP.ui.pdow;
      var arr = S.state.routines[id][dow], i = Number(d.i);
      if (i <= 0) return;
      var t = arr[i - 1]; arr[i - 1] = arr[i]; arr[i] = t;
      S.save(); KP.render();
    },
    blkDown: function (d) {
      var id = KP.ui.pchild, dow = KP.ui.pdow === null || KP.ui.pdow === undefined ? U.todayDow() : KP.ui.pdow;
      var arr = S.state.routines[id][dow], i = Number(d.i);
      if (i >= arr.length - 1) return;
      var t = arr[i + 1]; arr[i + 1] = arr[i]; arr[i] = t;
      S.save(); KP.render();
    },
    copyDay: function () { openCopyDay(); },
    blkSample: function () {
      var id = KP.ui.pchild, dow = KP.ui.pdow === null || KP.ui.pdow === undefined ? U.todayDow() : KP.ui.pdow;
      S.state.routines[id][dow] = JSON.parse(JSON.stringify(D.ROUTINES[id][dow] || []));
      S.save(); U.toast('기본 루틴을 불러왔어요'); KP.render();
    },
    saveGemini: function () { KP.saveGemini(); },
    aiGenerate: function () { KP.generateAI(); },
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
        S.reset(); clearSession(); KP.ui.mode = 'auth'; KP.render();
      });
    },
    saveFirebase: function () {
      var code = ((document.getElementById('fbCode') || {}).value || '').trim();
      var text = (document.getElementById('fbConfig') || {}).value || '';
      var cfg = S.cloud.parseConfig(text);
      if (!cfg) { U.toast('firebaseConfig를 읽지 못했어요. 콘솔에서 통째로 복사해 붙여넣어 주세요.'); return; }
      S.state.settings.firebase = { config: cfg, code: code || ('family-' + S.state.family.id), enabled: true };
      S.save({ cloud: false });
      S.cloud.connect();
      U.toast('Firebase 연결을 시작했어요');
      KP.render();
    },
    firebaseOff: function () {
      S.state.settings.firebase.enabled = false;
      S.save({ cloud: false });
      if (S.cloud.unsub) { try { S.cloud.unsub(); } catch (e) {} }
      S.cloud.setStatus('off', '사용 안 함');
      U.toast('동기화를 껐어요');
      KP.render();
    },
    changePw: function () {
      var pw = (document.getElementById('newPw') || {}).value || '';
      if (pw.length < 4) { U.toast('비밀번호는 4자 이상으로 정해 주세요'); return; }
      S.hashText(pw).then(function (h) { S.state.family.pw = h; S.save(); U.toast('비밀번호를 바꿨어요'); KP.render(); });
    },
    togglePin: function () {
      if (S.state.family.pin) {
        askPin(function () { S.state.family.pin = ''; S.save(); U.toast('PIN 잠금을 껐어요'); KP.render(); });
      } else {
        openSetPin();
      }
    },
    changePin: function () { openSetPin(); }
  };

  function openSetPin() {
    U.modal({
      title: 'PIN 설정',
      body: '<div class="hint">부모 화면에 들어갈 때 쓸 4자리 숫자를 정해 주세요.</div>' +
        '<input class="input" id="pinNew" type="password" inputmode="numeric" maxlength="4" placeholder="4자리 숫자">',
      footer: '<button class="btn ghost" data-act="closeModal">취소</button><button class="btn" data-act="pinSetOk">저장</button>'
    });
    setTimeout(function () {
      var b = document.querySelector('[data-act="pinSetOk"]');
      if (b) b.onclick = function () {
        var v = (document.getElementById('pinNew') || {}).value || '';
        if (!/^\d{4}$/.test(v)) { U.toast('숫자 4자리를 입력해 주세요'); return; }
        S.state.family.pin = v; S.save(); U.closeModal(); U.toast('PIN을 설정했어요'); KP.render();
      };
    }, 30);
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
    var id = S.state.ui.childId;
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
    var id = KP.ui.pchild, dow = KP.ui.pdow === null || KP.ui.pdow === undefined ? U.todayDow() : KP.ui.pdow;
    var names = ['일', '월', '화', '수', '목', '금', '토'];
    U.modal({
      title: '다른 요일로 복사',
      body: '<div class="hint">' + names[dow] + '요일 루틴을 어느 요일에 똑같이 넣을까요?</div>' +
        '<div class="daytab" style="flex-wrap:wrap;margin-top:8px">' + names.map(function (n, i) {
          return i === dow ? '' : '<button data-copy="' + i + '">' + n + '</button>';
        }).join('') + '</div>',
      footer: '<button class="btn ghost" data-act="closeModal">닫기</button>'
    });
    setTimeout(function () {
      document.querySelectorAll('[data-copy]').forEach(function (b) {
        b.onclick = function () {
          var t = Number(b.getAttribute('data-copy'));
          S.state.routines[id][t] = JSON.parse(JSON.stringify(S.state.routines[id][dow] || []));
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
    if (act === 'blkTime' || act === 'blkTitle' || act === 'blkMission') {
      var id = KP.ui.pchild, dow = KP.ui.pdow === null || KP.ui.pdow === undefined ? U.todayDow() : KP.ui.pdow;
      var b = (S.state.routines[id][dow] || [])[Number(d.i)];
      if (!b) return;
      if (act === 'blkTime') b.time = el.value;
      if (act === 'blkTitle') b.title = el.value;
      if (act === 'blkMission') b.missionId = el.value;
      S.save(); KP.render();
    }
    if (act === 'setNum') {
      var cid = KP.ui.pchild;
      S.state.settings[d.key][cid] = Math.max(1, Number(el.value) || 1);
      S.save(); KP.render();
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
    if (act === 'famId') {
      var v = el.value.trim();
      if (v.length >= 4) { S.state.family.id = v; S.save(); }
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
            U.toast('백업을 복원했어요');
            KP.ui.mode = 'pick'; KP.render();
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
    if (KP.ui.mode === 'parent' && KP.ui.view === 'psettings') {
      /* 화면이 떠 있으면 상태만 갱신 */
      var chip = document.querySelector('.card .chip');
      if (chip) chip.textContent = st === 'on' ? '연결됨' : st === 'error' ? '오류' : st === 'connecting' ? '연결 중' : '사용 안 함';
    }
  };
  global.KP_CLOUD_APPLIED = function () {
    KP.render();
    U.toast('다른 기기의 기록을 불러왔어요');
  };

  /* ---------------- 시작 ---------------- */
  function boot() {
    S.load();
    var sess = readSession();
    if (sess && sess.mode && S.state.family.pw) {
      KP.ui.mode = sess.mode === 'parent' && S.state.family.pin ? 'pick' : sess.mode;
      KP.ui.childId = sess.childId || S.state.ui.childId || 'jihun';
      KP.ui.view = sess.mode === 'parent' ? 'pdash' : 'home';
    } else {
      KP.ui.mode = 'auth';
    }
    KP.render();
    document.addEventListener('keydown', function (e) {
      if (e.key !== 'Enter') return;
      if (KP.ui.mode !== 'auth') return;
      if (document.getElementById('loginPw')) KP.doLogin();
      else if (document.getElementById('signPw2')) KP.doSignup();
    });
    if (S.state.settings.firebase && S.state.settings.firebase.enabled) S.cloud.connect();

    if ('serviceWorker' in navigator) {
      window.addEventListener('load', function () {
        navigator.serviceWorker.register('sw.js').catch(function () { /* 오프라인 캐시는 없어도 동작 */ });
      });
    }
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();

  KP.ACTIONS = ACTIONS;
})(window);
