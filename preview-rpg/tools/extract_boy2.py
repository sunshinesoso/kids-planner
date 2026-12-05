# -*- coding: utf-8 -*-
"""지훈 캐릭터를 GrabCut으로 다시 오린다 (3차).

색 임계값 방식은 청록 옷·검은 외곽선·남색 명판이 서로 비슷해 계속 몸통을
먹었다. GrabCut은 색 분포(GMM)로 경계를 잡고, 아래처럼 확실한 씨앗을 준다.
  · 확실한 배경 : 테두리 3px + 하늘/나뭇잎/명판 영역
  · 확실한 캐릭터: 얼굴·티셔츠·배낭·청바지 위의 점들
실행: python3 tools/extract_boy2.py
결과: img/hero-boy.png, /workspace/work/scratch-rpg/fix/boy_preview.png
"""
import os

import cv2
import numpy as np
from PIL import Image

SRC = '/workspace/attachments/2026-12-05/17669-618f351d531b4ee0b09311708ba16f94.jpg'
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'img')
FIX = '/workspace/work/scratch-rpg/fix'

BOX = (96, 100, 264, 276)   # x0, y0, x1, y1


def extract(scale=3, tag='boy'):
    im = Image.open(SRC).convert('RGB')
    x0, y0, x1, y1 = BOX
    crop = im.crop(BOX)
    a = np.array(crop)
    h, w, _ = a.shape
    r, g, b = a[:, :, 0].astype(int), a[:, :, 1].astype(int), a[:, :, 2].astype(int)

    mask = np.full((h, w), cv2.GC_PR_FGD, np.uint8)

    # 테두리 = 확실한 배경
    mask[:3, :] = cv2.GC_BGD
    mask[-3:, :] = cv2.GC_BGD
    mask[:, :3] = cv2.GC_BGD
    mask[:, -3:] = cv2.GC_BGD

    # 뚜렷한 배경색 = 확실한 배경
    sky = (b > 150) & (b > g + 6)
    green = (g > 70) & (g > b + 25) & (g > r + 20)
    navy = (b > 50) & (b > g + 24) & (g > 38) & (r < 70)
    mask[sky | green | navy] = cv2.GC_BGD

    # 확실한 캐릭터 씨앗 (원본 좌표 → 크롭 좌표)
    seeds_fg = [(150, 150), (170, 185), (200, 200), (150, 235), (120, 225),
                (215, 235), (185, 255), (205, 262), (170, 262), (140, 215),
                (232, 150), (225, 180), (128, 152), (155, 140)]
    for (sx, sy) in seeds_fg:
        cx, cy = sx - x0, sy - y0
        if 0 <= cy < h and 0 <= cx < w:
            cv2.circle(mask, (cx, cy), 3, cv2.GC_FGD, -1)

    bgd, fgd = np.zeros((1, 65), np.float64), np.zeros((1, 65), np.float64)
    cv2.grabCut(a, mask, None, bgd, fgd, 6, cv2.GC_INIT_WITH_MASK)
    fg = np.isin(mask, [cv2.GC_FGD, cv2.GC_PR_FGD])

    # 가장 큰 덩어리만
    n, lbl, stats, _ = cv2.connectedComponentsWithStats(fg.astype(np.uint8), 4)
    if n > 1:
        idx = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
        fg = (lbl == idx)

    # 구멍 메우기
    fgu = fg.astype(np.uint8)
    contours, _ = cv2.findContours(fgu, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    filled = np.zeros_like(fgu)
    cv2.drawContours(filled, contours, -1, 1, -1)
    fg = filled.astype(bool)

    ys, xs = np.where(fg)
    print('bbox', xs.min() + x0, ys.min() + y0, xs.max() + x0, ys.max() + y0,
          'size', xs.max() - xs.min() + 1, ys.max() - ys.min() + 1)

    alpha = (fg * 255).astype('uint8')
    out = Image.fromarray(np.dstack([a, alpha]), 'RGBA')
    out = out.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
    out = out.resize((out.width * scale, out.height * scale), Image.LANCZOS)
    out.save(os.path.join(OUT, 'hero-boy.png'))
    print('saved', out.size)

    prev = Image.new('RGB', out.size, (255, 0, 255))
    prev.paste(out, (0, 0), out)
    prev.save(os.path.join(FIX, tag + '_preview.png'))


if __name__ == '__main__':
    extract()
