# -*- coding: utf-8 -*-
"""레터 게이트 (W7b) — 초안을 받아 배포 조건을 판정하고 최종 레터(.md · .html)를 낸다.

    python 스크립트/레터게이트.py 레터_초안.md -o 레터_회사.md --가정 가정.json
        [--장부 레터_초안.장부.json] [--점검 _raw/모델점검.json] [--마감 워크북마감.json] [--모순 _raw/모순장부.json] [--동결생략]

흐름의 자리 — 레터.py(초안 · 숫자 장부) → 교열(원고 묶음만 고치고 초안을 다시 짓는다) → **이 게이트** → 최종 레터. 편집 단계는 없다(초안이 곧 최종본).
하나라도 걸리면 파일을 쓰지 않고 종료 코드 1. 막는 것은 숫자 = 엔진 · 빈 칸 · 권유 · 값 0 이하 · 개인정보 · 사슬 기록이다. 문장 꼴은 막지 않는다(교열 몫).

  ③ 구조검수(중단 — 빈 슬롯 · 자기 지시 · 일반 이름) 0
  ⑤ 동결 조건: 자체검사 오류 0 · 경보 0(검토 의견으로 닫히지 않은 경보는 미통과) · 승격 없는 critical 0 · 넘긴 몫 미결 0(`넘긴몫.py`).
     자체검사는 다시 돌리지 않는다. 사슬 「자체검사」 단계의 결과(`_raw/자체검사.txt`)를 실행 기록의 입력 가정 해시 = 지금 가정일 때만 받는다.
     투자자 모드(가정 `메타.모드`): 경보를 카드 · 네 질문으로 가르고(`넘긴몫.경보가르기`) 멈춤 · 확인 실패 · 사람 값만 막는다. 카드 없는 줄은
     「평가의 한계」 에 건수 · 부록 E 에 목록이 실려야 한다. 모순 장부 critical 가운데 배분 판단(`모순장부.투자자한계`)도 같은 길이다.
     보고됨(미결: 에이전트가 보고 · 판단 대기로 닫은 사유)은 해결로 세지 않는다(`닫힘판정.py`)
  ⑥ 모델 점검 · 같은 판: 모델 점검 기록(`_raw/모델점검.json`)의 입력 가정 해시 = 지금 가정(`실행기록.점검받기`) · 판정 「통과」 ·
     레터 장부의 가정 해시 = 지금 가정. 판정 「통과」 가 대조 어긋남 0곳(I-53) · 격자 오류 칸 0 · 점검목록(I-54)을 담는다.
     워크북 마감 기록(워킹파일 길)이 있으면 받아야 하고 판정이 「마감」 이어야 한다
  ⑦ 숫자 = 엔진 — 같은 가정으로 엔진을 다시 돌려 장부의 숫자를 키마다 다시 계산하고(1e-9), 같은 꼴로 찍은 글이 장부 · 레터와 같다.
     레터에 찍힌 값 꼴의 숫자(원 · % · 배 …)는 모두 장부에 있다(저자 원고 조각은 뺀다)
  ⑦-4 주가 대비 방향 — 「값(이 주가보다 높음 · 낮음 · 넘음 · 못 미침)」 이 장부 값 · 종가로 다시 견준 방향과 같다
  ⑨ 권유 0: 결론형 권유(매수 · 저평가 · 상승 여력 …). 평단 절(「입력한 가격이 성립하려면」) 줄은 평단 전용 금지 낱말(평단역산설정.json 「금지말」)도.
     과정 서술(겨냥 · 「값을 보기 전에 정했다」류)은 알림만
  ⑩ 로컬 경로 · 사용자 폴더 이름 0
  ⑫ 이름 — 독자 글에 행 번호 · 번호식 이름(구분 1 · 라인 2 · 원가 3 · 스트림 1 · 1번 매출) 0, 매출 구분 · 라인 이름 = 가정 파일,
     「종가」는 날짜와 함께(「2026년 6월 30일 종가」)
  ⑬ 값 · 결론 점검(`레터문장.값점검`) — 오류 0: 앞부분 다섯 · 결론 다섯 줄(⑯) · Narrative 숫자(저자 글의 숫자 · 눈금 낱말이 장부와 다름 — M2) ·
     같은 대상의 숫자 둘(R1b · L18 — 저자 글에서 같은 대상 · 같은 금액 명사에 다른 금액). 문장 꼴(번역투 · 길이 · 조사 · 용어 · 제목 · 구조 지표)은
     막지 않는다. 초안 알림(`레터.py`)과 교열이 `레터문장.점검` 으로 본다. 금지 그림(`그림규칙.json` 「금지」 — 자기출처위치)은 막는다.
     그림 읽힘(`레터그림검사.문서검사`: 글자 12px · 라벨 겹침 · 대비 · 가려진 점)과 그림 편집 등급(`절검사`)은 알림만
  ⑭ 원고 요건 — 장부에 적힌 이 회사의 원고 요건(`레터원고.요건`)으로 가정 파일의 독자층을 다시 대조해 누락 0. 초안을 `--원고생략` 으로
     냈거나 장부에 요건이 없으면 미통과(`--동결생략` 픽스처 시험에서는 보지 않는다)
     경보 둘(막지 않음) — 대조 판정 정합 · 같은 값 되풀이(`레터원고.블록경보`)
     DCF 적합성 경보(`_raw/DCF적합성.json` 판정 경보)면 결론 절 · 3분 레터의 고지 문단(`레터3분.적합성머리`)이 레터에 두 곳 있어야 한다
     주가와 평가값이 문턱 넘게 다르면 괴리 점검(`주가점검.py 괴리`)의 오류가 0 이고 역산 절 「주가와 평가값이 차이 나는 까닭」 이 레터에 있어야 한다(1.3.3) ·
     공시 밖 가치(`_raw/모델밖가치.json`)가 발동했고 차이가 있으면 레터가 그 재료를 읽었고 역산 절 「공시 밖 사업이 메워야 할 값」 이 레터에 있어야 한다
  ⑮ 지렛대 — 「값을 가장 크게 가르는 가정」(장부 「지렛대」 — `레터이야기.지렛대셈` 으로 다시 셈해 맞댄다)이 본편 결론 ·
     민감도 절 · 3분 레터 · 결합 민감도 손잡이 · 인터랙티브 격자 손잡이 다섯 자리에서 같다(재료 파일이 없는 자리는 「재료 없음」 으로 적고 지나간다)
     1.3.3 — 듀엣의 핵심 가정도 같다. 목표 영업이익률에 맞춘 원가 줄이 결론 · 3분 레터에 줄 이름으로 서지 않는다. 위험 하나만 켠 값이 비관보다
     낮거나(`관측.위험[].꼬리`) 비용만 비관인 값이 기준보다 높으면(`시나리오이야기.비관.비용순서까닭`) 까닭이 있어야 한다
  ⑯ 결론 다섯 줄 — ⑬ 의 앞부분 점검(`레터문장.결론점검`): 본편 1절 · 3분 레터 맨 앞에 값 · 가격(종가가 있으면) · 갈림 줄, 두 자리의 글이 같고 권유어 0.
     레터 v27 5단계 — 3분 레터 결론이 핵심 숫자 표(「| 항목 | 값 |」) + 판단 문단이면 표 칸의 숫자 · 이름을 본편 1절 같은 자리 줄과, 문단의 문장을
     본편 1절 결론 줄의 같은 문장과 맞댄다(`레터이야기.결론표자리` · `결론삼분밖`)
  ⑱ 이름 · 정의 일관(L6) — 막음: 같은 이름(값 칸 하나인 표의 줄 이름 = 본문에서 그 이름 바로 뒤의 숫자)에 다른 값 — 두 값이 장부의 다른 실제 키
     (가상 셈 · 역산 내재값과 그것을 쓴 식 · 같은 키의 어림 · 다른 시나리오 키 · 조건문의 값은 뺀다) · 그림 · 표 번호 겹침 · 그림 블록의 표 머리가 다른 그림을 가리킴 ·
     없는 그림 · 절 · 부록을 가리키는 상호참조 · 다른 줄은 다 찬 글 칸의 빈 칸 · 「오류 0건」 인데 입력이 계산에 닿지 않는 미결 줄 ·
     「N건이 해소되지 않았다(부록 X)」 와 그 부록의 열린 줄 수. 경보는 두지 않는다(L4)
     1.1.2 덧 검사(`레터정합.py` · 설정 `정합설정.json` — ⑱ 에: 빈 부록 참조 · 표 구성 합 ≠ 합계 · 서술 같은 이름 다른 값 · 격자 채택값 · 실적 · 추정 열 정의 ·
     3분 범위 밖 역산값 · 사실 조건(외부 범위 · 「함께 적었다」 대상) · 펴지지 않은 자리표시 · 판단 변경 전파 · 부록 G 빈칸).
㉓ 값 하한 · 같은 이름 다른 값(`가치점검.py`). 장부의 세 시나리오 영업가치 · 주주가치 · 주당가치가 0 이하이거나 비면 막는다
   (0 으로 잘라 붙이지 않는다). 순현금 · 순차입금 · 순부채(`정합설정.json` 「같은이름값」)에 붙은 금액이 레터 · 엑셀 마감본 글 칸 · 듀엣 판에서
   장부 키(기준 11번 31)의 값과 다르면 막는다. 정의가 다르면 이름을 다르게 쓴다(「리스부채를 뺀 순현금」). 자체검사 92 · 93 이 먼저 같은 판정을 한다
⑦ 의 가격 성립 셈(장부 키 「가:」 — 전사 단순 역산 · 매출 구분별 역산 · 덧씌운 증설 · 조합)은 장부에 실린 입력으로 다시 셈하고,
그 입력이 회차 폴더의 `레터_가격성립.json` 과 같은지 본다.
입력을 못 찾으면 통과가 아니라 「확인 못 함」으로 미통과다. `--동결생략` 은 픽스처 시험 전용이다(⑤ · ⑥ 을 보지 않고 출력에 적는다).
R1b — 부록 G 의 효과(장부 키 「가:뒤효과」)는 장부에 실린 부록 입력으로 다시 셈하고 그 입력이 회차의 `레터부록.json` 과 같은지 본다.
레터는 HTML 한 장(3분 레터 + 본편 + 부록 · 회차에 민감도 격자가 있으면 움직이는 모듈을 그 절 끝에 — ⑦-2 합본).
마크다운은 초안 전부(3분 레터 + 본편 + 부록). 검사는 그 글 전부에 건다(3분 레터의 숫자도 장부와 맞댄다).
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


_방향말 = {"이 주가보다 높음": 1, "이 주가보다 높습니다": 1, "이 주가를 넘음": 1, "이 주가를 넘습니다": 1,
         "이 주가보다 낮음": -1, "이 주가보다 낮습니다": -1, "이 주가에 못 미침": -1, "이 주가에 못 미칩니다": -1}
_방향식 = re.compile(r"((?:약\s*)?[\d][\d,.]*\s*(?:만 원|억 원|원|달러))\s*(?:\(|으로\s*|로\s*)(" + "|".join(sorted(_방향말, key=len, reverse=True)) + r")")


def 방향어긋남(글, 장부):
    """1.6 — 「값(이 주가보다 높음 · 낮음 · 넘음 · 못 미침)」 이 장부의 값과 종가로 다시 견준 방향과 같은가(R15 를 게이트가 다시 본다).
    값 글과 같은 글을 가진 장부 값 가운데 어느 것도 적힌 방향에 맞지 않으면 어긋남. 종가를 장부에서 못 찾으면 보지 않는다."""
    숫 = 장부.get("숫자") or []
    종 = next((x.get("값") for x in 숫 if x.get("키") == "민:표4:종가" and isinstance(x.get("값"), (int, float))), None)    # 16아 검토 — 다른 「:종가」 키(퍼즐 고점 · 갭해석)를 집지 않게
    if 종 is None:
        return []
    밖 = []
    for n, 줄 in enumerate((글 or "").split("\n"), 1):
        for m in _방향식.finditer(줄):
            t = re.sub(r"^약\s*", "", m.group(1)).strip()
            쪽 = _방향말[m.group(2)]
            후보 = [x.get("값") for x in 숫 if x.get("글") == t and isinstance(x.get("값"), (int, float))]
            if 후보 and not any((v - 종) * 쪽 > 0 for v in 후보):
                밖.append("%d행 「%s(%s)」 — 장부 값 %s · 종가 %s" % (n, t, m.group(2), format(후보[0], ",.0f"), format(종, ",.0f")))
    return 밖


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

def _절글(글, 키):
    """본편(「# 본편」 아래 · 부록 앞)의 그 절(제목 앞쪽 = `레터본문._제목기본[키]` 의 「 : 」 앞) 글 — 없으면 None.
    머리줄은 쉬운 말로 바뀐다(「법인세와 FCFF」 은 「법인세와 회사에 남는 현금흐름」 · 「Terminal Value」 는 「영구가치」) — 두 쪽 모두 `용어.머리말` 로 견준다."""
    import 레터본문 as _B                                    # noqa: PLC0415
    import 용어 as _용                                        # noqa: PLC0415
    i = 글.find("\n# 본편")
    if i < 0:
        return None
    몸 = 글[i:]
    j = 몸.find("\n# 부록")
    몸 = 몸[:j] if j > 0 else 몸
    앞 = _용.머리말(_B._제목기본[키].split(" : ")[0])
    for 조각 in re.split(r"\n(?=## \d+\. )", 몸):
        m = re.match(r"## \d+\. (.+)", 조각)
        if m and _용.머리말(m.group(1).split(" : ")[0].strip()) == 앞:
            return 조각
    return None


def _삼분글(글):
    i, j = 글.find("## 3분 레터"), 글.find("\n# 본편")
    return 글[i:j] if (i >= 0 and j > i) else None


def _독자말(s):
    """3분 레터의 독자 층 용어 바꿈(`용어.독자로`)을 글 한 조각에 — 본편 글과 3분 레터 글을 같은 잣대로 견준다."""
    import 용어                                              # noqa: PLC0415
    s, _ = 용어.옛말로(용어.풀이걷기(s))                     # 레터를 쓸 때와 같은 차례(옛말 먼저) · 첫 풀이는 걷고 견준다
    s, _ = 용어.화면말로(s)                                  # 그다음 화면말
    t, _ = 용어.독자로("## 3분 레터\n\n%s\n\n# 본편" % s)
    t = t[t.index("\n\n") + 2:t.rindex("\n\n# 본편")]
    return re.sub(r"\s+", " ", t).strip()


def _덮나(손대상들, d):
    """손잡이 대상 목록들이 지렛대를 덮나 — 번호 지렛대는 번호가 모두 들었나, WACC 지렛대는 WACC 대상 손잡이가 있나, 그 밖은 대상이 같은 손잡이가 있나."""
    번 = {("%s" % b) for b in d.get("번호들") or [] if ("%s" % b).isdigit()}
    대 = ["%s" % x for x in d.get("대상") or []]
    모 = set()
    for 대상 in 손대상들:
        모 |= {("%s" % x).replace("A-", "") for x in 대상 or []}
    if 번:
        return 번 <= 모
    if 대 and all(x.startswith("WACC") for x in 대):
        return any(x.startswith("WACC") for x in 모)
    return bool(대) and set(대) <= 모


def 조사공백검사(가정, 편):
    """⑭ 조사 공백(경쟁사 줄 0 따위) — 레터는 내되 공백 한 줄이 글자 그대로 있어야 한다. → (공백 목록, 걸림 글 목록)."""
    원고모듈 = importlib.import_module("레터원고")
    if not hasattr(원고모듈, "조사공백들") or not isinstance(가정, dict):
        return [], []
    공백들 = 원고모듈.조사공백들(가정)
    편줄 = {re.sub(r"\s+", " ", x).strip() for x in (편 or "").splitlines()}
    공백글 = re.sub(r"\s+", " ", 원고모듈.경쟁공백글(가정)).strip() if 공백들 else ""
    걸 = ["%s: 조사 공백(%s 없음)인데 레터에 공백 한 줄(「%s」)이 그대로 없다. 공백을 지우거나 고치지 않는다" % (g["자리"], g["없음"], 공백글[:60])
         for g in 공백들 if 공백글 not in 편줄]               # 표지 글자만이 아니라 공백 한 줄 전체가 그대로 남아 있어야 한다
    return 공백들, 걸


def 지렛대표어긋남(가정, d, 값):
    """민감도 절 표에서 가장 넓게 움직인 가정이 지렛대보다 넓으면 그 사실 글, 아니면 "". 표의 줄 = 저자 표(`Narrative.동인.표`)나 근거 범위 후보."""
    import 레터이야기 as N                                   # noqa: PLC0415
    기 = 값("R:기준:2.DCF:68")
    if not 기 or not d.get("하키") or not d.get("상키") or (N._지렛대설정().get("선언보다넓으면") or "1위") != "1위":
        return ""

    def 폭(키들):
        vs = []
        for k in 키들:
            try:
                v = 값(k) if isinstance(k, str) else None
            except Exception:                                # noqa: BLE001
                v = None
            vs += [v] if v is not None else []
        return N.주당폭(기, vs)
    표 = ((가정.get("Narrative") or {}).get("동인") or {}).get("표") if isinstance((가정.get("Narrative") or {}).get("동인"), dict) else None
    줄 = ([(x.get("이름"), (x.get("낮음"), x.get("높음"))) for x in 표 if isinstance(x, dict)] if isinstance(표, list) else []) + [
        (c.get("묶음"), (c.get("하키"), c.get("상키"))) for c in d.get("후보") or []]
    나, 큰 = 폭((d["하키"], d["상키"])), max(줄, key=lambda t: 폭(t[1]), default=None)
    if 큰 is None or 폭(큰[1]) <= 나 * (1 + 1e-9) + 1e-9:
        return ""
    return "민감도 표에서는 「%s」 이 주당가치를 가장 크게 움직이는데(폭 %s) 문장은 「%s」(폭 %s)을 댄다" % (
        큰[0], format(폭(큰[1]), ",.0f"), d.get("이름") or "+".join(d.get("대상") or []), format(나, ",.0f"))


def 지렛대검사(본, 가정, 장부, 원, 편, 재료):
    """⑮ — 「값을 가장 크게 가르는 가정」 이 다섯 자리(본편 결론 · 민감도 절 · 3분 레터 · 결합 민감도 손잡이 · 격자 손잡이)에서 같은가.
    장부의 지렛대를 같은 함수(`레터이야기.지렛대셈`)로 다시 셈해 대상을 맞대고, 이름(장부 「이름들」 — 3분 레터는 독자 층 말로 바꿔)이 세 글 자리에 있는지,
    두 재료 파일의 손잡이가 그 가정을 덮는지 센다. → (걸림, 셈 글). 장부에 지렛대가 없으면(옛 판) 보지 않는다."""
    import importlib                                          # noqa: PLC0415
    import 레터이야기 as N                                   # noqa: PLC0415
    d = (장부 or {}).get("지렛대")
    if not d:
        return [], "장부에 지렛대가 없다(옛 판 레터) — 보지 않음"
    걸 = []
    try:
        _오, _경, 구, _축 = importlib.import_module("엔진.스키마").검증전부(가정)
        다 = N.지렛대셈(가정, 구, 원.get("민"), lambda k: 본.키풀기(k, 원), 원=원)       # 1.1.7 — 대안 사양 후보(부록 입력 · 재료 파일)도 같은 원으로
    except Exception as e:                                   # noqa: BLE001
        다 = None
        걸.append("지렛대를 다시 셈하지 못했다(%s: %s)" % (type(e).__name__, str(e)[:80]))
    if 다 is not None and (["%s" % x for x in 다.get("대상") or []] != ["%s" % x for x in d.get("대상") or []]
                          or (다.get("하키"), 다.get("상키")) != (d.get("하키"), d.get("상키"))):
        걸.append("지렛대가 장부와 다르다(장부 %s · 다시 셈 %s)" % ("+".join(d.get("대상") or []), "+".join(다.get("대상") or [])))
    if 다 is not None:                                       # 민감도 절의 표(폭이 큰 가정부터)와 지렛대 문장이 같은 가정을 말하나
        앞 = 지렛대표어긋남(가정, 다, lambda k: 본._n(본.키풀기(k, 원)))
        if 앞:
            걸.append(앞)
    이름들 = [x for x in (d.get("이름들") or [d.get("이름")]) if x]
    자리 = []
    for 이름, 글 in (("본편 결론", _절글(편, "결론")), ("민감도 절", _절글(편, "민감도")), ("3분 레터", _삼분글(편))):
        if 글 is None:
            자리.append("%s 없음" % 이름)
            continue
        몸 = re.sub(r"\s+", " ", importlib.import_module("용어").풀이걷기(글))                # 첫 풀이가 가정 이름 안에 붙어도 그 이름으로 센다
        몸 = 몸 + " " + re.sub(r"[가-힣]+\(([A-Za-z][^)]*)\)", lambda m: m.group(1), 몸)      # 병기 꼴(「정상화(Normalization) 영업이익률」)도 그 이름으로 센다(1.1.2)
        몸 = 몸 + " " + re.sub(r"(?<=[A-Za-z])\([가-힣][^()]*\)", "", 몸)                  # 1.1.7 — 영문 뒤 우리말 병기(「Unlevered Beta(무차입 베타) 사양」)도
        # 병기 용어(용어표 「병기」)는 첫 등장 뒤 우리말로만 적힌다(「Unlevered Beta」 → 「빚 영향을 뺀 베타」). 레터를 쓸 때와 같은 바꿈(`용어.영어를우리말`)의 꼴도 그 이름으로 센다
        있 = any(re.sub(r"\s+", " ", x) in 몸 or re.sub(r"\s+", " ", importlib.import_module("용어").영어를우리말(x)) in 몸
                or (이름 == "3분 레터" and _독자말(x) in 몸) for x in 이름들)
        자리.append("%s %s" % (이름, "같음" if 있 else "다름"))
        if not 있:
            걸.append("%s에 값을 가르는 가정 「%s」 이 없다(다른 가정을 댄다)" % (이름, d.get("이름")))
    for 이름, 키 in (("결합 민감도", "결합민감도"), ("격자", "민감도격자")):
        j = (재료 or {}).get(키)
        if not isinstance(j, dict):
            자리.append("%s 재료 없음" % 이름)
            continue
        손 = j.get("손잡이") or []
        손 = list(손.values()) if isinstance(손, dict) else 손
        덮 = _덮나([h.get("대상") for h in 손 if isinstance(h, dict)], d)
        자리.append("%s %s" % (이름, "같음" if 덮 else "다름"))
        if not 덮:
            걸.append("%s 손잡이에 값을 가르는 가정 「%s」 이 없다(재료를 다시 짓는다 — `%s.py 가정.json`)" % (이름, d.get("이름"), 키))
    return 걸, "%s — %s" % (d.get("이름"), " · ".join(자리))


순서까닭최소 = 20                                          # 위험 순서 · 비용 순서를 푸는 까닭의 최소 글자


def 순서검사(본, 가정, 원):
    """1.3.3. 위험 하나만 켠 값이 비관 시나리오보다 낮으면 `관측.위험[].꼬리`, 비용 가정만 비관으로 옮긴 값이 기준보다 높으면
    `시나리오이야기.비관.비용순서까닭` 이 있어야 한다. 값은 엔진으로 다시 셈한다. → (걸림, 셈 글)."""
    import 레터이야기 as N                                   # noqa: PLC0415
    기, 비 = (본._n(본.키풀기("R:%s:2.DCF:68" % s, 원)) for s in ("기준", "비관"))
    걸, 셈 = [], 0
    for i, x in enumerate((가정.get("관측") or {}).get("위험") or []):
        if not isinstance(x, dict) or not (x.get("바꿈") or x.get("가정") is not None):
            continue
        v = 본._n(본.키풀기("위:%d" % i, 원))
        셈 += v is not None
        if v is not None and v < 비 - 1e-6 * abs(비) and len(("%s" % (x.get("꼬리") or "")).strip()) < 순서까닭최소:
            걸.append("위험 「%s」 하나만 켠 주당가치 %s 가 비관 시나리오 %s 보다 낮다. 비관이나 위험 값을 고치거나 관측.위험[%d].꼬리 에 비관 밖에 둔 까닭을 적는다(%d자 이상)" % (
                ("%s" % (x.get("위험") or i))[:30], format(v, ",.0f"), format(비, ",.0f"), i, 순서까닭최소))
    비용 = [b for _이, 번들 in 본.폭포묶음(가정) for b in 번들 if N.절가정(b) == "비용"]
    v = 본._n(본.키풀기(N.홀로키("비관", 비용), 원)) if 비용 else None
    까 = ((가정.get("시나리오이야기") or {}).get("비관") or {}) if isinstance((가정.get("시나리오이야기") or {}).get("비관"), dict) else {}
    if v is not None and N.움직임(v, 기, N.귀속문턱()) > 0 and len(("%s" % (까.get("비용순서까닭") or "")).strip()) < 순서까닭최소:
        걸.append("비용 가정만 비관으로 옮긴 주당가치 %s 가 기준 %s 보다 높다. 비관 목표 영업이익률을 다시 정하거나 시나리오이야기.비관.비용순서까닭 에 까닭을 적는다(%d자 이상)" % (
            format(v, ",.0f"), format(기, ",.0f"), 순서까닭최소))
    return 걸, "위험 %d건 · 비용만 비관 %s" % (셈, format(v, ",.0f") if v is not None else "없음")


def 맞춤이름검사(가정, 구, 편):
    """1.3.3. 목표 영업이익률에 맞추려고 되푼 원가 줄이 결론 · 3분 레터에 회사가 밝힌 비율처럼 줄 이름으로 섰나."""
    import 레터 as _L                                       # noqa: PLC0415
    import 레터이야기 as N                                   # noqa: PLC0415
    걸 = []
    for 번, 갈 in importlib.import_module("시나리오전파").맞춤줄(가정).items():
        이 = N.이름다듬기(_L.가정이름(번, 구) or "")
        if 갈 == "원가" and 이:
            걸 += ["%s에 맞춤값 「%s」 이 회사가 밝힌 비율처럼 섰다. 「%s」 이라고 부른다" % (곳, 이, N.맞춤이름)
                  for 곳, 글 in (("본편 결론", _절글(편, "결론")), ("3분 레터", _삼분글(편))) if 이 in re.sub(r"\s+", " ", 글 or "")]
    return 걸


def 듀엣지렛대검사(가정, 경로, 판들):
    """1.3.3. 듀엣이 말한 핵심 가정(장부의 「지렛대이름」 글)이 레터와 같은 셈의 답과 같나."""
    import 레터이야기 as N                                   # noqa: PLC0415
    걸, 이름 = [], None
    for p in 판들:
        q = os.path.splitext(p)[0] + ".장부.json"
        if not os.path.isfile(q):
            continue
        글 = [x.get("글") for x in json.load(io.open(q, encoding="utf-8")).get("숫자") or [] if list(x.get("키") or [])[:2] == ["글", "지렛대이름"]]
        이름 = 이름 or (importlib.import_module("듀엣투자자").이름다듬기((N.지렛대독립(가정, 경로) or {}).get("이름") or "") if 글 else None)
        if 글 and 글[0] != 이름:
            걸.append("듀엣 %s 의 핵심 가정 「%s」 이 레터와 다르다(「%s」). 듀엣을 다시 짓는다" % (os.path.basename(p), 글[0], 이름))
    return 걸


# ══════════════════════════════════════════════════════════════════ ⑱ 이름 · 정의 일관(L6)
#
# 숫자가 엔진과 같아도(⑦) 레터는 틀릴 수 있다 — 같은 이름에 값이 둘이거나, 상호참조가 없는 곳을 가리키거나, 요약이 「0건」 인데 미결이
# 남았거나. 판정은 장부(`레터_초안.장부.json`)의 키 · 정의와 레터 안의 표 · 그림 · 상호참조를 근거로 한다. 확실한 것만 막는다(등급 「막음」).

_시나리오말 = ("비관", "낙관", "보조 시나리오")
_그림제목식 = re.compile(r"^\*\*(그림|표) (\d+)\. ")
_그림참조식 = re.compile(r"(?<![\w*])(그림|표) (\d+)(?=[의은는이가을를에과와도\s,.)·」]|$)")
_절참조식 = re.compile(r"(?<![\d.,])(\d{1,2})절(?!차|감|반|대|약|단|벽|호|정|제|실|묘|친|교|판|기|개|도|충|연)")
_부록참조식 = re.compile(r"부록 ([A-Z])(?![\w])")
_열린말 = ("미해결", "미결", "확인 필요", "미통과", "열림", "대기")
_배선결함말 = ("연결되지 않", "읽는 칸이 아니", "엣지가 없", "값이 움직이지 않", "계산에 들지 않", "계산에 쓰이지 않", "움직이지 않는다", "움직이지 않습니다")
_영건식 = re.compile(r"(오류|불일치|미해결|미결|경보|미비|결함)(?:는|은|가|이)?\s*(?:0건|0곳|없음|없다|없었다|없습니다|없었습니다)")


_배수 = (("조", 1e12), ("억", 1e8), ("만", 1e4), ("천", 1e3))


def _수값(t):
    """값 토큰 → (단위 종류, 절댓값, 허용 오차) — 「185.35조 원」 → (원, 1.8535e14, 5e9). 못 읽으면 None."""
    m = re.match(r"\s*[−\-+]?(\d[\d,]*(?:\.\d+)?)\s*(.*)$", t or "")
    if not m:
        return None
    s, 꼬 = m.group(1).replace(",", ""), m.group(2).strip()
    v, 자 = float(s), (len(s.split(".")[1]) if "." in s else 0)
    배 = 1.0
    for k, x in _배수:
        if 꼬.startswith(k):
            배, 꼬 = x, 꼬[len(k):].strip()
            break
    return 꼬 or "수", v * 배, 0.5 * 10 ** (-자) * 배


def _다른값(a, b):
    x, y = _수값(a), _수값(b)
    if not x or not y or x[0] != y[0]:
        return False
    return abs(x[1] - y[1]) > max(x[2], y[2]) + 1e-12 * max(1.0, x[1])


def _이름꼴(s):
    s = re.sub(r"\*\*|<[^>]+>|^[　\s]+|^\((?:[+−\-=×÷])\)\s*", "", s or "").strip()
    return re.sub(r"\s+", "", s.replace("의 ", " "))


_흔한이름 = {"합계", "소계", "계", "기준", "비관", "낙관", "차이", "기타", "값", "구분", "항목", "그밖", "영구기간", "평균", "중앙값"}


def _쪼갬(편):
    """레터 → 줄 [(행번호, 글, 몫)] — 몫은 「삼분」 · 「본편」 · 「부록」 · 「머리」."""
    몫, out = "머리", []
    for n, 줄 in enumerate(편.split("\n"), 1):
        t = 줄.rstrip()
        if t.startswith("## 3분 레터"):
            몫 = "삼분"
        elif t == "# 본편":
            몫 = "본편"
        elif t == "# 부록":
            몫 = "부록"
        out.append((n, t, 몫))
    return out


def _표칸(줄):
    t = 줄.strip()
    if t.startswith("|"):
        t = t[1:]
    if t.endswith("|"):
        t = t[:-1]
    return [c.strip(" \t\r\n") for c in t.split("|")]   # 전각 공백(「　」)은 남긴다(내역 줄 표지, ⑱ 표 구성 합 · 빈 칸 검사가 뺀다)


def _표들(줄들):
    """줄 → 표 [{"행", "머리", "줄": [(행, 칸들)], "앞", "그림", "몫", "절"}]. 앞 = 표 바로 앞 글(제목 · 설명), 그림 = 그 표가 딸린 그림 번호."""
    표, 지금, 그림, 앞, 절 = [], None, None, "", ""
    for n, t, 몫 in 줄들:
        if t.startswith("|"):
            칸 = _표칸(t)
            if 지금 is None:
                지금 = {"행": n, "머리": 칸, "줄": [], "앞": 앞, "그림": 그림, "몫": 몫, "절": 절}
                표.append(지금)
            elif all(re.fullmatch(r":?-{2,}:?", c or "") for c in 칸 if c is not None) and not 지금["줄"]:
                continue
            else:
                지금["줄"].append((n, 칸))
            continue
        지금 = None
        if not t.strip() or t.startswith("<!--"):
            continue
        m = _그림제목식.match(t)
        if m:
            그림 = (m.group(1), int(m.group(2)))
            앞 = t
            continue
        if t.startswith("#"):
            그림 = None
            절 = t
            앞 = t
            continue
        그림 = None
        앞 = t
    return 표


def _글월(줄들, 몫들=("삼분", "본편", "부록")):
    """글 월(문장) [(행, 월, 앞 월, 몫, 절)] — 산문 줄과 표 칸의 글을 마침표로 나눈다."""
    out, 절 = [], ""
    for n, t, 몫 in 줄들:
        if 몫 not in 몫들 or not t.strip() or t.startswith("<!--"):
            continue
        if t.startswith("#"):
            절 = t
            continue
        조각들 = _표칸(t) if t.startswith("|") else [t]
        for 조 in 조각들:
            월들 = [x.strip() for x in re.split(r"(?<=[다음함임])\.\s+|(?<=[다음함임])\.$", 조) if x.strip()]
            for i, w in enumerate(월들):
                out.append((n, w, 월들[i - 1] if i else "", 몫, 절))
    return out


def _맥(글):
    """글이 말하는 시나리오 — 비관 · 낙관 · 보조 가운데 하나면 그것, 없으면 기준, 둘 이상이면 「여럿」(견주지 않는다)."""
    든 = tuple(x for x in _시나리오말 if x in (글 or ""))
    return 든 if len(든) == 1 else (("기준",) if not 든 else ("여럿",))


_값머리 = {"값", "금액", "수치", "기준", "기준시나리오", "결과", "적용값", "채택", "채택값"}
_가상머리 = ("가:", "민:", "대안:", "독:", "주:", "상:", "역둘:", "반:", "위:", "대안β:", "역세:", "레:")   # 1.1.6 — 역산이 함축하는 세계 · 레짐 값
_가상머리 += ("파일:반대논거:", "파일:레짐:", "파일:안정성장:영구베타:판:")   # 1.1.7 — 원고가 쓰는 같은 갈래의 파일 키(반대 논거 · 레짐 경로 · 영구기간 대안 판)도 가상 값
_가상머리 += ("파일:대안영향:",)   # 1.1.14 — 대안 사양(판단대장의 대안 βU · WACC)의 주당가치는 가상 값
_가상머리 += ("정:",)   # 「ADDER 가 정한 것」 표의 값 영향 · 규칙 전 값 주당가치는 가상 값(카드 하나만 돌린 셈)
_가상머리 += ("전:", "건:", "전매:")   # 회사 전망이 전부 맞을 때의 주당가치 · 투자 건을 넣은 판과 뺀 판의 차
_가상머리 += ("보:",)   # 매출 성장 답의 보정 · 답 그대로 주당가치는 가상 값(기준 주당가치와 같은 이름 다른 값)
_가상머리 += ("파일:DCF적합성:대응:",)   # 1.1.11 — DCF 적합성 고지의 대응 판(예측기간 연장 · 값에 쓰지 않은 대조 판) 값은 가상 값


def _키시나리오(키들):
    """장부 키 목록 → 키가 가리키는 시나리오 집합(R:<시>: · A:<번>:<시>: · S:<번>:<시> · 식 안의 키)."""
    out = set()
    for k in 키들 or []:
        out |= set(re.findall(r"(?:^|[\[\s\"])(?:R:|A:\d+:|S:\d+:)(비관|기준|낙관)(?=:|$|\")", k))
    return out


def _값갈래(키들):
    """장부 키 목록 → 「실제」(엔진 · 가정 · 식) · 「가상」(가격 성립 · 민감도 · 대안 · 주가 역산 · 상수만) · None(장부에 없음)."""
    if not 키들:
        return None
    if any(_역산키(k) for k in 키들):                      # 역산 내재값(그 가격이 전제한 값) — 같은 글자의 실제 키가 우연히 겹쳐도 실제 값이 아니다(N4)
        return "가상"
    return "실제" if any(not k.startswith(_가상머리) for k in 키들) else "가상"


def _역산키(k):
    """역산 · 내재 키인가 — 주가 역산 표의 내재값(`…:내재값`)과 그것을 쓴 식, 가격 성립의 역산 셀(`가:역…`)."""
    k = "%s" % (k or "")
    return "내재값" in k or k.startswith(("가:역", "역둘:", "역세:"))


def _장부글표(장부):
    """장부 → {글: [키 …]} (꼴 「글」 은 뺀다)."""
    표 = {}
    for x in (장부 or {}).get("숫자") or []:
        if x.get("꼴") != "글" and x.get("글"):
            표.setdefault(x["글"], []).append(x.get("키") or "")
    return 표


def _절목록(줄들):
    """본편의 절 번호 · 부록 글자."""
    절, 부 = set(), set()
    for _n, t, 몫 in 줄들:
        m = re.match(r"## (\d+)\. ", t)
        if m and 몫 == "본편":
            절.add(int(m.group(1)))
        m = re.match(r"## 부록 ([A-Z])\. ", t)
        if m:
            부.add(m.group(1))
    return 절, 부


def _원고글들(가정):
    """가정 파일의 저자 글 가운데 자리표시(「{키|꼴}」)가 든 글 전부(펴기 전) — ⑱ 이 본문 숫자가 어느 키로 찍혔는지 찾는다."""
    out = []

    def 돌(v):
        if isinstance(v, str):
            if "{" in v and "}" in v:
                out.append(v)
        elif isinstance(v, dict):
            for x in v.values():
                돌(x)
        elif isinstance(v, list):
            for x in v:
                돌(x)
    돌(가정 if isinstance(가정, dict) else {})
    return out


def _자리키(안):
    """자리표시 안(「파일:…」 · 「÷ R:… R:…」 · 「CAGR R:… R:…」) → 장부 키(식이면 「식:[…]」 — 레터가 적는 꼴과 같게). 못 읽으면 None."""
    안 = (안 or "").strip()
    if "·" in 안 and ":" not in 안.rsplit("·", 1)[1] and " " not in 안.rsplit("·", 1)[1].strip():
        안 = 안.rsplit("·", 1)[0].strip()                     # 「{키·꼴}」 도 「{키|꼴}」 로 읽는다(레터이야기.펴기 와 같게)
    if not 안 or 안.startswith(("절:", "눈금:", "백 ")):
        return None
    부 = 안.split()
    try:
        import 레터이야기 as _N                               # noqa: PLC0415
        연산 = _N._연산
    except Exception:                                        # noqa: BLE001
        연산 = ("÷", "×", "−", "합", "괴리", "음", "CAGR")
    if 부 and 부[0] in 연산:
        def 수(x):
            try:
                return float(x) if not re.match(r"^[A-Za-z가-힣]", x) else x
            except ValueError:
                return x
        return "식:" + json.dumps([부[0]] + [수(x) for x in 부[1:]], ensure_ascii=False)
    return 안 if len(부) == 1 else None


def _부른키(원고글들, 이름, 값글, 글표):
    """1.1.19 — 본문의 「이름 + 숫자」 가 저자 글에서 어느 자리표시로 찍혔나 → 그 숫자 글을 낸 키 목록(못 찾으면 None).
    같은 글자의 숫자가 장부에 실제 · 가상 키로 함께 있을 때(가상 값 「영구기간 영업이익률은 45.8%」 와 원가 표의 실제 식 키 45.8%)
    글자로 키를 찾으면 가상 값을 실제 값으로 읽는다 — 문장이 부른 자리표시의 키로 가른다."""
    날 = [re.sub(r"(?<=\S)의$", "", x) for x in (이름 or "").split() if x]
    if not 날 or not 원고글들:
        return None
    식 = re.compile(r"(?<![가-힣A-Za-z])" + r"(?:의)?\s*".join(re.escape(x) for x in 날) +
                   r"(?:은|는|이|가|을|를|도|만)?\s*(?:약\s*)?\{([^{}|]+?)(?:\|([^{}|]+))?\}")
    후보 = set(글표.get(값글) or [])
    찾은 = []
    for g in 원고글들:
        for m in 식.finditer(g):
            k = _자리키(m.group(1))
            if k and k in 후보:
                찾은.append(k)
    return sorted(set(찾은)) or None


_기간구식 = re.compile(r"(?:19|20)\d\d(?:\s?년)?(?:\s?회계연도)?(?:\s?(?:상반기|하반기|[1-4]분기))?|상반기|하반기|영구기간|예측기간")
_기간구들 = (r"(?:%s)(?:\s*(?:~|·|,|과|와|및|부터|까지|에는|에|의)?\s*(?:%s))*(?:에는|에|의|부터|까지)?" % (_기간구식.pattern, _기간구식.pattern))


# 1.1.19 — 숫자 뒤의 견줌 말(을 넘어 · 넘으면 · 이상 · 이하 · 미만 · 초과 · 아래 · 밑돌 · 웃돌 · 에 못 미치 …) — 그 숫자는 대상의 값이 아니라 견준 문턱이다
#   「아래 표」 같은 가리킴은 뺀다
_문턱식 = re.compile(r"\s*(?:\([^)]*\)\s*)?(?:을|를|이|가|에|보다)?\s*(?:넘|초과|이상|이하|미만|미달|밑돌|웃돌|하회|상회|못\s?미치|미치지"
                    r"|아래(?!\s*(?:표|그림|절|와|의|에서|처럼|에)))")


_변동식 = re.compile(r"\s*(?:\([^)]*\)\s*)?(?:만큼|더|높|낮|내려|올라|오르|달라|늘|줄|움직|차이|빠|커|작|변)")      # 숫자 뒤 변동 폭 말(⑱ 두 검사가 같이 쓴다)


def 문턱값(뒤):
    """⑱ 같은 이름 다른 값 — 본문 숫자 바로 뒤 글(`뒤`)이 견줌 말로 이어지면 True(그 숫자는 문턱이다 — 같은 이름의 값으로 모으지 않는다).
    `레터정합.서술값` 도 같은 판정을 쓴다."""
    return bool(_문턱식.match(뒤 or ""))


def _키목록(x, 글표):
    """⑱ 이름값 한 줄 → 그 숫자를 낸 장부 키 목록(부른 자리표시로 가른 것이 있으면 그것)."""
    return x[4] if len(x) > 4 and x[4] else 글표.get(x[1])


def 이름일관(편, 장부, 가정=None):
    """⑱ L6 — [{"등급", "항목", "자리", "내용"}]."""
    걸 = []
    줄들 = _쪼갬(편)
    표 = _표들(줄들)
    글표 = _장부글표(장부)
    표행 = {n for n, t, _몫 in 줄들 if t.startswith("|")}

    def 걸기(등급, 항목, 자리, 내용):
        걸.append({"등급": 등급, "항목": 항목, "자리": 자리, "내용": 내용})

    # ── 그림 · 표 번호 겹침 · 그림 블록의 표 머리가 다른 그림을 가리킴 · 없는 그림 · 절 · 부록을 가리키는 상호참조 [막음]
    제목 = {}
    for n, t, 몫 in 줄들:
        m = _그림제목식.match(t)
        if m and 몫 in ("삼분", "본편", "부록"):
            제목.setdefault(("문서", m.group(1), int(m.group(2))), []).append(n)
    for (무리, 종, 번), 행들 in sorted(제목.items(), key=lambda x: x[1][0]):
        if len(행들) > 1:
            걸기("막음", "그림 · 표 번호 겹침", "%s행" % " · ".join(map(str, 행들)), "%s %d 이(가) %d번 쓰였다" % (종, 번, len(행들)))
    있는번 = {(종, 번) for (_무, 종, 번) in 제목}
    for t in 표:
        m = re.match(r"(그림|표) (\d+)의 ", t["머리"][0] if t["머리"] else "")
        if not m:
            continue
        가리킴 = (m.group(1), int(m.group(2)))
        if t["그림"] and 가리킴 != t["그림"]:
            걸기("막음", "상호참조 — 표 머리가 다른 그림을 가리킴", "%d행" % t["행"],
                 "%s %d 아래 표의 머리가 「%s」 다" % (t["그림"][0], t["그림"][1], t["머리"][0]))
        elif 가리킴 not in 있는번:
            걸기("막음", "상호참조 — 없는 번호", "%d행" % t["행"], "「%s」 — %s %d 이(가) 없다" % (t["머리"][0], *가리킴))
    절, 부 = _절목록(줄들)
    for n, t, 몫 in 줄들:
        if 몫 not in ("삼분", "본편", "부록") or _그림제목식.match(t) or t.startswith("#"):
            continue
        첫칸 = _표칸(t)[0] if t.startswith("|") else ""
        for m in _그림참조식.finditer(t):
            if (m.group(1), int(m.group(2))) not in 있는번 and not 첫칸.startswith(m.group(0)):
                걸기("막음", "상호참조 — 없는 번호", "%d행" % n, "「%s」 이(가) 없다" % m.group(0))
        if 절:
            for m in _절참조식.finditer(t):
                if int(m.group(1)) not in 절:
                    걸기("막음", "상호참조 — 없는 절", "%d행" % n, "「%s」 — 본편에 그 절이 없다" % m.group(0))
        if 부:
            for m in _부록참조식.finditer(t):
                if m.group(1) not in 부:
                    걸기("막음", "상호참조 — 없는 부록", "%d행" % n, "「%s」 — 그 부록이 없다" % m.group(0))

    # ── 내용이 빈 칸 [막음] — 다른 줄은 다 찬 글 칸(머리가 있는 열)에서 한 줄만 비었다
    for t in 표:
        if len(t["줄"]) < 4:
            continue
        for j, 머 in enumerate(t["머리"]):
            if j == 0 or not 머:
                continue
            칸들 = [(n, (칸[j] if j < len(칸) else "")) for n, 칸 in t["줄"]
                  if 칸 and 칸[0] and not 칸[0].startswith("　") and _이름꼴(칸[0]) not in _흔한이름]
            if len(칸들) < 4:
                continue
            빈 = [n for n, c in 칸들 if not c.strip()]
            글칸 = [c for _n, c in 칸들 if c.strip() and not 값토큰.fullmatch(c.strip()) and len(c.strip()) >= 8]
            if 빈 and len(빈) * 5 <= len(칸들) and len(글칸) * 2 >= len(칸들):
                걸기("막음", "내용이 빈 칸", " · ".join("%d행" % n for n in 빈), "「%s」 칸이 비었다(표 %d행 · 같은 열 %d줄 가운데 %d줄)"
                     % (머, t["행"], len(칸들), len(빈)))

    # ── 같은 이름 다른 값 [막음] — 값 칸이 하나인 표(머리가 「구분 | 기준」 · 「항목 | 값」 꼴) 줄의 이름과, 같은 이름 바로 뒤에 붙은 본문 숫자.
    #    두 값이 모두 장부에 있고 실제 셈(엔진 · 가정 · 식 키)이면 막고, 장부 밖 값이 끼면 경보. 가상 셈(가격 성립 · 민감도 · 대안)의 값은 같은 대상이 아니다
    이름값 = {}
    for t in 표:
        if len(t["머리"]) != 2 or _이름꼴(t["머리"][1]) not in _값머리:
            continue
        for n, 칸 in t["줄"]:
            if len(칸) < 2:
                continue
            이 = _이름꼴(칸[0])
            m = 값토큰.search(칸[1] or "")
            if len(이) < 4 or 이 in _흔한이름 or not m or 칸[1].strip().strip("*") != m.group(0):
                continue
            이름값.setdefault(이, []).append((n, m.group(0), _맥(t["머리"][1] + " " + 칸[0]), 칸[0].strip("* ")))
    이름식 = {}
    for 이 in 이름값:
        원 = re.sub(r"^\((?:[+−\-=×÷])\)\s*", "", 이름값[이][0][3])
        날 = [re.sub(r"(?<=\S)의$", "", x) for x in 원.split() if x]
        if 날:
            이름식[이] = (날[0], re.compile(r"(?<![가-힣A-Za-z])" + r"(?:의)?\s*".join(re.escape(x) for x in 날) +
                                         r"(?:은|는|이|가|을|를|도|만)?\s*(?:약\s*)?(" + 값토큰.pattern.replace(r"(?<![\w.,])", "") + ")"))
    줄글 = {n: t for n, t, _몫 in 줄들}
    원고글들 = None
    for n, 월, 앞월, 몫, _절 in _글월(줄들):
        if n in 표행:
            continue
        for 이, (첫, 식) in 이름식.items():
            if 첫 not in 월:
                continue
            for m in 식.finditer(월):
                if _변동식.match(월[m.end():]) or m.group(1)[:1] in "+−-":
                    continue                                 # 「주당가치가 6만 원 낮아진다」 — 수준이 아니라 변동 폭
                if 문턱값(월[m.end():]):
                    continue                                 # 1.1.19 「… 8조 원을 넘어」 — 견준 문턱이지 그 이름의 값이 아니다
                if re.search(r"[가-힣](?:면|라면|어도|아도|더라도)\s|경우\s", 월[:m.start()]) or                         re.match(r"\s*(?:로|으로)\s*(?:두|놓|바꾸|올리|낮추|옮기|잡)", 월[m.end():]):
                    continue                                 # 「… 로 두면 주당가치는 …」 — 가정을 바꾼 셈이지 같은 대상이 아니다
                앞시 = re.search(r"(비관|낙관|기준|보조) 시나리오(?:의)? $", 월[max(0, m.start() - 12):m.start()])
                맥 = (앞시.group(1),) if 앞시 else _맥(줄글.get(n, 월))
                키들 = None
                if len({_값갈래([k]) for k in 글표.get(m.group(1)) or []}) > 1:      # 같은 글자에 실제 · 가상 키가 함께 — 부른 자리표시로 가른다
                    if 원고글들 is None:
                        원고글들 = _원고글들(가정)
                    키들 = _부른키(원고글들, 이름값[이][0][3], m.group(1), 글표)
                이름값[이].append((n, m.group(1), _맥(_절) if 맥 == ("기준",) and not 앞시 else 맥, 이름값[이][0][3], 키들))
    for 이, 목록 in 이름값.items():
        for 맥 in {x[2] for x in 목록}:
            if 맥 == ("여럿",):
                continue
            같 = [x for x in 목록 if x[2] == 맥]
            for i in range(1, len(같)):
                a, b = 같[0], 같[i]
                if not _다른값(a[1], b[1]):
                    continue
                ka, kb = _키목록(a, 글표), _키목록(b, 글표)
                fa, fb = _값갈래(ka), _값갈래(kb)
                if "가상" in (fa, fb) or set(ka or []) & set(kb or []):
                    continue                                 # 가상 셈의 값 · 같은 키를 다른 자리수로 찍은 값(어림)
                sa, sb = _키시나리오(ka), _키시나리오(kb)
                if sa and sb and not (sa & sb):
                    continue                                 # 장부 키가 서로 다른 시나리오의 값이다
                if fa == fb == "실제":                       # 장부 밖 값이 끼면 막지 않는다(경보는 L4 에서 지웠다)
                    걸기("막음", "같은 이름 다른 값", "%d행 · %d행" % (a[0], b[0]), "「%s」 이(가) %s 와 %s · 장부 키 %s · %s" % (
                        a[3], a[1], b[1], ka[0][:48], kb[0][:48]))
                break

    # ── 1.1.19 한 값 이름에 기간마다 다른 값 [막음] — 값 칸이 하나인 표 줄의 이름(기간 말 없음 — 「한계세율 | 27.5%」)이 본문에서
    #    「이름 + 토씨 + 기간 말 + 숫자」(「법정 한계세율은 2026년 하반기 23.5%, …」)로 다른 값을 받으면, 한 값의 개념 이름이 기간마다 다른 값에 붙었다
    #    같은 시나리오 · 실제 값끼리만 막는다
    for 이, 목록 in 이름값.items():
        a = 목록[0]
        if a[0] not in 표행 or _기간구식.search(a[3]):
            continue
        날 = [re.sub(r"(?<=\S)의$", "", x) for x in re.sub(r"^\((?:[+−\-=×÷])\)\s*", "", a[3]).split() if x]
        if not 날:
            continue
        식 = re.compile(r"(?<![가-힣A-Za-z])" + r"(?:의)?\s*".join(re.escape(x) for x in 날) + r"(?:은|는|이|가)\s*" + _기간구들 +
                       r"\s*(?:약\s*)?(" + 값토큰.pattern.replace(r"(?<![\w.,])", "") + ")")
        for n, 월, 앞월, 몫, _절 in _글월(줄들):
            if n in 표행 or 날[0] not in 월:
                continue
            for m in 식.finditer(월):
                b = m.group(1)
                if b[:1] in "+−-" or not _다른값(a[1], b) or _변동식.match(월[m.end():]) or 문턱값(월[m.end():]):
                    continue                                 # 변동 폭 · 문턱(「… 을 넘어」)은 같은 이름의 값이 아니다 — 위 「같은 이름 다른 값」 과 같은 판정
                맥 = _맥(줄글.get(n, 월))
                if (_맥(_절) if 맥 == ("기준",) else 맥) != a[2]:
                    continue
                ka, kb = 글표.get(a[1]), 글표.get(b)
                fa, fb = _값갈래(ka), _값갈래(kb)
                if "가상" in (fa, fb) or set(ka or []) & set(kb or []):
                    continue
                if fa == fb == "실제":
                    걸기("막음", "같은 이름 다른 값", "%d행 · %d행" % (a[0], n),
                         "「%s」 은(는) 표에서 한 값(%s)인데 본문 「%s」 이(가) 기간마다 다른 값을 붙였다 — 다른 개념이면 다른 이름으로" % (a[3], a[1], m.group(0)[:60]))
                break

    # ── 요약 「0건」 대 미결 [막음] — 상태 칸이 열린 줄이 남았는데 본문 · 요약이 0건이라 한다
    열린 = []
    for t in 표:
        상 = [j for j, h in enumerate(t["머리"]) if h in ("상태", "판정", "결과")]
        if not 상:
            continue
        for n, 칸 in t["줄"]:
            v = 칸[상[0]] if 상[0] < len(칸) else ""
            if any(w == v.strip() or v.strip().startswith(w) for w in _열린말):
                열린.append((n, " ".join(칸), t))
    배선 = [x for x in 열린 if any(w in x[1] for w in _배선결함말)]
    for n, 월, _앞, 몫, _절 in _글월(줄들, ("삼분", "본편")):
        for m in _영건식.finditer(월):
            종 = m.group(1)
            if 종 in ("미해결", "미결") and 열린:
                걸기("막음", "요약 0건 대 미결", "%d행 · %d행" % (n, 열린[0][0]), "「%s」 인데 상태가 열린 줄이 %d줄 남았다" % (m.group(0), len(열린)))
            elif 종 in ("오류", "결함") and 배선:
                걸기("막음", "요약 0건 대 미결", "%d행 · %d행" % (n, 배선[0][0]),
                     "「%s」 인데 입력이 계산에 닿지 않는다는 미결 항목이 %d줄 남았다(%s)" % (m.group(0), len(배선), 배선[0][1][:60]))
    for n, 월, _앞, 몫, _절 in _글월(줄들, ("삼분", "본편")):     # 「N건 … 해소되지 않았다(부록 X)」 와 그 부록의 열린 줄 수
        m = re.search(r"(\d+)건이 해소되지 않았다\(부록 ([A-Z])\)", 월)
        if m:
            수 = sum(1 for x in 열린 if _부록머리(줄들, x[0]) == m.group(2))
            if 수 and 수 != int(m.group(1)):
                걸기("막음", "요약 수 대 미결 줄 수", "%d행" % n, "「%s건」 인데 부록 %s 의 열린 줄은 %d줄" % (m.group(1), m.group(2), 수))

    return 걸


def _부록머리(줄들, 행):
    """그 행이 든 부록의 글자."""
    글자 = None
    for n, t, _몫 in 줄들:
        if n > 행:
            break
        m = re.match(r"## 부록 ([A-Z])\. ", t)
        if m:
            글자 = m.group(1)
    return 글자


def 일관검사(편, 장부, 가정, 경로=None):
    """⑱ → {"⑱": [...]}. 검사가 못 돌면 그 칸에 「막음」 한 줄(조용히 통과하지 않게)."""
    out = {}
    정합 = importlib.import_module("레터정합")              # 1.1.2 — ⑱ 의 덧 검사(빈 부록 참조 · 표 구성 합 · 서술 값 · 격자 채택값 · 열 정의 · 3분 역산 ·
    #                                                         사실 조건 · 자리표시 · 판단 변경 전파 · 부록 G)
    for 번, f in (("⑱", lambda: 이름일관(편, 장부, 가정=가정) + 정합.검사18(편, 장부, 가정) + 정합.값빈칸검사(편, 가정, 경로, 장부)),):
        try:
            out[번] = f()
        except Exception as e:                               # noqa: BLE001
            out[번] = [{"등급": "막음", "항목": "검사를 돌리지 못했다", "자리": "-", "내용": "%s: %s" % (type(e).__name__, str(e)[:160])}]
    return out



def 전망검사(회차, 편, 가정):
    """1.3.3. 회사 전망 장부가 레터에 다 실렸나. 처분 없는 전망 · 표에 빠진 줄 · 투자 전망이 있는데 「공시 투자계획이 없다」 고 쓴 문장을 잡는다."""
    import 본선넘김 as _넘                                   # noqa: PLC0415
    raw = os.path.join(회차 or "", "_raw")
    전망 = _넘.전망모으기(raw) if os.path.isdir(raw) else []
    조정 = [x for x in _넘.조정줄들(가정 or {}) if x.get("처분")]
    걸 = []
    빈 = _넘.처분없는(전망, 조정)
    if 빈:
        걸.append("회사 전망: 처분이 없는 전망 %d건(%s)" % (len(빈), " · ".join(r["번호"] for r in 빈[:4])))

    def 표줄(제목):
        뒤 = 편.split(제목, 1)
        return [z for z in re.split(r"\n\s*\n", 뒤[1].lstrip("*").strip(), maxsplit=1)[0].splitlines() if z.startswith("|")][2:] if len(뒤) == 2 else []
    if 조정:
        import 레터이야기 as _야                             # noqa: PLC0415
        표칸 = lambda 제목: [[c.strip() for c in z.strip("|").split("|")] for z in 표줄(제목)]  # noqa: E731
        # 1.4.0. 숫자 없는 계획은 처분 없이 서는 줄이라 빼고, 공시된 세액공제는 법인세 절의 표에서 센다
        이름빈 = {t: n for t in ("회사가 밝힌 계획과 이 평가의 가정", "투자 건별 투자 지출 · 매출 · 원가", "공시된 세액공제를 넣은 방법")
               for n in [sum(1 for c in 표칸(t) if re.sub(r"\([\d\-. ~]+\)", "", c[0]).strip() in ("", "-", "—"))] if n}
        걸 += ["회사 전망: 표 「%s」 에 이름이 빈 줄이 %d개다. 무엇을 넣고 넣지 않았는지 알 수 없다. `관측.계획조정[]` 의 `회사계획` 이나 `항목` 을 명사구나 합쇼체로 고친다" % kv for kv in 이름빈.items()]
        칸들 = [c for c in 표칸("회사가 밝힌 계획과 이 평가의 가정") if not (len(c) > 3 and c[1] == "—" and c[3].startswith(_야.숫자없는까닭[:5]))]
        실린 = len(칸들) + len(표칸("공시된 세액공제를 넣은 방법"))
        if 실린 != len(조정):
            걸.append("회사 전망: 장부의 처분 %d줄 가운데 레터 표에 실린 것이 %d줄이다. 초안을 다시 낸다" % (len(조정), 실린))
        빈까 = [c[0][:40] for c in 칸들 if len(c) >= 5 and c[2] == "넣지 않음" and c[3] in ("", "—", "확인하지 못했습니다.")]
        if 빈까:
            걸.append("회사 전망: 표에 넣지 않은 까닭이 비었다(%s). 까닭 글이 원고 검수에 걸려 빠졌는지 본다" % " · ".join(빈까))
    금액들 = [tuple((r["금액"] or {}).values()) for r in 전망 if r["막음"] and r["갈래"] == "투자"]
    if 금액들:                                                # 회사 계획 표의 줄과, 밝힌 금액을 함께 적은 문장은 계획을 빠뜨린 것이 아니다
        import 레터교열 as _교                                # noqa: PLC0415
        계획표 = 표줄("회사가 밝힌 계획과 이 평가의 가정")
        g = 가정 or {}
        명 = (g.get("메타") or {}).get("회사명") or "회사"
        남 = sorted((x["회사"] for x in (g.get("관측") or {}).get("경쟁") or [] if isinstance(x, dict) and x.get("회사") and not x.get("대상")), key=len, reverse=True)
        남식 = re.compile(r"(?:%s)(?:은|는|이|가)\s" % "|".join(map(re.escape, 남))) if 남 else None
        for z in 편.splitlines():
            넘 = False                                      # 경쟁사 주어 문장 · 주어 없는 뒤 한 문장(회사 언급 없음)
            for s in (_교.문장들(z) if z not in 계획표 else []):
                우리 = 명 in s or re.search(r"(?<![가-힣])회사", s)
                주 = bool(남식 and 남식.match(s) and not s.startswith(명))
                화 = not 우리 and (주 or (넘 and not re.match(r"\S+(?:은|는|이|가)\s", s)))
                넘 = 화 and 주
                if not 화 and re.search(r"투자\s?계획이 (?:없|공시되지 않)", s) and (
                        _넘.금액읽기(s) not in 금액들 or re.search(r"(?:원|달러)(?:의|\s?규모의?)?\s(?:\S+\s)?투자\s?계획이", s)):
                    걸.append("회사 전망: 회사가 밝힌 투자 계획이 있는데 없다고 썼다: 「%s」" % s[:80])
    return 걸


def 괴리검사(장부, 편, 가정, 가정경로, 원):
    """1.3.3. 기준 주당가치와 종가의 차이가 문턱을 넘으면 괴리 점검(`주가점검.py 괴리`)을 다시 돌려 오류가 0 인지, 레터가 그 재료를 읽었고 까닭 절이 있는지 본다."""
    import 레터갭 as _갭                                     # noqa: PLC0415
    import 주가점검 as _점                                    # noqa: PLC0415
    if 가정 is None or 원 is None or not _점.켜지나(가정, 원["R"]["기준"]):
        return []
    걸 = ["주가 괴리: %s" % x["글"] for x in _점.괴리(가정, 가정경로, 원["R"]["기준"])["오류"]]
    if "괴리점검" not in ((장부 or {}).get("재료파일") or {}):
        걸.append("주가 괴리: 주가와 평가값이 문턱 넘게 다른데 레터가 점검 재료(_raw/괴리점검.json)를 읽지 않았다. `주가점검.py 괴리 <가정>` 을 돌리고 초안을 다시 낸다")
    elif _갭.괴리머리 not in 편:
        걸.append("주가 괴리: 역산 절에 「%s」 이 없다(절이 서지 않았다)" % _갭.괴리머리.lstrip("# "))
    return 걸


def 본편표검사(편, 장부, 가정, 원):
    """1.3.6 카드 8. 본편에 위험 표 · 반대 논거 표 · 다음 발표 표가 서고(원천이 없으면 「확인 불가」), 여는 문장 뒤의 표 · 목록이 잘리지 않았나.
    쪽 배치에서 부록으로 밀리지 않는지는 같은 함수(`레터본편덧.잘림들`)로 `레터쪽.py` 가 본다."""
    import 레터1부 as _P                                      # noqa: PLC0415
    import 레터본편덧 as _덧                                   # noqa: PLC0415
    if "본편재료" not in ((장부 or {}).get("재료파일") or {}):
        return ["본편 재료: 레터가 재료(_raw/본편재료.json)를 읽지 않았다. `본편재료.py <가정>` 을 돌리고 초안을 다시 낸다"]
    필요 = bool(((가정 or {}).get("Narrative") or {}).get("반대논거"))
    종 = (((원 or {}).get("민") or {}).get("표4") or {}).get("종가")
    if not 필요 and 종 and 종 > 0:
        문 = float(((_P._정합설정().get("반대논거") or {}).get("문턱")) or 0.30)
        필요 = abs(원["R"]["기준"]["요약"]["주당가치"] / 종 - 1) > 문
    import 레터산업 as _산                                    # noqa: PLC0415  1.4.0 카드 8바
    import 레터매출 as _매                                    # noqa: PLC0415  1.4.0 카드 8사
    import 레터회사 as _회                                    # noqa: PLC0415  1.4.0 카드 8마
    return _덧.본편검사(편, 필요) + _회.편집점검(편, 가정) + _산.편집점검(편, 가정, 원) + _매.편집점검(편, 가정, 원)


def _자료날짜거짓(가정경로, 편):
    """할인율 시장 자료를 모두 평가기준일 자료라고 썼는데 근거 글의 날짜가 다르면 막는다(1.4.0)."""
    if not 가정경로 or not re.search(r"할인율에 쓴 시장 자료\([^)]*(?:\([^)]*\)[^)]*)*\)[는은] 평가기준일 자료로 확인했습니다", 편):
        return []
    import 갭해석 as _G                                      # noqa: PLC0415
    import 기준일 as _기                                     # noqa: PLC0415
    with io.open(가정경로, encoding="utf-8") as f:
        가정 = json.load(f)
    날 = _기.할인율자료날짜(가정, int((_G.설정().get("시장변동") or {}).get("자료날짜허용일") or 7))
    다 = ["%s %s" % (x["이름"], x["날짜"] or "날짜 모름") for x in 날 if not x["같음"]]
    return ["시장 변동: 할인율 자료를 모두 평가기준일 자료로 확인했다고 썼는데 근거의 날짜가 다르다(%s). 초안을 다시 낸다" % " · ".join(다)] if 다 else []


def 갭검사(회차, 장부, 편, 가정경로=None):
    """1.1.3 — 갭 해석 재료(`_raw/갭해석.json`)가 레터에 닿았나. 범위 밖이면 결론(3분 레터 · 본편 1절)의 「범위 밖」 신호 · 날짜 둘이면 사이 기간 시장 소절 ·
    지수 경보면 할인율 시장 자료를 확인한 문장(1.1.21 「평가기준일 자료로 확인했습니다」 · 「… 자료인지는 확인하지 못했습니다」 · 옛 꼴 「자료인지 다시 확인합니다」 · 「판인지 다시 본다」) · 지주 관문이면 지주 할인 보조 시나리오 절 · 지주 · 비영업 배제 결론(「… 몫이 아니다」)은 그 셈 뒤에만."""
    import 갭해석 as _G                                      # noqa: PLC0415
    걸 = []
    p = os.path.join(회차 or "", "_raw", "갭해석.json")
    g = None
    try:
        g = json.load(io.open(p, encoding="utf-8")) if os.path.exists(p) else None
    except (OSError, ValueError):
        g = None
    import 용어 as _용                                         # noqa: PLC0415 — 절 머리는 레터 조립과 같은 차례(옛말 · 화면말 「보조 → 추가」)를 거친 글로 찾는다
    지주절있음 = _용.화면글(_용.옛말로("### 지주 할인 보조 시나리오")[0]) in 편
    밖절있음 = ("### 공시 밖 사업이 메워야 할 값" in 편) or ("### 모델 밖 할인" in 편)
    설 = _G.설정()
    for 문 in _G.배제문장(편, 설):
        if any(w in 문 for w in ("지주", "지배구조", "비영업", "지분", "자회사", "종속", "관계기업")) and not 지주절있음:
            걸.append("배제 결론 — 지주 · 비영업 셈(지주 할인 보조 시나리오) 없이 「%s」 를 썼다 — 할인 판과 상장 지분 시가 대조를 먼저 싣는다" % 문[:80])
        elif any(w in 문 for w in ("모델 밖", "공시 밖")) and not 밖절있음:
            걸.append("배제 결론 — 모델 밖 셈 없이 「%s」 를 썼다" % 문[:80])
    if not isinstance(g, dict):
        return 걸
    if 가정경로 and importlib.import_module("레터").재료낡음(g, 가정경로):     # 1.3.1 D7. 가정이 바뀐 뒤 낡은 갭 해석(찍힌 가정 값 해시가 다르다)
        걸.append("갭 해석 — 재료(_raw/갭해석.json)가 지금 가정보다 낡았다(찍힌 가정 값 해시가 다르다). 갭해석.py 를 다시 돌리고 초안을 다시 낸다")
        return 걸
    if "갭해석" not in ((장부 or {}).get("재료파일") or {}):
        걸.append("갭 해석 — 재료(_raw/갭해석.json)가 있는데 레터가 읽지 않았다(레터를 낸 뒤 갭해석.py 를 돌렸다) — 초안을 다시 낸다")
        return 걸
    위 = g.get("위치") or {}
    if 위.get("범위") in ("아래", "위") and 편.count("세 시나리오 범위 밖") < 2:
        걸.append("범위 밖 — 종가가 비관 ~ 낙관 밖인데 결론(3분 레터 · 본편 1절)에 「세 시나리오 범위 밖」 신호가 %d곳뿐이다" % 편.count("세 시나리오 범위 밖"))
    m = g.get("시장변동") or {}
    if m.get("날짜둘") and (m.get("F종가") is not None or m.get("지수로그") is not None):
        if "### 재무 자료 기준일과 평가기준일 사이" not in 편:
            걸.append("시장 변동 — 날짜 둘 회차인데 역산 절에 재무 자료 기준일과 평가기준일 사이 소절이 없다(F 갭 · T 갭 · 지수 변동)")
        elif any("T 시장 자료" in x for x in (m.get("경보") or [])) and not re.search(r"평가기준일 (?:판|자료)인지 다시 (?:본다|봅니다|확인)|평가기준일 자료로 확인했습니다|평가기준일 자료인지는 확인하지 못했습니다|평가기준일보다 [^.]{1,20}(?:앞섭니다|자료입니다)", 편):
            걸.append("시장 변동 — 대표 지수가 문턱을 넘게 움직였는데 시장 자료(내재 ERP · CRP · 국채)를 다시 보라는 문장이 없다")
        걸 += _자료날짜거짓(가정경로, 편)
    if (g.get("지주") or {}).get("발동") and (g.get("지주") or {}).get("할인판") and not 지주절있음:
        걸.append("지주 관문 — 지분성 비영업 몫이 문턱을 넘거나 상장 종속기업이 있는데 「지주 할인 보조 시나리오」 절이 없다")
    return 걸

def _듀엣판들(a, 회차):
    """㉓ 이 볼 듀엣 판(html): `--듀엣` 으로 준 것 · 회차 폴더와 `_raw` 아래의 「*듀엣*.html」."""
    낸 = list(a.듀엣 or [])
    for 틀 in ("*듀엣*.html", os.path.join("_raw", "*듀엣*.html"), os.path.join("_raw", "*", "*듀엣*.html")):
        낸 += sorted(glob.glob(os.path.join(회차, 틀)))
    본 = []
    for p in 낸:
        if os.path.isfile(p) and os.path.abspath(p) not in 본:
            본.append(os.path.abspath(p))
    return 본


def 값점검(a, 가정, 장부, 편, 회차):
    """㉓, 내는 것: (막을 것 글 목록, 지난 말). 값 하한은 장부의 세 시나리오 값(⑦ 이 엔진과 맞댄다), 같은 이름 값은 장부 키(없으면 엔진 기준 결과)."""
    import 가치점검 as V                                       # noqa: PLC0415
    메 = (가정 or {}).get("메타") or {}
    걸 = []
    요 = {시: {k: ((장부 or {}).get(k) or {}).get(시) for k in ("영업가치", "주주가치", "주당가치")} for 시 in V.시나리오들}
    하 = V.하한(요, 메)
    R들, 못 = V.엔진결과(가정)                                      # 장부만 믿지 않는다: --동결생략 이면 ⑥ 이 장부 값을 엔진과 맞대지 않는다
    if 못:
        걸.append("값 하한: 모델 계산을 다시 하지 못했습니다. 가정 파일이 이 키트 판과 맞는지 보십시오")
        print("  [기록] ㉓ 다시 셈 실패 까닭: %s" % 못, file=sys.stderr)
    else:
        본글 = {x["글"] for x in 하}
        하 += [x for x in V.하한({시: R들[시].get("요약") for 시 in V.시나리오들}, 메) if x["글"] not in 본글]
    걸 += ["값 하한: " + x["글"] for x in 하]
    R = (R들 or {}).get("기준")
    if R is None and not any(("%s" % x.get("키")) in (V.설정().get("장부키"), "식:" + json.dumps(["음", V.설정().get("장부키")], ensure_ascii=False))
               for x in (장부 or {}).get("숫자") or []):
        try:
            R = importlib.import_module("dcf엔진").계산(가정, "기준")
        except Exception as e:                                # noqa: BLE001
            걸.append("같은 이름 다른 값: 모델 계산 값을 구하지 못해 확인하지 못했습니다. 가정 파일이 이 키트 판과 맞는지 보십시오")
            print("  [기록] ㉓ 순현금 기준 셈 실패 까닭: %s" % ("%s" % e)[:300], file=sys.stderr)
    기준, 통화, 키 = V.엔진기준(R, 메, None, 장부)
    글들, 곳 = V.레터글들(편), ["레터"]
    엑 = getattr(a, "_마감본", None)
    if 엑 and os.path.isfile(엑):
        try:
            글들 += V.엑셀글들(엑)
            곳.append("엑셀 " + os.path.basename(엑))
        except Exception as e:                                # noqa: BLE001
            걸.append("같은 이름 다른 값: 엑셀 %s 을 읽지 못했습니다. 파일이 열리는지 보십시오" % os.path.basename(엑))
            print("  [기록] ㉓ 엑셀 읽기 실패 까닭: %s" % ("%s" % e)[:300], file=sys.stderr)
    for p in _듀엣판들(a, 회차):
        글들 += V.html글들(p)
        곳.append("듀엣 " + os.path.basename(p))
    이, 수 = V.이름값(글들, 기준, 통화, 메, None, V.비교회사(가정, 회차))
    걸 += ["같은 이름 다른 값: " + x["글"] for x in 이]
    return 걸, "세 시나리오 값 0 보다 큼 · 이름 금액 %d곳 = 장부 키 %s(%s)" % (수, 키 or "없음", " · ".join(곳))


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
    ap.add_argument("--듀엣", nargs="*", default=[], help="㉓ 이 같은 이름 값을 볼 듀엣 판(.html). 주지 않아도 회차 폴더 · _raw 의 「*듀엣*.html」 을 본다")
    a = ap.parse_args()
    if a.배포지문:
        importlib.import_module("판단모형").명시받기(a.배포지문)
    sys.stdout.reconfigure(encoding="utf-8")
    본 = importlib.import_module("레터")
    레터1부 = importlib.import_module("레터1부")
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

    판("③ 구조 검수(중단) 0", ["%d행 %s(%s)" % (n, m, g) for g, n, m, _c in 본.구조검수(편) if g == "중단"])

    # ⑤ · ⑥ 동결 · 마감. 게이트는 자체검사 · 대조를 다시 돌리지 않는다. 사슬 단계의 기록을 입력 가정 해시 = 지금 가정으로 받는다
    if a.동결생략:
        지난.append("⑤ · ⑥ 동결 · 마감 — 보지 않음(--동결생략, 픽스처 전용)")
    elif 가정 is not None:
        동 = []
        import 실행기록 as _기                                    # noqa: PLC0415
        점, 점곳, 점받기걸림 = _기.점검받기(os.path.dirname(os.path.abspath(가정경로)), 가정, a.점검)
        마, 마곳, 마받기걸림 = _기.마감받기(os.path.dirname(os.path.abspath(가정경로)), 가정, a.마감)
        a._마감본 = _기.마감본곳(마, 마곳) if isinstance(마, dict) else None   # ㉓ 이 같은 마감본의 글 칸을 본다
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
        if 오 is not None and 모드5 == "투자자" and 경:             # 투자자 모드: 경보도 카드 · 네 질문으로 가른다. 멈춤 · 확인 실패 · 사람 값만 막는다
            import 넘긴몫 as _넘5                                  # noqa: PLC0415
            갈 = _넘5.경보가르기(자체검사경보줄, 회차)               # 카드 없는 줄은 막지 않고 「평가의 한계」 에 실렸는지 아래(정하지 못한 것)에서 본다
            투자자경보 = {"막음": [(g, t) for g, t in 갈 if _넘5.막는가(t["갈래"])],
                       "정하지못함": [(g, t) for g, t in 갈 if t["갈래"] == "정하지 못함"],
                       "한계": [(g, t) for g, t in 갈 if _넘5.한계인가(t["갈래"])],
                       "모형": [(g, t) for g, t in 갈 if t["갈래"] == "모형"],
                       "질문": [(g, t) for g, t in 갈 if t["갈래"] in _판모5.질문번호]}
            경 = len(투자자경보["막음"])
            지난.append("⑤ 투자자 모드 경보 가르기: 모형 닫힘 %d · ADDER 가 정하지 못함 %d · 카드 없음(평가의 한계) %d · 네 질문으로 %d · 막음 %d"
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
            if 모드5 == "투자자":                                   # ⑤ 사람 판단 셈: 네 질문과 카드 없음 · 멈춤(확인 실패 · 사람 값 포함)만
                질미 = [x for x in 미결줄 if x.get("투자자질문")]
                막 = {}
                for x in 미결줄:
                    g = (x.get("투자자") or {}).get("갈래")
                    if (x.get("투자자") or {}).get("막음"):
                        막[g] = 막.get(g, 0) + 1
                지난.append("⑤ 투자자 모드 사람 판단: 네 질문 미결 %d · 카드 없음 %d · 멈춤 %d · 확인 실패 %d · 사람 값 %d"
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
        판("⑤ 동결 조건", 동, "자체검사 오류 0 · 경보 0 · critical 0 · 넘긴 몫 미결 0")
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
        판("⑥ 모델 점검 · 같은 판", 마감걸림, "%s · 입력 가정 해시 = 지금 가정 · 판정 통과" % (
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
        판("⑦ 숫자 = 엔진", 맞 + ["장부에 없는 숫자 " + x for x in 밖], "장부 %d개 다시 계산 · 값 꼴 숫자 전부 장부에" % 수)
        판("⑦-4 주가 대비 방향", ["방향이 값과 거꾸로 " + x for x in 방향어긋남(편, 장부)], "「이 주가보다 높음 · 낮음」 이 장부 값 · 종가와 같은 방향")
        # ㉓ 값 하한 · 같은 이름 다른 값(`가치점검.py`). 자체검사 92 · 93 이 엔진 결과 · 가정 글에서 먼저 막고,
        # 게이트는 ⑦ 이 엔진과 맞댄 장부의 세 시나리오 값과, 독자가 받는 레터 · 엑셀 마감본 글 칸 · 듀엣 판의 글을 같은 함수로 다시 본다
        판("㉓ 값 하한 · 같은 이름 다른 값", *값점검(a, 가정, 장부, 편, 회차))
    else:
        걸림.append("⑦ — 장부 또는 가정이 없어 확인 못 함")
    권9 = 본.권유검수(편, 장부)                                  # 과정 서술(겨냥 · 「값을 보기 전에 정했다」류)은 문장 꼴이라 알림만(교열 몫). 권유만 막는다
    판("⑨ 권유 0", ["%d행 %s" % (n, m) for n, m, _c in 권9 if not m.startswith("과정서술:")])
    알림9 = ["⑨ 알림 %d행 %s" % (n, m) for n, m, _c in 권9 if m.startswith("과정서술:")]
    판("⑩ 로컬 경로 · 사용자 이름 0", ["%d행 %s" % (n, m) for n, m, _c in 본.경로검수(편)])
    견본 = bool((장부 or {}).get("견본"))
    try:
        _오, _경, 구조12, _축 = importlib.import_module("엔진.스키마").검증전부(가정) if 가정 is not None else (["가정 없음"], [], None, None)
    except Exception:                                        # noqa: BLE001
        구조12 = None
    이름걸림 = ["%s%s" % (("%d행 " % n) if n else "", m) for n, m, _c in 본.이름검수(편, 구조12)] if hasattr(본, "이름검수") else []
    if 가정 is not None and 구조12 is None:
        이름걸림.append("가정의 구조를 못 읽어 매출 구분 · 라인 이름을 맞대지 못했다")
    판("⑫ 이름 — 번호식 이름 0 · 매출 구분 · 라인 이름 = 가정 파일 · 종가는 날짜와 함께", 이름걸림)
    # ⑬ 값 · 결론 점검(`레터문장.값점검`). 문장 꼴(번역투 · 길이 · 조사 · 구조 지표)은 막지 않는다(교열 몫)
    경보13 = []
    try:
        걸린13 = importlib.import_module("레터문장").값점검(편, 원 if (원 is not None and 장부 is not None) else None, 장부)
        오류13 = ["%s %s%s" % (n, 항, (" 「%s」" % 조[:40]) if 조 else "") for 등, n, 항, 조 in 걸린13 if 등 == "오류"]
        경보13 = ["%s %s" % (n, 항) for 등, n, 항, _조 in 걸린13 if 등 != "오류"]
    except Exception as e:                                   # noqa: BLE001
        오류13 = ["값 · 결론 점검을 돌리지 못했다(%s: %s)" % (type(e).__name__, str(e)[:160])]
    if 장부 is not None and 원 is None and 가정 is not None:
        오류13.append("Narrative 숫자 — 엔진을 다시 돌리지 못해 장부와 맞대지 못했다")
    try:                                                     # 그림이 읽히는가(글자 12px · 라벨 겹침 · 대비 · 가려진 점). 값이 아니라 알림만
        경보13 += ["그림 읽힘 %s" % x for x in importlib.import_module("레터그림검사").문서검사(편, 마크=True)]
    except Exception as e:                                   # noqa: BLE001
        경보13.append("그림 읽힘 검사를 돌리지 못했다(%s)" % type(e).__name__)
    그림편집 = []                                             # 그림 규칙(변수 절의 그림 · 출처 줄 · 단위 · 상황 규칙) 편집 등급 — 기록만(막지 않는다)
    try:                                                     # 재료(_raw 의 기저율 · 지난평가 …)가 없는 판은 빈 재료로 — 글로 서는 규칙은 그대로 선다
        그림편집 = importlib.import_module("레터그림검사").절검사(편, 가정, 재료 or None)
        # 금지 그림(`그림규칙.json` 「금지」 — 이 평가의 가정만을 출처로 한 사이클 위치 그림 「자기출처위치」)은 막는다
        오류13 += ["그림 금지 %s — %s" % (x["절"], x["내용"][:120]) for x in 그림편집 if x.get("항목") == "금지 그림"]
        경보13 += ["그림 편집 %s · %s — %s" % (x["절"], x["항목"], x["내용"][:80]) for x in 그림편집 if x.get("항목") != "금지 그림"]
    except Exception as e:                                   # noqa: BLE001
        경보13.append("그림 편집 검사를 돌리지 못했다(%s)" % type(e).__name__)
    경보13 += 알림9
    판("⑬ 값 · 결론 · 금지 그림 — 오류 0", 오류13, "경보 %d건%s" % (len(경보13), (" · 그림 편집 등급 %d건" % len(그림편집)) if 그림편집 else ""))
    # ⑭ 원고 요건(「원고 누락은 멈춘다」) — 장부에 적힌 이 회사의 요건으로 가정 파일의 독자층을 다시 대조한다
    요 = ((장부 or {}).get("원고요건") or {})
    걸14 = []
    공백말14 = ""                                            # 조사 공백(레터는 내되 공백을 드러낸다)이 있으면 통과 글에 붙인다
    if 장부 is not None and not a.동결생략:
        if not isinstance(요.get("요건"), list) or not 요["요건"]:
            걸14.append("장부에 원고 요건이 없다 — 이 판의 레터.py 로 초안을 다시 낸다")
        else:
            if 요.get("생략"):
                걸14.append("초안을 --원고생략 으로 냈다(픽스처 시험 전용)")
            원고모듈 = importlib.import_module("레터원고")
            if hasattr(원고모듈, "판대조"):                      # _게이트요청 ① — 옛 판(넓힌 요건 앞) 장부를 가려낸다
                걸14 += 원고모듈.판대조(요["요건"])
            if hasattr(원고모듈, "재료바뀜"):                    # 게이트 요청 ② — 레터 뒤에 전파 재료(동인 그래프 · 시나리오전파)가 생겼거나 사라졌나
                걸14 += 원고모듈.재료바뀜(요, 가정경로 or 회차)
            누 = importlib.import_module("레터원고").대조(가정, 요["요건"], 본.원고검사) if 가정 is not None else (요.get("누락") or [])
            걸14 += ["%s — %s" % (x["자리"], x["까닭"]) for x in 누]
            if hasattr(원고모듈, "조사공백들") and 가정 is not None:   # 조사 공백(경쟁사 줄 0 따위). 레터는 내되 공백 한 줄이 있어야 한다
                공백들, 걸공백 = 조사공백검사(가정, 편)
                공백말14 = (" · 조사 공백 %d(%s)" % (len(공백들), " · ".join(g["자리"] for g in 공백들))) if 공백들 else ""
                for g in 공백들:                                  # 경보는 맨 앞에(화면 자르기에 묻히지 않게)
                    경보13.insert(0, "⑭ 조사 공백 %s: %s이 없다(레터가 표 자리에 공백으로 싣는다)" % (g["자리"], g["없음"]))
                걸14 += 걸공백
            if hasattr(원고모듈, "블록경보"):                    # 레터 v27 6단계 — 새 경보 둘(대조 판정 정합 · 같은 값 되풀이 — 막지 않는다)
                경보13 += ["⑭ %s" % x for x in 원고모듈.블록경보(요["요건"], (장부 or {}).get("원고자리"))]
        # DCF 적합성 경보면 결론 절 · 3분 레터의 고지 문단이 레터에 있어야 한다(`DCF적합성.py` · `레터3분.적합성머리`)
        적곳 = os.path.join(회차, "_raw", "DCF적합성.json")
        try:
            적합 = json.load(io.open(적곳, encoding="utf-8")) if os.path.exists(적곳) else None
        except (OSError, ValueError):
            적합 = None
        if isinstance(적합, dict) and 적합.get("판정") == "경보":
            if "DCF적합성" not in ((장부 or {}).get("재료파일") or {}):
                걸14.append("DCF 적합성 — 경보인데 레터가 그 재료를 읽지 않았다(레터를 낸 뒤 DCF적합성.py 를 돌렸다) — 초안을 다시 낸다")
            else:
                머리 = importlib.import_module("레터3분").적합성머리
                if 편.count(머리) < 2:
                    걸14.append("DCF 적합성 — 고지 문단이 레터에 %d곳뿐이다(결론 절 · 3분 레터 두 곳에 있어야 한다)" % 편.count(머리))
        # 공시 밖 가치(`모델밖가치.py`)가 발동했고 차이가 있으면 역산 절의 그 소절이 레터에 있어야 한다(조용히 빠지지 않게)
        밖곳 = os.path.join(회차, "_raw", "모델밖가치.json")
        try:
            밖 = json.load(io.open(밖곳, encoding="utf-8")) if os.path.exists(밖곳) else None
        except (OSError, ValueError):
            밖 = None
        if isinstance(밖, dict) and 밖.get("발동") and (밖.get("차이주당") or 0) > 0:
            if "모델밖가치" not in ((장부 or {}).get("재료파일") or {}):
                걸14.append("공시 밖 가치 — 발동했는데 레터가 그 재료를 읽지 않았다(레터를 낸 뒤 모델밖가치.py 를 돌렸다) — 초안을 다시 낸다")
            elif "### 공시 밖 사업이 메워야 할 값" not in 편:
                걸14.append("공시 밖 가치 — 발동했는데 역산 절에 「공시 밖 사업이 메워야 할 값」 이 없다(절이 서지 않았다)")
        if isinstance(밖, dict) and 밖.get("발동") and 밖.get("방향") == "아래":       # 1.1.3(A2) — 종가 < 비관: 모델 밖 할인 절
            if "모델밖가치" not in ((장부 or {}).get("재료파일") or {}):
                걸14.append("모델 밖 할인 — 종가가 비관보다 낮아 발동했는데 레터가 그 재료를 읽지 않았다 — 초안을 다시 낸다")
            elif "### 모델 밖 할인" not in 편:
                걸14.append("모델 밖 할인 — 종가가 비관보다 낮은데 역산 절에 「모델 밖 할인」 이 없다(절이 서지 않았다)")
        걸14 += 갭검사(회차, 장부, 편, 가정경로)
        걸14 += 전망검사(회차, 편, 가정)
        걸14 += 괴리검사(장부, 편, 가정, 가정경로, 원)
        걸14 += 본편표검사(편, 장부, 가정, 원)
        판("⑭ 원고 요건 — 누락 0", 걸14, "요건 %d자리%s" % (len(요.get("요건") or []), 공백말14))
        if "변수카드" not in ((장부 or {}).get("재료파일") or {}):         # 항목 절 근거 표의 재료(오류가 아니라 경보 · 패널 밖 업종도 레터는 낸다)
            경보13.append("⑭ 항목 절의 근거 표가 서지 않았다 — 변수카드 재료 없음(`신호돌리기.py 가정.json --거친바퀴` 또는 `변수카드.py`)")
    elif a.동결생략:
        지난.append("⑭ 원고 요건 — 보지 않음(--동결생략 · 픽스처 시험 전용)")

    # ⑮ 지렛대(⑯ 결론 다섯 줄은 ⑬ 의 `레터문장.결론점검`)
    if 장부 is not None and 가정 is not None and 원 is not None:
        try:
            걸15, 말15 = 지렛대검사(본, 가정, 장부, 원, 편, 재료)
        except Exception as e:                               # noqa: BLE001
            걸15, 말15 = ["지렛대를 검사하지 못했다(%s: %s)" % (type(e).__name__, str(e)[:120])], ""
        try:                                                 # 1.3.3. 맞춤값 이름 · 듀엣과 같은 핵심 가정 · 위험과 비용의 순서
            순, 순말 = 순서검사(본, 가정, 원)
            걸15 = 걸15 + 맞춤이름검사(가정, 구조12, 편) + 듀엣지렛대검사(가정, 가정경로, _듀엣판들(a, 회차)) + 순
            말15 = "%s · %s" % (말15, 순말)
        except Exception as e:                               # noqa: BLE001
            걸15 = 걸15 + ["시나리오 순서 · 맞춤값 이름을 검사하지 못했다(%s: %s)" % (type(e).__name__, str(e)[:120])]
        판("⑮ 지렛대 — 다섯 자리가 같은 가정", 걸15, 말15)
    elif 장부 is not None:
        걸림.append("⑮ — 엔진을 다시 돌리지 못해 지렛대를 확인 못 함")
    # ⑱ 이름 · 정의 일관(L6): 같은 이름 다른 값 · 빈 칸 · 펴지지 않은 자리표시 · 상호참조. 막는 것만 남겼다(경보는 L4 에서 지웠다)
    일 = 일관검사(편, 장부, 가정, 경로=os.path.dirname(os.path.abspath(가정경로)) if 가정경로 else None)
    판("⑱ 이름 · 정의 일관(L6)", ["%s %s — %s" % (x["자리"], x["항목"], x["내용"]) for x in 일["⑱"] if x["등급"] == "막음"])

    def 경보찍기():
        """⑬ 경보 — 문장 경보는 앞 40건, 그림 편집 등급은 따로 20건까지(문장 경보가 많아도 잘리지 않게 · 전부는 게이트 기록 「그림편집」)."""
        for x in [g for g in 경보13 if not g.startswith("그림 편집")][:40]:
            print("  ⑬ 경보 %s" % x)
        for x in [g for g in 경보13 if g.startswith("그림 편집")][:20]:
            print("  ⑬ 경보 %s" % x)
    격p = os.path.join(회차, "_raw", "민감도격자.json")
    합본볼 = os.path.isfile(격p) and 장부 is not None

    def 합본짓기(최종md, md경로, html글0):
        """⑦-2 합본 — 데이터 객체를 짓고 합본을 검사한다. (걸림, 합친 HTML, 모듈 자리)를 낸다."""
        IX = importlib.import_module("레터인터랙티브")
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
    해시 = hashlib.sha256(최종.encode("utf-8")).hexdigest()
    기록 = {"판정": "통과", "출력": os.path.basename(출력), "html": os.path.basename(html), "sha256": 해시,
          "가정해시": (장부 or {}).get("가정해시"), "견본": 견본, "동결생략": bool(a.동결생략), "항목": 지난, "⑬경보": 경보13,
          "그림편집": 그림편집,                                # 그림 편집 등급(막지 않는다)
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
