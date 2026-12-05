"""아이 홈 상단 종·설정 아이콘과 학습 현황 수학 아이콘을 픽셀아트 PNG로 새로 만든다.

기존 ic-bell.png / ic-gear.png 는 남색 사각 타일과 하늘색 모서리가 이미지에 박혀 있었고
ic-bell 은 빨간 배지("1")까지 그려져 있어 CSS 배지와 겹쳤다. ic-math.png 는 빈 흰 판이었다.
이 스크립트는 배경 투명·배지 없는 아이콘을 36×36 격자로 그려 4배(144×144)로 저장한다.

사용: python tools/make_icons.py
"""
import os
import numpy as np
from PIL import Image

IMG = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'img')
G = 36          # 격자 크기
SCALE = 4       # 144×144


# ---------------------------------------------------------------- 공통 도구
def blank():
    return np.zeros((G, G), dtype=bool)


def rows(mask, table):
    """table: {y: (x0, x1)} — 양 끝 포함으로 채운다"""
    for y, (x0, x1) in table.items():
        mask[y, x0:x1 + 1] = True
    return mask


def dilate(mask, n=1):
    out = mask.copy()
    for _ in range(n):
        p = np.pad(out, 1, constant_values=False)
        out = (p[0:-2, 0:-2] | p[0:-2, 1:-1] | p[0:-2, 2:] |
               p[1:-1, 0:-2] | p[1:-1, 1:-1] | p[1:-1, 2:] |
               p[2:, 0:-2] | p[2:, 1:-1] | p[2:, 2:])
    return out


def shade(mask, color_at):
    """mask 픽셀마다 color_at(x, y) 색을 넣은 RGBA 배열을 만든다 (알파 0/255만)"""
    ys, xs = np.nonzero(mask)
    img = np.zeros((G, G, 4), dtype=np.uint8)
    for x, y in zip(xs, ys):
        r, g, b = color_at(int(x), int(y))
        img[y, x] = (r, g, b, 255)
    return img


def up(img, scale=SCALE):
    out = Image.fromarray(img, 'RGBA').resize((G * scale, G * scale), Image.NEAREST)
    # 가장자리 알파 정리: 완전 투명 아니면 완전 불투명
    a = np.array(out)
    a[..., 3] = np.where(a[..., 3] > 0, 255, 0)
    return Image.fromarray(a, 'RGBA')


def mix(c1, c2, t):
    t = max(0.0, min(1.0, t))
    return tuple(int(round(c1[i] + (c2[i] - c1[i]) * t)) for i in range(3))


def grad(stops, t):
    """stops: [(pos, color)] 오름차순"""
    t = max(0.0, min(1.0, t))
    for i in range(len(stops) - 1):
        p0, c0 = stops[i]
        p1, c1 = stops[i + 1]
        if t <= p1:
            k = 0 if p1 == p0 else (t - p0) / (p1 - p0)
            return mix(c0, c1, k)
    return stops[-1][1]


def put_outline(img, mask, outline_color):
    """바깥 1px 테두리"""
    ring = dilate(mask, 1) & ~mask
    ys, xs = np.nonzero(ring)
    for x, y in zip(xs, ys):
        img[y, x] = (*outline_color, 255)


# ---------------------------------------------------------------- 종
def make_bell(path):
    body = blank()
    # 반폭 표: y → (x0, x1) / 중심 15.5
    prof = [
        (2, 2), (3, 2), (4, 2), (5, 3), (6, 4), (7, 5), (8, 6), (9, 6),
        (10, 7), (11, 7), (12, 8), (13, 8), (14, 8), (15, 9), (16, 9),
        (17, 9), (18, 10), (19, 10), (20, 10), (21, 11), (22, 11),
        (23, 12), (24, 14), (25, 14), (26, 14),
    ]
    for y, hw in prof:
        body[y, 16 - hw:15 + hw + 1] = True
    # 종 아래 꼭지(줄기) — 추와 이어지게
    body[27, 15:17] = True
    body[28, 15:17] = True

    # 추(종 아래 공)
    clap = blank()
    clap[29, 15:17] = True
    clap[30, 14:18] = True
    clap[31, 13:19] = True
    clap[32, 14:18] = True
    clap[33, 15:17] = True

    full = body | clap

    gold_top = (255, 250, 224)
    gold_hi = (255, 232, 150)
    gold_mid = (255, 197, 57)
    gold_low = (232, 154, 27)
    gold_deep = (185, 116, 12)
    gold_stops = [(0.0, gold_top), (0.22, gold_hi), (0.55, gold_mid), (0.85, gold_low), (1.0, gold_deep)]

    def body_color(x, y):
        t = (y - 2) / (26 - 2)
        c = grad(gold_stops, t)
        # 실루엣을 따라 부드럽게: 왼쪽 밝게 / 오른쪽 어둡게
        hw = max(1.0, 4.0 + (y - 5) * 0.45)
        u = max(-1.0, min(1.0, (x - 15.5) / hw))
        if u > 0:
            c = mix(c, (120, 66, 4), 0.30 * (u ** 1.3))
        else:
            c = mix(c, (255, 252, 232), 0.36 * ((-u) ** 1.3))
        # 왼쪽 위 하이라이트 (부드러운 덩어리)
        d2 = (x - 10.5) ** 2 + (y - 10.5) ** 2
        c = mix(c, (255, 255, 250), 0.55 * 2.718 ** (-d2 / 26.0))
        # 아랫 테두리 띠는 조금 진하게
        if y >= 24:
            c = mix(c, (188, 118, 8), 0.20)
        return c

    def clap_color(x, y):
        if y >= 27:
            c = grad(gold_stops, 0.5 + (y - 27) * 0.1)
        else:
            c = grad(gold_stops, 0.5)
        if x <= 15:
            c = mix(c, (255, 248, 210), 0.4)
        return c

    img = np.zeros((G, G, 4), dtype=np.uint8)
    img[body] = shade(body, body_color)[body]
    img[clap] = shade(clap, clap_color)[clap]
    put_outline(img, full, (74, 44, 5))
    up(img).save(path)
    return path


# ---------------------------------------------------------------- 톱니바퀴
def make_gear(path):
    cx, cy = 17.5, 17.5
    teeth = 8
    r_tip, r_root, r_hole = 14.6, 10.6, 5.2
    ang_off = np.pi / teeth / 2  # 이빨 하나가 위쪽에 오도록

    mask = blank()
    hole = blank()
    for y in range(G):
        for x in range(G):
            dx, dy = x - cx, y - cy
            r = (dx * dx + dy * dy) ** 0.5
            th = np.arctan2(dy, dx) + ang_off
            seg = (th * teeth / (2 * np.pi)) % 1.0      # 0..1 이빨 주기
            tooth = abs(seg - 0.5) < 0.24               # 이빨 영역
            limit = r_tip if tooth else r_root
            if r <= limit:
                mask[y, x] = True
            if r <= r_hole:
                hole[y, x] = True
    mask &= ~hole

    steel_top = (255, 255, 255)
    steel_hi = (233, 242, 252)
    steel_mid = (198, 213, 232)
    steel_low = (150, 168, 191)
    steel_deep = (120, 138, 162)
    stops = [(0.0, steel_top), (0.28, steel_hi), (0.6, steel_mid), (0.88, steel_low), (1.0, steel_deep)]

    def color(x, y):
        t = (y - (cy - r_tip)) / (2 * r_tip)
        c = grad(stops, t)
        # 왼쪽 위에서 빛이 오는 부드러운 음영
        u = max(-1.0, min(1.0, ((x - cx) + (y - cy)) / (2 * r_tip) * 1.3))
        if u > 0:
            c = mix(c, (96, 114, 138), 0.30 * u)
        else:
            c = mix(c, (255, 255, 255), 0.34 * (-u))
        d2 = (x - (cx - 5)) ** 2 + (y - (cy - 7)) ** 2
        c = mix(c, (255, 255, 255), 0.45 * 2.718 ** (-d2 / 22.0))
        return c

    img = np.zeros((G, G, 4), dtype=np.uint8)
    img[mask] = shade(mask, color)[mask]
    put_outline(img, mask, (24, 42, 68))
    # 가운데 구멍 테두리
    inner_ring = dilate(hole, 1) & ~hole
    ys, xs = np.nonzero(inner_ring & mask)
    for x, y in zip(xs, ys):
        img[y, x] = (24, 42, 68, 255)
    up(img).save(path)
    return path


# ---------------------------------------------------------------- 수학 학습지
def make_math(path):
    """ic-abc.png(141×126)와 같은 판 크기·색·기울기 — 파란 칠판 + 흰 픽셀 글자 '+1+1'
    47×42 격자에 그려 3배(141×126)로 키워 ic-abc 와 같은 픽셀 크기로 맞춘다."""
    GW, GH, S = 47, 42, 3
    img = np.zeros((GH, GW, 4), dtype=np.uint8)

    board = [(114, 202, 244), (61, 160, 226), (28, 106, 180)]
    out = (14, 46, 84)
    wood = [(214, 160, 96), (176, 120, 62), (124, 80, 36)]

    def setp(x, y, c):
        if 0 <= x < GW and 0 <= y < GH:
            img[y, x] = (*c, 255)

    def rrect(x0, y0, x1, y1, r):
        cells = []
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                cx = min(max(x, x0 + r), x1 - r)
                cy = min(max(y, y0 + r), y1 - r)
                if (x - cx) ** 2 + (y - cy) ** 2 <= r * r:
                    cells.append((x, y))
        return set(cells)

    # 나무 받침 (판 뒤쪽에 깔린 느낌)
    base = rrect(9, 28, 38, 33, 2)
    for (x, y) in base:
        t = (y - 28) / 5.0
        setp(x, y, grad([(0.0, wood[0]), (0.5, wood[1]), (1.0, wood[2])], t))
    for (x, y) in base:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if (x + dx, y + dy) not in base:
                setp(x + dx, y + dy, (96, 60, 26))

    # 칠판
    plate = rrect(5, 3, 41, 27, 4)
    for (x, y) in plate:
        t = (y - 3) / 24.0
        c = grad([(0.0, board[0]), (0.35, board[1]), (1.0, board[2])], t)
        if x <= 7:
            c = mix(c, (205, 242, 255), 0.5)
        if x >= 39:
            c = mix(c, (16, 70, 126), 0.35)
        if y >= 25:
            c = mix(c, (16, 70, 126), 0.22)
        setp(x, y, c)
    for (x, y) in plate:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if (x + dx, y + dy) not in plate:
                setp(x + dx, y + dy, out)

    # 픽셀 글자 '+1+1'
    P = {
        '+': ['.#.', '###', '.#.'],
        '1': ['.#', '##', '.#', '.#', '.#'],
    }
    text = [('+', 10), ('1', 18), ('+', 25), ('1', 33)]
    top = 10
    shadow = (16, 58, 104)
    for ch, gx in text:
        for j, line in enumerate(P[ch]):
            for i, cc in enumerate(line):
                if cc != '#':
                    continue
                for dy in range(2):
                    for dx in range(2):
                        setp(gx + i * 2 + dx + 1, top + j * 2 + dy + 1, shadow)
    for ch, gx in text:
        for j, line in enumerate(P[ch]):
            for i, cc in enumerate(line):
                if cc != '#':
                    continue
                for dy in range(2):
                    for dx in range(2):
                        setp(gx + i * 2 + dx, top + j * 2 + dy, (255, 255, 255))

    Image.fromarray(img, 'RGBA').resize((GW * S, GH * S), Image.NEAREST).save(path)
    return path


if __name__ == '__main__':
    print(make_bell(os.path.join(IMG, 'ic-bell.png')))
    print(make_gear(os.path.join(IMG, 'ic-gear.png')))
    print(make_math(os.path.join(IMG, 'ic-math.png')))
