# -*- coding: utf-8 -*-
"""상단 메뉴 6버튼의 아이콘만 원본에서 오려 투명 PNG로 만든다.

배경(남색 판 / 초록 판)은 테두리에서 시작하는 flood fill 로 지운다.
버튼 판 자체는 이제 CSS로 그리므로, 여기서는 아이콘·글자 없이 아이콘만 남긴다.
"""
import os
from collections import deque
import numpy as np
from PIL import Image, ImageFilter

SRC = '/workspace/attachments/2026-12-05/17669-618f351d531b4ee0b09311708ba16f94.jpg'
OUT = os.path.join(os.path.dirname(__file__), '..', 'img')
im = Image.open(SRC).convert('RGB')

ICONS = {
    # name        : (x0, y0, x1, y1)  원본 픽셀 좌표
    'nav-home':    (346, 24, 414, 72),
    'nav-learn':   (498, 24, 566, 74),
    'nav-mission': (712, 22, 762, 78),
    'nav-sched':   (868, 22, 926, 74),
    'nav-book':    (1030, 26, 1088, 76),
    'nav-shop':    (1186, 20, 1248, 74),
}


def flood_bg(a, tol=16):
    """가장자리에서 이웃 색과 비슷한 픽셀을 따라가며 배경을 표시."""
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


def fill_holes(fg):
    h, w = fg.shape
    lbl = np.zeros((h, w), int)
    n = 0
    for sy in range(h):
        for sx in range(w):
            if not fg[sy, sx] and lbl[sy, sx] == 0:
                n += 1
                q = deque([(sy, sx)])
                lbl[sy, sx] = n
                touch = False
                while q:
                    y, x = q.popleft()
                    if y in (0, h - 1) or x in (0, w - 1):
                        touch = True
                    for ny, nx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                        if 0 <= ny < h and 0 <= nx < w and not fg[ny, nx] and lbl[ny, nx] == 0:
                            lbl[ny, nx] = n
                            q.append((ny, nx))
                if not touch:
                    fg |= (lbl == n)
    return fg


def save(name, box, scale=3):
    x0, y0, x1, y1 = box
    crop = im.crop((x0, y0, x1, y1))
    a = np.array(crop)
    bg = flood_bg(a, 16)
    fg = fill_holes(~bg)
    ys, xs = np.where(fg)
    if len(ys) == 0:
        raise SystemExit('empty ' + name)
    pad = 1
    y0b, y1b = max(0, ys.min() - pad), min(fg.shape[0], ys.max() + 1 + pad)
    x0b, x1b = max(0, xs.min() - pad), min(fg.shape[1], xs.max() + 1 + pad)
    alpha = (fg[y0b:y1b, x0b:x1b] * 255).astype('uint8')
    rgb = a[y0b:y1b, x0b:x1b]
    img = Image.fromarray(np.dstack([rgb, alpha]), 'RGBA')
    img.putalpha(img.getchannel('A').filter(ImageFilter.GaussianBlur(0.4)))
    img = img.resize((img.width * scale, img.height * scale), Image.LANCZOS)
    img.save(os.path.join(OUT, name + '.png'))
    print('nav icon', name, img.size)


for k, box in ICONS.items():
    save(k, box)
