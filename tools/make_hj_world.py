#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""한자 탐험 월드 배경(img/hj-world.svg) 생성기.

마인크래프트풍 픽셀 아트 풍경: 하늘·구름·기와 한옥·벚꽃나무·돌담·석등·비석·잔디.
외부 이미지 없이 SVG 사각형만으로 그려 오프라인에서도 깨끗하게 보이도록 한다.
"""
import random

W, H = 1600, 1000
random.seed(20261204)
out = []
add = out.append

add(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" preserveAspectRatio="xMidYMax slice" shape-rendering="crispEdges">')

# ---------------- 하늘 ----------------
add('<defs>')
add('<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">'
    '<stop offset="0" stop-color="#63bfe6"/>'
    '<stop offset="0.45" stop-color="#8fd4ef"/>'
    '<stop offset="0.75" stop-color="#c4ecfa"/>'
    '<stop offset="1" stop-color="#d9f4fd"/></linearGradient>')
add('<linearGradient id="glow" x1="0" y1="0" x2="0" y2="1">'
    '<stop offset="0" stop-color="#ffe9a8" stop-opacity="0"/>'
    '<stop offset="1" stop-color="#ffe9a8" stop-opacity=".85"/></linearGradient>')
add('</defs>')
add(f'<rect width="{W}" height="{H}" fill="url(#sky)"/>')

# ---------------- 구름 ----------------
def cloud(cx, cy, s=20, tone='#ffffff', shade='#dcf1fb'):
    """픽셀 구름: 작은 사각형 더미."""
    rows = [(0, 3), (1, 2), (2, 1), (3, 0), (4, 0), (5, 1)]
    # 위쪽 뭉게
    blocks = [(-5, 0, 3, 1), (-4, -1, 2, 1), (-1, -2, 4, 1), (3, -1, 2, 1), (5, 0, 2, 1)]
    for bx, by, bw, bh in blocks:
        add(f'<rect x="{cx + bx * s}" y="{cy + by * s}" width="{bw * s}" height="{bh * s}" fill="{tone}"/>')
    add(f'<rect x="{cx - 5 * s}" y="{cy}" width="{12 * s}" height="{2 * s}" fill="{tone}"/>')
    add(f'<rect x="{cx - 5 * s}" y="{cy + 2 * s}" width="{12 * s}" height="{s}" fill="{shade}"/>')
    add(f'<rect x="{cx - 3 * s}" y="{cy + 3 * s}" width="{8 * s}" height="{s}" fill="{shade}" opacity=".7"/>')

cloud(180, 120, 20)
cloud(560, 78, 16)
cloud(1010, 108, 22)
cloud(1400, 70, 18)
cloud(1320, 190, 12)
cloud(690, 210, 12)

# ---------------- 먼 산 ----------------
def ridge(points, fill):
    add(f'<path d="{" ".join(("M" if i == 0 else "L") + f"{x} {y}" for i, (x, y) in enumerate(points))} L{W} {H} L0 {H} Z" fill="{fill}"/>')

ridge([(0, 430), (90, 400), (180, 420), (250, 380), (340, 410), (430, 372), (520, 404), (620, 366), (720, 400),
       (820, 368), (930, 404), (1040, 372), (1140, 404), (1250, 378), (1360, 408), (1470, 380), (W, 404)],
      '#8ec7dd')
ridge([(0, 470), (120, 448), (250, 466), (380, 440), (520, 462), (660, 438), (800, 464), (950, 442),
       (1100, 466), (1250, 444), (1400, 468), (W, 452)], '#7ab9c9')
# 가까운 초록 언덕 (한옥 뒤)
ridge([(0, 640), (100, 612), (210, 634), (330, 604), (450, 630), (580, 600), (700, 626), (840, 598),
       (980, 628), (1120, 602), (1260, 630), (1400, 606), (W, 628)], '#8ccf6a')
ridge([(0, 720), (140, 694), (290, 716), (430, 688), (580, 714), (730, 690), (880, 716), (1030, 692),
       (1180, 718), (1330, 694), (W, 714)], '#77c057')

# ---------------- 기와 한옥 ----------------
# 지붕: 위에서 아래로 계단식 처마
roof_top, roof_bot = 150, 300
add(f'<rect x="470" y="{roof_top - 26}" width="660" height="26" fill="#332d5c"/>')          # 용마루
add(f'<rect x="470" y="{roof_top - 34}" width="660" height="8" fill="#4a4378"/>')
add(f'<rect x="452" y="{roof_top - 34}" width="18" height="34" fill="#4a4378"/>')
add(f'<rect x="1130" y="{roof_top - 34}" width="18" height="34" fill="#4a4378"/>')
# 지붕 몸통 (계단식)
steps = [(470, 660), (446, 708), (422, 756), (398, 804)]
y = roof_top
for i, (x, w) in enumerate(steps):
    h = 38
    add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#413a70"/>')
    # 기와 줄무늬
    for tx in range(x + 6, x + w - 4, 22):
        add(f'<rect x="{tx}" y="{y + 4}" width="10" height="{h - 8}" fill="#544c8a"/>')
        add(f'<rect x="{tx}" y="{y + 4}" width="10" height="4" fill="#6a61a4"/>')
    add(f'<rect x="{x}" y="{y + h - 5}" width="{w}" height="5" fill="#2e2952"/>')
    y += h
# 처마 끝 (하얀 선 + 들린 귀퉁이)
add(f'<rect x="392" y="{y}" width="816" height="7" fill="#efe6da"/>')
add(f'<rect x="380" y="{y - 10}" width="14" height="17" fill="#efe6da"/>')
add(f'<rect x="1206" y="{y - 10}" width="14" height="17" fill="#efe6da"/>')
add(f'<rect x="368" y="{y - 22}" width="14" height="14" fill="#efe6da"/>')
add(f'<rect x="1218" y="{y - 22}" width="14" height="14" fill="#efe6da"/>')
# 벽체
wall_y = y + 7
add(f'<rect x="430" y="{wall_y}" width="740" height="430" fill="#f2e5c8"/>')
add(f'<rect x="430" y="{wall_y}" width="740" height="10" fill="#c9a06a"/>')
# 기둥
for px in (446, 590, 734, 878, 1022, 1136):
    add(f'<rect x="{px}" y="{wall_y}" width="22" height="430" fill="#a8453a"/>')
    add(f'<rect x="{px}" y="{wall_y}" width="7" height="430" fill="#c45b4c"/>')
# 창살
for wx in (640, 790, 940):
    add(f'<rect x="{wx}" y="{wall_y + 56}" width="120" height="130" fill="#e6d2ab"/>')
    for gx in range(wx + 8, wx + 120, 22):
        add(f'<rect x="{gx}" y="{wall_y + 56}" width="8" height="130" fill="#a87a45"/>')
    for gy in range(wall_y + 66, wall_y + 186, 30):
        add(f'<rect x="{wx}" y="{gy}" width="120" height="8" fill="#a87a45"/>')
# 마루 · 계단
add(f'<rect x="430" y="{wall_y + 430}" width="740" height="26" fill="#c9a06a"/>')
add(f'<rect x="430" y="{wall_y + 456}" width="740" height="14" fill="#a87b46"/>')
add(f'<rect x="700" y="{wall_y + 400}" width="200" height="30" fill="#8a5a34"/>')
for sx in range(706, 896, 20):
    add(f'<rect x="{sx}" y="{wall_y + 400}" width="6" height="30" fill="#6b4024"/>')

# 현판
add('<rect x="742" y="312" width="116" height="52" fill="#2b2340"/>')
add('<rect x="748" y="318" width="104" height="40" fill="none" stroke="#d8b05a" stroke-width="4"/>')
add('<text x="800" y="352" text-anchor="middle" font-family="\'Noto Serif KR\',\'Batang\',serif" font-size="34" fill="#f0c86a">漢</text>')

# ---------------- 벚꽃나무 (왼쪽) ----------------
add('<rect x="86" y="300" width="34" height="600" fill="#6b4326"/>')
add('<rect x="86" y="300" width="12" height="600" fill="#83552f"/>')
add('<rect x="118" y="360" width="90" height="22" fill="#6b4326"/>')
add('<rect x="196" y="330" width="20" height="70" fill="#6b4326"/>')
add('<rect x="60" y="420" width="60" height="20" fill="#6b4326"/>')
add('<rect x="24" y="400" width="20" height="60" fill="#6b4326"/>')
add('<rect x="160" y="300" width="20" height="80" fill="#6b4326"/>')

def blossom(cx, cy, r, tone):
    for _ in range(r):
        bx = cx + random.randint(-r, r) * 9
        by = cy + random.randint(-int(r * 0.8), int(r * 0.8)) * 9
        sz = random.choice([10, 10, 16, 18])
        add(f'<rect x="{bx}" y="{by}" width="{sz}" height="{sz}" fill="{tone}" opacity="{random.choice([0.85, 0.95, 1])}"/>')

# 가지
add('<rect x="120" y="392" width="120" height="18" fill="#6b4326"/>')
add('<rect x="228" y="360" width="18" height="50" fill="#6b4326"/>')
add('<rect x="246" y="340" width="58" height="16" fill="#6b4326"/>')
add('<rect x="0" y="360" width="96" height="16" fill="#6b4326"/>')
add('<rect x="296" y="260" width="16" height="96" fill="#6b4326"/>')

for cx, cy, r in ((40, 170, 8), (140, 110, 9), (250, 190, 7), (330, 250, 5), (60, 280, 7), (180, 230, 8),
                  (280, 320, 6), (110, 70, 6), (215, 130, 6), (20, 380, 4), (320, 190, 4)):
    blossom(cx, cy, r, '#ffc4da')
for cx, cy, r in ((70, 150, 6), (170, 160, 7), (270, 220, 5), (110, 240, 6), (40, 220, 5), (200, 300, 5), (300, 270, 4)):
    blossom(cx, cy, r, '#ffe2ee')
for cx, cy, r in ((95, 190, 4), (205, 150, 4), (55, 320, 4), (250, 260, 3), (140, 300, 3), (330, 220, 3)):
    blossom(cx, cy, r, '#ff9ec8')

# ---------------- 오른쪽 돌담 ----------------
add('<rect x="1382" y="500" width="218" height="420" fill="#8d949e"/>')
for by in range(500, 920, 34):
    off = 0 if (by // 34) % 2 == 0 else 26
    for bx in range(1382 - off, 1600, 52):
        add(f'<rect x="{bx}" y="{by}" width="48" height="30" fill="#a3abb5"/>')
        add(f'<rect x="{bx}" y="{by}" width="48" height="5" fill="#bcc4cc"/>')
        if random.random() < 0.22:
            add(f'<rect x="{bx + random.randint(4, 30)}" y="{by + random.randint(10, 22)}" width="10" height="8" fill="#6fae54"/>')

# ---------------- 비석 (오른쪽 아래) ----------------
add('<rect x="1452" y="700" width="140" height="40" fill="#7f8791"/>')
add('<rect x="1464" y="420" width="116" height="290" fill="#aab3bd"/>')
add('<rect x="1464" y="420" width="116" height="10" fill="#c6cdd4"/>')
add('<rect x="1464" y="420" width="10" height="290" fill="#bcc4cc"/>')
add('<rect x="1474" y="400" width="96" height="20" fill="#95a0aa"/>')
add('<text x="1522" y="590" text-anchor="middle" font-family="\'Noto Serif KR\',\'Batang\',serif" font-size="84" fill="#6d7883">漢</text>')
add('<text x="1522" y="668" text-anchor="middle" font-family="\'Noto Serif KR\',\'Batang\',serif" font-size="56" fill="#7b8792">字</text>')

# ---------------- 석등 ----------------
lx = 1310
add(f'<rect x="{lx}" y="740" width="96" height="26" fill="#7f8791"/>')
add(f'<rect x="{lx + 10}" y="766" width="76" height="14" fill="#6c747e"/>')
add(f'<rect x="{lx + 36}" y="640" width="24" height="100" fill="#98a1aa"/>')
add(f'<rect x="{lx + 30}" y="626" width="36" height="18" fill="#87909a"/>')
add(f'<rect x="{lx + 6}" y="580" width="84" height="48" fill="#8d949e"/>')
add(f'<rect x="{lx + 16}" y="588" width="64" height="32" fill="#ffd977"/>')
add(f'<rect x="{lx + 16}" y="588" width="64" height="32" fill="url(#glow)"/>')
add(f'<rect x="{lx + 28}" y="596" width="40" height="16" fill="#fff3c4"/>')
add(f'<rect x="{lx - 4}" y="560" width="104" height="22" fill="#5a5478"/>')
add(f'<rect x="{lx + 8}" y="548" width="80" height="14" fill="#6b648c"/>')
add(f'<rect x="{lx + 34}" y="534" width="28" height="14" fill="#7d769c"/>')

# ---------------- 잔디 · 흙 ----------------
ground = 880
add(f'<rect x="0" y="{ground}" width="{W}" height="{H - ground}" fill="#8a5a34"/>')
# 잔디 윗면 픽셀 노치
x = 0
while x < W:
    w = random.choice([16, 16, 24, 32])
    gtop = ground - random.choice([0, 0, 8, 16, 24])
    add(f'<rect x="{x}" y="{gtop}" width="{w}" height="{ground + 26 - gtop}" fill="#63bb46"/>')
    add(f'<rect x="{x}" y="{gtop}" width="{w}" height="10" fill="#7fd45e"/>')
    x += w
add(f'<rect x="0" y="{ground + 26}" width="{W}" height="16" fill="#4e9c36"/>')
# 흙 얼룩
for _ in range(280):
    bx = random.randint(0, W - 12)
    by = random.randint(ground + 44, H - 12)
    add(f'<rect x="{bx}" y="{by}" width="{random.choice([8, 12, 16])}" height="{random.choice([8, 10])}" '
        f'fill="{random.choice(["#75492a", "#9a6a40", "#6b4024"])}"/>')
# 돌
for _ in range(14):
    bx = random.randint(0, W - 30)
    by = random.randint(ground + 60, H - 24)
    add(f'<rect x="{bx}" y="{by}" width="26" height="16" fill="#9b9488"/>')
    add(f'<rect x="{bx}" y="{by}" width="26" height="5" fill="#b3ada1"/>')

# ---------------- 꽃 · 풀 ----------------
def flower(cx, cy, petal, core='#ffe066'):
    for dx, dy in ((0, -8), (-8, 0), (8, 0), (0, 8)):
        add(f'<rect x="{cx + dx}" y="{cy + dy}" width="8" height="8" fill="{petal}"/>')
    add(f'<rect x="{cx}" y="{cy}" width="8" height="8" fill="{core}"/>')

for cx in (128, 300, 470, 620, 860, 1180, 1290, 1440, 1560):
    cy = ground - random.choice([4, 8, 14])
    add(f'<rect x="{cx + 3}" y="{cy}" width="4" height="18" fill="#3f8a2c"/>')
    flower(cx, cy - 6, random.choice(['#ff9ec8', '#ffffff', '#ffd1e3', '#c9a6ff']))

for _ in range(60):
    gx = random.randint(0, W - 8)
    gy = ground - random.randint(0, 12)
    add(f'<rect x="{gx}" y="{gy - 10}" width="6" height="12" fill="#4e9c36"/>')

# ---------------- 기단(돌 받침) · 풀더미 ----------------
add('<rect x="392" y="760" width="816" height="120" fill="#b3ac9c"/>')
add('<rect x="392" y="760" width="816" height="10" fill="#cdc6b4"/>')
for by in range(776, 880, 26):
    off = 0 if (by // 26) % 2 == 0 else 34
    for bx in range(392 - off, 1208, 68):
        add(f'<rect x="{bx}" y="{by}" width="64" height="22" fill="#a49d8d"/>')
        add(f'<rect x="{bx}" y="{by}" width="64" height="5" fill="#bab3a2"/>')
# 계단
add('<rect x="744" y="800" width="112" height="80" fill="#8d949e"/>')
for sy in (800, 826, 852):
    add(f'<rect x="744" y="{sy}" width="112" height="10" fill="#b3ac9c"/>')
# 풀더미 (기단 옆)
for bx, by, bw, bh in ((360, 830, 40, 40), (1210, 820, 46, 50), (330, 858, 34, 26), (1250, 862, 40, 22)):
    add(f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" fill="#4f9f3a"/>')
    add(f'<rect x="{bx}" y="{by}" width="{bw}" height="8" fill="#6cc24a"/>')

# ---------------- 흰 강아지 (왼쪽 아래, 작게) ----------------
add('<g transform="translate(70,790)">')
add('<rect x="0" y="34" width="72" height="40" fill="#f7f4ec"/>')
add('<rect x="44" y="14" width="44" height="44" fill="#f7f4ec"/>')
add('<rect x="56" y="0" width="12" height="20" fill="#e7e0d2"/>')
add('<rect x="74" y="0" width="12" height="20" fill="#e7e0d2"/>')
add('<rect x="78" y="30" width="8" height="8" fill="#3a3230"/>')
add('<rect x="64" y="44" width="8" height="6" fill="#e07a8a"/>')
add('<rect x="0" y="74" width="14" height="18" fill="#e7e0d2"/>')
add('<rect x="56" y="74" width="14" height="18" fill="#e7e0d2"/>')
add('<rect x="86" y="40" width="14" height="10" fill="#f7f4ec"/>')
add('</g>')

add('</svg>')

with open('img/hj-world.svg', 'w', encoding='utf-8') as f:
    f.write('\n'.join(out))
print('wrote img/hj-world.svg', sum(len(s) for s in out), 'chars')
