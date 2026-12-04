/* ============================================================
   공통 UI 도우미 — 화면 조각, 토스트, 모달
   ============================================================ */
(function (global) {
  'use strict';
  var S = global.Store;
  var KP = global.KP = global.KP || {};

  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  function pct(a, b) { return b ? Math.round(a / b * 100) : 0; }
  function won(n) { return Number(n || 0).toLocaleString('ko-KR'); }

  /* ---------------- 분수 표기 ----------------
     7/8 → 분자가 위, 분모가 아래인 세로 분수로 보여 줌.
     아이들이 / 로 쓴 분수를 읽지 못해서 화면에서는 항상 이 모양으로 그린다.
     1과 7/8 · 1 1/2 같은 대분수는 자연수 옆에 분수를 붙여 보여 줌.
     날짜(2026/12/4, 12/4일, 12월/4)처럼 분수가 아닌 표기는 건드리지 않는다. */
  var MATH_RE = /(\d+)\s*과\s*(\d+)\s*\/\s*(\d+)|(\d+)[ \u00a0](\d+)\s*\/\s*(\d+)|(\d+)\s*\/\s*(\d+)/g;
  function fracSpan(num, den, label) {
    return '<span class="frac" role="math" aria-label="' + esc(label) + '">' +
      '<span class="fnum">' + esc(num) + '</span><span class="fden">' + esc(den) + '</span></span>';
  }
  function looksLikeDate(s, start) {
    var rest = s.slice(start);
    if (/^\d{1,4}\s*\/\s*\d{1,2}\s*\/\s*\d{1,2}/.test(rest)) return true;   /* 2026/12/4 */
    if (/^\d{4}\s*\/\s*\d{1,2}/.test(rest)) return true;                     /* 2026/12 */
    var tok = rest.match(/^\d+\s*\/\s*\d+/);
    if (tok && /^\s*일/.test(rest.slice(tok[0].length))) return true;           /* 12/4일 */
    if (/월\s*$/.test(s.slice(0, start))) return true;                          /* 12월/4 */
    return false;
  }
  function mathHtml(text) {
    var s = String(text == null ? '' : text);
    if (s.indexOf('/') < 0) return esc(s);
    var out = '', last = 0, guard = 0, m;
    MATH_RE.lastIndex = 0;
    while ((m = MATH_RE.exec(s)) && guard++ < 200) {
      var start = m.index, end = m.index + m[0].length;
      if (looksLikeDate(s, start)) continue; /* 날짜는 그대로 두고 다음 글자에서 다시 찾음 */
      var whole = m[1] || m[4] || '';
      var num = m[2] || m[5] || m[7];
      var den = m[3] || m[6] || m[8];
      if (!num || !den) continue;
      out += esc(s.slice(last, start));
      if (whole) {
        out += '<span class="mixed">' + esc(whole) + fracSpan(num, den, whole + '과 ' + num + '/' + den) + '</span>';
      } else {
        out += fracSpan(num, den, num + '/' + den);
      }
      last = end;
    }
    out += esc(s.slice(last));
    return out;
  }

  /* 일정 블록 시간 표기: 08:30~08:50 / 08:30 / ~13:40 */
  function blockTime(b) {
    if (!b) return '';
    var t = b.time || '', e = b.end || '';
    if (t && e) return t + ' ~ ' + e;
    if (t) return t;
    if (e) return '~ ' + e;
    return '';
  }
  /* 학기 중 일정 종류 이름 */
  var KIND_LABEL = { school: '', meal: '점심', home: '하교', after: '방과후', academy: '학원', care: '돌봄' };
  function kindLabel(kind) { return KIND_LABEL[kind] || ''; }
  function dayLabel(day) {
    var d = new Date(day + 'T00:00:00');
    return (d.getMonth() + 1) + '월 ' + d.getDate() + '일 (' + ['일', '월', '화', '수', '목', '금', '토'][d.getDay()] + ')';
  }
  function shortDay(day) {
    var d = new Date(day + 'T00:00:00');
    return (d.getMonth() + 1) + '.' + (d.getDate() < 10 ? '0' : '') + d.getDate();
  }
  function hhmm(iso) {
    if (!iso) return '';
    var d = new Date(iso);
    return ('0' + d.getHours()).slice(-2) + ':' + ('0' + d.getMinutes()).slice(-2);
  }
  function timeAgo(iso) {
    var diff = (Date.now() - new Date(iso).getTime()) / 60000;
    if (diff < 1) return '방금';
    if (diff < 60) return Math.round(diff) + '분 전';
    if (diff < 60 * 24) return Math.round(diff / 60) + '시간 전';
    return shortDay(iso.slice(0, 10));
  }
  function todayDow() { return new Date().getDay(); }
  function greeting() {
    var h = new Date().getHours();
    if (h < 6) return '늦은 밤이에요';
    if (h < 11) return '좋은 아침이에요';
    if (h < 15) return '즐거운 점심시간이에요';
    if (h < 19) return '좋은 오후예요';
    return '오늘 하루도 수고했어요';
  }
  function iconHTML(icon, size) {
    if (!icon) return '<span class="emoji">🎁</span>';
    if (icon.indexOf('sprites/') === 0 || icon.indexOf('img/') === 0) {
      return '<img src="' + esc(icon) + '" alt=""' + (size ? ' style="height:' + size + 'px"' : '') + '>';
    }
    return '<span class="emoji">' + esc(icon) + '</span>';
  }
  function childLabel(id) {
    var m = S.meta(id);
    return m ? m.label + ' ' + m.name : id;
  }
  function avatar(id, cls) {
    var m = S.meta(id);
    return '<img src="' + m.avatar + '" alt=""' + (cls ? ' class="' + cls + '"' : '') + '>';
  }

  /* ---------------- 토스트 ---------------- */
  var toastTimer;
  function toast(msg, ms) {
    var wrap = document.getElementById('toasts');
    if (!wrap) { wrap = document.createElement('div'); wrap.id = 'toasts'; wrap.className = 'toast-wrap'; document.body.appendChild(wrap); }
    var el = document.createElement('div');
    el.className = 'toast';
    el.innerHTML = '<span>✨</span><span>' + esc(msg) + '</span>';
    wrap.appendChild(el);
    setTimeout(function () { el.style.opacity = '0'; el.style.transform = 'translateY(6px)'; }, (ms || 2600) - 300);
    setTimeout(function () { if (el.parentNode) el.parentNode.removeChild(el); }, ms || 2600);
  }

  /* ---------------- 영어 발음 듣기 (브라우저 내장 음성) ---------------- */
  function canSpeak() {
    return !!(global.speechSynthesis && global.SpeechSynthesisUtterance);
  }
  function pickEnVoice(synth) {
    try {
      var vs = synth.getVoices ? synth.getVoices() || [] : [];
      var en = vs.filter(function (v) { return /^en(-|_)?/i.test(v.lang || ''); });
      if (!en.length) return null;
      var us = en.filter(function (v) { return /^en(-|_)US/i.test(v.lang || ''); });
      var pool = us.length ? us : en;
      var local = pool.filter(function (v) { return v.localService; });
      return (local[0] || pool[0]);
    } catch (e) { return null; }
  }
  function speak(text) {
    var word = String(text == null ? '' : text).trim();
    if (!word) return false;
    if (!canSpeak()) {
      toast('이 기기에서는 발음 듣기를 쓸 수 없어요');
      return false;
    }
    try {
      var synth = global.speechSynthesis;
      try { synth.cancel(); } catch (e1) { /* 무시 */ }
      var u = new global.SpeechSynthesisUtterance(word);
      u.lang = 'en-US';
      u.rate = 0.85;
      u.pitch = 1;
      u.volume = 1;
      var v = pickEnVoice(synth);
      if (v) u.voice = v;
      u.onerror = function (ev) {
        var why = ev && ev.error;
        if (why === 'canceled' || why === 'interrupted') return;
        toast('소리를 재생하지 못했어요. 기기 볼륨을 확인해 주세요');
      };
      synth.speak(u);
      return true;
    } catch (e) {
      toast('이 기기에서는 발음 듣기를 쓸 수 없어요');
      return false;
    }
  }

  /* ---------------- 모달 ---------------- */
  var modalEl = null;
  function modal(opts) {
    closeModal();
    var bg = document.createElement('div');
    bg.className = 'modal-bg';
    bg.innerHTML =
      '<div class="modal" role="dialog" aria-modal="true">' +
        '<div class="modal-h"><b>' + esc(opts.title || '') + '</b><button class="x" data-act="closeModal" aria-label="닫기">✕</button></div>' +
        '<div class="modal-b">' + (opts.body || '') + '</div>' +
        (opts.footer ? '<div class="modal-f">' + opts.footer + '</div>' : '') +
      '</div>';
    bg.addEventListener('click', function (e) { if (e.target === bg) closeModal(); });
    document.body.appendChild(bg);
    modalEl = bg;
    if (opts.onMount) opts.onMount(bg);
    return bg;
  }
  function closeModal() {
    document.querySelectorAll('.modal-bg').forEach(function (b) { b.remove(); });
    modalEl = null;
  }
  function confirmModal(opts) {
    return new Promise(function (resolve) {
      modal({
        title: opts.title || '확인',
        body: '<div class="hint" style="font-size:13px;line-height:1.6">' + (opts.body || '') + '</div>' +
          (opts.input ? '<textarea class="input" id="cmInput" rows="3" placeholder="' + esc(opts.placeholder || '') + '"></textarea>' : ''),
        footer: '<button class="btn ghost" data-act="cmCancel">취소</button><button class="btn ' + (opts.danger ? 'danger' : '') + '" data-act="cmOk">' + esc(opts.ok || '확인') + '</button>',
        onMount: function () {
          document.querySelector('[data-act="cmCancel"]').onclick = function () { closeModal(); resolve(null); };
          document.querySelector('[data-act="cmOk"]').onclick = function () {
            var val = opts.input ? (document.getElementById('cmInput') || {}).value || '' : true;
            closeModal(); resolve(val);
          };
        }
      });
    });
  }

  function download(name, text, type) {
    var blob = new Blob([text], { type: type || 'application/json;charset=utf-8' });
    var a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = name;
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(function () { URL.revokeObjectURL(a.href); }, 3000);
  }

  function badgeCount(id) { return S.pending(id).length; }

  KP.ui = {
    esc: esc, pct: pct, won: won, dayLabel: dayLabel, shortDay: shortDay, hhmm: hhmm, timeAgo: timeAgo,
    todayDow: todayDow, greeting: greeting, iconHTML: iconHTML, childLabel: childLabel, avatar: avatar,
    math: mathHtml, mathHtml: mathHtml, blockTime: blockTime, kindLabel: kindLabel,
    toast: toast, modal: modal, closeModal: closeModal, confirm: confirmModal, download: download,
    speak: speak, canSpeak: canSpeak, badgeCount: badgeCount
  };
})(window);
