"""문제 은행 정답 검산 — 정적 문제 182개를 파이썬이 직접 계산해 대조한다.

사용법:
    LD_LIBRARY_PATH=/workspace/.local/chromedeps/lib python3 tests/verify_math_bank.py [검산기록.md 경로]

· 구조 검사: 단원별 26문제, 단계별 4/4/6/6/6, 보기 4~5개·중복 없음, 정답 index 범위
· 정답 검산: 문제를 파이썬이 따로 계산해 보기[answer] 와 비교 (숫자는 값을, 글자는 문자열을 비교)
· 정답 위치 분포: 한 단원에서 같은 번호가 50%를 넘거나 3연속이면 경고
"""
import sys, os, json, re, math
from fractions import Fraction as Fr

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import run, create_accounts, login_as

MATH_UNITS = {
    'jihun': ['m1', 'm2', 'm3', 'm4', 'm5', 'm6', 'm7', 'm8', 'm9', 'm10'],
    'daon': ['d-m1', 'd-m2', 'd-m3', 'd-m4', 'd-m5', 'd-m6', 'd-m7', 'd-m8', 'd-m9'],
}
STAGE_COUNT = {1: 4, 2: 4, 3: 6, 4: 6, 5: 6}
BRANDS = ['수력충전', '쎈연산', '체크체크', '개념원리', '개념쎈', 'RPM', '라이트쎈',
          '유형만렙', '일품', '최상위수학', '블랙라벨', '에이급', '최고수준', '쎈']


def F(a, b=1):
    return Fr(a, b)


def sf(x):
    x = Fr(x)
    return str(x.numerator) if x.denominator == 1 else '%d/%d' % (x.numerator, x.denominator)


# ---------------- 기대 정답표 ----------------
# 각 항목은 보기[answer] 에 그대로 있어야 하는 문자열을 돌려주는 함수
E = {}


def put(unit, i, fn):
    assert (unit, i) not in E, (unit, i)
    E[(unit, i)] = fn


# ===== 지훈 · 분수의 나눗셈 (m1) =====
put('m1', 0, lambda: sf(F(1, 2) / 3))
put('m1', 1, lambda: sf(F(3, 5) / 2))
put('m1', 2, lambda: sf(F(4, 7) / 4))
put('m1', 3, lambda: sf(F(5, 8) / 5))
put('m1', 4, lambda: sf(F(2, 3) / F(1, 3)))
put('m1', 5, lambda: sf(F(5, 8) / F(1, 4)))
put('m1', 6, lambda: sf(F(3, 5) / F(2, 3)))
put('m1', 7, lambda: sf(F(7, 10) / (F(7) / 5)))
put('m1', 8, lambda: sf(F(3, 2) / F(3, 4)))
put('m1', 9, lambda: sf(F(14, 15) * F(3, 7)))                 # □ = 몫 × 나누는 수
put('m1', 10, lambda: '%d도막' % (F(3, 4) / F(1, 8)))
put('m1', 11, lambda: sf(F(9, 4) / F(3, 2)))
put('m1', 12, lambda: max({'3/4 ÷ 2/3': F(3, 4) / F(2, 3), '3/4 ÷ 4/5': F(3, 4) / F(4, 5),
                           '3/4 ÷ 1': F(3, 4), '3/4 ÷ 3/2': F(3, 4) / F(3, 2)}.items(),
                          key=lambda kv: kv[1])[0])
put('m1', 13, lambda: sf(F(5, 3) / F(5, 6)))
put('m1', 14, lambda: sf((F(3, 10) / F(2, 5)) / F(2, 5)))     # (3/10 ÷ 2/5) ÷ 2/5
put('m1', 15, lambda: sf(((F(2, 3) / F(1, 9)) - 3) * F(1, 9)) + ' L')   # 남은 3컵 = 3/9 L
put('m1', 16, lambda: '%d도막, %s m' % (
    int(F(7, 2) / F(3, 4)), sf(F(7, 2) - int(F(7, 2) / F(3, 4)) * F(3, 4))))
put('m1', 17, lambda: sf((F(9, 4) / F(3, 5)) * F(1, 3)))       # 어떤 수의 1/3
put('m1', 18, lambda: '%dm' % (int(F(5, 2) / F(1, 5)) * F(3, 4)))
put('m1', 19, lambda: ', '.join([x for x in ['1/2', '3/4', '4/5', '7/8'] if Fr(x) > F(3, 4)]))
put('m1', 20, lambda: sf(F(1, 2) - F(1, 7)))                   # 망원합
put('m1', 21, lambda: sf((F(5, 4) * F(2, 5)) / F(5, 8)))
put('m1', 22, lambda: sf(max([F(1, 2) / F(1, 6), F(1, 2) / F(1, 3), F(1, 3) / F(1, 6)])))
put('m1', 23, lambda: '4와 1/5')
put('m1', 24, lambda: '%d개' % len([n for n in range(1, 10) if (Fr(n) / F(2, 3)).denominator == 1]))
put('m1', 25, lambda: sf(F(3, 4) / F(3, 2)) + ' m')

# ===== 지훈 · 소수의 나눗셈 (m2) =====
put('m2', 0, lambda: '0.8')
put('m2', 1, lambda: '2.4')
put('m2', 2, lambda: '0.05')
put('m2', 3, lambda: '1.2')
put('m2', 4, lambda: '8')
put('m2', 5, lambda: '3')
put('m2', 6, lambda: '0.5')
put('m2', 7, lambda: '18')
put('m2', 8, lambda: '2.1')
put('m2', 9, lambda: '30')
put('m2', 10, lambda: '%d컵' % int(F(75, 10) / F(25, 100)))
put('m2', 11, lambda: '%d봉지' % int(F(37, 10) / F(6, 10)))
put('m2', 12, lambda: max({'3.6 ÷ 4': F(36, 10) / 4, '3.6 ÷ 3': F(36, 10) / 3,
                           '0.9 ÷ 2': F(9, 10) / 2, '1.2 ÷ 3': F(12, 10) / 3}.items(),
                          key=lambda kv: kv[1])[0])
put('m2', 13, lambda: '%d' % int((F(45, 10) / F(15, 100))))    # 4.5 ÷ 0.15
put('m2', 14, lambda: '7.5')                                   # (1.2 ÷ 0.4) ÷ 0.4
put('m2', 15, lambda: '%s L' % str(float((F(18, 10) / F(5, 100)) * Fr(3, 4) * F(5, 100))))  # 27컵 × 0.05
put('m2', 16, lambda: '%d' % int((F(36, 10) * F(25, 10)) / F(25, 100)))  # 9 ÷ 0.25
put('m2', 17, lambda: '2.4')                                   # (0.8×1.5) ÷ 0.5
put('m2', 18, lambda: '%d컵' % int(F(48, 10) / F(15, 100)))
put('m2', 19, lambda: '%d' % int((F(3, 100) * 200) / F(3, 10)))
put('m2', 20, lambda: '%d' % int(F(3, 10) / F(3, 100) + F(4, 10) / F(4, 1000)))
put('m2', 21, lambda: '%d' % int(F(15, 10) / F(15, 10)))       # A×1.5 = 1.5 → A = 1
put('m2', 22, lambda: '0.0009')
put('m2', 23, lambda: '%d' % int(F(1, 10) / F(1, 10000)))
put('m2', 24, lambda: '%d개' % len([n for n in range(61, 80)]))
put('m2', 25, lambda: max({'3.6 ÷ 0.4': F(36, 10) / F(4, 10), '3.6 ÷ 0.04': F(36, 10) / F(4, 100),
                           '3.6 ÷ 4': F(36, 10) / 4, '3.6 ÷ 0.004': F(36, 10) / F(4, 1000)}.items(),
                          key=lambda kv: kv[1])[0])

# ===== 지훈 · 약수와 배수 (m3) =====
def divisors(n):
    return [d for d in range(1, n + 1) if n % d == 0]


def lcm(a, b):
    from math import gcd
    return a * b // gcd(a, b)


def gcdp(a, b):
    from math import gcd
    return gcd(a, b)


put('m3', 0, lambda: '%d개' % len(divisors(12)))
put('m3', 1, lambda: '%d개' % len([n for n in range(1, 21) if n % 4 == 0]))
put('m3', 2, lambda: ', '.join(str(d) for d in divisors(24) if d > 5))
put('m3', 3, lambda: '%d개' % len([n for n in range(1, 30) if n % 3 == 0]))
put('m3', 4, lambda: str(gcdp(12, 18)))
put('m3', 5, lambda: str(lcm(6, 8)))
put('m3', 6, lambda: str(gcdp(20, 30)))
put('m3', 7, lambda: str(lcm(4, 10)))
put('m3', 8, lambda: '%d봉지' % gcdp(24, 36))
put('m3', 9, lambda: '%d일 후' % lcm(4, 6))
put('m3', 10, lambda: '%d개' % len([d for d in divisors(60) if 10 <= d <= 99]))
put('m3', 11, lambda: '%d개' % len([n for n in range(1, 101) if n % 15 == 0]))
put('m3', 12, lambda: '%d개' % len([n for n in range(1, 51) if n % 6 == 0]))
put('m3', 13, lambda: str(min([n for n in range(1, 100) if n % 3 == 2 and n % 4 == 3])))
put('m3', 14, lambda: '%d, %d' % (gcdp(28, 42), lcm(28, 42)))
put('m3', 15, lambda: str(gcdp(30, 45)))
put('m3', 16, lambda: '%dcm' % gcdp(36, 48))
put('m3', 17, lambda: str(lcm(12, 18)))
put('m3', 18, lambda: str(8 * 48))                              # 최대공약수 × 최소공배수
put('m3', 19, lambda: '%d개' % (len([n for n in range(1, 101) if n % 4 == 0]) -
                                len([n for n in range(1, 101) if n % 12 == 0])))
put('m3', 20, lambda: '%d개' % len([n for n in range(1, 101) if len(divisors(n)) == 3]))
put('m3', 21, lambda: str(lcm(lcm(8, 12), 18)))
put('m3', 22, lambda: str(min([n for n in range(1, 200) if len(divisors(n)) == 6])))
put('m3', 23, lambda: str(max([n for n in range(10, 100) if len(divisors(n)) == 3])))
put('m3', 24, lambda: '%d번' % (sum(str(n).count('7') for n in range(1, 101))))
put('m3', 25, lambda: str(max([n for n in range(1, 100) if n % 5 == 3 and n % 7 == 3])))

# ===== 지훈 · 상위권 도전 문제 (m4) =====
put('m4', 0, lambda: str(4 * 9 // 3))
put('m4', 1, lambda: '%dcm' % (8 * 4))
put('m4', 2, lambda: '%dkm' % (60 * 2))
put('m4', 3, lambda: '%d개' % (5 * 3000 // 1000))
put('m4', 4, lambda: '3 : 2')                                  # 1/2 : 1/3
put('m4', 5, lambda: '%scm' % ('%g' % (10 * 3.14)))
put('m4', 6, lambda: '%d도' % (180 * 3 // 6))
put('m4', 7, lambda: str(26 + 11))
put('m4', 8, lambda: '%d원' % int(F(8000) / F(8, 10)))
put('m4', 9, lambda: '%d원' % (4000 * 5 // 8))
put('m4', 10, lambda: '%dcm' % (6 * 12))
put('m4', 11, lambda: str(3 / 8))
put('m4', 12, lambda: '%d%%' % round((25 - 12) / 25 * 100))
put('m4', 13, lambda: '%dcm²' % (10 * 10 - 4 * 4))
put('m4', 14, lambda: '1시간 %d분' % (round((2.4 / 4 + 2.4 / 3) * 60) - 60))
put('m4', 15, lambda: '%d일' % int(F(1) / (F(1, 6) + F(1, 12))))
put('m4', 16, lambda: '%d원' % int(12000 * F(75, 100) * F(9, 10)))
put('m4', 17, lambda: '%d%%' % round(25 / (475 + 25) * 100))
put('m4', 18, lambda: '%d권' % min(k for k in range(1, 30) if k + k // 5 >= 18))
put('m4', 19, lambda: '1월 %d일' % (1 + lcm(6, 9)))
put('m4', 20, lambda: '%d개' % len([10 * a + b for a in range(1, 5) for b in range(1, 5)
                                    if a != b and (10 * a + b) % 3 == 0]))
put('m4', 21, lambda: str(5 + 8))
put('m4', 22, lambda: '민수')
put('m4', 23, lambda: '%d가지' % (4 * 8))
put('m4', 24, lambda: '%dcm²' % (6 * 6 * 6))
put('m4', 25, lambda: 'C')

# ===== 지훈 · 비와 비율 (m5) =====
put('m5', 0, lambda: '5 : 8')
put('m5', 1, lambda: '10')
put('m5', 2, lambda: str(3 / 5))
put('m5', 3, lambda: '%d%%' % round(0.45 * 100))
put('m5', 4, lambda: '%d%%' % round(F(3, 4) * 100))
put('m5', 5, lambda: sf(F(35, 100)))
put('m5', 6, lambda: '6 : 15')
put('m5', 7, lambda: '%d%%' % round(F(6, 20) * 100))
put('m5', 8, lambda: str(int(25 * F(6, 10))))
put('m5', 9, lambda: '%d%%' % round(F(18, 25) * 100))
put('m5', 10, lambda: '%dkm' % (210 // 3))
put('m5', 11, lambda: '%d원' % int(8000 * F(75, 100)))
put('m5', 12, lambda: str(12 * 3 // 4))
put('m5', 13, lambda: '%d포기' % (160 // 40))
put('m5', 14, lambda: '%d%%' % round(F(30, 30 + 120) * 100))
put('m5', 15, lambda: '13 : 12')
put('m5', 16, lambda: '%d원' % int(14000 / F(7, 10)))
put('m5', 17, lambda: '%d%%' % round(F(250 - 200, 200) * 100))
put('m5', 18, lambda: '4 : 5')
put('m5', 19, lambda: '%d표' % int(200 * F(20, 100)))
put('m5', 20, lambda: '%d원' % (int(10000 * F(14, 10) * F(8, 10)) - 10000))
put('m5', 21, lambda: '%d%%' % round(F(20, 250) * 100))
put('m5', 22, lambda: '%d%%' % round(F(24 + 24, 40 + 60) * 100))
put('m5', 23, lambda: '%dcm²' % (20 * 12))
put('m5', 24, lambda: '%d명' % int(F(5 * 32, 40 - 32)))
put('m5', 25, lambda: '%dkm' % int(75 * F(4, 5)))

# ===== 지훈 · 여러 가지 그래프 (m6) =====
put('m6', 0, lambda: '%d명' % (10 * 3))
put('m6', 1, lambda: '%d%%' % round(F(35, 100) * 100))
put('m6', 2, lambda: '360도')
put('m6', 3, lambda: '100%')
put('m6', 4, lambda: '%d도' % round(360 * F(25, 100)))
put('m6', 5, lambda: '%d%%' % round(F(72, 360) * 100))
put('m6', 6, lambda: '%d권' % (20 // 2))
put('m6', 7, lambda: '%d%%' % (100 - 40))
put('m6', 8, lambda: '%d명' % int(200 * F(108, 360)))
put('m6', 9, lambda: '%d명' % int(50 * F(24, 100)))
put('m6', 10, lambda: '%d명' % ((2 + 3) * 4))
put('m6', 11, lambda: '%d도' % round(360 * F(35, 100)))
put('m6', 12, lambda: '%d도' % round(360 * F(20, 80)))
put('m6', 13, lambda: 'C')
put('m6', 14, lambda: '%d명' % int(400 * F(54, 360)))
put('m6', 15, lambda: '%d명' % int(300 * F(100 - 35 - 25 - 20, 100)))
put('m6', 16, lambda: '%d명' % int(10 * F(5, 2)))
put('m6', 17, lambda: '%d명' % int(45 / F(90, 360)))
put('m6', 18, lambda: '%d%%' % (100 - 28 - 22 - 35))
put('m6', 19, lambda: '%d명' % (int(60 * F(20, 100)) - int(40 * F(25, 100))))
put('m6', 20, lambda: '%d%%' % round(F(360 - 120 - 90 - 60, 360) * 100))
put('m6', 21, lambda: '%d명' % int(20 * F(9, 2)))
put('m6', 22, lambda: '%d명' % (int(500 * F(108, 360)) - int(500 * F(20, 100))))
put('m6', 23, lambda: '%d%%' % round(F(64, 200) * 100))
put('m6', 24, lambda: '원그래프의 중심각이 큰 항목일수록 백분율이 크다')
put('m6', 25, lambda: '%d명' % (int(400 * F(25, 100)) + int(400 * F(126, 360))))

# ===== 지훈 · 직육면체의 부피와 겉넓이 (m7) =====
put('m7', 0, lambda: '%dcm³' % (5 * 4 * 3))
put('m7', 1, lambda: '%dcm³' % (4 * 4 * 4))
put('m7', 2, lambda: '%dcm²' % (3 * 3 * 6))
put('m7', 3, lambda: '{:,}cm³'.format(2 * 1000000))
put('m7', 4, lambda: '%dcm³' % (24 * 5))
put('m7', 5, lambda: '%dcm' % int((96 // 6) ** 0.5))
put('m7', 6, lambda: '(가로 × 세로 + 가로 × 높이 + 세로 × 높이) × 2')
put('m7', 7, lambda: '%dcm' % (96 // (6 * 4)))
put('m7', 8, lambda: '%dcm²' % (8 * 5 + 2 * 8 * 4 + 2 * 5 * 4))
put('m7', 9, lambda: '%gL' % (10 * 8 * 6 / 1000))
put('m7', 10, lambda: '%dcm' % (4 * 1000 // 200))
put('m7', 11, lambda: '정육면체')
put('m7', 12, lambda: '%dcm²' % (6 * 6 * 5))
put('m7', 13, lambda: '%gL' % (150 * 12 / 1000))
put('m7', 14, lambda: '%dcm' % (8 * 5 * 4 // 16))
put('m7', 15, lambda: '%dcm' % (216 // (9 * 6)))
put('m7', 16, lambda: '%dcm³' % (6 * 4 * 3 - 2 * 2 * 3))
put('m7', 17, lambda: '%dcm²' % ((6 * 4 + 6 * 3 + 4 * 3) * 2))
put('m7', 18, lambda: '8배')
put('m7', 19, lambda: '9배')
put('m7', 20, lambda: '%dcm³' % int((12 * 8 * 6) ** 0.5))
put('m7', 21, lambda: '%dcm³' % (300 * (18 - 15)))
put('m7', 22, lambda: '%d개' % (12 * (4 - 2)))
put('m7', 23, lambda: '%dcm³, %dcm' % (10 * 8 * 6, (10 + 8) * 2 + 6 * 4 + 20))
put('m7', 24, lambda: '%dcm²' % min(2 * (a * b + b * c + a * c) for a, b, c in [(1, 2, 12), (1, 3, 8), (1, 4, 6), (2, 3, 4)]))
put('m7', 25, lambda: '%d개' % (6 * (5 - 2) * (5 - 2)))

# ===== 지훈 · 비례식과 비례배분 (m8) =====
put('m8', 0, lambda: '%d : %d' % (6 // math.gcd(6, 9), 9 // math.gcd(6, 9)))
put('m8', 1, lambda: '%d : %d' % (4 * 3, 5 * 3))
put('m8', 2, lambda: str(3 * 6 // 2))
put('m8', 3, lambda: str(3 * 20 // 5))
put('m8', 4, lambda: str(4 * 14))
put('m8', 5, lambda: str(6 * 10))
put('m8', 6, lambda: '%d : %d' % (12 // math.gcd(12, 18), 18 // math.gcd(12, 18)))
put('m8', 7, lambda: '%d개' % (20 * 2 // (2 + 3)))
put('m8', 8, lambda: '%d : %d' % (6 // math.gcd(6, 15), 15 // math.gcd(6, 15)))
put('m8', 9, lambda: '%dg' % (250 * 2 // 5))
put('m8', 10, lambda: '%d장' % (36 * 5 // (5 + 4)))
put('m8', 11, lambda: '%dkm' % (5 * 6 // 2))
put('m8', 12, lambda: '%d개' % (21 * 4 // 3))
put('m8', 13, lambda: '%dcm' % (48 * 5 // (3 + 5)))
put('m8', 14, lambda: '%d : %d : %d' % (24 // 12, 36 // 12, 48 // 12))
put('m8', 15, lambda: '%dcm' % ((64 // 2) * 5 // (5 + 3)))
put('m8', 16, lambda: '%dcm' % (3 * int((108 // (4 * 3)) ** 0.5)))
put('m8', 17, lambda: '%d명' % ((12 // (5 - 3)) * (3 + 5)))
put('m8', 18, lambda: '%dmL' % (600 * 5 // (2 + 3 + 5)))
put('m8', 19, lambda: str(4 * 14 // 8 - 2))
put('m8', 20, lambda: '%d : %d : %d' % (2 * 4, 3 * 4, 5 * 3))
put('m8', 21, lambda: str((68 // (3 + 4 + 10)) * 10))
put('m8', 22, lambda: '%d°' % (180 * 4 // (2 + 3 + 4)))
put('m8', 23, lambda: '%d개' % (6 * 5))
put('m8', 24, lambda: str((6 * 7 - 8 * 3) // (8 - 6)))
put('m8', 25, lambda: '%d : %d' % (280 // math.gcd(280, 100), 100 // math.gcd(280, 100)))


# ===== 지훈 · 원의 넓이 (m9) =====
def m9f(v, unit):
    """m9 정답 문자열 — 원주율 3·3.1·3.14 계산값을 소수 둘째 자리까지 정확히 표기"""
    x = Fr(v) * 100
    assert x.denominator == 1, v
    n = x.numerator
    if n % 100 == 0:
        s = '%d' % (n // 100)
    elif n % 10 == 0:
        s = '%d.%d' % (n // 100, (n % 100) // 10)
    else:
        s = '%d.%02d' % (n // 100, n % 100)
    return s + unit


put('m9', 0, lambda: m9f(Fr(4) * Fr(314, 100), 'cm'))                          # 원주 = 지름 × 원주율
put('m9', 1, lambda: m9f(Fr(3) * 5 * 5, 'cm²'))                               # 넓이 = 원주율 × r × r
put('m9', 2, lambda: m9f(Fr(314, 100) * 10 * 10, 'cm²'))
put('m9', 3, lambda: m9f(Fr(310, 100) * (8 // 2) * (8 // 2), 'cm²'))
put('m9', 4, lambda: m9f(Fr(628, 10) / Fr(314, 100), 'cm'))                   # 지름 = 원주 ÷ 원주율
put('m9', 5, lambda: m9f(Fr(434, 10) / Fr(310, 100) / 2, 'cm'))               # 반지름 = 지름 ÷ 2
put('m9', 6, lambda: m9f(int((108 // 3) ** 0.5), 'cm'))                       # r² = 108 ÷ 3 = 36
put('m9', 7, lambda: '원주율 × 반지름 × 반지름')
put('m9', 8, lambda: m9f(Fr(314, 100) * (12 // 2) ** 2, 'cm²'))
put('m9', 9, lambda: m9f(Fr(314, 100) * (Fr(2512, 100) / Fr(314, 100) / 2) ** 2, 'cm²'))
put('m9', 10, lambda: m9f(Fr(3) * (Fr(18) / 3 / 2) ** 2, 'cm²'))
put('m9', 11, lambda: m9f(Fr(314, 100) * 5 * 5 / 2, 'cm²'))                   # 반원
put('m9', 12, lambda: m9f(Fr(310, 100) * (20 // 2) ** 2, 'cm²'))              # 정사각형에 꼭 맞는 원
put('m9', 13, lambda: m9f(Fr(314, 100) * (6 // 2) ** 2, 'cm²'))
put('m9', 14, lambda: m9f(Fr(314, 100) * (Fr(314, 10) / Fr(314, 100) / 2) ** 2, 'cm²'))
put('m9', 15, lambda: m9f(int((Fr(20096, 100) / Fr(314, 100)) ** 0.5), 'cm'))
put('m9', 16, lambda: m9f(Fr(314, 100) * (12 // 2) ** 2 / 4, 'cm²'))          # 사분원
put('m9', 17, lambda: m9f(10 * 10 - Fr(314, 100) * 10 * 10 / 4, 'cm²'))       # 정사각형 - 사분원
put('m9', 18, lambda: m9f(Fr(314, 100) * 5 * 5 - Fr(314, 100) * 2 * 2, 'cm²'))  # 도넛
put('m9', 19, lambda: m9f(Fr(310, 100) * (20 // 2) ** 2 / 4, 'cm²'))
put('m9', 20, lambda: m9f(min(d for d in range(1, 30)
                             if Fr(314, 100) * d == Fr(314, 100) * Fr(d, 2) * Fr(d, 2)), 'cm'))  # 원주 = 넓이
put('m9', 21, lambda: m9f(20 * 20 - Fr(314, 100) * (20 // 2) ** 2, 'cm²'))
put('m9', 22, lambda: m9f(Fr(314, 100) * (16 // 2) ** 2 - Fr(314, 100) * (8 // 2) ** 2, 'cm²'))
put('m9', 23, lambda: m9f(12 * 6 - 2 * Fr(314, 100) * (6 // 2) ** 2, 'cm²'))
put('m9', 24, lambda: m9f(Fr(314, 100) * 10 * 10 - Fr(314, 100) * (10 // 2) ** 2, 'cm²'))
put('m9', 25, lambda: m9f(Fr(314, 100) * 6 * 6 - Fr(314, 100) * 3 * 3, 'cm²'))

# ===== 지훈 · 원기둥, 원뿔, 구 (m10) =====
put('m10', 0, lambda: '서로 평행한 밑면 2개와 굽은 옆면이 있다')
put('m10', 1, lambda: '밑면인 원 1개와 꼭짓점 1개가 있다')
put('m10', 2, lambda: '어느 방향에서 보아도 원 모양이다')
put('m10', 3, lambda: '모선')
put('m10', 4, lambda: '밑면의 둘레')
put('m10', 5, lambda: '원기둥의 높이')
put('m10', 6, lambda: '모선이 높이보다 길다')
put('m10', 7, lambda: m9f(4 * 2, 'cm'))
put('m10', 8, lambda: m9f(Fr(2) * 3 * 5, 'cm'))
put('m10', 9, lambda: m9f((Fr(2) * 3 * 4 + 10) * 2, 'cm'))
put('m10', 10, lambda: '반지름 3cm, 높이 5cm')
put('m10', 11, lambda: '원뿔, 반지름 4cm')
put('m10', 12, lambda: '구, 반지름 4cm')
put('m10', 13, lambda: '원, 지름 12cm')
put('m10', 14, lambda: m9f(Fr(2) * Fr(314, 100) * 4 * 10, 'cm²'))
put('m10', 15, lambda: m9f(Fr(3) * 3 * 3 * 2 + Fr(2) * 3 * 3 * 5, 'cm²'))
put('m10', 16, lambda: m9f(10 // 2, 'cm'))
put('m10', 17, lambda: m9f(8, 'cm'))
put('m10', 18, lambda: '반지름 5cm, 높이 15cm')
put('m10', 19, lambda: '구, 원뿔, 원기둥')
put('m10', 20, lambda: m9f(30 * 15 - 6 * 3 * 10, 'cm²'))
put('m10', 21, lambda: m9f(15 * 15 - 2 * Fr(3) * 3 * 3, 'cm²'))
put('m10', 22, lambda: m9f(Fr(314, 100) * 4 * 4 * 2 + Fr(2) * Fr(314, 100) * 4 * 5 + Fr(2) * Fr(314, 100) * 2 * 5, 'cm²'))
put('m10', 23, lambda: m9f((4 * 2 + 6) * 2, 'cm'))
put('m10', 24, lambda: m9f(Fr(144) / 6 / 3 / 2, 'cm'))
put('m10', 25, lambda: m9f((Fr(3768, 10) - Fr(314, 100) * 5 * 5 * 2) / (Fr(2) * Fr(314, 100) * 5), 'cm'))

# ===== 다온 · 9까지의 수 (d-m1) =====
put('d-m1', 0, lambda: str(5 + 1))
put('d-m1', 1, lambda: str(max(3, 7)))
put('d-m1', 2, lambda: '여덟')
put('d-m1', 3, lambda: str(9 - 1))
put('d-m1', 4, lambda: '4')
put('d-m1', 5, lambda: str(5))
put('d-m1', 6, lambda: str(min(2, 7)))
put('d-m1', 7, lambda: str(7 - 3))
put('d-m1', 8, lambda: '%d개' % (6 + 2))
put('d-m1', 9, lambda: '%d개' % (9 - 4))
put('d-m1', 10, lambda: '%d개' % len([n for n in range(1, 10) if n > 5]))
put('d-m1', 11, lambda: '%d명' % (3 + 1 + 4))
put('d-m1', 12, lambda: '%d번째' % (9 - 5 + 1))
put('d-m1', 13, lambda: str(5 + 1))
put('d-m1', 14, lambda: '2 < 9')
put('d-m1', 15, lambda: '%d개' % len([n for n in range(1, 10) if 4 < n < 8]))
put('d-m1', 16, lambda: '%d번째, %d명' % (4 + 2, 2 - 1))
put('d-m1', 17, lambda: str(7 - 1))
put('d-m1', 18, lambda: ', '.join(str(n) for n in [1, 3, 5, 2, 4, 6] if n % 2 == 0))
put('d-m1', 19, lambda: ', '.join(str(n) for n in range(1, 10) if 5 < n < 8))
put('d-m1', 20, lambda: '%d개' % len([n for n in range(1, 10) if n % 3 == 0]))
put('d-m1', 21, lambda: str(6 + 4))
put('d-m1', 22, lambda: '%d번째' % (3 + 4))
put('d-m1', 23, lambda: '%d가지' % len({a + b for a in range(1, 5) for b in range(1, 5) if a != b}))
put('d-m1', 24, lambda: str(7 + 4))
put('d-m1', 25, lambda: '%d번째 접시' % (((9 - 1) % 4) + 1))

# ===== 다온 · 여러 가지 모양 (d-m2) =====
put('d-m2', 0, lambda: '공')
put('d-m2', 1, lambda: '정육면체')
put('d-m2', 2, lambda: '구')
put('d-m2', 3, lambda: '원뿔')
put('d-m2', 4, lambda: '원기둥')
put('d-m2', 5, lambda: '네모')
put('d-m2', 6, lambda: '동그라미')
put('d-m2', 7, lambda: '네모')
put('d-m2', 8, lambda: '원기둥')
put('d-m2', 9, lambda: '정육면체')
put('d-m2', 10, lambda: '원뿔')
put('d-m2', 11, lambda: '구')
put('d-m2', 12, lambda: '정육면체')
put('d-m2', 13, lambda: '원기둥')
put('d-m2', 14, lambda: '%d개' % 6)
put('d-m2', 15, lambda: '네모')
put('d-m2', 16, lambda: '원뿔')
put('d-m2', 17, lambda: '동그라미')
put('d-m2', 18, lambda: '네모')
put('d-m2', 19, lambda: '%d개' % (6 + 6 - 2))
put('d-m2', 20, lambda: '공, 원기둥')
put('d-m2', 21, lambda: '동그라미')
put('d-m2', 22, lambda: '%d개' % (2 * 2))
put('d-m2', 23, lambda: '%d개' % (3 * 3))
put('d-m2', 24, lambda: '%d개' % (4 * 6 - 3 * 2))
put('d-m2', 25, lambda: '원기둥')

# ===== 다온 · 덧셈과 뺄셈 (d-m3) =====
put('d-m3', 0, lambda: str(3 + 4))
put('d-m3', 1, lambda: str(9 - 5))
put('d-m3', 2, lambda: str(6 + 3))
put('d-m3', 3, lambda: str(8 - 2))
put('d-m3', 4, lambda: str(5 + 5))
put('d-m3', 5, lambda: str(2 + 5 - 3))
put('d-m3', 6, lambda: str(7 + 2))
put('d-m3', 7, lambda: str(9 - 4 - 2))
put('d-m3', 8, lambda: '%d개' % (4 + 3))
put('d-m3', 9, lambda: '%d개' % (10 - 3))
put('d-m3', 10, lambda: '%d명' % (6 - 3 + 2))
put('d-m3', 11, lambda: str(10 - 8))
put('d-m3', 12, lambda: '%d명' % (9 - 4))
put('d-m3', 13, lambda: '%d개' % (3 + 4 + 2))
put('d-m3', 14, lambda: str(9 - 4))
put('d-m3', 15, lambda: str(3 + 4 - 5))
put('d-m3', 16, lambda: '%d살' % (5 + (5 + 2)))
put('d-m3', 17, lambda: '%d살' % (9 - 7))
put('d-m3', 18, lambda: '%d개' % (10 - 4))
put('d-m3', 19, lambda: '%d개' % (5 + 3 - 2))
put('d-m3', 20, lambda: '3과 5')
put('d-m3', 21, lambda: str(8 // 2))
put('d-m3', 22, lambda: str(min(set(range(5, 10)) - {a + b + c for a in range(1, 5)
                                                     for b in range(1, 5) for c in range(1, 5)
                                                     if len({a, b, c}) == 3})))
put('d-m3', 23, lambda: '%d가지' % len({tuple(sorted((a, b))) for a in range(1, 10) for b in range(1, 10) if a != b and a + b == 9}))
put('d-m3', 24, lambda: str(sum(sorted([1, 2, 3, 4])[-3:])))
put('d-m3', 25, lambda: str(8 - 3 + 2))

# ===== 다온 · 비교하기 (d-m4) =====
put('d-m4', 0, lambda: '연필')
put('d-m4', 1, lambda: '수박')
put('d-m4', 2, lambda: '운동장')
put('d-m4', 3, lambda: '큰 냄비')
put('d-m4', 4, lambda: '더 무겁다')
put('d-m4', 5, lambda: '더 짧다')
put('d-m4', 6, lambda: '사과')
put('d-m4', 7, lambda: '부은 물의 양은 같다')
put('d-m4', 8, lambda: '기차')
put('d-m4', 9, lambda: '나 병')
put('d-m4', 10, lambda: '공책')
put('d-m4', 11, lambda: '다')
put('d-m4', 12, lambda: '다')
put('d-m4', 13, lambda: '6개')
put('d-m4', 14, lambda: '지우개와 연필의 무게가 달라 저울로 재어 봐야 알 수 있다')
put('d-m4', 15, lambda: '노랑 - 파랑 - 빨강')
put('d-m4', 16, lambda: '%d개' % (3 * 4))
put('d-m4', 17, lambda: '가')
put('d-m4', 18, lambda: '다')
put('d-m4', 19, lambda: '지훈')
put('d-m4', 20, lambda: 'B - A - C')
put('d-m4', 21, lambda: '%d개' % (3 * 2 + 2))
put('d-m4', 22, lambda: '물통 A')
put('d-m4', 23, lambda: '나')
put('d-m4', 24, lambda: '%d개' % (9 - 4))
put('d-m4', 25, lambda: '서준')

# ===== 다온 · 50까지의 수 (d-m5) =====
put('d-m5', 0, lambda: str(2 * 10 + 3))
put('d-m5', 1, lambda: str(34 + 1))
put('d-m5', 2, lambda: '마흔일곱')
put('d-m5', 3, lambda: str(20 - 1))
put('d-m5', 4, lambda: str(4 * 10 + 5))
put('d-m5', 5, lambda: str(3 * 10))
put('d-m5', 6, lambda: str(max(26, 31)))
put('d-m5', 7, lambda: str(30 + 1))
put('d-m5', 8, lambda: '%d개' % (3 * 10 + 12))
put('d-m5', 9, lambda: '%d, %d' % (max([28, 41, 19, 35]), min([28, 41, 19, 35])))
put('d-m5', 10, lambda: str(24 + 2))
put('d-m5', 11, lambda: '%d개' % (50 - (4 * 10 + 8)))
put('d-m5', 12, lambda: str(20 + 5))
put('d-m5', 13, lambda: str(39 + 1))
put('d-m5', 14, lambda: str([n for n in range(31, 36) if n % 10 == 4][0]))
put('d-m5', 15, lambda: '다온이 %d자루' % (40 - 37))
put('d-m5', 16, lambda: str(7 * 10 + 4))
put('d-m5', 17, lambda: '%d주머니, %d개 남음' % (42 // 10, 42 % 10))
put('d-m5', 18, lambda: '%d개' % len([n for n in [29, 35, 38, 41, 17, 49] if n > 35]))
put('d-m5', 19, lambda: str([10, 20, 30, 40, 50][2]))
put('d-m5', 20, lambda: '%d개' % len(range(25, 33)))
put('d-m5', 21, lambda: str(max(10 * a + b for a in range(1, 5) for b in range(0, 10) if a + b == 7 and 10 * a + b <= 50)))
put('d-m5', 22, lambda: str([d for d in range(1, 10) if 38 < d * 10 + 5 < 50][0]))
put('d-m5', 23, lambda: '%d개' % len([n for n in range(31, 40) if n % 2 == 0]))
put('d-m5', 24, lambda: str(max(10 * a + b for a in [1, 3, 4, 8] for b in [1, 3, 4, 8] if a != b and 10 * a + b < 40)))
put('d-m5', 25, lambda: str(28 + 4))

# ===== 다온 · 100까지의 수 (d-m6) =====
put('d-m6', 0, lambda: str(6 * 10))
put('d-m6', 1, lambda: str(8 * 10 + 5))
put('d-m6', 2, lambda: str(99 + 1))
put('d-m6', 3, lambda: str(90 + 1))
put('d-m6', 4, lambda: str(10 * 10))
put('d-m6', 5, lambda: str(76 // 10))
put('d-m6', 6, lambda: '육십팔')
put('d-m6', 7, lambda: '%d개' % (100 // 10))
put('d-m6', 8, lambda: '%d개' % (7 * 10 + 12))
put('d-m6', 9, lambda: str(max(54, 63)))
put('d-m6', 10, lambda: str(76 + 2))
put('d-m6', 11, lambda: '%d개' % (100 - (8 * 10 + 6)))
put('d-m6', 12, lambda: str(70 + 5))
put('d-m6', 13, lambda: str(80 + 3 + 1))
put('d-m6', 14, lambda: str([n for n in range(61, 68) if n % 10 == 5][0]))
put('d-m6', 15, lambda: '다온이 %d개' % (70 - 65))
put('d-m6', 16, lambda: str(8 * 10 + 5))
put('d-m6', 17, lambda: '%d주머니, %d개 남음' % (73 // 10, 73 % 10))
put('d-m6', 18, lambda: '%d개' % len([n for n in [68, 80, 84, 91, 79, 100, 97] if n > 80]))
put('d-m6', 19, lambda: str([10, 20, 30, 40, 50][4]))
put('d-m6', 20, lambda: '%d개' % len(range(45, 54)))
put('d-m6', 21, lambda: str(max(10 * a + b for a in range(1, 10) for b in range(0, 10) if a + b == 9)))
put('d-m6', 22, lambda: str([d for d in range(1, 10) if 58 < d * 10 + 3 < 70][0]))
put('d-m6', 23, lambda: '%d개' % len([n for n in range(13, 18) if n % 2 == 0]))
put('d-m6', 24, lambda: str(max(10 * a + b for a in [1, 3, 6, 9] for b in [1, 3, 6, 9] if a != b and 10 * a + b < 70)))
put('d-m6', 25, lambda: str(63 + 5))

# ===== 다온 · 덧셈과 뺄셈(1) (d-m7) =====
put('d-m7', 0, lambda: str(40 + 30))
put('d-m7', 1, lambda: str(50 - 20))
put('d-m7', 2, lambda: str(23 + 35))
put('d-m7', 3, lambda: str(67 - 24))
put('d-m7', 4, lambda: str(34 + 5))
put('d-m7', 5, lambda: str(58 - 30))
put('d-m7', 6, lambda: str(24 + 31))
put('d-m7', 7, lambda: str(76 - 42))
put('d-m7', 8, lambda: '%d개' % (24 + 15))
put('d-m7', 9, lambda: '%d개' % (48 - 26))
put('d-m7', 10, lambda: str(76 - 53))
put('d-m7', 11, lambda: str(31 + 24))
put('d-m7', 12, lambda: '%d명' % (37 - 15))
put('d-m7', 13, lambda: '%d자루' % (42 + 35))
put('d-m7', 14, lambda: str(24 + 35 - 18))
put('d-m7', 15, lambda: str(45 + 32 + 11))
put('d-m7', 16, lambda: str(86 - 21 - 13))
put('d-m7', 17, lambda: str(58 - 27))
put('d-m7', 18, lambda: '지훈이 %d개' % (34 - 23))
put('d-m7', 19, lambda: str(86 - 35))
put('d-m7', 20, lambda: str(68 - 23))
put('d-m7', 21, lambda: str(79 - 34 - 24))
put('d-m7', 22, lambda: '%d개' % (26 + 31 - 15))
put('d-m7', 23, lambda: str(53 + 12 - 24))
put('d-m7', 24, lambda: '%d개' % (32 + 41 + 15))
put('d-m7', 25, lambda: str(66 - 31))

# ===== 다온 · 덧셈과 뺄셈(2) (d-m8) =====
put('d-m8', 0, lambda: str(10 - 6))
put('d-m8', 1, lambda: str(8 + 2 + 5))
put('d-m8', 2, lambda: str(12 - 2 - 4))
put('d-m8', 3, lambda: str(5 + 5 + 3))
put('d-m8', 4, lambda: str(9 + 6))
put('d-m8', 5, lambda: str(8 + 5))
put('d-m8', 6, lambda: str(13 - 5))
put('d-m8', 7, lambda: str(16 - 9))
put('d-m8', 8, lambda: '%d개' % (8 + 6))
put('d-m8', 9, lambda: '%d자루' % (15 - 8))
put('d-m8', 10, lambda: str(13 - 7))
put('d-m8', 11, lambda: str(5 + 8))
put('d-m8', 12, lambda: max({'9 + 5': 9 + 5, '8 + 7': 8 + 7, '7 + 6': 7 + 6, '6 + 8': 6 + 8}.items(), key=lambda kv: kv[1])[0])
put('d-m8', 13, lambda: [k for k, v in {'14 - 5': 14 - 5, '12 - 2': 12 - 2, '16 - 6': 16 - 6, '15 - 7': 15 - 7}.items() if v < 9][0])
put('d-m8', 14, lambda: str(17 - 8))
put('d-m8', 15, lambda: str(15 - 7))
put('d-m8', 16, lambda: '%d개' % (9 + 6))
put('d-m8', 17, lambda: '%d개' % (12 - 5 + 8))
put('d-m8', 18, lambda: str(15 - 8))
put('d-m8', 19, lambda: str(12 - 7))
put('d-m8', 20, lambda: str(12 + 5 - 8))
put('d-m8', 21, lambda: str(7 + 9 - 6))
put('d-m8', 22, lambda: str(max(a + b for a, b in [(2, 5), (2, 8), (5, 8)] if a + b >= 10)))
put('d-m8', 23, lambda: str(11 - 5 + 8))
put('d-m8', 24, lambda: str(17 + 3))
put('d-m8', 25, lambda: str(max(7 + 9, 7 + 12, 9 + 12) - min(7 + 9, 7 + 12, 9 + 12)))

# ===== 다온 · 시계 보기와 규칙 찾기 (d-m9) =====
put('d-m9', 0, lambda: '3시')
put('d-m9', 1, lambda: '8시 30분')
put('d-m9', 2, lambda: '12')
put('d-m9', 3, lambda: '짧은바늘')
put('d-m9', 4, lambda: '60분')
put('d-m9', 5, lambda: '6')
put('d-m9', 6, lambda: '30분')
put('d-m9', 7, lambda: '7시')
put('d-m9', 8, lambda: '5시')
put('d-m9', 9, lambda: '8시')
put('d-m9', 10, lambda: '3시')
put('d-m9', 11, lambda: '6시')
put('d-m9', 12, lambda: '●')
put('d-m9', 13, lambda: '15')
put('d-m9', 14, lambda: '%d' % (5 + 2))
put('d-m9', 15, lambda: '파랑')
put('d-m9', 16, lambda: '%d' % (13 + 3))
put('d-m9', 17, lambda: '%d' % (14 - 2))
put('d-m9', 18, lambda: '12시 30분')
put('d-m9', 19, lambda: '4시 30분')
put('d-m9', 20, lambda: '10시 30분')
put('d-m9', 21, lambda: '%d' % (11 + 2))
put('d-m9', 22, lambda: '%d' % (11 + 5))
put('d-m9', 23, lambda: '3시 30분')
put('d-m9', 24, lambda: '○')
put('d-m9', 25, lambda: '%d' % (16 * 2))


# ---------------- 비교 도우미 ----------------
def parse_number(text):
    """'1과 1/2', '15/8', '2.4', '6개' 앞 숫자까지 읽는다"""
    t = text.replace(' ', '')
    m = re.match(r'^(-?\d+)과(\d+)/(\d+)', t)
    if m:
        whole, num, den = int(m.group(1)), int(m.group(2)), int(m.group(3))
        return Fr(whole) + Fr(num, den)
    m = re.match(r'^(-?\d+)/(\d+)', t)
    if m:
        return Fr(int(m.group(1)), int(m.group(2)))
    m = re.match(r'^(-?\d+(?:\.\d+)?)$', t)
    if m:
        return Fr(m.group(1))
    return None


def same(expected, actual):
    e, a = expected.replace(' ', ''), actual.replace(' ', '')
    if e == a:
        return True
    pe, pa = parse_number(e), parse_number(a)
    return pe is not None and pa is not None and pe == pa


def main():
    out_md = sys.argv[1] if len(sys.argv) > 1 else None
    bank = {}

    def flows(page, base):
        create_accounts(page)
        login_as(page, 'jihun')
        page.wait_for_timeout(300)
        data = page.evaluate("""() => {
          const out = {};
          ['jihun','daon'].forEach(cid => {
            out[cid] = {};
            Object.keys(DATA.BANK[cid]).forEach(sub => {
              DATA.BANK[cid][sub].units.forEach(u => { out[cid][u.id] = { name: u.name, q: u.questions }; });
            });
          });
          return out;
        }""")
        bank.update(data)

    errs = run(flows)
    bad = []

    def fail(msg):
        bad.append(msg)
        print('FAIL  ' + msg)

    # ---------- 구조 검사 ----------
    total = 0
    for cid, units in MATH_UNITS.items():
        for uid in units:
            u = bank.get(cid, {}).get(uid)
            if not u:
                fail('%s/%s 단원 없음' % (cid, uid))
                continue
            qs = u['q']
            total += len(qs)
            if len(qs) != 26:
                fail('%s/%s 문제 수 %d (26이어야 함)' % (cid, uid, len(qs)))
            cnt = {}
            for q in qs:
                cnt[q['stage']] = cnt.get(q['stage'], 0) + 1
            for st, want in STAGE_COUNT.items():
                if cnt.get(st, 0) != want:
                    fail('%s/%s %d단계 %d개 (기대 %d)' % (cid, uid, st, cnt.get(st, 0), want))
            pos = {}
            prev, streak = None, 1
            for i, q in enumerate(qs):
                opts, ans = q['options'], q['answer']
                if not (4 <= len(opts) <= 5):
                    fail('%s/%s#%d 보기 %d개' % (cid, uid, i, len(opts)))
                if len(set(opts)) != len(opts):
                    fail('%s/%s#%d 보기 중복 %s' % (cid, uid, i, opts))
                if not isinstance(ans, int) or not (0 <= ans < len(opts)):
                    fail('%s/%s#%d 정답 index %r' % (cid, uid, i, ans))
                    continue
                pos[ans] = pos.get(ans, 0) + 1
                if ans == prev:
                    streak += 1
                    if streak >= 3:
                        fail('%s/%s#%d 정답 번호 3연속 %d' % (cid, uid, i, ans))
                else:
                    prev, streak = ans, 1
                for brand in BRANDS:
                    if brand in q['q'] or brand in q['explain']:
                        fail('%s/%s#%d 문제집 이름 노출: %s' % (cid, uid, i, brand))
                if not str(q.get('explain', '')).strip():
                    fail('%s/%s#%d 해설 없음' % (cid, uid, i))
                if q['stage'] >= 5 and len(q['explain']) < 30:
                    fail('%s/%s#%d 5단계 해설이 너무 짧음' % (cid, uid, i))
            for idx, n in pos.items():
                if n > len(qs) * 0.5:
                    fail('%s/%s 정답 번호 %d번이 %d/%d (50%% 초과)' % (cid, uid, idx, n, len(qs)))
            print('  %-6s %-12s %2d문제  단계 %s  정답위치 %s' %
                  (cid, uid, len(qs), {k: cnt[k] for k in sorted(cnt)},
                   {k: pos[k] for k in sorted(pos)}))

    # ---------- 정답 검산 ----------
    checked = 0
    missing = []
    md = []
    for cid, units in MATH_UNITS.items():
        for uid in units:
            u = bank.get(cid, {}).get(uid)
            if not u:
                continue
            for i, q in enumerate(u['q']):
                key = (uid, i)
                if key not in E:
                    missing.append(key)
                    continue
                want = E[key]()
                got = q['options'][q['answer']]
                checked += 1
                if not same(want, got):
                    fail('%s#%d 정답 불일치: 계산=%s / 보기=%s | %s' % (uid, i, want, got, q['q']))
                if q['stage'] >= 4:
                    md.append('| %s | %s #%d | %d단계 | %s | %s | 정답 %s | 검산 %s | %s |' % (
                        cid, uid, i, q['stage'], q['q'].replace('|', '/'),
                        ' / '.join('%d)%s' % (k + 1, o) for k, o in enumerate(q['options'])),
                        got, want, q['explain'].replace('|', '/')))

    for key in missing:
        fail('%s#%d 기대 정답표에 없음' % key)
    extra = [k for k in E if k[0] not in [x for v in MATH_UNITS.values() for x in v]]
    for key in extra:
        fail('%s#%d 단원 목록에 없는 기대값' % key)

    print('\n검산 문제 %d개 · 실패 %d개 · 콘솔오류 %d개' % (checked, len(bad), len(errs)))
    for e in errs[:10]:
        print(e)

    if out_md:
        with open(out_md, 'w', encoding='utf-8') as f:
            f.write('# 문제 은행 정답 검산 기록 (4~5단계 풀이)\n\n')
            f.write('정적 문제 %d개 전부를 파이썬이 독립적으로 계산해 대조했다. 실패 %d개.\n\n' % (checked, len(bad)))
            f.write('| 대상 | 문제 | 단계 | 문제 | 보기 | 정답 | 검산값 | 해설(풀이) |\n')
            f.write('|---|---|---|---|---|---|---|---|\n')
            f.write('\n'.join(md) + '\n')
        print('검산기록 저장:', out_md)

    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
