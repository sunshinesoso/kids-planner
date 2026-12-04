"""아이 화면 마인크래프트 RPG 월드 배경(img/kid-world.svg) 생성

하늘·구름·언덕·폭포·나무·잔디·석조 바닥·등불을 블록 느낌으로 그린다.
외부 CDN 없이 로컬 SVG 한 장으로 쓴다.
"""
import os
import random

W, H = 1600, 1000
random.seed(20261204)

out = []
a = out.append


def rect(x, y, w, h, fill, op=None, extra=''):
    o = f' opacity="{op}"' if op is not None else ''
    a(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}"{o}{extra}/>')


def poly(pts, fill, op=None):
    o = f' opacity="{op}"' if op is not None else ''
    a(f'<polygon points="{pts}" fill="{fill}"{o}/>')


def cloud(x, y, s=1.0, op=0.95):
    g = f'<g fill="#ffffff" opacity="{op}" shape-rendering="crispEdges">'
    blocks = [(0, 18, 74, 20), (10, 6, 52, 16), (22, -2, 30, 12), (62, 12, 34, 16), (-14, 24, 30, 12)]
    g += ''.join(f'<rect x="{x + bx * s:.0f}" y="{y + by * s:.0f}" width="{bw * s:.0f}" height="{bh * s:.0f}"/>'
                 for bx, by, bw, bh in blocks)
    g += '</g>'
    a(g)


def tree(x, y, h=1.0, leaf=('#5bc45a', '#3f9c44', '#2c7a35')):
    """y = 잔디에 닿는 나무 밑동"""
    tw = int(26 * h)
    th = int(96 * h)
    rect(x - tw // 2, y - th, tw, th, '#8a5a2c')
    rect(x - tw // 2, y - th, 8, th, '#a4703a', .9)
    rect(x + tw // 2 - 8, y - th, 8, th, '#6e4520', .9)
    # 잎: 블록 3단
    cw = int(150 * h)
    ch = int(34 * h)
    top = y - th - ch * 2
    for i, (shrink, col) in enumerate(((0, leaf[1]), (16, leaf[0]), (34, leaf[1]))):
        ww = cw - shrink * 2
        rect(x - ww // 2, top + i * ch, ww, ch, col)
        rect(x - ww // 2, top + i * ch, ww, 6, leaf[2], .45)
    rect(x - cw // 4, top - ch // 2, cw // 2, ch // 2, leaf[0])
    rect(x - cw // 4, top - ch // 2, cw // 2, 5, '#7ddc72', .5)


def lantern(x, y):
    """석조 기둥 + 등불 (y = 바닥)"""
    rect(x - 13, y - 118, 26, 118, '#6d7887')
    rect(x - 13, y - 118, 8, 118, '#8b97a6', .9)
    rect(x - 13, y - 118, 26, 12, '#525d6c')
    rect(x - 22, y - 118, 44, 10, '#4c5665')
    # 등불 몸통
    rect(x - 17, y - 168, 34, 46, '#3f3122')
    rect(x - 13, y - 163, 26, 36, '#ffd76a')
    rect(x - 9, y - 158, 18, 27, '#fff0b8')
    rect(x - 22, y - 174, 44, 9, '#2f2618')
    rect(x - 5, y - 184, 10, 12, '#2f2618')
    # 빛 번짐
    a(f'<circle cx="{x}" cy="{y - 145}" r="52" fill="#ffe08a" opacity="0.22"/>')
    a(f'<circle cx="{x}" cy="{y - 145}" r="26" fill="#ffe08a" opacity="0.25"/>')


def flower(x, y, s=1.0):
    a(f'<g opacity="0.95"><rect x="{x}" y="{y - 10 * s:.0f}" width="{max(2, 2 * s):.0f}" height="{10 * s:.0f}" fill="#3f8f3a"/>'
      f'<rect x="{x - 7 * s:.0f}" y="{y - 16 * s:.0f}" width="{6 * s:.0f}" height="{6 * s:.0f}" fill="#ffffff"/>'
      f'<rect x="{x + 2 * s:.0f}" y="{y - 16 * s:.0f}" width="{6 * s:.0f}" height="{6 * s:.0f}" fill="#ffffff"/>'
      f'<rect x="{x - 3 * s:.0f}" y="{y - 21 * s:.0f}" width="{6 * s:.0f}" height="{6 * s:.0f}" fill="#ffffff"/>'
      f'<rect x="{x - 2 * s:.0f}" y="{y - 15 * s:.0f}" width="{4 * s:.0f}" height="{4 * s:.0f}" fill="#ffd05a"/></g>')


def grass_edge(x0, x1, y, seed_col='#78d05e'):
    """잔디 윗면의 블록 요철"""
    x = x0
    while x < x1:
        w = random.choice([14, 16, 18, 20, 22, 24])
        h = random.choice([0, 6, 6, 12, 12, 18])
        if h:
            rect(x, y - h, w, h, seed_col)
            rect(x, y - h, w, 4, '#9ae884', .8)
        x += w


a(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" preserveAspectRatio="xMidYMax slice">')
a('<defs>')
a('<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">'
  '<stop offset="0" stop-color="#7fcdf7"/><stop offset="0.55" stop-color="#b7e6ff"/>'
  '<stop offset="1" stop-color="#ddf4ff"/></linearGradient>')
a('<linearGradient id="water" x1="0" y1="0" x2="0" y2="1">'
  '<stop offset="0" stop-color="#8ad8ef"/><stop offset="1" stop-color="#c8f2fb"/></linearGradient>')
a('<linearGradient id="ground" x1="0" y1="0" x2="0" y2="1">'
  '<stop offset="0" stop-color="#6cc256"/><stop offset="0.5" stop-color="#54ac45"/>'
  '<stop offset="1" stop-color="#3f8f38"/></linearGradient>')
a('</defs>')

# ---------- 하늘 ----------
rect(0, 0, W, 640, 'url(#sky)')
# 햇빛 번짐
a('<circle cx="1330" cy="80" r="220" fill="#fff8d8" opacity="0.35"/>')
a('<circle cx="1330" cy="80" r="120" fill="#ffffff" opacity="0.3"/>')

# ---------- 구름 ----------
cloud(180, 96, 1.2)
cloud(660, 60, 0.9)
cloud(1010, 132, 1.05, 0.9)
cloud(1360, 210, 0.8, 0.85)
cloud(420, 226, 0.7, 0.8)
cloud(860, 300, 0.55, 0.65)

# ---------- 먼 봉우리 (블록 계단) ----------
def peak(cx, base, h, w, col, op=0.55, steps=6):
    sh = h / steps
    for i in range(steps):
        ww = w * (1 - i / steps * 0.82)
        rect(cx - ww / 2, base - (i + 1) * sh, ww, sh + 1, col, op)

peak(120, 520, 150, 250, '#8fc0b2', .45)
peak(360, 520, 110, 210, '#86b9ab', .45)
peak(620, 520, 170, 280, '#8fc0b2', .4)
peak(1420, 520, 160, 260, '#8fc0b2', .45)
peak(1560, 520, 120, 200, '#86b9ab', .4)

# ---------- 폭포 언덕 ----------
rect(980, 360, 380, 204, '#68b356', .95)
rect(980, 360, 380, 14, '#8ade72', .9)
rect(1000, 400, 130, 164, '#5fb04e')
rect(1210, 400, 150, 164, '#5fb04e')
for i in range(6):
    rect(1000 + i * 22, 380 + (i % 2) * 12, 16, 12, '#7ecb6b', .7)
for i in range(6):
    rect(1220 + i * 22, 392 + (i % 2) * 12, 16, 12, '#7ecb6b', .7)
# 물줄기
rect(1140, 316, 96, 250, '#57b6d8', .98)
rect(1152, 316, 30, 250, 'url(#water)')
rect(1196, 316, 18, 250, '#d8f6ff', .85)
for i in range(13):
    rect(1150, 324 + i * 19, 76, 5, '#ffffff', .38)
# 물가 돌
for i, (dx, dy) in enumerate([(-14, 0), (100, 0), (-10, 220), (104, 232), (-18, 120), (108, 128)]):
    rect(1138 + dx, 330 + dy, 18, 16, '#8d98a6')
    rect(1138 + dx, 330 + dy, 18, 4, '#b4bfcc')
rect(1124, 560, 128, 18, '#d8f6ff', .95)

# ---------- 중간 언덕 (블록 능선) ----------
def ridge(y0, amp, col, op=1.0, step=80):
    x = 0
    while x < W:
        h = random.choice([0, amp // 2, amp])
        rect(x, y0 - h, step + 1, amp + 40, col, op)
        x += step

ridge(508, 44, '#6cba58')
ridge(534, 28, '#5fb04e')
ridge(548, 14, '#54a546')
for i in range(40):
    x = random.randint(20, W - 20)
    rect(x, random.randint(500, 540), random.choice([8, 10, 12]), 6, '#7ecb6b', .55)

# ---------- 폭포 아래 냇가 ----------
rect(1120, 574, 260, 22, '#a8e4f6', .9)
rect(1150, 570, 200, 16, '#c8f2fb', .95)
rect(1380, 582, 220, 12, '#a8e4f6', .5)

# ---------- 잔디 땅 ----------
rect(0, 560, W, 250, 'url(#ground)')
rect(0, 560, W, 10, '#8ade72', .9)
# 흙층
rect(0, 690, W, 120, '#9a6a3e')
rect(0, 690, W, 10, '#7d5230', .8)
for i in range(90):
    x = random.randint(0, W - 12)
    y = random.randint(700, 800)
    rect(x, y, random.choice([9, 12, 15]), random.choice([6, 8]), random.choice(['#8a5c33', '#ab7847', '#7a4f2c']), .7)
# 잔디 가장자리 요철
grass_edge(0, W, 560)

# ---------- 냇가 물결 ----------
for i in range(10):
    rect(1130 + i * 16, 578 + (i % 3) * 4, 10, 3, '#ffffff', .45)

# ---------- 나무 ----------
tree(120, 585, 1.6)
tree(360, 566, 0.95)
tree(1480, 585, 1.5)
tree(1290, 566, 0.85)
tree(700, 570, 0.8)
tree(950, 572, 0.75)
tree(210, 566, 0.5)
tree(560, 566, 0.45)
tree(1600, 566, 0.55)

# ---------- 석조 바닥 ----------
STONE_Y = 810
rect(0, STONE_Y, W, H - STONE_Y, '#8d98a6')
rect(0, STONE_Y, W, 6, '#6d7887')
bw, bh = 96, 46
row = 0
y = STONE_Y + 6
while y < H:
    offset = (bw // 2) if row % 2 else 0
    x = -offset
    while x < W:
        tone = random.choice(['#98a3b1', '#8f9aa8', '#9da8b6', '#8792a0'])
        rect(x + 3, y + 3, bw - 6, bh - 6, tone)
        rect(x + 3, y + 3, bw - 6, 4, '#b4bfcc', .55)   # 윗면 하이라이트
        rect(x + 3, y + bh - 7, bw - 6, 4, '#6f7a89', .6)  # 아랫면 그림자
        # 돌 결
        if random.random() < 0.35:
            rect(x + 14, y + 16, random.choice([10, 14, 18]), 4, '#7c8796', .5)
        if random.random() < 0.22:
            rect(x + 40, y + 26, 12, 6, '#7c8796', .45)
        x += bw
    y += bh
    row += 1
# 이끼 낀 돌
for i in range(14):
    x = random.randint(0, W - 30)
    yy = random.randint(STONE_Y + 12, H - 30)
    rect(x, yy, random.choice([16, 22, 28]), random.choice([6, 8]), '#6fae55', .5)

# ---------- 등불 ----------
lantern(88, 810)
lantern(1520, 810)

# ---------- 꽃 ----------
for i in range(22):
    x = random.randint(20, W - 20)
    y = random.choice([560, 566, 572, 578])
    if 1000 < x < 1400:
        continue
    flower(x, y, random.choice([1.0, 1.15, 1.3]))

a('</svg>')

path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'img', 'kid-world.svg')
os.makedirs(os.path.dirname(path), exist_ok=True)
with open(path, 'w', encoding='utf-8') as f:
    f.write('\n'.join(out))
print('wrote', path, os.path.getsize(path), 'bytes')
