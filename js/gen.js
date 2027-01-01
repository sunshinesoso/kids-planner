/* ============================================================
   우리 아이 플래너 — 숫자 변형 문제 생성기 (js/gen.js)
   ------------------------------------------------------------
   · AI에게 맡기지 않고 프로그램이 직접 숫자를 뽑아 문제를 만들고,
     정답을 코드로 계산한다(오답 위험 없음).
   · 템플릿 = { unit, id, stage, make(rng) } — 같은 시드면 항상 같은 문제.
   · 오답 보기는 정답에서 규칙적으로 파생하고, 정답과 겹치면 버린다.
   · qid = gen|단원|템플릿|시드  → 최근 출제 제외(state.recentQuiz)에 쓰인다.
   ============================================================ */
(function (global) {
  'use strict';

  /* ---------------- 시드 난수 ---------------- */
  function mulberry32(seed) {
    var a = (seed >>> 0) || 1;
    return function () {
      a = (a + 0x6D2B79F5) >>> 0;
      var t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }
  function ri(rng, a, b) { return a + Math.floor(rng() * (b - a + 1)); }
  function pick(rng, arr) { return arr[Math.floor(rng() * arr.length) % arr.length]; }
  function shuffle(arr, rng) {
    var a = arr.slice();
    for (var i = a.length - 1; i > 0; i--) {
      var j = Math.floor(rng() * (i + 1));
      var t = a[i]; a[i] = a[j]; a[j] = t;
    }
    return a;
  }

  /* ---------------- 분수 계산 ---------------- */
  function gcd(a, b) { a = Math.abs(a); b = Math.abs(b); while (b) { var t = a % b; a = b; b = t; } return a || 1; }
  function F(n, d) {
    if (d < 0) { n = -n; d = -d; }
    var g = gcd(n, d);
    return { n: n / g, d: d / g };
  }
  function fs(f) { return f.d === 1 ? String(f.n) : f.n + '/' + f.d; }
  function fMul(a, b) { return F(a.n * b.n, a.d * b.d); }
  function fDiv(a, b) { return F(a.n * b.d, a.d * b.n); }

  /* ---------------- 소수 표기 ---------------- */
  /* k = 소수 자릿수, v = 10^k 배 한 정수 → 문자열 (뒤 0 정리) */
  function dec(v, k) {
    var neg = v < 0;
    v = Math.abs(v);
    var s = String(v);
    while (s.length <= k) s = '0' + s;
    var out = s.slice(0, s.length - k) + (k ? '.' + s.slice(s.length - k) : '');
    out = out.replace(/\.0+$/, '').replace(/(\.\d*?)0+$/, '$1');
    return (neg ? '-' : '') + out;
  }
  /* 일반 수 → 짧은 문자열 */
  function num(v) {
    var s = (Math.round(v * 10000) / 10000).toFixed(4);
    s = s.replace(/\.0+$/, '').replace(/(\.\d*?)0+$/, '$1');
    return s === '-0' ? '0' : s;
  }

  /* ---------------- 보기 만들기 ---------------- */
  /* 정답과 겹치지 않는 오답 3개를 골라 4지선다를 만든다 */
  function jitters(correct) {
    var out = [];
    var m = /^(-?\d+)\/(\d+)$/.exec(correct);
    if (m) {
      var n = +m[1], d = +m[2];
      [F(n + 1, d), F(n, d + 1), F(n + 2, d), F(n + 1, d + 1), F(n - 1, d)].forEach(function (f) { out.push(fs(f)); });
      return out;
    }
    var v = Number(correct);
    if (isFinite(v) && String(v) === correct) {
      [v + 1, v - 1, v * 10, v / 10, v + 0.1].forEach(function (x) { out.push(num(x)); });
    }
    return out;
  }
  /* 남은 개수가 3개보다 적을 때는 정답에서 규칙적으로 파생한 값을 채운다 */
  function finish(rng, q, correct, cands, explain) {
    var target = String(correct);
    var seen = {}, wrongs = [];
    seen[target] = 1;
    (cands || []).forEach(function (c) {
      var s = String(c);
      if (s && !seen[s]) { seen[s] = 1; wrongs.push(s); }
    });
    var extra = jitters(target);
    for (var i = 0; i < extra.length && wrongs.length < 3; i++) {
      var s2 = extra[i];
      if (!seen[s2]) { seen[s2] = 1; wrongs.push(s2); }
    }
    if (wrongs.length < 3) throw new Error('보기를 만들 수 없어요: ' + target);
    wrongs = shuffle(wrongs, rng).slice(0, 3);
    var opts = shuffle([target].concat(wrongs), rng);
    return { q: q, options: opts, answer: opts.indexOf(target), explain: explain, correct: target };
  }
  /* 정답 근처의 1~100 사이 자연수 오답 후보를 넉넉히 만든다 (초1 단원용) */
  function numWrongs(ans, extra) {
    var out = [], seen = {};
    seen[ans] = 1;
    (extra || []).concat([ans + 1, ans - 1, ans + 10, ans - 10, ans + 2, ans - 2, ans + 20, ans - 20]).forEach(function (v) {
      if (v > 0 && v <= 100 && !seen[v]) { seen[v] = 1; out.push(String(v)); }
    });
    return out;
  }

  /* ============================================================
     템플릿 (단원 · 단계별)
     ============================================================ */
  var TEMPLATES = [
    /* ---------- 지훈 · 분수의 나눗셈 ---------- */
    {
      unit: 'm1', id: 'fdiv_nat', stage: 1,
      make: function (rng) {
        var b = ri(rng, 2, 9), a = ri(rng, 1, b - 1), n = ri(rng, 2, 5);
        var f = F(a, b), r = fDiv(f, F(n, 1));
        return finish(rng,
          fs(f) + ' ÷ ' + n + ' 의 값은?', fs(r),
          [fs(fMul(f, F(n, 1))), fs(F(b * n, a)), fs(F(a, b + n)), fs(F(a + n, b))],
          fs(f) + ' ÷ ' + n + ' = ' + fs(f) + ' × 1/' + n + ' = ' + fs(r) + '이에요.');
      }
    },
    {
      unit: 'm1', id: 'fdiv_frac', stage: 2,
      make: function (rng) {
        var b = ri(rng, 2, 6), a = ri(rng, 1, b - 1), d = ri(rng, 2, 6), c = ri(rng, 1, d - 1);
        var x = F(a, b), y = F(c, d), r = fDiv(x, y);
        return finish(rng,
          fs(x) + ' ÷ ' + fs(y) + ' 의 값은?', fs(r),
          [fs(fMul(x, y)), fs(fDiv(y, x)), fs(F(a * d, b * c + 1)), fs(F(a * d + 1, b * c))],
          '나누는 수 ' + fs(y) + '의 역수를 곱해요. ' + fs(x) + ' × ' + fs(F(d, c)) + ' = ' + fs(r) + '입니다.');
      }
    },
    {
      unit: 'm1', id: 'fdiv_box', stage: 2,
      make: function (rng) {
        var b = ri(rng, 2, 6), a = ri(rng, 1, b - 1), d = ri(rng, 2, 6), c = ri(rng, 1, d - 1);
        var x = F(a, b), y = F(c, d), box = fMul(y, x);
        return finish(rng,
          '□ ÷ ' + fs(x) + ' = ' + fs(y) + ' 일 때, □는 얼마일까요?', fs(box),
          [fs(fDiv(y, x)), fs(fMul(y, y)), fs(F(box.n + 1, box.d)), fs(F(box.n, box.d + 1))],
          '□ = ' + fs(y) + ' × ' + fs(x) + ' = ' + fs(box) + '입니다.');
      }
    },

    /* ---------- 지훈 · 소수의 나눗셈 ---------- */
    {
      unit: 'm2', id: 'ddiv_nat', stage: 1,
      make: function (rng) {
        var n = ri(rng, 2, 9), t = ri(rng, 2, 9); /* 몫을 10배 한 정수 */
        var dividend = dec(n * t, 1), quotient = dec(t, 1);
        return finish(rng,
          dividend + ' ÷ ' + n + ' 의 값은?', quotient,
          [dec(t, 2), dec(t * 10, 1), dec(t, 3), dec(t * 10, 2)],
          dividend + ' ÷ ' + n + ' = ' + quotient + '이에요. 소수점 위치를 잘 살펴보세요.');
      }
    },
    {
      unit: 'm2', id: 'ddiv_dec', stage: 2,
      make: function (rng) {
        var dv = ri(rng, 1, 9) * 10;      /* 나누는 수: 0.1 ~ 0.9 (100분의 dv) */
        var q = ri(rng, 2, 40);           /* 몫: 자연수 */
        var dividend = dec(q * dv, 2), divisor = dec(dv, 2);
        return finish(rng,
          dividend + ' ÷ ' + divisor + ' 의 값은?', String(q),
          [dec(q, 1), String(q * 10), dec(q, 2), String(q + 1)],
          '두 수의 소수점을 똑같이 두 칸 옮기면 ' + dec(q * dv, 0) + ' ÷ ' + dv + ' = ' + q + '입니다.');
      }
    },
    {
      unit: 'm2', id: 'ddiv_shift', stage: 3,
      make: function (rng) {
        var dv = ri(rng, 1, 9);           /* 0.01 ~ 0.09 */
        var q = ri(rng, 2, 60);
        var dividend = dec(q * dv, 2), divisor = dec(dv, 2);
        return finish(rng,
          dividend + ' ÷ ' + divisor + ' 의 값은?', String(q),
          [dec(q, 1), String(q * 10), String(q + 1), dec(q, 2)],
          '나누는 수의 소수점을 두 칸 옮겨 ' + dec(q * dv, 0) + ' ÷ ' + dv + ' = ' + q + '로 계산해요.');
      }
    },

    /* ---------- 지훈 · 약수와 배수 ---------- */
    {
      unit: 'm3', id: 'divcount', stage: 1,
      make: function (rng) {
        var pool = [12, 16, 18, 20, 24, 28, 30, 32, 36, 40, 42, 45, 48, 54, 60];
        var n = pick(rng, pool), cnt = 0;
        for (var i = 1; i <= n; i++) if (n % i === 0) cnt++;
        return finish(rng,
          n + '의 약수는 모두 몇 개일까요?', cnt + '개',
          [(cnt - 1) + '개', (cnt + 1) + '개', (cnt + 2) + '개'],
          n + '의 약수를 짝을 지어 찾으면 모두 ' + cnt + '개예요.');
      }
    },
    {
      unit: 'm3', id: 'gcd', stage: 2,
      make: function (rng) {
        var g = ri(rng, 2, 12), m = ri(rng, 2, 9), n = ri(rng, 2, 9), guard = 0;
        while ((gcd(m, n) !== 1 || m === n) && guard++ < 40) { m = ri(rng, 2, 9); n = ri(rng, 2, 9); }
        var a = g * m, b = g * n;
        return finish(rng,
          a + '과 ' + b + '의 최대공약수는?', String(g),
          [String(g * 2), String(g * 3), String(a * b), String(a + b)],
          a + '와 ' + b + '를 모두 나눌 수 있는 가장 큰 수는 ' + g + '입니다.');
      }
    },
    {
      unit: 'm3', id: 'lcm', stage: 2,
      make: function (rng) {
        var g = ri(rng, 2, 9), m = ri(rng, 2, 7), n = ri(rng, 2, 7), guard = 0;
        while ((gcd(m, n) !== 1 || m === n) && guard++ < 40) { m = ri(rng, 2, 7); n = ri(rng, 2, 7); }
        var a = g * m, b = g * n, l = g * m * n;
        return finish(rng,
          a + '과 ' + b + '의 최소공배수는?', String(l),
          [String(a * b), String(g), String(a + b), String(l * 2)],
          a + '와 ' + b + '의 배수가 처음 만나는 수는 ' + l + '입니다.');
      }
    },
    {
      unit: 'm3', id: 'gcd_story', stage: 3,
      make: function (rng) {
        var g = ri(rng, 2, 10), m = ri(rng, 2, 7), n = ri(rng, 2, 7), guard = 0;
        while ((gcd(m, n) !== 1 || m === n) && guard++ < 40) { m = ri(rng, 2, 7); n = ri(rng, 2, 7); }
        var a = g * m, b = g * n;
        return finish(rng,
          '사과 ' + a + '개와 귤 ' + b + '개를 남김없이 똑같이 나누어 여러 봉지에 담으려고 합니다. 최대 몇 봉지에 담을 수 있을까요?',
          g + '봉지',
          [(g * 2) + '봉지', (g * 3) + '봉지', (g + 1) + '봉지',
            Math.min(a, b) + '봉지', Math.max(a, b) + '봉지', (a + b) + '봉지'],
          a + '와 ' + b + '의 최대공약수는 ' + g + '이므로 ' + g + '봉지에 담을 수 있어요.');
      }
    },

    /* ---------- 지훈 · 상위권 도전 문제 ---------- */
    {
      unit: 'm4', id: 'ratio', stage: 1,
      make: function (rng) {
        var a = ri(rng, 2, 9), b = ri(rng, 2, 9), k = ri(rng, 2, 6);
        return finish(rng,
          '비례식 ' + a + ' : ' + b + ' = ' + (a * k) + ' : □ 에서 □에 알맞은 수는?', String(b * k),
          [String(b * (k + 1)), String(b * (k - 1)), String(a * b), String(b * k + 1)],
          a + '에 ' + k + '을 곱해 ' + (a * k) + '이 되었으므로 ' + b + '에도 ' + k + '을 곱해 ' + (b * k) + '입니다.');
      }
    },
    {
      unit: 'm4', id: 'square_peri', stage: 1,
      make: function (rng) {
        var s = ri(rng, 3, 12);
        return finish(rng,
          '한 변이 ' + s + 'cm인 정사각형의 둘레는?', (s * 4) + 'cm',
          [(s * 2) + 'cm', (s * s) + 'cm', (s * 3) + 'cm', (s + 4) + 'cm', (s * 4 + 4) + 'cm'],
          '정사각형은 네 변이 같으므로 ' + s + ' × 4 = ' + (s * 4) + 'cm입니다.');
      }
    },
    {
      unit: 'm4', id: 'discount', stage: 3,
      make: function (rng) {
        var price = ri(rng, 2, 9) * 1000, pct = pick(rng, [10, 20, 25, 30]);
        var sale = price * (100 - pct) / 100;
        return finish(rng,
          '정가 ' + price + '원인 물건을 ' + pct + '% 할인해서 샀습니다. 산 가격은?', sale + '원',
          [(price * pct / 100) + '원', (price - price * pct / 200) + '원', (sale + 1000) + '원',
            (sale + 500) + '원', (price - sale) + '원', (sale - 1000) + '원'],
          price + ' × ' + (100 - pct) + '/100 = ' + sale + '원입니다.');
      }
    },

    /* ---------- 지훈 · 비와 비율 ---------- */
    {
      unit: 'm5', id: 'pct_basic', stage: 1,
      make: function (rng) {
        var b = pick(rng, [4, 5, 10, 20, 25, 50]);
        var a = ri(rng, 1, b - 1);
        var pct = Math.round(a * 100 / b);
        return finish(rng,
          '비 ' + a + ' : ' + b + ' 의 비율을 백분율로 나타내면?', pct + '%',
          [(pct + 10) + '%', (pct > 10 ? pct - 10 : pct + 5) + '%', (100 - pct) + '%', (a * 10) + '%', (pct + 20) + '%'],
          a + '/' + b + ' × 100 = ' + pct + '%예요.');
      }
    },
    {
      unit: 'm5', id: 'find_comp', stage: 2,
      make: function (rng) {
        var base = pick(rng, [20, 40, 50, 60, 80, 100]);
        var pct = pick(rng, [15, 20, 25, 30, 40, 60, 75, 80]);
        var ans = Math.round(base * pct / 100);
        return finish(rng,
          '비율이 ' + dec(pct, 2) + ' 이고 기준량이 ' + base + ' 일 때, 비교하는 양은?', String(ans),
          [String(ans + 2), String(ans > 3 ? ans - 2 : ans + 4), String(ans + 5), String(base - ans), String(ans + 10)],
          '비교하는 양 = ' + base + ' × ' + dec(pct, 2) + ' = ' + ans + '이에요.');
      }
    },
    {
      unit: 'm5', id: 'sale_price', stage: 3,
      make: function (rng) {
        var price = ri(rng, 4, 18) * 1000;
        var pct = pick(rng, [10, 20, 25, 30, 40]);
        var sale = price * (100 - pct) / 100;
        return finish(rng,
          '정가가 ' + price + '원인 물건을 ' + pct + '% 할인해 팔고 있습니다. 할인된 가격은?', sale + '원',
          [(price * pct / 100) + '원', (sale + 1000) + '원', (sale > 1000 ? sale - 1000 : sale + 500) + '원', (sale + 500) + '원', (sale + 2000) + '원'],
          pct + '% 할인하면 정가의 ' + (100 - pct) + '%이므로 ' + price + ' × ' + (100 - pct) + '/100 = ' + sale + '원입니다.');
      }
    },
    {
      unit: 'm5', id: 'salt_pct', stage: 4,
      make: function (rng) {
        var total = pick(rng, [100, 200, 250, 400, 500]);
        var pct = pick(rng, [4, 6, 8, 10, 12, 16, 20]);
        var salt = Math.round(total * pct / 100);
        var water = total - salt;
        return finish(rng,
          '소금 ' + salt + 'g 을 물 ' + water + 'g 에 완전히 녹였습니다. 소금물의 농도는 몇 %일까요?', pct + '%',
          [(pct + 2) + '%', (pct > 3 ? pct - 2 : pct + 4) + '%', (pct + 5) + '%', (pct + 8) + '%', Math.round(salt * 100 / water) + '%'],
          '소금물은 ' + salt + ' + ' + water + ' = ' + total + 'g이에요. ' + salt + '/' + total + ' × 100 = ' + pct + '%입니다.');
      }
    },

    /* ---------- 지훈 · 여러 가지 그래프 ---------- */
    {
      unit: 'm6', id: 'graph_angle', stage: 2,
      make: function (rng) {
        var pct = pick(rng, [10, 15, 20, 25, 30, 35, 40, 45, 50, 60, 70, 75, 80]);
        var deg = 360 * pct / 100;
        return finish(rng,
          '원그래프에서 전체의 ' + pct + '%를 나타내는 부분의 중심각은 몇 도일까요?', deg + '도',
          [pct + '도', (360 - deg) + '도', (deg + 18) + '도', Math.round(deg / 2) + '도', (deg * 2) + '도', (deg + 9) + '도'],
          '원그래프에서 ' + pct + '%의 중심각은 360 × ' + num(pct / 100) + ' = ' + deg + '도예요.');
      }
    },
    {
      unit: 'm6', id: 'angle_pct', stage: 3,
      make: function (rng) {
        var angle = pick(rng, [18, 36, 54, 72, 90, 108, 126, 144, 162, 180, 216, 252, 288, 324]);
        var pct = angle * 100 / 360;
        return finish(rng,
          '원그래프에서 중심각이 ' + angle + '도인 부분은 전체의 몇 %일까요?', pct + '%',
          [(pct * 2) + '%', Math.round(pct / 2) + '%', (pct + 10) + '%', (pct > 5 ? pct - 5 : pct + 15) + '%', (100 - pct) + '%', (angle / 10) + '%'],
          angle + ' ÷ 360 × 100 = ' + pct + '%예요.');
      }
    },
    {
      unit: 'm6', id: 'graph_count', stage: 3,
      make: function (rng) {
        var total = pick(rng, [100, 200, 300, 400, 500]);
        var pct = pick(rng, [10, 15, 20, 25, 30, 35, 40, 45, 50, 60, 75]);
        var ans = total * pct / 100;
        return finish(rng,
          '전체 ' + total + '명 중에서 원그래프에 ' + pct + '%로 나타난 항목의 학생은 몇 명일까요?', ans + '명',
          [(ans + 10) + '명', (ans > 10 ? ans - 10 : ans + 20) + '명', (total - ans) + '명', (ans + 5) + '명', (ans * 2) + '명'],
          '전체 ' + total + '명의 ' + pct + '%는 ' + total + ' × ' + num(pct / 100) + ' = ' + ans + '명이에요.');
      }
    },
    {
      unit: 'm6', id: 'graph_picto', stage: 4,
      make: function (rng) {
        var unitValue = pick(rng, [2, 4, 10, 20]);
        var pictures = pick(rng, [1.5, 2, 2.5, 3, 3.5, 4, 4.5]);
        var ans = unitValue * pictures;
        return finish(rng,
          '그림 1개가 ' + unitValue + '명을 나타내는 그림그래프에서 어떤 항목이 그림 ' + num(pictures) + '개로 나타났습니다. 이 항목은 몇 명일까요?', ans + '명',
          [(ans + unitValue) + '명', (ans - unitValue) + '명', (unitValue * Math.round(pictures)) + '명', (ans + 5) + '명', (ans * 2) + '명'],
          '그림 1개가 ' + unitValue + '명이므로 ' + unitValue + ' × ' + num(pictures) + ' = ' + ans + '명이에요.');
      }
    },

    /* ---------- 다온 · 9까지의 수 ---------- */
    {
      unit: 'd-m1', id: 'count_next', stage: 1,
      make: function (rng) {
        var n = ri(rng, 1, 8);
        return finish(rng,
          n + ' 다음에 오는 수는?', String(n + 1),
          [String(n - 1), String(n + 2), String(n + 3)],
          n + ' 다음에는 ' + (n + 1) + '이 와요.');
      }
    },
    {
      unit: 'd-m1', id: 'seq_blank', stage: 2,
      make: function (rng) {
        var s = ri(rng, 1, 5);
        return finish(rng,
          s + ', ' + (s + 1) + ', ' + (s + 2) + ', □, ' + (s + 4) + ' 에 들어갈 수는?', String(s + 3),
          [String(s + 2), String(s + 4), String(s + 5)],
          '수가 1씩 커지는 규칙이에요. ' + (s + 2) + ' 다음은 ' + (s + 3) + '입니다.');
      }
    },
    {
      unit: 'd-m1', id: 'compare', stage: 1,
      make: function (rng) {
        var a = ri(rng, 1, 9), b = ri(rng, 1, 9), guard = 0;
        while (a === b && guard++ < 20) b = ri(rng, 1, 9);
        var big = Math.max(a, b), small = Math.min(a, b);
        return finish(rng,
          a + '과 ' + b + ' 중에서 더 큰 수는?', String(big),
          [String(small), String(big + 1), String(big - 1)],
          big + '이 ' + small + '보다 큽니다.');
      }
    },
    {
      unit: 'd-m1', id: 'split', stage: 2,
      make: function (rng) {
        var t = ri(rng, 4, 9), p = ri(rng, 1, t - 1);
        return finish(rng,
          t + '을 ' + p + '과 □로 가르면 □는?', String(t - p),
          [String(p), String(t - p + 1), String(t - p - 1)],
          t + '은 ' + p + '과 ' + (t - p) + '로 갈라져요.');
      }
    },

    /* ---------- 다온 · 여러 가지 모양 ---------- */
    {
      unit: 'd-m2', id: 'solid_props', stage: 2,
      make: function (rng) {
        var props = [
          { name: '면', count: 6, q: '면은 모두 몇 개일까요?' },
          { name: '모서리', count: 12, q: '모서리는 모두 몇 개일까요?' },
          { name: '꼭짓점', count: 8, q: '꼭짓점은 모두 몇 개일까요?' }
        ];
        var p = pick(rng, props);
        var solid = pick(rng, ['정육면체', '직육면체']);
        return finish(rng,
          solid + '의 ' + p.q, p.count + '개',
          [(p.count - 2) + '개', (p.count + 2) + '개', (p.count * 2) + '개'],
          solid + '의 ' + p.name + '은 ' + p.count + '개예요.');
      }
    },
    {
      unit: 'd-m2', id: 'shape_match', stage: 3,
      make: function (rng) {
        var objects = [
          { n: '축구공', s: '구' }, { n: '야구공', s: '구' },
          { n: '주사위', s: '정육면체' }, { n: '선물 상자', s: '정육면체' },
          { n: '음료수 캔', s: '원기둥' }, { n: '휴지통', s: '원기둥' },
          { n: '아이스크림 콘', s: '원뿔' }, { n: '고깔모자', s: '원뿔' }
        ];
        var o = pick(rng, objects);
        var shapes = shuffle(['구', '원기둥', '정육면체', '원뿔'], rng);
        return {
          q: o.n + '과 같은 모양은?',
          options: shapes,
          answer: shapes.indexOf(o.s),
          explain: o.n + '은 ' + o.s + ' 모양이에요.',
          correct: o.s
        };
      }
    },

    /* ---------- 다온 · 덧셈과 뺄셈 ---------- */
    {
      unit: 'd-m3', id: 'add', stage: 1,
      make: function (rng) {
        var a = ri(rng, 1, 8), b = ri(rng, 1, 9 - a), s = a + b;
        return finish(rng,
          a + ' + ' + b + ' = ?', String(s),
          [String(s + 1), String(s - 1), String(s + 2)],
          a + '에 ' + b + '를 더하면 ' + s + '이에요.');
      }
    },
    {
      unit: 'd-m3', id: 'sub', stage: 1,
      make: function (rng) {
        var a = ri(rng, 2, 9), b = ri(rng, 1, a - 1), d = a - b;
        return finish(rng,
          a + ' - ' + b + ' = ?', String(d),
          [String(d + 1), String(d - 1), String(d + 2)],
          a + '에서 ' + b + '를 빼면 ' + d + '가 남아요.');
      }
    },
    {
      unit: 'd-m3', id: 'three', stage: 2,
      make: function (rng) {
        var a = ri(rng, 2, 6), b = ri(rng, 1, 4), c = ri(rng, 1, a + b - 1), r = a + b - c;
        return finish(rng,
          a + ' + ' + b + ' - ' + c + ' = ?', String(r),
          [String(r + 1), String(r - 1), String(r + 2)],
          a + ' + ' + b + ' = ' + (a + b) + '이고, ' + (a + b) + ' - ' + c + ' = ' + r + '예요.');
      }
    },
    {
      unit: 'd-m3', id: 'box_add', stage: 2,
      make: function (rng) {
        var b = ri(rng, 3, 10), a = ri(rng, 1, b - 1);
        return finish(rng,
          a + ' + □ = ' + b + ' 에서 □에 알맞은 수는?', String(b - a),
          [String(b - a + 1), String(b - a - 1), String(b)],
          b + '에서 ' + a + '를 빼면 ' + (b - a) + '예요.');
      }
    },

    /* ---------- 다온 · 비교하기 ---------- */
    {
      unit: 'd-m4', id: 'cmp_cup', stage: 1,
      make: function (rng) {
        var a = ri(rng, 2, 9), b = ri(rng, 2, 9);
        while (b === a) b = ri(rng, 2, 9);
        var ans = a > b ? '가 병' : '나 병';
        var other = a > b ? '나 병' : '가 병';
        return finish(rng,
          '똑같은 컵으로 물을 부었더니 가 병에는 ' + a + '컵, 나 병에는 ' + b + '컵이 들어갔어요. 물을 더 많이 담을 수 있는 병은?',
          ans, [other, '둘이 같다', '알 수 없다'],
          a + '컵과 ' + b + '컵을 비교하면 ' + Math.max(a, b) + '컵이 들어간 ' + ans + '이 더 많이 담을 수 있어요.');
      }
    },
    {
      unit: 'd-m4', id: 'cmp_scale_2', stage: 2,
      make: function (rng) {
        var n = ri(rng, 2, 9);
        return finish(rng,
          '양팔저울 한쪽에는 장난감 1개, 다른 한쪽에는 블록 ' + n + '개를 올렸더니 수평이 되었어요. 장난감 1개와 무게가 같은 블록은 몇 개일까요?',
          n + '개', [(n + 1) + '개', (n - 1) + '개', (n + 2) + '개'],
          '양팔저울이 수평을 이루면 양쪽 무게가 같으므로 블록 ' + n + '개와 같아요.');
      }
    },
    {
      unit: 'd-m4', id: 'cmp_indirect', stage: 3,
      make: function (rng) {
        var cols = shuffle(['빨강', '파랑', '노랑', '초록'], rng);
        var x = cols[0], y = cols[1], z = cols[2];
        return finish(rng,
          x + ' 색연필은 ' + y + ' 색연필보다 길고, ' + z + ' 색연필은 ' + y + ' 색연필보다 짧아요. 가장 긴 색연필은?',
          x, [y, z, '모두 같다'],
          '길이가 ' + x + ' > ' + y + ' > ' + z + ' 순서이므로 가장 긴 색연필은 ' + x + '이에요.');
      }
    },
    {
      unit: 'd-m4', id: 'cmp_balance_sub', stage: 4,
      make: function (rng) {
        var a = ri(rng, 2, 5), diff = ri(rng, 2, 6), b = a + diff;
        return finish(rng,
          '양팔저울 왼쪽에는 동전 ' + a + '개와 지우개 1개, 오른쪽에는 동전 ' + b + '개를 올렸더니 수평이 되었어요. 지우개 1개는 동전 몇 개와 무게가 같을까요?',
          diff + '개', [(diff + 1) + '개', (diff - 1) + '개', b + '개'],
          '양쪽에서 동전 ' + a + '개씩 빼면 지우개 1개는 동전 ' + b + ' - ' + a + ' = ' + diff + '개와 무게가 같아요.');
      }
    },

    /* ---------- 다온 · 50까지의 수 ---------- */
    {
      unit: 'd-m5', id: 'bundle_50', stage: 1,
      make: function (rng) {
        var t = ri(rng, 1, 4), o = ri(rng, 1, 9), ans = t * 10 + o;
        return finish(rng,
          '10개씩 묶음 ' + t + '개와 낱개 ' + o + '개가 모이면 얼마일까요?',
          String(ans),
          [String(o * 10 + t), String(t * 10), String(ans + 1), String(ans - 1), String(ans + 10)],
          '10개씩 묶음 ' + t + '개는 ' + (t * 10) + ', 낱개 ' + o + '개는 ' + o + '이므로 ' + ans + '이에요.');
      }
    },
    {
      unit: 'd-m5', id: 'cmp_50', stage: 2,
      make: function (rng) {
        var a = ri(rng, 11, 49), b = ri(rng, 11, 49), guard = 0;
        while (b === a && guard++ < 20) b = ri(rng, 11, 49);
        var big = Math.max(a, b), small = Math.min(a, b);
        return finish(rng,
          a + '과 ' + b + ' 중에서 더 큰 수는 무엇일까요?',
          String(big),
          [String(small), String(big + 1), String(small - 1)],
          big + '이 ' + small + '보다 더 큰 수예요.');
      }
    },
    {
      unit: 'd-m5', id: 'skip_50', stage: 3,
      make: function (rng) {
        var step = pick(rng, [2, 5]);
        var s = step === 2 ? ri(rng, 10, 38) : ri(rng, 1, 5) * 5;
        var ans = s + step * 3;
        return finish(rng,
          step + '씩 뛰어 세기를 할 때, □ 안에 알맞은 수는? (' + s + ', ' + (s + step) + ', ' + (s + step * 2) + ', □, ' + (s + step * 4) + ')',
          String(ans),
          [String(ans + 1), String(ans - 1), String(ans + step), String(ans - step)],
          step + '씩 커지는 규칙이므로 ' + (s + step * 2) + ' 다음은 ' + ans + '이에요.');
      }
    },
    {
      unit: 'd-m5', id: 'count_between', stage: 5,
      make: function (rng) {
        var a = ri(rng, 15, 38), len = ri(rng, 5, 9), b = a + len - 1;
        return finish(rng,
          a + '부터 ' + b + '까지 수를 하나씩 세면 모두 몇 개의 수를 세게 될까요? (' + a + '과 ' + b + '도 포함해요)',
          len + '개',
          [(len - 1) + '개', (len + 1) + '개', (len - 2) + '개'],
          a + '부터 ' + b + '까지 하나씩 세면 ' + len + '개의 수를 세게 돼요.');
      }
    },

    /* ---------- 다온 · 100까지의 수 ---------- */
    {
      unit: 'd-m6', id: 'split_100', stage: 1,
      make: function (rng) {
        var t = ri(rng, 5, 9), o = ri(rng, 1, 9), guard = 0;
        while (o === t && guard++ < 20) o = ri(rng, 1, 9);
        var n = t * 10 + o, ans = t + '묶음, ' + o + '개';
        return finish(rng,
          n + '는 10개씩 묶음 몇 개와 낱개 몇 개로 나타낼까요?',
          ans,
          [o + '묶음, ' + t + '개', (t - 1) + '묶음, ' + (o + 10) + '개', (t + 1) + '묶음, ' + o + '개'],
          n + '은 10개씩 묶음 ' + t + '개와 낱개 ' + o + '개로 나타내요. 그래서 ' + ans + '이에요.');
      }
    },
    {
      unit: 'd-m6', id: 'even_odd_20', stage: 2,
      make: function (rng) {
        var wantOdd = rng() < 0.5;
        var mine = wantOdd ? [1, 3, 5, 7, 9, 11, 13, 15, 17, 19] : [2, 4, 6, 8, 10, 12, 14, 16, 18, 20];
        var other = wantOdd ? [2, 4, 6, 8, 10, 12, 14, 16, 18, 20] : [1, 3, 5, 7, 9, 11, 13, 15, 17, 19];
        var ans = pick(rng, mine);
        var wrongs = shuffle(other, rng).slice(0, 3);
        var opts = shuffle([ans].concat(wrongs), rng).map(String);
        var correct = String(ans);
        var word = wantOdd ? '홀수' : '짝수';
        return {
          q: '다음 수 중에서 ' + word + '는 무엇일까요?',
          options: opts,
          answer: opts.indexOf(correct),
          explain: (wantOdd ? '홀수는 둘씩 짝을 지으면 하나가 남는 수예요. ' : '짝수는 둘씩 짝을 지을 수 있는 수예요. ') + '20 이하의 수 중 ' + word + '는 ' + correct + '이에요.',
          correct: correct
        };
      }
    },
    {
      unit: 'd-m6', id: 'skip_10', stage: 3,
      make: function (rng) {
        var d = ri(rng, 1, 9), k = ri(rng, 1, 5);
        var s = k * 10 + d, ans = s + 30;
        return finish(rng,
          '10씩 뛰어 세기를 할 때, □ 안에 알맞은 수는? (' + s + ', ' + (s + 10) + ', ' + (s + 20) + ', □, ' + (s + 40) + ')',
          String(ans),
          [String(ans + 10), String(ans - 10), String(ans + 1), String(ans - 1), String(s + 20)],
          '10씩 커지는 규칙이므로 ' + (s + 20) + ' 다음에는 ' + ans + '이 와요.');
      }
    },
    {
      unit: 'd-m6', id: 'order_100', stage: 4,
      make: function (rng) {
        var a = ri(rng, 11, 99), b = ri(rng, 11, 99), c = ri(rng, 11, 99), guard = 0;
        while ((a === b || b === c || a === c) && guard++ < 50) { b = ri(rng, 11, 99); c = ri(rng, 11, 99); }
        var asc = [a, b, c].sort(function (x, y) { return x - y; });
        var ans = asc.join(', ');
        return finish(rng,
          '세 수 ' + a + ', ' + b + ', ' + c + '을 작은 수부터 차례대로 쓴 것은 무엇일까요?',
          ans,
          [asc.slice().reverse().join(', '), [asc[0], asc[2], asc[1]].join(', '), [asc[1], asc[0], asc[2]].join(', ')],
          '십의 자리 숫자부터 비교하면 ' + asc[0] + ' < ' + asc[1] + ' < ' + asc[2] + ' 순서이므로 작은 수부터 쓰면 ' + ans + '이에요.');
      }
    },

    /* ---------- 지훈 · 직육면체의 부피와 겉넓이 ---------- */
    {
      unit: 'm7', id: 'cuboid_vol', stage: 1,
      make: function (rng) {
        var a = ri(rng, 2, 9), b = ri(rng, 2, 9), c = ri(rng, 2, 9);
        var vol = a * b * c, sa = 2 * (a * b + b * c + a * c);
        return finish(rng,
          '가로 ' + a + 'cm, 세로 ' + b + 'cm, 높이 ' + c + 'cm인 직육면체의 부피는?',
          vol + 'cm³',
          [sa + 'cm²', (a + b + c) + 'cm', (vol * 2) + 'cm³', (a * b + c) + 'cm³'],
          '부피 = 가로 × 세로 × 높이 = ' + a + ' × ' + b + ' × ' + c + ' = ' + vol + 'cm³입니다.');
      }
    },
    {
      unit: 'm7', id: 'cuboid_sa', stage: 2,
      make: function (rng) {
        var a = ri(rng, 2, 9), b = ri(rng, 2, 9), c = ri(rng, 2, 9);
        var sa = 2 * (a * b + b * c + a * c), vol = a * b * c;
        return finish(rng,
          '가로 ' + a + 'cm, 세로 ' + b + 'cm, 높이 ' + c + 'cm인 직육면체의 겉넓이는?',
          sa + 'cm²',
          [vol + 'cm³', (sa / 2) + 'cm²', (4 * (a + b + c)) + 'cm²', (sa + 2) + 'cm²', (sa - 2) + 'cm²'],
          '겉넓이 = (가로 × 세로 + 가로 × 높이 + 세로 × 높이) × 2 = (' + (a * b) + ' + ' + (a * c) + ' + ' + (b * c) + ') × 2 = ' + sa + 'cm²입니다.');
      }
    },
    {
      unit: 'm7', id: 'open_box_sa', stage: 3,
      make: function (rng) {
        var a = ri(rng, 3, 12), b = ri(rng, 2, 10), c = ri(rng, 2, 9);
        var open = a * b + 2 * (a * c + b * c), full = 2 * (a * b + a * c + b * c);
        return finish(rng,
          '가로 ' + a + 'cm, 세로 ' + b + 'cm, 높이 ' + c + 'cm인 직육면체 모양 상자에서 뚜껑을 뺀 겉넓이는?',
          open + 'cm²',
          [full + 'cm²', (a * b * c) + 'cm³', (a * b + a * c + b * c) + 'cm²', (open + 2 * a * b) + 'cm²', (open + a * b) + 'cm²'],
          '뚜껑이 없으므로 밑면 ' + a + ' × ' + b + ' = ' + (a * b) + 'cm²에 옆면 4개를 더해요. ' + (a * b) + ' + ' + (2 * a * c) + ' + ' + (2 * b * c) + ' = ' + open + 'cm²입니다.');
      }
    },
    {
      unit: 'm7', id: 'water_height', stage: 4,
      make: function (rng) {
        var base = pick(rng, [100, 200, 250, 500]);
        var liters = ri(rng, 1, 6);
        var h = liters * 1000 / base, vol = liters * 1000;
        return finish(rng,
          '밑넓이가 ' + base + 'cm²인 직육면체 수조에 물 ' + liters + 'L를 부었습니다. 물의 높이는 몇 cm일까요?',
          h + 'cm',
          [(h + 1) + 'cm', (h * 10) + 'cm', (h > 1 ? h - 1 : h + 2) + 'cm', (base / 10) + 'cm', liters + 'cm'],
          liters + 'L = ' + vol + 'cm³이고, 물의 높이 = 부피 ÷ 밑넓이 = ' + vol + ' ÷ ' + base + ' = ' + h + 'cm입니다.');
      }
    },

    /* ---------- 지훈 · 비례식과 비례배분 ---------- */
    {
      unit: 'm8', id: 'ratio_simple', stage: 1,
      make: function (rng) {
        var pairs = [[2, 3], [3, 4], [2, 5], [3, 5], [4, 5], [3, 7], [5, 6]];
        var pr = pick(rng, pairs);
        var k = ri(rng, 2, 7);
        var a = pr[0] * k, b = pr[1] * k;
        var ans = pr[0] + ' : ' + pr[1];
        return finish(rng,
          '비 ' + a + ' : ' + b + '를 가장 간단한 자연수의 비로 나타내면?',
          ans,
          [pr[1] + ' : ' + pr[0], (pr[0] + 1) + ' : ' + pr[1], pr[0] + ' : ' + (pr[1] + 1), (pr[0] * 2) + ' : ' + (pr[1] * 2)],
          '전항과 후항을 최대공약수 ' + k + '로 나누면 ' + ans + '입니다.');
      }
    },
    {
      unit: 'm8', id: 'prop_solve', stage: 2,
      make: function (rng) {
        var a = ri(rng, 2, 6), b = ri(rng, 2, 9);
        while (b === a) b = ri(rng, 2, 9);
        var k = ri(rng, 2, 6);
        var c = a * k, ans = b * k;
        return finish(rng,
          '비례식 ' + a + ' : ' + b + ' = ' + c + ' : □에서 □에 알맞은 수는?',
          String(ans),
          [String(ans + k), String(ans > k ? ans - k : ans + 2 * k), String(ans + 1), String(ans > 1 ? ans - 1 : ans + 3), String(b * (k + 1))],
          '전항이 ' + a + '에서 ' + c + '로 ' + k + '배 되었으므로 후항도 ' + b + ' × ' + k + ' = ' + ans + '입니다.');
      }
    },
    {
      unit: 'm8', id: 'prop_share', stage: 3,
      make: function (rng) {
        var pairs = [[1, 2], [1, 3], [2, 3], [3, 5], [2, 5], [3, 4], [4, 5]];
        var pr = pick(rng, pairs);
        var sum = pr[0] + pr[1];
        var unit = ri(rng, 3, 12);
        var total = sum * unit;
        var wantBig = rng() < 0.5;
        var part = wantBig ? pr[1] : pr[0];
        var ans = part * unit;
        var other = (sum - part) * unit;
        var label = wantBig ? '많은 쪽' : '적은 쪽';
        return finish(rng,
          '구슬 ' + total + '개를 ' + pr[0] + ' : ' + pr[1] + '로 나누어 가질 때, ' + label + '은 몇 개일까요?',
          ans + '개',
          [other + '개', (ans + unit) + '개', (ans > unit ? ans - unit : ans + 2 * unit) + '개', (ans + 2 * unit) + '개', (ans + 1) + '개'],
          '전체 ' + sum + '묶음 중 1묶음은 ' + total + ' ÷ ' + sum + ' = ' + unit + '개입니다. ' + label + '은 ' + part + '묶음이므로 ' + ans + '개입니다.');
      }
    },
    {
      unit: 'm8', id: 'prop_mix', stage: 4,
      make: function (rng) {
        var pairs = [[2, 3], [3, 4], [3, 5], [4, 5], [5, 2], [5, 3]];
        var pr = pick(rng, pairs);
        var k = ri(rng, 3, 9) * 10;
        var x = pr[0] * k, ans = pr[1] * k;
        return finish(rng,
          '물과 원액을 ' + pr[0] + ' : ' + pr[1] + '의 비로 섞어 음료를 만들려고 합니다. 물이 ' + x + 'mL일 때 필요한 원액은 몇 mL일까요?',
          ans + 'mL',
          [(ans + 10) + 'mL', (ans + k) + 'mL', (ans > 10 ? ans - 10 : ans + 20) + 'mL', (x + ans) + 'mL'],
          pr[0] + ' : ' + pr[1] + ' = ' + x + ' : □에서 전항이 ' + k + '배 되었으므로 원액은 ' + pr[1] + ' × ' + k + ' = ' + ans + 'mL입니다.');
      }
    },

    /* ---------- 지훈 · 원의 넓이 ---------- */
    {
      unit: 'm9', id: 'circle_circ', stage: 1,
      make: function (rng) {
        var pi = pick(rng, [300, 310, 314]);   /* 원주율 3, 3.1, 3.14 → 100배 한 정수 */
        var piTxt = dec(pi, 2);
        var d = ri(rng, 2, 12);
        var c = pi * d;                        /* 원주 × 100 */
        var ans = dec(c, 2) + 'cm';
        return finish(rng,
          '원주율이 ' + piTxt + '일 때, 지름이 ' + d + 'cm인 원의 원주는 몇 cm일까요?',
          ans,
          [dec(c * 2, 2) + 'cm', dec(pi * d * d, 2) + 'cm', dec(pi * (d + 1), 2) + 'cm', dec(pi * (d - 1), 2) + 'cm'],
          '원주 = 지름 × 원주율이므로 ' + d + ' × ' + piTxt + ' = ' + ans + '입니다.');
      }
    },
    {
      unit: 'm9', id: 'circle_area', stage: 2,
      make: function (rng) {
        var pi = pick(rng, [300, 310, 314]);
        var piTxt = dec(pi, 2);
        var r = ri(rng, 2, 12);
        var a = pi * r * r;                    /* 넓이 × 100 */
        var ans = dec(a, 2) + 'cm²';
        return finish(rng,
          '원주율이 ' + piTxt + '일 때, 반지름이 ' + r + 'cm인 원의 넓이는?',
          ans,
          [dec(pi * r * r * 2, 2) + 'cm²', dec(pi * 2 * r, 2) + 'cm²', (r * r) + 'cm²', dec(pi * (r + 1) * (r + 1), 2) + 'cm²'],
          '원의 넓이 = 원주율 × 반지름 × 반지름이므로 ' + piTxt + ' × ' + r + ' × ' + r + ' = ' + ans + '입니다.');
      }
    },
    {
      unit: 'm9', id: 'circle_radius', stage: 3,
      make: function (rng) {
        var pi = pick(rng, [300, 310, 314]);
        var piTxt = dec(pi, 2);
        var d = ri(rng, 2, 12) * 2;            /* 짝수 지름 4~24 */
        var c = pi * d;
        var cTxt = dec(c, 2) + 'cm';
        var askHalf = rng() < 0.5;
        var ansNum = askHalf ? d / 2 : d;
        var ans = ansNum + 'cm';
        var wrongs = askHalf
          ? [d + 'cm', (ansNum + 1) + 'cm', (ansNum + 2) + 'cm', (d * 2) + 'cm', (ansNum > 2 ? ansNum - 1 : ansNum + 3) + 'cm']
          : [(d / 2) + 'cm', (d * 2) + 'cm', (d + 2) + 'cm', (d - 2 > 0 ? d - 2 : d + 4) + 'cm', (d + 1) + 'cm'];
        return finish(rng,
          '원주율이 ' + piTxt + '일 때, 원주가 ' + cTxt + '인 원의 ' + (askHalf ? '반지름' : '지름') + '은 몇 cm일까요?',
          ans,
          wrongs,
          '원주 = 지름 × 원주율이므로 지름은 ' + cTxt + ' ÷ ' + piTxt + ' = ' + d + 'cm입니다.' +
            (askHalf ? ' 반지름은 지름의 절반이므로 ' + d + ' ÷ 2 = ' + ans + '입니다.' : ''));
      }
    },
    {
      unit: 'm9', id: 'circle_part', stage: 4,
      make: function (rng) {
        var pi = pick(rng, [300, 310, 314]);
        var piTxt = dec(pi, 2);
        var mode = ri(rng, 0, 3);
        var q, ans, wrongs, explain;
        if (mode === 0) {                      /* 도넛 모양 넓이 */
          var R = ri(rng, 4, 10), r = ri(rng, 1, R - 1);
          var outer = pi * R * R, inner = pi * r * r, diff = outer - inner;
          ans = dec(diff, 2) + 'cm²';
          q = '원주율이 ' + piTxt + '일 때, 바깥원의 반지름이 ' + R + 'cm, 안쪽 원의 반지름이 ' + r + 'cm인 도넛 모양 종이의 넓이는?';
          wrongs = [dec(outer + inner, 2) + 'cm²', dec(outer, 2) + 'cm²', dec(inner, 2) + 'cm²', dec(pi * (R - r) * (R - r), 2) + 'cm²'];
          explain = '바깥원의 넓이는 ' + dec(outer, 2) + 'cm², 안쪽 원의 넓이는 ' + dec(inner, 2) + 'cm²입니다. 도넛 모양의 넓이는 ' + dec(outer, 2) + ' - ' + dec(inner, 2) + ' = ' + ans + '입니다.';
        } else if (mode === 1) {               /* 반원의 넓이 */
          var r1 = ri(rng, 1, 6) * 2;          /* 짝수 반지름 2~12 */
          var whole1 = pi * r1 * r1, half = whole1 / 2;
          ans = dec(half, 2) + 'cm²';
          q = '원주율이 ' + piTxt + '일 때, 지름이 ' + (r1 * 2) + 'cm인 원을 반으로 잘라 반원을 만들었습니다. 반원의 넓이는?';
          wrongs = [dec(whole1, 2) + 'cm²', dec(whole1 * 2, 2) + 'cm²', dec(pi * (r1 + 1) * (r1 + 1) / 2, 2) + 'cm²', dec(pi * (r1 - 1) * (r1 - 1) / 2, 2) + 'cm²', dec(pi * r1, 2) + 'cm²'];
          explain = '원의 넓이는 ' + dec(whole1, 2) + 'cm²이고, 반원은 그 절반이므로 ' + dec(whole1, 2) + ' ÷ 2 = ' + ans + '입니다.';
        } else if (mode === 2) {               /* 사분원의 넓이 */
          var r2 = ri(rng, 1, 6) * 2;          /* 짝수 반지름 2~12 */
          var whole2 = pi * r2 * r2, quarter = whole2 / 4;
          ans = dec(quarter, 2) + 'cm²';
          q = '원주율이 ' + piTxt + '일 때, 지름이 ' + (r2 * 2) + 'cm인 원을 중심을 지나는 두 지름으로 네 조각으로 똑같이 나눴습니다. 한 조각의 넓이는?';
          wrongs = [dec(whole2, 2) + 'cm²', dec(whole2 / 2, 2) + 'cm²', dec(whole2 * 2, 2) + 'cm²', dec(pi * 2 * r2, 2) + 'cm²'];
          explain = '원의 넓이는 ' + dec(whole2, 2) + 'cm²이고, 네 조각으로 나누었으므로 한 조각은 ' + dec(whole2, 2) + ' ÷ 4 = ' + ans + '입니다.';
        } else {                               /* 정사각형에서 가장 큰 원 빼기 */
          var side = ri(rng, 2, 10) * 2;       /* 짝수 한 변 4~20 */
          var r3 = side / 2;
          var sq = side * side * 100, circle = pi * r3 * r3, rest = sq - circle;
          ans = dec(rest, 2) + 'cm²';
          q = '원주율이 ' + piTxt + '일 때, 한 변이 ' + side + 'cm인 정사각형에 가장 큰 원을 그렸습니다. 정사각형에서 원을 뺀 나머지 부분의 넓이는?';
          wrongs = [dec(circle, 2) + 'cm²', dec(sq, 2) + 'cm²', dec(sq + circle, 2) + 'cm²', dec(rest / 2, 2) + 'cm²'];
          explain = '정사각형의 넓이는 ' + side + ' × ' + side + ' = ' + dec(sq, 2) + 'cm²이고, 가장 큰 원의 반지름은 ' + r3 + 'cm로 넓이는 ' + dec(circle, 2) + 'cm²입니다. 따라서 나머지 부분은 ' + dec(sq, 2) + ' - ' + dec(circle, 2) + ' = ' + ans + '입니다.';
        }
        return finish(rng, q, ans, wrongs, explain);
      }
    },

    /* ---------- 지훈 · 원기둥, 원뿔, 구 ---------- */
    {
      unit: 'm10', id: 'cyl_net_w', stage: 2,
      make: function (rng) {
        var pi = pick(rng, [300, 310, 314]);
        var piTxt = dec(pi, 2);
        var d = ri(rng, 2, 12);
        var c = pi * d;                        /* 밑면의 둘레 × 100 */
        var ans = dec(c, 2) + 'cm';
        return finish(rng,
          '원주율이 ' + piTxt + '일 때, 밑면의 지름이 ' + d + 'cm인 원기둥의 전개도에서 옆면인 직사각형의 가로는 몇 cm일까요?',
          ans,
          [dec(c * 2, 2) + 'cm', (d * 2) + 'cm', dec(pi * (d + 1), 2) + 'cm', dec(pi * (d - 1), 2) + 'cm', dec(pi * d * d, 2) + 'cm'],
          '원기둥의 전개도에서 옆면인 직사각형의 가로는 밑면의 둘레와 같습니다. 밑면의 둘레는 ' + d + ' × ' + piTxt + ' = ' + ans + '입니다.');
      }
    },
    {
      unit: 'm10', id: 'cyl_lat_area', stage: 4,
      make: function (rng) {
        var pi = pick(rng, [300, 310, 314]);
        var piTxt = dec(pi, 2);
        var r = ri(rng, 2, 10), h = ri(rng, 2, 12);
        var lat = 2 * pi * r * h;              /* 옆넓이 × 100 */
        var ans = dec(lat, 2) + 'cm²';
        return finish(rng,
          '원주율이 ' + piTxt + '일 때, 밑면의 반지름이 ' + r + 'cm이고 높이가 ' + h + 'cm인 원기둥의 옆넓이는?',
          ans,
          [dec(pi * r * h, 2) + 'cm²', dec(2 * pi * r * (h + 1), 2) + 'cm²', dec(2 * pi * (r + 1) * h, 2) + 'cm²',
           dec(2 * pi * r * (r + h), 2) + 'cm²', dec(lat * 2, 2) + 'cm²'],
          '원기둥의 옆넓이는 (밑면의 둘레) × (높이)이므로 (2 × ' + piTxt + ' × ' + r + ') × ' + h + ' = ' + ans + '입니다.');
      }
    },
    {
      unit: 'm10', id: 'cyl_surf_area', stage: 4,
      make: function (rng) {
        var pi = pick(rng, [300, 310, 314]);
        var piTxt = dec(pi, 2);
        var r = ri(rng, 2, 8), h = ri(rng, 2, 12);
        var base = pi * r * r;                 /* 밑면 하나의 넓이 × 100 */
        var lat = 2 * pi * r * h;              /* 옆넓이 × 100 */
        var tot = base * 2 + lat;
        var ans = dec(tot, 2) + 'cm²';
        return finish(rng,
          '원주율이 ' + piTxt + '일 때, 밑면의 반지름이 ' + r + 'cm이고 높이가 ' + h + 'cm인 원기둥의 겉넓이는?',
          ans,
          [dec(lat, 2) + 'cm²', dec(base + lat, 2) + 'cm²', dec(tot * 2, 2) + 'cm²', dec(pi * r * r * h, 2) + 'cm²',
           dec(base * 2, 2) + 'cm²', dec(lat * 2 + base, 2) + 'cm²'],
          '밑면의 넓이는 ' + piTxt + ' × ' + r + ' × ' + r + ' = ' + dec(base, 2) + 'cm²로 두 밑면의 넓이는 ' + dec(base * 2, 2) +
            'cm²입니다. 옆넓이는 (2 × ' + piTxt + ' × ' + r + ') × ' + h + ' = ' + dec(lat, 2) + 'cm²이므로 겉넓이는 ' +
            dec(base * 2, 2) + ' + ' + dec(lat, 2) + ' = ' + ans + '입니다.');
      }
    },
    {
      unit: 'm10', id: 'sphere_box_dim', stage: 3,
      make: function (rng) {
        var mode = ri(rng, 0, 2);
        var q, ans, wrongs, explain;
        if (mode === 0) {                      /* 정육면체 상자 안에 꼭 맞는 구 */
          var s = ri(rng, 2, 6) * 2;           /* 짝수 한 변 4~12cm */
          var askR = rng() < 0.5;
          var v = askR ? s / 2 : s;
          ans = v + 'cm';
          q = '한 변이 ' + s + 'cm인 정육면체 모양 상자 안에 꼭 맞게 넣을 수 있는 가장 큰 구의 ' + (askR ? '반지름' : '지름') + '은 몇 cm일까요?';
          wrongs = [(askR ? s : s / 2) + 'cm', (s * 2) + 'cm', (s + 2) + 'cm', (v + 1) + 'cm', (v + 2) + 'cm'];
          explain = '정육면체 모양 상자 안에 꼭 맞는 가장 큰 구의 지름은 상자의 한 변의 길이와 같은 ' + s + 'cm입니다.' +
            (askR ? ' 따라서 구의 반지름은 ' + s + ' ÷ 2 = ' + ans + '입니다.' : '');
        } else if (mode === 1) {               /* 직육면체 상자 안에 꼭 맞는 구 */
          var a = ri(rng, 3, 8), b = a + ri(rng, 1, 4), c = b + ri(rng, 1, 4);
          ans = a + 'cm';
          q = '가로 ' + a + 'cm, 세로 ' + b + 'cm, 높이 ' + c + 'cm인 직육면체 모양 상자 안에 꼭 맞게 넣을 수 있는 가장 큰 구의 지름은 몇 cm일까요?';
          wrongs = [b + 'cm', c + 'cm', (a * 2) + 'cm', (c * 2) + 'cm', (a + 1) + 'cm'];
          explain = '직육면체 상자 안에 꼭 맞는 가장 큰 구의 지름은 가로, 세로, 높이 중 가장 짧은 길이와 같습니다. 가장 짧은 길이가 ' + a + 'cm이므로 구의 지름은 ' + ans + '입니다.';
        } else {                               /* 원기둥 안에 꼭 맞는 가장 큰 구 */
          var r0 = ri(rng, 3, 9), h0 = ri(rng, 1, r0 - 1) * 2;
          ans = (h0 / 2) + 'cm';
          q = '밑면의 반지름이 ' + r0 + 'cm이고 높이가 ' + h0 + 'cm인 원기둥 안에 꼭 맞는 가장 큰 구의 반지름은 몇 cm일까요?';
          wrongs = [h0 + 'cm', r0 + 'cm', (r0 * 2) + 'cm', (h0 / 2 + 1) + 'cm', (h0 / 2 + 2) + 'cm'];
          explain = '구는 원기둥의 높이보다 클 수 없으므로 가장 큰 구의 지름은 원기둥의 높이와 같은 ' + h0 + 'cm입니다. 따라서 구의 반지름은 ' + h0 + ' ÷ 2 = ' + ans + '입니다.';
        }
        return finish(rng, q, ans, wrongs, explain);
      }
    },

    /* ---------- 다온 · 덧셈과 뺄셈(1) ---------- */
    {
      unit: 'd-m7', id: 'add_nocarry', stage: 1,
      make: function (rng) {
        var a1 = ri(rng, 1, 8), b1 = ri(rng, 1, 9 - a1);
        var a0 = ri(rng, 0, 9), b0 = ri(rng, 0, 9 - a0);
        var a = a1 * 10 + a0, b = b1 * 10 + b0, ans = a + b;
        return finish(rng,
          a + ' + ' + b + ' = ?', String(ans),
          numWrongs(ans, [a, b]),
          '십의 자리는 ' + (a1 * 10) + ' + ' + (b1 * 10) + ' = ' + ((a1 + b1) * 10) + ', 일의 자리는 ' + a0 + ' + ' + b0 + ' = ' + (a0 + b0) + '이므로 ' + ans + '이에요.');
      }
    },
    {
      unit: 'd-m7', id: 'sub_noborrow', stage: 2,
      make: function (rng) {
        var a1, b1, a0, b0, a, b, guard = 0;
        do {
          a1 = ri(rng, 2, 9); b1 = ri(rng, 1, a1);
          a0 = ri(rng, 0, 9); b0 = ri(rng, 0, a0);
          a = a1 * 10 + a0; b = b1 * 10 + b0;
        } while (a - b < 10 && guard++ < 100);
        if (a - b < 10) { a = 50 + a0; b = 10 + b0; if (b > a) b = 10 + (a0 >= 5 ? 5 : a0); }
        var ans = a - b;
        return finish(rng,
          a + ' - ' + b + ' = ?', String(ans),
          numWrongs(ans, [a, b]),
          '십의 자리는 ' + (Math.floor(a / 10) * 10) + ' - ' + (Math.floor(b / 10) * 10) + ' = ' + ((Math.floor(a / 10) - Math.floor(b / 10)) * 10) + ', 일의 자리는 ' + (a % 10) + ' - ' + (b % 10) + ' = ' + (a % 10 - b % 10) + '이므로 ' + ans + '이에요.');
      }
    },
    {
      unit: 'd-m7', id: 'three_calc', stage: 3,
      make: function (rng) {
        var mode = ri(rng, 0, 2), a, b, c, s, ans, expr, steps;
        if (mode === 0) {            /* a + b - c (받아올림·받아내림 없음) */
          var a1, b1, a0, b0, c1, c0, guard = 0;
          do {
            a1 = ri(rng, 1, 7); b1 = ri(rng, 1, 8 - a1);
            a0 = ri(rng, 0, 8); b0 = ri(rng, 0, 8 - a0);
            c1 = ri(rng, 1, a1 + b1); c0 = ri(rng, 0, a0 + b0);
            a = a1 * 10 + a0; b = b1 * 10 + b0; c = c1 * 10 + c0;
          } while (a + b - c < 1 && guard++ < 100);
          s = a + b; ans = s - c;
          expr = a + ' + ' + b + ' - ' + c + ' = ?';
          steps = '먼저 ' + a + ' + ' + b + ' = ' + s + '이고, ' + s + ' - ' + c + ' = ' + ans + '이에요.';
        } else if (mode === 1) {     /* a + b + c (받아올림 없음) */
          var x1 = ri(rng, 1, 6), y1 = ri(rng, 1, 7 - x1), z1 = ri(rng, 1, 9 - x1 - y1);
          var x0 = ri(rng, 0, 8), y0 = ri(rng, 0, 8 - x0), z0 = ri(rng, 0, 9 - x0 - y0);
          a = x1 * 10 + x0; b = y1 * 10 + y0; c = z1 * 10 + z0;
          s = a + b; ans = s + c;
          expr = a + ' + ' + b + ' + ' + c + ' = ?';
          steps = '먼저 ' + a + ' + ' + b + ' = ' + s + '이고, ' + s + ' + ' + c + ' = ' + ans + '이에요.';
        } else {                     /* a - b - c (받아내림 없음) */
          var p1 = ri(rng, 3, 9), q1 = ri(rng, 1, p1 - 1), r1 = ri(rng, 1, p1 - q1);
          var p0 = ri(rng, 0, 9), q0 = ri(rng, 0, p0), r0 = ri(rng, 0, p0 - q0);
          a = p1 * 10 + p0; b = q1 * 10 + q0; c = r1 * 10 + r0;
          var guard2 = 0;
          while (a - b - c < 1 && guard2++ < 100) {
            p0 = ri(rng, 0, 9); q0 = ri(rng, 0, p0); r0 = ri(rng, 0, p0 - q0);
            a = p1 * 10 + p0; b = q1 * 10 + q0; c = r1 * 10 + r0;
          }
          if (a - b - c < 1) { p1 = 9; q1 = 3; r1 = 2; p0 = 9; q0 = 3; r0 = 2; a = 99; b = 33; c = 22; }
          s = a - b; ans = s - c;
          expr = a + ' - ' + b + ' - ' + c + ' = ?';
          steps = '먼저 ' + a + ' - ' + b + ' = ' + s + '이고, ' + s + ' - ' + c + ' = ' + ans + '예요.';
        }
        return finish(rng, expr, String(ans), numWrongs(ans, [a, b, c]), steps);
      }
    },
    {
      unit: 'd-m7', id: 'box_eq', stage: 4,
      make: function (rng) {
        var a1 = ri(rng, 1, 8), b1 = ri(rng, 1, 9 - a1);
        var a0 = ri(rng, 0, 9), b0 = ri(rng, 0, 9 - a0);
        var a = a1 * 10 + a0, b = b1 * 10 + b0, c = a + b;
        var mode = ri(rng, 0, 3), q, ans, explain;
        if (mode === 0) {
          q = a + ' + □ = ' + c + ' 에서 □에 알맞은 수는?';
          ans = b;
          explain = c + '에서 ' + a + '를 빼면 ' + b + '이에요. ' + a + ' + ' + b + ' = ' + c + '이므로 □는 ' + b + '이에요.';
        } else if (mode === 1) {
          q = '□ + ' + b + ' = ' + c + ' 에서 □에 알맞은 수는?';
          ans = a;
          explain = c + '에서 ' + b + '를 빼면 ' + a + '이에요. ' + a + ' + ' + b + ' = ' + c + '이므로 □는 ' + a + '이에요.';
        } else if (mode === 2) {
          q = c + ' - □ = ' + b + ' 에서 □에 알맞은 수는?';
          ans = a;
          explain = '□는 ' + c + '에서 ' + b + '를 뺀 수예요. ' + c + ' - ' + b + ' = ' + a + '이므로 □는 ' + a + '이에요.';
        } else {
          q = '□ - ' + a + ' = ' + b + ' 에서 □에 알맞은 수는?';
          ans = c;
          explain = '□는 ' + b + '에 ' + a + '를 더한 수예요. ' + b + ' + ' + a + ' = ' + c + '이므로 □는 ' + c + '이에요.';
        }
        return finish(rng, q, String(ans), numWrongs(ans, [a, b, c]), explain);
      }
    },

    /* ---------- 다온 · 덧셈과 뺄셈(2) ---------- */
    {
      unit: 'd-m8', id: 'carry_add', stage: 1,
      make: function (rng) {
        var a = ri(rng, 2, 9), b = ri(rng, 11 - a, 9);
        var ans = a + b, make10 = 10 - a, rest = b - make10;
        return finish(rng,
          a + ' + ' + b + ' = ?', String(ans),
          numWrongs(ans, [a, b, ans + 2, ans - 2]),
          a + ' + ' + b + ' = ' + ans + '이에요. ' + a + ' + ' + make10 + ' = 10이 되도록 만들면 10 + ' + rest + ' = ' + ans + '예요.');
      }
    },
    {
      unit: 'd-m8', id: 'borrow_sub', stage: 2,
      make: function (rng) {
        var ones = ri(rng, 1, 8);
        var a = 10 + ones;
        var b = ri(rng, ones + 1, 9);
        var ans = a - b, left = 10 - b;
        return finish(rng,
          a + ' - ' + b + ' = ?', String(ans),
          numWrongs(ans, [a, b, ans + 2, ans - 2]),
          a + ' - ' + b + ' = ' + ans + '이에요. 10 - ' + b + ' = ' + left + '이고, ' + left + ' + ' + ones + ' = ' + ans + '이에요.');
      }
    },
    {
      unit: 'd-m8', id: 'make_ten_add', stage: 3,
      make: function (rng) {
        var mode = ri(rng, 0, 2);
        var a = ri(rng, 1, 9);
        var q, ans, explain;
        if (mode === 0) {
          ans = 10 - a;
          q = '□ + ' + a + ' = 10 에서 □에 알맞은 수는?';
          explain = '□와 ' + a + '의 합이 10이에요. 10 - ' + a + ' = ' + ans + '이므로 □는 ' + ans + '예요.';
          return finish(rng, q, String(ans), numWrongs(ans, [a, 10]), explain);
        }
        var b = 10 - a, c = ri(rng, 1, 9);
        if (mode === 1) {
          ans = 10 + c;
          q = a + ' + ' + b + ' + ' + c + ' = ?';
          explain = a + ' + ' + b + ' = 10이고, 10 + ' + c + ' = ' + ans + '이에요.';
        } else {
          ans = 10 - c;
          q = a + ' + ' + b + ' - ' + c + ' = ?';
          explain = a + ' + ' + b + ' = 10이고, 10 - ' + c + ' = ' + ans + '이에요.';
        }
        return finish(rng, q, String(ans), numWrongs(ans, [a, b, c, 10]), explain);
      }
    },
    {
      unit: 'd-m8', id: 'word_carry_box', stage: 4,
      make: function (rng) {
        var a = ri(rng, 5, 9), b = ri(rng, 11 - a, 9);
        var c = a + b, make10 = 10 - a, rest = b - make10;
        var mode = ri(rng, 0, 2), q, ans, wrongs, explain;
        if (mode === 0) {
          var item = pick(rng, ['사탕', '구슬', '딱지', '젤리']);
          ans = c + '개';
          q = '처음에 ' + item + ' ' + a + '개가 있었는데 ' + b + '개를 더 받았어요. 모두 몇 개일까요?';
          wrongs = [(c + 1) + '개', (c - 1) + '개', (c + 2) + '개', (c - 2) + '개', (c + 10) + '개'];
          explain = a + ' + ' + b + ' = ' + c + '이에요. ' + a + ' + ' + make10 + ' = 10이 되도록 만들면 10 + ' + rest + ' = ' + c + '개예요.';
        } else if (mode === 1) {
          ans = String(a);
          q = '□ + ' + b + ' = ' + c + ' 에서 □에 알맞은 수는?';
          wrongs = numWrongs(a, [b, c]);
          explain = '□는 ' + c + ' - ' + b + ' = ' + a + '이에요. ' + a + ' + ' + b + ' = ' + c + '이므로 □는 ' + a + '이에요.';
        } else {
          ans = String(b);
          q = a + ' + □ = ' + c + ' 에서 □에 알맞은 수는?';
          wrongs = numWrongs(b, [a, c]);
          explain = '□는 ' + c + ' - ' + a + ' = ' + b + '이에요. ' + a + ' + ' + b + ' = ' + c + '이므로 □는 ' + b + '이에요.';
        }
        return finish(rng, q, ans, wrongs, explain);
      }
    },

    /* ---------- 다온 · 시계 보기와 규칙 찾기 ---------- */
    {
      unit: 'd-m9', id: 'clock_read', stage: 1,
      make: function (rng) {
        var h = ri(rng, 1, 12), nx = h % 12 + 1, pv = (h + 10) % 12 + 1;
        if (ri(rng, 0, 1) === 0) {
          var ans = h + '시';
          return finish(rng,
            '긴바늘이 12를 가리키고 짧은바늘이 가리키는 숫자가 ' + h + '일 때, 지금은 몇 시일까요?',
            ans, [nx + '시', h + '시 30분', pv + '시', (h + 5) % 12 + 1 + '시'],
            '긴바늘이 12를 가리키면 몇 시 정각이에요. 짧은바늘이 숫자 ' + h + '을 가리키므로 ' + ans + '예요.');
        }
        var ans2 = h + '시 30분';
        return finish(rng,
          '긴바늘이 6을 가리키고 짧은바늘이 숫자 ' + h + '와 숫자 ' + nx + ' 사이를 가리킬 때, 지금은 몇 시 몇 분일까요?',
          ans2, [h + '시', nx + '시 30분', nx + '시', pv + '시 30분'],
          '긴바늘이 6을 가리키면 30분이에요. 짧은바늘이 ' + h + '와 ' + nx + ' 사이에 있으므로 ' + ans2 + '이에요.');
      }
    },
    {
      unit: 'd-m9', id: 'clock_shift', stage: 2,
      make: function (rng) {
        function fmt(hh, hf) { return hf ? hh + '시 30분' : hh + '시'; }
        var h = ri(rng, 1, 12), half = ri(rng, 0, 1) ? 30 : 0;
        var mode = ri(rng, 0, 3);
        var nx = h % 12 + 1, pv = (h + 10) % 12 + 1;
        var ah, ahalf, phrase, explain;
        if (mode === 0) {
          ah = nx; ahalf = half; phrase = '1시간 후는';
          explain = fmt(h, half) + '에서 1시간이 지나면 ' + fmt(ah, ahalf) + (ahalf ? '이에요.' : '예요.');
        } else if (mode === 1) {
          ah = pv; ahalf = half; phrase = '1시간 전은';
          explain = fmt(h, half) + '보다 1시간 전은 ' + fmt(ah, ahalf) + (ahalf ? '이에요.' : '예요.');
        } else if (mode === 2) {
          if (half === 0) { ah = h; ahalf = 30; } else { ah = nx; ahalf = 0; }
          phrase = '30분 후는';
          explain = fmt(h, half) + '에서 30분이 지나면 ' + fmt(ah, ahalf) + (ahalf ? '이에요.' : '예요.');
        } else {
          if (half === 30) { ah = h; ahalf = 0; } else { ah = pv; ahalf = 30; }
          phrase = '30분 전은';
          explain = fmt(h, half) + '보다 30분 전은 ' + fmt(ah, ahalf) + (ahalf ? '이에요.' : '예요.');
        }
        var ans = fmt(ah, ahalf), ahNx = ah % 12 + 1, ahPv = (ah + 10) % 12 + 1;
        var q = '지금은 ' + fmt(h, half) + (half ? '이에요. ' : '예요. ') + phrase + ' ' + (ahalf ? '몇 시 몇 분' : '몇 시') + '일까요?';
        var wrongs = [fmt(ah, ahalf ? 0 : 30), fmt(ahNx, ahalf), fmt(ahPv, ahalf ? 0 : 30), fmt(ahNx, ahalf ? 0 : 30)];
        return finish(rng, q, ans, wrongs, explain);
      }
    },
    {
      unit: 'd-m9', id: 'pattern_next', stage: 3,
      make: function (rng) {
        var mode = ri(rng, 0, 2);
        if (mode === 0) {
          var shapes = shuffle(['★', '●', '▲', '■', '♥'], rng);
          var len = ri(rng, 0, 1) ? 2 : 3;
          var seq = [], i;
          if (len === 2) { for (i = 0; i < 5; i++) seq.push(shapes[i % 2]); }
          else { for (i = 0; i < 7; i++) seq.push(shapes[i % 3]); }
          var ansS = shapes[1];
          var q = seq.join(', ') + ', □ 순서로 놓여 있어요. □에 알맞은 모양은?';
          var ex = len === 2
            ? '모양이 ' + shapes[0] + ', ' + shapes[1] + ' 순서로 되풀이되는 규칙이에요. □에는 ' + ansS + ' 모양이 와요.'
            : '모양이 ' + shapes[0] + ', ' + shapes[1] + ', ' + shapes[2] + ' 순서로 되풀이되는 규칙이에요. □에는 ' + ansS + ' 모양이 와요.';
          return finish(rng, q, ansS, [shapes[0], shapes[2], shapes[3]], ex);
        }
        function cop(n) {
          var d = n % 10;
          return (d === 0 || d === 2 || d === 4 || d === 5 || d === 9) ? '예요.' : '이에요.';
        }
        var k = ri(rng, 2, 5), s, terms = [];
        if (mode === 1) {
          s = ri(rng, 1, 9);
          for (var j = 0; j < 4; j++) terms.push(s + j * k);
          var ans = s + 4 * k;
          return finish(rng,
            terms.join(', ') + ', □ 순서로 수가 놓여 있어요. □에 알맞은 수는?',
            String(ans), numWrongs(ans, [terms[3], ans + k, ans - k, ans + 1]),
            k + '씩 커지는 규칙이에요. ' + terms[3] + '보다 ' + k + ' 큰 수는 ' + ans + cop(ans));
        }
        s = ri(rng, 4 * k + 5, 4 * k + 20);
        for (var t = 0; t < 4; t++) terms.push(s - t * k);
        var ansD = s - 4 * k;
        return finish(rng,
          terms.join(', ') + ', □ 순서로 수가 놓여 있어요. □에 알맞은 수는?',
          String(ansD), numWrongs(ansD, [terms[3], ansD + k, ansD - k, ansD - 1]),
          k + '씩 작아지는 규칙이에요. ' + terms[3] + '보다 ' + k + ' 작은 수는 ' + ansD + cop(ansD));
      }
    },
    {
      unit: 'd-m9', id: 'clock_word', stage: 4,
      make: function (rng) {
        function fmt(hh, hf) { return hf ? hh + '시 30분' : hh + '시'; }
        var h = ri(rng, 1, 12), nx = h % 12 + 1;
        var mode = ri(rng, 0, 3);
        var ah, ahalf, q, explain;
        if (mode === 0) {
          ah = nx; ahalf = 0;
          q = '다온이는 ' + h + '시 30분에 책 읽기를 시작해서 30분 동안 읽었어요. 다 읽은 때는 몇 시일까요?';
          explain = h + '시 30분에서 30분이 지나면 ' + fmt(ah, ahalf) + '예요.';
        } else if (mode === 1) {
          ah = nx; ahalf = 0;
          q = '아빠가 ' + h + '시에 집을 출발해서 1시간 후에 회사에 도착했어요. 회사에 도착한 때는 몇 시일까요?';
          explain = h + '시에서 1시간이 지나면 ' + fmt(ah, ahalf) + '예요.';
        } else if (mode === 2) {
          ah = h; ahalf = 30;
          q = '지훈이는 ' + h + '시에 숙제를 시작해서 30분 동안 했어요. 숙제를 마친 때는 몇 시 몇 분일까요?';
          explain = h + '시에서 30분이 지나면 ' + fmt(ah, ahalf) + '이에요.';
        } else {
          ah = h; ahalf = 0;
          q = '다온이는 ' + h + '시 30분에 도착했는데 30분 동안 걸어왔어요. 출발한 때는 몇 시일까요?';
          explain = h + '시 30분보다 30분 전은 ' + fmt(ah, ahalf) + '예요.';
        }
        var ans = fmt(ah, ahalf);
        var wrongs = [fmt(ah, ahalf ? 0 : 30), fmt(ah % 12 + 1, ahalf), fmt((ah + 10) % 12 + 1, ahalf ? 0 : 30), fmt((ah + 10) % 12 + 1, ahalf)];
        return finish(rng, q, ans, wrongs, explain);
      }
    }
  ];

  /* ---------------- 바깥으로 내보내는 API ---------------- */
  var GEN = {
    templates: TEMPLATES,
    list: function (unitId) {
      return TEMPLATES.filter(function (t) { return t.unit === unitId; });
    },
    has: function (unitId) { return this.list(unitId).length > 0; },
    stages: function (unitId) {
      var out = [];
      this.list(unitId).forEach(function (t) { if (out.indexOf(t.stage) < 0) out.push(t.stage); });
      return out.sort();
    },
    /* 같은 시드 → 항상 같은 문제 */
    make: function (tpl, seed) {
      var rng = mulberry32(seed);
      var r = tpl.make(rng);
      r.stage = tpl.stage;
      r.gen = tpl.id;
      r.qid = 'gen|' + tpl.unit + '|' + tpl.id + '|' + seed;
      return r;
    },
    /* 단원·단계에 맞는 변형 문제 묶음 (avoid = 이미 낸 qid 집합) */
    variants: function (unitId, stages, perTemplate, avoid) {
      var out = [];
      var pool = this.list(unitId).filter(function (t) { return stages.indexOf(t.stage) >= 0; });
      pool.forEach(function (tpl) {
        for (var i = 0; i < perTemplate; i++) {
          var made = null;
          for (var tryN = 0; tryN < 6; tryN++) {
            var seed = (Math.floor(Math.random() * 0xFFFFFFFF) >>> 0) || 1;
            var v = null;
            try { v = GEN.make(tpl, seed); } catch (e) { continue; }  /* 만들 수 없는 변형은 건너뜀 */
            if (!avoid || !avoid[v.qid]) { made = v; break; }
          }
          if (made) out.push(made);
        }
      });
      return out;
    }
  };

  global.KP = global.KP || {};
  global.KP.gen = GEN;
})(window);
