# -*- coding: utf-8 -*-
"""레터궤적 — 레터 쪽 값 계산(R12-2). 시장이 전제한 가정의 1년 궤적(R1c · N1 · L22 · M1), 가격 성립 · 위험 · 반대 논거 주당가치,
지렛대(값을 가장 크게 가르는 가정) · 시나리오 보간. 문장은 짓지 않는다.

회차 폴더의 `레터_주가.csv`(첫 줄들은 「#」 주석 — 출처 · 조회일, 머리 date,close …, 날짜는 20260630 또는 2026-06-30)의 날마다
그날 종가를 평가기준일의 눈으로 되굴리고(R1a `민감도.되굴림` — 예측기간 Ke 로 키우고 그사이 배당을 뺀다) 역산 축(정상 수준을 푼 표 Ⅳ 의
줄 — `레터.바닥줄`)으로 풀어 「그날 주가가 전제한 바닥」 을 낸다. 다른 가정은 평가기준일의 것 그대로다(그날의 정보로 다시 세운 평가가 아니다).

장부 키(레터 · 게이트가 같은 함수로 셈한다 — 입력은 장부의 「주가입력」 과 회차 파일을 맞댄다)
  주:종가:<날짜> · 주:되굴린:<날짜> · 주:바닥:<날짜>(역산 축의 값 — 풀이가 없으면 None) · 주:가감:<날짜>(바닥 − 기준 시나리오의 값)
  주:백:<날짜>:<구분>(그 바닥을 구분의 눈금 = 100 으로 — 3분 레터의 그림 1 · 2 와 같은 눈, `레터궤적.눈금키`)
  주:환:날 · 주:환:가격:<k> · 주:환:바닥:<k> · 주:환:백:<k>:<구분>(통독 v4 상-3 — 주가 → 그 주가가 전제한 정상 수준 환산표: 창의 끝 날 기준으로
  되굴린 가격 칸들, `환산가격들`)
  주:창:시작 · 주:창:끝(1년 창의 첫 · 끝 날 — 날짜 글) · 주:퍼즐:<고점|저점>:<날짜|종가>(창에서 가장 큰 하락 — 고점 뒤 60 거래일 안의 저점)
  주:백 · 주:바닥 · 주:되굴린 · 주:가감 은 점찍기의 날이 아니어도 주가 파일에 있는 날이면 그 자리에서 푼다(`_한날` — 모션 C 의
  정지점이 주마다의 마지막 거래일이 아닐 수 있다). 게이트가 같은 함수로 다시 푼다.

모션 C 의 정지점(`앞꺾임`): 평가기준일까지 주가 경로의 확정된 꺾임(직전 극값에서 꺾임문턱 넘게 되돌린 고점 · 저점 —
`카드_계산.꺾임찾기` 와 같은 규칙 · 같은 문턱, 시험이 맞댄다)의 가장 늦은 몇 개. 평가기준일 · 그 뒤 저점과 합쳐 정지점수를 넘지 않는다.
"""
from __future__ import annotations

import copy
import datetime
import importlib
import io
import json
import os
import re

_계산 = importlib.import_module("엔진.계산")
_민감도 = importlib.import_module("엔진.민감도")
_스키마 = importlib.import_module("엔진.스키마")

파일 = "레터_주가.csv"
창일수 = 365
퍼즐창 = 60                       # 고점 뒤 이 거래일 수 안의 저점
퍼즐문턱 = 0.30                   # 이만큼 넘게 내렸을 때만 「퍼즐」 로 연다
꺾임문턱 = 0.20                   # 모션 C 정지점 — 직전 극값에서 이만큼 넘게 되돌린 날만 꺾임(카드_계산.기본문턱 과 같은 값)
정지점수 = 4                      # 모션 C 정지점의 상한(평가기준일 · 뒤 날 포함 — 움직임 셋까지 · 연구 「단계는 둘~넷」)


def _n(x):
    try:
        if x is None or isinstance(x, bool):
            return None
        return float(x)
    except (TypeError, ValueError):
        return None


def _날글(t):
    t = ("%s" % t).strip()
    if re.match(r"^\d{8}$", t):
        return "%s-%s-%s" % (t[:4], t[4:6], t[6:])
    m = re.match(r"^(\d{4})-(\d{1,2})-(\d{1,2})", t)
    return "%04d-%02d-%02d" % (int(m.group(1)), int(m.group(2)), int(m.group(3))) if m else None


def 읽기(p):
    """CSV → {"출처": 주석 글, "줄": [[날짜, 종가] …](날짜 차례)} — 읽지 못하면 None."""
    try:
        글 = io.open(p, encoding="utf-8-sig").read()
    except Exception:                                        # noqa: BLE001
        return None
    출처, 줄, 머리 = [], [], None
    for L in 글.splitlines():
        t = L.strip()
        if not t:
            continue
        if t.startswith("#"):
            출처.append(t.lstrip("# ").strip())
            continue
        칸 = [c.strip() for c in t.split(",")]
        if 머리 is None:
            머리 = [c.lower() for c in 칸]
            continue
        try:
            날 = _날글(칸[머리.index("date")])
            v = _n(칸[머리.index("close")])
        except (ValueError, IndexError):
            continue
        if 날 and v and v > 0:
            줄.append([날, v])
    if not 줄:
        return None
    return {"출처": " · ".join(출처), "줄": sorted(줄)}


def 찾기(경로, 지정=None):
    p = 지정 or (os.path.join(os.path.dirname(os.path.abspath(경로)), 파일) if 경로 else None)
    return 읽기(p) if p and os.path.isfile(p) else None


def _날(t):
    y, m, d = t.split("-")
    return datetime.date(int(y), int(m), int(d))


def 창(주가):
    """1년 창의 줄 — 끝 날부터 365일 안."""
    줄 = (주가 or {}).get("줄") or []
    if not 줄:
        return []
    끝 = _날(줄[-1][0])
    return [x for x in 줄 if (끝 - _날(x[0])).days <= 창일수]


def 퍼즐(주가):
    """창에서 고점 → 그 뒤 퍼즐창 거래일 안의 저점 가운데 가장 큰 하락 → {"고점": [날, 종가], "저점": [날, 종가], "하락"} 또는 None(문턱 아래)."""
    줄 = 창(주가)
    낸 = None
    for i, (날, v) in enumerate(줄):
        뒤 = 줄[i + 1:i + 1 + 퍼즐창]
        if not 뒤:
            continue
        lo = min(뒤, key=lambda x: x[1])
        r = lo[1] / v - 1
        if 낸 is None or r < 낸["하락"]:
            낸 = {"고점": [날, v], "저점": list(lo), "하락": r}
    return 낸 if 낸 and -낸["하락"] >= 퍼즐문턱 else None


def 꺾임들(줄, 문턱=꺾임문턱):
    """종가 [(날, 종가)] 의 꺾임 — 직전 극값에서 문턱 넘게 되돌린 고점 · 저점(번갈아) → [{"i", "날", "종류": 고 · 저, "확정"}].
    `카드_계산.꺾임찾기` 와 같은 규칙이다(그 함수는 분수로 셈한다 — 여기는 레터가 쓰는 부동소수 종가). 확정 = 그 뒤로 문턱만큼 되돌렸다.
    끝의 극값(되돌리기 전에 줄이 끝남)은 확정 거짓으로 덧붙인다."""
    n = len(줄)
    점, 확 = [], False
    hi = lo = ext = 0
    v_ = [float(x[1]) for x in 줄]
    for i in range(1, n):
        v = v_[i]
        if not 점:
            if v > v_[hi]:
                hi = i
            if v < v_[lo]:
                lo = i
            if lo < i and v >= v_[lo] * (1 + 문턱):
                점, ext, 확 = [[lo, "저"]], i, True
            elif hi < i and v <= v_[hi] * (1 - 문턱):
                점, ext, 확 = [[hi, "고"]], i, True
            continue
        끝점 = 점[-1]
        if 끝점[1] == "저":
            if 확 and v <= v_[ext] * (1 - 문턱):
                점.append([ext, "고"])
                ext, 확 = i, True
                continue
            if v < v_[끝점[0]]:
                끝점[0], ext, 확 = i, i, False
                continue
            if v > v_[ext]:
                ext = i
            if not 확 and v_[ext] >= v_[끝점[0]] * (1 + 문턱):
                확 = True
        else:
            if 확 and v >= v_[ext] * (1 + 문턱):
                점.append([ext, "저"])
                ext, 확 = i, True
                continue
            if v > v_[끝점[0]]:
                끝점[0], ext, 확 = i, i, False
                continue
            if v < v_[ext]:
                ext = i
            if not 확 and v_[ext] <= v_[끝점[0]] * (1 - 문턱):
                확 = True
    밖 = [{"i": i, "날": 줄[i][0], "종류": k, "확정": True} for i, k in 점]
    if 밖:
        밖[-1]["확정"] = 확
        if 확 and ext != 밖[-1]["i"]:
            밖.append({"i": ext, "날": 줄[ext][0], "종류": "고" if 밖[-1]["종류"] == "저" else "저", "확정": False})
    return 밖


def 앞꺾임(주가, 기준일, 몇):
    """모션 C 의 앞 정지점 — 1년 창에서 평가기준일까지의 종가로 찾은 **확정된** 꺾임 가운데 가장 늦은 몇 개의 날(날짜 차례).
    평가기준일 앞 마지막 거래일은 뺀다(그날은 평가기준일 줄이 맡는다). 몇 이 0 이하이거나 주가가 없으면 []."""
    if 몇 <= 0:
        return []
    줄 = [x for x in 창(주가) if x[0] <= ("%s" % 기준일)[:10]]
    if len(줄) < 3:
        return []
    끝 = 줄[-1][0]
    날 = [x["날"] for x in 꺾임들(줄) if x["확정"] and x["날"] != 끝]
    return 날[-몇:]


def 점찍기(주가, 기준일):
    """그림 · 표에 싣는 날 — 주마다 마지막 거래일 + 핀(평가기준일 또는 그 앞 마지막 거래일 · 퍼즐 고점 · 저점 · 창의 끝)."""
    줄 = 창(주가)
    if not 줄:
        return [], []
    주 = {}
    for 날, _v in 줄:
        y, w, _d = _날(날).isocalendar()
        주[(y, w)] = 날
    핀 = []
    앞 = [x[0] for x in 줄 if x[0] <= 기준일]
    if 앞:
        핀.append(앞[-1])
    p = 퍼즐(주가)
    if p:
        핀 += [p["고점"][0], p["저점"][0]]
    핀.append(줄[-1][0])
    날들 = sorted(set(주.values()) | set(핀))
    return 날들, list(dict.fromkeys(핀))


def 셈(원):
    """→ {날짜: {"종가", "되굴린", "바닥", "가감"}} (원 「_궤적」 에 담는다). 역산 축이 없거나 주가 입력이 없으면 {}."""
    if "_궤적" in 원:
        return 원["_궤적"]
    import 레터 as _L                                       # noqa: PLC0415
    주가 = 원.get("주가")
    i = _L.기본역산줄(원) if 원.get("민") else None      # 정상 수준 줄, 없으면 유형 기본 축
    낸 = {}
    if 주가 and i is not None:
        가정 = 원["가정"]
        기준일 = "%s" % ((가정.get("메타") or {}).get("평가기준일") or "")
        h = _역산손잡이들(가정)[i]
        R0 = 원["R"]["기준"]
        기 = _n(원["민"]["표4"]["줄"][i].get("적용값"))
        날들, _핀 = 점찍기(주가, 기준일)
        값 = dict((d, v) for d, v in 주가["줄"])
        for d in 날들:
            v = 값[d]
            목표, _g = _L._민감도.되굴림(가정, d, v, "기준", R0)
            r = _L._민감도.역산(가정, 목표, "기준", h)
            x = _n(r.get("값")) if isinstance(r, dict) else None
            가 = _n(r.get("가감")) if isinstance(r, dict) else None
            if x is not None and h.get("방식") != "값" and 가 is None and 기 is not None:
                가 = x - 기
            낸[d] = {"종가": v, "되굴린": 목표, "바닥": x, "가감": 가 if 가 is not None else (None if x is None or 기 is None else x - 기)}
    원["_궤적"] = 낸
    return 낸


def _한날(원, d):
    """날 d 의 {"종가", "되굴린", "바닥", "가감"} — 점찍기의 날이면 셈의 것, 아니면 주가 파일의 그날 종가로 같은 셈을 하고 셈 결과에 더한다
    (모션 C 정지점처럼 주마다의 마지막 거래일이 아닌 날). 주가 파일에 없는 날 · 역산 축이 없으면 None."""
    r = 셈(원)
    if d in r:
        return r[d]
    import 레터 as _L                                       # noqa: PLC0415
    주가 = 원.get("주가")
    i = _L.기본역산줄(원) if 원.get("민") else None
    값들 = dict((x, v) for x, v in (주가 or {}).get("줄") or [])
    if i is None or d not in 값들:
        return None
    가정 = 원["가정"]
    h = _역산손잡이들(가정)[i]
    R0 = 원["R"]["기준"]
    기 = _n(원["민"]["표4"]["줄"][i].get("적용값"))
    v = 값들[d]
    목표, _g = _L._민감도.되굴림(가정, d, v, "기준", R0)
    q = _L._민감도.역산(가정, 목표, "기준", h)
    x = _n(q.get("값")) if isinstance(q, dict) else None
    가 = _n(q.get("가감")) if isinstance(q, dict) else None
    if x is not None and h.get("방식") != "값" and 가 is None and 기 is not None:
        가 = x - 기
    r[d] = {"종가": v, "되굴린": 목표, "바닥": x, "가감": 가 if 가 is not None else (None if x is None or 기 is None else x - 기)}
    return r[d]


def 백(원, x, s):
    """역산 축의 값 x → 구분 s 의 눈금 = 100(레터추정표._내 · _백 과 같은 셈 — 방식 값 · 배율 · 가산)."""
    import 레터 as _L                                       # noqa: PLC0415
    if x is None:
        return None
    i = _L.바닥줄(원)
    if i is None:                                          # 정상 수준 줄이 없는 회사(유형 기본 축)는 구분 눈금이 없다
        return None
    가정 = 원["가정"]
    기 = _n(원["민"]["표4"]["줄"][i].get("적용값"))
    축 = (가정.get("역산") or {}).get("축")
    방식 = "가산"
    if isinstance(축, dict) and ["%s" % y for y in 축.get("대상") or []] == ["%s" % y for y in 원["민"]["표4"]["줄"][i]["대상"]]:
        방식 = 축.get("방식", "가산")
    S = _n(_L._시점값(가정, "6%d6" % s, "기준"))
    T = _n(_L.키풀기(눈금키(가정, s), 원))
    if not T or (방식 != "값" and (S is None or 기 is None)):
        return None
    지수 = x if 방식 == "값" else (S * x / 기 if 방식 == "배율" else S + (x - 기))
    return 지수 / T * 100.0


환산칸수 = 10                      # 환산표의 가격 칸 수 상한(통독 v4 상-3)


def _고른걸음(폭, 칸):
    """폭을 칸 수 안팎으로 나누는 고른 걸음 — 1 · 2 · 2.5 · 5 × 10^k."""
    import math
    if 폭 <= 0:
        return 1.0
    날 = 폭 / max(칸 - 1, 1)
    k = 10 ** math.floor(math.log10(날))
    for m in (1, 2, 2.5, 5, 10):
        if m * k >= 날:
            return m * k
    return 10 * k


def 환산가격들(원):
    """통독 v4 상-3 — 주가 → 그 주가가 전제한 정상 수준 환산표의 가격 칸. 아래 끝 = 기준 주당가치와 창의 끝 날 종가 가운데 작은 값의 0.75배,
    위 끝 = 평가기준일 종가와 창의 끝 날 종가 가운데 큰 값의 1.1배. 고른 걸음(1 · 2 · 2.5 · 5 × 10^k)으로 환산칸수 안. 주가가 없으면 []."""
    import math
    import 레터 as _L                                       # noqa: PLC0415
    줄 = 창(원.get("주가"))
    if not 줄:
        return []
    가정 = 원["가정"]
    기준일 = "%s" % ((가정.get("메타") or {}).get("평가기준일") or "")
    앞 = [v for d, v in 줄 if d <= 기준일]
    기값 = _n(_L.키풀기("R:기준:2.DCF:68", 원))
    끝값 = 줄[-1][1]
    if not 기값:
        return []
    아래 = 0.75 * min(기값, 끝값)
    위 = 1.1 * max([끝값] + 앞[-1:])
    걸음 = _고른걸음(위 - 아래, 환산칸수)
    while math.ceil(위 / 걸음) - math.floor(아래 / 걸음) + 1 > 환산칸수:
        걸음 = _고른걸음(걸음 * (환산칸수 - 1) * 1.01, 환산칸수)
    a, b = math.floor(아래 / 걸음), math.ceil(위 / 걸음)
    return [걸음 * k for k in range(int(a), int(b) + 1) if 걸음 * k > 0]


def 환산셈(원):
    """→ {"날": 창의 끝 날, "줄": [{"가격", "되굴린", "바닥"}]} — 가격을 창의 끝 날의 종가로 보고 평가기준일로 되굴려(궤적과 같은 셈) 역산 축으로 푼다."""
    if "_환산" in 원:
        return 원["_환산"]
    import 레터 as _L                                       # noqa: PLC0415
    낸 = {"날": None, "줄": []}
    i = _L.기본역산줄(원) if 원.get("민") else None      # 정상 수준 줄, 없으면 유형 기본 축
    줄 = 창(원.get("주가"))
    if 줄 and i is not None:
        가정 = 원["가정"]
        h = _역산손잡이들(가정)[i]
        R0 = 원["R"]["기준"]
        d = 줄[-1][0]
        낸["날"] = d
        for v in 환산가격들(원):
            목표, _g = _L._민감도.되굴림(가정, d, v, "기준", R0)
            r = _L._민감도.역산(가정, 목표, "기준", h)
            낸["줄"].append({"가격": v, "되굴린": 목표, "바닥": _n(r.get("값")) if isinstance(r, dict) else None})
    원["_환산"] = 낸
    return 낸


def 값(부, 원):
    """장부 키 「주:…」 의 값."""
    종 = 부[0]
    주가 = 원.get("주가") or {}
    if 종 == "환":                                           # 주:환:날 · 주:환:수 · 주:환:가격:<k> · 주:환:바닥:<k> · 주:환:백:<k>:<구분>
        r = 환산셈(원)
        if 부[1] == "날":
            return r["날"]
        if 부[1] == "수":
            return float(len(r["줄"]))
        k = int(부[2])
        if k >= len(r["줄"]):
            return None
        if 부[1] == "백":
            return 백(원, r["줄"][k].get("바닥"), int(부[3]))
        return r["줄"][k].get(부[1])
    if 종 == "종가":
        return dict((d, v) for d, v in 주가.get("줄") or []).get(부[1])
    if 종 in ("되굴린", "바닥", "가감"):
        return (_한날(원, 부[1]) or {}).get(종)
    if 종 == "백":
        return 백(원, (_한날(원, 부[1]) or {}).get("바닥"), int(부[2]))
    if 종 == "창":
        줄 = 창(주가)
        if not 줄:
            return None
        d = 줄[0][0] if 부[1] == "시작" else 줄[-1][0]
        if len(부) > 2 and 부[2] == "날말":
            return 날짜말(d)
        return d
    if 종 == "날말":                                         # 주:날말:<날짜> — 「2026년 6월 22일」
        return 날짜말(부[1])
    if 종 == "퍼즐":
        p = 퍼즐(주가)
        if not p:
            return None
        if 부[1] == "하락":
            return p["하락"]
        if 부[1] == "일수":
            return float((_날(p["저점"][0]) - _날(p["고점"][0])).days)
        if 부[2] == "날말":
            return 날짜말(p[부[1]][0])
        return p[부[1]][0 if 부[2] == "날짜" else 1]
    raise KeyError("모르는 주가 키: %s" % ":".join(부))


# ══════════════════════════════════════════════════════════════════ 독자가 고른 가격

독자파일 = os.path.join("_raw", "역산_독자.json")          # 7단계 끝 「역산해 볼 가격」(역산.py 가 쌓는다)


def 독자찾기(경로, 지정=None):
    """회차 폴더의 `_raw/역산_독자.json` → {"목록": [{"주가", "날짜", "근거"}]}(입력만 — 값은 레터 · 게이트가 같은 엔진으로 다시 셈한다). 없으면 None."""
    import json as _json
    p = 지정 or (os.path.join(os.path.dirname(os.path.abspath(경로)), 독자파일) if 경로 else None)
    if not p or not os.path.isfile(p):
        return None
    try:
        d = _json.load(io.open(p, encoding="utf-8"))
    except Exception:                                        # noqa: BLE001
        return None
    목 = [dict({"주가": _n(x.get("주가")), "날짜": ("%s" % (x.get("날짜") or ""))[:10], "근거": ("%s" % (x.get("근거") or "")).strip()},
               **({"종류": "%s" % x["종류"]} if x.get("종류") else {}))
         for x in (d.get("목록") or []) if isinstance(x, dict) and _n(x.get("주가")) and _n(x.get("주가")) > 0]
    return {"목록": 목} if 목 else None


def 평단자리(목록):
    """독자 가격 목록에서 평단(A) 줄의 자리 — 종류 = 평단 인 첫 줄, 없으면 종류 없는 옛 줄 가운데 근거 글에 평단 표지가 든 첫 줄. 없으면 None."""
    import 평단역산 as _평                                    # noqa: PLC0415
    목 = list(목록 or [])
    for k, x in enumerate(목):
        if ("%s" % (x.get("종류") or "")).strip() == "평단":
            return k
    표지 = _평.설정().get("평단표지") or []
    for k, x in enumerate(목):
        if not x.get("종류") and any(t in ("%s" % (x.get("근거") or "")) for t in 표지):
            return k
    return None


def 평단셈(원):
    """레터 · 게이트의 평단 역산 묶음(`평단역산.셈` — 듀엣과 같은 함수). P = 평가기준일 종가 · A = 독자 가격 목록의 평단 줄.
    A 가 없으면 None(레터는 평단 절을 싣지 않는다)."""
    if "_평단" in 원:
        return 원["_평단"]
    import 평단역산 as _평                                    # noqa: PLC0415
    낸 = None
    목 = ((원.get("독자") or {}).get("목록")) or []
    k = 평단자리(목)
    P = _평.종가(원["가정"])
    if k is not None and P and P > 0:
        경 = 원.get("경로")
        자리 = (경 if (경 and os.path.isdir(경)) else (os.path.dirname(os.path.abspath(경)) if 경 else None))
        낸 = _평.셈(원["가정"], {"P": P, "A": _n(목[k]["주가"])}, 자리)
        낸["_독자자리"] = k
    원["_평단"] = 낸
    return 낸


def 평단값(부, 원):
    """장부 키 평:… — `평단셈` 묶음의 값.
      평:<P|A>:가격 · 평:<P|A>:<L>:값 · 평:<P|A>:<L>:내재영구영업이익 · 평:기준:<L>:<시> · 평:차:<L> · 평:차:L2영업이익 · 평:차:주주가치 ·
      평:과거:<L>:<P|A>:<칸> · 평:과거이익률:<해> · 평:집단:<L>:<P|A>:곳 · 평:둘:<j>:<i>:<놓은값|P|A> · 평:이정표:<k>:해 ·
      평:이정표:<k>:<기준|P|A>:<매출|이익률> · 평:할인율:<Rf|대안하|대안상>"""
    b = 평단셈(원)
    if b is None:
        raise KeyError("평단 묶음 없음")
    k = 부[0]
    if k in ("P", "A"):
        if 부[1] == "가격":
            return b["입력"][k]
        return b["지렛대"][k][부[1]].get(부[2])
    if k == "기준":
        return b["기준"][부[1]][부[2]]
    if k == "차":
        return b["차"].get(부[1])
    if k == "과거":
        return ((b["지렛대"][부[2]][부[1]].get("과거")) or {}).get(부[3])
    if k == "과거이익률":
        return b["과거"]["이익률"][부[1]]
    if k == "집단":
        return ((b["지렛대"][부[2]][부[1]].get("집단")) or {}).get(부[3])
    if k == "집단정보":                                 # 평:집단정보:<L>:<회사수|창|시작해|끝해> — 「100곳 가운데」 가 무엇의 분포인지
        줄 = (b.get("집단") or {}).get(부[1]) or {}
        if 부[2] in ("시작해", "끝해"):
            끝 = 줄.get("끝해")
            return float(끝[0 if 부[2] == "시작해" else 1]) if 끝 else None
        v = 줄.get(부[2])
        return None if v is None else float(v)
    if k == "둘":
        return b["곡선"][int(부[1])]["줄"][int(부[2])].get(부[3])
    if k == "이정표":
        y = b["이정표"]["해"][int(부[1])]
        if 부[2] == "해":
            return float(y)
        return ((b["이정표"].get(부[2]) or {}).get(str(y)) or {}).get(부[3])
    if k == "할인율":
        return b["할인율"].get(부[1])
    raise KeyError("모르는 평단 키: %s" % ":".join(부))


def 성립셈(원):
    """「이 가격이 성립하려면」 표의 재료(`평단역산.성립표`). 한 번 셈해 원에 둔다. 기준 주당가치가 0 이하이면 None."""
    if "_성립" not in 원:
        import 평단역산 as _평                                # noqa: PLC0415
        원["_성립"] = _평.성립표(원["가정"])
    return 원["_성립"]


def 성립값(부, 원):
    """장부 키 성립:… 의 값. 성립:기준:<칸|가격> · 성립:<i>:<가격|배수> · 성립:<i>:<칸>:<값|이익률|닿값|닿주당> · 성립:매출흔들:<폭|하|상>."""
    b = 성립셈(원)
    if b is None:
        raise KeyError("성립표 없음")
    if 부[0] in ("기준", "매출흔들"):
        return b[부[0]].get(부[1])
    x = b["줄"][int(부[0])]
    return x.get(부[1]) if len(부) == 2 else x["칸"][부[1]].get(부[2])


def 독자셈(원):
    """→ [{"주가", "날짜", "근거", "되굴린", "축": [{"이름", "대상", "값", "적용", "까닭"}]}] — 표 Ⅳ 와 같은 축(엔진 `역산축목록`)으로 같은 엔진 역산."""
    if "_독자" in 원:
        return 원["_독자"]
    import 레터 as _L                                       # noqa: PLC0415
    입 = 원.get("독자")
    낸 = []
    if 입:
        가정 = 원["가정"]
        R0 = 원["R"]["기준"]
        기준일 = ("%s" % ((가정.get("메타") or {}).get("평가기준일") or ""))[:10]
        축들 = _역산손잡이들(가정)
        for x in 입["목록"]:
            v, d = _n(x["주가"]), x.get("날짜") or 기준일
            목표 = v if (not d or d == 기준일) else _L._민감도.되굴림(가정, d, v, "기준", R0)[0]
            줄 = []
            for h in 축들:
                r = _L._민감도.역산(가정, 목표, "기준", h)
                적 = r.get("적용값") if isinstance(r, dict) and r.get("적용값") is not None else _L._민감도.적용값(가정, h, "기준", R0)
                줄.append({"이름": h["이름"], "대상": list(h["대상"]), "값": _n((r or {}).get("값")), "적용": _n(적), "까닭": (r or {}).get("까닭")})
            낸.append({"주가": v, "날짜": d, "근거": x.get("근거") or "", "되굴린": 목표, "축": 줄})
    원["_독자"] = 낸
    return 낸


def 독자값(부, 원):
    """장부 키 독:<k>:주가 · 되굴린 · 축:<i>:값 · 축:<i>:적용."""
    r = 독자셈(원)
    k = int(부[0])
    if k >= len(r):
        return None
    if 부[1] == "축":
        return r[k]["축"][int(부[2])].get(부[3])
    if 부[1] == "날말":                                     # 「2026년 8월 14일」(글 — 장부의 엔진 글)
        return 날짜말(r[k]["날짜"])
    return r[k].get(부[1])


# ── 레터궤적 에서 옮긴 값 셈(R12-2)
맞춤이름 = "목표 영업이익률"                                  # 1.3.3. 목표에 맞추려고 되푼 원가 줄을 부르는 이름(회사가 밝힌 비율이 아니다)


def 가정말(맥, 번, 줄이름=False):
    """본문에서 부르는 가정 이름. 목표 영업이익률에 맞추려고 되푼 줄(`시나리오전파.맞춤줄`)은 회사 이야기처럼 읽히지 않게 「목표 영업이익률」 로
    부른다(1.3.3). 줄이름 = 참이면 줄 이름 그대로에 「(맞춤값)」 표지만 단다(그 줄의 값을 함께 싣는 표)."""
    import 레터 as _L                                       # noqa: PLC0415
    import 시나리오전파 as _전                              # noqa: PLC0415
    if 번 == "WACC":
        return "WACC"
    이름 = 이름다듬기(_L.가정이름(번, 맥.구) or "가정 %s" % 번)
    맞 = _전.맞춤줄(getattr(맥, "가정", None)).get("%s" % 번)
    if not 맞:
        return 이름
    return "%s (맞춤값)" % 이름 if 줄이름 else 맞춤이름


def 이름묶기(맥, 이름들):
    """「DRAM 판매단가 누적 변동률 · NAND 판매단가 누적 변동률」 → 「DRAM · NAND 판매단가 누적 변동률」 — 매출 구분 이름만 다른 가정을 묶는다."""
    낸 = 이름묶음(맥, 이름들)
    return (", " if any(" · " in x for x in 낸) else " · ").join(낸)


def 이름묶음(맥, 이름들):
    """`이름묶기` 가 잇기 전의 묶음 목록(차례 그대로). 1.1.23 — 묶은 이름 안에 「 · 」 가 들어 있어(「범용 DRAM · NAND 정상 수준 …」) 이은 글을
    「 · 」 로 다시 쪼개면 가정 이름이 잘린다(목록에 「범용 DRAM」 과 「NAND 정상 수준 …」 이 따로 섰다). 목록이 필요한 곳은 이것을 쓴다."""
    구분들 = sorted({("%s" % (x.get("이름") or "")).strip() for x in (맥.구.get("매출구분") or [])} - {""}, key=len, reverse=True)
    묶음, 차례 = {}, []
    for 이름 in dict.fromkeys(이름들):
        앞 = next((g for g in 구분들 if 이름.startswith(g + " ")), None)
        열쇠 = ("", 이름[len(앞) + 1:]) if 앞 else (None, 이름)
        if 열쇠 not in 묶음:
            묶음[열쇠] = []
            차례.append(열쇠)
        if 앞:
            묶음[열쇠].append(앞)
    return ["%s%s %s" % (k[0], " · ".join(묶음[k]), k[1]) if k[0] is not None else k[1] for k in 차례]


def 이름다듬기(이름):
    """본문에서 부르는 가정 이름 — 기호 괄호(「영구성장률 (g)」)를 걷는다(제안 1절 — 기호는 표 머리 · 워크북에만)."""
    import 용어                                                # noqa: PLC0415
    for 기 in 용어.기호괄호():
        이름 = 이름.replace(" (%s)" % 기, "").replace("(%s)" % 기, "")
    return 이름


def _연도꼴(*vs):
    return all(_n(v) is not None and float(_n(v)).is_integer() and 1900 <= _n(v) <= 2200 for v in vs)


영구시점번호 = ("212", "213", "219")        # 한 값 가정 가운데 영구기간에만 닿는 칸(영구성장률 · Normalization 영업이익률 · 영구기간 ROIC) — 열 거르개 「영구」 에 든다


def _영구열ID():
    try:
        return importlib.import_module("기간축").영구ID
    except Exception:                                        # noqa: BLE001
        return "TV"


def 시나리오보간(가정, 번들, t, 바탕=None, 열=None):
    """번들의 기준 값을 t 만큼 옮긴 사본. t = −1 비관 칸, +1 낙관 칸, 0 기준, 그 밖은 열마다 선형(연도 칸은 정수). 바탕을 주면 그 위에 쓰고 세 값은 원래 가정에서 읽는다.
    한 값이라도 비면 그 칸은 그대로. 열 = 예측 이면 영구 열 밖, 영구 면 영구 열만(시점가정은 전부, `영구시점번호` 는 영구에서도)."""
    a = copy.deepcopy(바탕 if 바탕 is not None else 가정)
    끝 = {1.0: "낙관", -1.0: "비관"}.get(float(t))
    열 = None if 열 in (None, "", "전부") else 열
    if 열 not in (None, "예측", "영구"):
        raise ValueError("열 거르개는 전부 · 예측 · 영구 가운데 하나입니다: %s" % 열)
    영 = _영구열ID()

    def 든다(c):
        return 열 is None or ((c == 영) if 열 == "영구" else (c != 영))

    def 새(b, lo, hi):
        v = b + t * ((hi - b) if t >= 0 else (b - lo))
        return int(round(v)) if _연도꼴(b, lo, hi) else v
    맞 = _맞춤줄(가정, 번들, t)
    for 번 in ("%s" % x for x in 번들 if "%s" % x not in 맞):
        원벌 = (가정.get("가정") or {}).get(번)
        if isinstance(원벌, dict) and "공통" not in 원벌 and isinstance(원벌.get("기준"), dict):
            벌 = (a.get("가정") or {}).get(번)
            if not isinstance(벌, dict):
                continue
            if 끝 and isinstance(원벌.get(끝), dict):
                if 열 is None:
                    벌["기준"] = copy.deepcopy(원벌[끝])
                elif isinstance(벌.get("기준"), dict):
                    for c, v in 원벌[끝].items():
                        if 든다(c):
                            벌["기준"][c] = copy.deepcopy(v)
                continue
            if not isinstance(벌.get("기준"), dict):
                continue
            for c, b in 원벌["기준"].items():
                if not 든다(c):
                    continue
                lo, hi = (원벌.get("비관") or {}).get(c), (원벌.get("낙관") or {}).get(c)
                if all(_n(v) is not None for v in (b, lo, hi)):
                    벌["기준"][c] = 새(_n(b), _n(lo), _n(hi))
            continue
        원시 = (가정.get("시점가정") or {}).get(번)
        if isinstance(원시, dict) and "공통" not in 원시 and isinstance((a.get("시점가정") or {}).get(번), dict):
            if 열 == "예측" or (열 == "영구" and 번 not in 영구시점번호):
                continue
            if 끝 and 끝 in 원시:
                a["시점가정"][번]["기준"] = copy.deepcopy(원시[끝])
                continue
            b, lo, hi = 원시.get("기준"), 원시.get("비관"), 원시.get("낙관")
            if all(_n(v) is not None for v in (b, lo, hi)):
                a["시점가정"][번]["기준"] = 새(_n(b), _n(lo), _n(hi))
    if 맞:
        목 = 가정["관측"]["목표영업이익률"]["목표"]
        b, c = float(목["기준"]), copy.deepcopy(a)
        try:
            importlib.import_module("사전컴파일").목표이익률맞춤(c, {"기준": b + abs(float(t)) * (float(목["낙관" if t > 0 else "비관"]) - b)}, 맞, "목표우선")
        except ValueError as e:
            raise ValueError("맞춤 줄 %s 을 t=%s 로 못 맞춤: %s" % (", ".join(맞), t, e)) from e
        for r in 맞:
            for k, v in c["가정"][r]["기준"].items():
                if 든다(k) and _n(v) is not None:
                    a["가정"][r]["기준"][k] = v
    return a


def _맞춤줄(가정, 번들, t):
    """번들에 든 목표 맞춤 줄. 값 대신 목표 이익률을 옮겨 다시 맞춘다(세 목표가 없으면 빈 목록)."""
    목 = ((가정.get("관측") or {}).get("목표영업이익률") or {}).get("목표") or {}
    if not float(t) or any(_n(목.get(k)) is None for k in ("기준", "비관", "낙관")):
        return []
    return sorted(set(importlib.import_module("시나리오전파").맞춤줄(가정)) & {"%s" % x for x in 번들})


def _번차례(번들):
    return sorted(("%s" % b for b in 번들), key=lambda x: (len(x), x))


def 홀로키(시, 번들):
    return "가:홀로:%s:%s" % (시, "+".join(_번차례(번들)))


def _선언번호(이야, 키):
    return {("%s" % x).replace("A-", "").strip() for x in (이야.get(키) or []) if ("%s" % x).replace("A-", "").strip()}


def 축딸린(가정):
    """→ (축 번호 합집합, 딸린 번호 합집합) — 비관 · 낙관 시나리오 이야기의 driver · 딸린행(어느 쪽이든 driver 인 번호는 딸린에서 뺀다)."""
    이야 = 가정.get("시나리오이야기") if isinstance(가정.get("시나리오이야기"), dict) else {}
    축, 딸 = set(), set()
    for 시 in ("비관", "낙관"):
        x = 이야.get(시) if isinstance(이야.get(시), dict) else {}
        축 |= _선언번호(x, "driver")
        딸 |= _선언번호(x, "딸린행")
    return 축, 딸 - 축


def 딸림뺀(가정, 번들):
    """v27 — 홀로 귀속을 셀 번들 → (남은 번호, 뺀 딸린 번호). 번들에 축(driver)이 들면 같은 묶음의 딸린행도 함께 옮긴다(축 + 딸린 — 그대로),
    축이 없으면 딸린행 번호를 뺀다(그 줄만 따로 옮기면 「다른 가정은 기준 그대로」 가 성립하지 않는다). 차례는 그대로."""
    축, 딸 = 축딸린(가정)
    번 = ["%s" % b for b in 번들]
    if set(번) & 축:
        return 번, []
    return [b for b in 번 if b not in 딸], [b for b in 번 if b in 딸]


def 귀속문턱(가정=None):
    """레터 v27 P2 · P5 · P9 — 귀속 상대 문턱(기준 주당가치 대비 몫 · 정합설정 「귀속.상대문턱」 · 기본 0.001)."""
    import 레터 as _L                                       # noqa: PLC0415
    return _L.귀속설정()["상대문턱"]


def _변동(가정, 번):
    import 레터 as _L                                       # noqa: PLC0415
    return ("%s" % 번).isdigit() and _L._변동(가정, "%s" % 번)


def _지렛대설정():
    try:
        return (importlib.import_module("레터").설정().get("지렛대")) or {}
    except Exception:                                        # noqa: BLE001
        return {}


_대안이름 = {"베타": "Unlevered Beta", "βU": "Unlevered Beta 산정 방법", "WACC": "WACC 산정 방법", "영구": "영구기간 자본비용"}     # 1.1.19 — 「사양」 은 도구 안의 말(결론 표 · 본문에 섰다)


def 대안후보(가정, 원=None):
    """1.1.7 — 할인율 대안 사양을 지렛대 후보로(같은 잣대 — 그 사양만 바꾸고 다른 가정은 기준 그대로 둔 주당가치의 폭). → [{"묶음", "꼴", "키들", "대상"}].
      자본비용 대안(가정 「자본비용」 · 없으면 레터부록 — 부록 B 와 같은 읽기): βU 로 댄 대안은 「대안β:<βU>:주당」 · WACC 로 댄 대안은 「대안:<예측>:<영구>」
      영구기간 자본비용 판(`_raw/안정성장.json` 「영구베타.판」 — 기본 규칙 · 업종 성숙 평균 · Levered Beta 1.0 · 수렴 없음): 「파일:안정성장:영구베타:판:i:주당」
    키들의 첫째는 채택(기준 시나리오 주당가치)이다 — 폭은 채택과 대안 가운데 가장 낮은 값 ~ 가장 높은 값. 설정 「지렛대.대안사양」 이 거짓이면 빈 목록."""
    if not _지렛대설정().get("대안사양", True):
        return []
    import 자본비용옮기기 as _자본                               # noqa: PLC0415
    기 = "R:기준:2.DCF:68"
    낸 = []
    try:
        입, _출, _알 = _자본.읽기(가정, (원 or {}).get("부록"))
    except Exception:                                        # noqa: BLE001
        입 = None
    점 = []
    for x in ((입 or {}).get("대안") or []) if isinstance(입, dict) else []:
        if not isinstance(x, dict):
            continue
        if _n(x.get("βU")) is not None and _n(x.get("예측기간WACC")) is None:
            점.append(("대안β:%r:주당" % _n(x["βU"]), "βU"))
        elif _n(x.get("예측기간WACC")) is not None:
            예, 영 = _n(x["예측기간WACC"]), _n(x.get("영구기간WACC"))
            점.append(("대안:%r:%r" % (예, 예 if 영 is None else 영), "WACC"))
    if 점:
        낸.append({"묶음": "할인율 대안 사양", "꼴": "βU" if all(f == "βU" for _k, f in 점) else "WACC",
                  "키들": [기] + list(dict.fromkeys(k for k, _f in 점)), "대상": ["WACC.예측기간", "WACC.영구기간"]})
    # 할인율 절의 βU 후보 표(`βU본값.차례줄`). 채택과 다른 후보로 바꾼 주당가치. 대상 자체 회귀는 참고 줄이라 뺀다(다른 후보가 하나도 없을 때만 쓰는 값)
    순 = ((((원 or {}).get("파일") or {}).get("유사기업βU") or {}).get("본값") or {}).get("순서")
    βs = [float(x["값"]) for x in importlib.import_module("βU본값").차례줄(순) if x["값"] > 0 and x["값길"][-2] != "대상자체"] if 순 else []
    if βs:
        낸.append({"묶음": "베타 후보", "꼴": "베타", "키들": [기] + list(dict.fromkeys("대안β:%r:주당" % b for b in βs)), "대상": ["WACC.예측기간", "WACC.영구기간"]})
    판 = (((((원 or {}).get("파일") or {}).get("안정성장") or {}).get("영구베타") or {}).get("판")) or []
    키 = ["파일:안정성장:영구베타:판:%d:주당" % i for i, x in enumerate(판) if isinstance(x, dict) and _n(x.get("주당")) is not None]
    if 키:
        낸.append({"묶음": "영구기간 자본비용", "꼴": "영구", "키들": [기] + 키, "대상": ["WACC.영구기간"]})
    return 낸


def 주당폭(기, 값들):
    """가정 하나를 양 끝으로 옮길 때 주당가치가 움직인 폭(기준값을 넣은 최대 − 최소). 두 끝이 기준의 한쪽에 몰려도 기준에서 먼 끝까지 잰다.
    값을 가르는 가정 고르기 · 게이트 ⑮ · 민감도 그림의 차례가 이 함수 하나를 쓴다. 값이 없으면 0."""
    vs = [v for v in 값들 if v is not None]
    return (max(vs + [기]) - min(vs + [기])) if vs else 0.0


def 지렛대셈(가정, 구, 민, 값, 원=None):
    """「값을 가장 크게 가르는 가정」 → {"대상", "번호들", "원천"(선언 · 후보), "잣대"(시나리오 · 범위 · 대안 · 관행 · None), "하키", "상키", "폭", "가장큼",
    "표3"(민감도 표 Ⅲ 의 줄 · 없으면 None), "후보"(근거 범위 후보 — 폭 큰 차례), "선언"(1.1.7 — 선언보다 넓은 후보가 이겼을 때 그 선언)} 또는 None.
    값 = 장부 키 → 값(레터는 `맥.값`, 게이트 · 결합 민감도 · 격자는 `레터.키풀기(키, 원)`). 원 = 부록 입력 · 재료 파일(대안 사양 후보 — `대안후보`).
    장부에 적지 않는다 — 글은 `지렛대문장` 이 적는다. 이름은 `지렛대(맥)`.
    1.1.7 — 대안 사양(자본비용 대안 · 영구기간 자본비용 판)을 같은 잣대(「대안」 — 채택과 대안 가운데 가장 낮은 · 높은 주당가치의 폭)로 후보에 넣고,
    선언한 지렛대보다 폭이 큰 근거 범위 후보(선언과 무관하거나 선언의 일부만 든)가 있으면 폭 1위를 고른다(설정 「지렛대.선언보다넓으면」 = 1위 · 「선언」 이면 종전)."""
    import 레터 as _L                                       # noqa: PLC0415
    기 = _n(값("R:기준:2.DCF:68"))
    후보 = []
    for c in 대안후보(가정, 원):
        점 = []
        for k in c["키들"]:
            try:
                v = _n(값(k))
            except Exception:                                # noqa: BLE001
                v = None
            if v is not None:
                점.append((v, k))
        if 기 and len(점) >= 2 and max(점)[0] > min(점)[0]:
            후보.append({"잣대": "대안", "묶음": c["묶음"], "번호들": ["WACC"], "대상": list(c["대상"]), "하키": min(점)[1], "상키": max(점)[1],
                       "폭": 주당폭(기, [v for v, _k in 점]) / abs(기), "표3": None, "대안꼴": c["꼴"]})
    for 묶, 번들 in _L.폭포묶음(가정, 구):
        남, 뺀 = 딸림뺀(가정, 번들)                              # v27 — 축이 물고 가는 딸린행은 축 묶음의 폭에 넣지 않는다(축이 든 묶음은 그대로)
        # R9 — 뺀 딸린행도 따로 후보로 센다(인원 · 신작 매출처럼 값이 큰 딸린 가정이 순위에서 사라져 틀린 가정이 1위가 되던 것). 표시 「딸린」
        for 셀, 딸린 in ((남, False), (뺀, True)):
            if not 셀:
                continue
            하키, 상키 = 홀로키("비관", 셀), 홀로키("낙관", 셀)
            try:
                lo, hi = _n(값(하키)), _n(값(상키))
            except Exception:                                # noqa: BLE001 딸린행만 옮긴 판을 셈하지 못하면 후보에서 뺀다
                lo = hi = None
            if 기 and lo is not None and hi is not None:
                후보.append({"잣대": "시나리오", "묶음": 묶, "번호들": ["%s" % b for b in 셀], "대상": ["%s" % b for b in 셀], "하키": 하키, "상키": 상키,
                           "폭": 주당폭(기, (lo, hi)) / abs(기), "표3": None, "딸린": 딸린})
    for i, r in enumerate((민 or {}).get("표3") or []):
        lo, hi = _n(r.get("하")), _n(r.get("상"))
        if not 기 or lo is None or hi is None:
            continue
        대 = ["%s" % x for x in r.get("대상") or []]
        번 = [d for d in 대 if d.isdigit()] or (["WACC"] if 대 and all(d.startswith("WACC") for d in 대) else [])
        후보.append({"잣대": "범위" if r.get("범위") else "관행", "묶음": r.get("이름"), "번호들": 번, "대상": 대, "하키": "민:표3:%d:하" % i,
                   "상키": "민:표3:%d:상" % i, "폭": 주당폭(기, (lo, hi)) / abs(기), "표3": i})
    근 = sorted([c for c in 후보 if c["잣대"] in ("시나리오", "범위", "대안")], key=lambda c: -c["폭"])
    관 = sorted([c for c in 후보 if c["잣대"] == "관행"], key=lambda c: -c["폭"])
    N_ = 가정.get("Narrative") if isinstance(가정.get("Narrative"), dict) else {}
    틀 = N_.get("틀림") if isinstance(N_.get("틀림"), dict) else {}
    선 = list(dict.fromkeys("%s" % x for x in (틀.get("가정") or []) if "%s" % x))
    고른 = None
    if 선:
        if any(s.startswith("WACC") for s in 선):
            c = next((c for c in 근 + 관 if c["대상"] and all(d.startswith("WACC") for d in c["대상"])), None)
            고른 = dict(c, 번호들=["WACC"]) if c else {"잣대": None, "번호들": ["WACC"], "대상": ["WACC"], "하키": None, "상키": None, "폭": None, "표3": None}
        else:
            갈 = [s for s in 선 if _변동(가정, s)]
            if 갈:
                하키, 상키 = 홀로키("비관", 갈), 홀로키("낙관", 갈)
                lo, hi = _n(값(하키)), _n(값(상키))
                # 1.3.3. 시나리오에서 갈리지 않는 선언은 이름에 넣지 않는다(옮기지 않은 가정을 「바꾸면」 이라고 쓰지 않는다)
                고른 = {"잣대": "시나리오", "번호들": 갈, "대상": 갈, "하키": 하키, "상키": 상키, "표3": None,
                       "폭": (주당폭(기, (lo, hi)) / abs(기)) if (기 and lo is not None and hi is not None) else None}
            else:
                c = next((c for c in 근 + 관 if set(c["번호들"]) & set(선)), None)
                고른 = dict(c, 번호들=선) if c else {"잣대": None, "번호들": 선, "대상": 선, "하키": None, "상키": None, "폭": None, "표3": None}
        고른["원천"] = "선언"
        일위 = (_지렛대설정().get("선언보다넓으면") or "1위") == "1위"
        선판 = None
        if 일위 and 고른.get("폭") is not None and 고른.get("잣대") == "시나리오":
            # v27 — 선언한 가정을 품은 더 넓은 시나리오 묶음(같은 뜻의 가정을 매출 구분마다 묶은 것)이 더 넓으면 그 묶음이 지렛대다(선언은 그 일부).
            #   종전에는 「선언과 겹친다」 고 그 묶음을 빼고 선언과 무관한 다음 후보가 지렛대가 됐다
            갈번 = {"%s" % s for s in 선 if _변동(가정, s)}
            품 = [c for c in 근 if c["잣대"] == "시나리오" and 갈번 <= set(c["번호들"]) and set(c["번호들"]) - 갈번]
            if 품 and 품[0]["폭"] > 고른["폭"] + 1e-12:
                선판 = {k: 고른.get(k) for k in ("잣대", "번호들", "대상", "하키", "상키", "폭", "표3")}
                고른 = dict(품[0], 원천="후보", 선언=선판, 품음=True)
        # 1.3.3. 선언과 무관한 가정뿐 아니라 선언의 일부만 든 후보도 견준다(묶음 안에서 두 효과가 지워져 하나만 옮긴 폭이 더 넓을 수 있다)
        # 선언을 품은 시나리오 후보는 위에서 보았다. 같은 가정을 근거 범위 끝으로 옮긴 폭이 더 넓으면 그 후보다(게이트 ⑮ 가 같은 후보를 본다)
        넓 = [c for c in 근 if c["잣대"] != "시나리오" or not set(고른["번호들"]) <= set(c["번호들"])]
        if 일위 and 고른.get("폭") is not None and 넓 and 넓[0]["폭"] > 고른["폭"] + 1e-12:
            선판 = 선판 or {k: 고른.get(k) for k in ("잣대", "번호들", "대상", "하키", "상키", "폭", "표3")}
            고른 = dict(넓[0], 원천="후보", 선언=선판)              # 1.1.7 — 같은 잣대로 선언보다 넓은 후보(폭 1위)가 첫 장의 지렛대
        # 선언이 가정 구분 여럿에 걸치면 함께 옮긴 폭이라 하나씩 옮긴 후보와 견줄 수 없다. 하나씩 옮긴 폭 1위를 지렛대로 고르고 선언의 폭은 나란히 싣는다
        if 일위 and 근 and 고른.get("잣대") == "시나리오" and 고른["원천"] == "선언" and sum(
                1 for c in 근 if c["잣대"] == "시나리오" and set(c["번호들"]) & set(고른["번호들"])) > 1:
            고른 = dict(근[0], 원천="후보", 선언={k: 고른.get(k) for k in ("잣대", "번호들", "대상", "하키", "상키", "폭", "표3")})
    elif 근 or 관:
        고른 = dict((근 or 관)[0], 원천="후보")
    if not 고른:
        return None
    남 = [c for c in 근 if not (set(c["번호들"]) & set(고른["번호들"]))]
    고른["가장큼"] = bool(고른.get("폭") is not None and 고른.get("잣대") in ("시나리오", "범위", "대안") and 남
                     and all(고른["폭"] >= c["폭"] - 1e-12 for c in 남))
    고른["후보"] = [{k: c.get(k) for k in ("잣대", "묶음", "번호들", "대상", "하키", "상키", "폭", "표3", "대안꼴")} for c in 근]
    return 고른


def 표3손잡이(가정):
    """엔진 민감도 표 Ⅲ(손잡이 줄만 — 격자는 셈하지 않는다)을 `표다섯` 의 표3 꼴로 — 맥 없이 지렛대를 셈할 때(결합 민감도 · 민감도 격자)."""
    import importlib                                          # noqa: PLC0415
    M = importlib.import_module("엔진.민감도")
    return [{"이름": r["이름"], "폭": r["폭"], "방식": r["손잡이"].get("방식", "가산"), "대상": r["손잡이"]["대상"], "하값": r.get("하값"),
             "기준값": r["기준값"], "상값": r.get("상값"), "하": r.get("하"), "기준": r["기준"], "상": r.get("상"), "범위": r.get("범위")}
            for r in M.민감도(가정, "기준")]


def 지렛대독립(가정, 가정경로=None):
    """맥 없이 지렛대를 셈한다 — 레터 앞 단계 도구(결합 민감도 · 민감도 격자)가 레터와 같은 가정을 손잡이로 넣는다(게이트 ⑮ 가 센다).
    선언(Narrative.틀림.가정)이 시나리오가 가른 가정이고 설정이 종전(「선언」)이면 민감도 표 Ⅲ 을 셈하지 않는다(1.1.7 기본 「1위」 는 선언보다 넓은
    범위 손잡이가 있는지 보아야 하므로 늘 셈한다). 가정경로를 주면 곁의 `_raw/안정성장.json`(영구기간 자본비용 판 — 대안 후보)을 읽는다.
    → 지렛대 dict(+ 이름 · 이름들) 또는 None."""
    import importlib                                          # noqa: PLC0415
    import types                                              # noqa: PLC0415
    import 레터 as _L                                       # noqa: PLC0415
    _오, _경, 구, _축 = importlib.import_module("엔진.스키마").검증전부(가정)
    파일 = {}
    q = os.path.join(os.path.dirname(os.path.abspath(가정경로)), "_raw", "안정성장.json") if 가정경로 else None
    if q and os.path.isfile(q):
        try:
            파일["안정성장"] = json.load(io.open(q, encoding="utf-8"))
        except (OSError, ValueError):
            pass
    곁 = os.path.dirname(os.path.abspath(가정경로)) if 가정경로 else None
    βq = os.path.join(곁, _L.유사기업βU경로(곁, 가정) or "") if 곁 else None      # 할인율 절의 βU 후보 표와 같은 재료
    if βq and os.path.isfile(βq):
        try:
            파일["유사기업βU"] = json.load(io.open(βq, encoding="utf-8"))
        except (OSError, ValueError):
            pass
    원 = _L.원천만들기(가정, 표다섯=False, 파일=파일)
    원["민"] = {"표3": []}
    d = 지렛대셈(가정, 구, 원["민"], lambda k: _L.키풀기(k, 원), 원=원)
    종전 = (_지렛대설정().get("선언보다넓으면") or "1위") != "1위"
    if not (종전 and d and d.get("원천") == "선언" and d.get("잣대") == "시나리오"):
        원["민"] = {"표3": 표3손잡이(가정)}
        원.pop("_가성", None)
        d = 지렛대셈(가정, 구, 원["민"], lambda k: _L.키풀기(k, 원), 원=원)
    if d:
        맥 = types.SimpleNamespace(구=구, 가정=가정, 민=원["민"])
        d["이름"] = 지렛대이름(맥, d)
        d["이름들"] = list(dict.fromkeys([d["이름"]] + [가정말(맥, b) for b in d["번호들"] if b != "WACC" and b.isdigit()]))
        d["가정묶음"] = 지렛대묶음(맥, d)
    return d


def 지렛대이름(맥, d):
    """지렛대의 본편 이름 — 가정 번호면 가정 표의 이름(매출 구분 이름만 다른 것은 묶는다), WACC 면 「WACC」, 엔진 전용 손잡이면 민감도 표의 이름."""
    import 레터추정표 as P                                    # noqa: PLC0415
    번 = [b for b in d.get("번호들") or [] if b.isdigit()]
    if d.get("잣대") == "대안":                               # 1.1.7 — 할인율 대안 사양 · 영구기간 자본비용 판
        return _대안이름.get(d.get("대안꼴"), _대안이름["WACC"])
    if "WACC" in (d.get("번호들") or []):
        return "WACC"
    if 번:
        return 이름묶기(맥, [가정말(맥, b) for b in 번])
    if d.get("표3") is not None:
        r = 맥.민["표3"][d["표3"]]
        return 이름다듬기(P.손잡이이름({"이름": r["이름"], "대상": r["대상"], "방식": r.get("방식")}, 맥))
    return 이름다듬기(" · ".join(d.get("대상") or []))


def 지렛대묶음(맥, d):
    """지렛대 이름을 이루는 가정 이름 목록(`지렛대이름` 과 같은 갈래) — 18절 「바꿔 볼 가정」 목록처럼 하나씩 세울 때 쓴다(1.1.23)."""
    번 = [b for b in d.get("번호들") or [] if b.isdigit()]
    if d.get("잣대") != "대안" and "WACC" not in (d.get("번호들") or []) and 번:
        return 이름묶음(맥, [가정말(맥, b) for b in 번])
    return [지렛대이름(맥, d)]


# ── 레터 에서 옮긴 값 셈(R12-2)
def _레():
    return importlib.import_module("레터")


def _모(이름):
    return importlib.import_module(이름)


def 반대주당(가정, i, 원):
    """1.1.2 — 반대 논거 i(`Narrative.반대논거[i]`)가 바꾸는 가정을 그 값으로 옮긴 기준 시나리오의 주당가치."""
    캐 = 원.setdefault("_반대", {})
    if i in 캐:
        return 캐[i]
    목 = (((가정.get("Narrative") or {}).get("반대논거")) or [])
    if "%s" % i == "합":                                     # 1.1.4(D) — 논거를 함께 맞을 때(모든 바꿈을 차례로 — 같은 가정을 두 논거가 「값」 으로 바꾸면 뒤의 값)
        import 레터궤적 as _이                               # noqa: PLC0415 — 1.1.19: 결합 줄(다른 논거의 바꿈을 묶은 줄)은 빼고 더한다(겹쳐 더하지 않게)
        바꿈들 = [b for _j, x in _이.반대논거들(목) for b in 반대바꿈(x)]
    else:
        바꿈들 = 반대바꿈(목[int(i)])
    a = 가정
    for b in 바꿈들:
        a = _민감도.움직이기(a, b["손잡이"], b["x"], "기준")
    v = _계산.계산(a, "기준")["요약"]["주당가치"]
    캐[i] = v
    return v


def 위험주당(가정, i, 원):
    캐 = 원.setdefault("_위험", {})
    if i in 캐:
        return 캐[i]
    x = (((가정.get("관측") or {}).get("위험")) or [])[int(i)]
    a = 가정
    for b in 반대바꿈(x):
        a = _민감도.움직이기(a, b["손잡이"], b["x"], "기준")
    v = _계산.계산(a, "기준")["요약"]["주당가치"]
    캐[i] = v
    return v


def 대안β값(가정, β, 칸, 원):
    """βU 하나로 댄 대안 사양 — 예측기간 베타를 그 값으로, 영구기간 베타는 그 값에서 규칙으로 바꿔(`안정성장.베타놓기`) 엔진이 WACC 와 주당가치를 다시 셈한다(칸 = 예측 · 영구 · 주당)."""
    캐 = 원.setdefault("_대안β", {})
    k = round(float(β), 12)
    if k not in 캐:
        import 안정성장 as _안정                               # noqa: PLC0415
        if "_바탕W" not in 캐:
            캐["_바탕W"] = _계산.계산(copy.deepcopy(가정), "기준")["WACC"]
        a = _안정.베타놓기(copy.deepcopy(가정), k, 캐["_바탕W"])
        R = _계산.계산(a, "기준")
        캐[k] = {"예측": R["요약"]["예측기간WACC"], "영구": R["요약"]["영구기간WACC"], "주당": R["요약"]["주당가치"]}
    return 캐[k][칸]


def 바꿈배율(방, 값):
    """바꿈의 방식과 값을 엔진 손잡이의 꼴로 읽는다. 낸다: (방식, 값). 엔진의 배율은 값 × (1 + x) 다.
    「몇배」 0.8 은 0.8배, 「증감률」 -0.2 는 20% 줄임이다. 「배율」 은 둘로 쓰여 왔다. 설정 「바꿈몇배하한」(`판단경보문턱.json`) 이상이면 몇 배로, 아니면 증감률로 읽는다(1.4.0. 0.8 이 1.8배로 셈됐다)."""
    if 방 == "증감률":
        return "배율", 값
    if 방 == "몇배" or 방 == "배율" and 값 >= _경보문턱("바꿈몇배하한"):
        return "배율", 값 - 1.0
    return 방, 값


def _경보문턱(키):
    import 본선넘김 as _넘                                   # noqa: PLC0415
    return _넘._문턱(키)


def 반대바꿈(x):
    """반대 논거 한 줄 → [{"손잡이", "x"}] — {"바꿈": [{"가정": 번호 또는 손잡이 이름, "방식": 값 | 가산 | 배율 | 몇배 | 증감률, "값": x}]} (하나면 바꿈 없이 가정 · 방식 · 값)."""
    바 = x.get("바꿈") if isinstance(x.get("바꿈"), list) else [x]
    낸 = []
    for b in 바:
        if not isinstance(b, dict) or b.get("값") is None or b.get("가정") is None:
            raise _레().레터오류("반대 논거의 바꿈에 가정 · 값이 없습니다 — %s" % (json.dumps(b, ensure_ascii=False)[:80],))
        이 = ("%s" % b["가정"]).strip()
        방, 수 = 바꿈배율(b.get("방식") or "가산", float(b["값"]))
        if 이.isdigit() or 이.startswith("WACC."):
            h = {"이름": 이, "대상": [이], "방식": 방}
        else:
            h = dict(_민감도.손잡이풀기(이), 방식=방)
        if b.get("열") is not None:                           # 1.1.7 — 바꿈의 열 지정(그 열들만 — 엔진 손잡이 「열」 · 열별 가정에만 닿는다)
            if not isinstance(b["열"], list) or not b["열"] or not all(isinstance(c, str) and c.strip() for c in b["열"]):
                raise _레().레터오류("반대 논거 바꿈의 「열」 은 기간 ID 목록이다(예: [\"FY2027E\", \"FY2028E\"]) — %s" % (json.dumps(b, ensure_ascii=False)[:80],))
            h["열"] = [c.strip() for c in b["열"]]
        낸.append({"손잡이": h, "x": 수})
    return 낸


def _자리풀기(a, 자리):
    """「가정.678」 · 「구조.매출구분[번호=1].라인」 → (부모 객체, 마지막 열쇠). 중간 사전은 만든다."""
    부 = [x for x in re.split(r"\.(?![^\[]*\])", 자리) if x]
    if not 부:
        raise _레().레터오류("덧씌우기 자리가 비었습니다")
    cur = a
    for i, 조각 in enumerate(부):
        끝 = i == len(부) - 1
        m = re.match(r"^([^\[]+)\[([^=\]]+)=([^\]]+)\]$", 조각)
        if m:
            목록 = cur.get(m.group(1)) if isinstance(cur, dict) else None
            if not isinstance(목록, list):
                raise _레().레터오류("덧씌우기 자리 「%s」 — %s 가 목록이 아닙니다" % (자리, m.group(1)))
            고른 = [x for x in 목록 if isinstance(x, dict) and ("%s" % x.get(m.group(2))) == m.group(3)]
            if len(고른) != 1 or 끝:
                raise _레().레터오류("덧씌우기 자리 「%s」 — %s 로 고른 원소가 하나가 아니거나 자리가 원소에서 끝납니다" % (자리, 조각))
            cur = 고른[0]
            continue
        if not isinstance(cur, dict):
            raise _레().레터오류("덧씌우기 자리 「%s」 — %s 앞이 사전이 아닙니다" % (자리, 조각))
        if 끝:
            return cur, 조각
        cur = cur.setdefault(조각, {})
    raise _레().레터오류("덧씌우기 자리를 못 풀었습니다: %s" % 자리)


def 덧씌우기(가정, 고침들):
    """가정 JSON 에 고침을 얹은 사본 — 스키마 검증 오류가 있으면 _레().레터오류(입력의 꼴 — rc 2)."""
    a = copy.deepcopy(가정)
    for x in 고침들 or []:
        if not isinstance(x, dict) or not x.get("자리") or not (("값" in x) ^ ("더하기" in x)):
            raise _레().레터오류("덧씌우기 고침은 {\"자리\", \"값\"} 이나 {\"자리\", \"더하기\"} 로 적습니다: %s" % json.dumps(x, ensure_ascii=False)[:120])
        부모, 열쇠 = _자리풀기(a, "%s" % x["자리"])
        if "더하기" in x:
            목록 = 부모.setdefault(열쇠, [])
            if not isinstance(목록, list):
                raise _레().레터오류("덧씌우기 「더하기」 자리가 목록이 아닙니다: %s" % x["자리"])
            목록.append(copy.deepcopy(x["더하기"]))
        else:
            부모[열쇠] = copy.deepcopy(x["값"])
    if 고침들:
        오류, _경보, _구, _축 = _스키마.검증전부(a)
        if 오류:
            raise _레().레터오류("덧씌운 가정이 스키마 검증에 걸립니다 — %s" % " · ".join(오류[:3]))
    return a


def _손잡이꼴(손):
    return {"이름": 손.get("이름") or "손잡이", "대상": ["%s" % x for x in 손.get("대상") or []],
            "방식": 손.get("방식", "가산"), "폭": 손.get("폭") or 0.05}


def _가성종가(원):
    return _n(((원.get("민") or {}).get("표4") or {}).get("종가"))


def _주당(a):
    return _계산.계산(a, "기준")["요약"]["주당가치"]


def _풀값(a, 손, 목표):
    """덧씌운 가정에서 남은 차이를 손잡이 하나로 — 그 손잡이의 값(풀이가 없거나 이미 목표 이상이면 None)."""
    if not isinstance(손, dict) or 목표 is None or _주당(a) >= 목표:
        return None
    r = _민감도.역산(a, 목표, "기준", _손잡이꼴(손))
    return _n(r.get("값")) if isinstance(r, dict) else None


def _증설가정(원, i, j):
    입 = ((원.get("가성") or {}).get("증설") or [])[i]
    변형 = 입.get("변형") or [{}]
    return 덧씌우기(원["가정"], list(입.get("덧씌우기") or []) + list(변형[j].get("덧씌우기") or []))


def _조합가정(원, i, 몇째=None):
    """조합 사례 i 의 가정 — 증설(이름 · 변형) → 덧씌우기 → 손잡이를 차례로. 몇째 를 주면 손잡이를 그 앞까지만(적용값 셈)."""
    가성 = 원.get("가성") or {}
    입 = (가성.get("조합") or [])[i]
    a = 원["가정"]
    증 = 입.get("증설")
    if 증:
        이름 = 증.get("이름") if isinstance(증, dict) else 증
        j = int(증.get("변형", 0)) if isinstance(증, dict) else 0
        목록 = 가성.get("증설") or []
        k = next((n for n, x in enumerate(목록) if x.get("이름") == 이름), None)
        if k is None:
            raise _레().레터오류("가격 성립 입력 「조합[%d]」 의 증설 「%s」 가 「증설」 에 없습니다" % (i, 이름))
        a = _증설가정(원, k, j)
    a = 덧씌우기(a, 입.get("덧씌우기") or [])
    for n, 손 in enumerate(입.get("손잡이") or []):
        if 몇째 is not None and n >= 몇째:
            break
        a = _민감도.움직이기(a, _손잡이꼴(손), float(손["값"]), "기준")
    return a


def _성장값(원, 칸):
    """가:성장:<칸> — 표 Ⅳ 의 매출성장 줄(엔진 역산 · 같은 영구 계산)에서 읽는다. 칸:
      증가율  이 가격에 필요한 예측기간 매출 연평균 증가율(CAGR — 내재값)      모델    모델의 예측기간 매출 CAGR(적용값)
      가감    매출 증가율에 해마다 더한 폭(손잡이 값)                           시작매출 · 끝매출 · 모델끝매출   연환산 매출(4번 55) — 기준 열 · 마지막 예측 열
      연수    예측 열의 기간(년) 합 · 열(기준 열 ID) · 끝열(마지막 예측 열 ID)
    풀이가 없으면 None(「해당 없음」 은 표 Ⅳ 줄의 결과 · 까닭)."""
    i = _레().매출성장줄(원)
    if i is None:
        return None
    r = 원["민"]["표4"]["줄"][i]
    R = 원["R"]["기준"]
    자리 = R["기간"]["자리"]
    시작열 = 자리.get("누계") or 자리.get("FY실적.끝")
    끝 = R["요약"]["마지막예측열"]
    if 칸 == "증가율":
        return _n(r.get("내재값"))
    if 칸 == "모델":
        return _n(r.get("적용값"))
    if 칸 == "가감":
        return _n(r.get("손잡이값"))
    if 칸 == "열":
        return 시작열
    if 칸 == "끝열":
        return 끝
    if 칸 == "연수":
        속 = R["기간"]["속성"]
        return sum((속[c].get("년") or 0.0) for c in R["기간"]["열"] if (속.get(c) or {}).get("구분") == "예측")
    if 칸 == "시작매출":
        return _n(R["4.Sales"]["55"].get(시작열))
    if 칸 == "모델끝매출":
        return _n(R["4.Sales"]["55"].get(끝))
    if 칸 == "끝매출":
        a = _역산가정(원, i)
        return None if a is None else _n(_계산.계산(a, "기준")["4.Sales"]["55"].get(끝))
    raise KeyError("모르는 성장 칸: %s" % 칸)


def _능력필요(원, s, 목표):
    """매출 구분 s 의 모든 라인 생산능력(기간 평균 · 기말)을 모든 예측 열에서 같은 비율로 늘려(설비투자는 그대로) 주당가치 = 목표 가
    되는 최종 예측 연도 말 생산능력. 이미 목표 이상이거나 64배로도 못 닿으면 None."""
    가정 = 원["가정"]
    구분 = next((x for x in (가정.get("구조") or {}).get("매출구분") or [] if x.get("번호") == s), None)
    if not 구분 or 구분.get("판매량산정") != "능력" or 목표 is None:
        return None
    대상 = ["%d" % (668 + 2 * j["번호"]) for j in 구분.get("라인") or []] + ["%d" % (669 + 2 * j["번호"]) for j in 구분.get("라인") or []]
    대상 = [x for x in 대상 if x in (가정.get("가정") or {})]
    if not 대상:
        return None
    h = {"이름": "생산능력", "대상": 대상, "방식": "배율"}

    def f(x):
        return _주당(_민감도.움직이기(가정, h, x, "기준")) - 목표
    lo, hi = 0.0, 1.0
    flo = f(lo)
    if flo >= 0:
        return None
    fhi = f(hi)
    while fhi < 0 and hi < 64:
        lo, flo, hi = hi, fhi, hi * 2
        fhi = f(hi)
    if fhi < 0:
        return None
    for _ in range(100):
        mid = (lo + hi) / 2
        fm = f(mid)
        if fm < 0:
            lo = mid
        else:
            hi = mid
        if hi - lo < 1e-12:
            break
    R = 원["R"]["기준"]
    끝 = R["기간"]["자리"]["예측.끝"]
    return _n(R["4.Sales"]["1%d9" % s][끝]) * (1 + (lo + hi) / 2)


def 능력투자입력(원, s):
    """회차 입력 「능력투자」 에서 매출 구분 s 의 단가 줄 — {"구분": 이름 또는 번호, "단가": 생산능력 1단위당 투자액(가정의 금액 단위), "근거"}."""
    구분들 = (원["가정"].get("구조") or {}).get("매출구분") or []
    이름 = next((("%s" % (x.get("이름") or "")).strip() for x in 구분들 if x.get("번호") == s), "")
    for x in ((원.get("가성") or {}).get("능력투자") or []):
        if not isinstance(x, dict) or _n(x.get("단가")) is None or _n(x.get("단가")) <= 0:
            continue
        k = ("%s" % x.get("구분", "")).strip()
        if k == 이름 or k == "%d" % s:
            return x
    return None


def _능력투자가정(원, s, K):
    """매출 구분 s 에 생산능력 K(최종 예측 연도 말 — 평가기준일부터 고르게 늘린다)를 새 라인으로 더하고, 늘어난 만큼 그 기간에
    설비투자(단가 × 늘어난 생산능력)를 새 프로젝트로 넣은 가정. 프로젝트 속성은 유지 투자의 것(상각개시 · 공제대상 · 환율적용),
    자산군은 유지 기준 자산군. 라인(1~15) · 프로젝트(1~6) 번호가 모자라면 None."""
    입 = 능력투자입력(원, s)
    if 입 is None:
        return None
    a = copy.deepcopy(원["가정"])
    구 = a["구조"]
    구분 = next((x for x in 구.get("매출구분") or [] if x.get("번호") == s), None)
    쓴 = {j["번호"] for x in 구.get("매출구분") or [] for j in x.get("라인") or []}
    j = next((n for n in range(1, 16) if n not in 쓴), None)
    투 = 구.setdefault("투자", {})
    쓴p = {q["번호"] for q in 투.get("프로젝트") or []}
    q = next((n for n in range(1, 7) if n not in 쓴p), None)
    if 구분 is None or j is None or q is None:
        return None
    구분.setdefault("라인", []).append({"번호": j, "이름": "추가 생산능력"})
    속 = 투.get("유지속성") or {}
    투.setdefault("프로젝트", []).append({"번호": q, "이름": "추가 생산능력 설비", "상각개시": 속.get("상각개시", "기말"), "리드타임": 0,
                                    "공제대상": 속.get("공제대상", "예"), "환율적용": 속.get("환율적용", "예")})
    g = 투.get("유지기준자산군") or 1
    a.setdefault("표", {})["%d" % (870 + q)] = dict({"비중%d" % x["번호"]: (1.0 if x["번호"] == g else 0.0) for x in 투.get("자산군") or []},
                                                  리드타임=0)
    P = 원["R"]["기준"]["기간"]
    열 = list(P["묶음"]["예측"])
    끝 = _n(P["속성"][열[-1]]["기말"])
    단가 = _n(입["단가"])
    평, 말, 돈, 앞 = {}, {P["자리"]["기준일"]: 0.0}, {}, 0.0
    for c in 열:
        b = _n(P["속성"][c]["기말"])
        평[c] = K * (앞 + b) / 2 / 끝
        말[c] = K * b / 끝
        돈[c] = 단가 * K * (b - 앞) / 끝
        앞 = b
    a["가정"]["%d" % (668 + 2 * j)] = {"공통": 평}
    a["가정"]["%d" % (669 + 2 * j)] = {"공통": 말}
    a["가정"]["%d" % (860 + q)] = {"공통": 돈}
    return a


def _능력투자셈(원, s):
    """→ {"K": 이 가격에 닿는 추가 생산능력 또는 None, "끝기준": 채택 최종 예측 연도 말 생산능력, "한계": 1단위당 주당가치 변화} 또는 None."""
    캐 = 원.setdefault("_능력투자", {})
    if s in 캐:
        return 캐[s]
    R = 원["R"]["기준"]
    끝열 = R["기간"]["자리"]["예측.끝"]
    끝기준 = _n(((R["4.Sales"].get("1%d9" % s)) or {}).get(끝열))
    목표 = _가성종가(원)
    a0 = _능력투자가정(원, s, 0.0)
    if a0 is None or not 끝기준 or 목표 is None:
        캐[s] = None
        return None
    주0 = _주당(a0)
    K1 = 0.1 * 끝기준
    한계 = (_주당(_능력투자가정(원, s, K1)) - 주0) / K1
    낸 = {"K": None, "끝기준": 끝기준, "한계": 한계}
    if 한계 > 0:
        lo, hi = 0.0, 끝기준
        fhi = _주당(_능력투자가정(원, s, hi)) - 목표
        while fhi < 0 and hi < 64 * 끝기준:
            lo, hi = hi, hi * 2
            fhi = _주당(_능력투자가정(원, s, hi)) - 목표
        if fhi >= 0:
            for _ in range(100):
                mid = (lo + hi) / 2
                if _주당(_능력투자가정(원, s, mid)) < 목표:
                    lo = mid
                else:
                    hi = mid
                if hi - lo < 1e-9 * max(1.0, hi):
                    break
            낸["K"] = (lo + hi) / 2
    캐[s] = 낸
    return 낸


def 가성값(부, 원):
    """장부 키 「가:…」 의 값 — 같은 키는 한 번만 셈한다(원["_가성"])."""
    캐 = 원.setdefault("_가성", {})
    키 = ":".join(부)
    if 키 not in 캐:
        캐[키] = _가성셈(부, 원)
    return 캐[키]


def _가성셈(부, 원):
    가정, 목표, 종 = 원["가정"], _가성종가(원), 부[0]
    if 종 == "정상":                                         # 가:정상:<구분> — 그 구분의 정상 수준 판매단가 지수만 역산
        r = _민감도.역산(가정, 목표, "기준", {"이름": "정상 수준 판매단가 지수", "대상": ["6%s6" % 부[1]], "방식": "가산", "폭": 0.05})
        return _n(r.get("값")) if isinstance(r, dict) else None
    if 종 == "능력":                                         # 가:능력:<구분> — 필요한 최종 예측 연도 말 생산능력(설비투자 없이 — 상한)
        return _능력필요(원, int(부[1]), 목표)
    if 종 == "능력투자":                                     # 가:능력투자:<구분>[:끝 | :투자 | :단가 | :한계] — 설비투자와 짝
        s = int(부[1])
        r = _능력투자셈(원, s)
        if r is None:
            return None
        칸 = 부[2] if len(부) > 2 else "K"
        if 칸 == "단가":
            return _n(능력투자입력(원, s)["단가"])
        if 칸 == "한계":
            return r["한계"]
        if r["K"] is None:
            return None
        return {"K": r["K"], "끝": r["끝기준"] + r["K"], "투자": _n(능력투자입력(원, s)["단가"]) * r["K"]}[칸]
    if 종 == "성장":                                         # 가:성장:<칸> — 표 Ⅳ 매출성장 줄(엔진 역산 — 옛 「전사 단순 역산」 을 걷음)
        return _성장값(원, 부[1])
    if 종 == "이익률":                                       # 가:이익률:<m> — 영구기간 영업이익률을 m 으로 둔 주당가치
        m = float(부[1])
        줄 = next((x for x in ((원.get("민") or {}).get("표4") or {}).get("줄") or []
                  if x.get("대상") in (["영구이익률가감"], ["213"])), None)
        if 줄 is None:
            return None
        if 줄["대상"] == ["213"]:
            a = _민감도.움직이기(가정, {"이름": "x", "대상": ["213"], "방식": "값"}, m, "기준")
        else:
            a = _민감도.움직이기(가정, {"이름": "x", "대상": ["영구이익률가감"], "방식": "가산"},
                              m - 원["R"]["기준"]["요약"]["영구기간영업이익률"], "기준")
        return _주당(a)
    if 종 == "증설":                                         # 가:증설:<i>:<j>[:풀]
        i, j = int(부[1]), int(부[2])
        a = 원.setdefault("_증설", {}).get((i, j)) or 원["_증설"].setdefault((i, j), _증설가정(원, i, j))
        if len(부) == 3:
            return _주당(a)
        return _풀값(a, ((원.get("가성") or {}).get("증설") or [])[i].get("풀손잡이"), 목표)
    if 종 == "격자":                                         # 가:격자:값:<i>:<j> · 가:격자:세로:<i> · 가:격자:가로:<j> — 가격 위치 격자(L2 M7)
        return _모("레터궤적").격자값(부[1:], 원)
    if 종 == "지난":                                         # 가:지난:<지난 | 실적 | 이야기 | 지금> — 지난 평가와의 다리(L2 M8)
        return _모("레터궤적").지난값(부[1:], 원)
    if 종 == "조합":                                         # 가:조합:<i>[:풀 | :손:<k>]
        i = int(부[1])
        if len(부) == 2:
            return _주당(_조합가정(원, i))
        if 부[2] == "풀":
            return _풀값(_조합가정(원, i), ((원.get("가성") or {}).get("조합") or [])[i].get("풀손잡이"), 목표)
        k = int(부[3])                                      # 손잡이 k 를 얹은 뒤의 그 손잡이 값(적용값)
        손 = ((원.get("가성") or {}).get("조합") or [])[i]["손잡이"][k]
        return _n(_민감도.적용값(_조합가정(원, i, k + 1), _손잡이꼴(손), "기준"))
    if 종 == "역셀":                                         # 가:역셀:<i>:<시트 · 요약>:<줄>[:<열>] — 표 Ⅳ 줄 i 의 풀이를 건 세계의 엔진 값(R1b)
        a = _역산가정(원, int(부[1]))
        if a is None:
            return None
        캐 = 원.setdefault("_역셀", {})
        if 부[1] not in 캐:
            캐[부[1]] = _계산.계산(a, "기준")
        v = 캐[부[1]]
        for p in 부[2:]:
            v = _레()._집기(v, p)
        return v
    if 종 == "눈":                                           # 가:눈:<시> — 바닥(정상 수준)만 그 시나리오의 자리로, 다른 가정은 기준 그대로(R1b 그림 2)
        a = _시나리오바닥가정(원, 부[1])
        return None if a is None else _주당(a)
    if 종 == "폭포":                                         # 가:폭포:<시>:<k> — 시나리오 시 의 가정 묶음을 0…k 까지 기준에 얹은 주당가치(R1b · L11)
        return _주당(_폭포가정(원, 부[1], int(부[2])))
    if 종 == "홀로":                                         # 가:홀로:<시>:<번+번> — 그 가정들만 시나리오 시 의 값으로 둔 주당가치(다른 가정은 기준 · 지렛대 잣대)
        return _주당(_모("레터궤적").홀로가정(가정, 부[2].split("+"), 부[1]))
    if 종 == "홀로열":                                       # 가:홀로열:<시>:<예측 | 영구>:<번+번> — 같은 바꿈을 예측기간 열 또는 영구기간 열에만(레터 v27 P1)
        return _주당(_모("레터궤적").홀로가정(가정, 부[3].split("+"), 부[1], 열=부[2]))
    if 종 == "뒤효과":                                       # 가:뒤효과:<i>[:<시>] — 부록 G 줄 i 의 자료를 빼면(「없으면」 덧씌우기) 바뀌는 주당가치(R1b · L13)
        return _뒤효과(원, int(부[1]), 부[2] if len(부) > 2 else None)
    if 종 == "대조":                                         # 가:대조:<블록>:<이름>:<칸…> — 추정 근거표의 대조 값(레터 v27 6단계 A · `추정근거.대조풀기` — 자체검사와 같은 함수)
        return importlib.import_module("추정근거").대조풀기(부[1:], 원)
    if 종 == "무게":                                         # 가:무게:<대상+대상>:<하 | 상> — 시나리오에서 갈리지 않는 줄의 가정을 기본 폭만큼 옮긴 주당가치(`추정근거.무게풀기`)
        return importlib.import_module("추정근거").무게풀기(부[1:], 원)
    if 종 == "레버리지":                                     # 가:레버리지:<몫 | DOL | 실적DOL> — 고정비 비중 · 판매량 +10% 판 영업레버리지도 · 실적 DOL
        캐 = 원.setdefault("_레버리지", {})                  # 자체검사 ㉔ 와 같은 함수(원고가 엔진 숫자를 손으로 적지 않게)
        if "값" not in 캐:
            캐["값"] = importlib.import_module("자체검사").영업레버리지값(가정, 원["R"]["기준"])
        return _n(캐["값"].get(부[1]))
    raise KeyError("모르는 가격 성립 키: %s" % ":".join(부))


def _역산손잡이들(가정):
    """표 Ⅳ 의 줄을 낸 손잡이 — 엔진 `역산축목록` 그대로(선언 · 유형 기본 · 세 방향의 나머지). 레터가 따로 세우지 않는다."""
    return _민감도.역산축목록(가정)


def _역산가정(원, i):
    """표 Ⅳ 줄 i 의 풀이(내재값)를 건 가정 — 풀이가 없으면 None. 방식이 「값」 이면 그 값, 아니면 엔진이 낸 가감만큼."""
    줄 = (((원.get("민") or {}).get("표4") or {}).get("줄") or [])
    if i >= len(줄) or _n(줄[i].get("내재값")) is None:
        return None
    h = _역산손잡이들(원["가정"])[i]
    if [("%s" % x) for x in h["대상"]] != [("%s" % x) for x in 줄[i]["대상"]]:
        raise KeyError("표 Ⅳ 줄 %d 의 손잡이를 다시 세우지 못했다" % i)
    if _n(줄[i].get("손잡이값")) is not None:                   # 매출성장 · 목표마진: 표의 값은 결과(CAGR · 마진), 손잡이는 가감
        return _민감도.움직이기(원["가정"], dict(h, 방식="가산"), _n(줄[i]["손잡이값"]), "기준")
    if h.get("방식") == "값":
        return _민감도.움직이기(원["가정"], h, _n(줄[i]["내재값"]), "기준")
    if h.get("방식") == "배율":
        적 = _n(줄[i].get("적용값"))
        return _민감도.움직이기(원["가정"], h, (_n(줄[i]["내재값"]) / 적 - 1) if 적 else 0.0, "기준")
    return _민감도.움직이기(원["가정"], dict(h, 방식="가산"), _n(줄[i].get("가감")), "기준")


def _시나리오바닥가정(원, 시):
    """바닥(정상 수준 — 표 Ⅳ 의 정상 수준 줄이 가리키는 6s6)만 시나리오 시 의 값으로 둔 기준 가정. 바닥 줄이 없으면 None."""
    i = _레().바닥줄(원)
    if i is None:
        return None
    a = copy.deepcopy(원["가정"])
    for d in ["%s" % x for x in 원["민"]["표4"]["줄"][i]["대상"]]:
        v = _n(_레()._시점값(원["가정"], d, 시))
        if v is not None:
            _민감도._시점바꾸기(a, d, "기준", lambda _옛, v=v: v)
    return a


def _폭포가정(원, 시, k):
    """기준 가정에 시나리오 시 의 묶음 0…k 를 얹은 사본(열별 가정은 그 시나리오의 벌 통째, 한 값 가정은 그 값)."""
    a = copy.deepcopy(원["가정"])
    for _이름, 번들 in _레().폭포묶음(원["가정"])[:k + 1]:
        for 번 in 번들:
            if 번 in (a.get("가정") or {}):
                벌 = a["가정"][번]
                if isinstance(벌, dict) and 시 in 벌:
                    벌["기준"] = copy.deepcopy(벌[시])
            elif 번 in (a.get("시점가정") or {}):
                v = _레()._시점값(원["가정"], 번, 시)
                if isinstance(a["시점가정"][번], dict):
                    a["시점가정"][번]["기준"] = copy.deepcopy(v)
    return a


def _뒤효과(원, i, 시나리오=None):
    """부록 G 의 줄 i — 그 자료가 없었으면(「없으면」 덧씌우기) 그 줄이 쓰인 시나리오의 주당가치가 얼마나 다른가(있음 − 없음).
    「없으면」 이 없으면 None. 시나리오를 주지 않으면 줄의 시나리오가 하나일 때만 셈한다(둘 이상이면 None).
    시나리오를 주면(가:뒤효과:<i>:<시나리오>) 그 줄에 쓰인 시나리오마다 따로 셈한다(세 시나리오에 함께 쓰인 자료)."""
    뒤 = ((원.get("부록") or {}).get("기준일뒤자료") or [])
    if i >= len(뒤) or not isinstance(뒤[i], dict) or not 뒤[i].get("없으면"):
        return None
    시 = [("%s" % s) for s in 뒤[i].get("시나리오") or []]
    if 시나리오 is None:
        if len(시) != 1:
            return None
        시나리오 = 시[0]
    elif 시나리오 not in 시:
        return None
    a = 덧씌우기(원["가정"], 뒤[i]["없으면"])
    return 원["R"][시나리오]["요약"]["주당가치"] - _계산.계산(a, 시나리오)["요약"]["주당가치"]


# ── 레터추정표 에서 옮긴 값 셈(R12-2)
def 눈금선언(가정):
    """독자 층 눈금의 기준(통독 v4). `Narrative.독자.눈금` =
    {"이름": 「2025년 평균」, "지수": {구분 번호: 그 기간의 판매단가 지수(엔진 지수와 같은 눈)}, "근거": …} 이면 그 기간 = 100,
    없거나 {"기준": "기준기간"} 이면 엔진의 기준 기간(표 T:6s7:판매단가지수 — 옛 「2026년 2분기 = 100」) = 100. 저자가 키 하나로 되돌린다."""
    N_ = 가정.get("Narrative") if isinstance(가정.get("Narrative"), dict) else {}
    독 = N_.get("독자") if isinstance(N_.get("독자"), dict) else {}
    d = 독.get("눈금")
    if (not isinstance(d, dict) or ("%s" % (d.get("기준") or "")).strip() == "기준기간" or not ("%s" % (d.get("이름") or "")).strip()
            or not isinstance(d.get("지수"), dict)):
        return None
    return d


def 눈금키(맥, s):
    """구분 s 의 눈금 = 100 이 되는 지수의 장부 키 — 선언(N:독자:눈금:지수:s)이 있으면 그것, 없으면 기준 기간(T:6s7:판매단가지수)."""
    가정 = 맥 if isinstance(맥, dict) else 맥.가정
    d = 눈금선언(가정)
    if d and _n(d["지수"].get("%d" % s)):
        return "N:독자:눈금:지수:%d" % s
    return "T:6%d7:판매단가지수" % s


def 할인율폭자리(t):
    """엔진 민감도 표 Ⅰ(WACC × 영구성장률 · `엔진.민감도.표다섯` 「표1」)에서 「할인율 하나만 바꿀 때」 의 자리. 낸다: (기준 줄 i0, 셈이 선 열 [j …]) 또는 None.
    영구성장률은 기준(세로가감 0) 줄에 두고 할인율 열만 움직인다. 셈이 선 열이 둘 미만이면 None. 새로 셈하지 않는다. 표의 칸을 가리킬 뿐이다.
    레터 첫 화면(3분 레터 결론 표) · 듀엣 투자자 문서가 같은 자리를 읽는다."""
    if not (isinstance(t, dict) and t.get("값") and t.get("세로가감") and t.get("가로가감")):
        return None
    세 = list(t["세로가감"])
    if 0.0 not in 세:
        return None
    i0 = 세.index(0.0)
    줄 = t["값"][i0] if i0 < len(t["값"]) else []
    열 = [j for j, v in enumerate(줄) if isinstance(v, (int, float)) and not isinstance(v, bool)]
    return (i0, 열) if len(열) >= 2 else None


def 날짜말(iso):
    """「2026-06-30」 → 「2026년 6월 30일」."""
    m = re.match(r"^\s*(\d{4})-(\d{1,2})-(\d{1,2})", "%s" % (iso or ""))
    return "%d년 %d월 %d일" % (int(m.group(1)), int(m.group(2)), int(m.group(3))) if m else ("%s" % (iso or "")).strip()


import importlib


import copy


import io


import json


import os


import re


import 레터궤적


import sys


여기 = os.path.dirname(os.path.abspath(__file__))


if 여기 not in sys.path:
    sys.path.insert(0, 여기)


시나리오들 = ("비관", "기준", "낙관")


판정들 = ("Possible", "Plausible", "Probable")


판정순 = {"Possible": 1, "Plausible": 2, "Probable": 3}


갈래들 = ("shift", "change", "break")


단계들 = ("창업기", "초기 성장기", "고성장기", "성숙 성장기", "성숙기", "쇠퇴기")


덧표지들 = ("경기순환", "원자재", "금융")


Narrative키 = ("견본", "계기", "질문", "한줄", "값으로", "가격", "정체성", "구성", "우위", "그러나", "값의원천", "틀림", "다음점검", "지난평가",
              "독자", "정상수준",                           # R1b — 독자(3분 레터) · 정상수준(정상 수준의 세 방법 · 검증 범위, L7)
              "계기판", "독법",                     # R1c — 계기판 · 2막 독법(레터궤적)
              "절글", "동인", "자료",                       # 저자 덧글(아래 줄에 이어짐)
              "하강",                                       # 판가의 과거 하강(거친 바퀴 도달연도의 기간 · 깊이 잣대 — `거친바퀴._하강재료`)
              "절결론",                                     # 절 첫 줄의 결론 한 문장({절 키: 글} — `레터추정표.절첫줄넣기`)
              "반대논거", "열정의",                          # 1.1.2 요건판 4 — 시장 쪽 논거(`레터추정표.반대논거절`) · 실적 · 추정 열의 정의({항목: 글})
              "회사와쟁점",                                 # 옛 3분 레터 칸(R12-2 부터 쓰지 않음, 옛 가정 호환)
              "그림제목")                                   # 1.1.23 — 본편 그림의 주장 문장({「<절>/<그림 종류>」: 글} — `레터.그림제목넣기`). 싣고 있으면서 모르는 키로 알렸다


보유말 = {True: ("있음", "예", "보유", "보유함"), False: ("없음", "아니오", "아니요", "미보유", "보유하지 않음")}


밝히지않음 = "밝히지 않음"


밝히지않음문장 = "평가자는 이 회사 주식 보유 여부와 의뢰 관계를 밝히지 않았습니다."


이해관계기본 = {"보유": 밝히지않음, "보유내용": None, "의뢰": 밝히지않음}


def _밝히지않음(v) -> bool:
    return isinstance(v, str) and v.strip() == 밝히지않음


def 이해관계상태(이):
    """메타.이해관계 를 (보유, 의뢰) 로 읽는다. 보유 = True · False · 「밝히지 않음」, 의뢰 = 글 · 「밝히지 않음」.
    칸이 없거나 비었으면(사람이 적지 않았다) 「밝히지 않음」 이다. 보유 글을 읽을 수 없으면 ValueError."""
    이 = 이 if isinstance(이, dict) else {}
    보 = 이.get("보유")
    보 = 밝히지않음 if (보 is None or _밝히지않음(보)) else 보유읽기(보)
    의 = 이.get("의뢰")
    의 = 밝히지않음 if (not _글(의) or _밝히지않음(의)) else ("%s" % 의).strip()
    return 보, 의


def _보유꼴맞음(v) -> bool:
    try:
        보유읽기(v)
    except ValueError:
        return False
    return True


def 보유읽기(v):
    """메타.이해관계.보유 를 True · False · None(비었음 · 「밝히지 않음」) 으로 읽는다. 회차 시작 때 사람이 글(「없음」 · 「있음」)로 적어도 같은 뜻으로 읽는다.
    그 밖의 꼴은 ValueError(칸 이름은 부르는 쪽이 붙인다)."""
    if v is None or isinstance(v, bool):
        return v
    if _밝히지않음(v):
        return None
    if isinstance(v, str):
        t = v.strip()
        for 값, 말 in 보유말.items():
            if t in 말:
                return 값
    raise ValueError("true · false 또는 %s 가운데 하나로 적습니다(받은 값 %r)"
                     % (" · ".join(보유말[False][:1] + 보유말[True][:1] + (밝히지않음,)), v))


신호방향 = ("↑", "↓", "↑↓", "↕", "올림", "오름", "내림", "둘 다")      # R1b(L9) — 켜지면 주당가치가 움직이는 쪽


신호상태 = ("켜짐", "다가감", "꺼짐")


글키 = ("계기", "질문", "한줄", "값으로", "가격", "정체성", "구성", "우위", "그러나", "값의원천", "다음점검")


_자리표 = re.compile(r"\{([^{}|]+?)(?:\|([^{}|]+))?\}")


_조사짝 = (("이었다", "였다", False), ("이었고", "였고", False), ("이라는", "라는", False), ("이라고", "라고", False), ("이다", "다", False),
         ("이고", "고", False), ("이며", "며", False), ("이면", "면", False), ("으로", "로", True), ("을", "를", False), ("은", "는", False),
         ("이", "가", False), ("과", "와", False))


_온꼴유지 = ("이라는", "이라고", "이다", "이고", "이며", "이면")   # 저자가 온꼴로 쓴 서술격 조사는 그대로 둔다(줄인 꼴은 받침 있는 값 뒤에서 온꼴로 늘린다)


def 조사맞춰펴기(글, 바꿈):
    """`_자리표.sub(바꿈, 글)` 과 같되 자리표시 바로 뒤의 조사를 편 값에 맞춘다."""
    import 레터추정표 as P                                    # noqa: PLC0415
    낸, i = [], 0
    for m in _자리표.finditer(글):
        낸.append(글[i:m.start()])
        r = 바꿈(m)
        낸.append(r)
        i = m.end()
        if r == m.group(0):
            continue
        뒤 = 글[i:]
        for 있, 없, 아무 in _조사짝:
            for 옛 in (있, 없):
                if not 뒤.startswith(옛):
                    continue
                다음 = 뒤[len(옛):len(옛) + 1]
                if not 아무 and 다음 and "가" <= 다음 <= "힣":
                    continue
                if 옛 == "가" and 있 == "이" and 다음 and "가" <= 다음 <= "힣":
                    continue
                if 옛 == 있 and 있 in _온꼴유지:            # 1.1.20 — 서술격 조사의 온꼴(「{…|배}이고」)은 받침이 없어도 맞다. 줄이면 「1.63배고」 · 「147%고」
                    break
                새 = P._조(r, 있, 없)
                if 새.startswith(" "):                       # 읽는 소리 미정(WACC) — 「 값」 을 끼운 꼴은 저자 글을 그대로 둔다
                    break
                낸.append(새)
                i += len(옛)
                break
            else:
                continue
            break
    낸.append(글[i:])
    return "".join(낸)


_연산 = ("÷", "×", "−", "합", "괴리", "음", "절대", "최대", "최소", "CAGR")   # CAGR — 「{CAGR 끝키 시작키|퍼1}」(연수는 회계연도 차) · 「{CAGR 끝키 시작키 5.5|퍼1}」


def _글(x):
    return ("%s" % x).strip() if isinstance(x, str) else ""


def 입력검사(가정):
    """Narrative 키들의 꼴 → (오류, 경보). 오류면 레터가 rc 2 로 멈춘다(입력의 꼴)."""
    오류, 경보 = [], []
    N = 가정.get("Narrative")
    if N is not None:
        if not isinstance(N, dict):
            오류.append("Narrative 는 객체로 적습니다")
        else:
            for k in N:
                if k not in Narrative키 and not ("%s" % k).startswith("_"):
                    경보.append("Narrative 에 모르는 키 「%s」 (유효: %s)" % (k, " · ".join(Narrative키)))
            옛 = [("Narrative.절글.%s" % k) for k in ("업황", "경쟁") if k in (N.get("절글") or {})] + ["관측.회사.%s" % k for k in ("무엇을파나", "누가사나", "어떻게파나", "경쟁우위")
                                                                                     if k in ((가정.get("관측") or {}).get("회사") or {})]
            if 옛:
                경보.append("옛 가정 칸 %s 은 R12-3 부터 읽지 않는다(1~4절 글은 원고 md 묶음 가 · 나)" % " · ".join(옛))
            for k in 글키:
                if k in N and N[k] is not None and not isinstance(N[k], str):
                    오류.append("Narrative.%s 는 글로 적습니다" % k)
            틀 = N.get("틀림")
            if 틀 is not None and not (isinstance(틀, dict) and isinstance(틀.get("가정", []), list)):
                오류.append("Narrative.틀림 은 {\"가정\": [번호 …], \"길\": 글} 로 적습니다")
            if 틀 is not None and isinstance(틀, dict) and 틀.get("아래") is not None and not isinstance(틀.get("아래"), str):
                오류.append("Narrative.틀림.아래 는 글로 적습니다(값이 아래로 틀릴 길)")
            독 = N.get("독자")
            if 독 is not None:
                if not isinstance(독, dict):
                    오류.append("Narrative.독자 는 {\"가격말\", \"지수기준\", \"가로선\", \"지난사이클\"} 객체로 적습니다")
                else:
                    for k in ("가격말", "지수기준"):
                        if 독.get(k) is not None and not isinstance(독.get(k), str):
                            오류.append("Narrative.독자.%s 는 글로 적습니다" % k)
                    선 = 독.get("가로선")
                    if 선 is not None and not (isinstance(선, list) and all(
                            isinstance(x, dict) and _글(x.get("이름")) and (_글(x.get("키")) or (isinstance(x.get("키"), dict) and x["키"]
                                                                          and all(_글(v) for v in x["키"].values()))) for x in 선)):
                        오류.append("Narrative.독자.가로선 은 [{\"이름\", \"키\"(장부 키 — 정상 수준과 같은 지수, 또는 {구분 번호: 키})}] 로 적습니다")
                    for k in ("낱말", "제품"):                     # 통독 v3 — 3분 레터의 낱말 풀이 · 2막의 제품마다 값이 움직이는 방식
                        if 독.get(k) is not None and not (isinstance(독[k], list) and all(isinstance(x, str) for x in 독[k])):
                            오류.append("Narrative.독자.%s 는 [글 …] 로 적습니다" % k)
                    if 독.get("보조말") is not None and not (isinstance(독["보조말"], dict) and all(isinstance(v, str) for v in 독["보조말"].values())):
                        오류.append("Narrative.독자.보조말 은 {보조 시나리오 이름: 글} 로 적습니다")
                    지난 = 독.get("지난사이클")
                    if 지난 is not None and not (isinstance(지난, dict) and _글(지난.get("이름")) and _n(지난.get("낙폭")) is not None):
                        오류.append("Narrative.독자.지난사이클 은 {\"이름\", \"낙폭\"(정점에서 줄어든 비율 — 0.6 꼴), \"근거\"} 로 적습니다")
            절 = N.get("절글")
            if 절 is not None and not (isinstance(절, dict) and all(isinstance(v, list) and all(
                    isinstance(x, str) or (isinstance(x, dict) and (_글(x.get("글")) or isinstance(x.get("표"), dict))) for x in v) for v in 절.values())):
                오류.append("Narrative.절글 은 {절 키: [글 · {\"글\", \"뒤\", \"요소\"} · {\"표\": {\"머리\", \"줄\"}, \"뒤\"} …]} 로 적습니다")
            elif 절 is not None:                             # 문단마다 다는 「요소」(그 문단이 쓰는 원고 항목)의 이름
                import 레터추정표                              # noqa: PLC0415
                오류 += 레터추정표.입력검사(가정)[0]
            동 = N.get("동인")
            if 동 is not None and not (isinstance(동, dict) and all(
                    (k in ("독자", "깊이") and isinstance(v, list) and all(isinstance(x, str) for x in v)) or
                    (k == "표" and isinstance(v, list) and all(isinstance(x, dict) and _글(x.get("이름")) and (_글(x.get("낮음")) or _글(x.get("높음")))
                                                               for x in v))
                    for k, v in 동.items())):
                오류.append("Narrative.동인 은 {\"독자\": [글], \"깊이\": [글], \"표\": [{\"이름\", \"범위\", \"낮음\": 장부 키, \"높음\": 장부 키}]} 로 적습니다")
            정 = N.get("정상수준")
            if 정 is not None:
                if not isinstance(정, dict) or not isinstance(정.get("방법", []), list) or not isinstance(정.get("검증", []), list):
                    오류.append("Narrative.정상수준 은 {\"가정\", \"방법\": [{\"이름\", \"아래\", \"위\", \"가운데\"}], \"채택\", \"검증\": [{\"이름\", \"아래\", \"위\"}]} 로 적습니다")
                else:
                    for k, x in enumerate(정.get("방법") or []):
                        if not (isinstance(x, dict) and _글(x.get("이름")) and _n(x.get("아래")) is not None and _n(x.get("위")) is not None):
                            오류.append("Narrative.정상수준.방법[%d] 에 이름 · 아래 · 위(수)를 적습니다" % k)
                    for k, x in enumerate(정.get("검증") or []):
                        끝들 = [x.get(c) for c in ("아래", "위")] if isinstance(x, dict) else []
                        if not (isinstance(x, dict) and _글(x.get("이름")) and all(_n(v) is not None or (isinstance(v, dict) and _글(v.get("키"))) for v in 끝들)):
                            오류.append("Narrative.정상수준.검증[%d] 에 이름 · 아래 · 위(수 또는 {\"키\"})를 적습니다" % k)
            하 = N.get("하강")
            if 하 is not None:
                블 = 하 if isinstance(하, list) else [하]
                for k, x in enumerate(블):
                    관 = x.get("관측") if isinstance(x, dict) else None
                    if not (isinstance(x, dict) and (x.get("가정") or x.get("구분") is not None) and isinstance(관, list) and 관
                            and all(isinstance(o, dict) and _n(o.get("연수")) is not None and _n(o.get("연수")) > 0
                                    and (o.get("폭") is None or -1 < (_n(o.get("폭")) or 0) < 0) for o in 관)):
                        오류.append("Narrative.하강[%d] 은 {\"가정\": [도달 연도 번호 …], \"자\", \"출처\", \"관측\": [{\"구간\", \"연수\"(> 0), \"폭\"(−1 ~ 0 — 저점 ÷ 고점 − 1)}]} 로 적습니다" % k)
            지 = N.get("지난평가")
            if 지 is not None:
                if not isinstance(지, dict) or not _글(지.get("파일")):
                    오류.append("Narrative.지난평가 는 {\"파일\", \"날짜\", \"갈래\", \"까닭\"} 로 적습니다(파일은 회차 폴더 기준)")
                elif not _글(지.get("날짜")):
                    오류.append("Narrative.지난평가.날짜(지난 평가의 평가기준일 — 2026-03-31 꼴)를 적습니다")
                elif 지.get("갈래") is not None and 지.get("갈래") not in ("유지",) + 갈래들:
                    오류.append("Narrative.지난평가.갈래 는 유지 · %s 가운데 하나입니다" % " · ".join(갈래들))
    S = 가정.get("서사연결")
    if S is not None:
        if not isinstance(S, dict):
            오류.append("서사연결 은 {가정 번호: Narrative 한 줄} 객체로 적습니다")
        else:
            for k, v in S.items():
                if not (("%s" % k).isdigit() or k == "WACC"):
                    오류.append("서사연결 의 키 「%s」 — 가정 번호나 WACC 로 적습니다" % k)
                if not (isinstance(v, str) or (isinstance(v, dict) and isinstance(v.get("문장"), str))):
                    오류.append("서사연결.%s — 글 하나 또는 {\"문장\", \"열\"} 로 적습니다" % k)
                elif isinstance(v, dict) and v.get("열") is not None and not isinstance(v.get("열"), list):
                    오류.append("서사연결.%s.열 은 기간 ID 목록입니다" % k)
    G = 가정.get("신호")
    if G is not None:
        if not isinstance(G, list):
            오류.append("신호 는 목록으로 적습니다")
            G = []
        G = [x for x in G if not (isinstance(x, dict) and not _글(x.get("신호")) and x.get("갈래") is None)]   # 템플릿의 빈 줄
        if isinstance(G, list):
            for i, x in enumerate(G):
                if not isinstance(x, dict) or not _글(x.get("신호")):
                    오류.append("신호[%d] 에 「신호」 글이 없습니다" % i)
                    continue
                if x.get("갈래") not in 갈래들:
                    오류.append("신호[%d].갈래 는 %s 가운데 하나입니다" % (i, " · ".join(갈래들)))
                if not isinstance(x.get("가정", []), list):
                    오류.append("신호[%d].가정 은 가정 번호 목록입니다" % i)
                elif not x.get("가정") and not _글(x.get("고칠가정")):
                    경보.append("신호[%d] 에 고칠 가정(「가정」 번호 목록 또는 「고칠가정」 글)이 없습니다" % i)
                if x.get("시나리오") not in (None,) + 시나리오들:
                    오류.append("신호[%d].시나리오 는 비관 · 기준 · 낙관 가운데 하나입니다" % i)
                if not _글(x.get("문턱")):
                    경보.append("신호[%d] 의 「%s」 가 비었습니다" % (i, "문턱"))
                if x.get("방향") is not None and x.get("방향") not in 신호방향:
                    오류.append("신호[%d].방향 은 %s 가운데 하나입니다(켜지면 주당가치가 움직이는 쪽)" % (i, " · ".join(신호방향)))
                if x.get("상태") is not None and x.get("상태") not in 신호상태:
                    오류.append("신호[%d].상태 는 %s 가운데 하나입니다" % (i, " · ".join(신호상태)))
                if x.get("지금") is not None and not isinstance(x.get("지금"), str):
                    오류.append("신호[%d].지금 은 글로 적습니다(평가기준일 뒤의 상태 — 날짜와 함께)" % i)
                if x.get("요약") is not None and not isinstance(x.get("요약"), bool):
                    오류.append("신호[%d].요약 은 true · false 로 적습니다(3분 레터의 신호등에 싣는다)" % i)
    P = 가정.get("3P")
    if P is not None:
        if not isinstance(P, dict):
            오류.append("3P 는 {\"시나리오\": …, \"가정\": …} 객체로 적습니다")
        else:
            for s, x in (P.get("시나리오") or {}).items():
                if isinstance(x, dict) and x.get("판정") is None:
                    continue                                 # 템플릿의 빈 칸 — 채우면 본다
                if s not in 시나리오들 or not isinstance(x, dict) or x.get("판정") not in 판정들:
                    오류.append("3P.시나리오.%s — 판정은 %s 가운데 하나입니다" % (s, " · ".join(판정들)))
                    continue
                if s == "기준" and x["판정"] != "Probable":
                    오류.append("3P.시나리오.기준 — 기준 시나리오는 Probable 이어야 합니다(지금 %s)" % x["판정"])
                if s != "기준" and 판정순[x["판정"]] < 판정순["Plausible"]:
                    오류.append("3P.시나리오.%s — 비관 · 낙관은 Plausible 이상만 싣습니다(지금 %s)" % (s, x["판정"]))
            for k, x in (P.get("가정") or {}).items():
                if isinstance(x, dict) and x.get("판정") is None:
                    continue
                if not ("%s" % k).isdigit() or not isinstance(x, dict) or x.get("판정") not in 판정들:
                    오류.append("3P.가정.%s — {\"판정\": Possible · Plausible · Probable, \"근거\"} 로 적습니다" % k)
    M = 가정.get("메타") or {}
    이 = M.get("이해관계")
    if 이 is not None and not (isinstance(이, dict) and _보유꼴맞음(이.get("보유"))):
        오류.append("메타.이해관계 는 {\"보유\": true · false, \"보유내용\", \"의뢰\"} 로 적습니다")
    생 = M.get("생애주기")
    if 생 is not None and not (isinstance(생, dict) and 생.get("단계") is None):
        if not isinstance(생, dict) or 생.get("단계") not in 단계들:
            오류.append("메타.생애주기.단계 는 %s 가운데 하나입니다" % " · ".join(단계들))
        else:
            덧 = 생.get("덧표지") or []
            if not isinstance(덧, list) or any(x not in 덧표지들 for x in 덧):
                오류.append("메타.생애주기.덧표지 는 %s 의 목록입니다" % " · ".join(덧표지들))
            elif any(x in ("경기순환", "원자재") for x in 덧) and not _글(생.get("가격변수")):
                오류.append("메타.생애주기 — 경기순환 · 원자재 기업은 「가격변수」(정상 수준을 보는 가격)를 적습니다")
    return 오류, 경보


def _키꼴(맥, 키):
    import 레터 as _L                                       # noqa: PLC0415
    부 = 키.split(":")
    if 부[0] in ("A", "S") and len(부) > 1 and 부[1].isdigit():
        return _L.가정꼴(부[1], 맥.구)
    return None


_어림꼴 = {"금액": "어림금액", "주당": "어림주당"}


_답칸이름 = (("매출구분", "매출 구분", "Q1"), ("해자", "해자", "Q3"), ("사이클", "사이클", "Q4"))


def _답적용표(맥):
    """{사람답 칸: {"씀", "누가", "카드"}}: 그 칸을 입력으로 읽은 판단 규칙의 적용 상태(`판단모형.답적용` · 질문 화면 · 듀엣과
    같은 출처 · 판단 기록 `_raw/판단모형장부.json`)가 값에 썼으면 씀. 이 가정의 판단 기록이 없거나 투자자 질문 답 칸이 없으면 None. 한 레터에서 한 번만 센다."""
    원 = getattr(맥, "원", None)
    if isinstance(원, dict) and "_답적용" in 원:
        return 원["_답적용"]
    낸 = None
    try:
        import 판단모형 as _판모                              # noqa: PLC0415
        import 닫힘판정 as _닫                                # noqa: PLC0415
        사답 = ((맥.가정.get("판단모형") or {}).get("사람답")) if isinstance(맥.가정.get("판단모형"), dict) else None
        if isinstance(사답, dict) and 사답 and getattr(맥, "경로", None):
            경 = 맥.경로 if os.path.isdir(맥.경로) else os.path.dirname(os.path.abspath(맥.경로))
            표 = {}
            for 칸, _이, _q in _답칸이름:
                if not isinstance(사답.get(칸), dict):
                    continue
                적 = _판모.답적용(맥.경로, 칸)
                if not 적["기록"]:
                    표 = None                                # 이 가정의 판단 기록이 없다: 글을 고치지 않는다(옛 동작)
                    break
                근 = 사답[칸].get("근거")
                누 = (_닫.답한이(os.path.join(경, "%s" % 근), _닫.질문번호(칸)) if 근 else None)
                표[칸] = {"씀": 적["씀"], "누가": "AI 대리 답" if 누 == _닫.대리표지 else "사람 답",
                         "카드": [r for r, _n2, _m in 적["줄"]]}
            낸 = 표
    except Exception as e:                                   # noqa: BLE001
        if hasattr(맥, "알림"):
            맥.알림.append("투자자 질문 답의 적용 상태를 읽지 못했다(%s: %s)" % (type(e).__name__, e))
        낸 = None
    if isinstance(원, dict):
        원["_답적용"] = 낸
    return 낸


def _원고근거대장(맥):
    """레터 원고 묶음(`_raw/레터원고/*.json`)의 근거대장 가운데 투자자 질문 답 파일과 가정 근거 칸을 함께 출처로 든 문장
    → [(문장 머리, [사람답 칸], [가정 번호])]."""
    원 = getattr(맥, "원", None)
    if isinstance(원, dict) and "_원고답대장" in 원:
        return 원["_원고답대장"]
    낸 = []
    try:
        경 = 맥.경로 if os.path.isdir(맥.경로) else os.path.dirname(os.path.abspath(맥.경로))
        import glob as _glob                                 # noqa: PLC0415
        for p in sorted(_glob.glob(os.path.join(경, "_raw", "레터원고", "*.json"))):
            d = json.load(io.open(p, encoding="utf-8"))
            for x in (d.get("근거대장") or []) if isinstance(d, dict) else []:
                if not isinstance(x, dict) or "_raw/사람답/" not in "%s" % x.get("출처"):
                    continue
                q = set(re.findall(r"(?<![A-Za-z0-9])Q([1-4])(?!\d)", "%s %s" % (x.get("출처") or "", x.get("사실") or "")))
                칸 = [k for k, _이, n in _답칸이름 if n[1:] in q]
                번 = re.findall(r"근거\s?([0-9]{1,4}[a-z]?\d*)", "%s" % x.get("출처"))      # 답과 함께 든 가정 근거 칸(그 칸이 답을 읽는 규칙을 들면 이어진다)
                if 칸 and 번 and _글(x.get("문장")):
                    낸.append(("%s" % x["문장"], 칸, 번))
    except Exception:                                        # noqa: BLE001
        낸 = []
    if isinstance(원, dict):
        원["_원고답대장"] = 낸
    return 낸


def _답적용문장(표, 칸들, 원문장, 끝=True):
    """원문장 하나를 장부 적용 상태대로 고친다. 그 답을 읽는 규칙이 값을 정하지 않았으면 원문장을 버리고 「… 답은 이번 값에 반영되지 않았습니다」 만,
    값을 정했으면 원문장 그대로(누가 답했는지는 부록 E 표가 싣는다)."""
    칸들 = [k for k in 칸들 if k in 표]
    if not 칸들 or any(표[k]["씀"] for k in 칸들):
        return 원문장
    이름 = " · ".join(이 for k, 이, _q in _답칸이름 if k in 칸들)
    누글 = "AI 대리 답" if "AI 대리 답" in {표[k]["누가"] for k in 칸들} else "사람 답"
    return "%s 답(%s)은 이번 값에 반영되지 않았습니다%s" % (이름, 누글, "." if 끝 else "")


def _근거답칸(맥, 번호):
    """가정 근거 칸 하나(`근거.<번호>`)가 이름을 든 판단 규칙 가운데 투자자 질문 답을 읽는 규칙이 읽는 답 칸들."""
    근 = json.dumps(((맥.가정.get("근거") or {}).get("%s" % 번호)), ensure_ascii=False)
    if not 근 or 근 == "null":
        return set()
    try:
        import 판단모형 as _판모                              # noqa: PLC0415
        카들 = _판모.규칙표읽기()[0]["카드"]
    except Exception:                                        # noqa: BLE001
        return set()
    return {k for c in 카들 if c.get("번호") and re.search(r"(?<![A-Za-z0-9-])%s(?![A-Za-z0-9-])" % re.escape(c["번호"]), 근)
            for k, _이, _q in _답칸이름
            if any(("%s" % y).startswith("판단모형.사람답.") and k in ("%s" % y) for y in c.get("입력") or [])}


def 답적용고침(맥, 글, 자리):
    """저자 글이 투자자 질문 답(Q1 · Q3 · Q4)을 까닭으로 들 때 장부의 적용 상태와 답한 이를 읽어 문장 꼴을 가른다(`_답적용문장`).
    잇는 길: 서사연결.<번호> 는 그 가정의 근거 칸이 답을 읽는 규칙 번호를 들 때, 그 밖의 원고 글은 원고 근거대장이 그 문장의 출처로
    답 파일과 함께 그런 근거 칸을 들 때. 평가자가 설계도에 정한 값의 까닭 글(규칙을 들지 않는 근거)은 그대로 둔다.
    장부나 답 칸이 없으면 글 그대로."""
    if not 글 or not hasattr(맥, "가정"):
        return 글
    표 = _답적용표(맥)
    if not 표:
        return 글
    m = re.match(r"서사연결\.(.+)$", "%s" % 자리)
    if m:
        칸들 = sorted(_근거답칸(맥, m.group(1)))
        return _답적용문장(표, 칸들, 글, 끝=글.rstrip().endswith(".")) if 칸들 else 글
    for 머리, 답칸, 번들 in _원고근거대장(맥):
        i = 글.find(머리)
        if i < 0:
            continue
        닿 = set().union(*[_근거답칸(맥, n) for n in 번들])
        칸들 = [k for k in 답칸 if k in 닿]                     # 그 답을 읽는 규칙을 근거 칸이 들 때만(설계도에서 평가자가 정한 값의 까닭 글은 그대로)
        if not 칸들:
            continue
        끝m = re.compile(r"[.?!](?=\s|$)").search(글, i + len(머리))
        j = 끝m.end() if 끝m else len(글)
        글 = 글[:i] + _답적용문장(표, 칸들, 글[i:j]) + 글[j:]
    return 글


def 펴기(맥, 글, 자리, 어림=False, 부록=False):
    """저자 글의 「{키|꼴}」 을 장부에 적으며 편다 → 실을 글(검수에 걸리면 빈 글 — 원고글이 알린다).
    어림 = True(3분 레터 — R1b · L16) 면 금액 · 주당 꼴을 반올림 꼴(어림금액 · 어림주당)로 찍는다. 저자의 말은 그대로다.
    부록 = True 면 부록의 규칙으로 잰다(부록 A 의 독자근거가 자리표시를 펴지 않고 찍던 결함).
    투자자 질문 답을 까닭으로 드는 문장은 장부의 적용 상태대로 꼴을 가른다(`답적용고침`)."""
    글 = _글(글)
    if not 글:
        return ""
    글 = 답적용고침(맥, 글, 자리)

    def 바꿈(m):
        안, 꼴 = m.group(1).strip(), (m.group(2) or "").strip()
        if not 꼴 and "·" in 안 and ":" not in 안.rsplit("·", 1)[1] and " " not in 안.rsplit("·", 1)[1].strip():
            안, 꼴 = 안.rsplit("·", 1)[0].strip(), 안.rsplit("·", 1)[1].strip()      # 1.1.2(Q31) — 「{키·꼴}」 도 「{키|꼴}」 로 읽는다(원고 두 회차가 이 꼴로 썼다)
        부 = 안.split()
        if 안.startswith("절:") and 맥.절.get(안[2:]):          # 통독 v3 상-10 — 「{절:역산}」 → 「17절」(막이면 「5막」 — 번호를 손으로 적지 않는다)
            import 레터추정표 as P                                # noqa: PLC0415
            return P.곳(맥, 맥.절[안[2:]])
        if 안.startswith("눈금:") and 안[3:].strip().isdigit():   # 가격 변수의 기준 이름(「2025년 평균」)
            import 레터추정표 as P                                # noqa: PLC0415
            s = int(안[3:].strip())
            x = next((y for y in 맥.구.get("매출구분") or [] if y.get("번호") == s), {})
            return P.눈금이름(맥, x)
        try:
            if 부 and 부[0] == "백" and len(부) == 3 and 부[1].isdigit():   # 「{백 3 키|수0}」 — 지수 ÷ 기준 × 100
                import 레터추정표 as P                            # noqa: PLC0415
                return 맥.식(["×", ["÷", 표4키(부[2], 표4줄들(getattr(맥, "민", None))), 레터궤적.눈금키(맥, int(부[1]))], 100], 꼴 or "수0")
            if 꼴 == "글" and 부 and len(부) == 1:              # 레터 v27 6단계 — 엔진이 낸 글(대조 판정 「안 · 밖」 따위)은 장부에 글로 적는다
                return 맥.엔진글(표4키(안, 표4줄들(getattr(맥, "민", None)))) or "—"
            if 부 and 부[0] in _연산:
                날식 = 식만들기(부)                              # 1.1.19 — 연산을 겹쳐 쓴다(「{÷ 음 A B}」)
                식 = 식키바꿈(날식, 표4줄들(getattr(맥, "민", None)))
                _표4이름맞대기(맥, 글, m, 식, 자리, 막음)
                꼴 = 꼴 or "지수2"
                f = _어림꼴.get(꼴, 꼴) if 어림 else 꼴
                g = 맥.식(식, f)
                if 식 != 날식:                                  # 줄 이름 키 — 원고에 적힌 꼴(이름 키)로도 장부에 적는다(교열이 원고의 자리표시를 장부로 편다)
                    _별칭적기(맥, "식:" + json.dumps(날식, ensure_ascii=False), 식, f, g)
                _배알림(맥, lambda: 맥.식값(식), f, 자리, m)
                return g
            키 = 표4키(안, 표4줄들(getattr(맥, "민", None)))
            _표4이름맞대기(맥, 글, m, [키], 자리, 막음)
            꼴 = 꼴 or _키꼴(맥, 키) or "지수2"
            f = _어림꼴.get(꼴, 꼴) if 어림 else 꼴
            g = 맥.수(키, f)
            if 키 != 안:
                _별칭적기(맥, 안, ["합", 키], f, g)
            _연도알림(맥, 키, f, 자리, m)
            _배알림(맥, lambda: 맥.값(키), f, 자리, m)
            return g
        except Exception as e:                               # noqa: BLE001
            맥.알림.append("저자 글의 장부 키를 못 폈다(%s) — 「%s」: %s" % (자리, m.group(0), e))
            return m.group(0)
    막음 = []
    편 = 판정비문고침(조사맞춰펴기(글, 바꿈))
    if 막음:                                                 # 1.1.19 — 표 Ⅳ 줄을 자리 번호로 불렀는데 문장의 가정 이름이 다른 줄이다(다른 가정의 값이 실린다)
        for x in 막음:
            맥.알림.append("원고를 싣지 않았다(%s) — %s" % (자리, x))
        return ""
    return 맥.원고글(편, 자리, 부록=부록)


_판정비문 = re.compile(r"범위\s*(—|정의 다름)에\s*있(습니다|고|으며|어|는)")


_판정끝말 = {"습니다": "않았습니다", "고": "않았고", "으며": "않았으며", "어": "않아", "는": "않은"}


def 판정비문고침(글):
    """1.1.21 — 원고 「… 그 실적 범위 {…:판정끝|글}에 있습니다」 를 펼 때 판정이 「안 · 밖」 이 아니면(「—」 실적이 한 점 · 「정의 다름」) 그 글자가 문장에 끼어
    비문이 된다(「범위 —에 있습니다」 · 「범위 정의 다름에 있습니다」). 판정하지 않았다는 사실 문장으로 바꾼다 — 숫자는 건드리지 않는다."""
    def 바(m):
        끝 = _판정끝말[m.group(2)]
        return ("범위와 견주지 %s" % 끝) if m.group(1) == "—" else ("범위와 정의가 달라 견주지 %s" % 끝)
    return _판정비문.sub(바, 글 or "")


_항수 = {"÷": 2, "−": 2, "괴리": 2, "음": 1, "절대": 1}       # 나머지 연산(× · 합 · 최대 · 최소 · CAGR)은 남은 항을 모두 받는다


def _항(x):
    return _n(x) if _n(x) is not None and not re.match(r"^[A-Za-z가-힣]", x) else x


def 식만들기(부):
    """자리표시의 낱말들 → 식. 앞에 연산을 둔 꼴(폴란드 꼴)이라 겹쳐 쓸 수 있다 — 「÷ 음 A B」 → [÷, [음, A], B].
    항 수가 정해진 연산(÷ · − · 괴리 = 둘, 음 · 절대 = 하나)은 그만큼만 받고, 나머지 연산은 남은 항을 모두 받는다(그래서 겹친 식 안에서는 끝에 둔다).
    겹치지 않은 옛 꼴(「÷ A B」 · 「합 A B C」 · 「CAGR A B 5.5」)은 종전과 같은 평평한 식이다. 남는 항이 있으면 종전처럼 평평하게 읽는다."""
    def 읽(i):
        op = 부[i]
        i += 1
        n = _항수.get(op)
        항 = []
        while i < len(부) and (n is None or len(항) < n):
            if 부[i] in _연산:
                sub, i = 읽(i)
                항.append(sub)
            else:
                항.append(_항(부[i]))
                i += 1
        if n is not None and len(항) < n:
            raise ValueError("연산 「%s」 의 항이 %d개다(%d개를 받는다)" % (op, len(항), n))
        return [op] + 항, i
    식, i = 읽(0)
    if i != len(부):
        return [부[0]] + [_항(x) for x in 부[1:]]
    return 식


_표4대상키 = re.compile(r"^(민:표4:|가:역셀:)대상:([^:]+)(:.*)?$")


_표4번호키 = re.compile(r"^민:표4:줄:(\d+):(?:내재값|적용값)$")    # 그 줄 가정의 값 칸만(닿는끝 · 내재영구이익률 같은 딸린 칸은 다른 이름을 말한다)


def 표4줄들(민):
    return (((민 or {}).get("표4") or {}).get("줄") or []) if isinstance(민, dict) else []


def 표4대상(줄들, 대상글):
    """표 Ⅳ 의 줄 가운데 대상(가정 번호 · 엔진 손잡이 대상)이 「a+b」 와 같은 줄 → i 또는 None(차례는 보지 않는다)."""
    원 = sorted(x.strip() for x in ("%s" % 대상글).split("+") if x.strip())
    맞 = [i for i, r in enumerate(줄들) if sorted("%s" % x for x in ((r or {}).get("대상") or [])) == 원]
    return 맞[0] if len(맞) == 1 else None


def 표4키(키, 줄들):
    """1.1.19 — 표 Ⅳ 의 줄을 가정 이름(대상)으로 부르는 키 → 지금 표의 줄 번호 키. 줄 차례는 판마다 바뀐다(같은 번호에 다른 가정의 값이 실렸다).
      「민:표4:대상:<a+b>:<칸>」 → 「민:표4:줄:<i>:<칸>」 · 「가:역셀:대상:<a+b>:<시트>:<줄>[:<열>]」 → 「가:역셀:<i>:…」. 이름 키가 아니면 그대로."""
    m = _표4대상키.match(키) if isinstance(키, str) else None
    if not m:
        return 키
    i = 표4대상(줄들, m.group(2))
    if i is None:
        raise KeyError("표 Ⅳ 에 대상 「%s」 인 줄이 없다(있는 줄: %s)" % (
            m.group(2), " · ".join("+".join("%s" % x for x in (r.get("대상") or [])) for r in 줄들) or "없음"))
    return ("민:표4:줄:%d%s" if m.group(1) == "민:표4:" else "가:역셀:%d%s") % (i, m.group(3) or "")


def 식키바꿈(식, 줄들):
    """식 안의 표 Ⅳ 이름 키를 줄 번호 키로(겹친 식까지)."""
    return [식[0]] + [식키바꿈(x, 줄들) if isinstance(x, list) else 표4키(x, 줄들) for x in 식[1:]]


def _식키들(식):
    for x in 식:
        if isinstance(x, list):
            yield from _식키들(x)
        elif isinstance(x, str):
            yield x


def 표4이름들(r, 맥=None):
    """표 Ⅳ 줄의 이름 — 엔진 손잡이 이름 · 레터가 찍는 이름 · 괄호 안 영문 약어(「WACC」 · 「RONIC」). 괄호 덧말은 뗀다."""
    낸 = []
    바탕 = ["%s" % (r.get("이름") or "")]
    if 맥 is not None:
        try:
            import 레터추정표 as P                              # noqa: PLC0415
            바탕.append(P.손잡이이름({"이름": r.get("이름"), "대상": r.get("대상")}, 맥))
        except Exception:                                    # noqa: BLE001
            pass
    for b in 바탕:
        for 괄 in re.findall(r"\(([^()]*)\)", b):
            if re.fullmatch(r"[A-Za-z][A-Za-z ]{2,}", 괄.strip()):
                낸.append(괄.strip())
        t = re.sub(r"\s*\([^()]*\)", "", b).strip()
        if len(t) >= 2:
            낸.append(t)
    return list(dict.fromkeys(낸))


_문장끝식 = re.compile(r"[.?!](?=\s|$)|\n")


def _앞마디(글, a):
    """글[a:] 의 자리표시 바로 앞 마디 — 같은 문장 안에서 앞 자리표시의 끝(없으면 문장 머리)부터 a 까지(자리표시 안의 「2.DCF」 를 문장 끝으로 읽지 않는다).
    「A로 풀면 {x}, B로 풀면 {y}」 처럼 한 문장에 여러 줄을 부르면 마디마다 제 이름을 말한다 — 문장 통째로 보면 다른 마디의 이름이 섞인다."""
    가린 = _자리표.sub(lambda x: " " * len(x.group(0)), 글)
    앞 = max([x.end() for x in _문장끝식.finditer(가린, 0, a)] + [x.end() for x in _자리표.finditer(글, 0, a) if x.end() <= a] + [0])
    return 가린[앞:a]


def 표4이름어긋남(줄들, 문장, i, 맥=None):
    """자리 번호로 부른 표 Ⅳ 줄 i 와 그 자리표시 앞 마디(`_앞마디`)의 가정 이름 → 어긋나면 그 말, 아니면 None.
    마디에 줄 i 의 이름이 없고 다른 줄의 이름이 있으면 어긋남이다(같은 번호에 다른 가정의 값이 실린 자리). 이름이 없거나 저자가 다른 말로
    불렀으면(「최종 예측 연도 영업이익률」) 판정하지 않는다."""
    if i >= len(줄들):
        return None
    이 = 표4이름들(줄들[i], 맥)
    if any(n in 문장 for n in 이):
        return None
    남 = [(j, n) for j, r in enumerate(줄들) if j != i for n in 표4이름들(r, 맥) if n in 문장]
    if not 남:
        return None
    return "표 Ⅳ 줄 %d 은 「%s」 인데 문장은 「%s」 을 말한다 — 줄을 가정 이름 키 「민:표4:대상:%s:…」 로 부른다" % (
        i, 이[0] if 이 else "?", 남[0][1], "+".join("%s" % x for x in (줄들[남[0][0]].get("대상") or [])))


def _표4이름맞대기(맥, 글, m, 키들, 자리, 막음):
    """펴기 — 자리표시가 표 Ⅳ 줄을 번호로 부르면(이름 키를 거치지 않은 번호) 문장의 가정 이름과 맞댄다. 어긋나면 막음에 적는다."""
    if "표4:대상:" in m.group(0) or "역셀:대상:" in m.group(0):    # 이름 키로 부른 줄 — 줄 차례와 무관하다
        return
    키들 = list(_식키들(키들))
    if not any(_표4번호키.match(k) for k in 키들):
        return
    줄들 = 표4줄들(getattr(맥, "민", None))
    문장 = _앞마디(글, m.start())
    for k in 키들:
        mm = _표4번호키.match(k) if isinstance(k, str) else None
        if mm:
            말 = 표4이름어긋남(줄들, 문장, int(mm.group(1)), 맥)
            if 말 and 말 not in 막음:
                막음.append(말)


def _별칭적기(맥, 키, 식, 꼴, 글):
    """원고에 적힌 키(이름 키 · 겹친 식)로 장부에 한 줄 더 — 값은 식으로(게이트가 식을 다시 셈해 맞댄다)."""
    장 = getattr(맥, "장부", None)
    if 장 is None or not 글 or 글 == "—":
        return
    try:
        v = _n(맥.식값(식))
    except Exception:                                        # noqa: BLE001
        return
    if v is not None:
        장.적기(키, v, 꼴, 글, 식=식)


def _연도알림(맥, 키, 꼴, 자리, m):
    """연도 값(1900~2100 의 정수)을 수 꼴(「수0」)로 부르면 「2,009」 로 찍힌다 — 꼴 「연도」(→ 「2009년」)로 쓰게 알린다."""
    if not re.fullmatch(r"수\d", 꼴 or ""):
        return
    try:
        v = _n(맥.값(키))
    except Exception:                                        # noqa: BLE001
        return
    if v is not None and float(v).is_integer() and 1900 <= v <= 2100:
        맥.알림.append("연도로 보이는 값을 꼴 「%s」 로 불렀다(%s) — 「%s」 가 「%s」 로 찍혔다. 「{%s|연도}」(→ 「%d년」)로 쓴다"
                     % (꼴, 자리, m.group(0), "{:,.0f}".format(v), m.group(1).strip(), int(v)))


def _배알림(맥, 값, 꼴, 자리, m):
    """정수 배수 꼴(「배0」)이 값을 크게 바꾸면(1.825 → 「2배」) 알린다 — 본편은 「|배1」, 3분 레터는 차이를 퍼센트로
    (1.1.19 · 한 레터 안에서 같은 값이 「2배」 · 「1.8배」 로 갈렸다 · 3분 레터는 소수 배수를 쓰지 않는다)."""
    if 꼴 != "배0":
        return
    try:
        v = _n(값())
    except Exception:                                        # noqa: BLE001
        return
    if v is not None and 배어림꼴(v) == "배1":
        import 레터 as _L                                   # noqa: PLC0415
        맥.알림.append("정수 배수가 값을 %s%% 넘게 바꾼다(%s) — 「%s」 가 「%s」 로 찍혔다(값 %.3f). 본편은 「|배1」(→ 「%s」), 3분 레터는 차이를 퍼센트(「{괴리 A B|폭0}」 + 많다 · 적다)로 쓴다"
                     % ("{:g}".format(배어림한도 * 100), 자리, m.group(0), _L.꼴글(v, "배0"), v, _L.꼴글(v, "배1")))


_남은키 = re.compile(r"\{(?:[^{}|]*\s)?[A-Za-z가-힣β]+:[^{}\s][^{}]*\}")


def 남은자리표시(글):
    """글에 펴지 않고 남은 계산 기호(「{괴리 R:비관:…|폭1}」 · 「{A:30:기준:FY2027E}」)의 목록. 워크북 붓기 · 마감이 쓴다(1.4.0)."""
    return _남은키.findall(글) if isinstance(글, str) and "{" in 글 else []


def 키풀어글(원, 글, 메타, 실패=None):
    """게이트용 — 저자 글의 「{키|꼴}」 을 엔진 값으로 편 글(장부에 적지 않는다).
    실패(목록)를 주면 키를 풀지 못한 자리표시(예외)를 그 목록에 더한다(1.3.1. 넣기 검수가 막는다). 주지 않으면 예전처럼 원문 자리표시를 남긴다."""
    import 레터 as _L                                       # noqa: PLC0415
    줄들 = 표4줄들((원 or {}).get("민"))

    def 바꿈(m):
        안, 꼴 = m.group(1).strip(), (m.group(2) or "").strip()
        부 = 안.split()
        try:
            if 안.startswith("눈금:") and 안[3:].strip().isdigit():
                import 레터추정표 as P                            # noqa: PLC0415
                d = 레터궤적.눈금선언(원["가정"])
                return ("%s" % d["이름"]).strip() if d and _n((d.get("지수") or {}).get(안[3:].strip())) else m.group(0)
            if 부 and 부[0] == "백" and len(부) == 3 and 부[1].isdigit():
                import 레터추정표 as P                            # noqa: PLC0415
                return _L.꼴글(_L.식값(["×", ["÷", 표4키(부[2], 줄들), 레터궤적.눈금키(원["가정"], int(부[1]))], 100], 원), 꼴 or "수0", 메타)
            if 부 and 부[0] in _연산:
                식 = 식키바꿈(식만들기(부), 줄들)                  # 1.1.19 — 겹친 연산 · 표 Ⅳ 줄 이름 키(펴기와 같은 셈)
                return _L.꼴글(_L.식값(식, 원), 꼴 or "지수2", 메타)
            안 = 표4키(안, 줄들)
            if not 꼴:
                부2 = 안.split(":")
                꼴 = _L.가정꼴(부2[1], 원["가정"].get("구조")) if 부2[0] in ("A", "S") and len(부2) > 1 and 부2[1].isdigit() else "지수2"
            if 꼴 == "글" and len(부) == 1:                     # 레터 v27 6단계 — 엔진이 낸 글(대조 판정)
                v = _L.키풀기(안, 원)
                return re.sub(r"\s+", " ", ("%s" % (v or ""))).strip() or "—"
            return _L.꼴글(_L.키풀기(안, 원), 꼴, 메타)
        except Exception as e:                               # noqa: BLE001
            if 실패 is not None:
                실패.append((m.group(0), "%s: %s" % (type(e).__name__, ("%s" % e)[:80])))
            return m.group(0)
    return 조사맞춰펴기(_글(글), 바꿈)


def 글자리들(가정, 가성=None):
    """저자가 쓴 Narrative 글 — [(자리, 글, 시나리오)]. 숫자 대조(M2)의 대상(제안 5절 M2 — 서사 · 서술 · 시나리오이야기 · 조합 근거 + 새 키)."""
    낸 = []
    N = 가정.get("Narrative") or {}
    if isinstance(N, dict):
        for k in 글키:
            if _글(N.get(k)):
                낸.append(("Narrative.%s" % k, N[k], "기준"))
        if isinstance(N.get("틀림"), dict) and _글(N["틀림"].get("길")):
            낸.append(("Narrative.틀림.길", N["틀림"]["길"], "기준"))
        if isinstance(N.get("틀림"), dict) and _글(N["틀림"].get("아래")):
            낸.append(("Narrative.틀림.아래", N["틀림"]["아래"], "기준"))
        if isinstance(N.get("정상수준"), dict) and _글(N["정상수준"].get("채택")):
            낸.append(("Narrative.정상수준.채택", N["정상수준"]["채택"], "기준"))
        if isinstance(N.get("지난평가"), dict) and _글(N["지난평가"].get("까닭")):
            낸.append(("Narrative.지난평가.까닭", N["지난평가"]["까닭"], "기준"))
    서사 = 가정.get("서사")
    if isinstance(서사, dict):
        for k, v in sorted(서사.items()):
            if _글(v):
                낸.append(("서사.%s" % k, v, "기준"))
    elif _글(서사):
        낸.append(("서사", 서사, "기준"))
    서 = 가정.get("서술") or {}
    for 칸 in ("세계서술",):                                  # 관측근거는 저자 메모(레터 · 워크북에 싣지 않는다) — M2 밖
        for s, v in ((서.get(칸) or {}) if isinstance(서.get(칸), dict) else {}).items():
            if _글(v):
                낸.append(("서술.%s.%s" % (칸, s), v, s if s in 시나리오들 else "기준"))
    for s, v in ((가정.get("시나리오이야기") or {}) if isinstance(가정.get("시나리오이야기"), dict) else {}).items():
        if isinstance(v, dict) and _글(v.get("한줄")):
            낸.append(("시나리오이야기.%s.한줄" % s, v["한줄"], s if s in 시나리오들 else "기준"))
    for k, v in ((가정.get("서사연결") or {}) if isinstance(가정.get("서사연결"), dict) else {}).items():
        g = v if isinstance(v, str) else (v or {}).get("문장")
        if _글(g):
            낸.append(("서사연결.%s" % k, g, "기준"))
    for i, x in enumerate(가정.get("신호") or [] if isinstance(가정.get("신호"), list) else []):
        for 칸 in ("신호", "문턱", "지금"):
            if isinstance(x, dict) and _글(x.get(칸)):
                낸.append(("신호[%d].%s" % (i, 칸), x[칸], x.get("시나리오") or "기준"))
    P = 가정.get("3P") or {}
    for s, x in ((P.get("시나리오") or {}) if isinstance(P, dict) else {}).items():
        for 칸 in ("근거", "신호"):
            if isinstance(x, dict) and _글(x.get(칸)):
                낸.append(("3P.시나리오.%s.%s" % (s, 칸), x[칸], s if s in 시나리오들 else "기준"))
    for k, x in ((P.get("가정") or {}) if isinstance(P, dict) else {}).items():
        if isinstance(x, dict) and _글(x.get("근거")):
            낸.append(("3P.가정.%s.근거" % k, x["근거"], "기준"))
    for i, x in enumerate((가성 or {}).get("조합") or []):
        if isinstance(x, dict) and _글(x.get("근거")):
            낸.append(("가격성립.조합[%d].근거" % i, x["근거"], "조합:%d" % i))
    return 낸


_단위 = r"조 원|억 원|만 원|억 달러|만 달러|억 유로|억 엔|%p|%|배|원|달러|엔|유로"


_수토큰 = re.compile(r"(?<![\w.,])([−\-+]?)(\d[\d,]*(?:\.\d+)?)\s?(%s)(?![가-힣A-Za-z])|(?<![\w.,−\-+])([−\-+]?)(\d+\.\d+)(?![\d.,%%]|\s?(?:%s|[가-힣]))"
                  % (_단위, _단위))


def 수토큰(글):
    """글의 값 꼴 숫자 → [(부호 붙은 수, 단위, 자릿수, 조각, 자리)]. 단위가 없는 소수(지수 따위)는 단위 「」."""
    낸 = []
    for m in _수토큰.finditer(글):
        if m.group(2) is not None:
            부, 수, 단 = m.group(1), m.group(2), m.group(3)
        else:
            부, 수, 단 = m.group(4), m.group(5), ""
        v = float(수.replace(",", ""))
        if 부 in ("−", "-"):
            v = -v
        자 = len(수.split(".")[1]) if "." in 수 else 0
        낸.append((v, 단, 자, m.group(0), m.start()))
    return 낸


def _장부토큰(장부숫자):
    """장부의 글(꼴이 「글」 이 아닌 것)을 토큰으로 → {단위: [수 …]}."""
    낸 = {}
    for x in 장부숫자 or []:
        if x.get("꼴") == "글":
            continue
        for v, 단, _자, _조, _i in 수토큰("%s" % (x.get("글") or "")):
            낸.setdefault(단, []).append(v)
            if 단 in ("%", "%p"):
                낸.setdefault("%·%p", []).append(v)
    return 낸


def _있나(토큰, v, 단, 자):
    허용 = 0.5 * 10 ** (-자) + 1e-9
    for w in 토큰.get(단, []):
        if abs(w - v) <= 허용 or (단 in ("%", "%p") and abs(abs(w) - abs(v)) <= 허용 and w * v >= 0):
            return True
    return False


def _문장들(글):
    return [x.strip() for x in re.split(r"(?<=[.!?])\s+|\n+", 글) if x.strip()]


def _수준구분(원):
    """정상 수준을 쓰는 매출 구분 — [(번호, 이름, 기준 기간 지수 T:6s7:판매단가지수, 기준기간 종류)]."""
    가정 = 원["가정"]
    낸 = []
    for x in (가정.get("구조") or {}).get("매출구분") or []:
        s = x.get("번호")
        if x.get("경로") != "수준" or not isinstance(s, int) or s >= 6 or x.get("단가경로") != "수렴":
            continue
        t = ((가정.get("표") or {}).get("6%d7" % s) or {})
        if isinstance(t.get("기준"), dict):
            t = t["기준"]
        낸.append((s, ("%s" % (x.get("이름") or "")).strip(), _n(t.get("판매단가지수")), x.get("기준기간")))
    return 낸


def _정상값(원, s, 시, 가성=None):
    """시나리오(또는 조합) 의 정상 수준 판매단가 지수 — 조합이면 그 조합 손잡이의 값(그 구분을 겨냥할 때), 없으면 기준."""
    import 레터 as _L                                       # noqa: PLC0415
    if 시.startswith("조합:"):
        i = int(시.split(":")[1])
        for 손 in (((가성 or {}).get("조합") or [])[i].get("손잡이") or []):
            if "6%d6" % s in ["%s" % x for x in 손.get("대상") or []] and 손.get("방식", "가산") == "값":
                return _n(손.get("값"))
        시 = "기준"
    return _n(_L._시점값(원["가정"], "6%d6" % s, 시))


def _근거범위(가정, 번호들):
    """가정의 근거 네 칸 · 서사연결 에 적힌 소수 범위 「a~b」 — [(a, b)]."""
    낸 = []
    for 번 in 번호들:
        글들 = list((가정.get("근거") or {}).get("%s" % 번) or [])
        v = (가정.get("서사연결") or {}).get("%s" % 번)
        글들.append(v if isinstance(v, str) else (v or {}).get("문장") if isinstance(v, dict) else "")
        for g in 글들:
            for m in re.finditer(r"(?<![\d.])(\d+\.\d+)\s*[~∼]\s*(\d+\.\d+)(?!\s?%|\d)", "%s" % (g or "")):
                a, b = float(m.group(1)), float(m.group(2))
                if a <= b:
                    낸.append((a, b))
    return 낸


def 숫자대조(원, 장부숫자, 가성=None):
    """M2 — 저자 Narrative 글의 숫자 · 눈금을 장부와 맞댄다 → [(등급, 자리, 항목, 조각)] (등급 「오류」).
      ① 값 꼴 숫자(원 · % · 배 …) · 단위 없는 소수가 장부에 없다
      ② 정상 수준의 % · 지수가 장부의 눈금(매출 구분의 기준 기간 = 100% · 지수)과 다르다 · 「2분기보다 높게」 처럼 눈금과 반대로 말했다
      ③ 「N분기 대비」 의 분기가 매출 구분의 기준 기간과 다르다
      ④ 「범위의 위 끝 · 아래 끝 · 가운데」 라고 한 값이 그 가정의 근거에 적힌 범위의 그 자리와 다르다
    저자 글의 「{키|꼴}」 은 엔진 값으로 편 뒤에 본다(장부 키로 찍은 숫자는 늘 맞는다)."""
    import 레터 as _L                                       # noqa: PLC0415
    가정 = 원["가정"]
    메타 = 가정.get("메타") or {}
    토큰 = _장부토큰(장부숫자)
    구분 = _수준구분(원)
    # 기준 분기는 재무 자료의 분기(날짜 둘 — 메타.재무기준일, 없으면 평가기준일 · 옛 판정 그대로)
    m기 = re.match(r"^\s*(\d{4})-(\d{1,2})", "%s" % (메타.get("재무기준일") or 메타.get("평가기준일") or ""))
    기준분기 = (int(m기.group(2)) - 1) // 3 + 1 if m기 else None
    분기쓰나 = any(k == "직전분기" for _s, _이, _t, k in 구분) or any(
        (x.get("기준기간") == "직전분기") for x in (가정.get("구조") or {}).get("매출구분") or [])
    낸 = []
    for 자리, 원글, 시 in 글자리들(가정, 가성):
        글 = 키풀어글(원, 원글, 메타)
        자리표 = [(m.start(), m.end()) for m in _자리표.finditer(원글)]
        # ① 장부에 없는 숫자 — 장부 키로 편 숫자는 늘 장부에 있다(글이 바뀌어 자리를 다시 셀 수 없으니 펴기 전 글에서 「{」 밖만 본다)
        밖글 = _자리표.sub(" ", 원글)
        근거토큰 = {}
        if 시.startswith("조합:"):                          # 조합 근거는 그 손잡이가 겨냥한 가정의 근거 칸에 적힌 숫자도 받는다(범위 「58~67%」 의 양 끝 포함)
            i0 = int(시.split(":")[1])
            for 손 in (((가성 or {}).get("조합") or [])[i0].get("손잡이") or []):
                for 번 in 손.get("대상") or []:
                    for g in (가정.get("근거") or {}).get("%s" % 번) or []:
                        g = "%s" % (g or "")
                        g = re.sub(r"(\d+(?:\.\d+)?)\s*[~∼]\s*(\d+(?:\.\d+)?)\s?%", r"\1% \2%", g)
                        for v0, 단0, _자0, _조0, _i0 in 수토큰(g):
                            근거토큰.setdefault("%·%p" if 단0 in ("%", "%p") else 단0, []).append(v0)
        for v, 단, 자, 조, i in 수토큰(밖글):
            if 단 == "%" and re.match(r"\s?(?:신뢰)?구간|\s?신뢰", 밖글[i + len(조):i + len(조) + 4]):
                continue                                     # 「95% 구간」 — 통계의 수준(값이 아니다)
            if 근거토큰 and _있나(근거토큰, v, "%·%p" if 단 in ("%", "%p") else 단, 자):
                continue
            if not _있나(토큰, v, "%·%p" if 단 in ("%", "%p") else 단, 자):
                낸.append(("오류", 자리, "Narrative 숫자:장부에 없다 「%s」" % 조, 글[:90]))
        for 문 in _문장들(글):
            정상 = "정상 수준" in 문 or "정상 상태" in 문
            # ② 정상 수준의 눈금 — 「정상 수준」 뒤 35자 안(다음 「정상 수준」 앞까지)의 % · 지수
            if 정상 and 구분:
                기대퍼, 기대지수, 비율들 = [], [], []
                import 레터추정표 as P                            # noqa: PLC0415
                눈 = 레터궤적.눈금선언(가정)
                for s, 이, t, _k in 구분:
                    v = _정상값(원, s, 시, 가성)
                    if v is None:
                        continue
                    기대지수.append(v)
                    if t:
                        비율들.append(v / t)
                        기대퍼.append(round(v / t * 100, 1))
                    d = _n(((눈 or {}).get("지수") or {}).get("%d" % s))
                    if d:                                    # 가격 변수의 기준(2025년 평균 = 100)으로 적은 % 도 받는다
                        기대퍼.append(round(v / d * 100, 1))
                자리들 = [m.start() for m in re.finditer(r"정상 (?:수준|상태)", 문)]
                for k, p0 in enumerate(자리들):
                    창 = 문[p0:min(p0 + 35, 자리들[k + 1] if k + 1 < len(자리들) else len(문))].split(",")[0]
                    for v, 단, 자, 조, _i in 수토큰(창):
                        if 단 == "%" and 기대퍼 and not any(abs(v - p) <= 0.5 * 10 ** (-자) + 0.5 for p in 기대퍼):
                            낸.append(("오류", 자리, "Narrative 숫자:정상 수준 「%s」 — 장부의 눈금(기준 기간 = 100%%)으로는 %s" % (
                                조, " · ".join("%.0f%%" % p for p in 기대퍼)), 문[:90]))
                        elif 단 == "" and 기대지수 and not any(abs(v - p) <= 0.5 * 10 ** (-자) + 1e-9 for p in 기대지수) and                                 not re.search(r"범위|끝|가운데|~", 창):
                            낸.append(("오류", 자리, "Narrative 숫자:정상 수준 지수 「%s」 — 장부는 %s" % (
                                조, " · ".join("%.2f" % p for p in 기대지수)), 문[:90]))
                m = re.search(r"정상 (?:수준|상태)[^.]{0,15}?(\d)분기(?:보다|에 비해|대비)[^.]{0,12}?(높|낮|위|아래|웃|밑)", 문)
                if m and 비율들:
                    위 = m.group(2) in ("높", "위", "웃")
                    if (위 and not all(r > 1 for r in 비율들)) or (not 위 and not all(r < 1 for r in 비율들)):
                        낸.append(("오류", 자리, "Narrative 눈금:「%s」 — 장부의 정상 수준은 기준 기간의 %s" % (
                            m.group(0)[m.group(0).find(m.group(1) + "분기"):], " · ".join("%.0f%%" % (r * 100) for r in 비율들)), 문[:90]))
            # ③ 분기 눈금
            if 분기쓰나 and 기준분기:
                for m in re.finditer(r"(?<!\d)(\d)분기\s?(?:대비|보다|의|에 비해)", 문):
                    if int(m.group(1)) != 기준분기:
                        낸.append(("오류", 자리, "Narrative 눈금:「%s」 — 매출 구분의 기준 기간은 %d분기" % (m.group(0), 기준분기), 문[:90]))
            # ④ 범위의 끝 · 가운데
            m = re.search(r"범위의\s?(?:가장\s?)?(위 끝|아래 끝|높은 끝|낮은 끝|윗 끝|가운데|한가운데)", 문)
            if m:
                대상 = []
                if 시.startswith("조합:"):
                    i = int(시.split(":")[1])
                    for 손 in (((가성 or {}).get("조합") or [])[i].get("손잡이") or []):
                        대상 += ["%s" % x for x in 손.get("대상") or []]
                elif 정상:
                    대상 = ["6%d6" % s for s, _이, _t, _k in 구분]
                범위 = _근거범위(가정, 대상)
                수들 = [v for v, 단, _자, _조, _i in 수토큰(문) if 단 == ""]
                자리말 = m.group(1)
                if 범위 and 수들:
                    x = 수들[-1] if not 시.startswith("조합:") else (수들[0])
                    if 자리말 in ("위 끝", "높은 끝", "윗 끝"):
                        맞 = any(abs(x - b) < 0.0051 for _a, b in 범위)
                    elif 자리말 in ("아래 끝", "낮은 끝"):
                        맞 = any(abs(x - a) < 0.0051 for a, _b in 범위)
                    else:
                        맞 = any(abs(x - (a + b) / 2) < 0.0151 for a, b in 범위)
                    if not 맞:
                        낸.append(("오류", 자리, "Narrative 숫자:「%s」 를 범위의 %s 이라 했으나 근거의 범위는 %s" % (
                            ("%g" % x), 자리말, " · ".join("%.2f~%.2f" % ab for ab in sorted(set(범위)))), 문[:90]))
    # 같은 자리 · 같은 숫자를 눈금으로 잡았으면 「장부에 없다」 는 뺀다(한 숫자에 한 번)
    눈금잡은 = {(x[1], re.search(r"「([^」]+)」", x[2]).group(1)) for x in 낸 if "정상 수준 「" in x[2] or "정상 수준 지수 「" in x[2]}
    return [x for x in 낸 if not ("장부에 없다" in x[2] and (x[1], re.search(r"「([^」]+)」", x[2]).group(1)) in 눈금잡은)]


def 한해율인가(맥, 번, 열):
    """잔여 기간 열에 적힌 매출 증가율 · 판매단가 변동률인가. 그 칸은 남은 몇 달이 아니라 그 회계연도 전체의 전년 대비다(규칙/예측기간.md). 1.4.0"""
    import 레터 as _L                                       # noqa: PLC0415
    속 = (getattr(맥, "속성", None) or {}).get(열) or {}
    if 속.get("구분") != "예측" or not _n(속.get("개월")) or 속["개월"] >= 12 or 절가정(번) != "매출":
        return False
    return bool(re.search(r"(?:증가율|변동률)$", _L.가정이름("%s" % 번, 맥.구, 원래=True) or ""))




def 율표기(맥, 번, 열):
    """표의 기간 칸. `맥.표기` 와 같되 한 해 전체의 증가율이면 「2026 한 해(추정)」."""
    return "%s 한 해(추정)" % 맥.회계연도(열) if 한해율인가(맥, 번, 열) else 맥.표기(열)


def _한해신호(맥):
    """문턱값이 한 해 전체의 율인데 글은 그 해의 일부(4분기 · 하반기 · 3개월)를 적은 신호. 낸다: [(자리 번호, 기간 식, 바꿀 말, 신호 이름, 기간을 뗀 이름, 문턱의 % 글)]."""
    if not hasattr(맥, "_한해신호들"):
        낸 = []
        for i, x in enumerate(맥.가정.get("신호") or [] if isinstance(맥.가정.get("신호"), list) else []):
            문 = x.get("문턱값") if isinstance(x, dict) else None
            if not isinstance(문, dict) or _n(문.get("값")) is None or not 한해율인가(맥, 문.get("줄"), 문.get("열")):
                continue
            해 = 맥.회계연도(문["열"])
            식 = re.compile(r"%s년\s*(?:[1-4]\s*분기|하반기|상반기|(?:남은\s*)?\d{1,2}\s*개월|(?:남은|잔여)\s*기간)" % 해)
            이 = ("%s" % (x.get("신호") or "")).strip()
            if 식.search("%s %s" % (이, x.get("문턱") or "")):
                낸.append((i, 식, "%s년 한 해" % 해, 이, 식.sub("", 이).strip(), "%g%%" % round(100 * abs(_n(문["값"])), 2)))
        맥._한해신호들 = 낸
    return 맥._한해신호들


_율이름 = re.compile(r"(?:율|증가|감소|성장|둔화|상승|하락)$")        # 문턱(한 해 증가율)을 가리키는 신호 이름의 끝말. 금액 이름이면 이름만 보고 고치지 않는다


def _첫수(글):
    """글에서 처음 나오는 수(연도 「2027년」 은 뺀다). 낸다: (수, 뒤에 % 가 붙었나, 소수 자릿수) 또는 None."""
    m = re.search(r"(\d[\d,]*(?:\.(\d+))?)\s*(%)?", re.sub(r"(?<!\d)\d{4}년", "", 글))
    return (float(m.group(1).replace(",", "")), bool(m.group(3)), len(m.group(2) or "")) if m else None


def _그율인가(수, 율들):
    """`_첫수` 가 낸 수가 한 해 증가율 `율들`(% 수) 가운데 하나를 그 자릿수로 적은 것인가."""
    return bool(수 and 수[1]) and any(abs(수[0] - 율) <= 0.5 * 10 ** -수[2] + 1e-9 for 율 in 율들)


def 기간말고침(맥, 글, 자리=""):
    """원고가 한 해 증가율의 문턱을 분기 증가율이라고 적은 자리의 기간 이름을 고친다. 숫자는 안 바꾼다(1.4.0. 한 해 17.8% 를 4분기 17.8% 로 적어 독자가 다른 숫자를 견줬다).
    고치는 곳은 둘뿐이다. 신호의 이름 칸과 문턱 칸, 다른 글에서는 기간 말 바로 뒤에 그 신호의 이름이 붙은 곳. 뒤에 다른 숫자(그 분기의 금액 · 증가율)가 붙었으면 두고,
    문턱 숫자와 함께 있는데 못 고친 곳은 알리기만 한다."""
    import 레터 as _L                                       # noqa: PLC0415
    for i, 식, 새말, 이, 뗀, 퍼 in _한해신호(맥):
        x = 맥.가정["신호"][i]
        문 = x["문턱값"]
        율 = [abs(_n(문["값"])) * 100]
        벌 = [_n(_L._가정값(맥.가정, "%s" % 문["줄"], s, 문["열"])) for s in ("비관", "기준", "낙관")]
        다율 = 율 + [abs(v) * 100 for v in 벌 if v is not None]
        문턱 = ("%s" % (x.get("문턱") or "")).strip()
        이름율 = bool(_율이름.search(뗀))
        문턱율 = _그율인가(_첫수(식.sub("", 문턱)), 율)
        이름식 = r"\s*".join(re.escape(t) for t in 뗀.split())

        def 고침(t):
            def 하나(m):
                뒤 = t[m.end():]
                if 자리 == "신호[%d].신호" % i:
                    맞 = 이름율 or 문턱율
                elif 자리 == "신호[%d].문턱" % i or t.strip() == 문턱:
                    수 = _첫수(뒤)
                    맞 = 이름율 if 수 is None else _그율인가(수, 율)
                else:
                    붙 = re.match(r"(?:의)?\s*" + 이름식, 뒤) if 이름율 else None
                    맞 = bool(붙)
                    if 붙:                                    # 이름에 바로 붙은 숫자가 한 해 값이 아니면 그 분기의 숫자다
                        바로 = re.match(r"\s*(?:이|가|은|는|을|를)?\s*(?:약\s*)?(?=\d)", 뒤[붙.end():])
                        맞 = not 바로 or _그율인가(_첫수(뒤[붙.end():]), 다율)
                return 새말 if 맞 else m.group(0)
            return 식.sub(하나, t)
        조각 = [고침(t) for t in re.split(r"(?<=다\.)(?=\s)", 글)]
        새 = "".join(조각)
        말들 = []
        if 새 != 글:
            말들.append("신호[%d] 의 문턱 %s는 한 해 전체의 증가율이다. 글의 기간을 「%s」 로 고쳐 실었다(%s)" % (i, 퍼, 새말, 자리))
        for t in 조각:
            if 식.search(t) and re.search(r"(?<![\d.])%s" % re.escape(퍼), t):
                말들.append("신호[%d] 의 문턱 %s는 한 해 전체의 증가율인데 한 문장에 그 해 일부의 기간이 함께 있다. 고치지 않았다. 기간이 맞는지 본다(%s): 「%s」" % (i, 퍼, 자리, t.strip()[:60]))
        맥.알림 += [말 for 말 in 말들 if 말 not in 맥.알림]
        글 = 새
    return 글




전망표제목 = "**표. 회사가 밝힌 계획과 이 평가의 가정**"


투자건표제목 = "**표. 투자 건별 투자 지출 · 매출 · 원가**"


중립문 = "회사가 이 투자의 매출 목표를 밝히지 않아, 투자한 만큼만 벌어들인다고 두었습니다"


def _전망줄들(맥):
    """[(자리 번호, 처분 줄, 그 줄이 묶은 조사 전망 행)]. 자리 번호는 `관측.계획조정[]` 의 차례다."""
    import 본선넘김 as _넘                                   # noqa: PLC0415
    import 레터 as _L                                       # noqa: PLC0415
    길 = _L._가정파일(getattr(맥, "경로", None), 맥.가정)
    표 = {r["번호"]: r for r in (_넘.전망모으기(os.path.join(os.path.dirname(os.path.abspath(길)), "_raw")) if 길 else [])}
    return [(i, x, [표[b] for b in x.get("전망") or [] if b in 표]) for i, x in enumerate(_넘.조정줄들(맥.가정)) if x.get("처분")]


def _중립글(맥, x, 줄들):
    """「중립」 으로 둔 투자 건의 까닭 칸. 회사가 금액이 있는 매출 전망을 밝혔으면 고정 문장 대신 처분에 적은 까닭을 싣는다."""
    import 본선넘김 as _넘                                   # noqa: PLC0415
    표 = {r["번호"]: r for _i, _x, 행 in 줄들 for r in 행}
    if not _넘.중립매출전망(x, [y for _i, y, _r in 줄들], 표):
        return 중립문 + "."
    return _전망글(맥, x["다리"]["매출"].get("까닭") or x.get("까닭"))


def _전망글(맥, 글):
    """처분 줄의 까닭 글. 평서체로 적은 글은 합쇼체로 펴서 싣는다(평서체 끝이면 원고 검수가 칸을 비운다. 가정의 글은 그대로)."""
    import 어투 as _어                                      # noqa: PLC0415
    return 맥.원고글(_어.합쇼체로("%s" % 글)[0], "관측.계획조정") if 글 else ""


def _계획이름(맥, x):
    """회사 전망 표의 첫 칸 「항목 : 회사계획」(같으면 하나). 평서체는 합쇼체로 펴고 검수에 걸린 쪽은 뺀다. 둘 다 빠지면 게이트 ⑭ 가 막는다."""
    return " : ".join(dict.fromkeys(t for t in (_전망글(맥, x.get("항목")), _전망글(맥, x.get("회사계획"))) if t))      # 주어(항목) 먼저




def 되맞춤재(맥):
    """이 가정의 되맞춤 재료(`시나리오전파.되맞춤재료`). 맥에 한 번 둔다."""
    import 시나리오전파 as _전                              # noqa: PLC0415
    if not hasattr(맥, "_되맞춤"):
        맥._되맞춤 = _전.되맞춤재료(맥.가정)
    return 맥._되맞춤


def _규칙이정한해(맥, x):
    """넣지 않은 회사 전망이 닿은 칸 가운데 규칙이 바꾼 해의 한 문장(1.3.3). 없으면 빈 글."""
    import 본선넘김 as _넘                                   # noqa: PLC0415
    바뀐 = {(z["줄"], 시, z["열"]) for 시, 재 in 되맞춤재(맥).items() for z in 재["줄"]}
    해들 = []
    for k in _넘.칸들(x):
        마디 = ("%s" % k.get("자리")).split(".")
        해들 += [c for 줄, 시, c in sorted(바뀐) if 마디[0] == "가정" and 마디[1] == 줄 and 시 in (k.get("시나리오") or (시,)) and c in (k.get("열") or (c,)) and c not in 해들]
    return "회사 전망과 다르게 규칙이 정한 해: %s." % " · ".join(맥.열말(c) for c in sorted(해들)) if 해들 else ""


def _전망칸말(맥, x):
    """처분 줄이 닿은 가정의 이름(그 가정을 설명하는 절 번호와 함께)."""
    import 본선넘김 as _넘                                   # noqa: PLC0415
    낸 = []
    for k in _넘.칸들(x):
        마디 = ("%s" % k.get("자리")).split(".")
        if 마디[0] in ("가정", "시점가정"):
            말, 절 = 레터궤적.가정말(맥, 마디[1], 줄이름=True), 맥.절.get(절가정(마디[1]))
            말 += "(%s절)" % 절 if 절 else ""
        elif 마디[:3] == ["구조", "투자", "프로젝트"]:
            말 = "증설 투자"
        else:
            말 = "실적과 관측 자료"
        if 말 not in 낸:
            낸.append(말)
    return " · ".join(낸)


def _전망까닭(맥, i, x):
    """넣지 않은 까닭 글. 회사가 말한 비중은 같은 기준의 공시 값(`같은기준`)과만 나란히 둔다. 그 값이 없으면 기준이 다른 숫자와 견준 문장을 뺀다(1.4.0)."""
    import 본선넘김 as _넘                                   # noqa: PLC0415
    import 레터추정표 as P                                    # noqa: PLC0415
    글, 뺀 = _넘.비중견줌(x, {맥.회계연도(c) for c in 맥.FY실적})
    글 = _전망글(맥, 글)
    if 뺀:
        맥.알림.append("관측.계획조정[%d]: 회사가 말한 비중과 기준이 다른 공시 비중을 견준 문장 %d개를 뺐다. 같은 해의 분자 · 분모를 `같은기준` 에 적으면 함께 싣는다" % (i, len(뺀)))
        return " ".join(t for t in (글, "회사가 말한 비중과 같은 기준의 공시 값을 구하지 못해 지금 비중과 견주지 않았습니다.") if t)
    같 = x.get("같은기준")
    if isinstance(같, dict) and 같.get("값"):
        자 = "G:관측:계획조정:%d:같은기준:값:%d:%s"
        값들 = ", ".join("%s %s" % (맥.원고글(v["기간"], "관측.계획조정"), 맥.식(["÷", 자 % (i, j, "분자"), 자 % (i, j, "분모")], "퍼1")) for j, v in enumerate(같["값"]))
        글 = " ".join(t for t in (글, "같은 기준(%s)의 공시 값은 %s." % (맥.원고글(같["이름"], "관측.계획조정"), P.입니다(값들))) if t)
    return 글


def _공제줄(행):
    """세액공제만 묶은 처분 줄. 회사의 전망이 아니라 공시된 실적이라 세금 절에 싣는다(1.4.0)."""
    return bool(행) and all(r.get("갈래") == "공제" for r in 행)


숫자없는까닭 = "확인 불가. 회사가 이 계획의 매출 금액을 밝히지 않아 더하지 않았습니다."


공제표제목 = "**표. 공시된 세액공제를 넣은 방법**"


def _숫자없는계획(맥):
    """회사가 금액도 시기도 밝히지 않아 처분을 묻지 않은 매출 계획의 줄. 빠뜨리지 않고 확인 불가로 싣는다(1.4.0)."""
    import 레터추정표 as _매                                  # noqa: PLC0415
    import 어투 as _어                                      # noqa: PLC0415
    닫, 말 = {b for _i, x, _r in _전망줄들(맥) for b in x.get("전망") or []}, _매.설정_매()["조사말"]
    낸 = []
    for r in _매._전망(맥.원, 원줄=True):
        원 = r.get("원줄") or {}
        글 = " : ".join("%s" % 원[k] for k in ("제품", "내용") if 원.get(k)) if 원.get("제품") else r["글"]
        글 = 맥.원고글(_어.합쇼체로("%s" % 글)[0], "조사 회사 계획") if r["갈래"] == "매출" and not r["막음"] and r["번호"] not in 닫 and re.search(말, "%s %s" % (글, r.get("가는_가정") or "")) else ""
        if 글:
            낸.append(["%s%s" % (글, " (%s)" % r["공표일"] if r.get("공표일") else ""), "—", "넣지 않음", 숫자없는까닭, "—"])
    return 낸


def 전망표(맥):
    """회사가 밝힌 계획마다 닿은 가정 · 넣은 값 · 넣지 않은 까닭 · 전부 맞을 때의 주당가치. 회사 전망 장부에서 코드가 짓는다(원고 글 없음)."""
    줄들, 건, 못낸 = [], [], False
    import 레터추정표 as _매                                  # noqa: PLC0415
    장부 = _전망줄들(맥)
    목표 = _매.목표들(맥.가정, _매._전망(맥.원))              # 1.4.0. 회사 매출 목표가 맨 위 줄이고, 맞으려면 해마다 얼마씩 늘어야 하는지 함께 적는다
    for i, x, 행 in sorted(장부, key=lambda y: y[0] not in 목표):
        if _공제줄(행):
            continue
        날 = next((r["공표일"] for r in 행 if r.get("공표일")), x.get("공표일"))
        매 = ((x.get("다리") or {}).get("매출") or {}) if x["처분"] == "반영" else {}
        중립 = 매.get("꼴") == "중립"
        넣 = _전망글(맥, x.get("평가반영") or "가정에 넣음") if x["처분"] == "반영" and not 중립 else "중립" if 중립 else "넣지 않음"
        까 = "—" if x["처분"] == "반영" and not 중립 and not x.get("까닭") else _중립글(맥, x, 장부) if 중립 else (
            ("확인하지 못했습니다. " if x["처분"] == "확인 불가" else "") + _전망까닭(맥, i, x))
        if x["처분"] != "반영":
            까 = " ".join(t for t in (까, _규칙이정한해(맥, x)) if t)
        줄들.append(["%s%s" % (_계획이름(맥, x), " (%s)" % 날 if 날 else ""), _전망칸말(맥, x) or "—", 넣, 까 or "—",
                   _시산칸(맥, i, x, 목표)])
        if 목표:
            줄들[-1].insert(4, "%s까지 해마다 %s(기준 시나리오는 %s까지 %s)" % (맥.수("매:목표:%d:해" % i, "연도"), 맥.수("매:목표:%d:연증가율" % i, "퍼1"), 맥.열말(맥.끝예측),
                                                              맥.식(["CAGR", "R:기준:4.Sales:54:%s" % 맥.끝예측, "R:기준:4.Sales:54:%s" % 맥.FY끝], "퍼1")) if i in 목표 else "—")
        해들 = [y for y in sorted(맥.값("건:%d:기준" % i)["비용"]) if abs(맥.값("건:%d:나간돈:%d" % (i, y)) or 0) > 1e-9] if 매 else []
        if 해들 and not (중립 and not (x["다리"].get("유출"))):    # 쓰는 돈이 없는 건은 줄을 세우지 않는다(빈 표 금지)
            원가 = " · ".join(dict.fromkeys(맥.원고글(k.get("이름") or k.get("꼴") or "") or 레터궤적.가정말(맥, ("%s" % k.get("자리")).split(".")[-1], 줄이름=True) for k in x["다리"].get("원가") or [])) or "—"
            건.append([_전망글(맥, x.get("항목")) or _계획이름(맥, x), " · ".join("%d년 %s" % (y, 맥.수("건:%d:나간돈:%d" % (i, y), "금액")) for y in 해들),
                      "—" if 중립 else "%s %s" % (맥.수("건:%d:도달해" % i, "연도"), 맥.수("건:%d:도달매출" % i, "금액")), 원가,
                      맥.수("건:%d:수익률" % i, "퍼1") if _n(맥.값("건:%d:수익률" % i)) is not None else "—",
                      "내지 않음" if 맥.값("건:%d:못맞춤" % i) else
                      " · ".join("%s %s" % (s, 맥.수("건:%d:기여:%s" % (i, s), "부호주당")) for s in ("비관", "기준", "낙관"))])
            못낸 = 못낸 or bool(맥.값("건:%d:못맞춤" % i))
    줄들 += [r[:4] + (["—"] if 목표 else []) + r[4:] for r in _숫자없는계획(맥)]
    if not 줄들:
        return []
    묶 = {}
    for r in 줄들:                                          # 뒤 칸이 모두 같은 계획은 한 줄로 묶는다(게이트는 「 / 」 로 나눠 센다)
        묶.setdefault(tuple(r[1:]), []).append(r[0])
    줄들 = [[" / ".join(v)] + list(k) for k, v in 묶.items()]
    import 레터추정표 as P                                    # noqa: PLC0415
    대리 = any(x.get("누가") == "AI 대리" for _i, x, _r in _전망줄들(맥))
    시산 = any(r[-1] != "—" for r in 줄들)                      # 셈한 값이 하나도 없으면 그 열을 싣지 않는다
    L = ["### 회사가 밝힌 계획", "", 전망표제목, ""]
    L += P._표_1부(["회사가 말한 것", "닿은 가정", "넣은 값", "넣지 않은 까닭"] + (["맞으려면 매출이 늘어야 하는 속도"] if 목표 else []) + (["이 계획을 넣어 셈한 주당가치"] if 시산 else []),
             [r if 시산 else r[:-1] for r in 줄들], ["l", "l", "l", "l"] + (["l"] if 목표 else []) + (["r"] if 시산 else [])) + [""]
    L += ["「이 계획을 넣어 셈한 주당가치」는 「닿은 가정」 칸의 가정을 바꿔 셈한 값입니다. 회사가 말한 목표를 모두 채운다는 뜻은 아닙니다. "
          "회사가 매출 목표를 밝힌 줄에는 그렇게 셈한 판의 목표 해 매출을 함께 적었습니다.", ""] if 시산 else []
    if 대리:
        L += ["회사 계획을 가정에 넣을지는 사람을 대신해 AI 가 판단했습니다(AI 대리 답).", ""]
    if 건:
        L += [투자건표제목, ""] + P._표_1부(["투자", "쓰는 돈", "버는 돈(다 채운 해 매출)", "드는 원가", "다 채운 해 세후 이익 ÷ 누적으로 쓴 돈", "주당가치에 더한 몫"], 건,
                                 ["l", "l", "l", "l", "r", "l"]) + [""]
        if any(매.get("꼴") == "중립" and x["다리"].get("유출") for _i, x, _r in _전망줄들(맥) for 매 in [((x.get("다리") or {}).get("매출") or {})]):
            L += ["매출을 따로 넣지 않은 투자는 투자 지출만 값에 반영했습니다. 그만큼 주당가치가 낮게 산정됐습니다.", ""]
        if 못낸:
            L += ["주당가치에 더한 몫을 내지 않은 투자는, 그 투자를 뺀 회사를 같은 목표 영업이익률로 다시 셈하지 못했습니다.", ""]
        if (맥.가정.get("관측") or {}).get("목표영업이익률"):     # 비례 맞춤은 맞춘 원가율에서 다시 맞춰, 설계도부터 다시 지은 판과 다르다(시험_133 투자건다리 5)
            L += ["「주당가치에 더한 몫」은 투자를 뺀 회사를 같은 목표 영업이익률에 다시 맞춘 값과의 차입니다. 투자를 빼고 처음부터 다시 셈한 값과는 "
                  "다를 수 있고, 새 사업 매출이 클수록 그 차가 커집니다.", ""]
    맥.서술("Narrative.회사전망")
    return L


def _시산칸(맥, i, x, 목표):
    """R3 — 「이 계획을 넣어 셈한 주당가치」 칸. 매출 목표 줄은 셈한 판의 목표 해 매출을 함께 적어 목표와 견줄 수 있게 한다."""
    if not x.get("시산"):
        return "—"
    글 = 맥.수("전:%d" % i, "주당")
    if i in 목표:
        try:
            해 = int(_n(맥.값("매:목표:%d:해" % i)))
            열 = next((c for c in 맥.예측열 if 맥.회계연도(c) == 해), None)
            매 = _n(맥.값("전매:%d:%s" % (i, 열))) if 열 else None
        except Exception:                                    # noqa: BLE001 목표 해가 예측기간 밖이거나 시산 판을 셈하지 못함
            매 = None
        if 매 is not None:
            글 += "(셈한 판의 %s 매출 %s)" % (맥.열말(열), 맥.수("전매:%d:%s" % (i, 열), "금액"))
    return 글


def 전망한계(맥):
    """평가의 한계에 싣는 확인 불가 줄(표와 같은 장부)."""
    return ["- 회사가 밝힌 계획 가운데 확인하지 못한 것이 있습니다(%s). %s" % (_전망글(맥, x.get("항목")) or _계획이름(맥, x), _전망글(맥, x.get("까닭"))) for _i, x, _r in _전망줄들(맥) if x["처분"] == "확인 불가"]


def 연결줄들(맥):
    """서사연결 → 「Narrative와 입력값」 표의 줄 — 같은 문장의 가정을 한 줄로. [{문장, 번호들, 열들}] (가정 파일의 차례).
    가정 파일에 값이 없는 번호(구조가 선언하지 않은 줄 — 옛 판의 서사연결 따위)는 빼고 저자에게 알린다."""
    S = 맥.가정.get("서사연결") or {}
    줄들 = []
    for k, v in S.items():
        if k != "WACC" and "%s" % k not in (맥.가정.get("가정") or {}) and "%s" % k not in (맥.가정.get("시점가정") or {}):
            말 = "서사연결.%s — 가정 파일에 그 번호의 값이 없어 「Narrative와 입력값」 표에서 뺐다" % k
            if 말 not in 맥.알림:
                맥.알림.append(말)
            continue
        문 = v if isinstance(v, str) else (v or {}).get("문장")
        열 = (v or {}).get("열") if isinstance(v, dict) else None
        if not _글(문):
            continue
        같은 = next((x for x in 줄들 if x["문장"] == 문.strip()), None)
        if 같은:
            같은["번호들"].append("%s" % k)
            if 열:
                같은["열들"] = list(dict.fromkeys((같은.get("열들") or []) + list(열)))
        else:
            줄들.append({"문장": 문.strip(), "번호들": ["%s" % k], "열들": list(열) if 열 else None})
    return 줄들








def 동인글(맥, 층):
    """저자 선언 `Narrative.동인` {"독자": [글], "깊이": [글]} — 가치 동인을 같은 잣대로 견준 문장(통독 v3 상3). 있으면 자동 문장 대신 쓴다."""
    d = (맥.가정.get("Narrative") or {}).get("동인")
    if not isinstance(d, dict) or not isinstance(d.get(층), list):
        return []
    return [x for x in (펴기(맥, g, "Narrative.동인.%s[%d]" % (층, k), 어림=(층 == "독자")) for k, g in enumerate(d[층])) if x]


def Value드라이버문장(맥):
    """민감도 절 머리(· 옛 3막) — 「값을 가르는 가정은 {지렛대}다. 그 가정만 … 옮기면 주당가치는 a에서 b까지 움직인다.」 + 같은 방법으로 WACC 를 옮긴 폭.
    결론 · 3분 레터 · 결합 민감도 · 격자와 같은 가정(`지렛대`)을 쓴다(종전에는 민감도 표 Ⅲ 의 첫 손잡이라 증가율 경로 회사에서 WACC 로 떨어졌다).
    저자가 같은 잣대로 견준 문장(`Narrative.동인`)이 있으면 지렛대 문장 뒤에 그 글을 잇는다."""
    import 레터추정표 as P                                    # noqa: PLC0415
    꼴 = "어림주당" if P.독자층(맥) else "주당"
    L = 지렛대문장(맥, 꼴)
    저 = 동인글(맥, "독자" if P.독자층(맥) else "깊이")
    if 저:
        return L + 저
    return L + WACC견줌(맥, 꼴)


def _연결점수(맥, 번호들):
    """Narrative와 입력값 표의 줄이 값을 얼마나 움직이나 — 민감도 표 Ⅲ 의 손잡이(± 폭)와 시나리오 폭포(가정 묶음의 한 걸음) 가운데 큰 것
    (기준 주당가치 대비). 둘 다 없으면 0 — 본문의 다섯 줄을 고르는 데만 쓴다(R1b · L10)."""
    import 레터 as _L                                       # noqa: PLC0415
    기 = _n(맥.값("R:기준:2.DCF:68")) or 1.0
    점 = 0.0
    for r in (맥.민 or {}).get("표3") or []:
        대 = ["%s" % x for x in r.get("대상") or []]
        묶 = set(번호들) & set(대) or ("WACC" in 번호들 and 대 == ["WACC.예측기간", "WACC.영구기간"])
        if 묶:
            for k in ("하", "상"):
                if _n(r.get(k)) is not None:
                    점 = max(점, abs(_n(r[k]) / 기 - 1))
    걸음 = 폭포걸음(맥)
    for (이름, 번들), 크기 in 걸음.items():
        if set(번들) & set(번호들):
            점 = max(점, 크기 / 기)
    return 점


def 폭포걸음(맥):
    """{(묶음 이름, (번호 …)): 비관 · 낙관 폭포의 그 묶음 걸음 가운데 큰 절댓값} — 값을 움직이는 줄 고르기에 쓴다(장부에 적지 않는다)."""
    if hasattr(맥, "_폭포걸음"):
        return 맥._폭포걸음
    import 레터 as _L                                       # noqa: PLC0415
    낸 = {}
    묶음 = _L.폭포묶음(맥.가정, 맥.구)
    for 시 in ("비관", "낙관"):
        앞 = _n(맥.값("R:기준:2.DCF:68"))
        for k, (이름, 번들) in enumerate(묶음):
            v = _n(맥.값("가:폭포:%s:%d" % (시, k)))
            if v is None or 앞 is None:
                continue
            키 = (이름, tuple(번들))
            낸[키] = max(낸.get(키, 0.0), abs(v - 앞))
            앞 = v
    맥._폭포걸음 = 낸
    return 낸


_보간끝 = {"비관": -1.0, "기준": 0.0, "낙관": 1.0}


def 홀로가정(가정, 번들, 시, 열=None):
    """번들만 시나리오 시 의 값으로 둔 기준 가정(다른 가정은 기준 그대로) — 장부 키 「가:홀로:<시>:<번+번>」(레터 · 게이트가 같은 함수로 셈한다).
    열(v27) — 「예측」 · 「영구」 면 그 열만 옮긴다(장부 키 「가:홀로열:<시>:<예측 | 영구>:<번+번>」)."""
    return 레터궤적.시나리오보간(가정, 번들, _보간끝[시], 열=열)


def 열갈리나(가정, 번들):
    """번들 가운데 예측 · 영구로 가를 수 있는 가정(열별 가정 · 영구기간에만 닿는 한 값 가정)이 있나 — 없으면 「예측만 · 영구만」 셈을 싣지 않는다."""
    for 번 in ("%s" % b for b in 번들):
        벌 = (가정.get("가정") or {}).get(번)
        if isinstance(벌, dict) and "공통" not in 벌 and isinstance(벌.get("기준"), dict):
            return True
        if 번 in 레터궤적.영구시점번호 and 번 in (가정.get("시점가정") or {}):
            return True
    return False


def 움직임(v, 기, 문=None):
    """기준 기 대비 v 의 쪽 → −1 · 0 · +1(상대 문턱 `귀속문턱` 안이면 0)."""
    v, 기 = _n(v), _n(기)
    if v is None or 기 is None:
        return 0
    문 = 레터궤적.귀속문턱() if 문 is None else 문
    if abs(v - 기) <= 문 * max(abs(기), 1e-12):
        return 0
    return 1 if v > 기 else -1


def 지렛대(맥):
    """이 레터의 지렛대(`지렛대셈`) + 이름 — 한 번 셈해 맥에 둔다(결론 · 민감도 · 3분이 같은 답을 쓴다). 없으면 None."""
    if hasattr(맥, "_지렛대"):
        return 맥._지렛대
    d = 레터궤적.지렛대셈(맥.가정, 맥.구, 맥.민, 맥.값, 원=getattr(맥, "원", None))
    if d:
        d["이름"] = 레터궤적.지렛대이름(맥, d)
        d["이름들"] = list(dict.fromkeys([d["이름"]] + [레터궤적.가정말(맥, b) for b in d["번호들"] if b != "WACC" and b.isdigit()]))
        d["가정묶음"] = 레터궤적.지렛대묶음(맥, d)
        if d.get("선언"):
            d["선언"]["이름"] = 레터궤적.지렛대이름(맥, d["선언"])
    맥._지렛대 = d
    return d


_엔진손잡이말 = {"영구ROIC": "영구기간 ROIC", "매출성장": "예측기간 매출 증가율(영업이익률도 함께 움직임)", "매출성장고정마진": "예측기간 매출 증가율", "목표마진": "예측 끝 영업이익률", "영구이익률가감": "영구기간 영업이익률",
             "비영업할인": "비영업자산 할인율"}


def 손잡이본편이름(구, 대상, 바탕=None, 가정=None):
    """손잡이 대상 → 본편 가정 표의 이름(결합 민감도 · 격자 손잡이 — 화면 글에 내부 번호 「A-182」 를 내지 않는다).
    가정 번호면 가정 이름(매출 구분 이름만 다른 것은 묶음), WACC 대상이면 「WACC」, 엔진 전용 대상이면 그 뜻의 이름, 모르면 바탕 이름에서 번호를 걷은 것."""
    import types                                              # noqa: PLC0415
    맥 = types.SimpleNamespace(구=구 or {}, 가정=가정 or {})
    대 = [("%s" % d).replace("A-", "") for d in 대상 or []]
    번 = [d for d in 대 if d.isdigit()]
    if 번:
        return 레터궤적.이름묶기(맥, list(dict.fromkeys(레터궤적.가정말(맥, b) for b in 번)))
    if 대 and all(d.startswith("WACC") for d in 대):
        return "WACC"
    if 대 and 대[0] in _엔진손잡이말:
        return _엔진손잡이말[대[0]]
    글 = re.sub(r"\s*\(A-[\d\s+A-]+\)|A-\d+\s*", "", "%s" % (바탕 or "")).strip()
    return 레터궤적.이름다듬기(글) or " · ".join(대)


def 가정지시(d):
    """1.1.21 — 지렛대 이름의 가정 수에 맞춘 지시어 「이 가정」 · 「이 두 가정」(이름은 「 · 」 로 묶인다 — `이름묶기`).
    1.1.23 — 번호가 있으면 가정 번호 수로 센다(가정 이름 하나에 「 · 」 가 들어 있어도 한 가정이다). 번호가 없을 때만 이름을 쪼개 센다."""
    d = d or {}
    번호 = d.get("번호들")
    if 번호:
        n = 1 if (d.get("잣대") == "대안" or "WACC" in 번호) else max(1, len({b for b in 번호 if ("%s" % b).isdigit()}))
    else:
        n = len([x for x in ("%s" % (d.get("이름") or "")).split(" · ") if x.strip()])
    return "이 %s가정" % ({2: "두 ", 3: "세 ", 4: "네 "}.get(n, "")) if n >= 2 else "이 가정"


def _폭끝키(맥, d):
    """지렛대를 양 끝으로 옮긴 주당가치의 (낮은 키, 높은 키). 두 끝이 기준의 한쪽에 몰리면 가까운 쪽 끝 대신 기준 주당가치다(`주당폭` 과 같은 잣대). 없으면 None."""
    if not d or not d.get("하키") or not d.get("상키"):
        return None
    점 = [(_n(맥.값(k)), k) for k in (d["하키"], d["상키"])]
    if any(v is None for v, _k in 점):
        return None
    기 = "R:기준:2.DCF:68"
    v기 = _n(맥.값(기))
    if v기 is not None and (min(점)[0] > v기 or max(점)[0] < v기):
        점.append((v기, 기))
    return min(점, key=lambda t: t[0])[1], max(점, key=lambda t: t[0])[1]


def 지렛대폭글(맥, d, 꼴="주당"):
    """지렛대를 근거 범위 양 끝으로 옮긴 주당가치 「a에서 b까지」(낮은 쪽 먼저 · 장부에 적는다)와 무엇으로 옮겼는지의 말 → (옮김 말, 값 글) 또는 None."""
    import 레터추정표 as P                                    # noqa: PLC0415
    끝들 = _폭끝키(맥, d)
    if not 끝들:
        return None
    낮, 높 = 끝들
    if d.get("잣대") == "시나리오":                            # v27 교열 270 — 「옮기다 · 움직이다」 대신 「바꾸다 · 달라지다」
        말 = "%s만 비관 · 낙관 시나리오의 값으로 바꾸고 다른 가정은 기준 시나리오대로 두면" % 가정지시(d)
    elif d.get("표3") is not None:
        r = 맥.민["표3"][d["표3"]]
        h = {"이름": r["이름"], "대상": r["대상"], "방식": r.get("방식")}
        if d.get("잣대") == "범위":
            말 = "%s만 근거 범위(%s)의 끝 값으로 바꾸고 다른 가정은 기준 시나리오대로 두면" % (가정지시(d), P.폭글(h, "민:표3:%d:폭" % d["표3"], 맥))
        else:
            말 = "%s만 %s 다른 가정은 기준 시나리오대로 두면" % (가정지시(d), 폭바꿈말(P.폭말(h, "민:표3:%d:폭" % d["표3"], 맥), "고"))
    elif d.get("잣대") == "대안":                             # 1.1.7 — 채택 사양과 대안 사양 가운데 가장 낮은 · 높은 주당가치
        말 = ("Unlevered Beta만 할인율 절에서 비교한 후보 값으로 바꾸고 다른 가정은 기준 시나리오대로 두면" if d.get("대안꼴") == "베타"
             else "영구기간 자본비용만 할인율 절에서 비교한 다른 값으로 바꾸고 다른 가정은 기준 시나리오대로 두면" if d.get("대안꼴") == "영구"
             else "할인율만 부록 B의 대안 산정 방법으로 바꾸고 다른 가정은 기준 시나리오대로 두면")
    else:
        return None
    return 말, "%s에서 %s까지" % (맥.수(낮, 꼴), 맥.수(높, 꼴))


def 폭바꿈말(폭, 끝="면"):
    """v27 — 폭(「0.50%p」 · 「8.0%~12.0% 사이에서」)만큼 가정을 바꾸는 말 — 「0.50%p 높이거나 낮추면」 · 「8.0%~12.0% 사이에서 바꾸면」(끝 「고」 면 「…낮추고」)."""
    return ("%s 바꾸%s" if 폭.endswith("사이에서") else "%s 높이거나 낮추%s") % (폭, 끝)


def 지렛대문장(맥, 꼴="주당", 앞="주당가치를 좌우하는 가정은"):
    """「주당가치를 좌우하는 가정은 X입니다. 이 가정만 … 바꾸면 주당가치는 a에서 b까지 달라집니다.」 (+ 근거 범위 후보 가운데 가장 큰 때 그 사실) — 문장 목록."""
    import 레터추정표 as P                                    # noqa: PLC0415
    d = 지렛대(맥)
    if not d:
        return []
    L = ["%s %s." % (앞, P.입니다(d["이름"]))]
    폭 = 지렛대폭글(맥, d, 꼴)
    if 폭:
        L.append("%s 주당가치는 %s 달라집니다." % 폭)
        if d.get("가장큼"):                                   # v27 교열 172
            대 = any(c.get("잣대") == "대안" for c in d.get("후보") or [])
            L.append("%s 가정을 하나씩 바꿔 본 결과, %s에서 주당가치가 가장 크게 달라졌습니다." % (
                "근거 범위와 대안 산정 방법으로" if 대 else "근거 범위로", 가정지시(d)))
        if d.get("딸린"):                                      # R9 — 다른 가정에 연동되게 적은 가정이 1위일 때 셈한 방법을 밝힌다
            L.append("시나리오에서는 다른 가정과 함께 움직이게 적었지만, 이 폭은 다른 가정을 기준 시나리오대로 두고 셈했습니다.")
        L += 선언견줌(맥, d, 꼴)
    return L


def 선언견줌(맥, d, 꼴="주당"):
    """1.1.7 — 같은 잣대로 선언(Narrative.틀림.가정)보다 넓은 후보가 지렛대가 됐을 때, 선언한 가정을 같은 방법으로 옮긴 폭 한 문장 — 없으면 빈 목록."""
    s = (d or {}).get("선언") or {}
    폭 = 지렛대폭글(맥, s, 꼴) if s.get("하키") and s.get("상키") else None
    if not 폭 or not s.get("이름"):
        return []
    말 = {"시나리오": "비관 · 낙관 시나리오의 값으로 바꾸면", "범위": "근거 범위의 끝 값으로 바꾸면"}.get(s.get("잣대"), "같은 방법으로 바꾸면")
    return ["먼저 틀릴 가정으로 본 %s만 %s 주당가치는 %s 달라집니다." % (s["이름"], 말, 폭[1])]


def WACC견줌(맥, 꼴="주당"):
    """지렛대가 WACC 가 아니면 같은 방법으로 WACC 를 옮긴 폭 한 문장(민감도 표 Ⅲ 의 WACC 줄) — 없으면 빈 목록."""
    import 레터추정표 as P                                    # noqa: PLC0415
    d = 지렛대(맥)
    if d and "WACC" in (d.get("번호들") or []):
        return []
    for j, w in enumerate((맥.민 or {}).get("표3") or []):
        if ["%s" % x for x in w.get("대상") or []] == ["WACC.예측기간", "WACC.영구기간"] and _n(w.get("하")) is not None and _n(w.get("상")) is not None:
            h = {"이름": w["이름"], "대상": w["대상"], "방식": w.get("방식")}
            a, b = _n(w["하"]), _n(w["상"])
            낮, 높 = ("민:표3:%d:하" % j, "민:표3:%d:상" % j) if a <= b else ("민:표3:%d:상" % j, "민:표3:%d:하" % j)
            return ["다른 가정은 바꾸지 않고 WACC만 %s 주당가치는 %s에서 %s까지 달라집니다." % (      # v27 교열 276
                폭바꿈말(P.폭말(h, "민:표3:%d:폭" % j, 맥)), 맥.수(낮, 꼴), 맥.수(높, 꼴))]
    return []


결론자리 = ("값", "가격", "갈림", "근거", "틀림")


결론머리 = {"값": ("기준 시나리오의 주당가치는", "이 가정들에서 계산한 주당가치는"),
          "가격": ("다른 가정을 그대로 두고", "에 대한 판단입니다", "세 시나리오 주당가치의 범위(", "다른 가정을 그대로 둘 때", "가정 하나만 풀어서는", "에 대한 판단이다"),
          "갈림": ("좌우하는 가정은", "갈리는 지점은", "값을 가르는 가정은"),
          "근거": ("기준 시나리오 값을 정했습니다", "기준 시나리오 값을 정한 근거", "기준 시나리오의 값으로 둔 근거는"),
          "틀림": ("먼저 확인할 지표는", "다음 점검은", "이 판단이 틀린다면")}


배어림한도 = 0.05                                             # 정수 배수가 값을 이만큼 넘게 바꾸면 정수로 찍지 않는다(1.825 → 「2배」 는 9.6% 바꾼다)


def 배어림꼴(v):
    """값 → 「배0」 또는 「배1」 — 정수 반올림이 값을 배어림한도 넘게 바꾸면(또는 0 으로 찍히면) 「배1」(정수로 찍을 수 없는 값).
    독자 층(3분 레터)은 소수 배수를 쓰지 않으므로(레터 「독자 층 배수」) 「배1」 이 나오면 배수 대신 차이를 퍼센트로 쓴다(`판단조건.세계`)."""
    v = _n(v)
    if v is None or v == 0:
        return "배0"
    정 = float(int(abs(v) + 0.5))
    return "배1" if (정 == 0 or abs(정 / abs(v) - 1) > 배어림한도) else "배0"


def _바꿈짝(b):
    """바꿈 하나 → 견줄 짝(가정 · 방식 · 값 · 열). 꼴이 어긋나면 None."""
    if not isinstance(b, dict) or b.get("가정") is None or _n(b.get("값")) is None:
        return None
    열 = tuple("%s" % c for c in b["열"]) if isinstance(b.get("열"), list) else None
    return ("%s" % b["가정"]).strip(), ("%s" % (b.get("방식") or "가산")).strip(), round(float(_n(b["값"])), 12), 열


def _바꿈모음(x):
    """반대 논거 한 줄 → 바꿈 짝의 집합(`레터궤적.반대바꿈` 과 같은 읽기 — 「바꿈」 목록이 없으면 줄 자신이 바꿈 하나)."""
    if not isinstance(x, dict):
        return frozenset()
    바 = x.get("바꿈") if isinstance(x.get("바꿈"), list) else [x]
    return frozenset(s for s in (_바꿈짝(b) for b in 바) if s is not None)


def 반대결합줄(목):
    """`Narrative.반대논거` 목록 → 결합 줄의 자리 번호 집합. 결합 줄 = 다른 줄 둘 이상의 바꿈이 모두 그 줄의 바꿈에 들고(그 줄보다 좁게)
    그 줄의 바꿈이 그 줄들의 바꿈을 합친 것과 같은 줄. 번호는 목록 그대로의 차례(장부 키 「반:<i>」 와 같다)."""
    모 = [_바꿈모음(x) for x in (목 or [])]
    낸 = set()
    for i, s in enumerate(모):
        if not s:
            continue
        든 = [t for j, t in enumerate(모) if j != i and t and t < s]
        if len(든) >= 2 and frozenset().union(*든) == s:
            낸.add(i)
    return 낸


def 반대논거들(목):
    """결합 줄을 뺀 반대 논거 → [(자리 번호, 줄)] — 논거 수와 표의 줄은 이것으로 센다(번호는 장부 키 「반:<i>」 의 번호)."""
    결 = 반대결합줄(목)
    return [(i, x) for i, x in enumerate(목 or []) if isinstance(x, dict) and i not in 결]


def 반대함께키(목):
    """「논거가 모두 함께 맞을 때」 의 장부 키 — 늘 「반:합」(논거가 없으면 None). 1.1.19 — 「반:합」(`레터궤적.반대주당`)이 결합 줄의 바꿈을 빼고 더하므로
    결합 줄이 있어도 겹쳐 더하지 않는다. 결합 줄이 나머지 논거의 일부만 묶은 판도 함께 맞을 때의 값을 싣는다(종전에는 결합 줄의 키로 비켜 가거나 싣지 않았다)."""
    return "반:합" if 반대논거들(목) else None




def 절가정(번):
    """가정 번호(또는 WACC) → 그 가정을 숫자로 옮기는 본문 절의 키."""
    if 번 == "WACC":
        return "할인율"
    try:
        n = int(번)
    except (TypeError, ValueError):
        return None
    if n < 80 or 600 <= n < 700 or (270 <= n < 400 and not 394 <= n <= 421):
        return "매출"
    if 80 <= n < 146 or 500 <= n < 530 or 700 <= n < 800:
        return "비용"
    if 146 <= n < 194 or 800 <= n < 940 or 960 <= n < 970 or 394 <= n <= 421:
        return "재투자"
    if 194 <= n < 212 or 940 <= n < 950:
        return "세금"
    if n in (212, 213, 219) or 950 <= n <= 952:
        return "영구"
    if 214 <= n < 270 or 953 <= n < 960:
        return "주주가치"
    return None


def 이해관계문단(맥, 회사):
    """평가자의 자리 절 첫 문단(메타.이해관계). 사람이 적지 않은 보유 · 의뢰는 「밝히지 않음」 문장(1.3.1). 읽지 못하면 빈 글과 알림."""
    이 = (맥.메타 or {}).get("이해관계")
    try:                                                     # 1.3.1. 사람이 적지 않은 보유 · 의뢰는 「밝히지 않음」(정식 값 · 단정하지 않는다)
        보, 의상 = 이해관계상태(이)
    except ValueError:
        보, 의상 = None, None
    if 보 == 밝히지않음 and 의상 == 밝히지않음:
        return 밝히지않음문장
    elif 보 is not None:
        if 보 == 밝히지않음:
            글 = "평가자는 이 회사 주식 보유 여부를 밝히지 않았습니다."
        else:
            글 = "이 레터를 쓴 사람은 %s 주식을 %s." % (회사, "보유합니다" if 보 else "보유하지 않습니다")     # v27 교열 263
        내 = 맥.원고글(이.get("보유내용"), "메타.이해관계.보유내용") if 보 is True and _글(이.get("보유내용")) else ""
        if 내:
            글 += " " + (내 if 내.endswith(".") else 내 + ".")
        if 의상 == 밝히지않음:
            글 += " 의뢰 관계는 밝히지 않았습니다."
        else:
            의 = 맥.원고글(이.get("의뢰"), "메타.이해관계.의뢰")
            if 의:
                글 += " " + (의 if 의.endswith(".") else 의 + ".")
        return 글
    else:
        맥.알림.append("메타.이해관계.보유 를 읽지 못했다. 16절 첫 문단을 싣지 않았다(입력검사가 오류로 센다)")
        return ""


격자한도 = 40                         # 세로 축을 넓히는 칸 수의 한도(한 쪽)


def 격자축(원):
    """민감도 표2 의 두 축을 종가가 들어오는 칸과 세 시나리오의 자리까지 넓힌 축 → (h세, 세x, h가, 가x) 또는 None.
    세로 축은 값 목록의 간격으로 넓힌다(종가 칸 + 한 칸, 시나리오 값을 덮는 데까지). 가로 축은 그대로(시나리오 값이 밖이면 더한다)."""
    import 레터 as _L                                       # noqa: PLC0415
    가정 = 원["가정"]
    표2 = (가정.get("민감도") or {}).get("표2")
    t5 = (원.get("민") or {}).get("표5")
    종 = _n(((원.get("민") or {}).get("표4") or {}).get("종가"))
    if not (isinstance(표2, dict) and t5 and 종 and "값" in (표2.get("세로") or {}) and "값" in (표2.get("가로") or {})):
        return None
    세, 가 = 표2["세로"], 표2["가로"]
    h세 = {"이름": 세["이름"], "대상": ["%s" % x for x in 세["대상"]], "방식": "값"}
    h가 = {"이름": 가["이름"], "대상": ["%s" % x for x in 가["대상"]], "방식": "값"}
    세x = [float(x) for x in 세["값"]]
    가x = [float(x) for x in 가["값"]]
    if len(세x) < 2:
        return None
    폭 = round(세x[1] - 세x[0], 10)

    def 시값(h):
        낸 = []
        for s in 시나리오들:
            v = _n(_L._시점값(가정, h["대상"][0], s)) if h["대상"][0] in (가정.get("시점가정") or {}) else None
            if v is not None:
                낸.append(v)
        return 낸
    for v in 시값(h가):
        if all(abs(v - x) > 1e-9 for x in 가x):
            가x.append(v)
    가x = sorted(가x)
    시세 = 시값(h세)
    while 시세 and min(시세) < 세x[0] - 1e-9 and len(세x) < 격자한도:
        세x.insert(0, round(세x[0] - 폭, 10))
    최대 = max(max(r for r in 줄 if _n(r) is not None) for 줄 in t5["값"] if any(_n(r) is not None for r in 줄))
    더 = 0
    while (최대 < 종 or (시세 and max(시세) > 세x[-1] + 1e-9)) and 더 < 격자한도:
        세x.append(round(세x[-1] + 폭, 10))
        더 += 1
        최대 = max(최대, max((_L._계산.계산(_L._민감도.움직이기(_L._민감도.움직이기(가정, h세, 세x[-1], "기준"), h가, xg, "기준"),
                                       "기준")["요약"]["주당가치"]) for xg in 가x))
    if 최대 >= 종:
        세x.append(round(세x[-1] + 폭, 10))                    # 종가 칸 위로 한 칸
    return h세, 세x, h가, 가x


def 격자셈(원):
    """격자 — {"세로": [x], "가로": [x], "값": [[주당]], "자리": {시나리오: (i, j) 또는 None}} (원 「_격자」 에 담아 둔다)."""
    if "_격자" in 원:
        return 원["_격자"]
    import 레터 as _L                                       # noqa: PLC0415
    축 = 격자축(원)
    if 축 is None:
        원["_격자"] = None
        return None
    h세, 세x, h가, 가x = 축
    t = _L._민감도._격자(원["가정"], "기준", (h세, 세x), (h가, 가x))
    자리 = {}
    for s in 시나리오들:
        vs = _n(_L._시점값(원["가정"], h세["대상"][0], s))
        vg = _n(_L._시점값(원["가정"], h가["대상"][0], s))
        i = next((k for k, x in enumerate(세x) if vs is not None and abs(x - vs) < 1e-9), None)
        j = next((k for k, x in enumerate(가x) if vg is not None and abs(x - vg) < 1e-9), None)
        자리[s] = (i, j) if i is not None and j is not None else None
    원["_격자"] = {"세로": 세x, "가로": 가x, "값": [[_n(v) for v in 줄] for 줄 in t["값"]], "자리": 자리,
                "세로이름": h세["이름"], "가로이름": h가["이름"], "h세": h세, "h가": h가}
    return 원["_격자"]




def 지난찾기(가정, 경로):
    """지난 회차의 가정 파일 — Narrative.지난평가.파일(회차 폴더 기준) → (가정, 경로) 또는 (None, 까닭)."""
    N = 가정.get("Narrative") or {}
    지 = N.get("지난평가") if isinstance(N, dict) else None
    if not isinstance(지, dict) or not _글(지.get("파일")):
        return None, None
    p = 지["파일"]
    if not os.path.isabs(p) and 경로:
        p = os.path.join(os.path.dirname(os.path.abspath(경로)), p)
    if not os.path.isfile(p):
        return None, "지난 평가의 가정 파일이 없다: %s" % 지["파일"]
    try:
        with io.open(p, encoding="utf-8") as f:
            return json.load(f), p
    except Exception as e:                                   # noqa: BLE001
        return None, "지난 평가의 가정 파일을 못 읽었다(%s)" % e


def 다리절(맥, 번):
    """지난 평가와의 다리(제안 2.8 · M8) — 둘째 회차부터, 지난 회차 파일이 있을 때만."""
    import 레터추정표 as P                                    # noqa: PLC0415
    지 = (맥.가정.get("Narrative") or {}).get("지난평가") or {}
    L = ["## %d. 지난 평가와 이번 평가의 값 차이" % 번, ""]
    import 어투                                              # noqa: PLC0415
    날 = 맥.원고글(레터궤적.날짜말(지.get("날짜")), "Narrative.지난평가.날짜")
    차 = (_n(맥.값("R:기준:2.DCF:68")) or 0.0) - (_n(맥.값("가:지난:지난")) or 0.0)
    L.append("지난 평가(%s)의 주당가치 %s 이번에 %s %s." % (날, P.은(맥.수("가:지난:지난", "주당")), P.으로(맥.수("R:기준:2.DCF:68", "주당")),
                                                 어투.방향(차, "올랐습니다", "내렸습니다", "같았습니다")))

    def 몫(식):                                              # v27 — 방향은 낱말로(부호 · 「움직였다」 대신 「… 올랐고 · 내렸고」)
        v = _n(맥.식값(식)) or 0.0
        return "%s %s" % (맥.식(식 if v >= 0 else ["음", 식], "주당"), 어투.방향(v, "올랐", "내렸", "같았"))
    L.append("그 차이는 실적 갱신으로 %s고, Narrative 변경으로 %s고, 할인율로 %s습니다." % (
        몫(["−", "가:지난:실적", "가:지난:지난"]), 몫(["−", "가:지난:이야기", "가:지난:실적"]), 몫(["−", "R:기준:2.DCF:68", "가:지난:이야기"])))
    if 지.get("갈래"):
        까 = 펴기(맥, 지.get("까닭"), "Narrative.지난평가.까닭")
        L.append("Narrative 변경은 %s로 판정했습니다.%s" % (지["갈래"], (" " + 까) if 까 else ""))
    L.append("가정을 한 번에 하나씩 바꿔 계산했습니다. 지난 평가의 가정과 WACC 값을 이번 기간에 옮겨 실적 갱신에 따른 차이를 따로 구했고, "
             "이번에 새로 생긴 기간에는 이번 값을 적용했습니다.")
    L.append("")
    맥.서술("지난평가")
    return L


def 격자값(부, 원):
    """장부 키 「가:격자:…」 — 가:격자:값:<i>:<j> · 가:격자:세로:<i> · 가:격자:가로:<j>."""
    g = 격자셈(원)
    if g is None:
        return None
    if 부[0] == "값":
        return g["값"][int(부[1])][int(부[2])]
    if 부[0] == "세로":
        return g["세로"][int(부[1])]
    if 부[0] == "가로":
        return g["가로"][int(부[1])]
    raise KeyError("모르는 격자 키: %s" % ":".join(부))


def 지난값(부, 원):
    r = 지난셈(원)
    return None if r is None else r.get(부[0])


def 지난셈(원):
    """→ {"지난": 주당, "실적": 주당, "이야기": 주당, "지금": 주당} — 지난 가정에서 지금 가정으로 한 번에 하나씩(실적 갱신 →
    Narrative → 할인율). 실적 갱신 = 지금 가정에 지난 가정의 가정 값 · WACC 를 심은 판(기간 ID 가 같은 칸만), Narrative = 지난 WACC 만 심은 판."""
    if "_지난" in 원:
        return 원["_지난"]
    import 레터 as _L                                       # noqa: PLC0415
    지난 = 원.get("지난")
    if not isinstance(지난, dict):
        원["_지난"] = None
        return None
    지금 = 원["가정"]
    def 주(a):
        return _L._계산.계산(a, "기준")["요약"]["주당가치"]
    낸 = {"지난": 주(지난)}
    a1 = _옮겨심기(지금, 지난, ("가정", "시점가정", "표"))
    a1["WACC"] = copy.deepcopy(지난.get("WACC") or a1.get("WACC"))
    낸["실적"] = 주(a1)
    a2 = copy.deepcopy(지금)
    a2["WACC"] = copy.deepcopy(지난.get("WACC") or a2.get("WACC"))
    낸["이야기"] = 주(a2)
    낸["지금"] = 원["R"]["기준"]["요약"]["주당가치"]
    원["_지난"] = 낸
    return 낸


def _옮겨심기(지금, 지난, 키들):
    """지금 가정에 지난 가정의 키들(가정 · 시점가정 · 표는 번호 · 시나리오 · 기간 ID 가 같은 칸만)을 심은 사본."""
    a = copy.deepcopy(지금)
    for k in 키들:
        if k not in 지난:
            continue
        if k in ("가정",):
            for 번, 벌 in (지난.get("가정") or {}).items():
                if 번 not in (a.get("가정") or {}) or not isinstance(벌, dict):
                    continue
                for 시, 열들 in 벌.items():
                    if isinstance(열들, dict) and isinstance(a["가정"][번].get(시), dict):
                        for c, v in 열들.items():
                            if c in a["가정"][번][시]:
                                a["가정"][번][시][c] = copy.deepcopy(v)
        elif k in ("시점가정", "표"):
            for 번, v in (지난.get(k) or {}).items():
                if 번 in (a.get(k) or {}):
                    a[k][번] = copy.deepcopy(v)
        elif k == "구조":
            continue                                         # 구조는 옮기지 않는다(축 · 줄이 갈린다 — 값만 옮긴다)
        else:
            a[k] = copy.deepcopy(지난[k])
    return a


def 공제전망표(맥):
    """세금 절에 싣는 표. 공시된 세액공제를 넣었는지와 그 까닭."""
    import 레터추정표 as P                                    # noqa: PLC0415
    줄들 = [[_계획이름(맥, x), _전망글(맥, x.get("평가반영")) or ("가정에 넣음" if x["처분"] == "반영" else "넣지 않음"), _전망까닭(맥, i, x) or "—"]
          for i, x, 행 in _전망줄들(맥) if _공제줄(행)]
    return [공제표제목, ""] + P._표_1부(["공시된 것", "넣은 값", "까닭"], 줄들, ["l", "l", "l"]) + [""] if 줄들 else []


def main_이():
    sys.stdout.reconfigure(encoding="utf-8")
    인자 = [x for x in sys.argv[1:] if not x.startswith("--")]
    if "--검사" not in sys.argv or len(인자) != 1:
        print(__doc__)
        raise SystemExit(2)
    with io.open(인자[0], encoding="utf-8") as f:
        가정 = json.load(f)
    오류, 경보 = 입력검사(가정)
    for x in 오류:
        print("오류 — %s" % x)
    for x in 경보:
        print("경보 — %s" % x)
    print("Narrative 키 검사 — 오류 %d · 경보 %d" % (len(오류), len(경보)))
    raise SystemExit(2 if 오류 else 0)


import re


import 레터추정표 as P


import 레터추정표 as T


import 레터궤적 as N


질문 = "이 가격이 성립하려면 무엇이 참이어야 하나?"




def _n_막(x):
    return P._n(x)


def 해들(맥, 줄="15"):
    """[(해, 키 또는 식, 머리글)] — 실적 · 예측 열을 회계연도로 묶어 12개월이 찬 해만. 열이 둘 이상이면 식(합)."""
    묶 = {}
    for c in list(맥.실적열) + list(맥.예측열):
        y = 맥.회계연도(c)
        if y is None:
            continue
        묶.setdefault(int(y), []).append(c)
    낸 = []
    for y in sorted(묶):
        cs = 묶[y]
        if sum((맥.속성.get(c, {}).get("개월") or 12) for c in cs) != 12:
            continue
        키들 = ["R:기준:2.DCF:%s:%s" % (줄, c) for c in cs]
        if any(_n_막(맥.값(k)) is None for k in 키들):
            continue
        실 = all(c in 맥.실적열 for c in cs)
        추 = all(c in 맥.예측열 for c in cs)
        머 = "%d(%s)" % (y, "실적" if 실 else ("추정" if 추 else "실적 + 추정"))
        낸.append((y, 키들[0] if len(키들) == 1 else ["합"] + 키들, 머))
    return 낸


def _값(맥, k):
    return _n_막(맥.값(k)) if isinstance(k, str) else _n_막(맥.식값(k))


증가말, 감소말 = "영업이익 증가", "영업이익 감소"


둔화말 = "영업이익 증가 · 증가율 하락"


국면말 = {"증가": 증가말, "감소": 감소말, "증가 · 증가율 하락": 둔화말, "증가 · 증가율 상승": "영업이익 증가 · 증가율 상승",
       "감소 · 감소 폭 확대": "영업이익 감소 · 감소 폭 확대", "감소 · 감소 폭 축소": "영업이익 감소 · 감소 폭 축소"}


def 국면들(맥, 해):
    """L20 — 해마다 (해, 증가율 식, 변화 말). 변화 = 영업이익의 증감 × 증가율의 오르내림(지표 이름으로 — 구호 말 없이)."""
    낸 = []
    for j in range(1, len(해)):
        y, k, _m = 해[j]
        _y0, k0, _m0 = 해[j - 1]
        a, b = _값(맥, k), _값(맥, k0)
        if a is None or not b or b <= 0:
            낸.append((y, None, ""))
            continue
        g = a / b - 1
        g0 = None
        if j >= 2:
            c = _값(맥, 해[j - 2][1])
            g0 = (b / c - 1) if c and c > 0 else None
        if g0 is None:
            말 = 국면말["증가" if g >= 0 else "감소"]
        elif g >= 0:
            말 = 국면말["증가 · 증가율 하락" if g < g0 else "증가 · 증가율 상승"]
        else:
            말 = 국면말["감소 · 감소 폭 확대" if g < g0 else "감소 · 감소 폭 축소"]
        낸.append((y, ["괴리", k, k0], 말))
    return 낸








def 계단그림(맥, 해, 국):
    머 = ["그림의 값"] + [m for _y, _k, m in 해]
    줄1 = ["영업이익"] + [_찍(맥, k, "어림금액") for _y, k, _m in 해]
    국d = {y: (g, 말) for y, g, 말 in 국}
    줄2 = ["증가율"] + [(맥.식(국d[y][0], "퍼0") if y in 국d and 국d[y][0] else "—") for y, _k, _m in 해]
    줄3 = ["영업이익과 증가율의 변화"] + [(국d[y][1] if y in 국d and 국d[y][1] else "—") for y, _k, _m in 해]
    # v4f — 실적과 추정이 섞인 해는 「그중 실적」 줄에 그해 실적 몫(그림이 막대를 실적 · 추정으로 쌓는다). 섞인 해가 없으면 줄을 세우지 않는다
    실몫, 섞임 = [], False
    for _y, k, m in 해:
        실키 = [x for x in (k[1:] if isinstance(k, list) else []) if isinstance(x, str) and x.split(":")[-1] in 맥.실적열]
        if "실적 + 추정" in m and 실키:
            실몫.append(_찍(맥, 실키[0] if len(실키) == 1 else ["합"] + 실키, "어림금액"))
            섞임 = True
        else:
            실몫.append("—")
    # v4d — 모션 M5 폐기(막대가 하나씩 서는 템플릿 모션 — 정적 그림이 같은 정보를 준다)
    L = ["<!-- 그림:계단 -->", "**그림. 해마다의 영업이익과 증가율(%d~%d년)** — 막대는 해마다의 영업이익, 선은 앞 해보다 늘어난 비율입니다.%s" % (
        해[0][0], 해[-1][0], " 실적과 추정이 섞인 해의 막대는 실적 몫을 진하게, 추정 몫을 연하게 쌓았습니다." if 섞임 else ""), ""]
    L += P._표_1부(머, [줄1, 줄2, 줄3] + ([["그중 실적"] + 실몫] if 섞임 else []))
    L.append("")
    return L


def 시계그림(맥, 외부=False):
    """L21 — 사이클 시계: 판매단가 정점 → 생산능력 → 설비투자 정점 → 공급(높은 수준 끝) → 정상 수준. 지금 = 평가기준일이 든 단계.

    `그림규칙.json` 「자기출처위치」 — 이 그림의 단계는 이 평가의 경로에서 나온다. 출처가 이 평가의 가정뿐인 위치 그림은
    제 가정으로 제 위치를 정하므로 싣지 않는다. 그래서 외부 관측 지표가 셋 이상(`관측.업황지표` — `레터추정표.업황지표충분`)일 때만 서고,
    제목 줄에 그 지표가 위치를 판정했다고 적는다(외부 = 업황 절이 지표 표를 바로 앞에 실었을 때)."""
    import 레터추정표 as W                                     # noqa: PLC0415
    if not W.업황지표충분(맥.가정):
        return []
    b = T.바닥(맥)
    if not b:
        return []
    s = b["주"]
    import 레터 as _L                                       # noqa: PLC0415
    열 = list(맥.예측열)
    S = 맥.기["4.Sales"]

    def 정점(줄들, 시트="4.Sales"):
        x = 맥.기[시트].get(줄들) or {}
        후 = [(c, _n_막(x.get(c))) for c in 열 if _n_막(x.get(c)) is not None]
        return max(후, key=lambda t: t[1])[0] if 후 else None
    단계 = []
    c = 정점("1%d5" % s)
    말 = T.가격말(맥, b)
    if c:
        단계.append(("%s 상승" % 말, "정점은 %s" % 맥.열말(c), 맥.회계연도(c)))
    능 = S.get("1%d2" % s) or {}
    후 = [(c2, _n_막(능.get(c2))) for c2 in 열 if _n_막(능.get(c2)) is not None]
    if 후 and 후[-1][1] > 후[0][1]:
        끝 = next(c2 for c2, v in 후 if v >= max(v2 for _c, v2 in 후))
        단계.append(("생산능력 증가", "%s까지" % 맥.열말(끝), 맥.회계연도(끝)))
    c = 정점("31", "8.CapEx")
    if c:
        단계.append(("설비투자 증가", "%s에 정점" % 맥.열말(c), 맥.회계연도(c)))
    유, 도 = _n_막(_L._시점값(맥.가정, "6%d8" % s, "기준")), _n_막(_L._시점값(맥.가정, "6%d9" % s, "기준"))
    if 유:
        단계.append(("공급 증가로 %s 하락" % 말, "%s 뒤부터" % 맥.수("S:6%d8:기준" % s, "연도"), int(유)))
    if 도:
        단계.append(("정상 수준 복귀", 맥.수("S:6%d9:기준" % s, "연도"), int(도)))
    if len(단계) < 3:
        return []
    기준해 = 맥.회계연도(맥.예측열[0]) if 맥.예측열 else None
    지금 = 0
    for k, (_a, _b, y) in enumerate(단계):
        if y is not None and 기준해 is not None and y <= 기준해:
            지금 = k
    줄들 = [[a, b2, ("◀ 지금(%d년)" % 기준해 if 기준해 else "◀ 지금") if k == 지금 else ""] for k, (a, b2, _y) in enumerate(단계)]
    n = len(W._업황지표셈((맥.가정.get("관측") or {}).get("업황지표"))[0])
    L = ["<!-- 그림:시계 -->", "**그림. 업황 사이클의 단계와 지금 위치** — 지금 위치는 %s외부 관측 지표 %d개로 판정했습니다. 단계와 해는 이 평가의 기준 시나리오 "
         "경로(%s)에서 왔습니다. 출처: 업황 지표의 외부 관측(지표마다 출처 · 기준일) · 이 평가의 가정." % ("앞 표의 " if 외부 else "", n, _L.구분이름(맥.구, s)), ""]
    L += P._표_1부(["단계", "이 평가의 경로", "지금"], 줄들, ["l", "l", "l"])
    L.append("")
    return L


def 가치그림(맥):
    """모션 A 짝 그림 · 12절 — 매출에서 주당가치까지: 단계마다 빠지는 몫과 더해지는 몫(기준 시나리오). 숫자는 모두 장부 키(예측기간 합은 식 「합」).
    줄(실무 표준 용어): 매출 · 영업이익 · FCFF(예측기간 합) → FCFF의 현재가치 → (+) Terminal Value의 현재가치 →
    영업가치 → (+) 비영업자산 · 현금 → (−) 이자부부채 등 → 주주가치 → (÷) 주식 수 → 주당가치. 셋째 칸은 앞 단계에서 빠진 몫(장부의 두 값의 차 —
    영업비용 · 법인세 · 재투자 · 현재가치 할인). 키가 하나라도 없으면 그림도 모션도 싣지 않는다.
    v4d — 단계 합이 화면에서 맞아야 한다(폭포로 쌓아 보이면 독자가 바로 더해 본다): 조 단위 정수로 찍은 글이 단계 합과 어긋나면 그림 전체를
    0.1조 단위로 찍고, 그래도 어긋나면 제목 설명에 반올림 차이를 적는다."""
    import 레터 as _L                                       # noqa: PLC0415
    D = 맥.기["2.DCF"]
    K = "R:기준:2.DCF:%s"
    열 = list(맥.예측열)
    if not 열 or not 맥.끝예측:
        return []

    def 합(줄):
        키 = ["R:기준:2.DCF:%s:%s" % (줄, c) for c in 열]
        return None if any(_n_막(맥.값(k)) is None for k in 키) else (["합"] + 키)
    매, 이, 현 = 합("11"), 합("15"), 합("23")
    주키 = P.주식키(맥)                                         # 날짜 둘 — 이월 판은 평가기준일 주식 수(152)
    이월 = P.이월판(맥)
    필요 = [K % x for x in ("40", "58", "59", "60", "66", "68")] + [주키] + ([K % "161"] if 이월 else [])
    if not (매 and 이 and 현) or any(_n_막(맥.값(k)) is None for k in 필요):
        return []
    빼 = ["−", ["합", K % "58", K % "59", K % "60"], K % ("161" if 이월 else "66")]      # 차감 항목은 재무 자료 기준일 주주가치까지
    빼값 = _n_막(맥.식값(빼))
    if 빼값 is None:
        return []
    PV, 영, 비, 주 = K % "40", K % "58", ["합", K % "59", K % "60"], K % "66"
    월 = ["−", K % "66", K % "161"] if 이월 else None          # 재무 자료 기준일 → 평가기준일(이월 계수 · 사이 자본거래)
    TV = ["−", 영, PV]
    다리 = 빼 if 빼값 >= 0 else ["음", 빼]
    # 화면의 단계 합 — 찍은 글로 다시 더해 본다(수읽기 = 그림이 읽는 값)
    import 레터그림 as _G                                   # noqa: PLC0415

    def 찍은값(식, 꼴):
        return _G.수읽기(_L.꼴글(맥.식값(식) if isinstance(식, list) else _n_막(맥.값(식)), 꼴, 맥.메타))

    def 어긋남(꼴):
        v = {k: 찍은값(x, 꼴) for k, x in (("매", 매), ("이", 이), ("현", 현), ("PV", PV), ("TV", TV), ("영", 영), ("비", 비), ("다리", 다리), ("주", 주),
                                         ("차1", ["−", 매, 이]), ("차2", ["−", 이, 현]), ("차3", ["−", 현, PV]))
             + ((("월", 월),) if 월 else ())}
        if any(x is None for x in v.values()):
            return ["찍은 글을 못 읽음"]
        자 = 1e9                                             # 조 단위 그림이라 1조 원의 1/1000 안이면 같다
        걸 = []
        for 이름, 왼, 오 in (("매출 − 영업비용", v["매"] - v["차1"], v["이"]), ("영업이익 − 법인세 · 재투자", v["이"] - v["차2"], v["현"]),
                            ("FCFF − 현재가치 할인", v["현"] - v["차3"], v["PV"]), ("영업가치", v["PV"] + v["TV"], v["영"]),
                            ("주주가치", v["영"] + v["비"] + (-v["다리"] if 빼값 >= 0 else v["다리"]) + (v.get("월") or 0.0), v["주"])):
            if abs(왼 - 오) > 자:
                걸.append(이름)
        return 걸
    꼴 = "어림금액"                                        # v4e — 본문과 같은 정밀도(정수 조 원). 단계 합의 반올림 차이는 각주 한 줄
    걸 = 어긋남(꼴)
    기간 = "%s~%s" % (맥.열말(열[0]), 맥.열말(열[-1]))
    다음해 = (맥.회계연도(맥.끝예측) or 0) + 1
    줄들 = [["매출 (%s 합계)" % 기간, 맥.식(매, 꼴), "—", "—"],
          ["영업이익 (같은 기간)", 맥.식(이, 꼴), "영업비용 %s" % 맥.식(["−", 매, 이], 꼴), "—"],
          ["FCFF (같은 기간)", 맥.식(현, 꼴), "법인세 · 재투자 %s" % 맥.식(["−", 이, 현], 꼴), "—"],
          ["FCFF의 현재가치 (같은 기간)", 맥.수(PV, 꼴), "현재가치 할인 %s" % 맥.식(["−", 현, PV], 꼴),
           "매출 합계의 %s" % 맥.식(["÷", PV, 매], "퍼0")],                 # v4e — 그림 안의 비교 주석(장부 키로 셈한 비율)
          ["(+) Terminal Value의 현재가치 (%d년 이후, 조정 포함)" % 다음해, 맥.식(TV, 꼴), "—", "영업가치의 %s" % 맥.식(["÷", TV, 영], "퍼0")],
          ["= 영업가치", 맥.수(영, 꼴), "—", "—"],
          ["(+) 비영업자산과 현금 및 단기금융자산", 맥.식(비, 꼴), "—", "—"],
          (["(−) 이자부부채 등 차감 항목", 맥.식(빼, 꼴), "—", "—"] if 빼값 >= 0 else
           ["(+) 그 밖의 조정", 맥.식(["음", 빼], 꼴), "—", "—"])]
    if 월:                                                      # 날짜 둘 — 재무 자료 기준일 값에서 평가기준일 값으로
        월값 = _n_막(맥.식값(월)) or 0.0                          # 그림의 셈은 줄 머리(「(+)」 · 「(−)」)가 정한다 — 부호로 고르고 금액은 크기로
        줄들 += [["= 재무 자료 기준일 주주가치", 맥.수(K % "161", 꼴), "—", "—"],
               (["(+) 평가기준일로 이월 · 자본거래", 맥.식(월, 꼴), "—", "—"] if 월값 >= 0 else       # 좁은 판 라벨 겹침(⑬ 그림 ②) — 짧게
                ["(−) 평가기준일로 이월 · 자본거래", 맥.식(["음", 월], 꼴), "—", "—"]),
               ["= 평가기준일 주주가치", 맥.수(주, 꼴), "—", "—"]]
    else:
        줄들 += [["= 주주가치", 맥.수(주, 꼴), "—", "—"]]
    줄들 += [
          ["(÷) 주식 수", "약 %s" % 맥.수(주키, "어림주"), "—", "—"],
          ["= 주당가치", "약 %s" % 맥.수(K % "68", "어림주당"), "—", "—"]]
    덧 = ""
    if 걸:
        덧 = " 반올림 때문에 %s 줄의 단계 합이 끝자리에서 조금 어긋납니다." % " · ".join(걸)
    L = ["<!-- 그림:가치 -->",
         "**그림. 매출에서 주당가치까지: 단계마다 빠지는 몫과 더해지는 몫(기준 시나리오)** — 위 넷은 %s의 합계입니다. 막대 길이는 금액에 비례합니다. "
         "회색 테두리 막대는 그 단계에서 빠진 몫, 파란 테두리 막대는 더해지는 몫, 검은 막대는 합계입니다.%s" % (기간, 덧), ""]
    L += P._표_1부(["계산 단계", "금액", "앞 단계에서 빠진 몫", "비교"], 줄들, ["l", "r", "r", "r"])
    L.append("")
    return L


def _찍(맥, k, 꼴):
    return 맥.수(k, 꼴) if isinstance(k, str) else 맥.식(k, 꼴)


import importlib


import 어투


def _P():
    return importlib.import_module("레터추정표")


def _n_안(x):
    try:
        return None if x is None or isinstance(x, bool) else float(x)
    except (TypeError, ValueError):
        return None


def 안(맥):
    return ((맥.원.get("파일") or {}).get("안정성장")) or {}


K = "파일:안정성장:%s"


def _해말(v):
    """「FY2025A」 → 「2025년」."""
    t = "%s" % (v or "")
    return ("%s년" % t[2:6]) if (t.startswith("FY") and t[2:6].isdigit()) else "최근 회계연도"


def 주식보상줄(맥):
    P = _P()
    v = 안(맥).get("주식보상") or {}
    if _n_안(v.get("판주당")) is None or _n_안(v.get("비율")) is None:
        return []
    Q = "파일:안정성장:주식보상:%s"
    두 = ("매출이 두 배가 되면 보상 비율은 %s 줄어듭니다. " % P.으로(맥.수(Q % "두배비", "퍼0"))) if _n_안(v.get("두배비")) is not None else ""
    w = _n_안(v.get("판변화"))
    크 = 맥.식(["음", Q % "판변화"], "퍼1") if (w or 0) < 0 else 맥.수(Q % "판변화", "퍼1")      # v27 — 방향은 낱말로(부호 대신)
    return ["주식보상비용은 %s 매출의 %s 이 비율이 영구기간까지 유지된다고 보지 않고, 매출이 커질수록 보상 비율이 줄어드는 경우를 계산했습니다. %s"
            "이 경우 영구기간 보상 비율은 %s이고, 주당가치는 %s 기준 시나리오보다 %s %s. 기존에 부여한 옵션 · RSU의 희석과 앞으로의 보상 비용은 그대로 두었습니다." % (
                _해말(v.get("해")), P.입니다(맥.수(Q % "비율", "퍼1")) + ".", 두, 맥.수(Q % "영구비율", "퍼1"),
                P.으로(맥.수(Q % "판주당", "주당")), 크, 어투.방향(w, "높습니다", "낮습니다", "같습니다")), ""]



if __name__ == "__main__":
    main_이()
