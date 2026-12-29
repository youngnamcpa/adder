# -*- coding: utf-8 -*-
"""본선넘김: 갈래가 본선에 넘기는 값과 판단 자리를 꼴 있는 칸(`본선넘김[]`)으로 받아, 값은 가정 JSON 에 붓고 판단은 장부에 남긴다.

갈래 산출 파일마다 최상위 `본선넘김[]` 을 둔다. 한 줄이 한 건이다. 값을 짓지 않는다. 갈래가 적은 값을 자리에 옮길 뿐이다.

    python 스크립트/본선넘김.py 넣기 --파일 _raw/동인원천.json --항목 '<JSON 객체>'     # 갈래가 한 건씩 더한다(꼴을 재고 넣는다)
    python 스크립트/본선넘김.py 넣기 --파일 _raw/동인원천.json --항목파일 항목.json     # 긴 한글은 파일로(객체 하나 또는 목록)
    python 스크립트/본선넘김.py 붓기 --가정 가정.json --확인                           # 쓰지 않고 무엇을 할지만
    python 스크립트/본선넘김.py 붓기 --가정 가정.json [--덮기]                         # 값을 붓고 장부 _raw/본선넘김.json 을 쓴다
    python 스크립트/본선넘김.py 닫기 --가정 가정.json --번호 A2-3 --고름 "…" --근거 "…" [--누가 사람]
    python 스크립트/본선넘김.py 닫기 --가정 가정.json --번호 A3-2 --기각 --근거 "…"     # 값을 붓지 않기로 한다
    python 스크립트/본선넘김.py 보기 --가정 가정.json
    python 스크립트/본선넘김.py 보기 --raw _raw [--전부]                            # 가정을 짓기 전(갈래 산출만). 닫힌 판단은 접는다

한 건의 꼴
  번호      「<갈래>-<차례>」(A2-1 · B1-4). 갈래는 A2 · A3 · B1 · B2 · C1 · C2 · D · E · F. 넣기가 비어 있으면 매긴다
  종류      「값」(공시 · 원문에서 확인한 사실을 그 자리에 옮긴다) 또는 「판단」(본선 · 사람이 고른다)
  자리      가정 JSON 경로를 점으로 잇는다. 값은 필수이고 첫 마디가 관측 · 원천 · 원천근거 · 소비처 가운데 하나다.
            판단은 닿는 자리(모르면 null). 예: 관측.매출스트림.공시갈래수 · 원천.541 · 관측.사업지표.가입자수
  값        값 종류만. 수 · 글 · 객체. 원천.<번호> 는 {기간 ID: 수}
  단위      값이 수일 때 원문 단위(원 · 백만원 · 달러 · 명 · 주 · %). 원천.<번호> 는 필수. 판단 · 글이면 null
  근거      {출처, 기준일, 접수번호(있으면), 원문(인용 한 줄)}. 출처는 필수
  질문      판단 종류만. 무엇을 골라야 하나(한 문장)
  선택지    판단 종류만. 글 둘 이상
  기본      판단 종류만. 안 고르면 쓰는 선택지(규칙이 정한 것이 없으면 null)

붓기 규칙
  · 빈 자리(없음 · null · 빈 글 · 키트 가정 템플릿의 자리표시 글)만 채운다. 객체는 칸마다 견준다. 값이 다르면 덮지 않고 「차이」(종료 1).
    `--덮기` 를 줄 때만 덮는다
  · 원천.<번호> 의 기간 ID 는 가정의 기간 축에 있어야 한다. 단위가 금액이면(원 · 달러 계열) 메타.금액단위로 바꾼다.
    통화가 다르면 붓지 않는다(환율로 옮기지 않는다). 원천근거.<번호> 가 비어 있으면 근거로 채운다
  · 13번 원천 · 원천근거 · 소비처 가운데 500 밑 줄(재무제표 본표)은 어느 갈래도 여기서 붓지 않는다. A2 보정본을 `원천붓기.py` 가 옮긴다.
    A2 는 13번 자리를 아예 쓰지 않는다. 원천근거가 확인불가 · 묶임(다른 줄에 묶여 공시)이면 그 줄은 「자리충돌」로 붓지 않는다
  · 관측.* 은 옮기기만 한다. 단위가 금액이고 메타.금액단위와 다르면 붓지 않는다(「단위다름」)
  · 판단은 가정에 쓰지 않는다. 장부에 「대기」로 남고 `닫기` 로 닫는다. 같은 건(번호 · 지문)이면 다시 돌려도 닫힘이 남는다.
    다만 자리가 엔진 구조 선언 칸(`구조.<경로>` · 엔진이 받는 값 목록이 있는 칸)이고 고른 것이 그 값 하나면, 고름이 곧 그 칸의 값이다.
    `닫기` 가 그 칸에 쓰고 `붓기` 도 값처럼 붓는다(빈 칸만 · 다르면 차이). 예: 구조.할인.베타현금보정 · 보정됨
    βU 현금보정 표식 칸은 엔진과 같은 판정(`엔진.구조.현금보정판정` · 표식의 뜻은 βU 의 출처가 정한다)을 거친다(`_표식거름`).
    판단모형 규칙이 쓴 βU 면 그 뜻과 견주기만 하고 쓰지 않는다. 뜻이 비었으면 지금 βU 의 근거 10 이 같은 기계 표식을 달았을 때만 쓴다
    (C2 산출 βU 를 그 근거 글과 함께 옮긴 판). 그 밖(기본값 · 사람 βU)은 이 판단이 지금 βU 를 말하지 않으므로 쓰지 않고 닫힘으로 둔다
  · 닫힘마다 닫은 쪽과 근거 종류를 `닫힘판정.py` 로 가른다. 사람 닫힘은 `--누가 사람 --사람답파일 _raw/사람답/<파일>` 의 사람근거(파일 · 해시)로만 서고
    읽을 때마다 다시 잰다(확인 실패면 보고됨). 근거가 판단 대기 · 보고 말이면 「보고됨」이고 대기처럼 센다

회사 전망(1.3.3 · `전망모으기` 아래): 조사 산출의 회사 투자 소식 · 발언 · 로드맵 · 공시 투자계획 · 세액공제 · 수주잔고를 줄로 모아 장부 `전망[]` 에 싣고,
  설계도 `계획조정[]`(가정 `관측.계획조정[]`)의 처분과 맞춘다. 처분 없는 줄이 있으면 컴파일 · 회차실행이 멈춘다. 꼴은 가정_스키마 「회사 전망 장부」

읽는 파일(자리 고정): 아래 `갈래파일`. 장부: `_raw/본선넘김.json`. 자체검사 70 이 같은 셈(`점검`)으로 붓지 않은 값 · 닫지 않은 판단을 잰다.
종료 코드: 0 통과 · 1 차이, 꼴 오류, 단위다름, 대기 판단, --확인에서 바뀔 것 있음 · 2 입력 오류
"""
from __future__ import annotations

import argparse
import copy
import datetime
import hashlib
import io
import json
import os
import re
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:                                    # noqa: BLE001
    pass
여기 = os.path.dirname(os.path.abspath(__file__))
if 여기 not in sys.path:
    sys.path.insert(0, 여기)
from 종료코드 import 통과, 발견, 입력오류                # noqa: E402
import 닫힘판정 as _닫힘판정                          # noqa: E402

형식 = "본선넘김 1"
장부이름 = "본선넘김.json"
칸이름 = "본선넘김"
갈래들 = ("A2", "A3", "B1", "B2", "C1", "C2", "D", "E", "F")
# _raw 아래 상대 경로: (기본 갈래, 받는 갈래들)
갈래파일 = {
    "원천_조립.json": ("A2", ("A2",)),
    "동인원천.json": ("A3", ("A3",)),
    "매출스트림_웹조사.json": ("B1", ("B1",)),            # 병합은 본선넘김을 옮기지 않는다(B1 줄만)
    "매출스트림_심화.json": ("B2", ("B2",)),
    "외부제약.json": ("D", ("D",)),
    "경쟁사제약.json": ("D", ("D",)),
    "peers/핵심표본.json": ("C1", ("C1", "C2")),
    "peers/C2_상태.json": ("C2", ("C2",)),                # C2 는 C1 산출(핵심표본)을 쓰지 못한다(훅 소유 표). 판단 문항은 제 상태 파일에 둔다
    "동인진단.json": ("E", ("E",)),
    "투자능력.json": ("F", ("F",)),
}
값뿌리 = ("관측", "원천", "원천근거", "소비처")
A2몫 = ("원천", "원천근거", "소비처")
A2줄상한 = 500                                         # 13번 원천 행 가운데 이 번호 밑(재무제표 본표 줄)은 A2 보정본 · 원천붓기 몫이다
묶임낱말 = ("확인불가", "확인 불가", "묶여", "묶임", "묶음", "합산")   # 원천근거가 이 글이면 그 칸은 다른 줄에 이미 들어 있다


class 멈춤(Exception):
    pass


def _읽기(p):
    try:
        with io.open(p, encoding="utf-8-sig") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def _쓰기(p, d):
    os.makedirs(os.path.dirname(os.path.abspath(p)), exist_ok=True)
    t = p + ".쓰는중"
    with io.open(t, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    os.replace(t, p)


def _수(x):
    return float(x) if isinstance(x, (int, float)) and not isinstance(x, bool) else None


def _같음(a, b):
    x, y = _수(a), _수(b)
    if x is not None and y is not None:
        return abs(x - y) <= max(1e-9 * max(abs(x), abs(y)), 1e-12)
    return json.dumps(a, ensure_ascii=False, sort_keys=True) == json.dumps(b, ensure_ascii=False, sort_keys=True)


def 지문(항목):
    """닫힘을 잇는 지문. 번호와 뜻 칸(종류 · 자리 · 값 · 단위 · 질문 · 선택지)으로 잰다. 근거 글만 고치면 그대로다."""
    뜻 = {k: 항목.get(k) for k in ("번호", "종류", "자리", "값", "단위", "질문", "선택지")}
    return hashlib.sha256(json.dumps(뜻, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()[:16]


# ── 꼴 ────────────────────────────────────────────────────────────────

def 꼴검사(항목, 받는갈래=갈래들):
    """꼴 한 건을 잰다. 낸다: 틀린 곳[] (비면 통과)."""
    틀 = []
    if not isinstance(항목, dict):
        return ["객체가 아니다"]
    번 = 항목.get("번호")
    m = re.match(r"^([A-Z][0-9]?)-(\d+)$", "%s" % (번 or ""))
    if not m or m.group(1) not in 갈래들:
        틀.append("번호 「%s」 가 「<갈래>-<차례>」 꼴이 아니다(갈래: %s)" % (번, " · ".join(갈래들)))
    elif m.group(1) not in 받는갈래:
        틀.append("번호 %s 의 갈래가 이 파일의 갈래(%s)가 아니다" % (번, " · ".join(받는갈래)))
    종 = 항목.get("종류")
    근 = 항목.get("근거")
    if not (isinstance(근, dict) and ("%s" % (근.get("출처") or "")).strip()):
        틀.append("근거.출처가 없다")
    자 = 항목.get("자리")
    if 종 == "값":
        if not (isinstance(자, str) and 자.strip()):
            틀.append("값인데 자리가 없다")
        else:
            뿌 = 자.split(".")[0]
            if 뿌 not in 값뿌리:
                틀.append("값의 자리는 %s 아래만 된다(「%s」). 다른 자리는 판단으로 넘긴다" % (" · ".join(값뿌리), 자))
            if any(not x.strip() for x in 자.split(".")):
                틀.append("자리에 빈 마디가 있다(「%s」)" % 자)
            if m and m.group(1) == "A2" and 뿌 in A2몫:
                틀.append("A2 의 13번 원천 · 원천근거 · 소비처는 보정본(_raw/원천_조립.json)에 두고 원천붓기.py 가 옮긴다")
            if 뿌 in A2몫 and len(자.split(".")) > 1:
                n = 자.split(".")[1]
                if not n.isdigit():
                    틀.append("%s 자리의 번호가 수가 아니다(「%s」)" % (뿌, 자))
                elif int(n) < A2줄상한:
                    틀.append("13번 %s 줄은 A2 몫이다(%d 밑). A2 보정본에 두고 원천붓기.py 가 옮긴다. 다른 갈래는 판단으로 넘긴다" % (n, A2줄상한))
            if 뿌 == "원천":
                if len(자.split(".")) != 2:
                    틀.append("원천 자리는 「원천.<번호>」 꼴이다")
                if not (isinstance(항목.get("값"), dict) and 항목["값"] and all(_수(v) is not None for v in 항목["값"].values())):
                    틀.append("원천 값은 {기간 ID: 수} 꼴이다")
                if not ("%s" % (항목.get("단위") or "")).strip():
                    틀.append("원천 값에 단위가 없다(원 · 백만원 · 달러 · 명 · 주 · %)")
        if 항목.get("값") is None:
            틀.append("값 종류인데 값이 null 이다(못 찾았으면 넘기지 않고 확인불가에 적는다)")
    elif 종 == "판단":
        if not ("%s" % (항목.get("질문") or "")).strip():
            틀.append("판단인데 질문이 없다")
        선 = 항목.get("선택지")
        if not (isinstance(선, list) and len([x for x in 선 if ("%s" % x).strip()]) >= 2):
            틀.append("판단의 선택지는 글 둘 이상이다")
        elif 항목.get("기본") is not None and 항목.get("기본") not in 선:
            틀.append("기본 「%s」 가 선택지에 없다" % 항목.get("기본"))
        if 자 is not None and not isinstance(자, str):
            틀.append("판단의 자리는 글 또는 null 이다")
    else:
        틀.append("종류는 「값」 또는 「판단」 이다(「%s」)" % 종)
    return 틀


def 모으기(raw):
    """갈래 파일의 본선넘김[] 을 모은다. 낸다: (항목[], 꼴오류[]). 항목마다 `파일` 을 단다. 같은 번호가 두 파일에 같은 뜻으로 있으면 한 건이다."""
    모, 틀린 = {}, []
    for 상, (_기본, 받는) in 갈래파일.items():
        p = os.path.join(raw, *상.split("/"))
        d = _읽기(p) if os.path.exists(p) else None
        if not isinstance(d, dict) or 칸이름 not in d:
            continue
        줄들 = d.get(칸이름)
        if not isinstance(줄들, list):
            틀린.append({"파일": 상, "번호": None, "틀림": ["본선넘김 이 목록이 아니다"]})
            continue
        for x in 줄들:
            틀 = 꼴검사(x, 받는)
            if 틀:
                틀린.append({"파일": 상, "번호": x.get("번호") if isinstance(x, dict) else None, "틀림": 틀})
                continue
            y = dict(x, 파일=상, 지문=지문(x))
            옛 = 모.get(x["번호"])
            if 옛 and 옛["지문"] != y["지문"]:
                틀린.append({"파일": 상, "번호": x["번호"], "틀림": ["번호가 %s 에도 있는데 뜻이 다르다" % 옛["파일"]]})
                continue
            모.setdefault(x["번호"], y)
    차례 = lambda 번: (갈래들.index(번.split("-")[0]), int(번.split("-")[1]))   # noqa: E731
    return [모[k] for k in sorted(모, key=차례)], 틀린


# ── 가정 자리 ─────────────────────────────────────────────────────────

def _틀값():
    try:
        import 원천붓기 as _w                           # noqa: PLC0415
        return _w.틀값()
    except Exception:                                    # noqa: BLE001
        return {"원천근거": {}, "소비처": {}}


def _빈(v, 뿌=None, 번호=None, 틀=None):
    if v is None or (isinstance(v, str) and not v.strip()):
        return True
    if isinstance(v, list) and all(x is None or (isinstance(x, str) and not x.strip()) for x in v):
        return True
    if 틀 and 뿌 in ("원천근거", "소비처") and 번호 is not None:
        return v in 틀.get(뿌, {}).get(번호, [])
    return False


def _자리값(가정, 자리):
    """낸다: (있나, 값, 충돌 글). 중간 마디가 객체가 아니면 충돌."""
    cur = 가정
    마디 = 자리.split(".")
    for i, k in enumerate(마디):
        if not isinstance(cur, dict):
            return False, None, "「%s」 가 객체가 아니다" % ".".join(마디[:i])
        if k not in cur:
            return False, None, None
        cur = cur[k]
    return True, cur, None


def _자리쓰기(가정, 자리, 값):
    cur = 가정
    마디 = 자리.split(".")
    for k in 마디[:-1]:
        if k not in cur or cur[k] is None:
            cur[k] = {}
        cur = cur[k]
    cur[마디[-1]] = 값


def _배율(가정, 단위, 번호=None):
    """원천 값의 단위에서 (배, 설명) 을 낸다. 금액 단위가 아니면 (1.0, None). 통화가 다르거나 가정 단위를 못 읽으면 멈춤."""
    import 도착점가드 as 가드                          # noqa: PLC0415
    원 = 가드.단위풀기(단위)
    if not 원:
        return 1.0, None
    메 = 가정.get("메타") or {}
    키 = "주당단위" if 번호 == "99" else "금액단위"
    금 = 가드.단위풀기(메.get(키))
    if not 금:
        raise 멈춤("가정 메타.%s 「%s」 를 읽지 못했다" % (키, 메.get(키)))
    if 원[0] != 금[0]:
        raise 멈춤("통화가 다르다(넘긴 값 %s · 가정 %s %s). 환율로 옮기지 않는다" % (단위, 키, 메.get(키)))
    return 원[1] / 금[1], "%s 에서 %s 로" % (단위, 메.get(키))


def _축ID(가정):
    try:
        from 기간축 import 기간축                       # noqa: PLC0415
        return list(기간축(가정).ID)
    except Exception:                                    # noqa: BLE001
        return None


def 견주기(가정, 항목, 축=None, 틀=None, 덮기=False):
    """값 한 건을 가정과 견준다. 낸다: {상태, 바꿈[(자리, 새값)], 차이[글], 알림}.
    상태: 같음 · 부을것 · 차이 · 단위다름 · 자리충돌."""
    자리 = 항목["자리"]
    뿌 = 자리.split(".")[0]
    번호 = 자리.split(".")[1] if 뿌 in A2몫 and len(자리.split(".")) > 1 else None
    값 = copy.deepcopy(항목["값"])
    알림 = None
    if 뿌 in A2몫 and 번호:
        _g, 근옛, _c = _자리값(가정, "원천근거.%s" % 번호)
        글 = " ".join("%s" % x for x in (근옛 if isinstance(근옛, list) else [근옛]) if x is not None)
        if not _빈(근옛, "원천근거", 번호, 틀) and any(w in 글 for w in 묶임낱말):
            return {"상태": "자리충돌", "바꿈": [], "차이": ["원천근거.%s 가 「%s」 다. 그 값은 다른 줄에 묶여 있을 수 있어 붓지 않는다(이중 계상)" % (번호, 글[:60])],
                    "알림": None}
    if 뿌 == "원천":
        try:
            배, 알림 = _배율(가정, 항목.get("단위"), 번호)
        except 멈춤 as e:
            return {"상태": "단위다름", "바꿈": [], "차이": ["%s" % e], "알림": None}
        if 축 is not None:
            밖 = [k for k in 값 if k not in 축]
            if 밖:
                return {"상태": "자리충돌", "바꿈": [], "차이": ["기간 ID %s 가 가정의 기간 축에 없다" % " · ".join(밖)], "알림": None}
        값 = {k: float(v) * 배 for k, v in 값.items()}
    elif 뿌 == "관측":
        try:
            배, _a = _배율(가정, 항목.get("단위"))
        except 멈춤 as e:
            return {"상태": "단위다름", "바꿈": [], "차이": ["%s" % e], "알림": None}
        if abs(배 - 1.0) > 1e-12:
            return {"상태": "단위다름", "바꿈": [], "차이": ["관측 자리는 단위를 바꾸지 않는다 · 넘긴 단위 %s 가 메타.금액단위 %s 와 다르다"
                                                      % (항목.get("단위"), (가정.get("메타") or {}).get("금액단위"))], "알림": None}
    있, 옛, 충 = _자리값(가정, 자리)
    if 충:
        return {"상태": "자리충돌", "바꿈": [], "차이": [충], "알림": 알림}
    바꿈, 차이 = [], []
    if isinstance(값, dict) and 있 and isinstance(옛, dict):
        for k, v in 값.items():
            o = 옛.get(k)
            if _빈(o):
                바꿈.append(("%s.%s" % (자리, k), v))
            elif not _같음(o, v):
                차이.append("%s.%s 가정 %s · 넘김 %s" % (자리, k, json.dumps(o, ensure_ascii=False)[:60], json.dumps(v, ensure_ascii=False)[:60]))
                if 덮기:
                    바꿈.append(("%s.%s" % (자리, k), v))
    elif not 있 or _빈(옛, 뿌, 번호, 틀):
        바꿈.append((자리, 값))
    elif not _같음(옛, 값):
        차이.append("%s 가정 %s · 넘김 %s" % (자리, json.dumps(옛, ensure_ascii=False)[:60], json.dumps(값, ensure_ascii=False)[:60]))
        if 덮기:
            바꿈.append((자리, 값))
    # 원천 값을 붓는데 원천근거가 비었으면 근거로 채운다(A2 몫은 여기 오지 않는다)
    if 뿌 == "원천" and 바꿈:
        _g, 옛근, _c = _자리값(가정, "원천근거.%s" % 번호)
        if _빈(옛근, "원천근거", 번호, 틀):
            근 = 항목.get("근거") or {}
            출 = ("%s" % 근.get("출처")).strip()
            if 근.get("접수번호"):
                출 += " · 접수 %s" % 근["접수번호"]
            바꿈.append(("원천근거.%s" % 번호, [출, 근.get("기준일"), "확인완료", None]))
    상태 = "차이" if 차이 else ("부을것" if 바꿈 else "같음")
    return {"상태": 상태, "바꿈": 바꿈, "차이": 차이, "알림": 알림}


# ── 장부 ──────────────────────────────────────────────────────────────

def 장부경로(raw):
    return os.path.join(raw, 장부이름)


def _닫힘표(raw):
    d = _읽기(장부경로(raw)) or {}
    return {x.get("번호"): x for x in d.get("항목") or [] if isinstance(x, dict) and x.get("닫힘")}


def _닫힘(항목, 닫힘표):
    옛 = 닫힘표.get(항목["번호"])
    if 옛 and 옛.get("지문") == 항목["지문"]:
        return 옛["닫힘"]
    return None


def 구조받는값(자리):
    """판단의 자리가 엔진 구조 선언 칸(`구조.<경로>` · 엔진 `등록.지금받는전부()` 에 있는 경로)이면 그 칸이 받는 값 목록. 아니면 None.
    목록 경로(`[]`)는 받지 않는다. 받는 값 표는 엔진이 정한다(여기서 따로 두지 않는다)."""
    if not isinstance(자리, str) or not 자리.startswith("구조.") or "[" in 자리:
        return None
    try:
        import importlib                                      # noqa: PLC0415
        받 = importlib.import_module("엔진.등록").지금받는전부()
    except Exception:                                        # noqa: BLE001
        return None
    v = 받.get(자리[len("구조."):])
    return tuple(v) if v else None


def 판단쓸값(항목, 닫):
    """닫은 판단이 가정 칸에 닿는 값. 자리가 구조 선언 칸이고 고른 것이 그 칸이 받는 값이면 그 값, 아니면 None.
    판단의 고름은 대개 글이라 가정에 쓰지 않는다. 구조 선언 칸은 고름이 곧 칸의 값이다(예: 구조.할인.베타현금보정 · 보정됨)."""
    if not 닫 or 닫.get("기각") or 항목.get("종류") != "판단":
        return None
    받 = 구조받는값(항목.get("자리"))
    고름 = 닫.get("고름")
    return 고름 if 받 and 고름 in 받 else None


표식자리 = "구조.할인.베타현금보정"


def _표식거름(가정, 항목, 쓸):
    """βU 현금보정 표식 칸을 쓰기 전에 표식의 뜻(`현금보정판정`)을 거친다. 돌려줌: (「견주기」 · 「닫힘」 · 「차이」, 차이 글).
    견주기 = 적힌 칸과 견주어 비었으면 쓴다(옛 동작). 닫힘 = 쓸 것 없음. 차이 = 규칙이 정한 뜻과 고른 것이 다름(덮어도 뜻이 바뀌지 않는다)."""
    if 항목.get("자리") != 표식자리:
        return "견주기", None
    import importlib                                          # noqa: PLC0415
    구모 = importlib.import_module("엔진.구조")
    v, 출처 = 구모.현금보정판정(가정)
    if 출처 == "규칙":
        if v == 쓸:
            return "닫힘", None
        return "차이", "판단모형 규칙이 쓴 βU 의 표식 뜻은 %s(βU 표 재료의 현금보정)인데 고른 것은 %s" % (v, 쓸)
    if v is not None:
        return "견주기", None
    표 = 구모.근거현금보정표식(구모.근거지금글(((가정.get("WACC근거") or {}).get("10")) or []))
    return ("견주기", None) if 표 and 구모.현금보정표식말.get(표) == 쓸 else ("닫힘", None)


def 판정(가정, raw, 덮기=False):
    """낸다: (줄[], 꼴오류[]). 줄마다 상태와 바꿈. 가정은 바꾸지 않는다.
    닫은 판단의 자리가 구조 선언 칸이면(`판단쓸값`) 값처럼 견준다. 비었으면 부을것, 다르면 차이, 같으면 닫힘."""
    항목들, 틀린 = 모으기(raw)
    축 = _축ID(가정)
    틀 = _틀값()
    닫표 = _닫힘표(raw)
    줄 = []
    for x in 항목들:
        r = {k: x.get(k) for k in ("번호", "파일", "지문", "종류", "자리", "값", "단위", "근거", "질문", "선택지", "기본")}
        닫 = _닫힘(x, 닫표)
        보고 = None
        if 닫:
            r["닫힘"] = 닫
            # 사람 닫힘은 사람근거를 읽을 때마다 다시 잰다. 보고 · 판단 대기 근거로 닫은 것은 보고됨(미결)
            판 = _닫힘판정.판정(닫.get("근거"), _닫힘판정.사람근거주장(닫), 회차=os.path.dirname(os.path.abspath(raw)))
            r["닫은쪽"], r["근거종류"] = 판["닫은쪽"], 판["근거종류"]
            if 판["근거실패"]:
                r["근거실패"] = 판["까닭"]
            보고 = None if 판["닫힘"] else 판
        if 보고:
            r["상태"] = "보고됨"
            r["바꿈"] = []
            r["보고까닭"] = 보고["까닭"]
        elif x["종류"] == "판단":
            r["상태"] = "닫힘" if 닫 else "대기"
            r["바꿈"] = []
            쓸 = 판단쓸값(x, 닫)
            거, 거글 = _표식거름(가정, x, 쓸) if 쓸 is not None else ("닫힘", None)
            if 거 == "차이":
                r.update(상태="차이", 바꿈=[], 차이=[거글])
            elif 거 == "견주기":
                s = 견주기(가정, dict(x, 값=쓸), 축, 틀, 덮기)
                if s["상태"] in ("부을것", "차이"):
                    r.update(상태=s["상태"], 바꿈=s["바꿈"], 차이=s["차이"])
        elif 닫 and 닫.get("기각"):
            r["상태"] = "기각"
            r["바꿈"] = []
        else:
            s = 견주기(가정, x, 축, 틀, 덮기)
            r.update(상태=s["상태"], 바꿈=s["바꿈"], 차이=s["차이"])
            if s["알림"]:
                r["단위바꿈"] = s["알림"]
        줄.append(r)
    return 줄, 틀린


def 점검(가정, raw):
    """자체검사 70 의 셈. 낸다: (오류[], 경보[], 목록[]). 파일을 쓰지 않는다."""
    오류, 경보, 목록 = [], [], []
    if not raw or not os.path.isdir(raw):
        목록.append("  _raw 가 없다(시험 가정) · 해당 없음")
        return 오류, 경보, 목록
    줄, 틀린 = 판정(가정, raw)
    if not 줄 and not 틀린:
        목록.append("  갈래가 넘긴 건이 없다(본선넘김[] 없음)")
        return 오류, 경보, 목록
    for t in 틀린:
        경보.append("  %s %s 꼴 오류: %s" % (t["파일"], t.get("번호") or "", " · ".join(t["틀림"])))
    for r in 줄:
        머 = "%s(%s)" % (r["번호"], r["파일"])
        if r["상태"] == "부을것":
            오류.append("  **%s 가 넘긴 값을 가정에 붓지 않았다(%s)** · `python 스크립트/본선넘김.py 붓기 --가정 <가정>` 으로 붓거나 "
                      "`닫기 --기각` 으로 까닭을 남긴다" % (머, r["자리"]))
        elif r["상태"] == "차이":
            경보.append("  %s 넘긴 값과 가정 값이 다르다: %s · 갈래 값이 맞으면 `붓기 --덮기`, 가정 값이 맞으면 `닫기 --번호 %s --기각`"
                      % (머, " · ".join(r.get("차이") or [])[:200], r["번호"]))
        elif r["상태"] in ("단위다름", "자리충돌"):
            경보.append("  %s %s: %s" % (머, r["상태"], " · ".join(r.get("차이") or [])[:200]))
        elif r["상태"] == "보고됨":
            경보.append("  %s 보고됨(미결): %s · %s%s · 사람 답이면 `닫기 --번호 %s … --누가 사람 --사람답파일 _raw/사람답/<파일>`, 원문 · 도구로 확정한 사실이면 근거 첫 칸을 [원문 · 값 차이] 꼴로 · 출처와 함께"
                      % (머, r.get("질문") or r.get("자리") or "", r.get("보고까닭"), " · 경보: 사람근거 확인 실패" if r.get("근거실패") else "", r["번호"]))
        elif r["상태"] == "대기":
            경보.append("  %s 판단 대기: %s (선택지 %s · 기본 %s) · 멈춤 문항으로 올리거나 `닫기 --번호 %s --고름 …`"
                      % (머, r.get("질문"), " / ".join("%s" % s for s in r.get("선택지") or []), r.get("기본"), r["번호"]))
        else:
            닫 = r.get("닫힘") or {}
            목록.append("  %s %s %s%s" % (머, r["상태"], r.get("자리") or "",
                                        (" · %s" % (닫.get("고름") or "기각")) if 닫 else ""))
    return 오류, 경보, 목록


# ── 회사 전망 장부(1.3.3) ─────────────────────────────────────────────
# 조사가 모은 회사 전망 한 줄마다 「넣은 칸」 이나 「넣지 않은 까닭」 이 있어야 한다. 줄 모으기 · 점검 · 값찍기 · 지킬 칸 · 투자 건 시산을 여기 한 곳에 둔다
# (컴파일 · 회차실행 · 판단모형 · 레터 · 레터게이트가 같은 함수를 부른다). 처분은 사람이나 실행자가 설계도 `계획조정[]` 에 적는다.
처분들 = ("반영", "반영 안 함", "확인 불가")
다리꼴 = ("새 구분", "기존 구분 증분", "중립")
시나리오셋 = ("비관", "기준", "낙관")
몫칸 = ("비용", "투자", "이미든몫", "모름")
지표들 = ("매출", "매출증가율", "영업이익률", "CAPEX")
_비율줄 = ("80", "84", "88", "92", "112", "116", "120")
_한배 = {"조": 1e12, "천억": 1e11, "백억": 1e10, "억": 1e8, "천만": 1e7, "백만": 1e6, "만": 1e4}
_영배 = {"trillion": 1e12, "billion": 1e9, "bn": 1e9, "million": 1e6, "mn": 1e6}


class 전망처분멈춤(ValueError):
    """처분이 없는 회사 전망이 있다. 값을 정하는 자리(컴파일)에서 멈춘다."""


def _전망번호(머, *글):
    """`<갈래>:<출처 칸>:<지문>`. 지문은 전망 글로만 잰다. 표지 칸(기준일뒤 · 보강_B2)이 붙어도 번호가 같다."""
    뜻 = re.sub(r"\s+", " ", "|".join("%s" % (g if g is not None else "") for g in 글)).strip()
    return "%s:%s" % (머, hashlib.sha256(뜻.encode("utf-8")).hexdigest()[:8])


def 금액읽기(글):
    """글에 적힌 금액 가운데 가장 큰 것. 돌려줌: (통화, 원 또는 달러 값) · 없으면 None. 자릿수 말(후반 · 약)은 수로 바꾸지 않는다."""
    낸 = []
    수 = r"(\d[\d,]*(?:\.\d+)?)"
    for m in re.finditer(r"(?:%s\s*조\s*)?(?:%s\s*(천억|백억|억|천만|백만|만)?\s*)?(원|달러)" % (수, 수), 글 or ""):
        if m.group(1) or (m.group(2) and m.group(3)):
            v = (float(m.group(1).replace(",", "")) * 1e12 if m.group(1) else 0.0) + (
                float(m.group(2).replace(",", "")) * _한배[m.group(3)] if m.group(2) and m.group(3) else 0.0)
            낸.append(("KRW" if m.group(4) == "원" else "USD", v))
    for m in re.finditer(r"\$\s?%s(?:\s*(?:~|-|–|to)\s*\$?\s?%s)?\s*(trillion|billion|bn|million|mn)\b" % (수, 수), 글 or "", re.I):
        낸.append(("USD", float((m.group(2) or m.group(1)).replace(",", "")) * _영배[m.group(3).lower()]))
    return max(낸, key=lambda x: x[1]) if 낸 else None


def _날(v):
    m = re.search(r"(\d{4})[-.](\d{1,2})(?:[-.](\d{1,2}))?", "%s" % (v or ""))
    return "%04d-%02d-%02d" % (int(m.group(1)), int(m.group(2)), int(m.group(3) or 28)) if m else ""


def _수말(글):
    return bool(re.search(r"\d|자릿수", 글 or ""))


# 조사가 회사 말과 제품 일정을 적는 칸 이름. 첫 이름이 정본(매출스트림-조사 SKILL)이고 뒤는 조사가 실제로 적어 온 이름이다
회사말칸 = ("표현", "내용", "말", "발화")
로드맵칸 = {"제품": ("제품", "내용"), "개시": ("개시 시점", "개시", "개시_시점"), "도달": ("정상 도달", "정상도달", "정상_도달")}


def _첫글(x, 칸들):
    return next((x[k] for k in 칸들 if x.get(k) is not None and ("%s" % x[k]).strip()), None)


def _조사목록(d, k):
    return [x for x in ((d.get(k) if isinstance(d, dict) else None) or []) if isinstance(x, dict)]


def _회사말들(j):
    return [x for x in _조사목록(j, "company_voice") if x.get("때") != "지난"
            and (("%s" % (x.get("화자") or "")).startswith("회사") or "확인 필요" in "%s" % (x.get("화자") or ""))]


def 전망빈글(j):
    """매출 조사 산출에서 회사 전망으로 모일 줄인데 글이 빈 것. [자리 글]. 조사관문이 막는다(두면 숫자가 있는 회사 말도 처분 없이 조용히 빠진다)."""
    낸 = []
    for 칸, 줄들, 이름들 in (("company_voice", _회사말들(j), 회사말칸),
                         ("투자_소식", [x for x in _조사목록(j, "투자_소식") if x.get("때") != "지난" and _우리투자(x)], ("내용", "금액", "기간")),
                         ("제품_로드맵", [x for x in _조사목록(j, "제품_로드맵") if x.get("때") != "지난"], 로드맵칸["제품"]),
                         ("원가_구조", [x for x in _조사목록(j, "원가_구조") if x.get("때") == "앞"], ("내용",))):
        for x in 줄들:
            if _첫글(x, 이름들) is None:
                낸.append("%s 의 「%s」 칸이 비었습니다(공표일 %s · 출처 %s)" % (칸, 이름들[0], x.get("공표일") or "없음", ("%s" % (x.get("출처") or "없음"))[:80]))
    return 낸


def _우리투자(x):
    return bool(re.search(r"우리\s*회사|당사", "%s" % (x.get("주체") or "")))


def 전망모으기(raw, 원줄=False):
    """조사 산출에서 회사가 밝힌 앞날의 말을 줄로 모은다. 낸다: [{번호, 글, 공표일, 출처, 가는_가정, 갈래, 금액, 막음}].
    막음 = 처분이 있어야 하는 줄(숫자 · 연도 · 자릿수가 있다). 숫자도 연도도 없는 말은 목록에만 보인다. 공표일이 평가기준일 뒤면 뺀다.
    원줄 = 참이면 줄마다 산출의 원래 줄(`원줄`)과 자리(`자리`)를 함께 낸다(재료묶음)."""
    j = _읽기(os.path.join(raw or "", "매출스트림_웹조사.json")) or {}
    f = _읽기(os.path.join(raw or "", "투자능력.json")) or {}
    a = _읽기(os.path.join(raw or "", "동인원천.json")) or {}
    T = _날(j.get("평가기준일") or f.get("평가기준일"))
    F = _날(j.get("재무기준일") or f.get("재무기준일")) or T
    줄 = {}

    def 넣(머, 열쇠, 글, x, 갈래, 막음, 금액=None, 원=None):
        if x.get("기준일뒤") is True or (T and _날(x.get("공표일")) > T):
            return
        번 = _전망번호(머, *열쇠)
        새 = {"번호": 번, "글": 글, "공표일": x.get("공표일"), "출처": x.get("출처"), "가는_가정": x.get("가는_가정") or x.get("maps_to"),
             "갈래": 갈래, "금액": {"통화": 금액[0], "값": 금액[1]} if 금액 else None, "막음": bool(막음)}
        if 원줄:
            새.update(원줄=원 or x, 자리=_줄자리(머, 원 or x))
        줄.setdefault(번, 새)

    def _줄자리(머, x):
        칸 = 머.split(":")[1]
        목록 = (f if 머.startswith("F:") else j).get(칸)
        i = next((i for i, y in enumerate(목록) if y is x), None) if isinstance(목록, list) else None
        return "%s[%d]" % (칸, i) if i is not None else 칸

    목 = _조사목록
    for x in 목(j, "투자_소식"):
        if x.get("때") == "지난" or not _우리투자(x):
            continue
        글 = " · ".join("%s" % x[k] for k in ("내용", "금액", "기간") if x.get(k))
        넣("B1:투자_소식", (x.get("내용"), x.get("금액"), x.get("기간")), x.get("내용") or 글, x, "투자", _수말(글), 금액읽기(글))
    for x in _회사말들(j):
        말 = "%s" % (_첫글(x, 회사말칸) or "")
        넣("B1:company_voice", (말,), 말, x, "매출", _수말(말), 금액읽기(말))
    for x in 목(j, "제품_로드맵"):
        if x.get("때") == "지난":
            continue
        제품, 개시, 도달 = (_첫글(x, 로드맵칸[k]) for k in ("제품", "개시", "도달"))
        넣("B1:제품_로드맵", (제품, 개시, 도달), " · ".join("%s" % v for v in (제품, 개시, 도달) if v), x, "매출",
          _수말("%s %s %s" % (제품, 개시, 도달)))
    for x in 목(j, "원가_구조"):
        if x.get("때") == "앞":
            넣("B1:원가_구조", (x.get("내용"), x.get("숫자")), "%s" % (x.get("내용") or ""), x, "원가", True)
    for x in 목(j, "scenario_axes"):
        근 = "%s" % (x.get("evidence") or "")
        뒤해 = [y for y in re.findall(r"(?<!\d)(20\d{2})(?=\s*년|\s*[·,~]\s*20\d{2}|\s)", 근) if F and int(y) > int(F[:4])]
        if "회사" in 근 and 뒤해:
            넣("B1:scenario_axes", (x.get("name"), 근), "%s: %s" % (x.get("name"), 근), x, "매출", True)
    배 = None
    try:
        import 도착점가드 as 가드                                # noqa: PLC0415
        배 = 가드.단위풀기(a.get("단위") or "")
    except Exception:                                        # noqa: BLE001
        pass
    for x in 목(f, "프로젝트"):
        총, 완 = _수(x.get("총액")), _날(x.get("완공"))
        if not 총 or (완 and F and 완 <= F):
            continue
        넣("F:프로젝트", (x.get("이름"), 총, x.get("완공")), " · ".join("%s" % v for v in (x.get("이름"), x.get("기간")) if v and ("%s" % v).strip(" ~")),
          dict(x, 가는_가정="구조.투자.프로젝트 · 가정 86x"), "투자", True, (배[0], 총 * 배[1]) if 배 else None, 원=x)
    공 = (a.get("법인세") or {}).get("공제자료") if isinstance(a.get("법인세"), dict) else None
    if isinstance(공, str) and 공.strip().startswith("있음"):
        넣("A3:법인세", ("공제자료", 공), "공시된 세액공제: " + 공, {"출처": (a.get("법인세") or {}).get("출처"), "가는_가정": "200 · 940 · 942 · 943"}, "공제", True)
    잔 = (a.get("사업지표") or {}).get("수주잔고") if isinstance(a.get("사업지표"), dict) else None
    if 잔 and not ("%s" % 잔).startswith(("확인 불가", "해당 없음", "없음")):
        글 = json.dumps(잔, ensure_ascii=False)[:160] if not isinstance(잔, str) else 잔
        넣("A3:사업지표", ("수주잔고", 글), "수주잔고: " + 글, {"출처": (잔.get("출처") if isinstance(잔, dict) else None), "가는_가정": "관측.수주잔고"}, "잔고", True)
    return list(줄.values())


def 조정줄들(d):
    """설계도(최상위 `계획조정[]`) 또는 가정(`관측.계획조정[]`)의 처분 줄."""
    v = d.get("계획조정") if isinstance(d, dict) and "계획조정" in d else ((d or {}).get("관측") or {}).get("계획조정")
    return [x for x in (v or []) if isinstance(x, dict)]


def 처분없는(전망, 조정):
    닫 = {b for x in 조정 if x.get("처분") in 처분들 for b in x.get("전망") or []}
    return [r for r in 전망 if r["막음"] and r["번호"] not in 닫]


def 처분멈춤글(빈):
    return ("처분이 없는 회사 전망 %d건. 설계도 `계획조정[]` 에 줄마다 처분(반영 · 반영 안 함 · 확인 불가)을 적습니다. 자료가 없으면 「확인 불가」 와 찾은 곳을 적으면 풀립니다"
            "(꼴은 가정_스키마 「회사 전망 장부」 · 전체 목록은 `본선넘김.py 보기 --raw _raw`)\n" % len(빈)
            + "\n".join("  - %s  %s%s" % (r["번호"], "%s" % r["글"][:110], (" (%s)" % r["공표일"]) if r.get("공표일") else "") for r in 빈))


def 처분꼴(조정):
    """처분 줄의 꼴만 본다(가정이 서기 전 · 설계도점검). 낸다: 틀린 곳[]."""
    틀, 본 = [], {}
    for i, x in enumerate(조정, start=1):
        머 = "계획조정[%d]%s" % (i, " 「%s」" % x["항목"] if x.get("항목") else "")
        if "처분" not in x and "전망" not in x:
            continue                                         # 옛 다섯 칸 줄(항목 · 회사계획 · 평가반영 · 근거 · 등급)
        if x.get("처분") not in 처분들:
            틀.append("%s.처분: %s 가운데 하나입니다(받은 값 %r)" % (머, " · ".join(처분들), x.get("처분")))
        번들 = x.get("전망")
        if not (isinstance(번들, list) and 번들 and all(isinstance(b, str) for b in 번들)):
            틀.append("%s.전망: 전망 번호 목록이 없습니다(손으로 더한 줄은 [\"사람\"] 과 출처 · 공표일)" % 머)
            번들 = []
        if "사람" in 번들 and not (x.get("출처") and x.get("공표일")):
            틀.append("%s: 손으로 더한 전망은 출처와 공표일을 적습니다" % 머)
        for b in 번들:
            if b != "사람" and b in 본:
                틀.append("%s.전망: %s 을 %s 에서 이미 처분했습니다" % (머, b, 본[b]))
            본.setdefault(b, 머)
        몫 = x.get("몫")
        if 몫 is not None and not (isinstance(몫, dict) and all(_수(몫.get(k, 0)) is not None for k in 몫칸) and 몫.get("단위")):
            틀.append("%s.몫: {비용, 투자, 이미든몫, 모름} 을 숫자로, 단위와 함께 적습니다" % 머)
        for k in 칸들(x):
            if not (isinstance(k, dict) and isinstance(k.get("자리"), str) and k["자리"].strip()):
                틀.append("%s.칸: 자리가 없는 칸이 있습니다" % 머)
        대 = x.get("대조")
        if 대 is not None and not (isinstance(대, dict) and 대.get("지표") in 지표들 and 대.get("기간") and (_수(대.get("하한")) is not None or _수(대.get("상한")) is not None)):
            틀.append("%s.대조: {지표(%s), 기간, 하한, 상한} 꼴입니다" % (머, " · ".join(지표들)))
        같 = x.get("같은기준")
        if 같 is not None and not (isinstance(같, dict) and 같.get("이름") and 같.get("출처") and isinstance(같.get("값"), list) and 같["값"] and all(
                isinstance(v, dict) and v.get("기간") and _수(v.get("분자")) is not None and _수(v.get("분모")) for v in 같["값"])):
            틀.append("%s.같은기준: {이름(수출 ÷ 매출액 꼴), 값: [{기간, 분자, 분모}], 출처} 꼴입니다" % 머)
        다 = x.get("다리")
        매 = (다 or {}).get("매출") if isinstance(다, dict) else None
        if 다 is not None and not (isinstance(다, dict) and isinstance(매 or {}, dict)):
            틀.append("%s.다리: {유출[], 매출{}, 원가[]} 꼴입니다" % 머)
        elif 매 and 매.get("꼴") not in 다리꼴:
            틀.append("%s.다리.매출.꼴: %s 가운데 하나입니다" % (머, " · ".join(다리꼴)))
        elif 매 and not (isinstance(매.get("무관", {}), dict) and all(isinstance(v, str) for v in 매.get("무관", {}).values())):
            틀.append("%s.다리.매출.무관: {전망 번호: 이 투자와 무관한 까닭} 꼴입니다" % 머)
        elif 매 and 매.get("꼴") == "새 구분":
            도 = 매.get("도달매출")
            if not (_수(매.get("구분")) in (1, 2, 3, 4, 5) and _해(매.get("시작")) and _해(매.get("도달")) and _해(매["도달"]) >= _해(매["시작"])
                    and (_수(도) is not None or (isinstance(도, dict) and all(_수(도.get(s)) is not None for s in 시나리오셋)))):
                틀.append("%s.다리.매출: 새 구분은 구분(1~5) · 이름 · 시작(FY) · 도달(FY) · 도달매출(숫자 또는 비관 · 기준 · 낙관)을 적습니다. "
                         "못 채우면 꼴을 「중립」 으로 두고 까닭을 적습니다" % 머)
    return 틀


_비중값 = re.compile(r"\d[\d.,]*\s*%")
_비중같은말 = {"수출": "해외", "글로벌": "해외", "국외": "해외"}


def _비중주제(글):
    """「해외 매출 비중」 · 「수출 비중」 이 말하는 대상 낱말(비중 바로 앞 두 낱말. 「매출」 과 기간은 뺀다)."""
    낸 = set()
    for m in re.finditer(r"((?:[^\s,.]+\s+){0,2})비중", 글):
        낸 |= {_비중같은말.get(w, w) for w in m.group(1).split() if w not in ("매출", "매출액", "매출의") and not re.search(r"\d", w)}
    return 낸


def _값있는해(글):
    """그해의 비중 값이 이어지는 해(「2025년 8.5%」 · 「8.5%(2025년)」). 말한 때(「2025년 2월 간담회에서 … 30%로」)와 증감률은 아니다."""
    사이 = r"년?(?!\s*\d+월(?!\s*말))(?:(?!20\d\d|에서|간담회|설명회|발표|공시|밝)[^%.])*?"
    return {int(y) for y in re.findall(r"(20\d\d)" + 사이 + r"\d[\d.,]*\s*%(?!\s*(?:늘|증가|성장|줄|감소))", 글) + re.findall(r"%\s*\((20\d\d)년?\)", 글)}


def 비중견줌(x, 실적해):
    """회사가 말한 비중(지난해 값이 든 전망)을 까닭 글이 다른 기간의 공시 비중과 견주는가. 낸다: (남길 글, 뺀 문장 목록).
    회사가 값을 말한 지난해(실적해 안)가 같은 문장에 없으면 기준이 다른 두 숫자다. `같은기준` 이 그해의 공시 값을 주면 빼지 않는다.
    회사가 말한 목표 해만 적은 문장은 목표를 어디에 넣었는지 적은 글이라 둔다."""
    글, 계획 = "%s" % (x.get("까닭") or ""), "%s" % (x.get("회사계획") or x.get("항목") or "")
    if "비중" not in 계획 or not _비중값.search(계획):
        return 글, []
    지난 = _값있는해(계획) & set(실적해)
    목표 = {int(y) for y in re.findall(r"(20\d\d)(?!년?\s*\d+월)", 계획)} - set(실적해)
    같 = x.get("같은기준") if isinstance(x.get("같은기준"), dict) else {}
    if not 지난 or any(_해(v.get("기간")) in 지난 for v in 같.get("값") or [] if isinstance(v, dict) and _온해(v.get("기간"))):
        return 글, []
    주 = _비중주제(계획)
    남, 뺀 = [], []
    for s in re.split(r"(?<=다\.)\s+", 글):
        해들 = {int(y) for y in re.findall(r"(20\d\d)", s)}
        목표글 = 해들 and 해들 <= 목표 and _온해(s)
        섞 = "비중" in s and _비중값.search(s) and _비중주제(s) & 주 and not (해들 & 지난) and not 목표글
        (뺀 if 섞 else 남).append(s)
    return (" ".join(남), 뺀) if 뺀 else (글, [])


def _온해(기간):
    """기간 글이 한 해 전체인가(분기 · 누계 개월 · 반기가 아니다)."""
    return not re.search(r"개월|분기|반기", "%s" % (기간 or ""))


def _해(v):
    m = re.search(r"(20\d{2})", "%s" % (v or ""))
    return int(m.group(1)) if m else None


def 칸들(x):
    """처분 줄이 닿은 칸 전부(칸[] + 투자 건 다리의 자리)."""
    다 = x.get("다리") if isinstance(x.get("다리"), dict) else {}
    매 = 다.get("매출") if isinstance(다.get("매출"), dict) else {}
    낸 = list(x.get("칸") or []) + [k for k in (다.get("유출") or []) + (매.get("칸") or []) + (다.get("원가") or [])
                                    if not isinstance(k, dict) or k.get("자리")]
    if 매.get("꼴") == "새 구분" and _수(매.get("구분")):
        낸.append(매.setdefault("구분칸", {"자리": "가정.6%d0" % int(매["구분"]), "시나리오": ["기준"]}))
    return 낸


def _넣은칸들(x):
    """`칸들` 가운데 이 처분이 값을 넣은 칸. 원가 다리는 더한값을 적은 것만이다(더한값이 없으면 있는 비율 줄을 따른다는 표시다)."""
    다 = x.get("다리") if isinstance(x.get("다리"), dict) else {}
    원가 = [id(k) for k in 다.get("원가") or [] if isinstance(k, dict) and k.get("더한값") is None]
    return [k for k in 칸들(x) if id(k) not in 원가]


def 칸값(가정, 칸):
    """처분이 가리키는 자리의 지금 값. 자리가 없으면 None. 목록 자리의 숫자 마디는 `번호` 로 찾는다(구조.투자.프로젝트.1)."""
    마디 = ("%s" % 칸.get("자리")).split(".")
    cur = 가정
    for m in 마디:
        if isinstance(cur, list):
            cur = next((y for y in cur if isinstance(y, dict) and "%s" % y.get("번호") == m), None)
        else:
            cur = cur.get(m) if isinstance(cur, dict) else None
        if cur is None:
            return None
    if 마디[0] != "가정" or len(마디) != 2 or not isinstance(cur, dict):
        return copy.deepcopy(cur)
    낸 = {}
    for s in 칸.get("시나리오") or 시나리오셋:
        벌 = cur.get(s) if isinstance(cur.get(s), dict) else cur.get("공통")
        if not isinstance(벌, dict):
            return None
        열 = 칸.get("열") or [c for c in 벌 if c.endswith("E")]
        낸[s] = {c: 벌.get(c) for c in 열}
        if not 열 or any(v is None for v in 낸[s].values()):
            return None
    return 낸


def 값찍기(가정):
    """「반영」 줄의 칸마다 지금 값을 찍는다. 컴파일이 규칙(누적 폭 · 목표 이익률) 앞에 부른다."""
    for x in 조정줄들(가정):
        if x.get("처분") == "반영":
            for k in _넣은칸들(x):
                k["값"] = 칸값(가정, k)


def 지킬칸(가정):
    """처분이 「반영」 인 열별 가정 칸 [{자리, 시나리오, 열, 항목}]. 규칙이 덮지 않을 칸이다."""
    return [dict({k: c.get(k) for k in ("자리", "시나리오", "열")}, 항목=x.get("항목"))
            for x in 조정줄들(가정) if x.get("처분") == "반영" for c in _넣은칸들(x) if ("%s" % c.get("자리")).startswith("가정.")]


def 지킨열(가정):
    """`지킬칸` 을 {(가정 번호, 시나리오): {열}} 로 편 것. 열을 적지 않은 칸은 예측 열 전부다(`칸값` 과 같은 뜻)."""
    낸 = {}
    for k in 지킬칸(가정):
        번 = k["자리"].split(".")[1]
        벌들 = (가정.get("가정") or {}).get(번)
        벌들 = 벌들 if isinstance(벌들, dict) else {}
        for s in k.get("시나리오") or 시나리오셋:
            벌 = 벌들.get(s) if isinstance(벌들.get(s), dict) else 벌들.get("공통") or {}
            낸.setdefault((번, s), set()).update(k.get("열") or [c for c in 벌 if c.endswith("E")])
    return 낸


def 예외꼴(v):
    """설계도 `동인가정.누적폭예외` {비관 · 낙관: {열[], 까닭, 전망}} 의 꼴. 낸다: 틀린 곳[]."""
    if not isinstance(v, dict):
        return ["동인가정.누적폭예외: {비관 · 낙관: {열, 까닭}} 묶음이어야 합니다"]
    틀 = []
    for s, x in v.items():
        if s not in ("비관", "낙관") or not isinstance(x, dict):
            틀.append("동인가정.누적폭예외.%s: 비관 · 낙관마다 {열, 까닭} 을 적습니다" % s)
        elif not (isinstance(x.get("열"), list) and x["열"] and all(isinstance(c, str) for c in x["열"])):
            틀.append("동인가정.누적폭예외.%s.열: 좁히지 않을 열의 목록이 없습니다(예 [\"FY2027E\"])" % s)
        elif len(("%s" % (x.get("까닭") or "")).strip()) < 20:
            틀.append("동인가정.누적폭예외.%s.까닭: 회사 이력 폭으로 좁히지 않는 까닭이 없거나 짧습니다(20자 이상)" % s)
    return 틀


def 안좁힐열(가정, 줄):
    """매출 폭 규칙(누적 폭 · 결합 분위)이 매출 축 줄을 좁히지 않을 열 {시나리오: {열: 까닭}}. 회사 전망을 넣은 칸과 `관측.누적폭예외` 다."""
    낸 = {s: {} for s in 시나리오셋}
    for s, x in ((가정.get("관측") or {}).get("누적폭예외") or {}).items():
        낸[s].update({c: x["까닭"] for c in x["열"]})
    for (번, s), 열 in 지킨열(가정).items():
        if 번 in 줄:
            낸[s].update({c: "회사 전망을 넣은 칸" for c in 열})
    return 낸


def _문턱(키):
    d = _읽기(os.path.join(여기, "판단경보문턱.json")) or {}
    return (d.get(키) or {}).get("값")


def _해합(R, 시트, 번, 해):
    속 = R["기간"]["속성"]
    줄 = (R.get(시트) or {}).get(번) or {}
    값 = [_수(줄.get(c)) for c, a in 속.items() if a.get("회계연도") == 해 and a.get("구분") in ("실적", "예측")]
    return sum(v for v in 값 if v is not None) if any(v is not None for v in 값) else None


def _더한값(k, s, c):
    v = k.get("더한값")
    for 열쇠 in (s, c):
        if isinstance(v, dict) and 열쇠 in v:
            v = v[열쇠]
    return _수(v) if not isinstance(v, dict) else None


def _비율칸(k):
    return ("%s" % k.get("자리")).split(".")[-1] in _비율줄 and ("%s" % k.get("자리")).startswith("가정.")


def _더한값빼기(g, k, 영구=True):
    """칸 k 에 계획이 더한 값을 g 에서 뺀다(그 자리에서 고친다). 영구 = False 면 예측 해만."""
    번 = k["자리"].split(".")[1]
    벌들 = g["가정"][번]
    if "공통" in 벌들:
        벌들 = g["가정"][번] = {s: dict(벌들["공통"]) for s in 시나리오셋}
    for s in k.get("시나리오") or 시나리오셋:
        for c in k.get("열") or [c for c in 벌들[s] if c.endswith("E")]:
            if 영구 or c.endswith("E"):
                벌들[s][c] = 벌들[s][c] - (_더한값(k, s, c) or 0.0)


def 더한비용뺀(가정):
    """회사 계획으로 더한 비용(처분 「반영」 의 유출 · 원가 다리와 원가 비율 칸의 `더한값`)을 예측 해에서 뺀 사본. 더한 비용이 없으면 받은 가정 그대로.
    목표 영업이익률 규칙이 이 판으로 판매단가와 원가를 맞춘다. 그래야 더한 비용을 판매단가가 도로 메우지 않는다. 영구기간 값은 목표에 든 것으로 보고 빼지 않는다."""
    뺄 = []
    for x in 조정줄들(가정):
        if x.get("처분") != "반영":
            continue
        다 = x.get("다리") if isinstance(x.get("다리"), dict) else {}
        다리칸 = [k for k in (다.get("유출") or []) + (다.get("원가") or []) if isinstance(k, dict)]
        자리들 = {k.get("자리") for k in 다리칸}
        뺄 += [k for k in 다리칸 + [k for k in x.get("칸") or [] if _비율칸(k) and k["자리"] not in 자리들]
              if ("%s" % k.get("자리")).startswith("가정.") and k.get("더한값") is not None]
    if not 뺄:
        return 가정
    g = copy.deepcopy(가정)
    for k in 뺄:
        _더한값빼기(g, k, 영구=False)
    return g


def _뺀가정(가정, x, 무엇):
    """투자 건 하나를 뺀 가정. 무엇 = 「비용」(유출의 원가 칸만) · 「금액」(그 가운데 비율 줄이 아닌 칸만) · 「전부」(유출 · 매출 · 원가 다리)."""
    g = copy.deepcopy(가정)
    다 = x["다리"]
    매 = 다.get("매출") or {}
    뺄 = [k for k in 다.get("유출") or [] if 무엇 != "금액" or not _비율칸(k)] + ((list(매.get("칸") or []) + list(다.get("원가") or [])) if 무엇 == "전부" else [])
    for k in 뺄:
        자 = ("%s" % (k.get("자리") or "")).split(".")
        if 자[0] == "가정" and k.get("더한값") is not None:
            _더한값빼기(g, k)
        elif 자[:3] == ["구조", "투자", "프로젝트"] and 무엇 == "전부":
            # 프로젝트를 선언째 뺀다. 프로젝트가 걸린 구분의 성장은 매출 연동 성장 투자(859)로 돌아간다
            투 = g["구조"]["투자"]
            투["프로젝트"] = [p for p in 투.get("프로젝트") or [] if "%s" % p.get("번호") != 자[3]]
            g["가정"].pop("%d" % (860 + int(자[3])), None)
            (g.get("표") or {}).pop("%d" % (870 + int(자[3])), None)
    if 무엇 == "전부" and 매.get("꼴") == "새 구분":
        for 번 in ("6%d0" % int(매["구분"]), "6%d1" % int(매["구분"])):
            for 벌 in (g["가정"].get(번) or {}).values():
                for c in 벌 if isinstance(벌, dict) else ():
                    벌[c] = 0.0 if 벌[c] is not None else None
    return g


_시산기억 = {}


def 투자건시산(가정, x):
    """투자 건(다리가 있는 반영 줄)을 넣은 판과 뺀 판의 엔진 차이. 새 계산식은 없다.
    목표 영업이익률에 맞춘 가정이면 뺀 판도 같은 목표로 다시 맞춘 뒤 견준다(`사전컴파일.뺀판맞춤`). 못 맞추면 기여 · 이익 · 수익률은 None 이고 `못맞춤` 에 까닭을 적는다.
    낸다: {시나리오: {비용{해}, 금액비용(비율 줄을 뺀 합), 투자{해}, 매출{해}, 기여}, 도달해, 누적유출, 도달매출, 수익률, 못맞춤}. 금액은 가정의 금액 단위다."""
    열쇠 = hashlib.sha256(json.dumps([가정.get(k) for k in ("구조", "가정", "시점가정", "표", "WACC", "원천", "기간", "메타", "스위치")]
                                    + [(가정.get("관측") or {}).get("목표영업이익률"), x.get("다리")],
                                   ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()
    if 열쇠 in _시산기억:
        return _시산기억[열쇠]
    import dcf엔진                                            # noqa: PLC0415
    다 = x["다리"]
    매 = 다.get("매출") or {}
    뺀비, 뺀 = _뺀가정(가정, x, "비용"), _뺀가정(가정, x, "전부")
    뺀금 = _뺀가정(가정, x, "금액") if any(_비율칸(k) for k in 다.get("유출") or []) else 뺀비
    맞춘, 못 = 뺀, None
    if (가정.get("관측") or {}).get("목표영업이익률"):
        import 사전컴파일                                    # noqa: PLC0415
        맞춘 = copy.deepcopy(뺀)
        못 = 사전컴파일.뺀판맞춤(가정, 맞춘)
    프들 = ["%d" % (140 + int(k["자리"].split(".")[3])) for k in 다.get("유출") or [] if ("%s" % k.get("자리")).startswith("구조.투자.프로젝트.")]
    낸 = {}
    for s in 시나리오셋:
        R, Rb, Rn = (dcf엔진.계산(g, s) for g in (가정, 뺀비, 뺀))
        Rg = Rb if 뺀금 is 뺀비 else dcf엔진.계산(뺀금, s)
        Rm = Rn if 맞춘 is 뺀 else None if 못 else dcf엔진.계산(맞춘, s)
        해들 = sorted({a["회계연도"] for a in R["기간"]["속성"].values() if a.get("구분") == "예측"})
        낸[s] = {"비용": {y: _해합(Rb, "2.DCF", "15", y) - _해합(R, "2.DCF", "15", y) for y in 해들},
                "금액비용": sum(_해합(Rg, "2.DCF", "15", y) - _해합(R, "2.DCF", "15", y) for y in 해들),
                "투자": {y: sum(_해합(R, "8.CapEx", p, y) or 0.0 for p in 프들) for y in 해들},
                "매출": {y: _해합(R, "4.Sales", "54", y) - _해합(Rn, "4.Sales", "54", y) for y in 해들},
                "투자합": sum((_해합(R, "8.CapEx", "31", y) or 0.0) - (_해합(Rn, "8.CapEx", "31", y) or 0.0) for y in 해들),
                "이익": {y: _해합(R, "2.DCF", "19", y) - _해합(Rm, "2.DCF", "19", y) for y in 해들} if Rm else None,
                "기여": R["요약"]["주당가치"] - Rm["요약"]["주당가치"] if Rm else None}
    b = 낸["기준"]
    해들 = sorted(b["매출"])
    도 = min(max(_해(매.get("도달")) or 해들[-1], 해들[0]), 해들[-1])
    누 = sum(v for y, v in b["비용"].items() if y <= 도) + sum(v for y, v in b["투자"].items() if y <= 도)
    낸.update(도달해=도, 누적유출=누, 도달매출=b["매출"][도], 못맞춤=못,
             수익률=(b["이익"][도] / 누) if 누 > 0 and not 못 and 매.get("꼴") != "중립" else None)
    _시산기억[열쇠] = 낸
    return 낸


def 시산값(가정, x):
    """처분 줄의 `시산`: 이미 있는 위험 · 반대 논거 키(위:1 · 반:0) 또는 같은 꼴의 바꿈 {바꿈: [{가정, 방식, 값, 열}]}. 전부 맞을 때의 기준 주당가치. 서지 않으면 예외."""
    시 = x.get("시산")
    if isinstance(시, str):
        m = re.fullmatch(r"(위|반):(\d+)", 시.strip())
        if not m:
            raise ValueError("시산 키는 「위:번호」 · 「반:번호」 꼴이다(%s)" % 시)
        import 레터                                          # noqa: PLC0415
        try:
            v = _수((레터.위험주당 if m.group(1) == "위" else 레터.반대주당)(가정, int(m.group(2)), {}))
        except IndexError:
            raise ValueError("%s 줄이 가정에 없다" % 시) from None
    elif isinstance(시, dict):
        import 레터                                          # noqa: PLC0415
        v = _수(레터.위험주당({**가정, "관측": {**(가정.get("관측") or {}), "위험": [시]}}, 0, {}))
    else:
        raise ValueError("시산이 없다")
    if v is None:
        raise ValueError("시산 주당가치가 서지 않는다")
    return v


def 바꿈읽기글(x):
    """바꿈의 「배율」 이 양수면 어떻게 읽었는지. 낸다: [(글, 헷갈리나)]. 설정 「바꿈몇배하한」 밑의 양수는 몇 배인지 증감률인지 글만으로 가릴 수 없다."""
    import 레터                                              # noqa: PLC0415
    낸 = []
    for b in (x.get("바꿈") if isinstance(x.get("바꿈"), list) else [x]) if isinstance(x, dict) else []:
        try:
            v = float(b["값"]) if isinstance(b, dict) and b.get("방식") == "배율" else None      # 셈(`레터.반대바꿈`)과 같은 읽기
        except (KeyError, TypeError, ValueError):
            v = None
        if v is not None and v > 0:
            읽 = 레터.바꿈배율("배율", v)[1]
            낸.append(("%s번 배율 %g: 지금 값의 %g배로 셈했다" % (b.get("가정"), v, 1 + 읽), 읽 == v))
    return 낸


def 중립매출전망(x, 조정, 표):
    """「중립」 으로 둔 투자 건 x 옆에 남은, 금액이 있는 회사 매출 전망 행. 다른 줄이 반영한 것은 뺀다. 하나라도 있으면 「회사가 매출 목표를 밝히지 않았다」 고 쓸 수 없다."""
    닫 = {b for y in 조정 if y is not x and y.get("처분") == "반영" for b in y.get("전망") or []}
    return [r for b, r in 표.items() if r["갈래"] == "매출" and r.get("금액") and re.search(r"매출|revenue|sales", r["글"], re.I) and b not in 닫]


def _원금액(전망행들, 가정):
    """처분 줄이 묶은 금액. 돌려줌: (아래, 위) · 가정의 금액 단위. 통화가 다르거나 금액이 없으면 None.
    여러 전망이 한 사업의 같은 돈일 수 있어 가장 큰 한 건과 모두 더한 값 사이면 맞는 것으로 본다."""
    메 = 가정.get("메타") or {}
    통 = ("%s" % (메.get("표시통화") or "KRW")).upper()
    배 = _수(메.get("환산배율")) or 1.0
    값 = [r["금액"]["값"] / 배 for r in 전망행들 if r.get("금액") and r["금액"]["통화"] == 통]
    return (max(값), sum(값)) if 값 else None


# ── 명령 ──────────────────────────────────────────────────────────────

def _raw곳(가정경로, raw=None):
    return os.path.abspath(raw) if raw else os.path.join(os.path.dirname(os.path.abspath(가정경로)), "_raw")


def 넣기(파일, 항목들, 갈래=None, 쓰기=print):
    p = os.path.abspath(파일)
    raw = None
    for 상, (기본, 받는) in 갈래파일.items():
        꼬리 = os.sep + os.path.join("_raw", *상.split("/"))
        if p.endswith(꼬리):
            raw, 기갈, 받 = p[: -len(꼬리)], 기본, 받는
            break
    if raw is None:
        raise 멈춤("갈래 산출 자리가 아니다: %s (받는 자리: %s)" % (파일, " · ".join("_raw/" + k for k in 갈래파일)))
    갈 = 갈래 or 기갈
    if 갈 not in 받:
        raise 멈춤("이 파일은 %s 갈래 자리다(--갈래 %s)" % (" · ".join(받), 갈))
    d = _읽기(p) if os.path.exists(p) else {}
    if not isinstance(d, dict):
        raise 멈춤("파일을 읽지 못했다(JSON 객체가 아니다): %s" % 파일)
    줄들 = d.setdefault(칸이름, [])
    if not isinstance(줄들, list):
        raise 멈춤("파일의 본선넘김 이 목록이 아니다")
    있는 = {x.get("번호") for x in 줄들 if isinstance(x, dict)}
    낸 = []
    for x in 항목들:
        x = dict(x)
        if not x.get("번호"):
            n = 1 + max([int(b.split("-")[1]) for b in 있는 if isinstance(b, str) and b.startswith(갈 + "-") and b.split("-")[1].isdigit()] or [0])
            x["번호"] = "%s-%d" % (갈, n)
        틀 = 꼴검사(x, 받)
        if 틀:
            raise 멈춤("꼴이 틀렸다(%s): %s" % (x.get("번호"), " · ".join(틀)))
        if x["번호"] in 있는:
            raise 멈춤("번호 %s 가 이미 있다" % x["번호"])
        있는.add(x["번호"])
        줄들.append(x)
        낸.append(x["번호"])
    _쓰기(p, d)
    쓰기("넣음 %s · %s" % (" · ".join(낸), os.path.relpath(p)))
    return 낸


def 붓기(가정경로, raw=None, 확인=False, 덮기=False, 쓰기=print):
    가정 = _읽기(가정경로)
    if not isinstance(가정, dict):
        raise 멈춤("가정 파일을 읽지 못했다: %s" % 가정경로)
    raw = _raw곳(가정경로, raw)
    if not os.path.isdir(raw):
        raise 멈춤("_raw 가 없다: %s" % raw)
    줄, 틀린 = 판정(가정, raw, 덮기)
    바꿀 = [(r, a, v) for r in 줄 if r["상태"] in ("부을것", "차이") for a, v in r["바꿈"]]
    for t in 틀린:
        쓰기("꼴오류 %s %s: %s" % (t["파일"], t.get("번호") or "", " · ".join(t["틀림"])))
    for r in 줄:
        덧 = ""
        if r.get("차이"):
            덧 = " · " + " · ".join(r["차이"])[:200]
        elif r["종류"] == "판단" and r["상태"] == "대기":
            덧 = " · %s (기본 %s)" % (r.get("질문"), r.get("기본"))
        쓰기("%-6s %-5s %-6s %s%s%s" % (r["번호"], r["종류"], r["상태"], r.get("자리") or "",
                                     (" · " + r["단위바꿈"]) if r.get("단위바꿈") else "", 덧))
    if 확인:
        쓰기("확인만: 바꿀 칸 %d" % len(바꿀))
        return 발견 if (바꿀 or 틀린 or any(r["상태"] in ("차이", "단위다름", "자리충돌", "대기", "보고됨") for r in 줄)) else 통과
    if 바꿀:
        for _r, a, v in 바꿀:
            _자리쓰기(가정, a, v)
        _쓰기(가정경로, 가정)
        for r in 줄:
            if r["상태"] == "부을것" or (덮기 and r["상태"] == "차이" and r["바꿈"]):
                r["상태"] = "덮음" if r["상태"] == "차이" else "부음"
    전망 = 전망모으기(raw)
    빈번 = {r["번호"] for r in 처분없는(전망, 조정줄들(가정))}
    장부 = {"형식": 형식, "지은때": datetime.datetime.now().replace(microsecond=0).isoformat(),
          "가정": os.path.basename(가정경로), "항목": 줄, "꼴오류": 틀린,
          "전망": [dict(r, 상태="처분 없음" if r["번호"] in 빈번 else "처분함" if r["막음"] else "목록만") for r in 전망],
          "셈": {s: sum(1 for r in 줄 if r["상태"] == s) for s in sorted({r["상태"] for r in 줄})}}
    _쓰기(장부경로(raw), 장부)
    쓰기("부은 칸 %d · 장부 %s · %s" % (len(바꿀), os.path.relpath(장부경로(raw)),
                                     " · ".join("%s %d" % kv for kv in 장부["셈"].items()) or "건 없음"))
    if 빈번:
        쓰기("멈춤: " + 처분멈춤글([r for r in 전망 if r["번호"] in 빈번]))
    남음 = 틀린 or 빈번 or any(r["상태"] in ("차이", "단위다름", "자리충돌", "대기", "보고됨") for r in 줄)
    return 발견 if 남음 else 통과


def 닫기(가정경로, 번호, 고름=None, 기각=False, 근거="", 누가="본선", raw=None, 쓰기=print, 사람답파일=None, 답줄=None):
    가정 = _읽기(가정경로)
    if not isinstance(가정, dict):
        raise 멈춤("가정 파일을 읽지 못했다: %s" % 가정경로)
    raw = _raw곳(가정경로, raw)
    if not ("%s" % (근거 or "")).strip():
        raise 멈춤("--근거 가 비었다(무엇을 보고 왜)")
    항목들, _t = 모으기(raw)
    x = {h["번호"]: h for h in 항목들}.get(번호)
    if not x:
        raise 멈춤("번호 %s 가 갈래 파일에 없다" % 번호)
    if x["종류"] == "판단" and not 고름:
        raise 멈춤("판단은 --고름 이 필요하다(선택지: %s)" % " / ".join("%s" % s for s in x.get("선택지") or []))
    if x["종류"] == "값" and not 기각:
        raise 멈춤("값은 붓기로 닫는다. 붓지 않기로 했으면 --기각")
    d = _읽기(장부경로(raw)) or {"형식": 형식, "항목": []}
    줄들 = [r for r in d.get("항목") or [] if r.get("번호") != 번호]
    닫 = {"누가": 누가, "근거": 근거, "때": datetime.datetime.now().replace(microsecond=0).isoformat()}
    회차 = os.path.dirname(os.path.abspath(raw))
    if 누가 == "사람":
        사람근거, 까닭 = _닫힘판정.사람근거짓기(사람답파일 or "", 회차, [답줄, 번호])     # 그 판단의 답 줄만으로 닫힘을 잰다
        if not 사람근거:
            raise 멈춤("--누가 사람 을 받지 않았다: %s. 무인 · 과거 시점 회차에서는 쓰지 않는다" % 까닭)
        닫["사람근거"] = 사람근거
    판 = _닫힘판정.판정(근거, _닫힘판정.사람근거주장(닫), 회차=회차)
    닫["닫은쪽"], 닫["근거종류"] = 판["닫은쪽"], 판["근거종류"]
    if not 판["닫힘"]:
        쓰기("알림 %s: %s. 장부에 「보고됨(미결)」으로 남는다" % (번호, 판["까닭"]))
    if 기각:
        닫["기각"] = True
    else:
        닫["고름"] = 고름
        if 고름 not in (x.get("선택지") or []):
            닫["선택지밖"] = True
    r = {k: x.get(k) for k in ("번호", "파일", "지문", "종류", "자리", "값", "단위", "근거", "질문", "선택지", "기본")}
    r.update(상태="기각" if 기각 else "닫힘", 닫힘=닫)
    줄들.append(r)
    # 고른 것이 구조 선언 칸의 값이면 그 칸에 쓴다(빈 칸만 · 다르면 덮지 않고 알린다 · 보고됨이면 쓰지 않는다)
    쓸 = 판단쓸값(x, 닫) if 판["닫힘"] else None
    거, 거글 = _표식거름(가정, x, 쓸) if 쓸 is not None else ("닫힘", None)
    if 거 == "차이":
        r.update(상태="차이", 바꿈=[], 차이=[거글])
        쓰기("알림 %s: %s. 쓰지 않았다" % (번호, 거글))
    elif 거 == "견주기":
        s = 견주기(가정, dict(x, 값=쓸))
        if s["상태"] == "부을것":
            for a, v in s["바꿈"]:
                _자리쓰기(가정, a, v)
            _쓰기(가정경로, 가정)
            r["상태"] = "부음"
            쓰기("씀 %s · %s = %s" % (번호, x["자리"], 쓸))
        elif s["상태"] == "차이":
            r.update(상태="차이", 바꿈=[(x["자리"], 쓸)], 차이=s["차이"])
            쓰기("알림 %s: 가정 %s 에 다른 값이 있어 쓰지 않았다(%s). 고른 것이 맞으면 `붓기 --덮기`" % (번호, x["자리"], " · ".join(s["차이"])))
    d["항목"] = 줄들
    _쓰기(장부경로(raw), d)
    쓰기("닫음 %s · %s%s%s" % (번호, "기각" if 기각 else 고름, " · 선택지 밖" if 닫.get("선택지밖") else "",
                           " · AI 대리 답" if 판["근거종류"] == "AI 대리 답" else ""))
    return 통과


def _잘라(글, n):
    글 = "%s" % 글
    return 글 if len(글) <= n else 글[:n - 1] + "…"


def 목록보기(raw, 쓰기=print, 전부=False, 상한=6000):
    """가정 없이 갈래 산출의 본선넘김[] 만 보인다(설계도를 쓰기 전). 미결 판단과 처분할 전망은 늘 한 줄씩 찍는다.
    닫힌 판단은 번호만, 값은 상한(글자)을 넘으면 번호만 접고, 그래도 넘으면 글을 더 짧게 자른다. --전부 면 접지도 자르지도 않는다."""
    if not os.path.isdir(raw):
        raise 멈춤("_raw 가 없다: %s" % raw)
    항목들, 틀린 = 모으기(raw)
    닫표, 전망 = _닫힘표(raw), 전망모으기(raw)

    def 짓기(질, 선, 망, 값접기):
        앞 = ["꼴오류 %s %s: %s" % (t["파일"], t.get("번호") or "", " · ".join(t["틀림"])) for t in 틀린]
        값줄, 판단줄, 닫힌 = [], [], []
        for x in 항목들:
            닫 = _닫힘(x, 닫표)
            if x["종류"] == "값":
                값줄.append("%-6s 값   %s = %s%s · %s" % (x["번호"], x["자리"], _잘라(json.dumps(x["값"], ensure_ascii=False), 60 if 질 else 80),
                                                    (" " + x["단위"]) if x.get("단위") else "", _잘라((x.get("근거") or {}).get("출처"), 40 if 질 else 10 ** 6)))
            elif 닫 and 질:
                닫힌.append(x["번호"])
            else:
                판단줄.append("%-6s 판단 %s %s (선택지 %s · 기본 %s)" % (x["번호"], ("닫힘 %s" % 닫.get("고름")) if 닫 else "대기", _잘라(x.get("질문"), 질 or 10 ** 6),
                                                           " / ".join(_잘라(s, 선 or 10 ** 6) for s in x.get("선택지") or []), _잘라(x.get("기본"), 선 or 10 ** 6)))
        if 값접기 and 값줄:
            값줄 = ["값 %d건(접음. 붓기가 옮긴다): %s" % (len(값줄), " · ".join(x.split()[0] for x in 값줄))]
        뒤 = ["닫힌 판단 %d건(접음): %s" % (len(닫힌), " · ".join(닫힌))] if 닫힌 else []
        뒤.append("값 %d · 판단 %d · 꼴오류 %d" % (sum(1 for x in 항목들 if x["종류"] == "값"), sum(1 for x in 항목들 if x["종류"] == "판단"), len(틀린)))
        if 전망:
            뒤.append("회사 전망 %d건. 「처분」 표지가 붙은 줄마다 설계도 `계획조정[]` 에 처분(반영 · 반영 안 함 · 확인 불가)을 적는다. 비면 컴파일이 멈춘다" % len(전망))
            for r in 전망:
                뒤.append("%s %-34s %s%s · 갈 곳 %s" % ("처분" if r["막음"] else "목록", r["번호"], _잘라(r["글"], 망 or 10 ** 6),
                                                   " (%s)" % r["공표일"] if r.get("공표일") else "", _잘라(r.get("가는_가정") or "-", 50 if 망 else 10 ** 6)))
        return 앞 + 판단줄 + 값줄 + 뒤
    if 전부:
        줄 = 짓기(None, None, None, False)
    else:
        for 단 in ((160, 45, 110, False), (160, 45, 110, True), (120, 35, 80, True), (90, 25, 60, True)):
            줄 = 짓기(*단)
            if sum(len(x) + 1 for x in 줄) <= 상한:
                break
        줄.append("접은 줄 전문: 보기 --raw %s --전부" % raw)
    for x in 줄:
        쓰기(x)
    return 발견 if 틀린 else 통과


def _항목읽기(a):
    if a.항목파일:
        d = _읽기(a.항목파일)
        if d is None:
            raise 멈춤("항목 파일을 읽지 못했다: %s" % a.항목파일)
    elif a.항목:
        try:
            d = json.loads(a.항목)
        except ValueError as e:
            raise 멈춤("항목 JSON 을 읽지 못했다: %s" % e)
    else:
        raise 멈춤("--항목 또는 --항목파일")
    return d if isinstance(d, list) else [d]


def main(argv=None):
    ap = argparse.ArgumentParser(description="갈래가 본선에 넘긴 값 · 판단(본선넘김[])을 가정에 붓고 장부에 남긴다", allow_abbrev=False)
    sub = ap.add_subparsers(dest="일", required=True)
    s = sub.add_parser("넣기", allow_abbrev=False, help="갈래 산출 파일에 한 건(또는 여럿)을 꼴을 재고 넣는다")
    s.add_argument("--파일", required=True, help="갈래 산출(_raw/원천_조립.json · 동인원천.json · 매출스트림_웹조사.json …)")
    s.add_argument("--항목", default=None, help="JSON 객체 또는 목록")
    s.add_argument("--항목파일", default=None, help="JSON 객체 또는 목록이 든 파일(긴 한글은 이쪽)")
    s.add_argument("--갈래", default=None, help="번호를 매길 갈래(기본: 파일 자리의 갈래)")
    for 이름, 도움 in (("붓기", "값을 가정에 붓고 장부를 쓴다"), ("보기", "쓰지 않고 장부 꼴로 보인다")):
        s = sub.add_parser(이름, allow_abbrev=False, help=도움)
        s.add_argument("--가정", required=(이름 == "붓기"), help="가정 JSON(보기는 없어도 된다. 그때는 --raw 의 갈래 산출만 읽는다)")
        s.add_argument("--raw", default=None, help="기본: 가정 곁 _raw")
        if 이름 == "보기":
            s.add_argument("--전부", action="store_true", help="닫힌 판단 · 값 줄을 접지 않고 다 찍는다")
        if 이름 == "붓기":
            s.add_argument("--확인", action="store_true", help="쓰지 않고 차이만")
            s.add_argument("--덮기", action="store_true", help="가정 값과 달라도 넘긴 값으로 덮는다")
    s = sub.add_parser("닫기", allow_abbrev=False, help="판단을 고르거나 값을 기각한다")
    s.add_argument("--가정", required=True)
    s.add_argument("--raw", default=None)
    s.add_argument("--번호", required=True)
    s.add_argument("--고름", default=None)
    s.add_argument("--기각", action="store_true")
    s.add_argument("--근거", required=True)
    s.add_argument("--누가", default="본선", choices=["본선", "사람"])
    s.add_argument("--사람답파일", default=None, help="--누가 사람 일 때 필수. 회차 폴더 _raw/사람답/ 아래의 사람 답 파일(「받은 시각:」 줄 · 「## 원문」 절)")
    s.add_argument("--답줄", default=None, help="사람 답 파일 `## 원문` 에서 이 판단의 답 줄 머리 표지(기본: --번호). 그 줄만으로 닫힘을 잰다")
    a = ap.parse_args(argv)
    try:
        if a.일 == "넣기":
            넣기(a.파일, _항목읽기(a), a.갈래)
            return 통과
        if a.일 == "붓기":
            return 붓기(a.가정, a.raw, a.확인, a.덮기)
        if a.일 == "보기":
            return 붓기(a.가정, a.raw, 확인=True) if a.가정 else 목록보기(a.raw or "_raw", 전부=a.전부)
        return 닫기(a.가정, a.번호, a.고름, a.기각, a.근거, a.누가, a.raw, 사람답파일=a.사람답파일, 답줄=a.답줄)
    except 멈춤 as e:
        print("멈춤: %s" % e)
        return 입력오류


if __name__ == "__main__":
    sys.exit(main())
