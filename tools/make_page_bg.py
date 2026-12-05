"""사용자가 보낸 픽셀아트 풍경(attachments/2026-12-06/17720-....jpg)으로 페이지 배경을 만든다.

- img/bg-page.jpg        : 원본 그대로 2배 해상도 (기록용)
- img/bg-page-field.jpg  : 아래 석조 바닥 띠를 뺀 풍경 — 페이지 상단 배경(하늘·집·폭포·잔디)
- img/bg-page-grass.jpg  : 잔디 미러 타일 — 풍경 아래로 이어지는 세로 배경(이음매 없음)
- img/bg-page-path.jpg   : 석조 바닥 띠(가로 미러 타일) — 화면 맨 아래 고정 띠

원본의 그림은 그대로 쓰고, 크기 변환과 '바닥 띠 분리'만 한다.

v1.7.3 — 배경 그림은 자르지 않고 원본 그대로 쓴다(반사 복제 없음).
집이 P/XP 박스에 가리지 않게 하는 것은 CSS 쪽에서 한다: 화면 폭보다 122% 크게 잡고
오른쪽 끝에 붙여(background-position: right) 그리면 집이 안쪽으로 당겨져 계단이 박스 왼쪽으로 온다.
"""
import os
import numpy as np
from PIL import Image

SRC = '/workspace/attachments/2026-12-06/17720-5ec85b66a8624718939a1d94ae8b4c22.jpg'
IMG = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'img')
SCALE = 2
PATH_TOP = 800          # 석조 바닥이 시작되는 행(원본 기준)
HOUSE_SHIFT = 0         # 그림 안에서 옮기지 않는다(v1.7.3) — 반사 복제 없음


def save2x(im, name, quality=85):
    big = im.resize((im.width * SCALE, im.height * SCALE), Image.NEAREST)
    out = os.path.join(IMG, name)
    big.convert('RGB').save(out, quality=quality, optimize=True, progressive=True)
    return out, os.path.getsize(out)


def shift_left(im, n):
    """왼쪽으로 n 만큼 옮기고, 오른쪽에 생긴 빈 자리는 바로 안쪽 n 띠를 좌우 반사해 채운다."""
    w, h = im.size
    moved = im.crop((n, 0, w, h))
    fill = moved.crop((w - 2 * n, 0, w - n, h)).transpose(Image.FLIP_LEFT_RIGHT)
    out = Image.new('RGB', (w, h))
    out.paste(moved, (0, 0))
    out.paste(fill, (w - n, 0))
    return out


def mirror_v(im):
    """위아래로 뒤집어 붙여 세로 반복에 이음매가 없게"""
    out = Image.new('RGB', (im.width, im.height * 2))
    out.paste(im, (0, 0))
    out.paste(im.transpose(Image.FLIP_TOP_BOTTOM), (0, im.height))
    return out


def mirror_h(im):
    out = Image.new('RGB', (im.width * 2, im.height))
    out.paste(im, (0, 0))
    out.paste(im.transpose(Image.FLIP_LEFT_RIGHT), (im.width, 0))
    return out


def main():
    src = Image.open(SRC).convert('RGB')
    print('원본', src.size)

    print('bg-page.jpg', save2x(src, 'bg-page.jpg'))

    field = src.crop((0, 0, src.width, PATH_TOP))
    if HOUSE_SHIFT:
        field = shift_left(field, HOUSE_SHIFT)
    print('bg-page-field.jpg', save2x(field, 'bg-page-field.jpg'))

    # 잔디 타일 — 나무·바위·꽃이 없는 잔디만 있는 구간에서 떠서 가로·세로 미러 타일
    patch = src.crop((760, 560, 1160, 740))          # 400×180
    band = mirror_h(patch)                            # 800×180 (가로 이음매 없음)
    band = band.resize((src.width, band.height), Image.NEAREST)   # 이미지 폭에 맞춰 늘림
    tile = mirror_v(band)                             # 세로 이음매 없음
    print('bg-page-grass.jpg', save2x(tile, 'bg-page-grass.jpg', quality=88))

    path = src.crop((0, PATH_TOP, src.width, src.height))
    path_tile = mirror_h(path)                        # 가로 반복 이음매 없음
    print('bg-page-path.jpg', save2x(path_tile, 'bg-page-path.jpg'))


if __name__ == '__main__':
    main()
