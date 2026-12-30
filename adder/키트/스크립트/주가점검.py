# -*- coding: utf-8 -*-
"""주가점검. 주가가 크게 움직였거나 평가값과 크게 다를 때, 사람이 묻기 전에 평가 쪽과 시장 쪽을 함께 살핀다. 값은 바꾸지 않는다.

    python -X utf8 스크립트/주가점검.py 급변 --종목 123456 --평가기준일 2026-12-21 [--폴더 .]    # 조사 전. 갈래 B1 을 던지기 앞
    python -X utf8 스크립트/주가점검.py 급변 --가정 가정.json
    python -X utf8 스크립트/주가점검.py 괴리 가정.json                                            # 값이 선 뒤, 레터 초안 앞

급변  받아 둔 시세 파일로 평가기준일 앞 3 · 6 · 12개월 등락률을 셈한다. 문턱을 넘은 기간이 있으면 `_raw/주가급변.json` 을 쓴다.
      그 파일이 있으면 B1 이 까닭(보도된 배경 · 시장조치 · 같은 업종 등락)을 조사해 `주가급변_조사` 칸에 적고, 조사관문이 그 칸을 본다.
      문턱 안이면 파일을 두지 않는다(지난 파일은 지운다)
괴리  기준 주당가치 ÷ 종가 − 1 의 크기가 문턱을 넘으면 점검표를 돌려 `_raw/괴리점검.json` 에 남긴다. 문턱 안이면 `발동` 거짓과 머리만 쓴다.
      오류는 레터 게이트 ⑭ 가 막고, 경보와 결과는 레터 절 「주가와 평가값이 차이 나는 까닭」 에 실린다
      최근 실적과 첫 예측 해의 증가율이 크게 다르면 까닭을 가정 `근거` 글에 「첫해 까닭: …」(매출) · 「첫해 이익 까닭: …」(영업이익)으로 적는다. 레터에 그대로 실리는 문장이다
문턱은 모두 `판단경보문턱.json` 「주가급변」 · 「괴리」 · 「첫해성장차」 · 「투자자답차」 · 「괴리대조허용차」 · 「괴리단위배수」 에 있다.
종료 코드 0 통과(걸린 것 없음) · 1 발견(급변 있음 · 점검 오류 있음) · 2 입력 오류. 회사 · 업종 이름은 이 도구에 없다.
"""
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
import 기준일 as _기  # noqa: E402
from 종료코드 import 발견, 입력오류, 통과  # noqa: E402

급변형식, 괴리형식 = "주가급변/1", "괴리점검/1"
급변파일, 괴리파일 = os.path.join("_raw", "주가급변.json"), os.path.join("_raw", "괴리점검.json")
기간들 = (3, 6, 12)
조사칸 = "주가급변_조사"
조사목록 = ("배경", "시장조치", "동반등락")
증권사말 = ("목표가", "목표주가", "목표 주가", "투자의견", "투자 의견")
까닭말 = {"매출": "첫해 까닭", "영업이익": "첫해 이익 까닭"}
# 회사 전체의 한 해 매출 목표로 읽는 말. 여기 없는 말(부문 · 지역 · 제품 · 원가 · 비중 · 분기 · 증가액)이 끼면 읽지 않는다
_목표금액 = r"((?:\d[\d,]*(?:\.\d+)?\s*조\s*)?(?:\d[\d,]*(?:\.\d+)?\s*(?:천억|백억|억|천만|백만|만)?\s*)?(?:원|달러))"
_목표매출 = r"(?:(?:연결\s*기준|연결|전사|전체|회사|총|연간|연)\s*)*매출액?(?:\s*목표)?(?:은|는|이|가|을|를)?\s*:?\s*(?:(?:약|연간|연|최소)\s*)?"
_목표뒷말 = r"(?:\s*(?:을|를|이상|수준|달성|돌파|목표|전망|예상|계획|것)(?:을|를|으로|로|이다|입니다|할|하겠다|한다|합니다|했다)?)*"
_목표끝 = r"\s*(?=$|[.,·;\[\n])"
_목표꼴 = re.compile(r"(?<!\d)(20\d{2})\s*년(?:까지|에는|에|엔)?\s*" + _목표매출 + _목표금액 + _목표뒷말 + _목표끝
                  + "|" + _목표매출 + _목표금액 + _목표뒷말 + r"\s*\(?\s*(20\d{2})\s*년(?:까지|에)?\s*\)?" + _목표뒷말 + _목표끝)
_목표앞말 = r"(?:회사|당사|우리\s*회사|오는|중장기|장기|비전|목표|은|는|이|가|[\s,·:])*"


def _읽기(p):
    try:
        with io.open(p, encoding="utf-8-sig") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def _쓰기(p, d):
    os.makedirs(os.path.dirname(os.path.abspath(p)), exist_ok=True)
    with io.open(p, "w", encoding="utf-8", newline="\n") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
        f.write("\n")


def _수(x):
    if isinstance(x, str):
        x = x.replace(",", "").strip()
    try:
        return None if x is None or isinstance(x, bool) else float(x)
    except (TypeError, ValueError):
        return None


def 문턱들():
    return {k: v["값"] for k, v in _읽기(os.path.join(여기, "판단경보문턱.json")).items() if isinstance(v, dict) and "값" in v}


# ══════════════════════════════════════════════════════════ 시세
def _줄읽기(p):
    """시세 파일 하나를 [(날짜, 종가)] 로. 주봉 `wk_` 는 날짜가 그 주의 월요일이고 값은 금요일 종가라 나흘 뒤로 읽는다(평가기준일 뒤 값이 섞이지 않게)."""
    if p.endswith(".csv"):
        import 레터궤적 as _궤                                # noqa: PLC0415  「#」 주석 · date,close
        try:
            원 = (_궤.읽기(p) or {}).get("줄") or []
        except Exception:                                    # noqa: BLE001
            원 = []
    else:
        원 = _읽기(p)
    민 = datetime.timedelta(days=4 if os.path.basename(p).startswith("wk_") else 0)
    낸 = []
    for x in 원 if isinstance(원, list) else []:
        if isinstance(x, (list, tuple)) and len(x) >= 2:
            t, v = ("%s" % x[0]).replace("-", "")[:8], _수(x[1])
            if len(t) == 8 and t.isdigit() and v and v > 0:
                낸.append((datetime.date(int(t[:4]), int(t[4:6]), int(t[6:8])) + 민, v))
    return sorted(낸)


def 시세파일들(회차, 종목):
    """그 종목의 시세 파일 차례: 레터 주가 파일은 대상 회사 것이라 부르는 쪽이 더한다. 일봉 먼저, 주봉 다음."""
    낸 = []
    for 틀 in ("sise_%s_day_*.json", "day_%s_*.json", "sise_%s_week_*.json", "wk_%s.json", "wk_%s_*.json"):
        for 폴더 in _기.종가폴더:
            낸 += sorted(glob.glob(os.path.join(회차, *(폴더 + (틀 % glob.escape(종목),)))))
    return 낸


def _달앞(T, 달):
    y, m = divmod(T.year * 12 + T.month - 1 - 달, 12)
    return datetime.date(y, m + 1, min(T.day, calendar.monthrange(y, m + 1)[1]))


def _그날(줄, 날):
    """날 이하 마지막 거래일. 그 날이 `기준일.종가허용일` 넘게 앞이면 None(비슷한 값으로 메우지 않는다)."""
    앞 = [x for x in 줄 if x[0] <= 날]
    return 앞[-1] if 앞 and (날 - 앞[-1][0]).days <= _기.종가허용일 else None


def 등락(회차, 파일들, T):
    """[{개월, 시작일, 시작종가, 끝일, 끝종가, 등락, 파일}]. 기간마다 두 끝이 모두 든 첫 파일을 쓴다(수정주가 기준이 다른 파일을 섞지 않는다)."""
    판들 = [(p, _줄읽기(p)) for p in 파일들]
    낸 = []
    for 달 in 기간들:
        for p, 줄 in 판들:
            a, b = _그날(줄, _달앞(T, 달)), _그날(줄, T)
            if a and b:
                낸.append({"개월": 달, "시작일": a[0].isoformat(), "시작날말": "%d년 %d월 %d일" % (a[0].year, a[0].month, a[0].day), "시작종가": a[1], "끝일": b[0].isoformat(), "끝종가": b[1], "등락": b[1] / a[1] - 1,
                          "파일": os.path.relpath(p, 회차).replace("\\", "/")})
                break
    return 낸


def 대상등락(회차, 종목, T):
    p = os.path.join(회차, "레터_주가.csv")
    return 등락(회차, ([p] if os.path.isfile(p) else []) + 시세파일들(회차, 종목), T)


def 급변(회차, 종목, T, 쓰기=True):
    """돌려줌: (기간 등락 목록, 걸린 달 수 목록). 걸린 것이 있으면 파일을 쓰고, 없으면 지난 파일을 지운다. 시세를 못 읽으면 지난 파일을 그대로 둔다."""
    줄 = 대상등락(회차, 종목, T)
    문 = {int(k): float(v) for k, v in 문턱들()["주가급변"].items()}
    걸 = [x["개월"] for x in 줄 if x["개월"] in 문 and abs(x["등락"]) > 문[x["개월"]]]
    p = os.path.join(회차, 급변파일)
    if 쓰기 and 걸:
        _쓰기(p, {"형식": 급변형식, "종목코드": 종목, "평가기준일": T.isoformat(), "기간": 줄, "걸린개월": 걸, "문턱": {"%d" % k: v for k, v in 문.items()},
                 "조사": "B1 이 매출스트림_웹조사.json 의 `%s` 에 %s 을 출처 · 날짜와 함께 적는다" % (조사칸, " · ".join(조사목록))})
    elif 쓰기 and 줄 and os.path.isfile(p):
        os.remove(p)
    return 줄, 걸


def 조사점검(조사폴더, j):
    """조사관문이 부른다. `_raw/주가급변.json` 이 있으면 B1 산출 j 의 조사 칸을 본다. 돌려줌: 고칠 것[]."""
    d = _읽기(os.path.join(조사폴더, os.path.basename(급변파일)))
    if not (isinstance(d, dict) and d.get("걸린개월")) or d.get("평가기준일") != ("%s" % j.get("평가기준일"))[:10]:
        return []
    조 = j.get(조사칸)
    if not isinstance(조, dict):
        return ["주가 급변(_raw/주가급변.json)이 있는데 `%s` 칸이 없습니다(%s). 찾지 못한 목록은 비우고 `찾은곳` 에 어디를 봤는지 적습니다" % (조사칸, " · ".join(조사목록))]
    걸 = []
    for k in 조사목록:
        줄들 = 조.get(k)
        if not isinstance(줄들, list):
            걸.append("`%s.%s` 이 목록이 아닙니다" % (조사칸, k))
            continue
        if not 줄들 and not ("%s" % (조.get("찾은곳") or "")).strip():
            걸.append("`%s.%s` 이 비었는데 `찾은곳` 이 없습니다" % (조사칸, k))
        for i, x in enumerate(줄들):
            if not (isinstance(x, dict) and ("%s" % (x.get("내용") or "")).strip() and ("%s" % (x.get("출처") or "")).strip()
                    and re.match(r"\d{4}-\d{2}-\d{2}", "%s" % (x.get("날짜") or ""))):
                걸.append("`%s.%s[%d]` 에 내용 · 출처 · 날짜(YYYY-MM-DD)가 다 있어야 합니다" % (조사칸, k, i))
            elif any(w in json.dumps(x, ensure_ascii=False) for w in 증권사말):
                걸.append("`%s.%s[%d]` 에 증권사 목표가 · 투자의견이 있습니다. 모으지 않습니다" % (조사칸, k, i))
    return 걸


# ══════════════════════════════════════════════════════════ 괴리
def _원천값(가정, 번):
    """13번 줄의 기준일 열 값(재무기준일 열. 99 는 평가기준일 종가)."""
    from 엔진.읽개 import _기준일값, 축내기                      # noqa: PLC0415
    return _수(_기준일값(가정, int(번), 축내기(가정)))


def 괴리값(가정, R):
    """(기준 주당가치 ÷ 종가 − 1, 기준 주당가치, 종가). 종가나 값이 없으면 (None, …)."""
    종 = _원천값(가정, 99)
    주 = _수((R.get("요약") or {}).get("주당가치"))
    return (주 / 종 - 1 if 종 and 종 > 0 and 주 is not None else None), 주, 종


def 켜지나(가정, R):
    차 = 괴리값(가정, R)[0]
    return 차 is not None and abs(차) > float(문턱들()["괴리"])


def _판정들(d, 번들):
    """모델 점검 기록의 판정. 하나라도 걸렸으면 「어긋남」, 본 것이 모두 지났으면 「맞음」, 본 것이 없으면 「자료 없음」."""
    본 = [v for x in (d or {}).get("모델점검") or [] if isinstance(x, dict) and x.get("id") in 번들 for v in (x.get("판정") or {}).values() if v is not None]
    return "자료 없음" if not 본 else ("어긋남" if any(본) else "맞음")


def _합(*판):
    for v in ("어긋남", "확인 필요"):
        if v in 판:
            return v
    return "맞음" if "맞음" in 판 else "자료 없음"


def 주식수점검(가정, 회차, 모):
    메 = 가정.get("메타") or {}
    발, 자 = _원천값(가정, 95), _원천값(가정, 96)
    낸 = {"발행": 발, "자기": 자, "희석": None, "공시발행": None, "공시자기": None}
    판 = "자료 없음"
    for p in sorted(glob.glob(os.path.join(회차, "_raw", "peers", "shares", "%s_*.json" % 메.get("고유번호")))) if 메.get("고유번호") else []:
        줄 = {x.get("se"): x for x in (_읽기(p) or {}).get("list") or [] if isinstance(x, dict) and x.get("stlm_dt") == ("%s" % (메.get("재무기준일") or 메.get("평가기준일")))[:10]}
        보, 합 = 줄.get("보통주") or 줄.get("합계"), 줄.get("합계") or 줄.get("보통주")
        if not 보 or _수(보.get("istc_totqy")) is None:
            continue
        낸.update(공시발행=_수(보["istc_totqy"]), 공시자기=_수(보.get("tesstk_co")) or 0.0)
        합발, 합자 = _수(합.get("istc_totqy")) or 낸["공시발행"], _수(합.get("tesstk_co")) or 0.0
        # 우선주를 보통주로 바꿔 더한 회사는 보통주와 합계 사이에 선다
        판 = "맞음" if 발 is not None and 낸["공시발행"] <= 발 <= 합발 and 낸["공시자기"] <= (자 or 0.0) <= max(합자, 낸["공시자기"]) else "어긋남"
    낸["판정"] = _합(판, _판정들(모, ("I-24", "I-119", "I-124")))
    return 낸


def 단위브리지점검(가정, 회차, 모):
    """(단위, 브리지). 가정의 재무기준일 열을 A2 원천(원 단위)과 견준다. 자본총계 · 매출이 자릿수로 어긋날 때만 단위 오류다.
    그 밖의 차이(부채로 옮긴 신종자본증권 · 순액으로 세운 매출)와 재무상태표 줄의 차이는 확인할 것이다."""
    a2 = _읽기(os.path.join(회차, "_raw", "원천_조립.json")) or {}
    메 = 가정.get("메타") or {}
    배, 허 = _수(메.get("환산배율")) or 1.0, float(문턱들()["괴리대조허용차"])
    F = ("%s" % (메.get("재무기준일") or 메.get("평가기준일")))[:10]
    원 = {}
    if ("%s" % (a2.get("기준일") or ""))[:10] == F:
        for k, v in (a2.get("원천") or {}).items():
            x = _수(v[-1]) if isinstance(v, list) and v else None
            if x is not None:
                원[k] = x

    def 다른(번):
        a, b = _원천값(가정, 번), 원.get(번)
        return None if a is None or b is None else abs(a * 배 - b) > max(허 * abs(b), 배 * 허)

    def 배수(번):
        """두 값의 큰 쪽 ÷ 작은 쪽. 부호가 다르거나 0 이면 단위 탓이 아니므로 1."""
        a, b = _원천값(가정, 번) * 배, 원[번]
        return max(a / b, b / a) if a * b > 0 else 1.0
    단들 = [(이름, 번, 다른(번)) for 이름, 번 in (("자본총계", "56"), ("매출", "62")) if 다른(번) is not None]
    다른것 = [이름 for 이름, _번, v in 단들 if v]
    자릿 = any(v and 배수(번) >= float(문턱들()["괴리단위배수"]) for _이름, 번, v in 단들)
    단 = {"판정": "자료 없음" if not 단들 else ("어긋남" if 자릿 else ("확인 필요" if 다른것 else "맞음")), "다른것": 다른것, "금액단위": 메.get("금액단위"), "자본총계": _원천값(가정, 56), "매출": _원천값(가정, 62)}
    본 = [(b, 다른("%d" % b)) for b in range(7, 58)]
    본 = [(b, v) for b, v in 본 if v is not None]
    틀 = [b for b, v in 본 if v]
    브 = {"본줄": len(본), "다른줄": ["%d" % b for b in 틀], "다른줄수": len(틀), "판정": _합("자료 없음" if not 본 else ("확인 필요" if 틀 else "맞음"), _판정들(모, ("I-01", "I-02", "I-03", "I-21", "I-28")))}
    return 단, 브


def _공시분기(회차, 가정):
    """국내 정기보고서 재무 API 응답에서 {분기 · 누계: {매출 · 영업이익: (이번, 전년)}} 과 출처."""
    메, 결산 = 가정.get("메타") or {}, int((가정.get("기간") or {}).get("결산월") or 12)
    F = _기.재무기준일(가정)
    분기 = ((F.month - 결산 - 1) % 12) // 3 + 1
    해 = F.year + (1 if F.month > 결산 else 0)
    보 = {1: "11013", 2: "11012", 3: "11014", 4: "11011"}[분기]
    d = None
    for 해글 in (해, F.year):
        for 꼴 in ("연결", "별도"):
            d = d or _읽기(os.path.join(회차, "_raw", "dart_재무_%s_%d_%s.json" % (꼴, 해글, 보)))
    낸 = {"분기": {}, "누계": {}}
    for x in (d or {}).get("list") or []:
        이 = re.sub(r"\s", "", "%s" % x.get("account_nm"))
        if x.get("sj_div") not in ("IS", "CIS"):
            continue
        k = ("매출" if x.get("account_id") == "ifrs-full_Revenue" or 이 in ("매출액", "영업수익", "매출", "수익(매출액)") else
             "영업이익" if x.get("account_id") == "dart_OperatingIncomeLoss" or 이 in ("영업이익", "영업이익(손실)") else None)
        if not k or k in 낸["누계"]:
            continue
        이번, 전 = _수(x.get("thstrm_amount")), _수(x.get("frmtrm_q_amount"))
        if 분기 == 4:
            낸["누계"][k] = (이번, _수(x.get("frmtrm_amount")))
            continue
        if 전 is None:
            전 = _수(x.get("frmtrm_amount")) if 분기 == 1 else None
        낸["분기"][k] = (이번, 전)
        낸["누계"][k] = (_수(x.get("thstrm_add_amount")) or (이번 if 분기 == 1 else None), _수(x.get("frmtrm_add_amount")) or (전 if 분기 == 1 else None))
    return 낸, "정기보고서 재무 API(%s)" % F.isoformat()


def _미국분기(회차, 가정):
    import 자체검사 as _검                                    # noqa: PLC0415
    f = (_읽기(os.path.join(회차, "_raw", "companyfacts.json")) or {}).get("facts")
    낸 = {"분기": {}, "누계": {}}
    if not f:
        return 낸, ""
    메 = 가정.get("메타") or {}
    T, F = _기.평가기준일(가정).isoformat(), _기.재무기준일(가정)
    # 52/53주 회계연도는 분기 끝이 월말에서 며칠 벗어난다. 날의 달이 아니라 보름 앞뒤를 고른 달로 센다
    n = (((F - datetime.timedelta(days=15)).month - int((가정.get("기간") or {}).get("결산월") or 12)) % 12) // 3 + 1
    태그 = {"매출": ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax", "SalesRevenueNet", "Revenue"], "영업이익": ["OperatingIncomeLoss", "ProfitLossFromOperatingActivities"]}
    for k, 들 in 태그.items():
        q = _검._분기매출_미국(f, 들, (F + datetime.timedelta(days=_기.분기말허용일)).isoformat(), T)
        날 = [datetime.date.fromisoformat(x[1]) for x in q]
        짝 = [next((q[j][2] for j, e in enumerate(날) if abs((날[i] - e).days - 365) <= 20), None) for i in range(len(q))]
        if q:
            낸["분기"][k] = (q[-1][2], 짝[-1])
        if len(q) >= n and all(v is not None for v in 짝[-n:]):
            낸["누계"][k] = (sum(x[2] for x in q[-n:]), sum(짝[-n:]))
    return 낸, "SEC companyfacts(%s)" % (메.get("재무기준일") or "")


def 까닭찾기(가정, k):
    """가정 `근거` 글에 적은 「첫해 까닭: …」 의 문장. 규칙이 뒤에 글을 덧붙이므로 첫 문장까지만 읽는다."""
    말 = 까닭말[k]
    for v in (가정.get("근거") or {}).values():
        글 = " ".join("%s" % t for t in v if t) if isinstance(v, list) else "%s" % (v or "")
        m = re.search(re.escape(말) + r"\s*:\s*(.+?(?:다|요)\.(?=\s|$)|.+)", 글, re.S)
        if m and len(m.group(1).strip()) >= 20:
            return m.group(1).strip()
    return None


def 첫해점검(가정, 회차, R):
    """최근 분기 · 누계의 전년 대비 증가율과 모형 첫 연간 예측 해의 증가율. {매출, 영업이익: {모형, 분기, 누계, 차, 걸림, 까닭, 판정}} · 해 · 출처."""
    import 기저율보정 as _보                                    # noqa: PLC0415
    축 = _보.연간축(R)
    실, 출 = _미국분기(회차, 가정) if _읽기(os.path.join(회차, "_raw", "companyfacts.json")) else _공시분기(회차, 가정)
    if not 실["누계"].get("매출"):                                # 재무 API 응답이 없으면 A2 전년 동기와 누계 실적 열
        import 잔여기간 as _잔                                  # noqa: PLC0415
        재 = _잔.전년동기재료(가정, os.path.join(회차, "가정.json"))
        실["누계"] = {k: (_원천값(가정, 번), 재.get(칸)) for k, 번, 칸 in (("매출", 62, "합계"), ("영업이익", 66, "영업이익")) if 재.get(칸)}
        출 = "%s" % 재.get("출처") if 실["누계"] else ""
    문 = float(문턱들()["첫해성장차"])
    낸 = {"해": 축["해"][1] if 축 else None, "출처": 출}
    for k, 시, 번 in (("매출", "4.Sales", "54"), ("영업이익", "2.DCF", "15")):
        합 = {}
        for c, a in R["기간"]["속성"].items():
            if a.get("구분") != "영구기간" and a.get("회계연도") is not None:
                합[int(a["회계연도"])] = 합.get(int(a["회계연도"]), 0.0) + (_수(((R.get(시) or {}).get(번) or {}).get(c)) or 0.0)
        앞, 첫 = (합.get(축["해"][0]), 합.get(축["해"][1])) if 축 else (None, None)
        x = {"모형": 첫 / 앞 - 1 if 앞 and 앞 > 0 and 첫 is not None else None}
        for 길 in ("분기", "누계"):
            a, b = 실[길].get(k) or (None, None)
            x[길] = a / b - 1 if a is not None and b and b > 0 else None
        차들 = [x[길] - x["모형"] for 길 in ("분기", "누계") if x[길] is not None and x["모형"] is not None]
        x["차"] = max(차들, key=abs) if 차들 else None
        x["걸림"] = x["차"] is not None and abs(x["차"]) > 문
        x["까닭"] = 까닭찾기(가정, k) if x["걸림"] else None
        x["판정"] = "자료 없음" if x["차"] is None else ("맞음" if not x["걸림"] else ("차이 있음" if x["까닭"] else "어긋남"))
        낸[k] = x
    return 낸


def 투자자답점검(가정, 회차, R):
    """투자자가 답한 연 매출 성장과 기준 시나리오의 연평균 매출 성장."""
    import 기저율보정 as _보                                    # noqa: PLC0415
    축 = _보.연간축(R)
    낸 = {"답": None, "모형": _보.성장(R, 0, "끝"), "밑해": 축["해"][0] if 축 else None, "끝해": 축["해"][-1] if 축 else None, "차": None, "판정": "자료 없음"}
    답 = {}
    if ((가정.get("판단모형") or {}).get("사람답") or {}).get("매출성장"):
        표 = _보.규칙표읽기()
        답 = _보.사람답(가정, 회차, 표, _보.기준부류(가정, 회차, 표))
    if 답.get("사람값") is not None and not 답.get("멈춤") and 낸["모형"] is not None:
        낸.update(답=답["사람값"], 차=답["사람값"] - 낸["모형"])
        낸["판정"] = "차이 있음" if abs(낸["차"]) > float(문턱들()["투자자답차"]) else "맞음"
    return 낸


def 목표들(가정, 전망, R):
    """회사가 밝힌 「20XX년 매출 얼마」 와 거기 닿으려면 필요한 연평균 증가율(마지막 회계연도 실적에서). 회사 전체 매출인지 못 가르면 싣지 않는다."""
    import 기저율보정 as _보                                    # noqa: PLC0415
    import 본선넘김 as _넘                                    # noqa: PLC0415
    메, 해 = 가정.get("메타") or {}, _보.해매출(R)
    속 = R["기간"]["속성"].values()
    실 = [int(a["회계연도"]) for a in 속 if a.get("종류") == "FY실적"]
    if not 실 or not 해.get(max(실)) or 해[max(실)] <= 0:
        return []
    밑, 통, 배, 낸 = max(실), ("%s" % (메.get("표시통화") or "KRW")).upper(), _수(메.get("환산배율")) or 1.0, []
    이름 = re.escape(re.sub(r"\(주\)|㈜|주식회사", "", "%s" % (메.get("회사명") or "")).strip())
    앞말 = re.compile(_목표앞말 + "(?:%s)?" % 이름 + _목표앞말)
    for r in 전망:
        끝 = 0                                                # 앞서 읽은 목표가 끝난 자리
        for m in _목표꼴.finditer(r["글"]):
            if not 앞말.fullmatch(r["글"][끝:m.start()]):         # 앞에 다른 말이 있으면 부문 · 지역 · 제품의 목표일 수 있다
                continue
            끝 = m.end()
            y, 돈 = int(m.group(1) or m.group(4)), _넘.금액읽기(m.group(2) or m.group(3))
            if 돈 and 돈[0] == 통 and y > 밑:
                낸.append({"번호": r["번호"], "해": y, "매출": 돈[1] / 배, "밑해": 밑, "필요성장": (돈[1] / 배 / 해[밑]) ** (1.0 / (y - 밑)) - 1, "공표일": r.get("공표일")})
    return 낸


def 동종등락(회차, T):
    """받아 둔 시세로 셈한 핵심 비교 회사의 3개월 등락(보도가 아니라 셈)."""
    핵 = (_읽기(os.path.join(회차, "_raw", "peers", "핵심표본.json")) or {}).get("핵심") or []
    낸 = []
    for x in 핵:
        코드 = "%s" % (x.get("종목코드") or x.get("티커") or x.get("ticker") or "") if isinstance(x, dict) else ""
        줄 = next((z for z in 등락(회차, 시세파일들(회차, 코드), T) if z["개월"] == 기간들[0]), None) if 코드 else None
        if 줄:
            낸.append(dict(줄, 회사="%s" % (x.get("회사명") or x.get("회사") or 코드)))
    return 낸


def _고친것(앞, 지금):
    """지난 점검에서 오류였다가 지금 사라진 것. 까닭만 적어 풀린 첫해 차이와 견줄 자료가 없어져 사라진 것은 고친 것으로 세지 않는다.
    옛 고친것은 그 뒤 주당가치가 바뀌었으면 버린다(낡은 전후 값이 레터 문장에 남았다)."""
    고 = [dict(x) for x in (앞 or {}).get("고친것") or [] if x.get("후주당") == 지금["기준주당"]]
    남 = {x["키"] for x in 지금["오류"]}
    for x in (앞 or {}).get("오류") or []:
        if x["키"] in 남:
            continue
        칸 = 지금["첫해"].get(x["키"].split(":")[1]) if x["키"].startswith("첫해:") else 지금.get(x["키"])
        if (칸 or {}).get("판정") == "자료 없음":
            continue
        if x["키"].startswith("첫해:"):
            k = x["키"].split(":")[1]
            a, b = _수(((앞.get("첫해") or {}).get(k) or {}).get("모형")), _수(지금["첫해"][k]["모형"])
            if a is None or b is None or abs(a - b) < 1e-9:
                continue
        고.append({"키": x["키"], "전주당": 앞.get("기준주당"), "후주당": 지금["기준주당"]})
    return 고


def 괴리(가정, 가정경로, R=None):
    """괴리 점검 한 벌. 문턱 안이면 머리만."""
    import dcf엔진                                            # noqa: PLC0415
    import 본선넘김 as _넘                                    # noqa: PLC0415
    import 신호파일                                          # noqa: PLC0415
    import 평단역산 as _평                                    # noqa: PLC0415
    회차 = os.path.dirname(os.path.abspath(가정경로))
    R = R or dcf엔진.계산(가정, "기준")
    차, 주, 종 = 괴리값(가정, R)
    T = _기.평가기준일(가정)
    메 = 가정.get("메타") or {}
    낸 = {"형식": 괴리형식, "종목코드": 메.get("종목코드"), "평가기준일": T.isoformat(), 신호파일.값해시키: 신호파일.값해시(가정경로), "문턱": float(문턱들()["괴리"]),
         "기준주당": 주, "종가": 종, "차이": 차, "발동": 켜지나(가정, R), "오류": [], "경보": []}
    if not 낸["발동"]:
        return 낸
    모 = _읽기(os.path.join(회차, "_raw", "모델점검.json"))
    if 모 and ((모.get("가정") or {}).get("값해시") or 낸[신호파일.값해시키]) != 낸[신호파일.값해시키]:
        모 = None                                            # 옛 가정으로 돈 기록은 읽지 않는다
    낸["주식수"] = 주식수점검(가정, 회차, 모)
    낸["주식수"]["희석"] = _수((R.get("요약") or {}).get("희석주식수")) or 0.0
    낸["단위"], 낸["브리지"] = 단위브리지점검(가정, 회차, 모)
    낸["첫해"] = 첫해점검(가정, 회차, R)
    낸["투자자답"] = 투자자답점검(가정, 회차, R)
    raw = os.path.join(회차, "_raw")
    전망 = _넘.전망모으기(raw) if os.path.isdir(raw) else []
    빈 = _넘.처분없는(전망, _넘.조정줄들(가정))
    넣은 = {b for x in _넘.조정줄들(가정) if x.get("처분") == "반영" and _넘._넣은칸들(x) for b in x.get("전망") or []}
    막, 넣 = sum(1 for r in 전망 if r["막음"]), sum(1 for r in 전망 if r["막음"] and r["번호"] in 넣은)
    낸["전망"] = {"수": len(전망), "막음": 막, "넣음": 넣, "안넣음": 막 - 넣 - len(빈), "미처분": len(빈), "판정": "자료 없음" if not 전망 else ("어긋남" if 빈 else "모두 정함")}
    풀 = _평.풀기(가정, 종, "L1", R0=R)
    낸["역산"] = {"필요성장": 풀.get("값"), "모형성장": 풀.get("기준"), "목표": 목표들(가정, 전망, R)}
    오 = 낸["오류"]
    for k, 말 in (("주식수", "주식 수가 공시나 모델 점검과 다르다"), ("단위", "금액 단위가 A2 원천과 자릿수로 다르다"), ("브리지", "기업가치에서 주주가치로 가는 다리가 모델 점검에 걸렸다"),
                 ("전망", "처분이 없는 회사 전망 %d건" % len(빈))):
        if 낸[k]["판정"] == "어긋남":
            오.append({"키": k, "글": 말})
        elif 낸[k]["판정"] == "확인 필요":
            낸["경보"].append({"키": k, "글": "%s 금액이 A2 원천과 다르다. 단위 탓은 아니다. 일부러 옮긴 값인지 확인한다" % " · ".join(낸[k]["다른것"]) if k == "단위"
                             else "재무상태표 줄 %s 이 A2 원천과 다르다" % " · ".join(낸[k]["다른줄"])})
    for k in ("매출", "영업이익"):
        x = 낸["첫해"][k]
        if x["판정"] == "어긋남":
            오.append({"키": "첫해:" + k, "글": "%s 최근 증가율과 모형 첫 예측 해(%s년) 증가율의 차이가 %+.1f%%p 인데 까닭이 없다. 값을 다시 보거나 가정 근거에 「%s: …」 를 적는다"
                      % (k, 낸["첫해"]["해"], 100 * x["차"], 까닭말[k])})
        elif x["판정"] == "차이 있음":
            낸["경보"].append({"키": "첫해:" + k, "글": "%s 최근 증가율과 첫 예측 해 증가율의 차이 %+.1f%%p(까닭 있음)" % (k, 100 * x["차"])})
    if 낸["투자자답"]["판정"] == "차이 있음":
        낸["경보"].append({"키": "투자자답", "글": "투자자가 답한 연 매출 성장과 기준 시나리오의 차이 %+.1f%%p" % (100 * 낸["투자자답"]["차"])})
    급 = _읽기(os.path.join(회차, 급변파일)) or {}
    웹 = _읽기(os.path.join(raw, "매출스트림_웹조사.json")) or {}
    조 = 웹.get(조사칸) if isinstance(웹.get(조사칸), dict) else None
    낸["시장"] = {"기간": 대상등락(회차, "%s" % (메.get("종목코드") or ""), T), "급변": bool(급.get("걸린개월")) and 급.get("평가기준일") == T.isoformat(),
                "동종": 동종등락(회차, T),
                "조사": {k: [x for x in 조.get(k) or [] if isinstance(x, dict) and ("%s" % (x.get("날짜") or ""))[:10] <= T.isoformat()
                            and not any(w in json.dumps(x, ensure_ascii=False) for w in 증권사말)] for k in 조사목록} if 조 else None}
    if 낸["시장"]["급변"] and not 조:
        낸["경보"].append({"키": "조사", "글": "주가가 급변했는데 B1 조사(%s)가 없다. B1 을 재개하면 레터에 배경이 실린다" % 조사칸})
    앞 = _읽기(os.path.join(회차, 괴리파일))
    낸["고친것"] = _고친것(앞 if isinstance(앞, dict) and 앞.get("종목코드") == 낸["종목코드"] and 앞.get("평가기준일") == 낸["평가기준일"] else None, 낸)
    return 낸


def main(argv=None):
    ap = argparse.ArgumentParser(allow_abbrev=False, description="주가 급변 감지 · 주가와 평가값의 괴리 점검(값을 바꾸지 않는다)")
    sub = ap.add_subparsers(dest="명령", required=True)
    a1 = sub.add_parser("급변", allow_abbrev=False)
    a1.add_argument("--가정", default=None)
    a1.add_argument("--종목", default=None)
    import os as _os, sys as _sys                       # 기준일 공통 파서(YYYY-MM-DD · YYYYMMDD → 한 꼴 · 잘못된 날은 종료 2)
    _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))   # -I 로 돌려도 키트 스크립트 폴더에서 찾는다
    import 기준일인자 as _날짜인자
    a1.add_argument("--평가기준일", default=None, type=_날짜인자.인자형("iso"))
    a1.add_argument("--폴더", default=".")
    a2 = sub.add_parser("괴리", allow_abbrev=False)
    a2.add_argument("가정")
    a = ap.parse_args(argv)
    g = _읽기(a.가정) if a.가정 else None
    if a.가정 and not isinstance(g, dict):
        print("입력 오류: 가정 파일을 읽지 못했다(%s)" % a.가정)
        return 입력오류
    if a.명령 == "급변":
        종목 = a.종목 or ((g or {}).get("메타") or {}).get("종목코드")
        try:
            T = datetime.date.fromisoformat(a.평가기준일) if a.평가기준일 else _기.평가기준일(g or {})
        except (ValueError, _기.기준일오류) as e:
            print("입력 오류: 평가기준일을 읽지 못했다(%s)" % e)
            return 입력오류
        if not 종목:
            print("입력 오류: 종목코드가 없다(--종목 또는 가정 메타.종목코드)")
            return 입력오류
        줄, 걸 = 급변(os.path.dirname(os.path.abspath(a.가정)) if a.가정 else os.path.abspath(a.폴더), "%s" % 종목, T)
        if not 줄:
            print("시세 자료 없음. 평가기준일 앞 석 달이 든 시세 파일이 없다. naver_price.py 로 받은 뒤 다시 돈다(비슷한 값으로 메우지 않는다)")
            return 발견
        print("주가 등락: " + " · ".join("%d개월 %+.1f%%(%s ~ %s)" % (x["개월"], 100 * x["등락"], x["시작일"], x["끝일"]) for x in 줄))
        print("급변 있음(%s개월). B1 이 `%s` 를 조사한다. 파일 %s" % (" · ".join("%d" % k for k in 걸), 조사칸, 급변파일.replace(os.sep, "/")) if 걸 else "급변 없음. 조사를 켜지 않는다")
        return 발견 if 걸 else 통과
    try:
        d = 괴리(g, a.가정)
    except Exception as e:                                   # noqa: BLE001
        print("입력 오류: 괴리 점검을 돌지 못했다(%s: %s)" % (type(e).__name__, e))
        return 입력오류
    _쓰기(os.path.join(os.path.dirname(os.path.abspath(a.가정)), 괴리파일), d)
    if d["차이"] is None:
        print("종가가 없어 견주지 않았다")
        return 통과
    print("기준 주당가치 %s · 종가 %s · 차이 %+.1f%%(문턱 %.0f%%)" % (format(d["기준주당"], ",.0f"), format(d["종가"], ",.0f"), 100 * d["차이"], 100 * d["문턱"]))
    for 머, 줄들 in (("오류", d["오류"]), ("경보", d["경보"])):
        for x in 줄들:
            print("  %s: %s" % (머, x["글"]))
    print("괴리 점검: %s" % ("오류 %d · 경보 %d(오류는 레터 게이트가 막는다)" % (len(d["오류"]), len(d["경보"])) if d["발동"] else "문턱 안이라 돌리지 않았다"))
    return 발견 if d["오류"] else 통과


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:                                        # noqa: BLE001
        pass
    sys.exit(main())
