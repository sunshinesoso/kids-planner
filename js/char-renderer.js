/* ============================================================
   공통 캐릭터 렌더러 (시안)
   로그인 화면 · 아이 홈 히어로 · 내 캐릭터 화면이 모두 이 한 함수로
   같은 캐릭터를 그린다. 아이가 상점에서 산 꾸미기(모자·고글·옷·펫·
   칭호·테두리·무기·갑옷·망토)를 장착한 그대로 어디서나 똑같이 보여 준다.

   사용: KP.char.render('jihun', { h: 320, showTitle: true })
   ============================================================ */
(function (global) {
  'use strict';
  var S = global.Store;
  var KP = global.KP = global.KP || {};

  /* ---------- 캐릭터 원본 그림과 부위 기준점 ----------
     a = 각 부위를 캐릭터 상자(그림 전체) 안에서 % 로 잡은 값.
     x: 가로 중심 %, y: 위에서부터 %, w: 상자 너비 대비 %, h: 상자 높이 대비 %,
     b: 아래에서부터 % (펫처럼 바닥에 붙는 것) */
  var ART = {
    /* 지훈이는 2026-12-07에 그림을 좌우 반전해 오른쪽을 보게 바꿨다(img/char-jihun.png 자체를 반전).
       그래서 꾸미기 좌표도 반전 전 값의 거울(100 − x)로 옮겼다 — 머리·어깨·손 위치가 그림과 그대로 맞는다. */
    jihun: {
      name: '지훈', src: 'img/char-jihun.png', w: 590, h: 900,
      a: {
        hat:    { x: 53,   y: -1,   w: 29 },
        eyes:   { x: 50,   y: 16,   w: 30 },
        armor:  { x: 53,   y: 36,   w: 34, h: 22 },
        cape:   { x: 52,   y: 32,   w: 84, h: 40 },
        weapon: { x: 34,   y: 44,   h: 32 },
        pet:    { x: -10,  b: 0,    h: 17 },
        title:  { x: 52,   y: -2 }
      }
    },
    daon: {
      name: '다온', src: 'img/char-daon.png', w: 628, h: 900,
      a: {
        hat:    { x: 51,   y: 5,    w: 26 },
        eyes:   { x: 52,   y: 19,   w: 29 },
        armor:  { x: 50,   y: 38,   w: 32, h: 18 },
        cape:   { x: 50,   y: 34,   w: 74, h: 36 },
        weapon: { x: 87,   y: 20,   h: 30 },
        pet:    { x: -8,   b: 0,    h: 16 },
        title:  { x: 50,   y: 2 }
      }
    }
  };

  /* 장착 슬롯 — 그리는 순서(뒤 → 앞) */
  var ORDER = ['cape', 'armor', 'hat', 'eyes', 'weapon', 'pet'];

  /* '하늘색 옷'처럼 원본 그림의 옷 영역만 색을 바꾼 레이어.
     원본과 같은 크기·같은 자리에 놓기만 하면 어떤 화면에서든 똑같이 입혀진다. */
  var OUTFIT = {
    diaOutfit: { jihun: 'img/outfit-jihun.png', daon: 'img/outfit-daon.png' }
  };

  function shopItem(id) {
    if (!id) return null;
    var list = (S && S.state && S.state.shop) || [];
    for (var i = 0; i < list.length; i++) if (list[i].id === id) return list[i];
    return null;
  }

  /* 아이가 지금 장착한 상태 — 저장된 값 그대로 (없으면 빈 슬롯) */
  function equippedOf(id) {
    var eq = {};
    try {
      var c = S && S.child(id);
      eq = (c && c.equipped) || {};
    } catch (e) { eq = {}; }
    var out = {
      hat: eq.hat || '', eyes: eq.eyes || '', outfit: eq.outfit || '', title: eq.title || '',
      frame: eq.frame || '', weapon: eq.weapon || '', armor: eq.armor || '', cape: eq.cape || '',
      pet: eq.pet || ''
    };
    /* 예전 저장값: 고글은 '모자' 칸에 들어 있었다 → 눈(고글) 칸으로 옮겨 그린다 */
    if (out.hat === 'goggles' && !out.eyes) { out.eyes = 'goggles'; out.hat = ''; }
    return out;
  }

  /* 한 부위 그리기 */
  function layer(kind, it, art, opts) {
    if (!it || !it.icon) return '';
    var a = art.a[kind] || {};
    var style = '';
    var px = (kind === 'pet' && opts && opts.petLeft != null) ? opts.petLeft : a.x;
    if (a.b !== undefined) {
      style = 'left:' + px + '%;bottom:' + a.b + '%;' + (a.h ? 'height:' + a.h + '%;' : '');
    } else {
      style = 'left:' + a.x + '%;top:' + a.y + '%;' + (a.w ? 'width:' + a.w + '%;' : '') +
        (a.h ? 'height:' + a.h + '%;' : '');
    }
    var cls = 'kc-layer kc-' + kind + ' kc-' + kind + '-' + it.id;
    return '<span class="' + cls + '" style="' + style + '"><img src="' + it.icon + '" alt="" draggable="false"></span>';
  }

  /* 칭호 — 캐릭터 위 금색 띠 (화면에서 이름판으로 대신 보여 줄 때는 showTitle:false) */
  function titleTag(it, art) {
    if (!it || !it.title) return '';
    var a = art.a.title || { x: 50, y: 0 };
    return '<span class="kc-title" style="left:' + a.x + '%;top:' + a.y + '%">🏅 ' + esc(it.title) + '</span>';
  }

  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }

  /* 본체 + 꾸미기 전체 */
  function render(id, opts) {
    opts = opts || {};
    var art = ART[id] || ART.jihun;
    var eq = equippedOf(id);
    var hat = shopItem(eq.hat);
    var eyes = shopItem(eq.eyes);
    var outfit = shopItem(eq.outfit);
    var title = shopItem(eq.title);
    var frame = shopItem(eq.frame);
    var weapon = shopItem(eq.weapon);
    var armor = shopItem(eq.armor);
    var cape = shopItem(eq.cape);
    var pet = shopItem(eq.pet);

    var h = opts.h || 260;
    var cls = 'kp-char kp-char-' + id +
      (frame ? ' framed' : '') +
      (opts.cls ? ' ' + opts.cls : '');

    var bodyFilter = [];
    /* 무지개 테두리 — 캐릭터 실루엣을 따라 도는 색빛 */
    if (frame) bodyFilter.push('drop-shadow(0 0 4px rgba(255,150,220,.9))',
      'drop-shadow(0 0 9px rgba(185,140,255,.85))',
      'drop-shadow(0 0 16px rgba(124,224,255,.5))');
    bodyFilter.push('drop-shadow(0 10px 10px rgba(8,24,18,.28))');

    var attrs = '';
    if (opts.act) attrs = ' data-act="' + opts.act + '"' + (opts.view ? ' data-view="' + opts.view + '"' : '');
    var aria = opts.label ? ' role="button" tabindex="0" aria-label="' + esc(opts.label) + '"' : '';

    var out = '';
    out += '<span class="' + cls + '" style="' + (opts.h ? 'height:' + h + 'px;' : '') + (opts.style || '') + '"' + attrs + aria + '>';
    out += layer('cape', cape, art, opts);
    out += '<span class="kc-body"><img class="kc-body-img" src="' + art.src + '" alt="' + esc(opts.alt || (art.name + ' 캐릭터')) + '"' +
      ' style="filter:' + bodyFilter.join(' ') + '" draggable="false">' +
      (outfit && OUTFIT[outfit.id] ? '<img class="kc-outfit-img" src="' + OUTFIT[outfit.id][id] + '" alt="" draggable="false">' : '') +
      '</span>';
    out += layer('armor', armor, art, opts);
    out += layer('hat', hat, art, opts);
    out += layer('eyes', eyes, art, opts);
    out += layer('weapon', weapon, art, opts);
    if (!opts.noPet) out += layer('pet', pet, art, opts);
    if (opts.showTitle !== false) out += titleTag(title, art);
    if (frame) out += '<span class="kc-spark" aria-hidden="true"></span>';
    out += '</span>';
    return out;
  }

  KP.char = {
    ART: ART,
    ORDER: ORDER,
    item: shopItem,
    equipped: equippedOf,
    render: render
  };
  KP.char.HTML = render;
})(window);
