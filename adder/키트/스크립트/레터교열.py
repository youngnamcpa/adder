# -*- coding: utf-8 -*-
"""레터교열 — 레터 「교열 검토」 단계의 도구(표시 검사 · 원고 묶음 고침 · 남은 목록).

글을 쓴 호출과 다른 호출(교열자 — `.claude/갈래/L2_레터교열.md`)이 초안을 한 번 읽고 걸리는 문장을 표시한다. 이 도구는 표시를 검사하고
**원고 칸의 문장만** 원고 묶음(`_raw/레터원고/*.json`)에 옮긴다. 그 뒤 넣기 · 초안을 다시 돌아 고친 원고로 초안을 다시 짓는다(이것이 최종본).
편집 단계는 없다. 코드 문장 · 섞임 문장 · 값 해시 안의 칸(신호 · 서술 · 메타)은 고치지 않고 남은 목록으로 사람에게 넘긴다.
이 도구는 문장을 짓지 않는다. 회사 · 업종 이름은 이 파일에 없다.

    python 스크립트/레터교열.py 준비 레터_초안.md --회 1      # 구조 검사 자리 · 산문 보기 → _raw/교열/준비_1.json · 산문_1.txt
    python 스크립트/레터교열.py 검사 _raw/교열/표시_1.json    # 쓰지 않는 고침(거절이 있으면 종료 1)
    python 스크립트/레터교열.py 고침 _raw/교열/표시_1.json    # 원고 칸 → 원고 묶음 · 나머지 → 남은 목록 · 기록 _raw/교열/고침_1.json
    python 스크립트/레터교열.py 남은                          # 지금 초안으로 남은 목록을 다시 셈 → _raw/교열/남은목록.md · .json
    python 스크립트/레터교열.py 확인                          # 회차실행 「교열」 단계와 같은 확인(기록이 섰나)

회차 폴더는 지금 폴더(또는 `--회차`). 레터 장부는 `레터_초안.장부.json`(또는 `--장부`).

표시 파일(형식 「교열표시/1」) — {"레터", "글해시", "회", "표시": [{"줄", "원문", "원칙", "유형", "까닭", "고친문장"}]}
  원문 — 초안의 글자 그대로(문장 하나 또는 이어진 문장 몇). 고친문장 — 빈 글이면 지우고, null 이면 표시만 한다(사람 몫).
  몫(코드 · 원고 · 섞임) · 절 · 줄은 이 도구가 단다(장부의 원고 조각 — `레터구조.원고판`).

검사는 셋만 본다 — 원문이 초안에 글자 그대로 있다 · 고친 문장의 숫자는 원문의 숫자 안에서만 나온다(`숫자조건`) · 문장 끝이 합쇼체다.
값은 장부 자리표시 「{키|꼴}」 로 써도 되고 원문에 같은 글자로 있는 숫자는 글자로 써도 된다. 묶음에 적을 때 글자로 쓴 값이 옛 문장의
자리표시가 편 글과 같으면 그 자리표시로 되돌려 적는다(`자리되돌림` · 장부 키가 끊기지 않는다). 묶음 고침이 원고 요건을 깨면 거절한다(`요건거절`).
"""
from __future__ import annotations

import argparse
import collections
import datetime
import difflib
import glob
import hashlib
import io
import json
import os
import re
import sys

여기 = os.path.dirname(os.path.abspath(__file__))
if 여기 not in sys.path:
    sys.path.insert(0, 여기)

import 레터구조  # noqa: E402

판 = "교열 2"
표시형식, 준비형식, 고침형식, 남은형식 = "교열표시/1", "교열준비/1", "교열고침/1", "교열남은/1"
곳 = os.path.join("_raw", "교열")
회상한 = 1                                     # 읽기와 고치기는 한 번 — 남은 표시는 목록으로(사람 몫)
한회글 = ("교열은 초안을 한 번 읽고 끝난다. 둘째 회는 받지 않는다. 다음은 넣기부터 다시 · 게이트 · `레터교열.py 남은` 이다"
       "(원고를 새로 썼으면 `준비 레터_초안.md --회 1` 부터)")
남은처리 = ("표시만", "거절", "남김")
값칸 = ("신호", "서술", "메타")                 # 값 해시 안의 칸 — 고치면 붓기 · 마감을 다시 돌아야 한다(교열은 고치지 않는다)

# 게이트 ⑦ 의 값 토큰과 같은 꼴(단위가 붙은 값)
값꼴 = re.compile(r"(?<![\w.,])[−\-+]?\d[\d,]*(?:\.\d+)?(?:조 원|억 원|만 원|억 달러|만 달러|억 유로|억 엔|%p|%|배|원|달러|엔|유로|명|일(?![가-힣]))")
_덩이 = re.compile(r"\d[\d,]*(?:\.\d+)?")
_문장끝 = re.compile(r"(?<=[.!?])\s+")
_안넣는키 = ("근거대장", "옛글처리", "status", "묶음", "_메모", "_묶음")


def _sha(글):
    return hashlib.sha256(글.encode("utf-8")).hexdigest()


def _읽기(p, 기본=None):
    try:
        with io.open(p, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return 기본


def _쓰기(p, d):
    os.makedirs(os.path.dirname(os.path.abspath(p)), exist_ok=True)
    with io.open(p, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(d, ensure_ascii=False, indent=1) + "\n")


def _글읽기(p):
    with open(p, "rb") as f:
        return f.read().decode("utf-8").replace("\r\n", "\n")


def _맨(s):
    """맞대는 꼴 — 빈칸 · 굵은 표시를 걷고 끝 마침표를 뗀다(`레터구조` 와 같은 셈)."""
    return re.sub(r"\s|\*\*", "", "%s" % s).rstrip(".")


# ══════════════════════════════════════════════════════════════════ 숫자 조건
def _수(t):
    return t.replace(",", "")


def _값(t):
    return re.sub(r"^[−\-+]", "", t).replace(",", "")


def 숫자조건(원문, 새글):
    """다시 쓴 문장(자리표시를 편 글)의 숫자가 원문의 숫자 안에서만 나오나 → 걸림 [글]. 단위가 붙은 값은 단위까지, 부호는 보지 않는다."""
    걸 = []
    옛수 = {_수(x) for x in _덩이.findall(원문 or "")}
    옛값 = {_값(x) for x in 값꼴.findall(원문 or "")}
    for x in _덩이.findall(새글 or ""):
        if _수(x) not in 옛수:
            걸.append("원문에 없는 숫자 「%s」" % x)
    for x in 값꼴.findall(새글 or ""):
        if _수(_덩이.search(x).group(0)) in 옛수 and _값(x) not in 옛값:
            걸.append("단위가 바뀐 값 「%s」" % x)
    return sorted(set(걸), key=걸.index)


def 합쇼조건(새글):
    """고친 문장의 끝이 합쇼체인가 → 걸림 [글]."""
    import 어투                                               # noqa: PLC0415
    return ["평서체 끝 「%s」" % s[-12:] for s in 문장들(새글) if 어투.끝꼴(s) == "평서"]


# ══════════════════════════════════════════════════════════════════ 장부 자리표시
class 장부글:
    """레터 장부의 숫자 줄 → 자리표시 「{키|꼴}」 를 편 글(장부가 이미 찍은 글만 — 새 값을 셈하지 않는다)."""

    def __init__(self, 장부):
        import 레터이야기 as _N                               # noqa: PLC0415 — 자리표시 꼴 · 연산 · 어림 꼴은 레터와 한 곳
        self._N = _N
        self.글 = {}
        self.꼴들 = collections.defaultdict(list)
        for x in (장부 or {}).get("숫자") or []:
            if not isinstance(x, dict) or x.get("키") is None or x.get("글") is None:
                continue
            k, f = "%s" % x["키"], "%s" % (x.get("꼴") or "")
            if (k, f) not in self.글:
                self.글[(k, f)] = "%s" % x["글"]
                self.꼴들[k].append(f)
        self.값글 = {g for g in self.글.values() if g and re.search(r"\d", g)}

    def 풀기(self, 안, 꼴=None, 어림=False):
        안, 꼴 = ("%s" % 안).strip(), ("%s" % (꼴 or "")).strip()
        if not 꼴 and "·" in 안 and ":" not in 안.rsplit("·", 1)[1] and " " not in 안.rsplit("·", 1)[1].strip():
            안, 꼴 = 안.rsplit("·", 1)[0].strip(), 안.rsplit("·", 1)[1].strip()
        키 = self.키(안)
        if 키 is None:
            return None
        if 키 != 안:
            꼴 = 꼴 or "지수2"
        if 꼴:
            후보 = [self._N._어림꼴.get(꼴, 꼴), 꼴] if 어림 else [꼴, self._N._어림꼴.get(꼴, 꼴)]
        else:
            후보 = list(self.꼴들.get(키) or [])
            if len(set(후보)) > 1 and not 어림:
                후보 = [f for f in 후보 if not f.startswith("어림")] + [f for f in 후보 if f.startswith("어림")]
        for f in 후보:
            if (키, f) in self.글:
                return self.글[(키, f)]
        m = re.fullmatch(r"폭(p?)(\d)", 꼴)                    # 1.1.19 — 크기 꼴(「폭N」 · 「폭pN」)은 부호를 늘 찍는 꼴(「증N」 · 「퍼pN」)의 글에서 부호만 뗀 글이다
        if m:                                                 # (자리되돌림이 부호를 뗀 값을 이 꼴로 되돌린다 — 다음 초안이 장부에 이 꼴을 적기 전에도 편다)
            g = self.글.get((키, ("퍼p" if m.group(1) else "증") + m.group(2)))
            if g is not None:
                return re.sub(r"^[−\-+]", "", g)
        return None

    def 키(self, 안):
        """자리표시 안 → 장부 키. 연산이면 「식:[…]」 — 레터가 장부에 적는 꼴(`레터이야기.식만들기` — 겹친 식 「÷ 음 A B」 도 같은 셈).
        식을 짓지 못하면(항이 모자람) None."""
        부 = ("%s" % 안).split()
        if not 부 or 부[0] not in self._N._연산:
            return 안
        try:
            식 = self._N.식만들기(부)
        except ValueError:
            return None
        return "식:" + json.dumps(식, ensure_ascii=False)

    def 꼴고름(self, 안, 꼴=None):
        """자리표시의 꼴 — 적혀 있으면 그것, 없으면 지금 장부 글을 고르는 꼴(연산은 「지수2」 · 키는 장부가 찍은 첫 꼴)."""
        안, 꼴 = ("%s" % 안).strip(), ("%s" % (꼴 or "")).strip()
        if 꼴:
            return 꼴
        return "지수2" if self.키(안) != 안 else next(iter(self.꼴들.get(안) or []), "")


_크기꼴 = {"증": "폭", "퍼p": "폭p"}                          # 1.1.19 — 부호를 늘 찍는 꼴 → 부호 없는 크기 꼴(같은 자리 수)


def 크기꼴(꼴):
    """부호를 늘 찍는 꼴(「증N」 · 「퍼pN」) → 크기 꼴(「폭N」 · 「폭pN」). 아니면 None."""
    m = re.fullmatch(r"(증|퍼p)(\d)", "%s" % (꼴 or ""))
    return (_크기꼴[m.group(1)] + m.group(2)) if m else None


def 펴기(글, 맵, 어림=False):
    """글의 자리표시를 장부 글로 편다(뒤 조사는 레터와 같은 규칙으로 맞춘다) → (편 글, 못 편 자리표시[])."""
    못 = []

    def 바꿈(m):
        g = 맵.풀기(m.group(1), m.group(2), 어림)
        if g is None:
            못.append(m.group(0))
            return m.group(0)
        return g
    return 맵._N.조사맞춰펴기(글 or "", 바꿈), 못


def _자리표식():
    import 레터이야기 as _N                                   # noqa: PLC0415
    return _N._자리표


# ══════════════════════════════════════════════════════════════════ 레터 글
def 본문(글):
    i = 글.find("\n# 부록")
    return 글 if i < 0 else 글[:i + 1]


def 절찾기(줄들, n):
    """n 줄(1부터)이 든 절 — 가장 가까운 위의 「## 」 · 「# 」 머리(「3분 레터」 · 「1. 결론」 …)."""
    for i in range(min(n, len(줄들)) - 1, -1, -1):
        t = 줄들[i].strip()
        if t.startswith("## ") or t.startswith("# "):
            return re.sub(r"^#+\s*", "", t)[:40]
    return ""


def 가정찾기(회차):
    """회차 폴더의 가정 파일(가정_*.json — 예시 · 템플릿 뺌 · 회차실행과 같은 고름). 없으면 None."""
    후 = [p for p in sorted(glob.glob(os.path.join(회차, "가정_*.json"))) if not re.search(r"예시|템플릿", os.path.basename(p))]
    return 후[0] if 후 else None


def 원문찾기(글, 원문, 줄=None):
    """레터 본문(부록 앞)에서 원문 자리 → (시작, 끝, 글자 그대로의 원문) 또는 None. 여러 번이면 준 줄에 가장 가까운 것.
    글자 그대로가 없으면 빈칸만 다른 꼴을 찾는다(교열자가 줄바꿈 · 빈칸을 바꿔 옮긴 경우)."""
    본 = 본문(글)
    자리 = []
    i = 본.find(원문)
    while i >= 0:
        자리.append((i, i + len(원문)))
        i = 본.find(원문, i + 1)
    if not 자리:
        조 = [re.escape(x) for x in re.split(r"\s+", 원문.strip()) if x]
        if not 조:
            return None
        for m in re.finditer(r"\s+".join(조), 본):
            자리.append((m.start(), m.end()))
    if not 자리:
        return None
    if 줄:
        자리.sort(key=lambda t: abs(본.count("\n", 0, t[0]) + 1 - int(줄)))
    a, b = 자리[0]
    return a, b, 본[a:b], len(자리)


def 문장들(원문):
    return [x.strip() for x in _문장끝.split((원문 or "").strip()) if x.strip()]


def 몫가르기(판정, 원문):
    """원문(문장 하나 이상)의 몫 — 모두 원고면 원고, 모두 코드면 코드, 그 밖은 섞임. 원고 조각이 없으면 None."""
    if not 판정:
        return None
    몫들 = {판정.몫(s) for s in 문장들(원문)} or {판정.몫(원문)}
    if 몫들 == {"원고"}:
        return "원고"
    if 몫들 == {"코드"}:
        return "코드"
    return "섞임"


# ══════════════════════════════════════════════════════════════════ 준비 — 교열자가 먼저 읽는 것
def 산문보기(글):
    """교열자가 읽을 글 — 3분 레터와 본편(부록 앞)의 머리 · 산문 줄을 줄 번호와 함께(표 · 주석 · 그림 띠 · 목차는 뺀다).
    본편 1절의 합본 표지 안(3분 레터와 같은 글)은 싣지 않고 한 줄로 알린다 — 3분 레터 쪽에 한 번만 표시하면 도구가 둘을 함께 고친다."""
    합본 = 레터구조.읽기(글)["합본"]
    낸, 건넘 = [], []
    for n, t in enumerate(본문(글).split("\n"), 1):
        s = t.strip()
        if n in 합본:
            if s:
                건넘.append(n)
            continue
        if 건넘:
            낸.append("%d\t(%d ~ %d행 — 3분 레터와 같은 글이라 싣지 않았다)" % (건넘[0], 건넘[0], 건넘[-1]))
            건넘 = []
        if not s or s.startswith(("|", "<!--", "```", "![", "> 원문")) or re.match(r"^[-*] \[[^\]]+\]\(#", s):
            continue
        낸.append("%d\t%s" % (n, s))
    return "\n".join(낸) + "\n"


def 둘째읽기(회, 레터):
    """한 번 읽고 끝내는 규칙에 걸리나: 둘째 회."""
    return 회 > 회상한


def 준비(글, 장부, 회=1, 레터이름="레터_초안.md"):
    """구조 검사 자리(막음 지표 먼저 · 표시 지표 다음) → 준비 dict."""
    원고 = (장부 or {}).get("원고") or []
    값 = 레터구조.지표(글, (), 원고)
    자리들 = []
    for 키, x in (값.get("항목") or {}).items():
        for z in x.get("자리") or []:
            자리들.append({"지표": 키, "이름": x.get("이름"), "원칙": x.get("원칙"), "등급": x.get("등급"), "넘음": bool(x.get("넘음")),
                        "줄": z.get("줄"), "말": z.get("말"), "글": z.get("글"), "몫": z.get("몫")})
    자리들.sort(key=lambda z: (0 if (z["등급"] == "막음" and z["넘음"]) else 1, z.get("줄") or 0))
    return {"형식": 준비형식, "판": 판, "회": 회, "레터": 레터이름, "글해시": _sha(글), "산문글자": 값.get("산문글자"), "문장": 값.get("문장"),
            "구조한줄": 레터구조.한줄(값), "구조": 자리들,
            "읽을것": "3분 레터와 본편의 산문(「# 부록」 앞) — 표 · 부록 · 숫자의 옳고 그름은 보지 않는다"}


# ══════════════════════════════════════════════════════════════════ 검사 — 표시 파일
def 검사(표시, 글, 장부):
    """표시 파일을 검사하고 줄 · 절 · 몫 · 원문(글자 그대로)을 단다 → {"표시": [...], "거절": [(번호, 까닭)], "경보": [...]}.
    셋만 본다 — 원문이 초안에 글자 그대로 있다 · 숫자 조건 · 합쇼체 끝. 겹치는 원문은 앞의 것만 받는다. 거절된 표시는 옮기지 않는다."""
    거절, 낸 = [], []
    if not isinstance(표시, dict) or not isinstance(표시.get("표시"), list):
        return {"표시": [], "거절": [(0, "표시 파일 꼴이 아니다 — {\"표시\": [...]}")], "경보": []}
    줄들 = 글.split("\n")
    판정 = 레터구조.원고판((장부 or {}).get("원고") or [])
    맵 = 장부글(장부)
    쓴자리 = []
    for i, x in enumerate(표시["표시"], 1):
        y = dict(x) if isinstance(x, dict) else {}
        왜 = []
        원 = y.get("원문")
        자 = 원문찾기(글, 원.strip(), y.get("줄")) if isinstance(원, str) and len(원.strip()) >= 4 else None
        if not 자:
            왜.append("원문을 초안 본문에서 글자 그대로 찾지 못했다(부록 · 표는 다루지 않는다)")
        else:
            a, b, 원2, _n = 자
            y["원문"], y["줄"], y["_자리"] = 원2, 글.count("\n", 0, a) + 1, [a, b]
            if any(not (b <= c or d <= a) for c, d in 쓴자리):
                왜.append("앞 표시와 원문이 겹친다")
            y["절"] = 절찾기(줄들, y["줄"])
            y["몫"] = 몫가르기(판정, y["원문"])
        고 = y.get("고친문장")
        if 고 is not None and not isinstance(고, str):
            왜.append("고친문장은 글 · 빈 글 · null 가운데 하나")
        elif isinstance(고, str) and 고.strip():
            y["고친문장"] = 고.strip()
            편, 못 = 펴기(y["고친문장"], 맵)
            if 못:
                왜.append("장부에 없는 자리표시 %s" % " · ".join(못[:3]))
            if 자:
                왜 += 숫자조건(y["원문"], 편)
            왜 += 합쇼조건(편)
        elif isinstance(고, str):
            y["고친문장"] = ""
        if 왜:
            거절.append((i, " · ".join(왜)))
            y["처리"], y["거절"] = "거절", 왜
        else:
            쓴자리.append(tuple(y["_자리"]))
        낸.append(y)
    return {"표시": 낸, "거절": 거절, "경보": []}


# ══════════════════════════════════════════════════════════════════ 원고 묶음
def 묶음읽기(회차):
    낸 = collections.OrderedDict()
    for p in sorted(glob.glob(os.path.join(회차, "_raw", "레터원고", "*.json"))):
        n = os.path.basename(p)
        if n.startswith("_"):
            continue
        d = _읽기(p)
        if isinstance(d, dict):
            낸[n] = d
    return 낸


def _잎들(d, 길=(), 맨위=True):
    if isinstance(d, dict):
        for k, v in d.items():
            if isinstance(k, str) and (k.startswith("_") or (맨위 and k in _안넣는키)):
                continue
            for x in _잎들(v, 길 + (k,), False):
                yield x
    elif isinstance(d, list):
        for i, v in enumerate(d):
            for x in _잎들(v, 길 + (i,), False):
                yield x
    elif isinstance(d, str):
        yield 길, d


def _길쓰기(d, 길, 값):
    for k in 길[:-1]:
        d = d[k]
    d[길[-1]] = 값


def _문장자리(t):
    """글의 문장 자리 [(시작, 끝)] — 레터와 같은 가름(마침표 · 물음표 뒤 빈칸)."""
    낸, i = [], 0
    for m in _문장끝.finditer(t):
        낸.append((i, m.start()))
        i = m.end()
    낸.append((i, len(t)))
    return [(a, b) for a, b in 낸 if t[a:b].strip()]


def _변형들(e):
    """레터가 원고 조각에 거는 말 바꿈(옛말 → 지금 말 · 독자 말)까지 견줄 꼴들."""
    낸 = [e]
    try:
        import 레터문장 as _M                                 # noqa: PLC0415 — 결론 줄 대조와 같은 차례(옛말 → 독자 말 → 조어)
        낸.append(_M._결론독자말(e))
    except Exception:                                          # noqa: BLE001
        pass
    return {_맨(x) for x in 낸 if x}


class 묶음색인:
    """원고 묶음의 잎 글을 문장 자리(한 문장 ~ 이어진 세 문장)마다 장부 글로 편 꼴로 색인한다 — 레터의 원고 문장이 묶음의 어느 자리에서
    왔나를 찾는다. 잎을 고치면 그 잎만 다시 색인한다."""

    def __init__(self, 묶음들, 맵, 폭=3):
        self.묶음들, self.맵, self.폭 = 묶음들, 맵, 폭
        self.칸 = []
        for 이름, d in 묶음들.items():
            for 길, 잎 in _잎들(d):
                self._넣기(이름, 길, 잎)

    def _넣기(self, 이름, 길, 잎):
        if len(잎) < 8:
            return
        자 = _문장자리(잎)
        for k in range(len(자)):
            for 폭 in range(1, min(self.폭, len(자) - k) + 1):
                a, b = 자[k][0], 자[k + 폭 - 1][1]
                raw = 잎[a:b]
                for 어림 in ((False, True) if "{" in raw else (False,)):
                    e, 못 = 펴기(raw, self.맵, 어림)
                    맨들 = _변형들(re.sub(r"\{[^{}]*\}", "", e)) if 못 else _변형들(e)
                    self.칸.append({"묶음": 이름, "길": list(길), "잎": 잎, "a": a, "b": b, "옛": raw, "어림": 어림, "맨들": 맨들,
                                   "못": bool(못), "폭": 폭})

    def 다시(self, 이름, 길, 잎):
        self.칸 = [c for c in self.칸 if not (c["묶음"] == 이름 and c["길"] == list(길))]
        self._넣기(이름, tuple(길), 잎)

    def 찾기(self, 원문):
        """원문(레터 글자)을 쓴 묶음 자리 → {"묶음", "길", "잎", "a", "b", "옛", "어림", "닮음"} 또는 None. 편 꼴이 같은 자리가 하나면 그것,
        없으면 닮음 0.92 이상이고 둘째 자리보다 0.03 넘게 높은 하나."""
        목표 = _맨(원문)
        같 = [c for c in self.칸 if not c["못"] and 목표 in c["맨들"]]
        자리 = {(c["묶음"], tuple(c["길"]), c["a"], c["b"]) for c in 같}
        if len(자리) == 1:
            return dict(같[0], 닮음=1.0)
        if len(자리) > 1:
            return None                                       # 같은 글이 묶음 두 자리에 — 어느 쪽인지 모른다(사람 몫)
        후보 = []
        for c in self.칸:
            for m in c["맨들"]:
                if abs(len(m) - len(목표)) <= max(8, len(목표) // 6):
                    r = difflib.SequenceMatcher(None, m, 목표).ratio()
                    if r >= 0.85:
                        후보.append((r, c))
        if not 후보:
            return None
        후보.sort(key=lambda t: -t[0])
        r0, c0 = 후보[0]
        둘째 = next((r for r, c in 후보[1:] if (c["묶음"], c["길"], c["a"]) != (c0["묶음"], c0["길"], c0["a"])), 0)
        return dict(c0, 닮음=round(r0, 3)) if r0 >= 0.92 and r0 - 둘째 > 0.03 else None


    def 찾기들(self, 원문):
        """`찾기` 와 같되, 같은 문장이 묶음 여러 자리에 똑같이(자리표시까지) 있으면 그 자리를 모두 목록으로 낸다.
        기준 시나리오의 줄거리는 `시나리오이야기` 와 `서술.세계서술` 에 함께 있어 하나로 못 골랐다(1.4.0)."""
        하나 = self.찾기(원문)
        if 하나:
            return [하나]
        자리 = {}
        for c in self.칸:
            if not c["못"] and _맨(원문) in c["맨들"]:
                자리.setdefault((c["묶음"], tuple(c["길"]), c["a"], c["b"]), dict(c, 닮음=1.0))
        return list(자리.values()) if len({_맨(c["옛"]) for c in 자리.values()}) == 1 and len({k[:2] for k in 자리}) == len(자리) else []


def 자리되돌림(새글, 옛raw, 맵, 어림=False):
    """고친 문장(글자로 쓴 값)을 묶음에 적을 꼴로 — 옛 문장의 자리표시가 편 글이 새 글에 있으면 그 자리표시로 되돌린다(긴 글부터)."""
    자리 = []
    for m in 맵._N._자리표.finditer(옛raw):
        g = 맵.풀기(m.group(1), m.group(2), 어림)
        if g:
            자리.append((m.group(0), g))
    out = 새글
    남은 = []
    for 원자리, g in sorted(자리, key=lambda t: -len(t[1])):
        a, b = _밖찾기(out, g)
        if a is None:
            남은.append((원자리, g))
            continue
        out = out[:a] + 원자리 + out[b:]
    # 부호를 떼고 방향을 낱말로 쓴 값(「−12%」 → 「12% 줄어든다」) — 음수 값은 「{음 키|꼴}」(장부의 부호 뒤집기 셈)로 되돌린다.
    # 양수에도 부호를 찍는 꼴(장부에 「+」 로 시작하는 글이 있는 꼴)은 뒤집으면 「+」 가 붙으므로 되돌리지 않는다(글자 숫자로 남아 거절된다)
    # 1.1.19 — 부호를 늘 찍는 꼴(「증N」 · 「퍼pN」 — 「+14.0%」 · 「−3.4%」)에서 부호를 뗀 값은 부호와 상관없이 크기 꼴 「{키|폭N}」 · 「{키|폭pN}」 으로
    # 되돌린다(방향은 교열자가 쓴 낱말이 말한다 · 연산 자리표시도 같다). 이 꼴에 「{음 …}」 을 쓰면 「+」 가 붙으므로 아래 길로 가지 않는다
    부호꼴 = {f for (k, f), g in 맵.글.items() if g.startswith("+")}
    for 원자리, g in 남은:
        m = 맵._N._자리표.fullmatch(원자리)
        안, 꼴 = m.group(1).strip(), 맵.꼴고름(m.group(1), m.group(2))
        폭 = 크기꼴(꼴)
        if 폭:
            if g.startswith(("+", "−", "-")):
                a, b = _밖찾기(out, g[1:])
                if a is not None:
                    out = out[:a] + "{%s|%s}" % (안, 폭) + out[b:]
            continue
        if not g.startswith(("−", "-")):
            continue
        if not 꼴 or 꼴 in 부호꼴 or 안.split()[0] in 맵._N._연산:
            continue
        a, b = _밖찾기(out, g[1:])
        if a is not None:
            out = out[:a] + "{음 %s|%s}" % (안, 꼴) + out[b:]
    return out


def _밖찾기(out, g):
    """out 에서 숫자 글 g 의 첫 자리(앞뒤가 숫자가 아니고 자리표시 「{…}」 밖) → (a, b) 또는 (None, None)."""
    for m in re.finditer(r"(?<![\d.,−\-+])" + re.escape(g) + r"(?![\d])", out):
        if out.rfind("{", 0, m.start()) <= out.rfind("}", 0, m.start()):
            return m.start(), m.end()
    return None, None


def 묶음조건(옛raw, 새raw, 맵=None):
    """묶음에 적을 새 글 — 자리표시는 옛 글의 것 안에서, 자리표시 밖의 숫자는 옛 글의 자리표시 밖 숫자 안에서 → 걸림 [].
    자리되돌림이 낸 두 바꿈은 옛 자리표시의 것으로 본다 — 「{음 키|꼴}」(옛 글의 키) · 크기 꼴 「{키|폭N}」 · 「{키|폭pN}」(옛 글의 같은 키가
    부호를 늘 찍는 꼴 「증N」 · 「퍼pN」 — 꼴이 안 적혔으면 맵이 고르는 꼴)."""
    표 = _자리표식()
    옛자, 새자 = collections.Counter(m.group(0) for m in 표.finditer(옛raw)), collections.Counter(m.group(0) for m in 표.finditer(새raw))
    옛안 = {m.group(1).strip() for m in 표.finditer(옛raw)}
    옛꼴 = collections.defaultdict(set)
    for m in 표.finditer(옛raw):
        옛꼴[m.group(1).strip()].add(맵.꼴고름(m.group(1), m.group(2)) if 맵 is not None else (m.group(2) or "").strip())

    def 되돌린것(k):
        f = 표.fullmatch(k)
        if not f:
            return False
        안, 꼴 = f.group(1).strip(), (f.group(2) or "").strip()
        if re.match(r"^음 ", 안) and 안[2:].strip() in 옛안:
            return True
        return bool(꼴) and any(크기꼴(o) == 꼴 for o in 옛꼴.get(안, ()))
    걸 = ["옛 문장에 없는 자리표시 %s" % k for k in 새자 if k not in 옛자 and not 되돌린것(k)]
    옛밖 = {_수(x) for x in _덩이.findall(표.sub(" ", 옛raw))}
    걸 += ["자리표시 밖의 새 숫자 「%s」" % x for x in _덩이.findall(표.sub(" ", 새raw)) if _수(x) not in 옛밖]
    return 걸


def 묶음고침(묶음들, 찾은, 고친, 맵):
    """찾은 자리(묶음 · 길 · 잎의 [a, b))를 고친 문장으로 → (바뀐 잎, 새 raw) 또는 (None, 까닭). 고친 = "" 이면 지운다(이웃 빈칸 하나와 함께)."""
    잎, a, b = 찾은["잎"], 찾은["a"], 찾은["b"]
    if 고친 == "":
        if b < len(잎) and 잎[b:b + 1].isspace():
            b += 1
        elif a > 0 and 잎[a - 1:a].isspace():
            a -= 1
        새잎 = 잎[:a] + 잎[b:]
        if not 새잎.strip():
            return None, "지우면 원고 문단이 빈다(원고 요건) — 사람 몫"
        return 새잎, {"앞": 잎[max(0, a - 30):a], "옛": 잎[a:b], "새": ""}
    새raw = 자리되돌림(고친, 찾은["옛"], 맵, 찾은.get("어림"))
    걸 = 묶음조건(찾은["옛"], 새raw, 맵)
    if 걸:
        return None, " · ".join(걸)
    끝 = 찾은["옛"][len(찾은["옛"].rstrip()):]
    return 잎[:a] + 새raw.rstrip() + 끝 + 잎[b:], {"앞": 잎[max(0, a - 30):a], "옛": 잎[a:b], "새": 새raw.rstrip() + 끝}


def _묶음자리(묶음들, 색인, x, 맵):
    """표시 하나의 고친 문장을 묶음에서 찾고 고친 잎을 짓는다 → ([(찾은, 잎)], 까닭). 같은 문장이 여러 자리에 똑같이 있으면 모두 고친다.
    한 자리라도 값 해시 안의 칸이거나 고치지 못하면 빈 목록."""
    찾은들 = 색인.찾기들(x["원문"])
    if not 찾은들:
        return [], "원고 묶음에서 이 문장의 자리를 찾지 못했다"
    값 = next((c["길"][0] for c in 찾은들 if c["길"] and c["길"][0] in 값칸), None)
    if 값:
        return [], "값 해시 안의 칸(%s)이다 — 교열은 고치지 않는다" % 값
    낸, 까 = [], ""
    for 찾은 in 찾은들:
        잎, 까 = 묶음고침(묶음들, 찾은, x["고친문장"], 맵)
        if 잎 is None:
            return [], 까
        낸.append((찾은, 잎))
    return 낸, 까


def 요건거절(회차, 가정, 장부, 표시들, 새묶음, 맵, 원고):
    """1.1.15 — 묶음으로 간 다시 쓰기가 원고 요건(블록 요건 — 「밖」 판정 키 · 「한계」 두 문장 · 줄의 가정 · 결과 키 …)을 깨나.
    옛 묶음 · 새 묶음을 메모리에서 가정에 넣고 장부의 요건(`원고요건.요건`)으로 대조해 새로 생긴 누락만 본다(넣기 · 게이트 ⑭ 와 같은 대조).
    누락을 낸 표시는 하나씩 옛 묶음에 얹어 가린다. 하나로 가려지지 않으면(둘이 함께 낸 누락) 그 자리 절의 묶음 표시 모두
    → ({표시 번호(1부터): [까닭]}, [알림])."""
    import copy                                               # noqa: PLC0415
    요 = ((장부 or {}).get("원고요건") or {}).get("요건") or []
    if not isinstance(가정, dict):
        return {}, ["가정 파일을 찾지 못해 묶음 다시 쓰기의 원고 요건을 대조하지 않았다(`--가정`)"]
    if not 요:
        return {}, ["장부에 원고 요건이 없어 묶음 다시 쓰기의 원고 요건을 대조하지 않았다"]
    import 레터                                               # noqa: PLC0415
    import 레터원고 as _W                                     # noqa: PLC0415

    def 누락(묶):
        g, _보, _바 = _W.넣기(copy.deepcopy(가정), [(n, copy.deepcopy(d)) for n, d in 묶.items()], None, 방식="묶음우선")
        return {(x.get("자리"), x.get("까닭")) for x in _W.대조(g, 요, 레터.원고검사)}
    try:
        옛묶 = 묶음읽기(회차)
        옛누 = 누락(옛묶)
        새누 = 누락(새묶음) - 옛누
    except Exception as e:                                    # noqa: BLE001
        return {}, ["묶음 다시 쓰기의 요건 대조를 돌리지 못했다(%s: %s)" % (type(e).__name__, ("%s" % e)[:120])]
    if not 새누:
        return {}, []
    묶표 = [(i, x) for i, x in enumerate(표시들, 1) if x.get("처리") == "묶음"]
    낸 = {}
    for i, x in 묶표:
        한 = copy.deepcopy(옛묶)
        고친, _까 = _묶음자리(한, 묶음색인(한, 맵), x, 맵)
        if not 고친:
            continue
        for 찾은, 잎 in 고친:
            _길쓰기(한[찾은["묶음"]], 찾은["길"], 잎)
        z = (누락(한) - 옛누) & 새누
        if z:
            낸[i] = ["원고 요건 — %s: %s" % (a, b) for a, b in sorted(z)]
    가린 = {k for v in 낸.values() for k in v}
    남 = [(a, b) for a, b in sorted(새누) if "원고 요건 — %s: %s" % (a, b) not in 가린]
    for a, b in 남:                                            # 함께 낸 누락 — 그 자리(Narrative.절글.<절>)를 고친 묶음 표시 모두
        자리말 = "%s" % a
        for i, x in 묶표:
            길 = ".".join("%s" % k for k in (x.get("길") or []))
            길들 = (길, "Narrative." + 길)                      # 묶음의 맨 위 「절글」 은 가정의 Narrative.절글 로 들어간다
            if 자리말 and any(g == 자리말 or g.startswith(자리말 + ".") for g in 길들):
                낸.setdefault(i, []).append("원고 요건(함께 고친 문장과) — %s: %s" % (a, b))
    알림 = ["묶음 다시 쓰기가 낸 요건 누락을 표시로 가르지 못했다 — %s: %s" % (a, b) for a, b in 남 if not any(
        "%s: %s" % (a, b) in w for v in 낸.values() for w in v)]
    return 낸, 알림


def 옮김(결, 묶음들, 맵):
    """검사를 지난 표시를 옮긴다 — 원고 칸은 묶음(자리를 찾으면), 그 밖은 남김 → 바뀐 묶음 이름 집합."""
    색인 = 묶음색인(묶음들, 맵)
    바뀐 = set()
    for x in 결["표시"]:
        if x.get("처리") == "거절":
            continue
        if x.get("고친문장") is None:
            x["처리"] = "표시만"
            continue
        if x.get("몫") != "원고":
            x["처리"], x["남은까닭"] = "남김", "원고 칸이 아니다(코드 · 섞임 문장은 교열이 고치지 않는다 — 사람 몫)"
            continue
        고친, 까 = _묶음자리(묶음들, 색인, x, 맵)
        if not 고친:
            x["처리"], x["남은까닭"] = "남김", 까
            continue
        for 찾은, 잎 in 고친:
            _길쓰기(묶음들[찾은["묶음"]], 찾은["길"], 잎)
            색인.다시(찾은["묶음"], 찾은["길"], 잎)
            바뀐.add(찾은["묶음"])
        찾은 = 고친[0][0]
        x.update({"처리": "묶음", "묶음": 찾은["묶음"], "길": 찾은["길"], "닮음": 찾은["닮음"], "바꿈": 까, "자리수": len(고친)})
    return 바뀐


def 셈(표시들, 글):
    자 = len(re.sub(r"\s", "", "\n".join(t for _n, t in 레터구조.읽기(글)["본편"])))
    처 = collections.Counter(x.get("처리") or "?" for x in 표시들)
    return collections.OrderedDict([
        ("산문글자", 자), ("표시", len(표시들)), ("만자당", round(len(표시들) * 10000.0 / max(자, 1), 1)),
        ("유형", dict(collections.Counter(x.get("유형") or "?" for x in 표시들))),
        ("몫", dict(collections.Counter(x.get("몫") or "?" for x in 표시들))),
        ("처리", dict(처)), ("고친", 처.get("묶음", 0)), ("남은", sum(처.get(k, 0) for k in 남은처리)),
    ])


def _묶음해시(회차):
    h = hashlib.sha256()
    for n, d in 묶음읽기(회차).items():
        h.update(n.encode("utf-8"))
        h.update(json.dumps(d, ensure_ascii=False, sort_keys=True).encode("utf-8"))
    return h.hexdigest()


def 고침(회차, 표시경로, 장부경로=None, 쓰기=True, 말=print, 가정경로=None):
    """표시 파일 하나를 옮긴다 → 고침 기록 dict. 원고 칸 → 원고 묶음(넣기부터 다시) · 나머지 → 남은 목록.
    가정 파일이 있으면 묶음 고침을 메모리에서 넣어 원고 요건으로 대조하고 새 누락을 낸 표시는 거절한다(남은 목록 · 사람 몫)."""
    표시 = _읽기(표시경로)
    if not isinstance(표시, dict):
        raise ValueError("표시 파일을 읽지 못했다: %s" % 표시경로)
    회 = int(표시.get("회") or 1)
    if 둘째읽기(회, 표시.get("레터")):
        raise ValueError(한회글)
    레터p = os.path.join(회차, 표시.get("레터") or "레터_초안.md")
    글 = _글읽기(레터p)
    장부 = _읽기(장부경로 or os.path.join(회차, "레터_초안.장부.json"), {}) or {}
    if 표시.get("글해시") != _sha(글):
        raise ValueError("표시의 글해시가 없거나 지금 %s 과 다르다 — 준비 파일의 글해시를 적고 지금 판으로 읽는다" % os.path.basename(레터p))
    가정p = 가정경로 or 가정찾기(회차)
    가정 = _읽기(가정p) if 가정p else None
    가정 = 가정 if isinstance(가정, dict) else None
    __import__("용어").가정통화(가정)               # 통화 이름이 든 용어의 우리말을 레터와 같게(용어표 「통화우리말」)
    결 = 검사(표시, 글, 장부)
    맵 = 장부글(장부)
    경보 = []
    for _돌 in range(10):
        for x in 결["표시"]:
            if x.get("처리") != "거절":
                x["처리"] = None
            for k in ("남은까닭", "묶음", "길", "닮음", "바꿈", "자리수"):
                x.pop(k, None)
        묶음들 = 묶음읽기(회차)
        바뀐 = 옮김(결, 묶음들, 맵)
        if not (바뀐 and 가정):
            break
        걸, 알 = 요건거절(회차, 가정, 장부, 결["표시"], 묶음들, 맵, 장부.get("원고") or [])
        경보 += [w for w in 알 if w not in 경보]
        if not 걸:
            break
        for i, 까 in sorted(걸.items()):
            x = 결["표시"][i - 1]
            결["거절"].append((i, " · ".join(까)))
            x["처리"], x["거절"] = "거절", list(x.get("거절") or []) + 까
    기록 = collections.OrderedDict([("형식", 고침형식), ("판", 판), ("회", 회), ("레터", 표시.get("레터") or "레터_초안.md"),
                                    ("글해시", _sha(글)), ("일시", datetime.datetime.now().replace(microsecond=0).isoformat()),
                                    ("셈", 셈(결["표시"], 글)), ("바뀐묶음", sorted(바뀐)), ("거절", 결["거절"]), ("경보", 경보),
                                    ("표시", [{k: v for k, v in x.items() if not k.startswith("_")} for x in 결["표시"]])])
    if 쓰기:
        if 바뀐:
            뒤곳 = os.path.join(회차, 곳, "묶음_전_%d" % 회)
            os.makedirs(뒤곳, exist_ok=True)
            for n in 바뀐:
                src, dst = os.path.join(회차, "_raw", "레터원고", n), os.path.join(뒤곳, n)
                if not os.path.exists(dst):
                    with open(src, "rb") as f, open(dst, "wb") as g:
                        g.write(f.read())
                _쓰기(src, 묶음들[n])
        기록["묶음해시"] = _묶음해시(회차)
        _쓰기(os.path.join(회차, 곳, "고침_%d.json" % 회), 기록)
        d = 남은(회차, 장부경로)
        _쓰기(os.path.join(회차, 곳, "남은목록.json"), d)
        with io.open(os.path.join(회차, 곳, "남은목록.md"), "w", encoding="utf-8", newline="\n") as f:
            f.write(남은글(d))
    c = 기록["셈"]["처리"]
    말("교열 고침 %d회 — 표시 %d · 묶음 %d(파일 %d) · 표시만 %d · 거절 %d · 남김 %d" % (
        회, 기록["셈"]["표시"], c.get("묶음", 0), len(바뀐), c.get("표시만", 0), c.get("거절", 0), c.get("남김", 0)))
    if 바뀐:
        말("  원고 묶음이 바뀌었다 — 넣기부터 다시 돈다(`회차실행.py --부터 넣기 --까지 게이트`)")
    return 기록


# ══════════════════════════════════════════════════════════════════ 남은 목록 · 확인
def 고침들(회차):
    낸 = []
    for p in glob.glob(os.path.join(회차, 곳, "고침_*.json")):
        d = _읽기(p)
        if isinstance(d, dict):
            낸.append(d)
    return sorted(낸, key=lambda d: int(d.get("회") or 0))


def 표시들(회차):
    낸 = []
    for p in glob.glob(os.path.join(회차, 곳, "표시_*.json")):
        d = _읽기(p)
        if isinstance(d, dict):
            낸.append((int(d.get("회") or 0), p, d))
    return sorted(낸, key=lambda t: t[0])


def 남은(회차, 장부경로=None):
    """고친 뒤에 남은 표시 → 남은 목록 dict. 고침 기록의 표시만 · 거절 · 남김 + 지금 초안의 막음 지표 자리."""
    고 = 고침들(회차)
    p = os.path.join(회차, "레터_초안.md")
    글 = _글읽기(p) if os.path.isfile(p) else ""
    남 = [dict(x, 출처="%s회 고침" % g.get("회")) for g in 고 for x in g.get("표시") or [] if x.get("처리") in 남은처리]
    구조남 = []
    if 글:
        장부 = _읽기(장부경로 or os.path.join(회차, "레터_초안.장부.json"), {}) or {}
        값 = 레터구조.지표(글, (), 장부.get("원고") or [])
        for 등, n, 항, 조 in 레터구조.막음걸림(값, 뺄=()):
            구조남.append({"줄": n, "항목": 항, "글": 조, "등급": 등})
    return collections.OrderedDict([("형식", 남은형식), ("판", 판), ("회", [g.get("회") for g in 고]), ("남은", 남), ("구조", 구조남),
                                    ("셈", {"표시": len(남), "구조": len(구조남)})])


def _칸(s, n=None):
    s = re.sub(r"\s+", " ", "%s" % ("" if s is None else s)).replace("|", "/").strip()
    return (s[:n] + "…") if n and len(s) > n else s


def 남은글(d):
    줄 = ["# 교열 — 남은 표시(사람 몫)", "", "교열을 한 번 돈 뒤에도 남은 문장이다. 고친 문장이 조건에 맞지 않았거나(거절), 옮길 길이 없었거나(남김),",
         "교열자가 고친 문장을 내지 않은(표시만) 문장이다.", "",
         "| 줄 | 절 | 원문 | 유형 | 원칙 | 몫 | 까닭 | 남은 까닭 |", "|---:|---|---|---|---|---|---|---|"]
    for x in d.get("남은") or []:
        줄.append("| %s | %s | %s | %s | %s | %s | %s | %s |" % (
            x.get("줄") or "", _칸(x.get("절"), 24), _칸(x.get("원문"), 180), x.get("유형") or "—",
            " · ".join("%s" % n for n in x.get("원칙") or []) or "—", x.get("몫") or "—", _칸(x.get("까닭"), 80),
            _칸(x.get("남은까닭") or " · ".join(x.get("거절") or []) or x.get("처리"), 80)))
    if d.get("구조"):
        줄 += ["", "## 지금 초안에 남은 구조 검사 막음 자리", "", "| 줄 | 등급 | 항목 | 글 |", "|---:|---|---|---|"]
        for x in d["구조"]:
            줄.append("| %s | %s | %s | %s |" % (x.get("줄"), x.get("등급"), _칸(x.get("항목"), 80), _칸(x.get("글"), 120)))
    return "\n".join(줄) + "\n"


def 확인(회차):
    """회차실행 「교열」 단계 — 기록이 섰나(판단 구간 L2 의 산출을 읽기만 한다) → (rc, 줄들).
    0 = 표시 · 고침 기록이 섰고, 원고 묶음을 고쳤으면 그 뒤 초안을 다시 지었다. 1 = 기록이 없거나 덜 돌았다(사슬이 멈춘다).
    남은 표시는 사람 몫 목록이라 막지 않는다."""
    if not 표시들(회차):
        return 1, ["교열 기록이 없다 — 판단 구간(교열 검토 · `.claude/갈래/L2_레터교열.md`): 준비 → 교열자 표시 → 고침"]
    고 = 고침들(회차)
    if not 고:
        return 1, ["고침 기록이 없다 — `레터교열.py 고침 _raw/교열/표시_1.json`"]
    g = 고[-1]
    s = g.get("셈") or {}
    줄 = ["%s회 — 지적 %s(만 자당 %s) · 고친 %s · 남은 %s · 묶음 파일 %d" % (
        g.get("회"), s.get("표시"), s.get("만자당"), s.get("고친"), s.get("남은"), len(g.get("바뀐묶음") or []))]
    p = os.path.join(회차, "레터_초안.md")
    같음 = os.path.isfile(p) and _sha(_글읽기(p)) == g.get("글해시")
    if g.get("바뀐묶음") and 같음:
        줄.append("원고 묶음을 고쳤는데 초안을 다시 짓지 않았다 — `회차실행.py --부터 넣기 --까지 게이트`")
        return 1, 줄
    if not g.get("바뀐묶음") and not 같음:
        줄.append("고침이 읽은 초안과 지금 초안이 다르다 — 지금 초안으로 교열을 다시 한다(`준비 레터_초안.md --회 1`)")
        return 1, 줄
    if g.get("묶음해시") != _묶음해시(회차):
        줄.append("고침 뒤 원고 묶음이 또 바뀌었다(교열을 거치지 않은 원고) — 교열을 다시 한다")
        return 1, 줄
    남p = os.path.join(회차, 곳, "남은목록.json")
    남 = (_읽기(남p) or {}).get("셈") or {}
    줄.append("남은 표시 %s · 남은 구조 막음 자리 %s(사람 몫 — _raw/교열/남은목록.md)" % (남.get("표시", 0), 남.get("구조", 0)))
    return 0, 줄


# ══════════════════════════════════════════════════════════════════ 명령
def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(allow_abbrev=False, description="레터 교열 검토 — 준비 · 검사 · 고침 · 남은 · 확인")
    ap.add_argument("일", choices=("준비", "검사", "고침", "남은", "확인"))
    ap.add_argument("대상", nargs="*", help="준비: 레터(.md) · 검사 · 고침: 표시 파일")
    ap.add_argument("--회차", default=".", help="회차 폴더(기본 지금 폴더)")
    ap.add_argument("--장부", default=None, help="레터 장부(기본 회차의 레터_초안.장부.json)")
    ap.add_argument("--회", type=int, default=None, help="준비: 1(초안을 새로 지었으면 다시 1)")
    ap.add_argument("--가정", default=None, help="검사 · 고침: 가정 파일(기본 — 회차 폴더의 가정_*.json · 예시 · 템플릿 뺌). 원고 요건 대조에 쓴다")
    a = ap.parse_args()
    회차 = os.path.abspath(a.회차)
    장부p = a.장부 or os.path.join(회차, "레터_초안.장부.json")
    if a.일 == "준비":
        레터p = os.path.join(회차, a.대상[0]) if a.대상 else os.path.join(회차, "레터_초안.md")
        회 = a.회 or (len(고침들(회차)) + 1)
        if 둘째읽기(회, 레터p):
            print("교열 준비 — %s" % 한회글)
            return 2
        글 = _글읽기(레터p)
        d = 준비(글, _읽기(장부p, {}) or {}, 회, os.path.relpath(레터p, 회차).replace("\\", "/"))
        _쓰기(os.path.join(회차, 곳, "준비_%d.json" % 회), d)
        with io.open(os.path.join(회차, 곳, "산문_%d.txt" % 회), "w", encoding="utf-8", newline="\n") as f:
            f.write(산문보기(글))
        막 = [z for z in d["구조"] if z["등급"] == "막음" and z["넘음"]]
        print("교열 준비 %d회 — %s · 산문 %s자 · 문장 %s · 구조 자리 %d(막음 %d) → %s" % (
            회, d["레터"], format(d["산문글자"] or 0, ","), d["문장"], len(d["구조"]), len(막),
            os.path.join(곳, "준비_%d.json" % 회)))
        print(d["구조한줄"])
        return 0
    if a.일 in ("검사", "고침"):
        if not a.대상:
            print("표시 파일을 준다")
            return 2
        p = a.대상[0] if os.path.isabs(a.대상[0]) else os.path.join(회차, a.대상[0])
        가정p = os.path.abspath(a.가정) if a.가정 else None
        쓰 = a.일 == "고침"
        try:
            g = 고침(회차, p, 장부p, 쓰기=쓰, 말=print if 쓰 else (lambda *_a: None), 가정경로=가정p)
        except ValueError as e:
            print("교열 %s — %s" % (a.일, e))
            return 2
        if not 쓰:
            몫 = collections.Counter(x.get("몫") or "?" for x in g["표시"] if x.get("처리") != "거절")
            print("교열 검사 — 표시 %d · 거절 %d · 경보 %d · 몫 %s" % (len(g["표시"]), len(g["거절"]), len(g["경보"]),
                                                           " · ".join("%s %d" % kv for kv in 몫.items())))
            for w in g["경보"]:
                print("  경보 %s" % w)
        for i, w in g["거절"]:
            print("  거절 %d — %s" % (i, w))
        if g["거절"] and not 쓰:                              # 거절 뒤 고쳐 다시 검사하는 횟수 상한(`발동장부.다시돌기상한` · 회마다)
            import 발동장부                                   # noqa: PLC0415
            if not 발동장부.회차안(p, 회차):                   # 회차 밖 표시 파일(사본 · 시험)은 회차 기록에 적지 않는다
                print("  시험 검사(표시 파일이 회차 밖) — 다시 검사 횟수에 세지 않았다(회차 기록에 적지 않음)")
                return 1
            회, 줄들 = 발동장부.다시돌기적기(os.path.join(회차, "_raw"), "교열검사:%s" % (g.get("회") or "?"),
                                       "거절 %d건: %s" % (len(g["거절"]), " · ".join(str(i) for i, _w in g["거절"][:12])))
            print("  " + 발동장부.다시돌기글("거절 표시를 고쳐 다시 검사", 회, 줄들,
                                       "거절 표시는 그대로 두고 고침으로 넘깁니다(거절은 옮기지 않고 남은 목록 · 사람 몫)"))
        return 1 if g["거절"] else 0
    if a.일 == "남은":
        d = 남은(회차, 장부p)
        _쓰기(os.path.join(회차, 곳, "남은목록.json"), d)
        with io.open(os.path.join(회차, 곳, "남은목록.md"), "w", encoding="utf-8", newline="\n") as f:
            f.write(남은글(d))
        print("교열 남은 목록 — 표시 %d · 구조 막음 자리 %d → %s" % (d["셈"]["표시"], d["셈"]["구조"], os.path.join(곳, "남은목록.md")))
        return 0
    rc, 줄 = 확인(회차)
    for x in 줄:
        print(x)
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
