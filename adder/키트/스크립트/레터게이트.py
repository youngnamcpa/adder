# -*- coding: utf-8 -*-
"""레터 게이트 (W7b) — 초안을 받아 배포 조건을 판정하고 최종 레터(.md · .html)를 낸다.

    python 스크립트/레터게이트.py 레터_초안.md -o 레터_회사.md --가정 가정.json
        [--장부 레터_초안.장부.json] [--점검 _raw/모델점검.json] [--마감 워크북마감.json] [--모순 _raw/모순장부.json] [--동결생략]

흐름의 자리 — 레터.py(초안 · 숫자 장부) → **이 게이트** → 최종 레터(md · HTML 한 파일 · 레터글꼴/). 교열은 레터가 선 뒤 따로 돈다(L2).
하나라도 걸리면 파일을 쓰지 않고 종료 코드 1. 막는 것은 넷이다. 문장 꼴은 막지 않는다(교열 몫).

  G1 같은 판: 자체검사 오류 0 · 경보 0(검토 의견으로 닫히지 않은 경보) · 승격 없는 critical 0 · 넘긴 몫 미결 0(`넘긴몫.py`).
     자체검사는 다시 돌리지 않는다. 사슬 기록(`_raw/자체검사.txt` · `_raw/모델점검.json`)을 입력 가정 해시 = 지금 가정일 때만 받는다.
     투자자 모드(가정 `메타.모드`)는 경보를 카드 · 세 질문으로 가르고 멈춤 · 확인 실패 · 사람 값만 막는다. 레터 장부의 가정 해시 = 지금 가정.
     워크북 마감 기록이 있으면 판정 「마감」
  G2 숫자 · 날짜 · 출처: 같은 가정으로 엔진을 다시 돌려 장부의 숫자를 키마다 다시 계산(1e-9) · 같은 꼴의 글이 장부 · 레터와 같다 ·
     값 꼴 숫자는 모두 장부에 · 원고 md(`_raw/레터원고/<절>.md`)에 손으로 적은 값 · 날짜 꼴 0. 출처나 날짜가 빈 사실은 펴기가 멈춘다
  G3 금지말: 권유(매수 · 저평가 · 상승 여력 …) · 평단 금지말 · 로컬 경로 · 사용자 폴더 이름 0. 과정 서술은 알림만
  G4 양식: 원고 절 · 소제목 · 놓을 블록 누락 0(초안 때 장부에 적힌 것) · DCF 적합성 경보면 고지 문단 두 곳
가격 성립 · 부록 · 주가 입력은 장부에 실린 입력이 회차 파일과 같은지 본다. 입력을 못 찾으면 「확인 못 함」 으로 미통과다.
`--동결생략` 은 픽스처 시험 전용이다(G1 을 보지 않고 출력에 적는다). 레터는 HTML 한 장(⑦-2 합본 — 민감도 격자가 있으면 움직이는 모듈).
"""
from __future__ import annotations

import argparse
import glob
import hashlib
import importlib
import io
import json
import os
import re
import filecmp
import shutil
import sys

여기 = os.path.dirname(os.path.abspath(__file__))
if 여기 not in sys.path:
    sys.path.insert(0, 여기)

값토큰 = re.compile(r"(?<![\w.,])[−\-+]?\d[\d,]*(?:\.\d+)?(?:조 원|억 원|만 원|억 달러|만 달러|억 유로|억 엔|%p|%|배|원|달러|엔|유로|명|일(?![가-힣]))")


def _원고뺀(글, 원고):
    글 = importlib.import_module("용어").풀이걷기(글)              # 첫 풀이(숫자 없는 용어 규칙 괄호)를 걷고 원고 조각을 뺀다
    조각 = set(원고 or [])
    for g in list(조각):                                       # 1.1.13 교열이 원고 문단의 한 문장만 고쳐도 빼도록 문장으로도 뺀다
        if g and len(g) >= 2:
            조각.update(s.strip() for s in re.split(r"(?<=[.?!])\s+", g) if len(s.strip()) >= 8)
    import 용어                                               # noqa: PLC0415  화면말: 원고 문장이 조립 때 쉬운 말로 바뀐 꼴도 뺀다
    조각.update(용어.화면글(용어.옛말로(g)[0]) for g in list(조각) if g and len(g) >= 8)
    for g in sorted(조각, key=len, reverse=True):
        if g and len(g) >= 2:
            글 = 글.replace(g, " ")
    return 글


def 자체검사확인(회차, 가정):
    """(오류수, 경보수, 출처 설명). 받지 못하면 (None, None, 까닭). 사슬 「자체검사」 단계의 결과(`_raw/자체검사.txt`)를
    실행 기록(입력 가정 전체 해시 = 지금 가정 · 결과 해시 = 파일 · `실행기록.확인`)으로 받는다. 게이트는 자체검사를 다시 돌리지 않는다.
    수와 보고됨은 해시로 확인된 본문에서 읽는다. 기록 요약의 줄은 본문에 그대로 있고 수가 본문과 같을 때만 쓴다.
    보고됨 수는 `자체검사보고됨`, 보고됨 번호는 `자체검사보고번호`, 줄은 `자체검사경보줄` · `자체검사오류줄` 에 둔다."""
    global 자체검사보고됨, 자체검사보고번호, 자체검사경보줄, 자체검사오류줄
    import 넘긴몫 as _넘                                      # noqa: PLC0415
    import 실행기록 as _기                                    # noqa: PLC0415
    import 자체검사 as _자                                    # noqa: PLC0415
    곳 = os.path.join(회차, "_raw", "자체검사.txt")
    기록, 걸 = _기.확인(곳, "자체검사", 가정, 전체만=True)    # 검토의견(글)이 경보를 닫으므로 값해시만 같으면 받지 않는다
    if 걸:
        return None, None, "; ".join(걸[:2])
    글 = io.open(곳, encoding="utf-8").read()
    m = re.findall(r"자체 검사 요약 — 오류 (\d+)건 · 경보 (\d+)건", 글)
    if not m:
        return None, None, "자체검사 본문에 요약 줄이 없다"
    오류, 경보 = int(m[-1][0]), int(m[-1][1])
    b = re.findall(r"보고됨\(미결\) (\d+)건", 글)
    요 = 기록.get("요약") or {}
    경보원 = list(요.get("경보줄") or [])
    자체검사오류줄 = list(요.get("오류줄") or [])
    자체검사경보줄 = _자._셀경보(경보원)
    if any(("%s" % x) not in 글 for x in 경보원 + 자체검사오류줄) or (len(자체검사오류줄), len(자체검사경보줄)) != (오류, 경보):
        return None, None, "자체검사 기록 요약의 줄이 본문과 다르다(본문 오류 %d · 경보 %d)" % (오류, 경보)
    자체검사보고됨 = int(b[-1]) if b else 0
    자체검사보고번호 = _넘.보고번호(글.split("\n"))
    return 오류, 경보, "자체검사 기록(입력 가정 해시 = 지금 가정)"


자체검사보고됨 = 0
자체검사보고번호 = set()
자체검사경보줄 = []
자체검사오류줄 = []


def 모순한계오류(오류줄):
    """자체검사 오류 줄 가운데 ㉟ 가 올린 모순 장부 critical 이 `모순장부.투자자한계` 인 것(투자자 모드 ⑤ 가 넘긴 몫 길로 돌린다)."""
    import 모순장부 as _모                                    # noqa: PLC0415
    한 = tuple(getattr(_모, "투자자한계", ()))
    낸 = []
    for g in 오류줄 or []:
        m = re.match(r"\s*\*\*\[(M-[\w-]+) · critical\b", "%s" % g)
        if m and m.group(1) in 한:
            낸.append(m.group(1))
    return 낸


def 한계절글(글):
    """레터의 「평가의 한계」 절(제목 줄부터 다음 같은 깊이 이상 제목 앞까지) 글. 없으면 빈 글."""
    줄 = (글 or "").split("\n")
    for i, x in enumerate(줄):
        m = re.match(r"^(#{2,3})\s+(?:\d+\.\s*)?평가의 한계\s*$", x.strip())
        if m:
            깊 = len(m.group(1))
            끝 = next((j for j in range(i + 1, len(줄)) if re.match(r"^#{1,%d}\s" % 깊, 줄[j])), len(줄))
            return "\n".join(줄[i:끝])
    return ""


def 정못빠짐(편, 가정, 가정경로, 덧줄=()):
    """투자자 모드 ⑤ 의 「정하지 못한 것」 줄 맞대기.
    줄 목록은 `넘긴몫.정하지못함목록` 에 덧줄(게이트가 더 본 경보)을 첫 줄 글이 겹치지 않게 더한 것.
    카드 없음 갈래 줄은 부록 E 그 표에서, 나머지는 레터 전체에서 독자 글(`레터.정못글`)을 글자 그대로 찾는다. 배분 판단은
    「평가의 한계」 절에도 있어야 한다. → (못목, 빠짐, 카드 없는 넘긴 줄 수, 「평가의 한계」 에 적힌 건수 또는 None)."""
    import 넘긴몫 as _넘                                      # noqa: PLC0415
    _L = importlib.import_module("레터")
    못목 = list(_넘.정하지못함목록(가정, 가정경로))
    본글 = {_넘._첫줄(x["글"]) for x in 못목}
    for x in 덧줄 or ():
        if _넘._첫줄(x["글"]) not in 본글:
            본글.add(_넘._첫줄(x["글"]))
            못목.append(x)
    편글 = re.sub(r"\s+", " ", 편 or "")
    한계표글 = re.sub(r"\s+", " ", 한계표절글(편, _L.한계표머리))     # 「평가의 한계」 몫 줄은 부록 E 그 표 안에서 찾는다(같은 글이 다른 부록에도 실릴 수 있다)
    한계절본 = re.sub(r"\s+", " ", 한계절글(편))            # 배분 판단은 「평가의 한계」 에도 한 줄씩(무엇 · 기울 방향) 실린다
    빠짐 = [x for x in 못목 if _L.정못글(x["글"], 가정) not in (한계표글 if x.get("갈래") == _넘.한계갈래 else 편글)
          or (x.get("갈래") == _넘.한계갈래 and x.get("종류") in _넘.한계본문종류 and _L.정못글(x["글"], 가정) not in 한계절본)]
    한계수 = sum(1 for x in 못목 if x.get("갈래") == _넘.한계갈래)   # 「평가의 한계」 가 이 건수를 적어야 한다(목록은 부록 E)
    적힌수 = _L.한계건수(한계절글(편))
    return 못목, 빠짐, 한계수, 적힌수


def 한계표절글(글, 머리):
    """부록 E 「닫지 못한 검토 의견과 판단」 표 절(### 제목 줄부터 다음 제목 앞까지). 제목은 화면말로 바뀐 꼴도 받는다. 없으면 빈 글."""
    import 용어                                              # noqa: PLC0415
    머리들 = {머리, 용어.화면글(머리)}
    줄 = (글 or "").split("\n")
    for i, x in enumerate(줄):
        m = re.match(r"^#{2,4}\s+(.*)$", x.strip())
        if m and m.group(1).strip() in 머리들:
            끝 = next((j for j in range(i + 1, len(줄)) if re.match(r"^#{1,4}\s", 줄[j])), len(줄))
            return "\n".join(줄[i:끝])
    return ""


def 장부확인(p, 가정=None, 가정경로=None, 모드=None):
    """(승격 없는 critical 수 또는 None, 말, 걸림 목록). 파일 글만 세지 않는다. 지금 가정으로 자동 항목을 다시 세고
    (`모순장부.다시셈`) 파일과 병합한 항목으로 센다. 지금 셈한 자동 항목이 파일에 없거나 파일의 셈과 병합한 셈이 다르면 걸림이다.
    투자자 모드면 `모순장부.투자자한계`(사람이 주석으로 가를 배분 판단) 항목은 여기서 세지 않는다. 그 항목은 넘긴 몫 길(「평가의 한계」 건수 ·
    부록 E 목록)이 싣고 아래 ⑤ 가 레터에 실렸는지 맞댄다. 회계사 모드 · 모드 칸 없음은 다 센다."""
    if not p or not os.path.isfile(p):
        return None, "모순 장부(_raw/모순장부.json)를 못 찾았다 — --모순 을 준다", []
    try:
        항목 = json.load(io.open(p, encoding="utf-8")).get("항목")
    except Exception as e:                                   # noqa: BLE001
        return None, "모순 장부를 못 읽었다(%s: %s)" % (type(e).__name__, e), []
    if not isinstance(항목, list):
        return None, "모순 장부의 「항목」이 목록이 아니다", []

    import 모순장부 as _모                                    # noqa: PLC0415
    뺌 = tuple(getattr(_모, "투자자한계", ())) if 모드 == "투자자" else ()

    def 셈(목록):
        return sum(1 for x in 목록 if isinstance(x, dict) and x.get("상태") != "해소" and x.get("중요도") == "critical"
                   and not ("%s" % (x.get("승격") or "")).strip() and x.get("ID") not in 뺌)
    파일셈 = 셈(항목)
    if 가정 is None or not 가정경로:
        return None, "모순 장부: 가정이 없어 다시 셀 수 없다", []
    try:
        병합, 빠짐 = _모.다시셈(가정, 가정경로, p)
    except Exception as e:                                   # noqa: BLE001
        return None, "모순 장부를 지금 가정으로 다시 세지 못했다(%s: %s)" % (type(e).__name__, str(e)[:120]), []
    n = 셈(병합)
    걸림 = []
    if 빠짐:
        걸림.append("모순 장부 파일 %s 에 지금 가정으로 다시 센 자동 항목 %d건이 없다(%s): 묵은 장부거나 손댄 장부다. `모순장부.py` 를 다시 돌린다"
                  % (os.path.basename(p), len(빠짐), " · ".join(빠짐[:6])))
    if 파일셈 != n:
        걸림.append("모순 장부 파일의 승격 없는 critical %d건 · 다시 센 것 %d건" % (파일셈, n))
    return n, "모순 장부 %s(다시 셈)" % os.path.basename(p), 걸림


def 지난읽기(장부, 회차):
    """장부의 지난 평가(L2 M8) → (가정 또는 None, 걸림 글 또는 None). 회차 폴더 기준 경로 · 해시가 같아야 한다."""
    지 = 장부.get("지난평가") if isinstance(장부, dict) else None
    if not 지:
        return None, None
    p = 지.get("파일") or ""
    p = p if os.path.isabs(p) else os.path.join(회차, p)
    if not os.path.isfile(p):
        return None, "지난 평가의 가정 파일을 못 찾았다: %s" % 지.get("파일")
    바이트 = open(p, "rb").read()
    if hashlib.sha256(바이트).hexdigest() != 지.get("해시"):
        return None, "지난 평가의 가정 파일이 장부의 것과 다르다(초안 뒤에 바뀌었다): %s" % 지.get("파일")
    return json.loads(바이트.decode("utf-8")), None


def 숫자맞대기(본, 장부, 가정, 초안, 원=None, 줄들=None):
    """⑦ — 장부의 숫자를 다시 계산해 값 · 글을 맞대고, 글이 초안에 있는지 본다. → (걸림 목록, 견준 수).
    줄들을 주면 그 줄만 본다(레터 HTML 화면판 그림 숫자 · 1.3.1). 초안이 None 이면 「초안에 있나」 는 보지 않는다(그림 숫자는 레터 글 밖이다)."""
    걸림 = []
    원 = 원 or 본.원천만들기(가정, 가성=장부.get("가격성립입력"))
    메타 = 가정.get("메타") or {}
    줄들 = 장부.get("숫자") or [] if 줄들 is None else 줄들
    for 줄 in 줄들:
        if 줄.get("꼴") == "글":                              # 엔진이 낸 글(역산 비고 따위) — 다시 계산한 글과 같아야 한다
            try:
                글 = 본.엔진글값(줄["키"], 원)                  # 레터와 같은 함수(도구가 지은 글은 본문과 같은 변환을 거친다)
            except Exception as e:                           # noqa: BLE001
                걸림.append("%s — 다시 계산하지 못했다(%s)" % (줄["키"][:80], type(e).__name__))
                continue
            if 글 != 줄.get("글"):
                걸림.append("%s — 장부 글 「%s」 · 엔진 글 「%s」" % (줄["키"][:80], (줄.get("글") or "")[:40], 글[:40]))
            elif 초안 is not None and 글 not in 초안:
                걸림.append("%s — 엔진 글이 초안에 없다" % 줄["키"][:80])
            continue
        try:
            v = 본.식값(줄["식"], 원) if 줄.get("식") else 본._n(본.키풀기(줄["키"], 원))
        except Exception as e:                               # noqa: BLE001
            걸림.append("%s — 다시 계산하지 못했다(%s: %s)" % (줄["키"][:80], type(e).__name__, str(e)[:80]))
            continue
        기록 = 본._n(줄.get("값"))
        if (v is None) != (기록 is None) or (v is not None and abs(v - 기록) > 1e-9 * max(1.0, abs(v))):
            걸림.append("%s — 장부 %r · 다시 계산 %r" % (줄["키"][:80], 기록, v))
            continue
        글 = 본.꼴글(v, 줄["꼴"], 메타)
        if 글 != 줄.get("글"):
            걸림.append("%s — 장부 글 「%s」 · 다시 찍은 글 「%s」" % (줄["키"][:80], 줄.get("글"), 글))
            continue
        if 초안 is not None and 글 not in 초안:
            걸림.append("%s — 글 「%s」 이 초안에 없다" % (줄["키"][:80], 글))
    return 걸림, len(줄들)


def 장부밖숫자(글, 장부):
    """⑦ — 값 꼴의 숫자 가운데 장부에 없는 것(원고 조각은 뺀다)."""
    글들 = {x.get("글") for x in 장부.get("숫자") or [] if x.get("꼴") != "글"}
    엔진글 = [x.get("글") for x in 장부.get("숫자") or [] if x.get("꼴") == "글"]
    본글 = _원고뺀(글, list(장부.get("원고") or []) + 엔진글)
    밖 = []
    for n, 줄 in enumerate(본글.split("\n"), 1):
        for m in 값토큰.finditer(줄):
            t = m.group(0)
            if t.endswith("일") and re.search(r"\d{1,2}월\s*$", 줄[:m.start()]):   # 1.6 — 「3월 18일」 같은 날짜는 값이 아니다(게이트 F1 헛막음 5건)
                continue
            if t in 글들 or t.replace("-", "−") in 글들:
                continue
            if any(t in g for g in 글들 if g):
                continue
            밖.append("%d행 「%s」" % (n, t))
    return 밖


# ══════════════════════════════════════════════════════════════════ ⑮ 지렛대







_배수 = (("조", 1e12), ("억", 1e8), ("만", 1e4), ("천", 1e3))




















_가상머리 = ("가:", "민:", "대안:", "독:", "주:", "상:", "역둘:", "반:", "위:", "대안β:", "역세:")   # 1.1.6 — 역산이 함축하는 세계
_가상머리 += ("파일:반대논거:", "파일:안정성장:영구베타:판:")   # 1.1.7 — 원고가 쓰는 같은 갈래의 파일 키(반대 논거 · 영구기간 대안 판)도 가상 값
_가상머리 += ("파일:대안영향:",)   # 1.1.14 — 대안 사양(판단대장의 대안 βU · WACC)의 주당가치는 가상 값
_가상머리 += ("정:",)   # 「ADDER 가 정한 것」 표의 값 영향 · 규칙 전 값 주당가치는 가상 값(카드 하나만 돌린 셈)
_가상머리 += ("전:", "건:", "전매:")   # 회사 전망이 전부 맞을 때의 주당가치 · 투자 건을 넣은 판과 뺀 판의 차
_가상머리 += ("파일:DCF적합성:대응:",)   # 1.1.11 — DCF 적합성 고지의 대응 판(예측기간 연장 · 값에 쓰지 않은 대조 판) 값은 가상 값












































def 증권사검수(편, 가정, 회차):
    """⑨ 증권사 자료(정합설정 「증권사」). 증권사는 B1 리포트 발행사 가운데 이름꼴에 맞는 곳. 한 조각에 증권사 이름과 평가기준일 뒤 해의 수치가
    함께 있으면 막고(전망을 견준 값으로 씀), 이름만 있으면 공시 · IR 대조 알림. 판단 근거가 증권사 자료에 걸려도 막는다. 조사기관 자료는 보지 않는다."""
    설 = json.load(io.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "정합설정.json"), encoding="utf-8"))["증권사"]
    try:
        웹 = json.load(io.open(os.path.join(회차, "_raw", "매출스트림_웹조사.json"), encoding="utf-8")) if 회차 else {}
    except (OSError, ValueError):
        return []
    이름 = sorted({"%s" % x["발행사"] for x in 웹.get("리포트") or [] if isinstance(x, dict) and x.get("발행사")
                 and len("%s" % x["발행사"]) >= 설["이름최소글자"] and re.search(설["이름꼴"], "%s" % x["발행사"])}, key=len, reverse=True)
    if not 이름:
        return []
    m = re.search(r"평가기준일[^\n]*?(\d{4})-\d{2}-\d{2}", 편[:2000]) or re.match(r"(\d{4})", "%s" % (((가정 or {}).get("메타") or {}).get("평가기준일") or ""))
    해 = int(m.group(1)) if m else None
    꼴, 미래 = re.compile("|".join(re.escape(x) for x in 이름)), re.compile(설["미래수치"])
    def 전망인가(조각):
        return 해 is not None and not re.search(설["회사발화꼴"], 조각) and any(int(y.group(1)) > 해 for y in 미래.finditer(조각))
    걸 = []
    for n, 줄 in enumerate(편.split("\n"), 1):
        for 조각 in re.split(r"\s\|\s|\s/\s|(?<=다\.)\s", 줄):
            if 꼴.search(조각):
                걸.append((n, "권유:증권사 전망을 견준 값으로 씀" if 전망인가(조각) else "증권사실적: 공시나 IR 로 대조할 것", 조각.strip()[:90]))
    for 블록 in ("근거", "WACC근거"):                          # 판단 근거의 문장 가운데 증권사 전망을 쓴 문장
        for k, v in ((가정 or {}).get(블록) or {}).items():
            조각 = ["%s" % x for x in v] if isinstance(v, list) else ["%s" % v]
            if not any(x.lstrip().startswith("[판단]") for x in 조각):
                continue
            문 = [t for x in 조각 for t in re.split(r"(?<=[.다])\s", x) if 꼴.search(t)]
            if any(전망인가(t) for t in 문):
                걸.append((0, "권유:증권사 전망에 걸린 판단 근거(%s %s). 공시나 IR 로 바꾼다" % (블록, k), next(t for t in 문 if 전망인가(t))[:90]))
            elif 문:
                걸.append((0, "증권사실적: 판단 근거(%s %s)의 증권사 수치를 공시나 IR 로 대조할 것" % (블록, k), 문[0][:90]))
    return 걸


def _다시돌기(회차, 무엇, 출력=None):
    """게이트가 막을 때마다 회차 기록(`_raw/다시돌기.jsonl`)에 한 줄 · 고친 뒤 다시 돌기 횟수 한 줄(상한 `발동장부.다시돌기상한`. 모든 막음을 센다).
    상한에 닿으면 더 고쳐 돌지 않고 이 막음(게이트 미통과)으로 끝난다. 새 점검이 아니다(종료코드 · 판정 그대로).
    레터를 내는 곳(-o)이 회차 밖(사본 · 시험 출력 · 회차의 `_tmp`)이면 회차 기록에 적지 않는다(실제로 다시 돈 회차의 것만 센다)."""
    import 발동장부                                          # noqa: PLC0415
    if 출력 and not 발동장부.회차안(출력, 회차):
        return "시험 실행(-o 회차 밖) — 다시 돌기 횟수에 세지 않았다(회차 기록에 적지 않음)"
    회, 줄들 = 발동장부.다시돌기적기(os.path.join(회차, "_raw"), "레터게이트", 무엇)
    return 발동장부.다시돌기글("게이트 막힘 뒤 고쳐 다시 돌기", 회, 줄들, "이 막음(게이트 미통과)으로 끝납니다")


def main():
    ap = argparse.ArgumentParser(allow_abbrev=False, description="레터 게이트 — 초안을 판정하고 최종 레터를 낸다(W7b)")
    ap.add_argument("초안")
    ap.add_argument("--배포지문", default=None, help="배포 지문 파일(설치 없이 돌릴 때. 회차실행 사슬 전체에 같은 값을 준다)")
    ap.add_argument("-o", "--출력", required=True, help="최종 레터 경로(.md). 같은 이름의 .html 도 낸다")
    ap.add_argument("--가정", default=None, help="레터를 쓴 가정 JSON. 비우면 초안 곁(회차 폴더)의 가정_*.json 하나")
    ap.add_argument("--장부", default=None, help="레터의 숫자 장부(.장부.json). 비우면 초안 곁")
    ap.add_argument("--점검", default=None, help="모델 점검 기록(_raw/모델점검.json). 비우면 회차 _raw")
    ap.add_argument("--마감", default=None, help="워크북 마감 기록(.json, 워킹파일 길). 비우면 회차 폴더(있을 때만 본다)")
    ap.add_argument("--모순", "--장부파일", dest="모순", default=None, help="모순 장부 JSON")
    ap.add_argument("--동결생략", action="store_true", help="픽스처 시험 전용 — ⑤ · ⑥ 을 보지 않는다")
    ap.add_argument("--제목", default=None)
    a = ap.parse_args()
    if a.배포지문:
        importlib.import_module("판단모형").명시받기(a.배포지문)
    sys.stdout.reconfigure(encoding="utf-8")
    본 = importlib.import_module("레터")
    레터추정표 = importlib.import_module("레터추정표")
    HTML = importlib.import_module("레터HTML")

    편 = io.open(a.초안, encoding="utf-8").read()               # 편집 단계는 없다 — 초안이 곧 최종본
    회차 = os.path.dirname(os.path.abspath(a.초안))
    if os.path.basename(회차) == "_raw":
        회차 = os.path.dirname(회차)
    걸림, 지난 = [], []

    def 판(이름, 목록, 말=""):
        if 목록:
            걸림.append("%s — %d건: %s%s" % (이름, len(목록), " · ".join(목록[:40]),       # 1.1.10 — 6건에서 자르지 않는다(뒤 건이 다음 게이트에서야 드러났다)
                                            (" · …외 %d건" % (len(목록) - 40)) if len(목록) > 40 else ""))
        else:
            지난.append("%s%s" % (이름, (" (%s)" % 말) if 말 else ""))

    # 입력 — 가정 · 장부
    가정경로 = a.가정
    if not 가정경로:
        후보 = [f for f in glob.glob(os.path.join(회차, "가정_*.json")) if not re.search(r"가정_(예시|템플릿|스키마)", os.path.basename(f))]
        가정경로 = 후보[0] if len(후보) == 1 else None
    장부경로 = a.장부 or os.path.splitext(a.초안)[0] + ".장부.json"
    가정 = 장부 = None
    if not 가정경로 or not os.path.isfile(가정경로):
        걸림.append("입력 — 가정 파일을 못 찾았다(--가정)")
    else:
        가정 = json.load(io.open(가정경로, encoding="utf-8"))
        importlib.import_module("용어").가정통화(가정)           # 통화 이름이 든 용어의 우리말을 레터와 같게(용어표 「통화우리말」)
    if not os.path.isfile(장부경로):
        걸림.append("입력 — 숫자 장부를 못 찾았다: %s (레터.py -o 가 곁에 낸다)" % os.path.basename(장부경로))
    else:
        장부 = json.load(io.open(장부경로, encoding="utf-8"))

    # ⑤ · ⑥ 동결 · 마감. 게이트는 자체검사 · 대조를 다시 돌리지 않는다. 사슬 단계의 기록을 입력 가정 해시 = 지금 가정으로 받는다
    if a.동결생략:
        지난.append("⑤ · ⑥ 동결 · 마감 — 보지 않음(--동결생략, 픽스처 전용)")
    elif 가정 is not None:
        동 = []
        import 실행기록 as _기                                    # noqa: PLC0415
        점, 점곳, 점받기걸림 = _기.점검받기(os.path.dirname(os.path.abspath(가정경로)), 가정, a.점검)
        마, 마곳, 마받기걸림 = _기.마감받기(os.path.dirname(os.path.abspath(가정경로)), 가정, a.마감)
        오, 경, 출처 = 자체검사확인(os.path.dirname(os.path.abspath(가정경로)), 가정)
        import 판단모형 as _판모5                                  # noqa: PLC0415
        try:
            모드5 = _판모5.모드읽기(가정)
        except ValueError as e:
            모드5 = None
            동.append("모드: %s" % e)
        투자자경보 = None
        if 오 is not None and 모드5 == "투자자":                   # ㉟ 의 모순 장부 critical 가운데 배분 판단(투자자한계)은 넘긴 몫 길이 「평가의 한계」 로 싣는다
            한계오 = 모순한계오류(자체검사오류줄)
            if 한계오:
                오 -= len(한계오)
                지난.append("⑤ 투자자 모드 모순 장부 critical %d건(%s)은 막지 않고 「평가의 한계」 · 부록 E 로(아래 정하지 못한 것에서 맞댄다)"
                           % (len(한계오), " · ".join(한계오)))
        if 오 is not None and 모드5 == "투자자" and 경:             # 투자자 모드: 경보도 카드 · 세 질문으로 가른다. 멈춤 · 확인 실패 · 사람 값만 막는다
            import 넘긴몫 as _넘5                                  # noqa: PLC0415
            갈 = _넘5.경보가르기(자체검사경보줄, 회차)               # 카드 없는 줄은 막지 않고 「평가의 한계」 에 실렸는지 아래(정하지 못한 것)에서 본다
            투자자경보 = {"막음": [(g, t) for g, t in 갈 if _넘5.막는가(t["갈래"])],
                       "정하지못함": [(g, t) for g, t in 갈 if t["갈래"] == "정하지 못함"],
                       "한계": [(g, t) for g, t in 갈 if _넘5.한계인가(t["갈래"])],
                       "모형": [(g, t) for g, t in 갈 if t["갈래"] == "모형"],
                       "질문": [(g, t) for g, t in 갈 if t["갈래"] in _판모5.질문번호]}
            경 = len(투자자경보["막음"])
            지난.append("⑤ 투자자 모드 경보 가르기: 모형 닫힘 %d · ADDER 가 정하지 못함 %d · 카드 없음(평가의 한계) %d · 세 질문으로 %d · 막음 %d"
                       % (len(투자자경보["모형"]), len(투자자경보["정하지못함"]), len(투자자경보["한계"]), len(투자자경보["질문"]), 경))
        if 오 is None:
            동.append("자체검사 — 확인 못 함: %s" % 출처)
        elif 투자자경보 is not None and (오 or 경):
            동.append("자체검사 오류 %d건 · 투자자 모드에서 막는 경보 %d건(%s)(%s)" % (오, 경, " · ".join(
                "%s %s" % (t["갈래"], t.get("규칙") or t.get("이름") or "") for _g, t in 투자자경보["막음"][:6]) or "없음", 출처))
        elif 오 or 경:
            동.append("자체검사 오류 %d건 · 검토 의견 없는 경보 %d건%s(%s)" % (오, 경, (" — 그 가운데 보고됨(미결) %d건: 에이전트가 보고 · 판단 대기로 "
                     "적은 검토 의견은 닫힘이 아니다. 사람 답(`넘긴몫.py 가정.json --사유 R-n \"<답>\" --사람 --근거 _raw/사람답/<파일>`)을 받는다" % 자체검사보고됨)
                     if 자체검사보고됨 else "", 출처))
        cn, 말, 모걸 = 장부확인(a.모순 or os.path.join(회차, "_raw", "모순장부.json"), 가정, 가정경로, 모드=모드5)
        if cn is None:
            동.append("모순 장부 — 확인 못 함: %s" % 말)
        elif cn:
            동.append("승격 없는 critical %d건 — %s" % (cn, 말))
        동.extend(모걸)
        # 넘긴 몫 장부(15번 판정 · 멈춤 문항 · 범위 문항 · 성격 확정 · 기본값 · V3 사람이 볼 것 · critical): 미결 0(또는 사유)
        try:
            import 넘긴몫 as _넘                                  # noqa: PLC0415
            nn, 미결줄 = _넘.미결수(가정, 가정경로, 자체검사포함=False, 자체검사보고=자체검사보고번호,
                               마감=(점, 점곳) if isinstance(점, dict) else (None, None))   # ⑥ 과 같은 모델 점검 기록. 없으면 15번 줄은 닫히지 않는다
            # 모순 장부 critical 줄은 위 「승격 없는 critical」 셈(장부확인 · 다시 셈)이 이미 센다. 넘긴 몫 미결에서 한 번 더 세지 않는다(막는 결과는 같다)
            미결줄 = [x for x in 미결줄 if x.get("종류") != "critical"]
            nn = len(미결줄)
            if 모드5 == "투자자":                                   # 「ADDER 가 정하지 못한 것」 줄이 레터에 다 실렸나(넘긴 몫 · 자체검사 경보 · 장부 없어도)
                덧줄 = [{"종류": "자체검사 경보", "규칙": t.get("규칙"), "글": _넘._첫줄(g), "갈래": t["갈래"]}   # 이 게이트가 본 카드 없는 경보도 빠짐없이
                       for g, t in (투자자경보 or {}).get("한계") or []]
                못목, 빠짐, 한계수, 적힌수 = 정못빠짐(편, 가정, 가정경로, 덧줄)
                if 한계수 != (적힌수 or 0):
                    동.append("카드 없는 넘긴 줄 %d건 · 「평가의 한계」 에 적힌 건수 %s(같아야 한다 · 초안을 다시 낸다)" % (한계수, 적힌수 if 적힌수 is not None else "없음"))
                if 빠짐:
                    동.append("정하지 못한 것 %d줄 가운데 %d줄이 레터에 없다(%s · 초안을 다시 낸다)" % (len(못목), len(빠짐), " · ".join(
                        "%s %s" % (x["종류"], x["규칙"] or "") for x in 빠짐[:4])))
                else:
                    지난.append("⑤ 투자자 모드 정하지 못한 것 %d줄 레터에 실림(그 가운데 카드 없는 넘긴 줄 %d건은 「평가의 한계」 에 건수 · 부록 E 에 목록)" % (len(못목), 한계수))
            if 모드5 == "투자자":                                   # ⑤ 사람 판단 셈: 세 질문과 카드 없음 · 멈춤(확인 실패 · 사람 값 포함)만
                질미 = [x for x in 미결줄 if x.get("투자자질문")]
                막 = {}
                for x in 미결줄:
                    g = (x.get("투자자") or {}).get("갈래")
                    if (x.get("투자자") or {}).get("막음"):
                        막[g] = 막.get(g, 0) + 1
                지난.append("⑤ 투자자 모드 사람 판단: 세 질문 미결 %d · 카드 없음 %d · 멈춤 %d · 확인 실패 %d · 사람 값 %d"
                           % (len(질미), 막.get("카드 없음", 0), 막.get("멈춤", 0), 막.get("확인 실패", 0), 막.get("사람 값", 0)))
            if nn:
                보고줄 = [x for x in 미결줄 if x.get("상태") == "보고됨"]
                실패줄 = [x for x in 미결줄 if x.get("근거실패")]
                if 실패줄:
                    동.append("사람근거 확인 실패 %d건: %s" % (len(실패줄), " · ".join("%s %s" % (x["종류"], x.get("판정까닭") or "") for x in 실패줄[:4])))
                동.append("넘긴 몫 미결 %d건%s — %s (`python 스크립트/넘긴몫.py 가정.json` · 고치거나, 사람 답은 `--사유 <키> \"<답>\" --사람 --근거 _raw/사람답/<파일>`)"
                         % (nn, (" · 그 가운데 사람 판단 남은 것(에이전트가 보고 · 판단 대기로 닫은 것) %d건" % len(보고줄)) if 보고줄 else "",
                            " · ".join("%s%s %s" % ("보고됨 " if x.get("상태") == "보고됨" else "", x["종류"], (x.get("번호") or x["글"][:30]))
                                       for x in 미결줄[:6])))
        except Exception as e:                                    # noqa: BLE001
            동.append("넘긴 몫 — 확인 못 함: %s: %s" % (type(e).__name__, e))
        # ⑥ 모델 점검 기록의 입력 가정 해시 = 지금 가정(`실행기록.점검받기`). 판정 「통과」 가 대조 0곳(I-53) · 격자 오류 칸 0 · 점검목록(I-54)을 담는다
        마감걸림 = []
        if 장부 is not None and 장부.get("가정해시") != 본._해시(가정):
            마감걸림.append("레터 장부의 가정 해시가 지금 가정과 다르다(다른 판의 레터)")
        if not isinstance(점, dict):
            마감걸림.append("모델 점검 기록을 못 받았다(--점검)%s" % ((": " + " · ".join(점받기걸림[:3])) if 점받기걸림 else ""))
        elif 점.get("판정") != "통과":
            마감걸림.append("모델 점검 판정이 「%s」. 미완 %d건: %s" % (점.get("판정"), len(점.get("미완목록") or []), " · ".join(
                "%s %s: %s" % (x.get("번호"), x.get("이름") or "", (x.get("글") or "")[:120]) for x in (점.get("미완목록") or [])[:6])))
        # 워크북 마감 기록(워킹파일 길)은 있을 때만. 받지 못하면(다른 판) 막는다. 회차에 남은 옛 판 기록만 있으면 레터와 무관하다(1.6 게이트 F1)
        옛판만 = bool(마받기걸림) and not a.마감 and 마받기걸림[0] == "확인되는 워크북 마감 기록이 없다" \
            and all("가정 해시가 지금 가정과 다르다" in x for x in 마받기걸림[1:])
        if not isinstance(마, dict) and (a.마감 or 마받기걸림) and not 옛판만:
            마감걸림.append("워크북 마감 기록이 있는데 받지 못했다(다른 판 · 꾸민 기록)%s" % ((": " + " · ".join(마받기걸림[:3])) if 마받기걸림 else ""))
        elif isinstance(마, dict) and 마.get("판정") != "마감":
            마감걸림.append("마감 판정이 「%s」. 미완 %d건" % (마.get("판정"), len(마.get("미완목록") or [])))
        elif isinstance(마, dict) and ((마.get("도구점검") or {}).get("I-155") or {}).get("판정") != 0:
            마감걸림.append("마감이 모델 점검 기록과 판정을 맞대지 못했다(I-155)")
        판("G1 같은 판", 동 + 마감걸림, "자체검사 오류 0 · 경보 0 · critical 0 · 넘긴 몫 미결 0 · %s · 입력 가정 해시 = 지금 가정 · 판정 통과" % (
            "워킹파일 길(모델 점검 · 워크북 마감)" if isinstance(마, dict) else "레터만 길(모델 점검)"))

    # ⑦ 숫자 = 엔진
    원 = None
    재료 = {}
    if 장부 is not None and 가정 is not None:
        지난가정, 지난걸림 = 지난읽기(장부, 회차)
        try:
            재료, _재료기록, 재료걸림 = 본.재료파일읽기(회차, 장부.get("재료파일"))      # 「파일:」 키의 재료(기저율 · 계수사전 · 결합민감도)를 같은 해시로
            원 = 본.원천만들기(가정, 가성=장부.get("가격성립입력"), 지난=지난가정, 부록=장부.get("부록입력"),
                           주가=장부.get("주가입력"), 독자=장부.get("독자입력"), 파일=재료, 경로=회차)
            맞, 수 = 숫자맞대기(본, 장부, 가정, 편, 원)
            그숫 = (장부.get("그림") or {}).get("숫자") if isinstance(장부.get("그림"), dict) else None
            if 그숫:                                         # 1.3.1 화면판 그림 숫자. 값 · 글을 같은 함수로 다시 셈(레터 글 밖이라 초안은 보지 않는다)
                그맞, 그수 = 숫자맞대기(본, 장부, 가정, None, 원, 줄들=그숫)
                맞 += ["그림 " + x for x in 그맞]
                수 += 그수
            맞 += 재료걸림
        except Exception as e:                               # noqa: BLE001
            맞, 수 = ["엔진을 다시 돌리지 못했다(%s: %s)" % (type(e).__name__, str(e)[:160])], 0
        if 지난걸림:
            맞.append(지난걸림)
        if 장부.get("글해시") != hashlib.sha256(편.encode("utf-8")).hexdigest():
            맞.append("장부의 글 해시가 초안과 다르다(다른 초안의 장부)")
        밖 = 장부밖숫자(편, 장부)
        입 = 장부.get("가격성립입력")
        if 입 is not None:
            p = os.path.join(회차, getattr(본, "가격성립파일", "레터_가격성립.json"))
            try:
                파일 = json.load(io.open(p, encoding="utf-8")) if os.path.isfile(p) else None
            except Exception:                                # noqa: BLE001
                파일 = None
            if 파일 is None:
                맞.append("가격 성립 입력 — 회차 폴더의 %s 을 못 찾았다(장부에는 입력이 실려 있다)" % os.path.basename(p))
            elif json.dumps(파일, sort_keys=True, ensure_ascii=False) != json.dumps(입, sort_keys=True, ensure_ascii=False):
                맞.append("가격 성립 입력 — 장부에 실린 입력이 회차 파일과 다르다(초안 뒤에 입력이 바뀌었다)")
        궤 = importlib.import_module("레터궤적")
        for 칸, 찾 in (("주가입력", 궤.찾기), ("독자입력", 궤.독자찾기)):          # R1c · 장부의 입력 = 회차 파일
            if 장부.get(칸) is not None:
                파일 = 찾(os.path.join(회차, "가정.json"))
                if 파일 is None:
                    맞.append("%s — 회차 폴더의 파일을 못 찾았다(장부에는 입력이 실려 있다)" % 칸)
                elif json.dumps(파일, sort_keys=True, ensure_ascii=False) != json.dumps(장부[칸], sort_keys=True, ensure_ascii=False):
                    맞.append("%s — 장부에 실린 입력이 회차 파일과 다르다(초안 뒤에 바뀌었다)" % 칸)
        부입 = 장부.get("부록입력")
        if 부입 is not None and any(("%s" % x.get("키")).startswith("가:뒤효과") for x in 장부.get("숫자") or []):
            p = os.path.join(회차, "레터부록.json")
            try:
                파일 = json.load(io.open(p, encoding="utf-8")) if os.path.isfile(p) else None
            except Exception:                                # noqa: BLE001
                파일 = None
            if 파일 is None:
                맞.append("부록 입력 — 회차 폴더의 레터부록.json 을 못 찾았다(장부에는 입력이 실려 있다)")
            elif json.dumps(파일, sort_keys=True, ensure_ascii=False) != json.dumps(부입, sort_keys=True, ensure_ascii=False):
                맞.append("부록 입력 — 장부에 실린 입력이 회차 파일과 다르다(초안 뒤에 입력이 바뀌었다)")
        for 절 in importlib.import_module("레터추정표").원고절들:      # R12-2: 옮긴 절 원고에 손으로 적은 값 · 날짜 꼴 0
            p = os.path.join(회차, "_raw", "레터원고", 절 + ".md")
            if os.path.isfile(p):
                맞 += ["원고 %s.md 에 손으로 적은 값 · 날짜 「%s」" % (절, x) for x in 본.원고맨숫자(io.open(p, encoding="utf-8").read())]
        판("G2 숫자 · 날짜 · 출처", 맞 + ["장부에 없는 숫자 " + x for x in 밖], "장부 %d개 다시 계산 · 값 꼴 숫자 전부 장부에" % 수)
    else:
        걸림.append("G2 — 장부 또는 가정이 없어 확인 못 함")
    권9 = 본.권유검수(편, 장부) + 증권사검수(편, 가정, 회차)      # 과정 서술 · 증권사 과거 수치는 알림만(교열 몫). 권유 · 증권사 전망 · 증권사 자료에 걸린 판단 근거는 막는다
    경보13 = ["G3 알림 %d행 %s" % (n, m) for n, m, _c in 권9 if m.startswith(("과정서술:", "증권사실적:"))]
    판("G3 금지말", ["%d행 %s" % (n, m) for n, m, _c in 권9 if not m.startswith(("과정서술:", "증권사실적:"))] + ["%d행 %s" % (n, m) for n, m, _c in 본.경로검수(편)])
    견본 = bool((장부 or {}).get("견본"))
    # G4 양식 — 원고 절 · 소제목 · 블록 누락(초안 때 장부에 적힌 것)
    요 = ((장부 or {}).get("원고요건") or {})
    걸14 = []
    if 장부 is not None and not a.동결생략:
        if not isinstance(요.get("누락"), list):
            걸14.append("장부에 원고 누락 목록이 없다 — 이 판의 레터.py 로 초안을 다시 낸다")
        if 요.get("생략"):
            걸14.append("초안을 --원고생략 으로 냈다(픽스처 시험 전용)")
        걸14 += ["%s — %s" % (x["자리"], x["까닭"]) for x in 요.get("누락") or [] if x.get("자리", "").startswith("레터원고/")]
        # DCF 적합성 경보면 결론 절 · 3분 레터의 고지 문단이 레터에 있어야 한다(`DCF적합성.py` · `레터추정표.적합성머리`)
        적곳 = os.path.join(회차, "_raw", "DCF적합성.json")
        try:
            적합 = json.load(io.open(적곳, encoding="utf-8")) if os.path.exists(적곳) else None
        except (OSError, ValueError):
            적합 = None
        if isinstance(적합, dict) and 적합.get("판정") == "경보":
            if "DCF적합성" not in ((장부 or {}).get("재료파일") or {}):
                걸14.append("DCF 적합성 — 경보인데 레터가 그 재료를 읽지 않았다(레터를 낸 뒤 DCF적합성.py 를 돌렸다) — 초안을 다시 낸다")
            else:
                머리 = importlib.import_module("레터추정표").적합성머리
                if 편.count(머리) < 2:
                    걸14.append("DCF 적합성 — 고지 문단이 레터에 %d곳뿐이다(결론 절 · 3분 레터 두 곳에 있어야 한다)" % 편.count(머리))
        판("G4 양식", 걸14, "원고 절 · 소제목 · 블록")
    elif a.동결생략:
        지난.append("G4 양식 — 보지 않음(--동결생략 · 픽스처 시험 전용)")

    def 경보찍기():
        """경보 앞 40건."""
        for x in 경보13[:40]:
            print("  경보 %s" % x)
    격p = os.path.join(회차, "_raw", "민감도격자.json")
    합본볼 = os.path.isfile(격p) and 장부 is not None

    def 합본짓기(최종md, md경로, html글0):
        """⑦-2 합본 — 데이터 객체를 짓고 합본을 검사한다. (걸림, 합친 HTML, 모듈 자리)를 낸다."""
        IX = HTML
        결p = os.path.join(회차, "_raw", "결합민감도.json")
        주p = os.path.join(회차, "레터_주가.csv")
        try:
            데 = IX.데이터(장부경로=장부경로, 격자경로=격p, 결합경로=결p if os.path.isfile(결p) else None, 레터경로=md경로,
                         주가경로=주p if os.path.isfile(주p) else None)
            글, 자리 = IX.합치기(html글0, 데)
            걸 = IX.합본검사(글, 데, html글0)
            return 걸, 글, 자리
        except Exception as e:                               # noqa: BLE001
            return ["합본을 짓지 못했다(%s: %s)" % (type(e).__name__, str(e)[:160])], None, None
    if 걸림:
        # R14 — 본 검사가 걸려도 합본(⑦-2)까지 함께 돌려 한 번에 다 보인다. 미리보기는 회차 _raw 에만 쓰고 최종 파일은 쓰지 않는다
        합미리 = []
        if 합본볼:
            try:
                미리d = os.path.join(회차, "_raw", "게이트_미리보기")
                os.makedirs(미리d, exist_ok=True)
                미리md = os.path.join(미리d, os.path.basename(a.출력 if a.출력.lower().endswith(".md") else a.출력 + ".md"))
                미리최종 = importlib.import_module("용어").표빈칸(편)
                io.open(미리md, "w", encoding="utf-8").write(미리최종)
                합미리 = 합본짓기(미리최종, 미리md, HTML.문서(미리최종, a.제목, 견본=견본))[0]
            except Exception as e:                           # noqa: BLE001
                합미리 = ["합본 미리보기를 짓지 못했다(%s: %s)" % (type(e).__name__, str(e)[:160])]
        걸림 = 걸림 + ["⑦-2 합본 — %s" % x for x in 합미리]
        print("게이트 미통과 — %d건. 파일을 쓰지 않는다." % len(걸림))
        for x in 걸림:
            print("  · %s" % x)
        for x in 지난:
            print("  ✓ %s" % x)
        경보찍기()
        print("  " + _다시돌기(회차, "미통과 %d건: %s" % (len(걸림), " · ".join(x.split(" — ")[0][:40] for x in 걸림)), a.출력))
        raise SystemExit(1)
    출력 = a.출력 if a.출력.lower().endswith(".md") else a.출력 + ".md"
    html = 출력[:-3] + ".html"
    # 레터는 HTML 한 장(첫 화면 3분 레터 · 본편 전부 · 부록 접힘 · 움직이는 모듈은 그 숫자가 나온 절 안).
    # 마크다운은 초안 전부(3분 레터 + 본편 + 부록 — 원고 · 게이트 원천)
    # 표 빈칸 표시를 한 가지로: 「—」 만 든 칸을 「-」 로(문체 규칙 em-dash 금지). 검사는 위에서 마쳤다 · 숫자는 그대로
    최종 = importlib.import_module("용어").표빈칸(편)
    io.open(출력, "w", encoding="utf-8").write(최종)
    html글 = HTML.문서(최종, a.제목, 견본=견본)
    합본 = None
    if 합본볼:
        합걸, 합글, 합본 = 합본짓기(최종, 출력, html글)
        if 합걸:
            print("게이트 미통과 — 합본(⑦-2) %d건. HTML 을 쓰지 않는다(마크다운만 썼다)." % len(합걸))
            for x in 합걸:
                print("  · %s" % x)
            print("  " + _다시돌기(회차, "합본(⑦-2) %d건" % len(합걸), a.출력))
            raise SystemExit(1)
        html글 = 합글
        지난.append("⑦-2 합본 — 한 장 = 본편(끼운 모듈을 걷으면 같다) · 데이터 객체 = 장부 · 재료 · 모듈 %d곳(%s)" % (
            len(합본), " · ".join("%s → %s" % (k, v) for k, v in 합본.items())))
    io.open(html, "w", encoding="utf-8").write(html글)
    shutil.copytree(os.path.join(여기, "자산", "글꼴"), os.path.join(os.path.dirname(os.path.abspath(html)), "레터글꼴"), dirs_exist_ok=True,   # HTML 이 읽는 키트 글꼴(OFL)
                    copy_function=lambda s, d: (os.path.exists(d) and filecmp.cmp(s, d, shallow=False)) or shutil.copyfile(s, d))   # 권한은 옮기지 않는다
    해시 = hashlib.sha256(최종.encode("utf-8")).hexdigest()
    기록 = {"판정": "통과", "출력": os.path.basename(출력), "html": os.path.basename(html), "sha256": 해시,
          "가정해시": (장부 or {}).get("가정해시"), "견본": 견본, "동결생략": bool(a.동결생략), "항목": 지난, "⑬경보": 경보13,
          "초안sha256": hashlib.sha256(편.encode("utf-8")).hexdigest(),
          "합본": 합본, "html_sha256": hashlib.sha256(html글.encode("utf-8")).hexdigest()}
    io.open(출력[:-3] + ".게이트.json", "w", encoding="utf-8").write(json.dumps(기록, ensure_ascii=False, indent=1))
    print("게이트 통과 — %d항목" % len(지난))
    for x in 지난:
        print("  ✓ %s" % x)
    경보찍기()
    print("→ %s (%d자) · %s · sha256 %s" % (출력, len(최종), html, 해시[:16]))


if __name__ == "__main__":
    main()
