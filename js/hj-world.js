/* ============================================================
   한자 탐험월드 — 이미지 카드 화면 (2026-12-08 시안 반영)
   preview-hanja/ 시안의 구조·좌표를 그대로 쓰고, 값은 라이브 Store/HJ/HJW 에서 가져온다.
   5단계(오늘의 한자 → 한자 익히기 → 종합 퀴즈 → 쓰기 연습 → 학습 완료)는
   실제 저장(오늘 한자 익힘·쓰기 결과·도감 넣기)과 이어져 있다.
   ============================================================ */
(function (global) {
  'use strict';

  var S = global.Store, HJ = global.HJ, HJW = global.HJW, KP = global.KP;
  var U = KP.ui;
  var esc = U.esc, won = U.won;

  var STEPS = ['오늘의 한자', '한자 익히기', '종합 퀴즈', '쓰기 연습', '학습 완료'];
  var MENU = [
    ['home', 'nav-home', '홈'],
    ['learn', 'nav-learn', '학습월드'],
    ['missions', 'nav-mission', '미션'],
    ['schedule', 'nav-sched', '일정'],
    ['books', 'nav-book', '교재'],
    ['shop', 'nav-shop', '보상상점']
  ];
  var MORE = [
    ['review', '한자 복습'],
    ['level', '급수 도전'],
    ['quiz', '문장 퀴즈'],
    ['write', '획순 연습'],
    ['dex', '한자 도감'],
    ['game', '한자 게임']
  ];

  /* 화면 안에서만 쓰는 상태 — 저장하지 않는다 */
  var HW = {
    child: null, step: 0, manual: false, tab: 'stroke', idx: 0,
    stroke: 1, quiz: null, pick: '', writeMsg: ''
  };

  function reset(id) {
    if (HW.child === id) return;
    HW.child = id;
    HW.step = 0; HW.manual = false; HW.tab = 'stroke'; HW.idx = 0;
    HW.stroke = 1; HW.quiz = null; HW.pick = ''; HW.writeMsg = '';
  }

  /* ---------------- 작은 도우미 ---------------- */
  function todayList(id) { return S.hjDay(id).chars || []; }
  function curChar(id) {
    var list = todayList(id);
    if (!list.length) return null;
    if (HW.idx >= list.length) HW.idx = 0;
    if (HW.idx < 0) HW.idx = 0;
    return list[HW.idx];
  }
  function hoon(c) { return HJ.hoon(c); }
  function wordReading(w) {
    var r = HJ.wr ? HJ.wr(w) : '';
    if (r) return r;
    return String(w).split('').map(function (c) {
      return HJ.chars[c] ? HJ.chars[c].e : '';
    }).join('');
  }
  function gradeLabel(m) { return String(m.grade).replace(/^초(\d)$/, '초등 $1학년'); }
  function totalStrokes(c) { return (c && HJW.has(c)) ? HJW.data(c).s.length : 0; }

  /* 지금 단계 — 저장된 오늘 기록에서 계산한다 */
  function autoStage(id) {
    var d = S.hjDay(id);
    if (!d.learn) return 1;
    if (!d.quiz) return 2;
    if (!d.write) return 3;
    if (!d.add) return 4;
    return 5;
  }
  function stageNow(id) { return HW.manual ? HW.step : autoStage(id); }

  /* 획순 SVG — upTo 개 획까지 보라색, 나머지는 연하게 */
  function glyphSVG(ch, upTo, opts) {
    opts = opts || {};
    var d = HJW.has(ch) ? HJW.data(ch) : null;
    if (!d) return '';
    var total = d.s.length;
    var k = upTo == null ? total : Math.max(0, Math.min(total, upTo));
    var body = d.s.map(function (p, i) {
      var fill = i < k ? (i === k - 1 ? (opts.now || '#7b2fc4') : (opts.done || '#a265dd')) : (opts.rest || '#d7cde8');
      return '<path d="' + p + '" fill="' + fill + '"/>';
    }).join('');
    return '<svg viewBox="-10 -10 1044 920" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="' +
      esc(ch) + ' 획순"><g transform="translate(0,900) scale(1,-1)">' + body + '</g></svg>';
  }

  function strokeTileSVG(ch, i) {
    var d = HJW.has(ch) ? HJW.data(ch) : null;
    if (!d || !d.s[i]) return '';
    return '<svg viewBox="-10 -10 1044 920" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">' +
      '<g transform="translate(0,900) scale(1,-1)"><path d="' + d.s[i] + '" fill="#2b2350"/></g></svg>';
  }

  /* ---------------- 상단 메뉴 ---------------- */
  function topBar(kind) {
    var id = KP.activeChild();
    var unread = S.unread(id).length;
    var items = MENU.map(function (x) {
      var on = x[0] === 'learn';
      if (kind === 'mobile') {
        on = x[0] === 'learn';   /* 모바일 하단 탭바는 '학습월드'가 켜져 있다 */
        return '<button type="button" class="mt' + (on ? ' on' : '') + '" data-act="go" data-view="' + x[0] + '">' +
          '<img src="img/' + x[1] + '.png" alt=""><span>' + x[2] + '</span></button>';
      }
      return '<button type="button" class="m' + (on ? ' on' : '') + '" data-act="go" data-view="' + x[0] + '">' +
        '<img src="img/' + x[1] + '.png" alt=""><span>' + x[2] + '</span></button>';
    }).join('');
    if (kind === 'mobile') return '<nav class="mtabbar" aria-label="주 메뉴">' + items + '</nav>';
    return '<nav class="menu" aria-label="주 메뉴">' + items + '</nav>';
  }

  /* ---------------- 히어로 ---------------- */
  function heroHTML(id) {
    var m = S.meta(id), c = S.child(id), h = S.hjState(id);
    var need = S.xpNeed(c), pct = Math.min(100, Math.round(c.xp / need * 100));
    var ch = (KP.char && KP.char.render)
      ? KP.char.render(id, { act: 'go', view: 'character', showTitle: false, noPet: true,
          label: m.name + ' 캐릭터 보기', alt: m.name + ' 캐릭터' })
      : '';

    var plate = '<div class="plate">' +
      '<div class="pt-top"><b class="pt-name">' + esc(m.name) + '</b><span class="pt-crown">👑</span></div>' +
      '<div class="pt-sub">' + esc(gradeLabel(m)) + ' · ' + esc(h.level) + '</div>' +
      '<div class="pt-lv">Lv.' + c.level + '</div>' +
      '<div class="pt-xp"><span class="track"><i style="width:' + pct + '%"></i></span>' +
        '<em>' + won(c.xp) + ' / ' + won(need) + ' (' + pct + '%)</em></div>' +
      '</div>';

    var purse = '<div class="wallet">' +
      '<div class="w-row" title="코인(P)"><img src="img/coin.png" alt="코인"><b>' + won(c.p) + '</b><em>P</em>' +
        '<button type="button" data-act="go" data-view="shop" aria-label="보상 상점 가기">+</button></div>' +
      '<div class="w-row" title="다이아(D)"><img src="img/ic-gem.png" alt="다이아"><b>' + won(c.d || 0) + '</b><em>D</em>' +
        '<button type="button" data-act="go" data-view="shop" aria-label="다이아 상점 가기">+</button></div>' +
      '</div>';

    return '<section class="hero">' +
      '<div class="hchar" data-act="go" data-view="character">' + ch + '</div>' +
      '<div class="htitle"><img src="img/hj/banner-title.webp" alt="한자 탐험월드 — 한자로 더 넓은 세상을 탐험해요!"></div>' +
      '<div class="m-banner"><img src="img/hj/banner-title.webp" alt="한자 탐험월드 — 한자로 더 넓은 세상을 탐험해요!"></div>' +
      '<div class="hside">' + plate + purse + '</div>' +
      '</section>';
  }

  /* ---------------- 모바일: 이름 바 ---------------- */
  function mobileBarHTML(id) {
    var m = S.meta(id), c = S.child(id), h = S.hjState(id);
    return '<div class="m-bar">' +
      '<div class="mb-name"><b>' + esc(m.name) + '</b><span class="crown">👑</span>' +
        '<span class="g">' + esc(gradeLabel(m)) + ' · ' + esc(h.level) + '</span>' +
        '<span class="lv">Lv.' + c.level + '</span></div>' +
      '<div class="mb-purse">' +
        '<span title="코인(P)"><img src="img/coin.png" alt="코인"><b>' + won(c.p) + '</b>' +
          '<button type="button" data-act="go" data-view="shop" aria-label="코인 상점">+</button></span>' +
        '<span title="다이아(D)"><img src="img/ic-gem.png" alt="다이아"><b>' + won(c.d || 0) + '</b>' +
          '<button type="button" data-act="go" data-view="shop" aria-label="다이아 상점">+</button></span>' +
      '</div></div>';
  }

  /* ---------------- ① 오늘의 한자 학습 ---------------- */
  function todayHTML(id) {
    var list = todayList(id), h = S.hjState(id);
    var learned = list.filter(function (c) { return h.learned[c]; }).length;
    var pct = list.length ? Math.round(learned / list.length * 100) : 0;
    var shown = list.slice(0, 5);
    var rows = shown.map(function (c, i) {
      var d = HJ.chars[c] || { h: '', e: '' };
      return '<button type="button" class="ct-row' + (i === HW.idx ? ' on' : '') + '" data-act="hjwPick" data-i="' + i + '" style="--i:' + i + '">' +
        '<span class="ct-hz">' + esc(c) + '</span>' +
        '<span class="ct-hoon">' + esc(d.h + ' ' + d.e) + '</span>' +
        (i === HW.idx ? '<span class="ct-chev">›</span>' : '') +
        '</button>';
    }).join('');
    var sub = '오늘은 ' + list.length + '개의 한자를 배워요!';
    if (!list.length) sub = '지금 급수 한자를 모두 배웠어요!';

    return '<section class="card card-today" aria-label="오늘의 한자 학습">' +
      '<p class="ct-sub">' + esc(sub) + '</p>' +
      '<div class="ct-rows">' + rows +
        (list.length > 5 ? '<div class="ct-more">+' + (list.length - 5) + '자 더</div>' : '') +
      '</div>' +
      '<div class="ct-prog">' +
        '<div class="cp-label">전체 학습 진행률</div>' +
        '<div class="cp-count"><b>' + learned + '</b> / ' + list.length + ' 단계</div>' +
        '<div class="cp-bar"><i style="width:' + pct + '%"></i></div>' +
        '<div class="cp-pct">' + pct + '%</div>' +
      '</div>' +
      '</section>';
  }

  /* ---------------- ② 한자 익히기 ---------------- */
  function stepsHTML(id, mobile) {
    var stage = stageNow(id);
    return STEPS.map(function (label, i) {
      var n = i + 1;
      var cls = n < stage ? 'done' : n === stage ? 'now' : 'lock';
      var badge = cls === 'done' ? '✓' : cls === 'now' ? n : '🔒';
      if (mobile) {
        return '<button type="button" class="ms ' + cls + '" data-act="hjwStep" data-step="' + n + '">' +
          '<span class="ms-badge">' + badge + '</span>' +
          '<span class="ms-pill">' + esc(label) + '</span></button>';
      }
      return '<button type="button" class="st ' + cls + '" data-act="hjwStep" data-step="' + n + '">' +
        '<span class="st-badge">' + badge + '</span>' +
        '<span class="st-pill">' + esc(label) + '</span></button>';
    }).join('');
  }

  function tabsHTML() {
    var stage = stageNow(HW.child);
    var on = stage === 2;
    return [['info', '📋', '기본 정보'], ['stroke', '✏️', '획순'], ['word', '📖', '예문·단어']].map(function (x) {
      return '<button type="button" class="tb' + (on && HW.tab === x[0] ? ' on' : '') + '"' +
        ' style="opacity:' + (on ? 1 : '.55') + '" data-act="hjwTab" data-tab="' + x[0] + '">' +
        '<i class="tb-ic">' + x[1] + '</i>' + x[2] + '</button>';
    }).join('');
  }

  /* --- 획순 판 + 획순 단계 --- */
  function strokeHTML(cur) {
    var d = HJ.chars[cur] || {};
    var total = totalStrokes(cur);
    var k = total ? Math.max(1, Math.min(total, HW.stroke)) : 0;
    var tiles = '';
    for (var i = 0; i < total && i < 10; i++) {
      tiles += '<button type="button" class="tile' + (i + 1 === k ? ' on' : '') + '" data-act="hjwStroke" data-stroke="' + (i + 1) + '" aria-label="' + (i + 1) + '번째 획">' +
        '<b>' + (i + 1) + '</b>' + strokeTileSVG(cur, i) + '</button>';
    }
    var grid = '<i class="v" style="left:33.3%"></i><i class="v" style="left:66.6%"></i>' +
      '<i class="h" style="top:33.3%"></i><i class="h" style="top:66.6%"></i>';

    return '<div class="sp">' +
        '<span class="sp-num">' + (total ? k + ' / ' + total : (d.s || '?') + '획') + '</span>' +
        '<div class="sp-board">' +
          '<div class="sp-grid">' + grid + '</div>' +
          '<div class="sp-glyph">' + (total ? glyphSVG(cur, k)
            : '<span style="font-family:var(--serif);font-size:14cqw;color:#cfc6e2">' + esc(cur) + '</span>') + '</div>' +
        '</div>' +
        '<div class="sp-ctl">' +
          '<button type="button" class="sp-play" data-act="hjwPlay" aria-label="획순 재생">▶</button>' +
          '<input type="range" class="sp-range" id="hjwRange" min="1" max="' + (total || 1) + '" value="' + (k || 1) + '" style="--p:' + (total ? k / total * 100 : 0) + '%">' +
          '<button type="button" class="sp-step" data-act="hjwStroke" data-stroke="' + Math.max(1, k - 1) + '">‹ 이전 획</button>' +
          '<button type="button" class="sp-step" data-act="hjwStroke" data-stroke="' + Math.min(total || 1, k + 1) + '">다음 획 ›</button>' +
        '</div>' +
      '</div>' +
      '<div class="tp"><div class="tp-grid">' +
        (tiles || '<span style="font-size:1.7cqw;color:#8a7aa8">획순 그림이 없는 한자예요</span>') +
      '</div></div>';
  }

  /* --- 기본 정보 --- */
  function infoHTML(cur) {
    var d = HJ.chars[cur] || {};
    var lv = HJ.levels[d.l] ? HJ.levels[d.l].k : '';
    var confs = (d.x || []).map(function (x) {
      return '<span class="ip-chip"><b>' + esc(x[0]) + '</b><span>' + esc(x[1] + ' ' + x[2]) + '</span></span>';
    }).join('') || '<span class="ip-note">비슷한 한자가 없어요</span>';
    return '<div class="info-panel">' +
      '<div class="ip-head">' + esc(cur) + ' ' + esc(hoon(cur)) + '<span class="ip-lv">' + esc(lv) + '</span></div>' +
      '<div class="ip-grid">' +
        '<div class="ip-cell"><span>뜻</span><b>' + esc((d.m || []).map(function (x) { return x[0]; }).join(', ')) + '</b></div>' +
        '<div class="ip-cell"><span>음</span><b>' + esc((d.m || []).map(function (x) { return x[1]; }).join(', ')) + '</b></div>' +
        '<div class="ip-cell"><span>부수</span><b class="hz">' + esc(d.r || '') + '</b></div>' +
        '<div class="ip-cell"><span>총획</span><b>' + (d.s || '?') + '획</b></div>' +
      '</div>' +
      '<div class="ip-note" style="margin-top:1.2cqw">헷갈리는 한자</div>' +
      '<div class="ip-conf">' + confs + '</div>' +
      '</div>';
  }

  /* --- 예문·단어 --- */
  function wordHTML(cur) {
    var d = HJ.chars[cur] || { w: [] };
    var w0 = (d.w || [])[0] || '';
    var words = (d.w || []).slice(0, 4).map(function (w) {
      return '<span class="ip-word"><b>' + esc(w) + '</b><em>' + esc(wordReading(w)) + '</em></span>';
    }).join('');
    return '<div class="info-panel">' +
      '<div class="ip-head">' + esc(cur) + '가 들어간 단어<em style="font-size:1.6cqw;font-weight:700;color:#8a7aa8;font-style:normal">읽는 법까지</em></div>' +
      '<div class="ip-words">' + words + '</div>' +
      '<div class="ip-note" style="margin-top:1.8cqw">예문</div>' +
      '<div style="font-size:2.1cqw;line-height:1.55;margin-top:.6cqw;color:#2b2350">' +
        '<b style="font-family:var(--serif)">' + esc(w0) + '</b> — ' + esc(wordReading(w0)) + '.<br>' +
        '오늘 배운 <b>' + esc(w0.slice(0, 1)) + '</b>로 시작하는 낱말을 소리 내어 읽어 보세요.' +
      '</div>' +
      '</div>';
  }

  /* --- 단계 1: 오늘의 한자 --- */
  function stageTodayHTML(id, cur) {
    var list = todayList(id), h = S.hjState(id);
    var learned = list.filter(function (c) { return h.learned[c]; }).length;
    return '<div class="stage-panel">' +
      '<h4>오늘의 한자 <em>' + learned + ' / ' + list.length + '자 익힘</em></h4>' +
      '<div class="chip-row">' + list.map(function (c, i) {
        var d = HJ.chars[c] || {};
        return '<button type="button" class="char-chip' + (c === cur ? ' on' : '') + '" data-act="hjwPick" data-i="' + i + '">' +
          '<b>' + esc(c) + '</b><span>' + esc(d.e || '') + '</span></button>';
      }).join('') + '</div>' +
      '<div style="font-size:1.8cqw;color:#7a6a9a;margin-top:1.6cqw">한자를 누르면 왼쪽 큰 글자와 획순이 그 한자로 바뀌어요.</div>' +
      '<button type="button" class="hjw-cta" data-act="hjwStep" data-step="2">한자 익히기 시작 ›</button>' +
      '</div>';
  }

  /* --- 단계 3: 종합 퀴즈 --- */
  function quizHTML(id, cur) {
    var d = HJ.chars[cur] || { e: '' };
    if (!HW.quiz || HW.quiz.q !== cur) {
      var pool = (HJ.pool ? HJ.pool(S.hjState(id).level) : []).concat(HJ.order || []);
      var seen = {}, picks = [];
      seen[d.e] = 1;
      for (var i = 0; i < pool.length && picks.length < 3; i++) {
        var pe = (HJ.chars[pool[i]] || {}).e;
        if (!pe || seen[pe]) continue;
        seen[pe] = 1; picks.push(pe);
      }
      HW.quiz = { q: cur, opts: [d.e].concat(picks).sort(function () { return Math.random() - .5; }) };
      HW.pick = '';
    }
    var q = HW.quiz;
    return '<div class="stage-panel">' +
      '<h4>종합 퀴즈 <em>‘' + esc(d.h || '') + '’는 무슨 소리일까요?</em></h4>' +
      '<div class="qz-q"><b>' + esc(q.q) + '</b> 의 음(소리)을 골라 보세요</div>' +
      '<div class="qz-opts">' + q.opts.map(function (o) {
        var cls = '';
        if (HW.pick) cls = o === d.e ? ' ok' : (o === HW.pick ? ' no' : '');
        return '<button type="button" class="qz-opt' + cls + '" data-act="hjwQuizPick" data-pick="' + esc(o) + '">' + esc(o) + '</button>';
      }).join('') + '</div>' +
      '<div class="qz-note">' + (HW.pick
        ? (HW.pick === d.e ? '정답이에요! 🎉 다른 한자도 풀어 보세요.' : '아쉬워요 — 정답은 ‘' + esc(d.e) + '’예요.')
        : '한 문제씩 풀어 보고, 전체 퀴즈로 오늘의 한자를 모두 확인해요.') + '</div>' +
      '<button type="button" class="hjw-cta" data-act="hjwQuizAll">오늘의 한자 전체 퀴즈 풀기 ›</button>' +
      '</div>';
  }

  /* --- 단계 4: 쓰기 연습 --- */
  function writeHTML(cur) {
    var total = totalStrokes(cur);
    return '<div class="stage-panel">' +
      '<h4>쓰기 연습 <em>' + esc(hoon(cur)) + ' · ' + (total || '?') + '획</em></h4>' +
      '<div class="write-grid">' +
        (total ? glyphSVG(cur, 0, { rest: '#b9a8d8' }) : '<span class="hz" style="font-family:var(--serif);font-size:12cqw;opacity:.35">' + esc(cur) + '</span>') +
        '<canvas class="hjw-canvas" aria-label="따라쓰기 판"></canvas>' +
      '</div>' +
      '<div class="wp-bar">' +
        '<button type="button" data-act="hjwWriteClear">지우기</button>' +
        '<button type="button" data-act="hjwWriteGrade">채점하기</button>' +
        '<button type="button" data-act="hjwWriteShow">정답 보기</button>' +
      '</div>' +
      '<div class="wp-msg">' + esc(HW.writeMsg || '연한 글자를 손가락으로 따라 써 보세요.') + '</div>' +
      '</div>';
  }

  /* --- 단계 5: 학습 완료 --- */
  function doneHTML(id, cur) {
    var list = todayList(id), h = S.hjState(id), d = S.hjDay(id);
    var learned = list.filter(function (c) { return h.learned[c]; }).length;
    var pct = list.length ? Math.round(learned / list.length * 100) : 0;
    var q = S.hjQuests(id);
    var todo = q.list.filter(function (x) { return !x.ok; });
    return '<div class="stage-panel">' +
      '<h4>학습 완료 <em>오늘의 한자 ' + list.length + '자</em></h4>' +
      '<div class="done-row"><b>' + learned + ' / ' + list.length + '자 익힘</b><span>' + pct + '% 진행</span></div>' +
      '<div class="chip-row">' + list.map(function (c) {
        return '<span class="char-chip"><b>' + esc(c) + '</b><span>' + esc((HJ.chars[c] || {}).e || '') + '</span></span>';
      }).join('') + '</div>' +
      '<div class="done-steps">' + q.list.map(function (x) {
        return '<span class="done-ck' + (x.ok ? ' ok' : '') + '">' + (x.ok ? '✓' : '·') + ' ' + esc(x.t) + '</span>';
      }).join('') + '</div>' +
      (q.all
        ? '<div class="done-note ok">🎉 오늘의 한자 미션 완료! 부모님 승인을 기다려요.</div>'
        : '<div class="done-note">' + (d.add ? '' : '도감에 넣으면 1·3·7·14일 복습이 자동으로 잡혀요. ') +
          (todo.length ? '남은 것: ' + esc(todo.map(function (x) { return x.t; }).join(' · ')) : '') + '</div>' +
          (d.add ? '<button type="button" class="hjw-cta" data-act="hjTab" data-tab="review">복습 던전 가기 ›</button>'
                 : '<button type="button" class="hjw-cta" data-act="hjwFinish">도감에 넣고 오늘 학습 마무리 ›</button>')) +
      '</div>';
  }

  /* ---------------- PC 가운데 카드 ---------------- */
  function mainHTML(id) {
    var list = todayList(id), cur = curChar(id);
    var stage = stageNow(id);
    if (!cur) {
      return '<section class="card card-main" aria-label="한자 익히기">' +
        '<div class="mj-steps">' + stepsHTML(id, false) + '</div>' +
        '<div class="mj-panel" style="left:6.5%;top:38.2%;width:86%;height:37.7%">' +
          '<div class="info-panel" style="position:static;width:100%;height:auto">지금 급수 한자를 모두 배웠어요. 급수 도전에서 다음 급수를 골라 주세요.</div>' +
          '<button type="button" class="hjw-cta" data-act="hjTab" data-tab="level">급수 도전 가기 ›</button>' +
        '</div>' +
        '</section>';
    }
    var d = HJ.chars[cur] || {};
    var total = totalStrokes(cur);
    var k = total ? Math.max(1, Math.min(total, HW.stroke)) : 0;
    var panel = stage === 1 ? stageTodayHTML(id, cur)
      : stage === 3 ? quizHTML(id, cur)
      : stage === 4 ? writeHTML(cur)
      : stage === 5 ? doneHTML(id, cur)
      : (HW.tab === 'info' ? infoHTML(cur) : HW.tab === 'word' ? wordHTML(cur) : strokeHTML(cur));

    return '<section class="card card-main" aria-label="한자 익히기">' +
      '<div class="mj-steps">' + stepsHTML(id, false) + '</div>' +
      '<div class="mj-count"><span class="cnt"><b>' + (HW.idx + 1) + '</b> / ' + list.length + '자</span></div>' +
      '<div class="mj-tabs">' + tabsHTML() + '</div>' +
      '<div class="mj-box"><span class="mj-hanja">' + esc(cur) + '</span></div>' +
      '<div class="mj-hun">' + esc(hoon(cur)) + '</div>' +
      '<div class="mj-panel">' + panel + '</div>' +
      '<div class="mj-dots">' + list.map(function (c, i) {
        return '<i class="' + (i === HW.idx ? 'on' : '') + '"></i>';
      }).join('') + '</div>' +
      '<button type="button" class="mj-prev" data-act="hjwPrev" aria-label="이전 한자"></button>' +
      '<button type="button" class="mj-next" data-act="hjwNext" aria-label="다음 한자"></button>' +
      '</section>';
  }

  /* ---------------- ③ 추가 학습 ---------------- */
  function moreHTML() {
    return '<section class="card card-more" aria-label="추가 학습">' +
      MORE.map(function (x, i) {
        return '<button type="button" class="more-hit" data-act="hjwMore" data-feat="' + x[0] + '" style="--i:' + i + '" aria-label="' + x[1] + '"><span>' + x[1] + '</span></button>';
      }).join('') +
      '<button type="button" class="more-record" data-act="go" data-view="growth" aria-label="학습 기록 — 배운 한자와 성취도를 확인해요"></button>' +
      '</section>';
  }

  /* ---------------- 모바일 카드들 ---------------- */
  function mTodayHTML(id) {
    var list = todayList(id), h = S.hjState(id);
    var learned = list.filter(function (c) { return h.learned[c]; }).length;
    var pct = list.length ? Math.round(learned / list.length * 100) : 0;
    return '<section class="m-card m-today">' +
      '<div class="mt-head"><span class="mt-ic">漢</span><b>오늘의 한자 학습</b>' +
        '<span class="mt-sub">' + (list.length ? '오늘은 ' + list.length + '개의 한자를 배워요!' : '지금 급수를 다 배웠어요') + '</span></div>' +
      '<div class="mt-chips' + (list.length > 5 ? ' many' : '') + '">' + list.map(function (c, i) {
        var cd = HJ.chars[c] || {};
        return '<button type="button" class="mt-chip' + (i === HW.idx ? ' on' : '') + '" data-act="hjwPick" data-i="' + i + '">' +
          '<b>' + esc(c) + '</b><span>' + esc(cd.e || '') + '</span></button>';
      }).join('') + '</div>' +
      '<div class="mt-prog"><span class="t">전체 학습 진행률</span>' +
        '<span class="bar"><i style="width:' + pct + '%"></i></span>' +
        '<em><b>' + learned + '</b> / ' + list.length + ' 단계 ' + pct + '%</em></div>' +
      '</section>';
  }

  function mPanelHTML(id, cur) {
    var stage = stageNow(id);
    if (stage === 1) return '<div class="mm-panel">' + stageTodayHTML(id, cur) + '</div>';
    if (stage === 3) return '<div class="mm-panel">' + quizHTML(id, cur) + '</div>';
    if (stage === 4) return '<div class="mm-panel">' + writeHTML(cur) + '</div>';
    if (stage === 5) return '<div class="mm-panel">' + doneHTML(id, cur) + '</div>';
    var d = HJ.chars[cur] || {};
    if (HW.tab === 'info') {
      return '<div class="mm-panel"><div class="mm-info">' +
        '<div class="mm-cell"><span>뜻</span><b>' + esc((d.m || []).map(function (x) { return x[0]; }).join(', ')) + '</b></div>' +
        '<div class="mm-cell"><span>음</span><b>' + esc((d.m || []).map(function (x) { return x[1]; }).join(', ')) + '</b></div>' +
        '<div class="mm-cell"><span>부수</span><b class="hz">' + esc(d.r || '') + '</b></div>' +
        '<div class="mm-cell"><span>총획</span><b>' + (d.s || '?') + '획</b></div>' +
      '</div><div class="mm-note">헷갈리는 한자 — ' +
        esc((d.x || []).map(function (x) { return x[0] + ' ' + x[1] + ' ' + x[2]; }).join(' · ') || '없어요') +
      '</div></div>';
    }
    if (HW.tab === 'word') {
      var w0 = (d.w || [])[0] || '';
      return '<div class="mm-panel"><div class="mm-words">' + (d.w || []).slice(0, 4).map(function (w) {
        return '<span class="mm-word"><b>' + esc(w) + '</b><em>' + esc(wordReading(w)) + '</em></span>';
      }).join('') + '</div><div class="mm-note">' + esc(w0) + ' — ' + esc(wordReading(w0)) + '. 소리 내어 읽어 보세요.</div></div>';
    }
    return '';
  }

  function mTilesHTML(cur, k, total) {
    var tiles = '';
    for (var i = 0; i < total && i < 10; i++) {
      tiles += '<button type="button" class="mm-tile' + (i + 1 === k ? ' on' : '') + '" data-act="hjwStroke" data-stroke="' + (i + 1) + '">' +
        '<b>' + (i + 1) + '</b>' + strokeTileSVG(cur, i) + '</button>';
    }
    if (!tiles) return '';
    return '<div class="mm-tiles-wrap">' +
      '<p class="mm-tiles-title"><i>▶</i>획순 보기 <span style="font-weight:700;color:#8a7aa8">· 획순 단계</span></p>' +
      '<div class="mm-tiles">' + tiles + '</div></div>';
  }

  function mHintHTML(id) {
    var stage = stageNow(id);
    if (stage !== 2) return '';
    var text = HW.tab === 'info' ? '뜻·음·부수를 보고 한자를 기억해 보세요.'
      : HW.tab === 'word' ? '오늘 배운 한자가 들어간 낱말을 소리 내어 읽어 보세요.'
      : '획의 순서와 방향을 보며 따라 해보세요.';
    return '<div class="mm-hint">💡 <b>획순 익히기!</b> ' + text + '</div>';
  }

  function mMainHTML(id) {
    var list = todayList(id), cur = curChar(id);
    if (!cur) {
      return '<section class="m-card m-mainc">' +
        '<div class="mm-head"><span class="mm-ribbon"><i>2</i>한자 익히기</span></div>' +
        '<div class="mm-panel"><div class="info-panel">지금 급수 한자를 모두 배웠어요.</div>' +
        '<button type="button" class="hjw-cta" data-act="hjTab" data-tab="level">급수 도전 가기 ›</button></div>' +
        '</section>';
    }
    var d = HJ.chars[cur] || {};
    var total = totalStrokes(cur);
    var k = total ? Math.max(1, Math.min(total, HW.stroke)) : 0;
    var stage = stageNow(id);

    var tabs = '<div class="mm-tabs">' +
      '<button type="button" data-act="hjwTab" data-tab="info" class="' + (HW.tab === 'info' ? 'on' : '') + '">기본 정보</button>' +
      '<button type="button" data-act="hjwTab" data-tab="stroke" class="' + (HW.tab === 'stroke' ? 'on' : '') + '">획순</button>' +
      '<button type="button" data-act="hjwTab" data-tab="word" class="' + (HW.tab === 'word' ? 'on' : '') + '">예문·단어</button>' +
      '</div>';
    var board = '<div class="mm-board">' +
        '<div class="grid"><i class="v" style="left:33.3%"></i><i class="v" style="left:66.6%"></i>' +
          '<i class="h" style="top:33.3%"></i><i class="h" style="top:66.6%"></i></div>' +
        '<span class="num">' + (total ? k + ' / ' + total : (d.s || '?') + '획') + '</span>' +
        '<div class="glyph">' + (total ? glyphSVG(cur, k) : '') + '</div>' +
      '</div>' +
      '<div class="mm-ctl">' +
        '<button type="button" class="play" data-act="hjwPlay" aria-label="획순 재생">▶</button>' +
        '<input type="range" class="range" id="hjwMRange" data-range="1" min="1" max="' + (total || 1) + '" value="' + (k || 1) + '">' +
        '<button type="button" class="step" data-act="hjwStroke" data-stroke="' + Math.max(1, k - 1) + '">‹ 이전 획</button>' +
        '<button type="button" class="step" data-act="hjwStroke" data-stroke="' + Math.min(total || 1, k + 1) + '">다음 획 ›</button>' +
      '</div>';

    var body = stage === 2
      ? '<div class="mm-body">' +
          '<div class="mm-left">' +
            '<div class="mm-box"><span class="hz">' + esc(cur) + '</span></div>' +
            '<div class="mm-hun"><button type="button" data-act="hjSpeak" data-text="' + esc(hoon(cur)) + '" aria-label="한자 읽기">🔊</button>' +
              esc(hoon(cur)) + '</div>' +
          '</div>' +
          '<div class="mm-right">' + tabs + board + '</div>' +
        '</div>' +
        (HW.tab === 'stroke' ? mTilesHTML(cur, k, total) : '') +
        mPanelHTML(id, cur)
      : mPanelHTML(id, cur);

    return '<section class="m-card m-mainc">' +
      '<div class="mm-head"><span class="mm-ribbon"><i>2</i>한자 익히기</span>' +
        '<span class="mm-count"><b>' + (HW.idx + 1) + '</b> / ' + list.length + '자</span></div>' +
      body + mHintHTML(id) +
      '<div class="mm-foot">' +
        '<button type="button" data-act="hjwPrev">‹ 이전 한자</button>' +
        '<div class="mm-dots">' + list.map(function (c, i) {
          return '<i class="' + (i === HW.idx ? 'on' : '') + '"></i>';
        }).join('') + '</div>' +
        '<button type="button" class="next" data-act="hjwNext">다음 한자 ›</button>' +
      '</div></section>';
  }

  function mMoreHTML() {
    var ic = { review: '복', level: '급', quiz: '문', write: '획', dex: '도', game: '놀' };
    return '<section class="m-card m-more">' +
      '<div class="mh-head"><span class="mh-ic">★</span><b>추가 학습</b></div>' +
      '<div class="m-more-grid">' + MORE.map(function (x) {
        return '<button type="button" data-act="hjwMore" data-feat="' + x[0] + '"><span class="ic">' + ic[x[0]] + '</span>' + x[1] + '</button>';
      }).join('') + '</div>' +
      '<button type="button" class="m-record" data-act="go" data-view="growth">📊 학습 기록 <span>배운 한자와 성취도를 확인해요</span></button>' +
      '</section>';
  }

  /* ---------------- 전체 화면 ---------------- */
  function view() {
    var id = KP.activeChild();
    reset(id);
    var list = todayList(id);
    var unread = S.unread(id).length;
    var isParent = KP.session && KP.session.role === 'parent';
    return '<div class="hjw2">' +
      '<div class="screen">' +
        '<header class="top">' +
          '<a class="logo" href="#" data-act="go" data-view="home" aria-label="Kids Planner"><img src="img/logo.png" alt="Kids Planner"></a>' +
          topBar('pc') +
          '<div class="tico">' +
            (isParent ? '<button type="button" class="ico" data-act="backToParent" aria-label="부모 화면으로" title="부모 화면으로"><span class="ic-txt">↩</span></button>' : '') +
            '<button type="button" class="ico" data-act="go" data-view="notifications" aria-label="알림"><img src="img/ic-bell.png" alt="">' + (unread ? '<i class="dot"></i>' : '') + '</button>' +
            '<button type="button" class="ico" data-act="kidSettings" aria-label="설정"><img src="img/ic-gear.png" alt=""></button>' +
          '</div>' +
        '</header>' +
        heroHTML(id) +
        mobileBarHTML(id) +
        '<main class="cards">' +
          todayHTML(id) +
          '<span class="ftorch" aria-hidden="true"></span>' +
          mainHTML(id) +
          '<span class="ftorch" aria-hidden="true"></span>' +
          moreHTML() +
          '<div class="floor" aria-hidden="true"></div>' +
        '</main>' +
        '<main class="mcards">' +
          '<section class="m-steps" aria-label="학습 단계">' + stepsHTML(id, true) + '</section>' +
          mTodayHTML(id) +
          mMainHTML(id) +
          mMoreHTML() +
        '</main>' +
        topBar('mobile') +
        (isParent ? '<div class="swap" role="group" aria-label="아이 화면 전환">' +
          ['jihun', 'daon'].map(function (cid) {
            return '<button type="button" data-act="switchToKid" data-id="' + cid + '" class="' + (cid === id ? 'on' : '') + '">' + S.meta(cid).name + '</button>';
          }).join('') + '</div>' : '') +
      '</div>' +
    '</div>';
  }

  /* ---------------- 획순 조작 ---------------- */
  function setStroke(k) {
    var id = KP.activeChild(), cur = curChar(id);
    if (!cur) return;
    var total = totalStrokes(cur);
    var kk = total ? Math.max(1, Math.min(total, Number(k) || 1)) : 0;
    HW.stroke = kk;
    var g = document.querySelector('.hjw2 .sp-glyph');
    if (g) g.innerHTML = glyphSVG(cur, kk);
    var num = document.querySelector('.hjw2 .sp-num');
    if (num) num.textContent = total ? kk + ' / ' + total : '';
    Array.prototype.forEach.call(document.querySelectorAll('.hjw2 .tile'), function (b) {
      b.classList.toggle('on', Number(b.dataset.stroke) === kk);
    });
    var rng = document.getElementById('hjwRange');
    if (rng) { rng.value = kk; rng.style.setProperty('--p', (total ? kk / total * 100 : 0) + '%'); }

    var mg = document.querySelector('.hjw2 .mm-board .glyph');
    if (mg) mg.innerHTML = glyphSVG(cur, kk);
    var mnum = document.querySelector('.hjw2 .mm-board .num');
    if (mnum) mnum.textContent = total ? kk + ' / ' + total : '';
    Array.prototype.forEach.call(document.querySelectorAll('.hjw2 .mm-tile'), function (b) {
      b.classList.toggle('on', Number(b.dataset.stroke) === kk);
    });
    var mrng = document.getElementById('hjwMRange');
    if (mrng) mrng.value = kk;
  }

  var playTimer = null;
  function play() {
    var cur = curChar(KP.activeChild());
    if (!cur || !HJW.has(cur)) return;
    var total = HJW.data(cur).s.length;
    clearInterval(playTimer);
    setStroke(1);
    var k = 1;
    playTimer = setInterval(function () {
      k += 1;
      if (k > total) { clearInterval(playTimer); return; }
      setStroke(k);
    }, 420);
  }

  /* ---------------- 화면 붙은 뒤 (캔버스) ---------------- */
  function after() {
    if (!document.querySelector('.hjw2')) { KP.hjWorldTrace = null; return; }
    var cur = curChar(KP.activeChild());
    Array.prototype.forEach.call(document.querySelectorAll('.hjw2 .hjw-canvas'), function (cv) {
      if (cv.dataset.bound !== '1') {
        cv.dataset.bound = '1';
        cv._hjTrace = (cur && HJW.trace) ? HJW.trace(cv, cur, {}) : null;
      }
    });
    KP.hjWorldTrace = activeTrace();
  }

  /* 화면에 보이는 판(PC 카드 / 모바일 카드)의 트레이스 */
  function activeTrace() {
    var list = document.querySelectorAll('.hjw2 .hjw-canvas');
    for (var i = 0; i < list.length; i++) {
      if (list[i].offsetParent !== null) return list[i]._hjTrace || null;
    }
    return null;
  }

  /* ---------------- 액션 ---------------- */
  var A = {
    hjwStep: function (d) {
      var id = KP.activeChild();
      HW.manual = true;
      HW.step = Math.max(1, Math.min(5, Number(d.step) || 1));
      HW.quiz = null; HW.pick = ''; HW.writeMsg = '';
      if (HW.step === 2 && !HW.tab) HW.tab = 'stroke';
      /* 한자 익히기를 마치고 다음 단계(퀴즈)로 넘어가면 '오늘 한자 익힘'으로 기록한다 */
      if (HW.step >= 3 && !S.hjDay(id).learn) {
        S.hjLearnDone(id);
        U.toast('오늘 한자 익히기 완료 ✓');
      }
      KP.render();
    },
    hjwTab: function (d) {
      HW.tab = d.tab || 'stroke';
      HW.step = 2; HW.manual = true;
      KP.render();
    },
    hjwPick: function (d) {
      HW.idx = Math.max(0, Number(d.i) || 0);
      HW.stroke = 1; HW.quiz = null; HW.pick = ''; HW.writeMsg = '';
      KP.render();
    },
    hjwPrev: function () { move(-1); },
    hjwNext: function () { move(1); },
    hjwStroke: function (d) { setStroke(Number(d.stroke)); },
    hjwPlay: function () { play(); },
    hjwQuizPick: function (d) {
      HW.pick = d.pick || '';
      KP.render();
      var cur = curChar(KP.activeChild());
      var e = (HJ.chars[cur] || {}).e;
      if (HW.pick && HW.pick === e) U.toast('정답이에요! 🎉');
    },
    hjwQuizAll: function () { if (KP.ACTIONS.hjStartTodayQuiz) KP.ACTIONS.hjStartTodayQuiz(); },
    hjwMore: function (d) {
      var f = d.feat;
      if (f === 'review') return KP.ACTIONS.hjTab({ tab: 'review' });
      if (f === 'level') return KP.ACTIONS.hjTab({ tab: 'level' });
      if (f === 'dex') return KP.ACTIONS.hjTab({ tab: 'dex' });
      if (f === 'write') return KP.ACTIONS.hjGoWrite({});
      if (f === 'game') return KP.ACTIONS.hjSub({ sub: 'game' });
      if (f === 'quiz') return KP.ACTIONS.hjStartTodayQuiz();
    },
    hjwFinish: function () {
      HW.manual = true; HW.step = 5;
      if (KP.ACTIONS.hjAddToday) KP.ACTIONS.hjAddToday();
      else { KP.render(); }
    },
    hjwWriteClear: function () {
      var tr = activeTrace();
      if (tr) tr.clear();
      HW.writeMsg = '';
      var m = document.querySelector('.hjw2 .wp-msg');
      if (m) m.textContent = '연한 글자를 손가락으로 따라 써 보세요.';
    },
    hjwWriteShow: function () {
      var id = KP.activeChild();
      var cur = curChar(id);
      var grids = document.querySelectorAll('.hjw2 .write-grid');
      var host = null;
      for (var gi = 0; gi < grids.length; gi++) if (grids[gi].offsetParent !== null) { host = grids[gi]; break; }
      if (!host || !cur) return;
      var svg = host.querySelector('svg');
      if (svg) svg.outerHTML = glyphSVG(cur, 0, { rest: '#b9a8d8' });
      /* 정답을 보고 따라 쓴 것도 쓰기 연습으로 기록한다(기존 앱의 '정답 보기'와 같은 규칙) */
      if (!S.hjDay(id).write) {
        S.hjWriteDone(id);
        HW.manual = true; HW.step = 5;
        U.toast('쓰기 연습 완료로 기록했어요');
        KP.render();
      } else {
        U.toast('정답 획순을 보여 줘요');
      }
    },
    hjwWriteGrade: function () {
      var id = KP.activeChild(), cur = curChar(id);
      var tr = activeTrace();
      if (!cur || !tr) return;
      var res = HJW.has(cur) ? tr.grade() : (function () {
        var cvs = document.querySelectorAll('.hjw2 .hjw-canvas');
        for (var i = 0; i < cvs.length; i++) if (cvs[i].offsetParent !== null) return HJW.maskGrade(cvs[i], cur);
        return { score: 0 };
      })();
      var msg = res.score >= 85 ? '완벽해요! 🏆' : res.score >= 60 ? '좋아요! 조금만 더 또박또박' : '다시 한 번 써 볼까요?';
      HW.writeMsg = res.score + '점 · ' + msg;
      var m = document.querySelector('.hjw2 .wp-msg');
      if (m) m.textContent = HW.writeMsg;
      if (res.score >= 60) {
        S.hjWriteDone(id);
        HW.manual = true; HW.step = 5;
        U.toast('쓰기 연습 완료! ' + res.score + '점');
        KP.render();
      }
    }
  };

  function move(dir) {
    var id = KP.activeChild(), list = todayList(id);
    if (!list.length) return;
    HW.idx = (HW.idx + dir + list.length) % list.length;
    HW.stroke = 1; HW.quiz = null; HW.pick = ''; HW.writeMsg = '';
    KP.render();
  }

  /* app.js 가 마지막에 KP.ACTIONS 를 자기 것으로 바꾸므로, 미리 등록해 두는 통로(KP.hjActions)에 넣는다 */
  KP.hjActions = Object.assign(KP.hjActions || {}, A);
  Object.keys(A).forEach(function (k) { KP.ACTIONS[k] = A[k]; });

  /* 획순 슬라이더 — 끄는 동안 판만 다시 그린다 */
  if (!global.__hjwInputBound) {
    global.__hjwInputBound = true;
    document.addEventListener('input', function (e) {
      if (e.target && (e.target.id === 'hjwRange' || e.target.id === 'hjwMRange')) {
        setStroke(Number(e.target.value));
      }
    });
  }

  KP.hjWorld = { view: view, after: after, state: HW, setStroke: setStroke };
})(window);
