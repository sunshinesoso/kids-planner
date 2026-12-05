# -*- coding: utf-8 -*-
"""히어로 배경 재생성 — 가운데 풍경(폭포 1·집 1·강아지·울타리)은 원본 픽셀 그대로,
좌우 빈 곳은 풍경의 같은 층(하늘·능선·나무·잔디)을 이어 붙여 자연스럽게 채운다.

이전 버전 문제: 좌우를 거울 반사로 채워 왼쪽에 폭포가 하나 더, 오른쪽 끝에 집 지붕이
하나 더 생겼다(사용자 지적). 이번에는 명물이 없는 층만 늘여 이어 붙이므로 복제가 없다.

실행: python3 tools/make_hero_bg2.py
결과: img/bg-hero-pc.jpg (1920x300 @2x), img/bg-hero-mb.jpg (390x322 @2x)
"""
import pathlib

from PIL import Image, ImageFilter

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC_PATH = ROOT / 'img' / 'bg-land.jpg'
FIX = pathlib.Path('/workspace/work/scratch-rpg/fix')

SCENE_RIGHT = 1855
SS = 2
SKY = (142, 205, 241)

SRC = Image.open(SRC_PATH).convert('RGB').crop((0, 0, SCENE_RIGHT, 792))
sh = SRC.size[1]


def scene_image(H):
    scale = H / (sh * 0.878)
    w = round(SRC.size[0] * scale)
    return SRC.resize((w, round(sh * scale)), Image.LANCZOS), scale


def layer(out_w, H, scale, layers, flip=False, fog=0.18, blur=0.8, clouds=None):
    """layers: [(y0, y1, src_x0, src_x1), ...] 원본 세로 구간 → 늘여 붙인다."""
    out = Image.new('RGB', (out_w, H), SKY)
    y_out = 0
    for (y0, y1, sx0, sx1) in layers:
        band = SRC.crop((sx0, y0, sx1, y1))
        if flip:
            band = band.transpose(Image.FLIP_LEFT_RIGHT)
        h_out = round((y1 - y0) * scale)
        out.paste(band.resize((out_w, h_out), Image.LANCZOS), (0, y_out))
        y_out += h_out
    haze = Image.new('RGB', out.size, (176, 220, 244))
    out = Image.blend(out, haze, fog * 0.5).filter(ImageFilter.GaussianBlur(blur))
    if clouds:
        for (cx, cy, cw, src_box) in clouds:
            cloud = SRC.crop(src_box).resize((cw, round(cw * (src_box[3] - src_box[1]) / (src_box[2] - src_box[0]))),
                                              Image.LANCZOS)
            out.paste(cloud, (cx, cy))
    return out


def cloud_mask(box):
    c = SRC.crop(box)
    a = c.convert('L').point(lambda v: 255 if v > 205 else 0)
    a = a.filter(ImageFilter.GaussianBlur(1.2))
    c = c.convert('RGBA')
    c.putalpha(a)
    return c


def build_pc():
    css_w, css_h = 1920, 300
    W, H = css_w * SS, css_h * SS
    scene, scale = scene_image(H)
    scene_w = scene.size[0]
    ox = round(407 * SS)
    right_x = ox + scene_w

    canvas = Image.new('RGB', (W, H), SKY)
    canvas.paste(scene, (ox, 0))

    # 좌: 절벽·물·잔디가 이어지는 계곡 벽
    left_layers = [
        (0, 250, 950, 1100),      # 맑은 하늘
        (250, 470, 0, 250),       # 절벽 능선
        (470, 610, 0, 250),       # 나무·풀
        (610, 792, 400, 600),     # 잔디
    ]
    left = layer(ox, H, scale, left_layers, fog=0.22, blur=1.0,
                 clouds=[(140, 40, 300, (140, 18, 340, 108)), (520, 150, 190, (140, 18, 340, 108))])
    canvas.paste(left, (0, 0))

    # 우: 집 오른쪽으로 이어지는 숲과 언덕
    right_layers = [
        (0, 250, 950, 1100),
        (250, 470, 560, 760),     # 먼 산
        (470, 610, 1740, 1855),   # 집 뒤 나무
        (610, 792, 400, 600),
    ]
    right = layer(W - right_x, H, scale, right_layers, flip=True, fog=0.22, blur=1.0,
                  clouds=[(300, 60, 260, (140, 18, 340, 108)), (950, 120, 200, (140, 18, 340, 108))])
    canvas.paste(right, (right_x, 0))

    # ── 이음매 페이드: 채운 쪽 가장자리를 장면 쪽으로 부드럽게 ──
    def seam(edge_x, width, from_left):
        box = (edge_x - width if from_left else edge_x, 0,
               edge_x if from_left else edge_x + width, H)
        region = canvas.crop(box)
        # 채운 쪽 끝을 살짝 흐리게 해 경계를 지운다
        soft = region.filter(ImageFilter.GaussianBlur(4))
        g = Image.new('L', (width, 1))
        px = g.load()
        for i in range(width):
            t = i / max(1, width - 1)
            px[i, 0] = round(255 * ((1 - t) ** 1.5) if from_left else 255 * (t ** 1.5))
        canvas.paste(soft, box[:2], g.resize((width, H)))

    seam(ox, 120, True)
    seam(right_x, 120, False)

    canvas = canvas.filter(ImageFilter.GaussianBlur(0.25))
    out = ROOT / 'img' / 'bg-hero-pc.jpg'
    canvas.save(out, quality=92, subsampling=1)
    print('PC', canvas.size, 'scene', scene.size, 'ox', ox, 'right_x', right_x)
    canvas.resize((css_w, css_h), Image.LANCZOS).save(FIX / 'bg2_pc_view.png')
    return scale


def build_mb(dog_cx=324, dog_feet=191, dog_h=49, out_name='bg-hero-mb.jpg'):
    """모바일 히어로 390x322 — 강아지는 명판과 포인트 박스 사이 빈 곳에."""
    css_w, css_h = 390, 322
    W, H = css_w * SS, css_h * SS
    scene, s = scene_image(round(dog_h * SS / ((660 - 408) / 792) ))
    # 장면을 강아지 키에 맞춰 축소: 강아지 원본 높이 252px
    s = (dog_h * SS) / (660 - 408)
    sw, sh2 = round(SRC.size[0] * s), round(792 * s)
    scene = SRC.resize((sw, sh2), Image.LANCZOS)
    ox = round(dog_cx * SS - ((880 + 1120) / 2) * s)
    oy = round(dog_feet * SS - 660 * s)

    canvas = Image.new('RGB', (W, H), SKY)
    canvas.paste(scene, (ox, oy))

    # 위쪽 하늘: 장면 윗줄 색에서 위로 이어 올림
    if oy > 0:
        top = canvas.crop((0, oy, W, oy + 1)).resize((1, 1), Image.BILINEAR).getpixel((0, 0))
        deep = tuple(max(0, c - 26) for c in top)
        for y in range(oy):
            t = y / max(1, oy - 1)
            mix = tuple(round(deep[i] + (top[i] - deep[i]) * t) for i in range(3))
            canvas.paste(Image.new('RGB', (W, 1), mix), (0, y))

    # 왼쪽: 흐린 배경으로 채움
    if ox > 0:
        strip = canvas.crop((ox, 0, min(W, ox + 60), H)).transpose(Image.FLIP_LEFT_RIGHT)
        strip = strip.resize((ox, H), Image.BICUBIC).filter(ImageFilter.GaussianBlur(3))
        canvas.paste(strip, (0, 0))

    # 오른쪽: 집 뒤 나무가 이어지도록
    ex = ox + sw
    if ex < W:
        strip = canvas.crop((ex - 90, 0, ex, H)).transpose(Image.FLIP_LEFT_RIGHT)
        strip = strip.resize((W - ex, H), Image.BICUBIC).filter(ImageFilter.GaussianBlur(2.2))
        canvas.paste(strip, (ex, 0))

    # 아래 잔디
    bottom = oy + sh2
    if bottom < H:
        base = SRC.crop((400, 760, 600, 792)).resize((W, 1), Image.BILINEAR).getpixel((0, 0))
        dark = tuple(max(0, c - 16) for c in base)
        for y in range(bottom, H):
            t = (y - bottom) / max(1, H - bottom - 1)
            mix = tuple(round(base[i] + (dark[i] - base[i]) * t) for i in range(3))
            canvas.paste(Image.new('RGB', (W, 1), mix), (0, y))
        fade_h = min(24, H - bottom)
        blur = canvas.crop((0, bottom - 8, W, bottom + fade_h)).filter(ImageFilter.GaussianBlur(3))
        grad = Image.new('L', (1, fade_h + 8))
        for y in range(fade_h + 8):
            grad.putpixel((0, y), 255 if y < 8 else round(255 * (1 - (y - 8) / max(1, fade_h))))
        canvas.paste(blur, (0, bottom - 8), grad.resize((W, fade_h + 8)))

    canvas = canvas.filter(ImageFilter.GaussianBlur(0.2))
    out = ROOT / 'img' / out_name
    canvas.save(out, quality=92, subsampling=1)
    print('MB', canvas.size, 'scene', scene.size, 'ox', ox, 'oy', oy)
    canvas.resize((css_w, css_h), Image.LANCZOS).save(FIX / 'bg2_mb_view.png')


if __name__ == '__main__':
    build_pc()
    build_mb()
