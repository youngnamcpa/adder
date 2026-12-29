# -*- coding: utf-8 -*-
"""레터 본편이 읽는 재료를 받아 둔 원천에서 모아 `_raw/본편재료.json` 하나로 낸다. 네트워크를 쓰지 않는다. 가정을 바꾸지 않는다.

    python -X utf8 스크립트/본편재료.py <가정.json>        # 종료코드 0. 재료가 없는 칸은 비우고 까닭을 「없음」 에 적는다

  재무    지난 세 회계연도와 재무기준일 누계의 영업이익 · 순이익 · 영업활동 현금흐름 · 배당 지급액 · 자기자본이익률, 영업이익에서 순이익까지의 항목별 증감
          (국내 `dart_앵커시계열.json` · `dart_재무_<연결|별도>_<해>_<보고서>.json`, 미국 `companyfacts.json`)
  이익률  회계연도마다의 영업이익률(`갭해석.과거해` · 회계연도만. 분기 · 반기 누계는 넣지 않는다)
  주가    분기 끝 종가와 평가기준일 종가(`주가점검` 이 읽는 시세 파일)
  발표    평가기준일 뒤에 나올 정기보고서 · 잠정 실적과 예상 시점(지난해 같은 공시의 날짜. 이력이 없으면 법정 제출 기한)
  한계    ADDER 가 정하지 못한 항목이 가리키는 가정 가운데 주당가치를 가장 크게 바꾸는 것(거친 바퀴의 근거 범위 양 끝 값)

금액은 가정 파일의 금액 단위(메타.환산배율)로 옮긴다. 레터는 장부 키 「파일:본편재료:…」 로 읽고 게이트가 파일 해시를 맞댄다."""
from __future__ import annotations

import argparse
import calendar
import datetime
import glob
import io
import json
import os
import re
import sys

여기 = os.path.dirname(os.path.abspath(__file__))
if 여기 not in sys.path:
    sys.path.insert(0, 여기)

형식 = "본편재료/1"
파일이름 = "본편재료.json"
재무줄 = ("영업이익", "순이익", "영업현금", "배당", "자기자본이익률")
주가분기수 = 12                                              # 분기 끝 종가를 세 해까지(표 열 상한 13 안)
한계수 = 3


def _n(x):
    try:
        v = float(("%s" % x).replace(",", ""))
    except (TypeError, ValueError):
        return None
    return v if v == v else None


def _읽기(p):
    try:
        with io.open(p, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def _달말(y, m):
    return datetime.date(y, m, calendar.monthrange(y, m)[1])


def _달맞춤(d):
    """52/53주 회계연도의 기간 끝을 가까운 달말로(9월 3일은 8월 말). 달말이면 그대로."""
    return d if d.day > 15 else d.replace(day=1) - datetime.timedelta(days=1)


def _달더(d, 달):
    y, m = divmod(d.year * 12 + d.month - 1 + 달, 12)
    return _달말(y, m + 1)


# ══════════════════════════════════════════════════════════ 재무

# 갈래마다 (재무제표 구분, 계정 ID 들, 이름 꼴). 표준 계정 ID 가 먼저, 없으면 이름
_국내계정 = {
    "영업이익": (("IS", "CIS"), ("dart_OperatingIncomeLoss",), r"^영업이익(\(손실\))?$"),
    "순이익": (("IS", "CIS"), ("ifrs-full_ProfitLoss",), r"^(당기|분기|반기|연결)*순이익(\(손실\))?$"),
    "영업현금": (("CF",), ("ifrs-full_CashFlowsFromUsedInOperatingActivities",), r"^영업활동.*현금흐름$"),
    "배당": (("CF",), ("ifrs-full_DividendsPaidClassifiedAsFinancingActivities",), r"배당.*지급"),
    "자본": (("BS",), ("ifrs-full_Equity",), r"^자본\s*총계$"),
    "금융수익": (("IS", "CIS"), ("ifrs-full_FinanceIncome",), r"^금융수익$"),
    "금융비용": (("IS", "CIS"), ("ifrs-full_FinanceCosts",), r"^금융(비용|원가)$"),
    "기타수익": (("IS", "CIS"), ("dart_OtherGains",), r"^기타(영업외)?수익$"),
    "기타비용": (("IS", "CIS"), ("dart_OtherLosses",), r"^기타(영업외)?비용$"),
    "지분법이익": (("IS", "CIS"), ("ifrs-full_ShareOfProfitLossOfAssociatesAndJointVenturesAccountedForUsingEquityMethod",
                              "dart_GainsOfAssociatesAndJointVenturesAccountedForUsingEquityMethod"), r"^지분법(이익|손익)$"),
    "지분법손실": (("IS", "CIS"), ("dart_LossesOfAssociatesAndJointVenturesAccountedForUsingEquityMethod",), r"^지분법손실$"),
    "법인세비용": (("IS", "CIS"), ("ifrs-full_IncomeTaxExpenseContinuingOperations",), r"^법인세(비용|수익).*$"),
}
_다리부호 = {"영업이익": 1, "금융수익": 1, "금융비용": -1, "기타수익": 1, "기타비용": -1, "지분법이익": 1, "지분법손실": -1, "법인세비용": -1}


def _국내찾기(줄들, 갈래, 칸들):
    구분, 아이디, 꼴 = _국내계정[갈래]
    본 = [x for x in 줄들 or [] if x.get("sj_div") in 구분]
    후 = [x for x in 본 if ("%s" % x.get("account_id")).replace("ifrs_", "ifrs-full_", 1) in 아이디]
    후 = 후 or [x for x in 본 if re.search(꼴, re.sub(r"\s+", "", x.get("account_nm") or ""))]
    for x in 후:
        for k in 칸들:
            v = _n(x.get(k)) if x.get(k) not in (None, "") else None
            if v is not None:
                return abs(v) if 갈래 == "배당" else v
    return None


def _국내재무(raw, F, 결산월):
    d = _읽기(os.path.join(raw, "dart_앵커시계열.json")) or {}
    해들 = {int(h["사업연도"]): h.get("list") or [] for h in d.get("해") or [] if _n(h.get("사업연도")) is not None}
    연 = {}
    for y in sorted(해들):
        연[y] = {k: _국내찾기(해들[y], k, ("thstrm_amount",)) for k in _국내계정}
        if y - 1 not in 해들:                                 # 가장 이른 해의 전기 칸
            연[y - 1] = {k: _국내찾기(해들[y], k, ("frmtrm_amount",)) for k in _국내계정}
    누계 = None
    if F.month != 결산월:
        # 회계연도 첫 달부터 F 까지의 달수. 보고서 코드 11013(1분기) · 11012(반기) · 11014(3분기)
        달 = (F.month - 결산월) % 12
        코드 = {3: "11013", 6: "11012", 9: "11014"}.get(달)
        for 꼴 in ("연결", "별도"):
            ps = sorted(glob.glob(os.path.join(raw, "dart_재무_%s_*_%s.json" % (꼴, 코드)))) if 코드 else []
            줄 = ((_읽기(ps[-1]) or {}).get("list") or []) if ps else []
            if not 줄:
                continue
            당, 전 = {}, {}
            for k, (구분, _i, _p) in _국내계정.items():
                if 구분 == ("CF",):                          # 분기 현금흐름표는 누계만 있다
                    당[k], 전[k] = _국내찾기(줄, k, ("thstrm_amount",)), _국내찾기(줄, k, ("frmtrm_q_amount", "frmtrm_amount"))
                elif 구분 == ("BS",):
                    당[k], 전[k] = _국내찾기(줄, k, ("thstrm_amount",)), None
                else:
                    당[k], 전[k] = _국내찾기(줄, k, ("thstrm_add_amount",) + (("thstrm_amount",) if 달 == 3 else ())), _국내찾기(
                        줄, k, ("frmtrm_add_amount",) + (("frmtrm_q_amount", "frmtrm_amount") if 달 == 3 else ()))
            누계 = {"개월": 달, "당기": 당, "전년동기": 전}
            break
    return 연, 누계, "사업보고서 · 분기보고서 재무제표"


_미국태그 = {"영업이익": ("OperatingIncomeLoss",), "순이익": ("ProfitLoss", "NetIncomeLoss"), "영업현금": ("NetCashProvidedByUsedInOperatingActivities",),
         "배당": ("PaymentsOfDividends", "PaymentsOfDividendsCommonStock"),
         "자본": ("StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest", "StockholdersEquity"), "법인세비용": ("IncomeTaxExpenseBenefit",)}


def _미국재무(raw, F, 결산월):
    g = ((_읽기(os.path.join(raw, "companyfacts.json")) or {}).get("facts") or {}).get("us-gaap") or {}

    def 사실(갈래):
        """후보 태그 가운데 재무기준일까지 가장 늦게까지 쓰인 태그의 사실. 회사가 도중에 태그를 바꾸면 옛 태그에는 옛 해만 남는다."""
        후 = [[x for x in ((g.get(t) or {}).get("units") or {}).get("USD") or [] if x.get("end") and _n(x.get("val")) is not None
              and 날(x["end"]) <= F + datetime.timedelta(days=10)] for t in _미국태그[갈래]]
        return max(후, key=lambda v: max((x["end"] for x in v), default=""))

    def 날(s):
        return datetime.date.fromisoformat(s)
    연, 당, 전 = {}, {}, {}
    달 = (_달맞춤(F).month - 결산월) % 12
    작년 = F - datetime.timedelta(days=365)
    for k in _미국태그:
        for x in sorted(사실(k), key=lambda z: z.get("filed") or ""):
            끝 = 날(x["end"])
            if 끝 > F + datetime.timedelta(days=10):
                continue
            값 = abs(_n(x["val"])) if k == "배당" else _n(x["val"])
            길 = (끝 - 날(x["start"])).days if x.get("start") else None
            맞 = _달맞춤(끝)                                  # 1월 초에 끝나는 12월 결산 해는 앞 해의 회계연도다
            해 = 맞.year + (1 if 맞.month > 결산월 and (맞.month - 결산월) % 12 > 1 else 0)
            if (길 is None and (맞.month - 결산월) % 12 in (0, 1, 11) and x.get("fp") == "FY") or (길 is not None and 340 <= 길 <= 380 and x.get("form", "").startswith("10-K")):
                연.setdefault(해, {})[k] = 값
            if 달 and (길 is None or abs(길 - 달 * 30.4) <= 12):
                if abs((끝 - F).days) <= 7:
                    당[k] = 값
                elif abs((끝 - 작년).days) <= 10 and 길 is not None:
                    전[k] = 값
    return 연, ({"개월": 달, "당기": 당, "전년동기": 전} if 달 and 당 else None), "SEC XBRL 연차 · 분기 보고"


def _반대(a, b, 기준=0.0):
    return a is not None and b is not None and a * b < 0 and min(abs(a), abs(b)) > 기준


def 재무짓기(raw, 관할, F, 결산월, 배율):
    """재무 칸(금액은 모델 단위) 또는 {"없음": 까닭}."""
    연, 누계, 출처 = _미국재무(raw, F, 결산월) if 관할 == "US" else _국내재무(raw, F, 결산월)
    F = _달맞춤(F)
    끝해 = F.year if F.month <= 결산월 else F.year + 1
    온 = sorted(y for y in 연 if 연[y].get("순이익") is not None and (y < 끝해 or F.month == 결산월 and y <= 끝해))[-3:]
    if not 온:
        return {"없음": "받아 둔 공시 재무제표에서 순이익 줄을 찾지 못했습니다"}

    def 이익률(순, 앞, 끝):
        return 순 / ((앞 + 끝) / 2) if None not in (순, 앞, 끝) and 앞 + 끝 > 0 else None

    def 돈(v):
        return v / 배율 if v is not None else None
    줄 = {k: [돈(연[y].get(k)) for y in 온] for k in 재무줄[:4]}
    줄["자기자본이익률"] = [이익률(연[y].get("순이익"), (연.get(y - 1) or {}).get("자본"), 연[y].get("자본")) for y in 온]
    낸 = {"해": 온, "줄": 줄, "출처": 출처}
    짝 = None
    if 누계:
        당, 전 = 누계["당기"], 누계["전년동기"]
        낸["누계"] = {"해": 끝해, "개월": 누계["개월"], "당기": {k: 돈(당.get(k)) for k in 재무줄[:4]}, "전년동기": {k: 돈(전.get(k)) for k in 재무줄[:4]}}
        낸["누계"]["당기"]["자기자본이익률"] = 이익률(당.get("순이익"), (연.get(끝해 - 1) or {}).get("자본"), 당.get("자본"))
        짝 = ("누계", 전, 당)
    if not 짝 or None in (짝[1].get("순이익"), 짝[2].get("순이익")):
        짝 = ("연간", 연.get(온[-1] - 1) or {}, 연[온[-1]])
    곳, 앞, 뒤 = 짝
    차 = {k: (뒤.get(k) - 앞.get(k)) if None not in (뒤.get(k), 앞.get(k)) else None for k in ("영업이익", "순이익")}
    if _반대(차["영업이익"], 차["순이익"]):
        다리 = []
        for k, 부 in _다리부호.items():
            if None not in (뒤.get(k), 앞.get(k)):
                다리.append({"이름": k, "앞": 돈(앞[k]), "뒤": 돈(뒤[k]), "몫": 부 * 돈(뒤[k] - 앞[k])})
        합 = sum(x["몫"] for x in 다리)
        순차 = 돈(차["순이익"])
        민 = max((x for x in 다리 if x["이름"] != "영업이익" and x["몫"] * 순차 > 0), key=lambda x: abs(x["몫"]), default=None)
        낸["방향어긋남"] = {"곳": 곳, "앞": {k: 돈(앞[k]) for k in 차}, "뒤": {k: 돈(뒤[k]) for k in 차}, "다리": 다리,
                       "닫힘": abs(합 - 순차) <= 0.02 * max(abs(순차), 1e-9), "큰항목": 민}
    return 낸


# ══════════════════════════════════════════════════════════ 주가 · 발표

def 주가짓기(회차, 종목, T):
    """분기 끝(그날이나 그 앞 거래일) 종가 `주가분기수` 개와 평가기준일 종가 [{"날", "이름", "값"}]. 한 파일 안의 값만 쓴다(수정주가 기준을 섞지 않는다)."""
    import 주가점검 as _점                                    # noqa: PLC0415
    가장 = []
    파일들 = ([os.path.join(회차, "레터_주가.csv")] if os.path.exists(os.path.join(회차, "레터_주가.csv")) else []) + _점.시세파일들(회차, 종목 or "")
    for p in 파일들:
        줄 = _점._줄읽기(p)
        끝 = _점._그날(줄, T)
        if not 끝:
            continue
        낸 = [{"날": 끝[0].isoformat(), "이름": "%d년 %d월 %d일" % (끝[0].year, 끝[0].month, 끝[0].day), "값": 끝[1]}]
        q = _달말(T.year, (T.month - 1) // 3 * 3 + 3)
        if q >= T:
            q = _달더(q, -3)
        while len(낸) <= 주가분기수:
            x = _점._그날(줄, q)
            if not x:
                break
            낸.append({"날": x[0].isoformat(), "이름": "%d년 %d월 말" % (q.year, q.month), "값": x[1]})
            q = _달더(q, -3)
        if len(낸) > len(가장):
            가장 = 낸
    return 가장[::-1]


def _보고서이력(raw, 관할):
    """[(기간 끝 (해, 달), 접수일)] 과 [잠정 실적 접수일]."""
    정, 잠 = {}, []
    if 관할 == "US":
        g = ((_읽기(os.path.join(raw, "companyfacts.json")) or {}).get("facts") or {}).get("us-gaap") or {}
        for t in ("NetIncomeLoss", "ProfitLoss"):
            for x in ((g.get(t) or {}).get("units") or {}).get("USD") or []:
                if x.get("form") in ("10-K", "10-Q") and x.get("end") and x.get("filed"):
                    e = datetime.date.fromisoformat(x["end"])
                    e = _달맞춤(e)
                    f = datetime.date.fromisoformat(x["filed"])
                    if (f - e).days < 150:                    # 다음 해 보고서의 비교 칸은 뺀다
                        정[(e.year, e.month)] = min(f, 정.get((e.year, e.month), f))
        return 정, 잠

    def 날(s):
        s = "%s" % s
        return datetime.date(int(s[:4]), int(s[4:6]), int(s[6:8]))
    for x in (_읽기(os.path.join(raw, "dart_제출이력.json")) or {}).get("list") or []:
        m = re.match(r"^(?:사업|반기|분기)보고서 \((\d{4})\.(\d{2})\)", ("%s" % x.get("report_nm")).strip())      # 정정본([기재정정])은 뺀다
        if m and x.get("rcept_dt"):
            k = (int(m.group(1)), int(m.group(2)))
            정[k] = min(날(x["rcept_dt"]), 정.get(k, 날(x["rcept_dt"])))
    for 회 in (_읽기(os.path.join(raw, "dart_수시공시목록.json")) or {}).get("회사") or []:
        if 회.get("주체") not in (None, "본사"):
            continue
        잠 += [날(x["rcept_dt"]) for x in 회.get("목록") or [] if x.get("rcept_dt") and re.search(r"\(잠정\)\s*실적|매출액또는손익구조", "%s" % x.get("report_nm"))
              and not ("%s" % x.get("report_nm")).startswith("[")]
    return 정, sorted(잠)


def 발표짓기(raw, 관할, F, T, 결산월, 끝해=None):
    """평가기준일 뒤 정기 발표 [{"종류", "이름", "해", "끝", "날", "시점", "근거"}]. 다음 두 분기의 잠정 실적 · 정기보고서와, 끝해(첫 온전한 예측 연도)의 연차 보고서."""
    정, 잠 = _보고서이력(raw, 관할)
    F = _달맞춤(F)
    낸 = []

    def 넣기(종, 이름, 끝, 날, 근거):
        해 = 끝.year if 끝.month <= 결산월 else 끝.year + 1
        if 날 is None or 날 > T:
            낸.append({"종류": 종, "이름": 이름, "해": 해, "끝": 끝.isoformat(), "날": 날.isoformat() if 날 else None,
                      "시점": "%d년 %d월" % (날.year, 날.month) if 날 else "확인 불가", "근거": 근거})
    끝들 = [_달더(F, 3 * k) for k in (1, 2)]
    연끝 = _달말(끝해, 결산월) if 끝해 else None
    if 연끝 and 연끝 > 끝들[-1]:
        끝들.append(연끝)
    for p in 끝들:
        달 = (p.month - 결산월) % 12
        머 = "%d년" % (p.year if 달 == 0 or p.month <= 결산월 else p.year + 1)
        종 = {0: "사업보고서", 6: "반기보고서"}.get(달, "분기보고서") if 관할 != "US" else ("연차보고서(10-K)" if 달 == 0 else "분기보고서(10-Q)")
        이름 = "%s %s" % (머, 종) if 달 == 0 or 달 == 6 and 관할 != "US" else "%s %d%s" % (머, 달 // 3, 종)
        앞 = next((k for k in range(1, 4) if (p.year - k, p.month) in 정), None)
        접 = 정.get((p.year - 앞, p.month)) if 앞 else None
        if 접:
            앞끝 = _달말(p.year - 앞, p.month)
            첫 = next((x for x in 잠 if 앞끝 < x < 접), None)
            if 첫:
                넣기("잠정", "%s %s 잠정 실적" % (머, "연간" if 달 == 0 else "%d분기" % (달 // 3)), p, _해더(첫, 앞), "%d년에는 %d월 %d일에 나왔습니다" % (첫.year, 첫.month, 첫.day))
            넣기("정기", 이름, p, _해더(접, 앞), "%d년에는 %d월 %d일에 나왔습니다" % (접.year, 접.month, 접.day))
        elif 관할 == "KR":
            넣기("정기", 이름, p, p + datetime.timedelta(days=90 if 달 == 0 else 45), "법정 제출 기한입니다")
        else:
            넣기("정기", 이름, p, None, "지난 제출 이력을 찾지 못했습니다")
    return 낸


def _해더(d, n):
    return datetime.date(d.year + n, d.month, min(d.day, calendar.monthrange(d.year + n, d.month)[1]))


# ══════════════════════════════════════════════════════════ 한계

def 한계짓기(가정, 가정경로, 기준주당, 수=한계수):
    """정하지 못한 항목(`넘긴몫.정하지못함목록`)이 가리키는 가정을 거친 바퀴 한 표의 근거 범위 양 끝 주당가치로 줄 세워 위 `수` 개.
    거친 바퀴가 지금 가정의 기준 주당가치와 다른 값에서 돌았으면 쓰지 않는다."""
    d = _읽기(os.path.join(os.path.dirname(os.path.abspath(가정경로)), "_raw", "거친바퀴.json")) or {}
    v0 = _n(d.get("기준주당"))
    if v0 is None or abs(v0 / 기준주당 - 1) > 1e-6:
        return []
    import 넘긴몫 as _넘                                      # noqa: PLC0415
    import 레터1부 as _P                                      # noqa: PLC0415
    번들 = set()
    for x in _넘.정하지못함목록(가정, 가정경로):
        글 = "%s" % x.get("글")
        번들 |= set(re.findall(r"A-(\d+)", 글)) | set(re.findall(r"근거\.(\d+)", 글))
        번들 |= {"%d" % _P._원가비율[int(k)] for k in re.findall(r"원가줄(\d)", 글) if int(k) in _P._원가비율}
    낸 = []
    for r in d.get("표") or []:
        a, b, 범 = _n(r.get("하주당")), _n(r.get("상주당")), r.get("범위") or []
        대 = ["%s" % x for x in r.get("대상") or []]
        if len(대) == 1 and 대[0] in 번들 and not r.get("축아님") and None not in (a, b) and len(범) == 2 and _n(r.get("지금")) is not None:
            낸.append({"번호": 대[0], "지금": _n(r["지금"]), "아래": _n(범[0]), "위": _n(범[1]), "아래주당": a, "위주당": b,
                      "폭": max(abs(a / v0 - 1), abs(b / v0 - 1))})
    낸.sort(key=lambda x: -x["폭"])
    return [x for x in 낸 if x["폭"] > 0][:수]


# ══════════════════════════════════════════════════════════ 한데

def 짓기(가정, 가정경로):
    import dcf엔진                                            # noqa: PLC0415
    import 갭해석 as _갭                                      # noqa: PLC0415
    import 기준일 as _기                                      # noqa: PLC0415
    import 신호파일                                           # noqa: PLC0415
    회차 = os.path.dirname(os.path.abspath(가정경로))
    raw = os.path.join(회차, "_raw")
    메 = 가정.get("메타") or {}
    T, F = _기.평가기준일(가정), _기.재무기준일(가정)
    결 = _갭._결산월(가정)
    관 = _갭.관할(가정)
    R = dcf엔진.계산(가정, "기준")
    낸 = {"형식": 형식, "만든날": datetime.date.today().isoformat(), 신호파일.값해시키: 신호파일.값해시(가정경로),
         "평가기준일": T.isoformat(), "재무기준일": F.isoformat(), "없음": {}}

    def 칸(이름, f, 까닭):
        try:
            v = f()
        except Exception as e:                               # noqa: BLE001 재료가 깨진 회차에서 레터를 멈추지 않는다(까닭을 남긴다)
            v, 까닭 = None, "%s(%s: %s)" % (까닭, type(e).__name__, ("%s" % e)[:80])
        if not v or (isinstance(v, dict) and v.get("없음")):
            낸["없음"][이름] = v["없음"] if isinstance(v, dict) and v else 까닭
            v = None
        낸[이름] = v

    def 이익률():
        p = _갭.과거해(가정, R, 회차)
        해 = {y: x for y, x in p["해"].items() if x[0] and x[0] > 0 and x[1] is not None}
        ys = sorted(해)[-10:]
        return {"해": ys, "값": [해[y][1] / 해[y][0] for y in ys], "출처": p["출처"]} if len(ys) >= 3 else None
    예 = [c for c in (R["기간"]["묶음"].get("예측") or []) if (_n((R["기간"]["속성"].get(c) or {}).get("개월")) or 12) == 12]
    끝해 = (R["기간"]["속성"].get(예[0]) or {}).get("회계연도") if 예 else None
    칸("재무", lambda: 재무짓기(raw, 관, F, 결, float(메.get("환산배율") or 1)), "받아 둔 공시 재무제표가 없습니다")
    칸("이익률", 이익률, "회계연도 실적이 세 해에 못 미칩니다")
    칸("주가", lambda: 주가짓기(회차, 메.get("종목코드"), T), "받아 둔 시세가 없습니다")
    칸("발표", lambda: 발표짓기(raw, 관, F, T, 결, 끝해), "제출 이력이 없습니다")
    칸("한계", lambda: 한계짓기(가정, 가정경로, R["요약"]["주당가치"]), "값 영향을 잰 항목이 없습니다")
    return 낸


def main(argv=None):
    ap = argparse.ArgumentParser(description="레터 본편 재료 모으기", allow_abbrev=False)
    ap.add_argument("가정")
    a = ap.parse_args(argv)
    with io.open(a.가정, encoding="utf-8") as f:
        가정 = json.load(f)
    d = 짓기(가정, a.가정)
    p = os.path.join(os.path.dirname(os.path.abspath(a.가정)), "_raw", 파일이름)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with io.open(p, "w", encoding="utf-8", newline="\n") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    print("본편재료: %s. 낸 곳 %s" % (" · ".join("%s %s" % (k, "있음" if d.get(k) else "없음") for k in ("재무", "이익률", "주가", "발표", "한계")), p))
    for k, v in d["없음"].items():
        print("  %s 없음: %s" % (k, v))
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
