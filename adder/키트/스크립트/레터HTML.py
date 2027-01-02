# -*- coding: utf-8 -*-
"""레터(마크다운)를 읽는 사람에게 보낼 HTML 한 장으로 만든다 (W7b).

    python 스크립트/레터HTML.py 레터.md -o 레터.html [--제목 …] [--견본]

계산하지 않는다 — `레터.py` 가 낸 마크다운의 꼴만 바꾼다. 숫자를 다시 만들지 않으므로 평가 모델 · 레터 · HTML 이 갈릴 자리가 없다.
꼴을 정할 때 지킨 것
  · 본문은 읽는 글, 부록(`# 부록` 아래)은 검증용 자료다. 부록은 조금 더 조여 성격을 눈으로 가르고, 부록마다 접는다(요약줄에 표 · 행 수)
  · 숫자 열은 `tabular-nums` 로 자리를 맞추고 오른쪽에 붙인다. 넘치는 표는 데스크톱에서 본문 폭 밖으로 넓히고(필요할 때만),
    휴대폰에서 글이 많은 좁은 표는 줄마다 카드로 쌓는다. 넘친다는 것은 가장자리 그림자로 알린다
  · 행마다 같은 돈 단위(조 원 · 억 원 · 만 원 · 원)는 셀에서 떼어 첫 칸에 한 번 적는다(마크다운은 그대로 — 게이트가 셀 글을 장부와 맞댄다)
  · 밝은 화면 · 어두운 화면 둘 다에서 선다(그림은 정적). 인쇄(A4)에서는 스크롤을 풀고 머리행을
    쪽마다 되풀이하며, 쪽 아래에 「회사 · 평가기준일 · 쪽 / 쪽수」 를 찍는다
  · 견본은 머리에 띠를 두르고 쪽마다 「견본」을 찍는다
  · R1b — 그림 표지(`<!-- 그림:길 · 자 · 신호 · 폭포 · 띠 … -->`) 뒤의 굵은 제목과 표를 `레터그림` 으로 그린다(표는 「그림의 숫자」로 접힌다 —
    띠는 첫 화면의 요약 숫자라 접지 않는다).
    절 머리에 바로가기 이름(「N. …」 → #sN · 「3분 레터」 → #삼분 · 「본편」 · 「부록」)을 달고, 링크만 든 목록은 목차로 꾸민다.
    본문의 「N막」 · 「N절」 · 「부록 X」 · 「3분 레터」 는 그 자리가 문서에 있을 때만 링크로 잇는다. 날짜는 줄 끝에서 쪼개지 않는다.
외부에서 읽는 것은 없다. 글꼴은 레터 옆 「레터글꼴/」 의 키트 글꼴이다(없으면 시스템 글꼴로 선다).
"""
from __future__ import annotations

import argparse
import csv
import datetime
import hashlib
import io
import json
import os
import re
import sys

여기 = os.path.dirname(os.path.abspath(__file__))
if 여기 not in sys.path:
    sys.path.insert(0, 여기)
import 레터그림  # noqa: E402
import 용어  # noqa: E402

# CSS 안에 `%` 가 많아 `%` 포맷을 쓰지 않는다 — 자리표시자를 바꿔 넣는다.
머리 = """<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{{제목}}</title>
<style>
/* 글꼴은 키트에 실은 Noto Sans KR 정적판 두 벌(400 · 700, SIL OFL 1.1)을 레터 옆 「레터글꼴/」 에서 읽는다(1.3.1 L1 카드 4 · 외부 요청 없음).
   폴더가 없으면 시스템 글꼴로 선다. 레터글꼴/ 은 `레터게이트.py` 가 편다 */
@font-face{font-family:"ADDER Noto Sans KR";src:url("레터글꼴/NotoSansKR-Regular.ttf") format("truetype");font-weight:100 500;font-style:normal}
@font-face{font-family:"ADDER Noto Sans KR";src:url("레터글꼴/NotoSansKR-Bold.ttf") format("truetype");font-weight:600 900;font-style:normal}
/* 레터 v27 7단계. 화면 시안 3C: 옅은 회색 바탕 위의 흰 종이 · 키트 글꼴(숫자만 든 표 칸은 고정폭) · 청색 강조.
   색 하나에 뜻 하나 — 청색: 가정 값 · 지금 보는 자리 · 보라 · 청록: 그림의 계열 · 빨강: 범위 밖 · 회색: 실적 · 회사가 공시한 값 */
:root{
  --canvas:#F4F4F4; --paper:#FFFFFF; --paper-2:#F4F4F4; --ink:#161616; --ink-2:#393939;
  --muted:#6F6F6F; --rule:#E0E0E0; --rule-2:#A8A8A8;
  --accent:#0F62FE; --accent-soft:#EDF5FF; --flag:#DA1E28; --flag-soft:#FFF1F1;
  --band:#E0E0E0; --on-band:#161616; --est:#F4F4F4; --assume:#0043CE;
  --s1:#6929C4; --s1-soft:#E8DAFF; --s2:#009D9A; --ctx:#8D8D8D;
  --shadow:rgba(22,22,22,.18);
  --measure:46rem; --sheet:58.75rem;
  --sans:"ADDER Noto Sans KR","Noto Sans KR","Malgun Gothic","Apple SD Gothic Neo",system-ui,sans-serif;
  --mono:ui-monospace,"SFMono-Regular",Consolas,"ADDER Noto Sans KR",monospace;
}
@media (prefers-color-scheme: dark){
  :root:not([data-theme="light"]){
    --canvas:#161616; --paper:#262626; --paper-2:#2E2E2E; --ink:#F4F4F4; --ink-2:#C6C6C6;
    --muted:#A8A8A8; --rule:#393939; --rule-2:#6F6F6F;
    --accent:#78A9FF; --accent-soft:#1C2A44; --flag:#FF8389; --flag-soft:#3A1F21;
    --band:#393939; --on-band:#F4F4F4; --est:#2E2E2E; --assume:#A6C8FF;
    --s1:#A56EFF; --s1-soft:#491D8B; --s2:#009D9A; --ctx:#8D8D8D;
    --shadow:rgba(244,244,244,.18);
  }
}
:root[data-theme="dark"]{
  --canvas:#161616; --paper:#262626; --paper-2:#2E2E2E; --ink:#F4F4F4; --ink-2:#C6C6C6;
  --muted:#A8A8A8; --rule:#393939; --rule-2:#6F6F6F;
  --accent:#78A9FF; --accent-soft:#1C2A44; --flag:#FF8389; --flag-soft:#3A1F21;
  --band:#393939; --on-band:#F4F4F4; --est:#2E2E2E; --assume:#A6C8FF;
  --s1:#A56EFF; --s1-soft:#491D8B; --s2:#009D9A; --ctx:#8D8D8D;
  --shadow:rgba(244,244,244,.18);
}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{
  margin:0; background:var(--canvas); color:var(--ink);
  font-family:var(--sans); font-size:15px; line-height:1.72; word-break:keep-all; overflow-wrap:break-word;
  font-variant-numeric:tabular-nums;
}
.wrap{max-width:var(--sheet); margin:28px auto; padding:40px 48px 48px; background:var(--paper)}
main{display:block}
h1,h2,h3{font-family:var(--sans); text-wrap:balance; margin:0}
h1{font-size:42px; line-height:1.2; font-weight:300; letter-spacing:0}
h2{font-size:26px; line-height:1.35; font-weight:400; margin:44px 0 6px; padding-top:14px; border-top:1px solid var(--ink)}
h3{font-size:17px; line-height:1.5; font-weight:600; margin:30px 0 4px; color:var(--ink)}
p,ul,ol,blockquote{max-width:var(--measure)}
p{margin:10px 0}
ul{margin:10px 0; padding-left:1.2rem}
li{margin:.3rem 0}
strong{font-weight:600}
em{font-style:normal; color:var(--muted); font-size:.93em}
code{font-family:var(--mono); font-size:.9em}
hr{border:0; border-top:1px solid var(--rule); margin:2.4rem 0}
.nb{white-space:nowrap}
blockquote{margin:14px 0; padding:2px 0 2px 16px; border-left:2px solid var(--rule-2); color:var(--ink-2)}
blockquote p{margin:.3rem 0}
blockquote.flag{border-left-color:var(--flag)}
div.sample{margin:0 0 2rem; padding:.6rem 0; border-top:1px solid var(--flag); border-bottom:1px solid var(--flag); color:var(--flag);
  font-size:.86rem; letter-spacing:.02em}
.scroll{overflow-x:auto; margin:16px 0; position:relative}
.scroll.more-right{background:radial-gradient(farthest-side at 100% 50%, var(--shadow), transparent) right / .8rem 100% no-repeat}
table{border-collapse:collapse; width:100%; font-size:12.5px; line-height:1.45; font-variant-numeric:tabular-nums}
th,td{padding:5px 8px; border-bottom:1px solid var(--rule); text-align:left; white-space:nowrap; vertical-align:top}
td.text,th.text{white-space:normal; min-width:14rem}
thead th{background:var(--band); color:var(--on-band); font-weight:600; font-size:12px; border-bottom:0}
td.num,th.num{text-align:right}
td.mono{font-family:var(--mono); font-size:.94em}
td.unit{color:var(--muted); font-size:.92em}
tbody tr:last-child td{border-bottom:1px solid var(--rule-2)}
td.k{color:var(--muted); font-size:11.5px}
tr.as td.k{color:var(--assume); font-weight:600}
tr.as td.e{color:var(--assume)}
tr.tot td{font-weight:600; border-top:1px solid var(--rule-2); border-bottom:1px solid var(--rule-2)}
td.e,tr.er td:not(:first-child){background:var(--est)}
td.b,th.b{border-left:1px solid var(--rule-2)}
.vd{font-weight:600; white-space:nowrap}
.vd.out{color:var(--flag)} .vd.taken,.vd.na{color:var(--muted)}
table.many{font-size:11.5px}
table.stick tr > :first-child{position:sticky; left:0; z-index:1; background:var(--paper)}
table.stick thead tr > :first-child{background:var(--band)}
.scroll.scrolled table.stick tr > :first-child{box-shadow:6px 0 6px -5px var(--shadow)}
@media (min-width:900px){
  .scroll.wide th:not(.num), .scroll.wide td:not(.num){white-space:normal}
  .scroll.wide td.text, .scroll.wide th.text{min-width:8rem}
  .scroll.wide td.nw, .scroll.wide th.nw{white-space:nowrap}
}
.lede{color:var(--muted); font-size:13px; margin-top:6px}
.part{margin:56px 0 0; padding:14px 0 0; border-top:1px solid var(--ink)}
.part h1{font-size:26px; font-weight:400}
#appendix{--measure:48rem}
#appendix h2{font-size:20px}
#appendix h3{font-size:15px}
#appendix p{font-size:14px; margin:8px 0}
#appendix table{font-size:11.5px}
details.app{margin:18px 0 0; border-top:1px solid var(--rule)}
details.app > summary{cursor:pointer; list-style:none; padding:.9rem 0 .5rem; display:flex; flex-wrap:wrap; align-items:baseline; gap:.2rem .9rem}
details.app > summary::-webkit-details-marker{display:none}
details.app > summary::before{content:"+"; font:500 1rem/1 var(--mono); color:var(--muted); width:1rem}
details.app[open] > summary::before{content:"−"}
details.app > summary h2{margin:0; padding:0; border:0; display:inline}
details.app > summary .app-meta{font-size:12px; color:var(--muted)}
a{color:var(--accent)}
:focus-visible{outline:2px solid var(--accent); outline-offset:2px}
.skip{position:absolute; left:.5rem; top:-3rem; z-index:20; background:var(--paper); color:var(--accent); padding:.4rem .8rem;
  border:1px solid var(--accent); font-size:.9rem}
.skip:focus{top:.5rem}
ul.toc{list-style:none; padding:0; margin:1rem 0 2rem; columns:2 15rem; column-gap:2rem; font-size:14px; max-width:none}
ul.toc li{margin:.15rem 0; break-inside:avoid}
ul.toc a{text-decoration:none}
h2[id],h1[id],div[id],details[id]{scroll-margin-top:1rem}
#삼분 + p{color:var(--muted)}
.progress{position:fixed; left:0; top:0; height:2px; width:100%; z-index:15; pointer-events:none}
.progress span{display:block; height:100%; width:100%; background:var(--accent); transform-origin:0 50%; transform:scaleX(0)}
.to-top{position:fixed; right:1rem; bottom:1rem; z-index:15; font-size:12px; text-decoration:none; color:var(--ink-2); background:var(--paper);
  border:1px solid var(--rule-2); padding:.35rem .7rem; opacity:0; pointer-events:none; transition:opacity .2s}
.to-top.on{opacity:1; pointer-events:auto}
nav.side-toc{display:none}
@media (min-width:1440px){
  nav.side-toc{display:block; position:fixed; top:3.5rem; left:1rem; width:calc(50vw - var(--sheet) / 2 - 2rem);
    max-height:calc(100vh - 5rem); overflow:auto; font-size:12px; line-height:1.45; z-index:5}
  nav.side-toc ol{list-style:none; margin:0; padding:0}
  nav.side-toc li{margin:0}
  nav.side-toc a{display:block; padding:.18rem .5rem; color:var(--muted); text-decoration:none; border-left:2px solid transparent}
  nav.side-toc li.toc-part > a{color:var(--ink-2); font-weight:600; margin-top:.6rem}
  nav.side-toc a:hover{color:var(--ink)}
  nav.side-toc a[aria-current="true"]{color:var(--ink); border-left-color:var(--accent); font-weight:600}
}
@media (max-width:940px){
  body{background:var(--paper)} .wrap{margin:0; padding:24px 16px 40px}
  h1{font-size:32px}
}
@media (max-width:640px){
  body{font-size:15px} h2{font-size:22px}
  table.stick tr > :first-child{white-space:normal; min-width:6rem; max-width:9rem}
  table.cards, table.cards tbody, table.cards tr{display:block; width:100%}
  table.cards thead{position:absolute; width:1px; height:1px; overflow:hidden; clip-path:inset(50%); white-space:nowrap}
  table.cards tr{padding:.55rem .25rem; border-bottom:1px solid var(--rule)}
  table.cards tbody tr:last-child{border-bottom:0}
  table.cards td{display:grid; grid-template-columns:minmax(5rem,32%) 1fr; gap:.7rem; border:0; padding:.12rem .45rem;
    white-space:normal; min-width:0; text-align:left}
  table.cards td::before{content:attr(data-label); color:var(--muted); font-size:.74rem; padding-top:.1rem}
  table.cards td:first-child{display:block; font-weight:600; color:var(--ink); padding-bottom:.25rem}
  table.cards td:first-child::before{content:none}
  table.cards td.empty{display:none}
}
@media print{
  :root, :root:not([data-theme="light"]), :root[data-theme="dark"]{
    --canvas:#FFFFFF; --paper:#FFFFFF; --paper-2:#F4F4F4; --ink:#161616; --ink-2:#393939; --muted:#6F6F6F; --rule:#E0E0E0; --rule-2:#A8A8A8;
    --accent:#0F62FE; --accent-soft:#EDF5FF; --flag:#DA1E28; --flag-soft:#FFF1F1;
    --band:#E0E0E0; --on-band:#161616; --est:#F4F4F4; --assume:#0043CE;
    --s1:#6929C4; --s1-soft:#E8DAFF; --s2:#009D9A; --ctx:#8D8D8D;
    --vz-ctx:#8D8D8D; --vz-grid:#E8E8E8; --vz-c2:#1192E8; --vz-c4:#9F1853; --vz-c5:#6F6F6F; --vz-c6:#B28600; --viz-warn:#B7791F}
  @page{size:A4; margin:14mm 15mm 16mm}
  body{background:#fff; color:#000; font-size:9.5pt}
  .wrap{max-width:none; margin:0; padding:0}
  .skip, .progress, .to-top, nav.side-toc{display:none !important}
  h2,h3{break-after:avoid}
  .scroll{overflow:visible; background:none !important}
  th,td{white-space:normal; word-break:keep-all; overflow-wrap:break-word}
  td.num,th.num,td.nw,th.nw{white-space:nowrap}
  td.text,th.text{min-width:0}
  table{max-width:100%; font-size:8pt}
  td.num,th.num{white-space:normal; word-break:keep-all}      /* 가정 표의 「2026년 하반기 0.0% · 2027년 51.4%」 따위가 쪽 밖으로 잘리지 않게(숫자 하나는 그대로 한 줄) */
  table.many{font-size:7.5pt} table.many th, table.many td{padding:.2rem .3rem}
  table.stick tr > :first-child{position:static; box-shadow:none !important}
  table, .viz-fig{break-inside:avoid} tr{break-inside:avoid} thead{display:table-header-group}
  thead th, td.e, tr.er td, tr.tot td{-webkit-print-color-adjust:exact; print-color-adjust:exact}
  .part{break-before:page}
  ul.toc{columns:2}
  a{color:inherit; text-decoration:none}
  details.app{border-top:0}
  details.app > summary::before, details.app > summary .app-meta{display:none}
  details.app::details-content{content-visibility:visible; display:block}
  .viz-fig details{display:none} .viz-fig .print-only{display:block}
  .print-only .scroll{margin:.2rem 0}
  .print-only table{table-layout:fixed; width:100%; font-size:7pt; line-height:1.15}
  .print-only thead th{font-size:6.5pt}
  .print-only th,.print-only td{padding:.05rem .2rem; white-space:normal; overflow-wrap:anywhere; word-break:normal}
  .print-only td.num,.print-only th.num{white-space:normal}
  .print-only th:first-child,.print-only td:first-child{width:30%}
  .viz-fig.has-print{display:grid; grid-template-columns:minmax(0,54%) minmax(0,1fr); column-gap:4mm; align-items:start}
  .viz-fig.has-print > figcaption{grid-column:1 / -1}
  .viz-fig.has-print > svg.viz{grid-column:1; max-height:62mm}
  .viz-fig.has-print > .print-only{grid-column:2; grid-row:2 / span 2}
  .sig-key-col{white-space:nowrap}
  p,ul,ol,blockquote{max-width:none}
}
/* 추정 단계 표시 — 블록 차례 한 줄 · 지금 블록만 청색 윗선과 굵은 글자(시안 3C) */
ol.steps{display:flex; flex-wrap:wrap; gap:0 4px; list-style:none; padding:0; margin:4px 0 14px; font-size:11.5px; line-height:1.3; max-width:none}
ol.steps li{flex:1 1 0; min-width:4.6rem; margin:0; padding:6px 6px 2px; border-top:2px solid var(--rule); color:var(--muted); white-space:nowrap}
ol.steps li.cur{border-top-color:var(--accent); color:var(--ink); font-weight:600}
ol.steps a{color:inherit; text-decoration:none}
@media (max-width:640px){ ol.steps li{flex:0 0 calc(25% - 3px); min-width:0} }
@media print{ ol.steps{break-after:avoid} ol.steps li.cur{-webkit-print-color-adjust:exact; print-color-adjust:exact} }
/* 「가정과 결과」 표의 실적 범위 칸 — 회색 띠(실적 범위) · 점(마지막 예측 해 · 범위 밖이면 빨강) · 판정 낱말 */
.rstrip{display:inline-flex; align-items:center; gap:6px; white-space:nowrap}
.rstrip svg.rs{flex:none} .rs .rs-ax{stroke:var(--rule-2); stroke-width:1} .rs .rs-band{fill:var(--ctx); opacity:.35}
.rs .rs-dot{fill:var(--s1); stroke:var(--paper); stroke-width:1.2} .rs .rs-dot.out{fill:var(--flag)}
.rstrip .rs-txt{font-family:var(--mono); font-size:.92em; color:var(--muted)}
.rstrip .vd.in{color:var(--muted); font-weight:400}
.rnd .rs-txt{font-family:var(--mono); font-size:.92em; color:var(--muted)} .rnd .rnd-why{color:var(--muted); font-size:.92em}
@media print{ .rs .rs-band, .rs .rs-dot{-webkit-print-color-adjust:exact; print-color-adjust:exact} }
/* 그림 · 표 제목 — 위에 진한 괘선 한 줄(시안 3C) */
.wrap .viz-fig > figcaption{border-top:1px solid var(--ink); padding-top:6px; font-size:13.5px; line-height:1.5; color:var(--ink-2)}
.wrap .viz-fig > figcaption strong{font-weight:600; color:var(--ink)}
@media (max-width:940px){ .scroll.wide td:first-child, .scroll.wide th:first-child{min-width:7.5rem} }
@media (min-width:900px){ .scroll.wide td:first-child, .scroll.wide th:first-child{min-width:10rem} }
.print-only{display:none}
</style>
</head>
"""


def 이스케이프(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def 인라인(s):
    """굵게 · 기울임 · 코드 · 링크(문서 안 「#…」 과 같은 폴더의 「….html」 만 — R1b)를 옮긴다."""
    s = 이스케이프(s)
    s = re.sub(r"\[([^\]]+)\]\((#[^)\s]+|[^)\s/:#]+\.html(?:#[^)\s]+)?)\)", r'<a href="\2">\1</a>', s)     # 통독 v3 — 「….html#막」 도
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<![\*\w])\*([^*\n]+)\*(?!\*)", r"<em>\1</em>", s)
    return s.replace("**", "")


def 숫자칸(t):
    t = re.sub(r"<[^>]+>", "", t).replace("*", "").strip()
    if not t or t in ("—", "-"):
        return True
    m = re.match(r"^[\(\-−+±]?[\d,.]+", t)
    if not m:
        return False
    # 통독 v4 — 숫자로 시작해도 뒤가 문장이면(「2030년이 오기 전에 …」) 숫자 칸이 아니다. 단위 · 기호를 걷고 두 글자 넘게 남으면 글
    남 = re.sub(r"[\d,.\s%~·()\-−+±×/=:]|조|억|만|천|원|배|주|년|월|개|일|건|달러|bp|pt|x", "", t[m.end():])
    return len(남) <= 2


def _맨글(c):
    """셀의 마크다운을 걷어 낸 글(카드의 칸 이름 · 길이 재기)."""
    return re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", re.sub(r"[*`]", "", "%s" % c)).strip()


돈단위 = ("조 원", "억 원", "만 원", "원")                  # 긴 것부터 — 「조 원」 을 「원」 으로 읽지 않는다


def _셀단위(c):
    """숫자 셀이 끝나는 돈 단위(없으면 None). 「134만 원」 → 「만 원」 · 「**70만 원**」 → 「만 원」 · 「−9.7만 원」 → 「만 원」."""
    t = _맨글(c)
    if not t or t in ("—", "-") or not 숫자칸(t) or "%" in t:
        return None
    for 단 in 돈단위:
        if t.endswith(단) and re.match(r"^[\(\-−+±]?[\d,.]+\s*$", t[:-len(단)]):
            return 단
    return None


def 단위올리기(행들):
    """행마다 — 첫 칸 밖의 숫자 셀이 모두 같은 돈 단위로 끝나면(빈 칸 · 「—」 은 건너뜀, 다른 글이 하나라도 있으면 그 행은 그대로)
    단위를 셀에서 떼어 첫 칸 끝에 「 (조 원)」 으로 한 번 적는다(통독 v4 중-7). 마크다운은 그대로 둔다 — HTML 표에서만."""
    낸 = []
    for r in 행들:
        단들 = set()
        된다 = len(r) > 1
        for c in r[1:]:
            t = _맨글(c)
            if not t or t in ("—", "-"):
                continue
            단 = _셀단위(c)
            if 단 is None:
                된다 = False
                break
            단들.add(단)
        if not 된다 or len(단들) != 1:
            낸.append(r)
            continue
        단 = 단들.pop()
        새 = [r[0] if _맨글(r[0]).replace(" ", " ").endswith("(%s)" % 단) else "%s (%s)" % (r[0], 단.replace(" ", " "))]     # 단위 안은 줄을 바꾸지 않는다
        for c in r[1:]:
            새.append(re.sub(r"\s*%s(\**)\s*$" % re.escape(단), r"\1", c) if _셀단위(c) else c)
        낸.append(새)
    return 낸


_구분꼴 = {"가정": "as", "결과": "", "합계": "tot", "밑": "", "규칙": "", "공시": ""}     # 「가정과 결과」 표의 구분 칸 → 줄의 꼴(가정 값은 파란 글자 · 합계는 굵게)
_판정꼴 = {"범위 안": "in", "범위 밖": "out", "가정에 쓴 값": "taken", "확인하지 못함": "na"}
_판정짧은꼴 = {"안": "in", "밖": "out"}                                       # 머리가 「판정」 인 칸에서만
_고정폭꼴 = re.compile(r"^[−\-+±]?(?:[\d,]*\.)?\d+(?:%p|%|배|x|bp)?$")       # 숫자만 든 칸(단위가 붙는 돈 · 낱말은 고정폭을 쓰지 않는다)


def _열지위(머):
    """표 머리 → 「a」(실적 열) · 「e」(추정 · 예측 · 영구 열) · None. 기간을 가리키는 머리만 가른다(「추정 방법」 따위 글 열은 None)."""
    t = _맨글(머)
    if not re.search(r"\d{4}|\d{2}[AFE]|예측기간|영구기간|^영구|년~|~$", t):
        return None
    if re.search(r"추정|예측|영구|\d[FE]|[FE]$|~$", t):
        return "e"
    if re.search(r"실적|\d{2,4}\s?A|A$", t):
        return "a"
    return None


def _표꼴(머리줄, 행들):
    """레터 v27 7단계(시안 3C) — 표의 뜻을 꼴로: 구분 칸(가정 · 결과 · 합계)의 열 · 열마다 지위(실적 · 추정) · 실적과 추정의 경계 열 ·
    판정 열 · 줄 머리가 기간인 표 → dict. 마크다운은 그대로다(게이트는 마크다운을 본다)."""
    n = len(머리줄)
    구분 = next((i for i, c in enumerate(머리줄) if _맨글(c) == "구분"
               and all(_맨글(r[i]) in _구분꼴 or not _맨글(r[i]) for r in 행들 if i < len(r))
               and any(_맨글(r[i]) == "가정" for r in 행들 if i < len(r))), None)
    지위 = [None] + [_열지위(c) for c in 머리줄[1:]]
    e들 = [i for i in range(n) if 지위[i] == "e"]
    경계 = next((i for i in e들 if any(지위[j] == "a" for j in range(i))), None) if e들 else None
    판정 = {i for i, c in enumerate(머리줄) if _맨글(c) in ("판정", "대조 판정")}
    범위 = {i for i, c in enumerate(머리줄) if _맨글(c) == "실적 범위"}
    줄머리기간 = bool(n and re.search(r"회계연도|연도|기간", _맨글(머리줄[0])))
    return {"구분": 구분, "지위": 지위, "경계": 경계, "판정": 판정, "범위": 범위, "줄머리기간": 줄머리기간}


_범위칸꼴 = re.compile(r"^\s*([−\-+]?[\d,]*\.?\d+)\s*(%p|%|배)?\s*~\s*([−\-+]?[\d,]*\.?\d+)\s*(%p|%|배)?\s*·\s*끝\s*([−\-+]?[\d,]*\.?\d+)\s*(%p|%|배)?\s*·\s*범위\s*(안|밖)\s*$")


_정의다름칸꼴 = re.compile(r"^\s*([−\-+]?[\d,]*\.?\d+\s*(?:%p|%|배)?)\s*~\s*([−\-+]?[\d,]*\.?\d+\s*(?:%p|%|배)?)\s*·\s*정의 다름\s*(?:—\s*(.*?))?\s*$")


def _수(s):
    return float(s.replace(",", "").replace("−", "-"))


def _정의다름칸(글):
    """1.1.19 — 실적 범위 칸의 판정이 「정의 다름」(`레터추정표._범위칸` — 「최저 ~ 최고 · 정의 다름 — 까닭」)이면 띠를 그리지 않는다:
    실적 범위 글 · 판정 낱말 「정의 다름」 · 까닭 글(줄을 바꿀 수 있게 nowrap 을 걸지 않는다). 읽지 못하면 None(글 그대로)."""
    m = _정의다름칸꼴.match(_맨글(글))
    if not m:
        return None
    lo, hi = m.group(1).replace(" ", ""), m.group(2).replace(" ", "")
    범 = lo if lo == hi else "%s~%s" % (lo, hi)
    까 = (m.group(3) or "").strip()
    return ('<span class="rnd"><span class="rs-txt">%s</span> <span class="vd na">정의 다름</span>%s</span>'
            % (이스케이프(범), (' <span class="rnd-why">— %s</span>' % 이스케이프(까)) if 까 else ""))


def _범위띠칸(글):
    """레터 v27 — 「가정과 결과」 표의 「실적 범위」 칸(「최저 ~ 최고 · 끝 값 · 범위 안/밖」)을 띠 그래프로: 실적 범위는 회색 띠,
    마지막 예측 해의 값은 점(범위 밖이면 빨강), 그 옆에 범위 글과 판정 낱말. 읽지 못하면 None(글 그대로)."""
    m = _범위칸꼴.match(_맨글(글))
    if not m:
        return None
    lo, hi, v = _수(m.group(1)), _수(m.group(3)), _수(m.group(5))
    단 = m.group(2) or m.group(4) or m.group(6) or ""
    a, z = min(lo, hi, v), max(lo, hi, v)
    if z - a < 1e-12:
        a, z = a - 1, z + 1
    여 = (z - a) * 0.08
    a, z = a - 여, z + 여
    W, H = 84.0, 12.0
    x = lambda q: 2 + (q - a) / (z - a) * (W - 4)
    밖 = m.group(7) == "밖"
    svg = ('<svg class="rs" width="%d" height="%d" viewBox="0 0 %d %d" aria-hidden="true"><line class="rs-ax" x1="2" x2="%.1f" y1="6" y2="6"/>'
           '<rect class="rs-band" x="%.1f" y="2" width="%.1f" height="8"/><circle class="rs-dot%s" cx="%.1f" cy="6" r="3.6"/></svg>') % (
        W, H, W, H, W - 2, x(min(lo, hi)), max(1.5, abs(x(hi) - x(lo))), " out" if 밖 else "", x(v))
    범 = ("%s%s" % (m.group(1), 단)) if abs(hi - lo) < 1e-12 else "%s~%s%s" % (m.group(1), m.group(3), 단)     # 실적이 한 해면 값 하나
    return ('<span class="rstrip" title="%s">%s<span class="rs-txt">%s · 끝 %s%s</span> <span class="vd %s">범위 %s</span></span>'
            % (이스케이프(_맨글(글)), svg, 이스케이프(범), 이스케이프(m.group(5)), 이스케이프(단), "out" if 밖 else "in", m.group(7)))


def _판정칸(글, 판정열):
    """판정 낱말 넷(범위 안 · 범위 밖 · 가정에 쓴 값 · 확인하지 못함 — 머리가 판정인 칸은 안 · 밖도)을 표시로 감싼다. 뜻은 낱말이 싣고 색은 덧붙인다."""
    t = _맨글(글)
    꼴 = _판정꼴.get(t) or (_판정짧은꼴.get(t) if 판정열 else None)
    return ('<span class="vd %s">%s</span>' % (꼴, 인라인(글))) if 꼴 else None


def _표HTML(머리줄, 정렬줄, 행들, 단위=True, 전치=False):
    오른쪽 = set(i for i, c in enumerate(정렬줄) if c.endswith(":"))
    글칸 = set()
    for i in range(len(머리줄)):
        칸들 = [_맨글(r[i]) for r in 행들 if i < len(r)]
        if i and 칸들 and all(숫자칸(c) for c in 칸들):
            오른쪽.add(i)
        if i not in 오른쪽 and 칸들 and (max(len(c) for c in 칸들) >= 22 or any(c.count(" ") >= 4 for c in 칸들)):
            글칸.add(i)                                   # 통독 v4 상-2 — 문장이 드는 열은 줄을 바꾼다
    짧은칸 = set(i for i in range(len(머리줄)) if i not in 글칸 and i not in 오른쪽
              and all(len(_맨글(r[i])) <= 6 for r in 행들 if i < len(r)))      # 「값 ↑↓」 같은 짧은 칸은 쪼개지 않는다
    if 단위:
        행들 = 단위올리기(행들)
    n = len(머리줄)
    갈 = []
    카드 = (n <= 6 and bool(글칸) or len(글칸) * 2 >= n) and not 전치       # 글이 많은 표 — 휴대폰에서 줄마다 카드
    if 카드:
        갈.append("cards")                                # 휴대폰에서 줄마다 카드
    if n >= 3 and 0 not in 글칸 and not 카드:
        갈.append("stick")                                # 첫 열 고정(넘칠 때)
    if n >= 9:
        갈.append("many")

    표꼴 = _표꼴(머리줄, 행들)

    def 꼴들(i, 머리=False):
        c = ["num"] if i in 오른쪽 else (["text"] if i in 글칸 else (["nw"] if i in 짧은칸 else []))
        if i < len(표꼴["지위"]) and 표꼴["지위"][i] == "e" and not 머리:
            c.append("e")                                 # 시안 3C — 추정 열은 옅은 바탕
        if i == 표꼴["경계"]:
            c.append("b")                                 # 실적과 추정 사이 세로줄
        if i == 표꼴["구분"] and not 머리:
            c.append("k")
        return c

    def 꼴(c):
        return (' class="%s"' % " ".join(c)) if c else ""
    낸다 = ['<div class="scroll"><table%s>' % ((' class="%s"' % " ".join(갈)) if 갈 else ""), "<thead><tr>"]
    for i, c in enumerate(머리줄):
        낸다.append("<th%s>%s</th>" % (꼴(꼴들(i, 머리=True)), 인라인(c)))
    낸다.append("</tr></thead><tbody>")
    for r in 행들:
        칸 = []
        줄꼴 = []
        if 표꼴["구분"] is not None and 표꼴["구분"] < len(r):
            g = _구분꼴.get(_맨글(r[표꼴["구분"]]), "")
            if g:
                줄꼴.append(g)
        if 표꼴["줄머리기간"] and r and re.search(r"추정|영구", _맨글(r[0])) and "실적" not in _맨글(r[0]):
            줄꼴.append("er")                                  # 줄 머리가 기간인 표의 추정 줄(연도별 손익 요약 따위)
        for i, c in enumerate(r):
            덧 = ""
            if 카드 and i < n:
                덧 = ' data-label="%s"' % 이스케이프(_맨글(머리줄[i])).replace('"', "&quot;")
                if _맨글(c) in ("", "—", "-") and i:
                    덧 += ' data-empty="1"'
            cs = 꼴들(i)
            if i and _고정폭꼴.match(_맨글(c).replace(" ", "")):
                cs.append("mono")                             # 숫자만 든 칸은 고정폭(단위가 붙는 값은 비례 글꼴 그대로)
            if 'data-empty' in 덧:
                cs = ["empty"] + cs
            판 = ((_범위띠칸(c) or _정의다름칸(c)) if i in 표꼴["범위"] else None) or (_판정칸(c, i in 표꼴["판정"]) if i else None)
            안 = 판 or 인라인(c)
            칸.append("<td%s%s>%s</td>" % (꼴(cs), 덧, ('<span class="cv">%s</span>' % 안) if 카드 else 안))
        낸다.append("<tr%s>" % 꼴(줄꼴) + "".join(칸) + "</tr>")
    낸다.append("</tbody></table></div>")
    return "".join(낸다)


def _표나누기(줄들):
    머리줄 = [c.strip() for c in 줄들[0].strip().strip("|").split("|")]
    정렬줄 = [c.strip() for c in 줄들[1].strip().strip("|").split("|")]
    행들 = [[c.strip() for c in l.strip().strip("|").split("|")] for l in 줄들[2:]]
    return 머리줄, 정렬줄, 행들


def 표만들기(줄들, 단위=True):
    """마크다운 표 줄 → HTML 표(넘치면 가로로 흐르는 상자 안)."""
    머리줄, 정렬줄, 행들 = _표나누기(줄들)
    return _표HTML(머리줄, 정렬줄, 행들, 단위=단위)


def 전치표만들기(줄들):
    """열이 많은 표를 돌려 세운다(인쇄용 — 연도가 행으로 간다). 첫 칸 머리는 그대로, 원래 첫 열의 이름이 새 머리가 된다."""
    머리줄, _정렬, 행들 = _표나누기(줄들)
    새머리 = [머리줄[0]] + [r[0] if r else "" for r in 행들]
    새행 = [[머리줄[j]] + [r[j] if j < len(r) else "" for r in 행들] for j in range(1, len(머리줄))]
    return _표HTML(새머리, ["---"] + ["---:"] * len(행들), 새행, 단위=True, 전치=True)


def _표줄들(줄, i):
    """i 부터 빈 줄을 건너 이어지는 마크다운 표들 → ([(머리, 행들)], 다음 i). 표가 아닌 줄을 만나면 멈춘다."""
    표들 = []
    while True:
        j = i
        while j < len(줄) and not 줄[j].strip():
            j += 1
        if j + 1 < len(줄) and re.match(r"^\|.*\|\s*$", 줄[j].strip()) and re.match(r"^\|[\s\-:|]+\|\s*$", 줄[j + 1].strip()):
            블 = [줄[j], 줄[j + 1]]
            j += 2
            while j < len(줄) and re.match(r"^\|.*\|\s*$", 줄[j].strip()):
                블.append(줄[j])
                j += 1
            머 = [c.strip() for c in 블[0].strip().strip("|").split("|")]
            행 = [[c.strip() for c in l.strip().strip("|").split("|")] for l in 블[2:]]
            표들.append((머, 행, 블))
            i = j
            continue
        return 표들, i




인쇄표한도 = 12                   # 그림의 숫자표가 이 줄 수 이하면 인쇄본에 펼쳐 싣는다(1막 궤적처럼 긴 표는 접힌 채)
인쇄표종류 = ("길", "계단")         # 그림에 숫자가 다 찍히지 않는 그림만(그림 2 「자」 · 시계 · 신호는 그림의 글에 값이 있다)
전치열 = 6                        # 인쇄용 숫자표의 열이 이보다 많으면 돌려 세운다(용지 밖으로 잘리지 않게 · 그림 곁 단에 들게)


def _출처줄(종류, 표들, 출처, 제목=""):
    """그림 아래 출처 한 줄 — 「자료: 이 평가의 계산(평가기준일 …)」, 주가가 든 그림(머리 · 줄 이름에 종가 · 주가)은 문서의 「주가 자료:」 줄.
    캡션에 그림마다의 「출처:」 문장(그 그림이 찍은 장부 키에서 지은 글 · `레터추정표.출처글`)이 있으면 「자료: 이 평가의 계산」 을 되풀이하지
    않고 평가기준일(과 주가 자료)만 남긴다. 둘 다 없으면 줄을 세우지 않는다."""
    if 종류 in ("띠", "신호", "연결") or not 출처:
        return ""
    캡션출처 = bool(re.search(r"(?:출처|자료):\s*\S", re.sub(r"\*", "", 제목 or "")))      
    글들 = [c for m, r, _b in 표들 for c in list(m) + [x for 줄 in r for x in 줄[:1]]]
    주가 = 출처.get("주가") and any(("종가" in c or c.strip() == "주가" or c.strip().startswith("주가")) for c in 글들)
    if 캡션출처:
        조각 = (["평가기준일 %s" % 출처["기준일"]] if 출처.get("기준일") else []) + (["주가: %s" % 출처["주가"]] if 주가 else [])
        return ('<p class="viz-src">%s</p>' % 이스케이프(" · ".join(조각))) if 조각 else ""
    말 = "자료: 이 평가의 계산" + (("(평가기준일 %s)" % 출처["기준일"]) if 출처.get("기준일") else "")
    if 주가:
        말 += " · 주가: %s" % 출처["주가"]
    return '<p class="viz-src">%s</p>' % 이스케이프(말)


def 그림(종류, 제목, 표들, 출처=None, 부록=False):
    """그림 표지 블록 → HTML(figure). 그림이 못 서면 표만.
    그림은 정적이다. 본편 그림은 「그림의 숫자」 접힘 · 인쇄 단을 싣지 않는다(그 숫자는 같은 블록의 「가정과 결과」 표에 있다).
    부록 그림은 검증 자료라 접힌 숫자표를 둔다."""
    f = 레터그림.그림들.get(종류)
    표2 = [(m, r) for m, r, _b in 표들]
    제 = re.sub(r"\*", "", 제목)
    그 = f(표2, 제) if f else ""
    if 종류 == "띠" and 그:                               # 통독 v4 상-3 — 첫 화면의 요약 띠(그림의 숫자를 따로 달지 않는다)
        return ("<p>%s</p>" % 인라인(제목) if 제목 else "") + 그
    표 = "".join(표만들기(b) for _m, _r, b in 표들)
    if not 그:
        return ("<p>%s</p>" % 인라인(제목) if 제목 else "") + 표
    접힘 = "" if (종류 in ("신호", "연결") or not 부록) else '<details><summary>그림의 숫자</summary>%s</details>' % 표     # 연결도는 상자가 곧 글 · 본편은 접힘 없음(v27 7단계)
    인쇄 = False
    if 접힘 and 종류 in 인쇄표종류 and sum(len(r) for _m, r, _b in 표들) <= 인쇄표한도:     # 통독 v3 — 작은 숫자표는 인쇄(PDF)에서 펼쳐 싣는다
        접힘 += '<div class="print-only">%s</div>' % "".join(                 # 그림 안 주석의 표(「그림 1의 주석」)는 그림이 이미 보인다 — 인쇄 단에서 뺀다
            (전치표만들기(b) if len(m) > 전치열 else 표만들기(b)) for m, _r, b in 표들 if not m[0].strip().endswith("주석"))
        인쇄 = True
    갈 = "viz-fig viz-%s%s" % (종류, " has-print" if 인쇄 else "")
    줄 = _출처줄(종류, 표들, 출처, 제목)
    return '<figure class="%s"><figcaption>%s</figcaption>%s%s%s</figure>' % (갈, 인라인(제목), 그, 줄, 접힘)


# 화면 — 넘치는 표 넓히기 · 넘침 그림자, 읽은 만큼 막대, 맨 위로, 옆 목차의 지금 자리, 부록 펼치기(바로가기 · 인쇄)
화면JS = """<script>(function(){
var mm=function(q){return window.matchMedia&&matchMedia(q).matches;};
var S=[].slice.call(document.querySelectorAll('.scroll'));
function shade(s){var m=s.scrollWidth-s.clientWidth;s.classList.toggle('more-right',m>1&&s.scrollLeft<m-1);s.classList.toggle('scrolled',s.scrollLeft>1);}
function widen(){var big=mm('(min-width:900px)');S.forEach(function(s){s.classList.remove('wide');});
 S.forEach(function(s){if(big&&s.scrollWidth>s.clientWidth+1&&!s.closest('details:not([open])'))s.classList.add('wide');});S.forEach(shade);}
S.forEach(function(s){s.addEventListener('scroll',function(){shade(s);},{passive:true});});
var bar=document.querySelector('.progress span'),top=document.querySelector('.to-top');
var links=[].slice.call(document.querySelectorAll('nav.side-toc a[href^="#"]'));
var marks=links.map(function(a){return document.getElementById(decodeURIComponent(a.getAttribute('href').slice(1)));});
var tick=false;
function onScroll(){tick=false;var h=document.documentElement,y=window.scrollY||h.scrollTop,max=h.scrollHeight-innerHeight;
 if(bar)bar.style.transform='scaleX('+(max>0?Math.min(1,y/max):0)+')';
 if(top)top.classList.toggle('on',y>innerHeight*1.2);
 if(links.length){var k=-1;for(var i=0;i<marks.length;i++){if(marks[i]&&marks[i].getBoundingClientRect().top<innerHeight*.3)k=i;}
  links.forEach(function(a,i){if(i===k)a.setAttribute('aria-current','true');else a.removeAttribute('aria-current');});}}
window.addEventListener('scroll',function(){if(!tick){tick=true;requestAnimationFrame(onScroll);}},{passive:true});
var rt;window.addEventListener('resize',function(){clearTimeout(rt);rt=setTimeout(function(){widen();onScroll();},150);});
function openTo(id){var e=id&&document.getElementById(id);if(!e)return;var d=e.closest('details');if(d&&!d.open){d.open=true;widen();}}
function hash(){openTo(decodeURIComponent(location.hash.slice(1)));}
window.addEventListener('hashchange',hash);
document.addEventListener('click',function(ev){var a=ev.target.closest&&ev.target.closest('a[href^="#"]');if(a)openTo(decodeURIComponent(a.getAttribute('href').slice(1)));});
document.querySelectorAll('details').forEach(function(d){d.addEventListener('toggle',widen);});
window.addEventListener('beforeprint',function(){document.querySelectorAll('details.app').forEach(function(d){d.open=true;});});
widen();hash();onScroll();window.addEventListener('load',function(){widen();onScroll();});
if(document.fonts&&document.fonts.ready)document.fonts.ready.then(function(){widen();onScroll();});
})();</script>"""


def 머리id(깊이, 글):
    """절 머리의 바로가기 이름 — 「5. 매출 추정」 → s5 · 「3분 레터」 → 삼분 · 「부록 C. …」 → 부록C · 「본편」 · 「부록」(첫째 단)."""
    t = re.sub(r"<[^>]+>|\*", "", 글).strip()
    m = re.match(r"^(\d+)\.\s", t)
    if 깊이 == 2 and m:
        return "s%s" % m.group(1)
    m = re.match(r"^부록\s?([A-Z])\.", t)
    if 깊이 == 2 and m:
        return "부록%s" % m.group(1)
    if 깊이 == 2 and t.startswith("3분 레터"):
        return "삼분"
    if 깊이 == 1 and t in ("본편", "부록"):
        return t
    if 깊이 == 1 and t == "다섯 막":                          # R1c(L-D)
        return "막"
    if 깊이 == 1 and t.startswith("깊이 층"):
        return "깊이"
    return None


블록머리말 = (("매출 추정", "매출"), ("영업비용 추정", "영업비용"), ("인건비 추정", "인건비"), ("설비투자와 감가상각", "설비투자"),
            ("운전자본 추정", "운전자본"), ("법인세와 FCFF", "법인세"), ("할인율", "할인율"), ("Terminal Value", "영구가치"),
            ("가치 브리지", "가치 브리지"))           # 추정 블록 절(「N. 이름 : 하는 일」 의 이름) → 추정 단계 표시의 짧은 이름


def 추정단계들(원문):
    """레터 v27 7단계(시안 3C) — 본편의 추정 블록 절 → [(절 번호, 짧은 이름)] (문서에 선 차례대로). 부록 앞까지만 본다."""
    낸 = []
    for L in 원문.split("\n"):
        if L.startswith("# ") and L[2:].strip().startswith("부록"):
            break
        m = re.match(r"^##\s+(\d+)\.\s+(.+?)(?:\s+:\s+.*)?$", L.strip())
        if m:
            앞 = m.group(2).strip()
            import 용어 as _용                                 # noqa: PLC0415 — 머리줄은 우리말로 바뀐다
            짧 = next((s for 이, s in 블록머리말 if _용.머리말(앞) == _용.머리말(이)), None)
            if 짧:
                낸.append((m.group(1), 짧))
    return 낸


def 단계표시(단계들, 번):
    """추정 단계 표시 — 블록 차례 한 줄(지금 블록만 청색 윗선 · 굵은 글자). 단계가 둘 이상일 때만."""
    if len(단계들) < 2:
        return ""
    항 = "".join('<li%s><a href="#s%s">%s</a></li>' % (' class="cur" aria-current="step"' if n == 번 else "", n, 이스케이프(s)) for n, s in 단계들)
    return '<ol class="steps" aria-label="추정 단계">%s</ol>' % 항


def 변환(원문, 정보=None):
    """마크다운 → 본문 HTML. 정보(dict)를 주면 머리 목록(옆 목차) · 막의 절 · 3분 자리를 채운다."""
    정보 = {} if 정보 is None else 정보
    머리들 = 정보.setdefault("머리", [])                      # [(깊이, id, 글, 단)]
    줄 = 원문.split("\n")
    나 = []
    i = 0
    첫제목 = True
    지금단 = None
    부록 = False                                             # v27 7단계 — 「# 부록」 아래의 그림만 숫자표를 접어 둔다
    단계들 = 추정단계들(원문)                                 # v27 7단계 — 추정 블록 절 머리 아래 추정 단계 표시
    while i < len(줄):
        L = 줄[i]
        S = L.strip()
        m = re.match(r"^<!--\s*그림:(\S+)(?:\s*·\s*모션:[A-Z][A-Za-z0-9]*)?\s*-->$", S)
        if m:                                                # R1b — 그림 표지: 굵은 제목 한 줄 + 표들(옛 초안의 「· 모션:X」 꼬리도 읽는다)
            i += 1
            제목 = ""
            if i < len(줄) and 줄[i].strip() and not 줄[i].strip().startswith("|"):
                제목 = 줄[i].strip()
                i += 1
            표들, i = _표줄들(줄, i)
            나.append(그림(m.group(1), 제목, 표들, 정보.get("출처"), 부록=부록))
            continue
        if re.match(r"^<!--.*-->$", S):                       # 그 밖의 표지는 주석 그대로(글로 찍지 않는다)
            나.append(S)
            i += 1
            continue
        if re.match(r"^\|.*\|\s*$", S) and i + 1 < len(줄) and re.match(r"^\|[\s\-:|]+\|\s*$", 줄[i + 1].strip()):
            블 = [줄[i], 줄[i + 1]]
            i += 2
            while i < len(줄) and re.match(r"^\|.*\|\s*$", 줄[i].strip()):
                블.append(줄[i])
                i += 1
            나.append(표만들기(블))
            continue
        if S.startswith("> "):
            안 = []
            견본 = S[2:].startswith("견본")
            깃발 = False
            while i < len(줄) and 줄[i].strip().startswith(">"):
                t = 줄[i].strip().lstrip(">").strip()
                if t:
                    if "확인하지 않았" in t or "한계" in t:
                        깃발 = True
                    안.append("<p>%s</p>" % 인라인(t))
                i += 1
            if 견본:
                나.append('<div class="sample">%s</div>' % "".join(안))
            else:
                나.append('<blockquote%s>%s</blockquote>' % (' class="flag"' if 깃발 else "", "".join(안)))
            continue
        if S.startswith("- "):
            항, 원항 = [], []
            while i < len(줄) and 줄[i].strip().startswith("- "):
                원항.append(줄[i].strip()[2:])
                항.append("<li>%s</li>" % 인라인(줄[i].strip()[2:]))
                i += 1
            목차 = all(re.match(r"^\[[^\]]+\]\(#[^)]+\)$", x) for x in 원항)
            나.append('<ul%s>%s</ul>' % (' class="toc"' if 목차 else "", "".join(항)))
            continue
        m = re.match(r"^(#{1,3})\s+(.*)$", S)
        if m:
            깊이, 글 = len(m.group(1)), m.group(2)
            if 깊이 == 1 and 첫제목:
                나.append("<h1>%s</h1>" % 인라인(글))
                정보["제목"] = re.sub(r"[*`]", "", 글).strip()
                첫제목 = False
                i += 1
                if i < len(줄) and not 줄[i].strip():
                    i += 1
                if i < len(줄) and 줄[i].strip() and not 줄[i].strip().startswith(("#", "|", ">", "-", "<!--")):
                    정보["머리줄"] = 줄[i].strip()
                    나.append('<p class="lede">%s</p>' % 인라인(줄[i].strip()))
                    i += 1
                정보["첫"] = len(나)
                continue
            if 깊이 == 1 and re.match(r"^(부록|2부|Part\s*II)\b", 글):
                나.append('</div><div class="wrap" id="appendix">')
                부록 = True
            아 = 머리id(깊이, 글)
            if 깊이 == 1:
                정보.setdefault("첫단", len(나))
                지금단 = 아
                나.append('<div class="part"%s><h1>%s</h1></div>' % ((' id="%s"' % 아) if 아 else "", 인라인(글)))
                if 아:
                    머리들.append((1, 아, re.sub(r"[*`]", "", 글).strip(), 아))
            else:
                q = re.match(r"^(\d+\.\s.+?\?)\s·\s(.+)$", 글) if 깊이 == 2 else None     # R1c — 질문형 제목 + 기존 이름(작게)
                안 = ("%s <small class=\"old\">%s</small>" % (인라인(q.group(1)), 인라인(q.group(2)))) if q else 인라인(글)
                나.append("<h%d%s>%s</h%d>" % (깊이, (' id="%s"' % 아) if 아 else "", 안, 깊이))
                if 깊이 == 2 and not 부록 and 아 and re.match(r"^s\d+$", 아) and any(n == 아[1:] for n, _s in 단계들):
                    나.append(단계표시(단계들, 아[1:]))
                if 아 and 깊이 == 2 and re.match(r"^s\d+$", 아) and "첫단" not in 정보:
                    정보["앞절"] = True                     # 첫 단 앞에 번호 절이 있다 — 3분 레터 자리가 아니다(옛 꼴 레터)
                if 아 and 깊이 == 2:
                    머리들.append((2, 아, re.sub(r"[*`]", "", q.group(1) if q else 글).strip(), 지금단))
            i += 1
            continue
        if re.match(r"^-{3,}$", S):
            나.append("<hr>")
            i += 1
            continue
        if not S:
            i += 1
            continue
        문단 = [L]
        i += 1
        while i < len(줄) and 줄[i].strip() and not re.match(r"^(#{1,3}\s|\||>|- |-{3,}$|<!--)", 줄[i].strip()):
            문단.append(줄[i])
            i += 1
        나.append("<p>%s</p>" % 인라인(" ".join(x.strip() for x in 문단)))
    _부록접기(나)
    return "\n".join(나)


def _부록접기(나):
    """부록마다(「## 부록 X.」 에서 다음 부록 · 다음 단까지) <details> 로 접는다. 요약줄에 표 수 · 행 수(통독 v4 중-1). 인쇄에서는 펼친다."""
    k = 0
    while k < len(나):
        m = re.match(r'^<h2 id="(부록[A-Z])">(.*)</h2>$', 나[k], re.S)
        if not m:
            k += 1
            continue
        j = k + 1
        while j < len(나) and not re.match(r'^(<h2 id="부록[A-Z]">|<div class="part"|</div><div class="wrap")', 나[j]):
            j += 1
        안 = "\n".join(나[k + 1:j])
        표수 = 안.count("<table")
        행수 = max(0, 안.count("</tr>") - 표수)
        말 = "표 %d개 · 행 %d개" % (표수, 행수) if 표수 else "표 없음"
        나[k] = '<details class="app"><summary><h2 id="%s">%s</h2><span class="app-meta">%s</span></summary>' % (m.group(1), m.group(2), 말)
        나.insert(j, "</details>")
        k = j + 1


# ── 본문 글 다듬기(통독 v4 중-2 · 중-11) — 태그 밖의 글에만. 제목 · 표 머리 · 링크 · 그림(SVG) 안은 건드리지 않는다
_막는태그 = {"a", "h1", "h2", "h3", "th", "svg", "title", "script", "style", "code", "summary", "button", "nav"}
_날짜 = re.compile(r"(\d{4}-\d{2}-\d{2}|\d{4}년 \d{1,2}월 \d{1,2}일|\d{4}년 \d{1,2}월|\d{4}년 \d분기|\d{1,2}월 \d{1,2}일)")
_참조 = re.compile(r"(3분 레터(?: 그림 \d+)?)|(?<![\d.~])(\d{1,2})(막|절)|(부록 ?([A-Z]))(?![A-Za-z])")


def 글다듬기(본문, 있는id, 막id=()):
    """참조 글을 링크로 잇고(자리가 문서에 있을 때만), 날짜를 줄 끝에서 쪼개지 않게 묶는다."""
    조각 = re.split(r"(<[^>]+>)", 본문)
    막는 = 0
    낸 = []

    def 주소(아):
        return ("#" + 아) if 아 in 있는id else None

    def 이어(mt):
        if mt.group(1):
            if "삼분" not in 있는id:
                return mt.group(0)
            return '<a href="#삼분">%s</a>' % mt.group(1)
        if mt.group(2):
            n, 말 = mt.group(2), mt.group(3)
            아 = "s%s" % n
            if 말 == "막" and 아 not in 막id:
                return mt.group(0)
            u = 주소(아)
            return '<a href="%s">%s%s</a>' % (u, n, 말) if u else mt.group(0)
        아 = "부록%s" % mt.group(5)
        u = 주소(아)
        return '<a href="%s">%s</a>' % (u, mt.group(4)) if u else mt.group(0)
    for c in 조각:
        if c.startswith("<"):
            m = re.match(r"^<(/?)([a-zA-Z0-9]+)", c)
            if m and m.group(2).lower() in _막는태그 and not c.endswith("/>"):
                막는 += -1 if m.group(1) else 1
                막는 = max(막는, 0)
            낸.append(c)
            continue
        if not c:
            continue
        if 막는 == 0:
            c = _참조.sub(이어, c)
            부 = re.split(r"(<[^>]+>)", c)
            c = "".join(x if x.startswith("<") else _날짜.sub(r'<span class="nb">\1</span>', x) for x in 부)
        낸.append(c)
    return "".join(낸)


def 출처찾기(원문):
    """그림 출처 줄의 재료 — 머리 줄의 평가기준일, 문서의 「주가 자료: …」 줄(첫 마침표까지 · 「조회일」 앞까지)."""
    m = re.search(r"평가기준일\s*(\d{4}-\d{2}-\d{2})", 원문)
    주 = re.search(r"^주가 자료:\s*(.+?)(?:\.\s|\.$|\s조회일)", 원문, re.M)
    return {"기준일": m.group(1) if m else "", "주가": 주.group(1).strip().rstrip(".") if 주 else ""}


def 제목찾기(원문):
    for L in 원문.split("\n"):
        if L.startswith("# "):
            return L[2:].strip()
    return "가치평가"


def _css글(s):
    return '"%s"' % ("%s" % s).replace("\\", "\\\\").replace('"', '\\"').replace("\n", " ")


def 쪽꼬리(정보):
    """인쇄 쪽 아래 — 「회사(제목) · 평가기준일 YYYY-MM-DD · 쪽 / 쪽수」 (문서의 h1 · 머리줄에서 · 통독 v4 상-5)."""
    제 = re.sub(r"\s*—\s*3분 레터\s*$", "", 정보.get("제목") or "").strip()
    m = re.search(r"평가기준일\s*(\d{4}-\d{2}-\d{2})", 정보.get("머리줄") or "")
    앞 = " · ".join(x for x in (제, ("평가기준일 " + m.group(1)) if m else "") if x)
    내용 = (_css글(앞 + " · ") + " ") if 앞 else ""
    return ('@media print{@page{@bottom-center{content:%scounter(page) " / " counter(pages); font-family:"ADDER Noto Sans KR","Malgun Gothic",sans-serif; '
            'font-size:8pt; color:#6F6F6F}}}' % 내용)


def _옆목차(머리들):
    if len(머리들) < 4:
        return ""
    항 = []
    for 깊이, 아, 글, _단 in 머리들:
        항.append('<li class="%s"><a href="#%s">%s</a></li>' % ("toc-part" if 깊이 == 1 else "toc-sec", 아, 이스케이프(글)))
    return '<nav class="side-toc" aria-label="목차"><ol>%s</ol></nav>\n' % "".join(항)


def 문서(원문, 제목=None, 견본=False):
    """마크다운 → HTML 한 장."""
    제목 = 제목 or 제목찾기(원문)
    if 견본 and not 제목.startswith("견본"):
        제목 = "견본 — " + 제목
    갈 = "sample" if 견본 else ""
    정보 = {"출처": 출처찾기(원문)}
    본문 = 변환(원문, 정보)
    if 'id="삼분"' not in 본문 and "<h1>" in 본문:            # 통독 v4 상-3 — 「## 3분 레터」 머리가 없어도 3분 레터 자리(#삼분)는 선다
        첫단 = 정보.get("첫단")
        if (첫단 is not None and 첫단 > 정보.get("첫", 0) and not 정보.get("앞절")):
            본문 = 본문.replace("<h1>", '<h1 id="삼분">', 1)
    있는id = set(re.findall(r'\sid="([^"]+)"', 본문))
    막id = {아 for 깊이, 아, _g, 단 in 정보.get("머리", []) if 깊이 == 2 and 단 == "막"}
    본문 = 글다듬기(본문, 있는id, 막id)
    머리들 = 정보.get("머리", [])
    if 머리들 and "삼분" in 있는id and not any(아 == "삼분" for _k, 아, _g, _d in 머리들):
        머리들 = [(1, "삼분", "3분 레터", None)] + 머리들
    옆 = _옆목차(머리들)
    m요 = None if "\n## 3분 레터" in 원문 else re.search(r"\[3분 레터\]\(([^)\s/:#]+\.html)\)", 원문)
    if m요:                                                  # 본편에 3분 레터가 없고 요약본 링크만 있으면: 옆 목차를 그 파일로
        옆 = 옆.replace('<a href="#삼분">3분 레터</a>', '<a href="%s">3분 레터(요약본)</a>' % m요.group(1), 1)
    # 본편에 누르는 요소를 두지 않는다(그림은 정적 완성본). 화면 스크립트만 싣는다
    스 = 화면JS + "\n"
    몸 = ('<body%s>\n<a class="skip" href="#본문">본문으로 건너뛰기</a>\n<div class="progress" aria-hidden="true"><span></span></div>\n%s'
          '<main id="본문" tabindex="-1">\n<div class="wrap">\n%s\n</div>\n</main>\n<a class="to-top" href="#본문">맨 위로</a>\n%s</body>\n</html>\n') % (
        (' class="%s"' % 갈) if 갈 else "", 옆, 본문, 스)
    머 = 머리.replace("{{제목}}", 이스케이프(제목)).replace("</style>", 레터그림.CSS + "</style>", 1)
    머 = 머.replace("</head>", "<style>" + 쪽꼬리(정보) + "</style>\n</head>", 1)
    if 견본:                                             # 인쇄본은 쪽마다 위 여백 오른쪽에 「견본」(본문과 겹치지 않게 여백 상자에)
        머 = 머.replace("</head>", '<style>@media print{@page{@top-right{content:"견본"; color:#9A3B2E; font-size:9pt; '
                                  'letter-spacing:.2em}}}</style>\n</head>', 1)
    return 머 + 몸



# ══════════════════════════════════════════════════════════════════ 움직이는 모듈(옛 레터인터랙티브.py · R12-1 에 합침)
# 레터의 장부 · 민감도 격자 · 결합 민감도로 본편 절 안에 모듈 10곳을 끼운다(`합치기`). 브라우저는 계산하지 않는다. 게이트 ⑦-2 가 `합본검사` 로 본다.
형식 = "레터인터랙티브 1"                    # 데이터 객체 형식 이름(게이트 ⑦-2 · 옛 판과 같게)
틀파일 = os.path.join(여기, "자산", "레터인터랙티브.틀.html")
애니메 = os.path.join(여기, "자산", "anime-4.5.0.umd.min.js")
금지어 = ("적정가치", "적정 가치", "목표주가", "목표 주가", "저평가", "고평가", "매수", "매도", "상승 확률", "상승확률", "상승 여력", "상승여력",
       "upside", "Upside", "UPSIDE", "Overvalued", "Undervalued", "경고등", "과열")
시나리오들 = ("비관", "기준", "낙관")














def 풋볼(헤드, 격, 결요, 주띠):
    """방법마다의 주당가치 띠 — 있는 재료만(값을 정하지 않는다 · 띠마다 출처)."""
    띠 = []
    v = [헤드[s] for s in 시나리오들 if _n(헤드.get(s)) is not None]
    if len(v) >= 2:
        띠.append({"이름": "세 시나리오", "낮음": min(v), "높음": max(v), "가운데": 헤드.get("기준"), "출처": "평가 모델의 비관 · 기준 · 낙관 시나리오"})
    손값 = []
    for h in (격.get("손잡이") or {}).values():
        범 = h.get("근거범위")
        for x, r in zip(h.get("눈금") or [], h.get("결과") or []):
            if "막힘" in r or not 범:
                continue
            if 범[0] - 1e-12 <= x <= 범[1] + 1e-12:
                손값.append(r["주"])
    if len(손값) >= 2:
        띠.append({"이름": "주요 가정 하나씩(근거 범위 안)", "낮음": min(손값), "높음": max(손값), "가운데": 격["기준"]["주"],
                  "출처": "동인 표의 가정을 하나씩 근거 범위 안에서 옮긴 값(다른 가정은 기준)"})
    표 = [x for 줄 in ((격.get("표1") or {}).get("값") or []) for x in 줄 if _n(x) is not None]
    if 표:
        띠.append({"이름": "WACC × 영구성장률 표", "낮음": min(표), "높음": max(표), "가운데": 격["기준"]["주"],
                  "출처": "WACC · 영구성장률을 기준에서 위아래로 함께 옮긴 표의 가장 낮은 칸 · 높은 칸"})
    if 결요 and 결요["분포"].get("P5") is not None:
        띠.append({"이름": "결합 민감도(분포의 가운데 구십 퍼센트)", "낮음": 결요["분포"]["P5"], "높음": 결요["분포"]["P95"], "가운데": 결요["분포"]["P50"],
                  "출처": "근거 범위 안에서 가정 여럿을 함께 옮긴 조합들의 분포(확률이 아닙니다)"})
    if 주띠:
        띠.append({"이름": "평가기준일까지 오십이 주 주가", "낮음": 주띠[0], "높음": 주띠[1], "가운데": None, "출처": "주가 파일(평가기준일까지 1년)"})
    return 띠


# ────────────────────────────────────────────────── 모델 설계(본편 추정 구조 ~ 가치 브리지)
# 인터랙티브 판이 본편 없이 혼자 놓이면 「모델 설계가 레터의 몸통」 이 통째로 빠진다.
# 그래서 게이트를 지난 본편에서 추정 구조부터 가치 브리지까지의 절을 그대로 잘라 데이터 객체에 싣는다(글은 본편 그대로 — 이 판이 쓰지 않는다).
# 절은 번호가 아니라 제목 앞쪽(「 : 」 앞)으로 고른다 — 인건비 절이 없는 회사는 번호가 하나씩 당겨진다.
설계절머리 = {"구조": "추정 구조", "매출": "매출 추정", "비용": "영업비용 추정", "인건비": "인건비 추정", "재투자": "설비투자와 감가상각",
          "운전자본": "운전자본 추정", "세금": "법인세와 FCFF", "할인율": "할인율", "영구": "Terminal Value", "주주가치": "가치 브리지"}
_절머리꼴 = re.compile(r"^## (\d+)\. (.+?)\s*$")
_그림표식 = re.compile(r"^<!--\s*그림:")
_그림캡션 = re.compile(r"^\*\*그림 ?\d*\.")












# ────────────────────────────────────────────────── 서사(레터 재구성 · 계약 0절 6)
# 판의 글은 본편에서 자른다(브라우저는 계산하지 않는다 · 이 판은 글을 쓰지 않는다). 절은 번호가 아니라 제목 앞쪽(「 : 」 앞)으로 고른다.
#   결론     1절의 결론 다섯 줄 — `레터궤적.결론머리` 로 줄을 찾는다(게이트 ⑯ 과 같은 찾기 · 본편 1절 · 3분 레터와 같은 글)
#   이야기   Narrative 절 전부 — 2절 원고 글 · 판단연결 표 · 위험 표 · 계획 표
#   시나리오 시나리오 절의 「**○○ 시나리오 「이름」** — 세계 서술」 문단과 뒤따르는 문단(관측 근거 · 크게 움직인 가정 · 값) · 시나리오 열이 있는 표
#   역산     Reverse DCF 절의 첫 문단(판정) · 「평가기준일 분석」 소절
#   끝       모니터링 절의 첫 문단 · 평가자의 이해관계 절의 소절 앞 문단
#   손잡이   격자 손잡이마다 본편 가정 이름(부록 「가정 일람」 의 번호 → 이름) · 그 가정이 온 Narrative 문장(부록 「Narrative와 입력값 전체」 ·
#            없으면 그 가정이 든 항목 절의 「이 절이 담은 Narrative」 줄) · 근거 글(격자의 글에 내부 번호 · 내부어 · 비유어가 없을 때만)
서사형식 = "레터서사 1"
서사절머리 = {"결론": "결론", "Narrative": "Narrative", "시나리오": "시나리오 분석", "역산": "Reverse DCF", "신호": "모니터링",
          "자리": "평가자의 이해관계와 평가의 한계"}
부록제목 = {"가정": "가정 일람", "입력값": "Narrative와 입력값 전체", "확인": "확인용 번호"}
_부록절꼴 = re.compile(r"^## 부록 ([A-Z])\. (.+?)\s*$")
_시머리꼴 = re.compile(r"^\*\*(비관|기준|낙관) 시나리오(?: 「(.+?)」)?\*\*(?:\s*—\s*(.*))?$")
부록A절키 = {"매출": "매출", "원가": "비용", "인건비": "인건비", "설비투자와 상각": "재투자", "운전자본과 미지급 항목": "운전자본", "운전자본": "운전자본",
          "법인세": "세금", "Terminal Value와 주주가치": "영구"}              # `레터._부록A절` 의 소제목 → 설계 절 키
부록A절말 = {용어.머리말(k): v for k, v in 부록A절키.items()}    # 소제목은 쉬운 말로 바뀐다(「Terminal Value와 주주가치」 는 「영구가치와 주주가치」) — 같은 말로 찾는다
엔진손잡이절 = {"매출성장": "매출", "매출성장고정마진": "매출", "목표마진": "비용", "영구ROIC": "영구", "영구이익률가감": "영구", "영구성장률": "영구", "비영업할인": "주주가치"}
_번호꼴 = re.compile(r"(?<![A-Za-z0-9])A-\d+")
_기호괄호끝 = re.compile(r"\s*\((?:[A-Za-z][A-Za-z/ .-]*|βu|βL)\)\s*$")
_서사말 = r"(?:Narrative|이야기(?:\(Narrative\))?)"                  # 쉬운 말 변환 뒤 「이야기」 · 첫 자리 병기 「이야기(Narrative)」 도 같은 말
_절줄꼴 = re.compile(r"^(?:이 절이 담은 %s는 .*?「(.+?)」 줄이다|가정에 반영한 %s는 「(.+?)」입니다)" % (_서사말, _서사말))     # v27 — 본편 항목 절의 합쇼체 문장(옛 꼴도 읽는다)






































# 틀 글(판이 쓰는 고정 문구)의 문체 — 화면에 나가는 글은 HTML 의 태그 밖 글과 스크립트의 문자열 조각이다(식별자 · 주석 · 정규식은 글이 아니다).


def 데이터(장부경로=None, 격자경로=None, 결합경로=None, 레터경로=None, 주가경로=None, 가정경로=None):
    """화면이 읽는 데이터 객체 — 장부 · 격자 · 결합 민감도 그대로(해시와 함께). 장부가 없으면 가정으로 세 시나리오를 엔진에서 받는다(실험 판)."""
    알림 = []
    장부 = _읽기(장부경로) if 장부경로 else None
    if not 격자경로:
        후보 = []
        for 기준 in (장부경로, 가정경로):
            if 기준:
                d = os.path.dirname(os.path.abspath(기준))
                후보 += [os.path.join(d, "_raw", "민감도격자.json"), os.path.join(os.path.dirname(d), "_raw", "민감도격자.json")]
        if 장부 and (장부.get("재료파일") or {}).get("민감도격자"):
            후보.insert(0, os.path.join(os.path.dirname(os.path.abspath(장부경로)), 장부["재료파일"]["민감도격자"]["파일"]))
        격자경로 = next((p for p in 후보 if os.path.exists(p)), None)
    if not 격자경로 or not os.path.exists(격자경로):
        raise FileNotFoundError("민감도격자.json 이 없다 — `python 스크립트/민감도격자.py 가정.json` 을 먼저(레터보다 먼저 — 장부가 재료로 적는다)")
    격 = _읽기(격자경로)
    if not 결합경로:
        p = os.path.join(os.path.dirname(os.path.abspath(격자경로)), "결합민감도.json")
        결합경로 = p if os.path.exists(p) else None
    결 = _읽기(결합경로) if 결합경로 else None
    if 결 is None:
        알림.append("결합 민감도 파일이 없어 분포 모듈을 뺐다(`결합민감도.py 가정.json`)")
    elif not 결.get("표본주당"):
        알림.append("결합 민감도 파일에 판마다의 값이 없다(옛 판) — 분위만 보인다. `결합민감도.py` 를 다시 돌리면 쌓기가 선다")
    헤드 = {}
    if 장부:
        헤드 = {s: _n((장부.get("주당가치") or {}).get(s)) for s in 시나리오들}
        주주 = {s: _n((장부.get("주주가치") or {}).get(s)) for s in 시나리오들}
        영업 = {s: _n((장부.get("영업가치") or {}).get(s)) for s in 시나리오들}
        if 장부.get("가정해시") and 격.get("가정해시") and 장부["가정해시"] != 격["가정해시"]:
            알림.append("장부와 격자가 다른 가정 파일에서 났다(가정 해시가 다르다)")
    else:
        if not 가정경로:
            raise FileNotFoundError("장부도 가정도 없다 — --장부(게이트를 지난 레터의 장부) 또는 실험이면 --가정")
        import importlib                             # noqa: PLC0415
        if 여기 not in sys.path:
            sys.path.insert(0, 여기)
        importlib.import_module("엔진")
        from 엔진 import 계산                         # noqa: PLC0415
        가 = _읽기(가정경로)
        헤드, 주주, 영업 = {}, {}, {}
        for s in 시나리오들:
            R = 계산(가, s)
            헤드[s], 주주[s], 영업[s] = R["요약"]["주당가치"], R["요약"]["주주가치"], R["요약"]["영업가치"]
        알림.append("장부 없이 낸 실험 판 — 레터 게이트로 대조하지 않았다")
    k = 1.0 / ((격.get("단위") or {}).get("나눔") or 1.0)
    결요 = 결합요약(결, 격.get("종가"))
    주띠 = 주가띠(주가경로, 격.get("평가기준일") or "") if 주가경로 else None
    if 주가경로 and not 주띠:
        알림.append("주가 파일을 읽지 못해 주가 띠를 뺐다")
    제목 = None
    if 레터경로 and os.path.exists(레터경로):
        for 줄 in io.open(레터경로, encoding="utf-8"):
            if 줄.startswith("# "):
                제목 = 줄[2:].strip()
                break
    설 = 설계읽기(레터경로)
    서 = 서사읽기(레터경로, 격, 장부, 결)                   # 결론 · Narrative · 시나리오 세계 · 손잡이의 Narrative · 역산 판정(본편에서 자른다)
    if not 레터경로:
        알림.append("본편 레터 없이 낸 판이라 서사(결론 · Narrative · 시나리오 서술)와 모델 설계가 빠졌다 — --레터 레터_회사.md 로 다시 낸다")
    elif 설 is None:
        알림.append("본편 레터에서 모델 설계 절(추정 구조 ~ 가치 브리지)을 찾지 못했다 — 게이트를 지난 본편(레터_회사.md)을 준다")
    for 손키, x in ((서 or {}).get("손잡이") or {}).items():
        if not x.get("서사") or x.get("빈구성원"):
            알림.append("손잡이 「%s」 에 이어진 Narrative 문장을 본편에서 찾지 못했다%s(부록 「Narrative와 입력값 전체」 · 항목 절의 「이 절이 담은 Narrative」)" % (
                x.get("이름") or 손키, " — 묶음 구성원 「%s」" % " · ".join(x["빈구성원"]) if x.get("서사") else ""))
    # DCF 적합성 경보(`DCF적합성.py`)면 머리 아래에 고지 문장(파일의 「고지글」 — 레터 결론 · 3분 레터와 같은 사실)
    적합, 적합경로 = None, None
    재적 = ((장부 or {}).get("재료파일") or {}).get("DCF적합성")
    for 곳 in ([os.path.join(os.path.dirname(os.path.abspath(장부경로)), 재적["파일"])] if (재적 and 장부경로) else []) + [os.path.join(os.path.dirname(os.path.abspath(격자경로)), "DCF적합성.json")]:
        if os.path.exists(곳):
            적합경로 = 곳
            break
    if 적합경로:
        j = _읽기(적합경로) or {}
        if j.get("판정") == "경보" and j.get("고지글"):
            적합 = {"판정": "경보", "글": list(j["고지글"]), "해시": _해시파일(적합경로)}
    해시 = {"장부": _해시파일(장부경로) if 장부경로 else None, "격자": _해시파일(격자경로), "결합": _해시파일(결합경로) if 결합경로 else None,
          "레터": _해시파일(레터경로) if 레터경로 and os.path.exists(레터경로) else None, "주가": _해시파일(주가경로) if 주가경로 and os.path.exists(주가경로) else None}
    return {
        "형식": 형식, "만든날": datetime.date.today().isoformat(), "제목": 제목 or 격.get("회사"),
        "회사": (장부 or {}).get("회사") or 격.get("회사"), "장부있음": bool(장부),
        "헤드": {"주당": 헤드, "주주": {s: (v * k if v is not None else None) for s, v in 주주.items()},
               "영업": {s: (v * k if v is not None else None) for s, v in 영업.items()}},
        "격자": 격, "결합": 결요, "풋볼": 풋볼(헤드, 격, 결요, 주띠), "주가띠": 주띠, "알림": 알림, "해시": 해시, "설계": 설, "서사": 서,
        "실험": not bool(장부),
        "장부재료": (장부 or {}).get("재료파일") or {},
        "적합성": 적합,
        "파일": {"장부": os.path.basename(장부경로) if 장부경로 else None, "격자": os.path.basename(격자경로),
               "결합": os.path.basename(결합경로) if 결합경로 else None},
    }


def 짓기(데, 틀=None):
    틀글 = io.open(틀 or 틀파일, encoding="utf-8").read()
    try:
        라 = io.open(애니메, encoding="utf-8").read()
        if "</script" in 라.lower():
            raise SystemExit("라이브러리 글에 </script 가 있어 인라인으로 실을 수 없다")
    except OSError:
        라 = ""
    j = json.dumps(데, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    return 틀글.replace("/*__애니메__*/", 라).replace("/*__데이터__*/null", j)


# ────────────────────────────────────────────────── 합본(레터 세 판을 HTML 한 장으로)
# 바탕은 게이트를 지난 편집본 전체(3분 레터 + 본편 + 부록)를 `레터HTML.문서` 가 지은 한 장이다(그림 · 글은 본편 그대로).
# 이 판은 움직이는 모듈만 틀에서 떼어 그 숫자가 나온 본편 절 끝에 끼운다. 결론 · Narrative · 모델 설계 · 끝 모듈은 본편과 같은 글이라 숨긴다
# (스크립트가 그 칸에 쓰므로 지우지 않고 숨긴 칸에 둔다). 틀의 CSS 는 `.ix` 안으로 가두어 본편 스타일과 부딪히지 않게 한다.
합본표지 = '<meta name="레터합본" content="1">'
_ix꼴 = re.compile(r"<!--ix:([^>]+?)-->\n?(.*?)\n?<!--/ix:\1-->", re.S)
모듈절 = (("격자", "영구"), ("모션", "주주가치"), ("시나리오", "시나리오"), ("손잡이", "민감도"), ("분포", "민감도"), ("풋볼", "민감도"), ("역산", "역산"))
숨길모듈 = ("결론", "이야기", "설계", "끝")
절앞말 = {"매출": "매출 추정", "비용": "영업비용 추정", "인건비": "인건비 추정", "재투자": "설비투자와 감가상각", "운전자본": "운전자본 추정",
       "세금": "법인세와 FCFF", "할인율": "할인율", "영구": "Terminal Value", "주주가치": "가치 브리지", "시나리오": "시나리오 분석",
       "민감도": "민감도 분석", "역산": "Reverse DCF", "신호": "모니터링"}
합본css덧 = (".ix.ix-mod{margin:1.8rem 0 1.4rem;padding:1rem 1.15rem 1.1rem;border:1px solid var(--rule-2);border-radius:10px;background:var(--paper)}"
          ".ix.ix-mod > h3:first-child,.ix.ix-mod > .ix-kick{margin-top:0}"
          ".ix .ix-kick{font-size:.78rem;letter-spacing:.06em;color:var(--muted);margin:0 0 .4rem}"
          ".ix #시나리오머리,.ix #시나리오글,.ix #역판정{display:none}"
          ".ix.ix-about summary{cursor:pointer;font-weight:600}"
          "@media print{.ix,.ix-hidden{display:none!important}}")












def 합치기(본편html, 데, 틀=None):
    """게이트를 지난 한 장(3분 레터 + 본편 + 부록)에 움직이는 모듈을 끼운 HTML → (글, 놓인 자리 {모듈: 절 키}). 표지 `합본표지` 를 단다."""
    css, 조각, 스 = _틀나누기(짓기(데, 틀))
    글 = 본편html
    놓인, 끼울 = {}, {}
    손절 = []
    for x in (((데.get("서사") or {}).get("손잡이")) or {}).values():
        k = (x or {}).get("절")
        if k and k not in 손절 and _절끝자리(글, k) is not None:
            손절.append(k)
    for 키 in 손절:                                       # 손잡이 카드 자리 — 그 가정의 절 끝
        끼울.setdefault(키, []).append('<div class="ix ix-mod ix-knobslot"><p class="ix-kick">이 절의 가정을 움직여 보기</p>'
                                      '<p class="cap">슬라이더는 평가 모델이 미리 계산한 칸만 고릅니다. 결과는 카드 아래 줄과 민감도 분석 절의 큰 숫자에 함께 나옵니다.</p>'
                                      '<section class="knobs" id="ix-knobs-%s" aria-label="가정 슬라이더"></section></div>' % 키)
        놓인["손잡이:" + 키] = 키
    for 모, 키 in 모듈절:
        if 조각.get(모) and _절끝자리(글, 키) is not None:
            끼울.setdefault(키, []).append('<div class="ix ix-mod" data-ix="%s">%s</div>' % (모, _머리3(조각[모])))
            놓인[모] = 키
    for 키, 덩이들 in 끼울.items():
        자리 = _절끝자리(글, 키)
        글 = 글[:자리] + "\n" + "\n".join(덩이들) + 글[자리:]
    머 = 조각.get("머리", "")
    알 = "".join(re.findall(r'<div class="(?:band|notice)" id="(?:실험띠|알림|적합성)"[^>]*>\s*</div>', 머))
    숨 = (re.sub(r'<div class="(?:band|notice)" id="(?:실험띠|알림|적합성)"[^>]*>\s*</div>', "", 머)
         + "".join(조각.get(k, "") for k in 숨길모듈) + "".join(조각.get(모, "") for 모, _k in 모듈절 if 모 not in 놓인))
    읽 = 조각.get("읽기", "")
    k = 글.find('<div class="part" id="본편">')
    if 읽 and k >= 0:                                     # 3분 레터 뒤 · 본편 앞 — 움직이는 그림을 읽는 법(접힘)
        글 = 글[:k] + '<details class="ix ix-mod ix-about"><summary>움직이는 그림을 읽는 법</summary>%s</details>\n' % _머리3(읽) + 글[k:]
        놓인["읽기"] = "본편앞"
    elif 읽:
        숨 += 읽
    if 알:                                                # 알림 · 적합성 고지 칸은 첫 제목 뒤(스크립트가 채운다 — 비면 숨은 채로 둔다)
        h = 글.find("</h1>")
        글 = 글[:h + 5] + '\n<div class="ix ix-notes">%s</div>' % 알 + 글[h + 5:]
    j = 글.rfind("</body>")
    글 = 글[:j] + '<div class="ix ix-hidden" hidden aria-hidden="true">%s</div>\n%s' % (숨, 스) + 글[j:]
    글 = 글.replace("</head>", "%s\n<style class=\"ix-css\">%s%s</style>\n</head>" % (합본표지, _범위css(css), 합본css덧), 1)
    return 글, 놓인




def 합본검사(html글, 데, 본편html):
    """합본 HTML → 걸림 목록: 표지 · 데이터 객체 = 데 · 끼운 것을 걷으면 바탕(1절 결론 머리를 갈음한 한 장)과 같다 · 모듈 글의 금지어 · id 겹침."""
    걸 = []
    if 합본표지 not in html글:
        걸.append("합본 표지가 없다")
    d = 데이터읽기(html글)
    if d is None:
        걸.append("데이터 객체가 없다")
    elif json.dumps(d, sort_keys=True, ensure_ascii=False) != json.dumps(데, sort_keys=True, ensure_ascii=False):
        걸.append("데이터 객체가 장부 · 재료에서 지은 것과 다르다")
    if 합본뺀글(html글) != 본편html:
        걸.append("끼운 모듈을 걷어 낸 글이 본편(게이트를 지난 한 장)과 다르다")
    모 = []
    for m in re.finditer(r'<div class="ix ix-mod[^"]*"[^>]*>', html글):
        모.append(html글[m.start():m.start() + 6000])
    보 = 보이는글("\n".join(모))
    걸 += ["모듈 글에 금지어 「%s」" % w for w in 금지어 if w in 용어.권유어밖(보)]
    아 = re.findall(r'\sid="([^"$`{]+)"', re.sub(r"<script\b.*?</script>", " ", html글, flags=re.S))
    겹 = sorted({x for x in 아 if 아.count(x) > 1})
    if 겹:
        걸.append("id 가 겹친다: %s" % " · ".join(겹[:8]))
    return 걸


# ────────────────────────────────────────────────── 데이터 객체 읽기(합본검사)

_데이터꼴 = re.compile(r'<script type="application/json" id="레터데이터">(.*?)</script>', re.S)







def 주가띠(csv경로, 기준일):
    """주가 파일 → 평가기준일까지 52주(364일)의 최저 · 최고 · 개수. 못 읽으면 None.
    레터와 같은 파일 꼴(`레터궤적.읽기` — 「#」 머리 주석 · date · close · YYYYMMDD)을 먼저 읽고, 못 읽으면 한글 머리(날짜 · 종가)로 읽는다
    (레터의 주가 파일을 이 판만 못 읽어 주가 띠가 빠졌다)."""
    try:
        기 = datetime.date.fromisoformat(기준일)
        시작 = 기 - datetime.timedelta(days=364)
        줄 = []
        try:
            import 레터궤적                                         # noqa: PLC0415
            줄 = [(_날짜값(d), v) for d, v in ((레터궤적.읽기(csv경로) or {}).get("줄") or [])]
        except Exception:                                        # noqa: BLE001
            줄 = []
        if not 줄:
            with io.open(csv경로, encoding="utf-8-sig") as f:
                행들 = [x for x in f if x.strip() and not x.lstrip().startswith("#")]
            for r in csv.DictReader(행들):
                v = r.get("종가") or r.get("close") or r.get("Close")
                if v in (None, ""):
                    continue
                줄.append((_날짜값(r.get("날짜") or r.get("date") or r.get("Date") or ""), float(("%s" % v).replace(",", ""))))
        값 = [v for d, v in 줄 if d and 시작 <= d <= 기]
        return [min(값), max(값), len(값)] if 값 else None
    except Exception:                                # noqa: BLE001
        return None








def _해시파일(p):
    with open(p, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def _읽기(p):
    with io.open(p, encoding="utf-8") as f:
        return json.load(f)


def _n(v):
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def 결합요약(결, 종가, 칸수=30):
    """결합 민감도 파일 → 화면 재료(구간 수 · 판마다의 구간 차례 · 분위 · 종가 자리). 판마다의 값이 없으면(옛 판) 분위만."""
    if not isinstance(결, dict) or not 결.get("분포"):
        return None
    값 = [v for v in (결.get("표본주당") or []) if _n(v) is not None]
    분 = 결["분포"]
    낸 = {"판": 결.get("판"), "성공": 결.get("성공"), "실패": 결.get("실패"), "기준주당": 결.get("기준주당"),
         "분포": {k: 분.get(k) for k in ("P5", "P25", "P50", "P75", "P95", "최소", "최대", "기준위치")},
         "손잡이": [{"이름": h.get("이름"), "하": h.get("하"), "상": h.get("상"), "근거": h.get("근거") or h.get("출처")} for h in 결.get("손잡이") or []],
         "구간": None, "차례": None, "종가자리": None, "포함": _결합포함(결)}
    if 값:
        lo, hi = min(값), max(값)
        폭 = (hi - lo) / 칸수 if hi > lo else 1.0
        차례 = [min(칸수 - 1, int((v - lo) / 폭)) if hi > lo else 0 for v in 값]
        낸["구간"] = {"시작": lo, "폭": 폭, "수": 칸수, "개수": [차례.count(i) for i in range(칸수)]}
        낸["차례"] = 차례
        if _n(종가) is not None:
            낸["종가자리"] = sum(1 for v in 값 if v <= 종가) / len(값)
    return 낸


def _날짜값(t):
    """YYYYMMDD · YYYY-MM-DD · YYYY.MM.DD → date. 못 읽으면 None."""
    t = ("%s" % t).strip()
    m = re.match(r"^(\d{4})(\d{2})(\d{2})$", t) or re.match(r"^(\d{4})[-./](\d{1,2})[-./](\d{1,2})", t)
    try:
        return datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3))) if m else None
    except ValueError:
        return None


def 설계읽기(레터경로):
    """게이트를 지난 본편 md → {"파일", "html", "해시", "절": [{"번호", "키", "제목", "요약", "블록"}]}. 설계 절이 없으면 None."""
    if not 레터경로 or not os.path.exists(레터경로):
        return None
    원문 = open(레터경로, "rb").read()
    글 = 원문.decode("utf-8").replace("\r\n", "\n")
    i = 글.find("\n# 부록")
    줄 = (글 if i < 0 else 글[:i]).split("\n")
    머리 = [(k, _절머리꼴.match(x)) for k, x in enumerate(줄) if x.startswith("## ")]
    절 = []
    for n, (k, m) in enumerate(머리):
        키 = _설계키(m.group(2)) if m else None
        if not 키:
            continue
        끝 = 머리[n + 1][0] if n + 1 < len(머리) else len(줄)
        bl = 블록들(줄[k + 1:끝])
        요약 = _요약(next((b["글"] for b in bl if b["꼴"] == "글"), ""))
        절.append({"번호": int(m.group(1)), "키": 키, "제목": m.group(2), "요약": 요약, "블록": bl})
    if not 절:
        return None
    이름 = os.path.basename(레터경로)
    return {"파일": 이름, "html": os.path.splitext(이름)[0] + ".html", "해시": hashlib.sha256(원문).hexdigest(), "절": 절}


def 서사읽기(레터경로, 격=None, 장부=None, 결=None):
    """게이트를 지난 본편 md → 서사 데이터(글은 본편 그대로 — 이 판은 자르기만 한다). 본편이 없으면 None."""
    if not 레터경로 or not os.path.exists(레터경로):
        return None
    원문 = open(레터경로, "rb").read()
    목 = 절들(원문.decode("utf-8"))
    본, 부 = {}, {}
    for x in 목:
        표 = 부 if x["부록"] else 본
        for k, v in (부록제목 if x["부록"] else 서사절머리).items():
            if k not in 표 and ((용어.머리말(x["제목"].strip()) == 용어.머리말(v)) if x["부록"] else (용어.머리말(_앞말(x["제목"])) == 용어.머리말(v))):
                표[k] = x
    블 = {k: 블록들(x["줄"]) for k, x in 본.items()}

    def 머(k):
        return {"번호": 본[k]["번호"], "제목": 본[k]["제목"]}
    이름 = os.path.basename(레터경로)
    낸 = {"형식": 서사형식, "파일": 이름, "html": os.path.splitext(이름)[0] + ".html", "해시": hashlib.sha256(원문).hexdigest()}
    낸["결론"] = dict(머("결론"), 줄=_결론자르기(블["결론"])) if "결론" in 본 else None
    낸["이야기"] = dict(머("Narrative"), 블록=블["Narrative"]) if "Narrative" in 본 else None
    낸["시나리오"] = dict(머("시나리오"), **_시나리오자르기(블["시나리오"])) if "시나리오" in 본 else None
    낸["역산"] = dict(머("역산"), **_역산자르기(블["역산"])) if "역산" in 본 else None
    낸["끝"] = {k: dict(머(k), 글=_앞문단(블[k], 하나=(k == "신호"))) for k in ("신호", "자리") if k in 본}
    가정표 = _가정이름표(블록들(부["가정"]["줄"])) if "가정" in 부 else {}
    if "확인" in 부:                                         # 가정 일람은 이름만 싣고 번호는 「확인용 번호」 에 모았다
        for k, v in _가정이름표(블록들(부["확인"]["줄"])).items():
            가정표.setdefault(k, v)
    묶음 = ([(부["입력값"]["번호"], 블록들(부["입력값"]["줄"]))] if "입력값" in 부 else []) + \
        ([("%d절" % 본["Narrative"]["번호"], 블["Narrative"])] if "Narrative" in 본 else [])
    입력 = _입력값줄(묶음)
    절줄 = {}
    for x in 목:
        키 = None if x["부록"] else _설계키(x["제목"])
        if 키 and 키 not in 절줄:
            g = next((b["글"] for b in 블록들(x["줄"]) if b["꼴"] == "글" and _절줄꼴.match(b["글"])), None)
            if g:
                절줄[키] = {"글": next(x for x in _절줄꼴.match(g).groups() if x), "입력값": None, "곳": "%d절" % x["번호"]}
    구분들 = sorted({("%s" % g).strip() for g in ((격 or {}).get("잎") or []) if ("%s" % g).strip()}, key=len, reverse=True)
    시가정 = set()
    for t in ((낸["시나리오"] or {}).get("표") or []):
        if _머(t["표"])[:1] == ["가정"]:
            for r in t["표"].get("줄") or []:
                if r and r[0].strip():
                    시가정 |= _이름펴기(r[0], 구분들)
    지들 = _지렛대손잡이(격 or {}, 장부)
    낸["손잡이"] = _손잡이서사(격 or {}, 가정표, 입력, 절줄, 시가정, 지들)
    for 손키, x in 낸["손잡이"].items():                       # 합본 — 손잡이 카드가 설 본편 절(대상 가정의 절)
        x["절"] = 손잡이절((((격 or {}).get("손잡이") or {}).get(손키) or {}).get("대상") or [])
    지 = (장부 or {}).get("지렛대") or {}
    낸["지렛대"] = {"이름": 지.get("이름") or next((낸["손잡이"][k]["이름"] for k in 지들), None), "손잡이": 지들} if (지 or 지들) else None
    낸["결합지렛대"] = _결합지렛대(결, 장부)
    return 낸


def _범위css(css, 범=".ix"):
    """CSS 규칙마다 선택자를 범 안으로 가둔다(:root · html · body → 범 · :root[…] → :root[…] 범 · .wrap 은 뺀다). @media · @supports 안도 같게."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)

    def 선택자(sel):
        낸 = []
        for x in sel.split(","):
            x = x.strip()
            if not x or x == ".wrap":
                continue
            if x in ("html", "body", ":root"):
                낸.append(범)
            elif x.startswith(":root"):
                낸.append("%s %s" % (x, 범))
            elif x == "*":
                낸 += [범, 범 + " *"]
            else:
                낸.append("%s %s" % (범, x))
        return ",".join(dict.fromkeys(낸))

    def 덩이(t):
        o, k = [], 0
        while k < len(t):
            a = t.find("{", k)
            if a < 0:
                break
            머 = t[k:a].strip()
            깊, b = 1, a + 1
            while b < len(t) and 깊:
                깊 += 1 if t[b] == "{" else (-1 if t[b] == "}" else 0)
                b += 1
            몸 = t[a + 1:b - 1]
            if 머.startswith(("@media", "@supports")):
                o.append("%s{%s}" % (머, 덩이(몸)))
            elif 머.startswith("@"):
                o.append("%s{%s}" % (머, 몸))
            else:
                선 = 선택자(머)
                if 선:
                    o.append("%s{%s}" % (선, 몸))
            k = b
        return "".join(o)
    return 덩이(css)


def _틀나누기(단독):
    """단독 판 HTML → (css, {모듈: 조각}, 스크립트들). 조각은 틀의 `<!--ix:이름-->` 표지 사이."""
    m = re.search(r"<style>(.*?)</style>", 단독, re.S)
    css = m.group(1) if m else ""
    조각 = {k: v for k, v in _ix꼴.findall(단독)}
    i = 단독.find('<script type="application/json" id="레터데이터">')
    j = 단독.rfind("</body>")
    스 = 단독[i:j] if (i >= 0 and j > i) else ""
    return css, 조각, 스


def _머리3(t):
    return re.sub(r"<(/?)h2\b", r"<\1h3", t)


def _절끝자리(html, 키):
    """본편 HTML 에서 그 절(「## N. 앞말 …」 의 h2 id="sN")이 끝나는 자리(다음 h2 · 단 · 부록 앞). 없으면 None."""
    앞 = 절앞말.get(키)
    if not 앞:
        return None
    m = re.search(r'<h2 id="s\d+">\d+\. (?:%s|%s)' % (re.escape(앞), re.escape(용어.머리말(앞))), html)
    if not m:
        return None
    n = re.search(r'\n<h2 id="s\d+">|\n<div class="part"|\n</div><div class="wrap" id="appendix">', html[m.end():])
    return m.end() + n.start() if n else None


def 합본뺀글(html글):
    """합본 HTML 에서 끼운 것(.ix 조각 · 스타일 · 스크립트 · 표지)을 걷어 낸 글 — 바탕(바탕글)과 맞대는 데 쓴다."""
    s = html글.replace(합본표지 + "\n", "", 1)
    s = re.sub(r'<style class="ix-css">.*?</style>\n', "", s, count=1, flags=re.S)
    i = s.find('<div class="ix ix-hidden" hidden aria-hidden="true">')
    j = s.rfind("</body>")
    if 0 <= i < j:
        s = s[:i] + s[j:]
    s = re.sub(r'<details class="ix ix-mod ix-about">.*?</details>\n', "", s, count=1, flags=re.S)
    s = re.sub(r'\n<div class="ix ix-notes">.*?</div>(?=\n)', "", s, count=1, flags=re.S)
    while True:                                           # 절 끝에 끼운 모듈 — 짝 맞는 </div> 까지
        m = re.search(r'\n<div class="ix ix-mod[^"]*"[^>]*>', s)
        if not m:
            break
        깊, b = 1, m.end()
        while 깊:
            a1, a2 = s.find("<div", b), s.find("</div>", b)
            if a2 < 0:
                break
            if 0 <= a1 < a2:
                깊, b = 깊 + 1, a1 + 4
            else:
                깊, b = 깊 - 1, a2 + 6
        s = s[:m.start()] + s[b:]
    return s


def 데이터읽기(html글):
    m = _데이터꼴.search(html글)
    if not m:
        return None
    return json.loads(m.group(1))


def 보이는글(html글):
    """화면에 고정으로 박힌 글(스크립트 · 스타일 · 데이터 객체를 뺀 태그 밖 글)."""
    s = re.sub(r"<script\b.*?</script>", " ", html글, flags=re.S | re.I)
    s = re.sub(r"<style\b.*?</style>", " ", s, flags=re.S | re.I)
    s = re.sub(r"<!--.*?-->", " ", s, flags=re.S)
    s = re.sub(r"<[^>]+>", " ", s)
    return s


def _설계키(제목):
    앞 = 제목.split(" : ", 1)[0].strip()
    return next((k for k, v in 설계절머리.items() if 용어.머리말(앞) == 용어.머리말(v)), None)


def 블록들(줄들):
    """절 본문 줄 → 블록 목록. 글 · 표 · 목록 · 인용 · 그림(캡션만 — 그림은 본편) · 소제목(###). HTML 주석은 건너뛴다."""
    낸, 글, i = [], [], 0

    def 글닫기():
        if 글:
            낸.append({"꼴": "글", "글": " ".join(글).strip()})
            글.clear()
    while i < len(줄들):
        s = 줄들[i].strip()
        if not s:
            글닫기()
            i += 1
            continue
        if _그림표식.match(s):
            글닫기()
            i += 1
            continue
        if s.startswith("<!--"):
            글닫기()
            while i < len(줄들) and "-->" not in 줄들[i]:
                i += 1
            i += 1
            continue
        if s.startswith("### "):
            글닫기()
            낸.append({"꼴": "소제목", "글": s[4:].strip()})
            i += 1
            continue
        if _그림캡션.match(s):
            글닫기()
            낸.append({"꼴": "그림", "글": re.sub(r"\*\*", "", s)})
            i += 1
            continue
        if s.startswith("|"):
            글닫기()
            j = i
            while j < len(줄들) and 줄들[j].strip().startswith("|"):
                j += 1
            낸.append(_표읽기(줄들[i:j]))
            i = j
            continue
        if re.match(r"^(?:[-*]|\d+\.)\s+", s):
            글닫기()
            항 = []
            while i < len(줄들) and 줄들[i].strip():
                t = 줄들[i].strip()
                m = re.match(r"^(?:[-*]|\d+\.)\s+(.*)$", t)
                if m:
                    항.append(m.group(1))
                elif 항:
                    항[-1] += " " + t
                i += 1
            낸.append({"꼴": "목록", "항목": 항})
            continue
        if s.startswith(">"):
            글닫기()
            인 = []
            while i < len(줄들) and 줄들[i].strip().startswith(">"):
                인.append(줄들[i].strip().lstrip(">").strip())
                i += 1
            낸.append({"꼴": "인용", "글": " ".join(인)})
            continue
        글.append(s)
        i += 1
    글닫기()
    return 낸


def _요약(글):
    """절 머리의 한 줄 — 첫 문단의 첫 문장(그 문장이 짧으면 둘째 문장까지). 글은 본편 그대로(고치지 않고 자른다)."""
    문 = [s for s in re.split(r"(?<=[.!?])\s+", (글 or "").strip()) if s]
    if not 문:
        return ""
    return 문[0] if len(문[0]) >= 30 or len(문) == 1 else 문[0] + " " + 문[1]


def _앞말(제목):
    return ("%s" % 제목).split(" : ", 1)[0].strip()


def 절들(글):
    """본편 md → [{"번호", "제목", "부록", "줄"}] — 「## N. 제목」(본편) · 「# 부록」 아래 「## 부록 X. 제목」. 다른 「#」 · 「##」 줄은 절을 닫는다."""
    줄들 = 글.replace("\r\n", "\n").split("\n")
    머리, 부록 = [], False
    for k, x in enumerate(줄들):
        if x.startswith("# "):
            if x[2:].strip() == "부록":
                부록 = True
            머리.append((k, None, 부록))
        elif x.startswith("## "):
            머리.append((k, (_부록절꼴 if 부록 else _절머리꼴).match(x), 부록))
    낸 = []
    for n, (k, m, 부) in enumerate(머리):
        if not m:
            continue
        끝 = 머리[n + 1][0] if n + 1 < len(머리) else len(줄들)
        낸.append({"번호": ("부록 " + m.group(1)) if 부 else int(m.group(1)), "제목": m.group(2), "부록": 부, "줄": 줄들[k + 1:끝]})
    return 낸


def _머(b):
    return [("%s" % c).strip() for c in (b.get("머리") or [])]


def _결론자르기(블):
    """1절 블록 → [{"자리", "글"}] — 결론 다섯 줄(`레터궤적.결론자리` 차례 · 머리말을 담은 첫 문단 · 게이트 ⑯ 과 같은 찾기)."""
    import 레터궤적 as N                                   # noqa: PLC0415
    글들 = [b["글"] for b in 블 if b["꼴"] == "글"]
    낸 = []
    for 자리 in N.결론자리:
        머 = N.결론머리[자리]
        머 = (머,) if isinstance(머, str) else 머
        g = next((s for s in 글들 if any(m in s for m in 머)), None)
        if g:
            낸.append({"자리": 자리, "글": g})
    return 낸


def _시나리오자르기(블):
    """시나리오 절 블록 → {"머리": [글], "세계": {시: {"이름", "세계", "관측", "글": []}}, "표": [{"소제목", "설명", "표", "열", "전파"}]}."""
    머리, 세계, 표 = [], {}, []
    시, 닫힘, 앞글, 앞소 = None, False, None, None
    for b in 블:
        꼴 = b["꼴"]
        if 꼴 == "글":
            m = None if 닫힘 else _시머리꼴.match(b["글"])
            if m:
                시 = m.group(1)
                몸 = (m.group(3) or "").strip()
                세계[시] = {"이름": m.group(2), "세계": 몸.strip(), "관측": "", "글": []}
            elif 시:
                세계[시]["글"].append(b["글"])
            elif not 세계 and not 닫힘:
                머리.append(b["글"])
            앞글 = b["글"]
        elif 꼴 == "소제목":
            닫힘, 시, 앞소, 앞글 = True, None, b["글"], None
        elif 꼴 == "표":
            열 = _시열(_머(b))
            if 열["비관"] or 열["낙관"]:
                표.append({"소제목": 앞소, "설명": 앞글, "표": b, "열": 열, "전파": ("변동 원인" in _머(b) or "무엇이 밀었나" in _머(b))})
            시, 앞글 = None, None
    return {"머리": 머리, "세계": 세계, "표": 표}


def _역산자르기(블):
    """Reverse DCF 절 블록 → {"판정": [첫 문단], "분석": [「평가기준일 분석」 소절의 블록]}."""
    판정 = []
    for b in 블:
        if b["꼴"] == "소제목":
            break
        if b["꼴"] == "글":
            판정 = [b["글"]]
            break
    분석, 안 = [], False
    for b in 블:
        if b["꼴"] == "소제목":
            안 = b["글"].strip().startswith("평가기준일 분석")
            continue
        if 안:
            분석.append(b)
    return {"판정": 판정, "분석": 분석}


def _앞문단(블, 하나=False):
    낸 = []
    for b in 블:
        if b["꼴"] == "소제목":
            break
        if b["꼴"] == "글":
            낸.append(b["글"])
            if 하나:
                break
    return 낸


def _가정이름표(블):
    """부록 「가정 일람」 블록 → {번호: {"이름", "절"}} — 첫 칸이 「A-030」 꼴인 줄(앞 0 을 걷는다) · 절은 그 표 위 소제목(`레터._부록A절`)."""
    낸, 소 = {}, None
    for b in 블:
        if b["꼴"] == "소제목":
            소 = b["글"].strip()
            continue
        if b["꼴"] != "표":
            continue
        for r in b.get("줄") or []:
            m = re.match(r"^A-0*(\d+)$", (r[0] if r else "").strip())
            if m and len(r) > 1 and r[1].strip():
                곳 = (r[2] if len(r) > 2 else "").strip()          # 「확인용 번호」 표의 「실린 곳」(부록 A · 매출) — 옛 가정 일람 표는 소제목
                소2 = 곳.split(" · ", 1)[1] if 곳.startswith("부록 A · ") else 소
                낸.setdefault(m.group(1), {"이름": r[1].strip(), "절": 부록A절키.get(소2) or 부록A절말.get(용어.머리말(소2 or ""))})
    return 낸


def _입력값줄(묶음):
    """[(곳, 블록들)] → [{"Narrative", "입력값", "곳"}] — 머리가 「Narrative | 입력값 | …」 인 표의 줄(같은 줄은 한 번)."""
    낸, 본 = [], set()
    for 곳, 블 in 묶음:
        for b in 블:
            머 = _머(b) if b["꼴"] == "표" else []
            if len(머) < 2 or 용어.머리말(머[0]) != 용어.머리말("Narrative") or 머[1] != "입력값":   # 표 머리는 쉬운 말 변환 뒤 「이야기」 다 — 같은 말로 견준다
                continue
            for r in b.get("줄") or []:
                if len(r) < 2 or not r[0].strip() or not r[1].strip():
                    continue
                키 = (r[0].strip(), r[1].strip())
                if 키 not in 본:
                    본.add(키)
                    낸.append({"Narrative": 키[0], "입력값": 키[1], "곳": 곳})
    return 낸


def _이름펴기(이름, 구분들):
    """가정 이름 → 견줄 이름 모음. 「NAND · 범용 DRAM 정상 수준 …」 처럼 매출 구분 이름만 다른 가정을 묶은 이름(`레터궤적.이름묶기`)은
    구분마다의 이름으로 풀고, 「, 」 로 이은 이름은 나눈다. 끝의 기호 괄호(「(RONIC)」 · 「(g)」)는 걷고 견준다."""
    낸 = set()
    for 조각 in [이름] + ("%s" % 이름).split(", "):
        조각 = (조각 or "").strip()
        if not 조각:
            continue
        낸.add(_이름꼴(조각))
        앞, 남 = [], 조각
        while True:
            g = next((g for g in 구분들 if 남.startswith(g + " ")), None)
            if not g:
                break
            앞.append(g)
            남 = 남[len(g):]
            if 남.startswith(" · "):
                남 = 남[3:]
                continue
            남 = 남[1:]
            break
        if 앞 and 남:
            낸 |= {_이름꼴("%s %s" % (g, 남)) for g in 앞}
    return 낸


def _손잡이서사(격, 가정표, 입력, 절줄, 시가정, 지렛대들):
    """격자 손잡이 → {키: {"이름", "서사": [{"글", "입력값", "곳"}], "근거", "대상말", "지렛대", "시나리오"}}."""
    구분들 = sorted({("%s" % g).strip() for g in (격.get("잎") or []) if ("%s" % g).strip()}, key=len, reverse=True)
    낸 = {}
    for k, h in (격.get("손잡이") or {}).items():
        대상 = ["%s" % t for t in h.get("대상") or []]
        번 = [t.replace("A-", "") for t in 대상 if t.replace("A-", "").isdigit()]
        개별 = [가정표[b]["이름"] for b in 번 if b in 가정표]
        wacc = bool(대상) and all(t.startswith("WACC") for t in 대상)
        if wacc:
            # 본편 · 부록 표는 WACC 를 용어표 우리말(「할인율」)로 적는다. 손잡이 이름(「WACC」)과 둘 다로 견준다
            우 = (용어.항목("WACC") or {}).get("우리말")
            개별 = ["WACC"] + ([우] if 우 else [])
        이름 = ("%s" % (h.get("이름") or "")).strip()
        if not 이름 or _번호꼴.search(이름):
            이름 = " · ".join(dict.fromkeys(개별)) or _번호꼴.sub("", 이름).strip(" ·")
        견줄 = set()
        for n in 개별 + [이름]:
            견줄 |= _이름펴기(n, 구분들)
        서 = [{"글": r["Narrative"], "입력값": r["입력값"], "곳": r["곳"]} for r in 입력 if _이름펴기(r["입력값"], 구분들) & 견줄]
        직접 = bool(서)
        if not 서:
            절키 = "할인율" if wacc else next((가정표[b]["절"] for b in 번 if b in 가정표 and 가정표[b].get("절")), None) \
                or (엔진손잡이절.get(대상[0]) if 대상 else None)
            if 절키 and 절줄.get(절키):
                서 = [dict(절줄[절키])]
            elif 절키:                                         # 1.1.15 — 추정 블록(레터 v27 6단계)에는 「가정에 반영한 Narrative는」 줄이 없다 —
                절말 = set()                                   # 그 절의 가정으로 간 Narrative 문장(부록 「Narrative와 입력값 전체」 · Narrative 절 표)
                for v in 가정표.values():
                    if v.get("절") == 절키:
                        절말 |= _이름펴기(v.get("이름") or "", 구분들)
                서 = [{"글": r["Narrative"], "입력값": r["입력값"], "곳": r["곳"]} for r in 입력 if _이름펴기(r["입력값"], 구분들) & 절말][:2]
        말 = {}
        for t in 대상:
            v = ("%s" % ((h.get("대상이름") or {}).get(t) or "")).strip()
            b = t.replace("A-", "")
            말[t] = v if (v and not _번호꼴.search(v)) else ((가정표.get(b) or {}).get("이름") or "")
        빈구성원 = []                                         # 묶음 손잡이(매출 구분만 다른 가정 여럿을 한 이름으로 — `레터궤적.이름묶기`) — 구성원마다 이어진 Narrative 가 있어야 한다
        펴짐 = _이름펴기(이름, 구분들) - {_이름꼴(이름)}
        구성원 = [n for n in dict.fromkeys(말.values()) if n and _이름꼴(n) in 펴짐]
        if 직접 and len(구성원) > 1:
            빈구성원 = [n for n in 구성원 if not any(_이름펴기(r["입력값"], 구분들) & _이름펴기(n, 구분들) for r in 입력)]
        낸[k] = {"이름": 이름, "서사": 서, "빈구성원": 빈구성원, "근거": _근거글(h), "대상말": 말, "지렛대": k in 지렛대들,
                "시나리오": h.get("꼴") in ("시나리오축", "시나리오보간") or bool(견줄 & 시가정)}
    return 낸


def _지렛대손잡이(격, 장부):
    """장부 「지렛대」(값을 가르는 가정 — `레터궤적.지렛대`)를 덮는 격자 손잡이 키들. 장부가 없으면 격자의 「지렛대」 손잡이."""
    지 = (장부 or {}).get("지렛대") or {}
    번 = {"%s" % b for b in 지.get("번호들") or 지.get("대상") or []}
    W = any(b.startswith("WACC") for b in 번)
    번 = {b for b in 번 if b.isdigit()}
    낸 = []
    for k, h in (격.get("손잡이") or {}).items():
        hd = {"%s" % x for x in h.get("대상") or []}
        if k == "지렛대" or (번 and 번 <= hd) or (W and any(x.startswith("WACC") for x in hd)):
            낸.append(k)
    return 낸


def _결합지렛대(결, 장부):
    """결합 민감도 손잡이에 값을 가르는 가정이 들었나 → {"이름", "포함": True · "일부" · False} · 재료가 없으면 None."""
    지 = (장부 or {}).get("지렛대") or {}
    if not 지 or not isinstance(결, dict) or not 결.get("손잡이"):
        return None
    목 = {"%s" % b for b in 지.get("번호들") or 지.get("대상") or []}
    목 = {("WACC" if b.startswith("WACC") else b) for b in 목 if b.isdigit() or b.startswith("WACC")}
    덮 = set()
    for h in 결["손잡이"]:
        hd = {"%s" % x for x in ((h.get("대상") or []) if isinstance(h, dict) else [])}
        덮 |= 목 & hd
        if "WACC" in 목 and any(x.startswith("WACC") for x in hd):
            덮.add("WACC")
    if not 목:
        이름들 = set(지.get("이름들") or [지.get("이름")])
        포함 = any(isinstance(h, dict) and h.get("이름") in 이름들 for h in 결["손잡이"])
    else:
        포함 = True if 덮 >= 목 else ("일부" if 덮 else False)
    return {"이름": 지.get("이름"), "포함": 포함}


def _결합포함(결):
    """결합 민감도의 손잡이에 할인율(WACC) · 영구성장률이 들어 있나 — 캡션이 「포함」 · 「고정」 을 데이터에서 읽는다."""
    def 글(h):
        return " ".join(["%s" % (h.get("이름") or "")] + ["%s" % t for t in (h.get("대상") or [])] + ["%s" % (h.get("키") or "")])
    손 = [글(h) for h in (결.get("손잡이") or []) if isinstance(h, dict)]
    할 = bool(결.get("할인율포함")) or any(("WACC" in t or "할인율" in t) for t in 손)
    g = bool(결.get("영구성장률포함")) or any(("영구성장률" in t or re.search(r"(^|\s)g($|\s)", t)) for t in 손)
    return {"할인율": 할, "영구성장률": g}


def 손잡이절(대상):
    """손잡이 대상(가정 번호 · WACC.구간) → 그 가정의 본편 절 키(레터궤적.절가정) — 여럿이면 처음 것. 모르면 None."""
    import importlib                                     # noqa: PLC0415
    이 = importlib.import_module("레터궤적")
    for t in 대상 or []:
        t = "%s" % t
        if t.startswith("WACC"):
            return "할인율"
        if t.isdigit():
            try:
                k = 이.절가정(t)
            except Exception:                            # noqa: BLE001
                k = None
            if k:
                return k
    return None


def _표읽기(줄들):
    """마크다운 표 줄들 → {"머리", "정렬", "줄"}. 둘째 줄이 구분 줄이 아니면 머리 없이 전부 줄."""
    칸 = [[c.strip() for c in x.strip().strip("|").split("|")] for x in 줄들]
    if len(칸) >= 2 and all(re.match(r"^:?-{2,}:?$", c or "--") for c in 칸[1]):
        정렬 = ["r" if c.endswith(":") and not c.startswith(":") else "c" if c.startswith(":") and c.endswith(":") else "l" for c in 칸[1]]
        return {"꼴": "표", "머리": 칸[0], "정렬": 정렬, "줄": 칸[2:]}
    return {"꼴": "표", "머리": [], "정렬": [], "줄": 칸}


def _시열(머):
    """표 머리 → {"공통", "기준", "비관", "낙관": [열 번호]} — 시나리오 이름이 든 열(「비관 − 기준」 은 비관 열 · 「기준 대비」 는 기준 열)."""
    열 = {"공통": [], "기준": [], "비관": [], "낙관": []}
    for i, c in enumerate(머):
        열["비관" if "비관" in c else "낙관" if "낙관" in c else "기준" if c.startswith("기준") else "공통"].append(i)
    return 열


def _이름꼴(s):
    s = re.sub(r"\s+", " ", ("%s" % s).strip())
    while True:
        t = _기호괄호끝.sub("", s).strip()
        if t == s:
            return s
        s = t


def _근거글(h):
    """격자 손잡이의 근거 출처 글 — 화면에 낼 수 있을 때만(내부 번호 · 내부어 · 비유어 · 파일 이름 · 코드 표지가 없을 때). 아니면 None(화면은 근거 범위만 적는다)."""
    g = ("%s" % (h.get("근거출처") or "")).strip()
    if not g or not h.get("근거범위") or _문체걸림(g) or re.search(r"`|\.py\b|\.json\b|_raw", g) or any(w in 용어.권유어밖(g) for w in 금지어):
        return None
    return g


def _문체걸림(글):
    """화면 글 하나 → 걸린 말(내부 번호 「A-182」 · 번호식 이름 · 내부어 · 비유어). 목록은 레터 원고 검수와 같다(`레터.번호식이름` · `내부어` · `비유어`)."""
    import 레터 as L                                         # noqa: PLC0415
    글 = "%s" % (글 or "")
    낸 = []
    m = _번호꼴.search(글)
    if m:
        낸.append("내부 번호 「%s」" % m.group(0))
    for 패, 이름 in L.번호식이름:
        m = re.search(패, 글)
        if m:
            낸.append("%s 「%s」" % (이름, m.group(0)))
    for 말 in L.내부어:
        m = re.search(말, 글)
        if m:
            낸.append("내부어 「%s」" % m.group(0))
    for 말 in L.비유어:
        if 말 in 글:
            낸.append("비유어 「%s」" % 말)
    for 패, 이름 in L.옛말:
        if re.search(패, 글):
            낸.append("옛말 「%s」" % 이름)
    return 낸

def main():
    ap = argparse.ArgumentParser(allow_abbrev=False, description="레터(마크다운)를 HTML 한 장으로")
    ap.add_argument("마크다운")
    ap.add_argument("-o", "--출력", default=None)
    ap.add_argument("--제목", default=None)
    ap.add_argument("--견본", action="store_true")
    a = ap.parse_args()
    원문 = io.open(a.마크다운, encoding="utf-8").read()
    출 = a.출력 or (os.path.splitext(a.마크다운)[0] + ".html")
    글 = 문서(원문, a.제목, 견본=a.견본 or ("\n> 견본 —" in 원문))
    io.open(출, "w", encoding="utf-8").write(글)
    sys.stdout.reconfigure(encoding="utf-8")
    print("HTML 로 냈다: %s (%d자)" % (os.path.basename(출), len(글)))


if __name__ == "__main__":
    main()
