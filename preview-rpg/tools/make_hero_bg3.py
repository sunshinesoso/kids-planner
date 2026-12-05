# -*- coding: utf-8 -*-
"""히어로 배경 — 좌우 대칭 복제가 없는 파노라마(bg-gen5 내용 영역)에서 PC·모바일 배경을 만든다.

밴드: 2172x336 (6.46:1) — 폭포 1(600~900) · 강아지(910~1060) · 집(1030~1270) · 숲/언덕/연못
  좌우 끝은 같은 숲이 자연스럽게 이어져 있어 '거울 복제'가 없다.

PC(1920x300): 밴드를 폭에 꼭 맞춰(0.884배) 넣는다.
  → 강아지 804~937, 집 911~1123 (경험치 바 736 끝 / 포인트 박스 1232 시작과 겹치지 않음)
모바일(390x322): 밴드를 0.375배로 줄여 강아지를 오른쪽 빈 곳(중심 300, 발 191)에 두고
  위는 하늘, 아래는 잔디로 이어 붙인다.

실행: python3 tools/make_hero_bg3.py
"""
import pathlib

from PIL import Image, ImageFilter

ROOT = pathlib.Path(__file__).resolve().parent.parent
FIX = pathlib.Path('/workspace/work/scratch-rpg/fix')
BAND_SRC = FIX / 'bg-gen5.png'
BAND_BOX = (0, 197, 2172, 529)
SS = 2

band = Image.open(BAND_SRC).convert('RGB').crop(BAND_BOX)
BW, BH = band.size
DOG = (910, 1060)      # 밴드 안 강아지 x
DOG_TOP = 170          # 강아지 머리 위
DOG_FEET = 290         # 발


def build_pc():
    css_w, css_h = 1920, 300
    W, H = css_w * SS, css_h * SS
    canvas = band.resize((W, H), Image.LANCZOS)
    canvas = canvas.filter(ImageFilter.GaussianBlur(0.2))
    out = ROOT / 'img' / 'bg-hero-pc.jpg'
    canvas.save(out, quality=92, subsampling=1)
    canvas.resize((css_w, css_h), Image.LANCZOS).save(FIX / 'bg3_pc_view.png')
    print('PC', canvas.size)


def build_mb(dog_cx=300, dog_feet=193, dog_h=58):
    css_w, css_h = 390, 322
    W, H = css_w * SS, css_h * SS
    s = dog_h * SS / (DOG_FEET - DOG_TOP)      # device px per band px
    sw, sh = round(BW * s), round(BH * s)
    scaled = band.resize((sw, sh), Image.LANCZOS)

    ox = round(dog_cx * SS - ((DOG[0] + DOG[1]) / 2) * s)
    oy = round(dog_feet * SS - DOG_FEET * s)
    canvas = Image.new('RGB', (W, H), (142, 205, 241))
    canvas.paste(scaled, (ox, oy))

    # 위쪽 하늘: 밴드 맨 윗줄 색에서 위로 이어 올린다
    if oy > 0:
        import numpy as _np
        _row = _np.array(scaled.crop((0, 0, scaled.width, 1)))[0]
        top = tuple(int(v) for v in _np.median(_row, axis=0))
        deep = tuple(max(0, c - 30) for c in top)
        for y in range(oy):
            t = y / max(1, oy - 1)
            mix = tuple(round(deep[i] + (top[i] - deep[i]) * t) for i in range(3))
            canvas.paste(Image.new('RGB', (W, 1), mix), (0, y))

    # 아래 잔디: 밴드 맨 아랫줄 잔디색으로 이어 내린다
    bottom = oy + sh
    if bottom < H:
        base = scaled.getpixel((scaled.width // 2, sh - 4))
        dark = tuple(max(0, c - 16) for c in base)
        for y in range(bottom, H):
            t = (y - bottom) / max(1, H - bottom - 1)
            mix = tuple(round(base[i] + (dark[i] - base[i]) * t) for i in range(3))
            canvas.paste(Image.new('RGB', (W, 1), mix), (0, y))
        fade_h = min(26, H - bottom)
        blur = canvas.crop((0, bottom - 8, W, bottom + fade_h)).filter(ImageFilter.GaussianBlur(3))
        grad = Image.new('L', (1, fade_h + 8))
        for y in range(fade_h + 8):
            grad.putpixel((0, y), 255 if y < 8 else round(255 * (1 - (y - 8) / max(1, fade_h))))
        canvas.paste(blur, (0, bottom - 8), grad.resize((W, fade_h + 8)))

    # 하늘·잔디 이음매만 살짝 번지게
    if oy > 0:
        y0 = max(0, oy - 6); y1 = min(H, oy + 6)
        band_blur = canvas.crop((0, y0, W, y1)).filter(ImageFilter.GaussianBlur(3))
        canvas.paste(band_blur, (0, y0))
    bottom = oy + sh
    if bottom < H:
        y0 = max(0, bottom - 6); y1 = min(H, bottom + 6)
        band_blur = canvas.crop((0, y0, W, y1)).filter(ImageFilter.GaussianBlur(3))
        canvas.paste(band_blur, (0, y0))

    canvas = canvas.filter(ImageFilter.GaussianBlur(0.2))
    out = ROOT / 'img' / 'bg-hero-mb.jpg'
    canvas.save(out, quality=92, subsampling=1)
    canvas.resize((css_w, css_h), Image.LANCZOS).save(FIX / 'bg3_mb_view.png')
    print('MB', canvas.size, 'scene', (sw, sh), 'ox', ox, 'oy', oy)


if __name__ == '__main__':
    build_pc()
    build_mb()
