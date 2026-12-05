# -*- coding: utf-8 -*-
"""히어로 배경 합성 스크립트 (2026-12-05 다섯 번째 수정 — 집·강아지 크기/위치 조정).

원본 풍경(img/bg-land.jpg, 2040x792)을 그대로 'cover'로 넣으면 1440 폭에 맞춰
1.8배 확대되어 강아지가 경험치 바 뒤로 들어간다. 그래서 히어로 높이에 딱 맞게
축소하고, 강아지·집이 UI와 겹치지 않는 자리에 오도록 다시 배치한 전용 배경을 만든다.

- img/bg-hero-pc.jpg : PC용 1920x300 (2배 해상도 3840x600)
    · 풍경 높이 300px → 강아지 108px, 집 245px (이전 155px, 집은 위가 잘림)
    · 강아지 x 785~880 (경험치 바 오른쪽 736 바깥), 집 876~1207, 폭포 575~660
    · 좌우 빈 곳은 같은 풍경 가장자리를 거울로 이어 붙여 채움
      (오른쪽은 살짝 흐리게 해서 집이 복제된 느낌을 줄임)
- img/bg-hero-mb.jpg : 모바일용 390x322 (2배 780x644)
    · 강아지 x 300~347, 발 y 191 — 명판(끝 258)과 포인트 박스(위 200) 사이 빈 곳
    · 위는 하늘색을 이어 올리고 아래는 잔디 그라데이션, 왼쪽은 흐린 배경

실행: python3 tools/make_hero_bg.py
"""
import pathlib

from PIL import Image, ImageFilter

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / 'img' / 'bg-land.jpg'

# 원본 안에서의 좌표
DOG = (880, 408, 1120, 660)      # 강아지 (left, top, right, bottom)
SCENE_RIGHT = 1855               # 원본 오른쪽 끝(흰 기둥·지붕 끝)에서 자른다


def load():
    img = Image.open(SRC).convert('RGB')
    return img.crop((0, 0, SCENE_RIGHT, img.height))


def row_color(img, y, step=6):
    """해당 줄의 평균색 — 하늘/잔디 이어 붙일 때 쓴다."""
    w = img.size[0]
    px = img.load()
    n = r = g = b = 0
    for x in range(0, w, step):
        p = px[x, y]
        r += p[0]; g += p[1]; b += p[2]
        n += 1
    return (r // n, g // n, b // n)


def mirror_left(canvas, edge, width):
    """[edge-width, edge) 를 [edge, edge+width) 의 거울상으로 채운다."""
    width = min(width, edge)
    if width <= 0:
        return canvas
    patch = canvas.crop((edge, 0, edge + width, canvas.height)).transpose(Image.FLIP_LEFT_RIGHT)
    canvas.paste(patch, (edge - width, 0))
    return canvas


def mirror_right(canvas, edge, width):
    """[edge, edge+width) 를 [edge-width, edge) 의 거울상으로 채운다."""
    width = min(width, canvas.width - edge)
    if width <= 0:
        return canvas
    patch = canvas.crop((edge - width, 0, edge, canvas.height)).transpose(Image.FLIP_LEFT_RIGHT)
    canvas.paste(patch, (edge, 0))
    return canvas


def soft_left(canvas, edge, width, src_w):
    """장면 왼쪽 가장자리 좁은 띠를 늘리고 흐리게 해 왼쪽을 채운다.

    거울 반복처럼 폭포가 하나 더 생기지 않고, 초점이 나간 배경처럼 보인다.
    """
    src_w = max(1, min(src_w, canvas.width - edge))
    width = min(width, edge)
    strip = canvas.crop((edge, 0, edge + src_w, canvas.height)).transpose(Image.FLIP_LEFT_RIGHT)
    patch = strip.resize((width, canvas.height), Image.BICUBIC).filter(ImageFilter.GaussianBlur(2.5))
    canvas.paste(patch, (edge - width, 0))
    return canvas


def h_ramp(width, height, start=0):
    """왼쪽 0 → 오른쪽 255 로 올라가는 알파 마스크."""
    mask = Image.new('L', (width, 1))
    px = mask.load()
    span = max(1, width - 1)
    for x in range(width):
        px[x, 0] = round(255 * min(1.0, start + (1 - start) * x / span))
    return mask.resize((width, height))


def build_pc():
    """PC 히어로 1920x300(설계 1440 + 오른쪽 여유), 2배 해상도 저장."""
    src = load()
    sw, sh = src.size
    SS = 2                                   # 2배 해상도로 그린다
    css_w, css_h = 1920, 300
    W, H = css_w * SS, css_h * SS

    scale = H / (sh * 0.878)                 # 아래 잔디 일부를 잘라 조금 더 확대
    scene_w, scene_h = round(sw * scale), round(sh * scale)
    scene = src.resize((scene_w, scene_h), Image.LANCZOS)

    ox = round(407 * SS)                     # 장면 왼쪽 위치(설계값 407px)
    canvas = Image.new('RGB', (W, H), row_color(src, 0))
    canvas.paste(scene, (ox, 0))

    tile = round(220 * SS)
    x = ox
    while x > 0:                             # 왼쪽: 220px 폭 거울 조각 반복
        w = min(tile, x)
        canvas = mirror_left(canvas, x, w)
        x -= w

    # 오른쪽: 거울로 잇되 멀리 안개 낀 숲처럼 흐리게 (집이 복제된 느낌을 지운다)
    edge = ox + scene_w
    canvas = mirror_right(canvas, edge, W - edge)
    fog = canvas.crop((edge, 0, W, H)).filter(ImageFilter.GaussianBlur(5))
    sky = row_color(src, 24)
    fog = Image.blend(fog, Image.new('RGB', fog.size, tuple(min(255, c + 26) for c in sky)), 0.5)
    canvas.paste(fog, (edge, 0), h_ramp(W - edge, H))

    canvas = canvas.filter(ImageFilter.GaussianBlur(0.6))
    out = ROOT / 'img' / 'bg-hero-pc.jpg'
    canvas.save(out, quality=92, subsampling=1)
    print('PC ', out.name, canvas.size, 'scene', scene.size, 'ox', ox,
          'dog x', round(ox + DOG[0] * scale), round(ox + DOG[2] * scale),
          'y', round(DOG[1] * scale), round(DOG[3] * scale))


def build_mobile(dog_cx=324, dog_feet=191, dog_h=49, out_name='bg-hero-mb.jpg'):
    """모바일 히어로 390x322, 2배 해상도 저장.

    dog_cx   : 강아지 중심 x (CSS px) — 명판(92~258)과 포인트 박스(268~) 사이 빈 곳
    dog_feet : 강아지 발 y (CSS px) — 포인트 박스 위쪽(200)보다 살짝 위
    dog_h    : 강아지 키 (CSS px)
    """
    src = load()
    sw, sh = src.size
    SS = 2
    css_w, css_h = 390, 322
    W, H = css_w * SS, css_h * SS

    s = (dog_h * SS) / (DOG[3] - DOG[1])
    scene_w, scene_h = round(sw * s), round(sh * s)
    scene = src.resize((scene_w, scene_h), Image.LANCZOS)

    ox = round(dog_cx * SS - ((DOG[0] + DOG[2]) / 2) * s)
    oy = round(dog_feet * SS - DOG[3] * s)

    canvas = Image.new('RGB', (W, H), row_color(src, 0))
    canvas.paste(scene, (ox, oy))

    if ox > 0:
        canvas = soft_left(canvas, ox, ox, round(46 * SS))
    if ox + scene_w < W:
        canvas = mirror_right(canvas, ox + scene_w, W - (ox + scene_w))

    # ── 위쪽 하늘: 장면 맨 윗줄 색에서 위로 갈수록 조금 진하게 ──────────
    if oy > 0:
        top = canvas.crop((0, oy, W, oy + 1)).resize((1, 1), Image.BILINEAR).getpixel((0, 0))
        deep = tuple(max(0, c - 26) for c in row_color(src, 0))
        for y in range(oy):
            t = y / max(1, oy - 1)
            mix = tuple(round(deep[i] + (top[i] - deep[i]) * t) for i in range(3))
            canvas.paste(Image.new('RGB', (W, 1), mix), (0, y))

    # ── 아래쪽 잔디: 장면 맨 아랫줄 색에서 아래로 이어지는 잔디면 ──────
    bottom = oy + scene_h
    if bottom < H:
        base = row_color(src, src.size[1] - 6)
        dark = tuple(max(0, c - 18) for c in base)
        for y in range(bottom, H):
            t = (y - bottom) / max(1, H - bottom - 1)
            mix = tuple(round(base[i] + (dark[i] - base[i]) * t) for i in range(3))
            canvas.paste(Image.new('RGB', (W, 1), mix), (0, y))
        # 이음매만 부드럽게
        fade_h = min(26, H - bottom)
        blur = canvas.crop((0, bottom - 10, W, bottom + fade_h)).filter(ImageFilter.GaussianBlur(4))
        grad = Image.new('L', (1, fade_h + 10))
        for y in range(fade_h + 10):
            grad.putpixel((0, y), 255 if y < 10 else round(255 * (1 - (y - 10) / max(1, fade_h))))
        canvas.paste(blur, (0, bottom - 10), grad.resize((W, fade_h + 10)))

    canvas = canvas.filter(ImageFilter.GaussianBlur(0.5))
    out = ROOT / 'img' / out_name
    canvas.save(out, quality=92, subsampling=1)
    print('MB ', out.name, canvas.size, 'scene', scene.size, 'ox', ox, 'oy', oy,
          'dog', round(ox + DOG[0] * s), round(ox + DOG[2] * s),
          round(oy + DOG[1] * s), round(oy + DOG[3] * s))


if __name__ == '__main__':
    build_pc()
    build_mobile()
