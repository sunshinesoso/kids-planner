# -*- coding: utf-8 -*-
"""원본 참고 이미지에서 로고·아이콘·미션 카드 틀을 뽑아 미리보기 에셋으로 만든다.

원본: attachments/2026-12-05/17669-618f351d531b4ee0b09311708ba16f94.jpg (1672x941)
결과: preview-rpg/img/*.png

아이콘은 테두리에서 시작하는 flood fill 로 배경(plate gradient)을 지운다.
plate 가 그라데이션이라 한 가지 색으로 keying 하면 판이 남기 때문.
"""
import os
from collections import deque
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

SRC = '/workspace/attachments/2026-12-05/17669-618f351d531b4ee0b09311708ba16f94.jpg'
OUT = os.path.join(os.path.dirname(__file__), '..', 'img')
os.makedirs(OUT, exist_ok=True)
im = Image.open(SRC).convert('RGB')


def flood_bg(a, tol=14):
    """테두리에서 이웃 색과 비슷한 픽셀을 따라가며 배경을 표시."""
    h, w, _ = a.shape
    seen = np.zeros((h, w), bool)
    q = deque()
    for x in range(w):
        q.append((0, x)); q.append((h - 1, x))
    for y in range(h):
        q.append((y, 0)); q.append((y, w - 1))
    while q:
        y, x = q.popleft()
        if y < 0 or x < 0 or y >= h or x >= w or seen[y, x]:
            continue
        seen[y, x] = True
        p = a[y, x].astype(int)
        for ny, nx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
            if 0 <= ny < h and 0 <= nx < w and not seen[ny, nx]:
                if np.abs(a[ny, nx].astype(int) - p).max() <= tol:
                    q.append((ny, nx))
    return seen


def components(mask, min_ratio=0.10):
    h, w = mask.shape
    lbl = np.zeros((h, w), int)
    n = 0
    areas = []
    for sy in range(h):
        for sx in range(w):
            if mask[sy, sx] and lbl[sy, sx] == 0:
                n += 1
                q = deque([(sy, sx)])
                lbl[sy, sx] = n
                cnt = 0
                while q:
                    y, x = q.popleft()
                    cnt += 1
                    for ny, nx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1),
                                   (y + 1, x + 1), (y - 1, x - 1), (y + 1, x - 1), (y - 1, x + 1)):
                        if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and lbl[ny, nx] == 0:
                            lbl[ny, nx] = n
                            q.append((ny, nx))
                areas.append(cnt)
    if not areas:
        return mask
    biggest = max(areas)
    out = np.zeros((h, w), bool)
    for i, ar in enumerate(areas, 1):
        if ar >= biggest * min_ratio:
            out |= (lbl == i)
    return out


def save_icon(name, box, scale=3, tol=14, trim=True, mode='dist'):
    x0, y0, x1, y1 = box
    crop = im.crop((x0, y0, x1, y1))
    a = np.array(crop)
    if mode == 'vgrad':
        # 위·아래 3줄을 plate 색으로 보고 세로로 보간 → plate(그라데이션) 제거
        h, w, _ = a.shape
        top = np.median(a[0:3].reshape(-1, 3), axis=0)
        bot = np.median(a[-3:].reshape(-1, 3), axis=0)
        t = (np.arange(h) / max(1, h - 1))[:, None, None]
        bgimg = (top[None, None, :] * (1 - t) + bot[None, None, :] * t)
        d = np.sqrt(((a.astype(int) - bgimg.astype(int)) ** 2).sum(2))
        fg = components(d > tol, 0.20)
    elif mode == 'dist':
        pts = [a[0, 0], a[0, -1], a[-1, 0], a[-1, -1]]
        bgc = np.median(np.array(pts), axis=0)
        d = np.sqrt(((a.astype(int) - bgc) ** 2).sum(2))
        fg = components(d > 40, 0.20)
    else:
        fg = components(~flood_bg(a, tol), 0.22)
    if not trim:
        fg = np.ones(a.shape[:2], bool)
    ys, xs = np.where(fg)
    if len(ys) == 0:
        raise SystemExit('empty icon ' + name)
    pad = 1
    y0b, y1b = max(0, ys.min() - pad), min(fg.shape[0], ys.max() + 1 + pad)
    x0b, x1b = max(0, xs.min() - pad), min(fg.shape[1], xs.max() + 1 + pad)
    alpha = (fg[y0b:y1b, x0b:x1b] * 255).astype('uint8')
    rgb = a[y0b:y1b, x0b:x1b]
    img = Image.fromarray(np.dstack([rgb, alpha]), 'RGBA')
    img.putalpha(img.getchannel('A').filter(ImageFilter.GaussianBlur(0.45)))
    img = img.resize((img.width * scale, img.height * scale), Image.LANCZOS)
    img.save(os.path.join(OUT, name + '.png'))
    print('icon', name, img.size)


def rounded_mask(size, r):
    w, h = size
    m = Image.new('L', (w * 4, h * 4), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, w * 4 - 1, h * 4 - 1], radius=r * 4, fill=255)
    return m.resize((w, h), Image.LANCZOS)


def save_plate(name, box, scale=3, r=13):
    crop = im.crop(box)
    img = crop.convert('RGBA')
    img.putalpha(rounded_mask(img.size, r))
    img = img.resize((img.width * scale, img.height * scale), Image.LANCZOS)
    img.save(os.path.join(OUT, name + '.png'))
    print('plate', name, img.size)


def save_logo():
    box = (18, 8, 246, 92)
    crop = im.crop(box)
    a = np.array(crop).astype(int)
    r, g, b = a[:, :, 0], a[:, :, 1], a[:, :, 2]
    sky = (b > 130) & (b >= r - 6) & (g > r - 10)
    white = (r > 198) & (g > 205) & (b > 205)
    green = (g > 70) & (g > r + 22) & (g > b + 30)
    bgr = sky | white | green
    h, w = bgr.shape
    lbl = -np.ones((h, w), int)
    q = deque()
    for x in range(w):
        q.append((0, x)); q.append((h - 1, x))
    for y in range(h):
        q.append((y, 0)); q.append((y, w - 1))
    cur = 0
    while q:
        y, x = q.popleft()
        if y < 0 or x < 0 or y >= h or x >= w or lbl[y, x] != -1 or not bgr[y, x]:
            continue
        lbl[y, x] = cur
        q.extend([(y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)])
    alpha = np.where(lbl >= 0, 0, 255).astype('uint8')
    rgba = np.dstack([np.array(crop), alpha])
    img = Image.fromarray(rgba, 'RGBA')
    ys, xs = np.where(alpha > 0)
    img = img.crop((max(0, xs.min() - 1), max(0, ys.min() - 1), xs.max() + 2, ys.max() + 2))
    img.putalpha(img.getchannel('A').filter(ImageFilter.GaussianBlur(0.5)))
    img = img.resize((img.width * 3, img.height * 3), Image.LANCZOS)
    img.save(os.path.join(OUT, 'logo.png'))
    print('logo', img.size)


def panel(w, h, top, mid, bot, edge, silver, bw=6, c=18, name='panel.png', S=3):
    def beveled(x0, y0, x1, y1, c):
        return [(x0 + c, y0), (x1 - c, y0), (x1, y0 + c), (x1, y1 - c),
                (x1 - c, y1), (x0 + c, y1), (x0, y1 - c), (x0, y0 + c)]

    def lerp(a, b, t):
        return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))

    W, H = w * S, h * S
    C = c * S
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for inset, col in [(0, edge + (255,)), (1 * S, silver + (255,)), (3 * S, silver + (255,))]:
        d.polygon(beveled(inset, inset, W - 1 - inset, H - 1 - inset, max(2, C - inset // 2)), fill=col)
    inner = bw * S
    x0, y0, x1, y1 = inner, inner, W - 1 - inner, H - 1 - inner
    grad = Image.new('RGB', (x1 - x0 + 1, y1 - y0 + 1))
    gd = ImageDraw.Draw(grad)
    gh = grad.height
    for i in range(gh):
        t = i / max(1, gh - 1)
        col = lerp(top, mid, t / .5) if t < .5 else lerp(mid, bot, (t - .5) / .5)
        gd.line([(0, i), (grad.width, i)], fill=col)
    m = Image.new('L', img.size, 0)
    ImageDraw.Draw(m).polygon(beveled(x0, y0, x1, y1, max(2, C - inner // 2)), fill=255)
    img.paste(grad, (x0, y0), m.crop((x0, y0, x1 + 1, y1 + 1)))
    img.save(os.path.join(OUT, name))
    print('panel', name, img.size)


save_logo()

# --- 상단 메뉴 아이콘 -------------------------------------------------
save_plate('mb-home', (334, 23, 471, 84), scale=3, r=11)
save_plate('mb-learn', (472, 23, 679, 84), scale=3, r=11)
save_plate('mb-mission', (682, 23, 835, 84), scale=3, r=11)
save_plate('mb-sched', (839, 23, 989, 84), scale=3, r=11)
save_plate('mb-book', (992, 23, 1141, 84), scale=3, r=11)
save_plate('mb-shop', (1145, 23, 1335, 84), scale=3, r=11)
save_plate('ic-bell', (1534, 22, 1590, 78))
save_plate('ic-gear', (1596, 20, 1652, 76))
save_icon('ic-gem', (1394, 202, 1456, 254))

# --- 학습 현황 아이콘 -------------------------------------------------
save_icon('ic-hanja', (1224, 372, 1278, 422))
save_icon('ic-abc', (1222, 436, 1278, 484))
save_icon('ic-math', (1220, 499, 1282, 551))
save_icon('ic-reading', (1222, 528, 1288, 598))

# --- 초록 2x2 아이콘 -------------------------------------------------
save_icon('ic-textbooks', (1191, 669, 1264, 732))
save_icon('ic-chart', (1422, 669, 1484, 732))
save_icon('ic-chest2', (1182, 770, 1256, 834))
save_icon('ic-pad2', (1410, 772, 1494, 838))

# --- 지훈 캐릭터 (흰 외곽선 보존) --------------------------------------
def save_boy():
    box = (66, 86, 314, 298)
    crop = im.crop(box)
    a = np.array(crop).astype(int)
    r, g, b = a[:, :, 0], a[:, :, 1], a[:, :, 2]
    sky = (b > 140) & (b >= r - 12) & (g > r - 25)
    green = (g > 60) & (g > r + 16) & (g > b + 16)
    navy = (a.max(2) < 115) & (b >= r)
    cand = sky | green | navy
    h, w = cand.shape
    bg = np.zeros((h, w), bool)
    q = deque()
    for x in range(w):
        q.append((0, x)); q.append((h - 1, x))
    for y in range(h):
        q.append((y, 0)); q.append((y, w - 1))
    while q:
        y, x = q.popleft()
        if y < 0 or x < 0 or y >= h or x >= w or bg[y, x] or not cand[y, x]:
            continue
        bg[y, x] = True
        q.extend([(y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)])
    # 흰 외곽선은 배경에 닿은 부분부터 2px까지 깎아 낸다
    white = (r > 205) & (g > 205) & (b > 205)
    for _ in range(2):
        nb = np.zeros_like(bg)
        nb[1:, :] |= bg[:-1, :]
        nb[:-1, :] |= bg[1:, :]
        nb[:, 1:] |= bg[:, :-1]
        nb[:, :-1] |= bg[:, 1:]
        bg |= white & nb
    fg = ~bg
    # 구멍 메우기
    lbl = np.zeros((h, w), int)
    n = 0
    for sy in range(h):
        for sx in range(w):
            if not fg[sy, sx] and lbl[sy, sx] == 0:
                n += 1
                qq = deque([(sy, sx)])
                lbl[sy, sx] = n
                touch = False
                while qq:
                    y, x = qq.popleft()
                    if y in (0, h - 1) or x in (0, w - 1):
                        touch = True
                    for ny, nx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                        if 0 <= ny < h and 0 <= nx < w and not fg[ny, nx] and lbl[ny, nx] == 0:
                            lbl[ny, nx] = n
                            qq.append((ny, nx))
                if not touch:
                    fg |= (lbl == n)
    fg = components(fg, 0.22)
    ys, xs = np.where(fg)
    alpha = (fg * 255).astype('uint8')
    img = Image.fromarray(np.dstack([np.array(crop), alpha]), 'RGBA')
    img = img.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
    img.putalpha(img.getchannel('A').filter(ImageFilter.GaussianBlur(0.45)))
    img = img.resize((img.width * 3, img.height * 3), Image.LANCZOS)
    img.save(os.path.join(OUT, 'hero-boy.png'))
    print('boy', img.size)


save_boy()

# --- 카드 제목 판 (원본 그대로) ---------------------------------------
save_icon('title-sched', (54, 316, 300, 383), scale=3, tol=13)
save_icon('title-mission', (464, 314, 752, 386), scale=3, tol=13)
save_icon('title-learn', (1226, 322, 1508, 394), scale=3, tol=13)

# --- 미션 카드 틀 (나무·크림) ----------------------------------------
panel(300, 300, (253, 247, 233), (250, 241, 220), (243, 230, 201),
      edge=(112, 70, 28), silver=(219, 181, 120), bw=6, c=16, name='card-frame-wood.png')
# --- 파란 제목 판 ------------------------------------------------------
panel(200, 40, (58, 92, 140), (36, 72, 118), (26, 54, 92),
      edge=(10, 24, 44), silver=(126, 176, 220), bw=3, c=10, name='title-blue2.png')
