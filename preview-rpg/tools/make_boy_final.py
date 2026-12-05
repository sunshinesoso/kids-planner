# -*- coding: utf-8 -*-
"""지훈 캐릭터 최종본 — 기존 alpha(머리·양팔·배낭) + 원본에서 이어 붙인 몸통.

boy_combo.py 의 결과를 alpha 포함 PNG 로 저장하고, 여백을 잘라 img/hero-boy.png 로 쓴다.
실행: python3 tools/make_boy_final.py
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path('/workspace/work/scratch-rpg/fix')))
import numpy as np
from PIL import Image

OUTROOT = pathlib.Path(__file__).resolve().parent.parent
FIX = pathlib.Path('/workspace/work/scratch-rpg/fix')

SCRATCH = FIX / 'boy_combo.py'
code = SCRATCH.read_text()
code = code.split("def main():")[0]
exec(code)

# main() 과 같은 조립을 하되 RGBA 로 저장
x0, y0, x1, y1 = CANVAS
W, H = x1 - x0, y1 - y0
rgb = A[y0:y1, x0:x1].astype(np.uint8)

old = Image.open(OLD).convert('RGBA')
oa = np.array(old.resize((old.width // 3, old.height // 3), Image.LANCZOS))[:, :, 3]
alpha = np.zeros((H, W), np.uint8)
ox, oy = OLD_OFF[0] - x0, OLD_OFF[1] - y0
hh, ww = min(oa.shape[0], H - oy), min(oa.shape[1], W - ox)
alpha[oy:oy + hh, ox:ox + ww] = oa[:hh, :ww]

ta = torso_alpha()
tx, ty = TORSO[0] - x0, TORSO[1] - y0
region = alpha[ty:ty + ta.shape[0], tx:tx + ta.shape[1]]
alpha[ty:ty + ta.shape[0], tx:tx + ta.shape[1]] = np.maximum(region, ta.astype(np.uint8) * 255)

# 몸통 밖에 떨어진 자잘한 조각(명판 테두리 등) 제거 — 가장 큰 덩어리만 남긴다
import cv2
_n, _lbl, _st, _ = cv2.connectedComponentsWithStats((alpha > 40).astype(np.uint8), 4)
if _n > 1:
    _areas = _st[1:, cv2.CC_STAT_AREA]
    _keep = 1 + int(np.argmax(_areas))
    _mask = (_lbl == _keep)
    # 큰 덩어리(2% 이상)는 함께 유지
    for _i, _a in enumerate(_areas, 1):
        if _a >= _areas.max() * 0.02:
            _mask |= (_lbl == _i)
    alpha = np.where(_mask, alpha, 0).astype(np.uint8)

# 오른쪽 위 명판 잔여물 제거
ay, ax = np.mgrid[0:H, 0:W]
alpha[(ax + x0 >= 236) & (ay + y0 <= 136)] = 0

# 머리와 든 주먹 사이로 비치는 배경(하늘·먼 산) 제거
sub = rgb.copy()
mx = sub.max(axis=2).astype(int)
mn = sub.min(axis=2).astype(int)
skyish = (mx - mn < 45) & (mx > 70) & (mx < 200)
b0 = rgb[:, :, 2].astype(int); g0 = rgb[:, :, 1].astype(int)
skyish |= (b0 > 150) & (b0 > g0 + 6)
gap = (ax + x0 >= 225) & (ax + x0 <= 294) & (ay + y0 >= 108) & (ay + y0 <= 190)
alpha[gap & skyish] = 0

# 오른쪽 세로로 남은 명판 테두리 선 제거 (캔버스 좌표 기준)
alpha[:, 177:] = 0

img = Image.fromarray(np.dstack([rgb, alpha]), 'RGBA')
ys, xs = np.where(alpha > 18)
img = img.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
print('cut', img.size)
big = img.resize((img.width * 3, img.height * 3), Image.LANCZOS)
big.save(OUTROOT / 'img' / 'hero-boy.png')
print('saved hero-boy.png', big.size)

prev = Image.new('RGB', big.size, (255, 0, 255))
prev.paste(big, (0, 0), big)
prev.save(str(FIX) + '/boy_final_preview.png')
