# -*- coding: utf-8 -*-
"""원본 참고 이미지에서 카드 프레임·장식·화살표 버튼을 뽑아 시안 에셋으로 만든다."""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

SRC = '/workspace/attachments/2026-12-05/17669-618f351d531b4ee0b09311708ba16f94.jpg'
OUT = os.path.join(os.path.dirname(__file__), '..', 'img')
im = Image.open(SRC).convert('RGB')
A = np.array(im).astype(np.uint8)

S = 3


def lerp(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def beveled(x0, y0, x1, y1, c, r=0):
    """오른쪽 위만 45도로 깎은 카드 모양 (나머지 모서리는 살짝 둥글게)."""
    return [(x0 + r, y0), (x1 - c, y0), (x1, y0 + c), (x1, y1 - r),
            (x1 - r, y1), (x0 + r, y1), (x0, y1 - r), (x0, y0 + r)]


# ---------------------------------------------------------------- 카드 프레임
def card_frame():
    W = H = 136          # 9-slice (모서리 40 + 가운데 56 + 모서리 40)
    C, MID = 40, 56
    img = Image.new('RGBA', (W * S, H * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    w, h = W * S, H * S
    cs = C * S
    edge = (10, 32, 56, 255)
    lav = (176, 194, 236, 255)
    wht = (247, 251, 255, 255)
    layers = [(0, edge), (1 * S, lav), (4 * S, wht)]
    for inset, col in layers:
        d.polygon(beveled(inset, inset, w - 1 - inset, h - 1 - inset, cs - inset, 6 * S), fill=col)
    # 안쪽 채움
    inner = 6 * S
    x0, y0, x1, y1 = inner, inner, w - 1 - inner, h - 1 - inner
    grad = Image.new('RGB', (x1 - x0 + 1, y1 - y0 + 1))
    gd = ImageDraw.Draw(grad)
    for i in range(grad.height):
        t = i / max(1, grad.height - 1)
        gd.line([(0, i), (grad.width, i)], fill=lerp((228, 240, 255), (208, 226, 250), t))
    m = Image.new('L', img.size, 0)
    ImageDraw.Draw(m).polygon(beveled(x0, y0, x1, y1, cs - inner, 4 * S), fill=255)
    img.paste(grad, (x0, y0), m.crop((x0, y0, x1 + 1, y1 + 1)))
    img.save(f'{OUT}/card-frame.png')
    print('card-frame.png', img.size, 'slice', C)


# ---------------------------------------------------------------- 잔디 블록
def grass_block():
    box = (382, 550, 452, 622)
    crop = np.array(im.crop(box)).astype(np.int16)
    h, w, _ = crop.shape
    r_, g_, b_ = crop[:, :, 0], crop[:, :, 1], crop[:, :, 2]
    # 카드의 흰 배경 지우기
    alpha = np.where((r_ > 195) & (g_ > 200) & (b_ > 205), 0, 255).astype(np.uint8)
    out = np.dstack([crop.astype(np.uint8), alpha])
    img = Image.fromarray(out, 'RGBA')
    img = img.resize((w * S, h * S), Image.NEAREST)
    img.save(f'{OUT}/card-grass-r.png')
    img.transpose(Image.FLIP_LEFT_RIGHT).save(f'{OUT}/card-grass-l.png')
    print('grass', img.size)


# ---------------------------------------------------------------- 화살표 버튼
def arrow_button():
    box = (385, 791, 428, 834)
    crop = np.array(im.crop(box)).astype(np.uint8)
    h, w, _ = crop.shape
    yy, xx = np.mgrid[0:h, 0:w]
    r = np.sqrt(((xx - 21.5) / 21.0) ** 2 + ((yy - 21.5) / 21.0) ** 2)
    a = np.clip((1.0 - r) / 0.10, 0, 1)
    a = (a * 255).astype(np.uint8)
    img = Image.fromarray(np.dstack([crop, a]), 'RGBA')
    img = img.resize((w * S, h * S), Image.LANCZOS)
    img.save(f'{OUT}/world-go.png')
    print('world-go.png', img.size)


# ---------------------------------------------------------------- 탐험 월드 프레임
def world_frame():
    SL = 14
    tiles = {
        'tl': (68, 652, 68 + SL, 652 + SL),
        't':  (150, 652, 150 + SL, 652 + SL),
        'tr': (436 - SL, 652, 436, 652 + SL),
        'l':  (68, 760, 68 + SL, 760 + SL),
        'c':  (150, 760, 150 + SL, 760 + SL),
        'r':  (436 - SL, 760, 436, 760 + SL),
        'bl': (68, 862 - SL, 68 + SL, 862),
        'b':  (150, 862 - SL, 150 + SL, 862),
        'br': (436 - SL, 862 - SL, 436, 862),
    }
    img = Image.new('RGBA', (SL * 3 * S, SL * 3 * S))
    pos = {'tl': (0, 0), 't': (1, 0), 'tr': (2, 0), 'l': (0, 1), 'c': (1, 1),
           'r': (2, 1), 'bl': (0, 2), 'b': (1, 2), 'br': (2, 2)}
    for k, box in tiles.items():
        t = im.crop(box).resize((SL * S, SL * S), Image.LANCZOS)
        img.paste(t, (pos[k][0] * SL * S, pos[k][1] * SL * S))
    img.save(f'{OUT}/world-frame.png')
    print('world-frame.png', img.size, 'slice', SL)


# ---------------------------------------------------------------- 제목 바
def title_bars():
    # 파란 제목 판 (원본 '오늘의 일정' 판 색)
    W, H, C = 200, 46, 16
    img = Image.new('RGBA', (W * S, H * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    w, h = W * S, H * S
    cs = C * S
    d.polygon(beveled(0, 0, w - 1, h - 1, cs, 4 * S), fill=(16, 44, 84, 255))
    d.polygon(beveled(1 * S, 1 * S, w - 1 - 1 * S, h - 1 - 1 * S, cs, 4 * S), fill=(126, 172, 232, 255))
    d.polygon(beveled(3 * S, 3 * S, w - 1 - 3 * S, h - 1 - 3 * S, cs, 3 * S), fill=(30, 66, 118, 255))
    grad = Image.new('RGB', (w, h))
    gd = ImageDraw.Draw(grad)
    for i in range(h):
        t = i / max(1, h - 1)
        gd.line([(0, i), (w, i)], fill=lerp((38, 78, 134), (16, 40, 76), min(1, t * 1.3)))
    m = Image.new('L', img.size, 0)
    ImageDraw.Draw(m).polygon(beveled(3 * S, 3 * S, w - 1 - 3 * S, h - 1 - 3 * S, cs, 3 * S), fill=255)
    img.paste(grad, (0, 0), m)
    img.save(f'{OUT}/title-blue.png')
    print('title-blue.png', img.size)

    # 나무 현판 텍스처 (원본 '오늘의 미션' 현판의 빈 오른쪽 부분)
    wood = im.crop((722, 316, 740, 344))
    wood.resize((wood.width * 3, wood.height * 3), Image.NEAREST).save(f'{OUT}/wood-strip.png')
    print('wood-strip.png', (wood.width * 3, wood.height * 3))


card_frame()
grass_block()
arrow_button()
world_frame()
title_bars()
