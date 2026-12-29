# -*- coding: utf-8 -*-
"""레터 「회사」 절의 표 재료를 정기보고서의 표에서 코드로 뽑는다. 네트워크를 쓰지 않는다. 가정을 바꾸지 않는다.

    python -X utf8 스크립트/회사재료.py <회차 폴더> [--가정 가정.json | --평가기준일 날짜]     # `_raw/회사재료.json`. 종료코드 0

  연혁      상장일, 설립일, 상호 변경
  주주      최대주주와 특수관계인, 5% 넘는 주주, 자기주식의 지분율
  자회사    타법인출자 현황(상세)의 지분율 · 장부가액 · 최근 사업연도 순손익
  고객집중  매출의 10%를 넘는 고객의 금액과 몫(연결 주석)
  판매경로  파는 길마다의 매출(기간 셋까지)
  연구개발  연구개발비와 매출에서 차지하는 몫(기간 셋까지)
  직원      직원 수와 평균 근속연수
  배당      주당 배당금 · 배당금 총액 · 배당성향(기간 셋까지)

가장 새 보고서부터 본다. 분기보고서가 생략한 표는 그 앞 보고서에서 찾는다. 칸마다 접수번호와 기간 끝을 단다.
못 찾은 칸은 비우고 까닭을 「없음」 에 적는다. 미국 회사는 이 표들이 연차보고서에 정해진 꼴로 없어 모두 「없음」 이다.
금액은 가정 파일의 금액 단위(메타.환산배율. 가정이 없으면 억원)로 옮긴다. 레터는 장부 키 「파일:회사재료:…」 로 읽는다."""
from __future__ import annotations

import argparse
import glob
import io
import json
import os
import re
import sys

여기 = os.path.dirname(os.path.abspath(__file__))
if 여기 not in sys.path:
    sys.path.insert(0, 여기)
import 공시절  # noqa: E402
import 공시표 as G  # noqa: E402

형식 = "회사재료/1"
파일이름 = "회사재료.json"
칸들 = ("연혁", "주주", "자회사", "고객집중", "판매경로", "연구개발", "직원", "배당")
_날꼴 = re.compile(r"(\d{4})\s*[.년\-/]\s*(\d{1,2})\s*[.월\-/]\s*(\d{1,2})")


def 설정():
    with io.open(os.path.join(여기, "회사절설정.json"), encoding="utf-8") as f:
        return json.load(f)


def _맑게(s):
    """칸 글에서 주석 표지(「(*1)」)와 겹친 빈칸을 걷는다."""
    return re.sub(r"\s+", " ", re.sub(r"\(\*+\d*\)|\(주\d+\)", "", s or "")).strip()


def _열쇠(s):
    return re.sub(r"\s|\(주\)|㈜|주식회사", "", _맑게(s))


def 보고서들(회차, T=None):
    """받아 둔 정기보고서 원문 [(기간 끝, 접수번호, 경로)]. 새것이 앞. 유사기업 · 경쟁사 폴더와 감사보고서 첨부는 보지 않는다. T 뒤에 접수된 것은 뺀다."""
    낸 = []
    for p in glob.glob(os.path.join(회차, "_raw", "*", "*.xml")):
        접 = os.path.basename(p)[:-4]
        if not re.fullmatch(r"\d{14}", 접) or not 공시절.정규폴더.match(os.path.basename(os.path.dirname(p))):
            continue
        if T and 접[:8] > T.replace("-", ""):
            continue
        문 = G.읽기(p)
        if 문 and 문.get("기간"):
            낸.append((문["기간"]["끝"], 접, p))
    return sorted(낸, reverse=True)


def _달수(기간):
    """보고서 기간의 달수. 사업보고서는 12, 3분기 보고서는 9."""
    시, 끝 = 기간["시작"], 기간["끝"]
    return (int(끝[:4]) - int(시[:4])) * 12 + int(끝[5:7]) - int(시[5:7]) + 1


_해꼴 = re.compile(r"(20\d{2})\s*년|['’‘](\d{2})\s*[.년]")
_달꼴 = re.compile(r"1\s*월?\s*[~∼～-]\s*(\d{1,2})\s*월")                                       # 1~9월
_날폭 = re.compile(r"\d\s*[.]\s*0?1\s*[.]\s*0?1\s*[.]?\s*[~∼～-]\s*(?:['’‘]?\d{2,4}\s*[.]\s*)??(\d{1,2})\s*[.]\s*\d{1,2}(?!\s*[.]\s*\d)")   # '26.1.1~9.30


def 기간이름(기간, 열이름="", 차례=0):
    """「제32기 3분기」 같은 열을 달력 말로. 열 이름에 연도와 달이 적혀 있으면 그것이 먼저다. 없으면 첫 열이 이 보고서의 기간이고
    뒤 열은 그 앞 회계연도들이다. 한 해가 안 되는 기간은 달수를 적는다."""
    h, 끝, 보고달 = 열이름 or "", 기간["끝"], _달수(기간)
    m = _해꼴.search(h)
    해 = (int(m.group(1)) if m.group(1) else 2000 + int(m.group(2))) if m else None
    폭 = _달꼴.search(h) or _날폭.search(h)
    분 = re.search(r"([1-3])\s*분기|반기", h)
    if 폭:
        개 = int(폭.group(1))
    elif 분:
        개 = int(분.group(1)) * 3 if 분.group(1) else 6
    else:
        개 = 보고달 if 차례 == 0 and 해 in (None, int(끝[:4])) else 12
    if 해 is None:
        앞해말 = int(기간["시작"][:4]) - (1 if 기간["시작"][5:7] == "01" else 0)      # 이 보고서 앞 회계연도가 끝난 해
        해 = int(끝[:4]) if 차례 == 0 else 앞해말 - (차례 - 1)
    if 개 >= 12:
        return "%d년" % 해
    return "%d년 %d월까지 %d개월" % (해, 개 if 폭 else int(끝[5:7]), 개)


def _기간열(표, 기간, 시작=0):
    """열 이름에 「제○기」 가 든 열 [(열 번호, 기간 이름)]. 왼쪽부터 셋까지. 한 기가 부문마다 여러 열이면 합계 열을 쓰고, 합계가 없으면 읽지 않는다."""
    기들 = {}
    for j, h in enumerate(표["열이름"]):
        m = re.search(r"제\s*(\d+)\s*기", h) if j >= 시작 else None
        if m:
            기들.setdefault(m.group(1), []).append(j)
    js = []
    for 묶 in 기들.values():
        합 = [j for j in 묶 if re.search(r"합계|총계", G.표준(표["열이름"][j]))]
        if len(묶) > 1 and not 합 and any("부문" in 표["열이름"][j] for j in 묶):
            return []
        js.append((합 or 묶)[0])
    return [(j, 기간이름(기간, 표["열이름"][j], k)) for k, j in enumerate(js[:3])]


def _줄(표):
    return 표["격자"][표["머리줄수"]:]


def _열(표, 꼴, 시작=0):
    return G.열찾기(표, 꼴, 시작)


# ══════════════════════════════════════════════════════════ 칸마다

def 연혁뽑기(문, 끝, 배율, 설):
    d = {}
    for t in 문["표"]:
        길 = " ".join(t["제목경로"])
        if "회사의 개요" not in 길:
            continue
        글 = " ".join(t["앞글"] + t.get("뒷글", []))
        머 = " ".join(t["열이름"])
        if "상장" in 머 and "일자" in 머 and "상장" not in d:
            m = _날꼴.search(" ".join(" ".join(r) for r in _줄(t)))
            if m:
                d["상장"] = {"날": "%s-%02d-%02d" % (m.group(1), int(m.group(2)), int(m.group(3))), "시장": _맑게(re.sub(r"\s*상장$", "", _줄(t)[0][0]))}
        if "상호" in 머 and "변경" in 머 and "상호변경" not in d:
            낸 = []
            for r in t["격자"]:                               # 첫 자료 줄이 머리로 읽히는 서식이라 줄을 모두 훑고 날짜로 가린다
                m = _날꼴.search(r[0])
                if m and len(r) >= 3 and r[1] and r[2]:
                    낸.append({"날": "%s-%02d-%02d" % (m.group(1), int(m.group(2)), int(m.group(3))), "앞": _맑게(r[1]), "뒤": _맑게(r[2])})
            if 낸:
                d["상호변경"] = 낸
        if "설립" not in d:
            m = re.search(_날꼴.pattern + r"\s*일?(?:에|자로|\s)?[^.]{0,20}설립", 글)
            if m and "종속" not in 글[max(0, m.start() - 40):m.start()]:
                d["설립"] = "%s-%02d-%02d" % (m.group(1), int(m.group(2)), int(m.group(3)))
    return d or None


_본인꼴 = re.compile(r"^(?:최대주주)?\(?(?:본인|本人)\)?(?:\(.*\))?$|^최대주주$")


def 주주뽑기(문, 끝, 배율, 설):
    최소 = 설["표"]["주주최소지분"]
    낸, 열쇠 = [], {}

    def 넣기(이름, 관계, 몫):
        k = _열쇠(이름)
        if k in 열쇠:
            return
        열쇠[k] = 1
        낸.append({"이름": _맑게(이름), "관계": 관계, "지분율": 몫 / 100})
    합, 최대주주 = None, None
    for t in 문["표"]:
        if not re.search(r"주주에\s*관한", " ".join(t["제목경로"])):
            continue
        머 = [G.표준(h) for h in t["열이름"]]
        관, 말 = _열(t, r"^관계$"), next((j for j in reversed(range(len(머))) if "지분율" in 머[j] and "기말" in 머[j]), None)
        if 관 is not None and 말 is not None and 최대주주 is None:
            후 = [r for r in _줄(t) if G.수(r[말]) is not None and _본인꼴.search(G.표준(r[관]))]
            후.sort(key=lambda r: (not re.search("본인|本人", r[관]), -G.수(r[말])))      # 「본인」 이 「최대주주」 보다 앞선다(둘이 다른 줄에 서는 공시가 있다)
            최대주주 = _열쇠(후[0][0]) if 후 else None
            for r in _줄(t):
                v = G.수(r[말])
                if G.표준(r[0]) in ("계", "합계"):
                    if v:
                        합 = max(합 or 0, v)
                    continue
                if v is None or "없는" in r[관 + 1]:
                    continue
                최대 = _열쇠(r[0]) == 최대주주
                if 최대 or v >= 최소:
                    넣기(r[0], "최대주주" if 최대 else "특수관계인", v)
            if 최대주주 is None:                              # 누가 최대주주인지 못 가르면 이 표로는 짓지 않는다
                낸, 합 = [], None
                열쇠.clear()
    for t in 문["표"]:
        if not re.search(r"주주에\s*관한", " ".join(t["제목경로"])):
            continue
        구, 이, 몫 = _열(t, r"^구분$"), _열(t, r"^주주명$"), _열(t, r"지분율")
        if None in (구, 이, 몫):                              # 「구분」 이 없는 주주명 표는 최대주주 회사의 주주 표다
            continue
        for r in _줄(t):
            v = G.수(r[몫])
            if v and v >= 최소 and re.search(r"5%이상", G.표준(r[구])) and G.표준(r[이]) not in ("합계", "계", "소계"):
                넣기(r[이], "회사가 가진 자기주식" if "자기주식" in r[이] else "5% 넘는 주주", v)
    if not any("자기주식" in x["관계"] for x in 낸):
        for t in 문["표"]:
            발 = next((G.수(r[2]) for r in _줄(t) if re.search(r"발행주식의\s*총수\s*\(", r[0]) and len(r) > 2), None)
            자 = next((G.수(r[2]) for r in _줄(t) if re.search(r"자기주식수", r[0]) and len(r) > 2), None)
            if 발 and 자 and 100 * 자 / 발 >= 최소:
                넣기("자기주식", "회사가 가진 자기주식", 100 * 자 / 발)
                break
    if 최대주주 is None:
        return None
    낸.sort(key=lambda x: (x["관계"] != "최대주주", -x["지분율"]))
    return {"줄": 낸, "최대주주쪽합": 합 / 100 if 합 else None}


def 자회사뽑기(문, 끝, 배율, 설):
    for t in 문["표"]:
        머 = [G.표준(h) for h in t["열이름"]]
        if not any("출자목적" in h for h in 머):
            continue
        이, 말, 장, 총, 손 = _열(t, r"법인명"), _열(t, r"기말잔액지분율"), _열(t, r"기말잔액장부가액"), _열(t, r"총자산"), _열(t, r"당기순손익")
        if None in (이, 말, 장, 손):
            continue
        u = G.단위배수(t["단위"])
        if not u:
            return None
        낸 = []
        for r in _줄(t):
            v = G.수(r[말])
            if not v or v < 설["표"]["자회사최소지분"] or G.표준(r[이]) in ("합계", "계"):
                continue
            돈 = lambda j: (G.수(r[j]) * u / 배율 if j is not None and G.수(r[j]) is not None else None)      # noqa: E731, B023
            낸.append({"이름": _맑게(r[이]), "지분율": v / 100, "장부가액": 돈(장), "총자산": 돈(총), "순손익": 돈(손)})
        낸.sort(key=lambda x: -(abs(x["장부가액"] or 0) or abs(x["총자산"] or 0) * 1e-6))
        return {"줄": 낸[:설["표"]["자회사수"]], "모두": len(낸)} if 낸 else None
    return None


def _매출(회차, 끝):
    """그 보고서 기간의 (매출, 연결인가). 연결이 없으면 별도. 원 단위. 받아 둔 재무제표 JSON 에서 읽는다."""
    코드 = {"03": "11013", "06": "11012", "09": "11014"}
    raw = os.path.join(회차, "_raw")
    후 = []
    for 꼴 in ("연결", "별도"):
        후 += glob.glob(os.path.join(raw, "dart_재무_%s_%s_*.json" % (꼴, 끝[:4])))
    for p in 후:
        c = p[:-5].rsplit("_", 1)[1]
        if c != 코드.get(끝[5:7], "11011"):
            continue
        try:
            with io.open(p, encoding="utf-8") as f:
                줄 = json.load(f).get("list") or []
        except (OSError, ValueError):
            continue
        for x in 줄:
            if x.get("sj_div") in ("IS", "CIS") and (("%s" % x.get("account_id")) in ("ifrs-full_Revenue", "ifrs_Revenue") or re.search(r"^(매출액|영업수익|매출)$", re.sub(r"\s", "", x.get("account_nm") or ""))):
                for k in ("thstrm_add_amount", "thstrm_amount"):
                    v = G.수(x.get(k)) if x.get(k) else None
                    if v:
                        return v, "_연결_" in os.path.basename(p)
    return None, None


_고객말 = re.compile(r"고객|거래처|매출처")
_열퍼 = re.compile(r"10\s*%")
_계정말 = re.compile(r"(?:수익|매출|매출액|금액|자산|부채|자본|영업권|대가|비용|이익|손익|손실|원가|부문|부문등|지역|제품|용역)$")
_범주말 = re.compile(r"^(?:주요|외부|주요외부)?(?:고객|거래처|매출처)(?:유형|명)?$|^구분$|^3개월$|^누적$|^[당전]+(?:분기|반기|기)(?:말)?$|^매출액?$|^수익$")
_매출말 = re.compile(r"수익|매출")
_몫말 = re.compile(r"비율|비중|차지하는")
_앞때 = re.compile(r"전+(?:분기|반기|기|년)")
_이때 = re.compile(r"당(?:분기|반기|기)")


def _주석구역(t):
    """원문의 [(연결인가, 시작, 끝)]. 연결 주석이 앞이다."""
    제 = [(m.start(), G.표준(re.sub(r"<[^>]+>", "", m.group(1)))) for m in re.finditer(r"<TITLE\b[^>]*>(.*?)</TITLE>", t, re.S)]
    큰 = [(곳, 이) for 곳, 이 in 제 if re.match(r"[IVXⅠ-Ⅻ]+\.|\d+\.(?:연결)?재무제표(?:주석)?$|\d+\.(?:배당에관한|증권의발행|기타재무에관한)", 이)] + [(len(t), "")]
    낸 = [("연결" in 이, 곳, 큰[i + 1][0]) for i, (곳, 이) in enumerate(큰[:-1]) if re.search(r"재무제표주석$", 이)]
    return sorted(낸, key=lambda x: not x[0])


def _주석표들(t):
    """「매출의 10%를 넘는 고객」 을 말한 자리의 표 [{"격", "단", "때"}]과 그 말이 있었는지. t 는 주석 한 구역의 원문이다.
    새 서식의 주석은 제목(「주요 고객에 대한 공시」), 때와 단위(「당분기 (단위 : 천원)」), 값이 저마다 다른 표에 있고 바깥 표 안에 들어 있어
    `공시표.읽기` 에 서지 않는다. 그래서 가장 안쪽 표를 차례로 읽으며 제목과 때와 단위를 이어 받는다."""
    벗 = lambda s: G.글정리(re.sub(r"<[^>]+>", " ", s))                                         # noqa: E731
    자 = lambda s, k: int((re.search(k + r'\s*=\s*"(\d+)"', s, re.I) or [0, 1])[1])              # noqa: E731
    큰말 = lambda s: bool(_고객말.search(s) and (_열퍼.search(s) or re.search(r"주요\s*고객에\s*대한\s*(?:공시|정보)", s)))      # noqa: E731
    낸, 말했나, 앞 = [], False, 0
    켬, 때, 단 = False, "", None
    for n in re.finditer(r"<TABLE\b(?:(?!<TABLE\b).)*?</TABLE>", t, re.S):
        사이, 앞 = 벗(re.sub(r"<TITLE\b.*?</TITLE>", " ", t[앞:n.start()], flags=re.S))[-400:], n.end()
        줄 = [[(벗(c[2]), 자(c[1], "ROWSPAN"), 자(c[1], "COLSPAN"), c[0].upper() == "TH") for c in re.findall(r"<(T[HDEU])\b([^>]*)>(.*?)</\1>", r, re.S)]
             for r in re.findall(r"<TR\b.*?</TR>", n.group(0), re.S)]
        줄 = [r for r in 줄 if r]
        몸 = " ".join(c[0] for r in 줄 for c in r)
        if 사이:
            켬, 때, 단 = 큰말(사이), "", G.단위읽기(사이) or None
            if 켬 and not 단:
                m = re.search(r"단위\s*[:：]\s*([가-힣]+)", 사이)
                단 = m.group(1) if m else None
            말했나 = 말했나 or 켬
        if not 몸.strip():
            continue
        if not any(G._수칸인가(c[0]) for r in 줄 for c in r):   # 제목 · 때 · 단위 표
            민 = re.sub(r"\(?\s*단\s*위\s*[:：][^)]*\)?", "", 몸).strip()
            if 큰말(민):
                켬, 때, 단, 말했나 = True, "", None, True
            elif 민 and not re.fullmatch(r"(?:당|전)(?:분기|반기|기)", G.표준(민)):
                켬 = False
            때 = "당" if _이때.search(민) and not _앞때.search(민) else "전" if _앞때.search(민) and not _이때.search(민) else 때
            단 = next((u for u in (G.단위읽기(c[0]) for r in 줄 for c in r) if u), None) or 단
            continue
        if 켬 and len(줄) >= 2 and 때 != "전":
            낸.append({"격": G._격자(줄)[0], "단": next((u for u in (G.단위읽기(c[0]) for r in 줄 for c in r) if u), None) or 단, "때": 때})
        켬 = 켬 and 때 == "전"                                # 때마다 값 표는 하나다
    return 낸, 말했나


def _고객이름(칸들):
    """이름 자리의 글들에서 고객 이름. 묶음 이름(「주요 고객」) · 때 이름만 있으면 빈 글."""
    낸 = [re.sub(r"\s*\([^)]*(?:10\s*%|매출)[^)]*\)", "", _맑게(c)).strip() for c in dict.fromkeys(칸들)]
    낸 = [c for c in 낸 if c and not _범주말.search(G.표준(c)) and not _이때.search(c) and not _앞때.search(c) and not re.fullmatch(r"20\d\d.*", c)]
    return 낸[-1] if 낸 else ""


def 고객줄(표, 해):
    """값 표 하나를 [(고객, 금액, 공시가 적은 몫)]으로. 고객이 줄에 있는 표와 열에 있는 표를 모두 읽는다. 못 가르면 None.
    한 해의 누적이 아닌 석 달 값과 앞 기간의 값은 읽지 않는다."""
    격 = 표["격"]
    폭 = len(격[0])
    수칸 = lambda c: G._수칸인가(c) or G.표준(c) == "-"                                            # noqa: E731
    첫 = next((i for i, r in enumerate(격) if any(G._수칸인가(c) for c in r[1:])), None)
    if 첫 is None:
        return None
    이름폭 = min(next(j for j, c in enumerate(r) if j and 수칸(c)) for r in 격[첫:] if any(수칸(c) for c in r[1:]))
    이글 = lambda r: [c for c in r[:이름폭]]                                                      # noqa: E731
    값줄 = [i for i, r in enumerate(격) if any(수칸(c) for c in r[이름폭:])]
    줄이름 = {i: G.표준(" ".join(dict.fromkeys(이글(격[i])))) for i in 값줄}
    매줄 = [i for i in 값줄 if _매출말.search(줄이름[i]) and not _몫말.search(줄이름[i])]

    def 고르기(js):
        """그 열들에서 이 기간의 누적 값을 담은 열. js 의 열마다 (열 번호, 머리 글)."""
        js = [(j, h) for j, h in js if not _앞때.search(h) and not any(int(y) != 해 for y in re.findall(r"(20\d\d)년", h))]
        if any("누적" in h for _j, h in js):
            return [(j, h) for j, h in js if "누적" in h]
        if any("3개월" in h for _j, h in js):
            return []
        return js if 표["때"] == "당" or all(_이때.search(h) or "%d년" % 해 in h for _j, h in js) else []
    낸 = []
    if 매줄:                                                   # 고객이 열에 있다
        if len(매줄) != 1:
            return None
        i = 매줄[0]
        머 = [격[k] for k in range(i) if k not in 값줄 and not re.search(r"정보|부문|기술|특성", G.표준(이글(격[k])[0]))]
        몫줄 = next((k for k in 값줄 if _몫말.search(줄이름[k])), None)
        for j, _h in 고르기([(j, G.표준(" ".join(r[j] for r in 머))) for j in range(이름폭, 폭)]):
            if re.search(r"합계|소계", G.표준(" ".join(r[j] for r in 머))):
                continue
            낸.append((_고객이름([r[j] for r in 머]), G.수(격[i][j]), G.수(격[몫줄][j]) if 몫줄 is not None else None))
    else:                                                      # 고객이 줄에 있다
        머글 = [(j, G.표준(" ".join(r[j] for r in 격[:첫]))) for j in range(이름폭, 폭)]
        몫열 = 고르기([(j, h) for j, h in 머글 if _몫말.search(h)])
        금열 = 고르기([(j, h) for j, h in 머글 if not _몫말.search(h) and any(G._수칸인가(격[i][j]) for i in 값줄)])
        if len(금열) != 1:
            return None
        for i in 값줄:
            if re.search(r"합계|소계|^계$", 줄이름[i]):
                continue
            낸.append((_고객이름(이글(격[i])), G.수(격[i][금열[0][0]]), G.수(격[i][몫열[0][0]]) if len(몫열) == 1 else None))
    return [x for x in 낸 if x[1] and x[1] > 0]


멈춤 = object()                                               # 이 보고서가 그 칸을 말했으므로 더 옛 보고서로 물러서지 않는다


def 고객뽑기(문, 끝, 배율, 설, 회차=None):
    매, 연결 = _매출(회차, 끝) if 회차 else (None, None)
    if not 매:                                                # 재무제표가 없으면 파는 길 표의 총계로
        경 = 경로뽑기(문, 끝, 1.0, 설)
        매 = 경["총계"][0] if 경 and 경.get("총계") else None
    with io.open(문["경로"], encoding="utf-8", errors="ignore") as f:
        t = f.read()
    구역 = _주석구역(t)
    if 연결 is None:
        연결 = any(x[0] for x in 구역)
    말했나, 최소, 오차 = False, 설["표"]["고객최소몫"], 설["표"]["고객몫오차"]
    for 연, 시, 종 in 구역:
        if 연 != 연결:                                        # 연결 매출을 별도 주석의 고객과 견주지 않는다
            continue
        표들, 말 = _주석표들(t[시:종])
        말했나 = 말했나 or 말
        for 표 in 표들 if 매 else []:
            u, 줄 = G.단위배수(표["단"]), 고객줄(표, int(끝[:4]))
            if not u or not 줄:
                continue
            줄 = [(n, v * u, 몫) for n, v, 몫 in 줄]
            if sum(v for _n, v, _몫 in 줄) > 매 * 1.001 or any(몫 is not None and abs((몫 if 몫 <= 1 else 몫 / 100) - v / 매) > 오차 for _n, v, 몫 in 줄):
                continue                                      # 매출이나 공시가 적은 몫과 안 맞으면 다른 표다
            줄 = sorted((x for x in 줄 if x[1] >= 매 * 최소), key=lambda x: -x[1])
            if not 줄 or any(not n or _계정말.search(G.표준(n)) for n, _v, _몫 in 줄) or len({n for n, _v, _몫 in 줄}) < len(줄):
                continue                                      # 이름을 못 가르거나 계정 · 부문 이름이면 고객 표가 아니다
            낸 = [{"이름": n, "금액": v / 배율, "몫": v / 매} for n, v, _몫 in 줄[:설["표"]["고객수"]]]
            return {"줄": 낸, "합몫": sum(x["몫"] for x in 낸), "매출": 매 / 배율, "기간": 기간이름(문["기간"])}
    return 멈춤 if 말했나 else None


def _금액칸(c):
    """「18,527(8.8)」 · 「27,838,703 (20.1%)」 의 앞 수. 줄표는 0."""
    m = re.match(r"^\s*([\d,]+(?:\.\d+)?)\s*\(", c or "")
    return G.수(m.group(1)) if m else G.수(c)


def 경로뽑기(문, 끝, 배율, 설):
    for t in 문["표"]:
        머 = [G.표준(h) for h in t["열이름"]]
        금 = [j for j, h in enumerate(머) if "매출액" in h or "매출금액" in h or ("판매경로별" in h and "비중" not in h.replace("(비중)", ""))]
        이 = [j for j, h in enumerate(머) if h in ("구분", "판매경로") and j not in 금]
        u = G.단위배수(t["단위"])
        if not 금 or not any(머[j] == "판매경로" for j in 이) or not u:
            continue
        기 = _기간열(t, 문["기간"], min(금)) or [(금[0], 기간이름(문["기간"]))]
        기 = [(j, n) for j, n in 기 if j in 금]
        합, 총, 순 = {}, None, []
        for r in _줄(t):
            v = [_금액칸(r[j]) for j, _n in 기]
            if not v or v[0] is None and all(x is None for x in v):
                continue
            이름 = " ".join(dict.fromkeys(_맑게(r[j]) for j in 이 if r[j]))
            if re.search(r"총계|^(?:합계|계)$", G.표준(이름)):
                총 = v
                continue
            if re.match(r"^(?:합|소)?계$", G.표준(r[0])):       # 품목 합계 줄은 위 줄들을 다시 더한 것이다
                continue
            if 이름 not in 합:
                합[이름] = [0.0] * len(기)
                순.append(이름)
            합[이름] = [a + (b or 0) for a, b in zip(합[이름], v)]
        if len([n for n in 순 if any(합[n])]) < 2 or not 기:
            continue
        더 = [sum(합[n][k] for n in 순) for k in range(len(기))]
        if 총 and any(b and abs(a / b - 1) > 설["표"]["경로오차"] for a, b in zip(더, 총)):
            continue                                          # 합이 공시 총계와 다르면 줄을 잘못 읽은 것이다
        줄 = [{"이름": n, "금액": [x * u / 배율 for x in 합[n]], "몫": [x / s if s else 0.0 for x, s in zip(합[n], 더)]} for n in 순 if any(합[n])]
        return {"기간": [n for _j, n in 기], "줄": 줄, "총계": [x * u / 배율 for x in 더]}
    return None


def 연구뽑기(문, 끝, 배율, 설):
    for t in 문["표"]:
        줄 = _줄(t)
        비 = next((r for r in 줄 if re.search(r"연구개발비.{0,3}/.{0,3}매출액", G.표준(r[0]))), None)
        계 = next((r for r in 줄 if re.search(r"연구개발비용?(?:합?계)$", G.표준(" ".join(dict.fromkeys(r[:2]))).replace("연구개발비용연구개발비용", "연구개발비용"))), None)
        기, u = _기간열(t, 문["기간"]), G.단위배수(t["단위"])
        if not 비 or not 기:
            continue
        d = {"기간": [n for _j, n in 기], "몫": [G.수(비[j]) / 100 if G.수(비[j]) is not None else None for j, _n in 기]}
        d["금액"] = [G.수(계[j]) * u / 배율 if 계 and u and G.수(계[j]) is not None else None for j, _n in 기]
        if d["몫"][0] is not None:
            자 = next((r for r in 줄 if "개발비(무형자산)" in G.표준(" ".join(r[:2])) and "상각" not in G.표준(" ".join(r[:2]))), None)
            d["자산으로올린몫"] = (G.수(자[기[0][0]]) or 0.0) * u / 배율 if 자 and u else 0.0
            return d
    return None


def 직원뽑기(문, 끝, 배율, 설):
    for t in 문["표"]:
        수, 근 = _열(t, r"직원수.*합계$"), _열(t, r"평균근속연수")
        if 수 is None or 근 is None:
            continue
        r = next((r for r in _줄(t) if G.표준(r[0]) in ("합계", "계")), None)
        n = G.수(r[수]) if r else None
        if n:
            m = re.match(r"(\d+)\s*년\s*(?:(\d+)\s*개?월)?", r[근] or "")
            속 = int(m.group(1)) + int(m.group(2) or 0) / 12 if m else G.수(r[근])
            return {"수": int(n), "근속": 속}
    return None


def 배당뽑기(문, 끝, 배율, 설):
    for t in 문["표"]:
        줄 = _줄(t)
        주 = next((r for r in 줄 if re.search(r"주당현금배당금", G.표준(r[0])) and "우선" not in r[1]), None)
        기 = _기간열(t, 문["기간"])
        if not 주 or not 기:
            continue
        총 = next((r for r in 줄 if "현금배당금총액" in G.표준(r[0])), None)
        성 = next((r for r in 줄 if "현금배당성향" in G.표준(r[0])), None)
        u = G.단위배수(re.sub(r".*\((.*)\).*", r"\1", G.표준(총[0]))) if 총 else None

        def 칸(r, j, 곱=1.0):
            v = G.수(r[j]) if r else None
            return v * 곱 if v else None                       # 아직 정하지 않은 해의 줄표는 0 이 아니라 빈칸이다
        return {"기간": [n for _j, n in 기], "주당": [칸(주, j) for j, _n in 기],
                "총액": [칸(총, j, u / 배율) if u else None for j, _n in 기], "성향": [칸(성, j, 0.01) for j, _n in 기]}
    return None


_뽑기 = {"연혁": 연혁뽑기, "주주": 주주뽑기, "자회사": 자회사뽑기, "고객집중": 고객뽑기, "판매경로": 경로뽑기, "연구개발": 연구뽑기, "직원": 직원뽑기, "배당": 배당뽑기}
_없는말 = {"연혁": "상장일과 상호 변경을 적은 표를 찾지 못했습니다", "주주": "주주의 지분율 표를 찾지 못했습니다", "자회사": "타법인출자 현황(상세) 표를 찾지 못했습니다",
        "고객집중": "매출의 10%를 넘는 고객의 금액 표를 찾지 못했습니다", "판매경로": "파는 길마다의 매출액 표를 찾지 못했습니다",
        "연구개발": "연구개발비 표를 찾지 못했습니다", "직원": "직원 수 표를 찾지 못했습니다", "배당": "주당 배당금 표를 찾지 못했습니다"}


def 짓기(회차, 가정=None, T=None):
    설 = 설정()
    메 = (가정 or {}).get("메타") or {}
    배 = float(메.get("환산배율") or 1e8)
    T = 메.get("평가기준일") or T
    보 = 보고서들(회차, T)
    낸 = {"형식": 형식, "배율": 배, "평가기준일": T, "보고서": [{"접수번호": 접, "기간끝": 끝} for 끝, 접, _p in 보], "없음": {}, "출처": {}}
    for k in 칸들:
        낸[k] = None
        for 끝, 접, p in 보:
            try:
                v = 고객뽑기(G.읽기(p), 끝, 배, 설, 회차) if k == "고객집중" else _뽑기[k](G.읽기(p), 끝, 배, 설)
            except Exception as e:                           # noqa: BLE001 서식이 다른 보고서에서 레터를 멈추지 않는다(까닭을 남긴다)
                낸["없음"][k] = "표를 읽지 못했습니다(%s: %s)" % (type(e).__name__, ("%s" % e)[:80])
                continue
            if v is 멈춤:
                낸["없음"][k] = "공시(접수번호 %s)에서 매출의 10%%를 넘는 고객의 이름과 금액을 가르지 못했습니다. 그런 고객이 없다고 적었는지 원문을 봅니다" % 접
                break
            if v:
                낸[k] = v
                낸["출처"][k] = {"접수번호": 접, "기간끝": 끝}
                낸["없음"].pop(k, None)
                break
        if not 낸[k] and k not in 낸["없음"]:
            낸["없음"][k] = _없는말[k] if 보 else "받아 둔 국내 정기보고서 원문이 없습니다"
    return 낸


def main(argv=None):
    ap = argparse.ArgumentParser(description="레터 회사 절의 표 재료 뽑기", allow_abbrev=False)
    ap.add_argument("회차", nargs="?", default=".")
    ap.add_argument("--가정", default=None)
    import os as _os, sys as _sys                       # 기준일 공통 파서(YYYY-MM-DD · YYYYMMDD → 한 꼴 · 잘못된 날은 종료 2)
    _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))   # -I 로 돌려도 키트 스크립트 폴더에서 찾는다
    import 기준일인자 as _날짜인자
    ap.add_argument("--평가기준일", default=None, help="가정이 아직 없을 때. 이날 뒤에 접수된 보고서를 뺀다", type=_날짜인자.인자형("iso"))
    a = ap.parse_args(argv)
    가정 = None
    if a.가정:
        with io.open(a.가정, encoding="utf-8") as f:
            가정 = json.load(f)
    d = 짓기(a.회차, 가정, a.평가기준일)
    p = os.path.join(a.회차, "_raw", 파일이름)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with io.open(p, "w", encoding="utf-8", newline="\n") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    print("회사재료: %s. 낸 곳 %s" % (" · ".join("%s %s" % (k, "있음" if d.get(k) else "없음") for k in 칸들), p))
    for k, v in d["없음"].items():
        print("  %s 없음: %s" % (k, v))
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
