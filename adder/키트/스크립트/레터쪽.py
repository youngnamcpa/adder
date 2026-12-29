# -*- coding: utf-8 -*-
"""레터 쪽 틀. 게이트를 지난 레터(마크다운)와 레터 장부로 A4 쪽 HTML 과 PDF 를 낸다.

    python -X utf8 스크립트/레터쪽.py <평가폴더> [--검사] [--쪽그림 1,3]

계산하지 않는다. 글은 게이트를 지난 레터 그대로 블록 단위로 옮기고, 1쪽 요약 상자 · 작은 그림 · 핵심 숫자는 장부 키의 글만 쓴다.
네 걸음
  1 재기: 모든 블록을 펼친 HTML 을 크롬(헤드리스)이 그리고, 블록 · 표 행 높이와 그림 글자 크기를 잰다(`자산/레터쪽.js`)
  2 배치: 본편 쪽 수 상한은 없다(1.4.0). 문단은 모두 본편에 두고, 절 상한(`레터쪽설정.json`)이 있는 절만 그 몫을 넘는 표 · 그림을 순위 차례로 부록에 보낸다.
    들어가지 않는 블록은 부록 「본편에서 옮긴 글」 로 원래 차례대로 간다. 안내는 본편 맨 앞에 한 번만 적는다. 그림이 다음 쪽으로 넘어가면 뒤 문단을 당겨 쪽 아래를 채운다
  3 칸 검사: 같은 크롬으로 최종 쪽 HTML 의 칸 넘침 · 빈 필수 칸 · 그림 글자 · 겹침 · 굵기 · 글꼴을 잰다
  4 PDF 찍기와 다시 읽기: 크롬 `--print-to-pdf` 뒤 PyMuPDF 로 쪽 수 · 쪽 크기 · 쪽 글자(HTML 과 차례까지) ·
    낱말 자리(잎 칸 안) · PDF 글꼴(키트 글꼴만 · Type3 0) · 로컬 경로를 본다
기본 길(1.3.1 L1 카드 4 · 사람 결정 「PDF 말고 HTML · 그래픽은 화면에서」): PDF 를 찍지 않는다. 1 ~ 3 걸음(재기 · 배치 · 칸 검사)을 HTML 로
  돌고 걸림이 0 이면 레터 HTML(`레터_<회사>.html`) 한 장을 새로 짓는다. 화면에서도 A4 쪽 틀이 세로로 이어지고(좁은 화면은 쪽을 줄인다),
  절 끝 쪽 뒤에 화면 쪽(인쇄에는 빠짐)이 끼어 움직이는 그림 다섯(`자산/레터그림판.js` · 장부 「그림」 칸의 키와 글)과
  게이트가 맞댄 움직이는 모듈(게이트 HTML 에서 떼어 그대로)이 든다. 부록 쪽은 맨 끝 단추로 편다. 인쇄는 A4 쪽만 나온다.
  게이트가 낸 HTML 은 `_raw/레터쪽/게이트바탕.html` 로 두고 sha256 을 게이트 기록 html_sha256 과 맞댄다(다르면 멈춘다).
  지은 HTML 은 다시 검사한다: 데이터 객체 = 게이트 바탕 · 외부 요청(CDN) 0 · 로컬 경로 0 · id 겹침 0 · 금지어 0 ·
  화면 쪽 글과 그림판 글(모든 시나리오 · 탭을 돌린 글)의 숫자 = 장부 글 · 1280px · 390px 화면 넘침과 빈 그림 0 · 부록을 편 쪽 검사 걸림 0.
  중간 쪽 HTML 은 `_raw/레터쪽/쪽.html` · `부록.html` 로 옮긴다.
`--PDF` (레터 뒤 질문에 「예」 일 때): 4 걸음까지 돌아 레터_<회사>.pdf · 레터_<회사>_부록.pdf(별권)를 내고, 지은 레터 HTML 을
  인쇄한 쪽 수와 글이 두 PDF 를 이은 것과 같은지 맞댄다. pymupdf 가 있어야 한다(없으면 설치 줄을 찍고 멈춘다).
나오는 것(평가 폴더): 레터_<회사>.html · 레터글꼴/(글꼴 두 벌과 OFL.txt) · _raw/레터쪽/배치.json · 검사.json · 최종.json ·
  게이트바탕.html · 쪽.html · 부록.html, `--PDF` 면 더해 레터_<회사>.pdf · 레터_<회사>_부록.pdf
글꼴은 키트에 실은 Noto Sans KR 정적판 400 · 700 두 벌만 쓴다(`자산/글꼴/`, SIL Open Font License 1.1, OFL.txt 같이).
PDF 를 낼 때만 pymupdf 가 있어야 한다(키트에 싣지 않는다 · 키트 가상환경 설치 줄). 브라우저가 없으면 쪽 틀을 잴 수 없어
레터 HTML 을 고치지 않고 종료코드 1 과 까닭 한 줄을 찍는다. `ADDER_브라우저` 를 주면 그 경로만 쓴다(없는 경로면 브라우저 없음).
종료코드: 0 검사 걸림 0 · 1 걸림 있음 · 브라우저 없음 · PDF 를 내지 못함 · 2 입력 오류(레터 · 장부 없음 · 게이트 미통과)
"""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import os
import pathlib
import re
import shutil
import struct
import subprocess
import sys

여기 = os.path.dirname(os.path.abspath(__file__))
if 여기 not in sys.path:
    sys.path.insert(0, 여기)

자산 = os.path.join(여기, "자산")
글꼴폴더 = os.path.join(자산, "글꼴")
글꼴파일 = (("NotoSansKR-Regular.ttf", 400), ("NotoSansKR-Bold.ttf", 700))
글꼴라이선스 = "OFL.txt"
글꼴이름 = "ADDER Noto Sans KR"
글꼴PS = "NotoSansKR"
출력글꼴 = "레터글꼴"
OFL문구 = "SIL Open Font License, Version 1.1"
MM_PT = 72 / 25.4


def _읽기json(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


설정 = _읽기json(os.path.join(여기, "레터쪽설정.json"))
고정 = _읽기json(os.path.join(여기, "레터쪽고정문.json"))
G = 고정["글"]


def e(s):
    return html.escape(str(s), quote=True)


# ── 글꼴 ─────────────────────────────────────────────────────────────

def 글꼴표(경로):
    """sfnt 표 머리를 직접 읽는다(fontTools 없이). 돌려줌: {"표": [표 이름], "이름": {name ID: 글}}."""
    with open(경로, "rb") as f:
        b = f.read()
    if b[:4] not in (b"\x00\x01\x00\x00", b"OTTO", b"true"):
        raise ValueError("글꼴 파일이 아니다: %s" % os.path.basename(경로))
    n = struct.unpack(">H", b[4:6])[0]
    표 = {}
    for i in range(n):
        t, _cs, off, ln = struct.unpack(">4sIII", b[12 + 16 * i:28 + 16 * i])
        표[t.decode("latin-1")] = (off, ln)
    이름 = {}
    if "name" in 표:
        off = 표["name"][0]
        _fmt, cnt, soff = struct.unpack(">HHH", b[off:off + 6])
        for j in range(cnt):
            pid, eid, lid, nid, ln, o = struct.unpack(">HHHHHH", b[off + 6 + 12 * j:off + 18 + 12 * j])
            raw = b[off + soff + o:off + soff + o + ln]
            if pid == 3 and eid in (1, 10) and lid == 0x409:
                이름[nid] = raw.decode("utf-16-be", "replace")
            elif pid == 1 and eid == 0 and lid == 0 and nid not in 이름:
                이름[nid] = raw.decode("mac_roman", "replace")
    return {"표": sorted(표), "이름": 이름}


def 글꼴점검(폴더=글꼴폴더):
    """키트 글꼴 확인. 돌려줌: 걸린 까닭 목록. name ID 13 에 OFL 1.1 · fvar 표 없음(정적판) · OFL.txt 저작권 줄 = name ID 0."""
    걸 = []
    라 = os.path.join(폴더, 글꼴라이선스)
    if not os.path.isfile(라):
        걸.append("글꼴 라이선스 파일 없음: %s" % 글꼴라이선스)
        첫줄 = ""
    else:
        with open(라, encoding="utf-8") as f:
            첫줄 = f.readline().strip()
    for 파일, _굵기 in 글꼴파일:
        p = os.path.join(폴더, 파일)
        if not os.path.isfile(p):
            걸.append("글꼴 파일 없음: %s" % 파일)
            continue
        try:
            t = 글꼴표(p)
        except (OSError, ValueError, struct.error) as x:
            걸.append("글꼴을 읽지 못함: %s (%s)" % (파일, x))
            continue
        if OFL문구 not in (t["이름"].get(13) or ""):
            걸.append("name ID 13 에 OFL 1.1 이 없음: %s" % 파일)
        if "fvar" in t["표"]:
            걸.append("가변 글꼴(fvar 표 있음): %s" % 파일)
        if 첫줄 and _저작권(첫줄) != _저작권(t["이름"].get(0) or ""):
            걸.append("OFL.txt 저작권 줄과 name ID 0 이 다름: %s" % 파일)
    return 걸


def _저작권(t):
    """저작권 줄 맞대기: 머리 표기(Copyright · (c) · ©)와 끝 마침표만 걷는다."""
    t = re.sub(r"^\s*(?:copyright|\(c\)|©)\s*", "", t.strip(), flags=re.I)
    return re.sub(r"\s+", " ", t).rstrip(". ")


def 글꼴펴기(출력):
    """출력 폴더 곁에 글꼴 두 벌과 OFL.txt 를 둔다(쪽 HTML 이 상대 경로로 읽는다)."""
    곳 = os.path.join(출력, 출력글꼴)
    os.makedirs(곳, exist_ok=True)
    for 파일 in [x for x, _ in 글꼴파일] + [글꼴라이선스]:
        a, b = os.path.join(글꼴폴더, 파일), os.path.join(곳, 파일)
        if not os.path.isfile(b) or _해시(a) != _해시(b):
            shutil.copyfile(a, b)


def _해시(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def 글꼴css():
    return "".join('@font-face{font-family:"%s";src:url("%s/%s") format("truetype");font-weight:%d;font-style:normal}\n'
                   % (글꼴이름, 출력글꼴, 파일, 굵기) for 파일, 굵기 in 글꼴파일)


# ── 장부 ─────────────────────────────────────────────────────────────

class 장부:
    def __init__(self, d):
        self.원 = d
        self.표 = {}
        for x in d.get("숫자") or []:
            self.표.setdefault((x.get("키"), x.get("꼴")), x)
        self.쓴 = set()
        self.빈 = []

    def _꼴들(self, 꼴):
        return 설정["꼴차례"].get(꼴, [꼴]) if 꼴 else [None]

    def 찾기(self, 키, 꼴=None):
        for k in self._꼴들(꼴):
            x = self.표.get((키, k))
            if x is not None:
                return x
        if 꼴 is None:
            for (kk, _k), x in sorted(self.표.items(), key=lambda t: (t[0][0], str(t[0][1]))):
                if kk == 키:
                    return x
        return None

    def 글(self, 키, 꼴=None, 조용=False):
        """장부 글. 없으면 None. 조용이 거짓이면(필수 칸) 빈 키로 적는다."""
        x = self.찾기(키, 꼴)
        if x is None or x.get("글") in (None, ""):
            if not 조용:
                self.빈.append("%s|%s" % (키, 꼴))
            return None
        self.쓴.add("%s|%s" % (키, x.get("꼴")))
        return x["글"]

    def 값(self, 키, 꼴=None):
        x = self.찾기(키, 꼴)
        v = None if x is None else x.get("값")
        return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None

    def 있나(self, 키):
        return any(k == 키 for k, _ in self.표)


def 매출해들(장):
    """장부의 매출 키에서 회계연도 막대를 세운다. 돌려줌: [(해, 값, 실적만인가, FY키 또는 None)]. 연도는 키의 기간 표기에서만 읽는다."""
    머 = 설정["장부키"]["매출"].split("{기간}")[0]
    해 = {}
    for (키, _꼴), x in sorted(장.표.items(), key=lambda t: (t[0][0], str(t[0][1]))):
        if not 키.startswith(머) or not isinstance(x.get("값"), (int, float)):
            continue
        p = 키[len(머):]
        m = re.match(r"^FY(\d{4})([AE])$", p)
        if m:
            d = 해.setdefault(int(m.group(1)), {"fy": None, "조각": {}})
            d["fy"] = (키, x["값"], m.group(2))
            continue
        m = re.match(r"^\d[QM](\d{2})([AE])$", p)
        if m:
            d = 해.setdefault(2000 + int(m.group(1)), {"fy": None, "조각": {}})
            d["조각"][키] = (x["값"], m.group(2))
    낸 = []
    for y in sorted(해):
        d = 해[y]
        if d["fy"]:
            키, v, ae = d["fy"]
            낸.append((y, v, ae == "A", 키))
        elif d["조각"]:
            v = sum(a for a, _ in d["조각"].values())
            낸.append((y, v, all(b == "A" for _, b in d["조각"].values()), None))
    return 낸


def 기간자리(장):
    해들 = 매출해들(장)
    추정 = [(y, k) for y, _v, a, k in 해들 if not a and k]
    실적 = [(y, k) for y, _v, a, k in 해들 if a and k]
    자 = {}
    if 추정:
        자.update({"첫추정": 추정[0][1].rsplit(":", 1)[1], "해": str(추정[0][0]), "끝추정": 추정[-1][1].rsplit(":", 1)[1], "끝해": str(추정[-1][0])})
    if 실적:
        자.update({"끝실적": 실적[-1][1].rsplit(":", 1)[1], "끝실적해": str(실적[-1][0])})
    return 자


# ── 마크다운 읽기 ─────────────────────────────────────────────────────

def 문서나누기(md):
    줄 = md.replace("\r\n", "\n").split("\n")
    낸 = {"삼분": [], "절": [], "부록머리": [], "부록": []}
    i, 지금, 곳 = 0, None, None
    for l in 줄:
        s = l.strip()
        if re.match(r"^# 본편\s*$", s):
            곳, 지금 = "본편머리", None
            continue
        if re.match(r"^# 부록\s*$", s):
            곳, 지금 = "부록머리", None
            continue
        if s.startswith("## "):
            제 = s[3:].strip()
            if 제 == "3분 레터":
                곳, 지금 = "삼분", None
                continue
            m = re.match(r"^(\d+)\.\s+(.+)$", 제)
            if m and 곳 in ("본편머리", "절", "삼분"):
                지금 = {"번": m.group(1), "제목": m.group(2).strip(), "줄": []}
                낸["절"].append(지금)
                곳 = "절"
                continue
            if 곳 in ("부록머리", "부록"):
                지금 = {"번": "", "제목": 제, "줄": []}
                낸["부록"].append(지금)
                곳 = "부록"
                continue
        if 곳 == "삼분":
            낸["삼분"].append(l)
        elif 곳 in ("절", "부록") and 지금 is not None:
            지금["줄"].append(l)
        elif 곳 == "부록머리":
            낸["부록머리"].append(l)
        i += 1
    return 낸


_표줄 = re.compile(r"^\|.*\|\s*$")
_정렬줄 = re.compile(r"^\|[\s\-:|]+\|\s*$")


def _칸들(l):
    return [c.strip() for c in l.strip().strip("|").split("|")]


def _표읽기(줄, i):
    """i 에서 시작하는 마크다운 표 하나. 돌려줌: ((머리, 정렬, 행들), 다음 i) 또는 (None, i)."""
    if i + 1 < len(줄) and _표줄.match(줄[i].strip()) and _정렬줄.match(줄[i + 1].strip()):
        머, 정 = _칸들(줄[i]), _칸들(줄[i + 1])
        j = i + 2
        행 = []
        while j < len(줄) and _표줄.match(줄[j].strip()):
            행.append(_칸들(줄[j]))
            j += 1
        return (머, 정, 행), j
    return None, i


def 블록나누기(줄, 머리):
    """절 본문 줄. 돌려줌: 블록 목록. 블록 = 문단 · 목록 · 인용 · 표(굵은 제목 줄 포함) · 그림(표지 + 제목 + 값 표) · 소제목(홀로)."""
    블 = []
    고지 = 합본 = False
    소제 = None          # 다음 블록에 붙일 ### 제목
    맥락 = ""
    i = 0

    def 넣기(d):
        nonlocal 소제
        d.update({"고지": 고지, "합본": 합본, "맥락": 맥락, "소제목": 소제})
        소제 = None
        블.append(d)

    while i < len(줄):
        s = 줄[i].strip()
        if not s:
            i += 1
            continue
        if s.startswith("<!--"):
            m = re.match(r"^<!--\s*그림:(\S+?)(?:\s*·\s*모션:\S+)?\s*-->$", s)
            if m:
                i += 1
                while i < len(줄) and not 줄[i].strip():
                    i += 1
                제목 = ""
                if i < len(줄) and 줄[i].strip() and not _표줄.match(줄[i].strip()):
                    제목 = 줄[i].strip()
                    i += 1
                표들 = []
                while True:
                    j = i
                    while j < len(줄) and not 줄[j].strip():
                        j += 1
                    t, j2 = _표읽기(줄, j)
                    if not t:
                        break
                    표들.append(t)
                    i = j2
                넣기({"종류": "그림", "그림종류": m.group(1), "제목": 제목, "표들": 표들})
                continue
            if re.match(r"^<!--\s*고지\s*-->$", s):
                고지 = True
            elif re.match(r"^<!--\s*/고지\s*-->$", s):
                고지 = False
            elif re.match(r"^<!--\s*합본:", s):
                합본 = True
            elif re.match(r"^<!--\s*/합본", s):
                합본 = False
            i += 1
            continue
        if s.startswith("### "):
            if 소제 is not None:
                넣기({"종류": "소제목", "글": 소제})
            소제 = s[4:].strip()
            맥락 = 소제
            i += 1
            continue
        t, j = _표읽기(줄, i)
        if t:
            넣기({"종류": "표", "제목": "", "표들": [t]})
            i = j
            continue
        if re.match(r"^\*\*[^*]+\*\*\s*$", s) or re.match(r"^\*\*표\s", s):
            k = i + 1
            while k < len(줄) and not 줄[k].strip():
                k += 1
            t, j = _표읽기(줄, k)
            if t:
                넣기({"종류": "표", "제목": s, "표들": [t]})
                i = j
                continue
        if s.startswith("- "):
            항 = []
            while i < len(줄) and 줄[i].strip().startswith("- "):
                항.append(줄[i].strip()[2:])
                i += 1
            넣기({"종류": "목록", "항": 항})
            continue
        if s.startswith(">"):
            항 = []
            while i < len(줄) and 줄[i].strip().startswith(">"):
                t2 = 줄[i].strip().lstrip(">").strip()
                if t2:
                    항.append(t2)
                i += 1
            넣기({"종류": "인용", "항": 항})
            continue
        문 = [s]
        i += 1
        while i < len(줄) and 줄[i].strip() and not re.match(r"^(#{1,3}\s|\||>|- |<!--)", 줄[i].strip()):
            문.append(줄[i].strip())
            i += 1
        넣기({"종류": "문단", "글": " ".join(문)})
    if 소제 is not None:
        넣기({"종류": "소제목", "글": 소제})
    for k, b in enumerate(블, 1):
        b["id"] = "%s-%02d" % (머리, k)
    return 블


# ── 블록 HTML ────────────────────────────────────────────────────────

def 인라인(t):
    t = re.sub(r"\[([^\]]+)\]\((?:#|[^)\s]*\.html)[^)]*\)", r"\1", t)
    t = e(t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = t.replace("&lt;br&gt;", "<br>")
    return t


_수꼴 = re.compile(r"^[\s\d.,%()+\-−~·/:×배조억만천원달러년월일명주개분기약pP]+$")


def _수칸(t):
    t2 = re.sub(r"\*", "", t).strip()
    return t2 in ("-", "−") or (bool(re.search(r"\d", t2)) and len(t2) <= 26 and bool(_수꼴.match(t2)))


빈칸글 = ("", "-", "\u2014", "\u2212")


def 표조각나누기(머, 정, 행):
    """열이 상한을 넘으면 앞쪽 이름 열을 되풀이해 열을 나눈다. 돌려줌: [(머, 정, 행)]."""
    상한 = 설정["표열상한"]
    if len(머) <= 상한:
        return [(머, 정, 행)]
    이름열 = 0
    while 이름열 < min(2, len(정)) and not 정[이름열].strip().endswith(":") and 이름열 < len(머) - 1:
        이름열 += 1
    이름열 = max(1, 이름열)
    몫 = 상한 - 이름열
    낸 = []
    for a in range(이름열, len(머), 몫):
        cols = list(range(이름열)) + list(range(a, min(a + 몫, len(머))))
        줄들 = [[r[c] if c < len(r) else "" for c in cols] for r in 행]
        if a > 이름열:                                        # 이어지는 조각은 값이 있는 행만 둔다. 이름뿐인 행을 되풀이하면 같은 표가 한 번 더 선다
            줄들 = [r for r in 줄들 if any(re.sub(r"\*", "", c).strip() not in 빈칸글 for c in r[이름열:])]
            if not 줄들:
                continue
        낸.append(([머[c] for c in cols], [정[c] if c < len(정) else "---" for c in cols], 줄들))
    return 낸


def 표html(머, 정, 행, 넓음, 범위=None, 머리줄=True, 열=None):
    오른 = [(정[i].strip().endswith(":") if i < len(정) else False) for i in range(len(머))]
    s = ['<table class="표%s%s">' % (" 넓은표" if 넓음 else "", " 고정" if 열 else "")]
    if 열 and len(열) == len(머) and sum(열) > 0:             # 재기에서 잰 열 폭(행을 나눠도 행 높이가 그대로)
        s.append("<colgroup>%s</colgroup>" % "".join('<col style="width:%.3f%%">' % (w / sum(열) * 100) for w in 열))
    if 머리줄:
        s.append("<thead><tr>" + "".join('<th%s>%s</th>' % (' class="r"' if 오른[i] else "", 인라인(c)) for i, c in enumerate(머)) + "</tr></thead>")
    s.append("<tbody>")
    a, b = 범위 if 범위 else (0, len(행))
    for r in 행[a:b]:
        굵 = bool(r) and r[0].startswith("**")
        s.append("<tr%s>" % (' class="합"' if 굵 else "") + "".join(
            '<td%s>%s</td>' % (' class="r"' if (i > 0 and (오른[i] if i < len(오른) else False) and _수칸(c)) or (i > 0 and _수칸(c)) else "", 인라인(c))
            for i, c in enumerate(r)) + "</tr>")
    s.append("</tbody></table>")
    return "".join(s)


_그림모듈 = None


def _그림():
    global _그림모듈
    if _그림모듈 is None:
        import 레터그림  # noqa: PLC0415
        _그림모듈 = 레터그림
    return _그림모듈


def 그림그리기(종류, 제목, 표들):
    """키트 그림 함수로 SVG(또는 HTML 그림)를 짓는다. 쪽 틀에 맞게 role · <title> · 넓은/좁은 갈래를 걷는다. 못 서면 None."""
    g = _그림()
    f = g.그림들.get(종류)
    if not f:
        return None
    표2 = [(m, r) for m, _정, r in 표들]
    제 = re.sub(r"\*", "", 제목 or "")
    try:
        그 = f(표2, 제, 판="넓은") if 종류 in getattr(g, "두판", ()) else f(표2, 제)
    except Exception:                         # noqa: BLE001  그림이 못 서면 값 표로 갈음한다
        return None
    if not 그:
        return None
    그 = 그.replace('role="img"', 'role="group"')
    그 = re.sub(r"<title>.*?</title>", "", 그, flags=re.S)
    그 = re.sub(r'class="viz viz-(?:wide|narrow)', 'class="viz', 그)
    return re.sub(r"<text([^>]*)>(.*?)</text>", _눈금표지, 그, flags=re.S)


_순눈금 = re.compile(r"^\s*[-\u2212+]?\d[\d,.]*\s*%?\s*$")


def _눈금표지(m):
    """축 눈금 글에 data-눈금 을 단다. viz-tick 이면서 글 전체가 숫자 마디 하나뿐인 것만. 앞뒤에 낱말 · 단위가 붙은 값 글은 숫자 검사를 받는다."""
    속, 글 = m.group(1), m.group(2)
    알 = html.unescape(re.sub(r"<[^>]+>", "", 글))
    if "viz-tick" in 속 and "viz-value" not in 속 and _순눈금.match(알):
        return "<text%s data-눈금=\"1\">%s</text>" % (속, 글)
    return m.group(0)


def 그림css():
    """키트 그림 CSS 를 규칙 단위로 옮긴다. 매체 묶음 · 뿌리 변수 · 움직임 단추는 버리고, 굵기는 400 · 700 으로, 글자 테두리 효과는 끈다."""
    css = _그림().CSS
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    낸, 깊, 시작, i = [], 0, 0, 0
    while i < len(css):
        c = css[i]
        if c == "{":
            if 깊 == 0:
                머 = css[시작:i].strip()
                j, d = i + 1, 1
                while j < len(css) and d:
                    d += {"{": 1, "}": -1}.get(css[j], 0)
                    j += 1
                몸 = css[i + 1:j - 1]
                if not 머.startswith("@") and not 머.startswith(":root") and "{" not in 몸 \
                        and re.match(r"^\.(viz|vz|flow|stat|step)", 머) and "motion" not in 머:
                    몸 = re.sub(r"paint-order\s*:\s*stroke\s*;?", "", 몸)
                    몸 = re.sub(r"font-weight\s*:\s*([5-9]00)", lambda m: "font-weight:%s" % ("700" if int(m.group(1)) >= 600 else "400"), 몸)
                    몸 = re.sub(r"font\s*:\s*([5-9]00)\s", lambda m: "font:%s " % ("700" if int(m.group(1)) >= 600 else "400"), 몸)
                    낸.append("%s{%s}" % (머, 몸.strip()))
                i, 시작 = j, j
                continue
        i += 1
    return "\n".join(낸)


def 그림제목나누기(t):
    m = re.match(r"^\*\*(.+?)\*\*\s*(.*)$", t or "")
    if m:
        return m.group(1), m.group(2)
    return "", t or ""


def 블록몸(b, 꼴):
    """블록 하나의 넓은 열 HTML 조각들. 돌려줌: [(조각키, html조각, 넓음, 표(머,정,행) 또는 None, 표제목)]."""
    k = b["종류"]
    if k == "문단":
        return [("0", "<p>%s</p>" % 인라인(b["글"]), False, None, "")]
    if k == "목록":
        return [("0", "<ul>%s</ul>" % "".join("<li>%s</li>" % 인라인(x) for x in b["항"]), False, None, "")]
    if k == "인용":
        return [("0", "<blockquote>%s</blockquote>" % "".join("<p>%s</p>" % 인라인(x) for x in b["항"]), False, None, "")]
    if k == "소제목":
        return [("0", '<div class="소머리">%s</div>' % 인라인(b["글"]), True, None, "")]
    if k == "표":
        낸 = []
        n = 0
        for 머, 정, 행 in b["표들"]:
            for 조 in 표조각나누기(머, 정, 행):
                넓 = len(조[0]) > 설정["넓은표열"]
                제 = b["제목"] if n == 0 else ""
                낸.append((str(n), None, 넓, 조, 제))
                n += 1
        return 낸
    if k == "그림":
        제1, 제2 = 그림제목나누기(b["제목"])
        머리 = ('<div class="그림제목">%s</div>' % 인라인(제1) if 제1 else "") + ('<div class="그림덧">%s</div>' % 인라인(제2) if 제2 else "")
        if 꼴 in ("그림", "큰"):
            그 = b.get("_svg")
            return [("0", '<div class="그림칸%s">%s%s</div>' % (" 큰" if 꼴 == "큰" else "", 머리, 그), 꼴 == "큰", None, "")]
        표 = "".join(표html(m2, 정2, 행2, len(m2) > 설정["넓은표열"]) for 머, 정, 행 in b["표들"] for m2, 정2, 행2 in 표조각나누기(머, 정, 행))
        알 = b.get("_값알림") or ""
        넓 = any(len(m) > 설정["넓은표열"] for m, _, _ in b["표들"])
        return [("0", '<div class="그림칸">%s%s%s</div>' % (머리, 표, ('<div class="그림알림">%s</div>' % e(알)) if 알 else ""), 넓, None, "")]
    return [("0", "<p>%s</p>" % 인라인(b.get("글") or ""), False, None, "")]


def 좁은열(b, 첫조각, 장, 절번):
    if not 첫조각:
        return ""
    s = []
    if b.get("_첫문단"):
        s.append('<span class="이름">%s</span>' % e(G["절결론"]))
        for x in b.get("_핵") or []:
            s.append('<span class="핵">%s</span><span class="핵말">%s</span>' % (e(x[1]), e(x[0])))
    if b.get("소제목"):
        s.append('<span class="이름">%s</span>' % 인라인(b["소제목"]))
    if b["종류"] == "그림" and not b.get("소제목"):
        s.append('<span class="이름">%s</span>' % e(G["그림이름"]))
    return "".join(s)


def 줄html(b, 조각, 범위, 꼴, 장=None, 재기키=None, 열=None):
    """블록 조각 하나. 돌려줌: 줄(div). 범위는 표 행 범위(이어지는 조각이면 제목을 빼고 머리 줄만 되풀이)."""
    키, 몸, 넓, 표, 제 = 조각
    첫 = 키 == "0" and (범위 is None or 범위[0] == 0)
    if 표 is not None:
        머, 정, 행 = 표
        몸 = (('<div class="표제목">%s</div>' % 인라인(제)) if (제 and (범위 is None or 범위[0] == 0)) else "") + 표html(머, 정, 행, 넓, 범위, 열=열)
    칸 = "블록:%s" % b["id"] + ("" if 첫 else ":%s:%s" % (키, 범위[0] if 범위 else 0))
    덧 = (' data-재기="%s"' % e(재기키) + (' data-표="1"' if 표 is not None else "")) if 재기키 else ""
    if 넓:
        좁 = 좁은열(b, 첫, 장, None)
        안 = ('<div class="좁은 위">%s</div>' % 좁 if 좁 and b["종류"] != "소제목" else "")
        return '<div class="줄 넓음" data-칸="%s" data-블록="%s"%s><div class="넓은">%s%s</div></div>' % (e(칸), e(b["id"]), 덧, 안, 몸)
    return '<div class="줄" data-칸="%s" data-블록="%s"%s><div class="좁은">%s</div><div class="넓은">%s</div></div>' % (
        e(칸), e(b["id"]), 덧, 좁은열(b, 첫, 장, None), 몸)


# ── 1쪽 작은 그림(장부 키의 글만) ──────────────────────────────────────

def _글자리(가운데들, 폭들, W, 사이=6.0, 끝=2.0):
    """가로 한 줄에 놓을 글들의 가운데 x(1.3.4). 원래 자리에서 가장 적게 옮겨 서로 겹치지 않고 그림(0~W) 밖으로 나가지 않게 한다.
    다 놓을 자리가 없으면 사이를 줄인다."""
    n = len(가운데들)
    사이 = min(사이, max((W - 2 * 끝 - sum(폭들)) / max(n - 1, 1), 0.0))
    차 = sorted(range(n), key=lambda i: (가운데들[i], i))
    묶음 = []                                                 # [번호들, 왼쪽 끝, 폭]. 겹치는 이웃을 한 묶음으로 합쳐 원래 자리들의 평균에 둔다
    for i in 차:
        묶음.append([[i], 가운데들[i] - 폭들[i] / 2.0, 폭들[i]])
        while True:
            m = 묶음[-1]
            m[1] = min(max(m[1], 끝), W - 끝 - m[2])
            if len(묶음) < 2 or 묶음[-2][1] + 묶음[-2][2] + 사이 <= m[1] + 1e-9:
                break
            묶음.pop()
            앞 = 묶음[-1]
            앞[0] += m[0]
            앞[2] += 사이 + m[2]
            왼, 바람 = 0.0, []
            for j in 앞[0]:
                바람.append(가운데들[j] - 폭들[j] / 2.0 - 왼)
                왼 += 폭들[j] + 사이
            앞[1] = sum(바람) / len(바람)
    낸 = [0.0] * n
    for 번, 왼, _폭 in 묶음:
        for j in 번:
            낸[j] = 왼 + 폭들[j] / 2.0
            왼 += 폭들[j] + 사이
    return 낸


def 작은범위(장):
    키들 = [설정["장부키"]["주당"].format(시=s) for s in ("비관", "기준", "낙관")]
    vs = [장.값(k) for k in 키들]
    if any(v is None for v in vs):
        return None, G["작은1주"]
    종키 = 설정["장부키"]["종가"]
    종 = 장.값(종키, "어림주당")
    모두 = vs + ([종] if 종 is not None else [])
    lo, hi = min(모두), max(모두)
    if hi <= lo:
        hi = lo + 1
    W, L, R = 240, 34, 34
    x = lambda v: L + (v - lo) / (hi - lo) * (W - L - R)  # noqa: E731
    값글 = [장.글(k, "어림주당") or "" for k in 키들]
    자리 = _글자리([x(v) for v in vs], [max(_그림()._폭(a, 11), _그림()._폭(b, 11)) for a, b in zip(G["작은1이름"], 값글)], W)
    틈 = min(abs(x(a) - x(b)) for a, b in zip(sorted(vs), sorted(vs)[1:]))
    r = 6 if 틈 >= 12 else max(틈 / 2.0 + 1, 3)              # 값이 가까우면 점과 테두리도 줄여 서로 덮지 않게
    s = ['<svg class="viz 작은" viewBox="0 0 240 132" role="group" aria-label="%s">' % e(G["작은1머리"])]
    s.append('<rect class="작은띠" x="%.1f" y="58" width="%.1f" height="16"/>' % (x(vs[0]), max(x(vs[2]) - x(vs[0]), 1)))
    for i, (이름, k) in enumerate(zip(G["작은1이름"], 키들)):
        cx, tx = x(vs[i]), 자리[i]
        if abs(tx - cx) > 2:                                 # 비켜 놓은 글은 점과 가는 선으로 잇는다
            s.append('<line class="작은이음" x1="%.1f" y1="49" x2="%.1f" y2="%.1f"/>' % (tx, cx, 66 - r))
            s.append('<line class="작은이음" x1="%.1f" y1="%.1f" x2="%.1f" y2="85"/>' % (cx, 66 + r, tx))
        s.append('<circle class="작은점%s" cx="%.1f" cy="66" r="%.1f"%s/>' % ("" if i == 1 else " 옅은", cx, r, "" if r == 6 else ' style="stroke-width:1"'))
        s.append('<text class="viz-label" x="%.1f" y="46" text-anchor="middle">%s</text>' % (tx, e(이름)))
        s.append('<text class="viz-label viz-value viz-strong" x="%.1f" y="96" text-anchor="middle">%s</text>' % (tx, e(값글[i])))
    주 = G["작은1주종가없음"]
    if 종 is not None:
        cx = x(종)
        s.append('<line class="작은선" x1="%.1f" y1="28" x2="%.1f" y2="104"/>' % (cx, cx))
        s.append('<text class="viz-label" x="%.1f" y="22" text-anchor="middle">%s</text>' % (cx, e(G["작은1종가"])))
        s.append('<text class="viz-label viz-value" x="%.1f" y="122" text-anchor="middle">%s</text>' % (cx, e(장.글(종키, "어림주당") or "")))
        주 = G["작은1주"]
    s.append("</svg>")
    return "".join(s), 주


def 작은매출(장):
    해들 = 매출해들(장)[-10:]
    if not 해들:
        return None
    hi = max(v for _y, v, _a, _k in 해들) or 1
    n = len(해들)
    bw = min(20.0, 210.0 / n - 4)
    gap = (226 - 14 - n * bw) / max(n - 1, 1)
    base, top = 106, 26
    s = ['<svg class="viz 작은" viewBox="0 0 240 132" role="group" aria-label="%s">' % e(G["작은2머리"])]
    표지 = {0, n - 1}
    첫추 = next((i for i, (_y, _v, a, _k) in enumerate(해들) if not a), None)
    if 첫추 is not None and all(abs(첫추 - j) >= 2 for j in 표지):
        표지.add(첫추)
    값표지 = []
    fy들 = [i for i, (_y, _v, _a, k) in enumerate(해들) if k]
    if fy들:
        큰 = max(range(n), key=lambda i: 해들[i][1])
        값표지 = ([큰] if 큰 in fy들 else []) + ([fy들[-1]] if fy들[-1] != 큰 else [])
    값글, 꼭대기 = [], []
    for i, (y, v, a, k) in enumerate(해들):
        h = max(v, 0) / hi * (base - top)
        x = 14 + i * (bw + gap)
        s.append('<rect class="작은막대%s" x="%.1f" y="%.1f" width="%.1f" height="%.1f"/>' % (" 실적" if a else "", x, base - h, bw, h))
        if i in 표지:
            s.append('<text class="viz-label 작은해" x="%.1f" y="122" text-anchor="middle">%d</text>' % (x + bw / 2, y))
        꼭대기.append((x, x + bw, base - h))
        if i in 값표지:
            글 = 장.글(k, "금액")
            if 글:
                값글.append((i, x, 글))
    # 값 글은 그 막대 위에 둔다. 글 폭에 걸치는 막대 가운데 가장 높은 꼭대기보다 위로 올린다. 두 글이 겹칠 만하면 뒤 글을 뺀다(글 폭은 낱자 수로 어림)
    놓은 = []
    for i, x, 글 in 값글:
        w = len(글) * 6.6
        끝 = i == n - 1
        시작 = i == 0
        ax = x + bw if 끝 else (x if 시작 else x + bw / 2)
        lo, hi2 = (ax - w, ax) if 끝 else ((ax, ax + w) if 시작 else (ax - w / 2, ax + w / 2))
        lo, hi2 = max(lo, 2), min(hi2, 238)
        if any(not (hi2 + 4 < a or lo - 4 > b) for a, b in 놓은):
            continue
        놓은.append((lo, hi2))
        y글 = max(min([t for a, b, t in 꼭대기 if b > lo and a < hi2] or [top]) - 5, 12)
        s.append('<text class="viz-label viz-value viz-strong" x="%.1f" y="%.1f" text-anchor="%s">%s</text>' % (
            ax, y글, "end" if 끝 else ("start" if 시작 else "middle"), e(글)))
    s.append('<line class="작은축" x1="10" y1="%d" x2="236" y2="%d"/>' % (base, base))
    s.append("</svg>")
    return "".join(s)


def 작은셋(장):
    """영구기간 영업이익률(역산 키가 있으면) 또는 지렛대 폭. 키가 없는 막대는 말없이 빠진다."""
    k = 설정["장부키"]
    자 = 기간자리(장)
    줄 = []
    if 장.있나(k["영구이익률역산"]):
        이름 = G["작은3이름"]
        줄 = [(이름[0], k["영구이익률적용"], "퍼"), (이름[1], k["영구이익률역산"], "퍼")]
        if 자.get("끝실적"):
            실 = k["실적이익률"].replace("{기간}", 자["끝실적"])
            if 장.있나(실):
                줄.append((이름[2], 실, "퍼"))
        머, 주 = G["작은3머리"], G["작은3주"]
    else:
        지 = 장.원.get("지렛대") or {}
        이름 = G["작은3지렛대이름"]
        줄 = [(이름[0], 지.get("하키"), "어림주당"), (이름[1], k["주당"].format(시="기준"), "어림주당"), (이름[2], 지.get("상키"), "어림주당")]
        줄 = [x for x in 줄 if x[1]]
        머, 주 = G["작은3지렛대머리"], G["작은3지렛대주"]
    줄 = [(a, b, c) for a, b, c in 줄 if 장.값(b, c) is not None]
    if not 줄:
        return None, 머, 주
    hi = max(abs(장.값(b, c)) for _a, b, c in 줄) or 1
    진한 = k["영구이익률적용"] if 장.있나(k["영구이익률역산"]) else k["주당"].format(시="기준")
    s = ['<svg class="viz 작은" viewBox="0 0 240 132" role="group" aria-label="%s">' % e(머)]
    for i, (이름1, b, c) in enumerate(줄):
        y = 10 + i * 40
        w = max(abs(장.값(b, c)) / hi * 150, 1)
        s.append('<text class="viz-label" x="4" y="%d">%s</text>' % (y + 9, e(이름1)))
        s.append('<rect class="작은막대%s" x="4" y="%d" width="%.1f" height="12"/>' % ("" if b == 진한 else " 실적", y + 15, w))
        s.append('<text class="viz-label viz-value viz-strong" x="%.1f" y="%d">%s</text>' % (w + 10, y + 25, e(장.글(b, c) or "")))
    s.append("</svg>")
    return "".join(s), 머, 주


# ── 쪽 ───────────────────────────────────────────────────────────────

def 머리(장, 갈래):
    return ('<div class="머리" data-칸="머리" data-필수="1"><span><b>%s</b> | %s · %s</span><span>%s %s</span></div>'
            % (e(장.원.get("회사") or ""), e(G["발행"]), e(갈래), e(G["평가기준일"]), e(장.글(설정["장부키"]["평가기준일"], "글") or "")))


def 꼬리(쪽, 갈래):
    return '<div class="꼬리" data-칸="꼬리"><span>%s · %s</span><span data-틀숫자="1">%d</span></div>' % (e(G["발행"]), e(갈래), 쪽)


def 종가날(장):
    머 = 설정["장부키"]["종가날머리"]
    키들 = sorted({k for k, _ in 장.표 if k.startswith(머)})
    return 키들[-1] if 키들 else None


def 쪽1(장, 삼분, 고지글):
    결 = (장.원.get("결론") or {}).get("줄") or []
    li = "".join("<li>%s</li>" % e(z.get("글") or "") for z in 결)
    날 = [(G["날짜평가"], 장.글(설정["장부키"]["평가기준일"], "글")), (G["날짜재무"], 장.글(설정["장부키"]["재무기준일"], "글"))]
    종날 = 종가날(장)
    if 종날:
        날.append((G["날짜종가"], 장.글(종날, "글")))
    날글 = " · ".join("%s %s" % (e(a), e(b)) for a, b in 날 if b)
    g1, 주1 = 작은범위(장)
    g2 = 작은매출(장)
    g3, 머3, 주3 = 작은셋(장)
    칸 = lambda n, 머, 그, 주: ('<div class="작은칸" data-칸="작은그림%d" data-필수="1"><span class="알약">%s</span><div class="그림자리">%s</div><div class="주">%s</div></div>'  # noqa: E731
                             % (n, e(머), 그 or "", e(주)))
    return "".join([
        '<section class="쪽" data-쪽="1" data-틀="1쪽">', 머리(장, G["갈래삼분"]),
        '<div class="쪽몸 세로">',
        '<div class="분류" data-칸="분류" data-필수="1">%s</div>' % e(G["분류"]),
        '<div class="제목" data-칸="제목" data-필수="1">%s<small>%s</small></div>' % (e(장.원.get("회사") or ""), e(G["제목덧"])),
        '<div class="부제" data-칸="부제" data-필수="1">%s</div>' % e(G["부제"]),
        '<div class="날짜줄" data-칸="날짜" data-필수="1">%s</div>' % 날글,
        '<div class="요약" data-칸="요약상자" data-필수="1"><span class="알약">%s</span><ul>%s</ul></div>' % (e(G["요약머리"]), li),
        '<div class="세칸">', 칸(1, G["작은1머리"], g1, 주1), 칸(2, G["작은2머리"], g2, G["작은2주"]), 칸(3, 머3, g3, 주3), '</div>',
        '<div class="고지" data-칸="고지" data-필수="1">%s</div>' % "".join("<p>%s</p>" % 인라인(x) for x in 고지글),
        '</div>', 꼬리(1, G["갈래삼분"]), '</section>'])


def 삼분가르기(줄):
    """3분 레터 블록을 칸으로 가른다. 돌려줌: (칸 dict, 자리 없는 블록)."""
    블 = 블록나누기(줄, "삼")
    칸 = {"결론표": None, "판단": [], "쟁점": [], "고지": [], "손익": None}
    남 = []
    for b in 블:
        맥 = b.get("맥락") or ""
        if b["고지"] and b["종류"] in ("문단", "목록"):
            칸["고지"] += [b["글"]] if b["종류"] == "문단" else b["항"]
        elif b["종류"] == "그림" and b.get("그림종류") == "범위":
            continue                                   # 1쪽 작은 그림 1 이 같은 값을 장부 키로 그린다
        elif b["종류"] == "표" and 맥.startswith("결론") and 칸["결론표"] is None:
            칸["결론표"] = b
        elif b["종류"] == "문단" and 맥.startswith("결론"):
            칸["판단"].append(b["글"])
        elif b["종류"] == "문단" and "쟁점" in 맥:
            칸["쟁점"].append(b["글"])
        elif b["종류"] == "표" and 칸["손익"] is None and not 맥.startswith("결론"):
            칸["손익"] = b
        else:
            남.append(b["id"] + ":" + b["종류"])
    return 칸, 남


def 쪽2(장, 칸, 차례):
    결 = 칸["결론표"]
    띠표 = ""
    if 결:
        _머, _정, 행 = 결["표들"][0]
        띠표 = '<table class="표">' + "".join('<tr><td>%s</td><td class="r">%s</td></tr>' % (인라인(r[0]), 인라인(r[1] if len(r) > 1 else "")) for r in 행) + "</table>"
    손 = ""
    if 칸["손익"]:
        머, 정, 행 = 칸["손익"]["표들"][0]
        손 = ('<div class="표제목">%s</div>' % 인라인(칸["손익"]["제목"]) if 칸["손익"]["제목"] else "") + 표html(머, 정, 행, False)
    차 = "".join('<tr data-차례절="%s" data-차례쪽="%d"><td class="차번">%s</td><td>%s</td><td class="차쪽" data-틀숫자="1">%d</td></tr>'
                 % (e(n), p, e(n), 인라인(t), p) for n, t, p in 차례)
    return "".join([
        '<section class="쪽" data-쪽="2" data-틀="2쪽">', '<div class="옆띠바탕"></div>', 머리(장, G["갈래삼분"]),
        '<div class="쪽몸 세로">',
        '<div class="쪽제목" data-칸="쪽제목" data-필수="1"><h1>%s<small>%s</small></h1><div class="오른">%s</div></div>'
        % (e(장.원.get("회사") or ""), e(G["둘쪽제목덧"]), e(G["둘쪽오른"])),
        '<div class="두단">',
        '<div class="본몸" data-칸="본몸" data-필수="1">',
        '<div class="글칸" data-칸="쟁점" data-필수="1"><div class="소머리">%s</div>%s</div>' % (e(G["쟁점머리"]), "".join("<p>%s</p>" % 인라인(x) for x in 칸["쟁점"])),
        '<div class="글칸" data-칸="판단" data-필수="1"><div class="소머리">%s</div>%s</div>' % (e(G["판단머리"]), "".join("<p>%s</p>" % 인라인(x) for x in 칸["판단"])),
        '<div class="글칸" data-칸="손익표" data-필수="1">%s</div>' % 손,
        '</div>',
        '<div class="띠몸" data-칸="옆띠" data-필수="1">',
        '<div class="띠칸" data-칸="핵심숫자" data-필수="1"><h4>%s</h4>%s</div>' % (e(G["핵심머리"]), 띠표),
        '<div class="띠칸 차례" data-칸="차례" data-필수="1"><h4>%s</h4><table>%s</table></div>' % (e(G["차례머리"]), 차),
        '</div></div></div>', 꼬리(2, G["갈래삼분"]), '</section>'])


def 끝몸html(블):
    s = []
    for b in 블:
        if b.get("소제목"):
            s.append("<h3>%s</h3>" % 인라인(b["소제목"]))
        k = b["종류"]
        if k == "문단":
            s.append("<p>%s</p>" % 인라인(b["글"]))
        elif k in ("목록",):
            s.append("<ul>%s</ul>" % "".join("<li>%s</li>" % 인라인(x) for x in b["항"]))
        elif k == "인용":
            s.append("<p>%s</p>" % "<br>".join(인라인(x) for x in b["항"]))
        elif k == "소제목":
            s.append("<h3>%s</h3>" % 인라인(b["글"]))
        elif k == "표":
            for 머, 정, 행 in b["표들"]:
                s.append(('<div class="표제목">%s</div>' % 인라인(b["제목"]) if b["제목"] else "") + 표html(머, 정, 행, False))
    return "".join(s)


def 끝쪽(장, 쪽, 절18, 블18, 블록id, 함께절=()):
    """끝 쪽: 18절 전부(있으면) + 함께 있는 것."""
    몸 = ""
    if 블18 is not None:
        몸 = ('<div class="끝몸" data-칸="끝:이해관계와한계" data-필수="1" data-블록묶음="%s" data-절머리="%s"><h3>%s</h3>%s</div>'
              % (e(",".join(블록id)), e(절18["번"]), 인라인(절18["제목"]), 끝몸html(블18)))
    return "".join([
        '<section class="쪽" data-쪽="%d" data-틀="끝">' % 쪽, 머리(장, G["갈래끝"]), '<div class="쪽몸 세로">',
        '<div class="쪽제목" data-칸="쪽제목" data-필수="1"><h1>%s</h1><div class="오른">%s</div></div>' % (e(G["끝제목"]), e(G["갈래끝"])),
        몸,
        '<div class="끝함께" data-칸="끝:함께" data-필수="1"><h3>%s</h3><p>%s</p>%s</div>' % (
            e(G["끝함께머리"]), e(G["끝함께"]), "".join('<span data-절머리="%s"></span>' % e(n) for n in 함께절)),
        '</div>', 꼬리(쪽, G["갈래끝"]), '</section>'])


def 부띠html(이름, 키=None):
    return '<div class="부띠" data-칸="부"%s><span class="알약">%s</span></div>' % ((' data-재기="%s"' % e(키)) if 키 else "", e(이름))


def 절머리html(번, 제목, 키=None, 표지=True):
    return '<div class="절머리" data-칸="절머리:%s" data-필수="1"%s%s>%s%s</div>' % (
        e(번 or 제목[:12]), (' data-절머리="%s"' % e(번)) if (표지 and 번) else "", (' data-재기="%s"' % e(키)) if 키 else "",
        ('<span class="번">%s</span>' % e(번)) if 번 else "", 인라인(제목))


def 옮김html(번, 키=None):
    return '<div class="옮김" data-칸="옮김:%s"%s>%s</div>' % (e(번), (' data-재기="%s"' % e(키)) if 키 else "", e(G["옮김"]))


def 문서(몸, 제목, 그림규칙):
    css = open(os.path.join(자산, "레터쪽.css"), encoding="utf-8").read()
    return ('<!doctype html>\n<html lang="ko"><head><meta charset="utf-8"><title>%s</title><style>\n%s%s\n%s\n</style></head><body>\n%s\n</body></html>\n'
            % (e(제목), 글꼴css(), 그림규칙, css, 몸))


# ── 크롬 ─────────────────────────────────────────────────────────────

_맥후보 = ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
         "/Applications/Chromium.app/Contents/MacOS/Chromium", "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser"]


def 브라우저후보():
    """헤드리스 크롬 · 엣지 후보(차례대로): ① 환경변수 `CHROME_PATH` ② Windows 설치 경로 · 사용자 설치(LOCALAPPDATA)
    ③ macOS 앱 묶음(/Applications 과 ~/Applications) ④ PATH 의 이름."""
    낸 = [v for v in [os.environ.get("CHROME_PATH")] if v]
    for 뿌 in [r"C:\Program Files (x86)", r"C:\Program Files"] + [os.environ.get(k) for k in ("ProgramFiles(x86)", "ProgramFiles", "ProgramW6432", "LOCALAPPDATA")]:
        if 뿌:
            낸 += [os.path.join(뿌, r"Microsoft\Edge\Application\msedge.exe"), os.path.join(뿌, r"Google\Chrome\Application\chrome.exe")]
    for x in _맥후보:
        낸 += [x, os.path.join(os.path.expanduser("~"), x.lstrip("/"))]
    for 이 in ("msedge", "chrome", "google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "microsoft-edge"):
        w = shutil.which(이)
        if w:
            낸.append(w)
    return [p for p in dict.fromkeys(낸) if os.path.isfile(p)]


def 브라우저():
    for k in ("ADDER_브라우저", "ADDER_BROWSER"):
        v = os.environ.get(k)
        if v:
            return v if os.path.isfile(v) else None          # 사람이 짚은 경로만 쓴다
    후 = 브라우저후보()
    return 후[0] if 후 else None


def 크롬돌기(브, 작업, 인자, 시간=900):
    프 = os.path.join(작업, "_프로필")
    os.makedirs(프, exist_ok=True)
    r = subprocess.run([브, "--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check", "--disable-extensions",
                        "--allow-file-access-from-files", "--hide-scrollbars", "--user-data-dir=" + 프, "--virtual-time-budget=60000"] + 인자,
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=시간)
    return r


def 덤프(브, 작업, html경로, 모드):
    js = open(os.path.join(자산, "레터쪽.js"), encoding="utf-8").read()
    t = open(html경로, encoding="utf-8").read()
    t = t.replace("</body>", '<script>window.레터쪽모드="%s";</script><script>%s</script></body>' % (모드, js), 1)
    p = html경로[:-5] + "._잼.html"
    with open(p, "w", encoding="utf-8") as f:
        f.write(t)
    try:
        r = 크롬돌기(브, 작업, ["--dump-dom", pathlib.Path(p).as_uri()])
    finally:
        os.remove(p)
    m = re.search(r'<pre id="레터쪽결과">(\{.*?)</pre>', r.stdout, re.S)
    if not m:
        raise RuntimeError("크롬이 잰 결과를 내지 않았다: %s" % (r.stderr or "")[-300:])
    return json.loads(html.unescape(m.group(1)))


def pdf찍기(브, 작업, html경로, pdf경로):
    if os.path.exists(pdf경로):
        os.remove(pdf경로)
    r = 크롬돌기(브, 작업, ["--no-pdf-header-footer", "--print-to-pdf=" + pdf경로, pathlib.Path(html경로).as_uri()])
    if not os.path.isfile(pdf경로) or os.path.getsize(pdf경로) == 0:
        raise RuntimeError("PDF 를 찍지 못했다: %s" % (r.stderr or "")[-300:])


# ── 배치 ─────────────────────────────────────────────────────────────

def 고르기(블, 절설정):
    """절 설정의 필수 규칙. 돌려줌: 필수 블록 id 집합."""
    낸 = set()
    for 규 in 절설정.get("필수") or []:
        if 규.get("합본"):
            낸 |= {b["id"] for b in 블 if b["합본"]}
            continue
        if 규.get("소제목앞"):
            for b in 블:
                if b.get("맥락"):
                    break
                if b["종류"] == 규["소제목앞"]:
                    낸.add(b["id"])
            continue
        if 규.get("시작"):                               # 글의 첫머리로 찾는 문단(자리 번호가 회사마다 밀리는 줄)
            낸 |= {b["id"] for b in 블 if b["종류"] == "문단" and (b.get("글") or "").startswith(규["시작"])}
            continue
        if 규.get("글속"):                               # 낱말이 모두 든 첫 문단
            낸 |= {b["id"] for b in [b for b in 블 if b["종류"] == "문단" and (b.get("맥락") or "").startswith(규.get("맥락") or "")
                                    and all(w in (b.get("글") or "") for w in 규["글속"])][:1]}
            continue
        if 규.get("그림종류"):
            낸 |= {b["id"] for b in 블 if b["종류"] == "그림" and b.get("그림종류") == 규["그림종류"]}
            continue
        후 = [b for b in 블 if not 부록으로인가(b, 절설정) and b["종류"] == 규.get("종류") and (not 규.get("맥락") or (b.get("맥락") or "").startswith(규["맥락"]))]
        for n in 규.get("차례") or []:
            if 0 < n <= len(후):
                낸.add(후[n - 1]["id"])
    낸 |= {b["id"] for b in 블 if b["고지"]}
    if 설정.get("문단본편") and not 절설정.get("자리"):       # 1.4.0. 글만 든 묶음은 늘 본편이다. 표 · 그림에 딸린 문장은 그 표 · 그림과 함께 간다
        묶 = {}
        for k, b in zip(_덧().한묶음(블), 블):
            묶.setdefault(k, []).append(b)
        낸 |= {b["id"] for v in 묶.values() if all(b["종류"] in ("문단", "목록", "인용") for b in v) for b in v}
    짝 = _덧().한묶음(블)                                 # 여는 문장과 딸린 표 · 목록은 하나가 필수면 모두 필수다
    필짝 = {k for k, b in zip(짝, 블) if b["id"] in 낸}
    return {b["id"] for k, b in zip(짝, 블) if k in 필짝 and not 부록으로인가(b, 절설정)}


def 돌아가며(덩이들):
    """남길 차례. 같은 순위 안에서 소제목마다 한 덩이씩 돌아가며 고른다. 원문 차례로만 채우면 앞 소제목이 자리를 다 써서 뒤 소제목(경쟁)이 통째로 밀린다."""
    셈, 낸 = {}, []
    for v in 덩이들:
        위 = min(b["순위"] for b in v)
        k = (위, v[0].get("맥락") or "")
        셈[k] = 셈.get(k, 0) + 1
        낸.append((위, 셈[k], v))
    return [v for _a, _b, v in sorted(낸, key=lambda x: x[:2])]


def 빈풀이(블, 남):
    """글이 있던 소제목 가운데 본편에 풀이 문단이 하나도 안 남은 것."""
    글, 막힘 = [], set()
    for b in 블:                                              # 풀이는 소제목의 첫 표 · 그림 앞에 선 문단이다. 뒤의 문단은 표에 딸린 말이다
        if b["종류"] != "문단":
            막힘.add(b.get("맥락"))
        elif b.get("맥락") and b["맥락"] not in 막힘 and not (b.get("글") or "").startswith("출처:"):
            글.append(b)
    산 = {b["맥락"] for b in 글 if b["id"] in 남}
    return list(dict.fromkeys(b["맥락"] for b in 글 if b["맥락"] not in 산))


def _덧():
    import 레터본편덧  # noqa: PLC0415
    return 레터본편덧


def 부록으로인가(b, 절설정):
    """본편에 두지 않고 늘 부록으로 보내는 표: 설정 「부록먼저」 제목의 표와 값이 모두 0 인 표."""
    if b["종류"] != "표":
        return False
    return any(w in (b.get("제목") or "") for w in 절설정.get("부록먼저") or []) or _덧().영표인가(b)


def 절머리말(제목):
    """절 제목의 머리(「 : 」 앞). 절 설정 · 핵심 숫자는 번호가 아니라 이 머리로 찾는다(회사마다 절 수가 달라 번호가 밀린다)."""
    return 제목.split(" : ")[0].strip()


def _당길문단(x):
    """앞의 그림 · 표보다 먼저 놓아도 뜻이 서는 문단인가(소제목이 없고, 뒤 표를 여는 문장도 앞 표를 읽는 문장도 아니다)."""
    b = x.get("블") or {}
    글 = b.get("글") or ""
    return (x["종류"] == "조각" and b.get("종류") == "문단" and not x.get("붙음") and not b.get("소제목") and not b.get("고지") and not b.get("합본")
            and not _덧().이끄는문장인가(글) and not _덧()._표주석.match(글) and not re.search(r"(?:위|이|앞|앞의) (?:표|그림)", 글))


def 빈몫(쪽들, H):
    """쪽 아래에 빈 자리의 합(쪽 수로). 마지막 쪽은 세지 않는다."""
    def 높이(x, r):
        행 = x.get("행")
        return x["h"] if r is None or not 행 else x["h"] - sum(행) + sum(행[r[0]:r[1]])
    return sum(max(0.0, 1 - sum(높이(x, r) for x, r in 쪽) / H) for 쪽 in 쪽들[:-1])


def 쪽나누기(항목, H):
    """항목 = [{h, 행(표 행 높이 또는 None), 붙음, ...}]. 돌려줌: 쪽 목록 [[(항목, 행범위)]]. 붙음은 다음 항목과 같은 쪽.
    표는 행 단위로 나눈다(머리 줄 되풀이). 한 쪽보다 큰 나눌 수 없는 항목은 오류."""
    쪽들, 지금, 씀 = [], [], 0.0
    최소 = 설정["표조각최소행"]
    i = 0
    오류 = []

    항목 = list(항목)

    def 새쪽():
        nonlocal 지금, 씀
        if 지금:
            쪽들.append(지금)
        지금, 씀 = [], 0.0

    def 당기기(j):
        """그림 · 표(항목 j 까지)가 다음 쪽으로 넘어갈 때, 바로 뒤에 이어지는 문단 가운데 남은 자리에 드는 것을 당겨 놓는다. 표를 읽는 법 · 출처처럼 앞의 것에 기댄 문장은 두고 간다."""
        nonlocal 씀
        while j + 1 < len(항목) and _당길문단(항목[j + 1]) and 씀 + 항목[j + 1]["h"] <= H:
            x = 항목.pop(j + 1)
            지금.append((x, None))
            씀 += x["h"]

    while i < len(항목):
        j = i
        while j < len(항목) - 1 and 항목[j].get("붙음"):
            j += 1
        묶 = 항목[i:j + 1]
        끝 = 묶[-1]
        앞h = sum(x["h"] for x in 묶[:-1])
        if 끝.get("행"):
            기 = 끝["h"] - sum(끝["행"])
            첫몫 = 앞h + 기 + sum(끝["행"][:최소])
        else:
            첫몫 = 앞h + 끝["h"]
        if 씀 + 첫몫 > H and 지금:
            if 끝["종류"] == "조각" and 끝["블"]["종류"] in ("그림", "표") and not any((x.get("블") or {}).get("소제목") for x in 묶) and not any(x["종류"] != "조각" for x in 묶):
                당기기(j)
            새쪽()
        for x in 묶[:-1]:
            지금.append((x, None))
            씀 += x["h"]
        if not 끝.get("행"):
            if 씀 + 끝["h"] > H and 지금 and len(묶) == 1:
                새쪽()
            if 끝["h"] > H:
                오류.append("한 쪽보다 큰 블록: %s (%.0fpx > %.0fpx)" % (끝.get("키"), 끝["h"], H))
            지금.append((끝, None))
            씀 += 끝["h"]
        else:
            행 = 끝["행"]
            기 = 끝["h"] - sum(행)
            a = 0
            while a < len(행):
                남 = H - 씀 - 기
                b = a
                합 = 0.0
                while b < len(행) and 합 + 행[b] <= 남:
                    합 += 행[b]
                    b += 1
                if b == a or (b - a < 최소 and b < len(행) and 지금):
                    if not 지금:
                        오류.append("한 쪽에 표 한 행도 들지 않음: %s" % 끝.get("키"))
                        b = a + 1
                        합 = 행[a]
                    else:
                        새쪽()
                        continue
                지금.append((끝, (a, b)))
                씀 += 기 + 합
                a = b
                if a < len(행):
                    새쪽()
        i = j + 1
    새쪽()
    return 쪽들, 오류


def 레터짓기(md, 장부원, 출력, 이름=None, pdf=True, 쪽그림=(), 알림=print):
    """쪽 HTML · PDF 를 짓고 검사한다. 돌려줌: (종료코드, 결과 dict). 게이트 통과 여부는 부르는 쪽이 본다."""
    출력 = os.path.abspath(출력)                                # 크롬에 file URI 로 넘기므로 절대 경로
    장 = 장부(장부원)
    회사 = 장.원.get("회사") or ""
    이름 = 이름 or 회사
    작업 = os.path.join(출력, "_raw", "레터쪽")
    os.makedirs(작업, exist_ok=True)
    걸 = []
    결과 = {"회사": 회사, "걸림": 걸}
    글꼴걸 = 글꼴점검()
    if 글꼴걸:
        걸 += 글꼴걸
        return 1, 결과
    글꼴펴기(출력)
    나 = 문서나누기(md)
    if not 나["절"]:
        걸.append("본편 절을 찾지 못했다")
        return 2, 결과
    삼칸, 삼남 = 삼분가르기(나["삼분"])
    for x in 삼남:
        걸.append("3분 레터 블록의 자리 없음: %s" % x)
    자 = 기간자리(장)
    모름 = ["%s절 「%s」" % (x["번"], 절머리말(x["제목"])) for x in 나["절"] if 절머리말(x["제목"]) not in 설정["절"]]
    if 모름:
        걸.append("쪽 설정에 없는 절 제목: %s" % " · ".join(모름))
        return 1, 결과
    절들 = []
    for 절 in 나["절"]:
        블 = 블록나누기(절["줄"], 절["번"])
        cfg = 설정["절"][절머리말(절["제목"])]
        필 = 고르기(블, cfg)
        첫문 = next((b for b in 블 if b["종류"] == "문단"), None)
        if 첫문 is not None and 블 and 블[0] is 첫문:
            첫문["_첫문단"] = True
            핵 = []
            for x in 설정["핵심숫자"].get(절머리말(절["제목"]), []):
                try:
                    키 = x["키"].format(**자)
                    말 = x["이름"].format(**자)
                except KeyError:
                    continue
                글 = 장.글(키, x.get("꼴"), 조용=True)        # 핵심 숫자는 키가 없으면 그 숫자만 빠진다
                if 글:
                    핵.append((말, 글))
            첫문["_핵"] = 핵
        for k, b in enumerate(블):
            b["필수"] = b["id"] in 필
            b["순위"] = (설정["순위"].get(b["종류"], 5), k)
        절들.append({"번": 절["번"], "제목": 절["제목"], "블": 블, "설정": cfg})
    절부 = {x["번"]: x["설정"]["부"] for x in 절들}
    _부 = 절부.get
    부차 = [설정["부"].index(x["설정"]["부"]) for x in 절들]
    if 부차 != sorted(부차):
        걸.append("절 차례가 부 차례(%s)와 어긋남" % " · ".join(설정["부"]))
        return 1, 결과
    부록절 = [{"번": "", "제목": x["제목"], "블": 블록나누기(x["줄"], "부%02d" % (i + 1))} for i, x in enumerate(나["부록"])]
    부록머리블 = 블록나누기(나["부록머리"], "부00")
    # 그림 미리 짓기
    모든블 = [b for 절 in 절들 for b in 절["블"]] + [b for x in 부록절 for b in x["블"]] + 부록머리블
    허용 = 허용숫자(md, 장)
    그림숫자밖 = {}
    눈금면제 = {}
    결과["눈금면제"] = 눈금면제
    for b in 모든블:
        if b["종류"] == "그림":
            b["_svg"] = 그림그리기(b["그림종류"], b["제목"], b["표들"])
            면 = []
            밖 = 그림숫자(b["_svg"], 허용, 면) if b["_svg"] else []
            if 면:
                눈금면제[b["id"]] = 면
            if 밖:
                그림숫자밖[b["id"]] = 밖
                b["_svg"] = None
    규칙 = 그림css()
    브 = 브라우저()
    if not 브:
        걸.append("PDF 를 내지 못함: 크롬 · 엣지 브라우저를 찾지 못했다(ADDER_브라우저 로 짚는다)")
        몸 = "".join('<div class="흐름">%s</div>' % "".join(줄html(b, 조, None, "값", 장) for b in 절["블"] for 조 in 블록몸(b, "값")) for 절 in 절들)
        _쓰기(os.path.join(출력, "레터_%s_쪽.html" % 이름), 문서(몸, "%s %s" % (회사, G["발행"]), 규칙))
        결과["PDF"] = "못 냄"
        return 1, 결과

    # 1 재기
    재 = [옮김html("앞", "옮김:앞")]
    for 절 in 절들:
        재.append(부띠html(_부(절["번"]) or "-", "부띠:%s" % 절["번"]))
        재.append(절머리html(절["번"], 절["제목"], "절머리:%s" % 절["번"], 표지=False))
    for x in 부록절:
        재.append(절머리html("", x["제목"], "부록머리:%s" % x["제목"], 표지=False))
    for 절 in 절들:
        재.append(절머리html(절["번"], G["부록옮김절"].replace("{제목}", 절["제목"].split(" : ")[0]), "부록옮김머리:%s" % 절["번"], 표지=False))
    for b in 모든블:
        꼴들 = ("그림", "값", "큰") if (b["종류"] == "그림" and b.get("_svg")) else ("값",)
        for 꼴 in 꼴들:
            if b["종류"] == "그림" and 꼴 == "값":
                b["_값알림"] = G["그림값알림"]
            for 조 in 블록몸(b, 꼴):
                재.append(줄html(b, 조, None, 꼴, 장, 재기키="%s|%s|%s" % (b["id"], 꼴, 조[0])))
    절18 = next((x for x in 절들 if x["설정"].get("자리") == "끝"), None)
    끝재 = 끝쪽(장, 0, 절18, 절18["블"] if 절18 else None, []) if 절18 else ""
    재몸 = ('<div class="재기기준"><section class="쪽" data-쪽="0" data-틀="재기"><div class="쪽몸"></div></section></div>'
            '<div class="재기판" style="width:180mm;background:#fff"><div class="흐름">%s</div></div><div class="재기끝">%s</div>' % ("".join(재), 끝재))
    재경로 = os.path.join(출력, "레터_%s_재기.html" % 이름)
    _쓰기(재경로, 문서(재몸, "재기", 규칙))
    try:
        잰 = 덤프(브, 작업, 재경로, "재기")
    finally:
        os.remove(재경로)
    H = 잰["쪽몸"] - 설정["쪽여유px"]
    조 = 잰["조각"]

    def 높이(b, 꼴):
        return sum(조["%s|%s|%s" % (b["id"], 꼴, k)]["h"] for k, *_ in 블록몸(b, 꼴))

    # 그림 꼴: 본편 칸에서 서나 · 부록 큰 칸에서 서나
    그림판정 = {}
    for b in 모든블:
        if b["종류"] != "그림":
            continue
        if not b.get("_svg"):
            까 = ("그림 글자에 레터 · 장부 밖 숫자 %s" % 그림숫자밖[b["id"]][:4]) if b["id"] in 그림숫자밖 else "키트 그림이 서지 않음"
            그림판정[b["id"]] = {"본편": False, "큰": False, "까닭": 까 + "(값 표로 갈음)"}
            continue
        g본 = [x for r in [조["%s|그림|0" % b["id"]]] for x in r.get("그림") or []]
        g큰 = [x for r in [조["%s|큰|0" % b["id"]]] for x in r.get("그림") or []]
        ok본 = all(not x["걸림"] for x in g본)
        ok큰 = all(not x["걸림"] for x in g큰)
        그림판정[b["id"]] = {"본편": ok본, "큰": ok큰, "본편최소pt": min([x["최소pt"] for x in g본] or [0]),
                         "큰최소pt": min([x["최소pt"] for x in g큰] or [0]),
                         "까닭": "; ".join(sorted({y for x in g본 for y in x["걸림"]}))[:300]}

    def 본편꼴(b):
        if b["종류"] != "그림":
            return "값"
        return "그림" if 그림판정[b["id"]]["본편"] else "값"

    def 부록꼴(b):
        if b["종류"] != "그림":
            return "값"
        p = 그림판정[b["id"]]
        if p["큰"] and 높이(b, "큰") <= H:
            return "큰"
        if p["본편"] and 높이(b, "그림") <= H:
            return "그림"
        return "값"

    # 2 배치: 절마다 남김 · 옮김
    끝18들어감 = bool(절18) and (잰.get("끝넘침") or 0) <= 1
    def 고르기배치(f):
        배 = {}
        넘 = []
        앞부 = None
        for 절 in 절들:
            번, cfg = 절["번"], 절["설정"]
            자리 = cfg.get("자리")
            모든id = [b["id"] for b in 절["블"]]
            if 자리 == "끝함께":
                배[번] = {"남김": [], "옮김": 모든id, "자리": "끝"}
                continue
            if 자리 == "끝" and 끝18들어감:
                배[번] = {"남김": 모든id, "옮김": [], "자리": "끝"}
                continue
            부 = _부(번)
            머h = 조["절머리:%s" % 번]["h"] + (조["부띠:%s" % 번]["h"] if 부 != 앞부 else 0)
            앞부 = 부
            상한 = cfg.get("상한")
            예산 = None if (상한 is None or 자리 == "끝") else 상한 * H
            필 = [b for b in 절["블"] if b["필수"]]
            짝 = _덧().한묶음(절["블"])
            덩 = {}
            for k, b in zip(짝, 절["블"]):
                if not b["필수"]:
                    덩.setdefault(k, []).append(b)
            # 묶음에 부록으로 보낼 표가 들었으면 그 묶음은 통째로 부록이다
            선 = sorted((v for v in 덩.values() if not any(부록으로인가(b, cfg) for b in v)), key=lambda v: min(b["순위"] for b in v))
            선 = 돌아가며(선)
            필h = 머h + sum(높이(b, 본편꼴(b)) for b in 필)
            if 예산 is not None and 필h > 예산 + 0.5 and 설정.get("문단본편"):
                예산 = 필h                                     # 글은 줄이지 않는다. 이 절의 다른 표 · 그림만 부록으로 간다
            if 예산 is not None and 필h > 예산 + 0.5:
                넘.append("필수 블록만으로 쪽 상한을 넘음: %s절 (%.0fpx > 상한 %.0fpx)" % (번, 필h, 예산))
            남 = {b["id"] for b in 필}
            씀 = 필h
            그림수 = sum(1 for b in 필 if b["종류"] == "그림")
            한도 = None if 예산 is None else max(예산 * f, 필h)
            for v in 선:
                h = sum(높이(b, 본편꼴(b)) for b in v)
                그 = sum(1 for b in v if b["종류"] == "그림")
                if 그 and 한도 is not None and 그림수 >= 설정["그림상한"]:
                    continue
                if 한도 is None or 씀 + h <= 한도:
                    남 |= {b["id"] for b in v}
                    씀 += h
                    그림수 += 그
            배[번] = {"남김": [i for i in 모든id if i in 남], "옮김": [i for i in 모든id if i not in 남], "자리": "본편",
                     "빈풀이": 빈풀이(절["블"], 남) if cfg.get("소제목풀이") else [], "상한": 상한, "가용px": round(H, 2), "쓴px": round(씀, 2), "필수px": round(필h, 2), "상한px": None if 예산 is None else round(예산, 2)}
        return 배, 넘

    def 본편항목(배):
        항 = []
        앞부 = None
        if any(x["옮김"] for x in 배.values()):                 # 안내는 본편 맨 앞에 한 번. 절 끝마다 되풀이하지 않는다
            항.append({"종류": "옮김", "h": 조["옮김:앞"]["h"], "붙음": True, "html": 옮김html("앞"), "키": "옮김:앞"})
        for 절 in 절들:
            번 = 절["번"]
            if 배[번]["자리"] != "본편":
                continue
            부 = _부(번)
            if 부 != 앞부:
                항.append({"종류": "부띠", "h": 조["부띠:%s" % 번]["h"], "붙음": True, "html": 부띠html(부 or "-"), "키": "부띠:%s" % 번})
            앞부 = 부
            항.append({"종류": "절머리", "h": 조["절머리:%s" % 번]["h"], "붙음": True, "html": 절머리html(번, 절["제목"]), "키": "절머리:%s" % 번, "절": 번})
            남 = set(배[번]["남김"])
            남블 = [b for b in 절["블"] if b["id"] in 남]
            for j, b in enumerate(남블):
                뒤 = 남블[j + 1] if j + 1 < len(남블) else None
                # 여는 문장과 소제목을 이고 선 문단은 바로 뒤의 표 · 목록과 같은 쪽에 둔다
                붙음 = b["종류"] == "문단" and 뒤 is not None and 뒤["종류"] in ("표", "목록") and not 뒤.get("소제목") and (
                    bool(b.get("소제목")) or _덧().이끄는문장인가(b.get("글")))
                꼴 = 본편꼴(b)
                if b["종류"] == "그림" and 꼴 == "값":
                    b["_값알림"] = G["그림값알림"] if 그림판정[b["id"]]["큰"] or 그림판정[b["id"]]["본편"] else G["그림값알림부록없음"]
                for 조각 in 블록몸(b, 꼴):
                    r = 조["%s|%s|%s" % (b["id"], 꼴, 조각[0])]
                    항.append({"종류": "조각", "h": r["h"], "행": r.get("행") if 조각[3] is not None else None,
                              "붙음": 붙음,
                              "블": b, "조각": 조각, "꼴": 꼴, "키": "%s|%s|%s" % (b["id"], 꼴, 조각[0]), "열": r.get("열")})
        return 항

    줄, 쪽상한 = 설정["줄이기"], 설정["쪽수"]["본편상한"]         # 쪽상한 None: 줄이지 않는다
    f = 줄["시작"]
    while True:
        배, 넘 = 고르기배치(f)
        if 넘:
            걸 += 넘
            결과["배치"] = 배
            _쓰기json(os.path.join(작업, "배치.json"), {"배치": 배, "가용px": H})
            return 1, 결과
        항 = 본편항목(배)
        본쪽, 쪽오류 = 쪽나누기(항, H)
        if 쪽상한 is None or len(본쪽) <= 쪽상한 or f <= 줄["끝"] + 1e-9:
            break
        f = round(f - 줄["걸음"], 4)
    걸 += 쪽오류
    걸 += ["소제목 「%s」 의 풀이가 본편에 0개다(%s절)" % (이, 번) for 번, x in 배.items() for 이 in x.get("빈풀이") or []]
    if 쪽상한 is not None and len(본쪽) > 쪽상한:
        걸.append("본편 쪽 수 %d > 상한 %d" % (len(본쪽), 쪽상한))

    # 쪽 번호와 차례
    첫본 = 설정["쪽수"]["삼분"] + 1
    끝번 = 첫본 + len(본쪽)
    절쪽 = {}
    for i, 쪽 in enumerate(본쪽):
        for x, _r in 쪽:
            if x["종류"] == "절머리":
                절쪽.setdefault(x["절"], 첫본 + i)
    차례 = []
    for 절 in 절들:
        t = 절["제목"].split(" : ")[0]
        p = 절쪽.get(절["번"], 끝번 if 배[절["번"]]["자리"] == "끝" else None)
        if p is not None:
            차례.append((절["번"], t, p))
    차례.sort(key=lambda x: x[2])                    # 읽는 쪽 차례. 끝 쪽에 서는 절(이해관계와 한계)은 번호가 앞서도 뒤로 간다

    # 3 최종 쪽 HTML
    몸 = [쪽1(장, 삼칸, 삼칸["고지"]), 쪽2(장, 삼칸, 차례)]
    for i, 쪽 in enumerate(본쪽):
        n = 첫본 + i
        안 = []
        for x, r in 쪽:
            if x["종류"] == "조각":
                안.append(줄html(x["블"], x["조각"], r, x["꼴"], 장, 열=x.get("열")))
            else:
                안.append(x["html"])
        몸.append('<section class="쪽" data-쪽="%d" data-틀="본문">%s<div class="쪽몸" data-칸="흐름:%d"><div class="흐름">%s</div></div>%s</section>'
                 % (n, 머리(장, G["갈래본편"]), n, "".join(안), 꼬리(n, G["갈래본편"])))
    블18id = [b["id"] for b in 절18["블"]] if (절18 and 끝18들어감) else []
    함께절 = [x["번"] for x in 절들 if 배[x["번"]]["자리"] == "끝" and x is not 절18]
    몸.append(끝쪽(장, 끝번, 절18, 절18["블"] if (절18 and 끝18들어감) else None, 블18id, 함께절))
    레터html = os.path.join(출력, "레터_%s_쪽.html" % 이름)
    _쓰기(레터html, 문서("".join(몸), "%s %s" % (회사, G["발행"]), 규칙))

    # 부록 쪽
    부항 = []
    옮긴절 = [(절, [b for b in 절["블"] if b["id"] in set(배[절["번"]]["옮김"])]) for 절 in 절들]
    옮긴절 = [(a, bs) for a, bs in 옮긴절 if bs]

    def 블항(b, 꼴, 표지=None):
        if b["종류"] == "그림" and 꼴 == "값":
            b["_값알림"] = ""
        out = []
        for 조각 in 블록몸(b, 꼴):
            r = 조["%s|%s|%s" % (b["id"], 꼴, 조각[0])]
            out.append({"종류": "조각", "h": r["h"], "행": r.get("행") if 조각[3] is not None else None, "붙음": False,
                        "블": b, "조각": 조각, "꼴": 꼴, "키": "%s|%s|%s" % (b["id"], 꼴, 조각[0]), "열": r.get("열")})
        return out

    if 옮긴절:
        부항.append({"종류": "부띠", "h": 조["부띠:%s" % 절들[0]["번"]]["h"], "붙음": True, "html": 부띠html(G["부록옮김머리"])})
        for 절, bs in 옮긴절:
            부항.append({"종류": "절머리", "h": 조["부록옮김머리:%s" % 절["번"]]["h"], "붙음": True, "html": 절머리html(절["번"], G["부록옮김절"].replace("{제목}", 절["제목"].split(" : ")[0]), 표지=False)})
            for b in bs:
                부항 += 블항(b, 부록꼴(b))
    그림옮김 = [b for 절 in 절들 for b in 절["블"] if b["종류"] == "그림" and b["id"] not in set(배[절["번"]]["옮김"])
             and 본편꼴(b) == "값" and 그림판정[b["id"]]["큰"]]
    if 그림옮김:
        부항.append({"종류": "부띠", "h": 조["부띠:%s" % 절들[0]["번"]]["h"], "붙음": True, "html": 부띠html(G["부록그림머리"])})
        for b in 그림옮김:
            for x in 블항(b, "큰"):
                x["덧id"] = b["id"] + ":그림"
                부항.append(x)
    if 부록절 or 부록머리블:
        부항.append({"종류": "부띠", "h": 조["부띠:%s" % 절들[0]["번"]]["h"], "붙음": True, "html": 부띠html(G["부록원문머리"])})
        for b in 부록머리블:
            부항 += 블항(b, 부록꼴(b))
        for x in 부록절:
            부항.append({"종류": "절머리", "h": 조["부록머리:%s" % x["제목"]]["h"], "붙음": True, "html": 절머리html("", x["제목"], 표지=False)})
            for b in x["블"]:
                부항 += 블항(b, 부록꼴(b))
    부쪽, 부오류 = 쪽나누기(부항, H)
    걸 += 부오류
    부몸 = []
    for i, 쪽 in enumerate(부쪽):
        n = i + 1
        안 = []
        for x, r in 쪽:
            if x["종류"] == "조각":
                h1 = 줄html(x["블"], x["조각"], r, x["꼴"], 장, 열=x.get("열"))
                if x.get("덧id"):
                    h1 = h1.replace('data-블록="%s"' % e(x["블"]["id"]), 'data-블록="%s"' % e(x["덧id"]), 1)
                안.append(h1)
            else:
                안.append(x["html"])
        부몸.append('<section class="쪽" data-쪽="%d" data-틀="부록">%s<div class="쪽몸" data-칸="흐름:%d"><div class="흐름">%s</div></div>%s</section>'
                  % (n, 머리(장, G["갈래부록"]), n, "".join(안), 꼬리(n, G["갈래부록"])))
    부록html = os.path.join(출력, "레터_%s_부록.html" % 이름)
    _쓰기(부록html, 문서("".join(부몸), "%s %s · %s" % (회사, G["발행"], G["갈래부록"]), 규칙))

    배치 = {"형식": "레터쪽배치 1", "회사": 회사, "가용px": round(H, 2), "줄임": f,
          "쪽수": {"삼분": 2, "본편": len(본쪽), "끝": 1, "레터": 2 + len(본쪽) + 1, "부록": len(부쪽)},
          "빈쪽몫": round(빈몫(본쪽, H), 2), "절": 배, "차례": 차례, "그림": 그림판정, "부록그림": [b["id"] for b in 그림옮김],
          "삼분자리없음": 삼남, "장부빈키": sorted(set(장.빈)), "장부쓴키": sorted(장.쓴),
          "본편쪽": [[(x.get("키") or x["종류"]) + ("" if r is None else "#%d-%d" % r) for x, r in 쪽] for 쪽 in 본쪽],
          "부록쪽": [[(x.get("키") or x["종류"]) + ("" if r is None else "#%d-%d" % r) for x, r in 쪽] for 쪽 in 부쪽]}
    _쓰기json(os.path.join(작업, "배치.json"), 배치)
    결과["배치"] = 배치
    if 장.빈:
        걸.append("장부에 없는 키: %s" % ", ".join(sorted(set(장.빈))[:8]))

    # 4 칸 검사
    검레 = 덤프(브, 작업, 레터html, "검사")
    검부 = 덤프(브, 작업, 부록html, "검사")
    걸 += ["레터 " + x for x in 검레["걸림"]] + ["부록 " + x for x in 검부["걸림"]]
    판 = {}
    _틀검사(검레, 검부, 배치, 절들, 장, md, 레터html, 부록html, 걸, 판)
    결과["판정"] = 판
    검사 = {"걸림": 걸, "판정": 판, "쪽수": 배치["쪽수"], "레터칸": 검레["칸"], "부록칸": 검부["칸"],
          "레터쪽": [{k: v for k, v in p.items() if k not in ("잎",)} for p in 검레["쪽"]], "굵기": {"레터": 검레["굵기"], "부록": 검부["굵기"]},
          "글꼴": 검레["글꼴"], "눈금면제": {k: v for k, v in sorted(결과["눈금면제"].items())}}

    # 5 PDF
    try:
        import pymupdf  # noqa: PLC0415
    except ImportError:
        pymupdf = None
    if not pdf:
        결과["PDF"] = "찍지 않음"
    elif pymupdf is None:
        걸.append("PDF 검사 확인 못 함: pymupdf 가 없다(키트 가상환경에 pymupdf 를 설치한다). PDF 를 남기지 않았다")
        for p in ("레터_%s.pdf" % 이름, "레터_%s_부록.pdf" % 이름):
            if os.path.exists(os.path.join(출력, p)):
                os.remove(os.path.join(출력, p))
        결과["PDF"] = "못 냄"
    else:
        pdf레 = os.path.join(출력, "레터_%s.pdf" % 이름)
        pdf부 = os.path.join(출력, "레터_%s_부록.pdf" % 이름)
        pdf찍기(브, 작업, 레터html, pdf레)
        pdf찍기(브, 작업, 부록html, pdf부)
        판["PDF"] = {"레터": _pdf검사(pymupdf, pdf레, 검레, 걸, "레터"), "부록": _pdf검사(pymupdf, pdf부, 검부, 걸, "부록")}
        그림들 = []
        for n in 쪽그림:
            if 1 <= n <= 판["PDF"]["레터"]["쪽수"]:
                d = pymupdf.open(pdf레)
                p = os.path.join(작업, "쪽_%d.png" % n)
                d[n - 1].get_pixmap(dpi=110).save(p)
                d.close()
                그림들.append(p)
        결과["쪽그림"] = 그림들
        결과["PDF"] = [pdf레, pdf부]
    shutil.rmtree(os.path.join(작업, "_프로필"), ignore_errors=True)
    검사["걸림"] = 걸
    _쓰기json(os.path.join(작업, "검사.json"), 검사)
    return (1 if 걸 else 0), 결과


def _norm(t):
    return re.sub(r"\s+", "", t or "")


_숫자꼴 = re.compile(r"[−+\-]?\d[\d,]*(?:\.\d+)?(?:[ \u00a0]?(?:조|억|만|천)(?:[ \u00a0]?\d[\d,]*(?:\.\d+)?[ \u00a0]?(?:억|만|천))?)?"
                    r"(?:[ \u00a0]?(?:원|달러|%p|%|배|년|일|명|주|개월|분기|월|bp|백만|억|조))?")


def 숫자마디(t):
    """쪽 층 숫자 검사(Q2-나)의 마디. 공백을 걷은 꼴로 견준다."""
    return {re.sub(r"\s", "", m.group(0)).lstrip("+−-") for m in _숫자꼴.finditer(t or "")}


def _틀검사(검레, 검부, 배치, 절들, 장, md, 레터html, 부록html, 걸, 판):
    """DOM 결과와 배치로 Q1-가 2~5 · 9~11 · 13, Q2-나 를 본다."""
    쪽수 = 배치["쪽수"]
    위 = 설정["쪽수"]["삼분"] + 설정["쪽수"]["본편상한"] + 설정["쪽수"]["끝"] if 설정["쪽수"]["본편상한"] is not None else None
    if 쪽수["레터"] < 4 or 위 is not None and 쪽수["레터"] > 위:
        걸.append("레터 쪽 수 %d 가 %s 밖" % (쪽수["레터"], "4~%d" % 위 if 위 is not None else "4 이상"))
    if len(검레["쪽"]) != 쪽수["레터"] or len(검부["쪽"]) != 쪽수["부록"]:
        걸.append("HTML 쪽 수가 배치와 다름")
    for 검 in (검레, 검부):
        for p in 검["쪽"]:
            if abs(p["폭mm"] - 210) > 0.5 or abs(p["높이mm"] - 297) > 0.5:
                걸.append("%d쪽 크기 %.1f x %.1f mm" % (p["쪽"], p["폭mm"], p["높이mm"]))
    # 절 상한 · 블록 보존
    레블 = {x for p in 검레["쪽"] for x in p["블록"]}
    부블 = {x for p in 검부["쪽"] for x in p["블록"]}
    끝묶음 = set()
    with open(레터html, encoding="utf-8") as f:
        t레 = f.read()
    for m in re.finditer(r'data-블록묶음="([^"]*)"', t레):
        끝묶음 |= {x for x in html.unescape(m.group(1)).split(",") if x}
    옮김칸 = {c["칸"].split(":", 1)[1] for c in 검레["칸"] if c["칸"].startswith("옮김:")}
    보존 = {}
    for 절 in 절들:
        번 = 절["번"]
        b = 배치["절"][번]
        전 = [x["id"] for x in 절["블"]]
        남, 옮 = set(b["남김"]), set(b["옮김"])
        안남 = [x for x in 남 if x not in 레블 and x not in 끝묶음]
        안옮 = [x for x in 옮 if x not in 부블]
        if 남 | 옮 != set(전) or 남 & 옮 or 안남 or 안옮:
            걸.append("블록 보존 어긋남: %s절 (빠짐 %d · 겹침 %d · 레터에 없음 %s · 부록에 없음 %s)" % (
                번, len(set(전) - 남 - 옮), len(남 & 옮), 안남[:3], 안옮[:3]))
        글옮 = [x for x in 고르기(절["블"], 절["설정"]) if x in 옮] if b["자리"] == "본편" else []
        if 글옮:
            걸.append("본편에 둘 글이 부록으로 감: %s절 %s" % (번, 글옮[:3]))
        for g in _덧().잘림들(절["블"], 남) if 남 else ():
            걸.append("여는 문장만 남고 딸린 표나 목록이 없음: %s절 「%s」" % (번, g))
        if b.get("상한px") is not None and b["쓴px"] > b["상한px"] + 0.5:
            걸.append("절 상한 넘음: %s절 %.0fpx > %.0fpx" % (번, b["쓴px"], b["상한px"]))
        보존[번] = {"전체": len(전), "남김": len(남), "옮김": len(옮), "쓴px": b.get("쓴px"), "상한px": b.get("상한px")}
    판["절"] = 보존
    if 옮김칸 != ({"앞"} if any(x["옮김"] for x in 배치["절"].values()) else set()):
        걸.append("부록 안내가 본편 맨 앞 한 번이 아님: %s" % sorted(옮김칸))
    # 차례
    실제 = {}
    for p in 검레["쪽"]:
        for n in p["절머리"]:
            실제.setdefault(n, p["쪽"])
    차례 = [x for p in 검레["쪽"] for x in p["차례"]]
    차례절 = {a for a, _ in 차례}
    본편절 = {x for x in 실제}
    if not 본편절 <= 차례절:
        걸.append("차례에 없는 절: %s" % sorted(본편절 - 차례절))
    for a, p in 차례:
        if 실제.get(a) != p:
            걸.append("차례 쪽 어긋남: %s절 차례 %s · 실제 %s" % (a, p, 실제.get(a)))
    차쪽 = [int(p) for _a, p in 차례]
    if 차쪽 != sorted(차쪽):
        걸.append("차례 쪽 번호가 거꾸로 감: %s" % 차쪽)
    # 결론 같음
    결 = [z.get("글") or "" for z in ((장.원.get("결론") or {}).get("줄") or [])]
    요 = 검레["쪽"][0]["요약"] if 검레["쪽"] else []
    if [_norm(x) for x in 요] != [_norm(x) for x in 결]:
        걸.append("1쪽 요약 상자 글이 장부 결론 줄과 다름")
    # 글꼴 · 굵기
    for 검, 몫 in ((검레, "레터"), (검부, "부록")):
        for w in 검["굵기"]:
            if w not in ("400", "700"):
                걸.append("%s 굵기 %s 를 쓴 요소 %d개" % (몫, w, 검["굵기"][w]))
        for x in 검["글꼴"]:
            if not x.startswith(글꼴이름 + " ") or not x.endswith(" loaded"):
                걸.append("%s 글꼴이 서지 않음: %s" % (몫, x))
    for p in (레터html, 부록html):
        with open(p, encoding="utf-8") as f:
            t = f.read()
        st = " ".join(re.findall(r"<style[^>]*>(.*?)</style>", t, re.S)) + " ".join(re.findall(r'style="([^"]*)"', t))
        굵 = set(re.findall(r"font-weight\s*:\s*(\w+)", st)) | set(re.findall(r"font\s*:\s*(\d00)\s", st))
        if not 굵 <= {"400", "700"}:
            걸.append("%s CSS 굵기 %s" % (os.path.basename(p), sorted(굵 - {"400", "700"})))
        패 = set(re.findall(r"font-family\s*:\s*([^;}]+)", st))
        for x in 패:
            x = x.strip()
            if x not in ('var(--sans)', 'var(--mono)', '"%s"' % 글꼴이름, "inherit"):
                걸.append("%s 글꼴 목록에 키트 밖 이름: %s" % (os.path.basename(p), x[:60]))
        srcs = re.findall(r"src:url\(\"?([^\")]+)\"?\)", st)
        if sorted(srcs) != sorted("%s/%s" % (출력글꼴, x) for x, _ in 글꼴파일):
            걸.append("%s @font-face 가 키트 글꼴 두 벌이 아님: %s" % (os.path.basename(p), srcs))
        if 'role="img"' in t or re.search(r"<svg[^>]*>(?:(?!</svg>).)*<title>", t, re.S) or re.search(r"paint-order\s*:\s*stroke", t):
            걸.append("%s SVG role=img · <title> · 글자 테두리 효과가 남음" % os.path.basename(p))
        경 = _경로검수(t)
        if 경:
            걸.append("%s 로컬 경로 · 사용자 이름: %s" % (os.path.basename(p), 경[:3]))
    # 숫자(Q2-나)
    허용 = 허용숫자(md, 장)
    밖 = {}
    눈금 = set()
    for 검, 몫 in ((검레, "레터"), (검부, "부록")):
        for p in 검["쪽"]:
            for m in 숫자마디(p["숫자글"]):
                if m not in 허용:
                    밖.setdefault(m, []).append("%s %d" % (몫, p["쪽"]))
            for t in p["눈금글"]:
                눈금 |= 숫자마디(t)
    판["쪽층새숫자"] = {k: v[:5] for k, v in sorted(밖.items())}
    판["눈금표지숫자"] = sorted(눈금)
    for k, v in sorted(밖.items()):
        걸.append("쪽 층이 만든 숫자 「%s」: %s" % (k, ", ".join(v[:3])))


def 허용숫자(md, 장):
    """쪽 층이 찍어도 되는 숫자 마디: 입력 레터 · 장부 글 · 결론 줄 · 고정 글(숫자틀) · 장부 기간의 연도."""
    허 = set()
    for l in md.split("\n"):
        허 |= 숫자마디(re.sub(r"\*", "", l).replace("|", "\n"))
    for x in 장.원.get("숫자") or []:
        허 |= 숫자마디(x.get("글") or "")
    for z in ((장.원.get("결론") or {}).get("줄") or []):
        허 |= 숫자마디(z.get("글") or "")
    for t in 고정["숫자틀"]:
        허 |= 숫자마디(t)
    for y, *_ in 매출해들(장):
        허 |= {str(y), "%d년" % y}
    return 허


def 그림숫자(svg, 허용, 면제=None):
    """키트 그림의 글(data-눈금 이 달린 순수 축 눈금은 빼고)에 레터 · 장부 밖 숫자가 있나. 돌려줌: 밖 마디 목록.
    면제 목록을 주면 뺀 눈금 글을 거기에 담는다."""
    밖 = []
    for m in re.finditer(r"<text([^>]*)>(.*?)</text>", svg or "", re.S):
        알 = html.unescape(re.sub(r"<[^>]+>", "", m.group(2)))
        if "data-눈금" in m.group(1):
            if 면제 is not None:
                면제.append(알.strip())
            continue
        for k in 숫자마디(알):
            if k not in 허용 and k not in 밖:
                밖.append(k)
    return 밖


def _경로검수(글):
    try:
        import 레터  # noqa: PLC0415
        return [(n, m) for n, m, _c in 레터.경로검수(글)]
    except Exception as x:                                     # noqa: BLE001
        return [(0, "경로 검사를 못 돌림: %s" % x)]




def _pdf검사(pymupdf, pdf, 검, 걸, 몫):
    """PDF 다시 읽기: 쪽 수(세 가지) · 쪽 크기 · 쪽 글 = HTML 글(차례까지) · 낱말이 잎 칸 안 · 글꼴 · 메타데이터 경로."""
    with open(pdf, "rb") as f:
        raw = f.read()
    정규 = len(re.findall(rb"/Type\s*/Page[^s]", raw))
    d = pymupdf.open(pdf)
    낸 = {"쪽수": d.page_count, "정규식쪽수": 정규, "HTML쪽수": len(검["쪽"]), "글맞대기": [], "칸밖낱말": 0, "글꼴": [], "대체문자": 0}
    if not (d.page_count == 정규 == len(검["쪽"])):
        걸.append("%s 쪽 수 다름: PDF %d · 정규식 %d · HTML %d" % (몫, d.page_count, 정규, len(검["쪽"])))
    글꼴 = set()
    for i, page in enumerate(d):
        w, h = page.rect.width / MM_PT, page.rect.height / MM_PT
        if abs(w - 210) > 0.5 or abs(h - 297) > 0.5:
            걸.append("%s %d쪽 PDF 크기 %.1f x %.1f mm" % (몫, i + 1, w, h))
        t = page.get_text()
        낸["대체문자"] += t.count("\ufffc")
        hp = 검["쪽"][i] if i < len(검["쪽"]) else {"글": "", "잎": []}
        a, b = _norm(hp["글"]), _norm(t)
        낸["글맞대기"].append({"쪽": i + 1, "HTML자수": len(a), "PDF자수": len(b), "차례까지같음": a == b})
        if a != b:
            import difflib  # noqa: PLC0415
            sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
            다른 = [(op, a[i1:i2][:30], b[j1:j2][:30]) for op, i1, i2, j1, j2 in sm.get_opcodes() if op != "equal"][:3]
            걸.append("%s %d쪽 PDF 글과 HTML 글이 다름: %s" % (몫, i + 1, 다른))
        밖 = 0
        for x0, y0, x1, y1, word, *_r in page.get_text("words"):
            cx, cy = (x0 + x1) / 2 / MM_PT, (y0 + y1) / 2 / MM_PT
            if not any(r[0] - 0.5 <= cx <= r[2] + 0.5 and r[1] - 0.5 <= cy <= r[3] + 0.5 for r in hp["잎"]):
                밖 += 1
                if 밖 <= 2:
                    걸.append("%s %d쪽 잎 칸 밖 낱말 「%s」 (%.1f, %.1f mm)" % (몫, i + 1, word[:20], cx, cy))
        낸["칸밖낱말"] += 밖
        for f in page.get_fonts():
            글꼴.add((f[2], f[3]))
    낸["글꼴"] = sorted("%s %s" % x for x in 글꼴)
    for 꼴, 이름 in 글꼴:
        if 꼴 == "Type3":
            걸.append("%s PDF 에 Type3 글꼴: %s" % (몫, 이름))
        if 글꼴PS not in 이름:
            걸.append("%s PDF 에 키트 밖 글꼴(대체): %s" % (몫, 이름))
    if 낸["대체문자"]:
        걸.append("%s PDF 글에 대체 문자 U+FFFC %d개" % (몫, 낸["대체문자"]))
    메 = "\n".join(str(v) for v in (d.metadata or {}).values() if v)
    경 = _경로검수(메) + _경로검수("\n".join(p.get_text() for p in d))
    if 경:
        걸.append("%s PDF 메타데이터 · 글에 로컬 경로 · 사용자 이름: %s" % (몫, 경[:3]))
    d.close()
    return 낸


def _쓰기(p, t):
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        f.write(t)


def _쓰기json(p, d):
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        json.dump(d, f, ensure_ascii=False, indent=1, sort_keys=True)
        f.write("\n")


def 게이트확인(폴더, 회사):
    """게이트를 지난 레터인가. 돌려줌: (레터 md 경로, 까닭 또는 None)."""
    md = os.path.join(폴더, "레터_%s.md" % 회사)
    gj = os.path.join(폴더, "레터_%s.게이트.json" % 회사)
    if not os.path.isfile(md):
        return None, "레터가 없다: 레터_%s.md" % 회사
    if not os.path.isfile(gj):
        return None, "게이트 기록이 없다: 레터_%s.게이트.json(레터 게이트를 먼저 돌린다)" % 회사
    g = _읽기json(gj)
    if g.get("판정") != "통과":
        return None, "게이트를 지나지 않은 레터다(판정 %s)" % g.get("판정")
    if not g.get("sha256"):
        return None, "게이트 기록에 sha256 이 없다(레터 게이트를 다시 돌린다)"
    if g["sha256"] != _해시(md):
        return None, "게이트를 지난 뒤 레터가 바뀌었다(sha256 다름)"
    return md, None


# ── 화면판(기본 길 · 1.3.1 L1 카드 4) ──────────────────────────────────
# 레터 HTML 한 장 = A4 쪽들(화면에서도 쪽 틀 그대로 · 좁은 화면은 쪽을 줄인다) + 절 끝의 화면 쪽(움직이는 그림 다섯과
# 게이트가 실은 움직이는 모듈) + 접힌 부록 쪽. 인쇄는 A4 쪽만(화면 쪽 · 띠는 숨는다).
# 게이트가 낸 HTML(합본)은 `_raw/레터쪽/게이트바탕.html` 로 두고 sha256 을 게이트 기록 html_sha256 과 맞댄다.
# 모듈 글 · 데이터 객체 · 스크립트는 그 바탕에서 떼어 그대로 옮긴다(글을 새로 짓지 않는다).

화면표지 = '<meta name="레터쪽판" content="1">'
바탕파일 = "게이트바탕.html"
최종파일 = "최종.json"
_외부꼴 = re.compile(r"<(?:link|script|img|image|iframe|source|video|audio|embed|object|track)\b[^>]*?\b(?:src|href|data|xlink:href)\s*=\s*[\"']?\s*(?:https?:)?//[^\s\"'>]*"
                    r"|url\(\s*[\"']?\s*(?:https?:)?//[^)\s\"']*|@import\b[^;]*", re.I)
# 화면 쪽: (절 키(레터인터랙티브.절앞말) · 제목 · 새 그림 · 게이트 모듈)
화면쪽들 = (("매출", "판매단가와 지난 사이클", ("판가",), ()),
          ("매출", "세 시나리오의 해마다 매출", ("매출길",), ()),       # 1.4.0. 판매단가를 나누지 않은 회사. 화면판짓기가 둘 가운데 하나만 세운다
          ("영구", "할인율과 영구기간 이익률을 같이 움직이면", ("열지도",), ("격자",)),
          ("주주가치", "영업가치에서 주주가치까지", ("브리지",), ("모션",)),
          ("시나리오", "세 시나리오의 길", ("경로",), ("시나리오",)),
          ("민감도", "어느 가정이 값을 크게 흔드나", ("토네이도",), ("손잡이", "분포", "풋볼")),
          ("역산", "지금 주가가 깔고 있는 가정", (), ("역산",)))
화면쪽말 = {
    "매출길": "단추로 시나리오를 바꾸면 해마다의 전체 매출이 바뀝니다. 회색 막대는 지난 실적입니다.",
    "매출": "막대는 예측 해의 판매단가 변동률, 선은 영업이익률입니다. 회색 점은 지난 실적의 영업이익률이라 지난 사이클의 높낮이와 이번 추정의 길을 한 그림에서 견줍니다.",
    "영구": "칸마다 할인율(WACC)과 영구기간 영업이익률을 같이 바꾼 주당가치입니다. 굵은 테두리 칸이 기준 시나리오입니다.",
    "주주가치": "영업가치에서 출발해 비영업자산과 현금을 더하고 부채를 뺀 길입니다. 단추로 시나리오를 바꾸면 막대가 그 시나리오의 값으로 바뀝니다.",
    "시나리오": "단추로 시나리오를, 탭으로 매출 · 영업이익률 · 회사에 남는 현금흐름 · 판매단가 변동률을 바꿉니다. 옅은 선은 다른 두 시나리오입니다.",
    "민감도": "가정 하나만 비관 또는 낙관 값으로 바꾸고 나머지는 기준에 둔 주당가치입니다. 막대가 길수록 주당가치를 크게 바꾸는 가정입니다.",
    "역산": "지금 주가가 성립하려면 가정이 어디에 있어야 하는지 봅니다.",
}
그림머리 = {"매출길": "세 시나리오의 해마다 매출", "경로": "세 시나리오의 길", "판가": "판매단가 변동률과 영업이익률", "토네이도": "가정 하나씩 바꾼 주당가치",
          "브리지": "가치 브리지", "열지도": "할인율과 영구기간 영업이익률"}
_화면css = """
@media screen{
html,body{background:#DADDE0}
.화면띠{position:sticky;top:0;z-index:20;display:flex;flex-wrap:wrap;gap:6px 12px;align-items:center;justify-content:space-between;background:var(--쪽색);color:#fff;padding:8px 14px;font-size:14px}
.화면띠 b{font-weight:700}
.화면띠 button,.부록시작 button{font:inherit;font-size:13px;border:1px solid #fff;background:transparent;color:#fff;border-radius:14px;padding:3px 12px;cursor:pointer}
.쪽판{padding:10px 0 20px}
.쪽판>.쪽{zoom:var(--쪽배율,1);box-shadow:0 1px 4px rgba(0,0,0,.18)}
body:not(.부록열림) .부록시작~.쪽{display:none}
.화면쪽{width:min(210mm,calc(100vw - 16px));margin:0 auto 6mm;background:#fff;box-shadow:0 1px 4px rgba(0,0,0,.18);font-size:14px;line-height:1.6;color:var(--ink)}
.카머리{display:flex;justify-content:space-between;gap:8px;margin:0 6%;padding:14px 0 5px;border-bottom:1px solid var(--ink);font-size:11px;color:var(--ink-2)}
.카머리 b{color:var(--쪽색)}
.카몸{padding:10px 6% 22px}
.카분류{font-size:12px;font-weight:700;color:var(--쪽색)}
.카제목{font-size:24px;font-weight:700;color:var(--쪽색);line-height:1.25;margin:2px 0 10px}
.카결론{border:1px solid var(--rule);border-left:4px solid var(--쪽색);border-radius:6px;padding:8px 12px;margin:0 0 14px;background:var(--paper-2)}
.카두단{display:grid;grid-template-columns:minmax(0,30%) minmax(0,1fr);gap:18px}
.카왼{border-top:2px solid var(--쪽색);padding-top:6px;font-size:13px}
.카왼머리{font-weight:700;color:var(--쪽색);margin:0 0 6px}
.카왼 dl{margin:0 0 8px}.카왼 dt{color:var(--ink-2);font-size:12px}.카왼 dd{margin:0 0 6px;font-size:17px;font-weight:700;color:var(--ink)}
.카오른{min-width:0}.카오른>p{margin:0 0 8px}.카할일{margin:0;padding-left:18px;color:var(--ink-2);font-size:13px}
.카띠{margin-top:16px;border-top:1px solid var(--rule);padding-top:14px}
.부록시작{text-align:center;padding:14px 0}
.부록시작 button{color:var(--쪽색);border-color:var(--쪽색);font-size:15px;padding:6px 22px}
figure.lg{margin:0 0 18px;border:1px solid var(--rule);border-radius:8px;padding:10px 12px 8px}
.lg-머{font-weight:700;font-size:15px;margin:0 0 6px}
.lg-단추,.lg-탭{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 6px}
.lg-b{font:inherit;font-size:13px;border:1px solid var(--rule-2);background:#fff;color:var(--ink);border-radius:14px;padding:2px 12px;cursor:pointer}
.lg-b.on{background:var(--쪽색);border-color:var(--쪽색);color:#fff}
.lg-탭 .lg-b{border-radius:4px}
.lg-몸{overflow-x:auto}
.lg-svg{display:block;width:100%;height:auto}
.lg-t{font-family:var(--sans);font-size:12px;fill:var(--ink)}
.lg-해{fill:var(--ink-2)}.lg-실{fill:var(--ctx)}
.lg-값{font-weight:700;font-size:13px}.lg-값작{font-size:11px;fill:var(--ink-2)}
.lg-이름{font-size:12px;fill:var(--ink)}.lg-이름작{font-size:10.5px;fill:var(--ink-2)}.lg-범례{font-size:12px;fill:var(--ink-2)}
.lg-0{stroke:var(--rule-2);stroke-width:1}
.lg-기준{stroke:var(--ink);stroke-width:1.2;stroke-dasharray:4 3}
.lg-line{fill:none;stroke-width:1.5;opacity:.35}.lg-line.on{stroke-width:2.6;opacity:1}
.lg-line.lg-비관,.lg-dot.lg-비관{stroke:var(--vz-c4);fill:none}.lg-line.lg-기준{stroke:var(--s1);stroke-dasharray:none}.lg-line.lg-낙관{stroke:var(--s2)}
.lg-line.lg-이익{stroke:var(--s1)}
.lg-dot{fill:#fff;stroke-width:2}.lg-dot.lg-비관{stroke:var(--vz-c4)}.lg-dot.lg-기준{stroke:var(--s1)}.lg-dot.lg-낙관{stroke:var(--s2)}
.lg-dot.lg-이익{stroke:var(--s1)}.lg-dot.lg-실{fill:var(--ctx);stroke:var(--ctx)}
.lg-bar{fill:var(--s1);cursor:default}.lg-bar.lg-실{fill:var(--ctx)}
.lg-bar.lg-비관,.lg-bar.lg-내림{fill:var(--vz-c4)}.lg-bar.lg-낙관,.lg-bar.lg-오름{fill:var(--s2)}.lg-bar.lg-합{fill:var(--s1)}
.lg-bar:hover,.lg-dot:hover,.lg-칸:hover{opacity:.75}
.lg-칸{stroke:#fff}.lg-기준칸{stroke:var(--ink);stroke-width:2.5}
.lg-칸글{font-size:11.5px;fill:var(--ink)}.lg-칸글.lg-흰{fill:#fff}
.lg-풀이{min-height:1.6em;margin:6px 0 0;padding:4px 8px;border-radius:4px;background:var(--paper-2);color:var(--ink-2);font-size:13px}
.lg-풀이.on{background:var(--쪽연);color:var(--ink)}
.lg-설명{margin:6px 0 0;font-size:12.5px;color:var(--ink-2)}
.화면쪽 .ix.ix-mod{margin:0 0 18px}
@media (max-width:640px){.lg-svg{min-width:560px}.카두단{grid-template-columns:1fr}.카제목{font-size:20px}.카몸{padding:10px 4% 18px}.카머리{margin:0 4%}}
}
@media print{.화면띠,.화면쪽,.ix,.ix-hidden{display:none!important}.쪽판>.쪽{zoom:1!important;box-shadow:none}}
"""
_화면js = """(function(){
function 배(){if(window.레터쪽모드)return;var w=document.documentElement.clientWidth;
 document.documentElement.style.setProperty('--쪽배율',Math.min(1,(w-16)/794).toFixed(4));}
function 시작(){배();
 [].forEach.call(document.querySelectorAll('[data-부록단추]'),function(b){b.addEventListener('click',function(){
  var on=document.body.classList.toggle('부록열림');[].forEach.call(document.querySelectorAll('[data-부록단추]'),function(x){x.textContent=on?'부록 접기':'부록 펴기';});});});
 [].forEach.call(document.querySelectorAll('[data-인쇄단추]'),function(b){b.addEventListener('click',function(){window.print();});});}
window.addEventListener('resize',배);
window.addEventListener('beforeprint',function(){document.documentElement.style.setProperty('--쪽배율','1');});
window.addEventListener('afterprint',배);
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',시작);else 시작();
})();"""
# 화면 검사(크롬 --dump-dom): 화면 가로 넘침 · 화면 쪽 밖 · 빈 그림 · 빈 모듈 · 칸 가로 넘침, 그리고 그림판의 모든 시나리오 · 탭 글
_화면검사js = """(function(){
function 끝(o){var d=window.parent!==window?parent.document:document;var p=d.createElement('pre');p.id='레터쪽결과';p.textContent=JSON.stringify(o);d.body.appendChild(p);}
function 재기(){var 걸=[],W=document.documentElement.clientWidth;
 if(document.documentElement.scrollWidth>W+1)걸.push('화면 가로 넘침 '+(document.documentElement.scrollWidth-W)+'px');
 var 카글=[];
 [].forEach.call(document.querySelectorAll('.화면쪽'),function(c){var n=c.getAttribute('data-화면쪽')||'',r=c.getBoundingClientRect();
  if(r.right>W+1||r.left<-1)걸.push('화면 쪽이 화면 밖: '+n);
  if(c.scrollWidth>c.clientWidth+1)걸.push('화면 쪽 가로 넘침: '+n);
  [].forEach.call(c.querySelectorAll('[data-레터그림]'),function(f){var s=f.querySelector('.lg-몸 svg');
   if(!s||s.childElementCount<3)걸.push('빈 그림: '+n+' '+f.getAttribute('data-레터그림'));});
  [].forEach.call(c.querySelectorAll('.ix-mod'),function(m){if(!m.getBoundingClientRect().height)걸.push('빈 모듈: '+n+' '+(m.getAttribute('data-ix')||''));});
  [].forEach.call(c.querySelectorAll('.카머리,.카분류,.카제목,.카결론,.카왼,.카오른,.lg-머,.lg-풀이'),function(e){
   if(e.scrollWidth>e.clientWidth+1)걸.push('칸 가로 넘침: '+n+' '+e.className);카글.push(e.innerText);});});
 var 띠=document.querySelector('.화면띠');if(띠)카글.push(띠.innerText);
 var 쪽=[].map.call(document.querySelectorAll('.쪽판>.쪽'),function(s){var r=s.getBoundingClientRect();return [r.left,r.right];});
 쪽.forEach(function(x,i){if(x[0]<-1||x[1]>W+1)걸.push('쪽이 화면 밖: '+(i+1));});
 var 글=window.레터그림판?window.레터그림판.글모음():[];
 끝({걸림:걸,글모음:글,카드글:카글,폭:W,화면쪽:document.querySelectorAll('.화면쪽').length,그림:document.querySelectorAll('[data-레터그림] .lg-몸 svg').length,쪽:쪽.length});}
document.fonts.ready.then(function(){setTimeout(재기,50);});
})();"""


def 외부요청(글):
    """레터를 열 때 저절로 나가는 요청(글꼴 · 스크립트 · 그림 · CSS). 읽는 사람이 누르는 링크(<a href>)는 세지 않는다."""
    return sorted(set(m.group(0)[:160] for m in _외부꼴.finditer(글)))


def _틀나눔(쪽글):
    m = re.search(r"<style>\n?(.*?)</style>", 쪽글, re.S)
    b = re.search(r"<body>\n?(.*)</body>", 쪽글, re.S)
    if not m or not b:
        raise ValueError("쪽 HTML 의 style · body 를 찾지 못했다")
    css = re.sub(r"@font-face\{[^}]*\}\n?", "", m.group(1))
    return css, b.group(1)


def _짝끝(t, i):
    """t[i] 에서 여는 div · details · section 의 짝 닫는 태그 끝 자리."""
    태 = re.match(r"<(div|details|section)\b", t[i:]).group(1)
    여 = re.compile(r"<%s\b" % 태)
    깊, b = 1, i + len(태) + 1
    while 깊:
        a1 = 여.search(t, b)
        a2 = t.find("</%s>" % 태, b)
        if a2 < 0:
            raise ValueError("짝 닫는 태그가 없다: %s" % 태)
        if a1 and a1.start() < a2:
            깊, b = 깊 + 1, a1.start() + len(태) + 1
        else:
            깊, b = 깊 - 1, a2 + len(태) + 3
    return b


def 화면조각(바탕):
    """게이트가 낸 레터 HTML(합본)에서 움직이는 모듈 · 손잡이 칸 · 읽는 법 · 알림 칸 · 숨은 칸 · 데이터 객체와 스크립트 · 범위 CSS 를 떼어 낸다(글은 그대로)."""
    조 = {"모듈": [], "손잡이": [], "읽기": "", "알림": "", "숨": "", "스": "", "css": ""}
    for m in re.finditer(r'<div class="ix ix-mod" data-ix="([^"]+)">', 바탕):
        조["모듈"].append((m.group(1), 바탕[m.start():_짝끝(바탕, m.start())]))
    for m in re.finditer(r'<div class="ix ix-mod ix-knobslot">', 바탕):
        s = 바탕[m.start():_짝끝(바탕, m.start())]
        k = re.search(r'id="ix-knobs-([^"]+)"', s)
        조["손잡이"].append((k.group(1) if k else "", s))
    for 칸, 꼴 in (("읽기", r'<details class="ix ix-mod ix-about">'), ("알림", r'<div class="ix ix-notes">'), ("숨", r'<div class="ix ix-hidden"')):
        m = re.search(꼴, 바탕)
        if m:
            조[칸] = 바탕[m.start():_짝끝(바탕, m.start())]
    j = 바탕.find('<script type="application/json" id="레터데이터">')
    k = 바탕.rfind("</body>")
    if 0 <= j < k:
        조["스"] = 바탕[j:k]
    m = re.search(r'<style class="ix-css">.*?</style>', 바탕, re.S)
    if m:
        조["css"] = m.group(0)
    return 조


def _절자리(차례, 키):
    """절 키에서 (번, 제목, 끝쪽) 또는 None. 제목은 레터인터랙티브.절앞말 과 그 쉬운 말 머리로 찾는다."""
    import 레터인터랙티브 as IX  # noqa: PLC0415
    import 용어  # noqa: PLC0415
    앞 = IX.절앞말.get(키)
    if not 앞:
        return None
    후 = {앞, 용어.머리말(앞)}
    for i, (번, 제목, 쪽) in enumerate(차례):
        if any(제목 == h or 제목.startswith(h) for h in 후):
            뒤 = [int(x[2]) for x in 차례[i + 1:] if int(x[2]) >= int(쪽)]
            return 번, 제목, max(int(쪽), (min(뒤) - 1) if 뒤 else int(쪽))
    return None


def _ix뺀(t):
    """화면 쪽 조각에서 게이트가 맞댄 모듈(.ix 칸)을 걷는다."""
    while True:
        m = re.search(r'<(?:div|details) class="ix\b[^"]*"', t)
        if not m:
            return t
        t = t[:m.start()] + t[_짝끝(t, m.start()):]


def 그림값표(그):
    """장부 「그림」 의 숫자를 {"키|꼴": [값, 글]} 로."""
    return {"%s|%s" % (x["키"], x["꼴"]): [x.get("값"), x.get("글")] for x in (그 or {}).get("숫자") or []}


def _그림글(값표, k):
    x = 값표.get("%s|%s" % (k[0], k[1])) if k else None
    return x[1] if x else None


def _핵심줄(키, 그, 값표):
    """화면 쪽 왼쪽 칸 「이 절의 결론」 의 숫자(장부 그림 숫자의 글만)."""
    줄 = []
    if not 그:
        return 줄
    if 키 == "시나리오":
        for 시 in 그.get("시나리오") or []:
            주 = [x for x in (그.get("브리지") or {}).get(시) or [] if x.get("종") == "주당"]
            g = _그림글(값표, 주[0]["키"]) if 주 else None
            if g:
                줄.append(("%s 시나리오 주당가치" % 시, g))
    elif 키 == "주주가치":
        for x in (그.get("브리지") or {}).get("기준") or []:
            if x.get("종") in ("시작", "끝"):
                g = _그림글(값표, x["키"])
                if g:
                    줄.append(("기준 시나리오 %s" % x["이름"], g))
    elif 키 == "민감도":
        g = _그림글(값표, 그.get("토네이도기준"))
        if g:
            줄.append(("기준 시나리오 주당가치", g))
        토 = 그.get("토네이도") or []
        if 토:
            하, 상 = _그림글(값표, 토[0].get("하")), _그림글(값표, 토[0].get("상"))
            if 하 and 상:
                줄.append(("%s 하나만 비관 · 낙관" % 토[0]["이름"], "%s · %s" % (하, 상)))
    elif 키 == "매출":
        열 = 그.get("열") or []
        이 = ((그.get("경로") or {}).get("이익률") or {}).get("기준") or []
        실 = [i for i, c in enumerate(열) if c.get("실적") and i < len(이) and 이[i]]
        if 실:
            g = _그림글(값표, 이[실[-1]])
            if g:
                줄.append(("지난 실적 %s년 영업이익률" % 열[실[-1]]["해"], g))
        if 이 and 이[-1] and 열 and 열[-1].get("해") == "영구":
            g = _그림글(값표, 이[-1])
            if g:
                줄.append(("기준 시나리오 영구기간 영업이익률", g))
    elif 키 == "영구":
        g = _그림글(값표, (그.get("열지도") or {}).get("기준"))
        if g:
            줄.append(("기준 칸의 주당가치", g))
    return 줄


def 단가움직임(그, 값표):
    """판매단가 변동률이 한 칸이라도 0 이 아닌가. 모두 0 이면 회사가 가격을 나누지 않은 것이라 가격 그림의 막대가 모두 비어 뜻이 없다(1.4.0)."""
    칸 = [값표.get("%s|%s" % (k[0], k[1])) for x in (그 or {}).get("판가") or [] for 벌 in (x.get("시") or {}).values() for k in 벌 if k]
    return any(x and isinstance(x[0], (int, float)) and abs(x[0]) > 1e-12 for x in 칸)


def _그림칸(종):
    단 = '<div class="lg-단추" aria-label="시나리오"></div>' if 종 in ("경로", "판가", "브리지", "매출길") else ""
    탭 = '<div class="lg-탭" aria-label="그림 고르기"></div>' if 종 == "경로" else ""
    return ('<figure class="lg" data-레터그림="%s"><figcaption class="lg-머">%s</figcaption>%s%s<div class="lg-몸"></div>'
            '<div class="lg-풀이" aria-live="polite">막대 · 점 · 칸에 마우스를 올리면 값이 여기 나옵니다</div><p class="lg-설명"></p></figure>'
            % (종, e(그림머리[종]), 단, 탭))


def _화면쪽html(회사, 키, 번, 절제목, 제목, 말, 핵, 그림들, 모듈들):
    왼 = "".join("<dt>%s</dt><dd>%s</dd>" % (e(a), e(b)) for a, b in 핵)
    return ('<div class="화면쪽" data-화면쪽="%s"><div class="카머리"><span><b>%s</b> | %s</span><span>화면에서만 보는 쪽 · 인쇄에는 빠짐</span></div>'
            '<div class="카몸"><div class="카분류">%s · 움직여 보기</div><h2 class="카제목">%s</h2>'
            '<div class="카결론">그림의 숫자는 모두 평가 모델이 미리 계산한 값입니다. 브라우저는 계산하지 않고 고른 칸의 값을 보여 줍니다.</div>'
            '<div class="카두단"><aside class="카왼"><p class="카왼머리">이 절의 결론</p>%s</aside><div class="카오른"><p>%s</p>%s</div></div>'
            '<div class="카띠">%s%s</div></div></div>'
            % (e(키), e(회사), e(G["발행"]), e(("%s. %s" % (번, 절제목)) if 번 else 절제목), e(제목),
               ("<dl>%s</dl>" % 왼) if 왼 else "<p>본문 쪽의 숫자를 이 쪽의 그림으로 움직여 봅니다.</p>", e(말), _할일(그림들, 모듈들),
               "".join(_그림칸(x) for x in 그림들), "".join(모듈들)))


def _할일(그림들, 모듈들):
    줄 = []
    if any(x in 그림들 for x in ("경로", "판가", "브리지", "매출길")):
        줄.append("시나리오 단추를 누르면 그림이 그 시나리오의 값으로 바뀝니다.")
    if 그림들:
        줄.append("막대 · 점 · 칸에 마우스를 올리면 아래 띠에 그 값이 나옵니다.")
    if 모듈들:
        줄.append("아래 움직이는 모듈은 레터 게이트가 장부와 맞댄 판 그대로입니다.")
    return ("<ul class=\"카할일\">%s</ul>" % "".join("<li>%s</li>" % e(x) for x in 줄)) if 줄 else ""


def 화면판짓기(바탕, 레터쪽글, 부록쪽글, 배치, 장원):
    """돌려줌: (최종 HTML, 놓인 자리 {이름: 쪽})."""
    css, 몸레 = _틀나눔(레터쪽글)
    _c, 몸부 = _틀나눔(부록쪽글)
    조 = 화면조각(바탕)
    그 = 장원.get("그림") if isinstance(장원.get("그림"), dict) else None
    값표 = 그림값표(그)
    회사 = 장원.get("회사") or ""
    m = re.search(r"<title>(.*?)</title>", 레터쪽글, re.S)
    제목 = m.group(1) if m else e(회사)
    차례 = [list(x) for x in 배치.get("차례") or []]
    쪽수 = 배치.get("쪽수") or {}
    끝본편 = max(1, int(쪽수.get("레터") or 1) - int(쪽수.get("끝") or 0))
    모듈 = dict(조["모듈"])
    가격 = 단가움직임(그, 값표)
    그림있음 = {"경로": bool(그 and 그.get("경로")), "판가": 가격, "매출길": bool(그 and 그.get("경로")) and not 가격, "토네이도": bool(그 and 그.get("토네이도")),
             "브리지": bool(그 and 그.get("브리지")), "열지도": bool(그 and 그.get("열지도"))}
    끼울, 놓인, 쓴모듈 = {}, {}, set()
    for 키, 쪽제목, 그림들, 모듈들 in 화면쪽들:
        if 그림들 == (("매출길",) if 가격 else ("판가",)):
            continue
        그림들 = [x for x in 그림들 if 그림있음[x]]
        덩 = [모듈[x] for x in 모듈들 if x in 모듈]
        손 = [s for k, s in 조["손잡이"] if k == 키]
        if not (그림들 or 덩 or 손):
            continue
        자 = _절자리(차례, 키)
        번, 절제목, 끝쪽 = 자 if 자 else ("", 쪽제목, 끝본편)
        끼울.setdefault(끝쪽, []).append(_화면쪽html(회사, 키, 번, 절제목, 쪽제목, 화면쪽말.get("매출길" if "매출길" in 그림들 else 키, ""), _핵심줄(키, 그, 값표), 그림들, 손 + 덩))
        for x in 그림들:
            놓인["그림:" + x] = 끝쪽
        for x in 모듈들:
            if x in 모듈:
                놓인[x] = 끝쪽
                쓴모듈.add(x)
        놓인.update({"손잡이:" + 키: 끝쪽 for k, _s in 조["손잡이"] if k == 키})
    for k, s in 조["손잡이"]:                                # 새 그림이 없는 절의 손잡이 칸(매출 · 할인율 따위)
        if "손잡이:" + k in 놓인:
            continue
        자 = _절자리(차례, k)
        번, 절제목, 끝쪽 = 자 if 자 else ("", k, 끝본편)
        끼울.setdefault(끝쪽, []).append(_화면쪽html(회사, k, 번, 절제목, "이 절의 가정을 움직여 보기", "슬라이더로 이 절의 가정을 움직여 봅니다.", [], [], [s]))
        놓인["손잡이:" + k] = 끝쪽
    남 = "".join(s for x, s in 조["모듈"] if x not in 쓴모듈)
    if 조["읽기"] or 조["알림"]:
        끼울.setdefault(min(2, 끝본편), []).insert(0, _화면쪽html(회사, "읽기", "", "움직이는 그림", "움직이는 그림을 읽는 법",
                                                       "본문 쪽 사이에 끼운 화면 쪽은 인쇄에는 빠집니다. 부록은 맨 끝 단추로 폅니다.", [], [],
                                                       [조["알림"], 조["읽기"].replace("<details class=\"ix ix-mod ix-about\">", "<details class=\"ix ix-mod ix-about\" open>", 1)]))
        놓인["읽기"] = min(2, 끝본편)
    # 쪽 사이에 끼운다
    자리 = [(int(mm.group(1)), mm.start()) for mm in re.finditer(r'<section class="쪽" data-쪽="(\d+)"', 몸레)]
    조각, 앞 = [], 0
    for i, (n, s) in enumerate(자리):
        조각.append(몸레[앞:s])
        앞 = s
        if i + 1 < len(자리):
            끝 = 자리[i + 1][1]
            조각.append(몸레[s:끝])
            앞 = 끝
        else:
            조각.append(몸레[s:])
            앞 = len(몸레)
        if n in 끼울:
            조각.append("\n" + "\n".join(끼울[n]) + "\n")
    몸 = "".join(조각) if 자리 else 몸레
    재 = {"그림": {k: v for k, v in (그 or {}).items() if k != "숫자"}, "값": 값표}
    재글 = json.dumps(재, ensure_ascii=False, sort_keys=True).replace("</", "<\\/")
    with open(os.path.join(자산, "레터그림판.js"), encoding="utf-8") as f:
        판js = f.read()
    t = ('<!doctype html>\n<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
         '<title>%s</title>\n%s\n<style data-레터쪽="글꼴">\n%s</style>\n<style data-레터쪽="쪽">\n%s\n</style>\n<style data-레터쪽="화면">%s</style>\n%s\n</head>'
         '<body class="레터쪽판">\n<div class="화면띠"><span><b>%s</b> %s</span><span><button type="button" data-부록단추>부록 펴기</button> '
         '<button type="button" data-인쇄단추>인쇄</button></span></div>\n<main class="쪽판 wrap">\n%s\n'
         '<div class="화면쪽 부록시작" data-화면쪽="부록"><button type="button" data-부록단추>부록 펴기</button></div>\n%s\n</main>\n%s\n'
         '<script type="application/json" id="레터그림재료">%s</script>\n<script>%s</script>\n<script>%s</script>\n%s</body></html>\n'
         % (제목, 화면표지, 글꼴css(), css, _화면css, 조["css"], e(회사), e(G["발행"]), 몸, 몸부,
            (조["숨"] + "\n") if 조["숨"] else "", 재글, 판js, _화면js, 조["스"]))
    return t, 놓인


def _화면덤프(브, 작업, 글, 폭, 덧js, 몸칸=""):
    """최종 HTML 을 크롬에 띄워 덧js 의 결과(<pre id="레터쪽결과">)를 읽는다. 헤드리스 창은 500px 밑으로 줄지 않으므로
    좁은 폭은 그 폭의 iframe 안에 띄우고, 결과는 바깥 문서에 적게 한다."""
    p = os.path.join(작업, "_화면검사.html")
    q = os.path.join(작업, "_화면검사틀.html")
    if 몸칸:
        글 = 글.replace('<body class="레터쪽판">', '<body class="레터쪽판 %s">' % 몸칸, 1)
    j = 글.rfind("</body>")
    with open(p, "w", encoding="utf-8") as f:
        f.write(글[:j] + "<script>%s</script>" % 덧js + 글[j:])
    좁 = 폭 < 600
    if 좁:
        with open(q, "w", encoding="utf-8") as f:
            f.write('<!doctype html><html><head><meta charset="utf-8"></head><body style="margin:0"><iframe src="%s" style="width:%dpx;height:900px;border:0">'
                    '</iframe></body></html>' % (os.path.basename(p), 폭))
    try:
        r = 크롬돌기(브, 작업, ["--window-size=%d,1000" % max(폭, 600), "--dump-dom", pathlib.Path(q if 좁 else p).as_uri()])
    finally:
        os.remove(p)
        if 좁:
            os.remove(q)
    m = re.search(r'<pre id="레터쪽결과">(\{.*?)</pre>', r.stdout, re.S)
    if not m:
        raise RuntimeError("크롬이 화면 검사 결과를 내지 않았다: %s" % (r.stderr or "")[-300:])
    return json.loads(html.unescape(m.group(1)))


def 그림허용(그):
    """그림판이 찍어도 되는 숫자 마디: 장부 그림 숫자의 글 · 열(해) · 그림 재료의 이름(가정 이름에 든 숫자)."""
    허 = set()
    for x in (그 or {}).get("숫자") or []:
        허 |= 숫자마디(x.get("글") or "")
    for c in (그 or {}).get("열") or []:
        허 |= 숫자마디(c.get("해") or "")

    def 이름들(v):
        if isinstance(v, dict):
            for k, w in v.items():
                if k == "이름" and isinstance(w, str):
                    yield w
                else:
                    yield from 이름들(w)
        elif isinstance(v, list):
            for w in v:
                yield from 이름들(w)
    for s in 이름들({k: v for k, v in (그 or {}).items() if k != "숫자"}):
        허 |= 숫자마디(s)
    return 허


def 화면판검사(최종글, 바탕, 장, md, 브=None, 작업=None, 폭들=(1280, 390)):
    """돌려줌: (걸림[], 판정 dict). 데이터 객체 = 게이트 바탕 · 외부 요청 0 · 로컬 경로 0 · id 겹침 0 · 금지어 0 ·
    화면 쪽 글과 그림판 글(모든 시나리오 · 탭)의 숫자 = 장부 글 · 화면 넘침 · 빈 그림 0(브라우저를 주면)."""
    import 레터인터랙티브 as IX  # noqa: PLC0415
    import 용어  # noqa: PLC0415
    걸, 판 = [], {}
    if IX.데이터읽기(최종글) != IX.데이터읽기(바탕):
        걸.append("레터 HTML 의 데이터 객체가 게이트가 맞댄 것과 다르다")
    밖 = 외부요청(최종글)
    if 밖:
        걸.append("레터 HTML 에 외부 요청 %d곳: %s" % (len(밖), " · ".join(밖[:3])))
    경 = _경로검수(re.sub(r'<script type="application/json" id="레터데이터">.*?</script>', "", 최종글, flags=re.S))   # 데이터 객체는 게이트 ⑦-2 가 맞댄 것 그대로(재료 파일 이름)
    if 경:
        걸.append("레터 HTML 에 로컬 경로 · 사용자 이름: %s" % 경[:3])
    아 = re.findall(r'\sid="([^"$`{]+)"', re.sub(r"<script\b.*?</script>", " ", 최종글, flags=re.S))
    겹 = sorted({x for x in 아 if 아.count(x) > 1})
    if 겹:
        걸.append("id 가 겹친다: %s" % " · ".join(겹[:8]))
    그 = 장.원.get("그림") if isinstance(장.원.get("그림"), dict) else None
    허그 = 그림허용(그)
    허 = 허용숫자(md, 장) | 허그
    카 = "\n".join(_ix뺀(최종글[mm.start():_짝끝(최종글, mm.start())]) for mm in re.finditer(r'<div class="화면쪽[^"]*"', 최종글))
    글들 = [IX.보이는글(카)]                                   # 화면 쪽의 고정 글(게이트가 맞댄 모듈 글은 뺀다)
    새 = sorted({k for k in 숫자마디(글들[0]) if k not in 허})
    if 새:
        걸.append("화면 쪽 고정 글에 장부 밖 숫자: %s" % 새[:8])
    판["화면쪽"] = len(re.findall(r'<div class="화면쪽', 최종글))
    if 브 and 작업:
        for 폭 in 폭들:
            r = _화면덤프(브, 작업, 최종글, 폭, _화면검사js)
            걸 += ["화면 %dpx: %s" % (폭, x) for x in r["걸림"]]
            판["%dpx" % 폭] = {"화면쪽": r["화면쪽"], "그림": r["그림"], "쪽": r["쪽"], "그림판글": len(r["글모음"])}
            새 = sorted({k for s in r["글모음"] for k in 숫자마디(s) if k not in 허그})
            if 새:
                걸.append("화면 %dpx 그림판 글에 장부 그림 숫자 밖 숫자: %s" % (폭, 새[:8]))
            새 = sorted({k for s in r["카드글"] for k in 숫자마디(s) if k not in 허})
            if 새:
                걸.append("화면 %dpx 화면 쪽 글에 장부 밖 숫자: %s" % (폭, 새[:8]))
            글들 += r["글모음"] + r["카드글"]
    else:
        판["브라우저"] = "없음(화면 넘침 · 그림판 글은 보지 않음)"
    모 = 용어.권유어밖("\n".join(글들))
    for w in IX.금지어:
        if w in 모:
            걸.append("화면 쪽 글에 금지어 「%s」" % w)
    return 걸, 판


def _바탕고르기(작업, 웹글, 게이트sha):
    """게이트가 낸 레터 HTML(바탕)을 고른다. 돌려줌: (바탕 글 또는 None, 걸림[]).
    지금 레터 HTML 이 게이트가 낸 것이면 그것을 바탕으로 남기고, 레터쪽이 지은 판(최종.json sha256)이면 남겨 둔 바탕을 쓴다(sha256 = 게이트 기록)."""
    바곳 = os.path.join(작업, 바탕파일)
    지금 = hashlib.sha256(웹글.encode("utf-8")).hexdigest()
    if not 게이트sha:
        return None, ["게이트 기록에 html_sha256 이 없다(레터 게이트를 다시 돈다)"]
    if 지금 == 게이트sha:
        with open(바곳, "w", encoding="utf-8", newline="") as f:
            f.write(웹글)
        return 웹글, []
    최곳 = os.path.join(작업, 최종파일)
    최 = _읽기json(최곳) if os.path.isfile(최곳) else {}
    if isinstance(최, dict) and 최.get("sha256") == 지금 and os.path.isfile(바곳):
        with open(바곳, encoding="utf-8", newline="") as f:
            바 = f.read()
        if hashlib.sha256(바.encode("utf-8")).hexdigest() == 게이트sha:
            return 바, []
        return None, ["남겨 둔 게이트 바탕이 게이트가 낸 HTML 과 다르다(html_sha256 다름 · 게이트를 다시 돈다)"]
    return None, ["레터 HTML 이 게이트가 낸 HTML 과 다르다(html_sha256 다름 · 레터쪽이 지은 판도 아니다 · 게이트를 다시 돈다)"]


def _pdf글(pymupdf, p):
    d = pymupdf.open(p)
    try:
        return d.page_count, re.sub(r"\s+", "", "".join(pg.get_text() for pg in d))
    finally:
        d.close()


def 인쇄맞대기(브, 작업, 합친곳, pdf들):
    """`--PDF` 길: 합친 HTML 을 인쇄한 쪽 수 · 글 = 레터 PDF + 부록 PDF. 돌려줌: (걸림[], 판정 dict)."""
    import pymupdf  # noqa: PLC0415
    p = os.path.join(작업, "인쇄판맞대기.pdf")
    pdf찍기(브, 작업, 합친곳, p)
    n, 글 = _pdf글(pymupdf, p)
    os.remove(p)
    합n, 합글 = 0, ""
    for x in pdf들:
        k, g = _pdf글(pymupdf, x)
        합n += k
        합글 += g
    판 = {"인쇄쪽수": n, "PDF쪽수합": 합n, "글같음": 글 == 합글}
    걸 = []
    if n != 합n:
        걸.append("레터 HTML 을 인쇄한 쪽 수 %d 가 레터 PDF + 부록 PDF 쪽 수 %d 와 다르다" % (n, 합n))
    elif 글 != 합글:
        걸.append("레터 HTML 을 인쇄한 글이 레터 PDF + 부록 PDF 글과 다르다")
    return 걸, 판


def pymupdf있나():
    try:
        import pymupdf  # noqa: PLC0415,F401
        return True
    except ImportError:
        return False


def main(argv=None):
    ap = argparse.ArgumentParser(description="게이트를 지난 레터로 A4 쪽 틀 화면판(레터 HTML 한 장)을 짓는다. --PDF 면 레터 PDF · 부록 PDF 도 낸다")
    ap.add_argument("폴더", help="평가 폴더(레터_<회사>.md · 레터_<회사>.html · 레터_초안.장부.json · 게이트 기록)")
    ap.add_argument("--PDF", action="store_true", help="레터 PDF · 부록 PDF 도 낸다(레터 뒤 질문에 「예」 일 때 · pymupdf 필요)")
    ap.add_argument("--검사", action="store_true", help="검사 판정을 자세히 찍는다(검사는 늘 돈다)")
    ap.add_argument("--쪽그림", default="", help="PNG 로 뜰 레터 쪽 번호(쉼표 · 「끝」 은 마지막 쪽 · --PDF 일 때)")
    a = ap.parse_args(argv)
    폴더 = os.path.abspath(a.폴더)
    장곳 = os.path.join(폴더, "레터_초안.장부.json")
    if not os.path.isfile(장곳):
        print("입력 오류: 레터 장부가 없다(레터_초안.장부.json)")
        return 2
    장원 = _읽기json(장곳)
    회사 = 장원.get("회사") or ""
    md곳, 까닭 = 게이트확인(폴더, 회사)
    if 까닭:
        print("입력 오류: " + 까닭)
        return 2
    웹곳 = os.path.join(폴더, "레터_%s.html" % 회사)
    if not os.path.isfile(웹곳):
        print("입력 오류: 게이트가 낸 레터 HTML 이 없다: 레터_%s.html" % 회사)
        return 2
    if a.PDF and not pymupdf있나():
        print("멈춤: PDF 를 내려면 pymupdf 가 있어야 한다(PDF 를 다시 읽어 쪽 수 · 글자 · 칸을 검사한다 · 키트에 싣지 않는다).")
        print('설치: "%s" -m pip install pymupdf' % sys.executable)
        print("레터 HTML(화면판 · 브라우저 인쇄로 A4)은 PDF 없이도 그대로 쓴다")
        return 1
    with open(md곳, encoding="utf-8") as f:
        md = f.read()
    쪽그림 = tuple(int(x) for x in a.쪽그림.split(",") if x.strip().isdigit())
    끝그림 = "끝" in [x.strip() for x in a.쪽그림.split(",")]
    rc, r = 레터짓기(md, 장원, 폴더, pdf=a.PDF, 쪽그림=쪽그림 + ((9999,) if 끝그림 else ()))
    쪽 = (r.get("배치") or {}).get("쪽수") or {}
    if 끝그림 and isinstance(r.get("PDF"), list) and 쪽.get("레터"):
        _끝그림(r, 쪽["레터"])
    걸 = r["걸림"]
    작업 = os.path.join(폴더, "_raw", "레터쪽")
    레쪽 = os.path.join(폴더, "레터_%s_쪽.html" % 회사)
    부쪽 = os.path.join(폴더, "레터_%s_부록.html" % 회사)
    if not 걸 and os.path.isfile(레쪽) and os.path.isfile(부쪽):
        g = _읽기json(os.path.join(폴더, "레터_%s.게이트.json" % 회사)) or {}
        with open(웹곳, encoding="utf-8", newline="") as f:          # 줄 끝을 바꾸지 않는다(게이트 sha256 과 바이트까지 맞댄다)
            웹글 = f.read()
        바탕, 인걸 = _바탕고르기(작업, 웹글, g.get("html_sha256"))
        if not 인걸:
            with open(레쪽, encoding="utf-8") as f:
                레글 = f.read()
            with open(부쪽, encoding="utf-8") as f:
                부글 = f.read()
            배치 = r.get("배치") or _읽기json(os.path.join(작업, "배치.json"))
            최종, 놓인 = 화면판짓기(바탕, 레글, 부글, 배치, 장원)
            브 = 브라우저()
            인걸, 화판 = 화면판검사(최종, 바탕, 장부(장원), md, 브, 작업)
            if not 인걸 and 브:                               # 쪽 검사(레터쪽.js)를 최종 HTML 에 다시: 부록을 편 화면
                with open(os.path.join(자산, "레터쪽.js"), encoding="utf-8") as f:
                    쪽js = f.read()
                검최 = _화면덤프(브, 작업, 최종, 1280, 'window.레터쪽모드="검사";' + 쪽js, "부록열림")
                n = len(검최.get("쪽") or [])
                화판["쪽검사"] = {"쪽": n, "걸림": len(검최.get("걸림") or [])}
                인걸 += ["최종 HTML 쪽 검사: %s" % x for x in (검최.get("걸림") or [])[:20]]
                if n != (쪽.get("레터") or 0) + (쪽.get("부록") or 0):
                    인걸.append("최종 HTML 의 쪽 수 %d 가 레터 %s + 부록 %s 와 다르다" % (n, 쪽.get("레터"), 쪽.get("부록")))
            if not 인걸:
                _쓰기(웹곳, 최종)
                판 = {"게이트바탕sha같음": True, "외부요청": 0, "레터쪽수": 쪽.get("레터"), "부록쪽수": 쪽.get("부록"), "놓인": 놓인, "화면": 화판}
                if a.PDF and isinstance(r.get("PDF"), list):
                    맞걸, 맞판 = 인쇄맞대기(브, 작업, 웹곳, r["PDF"])
                    판.update(맞판)
                    인걸 += 맞걸
                r.setdefault("판정", {})["화면판"] = 판
                _쓰기json(os.path.join(작업, 최종파일), {"sha256": hashlib.sha256(최종.encode("utf-8")).hexdigest(),
                                                   "게이트html_sha256": g.get("html_sha256"), "놓인": 놓인, "화면": 화판})
        걸 += 인걸
        if 인걸 and a.PDF:
            for p in r.get("PDF") if isinstance(r.get("PDF"), list) else []:
                if os.path.exists(p):
                    os.remove(p)
    shutil.rmtree(os.path.join(작업, "_프로필"), ignore_errors=True)
    for 곳, 새 in ((레쪽, "쪽.html"), (부쪽, "부록.html")):
        if os.path.isfile(곳):
            os.replace(곳, os.path.join(작업, 새))
    검곳 = os.path.join(작업, "검사.json")
    검 = _읽기json(검곳) if os.path.isfile(검곳) else {}
    if isinstance(검, dict):
        검["걸림"] = 걸
        검["화면판"] = (r.get("판정") or {}).get("화면판")
        검["길"] = "PDF" if a.PDF else "HTML"
        _쓰기json(검곳, 검)
    print("레터 쪽 %s (본편 %s) · 부록 쪽 %s · %s" % (쪽.get("레터"), 쪽.get("본편"), 쪽.get("부록"),
                                              "레터 HTML 을 쪽 틀 화면판으로 지음" if (r.get("판정") or {}).get("화면판") else "레터 HTML 그대로"))
    if a.PDF:
        print("PDF: %s" % (" · ".join(os.path.basename(p) for p in r["PDF"]) if isinstance(r.get("PDF"), list) and not 걸 else "내지 못함"))
    print("걸림 %d" % len(걸))
    for x in 걸[:60 if a.검사 else 15]:
        print("  - " + x)
    if a.검사 and r.get("판정"):
        print(json.dumps({k: v for k, v in r["판정"].items() if k != "절"}, ensure_ascii=False)[:3000])
    return 1 if 걸 else rc


def _끝그림(r, n):
    """「끝」 쪽 PNG(레터 마지막 쪽)."""
    try:
        import pymupdf  # noqa: PLC0415
    except ImportError:
        return
    작 = os.path.join(os.path.dirname(r["PDF"][0]), "_raw", "레터쪽")
    p = os.path.join(작, "쪽_%d.png" % n)
    if not os.path.isfile(p):
        d = pymupdf.open(r["PDF"][0])
        d[n - 1].get_pixmap(dpi=110).save(p)
        d.close()
    r.setdefault("쪽그림", []).append(p)


if __name__ == "__main__":
    sys.exit(main())
