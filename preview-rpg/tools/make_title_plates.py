# -*- coding: utf-8 -*-
"""카드 제목용 판(나무)을 title-blue.png와 같은 각진 베벨 모양으로 만든다."""
import os
from PIL import Image, ImageDraw

OUT = os.path.join(os.path.dirname(__file__), '..', 'img')


def panel(name, w, h, top, mid, bot, edge, silver, bw=3, c=10, S=3):
    def beveled(x0, y0, x1, y1, c):
        return [(x0 + c, y0), (x1 - c, y0), (x1, y0 + c), (x1, y1 - c),
                (x1 - c, y1), (x0 + c, y1), (x0, y1 - c), (x0, y0 + c)]

    def lerp(a, b, t):
        return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))

    W, H = w * S, h * S
    C = c * S
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for inset, col in [(0, edge + (255,)), (1 * S, silver + (255,)), (3 * S, silver + (255,))]:
        d.polygon(beveled(inset, inset, W - 1 - inset, H - 1 - inset, max(2, C - inset // 2)), fill=col)
    inner = bw * S
    x0, y0, x1, y1 = inner, inner, W - 1 - inner, H - 1 - inner
    grad = Image.new('RGB', (x1 - x0 + 1, y1 - y0 + 1))
    gd = ImageDraw.Draw(grad)
    gh = grad.height
    for i in range(gh):
        t = i / max(1, gh - 1)
        col = lerp(top, mid, t / .5) if t < .5 else lerp(mid, bot, (t - .5) / .5)
        gd.line([(0, i), (grad.width, i)], fill=col)
    # 나뭇결 느낌의 가로 줄
    for i in range(0, gh, 7 * S):
        gd.line([(0, i), (grad.width, i)], fill=lerp(bot, (0, 0, 0), .10))
    for i in range(3 * S, gh, 9 * S):
        gd.line([(0, i), (grad.width, i)], fill=lerp(top, (255, 255, 255), .10))
    m = Image.new('L', img.size, 0)
    ImageDraw.Draw(m).polygon(beveled(x0, y0, x1, y1, max(2, C - inner // 2)), fill=255)
    img.paste(grad, (x0, y0), m.crop((x0, y0, x1 + 1, y1 + 1)))
    img.save(os.path.join(OUT, name))
    print(name, img.size)


panel('title-wood.png', 200, 46,
      top=(196, 136, 66), mid=(158, 96, 32), bot=(116, 66, 20),
      edge=(56, 28, 6), silver=(228, 186, 122), bw=3, c=10)
