/* ============================================================
   부모(관리자) 화면
   ============================================================ */
(function (global) {
  'use strict';
  var S = global.Store, D = global.DATA, U = global.KP.ui;
  var esc = U.esc, pct = U.pct, won = U.won;
  var KP = global.KP;
  KP.views = KP.views || {};

  function kidCard(id) {
    var c = S.child(id), m = S.meta(id);
    var total = S.missions(id).length, done = S.doneCount(id);
    var pend = S.pending(id).length;
    return '<div class="kid-card">' +
      '<img src="' + m.avatar + '" alt="">' +
      '<div class="kc-i">' +
        '<div class="kn">' + m.label + ' ' + m.name + ' <span class="lv">LV.' + c.level + '</span><span class="sp"></span>' + (pend ? '<span class="status-tag wait">승인 ' + pend + '</span>' : '') + '</div>' +
        '<div class="ks">오늘 미션 ' + done + ' / ' + total + ' · 게임 ' + S.gameToday(id) + '분 사용</div>' +
        '<div class="bar gold"><i style="width:' + pct(done, total) + '%"></i></div>' +
        '<div class="kp">🪙 ' + won(c.p) + ' P · 💎 ' + won(c.d || 0) + ' D · ' + S.gameLeft(id) + '분 남음</div>' +
      '</div>' +
    '</div>';
  }

  /* ---------------- 부모 대시보드 ---------------- */
  KP.views.pdash = function () {
    var pending = S.pending();
    var week = { p: 0, xp: 0, game: 0, missions: 0 };
    ['jihun', 'daon'].forEach(function (id) {
      var wp = S.weekPoints(id);
      week.p += wp.p; week.xp += wp.xp;
      week.missions += S.weekStats(id).done;
      S.child(id).game.sessions.forEach(function (s) {
        var from = new Date(); from.setDate(from.getDate() - 6); from.setHours(0, 0, 0, 0);
        if (new Date(s.end || s.start || Date.now()) >= from) week.game += s.minutes;
      });
    });
    var alerts = S.parentAlerts().slice(0, 4);
    var autoToday = S.autoGrants(S.today());
    var autoUnread = S.autoUnread().length;
    var rej = S.state.notifications.filter(function (n) { return n.childId !== 'parent'; }).slice(0, 3);
    var studyToday = S.state.attempts.filter(function (a) { return a.day === S.today(); }).reduce(function (n, a) { return n + a.total; }, 0);

    return '' +
      '<div class="page-head"><div class="ph-t"><div class="eyebrow">부모 대시보드</div><div class="h1">' + U.greeting() + ', 나영님</div>' +
      '<div class="sub">두 아이의 오늘 미션과 포인트를 한눈에 확인하세요.</div></div>' +
      '<div class="ph-a"><span class="chip">' + U.dayLabel(S.today()) + '</span>' +
      '<button class="btn sm" data-act="pgo" data-view="pnotif">🔔 알림' + (autoUnread ? ' <b class="nbadge">' + autoUnread + '</b>' : '') + '</button>' +
      '<button class="btn sm" data-act="pgo" data-view="papprove">' + (pending.length ? '승인 ' + pending.length + '건 확인' : '승인 대기 없음') + '</button></div></div>' +
      '<div class="kid-cards">' + kidCard('jihun') + kidCard('daon') + '</div>' +
      (autoToday.length ? '<div class="card pad" style="margin-top:14px;background:linear-gradient(180deg,#fffbe9,#fff);border-color:#f0d179">' +
        '<div style="display:flex;align-items:center;gap:8px"><span style="font-size:18px">⚡</span><b style="font-size:13.5px;color:#a8770c">오늘 자동 지급 ' + autoToday.length + '건</b>' +
        '<span class="sp"></span><button class="btn sm gold" data-act="pgo" data-view="pnotif">알림 보기</button></div>' +
        autoToday.slice(0, 3).map(function (r) {
          var mm = S.meta(r.childId);
          return '<div style="display:flex;gap:8px;align-items:flex-start;padding:6px 0;border-bottom:1px dashed #eee8fa">' +
            '<span>' + (r.type === 'shop' ? '🎁' : r.type === 'mission' ? '✅' : '📚') + '</span>' +
            '<div style="flex:1;min-width:0">' +
              '<b style="font-size:12.5px">' + esc((mm && mm.name) || r.childId) + ' · ' + esc(r.type === 'shop' ? r.title : r.type === 'mission' ? r.title : (r.subjectName || '') + ' 「' + (r.unitName || '') + '」') + '</b>' +
              '<div class="hint" style="font-size:11px;margin-top:2px">' +
                (r.type === 'study' ? (r.stage || 1) + '단계 ' + esc(r.stageName || '') + ' · ' + (r.accuracy || 0) + '% · ' : '') +
                '<span class="tag-soft">승인 필요 없음</span></div>' +
            '</div>' +
            '<span class="plus" style="white-space:nowrap">' + (r.type === 'shop'
              ? '-' + (r.currency === 'd' ? r.cost + 'D' : won(r.cost) + 'P')
              : '+' + won(r.p) + 'P' + (r.xp ? ' +' + r.xp + 'XP' : '') + (r.d ? ' +' + r.d + 'D' : '')) + '</span></div>';
        }).join('') +
      '</div>' : '') +
      (pending.length ? '<div class="card pad" style="margin-top:14px;background:linear-gradient(180deg,#fff8ea,#fff);border-color:#f2e2bc">' +
        '<div style="display:flex;align-items:center;gap:8px"><span style="font-size:18px">🔔</span><b style="font-size:13.5px;color:#a8770c">승인 대기 ' + pending.length + '건</b>' +
        '<span class="sp"></span><button class="btn sm gold" data-act="pgo" data-view="papprove">바로 확인</button></div>' +
        '<div class="hint" style="margin-top:6px">' + pending.slice(0, 3).map(function (r) { return esc(S.meta(r.childId).label) + ' · ' + esc(r.title); }).join(' · ') + '</div>' +
      '</div>' : '') +
      '<div class="grid cols-4" style="margin-top:14px">' +
        '<div class="stat"><b>' + studyToday + '문제</b><span>오늘 푼 학습 문제</span></div>' +
        '<div class="stat gold"><b>+' + won(week.p) + 'P</b><span>이번 주 획득 포인트</span></div>' +
        '<div class="stat mint"><b>' + week.missions + '개</b><span>이번 주 완료 미션</span></div>' +
        '<div class="stat pink"><b>' + week.game + '분</b><span>이번 주 게임시간</span></div>' +
      '</div>' +
      '<div class="split" style="margin-top:16px">' +
        '<div class="card pad-lg">' +
          '<div class="card-h" style="padding:0 0 8px"><h3>자녀별 이번 주</h3></div>' +
          ['jihun', 'daon'].map(function (id) {
            var wp = S.weekPoints(id), m = S.meta(id);
            return '<div style="display:flex;align-items:center;gap:10px;padding:8px 0;border-bottom:1px dashed #eee8fa">' +
              '<img src="' + m.avatar + '" alt="" style="height:34px">' +
              '<div style="flex:1"><b style="font-size:12.5px">' + m.label + ' ' + m.name + '</b>' +
              '<div class="bar gold" style="margin-top:4px"><i style="width:' + pct(wp.p, Math.max(1, week.p)) + '%"></i></div></div>' +
              '<b style="font-size:13px;color:#8a5c00">' + won(wp.p) + 'P</b></div>';
          }).join('') +
          '<div class="sec-title" style="margin:14px 0 6px">최근 알림</div>' +
          (alerts.length ? alerts.map(function (a) {
            if (a.kind === 'autoStudy') {
              return '<div style="display:flex;gap:8px;align-items:flex-start;padding:6px 0;border-bottom:1px dashed #eee8fa">' +
                '<span>⚡</span><div class="ld-t" style="flex:1;min-width:0;white-space:normal;line-height:1.35">' + esc(a.text) + '</div>' +
                '<span class="ld-d">' + U.hhmm(a.at) + '</span></div>';
            }
            return '<div class="ledger-row"><span>🎮</span><span class="ld-t">' + esc(a.text) + '</span><span class="ld-d">' + U.hhmm(a.at) + '</span></div>';
          }).join('') : '<div class="empty" style="padding:14px"><div class="em">🔔</div>게임 시작·종료 알림이 여기에 보여요</div>') +
        '</div>' +
        '<div class="card pad-lg">' +
          '<div class="card-h" style="padding:0 0 8px"><h3>아이 화면 미리보기</h3></div>' +
          ['jihun', 'daon'].map(function (id) {
            var c = S.child(id);
            return '<div style="display:flex;align-items:center;gap:8px;padding:7px 0">' +
              '<span class="lv">LV.' + c.level + '</span><span style="font-size:12px;font-weight:900">' + S.meta(id).label + ' ' + S.meta(id).name + '</span>' +
              '<span class="sp"></span><span class="pchip">' + won(c.p) + 'P</span><span class="xchip">' + c.xp + 'XP</span></div>';
          }).join('') +
          '<button class="btn ghost wide sm" style="margin-top:8px" data-act="parentToKid" data-id="jihun">첫째 화면 보기</button>' +
          '<button class="btn ghost wide sm" style="margin-top:6px" data-act="parentToKid" data-id="daon">둘째 화면 보기</button>' +
          '<div class="notice" style="margin-top:12px"><div>💡 미션·교환은 부모 승인 후 P·XP가 지급돼요</div><div>⚡ 학습지 정답률 80%는 승인 없이 P·XP가 바로 지급돼요</div><div>📱 폰에서도 같은 주소로 열면 데이터가 이어져요</div></div>' +
        '</div>' +
      '</div>';
  };

  /* ---------------- 승인 ---------------- */
  function reqRow(r, done) {
    var m = S.meta(r.childId);
    var kind = r.type === 'mission' ? '미션 완료' : r.type === 'study' ? '학습지 완료' : '상점 교환';
    var right = done ?
      '<span class="status-tag ' + (r.status === 'approved' ? 'done' : 'no') + '">' + (r.status === 'approved' ? '승인됨' : r.status === 'rejected' ? '거절됨' : '취소됨') + '</span>' :
      '<button class="btn green sm" data-act="approve" data-id="' + r.id + '">승인</button><button class="btn ghost sm" data-act="reject" data-id="' + r.id + '">거절</button>';
    return '<div class="req ' + (done ? 'done' : '') + '">' +
      '<div class="rl">' +
        '<div class="rt"><span class="who">' + m.label + ' ' + m.name + '</span><b>' + esc(r.title) + '</b><span class="when">' + U.hhmm(r.createdAt) + '</span></div>' +
        '<div class="rm"><span class="tag-soft">' + kind + '</span>' + esc(r.detail) +
          (r.type === 'shop' ? '<span class="pchip">-' + won(r.cost) + 'P</span>' : '<span class="pchip">+' + r.p + 'P</span><span class="xchip">+' + r.xp + 'XP</span>') +
        '</div>' +
        (r.reason ? '<div class="reject-reason">거절 사유: ' + esc(r.reason) + '</div>' : '') +
      '</div>' +
      '<div class="rr">' + right + '</div>' +
    '</div>';
  }

  KP.views.papprove = function () {
    var tab = KP.ui.approveTab || 'pending';
    var pending = S.pending();
    var history = S.state.requests.filter(function (r) { return r.status !== 'pending' && !r.auto; }).slice(0, 40);
    var list = tab === 'pending' ? pending : history;
    return '' +
      '<div class="page-head"><div class="ph-t"><div class="eyebrow">보상 승인</div><div class="h1">승인할 일 ' + pending.length + '건</div>' +
      '<div class="sub">미션 완료·학습지 보상·상점 구매가 모두 <b>자동 지급</b>이라 여기 쌓이는 요청이 없어요. 지급 내역은 알림에서 확인하세요.</div></div></div>' +
      '<div class="seg" style="margin-bottom:12px">' +
        '<button class="' + (tab === 'pending' ? 'on' : '') + '" data-act="approveTab" data-tab="pending">승인 대기 ' + pending.length + '</button>' +
        '<button class="' + (tab === 'history' ? 'on' : '') + '" data-act="approveTab" data-tab="history">처리 기록</button>' +
      '</div>' +
      (tab === 'pending' && pending.length ? '<div class="bulk"><b>한 번에 처리하기</b><span class="sp"></span><button class="btn sm green" data-act="approveAll">대기 ' + pending.length + '건 모두 승인</button></div>' : '') +
      '<div style="display:flex;flex-direction:column;gap:8px">' +
        (list.length ? list.map(function (r) { return reqRow(r, tab !== 'pending'); }).join('') :
          '<div class="card"><div class="empty"><div class="em">✅</div>' + (tab === 'pending'
            ? '승인 기다리는 요청이 없어요.<br>모든 보상은 자동 지급되고, 알림으로만 알려드려요.'
            : '아직 처리한 기록이 없어요.') + '</div></div>') +
      '</div>' +
      '<div class="hint" style="margin-top:12px">지급·구매 내역은 <button class="linkish" data-act="pgo" data-view="pnotif">알림</button>에서 시간순으로 볼 수 있어요.</div>';
  };

  /* ---------------- 알림 (학습지 자동 지급) ---------------- */
  KP.views.pnotif = function () {
    var autos = S.autoGrants().slice(0, 30);
    var unread = S.autoUnread().length;
    var others = S.parentAlerts().filter(function (n) { return n.kind !== 'autoStudy'; }).slice(0, 8);
    return '' +
      '<div class="page-head"><div class="ph-t"><div class="eyebrow">알림</div><div class="h1">자동 지급 알림</div>' +
      '<div class="sub">미션 완료·학습지 보상·상점 구매가 모두 자동 지급돼요. 승인할 것은 없고 여기서 확인만 하면 돼요.</div></div>' +
      '<div class="ph-a">' + (unread ? '<button class="btn sm gold" data-act="pmarkNotif">모두 확인 (' + unread + ')</button>' : '') +
      '<button class="btn sm ghost" data-act="pgo" data-view="papprove">' + (S.pending().length ? '승인 ' + S.pending().length + '건' : '승인 대기 없음') + '</button></div></div>' +
      (autos.length ? '<div style="display:flex;flex-direction:column;gap:8px">' + autos.map(function (r) {
        var mm = S.meta(r.childId) || {};
        var isShop = r.type === 'shop';
        var isMission = r.type === 'mission';
        var what = isShop ? esc(r.title) : isMission ? esc(r.title) : esc(r.subjectName) + ' 「' + esc(r.unitName) + '」';
        var detail = isShop ? esc(r.detail || '') : isMission ? esc(r.detail || '') :
          esc((r.stage || 1) + '단계 ' + (r.stageName || '') + ' · ' + r.total + '문제 중 ' + r.correct + '문제(' + r.accuracy + '%)');
        var chips = isShop
          ? '<span class="pchip">-' + (r.currency === 'd' ? r.cost + 'D' : won(r.cost) + 'P') + '</span>'
          : '<span class="pchip">+' + won(r.p) + 'P</span><span class="xchip">+' + r.xp + 'XP</span>' + (r.d ? '<span class="pchip dia">+' + r.d + 'D</span>' : '');
        return '<div class="req ' + (r.readAt ? 'done' : '') + '">' +
          '<div class="rl">' +
            '<div class="rt"><span class="who">' + esc((mm.label ? mm.label + ' ' : '') + (mm.name || r.childId)) + '</span>' +
              '<b>' + what + '</b>' +
              '<span class="when">' + U.hhmm(r.createdAt) + (r.day && r.day !== S.today() ? ' · ' + U.shortDay(r.day) : '') + '</span></div>' +
            '<div class="rm"><span class="tag-soft">' + (isShop ? '구매' : '자동 지급') + '</span>' + detail + chips +
              '<span class="tag-soft">승인 필요 없음</span></div>' +
          '</div>' +
          '<div class="rr">' + (r.readAt ? '<span class="status-tag done">확인함</span>' : '<span class="status-tag wait">새 알림</span>') + '</div>' +
        '</div>';
      }).join('') + '</div>' :
        '<div class="card"><div class="empty"><div class="em">⚡</div>아직 알림이 없어요.<br>아이가 미션을 끝내거나 학습지·상점에서 보상을 받으면 여기에 보여요.</div></div>') +
      (others.length ? '<div class="card pad-lg" style="margin-top:16px"><div class="card-h" style="padding:0 0 8px"><h3>게임·기타 알림</h3></div>' +
        others.map(function (a) {
          return '<div class="ledger-row"><span>🎮</span><span class="ld-t">' + esc(a.text) + '</span><span class="ld-d">' + U.hhmm(a.at) + '</span></div>';
        }).join('') + '</div>' : '') +
      '<div class="hint" style="margin-top:12px">모든 지급·구매는 아이의 포인트 원장에도 그대로 남아 있어요. 확인하면 <b>모두 확인</b>으로 읽음 처리돼요.</div>';
  };

  /* ---------------- 일정 관리 ---------------- */
  KP.views.pschedule = function () {
    var id = KP.ui.pchild || 'jihun';
    var dow = KP.ui.pdow === undefined || KP.ui.pdow === null ? U.todayDow() : KP.ui.pdow;
    var mode = KP.schedMode();
    var sem = mode === 'semester';
    var names = ['일', '월', '화', '수', '목', '금', '토'];
    var blocks = KP.schedDay(id, dow);
    var missions = S.missions(id);
    return '' +
      '<div class="page-head"><div class="ph-t"><div class="eyebrow">일정 관리</div><div class="h1">' + (sem ? '학기 중 시간표' : '방학 요일별 루틴') + '</div>' +
      '<div class="sub">' + (sem ? '학교 수업과 방과후·돌봄·학원 시간을 요일별로 고칠 수 있어요. 시간을 바꾸면 아이 화면에 바로 반영돼요.' : '방학 동안의 하루 루틴이에요. 블록을 추가하고 시간을 바꿔 주세요. 위아래로 순서도 바꿀 수 있어요.') + '</div></div></div>' +
      '<div class="seg" style="margin-bottom:10px">' +
        '<button class="' + (sem ? 'on' : '') + '" data-act="schedMode" data-mode="semester">🏫 학기 중 시간표</button>' +
        '<button class="' + (!sem ? 'on' : '') + '" data-act="schedMode" data-mode="vacation">🌴 방학 루틴</button>' +
      '</div>' +
      '<div class="seg" style="margin-bottom:10px">' + ['jihun', 'daon'].map(function (cid) {
        return '<button class="' + (cid === id ? 'on' : '') + '" data-act="pchild" data-id="' + cid + '">' + S.meta(cid).label + ' ' + S.meta(cid).name + '</button>';
      }).join('') + '</div>' +
      '<div class="daybar"><div class="daytab">' + names.map(function (n, i) {
        return '<button class="' + (i === dow ? 'on' : '') + (i === 0 ? ' sun' : '') + (i === 6 ? ' sat' : '') + '" data-act="pdow" data-dow="' + i + '">' + n + '</button>';
      }).join('') + '</div><span class="hint" style="margin-left:auto">' + names[dow] + '요일 · ' + blocks.length + '블록</span></div>' +
      '<div class="card"><div style="padding:10px 14px;border-bottom:1px solid var(--line);display:flex;align-items:center;gap:8px;flex-wrap:wrap">' +
        '<b style="font-size:12.5px">' + S.meta(id).label + ' ' + S.meta(id).name + ' · ' + names[dow] + '요일</b><span class="sp"></span>' +
        '<button class="btn xs ghost" data-act="copyDay">다른 요일로 복사</button></div>' +
        (blocks.length ? blocks.map(function (b, i) {
          return '<div class="tl-row" style="gap:6px;padding:9px 12px;flex-wrap:wrap">' +
            '<input class="input sm" type="time" value="' + esc(b.time || '') + '" data-change="blkTime" data-i="' + i + '" title="시작" aria-label="시작 시각" style="width:134px;flex:0 0 134px;padding:6px 6px;font-size:12.5px">' +
            '<span class="hint" style="flex:0 0 auto">~</span>' +
            '<input class="input sm" type="time" value="' + esc(b.end || '') + '" data-change="blkEnd" data-i="' + i + '" title="끝" aria-label="끝나는 시각" style="width:134px;flex:0 0 134px;padding:6px 6px;font-size:12.5px">' +
            '<input class="input sm" value="' + esc(b.title) + '" data-change="blkTitle" data-i="' + i + '" style="flex:1;min-width:110px" aria-label="일정 이름">' +
            (sem ? '<span class="ktag ' + esc(b.kind || 'school') + '">' + esc(U.kindLabel(b.kind || 'school') === String(b.title).replace(/\s/g, '') ? '' : (U.kindLabel(b.kind || 'school') || '수업')) + '</span>' :
            '<select class="select" data-change="blkMission" data-i="' + i + '" style="flex:0 0 112px;padding:6px 7px;font-size:12px">' +
              '<option value="">연결 없음</option>' + missions.map(function (m) { return '<option value="' + m.id + '"' + (b.missionId === m.id ? ' selected' : '') + '>' + esc(m.title) + '</option>'; }).join('') +
            '</select>') +
            '<div style="display:flex;gap:3px;flex:0 0 auto;margin-left:auto">' +
              '<button class="btn xs ghost" data-act="blkUp" data-i="' + i + '" title="위로">↑</button>' +
              '<button class="btn xs ghost" data-act="blkDown" data-i="' + i + '" title="아래로">↓</button>' +
              '<button class="btn xs ghost" data-act="blkDel" data-i="' + i + '" title="삭제">✕</button>' +
            '</div>' +
          '</div>';
        }).join('') : '<div class="empty"><div class="em">📅</div>' + (sem ? '이 요일에는 시간표가 없어요. 아래 버튼으로 추가하거나 기본 시간표를 불러와요.' : '블록이 없어요. 아래 버튼으로 추가해 보세요.') + '</div>') +
      '</div>' +
      '<div style="margin-top:12px;display:flex;gap:8px;flex-wrap:wrap">' +
        '<button class="addbtn" data-act="blkAdd">+ 블록 추가</button>' +
        '<button class="addbtn" data-act="blkSample">' + (sem ? '기본 시간표 불러오기' : '기본 루틴 불러오기') + '</button>' +
        '<span class="hint" style="align-self:center">' + (sem ? '끝 시간을 비워 두면 시작 시간만 보여요.' : '시간을 비워 두면 순서만 있는 블록이 돼요.') + '</span>' +
      '</div>' +
      (sem ?
        '<div class="card pad" style="margin-top:16px;background:#f7f3ff"><b style="font-size:13px">📌 학기 중 시간표</b>' +
        '<div class="hint" style="margin-top:5px;line-height:1.7">' + esc(S.meta('jihun').name) + ': 월·화·목·금 6교시(하교 14:20) · 수 5교시(점심 뒤 하교 12:40) · 화·목 영어 방과후 15:50~16:30 · 수 요리 방과후 15:00~16:20<br>' +
        esc(S.meta('daon').name) + ': 월·수 4교시 · 화·목·금 5교시 · 월 미술학원 14:00(귀가 15:10) · 목 미술학원 15:00(귀가 16:10) · 수 요리부 방과후 13:20~14:40 · 금 바둑 방과후 13:20~14:40 · 돌봄교실은 맞춤수업 뒤 마침</div></div>' :
        '<div class="card pad" style="margin-top:16px;background:#f7f3ff"><b style="font-size:13px">📌 정해 둔 방학 구조</b>' +
        '<div class="hint" style="margin-top:5px;line-height:1.7">매일 영단어·한자·책 읽기 · 월수금 수학 데이 · 화목 영어·국어 데이 · 토 오답노트 · 일 휴식<br>학기 중에는 위의 [학기 중 시간표]에서 학교·방과후 시간을 관리해요.</div></div>');
  };

  /* ---------------- 학습 관리 ---------------- */
  KP.views.plearn = function () {
    var id = KP.ui.pchild || 'jihun';
    var reward = S.state.settings.studyReward[id];
    var subs = S.subjects(id);
    var gem = S.state.settings.gemini || {};
    var gemOn = !!(gem.key && String(gem.key).trim());
    return '' +
      '<div class="page-head"><div class="ph-t"><div class="eyebrow">학습 관리</div><div class="h1">문제 은행 · 학습 설정</div>' +
      '<div class="sub">아이별 보상 포인트와 하루 학습량을 정하고, AI로 새 문제를 만들 수 있어요.</div></div></div>' +
      '<div class="seg" style="margin-bottom:12px">' + ['jihun', 'daon'].map(function (cid) {
        return '<button class="' + (cid === id ? 'on' : '') + '" data-act="pchild" data-id="' + cid + '">' + S.meta(cid).label + ' ' + S.meta(cid).name + '</button>';
      }).join('') + '</div>' +
      '<div class="set-grid">' +
        '<div class="card pad-lg"><div class="card-h" style="padding:0 0 6px"><h3>하루 학습량 · 보상</h3></div>' +
          '<div class="set-row"><label>영단어 하루 개수</label><span class="tinput" style="width:110px"><input type="number" min="1" max="20" value="' + S.state.settings.vocabPerDay[id] + '" data-change="setNum" data-key="vocabPerDay"><em>개</em></span></div>' +
          '<div class="set-row"><label>한자 하루 개수</label><span class="tinput" style="width:110px"><input type="number" min="1" max="10" value="' + S.state.settings.hanjaPerDay[id] + '" data-change="setNum" data-key="hanjaPerDay"><em>자</em></span></div>' +
          '<div class="set-row"><label>학습지 한 세트 문제 수</label><span class="tinput" style="width:110px"><input type="number" min="1" max="20" value="' + S.state.settings.worksheetPerDay[id] + '" data-change="setNum" data-key="worksheetPerDay"><em>문제</em></span></div>' +
          '<div class="set-row"><label>학습지 1세트 포인트</label><span class="tinput" style="width:110px"><input type="number" min="0" step="10" value="' + reward.p + '" data-change="studyReward" data-key="p"><em>P</em></span></div>' +
          '<div class="set-row"><label>학습지 1세트 경험치</label><span class="tinput" style="width:110px"><input type="number" min="0" step="5" value="' + reward.xp + '" data-change="studyReward" data-key="xp"><em>XP</em></span></div>' +
          '<div class="hint" style="margin-top:8px">바꾸면 아이 화면에 바로 적용돼요. 학습지 정답률 80%를 넘으면 이 포인트·경험치가 <b>부모 승인 없이 바로</b> 지급돼요. 미션은 <button class="linkish" data-act="pgo" data-view="pmission">미션 관리</button>에서 추가·수정해요.</div>' +
        '</div>' +
        '<div class="card pad-lg"><div class="card-h" style="padding:0 0 6px"><h3>AI 새 문제 만들기</h3><span class="sp"></span>' +
          (gemOn ? '<span class="chip" style="background:#e8f8ee;border-color:#c6ecd6;color:#1a8f4c">연결됨</span>' : '<span class="chip" style="background:#f4f4f6;border-color:#e3e3e8;color:#8b8b96">미설정</span>') +
        '</div>' +
        (gemOn ?
          '<div style="display:grid;grid-template-columns:1fr 1fr;gap:8px">' +
            '<div class="field"><label>과목</label><select class="select" id="aiSubject">' + subs.map(function (s) { return '<option value="' + s.id + '">' + esc(s.name) + '</option>'; }).join('') + '</select></div>' +
            '<div class="field"><label>단원 이름</label><input class="input sm" id="aiUnit" placeholder="예: 분수의 나눗셈"></div>' +
          '</div>' +
          '<div style="display:grid;grid-template-columns:1fr 1fr;gap:8px">' +
            '<div class="field"><label>문제 수</label><input class="input sm" type="number" id="aiCount" value="5" min="1" max="10"></div>' +
            '<div class="field"><label>난이도</label><select class="select" id="aiLevel"><option>기본</option><option>심화</option><option>쉬움</option></select></div>' +
          '</div>' +
          '<div style="display:flex;gap:6px;margin-top:10px"><button class="btn sm gold" data-act="aiGenerate">AI 문제 생성</button></div>' +
          '<div class="hint" style="margin-top:6px">Gemini 키는 <button class="linkish" data-act="go" data-view="psettings">설정</button>에서 바꿀 수 있어요. 만든 문제는 아래 문제 은행에 추가됩니다.</div>' +
          '<div id="aiStatus" class="hint" style="margin-top:4px"></div>' :
          '<div class="empty" style="padding:20px 10px"><div class="em">🔑</div>설정에서 Gemini API 키를 먼저 입력해 주세요</div>' +
          '<div style="display:flex;justify-content:center"><button class="btn sm" data-act="go" data-view="psettings">설정으로 이동</button></div>' +
          '<div class="hint" style="margin-top:8px;text-align:center">키를 저장하면 여기서 과목·단원·난이도를 골라 문제를 만들 수 있어요.</div>') +
        '</div>' +
      '</div>' +
      '<div class="sec-title">문제 은행 <span class="hint">' + S.meta(id).name + ' · 과목별 단원</span></div>' +
      '<div class="grid cols-2">' + subs.map(function (s) {
        var units = S.units(id, s.id);
        return '<div class="card pad"><div class="card-h" style="padding:0 0 6px"><h3>' + esc(s.icon) + ' ' + esc(s.name) + '</h3><span class="sp"></span><span class="hint">' + units.reduce(function (n, u) { return n + u.questions.length; }, 0) + '문제</span></div>' +
          units.map(function (u) {
            var pr = S.progressOf(id, u.id);
            var genN = (KP.gen && KP.gen.has(u.id)) ? KP.gen.list(u.id).length : 0;
            return '<div style="display:flex;align-items:center;gap:6px;padding:6px 0;border-bottom:1px dashed #eee8fa;font-size:12px;font-weight:800">' +
              '<span style="flex:1;min-width:0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">' + esc(u.name) + (u.custom ? ' <span class="tag-soft">AI</span>' : '') + '</span>' +
              '<span class="stage-tag" title="현재 난이도 · 80% 달성 횟수">' + pr.stage + '단계 · ' + esc(D.stageName(pr.stage)) + ' · 80% ' + pr.highRuns + '회</span>' +
              '<span class="hint">' + u.questions.length + '문제' + (genN ? ' (+변형 ' + genN + '틀)' : '') + '</span>' +
              (u.custom ? '<button class="linkish" data-act="delUnit" data-subject="' + s.id + '" data-unit="' + u.id + '">삭제</button>' : '') +
            '</div>';
          }).join('') +
        '</div>';
      }).join('') + '</div>';
  };

  KP.saveGemini = function () {
    var cur = S.state.settings.gemini || {};
    var keyEl = document.getElementById('gemKey');
    var modelEl = document.getElementById('gemModel');
    var key = (keyEl ? keyEl.value : cur.key) || '';
    var model = (modelEl ? modelEl.value : cur.model) || 'gemini-3.5-flash-lite';
    S.state.settings.gemini = { key: String(key).trim(), model: String(model).trim() || 'gemini-3.5-flash-lite' };
    S.save();
    U.toast(S.state.settings.gemini.key ? 'Gemini API 키를 저장했어요 · 연결됨' : '키를 비웠어요 · AI 문제 생성 꺼짐');
    KP.render();
  };

  KP.generateAI = function () {
    var id = KP.ui.pchild || 'jihun';
    var key = S.state.settings.gemini.key;
    var model = S.state.settings.gemini.model || 'gemini-3.5-flash-lite';
    var status = document.getElementById('aiStatus');
    var subj = (document.getElementById('aiSubject') || {}).value;
    var unit = ((document.getElementById('aiUnit') || {}).value || '').trim();
    var count = Math.min(10, Math.max(1, Number((document.getElementById('aiCount') || {}).value) || 5));
    var level = (document.getElementById('aiLevel') || {}).value || '기본';
    if (!key) { if (status) status.textContent = '설정에서 Gemini API 키를 먼저 입력해 주세요.'; return; }
    if (!unit) { if (status) status.textContent = '단원 이름을 적어 주세요.'; return; }
    var subjName = (D.BANK[id][subj] || {}).name || subj;
    if (status) status.textContent = 'AI가 문제를 만드는 중이에요…';
    var prompt = '초등학교 ' + (id === 'jihun' ? '6학년' : '1학년') + ' 학생이 푸는 ' + subjName + ' 문제를 ' + count + '개 만들어 주세요. 단원: ' + unit + '. 난이도: ' + level + '. ' +
      '반드시 아래 JSON 배열 형식만 출력하세요. 설명이나 코드블록 없이 JSON만. 각 항목은 {"q":"문제","options":["보기1","보기2","보기3","보기4"],"answer":0,"explain":"초등학생이 이해할 쉬운 해설"} 이고 answer는 정답 보기의 0부터 시작하는 번호입니다. 보기는 4개 또는 5개, 정답은 하나입니다.';
    fetch('https://generativelanguage.googleapis.com/v1beta/models/' + encodeURIComponent(model) + ':generateContent?key=' + encodeURIComponent(key), {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ contents: [{ parts: [{ text: prompt }] }], generationConfig: { temperature: 0.7 } })
    }).then(function (r) { return r.json().then(function (j) { return { ok: r.ok, j: j }; }); })
      .then(function (res) {
        if (!res.ok) {
          var msg = (res.j && res.j.error && res.j.error.message) || 'AI 호출에 실패했어요';
          if (status) status.textContent = '오류: ' + msg;
          return;
        }
        var text = res.j.candidates && res.j.candidates[0] && res.j.candidates[0].content && res.j.candidates[0].content.parts.map(function (p) { return p.text; }).join('');
        var m = (text || '').match(/\[[\s\S]*\]/);
        if (!m) { if (status) status.textContent = 'AI 응답에서 문제를 읽지 못했어요. 다시 시도해 주세요.'; return; }
        var arr;
        try { arr = JSON.parse(m[0]); } catch (e) { if (status) status.textContent = 'AI 응답 형식이 올바르지 않아요. 다시 시도해 주세요.'; return; }
        var qs = arr.filter(function (q) { return q && q.q && Array.isArray(q.options) && q.options.length >= 3; }).map(function (q) {
          return { q: String(q.q), options: q.options.map(String), answer: Math.max(0, Math.min(q.options.length - 1, Number(q.answer) || 0)), explain: String(q.explain || '') };
        });
        if (!qs.length) { if (status) status.textContent = '만들어진 문제가 없어요. 다시 시도해 주세요.'; return; }
        var store = S.state.customQuestions[id] = S.state.customQuestions[id] || {};
        store[subj] = store[subj] || {};
        var uidKey = 'ai_' + Date.now().toString(36);
        store[subj][uidKey] = { name: unit, questions: qs };
        S.save();
        if (status) status.textContent = '문제 ' + qs.length + '개를 추가했어요! 학습지에서 바로 풀 수 있어요.';
        U.toast('AI 문제 ' + qs.length + '개를 추가했어요');
        KP.render();
      })
      .catch(function () { if (status) status.textContent = '인터넷 연결 또는 API 키를 확인해 주세요.'; });
  };

  /* ---------------- 데일리 미션 관리 ---------------- */
  KP.views.pmission = function () {
    var id = KP.ui.pchild || 'jihun';
    var m = S.meta(id);
    var list = S.allMissions(id).filter(function (x) { return !x.auto; });
    var live = S.missions(id);
    var maxP = live.reduce(function (a, x) { return a + (Number(x.p) || 0); }, 0);
    var maxXp = live.reduce(function (a, x) { return a + (Number(x.xp) || 0); }, 0);
    var done = S.doneCount(id), total = live.length;

    var rows = list.map(function (x) {
      return '<div class="ms-row' + (x.off ? ' off' : '') + '">' +
        '<div class="ms-ic">' + esc(x.icon || '⭐') + '</div>' +
        '<div class="ms-main">' +
          '<input class="input sm ms-title" value="' + esc(x.title) + '" maxlength="20" data-change="missionField" data-id="' + esc(x.id) + '" data-field="title" aria-label="미션 이름">' +
          '<input class="input sm ms-goal" value="' + esc(x.target || '') + '" maxlength="24" data-change="missionField" data-id="' + esc(x.id) + '" data-field="target" aria-label="목표 설명">' +
        '</div>' +
        '<div class="ms-num"><input type="number" min="0" step="5" value="' + (Number(x.p) || 0) + '" data-change="missionField" data-id="' + esc(x.id) + '" data-field="p" aria-label="보상 P"><em>P</em></div>' +
        '<div class="ms-num"><input type="number" min="0" step="5" value="' + (Number(x.xp) || 0) + '" data-change="missionField" data-id="' + esc(x.id) + '" data-field="xp" aria-label="보상 XP"><em>XP</em></div>' +
        '<div class="ms-act">' +
          '<button class="btn xs ghost" data-act="missionToggle" data-id="' + esc(x.id) + '">' + (x.off ? '보이기' : '숨기기') + '</button>' +
          '<button class="btn xs ghost" data-act="missionEdit" data-id="' + esc(x.id) + '">수정</button>' +
          '<button class="linkish ms-del" data-act="missionDelete" data-id="' + esc(x.id) + '">삭제</button>' +
        '</div>' +
      '</div>';
    }).join('');

    return '<div class="page-head"><div class="ph-t"><div class="eyebrow">데일리 미션</div><div class="h1">미션 · 하루 학습량 정하기</div>' +
      '<div class="sub">아이별로 미션을 추가·수정·삭제하고, 하루 진행 양을 숫자로 정해요. 바꾸면 아이 화면에 바로 반영돼요.</div></div>' +
      '<div class="ph-a"><button class="btn" data-act="missionAdd">＋ 미션 추가</button></div></div>' +
      '<div class="seg" style="margin-bottom:12px">' + ['jihun', 'daon'].map(function (cid) {
        return '<button class="' + (cid === id ? 'on' : '') + '" data-act="pchild" data-id="' + cid + '">' + S.meta(cid).label + ' ' + S.meta(cid).name + '</button>';
      }).join('') + '</div>' +
      '<div class="grid cols-4">' +
        '<div class="stat"><b>' + done + ' / ' + total + '</b><span>오늘 완료한 미션</span></div>' +
        '<div class="stat gold"><b>' + won(maxP) + ' P</b><span>하루 최대 포인트</span></div>' +
        '<div class="stat mint"><b>' + maxXp + ' XP</b><span>하루 최대 경험치</span></div>' +
        '<div class="stat pink"><b>' + list.filter(function (x) { return x.off; }).length + '개</b><span>잠시 꿔둔 미션</span></div>' +
      '</div>' +
      '<div class="split" style="margin-top:16px">' +
        '<div class="card pad-lg">' +
          '<div class="card-h" style="padding:0 0 8px"><h3>' + esc(m.label + ' ' + m.name) + ' 데일리 미션</h3><span class="sp"></span><span class="hint">이름·목표·보상을 고쳐요</span></div>' +
          (rows || '<div class="empty"><div class="em">🎯</div>미션이 없어요. 미션 추가를 눌러 주세요.</div>') +
          '<button class="btn ghost wide" style="margin-top:10px" data-act="missionAdd">＋ 미션 추가</button>' +
          '<div class="hint" style="margin-top:8px">숨긴 미션은 아이 화면에서만 빠지고 기록은 남아요. 삭제하면 오늘 완료 상태도 지워져요.</div>' +
        '</div>' +
        '<div class="card pad-lg">' +
          '<div class="card-h" style="padding:0 0 8px"><h3>하루 학습 진행량</h3><span class="sp"></span><span class="hint">숫자로 직접 수정</span></div>' +
          '<div class="set-row"><label>영단어 하루 개수</label><span class="tinput" style="width:110px"><input type="number" min="1" max="30" value="' + S.state.settings.vocabPerDay[id] + '" data-change="setNum" data-key="vocabPerDay"><em>개</em></span></div>' +
          '<div class="set-row"><label>한자 하루 개수</label><span class="tinput" style="width:110px"><input type="number" min="1" max="10" value="' + S.state.settings.hanjaPerDay[id] + '" data-change="setNum" data-key="hanjaPerDay"><em>자</em></span></div>' +
          '<div class="set-row"><label>학습지 한 세트 문제 수</label><span class="tinput" style="width:110px"><input type="number" min="1" max="20" value="' + S.state.settings.worksheetPerDay[id] + '" data-change="setNum" data-key="worksheetPerDay"><em>문제</em></span></div>' +
          '<div class="notice" style="margin-top:10px"><div>✅ 영단어 · 한자 · 학습지는 바꾸면 <b>오늘 화면에도 바로</b> 적용돼요</div><div>한자는 한자 탐험 오늘의 한자, 학습지는 학습 놀이터 문제 수에 쓰여요</div></div>' +
          '<div class="hint" style="margin-top:8px">지금 오늘의 영단어 ' + S.vocabToday(id).words.length + '개 · 오늘의 한자 ' + S.hjDay(id).chars.length + '자 · 학습지 ' + (S.state.settings.worksheetPerDay[id] || 5) + '문제</div>' +
        '</div>' +
      '</div>';
  };

  /* ---------------- 한자 관리 ---------------- */
  KP.views.phanja = function () {
    var id = KP.ui.pchild || 'jihun';
    var h = S.hjState(id), c = S.hjCounts(id);
    var due = S.hjDueList(id);
    var m = S.meta(id);
    var lv = global.HJ.level(h.level);
    var today = S.hjDay(id), quests = S.hjQuests(id);
    var week = [];
    for (var i = 6; i >= 0; i--) {
      var dt = new Date(); dt.setDate(dt.getDate() - i);
      var day = dt.getFullYear() + '-' + ('0' + (dt.getMonth() + 1)).slice(-2) + '-' + ('0' + dt.getDate()).slice(-2);
      week.push({ day: day, r: h.reviews[day] });
    }
    return '<div class="page-head"><div class="ph-t"><div class="eyebrow">한자 관리</div><div class="h1">한자 탐험 · 급수와 진도</div>' +
      '<div class="sub">아이별 시작 급수·목표·하루 학습량을 정하고, 복습과 모의시험 결과를 확인해요.</div></div>' +
      '<div class="ph-a"><button class="btn sm" data-act="parentToKid" data-id="' + id + '">' + m.label + ' 한자 화면 열기</button></div></div>' +
      '<div class="seg" style="margin-bottom:12px">' + ['jihun', 'daon'].map(function (cid) {
        return '<button class="' + (cid === id ? 'on' : '') + '" data-act="pchild" data-id="' + cid + '">' + S.meta(cid).label + ' ' + S.meta(cid).name + '</button>';
      }).join('') + '</div>' +
      '<div class="grid cols-4">' +
        '<div class="stat"><b>' + c.total + ' / 500</b><span>도감에 모은 한자</span></div>' +
        '<div class="stat gold"><b>' + c.levelLearned + ' / ' + lv.neu + '</b><span>' + esc(h.level) + ' 진도</span></div>' +
        '<div class="stat mint"><b>' + due.length + '자</b><span>오늘 복습 대기</span></div>' +
        '<div class="stat pink"><b>' + quests.done + ' / ' + quests.total + '</b><span>오늘 퀘스트</span></div>' +
      '</div>' +
      '<div class="split" style="margin-top:16px">' +
        '<div class="card pad-lg">' +
          '<div class="card-h" style="padding:0 0 8px"><h3>급수 설정</h3><span class="sp"></span><span class="hint">상위 급수는 아래 급수 포함</span></div>' +
          '<div class="set-row"><label>시작(배우는) 급수</label><div style="display:flex;gap:5px;flex-wrap:wrap">' + global.HJ.levels.map(function (l) {
            return '<button class="btn xs ' + (l.k === h.level ? 'gold' : 'ghost') + '" data-act="phjLevel" data-lv="' + esc(l.k) + '">' + esc(l.k) + '</button>';
          }).join('') + '</div></div>' +
          '<div class="set-row"><label>목표 급수</label><div style="display:flex;gap:5px;flex-wrap:wrap">' + global.HJ.levels.filter(function (l) { return global.HJ.li(l.k) >= global.HJ.li(h.level); }).map(function (l) {
            return '<button class="btn xs ' + (l.k === h.goal ? 'gold' : 'ghost') + '" data-act="phjGoal" data-lv="' + esc(l.k) + '">' + esc(l.k) + '</button>';
          }).join('') + '</div></div>' +
          '<div class="set-row"><label>한자 하루 개수</label><span class="tinput" style="width:110px"><input type="number" min="1" max="10" value="' + S.state.settings.hanjaPerDay[id] + '" data-change="setNum" data-key="hanjaPerDay"><em>자</em></span></div>' +
          '<div class="hint" style="margin-top:8px">하루 개수는 학습 관리에서도 바꿀 수 있어요. ' + esc(h.level) + ' 남은 ' + Math.max(0, lv.neu - c.levelLearned) + '자 · 약 ' + Math.max(1, Math.ceil(Math.max(0, lv.neu - c.levelLearned) / S.hjRate(id))) + '일</div>' +
          (h.diag ? '<div class="notice" style="margin-top:10px"><div>🧭 마지막 진단: <b>' + esc(h.diag.level) + '</b>부터 (' + h.diag.score + ' / ' + h.diag.total + ')</div><div>' + U.shortDay(h.diag.at.slice(0, 10)) + ' · 아이 화면 급수 탭에서 다시 진단할 수 있어요</div></div>' : '') +
        '</div>' +
        '<div class="card pad-lg">' +
          '<div class="card-h" style="padding:0 0 8px"><h3>이번 주 복습</h3><span class="sp"></span><span class="hint">막대 = 정답률</span></div>' +
          '<div class="hj-week big">' + week.map(function (w) {
            var p = w.r && w.r.total ? Math.round(w.r.correct / w.r.total * 100) : 0;
            return '<div class="hj-wcol' + (w.r ? '' : ' off') + '"><i style="height:' + Math.max(4, p) + '%"></i><b>' + (w.r ? p + '%' : '·') + '</b><span>' + U.shortDay(w.day) + '</span></div>';
          }).join('') + '</div>' +
          '<div class="sec-title" style="margin:14px 0 8px">모의시험 기록</div>' +
          (h.exams.length ? h.exams.slice(0, 5).map(function (x, i) {
            var p = x.total ? Math.round(x.correct / x.total * 100) : 0;
            return '<div class="rec-row"><span class="rr-t">' + esc(x.lv) + ' · ' + (x.full ? '실전' : '미니') + ' · ' + U.shortDay(x.day) + '</span><b>' + p + '%</b><em>' + (p >= 70 ? '합격선' : '조금 더') + '</em></div>';
          }).join('') : '<div class="empty" style="padding:14px"><div class="em">📝</div>아직 본 모의시험이 없어요</div>') +
          '<div class="hint" style="margin-top:8px">오늘 퀘스트 ' + quests.done + '/' + quests.total + ' · ' + (quests.all ? '부모님 승인만 남았어요' : '아이 화면에서 이어서 해요') + '</div>' +
        '</div>' +
      '</div>' +
      '<div class="sec-title">급수별 모은 한자</div>' +
      '<div class="card pad"><div class="hj-dexsum">' + global.HJ.levels.map(function (l) {
        return '<div><b>' + esc(l.k) + '</b><span>' + (c.by[l.k] || 0) + ' / ' + l.neu + '</span></div>';
      }).join('') + '</div>' +
      '<div class="hint" style="margin-top:8px">한자 데이터는 한국어문회 8급~5급 배정한자 500자이고, 복습은 배운 날 +1·3·7·14일 간격으로 아이 화면에 나와요.</div></div>';
  };

  /* ---------------- 교재 관리 ---------------- */
  KP.views.pbooks = function () {
    var id = KP.ui.pchild || 'jihun';
    var books = S.books(id);
    return '' +
      '<div class="page-head"><div class="ph-t"><div class="eyebrow">교재 관리</div><div class="h1">교재 진도 입력</div>' +
      '<div class="sub">교재를 직접 추가·삭제하고 진도를 업데이트하면 아이 화면 내 교재에 바로 보여요.</div></div>' +
      '<div class="ph-a"><button class="btn" data-act="bookAdd">＋ 교재 추가</button></div></div>' +
      '<div class="seg" style="margin-bottom:12px">' + ['jihun', 'daon'].map(function (cid) {
        return '<button class="' + (cid === id ? 'on' : '') + '" data-act="pchild" data-id="' + cid + '">' + S.meta(cid).label + ' ' + S.meta(cid).name + '</button>';
      }).join('') + '</div>' +
      (books.length ? '<div style="display:flex;flex-direction:column;gap:10px">' + books.map(function (b, i) {
        return '<div class="card pad"><div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap">' +
          '<div style="flex:1;min-width:170px"><b style="font-size:13.5px">' + esc(b.title) + '</b><div class="hint" style="margin-top:2px">' + esc(b.subject) + '</div></div>' +
          '<label class="hint">단원</label><input class="input sm" style="flex:1.4;min-width:180px" value="' + esc(b.unit) + '" data-change="bookField" data-i="' + i + '" data-field="unit">' +
          '<span class="tinput" style="width:100px"><input type="number" min="0" value="' + b.cur + '" data-change="bookField" data-i="' + i + '" data-field="cur"><em>' + b.unitLabel + '</em></span>' +
          '<span class="hint">/</span>' +
          '<span class="tinput" style="width:100px"><input type="number" min="1" value="' + b.total + '" data-change="bookField" data-i="' + i + '" data-field="total"><em>' + b.unitLabel + '</em></span>' +
          '<span class="pchip">' + pct(b.cur, b.total) + '%</span>' +
          '<button class="linkish" data-act="bookDelete" data-i="' + i + '" data-title="' + esc(b.title) + '">삭제</button>' +
        '</div><div class="bar" style="margin-top:9px"><i style="width:' + pct(b.cur, b.total) + '%"></i></div></div>';
      }).join('') + '</div>' : '<div class="card pad-lg"><div class="empty"><div class="em">📗</div>등록된 교재가 없어요.<br>교재 추가를 눌러 빨간펜·도요새 같은 교재를 넣어 주세요.</div>' +
        '<div style="display:flex;justify-content:center"><button class="btn" data-act="bookAdd">＋ 교재 추가</button></div></div>') +
      '<div class="hint" style="margin-top:10px">숫자를 바꾸면 바로 저장돼요. 오늘 학습한 쪽수만큼 올려 주세요. 교재를 삭제해도 포인트·학습 기록은 그대로예요.</div>';
  };

  /* ---------------- 상점·가격 ---------------- */
  KP.views.pshop = function () {
    var id = KP.ui.pchild || 'jihun';
    var shop = S.state.shop;
    var games = shop.filter(function (i) { return i.kind === 'game'; });
    var items = shop.filter(function (i) { return i.kind === 'item'; });
    var missions = S.missions(id);
    return '' +
      '<div class="page-head"><div class="ph-t"><div class="eyebrow">상점·가격 관리</div><div class="h1">포인트 · 가격 직접 조정</div>' +
      '<div class="sub">게임시간·아이템 가격과 미션별 지급 포인트를 숫자로 바꿔요. 💎 다이아 아이템은 D 로 가격이 표시되고, 판매를 끄면 아이 상점에서 잠겨요.</div></div></div>' +
      '<div class="split" style="align-items:start">' +
        '<div class="card pad-lg"><div class="card-h" style="padding:0 0 8px"><h3>게임시간 가격</h3><span class="sp"></span><span class="hint">1회 교환 기준</span></div>' +
          '<div class="grid cols-3" style="gap:9px">' + games.map(function (g, i) {
            return '<div style="background:#f8f5ff;border:1.5px solid #e2d8fa;border-radius:11px;padding:9px">' +
              '<div class="hint">' + esc(g.name) + '</div>' +
              '<span class="tinput" style="margin-top:5px"><input type="number" min="0" step="50" value="' + g.price + '" data-change="shopPrice" data-id="' + g.id + '"><em>P</em></span></div>';
          }).join('') + '</div>' +
          '<div class="card-h" style="padding:14px 0 8px"><h3>미션별 기본 포인트</h3><span class="sp"></span><button class="linkish" data-act="pchild" data-id="' + (id === 'jihun' ? 'daon' : 'jihun') + '">' + S.meta(id === 'jihun' ? 'daon' : 'jihun').name + ' 보기</button></div>' +
          '<div class="ptable mission-t">' +
            '<div class="phead"><span>미션</span><span>포인트</span><span>경험치</span><span>하루</span></div>' +
            missions.map(function (m, i) {
              return '<div class="prow"><span>' + esc(m.icon) + ' ' + esc(m.title) + '</span>' +
                '<span class="tinput"><input type="number" min="0" step="5" value="' + m.p + '" data-change="missionP" data-i="' + i + '"><em>P</em></span>' +
                '<span class="tinput"><input type="number" min="0" step="5" value="' + m.xp + '" data-change="missionXp" data-i="' + i + '"><em>XP</em></span>' +
                '<span class="hint">' + esc(m.target) + '</span></div>';
            }).join('') +
          '</div>' +
          '<div class="hint" style="margin-top:8px">모든 미션을 끝내면 보너스 +' + S.state.settings.bonus.p + 'P · 게임 +' + S.state.settings.bonus.game + '분</div>' +
        '</div>' +
        '<div class="card pad-lg"><div class="card-h" style="padding:0 0 8px"><h3>아이템 가격 · 판매</h3></div>' +
          '<div style="display:flex;flex-direction:column;gap:7px">' + items.map(function (it) {
            return '<div style="display:flex;align-items:center;gap:8px;background:#fff;border:1.5px solid #eee8fa;border-radius:10px;padding:7px 9px">' +
              '<div class="th" style="width:34px;height:32px;border-radius:8px;display:flex;align-items:center;justify-content:center;background:#f6f3ff;flex:0 0 34px"><img src="' + esc(it.icon) + '" style="height:24px" alt=""></div>' +
              '<b style="flex:1;font-size:12px;font-weight:900;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">' +
                (it.currency === 'd' ? '💎 ' : '') + esc(it.name) + '</b>' +
              '<span class="tinput" style="width:86px"><input type="number" min="0" step="' + (it.currency === 'd' ? '1' : '50') + '" value="' + it.price + '" data-change="shopPrice" data-id="' + it.id + '"><em>' + (it.currency === 'd' ? 'D' : 'P') + '</em></span>' +
              '<button class="switch ' + (it.sell === false ? '' : 'on') + '" data-act="toggleSell" data-id="' + it.id + '" aria-label="판매"><i></i></button>' +
            '</div>';
          }).join('') + '</div>' +
          '<button class="addbtn" style="margin-top:10px;width:100%;justify-content:center" data-act="addItem">+ 새 아이템 추가</button>' +
          '<div class="hint" style="margin-top:6px">가격을 바꾸면 다음 교환부터 적용돼요. 이미 요청된 교환은 요청 당시 가격으로 처리됩니다.</div>' +
        '</div>' +
      '</div>';
  };

  KP.addItem = function () {
    U.modal({
      title: '새 아이템 추가',
      body: '<div class="field"><label>아이템 이름</label><input class="input" id="niName" placeholder="예: 황금 삽"></div>' +
        '<div style="display:grid;grid-template-columns:1fr 1fr;gap:8px">' +
          '<div class="field"><label>종류</label><select class="select" id="niCat"><option value="weapon">무기·도구</option><option value="armor">갑옷·날개</option><option value="hat">모자·펫</option></select></div>' +
          '<div class="field"><label>부위</label><select class="select" id="niSlot"><option value="weapon">무기</option><option value="armor">갑옷</option><option value="cape">망토·날개</option><option value="hat">모자</option><option value="pet">펫</option><option value="outfit">옷 색</option><option value="title">칭호</option><option value="frame">테두리</option></select></div>' +
        '</div>' +
        '<div style="display:grid;grid-template-columns:1fr 1fr;gap:8px">' +
          '<div class="field"><label>화폐</label><select class="select" id="niCur"><option value="p">🪙 코인(P)</option><option value="d">💎 다이아(D)</option></select></div>' +
          '<div class="field"><label>가격</label><input class="input" id="niPrice" type="number" value="1000" min="0" step="100"></div>' +
        '</div>' +
        '<div class="field"><label>아이콘</label><select class="select" id="niIcon">' +
          '<option value="sprites/sword.svg">다이아 검</option><option value="sprites/pickaxe.svg">곡괭이</option><option value="sprites/bow.svg">활</option>' +
          '<option value="sprites/staff.svg">지팡이</option><option value="sprites/armor.svg">갑옷</option><option value="sprites/netherite.svg">네더라이트 갑옷</option>' +
          '<option value="sprites/wings.svg">날개</option><option value="sprites/cape.svg">빨강 망토</option><option value="sprites/cape_purple.svg">보라 망토</option>' +
          '<option value="sprites/crown.svg">왕관</option><option value="sprites/bunny.svg">토끼귀</option><option value="sprites/goggles.svg">고글</option><option value="sprites/wolf.svg">늑대 펫</option>' +
        '</select></div>' +
        '<div class="field"><label>설명</label><input class="input" id="niDesc" placeholder="짧은 설명"></div>',
      footer: '<button class="btn ghost" data-act="closeModal">취소</button><button class="btn" data-act="saveItem">추가하기</button>'
    });
  };

  KP.saveItem = function () {
    var name = ((document.getElementById('niName') || {}).value || '').trim();
    var price = Number((document.getElementById('niPrice') || {}).value) || 0;
    if (!name) { U.toast('아이템 이름을 적어 주세요'); return; }
    var cat = (document.getElementById('niCat') || {}).value;
    var slot = (document.getElementById('niSlot') || {}).value;
    var icon = (document.getElementById('niIcon') || {}).value;
    var desc = ((document.getElementById('niDesc') || {}).value || '').trim();
    var cur = ((document.getElementById('niCur') || {}).value === 'd') ? 'd' : 'p';
    S.state.shop.push({ id: 'c_' + Date.now().toString(36), kind: 'item', name: name, price: price, currency: cur, category: cat, slot: slot, icon: icon, desc: desc, sell: true });
    S.save(); U.closeModal(); U.toast('새 아이템을 추가했어요'); KP.render();
  };

  /* ---------------- 리포트 ---------------- */
  KP.views.preport = function () {
    var id = KP.ui.pchild || 'jihun';
    var c = S.child(id), m = S.meta(id);
    var ws = S.wrongStats(id), wk = S.weekStats(id), wp = S.weekPoints(id);
    var recent = S.state.attempts.filter(function (a) { return a.childId === id; }).slice(0, 8);
    var ledger = S.state.ledger.filter(function (l) { return l.childId === id; }).slice(0, 8);
    return '' +
      '<div class="page-head"><div class="ph-t"><div class="eyebrow">학습 리포트</div><div class="h1">' + m.name + '의 성장 기록</div>' +
      '<div class="sub">과목별 정답률과 많이 틀리는 단원을 보고 다음 학습을 정해요.</div></div></div>' +
      '<div class="seg" style="margin-bottom:12px">' + ['jihun', 'daon'].map(function (cid) {
        return '<button class="' + (cid === id ? 'on' : '') + '" data-act="pchild" data-id="' + cid + '">' + S.meta(cid).label + ' ' + S.meta(cid).name + '</button>';
      }).join('') + '</div>' +
      '<div class="grid cols-4">' +
        '<div class="stat"><b>' + ws.pct + '%</b><span>전체 정답률</span></div>' +
        '<div class="stat gold"><b>' + ws.totalQ + '문제</b><span>누적 문제</span></div>' +
        '<div class="stat pink"><b>' + ws.wrongCount + '개</b><span>다시 풀 문제</span></div>' +
        '<div class="stat mint"><b>' + wk.done + ' / ' + wk.total + '</b><span>이번 주 미션</span></div>' +
      '</div>' +
      '<div class="split" style="margin-top:16px">' +
        '<div class="card pad-lg"><div class="card-h" style="padding:0 0 8px"><h3>과목별 정답률</h3><span class="sp"></span><span class="hint">낮은 순</span></div>' +
          (ws.subjectStats.length ? ws.subjectStats.map(function (s) {
            return '<div class="sbar ' + (s.pct < 70 ? 'warn' : '') + '"><span class="lb">' + esc(s.name) + '</span><div class="bar ' + (s.pct < 70 ? 'warn' : '') + '"><i style="width:' + s.pct + '%"></i></div><span class="pc">' + s.pct + '%</span></div>';
          }).join('') : '<div class="empty"><div class="em">📚</div>아직 푼 문제가 없어요</div>') +
          '<div class="sec-title" style="margin:14px 0 4px">요일별 미션 달성</div>' +
          '<div class="weekchart">' + wk.days.map(function (d) {
            var p = pct(d.done, d.total);
            return '<div class="wcol ' + (d.future ? 'future' : '') + '"><i style="height:' + Math.max(4, p) + '%"></i><b>' + (p ? p + '%' : '') + '</b><span>' + d.label + '</span></div>';
          }).join('') + '</div>' +
        '</div>' +
        '<div class="card pad-lg"><div class="card-h" style="padding:0 0 8px"><h3>많이 틀리는 단원 TOP 3</h3></div>' +
          (ws.topUnits.length ? ws.topUnits.map(function (t, i) {
            return '<div class="rank r' + (i + 1) + '" style="margin-bottom:8px"><div class="rk">' + (i + 1) + '</div><div class="rb"><div class="rt"><b>' + esc(t.unitName) + '</b><span class="c">' + esc(t.subjectName) + '</span></div><div class="rbar2"><i style="width:' + Math.min(100, t.count * 20) + '%"></i></div></div><span class="cnt">오답 ' + t.count + '</span></div>';
          }).join('') : '<div class="empty"><div class="em">🌱</div>아직 오답이 없어요</div>') +
          '<div class="notice" style="margin-top:8px"><div>💡 틀린 문제는 아이 화면 오답노트에 자동 저장돼요</div><div>📈 다음 주 목표: ' + (ws.subjectStats[0] ? esc(ws.subjectStats[0].name) + ' 정답률 ' + Math.min(100, ws.subjectStats[0].pct + 10) + '%' : '학습지 3세트') + '</div></div>' +
        '</div>' +
      '</div>' +
      '<div class="split" style="margin-top:16px">' +
        '<div class="card pad-lg"><div class="card-h" style="padding:0 0 8px"><h3>최근 학습 기록</h3></div>' +
          (recent.length ? recent.map(function (a) {
            return '<div class="ledger-row"><span>' + (a.subject === 'math' ? '🧮' : a.subject === 'english' ? '🔤' : '📖') + '</span><span class="ld-t">' + esc(a.subjectName) + ' · ' + esc(a.unitName) + ' <span class="ld-d">' + a.correct + '/' + a.total + '</span></span><span class="ld-d">' + U.shortDay(a.day) + '</span></div>';
          }).join('') : '<div class="empty"><div class="em">📝</div>학습 기록이 없어요</div>') +
        '</div>' +
        '<div class="card pad-lg"><div class="card-h" style="padding:0 0 8px"><h3>최근 포인트 기록</h3><span class="sp"></span><span class="hint">이번 주 +' + won(wp.p) + 'P</span></div>' +
          (ledger.length ? ledger.map(function (l) {
            return '<div class="ledger-row"><span>' + (l.kind === 'shop' ? '🛒' : l.kind === 'bonus' ? '🎁' : '⭐') + '</span><span class="ld-t">' + esc(l.note) + '</span><span class="' + (l.p < 0 ? 'minus' : 'plus') + '">' + (l.p > 0 ? '+' : '') + won(l.p) + 'P</span></div>';
          }).join('') : '<div class="empty"><div class="em">⭐</div>포인트 기록이 없어요</div>') +
        '</div>' +
      '</div>';
  };

  /* ---------------- 설정 ---------------- */
  function acctRow(who) {
    var info = (KP.roleInfo ? KP.roleInfo(who) : null) || { icon: '👤', label: who };
    var a = S.account(who);
    var missing = !a;
    a = a || { id: '' };
    return '<div class="acct-row"' + (missing ? ' style="background:#fff8ea;border-color:#f2e2bc"' : '') + '>' +
      '<div class="acct-who"><span class="acct-ic">' + info.icon + '</span><div><b>' + esc(who === 'parent' ? info.label : (info.roleLabel || info.label)) + '</b>' +
        '<div class="hint">' + (missing ? '⚠️ 이 기기에 계정이 없어요 — 아이디·비밀번호를 정해 만들면 바로 들어갈 수 있어요' : (who === 'parent' ? '모든 화면 · 승인·관리' : '자기 화면만 · 별명 변경 가능')) + '</div></div></div>' +
      '<div class="acct-f">' +
        (who === 'parent' || missing ? '' : '<input class="input sm" id="kidName_' + who + '" value="' + esc(S.meta(who).name) + '" maxlength="10" aria-label="' + esc(info.label) + ' 별명" placeholder="별명 (1~10자)" autocomplete="off"><button class="btn sm ghost" data-act="saveKidName" data-who="' + who + '">별명 저장</button>') +
        '<input class="input sm" id="acctId_' + who + '" value="' + esc(a.id) + '" aria-label="' + esc(info.label) + ' 아이디" placeholder="아이디 (4자 이상)" autocomplete="off">' +
        '<input class="input sm" type="password" id="acctPw_' + who + '" placeholder="' + (missing ? '비밀번호 (4자 이상)' : '새 비밀번호 (바꿀 때만)') + '" autocomplete="new-password">' +
        '<button class="btn sm' + (missing ? '' : ' ghost') + '" data-act="saveAcct" data-who="' + who + '">' + (missing ? '계정 만들기' : '저장') + '</button>' +
      '</div></div>';
  }

  KP.views.psettings = function () {
    var set = S.state.settings;
    var fb = set.firebase || {};
    var cfgText = fb.config ? JSON.stringify(fb.config, null, 2) : '';
    var C = S.cloud || {};
    var cloudMsg = C.message || '';
    var off = !!(C.isOff && C.isOff());
    var chip = (KP.cloudChipInfo ? KP.cloudChipInfo() : { text: '대기 중', state: 'off' });
    var code = (C.baseCode ? C.baseCode() : 'soso-kids');
    var usingDefaultCode = !C.usingDefaultCode || C.usingDefaultCode();
    var usingDefaultCfg = !C.usingDefaultConfig || C.usingDefaultConfig();
    var rules = C.rulesText ? C.rulesText(code) : '';
    var permDenied = /규칙|permission/i.test(cloudMsg);
    var gem = set.gemini || {};
    var gemOn = !!(gem.key && String(gem.key).trim());
    return '' +
      '<div class="page-head"><div class="ph-t"><div class="eyebrow">설정</div><div class="h1">계정 · 데이터</div>' +
      '<div class="sub">AI 문제 생성 키, 부모·첫째·둘째 계정, 기기 간 동기화, 백업까지 여기서 관리해요.</div></div></div>' +
      '<div class="set-grid">' +
        '<div class="card pad-lg" style="grid-column:1/-1"><div class="card-h" style="padding:0 0 8px"><h3>🔑 AI 문제 생성 (Gemini)</h3><span class="sp"></span><span class="chip" style="' + (gemOn ? 'background:#e8f8ee;border-color:#c6ecd6;color:#1a8f4c' : 'background:#f4f4f6;border-color:#e3e3e8;color:#8b8b96') + '">' + (gemOn ? '연결됨' : '미설정') + '</span></div>' +
          '<div class="hint" style="margin-bottom:10px">학습 관리에서 AI 문제를 만들 때 쓰는 Gemini API 키를 여기에 저장해요. 구글 AI Studio(aistudio.google.com)에서 발급받은 키를 붙여넣으면 돼요.</div>' +
          '<div class="field"><label>Gemini API 키</label><input class="input sm" type="password" id="gemKey" placeholder="AIza..." value="' + esc(gem.key || '') + '" autocomplete="off"></div>' +
          '<div class="field" style="max-width:340px"><label>모델</label><input class="input sm" id="gemModel" value="' + esc(gem.model || 'gemini-3.5-flash-lite') + '"></div>' +
          '<div style="display:flex;gap:6px;margin-top:4px"><button class="btn sm" data-act="saveGemini">키 저장</button></div>' +
          '<div class="hint" style="margin-top:8px">키는 이 기기 브라우저에만 저장되고, 문제를 만들 때만 Google Gemini로 전송돼요. 칸을 비우고 저장하면 연결이 해제됩니다.</div>' +
        '</div>' +
        '<div class="card pad-lg" style="grid-column:1/-1"><div class="card-h" style="padding:0 0 8px"><h3>계정 관리 — 부모 · 첫째 · 둘째</h3><span class="sp"></span><span class="hint">부모만 변경할 수 있어요</span></div>' +
          '<div class="hint" style="margin-bottom:10px">아이디·비밀번호를 바꾸면 다음 로그인부터 새 값으로 들어가요. 아이가 비밀번호를 잊었을 때도 여기서 다시 정해 줄 수 있어요. 아이 별명도 여기서 바꿀 수 있어요.</div>' +
          ['parent', 'jihun', 'daon'].map(acctRow).join('') +
          '<div class="hint" style="margin-top:8px">아이 계정은 자기 화면만 볼 수 있고, 로그아웃해야 다른 계정으로 바꿀 수 있어요.</div>' +
        '</div>' +
        '<div class="card pad-lg" style="grid-column:1/-1"><div class="card-h" style="padding:0 0 8px"><h3>☁️ 기기 간 자동 동기화</h3><span class="sp"></span>' +
          '<span class="chip" data-cloud-chip data-state="' + chip.state + '">' + chip.text + '</span></div>' +
          '<div class="cloudline"><b>가족 코드</b> <code>' + esc(code) + '</code>' + (usingDefaultCode ? ' <span class="hint">(기본값)</span>' : '') +
            '<span class="sp"></span><span class="hint">Firebase soso-home' + (usingDefaultCfg ? ' · 앱에 내장' : ' · 직접 설정') + '</span></div>' +
          '<div class="hint" style="margin-top:8px">아이디·비밀번호로 로그인만 하면 아이 폰·태블릿·PC가 같은 기록을 실시간으로 봐요. 설정을 따로 불여 넣지 않아도 돼요.</div>' +
          '<div class="syncbar">' +
            '<button class="btn sm" data-act="syncNow">지금 동기화</button>' +
            '<button class="btn sm ghost" data-act="openFamilyCode">가족 코드 변경</button>' +
            '<button class="btn sm ' + (off ? 'green' : 'ghost') + '" data-act="toggleSync">' + (off ? '자동 동기화 켜기' : '자동 동기화 끄기') + '</button>' +
          '</div>' +
          '<div class="hint" data-sync-msg><div>' + esc(cloudMsg || (off ? '자동 동기화가 꺼져 있어요' : '연결 상태가 여기에 보여요.')) + '</div>' +
            (C.lastSyncAt ? '<div class="hint">마지막 동기화 ' + U.timeAgo(C.lastSyncAt) + '</div>' : '') + '</div>' +
          (permDenied ? '<div class="notice" style="margin-top:10px;background:#fdecec;border-color:#f5c6c6"><div>🚫 Firestore가 아직 이 가족 기록을 막고 있어요</div><div class="hint">Firebase 콘솔 → Firestore Database → 규칙 탭에 아래 규칙을 붙여넣고 <b>게시</b>하면 바로 연결돼요.</div></div>' : '') +
          '<details class="adv"' + (permDenied ? ' open' : '') + '><summary>Firestore 보안 규칙 (복사해서 붙여넣기)</summary>' +
            '<textarea class="rulesbox" id="rulesText" rows="14" readonly>' + esc(rules) + '</textarea>' +
            '<button class="btn sm ghost" style="margin-top:6px" data-act="copyRules">규칙 복사</button>' +
          '</details>' +
          '<details class="adv"><summary>고급 설정 · firebaseConfig 직접 입력</summary>' +
            '<div class="field" style="margin-top:8px"><label>firebaseConfig (비워 두면 내장 기본값)</label><textarea class="input sm" id="fbConfig" rows="4" placeholder="기본 soso-home 설정을 쓰면 비워 두세요">' + esc(cfgText) + '</textarea></div>' +
            '<div class="field"><label>가족 코드</label><input class="input sm" id="fbCode" value="' + esc(fb.code || '') + '" placeholder="' + esc(code) + '"></div>' +
            '<button class="btn sm" data-act="saveFirebase">저장 후 연결</button>' +
            '<div class="hint" style="margin-top:6px">특별한 이유가 없으면 그대로 두세요. 기본값으로도 모든 기기가 연결돼요.</div>' +
          '</details>' +
        '</div>' +
        '<div class="card pad-lg"><div class="card-h" style="padding:0 0 8px"><h3>백업 · 복원</h3></div>' +
          '<div class="hint">기기를 바꾸거나 데이터를 옮길 때 JSON 파일을 써요.</div>' +
          '<div style="display:flex;gap:8px;margin-top:10px;flex-wrap:wrap"><button class="btn sm" data-act="backup">JSON 백업 내려받기</button>' +
          '<label class="btn sm ghost" style="cursor:pointer">JSON 복원<input type="file" accept="application/json" id="restoreFile" style="display:none"></label></div>' +
          '<div class="hint" style="margin-top:8px">복원하면 지금 이 기기의 데이터가 백업 파일 내용으로 바뀌어요.</div>' +
          '<div class="set-row" style="margin-top:14px"><label>모든 데이터 처음부터 다시</label><button class="btn xs danger" data-act="resetAll">초기화</button></div>' +
        '</div>' +
        '<div class="card pad-lg"><div class="card-h" style="padding:0 0 8px"><h3>이 앱에 대하여</h3></div>' +
          '<div class="hint" style="line-height:1.7">우리 아이 플래너<br>P(포인트)는 상점에서, XP(경험치)는 레벨에만 써요.<br>모든 지급은 부모 승인 후 확정됩니다.</div>' +
          '<div class="notice" style="margin-top:10px"><div>👨‍👩‍👧 ' + S.meta('jihun').label + ' ' + esc(S.meta('jihun').name) + ' · ' + esc(S.meta('jihun').grade) + ' / ' + S.meta('daon').label + ' ' + esc(S.meta('daon').name) + ' · ' + esc(S.meta('daon').grade) + '</div><div>☁️ 로그인하면 폰·태블릿·PC에 자동으로 동기화돼요</div></div>' +
          '<button class="btn ghost sm" style="margin-top:10px" data-act="logout">로그아웃</button>' +
        '</div>' +
      '</div>';
  };
})(window);
