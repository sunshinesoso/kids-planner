/* ============================================================
   우리 아이 플래너 — 저장소 & 규칙(포인트/승인/학습 기록)
   ============================================================ */
(function (global) {
  'use strict';

  var KEY = 'kidsPlanner.v1';
  var BANK = global.DATA.BANK;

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
  function defaultChild(id) {
    return {
      id: id, p: 0, xp: 0, level: 1,
      inventory: [], equipped: { hat: '', weapon: '', armor: '', cape: '', pet: '' },
      game: { granted: 0, sessions: [], running: null },
      vocab: { pos: 0 }, hanja: { pos: 0 },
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
      shop: clone(global.DATA.SHOP),
      textbooks: clone(global.DATA.TEXTBOOKS),
      daily: {},
      attempts: [],
      wrongNotes: [],
      notifications: [],
      customQuestions: {},
      settings: {
        gemini: { key: '', model: 'gemini-3.5-flash-lite' },
        firebase: { config: null, code: '', enabled: false },
        studyReward: { jihun: { p: 50, xp: 20 }, daon: { p: 40, xp: 15 } },
        bonus: { p: 100, game: 30 },
        vocabPerDay: { jihun: 10, daon: 3 },
        hanjaPerDay: { jihun: 5, daon: 3 }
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
        if (!s.children[id].game) s.children[id].game = d.game;
      });
      /* 기존 가족 공용 계정 → 부모 계정으로 이어받기(첫째·둘째 계정은 따로 설정) */
      if (!s.accounts || typeof s.accounts !== 'object') s.accounts = { parent: null, jihun: null, daon: null };
      ['parent', 'jihun', 'daon'].forEach(function (k) { if (s.accounts[k] === undefined) s.accounts[k] = null; });
      if (!s.accounts.parent && s.family && s.family.id && s.family.pw) {
        s.accounts.parent = { id: s.family.id, pw: s.family.pw, role: 'parent' };
      }
      s.v = 2;
      if (!s.settings.gemini) s.settings.gemini = base.settings.gemini;
      if (!s.settings.firebase) s.settings.firebase = base.settings.firebase;
      if (!s.settings.studyReward) s.settings.studyReward = base.settings.studyReward;
      if (!s.settings.bonus) s.settings.bonus = base.settings.bonus;
      if (!s.settings.vocabPerDay) s.settings.vocabPerDay = base.settings.vocabPerDay;
      if (!s.settings.hanjaPerDay) s.settings.hanjaPerDay = base.settings.hanjaPerDay;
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
      try { global.localStorage.setItem(KEY, JSON.stringify(this.state)); } catch (e) { /* 용량 초과 등 */ }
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
        p: entry.p || 0, xp: entry.xp || 0,
        kind: entry.kind || 'etc', note: entry.note || '', refId: entry.refId || ''
      };
      child.p = Math.max(0, child.p + row.p);
      if (row.xp) this.addXp(child, row.xp);
      this.state.ledger.unshift(row);
      return row;
    },

    /* ---- 미션 ---- */
    missions: function (childId) { return this.state.missions[childId] || []; },
    mission: function (childId, mid) {
      return this.missions(childId).filter(function (m) { return m.id === mid; })[0] || null;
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

    requestMission: function (childId, mid) {
      var s = this.state, m = this.mission(childId, mid);
      if (!m) return null;
      var cur = this.missionState(childId, mid);
      if (cur) return null;
      var req = {
        id: uid('req'), childId: childId, type: 'mission', missionId: mid,
        title: m.title + ' 완료', detail: m.target + ' · 승인하면 포인트가 지급돼요',
        p: Number(m.p) || 0, xp: Number(m.xp) || 0,
        status: 'pending', createdAt: nowIso(), day: this.today()
      };
      s.requests.unshift(req);
      this.setMissionState(childId, mid, 'pending', { requestId: req.id });
      this.save();
      return req;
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
      var req = {
        id: uid('req'), childId: childId, type: 'study',
        title: '학습지 완료 · ' + info.subjectName,
        detail: info.unitName + ' · ' + info.total + '문제 중 ' + info.correct + '문제 정답',
        p: reward.p, xp: reward.xp,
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
      this.notify(req.childId, req.title + ' 요청이 승인됐어요! +' + (req.type === 'shop' ? '-' + won(req.cost) + 'P' : won(req.p) + 'P · +' + req.xp + 'XP'));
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
    notifyParent: function (text) {
      this.state.notifications.unshift({ id: uid('nt'), childId: 'parent', text: text, at: nowIso(), read: false });
      if (this.state.notifications.length > 80) this.state.notifications.length = 80;
    },
    parentAlerts: function () {
      return this.state.notifications.filter(function (n) { return n.childId === 'parent'; });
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

    /* ---- 교재 ---- */
    books: function (childId) { return this.state.textbooks[childId] || []; },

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
     클라우드 동기화 (선택 · Firebase Firestore)
     ============================================================ */
  var cloud = {
    status: 'off', message: '사용 안 함', app: null, db: null || null, unsub: null, timer: null, applying: false,

    setStatus: function (st, msg) {
      cloud.status = st;
      cloud.message = msg || '';
      if (global.KP_CLOUD_STATUS) global.KP_CLOUD_STATUS(st, msg);
    },

    parseConfig: function (text) {
      if (!text || !text.trim()) return null;
      var t = text.trim();
      var m = t.match(/\{[\s\S]*\}/);
      if (!m) return null;
      try {
        /* 따옴표 없는 키 허용 */
        var body = m[0].replace(/([{,]\s*)([A-Za-z0-9_]+)\s*:/g, '$1"$2":');
        var obj = JSON.parse(body);
        return obj;
      } catch (e) { return null; }
    },

    connect: function () {
      var cfg = S.state.settings.firebase;
      if (!cfg.enabled || !cfg.config || !cfg.code) {
        cloud.setStatus('off', '사용 안 함');
        return;
      }
      cloud.setStatus('connecting', '연결하는 중…');
      var CDN = 'https://www.gstatic.com/firebasejs/10.12.2';
      var imp = new Function('u', 'return import(u);');
      Promise.all([imp(CDN + '/firebase-app.js'), imp(CDN + '/firebase-firestore.js')])
        .then(function (mods) {
          var appMod = mods[0], fs = mods[1];
          var name = 'kids-' + (cfg.config.projectId || 'app');
          var app;
          try { app = appMod.getApp(name); } catch (e) { app = appMod.initializeApp(cfg.config, name); }
          var db = fs.getFirestore(app);
          var ref = fs.doc(db, 'families', cfg.code);
          cloud.app = app; cloud.db = db; cloud.ref = ref; cloud.fs = fs;
          cloud.setStatus('on', '동기화 중');
          if (cloud.unsub) cloud.unsub();
          cloud.unsub = fs.onSnapshot(ref, function (snap) {
            if (!snap.exists()) { cloud.push(); return; }
            var data = snap.data();
            if (!data || !data.state) return;
            if (snap.metadata && snap.metadata.hasPendingWrites) return;
            if (data.deviceId === S.state.meta.deviceId) return;
            if (!data.updatedAt || data.updatedAt <= S.state.meta.updatedAt) return;
            if (cloud.applying) return;
            cloud.applying = true;
            var keepUi = S.state.ui;
            S.state = S.migrate(data.state);
            S.state.ui = keepUi;
            S.save({ cloud: false });
            cloud.applying = false;
            if (global.KP_CLOUD_APPLIED) global.KP_CLOUD_APPLIED();
          }, function (err) {
            cloud.setStatus('error', (err && err.code) || '연결 오류');
          });
          cloud.push();
        })
        .catch(function (err) {
          cloud.setStatus('error', '연결 실패: ' + ((err && err.message) || 'SDK를 불러오지 못했어요'));
        });
    },

    push: function () {
      var cfg = S.state.settings.firebase;
      if (!cfg.enabled || !cloud.ref) return;
      if (cloud.applying) return;
      clearTimeout(cloud.timer);
      cloud.timer = setTimeout(function () {
        if (!cloud.ref) return;
        try {
          cloud.fs.setDoc(cloud.ref, {
            state: S.state, updatedAt: S.state.meta.updatedAt, deviceId: S.state.meta.deviceId, at: new Date().toISOString()
          }).catch(function (err) { cloud.setStatus('error', (err && err.code) || '저장 실패'); });
        } catch (e) { /* noop */ }
      }, 1200);
    },

    /* 다른 기기에서 처음 열 때: Firestore에서 가족 데이터를 한 번 읽어 옴 */
    fetchFamily: function (cfg, code) {
      function friendly(msg) { var e = new Error(msg); e.friendly = true; return e; }
      var CDN = 'https://www.gstatic.com/firebasejs/10.12.2';
      var imp = new Function('u', 'return import(u);');
      var work = Promise.all([imp(CDN + '/firebase-app.js'), imp(CDN + '/firebase-firestore.js')])
        .then(function (mods) {
          var appMod = mods[0], fs = mods[1];
          var name = 'kids-' + (cfg.projectId || 'app');
          var app;
          try { app = appMod.getApp(name); } catch (e) { app = appMod.initializeApp(cfg, name); }
          var db = fs.getFirestore(app);
          var ref = fs.doc(db, 'families', code);
          cloud.app = app; cloud.db = db; cloud.ref = ref; cloud.fs = fs;
          return fs.getDoc(ref).then(function (snap) {
            if (!snap.exists()) throw friendly('이 가족 코드로 저장된 데이터가 없어요. 코드를 확인해 주세요.');
            var data = snap.data();
            if (!data || !data.state || !data.state.children || !data.state.accounts) {
              throw friendly('가족 데이터 형식이 아니에요. 부모 기기에서 동기화를 켜 두었는지 확인해 주세요.');
            }
            return data.state;
          });
        })
        .catch(function (err) {
          if (err && err.friendly) throw err;
          throw friendly('Firebase에서 불러오지 못했어요. firebaseConfig·가족 코드·인터넷 연결을 확인해 주세요.');
        });
      /* 응답이 없을 때 무한 대기하지 않도록 15초 제한 */
      var limit = new Promise(function (_, reject) {
        setTimeout(function () {
          reject(friendly('불러오기가 오래 걸려요. 인터넷 연결과 firebaseConfig를 확인하고 다시 시도해 주세요.'));
        }, 15000);
      });
      return Promise.race([work, limit]);
    },

    pullOnce: function (code, cfgText) {
      var cfg = cloud.parseConfig(cfgText);
      if (!cfg) return Promise.reject(new Error('firebaseConfig를 읽지 못했어요. Firebase 콘솔에서 통째로 복사해 붙여넣어 주세요.'));
      if (!cfg.projectId) return Promise.reject(new Error('firebaseConfig에 projectId가 없어요. 콘솔의 설정을 통째로 붙여넣어 주세요.'));
      code = String(code || '').trim();
      if (!code) return Promise.reject(new Error('가족 코드를 적어 주세요.'));
      return cloud.fetchFamily(cfg, code).then(function (remote) {
        var localDevice = S.state.meta.deviceId;
        var keep = S.state.ui;
        S.state = S.migrate(remote);
        S.state.meta.deviceId = localDevice;
        S.state.ui = { childId: (keep && keep.childId) || 'jihun', view: 'home', day: dayStr() };
        S.state.settings.firebase = { config: cfg, code: code, enabled: true };
        S.save({ cloud: false });
        var have = ['parent', 'jihun', 'daon'].filter(function (w) { return S.account(w); });
        return { accounts: have.length };
      });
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
