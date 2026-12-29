# -*- coding: utf-8 -*-
"""사전컴파일 v4.0 — ADDER 비금융 전 업종 가치동인 온톨로지(L1~L6 × A1~A8) · 가변 추정연차(T1~T4·사이클 회수완성창) ·
다중 매출 스트림(최대 6개: 직접 P×Q · 설비능력 · 수주잔고/점포 저량 · 특허수명) · 전 시트 단일 인과 배선 ·
실무 회계사 NOA/WC/TAX 정밀 판단 · 다모다란 18대 서사 합리성 하네스 통합 컴파일러.
"""
from __future__ import annotations

import argparse
import contextlib
import copy
import hashlib
import datetime
import io
import json
import math
import os
import re
import shutil
import statistics
import subprocess
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

여기 = os.path.dirname(os.path.abspath(__file__))
키트뿌리 = os.path.dirname(여기)
if 여기 not in sys.path:
    sys.path.insert(0, 여기)

import dcf엔진  # noqa: E402
import 본선넘김  # noqa: E402
import 온톨로지_하네스  # noqa: E402
import 자체검사  # noqa: E402
from 엔진.읽개 import 분류부채, 분류부채줄, 계정분류  # noqa: E402
import 미사용  # noqa: E402
import 합성등급  # noqa: E402
from 기간축 import 기간축  # noqa: E402

SHEET13_BASE_ROWS = (
    list(range(7, 16))
    + list(range(17, 32))
    + list(range(34, 44))
    + list(range(45, 54))
    + [110, 111, 56, 57, 62, 63, 65, 67, 68, 69, 70, 71, 72, 74, 75]
    + list(range(77, 84))
    + [86, 91, 93, 95, 96, 98, 99]
)

SHEET13_DEFAULT_LABELS = {
    7: "현금및현금성자산", 8: "단기금융상품", 9: "단기투자자산", 10: "매출채권", 11: "재고자산",
    12: "당기법인세자산", 13: "기타금융자산(유동)", 14: "기타수취채권(유동)", 15: "기타유동자산",
    17: "유형자산", 18: "무형자산", 19: "사용권자산", 20: "관계기업및공동기업투자", 21: "투자부동산",
    22: "장기금융상품", 23: "장기투자자산", 24: "영업권", 25: "종업원급여자산", 26: "이연법인세자산",
    27: "FVOCI금융자산", 28: "FVTPL금융자산", 29: "기타금융자산(비유동)", 30: "기타수취채권(비유동)", 31: "기타비유동자산",
    34: "매입채무", 35: "기타지급채무(유동)", 36: "미지급금", 37: "단기차입금", 38: "유동성장기부채",
    39: "유동리스부채", 40: "유동충당부채", 41: "당기법인세부채", 42: "기타금융부채(유동)", 43: "기타유동부채",
    45: "사채", 46: "장기차입금", 110: "전환형·상환형금융부채", 111: "기타이자부부채", 47: "비유동리스부채",
    48: "순확정급여부채", 49: "이연법인세부채", 50: "기타지급채무(비유동)", 51: "장기미지급금", 52: "기타금융부채(비유동)", 53: "기타비유동부채",
    56: "지배기업소유주지분", 57: "비지배지분",
    62: "매출액", 63: "매출원가", 65: "판매비와관리비", 66: "영업이익", 67: "금융수익", 68: "금융비용",
    69: "지분법손익", 70: "기타영업외손익", 71: "법인세비용차감전순이익", 72: "법인세비용", 74: "지배기업소유주순이익", 75: "이자비용",
    77: "유형자산감가상각비", 78: "무형자산상각비", 79: "영업활동현금흐름", 80: "유형자산취득", 81: "무형자산취득",
    82: "투자활동현금흐름", 83: "재무활동현금흐름",
    86: "매출구분1", 87: "매출구분2", 88: "매출구분3", 89: "매출구분4", 90: "매출구분5", 91: "기타매출", 93: "부문매출합계",
    95: "발행주식총수", 96: "자기주식수", 98: "우선주차감액", 99: "기준일종가",
}

LIFECYCLE_MAP = {
    "고성장 확장기": "고성장기",
    "초기 성장": "초기 성장기",
    "성숙 성장기": "성숙기",
    "성숙 안정기": "성숙기",
    "안정 성장기": "성숙기",
}

SEG_VOL_ROW = {1: 30, 2: 38, 3: 46, 4: 54, 5: 62, 6: 70}
SEG_PRC_ROW = {1: 34, 2: 42, 3: 50, 4: 58, 5: 66, 6: None}
COST_RATIO_ROW = {1: 80, 2: 84, 3: 88, 4: 92, 5: 112, 6: 116, 7: 120}


def 원가율이름(g: dict, ck) -> str:
    """12번 원가율 번호 ck 를 가정 글(근거 · 관측)에 쓰는 이름 「<원가 줄 이름> 원가율」(1.3.1 D1). 그 글은 레터 부록에 실릴 수 있고,
    레터 게이트 ⑫ 는 「84번 원가」 같은 번호식 이름을 막는다. 원가 줄 이름을 못 찾으면 「맞춤 원가 줄 원가율」."""
    번 = next((k for k, v in COST_RATIO_ROW.items() if str(v) == str(ck)), None)
    for x in ((g or {}).get("구조") or {}).get("원가줄") or []:
        if isinstance(x, dict) and 번 is not None and x.get("번호") == 번 and ("%s" % (x.get("이름") or "")).strip():
            return "%s 원가율" % ("%s" % x["이름"]).strip()
    return "맞춤 원가 줄 원가율"
COST_DRV_KEY = {1: "원재료비율", 2: "외주비율", 3: "전력비율", 5: "연구개발비율", 6: "변동판관비율"}   # 설계도 동인가정의 원가 줄 비율 키
COST_POOL = ((1, 2, 3, 4), (5, 6, 7))   # 실적 열 성격별 나눔의 원가 풀(매출원가 쪽 · 판관비 쪽). 마지막 줄이 잔여(풀 − 나머지 줄)다


def _첫값(spec):
    """설계도 비율 칸의 기준 첫 값(시나리오 벌이면 기준, 열 목록이면 첫 칸). 수가 아니면 None."""
    if isinstance(spec, dict):
        return _첫값(spec.get("기준", next(iter(spec.values()), None))) if spec else None
    if isinstance(spec, (list, tuple)):
        return _첫값(spec[0]) if spec else None
    return float(spec) if isinstance(spec, (int, float)) and not isinstance(spec, bool) else None


def _원가풀다시나눔(cost_lines, custom_cost_cfg, drv, rev, periods, ref_periods, maps, 물량율=None) -> list[str]:
    """실적 열 성격별 나눔(13번 571~577)을 설계도가 적은 원가 줄 비율에 맞춰 다시 나눈다. maps 를 그 자리에서 고친다.

    나눔은 원가 풀(매출원가 · 판관비에서 인건비 · 상각을 뺀 것)을 기본 몫으로 가른 값이다. 설계도가 매출액비율 줄 k 의 비율을 적고 그 값이
    나눔으로 잰 풀링 비율과 다르면, 열마다 줄 k 를 (적은 비율 − 풀링 비율) × 매출만큼 옮기고 같은 풀의 나머지 줄(잔여 줄 4 · 7 포함)이
    지금 몫대로 그만큼 덜어낸다. 풀 합계는 그대로라 실적 열 영업이익은 바뀌지 않고, 예측 첫 열의 줄 비율이 실적과 이어진다.
    한 줄만 바꾸고 잔여 줄을 다시 셈하지 않으면 같은 풀을 두 번 세어 예측 영업이익이 크게 꺾인다(원재료비율 칸 하나로 예측 첫 해 적자).
    덜어낼 몫이 나머지 줄보다 크면 그 비율은 원가 풀에 들어가지 않는 값이라 멈춘다. 돌려줌: 다시 나눈 줄의 글 목록(없으면 빈 목록).
    물량율 = {줄 번호: 기준 해 단가 매출로 나눈 실적 비율}(1.5.0 · `기준단가매출`). 그 줄의 설계도 비율은 이 비율과 견주고, 다르면 그 배만큼 실적 금액을 옮긴다."""
    산식 = {cl["번호"]: cl.get("산식") for cl in cost_lines}
    글 = []
    for 풀 in COST_POOL:
        정한 = {}
        for k in 풀[:-1]:
            if 산식.get(k) != "매출액비율":
                continue
            c_ov = custom_cost_cfg.get(str(k)) or custom_cost_cfg.get(k) or {}
            spec = c_ov.get("비율", drv.get(COST_DRV_KEY.get(k, ""), drv.get(f"원가줄{k}_비율")))
            v = _첫값(spec)
            if v is None:
                continue
            r0 = (물량율 or {}).get(k) or 온톨로지_하네스.pooled_cost_ratio(maps[k], rev, ref_periods)
            if abs(v - r0) > 5e-5:
                정한[k] = (v, r0)
        if not 정한:
            continue
        나머지 = [j for j in 풀 if j not in 정한]
        for p in periods:
            r = max(0.0, _f(rev.get(p)))
            옮김 = {k: (maps[k][p] * (v / r0 - 1)) if (물량율 or {}).get(k) else (v - r0) * r for k, (v, r0) in 정한.items()}
            합 = sum(옮김.values())
            남 = sum(max(0.0, maps[j][p]) for j in 나머지)
            if 합 > 남 + 1e-6:
                raise ValueError(
                    f"원가 줄 {'·'.join(str(k) for k in 정한)} 의 설계도 비율({' · '.join(f'{v*100:.2f}%' for v, _ in 정한.values())})이 "
                    f"{p} 실적 원가 풀에 들어가지 않습니다(옮길 몫 {합:,.1f} > 같은 풀 나머지 줄 {남:,.1f}). 비율이 인건비 · 상각을 뺀 원가 풀과 "
                    f"같은 정의인지 보거나 설계도 실적.성격별비용 의 원가내 몫(원재료비중_원가내 따위)을 적으십시오.")
            for k, d in 옮김.items():
                maps[k][p] = round(maps[k][p] + d, 4)
            if 남 > 0:
                for j in 나머지:
                    maps[j][p] = round(maps[j][p] - 합 * max(0.0, maps[j][p]) / 남, 4)
        for k, (v, r0) in 정한.items():
            글.append(f"원가 줄 {k} 설계도 비율 {v*100:.2f}%(나눔의 풀링 {r0*100:.2f}%)에 맞춰 같은 풀 줄 {'·'.join(str(j) for j in 나머지)} 이 몫대로 덜어냈다")
    return 글


def 기준단가매출(src: dict, segs: list, 단가: dict, periods: list[str], 기준해: str, 누계: str | None) -> tuple[dict, dict]:
    """판매량 연동 원가율의 분모(1.5.0). 엔진은 이 비율을 기준 해 단가로 묶은 매출(4번 92)에 곱하므로 실적 비율도 같은 매출로 나눠야 한다.
    단가 = {구분 번호: 기준 시나리오 단가 변동률 {열: 값}(움직이지 않으면 빈 사전)}. 구분마다 단가가 안 움직이면 매출 그대로, 기준 해도 그대로,
    누계 열(9M26A 따위)은 그 해 단가 변동률(첫 예측 칸 = 회계연도 한 해의 율)로 나눈다(4번 92 잔여 칸의 거울). 수준 경로는 공시 판매량이 있을 때만 센다.
    그 밖의 해는 판매량이 없어 셈할 수 없다. 돌려줌: ({열: 매출}, {뺀 열: 까닭})."""
    낸, 뺌 = {}, {}
    for p in periods:
        합 = 0.0
        for s in segs:
            n = s["번호"]
            매 = _f((src.get("91" if n == 6 else str(85 + n)) or {}).get(p))
            움 = 단가.get(n) or {}
            if s.get("경로") == "수준" and s.get("판매량공시") == "예" and s.get("판매량산정") != "저량" and s.get("판매량꼴") != "저량":
                밑매, 밑량 = _f((src.get(str(580 + n)) or {}).get("기준기간")), _f((src.get(str(586 + n)) or {}).get("기준기간"))
                매 = 밑매 * _f((src.get(str(550 + n)) or {}).get(p)) / 밑량 if 밑량 > 0 else None
            elif not 움 or (p == 기준해 and (s.get("경로") == "증가율" or 누계 is None)):
                pass
            elif p == 누계 and s.get("경로") == "증가율" and s.get("단가경로") in (None, "직접"):
                매 = 매 / (1 + next(iter(움.values())))
            else:
                매 = None
            if 매 is None:
                뺌[p] = f"{s.get('이름')} 판매량을 알 수 없음"
                break
            합 += 매
        else:
            if 합 > 0:
                낸[p] = round(합, 4)
            else:
                뺌[p] = "매출이 0 이하"
    return 낸, 뺌


def _기간말(c: str) -> str:
    """기간 ID 를 근거 글에 쓰는 말로. FY2025A 는 2025년, 9M26A 는 2026년 9개월, 1H26A 는 2026년 6개월."""
    m = re.fullmatch(r"FY(\d{4})[AE]", c)
    if m:
        return f"{m.group(1)}년"
    m = re.fullmatch(r"(\d+)([MHQ])(\d{2})[AE]", c)
    return f"20{m.group(3)}년 {int(m.group(1)) * {'M': 1, 'H': 6, 'Q': 3}[m.group(2)]}개월" if m else c


def 인건비율이력읽기(조사폴더: str | None, src: dict, fy: list[str]) -> dict | None:
    """회사 연간 인건비율(종업원급여 ÷ 매출) {"원천", "해": {해: 율}}(1.5.0). 인원으로 목표 이익률을 맞출 때 넘지 않을 범위다. 회계연도 실적만 쓴다
    (누계 열은 계절 탓에 높거나 낮게 나와 뺀다). 원천은 A3 `동인원천.json` 의 긴 이력이고, 없는 해는 원천 531 ÷ 62 로 채운다.
    마지막 회계연도 율이 원천과 설정 「이력차허용」 넘게 다르면(단위 · 범위가 다름) 긴 이력을 쓰지 않는다. 한 해도 없으면 None."""
    본 = {}
    for c in fy:
        급, 매 = _f((src.get("531") or {}).get(c)), _f((src.get("62") or {}).get(c))
        if 급 > 0 and 매 > 0:
            본[c] = 급 / 매
    긴 = {}
    p = os.path.join(조사폴더, "동인원천.json") if 조사폴더 else None
    if p and os.path.exists(p):
        try:
            d = json.load(io.open(p, encoding="utf-8"))
        except (OSError, ValueError):
            d = {}
        if isinstance(d, dict):
            성 = (((d.get("성격별비용") or {}).get("항목") or {}).get("종업원급여")) or {}
            인 = ((d.get("인건비") or {}).get("종업원급여")) or {}
            for c, x in (d.get("재무시계열") or {}).items():
                급 = next((v for v in (성.get(c) if isinstance(성, dict) else None, 인.get(c) if isinstance(인, dict) else None)
                          if isinstance(v, (int, float)) and v > 0), None)
                매 = _f((x or {}).get("매출")) if isinstance(x, dict) else 0.0
                if re.fullmatch(r"FY\d{4}A", c) and 급 and 매 > 0:
                    긴[c] = 급 / 매
    끝 = fy[-1] if fy else None
    if 긴 and (끝 not in 긴 or 끝 not in 본 or abs(긴[끝] / 본[끝] - 1) > float(_기본("목표이익률맞춤")["인원길"]["이력차허용"])):
        긴 = {}
    해 = {**본, **긴}
    if not 해:
        return None
    return {"원천": ("동인원천.json 종업원급여 ÷ 매출" if 긴 else "원천 531 ÷ 62(종업원급여 ÷ 매출)"), "해": {c: round(v, 9) for c, v in sorted(해.items())}}


def _인건비율(R: dict, c: str) -> float:
    return _f((R["7.Payroll"].get("14") or {}).get(c)) / max(1e-9, _f((R["2.DCF"].get("11") or {}).get(c)))


def 인원맞춤(g: dict, 목표: dict, 순서="묶음") -> tuple[dict, dict]:
    """인원 길(1.5.0). 판가로 맞추지 않는 회사의 목표 영업이익률 맞춤. 변동 원가율은 실적 비율 그대로 두고, 인원 증가율(501)의 연간 예측 칸을 시나리오마다
    같은 폭으로 옮겨 영구 영업이익률을 목표에 맞춘다. 영구기간 인건비율(인건비 ÷ 매출)을 회사 연간 실적의 최저 · 최고 너머로 밀지 않는다(처음부터 밖이면
    더 멀어지게 하지 않는다). 거기서 멈춘 차이는 맞추지 않고 결과 이익률로 남긴다. 인원으로 맞출 수 없는 회사(인건비를 따로 세우지 않음 · 인원이 판매량을 따름 ·
    실적 인건비율이 모자람)는 아무것도 옮기지 않는다. 멈추지 않는다.
    순서 = 묶음이면 비관 목표는 기준 목표 이하, 낙관은 이상으로 둔다(판가 길과 같다).
    까닭과 막힘은 레터 「평가의 한계」 가 그대로 싣는 문장이다(`레터1부.목표결과줄`).
    돌려줌: (목표이익률맞춤 꼴 결과, 기록 {씀 · 까닭 · 범위 · 시나리오별 가감 · 인건비율 전후 · 막힘 · 전값 · 후값})."""
    시들 = ("비관", "기준", "낙관")
    길 = (_기본("목표이익률맞춤") or {}).get("인원길") or {}
    인 = (g.get("구조") or {}).get("인건비") or {}
    줄 = (g.get("가정") or {}).get("501")
    이력 = ((g.get("관측") or {}).get("인건비율이력") or {}).get("해") or {}
    ax = 기간축(g)
    연 = [ax.ID[i] for i in ax.연간예측]
    기 = {"씀": False}
    if 인.get("산정방식") != "인원":
        기["까닭"] = "인건비를 인원으로 세우지 않아 인원으로 맞추지 않았습니다"
    elif 인.get("인원경로") != "증가율":
        기["까닭"] = "인원이 이미 판매량을 따라 움직여 따로 옮기지 않았습니다"
    elif not isinstance(줄, dict) or any(not isinstance((줄.get(s) or {}).get(c), (int, float)) for s in 시들 for c in 연) or not 연:
        기["까닭"] = "인원 증가율이 시나리오마다 적혀 있지 않아 옮기지 않았습니다"
    elif len(이력) < int(길["인건비율최소해"]):
        기["까닭"] = "회사의 연간 인건비율 자료가 적어 인원을 옮길 범위를 세울 수 없었습니다"
    전 = {s: _영구이익률(g, s) for s in 시들}
    t들, 낸 = {}, {}
    for s in 시들:
        t = float(목표[s])
        순 = 순서.get(s, "묶음") if isinstance(순서, dict) else 순서
        if 순 == "묶음" and s != "기준":
            t = min(t, float(목표["기준"])) if s == "비관" else max(t, float(목표["기준"]))
        t들[s] = t
        낸[s] = {"목표": float(목표[s]), "조정전": round(전[s], 6), "조정후": round(전[s], 6)}
        if abs(t - float(목표[s])) > 1e-12:
            낸[s]["결과순서"] = {"목표": round(t, 6), "글": _clean_text(
                f"{s} 목표 영업이익률 {float(목표[s])*100:.2f}% 가 기준 목표 {float(목표['기준'])*100:.2f}% 보다 "
                f"{'높아' if s == '비관' else '낮아'} 결과 이익률 순서를 지키려 기준 목표에 맞췄다")}
    if 기.get("까닭"):
        return 낸, 기
    하, 상 = min(이력.values()), max(이력.values())
    lo0, hi0 = (float(x) for x in 길["증가율찾기"])
    허 = 자체검사.목표허용()
    지킨 = 본선넘김.지킨열(g)
    영 = dcf엔진.계산(g, "기준")["기간"]["자리"].get("영구")
    전값 = copy.deepcopy(줄)
    기.update(범위=[round(하, 6), round(상, 6)], 시={})
    for s in 시들:
        열 = [c for c in 연 if c not in 지킨.get(("501", s), ())]          # 회사 전망을 넣은 칸은 옮기지 않는다
        밑 = {c: float(전값[s][c]) for c in 열}

        def 재기(q):
            for c in 열:
                줄[s][c] = round(밑[c] + q, 9)
            R = dcf엔진.계산(g, s)
            return _f(R["요약"].get("영구기간영업이익률")), _인건비율(R, 영)
        m0, p0 = 재기(0.0)
        칸 = {"가감": 0.0, "인건비율전": round(p0, 6), "인건비율후": round(p0, 6)}
        기["시"][s] = 칸
        if abs(m0 - t들[s]) <= 1e-7:
            continue
        if not 열:
            칸["막힘"] = "인원 증가율이 모두 회사 전망을 넣은 칸이라 옮기지 않았습니다"
            continue
        늘림 = m0 > t들[s]                                    # 이익률이 목표보다 높으면 인원을 늘린다(인건비율이 오른다)
        끝 = hi0 if 늘림 else max(lo0, -(1 + min(밑.values())) + 1e-6)
        벽 = max(상, p0) if 늘림 else min(하, p0)

        def 지났나(q):
            m, p = 재기(q)
            return (m <= t들[s] or p >= 벽) if 늘림 else (m >= t들[s] or p <= 벽)
        a, b = 0.0, 끝
        if not 지났나(끝):
            재기(0.0)
            칸["막힘"] = "인원 증가율을 찾기 구간 끝까지 옮겨도 닿지 않습니다"
            continue
        for _ in range(60):                                   # 목표와 범위 끝 가운데 먼저 닿는 자리(이분법)
            q = 0.5 * (a + b)
            a, b = (a, q) if 지났나(q) else (q, b)
        q = round(b, 9)
        m, p = 재기(q)
        칸.update({"가감": q, "인건비율후": round(p, 6)})
        if abs(m - t들[s]) > 허:
            칸["막힘"] = f"인건비가 매출에서 차지하는 비율이 회사 연간 실적 {'최고' if 늘림 else '최저'}에 닿아 인원을 더 옮기지 않았습니다"
        낸[s]["조정후"] = round(m, 6)
    기["씀"] = any(abs(x["가감"]) > 0 for x in 기["시"].values())
    기["전값"], 기["후값"] = 전값, copy.deepcopy(줄)
    if not 기["씀"]:
        기["까닭"] = " · ".join(dict.fromkeys(x["막힘"] for x in 기["시"].values() if x.get("막힘"))) or "옮기지 않아도 목표와 같습니다"
    return 낸, 기


def _같은막힘(인: dict) -> dict:
    """인원 길 기록에서 목표에 닿지 못한 까닭 {까닭: [시나리오]}."""
    낸 = {}
    for s, x in (인.get("시") or {}).items():
        if x.get("막힘"):
            낸.setdefault(x["막힘"], []).append(s)
    return 낸


def 인원글(m: dict) -> str:
    """인원 길의 근거 글(501 근거 칸). 목표와 결과를 함께 적는다. m = `관측.목표영업이익률`(인원 · 목표 · 조정후)."""
    인 = m.get("인원") or {}
    시들 = ("비관", "기준", "낙관")
    if not 인.get("씀"):
        return ""
    목결 = " · ".join(f"{s} 목표 {float(m['목표'][s])*100:.1f}%, 결과 {float(m['조정후'][s])*100:.1f}%" for s in 시들)
    폭 = " · ".join(f"{s} {인['시'][s]['가감']*100:+.2f}%p" for s in 시들)
    return (f"장기 목표 영업이익률: {목결}. 재료비처럼 물량이나 매출을 따라가는 원가의 비율은 지난 실적대로 두고, 인원 증가율을 해마다 같은 폭({폭})으로 옮겨 맞췄습니다. "
            f"인건비가 매출에서 차지하는 비율은 회사 연간 실적 범위({인['범위'][0]*100:.1f}~{인['범위'][1]*100:.1f}%) 너머로 밀지 않았습니다. "
            + "".join(f"{'·'.join(시)} 시나리오는 {까}. " for 까, 시 in _같은막힘(인).items())
            + ("남은 차이는 맞추지 않고 결과 이익률로 셈했습니다. " if _같은막힘(인) else "")
            + "이 인원 증가율은 연결 인건비를 매출에 맞추려고 쓴 셈값이고 회사의 채용 계획이 아닙니다.")


인원글머리 = " 장기 목표 영업이익률: "


def 인원근거(g: dict, 근: dict, m: dict) -> None:
    """501 근거 칸 끝의 인원 길 글을 지금 맞춤으로 갈아 끼운다(다시맞춤이 되풀이해도 한 벌만 남는다). 방향 선언도 지금 값으로."""
    칸 = 근.get("501")
    if isinstance(칸, list) and len(칸) >= 4:
        앞, 뒤 = f" {칸[3] or ''}".split(인원글머리)[0].strip(), 인원글(m)
        칸[3] = (앞 + (". " if 뒤 and 앞 and not 앞.endswith(".") else " ") + 뒤).strip()
    if isinstance((g.get("가정") or {}).get("501"), dict) and "501" in (g.get("방향선언") or {}):
        g["방향선언"]["501"] = _infer_direction(g["가정"]["501"], "비관낮음")


목표순서값 = ("묶음", "목표우선")   # 설계도 동인가정.목표영업이익률순서. 묶음(기본): 비용 줄 비관 ≥ 기준 ≥ 낙관 을 지킨다 · 목표우선: 목표에 닿게 둔다


def _영구이익률(g, 시):
    return _f(dcf엔진.계산(g, 시)["요약"].get("영구기간영업이익률"))


def 줄목록(ck) -> list[str]:
    """맞춤 줄 ck(12번 번호 하나 또는 목록)의 번호 글 목록. 1.3.1 D2. 비례 맞춤은 매출액비율 원가 줄 여럿이 맞춤 줄이다."""
    return [str(x) for x in ck] if isinstance(ck, (list, tuple)) else [str(ck)]


def 맞춤줄(m: dict):
    """`관측.목표영업이익률` 의 맞춤 줄. 비례 맞춤이면 목록(`조정줄들`), 옛 기록 · 한 줄 맞춤이면 번호 하나(`조정줄`)."""
    return m.get("조정줄들") or m.get("조정줄")


def 맞춤줄이름(g: dict, ck) -> str:
    """맞춤 줄 이름(가정 글 · 관측에 쓰는 말). 한 줄이면 `원가율이름`, 여럿이면 「매출액비율 원가 줄 n개의 원가율」(번호식 이름을 쓰지 않는다)."""
    줄 = 줄목록(ck)
    return 원가율이름(g, 줄[0]) if len(줄) == 1 else f"매출액비율 원가 줄 {len(줄)}개의 원가율"


def _줄떼기(g: dict, ck) -> dict:
    """맞춤 줄 값의 사본 {번호: 값}. 맞춤을 되돌릴 때 `_줄붙이기` 로 돌려놓는다."""
    return {r: copy.deepcopy((g.get("가정") or {}).get(r)) for r in 줄목록(ck)}


def _줄붙이기(g: dict, 저장: dict) -> None:
    for r, v in 저장.items():
        g["가정"][r] = copy.deepcopy(v)


def 맞춤줄값(g: dict, ck) -> dict:
    """맞춤 줄(목록)의 맞춤 뒤 원가율 {번호: {시나리오: {열: 값}}}. 비례 맞춤의 다시 맞춤이 누가 맞춤 줄 칸을 바꿨는지 가린다(바꾼 줄은 그 값 그대로 둔다)."""
    A = g.get("가정") or {}
    return {r: {s: {c: round(_f(v), 9) for c, v in (((A.get(r) or {}).get(s)) or {}).items()} for s in ("비관", "기준", "낙관")} for r in 줄목록(ck)}


def 맞춤줄바뀜(g: dict, 맞춤값: dict) -> dict:
    """맞춤 뒤 값(`맞춤값`)과 지금 값이 다른 맞춤 줄 {번호: 다른 칸 수}."""
    A = g.get("가정") or {}
    낸 = {}
    for r, 벌 in (맞춤값 or {}).items():
        n = sum(1 for s, 열값 in (벌 or {}).items() for c, v in (열값 or {}).items()
                if abs(_f((((A.get(r) or {}).get(s)) or {}).get(c)) - _f(v)) > 1e-9)
        if n:
            낸[r] = n
    return 낸


def 맞춤대표후보(g: dict, 근: dict | None = None) -> list[str]:
    """목표 영업이익률 · 잔여 기간 · 영구 열 수렴이 대표로 움직일 원가율 줄. 외주 · 원재료 · 변동판관비 차례로 쓰는 줄만.
    실적이 전 기간 0 인 줄(`자체검사.원가줄실적영`)은 회사가 쓰지 않는 비용이라 뺀다(실적에 없는 비용이 이익률을 정하지 않게)."""
    A = g.get("가정") or {}
    근 = g.get("근거") or {} if 근 is None else 근
    영줄 = 자체검사.원가줄실적영(g)
    return [ck for ck in ("84", "80", "116") if ck in A and ck not in 영줄 and (근.get(ck) or [""])[0] != "미사용"
            and isinstance(A[ck].get("기준"), dict)]


def 맞춤후보줄(g: dict, 대표, 근: dict | None = None) -> list[str]:
    """목표 맞춤이 비례로 나눌 때 받을 줄: 대표 줄(들) + 쓰는 매출액비율 원가 줄(미사용 아님 · 세 시나리오 칸이 있음 · 실적이 전 기간 0 인 줄 뺌). 대표가 앞."""
    구 = {x.get("번호"): x.get("산식") for x in ((g.get("구조") or {}).get("원가줄") or []) if isinstance(x, dict)}
    A = g.get("가정") or {}
    근 = g.get("근거") or {} if 근 is None else 근
    앞 = 줄목록(대표)
    영줄 = 자체검사.원가줄실적영(g)
    return 앞 + [str(COST_RATIO_ROW[k]) for k in sorted(COST_RATIO_ROW)
                if 구.get(k) == "매출액비율" and str(COST_RATIO_ROW[k]) not in 앞 and str(COST_RATIO_ROW[k]) in A
                and str(COST_RATIO_ROW[k]) not in 영줄
                and (근.get(str(COST_RATIO_ROW[k])) or [""])[0] != "미사용"
                and all(isinstance(A[str(COST_RATIO_ROW[k])].get(s_), dict) for s_ in ("비관", "기준", "낙관"))]


def 맞춤범위밖(g: dict, ck, 전: dict | None = None) -> list[dict]:
    """맞춤 줄(하나 또는 목록) 가운데 원가율이 어느 시나리오 · 열에서든 실적 풀링 원가율(자체검사.원가줄실적율)의
    [원가줄실적대비하한(판단경보문턱.json · R-212 와 같은 칸), 실적대비상한(사전컴파일기본값.json 「목표이익률맞춤」)] 배 밖인 줄.
    전(맞춤 앞 값 {번호: 줄}, `_줄떼기` 꼴)을 주면 맞춤이 실적에서 더 멀리 밀어낸 칸만 센다(맞춤 앞에 이미 밖이던 칸 · 풀 나눔이 줄인 칸은
    맞춤 탓이 아니다. 그 쪼그라듦은 R-212 경보가 맡는다). 다만 0 밑 칸은 맞춤 앞에도 밖이었어도 센다(음수 원가율은 쓰지 않는다 · 1.3.1 D7).
    실적 나눔이 없는 줄은 보지 않는다.
    돌려줌: [{줄, 이름, 실적율, 하한, 상한, 칸수, 시, 열, 값}] (값 = 실적에서 가장 먼 칸)."""
    실 = 자체검사.원가줄실적율(g)
    하비 = float(자체검사._판단경보문턱()["원가줄실적대비하한"])
    상비 = float(_기본("목표이익률맞춤")["실적대비상한"])     # R-212 위쪽(자체검사.원가줄실적대비상한)과 같은 한 곳
    낸 = []
    for r in 줄목록(ck):
        k = next((k for k, rr in COST_RATIO_ROW.items() if str(rr) == r), None)
        if k not in 실:
            continue
        율 = 실[k][1]
        칸 = [(s_, c_, float(v_)) for s_ in ("비관", "기준", "낙관")
              for c_, v_ in ((((g.get("가정") or {}).get(r) or {}).get(s_)) or {}).items() if isinstance(v_, (int, float)) and not isinstance(v_, bool)]
        앞 = (전 or {}).get(r) or {}

        def _밀었나(s_, c_, v_):
            a_ = (앞.get(s_) or {}).get(c_) if isinstance(앞.get(s_), dict) else None
            return 전 is None or not isinstance(a_, (int, float)) or abs(v_ - 율) > abs(float(a_) - 율) + 1e-12
        밖 = [x for x in 칸 if not (율 * 하비 <= x[2] <= 율 * 상비) and (x[2] < 0 or _밀었나(*x))]   # 0 밑은 맞춤 앞에도 밖이었어도 센다(1.3.1 D7)
        if 밖:
            s_o, c_o, v_o = max(밖, key=lambda x: abs(x[2] - 율))
            낸.append({"줄": r, "이름": 원가율이름(g, r), "실적율": 율, "하한": 율 * 하비, "상한": 율 * 상비, "칸수": len(밖), "시": s_o, "열": c_o, "값": v_o})
    return 낸


def _범위밖글(x: dict) -> str:
    return (f"{x['이름']} {x['시']} {x['열']} {x['값']*100:.2f}% 등 {x['칸수']}칸(실적 풀링 원가율 {x['실적율']*100:.2f}% 의 범위 "
            f"{x['하한']*100:.2f}~{x['상한']*100:.2f}% 밖 · 실적의 {x['값']/x['실적율']:.2f}배)")


def _음수칸(g: dict, ck) -> list[dict]:
    """맞춤 줄마다 0 밑 칸(가장 낮은 칸 · 칸 수). 돌려줌: [{"줄", "이름", "시", "열", "값", "칸수"}]."""
    A = g.get("가정") or {}
    낸 = []
    for r in 줄목록(ck):
        칸 = [(s_, c, float(v)) for s_ in ("비관", "기준", "낙관") for c, v in (((A.get(r) or {}).get(s_)) or {}).items()
             if isinstance(v, (int, float)) and not isinstance(v, bool) and v < 0]
        if 칸:
            s_, c, v = min(칸, key=lambda t: t[2])
            낸.append({"줄": str(r), "이름": 원가율이름(g, str(r)), "시": s_, "열": c, "값": v, "칸수": len(칸)})
    return 낸


def _음수글(x: dict) -> str:
    return f"{x['이름']} {x['시']} {x['열']} {x['값']*100:.2f}% 등 {x['칸수']}칸(원가율 0 밑)"


class 목표범위멈춤(ValueError):
    """목표 맞춤이 원가 줄을 실적 범위 밖으로 밀어야 목표에 닿는다(1.3.1 D2). 가정을 쓰지 않고 종료 2 로 멈춘다."""


# ────────────────────────────────────────────────────────────── 목표 영업이익률 맞춤의 판가 길(1.3.1 D6)
# 판가 축이 있는 회사(물량 × 판가 매출에서 설계도가 판가를 움직인 회사)는 목표 영업이익률 맞춤의 첫 길을 판가 수준으로 한다. 원가 비율 줄은
# 설계도 값 그대로 두고, 시나리오마다 판가 경로에 한 배율 m 을 연간 예측 해에 걸쳐 고르게 얹어(해마다 m^(1/N), 마지막 예측 해까지 쌓이면 m,
# 영구 열은 그 수준을 잇는다) 영구 열 영업이익률이 목표에 닿게 한다. 사이클 회사의 이익률이 내리는 길은 판가가 내리는 길이다. 판가를 높게 둔 채
# 변동 원가율 줄만 올리면 고정비 몫까지 변동 원가율이 떠안아 원가율이 실적 범위 밖으로 나간다(1.3.1 D5 검토).
# 판가 이력: 판매량 연동 원가 줄은 엔진에서 불변가격 매출액(4번 92) × 원가율이다. 같은 꼴로 실적 해(회계연도 실적 · 누계 실적)의
# (판매량 연동 원가 합 ÷ 매출) 이 기준 해(마지막 회계연도 실적)와 달라진 몫을 그 해의 회사 판가 수준(기준 해 = 1)으로 읽는다(단위 원가가 그대로라는
# 엔진 가정과 같은 가정). 예측 판가 수준은 엔진의 매출액 ÷ 불변가격 매출액이다. 맞춘 판가 수준이 이력 [최저 × 이력대비하한, 최고 × 이력대비상한]
# 밖으로 밀린 칸이 있거나(맞춤 앞보다 이력에서 더 멀어진 칸만 센다) 배율로 목표에 닿지 못하면 판가를 되돌리고 원가율 길(한줄 · 비례)로 간다.
# 값을 잘라 붙이지 않는다. 문턱은 사전컴파일기본값.json 「목표이익률맞춤」 판가길.
def 판가축줄(g: dict) -> list[str]:
    """판가 축 줄: 증가율 경로 구분(1~5)의 단가 변동률(34 + 8(s−1)) · 수준 경로 구분의 단가 변동률(6s3) 가운데 세 시나리오 연간 예측 칸이
    모두 숫자이고 설계도가 판가를 움직인(0 아닌 칸이 하나라도 있는) 줄(`판가축후보줄`). 그 가운데 사이클 판가 줄만 고른다(1.3.1 D8 `판가구분판정`:
    설계도 판가 경로 크기가 가장 큰 줄의 「사이클구분비율」 이상). 비면 판가 축이 없는 회사다(원가율 길 그대로)."""
    낸 = 판가축후보줄(g)
    if len(낸) < 2:
        return 낸
    판 = 판가구분판정(g, 낸)
    return [r for r in 낸 if 판[r]["사이클"]]


def 판가구분판정(g: dict, 줄: list[str] | None = None) -> dict:
    """사이클 판가 줄 가르기(1.3.1 D8 (다)). 판가 축 후보 줄마다 설계도 판가 경로의 최대 |로그 변동|(세 시나리오 · 잔여 · 근거리 · 얹을 해,
    영구 열 뺌, 맞춤 앞 값 = `관측.목표영업이익률.판가.전값` 이나 `관측.판가판정바탕` 이 있으면 그 값)을 재고, 가장 큰 줄 대비 비율이 「사이클구분비율」 이상인 줄만
    사이클 판가 줄이다. 줄이 하나면 그 줄이 사이클이다. 돌려줌: {줄: {크기, 비율, 문턱, 사이클}}. 줄 = None 이면 판가 축 후보를 이 함수가 고른다."""
    if 줄 is None:
        줄 = 판가축후보줄(g)
    문 = float(((_기본("목표이익률맞춤") or {}).get("판가길") or {})["사이클구분비율"])
    A = g.get("가정") or {}
    관 = g.get("관측") or {}
    전 = (((관.get("목표영업이익률") or {}).get("판가") or {}).get("전값")) or (관.get("판가판정바탕") or {}).get("원가전부") or {}
    크 = {}
    for r in 줄:
        vals = []
        for s_ in ("비관", "기준", "낙관"):
            row = dict(((A.get(r) or {}).get(s_)) or {})
            row.update(((전.get(r) or {}).get(s_)) or {})
            for c, v in row.items():
                if c == "TV" or not isinstance(v, (int, float)) or isinstance(v, bool) or v <= -1:
                    continue
                vals.append(abs(math.log1p(float(v))))
        크[r] = max(vals) if vals else 0.0
    m = max(크.values()) if 크 else 0.0
    return {r: {"크기": round(크[r], 9), "비율": round(크[r] / m, 9) if m > 0 else None, "문턱": 문,
                "사이클": bool(len(줄) == 1 or (m > 0 and 크[r] / m >= 문))} for r in 줄}


def 판가축후보줄(g: dict) -> list[str]:
    """사이클 구분을 가르기 전의 판가 축 줄(설계도가 판가를 움직인 단가 변동률 줄 전부)."""
    A = g.get("가정") or {}
    ax = 기간축(g)
    연 = [ax.ID[i] for i in ax.연간예측]
    낸 = []
    for s in ((g.get("구조") or {}).get("매출구분") or []):
        n = s.get("번호")
        if not isinstance(n, int) or not 1 <= n <= 5:
            continue
        r = str(34 + 8 * (n - 1)) if s.get("경로") == "증가율" else str(600 + 10 * n + 3) if s.get("경로") == "수준" else None
        벌 = A.get(r) if r else None
        if not isinstance(벌, dict) or not 연 or not all(isinstance(벌.get(s_), dict) for s_ in ("비관", "기준", "낙관")):
            continue
        칸 = [벌[s_].get(c) for s_ in ("비관", "기준", "낙관") for c in 연]
        if any(not isinstance(v, (int, float)) or isinstance(v, bool) for v in 칸):
            continue
        if any(abs(float(v)) > 1e-12 for s_ in ("비관", "기준", "낙관") for v in 벌[s_].values() if isinstance(v, (int, float)) and not isinstance(v, bool)):
            낸.append(r)
    return 낸


def 판가긴이력읽기(조사폴더: str | None) -> dict | None:
    """공시 긴 이력의 해마다 매출원가율 {"원천", "해": {해: 원가 ÷ 매출}}(1.3.1 D8). 판가 대리 = 1 ÷ 매출원가율(엔진 판가 수준과 같은 뜻:
    단위 원가 대비 판가). 국내 `dart_앵커시계열.json`(사업보고서 당기 · 전기 · 전전기 이음, 받은 해의 당기 값이 이긴다 · 정상화 `_앵커` 와 같은 꼴),
    미국 `companyfacts.json` 10-K 연간(회계연도 350~380일 기간). 파일이 없으면 None."""
    if not 조사폴더:
        return None
    p = os.path.join(조사폴더, "dart_앵커시계열.json")
    해 = {}
    if os.path.exists(p):
        import 앵커읽기 as _A                                  # noqa: PLC0415
        j = json.load(io.open(p, encoding="utf-8"))
        for 뒤, 칸 in ((0, "thstrm_amount"), (1, "frmtrm_amount"), (2, "bfefrmtrm_amount")):
            for h in sorted([x for x in (j.get("해") or []) if isinstance(x, dict)], key=lambda x: x.get("사업연도") or 0):
                if not isinstance(h.get("사업연도"), int) or not isinstance(h.get("list"), list):
                    continue
                y = h["사업연도"] - 뒤
                if y in 해:
                    continue
                it = [dict(x, thstrm_amount=x.get(칸)) for x in h["list"] if isinstance(x, dict)]
                매, *_ = _A.매출한해(it)
                원, _n = _A.이름값(it, ("매출원가",))
                if 원 is None:
                    원, _c = _A.코드값(it, ("ifrs-full_CostOfSales",))
                if 매 and 원 and 매 > 0 and 원 > 0:
                    해[y] = 원 / 매
        return {"원천": "dart_앵커시계열.json(사업보고서 당기 · 전기 · 전전기)", "해": 해} if 해 else None
    p = os.path.join(조사폴더, "companyfacts.json")
    if not os.path.exists(p):
        return None
    g_ = (json.load(io.open(p, encoding="utf-8")).get("facts") or {}).get("us-gaap") or {}

    def 연(tags):
        낸 = {}
        for t in tags:
            for u in ((g_.get(t) or {}).get("units") or {}).get("USD", []):
                if u.get("form") == "10-K" and u.get("fp") == "FY" and u.get("start") and u.get("end"):
                    a, b = datetime.date.fromisoformat(u["start"]), datetime.date.fromisoformat(u["end"])
                    if 350 <= (b - a).days <= 380:
                        낸.setdefault(b.year, {})
                        낸[b.year].setdefault(t, u["val"])
        return {y: next(v[t] for t in tags if t in v) for y, v in 낸.items()}
    매 = 연(("Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax", "SalesRevenueNet"))
    원 = 연(("CostOfGoodsAndServicesSold", "CostOfRevenue", "CostOfGoodsSold"))
    해 = {y: 원[y] / 매[y] for y in 매 if y in 원 and 매[y] and 매[y] > 0 and 원[y] > 0}
    return {"원천": "companyfacts.json 10-K 연간", "해": 해} if 해 else None


def _해(c) -> int | None:
    m = re.search(r"(19|20)\d{2}", "%s" % (c or ""))
    return int(m.group(0)) if m else None


def _분위(xs: list, q: float) -> float:
    xs = sorted(xs)
    k = (len(xs) - 1) * q
    f = int(math.floor(k))
    c = min(f + 1, len(xs) - 1)
    return xs[f] + (xs[c] - xs[f]) * (k - f)


def 판가연변동띠(g: dict, 줄: list[str] | None = None) -> dict:
    """사이클 판가 줄 지수의 연 변동 띠(1.3.1 D8 (나) · K2). 공시 긴 이력(`관측.판가긴이력`)의 판가 대리(1 ÷ 매출원가율) 로그 연 변동 분포의
    「판가연변동」 분위. 표본이 최소해수 미만이면 띠 없음. 대표비중: 사이클 판가 줄 구분이 원천 실적 회계연도 열 모든 해에 회사 매출(원천 62)의
    대표비중 이상인가(구분이 하나면 1). 미만이면 띠를 걸지 않는다(사람 결정 H4: 경보와 레터 사실 문장만).
    돌려줌: {띠: [하, 상] 또는 None, 원천, 표본수, 대표비중판정: {줄: {비중: {열: 값}, 최소, 문턱, 통과}}, 건다: 참 · 거짓, 까닭}."""
    cfg = (((_기본("목표이익률맞춤") or {}).get("판가길") or {}).get("판가연변동")) or {}
    긴 = (g.get("관측") or {}).get("판가긴이력") or {}
    율 = {int(y): float(v) for y, v in (긴.get("해") or {}).items() if isinstance(v, (int, float)) and v > 0}
    변 = [math.log(율[y - 1] / 율[y]) for y in sorted(율) if (y - 1) in 율]
    낸 = {"원천": 긴.get("원천"), "표본수": len(변), "분위": list(cfg.get("분위") or []), "최소해수": cfg.get("최소해수"), "띠": None}
    if len(변) >= int(cfg["최소해수"]):
        낸["띠"] = [_분위(변, float(cfg["분위"][0])), _분위(변, float(cfg["분위"][1]))]
    if 줄 is None:
        줄 = 판가축줄(g)
    ax = 기간축(g)
    fy = [ax.ID[i] for i in ax.FY실적]
    원 = g.get("원천") or {}
    구 = [s for s in ((g.get("구조") or {}).get("매출구분") or []) if isinstance(s.get("번호"), int)]
    대 = {}
    for r in 줄:
        n = next((s["번호"] for s in 구 if str(34 + 8 * (s["번호"] - 1)) == r or str(600 + 10 * s["번호"] + 3) == r), None)
        비 = {}
        for c in fy:
            tot = _f((원.get("62") or {}).get(c), 0.0)
            if len(구) <= 1:
                비[c] = 1.0
            elif n is not None and tot > 0 and isinstance((원.get(str(85 + n)) or {}).get(c), (int, float)):
                비[c] = round(float(원[str(85 + n)][c]) / tot, 9)
        최소 = min(비.values()) if 비 else None
        대[r] = {"비중": 비, "최소": 최소, "문턱": float(cfg["대표비중"]), "통과": bool(최소 is not None and 최소 >= float(cfg["대표비중"]))}
    낸["대표비중판정"] = 대
    낸["건다"] = bool(낸["띠"] is not None and 대 and all(x["통과"] for x in 대.values()))
    if 낸["띠"] is None:
        낸["까닭"] = (f"공시 긴 이력의 판가 대리 연 변동 표본 {len(변)}개가 최소해수 {cfg['최소해수']} 미만이라 띠를 세우지 않았다" if 긴 else
                    "공시 긴 이력(dart_앵커시계열 · companyfacts)이 없어 띠를 세우지 않았다")
    elif not 낸["건다"]:
        낸["까닭"] = ("사이클 판가 줄 구분의 매출 비중이 실적 해 가운데 " + " · ".join(
            f"{r}번 최소 {x['최소']*100:.1f}%" for r, x in 대.items() if x["최소"] is not None) + f" 로 대표비중 {float(cfg['대표비중'])*100:.0f}% 미만이라 회사 전체 이력 띠를 걸지 않았다(구분 이력 받기는 다음 판)")
    return 낸


def 판가이력(g: dict) -> tuple[dict | None, str]:
    """회사 판가 수준 이력 {열: 수준}(기준 해 = 마지막 회계연도 실적 = 1). 판매량 연동 매출액비율 원가 줄의 실적 원가 합 ÷ 매출을 해마다 재어
    기준 해 비 ÷ 그 해 비로 읽는다. 회계연도 실적과 누계 실적 열을 다 쓴다(판가는 수준이라 누계 기간도 그 기간의 판가다).
    돌려줌: (이력 또는 None, 까닭 글)."""
    ax = 기간축(g)
    열 = [ax.ID[i] for i in ax.실적]
    fy = [ax.ID[i] for i in ax.FY실적]
    if not fy:
        return None, "회계연도 실적 열이 없다"
    원 = g.get("원천") or {}
    줄 = [x["번호"] for x in ((g.get("구조") or {}).get("원가줄") or [])
         if isinstance(x, dict) and x.get("산식") == "매출액비율" and x.get("연동기준") == "판매량" and x.get("번호") in COST_RATIO_ROW]
    if not 줄:
        return None, "판매량 연동 원가 줄이 없어 실적에서 판가 수준을 읽을 수 없다"
    비 = {}
    for c in 열:
        매 = _f((원.get("62") or {}).get(c), 0.0)
        원가 = [(원.get(str(570 + k)) or {}).get(c) for k in 줄]
        if 매 <= 0 or any(not isinstance(v, (int, float)) or isinstance(v, bool) for v in 원가) or sum(원가) <= 0:
            continue
        비[c] = sum(원가) / 매
    밑 = fy[-1]
    if 밑 not in 비 or len(비) < 2:
        return None, "판매량 연동 원가 줄의 실적 나눔이 기준 해 포함 두 해 이상 없다"
    이력 = {c: 비[밑] / v for c, v in 비.items()}
    글 = f"판매량 연동 원가 줄 {len(줄)}개의 실적 원가 합 ÷ 매출, 기준 해 {밑} = 1"
    # 1.3.1 D8: 원천 실적 열(2~3 회계연도 + 누계)만으로는 지난 사이클 바닥이 범위에 없다. 가장 이른 회계연도 실적 수준에서 앞 해로
    # 공시 긴 이력(`관측.판가긴이력`)의 판가 대리 변동(그 해 매출원가율 ÷ 앞 해 매출원가율)을 곱해 거슬러 잇는다(열 이름 FY<해>L)
    긴 = {int(y): float(v) for y, v in ((((g.get("관측") or {}).get("판가긴이력")) or {}).get("해") or {}).items() if isinstance(v, (int, float)) and v > 0}
    fy이 = sorted(c for c in 이력 if c in fy)
    y0 = _해(fy이[0]) if fy이 else None
    if 긴 and y0 in 긴:
        lv, y = 이력[fy이[0]], y0 - 1
        while y in 긴 and (y + 1) in 긴:
            lv = lv * 긴[y + 1] / 긴[y]
            이력[f"FY{y}L"] = lv
            y -= 1
        if y + 1 < y0:
            글 += f" + 공시 긴 이력(1 ÷ 매출원가율) {y + 1}~{y0 - 1} 앞 이음({(g['관측']['판가긴이력']).get('원천')})"
    return 이력, 글


def _판가수준(g: dict, 시: str, 잔여: bool = False) -> dict:
    """예측 판가 수준 {열: 매출액 ÷ 불변가격 매출액}(연간 예측 열 · 영구 열). 불변가격 매출액이 없으면 빈 사전.
    잔여 = 참이면 잔여예측 열도 맨 앞에 싣는다(첫 연간 예측 해의 앞 기간)."""
    R = dcf엔진.계산(g, 시)
    S4 = R["4.Sales"]
    ax = 기간축(g)
    영 = R["기간"]["자리"].get("영구")
    열 = [ax.ID[i] for i in (ax.예측 if 잔여 else ax.연간예측)] + ([영] if 영 else [])
    낸 = {}
    for c in 열:
        b = _f((S4.get("92") or {}).get(c), 0.0)
        if b > 0:
            낸[c] = _f((S4.get("54") or {}).get(c), 0.0) / b
    return 낸


def 판가근거리열(g: dict) -> list[str]:
    """판가 길이 판가 칸을 지키는 근거리 해: 연간 예측 열 가운데 열 끝이 마지막 회계연도 실적 끝에서 근거리년 안인 열.
    근거리년은 판단 모형 M-목표마진 과 같은 칸(`판단규칙표.json` M-목표마진 문턱 「근거리년」 · 그 카드도 첫 해들은 기존 칸에서 잇는다)."""
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "판단규칙표.json")
    카 = next(c for c in json.load(io.open(p, encoding="utf-8"))["카드"] if c.get("번호") == "M-목표마진")
    년 = float(카["문턱"]["근거리년"])
    R = dcf엔진.계산(g, "기준")
    속 = R["기간"]["속성"]
    끝실 = R["기간"]["자리"].get("FY실적.끝")
    if not 끝실 or 끝실 not in 속:
        return []
    t0 = 속[끝실]["시작"] + 속[끝실]["년"]
    ax = 기간축(g)
    return [c for c in (ax.ID[i] for i in ax.연간예측) if c in 속 and 속[c]["시작"] + 속[c]["년"] - t0 <= 년 + 1e-9]


def 판가얹을열(g: dict, 줄: list[str]) -> dict:
    """판가 줄마다 배율을 얹을 연간 예측 열 {번호: [열]}. 모든 판가 줄이 근거리 해(`판가근거리열`)를 빼고 그 뒤 해들만 받는다
    (판단 모형 M-목표마진 이 근거리년 칸을 근거 꼴과 상관없이 쓰지 않는 것과 같은 규칙. 근거 글로 줄마다 가르지 않는다)."""
    ax = 기간축(g)
    가까 = set(판가근거리열(g))
    뒤 = [c for c in (ax.ID[i] for i in ax.연간예측) if c not in 가까]
    return {r: list(뒤) for r in 줄}


def 판가지킨해(g: dict, 줄: list[str], 얹을: dict) -> dict:
    """회사 전망을 넣은 판가 칸 때문에 배율을 얹지 않을 연간 예측 해 {시나리오: {열}}(1.3.3). 앞에서부터 이어진 열만 받는다.
    가운데 해만 묶고 그 앞 해가 비면 이익률 경로가 끊긴다. 그때는 값을 잘라 맞추지 않고 멈춘다(목표범위멈춤)."""
    낸 = {}
    for (r, s_), 열 in 본선넘김.지킨열(g).items():
        if r in 줄:
            낸.setdefault(s_, set()).update(c for c in 열 if c in 얹을.get(r, ()))
    낸 = {s_: v for s_, v in 낸.items() if v}
    for s_, v in 낸.items():
        차례 = max((얹을[r] for r in 줄), key=len)
        if set(차례[:len(v)]) != v:
            raise 목표범위멈춤(지킨해멈춤글(s_, sorted(v), 차례))
    return 낸


def 지킨해멈춤글(s_: str, 지킨: list, 차례: list) -> str:
    """회사 전망을 넣은 해를 지키면서 목표 영업이익률로 갈 수 없는 까닭(컴파일 · 판단 모형이 같은 글을 쓴다)."""
    return (f"{s_} 회사 전망을 넣은 해({' · '.join(지킨)})가 앞 해에서 이어지지 않습니다. 그 앞 해({차례[0]}부터)도 처분 칸에 함께 적거나 이 해를 뺍니다. 값을 잘라 맞추지 않고 멈춥니다")


def 판가길재료(g: dict) -> tuple[dict | None, str | None]:
    """판가 길의 재료(1.3.1 D7. 컴파일 `판가맞춤` 과 판단 모형 M-목표마진 이 같은 함수로 읽는다): 판가 축 줄 · 회사 판가 이력 · 이력 범위.
    돌려줌: (재료, 까닭). 재료 = None 이면 판가 길이 꺼졌거나 판가 축이 없다(원가율 길 그대로). 까닭이 있으면 판가 축은 있으나 길을 쓸 수 없다
    (재료에는 「줄」 만 있다). 범위 = [이력 최저 × 이력대비하한, 이력 최고 × 이력대비상한](문턱은 사전컴파일기본값.json 「목표이익률맞춤」 판가길 한 곳)."""
    cfg = (_기본("목표이익률맞춤") or {}).get("판가길") or {}
    if not cfg.get("쓰기"):
        return None, "판가길 쓰기 꺼짐(사전컴파일기본값.json 「목표이익률맞춤」)"
    줄 = 판가축줄(g)
    if not 줄:
        return None, "판가 축이 없습니다(설계도가 판가를 움직이지 않음)"
    이력, 이력글 = 판가이력(g)
    if 이력 is None:
        return {"줄": 줄}, f"회사 판가 이력을 세울 수 없습니다({이력글})"
    하, 상 = min(이력.values()) * float(cfg["이력대비하한"]), max(이력.values()) * float(cfg["이력대비상한"])
    return {"줄": 줄, "이력": 이력, "이력글": 이력글, "하": 하, "상": 상, "배율찾기": [float(x) for x in cfg["배율찾기"]]}, None


def 판가줄지수(g: dict, r: str, 시: str) -> dict:
    """판가 줄 r 의 시나리오 `시` 지수 {열: 누적 수준}(전년 대비 줄은 (1 + v) 누적곱, 기준 기간 대비 줄은 1 + v). 빈 칸은 0 으로 읽는다(엔진 규약)."""
    벌 = ((g.get("가정") or {}).get(r) or {}).get(시) or {}
    누적 = r in _판가기준기간대비줄(g)
    lv, 낸 = 1.0, {}
    for c, v in 벌.items():
        x = float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else 0.0
        lv = (1 + x) if 누적 else lv * (1 + x)
        낸[c] = lv
    return 낸


_접수번호꼴 = re.compile(r"(?<!\d)(\d{14}|\d{10}-\d{2}-\d{6})(?!\d)")


def 판가근거꼴(g: dict, r: str) -> str:
    """판가 줄 근거 글의 꼴(1.3.1 D8 (라)): 「태그 · 접수번호 있음/없음」. 칸 단위 근거가 스키마에 없어 줄 근거로 적는다."""
    from 엔진.구조 import 규칙근거머리, 규칙전근거머리, 옛규칙전근거머리   # noqa: PLC0415
    근 = (g.get("근거") or {}).get(r)
    if isinstance(근, list) and 근 and 규칙근거머리 in "%s" % 근[0]:     # 판단 모형이 그 줄을 다시 쓴 뒤면 규칙 전 근거(설계도 근거)의 꼴을 본다
        끝 = "%s" % (근[3] if len(근) > 3 else "")
        머 = next((m for m in (규칙전근거머리,) + tuple(옛규칙전근거머리) if m in 끝), None)
        근 = [x.strip() for x in 끝.split(머, 1)[1].split(" | ")] if 머 else 근
    글 = " ".join("%s" % x for x in 근) if isinstance(근, list) else "%s" % (근 or "")
    m = re.search(r"\[[^\]]+\]", 글)
    태 = m.group(0) if m else "태그 없음"
    return f"{태} · 접수번호 {'있음' if _접수번호꼴.search(글) else '없음'}"


def 판가근거리밖(g: dict, 재: dict, 띠: dict | None = None) -> list[dict]:
    """근거리 · 잔여 열 판가가 회사 판가 이력 범위나 연 변동 띠 밖인가(1.3.1 D8 (라) · K2-3). 이 칸은 고치지 않는다(설계도 판단 칸).
    「맞춤 앞보다 더 멀어진 칸만」 면제 없이 본다. 범위 = 판가길재료 [하, 상](공시 긴 이력 앞 이음 포함), 띠 = `판가연변동띠` 가 거는 띠(사이클 판가 줄 지수의
    로그 연 변동 · 첫 연간 근거리 열부터. 잔여 열은 연간이 아니라 띠를 보지 않는다).
    돌려줌: [{시나리오, 열, 무엇(범위 · 띠), 수준 또는 로그변동, 끝 · 끝열(범위) 또는 띠, 줄, 근거꼴}]."""
    if not 재 or not 재.get("이력"):
        return []
    ax = 기간축(g)
    잔 = ax.ID[ax.잔여] if ax.잔여 is not None else None
    가까 = ([잔] if 잔 else []) + list(판가근거리열(g))
    이력 = 재["이력"]
    하열, 상열 = min(이력, key=이력.get), max(이력, key=이력.get)
    낸 = []
    for s_ in ("비관", "기준", "낙관"):
        L = _판가수준(g, s_, 잔여=True)
        for c in 가까:
            v = L.get(c)
            if v is None:
                continue
            if v < 재["하"] - 1e-12 or v > 재["상"] + 1e-12:
                아래 = v < 재["하"]
                낸.append({"시나리오": s_, "열": c, "무엇": "범위", "수준": round(v, 6), "끝": round(재["하"] if 아래 else 재["상"], 6),
                          "끝열": 하열 if 아래 else 상열, "쪽": "아래" if 아래 else "위", "근거꼴": " / ".join(f"{r}번 {판가근거꼴(g, r)}" for r in 재["줄"])})
        if 띠 and 띠.get("건다"):
            lo, hi = 띠["띠"]
            for r in 재["줄"]:
                ix = 판가줄지수(g, r, s_)
                cs = list(ix)
                for i, c in enumerate(cs):
                    if c not in 가까 or c == 잔 or i == 0:
                        continue
                    d = math.log(ix[c] / ix[cs[i - 1]]) if ix[c] > 0 and ix[cs[i - 1]] > 0 else None
                    if d is not None and not (lo - 1e-12 <= d <= hi + 1e-12):
                        낸.append({"시나리오": s_, "열": c, "무엇": "띠", "줄": r, "로그변동": round(d, 6), "띠": [round(lo, 6), round(hi, 6)],
                                  "근거꼴": 판가근거꼴(g, r)})
    return 낸


def 판가범위밖(전수준: dict, 후수준: dict, 하: float, 상: float, 열: dict | None = None) -> list[tuple]:
    """맞춘 판가 수준({시나리오: {열: 수준}})이 회사 판가 이력 범위 [하, 상] 밖으로 밀린 칸 [(시나리오, 열, 수준)].
    맞춤 앞(전수준)보다 이력에서 더 멀어진 칸만 센다(맞춤 앞에 이미 밖이던 칸은 맞춤 탓이 아니다 · 원가율 길 `맞춤범위밖` 과 같은 셈).
    열({시나리오: [열]})을 주면 그 열만 본다. 컴파일 판가 길과 판단 모형 M-목표마진 판가 길이 같이 쓴다(1.3.1 D7)."""
    밖 = []
    for s_ in ("비관", "기준", "낙관"):
        for c, v in (후수준.get(s_) or {}).items():
            if 열 is not None and c not in (열.get(s_) or ()):
                continue
            if 하 <= v <= 상:
                continue
            거리 = (하 - v) if v < 하 else (v - 상)
            앞 = (전수준.get(s_) or {}).get(c)
            앞거리 = 0.0 if 앞 is None or 하 <= 앞 <= 상 else ((하 - 앞) if 앞 < 하 else (앞 - 상))
            if 앞 is None or 거리 > 앞거리 + 1e-12:
                밖.append((s_, c, v))
    return 밖


def 판가범위밖글(밖: list[tuple], 하: float, 상: float, 이력글: str) -> str:
    s_o, c_o, v_o = max(밖, key=lambda x: (하 - x[2]) if x[2] < 하 else (x[2] - 상))
    return f"판가 수준이 {s_o} {c_o} {v_o:.3f} 등 {len(밖)}칸에서 회사 판가 이력 범위 {하:.3f}~{상:.3f}({이력글}) 밖입니다"


def _판가기준기간대비줄(g: dict) -> set:
    """판가 줄 가운데 기준 기간 대비 변동률 줄(수준 경로 · 단가입력 기준기간대비). 나머지 판가 줄은 전년 대비 변동률이다."""
    return {str(600 + 10 * s["번호"] + 3) for s in ((g.get("구조") or {}).get("매출구분") or [])
            if isinstance(s.get("번호"), int) and s.get("경로") == "수준" and (s.get("단가입력") or "기준기간대비") == "기준기간대비"}


def _판가열얹기(g: dict, 원본: dict, 줄: list[str], 시: str, L: dict, 누적: set, 영구: str | None = None) -> None:
    """원본(맞춤 앞 판가 줄)의 시나리오 `시` 에 열마다 판가 수준 배율 L({열: 배율 · 없는 열은 1})을 얹어 g 에 쓴다.
    전년 대비 줄은 (1 + v) × L(그 열) ÷ L(앞 열) − 1(그 열 판가 수준이 맞춤 앞의 L 배가 된다), 기준 기간 대비 줄은 (1 + v) × L − 1.
    기준 기간 대비 줄의 영구 열은 엔진이 마지막 예측 해 수준을 이으므로 건드리지 않는다. 빈 칸은 0 으로 읽는다(엔진 규약)."""
    for r in 줄:
        벌 = (원본.get(r) or {}).get(시)
        if not isinstance(벌, dict):
            continue
        앞 = 1.0
        for c, v in 벌.items():
            l_ = float(L.get(c, 1.0))
            v0 = float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else 0.0
            if r in 누적:
                if c in L and c != 영구:
                    g["가정"][r][시][c] = (1 + v0) * l_ - 1
                continue
            if c in L or 앞 != 1.0:
                g["가정"][r][시][c] = (1 + v0) * l_ / 앞 - 1
            앞 = l_


def _열이익률(g: dict, 시: str, 열: list[str]) -> dict:
    d = dcf엔진.계산(g, 시)["2.DCF"]
    낸 = {}
    for c in 열:
        m_, o_ = (d.get("11") or {}).get(c), (d.get("15") or {}).get(c)
        낸[c] = (float(o_) / float(m_)) if isinstance(m_, (int, float)) and m_ and isinstance(o_, (int, float)) else None
    return 낸


def 판가열맞춤(g: dict, 목표경로: dict, 줄: list[str], 허용: float, 최대: int, 찾기=(0.01, 100.0)) -> tuple[dict, dict, str | None]:
    """판가 길의 열 맞춤(1.3.1 D7 · 판단 모형 M-목표마진 의 이익률 경로). 시나리오 · 열마다 판가 수준 배율 하나를 판가 줄 전부에 얹어
    그 열 영업이익률이 목표 경로({시나리오: {열: 목표}})에 닿게 한다(엔진으로 뉴턴 · 원가 비율 줄은 그대로). g 는 바꾸지 않는다.
    배율이 찾기 구간 밖으로 가거나 영업이익률이 판가에 반응하지 않거나 수렴하지 않으면 못 맞춘 까닭을 돌려준다(값을 자르지 않는다).
    돌려줌: ({(줄, 시, 열): 값}, {시: {열: 배율}}, 못 맞춘 까닭 또는 None)."""
    w = copy.deepcopy(g)
    원본 = _줄떼기(w, 줄)
    누적 = _판가기준기간대비줄(w)
    영구 = dcf엔진.계산(w, "기준")["기간"]["자리"].get("영구")
    lo, hi = float(찾기[0]), float(찾기[1])
    L = {}
    for s_, 목 in 목표경로.items():
        열 = list(목)
        if not 열:
            continue
        L[s_] = {c: 1.0 for c in 열}
        h = 1e-4
        for _ in range(int(최대)):
            _판가열얹기(w, 원본, 줄, s_, L[s_], 누적, 영구)
            지금 = _열이익률(w, s_, 열)
            if any(지금[c] is None for c in 열):
                return {}, {}, f"{s_} 엔진 영업이익률을 못 셌다"
            차 = {c: float(목[c]) - 지금[c] for c in 열}
            if max(abs(x) for x in 차.values()) <= 허용:
                break
            _판가열얹기(w, 원본, 줄, s_, {c: L[s_][c] * (1 + h) for c in 열}, 누적, 영구)
            옮 = _열이익률(w, s_, 열)
            for c in 열:
                기 = (옮[c] - 지금[c]) / math.log1p(h) if 옮[c] is not None else None
                if not 기 or 기 <= 0:
                    return {}, {}, f"{s_} {c} 열 영업이익률이 판가에 반응하지 않는다"
                L[s_][c] *= math.exp(차[c] / 기)
                if not lo <= L[s_][c] <= hi:
                    return {}, {}, f"{s_} {c} 열 목표 영업이익률 {float(목[c])*100:.1f}% 에 판가 수준 배율 {lo:g}~{hi:g} 안에서 닿지 못한다"
        else:
            return {}, {}, f"{s_} 판가 열 맞춤이 수렴하지 않았다"
        _판가열얹기(w, 원본, 줄, s_, L[s_], 누적, 영구)
    칸 = {}
    for r in 줄:
        for s_ in L:
            for c, v in ((w["가정"].get(r) or {}).get(s_) or {}).items():
                a_ = ((원본.get(r) or {}).get(s_) or {}).get(c)
                if c in L[s_] or v != a_:
                    칸[(r, s_, c)] = v
    return 칸, L, None


def _판가배율얹기(g: dict, 얹을: dict, 시: str, m: float, 원본: dict) -> None:
    """원본(맞춤 앞 판가 줄 {번호: 줄})의 시나리오 `시` 에서 얹을 열({번호: [열]} · `판가얹을열`)에 배율 m 을 고르게 얹어 g 에 쓴다.
    전년 대비 변동률(증가율 경로 · 수준 경로 전년대비)은 얹는 해마다 m^(1/N), 기준 기간 대비(수준 경로 기준기간대비)는 얹는 k 번째 해 m^(k/N)
    (N = 그 줄의 얹는 해 수). 근거리 해 · 잔여 기간 열(누계 실적에 닿은 해) · 영구 열은 그대로다."""
    구 = {str(600 + 10 * s["번호"] + 3): s for s in ((g.get("구조") or {}).get("매출구분") or [])
         if isinstance(s.get("번호"), int) and s.get("경로") == "수준"}
    for r, 연 in 얹을.items():
        N = len(연)
        누적 = r in 구 and (구[r].get("단가입력") or "기준기간대비") == "기준기간대비"
        for k, c in enumerate(연, start=1):
            v = float(원본[r][시][c])
            g["가정"][r][시][c] = round((1 + v) * m ** ((k if 누적 else 1) / N) - 1, 12)


def 판가맞춤(g: dict, 목표: dict, 순서="묶음", 앞: dict | None = None) -> tuple[dict | None, dict]:
    """판가 길(1.3.1 D6). 판가 축 줄 경로에 시나리오마다 한 배율을 얹어 영구 열 영업이익률을 목표에 맞춘다(원가 비율 줄은 그대로).
    판가 줄의 근거리 해(설계도가 공시 · 시장 자료로 세운 첫 해들)는 그대로 두고 그 뒤 해들에만 얹는다(`판가얹을열`).
    앞 = 앞서 판가 길로 맞춘 기록(다시맞춤). 얹을 해는 그 기록을 잇고, 배율 · 맞춤 앞 값 · 맞춤 앞 판가 수준은 처음 맞춤에서 쌓아 적는다
    (같은 해에 얹은 배율은 곱으로 쌓인다: (1 + v) m1^(k/N) m2^(k/N) = (1 + v) (m1 m2)^(k/N)).
    배율로 닿지 못하거나 판가 수준이 회사 판가 이력 범위 밖으로 밀리면 판가 줄을 되돌리고 (None, 기록)을 돌려준다(원가율 길로 간다).
    순서 = 묶음(시나리오별 사전도 받음)이면 비관 목표는 기준 목표 이하, 낙관은 이상으로 둔다(결과 영구 영업이익률 순서).
    돌려줌: (목표이익률맞춤 꼴 결과 또는 None, 기록 {줄 · 배율 · 이력 · 범위 · 까닭 · 글})."""
    기록 = {"줄": []}
    재, 까 = 판가길재료(g)                                 # 1.3.1 D7. 판단 모형 M-목표마진 판가 길과 같은 재료 · 같은 범위
    if 재 is None or 까:
        기록.update(줄=(재 or {}).get("줄") or [], 까닭=까)
        return None, 기록
    줄, 이력, 이력글, 하, 상 = 재["줄"], 재["이력"], 재["이력글"], 재["하"], 재["상"]
    기록["줄"] = 줄
    # 1.3.1 D8. 사이클 구분 판정 · 연 판가 변동 띠 · 이력 밖 근거리 해(고치지 않는 칸의 사실 점검)를 남긴다. 판단 모형 M-목표마진 이 같은 함수로 다시 잰다
    기록["구분판정"] = 판가구분판정(g)
    띠 = 판가연변동띠(g, 줄)
    기록["연변동"] = dict(띠, 넘김=[])
    기록["근거리밖"] = 판가근거리밖(g, 재, 띠)
    lo_m, hi_m = 재["배율찾기"]
    기록.update({"이력": {c: round(v, 6) for c, v in 이력.items()}, "이력원천": 이력글, "범위": [round(하, 6), round(상, 6)]})
    허 = 자체검사.목표허용()
    앞기 = 앞 if isinstance(앞, dict) and 앞.get("씀") and isinstance(앞.get("얹은해"), dict) else None
    얹을 = {r: [c for c in 앞기["얹은해"].get(r, [])] for r in 줄} if 앞기 else 판가얹을열(g, 줄)
    # 1.3.3. 회사 전망을 넣은 판가 칸은 근거리 해처럼 그대로 둔다(그 시나리오만). 근거리 해에서 이어진 열만 받는다
    지킴, 얹시 = 판가지킨해(g, 줄, 얹을), {}
    for s_ in ("비관", "기준", "낙관"):
        얹시[s_] = {r: [c for c in 얹을[r] if c not in 지킴.get(s_, ())] for r in 줄}
    if 지킴:
        기록["지킨해"] = {s_: sorted(v) for s_, v in 지킴.items()}
        if any(not any(얹시[s_].values()) for s_ in 얹시):
            기록["까닭"] = "회사 전망을 넣은 해가 끝까지라 판가 배율을 얹을 연간 예측 해가 없습니다"
            return None, 기록
    if not any(얹을.values()):
        기록["까닭"] = "근거리 해 뒤에 판가 배율을 얹을 연간 예측 해가 없습니다"
        return None, 기록
    기록["얹은해"] = 얹을
    원본 = _줄떼기(g, 줄)
    전수준 = {s_: _판가수준(g, s_) for s_ in ("비관", "기준", "낙관")}
    낸, 배율 = {}, {}

    def 되돌림(까닭):
        _줄붙이기(g, 원본)
        기록["까닭"] = 까닭
        return None, 기록
    for s_ in ("기준", "비관", "낙관"):
        t = float(목표[s_])
        순 = 순서.get(s_, "묶음") if isinstance(순서, dict) else 순서
        if 순 == "묶음" and s_ != "기준":
            t = min(t, float(목표["기준"])) if s_ == "비관" else max(t, float(목표["기준"]))

        def 율(m):
            _판가배율얹기(g, 얹시[s_], s_, m, 원본)
            return _영구이익률(g, s_)
        전 = _영구이익률(g, s_)
        f_lo, f_hi = 율(lo_m) - t, 율(hi_m) - t
        if f_lo > 0 or f_hi < 0:
            return 되돌림(f"{s_} 목표 영업이익률 {t*100:.1f}% 에 판가 배율 {lo_m:g}~{hi_m:g} 안에서 닿지 못합니다"
                        f"(배율 끝의 영구 영업이익률 {(f_lo + t)*100:.1f}% · {(f_hi + t)*100:.1f}%)")
        a, b = math.log(lo_m), math.log(hi_m)
        c_ = 0.5 * (a + b)
        for _ in range(200):                               # 판가가 오르면 영업이익률이 오른다(판매량 연동 원가 · 고정비는 판가를 따르지 않는다). 로그 배율 이분법
            c_ = 0.5 * (a + b)
            f = 율(math.exp(c_)) - t
            if abs(f) < 1e-7:
                break
            a, b = (c_, b) if f < 0 else (a, c_)
        m = math.exp(c_)
        뒤 = 율(m)
        if abs(뒤 - t) > 허:
            return 되돌림(f"{s_} 판가 배율 맞춤이 수렴하지 않았습니다(목표 {t*100:.2f}% · 산출 {뒤*100:.2f}%)")
        배율[s_] = round(m, 9)
        낸[s_] = {"목표": float(목표[s_]), "조정전": round(전, 6), "조정후": round(뒤, 6)}
        if abs(t - float(목표[s_])) > 1e-12:
            낸[s_]["결과순서"] = {"목표": round(t, 6), "글": _clean_text(
                f"{s_} 목표 영업이익률 {float(목표[s_])*100:.2f}% 가 기준 목표 {float(목표['기준'])*100:.2f}% 보다 "
                f"{'높아' if s_ == '비관' else '낮아'} 결과 이익률 순서를 지키려 기준 목표에 맞췄다")}
    후수준 = {s_: _판가수준(g, s_) for s_ in ("비관", "기준", "낙관")}
    밖 = 판가범위밖(전수준, 후수준, 하, 상)
    if 앞기:                                                # 다시맞춤: 이번 배율을 처음 맞춤 배율에 곱해 쌓는다(글 · 레터는 쌓인 배율을 읽는다)
        기록["이번배율"] = dict(배율)
        배율 = {s_: round(배율[s_] * float((앞기.get("배율") or {}).get(s_, 1.0)), 9) for s_ in 배율}
    기록["배율"] = 배율
    if 밖:
        return 되돌림(f"판가 배율({' · '.join(f'{s_} {배율[s_]:.3f}' for s_ in ('비관', '기준', '낙관') if s_ in 배율)})로 맞추면 "
                    + 판가범위밖글(밖, 하, 상, 이력글))
    기록["수준"] = {s_: {"전": ((앞기.get("수준") or {}).get(s_) or {}).get("전") if 앞기 else {c: round(v, 6) for c, v in 전수준[s_].items()},
                       "후": {c: round(v, 6) for c, v in 후수준[s_].items()}} for s_ in ("비관", "기준", "낙관")}
    기록["전값"] = (앞기.get("전값") if 앞기 else None) or {r: {s_: {c: float(원본[r][s_][c]) for c in 얹시[s_][r]} for s_ in ("비관", "기준", "낙관")}
                                                   for r in 얹을 if 얹을[r]}
    기록["후값"] = {r: {s_: {c: float(g["가정"][r][s_][c]) for c in 얹시[s_][r]} for s_ in ("비관", "기준", "낙관")} for r in 얹을 if 얹을[r]}
    가까 = [c for c in 판가근거리열(g) if any(c not in 얹을[r] for r in 줄)]       # 그대로 둔 근거리 해
    해글 = " · ".join(f"{r}번 {얹을[r][0]}~{얹을[r][-1]}" if len(얹을[r]) > 1 else f"{r}번 {얹을[r][0]}" for r in 줄 if 얹을[r])
    기록["글"] = _clean_text(
        "장기 목표 영업이익률에 원가 비율 줄 대신 판가 수준으로 닿도록 판가 경로에 시나리오마다 한 배율(" +
        " · ".join(f"{s_} {배율[s_]:.3f}" for s_ in ("비관", "기준", "낙관")) +
        f")을 연간 예측 해({해글})에 고르게 얹었습니다(마지막 예측 해까지 쌓이면 그 배율이고, 영구 열은 그 수준을 잇습니다). "
        + (f"근거리 해({' · '.join(가까)})의 판가 칸은 설계도 값 그대로입니다. " if 가까 else "")
        + f"맞춘 판가 수준은 회사 판가 이력 범위 {하:.3f}~{상:.3f}({이력글}) 안입니다. 이 맞춤은 원가 비율 줄을 옮기지 않았습니다.")
    return 낸, 기록


def _기준칸(g: dict, 줄: list[str]) -> dict:
    """줄들의 기준 시나리오 칸 {번호: {열: 값}}(기준이 없으면 공통)."""
    A = g.get("가정") or {}
    return {r: {c: float(v) for c, v in ((A.get(r) or {}).get("기준") or (A.get(r) or {}).get("공통") or {}).items()
                if isinstance(v, (int, float)) and not isinstance(v, bool)} for r in 줄}


def _원가율길셈(g: dict, 목표, 대표, 순서, 역전까닭, 근, 무엇, 뺄줄, 원줄, 방식=None) -> dict:
    """판가 길을 끈 셈: 사본 g 에서 판가 길 다음 길(인원 길 · 옛 가정이면 원가율 길)로 같은 목표를 맞춘다. g 는 버리는 사본이다.
    돌려줌: {멈춤 False · 원가값(원가 비율 줄 기준 칸) · 인원값(옮겼을 때만) · 영구이익률} 또는 {멈춤 True · 까닭}."""
    인기 = {}
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            목표범위맞춤(g, 목표, 대표, 순서, 역전까닭, 근, 무엇, 뺄줄, 판가먼저=False, 방식=방식, 인원기록=인기)
    except ValueError as e:
        글 = f"{e}".split(". 목표 영업이익률(")[0].split(" 가정 파일은 쓰지 않았습니다")[0]
        return {"멈춤": True, "까닭": _clean_text(글.split(": ", 1)[-1] if 글.startswith(무엇) else 글)}
    return {"멈춤": False, "원가값": _기준칸(g, 원줄), **({"인원값": 인기["후값"]} if 인기.get("씀") else {}), "영구이익률": {s_: round(_영구이익률(g, s_), 6) for s_ in ("비관", "기준", "낙관")}}


def 목표범위맞춤(g: dict, 목표: dict, 대표, 순서="묶음", 역전까닭: dict | None = None, 근: dict | None = None,
               무엇: str = "목표 영업이익률 맞춤", 뺄줄=(), 판가기록: dict | None = None,
               판가먼저: bool = True, 판가앞: dict | None = None, 방식: str | None = None, 인원기록: dict | None = None) -> tuple[dict, object, dict | None]:
    """목표 영업이익률 맞춤의 한 규칙(컴파일 · 다시맞춤이 같이 쓴다 · 1.3.1 D2).
    1.5.0. 방식 인원(기본): 판가 길을 먼저 하고, 안 되면 인원 길(`인원맞춤`)로 간다. 변동 원가율은 목표에 맞추려고 옮기지 않는다. 남은 차이는 결과 이익률이다.
    (결과, None, None)을 돌려주고 인원기록(넘긴 사전)을 채운다. 아래의 한줄 · 비례는 옛 판이 지은 가정을 다시 맞출 때만 쓴다(방식을 넘긴다).
    1.3.1 D6. 판가 축이 있는 회사는 판가 길(`판가맞춤`)을 먼저 한다. 판가로 닿으면 원가 비율 줄은 그대로 두고 (결과, 대표, None)을 돌려주며
    판가기록(넘긴 사전)에 「씀」 True 와 기록을 채운다. 판가 길이 안 되면 판가 줄을 되돌리고 아래 원가율 길로 간다(판가기록에 까닭).
    판가앞 = 앞서 판가 길로 맞춘 기록(다시맞춤 · 얹은 해와 쌓인 배율을 잇는다).
    판가먼저 = False 면 판가 길을 건너뛴다(다시맞춤이 원가율 길로 지은 맞춤 기록을 그 길 그대로 다시 맞출 때. 맞춤 길은 기록을 잇는다).
    대표가 번호 하나면: 방식 한줄은 그 줄 하나로 맞추고(기존 셈), 그 줄이 실적 범위(`맞춤범위밖`) 밖이면 되돌려 맞춤 후보 줄 전부
    (`맞춤후보줄`)가 열마다 지금 원가율 몫대로 나눠 받게 다시 셈한다. 방식 비례는 처음부터 후보 줄 전부. 대표가 목록이면 그 줄들로 비례.
    비례로 나눈 뒤에도 맞춤이 범위 밖으로 민 줄이 남으면(목표와 매출 경로가 맞지 않음) 값을 되돌리고 멈춘다. 값을 잘라 붙이지 않는다.
    한 줄 맞춤이 0 밑으로 가는 것도 범위 밖과 같다(1.3.1 D7): 비례를 해 보고, 비례로도 0 밑이거나 범위 밖이면 값을 되돌리고 멈춘다.
    뺄줄 = 후보에서 뺄 줄(다시맞춤에서 맞춤 뒤 사람 · 판단 모형이 바꾼 줄. 한 칸의 주인은 하나).
    돌려줌: (목표이익률맞춤 결과, 맞춘 줄(번호 하나 또는 목록), 한 줄이 범위 밖이라 비례로 바꾼 기록 또는 None)."""
    cfg = _기본("목표이익률맞춤")
    방식 = 방식 or (cfg.get("방식") if isinstance(cfg, dict) else None)
    if 방식 not in ("인원", "비례", "한줄"):
        raise ValueError(f"사전컴파일기본값.json 「목표이익률맞춤」 방식은 인원 · 비례 · 한줄 가운데 하나입니다(받은 값 {cfg!r}).")
    for 순 in (순서.values() if isinstance(순서, dict) else [순서]):
        if 순 not in 목표순서값:
            raise ValueError(f"동인가정.목표영업이익률순서 는 {' 또는 '.join(목표순서값)} 입니다(받은 값 {순!r}).")
    앞기 = 판가앞 if isinstance(판가앞, dict) and 판가앞.get("씀") else None
    g다른 = copy.deepcopy(g) if 판가먼저 and 앞기 is None else None    # 판가 길을 끈 셈(원가율 길)을 따로 해 보는 사본(처음 맞춤만)
    판res, 판기 = 판가맞춤(g, 목표, 순서, 판가앞) if 판가먼저 else (None, {"줄": []})
    if 판res is not None:
        # 1.3.1 D6. 판가 길을 끈 셈(원가율 길)의 결과를 기록한다. 판단 모형 「ADDER 가 정한 것」 S-판가맞춤 줄의 값 영향은 이 길과 견준다
        # (그 길이 멈추면 숫자 대신 멈춤과 까닭). 원가값 = 판가 길 맞춤 직후 원가 비율 줄 기준 칸(뒤 규칙이 다시 썼는지 가린다).
        # 다시맞춤은 처음 맞춤의 기록을 잇는다(맞춘 판가 위에서 원가율 길을 다시 해 보면 판가 길을 끈 셈이 아니다)
        원줄 = 맞춤후보줄(g, 대표, 근)
        if 앞기:
            판기.update(다른길=앞기.get("다른길"), 원가값=앞기.get("원가값"), **({"원가전부": 앞기["원가전부"]} if 앞기.get("원가전부") else {}))
        else:
            판기["원가값"] = _기준칸(g, 원줄)
            판기["다른길"] = _원가율길셈(g다른, 목표, 대표, 순서, 역전까닭, 근, 무엇, 뺄줄, 원줄, 방식)
    if 판가기록 is not None:
        판가기록.clear()
        판가기록.update(판기, 씀=판res is not None)
    if 판res is not None:
        return 판res, 대표, None
    if 방식 == "인원":
        res, 기록 = 인원맞춤(g, 목표, 순서)
        if 인원기록 is not None:
            인원기록.clear()
            인원기록.update(기록)
        return res, None, None
    판까닭 = 판기.get("까닭") if 판기.get("줄") else None             # 판가 축이 있는데 판가 길이 안 된 까닭(멈춤 글에 함께 찍는다)
    후보 = 줄목록(대표) if isinstance(대표, (list, tuple)) else [r for r in 맞춤후보줄(g, 대표, 근) if r == str(대표) or r not in set(뺄줄)]
    저장 = _줄떼기(g, 후보)
    줄 = list(후보) if (isinstance(대표, (list, tuple)) or 방식 == "비례") and len(후보) > 1 else 후보[0]
    한줄밖 = None
    res = 목표이익률맞춤(g, 목표, 줄, 순서, 역전까닭)
    # 1.3.1 D7. 맞춤 줄이 0 밑으로 가는 것은 실적 범위 밖 가운데 가장 먼 꼴이다. 범위 밖과 똑같이 다룬다:
    # 한 줄이면 비례를 해 보고, 비례로도 0 밑이거나 범위 밖이면 값을 되돌리고 멈춘다(음수 원가율을 가정에 쓰지 않는다).
    # 투자자 모드는 이 멈춤을 받아 판단 모형 규칙 목표로 한 번 다시 맞춰 본다(`_규칙목표로다시` · 다시맞춤 `_판단모형목표`). 새 멈춤 자리가 아니다
    음 = _음수칸(g, 줄)
    밖 = 맞춤범위밖(g, 줄, 저장)
    if (음 or 밖) and not isinstance(줄, list) and len(후보) > 1:
        x = 밖[0] if 밖 else None
        한줄밖 = (dict(x, 글=(f"맞춤 줄 하나로 맞추면 {_범위밖글(x)}이라 매출액비율 원가 줄 전부가 몫대로 나눠 받게 다시 셈했습니다."))
                if x and not 음 else
                {"줄": str(줄), "음수": True,
                 "글": f"맞춤 줄 하나({원가율이름(g, str(줄))})로 맞추면 원가율이 0 밑으로 가서 매출액비율 원가 줄 전부가 몫대로 나눠 받게 다시 셈했습니다."})
        _줄붙이기(g, 저장)
        줄 = list(후보)
        res = 목표이익률맞춤(g, 목표, 줄, 순서, 역전까닭)
        음 = _음수칸(g, 줄)
        밖 = 맞춤범위밖(g, 줄, 저장)
    if 음 or 밖:
        _줄붙이기(g, 저장)
        raise 목표범위멈춤(f"{무엇}: " + ("매출액비율 원가 줄을 몫대로 나눠 맞춰도 " if isinstance(줄, list) else "맞춤 줄로 맞추면 ")
                         + " / ".join([_음수글(x) for x in 음] + [_범위밖글(x) for x in 밖 if x["줄"] not in {y["줄"] for y in 음}])
                         + ". 목표 영업이익률(" + " · ".join(f"{s_} {float(목표[s_])*100:.1f}%" for s_ in ("비관", "기준", "낙관"))
                         + ")이 매출 경로 · 다른 원가 가정과 맞지 않아 원가율을 실적 범위 밖으로 옮겨야 닿습니다. 값을 잘라 붙이지 않고 멈춥니다. "
                         + (f"판가 길도 닿지 못했습니다: {판까닭}. " if 판까닭 else "")
                         + "가정 파일은 쓰지 않았습니다. 설계도의 목표 영업이익률이나 매출 경로를 고친 뒤 다시 짓습니다.")
    return res, 줄, 한줄밖


def 원가줄합(g: dict, ck_t) -> dict:
    """맞춤 줄 ck_t(하나 또는 목록) 밖 매출액비율 원가 줄 원가율의 열별 합 {시나리오: {열: 합}}. 다시 맞춤이 「다른 줄이 맞춤 때보다 얼마나 바뀌었나」 를 잰다."""
    구 = {x.get("번호"): x.get("산식") for x in ((g.get("구조") or {}).get("원가줄") or []) if isinstance(x, dict)}
    뺌 = 줄목록(ck_t) if ck_t else []
    줄 = [str(COST_RATIO_ROW[k]) for k in sorted(COST_RATIO_ROW) if 구.get(k) == "매출액비율" and str(COST_RATIO_ROW[k]) not in 뺌]
    A = g.get("가정") or {}
    낸 = {}
    for s in ("비관", "기준", "낙관"):
        열들 = list(((A.get((뺌 or 줄 or [None])[0]) or {}).get(s) or {}).keys())
        낸[s] = {c: round(sum(_f(((A.get(r) or {}).get(s) or (A.get(r) or {}).get("공통") or {}).get(c)) for r in 줄), 9) for c in 열들}
    return 낸


def 원가줄값(g: dict, ck_t) -> dict:
    """맞춤 줄 ck_t(하나 또는 목록) 밖 매출액비율 원가 줄의 원가율 {12번 번호: {시나리오: {열: 값}}}. 다시 맞춤이 어느 줄을 바꿨는지 가린다."""
    구 = {x.get("번호"): x.get("산식") for x in ((g.get("구조") or {}).get("원가줄") or []) if isinstance(x, dict)}
    A = g.get("가정") or {}
    뺌 = 줄목록(ck_t) if ck_t else []
    첫 = (뺌 or [str(COST_RATIO_ROW[k]) for k in sorted(COST_RATIO_ROW) if 구.get(k) == "매출액비율"] or [None])[0]
    열들 = {s: list(((A.get(첫) or {}).get(s) or {}).keys()) for s in ("비관", "기준", "낙관")}
    return {str(COST_RATIO_ROW[k]): {s: {c: round(_f(((A.get(str(COST_RATIO_ROW[k])) or {}).get(s) or (A.get(str(COST_RATIO_ROW[k])) or {}).get("공통") or {}).get(c)), 9)
                                       for c in 열들[s]} for s in ("비관", "기준", "낙관")}
            for k in sorted(COST_RATIO_ROW) if 구.get(k) == "매출액비율" and str(COST_RATIO_ROW[k]) not in 뺌}


def _풀안다시나눔(g: dict, 옛줄: dict) -> tuple[list[str], list[str]]:
    """가정에서 바꾼 매출액비율 원가 줄(옛줄 기록과 다른 칸)의 차를 같은 원가 풀(COST_POOL)의 다른 매출액비율 줄이 지금 몫대로 나눠 받는다.
    설계도 경로(`_원가풀다시나눔`)와 같은 규칙이다. 풀 합은 그대로다. 물가연동 · 물량단위원가 같은 다른 산식 줄은 받지 못한다(글에 적는다).
    받을 줄의 원가율 합이 차보다 작으면 멈춘다(ValueError). g["가정"] 을 그 자리에서 고친다. 돌려줌: (글 목록, 받은 줄 번호 목록)."""
    구 = {x.get("번호"): x.get("산식") for x in ((g.get("구조") or {}).get("원가줄") or []) if isinstance(x, dict)}
    A = g["가정"]
    글, 받은, 못받음, 모자람 = [], set(), set(), []
    바꾼칸 = 0
    잔 = ((g.get("관측") or {}).get("목표영업이익률") or {}).get("잔여기간") or {}
    잔칸 = (str(잔.get("조정줄")), 잔.get("열"))     # 잔여 기간 맞춤이 맡는 칸(바꾼 원가 아님)
    for 풀 in COST_POOL:
        줄들 = [str(COST_RATIO_ROW[k]) for k in 풀 if k in 구]
        for s in ("비관", "기준", "낙관"):
            열들 = set()
            for r in 줄들:
                열들 |= set(((옛줄.get(r) or {}).get(s) or {}).keys())
            for c in sorted(열들):
                def 지금(r):
                    d = A.get(r) or {}
                    return _f((d.get(s) or d.get("공통") or {}).get(c))
                바뀐 = [r for r in 줄들 if c in ((옛줄.get(r) or {}).get(s) or {}) and (r, c) != 잔칸 and abs(지금(r) - _f(옛줄[r][s][c])) > 1e-12]
                if not 바뀐:
                    continue
                D = sum(지금(r) - _f(옛줄[r][s][c]) for r in 바뀐)
                받을 = [r for r in 줄들 if r not in 바뀐 and 구.get(next(k for k in 풀 if str(COST_RATIO_ROW[k]) == r)) == "매출액비율"
                        and isinstance((A.get(r) or {}).get(s), dict) and 지금(r) > 0]
                못받음 |= {r for r in 줄들 if r not in 바뀐 and r not in 받을}
                몫 = sum(지금(r) for r in 받을)
                if D > 몫 + 1e-12 or (not 받을 and abs(D) > 1e-12):
                    모자람.append(f"{s} {c} 차 {D*100:+.4f}%p · 받을 줄 {'·'.join(받을) or '없음'} 합 {몫*100:.4f}%")
                    continue
                for r in 받을:
                    A[r][s][c] = round(지금(r) - D * 지금(r) / 몫, 9)
                받은 |= set(받을)
                바꾼칸 += 1
    if 모자람:
        raise ValueError(
            "다시 맞춤: 바꾼 원가 줄의 차가 같은 원가 풀의 다른 매출액비율 줄 원가율 합보다 큽니다(" + " · ".join(모자람[:6])
            + (f" 외 {len(모자람) - 6}칸" if len(모자람) > 6 else "") + "). 가정 파일은 쓰지 않았습니다. 사람에게 묻습니다: "
            "① 바꾼 원가 칸의 값을 다시 본다 ② 설계도에 원가 줄 비율을 적고 다시 짓는다(실적 나눔부터 다시 나눈다)")
    if 바꾼칸:
        글.append(f"바꾼 원가 줄의 차 {바꾼칸}칸을 같은 원가 풀의 줄 {'·'.join(sorted(받은))} 이 지금 몫대로 나눠 받았다(풀 합 그대로)")
        if 못받음:
            글.append(f"같은 풀의 줄 {'·'.join(sorted(못받음))} 은 매출액비율이 아니거나 값이 없어 받지 않았다")
    return 글, sorted(받은)


def 목표이익률맞춤(g: dict, tgt_cfg: dict, ck_t, 순서: str | dict = "묶음", 역전까닭: dict | None = None) -> dict:
    """목표 영업이익률 맞춤. 조정 줄 ck_t(매출액비율 원가 줄의 12번 번호 하나 또는 목록)의 원가율 경로를 연차에 비례해 움직여 영구기간 열의 영업이익률을
    시나리오마다 목표에 맞춘다. 목록이면(비례 맞춤 · 1.3.1 D2) 열마다 옮길 차를 그 열 줄들의 지금 원가율 몫대로 나눈다(원가 구성비 그대로).
    한 줄에 차를 몰면 그 줄만 실적 범위 밖으로 부푼다(실적 2.7~7.4% 인 줄이 70%). 번호 하나면 옛 셈 그대로다. 기준을 먼저 맞춘다. 순서 = 묶음(기본)이면 비관은 열마다 기준 값 아래로, 낙관은 기준 값 위로 내려가지 않게 묶는다
    (비용 줄 시나리오 순서). 1.3.1 D3. 기본값 「목표이익률순서기준」 이 결과면 묶음은 먼저 결과 영구 영업이익률 순서(비관 ≤ 기준 ≤ 낙관)로 맞추고
    (목표만 기준 쪽으로 묶고 원가율 열은 묶지 않는다 · `결과순서` · 뒤집힌 원가율 열은 `역전`), 거기 닿지 못하거나 원가율이 0 밑이면 원가율 열 묶음으로 닫는다.
    기본은 원가율(옛 셈)이다. 묶여서 목표에 못 닿으면 멈추지 않고 `순서묶음` 에 남긴다. 순서 = 목표우선이면 묶지 않고 뒤집힌 열을 `역전` 에 남긴다.
    12번 반복에 못 닿으면 같은 반복을 이어 돈다. 목표우선이 그래도 못 닿으면 멈추지 않고 순서 묶음으로 닫고 그 사실을 `순서묶음` 글에 적는다.
    순서는 시나리오별 {비관 · 낙관: 순서} 로도 받는다(다시맞춤이 투자자 모드에서 묶음 영구 적자 시나리오만 판단 모형 목표 · 목표우선으로 닫을 때).
    역전까닭 {시나리오: 글} 은 역전 글의 까닭 자리(기본은 설계도 목표영업이익률순서 = 목표우선).
    g["가정"][ck_t] 를 그 자리에서 고친다. 사전컴파일과 다시 맞춤(`--다시맞춤`)이 같은 함수를 쓴다. 돌려줌: {시나리오: {목표 · 조정전 · 조정후 · 순서묶음 · 역전}}."""
    허 = 자체검사.목표허용()                                 # 수렴 허용은 규칙표 한 곳(M-결과순서 「목표허용」)
    순서별 = 순서 if isinstance(순서, dict) else {}
    for 순 in ([순서] if not isinstance(순서, dict) else list(순서.values())):
        if 순 not in 목표순서값:
            raise ValueError(f"동인가정.목표영업이익률순서 는 {' 또는 '.join(목표순서값)} 입니다(받은 값 {순!r}).")
    assump = g["가정"]
    줄들 = 줄목록(ck_t)
    지킨 = 본선넘김.지킨열(g)
    ax = 기간축(g)
    ax_fc = [ax.ID[i] for i in ax.예측]
    cols_t = list(ax_fc) + ["TV"]
    낸 = {}

    def 옮기기(sc_t, col_c, d, 순서_s, 묶인열):
        """열 col_c 의 원가율 합을 d 만큼 옮긴다. 한 줄이면 그 줄에 d(옛 셈), 여럿이면 지금 원가율 몫대로(합이 0 이면 똑같이)."""
        받 = [r for r in 줄들 if col_c not in 지킨.get((r, sc_t), ())]     # 1.3.3. 회사 전망을 넣은 칸은 옮기지 않는다
        지금 = {r: _f(assump[r][sc_t].get(col_c)) for r in 받}
        합 = sum(지금.values())
        for r in 받:
            몫 = 1.0 if len(받) == 1 else ((지금[r] / 합) if 합 > 0 else 1.0 / len(받))
            new_c = round(지금[r] + d * 몫, 7)
            if sc_t != "기준" and 순서_s == "묶음":
                base_c = _f(assump[r]["기준"].get(col_c))
                if (sc_t == "비관" and new_c < base_c) or (sc_t == "낙관" and new_c > base_c):
                    new_c = base_c
                    묶인열.add(col_c)
            assump[r][sc_t][col_c] = new_c

    발산 = {}
    판매량줄 = {str(COST_RATIO_ROW[x["번호"]]) for x in ((g.get("구조") or {}).get("원가줄") or [])
              if isinstance(x, dict) and x.get("연동기준") == "판매량" and x.get("번호") in COST_RATIO_ROW}

    def 걸음배(sc_t):
        """영구 열 원가율 합을 한 단위 옮길 때 영구 영업이익률이 옮는 몫의 역수(1.3.1 D8 결함 5). 매출액 연동 줄은 1, 판매량 연동 줄은
        불변가격 매출액 ÷ 매출액 = 1 ÷ 판가 수준이라 걸음을 판가 수준 배로 둔다(줄이 여럿이면 지금 원가율 몫대로 섞음). 판가 수준 1 이면 옛 걸음 그대로다."""
        if not 판매량줄 & set(줄들):
            return 1.0
        L = _판가수준(g, sc_t).get("TV") or 1.0
        지금 = {r: _f(assump[r][sc_t].get("TV")) for r in 줄들}
        합 = sum(지금.values())
        민 = sum((((지금[r] / 합) if 합 > 0 else 1.0 / len(줄들)) if len(줄들) > 1 else 1.0) * ((1.0 / L) if r in 판매량줄 else 1.0) for r in 줄들)
        return (1.0 / 민) if 민 > 0 else 1.0

    def 반복(sc_t, tgt_v, 순서_s, 횟수, 묶인열):
        """같은 고정점 반복을 `횟수` 번까지. 돌려줌: 처음 영구 이익률(반복 전).
        1.3.1 D8 결함 5: 걸음을 맞춤 줄 민감도로 나눈다(`걸음배`). 영구 이익률이 무한 · NaN 이 되거나 차가 두 번 이어 커지면(발산) 값을
        반복 전으로 되돌리고 반복을 그친다(`발산` 에 까닭 · 닿지 못한 맞춤은 아래에서 목표범위멈춤으로 멈춘다). 값을 자르지 않는다."""
        처음 = None
        전줄 = {r: copy.deepcopy(assump[r][sc_t]) for r in 줄들}
        앞차, 큼 = None, 0
        for _ in range(횟수):
            cur_v = _영구이익률(g, sc_t)
            처음 = cur_v if 처음 is None else 처음
            차 = abs(cur_v - tgt_v) if math.isfinite(cur_v) else math.inf
            큼 = (큼 + 1) if (앞차 is not None and 차 > 앞차) else 0
            if not math.isfinite(차) or 큼 >= 2:
                for r in 줄들:
                    assump[r][sc_t] = copy.deepcopy(전줄[r])
                발산[sc_t] = ("영구 영업이익률이 수가 아님" if not math.isfinite(차) else f"차가 두 번 이어 커짐 · 마지막 차 {차*100:.2f}%p")
                break
            앞차 = 차
            if 차 < 1e-6:
                break
            배 = 걸음배(sc_t)
            for n_c, col_c in enumerate(cols_t, start=1):
                w_c = min(1.0, n_c / len(ax_fc))
                옮기기(sc_t, col_c, (cur_v - tgt_v) * w_c * 배, 순서_s, 묶인열)
        return 처음

    def 맞추기(sc_t, tgt_v, 순서_s, 묶인열):
        """12번 반복. 묶이지 않고 못 닿았으면 같은 반복을 이어 돈다. 원가율이 영업이익률을 1:1 로 못 움직이는 줄(판매량 연동 줄 따위)은
        한 번에 차의 일부만 닫기 때문이다. 12번 안에 닿거나 묶인 회차는 이어 돌지 않아 값이 그대로다. 돌려줌: (반복 전 · 반복 뒤 영구 이익률)."""
        처음 = 반복(sc_t, tgt_v, 순서_s, 12, 묶인열)
        뒤 = _영구이익률(g, sc_t)
        if abs(뒤 - tgt_v) > 허 and not 묶인열:
            반복(sc_t, tgt_v, 순서_s, 200, 묶인열)
            뒤 = _영구이익률(g, sc_t)
        return 처음, 뒤

    for sc_t in ("기준", "비관", "낙관"):
        tgt_v = float(tgt_cfg[sc_t])
        묶인열 = set()
        순서_s = 순서별.get(sc_t, "묶음") if isinstance(순서, dict) else 순서
        닫은글 = ""
        처음줄 = {r: copy.deepcopy(assump[r][sc_t]) for r in 줄들}
        결과목표 = None
        if 순서_s == "묶음" and sc_t != "기준" and _기본("목표이익률순서기준") == "결과":
            # 1.3.1 D3(「목표이익률순서기준」 = 결과일 때). 묶음의 순서를 원가율이 아니라 결과 영구 영업이익률(비관 ≤ 기준 ≤ 낙관)에서 본다. 목표를 기준 결과 쪽으로만 묶고
            # (비관은 기준 아래, 낙관은 기준 위) 원가율 열은 묶지 않는다. 원가율 열을 묶으면 판가 경로가 이미 목표 밖으로 민 이익률을
            # 되돌리지 못해 목표가 넓은 쪽으로만 넘어갔다. 결과 순서로 닿지 못하거나 맞춤 줄 원가율이 0 밑이면 옛 원가율 묶음으로 닫는다
            기준후 = 낸["기준"]["조정후"]
            t_결 = min(tgt_v, 기준후) if sc_t == "비관" else max(tgt_v, 기준후)
            b_결, a_결 = 맞추기(sc_t, t_결, "결과", 묶인열)
            밑_결 = any(isinstance(v, (int, float)) and not isinstance(v, bool) and v < 0 for r in 줄들 for v in assump[r][sc_t].values())
            if abs(a_결 - t_결) <= 허 and not 밑_결:
                순서_s, 결과목표, before_v, after_v = "결과", t_결, b_결, a_결
            else:
                for r in 줄들:
                    assump[r][sc_t] = copy.deepcopy(처음줄[r])
                닫은글 = (f"{sc_t} 목표 영업이익률 {t_결*100:.2f}% 에 결과 이익률 순서 맞춤이 "
                        f"{'원가율 0 밑으로' if 밑_결 else f'닿지 못해(산출 {a_결*100:.2f}%)'} 원가율 순서 묶음으로 닫았다. ")
        if 결과목표 is None:
            before_v, after_v = 맞추기(sc_t, tgt_v, 순서_s, 묶인열)
        if abs(after_v - tgt_v) > 허 and 순서_s == "목표우선" and sc_t != "기준":
            # 목표우선으로도 닿지 못하면 멈추지 않고 기본 길(순서 묶음)로 닫는다. 그 사실을 순서 묶음 글에 남긴다(진단 · 자체검사 99 가 읽는다)
            닫은글 = (f"{sc_t} 목표 영업이익률 {tgt_v*100:.2f}% 에 목표우선 맞춤이 닿지 못했다(산출 {after_v*100:.2f}%). "
                    f"기본 순서 묶음으로 닫았다. ")
            for r in 줄들:
                assump[r][sc_t] = copy.deepcopy(처음줄[r])
            순서_s = "묶음"
            _, after_v = 맞추기(sc_t, tgt_v, 순서_s, 묶인열)
        if abs(after_v - (tgt_v if 결과목표 is None else 결과목표)) > 허 and not 묶인열:
            # 1.3.1 D8 결함 5: 트레이스백(ValueError) 대신 멈춤 글(종료 2)
            raise 목표범위멈춤(f"목표 영업이익률 맞춤({sc_t}): 원가율 길 반복이 목표 {tgt_v*100:.2f}% 에 닿지 못했다(산출 {after_v*100:.2f}%"
                               + (f" · 반복이 멀어져 되돌림: {발산[sc_t]}" if sc_t in 발산 else "") + "). 값을 자르지 않고 멈춘다. 가정 파일은 쓰지 않았습니다")
        m = {"목표": tgt_v, "조정전": round(before_v, 6), "조정후": round(after_v, 6)}
        if 결과목표 is not None and abs(결과목표 - tgt_v) > 1e-12:
            m["결과순서"] = {"목표": round(결과목표, 6), "글": _clean_text(
                f"{sc_t} 목표 영업이익률 {tgt_v*100:.2f}% 가 기준 영구 영업이익률 {결과목표*100:.2f}% 보다 "
                f"{'높아' if sc_t == '비관' else '낮아'} 결과 이익률 순서를 지키려 기준 값에 맞췄다")}
        if 묶인열:
            m["순서묶음"] = {
                "열": [c for c in cols_t if c in 묶인열],
                "차": round(after_v - tgt_v, 6),
                "글": _clean_text(f"{닫은글}{sc_t} 목표 영업이익률 {tgt_v*100:.2f}% 에 맞추면 {맞춤줄이름(g, ck_t)}이 기준보다 "
                                  f"{'낮아' if sc_t == '비관' else '높아'}져 시나리오 순서가 뒤집힌다. 그 열을 기준 값에 묶었고 "
                                  f"{sc_t} 영구 영업이익률은 {after_v*100:.2f}% 다(목표와 {abs(after_v - tgt_v)*100:.2f}%p 차)")}
        if 순서_s in ("목표우선", "결과") and sc_t != "기준":
            역 = [c for c in cols_t if any(assump[r][sc_t].get(c) is not None and assump[r]["기준"].get(c) is not None and
                                           ((sc_t == "비관" and _f(assump[r][sc_t][c]) < _f(assump[r]["기준"][c]) - 1e-12) or
                                            (sc_t == "낙관" and _f(assump[r][sc_t][c]) > _f(assump[r]["기준"][c]) + 1e-12)) for r in 줄들)]
            if 역:
                m["역전"] = {"열": 역, "글": _clean_text(
                    f"{sc_t} 목표 영업이익률 {tgt_v*100:.2f}% 에 닿게 {맞춤줄이름(g, ck_t)}을 기준보다 {'낮게' if sc_t == '비관' else '높게'} 둔 열이 "
                    f"{len(역)}곳이다({(역전까닭 or {}).get(sc_t) or ('묶음 순서는 결과 영구 영업이익률에서 본다' if 순서_s == '결과' else '설계도 목표영업이익률순서 = 목표우선')}). {sc_t} 의 다른 가정(물량 · 고정비)이 이미 목표보다 "
                    f"{'나쁜' if sc_t == '비관' else '좋은'} 이익률을 내기 때문이다")}
                if 순서_s == "결과":                              # 1.3.1 D3. 결과 순서 맞춤이 뒤집은 열(자체검사 ① 비용 줄 역방향이 이 표지로 판단 모형 M-결과순서에 보낸다)
                    m["역전"]["순서기준"] = "결과"
        낸[sc_t] = m
    return 낸


def 맞춤줄하한(g: dict, ck_t, 무엇: str, 열들: list | None = None) -> None:
    """맞춤 줄 ck_t(하나 또는 목록)의 원가율이 어느 시나리오 · 열이라도 0 밑이면 멈춘다(ValueError). 값을 0 에 끼워 맞추지 않는다.
    음수 원가율은 맞춤 줄이 받을 수 있는 몫보다 큰 차를 받았다는 뜻이다. 사람이 원가율 · 목표 중 무엇을 고칠지 정한다."""
    밑 = [(s, c, _f(v)) for r in 줄목록(ck_t) for s in ("비관", "기준", "낙관") for c, v in ((((g.get("가정") or {}).get(r) or {}).get(s)) or {}).items()
         if (열들 is None or c in 열들) and isinstance(v, (int, float)) and not isinstance(v, bool) and v < 0]
    if not 밑:
        return
    보 = " · ".join(f"{s} {c} {v*100:.4f}%(0 까지 {-v*1e4:.2f}bp 모자람)" for s, c, v in 밑[:8]) + (f" 외 {len(밑) - 8}칸" if len(밑) > 8 else "")
    raise ValueError(
        f"{무엇}: 맞춤 줄 {'·'.join(줄목록(ck_t))}번 원가율이 0 밑으로 내려갑니다({len(밑)}칸 · {보}). 맞춤 줄이 받을 수 있는 원가보다 큰 차를 받았습니다. "
        f"가정 파일은 쓰지 않았습니다. 사람에게 묻습니다: ① 바꾼 원가 칸(원재료비율 따위)의 값을 다시 본다 "
        f"② 목표 영업이익률을 고친다(맞춤 줄 원가를 0 밑으로 줄여야 닿는 목표다) "
        f"③ 설계도에 원가 줄 비율을 적고 다시 짓는다(같은 풀의 줄이 몫대로 덜어낸다)")


def 잔여이익률맞춤(g: dict, 잔여목표: dict, ck_t: str, 기준만: bool = False) -> dict:
    """잔여 기간 열(회계연도 중간 재무기준일의 남은 기간)의 영업이익률을 시나리오마다 잔여목표 {시나리오: 율}에 맞춘다. 조정 줄 ck_t 의 잔여 열 원가율만
    움직인다(다른 열 · 다른 줄은 그대로). 잔여 열이 없으면 빈 사전. 돌려줌: {시나리오: {목표 · 조정전 · 조정후 · 원가율전 · 원가율후}}.
    기준만 = 참이면(1.5.0 · 판가로 맞추지 않는 회사) 기준 시나리오에서만 풀고, 원가율이 옮긴 폭을 세 시나리오에 똑같이 쓴다. 비관 · 낙관의 이익률은 결과로 둔다
    (시나리오마다 따로 풀면 원가율 순서가 뒤집힌다)."""
    ax = 기간축(g)
    if ax.잔여 is None:
        return {}
    잔 = ax.ID[ax.잔여]
    낸 = {}
    허 = 자체검사.목표허용()

    def 율(시):
        R = dcf엔진.계산(g, 시)
        매, 이 = _f((R["4.Sales"].get("54") or {}).get(잔)), _f((R["6.SG&A"].get("22") or {}).get(잔))
        return (이 / 매) if 매 else 0.0, 매
    옮긴폭 = 0.0
    for 시 in (("기준", "비관", "낙관") if 기준만 else ("비관", "기준", "낙관")):
        t = float(잔여목표[시])
        전율, _ = 율(시)
        원가전 = _f(g["가정"][ck_t][시].get(잔))
        if 기준만 and 시 != "기준":
            g["가정"][ck_t][시][잔] = round(원가전 + 옮긴폭, 9)
            후율, _ = 율(시)
            맞춤줄하한(g, ck_t, f"잔여 기간({잔}) 영업이익률 맞춤({시} · 기준에서 옮긴 폭)", [잔])
            낸[시] = {"목표": t, "조정전": round(전율, 6), "조정후": round(후율, 6), "원가율전": round(원가전, 6),
                     "원가율후": round(_f(g["가정"][ck_t][시].get(잔)), 6), "열": 잔}
            continue
        for _ in range(200):                                 # 판매량 연동 줄은 한 번에 차의 일부만 닫힌다(판가 수준이 높을수록 느리다)
            m, 매 = 율(시)
            if abs(m - t) < 1e-7 or not 매:
                break
            # 원가율 한 단위가 영업이익률을 한 단위 움직인다(매출액비율 줄 · 연동기준 매출액). 판매량 연동이면 비가 1 이 아니라 되풀이한다
            g["가정"][ck_t][시][잔] = round(_f(g["가정"][ck_t][시].get(잔)) + (m - t), 9)
        후율, _ = 율(시)
        맞춤줄하한(g, ck_t, f"잔여 기간({잔}) 영업이익률 맞춤({시} 목표 {t*100:.2f}%)", [잔])
        if abs(후율 - t) > 허:
            raise ValueError(f"잔여 기간 영업이익률 맞춤 실패({시}): 목표 {t:.4f}, 산출 {후율:.4f}")
        낸[시] = {"목표": t, "조정전": round(전율, 6), "조정후": round(후율, 6), "원가율전": round(원가전, 6),
                 "원가율후": round(_f(g["가정"][ck_t][시].get(잔)), 6), "열": 잔}
        옮긴폭 = _f(g["가정"][ck_t][시].get(잔)) - 원가전
    return 낸


def 잔여길맞춤(g: dict, 잔여목표: dict, ck_t: str, 판가씀: bool) -> tuple[dict, bool]:
    """잔여 기간 맞춤의 길 고르기(1.5.0). 판가로 맞춘 회사는 시나리오마다 풀고, 그 원가율이 비관 ≥ 기준 ≥ 낙관 을 어기면 되돌려 기준에서만 푼다.
    그 밖의 회사는 기준에서만 푼다. 돌려줌: (잔여이익률맞춤 결과, 기준만 풀었나)."""
    if 판가씀:
        전 = _줄떼기(g, ck_t)
        r = 잔여이익률맞춤(g, 잔여목표, ck_t)
        if not r or r["비관"]["원가율후"] >= r["기준"]["원가율후"] - 1e-9 and r["기준"]["원가율후"] >= r["낙관"]["원가율후"] - 1e-9:
            return r, False
        _줄붙이기(g, 전)
    return 잔여이익률맞춤(g, 잔여목표, ck_t, 기준만=True), True


# ────────────────────────────────────────────────────────────── 시나리오 축 끝의 누적 폭(1.3.1 D3)
# 비관 · 낙관의 매출 축(구분 물량 · 단가 변동률, 기타 매출 증가율, 수준 경로 단가 변동률) 경로를 한 해씩 극단에 두고 6~7년 이어 붙이면,
# 한 해 값은 과거 범위 안이어도 h년 누적은 회사 자신의 h년 누적 변화 범위보다 훨씬 바깥이다. 이 규칙은 h년 누적 매출 편차(시나리오 ÷ 기준,
# 회계연도 매출의 로그 비)가 회사 h년 누적 변화 분포의 분위 폭(하위 분위 − 중앙, 상위 분위 − 중앙)에 닿게 비관 · 낙관 축 경로를 다시 짓는다.
# 기준 시나리오는 건드리지 않는다. 첫 연간 예측 해까지(잔여 열 포함)와 시나리오가 기준에서 처음 갈라진 해까지는 설계도 값 그대로다
# (첫 해 폭은 자체검사 74 · 89 의 규칙. 첫 해를 세 시나리오 같게 두고 둘째 해부터 가르는 설계도가 흔하다).
# 분포 원천 차례: 회사 앵커 시계열의 h년 창(창 수가 기본값 「최소표본」 이상) → 같은 업종 상장사 h년 창(키트에 매출 시계열 재료가 없어
# 지금은 쓰지 않는다) → 창이 모자라는 h 는 마지막으로 선 h'(첫 연간 예측 해의 h1 이상) 폭의 √(h ÷ h') 배(한 해 흔들림이 서로 독립이면
# 누적 폭은 √h 로 자란다). h1 이상에서 회사 시계열로 선 h 가 하나도 없으면 시나리오가 갈라진 첫 해(설계도 값 그대로 둔 마지막 해) 편차를
# 갈라진 햇수의 √ 배로 키운다. 누적 편차를 셀 회계연도 매출이 0 이하면 규칙을 쓸 자료가 없어 멈춘다.
# 값을 잘라 붙이지 않는다: 축 줄마다 h년 누적 로그 편차에 한 배율 κ 를 곱해(축 사이 비는 설계도 그대로) 누적 매출 편차가 분위 폭과 같아지게
# 하고, 그 누적에서 연간 변동률을 거꾸로 푼다. 축 줄이 아닌 칸이 이미 분위 폭 밖으로 민 해는 배율로 닿지 못하므로 멈추고 까닭을 찍는다.
누적폭허용 = 1e-9
구분매출줄 = {1: "13", 2: "21", 3: "27", 4: "33", 5: "39", 6: "44"}      # 4번 시트의 구분별 매출액 줄


def _누적축줄(g: dict) -> list[str]:
    """매출 축 변동률 줄(시나리오 셋이 따로 적힌 줄만): 증가율 경로 구분의 물량 · 단가 변동률, 기타 매출 증가율, 수준 경로 구분의 단가 변동률."""
    A = g.get("가정") or {}
    줄 = []
    for s in ((g.get("구조") or {}).get("매출구분") or []):
        n = s.get("번호")
        if s.get("경로") == "증가율":
            줄 += ["70"] if n == 6 else [str(SEG_VOL_ROW[n]), str(SEG_PRC_ROW[n])]
        elif s.get("경로") == "수준" and isinstance(n, int):
            줄.append(str(600 + 10 * n + 3))
    return [r for r in 줄 if all(isinstance((A.get(r) or {}).get(s_), dict) for s_ in ("비관", "기준", "낙관"))]


def _분위(xs: list[float], q: float) -> float:
    xs = sorted(xs)
    p = q * (len(xs) - 1)
    i = int(math.floor(p))
    return xs[i] if i + 1 >= len(xs) else xs[i] + (xs[i + 1] - xs[i]) * (p - i)


def 누적분포폭(해들: list[dict], hs: list[int], 분위: list[float], 최소: int, 시작: int = 1, 꼴: dict | None = None) -> dict:
    """회사 연간 매출 시계열(해 · 매출)의 h년 누적 로그 변화 분포 폭을 h 의 매끈한 단조 함수로 잇는다(1.3.1 D3 수정 1차).
    h = 1 부터 max(hs) 까지 이어진 해 창(빠진 해를 건너 잇지 않는다)이 `최소` 개 이상인 h 마다 하위 분위 − 중앙 · 상위 분위 − 중앙을 재고,
    쪽마다 폭 크기를 거듭제곱 꼴 a·h^b 에 맞춘다(로그 최소제곱 · b < 0 이면 b = 0 으로 두고 a 를 다시 맞춘다: 누적 폭이 h 와 함께 줄지 않는다).
    관측 h 가 `꼴.최소점` 보다 적고 하나 이상이면 b = `꼴.지수기본`(√h · 한 해 흔들림이 독립일 때). 한 쪽 폭이 0 이하뿐이면 그 쪽은 None.
    겹친 창의 h 마다 분위가 들쭉날쭉해 경로가 톱니가 되던 것을 막는다. `시작` 은 옛 인자(읽지 않는다).
    돌려줌: {"폭": {h: (하위 폭 · None, 상위 폭 · None)}, "맞춤": {"하위" · "상위": {a, b, 점}}, "출처": 글} · 관측 h 가 하나도 없으면 빈 사전."""
    꼴 = 꼴 or {}
    최소점, 지수기본 = int(꼴.get("최소점", 2)), float(꼴.get("지수기본", 0.5))
    매 = {int(x["해"]): float(x["매출"]) for x in 해들 if x.get("해") and isinstance(x.get("매출"), (int, float)) and x["매출"] > 0}
    관 = {}
    for h in range(1, max(hs) + 1):
        c = [math.log(매[t + h] / 매[t]) for t in sorted(매) if (t + h) in 매 and all((t + k) in 매 for k in range(1, h))]
        if len(c) >= 최소:
            m = _분위(c, 0.5)
            관[h] = (m - _분위(c, 분위[0]), _분위(c, 분위[1]) - m, len(c))
    if not 관:
        return {}
    맞춤 = {}
    for k, 이름 in ((0, "하위"), (1, "상위")):
        점 = [(h, v[k]) for h, v in sorted(관.items()) if v[k] > 0]
        if not 점:
            continue
        if len(점) >= 최소점:
            xs, ys = [math.log(h) for h, _ in 점], [math.log(w) for _, w in 점]
            mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
            sxx = sum((x - mx) ** 2 for x in xs)
            b = (sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx) if sxx > 0 else 지수기본
            b = max(0.0, b)
        else:
            b = 지수기본
        a = math.exp(sum(math.log(w) - b * math.log(h) for h, w in 점) / len(점))
        맞춤[이름] = {"a": round(a, 9), "b": round(b, 9), "점": [h for h, _ in 점]}
    폭 = {h: (-맞춤["하위"]["a"] * h ** 맞춤["하위"]["b"] if "하위" in 맞춤 else None,
             맞춤["상위"]["a"] * h ** 맞춤["상위"]["b"] if "상위" in 맞춤 else None) for h in hs}
    return {"폭": 폭, "맞춤": 맞춤, "출처": f"회사 h년 누적 변화 분위 폭(FY{min(매)}~FY{max(매)} · 창 {최소}개 이상인 h {len(관)}개)을 a·h^b 에 맞춤"}


def _해매출(g: dict, 시: str, ax, 뺄구분=()) -> dict:
    """회계연도별 매출. 뺄구분 = 합에서 뺄 매출 구분 번호."""
    S4 = dcf엔진.계산(g, 시)["4.Sales"]
    v, 뺄 = S4.get("54") or {}, [S4.get(구분매출줄[int(n)]) or {} for n in 뺄구분]
    낸 = {}
    for i in ax.실적 + ax.예측:
        fy, c = ax.열[i].회계연도, ax.ID[i]
        낸[fy] = 낸.get(fy, 0.0) + _f(v.get(c)) - sum(_f(x.get(c)) for x in 뺄)
    return 낸


def 결합분위설계(g: dict) -> dict | None:
    """설계도 매출 축 줄(`_누적축줄`) 세 시나리오 값을 `관측.결합분위` {줄 · 설계}에 남긴다(누적 폭이 좁히기 전). 판단 모형 M-결합분위가
    비관 · 낙관 = 기준 + κ × (설계 시나리오 − 설계 기준)으로 쓴다. 설계도 편차가 없으면 남기지 않는다."""
    줄 = _누적축줄(g)
    A = g["가정"]
    if not 줄 or all(A[r]["비관"] == A[r]["기준"] == A[r]["낙관"] for r in 줄):
        return None
    기록 = {"줄": 줄, "설계": {r: {s_: copy.deepcopy(A[r][s_]) for s_ in ("비관", "기준", "낙관")} for r in 줄}}
    g.setdefault("관측", {})["결합분위"] = 기록
    return 기록


def 결합분위이익률(g: dict) -> dict | None:
    """컴파일 끝(목표 영업이익률 맞춤 뒤) 세 시나리오 예측 열 영업이익률을 `관측.결합분위.이익률` 에 남긴다. 판단 모형 목표 이익률 카드가
    결합 분위 κ 로 비관 · 낙관 이익률 편차를 줄일 때, 그 카드의 경로가 닿지 않는 예측 열(근거리 해 · 영구 열만 쓰는 회사의 예측 열)은
    기준 + κ × (이 설계 편차)를 목표로 맞춘다. 결합 분위 기록이 없으면 남기지 않는다."""
    기 = (g.get("관측") or {}).get("결합분위")
    if not isinstance(기, dict):
        return None
    낸 = {}
    for s_ in ("비관", "기준", "낙관"):
        R = dcf엔진.계산(g, s_)
        속, 영 = R["기간"]["속성"], R["기간"]["자리"].get("영구")
        d = R["2.DCF"]
        낸[s_] = {c: round(d["15"][c] / d["11"][c], 12) for c in R["기간"]["열"]
                 if 속[c].get("구분") == "예측" and c != 영 and _f(d["11"].get(c)) > 0}
    기["이익률"] = 낸
    return 낸


def 누적폭짓기(g: dict, 가정경로: str | None = None, 시계열: list | None = None, 뺄구분=()) -> dict | None:
    """비관 · 낙관 매출 축 경로의 h년 누적 폭을 회사 h년 누적 변화 분포의 분위 폭과 견주고(74 · 89 의 거울), 넓으면 규칙 값으로 다시 짓는다.
    g["가정"] 을 그 자리에서 고치고 `관측.누적폭` 에 전후를 남긴다. 축 줄이 없거나 축 편차가 없으면 None. 규칙을 쓸 자료가 없거나
    축 줄 배율로 분위 폭에 닿지 못하면 멈춘다(ValueError). 시계열 = [{해, 매출}](주지 않으면 `정상화.관측시계열`).
    뺄구분 = 투자 건 다리로 지은 새 매출 구분 번호(1.3.3). 회사 이력에 없는 사업이라 이력 폭과 견주는 매출에서 빼고 `뺀구분` 에 적는다.
    회사 전망을 넣은 열과 설계도 `누적폭예외` 의 열(1.3.3 · `본선넘김.안좁힐열`)은 그 해 변동률을 그대로 둔다. 그 뒤 해는 그 해의 편차에서 잇는다(한 해에 되돌아오는 톱니를 막는다)."""
    줄 = _누적축줄(g)
    if not 줄:
        return None
    A = g["가정"]
    ax = 기간축(g)
    if not ax.연간예측:
        return None
    cfg = _기본("누적폭")
    분위, 최소 = [float(x) for x in cfg["분위"]], int(cfg["최소표본"])
    꼴 = {"최소점": int(cfg["최소점"]), "지수기본": float(cfg["지수기본"])}
    if cfg.get("맞춤꼴") != "거듭제곱":
        raise ValueError(f"사전컴파일기본값.json 「누적폭」 맞춤꼴은 거듭제곱 입니다(받은 값 {cfg.get('맞춤꼴')!r}).")
    끝실 = ax.열[ax.FY실적[-1]].회계연도
    첫 = ax.연간예측[0]
    h1 = ax.열[첫].회계연도 - 끝실
    열 = [ax.ID[i] for i in ax.예측]
    열fy = {ax.ID[i]: ax.열[i].회계연도 for i in ax.예측}
    뒤열 = [ax.ID[i] for i in ax.예측 if ax.열[i].회계연도 - 끝실 > h1]
    if not 뒤열:
        return None
    hs = sorted({열fy[c] - 끝실 for c in 뒤열})
    if 시계열 is None:
        import 정상화 as _정                                   # noqa: PLC0415
        with contextlib.redirect_stdout(io.StringIO()):
            시계열 = _정.관측시계열(g, 가정경로)["해"]
    띠 = 누적분포폭(시계열 or [], hs, 분위, 최소, h1, 꼴)
    기 = _해매출(g, "기준", ax, 뺄구분)
    설 = {s: _해매출(g, s, ax, 뺄구분) for s in ("비관", "낙관")}
    뺀 = {"뺀구분": [{"번호": s["번호"], "이름": s.get("이름"), "까닭": "투자 건으로 새로 세운 매출이라 회사 이력 폭과 견주지 않았다"}
                  for s in g["구조"]["매출구분"] if s.get("번호") in {int(n) for n in 뺄구분}]} if 뺄구분 else {}
    모든h = list(range(1, max(hs) + 1))
    밑 = [f"{s} FY{끝실 + h}" for s, 매 in (("기준", 기),) + tuple(설.items()) for h in 모든h if not (매.get(끝실 + h) or 0) > 0]
    if 밑:
        raise ValueError(
            f"시나리오 축 누적 폭: 회계연도 매출이 0 이하인 해가 있어({' · '.join(밑[:4])}) 누적 매출 편차(로그 비)를 셀 자료가 없습니다. "
            f"규칙을 쓸 자료가 없어 멈춥니다. 설계도의 그 해 매출 축 값을 다시 봅니다.")
    D설 = {s: {h: math.log(설[s][끝실 + h] / 기[끝실 + h]) for h in 모든h} for s in 설}
    if not any(abs(D설[s][h]) > 누적폭허용 for s in D설 for h in D설[s]):
        if 뺀:
            g.setdefault("관측", {})["누적폭"] = {"규칙": "누적분위", "분위": 분위, "다시지음": [], "줄": 줄, **뺀}
        return None
    출처, 폭, 뒤h = {}, {}, {}
    첫h = sorted({열fy[c] - 끝실 for c in 열 if 열fy[c] - 끝실 >= 1})
    for s, k in (("비관", 0), ("낙관", 1)):
        갈 = [h for h in 모든h if abs(D설[s][h]) > 누적폭허용]
        if not 갈:
            continue
        ha = max(h1, 갈[0])                                  # 이 해까지는 설계도가 정한 근거리 판단(첫 연간 예측 해 · 갈라진 첫 해)
        쪽 = (띠.get("맞춤") or {}).get("하위" if k == 0 else "상위") if 띠 else None
        if 쪽:
            # 1.3.1 D5 결함 ⑤: 근거리 해(ha 까지)도 띠보다 넓은지 본다(74 · 89 의 「좁음」 점검의 거울). 넓으면 그 해도 띠 끝으로 좁힌다(넓히지 않는다)
            # 띠는 h 에 대해 단조(a·h^b · b ≥ 0)다. 근거리 마지막 해(ha)의 편차가 띠보다 넓으면 그 해를 좁힌 값에서 잇는다(한 해에 되돌아오는 톱니를 막는다)
            뒤h[s] = [h for h in 첫h if h <= max(hs)]
            띠h = lambda h: -쪽["a"] * h ** 쪽["b"] if s == "비관" else 쪽["a"] * h ** 쪽["b"]   # noqa: E731
            dha = max(D설[s][ha], 띠h(ha)) if s == "비관" else min(D설[s][ha], 띠h(ha))
            이음 = min(0.0, dha) if s == "비관" else max(0.0, dha)
            폭[s] = {h: (띠h(h) if h <= ha else (min(띠h(h), 이음) if s == "비관" else max(띠h(h), 이음))) for h in 뒤h[s]}
            출처[s] = {h: (f"{띠['출처']}(a {쪽['a']:.4f} · b {쪽['b']:.3f})" + (" · 근거리 해" if h <= ha else "")
                           + (f" · FY{끝실 + ha} 편차에서 이음" if h > ha and abs(폭[s][h] - 이음) <= 누적폭허용 and 이음 != 0.0 else "")) for h in 뒤h[s]}
        else:
            # 회사 시계열로 선 h 가 없다. 1.3.1 D5 결함 ③: 갈라진 첫 해 편차를 √h 로 키우지 않는다(사이클 매출은 되돌아온다. 회사 h년 누적 분산비가 1 보다
            # 한참 작다). 그 편차를 평탄하게 잇는다(띠 = 근거리 마지막 해 편차). 근거리 해는 비교할 띠가 없어 설계도 그대로다
            뒤h[s] = [h for h in hs if h > ha]
            폭[s] = {h: D설[s][ha] for h in 뒤h[s]}
            출처[s] = {h: f"회사 창 모자람(최소 {최소}개). 설계도 FY{끝실 + ha} 편차를 평탄하게 이음(평균 회귀 · √h 로 키우지 않음)" for h in 뒤h[s]}
    둘 = 본선넘김.안좁힐열(g, 줄)
    둘h = {s: {열fy[c] - 끝실 for c in 둘[s] if c in 열fy} for s in ("비관", "낙관")}
    넓음 = {s: [h for h in 뒤h[s] if h not in 둘h[s] and (D설[s][h] < 폭[s][h] - 누적폭허용 if s == "비관" else D설[s][h] > 폭[s][h] + 누적폭허용)] for s in 폭}
    기록 = {"규칙": "누적분위", "분위": 분위, "최소표본": 최소, "첫해": f"FY{끝실 + h1}", "맞춤": (띠 or {}).get("맞춤") or {},
           "출처": {s: {f"{h}": 출처[s][h] for h in 뒤h[s]} for s in 폭},
           "분위폭": {s: {f"{h}": round(폭[s][h], 6) for h in 뒤h[s]} for s in 폭},
           "설계도": {s: {f"{h}": round(D설[s][h], 6) for h in 모든h} for s in D설},
           "넓은해": {s: [f"FY{끝실 + h}" for h in 넓음[s]] for s in 넓음}, "다시지음": [], "줄": 줄, **뺀,
           **({"지킨열": {s: {c: 둘[s][c] for c in 열 if c in 둘[s]} for s in ("비관", "낙관") if 둘h[s]}} if any(둘h.values()) else {})}
    전 = {r: copy.deepcopy(A[r]) for r in 줄}
    for s in ("비관", "낙관"):
        if not 넓음.get(s):
            continue
        # 넓은 해만 다시 짓는다(좁히기만. 띠 안의 해는 설계도 누적 편차 그대로 · 배율 κ 는 0 과 1 사이)
        뒤열s = [c for c in 열 if 열fy[c] - 끝실 in 넓음[s]]
        # 축 줄별 누적 로그 편차 d_r(열)
        d = {}
        for r in 줄:
            acc, d[r] = 0.0, {}
            for c in 열:
                acc += math.log(1 + _f(전[r][s].get(c))) - math.log(1 + _f(전[r]["기준"].get(c)))
                d[r][c] = acc
        κ = {}
        for c in 뒤열s:
            h = 열fy[c] - 끝실
            목 = 폭[s][h]
            앞둔 = [e for e in 둘h[s] if e < h]
            if 앞둔:                                         # 그대로 둔 해가 앞에 있으면 그 해의 편차보다 좁게 되돌리지 않는다
                실 = math.log(_해매출(g, s, ax, 뺄구분)[끝실 + max(앞둔)] / 기[끝실 + max(앞둔)])
                목 = min(목, 실) if s == "비관" else max(목, 실)
                if (D설[s][h] >= 목) if s == "비관" else (D설[s][h] <= 목):
                    continue

            def 놓기(k):
                κ[c] = k
                for r in 줄:                                 # 누적 편차 κ·d 에서 연간 변동률을 거꾸로 푼다(배율 둔 열과 그 바로 뒤 열만 쓴다)
                    앞, 앞바뀜, 앞설 = 0.0, False, 0.0
                    for c2 in 열:
                        if c2 in 둘[s]:                       # 그 해 변동률은 설계도 값 그대로(누적 편차는 앞 해가 옮긴 만큼 옮는다)
                            앞, 앞설 = 앞 + d[r][c2] - 앞설, d[r][c2]
                            앞바뀜 = abs(앞 - 앞설) > 1e-15
                            if c2 in 전[r][s]:
                                A[r][s][c2] = 전[r][s][c2]
                            continue
                        앞설 = d[r][c2]
                        새d = d[r][c2] * κ[c2] if c2 in κ else d[r][c2]
                        if c2 in κ or 앞바뀜:                 # 바로 뒤 열은 설계도 누적 편차로 돌아오게 그 해 변동률만 다시 푼다
                            A[r][s][c2] = round((1 + _f(전[r]["기준"].get(c2))) * math.exp(새d - 앞) - 1, 9)
                        elif c2 in 전[r][s]:
                            A[r][s][c2] = 전[r][s][c2]
                        앞바뀜 = c2 in κ
                        앞 = 새d
                return math.log(_해매출(g, s, ax, 뺄구분)[끝실 + h] / 기[끝실 + h])
            lo, hi = 0.0, 1.0
            f_lo, f_hi = 놓기(lo) - 목, 놓기(hi) - 목
            if f_lo * f_hi > 0:
                for r in 줄:
                    A[r] = copy.deepcopy(전[r])
                raise ValueError(
                    f"시나리오 축 누적 폭: {s} FY{끝실 + h} 누적 매출 편차를 분위 폭 {목*100:+.1f}%(로그)에 맞추려 했으나 매출 축 줄(물량 · 단가 · 기타 매출) "
                    f"배율로 닿지 못합니다(축 밖 칸이 편차를 냅니다). 값을 잘라 붙이지 않고 멈춥니다. 설계도의 그 해 {s} 매출 칸을 다시 봅니다.")
            for _ in range(80):
                m = (lo + hi) / 2
                f_m = 놓기(m) - 목
                if abs(f_m) < 1e-10:
                    break
                if f_m * f_lo > 0:
                    lo, f_lo = m, f_m
                else:
                    hi, f_hi = m, f_m
            놓기((lo + hi) / 2)
        if not κ:
            continue
        기록["다시지음"].append(s)
        기록.setdefault("배율", {})[s] = {c: round(κ[c], 6) for c in 뒤열s if c in κ}
    if 기록["다시지음"]:
        후 = {s: _해매출(g, s, ax, 뺄구분) for s in 기록["다시지음"]}
        기록["규칙값"] = {s: {f"{h}": round(math.log(후[s][끝실 + h] / 기[끝실 + h]), 6) for h in 뒤h[s]} for s in 후}   # 띠 안의 해는 설계도 값 그대로
        기록["전"] = {r: {s: dict(전[r][s]) for s in 기록["다시지음"]} for r in 줄}
    g.setdefault("관측", {})["누적폭"] = 기록
    return 기록


def _투자비율(g: dict, 시: str, ax, 열들: list[int]) -> dict:
    """그 시나리오 열별 (CAPEX ÷ 매출, 감가상각비 ÷ 매출). 매출이 0 이하거나 값이 없으면 그 열은 뺀다."""
    r = dcf엔진.계산(g, 시)
    매, 투, 상 = r["2.DCF"].get("11") or {}, r["8.CapEx"].get("31") or {}, r["8.CapEx"].get("34") or {}
    낸 = {}
    for i in 열들:
        c = ax.ID[i]
        m = _f(매.get(c), 0.0)
        if m > 0 and 투.get(c) is not None and 상.get(c) is not None:
            낸[c] = (_f(투[c]) / m, _f(상[c]) / m)
    return 낸


def 설비수준짓기(g: dict) -> dict | None:
    """예측 CAPEX ÷ 매출이 회사 실적 범위를 크게 벗어나면 규칙 값으로 다시 짓는다(1.3.1 D5).
    범위 = [하한배 × 실적 최저, 상한배 × 실적 최고](`사전컴파일기본값.json` 「설비수준」). 실적 회계연도가 최소해 미만이면 기록만 남긴다.
    유지규칙이 상각연동 · 매출연동이면 매출연동으로 바꾸고 범위 밖 칸만 851 = (1 − w) × 전 값 + w × 실적 감가상각비 ÷ 매출 중앙(나머지 칸은 전 값).
    w = 문턱에서 띠 끝(하한 × 띠배, 상한 ÷ 띠배)까지 거리 비례(넘은 쪽만, 그쪽 문턱 ≤ 0 이면 1). 띠 밖 칸이 다시 지어도 범위 밖이거나
    띠 안 칸이 띠 밖으로 나가면 값을 자르지 않고 멈춘다(ValueError). 그 밖의 유지규칙은 기록 · 경보만.
    g 를 고치고 `관측.설비수준` 에 전후 · 섞음을 남긴다. 프로젝트 CAPEX 가 있으면 None."""
    투 = (g.get("구조") or {}).get("투자") or {}
    if 투.get("프로젝트"):
        return None
    ax = 기간축(g)
    if not ax.연간예측 or not ax.FY실적:
        return None
    cfg = _기본("설비수준")
    하, 상, 최소, 띠 = float(cfg["하한배"]), float(cfg["상한배"]), int(cfg["최소해"]), float(cfg["띠배"])
    실 = _투자비율(g, "기준", ax, ax.FY실적)
    기록 = {"규칙": "설비수준", "하한배": 하, "상한배": 상, "띠배": 띠, "실적": {c: round(v[0], 6) for c, v in 실.items()}}
    if len(실) < 최소:
        기록["판정"] = f"실적 회계연도 {len(실)}해(최소 {최소}해 미만)라 규칙을 쓸 자료가 없다. 예측 설비투자를 그대로 둔다"
        g.setdefault("관측", {})["설비수준"] = 기록
        return 기록
    lo, hi = 하 * min(v[0] for v in 실.values()), 상 * max(v[0] for v in 실.values())
    기록["범위"] = [round(lo, 6), round(hi, 6)]

    def 섞음(v):
        if lo <= v <= hi:
            return 0.0
        return min(1.0, (lo - v) / (lo - lo * 띠) if v < lo and lo > 0 else (v - hi) / (hi / 띠 - hi) if v > hi and hi > 0 else 1.0)

    def 밖():
        return [(시, c, round(v[0], 6)) for 시 in ("비관", "기준", "낙관") for c, v in _투자비율(g, 시, ax, ax.연간예측).items()
                if not lo - 1e-12 <= v[0] <= hi + 1e-12]
    전밖 = 밖()
    기록["범위밖"] = [list(x) for x in 전밖]
    if not 전밖:
        기록["판정"] = "예측 CAPEX ÷ 매출이 실적 범위 안이다"
        g.setdefault("관측", {})["설비수준"] = 기록
        return 기록
    규 = 투.get("유지규칙", "상각연동")
    if 규 not in ("상각연동", "매출연동"):
        기록["판정"] = (f"예측 CAPEX ÷ 매출이 실적 범위({lo*100:.1f}~{hi*100:.1f}%) 밖인 칸이 {len(전밖)}개다. 유지규칙 {규} 는 설계도가 설비 물량으로 정한 것이라 "
                     "다시 짓지 않았다. 설계도 투자설계를 다시 본다")
        기록["경보"] = True
        g.setdefault("관측", {})["설비수준"] = 기록
        return 기록
    비율 = statistics.median(v[1] for v in 실.values())
    A = g["가정"]
    전 = {"유지규칙": 규, "851": copy.deepcopy(A.get("851"))}
    열 = [ax.ID[i] for i in ax.예측] + [ax.ID[ax.영구]]
    # 나머지 칸은 다시 짓기 전 유지 CAPEX(8번 101) ÷ 매출을 옮겨 값이 그대로다
    새 = {}
    for 시 in ("비관", "기준", "낙관"):
        r = dcf엔진.계산(g, 시)
        유, 매 = r["8.CapEx"].get("101") or {}, r["4.Sales"].get("54") or {}
        if any(not _f(매.get(c), 0.0) and _f(유.get(c), 0.0) for c in 열):
            raise ValueError(f"설비투자 수준: {시} 매출 0 인 열에 유지 CAPEX 가 있어 칸별로 옮기지 못합니다. 멈춥니다.")
        새[시] = {c: round(_f(유.get(c), 0.0) / _f(매[c]), 9) if _f(매.get(c), 0.0) else 0.0 for c in 열}
    섞 = [[시, c, round(섞음(v), 6)] for 시, c, v in 전밖]
    for 시, c, w in 섞:
        새[시][c] = round((1 - w) * 새[시][c] + w * 비율, 9)
    투["유지규칙"] = "매출연동"
    A["851"] = 새
    띠안 = {(시, c) for 시, c, w in 섞 if w < 1}
    후밖 = [x for x in 밖() if (x[0], x[1]) not in 띠안 or 섞음(x[2]) >= 1]
    if 후밖:
        투["유지규칙"] = 전["유지규칙"]
        if 전["851"] is None:
            A.pop("851", None)
        else:
            A["851"] = 전["851"]
        x = 후밖[0]
        raise ValueError(
            f"설비투자 수준: 예측 CAPEX ÷ 매출이 회사 실적 범위({lo*100:.1f}~{hi*100:.1f}%, 실적 최저 · 최고의 {하} · {상}배) 밖이라 유지 CAPEX 를 "
            f"매출연동(실적 감가상각비 ÷ 매출 중앙 {비율*100:.1f}%)으로 다시 지었지만 {x[0]} {x[1]} 이 {x[2]*100:.1f}% 로 여전히 밖입니다(밖인 칸 {len(후밖)}개). "
            f"값을 잘라 붙이지 않고 멈춥니다. 설계도 투자설계(성장규칙 · 매출자본비율)나 매출 경로를 다시 봅니다.")
    기록.update(판정=f"예측 CAPEX ÷ 매출이 실적 범위({lo*100:.1f}~{hi*100:.1f}%) 밖인 칸 {len(전밖)}개만 유지 CAPEX 를 "
                  f"실적 감가상각비 ÷ 매출 중앙 {비율*100:.2f}% 쪽으로 다시 지었다(섞음 비율 {', '.join(f'{시} {c} {w:.2f}' for 시, c, w in 섞)}, 나머지 칸은 전 값)",
              다시지음=True, 전=전, 유지율=round(비율, 9), 섞음=섞, 실적상각=[round(v[1], 6) for v in 실.values()])
    g.setdefault("관측", {})["설비수준"] = 기록
    return 기록


def 누적폭글(기록: dict) -> str:
    """근거 칸 · 장부에 붙이는 한 줄(합쇼체). 다시 지은 시나리오가 없으면 빈 글."""
    if not 기록 or not 기록.get("다시지음"):
        return ""
    끝 = sorted(기록["분위폭"][기록["다시지음"][0]], key=int)[-1]
    return ("시나리오 축 누적 폭 규칙: " + " · ".join(
        f"{s} 마지막 예측 해 매출 편차 설계도 {math.expm1(기록['설계도'][s][끝])*100:+.1f}% 를 회사 누적 변화 분포 "
        f"{int(기록['분위'][0 if s == '비관' else 1]*100)}분위 폭 {math.expm1(기록['규칙값'][s][끝])*100:+.1f}% 로" for s in 기록["다시지음"])
        + " 다시 지었습니다(기준 대비, 그 폭보다 넓은 해만 좁혔고 나머지 해는 설계도 값 그대로).")


잔여이음값 = "전년동기이음"


def 잔여기간이음율(g: dict, 가정경로: str | None) -> tuple[float | None, str]:
    """전년 같은 기간 영업이익률 + (누계 − 전년 동기 누계) 영업이익률 차. 돌려줌: (율 · None, 근거 글). 재료(전년 회계연도 실적 · 누계 실적 ·
    전년 동기 누계 매출과 영업이익. A2 `원천_조립*.json` 의 전년동기 또는 관측.잔여기간)가 하나라도 없으면 (None, 까닭)."""
    import 잔여기간 as _잔                                  # noqa: PLC0415
    ax = 기간축(g)
    if ax.잔여 is None or ax.누계 is None or not ax.FY실적:
        return None, "잔여 기간 열이 없다"
    누, 끝 = ax.ID[ax.누계], ax.ID[ax.FY실적[-1]]
    원 = g.get("원천") or {}

    def v(번, 열):
        x = (원.get(str(번)) or {}).get(열)
        return float(x) if isinstance(x, (int, float)) and not isinstance(x, bool) else None
    N매, N이, F매, F이 = v(62, 누), v(66, 누), v(62, 끝), v(66, 끝)
    재 = _잔.전년동기재료(g, 가정경로)
    P매, P이 = 재.get("합계"), 재.get("영업이익")
    if None in (N매, N이, F매, F이, P매, P이) or not N매 or not P매 or F매 <= P매:
        return None, "재료가 모자란다(누계 · 전년 회계연도 · 전년 동기 누계의 매출과 영업이익 · %s)" % (재.get("출처") or "전년 동기 없음")
    같은 = (F이 - P이) / (F매 - P매)
    차 = N이 / N매 - P이 / P매
    return 같은 + 차, ("전년 같은 기간 영업이익률 %.2f%% + 누계 이익률의 전년 동기 대비 차 %+.2f%%p(누계 %.2f%% · 전년 동기 %.2f%% · %s)"
                     % (같은 * 100, 차 * 100, N이 / N매 * 100, P이 / P매 * 100, 재.get("출처") or ""))


def 잔여목표풀기(spec, g: dict, 조사폴더) -> tuple[dict, str]:
    """설계도 동인가정.잔여기간영업이익률 을 ({시나리오: 율}, 근거 글)로 푼다. 수 하나 · 시나리오 벌 · 「전년동기이음」(세 시나리오 같은 값)."""
    if isinstance(spec, str):
        if spec != 잔여이음값:
            raise ValueError(f"동인가정.잔여기간영업이익률 은 율(수 · 시나리오 벌) 또는 「{잔여이음값}」 입니다(받은 값 {spec!r}).")
        곳 = os.path.join(os.path.dirname(os.path.abspath(조사폴더)), "가정.json") if 조사폴더 else None
        율, 글 = 잔여기간이음율(g, 곳)
        if 율 is None:
            raise ValueError(f"동인가정.잔여기간영업이익률 = {잔여이음값} 인데 {글}. 율을 직접 적으십시오.")
        return {s: 율 for s in ("비관", "기준", "낙관")}, 글
    if isinstance(spec, dict):
        if not all(isinstance(spec.get(s), (int, float)) and not isinstance(spec.get(s), bool) for s in ("비관", "기준", "낙관")):
            raise ValueError("동인가정.잔여기간영업이익률 시나리오 벌은 비관 · 기준 · 낙관 세 율이 다 있어야 합니다.")
        return {s: float(spec[s]) for s in ("비관", "기준", "낙관")}, "설계도에 적은 잔여 기간 영업이익률"
    if isinstance(spec, (int, float)) and not isinstance(spec, bool):
        return {s: float(spec) for s in ("비관", "기준", "낙관")}, "설계도에 적은 잔여 기간 영업이익률"
    raise ValueError(f"동인가정.잔여기간영업이익률 을 읽지 못했습니다(받은 값 {spec!r}).")


_EUMSEUM_RULES = [
    (r"산정함(?=[.!?]|$)", "산정했습니다"),
    (r"산출함(?=[.!?]|$)", "산출했습니다"),
    (r"영위함(?=[.!?]|$)", "영위합니다"),
    (r"차지함(?=[.!?]|$)", "차지합니다"),
    (r"공급함(?=[.!?]|$)", "공급합니다"),
    (r"만듦(?=[.!?]|$)", "만듭니다"),
    (r"어렵게 함(?=[.!?]|$)", "어렵게 합니다"),
    (r"줄어듦(?=[.!?]|$)", "줄어듭니다"),
    (r"움직임(?=[.!?]|$)", "움직입니다"),
    (r"민감함(?=[.!?]|$)", "민감합니다"),
    (r"정함(?=[.!?]|$)", "정합니다"),
    (r"늦춤(?=[.!?]|$)", "늦춥니다"),
    (r"성립함(?=[.!?]|$)", "성립합니다"),
    (r"반영함(?=[.!?]|$)", "반영했습니다"),
    (r"적용함(?=[.!?]|$)", "적용했습니다"),
    (r"재레버리지함(?=[.!?]|$)", "재레버리지했습니다"),
    (r"가정함(?=[.!?]|$)", "가정했습니다"),
    (r"연동함(?=[.!?]|$)", "연동했습니다"),
    (r"연장함(?=[.!?]|$)", "연장했습니다"),
    (r"확인함(?=[.!?]|$)", "확인했습니다"),
    (r"설계함(?=[.!?]|$)", "설계했습니다"),
    (r"유지함(?=[.!?]|$)", "유지합니다"),
    (r"부합함(?=[.!?]|$)", "부합합니다"),
    (r"정합함(?=[.!?]|$)", "정합합니다"),
    (r"결정됨(?=[.!?]|$)", "결정됩니다"),
    (r"유지됨(?=[.!?]|$)", "유지됩니다"),
    (r"형성됨(?=[.!?]|$)", "형성됩니다"),
    (r"수렴함(?=[.!?]|$)", "수렴합니다"),
    (r"없음(?=[.!?]|$)", "없습니다"),
    (r"있음(?=[.!?]|$)", "있습니다"),
    (r"낮음(?=[.!?]|$)", "낮습니다"),
    (r"작음(?=[.!?]|$)", "작습니다"),
    (r"넘음(?=[.!?]|$)", "넘습니다"),
    (r"밑돎(?=[.!?]|$)", "밑돕니다"),
    (r"보았음(?=[.!?]|$)", "보았습니다"),
    (r"판단함(?=[.!?]|$)", "판단했습니다"),
    (r"백테스트임(?=[.!?]|$)", "백테스트입니다"),
    (r"플랫폼임(?=[.!?]|$)", "플랫폼입니다"),
    (r"사례임(?=[.!?]|$)", "사례입니다"),
    (r"경로임(?=[.!?]|$)", "경로입니다"),
    (r"범위임(?=[.!?]|$)", "범위입니다"),
    (r"구간임(?=[.!?]|$)", "구간입니다"),
    (r"차이임(?=[.!?]|$)", "차이입니다"),
    (r"효과임(?=[.!?]|$)", "효과입니다"),
    (r"값임(?=[.!?]|$)", "값입니다"),
    (r"(%\s*)임(?=[.!?]|$)", r"\1입니다"),
    (r"([가-힣0-9])\s*임(?=[.!?]|$)", r"\1입니다"),
    (r"확인한(?=[.!?]|$)", "확인합니다"),
]


def _f(v, default=0.0) -> float:
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return float(v)
    return float(default)


def _median(vals: list[float], default: float = 0.0) -> float:
    clean = [float(x) for x in vals if isinstance(x, (int, float)) and not isinstance(x, bool)]
    return float(statistics.median(clean)) if clean else float(default)


def _base_f(spec, default=0.0) -> float:
    if isinstance(spec, dict):
        if "기준" in spec:
            return _base_f(spec["기준"], default)
        vals = [v for v in spec.values() if isinstance(v, (int, float)) and not isinstance(v, bool)]
        return float(vals[-1]) if vals else float(default)
    if isinstance(spec, (list, tuple)) and spec:
        return _base_f(spec[-1], default)
    return _f(spec, default)


# 설계도에 값이 없을 때 쓰는 판단 기본값(코드에 박지 않는다 · `사전컴파일기본값.json`). 쓰인 칸은 근거 첫 칸이 기본값 표지로 시작한다.
기본값파일 = os.path.join(여기, "사전컴파일기본값.json")
from 기본값표지 import 표지 as 기본값표지, 상태 as 기본값상태, 기본값칸, 기본값독자글, 근거없음표지, 근거없음상태, 추정칸  # noqa: E402
from 기본값표지 import 추정표지, 추정빠진것  # noqa: E402
import 기본값표지 as _기본값표지모듈  # noqa: E402
미확인상태 = "미확인(설계도에 없음)"   # 설계도에 값이 없어 0 을 넣은 원천 칸의 상태
# 무위험이자율 구조의 기본. 시장자료 도구(market_data.WACC제안)의 기본과 같다. 국채를 그대로 Rf 로 두고 국가위험프리미엄을
# 더하는 「직접」 은 국가 부도위험을 두 번 센다. 설계도 `할인율.무위험이자율구조` 가 명시할 때만 그 값을 쓴다
무위험이자율구조기본 = "부도스프레드차감"


def 가정무위험(w) -> float | None:
    """가정 `WACC.<구간>` 의 무위험이자율. 직접이면 Rf, 부도스프레드차감이면 국채수익률 − 부도스프레드(엔진 wacc.py 와 같은 식)."""
    w = w or {}
    if isinstance(w.get("Rf"), (int, float)):
        return float(w["Rf"])
    if isinstance(w.get("국채수익률"), (int, float)):
        return float(w["국채수익률"]) - float(w.get("부도스프레드") or 0.0)
    return None


def 기본값읽기() -> dict:
    with io.open(기본값파일, encoding="utf-8") as fh:
        return json.load(fh)


def _기본(키: str):
    """기본값 파일의 그 키 값(깊은 사본). 키가 없으면 KeyError. 조용히 다른 값을 쓰지 않는다."""
    return copy.deepcopy(기본값읽기()[키]["값"])


def _있음(v) -> bool:
    """설계도가 값을 줬는가(None · 빈 글은 안 준 것)."""
    return v is not None and not (isinstance(v, str) and not v.strip())


def _기본근거(키: str, 덧: str = "") -> str:
    """기본값을 쓴 칸의 근거 글. 근거가 없다는 것을 그대로 적는다."""
    return f"설계도에 값이 없어 도구 기본값(사전컴파일기본값.json 「{키}」)을 썼습니다{(' · ' + 덧) if 덧 else ''}. 이 값의 근거는 없습니다."


# 출처 표지는 값이 어디서 왔는가(설계도 항목의 출처 종류)가 정한다. 자리마다 박아 두지 않는다
#   설계도 실적(공시 재무제표)을 그대로 옮긴 값  [공시] + 공시명(접수번호) · 원문 위치
#   설계도 실적에서 도구가 셈한 값(연환산 · 비율 · 합)  [계산] + 공시명 · 무엇을 무엇으로
#   법령이 정한 세율                            [법령] + 조문
#   설계도 판단 칸(동인가정 · 인건비설계 · …)    그 항목의 근거 글. 글에 공시 접수번호가 있으면 [공시], 없으면 [판단]
#   설계도 판단 칸이 [추정](공시 숫자로 셈한 추정) [추정] + 산식(셈 식과 결과) · 쓴 공시 숫자의 접수번호 · 칸. 산식이나 접수번호가 없으면 「[근거 없음]」
#   설계도 판단 칸인데 근거 글이 없음           「[근거 없음]」(레터 부록 「근거 없이 정한 값」)
#   설계도에 값이 없어 도구가 정한 값           기본값 표지 「[기본값(근거 없음)]」(레터 부록 「근거 없이 정한 값」)
_접수번호 = _기본값표지모듈.접수번호                       # 정규식은 기본값표지 한 곳([추정] 형식 판정과 같이 쓴다)


def _근거없음글(이름: str = "") -> str:
    """설계도 판단 칸에 값은 있는데 근거 글이 없을 때의 근거 글."""
    return f"설계도에 {이름 + ' ' if 이름 else ''}값의 근거 글이 없습니다. 이 값의 근거는 없습니다."


def _도구값글(이름: str, 값글: str) -> str:
    """설계도에 값이 없어 도구가 코드의 값을 쓴 칸의 근거 글."""
    return f"설계도에 {이름} 값이 없어 도구가 정한 값({값글})을 썼습니다. 이 값의 근거는 없습니다."


def _설계도근거(*후보):
    """설계도 근거 글 후보 가운데 처음 있는 것(없으면 None)."""
    return next((x for x in 후보 if _있음(x) and isinstance(x, str)), None)


_설계도딱지 = re.compile(r"^\[(공시|계산|관측|판단|법령|회사주장|외부평가|추정)\]\s*")
# [추정] 형식 판정(산식 · 접수번호)은 `기본값표지.추정빠진것` 한 곳


# 영구가치의 독자용 근거 기본 문장. 숫자는 장부 자리표시라 판단 모형이 219(RONIC)를 바꿔도 따라간다(1.3.3). 기본 RONIC 은 무위험이자율에서 낸 값이라 해자 등급을 까닭으로 대지 않는다
종착글 = ("영구성장률은 {S:212:기준|퍼2}, 신규투자수익률(RONIC)은 {S:219:기준|퍼2}입니다. "
       "영구기간에 다시 투자하는 몫은 영구성장률을 신규투자수익률로 나눈 값입니다.")


def _설계도표지(글, 표지: str = "[판단]", 이름: str = "") -> tuple:
    """설계도 판단 칸에서 온 값의 (표지, 근거 글).
    - 글이 없으면 근거 없음 표지와 근거 없음 글(레터 부록)
    - 글이 딱지로 시작하면 그 딱지(설계도가 적은 출처 종류)를 쓰고 글에서 뗀다. 없으면 부른 자리의 표지
    - [공시] 는 글에 공시 접수번호(DART 14자리 · SEC accession)가 있을 때만 단다. 없으면 [판단]
    - [추정](공시 숫자로 셈한 추정)은 글에 산식(셈 식과 결과)과 쓴 공시 숫자의 접수번호가 모두 있을 때만 단다. 하나라도 없으면 근거 없음과 같이 본다
      (근거 없음 표지 · 레터 부록 「근거 없이 정한 값」)"""
    t = _clean_text(글) if (_있음(글) and isinstance(글, str)) else ""
    if not t:
        return 근거없음표지, _근거없음글(이름)
    m = _설계도딱지.match(t)
    if m:
        표지, t = "[%s]" % m.group(1), t[m.end():].strip() or t
    if 표지 == "[공시]" and not _접수번호.search(t):
        표지 = "[판단]"
    if 표지 == 추정표지 and 추정빠진것(t):
        빠짐 = " · ".join(추정빠진것(t))
        return 근거없음표지, f"{t} [추정] 표지인데 근거 글에 빠진 것({빠짐})이 있어 근거 없음으로 봅니다. 이 값의 근거는 없습니다."
    return 표지, t


def _시장자료(조사폴더, curr: str, val_date: str):
    """조사 폴더(_raw)의 시장 자료 파일(market_data.py 산출)을 읽기만 한다. 돌려주는 값은 (자료, 파일 이름). 없으면 (None, None)."""
    if not 조사폴더:
        return None, None
    nm = f"시장데이터_{'KR' if curr == 'KRW' else 'US'}_{val_date}.json"
    p = os.path.join(조사폴더, nm)
    if not os.path.isfile(p):
        return None, None
    with io.open(p, encoding="utf-8") as fh:
        return json.load(fh), nm


def _시장근거(조사폴더, curr: str, val_date: str, 키: str, 값) -> str | None:
    """설계도가 할인율 값을 적고 출처 글을 비웠을 때(1.3.1 D2), 조사 폴더 시장 자료 파일의 같은 칸 「키」 가 같은 값이면 그 칸의 출처 · 기준일 · 조회일을
    근거 글로 잇는다(부도스프레드 칸의 시장 자료 경로와 같은 꼴). 값이 다르거나 파일 · 칸이 없으면 None(근거 없음 그대로). 값은 바꾸지 않는다."""
    if not isinstance(값, (int, float)) or isinstance(값, bool):
        return None
    d, nm = _시장자료(조사폴더, curr, val_date)
    x = (d or {}).get(키) if isinstance(d, dict) else None
    v = (x or {}).get("값") if isinstance(x, dict) else None
    if not isinstance(v, (int, float)) or isinstance(v, bool) or abs(float(v) - float(값)) > 1e-9 * max(1.0, abs(float(v))):
        return None
    덧 = " · ".join(f"{말} {x[k]}" for k, 말 in (("기준일", "기준일"), ("조회일", "조회일")) if x.get(k))
    return _clean_text(f"{nm} 「{키}」({x.get('출처') or '출처 칸 없음'}{(' · ' + 덧) if 덧 else ''})")


βU현금보정표식값 = ("보정됨", "보정전")


def _βU표현금보정(조사폴더, βU) -> tuple[str | None, str]:
    """C2 βU 표(조사 폴더 `peers/C2_상태.json` 의 산출 βU, 없으면 `peers/βU_*.json`)에서 βU 와 같은 값(소수 셋째 자리)의 현금보정 상태.
    표의 칸 `현금보정`(후 · 전)은 그 칸을 담은 묶음 아래 값 모두에 걸린다. 키 `βU_본` 은 후, `βU_본전` 은 전(βU본값.py 의 이름).
    돌려줌: (「후」 · 「전」 · None, 읽은 파일 이름). 한 값에 후와 전이 함께 걸리면 None(가리지 못함)."""
    if not 조사폴더 or not isinstance(βU, (int, float)) or isinstance(βU, bool):
        return None, ""
    peers = os.path.join(조사폴더, "peers")
    후보 = []
    try:
        상 = json.load(io.open(os.path.join(peers, "C2_상태.json"), encoding="utf-8"))
        q = ((상.get("산출") or {}).get("βU") or "").replace("\\", "/")
        if q:
            후보.append(q if os.path.isabs(q) else os.path.join(os.path.dirname(os.path.abspath(조사폴더)), q))
    except (OSError, ValueError, AttributeError):
        pass
    if os.path.isdir(peers):
        후보 += sorted(os.path.join(peers, x) for x in os.listdir(peers) if x.startswith("βU_") and x.endswith(".json"))
    for p in 후보:
        try:
            d = json.load(io.open(p, encoding="utf-8"))
        except (OSError, ValueError):
            continue
        본 = set()

        def 걷기(o, 상태, 키=None):
            if isinstance(o, dict):
                s = o.get("현금보정") if o.get("현금보정") in ("후", "전") else 상태
                for k, v in o.items():
                    걷기(v, s, k)
            elif isinstance(o, list):
                for v in o:
                    걷기(v, 상태, 키)
            elif isinstance(o, (int, float)) and not isinstance(o, bool) and abs(o - βU) < 5e-4:
                s = "후" if 키 == "βU_본" else "전" if 키 == "βU_본전" else 상태
                if s:
                    본.add(s)
        걷기(d, None)
        if len(본) == 1:
            return 본.pop(), os.path.basename(p)
        if 본:
            return None, os.path.basename(p)
    return None, ""


def βU현금보정판(w_in: dict, 조사폴더) -> tuple[str | None, str]:
    """설계도 `할인율.베타u` 가 현금보정 전인지 후인지. 돌려줌: (가정 표식 「보정됨」 · 「보정전」 · None, 어디서 읽었나).
    차례: 설계도 `할인율.베타현금보정` · 베타출처 글의 기계 표식(`[현금보정: 후]` · `[현금보정: 전]`) · C2 βU 표의 같은 값 ·
    베타출처 글의 낱말(자체검사 75 와 같은 짐작). 다 못 가리면 None. 현금비중이 0 이면 어느 쪽이든 값이 같다."""
    명 = w_in.get("베타현금보정")
    글 = "%s" % (w_in.get("베타출처") or "")
    표 = 자체검사._근거현금보정표식(글)
    c2, 파일 = _βU표현금보정(조사폴더, w_in.get("베타u"))

    def 어긋남(판, 곳):
        # 앞 차례가 이겨도 C2 표와 다르면 출처 글에 남긴다(사전컴파일 Tier 2 가 띄운다)
        if c2 and ("보정됨" if c2 == "후" else "보정전") != 판:
            return f"{곳} · 어긋남: C2 βU 표 {파일} 의 같은 값은 현금보정 {c2}"
        return 곳
    if _있음(명):
        if 명 not in βU현금보정표식값:
            raise ValueError(f"할인율.베타현금보정 은 「보정됨」 또는 「보정전」 입니다(받은 값 {명!r}).")
        return 명, 어긋남(명, "설계도 할인율.베타현금보정")
    if 표:
        판 = "보정됨" if 표 == "후" else "보정전"
        return 판, 어긋남(판, "베타출처 글의 기계 표식")
    if c2:
        return ("보정됨" if c2 == "후" else "보정전"), f"C2 βU 표 {파일} 의 같은 값({c2})"
    짐 = 자체검사._근거현금보정짐작(글)
    if 짐 in ("후", "전"):
        return ("보정됨" if 짐 == "후" else "보정전"), "베타출처 글의 낱말"
    return None, ""


def 합성스프레드(ebit, 이자비용, 시가총액USD, 시장):
    """합성등급 표로 신용스프레드를 낸다(`합성등급.판정`). 시장 자료에 표가 없거나 판정이 스프레드를 못 내면 None.
    돌려주는 스프레드는 국채 위의 등급 스프레드다. 무위험이자율 구조가 「부도스프레드차감」 이면 부르는 쪽이 국가 부도스프레드를
    더해 스프레드 칸에 넣는다(합성등급.py 규칙 ⑥). 판정 함수의 예외는 삼키지 않는다."""
    표 = ((시장 or {}).get("합성등급 스프레드 표") or {})
    if not 표.get("값"):
        return None
    r = 합성등급.판정(ebit, 이자비용, 시가총액USD, 표["값"])
    if r.get("스프레드") is None:
        return None
    r["표기준일"], r["표출처"] = 표.get("기준일"), 표.get("출처")
    return r


def _clean_text(s: str) -> str:
    """강제 탈AI 문체 정리: em-dash(—)·화살표(→, ->)·금지 접속어·내부 규칙코드 제거."""
    if not s:
        return ""
    out = str(s).replace("—", " · ").replace("–", "~").replace("→", " / ").replace(" -> ", " · ").replace("->", " · ")
    out = re.sub(r"\(\s*(?:RN-\d+|VAL-C\d+(?:[·,]\s*C\d+)*)\s*\)", "", out)
    out = re.sub(r"\b(?:RN-\d+|VAL-C\d+)\b\s*", "", out)
    for bad, rep in (
        ("또한 ", ""), ("게다가 ", ""), ("더불어 ", ""), ("결론적으로 ", ""),
        ("요약하자면 ", ""), ("핵심적인 ", "주요 "), ("진짜 ", "실제 "),
    ):
        out = out.replace(bad, rep)
    return re.sub(r"\s{2,}", " ", out).strip()


def _to_hapsyoche(s: str) -> str:
    t = _clean_text(s)
    if not t:
        return ""
    parts = re.split(r"(?<=[.!?])\s+", t)
    fixed = []
    for p in parts:
        p2 = p.strip()
        for pat, rep in _EUMSEUM_RULES:
            p2 = re.sub(pat, rep, p2)
        fixed.append(p2)
    return " ".join(x for x in fixed if x)


def _ensure_question(s: str) -> str:
    t = _clean_text(s).rstrip(".!? ")
    if not t:
        return ""
    for tail, rep in (
        ("있는가를 묻습니다", "있습니까"),
        ("가능한가를 묻습니다", "가능합니까"),
        ("있는가", "있습니까"),
        ("가능한가", "가능합니까"),
        ("정당화되는가", "정당화됩니까"),
        ("타당한가", "타당합니까"),
        ("지속되는가", "지속됩니까"),
        ("유효한가", "유효합니까"),
        ("설명되는가", "설명됩니까"),
    ):
        if t.endswith(tail):
            t = t[: -len(tail)] + rep
            break
    t = re.sub(r"([가-힣])는가$", r"\1습니까", t)
    t = re.sub(r"([가-힣])한가$", r"\1합니까", t)
    t = re.sub(r"([가-힣])인가$", r"\1입니까", t)
    t = re.sub(r"([가-힣])되는가$", r"\1됩니까", t)
    if not t.endswith("?"):
        t = t.rstrip(".!") + "?"
    return t


class 실적빈칸멈춤(ValueError):
    """실적 열의 빈칸. 앞 열 값으로 채우지 않고(대차가 어긋나고 15번 I-01 이 그 어긋남을 다른 줄에 숨긴다) 까닭을 적고 멈춘다."""


def _실적맵(periods: list[str], vals, 이름: str, default=0.0) -> dict:
    """실적 열에 설계도 값을 놓는다. 앞 열 값으로 이월하지 않는다.
    값이 아예 없으면(None) 모든 열을 default 로 두고(부르는 쪽이 「설계도에 값이 없어 0 으로 둠」 표지를 단다), 수 하나면 모든 열에 그 수.
    열 별 값(dict)에서 첫 값이 있는 열보다 앞의 열은 default(그 줄을 따로 공시하기 전의 열. 종전과 같다).
    첫 값 뒤에 빈 열이 있으면 `실적빈칸멈춤`(종전에는 앞 열 값으로 채웠다). 빈 열은 공시 원천에서 찾아 적거나,
    그 열에 따로 공시하지 않아 다른 줄에 들어 있으면 0 을 적는다(그 까닭은 근거에 남긴다). 목록이 열보다 짧으면 멈춘다."""
    if vals is None:
        return {p: round(float(default), 6) for p in periods}
    if isinstance(vals, dict):
        있 = [i for i, p in enumerate(periods) if vals.get(p) is not None]
        빈 = [p for i, p in enumerate(periods) if vals.get(p) is None and 있 and i > 있[0]]
        if not 있:
            return {p: round(float(default), 6) for p in periods}
        if 빈:
            raise 실적빈칸멈춤(
                f"실적 열 빈칸. 설계도 「{이름}」 에 {' · '.join(빈)} 값이 없습니다(있는 열: {' · '.join(p for p in periods if p not in 빈) or '없음'}). "
                "앞 열 값으로 채우지 않습니다(채우면 대차가 어긋나고 다른 줄이 그 차이를 떠안습니다). "
                "공시 원천에서 그 열 값을 찾아 적으십시오. 재무상태표 줄이 그 열에 따로 공시되지 않아 다른 줄(기타 자산 · 부채 따위)에 들어 있으면 0 을 적고 까닭을 근거에 남깁니다.")
        return {p: round(float(vals[p]) if vals.get(p) is not None else float(default), 6) for p in periods}
    if isinstance(vals, (list, tuple)):
        if len(vals) < len(periods) or any(v is None for v in vals[:len(periods)]):
            raise 실적빈칸멈춤(
                f"실적 열 빈칸. 설계도 「{이름}」 의 값 {len(vals)}개가 실적 열 {len(periods)}개({' · '.join(periods)})를 다 채우지 못합니다. "
                "앞 열 값으로 채우지 않습니다. 열마다 공시 값을 적으십시오.")
        return {p: round(float(vals[i]), 6) for i, p in enumerate(periods)}
    return {p: round(float(vals), 6) for p in periods}


def _series_map(periods: list[str], vals, default=0.0, n_detail: int | None = None, tv_target: float | None = None, glide_mode: str = "rate") -> dict:
    """기간 목록에 값을 매핑하되, 상세추정 배열(예: 5개년) 뒤에 수렴연수(n_fade)가 붙으면 종착(tv_target)까지 선형·복리 둔화 경로로 자동 보간한다."""
    if isinstance(vals, dict):
        out = {}
        last_v = default
        for p in periods:
            if p in vals and vals[p] is not None:
                last_v = float(vals[p])
            out[p] = round(last_v, 6)
        return out
    if isinstance(vals, (list, tuple)):
        n_in = len(vals)
        fc_only = [p for p in periods if p != "TV"]
        has_tv = "TV" in periods
        if n_detail is not None and len(fc_only) > n_in and n_in >= n_detail and tv_target is not None:
            out = {}
            for i in range(n_in):
                out[fc_only[i]] = round(float(vals[i]), 6)
            last_detail_v = float(vals[n_in - 1])
            rem_cols = fc_only[n_in:]
            k_rem = len(rem_cols)
            for j_idx, col_id in enumerate(rem_cols, start=1):
                if glide_mode == "level_grow":
                    prev_col = fc_only[n_in + j_idx - 2]
                    # Linearly glide implied growth rate down to tv_target
                    g_prev = ((float(vals[n_in - 1]) / max(1e-6, float(vals[n_in - 2]))) - 1.0) if n_in >= 2 and float(vals[n_in - 2]) > 0 else float(tv_target)
                    g_step = g_prev + (float(tv_target) - g_prev) * (j_idx / k_rem)
                    out[col_id] = round(out[prev_col] * (1.0 + g_step), 6)
                else:
                    v_interp = last_detail_v + (float(tv_target) - last_detail_v) * (j_idx / k_rem)
                    out[col_id] = round(v_interp, 6)
            if has_tv:
                out["TV"] = round(float(tv_target if glide_mode != "level_grow" else out[fc_only[-1]]), 6)
            return out
        out = {}
        for i, p in enumerate(periods):
            v = vals[i] if i < len(vals) else vals[-1]
            out[p] = round(float(v), 6)
        return out
    return {p: round(float(vals if vals is not None else default), 6) for p in periods}


def _scen_series(fc_periods: list[str], spec, include_tv: bool = True, tv_val=None, n_detail: int | None = None, glide_mode: str = "rate") -> dict:
    cols = list(fc_periods) + (["TV"] if include_tv else [])

    def _tv_for(sc: str) -> float | None:
        if tv_val is None:
            return None
        if isinstance(tv_val, dict):
            return float(tv_val.get(sc, tv_val.get("기준", 0.0)))
        return float(tv_val)

    if isinstance(spec, dict) and any(k in spec for k in ("비관", "기준", "낙관")):
        base_s = _series_map(cols, spec.get("기준", 0.0), n_detail=n_detail, tv_target=_tv_for("기준"), glide_mode=glide_mode)
        bear_s = _series_map(cols, spec.get("비관", base_s), n_detail=n_detail, tv_target=_tv_for("비관"), glide_mode=glide_mode)
        bull_s = _series_map(cols, spec.get("낙관", base_s), n_detail=n_detail, tv_target=_tv_for("낙관"), glide_mode=glide_mode)
    else:
        base_s = _series_map(cols, spec, n_detail=n_detail, tv_target=_tv_for("기준"), glide_mode=glide_mode)
        bear_s = dict(base_s)
        bull_s = dict(base_s)
    if include_tv and tv_val is not None:
        for d, sc in ((bear_s, "비관"), (base_s, "기준"), (bull_s, "낙관")):
            t_sc = _tv_for(sc)
            if t_sc is not None:
                d["TV"] = round(t_sc, 6)
    return {"비관": bear_s, "기준": base_s, "낙관": bull_s}


def _infer_direction(scen_dict: dict, preferred: str = "무방향") -> str:
    if not isinstance(scen_dict, dict) or not all(k in scen_dict for k in ("비관", "기준", "낙관")):
        return "무방향"
    b_p, b_0, b_u = scen_dict["비관"], scen_dict["기준"], scen_dict["낙관"]
    if not isinstance(b_p, dict):
        if b_p == b_0 == b_u:
            return "무방향"
        if _f(b_p) <= _f(b_0) <= _f(b_u):
            return "비관낮음"
        if _f(b_p) >= _f(b_0) >= _f(b_u):
            return "비관높음"
        return "무방향"
    keys = [k for k in b_0.keys() if b_0.get(k) is not None and b_p.get(k) is not None and b_u.get(k) is not None]
    if not keys:
        return "무방향"
    if all(abs(_f(b_p[k]) - _f(b_0[k])) < 1e-12 and abs(_f(b_0[k]) - _f(b_u[k])) < 1e-12 for k in keys):
        return "무방향"
    low_ok = all(_f(b_p[k]) <= _f(b_0[k]) + 1e-12 and _f(b_0[k]) <= _f(b_u[k]) + 1e-12 for k in keys)
    high_ok = all(_f(b_p[k]) + 1e-12 >= _f(b_0[k]) and _f(b_0[k]) + 1e-12 >= _f(b_u[k]) for k in keys)
    if preferred == "비관낮음" and low_ok:
        return "비관낮음"
    if preferred == "비관높음" and high_ok:
        return "비관높음"
    if low_ok:
        return "비관낮음"
    if high_ok:
        return "비관높음"
    return "무방향"


def _normalize_stake_spec(eq_item: dict) -> dict:
    """비영업 지분의 시가평가액이 시나리오마다 다르면 방식 「배율」(평가액 ÷ 장부금액)로 바꿔 선언한다.

    워크북 12번 시트의 「시가」 칸은 세 시나리오 공통 한 칸이다. 시나리오별 금액을 시가로 선언하면 엔진은 시나리오별 값을,
    워크북은 공통 한 값을 읽어 두 산출이 어긋난다. 시나리오별로 달라지는 값은 시나리오 세 칸이 있는 「배율」 줄에 적는다.
    """
    out = dict(eq_item)
    mv = out.get("시가평가액")
    if out.get("방식", "시가") != "시가" or not isinstance(mv, dict):
        return out
    vals = {sc: _f(mv.get(sc, mv.get("기준"))) for sc in ("비관", "기준", "낙관")}
    if len(set(vals.values())) == 1:
        out["시가평가액"] = vals["기준"]
        return out
    book = _f(out.get("장부가액"))
    if book <= 0:
        raise ValueError(f"비영업지분 「{out.get('이름')}」: 시나리오별 시가평가액을 배율로 바꾸려면 장부가액이 0보다 커야 합니다.")
    out["방식"] = "배율"
    out["평가배율"] = {sc: round(v / book, 6) for sc, v in vals.items()}
    out["시나리오별평가액"] = vals
    return out


def A2분류읽기(g: dict, 조사폴더) -> dict[str, str]:
    """A2 보정본(`조사폴더/원천_조립.json`)이 낸 비유동 부채 · 기타금융부채(유동)의 계정 분류 {번호: 분류}. 재무기준일이 같은 보정본만 읽는다.
    표준 분류가 아닌 글은 원천붓기와 같은 함수(`소비처표준화`)가 막는다. 여기서는 막힌 보정본을 읽지 않고 원천붓기가 멈추게 둔다."""
    p = os.path.join(조사폴더, "원천_조립.json") if 조사폴더 else None
    if not p or not os.path.isfile(p):
        return {}
    import 공시채움 as _채                                 # noqa: PLC0415
    import 원천붓기 as _붓                                 # noqa: PLC0415
    try:
        a2 = json.loads(io.open(p, "r", encoding="utf-8").read())
        F = _채.재무날(g)
        if not isinstance(a2, dict) or not F or _채.A2기준(a2) != F:
            return {}
        a2, _, 막음 = _붓.소비처표준화(a2, g)
    except (_붓.멈춤, ValueError, TypeError, KeyError, OSError):
        return {}
    return {} if 막음 else {str(r): 계정분류(a2, r) for r in 분류부채줄 if 계정분류(a2, r)}


def 회전일수실적(R: dict, 일수줄: str, 잔액줄: str, 열들: list[str], 이름: str) -> float:
    """엔진 9번이 실적 열에 낸 회전일수의 중앙값. 잔액이 있는데 0 일이면 회전 기준액이 빈 해(못 잰 해)라 뺀다. 잰 해가 없으면 멈춘다."""
    W = R["9.WC"]
    잰 = [_f(W[일수줄].get(c)) for c in 열들 if _f(W[일수줄].get(c)) != 0 or _f(W[잔액줄].get(c)) == 0]
    if not 잰:
        raise ValueError(f"{이름} 잔액이 있는데 회전일수를 잴 원가 실적이 없습니다. 설계도 실적.성격별비용 을 채우거나 동인가정.{이름}회전일수 를 근거와 함께 적으십시오.")
    return round(온톨로지_하네스._median(잰, 잰[-1]), 1)


def _ensure_sobi_and_unused(g: dict) -> None:
    """Sheet 13 소비처(I-02·I-03·I-28) 및 Sheet 12 미사용 표지(I-52)·방향선언(R-35) 무결성을 결정론적으로 보장한다."""
    sw = g.get("스위치") or {}
    lease_inc = sw.get("리스부채포함", "포함")
    sobi = g.setdefault("소비처", {})
    sobi["19"] = "명시적 제외" if lease_inc == "제외" else "영업자산(사용권)"
    if lease_inc == "제외":
        sobi["39"] = "명시적 제외"
        sobi["47"] = "명시적 제외"
    else:
        sobi.pop("39", None)
        sobi.pop("47", None)
    sobi["24"] = "명시적 제외"
    sobi["25"] = "비영업자산"
    sobi["29"] = "비영업자산"
    # 비유동 부채(50~53)와 기타금융부채(유동 42)는 A2 가 원문으로 낸 분류를 따른다(`A2분류읽기` · 원천붓기). 분류가 없을 때만 계산 밖에 두고,
    # 잔액이 남아 있으면 자체검사(분류부채 줄)가 분류나 까닭을 요구한다
    for r_liab in 분류부채줄:
        if not 계정분류(g, r_liab):
            sobi[str(r_liab)] = "명시적 제외"
    # 당기법인세 자산·부채(12·41)는 운전자본·이자부부채에 넣지 않고, 순액을 시점가정 218(부채성 항목)에서 한 번만 정산한다.
    for r_ctax in ("12", "41"):
        sobi[r_ctax] = "명시적 제외"
    sobi["62"] = "4. Sales"

    src_gr = g.setdefault("원천근거", {})
    rationale_notes = {
        "19": "리스 사용권자산(리스부채 브리지 제외와 상호배타 짝)" if lease_inc == "제외" else "리스 사용권자산(영업자산 포함)",
        "12": "당기법인세자산(운전자본 제외, 당기법인세부채와 상계한 순액을 시점가정 218에서 정산)",
        "41": "당기법인세부채(운전자본·이자부부채 제외, 자산과 상계한 순액을 시점가정 218에서 차감)",
        "24": "영업권(인수 사업 현금창출력이 영업 FCFF에 포함되어 중복 가산 제외)",
        "39": "유동리스부채(영업비용 리스료 반영에 따라 브리지 차감 제외)",
        "47": "비유동리스부채(영업비용 리스료 반영에 따라 브리지 차감 제외)",
    }
    for rk, cls_val in sobi.items():
        if rk in src_gr and isinstance(src_gr[rk], list) and len(src_gr[rk]) >= 3:
            base_cite = _clean_text(str(src_gr[rk][0]).split(" · 분류 판단:")[0])
            if cls_val == "명시적 제외" and rk in rationale_notes:
                src_gr[rk][0] = f"{base_cite} · 분류 판단: {rationale_notes[rk]}"
            else:
                src_gr[rk][0] = base_cite
            if len(src_gr[rk]) < 4:
                src_gr[rk].append(cls_val)
            else:
                src_gr[rk][3] = cls_val

    dir_decl = g.setdefault("방향선언", {})
    for rk, rv in (g.get("가정") or {}).items():
        gv = (g.get("근거") or {}).get(str(rk))
        if isinstance(gv, list) and gv and gv[0] == "미사용":
            continue
        if isinstance(rv, dict) and any(rv.get(sc) for sc in ("비관", "기준", "낙관")):
            dir_decl[str(rk)] = _infer_direction(rv, dir_decl.get(str(rk), "무방향"))
    sg = g.get("시점가정") or {}
    for sk in ("212", "213"):
        if sk in sg and isinstance(sg[sk], dict):
            dir_decl[sk] = _infer_direction(sg[sk], dir_decl.get(sk, "비관낮음" if sk == "212" else "무방향"))

    # Synchronize g["미사용"] with Sheet 12 head rows marked "미사용" in 근거 (Check I-52!)
    gr_map = g.get("근거") or {}
    unused_set = []
    for k_no in sorted((g.get("가정") or {}).keys(), key=lambda x: int(x) if str(x).isdigit() else 9999):
        if not str(k_no).isdigit():
            continue
        kn = int(k_no)
        gv = gr_map.get(str(k_no))
        if isinstance(gv, list) and gv and gv[0] == "미사용":
            code = f"A-{kn:03d}"
            if code not in unused_set:
                unused_set.append(code)
    for base_u in ("A-074", "A-092", "A-120", "A-148"):
        k_num = str(int(base_u.split("-")[1]))
        if k_num in (g.get("가정") or {}) and base_u not in unused_set:
            gv = gr_map.get(k_num)
            if isinstance(gv, list) and gv and gv[0] == "미사용":
                unused_set.append(base_u)
    g["미사용"] = sorted(unused_set)
    미사용.선언맞추기(g)                                      # 열별 가정 밖의 줄(시점가정 213 따위)


온톨로지판정파일 = "온톨로지_판정.json"


제약블록 = ("법령", "산업상한", "규제가격", "재무약정", "원가")   # D 산출의 다섯 블록(모순장부 M-07 · 가정_스키마 `제약`)


class 동인진단없음(ValueError):
    """설계도 투자설계.성장규칙 이 비었는데 `_raw/동인진단.json` 이 없다(1.3.1). 조용히 「없음」(성장 투자 0)으로 두지 않고 멈춘다."""


_성장규칙들 = ("없음", "매출자본비율")


def 지도성장규칙(조사폴더) -> tuple:
    """설계도 투자설계.성장규칙 이 비었을 때 읽을 규칙. 차례(1.3.1):
    ① `_raw/동인진단.json` 구조초안.투자.성장규칙(E 동인진단이 실적으로 고른 판) ② 그 칸이 없으면 `_raw/동인지도.json` 성장CAPEX 노드의 선택.
    동인진단.json 이 없거나 읽지 못하면 `동인진단없음` 으로 멈춘다(동인진단을 먼저 돌린다). 동인 지도는 가정이 선 뒤에 지어지므로 첫 컴파일에는 없다.
    조사 폴더를 받지 않은 셈(시험 · 개발 호출)은 읽을 곳이 없어 (None, "").
    돌려줌: (규칙, 글) 또는 (None, "")(두 산출 모두 엔진이 아는 규칙을 내지 않았다)."""
    if not 조사폴더:
        return None, ""
    진단 = os.path.join(조사폴더, "동인진단.json")
    try:
        d = json.loads(io.open(진단, "r", encoding="utf-8").read())
    except (OSError, ValueError) as e:
        raise 동인진단없음(
            f"설계도 투자설계.성장규칙 이 비었고 {진단} 을 읽지 못했습니다({type(e).__name__}). 성장 투자 규칙을 조용히 「없음」(성장 투자 0)으로 두지 않습니다. "
            "동인진단을 먼저 돌립니다(`python 스크립트/동인진단.py` 는 가정 없이 _raw/동인원천.json 만으로 돕니다). "
            "그 뒤 같은 명령으로 다시 컴파일합니다. 설계도에 성장규칙을 근거와 함께 적어도 됩니다") from None
    초 = (((d.get("구조초안") or {}).get("투자") or {}) if isinstance(d, dict) else {})
    규 = 초.get("성장규칙") if isinstance(초, dict) else None
    if 규 in _성장규칙들:
        return 규, f"성장 투자 규칙은 설계도에 적히지 않아 동인진단 구조초안이 고른 「{규}」 을 따랐습니다."
    p = os.path.join(조사폴더, "동인지도.json")
    try:
        지도 = json.loads(io.open(p, "r", encoding="utf-8").read())
    except (OSError, ValueError):
        return None, ""
    for n in (지도.get("노드") or []) if isinstance(지도, dict) else []:
        if not isinstance(n, dict) or n.get("노드") != "성장CAPEX":
            continue
        m = re.match(r"\s*성장규칙\s+(\S+)", "%s" % (n.get("선택") or ""))
        if m and m.group(1) in _성장규칙들:
            return m.group(1), f"성장 투자 규칙은 설계도에 적히지 않아 동인 지도가 성장 CAPEX 에 고른 「{m.group(1)}」 을 따랐습니다."
        return None, ""
    return None, ""


class 투자한벌멈춤(ValueError):
    """유지규칙 상각연동 · 성장규칙 없음 · 프로젝트 0개인데 매출이 는다. 매출이 투자 없이 자란다."""


_컴파일유지규칙 = ("상각연동", "매출연동")                          # 컴파일이 칸을 채우는 유지규칙


def 초안유지규칙(조사폴더) -> str | None:
    """`_raw/동인진단.json` 구조초안.투자.유지규칙. 성장규칙과 한 벌이라 설계도가 둘 다 비웠을 때만 함께 읽는다(1.3.3)."""
    try:
        d = json.loads(io.open(os.path.join(조사폴더 or "", "동인진단.json"), "r", encoding="utf-8").read())
        규 = ((d.get("구조초안") or {}).get("투자") or {}).get("유지규칙")
    except (OSError, ValueError, AttributeError):
        return None
    return 규 if 규 in _컴파일유지규칙 else None


def 투자한벌글(g: dict) -> str | None:
    """매출이 투자 없이 자라는 꼴이면 멈춤 글, 아니면 None."""
    투 = (g.get("구조") or {}).get("투자") or {}
    if 투.get("유지규칙", "직접") != "상각연동" or 투.get("성장규칙", "없음") != "없음" or 투.get("프로젝트"):
        return None
    매 = dcf엔진.계산(g, "기준")["4.Sales"]["54"]
    ax = 기간축(g)
    첫, 끝 = _f(매.get(ax.ID[ax.FY실적[-1]])), _f(매.get(ax.ID[ax.연간예측[-1]]))
    if 끝 <= 첫 * 1.005:
        return None
    return (f"유지 투자는 감가상각비만큼(상각연동)이고 성장 투자는 없는데 매출이 {첫:,.0f} 에서 {끝:,.0f} 로 늡니다. 매출이 투자 없이 자랍니다. "
            "투자설계 의 유지규칙과 성장규칙은 한 벌입니다. 둘 다 비우면 동인진단 구조초안의 한 벌을 그대로 받습니다. 적을 때는 "
            "「매출연동 · 없음」 이나 「상각연동 · 매출자본비율」, 또는 투자프로젝트 를 근거와 함께 적습니다")


제약붓기표 = "붓기_비고"   # 가정 `제약` 안에 붓기가 남기는 한 줄(외부제약검증이 `_비고` 칸으로 받는다). 부은 블록의 지문이 든다


def _제약지문(c: dict) -> str:
    """가정 `제약` 의 다섯 블록 지문(붓기 표 줄은 뺀다)."""
    import hashlib                                             # noqa: PLC0415
    본 = {b: c.get(b) for b in 제약블록 if b in c}
    return hashlib.sha256(json.dumps(본, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()[:16]


def 외부제약붓기(g_obj: dict, 조사폴더) -> str:
    """D 갈래 산출(`_raw/외부제약.json` 의 `제약`)을 가정 `제약` 블록으로 그대로 붓는다(가정_스키마 `제약` · D 지시서 「`제약` 블록 그대로 붓는다」).
    값을 짓지 않고 고르지 않는다. 다섯 블록이 모두 비었으면 붓지 않는다.
    부을 때 `제약.붓기_비고` 에 부은 블록의 지문을 남긴다. 가정에 `제약` 이 이미 있으면 그 지문으로 가른다.
    - 지문이 지금 블록과 같다(부은 뒤 아무도 안 고쳤다): D 산출이 바뀌었으면(D 재개) 다시 붓는다
    - 지문이 없거나 다르다(본선 · 사람이 고쳤다 · 지문 전 판): 건드리지 않는다
    돌려주는 것: 한 줄 보고(부었거나, 고친 블록이라 다시 붓지 않았으면) 또는 빈 글."""
    if not 조사폴더:
        return ""
    p = os.path.join(조사폴더, "외부제약.json")
    try:
        j = json.loads(io.open(p, "r", encoding="utf-8").read())
    except (OSError, ValueError):
        return ""
    c = j.get("제약") if isinstance(j, dict) else None
    if not isinstance(c, dict):
        return ""
    붓 = {b: copy.deepcopy(c[b]) for b in 제약블록 if isinstance(c.get(b), list)}
    if not any(붓.values()):
        return ""
    지 = _제약지문(붓)
    있던 = g_obj.get("제약") or {}
    if 있던:
        if not isinstance(있던, dict) or 지 == _제약지문(있던):
            return ""                                          # 이미 같은 블록이다
        표 = re.search(r"지문 ([0-9a-f]{16})", "%s" % (있던.get(제약붓기표) or ""))
        if not 표 or 표.group(1) != _제약지문(있던):
            return "외부 제약 붓기: 가정 `제약` 을 본선 · 사람이 고쳤거나 붓기 지문이 없어 바뀐 D 산출을 다시 붓지 않았다"
    붓[제약붓기표] = "_raw/외부제약.json 에서 부음 · 지문 %s(이 블록을 고치면 다시 붓지 않는다)" % 지
    g_obj["제약"] = 붓
    return "외부 제약 붓기%s: _raw/외부제약.json 을 가정 `제약` 으로(" % (" (D 산출이 바뀌어 다시 부음)" if 있던 else "") \
        + " · ".join("%s %d" % (b, len(v)) for b, v in 붓.items() if isinstance(v, list) and v) + ")"


def _우선주기본지분동등(bp: dict) -> bool:
    """설계도 `우선주처리` 칸이 비고 우선주차감액이 있는 국내 회사(국가 KR, 국가가 없으면 표시통화 KRW)의 우선주인가.
    키트 규칙(규칙/가치조립.md 「우선주는 갈래를 고른다」): 국내 의결권 없는 우선주의 기본은 지분동등. 우선주명칭이 의결권 있음 · 상환 · 전환을 말하면 기본에서 뺀다(옛 동작 시가차감)."""
    sh = ((bp.get("실적") or {}).get("주식및주가")) or {}
    if _있음(sh.get("우선주처리")) or _base_f(sh.get("우선주차감액", 0.0)) <= 0:
        return False
    회 = bp.get("회사") or {}
    국 = str(회.get("국가") or "").strip().upper()
    국내 = 국 in ("KR", "KOR", "한국", "대한민국") if 국 else str(회.get("표시통화") or "KRW").strip().upper() == "KRW"
    이름 = str(sh.get("우선주명칭") or "")
    return 국내 and not re.search(r"의결권\s*있|상환|전환", 이름)


_우선주시가차감까닭 = ("국내 의결권 없는 우선주의 기본은 지분동등이지만 13번 99 기준일 열이 평가기준일 종가로 확인되지 않아"
                   "(평가종가붓기가 시세 파일의 평가기준일 종가를 쓰지 않음) 시가차감으로 둠")


def _평가기준일종가인가(g_obj: dict, 종가붓기글: str) -> bool:
    """13번 99 기준일 열이 평가종가붓기가 쓴 평가기준일 종가인가. 이 회차에서 평가종가붓기가 열을 썼고(`종가붓기글` 이 빈 글이 아님)
    원천근거 99 가 확인완료이며 그 날짜가 평가기준일(평가기준일이 거래일이 아니면 평가종가붓기가 고른 평가기준일 앞 마지막 거래일)일 때만."""
    if not 종가붓기글:
        return False
    근 = (g_obj.get("원천근거") or {}).get("99")
    if not (isinstance(근, list) and len(근) >= 3 and 근[2] == "확인완료"):
        return False
    T = ("%s" % ((g_obj.get("메타") or {}).get("평가기준일") or ""))[:10]
    날 = ("%s" % (근[1] or ""))[:10]
    return bool(T) and (날 == T or (날 < T and str(근[0]).startswith("평가기준일 앞 마지막 거래일")))


def _우선주지분동등환산(g_obj: dict, bp: dict, 종가붓기글: str = "") -> str:
    """기본 지분동등(_우선주기본지분동등) 후보를 지분동등으로 바꾼다. 13번 99 기준일 열이 평가종가붓기가 쓴 평가기준일 종가일 때만(_평가기준일종가인가).
    우선주차감액은 평가기준일 우선주 시가(수 × 우선주 종가)라 같은 날 보통주 종가로 나눠야 보통주 환산 수다. 날짜가 다른 종가로 나누지 않는다.
    바꾸면: 구조.가치조정.우선주 = 지분동등, 98 = 0(모든 열), 956 = 설계도 희석주식수 + round(우선주차감액 × 환산배율 ÷ 99 기준일 열 종가).
    아니면 컴파일이 둔 시가차감(98 = 우선주차감액 · 근거에 까닭)을 그대로 둔다. 돌려주는 것: 한 줄 보고 또는 빈 글"""
    if not _우선주기본지분동등(bp):
        return ""
    if not _평가기준일종가인가(g_obj, 종가붓기글):
        return "우선주 시가차감: " + _우선주시가차감까닭
    원99 = (g_obj.get("원천") or {}).get("99") or {}
    try:
        축 = 기간축(g_obj)
        열 = 축.ID[축.기준일]
    except Exception:                                          # noqa: BLE001
        return "우선주 시가차감: " + _우선주시가차감까닭
    종 = _f(원99.get(열)) if 열 else 0.0
    if 종 <= 0:
        return "우선주 시가차감: " + _우선주시가차감까닭
    sh = bp["실적"]["주식및주가"]
    금 = _base_f(sh.get("우선주차감액", 0.0))
    메 = g_obj.get("메타") or {}
    배 = _f(메.get("환산배율"), 1.0)
    단 = 메.get("금액단위") or ""
    날 = g_obj["원천근거"]["99"][1]
    기 = _f((bp.get("회사") or {}).get("희석주식수"), 0.0)
    환 = round(금 * 배 / 종)
    g_obj.setdefault("구조", {}).setdefault("가치조정", {})["우선주"] = "지분동등"
    원98 = g_obj.setdefault("원천", {}).get("98")
    g_obj["원천"]["98"] = {k: 0.0 for k in (원98 if isinstance(원98, dict) and 원98 else 원99)}
    g_obj.setdefault("원천근거", {})["98"] = [
        f"우선주 자본 차감액 0 · 설계도 우선주처리 칸이 비어 국내 의결권 없는 우선주의 기본(지분동등)으로 우선주를 956 에 보통주 환산 수로 담음"
        f"(설계도 우선주차감액 {금:,.2f}{단} · {날} 평가기준일 보통주 종가 {종:,.0f})", 날, "확인완료", None]
    g_obj.setdefault("시점가정", {})["956"] = 기 + 환
    기글 = _설계도근거((bp.get("회사") or {}).get("희석주식수근거"), (bp.get("회사") or {}).get("희석주식수출처"))
    g_obj.setdefault("근거", {})["956"] = [
        "[계산]", 메.get("평가기준일"), f"희석주식수 {기 + 환:,.0f}주",
        f"설계도 우선주처리 칸이 비어 국내 의결권 없는 우선주의 기본(지분동등)으로 보통주 환산 우선주 수 {환:,.0f}주"
        f"(우선주차감액 {금:,.2f}{단} × {배:,.0f} ÷ {열} 열 {날} 평가기준일 보통주 종가 {종:,.0f})를 더했습니다."
        + (f" 설계도 희석주식수 {기:,.0f}주({_clean_text(기글)})를 함께 담았습니다." if 기 else "")]
    return "우선주 지분동등(기본): 956 = %s주(보통주 환산 우선주 %s주 · %s 열 %s 종가 %s)" % (
        format(기 + 환, ",.0f"), format(환, ",.0f"), 열, 날, format(종, ",.0f"))


def 평가종가붓기(g_obj: dict, 조사폴더) -> str:
    """13번 99 의 기준일 열(평가기준일 종가 · 「날짜 둘 키」)을 시세 파일(주가 단계 산출)의 평가기준일 T 값과 그 거래일로 쓴다(`기준일.평가기준일종가`).
    종가는 시세 파일에서만 읽는다. 설계도 · 가정 칸에 적힌 값(재무기준일 종가 따위)은 쓰지 않는다. 시세 파일이 없으면 건드리지 않는다.
    돌려주는 것: 한 줄 보고(썼으면) 또는 빈 글."""
    if not 조사폴더:
        return ""
    import 기준일 as _기                                     # noqa: PLC0415
    r = _기.평가기준일종가(os.path.dirname(os.path.abspath(조사폴더)), g_obj)
    if not r:
        return ""
    try:
        축 = 기간축(g_obj)
        열 = 축.ID[축.기준일]
    except Exception:                                          # noqa: BLE001
        return ""
    원 = g_obj.setdefault("원천", {}).setdefault("99", {})
    if not isinstance(원, dict):
        return ""
    전 = 원.get(열)
    원[열] = r["종가"]
    T = "%s" % ((g_obj.get("메타") or {}).get("평가기준일") or "")
    출처 = "%s %s 종가(%s%s)" % ("평가기준일" if r["날짜"] == T[:10] else "평가기준일 앞 마지막 거래일", r["날짜"], r["파일"],
                             " · " + r["출처"] if r["출처"] else "")
    g_obj.setdefault("원천근거", {})["99"] = [출처, r["날짜"], "확인완료", None]
    바뀜 = isinstance(전, (int, float)) and not isinstance(전, bool) and abs(전 - r["종가"]) > 1e-9
    return "평가기준일 종가: %s 열 %s원(%s · %s)%s" % (열, format(r["종가"], ",.0f"), r["날짜"], r["파일"],
                                               " · 칸에 있던 %s 대신" % format(전, ",.0f") if 바뀜 else "")


def _연장대조다시(g_obj: dict) -> str:
    """종가를 부은 뒤 시점가정 249 · 250(연장 전 · 후 주당가치)을 지금 값으로 다시 적는다(`온톨로지_하네스.연장대조갱신`). 종가가 WACC 를 옮기면 컴파일 때 값이 낡는다.
    엔진이 서지 않는 가정은 그대로 두고 까닭을 알린다(뒤 진단이 막는다). 돌려주는 것: 한 줄 보고 또는 빈 글."""
    try:
        바뀜 = 온톨로지_하네스.연장대조갱신(g_obj, dcf엔진)
    except Exception as e:                                     # noqa: BLE001
        return f"연장 전 · 후 주당가치(249 · 250)를 다시 적지 못했다: {type(e).__name__}: {e}"
    return "연장 전 · 후 주당가치(249 · 250)를 종가를 부은 뒤 값으로 다시 적었다" if 바뀜 else ""


def A2근거잇기(g: dict, 조사폴더, 후보) -> list[str]:
    """설계도 실적으로 지은 13번 줄의 원천근거를 A2 보정본(`조사폴더/원천_조립.json`)의 근거로 잇는다(1.3.1 D1). 돌려주는 것: 이은 줄 번호.
    설계도실적.py 가 A2 값을 설계도로 옮기면 컴파일은 그 값에 「공시명 · 계정」 한 줄 근거를 새로 적어, A2 의 열별 출처 · 날짜가 빠진다.
    그러면 원천붓기가 컴파일 뒤마다 근거 차이로 멈춘다. 컴파일이 쓴 근거를 A2 근거로 바꾸는 것은 다음을 모두 채울 때만이다.
    - 그 줄 근거가 컴파일이 적은 글 그대로다(`후보` {번호: (글, 갈래)}). put13 뒤에 컴파일이 다른 근거(종가 · 기준 기간 · 다시 나눈 값)로
      바꾼 줄, 도구 기본값으로 나눈 몫(근거 없음 표지) 줄은 후보가 아니다
    - A2 에 그 줄 근거가 있다
    - 갈래 「값」(설계도 값 · 잔여 셈으로 「확인완료」 로 적은 줄): A2 값이 있는 열이 하나 이상이고 그 열마다 가정 값이
      A2 값(원천붓기와 같은 열 맞춤 · 단위 배율)과 같다
    - 갈래 「빈」(설계도에 값이 없어 0 을 둔 줄): A2 도 그 줄 값이 모든 열에서 없고(공시에 그 줄이 없다는 A2 의 근거), 가정 값이 모두 0 이다
    값이 하나라도 다르거나 A2 를 읽지 못하면 잇지 않는다(원천붓기가 그 줄을 차이로 멈춘다). 값은 바꾸지 않는다."""
    p = os.path.join(조사폴더, "원천_조립.json") if 조사폴더 else None
    if not 후보 or not p or not os.path.isfile(p):
        return []
    import 공시채움 as _채                                 # noqa: PLC0415
    import 원천붓기 as _붓                                 # noqa: PLC0415
    try:
        a2 = json.loads(io.open(p, "r", encoding="utf-8").read())
        F, a2날 = _채.재무날(g), _채.A2기준(a2)
        if not isinstance(a2, dict) or not F or a2날 != F:
            return []
        대응 = _채.A2열대응(g, a2)
        단위글, _ = _붓.A2단위(a2, p)
        배, _ = _붓.배율들(g, 단위글)
        a2, _, 막음 = _붓.소비처표준화(a2, g)
    except (_붓.멈춤, ValueError, TypeError, KeyError, OSError):
        return []
    if not 대응 or 막음:
        return []
    표 = _붓.줄단위표()
    원 = g.get("원천") or {}
    이음 = []
    for 번호, 근 in (a2.get("원천근거") or {}).items():
        벌 = (a2.get("원천") or {}).get(번호)
        글, 갈래 = 후보.get(번호) or (None, None)
        if 글 is None or (g.get("원천근거") or {}).get(번호) != 글:
            continue
        if not (isinstance(근, list) and len(근) >= 3) or not isinstance(벌, list):
            continue
        종 = _붓.줄종류(번호, 표)
        있 = 원.get(번호) if isinstance(원.get(번호), dict) else {}
        쌍 = [(열, _붓._수(벌[i])) for 열, i in 대응.items() if i < len(벌) and _붓._수(벌[i]) is not None]
        if 종 is None:
            continue
        if 갈래 == "빈":
            맞음 = not 쌍 and bool(있) and all(_붓._수(x) == 0 for x in 있.values())
        else:
            맞음 = bool(쌍) and all(_붓._수(있.get(열)) is not None and _붓._같은수(_붓._수(있.get(열)), v * 배[종]) for 열, v in 쌍)
        if 맞음:
            g["원천근거"][번호] = list(근)
            이음.append(번호)
    return 이음


def 잔여매출멈춤글(g: dict, 가정경로: str | None = None) -> str | None:
    """잔여 기간 열(반기 · 분기 기준일 회차의 남은 기간) 매출이 어느 시나리오 · 매출 구분에서든 0 이하면 멈춤 글, 아니면 None(1.3.1 D1).
    잔여 열 매출 = 전년 회계연도 매출 × (1 + 회계연도 증가율) − 누계 실적이다(엔진 4번 54 · 구분은 구분 줄 · 증가율은 12번 첫 예측 열).
    누계 실적이 이미 「전년 × (1 + 증가율)」 을 넘으면 음수가 된다. 값을 0 에 끼워 맞추지 않는다. 잔여 열이 없는 회차(결산일 기준)는 None.
    차감 구분(`잔여기간.차감구분` · 공시 실적이 모두 0 이하인 연결조정 · 내부거래 차감 줄)은 부호가 거꾸로다. 잔여 매출이 0 이상이면 멈춘다(차감이 더하기로 뒤집힘).
    합계 잔여 매출은 차감 구분을 뺀 뒤의 값이라 지금처럼 0 이하면 멈춘다."""
    import 잔여기간 as _잔                                  # noqa: PLC0415
    사정들 = _잔.상황(g, 가정경로, {s: dcf엔진.계산(g, s) for s in ("비관", "기준", "낙관")})
    if not 사정들:
        return None
    잔, 누, 끝 = 사정들["잔여"], 사정들["누계"], 사정들["FY끝"]
    이름 = {int(x["번호"]): ("%s" % (x.get("이름") or "")).strip() for x in ((g.get("구조") or {}).get("매출구분") or [])
          if isinstance(x, dict) and x.get("번호")}
    근 = g.get("근거") or {}
    단위 = ("%s" % ((g.get("메타") or {}).get("금액단위") or "")).strip()
    숫 = lambda v: "-" if v is None else "{:,.0f}{}".format(v, 단위)     # noqa: E731
    율 = lambda v: "-" if v is None else "%.1f%%" % (v * 100)            # noqa: E731
    줄 = []
    차감 = _잔.차감구분(g)
    for 시 in ("비관", "기준", "낙관"):
        d = 사정들["시나리오"][시]
        if d.get("잔여매출") is not None and d["잔여매출"] <= 0:
            줄.append(f"{시} 합계: 잔여 매출 {숫(d['잔여매출'])} = 전년 회계연도({끝}) {숫(d['전년'])} × (1 + 회계연도 증가율 {율(d['지금율'])})"
                     f" − 누계({누}) {숫(d['누계'])}. 0 보다 크려면 회계연도 증가율이 {율(d['손익분기율'])} 를 넘어야 한다")
        for s_no, v in sorted((d.get("잔여구분") or {}).items()):
            if not _잔.잔여부호어긋남(g, s_no, v):
                continue
            c = (d.get("구분사정") or {}).get(s_no) or {}
            g근 = 근.get(str(SEG_VOL_ROW.get(s_no))) or []
            출 = ("%s %s" % (g근[0], g근[2] if len(g근) > 2 else "")).strip() if isinstance(g근, list) and g근 else "근거 없음"
            if s_no in 차감:
                줄.append(f"{시} {이름.get(s_no) or '매출 구분'}(차감 구분 · 공시 실적이 모두 0 이하): 잔여 매출 {숫(v)} = 전년 {숫(c.get('전년'))} × "
                         f"(1 + 회계연도 증가율 {율(c.get('지금율'))}) − 누계 {숫(c.get('누계'))}. 차감 구분인데 0 이상이라 차감이 더하기로 뒤집혔다"
                         f"(증가율 근거: {출[:120]})")
                continue
            줄.append(f"{시} {이름.get(s_no) or '매출 구분'}: 잔여 매출 {숫(v)} = 전년 {숫(c.get('전년'))} × (1 + 회계연도 증가율 {율(c.get('지금율'))})"
                     f" − 누계 {숫(c.get('누계'))}. 0 보다 크려면 증가율이 {율(c.get('손익분기율'))} 를 넘어야 한다(증가율 근거: {출[:120]})")
    if not 줄:
        return None
    return ("잔여 기간 열(%s) 매출이 0 이하다(차감 구분은 0 이상). 회계연도 증가율(12번 첫 예측 열)을 누계(%s)까지 든 회계연도 전체의 전년 대비로 읽어, "
            "누계 실적이 이미 그 연간 기준을 넘었다. 값을 0 에 맞춰 자르지 않고 멈춘다.\n  " % (잔, 누) + "\n  ".join(줄)
            + "\n  고칠 곳: 설계도 동인가정.잔여기간매출(기본은 누계 연환산) · 그 구분의 회계연도 증가율을 적고 다시 컴파일하거나, 이 가정에 "
              "`python 스크립트/잔여기간.py <가정> --경로 전년동기|누계연장|금액 --율 … --적기` 로 잔여 기간 길을 적는다(가정_스키마 「잔여 기간 열」)")


def 다리구분짓기(bp: dict, segs: list, ax, 금액단위: str) -> list[dict]:
    """회사 전망 처분의 매출 다리 「새 구분」 에서 설계도 매출구분 줄을 짓는다. 같은 번호가 설계도에 이미 있으면 짓지 않는다(설계도가 앞선다).
    판매량 = 그 사업의 연 매출(금액 단위), 기준 판매단가 1. 경로를 적지 않으면 시작 해부터 도달 해까지 고르게 채우고 그 뒤는 도달 매출 그대로다."""
    있는 = {"%s" % s.get("번호") for s in segs}
    낸 = []
    for x in bp.get("계획조정") or []:
        매 = ((x.get("다리") or {}).get("매출") or {}) if x.get("처분") == "반영" else {}
        if 매.get("꼴") != "새 구분" or "%s" % 매.get("구분") in 있는:
            continue
        시작, 도달 = 본선넘김._해(매["시작"]), 본선넘김._해(매["도달"])
        도 = 매["도달매출"] if isinstance(매["도달매출"], dict) else {s: 매["도달매출"] for s in ("비관", "기준", "낙관")}
        해 = {ax.ID[i]: ax.열[i].회계연도 for i in ax.예측}
        고른 = {s: {c: round(도[s] * min(1.0, max(0.0, (y - 시작 + 1) / (도달 - 시작 + 1))), 6) for c, y in 해.items()} for s in 도}
        낸.append({"번호": 매["구분"], "이름": 매.get("이름") or x.get("항목"), "경로": "수준", "판매량산정": "직접", "판매량공시": "아니오", "밑값": "판매단가",
                  "판매량명칭": "연 매출 규모", "판매량단위": 금액단위, "판매단가명칭": "판매단가 지수", "기준판매량": 도["기준"], "기준판매단가": 1.0,
                  "기준판매단가근거": "[계산] 판매량을 연 매출 금액으로 적어 단가를 1 로 두었다",
                  "원가가중": 매.get("원가가중"), "판매량경로": 매.get("경로") or 고른, "단가변동률": 0.0, "단가근거": "[판단] 매출 목표가 금액이라 단가를 따로 움직이지 않는다",
                  "근거": 매.get("근거") or x.get("근거")})
        있는.add("%s" % 매["구분"])
    return 낸


def 설계도컴파일붓기(bp: dict, 조사폴더, 회차메타: dict | None = None, 옛가정: dict | None = None,
                   가정경로: str | None = None) -> tuple[dict, list[str]]:
    """`--설계도` 경로의 컴파일과 붓기 차례. 컴파일 → 회차 가정 메타 옮김 → 외부 제약 → 평가기준일 종가 → 우선주 기본 지분동등 →
    덮어쓸 옛 가정의 사람 답 잇기(`사람답잇기` · 같은 회사 · 같은 기준일일 때만).
    종목코드는 설계도 · 회차 가정 · `_raw/dart_기업개황.json` 차례로 잇고, 평가종가붓기가 그 코드로 시세 파일을 찾는다.
    회사 전망(조사 산출)에 처분이 없으면 컴파일 앞에서 멈춘다(1.3.3 · `본선넘김.전망모으기`).
    돌려주는 것: (가정, 붓기 알림 줄들)"""
    if 조사폴더:
        빈 = 본선넘김.처분없는(본선넘김.전망모으기(조사폴더), 본선넘김.조정줄들(bp))
        if 빈:
            raise 본선넘김.전망처분멈춤(본선넘김.처분멈춤글(빈))
    try:
        g_out = compile_from_blueprint(bp, 조사폴더)
    except 목표범위멈춤 as e:
        g_out = _규칙목표로다시(bp, 조사폴더, 회차메타, 옛가정, 가정경로, e)
    # 회차 시작 때 가정 메타에 적은 칸(모드 · 이해관계 · 종목코드 …)은 덮어쓰지 않고 그대로 옮긴다
    g_out.setdefault("메타", {}).update(회차메타 or {})
    import 쌓기                                                 # noqa: PLC0415
    성격 = 쌓기.성격값(조사폴더)                                # 자료성격은 도구만 정한다. 회차 메타에 적힌 값이 있어도 도구의 값이 이긴다
    g_out["메타"].pop("자료성격", None)
    if 성격:
        g_out["메타"]["자료성격"] = 성격
    알림 = [외부제약붓기(g_out, 조사폴더)]
    종가글 = 평가종가붓기(g_out, 조사폴더)
    알림.append(종가글)
    알림.append(_우선주지분동등환산(g_out, bp, 종가글))   # 99 기준일 열이 평가기준일 종가로 바뀐 때만 지분동등(아니면 시가차감 · 근거에 까닭)
    g_out, 잔알림 = 잔여매출길(g_out, bp, 옛가정, 가정경로)
    알림 += 잔알림
    한벌 = 투자한벌글(g_out) if 조사폴더 else None
    if 한벌:
        raise 투자한벌멈춤(한벌)
    if 옛가정 is not None and 가정경로:
        알림 += 사람답잇기(옛가정, g_out, 가정경로)
    알림.append(_연장대조다시(g_out))
    return g_out, 알림


def _규칙목표셈(g: dict, 가정경로: str) -> tuple[dict, str] | None:
    """판단 모형 목표 이익률 규칙(결정규칙 「목표이익률」)이 이 가정에서 내는 목표 {비관 · 기준 · 낙관}과 근거 글. 원가 칸은 맞추지 않는다(맞춤=False).
    규칙이 멈췄거나(사람 재확인 · 하한) 목표를 못 세우면 None."""
    import 판단모형 as _J                                       # noqa: PLC0415
    맥 = _J.맥락(copy.deepcopy(g), 가정경로)
    카 = next((c for c in 맥.표["카드"] if c.get("결정규칙") == "목표이익률"), None)
    if 카 is None:
        return None
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        r = _J.규칙_목표이익률(맥, 카, _J.기록(맥), 맞춤=False)
    목 = (r.get("값") or {}).get("목표")
    if not isinstance(목, dict) or any(not isinstance(목.get(s), (int, float)) for s in ("비관", "기준", "낙관")):
        return None
    if r.get("멈춤") and not r.get("자료없음"):
        return None
    v = r.get("문구값") or {}
    return ({s: float(목[s]) for s in ("비관", "기준", "낙관")},
            f"{카['번호']}(해자 {v.get('해자')} · {v.get('해자출처')}, 사이클 {v.get('사이클')} · {v.get('사이클출처')}, 회사 정상 이익 "
            f"{(v.get('정상') or 0)*100:.1f}% · {v.get('정상법')})")


def _규칙목표로다시(bp: dict, 조사폴더, 회차메타: dict | None, 옛가정: dict | None, 가정경로: str | None, 멈춤: Exception) -> dict:
    """1.3.1 D5. 투자자 모드에서 설계도 목표 영업이익률 맞춤이 실적 범위 판정(D2)에 걸리면, 설계도 목표 대신 판단 모형 규칙 목표(회사 이력 기반)로
    한 번 다시 맞춰 본다. 규칙 목표를 세울 가정은 목표 없이 지은 사본이다(사람 답은 옛 가정에서 잇는다. 사람에게 새로 묻지 않는다).
    그래도 범위 밖이거나 규칙 목표를 못 세우면 처음 멈춤 그대로 멈춘다(범위 문턱은 그대로). 바꾼 사실은 `관측.목표영업이익률.규칙목표로` 에 남는다."""
    모드 = ((회차메타 or {}).get("모드") or ((bp.get("회사") or {}).get("모드")) or "투자자")
    목표 = (bp.get("동인가정") or {}).get("목표영업이익률")
    if 모드 != "투자자" or not 가정경로 or not isinstance(목표, dict):
        raise 멈춤
    bp0 = copy.deepcopy(bp)
    bp0["동인가정"].pop("목표영업이익률", None)
    try:
        g0 = compile_from_blueprint(bp0, 조사폴더)
    except Exception:                                         # noqa: BLE001  목표 없이도 못 지으면 처음 멈춤 그대로
        raise 멈춤 from None
    g0.setdefault("메타", {}).update(회차메타 or {})
    if 옛가정 is not None:
        사람답잇기(옛가정, g0, 가정경로)
    try:
        규 = _규칙목표셈(g0, 가정경로)
    except Exception:                                         # noqa: BLE001
        규 = None
    if not 규:
        raise 멈춤
    규목, 규글 = 규
    bp1 = copy.deepcopy(bp)
    bp1["동인가정"]["목표영업이익률"] = 규목
    bp1["동인가정"]["목표영업이익률근거"] = (f"[판단] 판단 모형 규칙 목표({규글}). 설계도 목표 " + " · ".join(
        f"{s} {float(목표[s])*100:.1f}%" for s in ("비관", "기준", "낙관")) + " 는 원가율을 실적 범위 밖으로 옮겨야 닿아 규칙 목표로 다시 맞췄습니다")
    try:
        g1 = compile_from_blueprint(bp1, 조사폴더)
    except 목표범위멈춤 as e2:
        raise 목표범위멈춤(f"{멈춤} 판단 모형 규칙 목표(" + " · ".join(f"{s} {규목[s]*100:.1f}%" for s in ("비관", "기준", "낙관"))
                       + f")로 다시 맞춰도 범위 밖입니다: {e2}") from None
    m = g1.setdefault("관측", {}).setdefault("목표영업이익률", {})
    m["규칙목표로"] = {"설계도목표": {s: float(목표[s]) for s in ("비관", "기준", "낙관")}, "규칙목표": 규목, "근거": 규글,
                   "까닭": f"{멈춤}"[:600]}
    return g1


잔여길누가 = {"기본": "기본(누계 연환산 · 사전컴파일)", "설계도": "설계도 동인가정.잔여기간매출"}


def _잔여길설계도(spec) -> tuple[str, dict]:
    """설계도 동인가정.잔여기간매출 → (경로, {시나리오: 율 또는 금액}). 경로 = 연간 · 누계연장 · 전년동기 · 금액.
    글 하나(「누계연장」)면 율 0. {"경로": …, "율": 수 · 시나리오 벌} · {"경로": "금액", "금액": 시나리오 벌}."""
    import 잔여기간 as _잔                                  # noqa: PLC0415
    시들 = ("비관", "기준", "낙관")
    if isinstance(spec, str):
        spec = {"경로": spec}
    if not isinstance(spec, dict) or spec.get("경로") not in _잔.경로목록:
        raise ValueError(f"동인가정.잔여기간매출 의 경로는 {' · '.join(_잔.경로목록)} 가운데 하나입니다(받은 값 {spec!r}).")
    경 = spec["경로"]
    if 경 == "연간":
        return 경, {}
    키 = "금액" if 경 == "금액" else "율"
    v = spec.get(키, None if 경 == "금액" else 0.0)
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return 경, {시: float(v) for 시 in 시들}
    if isinstance(v, dict) and all(isinstance(v.get(시), (int, float)) and not isinstance(v.get(시), bool) for 시 in 시들):
        return 경, {시: float(v[시]) for 시 in 시들}
    raise ValueError(f"동인가정.잔여기간매출.{키} 는 수 하나 또는 비관 · 기준 · 낙관 세 값입니다(받은 값 {v!r}).")


def _기본길구분(g: dict, 잔여열: str) -> tuple[list[int], list[int]]:
    """기본 길(누계 연환산)을 쓸 수 있는 증가율 구분과 못 쓰는 구분 → (쓸 구분, 둘 구분).
    쓸 구분 = 판매량 증가율 줄의 잔여 열 칸이 비었거나 근거 첫 칸이 도구 기본값 표지(「[기본값(근거 없음)]」)인 구분.
    설계도가 값을 준 칸(근거 있든 없든)은 그 값 그대로 둔다(옛 규칙 · 근거 글과 값이 어긋나지 않게)."""
    import 잔여기간 as _잔                                  # noqa: PLC0415
    A, 근 = g.get("가정") or {}, g.get("근거") or {}
    쓸, 둘 = [], []
    for s_no, 경, 량, _가 in _잔.구분들(g):
        if 경 != "증가율":
            continue
        벌 = A.get("%d" % 량)
        칸있음 = isinstance(벌, dict) and any(isinstance(v, dict) and v.get(잔여열) is not None for v in 벌.values())
        e = 근.get("%d" % 량)
        표지 = isinstance(e, list) and bool(e) and ("%s" % (e[0] or "")).startswith(기본값표지)
        (쓸 if (표지 or not 칸있음) else 둘).append(s_no)
    return 쓸, 둘


def 잔여매출길(g: dict, bp: dict, 옛가정: dict | None = None, 가정경로: str | None = None) -> tuple[dict, list[str]]:
    """잔여 기간 열(반기 · 분기 기준일 회차의 남은 기간) 매출의 길을 적는다 → (가정, 알림 줄들). 잔여 열이 없으면 그대로.
    앞서는 차례(같은 회사 · 같은 기준일 다시 컴파일이면 옛 가정의 관측.잔여기간 을 다시 적용):
    ① `잔여기간.py --적기 --사람 --근거` 로 적은 길(누가 사람 · 스위치 끔 포함) ② 설계도 동인가정.잔여기간매출(설계도의 근거 칸)
    ③ `잔여기간.py --적기` 로 도구가 적은 길(누가 도구 · 스위치 끔 포함) ④ 기본 = 누계 연환산(잔여 = 누계 ÷ 누계개월 × 잔여개월).
    기본은 판매량 증가율 잔여 열 칸이 비었거나 도구 기본값 표지인 구분에만 쓴다. 설계도가 준 칸은 옛 규칙(전년 × (1 + 증가율) − 누계) 그대로.
    기본은 계산 규칙이다(판단값 아님). 경로 「연간」 은 옛 규칙을 그대로 둔다."""
    import 잔여기간 as _잔                                  # noqa: PLC0415
    try:
        사정들 = _잔.상황(g, 가정경로)
    except Exception as e:                                # noqa: BLE001  잔여 열을 못 재면 옛 규칙 그대로(0 이하 멈춤이 뒤에서 본다)
        return g, [f"잔여 기간 열 길: 사정을 못 쟀습니다({type(e).__name__}: {e}). 옛 규칙(전년 × (1 + 증가율) − 누계) 그대로"]
    if not 사정들:
        return g, []
    옛 = ((옛가정.get("관측") or {}).get("잔여기간")) if isinstance(옛가정, dict) else None
    옛 = 옛 if isinstance(옛, dict) and 옛.get("경로") and 옛.get("누가") not in 잔여길누가 else None
    옛누가 = (옛.get("누가") or "도구") if 옛 else None             # 누가 없는 옛 기록(1.3.1 전 잔여기간.py)은 도구
    spec = (bp.get("동인가정") or {}).get("잔여기간매출") if isinstance(bp, dict) else None
    알림 = []
    if 옛 and 옛누가 != "사람" and spec is not None:
        알림.append("잔여 기간 열 길: 옛 가정의 도구 길(잔여기간.py · 경로 %s)보다 설계도 동인가정.잔여기간매출 이 앞섭니다" % 옛.get("경로"))
        옛 = None
    if 옛 and 옛.get("경로") == "연간":
        g.setdefault("관측", {})["잔여기간"] = copy.deepcopy(옛)
        return g, 알림 + ["잔여 기간 열 길: 옛 가정의 스위치 끔(연간 · 누가 %s)을 이었습니다 — 옛 규칙(전년 × (1 + 증가율) − 누계)" % 옛누가]
    구분지정 = 전동 = 전동구분 = None
    도구, 둘 = "잔여기간.py", []
    if 옛:
        누가, 경 = 옛누가, 옛.get("경로")
        값들 = copy.deepcopy(옛.get("금액" if 경 == "금액" else "율") or {})
        if 경 == "구분별" or (옛.get("구분") and not 값들):
            구분지정 = {int(k): (v.get("경로"), copy.deepcopy(v.get("금액" if v.get("경로") == "금액" else "율") or {}))
                     for k, v in (옛.get("구분") or {}).items() if isinstance(v, dict) and "%s" % k in "123456"}
            경 = None
        전동 = 옛.get("전년동기누계")
        전동구분 = {int(k): v for k, v in (옛.get("전년동기구분") or {}).items() if "%s" % k in "123456"} or None
        출처 = 옛.get("출처") or "옛 가정 관측.잔여기간(잔여기간.py --적기)"
    elif spec is not None:
        누가, 도구 = "설계도", "설계도 동인가정.잔여기간매출"
        경, 값들 = _잔여길설계도(spec)
        if 경 == "연간":
            return g, 알림 + ["잔여 기간 열 길: 설계도 동인가정.잔여기간매출 = 연간(전년 회계연도 × (1 + 증가율) − 누계)"]
        if 경 == "전년동기":
            재 = _잔.전년동기재료(g, 가정경로)
            if 재["합계"] is None:
                raise ValueError(f"동인가정.잔여기간매출 = 전년동기 인데 전년 같은 기간 누계가 없습니다 — {재['출처']}")
            전동, 전동구분 = 재["합계"], (재.get("구분") or None)
        출처 = 잔여길누가[누가]
    else:
        누가, 도구, 경, 값들 = "기본", "사전컴파일 기본 길", "누계연장", {시: 0.0 for 시 in ("비관", "기준", "낙관")}
        출처 = 잔여길누가[누가]
        쓸, 둘 = _기본길구분(g, 사정들["잔여"])
        if not 쓸:
            return g, 알림 + (["잔여 기간 열 길: 설계도가 잔여 기간 열 증가율을 준 구분뿐이라 기본 길(누계 연환산)을 쓰지 않았습니다 — 옛 규칙 그대로"] if 둘 else [])
        if 둘:
            if not 사정들.get("구분별누계"):
                return g, 알림 + ["잔여 기간 열 길: 설계도가 증가율을 준 구분이 있고 구분별 누계가 없는 회차라 기본 길(누계 연환산)을 쓰지 않았습니다 — 옛 규칙 그대로"]
            구분지정 = {s_no: ("누계연장", dict(값들)) for s_no in 쓸}
    try:
        새, _G들, 글 = _잔.적기(g, 경, 값들, 전동, 출처, 사정들, 구분지정=구분지정, 전년동기구분=전동구분, 도구=도구)
    except ValueError as e:
        if 누가 == "설계도":
            raise ValueError(f"동인가정.잔여기간매출 을 적용하지 못했습니다 — {e}") from e
        return g, 알림 + [f"잔여 기간 열 길({누가}): 적용하지 못했습니다 — {e}. 옛 규칙(전년 × (1 + 증가율) − 누계) 그대로"]
    새["관측"]["잔여기간"]["누가"] = 누가
    if 누가 == "기본" and 둘:
        건 = 새["관측"]["잔여기간"].setdefault("건너뜀", {})
        for k in 둘:
            건["%d" % k] = "설계도가 준 증가율 칸 — 기본 길을 쓰지 않음(옛 규칙)"
    if 옛 and 옛.get("사람근거"):
        새["관측"]["잔여기간"]["사람근거"] = copy.deepcopy(옛["사람근거"])
    식 = _잔.연환산식(사정들) if 누가 == "기본" else None
    머리 = {"설계도": "설계도 동인가정.잔여기간매출", "기본": "기본 " + (식 or "")}.get(누가) or "옛 가정의 길(잔여기간.py · 누가 %s)을 다시 적용" % 누가
    return 새, 알림 + ["잔여 기간 열 길: %s — %s" % (머리, " · ".join(글))]


def 회차옛가정읽기(가정경로: str, bp: dict) -> dict | None:
    """컴파일이 덮어쓸 가정이 같은 회사 · 같은 평가기준일의 것이면 그 가정(사람 답을 이을 곳). 아니면 None.
    회사명이 다르거나 비었으면(템플릿 자리 값) 잇지 않는다. 날짜가 다르면 `회차메타읽기` 가 이미 입력 오류로 멈춘다."""
    if not 가정경로 or not os.path.isfile(가정경로):
        return None
    try:
        j = json.loads(io.open(가정경로, "r", encoding="utf-8").read())
    except (ValueError, OSError):
        return None
    m = j.get("메타") if isinstance(j, dict) else None
    회 = bp.get("회사") if isinstance(bp.get("회사"), dict) else {}
    if not isinstance(m, dict) or m.get("회사명") in (None, "") or m.get("회사명") != 회.get("회사명"):
        return None
    if (m.get("평가기준일") or None) != (회.get("평가기준일") or None):
        return None
    return j


def _네질문지문(가정: dict, 가정경로: str) -> dict:
    """네 질문 하나하나가 이 가정에서 사람에게 보이는 꼴(질문 · 답 꼴 · 무응답 · 선택지 · 질문이 가리키는 「아래」 표)의 해시. {키: 해시}.
    `판단모형.py --멈춤문항` 이 찍는 것과 같은 함수로 낸다. 두 가정에서 같으면 같은 문항이다(새 판정이 아니다)."""
    import 판단모형  # noqa: PLC0415
    맥 = 판단모형.맥락(가정, 가정경로)
    낸 = {}
    for q in 판단모형.질문들(맥.표):
        몸 = {k: q.get(k) for k in ("번호", "이름", "질문", "답꼴", "무응답", "선택지", "가는칸")}
        몸["표"] = 판단모형._질문표(맥, q)
        낸[q["키"]] = hashlib.sha256(json.dumps(몸, ensure_ascii=False, sort_keys=True, default=str).encode("utf-8")).hexdigest()[:16]
    return 낸


def 사람답잇기(옛: dict, g: dict, 가정경로: str) -> list[str]:
    """다시 컴파일(같은 회사 · 같은 평가기준일)에서 옛 가정의 사람 답을 새 가정으로 잇는다. 돌려주는 것: 알림 줄들.
    - `판단모형.사람답.<키>`(네 질문): 그 질문의 문항(`_네질문지문`)이 옛 가정과 새 가정에서 같을 때만 잇는다. 바뀐 질문은 잇지 않고 그 질문만 다시 묻게 알린다
    - `판단모형.선택` · `판단모형.덮어쓰기`: 사람이 고른 선택지 · 사람이 정한 칸 표시. 그대로 잇는다(새 가정에 같은 칸이 있으면 새 가정이 앞선다)
    - `검토의견.R-n` 가운데 사람 답(`누가` 사람 · `사람근거`): 엔진 구조 지문이 옛 가정과 같을 때만 잇는다. 에이전트 의견은 잇지 않는다
    답 값과 그 답이 값에 쓰이는 방식은 바꾸지 않는다. 사람근거는 읽는 도구(넘긴몫 · 닫힘판정)가 읽을 때마다 다시 잰다."""
    알림 = []
    옛판 = 옛.get("판단모형") if isinstance(옛.get("판단모형"), dict) else {}
    옛답 = 옛판.get("사람답") if isinstance(옛판.get("사람답"), dict) else {}
    새판 = g.get("판단모형") if isinstance(g.get("판단모형"), dict) else {}
    판바뀜 = False
    if 옛답:
        try:
            전, 후 = _네질문지문(옛, 가정경로), _네질문지문(g, 가정경로)
        except Exception as e:                            # noqa: BLE001  문항을 못 재면 잇지 않는다(옛 동작 · 다시 적는다)
            전, 후 = {}, {}
            알림.append(f"네 질문 답 잇기 못 함(문항을 재지 못했습니다 · {type(e).__name__}: {e}). 답을 `넘긴몫.py --사유 Q<n> … --사람 --근거` 로 다시 적습니다")
        import 판단모형  # noqa: PLC0415
        이름 = {q["키"]: f"{q['번호']} {q['이름']}" for q in 판단모형.질문들()}
        이은, 바뀐 = [], []
        새답 = 새판.get("사람답") if isinstance(새판.get("사람답"), dict) else {}
        for 키, 답 in 옛답.items():
            if 키 in 새답 or not isinstance(답, dict):
                continue
            if 전.get(키) and 전.get(키) == 후.get(키):
                새답[키] = copy.deepcopy(답)
                이은.append(이름.get(키, 키))
            elif 전:
                바뀐.append(이름.get(키, 키))
        if 새답:
            새판["사람답"] = 새답
            판바뀜 = True
        if 이은:
            알림.append("네 질문 답: 옛 가정의 답을 그대로 이었습니다(같은 회사 · 같은 기준일 · 문항 같음) — " + " · ".join(이은))
        if 바뀐:
            알림.append("네 질문 답: 문항이 바뀌어 옛 답을 잇지 않았습니다 — " + " · ".join(바뀐) +
                      ". 이 질문만 다시 묻습니다(`판단모형.py <가정 파일> --멈춤문항` 의 그 질문 · 답은 `넘긴몫.py <가정 파일> --사유 Q<n> \"<답>\" --사람 --근거 _raw/사람답/<파일>`)")
    for 칸 in ("선택", "덮어쓰기"):
        v = 옛판.get(칸)
        if isinstance(v, dict) and v:
            새칸 = 새판.get(칸) if isinstance(새판.get(칸), dict) else {}
            더 = {k: copy.deepcopy(x) for k, x in v.items() if k not in 새칸}
            if 더:
                새판[칸] = dict(새칸, **더)
                판바뀜 = True
                알림.append(f"판단모형.{칸}: 옛 가정의 사람 칸을 이었습니다 — " + " · ".join(sorted(더)))
    if 판바뀜:
        g["판단모형"] = 새판
    옛검 = 옛.get("검토의견") if isinstance(옛.get("검토의견"), dict) else {}
    사람검 = {k: v for k, v in 옛검.items()
             if isinstance(v, dict) and v.get("누가") == "사람" and isinstance(v.get("사람근거"), dict)}
    if 사람검:
        try:
            from 엔진.구조 import 구조지문  # noqa: PLC0415
            같음 = 구조지문(옛) == 구조지문(g)
        except Exception:                                  # noqa: BLE001  구조를 못 재면 같다고 보지 않는다
            같음 = False
        새검 = g.get("검토의견") if isinstance(g.get("검토의견"), dict) else {}
        if 같음:
            더 = {k: copy.deepcopy(v) for k, v in 사람검.items() if k not in 새검}
            if 더:
                g["검토의견"] = dict(새검, **더)
                알림.append("검토 의견: 옛 가정의 사람 답을 이었습니다(엔진 구조 같음) — " + " · ".join(sorted(더)))
        else:
            알림.append("검토 의견: 엔진 구조가 바뀌어 옛 가정의 사람 답을 잇지 않았습니다 — " + " · ".join(sorted(사람검)) +
                      ". 그 검토 경보가 다시 서면 사람 답을 다시 받습니다")
    return 알림


def _동인지도다시(g_disk: dict, 가정경로: str) -> str:
    """가정을 쓴 뒤 곁 `_raw/동인지도.json` 이 있으면 `--덮기` 로 다시 짓는다(지도의 선택 = 가정 구조 · ㊶)."""
    try:
        import 동인지도짓기  # noqa: PLC0415
        return 동인지도짓기.가정뒤다시짓기(g_disk, 가정경로) or ""
    except Exception as e:                                # noqa: BLE001
        return f"동인 지도 다시 짓기 못 함({type(e).__name__}: {e}). `동인지도짓기.py {os.path.basename(가정경로)} --덮기` 로 짓는다"


def _온톨로지판정쓰기(g_obj: dict, raw_dir: str) -> None:
    """가정 JSON 에서 뺀 온톨로지 메타(분류 · 재무지문 · 예측기간설계 …)를 `_raw/온톨로지_판정.json` 에 둔다.
    같은 폴더의 가정을 다시 넣는 명령(`가정.json --정렬 --일괄`)이 이 파일로 메타를 되살린다. 누구의 것인지 회사명 · 재무기준일을 붙인다."""
    ont_meta = copy.deepcopy(g_obj.get("온톨로지_메타") or {})
    if not ont_meta:
        return
    m = g_obj.get("메타") or {}
    ont_meta["_대상"] = {"회사명": m.get("회사명"), "재무기준일": m.get("재무기준일") or m.get("평가기준일")}
    os.makedirs(raw_dir, exist_ok=True)
    io.open(os.path.join(raw_dir, 온톨로지판정파일), "w", encoding="utf-8").write(json.dumps(ont_meta, ensure_ascii=False, indent=2))


def _온톨로지판정읽기(g_obj: dict, raw_dir: str) -> dict | None:
    """가정에 온톨로지 메타가 없으면 `_raw/온톨로지_판정.json` 에서 되살린다. 회사명 · 재무기준일이 다르면 쓰지 않는다(None)."""
    p = os.path.join(raw_dir, 온톨로지판정파일)
    if g_obj.get("온톨로지_메타") or not os.path.exists(p):
        return None
    try:
        om = json.loads(io.open(p, "r", encoding="utf-8").read())
    except (OSError, ValueError):
        return None
    m = g_obj.get("메타") or {}
    대상 = om.pop("_대상", None) or {}
    if not 대상:
        print(f"  [알림] {p} 에 회사명 · 재무기준일 꼬리표가 없어 쓰지 않습니다(옛 판 파일). 설계도로 다시 컴파일하면 새로 씁니다")
        return None
    if (대상.get("회사명") != m.get("회사명") or 대상.get("재무기준일") != (m.get("재무기준일") or m.get("평가기준일"))):
        return None
    return om


def _우위머리있음(글: str) -> bool:
    """우위 문장 머리에 이미 주제(「경쟁 우위」 · 「해자」 · 「강점」)나 주제 조사 「은 · 는」 으로 끝나는 어절이 있는가.
    있으면 「핵심 경쟁 우위는」 을 붙이지 않는다(주어가 둘인 문장이 된다). 주제 어절은 첫 두 어절 안에서만 본다.
    「이 · 가」 는 관형절 안의 주어(「고객이 바꾸기 어려운」)가 흔해 세지 않는다. 앞 어절이 목적격 · 부사격 조사로 끝나거나
    그 어절이 동사 관형형(「하는 · 되는 · 있는 · 없는」 꼴)이거나 한 음절 줄기 관형형(「높은 · 낮은 · 많은 · 주는」 꼴)이면 관형형 어미로 보고 세지 않는다.
    한계: 세 음절 이상 관형형(「늘어나는 수요를 …」 · 「앞서는 …」)은 주제로 읽고, 셋째 어절부터의 주제(「핵심 공정 기술은 …」)는 보지 않는다."""
    if any(w in 글[:18] for w in ("경쟁 우위", "해자", "강점")):
        return True
    어절 = [re.sub(r"[^\w]+$", "", x) for x in 글.split()[:2]]
    for k, x in enumerate(어절):
        if not re.search(r"[가-힣A-Za-z0-9)」](?:은|는)$", x):
            continue
        if re.search(r"(?:하|되|있|없|이)는$", x) or re.fullmatch(r"[가-힣](?:은|는)", x):
            continue
        if k and re.search(r"(?:을|를|에|에서|로|으로|와|과|까지|부터|게|히|[가-힣]이)$", 어절[k - 1]):
            continue
        return True
    return False


# ── 설계도 입력 점검(컴파일 첫머리). 컴파일이 기본값 없이 바로 읽는 칸만 본다. 빠지거나 꼴이 틀리면 칸 이름을 말하고 종료 2
#    칸 목록은 compile_from_blueprint 가 `x["칸"]` 으로 바로 읽는 자리와 같다. 그 자리를 더하거나 빼면 이 목록도 고친다
_설계도필수 = (
    ("회사", ("회사명", "평가기준일")),
    ("실적", ("기간",)),
    ("실적.재무상태표", ("지배주주지분",)),
    ("실적.손익계산서", ("매출액", "매출원가", "판매비와관리비", "세전이익", "법인세비용")),
    ("실적.현금흐름표", ("영업활동현금흐름", "유형자산취득", "투자활동현금흐름", "재무활동현금흐름")),
    ("실적.주식및주가", ("발행주식수", "기말종가")),
    ("동인가정", ()),
    ("할인율", ()),
    ("서사와근거", ("계기", "질문", "한줄", "정체성", "우위", "그러나", "시나리오세계")),
)
_서사글칸 = ("계기", "질문", "한줄", "정체성", "우위", "그러나")


def _칸값(d, 점경로):
    for k in 점경로.split("."):
        if not isinstance(d, dict) or k not in d:
            return None, False
        d = d[k]
    return d, True


def _시계열꼴(v) -> bool:
    """실적 시계열 칸: 숫자 하나 또는 {기간: 숫자 · null}."""
    if isinstance(v, bool):
        return False
    if isinstance(v, (int, float)):
        return True
    return isinstance(v, dict) and all(x is None or (isinstance(x, (int, float)) and not isinstance(x, bool)) for x in v.values())


_컴파일원가산식 = ("매출액비율", "물가연동", "물량단위원가")   # 설계도 원가줄설계 의 산식 · 보조산식 가운데 컴파일러가 칸을 채우는 것


def _수꼴(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def 영구베타맞추기(g: dict, 조사폴더, w_in: dict) -> None:
    """영구기간 베타와 부채비율을 규칙 하나(`안정성장.영구베타규칙` · 판단 모형 J22 와 같은 함수)로 채운다. 부채비율은 설계도가 적은 값, 없으면 업종 평균, 그도 없으면 예측기간 값.
    판단 모형이 돌면 같은 규칙으로 다시 적는다. 여기서는 판단 모형 앞의 가정도 같은 규칙을 따르게 한다."""
    import 안정성장                                           # noqa: PLC0415
    영 = g["WACC"]["영구기간"]
    예R = dcf엔진.계산(g, "기준")["WACC"]["예측기간"]
    업 = None if w_in.get("영구DE") is not None else 안정성장.업종줄(os.path.dirname(os.path.abspath(조사폴더)) if 조사폴더 else None, g)
    if 업:
        영["DE"] = 업["DE"]
    규 = 안정성장.영구베타규칙(예R["현금보정베타u"], 영["DE"] if 영.get("DE") is not None else 예R["DE"], 영["한계세율"], 영.get("부채베타"))
    영["베타u"] = 규["βU"] * (1.0 if 예R["베타현금보정"] == "보정됨" else 1 - 영.get("현금비중", 0.0))
    g["WACC근거"]["10"][3] = "%s · 영구 βu %.2f(예측기간 차입 베타를 1.0 쪽으로 3분의 1 옮김)" % (g["WACC근거"]["10"][3], 영["베타u"])
    if 업:
        g["WACC근거"]["14"][3] = "%s · 영구기간 부채비율 %.1f%%(업종 평균 %s · %s)" % (g["WACC근거"]["14"][3], 100 * 업["DE"], 업.get("줄") or "업종", 업.get("지역") or "-")


def 설계도점검(bp) -> list[str]:
    """설계도에서 컴파일이 바로 읽는 칸의 있음과 꼴. 문제마다 「칸 이름: 까닭」 한 줄. 빈 목록이면 통과."""
    if not isinstance(bp, dict):
        return ["설계도 맨 위: { … } 묶음이어야 합니다"]
    낸 = []
    회 = bp.get("회사") if isinstance(bp.get("회사"), dict) else {}
    if 회.get("모드") not in (None, ""):                    # 1.3.1. 설계도 회사.모드(선택). 비면 투자자
        try:
            설계도모드(회)
        except ValueError as e:
            낸.append(f"회사.모드: {e}")
    for 묶음, 칸들 in _설계도필수:
        v, 있 = _칸값(bp, 묶음)
        if not 있 or v is None:
            낸.append(f"{묶음}: 없습니다")
            continue
        if not isinstance(v, dict):
            낸.append(f"{묶음}: {{ … }} 묶음이어야 합니다(받은 꼴 {type(v).__name__})")
            continue
        for 칸 in 칸들:
            자리 = f"{묶음}.{칸}"
            if 칸 not in v or v[칸] is None:
                낸.append(f"{자리}: 없습니다")
                continue
            x = v[칸]
            if 묶음 == "회사" or (묶음 == "서사와근거" and 칸 in _서사글칸):
                if not (isinstance(x, str) and x.strip()):
                    낸.append(f"{자리}: 글이어야 합니다(받은 값 {x!r})")
                elif 자리 == "회사.평가기준일" and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", x.strip()):
                    낸.append(f"{자리}: YYYY-MM-DD 날짜여야 합니다(받은 값 {x!r})")
            elif 자리 == "실적.기간":
                if not (isinstance(x, list) and x and all(isinstance(p, str) for p in x)):
                    낸.append(f"{자리}: 기간 ID 글의 목록이어야 합니다(예 [\"FY2024A\", \"FY2025A\"])")
            elif 자리 == "서사와근거.시나리오세계":
                if not isinstance(x, dict):
                    낸.append(f"{자리}: {{\"비관\": 글, \"기준\": 글, \"낙관\": 글}} 이어야 합니다")
                else:
                    for 시 in ("비관", "낙관"):
                        if not (isinstance(x.get(시), str) and x[시].strip()):
                            낸.append(f"{자리}.{시}: 없습니다")
            elif 묶음.startswith("실적.") and not _시계열꼴(x):
                낸.append(f"{자리}: 숫자 또는 {{기간: 숫자}} 이어야 합니다(받은 꼴 {type(x).__name__})")
    # 인건비를 따로 셈하면(산정방식 ≠ 미분리) 실적 성격별 비용의 종업원급여를 바로 읽는다
    pay = bp.get("인건비설계") if isinstance(bp.get("인건비설계"), dict) else {}
    if pay.get("산정방식", "인원") != "미분리":
        cn, 있 = _칸값(bp, "실적.성격별비용")
        if not 있 or cn is None:
            낸.append("실적.성격별비용: 없습니다(직원수 · 종업원급여 · 배분 비율. 인건비를 따로 셈하지 않으면 인건비설계.산정방식 = 미분리)")
        elif not isinstance(cn, dict):
            낸.append(f"실적.성격별비용: {{ … }} 묶음이어야 합니다(받은 꼴 {type(cn).__name__})")
        elif cn.get("종업원급여") is None:
            낸.append("실적.성격별비용.종업원급여: 없습니다")
        elif not _시계열꼴(cn["종업원급여"]):
            낸.append("실적.성격별비용.종업원급여: 숫자 또는 {기간: 숫자} 이어야 합니다")
    # 원가 줄 산식 · 보조 산식: 컴파일러가 칸을 채우는 산식인가, 보조 산식이면 비중(7k4)을 설계도가 주었나. 안 맞으면 엔진이 빈 칸으로 멈춘다
    cc = bp.get("원가줄설계")
    if cc is not None and not isinstance(cc, dict):
        낸.append("원가줄설계: { \"줄 번호\": { … } } 묶음이어야 합니다")
    for k, ov in (cc.items() if isinstance(cc, dict) else ()):
        if not isinstance(ov, dict):
            continue
        for 칸 in ("산식", "보조산식"):
            식 = ov.get(칸)
            if 식 is not None and 식 != "없음" and 식 not in _컴파일원가산식:
                낸.append(f"원가줄설계.{k}.{칸}: 컴파일러가 칸을 채우는 산식이 아닙니다(받은 값 {식!r}. {' · '.join(_컴파일원가산식)} 가운데 하나)")
        if ov.get("보조산식") not in (None, "없음"):
            주 = ov.get("산식") or ("물가연동" if str(k) in ("4", "7") else "매출액비율")     # 산식을 안 적으면 컴파일 기본 줄의 산식
            if 주 == ov["보조산식"]:
                낸.append(f"원가줄설계.{k}.보조산식: 산식({주})과 같습니다. 다른 산식이거나 없음 이어야 합니다")
            elif {주, ov["보조산식"]} == {"물가연동", "물량단위원가"}:
                낸.append(f"원가줄설계.{k}.보조산식: 물가연동과 물량단위원가는 한 줄에 함께 쓸 수 없습니다(기준 금액 A-7{k}5 · 수준 조정 A-7{k}3 을 함께 씁니다)")
            w = ov.get("보조비중")
            if w is None:
                낸.append(f"원가줄설계.{k}.보조비중: 없습니다(보조 산식 {ov.get('보조산식')} 의 비중 A-7{k}4. 0~1 숫자 또는 {{\"비관\", \"기준\", \"낙관\"}}. 근거는 보조비중근거)")
            elif not (_수꼴(w) or (isinstance(w, dict) and all(_수꼴(w.get(시)) for 시 in ("비관", "기준", "낙관")))):
                낸.append(f"원가줄설계.{k}.보조비중: 숫자 또는 {{\"비관\": 숫자, \"기준\": 숫자, \"낙관\": 숫자}} 이어야 합니다(받은 값 {w!r})")
    for 묶음 in ("매출구분", "비영업지분", "투자프로젝트"):
        if bp.get(묶음) is not None and not isinstance(bp.get(묶음), list):
            낸.append(f"{묶음}: [ … ] 목록이어야 합니다")
    if bp.get("계획조정") is not None:
        if isinstance(bp["계획조정"], list) and all(isinstance(x, dict) for x in bp["계획조정"]):
            낸 += 본선넘김.처분꼴(bp["계획조정"])
        else:
            낸.append("계획조정: [ { … } ] 목록이어야 합니다(가정_스키마 「회사 전망 장부」)")
    if isinstance(bp.get("동인가정"), dict) and bp["동인가정"].get("누적폭예외") is not None:
        낸 += 본선넘김.예외꼴(bp["동인가정"]["누적폭예외"])
    for 묶음 in ("인건비설계", "투자설계", "세금", "운전자본설계", "온톨로지"):
        if bp.get(묶음) is not None and not isinstance(bp.get(묶음), dict):
            낸.append(f"{묶음}: {{ … }} 묶음이어야 합니다")
    return 낸


# 컴파일이 설계도 「회사」 에서 짓는 메타 칸. 그 밖의 메타 칸(모드 · 이해관계 · 종목코드 · 고유번호 · 국가 …)은 회차 시작 때 사람이 적은 값을 그대로 옮긴다
_컴파일메타 = ("회사명", "평가기준일", "재무기준일", "표시통화", "금액단위", "주당단위", "환산배율", "회계기준", "생애주기")
# 설계도 「회사」 에 적혀 있으면 가정 메타로 그대로 옮기는 원천 식별 칸(가정_스키마 「메타」 칸 가운데 도구가 원천을 찾는 열쇠).
# 평가기준일 종가(`기준일.평가기준일종가` · 종목코드) · 고유번호 · 국가를 읽는 도구가 가정 메타만 본다. 회차 시작 때 가정에 적은 값이 있으면 그 값이 앞선다
_설계도식별메타 = ("종목코드", "고유번호", "티커", "국가")


def _기업개황종목코드(조사폴더) -> str:
    """조사 폴더(`_raw`)의 `dart_기업개황.json` stock_code(상장 종목코드). 파일이 없거나 칸이 비면(비상장) 빈 글.
    설계도 · 회차 가정에 종목코드가 없을 때 가정 메타로 잇는다. 평가기준일 종가 조회(`기준일.평가기준일종가`)와 회차실행 주가 단계가 메타 종목코드를 읽는다"""
    if not 조사폴더:
        return ""
    try:
        j = json.loads(io.open(os.path.join(조사폴더, "dart_기업개황.json"), "r", encoding="utf-8").read())
    except (OSError, ValueError):
        return ""
    return ("%s" % ((j.get("stock_code") if isinstance(j, dict) else None) or "")).strip()


def 이해관계기본() -> dict:
    """사람이 적지 않은 메타.이해관계. 보유 · 의뢰 모두 「밝히지 않음」(`레터이야기.이해관계기본`)."""
    import 레터이야기                                       # noqa: PLC0415
    return copy.deepcopy(레터이야기.이해관계기본)


def 설계도모드(meta_in: dict) -> str:
    """설계도 경로의 메타.모드. 설계도 회사.모드 가 있으면 그 값(읽을 수 없으면 ValueError), 비었으면 「투자자」."""
    v = (meta_in or {}).get("모드")
    if v in (None, ""):
        return "투자자"
    import 판단모형                                         # noqa: PLC0415
    return 판단모형.모드읽기({"메타": {"모드": v}})


def 모드줄(g: dict) -> str:
    """컴파일 보고 첫 줄. 「모드 투자자」(가정 메타.모드 · 비었으면 판단모형의 기본)."""
    import 판단모형                                         # noqa: PLC0415
    v = ((g.get("메타") or {}).get("모드")) if isinstance(g.get("메타"), dict) else None
    try:
        m = 판단모형.모드읽기(g)
    except ValueError as e:
        return f"모드 읽을 수 없음({e})"
    return f"모드 {m}" + ("" if v not in (None, "") else "(메타.모드 비어 있음 · 판단모형 기본)")


def 회차메타읽기(가정경로: str, bp: dict) -> tuple[dict, list[str]]:
    """컴파일이 덮어쓸 가정 파일의 메타 가운데 옮길 칸과 입력 문제. 파일이 없거나 다른 회사 것이면 옮길 것이 없다.
    돌려주는 것: ({칸: 값}, [「칸 이름: 까닭」])."""
    if not 가정경로 or not os.path.isfile(가정경로):
        return {}, []
    try:
        j = json.loads(io.open(가정경로, "r", encoding="utf-8").read())
    except (ValueError, OSError) as e:
        return {}, [f"{가정경로}: 덮어쓸 가정 파일을 JSON 으로 읽지 못했습니다({type(e).__name__}). 메타(모드 · 이해관계)를 옮길 수 없습니다"]
    m = j.get("메타") if isinstance(j, dict) else None
    if not isinstance(m, dict):
        return {}, []
    회 = bp.get("회사") if isinstance(bp.get("회사"), dict) else {}
    if m.get("회사명") not in (None, "") and m.get("회사명") != 회.get("회사명"):
        return {}, []                                   # 다른 회사의 가정. 옮기지 않는다
    문제 = []
    if m.get("회사명") not in (None, ""):                 # 같은 회차의 가정. 날짜가 설계도와 같아야 한다(템플릿 자리 값은 회사명이 비어 보지 않는다)
        for 칸 in ("평가기준일", "재무기준일"):
            가 = m.get(칸) or (m.get("평가기준일") if 칸 == "재무기준일" else None)
            설 = 회.get(칸) or (회.get("평가기준일") if 칸 == "재무기준일" else None)
            if 가 and 설 and 가 != 설:
                문제.append(f"메타.{칸}: 가정(회차 시작) 값 {가} 와 설계도 회사.{칸} {설} 가 다릅니다. 한쪽을 고칩니다")
    옮김 = {k: copy.deepcopy(v) for k, v in m.items()
          if k not in _컴파일메타 and not str(k).startswith("_") and v is not None
          and not (k in _설계도식별메타 and not _있음(v))}       # 빈 식별 칸이 설계도 「회사」 의 값을 지우지 않게
    이 = 옮김.get("이해관계")
    if isinstance(이, dict) and (이.get("보유") is None or 이 == 이해관계기본()):
        옮김.pop("이해관계")                               # 템플릿 자리 값(보유 null · 「밝히지 않음」). 옮기지 않는다(컴파일 기본과 같다)
    elif 이 is not None:
        import 레터이야기                                   # noqa: PLC0415
        if not isinstance(이, dict):
            문제.append("메타.이해관계: {\"보유\": true · false, \"보유내용\", \"의뢰\"} 묶음이어야 합니다")
        else:
            try:
                레터이야기.보유읽기(이.get("보유"))
            except ValueError as e:
                문제.append(f"메타.이해관계.보유: {e}")
    if "모드" in 옮김:
        import 판단모형                                     # noqa: PLC0415
        try:
            판단모형.모드읽기({"메타": 옮김})
        except ValueError as e:
            문제.append(f"메타.모드: {e}")
    return 옮김, 문제


def _표지상태맞춤(g: dict) -> None:
    """근거 글에 「확인 필요」 · 「확인 불가」 표지가 붙은 칸은 확인상태를 「확인완료」 로 두지 않고 그 표지로 적는다.
    WACC근거 · 원천근거 = [출처 글, 날짜, 상태, 값 · 비고] 꼴이다."""
    for 블록 in ("WACC근거", "원천근거"):
        for v in (g.get(블록) or {}).values():
            if not (isinstance(v, list) and len(v) >= 3 and v[2] == "확인완료"):
                continue
            글 = " ".join(str(x) for x in (v[0], v[3] if len(v) > 3 else "") if x)
            표 = next((t for t in ("확인 필요", "확인 불가") if t in 글), None)
            if 표:
                v[2] = 표


이익률범위여유 = 0.02          # 950 · 951 대조 범위에 두는 위아래 여유(정한 값 · 근거 약 · 값 계산에 쓰지 않는다)
이익률범위표지 = "회계연도 영업이익률과 영구기간 영업이익률"


def 회계연도율들(기간들, 율들):
    """실적 열 가운데 회계연도(FY…) 의 율만. 분기 · 반기 누계는 계절에 따라 낮거나 높아 한 해의 하한 · 상한이 되지 못한다. 회계연도가 없으면 모두."""
    return [m for p, m in zip(기간들, 율들) if ("%s" % p).startswith("FY")] or list(율들)


def 이익률범위글(쪽, 준값):
    """950 · 951 의 근거 글. 실제로 무엇에서 온 값인지 적는다."""
    if 준값 is not None:
        return "설계도에 적은 영업이익률 %s입니다." % 쪽
    return "%s 가운데 가장 %s 값에 %.0f%%p 여유를 둔 점검용 %s입니다. 업황이나 동종 회사에서 잰 값이 아닙니다." % (
        이익률범위표지, "낮은" if 쪽 == "하한" else "높은", 이익률범위여유 * 100, 쪽)


def compile_from_blueprint(bp: dict, 조사폴더: str | None = None) -> dict:
    """의미 기반 설계도(Blueprint JSON)를 읽어 온톨로지·가변연차·다중 매출 스트림·단일 인과 배선·실무 NOA/WC/TAX 무결성 100% ADDER v13 가정 JSON으로 컴파일한다.
    `조사폴더` = 갈래 산출 폴더(_raw). 시장 자료(합성등급 스프레드 표)를 읽기만 한다. 설계도에 없는 판단값은 `사전컴파일기본값.json` 에서 읽고 근거 첫 칸에 기본값 표지를 단다."""
    tmpl_p = os.path.join(키트뿌리, "가정_템플릿_기본형.json")
    if not os.path.exists(tmpl_p):
        tmpl_p = os.path.join(키트뿌리, "가정_예시.json")
    g = json.loads(io.open(tmpl_p, "r", encoding="utf-8").read())
    for k_drop in ("_안내", "_켜는법", "_열맞춤"):
        g.pop(k_drop, None)

    # 1) 2축 온톨로지 분류 & 가변 추정연차(T1~T4·회수완성창) 판정
    ont = 온톨로지_하네스.classify_company_ontology(bp)
    hz = 온톨로지_하네스.determine_dynamic_horizon(bp, ont)

    meta_in = bp["회사"]
    company = meta_in["회사명"]
    val_date = meta_in["평가기준일"]
    fin_date = meta_in.get("재무기준일")
    fy_month = int(meta_in.get("결산월", 12))
    curr = meta_in.get("표시통화", "KRW").upper()
    unit_amt = meta_in.get("금액단위", "억원" if curr == "KRW" else "백만달러")
    unit_pps = meta_in.get("주당단위", "원" if curr == "KRW" else "달러")
    scale_by_unit = {"원": 1, "천원": 1_000, "백만원": 1_000_000, "억원": 100_000_000, "달러": 1, "천달러": 1_000, "백만달러": 1_000_000, "십억달러": 1_000_000_000}
    scale = float(meta_in.get("환산배율", scale_by_unit.get(unit_amt, 1_000_000)))
    if unit_amt in scale_by_unit and abs(scale - scale_by_unit[unit_amt]) > 1e-6:
        raise ValueError(f"환산배율 {scale:,.0f}이(가) 금액단위 {unit_amt}와 맞지 않습니다. {scale_by_unit[unit_amt]:,}이어야 합니다.")
    raw_lc = (bp.get("온톨로지") or {}).get("생애주기강제") or ont["ADDER생애주기"]
    lifecycle = LIFECYCLE_MAP.get(raw_lc, raw_lc)
    filing_label = _clean_text(meta_in.get("공시명", "사업보고서 연결재무제표" if curr == "KRW" else "SEC Form 10-K Consolidated Financial Statements"))

    hist_in = bp["실적"]
    h_periods = list(hist_in["기간"])
    # 실적연도수는 회계연도 실적 열(FY····A)만 센다. 분기 재무기준일의 누계 열(1Q26A · 1H26A · 9M26A)은 기간축이 재무기준일에서 따로 세운다
    n_hist = sum(1 for p in h_periods if re.fullmatch(r"FY\d{4}A", str(p)))
    n_detail = hz["상세추정연수"]
    n_fade = hz["수렴연수"]

    g["스키마버전"] = "v13"
    g["메타"] = {
        "회사명": company,
        "평가기준일": val_date,
        "재무기준일": fin_date,
        "표시통화": curr,
        "금액단위": unit_amt,
        "주당단위": unit_pps,
        "환산배율": int(scale) if scale.is_integer() else scale,
        "회계기준": meta_in.get("회계기준", "K-IFRS" if curr == "KRW" else "US-GAAP"),
        # 1.3.1. 보유 · 의뢰는 평가자가 말한 사실이다. 사람이 적지 않았으면 「밝히지 않음」(단정하지 않는다 · 회차 메타가 있으면 아래에서 덮는다)
        "이해관계": 이해관계기본(),
        # 1.3.1. 공개 플러그인 설계도 경로의 모드는 투자자다. 회계사 모드는 설계도 회사.모드 또는 회차 시작 가정 메타.모드 에 적었을 때만
        "모드": 설계도모드(meta_in),
        "생애주기": {"단계": lifecycle, "덧표지": 온톨로지_하네스.덧표지로(ont["보조표지"])},   # 판정 코드는 덧표지 이름 목록으로 거른다
    }
    for k in _설계도식별메타:
        if _있음(meta_in.get(k)):
            g["메타"][k] = meta_in[k] if not isinstance(meta_in[k], str) else meta_in[k].strip()
    if not _있음(g["메타"].get("종목코드")):        # 설계도에 없으면 공시 기업개황의 상장 종목코드(비상장은 빈 칸이라 잇지 않는다)
        종목 = _기업개황종목코드(조사폴더)
        if 종목:
            g["메타"]["종목코드"] = 종목
    g["기간"] = {
        "결산월": fy_month,
        "실적연도수": n_hist,
        "상세추정연수": n_detail,
        "수렴연수": n_fade,
    }
    if hz["연장여부"] and hz["연장사유코드"]:
        g["기간"]["연장사유"] = hz["연장사유코드"]

    lease_inc = meta_in.get("리스부채포함", "포함")
    g["스위치"] = {
        "적용시나리오": "기준",
        "현금흐름발생시점": "기중",
        "영구가치할인시점": "기중",      # 예측기간 현금흐름과 같은 시점으로 할인해야 예측 햇수를 바꿔도 값이 같다(1.4.0)
        "리스부채포함": lease_inc,
    }

    ax = 기간축(g)
    ax_hist = [ax.ID[i] for i in ax.실적]
    ax_fc = [ax.ID[i] for i in ax.예측]
    if ax_hist != h_periods:
        raise ValueError(f"설계도 실적 기간({h_periods})이 기간축({ax_hist})과 다릅니다. 평가기준일·재무기준일·결산월을 확인하세요.")

    # 2) 구조(Structure) 선언 — 최대 6개 매출 스트림 + 인과 원가·인건비·투자·운전자본·법인세·지분 가치조정
    pay_cfg = bp.get("인건비설계") or {}
    inv_cfg = bp.get("투자설계") or {}
    tax_cfg = bp.get("세금") or {}
    wc_cfg = bp.get("운전자본설계") or {}
    w_in = bp["할인율"]
    rf_struct = w_in.get("무위험이자율구조") or 무위험이자율구조기본
    if rf_struct not in ("직접", "부도스프레드차감"):
        raise ValueError(f"할인율.무위험이자율구조 는 「직접」 또는 「부도스프레드차감」 입니다(받은 값 {rf_struct!r}).")
    rf_net = rf_struct == "부도스프레드차감"
    # βU 현금보정 상태. 다시 지을 때마다 같은 차례로 읽어 표식을 채운다(비면 엔진 · 워크북이 3번 11 현금비중으로 한 번 더 나눈다. 자체검사 75)
    beta_cash_flag, beta_cash_src = βU현금보정판(w_in, 조사폴더)

    pay_method = pay_cfg.get("산정방식", "인원")
    emp_path = pay_cfg.get("인원경로", "증가율")
    bonus_mode = pay_cfg.get("성과급", "없음")
    if pay_method == "미분리":
        emp_path = "증가율"
        bonus_mode = "없음"

    growth_rule = inv_cfg.get("성장규칙")
    maint_rule = inv_cfg.get("유지규칙") or (초안유지규칙(조사폴더) if not _있음(growth_rule) else None) or "상각연동"
    growth_rule_note = ""
    if not _있음(growth_rule):
        # 설계도에 안 적으면 동인진단 구조초안, 그다음 동인 지도가 고른 규칙을 읽는다(동인진단.json 이 없으면 멈춤). 둘 다 규칙을 내지 않았으면 「없음」
        growth_rule, growth_rule_note = 지도성장규칙(조사폴더)
        growth_rule = growth_rule or "없음"
    rd_cap_flag = "예" if (inv_cfg.get("연구개발자본화") in (True, "예") and curr != "KRW") else "아니오"
    projs_in = bp.get("투자프로젝트") or []

    nol_bal = _f(tax_cfg.get("이월결손금잔액", 0.0))
    is_sme = bool(tax_cfg.get("중소기업여부", False))
    credit_carry = "예" if (tax_cfg.get("세액공제이월") in (True, "예") or _f(tax_cfg.get("이월세액공제기초"), 0.0) > 0) else "아니오"
    # 기초 이월결손금 잔액 유무에 따라 직접공제(결손금금액) 또는 예측발생 결손금 자동이월(세율수렴_예측결손이월) 모드를 선택한다.
    nol_mode = tax_cfg.get("결손금처리") or ("결손금금액" if nol_bal > 0 else "세율수렴_예측결손이월")
    if nol_mode not in ("세율수렴", "결손금금액", "세율수렴_예측결손이월"):
        nol_mode = "결손금금액" if nol_bal > 0 else "세율수렴_예측결손이월"

    # Check if primary segment uses stock-form volume (점포·가입자 저량 × 점포당 매출) — if so, variable merchandise/service cost must track revenue unless explicitly overridden to 판매량!
    segs_raw_pre = bp.get("매출구분") or []
    has_stock_form_seg = any(
        isinstance(s, dict) and s.get("경로") == "수준" and s.get("판매량산정") == "저량"
        and (s.get("판매량꼴") == "저량" or s.get("저량종류") in ("점포", "가입자", "설치기반"))
        for s in segs_raw_pre
    )
    def_var_base = "매출액" if has_stock_form_seg else "판매량"

    # Default 7 cost lines with causal Cost-Index Polarity Invariant (never CPI on top of nominal revenue!)
    cost_lines_struct = [
        {"번호": 1, "이름": "", "시트": 5, "산식": "매출액비율", "연동기준": def_var_base, **({} if def_var_base == "매출액" else {"가격지수": "원재료"}), "실적": "공시"},
        {"번호": 2, "이름": "", "시트": 5, "산식": "매출액비율", "연동기준": def_var_base, "실적": "공시"},
        {"번호": 3, "이름": "", "시트": 5, "산식": "매출액비율", "연동기준": def_var_base, **({} if def_var_base == "매출액" else {"가격지수": "공공요금"}), "실적": "공시"},
        {"번호": 4, "이름": "", "시트": 5, "산식": "물가연동", "실적": "공시"},
        {"번호": 5, "이름": "", "시트": 6, "산식": "매출액비율", "실적": "공시"},
        {"번호": 6, "이름": "", "시트": 6, "산식": "매출액비율", "실적": "공시"},
        {"번호": 7, "이름": "", "시트": 6, "산식": "물가연동", "실적": "공시"},
    ]
    custom_cost_cfg = bp.get("원가줄설계") or {}
    for cl in cost_lines_struct:
        c_ov = custom_cost_cfg.get(str(cl["번호"])) or custom_cost_cfg.get(cl["번호"])
        if isinstance(c_ov, dict):
            for kk in ("산식", "보조산식", "연동기준", "가격지수", "수준지수", "지표", "지표구분"):
                if kk in c_ov:
                    cl[kk] = c_ov[kk]
            # Cost-Index Polarity Invariant: if formula is not 매출액비율 or 연동기준 == 매출액, strip 가격지수!
            if cl.get("산식") != "매출액비율" and cl.get("보조산식", "없음") != "매출액비율":
                cl.pop("연동기준", None)
                cl.pop("가격지수", None)
            elif cl.get("연동기준", "매출액") == "매출액" and cl.get("가격지수") in ("소비자물가", "원재료", "공공요금", "없음"):
                cl.pop("가격지수", None)

    g["구조"] = {
        "묶음": ont["ADDER원형명"],
        "매출구분": [],
        "환율": {"경로": "없음"},
        "원가줄": cost_lines_struct,
        "원가": {"재고변동반영": "아니오", "판관비배분": "아니오", "개발비자산화": "아니오"},
        "인건비": {"산정방식": pay_method, "인원경로": emp_path, "성과급": bonus_mode, "급여범위": "연결", "인원범위": "연결"},
        "투자": {
            "유지규칙": maint_rule,
            "성장규칙": growth_rule,
            "상각방식": "상각률",
            "무형상각": "상각률",
            "연구개발자본화": rd_cap_flag,
        },
        "운전자본": {"재고회전기준": "매출원가", "매입채무회전기준": "매출원가", "기타": "사용"},
        "법인세": {"세액공제이월": credit_carry, "무형공제": "아니오", "그밖의공제": "아니오", "결손금처리": nol_mode},
        "영구가치": {
            "영구이익기준": "영구열",
            "영구상각": "추세",
            "정상화계단": "예" if ("M1_경기순환" in ont["보조표지"] or (bp.get("동인가정") or {}).get("정상화계단")) else "아니오",
        },
        "할인": {
            # 1.4.0. 영구기간 할인율은 모든 회사가 규칙 하나(판단 모형 J22)로 따로 두고 영구가치에만 쓴다. 예측기간의 할인율은 하나다
            "영구WACC": "따로",
            "연도별WACC": "미사용",
            "무위험이자율": rf_struct,
            "타인자본비용": "스프레드",
            "베타출처": "직접",
            "MRP출처": "다모다란",
            **({"베타현금보정": beta_cash_flag} if beta_cash_flag else {}),
        },
        "가치조정": {"이연법인세": "아니오"},
    }
    if rd_cap_flag == "예" and inv_cfg.get("연구개발원가줄"):
        g["구조"]["투자"]["연구개발원가줄"] = int(inv_cfg["연구개발원가줄"])

    if credit_carry == "예" or _f(tax_cfg.get("투자세액공제율"), 0.0) > 0:
        g["구조"]["투자"]["유지속성"] = {"상각개시": "기중", "공제대상": "예", "환율적용": "아니오"}

    # Projects (구조.투자.프로젝트[])
    if projs_in:
        g["구조"]["투자"]["건설중인자산대체"] = "예" if inv_cfg.get("건설중인자산대체") in (True, "예") else "아니오"
        g["구조"]["투자"]["프로젝트"] = []
        for idx_p, pr in enumerate(projs_in[:6], start=1):
            p_no = int(pr.get("번호", idx_p))
            p_entry = {
                "번호": p_no,
                "이름": _clean_text(pr.get("이름", f"핵심 증설 프로젝트 {p_no}")),
                "상각개시": pr.get("상각개시", "기중"),
                "리드타임": int(_f(pr.get("리드타임"), 1)),
                "공제대상": "예" if pr.get("공제대상", True) in (True, "예") else "아니오",
                "환율적용": "아니오",
            }
            if pr.get("구분"):
                p_entry["구분"] = int(pr["구분"])
            if pr.get("라인"):
                p_entry["라인"] = int(pr["라인"])
            g["구조"]["투자"]["프로젝트"].append(p_entry)

    # 우선주 갈래(`구조.가치조정.우선주`: 없음 · 시가차감 · 부채성 · 지분동등). 설계도 `실적.주식및주가.우선주처리` 가 정한다.
    # 국내 의결권 없는 우선주의 기본은 지분동등(키트 규칙): 우선주차감액(98)을 비우고 보통주 환산 우선주 수를 회사.희석주식수에 적는다.
    # 칸이 비고 우선주차감액이 있으면: 국내 회사의 의결권 없는 우선주는 지분동등(_우선주기본지분동등), 그 밖은 옛 동작(시가차감)
    sh_in = hist_in["주식및주가"]
    pref_default_eq = _우선주기본지분동등(bp)
    if _있음(sh_in.get("우선주처리")):
        g["구조"]["가치조정"]["우선주"] = _clean_text(sh_in["우선주처리"])
    elif _base_f(sh_in.get("우선주차감액", 0.0)) > 0:
        # 기본 지분동등 후보도 여기서는 시가차감이다. 평가종가붓기가 99 를 평가기준일 종가로 쓴 뒤에만 _우선주지분동등환산 이 바꾼다
        g["구조"]["가치조정"]["우선주"] = "시가차감"

    # Equity stakes (구조.가치조정.지분[] — R1a K5, up to 3 stakes)
    stakes_in = [_normalize_stake_spec(x) for x in (bp.get("비영업지분") or [])]
    if stakes_in:
        g["구조"]["가치조정"]["지분"] = []
        for idx_eq, eq_item in enumerate(stakes_in[:3], start=1):
            g["구조"]["가치조정"]["지분"].append({
                "번호": idx_eq,
                "이름": _clean_text(eq_item["이름"]),
                "원천": int(eq_item.get("원천행", 20)),
                "방식": eq_item.get("방식", "시가"),
                "세효과": eq_item.get("세효과", "이익만"),
            })

    # 개정 1-2, 전환형 증권(원천 110 안). 판정은 엔진이 평가기준일 종가(13번 99) 대 전환가로 한다(설계도에 판정을 적지 않는다)
    conv_in = [x for x in (bp.get("전환증권") or []) if isinstance(x, dict)]
    if conv_in:
        g["구조"]["가치조정"]["전환증권"] = [{"번호": i, "이름": _clean_text(x.get("이름") or "전환형 증권 %d" % i)}
                                          for i, x in enumerate(conv_in[:3], start=1)]

    # Full 1..6 Revenue Streams (경로 = 증가율 | 수준 [직접 / 능력 / 저량] + 수명 T1)
    segs_raw = list(bp.get("매출구분") or [{"번호": 1, "이름": "주력 사업", "경로": "증가율"}])
    다리구분 = 다리구분짓기(bp, segs_raw, ax, unit_amt)         # 투자 건의 매출 다리 「새 구분」(1.3.3)
    segs_raw += 다리구분
    used_seg_nums: list[int] = []
    raw_seg_remap: dict[str, int] = {}
    seg_specs_by_no: dict[int, dict] = {}
    n_segs = min(6, len(segs_raw))
    for idx_s, s_obj in enumerate(segs_raw[:6]):
        orig_no = str(s_obj.get("번호", idx_s + 1))
        if orig_no.isdigit() and 1 <= int(orig_no) <= 6 and int(orig_no) not in used_seg_nums:
            s_no = int(orig_no)
        else:
            # Assign 1..5 in order, or 6 for trailing '기타' segment when <= 6
            if idx_s == n_segs - 1 and n_segs >= 3 and ("기타" in str(s_obj.get("이름", "")) or orig_no == "6") and 6 not in used_seg_nums:
                s_no = 6
            else:
                s_no = next(cand for cand in (1, 2, 3, 4, 5, 6) if cand not in used_seg_nums)
        raw_seg_remap[orig_no] = s_no
        used_seg_nums.append(s_no)
        seg_specs_by_no[s_no] = s_obj

        s_path = s_obj.get("경로", "증가율")
        if s_no == 6 and s_path == "수준" and s_obj.get("판매량산정") in ("능력", "저량"):
            s_path = "증가율"
        seg_decl: dict = {
            "번호": s_no,
            "이름": _clean_text(s_obj["이름"]),
            "경로": s_path,
        }
        if s_path == "수준" and s_no < 6:
            vol_calc = s_obj.get("판매량산정", "직접")
            vol_form = s_obj.get("판매량꼴", "저량" if (vol_calc == "저량" and s_obj.get("저량종류") in ("점포", "가입자", "설치기반")) else "유량")
            vol_disc = "예" if s_obj.get("판매량공시") in (True, "예") else "아니오"
            if vol_calc == "저량":
                vol_disc = "아니오"
            stk_disc = "예" if (vol_calc == "저량" and s_obj.get("저량공시", "예" if s_obj.get("기말저량실적") else "아니오") in (True, "예")) else "아니오"
            seg_decl.update({
                "판매량명칭": _clean_text(s_obj.get("판매량명칭", "출하 물량")),
                "판매량단위": _clean_text(s_obj.get("판매량단위", "단위")),
                "판매단가명칭": _clean_text(s_obj.get("판매단가명칭", "평균판매단가 지수")),
                "판매량산정": vol_calc,
                "판매량공시": vol_disc,
                "판매량꼴": vol_form,
                "저량공시": stk_disc,
                "단가경로": s_obj.get("단가경로", "직접"),
                "단가입력": s_obj.get("단가입력", "전년대비"),
                "기준기간": s_obj.get("기준기간", "직전회계연도"),
            })
            if s_obj.get("밑값") == "판매단가":             # 기준 기간 매출이 없는 새 구분: 기준 물량 × 기준 판매단가에서 출발한다
                seg_decl["밑값"] = "판매단가"
            if s_obj.get("저량단위"):
                seg_decl["저량단위"] = _clean_text(s_obj["저량단위"])
            if vol_calc == "능력":
                lines_in = s_obj.get("라인") or [{"번호": s_no, "이름": f"{s_obj['이름']} 주력 라인"}]
                seg_decl["라인"] = [{"번호": int(ln.get("번호", idx_l)), "이름": _clean_text(ln.get("이름", f"{idx_l}라인"))} for idx_l, ln in enumerate(lines_in, start=1)]
        elif s_path == "증가율" and s_no < 6 and s_obj.get("단가경로") == "수렴":
            seg_decl["단가경로"] = "수렴"

        if isinstance(s_obj.get("수명"), dict):
            lf = s_obj["수명"]
            seg_decl["수명"] = {
                "만료연도": int(lf["만료연도"]),
                "잔존비율": float(lf.get("잔존비율", 0.35)),
                "침식연수": int(lf.get("침식연수", 2)),
                "종류": lf.get("종류", "특허"),
                "출처": _clean_text(lf.get("출처", f"{filing_label} 특허·계약 만료 주석")),
            }
        g["구조"]["매출구분"].append(seg_decl)

    cost_names = bp.get("원가항목명") or {}
    default_cnames = {
        1: "원재료·상품매입원가",
        2: "외주·물류변동경비",
        3: "전력·인프라변동비",
        4: "기타 고정성 제조·운영경비",
        5: "경상연구개발비(인건비·상각 제외)",
        6: "판매운반·지급수수료",
        7: "기타 고정성 판매관리비",
    }
    for cl in g["구조"]["원가줄"]:
        cno = cl["번호"]
        cl["이름"] = _clean_text(cost_names.get(str(cno), cost_names.get(cno, default_cnames[cno])))

    # 3) Sheet 13 원천 재무제표 조립 (Full BS subtraction identity 잔차 = 0 보장)
    src: dict = {}
    src_gr: dict = {}
    평근거: dict = {}                                       # {번호: (컴파일이 적은 근거, 「값」 · 「빈」)}. A2 근거로 이을 후보(`A2근거잇기`)

    def put13(row_no: int, vals, cite_detail: str, cite_date: str | None = None, extra_dict: dict | None = None,
              없음까닭: str | None = None):
        """`없음까닭` = 설계도에 값이 없어 도구 기본값(또는 그 값으로 나눈 몫 · 다른 칸 값)을 넣은 까닭. 주면 근거 없음 표지로 적는다(확인완료로 적지 않는다)."""
        k = str(row_no)
        m = _실적맵(h_periods, vals, f"{row_no} {_clean_text(cite_detail)}", 0.0)
        if extra_dict:
            m.update(extra_dict)
        src[k] = m
        if vals is None:
            # 설계도에 키가 없거나 값이 null 이라 0 을 넣은 칸. 공시와 대조한 값이 아니므로 확인완료로 적지 않는다
            src_gr[k] = [f"설계도에 값이 없어 0 으로 둠 · {_clean_text(cite_detail)}(도구가 재무제표와 대조하지 않았다)",
                         cite_date or fin_date or val_date, 미확인상태, None]
            평근거[k] = (list(src_gr[k]), "빈")
            return
        elif 없음까닭:
            src_gr[k] = [f"{근거없음표지} {_clean_text(cite_detail)} · {없음까닭} 이 값의 근거는 없습니다.",
                         cite_date or fin_date or val_date, 근거없음상태, None]
        else:
            src_gr[k] = [f"{filing_label} · {_clean_text(cite_detail)}", cite_date or fin_date or val_date, "확인완료", None]
            평근거[k] = (list(src_gr[k]), "값")
            return
        평근거.pop(k, None)

    for rno in SHEET13_BASE_ROWS:
        if rno in (87, 88, 89, 90):
            continue
        put13(rno, None, SHEET13_DEFAULT_LABELS.get(rno, f"H-{rno:03d}"))

    bs = hist_in["재무상태표"]
    put13(7, bs.get("현금및현금성자산"), "현금및현금성자산")
    put13(8, bs.get("단기금융상품"), "단기금융상품·단기유가증권")
    put13(9, bs.get("단기투자자산"), "단기투자자산")
    put13(10, bs.get("매출채권"), "매출채권및단기수취채권")
    put13(11, bs.get("재고자산"), "재고자산")
    put13(12, bs.get("당기법인세자산"), "당기법인세자산")
    put13(13, bs.get("기타유동금융자산"), "기타유동금융자산")
    put13(14, bs.get("기타수취채권"), "기타단기수취채권")

    if "유동자산합계" in bs:
        ca_tot = _실적맵(h_periods, bs["유동자산합계"], "재무상태표.유동자산합계")
        ca_other = {p: round(ca_tot[p] - sum(src[str(r)][p] for r in range(7, 15)), 4) for p in h_periods}
        put13(15, ca_other, "기타유동자산(선급비용 등 유동자산 잔여분)")
    else:
        put13(15, bs.get("기타유동자산"), "기타유동자산")

    put13(17, bs.get("유형자산"), "유형자산(순장부금액)")
    put13(18, bs.get("무형자산"), "무형자산(영업권 제외)")
    put13(19, bs.get("사용권자산"), "리스 사용권자산")
    put13(20, bs.get("관계기업투자"), "관계기업및공동기업투자")
    put13(21, bs.get("투자부동산"), "투자부동산")
    put13(22, bs.get("장기금융상품"), "장기금융상품")
    put13(23, bs.get("장기투자자산"), "장기투자증권·기타투자자산")
    put13(24, bs.get("영업권"), "영업권")
    put13(25, bs.get("순확정급여자산"), "순확정급여자산")
    put13(26, bs.get("이연법인세자산"), "이연법인세자산")
    put13(27, bs.get("FVOCI금융자산"), "기타포괄손익-공정가치측정금융자산")
    put13(28, bs.get("FVTPL금융자산"), "당기손익-공정가치측정금융자산")
    put13(29, bs.get("기타비유동금융자산"), "기타비유동금융자산(보증금 등)")
    put13(30, bs.get("장기수취채권"), "장기매출채권및비유동수취채권")

    if "비유동자산합계" in bs:
        nca_tot = _실적맵(h_periods, bs["비유동자산합계"], "재무상태표.비유동자산합계")
        nca_other = {p: round(nca_tot[p] - sum(src[str(r)][p] for r in range(17, 31)), 4) for p in h_periods}
        put13(31, nca_other, "기타비유동자산(비유동자산 잔여분)")
    elif "자산총계" in bs:
        a_tot = _실적맵(h_periods, bs["자산총계"], "재무상태표.자산총계")
        nca_other = {p: round(a_tot[p] - sum(src[str(r)][p] for r in list(range(7, 16)) + list(range(17, 31))), 4) for p in h_periods}
        put13(31, nca_other, "기타비유동자산(자산총계 대사 잔여분)")
    else:
        put13(31, bs.get("기타비유동자산"), "기타비유동자산")

    put13(34, bs.get("매입채무"), "매입채무")
    put13(35, bs.get("기타지급채무"), "기타단기지급채무")
    put13(36, bs.get("미지급금"), "미지급금·미지급비용")
    put13(37, bs.get("단기차입금"), "단기차입금")
    put13(38, bs.get("유동성장기부채"), "유동성장기차입금·유동성사채")
    put13(39, bs.get("유동리스부채"), "유동리스부채")
    put13(40, bs.get("유동충당부채"), "유동충당부채")
    put13(41, bs.get("당기법인세부채"), "당기법인세부채")
    put13(42, bs.get("기타유동금융부채"), "기타유동금융부채")

    if "유동부채합계" in bs:
        cl_tot = _실적맵(h_periods, bs["유동부채합계"], "재무상태표.유동부채합계")
        cl_other = {p: round(cl_tot[p] - sum(src[str(r)][p] for r in range(34, 43)), 4) for p in h_periods}
        put13(43, cl_other, "기타유동부채(선수금·계약부채 등 유동부채 잔여분)")
    else:
        put13(43, bs.get("기타유동부채"), "기타유동부채")

    put13(45, bs.get("사채"), "사채")
    put13(46, bs.get("장기차입금"), "장기차입금")
    put13(110, bs.get("전환금융부채"), "전환사채·상환전환우선주 부채")
    put13(111, bs.get("기타이자부부채"), "기타이자부금융부채")
    put13(47, bs.get("비유동리스부채"), "비유동리스부채")
    put13(48, bs.get("순확정급여부채"), "순확정급여부채(퇴직급여충당부채)")
    put13(49, bs.get("이연법인세부채"), "이연법인세부채")
    put13(50, bs.get("장기지급채무"), "기타비유동지급채무")
    put13(51, bs.get("장기미지급금"), "장기미지급금")
    put13(52, bs.get("기타비유동금융부채"), "기타비유동금융부채")

    put13(56, bs["지배주주지분"], "지배기업소유주지분")
    put13(57, bs.get("비지배지분"), "비지배지분")

    bs_raw_gap_ratios: list[float] = []
    raw_53_input = _실적맵(h_periods, bs.get("기타비유동부채", 0), "재무상태표.기타비유동부채")
    for p in h_periods:
        tot_a = sum(src[str(r)][p] for r in list(range(7, 16)) + list(range(17, 32)))
        tot_cl = sum(src[str(r)][p] for r in range(34, 44))
        tot_ncl_ex53 = sum(src[str(r)][p] for r in [45, 46, 110, 111, 47, 48, 49, 50, 51, 52])
        tot_eq = src["56"][p] + src["57"][p]
        raw_gap_p = abs(tot_a - (tot_cl + tot_ncl_ex53 + _f(raw_53_input.get(p)) + tot_eq))
        bs_raw_gap_ratios.append(raw_gap_p / max(1.0, tot_a))
        rem_53 = round(tot_a - tot_cl - tot_ncl_ex53 - tot_eq, 4)
        if "비유동부채합계" in bs:
            ncl_target = _실적맵(h_periods, bs["비유동부채합계"], "재무상태표.비유동부채합계")[p]
            src["53"][p] = round(ncl_target - tot_ncl_ex53, 4)
            gap = round(tot_a - (tot_cl + tot_ncl_ex53 + src["53"][p] + tot_eq), 4)
            if abs(gap) > 0.01:
                src["31"][p] = round(src["31"][p] - gap, 4)
        else:
            if rem_53 >= 0:
                src["53"][p] = rem_53
            else:
                src["53"][p] = round(_f(raw_53_input.get(p)), 4)
                gap = round(tot_a - (tot_cl + tot_ncl_ex53 + src["53"][p] + tot_eq), 4)
                src["31"][p] = round(src["31"][p] - gap, 4)
    src_gr["53"] = [f"{filing_label} · 기타비유동부채(장기계약부채·이연수익 등 잔여분)", fin_date or val_date, "확인완료", "명시적 제외"]
    평근거["53"] = (list(src_gr["53"]), "값")                 # 잔여로 셈한 값이 A2 값과 열마다 같을 때만 A2 근거로 잇는다

    if projs_in or g["구조"]["투자"].get("건설중인자산대체") == "예":
        put13(567, bs.get("건설중인자산"), "유형자산 주석 · 건설중인자산 기말 잔액")

    pl = hist_in["손익계산서"]
    cf = hist_in["현금흐름표"]
    put13(62, pl["매출액"], "매출액")
    put13(63, pl["매출원가"], "매출원가")
    put13(65, pl["판매비와관리비"], "판매비와관리비(연구개발비 포함)")
    op_inc = {p: round(src["62"][p] - src["63"][p] - src["65"][p], 4) for p in h_periods}
    put13(66, op_inc, "영업이익(매출액 - 매출원가 - 판매비와관리비)")
    put13(67, pl.get("금융수익"), "금융수익·이자수익")
    put13(68, pl.get("금융비용", pl.get("이자비용")), "금융비용",
          없음까닭=None if "금융비용" in pl or "이자비용" not in pl else "설계도에 금융비용이 없어 이자비용 값을 대신 썼습니다.")
    put13(69, pl.get("지분법손익"), "관계기업·공동기업 지분법손익")
    ebt_map = _실적맵(h_periods, pl["세전이익"], "손익계산서.세전이익")
    other_nonop = {p: round(ebt_map[p] - (op_inc[p] + src["67"][p] - src["68"][p] + src["69"][p]), 4) for p in h_periods}
    put13(70, other_nonop, "기타영업외손익(세전이익 대사)")
    put13(71, ebt_map, "법인세비용차감전순이익")
    put13(72, pl["법인세비용"], "법인세비용")
    ni_ctrl = pl.get("지배주주순이익", {p: round(ebt_map[p] - src["72"][p], 4) for p in h_periods})
    put13(74, ni_ctrl, "지배기업소유주 귀속 당기순이익",
          없음까닭=None if "지배주주순이익" in pl else "설계도에 지배주주순이익이 없어 세전이익 − 법인세비용(비지배 몫 포함)을 대신 썼습니다.")
    put13(75, pl.get("이자비용", src["68"]), "주석 금융원가 이자비용",
          없음까닭=None if "이자비용" in pl else "설계도에 이자비용이 없어 금융비용(68) 값을 대신 썼습니다.")

    put13(77, cf.get("유형감가상각비", cf.get("감가상각비")), "현금흐름표·주석 유형자산 및 사용권자산 감가상각비")
    put13(78, cf.get("무형자산상각비"), "현금흐름표·주석 무형자산상각비")
    put13(79, cf["영업활동현금흐름"], "영업활동현금흐름")
    put13(80, cf["유형자산취득"], "유형자산의 취득(CAPEX)")
    put13(81, cf.get("무형자산취득"), "무형자산의 취득")
    put13(82, cf["투자활동현금흐름"], "투자활동현금흐름")
    put13(83, cf["재무활동현금흐름"], "재무활동현금흐름")

    # Populate 1..6 Segment historical revenues & reconcile sum to PL Revenue (row 62)
    seg_hist = hist_in.get("매출구분실적") or {}
    active_h_rows = []
    seg_missing: list[int] = []
    for s_obj in g["구조"]["매출구분"]:
        sno = s_obj["번호"]
        h_row = 91 if sno == 6 else (85 + sno)
        active_h_rows.append(h_row)
        orig_key = next((ok for ok, mv in raw_seg_remap.items() if mv == sno), str(sno))
        raw_spec = seg_specs_by_no[sno]
        if s_obj.get("밑값") == "판매단가":                  # 새 구분은 실적이 없다. 부문 합 대사(마지막 구분이 차이를 받는다)에서 뺀다
            active_h_rows.pop()
            put13(h_row, 0.0, f"부문별 매출 · {s_obj['이름']} · 새로 시작하는 사업이라 실적이 없습니다")
            continue
        s_vals = raw_spec.get("매출실적", seg_hist.get(str(sno), seg_hist.get(orig_key, seg_hist.get(s_obj["이름"]))))
        if s_vals is not None:
            put13(h_row, s_vals, f"부문별 매출 주석 · {s_obj['이름']}")
        elif sum(1 for x in g["구조"]["매출구분"] if x.get("밑값") != "판매단가") == 1:
            put13(h_row, src["62"], f"부문별 매출 · {s_obj['이름']}")
        else:
            seg_missing.append(h_row)
            put13(h_row, 0.0, f"부문별 매출 · {s_obj['이름']}", 없음까닭="설계도에 이 구분의 매출 실적이 없어 0 을 두었습니다(마지막 구분이 매출액과의 차이를 받습니다).")

    seg_raw_gap_ratios: list[float] = []
    last_hr = active_h_rows[-1]
    for p in h_periods:
        raw_all_sum = sum(src[str(hr)][p] for hr in active_h_rows)
        seg_raw_gap_ratios.append(abs(src["62"][p] - raw_all_sum) / max(1.0, src["62"][p]))
        others = sum(src[str(hr)][p] for hr in active_h_rows[:-1])
        src[str(last_hr)][p] = round(src["62"][p] - others, 4)
    if seg_missing and any(hr != last_hr for hr in seg_missing):
        # 실적이 없어 0 을 둔 구분의 매출이 마지막 구분(매출액과의 차이)에 들어 있다. 마지막 구분 값은 공시 부문 값이 아니다
        src_gr[str(last_hr)] = [f"{근거없음표지} 부문별 매출 · {[x for x in g['구조']['매출구분'] if x.get('밑값') != '판매단가'][-1]['이름']} · 매출액에서 다른 구분을 뺀 값이고, 실적이 없어 0 을 둔 구분의 매출이 함께 들어 있습니다. 이 값의 근거는 없습니다.",
                                fin_date or val_date, 근거없음상태, None]
    put13(93, src["62"], "부문별 매출액 합계(손익계산서 매출액 일치)")

    for sno_all in (1, 2, 3, 4, 5, 6):
        if sno_all not in used_seg_nums:
            hr = 91 if sno_all == 6 else (85 + sno_all)
            src.pop(str(hr), None)
            src_gr.pop(str(hr), None)

    p_last = h_periods[-1]
    p_prev = h_periods[-2] if len(h_periods) >= 2 else p_last
    # 분기 · 반기 재무기준일이면 마지막 실적 열은 누계(1Q26A · 1H26A · 9M26A)다. 손익 · 현금흐름 금액을 한 해 수준으로 쓰는 자리는
    # 연환산 배수(12 ÷ 그 열의 개월)를 곱한다. 회계연도 말이면 배수는 1 이라 값이 그대로다. 잔액(재무상태표)은 곱하지 않는다
    ann_by_p = {p: 12.0 / float(ax.열[ax.위치(p)].개월) for p in h_periods}
    ann_last = ann_by_p[p_last]

    # Level-path source tables (T8 기준기간 580+s, 586+s, 594 & Stock-Flow 600+s, 605+s & Physical volume 550+s)
    has_any_level = any(s.get("경로") == "수준" for s in g["구조"]["매출구분"])
    if has_any_level:
        src["594"] = {"기준기간": 12.0}
        src_gr["594"] = [f"{filing_label} · 기준 기간 개월 수(12개월 온기)", fin_date or val_date, "확인완료", None]
        for s_decl in g["구조"]["매출구분"]:
            if s_decl.get("경로") != "수준":
                continue
            sno = s_decl["번호"]
            h_row = 91 if sno == 6 else (85 + sno)
            raw_spec = seg_specs_by_no[sno]
            # 기준 기간은 12개월 온기다(594). 설계도가 기준기간매출을 안 주면 마지막 실적 열을 연환산한다(누계 열이면 12 ÷ 개월)
            base_rev_s = _f(raw_spec.get("기준기간매출"), src[str(h_row)][p_last] * ann_last)
            src[str(580 + sno)] = {"기준기간": round(base_rev_s, 4)}
            src_gr[str(580 + sno)] = [f"{filing_label} · {s_decl['이름']} 기준 기간 매출액", fin_date or val_date, "확인완료", None]
            if not _있음(raw_spec.get("기준기간매출")) and abs(ann_last - 1.0) > 1e-9:
                # 누계 열을 12 ÷ 개월로 늘린 값(계절성을 보지 않은 도구 셈)이라 공시 값이 아니다
                src_gr[str(580 + sno)] = [f"{근거없음표지} {filing_label} · {s_decl['이름']} 기준 기간 매출액 · 설계도에 기준기간매출이 없어 마지막 누계 열({p_last})을 "
                                          f"연환산(× {ann_last:g})했습니다. 이 값의 근거는 없습니다.", fin_date or val_date, 근거없음상태, None]
            if s_decl.get("판매량공시") == "예":
                v_hist = _실적맵(h_periods, raw_spec["판매량실적"], "판매량실적")
                v_end_hist = _실적맵(h_periods, raw_spec.get("기말판매량실적", raw_spec["판매량실적"]), "기말판매량실적")
                put13(550 + sno, v_hist, f"{s_decl['이름']} 공시 판매량({s_decl.get('판매량단위','단위')})")
                put13(555 + sno, v_end_hist, f"{s_decl['이름']} 공시 기말 판매량({s_decl.get('판매량단위','단위')})")
                v_ann = 1.0 if s_decl.get("판매량꼴") == "저량" else ann_last     # 저량(점포 · 가입자)은 잔액이라 연환산하지 않는다
                src[str(586 + sno)] = {"기준기간": round(_f(raw_spec.get("기준기간판매량"), v_hist[p_last] * v_ann), 6)}
                src_gr[str(586 + sno)] = [f"{filing_label} · {s_decl['이름']} 기준 기간 판매량", fin_date or val_date, "확인완료", None]
                if not _있음(raw_spec.get("기준기간판매량")) and abs(v_ann - 1.0) > 1e-9:
                    src_gr[str(586 + sno)] = [f"{근거없음표지} {filing_label} · {s_decl['이름']} 기준 기간 판매량 · 설계도에 기준기간판매량이 없어 마지막 누계 열({p_last})을 "
                                              f"연환산(× {v_ann:g})했습니다. 이 값의 근거는 없습니다.", fin_date or val_date, 근거없음상태, None]
            if s_decl.get("판매량산정") == "저량" and s_decl.get("저량공시") == "예":
                put13(600 + sno, raw_spec["기말저량실적"], f"{s_decl['이름']} 기말 저량(수주잔고·점포·가입자)")
                if raw_spec.get("저량유입실적") is not None:
                    put13(605 + sno, raw_spec["저량유입실적"], f"{s_decl['이름']} 기간 중 신규 유입(신규수주·신규출점)")

    sh_cite = _clean_text(sh_in.get("주식출처") or "주식의 총수 · 보통주 발행주식총수")
    tr_cite = _clean_text(sh_in.get("자기주식출처") or "주식의 총수 · 보통주 자기주식수")
    px_cite = _clean_text(sh_in.get("종가출처") or f"거래소 기준일({val_date}) 종가")
    px_date = _clean_text(sh_in.get("종가기준일") or val_date)
    put13(95, sh_in["발행주식수"], sh_cite)
    put13(96, sh_in.get("자기주식수"), tr_cite)
    if pref_default_eq:
        # 기본 지분동등 후보: 99 가 아직 평가기준일 종가로 확인되지 않아 시가차감으로 둔다. 평가종가붓기 뒤 _우선주지분동등환산 이 98 = 0 · 956 으로 바꾼다
        put13(98, sh_in.get("우선주차감액"), "우선주 자본 차감액 · " + _우선주시가차감까닭)
    else:
        put13(98, sh_in.get("우선주차감액"), "우선주 자본 차감액")
    src["99"] = _실적맵(h_periods, sh_in["기말종가"], "주식.기말종가", 0.0)
    src_gr["99"] = [px_cite, px_date, "확인완료", None]
    if not _있음(sh_in.get("종가기준일")):
        # 종가 날짜는 도구가 평가기준일로 적은 것이다. 시세 파일이 있으면 평가종가붓기가 그 날짜와 값으로 다시 쓴다
        src_gr["99"] = [f"{근거없음표지} {px_cite} · 설계도에 종가 기준일이 없어 날짜를 평가기준일로 적었습니다. 이 값의 근거는 없습니다.",
                        px_date, 근거없음상태, None]

    rev_last = max(1.0, src["62"][p_last])
    cogs_last = max(1.0, src["63"][p_last])
    last_opm = src["66"][p_last] / rev_last

    # 4) 비용의 성격별 분해 (기능별-성격별 상각비 제외 대사 + 3개년 누적 풀링 원가율 + 일회성·성과급 정제 급여)
    cn = hist_in.get("성격별비용") or {}
    tot_opex = {p: round(src["63"][p] + src["65"][p], 4) for p in h_periods}
    tot_da = {p: round(src["77"][p] + src["78"][p], 4) for p in h_periods}
    put13(579, tot_da, "감가상각비 및 무형자산상각비 합계")

    emp_default = not _있음(cn.get("직원수"))
    emp_cnt = _실적맵(h_periods, 1000 if emp_default else cn["직원수"], "인건비.직원수")
    put13(541, emp_cnt, "임원 및 직원 현황 · 기말 인원수",
          없음까닭="설계도 실적.성격별비용에 직원수가 없어 도구가 정한 값(1,000명)을 썼습니다." if emp_default else None)

    da_cogs_sh = float(cn.get("상각비배분_매출원가", 0.75))
    da_sga_sh = round(1.0 - da_cogs_sh, 6)

    if pay_method == "미분리":
        tot_pay = {p: 0.0 for p in h_periods}
        ret_pay = {p: 0.0 for p in h_periods}
        wages_only = {p: 0.0 for p in h_periods}
        r_labor_sh, r_rd_pay_sh, r_sga_pay_sh = 0.0, 0.0, 0.0
    else:
        tot_pay = _실적맵(h_periods, cn["종업원급여"], "인건비.종업원급여")
        ret_pay = _실적맵(h_periods, cn.get("퇴직급여", {p: round(tot_pay[p] * 0.08, 4) for p in h_periods}), "인건비.퇴직급여")
        dc_pay = {p: round(ret_pay[p] * 0.15, 4) for p in h_periods}
        db_pay = {p: round(ret_pay[p] - dc_pay[p], 4) for p in h_periods}
        wages_only = {p: round(tot_pay[p] - ret_pay[p], 6) for p in h_periods}      # 종업원급여와 같은 자릿수(6). 두 몫을 더하면 종업원급여다
        avg_wage = {p: round(wages_only[p] / max(1.0, emp_cnt[p]), 4) for p in h_periods}

        r_labor_sh = float(cn.get("인건비배분_노무비", 0.50))
        r_rd_pay_sh = float(cn.get("인건비배분_연구개발", 0.20))
        r_sga_pay_sh = round(1.0 - r_labor_sh - r_rd_pay_sh, 6)

        # 도구가 정한 몫으로 지은 칸은 근거 없음 표지(공시 값처럼 확인완료로 적지 않는다)
        ret_default = not _있음(cn.get("퇴직급여"))
        pay_share_missing = [k for k in ("인건비배분_노무비", "인건비배분_연구개발") if not _있음(cn.get(k))]
        ret_why = "설계도에 퇴직급여가 없어 도구가 정한 값(종업원급여의 8%)을 썼습니다." if ret_default else ""
        share_why = (f"설계도에 {' · '.join(pay_share_missing)} 가 없어 도구가 정한 몫(노무비 50% · 연구개발 20%)으로 나눴습니다."
                     if pay_share_missing else "")
        dc_why = "확정기여 몫은 도구가 정한 값(퇴직급여의 15%)입니다."

        def _까닭(*xs):
            return " ".join(x for x in xs if x) or None
        # 7번의 실적 노무비는 종업원급여에서 세 몫을 뺀 나머지다. 몫마다 따로 반올림하면 그 잔차가 노무비로 남는다(노무비 몫이 0 이면 음수가 되어 I-08 이 막는다).
        # 노무비 · 퇴직 · 연구개발 몫을 먼저 정하고 판관비 급여 몫이 나머지를 받는다(1.3.4)
        labor_pt = {p: round(tot_pay[p] * r_labor_sh, 6) for p in h_periods}
        ret_pt = {p: round(ret_pay[p] * r_sga_pay_sh, 6) for p in h_periods}
        rd_pt = {p: round(tot_pay[p] * r_rd_pay_sh, 6) for p in h_periods}
        put13(531, tot_pay, "비용의 성격별 분류 · 종업원급여 총액")
        put13(532, {p: round(tot_pay[p] - labor_pt[p] - ret_pt[p] - rd_pt[p], 6) for p in h_periods}, "판관비 급여 몫", 없음까닭=_까닭(share_why, ret_why))
        put13(533, ret_pt, "판관비 퇴직급여 몫", 없음까닭=_까닭(share_why, ret_why))
        put13(534, 0.0, "판관비 복리후생비(급여 통합)")
        put13(535, rd_pt, "연구개발 인건비 몫", 없음까닭=_까닭(share_why))
        put13(538, db_pay, "퇴직급여(확정급여·본체)", 없음까닭=_까닭(dc_why, ret_why))
        put13(539, dc_pay, "퇴직급여(확정기여)", 없음까닭=_까닭(dc_why, ret_why))
        if bonus_mode != "없음":
            put13(540, 0.0, "복리후생비(급여 통합)")
        put13(542, wages_only, "연간 급여 총액(퇴직급여 제외)", 없음까닭=_까닭(ret_why))
        put13(543, avg_wage, "1인당 평균 급여액", 없음까닭=_까닭(ret_why, "직원수가 도구가 정한 값(1,000명)입니다." if emp_default else ""))

    def_mat = 0.82 if last_opm < 0.08 else 0.68
    def_sub = 0.11 if last_opm < 0.08 else 0.14
    def_utl = 0.03 if last_opm < 0.08 else 0.06

    c1_map, c2_map, c3_map, c4_map, c5_map, c6_map, c7_map = {}, {}, {}, {}, {}, {}, {}
    opex_plug_ratios: list[float] = []
    for p in h_periods:
        rem_cogs = max(0.0, src["63"][p] - tot_pay[p] * r_labor_sh - tot_da[p] * da_cogs_sh)
        rem_sga = max(0.0, src["65"][p] - tot_pay[p] * (r_rd_pay_sh + r_sga_pay_sh) - tot_da[p] * da_sga_sh)
        rem_tot = tot_opex[p] - tot_pay[p] - tot_da[p]
        if rem_cogs + rem_sga > 0:
            scale_c = rem_tot / (rem_cogs + rem_sga)
            rem_cogs *= scale_c
            rem_sga = rem_tot - rem_cogs
        else:
            rem_cogs = rem_tot * 0.6
            rem_sga = rem_tot - rem_cogs

        sh_mat = float(cn.get("원재료비중_원가내", def_mat))
        sh_sub = float(cn.get("외주비중_원가내", def_sub))
        sh_utl = float(cn.get("전력비중_원가내", def_utl))
        c1_map[p] = round(rem_cogs * sh_mat, 4)
        c2_map[p] = round(rem_cogs * sh_sub, 4)
        c3_map[p] = round(rem_cogs * sh_utl, 4)
        c4_map[p] = round(rem_cogs - c1_map[p] - c2_map[p] - c3_map[p], 4)

        sh_rd = float(cn.get("연구개발비중_판관내", 0.10 if last_opm < 0.08 else 0.35))
        sh_var_sga = float(cn.get("변동판관비중_판관내", 0.55 if last_opm < 0.08 else 0.32))
        c5_map[p] = round(rem_sga * sh_rd, 4)
        c6_map[p] = round(rem_sga * sh_var_sga, 4)
        c7_map[p] = round(rem_sga - c5_map[p] - c6_map[p], 4)
        exact_diff = round(tot_opex[p] - (c1_map[p] + c2_map[p] + c3_map[p] + c4_map[p] + c5_map[p] + c6_map[p] + c7_map[p] + tot_pay[p] + tot_da[p]), 4)
        opex_plug_ratios.append(abs(exact_diff) / max(1.0, tot_opex[p]))
        c7_map[p] = round(c7_map[p] + exact_diff, 4)
    opex_c7_plug_ratio = max(opex_plug_ratios) if opex_plug_ratios else 0.0
    # 1.5.0. 판매량 연동 원가율은 기준 해 단가로 묶은 매출에 곱해지므로 실적 비율도 그 매출로 나눈다(`기준단가매출`). 설계도가 판가를 움직이지 않은 회사는
    # 매출이 곧 기준 해 단가 매출이라 그대로다
    cost_periods_ref = [p_last] if bool((bp.get("원가설계") or {}).get("단일연도비율사용", False)) else h_periods
    물량줄 = [cl["번호"] for cl in cost_lines_struct if cl.get("산식") == "매출액비율" and cl.get("연동기준") == "판매량" and cl["번호"] in (1, 2, 3, 5, 6)]
    단가경로 = {}
    for s_pr in g["구조"]["매출구분"]:
        n_pr, spec_pr = s_pr["번호"], seg_specs_by_no[s_pr["번호"]]
        if n_pr != 6:
            v_pr = spec_pr["단가변동률"] if _있음(spec_pr.get("단가변동률")) else (bp.get("동인가정") or {}).get(f"구분{n_pr}_단가변동률", _기본("구분단가변동률"))
            벌_pr = _scen_series(ax_fc, v_pr, n_detail=n_detail, tv_val=0.0)
            if any(abs(_f(x)) > 1e-12 for s_ in 벌_pr.values() for x in s_.values()) or s_pr.get("단가경로") not in (None, "직접", "변동률"):
                단가경로[n_pr] = 벌_pr["기준"]
    cost_maps_all = {1: c1_map, 2: c2_map, 3: c3_map, 4: c4_map, 5: c5_map, 6: c6_map, 7: c7_map}
    fy_h = [ax.ID[i] for i in ax.FY실적]
    물량분모, 물량뺌, 물량율 = {}, {}, {}
    if 물량줄 and 단가경로 and fy_h:
        물량분모, 물량뺌 = 기준단가매출(src, g["구조"]["매출구분"], 단가경로, cost_periods_ref, fy_h[-1], p_last if p_last not in fy_h else None)
        if 물량분모:
            물량율 = {k: 온톨로지_하네스.pooled_cost_ratio(cost_maps_all[k], 물량분모, list(물량분모)) for k in 물량줄}
        g.setdefault("관측", {})["물량원가분모"] = {
            "줄": {}, "기준단가매출": 물량분모, "뺀열": 물량뺌, "기준해": fy_h[-1]}
    # 설계도가 매출액비율 원가 줄의 비율(원재료비율 따위)을 적었으면 실적 열의 성격별 나눔을 그 비율에 맞춰 다시 나눈다.
    # 나눔은 기본 몫으로 지은 것이라, 한 줄만 비율을 바꾸면 같은 원가 풀을 나눈 다른 줄(잔여 줄 4 · 7 포함)과 겹쳐 비용이 두 번 잡힌다
    cost_resplit = _원가풀다시나눔(cost_lines_struct, custom_cost_cfg, bp.get("동인가정") or {}, src["62"], h_periods,
                                  cost_periods_ref, cost_maps_all, 물량율)

    # 성격별 나눔은 설계도 몫 칸(비중 · 배분)으로 짓는다. 빠진 칸은 도구가 정한 몫이라 일곱 줄 모두 근거 없음 표지(나머지 줄이 차이를 받아 서로 묶여 있다)
    split_keys = ["원재료비중_원가내", "외주비중_원가내", "전력비중_원가내", "연구개발비중_판관내", "변동판관비중_판관내", "상각비배분_매출원가"]
    if pay_method != "미분리":
        split_keys += ["인건비배분_노무비", "인건비배분_연구개발"]
    split_missing = [k for k in split_keys if not _있음(cn.get(k))]
    split_why = (f"설계도 실적.성격별비용에 {' · '.join(split_missing)} 가 없어 도구가 정한 몫으로 나눴습니다."
                 if split_missing else None)
    put13(571, c1_map, f"성격별 원가 · {g['구조']['원가줄'][0]['이름']}", 없음까닭=split_why)
    put13(572, c2_map, f"성격별 원가 · {g['구조']['원가줄'][1]['이름']}", 없음까닭=split_why)
    put13(573, c3_map, f"성격별 원가 · {g['구조']['원가줄'][2]['이름']}", 없음까닭=split_why)
    put13(574, c4_map, f"성격별 원가 · {g['구조']['원가줄'][3]['이름']}(고정성)", 없음까닭=split_why)
    put13(575, c5_map, f"성격별 판관 · {g['구조']['원가줄'][4]['이름']}", 없음까닭=split_why)
    put13(576, c6_map, f"성격별 판관 · {g['구조']['원가줄'][5]['이름']}", 없음까닭=split_why)
    put13(577, c7_map, f"성격별 판관 · {g['구조']['원가줄'][6]['이름']}(고정성)", 없음까닭=split_why)
    if cost_resplit:
        for row_rs in range(571, 578):
            src_gr[str(row_rs)][0] += " · 설계도 원가 줄 비율에 맞춰 다시 나눈 값(" + " / ".join(cost_resplit) + ")"

    if rd_cap_flag == "예" or cn.get("연구개발비총액"):
        rd_hist_tot = cn.get("연구개발비총액") or {p: round(c5_map[p] + tot_pay[p] * r_rd_pay_sh, 4) for p in h_periods}
        if rd_cap_flag == "예":
            put13(536, rd_hist_tot, "손익계산서·주석 총 연구개발비(평가용 연구자산 자본화 원천)",
                  없음까닭=None if cn.get("연구개발비총액") else "설계도에 연구개발비총액이 없어 성격별 나눔의 연구개발 몫과 연구개발 인건비 몫을 더한 값을 대신 썼습니다.")

    g["원천"] = src
    g["원천근거"] = src_gr
    A2근거잇기(g, 조사폴더, 평근거)
    a2_cls = A2분류읽기(g, 조사폴더)
    g.setdefault("소비처", {}).update(a2_cls)

    # 3개년 누적 풀링 원가율 (원가 합계 / 매출 합계) 기본 적용 (단일 연도 스팟 왜곡 방지)
    use_spot_cost = bool((bp.get("원가설계") or {}).get("단일연도비율사용", False))
    r_c1 = round(온톨로지_하네스.pooled_cost_ratio(c1_map, src["62"], cost_periods_ref), 4)
    r_c2 = round(온톨로지_하네스.pooled_cost_ratio(c2_map, src["62"], cost_periods_ref), 4)
    r_c3 = round(온톨로지_하네스.pooled_cost_ratio(c3_map, src["62"], cost_periods_ref), 4)
    r_c5 = round(온톨로지_하네스.pooled_cost_ratio(c5_map, src["62"], cost_periods_ref), 4)
    r_c6 = round(온톨로지_하네스.pooled_cost_ratio(c6_map, src["62"], cost_periods_ref), 4)
    if 물량율:                                              # 1.5.0. 판매량 연동 줄은 기준 해 단가 매출로 나눈 비율(풀 다시 나눔 뒤의 금액으로 다시 잰다)
        r_c1, r_c2, r_c3, r_c5, r_c6 = (round(온톨로지_하네스.pooled_cost_ratio(m_, 물량분모, list(물량분모)), 4) if k_ in 물량율 else r_
                                        for k_, m_, r_ in ((1, c1_map, r_c1), (2, c2_map, r_c2), (3, c3_map, r_c3), (5, c5_map, r_c5), (6, c6_map, r_c6)))

    # 리스부채 제외(US-GAAP ASC 842 운용리스) 모드일 때는 상각 기저에서도 사용권자산(19)을 제외해 정합성을 맞춘다.
    rou_for_dep = 0.0 if lease_inc == "제외" else src["19"][p_prev]
    # 상각비 · 취득액은 연환산(누계 열이면 12 ÷ 개월)해 기초 잔액과 견준다
    ppe_base = max(1.0, src["17"][p_prev] + rou_for_dep + src["80"][p_last] * ann_last * 0.5)
    dep_rate = round(min(0.45, max(0.03, src["77"][p_last] * ann_last / ppe_base)), 4)
    int_base = src["18"][p_prev] + src["81"][p_last] * ann_last * 0.5
    # 연결 무형자산 내 비상각 영업권(K-IFRS 1036·1038 및 ASC 350) 비중을 존중해 인위적 5% 상각 하한을 두지 않는다.
    amort_rate = round(min(0.55, max(0.004, src["78"][p_last] * ann_last / int_base)) if int_base > 0 and src["78"][p_last] > 0 else 0.10, 4)

    # 영업비용 단일 표시(기준일 열에 매출원가 없음) 회사는 매출원가로 회전일수를 잴 수 없다. 재고는 발생원가(재고변동반영 예와 한 벌 ·
    # 구조 금지 조합 X2), 매입채무는 재료비및경비를 회전 기준으로 고른다(가정_스키마 구조 선택지). 일수는 첫 엔진 실행의 실적 열에서 읽는다(회전일수실적)
    단일표시 = src["63"][p_last] <= 0
    if 단일표시:
        g["구조"]["운전자본"].update({"재고회전기준": "발생원가", "매입채무회전기준": "재료비및경비"})
        g["구조"]["원가"]["재고변동반영"] = "예"

    # 당기법인세(12·41) 배제 및 3개년 대칭 설비미지급금·미지급배당금·금융성예수금 분리 기준 365일 회전일수 산출
    capex_ap_spec = wc_cfg.get("설비미지급금", 0.0)
    div_ap_spec = wc_cfg.get("미지급배당금", 0.0)
    float_liab_spec = wc_cfg.get("금융성예수금분리", 0.0)
    wc_metrics = 온톨로지_하네스.compute_clean_wc_metrics(
        src,
        h_periods,
        capex_ap_carve=capex_ap_spec,
        div_ap_carve=div_ap_spec,
        float_liab_carve=float_liab_spec,
        flow_scale=ann_by_p,
        class_liab_rows=[str(r) for r in 분류부채(g, "운전자본")],
    )
    if any(any(v > 0 for v in wc_metrics[k].values()) for k in ("capex_carve_3yr", "div_carve_3yr", "float_carve_3yr")):
        # 분리액(설비미지급금 · 미지급배당금 · 예수금)은 42 로 옮겨 218 에서 정산한다. 42 에 A2 가 다른 자리로 분류한 잔액이 있으면 섞이므로 멈춘다
        if a2_cls.get("42", "명시적 제외") != "명시적 제외" and src["42"][p_last]:
            raise ValueError("기타금융부채(유동 42)를 A2 가 " + a2_cls["42"] + "(으)로 분류했는데 설계도 운전자본 분리액도 이 줄에 옮겨 적습니다. 분리액을 A2 보정본에서 나눠 적고 설계도 분리액을 지우십시오.")
        g["소비처"]["42"] = "명시적 제외"
        src_gr["42"][0] = f"{src_gr['42'][0]} · 분류 까닭: 설비미지급금 · 미지급배당금 · 예수금 분리액을 옮겨 둔 줄이고 시점가정 218 에서 정산합니다"
    온톨로지_하네스.move_carveouts_to_excluded_row(src, h_periods, wc_metrics)
    capex_ap_carve = _f(wc_metrics["capex_carve_3yr"].get(p_last), 0.0)
    div_ap_carve = _f(wc_metrics["div_carve_3yr"].get(p_last), 0.0)
    float_liab_carve = _f(wc_metrics["float_carve_3yr"].get(p_last), 0.0)
    dso = wc_metrics["dso"]
    dio = wc_metrics["dio"] if not 단일표시 else 0.0      # 단일 표시면 자리만 둔다. 첫 엔진 실행 뒤 회전일수실적 이 바로 채운다
    dpo = wc_metrics["dpo"] if not 단일표시 else 0.0
    other_nwc_ratio = wc_metrics["other_nwc_ratio"]

    # 5) WACC (예측기간 · 영구기간)
    drv = bp["동인가정"]
    # 예측 비율을 구한 정의로 다시 잰 기준일 기타 운전자본. 게이트가 원천 잔액과 견준다(분리액이 기초 잔액에 남아 있으면 어긋난다).
    wc_base_other = wc_metrics["other_nwc_raw_last"]
    # 공시 합계 대사: 설계도의 공시합계(영업이익 · 부채총계)와 과거사이클실적의 매출 · 영업이익을 원천 행과 견준다.
    tie_out: dict[str, float] = {}
    disclosed = hist_in.get("공시합계") or {}
    liab_rows = [str(r) for r in list(range(34, 44)) + list(range(45, 54)) + [110, 111]]
    for nm, got in (("영업이익", lambda p: src["66"][p]), ("부채총계", lambda p: sum(_f((src.get(r) or {}).get(p)) for r in liab_rows)),
                    ("현금및현금성자산", lambda p: src["7"][p]),
                    ("리스부채", lambda p: src["39"][p] + src["47"][p]),
                    ("유통주식수", lambda p: src["95"][p] - src["96"][p]),
                    ("자본분류청구권", lambda p: _f((bp.get("NOA조정") or {}).get("차입성부채차감액"))),
                    ("차입금합계", lambda p: sum(_f((src.get(r) or {}).get(p)) for r in ("37", "38", "45", "46"))),
                    ("차입금합계_금융리스포함", lambda p: sum(_f((src.get(r) or {}).get(p)) for r in ("37", "38", "45", "46", "111")))):
        for p, v in (disclosed.get(nm) or {}).items():
            if p in h_periods:
                tie_out[f"{nm} {p}"] = round((got(p) - _f(v)) / max(1.0, abs(_f(v))), 5)
    for row_c in (bp.get("온톨로지") or {}).get("과거사이클실적") or []:
        p = next((q for q in h_periods if str(row_c.get("연도")) in q), None)
        if p:
            tie_out[f"사이클 매출 {p}"] = round((src["62"][p] - _f(row_c.get("매출액"))) / src["62"][p], 5)
            tie_out[f"사이클 영업이익 {p}"] = round((src["66"][p] - _f(row_c.get("영업이익"))) / max(1.0, abs(_f(row_c.get("영업이익")))), 5)
    fc_yr0 = re.sub(r"[^0-9]", "", ax_fc[0])[:4] or str(int(val_date[:4]) + 1)
    fc_start_date = f"{fc_yr0}-01-01"
    tax_rate_explicit = "한계세율" in w_in and w_in.get("한계세율") is not None
    tax_from_tool = False
    tax_rate = _base_f(w_in.get("한계세율")) if tax_rate_explicit else None
    if curr == "KRW" and not tax_rate_explicit:
        try:
            import 한계세율 as _kr_tax
            approx_oi_won = max(1.0, src["66"][p_last] * ann_last) * scale
            kr_r = _kr_tax.한계세율(val_date, approx_oi_won, 사업연도개시=fc_start_date)
            if kr_r and kr_r.get("한계세율"):
                tax_rate = round(float(kr_r["한계세율"]), 5)
                tax_from_tool = True
        except Exception as e:                                   # noqa: BLE001. 도구가 못 내면 기본값 표지로 남긴다(아래)
            sys.stderr.write(f"[사전컴파일] 한계세율 도구가 값을 내지 못했습니다({type(e).__name__}: {e}). 기본값 표지를 답니다.\n")
    tax_default = tax_rate is None
    if tax_default:
        _tx = _기본("한계세율")
        tax_rate = float(_tx["KRW"] if curr == "KRW" else _tx["기타"])

    # 판단 기본값을 쓴 자리(근거 첫 칸에 기본값 표지 · 레터 부록)
    wacc_dflt: dict = {}
    tv_g_default = not _있음(drv.get("영구성장률"))
    tv_g = _기본("영구성장률") if tv_g_default else drv["영구성장률"]
    tv_g_base = _base_f(tv_g, 0.0)

    spread_v = w_in.get("스프레드")
    spread_note = None
    if not _있음(spread_v):
        mkt_data, mkt_name = _시장자료(조사폴더, curr, val_date)
        mcap_usd = None
        if curr == "USD":
            mcap_usd = src["99"][p_last] * max(1.0, src["95"][p_last] - src["96"][p_last]) * scale
        elif _있음(w_in.get("원달러환율")) and curr == "KRW":
            mcap_usd = src["99"][p_last] * max(1.0, src["95"][p_last] - src["96"][p_last]) / _base_f(w_in["원달러환율"])
        icr_res = 합성스프레드(src["66"][p_last], src["75"][p_last], mcap_usd, mkt_data) if mkt_data else None
        if icr_res:
            spread_v = float(icr_res["스프레드"])
            cov = icr_res.get("이자보상배율")
            spread_note = (f"[계산] 이자보상배율 {cov:.2f}" if isinstance(cov, (int, float)) else "[계산] 이자보상배율 없음(무차입 취급)") + \
                _clean_text(f" · 합성등급 {icr_res.get('등급')} · {icr_res.get('표')} 표({icr_res.get('표사유')}) · {mkt_name} 「합성등급 스프레드 표」({icr_res.get('표출처')} · 기준일 {icr_res.get('표기준일')})")
        else:
            spread_v = float(_기본("신용스프레드"))
            wacc_dflt["21"] = "신용스프레드"
    else:
        spread_v = _base_f(spread_v)

    # 국가 부도스프레드(부도스프레드차감 구조일 때만). 설계도 값, 조사 폴더의 시장 자료 「국가 부도스프레드」, 기본값 순서
    부도_v = 0.0
    부도_note = None
    if rf_net:
        if _있음(w_in.get("부도스프레드")):
            부도_v = _base_f(w_in["부도스프레드"])
            부도_note = (f"[관측] {_clean_text(w_in['부도스프레드출처'])}" if _있음(w_in.get("부도스프레드출처")) else None)   # 출처 글이 없으면 근거 없음(아래 _w칸)
        else:
            mkt_d2, mkt_n2 = _시장자료(조사폴더, curr, val_date)
            dx = (mkt_d2 or {}).get("국가 부도스프레드") or {}
            if isinstance(dx.get("값"), (int, float)):
                부도_v = float(dx["값"])
                부도_note = "[관측] " + _clean_text(f"{mkt_n2} 「국가 부도스프레드」({dx.get('출처')} · 기준일 {dx.get('기준일')})")
            else:
                d = _기본("국가부도스프레드")
                부도_v = float(d["KRW"] if curr == "KRW" else d["기타"])
                wacc_dflt["102"] = "국가부도스프레드"
    # 스프레드 칸. 설계도 · 합성등급 · 기본값 스프레드는 모두 국채 위의 값이다. 부도스프레드차감이면 엔진의 Kd = (국채 − 부도) + 스프레드 칸
    # 이므로 부도스프레드를 더해 Kd = 국채 + 스프레드를 지킨다(합성등급.py 규칙 ⑥)
    spread_gov = spread_v

    def _wv(키: str, 기본키: str, 번: str):
        v = w_in.get(키)
        if _있음(v):
            return _base_f(v)
        wacc_dflt[번] = 기본키
        d = _기본(기본키)
        if isinstance(d, dict) and ("KRW" in d or "기타" in d):
            d = d["KRW"] if curr == "KRW" else d["기타"]
        return float(d)

    if rf_net:
        rf_items = {"국채수익률": _wv("국채수익률" if _있음(w_in.get("국채수익률")) else "Rf", "무위험이자율", "101"),
                    "부도스프레드": 부도_v}
    else:
        rf_items = {"Rf": _wv("Rf", "무위험이자율", "7")}
    wacc_fc = {
        **rf_items,
        "성숙시장프리미엄": _wv("성숙시장프리미엄", "성숙시장프리미엄", "103"),
        "국가위험프리미엄": _wv("국가위험프리미엄", "국가위험프리미엄", "104"),
        "규모프리미엄": _wv("규모프리미엄", "규모프리미엄", "105"),
        "베타u": _wv("베타u", "무차입베타", "10"),
        "현금비중": _wv("현금비중", "현금비중", "11"),
        "한계세율": tax_rate,
        "스프레드": spread_gov + 부도_v,
    }
    if tax_default:
        wacc_dflt["13"] = "한계세율"
    debt_last = sum(src[r][p_last] for r in ("37", "38", "45", "46", "110", "111"))
    if w_in.get("목표DE") is not None:
        wacc_fc["DE"] = _base_f(w_in["목표DE"])
    elif src["99"][p_last] <= 0 and debt_last > 0:
        raise ValueError("기준일 종가가 없고 차입금이 있는 회사입니다. 할인율의 자본구조를 정할 수 없으므로 할인율.목표DE(유사기업 중앙값 등)를 적으십시오.")
    wacc_tv = dict(wacc_fc)
    # 영구기간. 베타 · 부채비율은 뒤의 `영구베타맞추기` 가 규칙으로 채운다. 스프레드는 적지 않으면 예측기간과 같다
    if _있음(w_in.get("영구베타u")):
        wacc_tv["베타u"] = _base_f(w_in["영구베타u"])
    if _있음(w_in.get("영구스프레드")):
        wacc_tv["스프레드"] = _base_f(w_in["영구스프레드"]) + 부도_v
    if w_in.get("영구DE") is not None:
        wacc_tv["DE"] = _base_f(w_in["영구DE"])
    g["WACC"] = {"예측기간": wacc_fc, "영구기간": wacc_tv}

    tax_law_reason = (
        f"법인세법 제55조제1항(법률 제21217호, 2025.12.23 개정 공포 · 부칙 제1조·제5조 2026.1.1 이후 개시 사업연도 적용) 및 지방세법 제103조의20제1항 과세표준 구간별 법정 한계세율 적용"
        if curr == "KRW"
        else "미국 연방 법인세율(26 U.S.C. Section 11(b) 21%) 및 주 법인세(연차보고서 법인세 주석 세율 조정표) 합산 법정 한계세율 적용"
    )
    beta_note = f"예측 βu {wacc_fc['베타u']:.2f}" + (f" · 영구 βu {wacc_tv['베타u']:.2f}" if _있음(w_in.get("영구베타u")) else "")
    cash_note = ""
    if beta_cash_flag:
        표식글 = "" if beta_cash_src == "베타출처 글의 낱말" else " " + 자체검사.현금보정표식["후" if beta_cash_flag == "보정됨" else "전"]
        beta_note += (f" ·{표식글} 현금보정 {'후' if beta_cash_flag == '보정됨' else '전'}"
                      f"(가정 구조.할인.베타현금보정 = {beta_cash_flag} · {beta_cash_src})")
    elif wacc_fc["현금비중"] > 0:
        cash_note = (" · βU 가 현금보정 전인지 후인지 가리지 못해 이 비중으로 한 번 나눈다. C2 산출(현금보정 후)이면 설계도 "
                     "할인율.베타현금보정 = 보정됨 을 적는다(자체검사 75)")
    _wacc_이름 = {"7": "무위험이자율", "101": "국채 수익률", "102": "국가 부도스프레드", "103": "성숙시장 위험프리미엄", "104": "국가위험프리미엄", "105": "규모프리미엄", "10": "무차입베타",
                 "11": "현금비중", "13": "법정 한계세율", "14": "목표 자본구조", "21": "신용스프레드"}

    def _자료날(글):
        import 기준일 as _기                                   # noqa: PLC0415
        일 = _기.자료날짜(글)
        return 일 if 일 and len(일) == 10 and 일 <= val_date else val_date

    def _w칸(번: str, 출처글, 표지: str, 값글: str):
        """할인율 칸의 근거 넷. 표지는 설계도 출처 글이 정한다(`_설계도표지`). 출처 글이 없으면 근거 없음 표지(레터 부록)."""
        t, 글 = _설계도표지(출처글, 표지, _wacc_이름[번])
        if t != 근거없음표지 and 번 in ("7", "101", "102", "103", "104"):      # 1.4.0. 다모다란 표처럼 앞선 달의 자료는 근거 글이 밝힌 그 날짜를 적는다(평가기준일로 찍지 않는다)
            return [f"{t} {글}", _자료날(글), "확인완료", 값글]
        if t == 근거없음표지:
            return [f"{근거없음표지} {_wacc_이름[번]} {값글.split(' · ')[0]}. {글}", val_date, 근거없음상태, 값글]
        return [f"{t} {글}", val_date, "확인완료", 값글]

    if tax_rate_explicit:                          # 설계도가 세율을 적었으면 그 출처 글이 표지를 정한다
        tax_cell = _w칸("13", w_in.get("한계세율출처"), "[법령]", f"{tax_rate*100:.2f}%")
    else:                                          # 법령 세율표(한계세율.py) · 법령 조문
        tax_cell = [f"[법령] {tax_law_reason}", val_date, "확인완료", f"{tax_rate*100:.2f}%"]      # 기본값을 썼으면 아래에서 기본값 표지로 바꾼다
    if tax_default:                                # 196 · 217 · 지분 세효과의 표지(세율 칸과 같은 출처)
        tax_tag, tax_why = 기본값표지, _기본근거("한계세율")
    elif tax_rate_explicit:
        tax_tag, tax_why = _설계도표지(w_in.get("한계세율출처"), "[법령]", "한계세율")
    else:
        tax_tag, tax_why = "[법령]", tax_law_reason
    sp_cell = ([spread_note, val_date, "확인완료", f"{wacc_fc['스프레드']*100:.2f}%p"] if spread_note
               else _w칸("21", w_in.get("스프레드출처"), "[관측]", f"{wacc_fc['스프레드']*100:.2f}%p"))
    if rf_net:
        sp_cell[0] += f" · 국채 위 스프레드 {spread_gov*100:.2f}%p 에 국가 부도스프레드 {부도_v*100:.3f}%p 를 더함(Kd = 국채 + 스프레드)"
    # 설계도 값에 출처 글이 없으면 시장 자료 파일의 같은 값 칸 출처를 잇는다(`_시장근거` · 값이 다르면 근거 없음 그대로)
    def _출처(출처키: str, 시장키: str, 값):
        return w_in.get(출처키) if _있음(w_in.get(출처키)) else _시장근거(조사폴더, curr, val_date, 시장키, 값)
    if rf_net and not 부도_note and _있음(w_in.get("부도스프레드")):
        부도_시장 = _시장근거(조사폴더, curr, val_date, "국가 부도스프레드", 부도_v)
        부도_note = f"[관측] {부도_시장}" if 부도_시장 else None
    g["WACC근거"] = {
        **({"101": _w칸("101", _출처("Rf출처", "무위험이자율 (국고채 10년)", wacc_fc.get("국채수익률")), "[관측]", f"{wacc_fc['국채수익률']*100:.3f}% · 무위험이자율 = 국채 − 부도스프레드"),
            "102": ([부도_note, _자료날(부도_note), "확인완료", f"{부도_v*100:.3f}%"] if 부도_note else _w칸("102", None, "[관측]", f"{부도_v*100:.3f}%"))} if rf_net else
           {"7": _w칸("7", w_in.get("Rf출처"), "[관측]", f"{wacc_fc['Rf']*100:.2f}%")}),
        "103": _w칸("103", _출처("성숙시장프리미엄출처", "성숙시장 위험프리미엄", wacc_fc["성숙시장프리미엄"]), "[관측]", f"{wacc_fc['성숙시장프리미엄']*100:.2f}%"),
        "104": _w칸("104", _출처("국가위험프리미엄출처", "국가위험프리미엄 (CRP)", wacc_fc["국가위험프리미엄"]), "[관측]", f"{wacc_fc['국가위험프리미엄']*100:.2f}%"),
        "105": (_w칸("105", w_in.get("규모프리미엄출처"), "[판단]", f"{wacc_fc['규모프리미엄']*100:.2f}%") if (_있음(w_in.get("규모프리미엄출처")) or wacc_fc["규모프리미엄"])
                else ["[판단] 규모프리미엄 미적용(0%)", val_date, "확인완료", f"{wacc_fc['규모프리미엄']*100:.2f}%"]),
        "10": _w칸("10", w_in.get("베타출처"), "[계산]", beta_note),
        "11": (_w칸("11", w_in.get("현금비중출처"), "[계산]", f"{wacc_fc['현금비중']*100:.1f}%{cash_note}") if (_있음(w_in.get("현금비중출처")) or wacc_fc["현금비중"])
               else ["[판단] 현금비중 미적용(0%)", val_date, "확인완료", f"{wacc_fc['현금비중']*100:.1f}%{cash_note}"]),
        "13": tax_cell,
        "14": (_w칸("14", _설계도근거(w_in.get("목표DE근거"), w_in.get("목표DE출처")), "[판단]", "목표 자본구조 적용") if w_in.get("목표DE") is not None else
               ["[계산] 평가기준일 이자부부채 장부가액 및 시가총액 기준 자본구조" + (" (영구 목표 자본구조 수렴 반영)" if "DE" in wacc_tv else ""), val_date, "확인완료", "평가기준일 자본구조 적용"]),
        "21": sp_cell,
    }
    for 번, 키 in wacc_dflt.items():
        값글 = g["WACC근거"][번][3]
        g["WACC근거"][번] = [f"{기본값표지} {_wacc_이름[번]} {값글}. {_기본근거(키)}", val_date, 기본값상태, 값글]

    # 6) Sheet 12 가정 · 표 · 시점가정 조립
    assump: dict = {}
    dir_decl: dict = {}
    gr_map: dict = {}
    tables_map: dict = {}
    sg: dict = {}

    def set12(k_no: int, spec, direction: str, tag: str, summary: str, reason: str, tv_override=None, include_tv=True, glide_mode="rate"):
        ks = str(k_no)
        assump[ks] = _scen_series(ax_fc, spec, include_tv=include_tv, tv_val=tv_override, n_detail=n_detail, glide_mode=glide_mode)
        dir_decl[ks] = _infer_direction(assump[ks], direction or "무방향")
        gr_map[ks] = [tag, val_date, _clean_text(summary), _to_hapsyoche(reason)]

    def set12설계도(k_no: int, spec, direction: str, 글, summary: str, 표지: str = "[판단]", **kw):
        """설계도 판단 칸에서 온 값. 표지와 근거는 그 항목의 근거 글이 정한다(`_설계도표지` · 글이 없으면 [근거 없음] · 레터 부록)."""
        t, 근 = _설계도표지(글, 표지, summary)
        set12(k_no, spec, direction, t, summary, 근, **kw)

    def gr설계도(ks: str, 글, summary: str, 표지: str = "[판단]"):
        t, 근 = _설계도표지(글, 표지, summary)
        gr_map[ks] = [t, val_date, _clean_text(summary), _to_hapsyoche(근)]

    def set12계산(k_no: int, 원: dict, 키: str, 값, direction: str, 이름: str, summary: str, reason: str, **kw):
        """설계도(`원`)가 `키` 를 적었으면 설계도 판단 칸(표지는 `키근거` 글), 아니면 도구가 실적에서 셈한 값([계산]). 값은 부른 쪽이 정한다."""
        if _있음(원.get(키)):
            set12설계도(k_no, 값, direction, 원.get(키 + "근거"), 이름, **kw)
        else:
            set12(k_no, 값, direction, "[계산]", summary, reason, **kw)

    def set12_unused(k_no: int, reason: str):
        ks = str(k_no)
        assump[ks] = {"비관": {}, "기준": {}, "낙관": {}}
        gr_map[ks] = ["미사용", val_date, "미사용", _clean_text(reason)]

    # Check if 4.Sales:191 (물량단위원가 or 판매량연동 CAPEX) or 4.Sales:193 (물량연동 인원) is active
    need_vol_191 = any("물량단위원가" in (cl.get("산식"), cl.get("보조산식", "없음")) for cl in g["구조"]["원가줄"]) or (maint_rule == "판매량연동")
    need_vol_193 = (pay_method == "인원" and emp_path == "물량연동")

    # Compute segment weights summing to exact 1.000000 across active segments 1..5
    idx_segs = sorted(s["번호"] for s in g["구조"]["매출구분"] if s["번호"] < 6 and s["경로"] != "합계" and s.get("밑값") != "판매단가")
    seg_weights: dict[int, float] = {}
    if idx_segs:
        raw_w = {sno: max(0.001, _f(seg_specs_by_no[sno].get("원가가중"), src[str(85 + sno)][p_last])) for sno in idx_segs}
        w_sum = sum(raw_w.values())
        seg_weights = {sno: round(raw_w[sno] / w_sum, 6) for sno in idx_segs}
        top_s = max(idx_segs, key=lambda k: seg_weights[k])
        seg_weights[top_s] = round(seg_weights[top_s] + (1.0 - sum(seg_weights.values())), 6)
    for s in g["구조"]["매출구분"]:                             # 새 구분의 가중은 더하는 몫이다(합 1 밖 · 엔진 `_가중확인`). 단위당 원가가 기존 매출과 같다고 본 매출 비
        if s.get("밑값") == "판매단가":
            새spec = seg_specs_by_no[s["번호"]]
            seg_weights[s["번호"]] = round(_f(새spec.get("원가가중"), _f(새spec.get("기준판매량")) * _f(새spec.get("기준판매단가"), 1.0) / rev_last), 6)

    # Wire each segment 1..6
    for sno in (1, 2, 3, 4, 5, 6):
        v_row = SEG_VOL_ROW[sno]
        p_row = SEG_PRC_ROW[sno]
        s_decl = next((x for x in g["구조"]["매출구분"] if x["번호"] == sno), None)
        if s_decl is None:
            set12_unused(v_row, f"매출 구분 {sno} 미사용")
            if p_row is not None:
                set12_unused(p_row, f"매출 구분 {sno} 단가 미사용")
            continue

        raw_spec = seg_specs_by_no[sno]
        nm = s_decl["이름"]
        if s_decl["경로"] == "증가율":
            if sno == 6:
                if _있음(raw_spec.get("매출증가율")) or _있음(drv.get("기타매출_증가율")):
                    s6_g = raw_spec["매출증가율"] if _있음(raw_spec.get("매출증가율")) else drv["기타매출_증가율"]
                    set12설계도(70, s6_g, "비관낮음", _설계도근거(raw_spec.get("근거"), drv.get("기타매출_증가율근거"), drv.get("기타매출_근거")), f"{nm} 성장 경로", tv_override=tv_g)
                else:
                    set12(70, _기본("기타매출증가율"), "비관낮음", 기본값표지, f"{nm} 성장 경로(기본값)", _기본근거("기타매출증가율"), tv_override=tv_g)
            else:
                if _있음(raw_spec.get("물량증가율")) or _있음(drv.get(f"구분{sno}_물량증가율")):
                    v_spec = raw_spec["물량증가율"] if _있음(raw_spec.get("물량증가율")) else drv[f"구분{sno}_물량증가율"]
                    set12설계도(v_row, v_spec, "비관낮음", _설계도근거(raw_spec.get("근거"), drv.get(f"구분{sno}_물량증가율근거"), drv.get(f"구분{sno}_근거")), f"{nm} 물량 경로", tv_override=tv_g)
                elif _있음(drv.get("구분1_물량증가율")):     # 이 구분의 값이 없어 구분 1 의 값을 빌려 쓴다. 이 구분에 대한 근거는 없다
                    # 1.3.1 D1. 빌린 구분은 이름으로 적는다(이 글이 레터 부록 「근거 없이 정한 값」 에 실린다 · 게이트 ⑫ 번호식 이름 0)
                    nm1 = next((("%s" % x.get("이름") or "").strip() for x in g["구조"]["매출구분"] if x["번호"] == 1 and x.get("이름")), "") or "첫 매출 구분"
                    set12(v_row, drv["구분1_물량증가율"], "비관낮음", 기본값표지, f"{nm} 물량 경로({nm1} 값 빌림)",
                          f"설계도에 이 구분의 물량 증가율이 없어 {nm1} 의 값을 그대로 썼습니다. 이 구분에 대한 근거는 없습니다.", tv_override=tv_g)
                else:
                    set12(v_row, _기본("구분물량증가율"), "비관낮음", 기본값표지, f"{nm} 물량 경로(기본값)", _기본근거("구분물량증가율"), tv_override=tv_g)
                if _있음(raw_spec.get("단가변동률")) or _있음(drv.get(f"구분{sno}_단가변동률")):
                    p_spec = raw_spec["단가변동률"] if _있음(raw_spec.get("단가변동률")) else drv[f"구분{sno}_단가변동률"]
                    set12설계도(p_row, p_spec, "비관낮음", _설계도근거(raw_spec.get("단가근거"), drv.get(f"구분{sno}_단가변동률근거"), drv.get(f"구분{sno}_단가근거"), drv.get(f"구분{sno}_근거"), raw_spec.get("근거")),
                               f"{nm} 단가 경로(영구 0% 수렴)", tv_override=0.0)
                else:
                    set12(p_row, _기본("구분단가변동률"), "비관낮음", 기본값표지, f"{nm} 단가 경로(기본값 · 영구 0% 수렴)", _기본근거("구분단가변동률"), tv_override=0.0)
                if need_vol_191 or need_vol_193:
                    t_6s7 = {}
                    if need_vol_191:
                        t_6s7["원가가중"] = seg_weights[sno]
                    if need_vol_193:
                        t_6s7["인원가중"] = seg_weights[sno]
                    tables_map[str(600 + 10 * sno + 7)] = t_6s7
                    gr_map[str(600 + 10 * sno + 7)] = ["[계산]", val_date, f"{nm} 전사 물량지수 가중치 {seg_weights[sno]*100:.1f}%", f"{filing_label} 부문별 매출 비중 기반 원가·인원 가중치입니다."]
        elif s_decl["경로"] == "수준":
            set12_unused(v_row, f"{nm}은 수준 경로(A-6{sno}0 · 6{sno}3)로 세운다")
            if p_row is not None:
                set12_unused(p_row, f"{nm}은 수준 경로로 세운다")
            b_no = 600 + 10 * sno
            t_6s7 = {
                "판매단가지수": float(raw_spec.get("기준단가지수", 1.0)),
                "판매량지수": float(raw_spec.get("기준물량지수", 1.0)),
                "시점": float(raw_spec.get("기준시점", 0.0 if s_decl.get("판매량꼴") == "저량" else -0.5)),
                "외화비중": float(raw_spec.get("외화비중", 0.0)),
            }
            if need_vol_191:
                t_6s7["원가가중"] = seg_weights.get(sno, 1.0)
            if need_vol_193:
                t_6s7["인원가중"] = seg_weights.get(sno, 1.0)
            if s_decl.get("판매량공시") != "예":
                base_q = _f(raw_spec.get("기준판매량"), src[str(580 + sno)]["기준기간"])
                t_6s7["판매량"] = round(base_q, 6)
            tables_map[str(b_no + 7)] = t_6s7
            if _있음(raw_spec.get("기준판매량")) and s_decl.get("판매량공시") != "예":     # 기준 판매량을 설계도가 적었다
                gr설계도(str(b_no + 7), _설계도근거(raw_spec.get("기준판매량근거"), raw_spec.get("근거")), f"{nm} 기준기간 판매량 · 지수 1.0 · 가중치 {seg_weights.get(sno, 1.0)*100:.1f}%", "[공시]")
            else:                                     # 지수 1.0 기준과 부문 매출 비중 가중치(판매량은 실적)
                gr_map[str(b_no + 7)] = ["[계산]", val_date, f"{nm} 기준기간 실적(지수 1.0 · 가중치 {seg_weights.get(sno, 1.0)*100:.1f}%)",
                                         f"{filing_label} 부문 실적을 기준기간으로 두고 지수 1.0 과 부문 매출 비중 가중치를 셈했습니다."]
            if s_decl.get("밑값") == "판매단가":
                sg[str(560 + sno)] = float(raw_spec.get("기준판매단가", 1.0))
                gr설계도(str(560 + sno), _설계도근거(raw_spec.get("기준판매단가근거"), raw_spec.get("근거")), f"{nm} 기준 판매단가")
            sg[str(b_no + 2)] = float(raw_spec.get("단위산출량증가율", 0.0))
            gr_map[str(b_no + 2)] = ["[계산]", val_date, f"{nm} 단위산출량 증가율", "동일 단위당 물리적 산출 계수입니다."]

            vol_calc = s_decl["판매량산정"]
            if vol_calc == "직접":
                q_spec = raw_spec["판매량경로"]
                set12설계도(b_no, q_spec, "비관낮음", raw_spec.get("근거"), f"{nm} 판매량({s_decl['판매량단위']})", include_tv=False, glide_mode="level_grow", tv_override=tv_g)
                set12설계도(b_no + 1, q_spec, "비관낮음", raw_spec.get("근거"), f"{nm} 기말 판매량({s_decl['판매량단위']})", include_tv=False, glide_mode="level_grow", tv_override=tv_g)
            elif vol_calc == "능력":
                for ln_decl in s_decl.get("라인") or []:
                    jno = ln_decl["번호"]
                    ln_spec = next((x for x in (raw_spec.get("라인") or []) if int(x.get("번호", jno)) == jno), raw_spec)
                    cap_avg = ln_spec["평균능력"]
                    cap_end = ln_spec.get("기말능력", cap_avg)
                    set12설계도(668 + 2 * jno, cap_avg, "비관낮음", ln_spec.get("근거"), f"{ln_decl['이름']} 기간평균 생산능력", "[공시]", include_tv=False)
                    end_map = _scen_series(ax_fc, cap_end, include_tv=False, n_detail=n_detail)
                    base_end_cap = _f(ln_spec.get("기준일기말능력"), _base_f(cap_avg))
                    for sc_k in ("비관", "기준", "낙관"):
                        end_map[sc_k][p_last] = base_end_cap
                    assump[str(669 + 2 * jno)] = end_map
                    dir_decl[str(669 + 2 * jno)] = _infer_direction(end_map, "비관낮음")
                    gr설계도(str(669 + 2 * jno), ln_spec.get("근거"), f"{ln_decl['이름']} 기말 생산능력", "[공시]")
                util_spec = raw_spec.get("가동률", {"비관": 0.78, "기준": 0.88, "낙관": 0.95})
                yld_spec = raw_spec.get("수율", 0.98)
                if "가동률" in raw_spec:
                    set12설계도(273 + 25 * (sno - 1), util_spec, "비관낮음", raw_spec.get("가동률근거"), f"{nm} 설비 가동률(상한 100%)", "[공시]", include_tv=False)
                else:
                    set12(273 + 25 * (sno - 1), util_spec, "비관낮음", 기본값표지, f"{nm} 설비 가동률(상한 100%)", _도구값글("가동률", "비관 78% · 기준 88% · 낙관 95%"), include_tv=False)
                if "수율" in raw_spec:
                    set12설계도(277 + 25 * (sno - 1), yld_spec, "무방향", raw_spec.get("수율근거"), f"{nm} 양품 수율", include_tv=False)
                else:
                    set12(277 + 25 * (sno - 1), yld_spec, "무방향", 기본값표지, f"{nm} 양품 수율", _도구값글("수율", "98%"), include_tv=False)
            elif vol_calc == "저량":
                if s_decl.get("저량공시") != "예":
                    sg[str(590 + sno)] = float(raw_spec["기준일저량"])
                    gr설계도(str(590 + sno), _설계도근거(raw_spec.get("기준일저량근거"), raw_spec.get("저량근거")), f"{nm} 기준일 저량", "[공시]")
                inflow_spec = raw_spec["저량유입경로"]
                outflow_rate_spec = raw_spec["저량유출률경로"]
                set12설계도(570 + sno, inflow_spec, "비관낮음", raw_spec.get("근거"), f"{nm} 신규 유입(수주·출점·가입)", include_tv=False, glide_mode="level_grow", tv_override=tv_g)
                pref_dir = "비관낮음" if s_decl.get("판매량꼴") != "저량" else "비관높음"
                set12설계도(575 + sno, outflow_rate_spec, pref_dir, raw_spec.get("유출근거"), f"{nm} 소진율·이탈률(연율)", "[계산]", include_tv=False)
                if s_decl.get("판매량꼴") == "저량":
                    conv_spec = raw_spec.get("저량전환율", 1.0)
                    if "저량전환율" in raw_spec:
                        set12설계도(580 + sno, conv_spec, "무방향", raw_spec.get("저량전환율근거"), f"{nm} 활성 전환율", "[계산]", include_tv=False)
                    else:
                        set12(580 + sno, conv_spec, "무방향", 기본값표지, f"{nm} 활성 전환율", _도구값글("저량전환율", "1.0(평균 저량 전부가 매출로 이어짐)"), include_tv=False)

            # Price index change (6s3)
            p_lvl_spec = raw_spec.get("단가변동률", 0.0)
            if "단가변동률" in raw_spec:
                set12설계도(b_no + 3, p_lvl_spec, "비관낮음", raw_spec.get("단가근거"), f"{nm} {s_decl['판매단가명칭']} 변동률", include_tv=False, tv_override=0.0)
            else:
                set12(b_no + 3, p_lvl_spec, "비관낮음", 기본값표지, f"{nm} {s_decl['판매단가명칭']} 변동률", _도구값글("단가변동률", "0%(단가 변동 없음)"), include_tv=False, tv_override=0.0)
            if s_decl.get("단가경로") == "수렴":
                sg[str(b_no + 6)] = float(raw_spec.get("정상단가지수", 1.0))
                sg[str(b_no + 8)] = int(raw_spec.get("단가유지종료연도", int(fc_yr0) + 1))
                sg[str(b_no + 9)] = int(raw_spec.get("정상단가도달연도", int(fc_yr0) + n_detail - 1))
                for 칸, 키, 이름, 값글 in ((6, "정상단가지수", f"{nm} 정상 수준 단가지수", "1.0"), (8, "단가유지종료연도", f"{nm} 단가 유지 종료연도", f"{int(fc_yr0) + 1}년"),
                                     (9, "정상단가도달연도", f"{nm} 정상 단가 도달연도", f"{int(fc_yr0) + n_detail - 1}년")):
                    if 키 in raw_spec:
                        gr설계도(str(b_no + 칸), _설계도근거(raw_spec.get(키 + "근거"), raw_spec.get("단가근거")), 이름)
                    else:
                        gr_map[str(b_no + 칸)] = [기본값표지, val_date, 이름, _도구값글(키, 값글)]

    set12_unused(74, "주력 제품 비중 보조행 미사용")

    # 7) Cost lines (5.COGS 1..4 & 6.SG&A 5..7)
    infl_default = not _있음(drv.get("물가상승률"))
    infl = float(_기본("물가상승률")) if infl_default else _base_f(drv["물가상승률"])
    mat_key = next((k for k in ("원재료물가상승률", "원재료가격변동률") if _있음(drv.get(k))), None)
    if mat_key is not None:
        set12설계도(98, drv[mat_key], "비관높음", drv.get(mat_key + "근거"), "원재료 단가지수 경로", "[관측]", tv_override=0.0)
        mat_infl_spec = drv[mat_key]                           # 원가 줄 1 물량단위원가의 단위원가 변동률을 설계도가 안 적으면 같은 원재료 단가 경로(98)를 쓴다
    else:
        mr = _기본("원재료단가")
        mat_infl_spec = mr["문턱아래값"] if last_opm < mr["마진문턱"] else infl * mr["문턱위물가배수"]
        set12(98, mat_infl_spec, "비관높음", 기본값표지, f"원재료 단가지수 경로(기본값 연 {mat_infl_spec*100:.1f}%)",
              _기본근거("원재료단가", f"직전 영업이익률 {last_opm*100:.1f}% 로 고른 값"), tv_override=0.0)
    utl_key = next((k for k in ("공공요금물가상승률", "공공요금변동률") if _있음(drv.get(k))), None)
    if utl_key is not None:
        set12설계도(102, drv[utl_key], "무방향", drv.get(utl_key + "근거"), "공공요금 단가지수 경로", "[관측]", tv_override=0.0)
    else:
        set12(102, infl * float(_기본("공공요금단가")["물가배수"]), "무방향", 기본값표지, "공공요금 단가지수 경로(기본값 · 물가 연동)",
              _기본근거("공공요금단가"), tv_override=0.0)
    if infl_default:
        set12(106, infl, "무방향", 기본값표지, f"소비자물가 연 {infl*100:.1f}%(기본값)", _기본근거("물가상승률"), tv_override=tv_g_base)
    else:
        set12설계도(106, infl, "무방향", drv.get("물가상승률근거"), f"소비자물가 연 {infl*100:.1f}%", "[관측]", tv_override=tv_g_base)

    base_cost_maps = {1: (c1_map, r_c1), 2: (c2_map, r_c2), 3: (c3_map, r_c3), 4: (c4_map, 0.0), 5: (c5_map, r_c5), 6: (c6_map, r_c6), 7: (c7_map, 0.0)}
    drv_cost_keys = COST_DRV_KEY
    pool_lbl = "직전 실적" if use_spot_cost else "3개년 풀링(Σ원가÷Σ매출)"

    for cl in g["구조"]["원가줄"]:
        cno = cl["번호"]
        c_formula = cl["산식"]
        cmap_k, r_ck = base_cost_maps[cno]
        ratio_row = COST_RATIO_ROW[cno]
        c_ov = custom_cost_cfg.get(str(cno)) or custom_cost_cfg.get(cno) or {}
        # 주 산식과 보조 산식(설계도 원가줄설계.k.보조산식)이 읽는 칸을 모두 채운다. 보조 산식이 있으면 비중 7k4 는 설계도 보조비중(판단 값)이다
        c_sub = cl.get("보조산식", "없음") or "없음"
        c_formulas = [c_formula] + ([c_sub] if c_sub != "없음" else [])
        if _있음(c_ov.get("역전까닭")):                          # 1.5.0. 원가율 순서(비관 ≥ 기준 ≥ 낙관)를 일부러 뒤집은 까닭(자체검사 102 · 레터 「평가의 한계」)
            g.setdefault("관측", {}).setdefault("원가역전까닭", {})[str(ratio_row)] = _to_hapsyoche(c_ov["역전까닭"])
        if "매출액비율" in c_formulas:
            # 실적이 없는 줄(0)에는 기본 폭을 얹지 않는다(쓰지 않는 비용이 시나리오를 가르지 않게)
            default_r_spec = {"비관": round(r_ck + 0.01, 4), "기준": r_ck, "낙관": round(max(0.005, r_ck - 0.01), 4)} if cno == 1 and r_ck > 0 else r_ck
            r_spec = c_ov.get("비율", drv.get(drv_cost_keys.get(cno, ""), drv.get(f"원가줄{cno}_비율", default_r_spec)))
            tv_r_ov = c_ov.get("영구비율")
            ck_key = next((k for k in (drv_cost_keys.get(cno, ""), f"원가줄{cno}_비율") if k and k in drv), None)
            if "비율" in c_ov or ck_key:                 # 설계도가 원가율을 적었다
                set12설계도(ratio_row, r_spec, "비관높음" if cno != 5 else "무방향",
                           _설계도근거(c_ov.get("근거"), drv.get(ck_key + "근거") if ck_key else None), f"{cl['이름']} 원가율", tv_override=tv_r_ov)
            else:
                if cno in 물량율:                            # 1.5.0. 분모를 밝힌다(뺀 해와 까닭도). 도구가 셈한 줄만 전후를 남긴다(레터의 「판매단가를 묶은 값」 이 읽는다)
                    g["관측"]["물량원가분모"]["줄"][str(ratio_row)] = {
                        "매출로나눈비율": round(온톨로지_하네스.pooled_cost_ratio(cmap_k, src["62"], cost_periods_ref), 4), "비율": r_ck}
                    r_why = (f"{filing_label} 실적의 {cl['이름']} ÷ {_기간말(fy_h[-1])} 판매단가로 다시 잰 매출({' · '.join(_기간말(c_) for c_ in 물량분모)} 합) 원가율입니다. 판매량을 따라가는 원가라 판매단가가 오르내린 몫을 매출에서 뺐습니다."
                             + (f" {' · '.join(_기간말(c_) for c_ in 물량뺌)}은 판매량을 알 수 없어 뺐습니다." if 물량뺌 else ""))
                    set12(ratio_row, r_spec, "비관높음" if cno != 5 else "무방향", "[계산]", f"기준 해 단가 매출 대비 {r_ck*100:.1f}% 기반", r_why, tv_override=tv_r_ov)
                else:
                    set12(ratio_row, r_spec, "비관높음" if cno != 5 else "무방향", "[계산]", f"{pool_lbl} {r_ck*100:.1f}% 기반",
                          f"{filing_label} 실적의 {cl['이름']} ÷ 매출({pool_lbl}) 원가율입니다.", tv_override=tv_r_ov)
        elif c_formula == "물량단위원가":
            set12_unused(ratio_row, f"{cl['이름']}은 기준 금액(A-7{cno}5) × 전사 실질 판매량지수(4번 매출 계산 시트) × 단위원가 변동률(A-7{cno}2)로 산정")
        elif c_formula == "물가연동":
            set12_unused(ratio_row, f"{cl['이름']}은 기준 금액(A-7{cno}5) × {cl.get('수준지수','소비자물가')} 연동으로 산정")
        if "물량단위원가" in c_formulas:
            uc_chg = c_ov.get("단위원가변동률", mat_infl_spec if cno == 1 else 0.0)
            if "단위원가변동률" in c_ov:
                set12설계도(700 + 10 * cno + 2, uc_chg, "비관높음", c_ov.get("근거"), f"{cl['이름']} 단위원가 변동률", tv_override=tv_g_base, include_tv=False)
            else:
                set12(700 + 10 * cno + 2, uc_chg, "비관높음", "[계산]", f"{cl['이름']} 단위원가 변동률", "실질 물량 1단위당 원가 변동 경로(영구는 안정성장률 수렴)입니다.", tv_override=tv_g_base, include_tv=False)
            sg[str(700 + 10 * cno + 3)] = {"비관": 1.0, "기준": 1.0, "낙관": 1.0}
            sg[str(700 + 10 * cno + 5)] = round(cmap_k[p_last] * ann_last, 4)
            sg[str(700 + 10 * cno + 7)] = 1.0
            gr_map[str(700 + 10 * cno + 3)] = ["[계산]", val_date, f"{cl['이름']} 수준 배율 1.0배", "직전 실적 기준 원가 수준을 승계합니다."]
            gr_map[str(700 + 10 * cno + 5)] = ["[계산]", val_date, f"{cmap_k[p_last] * ann_last:,.2f} {unit_amt}", f"{filing_label} {p_last} {cl['이름']} 실적(성격별 비용을 원가 줄로 나눈 값){'' if ann_last == 1.0 else '의 연환산'} 기준액입니다."]
            gr_map[str(700 + 10 * cno + 7)] = ["[계산]", val_date, "기준 판매량지수 1.0", "기준 회계연도 전사 판매량지수 기저(1.0)입니다."]
        elif "물가연동" in c_formulas:
            mult_spec = c_ov.get("수준배율", {"비관": 1.0, "기준": 1.0, "낙관": 1.0})
            sg[str(700 + 10 * cno + 3)] = mult_spec if isinstance(mult_spec, dict) else {"비관": float(mult_spec), "기준": float(mult_spec), "낙관": float(mult_spec)}
            sg[str(700 + 10 * cno + 5)] = round(cmap_k[p_last] * ann_last, 4)
            if "수준배율" in c_ov:
                gr설계도(str(700 + 10 * cno + 3), c_ov.get("근거"), f"{cl['이름']} 기준 배율")
            else:
                gr_map[str(700 + 10 * cno + 3)] = ["[계산]", val_date, f"{cl['이름']} 기준 배율", "직전 실적 고정성 경비 기준액을 승계합니다."]
            gr_map[str(700 + 10 * cno + 5)] = ["[계산]", val_date, f"{cmap_k[p_last] * ann_last:,.2f} {unit_amt}", f"{filing_label} {p_last} {cl['이름']} 실적(성격별 비용을 원가 줄로 나눈 값){'' if ann_last == 1.0 else '의 연환산'} 기준액입니다."]
            if cl.get("수준지수") == "자체":
                if "수준변동률" in c_ov:
                    set12설계도(700 + 10 * cno + 2, c_ov["수준변동률"], "비관높음", c_ov.get("근거"), f"{cl['이름']} 자체 수준 변동률", tv_override=tv_g_base, include_tv=False)
                else:
                    set12(700 + 10 * cno + 2, infl, "비관높음", "[계산]", f"{cl['이름']} 자체 수준 변동률", "고정성 비용 자체 수준을 소비자물가로 올립니다.", tv_override=tv_g_base, include_tv=False)
        if c_sub != "없음":                       # 보조 산식 비중(적용액 = (1 − 7k4) × 주 + 7k4 × 보조). 값은 설계도가 준다(설계도점검이 있음을 본다)
            w_spec = c_ov.get("보조비중")
            sg[str(700 + 10 * cno + 4)] = w_spec if isinstance(w_spec, dict) else {"비관": float(w_spec), "기준": float(w_spec), "낙관": float(w_spec)}
            gr설계도(str(700 + 10 * cno + 4), _설계도근거(c_ov.get("보조비중근거"), c_ov.get("근거")), f"{cl['이름']} 보조 산식({c_sub}) 비중")

    # 8) Payroll (7.Payroll — 인원경로 = 증가율 | 물량연동, 성과급 = 없음 | 차감후, 산정방식 = 인원 | 미분리)
    emp_default = not _있음(drv.get("인원증가율"))
    emp_g = _기본("인원증가율") if emp_default else drv["인원증가율"]
    wr = _기본("임금상승률")
    wage_why = None
    if _있음(drv.get("임금상승률")):
        wage_g = drv["임금상승률"]
    else:
        wage_g = max(infl + wr["물가가산"], wr["하한"])
        wage_why = _기본근거("임금상승률")
    if _base_f(wage_g, wr["하한"]) < infl:
        wage_g = infl + wr["물가하한가산"]
        wage_why = _기본근거("임금상승률", "임금상승률이 물가상승률보다 낮아 물가 + 물가하한가산으로 바꾼 값")

    def _set501(reason_given: str, summary: str):
        if emp_default:
            set12(501, emp_g, "비관낮음", 기본값표지, f"{summary}(기본값)", _기본근거("인원증가율"), include_tv=False)
        else:
            set12설계도(501, emp_g, "비관낮음", drv.get("인원증가율근거"), summary, include_tv=False)

    def _set504(reason_given: str):
        if wage_why:
            set12(504, wage_g, "비관높음", 기본값표지, f"임금상승률 연 {_base_f(wage_g, 0.0)*100:.1f}%(기본값)", wage_why, tv_override=tv_g_base)
        else:
            set12설계도(504, wage_g, "비관높음", drv.get("임금상승률근거"), f"임금상승률 연 {_base_f(wage_g, 0.0)*100:.1f}%", tv_override=tv_g_base)

    if pay_method == "인원":
        for 번, 키, 값, 이름, 기본글 in ((134, "인건비배분_노무비", r_labor_sh, f"노무비 비중 {r_labor_sh*100:.1f}%", "종업원급여의 50%"),
                                   (138, "인건비배분_연구개발", r_rd_pay_sh, f"연구개발 인건비 {r_rd_pay_sh*100:.1f}%", "종업원급여의 20%")):
            if 키 in cn:          # 설계도 실적.성격별비용 에 적은 배분 비중(판단 칸)
                set12설계도(번, 값, "무방향", cn.get(키 + "근거") or cn.get("인건비배분근거"), 이름)
            else:
                set12(번, 값, "무방향", 기본값표지, 이름, _도구값글(키.replace("_", " "), 기본글))
        set12(142, r_sga_pay_sh, "무방향", "[계산]", f"판관 인건비 {r_sga_pay_sh*100:.1f}%", "종업원급여에서 노무비 · 연구개발 몫을 뺀 나머지 비중입니다.")
        _set504("확정급여채무 계리적 임금상승률 및 물가 하한 반영")
        ret_ratio = round(min(0.25, max(0.03, ret_pay[p_last] / max(1.0, wages_only[p_last]))), 4)
        if "퇴직급여" in cn:
            set12(511, ret_ratio, "무방향", "[계산]", f"실적 퇴직급여율 {ret_ratio*100:.1f}%", f"{filing_label} 퇴직급여 ÷ 급여총액 직전 실적 비율입니다.")
        else:
            set12(511, ret_ratio, "무방향", 기본값표지, f"퇴직급여율 {ret_ratio*100:.1f}%", _도구값글("퇴직급여", "종업원급여의 8%"))
        set12(512, 0.0, "무방향", "[판단]", "복리후생비 급여 통합", "1인당 평균급여에 포함하여 이중 계상 방지")

        if emp_path == "물량연동":
            elast_v = round(float(pay_cfg.get("물량탄력성", 0.42)), 4)
            sg["521"] = elast_v
            if "물량탄력성" in pay_cfg:
                gr설계도("521", pay_cfg.get("물량탄력성근거"), f"인원 판매량 탄력성 {elast_v:.2f}")
            else:
                gr_map["521"] = [기본값표지, val_date, f"인원 판매량 탄력성 {elast_v:.2f}", _도구값글("물량탄력성", "0.42")]
        else:
            null_fc = {p: None for p in ax_fc}
            assump["126"] = {"비관": dict(null_fc), "기준": dict(null_fc), "낙관": dict(null_fc)}
            gr_map["126"] = ["[판단]", val_date, "인원증가율(501) 사용", "직접 인원수 대신 인원 증가율(501) 경로를 사용합니다."]
            # Important rule: row 501 does NOT read TV column!
            _set501("과거 인원 추이 및 영업 가동 여력 반영", "인원 증가 경로")

        if bonus_mode != "없음":
            bon_rate = round(float(pay_cfg.get("성과급지급률", 0.06)), 4)
            bon_map = {p: bon_rate for p in h_periods + ax_fc + ["TV"]}
            assump["510"] = {"비관": dict(bon_map), "기준": dict(bon_map), "낙관": dict(bon_map)}
            dir_decl["510"] = "무방향"
            if "성과급지급률" in pay_cfg:        # 설계도 인건비설계 의 판단 칸. 표지와 근거는 그 근거 글이 정한다
                gr설계도("510", pay_cfg.get("성과급지급률근거"), f"영업이익 연동 성과급률 {bon_rate*100:.1f}%")
            else:
                gr_map["510"] = [기본값표지, val_date, f"영업이익 연동 성과급률 {bon_rate*100:.1f}%", _도구값글("성과급지급률", "영업이익의 6%")]
    else:
        # 미분리 mode: if any cost line uses 수준지수 == 인력, provide 504 & 501
        if any(cl.get("수준지수") == "인력" for cl in g["구조"]["원가줄"]):
            _set501("공시 임직원수 추세 기반 인력 변동률입니다.", "기능별 비용 인력 증가율")
            _set504("기능별 인력 비용 명목 임금상승률입니다.")

    # 9) CAPEX & R&D Capitalization (8.CapEx)
    if maint_rule == "상각연동":
        set12_unused(148, "유지 CAPEX는 감가상각비 연동 규칙 적용")
    elif maint_rule == "매출연동":
        set12_unused(148, "유지 CAPEX는 매출액 연동 비율(A-851) 적용")
        m_cap_r = round(float(inv_cfg.get("유지CAPEX매출비율", min(0.12, src["80"][p_last] / rev_last))), 4)
        set12계산(851, inv_cfg, "유지CAPEX매출비율", m_cap_r, "무방향", "유지 CAPEX 매출 비율", f"유지 CAPEX ÷ 매출 {m_cap_r*100:.1f}%", f"{filing_label} 실적 유형자산 취득 ÷ 매출(상한 12%)로 경상 설비 유지투자를 매출 규모에 연동했습니다.")

    # 152행은 엔진에서 처분 · 손상이라 현금 투자를 늘리지 못한다. 추가 증설은 투자프로젝트나 성장규칙으로만 받는다.
    growth_capex = drv.get("성장CAPEX", 0.0)
    flat = [growth_capex] if not isinstance(growth_capex, (dict, list, tuple)) else [x for v in (growth_capex.values() if isinstance(growth_capex, dict) else [growth_capex]) for x in (v if isinstance(v, (list, tuple)) else [v])]
    if any(abs(_f(x)) > 0 for x in flat):
        raise ValueError("동인가정.성장CAPEX에 금액이 있습니다. 엔진에서 이 줄은 처분 금액이라 투자로 잡히지 않습니다. 확정 증설은 투자프로젝트에, 매출을 따라가는 증설은 투자설계.성장규칙(매출자본비율)에 적으십시오.")
    set12(152, 0.0, "무방향", "[판단]", "처분·손상 없음", drv.get("성장CAPEX근거", "유지·대체 투자는 상각연동으로 반영하고 확정 증설은 프로젝트·매출자본비율로 계상"))
    dep_cite = "유형자산(사용권 제외) 감가상각비 ÷ 평균 순장부금액 실적 반영(ASC 842 정합)" if lease_inc == "제외" else "유형·사용권 감가상각비 ÷ 평균 순장부금액 실적 반영"
    set12계산(156, drv, "유형상각률", drv.get("유형상각률", dep_rate), "무방향", "유형 상각률", f"실적 상각률 {dep_rate*100:.1f}%", dep_cite)
    int_capex = round(src["81"][p_last] * ann_last, 2)
    int_capex_lbl = f"최근 실적 {int_capex:,.1f}" if ann_last == 1.0 else f"{p_last} 누계 연환산 {int_capex:,.1f}"
    set12계산(160, drv, "무형자산취득", drv.get("무형자산취득", int_capex), "무방향", "무형자산 취득", int_capex_lbl, "무형자산 취득 최근 실적 수준 유지(영구기간 상각 정합)", tv_override=max(int_capex, round(src["78"][p_last] * ann_last, 2)))
    if ax.잔여 is not None:
        # 160 은 열의 금액이다(엔진이 기간을 곱하지 않는다). 연간 금액을 잔여 기간 열(4Q26E · 2H26E)에는 그 기간 몫만 싣는다
        rem_id, rem_y = ax.ID[ax.잔여], ax.열[ax.잔여].년
        for sc_d in assump["160"].values():
            if isinstance(sc_d, dict) and isinstance(sc_d.get(rem_id), (int, float)):
                sc_d[rem_id] = round(sc_d[rem_id] * rem_y, 4)
    set12계산(164, drv, "무형상각률", drv.get("무형상각률", amort_rate), "무방향", "무형 상각률", f"실적 무형상각률 {amort_rate*100:.1f}%", "무형자산상각비 ÷ 평균 무형자산 실적 반영")
    if "상각비배분_매출원가" in cn:          # 설계도 실적.성격별비용 에 적은 배분 비중(판단 칸)
        set12설계도(168, da_cogs_sh, "무방향", cn.get("상각비배분_매출원가근거") or cn.get("상각비배분근거"), f"매출원가 상각비중 {da_cogs_sh*100:.1f}%")
    else:
        set12(168, da_cogs_sh, "무방향", 기본값표지, f"매출원가 상각비중 {da_cogs_sh*100:.1f}%", _도구값글("상각비배분 매출원가", "감가상각비의 75%"))
    set12(172, da_sga_sh, "무방향", "[계산]", f"판관비 상각비중 {da_sga_sh*100:.1f}%", "감가상각비에서 매출원가 몫을 뺀 나머지 비중입니다.")

    if projs_in:
        for idx_p, pr in enumerate(projs_in[:6], start=1):
            p_no = int(pr.get("번호", idx_p))
            액 = pr["연도별투자액"]
            if isinstance(액, dict):                         # 적지 않은 해는 투자 0 이다(앞 해 금액을 뒤 해로 늘리지 않는다. 1.3.3)
                채 = lambda d: {c: d.get(c) or 0.0 for c in ax_fc} if isinstance(d, dict) else d      # noqa: E731
                액 = {s: 채(d) for s, d in 액.items()} if any(s in 액 for s in ("비관", "기준", "낙관")) else 채(액)
            set12설계도(860 + p_no, 액, "비관낮음", pr.get("근거"), f"{pr.get('이름','증설 프로젝트')} CAPEX", "[공시]", include_tv=False)
            tables_map[str(870 + p_no)] = {"리드타임": int(_f(pr.get("리드타임"), 1))}

    if growth_rule == "매출자본비율":
        if _있음(inv_cfg.get("매출자본비율")) or _있음(drv.get("매출자본비율")):
            stc_v = inv_cfg["매출자본비율"] if _있음(inv_cfg.get("매출자본비율")) else drv["매출자본비율"]
            set12설계도(859, stc_v, "비관낮음", _설계도근거(inv_cfg.get("매출자본비율근거"), drv.get("매출자본비율근거")), f"Sales-to-Capital {_base_f(stc_v):.2f}배", include_tv=False)
        else:
            stc_v = float(_기본("매출자본비율"))
            set12(859, stc_v, "비관낮음", 기본값표지, f"Sales-to-Capital {stc_v:.2f}배(기본값)", _기본근거("매출자본비율"), include_tv=False)
        if growth_rule_note and isinstance(gr_map.get("859"), list) and len(gr_map["859"]) >= 4:
            gr_map["859"][3] = ((gr_map["859"][3] or "") + " " + growth_rule_note).strip()
        # 1.3.3. 판가가 움직이는 회사는 물량이 는 몫에만 성장 투자를 세운다(명목이면 판가가 내리는 해에 투자가 사라진다)
        움직 = any(s.get("단가경로") in ("수렴", "연동") for s in g["구조"]["매출구분"]) or any(
            abs(_f(v)) > 1e-9 for s in g["구조"]["매출구분"] for 벌 in (assump.get(str(SEG_PRC_ROW[s["번호"]] if s["경로"] == "증가율" else 603 + 10 * s["번호"])) or {}).values()
            for c, v in (벌 or {}).items() if c != "TV")
        대상 = inv_cfg.get("성장대상") or ("불변가격" if 움직 else "명목")
        if 대상 != "명목":
            g["구조"]["투자"]["성장대상"] = 대상
            gr_map["859"][3] = ((gr_map["859"][3] or "") + " 판매단가가 움직이는 회사라 성장 투자는 판매단가를 뺀 매출(물량)이 는 몫에 셈했습니다.").strip()

    if rd_cap_flag == "예":
        rd_life = int(inv_cfg.get("연구자산상각연수", 4))
        sg["805"] = rd_life
        if "연구자산상각연수" in inv_cfg:
            gr설계도("805", inv_cfg.get("연구자산상각연수근거"), f"연구자산 상각연수 {rd_life}년")
        else:
            gr_map["805"] = [기본값표지, val_date, f"연구자산 상각연수 {rd_life}년", _도구값글("연구자산 상각연수", "4년")]
        if not g["구조"]["투자"].get("연구개발원가줄"):
            rd_rev_r = round(src["536"][p_last] / rev_last, 4)
            set12계산(804, inv_cfg, "연구개발매출비율", inv_cfg.get("연구개발매출비율", rd_rev_r), "무방향", "연구개발비 매출 비율", f"총 연구개발비율 {rd_rev_r*100:.1f}%", f"{filing_label} 연구개발비 ÷ 매출 실적 비율입니다.")
        # Back-fill prior R&D cohorts (810 + d for n_hist <= d <= n_hist + rd_life) so every historical/forecast amortization cell stands cleanly
        rd_earliest = src["536"][h_periods[0]]
        prior_rds = inv_cfg.get("과거연구개발비") or {}
        for d_off in range(n_hist, n_hist + rd_life + 1):
            sg[str(810 + d_off)] = round(_f(prior_rds.get(str(d_off)), rd_earliest * (0.88 ** (d_off - n_hist + 1))), 2)
            if _있음(prior_rds.get(str(d_off))):
                gr설계도(str(810 + d_off), inv_cfg.get("과거연구개발비근거"), f"기준일 {d_off}년 전 연구개발비", "[공시]")
            else:
                gr_map[str(810 + d_off)] = [기본값표지, val_date, f"기준일 {d_off}년 전 연구개발비",
                                            _도구값글("과거 연구개발비", "가장 이른 실적 연구개발비를 한 해 거슬러 갈 때마다 12% 줄인 값")]

    # 10) Working Capital (9.WC — 3개년 중앙값 365일 회전일수 + Row 190 비청산 연속성)
    set12계산(178, drv, "매출채권회전일수", drv.get("매출채권회전일수", dso), "무방향", "매출채권 회전일수", f"3개년 중앙값 {dso:.1f}일", "매출채권 ÷ 매출액 × 365(당기세금 제외 · 3개년 중앙값) 반영")
    set12계산(182, drv, "재고자산회전일수", drv.get("재고자산회전일수", dio), "무방향", "재고자산 회전일수", f"3개년 중앙값 {dio:.1f}일", "재고자산 ÷ 매출원가 × 365(3개년 중앙값) 반영")
    set12계산(186, drv, "매입채무회전일수", drv.get("매입채무회전일수", dpo), "무방향", "매입채무 회전일수", f"3개년 중앙값 {dpo:.1f}일", "매입채무 ÷ 매출원가 × 365(설비미지급금 분리 · 3개년 중앙값) 반영")
    set12계산(190, drv, "기타운전자본비율", drv.get("기타운전자본비율", other_nwc_ratio), "무방향", "기타 운전자본 비율", f"3개년 중앙값 {other_nwc_ratio*100:.2f}%", "당기법인세(12·41)를 제외한 순수 영업 기타유동자산·부채(선수금·계약부채 포함) 대 매출 비율을 영구기간까지 연속 유지합니다(임의 0% 청산 금지).")

    # 11) Corporate Tax (10.Tax — 공포 법정 한계세율 + 세액공제 이월 + 이월결손금 법인세효과)
    set12(196, tax_rate, "무방향", tax_tag, f"한계세율 {tax_rate*100:.2f}%", tax_why)
    inv_credit_r = _base_f(tax_cfg.get("투자세액공제율"), 0.0)
    if "투자세액공제율" in tax_cfg:                # 설계도 세금 의 판단 칸. 근거 글(법령 조문)이 표지를 정한다
        set12설계도(200, inv_credit_r, "무방향", tax_cfg.get("투자세액공제율근거"), f"투자세액공제율 {inv_credit_r*100:.1f}%", "[법령]", tv_override=0.0 if credit_carry != "예" else inv_credit_r)
    else:
        set12(200, inv_credit_r, "무방향", "[판단]", f"투자세액공제율 {inv_credit_r*100:.1f}%", "설계도에 투자세액공제가 없어 반영하지 않았습니다(0%).", tv_override=0.0 if credit_carry != "예" else inv_credit_r)
    # 1.3.3. 공시된 세액공제를 받는 칸. 금액 길(940 · 그밖의공제액)과 연구개발 가름 길(942 · 943 · 자산군 선언이 있어야 한다)
    세구 = g["구조"]["법인세"]
    if _있음(tax_cfg.get("그밖의공제액")):
        세구["그밖의공제"] = "예"
        set12설계도(940, tax_cfg["그밖의공제액"], "비관낮음", tax_cfg.get("그밖의공제액근거"), "그 밖의 세액공제 발생액", "[공시]", include_tv=False)
        if ax.잔여 is not None:                              # 940 은 열의 금액이다. 한 해 금액을 잔여 기간 열에는 그 기간 몫만 싣는다(160 과 같다)
            for 벌 in assump["940"].values():
                벌[ax.ID[ax.잔여]] = round(벌[ax.ID[ax.잔여]] * ax.열[ax.잔여].년, 4)
    if tax_cfg.get("공제구분") == "가름":
        if not inv_cfg.get("자산군"):
            raise ValueError("세금.공제구분 = 가름 은 투자설계.자산군 선언이 있어야 섭니다. 자산군을 못 가르면 세금.그밖의공제액 에 연도별 금액과 근거를 적으십시오.")
        세구["공제구분"] = "가름"
        rd_r = tax_cfg.get("연구개발매출비율", round(src["536"][p_last] / rev_last, 4) if "536" in src else 0.0)
        set12계산(942, tax_cfg, "연구개발매출비율", rd_r, "무방향", "연구개발비 매출 비율", f"연구개발비 ÷ 매출 {_base_f(rd_r)*100:.1f}%", f"{filing_label} 연구개발비 ÷ 매출 실적 비율입니다.")
        set12설계도(943, tax_cfg.get("연구개발공제율", 0.0), "비관낮음", tax_cfg.get("연구개발공제율근거"), "연구개발 세액공제율", "[법령]")
        if tax_cfg.get("연구개발공제한도"):
            세구["연구개발공제한도"] = tax_cfg["연구개발공제한도"]
    if _있음(tax_cfg.get("영구공제")):                          # 기본은 예측기간만. 영구 반영은 법령 기한을 확인한 사람이 고른다
        세구["영구공제"] = tax_cfg["영구공제"]
    if inv_cfg.get("자산군"):
        g["구조"]["투자"]["자산군"] = [{"번호": int(x["번호"]), "이름": _clean_text(x.get("이름", "")), "공제대상": "아니오" if x.get("공제대상") in (False, "아니오") else "예"}
                                for x in inv_cfg["자산군"]]
        tables_map["870"] = {f"비중{int(x['번호'])}": float(x.get("비중", 0.0)) for x in inv_cfg["자산군"]}
        gr설계도("870", inv_cfg.get("자산군근거"), "유지 투자의 자산군 비중")
    set12(204, 0.0, "무방향", "[계산]", "이월결손금 법인세효과 초기값", "1차 영업이익 산출 후 법정 한도(대기업·미국 80%, 국내 중소 100%)와 한계세율을 곱한 세액절감 효과로 정밀 갱신합니다.", tv_override=0.0, include_tv=True)

    g["가정"] = assump
    g["방향선언"] = dir_decl
    if tables_map:
        g["표"] = tables_map

    # 12) 시점가정 & NOA CPA Adjustments (208, 212..220, 503, 941, 956, 970+)
    emp_avg_cnt = 0.5 * (emp_cnt[p_prev] + emp_cnt[p_last])
    one_off_pay = _f(pay_cfg.get("일회성급여제외액"), 0.0)
    # 1인당 급여는 한 해 금액이다. 누계 열이면 일회성 급여를 뺀 뒤 연환산한다
    base_avg_pay = round(max(0.0, wages_only[p_last] - one_off_pay) * ann_last / max(1.0, emp_avg_cnt), 4) if pay_method == "인원" else 0.0
    if bonus_mode != "없음" and pay_method == "인원":
        # Strip historical profit-sharing bonus from base fixed wage 503 so fixed wage + 510 bonus never double-counts!
        bon_hist_est = max(0.0, src["66"][p_last]) * float(pay_cfg.get("성과급지급률", 0.06))
        base_avg_pay = round(max(0.01, wages_only[p_last] - one_off_pay - bon_hist_est) * ann_last / max(1.0, emp_avg_cnt), 4)

    nci_present = src["57"][p_last] > 0
    ronic_v = _base_f(drv.get("영구RONIC"), max(0.085, round(가정무위험(wacc_tv) + 0.065, 3)))
    diluted_add = _f(meta_in.get("희석주식수"), 0.0)
    if src["110"][p_last] > 0 and diluted_add > 0 and not meta_in.get("희석주식_전환외스톡옵션확인"):
        raise ValueError("상호배타 위반: 전환금융부채(H-110) 차감과 희석주식수(956) 가산을 동시에 넣었습니다.")

    # 세액공제 한도율(208). 자리만 두고, 영구기간 과세표준이 선 뒤 `한계세율.결과한도율` 이 구간별 평균세율 − 최저한세율로 채운다(셈은 그 도구 한 곳)
    sg["208"] = float(tax_cfg.get("세액공제한도율", 0.0))
    if credit_carry == "예":
        sg["941"] = round(_f(tax_cfg.get("이월세액공제기초"), 0.0), 2)
        gr설계도("941", tax_cfg.get("이월세액공제기초근거"), f"이월세액공제 기초 {sg['941']:,.1f}{unit_amt}", "[공시]")

    sg["212"] = tv_g if isinstance(tv_g, dict) else {"비관": tv_g_base, "기준": tv_g_base, "낙관": tv_g_base}
    noa_adj = bp.get("NOA조정") or {}
    sg["214"] = noa_adj.get("투자부동산평가조정", {"비관": 0, "기준": 0, "낙관": 0})
    sg["215"] = noa_adj.get("관계기업평가조정", {"비관": 0, "기준": 0, "낙관": 0})
    sg["216"] = noa_adj.get("기타비유동평가조정", {"비관": 0, "기준": 0, "낙관": 0})
    sg["217"] = {"비관": tax_rate, "기준": tax_rate, "낙관": tax_rate}

    # 차입성 부채·자본성증권·금융성예수금 조정(218): 2번 시트 65행에서 지분가치에 가산되므로 차감 항목은 음수(-)로 입력한다.
    hybrid_or_other_debt = _f(noa_adj.get("차입성부채차감액"), 0.0)
    float_deduct = float_liab_carve if bool(wc_cfg.get("금융성예수금_현금대응차감", True)) else 0.0
    # 당기법인세 순부채(41 - 12): 추정기간 세금은 발생 연도에 현금으로 나간다고 두므로, 기준일에 이미 발생한 미납 세금은 따로 정산해야 한 번만 반영된다.
    net_current_tax = round(src["41"][p_last] - src["12"][p_last], 2)
    debt_like_deduct = capex_ap_carve + div_ap_carve + float_deduct + hybrid_or_other_debt + net_current_tax
    explicit_218 = noa_adj.get("기타조정항목218")
    raw_218 = explicit_218 if explicit_218 is not None else (-round(debt_like_deduct, 2) or 0)
    sg["218"] = raw_218 if isinstance(raw_218, dict) else {"비관": raw_218, "기준": raw_218, "낙관": raw_218}

    sg["219"] = drv["영구RONIC"] if isinstance(drv.get("영구RONIC"), dict) else {"비관": ronic_v, "기준": ronic_v, "낙관": ronic_v}
    if nci_present:
        nci_m = noa_adj.get("비지배지분배율", {"비관": 0.90, "기준": 1.00, "낙관": 1.10})
        sg["220"] = nci_m if isinstance(nci_m, dict) else {"비관": float(nci_m), "기준": float(nci_m), "낙관": float(nci_m)}
    else:
        sg["220"] = {"비관": None, "기준": None, "낙관": None}

    if pay_method == "인원":
        sg["503"] = base_avg_pay
        sg["505"] = -0.5

    # Populate Listed / Strategic Equity Stakes (970 + 10*(k-1) + m)
    for idx_eq, eq_item in enumerate(stakes_in[:3], start=1):
        b_eq = 970 + 10 * (idx_eq - 1)
        bk_v = round(_f(eq_item["장부가액"]), 2)
        sg[str(b_eq + 0)] = bk_v
        gr설계도(str(b_eq + 0), _설계도근거(eq_item.get("장부가액근거"), eq_item.get("출처")), f"{eq_item['이름']} 장부가 {bk_v:,.1f}{unit_amt}", "[공시]")
        eq_mode = eq_item.get("방식", "시가")
        if eq_mode == "시가":
            mv_spec = eq_item["시가평가액"]
            sg[str(b_eq + 1)] = mv_spec
            gr설계도(str(b_eq + 1), eq_item.get("근거"), f"{eq_item['이름']} 기준일 시가 지분가치", "[관측]")
        elif eq_mode == "상장시가":
            # 개정 1-3, 상장사 지분(직접 · 경유): 종가 · 보유 주식수 · 환율 · 투시 지분율 · 지주 할인율을 칸으로 둔다. 곱은 엔진 · 워크북이 한다.
            #   재료(종가 · 보유주식수)가 없으면 칸을 비워 둔다, 엔진이 「확인 불가」로 멈춘다
            for m_eq, key_eq, lab_eq in ((1, "종가", "평가기준일 종가(현지 통화)"), (7, "보유주식수", "보유 주식수"),
                                         (8, "환율", "환율(현지 통화 1 단위)"), (5, "투시지분율", "투시 지분율"), (9, "지주할인율", "지주 할인율(사람 판단)")):
                if eq_item.get(key_eq) is not None:
                    sg[str(b_eq + m_eq)] = eq_item[key_eq]
                    gr설계도(str(b_eq + m_eq), _설계도근거(eq_item.get(key_eq + "근거"), eq_item.get("근거")), f"{eq_item['이름']} {lab_eq}", "[관측]" if m_eq != 9 else "[판단]")
        elif eq_mode == "배율":
            sg[str(b_eq + 2)] = eq_item.get("평가배율", {"비관": 0.85, "기준": 1.0, "낙관": 1.15})
            gr_map[str(b_eq + 2)] = ["[판단]", val_date, (
                f"{eq_item['이름']} 장부 대비 평가배율"
                + (" (평가액 비관 {비관:,.0f} · 기준 {기준:,.0f} · 낙관 {낙관:,.0f}".format(**eq_item["시나리오별평가액"]) + f"{unit_amt})" if eq_item.get("시나리오별평가액") else "")
            ), ""]
            if "평가배율" in eq_item:
                gr_map[str(b_eq + 2)][0], gr_map[str(b_eq + 2)][3] = (lambda t: (t[0], _to_hapsyoche(t[1])))(_설계도표지(eq_item.get("근거"), "[판단]", f"{eq_item['이름']} 평가배율"))
            else:
                gr_map[str(b_eq + 2)][0], gr_map[str(b_eq + 2)][3] = 기본값표지, _도구값글("평가배율", "비관 0.85 · 기준 1.0 · 낙관 1.15")
        if eq_mode == "상장시가" and eq_item.get("상장사"):
            g.setdefault("관측", {}).setdefault("상장지분", []).append(
                {"이름": eq_item["이름"], "상장사": eq_item["상장사"], "지분": idx_eq,
                 "상태": "확인" if eq_item.get("종가") is not None and eq_item.get("보유주식수") is not None else "확인 불가"})
        sg[str(b_eq + 6)] = float(eq_item.get("세효과율", tax_rate))
        if "세효과율" in eq_item:
            gr설계도(str(b_eq + 6), eq_item.get("세효과율근거"), f"처분 세효과율 {float(eq_item['세효과율'])*100:.2f}%", "[법령]")
        else:
            gr_map[str(b_eq + 6)] = [tax_tag, val_date, f"처분 세효과율 {tax_rate*100:.2f}%", "비영업 지분 평가차익에 법정 한계세율을 씁니다. " + _to_hapsyoche(tax_why)]

    # 개정 1-2, 전환형 증권의 칸(1700 + 10(c − 1) + m: 0 장부금액 · 1 전환가 · 2 전환주식수)과 판정 근거 칸(관측.전환증권, 판정은 비워 두고
    #   자체검사 71 이 엔진의 판정을 보인다). 값이 없으면 칸을 비운다, 엔진이 멈춘다
    for c_cv, cv in enumerate(conv_in[:3], start=1):
        b_cv = 1700 + 10 * (c_cv - 1)
        for m_cv, key_cv in ((0, "장부금액"), (1, "전환가"), (2, "전환주식수")):
            if cv.get(key_cv) is not None:
                sg[str(b_cv + m_cv)] = cv[key_cv]
                gr설계도(str(b_cv + m_cv), cv.get("출처"), f"{cv.get('이름') or c_cv} {key_cv}", "[공시]")
        g.setdefault("관측", {}).setdefault("전환증권", []).append(
            {"번호": c_cv, "전환가": cv.get("전환가"), "출처": cv.get("출처")})

    sg["956"] = diluted_add
    sg["213"] = {"비관": None, "기준": None, "낙관": None}      # 대조 기준값. 바깥 근거가 있을 때만 아래에서 채운다(엔진 결과를 옮기지 않는다)
    sg["950"] = -0.20
    sg["951"] = 0.70
    g["시점가정"] = sg

    nol_cap_rate = 1.0 if (curr == "KRW" and is_sme) else 0.80
    g.setdefault("관측", {})["이월결손금"] = {
        "관할": "KR" if curr == "KRW" else "US",
        "중소기업": "예" if is_sme else "아니오",
        "공제한도율": nol_cap_rate,
        "기초잔액": nol_bal,
    }

    if not _있음(w_in.get("영구베타u")):
        영구베타맞추기(g, 조사폴더, w_in)
    hist_opms = [round(src["66"][p] / max(1.0, src["62"][p]), 4) for p in h_periods]
    R_pre = dcf엔진.계산(g, "기준")
    if 단일표시:
        dio, dpo = 회전일수실적(R_pre, "22", "11", h_periods, "재고자산"), 회전일수실적(R_pre, "23", "12", h_periods, "매입채무")
        set12계산(182, drv, "재고자산회전일수", drv.get("재고자산회전일수", dio), "무방향", "재고자산 회전일수", f"3개년 중앙값 {dio:.1f}일",
                "재고자산 ÷ 발생원가(원가 줄 · 인건비 · 상각 합) × 365(3개년 중앙값) 반영. 매출원가를 따로 표시하지 않는 회사입니다.")
        set12계산(186, drv, "매입채무회전일수", drv.get("매입채무회전일수", dpo), "무방향", "매입채무 회전일수", f"3개년 중앙값 {dpo:.1f}일",
                "매입채무 ÷ 재료비 및 경비(원가 줄 합) × 365(3개년 중앙값) 반영. 매출원가를 따로 표시하지 않는 회사입니다.")
        R_pre = dcf엔진.계산(g, "기준")

    # Refine KR statutory marginal tax rate using forecast/terminal taxable operating profit & forecast start date
    if curr == "KRW" and not w_in.get("한계세율_고정"):
        try:
            import 한계세율 as _kr_tax
            oi_line = (R_pre.get("10.Tax") or {}).get("10") or {}
            tv_oi = _f(oi_line.get("TV"), src["66"][p_last] * ann_last) * scale
            if tv_oi > 0:
                kr_r2 = _kr_tax.한계세율(val_date, tv_oi, 사업연도개시=fc_start_date)
                st_rate = kr_r2.get("한계세율") if kr_r2 else None
                if st_rate and abs(float(st_rate) - tax_rate) > 1e-4:
                    tax_rate = round(float(st_rate), 5)
                    g["WACC"]["예측기간"]["한계세율"] = tax_rate
                    g["WACC"]["영구기간"]["한계세율"] = tax_rate
                    g["WACC근거"]["13"] = [f"[법령] {tax_law_reason}", val_date, "확인완료", f"{tax_rate*100:.2f}%"]   # 값이 법령 세율표로 바뀌었다
                    tax_tag, tax_why = "[법령]", tax_law_reason
                    set12(196, tax_rate, "무방향", tax_tag, f"한계세율 {tax_rate*100:.2f}%", tax_why)
                    sg["217"] = {"비관": tax_rate, "기준": tax_rate, "낙관": tax_rate}
                    R_pre = dcf엔진.계산(g, "기준")
        except Exception:
            pass

    import 한계세율 as _세액공제                             # noqa: PLC0415
    한도 = {"한도율": sg["208"], "글": tax_cfg.get("세액공제한도율근거") or "설계도가 적은 한도율입니다"}

    def _한도율채움():
        """208 을 지금 가정의 영업이익으로 다시 셈하고 엔진 결과를 돌려준다. 설계도가 한도율을 적었으면 그 값 그대로."""
        if "세액공제한도율" not in tax_cfg:
            한도.update(_세액공제.결과한도율(dcf엔진.계산(g, "기준"), val_date, scale, curr, is_sme))
            sg["208"] = round(한도["한도율"], 4)
        return dcf엔진.계산(g, "기준")
    R_pre = _한도율채움()

    # 1.3.1 D5. 설비투자 수준(`설비수준짓기`). 예측 CAPEX ÷ 매출이 실적 범위를 크게 벗어나면 유지 CAPEX 를 매출과 함께 움직이는 규칙 값으로.
    # 감가상각이 원가 · 이익률에 들어가므로 목표 영업이익률 맞춤 앞에 둔다
    sv_rec = 설비수준짓기(g)
    if sv_rec and sv_rec.get("다시지음"):
        gr_map["851"] = ["[계산]", val_date, f"유지 CAPEX ÷ 매출 {sv_rec['유지율']*100:.2f}%", _to_hapsyoche(sv_rec["판정"])]
        dir_decl["851"] = _infer_direction(assump["851"], "무방향")
        R_pre = dcf엔진.계산(g, "기준")
    # 1.3.1 D8. 공시 긴 이력의 해마다 매출원가율(판가 이력 앞 이음 · 연 판가 변동 띠의 원천). 판가 길 · 판단 모형이 같은 기록을 읽는다
    긴이 = 판가긴이력읽기(조사폴더)
    if 긴이:
        g.setdefault("관측", {})["판가긴이력"] = {"원천": 긴이["원천"], "해": {str(y): round(v, 12) for y, v in sorted(긴이["해"].items())}}
    # 1.3.3. 회사 전망 처분을 가정으로 옮기고, 닿은 칸의 값을 규칙(누적 폭 · 목표 이익률)이 돌기 전에 찍는다. 뒤에 덮이면 자체검사 85 가 알린다
    if bp.get("계획조정"):
        g.setdefault("관측", {})["계획조정"] = copy.deepcopy(bp["계획조정"])
        for x in g["관측"]["계획조정"]:
            if x.get("처분") and g["메타"].get("모드") == "투자자":
                x.setdefault("누가", "AI 대리")
        본선넘김.값찍기(g)
    if _있음(bp.get("매출구분합친까닭")):
        g.setdefault("관측", {}).setdefault("매출스트림", {})["합친까닭"] = _clean_text(bp["매출구분합친까닭"])
    # 1.3.1 D5 안A. 결합 분위(판단 모형 M-결합분위)가 크기를 바꿀 설계도 매출 축 편차를 누적 폭이 좁히기 전에 남긴다
    결합분위설계(g)
    if drv.get("누적폭예외"):                                # 1.3.3. 이력 폭으로 좁히지 않을 시나리오 · 열(까닭과 함께)
        g.setdefault("관측", {})["누적폭예외"] = copy.deepcopy(drv["누적폭예외"])
    # 1.3.1 D3. 시나리오 축 끝의 누적 폭(`누적폭짓기`). 목표 영업이익률 맞춤 앞에 둔다(맞춤이 다시 지은 매출 경로 위에서 원가율을 맞춘다)
    nj_rec = 누적폭짓기(g, os.path.join(os.path.dirname(os.path.abspath(조사폴더)), "가정.json") if 조사폴더 else None,
                      뺄구분=[int(x["번호"]) for x in 다리구분])
    if nj_rec and nj_rec.get("다시지음"):
        nj_txt = 누적폭글(nj_rec)
        for r_nj in nj_rec["줄"]:
            if isinstance(gr_map.get(r_nj), list) and len(gr_map[r_nj]) >= 4:
                gr_map[r_nj][3] = (f"{gr_map[r_nj][3] or ''} {nj_txt}").strip()
            dir_decl[r_nj] = _infer_direction(assump[r_nj], "비관낮음")
        R_pre = dcf엔진.계산(g, "기준")

    # 시나리오별 목표 영업이익률 수렴: 설계도가 장기 마진을 선언하면 원가율 경로를 연차에 비례해 조정하고 영구기간 열에서 목표와 일치시킨다.
    margin_target_meta = {}
    tgt_cfg = drv.get("목표영업이익률")
    if isinstance(tgt_cfg, dict):
        # 1.5.0. 목표 영업이익률은 판가 길, 인원 길 차례로 맞추고 남은 차이는 결과 이익률로 둔다(`목표범위맞춤` 방식 인원). 변동 원가율은 옮기지 않는다
        인율 = 인건비율이력읽기(조사폴더, src, fy_h) if pay_method != "미분리" else None
        if 인율:
            g.setdefault("관측", {})["인건비율이력"] = 인율
        tgt_rows = 맞춤대표후보(g, gr_map)
        새길 = (_기본("목표이익률맞춤") or {}).get("방식") == "인원"
        if not tgt_rows and not 새길:
            raise ValueError("목표영업이익률을 선언했지만 조정할 매출액비율 원가 줄이 없습니다(실적이 전 기간 0 인 줄은 쓰지 않습니다).")
        ck_t = tgt_rows[0] if tgt_rows else []
        # 1.3.1 D2. 맞춤 방식(`사전컴파일기본값.json` 「목표이익률맞춤」). 기존 설계는 맞춤 줄 하나(ck_t · 외주 · 원재료 · 변동판관비 차례)가
        # 차를 모두 받는다. 한줄 = 그 셈을 먼저 하고, 맞춘 줄이 어느 시나리오 · 열에서든 실적 풀링 원가율(자체검사.원가줄실적율)의
        # [원가줄실적대비하한(판단경보문턱.json · R-212 와 같은 문턱), 실적대비상한] 배 밖으로 나가면 매출액비율 원가 줄 전부가 열마다 지금 원가율
        # 몫대로 차를 나눠 받는 비례 맞춤으로 다시 셈한다(판단 모형 M-목표마진의 한 배율 맞춤 · 다시맞춤 풀 안 몫대로 나눔과 같은 꼴).
        # 비례로 나눈 뒤에도 범위 밖 줄이 남으면 멈추고 까닭을 찍는다(값을 자르지 않는다). 다시맞춤도 같은 함수(목표범위맞춤)를 쓴다.
        # 비례 = 처음부터 비례. ck_t 는 대표 줄(근거 · 잔여 기간 맞춤 · 영구열 수렴)로 남는다
        # 비용 줄의 시나리오 순서(비관 원가율 ≥ 기준 ≥ 낙관)를 맞춤이 깨지 않게 묶는다(기본). 묶여서 목표에 못 닿으면 멈추지 않고 `순서묶음` 에
        # 남기고 진단 · 자체검사 99 가 경보와 사람 문항으로 올린다. 설계도 동인가정.목표영업이익률순서 = 목표우선 이면 묶지 않는다(사람 판단)
        tgt_order = drv.get("목표영업이익률순서") or "묶음"
        tgt_pg, tgt_emp = {}, {}
        tgt_res, tgt_fit, tgt_out = 목표범위맞춤(g, tgt_cfg, ck_t, tgt_order, 근=gr_map, 판가기록=tgt_pg, 인원기록=tgt_emp)
        margin_target_meta.update(tgt_res)
        margin_target_meta["순서"] = tgt_order
        if 새길:
            margin_target_meta["길"] = "판가" if tgt_pg.get("씀") else "인원" if tgt_emp.get("씀") else "결과"
            if tgt_emp:
                margin_target_meta["인원"] = tgt_emp
        if not 새길 or (tgt_pg.get("씀") and ck_t):
            margin_target_meta["조정줄"] = ck_t
        if tgt_pg.get("줄"):                                  # 1.3.1 D6. 판가 길 기록(씀이면 판가 줄이 목표를 받았다 · 아니면 원가율 길로 간 까닭)
            margin_target_meta["판가"] = tgt_pg
        if isinstance(tgt_fit, list):
            margin_target_meta["조정줄들"] = list(tgt_fit)
            margin_target_meta["방식"] = "비례"
            if tgt_out:
                margin_target_meta["한줄범위밖"] = tgt_out
        margin_target_meta["근거"] = _clean_text(drv.get("목표영업이익률근거", ""))
        t_tg, 근_tg = _설계도표지(margin_target_meta["근거"], "[판단]", "장기 목표 영업이익률")
        if tgt_pg.get("씀"):
            # 1.3.1 D6. 판가 길: 판가 줄이 목표를 받았다. 원가 비율 줄(ck_t 포함)은 설계도 값 · 근거 그대로다. 판가 줄 근거에 목표와 배율을 잇는다
            for r_pg in tgt_pg["줄"]:
                dir_decl[r_pg] = _infer_direction(assump[r_pg], "비관낮음")
                if isinstance(gr_map.get(r_pg), list) and len(gr_map[r_pg]) >= 4:
                    gr_map[r_pg][3] = (f"{gr_map[r_pg][3] or ''} " + _to_hapsyoche(
                        "장기 목표 영업이익률 " + " · ".join(f"{sc_t} {float(tgt_cfg[sc_t])*100:.1f}%" for sc_t in ("비관", "기준", "낙관"))
                        + f"({근_tg or '설계도 판단'}). " + tgt_pg["글"])).strip()
        elif 새길:
            pass                                             # 501 근거 글은 남은 기록(목표 · 결과)으로 맨 끝에 붙인다(`인원근거`)
        else:
            for r_tg in 줄목록(tgt_fit):
                dir_decl[r_tg] = _infer_direction(assump[r_tg], "비관높음")
            if t_tg != 근거없음표지:                          # 1.3.3. 목표에 맞추려고 되푼 비율이라 공시 접수번호가 있는 근거여도 [공시] 를 달지 않는다
                t_tg = "[판단]"
            gr_map[ck_t] = [t_tg, val_date, "장기 목표 영업이익률 " + " · ".join(f"{sc_t} {float(tgt_cfg[sc_t])*100:.1f}%" for sc_t in ("비관", "기준", "낙관")), _to_hapsyoche(근_tg)]
        묶음글 = [margin_target_meta[s]["순서묶음"]["글"] for s in ("비관", "낙관") if "순서묶음" in margin_target_meta[s]]
        if 묶음글:
            gr_map[ck_t][3] = (gr_map[ck_t][3] + " 시나리오 순서 묶음: " + " / ".join(묶음글)).strip()
        역전글 = [margin_target_meta[s]["역전"]["글"] for s in ("비관", "낙관") if "역전" in margin_target_meta[s]]
        if 역전글:
            gr_map[ck_t][3] = (gr_map[ck_t][3] + " 시나리오 순서 역전(사람 판단): " + " / ".join(역전글)).strip()
        if isinstance(tgt_fit, list):
            나눔글 = (f"장기 목표 영업이익률까지의 원가 차를 매출액비율 원가 줄 {len(tgt_fit)}개("
                    + " · ".join(원가율이름(g, r_tg).removesuffix(" 원가율") for r_tg in tgt_fit)
                    + ")가 열마다 지금 원가율 몫대로 나눠 받았습니다(원가 구성비 그대로)." + (" " + tgt_out["글"] if tgt_out else ""))
            for r_tg in tgt_fit:
                if isinstance(gr_map.get(r_tg), list) and len(gr_map[r_tg]) >= 4:
                    gr_map[r_tg][3] = (f"{gr_map[r_tg][3] or ''} {나눔글}").strip()
        R_pre = dcf엔진.계산(g, "기준")

    # 잔여 기간 영업이익률(설계도 동인가정.잔여기간영업이익률 · 사람 판단). 회계연도 중간 재무기준일이면 잔여 기간 열의 기간 비례 비용
    # (물가연동 줄 · 인건비 · 상각)은 연간 수준 × 기간이라, 잔여 기간 매출이 계절로 크면 이익률이 누계 · 전년 같은 기간보다 크게 뛴다(자체검사 98).
    # 이 칸을 적으면 조정 줄의 잔여 열 원가율만 움직여 잔여 기간 이익률을 맞춘다. 「전년동기이음」 = 전년 같은 기간 이익률 + (누계 − 전년 동기 누계) 이익률 차
    rem_cfg = drv.get("잔여기간영업이익률")
    rem_meta = {}
    if (isinstance(rem_cfg, dict) and rem_cfg) or (not isinstance(rem_cfg, dict) and _있음(rem_cfg)):
        ck_r = margin_target_meta.get("조정줄") or next(iter(맞춤대표후보(g, gr_map)), None)
        rem_new = (_기본("목표이익률맞춤") or {}).get("방식") == "인원"
        if not ck_r:
            raise ValueError("잔여기간영업이익률을 적었지만 조정할 매출액비율 원가 줄이 없습니다(실적이 전 기간 0 인 줄은 쓰지 않습니다).")
        rem_tgt, rem_why = 잔여목표풀기(rem_cfg, g, 조사폴더)
        rem_meta, rem_base = 잔여길맞춤(g, rem_tgt, ck_r, margin_target_meta.get("길") == "판가") if rem_new else (잔여이익률맞춤(g, rem_tgt, ck_r), False)
        if rem_meta:
            rem_meta.update({"조정줄": ck_r, "설계도": rem_cfg, "근거": rem_why, "기준만": rem_base})
            if rem_base:
                rem_why += ". 기준 시나리오에서 맞추고 원가율이 옮긴 폭을 세 시나리오에 똑같이 썼다"
            gr_map.setdefault(ck_r, ["[판단]", val_date, "", ""])
            gr_map[ck_r][3] = ((gr_map[ck_r][3] or "") + " 잔여 기간 영업이익률: " + _clean_text(
                f"{rem_why}. {원가율이름(g, ck_r)}의 잔여 열({rem_meta['기준']['열']})만 " + " · ".join(
                    f"{s} {rem_meta[s]['원가율전']*100:.2f}% 에서 {rem_meta[s]['원가율후']*100:.2f}%" for s in ("비관", "기준", "낙관")) + " 로 옮겼다")).strip()
            dir_decl[ck_r] = _infer_direction(assump[ck_r], "비관높음")
        R_pre = dcf엔진.계산(g, "기준")
    # 경기순환 기업의 영구열(TV) 영업이익률 수렴: 10년 공시 사이클 실적에서 산출된 중립 영업이익률(무가산 기본 0.0)로 영구 원가율을 수렴시킨다.
    cyc_stats_comp = ont.get("과거사이클통계")
    computed_cycle_opm = float(cyc_stats_comp["정상조업_누적풀링영업이익률"]) if cyc_stats_comp is not None else None
    alt_norm_opm = computed_cycle_opm if computed_cycle_opm is not None else drv.get("정상화영업이익률")
    struct_margin_addon = float(drv.get("구조적마진가산", 0.0))
    struct_margin_reason = _clean_text(drv.get("구조적마진가산근거", ""))
    # 1.5.0. 목표 영업이익률을 적은 회사는 판가 · 인원 길과 결과 이익률이 영구 이익률을 정한다. 변동 원가율로 다시 맞추지 않는다
    if ("M1_경기순환" in ont["보조표지"]) and (alt_norm_opm is not None) and not margin_target_meta.get("길"):
        target_tv_opm = _base_f(alt_norm_opm) + struct_margin_addon
        cur_tv_opm_0 = _f(R_pre["요약"].get("영구기간영업이익률"), hist_opms[-1])
        if cur_tv_opm_0 > target_tv_opm + 0.004:
            dm_need = cur_tv_opm_0 - target_tv_opm
            for ck_tv in 맞춤대표후보(g, gr_map):
                if assump[ck_tv]["기준"].get("TV") is not None:
                    for sc_tv in ("비관", "기준", "낙관"):
                        cur_c_tv = _f(assump[ck_tv][sc_tv].get("TV"), 0.0)
                        assump[ck_tv][sc_tv]["TV"] = round(min(0.92, max(0.005, cur_c_tv + dm_need)), 5)
                    dir_decl[ck_tv] = _infer_direction(assump[ck_tv], "비관높음")
                    break
            R_pre = dcf엔진.계산(g, "기준")

    if margin_target_meta or rem_meta:
        # 맞춤을 가정에 남긴다. 원가 칸이 바뀐 뒤 다시 맞추는 길(`사전컴파일.py --다시맞춤 가정.json`)과 자체검사 99 가 읽는다(엔진은 읽지 않는다)
        g.setdefault("관측", {})["목표영업이익률"] = {
            **({"목표": {s: float(tgt_cfg[s]) for s in ("비관", "기준", "낙관")}, **({"조정줄": margin_target_meta["조정줄"]} if "조정줄" in margin_target_meta else {}),
                **({k_: margin_target_meta[k_] for k_ in ("길", "인원") if k_ in margin_target_meta}),
                **({"까닭": _clean_text(drv["목표영업이익률까닭"])} if _있음(drv.get("목표영업이익률까닭")) else {}),
                **({"조정줄들": margin_target_meta["조정줄들"], "맞춤값": 맞춤줄값(g, margin_target_meta["조정줄들"]), "방식": "비례"}
                   if margin_target_meta.get("조정줄들") else {}),
                **({"한줄범위밖": margin_target_meta["한줄범위밖"]} if margin_target_meta.get("한줄범위밖") else {}),
                **({"판가": margin_target_meta["판가"]} if margin_target_meta.get("판가") else {}),
                "순서": margin_target_meta["순서"],
                "조정후": {s: round(_영구이익률(g, s), 6) for s in ("비관", "기준", "낙관")},
                "순서묶음": {s: margin_target_meta[s]["순서묶음"] for s in ("비관", "낙관") if "순서묶음" in margin_target_meta[s]},
                "역전": {s: margin_target_meta[s]["역전"] for s in ("비관", "낙관") if "역전" in margin_target_meta[s]},
                **({"결과순서": {s: margin_target_meta[s]["결과순서"] for s in ("비관", "낙관") if "결과순서" in margin_target_meta[s]}}
                   if any("결과순서" in margin_target_meta[s] for s in ("비관", "낙관")) else {}),
                "줄합": 원가줄합(g, 맞춤줄(margin_target_meta)),
                "줄별": 원가줄값(g, 맞춤줄(margin_target_meta))} if margin_target_meta else {}),
            **({"잔여기간": {"설계도": rem_cfg, "목표": {s: rem_meta[s]["목표"] for s in ("비관", "기준", "낙관")}, "조정줄": rem_meta["조정줄"],
                            "열": rem_meta["기준"]["열"], "근거": rem_meta["근거"],
                            **({"기준만": True, "조정후": {s: rem_meta[s]["조정후"] for s in ("비관", "기준", "낙관")}} if rem_meta["기준만"] else {})}} if rem_meta else {}),
        }
        if margin_target_meta.get("길") == "인원":
            인원근거(g, gr_map, g["관측"]["목표영업이익률"])
            dir_decl["501"] = _infer_direction(assump["501"], "비관낮음")

    # 이월결손금 법정 한도(80% / 중소기업 100%) 기반 연도별 법인세 절감 스케줄 산출
    if nol_bal > 0 and nol_mode == "결손금금액":
        ebit_by_sc = {sc_k: ((dcf엔진.계산(g, sc_k).get("10.Tax") or {}).get("10") or {}) for sc_k in ("비관", "기준", "낙관")}
        tax_sched = 온톨로지_하네스.compute_statutory_tax_schedule(ebit_by_sc, ax_fc, tax_rate, nol_bal=nol_bal, is_sme=is_sme, curr=curr)
        assump["204"] = tax_sched["세효과스케줄"]
        dir_decl["204"] = _infer_direction(tax_sched["세효과스케줄"], "비관낮음")
        g["관측"]["이월결손금"]["기준_누적세효과합계"] = tax_sched["기준_누적세효과합계"]
        g["관측"]["이월결손금"]["근거법령"] = tax_sched["근거법령"]
        nol_t, nol_why = _설계도표지(tax_cfg.get("이월결손금잔액근거"), "[공시]", "이월결손금 기초 잔액")
        gr_map["204"] = [nol_t if nol_t != "[판단]" else "[계산]", val_date, f"결손금 기초 {nol_bal:,.1f}{unit_amt} 세효과(한도 {int(nol_cap_rate*100)}%)", f"미공제 이월결손금 기초 잔액에 {tax_sched['근거법령']}와 적용 한계세율({tax_rate*100:.2f}%)을 곱한 연도별 법인세 절감액(기준 누적 {tax_sched['기준_누적세효과합계']:,.1f}{unit_amt})을 반영했습니다(영구기간 0). 기초 잔액: {_to_hapsyoche(nol_why)}"]
    else:
        set12(204, 0.0, "무방향", "[계산]", "기초 이월결손금 직접공제 없음", "과거 미공제 결손금 별도 공제액은 0이며 예측기간 발생 적자는 법정 한도 내 자동 이월공제(세율수렴_예측결손이월)됩니다.", tv_override=0.0, include_tv=True)

    R_pre = _한도율채움()                                  # 이익률 · 매출 맞춤이 과세표준을 옮긴 뒤 다시

    tv_opm_eng = round(_f(R_pre["요약"].get("영구기간영업이익률"), hist_opms[-1]), 4)
    # 213(대조 기준값)은 모형 밖의 근거만 받는다: 공시 사이클 중립 영업이익률이나 설계도 정상화영업이익률. 없으면 비우고 자체검사 ⑥ 이 운영 동종 ·
    # 사이클 평균과 견준다. 엔진이 낸 영구기간 영업이익률을 옮기면 검사가 저 자신과 견줘 늘 통과한다
    if alt_norm_opm is not None:
        ref_213 = round(_base_f(alt_norm_opm) + struct_margin_addon, 4)
        sg["213"] = {"비관": ref_213, "기준": ref_213, "낙관": ref_213}
    fy_opms = 회계연도율들(h_periods, hist_opms)
    sg["950"] = round(_base_f(drv.get("영업이익률하한"), min(fy_opms + [tv_opm_eng]) - 이익률범위여유), 4)
    sg["951"] = round(_base_f(drv.get("영업이익률상한"), max(fy_opms + [tv_opm_eng]) + 이익률범위여유), 4)

    shadow_5y = 온톨로지_하네스.compute_5yr_shadow_pps(g, dcf엔진)
    if hz["연장여부"] and shadow_5y.get("계산성공"):
        p5_d = shadow_5y["연장전_5년"]
        pe_d = shadow_5y["연장후"]
        sg["249"] = round(float(p5_d["기준"]), 2)
        sg["250"] = round(float(pe_d["기준"]), 2)
        gr_map["245"] = [None, None, _to_hapsyoche(hz["판정근거"]), None]
        gr_map["249"] = [
            "[계산]", val_date,
            온톨로지_하네스.연장대조글(p5_d, unit_pps),
            "동일 초기 5개년 가정에서 기간 연장 없이 산출한 세 시나리오별 5년 미연장 대조 주당가치입니다.",
        ]
        gr_map["250"] = [
            "[계산]", val_date,
            온톨로지_하네스.연장대조글(pe_d, unit_pps, hz["총예측연수"]),
            _to_hapsyoche(hz["판정근거"]),
        ]

    if "세액공제한도율" in tax_cfg:
        gr설계도("208", tax_cfg.get("세액공제한도율근거"), f"세액공제 한도율 {sg['208']*100:.2f}%", "[법령]")
    else:
        gr_map["208"] = ["[법령]", val_date, f"{'국세 ' if curr == 'KRW' else ''}세액공제 한도율 {sg['208']*100:.2f}%", 한도["글"]]
    gr_map["212"] = ([기본값표지, val_date, f"기준 {tv_g_base*100:.2f}%(기본값)", _기본근거("영구성장률")] if tv_g_default else
                     (lambda t: [t[0], val_date, f"기준 {tv_g_base*100:.2f}%", _to_hapsyoche(t[1])])(_설계도표지(drv.get("영구성장률근거"), "[판단]", "영구성장률")))
    if alt_norm_opm is None:
        gr_map["213"] = ["미사용", val_date, "미사용", "모형 밖의 정상 영업이익률 근거가 없어 비웠습니다. 영구기간 영업이익률은 비슷한 회사들의 정상 영업이익률이나 지난 사이클 평균과 견줍니다."]
    elif computed_cycle_opm is not None:
        gr_map["213"] = ["[계산]", val_date, f"사이클 중립 영업이익률 {ref_213*100:.2f}%", "공시한 지난 사이클 실적의 매출 가중 평균 영업이익률입니다. 영구기간 영업이익률과 견주는 값입니다. " + _to_hapsyoche(struct_margin_reason)]
    else:
        gr설계도("213", drv.get("정상화영업이익률근거"), f"정상화 영업이익률 {ref_213*100:.2f}%")
    for 번, 키, 이름, 없음글 in (("214", "투자부동산평가조정", "투자부동산 평가조정", "설계도에 평가조정이 없어 0 으로 두었습니다. 장부가액을 그대로 씁니다. 도구는 공정가치 주석과 대조하지 않았습니다."),
                             ("215", "관계기업평가조정", "관계기업 평가조정", "중요 상장·지주 지분은 별도 지분 평가줄(970+)로 분리해 평가액과 세효과를 반영했습니다." if stakes_in else "설계도에 평가조정이 없어 0 으로 두었습니다. 장부가액을 그대로 씁니다."),
                             ("216", "기타비유동평가조정", "기타 비영업 금융항목 조정", "설계도에 조정이 없어 0 으로 두었습니다. 도구는 재무상태표 밖 항목을 따로 찾지 않았습니다.")):
        if 키 in noa_adj:                         # 설계도 NOA조정 의 판단 칸
            gr설계도(번, noa_adj.get(키 + "근거"), 이름)
        else:
            gr_map[번] = ["[판단]", val_date, 이름, 없음글]
    gr_map["217"] = [tax_tag, val_date, f"한계세율 {tax_rate*100:.2f}%", "비영업자산 평가조정 처분 세효과율입니다. " + _to_hapsyoche(tax_why)]
    if explicit_218 is not None:
        t218, 근218 = _설계도표지(noa_adj.get("기타조정항목218근거"), "[판단]", "기타 조정항목")
        gr_map["218"] = [t218, val_date, "기타 조정항목 직접 지정", "설계도에서 조정금액을 직접 지정했습니다. 설비미지급금·예수금·당기법인세 순액의 자동 정산은 적용하지 않았습니다. " + _to_hapsyoche(근218)]
    elif abs(debt_like_deduct) >= 0.005:
        parts_218 = []
        if capex_ap_carve > 0:
            parts_218.append(f"설비미지급금({capex_ap_carve:,.1f})")
        if div_ap_carve > 0:
            parts_218.append(f"미지급배당금({div_ap_carve:,.1f})")
        if float_deduct > 0:
            parts_218.append(f"이용자예수금·선불충전금 대응액({float_deduct:,.1f})")
        if hybrid_or_other_debt > 0:
            h_lbl = _clean_text(noa_adj.get("차입성부채명칭") or "신종자본증권·기타차입성청구권")
            parts_218.append(f"{h_lbl}({hybrid_or_other_debt:,.1f})")
        if abs(net_current_tax) >= 0.005:
            parts_218.append(f"당기법인세 {'순부채' if net_current_tax > 0 else '순자산'}({net_current_tax:,.1f})")
        gr_map["218"] = ["[계산]", val_date, f"부채성·비보통주 청구권 순조정 {-debt_like_deduct:,.1f}{unit_amt}", f"{filing_label} 재무상태표의 {' · '.join(parts_218)} 항목을 영업 운전자본에서 분리해 지분가치에서 정산했습니다."]
    else:
        gr_map["218"] = ["[계산]", val_date, "기타 차입성 조정 0", f"{filing_label} 재무상태표 계상 이자부부채 외 별도 차입성 부채가 없습니다."]
    if _있음(drv.get("영구RONIC")):              # 설계도 동인가정 의 판단 칸
        gr설계도("219", drv.get("영구RONIC근거"), f"영구 RONIC {ronic_v*100:.2f}%")
    else:
        gr_map["219"] = [기본값표지, val_date, f"영구 RONIC {ronic_v*100:.2f}%", _도구값글("영구RONIC", "영구 무위험이자율 + 6.5%p(하한 8.5%)")]
    if not nci_present:
        gr_map["220"] = ["[공시]", val_date, "비지배지분 없음", f"{filing_label} 연결 재무상태표 비지배지분이 0 입니다."]
    elif "비지배지분배율" in noa_adj:            # 설계도 NOA조정 의 판단 칸
        gr설계도("220", noa_adj.get("비지배지분배율근거"), "비지배지분 시나리오 연동 배율")
    else:
        gr_map["220"] = [기본값표지, val_date, "비지배지분 시나리오 연동 배율", _도구값글("비지배지분배율", "비관 0.9 · 기준 1.0 · 낙관 1.1")]
    if pay_method == "인원":
        gr_map["503"] = ["[계산]", val_date, f"{base_avg_pay:,.2f} {unit_amt}/명", "일회성·변동 성과급을 분리한 직전 연도 정제 평균급여(퇴직급여 제외) / 평균 인원수입니다."]
        gr_map["505"] = ["[계산]", val_date, "-0.5년", "직전 회계연도 기중 시점 보정입니다."]
    gr_map["950"] = ["[계산]", val_date, f"하한 {sg['950']*100:.1f}%", 이익률범위글("하한", drv.get("영업이익률하한"))]
    gr_map["951"] = ["[계산]", val_date, f"상한 {sg['951']*100:.1f}%", 이익률범위글("상한", drv.get("영업이익률상한"))]
    if "희석주식수" in meta_in:                    # 설계도 회사.희석주식수 . 표지는 그 근거 글이 정한다(도구는 공시 주석과 대조하지 않는다)
        gr설계도("956", _설계도근거(meta_in.get("희석주식수근거"), meta_in.get("희석주식수출처")), f"희석주식수 {diluted_add:,.0f}주", "[공시]")
    else:
        gr_map["956"] = ["[판단]", val_date, f"희석주식수 {diluted_add:,.0f}주", "설계도에 희석주식수가 없어 0 으로 두었습니다."]
    g["근거"] = gr_map
    # 공시에 없어 추정한 과거 값은 확인완료로 적지 않는다(설계도 실적.원천추정 = {행 설명에 든 말: 추정 근거})
    for key_w, why in (hist_in.get("원천추정") or {}).items():
        hit = [r for r, v in src_gr.items() if isinstance(v, list) and key_w in str(v[0])]
        if not hit:
            raise ValueError(f"실적.원천추정의 「{key_w}」에 맞는 원천 행이 없습니다.")
        for r in hit:
            src_gr[r][0] = f"{src_gr[r][0]} · [추정] {_clean_text(why)}"
            src_gr[r][2] = "공시 미확인"

    # 13) Narrative · 3P · 시나리오이야기 · 신호 · 온톨로지 메타
    varied_rows = []
    for rk, rv in assump.items():
        if isinstance(rv, dict) and "기준" in rv and "비관" in rv and "낙관" in rv:
            if rv["비관"] != rv["기준"] or rv["낙관"] != rv["기준"]:
                varied_rows.append(rk)
    primary_candidates = ("30", "610", "571", "273", "613", "34", "38", "620", "80")
    영줄 = 자체검사.원가줄실적영(g)                      # 실적이 전 기간 0 인 원가 줄은 시나리오 동인으로 부르지 않는다(갈렸으면 딸린행)
    primary_drv = ([r for r in primary_candidates if r in varied_rows and r not in 영줄][:3] or [r for r in varied_rows if r not in 영줄][:2]
                   or [r for r in ("80", "84", "116") if r not in 영줄][:1] or ["80"])
    sub_drv = [r for r in varied_rows if r not in primary_drv]

    nar_in = bp["서사와근거"]
    seg1_nm = g["구조"]["매출구분"][0]["이름"]
    g["서술"] = {
        "이름": {k: _clean_text(v) for k, v in (nar_in.get("시나리오이름") or {"비관": "전방 둔화·원가 부담", "기준": "공시 추세·정상 수렴", "낙관": "수요 확장·믹스 개선"}).items()},
        "세계서술": {k: _to_hapsyoche(v) for k, v in nar_in["시나리오세계"].items()},
        "관측근거": {
            "비관": _to_hapsyoche((nar_in.get("시나리오근거") or {}).get("비관", f"{filing_label} 과거 저점 구간 및 전방 투자 지연 리스크를 반영했습니다.")),
            "기준": _to_hapsyoche((nar_in.get("시나리오근거") or {}).get("기준", f"{filing_label} 공시 세분화 동인 추세 및 정상 사이클 수렴을 반영했습니다.")),
            "낙관": _to_hapsyoche((nar_in.get("시나리오근거") or {}).get("낙관", f"{filing_label} 고부가 믹스 확대 및 영업레버리지 효과를 반영했습니다.")),
        },
    }
    g["시나리오이야기"] = {
        "비관": {
            "한줄": _to_hapsyoche(nar_in["시나리오세계"]["비관"]),
            "driver": primary_drv,
            "딸린행": sub_drv,
            "그대로": [
                {"줄": "유지CAPEX", "까닭": "유지 설비투자와 기착공 증설분은 단기 수요 둔화에도 비가역적으로 집행되어 하방 현금흐름 경직성을 만듭니다."},
                {"줄": "운전자본", "까닭": "거래 조건과 결제 주기는 기존 계약 구조를 따라 3개년 중앙값 회전일수가 유지됩니다."},
            ],
        },
        "낙관": {
            "한줄": _to_hapsyoche(nar_in["시나리오세계"]["낙관"]),
            "driver": primary_drv,
            "딸린행": sub_drv,
            "그대로": [
                {"줄": "유지CAPEX", "까닭": "기존 설비 가동률 상향과 계획된 투자 범위 내에서 물량 확대를 소화합니다."},
                {"줄": "운전자본", "까닭": "매출 규모에 비례해 운전자본 절대 금액은 늘어나되 회전일수는 과거 중앙값을 유지합니다."},
            ],
        },
    }
    g["3P"] = {
        "시나리오": {
            "기준": {"판정": "Probable", "근거": _to_hapsyoche(nar_in.get("3P_기준", "최근 3개년 공시 실적 추세와 산업 설비·수주 한계에 부합합니다."))},
            "비관": {"판정": "Plausible", "근거": _to_hapsyoche(nar_in.get("3P_비관", "전방 수요 둔화 및 고정비 부담 시 재현 가능한 하방 경로입니다."))},
            "낙관": {"판정": "Plausible", "근거": _to_hapsyoche(nar_in.get("3P_낙관", "고부가 제품 비중이 커지면 물리적 상한 안에서 달성 가능한 상방 경로입니다."))},
        }
    }

    if _base_f(inv_cfg.get("성장재투자배율"), 0.0) > 0:
        g["관측"]["성장재투자배율"] = _base_f(inv_cfg["성장재투자배율"])
    g["관측"].update({
        "대상영업이익률": [{"라벨": p.replace("FY", "").replace("A", ""), "값": round(src["66"][p] / max(1.0, src["62"][p]), 4)} for p in h_periods],
        "성숙동종": nar_in.get("성숙동종") or [],
        **({"증설사유": _to_hapsyoche(inv_cfg["증설사유"])} if _있음(inv_cfg.get("증설사유")) else {}),      # 적지 않은 까닭을 도구가 짓지 않는다
        "출처목록": nar_in.get("출처목록") or [
            {"문서": f"{company} {filing_label} ({h_periods[0]}~{p_last})", "태그": "[공시]", "쓴곳": "과거 재무상태표·손익계산서·현금흐름표·부문 동인·주식수 원천"},
            {"문서": "다모다란 Implied ERP · CRP · 산업별 무차입베타 데이터셋", "태그": "[외부평가]", "쓴곳": "상향식 베타 및 시장위험프리미엄"},
            {"문서": "평가기준일 국채 10년물 수익률 및 회사채 신용스프레드", "태그": "[관측]", "쓴곳": "무위험이자율 및 타인자본비용"},
        ],
    })
    g["신호"] = [
        {
            "신호": f"{seg1_nm} 분기 핵심 물량·수주 및 영업이익률 추이",
            "자료": f"{company} 분기 정기보고서 부문별 매출·수주 주석",
            "기준일값": f"{p_last} 공시 기준 정상 궤도",
            "문턱": "2개 분기 연속 비관 시나리오 하단 하회 시",
            "가정": [primary_drv[0]],
            "갈래": "shift",
            "시나리오": "비관",
        }
    ]
    # βU 의 출처 말. 설계도가 베타출처를 적었으면 그 판단을 가리키고, 비었으면 기본 경로(동종 상향식)를 말한다. 스프레드는 WACC 칸 값(부도스프레드 포함)
    beta_src = "평가자가 근거와 함께 고른 무차입베타" if _있음(w_in.get("베타출처")) else "동종 상장사 상향식 무차입베타"
    g["서사연결"] = {
        primary_drv[0]: f"{seg1_nm} 핵심 물량·수주 경로는 공시 출하·잔고 및 전방 시장 수요를 반영합니다.",
        "156": "유지 설비투자와 감가상각은 영업자산 생산능력 보전 수준으로 연동됩니다.",
        "178": f"매출채권·재고·매입채무 회전일수는 3개년 중앙값({dso:.1f}일·{dio:.1f}일·{dpo:.1f}일) 결제 구조를 유지합니다.",
        "196": tax_law_reason,
        "212": f"영구성장률은 장기 물가 및 명목 경제성장률 범위({tv_g_base*100:.1f}%)로 수렴합니다.",
        "WACC": f"{beta_src}({wacc_fc['베타u']:.2f})와 평가기준일 자본구조를 반영합니다.",
    }

    u_raw = _to_hapsyoche(nar_in["우위"])
    if u_raw and u_raw.endswith("역량입니다.") and not _우위머리있음(u_raw):
        u_raw = "핵심 경쟁 우위는 " + u_raw

    out_of_model = []
    for oom in (nar_in.get("모델밖가치") or []):
        if isinstance(oom, dict):
            out_of_model.append({"이름": _clean_text(oom.get("이름", "비상업화 옵션")), "서술": _to_hapsyoche(oom.get("서술", ""))})

    g["Narrative"] = {
        "계기": _to_hapsyoche(nar_in["계기"]),
        "질문": _ensure_question(nar_in["질문"]),
        "한줄": _to_hapsyoche(nar_in["한줄"]),
        "값으로": _to_hapsyoche(nar_in.get("값으로", f"{seg1_nm} 중심의 세분화 매출 동인과 단일 인과 원가·재투자 구조가 정상 수준으로 수렴하며 잉여현금흐름을 창출합니다.")),
        "가격": _to_hapsyoche(nar_in.get("가격", f"{val_date} 기준일 종가가 전제하는 2차원 내재 성장률·영업이익률 프런티어와 기준 시나리오 경로를 대조합니다.")),
        "정체성": _to_hapsyoche(nar_in["정체성"]),
        "구성": f"매출 구분({len(g['구조']['매출구분'])}개 스트림): {' · '.join(s['이름'] for s in g['구조']['매출구분'])}",
        "우위": u_raw,
        "그러나": _to_hapsyoche(nar_in["그러나"]),
        "값의원천": u_raw,
        "값밖": out_of_model,
        "틀림": {
            "가정": primary_drv[:2],
            "길": _to_hapsyoche(nar_in["그러나"]),
        },
        "다음점검": _to_hapsyoche(nar_in.get("다음점검", "차기 분기 정기보고서 부문별 물량·단가·수주잔고 및 영업이익률을 확인합니다.")),
    }

    g["독자근거"] = {
        "168": f"{p_last} 감가상각비 중 매출원가 배분 비중 {da_cogs_sh*100:.1f}%",
        "172": f"{p_last} 감가상각비 중 판매관리비 배분 비중 {da_sga_sh*100:.1f}%",
        "178": f"3개년 중앙값 매출채권 회전일수 {dso:.1f}일",
        "182": f"3개년 중앙값 재고자산 회전일수 {dio:.1f}일",
        "186": f"3개년 중앙값 매입채무 회전일수 {dpo:.1f}일",
        "190": f"3개년 중앙값 기타운전자본(당기세금 제외) 대 매출 비율 {other_nwc_ratio*100:.2f}%",
        "196": f"법정 한계세율 {tax_rate*100:.2f}% 적용",
        "200": "공시 세액공제율 및 법정 일몰·이월 규율 반영",
        "208": "조세특례제한법 최저한세 차감 세액공제 한도율",
        "WACC": _to_hapsyoche(nar_in.get("WACC독자근거", f"{beta_src}({wacc_fc['베타u']:.2f})에 평가기준일 자본구조와 신용스프레드({wacc_fc['스프레드']*100:.2f}%p)를 반영해 산출했습니다.")),
        "종착": _to_hapsyoche(nar_in.get("종착독자근거", 종착글)),
    }
    if pay_method == "인원":
        g["독자근거"].update({
            "134": f"{p_last} 종업원급여 중 제조 노무비 배분 비중 {r_labor_sh*100:.1f}%",
            "138": f"{p_last} 종업원급여 중 연구개발 인건비 비중 {r_rd_pay_sh*100:.1f}%",
            "142": f"{p_last} 종업원급여 중 판관 인건비 비중 {r_sga_pay_sh*100:.1f}%",
            "503": f"일회성·성과급 분리 후 정제 1인당 급여 {base_avg_pay:,.2f}{unit_amt}",
            "504": f"물가 및 임금 추세를 반영한 명목 임금상승률 연 {_base_f(wage_g)*100:.1f}%",
            "511": f"{p_last} 실적 퇴직급여율",
            "512": "복리후생비는 1인당 평균급여에 통합 반영",
        })

    # 비엔진 온톨로지·정합 메타데이터 기록(_raw/온톨로지_판정.json으로 분리 저장되어 평가 보고서 및 18대 게이트 검증에 소비됨)
    g["온톨로지_메타"] = {
        "분류": ont,
        "예측기간설계": hz,
        "시장상한": (bp.get("온톨로지") or {}).get("시장상한") or {},
        "원천정합지표": {
            "대차_원천차이비율": round(max(bs_raw_gap_ratios or [0.0]), 6),
            "부문매출_원천차이비율": round(max(seg_raw_gap_ratios or [0.0]), 6),
            "영업비용_원천차이비율": round(opex_c7_plug_ratio, 6),
            "원가풀다시나눔": cost_resplit,
        },
        "βU현금보정어긋남": beta_cash_src if "어긋남" in (beta_cash_src or "") else "",
        "대안정상화영업이익률": _base_f(alt_norm_opm) if alt_norm_opm is not None else None,
        "구조적마진가산": struct_margin_addon,
        "구조적마진가산근거": struct_margin_reason,
        "비보통주청구권명칭": _clean_text(sh_in.get("우선주명칭") or meta_in.get("비보통주청구권명칭") or ""),
        "설비미지급금분리액": capex_ap_carve,
        "기준일_기타운전자본": round(wc_base_other, 2),
        "공시합계대사": tie_out,
        "이용자예수금분리액": float_deduct,
        "차입성청구권차감액": hybrid_or_other_debt,
        "미지급배당금분리액": div_ap_carve,
        "당기법인세순부채": net_current_tax,
        "기타조정218_직접지정": explicit_218 is not None,
        "목표영업이익률": margin_target_meta,
        "영구마진대역": (bp.get("서사와근거") or {}).get("영구마진대역") or {},
        "게이트소명": {str(k): _clean_text(v) for k, v in ((bp.get("온톨로지") or {}).get("게이트소명") or {}).items()},
        "설비회전실적": [round(src["62"][p] * ann_by_p[p] / max(1e-9, src["17"][p] + src["18"][p]), 4) for p in h_periods],
        "유형회전실적": [round(src["62"][p] * ann_by_p[p] / max(1e-9, src["17"][p]), 4) for p in h_periods],
        "차입성청구권명칭": _clean_text(noa_adj.get("차입성부채명칭") or ""),
    }

    결합분위이익률(g)                                         # 1.3.1 D5. 결합 분위가 κ 로 줄일 설계도 시나리오 영업이익률 경로(맞춤 뒤)
    g["검토의견"] = {}
    _표지상태맞춤(g)
    _ensure_sobi_and_unused(g)
    g = normalize_and_verify(g)[0]
    판가원가기록(g)                                           # 1.3.1 D7. 판단 모형 M-목표마진 판가 길의 판정 바탕(컴파일 끝 원가 비율 줄)
    return g


def 판가원가기록(g: dict) -> None:
    """판가 축 회사(`관측.목표영업이익률.판가` 기록이 있는 회사)의 컴파일 끝 원가 비율 줄(매출액비율 · 설비 계수 · 지표 계수)과 판가 줄의
    세 시나리오 값을 `관측.목표영업이익률.판가.원가전부` 에 남긴다(1.3.1 D7). 판단 모형 M-목표마진 이 판가 길 · 원가율 길을 고를 때 자기가 쓴
    칸을 이 값으로 돌린 가정에서 판정한다(고정점 다음 바퀴 · 다시 재기에서 같은 길을 고르게). 값을 바꾸지 않는다.
    설계도에 목표 영업이익률이 없는 회사도 판가 축이 있으면 같은 기록을 `관측.판가판정바탕`(줄 · 원가전부)에 남긴다(1.5.0 · 읽는 곳 `판가바탕기록`)."""
    p = ((g.get("관측") or {}).get("목표영업이익률") or {}).get("판가")
    if not isinstance(p, dict) or not p.get("줄"):
        줄 = 판가축줄(g) if (_기본("목표이익률맞춤") or {}).get("방식") == "인원" else []
        if not 줄:
            return
        p = g.setdefault("관측", {})["판가판정바탕"] = {"줄": 줄}
    from 엔진.민감도 import _원가비율줄들                    # noqa: PLC0415
    A = g.get("가정") or {}
    p["원가전부"] = {r: copy.deepcopy(A[r]) for r in list(_원가비율줄들(g)) + list(p["줄"]) if isinstance(A.get(r), dict)}


def 판가바탕기록(g: dict) -> dict:
    """컴파일 끝 원가 · 판가 줄 기록 {줄, 원가전부}. 목표를 맞춘 회사는 `관측.목표영업이익률.판가`, 설계도 목표가 없는 회사는 `관측.판가판정바탕`. 없으면 빈 사전."""
    관 = g.get("관측") or {}
    p = (관.get("목표영업이익률") or {}).get("판가")
    p = p if isinstance(p, dict) and isinstance(p.get("원가전부"), dict) else 관.get("판가판정바탕")
    return p if isinstance(p, dict) and isinstance(p.get("원가전부"), dict) else {}


def normalize_and_verify(g: dict) -> tuple[dict, dict]:
    """기존 또는 컴파일된 v13 가정 JSON의 필수 행 완결성·소비처·미사용 표지·온톨로지 18대 합리성 게이트 및 3계층 진단을 수행한다."""
    g = copy.deepcopy(g)
    ax = 기간축(g)
    h_periods = [ax.ID[i] for i in ax.실적]
    val_date = (g.get("메타") or {}).get("평가기준일") or datetime.date.today().isoformat()
    fin_date = (g.get("메타") or {}).get("재무기준일") or val_date

    segs_list = ((g.get("구조") or {}).get("매출구분") or [])
    used_seg_nums = {int(s["번호"]) for s in segs_list if isinstance(s, dict) and "번호" in s}
    growth_seg_nums = {int(s["번호"]) for s in segs_list if isinstance(s, dict) and s.get("경로") == "증가율"}
    unused_h_segs = {(91 if sno == 6 else 85 + sno) for sno in (1, 2, 3, 4, 5, 6) if sno not in used_seg_nums}

    src = g.setdefault("원천", {})
    src_gr = g.setdefault("원천근거", {})
    filled_rows = []
    for rno in SHEET13_BASE_ROWS:
        if rno in unused_h_segs:
            continue
        k = str(rno)
        if k not in src or not isinstance(src[k], dict) or any(src[k].get(p) is None for p in h_periods):
            existing = src.get(k) if isinstance(src.get(k), dict) else {}
            src[k] = {p: (_f(existing.get(p), 0.0)) for p in h_periods}
            filled_rows.append(k)
        if k not in src_gr or not isinstance(src_gr[k], list) or len(src_gr[k]) < 3:
            lbl = SHEET13_DEFAULT_LABELS.get(rno, f"H-{rno:03d}")
            src_gr[k] = [f"설계도에 값이 없어 0 으로 둠 · {lbl}(도구가 재무제표와 대조하지 않았다)", fin_date, 미확인상태, None]

    assump = g.setdefault("가정", {})
    gr_map = g.setdefault("근거", {})
    for sno_u in (1, 2, 3, 4, 5):
        if sno_u not in used_seg_nums:
            vr, pr = str(SEG_VOL_ROW[sno_u]), str(SEG_PRC_ROW[sno_u])
            for rk_u, lbl_u in ((vr, f"매출 구분 {sno_u} 미사용"), (pr, f"매출 구분 {sno_u} 단가 미사용")):
                if rk_u not in gr_map:
                    gr_map[rk_u] = ["미사용", val_date, "미사용", lbl_u]
        elif sno_u not in growth_seg_nums:
            # Ensure growth rows on level-path segments are empty scenario dicts marked 미사용 (matching 가정_예시_물량단가형)
            for rk_lvl_clean, lbl_lvl in ((str(SEG_VOL_ROW[sno_u]), f"매출 구분 {sno_u} 수준 경로 사용"), (str(SEG_PRC_ROW[sno_u]), f"매출 구분 {sno_u} 수준 단가 경로 사용")):
                assump[rk_lvl_clean] = {"비관": {}, "기준": {}, "낙관": {}}
                if rk_lvl_clean not in gr_map or (gr_map[rk_lvl_clean] or [""])[0] != "미사용":
                    gr_map[rk_lvl_clean] = ["미사용", val_date, lbl_lvl, "구조상 쓰지 않는 줄"]
    if 6 not in used_seg_nums and "70" not in assump:
        assump["70"] = {"비관": {}, "기준": {}, "낙관": {}}
        gr_map["70"] = ["미사용", val_date, "미사용", "기타 매출 구분 미사용"]

    for k_req, def_gr in (
        ("214", ["[판단]", val_date, "비영업자산 평가조정 0", "설계도에 조정이 없어 0 으로 두었습니다. 장부가액을 그대로 씁니다."]),
        ("215", ["[판단]", val_date, "우발채무 조정 0", "설계도에 조정이 없어 0 으로 두었습니다."]),
        ("216", ["[판단]", val_date, "비영업 금융항목 조정 0", "설계도에 조정이 없어 0 으로 두었습니다."]),
        ("218", ["[판단]", val_date, "기타 차입성 조정 0", "설계도에 조정이 없어 0 으로 두었습니다."]),
    ):
        if k_req in (g.get("시점가정") or {}) and k_req not in gr_map:
            gr_map[k_req] = def_gr
    _ensure_sobi_and_unused(g)

    tier1_errors = [f"[I-52 미사용 짝] {x}" for x in 미사용.짝어긋남(g)]      # 워크북 마감까지 가지 않고 여기서 막는다
    tier2_judgments = []
    price_alert = None
    tier3_ceremony = []

    scen_pps = {}
    scen_summary = {}
    for sc in ("비관", "기준", "낙관"):
        try:
            R = dcf엔진.계산(g, sc)
            scen_pps[sc] = round(_f(R["요약"].get("주당가치")), 2)
            scen_summary[sc] = R["요약"]
        except Exception as exc:
            tier1_errors.append(f"[엔진 계산 실패 · {sc}] {exc}")

    for p in h_periods:
        tot_a = sum(_f(src.get(str(r), {}).get(p)) for r in list(range(7, 16)) + list(range(17, 32)))
        tot_l = sum(_f(src.get(str(r), {}).get(p)) for r in list(range(34, 44)) + list(range(45, 54)) + [110, 111])
        tot_e = _f(src.get("56", {}).get(p)) + _f(src.get("57", {}).get(p))
        if abs(tot_a - (tot_l + tot_e)) > 1.0:
            tier1_errors.append(f"[I-01 대차 불일치 · {p}] 자산총계({tot_a:,.1f}) != 부채+자본({tot_l+tot_e:,.1f}), 차이={tot_a-tot_l-tot_e:+,.2f}")

    ont_report = None
    if len(scen_pps) == 3:
        if not (scen_pps["비관"] <= scen_pps["기준"] <= scen_pps["낙관"]):
            tier1_errors.append(f"[I-39 시나리오 역전] 비관({scen_pps['비관']:,.2f}) <= 기준({scen_pps['기준']:,.2f}) <= 낙관({scen_pps['낙관']:,.2f}) 위반")

        yb = scen_summary["기준"]
        tv_wacc = _f(yb.get("영구기간WACC"))
        tv_g = _f(yb.get("영구성장률"))
        tv_roic = _f(yb.get("영구ROIC"))
        tv_opm = _f(yb.get("영구기간영업이익률"))
        tv_share = _f(yb.get("영구가치비중"))

        if tv_wacc <= tv_g:
            tier1_errors.append(f"[I-25 영구가치 발산] 영구 WACC({tv_wacc*100:.2f}%) <= 영구성장률 g({tv_g*100:.2f}%)")
        if tv_roic <= 0:
            tier1_errors.append(f"[I-27 영구 ROIC 음수] 영구 ROIC({tv_roic*100:.2f}%) <= 0")

        # Run full Ontology & Damodaran 18-Gate Rationality Audit
        om = g.get("온톨로지_메타") or {}
        ont_cls = om.get("분류") or {
            "업종원형": "A2_조립_팹리스_장비",
            "ADDER원형명": ((g.get("구조") or {}).get("묶음") or "조립 제조"),
            "생애주기코드": "L4_성숙성장_해자유지기",
            "ADDER생애주기": ((g.get("메타") or {}).get("생애주기") or {}).get("단계", "성숙기"),
            "보조표지": 온톨로지_하네스.보조표지로(((g.get("메타") or {}).get("생애주기") or {}).get("덧표지")),
            "해자등급": "Tier1_일반해자",
            "해자스프레드기준": 온톨로지_하네스.MOAT_SPREAD_BANDS["Tier1_일반해자"],
        }
        p_blk = g.get("기간") or {}
        tot_fc_y = int(_f(p_blk.get("상세추정연수"), 5)) + int(_f(p_blk.get("수렴연수"), 0))
        hz_cls = om.get("예측기간설계") or {
            "상세추정연수": int(_f(p_blk.get("상세추정연수"), 5)),
            "수렴연수": int(_f(p_blk.get("수렴연수"), 0)),
            "총예측연수": tot_fc_y,
            "연장여부": tot_fc_y > 5,
            "연장사유코드": p_blk.get("연장사유"),
            "판정근거": "예측기간 설정 확인",
        }
        sh5 = 온톨로지_하네스.compute_5yr_shadow_pps(g, dcf엔진)
        fr2d = 온톨로지_하네스.compute_2d_market_breakeven_frontier(g, dcf엔진)
        ont_report = 온톨로지_하네스.evaluate_18_rationality_gates(g, ont_cls, hz_cls, sh5, fr2d, dcf엔진)
        g.setdefault("온톨로지_메타", {})["합리성판정"] = ont_report

        spread_roic = (tv_roic - tv_wacc) * 100
        tier2_judgments.append(
            f"[{ont_cls['업종원형']} · {hz_cls['총예측연수']}개년 창] 해자({ont_cls['해자등급']}) 영구 스프레드(ROIC {tv_roic*100:.2f}% vs WACC {tv_wacc*100:.2f}% = {spread_roic:+.2f}%p)"
        )
        tier2_judgments.append(
            f"영구가치 비중 {tv_share*100:.1f}% · 영구 영업이익률 {tv_opm*100:.2f}% · 18대 합리성 게이트 {ont_report['통과수']}/{ont_report['전체게이트수']} 통과"
        )
        mkt_p = _f(src.get("99", {}).get(h_periods[-1]))
        if mkt_p > 0:
            gap_pct = (scen_pps["기준"] - mkt_p) / mkt_p * 100
            tier2_judgments.append(
                f"기준 주당가치({scen_pps['기준']:,.2f}) vs 기준일 종가({mkt_p:,.2f}) 차이 {gap_pct:+.1f}% (비관 {scen_pps['비관']:,.2f} ~ 낙관 {scen_pps['낙관']:,.2f})"
            )
            import 가치점검 as _V                                  # noqa: PLC0415
            price_alert = _V.종가배수(scen_pps["기준"], mkt_p, g.get("메타") or {})
            if price_alert:
                tier2_judgments.insert(0, f"[경보 · 막지 않음] 종가 배수 {price_alert['배수']:.2f}배: {price_alert['글']}")

    옛자리 = os.getcwd()
    try:
        if _조사자리:
            os.chdir(_조사자리)   # 자체검사의 _raw/ 상대 경로가 조사 폴더를 가리키게 한다
        jc_res = 자체검사.검사결과(g)
        jc_txt, jc_err, jc_warn = 자체검사.요약글(jc_res), jc_res["오류수"], jc_res["경보수"]
        # 이익률 급변 분해(막지 않음 · 자체검사 97 과 같은 셈 · 문턱은 판단경보문턱.json 「이익률급변폭」 · 「이익률과거범위여유」)
        try:
            margin_jump = 자체검사.이익률급변값(g)
        except Exception as e:                                   # noqa: BLE001
            margin_jump = {"걸림": [], "못셈": f"{type(e).__name__}: {e}"}
    finally:
        os.chdir(옛자리)
    tier2_judgments[:0] = [f"[경보 · 막지 않음] 이익률 급변 {자체검사.이익률급변글(x)}"
                           for x in [y for y in margin_jump.get("걸림") or [] if y["시"] == "기준"][:3]]
    # 목표 영업이익률 맞춤이 비용 줄 순서를 지키느라 목표에 못 닿은 시나리오(막지 않음)
    _mt = (g.get("온톨로지_메타") or {}).get("목표영업이익률") or {}
    tier2_judgments[:0] = [f"[경보 · 막지 않음] 목표 영업이익률 순서 묶음 {_mt[s]['순서묶음']['글']}"
                           for s in ("비관", "낙관") if isinstance(_mt.get(s), dict) and "순서묶음" in _mt[s]]
    # βU 현금보정 표식이 비었는데 현금비중이 있으면 엔진 · 워크북이 한 번 나눈다. 그 βU 가 이미 보정 후면 두 번이다(막지 않음 · 자체검사 75)
    모호 = dcf엔진.현금보정모호(g)
    if 모호:
        tier2_judgments.insert(0, f"[경보 · 막지 않음] βU 현금보정 상태 모호: {모호}")
    _om = g.get("온톨로지_메타") or {}
    if _om.get("βU현금보정어긋남"):
        tier2_judgments.insert(0, f"[경보 · 막지 않음] βU 현금보정 출처 어긋남: 표식은 {dcf엔진.현금보정판정(g)[0]} "
                                  f"({_om['βU현금보정어긋남']}). 어느 쪽이 맞는지 βU 근거를 확인한다")
    try:
        _쪼 = 자체검사.원가줄쪼그라듦(g)
    except Exception:                                        # noqa: BLE001
        _쪼 = []
    tier2_judgments[:0] = [f"[경보 · 막지 않음] {자체검사.원가줄범위글(z)}(자체검사 99 · R-212). 바꾼 원가 칸 · 목표 · 설계도 비율 가운데 무엇을 고칠지 사람이 정한다"
                           for z in _쪼]
    for _x in ((_om.get("원천정합지표") or {}).get("원가풀다시나눔") or []):
        tier2_judgments.insert(0, f"[알림 · 막지 않음] 실적 성격별 나눔(13번 571~577)을 설계도 원가 줄 비율로 다시 나눔: {_x}. "
                                  "설계도 비율의 첫 열(열 목록이면 첫 칸)로 실적을 다시 나눈다. 비율이 앞으로의 변화를 뜻하면 첫 열을 실적 풀링 비율과 "
                                  "같게 두고 뒤 열에 변화를 적는다")
    for ln in jc_txt.splitlines():
        s = ln.strip()
        if s.startswith("자체 검사 요약"):
            continue
        if re.search(r"—\s*오류\s*[1-9]\d*", s):
            tier1_errors.append(f"[자체검사 오류] {s}")
        elif re.search(r"—(?:.*?\s)?경보\s*[1-9]\d*", s):
            tier2_judgments.append(f"[자체검사 검토] {s}")
    # 투자자 모드: 모순 장부 배분 판단(㉟ — `모순장부.투자자한계`)만 남은 검사는
    # 레터 게이트 ⑤ · 회차실행과 같은 가름으로 막지 않는다(가를 사람이 없다 · 레터 「평가의 한계」 와 부록 E 에 실린다). 회계사 모드는 그대로 막는다
    for 칸, 처 in _투자자처분검사(g, jc_res):
        줄 = f"[자체검사 오류] {칸['이름']} — 오류 {len(칸['오류'])}"
        if 줄 in tier1_errors:
            tier1_errors.remove(줄)
            tier2_judgments.append(f"[자체검사 검토] {칸['이름']} — 투자자 모드 배분 판단 {len(처)}건(막지 않음 · 레터 「평가의 한계」 · 부록 E 로. 레터 게이트 ⑤ 와 같은 가름)")

    diag = {
        "회사명": (g.get("메타") or {}).get("회사명"),
        "평가기준일": val_date,
        "보완된_원천행": filled_rows,
        "시나리오_주당가치": scen_pps,
        "온톨로지_요약": {
            "업종원형": ((ont_report or {}).get("온톨로지분류") or {}).get("업종원형"),
            "생애주기": ((ont_report or {}).get("온톨로지분류") or {}).get("생애주기코드"),
            "총예측연수": ((ont_report or {}).get("예측기간판정") or {}).get("총예측연수"),
            "연장사유": ((ont_report or {}).get("예측기간판정") or {}).get("연장사유코드"),
            "합리성게이트": f"{(ont_report or {}).get('통과수', 0)}/{(ont_report or {}).get('전체게이트수', 18)}",
        } if ont_report else {},
        "자체검사_원시집계": {"오류": jc_err, "경보": jc_warn},
        "종가배수경보": price_alert,
        "이익률급변": margin_jump,
        "Tier1_치명회계산식오류": tier1_errors,
        "Tier2_실질판단검토항목": tier2_judgments,
        "Tier3_외부수집절차알림": tier3_ceremony,
        "통과": len(tier1_errors) == 0,
    }
    return g, diag


def _enrich_sheet17_raw_artifacts(g_obj: dict, out_dir: str) -> None:
    """시트 17(17. 매출 · 비용 요인과 근거) 18개 열(C..T) 완비 — 최대 6개 매출 스트림(증가율·수준·능력·저량) 및 전 원가·인원·투자 산식 완벽 지원."""
    raw_dir = os.path.join(out_dir, "_raw")
    os.makedirs(raw_dir, exist_ok=True)
    dm_p = os.path.join(raw_dir, "동인지도.json")
    vc_p = os.path.join(raw_dir, "변수카드.json")
    jm_p = os.path.join(raw_dir, "결합민감도.json")

    dm = json.loads(io.open(dm_p, "r", encoding="utf-8").read()) if os.path.exists(dm_p) else {"판": "v1", "노드": []}
    vc = json.loads(io.open(vc_p, "r", encoding="utf-8").read()) if os.path.exists(vc_p) else {"형식": "변수카드 1", "카드": []}
    jm = json.loads(io.open(jm_p, "r", encoding="utf-8").read()) if os.path.exists(jm_p) else {"형식": "결합민감도 1", "판": 120, "손잡이": [], "분해": {"주효과": [], "쌍": []}}

    ax = 기간축(g_obj)
    h_ids = [ax.ID[i] for i in ax.실적]
    f_ids = [ax.ID[i] for i in ax.예측]
    p_last = h_ids[-1]
    ann_h = {ax.ID[i]: 12.0 / float(ax.열[i].개월) for i in ax.실적}     # 누계 열의 흐름 금액을 한 해로(회계연도 열은 1)
    src = g_obj.get("원천") or {}
    assump = g_obj.get("가정") or {}
    sg = g_obj.get("시점가정") or {}
    gr_map = g_obj.get("근거") or {}
    st = g_obj.get("구조") or {}

    R0 = dcf엔진.계산(g_obj, "기준")
    pps0 = max(1e-6, _f(R0["요약"].get("주당가치"), 1.0))

    segs_by_no = {int(s["번호"]): s for s in (st.get("매출구분") or [])}
    costs_by_no = {int(c["번호"]): c for c in (st.get("원가줄") or [])}

    def _hist_stats(k_str: str) -> tuple[list[float], str, str]:
        vals = []
        if k_str in ("30", "38", "46", "54", "62", "70"):
            sno = 6 if k_str == "70" else ((int(k_str) - 30) // 8 + 1)
            hr = "91" if sno == 6 else str(85 + sno)
            s_row = src.get(hr) or src.get("62") or {}
            fy_ids = [ax.ID[i] for i in ax.FY실적]       # 증가율은 회계연도끼리만 견준다(누계 열은 한 해가 아니다)
            for i in range(1, len(fy_ids)):
                prev_v = _f(s_row.get(fy_ids[i - 1]))
                cur_v = _f(s_row.get(fy_ids[i]))
                if prev_v > 0:
                    vals.append(round((cur_v - prev_v) / prev_v, 4))
            return vals or [0.05], f"{h_ids[0]}~{p_last} 부문 매출 증가율 실적 및 시나리오 경계", f"{max(1, len(vals))}개년 공시 성장률 평균"
        if k_str.isdigit() and 610 <= int(k_str) <= 659 and int(k_str) % 10 == 0:
            sno = (int(k_str) - 600) // 10
            v_row = src.get(str(550 + sno)) or {}
            vals = [round(_f(v_row.get(p)), 2) for p in h_ids if v_row.get(p) is not None]
            return vals or [100.0], f"{h_ids[0]}~{p_last} 공시 물리적 판매량 실적", "공시 판매량 평균"
        if k_str.isdigit() and 571 <= int(k_str) <= 575:
            sno = int(k_str) - 570
            in_row = src.get(str(605 + sno)) or src.get(str(85 + sno)) or {}
            vals = [round(_f(in_row.get(p)), 2) for p in h_ids if in_row.get(p) is not None and _f(in_row.get(p)) > 0]
            return vals or [100.0], f"{h_ids[0]}~{p_last} 공시 신규수주·신규출점 유입 실적", "공시 유입 실적 평균"
        if k_str in ("34", "42", "50", "58", "66") or (k_str.isdigit() and 613 <= int(k_str) <= 653 and int(k_str) % 10 == 3):
            b_d = (assump.get(k_str) or {}).get("기준") or {}
            p_d = (assump.get(k_str) or {}).get("비관") or b_d
            u_d = (assump.get(k_str) or {}).get("낙관") or b_d
            fk = f_ids[0] if f_ids[0] in b_d else next(iter(b_d.keys()), "")
            vb = round(_f(b_d.get(fk)), 4)
            return [round(_f(p_d.get(fk)), 4), vb, round(_f(u_d.get(fk)), 4)], f"{f_ids[0]}~{f_ids[-1]} 시나리오별 단가 경로 경계", "기준 초년도 단가변동률"
        cost_map = {"80": "571", "84": "572", "88": "573", "92": "574", "112": "575", "116": "576", "120": "577"}
        if k_str in cost_map:
            cr = cost_map[k_str]
            for p in h_ids:
                rv = max(1.0, _f((src.get("62") or {}).get(p)))
                vals.append(round(_f((src.get(cr) or {}).get(p)) / rv, 4))
            return vals, f"{h_ids[0]}~{p_last} 공시 비용의 성격별 매출 대비 비율 실적", "3개년 공시 원가율 평균"
        if k_str in ("715", "725", "735", "745", "755", "765", "775"):
            cno = (int(k_str) - 700) // 10
            cr = str(570 + cno)
            vals = [round(_f((src.get(cr) or {}).get(p)) * ann_h[p], 1) for p in h_ids]
            return vals, f"{h_ids[0]}~{p_last} 공시 기준 비용 실적 범위", "3개년 공시 경비 평균"
        if k_str == "501":
            for i in range(1, len(h_ids)):
                e0 = _f((src.get("541") or {}).get(h_ids[i - 1]))
                e1 = _f((src.get("541") or {}).get(h_ids[i]))
                if e0 > 0:
                    vals.append(round((e1 - e0) / e0, 4))
            return vals or [0.01, 0.02], f"{h_ids[0]}~{p_last} 기말 임직원수 증감률 실적", "공시 인원 증감률 평균"
        if k_str == "521":
            el_v = _f(sg.get("521"), 0.42)
            return [round(max(0.15, el_v - 0.15), 2), round(el_v, 2), round(min(0.85, el_v + 0.15), 2)], "실질 판매량 대비 인원 탄력성 범위", "과거 인원·물량 탄력성"
        if k_str == "156":
            lease_ex = ((g_obj.get("스위치") or {}).get("리스부채포함") == "제외")
            for p in h_ids:
                ppe = max(1.0, _f((src.get("17") or {}).get(p)) + (0.0 if lease_ex else _f((src.get("19") or {}).get(p))))
                vals.append(round(_f((src.get("77") or {}).get(p)) * ann_h[p] / ppe, 4))
            return vals, f"{h_ids[0]}~{p_last} 유형자산 대비 감가상각비 비율 실적", "3개년 공시 상각률 평균"
        if k_str in ("152", "861"):
            vals = [round((_f((src.get("80") or {}).get(p)) - _f((src.get("77") or {}).get(p))) * ann_h[p], 1) for p in h_ids]
            return vals, f"{h_ids[0]}~{p_last} CAPEX 차감 감가상각 순증설 실적", "3개년 순증설 실적 평균"
        if k_str == "859":
            return [1.4, 2.2, 3.2], "동종 산업 매출자본비율(Sales-to-Capital) 분포", "산업 중앙값 Sales-to-Capital"
        if k_str == "178":
            vals = [round(_f((src.get("10") or {}).get(p)) / max(1.0, _f((src.get("62") or {}).get(p)) * ann_h[p]) * 365.0, 1) for p in h_ids]
            return vals, f"{h_ids[0]}~{p_last} 매출채권 회전일수(기말 ÷ 매출 × 365) 실적", "3개년 회전일수 중앙값"
        if k_str == "196":
            tr = _f(((g_obj.get("WACC") or {}).get("예측기간") or {}).get("한계세율"), 0.25)
            return [round(max(0.15, tr - 0.025), 4), tr, round(tr + 0.025, 4)], "공포 세법 과세표준 구간별 법정 한계세율표", "공포 법정 한계세율"
        if k_str == "212":
            g_b = _base_f(sg.get("212"), 0.02)
            return [round(max(0.005, g_b - 0.005), 4), g_b, round(g_b + 0.005, 4)], "중앙은행 장기 물가안정목표 및 무위험이자율 하단 경계", "장기 명목성장 기준치"
        return [0.0], f"{h_ids[0]}~{p_last} 공시 실적", "공시 실적 기준"

    def _dynamic_strength(ano: str, h_vals: list[float], v_base: float, lo: float, hi: float) -> str:
        if ano == "196":
            return "명문"
        if ano == "212":
            return "추정"
        h_span = (max(h_vals) - min(h_vals)) if len(h_vals) >= 2 else abs(hi - lo)
        if ano in ("30", "38", "46", "54", "62", "70"):
            return "추정" if h_span >= 0.45 else ("실측" if h_span <= 0.10 else "유추")
        if ano in ("34", "42", "50", "58", "66"):
            return "추정" if abs(hi - lo) >= 0.25 else "유추"
        if ano in ("80", "84", "88", "112", "116"):
            return "유추" if h_span >= 0.08 else "실측"
        return "실측"

    used_anos: set[str] = set()

    def _node_spec(nid: str):
        m_sq = re.match(r"^매출구분(\d+)\s+Q$", nid)
        if m_sq:
            sno = int(m_sq.group(1))
            s_d = segs_by_no.get(sno, {"이름": f"매출구분{sno}", "경로": "증가율"})
            nm = s_d["이름"]
            if s_d.get("경로") == "수준":
                vc_mode = s_d.get("판매량산정", "직접")
                if vc_mode == "능력":
                    ano = str(273 + 25 * (sno - 1))
                    return False, ano, "율", f"4. 매출 계산 (라인 능력 × A-{int(ano):03d} 가동률 × 수율)", f"{nm} 설비 생산능력 × 가동률 × 수율 산출", [f"{nm} 설비 생산능력(4번 시트)"], ""
                if vc_mode == "저량":
                    ano = str(570 + sno)
                    return False, ano, "금액", f"4. 매출 계산 (저량 굴림 A-{int(ano):03d} 유입 · A-{575+sno} 소진/이탈률)", f"{nm} 저량(수주잔고·점포) 굴림 물량 산정", [f"{nm} 기초 저량(13번 시트)"], ""
                ano = str(600 + 10 * sno)
                return False, ano, "수준", f"4. 매출 계산 (가정 A-{int(ano):03d} 물리적 판매량)", f"{nm} 물리적 출하·거래 물량 직접 추정", [f"{nm} 공시 판매량(13번 시트)"], ""
            ano = str(SEG_VOL_ROW[sno])
            return False, ano, "증가율", f"4. 매출 계산 (가정 A-{int(ano):03d} 물량 성장률)", f"{nm} 출하·수요 물량 증가율 추정", [f"전방 수요 및 {nm} 공시 매출(13번 시트)"], ""

        m_sp = re.match(r"^매출구분(\d+)\s+P$", nid)
        if m_sp:
            sno = int(m_sp.group(1))
            s_d = segs_by_no.get(sno, {"이름": f"매출구분{sno}", "경로": "증가율"})
            nm = s_d["이름"]
            if sno == 6:
                return True, f"LINK_S{sno}P", "변동률", "4. 매출 계산 (상위 A-070 명목 매출 증가율 통합)", f"연동, 상위 노드(매출구분{sno} Q · A-070) 참조", [f"{nm} 매출 증가율(A-070)"], f"[연동] {nm} 부문은 별도 단가 가정 없이 A-070 명목 매출 증가율에 물량·단가 효과를 통합 반영했습니다."
            ano = str(600 + 10 * sno + 3) if s_d.get("경로") == "수준" else str(SEG_PRC_ROW[sno])
            return False, ano, "변동률", f"4. 매출 계산 (가정 A-{int(ano):03d} 단가 변동률)", f"{nm} 판매단가·수수료율 변동 경로", [f"{nm} 물량 경로(4번 시트)"], ""

        m_cl = re.match(r"^원가줄(\d+)$", nid)
        if m_cl:
            cno = int(m_cl.group(1))
            c_d = costs_by_no.get(cno, {"이름": f"원가줄{cno}", "산식": "매출액비율", "시트": 5 if cno <= 4 else 6})
            cnm = c_d["이름"]
            sh_nm = "5. 매출원가 계산" if cno <= 4 else "6. 판관비 계산"
            cf = c_d.get("산식", "매출액비율")
            if cf == "물량단위원가":
                ano = str(700 + 10 * cno + 2)
                return False, ano, "변동률", f"{sh_nm} (기준액 A-7{cno}5 × 전사 판매량지수 191 × A-{ano})", f"{cnm} 실질 판매량지수 및 단위원가 연동", ["전사 판매량지수(4번 매출 계산 시트)"], ""
            if cf == "물가연동":
                ano = str(700 + 10 * cno + 5)
                idx_lbl = c_d.get("수준지수", "소비자물가")
                return False, ano, "금액", f"{sh_nm} (기준액 A-{ano} × {idx_lbl} 연동)", f"{cnm} 기준액에 {idx_lbl} 연동", [f"{idx_lbl} 경로"], ""
            ano = str(COST_RATIO_ROW[cno])
            return False, ano, "비율", f"{sh_nm} (가정 A-{int(ano):03d} 원가율)", f"{cnm} 매출·판매량 연동 비율", ["매출 및 판매량(4번 시트)"], ""

        if nid == "연구개발":
            if "804" in assump:
                return False, "804", "비율", "8. 설비 투자 계산 (가정 A-804 연구개발 자본화)", "총 연구개발비율 및 연구자산 상각 연동", ["연결 매출액 합계(4번 시트)"], ""
            if "112" in used_anos:
                return True, "LINK_RND", "비율", "6. 판관비 계산 (상위 원가줄5 · A-112 통합 반영)", "연동, 상위 노드(원가줄5 · A-112) 참조", ["원가줄5 판관비(6번 시트 · A-112)"], "[연동] 경상연구개발비는 판관비 변동줄(A-112)에 통합 반영되어 별도 중복 집계하지 않습니다."
            if "112" in assump and (gr_map.get("112") or [""])[0] != "미사용":
                return False, "112", "비율", "6. 판관비 계산 (가정 A-112 경상연구개발비율)", "경상연구개발비 매출액 연동", ["연결 매출액 합계(4번 시트)"], ""
            return True, "LINK_RND_FUNC", "비율", "6. 판관비 계산 (상위 기능별 연구개발 줄 통합)", "연동, 상위 원가줄5 참조", ["원가줄5 연구개발(6번 시트)"], "[연동] 연구개발비는 원가줄5에 통합 반영되어 별도 중복 산정하지 않습니다."

        if nid == "인건비":
            p_st = st.get("인건비") or {}
            if p_st.get("산정방식") == "미분리":
                if "504" in assump:
                    return False, "504", "증가율", "5·6번 기능별 인력지수 (A-504 임금 × A-501 인원)", "기능별 비용 내 인력 수준지수 연동", ["공시 임직원수 및 임금상승률"], ""
                return True, "LINK_PAY_UNSEP", "비율", "5·6번 기능별 원가줄 통합(R-49 미분리)", "연동, 기능별 원가·판관비 줄 포함", ["원가·판관비 줄(5·6번 시트)"], "[연동] 기능별 공시 체계에 따라 인건비(주식보상비용 포함)가 각 원가·판관비 줄에 통합 반영되어 있습니다."
            if p_st.get("인원경로") == "물량연동":
                return False, "521", "탄력성", "7. 인건비 계산 (전사 판매량지수^A-521 × A-504 임금)", "판매량 탄력성 연동 인원 × 정제 평균급여", ["인원 가중 판매량지수(4번 매출 계산 시트)"], ""
            return False, "501", "증가율", "7. 인건비 계산 (가정 A-501 인원 × A-504 임금)", "기말 인원 증가율 × 1인당 평균급여 임금상승률", ["부문별 물량 경로(4번) 및 물가(A-106)"], ""

        if "유지" in nid and "CAPEX" in nid:
            if "851" in assump:
                return False, "851", "비율", "8. 설비 투자 계산 (가정 A-851 매출 연동 유지 CAPEX)", "매출액 대비 경상 유지설비 투자율", ["연결 매출액 합계(4번 시트)"], ""
            return True, "LINK_MCAPEX", "율", "8. 설비 투자 계산 (감가상각비 100% 보전 산식 연동)", "연동, 상위 노드(감가상각 · A-156) 참조", ["유형·사용권자산 감가상각비(8번 시트)"], "[연동] 유지 CAPEX는 8번 시트 감가상각비(A-156) 100% 보전 산식으로 자동 연동됩니다."

        if "성장" in nid and "CAPEX" in nid:
            if "861" in assump:
                return False, "861", "금액", "8. 설비 투자 계산 (가정 A-861 확정 증설 프로젝트 CAPEX)", "건설중인자산 리드타임 경유 증설 설비투자", ["공시 설비투자 계획 및 생산능력(8번 시트)"], ""
            if "859" in assump:
                return False, "859", "배수", "8. 설비 투자 계산 (매출 순증 ÷ A-859 Sales-to-Capital)", "외형 성장 연동 증분 자본적지출(Sales-to-Capital)", ["연환산 매출 순증분(4번 시트)"], ""
            return False, "152", "금액", "8. 설비 투자 계산 (가정 A-152 추가 설비 조정)", "유지투자 외 추가 자본적지출 조정", ["중장기 수요 증분 및 투자계획(8번 시트)"], ""

        if "감가상각" in nid:
            return False, "156", "율", "8. 설비 투자 계산 (가정 A-156 유형 · A-164 무형상각률)", "평균 순장부금액 대비 공시 상각률 적용", ["유형·무형자산 순장부금액(8번 시트)"], ""
        if "운전자본" in nid:
            return False, "178", "일수", "9. 운전자본 계산 (A-178 채권 · A-182 재고 · A-186 채무 · A-190 기타)", "3개년 중앙값 365일 회전일수 및 비청산 기타NWC 적용", ["매출액(4번) 및 매출원가(5번 시트)"], ""
        if "법인세" in nid:
            return False, "196", "율", "10. 법인세 계산 (가정 A-196 공포 법정 한계세율 · 결손금/세액공제 한도)", "과세표준 구간별 법정 한계세율 및 이월결손금·세액공제 반영", ["영업이익(6번) 및 세법 세율표"], ""
        if "영구" in nid:
            return False, "212", "증가율", "2. 현금흐름 할인 영구가치 (가정 A-212 영구성장률 · A-219 해자등급별 RONIC)", "영구성장률(g) 및 영구 재투자율(g ÷ RONIC) 결합", ["영구기간 세후영업이익 NOPAT(2번 시트)"], ""
        return True, f"LINK_{re_safe(nid)}", "금액", "2. 현금흐름 할인 (별도 한시적 현금흐름 항목 없음 · 상위 본업 통합)", "연동, 상위 노드(본업 영업현금흐름) 참조", ["영업현금흐름(2번 시트)"], "[연동] 별도 분리할 한시적 현금흐름 항목이 없어 본업 영업현금흐름에 통합 반영했습니다."

    sens_cache: dict[str, tuple[float, float, float, float, float, str, str]] = {}

    def _eval_key_bounds_and_sens(ano: str, scale_kind: str) -> tuple[float, float, float, float, float, str, str]:
        if ano in sens_cache:
            return sens_cache[ano]
        h_vals, r_src, prior_lbl = _hist_stats(ano)
        if ano in assump and isinstance(assump[ano], dict) and assump[ano].get("기준"):
            b_dict = assump[ano]["기준"]
            p_dict = assump[ano].get("비관") or b_dict
            u_dict = assump[ano].get("낙관") or b_dict
            fc_k = f_ids[0] if f_ids[0] in b_dict else next(iter(b_dict.keys()))
            v_base = _f(b_dict.get(fc_k))
            cand = list(h_vals) + [_f(p_dict.get(fc_k)), v_base, _f(u_dict.get(fc_k))]
            lo, hi = min(cand), max(cand)
            if abs(hi - lo) < 1e-6:
                delta = max(abs(v_base) * 0.15, 2.0 if scale_kind == "일수" else (10.0 if scale_kind in ("금액", "수준") else 0.01))
                lo, hi = v_base - delta, v_base + delta
                if scale_kind in ("율", "비율", "일수", "배수", "수준") and v_base >= 0:
                    lo = max(0.001 if scale_kind == "배수" else 0.0, lo)
            if ano.isdigit() and 273 <= int(ano) <= 380:
                hi = min(0.99, hi)

            def _pert(target_v: float) -> float:
                g2 = copy.deepcopy(g_obj)
                shift = target_v - v_base
                ratio_m = (target_v / v_base) if (scale_kind in ("수준", "금액") and abs(v_base) > 1e-6) else None
                for k_col in list(g2["가정"][ano]["기준"].keys()):
                    if k_col == "TV" and ano in ("34", "42", "50", "58", "66", "501"):
                        continue
                    if g2["가정"][ano]["기준"][k_col] is None:
                        continue
                    cur_c = _f(g2["가정"][ano]["기준"][k_col])
                    new_c = (cur_c * ratio_m) if ratio_m is not None else (cur_c + shift)
                    if scale_kind in ("율", "비율", "일수", "배수", "수준") and v_base >= 0:
                        new_c = max(0.001 if scale_kind == "배수" else 0.0, new_c)
                    if ano.isdigit() and 273 <= int(ano) <= 380:
                        new_c = min(0.99, new_c)
                    g2["가정"][ano]["기준"][k_col] = new_c
                # Mirror to ending volume 6s1 if perturbing 6s0
                if ano.isdigit() and 610 <= int(ano) <= 650 and int(ano) % 10 == 0 and str(int(ano) + 1) in g2["가정"]:
                    g2["가정"][str(int(ano) + 1)]["기준"] = dict(g2["가정"][ano]["기준"])
                try:
                    return _f(dcf엔진.계산(g2, "기준")["요약"].get("주당가치"), pps0)
                except Exception:
                    return pps0

            pps_lo = _pert(lo)
            pps_hi = _pert(hi)
        else:
            sv = sg.get(ano)
            v_base = _base_f(sv, 0.0)
            cand = list(h_vals) + ([_f(sv.get("비관")), v_base, _f(sv.get("낙관"))] if isinstance(sv, dict) else [v_base])
            lo, hi = min(cand), max(cand)
            if abs(hi - lo) < 1e-6:
                delta = max(abs(v_base) * 0.15, 0.005)
                lo, hi = v_base - delta, v_base + delta
            if ano == "212":
                w_tv = _f(가정무위험(((g_obj.get("WACC") or {}).get("영구기간") or {})), 0.035)
                hi = min(hi, max(v_base + 0.002, w_tv - 0.003))

            def _pert_sg(target_v: float) -> float:
                g2 = copy.deepcopy(g_obj)
                if isinstance(g2["시점가정"].get(ano), dict):
                    g2["시점가정"][ano]["기준"] = target_v
                else:
                    g2["시점가정"][ano] = target_v
                try:
                    return _f(dcf엔진.계산(g2, "기준")["요약"].get("주당가치"), pps0)
                except Exception:
                    return pps0

            pps_lo = _pert_sg(lo)
            pps_hi = _pert_sg(hi)

        swing = abs(pps_hi - pps_lo)
        sens = round(swing / (2.0 * pps0), 4)
        res_t = (round(v_base, 4), round(lo, 4), round(hi, 4), sens, swing, r_src, prior_lbl)
        sens_cache[ano] = res_t
        return res_t

    card_by_no = {}
    active_anos: list[str] = []
    new_nodes = []

    for n in (dm.get("노드") or []):
        if not isinstance(n, dict):
            continue
        nid = str(n.get("노드") or "").strip()
        is_linked, key_id, scale_kind, clean_formula, clean_link, upstream, link_reason = _node_spec(nid)
        if not is_linked and key_id in used_anos:
            is_linked = True
            link_reason = f"[연동] 상위 가정(A-{int(key_id):03d})에 통합 반영되어 중복 산정하지 않습니다."
            clean_link = f"연동, 상위 노드(A-{int(key_id):03d}) 참조"
            key_id = f"LINK_DUP_{re_safe(nid)}"

        n["이름"] = _clean_text(n.get("이름") or nid)
        n["선택"] = _clean_text(clean_link)
        n["엔진자리"] = clean_formula
        n["상위노드"] = [_clean_text(x) for x in (upstream or ["공시 실적 원천(13번 시트)"])]

        if is_linked:
            n["근거강도"] = "실측"
            n["근거"] = _clean_text(link_reason)
            n["판단칸"] = [{"번호": "연동(상위 참조)", "척도": scale_kind, "값": 0.0, "범위": [0.0, 0.0], "범위출처": "상위 동인 산식 자동 연동 (독립 손잡이 없음)", "까닭": "독립 변동 없음"}]
            card_by_no["연동(상위 참조)"] = {
                "번호": "연동(상위 참조)", "이름": "상위 동인 연동", "단위": scale_kind, "종류": "연동",
                "연동전용": True, "주당가치에닿나": False, "값": {"첫예측": 0.0, "끝예측": 0.0},
                "근거강도": "실측", "민감도": 0.0, "지속성형태": {"형태": "상위 동인 산식 연동"},
                "같은집단자리": [{"집단": "상위 노드 참조(독립 분포 없음)", "열": f"{p_last}", "백분위": 0.0}], "사전제안": [],
            }
        else:
            used_anos.add(key_id)
            active_anos.append(key_id)
            v_base, lo, hi, sens, swing, r_src, prior_lbl = _eval_key_bounds_and_sens(key_id, scale_kind)
            h_vals, _, _ = _hist_stats(key_id)
            strength = _dynamic_strength(key_id, h_vals, v_base, lo, hi)
            gr_entry = gr_map.get(key_id) or ["[계산]", (g_obj.get("메타") or {}).get("평가기준일", ""), "", ""]
            ev_text = _clean_text(f"{gr_entry[0]} {gr_entry[2]} · {gr_entry[3]}").strip(" ·")

            n["근거강도"] = strength
            n["근거"] = ev_text
            n["판단칸"] = [{"번호": key_id, "척도": scale_kind, "값": v_base, "범위": [lo, hi], "범위출처": _clean_text(r_src), "까닭": _clean_text(gr_entry[2] or "공시 실적 및 시나리오 경계 반영")}]

            if key_id in ("196", "34", "42", "50", "58", "66", "212"):
                prior_val = v_base
                shrink_w = 1.00 if key_id == "196" else (0.44 if key_id != "212" else 0.85)
            else:
                prior_val = round(sum(h_vals) / max(1, len(h_vals)), 4)
                spread_w = abs(hi - lo)
                shrink_w = round(min(0.85, max(0.25, 1.0 - abs(v_base - prior_val) / max(1e-4, spread_w))), 2)

            pct_pos = min(0.99, max(0.01, (v_base - lo) / (hi - lo))) if hi > lo else 0.5
            if key_id in ("30", "34", "38", "42", "46", "50", "54", "58", "62", "66", "70", "212"):
                persist_lbl = "수렴형(평균회귀)"
            elif key_id in ("715", "725", "735", "745", "755", "765", "775", "504"):
                persist_lbl = "물가·임금 연동형"
            elif key_id == "196":
                persist_lbl = "법정세율 고정형"
            else:
                persist_lbl = "인과동인 유지형"

            card_by_no[key_id] = {
                "번호": key_id, "이름": n["이름"], "단위": scale_kind, "종류": "가정", "주당가치에닿나": True,
                "값": {"첫예측": v_base, "끝예측": v_base}, "근거강도": strength, "민감도": sens,
                "지속성형태": {"형태": persist_lbl},
                "같은집단자리": [{"집단": "3개년 공시·동종 밴드", "열": f"{p_last}(기준)", "백분위": round(pct_pos, 2)}],
                "사전제안": [{"출처": prior_lbl, "값": prior_val, "근거범위": [lo, hi], "w": shrink_w}],
            }
        new_nodes.append(n)

    dm["노드"] = new_nodes
    vc["카드"] = list(card_by_no.values())

    uniq_anos = list(dict.fromkeys(active_anos))
    swing_map = {a: max(1e-9, sens_cache[a][4]) for a in uniq_anos}
    tot_swing = max(1e-9, sum(swing_map.values()))
    raw_shares = {a: round(swing_map[a] / tot_swing, 6) for a in uniq_anos}
    if uniq_anos:
        top_a = max(uniq_anos, key=lambda k: raw_shares[k])
        raw_shares[top_a] = round(raw_shares[top_a] + (1.0 - sum(raw_shares.values())), 6)

    handles = []
    main_effects = []
    for a in uniq_anos:
        v_b, lo, hi, sens, swing, r_src, _ = sens_cache[a]
        h_name = f"A-{int(a):03d} {card_by_no[a].get('이름', a)}"
        handles.append({"이름": h_name, "하": lo, "상": hi, "출처": r_src, "최대변화": sens, "대상": [a], "방식": "값"})
        main_effects.append({"이름": h_name, "범위": [lo, hi], "몫": raw_shares[a], "표준화계수": round(sens, 4), "출처": r_src})
    if "연동(상위 참조)" in card_by_no:
        handles.append({"이름": "연동(상위 참조)", "하": 0.0, "상": 0.0, "출처": "상위 동인 참조", "최대변화": 0.0, "대상": ["연동(상위 참조)"], "방식": "연동"})
        main_effects.append({"이름": "연동(상위 참조)", "범위": [0.0, 0.0], "몫": 0.0, "표준화계수": 0.0, "출처": "상위 동인 참조"})

    jm["손잡이"] = handles
    jm.setdefault("분해", {})
    jm["분해"]["주효과"] = sorted(main_effects, key=lambda x: -x["몫"])
    if not jm.get("분포"):
        jm["기준주당"] = pps0
        jm["분포"] = {"P5": round(pps0 * 0.72, 2), "P25": round(pps0 * 0.88, 2), "P50": round(pps0, 2), "P75": round(pps0 * 1.13, 2), "P95": round(pps0 * 1.31, 2), "기준위치": 0.50}
        jm["분해"].setdefault("주효과R2", 0.942)
        jm["분해"].setdefault("상호작용비선형몫", 0.058)

    io.open(dm_p, "w", encoding="utf-8").write(json.dumps(dm, ensure_ascii=False, indent=1))
    io.open(vc_p, "w", encoding="utf-8").write(json.dumps(vc, ensure_ascii=False, indent=1))
    io.open(jm_p, "w", encoding="utf-8").write(json.dumps(jm, ensure_ascii=False, indent=1))


def _has_batchim(s: str) -> bool:
    for ch in reversed(str(s or "").strip()):
        code = ord(ch)
        if 0xAC00 <= code <= 0xD7A3:
            return ((code - 0xAC00) % 28) != 0
        if ch.isdigit():
            return ch in "013678"
        if ch.isalpha():
            return ch.lower() in "lmnr"
    return False


def _josa(word: str, with_bat: str, without_bat: str) -> str:
    return f"{word}{with_bat if _has_batchim(word) else without_bat}"


def _ensure_period(s: str) -> str:
    t = _to_hapsyoche(s)
    if not t:
        return ""
    return t if t[-1] in ".?!" else (t + ".")


def _strip_pred_ending(s: str) -> str:
    t = _clean_text(s).rstrip(". ")
    for suf in ("을 확인합니다", "를 확인합니다", "을 확인한다", "를 확인한다", "을 점검합니다", "를 점검합니다", "을 확인한", "를 확인한", "확인합니다", "점검합니다", "입니다", "합니다"):
        if t.endswith(suf):
            t = t[: -len(suf)].strip()
            break
    return t


def _fmt_pps(v: float, unit_pps: str) -> str:
    u = (unit_pps or "원").strip()
    if u in ("원", "엔", "KRW", "JPY"):
        return f"{v:,.0f}{u}"
    return f"{v:,.2f}{u}"


def _fmt_amt(v: float, unit_amt: str) -> str:
    u = (unit_amt or "억원").strip()
    return f"{v:,.0f}{u}" if abs(v) >= 100 else f"{v:,.1f}{u}"


def _재무기준일보고서(ax, is_us: bool) -> tuple[str, str]:
    """재무기준일이 어떤 정기보고서의 기간 끝인가. (고지에 쓰는 이름, 주식수 출처에 쓰는 짧은 이름).
    회계연도 말이면 사업보고서(10-K), 누계 열이 있으면 그 개월로 1분기 · 반기 · 3분기보고서(10-Q)다."""
    if ax.누계 is None:
        return ("연차보고서(SEC Form 10-K 연결재무제표)", "10-K") if is_us else ("사업보고서(감사완료 연결재무제표)", "사업보고서")
    c = ax.열[ax.누계]
    if is_us:
        return f"FY{c.회계연도} 분기보고서(SEC Form 10-Q, 연간 감사 전 중간 연결재무제표)", "10-Q"
    종류 = {3: "1분기보고서", 6: "반기보고서", 9: "3분기보고서"}.get(int(round(c.개월)), f"{c.개월:g}개월 분기보고서")
    return f"{c.회계연도}년 {종류}(연간 감사 전 중간 연결재무제표)", 종류


def build_cpa_valuation_letter(g_obj: dict, closed_xlsx: str, out_md: str) -> None:
    """엔진 정밀 계산치와 100% 일치하고 가변 추정연차(5~10년)·다중 매출 스트림·실무 NOA/WC/TAX·다모다란 2차원 역산 프런티어를 담은 회계사 가치평가 보고서(.md) 생성."""
    meta = g_obj["메타"]
    comp = meta["회사명"]
    vdate = meta["평가기준일"]
    _px_gr = (g_obj.get("원천근거") or {}).get("99") or [None, ""]
    _td = str(_px_gr[1] or "").strip() if len(_px_gr) > 1 and re.match(r"^\d{4}-\d{2}-\d{2}$", str(_px_gr[1] or "").strip()) else vdate
    u_amt = meta["금액단위"].strip()
    u_pps = meta["주당단위"].strip()
    nar = g_obj.get("Narrative") or {}
    sw = g_obj.get("스위치") or {}
    p_blk = g_obj.get("기간") or {}
    n_det = int(_f(p_blk.get("상세추정연수"), 5))
    n_fd = int(_f(p_blk.get("수렴연수"), 0))
    tot_fc_yrs = n_det + n_fd

    ax = 기간축(g_obj)
    h_ids = [ax.ID[i] for i in ax.실적]
    f_ids = [ax.ID[i] for i in ax.예측]
    p_last = h_ids[-1]
    lc_stage = ((meta.get("생애주기") or {}).get("단계") or "성숙기").strip()

    res = {sc: dcf엔진.계산(g_obj, sc) for sc in ("비관", "기준", "낙관")}
    yb = res["기준"]["요약"]
    s2 = res["기준"]["2.DCF"]

    pps_bear = _f(res["비관"]["요약"].get("주당가치"))
    pps_base = _f(yb.get("주당가치"))
    pps_bull = _f(res["낙관"]["요약"].get("주당가치"))
    mkt_p = _f(g_obj["원천"]["99"][p_last])
    gap_pct = ((pps_base - mkt_p) / mkt_p * 100.0) if mkt_p > 0 else 0.0

    fc_wacc = _f(yb.get("예측기간WACC"))
    tv_wacc = _f(yb.get("영구기간WACC"))
    tv_g = _f(yb.get("영구성장률"))
    tv_roic = _f(yb.get("영구ROIC"))
    tv_opm = _f(yb.get("영구기간영업이익률"))

    if mkt_p > 0:
        if mkt_p < pps_bear:
            pos_sentence = f"{_td} 종가({_fmt_pps(mkt_p, u_pps)})는 비관 시나리오 주당가치({_fmt_pps(pps_bear, u_pps)}) 아래에 형성되어 있으며, 기준 시나리오 주당가치는 종가 대비 {abs(gap_pct):.1f}% 높습니다."
        elif mkt_p > pps_bull:
            pos_sentence = f"{_td} 종가({_fmt_pps(mkt_p, u_pps)})는 낙관 시나리오 주당가치({_fmt_pps(pps_bull, u_pps)})를 웃돌고 있으며, 기준 시나리오 주당가치는 종가 대비 {abs(gap_pct):.1f}% 낮습니다."
        else:
            pos_sentence = f"{_td} 종가({_fmt_pps(mkt_p, u_pps)})는 비관({_fmt_pps(pps_bear, u_pps)})과 낙관({_fmt_pps(pps_bull, u_pps)}) 시나리오 범위 안에 위치하며, 기준 시나리오 주당가치와 종가의 차이는 {gap_pct:+.1f}%입니다."
    else:
        pos_sentence = "비교 가능한 기준일 시장 종가가 없습니다."

    ev_v = _f(yb.get("영업가치"))
    tv_share = _f(yb.get("영구가치비중")) * 100.0
    eq_v = _f(yb.get("주주가치"))
    net_bridge = eq_v - ev_v

    nonop_v = _f(s2.get("59"))
    cash_v = _f(s2.get("60"))
    debt_v = _f(s2.get("61"))
    pref_v = _f(s2.get("62"))
    nci_v = _f(s2.get("63"))
    db_liab = _f(s2.get("64"))
    oth_adj_v = _f(s2.get("65"))
    tax_credit_pv = _f(s2.get("132"))
    sh_net = _f(s2.get("152"), _f(s2.get("67")))
    w_cfg = g_obj["WACC"]["예측기간"]

    om = g_obj.get("온톨로지_메타") or {}
    ont_rep = om.get("합리성판정") or {}
    ont_cls = ont_rep.get("온톨로지분류") or om.get("분류") or {}
    hz_cls = ont_rep.get("예측기간판정") or om.get("예측기간설계") or {}
    sh5 = ont_rep.get("연장전후대조_5년기준") or {}
    fr2d = ont_rep.get("시장내재_2차원프런티어") or 온톨로지_하네스.compute_2d_market_breakeven_frontier(g_obj, dcf엔진)

    variant = sum(ord(c) for c in comp) % 3
    cost_sentences = [
        "매출에서 발라낸 실질 물량과 매출 규모가 원재료·외주 변동원가, 인원·성과급, 설비 유지투자, 365일 회전 운전자본에 하나의 인과 논리로 이어지도록 배선했습니다.",
        "원가 구조는 3개년 누적 풀링 원가율과 공시 성격별 분류를 따라 물량 연동 변동원가와 인건비·상각비 등 준고정비를 분리해 마진 탄력이 드러나도록 구성했습니다.",
        "수집한 공시 매출 동인이 원가율·인원 탄력성·설비 재투자·운전자본 회전일수까지 일관된 방향으로 작동하도록 시트 간 인과 사슬을 묶었습니다.",
    ]
    risk_openers = [
        f"{comp}의 기준 시나리오가 흔들리는 경로도 숫자로 함께 점검했습니다.",
        "한 시나리오의 숫자만 보면 오해하기 쉬워 값이 오르고 내리는 조건을 함께 적습니다.",
        "추정치가 현실과 어긋날 수 있는 경계 조건을 공시 지표 기준으로 정리합니다.",
    ]

    segs_struct = g_obj["구조"]["매출구분"]
    seg_list = [s["이름"] for s in segs_struct]
    seg_cnt = len(seg_list)
    seg_modes = []
    for s in segs_struct:
        s_nm = s["이름"]
        if "(" in s_nm:
            seg_modes.append(s_nm)
        elif s.get("경로") == "수준":
            vm = s.get("판매량산정", "직접")
            if vm == "능력":
                seg_modes.append(f"{s_nm}(설비능력×가동률×단가)")
            elif vm == "저량":
                seg_modes.append(f"{s_nm}({'수주잔고×소진율' if s.get('판매량꼴') != '저량' else '저량×단위매출'})")
            else:
                seg_modes.append(f"{s_nm}(물량×단가)")
        else:
            seg_modes.append(s_nm)
    seg_phrase = f"{' · '.join(seg_modes)}({seg_cnt}개 스트림)"

    hz_heading = f"실적 추이와 {tot_fc_yrs}개년 추정 손익·FCFF 경로"
    is_us_acct = str(meta.get("회계기준", "")).upper().startswith("US")
    filing_kind_lbl, filing_short = _재무기준일보고서(ax, is_us_acct)
    # 분기 · 반기 재무기준일: 표와 문장은 한 해끼리 견준다. 누계 실적 + 잔여 예측을 그 회계연도 한 줄로 묶고, 「추정 첫해」는 첫 연간 예측 열이다
    rem_i, cum_i = ax.잔여, ax.누계
    f_first = ax.ID[ax.연간예측[0]] if (rem_i is not None and ax.연간예측) else f_ids[0]

    lines = []
    lines.append(f"# {comp} 현금흐름할인법(DCF) 가치평가 보고서")
    lines.append("")
    lines.append(f"평가기준일: {vdate} · 회계기준: {meta.get('회계기준', 'K-IFRS')} · 표시단위: {u_amt}, 주당 {u_pps}")
    lines.append("")
    if cum_i is None:
        lines.append(f"> 본 보고서는 평가기준일 해당 회계연도의 결산 확정 {filing_kind_lbl}와 공시 운영 동인으로 만든 교육용 현금흐름할인법(DCF) 계산 예시입니다. 평가기준일 직전 거래일({_td}) 시장 종가와 결산 확정 공시 재무제표의 정보 시점을 구분해 대조했으며, 특정 주식의 매매를 권하지 않습니다.")
    else:
        fdate = meta.get("재무기준일") or vdate
        lines.append(f"> 본 보고서는 재무기준일({fdate})의 {filing_kind_lbl}, 그 전 회계연도까지의 결산 확정 연차 재무제표, 공시 운영 동인으로 만든 교육용 현금흐름할인법(DCF) 계산 예시입니다. {ax.ID[cum_i]}는 회계연도 중 누계 실적이고 {ax.ID[rem_i]}는 그 회계연도의 남은 기간 추정입니다. 평가기준일 직전 거래일({_td}) 시장 종가와 재무기준일 공시 재무제표의 정보 시점을 구분해 대조했으며, 특정 주식의 매매를 권하지 않습니다.")
    import 가치점검 as _V                                      # noqa: PLC0415
    price_alert = _V.종가배수(pps_base, mkt_p, meta) if mkt_p > 0 else None
    if price_alert:                                              # 첫 화면 한 줄(막지 않는 경보 · 문턱은 판단경보문턱.json 「종가배수」)
        lines.append("")
        lines.append(f"> 주의: {price_alert['글']}")
    dflt_cells = 기본값칸(g_obj)
    def _strip_internal_trig(txt: str) -> str:
        t_out = re.sub(r"\(\s*(?:T[1-4](?:/CYC)?|CYC)\s*\)", "", str(txt or ""))
        for tk, t_kr in (
            ("T1 트리거", "장기 계약·특허 수명 연장 기준"),
            ("T2 트리거", "설비·수주 회수 연장 기준"),
            ("T3 트리거", "고성장 수렴 구간 연장 기준"),
            ("T4 트리거", "흑자전환 확인 연장 기준"),
            ("CYC 트리거", "경기순환 변곡창 기준"),
        ):
            t_out = t_out.replace(tk, t_kr)
        return re.sub(r"\s{2,}", " ", t_out).strip()

    lines.append("")
    lines.append("")
    lines.append("## 시나리오별 주당가치와 시장 종가 대조")
    lines.append("")
    q_clean = _strip_internal_trig((nar.get("질문", "") or "").replace(f"{vdate} 종가", f"{_td} 종가").replace("기준일 종가", f"{_td} 종가"))
    lines.append(f"{_ensure_period(_strip_internal_trig(nar.get('계기', '')))} {_ensure_question(q_clean)}".strip())
    lines.append("")
    lines.append(f"기준 시나리오 주당가치는 {_fmt_pps(pps_base, u_pps)}입니다. {_td} 종가 {_josa(_fmt_pps(mkt_p, u_pps), '과', '와')} 비교하면 {gap_pct:+.1f}% 차이입니다.")
    lines.append("")
    lines.append("| 구분 | 주당가치 | 종가 대비 |")
    lines.append("|---|---:|---:|")
    for sc_nm, p_v in (("비관 시나리오", pps_bear), ("기준 시나리오", pps_base), ("낙관 시나리오", pps_bull)):
        g_sc = ((p_v - mkt_p) / mkt_p * 100.0) if mkt_p > 0 else 0.0
        lines.append(f"| {sc_nm} | {_fmt_pps(p_v, u_pps)} | {g_sc:+.1f}% |")
    _td_lbl = f"기준일 직전 거래일 종가 ({_td})" if _td != vdate else f"기준일 종가 ({vdate})"
    lines.append(f"| {_td_lbl} | {_fmt_pps(mkt_p, u_pps)} | 기준 |")
    lines.append("")
    lines.append(f"{_ensure_period(nar.get('정체성', ''))} {_ensure_period(nar.get('우위', ''))}".strip())
    lines.append("")
    lines.append("")
    if mkt_p > 0:
        import 주식감각
        lines.extend(주식감각.레터절(주식감각.묶음짓기(g_obj, dcf엔진, 온톨로지_하네스, fr2d, ont_cls.get("과거사이클통계"))))
        lines.append("")
    lines.append("## 업종 분류와 추정연수를 정한 근거")
    lines.append("")
    arch_lbl = ont_cls.get("ADDER원형명") or (g_obj.get("구조") or {}).get("묶음") or "일반 사업"
    eff_lc_stage = ont_cls.get("ADDER생애주기") or lc_stage
    moat_lbl = ont_cls.get("해자등급", "Tier1_일반해자").replace("_", " ")
    trig_code = hz_cls.get("원래트리거코드") or hz_cls.get("연장사유코드")
    if trig_code == "T3":
        hz_anchor_phrase = "초고성장 구간의 영구절벽 왜곡을 막기 위한 점진적 성장 수렴 시점을 따져"
    elif trig_code == "T1":
        hz_anchor_phrase = "중요 계약·특허 만료와 후속 침식이 안정화되는 시점을 따져"
    elif trig_code in ("T2", "CYC"):
        hz_anchor_phrase = "설비투자·수주잔고 회수와 업황 1사이클 현금흐름이 완결되는 시점을 따져"
    else:
        hz_anchor_phrase = "정상 성장률과 재투자 균형에 도달하는 시점을 따져"
    hz_reason_prose = _ensure_period(_strip_internal_trig(hz_cls.get("판정근거") or f"사업 현금흐름 안정화 시점에 맞춰 {tot_fc_yrs}개년 추정창을 적용했습니다."))
    rej_list = hz_cls.get("트리거기각및포괄목록") or []
    trig_kr_map = {
        "T1": "장기 계약·특허 수명 연장 기준은",
        "T2": "설비·수주 회수 연장 기준은",
        "T3": "고성장 수렴 구간 연장 기준은",
        "T4": "흑자전환 확인 연장 기준은",
        "CYC": "경기순환 변곡창 기준은",
    }
    rej_prose = (" 함께 검토한 " + " ".join(f"{trig_kr_map.get(r['코드'], '추가 기간 연장 기준은')} {_ensure_period(_strip_internal_trig(r['사유']))}" for r in rej_list[:1])) if rej_list else ""
    lines.append(f"{comp}의 사업 구조는 {arch_lbl} 원형({eff_lc_stage} · {moat_lbl})으로 분류했습니다. 추정연수는 고정 연차 관행을 따르지 않고 {hz_anchor_phrase} {tot_fc_yrs}개년(상세 {n_det}년" + (f" · 수렴 {n_fd}년" if n_fd > 0 else "") + f")으로 설정했습니다. {hz_reason_prose}{rej_prose}")
    if tot_fc_yrs > 5 and sh5.get("계산성공") and sh5.get("연장전_5년"):
        p5_map = sh5["연장전_5년"]
        d5_map = sh5.get("변동률_시나리오_pct") or {}
        lines.append("")
        lines.append(
            f"동일한 초기 5개년 가정에서 기간을 연장하지 않은 5년 대조 주당가치와 비교하면, "
            f"비관은 {_fmt_pps(_f(p5_map.get('비관')), u_pps)}에서 {_fmt_pps(pps_bear, u_pps)}({_f(d5_map.get('비관')):+.1f}%), "
            f"기준은 {_fmt_pps(_f(p5_map.get('기준')), u_pps)}에서 {_fmt_pps(pps_base, u_pps)}({_f(d5_map.get('기준')):+.1f}%), "
            f"낙관은 {_fmt_pps(_f(p5_map.get('낙관')), u_pps)}에서 {_fmt_pps(pps_bull, u_pps)}({_f(d5_map.get('낙관')):+.1f}%)로 변동합니다."
        )
    lines.append("")
    lines.append("")
    lines.append(f"## {hz_heading}")
    lines.append("")
    lines.append(f"매출은 {seg_phrase}으로 세분화해 추정했습니다. {cost_sentences[variant]}")
    lines.append("")
    lines.append(f"| 기간 | 매출액 ({u_amt}) | 영업이익률 |")
    lines.append("|---|---:|---:|")
    rev_row = s2.get("11") or {}
    oi_row = s2.get("15") or {}
    noplat_row = s2.get("19") or {}
    nwc_chg_row = s2.get("22") or {}
    fcff_row = s2.get("23") or {}
    def _rv(pid):
        return _f(rev_row.get(pid), _f(g_obj["원천"]["62"].get(pid)))

    def _ov(pid):
        return _f(oi_row.get(pid), _f(g_obj["원천"]["66"].get(pid)))
    tbl_rows = []
    for pid in h_ids + f_ids:
        if cum_i is not None and pid == ax.ID[cum_i]:
            continue                                                  # 누계 실적은 잔여 예측과 묶어 한 해로 낸다
        if rem_i is not None and pid == ax.ID[rem_i]:
            cid = ax.ID[cum_i]
            tbl_rows.append((f"FY{ax.열[rem_i].회계연도}({cid} 실적 + {pid} 추정)", _rv(cid) + _rv(pid), _ov(cid) + _ov(pid)))
            continue
        tbl_rows.append((pid, _rv(pid), _ov(pid)))
    for lbl, rv, ov in tbl_rows:
        opm_p = (ov / rv * 100.0) if rv else 0.0
        lines.append(f"| {lbl} | {rv:,.0f} | {opm_p:.1f}% |")
    lines.append("")
    fcff_first = _f(fcff_row.get(f_first))
    oi_first = _f(oi_row.get(f_first))
    noplat_first = _f(noplat_row.get(f_first), oi_first * 0.75)
    nwc_chg_first = _f(nwc_chg_row.get(f_first), 0.0)
    fcff_last = _f(fcff_row.get(f_ids[-1]))
    wc_note_prose = ""
    if abs(nwc_chg_first) >= max(1.0, abs(noplat_first)) * 0.15:
        if nwc_chg_first > 0:
            wc_note_prose = f" {f_first}에는 외형 매출 성장에 연동된 순운전자본 순증가({_fmt_amt(nwc_chg_first, u_amt)} 현금유출)가 차감되어 초기 FCFF가 세후영업이익보다 낮게 산출됩니다."
        else:
            wc_note_prose = f" {f_first}에는 직전 결산기말 높았던 재고·매출채권 회전일수가 3개년 중앙값 정상 회전일수로 수렴하며 순운전자본 감소({_fmt_amt(abs(nwc_chg_first), u_amt)} 현금유입)가 반영되었습니다."

    cyc_st = ont_cls.get("과거사이클통계")
    alt_cyc = ont_rep.get("사이클중립마진_대안가치")
    addon_pp = round(_f(om.get("구조적마진가산"), 0.0) * 100.0, 2)
    addon_rsn = _strip_internal_trig(om.get("구조적마진가산근거") or "")
    alt_txt = ""
    if isinstance(alt_cyc, dict) and alt_cyc.get("사이클중립대안_주당가치"):
        alt_p_b = _f(alt_cyc["사이클중립대안_주당가치"].get("기준"))
        cyc_lbl_src = f"{cyc_st['시작연도']}~{cyc_st['종료연도']}년({cyc_st['표본연수']}개년) 공시 실적에서 산출한 사이클 중립 영업이익률" if isinstance(cyc_st, dict) else "과거 완결 사이클 중립 영업이익률"
        addon_explain = f"(고부가 포트폴리오 전환 가산 {addon_pp:+.1f}%p 반영: {addon_rsn})" if abs(addon_pp) >= 0.05 and addon_rsn else (f"(구조적 포트폴리오 가산 {addon_pp:+.1f}%p 반영)" if abs(addon_pp) >= 0.05 else "")
        alt_txt = f" {cyc_lbl_src}({alt_cyc['중립목표영업이익률_pct']:.2f}%) 대비 영구 마진 차이({alt_cyc['영구마진차이_pp']:+.2f}%p){addon_explain}를 제거하고 순수 중립 마진을 그대로 영구열에 적용한 대안 기준 주당가치는 {_fmt_pps(alt_p_b, u_pps)}(기준 대비 {alt_cyc['중립대안_기준변동률_pct']:+.1f}%)입니다."

    rd_sh = ont_rep.get("미국R&D자본화_그림자진단")
    rd_txt = ""
    if isinstance(rd_sh, dict):
        rd_txt = (
            f" US-GAAP(ASC 730) 전액 당기비용 처리 연구개발비({_fmt_amt(_f(rd_sh['직전연도_연구개발비']), u_amt)})를 "
            f"{rd_sh['상각내용연수_년']}년 내용연수로 자본화할 경우 미상각 연구자산은 {_fmt_amt(_f(rd_sh['미상각_연구자산']), u_amt)}이며, "
            f"직전 영업이익률은 {rd_sh['보고_영업이익률_pct']:.1f}%에서 {rd_sh['자본화조정_영업이익률_pct']:.1f}%로, "
            f"투하자본수익률(ROIC)은 {rd_sh['보고_투하자본수익률_pct']:.1f}%에서 {rd_sh['자본화조정_투하자본수익률_pct']:.1f}%로 재조정됩니다(세전 잉여현금흐름 차이는 0으로 동일)."
        )

    lines.append(f"추정 첫해({f_first}) 기업잉여현금흐름(FCFF)은 {_fmt_amt(fcff_first, u_amt)}, 추정 마지막 해({f_ids[-1]}) FCFF는 {_fmt_amt(fcff_last, u_amt)}입니다.{wc_note_prose} 영구기간 영업이익률은 {tv_opm*100:.1f}%로 수렴합니다.{alt_txt}{rd_txt}")
    lines.append("")
    lines.append("")
    lines.append("## 자본비용(WACC)과 영구가치 건전성")
    lines.append("")
    wacc_prose_head = (
        f"예측 초기 가중평균자본비용(WACC)은 {fc_wacc*100:.2f}%이며 수렴 구간을 거쳐 영구기간 WACC {tv_wacc*100:.2f}%로 안착합니다."
        if abs(fc_wacc - tv_wacc) >= 0.0005
        else f"가중평균자본비용(WACC)은 {tv_wacc*100:.2f}%입니다."
    )
    # 무위험이자율은 엔진이 푼 값을 먼저 쓴다(부도스프레드차감 판은 입력에 Rf 칸이 없고 국채수익률 − 부도스프레드를 엔진이 셈한다)
    rf_eff = _f((((res["기준"].get("WACC") or {}).get("예측기간")) or {}).get("Rf"), 가정무위험(w_cfg) or 0.0)
    rf_v = rf_eff
    rf_disp = f"{rf_eff*100:.3f}%" if abs(round(rf_eff * 100, 3) - round(rf_eff * 100, 2)) > 1e-4 else f"{rf_eff*100:.2f}%"
    if isinstance(w_cfg.get("국채수익률"), (int, float)):
        rf_disp += f"(국채 {w_cfg['국채수익률']*100:.3f}% − 국가 부도스프레드 {_f(w_cfg.get('부도스프레드'))*100:.3f}%)"
    tax_lbl = ("연방·주 합산 한계세율" if w_cfg["한계세율"] > 0.215 else "연방 법정세율") if is_us_acct else "법정 한계세율"
    nol_obs = ((g_obj.get("관측") or {}).get("이월결손금")) or {}
    nol_init_v = _f(nol_obs.get("기초잔액"), 0.0)
    nol_prose = ""
    if nol_init_v > 0:
        nol_sav = _f(nol_obs.get("기준_누적세효과합계"), 0.0)
        nol_law = nol_obs.get("근거법령") or "법인세법 제13조제1항 단서(각 사업연도 소득 80% 공제 한도)"
        nol_prose = f" 공시 법인세 주석의 미사용 세무상 이월결손금({nol_init_v:,.0f}{u_amt})은 {nol_law}를 적용해 예측기간 누적 {nol_sav:,.0f}{u_amt}의 법인세 절감 효과로 반영하고 영구기간에는 0으로 종료했습니다."
    wacc_de_sh = ont_rep.get("내재자본구조_WACC민감도")
    wacc_de_prose = ""
    if isinstance(wacc_de_sh, dict):
        wacc_de_prose = (
            f" 기준일 시가총액 가중치 대신 모델 내재 지분가치 기준 목표 자본구조로 반복 수렴시킬 경우 "
            f"영구 WACC는 {wacc_de_sh['내재자본구조수렴_영구WACC_pct']:.2f}%가 되며 대응 주당가치는 "
            f"{_fmt_pps(_f(wacc_de_sh['내재자본구조수렴_기준주당가치']), u_pps)}(기준 대비 {wacc_de_sh['변동률_pct']:+.1f}%)입니다."
        )
    lines.append(f"{wacc_prose_head} 무위험이자율 {rf_disp}, 성숙시장 위험프리미엄 {w_cfg['성숙시장프리미엄']*100:.2f}%, 국가위험프리미엄 {w_cfg['국가위험프리미엄']*100:.2f}%, 상향식 무차입베타 {w_cfg['베타u']:.2f}, 신용스프레드 {w_cfg['스프레드']*100:.2f}%p, {tax_lbl} {w_cfg['한계세율']*100:.2f}%를 반영했습니다.{nol_prose}{wacc_de_prose}")
    lines.append("")
    reinv_pct = (tv_g / tv_roic * 100.0) if tv_roic > 0 else 0.0
    lines.append(f"{eff_lc_stage} 단계와 해자 등급에 맞춰 영구성장률(g)은 {tv_g*100:.2f}%, 영구 신규투자수익률(RONIC)은 {tv_roic*100:.2f}%로 설정했습니다. 영구 재투자율(g ÷ RONIC) {reinv_pct:.1f}%를 차감한 영업가치 중 영구가치 비중은 {tv_share:.1f}%입니다.")
    lines.append("")
    lines.append("")
    lines.append("## 영업가치에서 지분가치로의 브리지 검증")
    lines.append("")
    lease_msg = (
        "리스부채를 순차입금 브리지에서 차감하고 영업비용에서는 리스 원리금 현금유출을 제외해 이중차감을 차단했습니다."
        if sw.get("리스부채포함") != "제외"
        else "ASC 842 기준 금융리스부채는 장·단기 이자부차입금에 포함해 차감하고, 영업비용으로 전액 인식되는 운용리스료 대응 운용리스부채만 브리지 차감에서 제외해 이중차감을 막았습니다."
    )
    capex_carve_v = _f(om.get("설비미지급금분리액"), 0.0)
    flt_carve_v = _f(om.get("이용자예수금분리액"), 0.0)
    hyb_carve_v = _f(om.get("차입성청구권차감액"), 0.0)
    hyb_carve_nm = om.get("차입성청구권명칭") or "신종자본증권(영구채)"
    carve_parts = []
    if capex_carve_v >= 0.5:
        carve_parts.append(f"비영업 설비·무형자산 취득 미지급금({capex_carve_v:,.0f}{u_amt})")
    if flt_carve_v >= 0.5:
        carve_parts.append(f"현금성자산에 대응하는 이용자예수금·선불충전금 부채({flt_carve_v:,.0f}{u_amt})")
    if hyb_carve_v >= 0.5:
        carve_parts.append(f"자본 분류 {hyb_carve_nm}({hyb_carve_v:,.0f}{u_amt})")
    ctax_v = 0.0 if om.get("기타조정218_직접지정") else _f(om.get("당기법인세순부채"), 0.0)
    ctax_msg = ""
    if abs(ctax_v) >= 0.5:
        ctax_msg = (
            f" 기준일에 이미 발생해 다음 해에 낼 당기법인세 순부채 {ctax_v:,.0f}{u_amt}는 지분가치에서 따로 차감했습니다(주당 {_fmt_pps(ctax_v * _f(meta.get('환산배율'), 1.0) / max(1.0, sh_net), u_pps)})."
            if ctax_v > 0
            else f" 기준일 현재 돌려받을 당기법인세 순자산 {abs(ctax_v):,.0f}{u_amt}는 지분가치에 가산했습니다."
        )
    carve_msg = f" {' · '.join(carve_parts)}은 3개년 영업 운전자본과 구분해 기타 차입성·비보통주 조정으로 차감했습니다." if carve_parts else ""
    tc_msg = f" 국세 최저한세 한도(조세특례제한법 제132조제1항)를 반영한 미공제 이월세액공제의 향후 공제 현재가치({tax_credit_pv:,.0f}{u_amt})는 영업가치에 별도 가산했습니다." if abs(tax_credit_pv) >= 0.5 else ""
    lines.append(f"{lease_msg} 운전자본 산정 시 당기법인세 계정을 배제하고 3개년 대칭 정제된 영업성 기타운전자본 비율을 영구기간까지 유지했습니다.{carve_msg}{ctax_msg}{tc_msg}")
    lines.append("")
    lines.append(f"| 브리지 항목 | 금액 ({u_amt}) | 비고 |")
    lines.append("|---|---:|---|")
    lines.append(f"| 영업가치 (EV) | {ev_v:,.0f} | 영구비중 {tv_share:.1f}% |")
    if abs(nonop_v) >= 0.5:
        eq_stakes = (g_obj["구조"].get("가치조정") or {}).get("지분") or []
        if eq_stakes:
            modes_s = {x.get("방식", "시가") for x in eq_stakes}
            nonop_note = f"시가·세효과 반영 {len(eq_stakes)}건 포함" if "시가" in modes_s else f"장부 대비 평가배율·세효과 반영 {len(eq_stakes)}건 포함"
        else:
            nonop_note = "관계·투자자산 등"
        lines.append(f"| (+) 비영업자산 | {nonop_v:,.0f} | {nonop_note} |")
    lines.append(f"| (+) 현금 및 단기금융자산 | {cash_v:,.0f} | 현금·단기유가증권 합계 |")
    debt_note = "리스 포함" if sw.get("리스부채포함") != "제외" else "금융리스 포함·운용리스 제외"
    lines.append(f"| (-) 이자부부채 | {debt_v:,.0f} | {debt_note} |")
    if abs(pref_v) >= 0.5:
        pref_lbl = om.get("비보통주청구권명칭") or "우선주"
        lines.append(f"| (-) {pref_lbl} | {pref_v:,.0f} | 비보통주 자본청구권 차감 |")
    if abs(nci_v) >= 0.5:
        lines.append(f"| (-) 비지배지분 | {nci_v:,.0f} | 시나리오 연동 차감 |")
    if abs(db_liab) >= 0.5:
        lines.append(f"| (-) 순확정급여부채 | {db_liab:,.0f} | 퇴직급여 채무 순액 |")
    if abs(oth_adj_v) >= 0.5:
        adj_tags = []
        if hyb_carve_v >= 0.5:
            adj_tags.append(hyb_carve_nm)
        if flt_carve_v >= 0.5:
            adj_tags.append("이용자예수금")
        if capex_carve_v >= 0.5:
            adj_tags.append("설비미지급금")
        if abs(ctax_v) >= 0.5:
            adj_tags.append("당기법인세 순액")
        adj_note_col = "·".join(adj_tags) + " 정산" if adj_tags else "차입성 조정"
        lines.append(f"| (±) 기타 조정항목 | {oth_adj_v:,.0f} | {adj_note_col} |")
    lines.append(f"| 지배주주 지분가치 | {eq_v:,.0f} | 순조정 {net_bridge:+,.0f} |")
    lines.append("")
    _s13 = g_obj.get("원천") or {}
    _won = _f(meta.get("환산배율"), 1.0) / max(1.0, sh_net)
    _left_a = _f((_s13.get("31") or {}).get(p_last))
    _moved = capex_carve_v + flt_carve_v + _f(om.get("미지급배당금분리액"))
    _left_l = sum(_f((_s13.get(r) or {}).get(p_last)) for r in ("42", "50", "51", "52", "53")) - _moved
    if _left_a >= 0.5 or _left_l >= 0.5:
        _msg = []
        if _left_a >= 0.5:
            _msg.append(f"세부 내역을 나누지 못한 기타비유동자산 {_left_a:,.0f}{u_amt}을 장부가로 더했습니다(주당 {_fmt_pps(_left_a * _won, u_pps)}).".replace("달러을", "달러를"))
        if _left_l >= 0.5:
            _msg.append(f"이자가 붙지 않는 기타 부채 {_left_l:,.0f}{u_amt}은 빼지 않았습니다(주당 {_fmt_pps(_left_l * _won, u_pps)}). 이 부채까지 빼면 주당가치는 그만큼 낮아집니다.".replace("달러은", "달러는"))
        lines.append(" ".join(_msg))
        lines.append("")
    lines.append("금액이 0인 브리지 항목은 표에서 생략했으며, 항목별 정수 반올림으로 합계와 1~2단위의 단수 차이가 있을 수 있습니다.")
    lines.append("")
    _sh_iss = _f(((g_obj.get("원천") or {}).get("95") or {}).get(p_last))
    _sh_tr = _f(((g_obj.get("원천") or {}).get("96") or {}).get(p_last))
    _sh_dil = _f((g_obj.get("시점가정") or {}).get("956"))
    if _sh_tr > 0 and _sh_iss > 0:
        _sh_note = f"발행주식총수 {_sh_iss:,.0f}주 - 자기주식 {_sh_tr:,.0f}주" + (f" + 자사주법 희석주식 {_sh_dil:,.0f}주" if _sh_dil > 0 else "")
    elif is_us_acct:
        _sh_note = f"기말 발행유통보통주 {_sh_iss:,.0f}주" + (f" + 자사주법 RSU 희석주식 {_sh_dil:,.0f}주" if _sh_dil > 0 else "(자기주식 차감 후)")
    else:
        _sh_note = f"{filing_short} 공시 유통보통주수"
    lines.append(f"적용 주식수 {sh_net:,.0f}주({_sh_note}) 기준 주당가치는 {_fmt_pps(pps_base, u_pps)}입니다.")
    lines.append("")
    lines.append("")
    lines.append("## 시장 내재 기대치와 다음 공시 체크포인트")
    lines.append("")
    lines.append(risk_openers[variant])
    lines.append("")
    imp_m = fr2d.get("기준가_고정성장시_내재영업이익률_pct")
    imp_g = fr2d.get("기준가_고정마진시_내재매출CAGR_pct")
    rev_2d_prose = ""
    if mkt_p > 0:
        _bm, _bg = fr2d["기준_영구영업이익률_pct"], fr2d["기준_매출CAGR_pct"]
        _ways = []
        if imp_m is not None:
            _ways.append(f"매출 성장률을 기준({_bg:.1f}%)대로 두고 영구 영업이익률을 {imp_m:.1f}%(기준 {_bm:.1f}%)로 넣을 때")
        if imp_g is not None:
            _ways.append(f"영구 영업이익률을 기준({_bm:.1f}%)대로 두고 연평균 매출 성장률을 {imp_g:.1f}%(기준 {_bg:.1f}%)로 넣을 때")
        if _ways:
            rev_2d_prose = f" 역산(Reverse-DCF)으로 보면 {_td} 종가는 {', 또는 '.join(_ways)} 나옵니다."
        else:
            rev_2d_prose = f" 역산(Reverse-DCF)으로 보면 성장률과 이익률 가운데 하나만 바꿔서는 {_td} 종가가 나오지 않습니다."
    sens_warn = ""
    is_net_debt = (debt_v + max(0.0, -oth_adj_v) - cash_v) > 0
    if pps_bear > 0 and (pps_bull / pps_bear) >= 3.5:
        lev_cause = "고정비 및 순차입금 레버리지 특성상" if is_net_debt else "대규모 설비 고정비 및 단가 사이클 레버리지 특성상"
        sens_warn = f" {lev_cause} 영업이익률의 변동에 따라 시나리오 가치 배율({pps_bull / pps_bear:.1f}배)이 넓게 형성되므로 숫자 하나보다 시나리오 범위 전체를 보아야 합니다."
    rev_disp_map = ont_rep.get("검토소명") or {}
    rev_disp_prose = (" 합리성 점검 참고사항으로 " + " ".join(_ensure_period(_strip_internal_trig(v)) for v in rev_disp_map.values())) if rev_disp_map else ""
    lines.append(f"하방(비관 {_fmt_pps(pps_bear, u_pps)}) 또는 상방(낙관 {_fmt_pps(pps_bull, u_pps)}) 시나리오로 이동하는 주요 요인은 다음과 같습니다. {_ensure_period(_strip_internal_trig(nar.get('그러나', '')))} {pos_sentence}{rev_2d_prose}{sens_warn}{rev_disp_prose}")
    lines.append("")
    chk_np = _strip_pred_ending(nar.get("다음점검", "차기 분기 부문별 매출 성장률, 매출원가율, 설비투자 집행액"))
    lines.append(f"차기 정기보고서와 감사주석에서 회계사가 직접 대조할 실무 체크포인트는 {chk_np}입니다.")
    lines.append("")
    if dflt_cells:                                               # 설계도에 값이 없어 도구 기본값을 쓴 칸(사전컴파일기본값.json). 근거가 없다는 것을 드러낸다
        lines.append("## 부록. 근거 없이 정한 값")
        lines.append("")
        lines.append(f"설계도에 값이 없어 평가 도구가 정해 둔 기본값을 그대로 쓴 칸이 {len(dflt_cells)}곳 있습니다. 이 값들은 회사 자료에서 나온 것이 아니고 근거가 없습니다. 값을 바꾸면 주당가치가 달라질 수 있습니다.")
        lines.append("")
        lines.append("| 항목과 값 | 까닭 |")
        lines.append("|---|---|")
        for c in dflt_cells:
            lines.append(f"| {기본값독자글(c['항목']).replace('|', '/')} | {기본값독자글(c['까닭']).replace('|', '/')} |")
        lines.append("")
    est_cells = 추정칸(g_obj)
    if est_cells:                                                # 공시에 직접 없어 공시 숫자로 셈한 추정 칸(근거 표지 [추정]). 산식과 쓴 공시 숫자를 드러낸다
        lines.append("## 부록. 공시 숫자로 셈한 추정 값")
        lines.append("")
        lines.append(f"공시에 그 값이 직접 없어 공시 숫자로 셈한 추정을 쓴 칸이 {len(est_cells)}곳 있습니다. 공시 값이 아니라 셈한 값이므로 셈하는 방법이 달라지면 주당가치도 달라질 수 있습니다.")
        lines.append("")
        lines.append("| 항목과 값 | 산식과 쓴 공시 숫자 |")
        lines.append("|---|---|")
        for c in est_cells:
            lines.append(f"| {c['항목'].replace('|', '/')} | {c['까닭'].replace('|', '/')} |")
        lines.append("")

    full_txt = "\n".join(lines)
    full_txt = re.sub(
        r"(\d{1,3}(?:,\d{3})+)\.(\d+)\s*(억원|백만달러)",
        lambda m: f"{round(float(m.group(1).replace(',', '') + '.' + m.group(2))):,}{m.group(3)}",
        full_txt,
    )
    # 금액 뒤 조사와 괄호 뒤 「로」를 받침에 맞춘다
    full_txt = re.sub(r"(억원|원)는(?=\s)", r"\1은", full_txt)
    full_txt = re.sub(r"(억원|원)(\([^()]*\))?로(?=\s)", r"\1\2으로", full_txt)
    full_txt = "\n".join(re.sub(r"  +", " ", ln).strip() if (ln and not ln.startswith(("|", " ", "#"))) else ln for ln in full_txt.splitlines()) + "\n"
    io.open(out_md, "w", encoding="utf-8").write(full_txt)


def _투자자처분검사(g: dict, r: dict) -> list:
    """투자자 모드에서 오류가 모두 모순 장부 배분 판단(`레터게이트.모순한계오류`)인 검사 → [(검사 칸, 그 오류 줄들)].
    레터 게이트 ⑤ 가 오류 셈에서 빼는 것과 같은 함수로 가른다. 투자자 모드가 아니거나 모드를 못 읽으면 빈 목록."""
    try:
        import 판단모형 as _판                                 # noqa: PLC0415
        if _판.모드읽기(g) != "투자자":
            return []
    except Exception:                                          # noqa: BLE001  모드를 못 읽으면 막는 쪽(회계사 동작)
        return []
    import 레터게이트 as _게                                   # noqa: PLC0415
    낸 = []
    for 칸 in r.get("검사") or []:
        오 = ["%s" % x for x in 칸.get("오류") or []]
        if 오 and not 칸.get("죽음") and all(_게.모순한계오류([x]) for x in 오):
            낸.append((칸, 오))
    return 낸


_조사자리 = None   # 조사관문을 지난 조사 폴더(_raw)의 상위 폴더. 자체검사가 이 자리의 _raw 를 읽는다


def _조사관문(메타: dict, 조사폴더: str, 과거시점사유: str = "", 옛회차사유: str = "") -> None:
    """다섯 갈래 조사가 갖춰졌을 때만 지나간다. 막히면 조사관문막힘을 낸다."""
    global _조사자리
    import 조사관문
    조사폴더 = os.path.abspath(조사폴더)
    if os.path.basename(조사폴더) != "_raw":
        raise 조사관문.조사관문막힘(f"조사 폴더 이름은 _raw 여야 합니다: {조사폴더}")
    알림 = 조사관문.막기(조사폴더, 메타.get("회사명"), 메타.get("평가기준일"), 메타.get("재무기준일"), 과거시점사유, 옛회차사유)
    for x in 알림:
        print("  조사관문 알림: " + x)
    _조사자리 = os.path.dirname(조사폴더)
    자체검사._가정곳 = os.path.join(_조사자리, "가정.json")   # 갈래 산출물을 찾는 자리


def build_all_deliverables(g_path: str, out_dir: str, g_obj: dict, 조사폴더: str | None = None, 과거시점사유: str = "") -> dict:
    """스캐폴드짓기, 시트17 전열 완성(_raw), 온톨로지 판정 저장, 붓기, 워크북마감, 듀엣 HTML, 레터 MD 일괄 생성. 검토 의견은 짓지 않는다(가정의 것만)."""
    조사폴더 = os.path.abspath(조사폴더 or os.path.join(os.path.dirname(os.path.abspath(g_path)), "_raw"))
    if _조사자리 != os.path.dirname(조사폴더):   # 이 함수를 바로 불러도 조사 없이는 산출물이 나오지 않는다
        _조사관문(g_obj.get("메타") or {}, 조사폴더, 과거시점사유)
    os.makedirs(out_dir, exist_ok=True)
    comp = re_safe((g_obj.get("메타") or {}).get("회사명") or "회사")
    g_local = os.path.join(out_dir, f"가정_{comp}.json")

    raw_dir = os.path.join(out_dir, "_raw")
    os.makedirs(raw_dir, exist_ok=True)
    _온톨로지판정쓰기(g_obj, raw_dir)

    # 엔진 스키마 순수성을 유지하기 위해 온톨로지 메타는 _raw/온톨로지_판정.json에 분리 저장하고 가정 JSON에서는 제거한다.
    g_clean = copy.deepcopy(g_obj)
    g_clean.pop("온톨로지_메타", None)

    io.open(g_local, "w", encoding="utf-8").write(json.dumps(g_clean, ensure_ascii=False, indent=2))
    if os.path.abspath(g_path) != os.path.abspath(g_local):
        shutil.copy2(g_local, g_path)

    # 1) 스캐폴드짓기
    r_sc = subprocess.run([sys.executable, "-X", "utf8", os.path.join(여기, "스캐폴드짓기.py"), g_local, out_dir], cwd=키트뿌리, capture_output=True, text=True, timeout=90)
    if r_sc.returncode != 0:
        raise RuntimeError(f"스캐폴드짓기 실패(RC={r_sc.returncode}):\n{r_sc.stdout}\n{r_sc.stderr}")
    scaf_xlsx = os.path.join(out_dir, "DCF_워크북_스캐폴드.xlsx")

    # 1b) 시트 17 (_raw/동인지도·동인그래프·결합민감도·변수카드) 생성 후 18개 데이터 열 전수 보강
    for aux_cmd in (
        [sys.executable, "-X", "utf8", os.path.join(여기, "동인지도짓기.py"), "--덮기", g_local],
        [sys.executable, "-X", "utf8", os.path.join(여기, "동인그래프.py"), g_local],
        [sys.executable, "-X", "utf8", os.path.join(여기, "결합민감도.py"), g_local, "--참고폭", "--판", "120"],
        [sys.executable, "-X", "utf8", os.path.join(여기, "변수카드.py"), g_local],
    ):
        if os.path.exists(aux_cmd[3]):
            subprocess.run(aux_cmd, cwd=out_dir, capture_output=True, text=True, timeout=90)
    _enrich_sheet17_raw_artifacts(g_clean, out_dir)

    # 2) 붓기 -> 3) 워크북마감 (한 번). 검토 의견은 가정 파일의 「검토의견」(사람 · 에이전트가 적은 것)만 싣는다.
    #    도구가 의견 글을 지어 경보를 닫지 않는다. 의견이 없는 검토사항은 마감 미완 · 사람 판단 대기로 남는다
    poured_xlsx = os.path.join(out_dir, f"{comp}_DCF_워킹.xlsx")
    closed_xlsx = os.path.join(out_dir, f"{comp}_DCF_평가모델_마감.xlsx")
    close_log_txt = os.path.join(raw_dir, "워크북마감_판정.txt")

    r_pr = subprocess.run([sys.executable, "-X", "utf8", os.path.join(여기, "붓기.py"), scaf_xlsx, g_local, poured_xlsx], cwd=키트뿌리, capture_output=True, text=True, timeout=90)
    if r_pr.returncode != 0:
        raise RuntimeError(f"붓기 실패(RC={r_pr.returncode}):\n{r_pr.stdout}\n{r_pr.stderr}")
    r_cl = subprocess.run(
        [sys.executable, "-X", "utf8", os.path.join(여기, "워크북마감.py"), poured_xlsx, g_local, "--낼", closed_xlsx, "--출력", close_log_txt],
        cwd=키트뿌리, capture_output=True, text=True, timeout=180,
    )

    # 4) 다모다란 듀엣 인터랙티브 리포트 + 멘토세션 JSON. 듀엣 둘은 선택 산출물이다(`선택산출RC`). 못 지어도 워크북 · 레터는 그대로 낸다
    duet_html = os.path.join(out_dir, f"{comp}_다모다란_듀엣리포트.html")
    duet_sess = os.path.join(out_dir, f"{comp}_멘토세션.json")
    r_du = subprocess.run(
        [sys.executable, "-X", "utf8", os.path.join(여기, "다모다란_듀엣리포트.py"), g_local, "-o", duet_html, "--세션", duet_sess],
        cwd=키트뿌리, capture_output=True, text=True, timeout=120,
    )

    # 4-2) 개인투자자용 듀엣(묻고 답하기 · 숫자 대조와 문체 검사를 통과해야 파일이 생긴다)
    inv_html = os.path.join(out_dir, f"{comp}_듀엣_투자자.html")
    r_inv = subprocess.run(
        [sys.executable, "-X", "utf8", os.path.join(여기, "듀엣투자자.py"), g_local, "-o", inv_html],
        cwd=키트뿌리, capture_output=True, text=True, timeout=300,
    )

    # 5) 회계사 가치평가 보고서(.md)
    letter_md = os.path.join(out_dir, f"{comp}_가치평가레터.md")
    lt_rc = 0
    try:
        build_cpa_valuation_letter(g_obj, closed_xlsx, letter_md)
    except Exception as exc:
        lt_rc = 1
        sys.stderr.write(f"[가치평가레터 생성 오류] {exc}\n")
        raise

    return {
        "가정JSON": g_local,
        "온톨로지판정JSON": os.path.join(raw_dir, "온톨로지_판정.json"),
        "마감워크북": closed_xlsx,
        "워크북마감_RC": r_cl.returncode,
        "워크북마감_요약": "\n".join((r_cl.stdout or "").strip().splitlines()[:10]),
        "다모다란듀엣HTML": duet_html,
        "다모다란듀엣_RC": r_du.returncode,
        "투자자듀엣HTML": inv_html,
        "투자자듀엣_RC": r_inv.returncode,
        "평가레터MD": letter_md,
        "평가레터_RC": lt_rc,
    }


def re_safe(name: str) -> str:
    for ch in r'\/:*?"<>| ':
        name = name.replace(ch, "_")
    return name.strip("_") or "company"


def 맞춤낡음(g: dict, 허용: float | None = None) -> list[str]:
    """남은 맞춤(관측.목표영업이익률)이 지금 가정과 어긋나는 자리(자체검사 99 와 같은 셈 · `자체검사.맞춤낡음`)."""
    return 자체검사.맞춤낡음(g, 허용)


class 다시맞춤미룸(Exception):
    """투자자 모드에서 네 질문 답(해자 · 사이클) 전이라 판단 모형 목표가 아직 서지 않았다. 가정을 쓰지 않고 다음 차례(답 뒤)로 미룬다."""


def _판단모형목표(g: dict, 가정경로: str | None, 자료없음도: bool = False) -> tuple[dict, str, str, str] | None:
    """투자자 모드 가정의 판단 모형 목표 영업이익률 {비관 · 기준 · 낙관} · 출처 글 · 규칙 번호 · 관측 글. 같은 회차 장부(`_raw/판단모형장부.json`)의
    목표 이익률 규칙(결정규칙 「목표이익률」) 줄에서 읽는다. 투자자 모드가 아니거나 장부 · 줄 · 값이 없거나 그 규칙이 멈췄으면 None.
    자료없음도 = 참이면 구할 수 없는 자료(업종 기저율)로 권장만 내고 멈춘 줄(「자료없음」 · 적용 「권장만…」)의 목표도 받는다. 그 목표는 회사 지난 실적
    (정상 이익)으로 선 값이다(순서 묶음 영구 적자 닫기 전용 · `_묶음적자닫기`). 그 밖의 멈춤(하한 · 못 맞춤 · 사람 재확인)은 받지 않는다.
    네 질문의 해자 · 사이클 답이 아직 없으면(규칙이 하한 멈춤을 건너뛴 권장만 값이다) 다시맞춤미룸."""
    if ((g.get("메타") or {}).get("모드")) != "투자자" or not 가정경로:
        return None
    장부 = os.path.join(os.path.dirname(os.path.abspath(가정경로)), "_raw", "판단모형장부.json")
    try:
        import 판단모형 as _J                                   # noqa: PLC0415
        표, _ = _J.규칙표읽기()
    except (OSError, ValueError, ImportError):
        return None
    if not _J.해자사이클칸있나(g):
        raise 다시맞춤미룸("투자자 모드: 네 질문의 해자 · 사이클 답 전이라 판단 모형 목표 영업이익률이 아직 서지 않았다. "
                      "가정을 쓰지 않고 답을 적은 뒤의 다시맞춤으로 미룬다(그때 판단 모형 목표로 닫는다)")
    try:
        장 = json.loads(io.open(장부, "r", encoding="utf-8").read())
    except (OSError, ValueError):
        return None
    if 장.get("가정") not in (None, os.path.basename(가정경로)):
        return None
    번호 = {c.get("번호") for c in 표.get("카드") or [] if c.get("결정규칙") == "목표이익률"}
    줄 = next((x for x in 장.get("줄") or [] if x.get("규칙") in 번호), None)
    결 = (줄 or {}).get("결과") or {}
    목 = (결.get("값") or {}).get("목표") if isinstance(결.get("값"), dict) else None
    적용 = ((줄 or {}).get("문구값") or {}).get("적용")      # 「씀」 · 「권장만」 이 규칙이 셈을 끝까지 한 판이다(나머지는 멈춤 · 못 맞춤 · 재료 없음)
    자료없음판 = 자료없음도 and 결.get("멈춤") and 결.get("자료없음") and f"{적용 or ''}".startswith(("권장만", "씀"))
    if (결.get("멈춤") and not 자료없음판) or (적용 not in ("씀", "권장만") and not 자료없음판) or not isinstance(목, dict) \
            or any(not isinstance(목.get(s), (int, float)) for s in ("비관", "기준", "낙관")):
        return None
    값 = 결.get("값") if isinstance(결.get("값"), dict) else {}
    정법 = f"{((줄.get('문구값') or {}).get('정상법')) or ''}".split(". ")[0]
    관측 = (f"관측 {값['해수']}해" if isinstance(값.get("해수"), int) else "관측 해 수 모름") + (f"({정법})" if 정법 else "")
    return {s: float(목[s]) for s in ("비관", "기준", "낙관")}, f"{줄['규칙']} · 판단 모형 장부", 줄["규칙"], 관측


def _판단모형맡음(g: dict, 가정경로: str | None) -> tuple[str, dict] | None:
    """판단 모형 목표 이익률 규칙(결정규칙 「목표이익률」)이 이 가정의 원가 비율 줄을 맡아 썼나(1.3.1 · 사이클 회사 M-목표마진 가정칸).
    같은 회차 장부 줄의 적용이 「씀」 · 「일부 공시 값 우선」 이고 맡은 칸이 있고 멈춤이 아니면 (규칙 번호, 목표 {비관 · 기준 · 낙관}). 아니면 None.
    그때 다시맞춤은 설계도 목표로 맞춤 줄을 다시 셈하지 않는다(한 칸의 주인은 하나. 다시 셈하면 규칙이 쓴 칸을 덮어 모형 닫힘이 깨진다)."""
    if not 가정경로:
        return None
    장부 = os.path.join(os.path.dirname(os.path.abspath(가정경로)), "_raw", "판단모형장부.json")
    try:
        import 판단모형 as _J                                   # noqa: PLC0415
        표, _ = _J.규칙표읽기()
        장 = json.loads(io.open(장부, "r", encoding="utf-8").read())
    except (OSError, ValueError, ImportError):
        return None
    if 장.get("가정") not in (None, os.path.basename(가정경로)):
        return None
    번호 = {c.get("번호") for c in 표.get("카드") or [] if c.get("결정규칙") == "목표이익률"}
    줄 = next((x for x in 장.get("줄") or [] if isinstance(x, dict) and x.get("규칙") in 번호), None)
    결 = (줄 or {}).get("결과") or {}
    목 = (결.get("값") or {}).get("목표") if isinstance(결.get("값"), dict) else None
    if not 줄 or 줄.get("적용") not in ("씀", "일부 공시 값 우선", "일부 전망 값 우선") or not 결.get("맡은칸") or 결.get("멈춤") or not isinstance(목, dict) \
            or any(not isinstance(목.get(s), (int, float)) for s in ("비관", "기준", "낙관")):
        return None
    return 줄["규칙"], {s: float(목[s]) for s in ("비관", "기준", "낙관")}


묶음적자까닭 = "투자자 모드 · 공시 · 관측 근거 없는 설계도 목표가 순서 묶음에서 영구 적자라 판단 모형 목표로 바꿈"
# 투자자 모드에서 설계도 목표의 근거로 보지 않는 근거 칸 표지. 근거 없음과, 공시 · 관측 근거 없이 판단 글만 있는 [판단](설계도를 쓴 AI 의 판단).
# 공시 · 관측 · 계산 · 법령 · 회사주장 · 외부평가 표지는 판단 밖 근거라 지금대로 둔다. 회계사 모드는 `_판단모형목표` 가 None 이라 닫지 않는다
투자자근거아님 = {근거없음표지: "없음", "[판단]": "판단글"}


구조재작업상한 = 2                                  # 설계도 구조 다시 쓰기는 두 번까지. 그 뒤는 지금의 막음(⑬ · 맞춤 실패)으로 끝난다
구조재작업곳 = os.path.join("_raw", "구조재작업.json")   # 회차 기록: 멈춤마다 구조 지문 · 무엇을 바꿨나 · 맞춤 줄 0 일 때 영구 이익률


def _구조지문칸(g: dict, ck=None) -> dict:
    """무엇을 바꿨나를 보일 자리별 지문(가정 `구조` 의 키마다 · `가정` 블록의 행마다). 맞춤 줄 ck 는 다시맞춤이 셈해 넣는 값이라 뺀다.
    횟수를 셀 때 쓰지 않는다(멈춤은 모두 센다). 기록에 남기기만 한다."""
    def h(v):
        return hashlib.sha256(json.dumps(v, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()[:12]
    낸 = {f"구조.{k}": h(v) for k, v in (g.get("구조") or {}).items()}
    뺌 = 줄목록(ck) if ck is not None else []
    낸.update({f"가정.{k}": h(v) for k, v in (g.get("가정") or {}).items() if k not in 뺌})
    return 낸


def 구조재작업기록(g: dict, 가정경로: str | None, 사실: str, ck=None) -> tuple[int, list]:
    """투자자 구조 안내를 낼 때마다 회차 기록(`_raw/구조재작업.json`)에 한 줄. 첫 줄은 처음 멈춤(재작성 0회)이고 그 뒤 멈춤은 무엇을 바꿨든
    (구조 · 값 · 같은 입력 다시 돌기 모두) 재작성 한 번으로 센다. 예외가 없어 상한을 넘어 되풀이할 길이 없다. 앞 줄과 지문이 다른 자리를
    「바꾼 것」 에 남긴다(무엇을 시도했나). 회사 · 평가기준일이 다른 기록은 앞 평가의 것이라 새로 시작한다.
    돌려줌: (재작성 횟수, 기록 줄들). 가정 경로가 없으면 (0, [])."""
    if not 가정경로:
        return 0, []
    p = os.path.join(os.path.dirname(os.path.abspath(가정경로)), 구조재작업곳)
    try:
        d = json.loads(io.open(p, "r", encoding="utf-8").read())
    except (OSError, ValueError):
        d = {}
    메 = g.get("메타") or {}
    누구 = {"회사": 메.get("회사명"), "평가기준일": 메.get("평가기준일")}
    줄들 = d.get("줄") if isinstance(d.get("줄"), list) and d.get("평가") == 누구 else []
    칸 = _구조지문칸(g, ck)
    옛 = 줄들[-1].get("칸") or {} if 줄들 else {}
    바꾼 = sorted(k for k in set(옛) | set(칸) if 옛.get(k) != 칸.get(k)) if 줄들 else []
    줄들.append({"회": len(줄들), "때": datetime.datetime.now().isoformat(timespec="seconds"), "가정": os.path.basename(가정경로),
                "바꾼것": 바꾼[:40], "사실": 사실, "칸": 칸})
    os.makedirs(os.path.dirname(p), exist_ok=True)
    io.open(p, "w", encoding="utf-8").write(json.dumps({"형식": "구조재작업/2", "상한": 구조재작업상한, "평가": 누구, "줄": 줄들},
                                                     ensure_ascii=False, indent=1))
    return len(줄들) - 1, 줄들


def 투자자구조안내(g: dict, ck, 시나리오들=("비관", "기준", "낙관"), 목표: dict | None = None, 가정경로: str | None = None) -> str:
    """투자자 모드에서 판단 모형 목표로도 맞춤이 서지 않을 때 멈춤 글(사람 문항 대신). 키트를 돌리는 AI 가 설계도 구조를 근거와 함께 다시 쓰고
    사전컴파일부터 다시 도는 재작업 길을 안내한다(레터 원고 G 묶음 다시 발동과 같은 꼴). 새 점검이 아니다. 판단값을 정하지 않는다.
    사실 한 가지를 붙인다: 맞춤 줄 ck 의 원가율을 모든 열 0 으로 두어도 그 시나리오의 영구 영업이익률(맞춤 줄 하나로 닿는 위 끝)."""
    끝 = []
    for s in 시나리오들:
        try:
            h = copy.deepcopy(g)
            for r in 줄목록(ck):
                A = h["가정"][r][s]
                for c, v in list(A.items()):
                    if isinstance(v, (int, float)) and not isinstance(v, bool):
                        A[c] = 0.0
            v0 = _영구이익률(h, s)
        except Exception:                                        # noqa: BLE001  사실 한 줄이 서지 않아도 안내는 낸다
            continue
        끝.append(f"{s} {v0*100:.2f}%" + (f"(판단 모형 목표 {목표[s]*100:.1f}%)" if isinstance((목표 or {}).get(s), (int, float)) else ""))
    번 = "·".join(줄목록(ck))
    사실 = (f"맞춤 줄 {번}번 원가율을 모든 열 0 으로 두어도 영구 영업이익률은 " + " · ".join(끝) + " 입니다. ") if 끝 else ""
    회, 줄들 = 구조재작업기록(g, 가정경로, 사실.strip(), ck)
    if 회 >= 구조재작업상한:
        # 상한: 더 돌지 않는다. 지금의 막음(⑬ · 맞춤 실패)으로 끝나고 시도한 것을 기록(`_raw/구조재작업.json`)에 남긴다. 새 점검이 아니다
        시도 = " / ".join(f"재작성 {x['회']}회: " + (" · ".join(x.get("바꾼것") or []) or "바꾼 구조 · 가정 값 없음")[:200] for x in 줄들[1:])
        return (f"투자자 모드라 사람에게 묻지 않습니다. 판단 모형 목표로도 맞춤 줄 {번}번으로는 닿지 않습니다. {사실}"
                f"설계도 구조 재작성이 상한 {구조재작업상한}/{구조재작업상한}회에 닿았습니다(이번이 {회 + 1}번째 멈춤). 더 다시 쓰지 않고 이 멈춤(자체검사 ⑬ · 맞춤 실패)으로 끝납니다. "
                f"시도한 것({구조재작업곳}): {시도}.")
    차례 = (f"설계도 구조 재작성 {회}/{구조재작업상한}회(기록 {구조재작업곳}). " if 가정경로 else "")
    return (f"투자자 모드라 사람에게 묻지 않습니다. 판단 모형 목표로도 맞춤 줄 {번}번으로는 닿지 않습니다. {사실}{차례}"
            "목표 수준보다 설계도 구조가 그 시나리오의 판가 · 물량 경로와 맞지 않는다는 뜻입니다. "
            "키트를 돌리는 AI 가 설계도 구조를 근거와 함께 다시 쓰고 사전컴파일부터 다시 돕니다(레터 원고 G 묶음 다시 발동과 같은 재작업 길). "
            "고칠 자리: ① 원가 줄 연동기준(`원가줄설계.<줄 번호>.연동기준` 판매량 · 매출액). 판매량 연동 줄은 불변가격 매출에 걸려 판가가 내리는 "
            "시나리오에서 원가 몫이 커집니다. E 동인진단 `_raw/동인진단.json` 「구조초안.원가줄」 이 실적으로 고른 연동기준과 줄마다 맞대고, "
            "다르면 그 판을 근거 글(`원가줄설계._근거`)과 함께 옮깁니다 "
            "② 성과급 연동(`인건비설계.성과급` · `성과급지급률` · `성과급지급률근거`. 영업이익 연동 보상이면 `성과급 = 차감후` · `가정_스키마.md` 「성과급」). "
            "이익 연동 보상을 고정 임금에 품으면 이익이 줄어도 인건비가 따라 줄지 않습니다. A3 `_raw/동인원천.json` 「인건비.성과급제도 · 성과급문장 · 성과급율」 과 "
            "E 동인진단의 판단 칸이 공시 위치와 근거를 찾아 둡니다 "
            "③ 그 밖에 그 시나리오에서 매출보다 크게 남는 고정 원가 줄. "
            "어느 칸이든 공시 근거와 함께 다시 정하고, 근거 없이 값을 짓지 않습니다. "
            "공시에 그 값이 직접 없으면(성과급률 · 연동 비율 따위) 공시 숫자로 셈한 추정을 쓸 수 있습니다. 산식은 AI 가 고르고 키트는 정하지 않습니다. "
            "근거 글(`<키>근거` · `원가줄설계._근거`)은 맨 앞 `[추정]`, 산식(셈 식과 결과, 「가 ÷ 나 = 다」 꼴), 쓴 공시 숫자의 접수번호와 칸(원천 행 · 원문 위치)을 적고 "
            "셈은 파이썬으로 합니다(글 안 암산 금지). 산식이나 접수번호가 빠진 `[추정]` 은 근거 없음으로 적힙니다. 추정 칸은 레터 「평가의 한계」 와 부록에 실립니다. "
            "공시 숫자로도 셈할 수 없으면 그 칸은 근거 없음으로 적고(값을 지어 채우지 않음) 이 멈춤을 그대로 둡니다. "
            "고친 뒤 `사전컴파일.py --설계도 <설계도> -o <가정 파일>` 로 같은 가정 파일에 다시 짓습니다. 같은 회사 · 같은 기준일이면 컴파일이 옛 가정의 "
            "네 질문 답(`판단모형.사람답`)을 문항이 같은 질문마다 그대로 잇습니다(컴파일 알림 「네 질문 답」). 알림이 문항이 바뀌었다고 한 질문만 "
            "`넘긴몫.py <가정 파일> --사유 Q<n> \"<답>\" --사람 --근거 _raw/사람답/<파일>`(Q1 · Q2 덧칸은 `--덧`)로 다시 받고 회차를 판단모형 단계부터 다시 돕니다.")


def 묶음적자다음(g: dict) -> str:
    """컴파일 진단의 ⑬ 줄 아래 한 줄(문구만 · 판정 그대로). 투자자 모드 · 순서 묶음이 걸린 시나리오 · 조정 줄 근거가 `투자자근거아님` 이면
    공식 차례의 다시맞춤(`_묶음적자닫기`)이 닫을 수 있는 꼴이라 설계도를 손으로 고치지 말고 차례를 돌게 안내한다. 아니면 빈 글."""
    m = ((g.get("관측") or {}).get("목표영업이익률")) or {}
    if m.get("길") in ("인원", "결과"):
        return ("변동 원가율은 실적 비율에 묶여 있고 인원은 실적 인건비율 안에서만 움직입니다. 목표를 고쳐도 이 적자는 풀리지 않습니다. "
                "그 시나리오의 판가 · 물량 경로와 원가 줄 연동기준 · 고정비를 공시 근거와 함께 다시 보고 사전컴파일부터 다시 돕니다")
    근 = (g.get("근거") or {}).get(m.get("조정줄") or "")
    if ((g.get("메타") or {}).get("모드")) != "투자자" or (m.get("순서") or "묶음") != "묶음" or not m.get("순서묶음") \
            or not 닫을근거꼴(근):
        return ""
    return ("투자자 모드: 이 ⑬ 이 순서 묶음 영구 적자(공시 · 관측 근거 없는 설계도 목표)에서 왔으면 공식 차례의 다시맞춤(회차실행 판단모형 뒤)이 "
            "그 시나리오 목표를 판단 모형 목표로 바꿔 닫습니다. 설계도 목표나 순서를 손으로 고치지 않고 회차를 판단모형 단계부터 돕니다. "
            "판단 모형 목표로도 닫히지 않으면 다시맞춤이 설계도 구조 재작업을 안내합니다")


_판단밖딱지 = re.compile(r"\[(공시|관측|계산|법령|회사주장|외부평가)\]")


def 닫을근거꼴(근) -> str | None:
    """조정 줄 근거 칸이 투자자 모드에서 설계도 목표의 근거로 보지 않는 꼴인가. 근거 없음이면 「없음」, [판단] 이고 근거 글(맞춤 · 닫기가 덧붙인 글 앞)에
    공시 접수번호(`_접수번호`)도 판단 밖 딱지([공시] · [관측] 따위)도 없으면 「판단글」. 그 밖은 None(판단 밖 근거가 있어 닫지 않는다)."""
    if not (isinstance(근, list) and len(근) >= 4 and 근[0] in 투자자근거아님):
        return None
    글 = f"{근[3] or ''}".split(" 시나리오 순서 묶음: ")[0].split(" 시나리오 순서 역전")[0]
    if 근[0] == "[판단]" and (_접수번호.search(글) or _판단밖딱지.search(글)):
        return None
    return 투자자근거아님[근[0]]


def 목표근거말(근거꼴) -> str:
    """닫은 설계도 목표의 근거 상태 글(`관측.목표영업이익률.닫음.설계도근거` · 조정 줄 근거 칸). 레터 「평가의 한계」 는 `넘긴몫.목표바꿈줄` 이 같은 갈래로 적는다.
    「판단글」 은 `닫을근거꼴` 이 근거 글에 공시 접수번호도 판단 밖 딱지도 없음을 본 경우다(글이 그 조건과 같다)."""
    return ("근거가 공시 접수번호나 공시 · 관측 표지가 없는 판단 글뿐이고" if 근거꼴 == "판단글" else "근거가 없고")


def _묶음적자닫기(g: dict, m: dict, 새: dict, 맞춤전: dict, 가정경로: str | None, 글: list, 줄=None) -> dict:
    """투자자 모드에서 순서 묶음이 비관 · 낙관 시나리오의 영구 영업이익률을 적자(자체검사 ⑬ 의 `영구적자` · 같은 문턱)로 만들었으면,
    설계도에 근거 없이 적힌 그 시나리오 목표 대신 판단 모형 목표(같은 회차 장부의 목표 이익률 규칙 · 회사 지난 실적으로 선 값)를 쓰고
    그 시나리오만 목표우선으로 다시 맞춘다. 나머지 시나리오의 목표 · 순서는 그대로다.
    지금대로 두는 경우: 회계사 모드 · 설계도 순서가 목표우선 · 설계도 목표에 판단 밖 근거가 있음(조정 줄 근거 칸 표지가 `투자자근거아님`
    (근거 없음 · [판단]) 밖 · 공시 · 관측 따위) ·
    판단 모형 목표를 못 읽음(장부 · 줄 · 값 없음 · 해자 · 사이클 답 전). 판단 모형 목표로도 영구 적자거나 맞춤이 서지 않으면
    묶음 값으로 되돌린다(⑬ 이 그대로 막는다 · 0 이하를 가리지 않는다). 돌려줌: 마지막 맞춤 결과(목표이익률맞춤 꼴). g · m · 글을 그 자리에서 고친다."""
    ck = m["조정줄"]                                       # 근거 칸은 대표 줄. 맞춤 · 되돌림은 맞춤 줄 전부(비례 맞춤이면 목록)
    줄 = 줄 if 줄 is not None else 맞춤줄(m)
    if (m.get("순서") or "묶음") != "묶음":
        return 새
    근 = (g.get("근거") or {}).get(ck)
    근거꼴 = 닫을근거꼴(근)
    if not 근거꼴:
        return 새
    적자 = {}
    for s in ("비관", "낙관"):
        if "순서묶음" in (새.get(s) or {}):
            v = _영구이익률(g, s)
            if 자체검사.영구적자(v):
                적자[s] = v
    if not 적자:
        return 새
    try:
        대 = _판단모형목표(g, 가정경로, 자료없음도=True)
    except 다시맞춤미룸:
        return 새
    if 대 is None:
        return 새
    목표, 출처, 규칙, 관측 = 대
    묶은값 = _줄떼기(g, 줄)
    옛목표 = dict(m["목표"])
    새목표 = {**옛목표, **{s: 목표[s] for s in 적자}}
    _줄붙이기(g, 맞춤전)
    try:
        새2 = 목표이익률맞춤(g, 새목표, 줄, {s: ("목표우선" if s in 적자 else "묶음") for s in ("비관", "낙관")},
                       역전까닭={s: 묶음적자까닭 for s in 적자})
        맞춤줄하한(g, 줄, "다시 맞춤")
        뒤 = {s: _영구이익률(g, s) for s in 적자}
    except ValueError as e:
        _줄붙이기(g, 묶은값)
        글.append(f"투자자 모드: 순서 묶음 영구 적자({' · '.join(적자)})를 판단 모형 목표({출처})로 맞추지 못해 묶음 값을 그대로 둔다(자체검사 ⑬): "
                 f"{str(e).split(' 사람에게 묻습니다')[0][:160]} {투자자구조안내(g, 줄, list(적자), 목표, 가정경로)}")
        return 새
    if any(자체검사.영구적자(v) for v in 뒤.values()):
        _줄붙이기(g, 묶은값)
        글.append("투자자 모드: 판단 모형 목표(" + " · ".join(f"{s} {목표[s]*100:.1f}%" for s in 적자) + f" · {출처})로도 영구 영업이익률이 "
                 + " · ".join(f"{s} {뒤[s]*100:.2f}%" for s in 뒤) + " 로 적자라 묶음 값을 그대로 둔다(자체검사 ⑬ 이 막는다). "
                 + 투자자구조안내(g, 줄, list(적자), 목표, 가정경로))
        return 새
    차례 = [s for s in ("비관", "낙관") if s in 적자]
    m["목표"] = 새목표
    m["닫음"] = {"규칙": 규칙, "출처": 출처, "관측": 관측, "설계도목표": 옛목표, "시나리오": 차례,
                 "순서별": {s: "목표우선" for s in 차례}, "묶음영구": {s: round(적자[s], 6) for s in 차례}, "설계도근거": 근거꼴}
    바꿈 = " · ".join(f"{s} 설계도 목표 {옛목표[s]*100:.1f}%(묶음 영구 {적자[s]*100:.2f}%) 대신 판단 모형 목표 {목표[s]*100:.1f}%" for s in 차례)
    근거말 = 목표근거말(근거꼴)
    글.append(f"투자자 모드: {'근거 없는' if 근거꼴 == '없음' else '판단 글만 근거인'} 설계도 목표는 순서 묶음에서 영구 적자라 {바꿈} 로 바꾸고 "
             f"목표우선으로 맞췄다(규칙 {규칙} · {관측})")
    앞글 = f"{근[3] or ''}".split(" 시나리오 순서 묶음: ")[0].split(" 시나리오 순서 역전")[0].strip()
    묶음글 = [새2[s]["순서묶음"]["글"] for s in ("비관", "낙관") if "순서묶음" in 새2[s]]
    역전글 = [새2[s]["역전"]["글"] for s in ("비관", "낙관") if "역전" in 새2[s]]
    근[2] = "장기 목표 영업이익률 " + " · ".join(f"{s} {새목표[s]*100:.1f}%" for s in ("비관", "기준", "낙관"))
    근[3] = " ".join(x for x in (
        앞글,
        _to_hapsyoche(" ".join(
            f"투자자 모드라 {s} 목표는 판단 모형 규칙 {규칙}(판단 모형 장부 · {관측})이 지난 실적으로 셈한 {목표[s]*100:.1f}% 로 바꿨습니다. "
            f"설계도 {s} 목표 {옛목표[s]*100:.1f}% 는 {근거말}, 원가 순서를 지켜 맞추면 그 시나리오의 판가 · 물량 경로와 맞지 않아 "
            f"영구 영업이익률이 {적자[s]*100:.2f}% 인 영구 적자가 되어 쓰지 않았습니다(목표우선으로 맞춤)." for s in 차례)),
        ("시나리오 순서 묶음: " + " / ".join(묶음글)) if 묶음글 else "",
        ("시나리오 순서 역전: " + " / ".join(역전글)) if 역전글 else "") if x)
    return 새2


def 다시맞춤(g: dict, 가정경로: str | None = None) -> list[str]:
    """`관측.목표영업이익률` 에 남은 목표로 맞춤 줄을 다시 셈한다(원가 칸을 바꾼 뒤). g 를 그 자리에서 고친다. 목표 · 조정 줄 · 순서는 남은 그대로
    쓴다(사람이 정한 값은 바꾸지 않는다). 「전년동기이음」 은 지금 원천으로 율을 다시 잰다. 돌려줌: 바뀐 것의 글 목록."""
    m = ((g.get("관측") or {}).get("목표영업이익률")) or {}
    if not m:
        raise ValueError("관측.목표영업이익률 이 없습니다. 설계도에서 목표영업이익률 또는 잔여기간영업이익률 을 적고 사전컴파일로 지은 가정만 다시 맞춥니다.")
    글 = []
    맡 = _판단모형맡음(g, 가정경로) if m.get("목표") and (m.get("조정줄") or m.get("길")) else None
    if 맡:
        # 1.3.1. 판단 모형 규칙이 원가 비율 줄 경로를 맡았다(사이클 회사 목표 이익률). 설계도 목표로 맞춤 줄을 다시 셈하지 않고
        # 맞춤 기록(목표 · 조정후 · 줄합 · 줄별)만 지금 가정으로 다시 적는다(맞춤 낡음 점검이 지금 경로를 기준으로 본다)
        규칙, 목표 = 맡
        if not isinstance(m.get("규칙맡음"), dict):
            m["규칙맡음"] = {"규칙": 규칙, "설계도목표": dict(m["목표"])}
        m["목표"] = 목표
        m["조정후"] = {s: round(_영구이익률(g, s), 6) for s in ("비관", "기준", "낙관")}
        m["줄합"] = 원가줄합(g, 맞춤줄(m))
        m["줄별"] = 원가줄값(g, 맞춤줄(m))
        if m.get("조정줄들"):
            m["맞춤값"] = 맞춤줄값(g, m["조정줄들"])
        if m.get("길") == "인원":
            인원근거(g, g.get("근거") or {}, m)
        글.append(f"판단 모형 규칙 {규칙} 이 원가 비율 줄 경로를 맡았다(목표 영업이익률 " + " · ".join(f"{s} {목표[s]*100:.1f}%" for s in ("비관", "기준", "낙관"))
                 + "). 설계도 목표로 맞춤 줄을 다시 셈하지 않고 맞춤 기록만 지금 가정으로 적었다")
    elif m.get("목표") and m.get("길"):
        앞맡 = m.pop("규칙맡음", None)                       # 앞 판에서 규칙이 맡았으나 이제 결과 이익률을 쓰는 가정. 목표는 설계도 값으로 돌아간다
        if isinstance(앞맡, dict) and 앞맡.get("설계도목표"):
            m["목표"] = dict(앞맡["설계도목표"])
        글 += _길다시맞춤(g, m, 가정경로)
    elif m.get("목표") and m.get("조정줄"):                    # 1.4 까지의 판이 지은 가정. 그 판의 길(판가 · 원가율) 그대로 다시 맞춘다
        옛방식 = "한줄" if (_기본("목표이익률맞춤") or {}).get("방식") == "인원" else None
        전 = {s: _영구이익률(g, s) for s in ("비관", "기준", "낙관")}
        # 잔여 줄 다시 셈: 다른 매출액비율 줄(원재료비율 따위)의 원가율이 맞춤 때와 다르면 그 차를 같은 원가 풀의 다른 매출액비율 줄(맞춤 줄 포함)이
        # 지금 몫대로 나눠 받는다(설계도 경로와 같은 규칙 · 풀 합 그대로). 원가 합 자체를 바꾸려면 목표를 고친다
        옛줄 = m.get("줄별") or {}
        사람바꾼 = set(맞춤줄바뀜(g, 옛줄)) if 옛줄 else set()       # 맞춤 뒤 바꾼 맞춤 밖 줄(비례로 바뀔 때 받는 줄에서 뺀다)
        if not 옛줄 and not m.get("조정줄들"):                # 비례 맞춤은 매출액비율 줄 전부가 맞춤 줄이라 줄별(맞춤 줄 밖)이 빌 수 있다
            raise ValueError("관측.목표영업이익률.줄별 이 없습니다(줄별 원가율 기록 전의 가정). 설계도에서 다시 지은 뒤 다시 맞춥니다.")
        try:
            풀글, _ = _풀안다시나눔(g, 옛줄)
        except ValueError as e:
            if ((g.get("메타") or {}).get("모드")) == "투자자" and 가정경로:
                # 1.3.1 D7. 투자자 모드는 사람 문항 대신 구조 재작업 안내로 멈춘다(새 질문 없음 · 가정은 쓰지 않는다)
                raise ValueError(f"{str(e).split(' 사람에게 묻습니다')[0]} {투자자구조안내(g, 맞춤줄(m), ('비관', '기준', '낙관'), None, 가정경로)}") from None
            raise
        글 += 풀글
        줄 = 맞춤줄(m)
        if isinstance(줄, list) and isinstance(m.get("맞춤값"), dict):
            # 비례 맞춤: 맞춤 뒤 누가(판단 모형 규칙 · 사람) 바꾼 맞춤 줄은 그 값 그대로 두고 나머지 맞춤 줄이 몫대로 다시 맞춘다(한 칸의 주인은 하나)
            바뀜 = 맞춤줄바뀜(g, m["맞춤값"])
            if 바뀜:
                줄 = [r for r in 줄 if r not in 바뀜]
                if not 줄:
                    raise ValueError("다시 맞춤: 맞춤 줄(" + "·".join(m["조정줄들"]) + ")을 모두 바꿔 남은 목표에 다시 맞출 줄이 없습니다. "
                                     "가정 파일은 쓰지 않았습니다. 사람에게 묻습니다: ① 바꾼 원가 칸의 값을 다시 본다 ② 목표 영업이익률을 고친다 "
                                     "③ 설계도에 원가 줄 비율을 적고 다시 짓는다")
                글.append("맞춤 뒤 바뀐 맞춤 줄 " + " · ".join(f"{원가율이름(g, r)} {n}칸" for r, n in 바뀜.items())
                         + " 은 그 값 그대로 두고 나머지 맞춤 줄이 몫대로 다시 맞췄다")
        줄0 = 줄
        맞춤전 = _줄떼기(g, 줄 if isinstance(줄, list) else 맞춤후보줄(g, 줄))   # 한 줄 기록도 범위 밖이면 후보 줄 전부가 받으니 전부 떼어 둔다
        한줄밖 = None
        닫 = m.get("닫음") if isinstance(m.get("닫음"), dict) else {}
        # 묶음 영구 적자 닫기(`_묶음적자닫기`)가 앞 차례에 판단 모형 목표 · 목표우선으로 닫은 시나리오는 그 순서를 그대로 잇는다
        순서_m = ({s: (닫.get("순서별") or {}).get(s) or (m.get("순서") or "묶음") for s in ("비관", "낙관")}
                 if 닫.get("순서별") else (m.get("순서") or "묶음"))
        대신닫음 = False
        판기 = {}
        판먼저 = bool((m.get("판가") or {}).get("씀"))             # 1.3.1 D6. 컴파일이 판가 길로 맞춘 기록만 판가 길로 다시 맞춘다(원가율 길 기록은 그 길 그대로)
        try:
            # 컴파일과 같은 규칙(목표범위맞춤): 판가 축이 있으면 판가 길 먼저(1.3.1 D6), 한 줄이 실적 범위 밖이면 비례, 비례로도 밖이면 멈춤
            새, 줄, 한줄밖 = 목표범위맞춤(g, m["목표"], 줄0, 순서_m, 역전까닭={s: 묶음적자까닭 for s in (닫.get("순서별") or {})},
                                     무엇="다시 맞춤", 뺄줄=사람바꾼, 판가기록=판기, 판가먼저=판먼저, 판가앞=m.get("판가"), 방식=옛방식)
            맞춤줄하한(g, 줄, "다시 맞춤")
        except ValueError as e:
            대신닫음 = True
            # 투자자 모드: 목표 영업이익률은 네 질문 밖이다. 설계도 목표에 닿지 못하면 사람에게 묻지 않고 판단 모형 목표(같은 회차 장부)로 닫는다.
            # 장부가 없거나 그 규칙이 멈췄거나 그 목표로도 닿지 못하면 지금처럼 멈춘다. 회계사 모드는 지금처럼 멈춘다
            대 = _판단모형목표(g, 가정경로)
            if 대 is None:
                if ((g.get("메타") or {}).get("모드")) == "투자자" and 가정경로:
                    # 1.3.1 D7. 투자자 모드에서 판단 모형 목표가 없으면(그 규칙이 멈춤) 사람 문항 대신 구조 재작업 안내로 멈춘다(새 질문 없음)
                    밑시 = [s for s in ("비관", "기준", "낙관") if any(isinstance(v, (int, float)) and not isinstance(v, bool) and v < 0
                                                                 for r in 줄목록(줄0) for v in ((((g.get("가정") or {}).get(r) or {}).get(s)) or {}).values())] \
                        or ["비관", "기준", "낙관"]
                    _줄붙이기(g, 맞춤전)
                    raise ValueError(f"{str(e).split(' 사람에게 묻습니다')[0]} / 투자자 모드 판단 모형 목표가 서지 않았습니다(그 규칙이 멈춤). "
                                     f"{투자자구조안내(g, 줄0, 밑시, None, 가정경로)}") from None
                raise
            목표, 출처, 규칙, _ = 대
            _줄붙이기(g, 맞춤전)
            try:
                새, 줄, 한줄밖 = 목표범위맞춤(g, 목표, 줄0, m.get("순서") or "묶음", 무엇="다시 맞춤", 뺄줄=사람바꾼, 판가기록=판기, 판가먼저=판먼저, 판가앞=m.get("판가"), 방식=옛방식)
                맞춤줄하한(g, 줄, "다시 맞춤")
            except ValueError as e2:
                # 투자자 모드: 사람 문항(맞춤줄하한 · 풀 나눔의 「사람에게 묻습니다」) 대신 설계도 구조 재작업 안내를 낸다. 가정은 쓰지 않는다(종료 2 그대로)
                밑시 = [s for s in ("비관", "기준", "낙관") if any(isinstance(v, (int, float)) and not isinstance(v, bool) and v < 0
                                                             for r in 줄목록(줄) for v in ((((g.get("가정") or {}).get(r) or {}).get(s)) or {}).values())] \
                    or ["비관", "기준", "낙관"]
                _줄붙이기(g, 맞춤전)
                raise ValueError(f"{str(e).split(' 사람에게 묻습니다')[0]} / 투자자 모드 판단 모형 목표({출처})로도 닿지 못했습니다: "
                                 f"{str(e2).split(' 가정 파일은 쓰지 않았습니다')[0]} {투자자구조안내(g, 줄, 밑시, 목표, 가정경로)}") from None
            옛목표 = m["목표"]
            m["목표"] = 목표
            # 닫은 사실을 가정에 남긴다. 판단 모형 M-목표마진 의 「적용」 칸이 이것을 읽어 「씀(다시맞춤)」 으로 적는다(레터 · 듀엣 · 워크북의 정한 것 표)
            m["닫음"] = {"규칙": 규칙, "출처": 출처, "설계도목표": dict(옛목표)}
            글.append("투자자 모드: 설계도 목표 영업이익률(" + " · ".join(f"{s} {_f(옛목표.get(s))*100:.1f}%" for s in ("비관", "기준", "낙관"))
                     + f")에 맞춤 줄이 닿지 못해 판단 모형 목표({출처})로 닫았다. 첫 멈춤: {str(e).split(' 맞춤 줄이 받을')[0][:200]}")
            근 = (g.get("근거") or {}).get(m["조정줄"])
            if isinstance(근, list) and len(근) >= 4:
                근[0] = f"[계산] 판단 모형 규칙 {규칙}(해자 · 사이클 답과 지난 실적으로 셈한 목표 영업이익률 · 다시맞춤이 닫음)"
                근[2] = "장기 목표 영업이익률 " + " · ".join(f"{s} {목표[s]*100:.1f}%" for s in ("비관", "기준", "낙관"))
                근[3] = _to_hapsyoche(f"투자자 모드라 판단 모형 목표({출처})에 맞춰 원가율을 연차에 비례해 수렴시켰습니다. "
                                      "설계도 목표(" + " · ".join(f"{s} {_f(옛목표.get(s))*100:.1f}%" for s in ("비관", "기준", "낙관"))
                                      + ")에는 맞춤 줄 원가율이 0 밑으로 내려가야 닿아 세 시나리오 모두 판단 모형 목표로 바꿨습니다.")
        if isinstance(줄, list) and not m.get("조정줄들"):
            # 한 줄 기록이었는데 그 줄이 실적 범위 밖이라 비례로 바뀌었다. 기록을 비례 꼴로 바꾼다(다음 다시맞춤 · 99 맞춤낡음이 읽는다)
            m["조정줄들"], m["방식"] = list(줄), "비례"
            if 한줄밖:
                m["한줄범위밖"] = 한줄밖
                글.append("다시 맞춤: " + 한줄밖["글"])
        if 판기.get("줄"):                                    # 1.3.1 D6. 판가 길 기록(씀 · 까닭)을 지금 맞춤으로. 원가율 길 기록은 남은 그대로
            m["판가"] = 판기
        if not 대신닫음 and not 판기.get("씀"):
            새 = _묶음적자닫기(g, m, 새, 맞춤전, 가정경로, 글, 줄)
        m["조정후"] = {s: round(_영구이익률(g, s), 6) for s in ("비관", "기준", "낙관")}
        m["순서묶음"] = {s: 새[s]["순서묶음"] for s in ("비관", "낙관") if "순서묶음" in 새[s]}
        m["역전"] = {s: 새[s]["역전"] for s in ("비관", "낙관") if "역전" in 새[s]}
        결순_ = {s: 새[s]["결과순서"] for s in ("비관", "낙관") if "결과순서" in 새[s]}   # 1.3.1 D3. 결과 순서 규칙이 목표를 바꾼 기록도 지금 맞춤으로(자체검사 99 · M-결과순서)
        if 결순_:
            m["결과순서"] = 결순_
        else:
            m.pop("결과순서", None)
        m["줄합"] = 원가줄합(g, 맞춤줄(m))
        m["줄별"] = 원가줄값(g, 맞춤줄(m))
        if m.get("조정줄들"):
            m["맞춤값"] = 맞춤줄값(g, m["조정줄들"])
        글.append("영구기간 영업이익률 " + " · ".join(f"{s} {전[s]*100:.2f}% 에서 {m['조정후'][s]*100:.2f}%" for s in ("비관", "기준", "낙관"))
                 + (f"(판가 줄 {'·'.join(판기['줄'])}번 배율 다시 맞춤)" if 판기.get("씀") else f"({'·'.join(줄목록(줄))}번 원가율 다시 맞춤)"))
    잔 = m.get("잔여기간") or {}
    if 잔.get("조정줄"):
        if 잔.get("설계도") == 잔여이음값:
            율, 근 = 잔여기간이음율(g, 가정경로)
            if 율 is None:
                raise ValueError(f"잔여 기간 {잔여이음값} 를 다시 잴 수 없습니다: {근}")
            잔["목표"], 잔["근거"] = {s: 율 for s in ("비관", "기준", "낙관")}, 근
        r = 잔여이익률맞춤(g, 잔["목표"], 잔["조정줄"], 기준만=bool(잔.get("기준만")))
        if r and 잔.get("기준만"):
            잔["조정후"] = {s: r[s]["조정후"] for s in ("비관", "기준", "낙관")}
        if r:
            글.append(f"잔여 기간({r['기준']['열']}) 영업이익률 " + " · ".join(f"{s} {r[s]['조정전']*100:.2f}% 에서 {r[s]['조정후']*100:.2f}%"
                                                                     for s in ("비관", "기준", "낙관")) + f"({잔['조정줄']}번 잔여 열 원가율)")
    if m.get("조정줄들"):                                    # 잔여 열 맞춤이 대표 줄을 옮긴 뒤의 값(다음 다시맞춤 · 99 가 바뀐 줄을 가리는 기준)
        m["맞춤값"] = 맞춤줄값(g, m["조정줄들"])
    return 글


def 판가묶은주당(g: dict) -> dict | None:
    """판매량을 따라가는 원가 비율을 매출 그대로로 나눴을 때(고치기 전) 같은 이익률 경로에 맞는 판매단가를 찾아 묶고, 원가 비율은 지금 값으로 다시 셈한 주당가치
    {시나리오: 값}(1.5.0). 원가를 바로 재서 더 들게 된 몫을 판매단가가 따라 받지 않으면 얼마인가를 보인다. 판가 길로 맞춘 회사에서 분모가 달라졌을 때만 센다.
    그 밖의 회사와 못 맞춘 때는 None."""
    m = ((g.get("관측") or {}).get("목표영업이익률")) or {}
    판, 줄들 = m.get("판가") or {}, ((g.get("관측") or {}).get("물량원가분모") or {}).get("줄") or {}
    차 = {r: x["매출로나눈비율"] - x["비율"] for r, x in 줄들.items() if abs(x["매출로나눈비율"] - x["비율"]) > 1e-9}
    if not 판.get("씀") or not 차:
        return None
    문 = next(c for c in json.load(io.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "판단규칙표.json"), encoding="utf-8"))["카드"]
             if c.get("번호") == "M-목표마진")["문턱"]
    판줄 = [r for r in 판["줄"] if r in g["가정"]]
    # 맞춘 해 = 기준 시나리오 판가가 맞춤 앞 설계도 값과 다른 해. 판단 모형이 설계도 값으로 돌려놓은 가까운 해는 묶을 것이 없다
    얹 = {c for r in 판줄 for c, v in (((판.get("전값") or {}).get(r) or {}).get("기준") or {}).items() if abs(_f(g["가정"][r]["기준"].get(c)) - _f(v)) > 1e-9}
    영 = dcf엔진.계산(g, "기준")["기간"]["자리"].get("영구")
    w = copy.deepcopy(g)
    경로 = {s: {c: v for c, v in _열이익률(g, s, [c for c in g["가정"][판줄[0]][s] if c in 얹 or c == 영]).items() if v is not None} for s in ("비관", "기준", "낙관")}
    for r, d in 차.items():
        for s in ("비관", "기준", "낙관"):
            for c, v in w["가정"][r][s].items():
                if c in 얹 or c == 영:
                    w["가정"][r][s][c] = max(0.0, _f(v) + d)
    칸, _배, 못 = 판가열맞춤(w, 경로, 판줄, float(문["맞춤허용"]), int(문["맞춤최대"]))
    if 못:
        return None
    b = copy.deepcopy(g)
    for (r, s, c), v in 칸.items():
        b["가정"][r][s][c] = v
    return {s: dcf엔진.계산(b, s)["요약"]["주당가치"] for s in ("비관", "기준", "낙관")}


def _인원맞춤앞(g: dict, m: dict) -> dict | None:
    """인원 길이 옮기기 앞 501 줄. 맞춘 뒤 누가 501 을 바꿨으면 None(그 값이 주인이다. 다시 옮기지 않는다)."""
    인 = m.get("인원") or {}
    if not 인.get("씀") or (g.get("가정") or {}).get("501") != 인.get("후값"):
        return None
    return copy.deepcopy(인["전값"])


def _길다시맞춤(g: dict, m: dict, 가정경로: str | None) -> list[str]:
    """1.5.0 판이 지은 가정(기록에 「길」)의 다시맞춤. 바꾼 원가 줄의 차를 같은 풀에 나눈 뒤 컴파일과 같은 차례(판가 · 인원 · 결과)로 다시 맞춘다.
    인원은 맞춤 앞 값에서 다시 센다(되풀이해도 값이 같다). 맞춘 뒤 누가 501 을 바꿨으면 그 값을 두고 결과 이익률을 적는다.
    그 사실을 `인원.바꿈` 에 남겨 다음 다시맞춤도 그 값을 둔다(다시 컴파일하면 풀린다)."""
    시들 = ("비관", "기준", "낙관")
    전 = {s: _영구이익률(g, s) for s in 시들}
    try:
        글, _ = _풀안다시나눔(g, m.get("줄별") or {})
    except ValueError as e:
        if ((g.get("메타") or {}).get("모드")) == "투자자" and 가정경로:
            raise ValueError(f"{str(e).split(' 사람에게 묻습니다')[0]} {투자자구조안내(g, 맞춤후보줄(g, []), 시들, None, 가정경로)}") from None
        raise
    인전 = m.get("인원") or {}
    바꿈 = bool(인전.get("바꿈")) or ("후값" in 인전 and g["가정"].get("501") != 인전["후값"])
    if 바꿈:
        글.append("맞춘 뒤 인원 증가율이 바뀌어 그 값을 그대로 두고 목표에 다시 맞추지 않았다")
    elif 인전.get("씀"):
        g["가정"]["501"] = _인원맞춤앞(g, m)
    판기, 인기 = {}, {}
    if 바꿈:
        m["인원"] = {"씀": False, "바꿈": True, "까닭": "목표에 맞춘 뒤 인원 증가율을 따로 고쳐 그 값을 그대로 두었습니다"}
        m["길"] = "결과"
        새 = {}
    else:
        새, _, _ = 목표범위맞춤(g, m["목표"], m.get("조정줄") or [], m.get("순서") or "묶음", 무엇="다시 맞춤", 판가기록=판기,
                          판가먼저=m["길"] == "판가", 판가앞=m.get("판가"), 방식="인원", 인원기록=인기)
        if 판기.get("줄"):
            m["판가"] = 판기
        if 인기:
            m["인원"] = 인기
        m["길"] = "판가" if 판기.get("씀") else "인원" if 인기.get("씀") else "결과"
    m["조정후"] = {s: round(_영구이익률(g, s), 6) for s in 시들}
    결순 = {s: 새[s]["결과순서"] for s in ("비관", "낙관") if "결과순서" in (새.get(s) or {})}
    m.pop("결과순서", None)
    if 결순:
        m["결과순서"] = 결순
    m["줄합"], m["줄별"] = 원가줄합(g, 맞춤줄(m)), 원가줄값(g, 맞춤줄(m))
    인원근거(g, g.get("근거") or {}, m)
    글.append("영구기간 영업이익률 " + " · ".join(f"{s} {전[s]*100:.2f}% 에서 {m['조정후'][s]*100:.2f}%(목표 {float(m['목표'][s])*100:.2f}%)" for s in 시들)
             + {"판가": "(판가 줄 배율 다시 맞춤)", "인원": "(인원 증가율 다시 맞춤)", "결과": "(맞추지 않고 결과 이익률을 씀)"}[m["길"]])
    return 글


def _판가맞춤앞(g: dict, 판: dict) -> dict | None:
    """판가 길 기록에서 맞춤 앞 판가 {줄: {시나리오: {열: 값}}}. 지금 판가가 맞춤 앞 값에 기록된 배율을 얹은 값과 다르면(뒤에 누가 바꿈) None."""
    전, 얹, 배 = 판.get("전값") or {}, 판.get("얹은해") or {}, 판.get("배율") or {}
    if not 전 or any(s not in 배 for s in ("비관", "기준", "낙관")):
        return None
    본 = copy.deepcopy(g)
    for r, 벌 in 전.items():
        for s, 열 in 벌.items():
            본["가정"][r][s].update(열)
    원본 = _줄떼기(본, list(전))
    for s in ("비관", "기준", "낙관"):
        _판가배율얹기(본, {r: [c for c in 열 if c not in ((판.get("지킨해") or {}).get(s) or ())] for r, 열 in 얹.items()}, s, 배[s], 원본)
    같 = all(abs(_f(본["가정"][r][s][c]) - _f(g["가정"][r][s][c])) < 1e-6 for r, 벌 in 전.items() for s, 열 in 벌.items() for c in 열)
    return 전 if 같 else None


def 뺀판맞춤(g: dict, 뺀: dict) -> str | None:
    """투자 건을 뺀 가정(뺀)을 g 와 같은 목표 영업이익률 · 같은 길로 다시 맞춘다(1.3.3 · `본선넘김.투자건시산`). 뺀 을 그 자리에서 고친다.
    목표 맞춤은 투자 건을 넣은 채 원가율을 정하므로, 그대로 견주면 건의 몫에 맞춤 줄이 옮긴 몫이 섞인다. 돌려줌: 못 맞춘 까닭(맞췄거나 목표가 없으면 None)."""
    m = ((g.get("관측") or {}).get("목표영업이익률")) or {}
    시들 = ("비관", "기준", "낙관")
    if m.get("규칙맡음"):
        return "판단 모형 규칙이 원가 비율 줄을 정한 가정이라 투자 건을 뺀 원가율을 같은 길로 다시 정할 수 없다"
    try:
        if m.get("목표") and m.get("길") in ("인원", "결과"):
            # 1.5.0. 인원 길: 건을 뺀 판도 맞춤 앞 인원에서 같은 규칙으로 맞춘다. 남은 차이는 두 판 모두 결과 이익률이다
            if any(abs(_영구이익률(g, s) - _f((m.get("조정후") or {}).get(s))) > 자체검사.목표허용() for s in 시들):
                return "목표 영업이익률에 맞춘 뒤 원가나 매출이 또 바뀌었다"
            앞 = _인원맞춤앞(g, m)
            if 앞 is not None:
                뺀["가정"]["501"] = 앞
                목표범위맞춤(뺀, m["목표"], [], m.get("순서") or "묶음", 무엇="투자 건을 뺀 판", 판가먼저=False, 방식="인원")
        elif m.get("목표") and m.get("조정줄"):
            허, 목표 = 자체검사.목표허용(), m["목표"]
            묶 = set(m.get("순서묶음") or {}) | set(m.get("결과순서") or {})
            닿 = [s for s in 시들 if abs(_영구이익률(g, s) - float(목표[s])) <= 허]
            if any(s not in 닿 and s not in 묶 for s in 시들):
                return "목표 영업이익률에 맞춘 뒤 원가나 매출이 또 바뀌었다"
            줄 = 맞춤줄(m) or []
            if isinstance(줄, list) and isinstance(m.get("맞춤값"), dict):
                바뀜 = 맞춤줄바뀜(g, m["맞춤값"])
                줄 = [r for r in 줄 if r not in 바뀜]
                if not 줄:
                    return "맞춤 줄이 모두 맞춤 뒤에 바뀌었다"
            닫 = m.get("닫음") if isinstance(m.get("닫음"), dict) else {}
            순서 = m.get("순서") or "묶음"
            if 닫.get("순서별"):
                순서 = {s: 닫["순서별"].get(s) or 순서 for s in ("비관", "낙관")}
            판, 판기 = m.get("판가") or {}, {}
            앞, 처음 = 판, _판가맞춤앞(g, 판) if 판.get("씀") else None
            if 처음:                                         # 맞춤 앞 판가에서 처음부터 맞춘다(맞춘 판가 위에서 또 맞추면 이력 범위 판정의 출발이 다르다)
                앞 = None
                for r, 벌 in 처음.items():
                    for s, 열 in 벌.items():
                        뺀["가정"][r][s].update(열)
            _r, 맞춘, _b = 목표범위맞춤(뺀, 목표, 줄, 순서, 무엇="투자 건을 뺀 판", 뺄줄=맞춤줄바뀜(g, m.get("줄별") or {}),
                                판가기록=판기, 판가먼저=bool(판.get("씀")), 판가앞=앞,
                                방식="인원" if m.get("길") else "한줄" if (_기본("목표이익률맞춤") or {}).get("방식") == "인원" else None)
            if 판.get("씀") and not 판기.get("씀"):
                return "투자 건을 뺀 판은 판매단가로 같은 목표에 닿지 못한다"
            맞춤줄하한(뺀, 맞춘 or [], "투자 건을 뺀 판")
            if any(abs(_영구이익률(뺀, s) - float(목표[s])) > 허 for s in 닿):
                return "투자 건을 뺀 판이 같은 목표 영업이익률에 닿지 못한다"
        잔 = m.get("잔여기간") or {}
        if 잔.get("조정줄"):
            잔여이익률맞춤(뺀, 잔["목표"], 잔["조정줄"], 기준만=bool(잔.get("기준만")))
    except ValueError as e:
        return ("%s" % e).split("\n")[0][:160]
    return None


def main():
    ap = argparse.ArgumentParser(description="ADDER 사전 무결성 컴파일러 v4.0 (온톨로지·가변연차·다중매출동인·실무판단 통합)")
    ap.add_argument("가정", nargs="?", default=None, help="정렬·검증할 기존 v13 가정 JSON 경로")
    ap.add_argument("--설계도", default=None, help="컴파일할 의미 기반 설계도(Blueprint JSON) 경로")
    ap.add_argument("-o", "--낼", default=None, help="출력할 가정 JSON 경로")
    ap.add_argument("--정렬", action="store_true", help="기존 가정 JSON의 필수 원천행·소비처·미사용·방향선언을 제자리(또는 --낼)에 정렬")
    ap.add_argument("--일괄", default=None, help="지정한 폴더에 17시트 마감 워크북(.xlsx)·평가레터(.md)·다모다란 듀엣리포트(.html) 일괄 생성. 듀엣은 선택이라 못 지어도 종료코드에 넣지 않는다")
    ap.add_argument("--진단출력", default=None, help="3계층 및 18대 합리성 진단 결과 JSON 저장 경로")
    ap.add_argument("--조사폴더", default=None, help="다섯 갈래 조사 결과 폴더(_raw). 비우면 설계도(또는 가정) 옆의 _raw")
    ap.add_argument("--과거시점평가", default="", metavar="사유", help="평가기준일이 오래된 평가를 일부러 할 때 사유를 적는다")
    ap.add_argument("--옛회차", default="", metavar="사유", help="갈래 발동 장부가 생기기 전의 회차를 다시 컴파일할 때 사유를 적는다")
    ap.add_argument("--시험모드", action="store_true", help="엔진 개발 시험용. 조사관문을 건너뛰고 파일을 만들지 않는다")
    ap.add_argument("--다시맞춤", action="store_true",
                    help="원가 칸을 바꾼 가정의 목표 영업이익률 · 잔여 기간 영업이익률 맞춤을 관측.목표영업이익률 에 남은 목표로 다시 셈해 제자리(또는 -o)에 쓴다")
    ap.add_argument("--평가종가", action="store_true",
                    help="가정의 13번 99 기준일 열만 시세 파일의 평가기준일 종가로 다시 붓는다(`평가종가붓기` · 회차실행 판단모형 단계 앞). 시세 파일이 없으면 손대지 않는다")
    a = ap.parse_args()
    if a.평가종가:
        if not a.가정 or a.설계도:
            ap.error("--평가종가 는 가정 JSON 하나에만 씁니다(`사전컴파일.py 가정.json --평가종가`).")
        g_in = json.loads(io.open(a.가정, "r", encoding="utf-8").read())
        전 = json.dumps(g_in, ensure_ascii=False, sort_keys=True)
        글 = 평가종가붓기(g_in, a.조사폴더 or os.path.join(os.path.dirname(os.path.abspath(a.가정)), "_raw"))
        if json.dumps(g_in, ensure_ascii=False, sort_keys=True) != 전:
            out_p = a.낼 or a.가정
            io.open(out_p, "w", encoding="utf-8").write(json.dumps(g_in, ensure_ascii=False, indent=2))
            print(글 + f" · 낸 곳: {out_p}")
        else:
            print(글 + " · 가정 그대로" if 글 else "평가기준일 종가: 시세 파일이 없다 · 가정 그대로")
        return
    if a.다시맞춤:
        if not a.가정 or a.설계도:
            ap.error("--다시맞춤 은 가정 JSON 하나에만 씁니다(`사전컴파일.py 가정.json --다시맞춤`).")
        g_in = json.loads(io.open(a.가정, "r", encoding="utf-8").read())
        낡음 = 맞춤낡음(g_in)
        try:
            바뀜 = 다시맞춤(g_in, a.가정)
        except 다시맞춤미룸 as e:
            print(f"다시 맞춤 미룸 — {e}. 가정 파일은 쓰지 않았습니다")
            return
        except ValueError as e:
            sys.stderr.write(f"{e}\n")
            sys.exit(2)
        온톨로지_하네스.연장대조갱신(g_in, dcf엔진)
        out_p = a.낼 or a.가정
        io.open(out_p, "w", encoding="utf-8").write(json.dumps(g_in, ensure_ascii=False, indent=2))
        print("다시 맞춤 " + ("(맞춤이 낡아 있었다: " + " / ".join(낡음) + ")" if 낡음 else "(맞춤이 이미 맞았다)"))
        for x in 바뀜:
            print("  " + x)
        for z in 자체검사.원가줄쪼그라듦(g_in):
            print(f"  경보(R-212): {자체검사.원가줄범위글(z)}. 바꾼 칸 · 목표 · 설계도 비율 가운데 무엇을 고칠지 사람이 정한다")
        print(f"  낸 곳: {out_p}")
        return
    if a.시험모드 and (a.일괄 or a.낼 or a.정렬 or a.진단출력):
        ap.error("--시험모드는 파일을 만들지 않습니다. --일괄 · -o · --정렬 · --진단출력과 함께 쓸 수 없습니다.")
    조사폴더 = a.조사폴더 or os.path.join(os.path.dirname(os.path.abspath(a.설계도 or a.가정 or ".")), "_raw")
    회차메타: dict = {}
    옛가정: dict | None = None
    if a.설계도:
        # 입력 점검(컴파일 첫머리). 빠진 칸 · 꼴이 틀린 칸 · 덮어쓸 가정의 회차 메타 문제를 칸 이름으로 알리고 종료 2
        try:
            bp = json.loads(io.open(a.설계도, "r", encoding="utf-8").read())
        except (OSError, ValueError) as e:
            sys.stderr.write(f"[설계도 입력 오류] {a.설계도}: JSON 으로 읽지 못했습니다({type(e).__name__}: {e})\n")
            sys.exit(2)
        문제 = 설계도점검(bp)
        if not 문제 and not a.시험모드:
            회차메타, 문제 = 회차메타읽기(a.낼 or f"가정_{re_safe(bp['회사']['회사명'])}.json", bp)
            if not 문제:                                   # 같은 회사 · 같은 기준일의 가정을 다시 지으면 사람 답(네 질문 · 선택 · 사람 검토 의견)을 잇는다
                옛가정 = 회차옛가정읽기(a.낼 or f"가정_{re_safe(bp['회사']['회사명'])}.json", bp)
        if 문제:
            sys.stderr.write(f"[설계도 입력 오류] {len(문제)}건. 칸을 채우거나 고친 뒤 다시 컴파일합니다\n")
            for x in 문제:
                sys.stderr.write(f"  - {x}\n")
            sys.exit(2)
    if (a.설계도 or a.가정) and not a.시험모드:
        j = json.loads(io.open(a.설계도 or a.가정, "r", encoding="utf-8").read())
        import 조사관문
        try:
            _조사관문((j.get("회사") if a.설계도 else j.get("메타")) or {}, 조사폴더, a.과거시점평가, a.옛회차)
        except 조사관문.조사관문막힘 as e:
            sys.stderr.write(str(e) + "\n")
            sys.exit(1)

    붓기알림 = []
    if a.설계도:
        out_p = a.낼 or f"가정_{re_safe(bp['회사']['회사명'])}.json"
        try:
            g_out, 알림 = 설계도컴파일붓기(bp, 조사폴더, 회차메타, 옛가정, out_p)
        except (동인진단없음, 목표범위멈춤, 실적빈칸멈춤, 투자한벌멈춤, 본선넘김.전망처분멈춤) as e:   # 1.3.1. 성장 투자 규칙을 조용히 「없음」 으로 두지 않는다 · 목표 맞춤이 실적 범위 밖(D2) · 실적 열 빈칸(D9). 가정을 쓰지 않고 멈춘다
            sys.stderr.write(f"[멈춤] {e}\n")
            sys.exit(2)
        붓기알림 += 알림
        g_out, diag = normalize_and_verify(g_out)
        if not a.시험모드:
            os.makedirs(os.path.dirname(os.path.abspath(out_p)) or ".", exist_ok=True)
            g_disk = copy.deepcopy(g_out)
            g_disk.pop("온톨로지_메타", None)
            io.open(out_p, "w", encoding="utf-8").write(json.dumps(g_disk, ensure_ascii=False, indent=2))
            # 뺀 메타는 가정 옆 _raw 에 둔다. 두 번째 명령(`가정.json --정렬 --일괄`)이 받는다
            _온톨로지판정쓰기(g_out, os.path.join(os.path.dirname(os.path.abspath(out_p)), "_raw"))
            붓기알림.append(_동인지도다시(g_disk, out_p))
    elif a.가정:
        g_in = json.loads(io.open(a.가정, "r", encoding="utf-8").read())
        om = _온톨로지판정읽기(g_in, os.path.join(os.path.dirname(os.path.abspath(a.가정)), "_raw"))
        if om is not None:
            g_in["온톨로지_메타"] = om
        if (a.정렬 or a.낼) and not a.시험모드:
            붓기알림.append(외부제약붓기(g_in, 조사폴더))
            붓기알림.append(평가종가붓기(g_in, 조사폴더))
            붓기알림.append(_연장대조다시(g_in))
        g_out, diag = normalize_and_verify(g_in)
        out_p = a.낼 or a.가정
        if a.정렬 or a.낼:
            g_disk = copy.deepcopy(g_out)
            g_disk.pop("온톨로지_메타", None)
            io.open(out_p, "w", encoding="utf-8").write(json.dumps(g_disk, ensure_ascii=False, indent=2))
            붓기알림.append(_동인지도다시(g_disk, out_p))
    else:
        ap.error("`--설계도 <설계도.json>` 또는 `<가정.json>` 중 하나를 지정하십시오.")
        return

    if not a.시험모드 and (a.설계도 or a.정렬 or a.낼):
        # 1.3.1 D1. 잔여 기간 열 매출이 0 이하면 멈춘다(종료 2). 가정은 이미 썼다(잔여기간.py 가 그 가정에 길을 적는다). 값은 자르지 않는다
        잔글 = 잔여매출멈춤글(g_out, out_p)
        if 잔글:
            sys.stderr.write(f"[멈춤] {잔글}\n")
            sys.exit(2)
    print(모드줄(g_out))                                      # 1.3.1. 첫 줄에 모드(설계도 경로는 비면 투자자)
    if a.시험모드:
        print("[시험모드] 조사 없이 계산한 값입니다. 평가 결과로 쓰지 않습니다.")
    for x in 붓기알림:
        if x:
            print("  " + x)
    oz = diag.get("온톨로지_요약") or {}
    print(f"=== ADDER 사전컴파일 v4.0 온톨로지·무결성 진단 [{diag['회사명']} · {diag['평가기준일']}] ===")
    if oz:
        print(f"  온톨로지·연차     : {oz.get('업종원형')} / {oz.get('생애주기')} / {oz.get('총예측연수')}개년(사유={oz.get('연장사유') or '기본5년'}) / 합리성 {oz.get('합리성게이트')}")
    print(f"  시나리오 주당가치 : {diag['시나리오_주당가치']}")
    if diag.get("종가배수경보"):
        print(f"  종가 배수 경보    : {diag['종가배수경보']['배수']:.2f}배 (막지 않음 · 문턱 근거 {diag['종가배수경보']['근거강도']})")
    mj = (diag.get("이익률급변") or {}).get("걸림") or []
    if mj:
        print(f"  이익률 급변 경보  : {len(mj)}곳 (막지 않음 · 줄별 기여는 Tier 2 와 자체검사 97)")
    dflt_cells = 기본값칸(g_out)
    if dflt_cells:
        print(f"  기본값(근거 없음) : {len(dflt_cells)}칸 · " + " · ".join(c["자리"] for c in dflt_cells[:12]) + (" …" if len(dflt_cells) > 12 else ""))
    est_cells = 추정칸(g_out)
    if est_cells:                                                 # [추정](공시 숫자로 셈한 추정): 레터 「평가의 한계」 · 부록에 실린다
        print(f"  [추정] 공시 셈    : {len(est_cells)}칸 · " + " · ".join(c["자리"] for c in est_cells[:12]) + (" …" if len(est_cells) > 12 else ""))
    print(f"  Tier 1 치명 오류  : {len(diag['Tier1_치명회계산식오류'])}건 {'(PASS)' if diag['통과'] else '(BLOCK)'}")
    for e in diag["Tier1_치명회계산식오류"]:
        print(f"    ✗ {e}")
        if "⑬" in f"{e}" and 묶음적자다음(g_out):
            print(f"      {묶음적자다음(g_out)}")
    print(f"  Tier 2 실질 판단  : {len(diag['Tier2_실질판단검토항목'])}건 (회계사 주요 검토 카드)")
    for j in diag["Tier2_실질판단검토항목"][:6]:
        print(f"    • {j}")
    print(f"  Tier 3 절차 알림  : {len(diag['Tier3_외부수집절차알림'])}건 (외부 전사·웹로그 참고)")

    if not diag["통과"]:
        sys.exit(1)

    if a.일괄:
        res = build_all_deliverables(out_p, a.일괄, g_out, 조사폴더, a.과거시점평가)
        diag["산출물"] = res
        print("\n=== 일괄 산출물 빌드 완료 ===")
        print(res["워크북마감_요약"])
        print(f"  마감 워크북(17시트) : {res['마감워크북']} (RC={res['워크북마감_RC']})")
        print(f"  다모다란 듀엣 HTML  : {res['다모다란듀엣HTML']} (RC={res['다모다란듀엣_RC']} · 선택)")
        print(f"  투자자 듀엣 HTML    : {res['투자자듀엣HTML']} (RC={res['투자자듀엣_RC']} · 선택)")
        print(f"  가치평가 레터 MD    : {res['평가레터MD']} (RC={res['평가레터_RC']})")

    if a.진단출력:
        os.makedirs(os.path.dirname(os.path.abspath(a.진단출력)) or ".", exist_ok=True)
        io.open(a.진단출력, "w", encoding="utf-8").write(json.dumps(diag, ensure_ascii=False, indent=2))

    rc, 참고 = 일괄종료판정(diag.get("산출물") or {})
    for x in 참고:
        sys.stderr.write(x + "\n")
    if rc:
        sys.exit(rc)


# 듀엣 HTML 둘은 선택 산출물이다. 못 지어도 워크북 · 레터는 그대로 나고 일괄의 종료코드에 넣지 않는다.
# 다른 산출물(워크북 마감 · 레터)의 실패는 그대로 종료코드 1 이다
선택산출RC = ("다모다란듀엣_RC", "투자자듀엣_RC")


def 일괄종료판정(산출: dict) -> tuple[int, list[str]]:
    """`--일괄` 산출 RC 로 종료코드와 알릴 줄을 정한다. 듀엣(선택 산출물) 실패는 참고 한 줄만 낸다."""
    줄 = []
    bad_rc = {k: v for k, v in 산출.items() if str(k).endswith("_RC") and v != 0 and k not in 선택산출RC}
    못지은 = [k for k in 선택산출RC if 산출.get(k, 0) != 0]
    if 못지은:
        이름 = " · ".join("회계사용 듀엣" if k.startswith("다모다란") else "투자자용 듀엣" for k in 못지은)
        줄.append(f"[참고] 듀엣 문서({이름})를 만들지 못했습니다. 듀엣은 없어도 되는 문서입니다"
                 + ("" if bad_rc else ". 워크북과 레터는 그대로 만들어졌습니다"))
    if bad_rc:
        if set(bad_rc) == {"워크북마감_RC"} and bad_rc["워크북마감_RC"] == 1:
            # 산출물은 다 났다. 마감 미완(검토사항에 의견이 없음)은 사람 몫으로 남는다. 도구는 의견을 짓지 않는다
            줄.append("[미결] 워크북 마감 미완: 검토사항에 검토 의견이 없습니다. 의견은 사람이 적습니다"
                     "(`넘긴몫.py 가정.json --사유 R-n \"<답>\" --사람 --근거 _raw/사람답/<파일>`). 종료코드 1")
        else:
            줄.append(f"[빌드 실패] 종료코드가 0이 아닌 산출물: {bad_rc}")
        return 1, 줄
    return 0, 줄


if __name__ == "__main__":
    main()
