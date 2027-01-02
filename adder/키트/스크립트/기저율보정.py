# -*- coding: utf-8 -*-
"""기저율보정: J03-R(첫 두 해 매출 근거) · Q1-구분 · J29 가 같이 쓰는 셈법. 매출 성장 질문(Q2)은 판 1.42 에서 지웠다.

  닻만       첫 두 해 닻. 관측.가이던스(그 해 매출 증가율 범위 가운데, 공표일이 평가기준일 이하) · 관측.수주잔고 · 추세 B 순서(J03-R 닻순서).
             추세 B 는 잰 회계연도가 첫 예측 해와 같을 때만 그 해에 쓰고 둘째 해는 추세 B 와 엔진의 그 해 증가율 사이(J03-R 감쇠).
             사이클 판정 「예」 면 쓰지 않는다. 재료가 없는 해는 엔진의 그 해 증가율 그대로(종류 「현행」).
  배선       해마다 배율 m 을 찾아 세 시나리오의 매출 구분 줄에 곱한다. 증가율 경로 구분은 물량 증가율 줄을 (1 + g) × m - 1 로,
             수준 경로 판매량 직접 구분은 물량 줄을 누적 배율로, 기타(6)는 매출 조정 계수 줄을 누적 배율로 곱한다.
             능력 · 저량 구분이 있으면 배선하지 않는다. 영구기간 영업이익률이 규칙표 「이익률급변폭」 넘게 움직이면 오류.
  매출구분답 · 공시갈래   Q1 답 읽기와 공시 갈래 질문.

판단값은 `판단규칙표.json` 에만 있다. 이 파일은 셈법만 가진다. 가정 파일은 쓰지 않는다.
"""
from __future__ import annotations

import contextlib
import copy
import hashlib
import io
import json
import math
import os
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:                                    # noqa: BLE001
    pass

여기 = os.path.dirname(os.path.abspath(__file__))
if 여기 not in sys.path:
    sys.path.insert(0, 여기)

시나리오들 = ("비관", "기준", "낙관")
허용 = 1e-12                                          # 배율 되풀이를 멈추는 증가율 차(셈 정밀도. 판단값이 아니다)
최대바퀴 = 40


def _n(x):
    if isinstance(x, bool) or x is None:
        return None
    if isinstance(x, (int, float)):
        return float(x) if math.isfinite(x) else None
    return None


def 카드(표, 번호):
    return next((c for c in 표["카드"] if c["번호"] == 번호), None)


def 파일해시(p):
    try:
        with io.open(p, "rb") as f:
            return hashlib.sha256(f.read()).hexdigest()[:16]
    except OSError:
        return None


# ── 엔진 · 회계연도 축 ──────────────────────────────────

def 엔진셈(가정):
    """세 시나리오 결과. 엔진 경보는 화면에 내지 않는다. 못 돌면 예외."""
    import dcf엔진 as e                               # noqa: PLC0415
    g = copy.deepcopy(가정)
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        e.검증하고죽기(g, 경보출력=False)
        return e.세시나리오(g)


def 연간축(결과):
    """돌려줌: {"해": [Y0, Y1..YN], "열": {Y: 연간예측 열 ID}, "예측열": [...], "영구": 열 ID}. 연간 예측 열이 없으면 None."""
    속 = 결과["기간"]["속성"]
    연간 = [c for c, a in 속.items() if a.get("종류") == "연간예측"]
    if not 연간:
        return None
    해 = [int(속[c]["회계연도"]) for c in 연간]
    return {"해": [해[0] - 1] + 해, "열": dict(zip(해, 연간)),
            "예측열": [c for c, a in 속.items() if a.get("구분") == "예측"],
            "영구": 결과["기간"]["자리"].get("영구")}


def 해매출(결과):
    """{회계연도: 매출 합}. 4번 54 를 영구 열을 빼고 회계연도로 더한다."""
    줄 = (결과.get("4.Sales") or {}).get("54") or {}
    합 = {}
    for c, a in 결과["기간"]["속성"].items():
        if a.get("구분") == "영구기간" or a.get("회계연도") is None:
            continue
        합[int(a["회계연도"])] = 합.get(int(a["회계연도"]), 0.0) + (_n(줄.get(c)) or 0.0)
    return 합


def 성장(결과, a, b):
    """연간 축의 a 번째 해에서 b 번째 해까지 매출 연평균 증가율(0 = 앞 회계연도 · 「끝」 = 마지막 예측 해). 못 세면 None."""
    축 = 연간축(결과)
    if not 축:
        return None
    N = len(축["해"]) - 1
    a = N if a == "끝" else int(a)
    b = N if b == "끝" else int(b)
    if not (0 <= a < b <= N):
        return None
    해 = 해매출(결과)
    x, y = 해.get(축["해"][a]), 해.get(축["해"][b])
    if not x or y is None or x <= 0 or y <= 0:
        return None
    return (y / x) ** (1.0 / (b - a)) - 1.0


# ── 기준 부류 · k ──────────────────────────────────────


# ── 사람 답 ─────────────────────────────────────────────

def _근거확인(회차, 근거, 자리, 키=None):
    """돌려줌: (참거짓, 까닭, {상대경로: 해시}). 키(사람답 칸 · 「매출구분」)의 질문 번호(「Q1」)로 시작하는 답 줄이 `## 원문` 에 있으면
    파일 전체가 아니라 그 답 줄의 해시를 적는다({상대경로#Q1: 줄해시}) — 같은 파일에 다른 답 줄을 더해도 모형 닫힘이 다시 열리지 않는다."""
    상대 = ("%s" % (근거 or "")).strip().replace("\\", "/")
    if not 상대:
        return False, "근거 파일이 적히지 않았다", {}
    if not 상대.startswith(자리) or ".." in 상대.split("/"):
        return False, "근거가 %s 아래가 아니다(%s)" % (자리, 상대), {}
    p = os.path.join(회차, *상대.split("/"))
    h = 파일해시(p)
    if not h:
        return False, "근거 파일이 없다(%s)" % 상대, {상대: "없음"}
    if 키:
        import 닫힘판정 as _닫                              # noqa: PLC0415
        try:
            글 = io.open(p, encoding="utf-8").read()
        except (OSError, UnicodeDecodeError):
            글 = ""
        for 표 in (_닫.질문번호(키), 키):
            줄 = _닫.답줄찾기(글, 표) if 표 else None
            if 줄:
                return True, "근거 답 줄 있음(%s)" % 표, {"%s#%s" % (상대, 표): _닫.줄해시(줄)}
    return True, "근거 파일 있음", {상대: h}


def 공시갈래(가정, 회차):
    """공시가 나눈 매출 갈래. 돌려줌: {수, 이름[], 출처, 실적{이름: {기간: 금액}}, 합친까닭}. 가정 `관측.매출스트림.공시갈래수`(지역 같은 제외 갈래를 뺀 수)가 먼저고
    없으면 `_raw/매출구분판정.json`. 금액은 판정 파일의 `공시갈래실적` 에 옮겨 적었을 때만 있다."""
    관 = (가정.get("관측") or {}).get("매출스트림")
    관 = 관 if isinstance(관, dict) else {}
    try:
        with io.open(os.path.join(회차 or "", "_raw", "매출구분판정.json"), encoding="utf-8") as f:
            판 = json.load(f)
    except (OSError, ValueError):
        판 = {}
    판 = 판 if isinstance(판, dict) else {}
    수 = _n(관.get("공시갈래수"))
    수 = _n(판.get("공시갈래수")) if 수 is None else 수
    뺀 = sum(int(_n(x.get("수")) or 1) if isinstance(x, dict) else 1 for x in 관.get("공시갈래_제외") or []) if isinstance(관.get("공시갈래_제외"), list) else 0
    return {"수": max(int(수) - 뺀, 0) if 수 is not None else None, "이름": ["%s" % x for x in 판.get("공시갈래") or []], "출처": 판.get("공시갈래_출처"),
            "실적": 판.get("공시갈래실적") if isinstance(판.get("공시갈래실적"), dict) else {}, "합친까닭": 판.get("합친까닭")}


def 매출구분답(가정, 회차, 표):
    """Q1. 돌려줌: {있음, 답, 판정, 멈춤, 원료, 구분수}. 이 판은 구조를 바꾸지 않고 맞는지만 본다."""
    카 = 카드(표, "Q1-구분")
    문 = 카["문턱"]
    구분 = [x for x in ((가정.get("구조") or {}).get("매출구분") or []) if isinstance(x, dict)]
    번호들 = {int(x.get("번호") or 0) for x in 구분}
    답 = ((가정.get("판단모형") or {}).get("사람답") or {}).get("매출구분")
    낸 = {"있음": 답 is not None, "답": 문["기본"], "판정": "답 없음. 기본(%s)" % 문["기본"], "멈춤": False, "원료": {}, "구분수": len(구분)}
    if 답 is None:
        return 낸
    if not isinstance(답, dict):
        낸.update(판정="답 꼴이 사전이 아니다", 멈춤=True)
        return 낸
    됨, 까, 원 = _근거확인(회차, 답.get("근거"), 문["근거자리"], "매출구분")
    낸["원료"] = 원
    if not 됨:
        낸.update(판정="사람 답 근거 확인 실패: %s" % 까, 멈춤=True)
        return 낸
    import 닫힘판정 as _닫                                  # noqa: PLC0415
    a = _닫.답풀기("매출구분", 답.get("답"))             # 표지 「(가)」 · 선택지 글도 읽는다
    if a not in 문["답들"]:
        낸.update(판정="답이 %s 가운데가 아니다(%s)" % (" · ".join(문["답들"]), a), 멈춤=True)
        return 낸
    낸["답"] = a
    if a == "이대로":
        갈 = 공시갈래(가정, 회차)
        합친 = 갈["수"] and 갈["수"] > len(구분)
        까닭 = ("%s" % (((가정.get("관측") or {}).get("매출스트림") or {}).get("합친까닭") or 갈["합친까닭"] or "")).strip()
        낸["원료"] = dict(낸["원료"], 공시갈래=[갈["수"], len(구분), bool(까닭)])
        if 합친 and len(까닭) < 20:
            낸.update(판정="공시는 매출을 %d갈래로 나누는데 모델은 %d개다. 합친 까닭이 없어 「이대로」 가 서지 않는다(관측.매출스트림.합친까닭 에 20자 이상 적거나 구분을 나눈다)"
                     % (갈["수"], len(구분)), 멈춤=True)
        elif 합친:
            낸["판정"] = "공시 %d갈래를 모델 %d개로 합침. 까닭: %s" % (갈["수"], len(구분), 까닭[:120])
        else:
            낸["판정"] = "공시 갈래 그대로. 지금 구조와 같음"
    elif a == "합친다":
        묶 = 답.get("합칠") or []
        틀 = [x for 무리 in 묶 for x in (무리 if isinstance(무리, list) else [무리]) if int(x) not in 번호들]
        if not 묶 or 틀:
            낸.update(판정="합칠 갈래 번호가 지금 구조에 없다(%s)" % 틀, 멈춤=True)
        else:
            낸["판정"] = "구조 변경 필요(합침 %s). 매출구분초안.py 로 구조를 다시 짓는다" % 묶
    else:
        나눌 = 답.get("나눌") or []
        틀 = [x.get("번호") for x in 나눌 if not isinstance(x, dict) or int(x.get("번호") or 0) not in 번호들]
        새 = sum(len(x.get("새이름") or []) for x in 나눌 if isinstance(x, dict))
        if not 나눌 or 틀:
            낸.update(판정="나눌 갈래 번호가 지금 구조에 없다(%s)" % 틀, 멈춤=True)
        elif len(번호들) - len(나눌) + 새 > int(문["갈래상한"]):
            낸.update(판정="나눈 뒤 갈래가 %d 개를 넘는다" % int(문["갈래상한"]), 멈춤=True)
        else:
            낸["판정"] = "구조 변경 필요(나눔). 비중은 모형이 공시 · 리포트에서 찾는다. 매출구분초안.py 로 구조를 다시 짓는다"
    return 낸


# ── 닻(J03-R) ──────────────────────────────────────────

def _추세B(가정, 가정경로):
    관 = ((가정.get("관측") or {}).get("근거리추세") or {})
    if isinstance(관, dict) and _n(관.get("추세B")) is not None:
        return _n(관["추세B"]), "관측.근거리추세.추세B(%s)" % (관.get("출처") or "출처 미기재")
    try:
        import 자체검사 as 검                          # noqa: PLC0415
        옛 = 검._가정곳
        검._가정곳 = 가정경로
        try:
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                return 검.근거리추세(copy.deepcopy(가정))
        finally:
            검._가정곳 = 옛
    except Exception as e:                               # noqa: BLE001
        return None, "추세 B 를 못 셌다(%s)" % type(e).__name__


def _해이름(v):
    s = "%s" % (v or "")
    d = "".join(ch for ch in s if ch.isdigit())
    return int(d[:4]) if len(d) >= 4 else None


def 추세B해(가정, R기준):
    """추세 B 가 잰 회계연도. 관측.근거리추세.해가 있으면 그 해, 없으면 엔진 기준일 열(재무기준일이 든 열)의 회계연도."""
    관 = ((가정.get("관측") or {}).get("근거리추세") or {})
    if isinstance(관, dict) and _해이름(관.get("해")):
        return _해이름(관["해"])
    c = R기준["기간"]["자리"].get("기준일")
    a = R기준["기간"]["속성"].get(c) or {}
    return int(a["회계연도"]) if a.get("회계연도") is not None else None


def 사이클인가(가정, 가정경로):
    """사람 사이클 답(사람 답 파일이 선 것)이 있으면 그 답, 없으면 `정상화.사이클판정`. 돌려줌: 참 · 거짓 · None.
    사람 칸은 판단모형 `_사이클` 과 같은 규칙(`닫힘판정.사람칸읽기`)으로 읽는다. 근거 없는 옛 문자열은 받지 않는다."""
    import 닫힘판정 as _닫                                  # noqa: PLC0415
    원 = ((가정.get("판단모형") or {}).get("사람답") or {}).get("사이클")
    회차 = os.path.dirname(os.path.abspath(가정경로)) if 가정경로 else None
    사람 = _닫.사람칸읽기(원, 회차, "사이클")[0]
    if 사람 in ("예", "아니오"):
        return 사람 == "예"
    try:
        import 정상화 as _정                               # noqa: PLC0415
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return _정.사이클판정(copy.deepcopy(가정), 가정경로).get("사이클")
    except Exception:                                    # noqa: BLE001
        return None


자료없는종류 = ("현행",)


def 닻들(가정, 가정경로, 표, 축, 해매, R기준=None):
    """첫 두 해의 닻. 돌려줌: {1: {값, 종류, 출처}, 2: {...}, "추세B": (값, 출처), "추세B해", "추세B쓰임"}. 재료가 없는 해는 종류 「현행」(엔진의 그 해 증가율).
    추세 B 는 잰 해가 첫 예측 해와 같을 때만 그 해에 쓰고(둘째 해는 추세 B 와 엔진의 그 해 증가율의 감쇠 가운데), 잰 해가 둘째 예측 해면 그 해에만 쓴다.
    잰 해가 앞 회계연도(잔여 열이 든 해)면 쓰지 않는다(그 해 성장이 평가 모형에 이미 들어 있다).
    사이클 판정이 「예」 이고 규칙표 「사이클이면추세B」 가 「안씀」 이면 쓰지 않는다."""
    카 = 카드(표, "J03-R")
    문 = 카["문턱"]
    평가 = "%s" % ((가정.get("메타") or {}).get("평가기준일") or "")
    관 = 가정.get("관측") or {}
    tB, tB출 = _추세B(가정, 가정경로)
    원tB = tB
    tY = 추세B해(가정, R기준) if R기준 is not None else None
    쓰임 = "재료 없음"
    if tB is not None:
        if not 축 or tY not in 축["해"][1:3]:
            쓰임 = "잰 해 %s 가 첫 두 예측 해가 아니라 쓰지 않음(그 해 성장은 평가 모형에 이미 들어 있다)" % tY
            tB = None
        elif 문.get("사이클이면추세B") == "안씀" and 사이클인가(가정, 가정경로):
            쓰임 = "사이클 판정 예라 쓰지 않음"
            tB = None
        else:
            쓰임 = "잰 해 %s 에 씀" % tY
    낸 = {"추세B": (원tB, tB출), "추세B해": tY, "추세B쓰임": 쓰임}

    def 현(t):
        앞, 지금 = 해매.get(축["해"][t - 1]), 해매.get(축["해"][t])
        return (지금 / 앞 - 1.0) if 앞 and 지금 is not None else None
    for t in (1, 2):
        if not 축 or t >= len(축["해"]):
            continue
        Y = 축["해"][t]
        고 = None
        for 닻 in 문["닻순서"]:
            if 닻 == "가이던스":
                for x in 관.get("가이던스") or []:
                    if not isinstance(x, dict) or _해이름(x.get("기간")) != Y:
                        continue
                    if 평가 and "%s" % (x.get("공표일") or "9999") > 평가:
                        continue
                    lo, hi = _n(x.get("하한")), _n(x.get("상한"))
                    if lo is not None and hi is not None:
                        고 = {"값": (lo + hi) / 2.0, "종류": "가이던스", "출처": "%s" % (x.get("출처") or "출처 미기재")}
                        break
            elif 닻 == "수주잔고":
                for x in 관.get("수주잔고") or []:
                    if not isinstance(x, dict) or _해이름(x.get("기간")) != Y:
                        continue
                    v = _n(x.get("증가율"))
                    앞 = 해매.get(축["해"][t - 1]) if t == 1 else None
                    if v is None and _n(x.get("매출")) is not None and 앞:
                        v = _n(x.get("매출")) / 앞 - 1
                    if v is not None:
                        고 = {"값": v, "종류": "수주잔고", "출처": "%s" % (x.get("출처") or "출처 미기재")}
                        break
            elif 닻 == "추세B" and tB is not None:
                if Y == tY:
                    고 = {"값": tB, "종류": "추세B", "출처": tB출}
                elif t == 2 and 축["해"][1] == tY and 현(2) is not None:
                    고 = {"값": tB + float(문["감쇠"]) * (현(2) - tB), "종류": "추세B 감쇠", "출처": tB출}
            if 고:
                break
        낸[t] = 고 or {"값": 현(t), "종류": "현행", "출처": "회사 전망 · 받아 둔 주문 · 최근 추세 없음. 지금 엔진의 그 해 증가율(배율 1)"}
    return 낸


# ── 목표 · 배선 ─────────────────────────────────────────


def 옮길줄(가정):
    """[(구분 번호, 종류 「증가율」 · 「수준」, 줄 번호)]. 합계 경로(상위)는 뺀다."""
    낸 = []
    for x in ((가정.get("구조") or {}).get("매출구분") or []):
        if not isinstance(x, dict):
            continue
        s = int(x.get("번호") or 0)
        경 = x.get("경로") or "증가율"
        if 경 == "증가율":
            낸.append((s, "증가율", "70" if s == 6 else "%d" % (30 + 8 * (s - 1))))
        elif 경 == "수준":
            량 = ["%d" % (600 + 10 * s), "%d" % (600 + 10 * s + 1)]
            if s == 6:
                낸.append((s, "수준", "%d" % (600 + 10 * s + 4)))   # 기타(수준): 매출 조정 계수(비면 1). 물량이 없다
            elif (x.get("판매량산정") or "직접") == "직접" and _행칸(가정, 량[0]):
                낸.append((s, "물량", 량[0]))                # 판매량 직접: 물량 줄(기간 평균 · 기말)을 누적 배율로. 물량에 묶인 원가가 따라온다
                if _행칸(가정, 량[1]):
                    낸.append((s, "물량", 량[1]))
            else:
                낸.append((s, "못옮김", x.get("판매량산정") or "직접"))   # 능력 · 저량: 원가 · 능력 · 투자가 따라오게 옮기는 셈이 없다
    return 낸


def _행칸(가정, 줄):
    """줄의 시나리오별 칸 사전 묶음 [(시나리오 키, 사전)]. 공통이면 [("공통", …)]. 줄이 없으면 []."""
    원 = (가정.get("가정") or {}).get(줄)
    if not isinstance(원, dict):
        return []
    if "공통" in 원 and isinstance(원["공통"], dict):
        return [("공통", 원["공통"])]
    return [(s, 원[s]) for s in 시나리오들 if isinstance(원.get(s), dict)]


def 곱하기(가정, m, 축, 줄들, 원래=None):
    """배율 m {t: 배율}을 곱한 사본과 쓴 칸 [[자리, 값]]. 원래 = 배율을 곱할 밑 가정(없으면 가정)."""
    밑 = 원래 if 원래 is not None else 가정
    g = copy.deepcopy(밑)
    칸 = []
    t열 = {축["열"][Y]: t for t, Y in enumerate(축["해"]) if t >= 1}
    누적, 끝누적 = {}, 1.0
    c누 = 1.0
    for c in 축["예측열"]:
        if c in t열:
            c누 *= m.get(t열[c], 1.0)
        누적[c] = c누
    끝누적 = c누
    for s, 종, 줄 in 줄들:
        if 종 == "증가율":
            묶 = _행칸(g, 줄)
            for 시, 칸들 in 묶:
                for c, t in t열.items():
                    v = _n(칸들.get(c))
                    if v is None:
                        continue
                    새 = (1.0 + v) * m.get(t, 1.0) - 1.0
                    칸들[c] = 새
                    칸.append([["가정", 줄, 시, c], 새])
        elif 종 == "물량":
            for 시, 칸들 in _행칸(g, 줄):
                for c in list(칸들):
                    v = _n(칸들.get(c))
                    if v is None or (c not in 누적 and c != 축["영구"]):
                        continue
                    새 = v * (끝누적 if c == 축["영구"] else 누적[c])
                    칸들[c] = 새
                    칸.append([["가정", 줄, 시, c], 새])
        else:
            묶 = _행칸(g, 줄)
            if not 묶:                                   # 줄이 없으면(비면 1) 시나리오마다 새로 짓는다
                g.setdefault("가정", {})[줄] = {시: {} for 시 in 시나리오들}
                묶 = _행칸(g, 줄)
            열들 = list(축["예측열"]) + ([축["영구"]] if 축["영구"] else [])
            for 시, 칸들 in 묶:
                for c in 열들:
                    밑값 = _n(칸들.get(c))
                    밑값 = 1.0 if 밑값 is None else 밑값
                    새 = 밑값 * (끝누적 if c == 축["영구"] else 누적.get(c, 1.0))
                    칸들[c] = 새
                    칸.append([["가정", 줄, 시, c], 새])
    return g, 칸


def 배선(가정, 목, 엔진=엔진셈):
    """목표에 닿는 배율을 찾는다. 돌려줌: (새 가정, 쓴 칸, 달성 {1, 2, 뒤}, 바퀴, 오류 글)."""
    try:
        R = 엔진(가정)["기준"]
    except Exception as e:                               # noqa: BLE001
        return None, [], {}, 0, "엔진이 돌지 않는다(%s)" % type(e).__name__
    축 = 연간축(R)
    if not 축:
        return None, [], {}, 0, "연간 예측 열이 없다"
    N = len(축["해"]) - 1
    줄들 = 옮길줄(가정)
    못 = ["%d(%s)" % (s, 줄) for s, 종, 줄 in 줄들 if 종 == "못옮김"]
    if 못:
        return None, [], {}, 0, "능력 · 저량 구분 %s 은 물량 · 능력 줄로 옮기는 셈이 없어 배선하지 않는다" % " · ".join(못)
    if not 줄들:
        return None, [], {}, 0, "옮길 매출 구분 줄이 없다"
    m = {t: 1.0 for t in range(1, N + 1)}
    달 = {}
    바퀴 = 0
    for 바퀴 in range(1, 최대바퀴 + 1):
        g, 칸 = 곱하기(가정, m, 축, 줄들)
        try:
            R2 = 엔진(g)["기준"]
        except Exception as e:                           # noqa: BLE001
            return None, [], {}, 바퀴, "배율을 곱한 가정으로 엔진이 돌지 않는다(%s)" % type(e).__name__
        해 = 해매출(R2)
        Y = 축["해"]
        달 = {}
        다 = True
        해목 = [t for t in 목 if isinstance(t, int) and 1 <= t <= N]
        for t in sorted(해목):
            a = 해[Y[t]] / 해[Y[t - 1]] - 1.0
            달[t] = a
            if abs(a - 목[t]) > 허용:
                m[t] *= (1.0 + 목[t]) / (1.0 + a)
                다 = False
        if "뒤" in 목 and N >= 3:
            n = N - 2
            a = (해[Y[N]] / 해[Y[2]]) ** (1.0 / n) - 1.0
            달["뒤"] = a
            if any(t >= 3 for t in 해목):              # 셋째 해부터 해마다 목표치가 있으면 연평균은 따라온다(기록만)
                pass
            elif abs(a - 목["뒤"]) > 허용:
                f = (1.0 + 목["뒤"]) / (1.0 + a)
                for t in range(3, N + 1):
                    m[t] *= f
                다 = False
        if 다:
            if all(abs(v - 1.0) <= 허용 for v in m.values()):      # 이미 닿아 있으면 칸을 그대로 둔다(고정점)
                g, 칸 = 곱하기(가정, {}, 축, 줄들)
            return g, 칸, 달, 바퀴, ""
    return None, [], 달, 바퀴, "배율이 %d 바퀴 안에 목표에 닿지 않았다" % 최대바퀴


# ── 한 번에 ─────────────────────────────────────────────

def 닻만(가정, 가정경로, 표, R):
    """첫 두 해 닻(J03-R 보기). R = 지금 가정의 세 시나리오 결과."""
    축 = 연간축(R["기준"])
    닻 = 닻들(가정, 가정경로, 표, 축, 해매출(R["기준"]), R["기준"])
    return 닻, {}


