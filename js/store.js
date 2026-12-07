/* ============================================================
   우리 아이 플래너 — 저장소 & 규칙(포인트/승인/학습 기록)
   ============================================================ */
(function (global) {
  'use strict';

  var KEY = 'kidsPlanner.v1';
  var BANK = global.DATA.BANK;

  /* ============================================================
     기본 내장 클라우드 설정 (soso-home)
     — 기기마다 firebaseConfig를 붙여넣지 않아도 로그인만으로 동기화
     ============================================================ */
  var DEFAULT_FIREBASE_CONFIG = {
    apiKey: 'AIzaSyBX61AuRoYzcxHoy_eL0488TA9p4e5qMe4',
    authDomain: 'soso-home.firebaseapp.com',
    projectId: 'soso-home',
    storageBucket: 'soso-home.firebasestorage.app',
    messagingSenderId: '856688327439',
    appId: '1:856688327439:web:a05506d8c6e1c62f191c7a'
  };
  var DEFAULT_FAMILY_CODE = 'soso-kids';

  /* ---------------- 작은 도우미 ---------------- */
  function uid(prefix) {
    return (prefix || 'id') + '_' + Date.now().toString(36) + Math.random().toString(36).slice(2, 7);
  }
  function pad(n) { return (n < 10 ? '0' : '') + n; }
  function dayStr(d) {
    d = d || new Date();
    return d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate());
  }
  function nowIso() { return new Date().toISOString(); }
  function clone(o) { return JSON.parse(JSON.stringify(o)); }
  function clamp(n, a, b) { return Math.max(a, Math.min(b, n)); }
  function won(n) { return Number(n || 0).toLocaleString('ko-KR'); }

  /* ---------------- 기본 상태 ---------------- */
  function hjDefault() {
    return {
      level: '8급', goal: '7급Ⅱ', pos: 0, startedAt: '',
      learned: {}, days: {}, reviews: {}, exams: [], diag: null, wrong: [],
      idioms: {}, gameBest: 0
    };
  }

  function defaultChild(id) {
    return {
      id: id, p: 0, xp: 0, d: 0, level: 1,
      inventory: [], equipped: { hat: '', eyes: '', weapon: '', armor: '', cape: '', pet: '', outfit: '', title: '', frame: '' },
      dGiven: {},
      game: { granted: 0, sessions: [], running: null },
      vocab: { pos: 0 }, hanja: { pos: 0 }, hanja2: hjDefault(),
      createdAt: nowIso()
    };
  }

  function defaultState() {
    var S = {
      v: 2,
      family: { id: 'nayeong_family', pw: '', name: '나영님네', pin: '', createdAt: nowIso() },
      /* 개별 계정: 부모 / 첫째(지훈) / 둘째(다온) — 비밀번호는 SHA-256 해시로만 저장 */
      accounts: { parent: null, jihun: null, daon: null },
      meta: { deviceId: uid('dev'), updatedAt: nowIso(), createdAt: nowIso() },
      ui: { childId: 'jihun', view: 'home', day: dayStr() },
      children: { jihun: defaultChild('jihun'), daon: defaultChild('daon') },
      missions: clone(global.DATA.MISSIONS),
      missionStatus: {},
      requests: [],
      ledger: [],
      routines: clone(global.DATA.ROUTINES),
      semester: clone(global.DATA.SEMESTER),
      shop: clone(global.DATA.SHOP),
      textbooks: clone(global.DATA.TEXTBOOKS),
      daily: {},
      attempts: [],
      progress: {},
      recentQuiz: [],
      wrongNotes: [],
      notifications: [],
      customQuestions: {},
      settings: {
        gemini: { key: '', model: 'gemini-3.5-flash-lite' },
        firebase: { config: null, code: '', enabled: true, auto: true, off: false, lastSyncAt: '' },
        studyReward: { jihun: { p: 50, xp: 20 }, daon: { p: 40, xp: 15 } },
        bonus: { p: 100, game: 30 },
        vocabPerDay: { jihun: 10, daon: 3 },
        hanjaPerDay: { jihun: 5, daon: 3 },
        worksheetPerDay: { jihun: 5, daon: 5 }
      }
    };
    return S;
  }

  /* ---------------- 해시(가족 비밀번호) ---------------- */
  function hashText(text) {
    if (global.crypto && global.crypto.subtle && global.TextEncoder) {
      return global.crypto.subtle.digest('SHA-256', new TextEncoder().encode('kp:' + text)).then(function (buf) {
        return Array.prototype.map.call(new Uint8Array(buf), function (b) { return ('0' + b.toString(16)).slice(-2); }).join('');
      });
    }
    var h = 0, i;
    for (i = 0; i < text.length; i++) { h = ((h << 5) - h + text.charCodeAt(i)) | 0; }
    return Promise.resolve('f' + (h >>> 0).toString(16));
  }

  /* ---------------- 저장소 ---------------- */
  var S = {
    state: null,
    cloud: null,
    listeners: [],

    load: function () {
      var raw = null;
      try { raw = global.localStorage.getItem(KEY); } catch (e) { raw = null; }
      if (raw) {
        try {
          var parsed = JSON.parse(raw);
          this.state = this.migrate(parsed);
        } catch (e) { this.state = defaultState(); }
      } else {
        this.state = defaultState();
      }
      /* 이 기기에 저장된 기록이 없는 상태 = 서버 기록을 덮어쓰면 안 됨 */
      this.fresh = !raw;
      return this.state;
    },

    migrate: function (s) {
      var base = defaultState();
      if (!s || typeof s !== 'object') return base;
      /* 얕은 병합으로 빠진 키를 채움 */
      Object.keys(base).forEach(function (k) {
        if (s[k] === undefined || s[k] === null) s[k] = base[k];
      });
      ['jihun', 'daon'].forEach(function (id) {
        if (!s.children[id]) s.children[id] = defaultChild(id);
        var d = defaultChild(id);
        Object.keys(d).forEach(function (k) { if (s.children[id][k] === undefined) s.children[id][k] = d[k]; });
        if (!s.children[id].equipped) s.children[id].equipped = d.equipped;
        Object.keys(d.equipped).forEach(function (k) {
          if (s.children[id].equipped[k] === undefined) s.children[id].equipped[k] = '';
        });
        /* v1.9.0: 고글을 '모자' 칸에서 '눈(고글)' 칸으로 분리 — 예전에 모자 칸에 있던 고글을 옮긴다
           (왕관과 고글을 함께 쓸 수 있게) */
        if (s.children[id].equipped.hat === 'goggles') {
          if (!s.children[id].equipped.eyes) s.children[id].equipped.eyes = 'goggles';
          s.children[id].equipped.hat = '';
        }
        /* 다이아(D) — v1.8.0 에서 추가. 예전 저장본은 0 에서 시작 */
        if (typeof s.children[id].d !== 'number' || !isFinite(s.children[id].d)) s.children[id].d = 0;
        if (!s.children[id].dGiven || typeof s.children[id].dGiven !== 'object') s.children[id].dGiven = {};
        if (!s.children[id].game) s.children[id].game = d.game;
        if (!s.children[id].hanja2 || typeof s.children[id].hanja2 !== 'object') s.children[id].hanja2 = hjDefault();
        var hj = s.children[id].hanja2, hd = hjDefault();
        Object.keys(hd).forEach(function (k) { if (hj[k] === undefined || hj[k] === null) hj[k] = hd[k]; });
      });
      /* 기존 가족 공용 계정 → 부모 계정으로 이어받기(첫째·둘째 계정은 따로 설정) */
      if (!s.accounts || typeof s.accounts !== 'object') s.accounts = { parent: null, jihun: null, daon: null };
      ['parent', 'jihun', 'daon'].forEach(function (k) { if (s.accounts[k] === undefined) s.accounts[k] = null; });
      if (!s.accounts.parent && s.family && s.family.id && s.family.pw) {
        s.accounts.parent = { id: s.family.id, pw: s.family.pw, role: 'parent' };
      }
      s.v = 2;
      /* 기본 한자 미션 이름 변경: 예전에 저장된 '한자 공부하기' → '한자 탐험 월드' */
      if (s.missions && typeof s.missions === 'object') {
        Object.keys(s.missions).forEach(function (cid) {
          var list = s.missions[cid];
          if (!Array.isArray(list)) return;
          list.forEach(function (mm) {
            if (!mm) return;
            /* 영단어·한자는 탐험 월드에서 자체 포인트를 받으므로 미션 목록에서 빠짐(보상 계산에는 남김) */
            if (mm.id === 'hanja' || mm.id === 'vocab') mm.auto = true;
            if (mm.id === 'hanja' && mm.title === '한자 공부하기') mm.title = '한자 탐험 월드';
          });
        });
      }
      if (!s.settings.gemini) s.settings.gemini = base.settings.gemini;
      if (!s.settings.firebase) s.settings.firebase = base.settings.firebase;
      else {
        /* 예전 설정(enabled:false)은 '기본값'이었음 — 사용자가 직접 껐을 때만 off로 이어받음 */
        var fb = s.settings.firebase;
        if (fb.off === undefined || fb.off === null) fb.off = (fb.enabled === false && fb.config) ? true : false;
        if (fb.auto === undefined) fb.auto = true;
        if (fb.enabled === undefined || fb.enabled === null) fb.enabled = fb.off !== true;
        if (fb.code === undefined || fb.code === null) fb.code = '';
        if (fb.config === undefined) fb.config = null;
        if (fb.lastSyncAt === undefined) fb.lastSyncAt = '';
      }
      /* 문제 난이도 진행 상태·최근 출제 기록 (없으면 기본값) */
      if (!s.progress || typeof s.progress !== 'object') s.progress = {};
      if (!Array.isArray(s.recentQuiz)) s.recentQuiz = [];
      if (!s.settings.studyReward) s.settings.studyReward = base.settings.studyReward;
      if (!s.settings.bonus) s.settings.bonus = base.settings.bonus;
      if (!s.settings.vocabPerDay) s.settings.vocabPerDay = base.settings.vocabPerDay;
      if (!s.settings.hanjaPerDay) s.settings.hanjaPerDay = base.settings.hanjaPerDay;
      if (!s.settings.worksheetPerDay) s.settings.worksheetPerDay = base.settings.worksheetPerDay;
      ['jihun', 'daon'].forEach(function (id) {
        if (!s.settings.worksheetPerDay[id]) s.settings.worksheetPerDay[id] = base.settings.worksheetPerDay[id];
      });
      /* 학기 중 시간표: 저장된 값이 있으면 그대로 두고, 없는 아이·요일만 기본 시간표로 채움 */
      if (!s.semester || typeof s.semester !== 'object') s.semester = {};
      ['jihun', 'daon'].forEach(function (id) {
        if (!s.semester[id] || typeof s.semester[id] !== 'object') s.semester[id] = {};
        for (var d = 0; d < 7; d++) {
          if (!Array.isArray(s.semester[id][d])) s.semester[id][d] = clone((base.semester[id] || {})[d] || []);
        }
      });
      if (!s.meta) s.meta = base.meta;
      /* 새로 추가된 기본 상점 아이템은 기존 기기에도 채워 넣음 */
      if (Array.isArray(s.shop)) {
        base.shop.forEach(function (d) {
          if (!s.shop.some(function (it) { return it.id === d.id; })) s.shop.push(d);
        });
      }
      return s;
    },

    save: function (opts) {
      this.state.meta.updatedAt = nowIso();
      try { global.localStorage.setItem(KEY, JSON.stringify(this.state)); this.fresh = false; } catch (e) { /* 용량 초과 등 */ }
      this.emit();
      if (!opts || opts.cloud !== false) this.pushCloud();
      return this.state;
    },

    emit: function () {
      var st = this.state;
      this.listeners.forEach(function (fn) { try { fn(st); } catch (e) {} });
    },

    onChange: function (fn) { this.listeners.push(fn); },

    reset: function () {
      this.state = defaultState();
      this.save();
    },

    /* ---- 계정(부모·지훈·다온) ---- */
    account: function (who) { return (this.state.accounts && this.state.accounts[who]) || null; },
    accountsMissing: function () {
      var self = this;
      return ['parent', 'jihun', 'daon'].filter(function (w) { return !self.account(w); });
    },
    accountById: function (id) {
      var self = this, found = null;
      id = String(id || '').trim().toLowerCase();
      ['parent', 'jihun', 'daon'].forEach(function (w) {
        var a = self.account(w);
        if (a && String(a.id || '').trim().toLowerCase() === id) found = w;
      });
      return found;
    },

    /* ---- 파생 값 ---- */
    today: function () { return dayStr(); },
    child: function (id) { return this.state.children[id || this.state.ui.childId]; },
    /* 이름은 아이별로 바꿀 수 있음 — meta.name은 항상 지금 저장된 별명을 돌려줌 */
    meta: function (id) {
      var base = global.DATA.CHILD_META[id];
      if (!base) return base;
      var c = this.state && this.state.children ? this.state.children[id] : null;
      var name = (c && c.name && String(c.name).trim()) || base.name;
      return { id: base.id, label: base.label, name: name, grade: base.grade, avatar: base.avatar, hero: base.hero, heroEquip: base.heroEquip, pick: base.pick, color: base.color };
    },
    setChildName: function (id, name) {
      if (['jihun', 'daon'].indexOf(id) < 0) return { error: '이름을 바꿀 아이를 찾지 못했어요' };
      var val = String(name == null ? '' : name).replace(/\s+/g, ' ').trim();
      if (!val) return { error: '별명을 적어 주세요' };
      if (val.length > 10) return { error: '별명은 10자까지 가능해요' };
      if (/[<>]/.test(val)) return { error: '사용할 수 없는 글자가 들어 있어요' };
      var c = this.state.children[id];
      if (!c) return { error: '아이 정보를 찾지 못했어요' };
      c.name = val;
      this.save();
      return { name: val };
    },

    xpNeed: function (child) { return child.level * 100; },

    addXp: function (child, xp) {
      child.xp += xp;
      while (child.xp >= this.xpNeed(child)) {
        child.xp -= this.xpNeed(child);
        child.level += 1;
      }
    },

    addLedger: function (childId, entry) {
      var child = this.state.children[childId];
      var row = {
        id: uid('tx'), childId: childId, at: nowIso(),
        p: entry.p || 0, xp: entry.xp || 0, d: entry.d || 0,
        kind: entry.kind || 'etc', note: entry.note || '', refId: entry.refId || ''
      };
      child.p = Math.max(0, child.p + row.p);
      if (typeof child.d !== 'number') child.d = 0;
      child.d = Math.max(0, child.d + row.d);
      if (row.xp) this.addXp(child, row.xp);
      this.state.ledger.unshift(row);
      return row;
    },

    /* ---- 다이아(D) ----
       key 를 주면 그 조건은 한 번만 지급된다(단계 상승·7일 연속 같은 1회성 보상). */
    addDiamond: function (childId, key, amount, note) {
      var child = this.state.children[childId];
      if (!child) return null;
      amount = Math.max(0, Number(amount) || 0);
      if (!amount) return null;
      if (!child.dGiven || typeof child.dGiven !== 'object') child.dGiven = {};
      if (key) {
        if (child.dGiven[key]) return null;
        child.dGiven[key] = nowIso();
      }
      var row = this.addLedger(childId, { p: 0, xp: 0, d: amount, kind: 'diamond', note: note || '다이아 지급' });
      var label = child.name || (this.meta(childId) || {}).name || childId;
      this.notifyParent('💎 ' + label + ' · ' + (note || '다이아 지급') + ' · +' + amount + 'D 자동 지급',
        { kind: 'diamond', childId: childId });
      return row;
    },
    diamondGiven: function (childId, key) {
      var c = this.state.children[childId];
      return !!(c && c.dGiven && c.dGiven[key]);
    },
    /* 학습지: 4~5단계 문제가 포함된 세트에서 100% → +2D, 80% 이상 → +1D. 난이도 단계 상승 → +3D(단계마다 1회) */
    grantWorksheetDiamonds: function (childId, info) {
      var got = 0;
      var high = (info.stages || []).some(function (s) { return Number(s) >= 4; });
      var pct = Math.round(Number(info.percent) || 0);
      var keyBase = 'ws:' + childId + ':' + (info.attemptId || (nowIso() + Math.random()));
      var row = null;
      if (high && pct >= 100) row = this.addDiamond(childId, keyBase + ':100', 2, '학습지 ' + info.stage + '단계 만점');
      else if (high && pct >= 80) row = this.addDiamond(childId, keyBase + ':80', 1, '학습지 ' + info.stage + '단계 80% 이상');
      if (row) got += row.d;
      if (info.stageUp) {
        var upTo = Number(info.stageUpTo) || Number(info.stage) || 1;
        var r2 = this.addDiamond(childId, 'stageup:' + childId + ':' + (info.unitId || '') + ':' + upTo, 3,
          '난이도 ' + upTo + '단계 상승');
        if (r2) got += r2.d;
      }
      return got;
    },
    /* 한자·영단어 확인 퀴즈 만점 → +2D (같은 날 같은 퀴즈는 한 번만) */
    grantQuizDiamonds: function (childId, mode, correct, total) {
      if (!total || correct !== total) return 0;
      var row = this.addDiamond(childId, 'perfect:' + mode + ':' + this.today(), 2,
        (mode === 'hanja' ? '한자' : '영단어') + ' 퀴즈 만점');
      return row ? row.d : 0;
    },
    /* 7일 연속 출석: 스트릭이 7의 배수에 닿을 때 한 번만 +5D */
    checkStreakDiamond: function (childId) {
      var n = this.streak(childId);
      if (!n || n % 7 !== 0) return null;
      return this.addDiamond(childId, 'streak:' + n, 5, n + '일 연속 출석');
    },

    /* ---- 미션 ---- */
    /* missions() = 아이 화면에 보이는 미션(꺼진 미션·탐험 월드 자동 미션 제외), allMissions() = 부모 관리용 전체 */
    missions: function (childId) {
      return (this.state.missions[childId] || []).filter(function (m) { return !m.off && !m.auto; });
    },
    allMissions: function (childId) { return this.state.missions[childId] || []; },
    addMission: function (target, data) {
      var self = this;
      var ids = target === 'both' ? ['jihun', 'daon'] : [target];
      var title = String(data.title || '').trim();
      if (!title) return { error: '미션 이름을 적어 주세요' };
      if (title.length > 20) return { error: '미션 이름은 20자까지 가능해요' };
      var mid = 'ms_' + Date.now().toString(36) + Math.random().toString(36).slice(2, 5);
      var item = {
        id: mid, icon: data.icon || '⭐', title: title,
        target: String(data.target || '매일 1회').trim().slice(0, 24),
        p: Math.max(0, Math.min(1000, Math.round(Number(data.p) || 0))),
        xp: Math.max(0, Math.min(1000, Math.round(Number(data.xp) || 0))),
        custom: true
      };
      ids.forEach(function (cid) {
        self.state.missions[cid] = self.state.missions[cid] || [];
        self.state.missions[cid].push(JSON.parse(JSON.stringify(item)));
      });
      this.save();
      return { id: mid, count: ids.length };
    },
    updateMission: function (childId, mid, patch) {
      var m = (this.state.missions[childId] || []).filter(function (x) { return x.id === mid; })[0];
      if (!m) return { error: '미션을 찾지 못했어요' };
      if (patch.title !== undefined) {
        var t = String(patch.title).trim();
        if (!t) return { error: '미션 이름을 적어 주세요' };
        if (t.length > 20) return { error: '미션 이름은 20자까지 가능해요' };
        m.title = t;
      }
      if (patch.target !== undefined) m.target = String(patch.target).trim().slice(0, 24);
      if (patch.icon !== undefined) m.icon = String(patch.icon).slice(0, 4);
      if (patch.p !== undefined) m.p = Math.max(0, Math.min(1000, Math.round(Number(patch.p) || 0)));
      if (patch.xp !== undefined) m.xp = Math.max(0, Math.min(1000, Math.round(Number(patch.xp) || 0)));
      this.save();
      return { mission: m };
    },
    toggleMission: function (childId, mid) {
      var m = (this.state.missions[childId] || []).filter(function (x) { return x.id === mid; })[0];
      if (!m) return { error: '미션을 찾지 못했어요' };
      m.off = !m.off;
      this.save();
      return { off: !!m.off };
    },
    deleteMission: function (childId, mid) {
      var list = this.state.missions[childId] || [];
      var i = list.findIndex(function (x) { return x.id === mid; });
      if (i < 0) return { error: '미션을 찾지 못했어요' };
      list.splice(i, 1);
      this.save();
      return { ok: true };
    },
    mission: function (childId, mid) {
      /* 탐험 월드 자동 미션(auto)은 목록에는 없지만 보상·승인 계산에 쓰임 */
      return (this.state.missions[childId] || []).filter(function (m) { return m.id === mid && !m.off; })[0] || null;
    },
    missionState: function (childId, mid, day) {
      var d = this.state.missionStatus[day || this.today()];
      return (d && d[childId] && d[childId][mid]) || null;
    },
    missionStates: function (childId, day) {
      var d = this.state.missionStatus[day || this.today()];
      return (d && d[childId]) || {};
    },
    doneCount: function (childId, day) {
      var st = this.missionStates(childId, day), n = 0;
      this.missions(childId).forEach(function (m) { if (st[m.id] && st[m.id].state === 'done') n++; });
      return n;
    },
    setMissionState: function (childId, mid, state, extra, day) {
      var d = day || this.today();
      this.state.missionStatus[d] = this.state.missionStatus[d] || {};
      this.state.missionStatus[d][childId] = this.state.missionStatus[d][childId] || {};
      if (!state) delete this.state.missionStatus[d][childId][mid];
      else this.state.missionStatus[d][childId][mid] = Object.assign({ state: state, at: nowIso() }, extra || {});
    },

    /* 미션 완료 — v1.8.0 부터는 부모 승인 없이 바로 지급하고 부모 알림만 남긴다 */
    requestMission: function (childId, mid) {
      return this.claimMission(childId, mid);
    },
    claimMission: function (childId, mid) {
      var s = this.state, m = this.mission(childId, mid);
      if (!m) return null;
      var cur = this.missionState(childId, mid);
      if (cur && (cur.state === 'done' || cur.state === 'pending')) return null;
      var p = Number(m.p) || 0, xp = Number(m.xp) || 0;
      this.addLedger(childId, { p: p, xp: xp, kind: 'mission', note: m.title });
      var req = {
        id: uid('req'), childId: childId, type: 'mission', missionId: mid,
        title: m.title, detail: m.target, p: p, xp: xp,
        auto: true, status: 'auto', readAt: '', createdAt: nowIso(), day: this.today()
      };
      s.requests.unshift(req);
      this.setMissionState(childId, mid, 'done', { requestId: req.id, auto: true });
      var child = s.children[childId] || {};
      var label = child.name || (this.meta(childId) || {}).name || childId;
      this.notifyParent('자동 지급 · ' + label + ' · ' + m.title + ' 완료 · +' + p + 'P +' + xp + 'XP',
        { kind: 'autoMission', refId: req.id, childId: childId });
      this.notify(childId, '미션 완료! +' + p + 'P +' + xp + 'XP 받았어요');
      this._maybeBonus(childId, req.day);
      this.checkStreakDiamond(childId);
      this.save();
      return req;
    },

    /* ---- 바로 사기 (v1.8.0) ----
       코인(P)·다이아(D) 모두 부모 승인 없이 즉시 처리한다.
       기록은 status:'auto' 로 남겨 부모 알림에만 보이고, 잔액이 모자라면 아무것도 바꾸지 않는다. */
    buyNow: function (childId, itemId, qty) {
      var item = this.state.shop.filter(function (i) { return i.id === itemId; })[0];
      if (!item || item.sell === false) return { error: '지금은 판매하지 않는 아이템이에요' };
      var child = this.state.children[childId];
      if (!child) return { error: '아이 정보를 찾지 못했어요' };
      qty = Math.max(1, Number(qty) || 1);
      if (item.kind !== 'game') qty = 1;
      var cur = item.currency === 'd' ? 'd' : 'p';
      var cost = item.price * qty;
      if (item.kind === 'item' && child.inventory.indexOf(item.id) >= 0) return { error: '이미 가지고 있는 아이템이에요' };
      var have = cur === 'd' ? (Number(child.d) || 0) : (Number(child.p) || 0);
      if (have < cost) return { error: cur === 'd' ? '다이아가 부족해요' : '코인이 부족해요' };
      var minutes = item.kind === 'game' ? item.minutes * qty : 0;
      this._grantShop(child, { itemId: item.id, minutes: minutes });
      var title = item.name + (qty > 1 ? ' ×' + qty : '');
      this.addLedger(childId, {
        p: cur === 'p' ? -cost : 0, xp: 0, d: cur === 'd' ? -cost : 0,
        kind: 'shop', note: title + ' 구매'
      });
      var req = {
        id: uid('req'), childId: childId, type: 'shop', itemId: item.id,
        title: title, detail: item.kind === 'game' ? '게임시간 +' + minutes + '분' : '캐릭터 아이템',
        cost: cost, currency: cur, qty: qty, minutes: minutes,
        auto: true, status: 'auto', readAt: '', createdAt: nowIso(), day: this.today()
      };
      this.state.requests.unshift(req);
      this._trimAutos();
      var label = child.name || (this.meta(childId) || {}).name || childId;
      this.notifyParent(
        label + ' · ' + (cur === 'd' ? '💎 ' + cost + 'D' : '🪙 ' + won(cost) + 'P') + '로 ' + title + ' 구매 (바로 지급)',
        { kind: 'autoShop', refId: req.id, childId: childId });
      this.notify(childId, (cur === 'd' ? '💎 ' + cost + 'D' : '🪙 ' + won(cost) + 'P') + '로 ' + title + ' 샀어요!');
      this.save();
      return { ok: true, req: req, spent: cost, currency: cur };
    },

    _trimAutos: function () {
      var autos = this.state.requests.filter(function (r) { return r && r.auto; });
      if (autos.length <= 80) return;
      var keep = {};
      autos.slice(0, 80).forEach(function (r) { keep[r.id] = 1; });
      this.state.requests = this.state.requests.filter(function (r) { return !r.auto || keep[r.id]; });
    },

    /* ---- 교환 요청 ---- */
    requestShop: function (childId, itemId, qty) {
      var item = this.state.shop.filter(function (i) { return i.id === itemId; })[0];
      if (!item || item.sell === false) return { error: '지금은 판매하지 않는 아이템이에요' };
      qty = Math.max(1, Number(qty) || 1);
      var child = this.state.children[childId];
      var cost = item.price * qty;
      if (item.kind === 'item' && qty > 1) qty = 1, cost = item.price;
      if (item.kind === 'item' && child.inventory.indexOf(item.id) >= 0) return { error: '이미 가지고 있는 아이템이에요' };
      if (child.p < cost) return { error: '포인트가 부족해요' };
      var req = {
        id: uid('req'), childId: childId, type: 'shop', itemId: item.id,
        title: item.name + (qty > 1 ? ' ×' + qty : '') + ' 교환',
        detail: item.kind === 'game' ? '게임시간 +' + (item.minutes * qty) + '분' : '캐릭터 아이템',
        p: 0, xp: 0, cost: cost, qty: qty, minutes: item.kind === 'game' ? item.minutes * qty : 0,
        status: 'pending', createdAt: nowIso(), day: this.today()
      };
      this.state.requests.unshift(req);
      this.save();
      return { req: req };
    },

    requestStudy: function (childId, info) {
      var reward = this.state.settings.studyReward[childId] || { p: 40, xp: 15 };
      /* 경험치를 이미 바로 지급했으면 info.xp = 0 으로 넘겨 두 번 지급되지 않게 함 */
      var p = (info.p != null) ? info.p : reward.p;
      var xp = (info.xp != null) ? info.xp : reward.xp;
      var detail = info.unitName + ' · ' + info.total + '문제 중 ' + info.correct + '문제 정답';
      if (info.note) detail += ' · ' + info.note;
      var req = {
        id: uid('req'), childId: childId, type: 'study',
        title: '학습지 완료 · ' + info.subjectName,
        detail: detail,
        p: p, xp: xp,
        status: 'pending', createdAt: nowIso(), day: this.today(),
        subject: info.subjectId, unit: info.unitId
      };
      this.state.requests.unshift(req);
      this.save();
      return req;
    },

    pending: function (childId) {
      return this.state.requests.filter(function (r) {
        return r.status === 'pending' && (!childId || r.childId === childId);
      });
    },

    approve: function (reqId) {
      var s = this.state;
      var req = s.requests.filter(function (r) { return r.id === reqId; })[0];
      if (!req || req.status !== 'pending') return { error: '이미 처리된 요청이에요' };
      var child = s.children[req.childId];

      if (req.type === 'shop') {
        if (child.p < req.cost) {
          req.status = 'rejected';
          req.reason = '포인트 부족';
          req.decidedAt = nowIso();
          this.notify(req.childId, '포인트가 부족해 ' + req.title + ' 요청이 취소됐어요.');
          this.save();
          return { error: '포인트가 부족해 승인할 수 없어요. 요청을 취소했어요.' };
        }
        this._grantShop(child, req);
        this.addLedger(req.childId, { p: -req.cost, xp: 0, kind: 'shop', note: req.title, refId: req.id });
      } else {
        this.addLedger(req.childId, { p: req.p, xp: req.xp, kind: req.type === 'study' ? 'study' : 'mission', note: req.title, refId: req.id });
        if (req.type === 'mission' && req.missionId) {
          this.setMissionState(req.childId, req.missionId, 'done', { requestId: req.id }, req.day);
        }
      }
      req.status = 'approved';
      req.decidedAt = nowIso();
      this.notify(req.childId, req.title + ' 요청이 승인됐어요! ' + (req.type === 'shop' ? '-' + won(req.cost) + 'P' : '+' + won(req.p) + 'P' + (req.xp ? ' · +' + req.xp + 'XP' : '')));
      this._maybeBonus(req.childId, req.day);
      this.save();
      return { ok: true, req: req };
    },

    _grantShop: function (child, req) {
      var item = this.state.shop.filter(function (i) { return i.id === req.itemId; })[0];
      if (!item) return;
      if (item.kind === 'game' || req.minutes) {
        child.game.granted += req.minutes || 0;
      } else {
        if (child.inventory.indexOf(item.id) < 0) child.inventory.push(item.id);
        /* 처음 사면 바로 장착 */
        if (item.slot && !child.equipped[item.slot]) child.equipped[item.slot] = item.id;
      }
    },

    reject: function (reqId, reason) {
      var req = this.state.requests.filter(function (r) { return r.id === reqId; })[0];
      if (!req || req.status !== 'pending') return { error: '이미 처리된 요청이에요' };
      req.status = 'rejected';
      req.reason = (reason || '').trim();
      req.decidedAt = nowIso();
      if (req.type === 'mission' && req.missionId) this.setMissionState(req.childId, req.missionId, null, null, req.day);
      this.notify(req.childId, req.title + ' 요청이 거절됐어요.' + (req.reason ? ' 사유: ' + req.reason : ''));
      this.save();
      return { ok: true };
    },

    cancelRequest: function (reqId) {
      var req = this.state.requests.filter(function (r) { return r.id === reqId; })[0];
      if (!req || req.status !== 'pending') return;
      req.status = 'canceled';
      req.decidedAt = nowIso();
      if (req.type === 'mission' && req.missionId) this.setMissionState(req.childId, req.missionId, null);
      this.save();
    },

    /* 하루 모든 미션 승인 보너스 */
    _maybeBonus: function (childId, day) {
      day = day || this.today();
      if (day !== this.today()) return;
      var st = this.missionStates(childId, day), missions = this.missions(childId);
      if (!missions.length) return;
      var all = missions.every(function (m) { return st[m.id] && st[m.id].state === 'done'; });
      if (!all) return;
      var box = this.state.missionStatus[day] && this.state.missionStatus[day][childId];
      if (!box) return;
      var flag = box.__bonus;
      if (flag) return;
      box.__bonus = { state: 'done', at: nowIso() };
      var b = this.state.settings.bonus;
      this.addLedger(childId, { p: b.p, xp: 0, kind: 'bonus', note: '오늘 미션 모두 완료 보너스' });
      this.state.children[childId].game.granted += b.game;
      this.notify(childId, '오늘 미션을 모두 끝냈어요! 보너스 +' + b.p + 'P · 게임시간 +' + b.game + '분');
    },
    bonusGiven: function (childId, day) {
      var d = this.state.missionStatus[day || this.today()];
      return !!(d && d[childId] && d[childId].__bonus);
    },

    notify: function (childId, text) {
      this.state.notifications.unshift({ id: uid('nt'), childId: childId, text: text, at: nowIso(), read: false });
      if (this.state.notifications.length > 80) this.state.notifications.length = 80;
    },
    notifyParent: function (text, opts) {
      var n = { id: uid('nt'), childId: 'parent', text: text, at: nowIso(), read: false };
      if (opts) {
        if (opts.kind) n.kind = opts.kind;
        if (opts.refId) n.refId = opts.refId;
        if (opts.childId) n.forChild = opts.childId;
      }
      this.state.notifications.unshift(n);
      if (this.state.notifications.length > 80) this.state.notifications.length = 80;
      return n;
    },
    parentAlerts: function () {
      return this.state.notifications.filter(function (n) { return n.childId === 'parent'; });
    },
    parentUnread: function () {
      return this.state.notifications.filter(function (n) { return n.childId === 'parent' && !n.read; });
    },
    markParentRead: function () {
      this.state.notifications.forEach(function (n) { if (n.childId === 'parent') n.read = true; });
      this.save({ cloud: false });
    },

    /* ---- 학습지 80% 이상 자동 지급 기록 ----
       승인 대기(pending)가 아니라 status:'auto' 기록으로 남기고, 부모 알림만 보낸다. */
    recordAutoStudy: function (childId, info) {
      var child = this.state.children[childId] || {};
      var percent = Math.round(Number(info.accuracy != null ? info.accuracy : info.percent) || 0);
      var stage = Math.max(1, Math.min(5, Number(info.stage) || 1));
      var stageName = info.stageName || (window.DATA && DATA.stageName ? DATA.stageName(stage) : '');
      var unitName = String(info.unitName || '');
      var subjectName = String(info.subjectName || '');
      var total = Number(info.total) || 0;
      var correct = Number(info.correct) || 0;
      var detail = unitName + ' · ' + stage + '단계 ' + stageName + ' · ' + total + '문제 중 ' + correct + '문제(' + percent + '%)';
      var req = {
        id: uid('req'), childId: childId, type: 'study',
        title: '학습지 완료 · ' + subjectName,
        detail: detail,
        subject: info.subjectId || '', unit: info.unitId || '',
        subjectName: subjectName, unitName: unitName,
        stage: stage, stageName: stageName,
        total: total, correct: correct, accuracy: percent,
        p: Math.max(0, Number(info.p) || 0), xp: Math.max(0, Number(info.xp) || 0),
        d: Math.max(0, Number(info.d) || 0),
        auto: true, status: 'auto', readAt: '',
        createdAt: nowIso(), day: this.today()
      };
      this.state.requests.unshift(req);
      /* 자동 기록은 최근 80건만 남긴다(승인 기록은 그대로) */
      var autos = this.state.requests.filter(function (r) { return r && r.auto; });
      if (autos.length > 80) {
        var keep = {};
        autos.slice(0, 80).forEach(function (r) { keep[r.id] = 1; });
        this.state.requests = this.state.requests.filter(function (r) { return !r.auto || keep[r.id]; });
      }
      var label = child.name || (this.meta(childId) || {}).name || childId;
      this.notifyParent(
        '자동 지급 · ' + label + ' · ' + subjectName + ' 「' + unitName + '」 · ' + stage + '단계 ' + stageName +
        ' · ' + percent + '% · +' + req.p + 'P +' + req.xp + 'XP' + (req.d ? ' +' + req.d + 'D' : '') + ' 자동 지급 (승인 필요 없음)',
        { kind: 'autoStudy', refId: req.id, childId: childId }
      );
      this.save();
      return req;
    },
    autoGrants: function (day) {
      return this.state.requests.filter(function (r) {
        return r && r.auto && r.status === 'auto' && (!day || r.day === day);
      });
    },
    autoUnread: function () {
      return this.autoGrants().filter(function (r) { return !r.readAt; });
    },
    markAutoRead: function () {
      var at = nowIso();
      var n = 0;
      this.state.requests.forEach(function (r) {
        if (r && r.auto && r.status === 'auto' && !r.readAt) { r.readAt = at; n++; }
      });
      this.markParentRead();
      if (n) this.save({ cloud: false });
      return n;
    },

    /* ---- 장착 ---- */
    equip: function (childId, slot, itemId) {
      var c = this.state.children[childId];
      if (!c || c.inventory.indexOf(itemId) < 0) return;
      c.equipped[slot] = itemId;
      this.save();
    },
    unequip: function (childId, slot) {
      var c = this.state.children[childId];
      if (!c) return;
      c.equipped[slot] = '';
      this.save();
    },
    resolveWrong: function (childId, qid, ok) {
      var w = this.state.wrongNotes.filter(function (x) { return x.childId === childId && x.qid === qid; })[0];
      if (!w) return;
      if (ok) { w.resolved = true; w.resolvedAt = nowIso(); }
      else { w.count += 1; w.lastAt = nowIso(); }
      this.save();
    },
    unread: function (childId) {
      return this.state.notifications.filter(function (n) { return n.childId === childId && !n.read; });
    },
    markRead: function (childId) {
      this.state.notifications.forEach(function (n) { if (n.childId === childId) n.read = true; });
      this.save({ cloud: false });
    },

    /* ---- 게임시간 ---- */
    gameUsed: function (childId) {
      var c = this.state.children[childId];
      return c.game.sessions.reduce(function (a, s) { return a + (Number(s.minutes) || 0); }, 0);
    },
    gameLeft: function (childId) {
      var c = this.state.children[childId];
      return Math.max(0, c.game.granted - this.gameUsed(childId));
    },
    gameToday: function (childId) {
      var t = this.today();
      return this.state.children[childId].game.sessions.filter(function (s) { return s.day === t; })
        .reduce(function (a, s) { return a + s.minutes; }, 0);
    },
    gameStart: function (childId) {
      var c = this.state.children[childId];
      if (c.game.running) return c.game.running;
      if (this.gameLeft(childId) <= 0) return null;
      c.game.running = { startAt: nowIso() };
      this.notifyParent(this.meta(childId).label + ' ' + this.meta(childId).name + ' · 게임 시작 (' + this.hhmmNow() + ') · 남은 ' + this.gameLeft(childId) + '분');
      this.save();
      return c.game.running;
    },
    gameStop: function (childId) {
      var c = this.state.children[childId];
      if (!c.game.running) return null;
      var start = new Date(c.game.running.startAt);
      var min = Math.max(1, Math.round((Date.now() - start.getTime()) / 60000));
      var left = this.gameLeft(childId);
      if (min > left) min = Math.max(1, left);
      var sess = { id: uid('gs'), day: this.today(), start: c.game.running.startAt, end: nowIso(), minutes: min, manual: false };
      c.game.sessions.unshift(sess);
      c.game.running = null;
      this.notifyParent(this.meta(childId).label + ' ' + this.meta(childId).name + ' · 게임 종료 (' + min + '분 사용) · 남은 ' + this.gameLeft(childId) + '분');
      this.save();
      return sess;
    },
    gameAddManual: function (childId, minutes, memo) {
      var left = this.gameLeft(childId);
      minutes = clamp(Math.round(Number(minutes) || 0), 1, Math.max(1, left));
      if (left <= 0) return { error: '사용할 수 있는 게임시간이 없어요' };
      var sess = { id: uid('gs'), day: this.today(), start: '', end: '', minutes: minutes, manual: true, memo: memo || '' };
      this.state.children[childId].game.sessions.unshift(sess);
      this.notifyParent(this.meta(childId).label + ' ' + this.meta(childId).name + ' · 게임시간 직접 기록 (' + minutes + '분) · 남은 ' + this.gameLeft(childId) + '분');
      this.save();
      return { session: sess };
    },
    hhmmNow: function () {
      var d = new Date();
      return ('0' + d.getHours()).slice(-2) + ':' + ('0' + d.getMinutes()).slice(-2);
    },

    /* ---- 하루 학습량 (부모가 바꾸면 오늘 화면에 바로 반영) ---- */
    setDailyRate: function (childId, key, value) {
      if (['vocabPerDay', 'hanjaPerDay', 'worksheetPerDay'].indexOf(key) < 0) return { error: '알 수 없는 설정이에요' };
      var max = key === 'worksheetPerDay' ? 20 : key === 'vocabPerDay' ? 30 : 10;
      var n = Math.max(1, Math.min(max, Math.round(Number(value) || 1)));
      this.state.settings[key][childId] = n;
      if (key === 'vocabPerDay') {
        /* 오늘 영단어를 아직 안 끝냈으면 새 개수로 다시 구성 */
        var day = this.today();
        var box = this.state.daily[day] && this.state.daily[day][childId];
        if (box && box.vocab && !box.vocab.done) delete box.vocab;
      }
      if (key === 'hanjaPerDay') {
        var h = this.hjState(childId), d = this.hjDay(childId);
        d.chars = this.hjTodayChars(childId);
      }
      this.save();
      return { value: n };
    },

    /* ---- 영단어 / 한자 ---- */
    vocabToday: function (childId) {
      var s = this.state, day = this.today();
      s.daily[day] = s.daily[day] || {};
      s.daily[day][childId] = s.daily[day][childId] || {};
      var box = s.daily[day][childId];
      if (!box.vocab) {
        var pool = global.DATA.VOCAB[childId];
        var n = s.settings.vocabPerDay[childId] || (childId === 'jihun' ? 10 : 3);
        var pos = s.children[childId].vocab.pos % pool.length;
        var list = [];
        for (var i = 0; i < n; i++) {
          var w = pool[(pos + i) % pool.length];
          list.push({ en: w[0], ko: w[1], lv: w[2] || 1 });
        }
        box.vocab = { words: list, done: false, score: 0 };
      }
      return box.vocab;
    },
    saveVocabResult: function (childId, correct, total) {
      var v = this.vocabToday(childId);
      v.done = true; v.score = correct; v.total = total;
      var pool = global.DATA.VOCAB[childId];
      this.state.children[childId].vocab.pos = (this.state.children[childId].vocab.pos + v.words.length) % pool.length;
      this.save();
    },
    hanjaToday: function (childId) {
      var s = this.state, day = this.today();
      s.daily[day] = s.daily[day] || {};
      s.daily[day][childId] = s.daily[day][childId] || {};
      var box = s.daily[day][childId];
      if (!box.hanja) {
        var pool = global.DATA.HANJA;
        var n = s.settings.hanjaPerDay[childId] || 4;
        var pos = s.children[childId].hanja.pos % pool.length;
        var list = [];
        for (var i = 0; i < n; i++) list.push(pool[(pos + i) % pool.length]);
        box.hanja = { chars: list, done: false, score: 0 };
      }
      return box.hanja;
    },
    saveHanjaResult: function (childId, correct, total) {
      var h = this.hanjaToday(childId);
      h.done = true; h.score = correct; h.total = total;
      var pool = global.DATA.HANJA;
      this.state.children[childId].hanja.pos = (this.state.children[childId].hanja.pos + h.chars.length) % pool.length;
      this.save();
    },

    /* ============================================================
       한자 탐험 — 8급~5급 500자 · 오늘의 한자 · 1·3·7·14일 복습 · 도감 · 모의시험
       ============================================================ */
    hjState: function (childId) {
      var c = this.state.children[childId] || this.state.children.jihun;
      if (!c.hanja2) c.hanja2 = hjDefault();
      return c.hanja2;
    },
    hjRate: function (childId) {
      var n = (this.state.settings.hanjaPerDay && this.state.settings.hanjaPerDay[childId]) || 4;
      return Math.max(1, Math.min(10, Number(n) || 4));
    },
    /* 오늘 배울 한자 — 지금 급수에서 아직 안 배운 글자부터, 모자라면 윗 급수에서 */
    hjTodayChars: function (childId) {
      var h = this.hjState(childId), n = this.hjRate(childId), HJ = global.HJ;
      if (!HJ) return [];
      var out = (HJ.byLevel[h.level] || []).filter(function (c) { return !h.learned[c]; }).slice(0, n);
      if (out.length < n) {
        for (var i = HJ.li(h.level) + 1; i < HJ.levels.length && out.length < n; i++) {
          (HJ.byLevel[HJ.levels[i].k] || []).forEach(function (c) {
            if (out.length < n && !h.learned[c] && out.indexOf(c) < 0) out.push(c);
          });
        }
      }
      return out;
    },
    hjDay: function (childId) {
      var h = this.hjState(childId), day = this.today();
      if (!h.days[day]) {
        h.days[day] = { chars: this.hjTodayChars(childId), learn: 0, quiz: 0, write: 0, review: 0, add: 0, score: 0, total: 0 };
      }
      if (!h.days[day].chars) h.days[day].chars = this.hjTodayChars(childId);
      return h.days[day];
    },
    /* spaced repetition: 배운 날 + 1·3·7·14·30일 */
    HJ_GAP: [1, 3, 7, 14, 30],
    hjDueList: function (childId) {
      var h = this.hjState(childId), day = this.today();
      var base = new Date(day + 'T00:00:00').getTime();
      var list = [];
      Object.keys(h.learned).forEach(function (c) {
        var it = h.learned[c];
        if (!it || !it.last) return;
        var gap = S.HJ_GAP[Math.min(S.HJ_GAP.length - 1, it.box || 0)];
        var due = new Date(it.last + 'T00:00:00').getTime() + gap * 86400000;
        if (due <= base) list.push({ c: c, box: it.box || 0, wrong: (h.wrong || []).indexOf(c) >= 0 });
      });
      list.sort(function (a, b) { return (b.wrong ? 1 : 0) - (a.wrong ? 1 : 0) || (a.box - b.box); });
      return list.slice(0, 20);
    },
    hjQuests: function (childId) {
      var d = this.hjDay(childId);
      var due = this.hjDueList(childId);
      var q = [
        { k: 'learn', ic: '📖', t: '오늘 한자 익히기', ok: !!d.learn, sub: d.chars.length + '자' },
        { k: 'quiz', ic: '🎯', t: '뜻·음 퀴즈', ok: !!d.quiz, sub: d.quiz ? d.score + ' / ' + d.total : '10문제' },
        { k: 'write', ic: '✍️', t: '쓰기 연습', ok: !!d.write, sub: d.write ? '완료' : '1자 이상' },
        { k: 'review', ic: '🔁', t: '복습 퀴즈', ok: !!d.review || !due.length, sub: due.length ? due.length + '자 기다려요' : '오늘은 없어요' },
        { k: 'add', ic: '📚', t: '도감 넣기', ok: !!d.add, sub: d.add ? '완료' : d.chars.length + '자' }
      ];
      var done = q.filter(function (x) { return x.ok; }).length;
      return { list: q, done: done, total: q.length, all: done === q.length };
    },
    hjSave: function (childId) {
      var q = this.hjQuests(childId);
      if (q.all && !this.missionState(childId, 'hanja')) {
        var req = this.requestMission(childId, 'hanja');
        if (req) return req;
      }
      this.save();
      return null;
    },
    hjLearnDone: function (childId) {
      this.hjDay(childId).learn = 1;
      return this.hjSave(childId);
    },
    /* 뜻·음 퀴즈 결과 — 맞힌 한자는 도감 후보, 틀린 한자는 오답에 쌓음 */
    hjQuizSave: function (childId, results) {
      var d = this.hjDay(childId), h = this.hjState(childId);
      var ok = results.filter(function (r) { return r.ok; }).length;
      d.quiz = 1; d.score = ok; d.total = results.length;
      results.forEach(function (r) {
        if (!r.ok) {
          var i = h.wrong.indexOf(r.c);
          if (i < 0) h.wrong.unshift(r.c);
        }
      });
      h.wrong = h.wrong.slice(0, 30);
      return this.hjSave(childId);
    },
    hjWriteDone: function (childId) {
      this.hjDay(childId).write = 1;
      return this.hjSave(childId);
    },
    hjAddDex: function (childId, chars) {
      var h = this.hjState(childId), d = this.hjDay(childId), day = this.today();
      (chars || d.chars).forEach(function (c) {
        var it = h.learned[c];
        if (!it) h.learned[c] = { at: day, box: 0, ok: 0, no: 0, last: day };
        else it.last = it.last || day;
      });
      d.add = 1;
      if (!h.startedAt) h.startedAt = nowIso();
      return this.hjSave(childId);
    },
    hjReviewSave: function (childId, results) {
      var h = this.hjState(childId), d = this.hjDay(childId), day = this.today();
      var ok = results.filter(function (r) { return r.ok; }).length;
      results.forEach(function (r) {
        var it = h.learned[r.c];
        if (!it) return;
        if (r.ok) {
          it.box = Math.min(S.HJ_GAP.length - 1, (it.box || 0) + 1);
          it.ok = (it.ok || 0) + 1;
          var i = h.wrong.indexOf(r.c);
          if (i >= 0) h.wrong.splice(i, 1);
        } else {
          it.box = 0; it.no = (it.no || 0) + 1;
          if (h.wrong.indexOf(r.c) < 0) h.wrong.unshift(r.c);
        }
        it.last = day;
      });
      h.wrong = h.wrong.slice(0, 30);
      h.reviews[day] = { total: results.length, correct: ok, chars: results.map(function (r) { return r.c; }) };
      d.review = 1;
      return this.hjSave(childId);
    },
    hjExamSave: function (childId, res) {
      var h = this.hjState(childId);
      h.exams.unshift({ lv: res.lv, full: !!res.full, total: res.total, correct: res.correct, at: nowIso(), day: this.today() });
      h.exams = h.exams.slice(0, 12);
      this.save();
    },
    hjSetLevel: function (childId, level, goal) {
      var h = this.hjState(childId), HJ = global.HJ;
      if (HJ.li(level) < 0) return;
      h.level = level;
      h.goal = goal && HJ.li(goal) >= HJ.li(level) ? goal : level;
      var d = this.hjDay(childId);
      d.chars = this.hjTodayChars(childId);
      this.save();
    },
    hjDiagSave: function (childId, res) {
      var h = this.hjState(childId);
      h.diag = { level: res.level, score: res.correct, total: res.total, at: nowIso() };
      this.save();
    },
    hjCounts: function (childId) {
      var h = this.hjState(childId), HJ = global.HJ;
      var by = {}, total = 0;
      HJ.levels.forEach(function (lv) { by[lv.k] = 0; });
      Object.keys(h.learned).forEach(function (c) {
        var d = HJ.chars[c];
        if (d && by[HJ.levels[d.l].k] !== undefined) by[HJ.levels[d.l].k]++;
        total++;
      });
      var lv = HJ.level(h.level);
      var cum = 0;
      HJ.levels.forEach(function (l) { if (HJ.li(l.k) <= HJ.li(h.level)) cum += by[l.k]; });
      return {
        by: by, total: total, all: HJ.order.length,
        level: h.level, levelLearned: by[h.level] || 0, levelTotal: lv.neu,
        cum: cum, cumTotal: lv.cum,
        levelPct: Math.round((by[h.level] || 0) / lv.neu * 100),
        allPct: Math.round(total / HJ.order.length * 100)
      };
    },

    /* ---- 학습지 ---- */
    units: function (childId, subjectId) {
      var b = BANK[childId] && BANK[childId][subjectId];
      var list = b ? clone(b.units) : [];
      var custom = (this.state.customQuestions[childId] || {})[subjectId] || {};
      Object.keys(custom).forEach(function (uidKey) {
        var u = custom[uidKey];
        list.push({ id: uidKey, name: u.name, level: 'AI 생성', custom: true, questions: u.questions });
      });
      return list;
    },
    subjects: function (childId) {
      var b = BANK[childId] || {};
      return Object.keys(b).map(function (k) { return { id: k, name: b[k].name, icon: b[k].icon }; });
    },
    findUnit: function (childId, subjectId, unitId) {
      return this.units(childId, subjectId).filter(function (u) { return u.id === unitId; })[0] || null;
    },
    /* ---- 난이도 단계 진행 ---- */
    /* 아이별·단원별 { highRuns: 80% 달성 횟수, stage: 현재 단계 } — 없으면 기존 기록으로 계산 */
    progressOf: function (childId, unitId) {
      if (!this.state.progress || typeof this.state.progress !== 'object') this.state.progress = {};
      var all = this.state.progress;
      var mine = all[childId] || (all[childId] = {});
      var pr = mine[unitId];
      if (!pr || typeof pr !== 'object') {
        var runs = 0;
        (this.state.attempts || []).forEach(function (a) {
          if (a.childId === childId && a.unit === unitId && a.total > 0 && a.correct / a.total >= 0.8) runs++;
        });
        pr = mine[unitId] = { highRuns: runs, stage: Math.min(5, 1 + Math.floor(runs / 3)) };
      }
      if (typeof pr.highRuns !== 'number' || pr.highRuns < 0) pr.highRuns = 0;
      if (typeof pr.stage !== 'number' || pr.stage < 1) pr.stage = 1;
      if (pr.stage > 5) pr.stage = 5;
      return pr;
    },
    unitStage: function (childId, unitId) { return this.progressOf(childId, unitId).stage; },
    /* XP = round(기본XP × (1 + 0.15 × (단계-1)))  — 1단계 15 → 2단계 17 → 3단계 20 … */
    xpForStage: function (childId, stage) {
      var reward = (this.state.settings.studyReward || {})[childId] || { p: 40, xp: 15 };
      var base = Number(reward.xp);
      if (!isFinite(base) || base <= 0) base = 15;
      var st = Math.max(1, Math.min(5, stage || 1));
      return Math.round(base * (1 + 0.15 * (st - 1)));
    },
    /* 80% 이상일 때마다 highRuns +1, 3의 배수가 될 때마다 stage +1 (최대 5) */
    recordHighRun: function (childId, unitId) {
      var pr = this.progressOf(childId, unitId);
      pr.highRuns += 1;
      var up = false;
      if (pr.highRuns % 3 === 0 && pr.stage < 5) { pr.stage += 1; up = true; }
      this.save();
      return { highRuns: pr.highRuns, stage: pr.stage, stageUp: up, prevStage: up ? pr.stage - 1 : pr.stage };
    },
    /* ---- 최근 출제한 문제 (최대 40개) ---- */
    noteRecent: function (qids) {
      var list = Array.isArray(this.state.recentQuiz) ? this.state.recentQuiz : (this.state.recentQuiz = []);
      var merged = (qids || []).filter(Boolean).concat(list);
      var seen = {}, out = [];
      merged.forEach(function (q) { if (!seen[q]) { seen[q] = 1; out.push(q); } });
      this.state.recentQuiz = out.slice(0, 40);
      this.save();
    },
    recentSet: function () {
      var set = {};
      var list = Array.isArray(this.state.recentQuiz) ? this.state.recentQuiz : [];
      list.forEach(function (q) { set[q] = 1; });
      return set;
    },

    recordAttempt: function (childId, subjectId, unitId, answers) {
      var subject = (BANK[childId][subjectId] || {}).name || '학습';
      var unit = this.findUnit(childId, subjectId, unitId);
      var correct = answers.filter(function (a) { return a.ok; }).length;
      var attempt = {
        id: uid('at'), childId: childId, at: nowIso(), day: this.today(),
        subject: subjectId, subjectName: subject, unit: unitId, unitName: unit ? unit.name : '',
        total: answers.length, correct: correct,
        answers: answers.map(function (a) { return { q: a.q, options: a.options, answer: a.answer, chosen: a.chosen, ok: a.ok, explain: a.explain, qid: a.qid, unitName: unit ? unit.name : '', subjectName: subject }; })
      };
      this.state.attempts.unshift(attempt);
      if (this.state.attempts.length > 400) this.state.attempts.length = 400;

      var self = this;
      answers.forEach(function (a) {
        var idx = self.state.wrongNotes.findIndex(function (w) { return w.childId === childId && w.qid === a.qid; });
        if (!a.ok) {
          if (idx >= 0) {
            self.state.wrongNotes[idx].count += 1;
            self.state.wrongNotes[idx].lastAt = nowIso();
            self.state.wrongNotes[idx].resolved = false;
          } else {
            self.state.wrongNotes.unshift({
              id: uid('wn'), childId: childId, qid: a.qid, subject: subjectId, subjectName: subject,
              unit: unitId, unitName: unit ? unit.name : '', q: a.q, options: a.options, answer: a.answer,
              explain: a.explain, chosen: a.chosen, count: 1, firstAt: nowIso(), lastAt: nowIso(), resolved: false
            });
          }
        } else if (idx >= 0) {
          self.state.wrongNotes[idx].resolved = true;
          self.state.wrongNotes[idx].resolvedAt = nowIso();
        }
      });
      this.save();
      return attempt;
    },

    wrongList: function (childId, includeResolved) {
      return this.state.wrongNotes.filter(function (w) {
        return w.childId === childId && (includeResolved || !w.resolved);
      });
    },
    wrongStats: function (childId) {
      var all = this.state.attempts.filter(function (a) { return a.childId === childId; });
      var bySub = {};
      all.forEach(function (a) {
        a.answers.forEach(function (ans) {
          bySub[a.subject] = bySub[a.subject] || { name: a.subjectName, total: 0, ok: 0 };
          bySub[a.subject].total++;
          if (ans.ok) bySub[a.subject].ok++;
        });
      });
      var subjectStats = Object.keys(bySub).map(function (k) {
        var x = bySub[k];
        return { subject: k, name: x.name, total: x.total, ok: x.ok, pct: x.total ? Math.round(x.ok / x.total * 100) : 0 };
      }).sort(function (a, b) { return a.pct - b.pct; });

      var byUnit = {};
      this.state.wrongNotes.filter(function (w) { return w.childId === childId && !w.resolved; }).forEach(function (w) {
        var key = w.subject + '|' + w.unit;
        byUnit[key] = byUnit[key] || { subject: w.subject, subjectName: w.subjectName, unit: w.unit, unitName: w.unitName, count: 0, total: 0 };
        byUnit[key].count += w.count;
        byUnit[key].total += 1;
      });
      var top = Object.keys(byUnit).map(function (k) { return byUnit[k]; }).sort(function (a, b) { return b.count - a.count; }).slice(0, 3);

      var total = 0, ok = 0;
      all.forEach(function (a) { total += a.total; ok += a.correct; });
      return {
        attempts: all.length, totalQ: total, correctQ: ok,
        pct: total ? Math.round(ok / total * 100) : 0,
        subjectStats: subjectStats, topUnits: top,
        wrongCount: this.wrongList(childId).length
      };
    },

    /* ---- 미션 달성률 (요일별) ---- */
    weekStats: function (childId) {
      var days = [];
      var now = new Date();
      var dow = now.getDay(); /* 0 일 */
      var monday = new Date(now); monday.setDate(now.getDate() - ((dow + 6) % 7));
      var missions = this.missions(childId);
      for (var i = 0; i < 7; i++) {
        var d = new Date(monday); d.setDate(monday.getDate() + i);
        var key = dayStr(d);
        var st = this.missionStates(childId, key);
        var done = 0;
        missions.forEach(function (m) { if (st[m.id] && st[m.id].state === 'done') done++; });
        days.push({ day: key, label: ['일', '월', '화', '수', '목', '금', '토'][d.getDay()], done: done, total: missions.length, future: d > now });
      }
      var doneSum = days.reduce(function (a, d) { return a + d.done; }, 0);
      var totalSum = missions.length * (dow === 0 ? 7 : dow);
      return { days: days, done: doneSum, total: totalSum, pct: totalSum ? Math.round(doneSum / totalSum * 100) : 0 };
    },

    weekPoints: function (childId) {
      var from = new Date(); from.setDate(from.getDate() - 6); from.setHours(0, 0, 0, 0);
      var p = 0, xp = 0;
      this.state.ledger.forEach(function (t) {
        if (t.childId === childId && new Date(t.at) >= from) { p += t.p; xp += t.xp; }
      });
      return { p: p, xp: xp };
    },

    streak: function (childId) {
      var n = 0, d = new Date();
      for (var i = 0; i < 60; i++) {
        var key = dayStr(d);
        var st = this.missionStates(childId, key);
        var missions = this.missions(childId);
        var done = missions.filter(function (m) { return st[m.id] && st[m.id].state === 'done'; }).length;
        if (missions.length && done === missions.length) n++;
        else if (i > 0) break;
        d.setDate(d.getDate() - 1);
      }
      return n;
    },

    /* ---- 루틴 ---- */
    routine: function (childId, dow) {
      var r = this.state.routines[childId] || {};
      return r[dow] || [];
    },

    /* ---- 학기 중 시간표 ----
       예전 저장본에는 semester가 없을 수 있어 읽을 때도 한 번 더 채워 줌 */
    semester: function (childId, dow) {
      if (!this.state.semester || typeof this.state.semester !== 'object') this.state.semester = {};
      if (!this.state.semester[childId] || typeof this.state.semester[childId] !== 'object') this.state.semester[childId] = {};
      var arr = this.state.semester[childId][dow];
      if (!Array.isArray(arr)) {
        arr = clone((global.DATA.SEMESTER[childId] || {})[dow] || []);
        this.state.semester[childId][dow] = arr;
      }
      return arr;
    },

    /* ---- 교재 ---- */
    books: function (childId) { return this.state.textbooks[childId] || []; },
    addBook: function (childId, data) {
      var title = String(data.title || '').trim();
      if (!title) return { error: '교재 이름을 적어 주세요' };
      if (title.length > 30) return { error: '교재 이름은 30자까지 가능해요' };
      var total = Math.max(1, Math.min(9999, Math.round(Number(data.total) || 1)));
      var cur = Math.max(0, Math.min(total, Math.round(Number(data.cur) || 0)));
      this.state.textbooks[childId] = this.state.textbooks[childId] || [];
      this.state.textbooks[childId].push({
        id: uid('bk'), title: title,
        subject: String(data.subject || '기타').trim().slice(0, 10),
        unit: String(data.unit || '').trim().slice(0, 40),
        cur: cur, total: total,
        unitLabel: ['쪽', '강', 'Unit', '장'].indexOf(data.unitLabel) >= 0 ? data.unitLabel : '쪽',
        updatedAt: nowIso()
      });
      this.save();
      return { count: this.state.textbooks[childId].length };
    },
    deleteBook: function (childId, i) {
      var list = this.state.textbooks[childId] || [];
      if (i < 0 || i >= list.length) return { error: '교재를 찾지 못했어요' };
      var removed = list.splice(i, 1)[0];
      this.save();
      return { book: removed };
    },

    /* ---- 백업 ---- */
    exportJson: function () { return JSON.stringify(this.state, null, 2); },
    importJson: function (text) {
      var data = JSON.parse(text);
      if (!data || !data.children || !data.missions) throw new Error('플래너 백업 파일이 아니에요');
      this.state = this.migrate(data);
      this.save();
      return true;
    }
  };

  /* ============================================================
     클라우드 동기화 (기본 내장 · Firebase Firestore)
     — 앱을 열면 자동으로 families/{가족 코드}에 연결하고,
       로그인만 하면 어느 기기든 같은 기록을 실시간으로 봅니다.
     ============================================================ */
  var cloud = {
    status: 'off', message: '', app: null, db: null, fs: null, ref: null, unsub: null,
    timer: null, applying: false, ready: false, code: DEFAULT_FAMILY_CODE,
    lastSyncAt: '', errorCode: '',

    setStatus: function (st, msg, code) {
      cloud.status = st;
      cloud.message = msg || '';
      if (code !== undefined) cloud.errorCode = code || '';
      if (global.KP_CLOUD_STATUS) global.KP_CLOUD_STATUS(st, msg || '');
    },

    friendly: function (msg, cause) {
      var e = new Error(msg);
      e.friendly = true;
      if (cause && cause.code) e.code = cause.code;
      return e;
    },

    /* ---- 지금 쓰는 설정 (내장 기본값 + 사용자가 바꾼 값) ---- */
    setting: function () {
      return (S.state && S.state.settings && S.state.settings.firebase) || {};
    },
    isOff: function () { return cloud.setting().off === true; },
    baseConfig: function () {
      var c = cloud.setting().config;
      if (c && c.apiKey && c.projectId) return c;
      return DEFAULT_FIREBASE_CONFIG;
    },
    baseCode: function () {
      var code = String(cloud.setting().code || '').trim();
      return code || DEFAULT_FAMILY_CODE;
    },
    usingDefaultConfig: function () {
      var c = cloud.setting().config;
      return !(c && c.apiKey && c.projectId);
    },
    usingDefaultCode: function () { return !String(cloud.setting().code || '').trim(); },

    describeError: function (err) {
      var code = (err && err.code) || '', msg = (err && err.message) || '';
      var all = code + ' ' + msg;
      if (/permission-denied|insufficient/i.test(all)) {
        return 'Firestore 보안 규칙에서 families/' + cloud.code + ' 접근이 막혀 있어요. 아래 규칙을 콘솔에 게시해 주세요.';
      }
      if (/unavailable|offline|network|failed to fetch|timeout/i.test(all)) return '인터넷 연결을 확인해 주세요.';
      if (/not-found|NOT_FOUND/i.test(all)) return 'Firestore 데이터베이스가 아직 만들어지지 않았어요.';
      if (/api-key|invalid-api-key|API key/i.test(all)) return 'firebaseConfig의 apiKey가 올바르지 않아요.';
      return '연결 오류: ' + (code || msg || '알 수 없음');
    },

    /* ---- SDK 불러오기 · DB 열기 ---- */
    openDb: function (cfg) {
      var CDN = 'https://www.gstatic.com/firebasejs/10.12.2';
      var imp = new Function('u', 'return import(u);');
      return Promise.all([imp(CDN + '/firebase-app.js'), imp(CDN + '/firebase-firestore.js')])
        .then(function (mods) {
          var appMod = mods[0], fs = mods[1];
          var name = 'kids-' + (cfg.projectId || 'app');
          var app;
          try { app = appMod.getApp(name); } catch (e) { app = appMod.initializeApp(cfg, name); }
          var db = fs.getFirestore(app);
          return { app: app, appMod: appMod, fs: fs, db: db };
        });
    },

    payload: function () {
      var s = clone(S.state);
      /* Gemini API 키는 이 기기에만 — 서버에는 올리지 않음 */
      if (s.settings && s.settings.gemini) s.settings.gemini.key = '';
      return {
        state: s,
        updatedAt: S.state.meta.updatedAt,
        deviceId: S.state.meta.deviceId,
        at: new Date().toISOString(),
        app: 'kids-planner',
        v: 2
      };
    },

    /* ---- 자동 연결 ---- */
    connect: function (opts) {
      if (cloud.isOff()) {
        cloud.setStatus('off', '자동 동기화가 꺼져 있어요');
        return;
      }
      var cfg = cloud.baseConfig();
      var code = cloud.baseCode();
      if (!cfg || !cfg.projectId) {
        cloud.setStatus('error', 'Firebase 설정이 없어요');
        return;
      }
      if (cloud.ref && cloud.code === code && cloud.status === 'on' && !(opts && opts.force)) return;
      if (cloud.ref && cloud.code === code && cloud.status === 'connecting' && !(opts && opts.force)) return;
      cloud.code = code;
      cloud.setStatus('connecting', '연결하는 중…');
      cloud.openDb(cfg).then(function (m) {
        var ref = m.fs.doc(m.db, 'families', code);
        cloud.app = m.app; cloud.db = m.db; cloud.fs = m.fs; cloud.ref = ref;
        if (cloud.unsub) { try { cloud.unsub(); } catch (e) { /* noop */ } }
        cloud.unsub = m.fs.onSnapshot(ref, function (snap) {
          if (snap && snap.metadata && snap.metadata.hasPendingWrites) return; /* 내가 방금 올린 값 */
          var first = !cloud.ready;
          cloud.ready = true;
          var data = (snap && snap.exists()) ? snap.data() : null;
          if (!data || !data.state) {
            cloud.setStatus('on', '자동 연결됨 · 이 기기 기록을 올리는 중');
            /* 계정을 하나도 안 만든 빈 기기(새 폰·회사 PC 등)가 먼저 열었다고
               빈 기록을 올려 다른 기기의 가족 기록을 덮어쓰지 않게 함 */
            if (first && S.accountsMissing().length < 3) cloud.push({ delay: 300 });
            return;
          }
          if (data.deviceId === S.state.meta.deviceId) {
            cloud.lastSyncAt = nowIso();
            cloud.setStatus('on', '자동 연결됨');
            return;
          }
          /* 이 기기에 기록이 없는 새 기기 → 서버 기록을 그대로 받아옴 */
          if (S.fresh) { cloud.applyRemote(data.state, code); return; }
          if (!data.updatedAt || data.updatedAt <= S.state.meta.updatedAt) {
            cloud.lastSyncAt = nowIso();
            cloud.setStatus('on', '자동 연결됨');
            if (first) cloud.push({ delay: 300 });
            return;
          }
          if (cloud.applying) return;
          cloud.applyRemote(data.state, code);
        }, function (err) {
          cloud.ready = true;
          cloud.setStatus('error', cloud.describeError(err), (err && err.code) || '');
        });
        cloud.push({ delay: 1500 }); /* 첫 스냅숏을 기다렸다가 올림(다른 기기 기록 덮어쓰기 방지) */
      }).catch(function (err) {
        cloud.setStatus('error', '연결 실패: ' + ((err && err.message) || 'SDK를 불러오지 못했어요'), (err && err.code) || '');
      });
    },

    /* ---- 서버에 올리기 ---- */
    push: function (opts) {
      if (cloud.isOff() || !cloud.ref || !cloud.fs) return;
      if (cloud.applying) return;
      if (S.fresh) return; /* 빈 새 기기가 서버 기록을 지우지 않도록 */
      clearTimeout(cloud.timer);
      var delay = (opts && opts.delay != null) ? opts.delay : 900;
      cloud.timer = setTimeout(function () {
        if (!cloud.ref) return;
        try {
          cloud.fs.setDoc(cloud.ref, cloud.payload()).then(function () {
            cloud.lastSyncAt = nowIso();
            if (cloud.status !== 'on') cloud.setStatus('on', '자동 연결됨');
          }).catch(function (err) {
            cloud.setStatus('error', cloud.describeError(err), (err && err.code) || '');
          });
        } catch (e) { /* noop */ }
      }, delay);
    },

    /* 지금 바로 올리기 (설정 화면 버튼) */
    syncNow: function () {
      if (cloud.isOff()) return Promise.reject(new Error('자동 동기화가 꺼져 있어요. 아래에서 다시 켜 주세요.'));
      var code = cloud.baseCode();
      if (!cloud.ref || !cloud.fs || cloud.code !== code) {
        cloud.connect({ force: true });
        return Promise.resolve({ connecting: true });
      }
      clearTimeout(cloud.timer);
      cloud.setStatus('connecting', '지금 동기화하는 중…');
      return cloud.fs.setDoc(cloud.ref, cloud.payload()).then(function () {
        cloud.lastSyncAt = nowIso();
        cloud.setStatus('on', '자동 연결됨');
        return { ok: true, at: cloud.lastSyncAt };
      }).catch(function (err) {
        cloud.setStatus('error', cloud.describeError(err), (err && err.code) || '');
        throw new Error(cloud.describeError(err));
      });
    },

    /* ---- 설정값 읽기 ---- */
    parseConfig: function (text) {
      if (!text || !String(text).trim()) return null;
      var t = String(text).trim();
      var m = t.match(/\{[\s\S]*\}/);
      if (!m) return null;
      try {
        /* 따옴표 없는 키 허용 */
        var body = m[0].replace(/([{,]\s*)([A-Za-z0-9_]+)\s*:/g, '$1"$2":');
        var obj = JSON.parse(body);
        return obj;
      } catch (e) { return null; }
    },

    /* ---- 서버에서 한 번 읽기 ---- */
    fetchFamilyDoc: function (cfg, code) {
      var work = cloud.openDb(cfg).then(function (m) {
        var ref = m.fs.doc(m.db, 'families', code);
        return m.fs.getDoc(ref).then(function (snap) {
          if (!snap || !snap.exists()) return null;
          var data = snap.data() || null;
          if (!data || !data.state) return null;
          return data;
        });
      });
      var limit = new Promise(function (_, reject) {
        setTimeout(function () {
          reject(cloud.friendly('불러오기가 오래 걸려요. 인터넷 연결을 확인해 주세요.'));
        }, 12000);
      });
      return Promise.race([work, limit]).catch(function (err) {
        if (err && err.friendly) throw err;
        throw cloud.friendly(cloud.describeError(err), err);
      });
    },

    fetchFamily: function (cfg, code) {
      return cloud.fetchFamilyDoc(cfg, code).then(function (doc) {
        if (!doc) throw cloud.friendly('이 가족 코드로 저장된 데이터가 없어요. 코드를 확인해 주세요.');
        if (!doc.state || !doc.state.children || !doc.state.accounts) {
          throw cloud.friendly('가족 데이터 형식이 아니에요. 부모 기기에서 한 번 열어 동기화를 켜 주세요.');
        }
        return doc.state;
      });
    },

    /* 이 기기에 계정이 없을 때: 서버에 가족 기록이 있는지 확인 */
    probeFamily: function () {
      if (cloud.isOff()) return Promise.resolve({ ok: false, off: true, exists: false });
      var code = cloud.baseCode();
      return cloud.fetchFamilyDoc(cloud.baseConfig(), code).then(function (doc) {
        var st = doc && doc.state ? doc.state : null;
        var count = 0;
        if (st && st.accounts) count = ['parent', 'jihun', 'daon'].filter(function (w) { return !!st.accounts[w]; }).length;
        return { ok: true, exists: !!doc, accounts: count, code: code };
      });
    },

    /* ---- 서버 기록을 이 기기에 반영 ---- */
    applyRemote: function (remoteState, code) {
      cloud.applying = true;
      try {
        var keepUi = S.state.ui;
        var dev = S.state.meta.deviceId;
        var cur = cloud.setting();
        var localGem = S.state.settings.gemini;
        var next = S.migrate(clone(remoteState));
        next.meta = next.meta || {};
        next.meta.deviceId = dev;
        if (localGem) next.settings.gemini = localGem; /* 내 Gemini 키는 그대로 */
        next.ui = {
          childId: (keepUi && keepUi.childId) || next.ui.childId || 'jihun',
          view: (keepUi && keepUi.view) || 'home',
          day: dayStr()
        };
        next.settings.firebase = {
          config: cur.config || null,
          code: code || cloud.code || DEFAULT_FAMILY_CODE,
          enabled: true, auto: true, off: false,
          lastSyncAt: nowIso()
        };
        S.state = next;
        S.save({ cloud: false });
        cloud.code = code || cloud.code;
        cloud.lastSyncAt = nowIso();
        cloud.setStatus('on', '자동 연결됨');
      } catch (e) { /* 형식이 다르면 무시 */ }
      cloud.applying = false;
      if (global.KP_CLOUD_APPLIED) global.KP_CLOUD_APPLIED();
    },

    /* 로그인할 때 서버 기록을 이 기기로 가져오기 (기기 ID는 유지) */
    adopt: function (remoteState, code, cfg) {
      var keepUi = S.state.ui;
      var dev = S.state.meta ? S.state.meta.deviceId : uid('dev');
      var cur = cloud.setting();
      var localGem = S.state.settings.gemini;
      var next = S.migrate(clone(remoteState));
      next.meta = next.meta || {};
      next.meta.deviceId = dev;
      next.meta.updatedAt = nowIso();
      if (localGem) next.settings.gemini = localGem; /* 내 Gemini 키는 그대로 */
      next.ui = {
        childId: (keepUi && keepUi.childId) || next.ui.childId || 'jihun',
        view: 'home',
        day: dayStr()
      };
      next.settings.firebase = {
        config: cfg || cur.config || null,
        code: code || cloud.baseCode(),
        enabled: true, auto: true, off: false,
        lastSyncAt: nowIso()
      };
      S.state = next;
      S.save({ cloud: false });
      cloud.code = code || cloud.code;
      cloud.lastSyncAt = nowIso();
      return next;
    },

    /* 새 기기에서 아이디·비밀번호로 서버 가족 계정 확인 → 로컬 반영
       opts.requireNewer: 이 기기에 같은 아이디가 있는데 비밀번호가 다를 때는
       서버 기록이 이 기기보다 최신일 때만 인정(방금 바꾼 비밀번호를 옛 서버 사본이 되돌리지 않도록) */
    loginRemote: function (id, pw, opts) {
      var code = cloud.baseCode();
      var want = String(id || '').trim().toLowerCase();
      return cloud.fetchFamilyDoc(cloud.baseConfig(), code).then(function (doc) {
        if (!doc || !doc.state) {
          throw cloud.friendly('서버에 이 가족 기록이 아직 없어요. 부모 기기에서 앱을 한 번 열어 주세요.');
        }
        if (opts && opts.requireNewer && doc.updatedAt && doc.updatedAt <= S.state.meta.updatedAt) {
          throw cloud.friendly('아이디 또는 비밀번호가 맞지 않아요.');
        }
        var remote = doc.state;
        var accs = remote.accounts || {};
        var who = null;
        ['parent', 'jihun', 'daon'].forEach(function (w) {
          var a = accs[w];
          if (a && String(a.id || '').trim().toLowerCase() === want) who = w;
        });
        if (!who) throw cloud.friendly('아이디 또는 비밀번호가 맞지 않아요.');
        return hashText(pw).then(function (h) {
          if (!accs[who] || String(accs[who].pw || '') !== h) {
            throw cloud.friendly('아이디 또는 비밀번호가 맞지 않아요.');
          }
          cloud.adopt(remote, code, null);
          return { role: who, code: code };
        });
      });
    },

    /* 다른 기기 데이터 불러오기 (설정값 없이도 기본 내장 설정 사용) */
    pullOnce: function (code, cfgText) {
      var cfg = cloud.parseConfig(cfgText) || cloud.baseConfig();
      if (!cfg || !cfg.projectId) {
        return Promise.reject(new Error('firebaseConfig를 읽지 못했어요. Firebase 콘솔 설정을 통째로 붙여넣거나, 칸을 비워 기본 설정을 쓰세요.'));
      }
      code = String(code || '').trim() || cloud.baseCode();
      return cloud.fetchFamily(cfg, code).then(function (remote) {
        cloud.adopt(remote, code, cloud.parseConfig(cfgText) ? cfg : null);
        var have = ['parent', 'jihun', 'daon'].filter(function (w) { return S.account(w); });
        return { accounts: have.length };
      });
    },

    /* Firestore 보안 규칙 (설정 화면에 그대로 보여 주고 복사) */
    rulesText: function (code) {
      var c = String(code || cloud.baseCode()).replace(/'/g, '');
      return [
        "rules_version = '2';",
        'service cloud.firestore {',
        '  match /databases/{database}/documents {',
        '    // 우리 아이 플래너 가족 기록',
        '    match /families/{code} {',
        "      allow read, write: if code == '" + c + "';",
        '    }',
        '    // 소소가계부 기록',
        '    match /ledgers/{docId} {',
        "      allow read, write: if docId == 'soso-home';",
        '    }',
        '    match /{document=**} {',
        '      allow read, write: if false;',
        '    }',
        '  }',
        '}'
      ].join('\n');
    }
  };

  S.hashText = hashText;
  S.pushCloud = cloud.push;
  S.cloud = cloud;
  S.dayStr = dayStr;
  S.uid = uid;
  S.won = won;

  global.Store = S;
})(window);
