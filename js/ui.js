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
    toast: toast, modal: modal, closeModal: closeModal, confirm: confirmModal, download: download,
    speak: speak, canSpeak: canSpeak, badgeCount: badgeCount
  };
})(window);
