/* ============================================================
   아이 화면
   ============================================================ */
(function (global) {
  'use strict';
  var S = global.Store, D = global.DATA, U = global.KP.ui;
  var esc = U.esc, pct = U.pct, won = U.won;

  var KP = global.KP;
  KP.views = KP.views || {};

  /* 상점 아이템 하나 찾기 (없으면 빈 객체) */
  function khItem(id) {
    if (!id) return {};
    return S.state.shop.filter(function (x) { return x.id === id; })[0] || {};
  }
  /* 다이아 표기 */
  function dWon(n) { return won(n || 0) + 'D'; }

  /* ---------------- 공통 조각 ---------------- */
  function hud(id) {
    var c = S.child(id), m = S.meta(id), need = S.xpNeed(c);
    return '' +
      '<div class="hud">' +
        '<div class="hava"><img src="' + m.avatar + '" alt=""></div>' +
        '<div class="hinfo">' +
          '<div class="hn"><span class="lv">LV.' + c.level + '</span>' + esc(m.name) + ' <span>' + m.grade + '</span>' +
            (KP.canEditName(id) ? ' <button class="linkish" data-act="editName" data-id="' + id + '" title="별명 바꾸기" aria-label="별명 바꾸기" style="font-size:12px">✏️</button>' : '') + '</div>' +
          '<div class="hxp"><div class="bar gold"><i style="width:' + pct(c.xp, need) + '%"></i></div><em>' + c.xp + ' / ' + need + ' XP</em></div>' +
        '</div>' +
        '<div class="hpv">' + won(c.p) + '<small>P</small></div>' +
      '</div>';
  }

  function missionRow(id, m) {
    var st = S.missionState(id, m.id);
    var state = st ? st.state : '';
    var action;
    if (state === 'done') action = '<span class="status-tag done">완료</span>';
    else if (state === 'pending') action = '<span class="status-tag wait">승인 대기</span>';
    else if (m.id === 'hanja') {
      action = '<button class="btn sm gold" data-act="goHj" data-tab="today">한자 탐험</button>';
    } else if (m.id === 'vocab') {
      action = '<button class="btn sm" data-act="goLearn" data-tab="vocab">학습하기</button>';
    } else {
      action = '<button class="btn sm green" data-act="askMission" data-id="' + m.id + '">완료</button>';
    }
    return '' +
      '<div class="mrow ' + (state === 'done' ? 'done' : state === 'pending' ? 'wait' : '') + '">' +
        '<div class="mi-ic">' + esc(m.icon) + '</div>' +
        '<div class="mi-t"><b>' + esc(m.title) + '</b><span>' + esc(m.target) + '</span></div>' +
        '<div class="mi-p"><span class="pchip">' + m.p + 'P</span><span class="xchip">' + m.xp + 'XP</span></div>' +
        '<div class="mi-a">' + action + '</div>' +
      '</div>';
  }

  function secSign(icon, title, note) {
    return '<div class="sec-title kr-sec">' +
      '<span class="kr-sign">' + (icon ? '<span class="kr-ic">' + icon + '</span>' : '') + '<b>' + esc(title) + '</b></span>' +
      (note ? '<span class="kr-note">' + note + '</span>' : '') +
      '</div>';
  }

  function bonusCard(id) {
    var total = S.missions(id).length, done = S.doneCount(id);
    var given = S.bonusGiven(id);
    var b = S.state.settings.bonus;
    return '<div class="bonus-card">' +
      '<img src="sprites/chest.svg" alt="">' +
      '<div class="bt"><b>모두 완료 보너스</b><span>+' + b.p + 'P · 게임시간 +' + b.game + '분</span></div>' +
      '<span class="bp">' + (given ? '받았어요!' : done + ' / ' + total) + '</span>' +
      '</div>';
  }

  function notifBanner(id) {
    var list = S.unread(id);
    if (!list.length) return '';
    var last = list[0];
    return '<div class="kr-notice">' +
      '<div style="display:flex;gap:9px;align-items:flex-start;width:100%">' +
        '<div style="font-size:20px">🔔</div>' +
        '<div style="flex:1;min-width:0">' +
          '<b style="font-size:13px">부모님 알림 ' + list.length + '개</b>' +
          '<div class="hint" style="margin-top:2px">' + esc(last.text) + '</div>' +
        '</div>' +
        '<button class="linkish" data-act="readNotif">확인</button>' +
      '</div></div>';
  }

  /* ---------------- 홈 ---------------- */
  /* 홈 메뉴 카드 8개 — 아이가 쓰는 화면 전부. 카드를 누르면 그 화면으로 바로 가요 */
  /* 오늘의 일정·데일리 미션은 아래 패널과 겹쳐서 카드에서 뺐어요 */
  function kidMenuCards(id) {
    var c = S.child(id), m = S.meta(id);
    var attemptsToday = S.state.attempts.filter(function (a) { return a.childId === id && a.day === S.today(); }).length;
    var hjc = S.hjCounts(id), due = S.hjDueList(id).length;
    var vpd = S.state.settings.vocabPerDay[id] || (id === 'jihun' ? 10 : 3);
    var vpool = (D.VOCAB[id] || []).length;
    var gl = S.gameLeft(id), used = S.gameToday(id);
    var books = S.books(id);
    var avg = books.length ? Math.round(books.reduce(function (a, b) { return a + pct(b.cur, b.total); }, 0) / books.length) : 0;
    var wk = S.weekStats(id), streak = S.streak(id);
    var equipped = Object.keys(c.equipped).filter(function (k) { return c.equipped[k]; }).length;

    var cards = [
      { view: 'learn', act: 'goLearn', tab: 'sheet', ic: '📚', t: '오늘의 학습', cls: 'sky',
        sub: '학습지 · 오답노트',
        val: attemptsToday ? attemptsToday + '세트 풀었어요' : '한 세트 시작해 볼까요?' },
      { view: 'learn', act: 'goLearn', tab: 'vocab', ic: '🔤', t: '영어 탐험 월드', cls: 'mint',
        sub: '오늘의 영단어 ' + vpd + '개',
        val: '도감 ' + vpool + '단어에 도전' },
      { view: 'hanja', ic: '🈶', t: '한자 탐험 월드', cls: 'lilac', goHj: true,
        sub: '도감 ' + hjc.total + ' / ' + hjc.all + '자',
        val: due ? '오늘 복습 ' + due + '자' : '오늘의 한자 ' + S.hjDay(id).chars.length + '자' },
      { view: 'shop', ic: '🛒', t: '포인트 상점', cls: 'pink',
        sub: '아이템 · 게임시간', val: won(c.p) + ' P 있어요' },
      { view: 'character', ic: '🧑‍🎨', t: '내 캐릭터', cls: 'pink',
        sub: 'LV.' + c.level + ' · ' + m.grade, val: '장착 ' + equipped + ' / 5' },
      { view: 'game', ic: '🎮', t: '게임시간', cls: 'gold',
        sub: '오늘 사용 ' + used + '분', val: gl + '분 남았어요' },
      { view: 'growth', ic: '📈', t: '나의 성장', cls: 'sky',
        sub: '이번 주 미션 ' + wk.pct + '%', val: '연속 ' + streak + '일 달성' },
      { view: 'books', ic: '📗', t: '내 교재', cls: 'mint',
        sub: books.length + '권 진행 중', val: books.length ? '평균 ' + avg + '% 했어요' : '교재를 기다려요' }
    ];

    return '<div class="kmenu">' + cards.map(function (x) {
      var act = x.goHj ? ' data-act="goHj" data-tab="home" data-view="hanja"'
        : x.act ? ' data-act="' + x.act + '" data-tab="' + x.tab + '" data-view="' + x.view + '"'
        : ' data-act="go" data-view="' + x.view + '"';
      return '<button class="kcard kc-' + x.cls + '"' + act + '>' +
        '<span class="kh"><span class="ki">' + x.ic + '</span><b>' + esc(x.t) + '</b></span>' +
        '<span class="kb">' +
          '<span class="ksub">' + esc(x.sub) + '</span>' +
          '<span class="kval">' + esc(x.val) + '</span>' +
        '</span>' +
        '</button>';
    }).join('') + '</div>';
  }

  /* 오늘 하루 일정 — 지난 시간은 연하게, 지금 하는 일정은 표시 */
  function daySchedule(id, blocks, semToday, nowMin) {
    return blocks.map(function (b) {
      var stt = b.missionId ? S.missionState(id, b.missionId) : null;
      var doneB = stt && stt.state === 'done';
      var waitB = stt && stt.state === 'pending';
      var p = (b.time || '').split(':'), e = (b.end || '').split(':');
      var sMin = p.length === 2 ? Number(p[0]) * 60 + Number(p[1]) : null;
      var eMin = e.length === 2 ? Number(e[0]) * 60 + Number(e[1]) : null;
      var isNow = sMin !== null && (eMin !== null ? (nowMin >= sMin && nowMin < eMin) : (nowMin >= sMin && nowMin < sMin + 45));
      var isPast = !isNow && (sMin !== null) && (eMin !== null ? nowMin >= eMin : nowMin >= sMin + 45);
      var klabel = U.kindLabel(b.kind || 'school');
      if (klabel && String(b.title).replace(/\s/g, '').indexOf(klabel) === 0) klabel = '';
      return '<div class="sched-row' + (isPast ? ' past' : '') + (isNow ? ' now' : '') + (doneB ? ' done' : '') + '">' +
        '<span class="sr-t mono">' + esc(U.blockTime(b) || b.time || '') + '</span>' +
        '<span class="sr-d"></span>' +
        '<span class="sr-n">' + esc(b.title) +
          (klabel ? ' <span class="ktag ' + esc(b.kind || 'school') + '">' + esc(klabel) + '</span>' : '') + '</span>' +
        '<span class="sr-a">' + (doneB ? '<span class="status-tag done">완료</span>' :
          isNow ? '<span class="status-tag now">지금</span>' :
          waitB ? '<span class="status-tag wait">승인 대기</span>' : '') + '</span>' +
        '</div>';
    }).join('');
  }

  /* ---------------- 홈 (RPG 디자인 v1.6.0) ----------------
     preview-rpg/에서 승인된 시안을 라이브 데이터로 그린다.
     수치·버튼 동작은 모두 기존 Store/KP 액션을 그대로 쓴다. */

  function khMenuBar() {
    var items = [
      { t: '홈', ic: 'nav-home', on: true, act: ' data-act="go" data-view="home"' },
      { t: '학습월드', ic: 'nav-learn', act: ' data-act="goLearn" data-tab="sheet" data-view="learn"' },
      { t: '미션', ic: 'nav-mission', act: ' data-act="go" data-view="missions"' },
      { t: '일정', ic: 'nav-sched', act: ' data-act="go" data-view="schedule"' },
      { t: '교재', ic: 'nav-book', act: ' data-act="go" data-view="books"' },
      { t: '보상상점', ic: 'nav-shop', act: ' data-act="go" data-view="shop"' }
    ];
    return '<nav class="menu">' + items.map(function (x) {
      return '<button type="button" class="' + (x.on ? 'on' : '') + '"' + x.act + '>' +
        '<img src="img/' + x.ic + '.png" alt=""><span>' + x.t + '</span></button>';
    }).join('') + '</nav>';
  }

  function khMissionRow(id, mm) {
    var st = S.missionState(id, mm.id);
    var state = st ? st.state : '';
    var action = '';
    if (state === 'done') action = '';
    else if (state === 'pending') action = '<span class="st">승인 대기</span>';
    else if (mm.id === 'hanja') action = '<button type="button" class="mini" data-act="goHj" data-tab="today">한자 탐험</button>';
    else if (mm.id === 'vocab') action = '<button type="button" class="mini" data-act="goLearn" data-tab="vocab" data-view="learn">학습하기</button>';
    else action = '<button type="button" class="mini" data-act="askMission" data-id="' + mm.id + '">완료</button>';
    return '<div class="mrow ' + (state === 'done' ? 'done' : state === 'pending' ? 'wait' : '') + '">' +
      '<span class="chk"></span>' +
      '<span class="mt">' + esc(mm.title) + '</span>' +
      '<span class="pill p">+' + mm.p + 'P</span><span class="pill x">+' + mm.xp + 'XP</span>' +
      action +
      '</div>';
  }

  function khScheduleRow(id, b, nowMin) {
    var stt = b.missionId ? S.missionState(id, b.missionId) : null;
    var doneB = stt && stt.state === 'done';
    var waitB = stt && stt.state === 'pending';
    var p = (b.time || '').split(':'), e = (b.end || '').split(':');
    var sMin = p.length === 2 ? Number(p[0]) * 60 + Number(p[1]) : null;
    var eMin = e.length === 2 ? Number(e[0]) * 60 + Number(e[1]) : null;
    var isNow = !doneB && sMin !== null && (eMin !== null ? (nowMin >= sMin && nowMin < eMin) : (nowMin >= sMin && nowMin < sMin + 60));
    var mm = b.missionId ? S.mission(id, b.missionId) : null;
    var badge = '';
    if (doneB) badge = '<span class="badge">완료</span>';
    else if (waitB) badge = '<span class="badge wait">대기</span>';
    else if (isNow) badge = '<span class="badge gold">지금</span>';
    else if (mm) badge = '<span class="badge sky">' + mm.p + 'P</span>';
    return '<div class="srow ' + (doneB ? 'done ' : '') + (waitB ? 'wait ' : '') + (isNow ? 'now' : '') + '">' +
      '<span class="dot"></span><span class="t">' + esc(b.time) + '</span><span class="n">' + esc(b.title) + '</span>' + badge +
      '</div>';
  }

  function khLearnRow(icon, name, cur, total, label) {
    var p = total ? pct(cur, total) : 0;
    return '<div class="lrow">' +
      '<img class="li" src="img/ic-' + icon + '.png" alt="">' +
      '<div class="lt"><span class="nm">' + esc(name) + '</span><span class="bar"><i style="width:' + p + '%"></i></span></div>' +
      '<b>' + label + '</b></div>';
  }

  KP.views.kidHome = function () {
    var id = KP.activeChild(), c = S.child(id), m = S.meta(id);
    var missions = S.missions(id), done = S.doneCount(id), total = missions.length;
    var need = S.xpNeed(c), xpPct = pct(c.xp, need);
    var isGirl = id === 'daon';
    var preview = KP.session.role === 'parent';
    var unread = S.unread(id).length;

    /* 오늘의 일정 */
    var semToday = KP.schedMode() === 'semester';
    var routine = KP.schedDay(id, U.todayDow()).filter(function (b) { return b.time; });
    var nowMin = new Date().getHours() * 60 + new Date().getMinutes();
    var schedDone = routine.filter(function (b) {
      var stt = b.missionId ? S.missionState(id, b.missionId) : null;
      return stt && stt.state === 'done';
    }).length;
    var schedRows = routine.map(function (b) { return khScheduleRow(id, b, nowMin); }).join('');

    /* 오늘의 미션 */
    var missionRows = missions.map(function (mm) { return khMissionRow(id, mm); }).join('');
    var mPct = total ? pct(done, total) : 0;
    var bonusGiven = S.bonusGiven(id);
    var bonusP = S.state.settings.bonus.p;

    /* 이번 주 학습 현황 */
    var hq = S.hjQuests(id);
    var v = S.vocabToday(id);
    var vpd = S.state.settings.vocabPerDay[id] || (id === 'jihun' ? 10 : 3);
    var wsd = S.state.settings.worksheetPerDay[id] || 5;
    var mathToday = S.state.attempts.filter(function (a) {
      return a.childId === id && a.day === S.today() && a.subject === 'math';
    }).length;
    var readMin = 0;
    routine.forEach(function (b) {
      if (b.missionId !== 'read') return;
      var stt = S.missionState(id, 'read');
      if (!(stt && stt.state === 'done')) return;
      var mm2 = String(b.title || '').match(/(\d+)\s*분/);
      readMin += mm2 ? Number(mm2[1]) : 20;
    });
    var wk = S.weekStats(id), streak = S.streak(id);
    var engLabel = v.done ? (v.score + ' / ' + v.words.length) : ('0 / ' + v.words.length);

    return '' +
    '<div class="kh">' +
      '<section class="stage">' +
        '<div class="top">' +
          '<a class="logo" href="#" data-act="go" data-view="home" aria-label="Kids Planner"><img src="img/logo.png" alt="Kids Planner"></a>' +
          khMenuBar() +
          '<div class="ktop">' +
            '<button type="button" class="icobtn" data-act="go" data-view="notifications" aria-label="알림">' +
              '<img src="img/ic-bell.png" alt="">' + (unread ? '<i></i>' : '') +
            '</button>' +
            '<button type="button" class="icobtn" data-act="kidSettings" aria-label="설정"><img src="img/ic-gear.png" alt=""></button>' +
          '</div>' +
        '</div>' +
        '<div class="hero">' +
          '<div class="pets" aria-hidden="true">' +
            '<img class="dog" src="img/pet-dog.png" alt="">' +
            '<img class="duck" src="img/pet-duck.png" alt="">' +
          '</div>' +
          '<img class="hchar' + (isGirl ? ' girl' : '') + '" src="img/hero-' + (isGirl ? 'girl' : 'boy') + '.png" data-act="go" data-view="character" title="내 캐릭터 보기" alt="' + esc(m.name) + ' 캐릭터">' +
          '<div class="plate' + (c.equipped && c.equipped.frame ? ' framed' : '') + '">' +
            '<div class="nm">' + esc(m.name) + '<i>👑</i></div>' +
            '<div class="sub">' + esc(String(m.grade).replace(/^초(\d)$/, '초등 $1학년')) + '</div>' +
            '<div class="lv">Lv.' + c.level + '</div>' +
            ((c.equipped && c.equipped.title && khItem(c.equipped.title).title)
              ? '<span class="ptitle">🏅 ' + esc(khItem(c.equipped.title).title) + '</span>' : '') +
            (KP.canEditName(id) ? '<button type="button" class="edit" data-act="editName" data-id="' + id + '" title="별명 바꾸기" aria-label="별명 바꾸기">✏️</button>' : '') +
          '</div>' +
          '<div class="xp">' +
            '<span class="lb">경험치</span>' +
            '<span class="col">' +
              '<span class="track"><i style="width:' + xpPct + '%"></i></span>' +
              '<span class="num">' + won(c.xp) + ' / ' + won(need) + ' <b>(' + xpPct + '%)</b></span>' +
            '</span>' +
          '</div>' +
          '<div class="pts">' +
            '<div class="row" title="코인(P)"><img class="c" src="img/coin.png" alt="코인"><b>' + won(c.p) + '</b>' +
              '<button type="button" class="plus" data-act="go" data-view="shop" aria-label="보상 상점 가기">+</button></div>' +
            '<div class="row" title="다이아(D)"><img class="g" src="img/ic-gem.png" alt="다이아"><b>' + won(c.d || 0) + '</b>' +
              '<button type="button" class="plus" data-act="go" data-view="shop" aria-label="다이아 상점 가기">+</button></div>' +
          '</div>' +
        '</div>' +
      '</section>' +

      '<div class="khcards">' +
        '<section class="row3">' +

          /* 오늘의 일정 */
          '<article class="panel p-sched">' +
            '<div class="head">' +
              '<img class="ttl" src="img/title-sched.png" alt="오늘의 일정">' +
              '<button type="button" class="stepper" data-act="go" data-view="schedule" title="일정 전체 보기">‹ ' + U.dayLabel(S.today()) + ' ›</button>' +
            '</div>' +
            '<div class="slist">' +
              (routine.length ? schedRows :
                '<div class="srow"><span class="n">' + (semToday ? '오늘은 학교 수업이 없어요. 푹 쉬어요!' : '오늘은 일정이 없어요. 푹 쉬어요!') + '</span></div>') +
            '</div>' +
            '<div class="sfoot">' +
              '<span>오늘 일정 ' + schedDone + ' / ' + routine.length + '</span>' +
              '<div class="sbar"><i style="width:' + pct(schedDone, routine.length) + '%"></i></div>' +
            '</div>' +
          '</article>' +

          /* 오늘의 미션 */
          '<article class="panel p-mission wood">' +
            '<div class="mhead">' +
              '<div class="ctitle wood"><span class="cx">오늘의 미션</span><img class="ci" src="img/ic-target.png" alt=""></div>' +
              '<div class="mprog">' +
                '<span class="lbl">전체 진행률 <b>' + done + ' / ' + total + '</b></span>' +
                '<div class="pbar"><i style="width:' + mPct + '%"></i></div>' +
                '<span class="pct">' + mPct + '%</span>' +
              '</div>' +
            '</div>' +
            '<div class="mbody">' +
              '<div class="mlist">' + (missionRows || '<div class="mrow"><span class="mt">오늘 미션이 아직 없어요</span></div>') + '</div>' +
              '<div class="mbar"><i></i></div>' +
              '<aside class="bonus">' +
                '<img src="img/chest.png" alt="보물상자">' +
                (bonusGiven ? '<b>오늘 보너스<br>받았어요!</b><span class="ppill">+' + bonusP + 'P</span>'
                            : '<b>모두 완료하면<br>추가 보상!</b><span class="ppill">+' + bonusP + 'P</span>') +
              '</aside>' +
            '</div>' +
          '</article>' +

          /* 이번 주 학습 현황 */
          '<article class="panel p-learn">' +
            '<div class="head">' +
              '<div class="ctitle"><span class="cx">이번 주 학습 현황</span><img class="ci" src="img/ic-bars.png" alt=""></div>' +
            '</div>' +
            '<div class="llist">' +
              khLearnRow('hanja', '한자 탐험', hq.done, hq.total, hq.done + ' / ' + hq.total) +
              khLearnRow('abc', '영어 탐험', v.done ? v.score : 0, v.words.length, engLabel) +
              khLearnRow('math', '수학 학습지', mathToday, wsd, mathToday + ' / ' + wsd) +
              khLearnRow('reading', '책 읽기', readMin, Math.max(readMin, 45), readMin + '분') +
            '</div>' +
            '<div class="lfoot">이번 주 미션 ' + wk.pct + '% · 연속 ' + streak + '일</div>' +
          '</article>' +
        '</section>' +

        /* 탐험월드 3 + 초록 4버튼 */
        '<section class="row4">' +
          '<button type="button" class="world" data-act="goHj" data-tab="home">' +
            '<img class="sc" src="img/world-hanja.jpg" alt="한자 탐험월드"><span class="tag">한자 탐험월드</span><i class="go"></i></button>' +
          '<button type="button" class="world" data-act="goLearn" data-tab="vocab" data-view="learn">' +
            '<img class="sc" src="img/world-english.jpg" alt="영어 탐험월드"><span class="tag">영어 탐험월드</span><i class="go"></i></button>' +
          '<button type="button" class="world" data-act="goMath">' +
            '<img class="sc" src="img/world-math.jpg" alt="수학 탐험월드"><span class="tag">수학 탐험월드</span><i class="go"></i></button>' +
          '<div class="quad">' +
            '<button type="button" class="q" data-act="go" data-view="books"><img src="img/ic-textbooks.png" alt=""><span>교재 관리</span></button>' +
            '<button type="button" class="q" data-act="go" data-view="growth"><img src="img/ic-chart.png" alt=""><span>학습 기록</span></button>' +
            '<button type="button" class="q" data-act="go" data-view="shop"><img src="img/ic-chest2.png" alt=""><span>보상 상점</span></button>' +
            '<button type="button" class="q" data-act="go" data-view="game"><img src="img/ic-pad2.png" alt=""><span>게임 시간</span></button>' +
          '</div>' +
        '</section>' +
      '</div>' +

      (preview ? '<div class="kh-preview"><span>부모 미리보기 · ' + esc(m.name) + '</span>' +
        '<button type="button" data-act="backToParent">부모 화면으로</button></div>' : '') +
      '<div class="khground"></div>' +
    '</div>';
  };

  /* 미션 목록 스크롤바를 시안처럼 직접 그린다 (렌더 후 호출) */
  KP.khAfter = function () {
    document.querySelectorAll('.kh .mlist').forEach(function (list) {
      var bar = list.parentElement.querySelector('.mbar');
      if (!bar) return;
      var thumb = bar.querySelector('i');
      function measure() {
        var h = list.clientHeight, sh = list.scrollHeight;
        if (sh <= h + 1) { bar.style.display = 'none'; return null; }
        bar.style.display = 'block';
        var th = Math.max(30, Math.round(h * h / sh));
        var top = Math.round((list.scrollTop / (sh - h)) * (h - th));
        thumb.style.height = th + 'px';
        thumb.style.top = top + 'px';
        return { h: h, th: th };
      }
      list.addEventListener('scroll', measure, { passive: true });
      if (window.ResizeObserver) new ResizeObserver(measure).observe(list);
      measure();
      var dragging = false;
      function seek(ev) {
        var mm = measure(); if (!mm) return;
        var rect = bar.getBoundingClientRect();
        var y = ev.clientY - rect.top - mm.th / 2;
        var max = mm.h - mm.th;
        y = Math.max(0, Math.min(max, y));
        list.scrollTop = (y / max) * (list.scrollHeight - mm.h);
      }
      bar.addEventListener('pointerdown', function (ev) { dragging = true; bar.setPointerCapture(ev.pointerId); seek(ev); ev.preventDefault(); });
      bar.addEventListener('pointermove', function (ev) { if (dragging) seek(ev); });
      bar.addEventListener('pointerup', function () { dragging = false; });
    });
  };


  /* ---------------- 일정 ---------------- */
  KP.views.kidSchedule = function () {
    var id = KP.activeChild();
    var dow = (KP.ui.schedDow === undefined || KP.ui.schedDow === null) ? U.todayDow() : KP.ui.schedDow;
    var mode = KP.schedMode();
    var sem = mode === 'semester';
    var blocks = KP.schedDay(id, dow);
    var names = ['일', '월', '화', '수', '목', '금', '토'];
    var nowMin = new Date().getHours() * 60 + new Date().getMinutes();
    var today = U.todayDow();
    var body = blocks.length ? blocks.map(function (b) {
      var stt = b.missionId ? S.missionState(id, b.missionId) : null;
      var done = stt && stt.state === 'done';
      var wait = stt && stt.state === 'pending';
      var parts = (b.time || '').split(':');
      var eparts = (b.end || '').split(':');
      var sMin = dow === today && parts.length === 2 ? Number(parts[0]) * 60 + Number(parts[1]) : null;
      var eMin = eparts.length === 2 ? Number(eparts[0]) * 60 + Number(eparts[1]) : null;
      var isNow = sMin !== null && eMin !== null
        ? (nowMin >= sMin - 5 && nowMin <= eMin)
        : (sMin !== null && nowMin >= sMin - 10 && nowMin < sMin + 45);
      var mission = b.missionId ? S.mission(id, b.missionId) : null;
      var kind = b.kind || 'school';
      var klabel = U.kindLabel(kind);
      if (klabel && String(b.title).replace(/\s/g, '').indexOf(klabel) === 0) klabel = ''; /* 이름과 같은 종류표시는 뺌 */
      return '<div class="tl-row sem ' + (done ? 'done ' : '') + (isNow ? 'now ' : '') +
          (kind === 'after' ? 'afterschool ' : '') + (kind === 'academy' ? 'academy' : '') + '">' +
        '<span class="tt">' + esc(U.blockTime(b) || '--:--') + '</span>' +
        '<span class="dot"></span>' +
        '<span class="tl-t">' + esc(b.title) +
          (klabel ? ' <span class="ktag ' + esc(kind) + '">' + esc(klabel) + '</span>' : '') +
          (mission ? ' <small>' + mission.p + 'P</small>' : '') +
          (isNow ? ' <span class="status-tag wait">지금</span>' : '') +
          (b.note ? '<span class="sem-note">' + esc(b.note) + '</span>' : '') +
        '</span>' +
        '<span class="tl-a">' + (done ? '<span class="status-tag done">완료</span>' : wait ? '<span class="status-tag wait">승인 대기</span>' : (mission ? '<button class="btn xs green" data-act="askMission" data-id="' + mission.id + '">완료</button>' : '')) + '</span>' +
        '</div>';
    }).join('') : '<div class="empty"><div class="em">🌈</div>' + names[dow] + '요일은 ' + (sem ? '학교 수업' : '일정') + '이 없어요.<br>푹 쉬는 날이에요!</div>';

    var headTitle = dow === today ? U.dayLabel(S.today()) : names[dow] + '요일';
    return '' +
      '<div class="page-head"><div class="ph-t"><div class="eyebrow">오늘의 일정</div><div class="h1">' + headTitle + ' <small>' + (sem ? '학기 중 시간표' : '방학 루틴') + '</small></div>' +
      '<div class="sub">' + (sem ? '학교 시간표와 방과후·학원 시간이에요. 시간보다 순서대로 하나씩!' : '방학 동안의 하루 루틴이에요. 오늘도 하나씩 해 봐요!') + '</div></div></div>' +
      '<div class="seg" style="margin-bottom:12px">' +
        '<button class="' + (sem ? 'on' : '') + '" data-act="schedMode" data-mode="semester">🏫  학기 중 시간표</button>' +
        '<button class="' + (!sem ? 'on' : '') + '" data-act="schedMode" data-mode="vacation">🌴 방학 루틴</button>' +
      '</div>' +
      '<div class="daybar"><div class="daytab">' + names.map(function (n, i) {
        return '<button class="' + (i === dow ? 'on' : '') + (i === 0 ? ' sun' : '') + (i === 6 ? ' sat' : '') + '" data-act="schedDow" data-dow="' + i + '">' + n + '</button>';
      }).join('') + '</div>' +
      '<span class="hint" style="margin-left:auto">' + (dow === today ? '오늘' : names[dow] + '요일') + ' · ' + blocks.length + '개 일정</span></div>' +
      '<div class="timeline">' + body + '</div>' +
      (sem ? '' : '<div class="tl-note" style="margin-top:12px"><span class="ic">🔔</span>일정을 끝내고 [완료]를 누르면 부모님 확인 후 포인트가 지급돼요.</div>') +
      (sem ? '' : '<div class="card pad kr-note-card" style="margin-top:16px">' +
        '<b style="font-size:13px">📌 우리 집 방학 규칙</b>' +
        '<div class="hint" style="margin-top:5px;line-height:1.7">· 매일: 영단어 ' + (id === 'jihun' ? '10개' : '3개') + ' + 한자 + 책 읽기<br>· 월·수·금: 수학 데이 (EBS · 기초 개념 · 빨간펜' + (id === 'jihun' ? ' · 상위권 수학' : '') + ')<br>· 화·목: 영어·국어 데이 (EBS · 영어 읽기·문법 · 빨간펜 · 도요새)<br>· 토: 오답노트 + 밀린 공부 · 일: 휴식</div>' +
      '</div>');
  };

  /* ---------------- 미션 ---------------- */
  KP.views.kidMissions = function () {
    var id = KP.activeChild();
    var rows = S.missions(id).map(function (m) { return missionRow(id, m); }).join('');
    var total = S.missions(id).length, done = S.doneCount(id);
    var pending = S.pending(id);
    return '' +
      '<div class="page-head"><div class="ph-t"><div class="eyebrow">데일리 미션</div><div class="h1">오늘의 미션</div>' +
      '<div class="sub">[완료]를 누르면 부모님 확인 → P·XP 지급! 거절되면 다시 도전할 수 있어요.</div></div>' +
      '<div class="ph-a"><span class="chip">' + U.dayLabel(S.today()) + '</span></div></div>' +
      '<div class="grid cols-3">' +
        '<div class="stat"><b>' + done + ' / ' + total + '</b><span>오늘 완료한 미션</span></div>' +
        '<div class="stat gold"><b>' + pending.length + '건</b><span>부모님 승인 대기</span></div>' +
        '<div class="stat mint"><b>' + won(S.child(id).p) + 'P</b><span>내 보유 포인트</span></div>' +
      '</div>' +
      secSign('📋', '미션 목록', '하루 최대 ' + S.missions(id).reduce(function (a, m) { return a + m.p; }, 0) + 'P') +
      '<div class="mlist">' + rows + '</div>' +
      '<div style="margin-top:10px">' + bonusCard(id) + '</div>' +
      (pending.length ? '<div class="card pad kr-pending" style="margin-top:14px">' +
        '<b style="font-size:13px;color:#8a5c00">⏳ 부모님 확인을 기다리는 요청</b>' +
        '<div class="hint" style="margin-top:4px">' + pending.map(function (r) { return esc(r.title); }).join(' · ') + '</div></div>' : '');
  };

  /* ---------------- 학습 (학습지·단어·오답) — 한자는 한자 탐험 월드로 이어짐 ---------------- */
  KP.views.kidLearn = function () {
    if (KP.quiz) return quizScreen();
    var id = KP.activeChild();
    var tab = KP.ui.learnTab || 'sheet';
    if (tab === 'hanja') tab = 'sheet'; /* 예전에 열어 둔 한자 탭은 학습지로 */
    var tabs = [
      ['sheet', '📚 학습지'], ['vocab', '🔤 영단어'], ['hanja', '🈶 한자 탐험'], ['wrong', '📝 오답노트']
    ];
    var head = '<div class="page-head"><div class="ph-t"><div class="eyebrow">오늘의 학습</div><div class="h1">학습 놀이터</div>' +
      '<div class="sub">5문제만 풀어도 좋아요. 틀린 문제는 오답노트에 차곡차곡 쌓여요.</div></div></div>' +
      '<div class="seg" style="margin-bottom:14px">' + tabs.map(function (t) {
        if (t[0] === 'hanja') return '<button data-act="goHj" data-tab="home">' + t[1] + ' →</button>';
        return '<button class="' + (tab === t[0] ? 'on' : '') + '" data-act="learnTab" data-tab="' + t[0] + '">' + t[1] + '</button>';
      }).join('') + '</div>';

    if (tab === 'sheet') return head + sheetTab(id);
    if (tab === 'vocab') return head + vocabTab(id);
    return head + wrongTab(id);
  };

  function sheetTab(id) {
    var subs = S.subjects(id);
    var sid = KP.ui.studySubject || subs[0].id;
    if (!subs.filter(function (s) { return s.id === sid; }).length) sid = subs[0].id;
    var units = S.units(id, sid);
    var subject = subs.filter(function (s) { return s.id === sid; })[0];
    var todayCount = S.state.attempts.filter(function (a) { return a.childId === id && a.day === S.today(); }).length;
    return '' +
      '<div class="learn-hero"><div class="lh-ic">📚</div><div class="lh-t"><b>문제 은행에서 골라 풀어요</b>' +
      '<span>' + S.state.attempts.filter(function (a) { return a.childId === id; }).length + '문제를 지금까지 풀었어요</span></div>' +
      '<div class="lh-p">오늘<b>' + todayCount + '세트</b></div></div>' +
      '<div class="seg" style="margin:14px 0 12px">' + subs.map(function (s) {
        return '<button class="' + (s.id === sid ? 'on' : '') + '" data-act="studySubject" data-id="' + s.id + '">' + esc(s.icon) + ' ' + esc(s.name) + '</button>';
      }).join('') + '</div>' +
      '<div class="unit-grid">' + units.map(function (u) {
        var wrong = S.wrongList(id).filter(function (w) { return w.subject === sid && w.unit === u.id; }).length;
        var tries = S.state.attempts.filter(function (a) { return a.childId === id && a.unit === u.id; });
        var last = tries[0];
        var pr = S.progressOf(id, u.id);
        var genN = (KP.gen && KP.gen.has(u.id)) ? KP.gen.list(u.id).length : 0;
        return '<div class="unit-card">' +
          '<div class="uc-h"><span class="ic">' + esc(subject.icon) + '</span><b>' + esc(u.name) + '</b><span class="tag-soft">' + esc(u.level || '기본') + '</span></div>' +
          '<div class="uc-m"><span class="stage-tag">' + pr.stage + '단계 · ' + esc(D.stageName(pr.stage)) + '</span>' +
            '<span>80% ' + pr.highRuns + '회</span>' + (wrong ? '<span style="color:#b23c1a">오답 ' + wrong + '</span>' : '') + '</div>' +
          '<div class="uc-m"><span>문제 ' + (u.questions.length + genN) + '개' + (genN ? ' (변형 포함)' : '') + '</span>' +
            (last ? '<span>· 지난번 ' + last.correct + '/' + last.total + '</span>' : '<span>· 아직 안 풀었어요</span>') + '</div>' +
          '<div class="uc-f"><button class="btn sm" data-act="startQuiz" data-mode="worksheet" data-subject="' + sid + '" data-unit="' + esc(u.id) + '">' + Math.min(S.state.settings.worksheetPerDay[id] || 5, u.questions.length) + '문제 풀기</button></div>' +
          '</div>';
      }).join('') + '</div>' +
      '<div class="hint" style="margin-top:12px">정답률 80%를 넘으면 포인트·경험치가 바로 들어와요. 80%가 안 되면 보상 없이 오답노트로 복습해요. 같은 단원에서 80%를 3번 넘기면 난이도가 한 단계 올라가요!</div>';
  }

  function vocabTab(id) {
    var v = S.vocabToday(id);
    var lvName = { 1: '기초 필수', 2: '초등 필수', 3: '예비중' };
    return '' +
      '<div class="learn-hero"><div class="lh-ic">🔤</div><div class="lh-t"><b>오늘의 영단어 ' + v.words.length + '개</b>' +
      '<span>먼저 뜻을 보고, 퀴즈로 확인해요</span></div><div class="lh-p">' + (v.done ? '완료<b>' + v.score + '/' + v.total + '</b>' : '도전<b>READY</b>') + '</div></div>' +
      '<div class="vocab-list" style="margin:14px 0">' + v.words.map(function (w) {
        return '<div class="vcard"><span class="vw">' + esc(w.en) + '</span>' + (w.lv ? '<span class="vlv">' + (lvName[w.lv] || '') + '</span>' : '') + '<span class="vk">' + esc(w.ko) + '</span>' +
          '<button class="spk" data-act="speak" data-text="' + esc(w.en) + '" aria-label="' + esc(w.en) + ' 발음 듣기" title="발음 듣기">🔊</button></div>';
      }).join('') + '</div>' +
      '<div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap">' +
        (v.done ? '<span class="status-tag done">오늘 학습 완료 · ' + v.score + ' / ' + v.total + '</span><button class="btn sm ghost" data-act="startQuiz" data-mode="vocab">한 번 더</button>' :
          '<button class="btn green" data-act="startQuiz" data-mode="vocab">확인하기</button>') +
        '<span class="kr-float-hint">맞히면 바로 다음 단어! 틀려도 괜찮아요.</span>' +
      '</div>' +
      (v.done ? '<div class="hint" style="margin-top:10px">완료하면 영단어 미션 승인 요청이 자동으로 만들어져요. 부모님 확인을 기다려요!</div>' : '');
  }

  function wrongTab(id) {
    var stats = S.wrongStats(id);
    var list = S.wrongList(id);
    return '' +
      '<div class="grid cols-4">' +
        '<div class="stat"><b>' + stats.attempts + '세트</b><span>지금까지 푼 학습지</span></div>' +
        '<div class="stat mint"><b>' + stats.pct + '%</b><span>전체 정답률</span></div>' +
        '<div class="stat pink"><b>' + stats.wrongCount + '개</b><span>다시 풀 문제</span></div>' +
        '<div class="stat gold"><b>' + stats.totalQ + '문제</b><span>누적 문제</span></div>' +
      '</div>' +
      (stats.subjectStats.length ? '<div class="card pad" style="margin-top:14px"><div class="card-h" style="padding:0 0 8px"><h3>과목별 정답률</h3></div>' +
        stats.subjectStats.map(function (s) {
          return '<div class="sbar ' + (s.pct < 70 ? 'warn' : '') + '"><span class="lb">' + esc(s.name) + '</span><div class="bar ' + (s.pct < 70 ? 'warn' : '') + '"><i style="width:' + s.pct + '%"></i></div><span class="pc">' + s.pct + '%</span></div>';
        }).join('') + '</div>' : '') +
      (stats.topUnits.length ? secSign('🔥', '많이 틀리는 단원 TOP ' + stats.topUnits.length, '') +
        stats.topUnits.map(function (t, i) {
          return '<div class="rank r' + (i + 1) + '" style="margin-bottom:8px"><div class="rk">' + (i + 1) + '</div>' +
            '<div class="rb"><div class="rt"><b>' + esc(t.unitName) + '</b><span class="c">' + esc(t.subjectName) + '</span></div>' +
            '<div class="rbar2"><i style="width:' + Math.min(100, t.count * 20) + '%"></i></div></div>' +
            '<span class="cnt">오답 ' + t.count + '번</span></div>';
        }).join('') : '') +
      '<div class="sec-title kr-sec"><span class="kr-sign"><span class="kr-ic">📝</span><b>오답노트</b></span><span class="kr-note">' + list.length + '문제</span>' +
        (list.length ? '<button class="btn sm gold" style="margin-left:8px" data-act="startQuiz" data-mode="wrong">틀린 문제만 다시 풀기</button>' : '') + '</div>' +
      (list.length ? list.slice(0, 30).map(function (w) {
        return '<div class="wrong-item" style="margin-bottom:8px"><div class="wi-n">' + w.count + '</div>' +
          '<div class="wi-b"><b>' + U.math(w.q) + '</b><div class="wi-m"><span class="tag-soft">' + esc(w.subjectName) + '</span><span>' + esc(w.unitName) + '</span><span>· ' + U.shortDay(w.lastAt.slice(0, 10)) + ' 틀림</span></div></div>' +
          '<span class="wi-a">오답 ' + w.count + '번</span></div>';
      }).join('') : '<div class="empty"><div class="em">🌱</div>아직 오답이 없어요.<br>학습지를 풀면 틀린 문제가 여기에 모여요!</div>');
  }

  /* ---------------- 퀴즈 엔진 ---------------- */
  function shuffle(arr) {
    var a = arr.slice();
    for (var i = a.length - 1; i > 0; i--) {
      var j = Math.floor(Math.random() * (i + 1));
      var t = a[i]; a[i] = a[j]; a[j] = t;
    }
    return a;
  }
  function makeOptions(correct, pool, n) {
    var opts = [correct];
    pool = shuffle(pool.filter(function (p) { return p !== correct; }));
    for (var i = 0; i < n - 1 && i < pool.length; i++) opts.push(pool[i]);
    while (opts.length < n) opts.push(correct + ' ');
    var sh = shuffle(opts);
    return { options: sh, answer: sh.indexOf(correct) };
  }

  /* ---------------- 단계별 출제 ---------------- */
  function stageLabel(stage) { return stage + '단계 · ' + D.stageName(stage); }

  /* 정적 문제 + 숫자 변형 문제를 단계에 맞춰 고른다 */
  function worksheetEntries(id, subject, unit, stage) {
    var entries = [];
    unit.questions.forEach(function (q, i) {
      entries.push({ q: q, key: [id, subject, unit.id, i].join('|'), stage: q.stage || 2, gen: false });
    });
    if (KP.gen && KP.gen.has(unit.id)) {
      var near = (stage === 1) ? [1, 2] : [stage, stage - 1];
      var made = [];
      try { made = KP.gen.variants(unit.id, near, 2, S.recentSet()); } catch (e) { made = []; }
      made.forEach(function (v) {
        entries.push({ q: v, key: v.qid, stage: v.stage, gen: true });
      });
    }
    return entries;
  }

  /* 현재 단계 위주(현재 3 + 아래 단계 2), 모자라면 옆 단계로 채운다 */
  function pickByStage(entries, stage, n, recent) {
    var used = {}, picked = [];
    var byStage = {};
    entries.forEach(function (e) { (byStage[e.stage] = byStage[e.stage] || []).push(e); });
    function order(list) {
      /* 최근에 낸 문제는 뒤로 밀어 우선 제외 (섞은 뒤 안정 정렬) */
      return shuffle(list).sort(function (a, b) {
        return (recent[a.key] ? 1 : 0) - (recent[b.key] ? 1 : 0);
      });
    }
    function take(list, k) {
      var arr = order(list);
      for (var i = 0; i < arr.length && k > 0; i++) {
        var e = arr[i];
        if (used[e.key]) continue;
        used[e.key] = 1; picked.push(e); k--;
      }
      return k;
    }
    var cur = byStage[stage] || [];
    var wantCur = (stage === 1) ? Math.ceil(n / 2) : Math.max(1, Math.round(n * 0.6));
    take(cur, Math.min(n, wantCur));
    var left = n - picked.length;
    /* 아래 단계 → 위 단계 순서로 채움 */
    var rest = [];
    if (stage === 1) {
      rest = [byStage[2] || []];
    } else {
      for (var s1 = stage - 1; s1 >= 1; s1--) rest.push(byStage[s1] || []);
      rest.push(byStage[stage + 1] || []);
      for (var s2 = stage + 2; s2 <= 5; s2++) rest.push(byStage[s2] || []);
    }
    for (var i = 0; i < rest.length && left > 0; i++) {
      take(rest[i], left);
      left = n - picked.length;
    }
    return picked;
  }

  function buildVocabQuestions(id) {
    var v = S.vocabToday(id);
    var all = D.VOCAB[id];
    var kos = all.map(function (w) { return w[1]; });
    var ens = all.map(function (w) { return w[0]; });
    return v.words.map(function (w, i) {
      if (i % 2 === 0) {
        var o = makeOptions(w.ko, kos, 4);
        return { qid: 'v|' + S.today() + '|' + id + '|' + w.en, q: '‘' + w.en + '’의 뜻은?', options: o.options, answer: o.answer, explain: w.en + ' = ' + w.ko, speak: w.en, speakInPrompt: true };
      }
      var o2 = makeOptions(w.en, ens, 4);
      return { qid: 'v|' + S.today() + '|' + id + '|' + w.en, q: '‘' + w.ko + '’를 영어로 하면?', options: o2.options, answer: o2.answer, explain: w.ko + ' = ' + w.en, speak: w.en, speakInPrompt: false };
    });
  }
  function buildHanjaQuestions(id) {
    var h = S.hanjaToday(id);
    var all = D.HANJA;
    var meanings = all.map(function (c) { return c[1] + ' · ' + c[2]; });
    return h.chars.map(function (c) {
      var correct = c[1] + ' · ' + c[2];
      var o = makeOptions(correct, meanings, 4);
      return { qid: 'h|' + S.today() + '|' + id + '|' + c[0], q: '‘' + c[0] + '’의 음과 뜻으로 알맞은 것은?', options: o.options, answer: o.answer, explain: c[0] + ' = ' + c[1] + ' · ' + c[2] + (c[3] ? ' — ' + c[3] : '') };
    });
  }
  function buildWrongQuestions(id) {
    return S.wrongList(id).slice(0, 15).map(function (w) {
      return { qid: w.qid, q: w.q, options: w.options, answer: w.answer, explain: w.explain, subject: w.subject, subjectName: w.subjectName, unitName: w.unitName };
    });
  }

  KP.startQuiz = function (mode, opts) {
    opts = opts || {};
    var id = KP.activeChild();
    var quiz = { mode: mode, childId: id, idx: 0, answers: [], questions: [], title: '', subtitle: '', answered: false };
    if (mode === 'worksheet') {
      var unit = S.findUnit(id, opts.subject, opts.unit);
      if (!unit) return;
      var stage = S.progressOf(id, opts.unit).stage;
      var n = Math.min(S.state.settings.worksheetPerDay[id] || 5, 20);
      var picked = pickByStage(worksheetEntries(id, opts.subject, unit, stage), stage, n, S.recentSet());
      var subj = (D.BANK[id][opts.subject] || {});
      quiz.subject = opts.subject; quiz.unit = opts.unit;
      quiz.stage = stage; quiz.stageName = D.stageName(stage);
      quiz.title = unit.name; quiz.subtitle = subj.name + ' · ' + stageLabel(stage);
      quiz.questions = picked.map(function (e) {
        return {
          qid: e.key, q: e.q.q, options: e.q.options, answer: e.q.answer, explain: e.q.explain,
          stage: e.stage, gen: !!e.gen
        };
      });
      quiz.reward = S.state.settings.studyReward[id];
      S.noteRecent(picked.map(function (e) { return e.key; }));
    } else if (mode === 'vocab') {
      quiz.title = '오늘의 영단어'; quiz.subtitle = S.vocabToday(id).words.length + '개 확인 퀴즈';
      quiz.questions = buildVocabQuestions(id);
    } else if (mode === 'hanja') {
      quiz.title = '오늘의 한자'; quiz.subtitle = S.hanjaToday(id).chars.length + '자 확인 퀴즈';
      quiz.questions = buildHanjaQuestions(id);
    } else if (mode === 'wrong') {
      quiz.title = '오답노트 다시 풀기'; quiz.subtitle = '틀린 문제만 모아서';
      quiz.questions = buildWrongQuestions(id);
    }
    if (!quiz.questions.length) { U.toast('풀 문제가 없어요'); return; }
    KP.quiz = quiz;
    KP.render();
  };

  KP.answerQuiz = function (i) {
    var q = KP.quiz;
    if (!q || q.answered) return;
    var cur = q.questions[q.idx];
    q.picked = i;
    q.answered = true;
    q.answers.push({
      qid: cur.qid, q: cur.q, options: cur.options, answer: cur.answer, chosen: i,
      ok: i === cur.answer, explain: cur.explain,
      subject: q.subject, subjectName: cur.subjectName
    });
    KP.render();
  };

  KP.quizNext = function () {
    var q = KP.quiz;
    if (!q) return;
    if (q.idx < q.questions.length - 1) {
      q.idx++; q.answered = false; q.picked = null;
      KP.render();
      return;
    }
    /* 마무리 */
    q.done = true;
    var correct = q.answers.filter(function (a) { return a.ok; }).length;
    q.correct = correct;
    if (q.mode === 'worksheet') {
      var attempt = S.recordAttempt(q.childId, q.subject, q.unit, q.answers);
      var ratio = attempt.total ? attempt.correct / attempt.total : 0;
      var played = q.stage || S.progressOf(q.childId, q.unit).stage;
      var reward = S.state.settings.studyReward[q.childId] || { p: 0, xp: 0 };
      if (ratio >= 0.8) {
        /* 80% 이상이면 포인트·경험치를 함께 바로 지급 — 부모 승인 요청은 만들지 않는다 */
        var pGiven = Math.max(0, Number(reward.p) || 0);
        var xpGiven = S.xpForStage(q.childId, played);
        S.addLedger(q.childId, { p: pGiven, xp: xpGiven, kind: 'study', note: '학습지 80% 달성 · ' + stageLabel(played) });
        q.pGranted = pGiven;
        q.xpGranted = xpGiven;
        var up = S.recordHighRun(q.childId, q.unit);
        q.highRuns = up.highRuns;
        if (up.stageUp && up.stage !== played) {
          q.stageUp = up.stage;
          U.toast('난이도가 ' + stageLabel(up.stage) + '으로 올라갔어요!');
        }
        /* 다이아: 4~5단계 문제가 섞인 세트에서 100% → +2D, 80% 이상 → +1D, 단계 상승 → +3D */
        var stagesInSet = (q.questions || []).map(function (x) { return Number(x.stage) || 1; });
        var dGot = S.grantWorksheetDiamonds(q.childId, {
          stages: stagesInSet, percent: Math.round(ratio * 100), stage: played,
          unitId: q.unit, stageUp: !!(up.stageUp && up.stage !== played), stageUpTo: up.stage,
          attemptId: attempt.id || (q.childId + q.unit + Date.now())
        });
        q.dGranted = dGot;
        if (dGot) U.toast('💎 다이아 +' + dGot + ' 받았어요!');
        /* 부모 승인 없이 지급했다는 기록을 status:'auto'로 남기고 부모에게 알림만 보낸다 */
        q.request = S.recordAutoStudy(q.childId, {
          subjectId: q.subject, subjectName: attempt.subjectName,
          unitId: q.unit, unitName: attempt.unitName,
          total: attempt.total, correct: attempt.correct, accuracy: Math.round(ratio * 100),
          stage: played, stageName: D.stageName(played),
          p: pGiven, xp: xpGiven, d: dGot
        });
      }
      q.progressStage = S.progressOf(q.childId, q.unit).stage;
      q.highRuns = q.highRuns || S.progressOf(q.childId, q.unit).highRuns;
      /* 기록(attempts)·원장(ledger)에는 그대로 남고, 승인 요청(pending)은 만들지 않는다 */
    } else if (q.mode === 'vocab') {
      S.saveVocabResult(q.childId, correct, q.questions.length);
      q.dGranted = S.grantQuizDiamonds(q.childId, 'vocab', correct, q.questions.length);
      if (q.dGranted) U.toast('💎 다이아 +' + q.dGranted + ' 받았어요!');
      if (!S.missionState(q.childId, 'vocab')) S.requestMission(q.childId, 'vocab');
    } else if (q.mode === 'hanja') {
      S.saveHanjaResult(q.childId, correct, q.questions.length);
      q.dGranted = S.grantQuizDiamonds(q.childId, 'hanja', correct, q.questions.length);
      if (q.dGranted) U.toast('💎 다이아 +' + q.dGranted + ' 받았어요!');
      if (!S.missionState(q.childId, 'hanja')) S.requestMission(q.childId, 'hanja');
    } else if (q.mode === 'wrong') {
      q.answers.forEach(function (a) { S.resolveWrong(q.childId, a.qid, a.ok); });
      S.save();
    }
    KP.render();
  };

  KP.quizExit = function () {
    KP.quiz = null;
    KP.render();
  };

  function quizScreen() {
    var q = KP.quiz;
    if (q.done) return quizResult(q);
    var cur = q.questions[q.idx];
    var answered = q.answered;
    var opts = cur.options.map(function (o, i) {
      var cls = '';
      if (answered) {
        if (i === cur.answer) cls = 'ok';
        else if (i === q.picked) cls = 'bad';
      }
      return '<button class="opt ' + cls + '" data-act="quizAnswer" data-i="' + i + '"' + (answered ? ' disabled' : '') + '>' +
        '<span class="num">' + (i + 1) + '</span><span>' + U.math(o) + '</span>' +
        (answered && i === cur.answer ? '<span class="tick">✓</span>' : answered && i === q.picked ? '<span class="tick">✕</span>' : '') +
        '</button>';
    }).join('');

    var feedback = '';
    if (answered) {
      var ok = q.picked === cur.answer;
      feedback = '<div class="feedback ' + (ok ? 'ok' : 'bad') + '">' +
        '<div class="fb-h"><span class="ckc">' + (ok ? '✓' : '✕') + '</span>' + (ok ? '정답이에요!' : '아쉬워요, 다시 확인해 봐요') + '</div>' +
        (ok ? '' : '<div class="fb-x">내 답 <b>' + (q.picked + 1) + '번</b> · 정답은 <b>' + (cur.answer + 1) + '번</b>이에요.</div>') +
        '<div class="fb-ex"><b>쉬운 해설</b>' + U.math(cur.explain || '') + '</div>' +
        (cur.speak ? '<div class="fb-spk"><button class="btn sm ghost" data-act="speak" data-text="' + esc(cur.speak) + '">🔊 ' + esc(cur.speak) + ' 발음 듣기</button></div>' : '') +
        '</div>';
    }

    return '<div class="page-head" style="margin-bottom:12px"><div class="ph-t"><div class="eyebrow">' + esc(q.subtitle) + '</div>' +
      '<div class="h1" style="font-size:22px">' + esc(q.title) + '</div></div>' +
      '<div class="ph-a"><button class="btn ghost sm" data-act="quizExit">나가기</button></div></div>' +
      '<div class="quiz-top"><div class="qt-l"><span class="q-num">Q ' + (q.idx + 1) + ' / ' + q.questions.length + '</span>' +
      (q.mode === 'wrong' ? '<span>틀린 문제</span>' : '') + '</div>' +
      '<div class="quiz-prog">' + q.questions.map(function (_, i) {
        return '<i class="' + (i < q.idx || (i === q.idx && q.answered) ? 'on' : '') + '"></i>';
      }).join('') + '</div></div>' +
      '<div class="quiz-card">' +
        '<div class="q-meta"><span class="tag-soft">' + esc(q.mode === 'worksheet' ? q.subtitle : q.title) + '</span>' +
          (cur.stage ? '<span class="chip stage-chip" title="' + esc(D.stageName(cur.stage)) + '">' + cur.stage + '단계' + (cur.gen ? ' · 변형' : '') + '</span>' : '') +
          (cur.subjectName ? '<span class="tag-soft">' + esc(cur.subjectName) + '</span>' : '') +
          (cur.unitName ? '<span class="chip">' + esc(cur.unitName) + '</span>' : '') + '</div>' +
        '<div class="q-text">' + U.math(cur.q) +
          (cur.speak && cur.speakInPrompt !== false ? ' <button class="spk q-spk" data-act="speak" data-text="' + esc(cur.speak) + '" aria-label="발음 듣기" title="발음 듣기">🔊</button>' : '') +
        '</div>' +
        '<div class="opts">' + opts + '</div>' +
        feedback +
        '<div class="quiz-foot">' +
          (answered ? '<button class="btn green wide" data-act="quizNext">' + (q.idx + 1 < q.questions.length ? '다음 문제 →' : '결과 보기 →') + '</button>'
            : '<button class="btn ghost wide" disabled>보기를 고르면 바로 채점돼요</button>') +
        '</div>' +
      '</div>' +
      '<div class="hint" style="text-align:center;margin-top:10px">' + (q.mode === 'worksheet' ? '80% 넘으면 포인트·경험치를 바로 받아요' : q.mode === 'vocab' || q.mode === 'hanja' ? '끝내면 오늘의 ' + (q.mode === 'vocab' ? '영단어' : '한자') + ' 미션 완료 요청이 자동으로 만들어져요' : '맞히면 오답노트에서 지워져요') + '</div>';
  }

  function quizResult(q) {
    var p = pct(q.correct, q.questions.length);
    var title = p === 100 ? '완벽해요! 🏆' : p >= 80 ? '아주 잘했어요! 🎉' : p >= 60 ? '좋아요, 조금만 더! 💪' : '괜찮아요, 오답노트로 복습해요 🌱';
    var xpBadge = (q.mode === 'worksheet' && q.xpGranted)
      ? '<div class="xp-badge"><span class="b-ic">🪙</span><div class="bt"><b>🪙 +' + won(q.pGranted || 0) + 'P · ⚡ +' + q.xpGranted + 'XP' +
        (q.dGranted ? ' · 💎 +' + q.dGranted + 'D' : '') + ' 바로 지급!</b>' +
        '<span>정답률 80%를 넘겨서 바로 받았어요' + (q.dGranted ? ' · 어려운 문제를 맞혀 다이아도 받았어요' : '') + '</span></div></div>' :
      (q.dGranted
        ? '<div class="xp-badge"><span class="b-ic">💎</span><div class="bt"><b>💎 다이아 +' + q.dGranted + 'D 바로 지급!</b>' +
          '<span>' + (q.mode === 'hanja' ? '한자' : q.mode === 'vocab' ? '영단어' : '') + ' 퀴즈를 모두 맞혔어요</span></div></div>' : '');
    var stageUp = (q.mode === 'worksheet' && q.stageUp)
      ? '<div class="stage-up"><span class="su-ic">🚀</span><div><b>난이도가 ' + stageLabel(q.stageUp) + '으로 올라갔어요!</b>' +
        '<span>같은 단원에서 80%를 3번 넘겼어요</span></div></div>' : '';
    var below80 = (q.mode === 'worksheet' && !q.xpGranted)
      ? '<div class="notice" style="width:100%;text-align:left"><div>⚡ 80% 넘으면 포인트·경험치를 바로 받아요</div>' +
        '<div>이번엔 ' + p + '% · 한 문제만 더 맞히면 +' + won((S.state.settings.studyReward[q.childId] || {}).p || 0) + 'P · ' + S.xpForStage(q.childId, q.progressStage || q.stage || 1) + ' XP!</div>' +
        (q.mode === 'worksheet' ? '<div>💎 4·5단계 문제가 섞인 세트에서 80% 넘으면 다이아 +1D, 만점이면 +2D</div>' : '') + '</div>' : '';
    var upNext = (q.mode === 'worksheet' && q.xpGranted && !q.stageUp)
      ? '<div class="hint" style="width:100%">같은 단원 80% ' + (q.highRuns || 0) + '회 · 3회마다 난이도가 한 단계 올라가요</div>' : '';
    return '<div class="page-head" style="margin-bottom:12px"><div class="ph-t"><div class="eyebrow">채점 결과' + (q.mode === 'worksheet' ? ' · ' + stageLabel(q.stage || 1) : '') + '</div><div class="h1" style="font-size:22px">' + esc(q.title) + '</div></div></div>' +
      '<div class="quiz-card"><div class="quiz-result">' +
        '<div class="ring" style="--pct:' + p + '%"><b>' + p + '%</b></div>' +
        '<h3>' + title + '</h3>' +
        '<p>' + q.questions.length + '문제 중 <b>' + q.correct + '문제</b> 정답</p>' +
        xpBadge + stageUp + below80 + upNext +
        (q.mode === 'vocab' || q.mode === 'hanja' ? '<div class="notice" style="width:100%;text-align:left"><div>✅ 오늘의 ' + (q.mode === 'vocab' ? '영단어' : '한자') + ' 미션도 완료! 보상은 바로 들어가요</div><div>🔔 부모님께 알림을 보냈어요</div></div>' : '') +
        (q.mode === 'wrong' ? '<div class="notice" style="width:100%;text-align:left"><div>📝 맞힌 문제는 오답노트에서 지웠어요</div><div>틀린 문제는 다시 남겨 두었어요</div></div>' : '') +
        '<div class="quiz-foot" style="width:100%"><button class="btn ghost" data-act="quizExit">학습 홈</button>' +
        '<button class="btn" data-act="quizRetry">다시 풀기</button></div>' +
      '</div></div>';
  }

  KP.quizRetry = function () {
    var q = KP.quiz;
    var mode = q.mode, opts = { subject: q.subject, unit: q.unit };
    KP.quiz = null;
    KP.startQuiz(mode, opts);
  };

  /* 퀴즈에서 나간 뒤 오답 목록 확인용 */
  KP.finishStudy = function () { KP.quiz = null; KP.render(); };

  /* ---------------- 상점 ---------------- */
  /* 코인(P) = 자주 모이는 활동 보상 → 게임시간·장비 · 다이아(D) = 어려운 걸 해냈을 때 → 꾸미기·칭호 */
  var SHOP_GROUP = {
    game: 'game', weapon: 'gear', armor: 'gear',
    hat: 'deco', outfit: 'deco', title: 'deco', frame: 'deco'
  };
  function shopBtn(it, c) {
    var owned = it.kind === 'item' && c.inventory.indexOf(it.id) >= 0;
    if (owned) return '<button class="buy own" disabled>보유 중</button>';
    if (it.sell === false) return '<button class="buy off" disabled>판매 안 함</button>';
    var isD = it.currency === 'd';
    var have = isD ? (Number(c.d) || 0) : (Number(c.p) || 0);
    if (have < it.price) {
      return '<button class="buy off" data-act="openItem" data-id="' + it.id + '">' +
        (isD ? '💎 다이아가 부족해요' : '🪙 코인이 부족해요') + '</button>';
    }
    return '<button class="buy' + (isD ? ' dia' : '') + '" data-act="openItem" data-id="' + it.id + '">' +
      (isD ? '💎 바로 사기' : '바로 사기') + '</button>';
  }
  function shopCard(it, c) {
    var isD = it.currency === 'd';
    var owned = it.kind === 'item' && c.inventory.indexOf(it.id) >= 0;
    var thumbClass = it.category === 'game' ? 't-game' : it.category === 'weapon' ? 't-weapon' : it.category === 'armor' ? 't-armor' : 't-hat';
    return '<div class="item' + (isD ? ' dia-item' : '') + '">' +
      (owned ? '<span class="badge ownb">보유</span>' : isD ? '<span class="badge diab">💎 D</span>'
        : it.id === 'sword' ? '<span class="badge hot">인기</span>' : it.id === 'bow' ? '<span class="badge">NEW</span>' : '') +
      '<div class="thumb ' + thumbClass + '">' + (it.icon ? '<img src="' + esc(it.icon) + '" alt="">' : '<span class="emoji">🎁</span>') + '</div>' +
      '<div class="nm">' + esc(it.name) + '</div>' +
      '<div class="pr' + (isD ? ' dia' : '') + '">' + (isD ? '💎 ' : '') + won(it.price) + (isD ? ' D' : ' P') + '</div>' +
      shopBtn(it, c) +
      '</div>';
  }
  KP.views.kidShop = function () {
    var id = KP.activeChild(), c = S.child(id);
    var cat = KP.ui.shopCat || 'all';
    var cats = [['all', '전체'], ['game', '게임시간'], ['gear', '장비'], ['deco', '꾸미기']];
    var items = S.state.shop.filter(function (i) {
      if (cat === 'all') return true;
      return SHOP_GROUP[i.category || 'hat'] === cat || (cat === 'game' && i.kind === 'game');
    });
    var coinItems = items.filter(function (i) { return i.currency !== 'd'; });
    var diaItems = items.filter(function (i) { return i.currency === 'd'; });
    return '' +
      '<div class="page-head"><div class="ph-t"><div class="eyebrow">보상 상점</div><div class="h1">코인과 다이아로 바꿔요</div>' +
      '<div class="sub">🪙 코인은 게임시간·장비에, 💎 다이아는 꾸미기·칭호에 써요. 둘 다 누르면 <b>바로</b> 사지고 부모님께 알림만 가요.</div></div></div>' +
      '<div class="bal"><span class="lb">내 지갑</span><b>🪙 ' + won(c.p) + ' P</b><span class="sep">·</span><b class="dia">💎 ' + won(c.d || 0) + ' D</b>' +
      '<span class="sp"></span><em>바로 구매 · 부모님 승인 없음</em></div>' +
      '<div class="seg" style="margin:14px 0 12px">' + cats.map(function (x) {
        return '<button class="' + (cat === x[0] ? 'on' : '') + '" data-act="shopCat" data-id="' + x[0] + '">' + x[1] + '</button>';
      }).join('') + '</div>' +
      (coinItems.length ? '<div class="shop-sec"><span class="sh-ic">🪙</span><b>코인 상점</b><span class="sh-note">매일 하는 활동으로 모아요</span></div>' +
        '<div class="shop-grid">' + coinItems.map(function (it) { return shopCard(it, c); }).join('') + '</div>' : '') +
      (diaItems.length ? '<div class="shop-sec dia"><span class="sh-ic">💎</span><b>다이아 상점</b><span class="sh-note">어려운 문제를 맞히면 모이는 다이아로 사요</span></div>' +
        '<div class="shop-grid">' + diaItems.map(function (it) { return shopCard(it, c); }).join('') + '</div>' : '') +
      '<div class="shop-note">🕒 게임시간은 코인으로만 · 🎁 아이템은 한 번 사면 계속 사용 · 잔액보다 비싼 아이템은 버튼이 잠겨요</div>';
  };

  KP.openItem = function (itemId) {
    var id = KP.activeChild(), c = S.child(id);
    var it = S.state.shop.filter(function (x) { return x.id === itemId; })[0];
    if (!it) return;
    var isD = it.currency === 'd';
    var unit = isD ? 'D' : 'P';
    var mark = isD ? '💎 ' : '🪙 ';
    var have = isD ? (Number(c.d) || 0) : (Number(c.p) || 0);
    var body = '<div class="detail-hero"><div class="dh-ic ' + (it.category === 'game' ? 't-game' : 't-hat') + '">' + (it.icon ? '<img src="' + esc(it.icon) + '" alt="">' : '') + '</div>' +
      '<div class="dh-t"><b>' + esc(it.name) + '</b><span>' + esc(it.desc || '') + '</span><span class="tag-soft" style="margin-top:4px">' +
        (it.kind === 'game' ? '게임시간 · 코인' : (isD ? '다이아 꾸미기' : '코인 장비')) + '</span></div></div>' +
      '<div class="kv"><span>가격</span><b>' + mark + won(it.price) + ' ' + unit + '</b></div>' +
      (it.kind === 'game' ? '<div class="kv"><span>수량</span><span class="stepper"><button data-act="qtyMinus">−</button><b id="qtyV">1</b><button data-act="qtyPlus">+</button></span></div>' +
        '<div class="kv total"><span>총 ' + (isD ? '다이아' : '코인') + '</span><b id="totalV">' + mark + won(it.price) + ' ' + unit + '</b></div>'
        : '<div class="kv total"><span>총 ' + (isD ? '다이아' : '코인') + '</span><b>' + mark + won(it.price) + ' ' + unit + '</b></div>') +
      '<div class="balance hint">보유 <b>' + mark + won(have) + ' ' + unit + '</b> → 구매 후 <b id="afterV">' + won(have - it.price) + ' ' + unit + '</b></div>' +
      '<div class="notice"><div>⚡ 누르면 바로 사지고 ' + (it.kind === 'game' ? '게임시간이 충전돼요' : '내 캐릭터에 바로 넣어 드려요') + '</div><div>🔔 부모님께는 알림만 가요</div></div>';
    U.modal({
      title: isD ? '다이아로 사기' : '코인으로 사기',
      body: body,
      footer: '<button class="btn ghost" data-act="closeModal">취소</button><button class="btn" data-act="doBuy" data-id="' + it.id + '">' + mark + ' 바로 사기</button>',
      onMount: function (bg) {
        KP._buyQty = 1;
        KP._buyItem = it;
        var minus = bg.querySelector('[data-act="qtyMinus"]');
        var plus = bg.querySelector('[data-act="qtyPlus"]');
        function upd() {
          var q = KP._buyQty;
          var total = it.price * q;
          var left = have - total;
          var qv = bg.querySelector('#qtyV'); if (qv) qv.textContent = q;
          var tv = bg.querySelector('#totalV'); if (tv) tv.textContent = mark + won(total) + ' ' + unit;
          var av = bg.querySelector('#afterV'); if (av) av.textContent = won(left) + ' ' + unit;
          var buy = bg.querySelector('[data-act="doBuy"]');
          if (buy) {
            buy.textContent = left >= 0 ? mark + ' 바로 사기' : (isD ? '다이아가 부족해요' : '코인이 부족해요');
            buy.classList.toggle('off', left < 0);
          }
        }
        if (minus) minus.onclick = function () { KP._buyQty = Math.max(1, KP._buyQty - 1); upd(); };
        if (plus) plus.onclick = function () { KP._buyQty = Math.min(5, KP._buyQty + 1); upd(); };
        upd();
      }
    });
  };

  KP.doBuy = function (itemId) {
    var id = KP.activeChild();
    var qty = KP._buyQty || 1;
    var it = S.state.shop.filter(function (x) { return x.id === itemId; })[0] || {};
    U.closeModal();
    var res = S.buyNow(id, itemId, qty);
    if (res.error) { U.toast(res.error); return; }
    var mark = res.currency === 'd' ? '💎 ' + won(res.spent) + 'D' : '🪙 ' + won(res.spent) + 'P';
    U.toast(mark + '로 ' + it.name + ' 샀어요! ' + (it.kind === 'game' ? '게임시간이 충전됐어요 ⏳' : '내 캐릭터에 넣어 뒀어요 🎁'));
    KP.render();
  };

  /* ---------------- 캐릭터 ---------------- */
  function equippedOverlay(c) {
    var eq = c.equipped, out = '';
    function itemOf(id) { return S.state.shop.filter(function (i) { return i.id === id; })[0]; }
    if (eq.cape) {
      var cape = itemOf(eq.cape);
      if (cape) out += '<div class="eq cape ' + (eq.cape === 'wings' ? 'wings' : 'cloth') + '"><img src="' + cape.icon + '" alt=""></div>';
    }
    if (eq.armor) {
      var ar = itemOf(eq.armor);
      if (ar) out += '<div class="eq armor"><img src="' + ar.icon + '" alt=""></div>';
    }
    if (eq.hat && !(c.id === 'daon' && eq.hat === 'crown')) {
      var hat = itemOf(eq.hat);
      if (hat) out += '<div class="eq hat ' + (eq.hat === 'bunny' ? 'bunny' : eq.hat === 'goggles' ? 'goggles' : '') + '"><img src="' + hat.icon + '" alt=""></div>';
    }
    if (eq.weapon) {
      var wp = itemOf(eq.weapon);
      if (wp) out += '<div class="eq weapon ' + eq.weapon + '"><img src="' + wp.icon + '" alt=""></div>';
    }
    if (eq.pet) {
      var pet = itemOf(eq.pet);
      if (pet) out += '<div class="eq pet"><img src="' + pet.icon + '" alt=""></div>';
    }
    return out;
  }

  KP.views.kidCharacter = function () {
    var id = KP.activeChild(), c = S.child(id), m = S.meta(id);
    var slots = [['hat', '모자'], ['outfit', '옷 색'], ['title', '칭호'], ['frame', '테두리'],
                 ['weapon', '무기'], ['armor', '갑옷'], ['cape', '망토·날개'], ['pet', '펫']];
    var equippedCount = Object.keys(c.equipped).filter(function (k) { return c.equipped[k]; }).length;
    return '' +
      '<div class="page-head"><div class="ph-t"><div class="eyebrow">내 캐릭터</div><div class="h1">오늘은 뭘 입어 볼까?</div>' +
      '<div class="sub">상점에서 산 아이템을 부위별로 장착해요. 장착한 아이템은 금색 테두리로 표시돼요.</div></div>' +
      '<div class="ph-a"><span class="chip">장착 ' + equippedCount + ' / ' + slots.length + '</span>' +
      '<span class="chip">🪙 ' + won(c.p) + ' P</span><span class="chip">💎 ' + won(c.d || 0) + ' D</span></div></div>' +
      '<div class="char-wrap">' +
        '<div class="stage">' +
          '<div class="stage-tag">잔디 언덕 · ' + m.name + '의 무대</div>' +
          '<div class="stage-lv"><span class="lv">LV.' + c.level + '</span><span class="chip">' + m.grade + '</span></div>' +
          '<div class="char-holder' + ((c.equipped && c.equipped.frame) ? ' framed' : '') + '">' +
            '<img class="hero-img" src="' + m.hero + '" alt=""' + (khItem(c.equipped && c.equipped.outfit).tint ? ' style="filter:' + khItem(c.equipped && c.equipped.outfit).tint + '"' : '') + '>' +
            (khItem(c.equipped && c.equipped.title).title ? '<span class="title-tag">🏅 ' + esc(khItem(c.equipped && c.equipped.title).title) + '</span>' : '') +
            equippedOverlay(c) + '</div>' +
        '</div>' +
        '<div style="display:flex;flex-direction:column;gap:12px">' +
          '<div class="card pad"><div class="card-h" style="padding:0 0 8px"><h3>부위별 장착</h3><span class="sp"></span><span class="hint">탭해서 장착/해제</span></div>' +
          '<div class="slots">' + slots.map(function (s) {
            var owned = c.inventory.map(function (iid) { return S.state.shop.filter(function (x) { return x.id === iid; })[0]; })
              .filter(function (x) { return x && x.slot === s[0]; });
            var eqId = c.equipped[s[0]];
            var cells = '';
            if (eqId) cells += '<button class="slot empty" data-act="unequip" data-slot="' + s[0] + '" title="장착 해제">✕</button>';
            owned.forEach(function (o) {
              cells += '<button class="slot ' + (eqId === o.id ? 'on' : '') + '" data-act="equip" data-slot="' + s[0] + '" data-id="' + o.id + '" title="' + esc(o.name) + '"><img src="' + o.icon + '" alt=""></button>';
            });
            if (!owned.length) cells += '<span class="slot lock">🔒</span>';
            return '<div class="slot-row"><span class="sl-lb">' + s[1] + '</span><span class="sl-items">' + cells + '</span></div>';
          }).join('') + '</div></div>' +
          '<div class="card pad"><div class="card-h" style="padding:0 0 8px"><h3>보유 아이템</h3><span class="sp"></span><span class="hint">' + c.inventory.length + '개</span></div>' +
            (c.inventory.length ? '<div class="inv-grid">' + c.inventory.map(function (iid) {
              var it = S.state.shop.filter(function (x) { return x.id === iid; })[0];
              if (!it) return '';
              var on = c.equipped[it.slot] === it.id;
              return '<button class="inv ' + (on ? 'on' : '') + '" data-act="equip" data-slot="' + it.slot + '" data-id="' + it.id + '"><img src="' + it.icon + '" alt=""><b>' + esc(it.name) + '</b>' + (on ? '<span class="owned-lb">장착 중</span>' : '') + '</button>';
            }).join('') + '</div>' : '<div class="empty"><div class="em">🎒</div>아직 아이템이 없어요.<br>상점에서 첫 아이템을 사 보세요!</div>') +
            '<button class="btn gold wide" style="margin-top:10px" data-act="go" data-view="shop">상점 가기</button>' +
          '</div>' +
        '</div>' +
      '</div>';
  };

  /* ---------------- 게임시간 ---------------- */
  KP.views.kidGame = function () {
    var id = KP.activeChild(), c = S.child(id);
    var left = S.gameLeft(id), granted = c.game.granted, usedTotal = S.gameUsed(id);
    var today = S.gameToday(id);
    var sessions = c.game.sessions.slice(0, 8);
    var week = 0;
    var from = new Date(); from.setDate(from.getDate() - 6); from.setHours(0, 0, 0, 0);
    c.game.sessions.forEach(function (s) { if (new Date(s.end || s.start || Date.now()) >= from) week += s.minutes; });
    var running = c.game.running;
    var mm = '00', ss = '00';
    if (running) {
      var el = Math.floor((Date.now() - new Date(running.startAt).getTime()) / 1000);
      mm = ('0' + Math.floor(el / 60)).slice(-2); ss = ('0' + (el % 60)).slice(-2);
    }
    return '' +
      '<div class="page-head"><div class="ph-t"><div class="eyebrow">게임시간 관리</div><div class="h1">게임은 약속한 만큼만!</div>' +
      '<div class="sub">시작·종료를 직접 눌러 주세요. 기록되면 부모님께 바로 알림이 가요.</div></div></div>' +
      '<div class="grid cols-2" style="align-items:start">' +
        '<div class="game-hero">' +
          '<div class="gh-lb">' + (running ? '지금 게임 중!' : '사용 가능한 시간') + '</div>' +
          '<div class="gh-num">' + (running ? mm + '<small>분</small>' : left + '<small>분</small>') + '</div>' +
          '<div class="bar"><i style="width:' + (granted ? Math.min(100, left / granted * 100) : 0) + '%"></i></div>' +
          '<div class="gh-s"><span>오늘 충전 ' + granted + '분</span><span>오늘 사용 ' + today + '분</span><span>남은 ' + left + '분</span></div>' +
          '<div class="gh-btn">' +
            (running ? '<button class="btn ghost" data-act="gameStop">■ 게임 종료</button>' : '<button class="btn gold" data-act="gameStart"' + (left <= 0 ? ' disabled' : '') + '>▶ 게임 시작</button>') +
          '</div>' +
        '</div>' +
        '<div class="card pad" style="display:flex;flex-direction:column;gap:10px">' +
          '<div class="card-h" style="padding:0"><h3>오늘 사용 기록</h3><span class="sp"></span><span class="hint">' + today + '분</span></div>' +
          (c.game.sessions.filter(function (s) { return s.day === S.today(); }).length ?
            c.game.sessions.filter(function (s) { return s.day === S.today(); }).map(function (s) {
              return '<div class="rec-row"><span class="rr-t">' + (s.manual ? '직접 기록' : U.hhmm(s.start) + ' ~ ' + U.hhmm(s.end)) + '</span><b>' + s.minutes + '분</b><em>' + (s.manual ? '직접' : '타이머') + '</em></div>';
            }).join('') :
            '<div class="empty" style="padding:16px"><div class="em">🎮</div>오늘 사용한 기록이 없어요</div>') +
          '<button class="btn ghost wide sm" data-act="manualGame"' + (left <= 0 ? ' disabled' : '') + '>직접 기록하기</button>' +
          '<div class="grid cols-3" style="gap:8px">' +
            '<div class="stat" style="padding:9px"><b style="font-size:16px">' + week + '분</b><span>이번 주</span></div>' +
            '<div class="stat" style="padding:9px"><b style="font-size:16px">' + (usedTotal ? Math.round(usedTotal / 7) : 0) + '분</b><span>하루 평균</span></div>' +
            '<div class="stat gold" style="padding:9px"><b style="font-size:16px">' + (S.bonusGiven(id) ? '+' + S.state.settings.bonus.game + '분' : '대기') + '</b><span>보너스</span></div>' +
          '</div>' +
        '</div>' +
      '</div>' +
      secSign('🎮', '게임시간 더 받기', '상점에서 포인트로 교환') +
      '<div class="grid cols-3">' + S.state.shop.filter(function (i) { return i.kind === 'game'; }).map(function (it) {
        return '<div class="item" style="flex-direction:row;gap:10px;padding:10px 12px;align-items:center">' +
          '<div class="thumb t-game" style="width:48px;height:44px;flex:0 0 48px"><img src="' + it.icon + '" alt="" style="height:30px"></div>' +
          '<div style="flex:1;text-align:left"><div class="nm">' + esc(it.name) + '</div><div class="pr">' + won(it.price) + ' P</div></div>' +
          '<button class="buy" style="width:auto;padding:0 12px" data-act="openItem" data-id="' + it.id + '">교환</button></div>';
      }).join('') + '</div>' +
      '<div class="hint" style="margin-top:10px">남은 시간이 0분이면 게임 시작 버튼이 잠겨요. 게임 시작·종료는 부모님께 알림이 가요.</div>';
  };

  /* ---------------- 성장 리포트 ---------------- */
  KP.views.kidGrowth = function () {
    var id = KP.activeChild();
    var wk = S.weekStats(id), wp = S.weekPoints(id), ws = S.wrongStats(id), st = S.streak(id);
    var donutPct = wk.pct;
    return '' +
      '<div class="page-head"><div class="ph-t"><div class="eyebrow">나의 성장</div><div class="h1">이번 주 리포트</div>' +
      '<div class="sub">XP는 레벨 올리는 데만, P는 상점에서만 써요.</div></div>' +
      '<div class="ph-a"><span class="chip">' + U.dayLabel(S.today()) + ' 기준</span></div></div>' +
      '<div class="card pad-lg"><div style="display:flex;gap:20px;align-items:center;flex-wrap:wrap">' +
        '<div class="donut" style="--pct:' + donutPct + '%"><b>' + donutPct + '%</b></div>' +
        '<div style="flex:1;min-width:200px;display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px">' +
          '<div class="stat"><b>+' + won(wp.p) + '</b><span>획득 포인트</span></div>' +
          '<div class="stat mint"><b>+' + wp.xp + '</b><span>획득 XP</span></div>' +
          '<div class="stat gold"><b>' + st + '일</b><span>연속 달성</span></div>' +
        '</div>' +
      '</div>' +
      '<div class="hint" style="margin-top:10px">이번 주 미션 ' + wk.done + ' / ' + wk.total + '개를 끝냈어요.</div></div>' +
      '<div class="split" style="margin-top:16px">' +
        '<div class="card pad-lg">' +
          '<div class="card-h" style="padding:0 0 8px"><h3>문제 풀이 정답률</h3><span class="sp"></span><span class="hint">누적 ' + ws.totalQ + '문제</span></div>' +
          (ws.subjectStats.length ? ws.subjectStats.map(function (s) {
            return '<div class="sbar ' + (s.pct < 70 ? 'warn' : '') + '"><span class="lb">' + esc(s.name) + '</span><div class="bar ' + (s.pct < 70 ? 'warn' : '') + '"><i style="width:' + s.pct + '%"></i></div><span class="pc">' + s.pct + '%</span></div>';
          }).join('') : '<div class="empty"><div class="em">📚</div>학습지를 풀면 정답률이 보여요</div>') +
      '<div class="sec-title" style="margin:16px 0 8px">요일별 미션 달성률</div>' +
          '<div class="weekchart">' + wk.days.map(function (d) {
            var p = pct(d.done, d.total);
            return '<div class="wcol ' + (d.future ? 'future' : '') + '"><i style="height:' + Math.max(4, p) + '%"></i><b>' + (p ? p + '%' : '') + '</b><span>' + d.label + '</span></div>';
          }).join('') + '</div>' +
        '</div>' +
        '<div class="card pad-lg">' +
          '<div class="card-h" style="padding:0 0 8px"><h3>많이 틀리는 단원</h3></div>' +
          (ws.topUnits.length ? ws.topUnits.map(function (t, i) {
            return '<div class="rank r' + (i + 1) + '" style="margin-bottom:8px"><div class="rk">' + (i + 1) + '</div><div class="rb"><div class="rt"><b>' + esc(t.unitName) + '</b><span class="c">' + esc(t.subjectName) + '</span></div><div class="rbar2"><i style="width:' + Math.min(100, t.count * 20) + '%"></i></div></div><span class="cnt">' + t.count + '번</span></div>';
          }).join('') : '<div class="empty"><div class="em">🌱</div>아직 오답이 없어요</div>') +
          '<button class="btn ghost wide sm" style="margin-top:8px" data-act="goLearn" data-tab="wrong">오답노트 보기</button>' +
          '<div class="notice" style="margin-top:12px"><div>🏆 가장 잘한 과목: ' + (ws.subjectStats.length ? esc(ws.subjectStats[ws.subjectStats.length - 1].name) + ' ' + ws.subjectStats[ws.subjectStats.length - 1].pct + '%' : '아직 없음') + '</div><div>📈 다음 목표: 미션 ' + Math.max(1, Math.round(wk.total * 0.9)) + '개 달성</div></div>' +
        '</div>' +
      '</div>';
  };

  /* ---------------- 교재 ---------------- */
  KP.views.kidBooks = function () {
    var id = KP.activeChild();
    var books = S.books(id);
    return '' +
      '<div class="page-head"><div class="ph-t"><div class="eyebrow">내 교재</div><div class="h1">오늘 몇 쪽까지 했지?</div>' +
      '<div class="sub">내가 풀고 있는 교재와 진행률을 한눈에 확인해요.</div></div></div>' +
      '<div class="grid">' + books.map(function (b) {
        var p = pct(b.cur, b.total);
        var icon = b.subject === '수학' ? '📕' : b.subject === '국어' ? '📘' : b.subject === '영어' ? '📗' : '📙';
        return '<div class="book-row"><div class="bi">' + icon + '</div>' +
          '<div class="bm"><b>' + esc(b.title) + '</b><span>' + esc(b.unit) + '</span>' +
            '<div class="bar"><i style="width:' + p + '%"></i></div>' +
            '<span class="hint">마지막 업데이트 ' + (b.updatedAt ? U.shortDay(b.updatedAt.slice(0, 10)) : '-') + '</span></div>' +
          '<div class="bn">' + b.cur + ' / ' + b.total + b.unitLabel + '<b>' + p + '%</b></div></div>';
      }).join('') + '</div>' +
      '<div class="card pad kr-note-card" style="margin-top:14px"><b style="font-size:13px">📌 이번 주 목표</b>' +
      '<div class="hint" style="margin-top:4px">' + books.map(function (b) { return b.subject + ' ' + Math.max(0, Math.round(b.total / 8) - 0) + b.unitLabel + ' 진도'; }).join(' · ') + ' — 부모님과 함께 정해 보세요!</div></div>';
  };

  /* ---------------- 초기 안내 ---------------- */
  KP.views.kidNotifications = function () {
    var id = KP.activeChild();
    var list = S.state.notifications.filter(function (n) { return n.childId === id; });
    return '<div class="page-head"><div class="ph-t"><div class="eyebrow">알림</div><div class="h1">부모님 알림</div></div></div>' +
      (list.length ? list.map(function (n) {
        return '<div class="card pad" style="margin-bottom:8px"><div style="display:flex;gap:8px"><span>🔔</span><div><b style="font-size:13px">' + esc(n.text) + '</b><div class="hint" style="margin-top:3px">' + U.timeAgo(n.at) + '</div></div></div></div>';
      }).join('') : '<div class="empty"><div class="em">🔔</div>아직 알림이 없어요</div>');
  };

  /* ---------------- 새 메시지(부모가 거절한 사유 등) ---------------- */
  KP.views.kidHome.alias = true;
})(window);
