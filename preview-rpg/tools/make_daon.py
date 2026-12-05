# -*- coding: utf-8 -*-
"""index.html(지훈)에서 daon.html(다온)을 만든다. 값만 바꿔 끼운다."""
import os
import re

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src = open(os.path.join(BASE, 'index.html'), encoding='utf-8').read()
s = src


def rep(a, b, count=1):
    global s
    assert a in s, a[:60]
    s = s.replace(a, b, count)


rep('<title>우리 아이 플래너 — 원본 구도 시안 (지훈)</title>',
    '<title>우리 아이 플래너 — 원본 구도 시안 (다온)</title>')

# 아이 전환 스위치는 2026-12-05 네 번째 수정에서 제거됨(우측 상단은 알림·설정만)

# 히어로
rep('<img class="hchar" src="img/hero-boy.png" alt="지훈 캐릭터">',
    '<img class="hchar girl" src="img/hero-girl.png" alt="다온 캐릭터">')
rep('<div class="nm">지훈이<i>👑</i></div>', '<div class="nm">다온이<i>👑</i></div>')
rep('<div class="sub">초등 6학년</div>', '<div class="sub">초등 1학년</div>')
rep('<div class="lv">Lv.12</div>', '<div class="lv">Lv.6</div>')
rep('<span class="track"><i style="width:85%"></i></span>', '<span class="track"><i style="width:69%"></i></span>')
rep('<span class="num">3,420 / 4,000 <b>(85%)</b></span>', '<span class="num">1,240 / 1,800 <b>(69%)</b></span>')
rep('<b>2,430</b>', '<b>1,180</b>')
rep('<b>30</b>', '<b>12</b>')

# 오늘의 일정
rep('''          <div class="srow done"><span class="dot"></span><span class="t">09:30</span><span class="n">한자 탐험 5자</span><span class="badge">완료</span></div>
          <div class="srow"><span class="dot"></span><span class="t">11:00</span><span class="n">영어 단어 10개</span><span class="badge sky">30P</span></div>
          <div class="srow now"><span class="dot"></span><span class="t">14:00</span><span class="n">책 20분 읽기</span><span class="badge gold">지금</span></div>
          <div class="srow"><span class="dot"></span><span class="t">16:00</span><span class="n">줄넘기 100개</span><span class="badge sky">15P</span></div>
          <div class="srow"><span class="dot"></span><span class="t">19:00</span><span class="n">일기 쓰기</span><span class="badge sky">20P</span></div>''',
    '''          <div class="srow done"><span class="dot"></span><span class="t">10:00</span><span class="n">받아쓰기 연습</span><span class="badge">완료</span></div>
          <div class="srow"><span class="dot"></span><span class="t">11:30</span><span class="n">파닉스 10분</span><span class="badge sky">15P</span></div>
          <div class="srow now"><span class="dot"></span><span class="t">14:00</span><span class="n">책 15분 읽기</span><span class="badge gold">지금</span></div>
          <div class="srow"><span class="dot"></span><span class="t">16:00</span><span class="n">미술 놀이 20분</span><span class="badge sky">15P</span></div>
          <div class="srow"><span class="dot"></span><span class="t">19:30</span><span class="n">장난감 정리하기</span><span class="badge sky">15P</span></div>''')

# 미션
rep('<span class="lbl">전체 진행률 <b>3 / 7</b></span>', '<span class="lbl">전체 진행률 <b>2 / 8</b></span>')
rep('<div class="pbar"><i style="width:43%"></i></div>', '<div class="pbar"><i style="width:25%"></i></div>')
rep('<span class="pct">43%</span>', '<span class="pct">25%</span>')

mission_old = s[s.index('          <div class="mlist">'):s.index('          <div class="mbar">')]
mission_new = '''          <div class="mlist">
            <div class="mrow done">
              <span class="chk"></span>
              <span class="mt">영단어 3개 외우기</span>
              <span class="pill p">+20P</span><span class="pill x">+10XP</span>
            </div>
            <div class="mrow done">
              <span class="chk"></span>
              <span class="mt">한자 3자 익히기</span>
              <span class="pill p">+15P</span><span class="pill x">+10XP</span>
            </div>
            <div class="mrow">
              <span class="chk"></span>
              <span class="mt">받아쓰기 1장 쓰기</span>
              <span class="pill p">+20P</span><span class="pill x">+10XP</span>
              <button class="mini">완료</button>
            </div>
            <div class="mrow">
              <span class="chk"></span>
              <span class="mt">파닉스 10분 듣기</span>
              <span class="pill p">+15P</span><span class="pill x">+10XP</span>
              <button class="mini">완료</button>
            </div>
            <div class="mrow">
              <span class="chk"></span>
              <span class="mt">수학 1학년 학습지</span>
              <span class="pill p">+20P</span><span class="pill x">+10XP</span>
              <button class="mini">완료</button>
            </div>
            <div class="mrow">
              <span class="chk"></span>
              <span class="mt">책 15분 읽기</span>
              <span class="pill p">+20P</span><span class="pill x">+10XP</span>
              <button class="mini">완료</button>
            </div>
            <div class="mrow">
              <span class="chk"></span>
              <span class="mt">미술 놀이 20분</span>
              <span class="pill p">+15P</span><span class="pill x">+10XP</span>
              <button class="mini">완료</button>
            </div>
            <div class="mrow">
              <span class="chk"></span>
              <span class="mt">장난감 정리하기</span>
              <span class="pill p">+15P</span><span class="pill x">+10XP</span>
              <button class="mini">완료</button>
            </div>
          </div>
'''
s = s.replace(mission_old, mission_new, 1)

# 학습 현황
rep('''            <div class="lt"><span class="nm">한자 탐험</span><span class="bar"><i style="width:60%"></i></span></div>
            <b>3 / 5</b>''',
    '''            <div class="lt"><span class="nm">받아쓰기</span><span class="bar"><i style="width:40%"></i></span></div>
            <b>2 / 5</b>''')
rep('''            <div class="lt"><span class="nm">영어 탐험</span><span class="bar"><i style="width:40%"></i></span></div>
            <b>4 / 10</b>''',
    '''            <div class="lt"><span class="nm">파닉스</span><span class="bar"><i style="width:60%"></i></span></div>
            <b>3 / 5</b>''')
rep('''            <div class="lt"><span class="nm">수학 학습지</span><span class="bar"><i style="width:40%"></i></span></div>
            <b>2 / 5</b>''',
    '''            <div class="lt"><span class="nm">수학 1학년</span><span class="bar"><i style="width:40%"></i></span></div>
            <b>2 / 5</b>''')
rep('''            <div class="lt"><span class="nm">책 읽기</span><span class="bar"><i style="width:75%"></i></span></div>
            <b>45분</b>''',
    '''            <div class="lt"><span class="nm">책 읽기</span><span class="bar"><i style="width:53%"></i></span></div>
            <b>8분</b>''')
rep('<div class="lfoot">이번 주 학습 4과목 · 1시간 10분</div>',
    '<div class="lfoot">이번 주 학습 4과목 · 55분</div>')

open(os.path.join(BASE, 'daon.html'), 'w', encoding='utf-8').write(s)
print('daon.html written', len(s))
