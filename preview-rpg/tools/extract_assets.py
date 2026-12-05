# -*- coding: utf-8 -*-
"""참고 이미지에서 RPG 그래픽 요소를 잘라 미리보기용 에셋으로 만든다.

원본: attachments/2026-12-05/17669-618f351d531b4ee0b09311708ba16f94.jpg (1672x941)
결과: preview-rpg/img/*.jpg|png

2026-12-05 수정
 - hero-boy.png: cv2 BGR 데이터를 RGBA로 잘못 넘겨 색이 반전되던 문제 수정
   (cv2.COLOR_BGR2RGBA), 명판 잔여 하늘색 조각 제거
 - 상태창 프레임(frame-name/xp/pts) 추가 — 원본 픽셀에서 뽑은 색으로 재구성
 - 다온 캐릭터(hero-girl.png) 추가
"""
import os
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from collections import deque

SRC = '/workspace/attachments/2026-12-05/17669-618f351d531b4ee0b09311708ba16f94.jpg'
OUT = os.path.join(os.path.dirname(__file__), '..', 'img')
os.makedirs(OUT, exist_ok=True)

im = Image.open(SRC).convert('RGB')
src = np.array(im).astype(int)


def up(img, scale=2, method=Image.NEAREST):
    return img.resize((img.width * scale, img.height * scale), method)


def save_jpg(img, name, scale=2, q=92):
    up(img, scale).save(os.path.join(OUT, name), quality=q, subsampling=1)
    print('jpg', name, up(img, scale).size)


def save_png(img, name, scale=2):
    up(img, scale, Image.LANCZOS).save(os.path.join(OUT, name))
    print('png', name, up(img, scale).size)


# ---------------------------------------------------------------- 1. 배경 풍경
land = im.crop((878, 92, 1388, 290))
save_jpg(land, 'bg-land.jpg', scale=4, q=88)

# ---------------------------------------------------------------- 2. 캐릭터(지훈)
cv2im = cv2.imread(SRC)
crop = cv2im[96:292, 96:306].copy()
h, w = crop.shape[:2]
mask = np.zeros((h, w), np.uint8)
cv2.ellipse(mask, (108, 100), (88, 88), 0, 0, 360, 3, -1)
cv2.circle(mask, (105, 90), 30, 1, -1)
mask[0:6, 0:6] = 0
mask[0:6, w - 6:w] = 0
mask[h - 6:h, 0:6] = 0
mask[h - 6:h, w - 6:w] = 0
mask[h - 12:h, 0:w] = 0
bgd, fgd = np.zeros((1, 65), np.float64), np.zeros((1, 65), np.float64)
cv2.grabCut(crop, mask, None, bgd, fgd, 6, cv2.GC_INIT_WITH_MASK)
bw = np.where((mask == 2) | (mask == 0), 0, 1).astype('uint8')
bw = cv2.morphologyEx(bw, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))

# ★ 핵심 수정: BGR → RGBA (예전엔 BGR2BGRA 로 넘겨 R/B 가 뒤집혀 있었다)
char = cv2.cvtColor(crop, cv2.COLOR_BGR2RGBA)
char[:, :, 3] = bw * 255


def flood_clear(arr, seed_yx, target, tol=70):
    hh, ww, _ = arr.shape
    seen = np.zeros((hh, ww), bool)
    q = deque([seed_yx])
    n = 0
    while q:
        y, x = q.popleft()
        if y < 0 or x < 0 or y >= hh or x >= ww or seen[y, x]:
            continue
        p = arr[y, x]
        if p[3] < 200:
            continue
        if np.abs(p[:3].astype(int) - target).max() > tol:
            continue
        seen[y, x] = True
        arr[y, x, 3] = 0
        n += 1
        q.extend([(y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)])
    return n


# 명판의 연한 하늘색 조각이 남지 않게 지운다
flood_clear(char.astype(np.int16), (145, 160), np.array([100, 230, 235]))
char = char.astype(np.uint8)
alpha = (char[:, :, 3] > 128).astype(np.uint8)
dist = cv2.distanceTransform(alpha, cv2.DIST_L2, 3)
white = (char[:, :, 2] > 195) & (char[:, :, 1] > 200) & (char[:, :, 0] > 200)
kill = (alpha == 1) & (dist <= 2.5) & white
char[kill, 3] = 0

# 오른팔 옆에 붙어 남은 명판 하늘색/은색 조각 제거
yy, xx = np.mgrid[0:h, 0:w]
zone = (xx >= 136) & (xx <= 188) & (yy >= 104) & (yy <= 178)
r_, g_, b_ = char[:, :, 0].astype(int), char[:, :, 1].astype(int), char[:, :, 2].astype(int)
cyan = (b_ >= 195) & (g_ >= 195)
greyish = (np.minimum(np.minimum(r_, g_), b_) >= 150) & ((np.maximum(np.maximum(r_, g_), b_) - np.minimum(np.minimum(r_, g_), b_)) <= 45)
char[zone & (cyan | greyish), 3] = 0

# 혼자 떠 있는 1~2픽셀 잔여물 제거 (본체와 이어진 덩어리만 남긴다)
solid = (char[:, :, 3] > 128).astype(np.uint8)
n_lab, lab, stats, _ = cv2.connectedComponentsWithStats(solid, 8)
keep = np.zeros_like(solid)
for i in range(1, n_lab):
    if stats[i, cv2.CC_STAT_AREA] >= 25:
        keep[lab == i] = 1
char[keep == 0, 3] = 0

boy = Image.fromarray(char)
boy.resize((boy.width * 2, boy.height * 2), Image.NEAREST).save(os.path.join(OUT, 'hero-boy.png'))
print('png hero-boy.png', (boy.width * 2, boy.height * 2))

# ---------------------------------------------------------------- 3. 다온 캐릭터(상반신)
girl = Image.open('/workspace/work/kids-planner/img/girl.png').convert('RGBA')
gx0, gy0, gx1, gy1 = 25, 0, 395, 560
bust = girl.crop((gx0, gy0, gx1, gy1))
bust.save(os.path.join(OUT, 'hero-girl.png'))
print('png hero-girl.png', bust.size)

# ---------------------------------------------------------------- 4. 보물상자
chest = im.crop((1000, 388, 1190, 496)).convert('RGBA')
cw, ch = chest.size
yy, xx = np.mgrid[0:ch, 0:cw]
nx = (xx - cw / 2) / (cw / 2)
ny = (yy - ch * 0.56) / (ch * 0.52)
r = np.sqrt(nx ** 2 + ny ** 2)
a = np.clip((1.02 - r) / 0.28, 0, 1)
a = (a ** 0.85 * 255).astype(np.uint8)
chest.putalpha(Image.fromarray(a))
up(chest, 3).save(os.path.join(OUT, 'chest.png'))
print('png chest.png', up(chest, 3).size)

# ---------------------------------------------------------------- 5~7. 탐험 월드
save_jpg(im.crop((108, 716, 380, 846)), 'world-hanja.jpg', scale=3)
save_jpg(im.crop((474, 716, 722, 846)), 'world-english.jpg', scale=3)
save_jpg(im.crop((850, 716, 1082, 846)), 'world-math.jpg', scale=3)

# ---------------------------------------------------------------- 8. 코인
coin = im.crop((1402, 152, 1448, 202)).convert('RGBA')
cw, ch = coin.size
yy, xx = np.mgrid[0:ch, 0:cw]
r = np.sqrt(((xx - 22.8) / 20.6) ** 2 + ((yy - 25.2) / 21.8) ** 2)
a = np.clip((1.0 - r) / 0.10, 0, 1)
al = Image.fromarray((a * 255).astype('uint8')).filter(ImageFilter.GaussianBlur(0.5))
coin.putalpha(al)
up(coin, 4).save(os.path.join(OUT, 'coin.png'))
print('png coin.png', up(coin, 4).size)

# ---------------------------------------------------------------- 9. 잔디·석조 바닥
save_jpg(im.crop((0, 874, 1672, 940)), 'ground.jpg', scale=2, q=90)

# ---------------------------------------------------------------- 10. 상태창 프레임
# 원본 패널에서 뽑은 색으로 프레임을 재구성한다(글자는 HTML 로 올림).
S = 3
SILVER = (242, 249, 255)
STEEL = (166, 202, 230)
EDGE = (8, 22, 42)
INK = (14, 52, 92)


def beveled(x0, y0, x1, y1, c):
    return [(x0 + c, y0), (x1 - c, y0), (x1, y0 + c), (x1, y1 - c),
            (x1 - c, y1), (x0 + c, y1), (x0, y1 - c), (x0, y0 + c)]


def lerp(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def panel(w, h, top, mid, bot, bw=6, c=18, divider=None, name='panel.png'):
    W, H = w * S, h * S
    C = c * S
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for inset, col in [(0, EDGE + (255,)), (1 * S, SILVER + (255,)),
                       (3 * S, STEEL + (255,)), (bw * S - 1 * S, INK + (255,))]:
        d.polygon(beveled(inset, inset, W - 1 - inset, H - 1 - inset,
                          max(2, C - inset // 2)), fill=col)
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
    if divider:
        dy = y0 + (y1 - y0) // 2
        d.line([(x0 + 12 * S, dy), (x1 - 12 * S, dy)], fill=(10, 34, 62, 230), width=2 * S)
    img.save(os.path.join(OUT, name))
    print('png', name, img.size)


# 명판 — 이름·학년·레벨 (원본 240x150)
panel(240, 150, (23, 62, 110), (22, 58, 96), (18, 50, 84), 6, 18, name='frame-name.png')
# 경험치 판 — 원본 700x92
panel(700, 92, (18, 56, 92), (14, 46, 78), (9, 33, 56), 6, 16, name='frame-xp.png')
# 포인트 박스 — 원본 270x122, 가운데 구분선
panel(270, 122, (16, 40, 78), (11, 30, 62), (8, 24, 50), 5, 16, divider=True, name='frame-pts.png')
