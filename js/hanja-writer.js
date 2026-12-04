/* ============================================================
   한자 탐험 — 획순 그리기 · 애니메이션 · 따라쓰기 채점
   hanzi-writer-data 의 획 경로(strokes)와 중심선(medians)을 쓴다.
   좌표계: 1024x1024, y축이 위로 → translate(0,900) scale(1,-1)
   ============================================================ */
(function (global) {
  'use strict';

  var INK = '#3a2a5e';
  var INK_NEW = '#5a35b0';
  var FAINT = '#e2d8f6';
  var GOLD = '#f0b32a';
  var TF = 'translate(0,900) scale(1,-1)';

  function data(ch) { return (global.HJ_STROKES || {})[ch] || null; }
  function has(ch) { var d = data(ch); return !!(d && d.s && d.s.length); }

  function medianPoints(m) {
    return m.map(function (p) { return [p[0], 900 - p[1]]; });
  }

  /* svg 한자 그림 — n: 진하게 보일 획 수 (기본 전체), numbers: 획 번호 */
  function svg(ch, opts) {
    opts = opts || {};
    var d = data(ch);
    if (!d) return '';
    var n = opts.n == null ? d.s.length : opts.n;
    var body = '';
    for (var i = 0; i < d.s.length; i++) {
      body += '<path class="hj-s" data-i="' + i + '" d="' + d.s[i] + '" fill="' + (i < n ? (opts.color || INK) : FAINT) + '"/>';
    }
    var numbers = '';
    if (opts.numbers) {
      for (var k = 0; k < Math.min(n, d.m.length); k++) {
        var p = medianPoints(d.m[k])[0];
        numbers += '<g class="hj-num"><circle cx="' + p[0] + '" cy="' + p[1] + '" r="46" fill="#fff8e4" stroke="' + INK_NEW + '" stroke-width="7"/>' +
          '<text x="' + p[0] + '" y="' + (p[1] + 17) + '" text-anchor="middle" font-size="46" font-weight="900" fill="' + INK_NEW + '">' + (k + 1) + '</text></g>';
      }
    }
    return '<svg class="hj-svg" viewBox="0 0 1024 1024" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="' + ch + ' 획순">' +
      '<g transform="' + TF + '">' + body + '</g>' + numbers + '</svg>';
  }

  /* 애니메이션용 svg — 획마다 중심선 path 를 겹쳐 둔다 */
  function svgAnimated(ch, opts) {
    opts = opts || {};
    var d = data(ch);
    if (!d) return svg(ch, opts);
    var faint = '', anim = '';
    for (var i = 0; i < d.s.length; i++) {
      faint += '<path class="hj-s" data-i="' + i + '" d="' + d.s[i] + '" fill="' + FAINT + '"/>';
      var pts = medianPoints(d.m[i]);
      var dd = pts.map(function (p, k) { return (k ? 'L' : 'M') + p[0] + ' ' + p[1]; }).join(' ');
      anim += '<path class="hj-anim" data-i="' + i + '" d="' + dd + '" fill="none" stroke="' + (opts.color || INK) + '" stroke-width="' + (opts.width || 62) + '" stroke-linecap="round" stroke-linejoin="round" opacity="0"/>';
    }
    return '<svg class="hj-svg hj-animsvg" viewBox="0 0 1024 1024" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="' + ch + ' 획순 애니메이션">' +
      '<g transform="' + TF + '">' + faint + anim + '</g></svg>';
  }

  /* 실제 획순 애니메이션 — 느리게/보통 */
  var timers = [];
  function clearTimers() { timers.forEach(clearTimeout); timers = []; }

  function animate(host, opts) {
    opts = opts || {};
    var svgEl = host.querySelector('svg.hj-animsvg');
    if (!svgEl) return;
    clearTimers();
    var anims = [].slice.call(svgEl.querySelectorAll('.hj-anim'));
    var fills = [].slice.call(svgEl.querySelectorAll('.hj-s'));
    fills.forEach(function (f) { f.setAttribute('fill', FAINT); });
    anims.forEach(function (a) { a.style.opacity = 0; a.style.transition = 'none'; a.style.strokeDashoffset = 0; });
    var dur = opts.slow ? 950 : 520;
    var gap = opts.slow ? 220 : 90;
    var i = 0;
    function step() {
      if (opts.stopped) return;
      if (i >= anims.length) { if (opts.done) opts.done(); return; }
      var a = anims[i], f = fills[i];
      var len = 1;
      try { len = a.getTotalLength() || 1; } catch (e) { len = 1; }
      a.style.opacity = 1;
      a.style.transition = 'none';
      a.style.strokeDasharray = len;
      a.style.strokeDashoffset = len;
      void a.getBoundingClientRect();
      a.style.transition = 'stroke-dashoffset ' + dur + 'ms linear';
      a.style.strokeDashoffset = 0;
      timers.push(setTimeout(function () {
        if (opts.stopped) return;
        a.style.opacity = 0;
        if (f) f.setAttribute('fill', INK);
        i++;
        step();
      }, dur + gap));
    }
    step();
    return function stop() { opts.stopped = true; clearTimers(); };
  }

  /* ---------------- 따라쓰기 판 ---------------- */
  function trace(canvas, ch, opts) {
    opts = opts || {};
    var d = data(ch);
    var ctx = canvas.getContext('2d');
    var strokes = [], cur = null, drawing = false;
    var dpr = global.devicePixelRatio || 1;

    function size() {
      var w = canvas.clientWidth || 320;
      var h = canvas.clientHeight || w;
      canvas.width = Math.round(w * dpr);
      canvas.height = Math.round(h * dpr);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      return { w: w, h: h, s: Math.min(w, h) / 1024, ox: (w - Math.min(w, h)) / 2, oy: (h - Math.min(w, h)) / 2 };
    }
    var box = size();

    function pos(e) {
      var r = canvas.getBoundingClientRect();
      var x = (e.clientX - r.left), y = (e.clientY - r.top);
      return { x: x, y: y };
    }
    function toUnit(p) { return { x: (p.x - box.ox) / box.s, y: (p.y - box.oy) / box.s }; }

    function redraw() {
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      ctx.lineCap = 'round';
      ctx.lineJoin = 'round';
      ctx.strokeStyle = opts.color || INK_NEW;
      ctx.lineWidth = Math.max(6, box.s * 46);
      strokes.forEach(function (st) {
        if (st.length < 2) {
          if (st.length === 1) {
            ctx.beginPath();
            ctx.arc(st[0].x, st[0].y, ctx.lineWidth / 2, 0, Math.PI * 2);
            ctx.fillStyle = opts.color || INK_NEW;
            ctx.fill();
          }
          return;
        }
        ctx.beginPath();
        ctx.moveTo(st[0].x, st[0].y);
        for (var i = 1; i < st.length; i++) ctx.lineTo(st[i].x, st[i].y);
        ctx.stroke();
      });
      if (cur && cur.length) {
        ctx.beginPath();
        ctx.moveTo(cur[0].x, cur[0].y);
        for (var j = 1; j < cur.length; j++) ctx.lineTo(cur[j].x, cur[j].y);
        ctx.stroke();
      }
    }

    function down(e) {
      e.preventDefault();
      drawing = true;
      cur = [pos(e)];
      try { canvas.setPointerCapture(e.pointerId); } catch (err) {}
      redraw();
    }
    function move(e) {
      if (!drawing) return;
      e.preventDefault();
      cur.push(pos(e));
      redraw();
    }
    function up(e) {
      if (!drawing) return;
      drawing = false;
      if (cur && cur.length) strokes.push(cur);
      cur = null;
      redraw();
      if (opts.onStroke) opts.onStroke(strokes.length);
    }

    canvas.addEventListener('pointerdown', down);
    canvas.addEventListener('pointermove', move);
    canvas.addEventListener('pointerup', up);
    canvas.addEventListener('pointercancel', up);

    function grade() {
      if (!d) return { score: 0, acc: 0, total: 0, covered: 0 };
      var tol = 74; /* 1024 좌표 기준 */
      var pts = [];
      strokes.forEach(function (st) { st.forEach(function (p) { pts.push(toUnit(p)); }); });
      var covered = 0, covSum = 0;
      d.m.forEach(function (m) {
        var stepN = Math.max(1, Math.floor(m.length / 14));
        var cnt = 0, hit = 0;
        for (var i = 0; i < m.length; i += stepN) {
          cnt++;
          var x = m[i][0], y = m[i][1];
          for (var j = 0; j < pts.length; j++) {
            var dx = pts[j].x - x, dy = pts[j].y - y;
            if (dx * dx + dy * dy <= tol * tol) { hit++; break; }
          }
        }
        var cov = cnt ? hit / cnt : 0;
        covSum += cov;
        if (cov >= 0.55) covered++;
      });
      var total = d.m.length;
      return {
        score: total ? Math.round(covered / total * 100) : 0,
        acc: total ? Math.round(covSum / total * 100) : 0,
        total: total, covered: covered
      };
    }

    function clear() { strokes = []; cur = null; redraw(); }
    function resize() { box = size(); redraw(); }
    redraw();
    return { clear: clear, grade: grade, resize: resize, count: function () { return strokes.length; } };
  }

  /* 획 데이터가 없는 글자(敎 등) — 글자 모양 채움율로 아주 느슨하게 채점 */
  function maskGrade(canvas, ch) {
    var w = canvas.width, h = canvas.height;
    var ctx = canvas.getContext('2d');
    var off = document.createElement('canvas');
    off.width = w; off.height = h;
    var o = off.getContext('2d');
    var s = Math.min(w, h);
    o.fillStyle = '#000';
    o.textAlign = 'center';
    o.textBaseline = 'middle';
    o.font = '900 ' + Math.round(s * 0.62) + 'px "Noto Serif KR","Noto Sans KR",serif';
    o.fillText(ch, w / 2, h / 2);
    var target = o.getImageData(0, 0, w, h).data;
    var ink = ctx.getImageData(0, 0, w, h).data;
    var step = 4, tHit = 0, tAll = 0, iHit = 0, iAll = 0;
    for (var y = 0; y < h; y += step) {
      for (var x = 0; x < w; x += step) {
        var k = (y * w + x) * 4;
        var isT = target[k + 3] > 40;
        var isI = ink[k + 3] > 40;
        if (isT) { tAll++; if (isI) tHit++; }
        if (isI) { iAll++; }
      }
    }
    return { score: tAll ? Math.round(tHit / tAll * 100) : 0, acc: tAll && iAll ? Math.round(tHit / Math.max(tAll, iAll) * 100) : 0 };
  }

  global.HJW = {
    has: has, data: data, svg: svg, svgAnimated: svgAnimated,
    animate: animate, stop: clearTimers, trace: trace, maskGrade: maskGrade
  };
})(window);
