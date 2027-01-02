# -*- coding: utf-8 -*-
"""유사기업 βU 본값 규칙. 국내 · 미국 · 병합 조립기가 같은 규칙으로 본값 표본을 가르고 대표값을 낸다.

대표값(`동종대표`, 다모다란 방식): 회귀 βL 의 단순 평균을 평균 D/E · 평균 세율 · 평균 부채베타로 한 번에 벗기고 (1 − 평균 현금비중)으로 나눈다.
회사별로 벗겨 평균한 값은 `세방식` (b), 중앙값은 (c) 로 나란히 낸다.

본값에서 빼는 회사(`본값제외사유`, 문턱은 `문턱`). 빼도 「포함 시 값」 을 나란히 낸다.
    ① 차입금 미확정(주석 큐 · 차입금_확인필요 · D 없음) ② 차입 미포착 · 캡티브 의심(D ÷ 부채 < 5% 인데 부채 ÷ 자산 > 50%, 계약부채 · 예수금 뺀 부채)
    ③ 시가총액 없음 ④ 현금비중 ≥ 50%(창 평균) ⑤ 두 지수 모두 결정계수 < 0.05 ⑥ 표본 < 156주
    ⑦ 유동성(주간 무거래 > 10% · 일봉 거래량 0 인 날 > 5%, 거래 정지 구간은 뺀다)
    ⑧ D/E ≥ 2 인데 부채베타 없음 · 이자보상배율 < 1. βD 는 βL 을 넘지 않게 자른다

세 겹(`세겹`): ① 부문 가중 ② 전체 평균 ③ 대상 자체(점검값). 대상 자체는 본값 제외 사유 · 지주형 · 연결 지주 · 캡티브 연결이면 뺀다.
비중 30% 넘는 약한 슬롯이 있으면 ① 대신 ②. 잡음 규칙(`잡음규칙`): 결정계수 중앙값 < 0.10 이고 세 값이 0.30 넘게 갈리면 가운데.

무차입화 사양: 회사별 세율. D/E · 현금은 회귀 창 기말 점 평균(둘 미만이면 기준일 한 점). D/E ≥ 2 면 βD = 스프레드 ÷ ERP 로
βU = (βL + βD(1−t)D/E) ÷ (1 + (1−t)D/E). βL 표준오차 SE = |β| √((1 − R²) ÷ (R²(n − 2))). 대표값의 부트스트랩 95% 구간(5,000번 · 씨앗 고정).
"""
from __future__ import annotations

import math
import random
import statistics

문턱 = {"현금비중": 0.50, "R2": 0.05, "최소주": 156, "부채베타DE": 2.0, "포착D부채비": 0.05, "부채자산비": 0.50,
      "무거래주비율": 0.10, "무거래일비율": 0.05,
      # 거래 정지 구간 · 부채베타 · 세 겹 제한
      "정지연속일": 3, "정지연속주": 3, "부채베타없으면제외": True,
      "상장지분비중": 0.30, "캡티브DE": 2.0, "지주부문비중": 0.30,
      "큰슬롯비중": 0.30, "슬롯R2": 0.15, "소형시총비": 0.01, "자체R2참고": 0.15,
      # 잡음 βU 규칙: 본값 표본 결정계수 중앙값 < 잡음R2 이고 세 추정량이 잡음갈림 넘게 갈리면 가운데
      "잡음R2": 0.10, "잡음갈림": 0.30}
# 현금보정 표식. 이 파일이 내는 βU 가 (1 − 현금비중) 으로 이미 나눈 값인지 산출 칸(`현금보정`)과 근거 글에 단다.
#   후 = 회사마다 나눈 값(βU_본 · βU 차례의 모든 경로 · 축소 · 업종 다모다란 현금보정) · 전 = 나누기 전(βU_본전 · 본값_보정전)
#   가정에 옮길 때 「후」 면 `구조.할인.베타현금보정 = 보정됨` 을 적는다. 엔진 · 워크북이 3번 11 현금비중으로 다시 나누지 않는다(자체검사 75)
현금보정표식 = {"후": "[현금보정: 후]", "전": "[현금보정: 전]"}
가정표식 = {"후": "보정됨", "전": "보정전"}
기본값최소표본 = 3          # 본값 표본이 이보다 적으면 한 회사 β 를 기본값으로 넘기지 않는다(포함 평균 → 산업 βU 선택지)
판정문턱 = {"표본": 5, "R2중앙": None}     # R2중앙 은 아래 `판단경보문턱()` 「βU본값결정계수중앙」 에서 채운다(대체 순서 · J21 · 자체검사 73 과 한 곳)
부트스트랩횟수 = 5000
씨앗 = 20261017


물러섬글 = "재료가 빠져 회사별 평균으로 대신함"


def 동종대표(행들, 세율=None, 비중키="현금비중_본", 키="βU_본", 물림=None):
    """동종 βU 대표값(다모다란 방식). 회귀 βL 을 먼저 단순 평균하고
    평균 D/E(`DE_본`, 없으면 `DE`) · 평균 세율 · 평균 부채베타로 한 번에 벗긴 뒤 (1 − 평균 현금비중)으로 나눈다(비중키 None 이면 나누지 않는다).
    회사별로 벗겨 평균한 종전 값은 `세방식` 의 (b) 다. 재료가 빈 행이 있으면 `키` 평균으로 물러서고 `물림` 에 적는다(엔진 121 과 같다)."""
    de = lambda z: z.get("DE_본") if z.get("DE_본") is not None else z.get("DE")          # noqa: E731
    t = lambda z: z.get("세율") if z.get("세율") is not None else 세율                    # noqa: E731
    ok = [z for z in 행들 if z.get("βL") is not None and de(z) is not None and t(z) is not None and (not 비중키 or z.get(비중키) is not None)]
    if len(ok) < len(행들) or not ok:
        v = [z[키] for z in 행들 if z.get(키) is not None]
        if 물림 is not None and v:
            물림.append(물러섬글)
        return statistics.mean(v) if v else None
    m = lambda f: statistics.mean(f(z) for z in ok)                                          # noqa: E731
    βU = 무차입(m(lambda z: z["βL"]), m(de), m(t), m(lambda z: z.get("부채베타") or 0.0))
    return βU / (1 - m(lambda z: z[비중키])) if 비중키 else βU


def 표준오차(β, R2, n):
    """βL 의 표준오차(OLS) — R² · n 으로 되돌린다. 못 내면 None."""
    if β is None or R2 is None or n is None or n <= 2 or R2 <= 0:
        return None
    if R2 >= 1:
        return 0.0
    return abs(β) * math.sqrt((1 - R2) / (R2 * (n - 2)))


def 부채베타(스프레드, ERP):
    """βD = 스프레드 ÷ ERP(지어내지 않는다). 둘 중 하나가 없으면 None."""
    if 스프레드 is None or not ERP:
        return None
    return 스프레드 / ERP


def 무차입(βL, DE, t, βD=None):
    """βU = (βL + βD(1−t)D/E) ÷ (1 + (1−t)D/E). βD 가 None 이면 하마다(βD = 0)."""
    if βL is None or DE is None or t is None:
        return None
    k = (1 - t) * DE
    return (βL + (βD or 0.0) * k) / (1 + k)


def 평균점(점들, 한점):
    """회귀 창 평균 — 점이 둘 이상이면 평균, 아니면 한 점(근거 글)."""
    xs = [x for x in (점들 or []) if isinstance(x, (int, float))]
    if len(xs) >= 2:
        return statistics.mean(xs), "회귀 창 기말 %d점 평균" % len(xs)
    return 한점, "기준일 한 점(창 안 점 %d개 — 평균 못 냄)" % len(xs)


def 본값제외사유(z, 문=None):
    """한 회사 행 → 본값에서 뺄 사유 목록(빈 목록이면 본값)."""
    문 = dict(문턱, **(문 or {}))
    사유 = []
    if isinstance(z.get("βU_본"), (int, float)) and z["βU_본"] <= 0:          # 0 이하 무차입 베타는 할인율에 쓸 수 없다(위쪽 문턱은 두지 않는다)
        사유.append("βU %.3f ≤ 0, 할인율에 쓸 수 없다" % z["βU_본"])
    D판정 = "%s" % (z.get("D판정") or "")
    if "주석 큐" in D판정 or "★" in D판정 or (z.get("차입금_확인필요") not in (None, "", False, "False")):
        사유.append("★ 차입금 미확정(주석 큐)")
    if z.get("D") is None:
        사유.append("D 확인 불가")
    부채, 자산, D = z.get("부채총계"), z.get("자산총계"), z.get("D")
    계약 = z.get("계약부채") if isinstance(z.get("계약부채"), (int, float)) and z.get("계약부채") > 0 else 0.0
    # 결제 · 정산 회사(PG · 간편결제)의 고객 예수금 · 미지급 정산금 · 선불 충전금은 이자부 차입이 아니다 — 계약부채처럼
    # 부채에서 빼고 잰다(종전에는 「차입 미포착 · 캡티브 의심」 으로 핀테크 동종이 본값에서 빠졌다 — C2 다시 셈 4-9)
    예수 = z.get("예수정산부채") if isinstance(z.get("예수정산부채"), (int, float)) and z.get("예수정산부채") > 0 else 0.0
    계약 += 예수
    # 수주 산업(조선 · 방산 · 건설)은 계약부채 · 선수금이 부채의 대부분이라 「차입 미포착 · 캡티브」 로 오탐했다.
    # 계약부채 · 선수금을 뺀 부채로 잰다 — 남은 부채가 여전히 크고 차입이 그 몫에서도 작을 때만 캡티브 의심
    부채순 = (부채 - 계약) if 부채 else 부채
    if D is not None and 부채순 and 자산 and 부채순 > 0 and 부채순 / 자산 > 문["부채자산비"] and D / 부채순 < 문["포착D부채비"]:
        사유.append("차입 미포착 · 캡티브 의심(D ÷ 부채총계 %.1f%% · 부채 ÷ 자산 %.0f%%%s)" % (
            D / 부채순 * 100, 부채순 / 자산 * 100, (" — 계약부채 · 선수금%s %.0f 를 뺀 부채" % (" · 예수 · 정산금" if 예수 else "", 계약)) if 계약 else ""))
    if not z.get("시가총액"):
        사유.append("시가총액 없음")
    # 제외 판정도 βU_본 이 나눈 그 값(창 평균 `현금비중_본`)으로 잰다. 종전에는 기준일 한 점(`현금비중`)으로 재어
    # 창 평균 68% 로 βU 를 세 배 부풀린 회사가 「현금비중 6%」 로 본값에 남았다(창 동안 주가가 크게 오른 회사)
    비 = z.get("현금비중_본") if z.get("현금비중_본") is not None else z.get("현금비중")
    if 비 is not None and 비 >= 1:
        사유.append("현금비중 %.0f%% ≥ 100%% — 계산 확인 필요(시가총액 · 현금의 단위 · 기준일 · 통화가 어긋났을 수 있다 · 제외가 아니라 확인)" % (비 * 100))
    elif 비 is not None and 비 >= 문["현금비중"]:
        한점 = z.get("현금비중")
        사유.append("현금비중 %.0f%% ≥ %.0f%%%s" % (비 * 100, 문["현금비중"] * 100,
                    (" (창 평균 — 기준일 한 점 %.0f%% · 창 동안 시가총액이 크게 바뀌었다)" % (한점 * 100))
                    if (한점 is not None and z.get("현금비중_본") is not None and 한점 < 문["현금비중"]) else ""))
    r2, r2상 = z.get("R2"), z.get("R2_상장지수")
    if r2 is not None and r2 < 문["R2"] and (r2상 is None or r2상 < 문["R2"]):
        사유.append("결정계수 %.3f%s < %.2f(두 지수 모두 — 회귀 잡음)" % (r2, (" · 상장지수 %.3f" % r2상) if r2상 is not None else "", 문["R2"]))
    n = z.get("표본주")
    if n is not None and n < 문["최소주"]:
        사유.append("표본 %d주 < %d주" % (n, 문["최소주"]))
    무주, 무일 = z.get("무거래주비율"), z.get("무거래일비율")
    정지 = " · 거래 정지 구간 %d개는 뺐다" % len(z["정지구간"]) if z.get("정지구간") else ""
    if 무주 is not None and 무주 > 문["무거래주비율"]:
        사유.append("유동성 — 주간 무거래 %.0f%% > %.0f%%(얇은 거래 · β 가 아래로 쏠린다%s)" % (무주 * 100, 문["무거래주비율"] * 100, 정지))
    if 무일 is not None and 무일 > 문["무거래일비율"]:
        사유.append("유동성 — 1년 일봉 거래량 0 인 날 %.0f%% > %.0f%%(무거래%s)" % (무일 * 100, 문["무거래일비율"] * 100, 정지))
    # ⑧ `본값행` 을 거친 행(DE_본 · 부채베타 칸이 선 행)만 본다. 직접 부르는 옛 자리는 그대로
    고부채 = ("DE_본" in z and z.get("DE_본") is not None and z["DE_본"] >= 문["부채베타DE"])
    if 문.get("부채베타없으면제외", True) and 고부채 and z.get("부채베타") is None:
        근 = "%s" % (z.get("부채스프레드_근거") or "")
        사유.append("D/E %.2f ≥ %.1f 인데 부채베타를 못 세움(%s) — 하마다 βU 가 아래로 쏠린다(포함 값에만)"
                  % (z["DE_본"], 문["부채베타DE"], 근[:160] if "못 세움" in 근 else "스프레드 · ERP 없음"))
    cov = z.get("이자보상배율")
    if 고부채 and isinstance(cov, (int, float)) and cov < 1:
        사유.append("부실 신용 — 이자보상배율 %.2f < 1 · D/E %.2f(무차입화가 성립하지 않는다 — 포함 값에만)" % (cov, z["DE_본"]))
    return 사유


_독자사유바꿈 = ((r"\s*★+\s*", " "), (r"\(주석 큐\)", ""), (r"\s*—\s*포함 값에만", ""), (r"\(포함 값에만\)", ""),
             (r"서지 않", "성립하지 않"), (r"못 세움", "세우지 못함"), (r"계산 확인 필요", "단위 · 기준일 · 통화 점검 대상"),
             (r"제외가 아니라 확인", "점검 전까지 본값 밖"), (r"확인 필요", "점검 대상"), (r"확인 불가", "자료 없음"), (r"\s{2,}", " "))


def 독자사유(글):
    """1.1.4 — 본값 제외 사유(조립기 글 · 저자층)를 레터 Peer 표의 독자 글로. 별표 · 「주석 큐」 · 「포함 값에만」 같은 도구 표지를 걷고
    문장검수 비유어(「서지 않」)를 실무 말로 바꾼다. 사유의 사실(문턱 · 값)은 그대로다."""
    import re as _re
    g = "%s" % (글 or "")
    for 패, 새 in _독자사유바꿈:
        g = _re.sub(패, 새, g)
    g = _re.sub(r"\(\s*\)", "", g).strip(" ·;")
    return g


def 세방식(행들, 세율=None, 키="βU", 비중키=None):
    """(a) 다모다란 방식(기본 · `동종대표`) · (b) 회사별로 벗겨 평균(종전 방식 · 대안 한 줄) · (c) 개별 중앙값."""
    ok = [z for z in 행들 if z.get(키) is not None]
    if not ok:
        return {"표본수": 0}
    v = [z[키] for z in ok]
    물 = []
    a, b, c = 동종대표(ok, 세율, 비중키, 키, 물), statistics.mean(v), statistics.median(v)
    순 = sorted(ok, key=lambda z: z[키])
    out = {"표본수": len(v), "(a)평균합산": a, "(a)방식": 물[0] if 물 else "다모다란 방식", "(b)개별평균": b, "(c)개별중앙값": c,
           "최소": min(v), "최대": max(v), "티커": [z["티커"] for z in ok],
           "아래둘": [(z["티커"], round(z[키], 4)) for z in 순[:2]],
           "위둘": [(z["티커"], round(z[키], 4)) for z in 순[-2:]], "세값폭": max(a, b, c) - min(a, b, c)}
    out["세값_0.01안"] = out["세값폭"] <= 0.01
    if 갈림글(v):
        out["갈림경보"] = 갈림글(v)
    return out


def 갈림글(v):
    """개별 βU 평균과 중앙값이 「βU평균중앙갈림」 넘게 갈리면 경보 글, 아니면 None. 경보만이고 값은 평균 그대로다."""
    b, c, 갈 = statistics.mean(v), statistics.median(v), float(판단경보문턱()["βU평균중앙갈림"])
    return "개별 βU 평균 %.3f 와 중앙값 %.3f 가 %.2f 넘게 갈린다. 튀는 회사를 사람이 본다" % (b, c, 갈) if abs(b - c) > 갈 else None


def 부트스트랩(행들, 키="βU_본", n=부트스트랩횟수, 씨=씨앗):
    """대표값(`동종대표`)의 95% 구간. 회사를 복원 재표집하고 각 회사 βL 을 표준오차만큼 정규로 흔든다. 표본 셋 미만이면 None."""
    ok = [z for z in 행들 if z.get(키) is not None]
    if len(ok) < 3:
        return None
    rnd = random.Random(씨)
    meds = []
    for _ in range(n):
        뽑 = [ok[rnd.randrange(len(ok))] for _ in ok]
        meds.append(동종대표([dict(z, βL=z["βL"] + rnd.gauss(0, z["SE"])) if z.get("SE") and z.get("βL") else z for z in 뽑],
                          비중키=None if 키 == "βU_본전" else "현금비중_본", 키=키))
    meds.sort()
    return {"하": meds[int(0.025 * n)], "상": meds[int(0.975 * n) - 1], "횟수": n, "씨앗": 씨,
            "방식": "회사 복원 재표집 × βL 정규 흔들기(표준오차) — 대표값(다모다란 방식)의 2.5 · 97.5 백분위"}


def 본값행(z, ERP=None, 문=None):
    """한 회사 행에 본값 사양을 붙인다 — 창 평균 D/E · 현금, D/E ≥ 2 부채베타, 표준오차, 본값 βU(현금보정). 행을 고쳐 돌려준다."""
    문 = dict(문턱, **(문 or {}))
    DE, 근DE = 평균점(z.get("DE_점들"), z.get("DE"))
    비중, 근현 = 평균점(z.get("현금비중_점들"), z.get("현금비중"))
    z["DE_본"], z["DE_근거"] = DE, 근DE
    z["현금비중_본"], z["현금비중_근거"] = 비중, 근현
    z["SE"] = 표준오차(z.get("βL"), z.get("R2"), z.get("표본주"))
    βD, 근D = None, ""
    if DE is not None and DE >= 문["부채베타DE"]:
        βD = 부채베타(z.get("부채스프레드"), ERP)
        근D = ("D/E %.2f ≥ %.1f — 부채베타 %.3f(스프레드 %.4f ÷ ERP %.4f)" % (DE, 문["부채베타DE"], βD, z.get("부채스프레드"), ERP)
              if βD is not None else "D/E %.2f ≥ %.1f — 부채베타 미반영(스프레드 또는 ERP 없음 — 하마다로 둠)" % (DE, 문["부채베타DE"]))
        βL0 = z.get("βL")
        if βD is not None and isinstance(βL0, (int, float)) and βD > βL0:     # 부채가 주식보다 위험할 수 없다
            근D += " · ★ βL %.3f 로 자름(스프레드에 기대 손실 · 유동성 몫이 섞임 — βU = βL 위쪽 끝)" % βL0
            βD = βL0
    z["부채베타"], z["부채베타_근거"] = βD, 근D
    z["βU_본전"] = 무차입(z.get("βL"), DE, z.get("세율"), βD)
    z["βU_본"] = (z["βU_본전"] / (1 - 비중)) if (z["βU_본전"] is not None and 비중 is not None and 비중 < 1) else None
    z["본값제외"] = 본값제외사유(z, 문)
    return z


def 요약(행들, 세율=None, ERP=None, 핵심만=True, 문=None):
    """본값 · 포함 · 보정 전 세 판과 95% 구간 · 3년 창 대안. 행들은 `본값행` 을 거친 것(핵심 또는 전체 묶음)."""
    본 = [z for z in 행들 if not z.get("본값제외")]
    out = {"본값": dict(세방식([z for z in 본 if z.get("βU_본") is not None], 세율, "βU_본", "현금비중_본"), 현금보정="후"),
           "본값_보정전": dict(세방식([z for z in 본 if z.get("βU_본전") is not None], 세율, "βU_본전"), 현금보정="전"),
           "포함": dict(세방식([z for z in 행들 if z.get("βU_본") is not None], 세율, "βU_본", "현금비중_본"), 현금보정="후"),
           "제외": [(z["티커"], z["본값제외"]) for z in 행들 if z.get("본값제외")],
           "구간95": 부트스트랩(본, "βU_본"),
           "문턱": dict(문턱, **(문 or {}))}
    # 본값에서 빠진 까닭이 화면에 없던 자리(인텔 시범 「본값 표본 0곳」): 제외 사유 없이 βU 를 세우지 못한 회사도 까닭과 함께 싣는다
    out["제외"] += [(z["티커"], ["βU 를 세우지 못함(βL · D/E · 세율 · 현금비중 가운데 빈 칸)"]) for z in 본 if z.get("βU_본") is None]
    캡 = [t for t, r in out["제외"] if any("캡티브" in x for x in r)]
    if len(캡) >= 2:                                   # 캡티브 금융을 둔 제조사가 한꺼번에 빠졌다(완성차사 시범 — GM · F 가 빠져 본값 1곳)
        out["캡티브"] = {"티커": 캡, "글": ("캡티브 금융 동종 %d곳(%s)이 차입 미포착 · 캡티브 의심으로 본값에서 빠졌다 — 대상도 금융 부문을 연결하면 금융 부문 차입을 "
                                       "가른 제조 부문 βU(동종 · 대상 짝 — 본선 판단, 캡티브 금융 규칙)를, 아니면 산업 βU 대용 표지로 간다" % (len(캡), ", ".join(캡)))}
    삼 = [dict(z, βL=z.get("βL_3년"), R2=z.get("R2_3년")) for z in 본 if z.get("βL_3년") is not None]
    for z in 삼:
        bu = 무차입(z["βL"], z.get("DE_본"), z.get("세율"), z.get("부채베타"))
        z["βU_3년"] = (bu / (1 - z["현금비중_본"])) if (bu is not None and z.get("현금비중_본") is not None and z["현금비중_본"] < 1) else None
    out["대안_3년창"] = dict(세방식([z for z in 삼 if z.get("βU_3년") is not None], 세율, "βU_3년", "현금비중_본"), 현금보정="후")
    # 회귀 βU · 산업 βU 를 대하는 순서(값을 보기 전에 정한 문턱): 본값 표본 ≥ 5곳 · 결정계수 중앙값 ≥ 0.15 면 회귀가 기본,
    # 아니면 산업 βU 를 선택지로 올린다(바꾸는 것은 사람의 지시 — 도구는 ★ 를 단다)
    r2s = [z["R2"] for z in 본 if z.get("R2") is not None and z.get("βU_본") is not None]
    n본 = out["본값"].get("표본수", 0)
    r2중 = statistics.median(r2s) if r2s else None
    if n본 >= 판정문턱["표본"] and r2중 is not None and r2중 >= 판정문턱["R2중앙"]:
        out["판정"] = {"출처": "회귀", "★": False, "사유": "본값 표본 %d곳 · 결정계수 중앙값 %.2f" % (n본, r2중)}
    else:
        out["판정"] = {"출처": "산업 βU 선택지", "★": True,
                     "사유": "본값 표본 %d곳 · 결정계수 중앙값 %s — %d곳 이상 · %.2f 이상이 아니면 산업 βU 를 선택지로 올린다(바꾸려면 사람의 지시)"
                           % (n본, ("%.2f" % r2중) if r2중 is not None else "-", 판정문턱["표본"], 판정문턱["R2중앙"])}
    if out["본값"].get("표본수", 0) < 3:
        out["경보"] = "본값 표본 %d곳 — 셋 미만이면 세 값 대조가 성립하지 않는다. 포함 값 · 산업 βU 를 함께 본다" % out["본값"].get("표본수", 0)
    if not 행들:                                      # 묶음 자체가 비면 「제외」 도 비어 까닭이 안 보였다
        out["경보"] = ("핵심 묶음이 비었다 — 핵심표본.json 의 핵심[] 을 읽지 못했거나(경로 · 꼴) 핵심 회사가 회귀 · 재무 표에 하나도 없다. "
                     "`핵심표본읽기.구분표` 로 구분을 확인하고 핵심 회사의 주가 · 재무가 조립 csv 에 있는지 본다")
    # 3단계 기본값과 그 출처(값을 보기 전에 정한 순서): 본값 ≥ 3곳이면 본값 (a), 아니면 포함 (a)(≥ 3곳), 그것도 아니면 산업 βU 선택지(★ —
    # 도구는 값을 넣지 않는다). 한 회사 β 를 기본값으로 넘기지 않는다
    nb, np_ = out["본값"].get("표본수", 0), out["포함"].get("표본수", 0)
    if nb >= 기본값최소표본:
        out["기본값"] = {"값": out["본값"]["(a)평균합산"], "출처": "본값", "표본수": nb, "★": bool(out["판정"].get("★"))}
    elif np_ >= 기본값최소표본:
        out["기본값"] = {"값": out["포함"]["(a)평균합산"], "출처": "포함(본값 %d곳 — 셋 미만)" % nb, "표본수": np_, "★": True}
    else:
        out["기본값"] = {"값": None, "출처": "산업 βU 선택지(본값 %d곳 · 포함 %d곳 — 셋 미만, 사람이 산업 βU 를 넣는다)" % (nb, np_),
                      "표본수": np_, "★": True}
    out["기본값"].update(현금보정="후", 가정표식=가정표식["후"])
    return out


def _슬롯이름(s):
    s = ("%s" % (s or "")).strip()
    return s.split("-", 1)[1].strip() if s.startswith(("현재사업-", "미래사업-")) else s


def 부문가중(행들, 슬롯비중, 키="βU_본", 대상시총=None, 문=None):
    """부문(슬롯) 비중 가중 βU (다부문 대상의 세 겹 βU 중 ①).

    슬롯마다 본값 행(본값제외 없음 · 키 값 있음)의 대표값(`동종대표`)을 내고, 값이 선 슬롯끼리 비중을 다시 나눠 더한다. 행마다 `슬롯` 칸
    (「현재사업-이름」 또는 「이름」). 슬롯비중 = C1 `핵심표본.json` 의 `슬롯들`([{"이름", "비중"}]). 슬롯이 둘 미만이면 None.
    한 곳뿐인 슬롯 · 빈 슬롯은 적고 ★ — 한 회사 β 가 그 부문을 대표한다.

    슬롯마다 `약함`(한 곳뿐 · 결정계수 중앙값 < `문턱["슬롯R2"]` · 회사 전원이 대상 시가총액의 `소형시총비` 미만)을 적고,
    덮은 비중 안에서 `큰슬롯비중` 을 넘는 약한 슬롯을 `큰슬롯약함` 에 모은다 — `세겹` 이 ① 을 기본값으로 쓰지 않는 신호."""
    문 = dict(문턱, **(문 or {}))
    슬 = [(_슬롯이름(x.get("이름")), float(x.get("비중") or 0)) for x in (슬롯비중 or []) if x.get("이름")]
    if len(슬) < 2:
        return None
    본 = [z for z in 행들 if not z.get("본값제외") and z.get(키) is not None]
    칸 = []
    for 이름, w in 슬:
        속 = [z for z in 본 if _슬롯이름(z.get("슬롯")) == 이름]
        v = sorted(z[키] for z in 속)
        약 = []
        if len(v) == 1:
            약.append("한 곳뿐")
        r2s = [z["R2"] for z in 속 if isinstance(z.get("R2"), (int, float))]
        if r2s and statistics.median(r2s) < 문["슬롯R2"]:
            약.append("결정계수 중앙값 %.2f < %.2f" % (statistics.median(r2s), 문["슬롯R2"]))
        시총 = [z.get("시가총액") for z in 속]
        if 대상시총 and 속 and all(isinstance(m, (int, float)) and m < 대상시총 * 문["소형시총비"] for m in 시총):
            약.append("회사 전원이 대상 시가총액의 %.0f%% 미만(소형)" % (문["소형시총비"] * 100))
        칸.append({"이름": 이름, "비중": round(w, 4), "표본수": len(v), "대표값": 동종대표(속) if v else None,
                  "회사": [z.get("티커") for z in 속], "약함": 약})
    선 = [c for c in 칸 if c["대표값"] is not None]
    덮은 = sum(c["비중"] for c in 선)
    총 = sum(c["비중"] for c in 칸) or 1.0
    # 비중 큰 **빈** 슬롯(동종 0곳)도 약한 슬롯이다(C2 다시 셈 1조 · 3-4 — 신재생 63% 슬롯이 0곳인데 다른 슬롯 값이
    # 회사 전체를 대신했다). 빈 슬롯의 비중은 전체 슬롯 비중으로 잰다(덮은 비중 안이 아니다)
    빈큰 = [{"이름": c["이름"], "비중": round(c["비중"] / 총, 4), "약함": ["빈 슬롯 — 본값 동종 0곳"], "빈": True} for c in 칸
           if c["대표값"] is None and c["비중"] / 총 > 문["큰슬롯비중"]]
    if not 선 or 덮은 <= 0:
        return {"슬롯": 칸, "값": None, "덮은비중": 0.0, "★": True, "까닭": "값이 선 슬롯 없음", "큰슬롯약함": 빈큰, "빈큰슬롯": 빈큰}
    값 = sum(c["대표값"] * c["비중"] / 덮은 for c in 선)
    한곳, 빈 = [c["이름"] for c in 칸 if c["표본수"] == 1], [c["이름"] for c in 칸 if c["표본수"] == 0]
    큰약 = [{"이름": c["이름"], "비중": round(c["비중"] / 덮은, 4), "약함": c["약함"]} for c in 선
           if c["비중"] / 덮은 > 문["큰슬롯비중"] and c["약함"]] + 빈큰
    글 = [("한 곳뿐인 슬롯: " + ", ".join(한곳)) if 한곳 else "", ("빈 슬롯: " + ", ".join(빈)) if 빈 else "",
         ("비중 %.0f%% 넘는 약한 슬롯: %s" % (문["큰슬롯비중"] * 100, ", ".join(
             "%s(%s)" % (c["이름"], " · ".join(c["약함"])) for c in 큰약))) if 큰약 else ""]
    return {"슬롯": 칸, "값": 값, "덮은비중": round(덮은, 4), "한곳슬롯": 한곳, "빈슬롯": 빈, "★": bool(한곳 or 빈 or 큰약),
            "큰슬롯약함": 큰약, "빈큰슬롯": 빈큰, "식": "Σ(슬롯 평균 × 비중) ÷ 값이 선 슬롯의 비중 합",
            "까닭": " · ".join(x for x in 글 if x)}


def 대상자체판정(대상, 신호=None, 문=None):
    """대상 자체 βU 를 세 겹의 점검값 ③ 으로 써도 되는가 (값을 보기 전에 정한 문턱).

    대상 = 조립기의 `대상자체`(βU_본 · R2 · 본값규칙이면_제외사유 …) · 신호 = {"상장지분비중": 0~ · "연결지주": 글 · "캡티브": 글} —
    조립기가 대상 재무 · A3 · 핵심표본 · `--대상신호` 로 채운다. → {"쓴다": bool, "사유": [...], "참고": [...]}"""
    문 = dict(문턱, **(문 or {}))
    신호 = 신호 or {}
    if not 대상 or 대상.get("βU_본") is None:
        return {"쓴다": False, "사유": ["대상 자체 βU 없음"], "참고": []}
    사유 = list(대상.get("본값규칙이면_제외사유") or [])
    참고 = []
    비 = 신호.get("상장지분비중")
    if isinstance(비, (int, float)) and 비 >= 문["상장지분비중"]:
        사유.append("지주형 — 지분 투자 장부 ÷ 시가총액 %.0f%% ≥ %.0f%%(자체 βU 가 보유 지분 포트폴리오 βU 에 가깝다%s)"
                  % (비 * 100, 문["상장지분비중"] * 100, (" · " + 신호["상장지분근거"]) if 신호.get("상장지분근거") else ""))
    if 신호.get("연결지주"):
        사유.append("연결 지주 — 자체 βU 는 연결 그룹 βU(%s)" % 신호["연결지주"])
    if 신호.get("캡티브"):
        사유.append("캡티브 금융 연결 — 연결 D/E 가 금융 부문 부채로 부풀어 벗기기가 틀어진다(%s)" % 신호["캡티브"])
    r2 = 대상.get("R2")
    if not 사유 and isinstance(r2, (int, float)) and r2 < 문["자체R2참고"]:
        참고.append("결정계수 %.3f < %.2f — 점검값의 무게가 낮다(빼지는 않는다 · 유사기업과 같은 잣대는 두 지수 < %.2f)"
                  % (r2, 문["자체R2참고"], 문["R2"]))
    return {"쓴다": not 사유, "사유": 사유, "참고": 참고}


def 세겹(부문값, 전체평균, 대상값, 허용=0.20, 대상까닭=None, 부문정보=None, 대상판정=None):
    """세 겹 βU — ① 부문 가중 ② 전체 평균 ③ 대상 자체(상장 대상의 회귀 βU — 점검값).

    제안 규칙(값을 보기 전에 정한 것): ①(없으면 ②)이 ③과 ±허용 안이면 그것, 밖이면 둘의 가운데에 ★ 와 까닭. ③이 없으면 ①(②).
    `대상판정`(`대상자체판정`)이 「쓰지 않는다」 면 ③ 을 참고로만 두고 두 겹으로, `부문정보`(`부문가중` 결과)에
    `큰슬롯약함` 이 있으면 ① 을 기본값 자리에 쓰지 않고 ②(없으면 None — 산업 βU 선택지) · ★★."""
    큰약 = (부문정보 or {}).get("큰슬롯약함") or []
    빈큰 = [c for c in 큰약 if c.get("빈")]
    부문씀 = 부문값 is not None and not 큰약
    # 비중 큰 빈 슬롯이 있으면 ② 도 그 사업을 담지 못한다 — 해외 경로로 그 슬롯을 먼저 채우고, 그래도 비면 산업 βU 선택지
    기 = 부문값 if 부문씀 else (None if 빈큰 else 전체평균)
    표 = "①" if 부문씀 else "②"
    out = {"부문가중": 부문값, "전체평균": 전체평균, "대상자체": 대상값, "허용": 허용,
           "규칙": "①부문 가중(없거나 비중 큰 슬롯이 약하면 ②전체 평균)이 ③대상 자체(쓸 수 있을 때)와 ±%.2f 안이면 그 값, "
                 "밖이면 둘의 가운데 + ★" % 허용}
    별별 = []
    if 큰약 and 부문값 is not None:
        별별.append("① 을 기본값으로 쓰지 않음 — 비중 큰 약한 슬롯: %s" % ", ".join(
            "%s %.0f%%(%s)" % (c["이름"], c["비중"] * 100, " · ".join(c["약함"])) for c in 큰약))
    if 대상판정 is not None and not 대상판정.get("쓴다") and 대상값 is not None:
        out["대상자체_참고"] = {"값": 대상값, "제외사유": 대상판정.get("사유") or []}
        대상까닭 = "대상 자체 βU %.3f 는 점검값에서 뺌 — %s" % (대상값, " · ".join(대상판정.get("사유") or []))
        대상값 = None
    if 대상판정 is not None and 대상판정.get("참고"):
        out["대상자체_참고글"] = 대상판정["참고"]
    if 빈큰:
        out["빈큰슬롯"] = 빈큰
        out["해외경로먼저"] = ("비중 큰 빈 슬롯(%s) — 해외 경로(미국 상장 동종 · `sec_peer_사슬` → `peer_병합 --핵심표본`)로 그 슬롯을 먼저 "
                         "채우고, 그래도 비면 산업 βU 선택지(② %s 는 그 사업을 담지 못해 쓰지 않음)" % (
                             ", ".join("%s %.0f%%" % (c["이름"], c["비중"] * 100) for c in 빈큰),
                             ("%.3f" % 전체평균) if 전체평균 is not None else "없음"))
        별별.append(out["해외경로먼저"])
    if 기 is None:
        out.update({"제안": None, "★": True, "까닭": "%s · 전체 평균 %s — 산업 βU 선택지" % (
            "부문 가중(쓰지 않음)" if 큰약 else "부문 가중", "(빈 큰 슬롯이라 쓰지 않음)" if 빈큰 else "모두 없음")})
    elif 대상값 is None:
        out.update({"제안": 기, "★": bool(별별), "까닭": "대상 자체 βU 없음(%s) — %s 그대로" % (
            대상까닭 or "비상장 · 회귀 불가", "① 부문 가중" if 부문씀 else "② 전체 평균")})
    elif abs(기 - 대상값) <= 허용:
        out.update({"제안": 기, "★": bool(별별), "까닭": "%s %.3f 가 대상 자체 %.3f 와 %.3f 차 — 허용 안" % (
            표, 기, 대상값, abs(기 - 대상값))})
    else:
        out.update({"제안": (기 + 대상값) / 2.0, "★": True, "까닭": "%s %.3f 와 대상 자체 %.3f 가 %.3f 벌어짐(허용 %.2f 밖) — 둘의 가운데" % (
            표, 기, 대상값, abs(기 - 대상값), 허용)})
    if 별별:
        out["★★"] = True
        out["★"] = True
        out["까닭"] = " · ".join(별별) + " · " + out["까닭"]
    return out


def _지역차례(산업, 사전지역):
    """업종 βU 지역 차례: 사전지역(None 이면 설정 「베타축소.사전지역」, 본값 GLOBAL) · 대상 지역 · GLOBAL."""
    고른 = ("%s" % (_축소설정().get("사전지역") if 사전지역 is None else 사전지역) or "").strip().upper()
    return list(dict.fromkeys(([] if 고른 in ("", "대상지역먼저", "자동") else [고른]) + [(산업.get("지역") or "GLOBAL").upper(), "GLOBAL"]))


def 산업βU값(산업, 사전지역=None):
    """`산업베타.대조값` 결과 → (산업 βU(현금보정), 지역, 줄). 지역은 `_지역차례`. 없으면 (None, None, None)."""
    if not 산업 or not 산업.get("산업"):
        return None, None, None
    for 곳 in _지역차례(산업, 사전지역):
        for x in 산업["산업"]:
            v = x.get("βU현금보정")
            if (x.get("지역") or "").upper() == 곳 and isinstance(v, (int, float)) and v > 0:
                return float(v), 곳, 산업.get("줄")
    return None, None, 산업.get("줄")


def 잡음규칙(행들, 겹, 산업, 문=None):
    """잡음 βU 규칙 — 본값 표본 결정계수 중앙값 < `잡음R2` 이고 세 추정량(동종 평균 · 대상 자체 · 산업 βU)이
    `잡음갈림` 넘게 갈리면 세 값의 중앙값(대상 자체가 빠지면 둘의 가운데)을 제안한다.

    행들 = 본값행을 거친 핵심 묶음 · 겹 = `세겹` 결과(②와 대상 자체 판정을 읽는다) · 산업 = `산업베타.대조값` 결과.
    → {"적용": bool, "까닭", "R2중앙", "값들", "갈림", "제안", "민감도폭", "근거", "문턱"} — 적용이 아니어도 재료를 싣는다."""
    문 = dict(문턱, **(문 or {}))
    겹 = 겹 or {}
    r2s = [z["R2"] for z in 행들 or [] if not z.get("본값제외") and z.get("βU_본") is not None and isinstance(z.get("R2"), (int, float))]
    r2중 = statistics.median(r2s) if r2s else None
    동 = None if 겹.get("빈큰슬롯") else 겹.get("전체평균")          # 비중 큰 빈 슬롯이면 ② 는 그 사업을 담지 못한다(세겹과 같은 판단)
    대 = None if 겹.get("대상자체_참고") else 겹.get("대상자체")         # 점검값에서 뺀 대상 자체는 쓰지 않는다
    산, 산지역, 산줄 = 산업βU값(산업)
    값들 = {"동종평균": 동, "대상자체": 대, "산업βU": 산}
    out = {"적용": False, "R2중앙": r2중, "R2표본": len(r2s), "값들": 값들, "산업줄": 산줄, "산업지역": 산지역,
           "문턱": {"잡음R2": 문["잡음R2"], "잡음갈림": 문["잡음갈림"]}}
    if r2중 is None:
        out["까닭"] = "본값 표본의 결정계수가 없다 — 규칙이 서지 않음"
        return out
    if r2중 >= 문["잡음R2"]:
        out["까닭"] = "결정계수 중앙값 %.3f ≥ %.2f — 회귀 βU 를 그대로(세 겹)" % (r2중, 문["잡음R2"])
        return out
    if 산 is None:
        out["까닭"] = "결정계수 중앙값 %.3f < %.2f 이나 산업 βU(대상 지역 · GLOBAL 줄)가 없다 — 세 추정량이 서지 않아 세 겹 그대로" % (r2중, 문["잡음R2"])
        return out
    쓴 = [(k, v) for k, v in 값들.items() if isinstance(v, (int, float))]
    if len(쓴) < 2:
        out["까닭"] = "결정계수 중앙값 %.3f < %.2f 이나 산업 βU 밖에 값이 없다 — 산업 βU 선택지(세 겹 그대로)" % (r2중, 문["잡음R2"])
        return out
    vs = sorted(v for _, v in 쓴)
    갈림 = vs[-1] - vs[0]
    out["갈림"] = 갈림
    if 갈림 <= 문["잡음갈림"]:
        out["까닭"] = "결정계수 중앙값 %.3f < %.2f 이나 %d값의 갈림 %.3f ≤ %.2f — 세 겹 그대로" % (r2중, 문["잡음R2"], len(쓴), 갈림, 문["잡음갈림"])
        return out
    제안 = statistics.median(vs)
    out.update({"적용": True, "제안": 제안, "민감도폭": [vs[0], vs[-1]],
                "까닭": "결정계수 중앙값 %.3f < %.2f · %d값 갈림 %.3f > %.2f — %s의 가운데" % (
                    r2중, 문["잡음R2"], len(쓴), 갈림, 문["잡음갈림"], "세 값" if len(쓴) == 3 else "두 값")})
    out["근거"] = ("본값 동종 %d곳의 결정계수 중앙값이 %.3f 라 회귀 βU 는 시장과의 공변동보다 잡음이 크다. 동종 평균 %s · 대상 자체 %s · "
                 "산업 βU(다모다란 「%s」 %s 현금보정) %.3f 가 %.3f 벌어져, 한 추정량에 기대지 않고 %s %.3f 를 기본값으로 · 민감도 폭 %.3f ~ %.3f"
                 % (len(r2s), r2중, ("%.3f" % 동) if 동 is not None else "없음(빈 큰 슬롯 · 표본 셋 미만)",
                    ("%.3f" % 대) if 대 is not None else "없음(점검값 제외 · 비상장)", 산줄 or "-", 산지역 or "-", 산, 갈림,
                    "가운데 값" if len(쓴) == 3 else "두 값의 가운데", 제안, vs[0], vs[-1]))
    return out


def _축소설정():
    """`갭해석설정.json` 「베타축소」(사전표준편차 · 되묻는갈림 · 회귀표준오차배수) — 없으면 기본값."""
    import io as _io
    import json as _json
    import os as _os
    try:
        p = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "갭해석설정.json")
        return (_json.load(_io.open(p, encoding="utf-8")).get("베타축소")) or {}
    except (OSError, ValueError):
        return {}


def _대표값표준오차(행들, 구간95=None, 키="βU_본"):
    """동종 대표값(평균)의 표준오차 — 부트스트랩 95% 구간이 있으면 (상 − 하) ÷ 3.92, 없으면 표본 표준편차 ÷ √n(n ≥ 2). → (값, 근거)."""
    if isinstance(구간95, dict) and isinstance(구간95.get("하"), (int, float)) and isinstance(구간95.get("상"), (int, float)) and 구간95["상"] > 구간95["하"]:
        return (구간95["상"] - 구간95["하"]) / 3.92, "부트스트랩 95%% 구간 %.3f ~ %.3f ÷ 3.92" % (구간95["하"], 구간95["상"])
    v = [z[키] for z in 행들 or [] if not z.get("본값제외") and isinstance(z.get(키), (int, float))]
    if len(v) >= 2:
        return statistics.stdev(v) / math.sqrt(len(v)), "표본 표준편차 ÷ √%d(구간 없음)" % len(v)
    return None, "동종 본값 표본 %d곳 — 표준오차를 못 낸다" % len(v)


def 대상자체조정(대상, 조정):
    """1.1.4 — 대상 자체 회귀의 평균 회귀 조정(조정 베타 꼴). 조정 = {"꼴": "블룸", "가중": a, "닻": 1.0} 이면
    βL조정 = a × βL + (1 − a) × 닻, βU 는 같은 무차입 · 현금 보정(βU = A · βL + B 의 A = 1 ÷ ((1 + (1 − t)D/E)(1 − 현금비중)))으로 옮기고
    표준오차는 a 배. 꼴이 없거나 「없음」 이면 그대로. → (값, 표준오차 배수, 기록 dict 또는 None)."""
    if not isinstance(조정, dict) or (조정.get("꼴") or "없음") in ("없음", None):
        return 대상.get("βU_본"), 1.0, None
    a, 닻 = float(조정.get("가중", 0.67)), float(조정.get("닻", 1.0))
    βL, bu = 대상.get("βL"), 대상.get("βU_본")
    if not isinstance(βL, (int, float)) or not isinstance(bu, (int, float)) or not βL:
        return bu, 1.0, None
    βL조 = a * βL + (1 - a) * 닻
    de, t, c = 대상.get("DE_본"), 대상.get("세율"), 대상.get("현금비중_본") or 0.0
    if isinstance(de, (int, float)) and isinstance(t, (int, float)) and isinstance(c, (int, float)) and c < 1:
        A = 1.0 / ((1 + (1 - t) * de) * (1 - c))
        새 = bu + A * (βL조 - βL)
        식 = "βU + (βL조정 − βL) ÷ ((1 + (1 − t)D/E)(1 − 현금비중))"
    else:
        새 = bu * βL조 / βL
        식 = "βU × βL조정 ÷ βL(무차입 비율 그대로)"
    return 새, a, {"꼴": 조정.get("꼴"), "가중": a, "닻": 닻, "βL": βL, "βL조정": βL조, "원값": bu, "식": 식,
                  "근거": 조정.get("근거") or "단일 회사 회귀 베타의 평균 회귀(Blume 1971 · 1975) — 시장 실무의 조정 베타 꼴"}


def 정밀도가중(값, SE, 업종, 설=None):
    """(w, 사후). w = τ² ÷ (τ² + (배수 × SE)²) · 사후 = w × 값 + (1 − w) × 업종. τ · 배수는 설정 「베타축소」. `축소규칙` 과 `동종보강` 이 함께 쓴다."""
    s = 설 if 설 is not None else _축소설정()
    τ, 배 = float(s["사전표준편차"]), float(s.get("회귀표준오차배수") or 1.0)
    w = τ * τ / (τ * τ + (배 * SE) ** 2)
    return w, w * 값 + (1 - w) * 업종


def 축소규칙(행들, 겹=None, 산업=None, 대상=None, 대상판정=None, 구간95=None, 설=None, 이동=None, 사전지역=None):
    """1.1.3(B1) — 베타의 이진 전환(「표본 · 결정계수 문턱 미달이면 업종 βU 로 통째 교체」 · 「두 지수 결정계수 < 0.05 면 대상 자체를 뺀다」)을
    정밀도 가중 축소로 바꾼다. 문턱 한 점이 값을 크게 움직이지 않는다(결정계수 0.0499 와 0.0501 이 거의 같은 값을 준다). 국가를 가리지 않는다.

      회귀 βU   ① 동종 평균(세 겹의 ① 부문 가중 또는 ② 전체 평균 — 본값 표본 셋 이상) · 표준오차 = 부트스트랩 95% 구간 ÷ 3.92
                ② 대상 자체 βU(상장 대상 — 지주형 · 연결 지주 · 캡티브 · 차입 미확정 같은 구조 사유가 없을 때. 결정계수가 낮은 것은 빼는 사유가 아니라
                   표준오차가 크다는 뜻이다) · 표준오차 = |βL| √((1 − R²) ÷ (R²(n − 2))) × βU ÷ βL
                두 값을 표준오차의 역분산으로 합친다 — 회귀 = Σ(βk ÷ SEk²) ÷ Σ(1 ÷ SEk²) · SE = (Σ 1 ÷ SEk²)^(−1/2)
      사전값    업종 βU(다모다란 현금보정 — 대상 지역 줄, 없으면 GLOBAL) · 사전표준편차 τ(설정 — 업종 안 회사 βU 의 흩어짐)
      사후      w = τ² ÷ (τ² + (배수 × SE)²) · 사후 = w × 회귀 + (1 − w) × 업종 — 업종이 없으면 회귀 그대로(w = 1), 회귀가 없으면 업종(w = 0)
    → {"적용", "회귀동종", "회귀대상", "회귀": {"값", "표준오차", "구성"}, "업종": {"값", "지역", "줄"}, "τ", "w", "사후", "갈림", "★", "까닭", "근거", "식"}.
    「되묻는 자리」 는 그대로다 — 회귀와 업종이 되묻는갈림(상대) 넘게 갈리면 ★(판단 칸에 사후 값을 기본값으로 보인다)."""
    s = dict({"사전표준편차": 0.25, "되묻는갈림": 0.30, "회귀표준오차배수": 1.0}, **(설 if 설 is not None else _축소설정()))
    τ = float(s["사전표준편차"])
    배 = float(s.get("회귀표준오차배수") or 1.0)
    겹 = 겹 or {}
    이동 = 이동 if isinstance(이동, dict) else {}
    out = {"적용": False, "τ": τ, "회귀표준오차배수": 배, "되묻는갈림": float(s["되묻는갈림"]),
           "식": "사후 = w × 회귀 + (1 − w) × 업종 · w = τ² ÷ (τ² + SE²) · 회귀 = 동종 평균과 대상 자체의 역분산 가중 · "
                 "SE = max(회귀 표준오차, 창 이동 폭)"}
    if 이동:
        out["창이동"] = {k: v for k, v in 이동.items()}

    def 불확(이름, se):
        """1.1.4 — 불확실성 = max(회귀 표준오차, 창 이동 폭) — 같은 표본을 다른 창 끝(F 창 · T 창 · 끝을 몇 달 옮긴 창)으로 다시 셈한 차."""
        mv = 이동.get(이름)
        if isinstance(mv, (int, float)) and mv > (se or 0):
            return float(mv), "창 이동 폭 %.3f(표준오차 %s보다 크다)" % (mv, ("%.3f" % se) if se else "없음")
        return se, None
    추정 = []
    동 = None if 겹.get("빈큰슬롯") else (겹.get("부문가중") if (겹.get("부문가중") is not None and not 겹.get("★★")) else 겹.get("전체평균"))
    if 동 is None and not 겹:                                   # 세 겹을 안 세운 조립기(미국) — 본값 (a) 를 바로 받는다
        b = _본행(행들)
        동 = 동종대표(b) if len(b) >= 기본값최소표본 else None
    if isinstance(동, (int, float)):
        se, 근 = _대표값표준오차(행들, 구간95)
        se2, 이근 = 불확("동종 평균", se)
        근2 = 근 + ((" · " + 이근) if 이근 else "")
        if se2 and se2 > 0:
            추정.append(("동종 평균", 동, se2, 근2))
        out["회귀동종"] = {"값": 동, "표준오차": se, "불확실성": se2, "근거": 근2}
    if isinstance(대상, dict) and isinstance(대상.get("βU_본"), (int, float)):
        사유 = [x for x in ((대상판정 or {}).get("사유") or []) if "결정계수" not in ("%s" % x)]
        βL, r2, n = 대상.get("βL"), 대상.get("R2"), 대상.get("표본주")
        seL = 표준오차(βL, r2, n)
        seU = (seL * abs(대상["βU_본"] / βL)) if (seL is not None and βL) else None
        값, 조배, 조기 = 대상자체조정(대상, s.get("대상자체조정"))
        if 조기 and seU is not None:
            seU = seU * 조배
        seU2, 이근 = 불확("대상 자체", seU)
        out["회귀대상"] = {"값": 값, "표준오차": seU, "불확실성": seU2, "R2": r2, "표본주": n, "뺀사유": 사유}
        if 조기:
            out["회귀대상"]["조정"] = 조기
        if not 사유 and seU2 and seU2 > 0:
            추정.append(("대상 자체", 값, seU2, "OLS 표준오차(R² %s · %s주)%s%s" % (
                ("%.3f" % r2) if isinstance(r2, (int, float)) else "-", n,
                (" · %s 조정(βL %.3f → %.3f)" % (조기["꼴"], 조기["βL"], 조기["βL조정"])) if 조기 else "", (" · " + 이근) if 이근 else "")))
    산, 산지역, 산줄 = 산업βU값(산업, 사전지역)
    out["업종"] = {"값": 산, "지역": 산지역, "줄": 산줄}
    if 추정:
        가 = sum(1.0 / (se * se) for _k, _v, se, _g in 추정)
        회 = sum(v / (se * se) for _k, v, se, _g in 추정) / 가
        SE = 1.0 / math.sqrt(가)
        out["회귀"] = {"값": 회, "표준오차": SE,
                     "구성": [{"이름": k, "값": v, "표준오차": se, "몫": (1.0 / (se * se)) / 가, "근거": g} for k, v, se, g in 추정]}
    else:
        회 = SE = None
        out["회귀"] = None
    if 회 is None and 산 is None:
        out["까닭"] = "회귀 βU(동종 셋 이상 · 대상 자체)도 업종 βU 도 없다 — 축소가 서지 않는다(사람이 산업 βU 를 넣는다)"
        return out
    if 산 is None:
        w, 사후 = 1.0, 회
        out["까닭"] = "업종 βU 가 없다 — 회귀 βU 그대로(w = 1)"
    elif 회 is None:
        w, 사후 = 0.0, 산
        out["까닭"] = "회귀 βU 가 없다(동종 본값 셋 미만 · 대상 자체 없음) — 업종 βU(w = 0)"
    else:
        w, 사후 = 정밀도가중(회, SE, 산, s)
        out["까닭"] = "회귀 %.3f(표준오차 %.3f) · 업종 %.3f(τ %.2f) — w %.3f" % (회, SE, 산, τ, w)
    out.update({"적용": True, "w": w, "사후": 사후, "현금보정": "후", "가정표식": 가정표식["후"]})
    if 회 is not None and 산:
        out["갈림"] = abs(회 - 산) / 산
        out["★"] = out["갈림"] > out["되묻는갈림"]
    else:
        out["★"] = True
    out["근거"] = ("회귀 βU %s 와 업종 βU %s(다모다란 「%s」 %s 현금보정)를 회귀의 정밀도로 가중했다 — w = τ² ÷ (τ² + SE²) = %.3f, 사후 %.3f%s" % (
        ("%.3f(%s)" % (회, " · ".join("%s %.3f ± %.3f" % (k, v, se) for k, v, se, _g in 추정))) if 회 is not None else "없음",
        ("%.3f" % 산) if 산 is not None else "없음", 산줄 or "-", 산지역 or "-", w, 사후,
        (" · 회귀와 업종이 %.0f%% 갈려 ★(판단 칸. 기본값은 이 사후 값)" % (100 * out["갈림"])) if out.get("갈림") is not None and out["★"] else "")) + " " + 현금보정표식["후"]
    return out


def Ke(β, W):
    """엔진 3번 WACC 구간 값(`R["WACC"]["예측기간"]` — Rf · ERP · 현금비중 · 한계세율 · DE · 부채베타 · 규모프리미엄)으로 βU = β 일 때의 자기자본비용.
    엔진 `wacc계산` 과 같은 식(하마다 · 부채베타 일반형)."""
    if not isinstance(W, dict) or β is None:
        return None
    rf, mrp, t, de = (W.get(k) for k in ("Rf", "ERP", "한계세율", "DE"))
    if None in (rf, mrp, t, de):
        return None
    c = 0.0 if W.get("베타현금보정") == "보정됨" else (W.get("현금비중") or 0.0)      # 보정됨이면 엔진도 다시 나누지 않는다
    bu = β / (1 - c) if c else β
    bd = W.get("부채베타")
    bl = bu * (1 + (1 - t) * de) if bd is None else bu + (bu - bd) * (1 - t) * de
    return rf + bl * mrp + (W.get("규모프리미엄") or 0.0)


def 서열하한(β, W, 문턱=0.02):
    """1.1.4 — 축소 결과(또는 채택 βU) β 의 자기자본비용이 세전 타인자본비용 + 문턱(설정 「베타축소.서열문턱」)보다 낮으면 경보와
    문턱까지 올린 βU. J21 이 이 올린값을 본값으로 쓴다.
    → {"βU", "Ke", "Kd", "차", "문턱", "경보", "하한βU", "올린값", "식"} (셈할 수 없으면 None)."""
    ke = Ke(β, W)
    kd = (W or {}).get("Kd")
    if ke is None or kd is None:
        return None
    rf, mrp, t, de = W["Rf"], W["ERP"], W["한계세율"], W["DE"]
    c = 0.0 if W.get("베타현금보정") == "보정됨" else (W.get("현금비중") or 0.0)
    bd = W.get("부채베타")
    목 = kd + 문턱
    if not mrp:
        return None
    bl = (목 - rf - (W.get("규모프리미엄") or 0.0)) / mrp
    bu = bl / (1 + (1 - t) * de) if bd is None else (bl + bd * (1 - t) * de) / (1 + (1 - t) * de)
    하 = bu * (1 - c) if c else bu
    경 = ke < 목 - 1e-12
    return {"βU": β, "Ke": ke, "Kd": kd, "차": ke - kd, "문턱": 문턱, "경보": 경, "하한βU": 하, "올린값": max(β, 하) if 경 else β,
            "식": "Ke(βU) ≥ 세전 Kd + 문턱 — 하한 βU = (Kd + 문턱 − Rf − 규모프리미엄) ÷ MRP 를 리레버 식으로 되돌린 값"}


def 창이동폭(T판, F판, 키="βU_본"):
    """1.1.4 — 같은 표본을 두 창 끝으로 셈한 두 βU 산출(T 창 · F 창 또는 끝을 옮긴 창) → {"동종 평균": |차|, "대상 자체": |차|, "근거", "짝수"}.
    동종은 두 판 모두에 본값으로 든 회사(종목코드 · 티커)만 짝지어 평균을 견준다. 대상은 `본값.대상자체.βU_본`."""
    def 표본(d):
        낸 = {}
        for z in (d or {}).get("표") or []:
            if not isinstance(z, dict) or z.get("본값제외") or not isinstance(z.get(키), (int, float)):
                continue
            if "(대상)" in ("%s" % (z.get("회사명") or z.get("티커") or "")):
                continue
            k = ("%s" % (z.get("종목코드") or z.get("티커") or "")).strip()
            if k:
                낸[k] = z
        return 낸
    a, b = 표본(T판), 표본(F판)
    짝 = sorted(set(a) & set(b))
    낸 = {"짝수": len(짝)}
    근 = []

    def 통계(d):                                          # 축소가 쓰는 동종 통계(그 판의 축소 블록 · 없으면 세 겹 ②)
        bv = (d or {}).get("본값") or {}
        v = ((bv.get("축소") or {}).get("회귀동종") or {}).get("값")
        return v if isinstance(v, (int, float)) else (bv.get("세겹") or {}).get("전체평균")
    st, sf = 통계(T판), 통계(F판)
    if isinstance(st, (int, float)) and isinstance(sf, (int, float)):
        낸["동종 평균"] = abs(st - sf)
        근.append("동종 평균(축소가 쓰는 통계) %.3f(이 창) · %.3f(비교 창)" % (st, sf))
    if len(짝) >= 기본값최소표본:
        mt, mf = 동종대표([a[k] for k in 짝]), 동종대표([b[k] for k in 짝])
        낸["같은표본"] = abs(mt - mf)
        if "동종 평균" not in 낸:
            낸["동종 평균"] = abs(mt - mf)
        근.append("두 판에 함께 든 %d곳의 평균 %.3f(이 창) · %.3f(비교 창)" % (len(짝), mt, mf))
    ta = (((T판 or {}).get("본값") or {}).get("대상자체") or {}).get("βU_본")
    fa = (((F판 or {}).get("본값") or {}).get("대상자체") or {}).get("βU_본")
    if isinstance(ta, (int, float)) and isinstance(fa, (int, float)):
        낸["대상 자체"] = abs(ta - fa)
        근.append("대상 자체 %.3f(이 창) · %.3f(비교 창)" % (ta, fa))
    elif isinstance(ta, (int, float)) or isinstance(fa, (int, float)):   # 1.1.8 — 한쪽 판에만 대상 자체가 있으면 조용히 건너뛰지 않는다
        낸["대상빠짐"] = "비교 창" if isinstance(ta, (int, float)) else "이 창"
        근.append("**대상 자체가 %s 판에 없어 대상 창 이동 폭을 재지 못했다 — 그 판을 지금 키트로 다시 셈한다(대상 자체 회귀가 드는 판)**" % 낸["대상빠짐"])
    낸["근거"] = " · ".join(근)
    return 낸


def 주봉회귀(대상주봉, 지수주봉, 끝, 주수=260):
    """주봉 캐시([[날짜, 종가]] 또는 {날짜: 종가})의 로그 수익률 OLS — 창 끝(YYYYMMDD) 이하 마지막 주수+1 주. → {"βL", "R2", "표본주", "창"} 또는 None."""
    y0, x0 = dict(대상주봉 or {}), dict(지수주봉 or {})
    끝 = ("%s" % 끝).replace("-", "")[:8]
    날 = sorted(d for d in set(y0) & set(x0) if ("%s" % d).replace("-", "")[:8] <= 끝)[-(주수 + 1):]
    쌍 = [(math.log(x0[날[i]] / x0[날[i - 1]]), math.log(y0[날[i]] / y0[날[i - 1]])) for i in range(1, len(날))
         if y0[날[i]] and y0[날[i - 1]] and x0[날[i]] and x0[날[i - 1]]]
    if len(쌍) < 30:
        return None
    n = len(쌍)
    mx, my = sum(a for a, _b in 쌍) / n, sum(b for _a, b in 쌍) / n
    sxx = sum((a - mx) ** 2 for a, _b in 쌍)
    sxy = sum((a - mx) * (b - my) for a, b in 쌍)
    syy = sum((b - my) ** 2 for _a, b in 쌍)
    if not sxx or not syy:
        return None
    return {"βL": sxy / sxx, "R2": sxy * sxy / (sxx * syy), "표본주": n, "창": [날[0], 날[-1]]}


def 축소기본값(옛기본값, 축소):
    """`축소규칙` 이 섰으면 3단계 기본값을 사후 값으로 덮는다(옛 값은 `덮은기본값`). 아니면 옛 값 그대로."""
    if not 축소 or not 축소.get("적용"):
        return 옛기본값
    옛 = dict(옛기본값 or {})
    return {"값": 축소["사후"], "출처": "정밀도 가중 축소(%s)" % 축소.get("까닭"), "표본수": 옛.get("표본수"), "★": bool(축소.get("★")),
            "w": 축소.get("w"), "회귀": (축소.get("회귀") or {}).get("값"), "업종": (축소.get("업종") or {}).get("값"), "근거": 축소.get("근거"),
            "현금보정": "후", "가정표식": 가정표식["후"],
            "덮은기본값": {k: 옛.get(k) for k in ("값", "출처")}}


def 판단경보문턱():
    """`판단경보문턱.json`(개정안 1-1 · 1-4)을 {이름: 값} 으로 읽는다. 파일이 깨지면 예외를 그대로 낸다(문턱이 조용히 비면 경보가 사라진다)."""
    import io as _io
    import json as _json
    import os as _os
    p = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "판단경보문턱.json")
    d = _json.load(_io.open(p, encoding="utf-8"))
    return {k: v["값"] for k, v in d.items() if isinstance(v, dict) and "값" in v}


판정문턱["R2중앙"] = float(판단경보문턱()["βU본값결정계수중앙"])


def _날8(v):
    """YYYY-MM-DD · YYYYMMDD 를 YYYYMMDD 로. 못 읽으면 None."""
    s = ("%s" % (v or "")).replace("-", "").strip()[:8]
    return s if len(s) == 8 and s.isdigit() else None


def 업종βU_T이하(산업, 기준일, 사전지역=None):
    """1-1 둘째 경로의 재료. 대상 매핑 줄의 업종 βU(현금보정)를 지역 차례(`_지역차례`)로 보되 판 갱신일이 평가기준일 이하인 줄만 쓴다.
    돌려줌: {"값", "지역", "줄", "판", "평가기준일", "지역값": {지역: 값}, "까닭", "버린판": [(지역, 판 갱신일)]}. 갱신일을 못 읽은 줄도 쓰지 않는다."""
    out = {"값": None, "지역": None, "줄": (산업 or {}).get("줄"), "판": None, "평가기준일": 기준일, "지역값": {}, "까닭": None, "버린판": []}
    if not 산업 or not 산업.get("산업"):
        out["까닭"] = "업종 βU 재료 없음(매핑 줄을 못 찾았거나 대조를 못 돌렸다)"
        return out
    T, 판들, 차례 = _날8(기준일), {}, _지역차례(산업, 사전지역)
    for x in 산업["산업"]:
        v, 곳, 판 = x.get("βU현금보정"), (x.get("지역") or "").upper(), (x.get("판") or {}).get("파일갱신일")
        if not isinstance(v, (int, float)) or v <= 0 or 곳 not in 차례:
            continue
        if T is None or _날8(판) is None or _날8(판) > T:
            out["버린판"].append((곳, 판 or "갱신일 모름"))
        else:
            out["지역값"][곳], 판들[곳] = float(v), 판
    곳 = next((k for k in 차례 if k in out["지역값"]), None)
    if 곳:
        out.update({"값": out["지역값"][곳], "지역": 곳, "판": 판들[곳]})
        return out
    out["까닭"] = ("평가기준일 이하 판이 없다(%s)" % " · ".join("%s %s" % z for z in out["버린판"])) if out["버린판"] else "매핑 줄에 업종 βU 값이 없다"
    return out


def _보강설정():
    """`갭해석설정.json` 「베타보강」(회귀창 · 참고창 · 해외최대곳 · 설명력감쇠). 파일이 깨지거나 칸이 없으면 예외를 그대로 낸다(판단값을 코드에서 지어내지 않는다)."""
    import io as _io
    import json as _json
    import os as _os
    p = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "갭해석설정.json")
    return _json.load(_io.open(p, encoding="utf-8"))["베타보강"]


def 해외보강행(표):
    """βU 표에서 설명력을 보강하려고 더한 해외 동종 행(`peer_병합.py --해외보강`)만. C1 핵심 표본과 섞지 않는다(핵심 칸은 False)."""
    return [z for z in 표 or [] if isinstance(z, dict) and z.get("해외보강")]


def _본행(행들):
    return [z for z in 행들 or [] if not z.get("본값제외") and isinstance(z.get("βU_본"), (int, float))]


def 창판(z, 창):
    """동종 한 행을 회귀 창 하나로 본 판. 「기본창」 은 그 행 그대로, 「3년창」 은 조립기가 함께 낸 3년 회귀(βL_3년 · R2_3년)를 같은 자본구조로 벗긴 것
    (`요약` 의 대안_3년창과 같은 셈). 그 창의 회귀가 없으면 None."""
    if 창 == "기본창":
        return z
    if 창 != "3년창":
        raise ValueError("모르는 회귀 창 「%s」(갭해석설정 「베타보강」 회귀창 · 참고창)" % 창)
    βL, r2, c = z.get("βL_3년"), z.get("R2_3년"), z.get("현금비중_본")
    if not isinstance(βL, (int, float)) or not isinstance(r2, (int, float)) or not isinstance(c, (int, float)) or c >= 1:
        return None
    bu = 무차입(βL, z.get("DE_본"), z.get("세율"), z.get("부채베타"))
    if bu is None:
        return None
    n = min(z.get("표본주") or 문턱["최소주"], 문턱["최소주"])          # 3년 = 156주
    return dict(z, βL=βL, R2=r2, 표본주=n, SE=표준오차(βL, r2, n), βU_본전=bu, βU_본=bu / (1 - c))


def _표본표준오차(판):
    """동종 평균의 표준오차. 돌려줌: (값, 근거). 셋 이상이면 부트스트랩 구간 ÷ 3.92(축소규칙과 같다). 한두 곳이면 구간이 서지 않아
    회사 사이 흩어짐과 회귀 표준오차(βU 로 옮긴 값) 가운데 큰 쪽을 쓴다(두 값이 우연히 붙었다고 정밀하다고 보지 않는다)."""
    if len(판) >= 3:
        return _대표값표준오차(판, 부트스트랩(판))
    회 = [z["SE"] * abs(z["βU_본"] / z["βL"]) for z in 판 if isinstance(z.get("SE"), (int, float)) and z.get("βL")]
    흩 = statistics.stdev(z["βU_본"] for z in 판) / math.sqrt(len(판)) if len(판) == 2 else 0.0
    회 = math.sqrt(statistics.mean(x * x for x in 회) / len(판)) if len(회) == len(판) else None
    if 회 is None and not 흩:
        return None, "동종 %d곳의 회귀 표준오차가 없다" % len(판)
    return max(회 or 0.0, 흩), "동종 %d곳: 회귀 표준오차와 회사 사이 흩어짐 가운데 큰 쪽" % len(판)


보강규칙판 = "늘당김/3"                                       # 이 표지가 없는 산출은 옛 셈(문턱 위에서 당기지 않음 · 창 고르기)이라 J21 이 표에서 다시 셈한다


def 동종보강(행들, 해외행=None, 업종=None, 까닭=None, 문=None, 설=None):
    """동종 값을 업종 βU 쪽으로 당긴다. 모든 회사에 같은 식을 건다. 값을 보기 전에 정한 차례 하나(설정 「베타보강」 · 「베타축소」).
      1. 해외 동종(`해외보강행`) 가운데 본값 규칙을 지난 회사를 표본에 더한다
      2. 회귀 창은 「회귀창」(5년) 하나다. 「참고창」(3년)은 같은 표본으로 재어 나란히 싣기만 한다
      3. 업종 βU 쪽으로 정밀도 가중 축소한다(정밀도 몫 = τ² ÷ (τ² + SE²) · `축소규칙` 과 같은 식). 표준오차는 베타 크기에 비례해
         결정계수가 낮은 표본도 정밀해 보인다. 그래서 결정계수 중앙값이 문턱보다 낮은 만큼 동종 몫을 더 줄인다:
         w = 정밀도 몫 × min(1, 결정계수 중앙값 ÷ 문턱)^설명력감쇠(설정 「베타보강.설명력감쇠」 · 0 이면 끈다)
    문턱 · 띠는 경보(「남은까닭」)로만 남는다.
    1.10. 동종 몫의 상한: 곳수가 「동종최소곳」 밑이면 곳 ÷ 최소곳. 약한 동종(곳수 · 결정계수가 문턱 밑)만 업종과 「업종갈림폭」 넘게 갈리면 갈림폭 ÷ |동종 − 업종|.
    업종 βU 가 없을 때만 당기지 않고 표지(「축소못한까닭」)를 단다.
    행들 = 본값행을 거친 핵심 묶음 · 업종 = {"값", "줄", "지역", "판"}(평가기준일 이하 판만) · 까닭 = 표본 경보 글 목록(`보강까닭`).
    돌려줌: dict(값 · 방식 · 원값 · 해외 · 창 · 보강값 · 축소 …) · 동종이 한 곳도 없으면 None."""
    문 = dict(판단경보문턱(), **(문 or {}))
    설 = 설 if 설 is not None else _보강설정()
    최소, 띠, r2문 = 설["동종최소곳"], [float(x) for x in 문["βU띠"]], float(문["βU본값결정계수중앙"])

    def 잰(판):
        r2 = [z["R2"] for z in 판 if isinstance(z.get("R2"), (int, float))]
        return {"값": 동종대표(판) if 판 else None, "곳": len(판), "R2중앙": statistics.median(r2) if r2 else None}
    본, 해 = _본행(행들), _본행(해외행)
    표본 = 본 + 해
    if not 표본:
        return None
    이름 = lambda z: "%s" % (z.get("회사명") or z.get("티커") or z.get("종목코드") or "-")      # noqa: E731
    해외 = {"더함": [{"회사": 이름(z), "티커": z.get("티커"), "βU": z["βU_본"], "R2": z.get("R2"), "까닭": z.get("보강까닭")} for z in 해],
          "뺌": [{"회사": 이름(z), "까닭": list(z.get("본값제외") or []) or ["βU 를 세우지 못함"]} for z in 해외행 or [] if z not in 해]}
    해외["글"] = ("해외 동종 %d곳을 더함(%s)" % (len(해), ", ".join(이름(z) for z in 해))) if 해 else "해외 동종을 더하지 못함(병합 표에 해외 보강 행이 없다)"
    창들, 판 = [], None
    for 창 in [설["회귀창"]] + [x for x in 설.get("참고창") or [] if x != 설["회귀창"]]:
        이판 = [창판(z, 창) for z in 표본]
        못 = sum(1 for z in 이판 if z is None)
        창들.append(dict({"창": 창, "못잰곳": 못}, **(잰(이판) if not 못 else {"값": None, "곳": len(이판) - 못, "R2중앙": None})))
        판 = 이판 if 판 is None else 판
    if any(z is None for z in 판):                             # 설정의 회귀창을 바꿨을 때만. 조용히 다른 창을 쓰지 않는다
        raise ValueError("회귀 창 「%s」 을 못 잰 동종이 있다(갭해석설정 「베타보강.회귀창」)" % 설["회귀창"])
    줄 = 창들[0]
    낮음 = 줄["R2중앙"] is not None and 줄["R2중앙"] < r2문
    남은 = ((["결정계수 중앙값 %.2f < %.2f" % (줄["R2중앙"], r2문)] if 낮음 else [])
          + (["표본 %d곳 < %d" % (줄["곳"], 최소)] if 줄["곳"] < 최소 else [])
          + (["값 %.3f 이 띠 [%.1f, %.1f] 밖" % (줄["값"], 띠[0], 띠[1])] if not 띠[0] <= 줄["값"] <= 띠[1] else []))
    out = {"규칙판": 보강규칙판, "켠까닭": list(까닭 or []), "원값": 잰(본), "해외": 해외,
           "창": {"후보": 창들, "고른": 줄["창"], "규칙": "회귀 창은 하나로 고정(다른 창은 참고) · 같은 표본"},
           "보강값": {k: 줄[k] for k in ("값", "곳", "R2중앙")}, "남은까닭": 남은, "설명력낮음": 낮음, "축소": None,
           "값": 줄["값"], "방식": "보강한 동종 평균", "현금보정": "후",
           "표본": [{"이름": 이름(z), "코드": z.get("종목코드") or z.get("티커"), "βL": z.get("βL"), "DE": z.get("DE_본") if z.get("DE_본") is not None else z.get("DE"),
                   "세율": z.get("세율"), "현금비중": z.get("현금비중_본"), "부채베타": z.get("부채베타"), "βU": z.get("βU_본")} for z in 판]}
    산 = (업종 or {}).get("값")
    se, 근 = _표본표준오차(판)
    if not isinstance(산, (int, float)) or se is None:
        out["방식"] = "보강한 동종 평균(축소 못 함)"
        out["축소못한까닭"] = "평가기준일 이하 판 업종 βU 가 없다" if not isinstance(산, (int, float)) else 근
        return out
    s = _축소설정()
    정밀, _ = 정밀도가중(줄["값"], se, 산, s)
    감쇠 = min(1.0, 줄["R2중앙"] / r2문) ** float(설["설명력감쇠"]) if 낮음 else 1.0
    갈, 폭 = abs(줄["값"] - 산), float(설["업종갈림폭"])       # 강한 동종은 묶지 않는다(J21 벌어짐 경보만)
    상한 = min(1.0, 줄["곳"] / float(최소), 폭 / 갈 if 갈 > 폭 and (낮음 or 줄["곳"] < 최소) else 1.0)
    w = min(정밀 * 감쇠, 상한)
    사후 = w * 줄["값"] + (1 - w) * 산
    out["축소"] = {"w": w, "정밀도몫": 정밀, "설명력배율": 감쇠, "몫상한": 상한, "사후": 사후, "표준오차": se, "표준오차근거": 근, "τ": float(s["사전표준편차"]), "배수": float(s["회귀표준오차배수"]),
                 "동종": 줄["값"], "업종": 산, "줄": 업종.get("줄"), "지역": 업종.get("지역"), "판": 업종.get("판"),
                 "식": "사후 = w × 동종 + (1 − w) × 업종 · w = min(τ² ÷ (τ² + (배수 × 표준오차)²) × min(1, 결정계수 중앙값 ÷ 문턱)^설명력감쇠, 곳 ÷ 최소곳, 약한 동종만 갈림폭 ÷ |동종 − 업종|)"}
    out.update({"값": 사후, "방식": "업종 쪽으로 축소한 동종 값"})
    return out


def 보강글(보):
    """근거글에 싣는 보강 한 줄."""
    창 = next(x for x in 보["창"]["후보"] if x["창"] == 보["창"]["고른"])
    r2 = lambda v: ("%.2f" % v) if isinstance(v, (int, float)) else "-"              # noqa: E731
    글 = "보강(%s): %s · 회귀 창 %s(%s) · 동종 %.3f %d곳 R² 중앙 %s" % (
        " · ".join(보["켠까닭"]) or "표본 경보 없음", 보["해외"]["글"], 보["창"]["고른"],
        " · ".join("%s R² %s" % (x["창"], r2(x["R2중앙"]) if not x["못잰곳"] else "못 잼(%d곳)" % x["못잰곳"]) for x in 보["창"]["후보"]),
        창["값"], 창["곳"], r2(창["R2중앙"]))
    축 = 보.get("축소")
    if 축:
        글 += " · 축소(%s): 동종 몫 %.0f%%(정밀도 몫 %.0f%% × 설명력 배율 %.2f · 표준오차 %.3f · τ %.2f) · 업종 %.3f · 축소 값 %.3f" % (
            " · ".join(보["남은까닭"]) or "늘 건다", 축["w"] * 100, 축["정밀도몫"] * 100, 축["설명력배율"], 축["표준오차"], 축["τ"], 축["업종"], 축["사후"])
    elif 보.get("축소못한까닭"):
        글 += " · 축소 못 함(%s)" % 보["축소못한까닭"]
    return 글


def 대체순서(행들, 산업=None, 대상=None, 대상판정=None, 기준일=None, 사전지역=None, 문=None, 환율=None, 해외행=None, 해외없음=None, 해외해당=True):
    """값을 보기 전에 정한 βU 차례 하나. 비슷한 회사(동종)가 먼저이고, 동종이 한 곳이라도 있으면 늘 같은 식으로 업종 βU 쪽으로 당긴다.
      동종보강  `동종보강`(해외 동종 더하기 · 5년 창 · 업종 βU 쪽 정밀도 가중 축소). 후보 「본값」 은 당기기 전 국내 핵심 평균이고 견주는 값이다
      업종      평가기준일 이하 판 업종 βU(다모다란 현금보정 · 대상 매핑 줄). 동종을 한 곳도 세울 수 없을 때만
      대상자체  대상 자체 회귀 βU(지주형 · 연결 지주 · 캡티브 · 차입 미확정 같은 구조 사유가 없을 때). 업종 βU 도 없을 때만
    1.4.0. 표본 수 · 결정계수 · 소형 과반 · 띠는 길을 바꾸지 않는다. 경보와 문항으로만 남는다(문턱 앞뒤에서 값이 이어진다).
    그 밖에는 업종 βU 를 축소의 사전값과 대조값으로만 쓴다. 해외행 = 해외 보강 행(`해외보강행`) · 해외없음 = 해외 자료 없이 가라고 사람이 정한 까닭 · 해외해당 = False 면 미국 대상.
    동종 규모: 본값 표본 회사의 시가총액 ÷ 대상 시가총액이 `βU규모비` 밑인 곳이 `βU소형다수비` 를 넘으면(과반) ★ · 문항을 남긴다
    (`소형다수` · 규모 글). 규모 비교는 같은 통화로 한다(`동종규모`).
    동종 벌어짐: 본값 평균이 대상 자체 회귀(쓸 수 있을 때) · 업종 βU 와 `βU벌어짐폭` 넘게 벌어지면 경로는 그대로 두고 ★ · 문항 · 근거글.
    도구는 경로와 후보를 내고 `근거글` 을 짓는다. 값을 가정에 넣는 것은 사람(본선) · 판단모형 J21 이다.
    돌려줌: {"경로", "값", "후보": {본값 · 동종보강 · 업종 · 대상자체}, "보강", "띠", "띠밖", "문항": [...], "★", "근거글"}"""
    문 = dict(판단경보문턱(), **(문 or {}))
    띠 = [float(x) for x in 문["βU띠"]]
    본행 = _본행(행들)
    b = [z["βU_본"] for z in 본행]
    # 표본 설명력: 본값 표본(βU_본 이 선 회사)의 회귀 결정계수 중앙값. `요약` 의 판정과 같은 표본 · 같은 칸이다
    r2s = [z["R2"] for z in 본행 if isinstance(z.get("R2"), (int, float))]
    물 = []
    r2중, 본중 = statistics.median(r2s) if r2s else None, 동종대표(본행, 물림=물) if b else None
    r2문 = float(문["βU본값결정계수중앙"])
    설명력낮음 = r2중 is not None and r2중 < r2문
    규모 = 동종규모(행들, 대상, 문, 환율)
    소형다수 = bool(규모 and 규모["소형다수"])
    까닭 = 보강까닭(len(b), 본중, r2중, 규모["글"] if 소형다수 else None, 문)
    후보 = {"본값": {"값": 본중, "개별평균": statistics.mean(b) if b else None, "물러섬": 물[0] if 물 else None, "곳": len(b), "R2중앙": r2중, "쓸수있나": False,
                  "까닭": " · ".join(까닭) or "업종 쪽으로 당기기 전 값(견주는 값)"}}
    업 = 업종βU_T이하(산업, 기준일, 사전지역)
    보 = 동종보강(행들, 해외행, 업, 까닭, 문)
    if 보 and 해외없음:
        보["해외"].update({"없음까닭": 해외없음, "글": "해외 동종 자료 없이 국내만으로 쟀다(%s)" % 해외없음})
    후보["동종보강"] = ({"값": 보["값"], "곳": 보["보강값"]["곳"], "R2중앙": 보["보강값"]["R2중앙"], "방식": 보["방식"], "쓸수있나": True, "까닭": None}
                    if 보 else {"값": None, "곳": 0, "R2중앙": None, "방식": None, "쓸수있나": False,
                               "까닭": "동종을 한 곳도 세우지 못함"})
    후보["업종"] = {"값": 업["값"], "줄": 업["줄"], "지역": 업["지역"], "판": 업["판"], "평가기준일": 업.get("평가기준일"), "지역값": 업.get("지역값"), "쓸수있나": 업["값"] is not None,
                  "까닭": 업["까닭"], "버린판": 업["버린판"], "줄규칙": (산업 or {}).get("줄규칙"),
                  "대안줄": (산업 or {}).get("대안줄"), "분류경보": (산업 or {}).get("분류경보")}
    사유 = [x for x in ((대상판정 or {}).get("사유") or []) if "결정계수" not in ("%s" % x)]
    대값 = (대상 or {}).get("βU_본") if isinstance(대상, dict) else None
    후보["대상자체"] = {"값": 대값 if isinstance(대값, (int, float)) else None, "R2": (대상 or {}).get("R2") if isinstance(대상, dict) else None,
                    "쓸수있나": isinstance(대값, (int, float)) and not 사유,
                    "까닭": ("; ".join(사유) if 사유 else None) if isinstance(대값, (int, float)) else "대상 자체 회귀 없음"}
    경로 = next((k for k in ("동종보강", "업종", "대상자체") if 후보[k]["쓸수있나"]), None)
    값 = 후보[경로]["값"] if 경로 else None
    벌어짐 = 동종벌어짐(본중, {"대상 자체 회귀": 후보["대상자체"]["값"] if 후보["대상자체"]["쓸수있나"] else None,
                          "업종": 후보["업종"]["값"]}, 문)
    띠밖 = 값 is not None and not (띠[0] <= 값 <= 띠[1])
    문항 = []
    if 보:
        if 까닭:
            문항.append("%s. 동종을 버리지 않고 %s. 기본값은 %s %.3f 이다(동종 원값 %s). 이 값을 그대로 쓸지, 동종 표본을 바꿀지 사람이 정한다"
                      % (" · ".join(까닭), "업종 쪽으로 당겼다" if 보["축소"] else "그대로 썼다", 보["방식"], 보["값"], ("%.3f" % 본중) if 본중 is not None else "없음"))
        if not 보["해외"]["더함"] and 해외해당:
            문항.append("해외 동종 자료 없이 국내 회사만으로 쟀다(%s)" % 해외없음 if 해외없음 else
                      "해외 동종을 더하지 않았다. `동종명단.py` 가 자른 명단으로 `peer_병합.py --동종명단 · --해외보강` 을 돌린다(더할 곳이 없으면 까닭이 명단에 남는다)")
        if 보.get("축소못한까닭"):
            문항.append("업종 베타를 받지 못해 업종 쪽 보정을 하지 않았다. 유사기업 평균만 썼다(%s). 이 사실을 레터에 적는다" % 보["축소못한까닭"])
    갈 = 갈림글(b) if b else None
    if 갈:
        문항.append(갈)
    if 벌어짐:
        문항.append("%s. 어느 값이 맞는지 벌어짐이 말해 주지 않는다. 지금 %s 경로다" % (벌어짐글(본중, 벌어짐, 문), 경로 or "없음"))
    if 경로 is None:
        문항.append("βU 경로(동종 · 평가기준일 이하 판 업종 · 대상 자체 회귀)가 모두 서지 않았다. 사람이 βU 와 근거를 정한다")
    if 띠밖:
        문항.append("고른 βU %.3f(%s 경로)가 띠 [%.1f, %.1f] 밖이다. 경로 · 표본이 맞는지 확인한다(띠 밖이 틀렸다는 뜻은 아니다)" % (값, 경로, 띠[0], 띠[1]))
    if 경로 == "업종" or (보 and 보["축소"] and (까닭 or 후보["업종"]["대안줄"] or 후보["업종"]["분류경보"])):
        대안 = 후보["업종"]["대안줄"]
        대안 = 대안.get("줄") if isinstance(대안, dict) else 대안
        문항.append("업종 βU 를 %s 썼다. 다모다란 매핑 줄 「%s」(%s · 판 %s)이 대상 사업과 맞는지 확인한다%s" % (
            "기본값으로" if 경로 == "업종" else "축소의 사전값으로", 업["줄"] or "-", 업["지역"] or "-", 업["판"] or "-",
            (". 동종 다수의 줄: 「%s」" % 대안) if 대안 else ""))
    # 두 지수(대상 회귀 지수 · 상장지수)를 기존 판정(본값규칙이면_제외)처럼 본다. 둘 다 문턱 밑일 때만 잡음으로 묻는다
    r2 = 후보["대상자체"]["R2"]
    r2상 = (대상 or {}).get("R2_상장지수") if isinstance(대상, dict) else None
    if 경로 == "대상자체" and isinstance(r2, (int, float)) and r2 < 문턱["R2"] and \
            not (isinstance(r2상, (int, float)) and r2상 >= 문턱["R2"]):
        문항.append("대상 자체 회귀의 결정계수 %.3f%s 가 %.2f 미만이다(두 지수 모두 · 회귀 잡음). 이 값을 쓸지, 동종 표본을 세우거나 업종 판을 받을지 정한다"
                  % (r2, (" · 상장지수 %.3f" % r2상) if isinstance(r2상, (int, float)) else "", 문턱["R2"]))
    if 업["버린판"] and not 후보["업종"]["쓸수있나"] and 경로 != "본값":
        문항.append("업종 βU 가 평가기준일 뒤 판뿐이라 쓰지 않았다(%s). 다모다란 옛 판(archives)을 받아 공용 캐시로 주면 선다"
                  % " · ".join("%s %s" % z for z in 업["버린판"]))

    def 글(k, 이름):
        c = 후보[k]
        v = ("%.3f" % c["값"]) if c["값"] is not None else "없음"
        덧 = {"본값": " %d곳%s%s" % (c.get("곳", 0), (" R² 중앙 %.2f" % c["R2중앙"]) if isinstance(c.get("R2중앙"), (int, float)) else "",
                                  "(%s)" % c["물러섬"] if c.get("물러섬") else ""),
              "업종": " 「%s」 %s 판 Date updated %s(평가기준일 %s)" % (c.get("줄") or "-", c.get("지역") or "-", c.get("판") or "-", 업.get("평가기준일") or "-"),
              "대상자체": (" R² %.3f" % c["R2"]) if isinstance(c.get("R2"), (int, float)) else ""}[k]
        쓸 = c["쓸수있나"] or k == "본값"
        return "%s %s%s%s" % (이름, v, 덧, "" if 쓸 else "(못 씀: %s)" % (c.get("까닭") or "-"))
    # 모든 경로가 현금보정 후다(βU_본 평균 · 다모다란 「corrected for cash」 · 대상 자체 βU_본). 가정에는 표식 보정됨을 단다
    for k in 후보:
        후보[k]["현금보정"] = "후"
    근거글 = "[βU 경로: %s] %s%s%s · 후보: %s · %s · %s · 띠 [%.1f, %.1f] %s · %s 가정 구조.할인.베타현금보정 = %s(3번 11 현금비중으로 다시 나누지 않는다)" % (
        경로 or "없음", ("%.3f" % 값) if 값 is not None else "값 없음", (" · " + 보강글(보)) if 보 else "",
        (" · " + 벌어짐글(본중, 벌어짐, 문)) if 벌어짐 else "",
        글("본값", "동종 본값 평균"), 글("업종", "평가기준일 이하 판 업종 βU"), 글("대상자체", "대상 자체 회귀"),
        띠[0], 띠[1], ("밖" if 띠밖 else "안") if 값 is not None else "-", 현금보정표식["후"], 가정표식["후"])
    return {"경로": 경로, "값": 값, "후보": 후보, "보강": 보, "띠": 띠, "띠밖": 띠밖, "문항": 문항, "현금보정": "후", "가정표식": 가정표식["후"],
            "설명력낮음": 설명력낮음, "R2중앙": r2중, "R2문턱": r2문, "소형다수": 소형다수, "규모": 규모, "벌어짐": 벌어짐,
            "★": bool(띠밖 or 경로 != "동종보강" or 까닭 or 벌어짐 or 보.get("축소못한까닭")), "근거글": 근거글,
            "규칙": "동종 먼저: 동종 평균(국내 핵심 + 해외 동종 · 5년 창)을 업종 βU 쪽으로 늘 당김(동종 몫 = 정밀도 몫 × min(1, 결정계수 중앙값 ÷ %.2f)) · "
                  "동종이 0곳이면 평가기준일 이하 판 업종 βU · 대상 자체 회귀" % r2문}


지역말 = {"GLOBAL": "글로벌", "EM": "신흥시장", "US": "미국", "JAPAN": "일본"}


def 차례줄(순서):
    """레터 · 듀엣이 함께 쓰는 βU 후보 표의 줄. 순서 = `본값.순서`. 새 꼴(동종보강 후보가 있는 산출)이 아니면 [].
    돌려줌: [{"이름", "쉬운이름", "값길", "값", "곳", "R2길", "R2"}]. 길은 순서 dict 안의 칸 자리(목록)다."""
    후 = (순서 or {}).get("후보") if isinstance(순서, dict) else None
    if not isinstance(후, dict) or not isinstance(후.get("동종보강"), dict):
        return []
    보 = 순서.get("보강") if isinstance(순서.get("보강"), dict) else None

    def 줄(이름, 쉬운, 값길, 곳, R2길):
        def 집(길):
            v = 순서
            for k in 길 or []:
                v = v.get(k) if isinstance(v, dict) else None
            return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None
        return {"이름": 이름, "쉬운이름": 쉬운, "값길": 값길, "값": 집(값길), "곳": 곳, "R2길": R2길, "R2": 집(R2길)}
    물 = 후["본값"].get("물러섬")
    낸 = [줄("동종 평균(%s)" % (물 or "다모다란 방식"), "비슷한 회사들의 평균", ["후보", "본값", "값"], 후["본값"].get("곳"), ["후보", "본값", "R2중앙"])]
    if not 물:
        낸.append(줄("동종 평균(회사별로 벗긴 뒤 평균, 종전 방식)", "회사마다 따로 구해 낸 평균", ["후보", "본값", "개별평균"], 후["본값"].get("곳"), ["후보", "본값", "R2중앙"]))
    if 보:
        더, 창 = len(보["해외"]["더함"]), 보["창"]["고른"]
        if 더 or 창 != "기본창":
            이 = " · ".join(([("해외 동종 %d곳을 더함" % 더)] if 더 else []) + (["3년 회귀 창"] if 창 == "3년창" else []))
            쉬 = " · ".join((["해외 회사를 더함"] if 더 else []) + (["재는 기간을 줄임"] if 창 == "3년창" else []))
            낸.append(줄("보강한 동종 평균(%s)" % 이, "비슷한 회사를 보강한 값(%s)" % 쉬, ["보강", "보강값", "값"], 보["보강값"]["곳"], ["보강", "보강값", "R2중앙"]))
        if 보.get("축소"):
            낸.append(줄("업종 쪽으로 당긴 값(본값)", "업종 평균을 섞은 값", ["보강", "축소", "사후"], None, None))
    지 = 후["업종"].get("지역값")
    for 곳 in sorted(지 or {}, key=lambda k: (k != "GLOBAL", k)):
        낸.append(줄("업종 평균(%s)" % 지역말.get(곳, 곳), "업종 평균(%s)" % 지역말.get(곳, 곳), ["후보", "업종", "지역값", 곳], None, None))
    if not 지:                                                  # 옛 산출(지역값 없음)
        낸.append(줄("업종 평균", "업종 평균", ["후보", "업종", "값"], None, None))
    낸.append(줄("대상 자체 회귀", "이 회사 자신의 주가로 잰 값", ["후보", "대상자체", "값"], None, ["후보", "대상자체", "R2"]))
    return [x for x in 낸 if x["값"] is not None]


def 보강까닭(곳, 값, R2중앙, 규모글, 문=None):
    """동종 표본의 경보 목록(빈 목록이면 경보 없음). 길이나 값을 바꾸지 않는다. 조립기(`대체순서`)와 판단모형 J21 이 같은 함수로 가른다."""
    문 = dict(판단경보문턱(), **(문 or {}))
    lo, hi = (float(x) for x in 문["βU띠"])
    까 = []
    최소 = _보강설정()["동종최소곳"]
    if 곳 < 최소:
        까.append("동종 본값 표본 %d곳 < %d" % (곳, 최소))
    if R2중앙 is not None and R2중앙 < float(문["βU본값결정계수중앙"]):
        까.append("표본 설명력 낮음(동종 본값 결정계수 중앙값 %.2f < %.2f)" % (R2중앙, float(문["βU본값결정계수중앙"])))
    if 규모글:
        까.append(규모글)
    if 값 is not None and not lo <= 값 <= hi:
        까.append("동종 본값 평균 %.3f 이 띠 [%.1f, %.1f] 밖" % (값, lo, hi))
    return 까


# 조립기마다 시가총액을 그 시장의 거래 통화로 낸다(`peer_조립` 국내 원 · `peer_βU_us` 미국 달러). 행에 `시가총액통화` 가 있으면 그 칸이 먼저다
시장통화 = {"국내": "KRW", "미국": "USD"}


def 시총통화(z):
    """βU 표 행(또는 대상 자체 dict)의 시가총액 통화. `시가총액통화` 칸 · 없으면 `시장` 칸(병합 표) · 둘 다 없으면 None(같은 표 · 같은 단위로 본다)."""
    if not isinstance(z, dict):
        return None
    통 = ("%s" % (z.get("시가총액통화") or "")).strip().upper()
    return 통 or 시장통화.get(z.get("시장"))


def 환율표(폴더, 기준일):
    """평가기준일 환율(`peer_환율.py` 산출 `_raw/peers/환율_<YYYYMMDD>.json` · 원화고시)을 {"원화당": {통화: 1통화당 원}, "출처", "기준일", "고시일", "파일"} 로.
    파일이 없거나 못 읽으면 None(환산하지 않는다 · 지어내지 않는다)."""
    import io as _io
    import json as _json
    import os as _os
    d8 = _날8(기준일)
    if not 폴더 or not d8:
        return None
    for 이름 in ("환율_%s.json" % d8, "환율_%s-%s-%s.json" % (d8[:4], d8[4:6], d8[6:])):
        p = _os.path.join(폴더, 이름)
        if not _os.path.exists(p):
            continue
        try:
            d = _json.load(_io.open(p, encoding="utf-8"))
        except (OSError, ValueError):
            return None
        원 = {"KRW": 1.0}
        고시일 = {}
        for 키, x in ((d or {}).get("원화고시") or {}).items():
            m = ("%s" % 키).upper()
            if isinstance(x, dict) and m.startswith("FX_") and m.endswith("KRW") and isinstance(x.get("원화당"), (int, float)) and x["원화당"] > 0:
                원[m[3:-3]] = float(x["원화당"])
                고시일[m[3:-3]] = x.get("고시일")
        return {"원화당": 원, "출처": (d or {}).get("출처"), "기준일": (d or {}).get("기준일"), "고시일": 고시일, "파일": 이름}
    return None


def 동종규모(행들, 대상, 문=None, 환율=None):
    """본값 표본(본값에서 빠지지 않고 βU_본 이 선 회사)의 시가총액을 대상 시가총액과 견준다(βU 표의 `시가총액` 칸).
    통화(`시총통화`)가 같으면 그대로 나누고, 다르면 평가기준일 환율(`환율표` 산출 · 1통화당 원)로 원화로 바꿔 나눈다.
    통화가 다른데 환율이 없으면 그 회사의 비는 None(작은 곳으로 세지 않는다 · `환산.못한곳` 에 적는다).
    돌려줌: {"곳", "작은곳", "비들", "문턱", "다수비", "소형다수", "글", "환산", "대상통화"} · 대상 시가총액을 모르면 None(작은 곳으로 세지 않는다)."""
    문 = dict(판단경보문턱(), **(문 or {}))
    대캡 = (대상 or {}).get("시가총액") if isinstance(대상, dict) else None
    if not isinstance(대캡, (int, float)) or 대캡 <= 0 or 문.get("βU규모비") is None:
        return None
    본 = [z for z in 행들 or [] if not z.get("본값제외") and isinstance(z.get("βU_본"), (int, float))]
    if not 본:
        return None
    대통 = 시총통화(대상)
    행통 = {시총통화(z) for z in 본} - {None}
    if 대통 is None and len(행통) == 1:                       # 대상 통화 표시가 없는 옛 표 · 행이 한 통화뿐이면 같은 표 · 같은 단위로 본다
        대통 = next(iter(행통))
    원 = (환율 or {}).get("원화당") if isinstance(환율, dict) else None
    원 = 원 if isinstance(원, dict) else {}
    쓴, 못 = set(), []

    def 비(z):
        v = z.get("시가총액")
        if not isinstance(v, (int, float)) or v <= 0:
            return None
        통 = 시총통화(z)
        if 통 == 대통:
            return v / 대캡
        if 통 in 원 and 대통 in 원:
            쓴.add(통)
            쓴.add(대통)
            return (v * 원[통]) / (대캡 * 원[대통])
        못.append("%s(%s)" % (z.get("티커") or z.get("회사명") or "-", 통 or "통화 모름"))
        return None
    비들 = [비(z) for z in 본]
    규비, 다비 = float(문["βU규모비"]), float(문["βU소형다수비"])
    작은 = sum(1 for x in 비들 if x is not None and x < 규비)
    소형다수 = 작은 / len(본) > 다비
    아는 = sorted(x for x in 비들 if x is not None)
    환산 = None
    if 쓴 or 못:
        환산 = {"대상통화": 대통 or "통화 모름", "통화들": sorted(x for x in 쓴 if x),
              "환율": {k: 원[k] for k in sorted(쓴) if k in 원},
              "출처": (환율 or {}).get("출처") if 쓴 else None, "기준일": (환율 or {}).get("기준일") if 쓴 else None,
              "파일": (환율 or {}).get("파일") if 쓴 else None, "못한곳": 못,
              "까닭": ("통화가 달라 평가기준일 환율이 있어야 견준다 · %s" % ("환율 파일 없음" if not 원 else "환율에 통화 없음")) if 못 else None}
    환글 = ""
    if 환산 and 환산["통화들"]:
        환글 += " · 원화 환산(%s · %s 기준)" % (환산["출처"] or "출처 모름", 환산["기준일"] or "기준일 모름")
    if 못:
        환글 += " · 환율 없어 견주지 않은 곳 %d" % len(못)
    글 = "동종 다수가 대상보다 훨씬 작음(본값 표본 %d곳 가운데 %d곳이 대상 시가총액의 %.2f배 미만%s%s)" % (
        len(본), 작은, 규비, (" · 시가총액 비 %.3f ~ %.3f배" % (아는[0], 아는[-1])) if 아는 else "", 환글)
    return {"곳": len(본), "작은곳": 작은, "비들": 비들, "문턱": 규비, "다수비": 다비, "소형다수": 소형다수, "글": 글, "환산": 환산, "대상통화": 대통}


def 동종벌어짐(본값, 견줄, 문=None):
    """동종 본값 평균과 견줄 값들({이름: 값})의 차가 `βU벌어짐폭` 을 넘는 것의 목록 [{"이름", "값", "차"}]. 본값이 없으면 []."""
    문 = dict(판단경보문턱(), **(문 or {}))
    폭 = 문.get("βU벌어짐폭")
    if not isinstance(본값, (int, float)) or 폭 is None:
        return []
    return [{"이름": k, "값": v, "차": v - 본값} for k, v in 견줄.items()
            if isinstance(v, (int, float)) and abs(v - 본값) > float(폭)]


def 벌어짐글(본값, 벌어짐, 문=None):
    문 = dict(판단경보문턱(), **(문 or {}))
    return "동종 βU 와 대상 · 업종 βU 가 크게 다름(동종 본값 평균 %.3f · %s · 폭 %.2f)" % (
        본값, " · ".join("%s %.3f(차 %+.2f)" % (x["이름"], x["값"], x["차"]) for x in 벌어짐), float(문["βU벌어짐폭"]))


def 순서기본값(옛기본값, 순서):
    """`대체순서` 가 경로를 골랐으면 3단계 기본값을 그 값으로 덮는다(옛 값은 `덮은기본값`). 경로가 없으면 값 없음 ★."""
    옛 = dict(옛기본값 or {})
    return {"값": 순서.get("값"), "출처": "βU 차례(%s 경로)" % (순서.get("경로") or "없음"), "경로": 순서.get("경로"),
            "표본수": 옛.get("표본수"), "★": bool(순서.get("★")) or 순서.get("값") is None, "띠밖": 순서.get("띠밖"),
            "문항": list(순서.get("문항") or []), "근거": 순서.get("근거글"),
            "현금보정": "후", "가정표식": 가정표식["후"],
            "덮은기본값": {k: 옛.get(k) for k in ("값", "출처")}}


def 잡음기본값(옛기본값, 잡음):
    """`잡음규칙` 이 적용이면 3단계 기본값 dict 를 그 제안으로 덮는다(옛 값은 `덮은기본값` 에). 아니면 옛 값 그대로."""
    if not 잡음 or not 잡음.get("적용"):
        return 옛기본값
    옛 = dict(옛기본값 or {})
    return {"값": 잡음["제안"], "출처": "잡음 βU 규칙(%s)" % 잡음["까닭"], "표본수": 옛.get("표본수"), "★": True,
            "★★": bool(옛.get("★★")), "민감도폭": 잡음["민감도폭"], "근거": 잡음.get("근거"),
            "현금보정": "후", "가정표식": 가정표식["후"],
            "덮은기본값": {k: 옛.get(k) for k in ("값", "출처")}}


def 문장(요, 산업=None):
    """화면 · 보고 한 줄."""
    b = 요.get("본값") or {}
    p = 요.get("포함") or {}
    k = 요.get("구간95")
    글 = "본값 n=%s (a) %s%s" % (b.get("표본수", 0), ("%.4f" % b["(a)평균합산"]) if b.get("표본수") else "-", "(%s)" % 물러섬글 if b.get("(a)방식") == 물러섬글 else "")
    if k:
        글 += " [95%% %.3f ~ %.3f]" % (k["하"], k["상"])
    if 요.get("제외"):
        글 += " · 포함 n=%s %s · 제외 %s" % (p.get("표본수", 0), ("%.4f" % p["(a)평균합산"]) if p.get("표본수") else "-",
                                       "; ".join("%s(%s)" % (t, ", ".join(r)) for t, r in 요["제외"]))
    삼 = 요.get("대안_3년창") or {}
    if 삼.get("표본수"):
        글 += " · 3년 창 대안 %.4f(n=%d)" % (삼["(a)평균합산"], 삼["표본수"])
    기 = 요.get("기본값") or {}
    if 기:
        글 += " · 3단계 기본값 %s(%s)" % (("%.4f" % 기["값"]) if 기.get("값") is not None else "없음", 기.get("출처"))
    판 = 요.get("판정") or {}
    if 판:
        글 += " · 판정 %s%s" % (판.get("출처"), " ★(%s)" % 판.get("사유") if 판.get("★") else "")
    if 요.get("캡티브"):
        글 += " · " + 요["캡티브"]["글"]
    if 산업 and 산업.get("문장"):
        글 += " · " + 산업["문장"]
    return 글


def 국면창점검(동인원천경로, 창시작, 기준일):
    """대상회사 A3 국면(`_raw/동인원천.json` 의 운전자본.국면)이 사이클이면 회귀 창(창시작 ~ 기준일, YYYYMMDD)이 저점 국면 해를 품는지 본다
    (「저변동 상승 국면 창」 실패). → dict(사이클(보류면 None), 판정보류, 저점해, 창안저점, 문장) · 파일이 없으면 None."""
    import io as _io
    import json as _json
    import os as _os
    import re as _re
    if not 동인원천경로 or not _os.path.exists(동인원천경로):
        return None
    try:
        d = _json.load(_io.open(동인원천경로, encoding="utf-8"))
    except (ValueError, OSError):
        return None
    국면 = ((d.get("운전자본") or {}).get("국면") or [])
    사이클 = any(isinstance(x, dict) and x.get("사이클") for x in 국면)
    # A3 가 해 수가 모자라 판정을 보류하면 `사이클: null` 이다. 「사이클 아님」 과 다르게 보류로 낸다
    보류 = (not 사이클) and any(isinstance(x, dict) and "사이클" in x and x.get("사이클") is None for x in 국면)
    저점해 = []
    for x in 국면:
        if isinstance(x, dict) and x.get("이름") == "저점":
            for 기 in x.get("기간") or []:
                m = _re.search(r"(\d{4})", str(기))
                if m:
                    저점해.append(int(m.group(1)))
    창안 = [y for y in 저점해 if 창시작[:4] <= str(y) <= 기준일[:4]]
    if 보류:
        글 = "대상회사 국면 = 판정 보류(A3 회계연도 해 수 모자람). 회귀 창 국면 점검 못 함, 앵커를 더 받아 A3 를 다시 돈다"
    elif not 사이클:
        글 = "대상회사 국면 = 사이클 아님 — 회귀 창 국면 점검 해당 없음"
    elif not 저점해:
        글 = "사이클 회사인데 저점 국면 해가 없다(국면 재료 확인)"
    elif 창안:
        글 = "사이클 회사 — 회귀 창(%s~%s)이 저점 국면 해 %s 를 품는다" % (창시작[:4], 기준일[:4], ", ".join(map(str, 창안)))
    else:
        글 = ("사이클 회사인데 회귀 창(%s~%s)에 저점 국면 해(%s)가 없다 — 저변동 상승 국면만 잰 βL 일 수 있다. "
              "한 사이클 창(최대 10년 — 사슬 --창년 10)으로 잰 값을 대안 사양으로 병기한다" % (창시작[:4], 기준일[:4], ", ".join(map(str, 저점해))))
    return {"사이클": None if 보류 else 사이클, "판정보류": 보류, "저점해": 저점해, "창안저점": 창안, "문장": 글}


def 대상자체주봉(폴더, 대상, 지수, 기준일, W, 창년=5, 이동개월=None, 세율=None):
    """1.1.4 — 미국 조립기 · 다시 셈의 대상 자체 회귀: peers 캐시의 주봉(`wk_<대상>.json` · `wk_<지수>.json` — 동종과 같은 창구)로
    창 끝 = 평가기준일 · 주수 = 52 × 창년 회귀, 무차입화는 엔진 3번 WACC 의 D/E · 현금비중 · 한계세율(W = R["WACC"]["예측기간"]).
    이동개월을 주면 창 끝을 그만큼 앞당긴 창으로 다시 셈해 `창이동` 칸(대상 자체 βU 의 차)을 단다. → (대상자체 dict, 까닭) — 못 내면 (None, 까닭)."""
    import datetime as _dt
    import io as _io
    import json as _json
    import os as _os

    def 읽(t):
        p = _os.path.join(폴더, "wk_%s.json" % t)
        if not _os.path.exists(p):
            return None
        try:
            return _json.load(_io.open(p, encoding="utf-8"))
        except (OSError, ValueError):
            return None
    y, x = 읽(대상), 읽(지수)
    if not y or not x:
        return None, "주봉 캐시 없음(wk_%s · wk_%s)" % (대상, 지수)
    끝 = ("%s" % 기준일).replace("-", "")[:8]
    r = 주봉회귀(y, x, 끝, 52 * int(창년))
    if not r:
        return None, "주봉 30주 미만"
    de, c = (W or {}).get("DE"), (W or {}).get("현금비중") or 0.0
    t = 세율 if 세율 is not None else (W or {}).get("한계세율")
    if de is None or t is None:
        return None, "엔진 WACC 의 D/E · 한계세율 없음"
    bu전 = 무차입(r["βL"], de, t)
    bu = bu전 / (1 - c) if c and c < 1 else bu전
    낸 = {"티커": "%s(대상)" % 대상, "βL": r["βL"], "R2": r["R2"], "표본주": r["표본주"], "DE_본": de, "현금비중_본": c, "세율": t,
         "βU_본전": bu전, "βU_본": bu, "본값규칙이면_제외사유": [], "창": r["창"],
         "DE_근거": "엔진 3번 WACC 예측기간 D/E(목표 자본구조를 적었으면 그 값 · 아니면 재무기준일 이자부부채 ÷ 시가총액)",
         "출처": "βU본값.대상자체주봉 — peers 캐시 주봉 %d주(%s ~ %s) 로그 수익률 OLS" % (r["표본주"], r["창"][0], r["창"][1])}
    if 이동개월:
        d = _dt.date(int(끝[:4]), int(끝[4:6]), int(끝[6:8]))
        m = d.month - int(이동개월)
        yy, mm = d.year + (m - 1) // 12, (m - 1) % 12 + 1
        끝2 = "%04d%02d%02d" % (yy, mm, min(d.day, 28))
        r2 = 주봉회귀(y, x, 끝2, 52 * int(창년))
        if r2:
            bu2전 = 무차입(r2["βL"], de, t)
            bu2 = bu2전 / (1 - c) if c and c < 1 else bu2전
            낸["창이동"] = {"끝": 끝2, "βL": r2["βL"], "βU_본": bu2, "표본주": r2["표본주"], "차": abs(bu - bu2),
                         "글": "창 끝을 %s 개월 앞당긴 창(%s · %d주) — 대상 자체 βU %.3f → %.3f" % (이동개월, 끝2, r2["표본주"], bu2, bu)}
    return 낸, None
