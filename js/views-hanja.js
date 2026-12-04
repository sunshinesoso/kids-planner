/* ============================================================
   한자 탐험 월드 — 홈 · 급수 · 오늘의 한자 · 획순/쓰기 · 복습 · 도감 · 모의시험
   ============================================================ */
(function (global) {
  'use strict';
  var S = global.Store, U = global.KP.ui, KP = global.KP, HJ = global.HJ, HJW = global.HJW;
  var esc = U.esc, pct = U.pct;

  KP.ui = Object.assign(KP.ui || {}, {
    hjTab: 'home', hjChar: null, hjStep: 0, hjSlow: false,
    hjWriteChar: null, hjDexLv: 'cur', hjExamLv: '', hjExamFull: false, hjDiagRes: null
  });
  KP.ACTIONS = KP.ACTIONS || {};
  KP.hjq = KP.hjq || null;

  var TABS = [
    ['home', '🏠', '홈', '홈'], ['level', '🧭', '급수', '급수'], ['today', '🈶', '오늘의 한자', '오늘'],
    ['write', '✍️', '쓰기', '쓰기'], ['review', '🔁', '복습', '복습'], ['dex', '📚', '도감', '도감'], ['exam', '📝', '모의시험', '시험']
  ];

  /* ---------------- 작은 도우미 ---------------- */
  function hoon(c) { return HJ.hoon(c); }
  /* 받침에 따라 조사 고르기 (을/를, 이/가) */
  function josa(txt, pair) {
    var w = String(txt).trim();
    if (!w) return pair.split('/')[1];
    var code = w.charCodeAt(w.length - 1);
    var jong = code >= 0xAC00 && code <= 0xD7A3 ? (code - 0xAC00) % 28 : 0;
    return pair.split('/')[jong ? 0 : 1];
  }
  function childName(id) { return S.meta(id).name; }
  function shuffle(a) {
    a = a.slice();
    for (var i = a.length - 1; i > 0; i--) {
      var j = Math.floor(Math.random() * (i + 1));
      var t = a[i]; a[i] = a[j]; a[j] = t;
    }
    return a;
  }
  function pctBar(n, d, cls) {
    return '<div class="bar ' + (cls || '') + '"><i style="width:' + Math.max(0, Math.min(100, pct(n, d))) + '%"></i></div>';
  }
  function chip(txt, cls) { return '<span class="chip ' + (cls || '') + '">' + txt + '</span>'; }
  function dayShort(d) { return d ? U.shortDay(d) : ''; }
  function todayLabel() { return U.dayLabel(S.today()); }

  function tile(c, opts) {
    opts = opts || {};
    var d = HJ.chars[c];
    var on = opts.on;
    if (d === undefined) {
      return '<div class="hj-tile ghost"><b class="hz">' + esc(c) + '</b><span>—</span></div>';
    }
    var cls = 'hj-tile' + (on ? ' on' : '') + (opts.big ? ' big' : '') + (opts.new ? ' new' : '');
    var tag = opts.tag ? '<em>' + esc(opts.tag) + '</em>' : '';
    var inner = '<b class="hz">' + esc(c) + '</b><span>' + esc(d.h + ' ' + d.e) + '</span>' + tag;
    if (opts.flat) return '<div class="' + cls + '">' + inner + '</div>';
    return '<button class="' + cls + '" data-act="hjChar" data-c="' + esc(c) + '">' + inner + '</button>';
  }

  function levelChips(id) {
    var h = S.hjState(id), c = S.hjCounts(id);
    return chip('지금 급수 <b>' + esc(h.level) + '</b>') + chip('목표 <b>' + esc(h.goal) + '</b>', 'gold') +
      chip('도감 <b>' + c.total + '</b>/500');
  }

  /* ---------------- 메인 ---------------- */
  KP.views.hjMain = function () {
    if (KP.hjq) return quizScreen();
    if (KP.ui.hjChar) return charScreen();
    var id = KP.activeChild();
    var tab = KP.ui.hjTab || 'home';
    var head = '<div class="page-head"><div class="ph-t">' +
      '<div class="eyebrow">한자 탐험 월드 · 한국어문회 8급~5급</div>' +
      '<div class="h1">한자 탐험 <small>500자</small></div>' +
      '<div class="sub">' + esc(childName(id)) + '의 한자 세계 — 오늘의 퀘스트를 하나씩 깨며 도감을 채워요.</div></div>' +
      '<div class="ph-a">' + levelChips(id) + '</div></div>';
    var tabs = '<div class="seg hj-tabs" style="margin-bottom:16px">' + TABS.map(function (t) {
      return '<button class="' + (tab === t[0] ? 'on' : '') + '" data-act="hjTab" data-tab="' + t[0] + '"><span>' + t[1] + '</span>' +
        '<em class="tl">' + t[2] + '</em><em class="ts">' + t[3] + '</em></button>';
    }).join('') + '</div>';
    var body = tab === 'level' ? viewLevel(id)
      : tab === 'today' ? viewToday(id)
      : tab === 'write' ? viewWrite(id)
      : tab === 'review' ? viewReview(id)
      : tab === 'dex' ? viewDex(id)
      : tab === 'exam' ? viewExam(id)
      : viewHome(id);
    return head + tabs + body;
  };

  /* ---------------- 1. 홈 ---------------- */
  function viewHome(id) {
    var h = S.hjState(id), d = S.hjDay(id), q = S.hjQuests(id), c = S.hjCounts(id), m = S.meta(id);
    var lv = HJ.level(h.level), due = S.hjDueList(id);
    var nextLv = HJ.levels[HJ.li(h.level) + 1];
    var next = S.hjTodayChars(id).slice(0, 4);
    var left = Math.max(0, lv.neu - c.levelLearned);

    var quests = q.list.map(function (x, i) {
      var act = x.k === 'learn' ? 'hjStartLearn'
        : x.k === 'quiz' ? 'hjStartTodayQuiz'
        : x.k === 'write' ? 'hjGoWrite'
        : x.k === 'review' ? 'hjStartReview'
        : 'hjAddToday';
      return '<div class="hj-quest' + (x.ok ? ' done' : '') + '">' +
        '<div class="hq-ic">' + x.ic + '</div>' +
        '<div class="hq-t"><b>' + esc(x.t) + '</b><span>' + esc(x.sub) + '</span></div>' +
        (x.ok ? '<span class="status-tag done">완료</span>'
          : '<button class="btn xs ' + (i === 0 ? 'gold' : '') + '" data-act="' + act + '">하기</button>') +
        '</div>';
    }).join('');

    return '' +
      '<div class="hj-hero">' +
        '<div class="hj-sky"><span class="cloud c1"></span><span class="cloud c2"></span><span class="cloud c3"></span></div>' +
        '<div class="hj-hv">' +
          '<div class="hj-hbadge">' + esc(h.level) + ' 탐험가</div>' +
          '<h2>' + esc(childName(id)) + '님, 오늘의 한자 퀘스트 ' + q.done + ' / ' + q.total + '</h2>' +
          '<p>' + (q.all ? '오늘 퀘스트를 모두 끝냈어요! 부모님 확인을 기다려요 🎉' : '한 자씩 모으면 ' + esc(hu(h.goal)) + '까지 갈 수 있어요.') + '</p>' +
          '<div class="hj-hstat">' +
            '<span>오늘 <b>' + d.chars.length + '자</b></span>' +
            '<span>복습 대기 <b>' + due.length + '자</b></span>' +
            '<span>도감 <b>' + c.total + '/500</b></span>' +
          '</div>' +
        '</div>' +
        '<div class="hj-himg"><img src="' + m.hero + '" alt=""></div>' +
      '</div>' +
      '<div class="split" style="margin-top:16px">' +
        '<div>' +
          '<div class="sec-title">오늘의 한자 퀘스트 <span class="hint">' + q.done + ' / ' + q.total + ' 완료</span></div>' +
          '<div class="hj-quests">' + quests + '</div>' +
          (q.all ? '<div class="notice" style="margin-top:10px"><div>✅ 오늘의 한자 미션 완료 요청을 보냈어요</div><div>🔔 부모님 승인을 기다려 주세요</div></div>' : '') +
          '<div class="hj-note">5개를 모두 끝내면 부모님께 완료 요청이 가요 · 승인되면 포인트가 들어와요</div>' +
        '</div>' +
        '<div>' +
          '<div class="card pad">' +
            '<div class="between"><b style="font-size:14px">' + (nextLv ? esc(h.level) + ' 관문' : '마지막 급수') + '</b>' + chip(esc(h.level) + ' ' + c.levelLearned + ' / ' + lv.neu, 'gold') + '</div>' +
            pctBar(c.levelLearned, lv.neu) +
            '<div class="between" style="margin-top:7px"><span class="hint">' + (nextLv ? '다음 관문 <b>' + esc(nextLv.k) + ' · ' + nextLv.cum + '자</b>' : '5급까지 완주!') + '</span>' +
              '<span class="hint">' + left + '자 남음</span></div>' +
          '</div>' +
          '<div class="card pad" style="margin-top:10px">' +
            '<div class="between"><b style="font-size:13.5px">이번 주 계획</b><span class="hint">하루 ' + S.hjRate(id) + '자</span></div>' +
            '<div class="hj-weekplan"><div><b>' + weekLearned(id) + '자</b><span>이번 주에 배움</span></div>' +
              '<div><b>' + (S.hjRate(id) * 7) + '자</b><span>이번 주 목표</span></div>' +
              '<div><b>' + left + '자</b><span>' + esc(h.level) + ' 남음</span></div></div>' +
            pctBar(weekLearned(id), S.hjRate(id) * 7, 'green') +
            '<div class="hint" style="margin-top:5px">매일 ' + S.hjRate(id) + '자 · 부모 설정에서 바꿀 수 있어요</div>' +
          '</div>' +
          '<div class="card pad" style="margin-top:10px">' +
            '<div class="between"><b style="font-size:13.5px">이어서 배울 한자</b><span class="hint">하루 ' + S.hjRate(id) + '자</span></div>' +
            '<div class="hj-mini-grid" style="margin-top:8px">' + next.map(function (x) { return tile(x, { new: true, flat: true }); }).join('') + '</div>' +
            '<button class="btn gold sm wide" style="margin-top:8px" data-act="hjStartLearn">오늘의 한자 익히기 →</button>' +
          '</div>' +
          '<div class="card pad" style="margin-top:10px;display:flex;gap:8px;flex-wrap:wrap">' +
            '<button class="btn ghost sm" data-act="hjTab" data-tab="dex">📚 도감 ' + c.total + '자</button>' +
            '<button class="btn ghost sm" data-act="hjTab" data-tab="review">🔁 복습 ' + due.length + '자</button>' +
            '<button class="btn ghost sm" data-act="hjTab" data-tab="exam">📝 모의시험</button>' +
          '</div>' +
        '</div>' +
      '</div>' +
      '<div class="sec-title">이번 주 복습 기록</div>' +
      weekStrip(id);
  }
  function hu(k) { return k; }

  /* 이번 주(월~일)에 도감에 넣은 한자 수 */
  function weekLearned(id) {
    var h = S.hjState(id);
    var d = new Date();
    var dow = (d.getDay() + 6) % 7; /* 월=0 */
    var mon = new Date(d.getTime() - dow * 86400000);
    var from = mon.getFullYear() + '-' + ('0' + (mon.getMonth() + 1)).slice(-2) + '-' + ('0' + mon.getDate()).slice(-2);
    return Object.keys(h.learned).filter(function (c) { return (h.learned[c].at || '') >= from; }).length;
  }

  function weekStrip(id) {
    var names = ['일', '월', '화', '수', '목', '금', '토'];
    var out = [];
    for (var i = 6; i >= 0; i--) {
      var dt = new Date(); dt.setDate(dt.getDate() - i);
      var day = dt.getFullYear() + '-' + ('0' + (dt.getMonth() + 1)).slice(-2) + '-' + ('0' + dt.getDate()).slice(-2);
      var r = S.hjState(id).reviews[day];
      var p = r && r.total ? Math.round(r.correct / r.total * 100) : 0;
      out.push('<div class="hj-wcol' + (r ? '' : ' off') + '"><i style="height:' + Math.max(4, p) + '%"></i><b>' + (r ? p + '%' : '·') + '</b><span>' + names[dt.getDay()] + '</span></div>');
    }
    return '<div class="hj-week">' + out.join('') + '</div>';
  }

  /* ---------------- 2. 급수 진단 · 목표 ---------------- */
  function viewLevel(id) {
    var h = S.hjState(id), c = S.hjCounts(id);
    var diag = h.diag;
    var nodes = HJ.levels.map(function (l, i) {
      var n = c.by[l.k] || 0;
      var cls = 'hj-node';
      if (l.k === h.level) cls += ' now';
      if (l.k === h.goal) cls += ' goal';
      if (n >= l.neu) cls += ' done';
      return '<div class="' + cls + '">' +
        '<div class="hn-av">' + (l.k === h.level ? '<img src="' + S.meta(id).avatar + '" alt="">' : (n >= l.neu ? '✓' : '')) + '</div>' +
        '<div class="hn-blk"><b>' + esc(l.k) + '</b><span>' + l.cum + '자</span></div>' +
        '<div class="hn-cap">' + (l.k === h.level ? esc(childName(id)) + ' ' + n + '자' : n >= l.neu ? '완주' : l.note.split(' · ')[0]) + '</div>' +
        '</div>';
    }).join('<div class="hj-arrow">›</div>');

    var rows = HJ.levels.map(function (l) {
      var n = c.by[l.k] || 0;
      return '<div class="hj-lv-row' + (l.k === h.level ? ' on' : '') + '">' +
        '<div class="hl-l"><b>' + esc(l.k) + '</b><span>' + l.note + '</span></div>' +
        '<div class="hl-m"><span>누적 <b>' + l.cum + '자</b></span><span>새로 <b>' + l.neu + '자</b></span>' + (l.write ? '<span>쓰기 <b>' + l.write + '자</b></span>' : '<span>쓰기 없음</span>') + '</div>' +
        '<div class="hl-b"><div class="hl-bar">' + pctBar(n, l.neu, n >= l.neu ? 'green' : '') + '<span>' + n + ' / ' + l.neu + '</span></div>' +
        '<button class="btn xs ' + (l.k === h.level ? 'ghost' : '') + '" data-act="hjSetLevel" data-lv="' + esc(l.k) + '">' + (l.k === h.level ? '배우는 중' : '이 급수로') + '</button></div>' +
        '</div>';
    }).join('');

    var goalBtns = HJ.levels.filter(function (l) { return HJ.li(l.k) >= HJ.li(h.level); }).map(function (l) {
      return '<button class="btn xs ' + (l.k === h.goal ? 'gold' : 'ghost') + '" data-act="hjSetGoal" data-lv="' + esc(l.k) + '">' + esc(l.k) + '</button>';
    }).join(' ');

    var left = Math.max(0, HJ.level(h.level).neu - c.levelLearned);
    var days = Math.ceil(left / S.hjRate(id));

    return '<div class="hj-cols">' +
      '<div>' +
        '<div class="hj-grad">' +
          '<div class="hg-ic hz">診</div>' +
          '<div class="hg-t"><b>' + (diag ? '진단 결과' : '아직 진단 전') + '</b>' +
            '<span>' + (diag ? esc(childName(id)) + ' · ' + esc(diag.level) + '부터 시작하면 좋아요' : '10문제로 시작 급수를 찾아봐요') + '</span></div>' +
          '<div class="hg-s"><b>' + (diag ? Math.round(diag.score / diag.total * 100) + '%' : '—') + '</b><span>' + (diag ? dayShort(diag.at.slice(0, 10)) + ' 진단' : '약 2분') + '</span></div>' +
        '</div>' +
        '<div class="card pad" style="margin-top:10px">' +
          '<div class="between"><b style="font-size:13.5px">내 급수 현황</b>' + chip(esc(h.level) + ' · ' + c.levelLearned + '/' + HJ.level(h.level).neu, 'gold') + '</div>' +
          '<div class="hj-meter"><span>이번 급수</span>' + pctBar(c.levelLearned, HJ.level(h.level).neu, 'gold') + '<em>' + pct(c.levelLearned, HJ.level(h.level).neu) + '</em></div>' +
          '<div class="hj-meter"><span>도감 전체</span>' + pctBar(c.total, 500, 'green') + '<em>' + pct(c.total, 500) + '</em></div>' +
          '<div class="hj-meter"><span>1~5급 누적</span>' + pctBar(c.cum, HJ.level(h.level).cum, 'mint') + '<em>' + c.cum + '</em></div>' +
          '<div class="hint" style="margin-top:6px;line-height:1.6">· 하루 ' + S.hjRate(id) + '자씩 → ' + esc(h.level) + '까지 약 <b>' + days + '일</b><br>· 복습은 배운 날 +1·3·7·14일에 자동으로 나와요</div>' +
        '</div>' +
        '<div class="card pad" style="margin-top:10px">' +
          '<b style="font-size:13.5px">진단은 이렇게 해요</b>' +
          '<div class="hint" style="margin-top:4px;line-height:1.6">· 8급~6급에서 2문제씩, 모두 10문제<br>· 모르면 건너뛰어도 돼요 (찍어도 OK)<br>· 결과로 시작 급수를 정해요</div>' +
          '<button class="btn wide" style="margin-top:8px" data-act="hjStartDiag">' + (diag ? '다시 진단하기' : '급수 진단 시작') + '</button>' +
        '</div>' +
      '</div>' +
      '<div>' +
        '<div class="card pad">' +
          '<div class="between"><b style="font-size:13.5px">급수 로드맵</b>' + chip('목표 ' + esc(h.goal), 'gold') + '</div>' +
          '<div class="hj-road">' + nodes + '</div>' +
          '<div class="hj-rule">' +
            '<div><b>8급 · 50자</b><span>읽기만</span></div><div><b>7급 · 150자</b><span>읽기만</span></div>' +
            '<div><b>6급Ⅱ · 225자</b><span>쓰기 50자</span></div><div><b>6급 · 300자</b><span>쓰기 150자</span></div>' +
            '<div><b>5급 · 500자</b><span>쓰기 300자</span></div>' +
          '</div>' +
        '</div>' +
        '<div class="card pad" style="margin-top:10px">' +
          '<div class="between"><b style="font-size:13.5px">목표 급수</b><span class="hint">상위 급수는 아래 급수를 모두 포함해요</span></div>' +
          '<div class="hj-goalbtns" style="margin-top:8px">' + goalBtns + '</div>' +
          '<div class="hint" style="margin-top:8px">목표까지 ' + Math.max(0, HJ.level(h.goal).cum - c.cum) + '자 남았어요. 하루 ' + S.hjRate(id) + '자면 약 ' + Math.max(1, Math.ceil((HJ.level(h.goal).cum - c.cum) / S.hjRate(id))) + '일!</div>' +
        '</div>' +
        '<div class="sec-title">급수별 계획</div>' + rows +
      '</div>' +
    '</div>';
  }

  /* ---------------- 3. 오늘의 한자 ---------------- */
  function viewToday(id) {
    var h = S.hjState(id), d = S.hjDay(id), q = S.hjQuests(id);
    var chars = d.chars || [];
    var lv = HJ.level(h.level);
    if (!chars.length) {
      return '<div class="card pad-lg"><div class="empty"><div class="em">🏆</div>' + esc(h.level) + ' 한자를 모두 배웠어요!<br>급수 탭에서 다음 급수를 골라 주세요.</div>' +
        '<button class="btn wide" data-act="hjTab" data-tab="level">급수 고르기</button></div>';
    }
    var cards = chars.map(function (c) {
      var info = HJ.chars[c];
      return '<button class="hj-tcard" data-act="hjChar" data-c="' + esc(c) + '">' +
        '<span class="tc-ch hz">' + esc(c) + '</span>' +
        '<span class="tc-t"><b>' + esc(info.h + ' ' + info.e) + '</b><span>부수 ' + esc(info.r) + ' · ' + info.s + '획</span>' +
        '<span class="tc-w">' + esc((info.w[0] || '') + (info.w[1] ? ' · ' + info.w[1] : '')) + '</span></span>' +
        '<span class="tc-go">›</span></button>';
    }).join('');

    return '<div class="split">' +
      '<div>' +
        '<div class="card pad">' +
          '<div class="between"><div><b style="font-size:15px">오늘의 한자 ' + chars.length + '자</b>' +
            '<div class="hint" style="margin-top:2px">' + esc(h.level) + ' · ' + todayLabel() + ' · 하루 ' + S.hjRate(id) + '자</div></div>' +
            '<button class="btn ghost sm" data-act="hjReroll">다시 고르기</button></div>' +
          '<div class="hj-tcards" style="margin-top:10px">' + cards + '</div>' +
          '<div class="hj-note">한자를 누르면 뜻·음·단어·획순을 볼 수 있어요. 다 봤으면 아래 버튼을 눌러요.</div>' +
          '<div style="display:flex;gap:8px;margin-top:8px;flex-wrap:wrap">' +
            (d.learn ? '<span class="status-tag done">오늘 한자 익히기 완료</span>' :
              '<button class="btn gold" data-act="hjStartLearn">한자 익히기 시작</button>') +
            (d.quiz ? '<span class="status-tag done">뜻·음 퀴즈 ' + d.score + ' / ' + d.total + '</span>' :
              '<button class="btn" data-act="hjStartTodayQuiz">뜻·음 퀴즈 풀기</button>') +
            '<button class="btn ghost" data-act="hjGoWrite">✍️ 따라쓰기</button>' +
            (d.add ? '<span class="status-tag done">도감에 넣었어요</span>' : '<button class="btn green" data-act="hjAddToday">📚 도감 넣기</button>') +
          '</div>' +
        '</div>' +
        '<div class="card pad" style="margin-top:10px">' +
          '<b style="font-size:13.5px">오늘 어떻게 공부할까요?</b>' +
          '<div class="hint" style="margin-top:4px;line-height:1.7">1. 한자를 눌러 뜻·음과 단어를 읽어요<br>2. 획순을 보고 손가락으로 따라 써요<br>3. 뜻·음 퀴즈로 확인하고, 맞힌 한자는 도감에 넣어요<br>4. 내일·3일·7일·14일 뒤에 복습이 자동으로 나와요</div>' +
        '</div>' +
      '</div>' +
      '<div>' +
        '<div class="card pad">' +
          '<div class="between"><b style="font-size:13.5px">이번 급수 진도</b>' + chip(esc(h.level), 'gold') + '</div>' +
          pctBar(S.hjCounts(id).levelLearned, lv.neu, 'gold') +
          '<div class="hint" style="margin-top:6px">' + S.hjCounts(id).levelLearned + ' / ' + lv.neu + '자 · 다음 급수 ' + (HJ.levels[HJ.li(h.level) + 1] ? HJ.levels[HJ.li(h.level) + 1].k : '없음') + '</div>' +
          '<div class="hj-mini-grid" style="margin-top:10px">' + S.hjTodayChars(id).slice(0, 4).map(function (x) { return tile(x, { new: true, flat: true }); }).join('') + '</div>' +
        '</div>' +
        '<div class="card pad" style="margin-top:10px">' +
          '<b style="font-size:13.5px">오답 한자</b>' +
          (h.wrong.length ? '<div class="hj-mini-grid" style="margin-top:8px">' + h.wrong.slice(0, 8).map(function (x) { return tile(x, { flat: true }); }).join('') + '</div>' : '<div class="hint" style="margin-top:4px">아직 없어요. 틀린 한자는 여기에 모여요.</div>') +
        '</div>' +
      '</div>' +
    '</div>';
  }

  /* ---------------- 4. 한자 카드 (획순 · 단어 · 헷갈리는 한자) ---------------- */
  function charScreen() {
    var c = KP.ui.hjChar;
    var d = HJ.chars[c];
    if (!d) { KP.ui.hjChar = null; return '<div class="empty">한자를 찾지 못했어요</div>'; }
    var id = KP.activeChild(), h = S.hjState(id);
    var learned = !!h.learned[c];
    var step = KP.ui.hjStep || 0;
    var total = HJW.has(c) ? HJW.data(c).s.length : 0;
    var n = step ? Math.max(1, Math.round(total * step / 4)) : null;

    var wordRows = d.w.map(function (w) {
      var parts = w.split('').map(function (ch2) { return hoon(ch2); }).join(' + ');
      var rd = '';
      // 단어 읽기: 대표 단어 목록에서 읽기 문자열을 찾아 둠 (없으면 글자별 읽기)
      rd = wordReading(w);
      return '<div class="hj-word"><span class="hw hz">' + esc(w) + '</span><span class="hk"><b>' + esc(rd) + '</b><span>' + esc(parts) + '</span></span></div>';
    }).join('');

    var confs = d.x.map(function (x) {
      return '<button class="hj-ctile' + (x[4] ? '' : ' out') + '"' + (x[4] ? ' data-act="hjChar" data-c="' + esc(x[0]) + '"' : ' disabled') + '>' +
        '<b class="hz">' + esc(x[0]) + '</b><span>' + esc(x[1] + ' ' + x[2]) + '</span></button>';
    }).join('');

    var svgArea = HJW.has(c)
      ? '<div class="hj-board-md hjanim" data-c="' + esc(c) + '">' + HJW.svgAnimated(c, { slow: KP.ui.hjSlow }) + '</div>'
      : '<div class="hj-board-md noanim"><span class="hz">' + esc(c) + '</span><em>이 한자는 획순 그림 대신 따라쓰기로 익혀요</em></div>';

    var steps = [0, 1, 2, 3, 4].map(function (k) {
      return '<button class="hj-stepbtn' + (step === k ? ' on' : '') + '" data-act="hjStep" data-step="' + k + '">' + (k === 0 ? '전체' : Math.round(total * k / 4) + '획') + '</button>';
    }).join('');

    return '<div class="page-head" style="margin-bottom:12px"><div class="ph-t">' +
      '<div class="eyebrow">' + esc(h.level) + ' · ' + (learned ? '도감에 있는 한자' : '오늘 배우는 한자') + '</div>' +
      '<div class="h1" style="font-size:22px">' + esc(d.h + ' ' + d.e) + ' <small>' + esc(c) + '</small></div></div>' +
      '<div class="ph-a"><button class="btn ghost sm" data-act="hjBack">← 돌아가기</button></div></div>' +
      '<div class="hj-charcard">' +
        '<div class="hj-cc-left">' +
          (step ? '<div class="hj-board-md">' + HJW.svg(c, { n: n }) + '</div>' : svgArea) +
          (step ? '<div class="hj-stepnote">' + n + '획까지 보여요</div>' : '') +
          '<div class="hj-controls">' +
            (HJW.has(c) && !step ? '<button class="btn sm" data-act="hjReplay">▶ 다시 보기</button>' +
              '<button class="btn sm ghost" data-act="hjSlow">' + (KP.ui.hjSlow ? '느리게 켜짐' : '느리게') + '</button>' : '') +
            (HJW.has(c) ? '<button class="btn sm ghost" data-act="hjStep" data-step="' + (step ? 0 : 2) + '">' + (step ? '전체 보기' : '단계 보기') + '</button>' : '') +
            '<button class="btn sm gold" data-act="hjGoWrite" data-c="' + esc(c) + '">✍️ 따라쓰기</button>' +
          '</div>' +
          (HJW.has(c) ? '<div class="hj-steps">' + steps + '</div>' : '') +
        '</div>' +
        '<div class="hj-cc-right">' +
          '<div class="hj-readline"><b class="hz">' + esc(c) + '</b><div><b>' + esc(d.h + ' ' + d.e) + '</b><span>부수 ' + esc(d.r) + ' · 총 ' + d.s + '획 · ' + esc(h.level) + '</span></div>' +
            '<span class="hj-lvtag">' + esc(h.level) + '</span></div>' +
          '<div class="hj-meta4">' +
            '<div><span>뜻</span><b>' + esc(d.m.map(function (x) { return x[0]; }).join(', ')) + '</b></div>' +
            '<div><span>음</span><b>' + esc(d.m.map(function (x) { return x[1]; }).join(', ')) + '</b></div>' +
            '<div><span>부수</span><b class="hz">' + esc(d.r) + '</b></div>' +
            '<div><span>총획</span><b>' + d.s + '획</b></div>' +
          '</div>' +
          '<div class="hj-sect"><b>이 한자가 들어간 단어</b><div class="hj-words">' + wordRows + '</div></div>' +
          (d.x.length ? '<div class="hj-sect"><div class="between"><b>헷갈리는 한자</b><span class="hint">모양이나 소리가 비슷해요</span></div>' +
            '<div class="hj-confs">' + confs + '</div>' +
            '<div class="hint" style="margin-top:6px">' + esc(d.x.map(function (x) { return x[0] + ' ' + x[1] + ' ' + x[2]; }).join(' · ')) + '</div></div>' : '') +
          '<div class="hj-cc-actions">' +
            (learned ? '<span class="status-tag done">도감에 있어요</span>' : '<button class="btn green" data-act="hjAddOne" data-c="' + esc(c) + '">📚 도감에 넣기</button>') +
            '<button class="btn ghost" data-act="hjBack">다음 한자 →</button>' +
          '</div>' +
        '</div>' +
      '</div>';
  }

  function wordReading(w) {
    var r = HJ.wr ? HJ.wr(w) : '';
    if (r) return r;
    return w.split('').map(function (ch) {
      var x = HJ.chars[ch];
      return x ? x.e : '';
    }).join('');
  }

  /* ---------------- 5. 쓰기 연습 ---------------- */
  function viewWrite(id) {
    var h = S.hjState(id), d = S.hjDay(id);
    var pool = (d.chars || []).slice();
    if (!pool.length) pool = Object.keys(h.learned).slice(-6);
    if (!pool.length) pool = S.hjTodayChars(id);
    var cur = KP.ui.hjWriteChar && pool.indexOf(KP.ui.hjWriteChar) >= 0 ? KP.ui.hjWriteChar : pool[0];
    KP.ui.hjWriteChar = cur;
    var info = HJ.chars[cur];
    if (!info) return '<div class="empty">글자를 찾지 못했어요</div>';
    var can = HJW.has(cur);

    return '<div class="split">' +
      '<div>' +
        '<div class="card pad">' +
          '<div class="between"><div><b style="font-size:15px">따라쓰기 — ' + esc(cur) + ' ' + esc(info.h + ' ' + info.e) + '</b>' +
            '<div class="hint" style="margin-top:2px">' + info.s + '획 · 부수 ' + esc(info.r) + ' · 연한 글자를 따라 손가락으로 써 보세요</div></div>' +
            '<span class="chip">' + (can ? '획순 채점' : '모양 채점') + '</span></div>' +
          '<div class="hj-writewrap">' +
            '<div class="hj-guide">' + (can ? HJW.svg(cur, { color: '#e6def7' }) : '<span class="hz">' + esc(cur) + '</span>') + '</div>' +
            '<canvas id="hjCanvas" class="hj-canvas"></canvas>' +
            '<div class="hj-gridlines"><i></i><i></i></div>' +
          '</div>' +
          '<div class="hj-writebar">' +
            '<button class="btn ghost sm" data-act="hjClear">지우기</button>' +
            '<button class="btn sm" data-act="hjGrade">채점하기</button>' +
            '<button class="btn sm gold" data-act="hjReplayWrite">정답 보기</button>' +
            '<span id="hjScoreBox" class="hj-scorebox">손가락으로 한 획씩 써 보세요</span>' +
          '</div>' +
          '<div class="hint" style="margin-top:8px">획순이 조금 달라도 모양이 맞으면 통과예요. 틀려도 지우고 다시 쓰면 돼요.</div>' +
        '</div>' +
      '</div>' +
      '<div>' +
        '<div class="card pad">' +
          '<b style="font-size:13.5px">오늘 쓸 한자</b>' +
          '<div class="hj-pickgrid">' + pool.map(function (x) {
            return '<button class="hj-pick' + (x === cur ? ' on' : '') + '" data-act="hjPickWrite" data-c="' + esc(x) + '"><b class="hz">' + esc(x) + '</b><span>' + esc(HJ.chars[x] ? HJ.chars[x].e : '') + '</span></button>';
          }).join('') + '</div>' +
        '</div>' +
        '<div class="card pad" style="margin-top:10px">' +
          '<b style="font-size:13.5px">' + esc(cur) + '의 단어</b>' +
          '<div class="hj-words" style="margin-top:6px">' + info.w.slice(0, 3).map(function (w) {
            return '<div class="hj-word"><span class="hw hz">' + esc(w) + '</span><span class="hk"><b>' + esc(w.split('').map(function (x) { return HJ.chars[x] ? HJ.chars[x].e : ''; }).join('')) + '</b><span>' + esc(w.split('').map(function (x) { return HJ.chars[x] ? HJ.chars[x].h + ' ' + HJ.chars[x].e : ''; }).join(' + ')) + '</span></span></div>';
          }).join('') + '</div>' +
        '</div>' +
      '</div>' +
    '</div>';
  }

  /* ---------------- 6. 복습 ---------------- */
  function viewReview(id) {
    var h = S.hjState(id), due = S.hjDueList(id), d = S.hjDay(id);
    var boxes = [0, 1, 2, 3, 4];
    var byBox = { 0: [], 1: [], 2: [], 3: [], 4: [] };
    Object.keys(h.learned).forEach(function (c) {
      var it = h.learned[c];
      var b = Math.min(4, it.box || 0);
      byBox[b].push(c);
    });
    var boxCards = boxes.slice(0, 4).map(function (b) {
      var names = ['오늘 배운 한자', '1일 복습', '3일 복습', '7일 복습'];
      var chars = byBox[b] || [];
      return '<div class="hj-box">' +
        '<div class="hb-h"><b>' + names[b] + '</b><span class="pill">' + chars.length + '자</span></div>' +
        '<div class="hj-boxchars">' + (chars.slice(0, 6).map(function (c) { return '<span class="hb-c hz">' + esc(c) + '</span>'; }).join('') || '<span class="hint">비어 있어요</span>') +
          (chars.length > 6 ? '<span class="hb-more">+' + (chars.length - 6) + '</span>' : '') + '</div>' +
        '</div>';
    }).join('');

    var week = [];
    for (var i = 6; i >= 0; i--) {
      var dt = new Date(); dt.setDate(dt.getDate() - i);
      var day = dt.getFullYear() + '-' + ('0' + (dt.getMonth() + 1)).slice(-2) + '-' + ('0' + dt.getDate()).slice(-2);
      var r = h.reviews[day];
      week.push({ day: day, r: r });
    }

    return '<div class="split">' +
      '<div>' +
        '<div class="card pad">' +
          '<div class="between"><div><b style="font-size:15px">오늘의 복습</b>' +
            '<div class="hint" style="margin-top:2px">배운 날 +1·3·7·14일 · 한 번에 최대 20자</div></div>' +
            '<span class="chip ' + (due.length ? 'gold' : '') + '">' + due.length + '자 기다려요</span></div>' +
          '<div class="hj-duewrap">' + (due.length ? due.slice(0, 20).map(function (x) { return '<span class="hb-c hz ' + (x.wrong ? 'wrong' : '') + '">' + esc(x.c) + '</span>'; }).join('') : '<div class="empty" style="padding:14px"><div class="em">🌿</div>오늘 복습할 한자가 없어요</div>') + '</div>' +
          '<div style="display:flex;gap:8px;margin-top:10px;flex-wrap:wrap">' +
            (due.length ? '<button class="btn gold" data-act="hjStartReview">복습 퀴즈 시작</button>' : '<span class="status-tag done">오늘 복습 끝</span>') +
            '<button class="btn ghost" data-act="hjTab" data-tab="today">오늘의 한자 보기</button>' +
          '</div>' +
        '</div>' +
        '<div class="sec-title">스페이스 반복 칸</div>' +
        '<div class="hj-boxes">' + boxCards + '</div>' +
        '<div class="hj-note">맞히면 다음 칸으로 넘어가고(1→3→7→14일), 틀리면 오늘 칸으로 돌아와요.</div>' +
      '</div>' +
      '<div>' +
        '<div class="card pad">' +
          '<div class="between"><b style="font-size:13.5px">오답 한자</b><span class="hint">' + h.wrong.length + '자</span></div>' +
          (h.wrong.length ? '<div class="hj-mini-grid" style="margin-top:8px">' + h.wrong.slice(0, 12).map(function (x) { return tile(x, { flat: true }); }).join('') + '</div>' : '<div class="hint" style="margin-top:4px">틀린 한자는 여기에 모여요</div>') +
        '</div>' +
        '<div class="card pad" style="margin-top:10px">' +
          '<b style="font-size:13.5px">주간 복습 기록</b>' +
          '<div class="hj-week big" style="margin-top:8px">' + week.map(function (w) {
            var p = w.r && w.r.total ? Math.round(w.r.correct / w.r.total * 100) : 0;
            return '<div class="hj-wcol' + (w.r ? '' : ' off') + '"><i style="height:' + Math.max(4, p) + '%"></i><b>' + (w.r ? p + '%' : '·') + '</b><span>' + U.shortDay(w.day) + '</span></div>';
          }).join('') + '</div>' +
          '<div class="hint" style="margin-top:6px">최근 7일 · 막대는 그날 복습 정답률이에요</div>' +
        '</div>' +
      '</div>' +
    '</div>';
  }

  /* ---------------- 7. 도감 ---------------- */
  function viewDex(id) {
    var h = S.hjState(id), c = S.hjCounts(id);
    var filter = KP.ui.hjDexLv || 'cur';
    var lvs = ['cur', 'all'].concat(HJ.levels.map(function (l) { return l.k; }));
    var shown = {};
    if (filter === 'all') shown = HJ.chars;
    else if (filter === 'cur') { HJ.byLevel[h.level].forEach(function (x) { shown[x] = HJ.chars[x]; }); }
    else { (HJ.byLevel[filter] || []).forEach(function (x) { shown[x] = HJ.chars[x]; }); }

    var groups = HJ.levels.map(function (l) {
      var chars = (filter === 'cur' ? (l.k === h.level ? HJ.byLevel[l.k] : []) : filter === 'all' ? HJ.byLevel[l.k] : (filter === l.k ? HJ.byLevel[l.k] : []));
      if (!chars.length) return '';
      var got = chars.filter(function (x) { return h.learned[x]; }).length;
      return '<div class="hj-dexgroup">' +
        '<div class="between"><b>' + esc(l.k) + ' <small>' + got + ' / ' + chars.length + '자</small></b>' + pctBar(got, chars.length, 'gold') + '</div>' +
        '<div class="hj-dexgrid">' + chars.map(function (x) {
          var on = !!h.learned[x];
          return '<button class="hj-dextile' + (on ? ' on' : '') + '" data-act="hjChar" data-c="' + esc(x) + '"' + (on ? '' : '') + '>' +
            '<b class="hz">' + esc(x) + '</b><span>' + esc(on ? HJ.chars[x].e : '?') + '</span></button>';
        }).join('') + '</div>' +
        '</div>';
    }).join('');

    return '<div class="card pad">' +
        '<div class="between" style="flex-wrap:wrap;gap:8px">' +
          '<div><b style="font-size:15px">나의 한자 도감</b><div class="hint" style="margin-top:2px">' + c.total + ' / 500자 · ' + c.allPct + '% 수집</div></div>' +
          '<div style="display:flex;gap:6px;flex-wrap:wrap">' + chip('도감 ' + c.total, 'gold') + chip('급수 ' + esc(h.level)) + chip('목표 ' + esc(h.goal)) + '</div>' +
        '</div>' +
        '<div style="margin-top:8px">' + pctBar(c.total, 500, 'gold') + '</div>' +
        '<div class="hj-dexsum">' + HJ.levels.map(function (l) {
          return '<div><b>' + esc(l.k) + '</b><span>' + (c.by[l.k] || 0) + ' / ' + l.neu + '</span></div>';
        }).join('') + '</div>' +
      '</div>' +
      '<div class="seg hj-tabs" style="margin:12px 0">' + lvs.map(function (k) {
        var lb = k === 'cur' ? '지금 급수' : k === 'all' ? '전체 500자' : k;
        return '<button class="' + (filter === k ? 'on' : '') + '" data-act="hjDexLv" data-lv="' + esc(k) + '">' + esc(lb) + '</button>';
      }).join('') + '</div>' +
      (groups || '<div class="empty"><div class="em">📚</div>표시할 한자가 없어요</div>') +
      '<div class="hj-note">모은 한자를 누르면 뜻·음·단어·획순을 다시 볼 수 있어요. 칭호는 ' + (c.total >= 300 ? '한자 달인' : c.total >= 100 ? '한자 모험가' : c.total >= 50 ? '한자 새싹' : '한자 입문') + '예요.</div>';
  }

  /* ---------------- 8. 모의시험 ---------------- */
  function viewExam(id) {
    var h = S.hjState(id), c = S.hjCounts(id);
    var lvKey = KP.ui.hjExamLv || h.level;
    var lv = HJ.level(lvKey);
    var full = !!KP.ui.hjExamFull;
    var count = full ? lv.q : 10;
    var recent = h.exams.slice(0, 6);
    var max = Math.max.apply(null, recent.map(function (x) { return x.total ? Math.round(x.correct / x.total * 100) : 0 }).concat([100]));
    var last = h.exams[0];
    var wrong = last ? (last.wrong || []) : [];

    return '<div class="split">' +
      '<div>' +
        '<div class="card pad">' +
          '<div class="between"><b style="font-size:15px">급수 모의시험</b><span class="chip">한국어문회 기준</span></div>' +
          '<div class="hint" style="margin-top:3px">음·뜻 40% · 한자어 40% · 쓰기 20% · 합격선 70%</div>' +
          '<div class="hj-exlv" style="margin-top:10px">' + HJ.levels.map(function (l) {
            return '<button class="' + (l.k === lvKey ? 'on' : '') + '" data-act="hjExamLv" data-lv="' + esc(l.k) + '">' + esc(l.k) + '<span>' + l.cum + '자</span></button>';
          }).join('') + '</div>' +
          '<div class="hj-exmode" style="margin-top:10px">' +
            '<button class="' + (!full ? 'on' : '') + '" data-act="hjExamFull" data-full="0">미니 10문항<span>약 3분</span></button>' +
            '<button class="' + (full ? 'on' : '') + '" data-act="hjExamFull" data-full="1">실전 ' + lv.q + '문항<span>약 ' + Math.round(lv.q * 0.6) + '분</span></button>' +
          '</div>' +
          '<button class="btn gold wide" style="margin-top:12px" data-act="hjStartExam">' + esc(lvKey) + ' 모의시험 시작 · ' + count + '문항</button>' +
          '<div class="hint" style="margin-top:6px">출제 범위: ' + esc(lvKey) + '까지 누적 ' + lv.cum + '자 중에서 나와요.</div>' +
        '</div>' +
        (last ? '<div class="card pad" style="margin-top:10px">' +
          '<div class="between"><b style="font-size:13.5px">최근 성적 · 오답 분석</b><span class="hint">' + dayShort(last.day) + '</span></div>' +
          '<div class="hj-lastscore"><b>' + Math.round(last.correct / last.total * 100) + '%</b><span>' + last.correct + ' / ' + last.total + ' · ' + (last.correct / last.total >= 0.7 ? '합격선 통과' : '조금 더!') + '</span></div>' +
          (wrong.length ? '<div class="hj-mini-grid" style="margin-top:8px">' + wrong.slice(0, 10).map(function (x) { return '<button class="hj-tile" data-act="hjChar" data-c="' + esc(x) + '"><b class="hz">' + esc(x) + '</b><span>' + esc(HJ.chars[x] ? HJ.chars[x].h + ' ' + HJ.chars[x].e : '') + '</span></button>'; }).join('') + '</div>' : '<div class="hint" style="margin-top:4px">틀린 문제가 없어요!</div>') +
        '</div>' : '') +
      '</div>' +
      '<div>' +
        '<div class="card pad">' +
          '<b style="font-size:13.5px">최근 성적</b>' +
          (recent.length ? '<div class="hj-bars">' + recent.slice().reverse().map(function (x) {
            var p = x.total ? Math.round(x.correct / x.total * 100) : 0;
            return '<div class="hj-bcol"><b>' + p + '%</b><i class="' + (p >= 70 ? 'ok' : '') + '" style="height:' + Math.max(5, p) + '%"></i><span>' + esc(x.lv) + '</span></div>';
          }).join('') + '<div class="hj-passline"><span>70%</span></div></div>' : '<div class="empty" style="padding:14px"><div class="em">📝</div>아직 시험 기록이 없어요</div>') +
        '</div>' +
        '<div class="card pad" style="margin-top:10px">' +
          '<b style="font-size:13.5px">시험 전에 챙겨요</b>' +
          '<div class="hint" style="margin-top:4px;line-height:1.7">· ' + esc(lvKey) + ' 시험은 누적 ' + lv.cum + '자에서 골라요<br>· 배운 한자가 많을수록 유리해요<br>· 쓰기 문제는 화면에 손가락으로 써요<br>· 70% 넘으면 합격! 틀린 한자는 오답에 남아요</div>' +
          '<div class="hint" style="margin-top:6px">도감 ' + c.total + '자 · ' + esc(lvKey) + ' 범위 ' + HJ.pool(lvKey).filter(function (x) { return h.learned[x]; }).length + ' / ' + lv.cum + '자 배움</div>' +
        '</div>' +
      '</div>' +
    '</div>';
  }

  /* ============================================================
     퀴즈 엔진
     ============================================================ */
  function pickOptions(correct, pool, key) {
    var opts = [correct];
    var seen = {}; seen[key(correct)] = 1;
    var list = shuffle(pool);
    for (var i = 0; i < list.length && opts.length < 4; i++) {
      var v = list[i];
      var k = key(v);
      if (seen[k]) continue;
      seen[k] = 1;
      opts.push(v);
    }
    var sh = shuffle(opts);
    return { options: sh, answer: sh.indexOf(correct) };
  }

  function qHoon(c, pool) {
    var d = HJ.chars[c];
    var correct = d.h + ' ' + d.e;
    var o = pickOptions(correct, pool.map(function (x) { return HJ.chars[x].h + ' ' + HJ.chars[x].e; }), function (s) { return s; });
    return { type: 'hoon', c: c, q: '‘' + c + '’의 음과 뜻으로 알맞은 것은?', options: o.options, answer: o.answer, explain: c + ' = ' + correct + ' — ' + (d.w[0] || '') + (d.w[1] ? ', ' + d.w[1] : '') };
  }
  function qBlank(c, pool) {
    var d = HJ.chars[c];
    var words = d.w.filter(function (w) { return w.indexOf(c) >= 0; });
    var w = words[Math.floor(Math.random() * words.length)] || (c);
    if (w.length < 2) w = d.w[0] || c;
    var shown = w.split('').map(function (x) { return x === c ? '□' : x; }).join('');
    var o = pickOptions(c, pool, function (x) { return x; });
    return { type: 'blank', c: c, word: w, q: '□에 들어갈 한자는? <span class="hj-blankword">' + esc(shown) + '</span> <span class="hint">(' + esc(w.split('').map(function (x) { return HJ.chars[x] ? HJ.chars[x].e : ''; }).join('')) + ')</span>', options: o.options, answer: o.answer, big: true, explain: w + ' = ' + w.split('').map(function (x) { return hoon(x); }).join(' + ') };
  }
  function qWord(c, pool) {
    var d = HJ.chars[c];
    var words = d.w.filter(function (w) { return w.length >= 2 && w.indexOf(c) >= 0; });
    var w = words[0] || c;
    var reading = w.split('').map(function (x) { return HJ.chars[x] ? HJ.chars[x].e : ''; }).join('');
    var others = [];
    pool.forEach(function (x) { (HJ.chars[x].w || []).forEach(function (ww) { if (ww !== w) others.push(ww); }); });
    var o = pickOptions(w, others, function (x) { return x; });
    return { type: 'word', c: c, q: '‘' + reading + '’를 한자로 쓰면?', options: o.options, answer: o.answer, hz: true, explain: w + ' = ' + reading + ' (' + w.split('').map(function (x) { return hoon(x); }).join(' + ') + ')' };
  }
  function qWrite(c) {
    var d = HJ.chars[c];
    return { type: 'write', c: c, q: '‘' + d.h + ' ' + d.e + '’' + josa(d.e, '을/를') + ' 손가락으로 써 보세요', answer: c, explain: c + ' = ' + d.h + ' ' + d.e + ' — ' + (d.w.slice(0, 2).join(', ') || '') };
  }

  function buildQuestions(mode, opts) {
    var id = KP.activeChild(), h = S.hjState(id);
    opts = opts || {};
    if (mode === 'today') {
      var chars = S.hjDay(id).chars.slice();
      var pool = HJ.pool(h.level).filter(function (x) { return S.hjState ? true : true; });
      var out = [];
      chars.forEach(function (c) {
        out.push(qHoon(c, pool.length > 4 ? pool : HJ.order));
        out.push(qBlank(c, HJ.order));
      });
      return shuffle(out).slice(0, Math.max(6, Math.min(12, chars.length * 2)));
    }
    if (mode === 'review') {
      var due = S.hjDueList(id);
      return due.map(function (x, i) {
        var pool = HJ.pool(h.level).length > 4 ? HJ.pool(h.level) : HJ.order;
        return i % 2 ? qBlank(x.c, HJ.order) : qHoon(x.c, pool);
      });
    }
    if (mode === 'diag') {
      var lvs = HJ.levels.slice(0, 5);
      var out2 = [];
      lvs.forEach(function (l, li) {
        var cs = shuffle(HJ.byLevel[l.k]).slice(0, 2);
        cs.forEach(function (c, ci) {
          out2.push(li % 2 === ci ? qBlank(c, HJ.pool(l.k)) : qHoon(c, HJ.pool(l.k)));
        });
      });
      return out2;
    }
    /* exam */
    var lvKey = opts.lv || h.level;
    var full = !!opts.full;
    var lvl = HJ.level(lvKey);
    var n = full ? lvl.q : 10;
    var poolAll = HJ.pool(lvKey);
    var chars2 = shuffle(poolAll).slice(0, Math.min(poolAll.length, n));
    var nWrite = Math.max(1, Math.round(n * 0.2));
    var nWord = Math.round(n * 0.4);
    var qs = [];
    chars2.forEach(function (c, i) {
      if (i < nWrite && HJW.has(c)) qs.push(qWrite(c));
      else if (i < nWrite + nWord) qs.push(qWord(c, poolAll));
      else qs.push(qHoon(c, poolAll));
    });
    return shuffle(qs);
  }

  var MODE_INFO = {
    today: { title: '오늘의 한자 퀴즈', sub: '뜻·음과 단어로 확인해요' },
    review: { title: '복습 퀴즈', sub: '잊어버리기 전에 다시!' },
    exam: { title: '모의시험', sub: '합격선 70%' },
    diag: { title: '급수 진단', sub: '8급~6급 10문제' }
  };

  KP.hjStartQuiz = function (mode, opts) {
    var qs = buildQuestions(mode, opts);
    if (!qs.length) { U.toast('풀 문제가 없어요'); return; }
    KP.hjq = {
      mode: mode, idx: 0, answered: false, picked: null, results: [],
      questions: qs, opts: opts || {}, lv: (opts && opts.lv) || S.hjState(KP.activeChild()).level,
      full: !!(opts && opts.full), writeDone: false, writeResult: null
    };
    KP.render();
  };

  KP.hjAnswer = function (i) {
    var q = KP.hjq;
    if (!q || q.answered) return;
    var cur = q.questions[q.idx];
    q.picked = Number(i);
    q.answered = true;
    var ok = Number(i) === cur.answer;
    q.results.push({ c: cur.c, ok: ok, type: cur.type });
    KP.render();
  };

  KP.hjWriteAnswer = function (ok, info) {
    var q = KP.hjq;
    if (!q) return;
    var cur = q.questions[q.idx];
    if (q.answered) return;
    q.answered = true; q.picked = -1;
    q.writeResult = info || null;
    q.results.push({ c: cur.c, ok: !!ok, type: 'write' });
    KP.render();
  };

  KP.hjNext = function () {
    var q = KP.hjq;
    if (!q) return;
    if (q.idx < q.questions.length - 1) {
      q.idx++; q.answered = false; q.picked = null; q.writeResult = null;
      KP.render();
      return;
    }
    finishQuiz();
  };

  function finishQuiz() {
    var q = KP.hjq, id = KP.activeChild();
    var correct = q.results.filter(function (r) { return r.ok; }).length;
    var total = q.questions.length;
    q.done = true; q.correct = correct; q.total = total;
    var req = null;
    if (q.mode === 'today') req = S.hjQuizSave(id, q.results) || req;
    else if (q.mode === 'review') { S.hjReviewSave(id, q.results); S.hjSave(id); }
    else if (q.mode === 'exam') {
      var h = S.hjState(id);
      h.exams.unshift({ lv: q.lv, full: q.full, total: total, correct: correct, at: new Date().toISOString(), day: S.today(), wrong: q.results.filter(function (r) { return !r.ok; }).map(function (r) { return r.c; }).slice(0, 20) });
      h.exams = h.exams.slice(0, 12);
      S.save();
    } else if (q.mode === 'diag') {
      var lvs = HJ.levels.slice(0, 5);
      var per = {};
      q.results.forEach(function (r) {
        var d = HJ.chars[r.c];
        if (!d) return;
        var k = HJ.levels[d.l].k;
        per[k] = per[k] || { n: 0, ok: 0 };
        per[k].n++; if (r.ok) per[k].ok++;
      });
      var start = '8급';
      for (var i = 0; i < lvs.length; i++) {
        var p = per[lvs[i].k];
        if (p && p.n && p.ok / p.n < 0.6) { start = lvs[i].k; break; }
        start = HJ.levels[Math.min(i + 1, HJ.levels.length - 1)].k;
      }
      S.hjDiagSave(id, { level: start, correct: correct, total: total });
      KP.ui.hjDiagRes = start;
    }
    KP.render();
    if (req) U.toast('오늘의 한자 미션 완료 요청을 보냈어요');
  }

  KP.hjExitQuiz = function () {
    KP.hjq = null;
    KP.ui.hjTab = 'home';
    KP.ui.hjChar = null;
    KP.render();
  };

  function quizScreen() {
    var q = KP.hjq;
    if (q.done) return quizResult(q);
    var cur = q.questions[q.idx];
    var info = MODE_INFO[q.mode] || {};
    var opts = cur.options ? cur.options.map(function (o, i) {
      var cls = '';
      if (q.answered) {
        if (i === cur.answer) cls = 'ok';
        else if (i === q.picked) cls = 'bad';
      }
      return '<button class="opt ' + cls + (cur.hz || cur.type === 'blank' ? ' hz' : '') + '" data-act="hjPick" data-i="' + i + '"' + (q.answered ? ' disabled' : '') + '>' +
        '<span class="num">' + (i + 1) + '</span><span>' + esc(o) + '</span>' +
        (q.answered && i === cur.answer ? '<span class="tick">✓</span>' : q.answered && i === q.picked ? '<span class="tick">✕</span>' : '') + '</button>';
    }).join('') : '';

    var writeBox = '';
    if (cur.type === 'write') {
      writeBox = '<div class="hj-writewrap sm">' +
        '<canvas id="hjExamCanvas" class="hj-canvas"></canvas><div class="hj-gridlines"><i></i><i></i></div></div>' +
        '<div class="hj-hintline">' + esc(cur.q) + ' · 연한 안내선 없이 직접 써 보세요</div>' +
        '<div class="hj-writebar">' +
          '<button class="btn ghost sm" data-act="hjExamClear">지우기</button>' +
          '<button class="btn sm" data-act="hjExamGrade">채점하기</button>' +
          '<button class="btn sm gold" data-act="hjExamShow">정답 보기</button>' +
          '<span class="hj-scorebox" id="hjScoreBox">손가락으로 써 보세요</span>' +
        '</div>';
    }

    var feedback = '';
    if (q.answered && cur.type !== 'write') {
      var ok = q.picked === cur.answer;
      feedback = '<div class="feedback ' + (ok ? 'ok' : 'bad') + '">' +
        '<div class="fb-h"><span class="ckc">' + (ok ? '✓' : '✕') + '</span>' + (ok ? '정답이에요!' : '아쉬워요, 다시 확인해 봐요') + '</div>' +
        (ok ? '' : '<div class="fb-x">정답은 <b>' + esc(cur.options[cur.answer]) + '</b>예요.</div>') +
        '<div class="fb-ex"><b>쉬운 해설</b>' + esc(cur.explain) + '</div></div>';
    } else if (q.answered && cur.type === 'write') {
      var wok = q.results[q.results.length - 1] && q.results[q.results.length - 1].ok;
      feedback = '<div class="feedback ' + (wok ? 'ok' : 'bad') + '">' +
        '<div class="fb-h"><span class="ckc">' + (wok ? '✓' : '✕') + '</span>' + (wok ? '잘 썼어요!' : '조금 더 또박또박 써 봐요') + '</div>' +
        '<div class="fb-ex"><b>정답</b><span class="hz" style="font-size:26px">' + esc(cur.answer) + '</span> · ' + esc(cur.explain) + '</div></div>';
    }

    var progress = q.questions.map(function (_, i) {
      return '<i class="' + (i < q.idx ? 'on' : i === q.idx && q.answered ? 'on' : '') + '"></i>';
    }).join('');

    return '<div class="page-head" style="margin-bottom:12px"><div class="ph-t">' +
      '<div class="eyebrow">' + esc(info.sub || '') + ' · ' + esc(q.lv || '') + '</div>' +
      '<div class="h1" style="font-size:22px">' + esc(info.title || '퀴즈') + '</div></div>' +
      '<div class="ph-a"><button class="btn ghost sm" data-act="hjExitQuiz">나가기</button></div></div>' +
      '<div class="quiz-top"><div class="qt-l"><span class="q-num">Q ' + (q.idx + 1) + ' / ' + q.questions.length + '</span></div>' +
      '<div class="quiz-prog">' + progress + '</div></div>' +
      '<div class="quiz-card">' +
        '<div class="q-meta"><span class="tag-soft">' + (cur.type === 'hoon' ? '음·뜻' : cur.type === 'blank' ? '한자어' : cur.type === 'word' ? '한자어' : '쓰기') + '</span>' +
          '<span class="chip">' + esc(HJ.chars[cur.c] ? HJ.chars[cur.c].h + ' ' + HJ.chars[cur.c].e : '') + '</span></div>' +
        '<div class="q-text">' + (cur.big ? '<span class="q-big hz">' + esc(cur.c) + '</span> ' : '') + U.math(cur.q) + '</div>' +
        writeBox + '<div class="opts">' + opts + '</div>' + feedback +
        '<div class="quiz-foot">' +
          (q.answered ? '<button class="btn green wide" data-act="hjNext">' + (q.idx + 1 < q.questions.length ? '다음 문제 →' : '결과 보기 →') + '</button>'
            : cur.type === 'write' ? '<span class="hint">써서 채점하거나, 정답 보기를 눌러요</span>' : '<button class="btn ghost wide" disabled>보기를 고르면 바로 채점돼요</button>') +
        '</div>' +
      '</div>' +
      '<div class="hint" style="text-align:center;margin-top:10px">' + (q.mode === 'exam' ? '70% 넘으면 합격! 틀린 한자는 오답에 남아요' : q.mode === 'diag' ? '모르면 찍어도 괜찮아요 — 결과로 시작 급수를 정해요' : '맞히면 다음 문제로 넘어가요') + '</div>';
  }

  function quizResult(q) {
    var p = Math.round(q.correct / q.total * 100);
    var pass = p >= 70;
    var wrong = q.results.filter(function (r) { return !r.ok; });
    var title = p === 100 ? '완벽해요! 🏆' : p >= 80 ? '아주 잘했어요! 🎉' : p >= 60 ? '좋아요, 조금만 더! 💪' : '괜찮아요, 다시 복습해요 🌱';
    var extra = '';
    if (q.mode === 'exam') {
      extra = '<div class="notice" style="width:100%;text-align:left"><div>' + (pass ? '🏅 합격선 70%를 넘었어요! ' + esc(q.lv) + ' 도전해 볼까요?' : '📈 합격선 70%까지 ' + Math.max(0, Math.ceil(q.total * 0.7) - q.correct) + '문제 남았어요') + '</div><div>틀린 한자는 복습 칸에 다시 넣어 두었어요</div></div>';
    } else if (q.mode === 'today') {
      extra = '<div class="notice" style="width:100%;text-align:left"><div>✅ 오늘의 한자 퀴즈 기록을 저장했어요</div><div>도감에 넣으면 1·3·7·14일 복습이 자동으로 잡혀요</div></div>';
    } else if (q.mode === 'review') {
      extra = '<div class="notice" style="width:100%;text-align:left"><div>🔁 맞힌 한자는 다음 칸(1→3→7→14일)으로 넘어갔어요</div><div>틀린 한자는 오늘 칸으로 돌아와요</div></div>';
    } else if (q.mode === 'diag') {
      extra = '<div class="notice" style="width:100%;text-align:left"><div>🧭 진단 결과: <b>' + esc(S.hjState(KP.activeChild()).diag ? S.hjState(KP.activeChild()).diag.level : '8급') + '</b>부터 시작하면 좋아요</div><div>급수 탭에서 시작 급수를 바꿀 수 있어요</div></div>';
    }
    return '<div class="page-head" style="margin-bottom:12px"><div class="ph-t"><div class="eyebrow">채점 결과</div>' +
      '<div class="h1" style="font-size:22px">' + esc((MODE_INFO[q.mode] || {}).title || '결과') + '</div></div></div>' +
      '<div class="quiz-card"><div class="quiz-result">' +
        '<div class="ring" style="--pct:' + p + '%"><b>' + p + '%</b></div>' +
        '<h3>' + title + '</h3>' +
        '<p>' + q.total + '문제 중 <b>' + q.correct + '문제</b> 정답' + (q.mode === 'exam' ? ' · ' + (pass ? '합격선 통과' : '합격선 70%') : '') + '</p>' +
        extra +
        (wrong.length ? '<div class="hj-wronglist">' + wrong.slice(0, 12).map(function (r) {
          return '<button class="hj-tile" data-act="hjChar" data-c="' + esc(r.c) + '"><b class="hz">' + esc(r.c) + '</b><span>' + esc(HJ.chars[r.c] ? HJ.chars[r.c].h + ' ' + HJ.chars[r.c].e : '') + '</span></button>';
        }).join('') + '</div>' : '') +
        '<div class="quiz-foot" style="width:100%">' +
          '<button class="btn ghost" data-act="hjExitQuiz">한자 홈</button>' +
          (wrong.length ? '<button class="btn" data-act="hjRetryWrong">틀린 한자 다시</button>' : '<button class="btn" data-act="hjTab" data-tab="dex">도감 보기</button>') +
        '</div>' +
      '</div></div>';
  }

  KP.hjRetryWrong = function () {
    var q = KP.hjq;
    var wrong = q.results.filter(function (r) { return !r.ok; }).map(function (r) { return r.c; });
    var pool = HJ.order;
    var qs = wrong.map(function (c) { return qHoon(c, pool); });
    KP.hjq = { mode: 'review', idx: 0, answered: false, picked: null, results: [], questions: qs, writeResult: null };
    KP.render();
  };

  /* ============================================================
     화면 붙인 뒤 — 캔버스·애니메이션 연결 (app.js render 에서 호출)
     ============================================================ */
  KP.hjAfter = function () {
    if (KP.ui.mode === 'kid' || KP.ui.mode === 'parent') {
      if (KP.ui.view !== 'hanja') { KP.hjTrace = null; return; }
    } else { KP.hjTrace = null; return; }
    /* 획순 애니메이션 */
    var host = document.querySelector('.hjanim');
    if (host) {
      if (KP.ui.hjChar && KP.hjAnimFor !== KP.ui.hjChar + '|' + KP.ui.hjStep + '|' + KP.ui.hjSlow) {
        KP.hjAnimFor = KP.ui.hjChar + '|' + KP.ui.hjStep + '|' + KP.ui.hjSlow;
        HJW.animate(host, { slow: KP.ui.hjSlow });
      }
    } else KP.hjAnimFor = null;

    /* 따라쓰기 판 */
    var cv = document.getElementById('hjCanvas');
    if (cv && cv.dataset.bound !== '1') {
      cv.dataset.bound = '1';
      KP.hjTrace = HJW.trace(cv, KP.ui.hjWriteChar, {});
    }
    var ecv = document.getElementById('hjExamCanvas');
    if (ecv && ecv.dataset.bound !== '1') {
      ecv.dataset.bound = '1';
      KP.hjExamTrace = HJW.trace(ecv, KP.hjq && KP.hjq.questions[KP.hjq.idx] ? KP.hjq.questions[KP.hjq.idx].c : '', {});
    }
  };

  /* ---------------- 액션 ---------------- */
  var A = {
    hjTab: function (d) { KP.ui.hjTab = d.tab; KP.ui.hjChar = null; KP.hjq = null; KP.ui.hjStep = 0; KP.render(); },
    hjBack: function () {
      var day = S.hjDay(KP.activeChild());
      var list = day.chars || [];
      var i = list.indexOf(KP.ui.hjChar);
      if (i >= 0 && i < list.length - 1) { KP.ui.hjChar = list[i + 1]; KP.ui.hjStep = 0; KP.ui.hjSlow = false; }
      else { KP.ui.hjChar = null; }
      KP.render();
    },
    hjChar: function (d) { KP.hjq = null; KP.ui.hjChar = d.c; KP.ui.hjStep = 0; KP.ui.hjSlow = false; KP.render(); },
    hjStep: function (d) { KP.ui.hjStep = Number(d.step) || 0; KP.render(); },
    hjSlow: function () { KP.ui.hjSlow = !KP.ui.hjSlow; KP.render(); },
    hjReplay: function () {
      var host = document.querySelector('.hjanim');
      if (host) HJW.animate(host, { slow: KP.ui.hjSlow });
    },
    hjAddOne: function (d) {
      S.hjAddDex(KP.activeChild(), [d.c]);
      U.toast(d.c + '을(를) 도감에 넣었어요');
      KP.render();
    },
    hjAddToday: function () {
      var id = KP.activeChild();
      var d = S.hjDay(id);
      S.hjAddDex(id, d.chars);
      U.toast('오늘 한자 ' + d.chars.length + '자를 도감에 넣었어요 · 1·3·7·14일 복습이 잡혔어요');
      KP.render();
    },
    hjStartLearn: function () {
      var id = KP.activeChild();
      S.hjLearnDone(id);
      KP.ui.hjTab = 'today';
      KP.ui.hjChar = (S.hjDay(id).chars || [])[0] || null;
      KP.render();
    },
    hjStartTodayQuiz: function () { KP.hjStartQuiz('today'); },
    hjStartReview: function () { KP.hjStartQuiz('review'); },
    hjStartDiag: function () { KP.hjStartQuiz('diag'); },
    hjStartExam: function () {
      var id = KP.activeChild();
      KP.hjStartQuiz('exam', { lv: KP.ui.hjExamLv || S.hjState(id).level, full: KP.ui.hjExamFull });
    },
    hjExamLv: function (d) { KP.ui.hjExamLv = d.lv; KP.render(); },
    hjExamFull: function (d) { KP.ui.hjExamFull = d.full === '1'; KP.render(); },
    hjDexLv: function (d) { KP.ui.hjDexLv = d.lv; KP.render(); },
    hjSetLevel: function (d) {
      var id = KP.activeChild();
      U.confirm({ title: '급수 바꾸기', body: '<b>' + esc(d.lv) + '</b>부터 배울까요? 지금 도감에 모은 한자는 그대로 남아요.', ok: '이 급수로' }).then(function (ok) {
        if (!ok) return;
        S.hjSetLevel(id, d.lv, S.hjState(id).goal);
        U.toast(d.lv + '부터 배워요');
        KP.render();
      });
    },
    hjSetGoal: function (d) {
      var id = KP.activeChild();
      S.hjSetLevel(id, S.hjState(id).level, d.lv);
      U.toast('목표를 ' + d.lv + '(으)로 정했어요');
      KP.render();
    },
    hjReroll: function () {
      var id = KP.activeChild();
      var h = S.hjState(id), d = S.hjDay(id);
      var pool = (HJ.byLevel[h.level] || []).filter(function (c) { return !h.learned[c] && (d.chars || []).indexOf(c) < 0; });
      var n = S.hjRate(id);
      var extra = shuffle(pool).slice(0, Math.max(1, Math.min(3, pool.length)));
      d.chars = shuffle((d.chars || []).concat(extra)).slice(0, n);
      S.save();
      U.toast('오늘의 한자를 다시 골랐어요');
      KP.render();
    },
    hjGoWrite: function (d) {
      var id = KP.activeChild();
      if (d && d.c) KP.ui.hjWriteChar = d.c;
      else {
        var day = S.hjDay(id);
        KP.ui.hjWriteChar = (day.chars || [])[0] || KP.ui.hjWriteChar;
      }
      KP.ui.hjChar = null;
      KP.ui.hjTab = 'write';
      KP.render();
    },
    hjPickWrite: function (d) { KP.ui.hjWriteChar = d.c; KP.render(); },
    hjClear: function () { if (KP.hjTrace) KP.hjTrace.clear(); var b = document.getElementById('hjScoreBox'); if (b) b.textContent = '손가락으로 한 획씩 써 보세요'; },
    hjGrade: function () {
      var id = KP.activeChild(), c = KP.ui.hjWriteChar;
      var box = document.getElementById('hjScoreBox');
      if (!KP.hjTrace) return;
      var res = HJW.has(c) ? KP.hjTrace.grade() : (function () {
        var cv = document.getElementById('hjCanvas');
        var m = HJW.maskGrade(cv, c);
        return { score: m.score, acc: m.acc, total: 1, covered: 1 };
      })();
      var msg = res.score >= 85 ? '완벽해요! 🏆' : res.score >= 60 ? '좋아요! 조금만 더 또박또박' : '다시 한 번 써 볼까요?';
      if (box) {
        box.innerHTML = '<b>' + res.score + '점</b> · ' + msg + ' <span class="hint">(' + (res.covered || 0) + '/' + (res.total || 0) + '획)</span>';
      }
      if (res.score >= 60) {
        S.hjWriteDone(id);
        U.toast('쓰기 연습 완료! ' + res.score + '점');
      }
    },
    hjReplayWrite: function () {
      var id = KP.activeChild(), c = KP.ui.hjWriteChar;
      var host = document.querySelector('.hj-guide');
      if (!host) return;
      host.innerHTML = HJW.svgAnimated(c, { width: 70 });
      HJW.animate(host, { slow: true });
      var box = document.getElementById('hjScoreBox');
      if (box) box.textContent = '정답 획순을 보여 줘요';
      S.hjWriteDone(id);
    },
    hjExamClear: function () { if (KP.hjExamTrace) KP.hjExamTrace.clear(); },
    hjExamGrade: function () {
      var q = KP.hjq, cur = q.questions[q.idx];
      if (!KP.hjExamTrace) return;
      var res = HJW.has(cur.c) ? KP.hjExamTrace.grade() : (function () {
        var cv = document.getElementById('hjExamCanvas');
        return HJW.maskGrade(cv, cur.c);
      })();
      var box = document.getElementById('hjScoreBox');
      if (box) box.innerHTML = '<b>' + res.score + '점</b> · ' + (res.score >= 55 ? '통과!' : '조금 더 또박또박');
      KP.hjWriteAnswer(res.score >= 55, res);
    },
    hjExamShow: function () { KP.hjWriteAnswer(false, { score: 0 }); },
    hjPick: function (d) { KP.hjAnswer(d.i); },
    hjNext: function () { KP.hjNext(); },
    hjExitQuiz: function () { KP.hjExitQuiz(); },
    hjRetryWrong: function () { KP.hjRetryWrong(); }
  };

  Object.keys(A).forEach(function (k) { KP.ACTIONS[k] = A[k]; });
  KP.hjActions = A;
  /* 한자 홈으로 바로 가기 */
  KP.goHj = function (tab) {
    KP.ui.view = 'hanja';
    KP.ui.hjTab = tab || 'home';
    KP.ui.hjChar = null;
    KP.hjq = null;
    KP.render();
  };
})(window);
