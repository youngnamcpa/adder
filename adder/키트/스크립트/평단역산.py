# -*- coding: utf-8 -*-
"""평단 역산 — 평가기준일 종가(P)와 독자가 입력한 평균 매입가(A, 선택)가 성립하려면 회사가 무엇을 이뤄야 하나.

  python 스크립트/평단역산.py <가정.json> [--평단 24000] [--낼 _raw/평단역산.json] [--화면]

  P      평가기준일 종가(원천 99 · 기준일 열). 없으면 입력 오류(2)
  A      --평단 을 주면 그 값. 안 주면 가정 곁 `_raw/역산_독자.json` 에서 종류 = 평단 인 첫 줄(옛 줄은 근거 글에 평단 표지가 든 줄).
         없으면 A 칸을 모두 비우고 P 만으로 선다. A 는 날짜로 굴리지 않는다(여러 날 산 값의 평균이라 날짜가 하나가 아니다)
  지렛대 넷(설정 `평단역산설정.json` 「지렛대」) — L1 매출 성장(영구 이익률 고정) · L2 성장이 멈춘 뒤 영업이익률 · L3 새 투자의 수익률(RONIC) ·
         L4 할인율. 한 번에 하나만 풀고 나머지는 기준 시나리오 값 그대로. 풀이마다 엔진에 다시 넣어 목표 가격(상대 `다시넣기허용`)을 확인한다
  견줌   필요값마다 회사 자신의 과거(지난 n해 가운데 m해 · k년 구간 j개 가운데 i개) · 비슷한 크기 회사들(국내 분위표 — 100곳 가운데 n곳) ·
         세 시나리오 값을 나란히 둔다. 판정하지 않는다
  차     지렛대마다 A − P. 「또는」 으로만 읽는다(더하지 않는다)
  곡선   둘씩 묶은 같은 가격 곡선(놓는 쪽 눈금은 회사 과거 값 + 세 시나리오). 놓은 값이 풀이 뒤에도 그대로인지 엔진으로 본다
  성립표 가격 여럿(종가 · 기준의 배수 · 비관값)마다 가정 하나씩 푼 값(`성립표`. 이용자가 가격을 넣지 않아도 선다)
  이정표 첫 연간 예측 해들의 매출(L1 풀이 판) · 영업이익률(목표마진 풀이 판)

낸 것: `_raw/평단역산.json` {형식 「평단역산/1」 · 가정해시 · 입력 · 지렛대 · 기준 · 과거 · 집단 · 차 · 곡선 · 이정표 · 알림}. 같은 입력이면 같은 바이트.
레터(장부 키 「평:」) · 듀엣(주식 감각 카드 · 투자자 문서)이 같은 함수(`셈`)로 같은 값을 쓴다.
**이 계산은 그 가격이 성립하는 조건과 그 조건이 과거에 얼마나 있었는지를 보이는 것이다. 그 가격이 맞는지, 무엇을 해야 하는지를 정하지 않는다.**
회사 · 업종 이름이 이 도구에 없다. 종료 코드 — 0 통과 · 2 입력 오류(종가 없음 · 스키마 오류).
"""
from __future__ import annotations

import argparse
import importlib
import io
import json
import re
import math
import os
import sys

여기 = os.path.dirname(os.path.abspath(__file__))
if 여기 not in sys.path:
    sys.path.insert(0, 여기)
민 = importlib.import_module("엔진.민감도")
from 엔진.계산 import 계산  # noqa: E402
from 엔진.공통 import 가정오류  # noqa: E402

try:
    from 종료코드 import 통과, 입력오류  # noqa: E402
except Exception:                                     # noqa: BLE001
    통과, 입력오류 = 0, 2

형식 = "평단역산/1"
설정파일 = os.path.join(여기, "평단역산설정.json")
독자파일 = os.path.join("_raw", "역산_독자.json")
낼파일 = os.path.join("_raw", "평단역산.json")
지렛대들 = ("L1", "L2", "L3", "L4")
표적들 = ("P", "A")
시나리오들 = ("비관", "기준", "낙관")


def 설정():
    with io.open(설정파일, encoding="utf-8") as f:
        return json.load(f)


말설정키 = ("금지말", "확률말", "금지꼴", "첫장표지")


def 말설정(설=None):
    """평단 절 · 카드 검사의 설정. 파일을 못 읽거나 목록이 비면 예외(조용한 빈 목록으로 검사를 끄지 않는다)."""
    설 = 설정() if 설 is None else 설
    빠짐 = [k for k in 말설정키 if not 설.get(k)]
    if 빠짐:
        raise ValueError("평단역산설정.json 에 %s 가 없거나 비었다 — 평단 검사를 돌리지 못했다" % " · ".join(빠짐))
    for 꼴 in list(설["금지꼴"]) + list(설["첫장표지"]):
        re.compile(꼴)
    return 설


def 말검사(글, 설=None, 확률=True):
    """글 한 조각에 든 평단 금지 낱말 · 금지꼴(도달 햇수 · 명령형 권유) · (확률=True 면) 확률말 — 걸린 조각 목록. 설정을 못 읽으면 예외."""
    설 = 말설정(설)
    걸 = [w for w in 설["금지말"] if w in 글]
    for 꼴 in 설["금지꼴"]:
        m = re.search(꼴, 글)
        if m:
            걸.append(m.group(0))
    if 확률:
        걸 += [w for w in 설["확률말"] if w in 글]
    return 걸


def _n(x):
    if x is None or isinstance(x, bool):
        return None
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return None if (math.isnan(v) or math.isinf(v)) else v


def _가운데(xs):
    xs = sorted(xs)
    if not xs:
        return None
    k = len(xs) // 2
    return xs[k] if len(xs) % 2 else (xs[k - 1] + xs[k]) / 2


# ────────────────────────────────────────────────────────────── 입력

def 종가(가정):
    try:
        return _n(민.종가(가정))
    except Exception:                                 # noqa: BLE001
        return None


def 평단찾기(자리, 설=None, 지정=None):
    """`_raw/역산_독자.json` 의 평단 줄 하나 → 가격 또는 None. 종류 = 평단 인 첫 줄. 종류 칸이 없는 옛 줄은 근거 글에 평단 표지가 들었을 때만."""
    설 = 설 or 설정()
    p = 지정 or (os.path.join(자리, 독자파일) if 자리 else None)
    if not p or not os.path.isfile(p):
        return None
    try:
        d = json.load(io.open(p, encoding="utf-8"))
    except (OSError, ValueError):
        return None
    목 = [x for x in (d.get("목록") or []) if isinstance(x, dict) and _n(x.get("주가")) and _n(x.get("주가")) > 0]
    for x in 목:
        if ("%s" % (x.get("종류") or "")).strip() == "평단":
            return _n(x["주가"])
    for x in 목:
        if not x.get("종류") and any(t in ("%s" % (x.get("근거") or "")) for t in 설.get("평단표지") or []):
            return _n(x["주가"])
    return None


# ────────────────────────────────────────────────────────────── 엔진 풀이

def 손잡이(가정, L, 설=None):
    설 = 설 or 설정()
    return 민.손잡이풀기(설["지렛대"][L], 가정)


def 지렛대값(R, L):
    """엔진 결과 R 에서 지렛대 L 의 값(표에 적는 값)."""
    요 = R["요약"]
    if L == "L1":
        return 민.매출CAGR(R)
    if L == "L2":
        return _n(요.get("영구기간영업이익률"))
    if L == "L3":
        return _n(요.get("영구ROIC"))
    return _n(요.get("예측기간WACC"))


def 풀기(가정, 목표, L, 설=None, R0=None):
    """지렛대 L 하나로 목표 주당가치를 푼다 → {값, 기준, 까닭 · 결과, 내재영구영업이익, 내재영구이익률, 비고, 다시넣기}.
    풀이를 엔진에 다시 넣어 목표가 나오지 않으면(상대 다시넣기허용) 값을 싣지 않는다."""
    설 = 설 or 설정()
    h = 손잡이(가정, L, 설)
    R0 = R0 or 계산(가정, "기준")
    낸 = {"기준": 지렛대값(R0, L)}
    r = 민.역산(가정, 목표, "기준", h)
    if not isinstance(r, dict) or r.get("값") is None:
        낸.update({"값": None, "까닭": (r or {}).get("까닭") or "풀이없음", "결과": (r or {}).get("결과") or "해당 없음"})
        if (r or {}).get("닿는끝"):
            낸["닿는끝"] = r["닿는끝"]
        return 낸
    try:
        a = 민.풀이가정(가정, h, r)
        R = 계산(a, "기준")
        주 = _n(R["요약"]["주당가치"])
    except (가정오류, ValueError, ZeroDivisionError, OverflowError) as e:
        낸.update({"값": None, "까닭": "계산실패", "결과": "다시 넣어 셈하지 못했다(%s)" % e})
        return 낸
    if not 민.다시넣기맞나(주, 목표):
        낸.update({"값": None, "까닭": "다시넣기어긋남", "결과": "풀이를 다시 넣은 주당가치 %s 가 목표 %s 와 다르다" % (주, 목표)})
        return 낸
    낸.update({"값": 지렛대값(R, L), "까닭": None, "다시넣기": 주,
              "내재영구영업이익": _n(R["2.DCF"]["43"]), "내재영구이익률": _n(R["요약"]["영구기간영업이익률"]),
              "내재매출CAGR": 민.매출CAGR(R)})
    비고 = 민.역산비고(h, 낸["값"], R0, 낸["기준"])
    if 비고:
        낸["비고"] = 비고
    return 낸


# ────────────────────────────────────────────────────────────── 여러 가격의 성립 조건

성립칸들 = ("매출", "이익률", "함께", "할인율")


def _성립칸값(R, 칸):
    """엔진 결과 R 에서 성립표 칸에 적는 값(매출 · 함께 = 예측기간 매출 연평균 증가율)."""
    return 지렛대값(R, {"이익률": "L2", "할인율": "L4"}.get(칸, "L1"))


def _성립풀기(가정, 목표, 칸, h, R0):
    """칸 하나. 돌려줌: {값, 이익률(그때 영구기간 영업이익률), 비고} 또는 {값: None, 까닭, 닿값, 닿주당}. 판정은 엔진 역산의 다시 넣기 하나다."""
    r = 민.역산(가정, 목표, "기준", h)
    if r.get("값") is not None:
        return {"값": _n(r["값"]), "이익률": _n(r.get("내재영구이익률")), "비고": 민.역산비고(h, r["값"], R0, r.get("적용값")), "다시넣기": _n(r.get("내재주당"))}
    낸 = {"값": None, "까닭": r.get("까닭"), "결과": r.get("결과")}
    끝 = r.get("닿는끝") or {}
    if _n(끝.get("값")) is not None and _n(끝.get("주당")) is not None:
        낸.update({"닿값": _n(끝["값"]), "닿주당": _n(끝["주당"])})
        if 칸 in ("매출", "함께"):                              # 가감 공간의 끝(더한 폭)을 표의 자(매출 증가율)로 옮긴다
            try:
                낸["닿값"] = _성립칸값(계산(민.움직이기(가정, dict(h, 방식="가산"), 끝["값"], "기준"), "기준"), 칸)
            except (가정오류, ValueError, ZeroDivisionError, OverflowError):
                낸.pop("닿값")
    return 낸


def 성립표(가정, 설=None):
    """「이 가격이 성립하려면」 표의 재료. 돌려줌: {"기준": {"가격", 칸: 값}, "줄": [{"종류": 종가 · 배수 · 비관, "배수", "가격", "칸": {칸: _성립풀기}}],
    "매출흔들": {"폭", "하", "상"}}. 레터(장부 키 「성립:」)와 듀엣이 같은 함수로 같은 값을 쓴다. 기준 주당가치가 0 이하이면 None."""
    설 = (설 or 설정())["성립표"]
    R0 = 계산(가정, "기준")
    기 = _n(R0["요약"]["주당가치"])
    if 기 is None or 기 <= 0:
        return None
    손 = {칸: 민.손잡이풀기(설["칸"][칸], 가정) for 칸 in 성립칸들}
    가격들 = [("종가", None, 종가(가정))] + [("배수", float(b), 기 * float(b)) for b in 설["가격배수"]]
    가격들.append(("비관", None, _n(계산(가정, "비관")["요약"]["주당가치"])))
    줄 = []
    for 종류, 배, 가격 in 가격들:
        if 가격 is None or 가격 <= 0:
            continue
        줄.append({"종류": 종류, "배수": 배, "가격": 가격, "칸": {칸: _성립풀기(가정, 가격, 칸, 손[칸], R0) for 칸 in 성립칸들}})
    낸 = {"기준": dict({칸: _성립칸값(R0, 칸) for 칸 in 성립칸들}, 가격=기), "줄": 줄}
    폭 = float(설["매출흔들폭"])
    흔 = {"폭": 폭}
    for 쪽, x in (("하", -폭), ("상", 폭)):
        try:
            흔[쪽] = _n(계산(민.움직이기(가정, dict(손["함께"], 방식="가산"), x, "기준"), "기준")["요약"]["주당가치"])
        except (가정오류, ValueError, ZeroDivisionError, OverflowError):
            흔[쪽] = None
    낸["매출흔들"] = 흔
    return 낸


# ────────────────────────────────────────────────────────────── 견줌

def 과거(가정, R0, 자리=None):
    """회사 자신의 과거 — {"해": [Y …], "이익률": {Y: m}, "성장창": [{"시작", "끝", "값"}], "창": k, "출처"}."""
    import 갭해석 as G                                     # noqa: PLC0415
    p = G.과거해(가정, R0, 자리)
    해 = p["해"]
    이 = {y: 해[y][1] / 해[y][0] for y in sorted(해) if 해[y][0] and 해[y][0] > 0 and 해[y][1] is not None}
    속 = R0["기간"]["속성"]
    연 = sum((속[c].get("년") or 0.0) for c in R0["기간"]["열"] if (속.get(c) or {}).get("구분") == "예측")
    k = max(1, int(round(연)))
    ys = sorted(y for y in 해 if 해[y][0] and 해[y][0] > 0)
    창 = []
    for y in ys:
        if y + k in 해 and 해[y + k][0] and 해[y + k][0] > 0 and all(z in 해 for z in range(y, y + k + 1)):
            창.append({"시작": y, "끝": y + k, "값": (해[y + k][0] / 해[y][0]) ** (1.0 / k) - 1})
    return {"해": sorted(이), "이익률": {str(y): 이[y] for y in sorted(이)}, "성장창": 창, "창": k, "출처": p["출처"]}


def 과거빈도(과, L, x, 설=None):
    """필요값 x 가 회사 과거에서 몇 번 있었나 — L2: {해수, 이상해} · L1: {창, 창수, 이상창, 최저, 가운데, 최고, 짧음}. 그 밖 None."""
    설 = 설 or 설정()
    x = _n(x)
    if x is None:
        return None
    if L == "L2":
        vs = list(과["이익률"].values())
        return {"해수": len(vs), "이상해": sum(1 for v in vs if v >= x - 1e-12)}
    if L == "L1":
        vs = [w["값"] for w in 과["성장창"]]
        낸 = {"창": 과["창"], "창수": len(vs), "이상창": sum(1 for v in vs if v >= x - 1e-12)}
        if vs:
            낸.update({"최저": min(vs), "가운데": _가운데(vs), "최고": max(vs)})
        낸["짧음"] = len(vs) < int((설.get("과거") or {}).get("최소창") or 3)
        return 낸
    return None


def 집단줄(가정, R0):
    """비슷한 크기 회사들의 분위 줄 — {"L1": {q…, 집단, 관측수, 창}, "L2": {…}} 또는 {"해당": False, "까닭"}. `갭해석.시장기대` 와 같은 줄 고르기."""
    import 갭해석 as G                                     # noqa: PLC0415
    import 기저율표 as T                                   # noqa: PLC0415
    통 = ("%s" % ((가정.get("메타") or {}).get("표시통화") or "")).upper()
    if 통 != "KRW" or G.관할(가정) != "KR":
        return {"해당": False, "까닭": "국내 상장사 분위표는 원화로 공시하는 국내 회사만 담는다. 이 회사에 맞는 표가 키트에 없다"}
    t = T.표읽기()
    _상한, 판 = T.고르기(t, (가정.get("메타") or {}).get("평가기준일"))
    if 판 is None:
        return {"해당": False, "까닭": "평가기준일에 맞는 분위표 판이 없다"}
    규모, _원, _해 = T.규모찾기(가정, t)
    최소 = int((t.get("공개문턱") or {}).get("관측") or t.get("최소관측") or 30)
    속 = R0["기간"]["속성"]
    연 = sum((속[c].get("년") or 0.0) for c in R0["기간"]["열"] if (속.get(c) or {}).get("구분") == "예측")
    창들 = sorted({r.get("창(년)") for r in 판.get("매출성장분위") or [] if r.get("창(년)")})
    아래창 = [w for w in 창들 if w <= 연 + 1e-9]
    창 = 아래창[-1] if 아래창 else (창들[0] if 창들 else None)
    낸 = {"해당": True, "규모": 규모}
    성 = T.성장줄(판, 창, 규모, 최소) if 창 else None
    이 = None
    for 이름 in (("같은 규모(%s)" % 규모) if 규모 else None, "전체"):
        r = T.이익률줄(판, 이름) if 이름 else None
        if r and _n(r.get("q50")) is not None and (r.get("관측수") or 0) >= 최소:
            이 = r
            break
    for L, 줄 in (("L1", 성), ("L2", 이)):
        if 줄:
            끝해 = 줄.get("창끝해") if L == "L1" else None
            낸[L] = {"q": {k: _n(줄.get(k)) for k in ("q10", "q25", "q50", "q75", "q90")}, "집단": 줄.get("집단"),
                    "관측수": 줄.get("관측수"), "회사수": 줄.get("회사수"), "창": 창 if L == "L1" else 5,
                    "끝해": list(끝해) if isinstance(끝해, (list, tuple)) and len(끝해) == 2 else None}
    return 낸


def 집단자리(집, L, x):
    """필요값 x 의 「100곳 가운데 n곳」 자리 → {"쪽", "곳"} 또는 None. 이익률이 0 밑이면 자리를 매기지 않는다(「적자」 꼴 따로)."""
    import 갭해석 as G                                     # noqa: PLC0415
    x = _n(x)
    줄 = (집 or {}).get(L) if isinstance(집, dict) else None
    if x is None or not 줄:
        return None
    if L == "L2" and x < 0:
        return {"쪽": "적자", "곳": None}
    자, p = G._분위자리(x, 줄["q"])
    return G._자리말(자, p, L)


def 할인율범위(가정, R0):
    """L4 의 견줌 — 무위험이자율(예측기간) · 대안 산정 방법의 예측기간 WACC 범위(가정에 숫자로 적힌 것만)."""
    rf = _n(((R0.get("WACC") or {}).get("예측기간") or {}).get("Rf"))
    대 = []
    try:
        import 자본비용옮기기 as _자                       # noqa: PLC0415
        입, _o, _a = _자.읽기(가정, None)
        for x in ((입 or {}).get("대안") or []) if isinstance(입, dict) else []:
            if isinstance(x, dict) and _n(x.get("예측기간WACC")) is not None:
                대.append(_n(x["예측기간WACC"]))
    except Exception:                                 # noqa: BLE001
        대 = []
    return {"Rf": rf, "대안하": min(대) if 대 else None, "대안상": max(대) if 대 else None}


# ────────────────────────────────────────────────────────────── 곡선 · 이정표

def 눈금(과, 기준값, L, 최대=6):
    """놓는 쪽 눈금 — 회사 과거 값(최저 · 가운데 · 최고) + 세 시나리오 값, 겹침 뺌(1e-9), 최대 개. 할인율은 세 시나리오만."""
    후 = []
    if L == "L2":
        vs = list(과["이익률"].values())
    elif L == "L1":
        vs = [w["값"] for w in 과["성장창"]]
    else:
        vs = []
    if vs:
        후 += [min(vs), _가운데(vs), max(vs)]
    후 += [기준값[s] for s in 시나리오들 if 기준값.get(s) is not None]
    낸 = []
    for v in 후:
        if v is not None and all(abs(v - w) > 1e-9 for w in 낸):
            낸.append(v)
    return sorted(낸[:최대])


def 등가눈금(가정, h, 자리=None, 설=None):
    """역산.py --등가 의 눈금 — RONIC 이면 None(엔진 기본 눈금). 영구 이익률 · 성장 · 할인율 손잡이는 회사 과거 값 + 세 시나리오(`눈금`),
    그 밖의 손잡이는 세 시나리오의 적용값."""
    설 = 설 or 설정()
    대상 = "%s" % (h.get("대상") or [""])[0]
    if 대상 == "영구ROIC":
        return None
    L = {"영구이익률가감": "L2", "213": "L2", "매출성장": "L1", "매출성장고정마진": "L1",
         "WACC.예측기간": "L4", "WACC.영구기간": "L4"}.get(대상)
    R = {s: 계산(가정, s) for s in 시나리오들}
    if L is None:
        return sorted({v for v in (_n(민.적용값(가정, h, s, R[s])) for s in 시나리오들) if v is not None})
    과 = 과거(가정, R["기준"], 자리)
    return 눈금(과, {s: 지렛대값(R[s], L) for s in 시나리오들}, L, int((설.get("곡선") or {}).get("최대점") or 6))


def 곡선(가정, 목표들, 과, 기준, 설=None, R0=None):
    """둘씩 묶은 같은 가격 곡선 → [{"놓음", "풂", "줄": [{"놓은값", "P", "A"}]}]. 놓은 값이 풀이 뒤 그대로가 아니면 그 칸은 None 과 까닭."""
    설 = 설 or 설정()
    R0 = R0 or 계산(가정, "기준")
    c = 설.get("곡선") or {}
    쌍 = [list(x) for x in c.get("쌍") or []]
    if abs(_n(R0["요약"]["영구ROIC"]) - _n(R0["요약"]["영구기간WACC"])) > 1e-9 and c.get("RONIC쌍"):
        쌍.append(list(c["RONIC쌍"]))
    낸 = []
    for 놓, 풂 in 쌍:
        눈 = 눈금(과, 기준[놓], 놓, int(c.get("최대점") or 6))
        줄 = [{"놓은값": v} for v in 눈]
        for t, 목표 in 목표들.items():
            try:
                e = 민.등가곡선(가정, 목표, "기준", 축=손잡이(가정, 풂, 설), 함께=손잡이(가정, 놓, 설), 값들=눈)
            except (ValueError, 가정오류) as ex:
                e = {"줄": [{"결과": "%s" % ex} for _ in 눈]}
            for 한, r in zip(줄, e["줄"]):
                v = _n(r.get("값"))                         # 성장 손잡이(가감 공간)의 값 = 내재 매출 CAGR
                한[t] = v
                if v is None:
                    한[t + "까닭"] = r.get("결과") or "해당 없음"
        낸.append({"놓음": 놓, "풂": 풂, "줄": 줄})
    return 낸


def _해들(R, 해수):
    """첫 해수 개 연간 예측 해 → [(회계연도, [열 …])]. 잔여 기간 열이 있으면 그 회계연도는 누계 실적 열 + 잔여 예측 열."""
    속 = R["기간"]["속성"]
    열 = R["기간"]["열"]
    해 = {}
    for c in 열:
        a = 속.get(c) or {}
        if a.get("회계연도") is None or a.get("구분") not in ("예측", "실적"):
            continue
        해.setdefault(int(a["회계연도"]), []).append(c)
    예해 = sorted({int((속.get(c) or {})["회계연도"]) for c in 열 if (속.get(c) or {}).get("구분") == "예측" and (속.get(c) or {}).get("회계연도") is not None})
    낸 = []
    for y in 예해[:해수]:
        cs = [c for c in 해[y] if (속[c].get("구분") == "예측") or (속[c].get("종류") == "누계")]
        if R["기간"]["자리"].get("누계") in 해[y] and R["기간"]["자리"]["누계"] not in cs:
            cs.append(R["기간"]["자리"]["누계"])
        낸.append((y, cs))
    return 낸


def _해값(R, cs):
    D = R["2.DCF"]
    매 = sum(_n((D["11"] or {}).get(c)) or 0.0 for c in cs)
    영 = sum(_n((D["15"] or {}).get(c)) or 0.0 for c in cs)
    return 매, (영 / 매 if 매 else None)


def 이정표(가정, 목표들, 설=None, R0=None):
    """첫 연간 예측 해들의 매출(L1 풀이 판) · 영업이익률(목표마진 풀이 판) — {"해": [Y …], "기준": {Y: {매출, 이익률}}, "P": {…}, "A": {…}}."""
    설 = 설 or 설정()
    R0 = R0 or 계산(가정, "기준")
    해수 = int((설.get("이정표") or {}).get("해수") or 2)
    해들 = _해들(R0, 해수)
    낸 = {"해": [y for y, _c in 해들], "기준": {}}
    for y, cs in 해들:
        매, 이 = _해값(R0, cs)
        낸["기준"][str(y)] = {"매출": 매, "이익률": 이}
    h성 = 손잡이(가정, "L1", 설)
    h마 = 민.손잡이풀기("목표마진", 가정)
    for t, 목표 in 목표들.items():
        한 = {}
        for 무엇, h in (("매출", h성), ("이익률", h마)):
            try:
                r = 민.역산(가정, 목표, "기준", h)
                a = 민.풀이가정(가정, h, r)
                R = 계산(a, "기준") if a is not None else None
            except (가정오류, ValueError):
                R = None
            for y, cs in 해들:
                한.setdefault(str(y), {})[무엇] = _해값(R, cs)[0 if 무엇 == "매출" else 1] if R is not None else None
        낸[t] = 한
    return 낸


# ────────────────────────────────────────────────────────────── 묶음

def 셈(가정, 가격들, 자리=None, 설=None):
    """가격들 = {"P": 가격, "A": 가격 또는 None} → 평단 역산 묶음(dict). 같은 입력이면 같은 값(시각 · 경로를 담지 않는다)."""
    import 가정해시                                        # noqa: PLC0415
    설 = 설 or 설정()
    목표들 = {t: _n(가격들.get(t)) for t in 표적들 if _n(가격들.get(t)) and _n(가격들.get(t)) > 0}
    R = {s: 계산(가정, s) for s in 시나리오들}
    R0 = R["기준"]
    주수 = _n(R0["요약"]["주주가치"]) / _n(R0["요약"]["주당가치"]) if _n(R0["요약"]["주당가치"]) else None
    기준 = {L: {s: 지렛대값(R[s], L) for s in 시나리오들} for L in 지렛대들}
    과 = 과거(가정, R0, 자리)
    집 = 집단줄(가정, R0)
    낸 = {"형식": 형식, "가정해시": 가정해시.전체(가정), "입력": {t: 목표들.get(t) for t in 표적들},
         "기준주당": {s: _n(R[s]["요약"]["주당가치"]) for s in 시나리오들}, "기준": 기준,
         "과거": {"해": 과["해"], "이익률": 과["이익률"], "성장창": 과["성장창"], "창": 과["창"], "출처": 과["출처"]},
         "집단": {k: v for k, v in 집.items()}, "할인율": 할인율범위(가정, R0), "지렛대": {}, "알림": []}
    for t, 목표 in 목표들.items():
        낸["지렛대"][t] = {}
        for L in 지렛대들:
            r = 풀기(가정, 목표, L, 설, R0)
            r["과거"] = 과거빈도(과, L, r.get("값"), 설)
            r["집단"] = 집단자리(집, L, r.get("값"))
            낸["지렛대"][t][L] = r
    차 = {}
    if "A" in 목표들 and "P" in 목표들:
        for L in 지렛대들:
            a, p = _n(낸["지렛대"]["A"][L].get("값")), _n(낸["지렛대"]["P"][L].get("값"))
            차[L] = (a - p) if (a is not None and p is not None) else None
        a, p = _n(낸["지렛대"]["A"]["L2"].get("내재영구영업이익")), _n(낸["지렛대"]["P"]["L2"].get("내재영구영업이익"))
        차["L2영업이익"] = (a - p) if (a is not None and p is not None) else None
        차["주주가치"] = (목표들["A"] - 목표들["P"]) * 주수 if 주수 else None
        차["A이하"] = 목표들["A"] <= 목표들["P"]
        비, 낙 = 낸["기준주당"]["비관"], 낸["기준주당"]["낙관"]
        차["A범위안"] = bool(비 is not None and 낙 is not None and min(비, 낙) <= 목표들["A"] <= max(비, 낙))
    낸["차"] = 차
    낸["곡선"] = 곡선(가정, 목표들, 과, 기준, 설, R0)
    낸["이정표"] = 이정표(가정, 목표들, 설, R0)
    if (((가정.get("구조") or {}).get("투자") or {}).get("성장규칙") or "없음") != "매출자본비율":
        낸["알림"].append("성장투자규칙없음")
    if "A" not in 목표들:
        낸["알림"].append("평단없음")
    return 낸


def 짓기(가정경로, 평단=None, 설=None):
    """가정 파일 → (가정, 묶음). 평단을 안 주면 곁 `_raw/역산_독자.json` 에서 찾는다."""
    with io.open(가정경로, encoding="utf-8") as f:
        가정 = json.load(f)
    자리 = os.path.dirname(os.path.abspath(가정경로))
    P = 종가(가정)
    if not P or P <= 0:
        raise ValueError("평가기준일 종가(원천 99)가 없다")
    A = _n(평단) if 평단 is not None else 평단찾기(자리, 설)
    return 가정, 셈(가정, {"P": P, "A": A}, 자리, 설)


def 쓰기(곳, 묶음):
    os.makedirs(os.path.dirname(os.path.abspath(곳)) or ".", exist_ok=True)
    with io.open(곳, "w", encoding="utf-8", newline="\n") as f:
        json.dump(묶음, f, ensure_ascii=False, indent=1, sort_keys=True)
        f.write("\n")


def _퍼(v, 자=2):
    return "-" if _n(v) is None else ("%." + str(자) + "f%%") % (v * 100)


이름말 = {"L1": "매출 연평균 증가율(영업이익률은 해마다 기준 그대로)", "L2": "성장이 멈춘 뒤 영업이익률", "L3": "새 투자 100 으로 해마다 버는 돈", "L4": "할인율"}


def 화면(묶음):
    L = ["평단 역산 · P %s · A %s" % (묶음["입력"].get("P"), 묶음["입력"].get("A") or "-")]
    for Lk in 지렛대들:
        줄 = ["  %-24s 기준 %s" % (이름말[Lk], _퍼(묶음["기준"][Lk]["기준"]))]
        for t in 표적들:
            r = (묶음["지렛대"].get(t) or {}).get(Lk)
            if r:
                줄.append("%s %s" % (t, _퍼(r.get("값")) if r.get("값") is not None else r.get("결과")))
        L.append(" · ".join(줄))
    if 묶음.get("차"):
        L.append("  차(A − P, 또는): " + " · ".join("%s %s" % (k, _퍼(묶음["차"].get(k))) for k in 지렛대들))
    L.append("  그 가격이 성립하는 조건과 그 조건이 과거에 얼마나 있었는지를 보인 것이다. 그 가격이 맞는지 판단한 결과가 아니다")
    return "\n".join(L)


def main(argv=None):
    ap = argparse.ArgumentParser(allow_abbrev=False, description="평단 역산(지렛대 넷 · 과거 · 집단 · 곡선 · 이정표)")
    ap.add_argument("가정")
    ap.add_argument("--평단", type=float, default=None, help="평균 매입가(주당 금액 단위). 안 주면 _raw/역산_독자.json 의 평단 줄")
    ap.add_argument("--낼", default=None, help="결과 파일(기본: 가정 곁 _raw/평단역산.json)")
    ap.add_argument("--화면", action="store_true")
    a = ap.parse_args(argv)
    try:
        import dcf엔진 as E                                  # noqa: PLC0415
        with io.open(a.가정, encoding="utf-8") as f:
            오류, _경 = E.검증(json.load(f))
        if 오류:
            raise ValueError("가정이 스키마를 어깁니다 — " + " / ".join(오류[:3]))
        if a.평단 is not None and a.평단 <= 0:
            raise ValueError("평단이 0 이하입니다")
        _가정, 묶음 = 짓기(a.가정, a.평단)
    except (ValueError, OSError, 가정오류) as e:
        sys.stderr.write("평단 역산 입력 오류 — %s\n" % e)
        print("건너뜀 — %s" % e)
        return 입력오류
    곳 = a.낼 or os.path.join(os.path.dirname(os.path.abspath(a.가정)), 낼파일)
    쓰기(곳, 묶음)
    if a.화면:
        print(화면(묶음))
    print("평단 역산 — %s" % 곳)
    return 통과


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:                                 # noqa: BLE001
        pass
    sys.exit(main())
