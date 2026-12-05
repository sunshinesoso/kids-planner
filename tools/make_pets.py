"""사용자가 보낸 강아지·오리 그림(JPG 스크린샷)에서 동물만 잘라 투명 PNG 로 만든다.

- img/pet-dog.png  : 흰 강아지(빨간 목줄·금색 방울)   ← attachments/.../17724-c2c3f5e14b9b470e8aefd7ebe2f346e6.jpg
- img/pet-duck.png : 흰 오리(주황 부리·발)             ← attachments/.../17725-52c02851fdd54e9b83c2d45c128afb63.jpg

검은 외곽선 안쪽만 채워(flood fill) 배경(잔디·사람·꽃)을 지우고, 외곽선까지 살린다.
그림 자체를 새로 그리지 않고 잘라내기·투명 처리만 한다. 크기는 원본 픽셀 유지.
"""
import os
from collections import deque
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ATT = '/workspace/attachments/2026-12-06'
IMG = os.path.join(ROOT, 'img')

DOG = dict(src=os.path.join(ATT, '17724-c2c3f5e14b9b470e8aefd7ebe2f346e6.jpg'),
           box=(78, 76, 258, 300), seed=(170, 200), out='pet-dog.png')
DUCK = dict(src=os.path.join(ATT, '17725-52c02851fdd54e9b83c2d45c128afb63.jpg'),
            box=(98, 8, 276, 206), seed=(212, 120), out='pet-duck.png')


def lum(a):
    return a[:, :, 0] * .299 + a[:, :, 1] * .587 + a[:, :, 2] * .114


def flood(open_mask, seed):
    """open_mask 안에서 seed 와 4-이웃으로 연결된 영역"""
    h, w = open_mask.shape
    seen = np.zeros_like(open_mask)
    sx, sy = seed
    q = deque([(sy, sx)])
    seen[sy, sx] = True
    while q:
        y, x = q.popleft()
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ny, nx = y + dy, x + dx
            if 0 <= ny < h and 0 <= nx < w and open_mask[ny, nx] and not seen[ny, nx]:
                seen[ny, nx] = True
                q.append((ny, nx))
    return seen


def dilate(m, r=1):
    out = m.copy()
    for _ in range(r):
        n = out.copy()
        n[1:, :] |= out[:-1, :]
        n[:-1, :] |= out[1:, :]
        n[:, 1:] |= out[:, :-1]
        n[:, :-1] |= out[:, 1:]
        out = n
    return out


def fill_holes(m):
    """바깥(테두리)과 연결되지 않은 구멍을 채운다"""
    inv = ~m
    h, w = m.shape
    outside = np.zeros_like(m)
    q = deque()
    for x in range(w):
        for y in (0, h - 1):
            if inv[y, x] and not outside[y, x]:
                outside[y, x] = True; q.append((y, x))
    for y in range(h):
        for x in (0, w - 1):
            if inv[y, x] and not outside[y, x]:
                outside[y, x] = True; q.append((y, x))
    while q:
        y, x = q.popleft()
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ny, nx = y + dy, x + dx
            if 0 <= ny < h and 0 <= nx < w and inv[ny, nx] and not outside[ny, nx]:
                outside[ny, nx] = True
                q.append((ny, nx))
    return ~outside


def largest(m):
    h, w = m.shape
    lab = np.zeros(m.shape, dtype=np.int32)
    best, best_n = 0, 0
    cur = 0
    for y in range(h):
        for x in range(w):
            if m[y, x] and not lab[y, x]:
                cur += 1
                n = 0
                q = deque([(y, x)]); lab[y, x] = cur
                while q:
                    cy, cx = q.popleft(); n += 1
                    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        ny, nx = cy + dy, cx + dx
                        if 0 <= ny < h and 0 <= nx < w and m[ny, nx] and not lab[ny, nx]:
                            lab[ny, nx] = cur; q.append((ny, nx))
                if n > best_n:
                    best, best_n = cur, n
    return lab == best


def cut(spec, pad=2):
    im = Image.open(spec['src']).convert('RGB')
    x0, y0, x1, y1 = spec['box']
    im = im.crop((x0, y0, x1, y1))
    a = np.asarray(im).astype(np.float32)
    dark = lum(a) < 96
    open_mask = ~dark
    sx, sy = spec['seed']
    inside = flood(open_mask, (sx - x0, sy - y0))
    if inside.sum() < 500:
        raise SystemExit('fill too small: %d' % inside.sum())
    alpha = fill_holes(inside)
    # 외곽선(검은 테두리)까지 살린다
    alpha = alpha | (dark & dilate(alpha, 4))
    alpha = largest(fill_holes(alpha))
    ys, xs = np.where(alpha)
    bx0, bx1, by0, by1 = xs.min(), xs.max(), ys.min(), ys.max()
    rgba = np.dstack([a.astype(np.uint8), (alpha * 255).astype(np.uint8)])
    out = Image.fromarray(rgba, 'RGBA').crop((bx0, by0, bx1 + 1, by1 + 1))
    canvas = Image.new('RGBA', (out.width + pad * 2, out.height + pad * 2), (0, 0, 0, 0))
    canvas.paste(out, (pad, pad))
    path = os.path.join(IMG, spec['out'])
    canvas.save(path, optimize=True)
    print(spec['out'], canvas.size, 'bbox', (bx0 + x0, by0 + y0, bx1 + x0, by1 + y0),
          'px', int(alpha.sum()))


if __name__ == '__main__':
    cut(DOG)
    cut(DUCK)
