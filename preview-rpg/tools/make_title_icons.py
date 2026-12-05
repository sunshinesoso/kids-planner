# -*- coding: utf-8 -*-
"""카드 제목용 아이콘(과녁·막대그래프)을 직접 그린다.

원본 이미지에서 오려내면 판 배경 찌꺼기가 남아서, 같은 톤으로 새로 그린다.
6배 크기로 그린 뒤 줄여 안티에일리어싱한다.
"""
import os
from PIL import Image, ImageDraw

OUT = os.path.join(os.path.dirname(__file__), '..', 'img')
S = 6


def rr(d, box, r, fill, outline=None, w=0):
    d.rounded_rectangle(box, radius=r, fill=fill, outline=outline, width=w)


def bars():
    W = H = 84
    img = Image.new('RGBA', (W * S, H * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    base = 76
    # (x, top, w, 위색, 아래색, 바닥색)
    specs = [
        (7, 42, 20, (128, 236, 150), (44, 170, 86), (86, 120, 235)),
        (32, 28, 20, (72, 226, 208), (20, 148, 160), (120, 196, 255)),
        (57, 12, 20, (206, 246, 96), (120, 196, 40), (168, 128, 246)),
    ]
    for x, top, w, c1, c2, foot in specs:
        hgt = base - top
        col = Image.new('RGB', (1, hgt * S))
        cd = ImageDraw.Draw(col)
        for i in range(col.height):
            t = i / max(1, col.height - 1)
            cd.point((0, i), tuple(int(c1[k] + (c2[k] - c1[k]) * t) for k in range(3)))
        col = col.resize((w * S, hgt * S))
        mask = Image.new('L', col.size, 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, col.width - 1, col.height - 1], radius=4 * S, fill=255)
        img.paste(col, (x * S, top * S), mask)
        # 바닥 받침
        d.rounded_rectangle([x * S - S, (base - 10) * S, (x + w) * S + S, base * S],
                            radius=3 * S, fill=foot, outline=(22, 28, 46), width=2 * S)
        # 기둥 테두리
        d.rounded_rectangle([x * S, top * S, (x + w) * S - 1, (base - 8) * S],
                            radius=4 * S, outline=(22, 28, 46), width=2 * S)
        # 왼쪽 하이라이트
        d.line([(x * S + 4 * S, (top + 6) * S), (x * S + 4 * S, (base - 16) * S)],
               fill=(255, 255, 255, 130), width=2 * S)
    img = img.resize((img.width // S, img.height // S), Image.LANCZOS)
    img.save(os.path.join(OUT, 'ic-bars.png'))
    print('ic-bars', img.size)


def target():
    W = H = 84
    img = Image.new('RGBA', (W * S, H * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx, cy = 40, 44
    rings = [(40, (28, 32, 46)), (37, (255, 255, 255)), (31, (232, 58, 48)), (24, (255, 255, 255)),
             (17, (232, 58, 48)), (10, (255, 255, 255)), (5, (200, 30, 26))]
    for r, col in rings:
        d.ellipse([(cx - r) * S, (cy - r) * S, (cx + r) * S, (cy + r) * S], fill=col)
    # 다트 자루
    d.line([(66 * S, 14 * S), (46 * S, 36 * S)], fill=(26, 34, 52), width=9 * S)
    d.line([(66 * S, 14 * S), (46 * S, 36 * S)], fill=(60, 170, 226), width=6 * S)
    d.line([(64 * S, 17 * S), (48 * S, 34 * S)], fill=(150, 226, 255), width=2 * S)
    # 다트 깃
    d.polygon([(62 * S, 8 * S), (74 * S, 6 * S), (70 * S, 22 * S), (58 * S, 20 * S)], fill=(250, 214, 70),
              outline=(120, 80, 10))
    img = img.resize((img.width // S, img.height // S), Image.LANCZOS)
    img.save(os.path.join(OUT, 'ic-target.png'))
    print('ic-target', img.size)


bars()
target()
