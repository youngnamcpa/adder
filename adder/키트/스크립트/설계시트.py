# -*- coding: utf-8 -*-
"""설계시트 — 워크북 「17. 매출 · 비용 요인과 근거」 의 내용 (W4).

붓기(`_설계붓기`)가 부른다. 레터 3 · 5절이 글로 쓰는 모델 설계(무엇이 무엇을 미는가 · 원가의 성격 · 근거 범위)를 워크북에도 셀로 남긴다.
  내용(가정, 가정경로) → {"줄": [{열 ID: 값}], "서식": [{열 ID: 서식 이름}], "노드수": n 또는 None, "재료글": 글, "못실음": n}

줄은 동인 지도(`_raw/동인지도.json`)의 노드마다, 노드의 판단 칸(`판단칸`)마다 한 줄이다(판단 칸이 없는 노드는 한 줄).
  노드 · 연동(선택) · 성격 · 산식(엔진 자리) · 근거 강도 · 근거 · 상위 노드          ← 동인 지도
  가정 번호 · 단위 · 적용 값 · 근거 범위 하 · 상 · 범위 출처                         ← 판단 칸(거친 바퀴가 쓰는 범위)
  결합 몫                                                                            ← 결합 민감도(`_raw/결합민감도.json` 분해.주효과)
재료 파일이 없으면 그 열을 비우고 재료 글에 「없음(도구 이름)」 을 적는다. 값을 정하지 않는다 — 옮겨 적을 뿐이다.

성격(변동비 · 준고정비 · 인건비 · 이익 연동 비용 · 고정비 · 조정)은 아래 `산식성격` · `수준연동` 표가 정한다. 회사 · 업종 이름은 이 도구에 없다.
"""
from __future__ import annotations

import io
import json
import os
import re
import sys

여기 = os.path.dirname(os.path.abspath(__file__))
if 여기 not in sys.path:
    sys.path.insert(0, 여기)

최대줄 = 80                          # 17번 노드 줄 수(생성기 납품시트/S17.jsonl 의 S17R101 ~ S17R180)
분류말 = {"변동": "변동비", "계단": "준고정비", "준고정": "인건비", "이익": "이익 연동 비용", "고정": "고정비", "조정": "조정"}     # 비용 성격 구분(계단식 고정비 = 준고정비 · 인원 × 급여 = 인건비). 열쇠(계단 · 준고정 …)는 그대로
산식성격 = {"매출액비율": ("변동", "매출에 비례"), "물량단위원가": ("변동", "판매량에 비례"),
           "설비계수": ("계단", "설비 취득원가에 비례"), "물가연동": ("고정", "물가에 연동")}
수준연동 = {"소비자물가": "물가에 연동", "임금": "임금에 연동", "인력": "임금 × 인원에 연동", "자체": "자체 단위원가 변동률에 연동"}
# 판단 칸의 척도 → 붓기의 숫자 서식 이름(생성기 서식표의 것)
척도서식 = {"비율": "비율2", "증가율": "비율2", "율": "비율2", "비중": "비율2", "변동률": "비율2", "일수": "일수", "배수": "배수",
        "금액": "금액", "연수": "연수", "연도": "연도"}


def _읽기(p):
    try:
        with io.open(p, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def _n(x):
    return float(x) if isinstance(x, (int, float)) and not isinstance(x, bool) else None


def _성격표():
    return 산식성격, 수준연동


def _원가성격(x, 산식표, 수준표):
    """구조.원가줄 한 줄 → (성격 글, 연동 글) — 주 산식 · 보조 산식(주 산식 · 보조 산식)."""
    산 = x.get("산식")
    주 = 산식표.get(산, ("고정", "기준 금액"))
    if 산 == "물가연동":
        주 = (주[0], 수준표.get(x.get("수준지수") or "소비자물가", 주[1]))
    elif 산 == "매출액비율" and x.get("연동기준") == "판매량":
        주 = ("변동", "판매량에 비례")
    보 = x.get("보조산식") or "없음"
    if 보 != "없음":
        보성 = 산식표.get(보, ("고정", "기준 금액"))
        if 보 == "물가연동":
            보성 = (보성[0], 수준표.get(x.get("수준지수") or "소비자물가", 보성[1]))
        return "%s · %s" % (분류말[주[0]], 분류말[보성[0]]), "주 산식 %s · 보조 산식 %s" % (주[1], 보성[1])
    return 분류말[주[0]], 주[1]


def 노드성격(노드, 구조, 산식표=None, 수준표=None):
    """동인 지도 노드 → 성격 글(원가 노드만 · 그 밖은 「—」)."""
    if 산식표 is None:
        산식표, 수준표 = _성격표()
    이 = ("%s" % (노드.get("노드") or "")).strip()
    원가줄 = {int(x.get("번호")): x for x in (구조.get("원가줄") or []) if isinstance(x, dict) and str(x.get("번호", "")).isdigit()}
    m = re.match(r"^원가줄(\d+)$", 이)
    if m and int(m.group(1)) in 원가줄:
        return _원가성격(원가줄[int(m.group(1))], 산식표, 수준표)[0]
    if 이 == "연구개발" and 5 in 원가줄:
        return _원가성격(원가줄[5], 산식표, 수준표)[0]
    if 이 == "감가상각":
        return 분류말["계단"]
    if 이 == "인건비":
        인 = 구조.get("인건비") or {}
        방 = 인.get("산정방식")
        if 방 == "인원":
            글 = 분류말["준고정"]
        elif 방 == "매출액비율":
            글 = 분류말["변동"]
        else:
            return "미분류"
        return 글 + (" · %s(성과급)" % 분류말["이익"] if (인.get("성과급") or "없음") != "없음" else "")
    if 이.startswith("재고") and (구조.get("원가") or {}).get("재고변동반영") == "예":
        return 분류말["조정"]
    if "매출구분" in 이 and 이.endswith("Q"):
        return "매출 동인(물량)"
    if "매출구분" in 이 and 이.endswith("P"):
        return "매출 동인(단가)"
    if "유지" in 이 and "CAPEX" in 이:
        return "자본적지출(유지)"
    if "성장" in 이 and "CAPEX" in 이:
        return "자본적지출(증설)"
    if "운전자본" in 이:
        return "운전자본(회전율)"
    if "법인세" in 이:
        return "법정 한계세율"
    if "영구" in 이:
        return "영구 수렴 동인"
    if "한시" in 이:
        return "한시적 현금흐름"
    return "공통 동인"
















def _결합몫(결):
    """결합 민감도 → {가정 번호: 몫}(손잡이의 대상 번호로 주효과 몫을 잇는다)."""
    if not isinstance(결, dict):
        return {}
    이름몫 = {x.get("이름"): _n(x.get("몫")) for x in ((결.get("분해") or {}).get("주효과") or ()) if isinstance(x, dict)}
    낸 = {}
    for h in 결.get("손잡이") or ():
        몫 = 이름몫.get(h.get("이름"))
        if 몫 is None:
            continue
        for t in h.get("대상") or ():
            낸["%s" % t] = 낸.get("%s" % t, 0.0) + 몫
    return 낸


def 재료(가정경로):
    d = os.path.join(os.path.dirname(os.path.abspath(가정경로)), "_raw")
    return {"동인지도": _읽기(os.path.join(d, "동인지도.json")), "결합민감도": _읽기(os.path.join(d, "결합민감도.json"))}


def 내용(가정, 가정경로):
    구조 = 가정.get("구조") if isinstance(가정.get("구조"), dict) else {}
    재 = 재료(가정경로)
    지도, 결 = 재["동인지도"], 재["결합민감도"]
    재료글 = []
    보일이름 = {"동인지도": "요인 지도", "결합민감도": "여러 가정을 함께 바꿔 본 결과"}   # 쉬운 말(파일 이름 · 도구 이름은 싣지 않는다)
    for k, v in 재.items():
        if v is None:
            재료글.append("%s 없음" % 보일이름.get(k, k))
        elif k == "동인지도":
            재료글.append("요인 지도 항목 %d" % len(v.get("노드") or []))
        else:
            재료글.append("여러 가정을 함께 바꿔 본 경우 %s개(%s)" % (v.get("판") or "?", v.get("만든날") or "날짜 없음"))
    몫 = _결합몫(결)
    산식표, 수준표 = _성격표()
    줄, 서식 = [], []
    for n in ((지도 or {}).get("노드") or ()):
        if not isinstance(n, dict):
            continue
        머 = {"노드": " · ".join(x for x in ("%s" % (n.get("노드") or ""), "%s" % (n.get("이름") or "")) if x.strip()),
             "연동": n.get("선택") or "", "성격": 노드성격(n, 구조, 산식표, 수준표), "산식": n.get("엔진자리") or "",
             "강도": n.get("근거강도") or "", "근거": n.get("근거") or "",
             "상위": " · ".join("%s" % x for x in (n.get("상위노드") or ()))}
        if not 머["연동"] and n.get("해당없음까닭"):
            머["연동"] = "해당 없음: %s" % n["해당없음까닭"]
        칸들 = [x for x in (n.get("판단칸") or ()) if isinstance(x, dict)] or [None]
        for 칸 in 칸들:
            한 = dict(머)
            서 = {}
            if 칸 is not None:
                번 = "%s" % 칸.get("번호")
                한["가정"] = ("A-%03d" % int(번)) if 번.isdigit() else 번          # 12번 번호 열과 같은 꼴(A-080)
                한["척도"] = 칸.get("척도") or ""
                fs = 척도서식.get(한["척도"], "계수")
                v = _n(칸.get("값"))
                범 = 칸.get("범위") or []
                for k, x in (("적용", v), ("하", 범[0] if len(범) == 2 else None), ("상", 범[1] if len(범) == 2 else None)):
                    if _n(x) is not None:
                        한[k] = _n(x)
                        서[k] = fs
                출 = [x for x in (칸.get("범위출처"), 칸.get("까닭")) if x]
                한["출처"] = " · ".join(출)
                if 번 in 몫:
                    한["몫"], 서["몫"] = 몫[번], "비율"
            줄.append(한)
            서식.append(서)
    못 = max(0, len(줄) - 최대줄)
    if 못:
        재료글.append("줄 %d개 가운데 %d개를 싣지 못했다(시트 줄 %d)" % (len(줄), 못, 최대줄))
    return {"줄": 줄[:최대줄], "서식": 서식[:최대줄], "노드수": len((지도 or {}).get("노드") or []) if 지도 else None,
            "재료글": " · ".join(재료글), "못실음": 못}


def 결합요약(가정경로, 종가=None):
    """14번 결합 민감도 구획의 내용 — 결합민감도.json 이 없으면 None."""
    결 = 재료(가정경로)["결합민감도"]
    if not isinstance(결, dict) or not 결.get("분포"):
        return None
    분해 = 결.get("분해") or {}
    방식 = {h.get("이름"): h.get("방식") for h in 결.get("손잡이") or ()}
    주 = sorted([x for x in 분해.get("주효과") or () if isinstance(x, dict) and _n(x.get("몫")) is not None], key=lambda x: -x["몫"])[:6]

    def 범위글(x):
        범 = x.get("범위") or []
        if len(범) != 2 or not all(_n(v) is not None for v in 범):
            return ""
        하, 상 = 범
        if 방식.get(x.get("이름")) == "배율":
            return "×(1 %+.1f%%) ~ ×(1 %+.1f%%)" % (하 * 100, 상 * 100)
        if 방식.get(x.get("이름")) == "값":
            return "%.4g ~ %.4g" % (하, 상)
        if max(abs(하), abs(상)) <= 1:
            return "%+.2f%%p ~ %+.2f%%p" % (하 * 100, 상 * 100)
        return "%+.4g ~ %+.4g" % (하, 상)
    쌍 = sorted([x for x in 분해.get("쌍") or () if isinstance(x, dict) and _n(x.get("주효과대비")) is not None],
               key=lambda x: -x["주효과대비"])[:3]
    분 = 결["분포"]
    표 = [v for v in (결.get("표본주당") or ()) if _n(v) is not None]
    종가자리 = (sum(1 for v in 표 if v <= 종가) / len(표)) if (표 and _n(종가) is not None) else None
    기준 = _n(결.get("기준주당"))
    return {"주효과": [{"이름": x.get("이름"), "범위": 범위글(x), "몫": x["몫"], "계수": _n(x.get("표준화계수")), "출처": x.get("출처") or ""}
                     for x in 주],
            "쌍": [{"이름": " × ".join("%s" % s for s in (x.get("쌍") or ())), "대비": x["주효과대비"]} for x in 쌍],
            "분위": [_n(분.get(k)) for k in ("P5", "P25", "P50", "P75", "P95")],
            "설명": "바꿔 본 경우 %s개(계산 못 함 %s) · 가정 하나씩의 효과로 설명되는 몫 %.1f%% · 함께 움직이는 효과와 곧은 비례가 아닌 몫 %.1f%%" % (
                결.get("판"), 결.get("실패", 0), (_n(분해.get("주효과R2")) or 0) * 100, (_n(분해.get("상호작용비선형몫")) or 0) * 100),
            "자리": "기준 주당가치 %s (아래에서 %.0f%% 자리)%s" % (
                "{:,.2f}".format(기준) if 기준 is not None else "?", (_n(분.get("기준위치")) or 0) * 100,
                (" · 종가 %s (아래에서 %.0f%% 자리)" % ("{:,.2f}".format(종가), 종가자리 * 100)) if 종가자리 is not None else " · 종가 없음"),
            "몫": _결합몫(결)}
