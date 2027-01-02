# -*- coding: utf-8 -*-
"""동종명단: 베타를 잴 비슷한 회사 명단을 정해진 규칙으로 자르고, 같은 날 다시 돌리면 같은 명단을 쓴다(C2 갈래 도구).

하는 일
    1. 국내: C1 접점 「유」 가운데 매출이 대상의 1/5 ~ 5배이고 재고 ÷ 매출이 「재고비배」 안인 곳을 가까운 차례로 「국내최대곳」 까지(본값 조건에 걸린 곳은 건너뜀)
    2. 해외: 같은 업종 줄의 미국 상장사. 같은 매출 띠(평가기준일 환율), 156주 이상 상장, 「해외최대곳」 까지. 합이 「최소곳」 밑이면 넓힌 띠의 C1 핵심으로 보충
    3. 사업 판정 유 · 무: 해당 부문 매출이 절반 이상이면 유, 안 밝히면 첫 단락의 주된 제품. 근거 문장을 남긴다
    4. 뺀 회사도 까닭과 남긴다. 고치기는 사람 또는 공시 근거를 든 AI(`고치기 --출처`)
    5. 해외 자료를 못 받으면 멈춘다(종료 3). 사람 답 파일(「고름: 국내만」)이 있을 때만 `--해외없이 "까닭"`, 레터에 표지
    저장: 공용 캐시 `동종명단/<국가>_<종목>_<평가기준일>_<재무기준일>.json`(명단과 까닭만, 「쌓기: 끔」 이면 안 씀). 숫자는 `갭해석설정.json` 「베타보강」

    python 스크립트/동종명단.py 찾기   --폴더 <평가 폴더>                     # 같은 날 명단이 있으면 _raw/peers/동종명단.json 에 놓는다
    python 스크립트/동종명단.py 후보   --폴더 <평가 폴더> --후보표 후보표_해외보강.json   # 해외 후보를 자르고 판정 틀(_raw/peers/해외후보_판정.json)을 짓는다
    python 스크립트/동종명단.py 확정   --폴더 <평가 폴더> --표 βU_국내.json --표 βU_해외.json [--못잼 코드=까닭] [--해외없이 "까닭"]
    python 스크립트/동종명단.py 고치기 --폴더 <평가 폴더> --까닭 "…" --출처 "사람답 파일 · 접수번호와 표" --넣기 키,키

종료: 0 썼다 · 1 덜 됐다(더 재거나 판정할 회사를 찍는다 · 찾기는 저장한 명단 없음) · 2 입력 오류 · 3 해외 자료가 없어 멈춤
"""
from __future__ import annotations

import argparse
import glob
import io
import json
import math
import os
import re
import sys
import time

여기 = os.path.dirname(os.path.abspath(__file__))
if 여기 not in sys.path:
    sys.path.insert(0, 여기)

import βU본값 as 본  # noqa: E402
import 앵커읽기 as 앵  # noqa: E402
import 핵심표본읽기 as 읽개  # noqa: E402

꼴 = "동종명단/1"
이름 = "동종명단.json"
판정이름 = "해외후보_판정.json"
답꼬리 = "_해외동종.md"                                        # 사람 답 파일 `_raw/사람답/<날짜>_해외동종.md`


def _읽(p):
    try:
        with io.open(p, encoding="utf-8-sig") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def _쓰(p, d):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    임 = "%s.%d.임시" % (p, os.getpid())
    with io.open(임, "w", encoding="utf-8") as f:
        f.write(json.dumps(d, ensure_ascii=False, indent=1) + "\n")
    os.replace(임, p)


def 규칙값():
    s = 본._보강설정()
    return {"국내최대곳": int(s["국내최대곳"]), "해외최대곳": int(s["해외최대곳"]), "동종매출배": float(s["동종매출배"]),
            "부문매출몫": float(s["주력부문매출몫"]), "최소주": int(본.문턱["최소주"]), "최소곳": int(s["동종최소곳"]), "넓힘배": float(s["최소곳넓힘배"]),
            "직접경쟁순도": float(s["직접경쟁순도"]), "재고비배": float(s["재고비배"]), "재고비바닥": float(s["재고비바닥"])}


def 열쇠짓기(h):
    """C1 핵심표본 머리에서 {국가, 종목, 평가기준일, 재무기준일} 을 뽑는다. 하나라도 없으면 ValueError(다른 날의 명단과 섞이지 않게)."""
    종 = ("%s" % (h.get("종목코드") or h.get("티커") or h.get("대상") or "")).strip().upper()
    T, F = 본._날8(h.get("평가기준일")), 본._날8(h.get("재무기준일"))
    if not 종 or not T or not F:
        raise ValueError("C1 핵심표본 머리에 종목코드(티커) · 평가기준일 · 재무기준일이 다 있어야 한다")
    return {"국가": "KR" if 종.isdigit() else "US", "종목": 종.zfill(6) if 종.isdigit() else 종, "평가기준일": T, "재무기준일": F}


def 저장자리(열):
    공 = os.environ.get("DCF_공용캐시") or os.environ.get("DCF_SHARED_CACHE") or os.path.join(os.path.expanduser("~"), ".dcf캐시")
    return os.path.join(공, "동종명단", "%s_%s_%s_%s.json" % (열["국가"], 열["종목"].replace("/", "-").replace(":", "-"), 열["평가기준일"], 열["재무기준일"]))


def 저장본(열):
    """같은 열쇠 · 같은 규칙 값으로 지은 명단만. 돌려줌: (명단 또는 None, 까닭)."""
    d = _읽(저장자리(열))
    if not isinstance(d, dict) or d.get("형식") != 꼴 or d.get("열쇠") != 열:
        return None, "저장한 명단이 없다"
    if d.get("규칙") != 규칙값():
        return None, "저장한 명단이 다른 규칙 값으로 지어졌다"
    return d, None


def 해외답(폴더):
    """「해외 자료 없이 갈까요」 에 사람이 한 답 가운데 마지막 것. 돌려줌: ({고름: 국내만 | 고침, 파일, 시각}, None) 또는 (None, 까닭). 파일이 없으면 까닭도 None.
    파일 꼴은 다른 사람 답과 같다(「받은 시각:」 줄 · 「## 원문」 절). 거기에 「고름: 국내만」 이나 「고름: 고침」 한 줄을 더 적는다."""
    import 닫힘판정                                           # noqa: PLC0415
    있 = sorted(glob.glob(os.path.join(glob.escape(os.path.join(폴더, 닫힘판정.사람답폴더)), "*" + 답꼬리)), key=lambda p: (os.path.getmtime(p), p))
    if not 있:
        return None, None
    근, 왜 = 닫힘판정.사람근거짓기(있[-1], 폴더)
    if not 근:
        return None, 왜
    with io.open(있[-1], encoding="utf-8") as f:
        머 = f.read().partition("## 원문")[0]
    고 = re.search(r"^고름:\s*(국내만|고침)\s*$", 머, re.M)
    if not 고:
        return None, "%s 의 「## 원문」 앞에 「고름: 국내만」 이나 「고름: 고침」 줄이 없다" % 근["파일"]
    return {"고름": 고.group(1), "파일": 근["파일"], "시각": os.path.getmtime(있[-1])}, None


def 답쓰임(폴더, 답):
    """그 답으로 C2 를 이미 재개했나. 돌려줌: "새것" · "도는중"(재개한 C2 가 아직 안 끝났다) · "썼음"(다시 쓰지 않는다).
    상태 파일의 시각만 보면 재개한 C2 가 파일을 다시 쓰지 않았을 때 답이 늘 새것으로 남는다. 그래서 발동 장부에서 C2 가 끝나거나 멈춘 때와도 견준다.
    장부가 없으면 재개했는지 알 수 없다. 관문이 그 답을 찍을 때마다 `_raw/다시돌기.jsonl` 에 세고 `발동장부.다시돌기상한` 만큼 찍은 뒤에는 쓴 답으로 본다."""
    import 발동장부                                           # noqa: PLC0415
    raw = os.path.join(폴더, "_raw")
    if 답["시각"] <= os.path.getmtime(os.path.join(raw, "peers", "C2_상태.json")):
        return "썼음"
    줄들 = 발동장부.장부읽기(raw, 발동장부.설정읽기())
    if 줄들 is not None:
        if any("C2" in q["표식"] and q["마지막시작"] > 답["시각"] for q in 발동장부.도는판(줄들)):
            return "도는중"
        return "썼음" if any("C2" in q["표식"] and (q["끝"] or 0) >= 답["시각"] for q in 발동장부.발동목록(줄들)) else "새것"
    길 = "해외답:%s:%.3f" % (답["파일"], 답["시각"])
    if len(발동장부.다시돌기줄(raw, 길)) >= 발동장부.다시돌기상한:
        return "썼음"
    발동장부.다시돌기적기(raw, 길, "사람의 답(고름: %s)으로 C2 재개를 찍음" % 답["고름"])
    return "새것"


def 물음글(폴더):
    """C2 가 해외 자료가 없어 `멈춤` 으로 끝났으면 본선이 할 일(줄 목록), 아니면 []. 답이 없으면 사람에게 물을 한 줄, 답이 있으면 그 답으로 재개하는 법이다.
    답 하나로 재개는 한 번이다(`답쓰임`). 재개하고도 또 멈췄으면 사람에게 새로 묻는다. 조사관문이 찍는다."""
    p = os.path.join(폴더, "_raw", "peers", "C2_상태.json")
    상 = _읽(p)
    if not isinstance(상, dict) or not ("%s" % (상.get("status") or "")).strip().startswith("멈춤"):
        return []
    답, 왜 = 해외답(폴더)
    쓰임 = 답쓰임(폴더, 답) if 답 else None
    if 쓰임 == "도는중":
        return ["[할 일] 사람의 답(%s · 고름: %s)으로 재개한 C2 가 아직 끝나지 않았다. 다시 재개하지 않고 `python3 스크립트/발동장부.py 기다리기` 로 기다린다" % (답["파일"], 답["고름"])]
    if 쓰임 == "새것":
        return ["[할 일] 사람의 답(%s · 고름: %s)을 실어 C2 갈래를 재개한다. %s" % (답["파일"], 답["고름"],
                "`동종명단.py 확정 --해외없이 \"사람이 말한 까닭\"` 을 주고 뒤의 병합과 요약까지 마친다" if 답["고름"] == "국내만" else
                "해외 후보부터 다시 받는다. 또 받지 못하면 status 를 멈춤으로 두고 사유를 고쳐 적은 뒤 끝낸다")]
    낸 = ["[물을 것] 사람에게 한 줄을 묻는다. 답 없이 국내 회사만으로 가지 않고 C2 갈래를 재개하지 않는다",
         "  해외의 비슷한 회사 자료를 받지 못했습니다(까닭: %s). 자료를 받을 수 있게 고칠까요, 국내 회사만으로 갈까요?" % " ".join(("%s" % (상.get("사유") or "까닭을 적지 않았다")).split())[:300],
         "  답은 `_raw/사람답/<날짜>%s` 에 적는다. 「받은 시각: YYYY-MM-DD HH:MM」 · 「고름: 국내만」 또는 「고름: 고침」(고친 뒤에 적는다) · 「## 원문」 아래 사람의 말 그대로. 그 뒤 조사관문을 다시 돌린다" % 답꼬리]
    if 쓰임 == "썼음":
        낸.append("  앞서 받은 답(%s · 고름: %s)은 다시 쓰지 않는다. 새 답을 받아 적는다" % (답["파일"], 답["고름"]))
    return 낸 + (["  적은 답을 읽지 못했다: %s" % 왜] if 왜 else [])


def _거리(배):
    return abs(math.log(배)) if isinstance(배, (int, float)) and 배 > 0 else None


def 띠밖(배, 규):
    """매출 띠(대상의 1/n ~ n배 · 양 끝 포함) 밖이면 까닭 글, 안이면 None. 국내와 해외가 함께 쓴다."""
    if not isinstance(배, (int, float)):
        return "매출을 확인하지 못함"
    끝 = 규["동종매출배"]
    if 1 / 끝 * (1 - 1e-12) <= 배 <= 끝 * (1 + 1e-12):
        return None
    배글 = "%.2f배" % 배 if 배 >= 0.01 else "%.4f배" % 배
    return "매출이 대상의 %s(5분의 1 ~ 5배 밖)" % 배글 if 끝 == 5 else "매출이 대상의 %s(1/%g ~ %g배 밖)" % (배글, 끝, 끝)


def 재고비(폴더, 고유, 해):
    """fs 캐시 사업보고서(연결, 없으면 별도)의 재고자산 ÷ 매출. 줄이 없거나 못 읽으면 None."""
    for 구 in ("CFS", "OFS"):
        L = (_읽(os.path.join(폴더, "_raw", "peers", "fs", "%s_%s_11011_%s.json" % (고유, 해, 구))) or {}).get("list")
        매 = 앵.매출한해(L)[0] if L else None
        if 매:
            재 = [앵._수(x)[0] or 0 for x in L if x.get("sj_div") == "BS" and (x.get("account_id") == "ifrs-full_Inventories" or 앵.이름맞춤(x.get("account_nm")) == "재고자산")]
            return 재[0] / 매 if 재 else None
    return None


def 국내차례(h, 규=None, 폴더=None):
    """C1 접점 「유」 를 매출 거리 차례로(없으면 핵심 전원 · 표지). 국내 대상은 국내 상장 · 매출 띠 · 재고 구조로 거른다. 돌려줌: (차례, 표지, 뺀 것)."""
    규 = 규 or 규칙값()
    국 = 열쇠짓기(h)["국가"]
    해, 바 = h.get("싼층연도"), 규["재고비바닥"]
    대재 = 재고비(폴더, (_읽(os.path.join(폴더, "_raw", "dart_기업개황.json")) or {}).get("corp_code"), 해) if 폴더 else None
    못 = []
    def 재밖(x):  # noqa: E306
        p = 재고비(폴더, x["고유"], 해) if 대재 is not None and x["고유"] else None
        못.extend([1] if p is None and 대재 is not None else [])
        배 = max(p, 바) / max(대재, 바) if p is not None else 1
        return None if 1 / 규["재고비배"] <= 배 <= 규["재고비배"] else "재고 ÷ 매출 %.3f · 대상 %.3f(재고 구조가 %.1f배 다름)" % (p, 대재, max(배, 1 / 배))
    대상매출 = h.get("대상_매출액_억")
    모, 본것 = [], set()
    for 묶 in ("핵심", "예비", "몫밖_유"):
        for x in h.get(묶) or []:
            k = 읽개.열쇠(x)
            if not k or k in 본것 or not isinstance(x, dict) or (국 == "KR" and 읽개.시장(x) == "US"):
                continue
            본것.add(k)
            거, 매 = x.get("로그거리"), x.get("매출액_억")
            배 = 매 / 대상매출 if 대상매출 and isinstance(매, (int, float)) and 매 > 0 else None
            if not isinstance(거, (int, float)) and 배:
                거 = _거리(배)
            거 = 거 if isinstance(거, (int, float)) else None
            모.append({"열쇠": k, "회사명": x.get("회사명") or k, "로그거리": 거, "매출배": 배 if 배 or 거 is None else math.exp(거),
                      "유": ("%s" % (x.get("사업접점") or "")).strip().startswith("유") or 묶 == "몫밖_유", "핵심": 묶 == "핵심", "고유": x.get("고유번호")})
    유 = [x for x in 모 if x["유"]]
    표지 = None
    if not 유:
        유, 표지 = [x for x in 모 if x["핵심"]], "사업 접점 「유」 로 확인한 회사가 없어 C1 핵심 전원을 썼다"
    유.sort(key=lambda x: (x["로그거리"] is None, x["로그거리"] or 0.0, x["열쇠"]))
    밖 = [dict(x, 까닭=왜) for x in 유 for 왜 in [국 == "KR" and (띠밖(x["매출배"], 규) or 재밖(x))] if 왜]
    뺄 = {x["열쇠"] for x in 밖}
    붙 = ("재고 필터 못 씀(대상 재무 없음)" if 대재 is None else "재고 못 읽은 곳 %d" % len(못) if 못 else None) if 국 == "KR" else None
    return [x for x in 유 if x["열쇠"] not in 뺄], " · ".join(x for x in (표지, 붙) if x) or None, 밖


def 대상매출달러(h, peers, 기준일):
    """대상 매출(원)을 평가기준일 매매기준율로 달러로. 돌려줌: (달러, 환율 기록) 또는 (None, 까닭)."""
    억 = h.get("대상_매출액_억")
    환 = 본.환율표(peers, 기준일)
    원 = ((환 or {}).get("원화당") or {}).get("USD")
    if not isinstance(억, (int, float)) or 억 <= 0:
        return None, "C1 핵심표본에 대상 매출(대상_매출액_억)이 없다"
    if not 원:
        return None, "평가기준일 환율 파일(peers/환율_%s.json)이 없다. peer_환율.py 를 먼저 돌린다" % 본._날8(기준일)
    return 억 * 1e8 / 원, {"USDKRW": 원, "고시일": (환.get("고시일") or {}).get("USD"), "출처": 환.get("출처")}


def 해외틀(h, peers, 후보행들, 옛=None, 규=None):
    """미국 사슬 후보표의 행들로 해외 후보 판정 틀을 짓는다. 매출 배수는 후보표의 것을 쓰지 않고 다시 센다."""
    규 = 규 or 규칙값()
    열 = 열쇠짓기(h)
    달, 환 = 대상매출달러(h, peers, 열["평가기준일"])
    if 달 is None:
        raise ValueError(환)
    옛판 = {("%s" % x.get("티커")).upper(): x for x in (옛 or {}).get("회사") or []}
    안, 밖, 본것 = [], [], set()
    for x in 후보행들:
        t = ("%s" % (x.get("티커") or "")).strip().upper()
        if not t or t in 본것:
            continue
        본것.add(t)
        배 = x["매출"] / 달 if isinstance(x.get("매출"), (int, float)) and x["매출"] > 0 else None
        줄 = {"티커": t, "회사명": x.get("회사명") or t, "매출": x.get("매출"), "매출기간": x.get("매출기간"), "매출배": 배, "로그거리": _거리(배), "상장경과년": None if x.get("상장경과하한") else x.get("상장경과년")}
        왜 = 해외자름(줄, 규)
        if 왜:
            밖.append(dict(줄, 까닭=왜))
            continue
        앞 = 옛판.get(t) or {}
        안.append(dict(줄, **{k: 앞.get(k) for k in ("부문매출몫", "주된제품", "근거문장", "출처")}))
    안.sort(key=lambda x: (x["로그거리"], x["티커"]))
    return {"형식": "해외후보판정/1", "열쇠": 열, "대상매출_USD": 달, "환율": 환,
            "적는법": "차례대로 연차보고서를 읽고 적는다. 해당 사업 부문의 매출 ÷ 회사 매출을 부문매출몫(0~1)에. 부문 매출을 안 밝히면 비우고 사업 설명 첫 단락의 주된 제품이 "
                    "대상과 같은 사업이면 주된제품 = 유, 아니면 무. 근거문장(원문 그대로)과 출처는 늘 적는다. 회귀 값을 보기 전에 적는다",
            "회사": 안, "뺌": 밖}


def 해외자름(x, 규):
    """매출 띠 밖이거나 상장 156주 미만이 뚜렷하면 까닭 글(경계는 `채우기` 가 표본 주 수로 본다)."""
    밖 = 띠밖(x.get("매출배"), 규)
    if 밖:
        return 밖
    if isinstance(x.get("상장경과년"), (int, float)) and x["상장경과년"] + 0.1 < 규["최소주"] / 52:       # 0.1 은 후보표가 소수 첫째 자리로 적은 반올림 몫
        return "상장한 지 %.1f년(%d주 미만)" % (x["상장경과년"], 규["최소주"])
    return None


def 접점(x, 규):
    """해외 후보 사업 판정 「유」 · 「무」 · None(안 적음). 부문 매출 몫이 있으면 그 숫자가 정한다."""
    if not ("%s" % (x.get("근거문장") or "")).strip():
        return None
    몫 = x.get("부문매출몫")
    if isinstance(몫, (int, float)) and not isinstance(몫, bool):
        return "유" if 몫 >= 규["부문매출몫"] else "무"
    return x.get("주된제품") if x.get("주된제품") in ("유", "무") else None


def _걸림(z, 규):
    """βU 표의 한 행이 본값 조건에 걸리는 까닭 글 또는 None."""
    까 = [("%s" % c) for c in z.get("본값제외") or []]
    if not 까 and isinstance(z.get("표본주"), (int, float)) and z["표본주"] < 규["최소주"]:
        까 = ["표본 %d주 < %d주" % (z["표본주"], 규["최소주"])]
    if not 까 and not isinstance(z.get("βU_본"), (int, float)):
        까 = ["베타를 세우지 못함"]
    return " · ".join(까) or None


def 채우기(차례, 행표, 최대, 규, 판정=None, 못잼=None):
    """차례대로 「최대」 곳까지 채운다. 돌려줌: (든 것, 뺀 것, 더 잴 곳, 판정할 곳). 앞 차례를 못 쟀거나 판정하지 않았으면 그 자리를 비워 두고 알린다."""
    든, 뺀, 잴, 물 = [], [], [], []
    for x in 차례:
        if len(든) + len(잴) + len(물) >= 최대:
            break
        k = x.get("열쇠") or x["티커"]
        줄 = {"열쇠": k, "회사명": x.get("회사명") or k, "로그거리": x.get("로그거리")}
        if 판정 is not None:
            g = 판정(x)
            if g is None:
                물.append(줄)
                continue
            if g == "무":
                뺀.append(dict(줄, 까닭="사업이 다름: %s" % ("%s" % x["근거문장"]).strip()[:200]))
                continue
            줄["까닭"] = ("%s" % x["근거문장"]).strip()[:200]
        z = 행표.get(k)
        if z is None and k in (못잼 or {}):
            뺀.append(dict(줄, 까닭="재료를 받지 못함: %s" % 못잼[k]))
            continue
        if z is None:
            잴.append(줄)
            continue
        왜 = _걸림(z, 규)
        (뺀 if 왜 else 든).append(dict(줄, 까닭=왜) if 왜 else 줄)
    return 든, 뺀, 잴, 물


def 짓기(h, 판정파일, 표들, 못잼=None, 해외없이=None, 폴더=None):
    """돌려줌: (명단 또는 None, 덜 된 것 글 목록, 멈춤 까닭 또는 None)."""
    규, 열 = 규칙값(), 열쇠짓기(h)
    행표 = {}
    for d in 표들:
        for z in (d or {}).get("표") or []:
            k = 읽개.열쇠(z)
            if k:
                행표.setdefault(k, z)
    차, 표지, 띠밖들 = 국내차례(h, 규, 폴더)
    든, 뺀, 잴, _ = 채우기(차, 행표, 규["국내최대곳"], 규, None, 못잼)
    덜 = ["베타를 더 잰다(국내): %s" % ", ".join("%s(%s)" % (x["회사명"], x["열쇠"]) for x in 잴)] if 잴 else []
    낸 = {"형식": 꼴, "열쇠": 열, "만든날": time.strftime("%Y-%m-%d"), "규칙": 규, "국내": 든, "국내표지": 표지, "해외": [], "뺌": [dict(x, 자리="국내") for x in 뺀] + [{k: x[k] for k in ("열쇠", "회사명", "로그거리", "까닭")} | {"자리": "국내"} for x in 띠밖들],
         "해외상태": "해당 없음(대상이 미국 상장사)" if 열["국가"] == "US" else "채움", "해외없음까닭": None, "고침": []}
    if 열["국가"] == "US":
        해외없이 = None
    elif 해외없이:
        낸.update({"해외상태": 없이상태, "해외없음까닭": 해외없이})
    else:
        if not isinstance(판정파일, dict) or 판정파일.get("형식") != "해외후보판정/1" or 판정파일.get("열쇠") != 열:
            return None, 덜, "해외 후보 판정 파일(peers/%s)이 없거나 다른 날의 것이다" % 판정이름
        후 = 판정파일.get("회사") or []
        밖 = [x for x in 후 if 해외자름(x, 규)]                     # 손으로 넣은 줄도 같은 띠로 본다
        후 = sorted((x for x in 후 if not 해외자름(x, 규)), key=lambda x: (x["로그거리"], x["티커"]))
        든2, 뺀2, 잴2, 물 = 채우기(후, 행표, 규["해외최대곳"], 규, lambda x: 접점(x, 규), 못잼)
        if 물:
            덜.append("사업 판정을 적는다(해외): %s" % ", ".join("%s(%s)" % (x["회사명"], x["열쇠"]) for x in 물))
        if 잴2:
            덜.append("베타를 더 잰다(해외): %s" % ", ".join("%s(%s)" % (x["회사명"], x["열쇠"]) for x in 잴2))
        받지못한 = [x for x in 뺀2 if x["까닭"].startswith("재료를 받지 못함")]
        if not 덜 and not 든2 and (받지못한 or not (후 or 판정파일.get("뺌"))):
            return None, 덜, "해외 후보의 자료를 한 곳도 받지 못했다(%s)" % (받지못한[0]["까닭"] if 받지못한 else "해외 후보가 0곳이다")
        낸.update({"해외": 든2, "환율": 판정파일.get("환율"), "대상매출_USD": 판정파일.get("대상매출_USD")})
        if not 든2:
            낸["해외상태"] = "조건에 맞는 곳 없음"
        낸["뺌"] += [dict(x, 자리="해외") for x in 뺀2] + [{"열쇠": x["티커"], "회사명": x.get("회사명"), "로그거리": x.get("로그거리"), "까닭": x.get("까닭") or 해외자름(x, 규), "자리": "해외"}
                                                   for x in (판정파일.get("뺌") or []) + 밖]
    옛든 = 낸["국내"] + 낸["해외"]
    if not 덜 and len(옛든) < 규["최소곳"]:  # 합이 「최소곳」 밑이면 든 곳은 두고, 아직 없는 C1 핵심 「유」 를 「최소곳넓힘배」 로 넓힌 띠 안에서 가까운 차례로 모자란 만큼 보충
        있 = {x["열쇠"] for x in 옛든}
        핵 = [x for x in 국내차례(dict(h, 예비=[], 몫밖_유=[]), dict(규, 동종매출배=규["넓힘배"] * 규["동종매출배"]), 폴더)[0] if x["유"] and x["열쇠"] not in 있]
        든3, 뺀3, 잴3, _ = 채우기(핵, 행표, 규["최소곳"] - len(옛든), 규, None, 못잼)
        덜 += ["베타를 더 잰다(C1 핵심): %s" % ", ".join("%s(%s)" % (x["회사명"], x["열쇠"]) for x in 잴3)] if 잴3 else []
        새 = {x["열쇠"] for x in 든3 + 뺀3}
        낸.update(국내=낸["국내"] + 든3, 국내표지=" · ".join(x for x in ("명단이 %d곳 밑이라 C1 핵심을 넓힌 띠로 보충했다" % 규["최소곳"] if 든3 else None, 낸["국내표지"]) if x) or None,
                 뺌=[x for x in 낸["뺌"] if x["열쇠"] not in 새] + [dict(x, 자리="핵심") for x in 뺀3])
    return (None if 덜 else 낸), 덜, None


없이상태 = "자료 없음(사람이 그대로 가라고 함)"


def 저장본대로(옛, 표들, 해외없이=None):
    """같은 날 정한 명단이 있을 때의 `확정`. 돌려줌: (명단, 멈춤 까닭 또는 None). 해외 회사를 한 곳도 못 쟀으면 멈춘다. 해외 없이 가면 국내 몫은 그대로 두고 해외 몫만 비운다."""
    if 옛["열쇠"]["국가"] == "US":
        return 옛, None
    if 해외없이:
        return dict(옛, 해외=[], 뺌=옛["뺌"] + [dict(x, 자리="해외", 까닭="해외 자료 없이 감: " + 해외없이) for x in 옛["해외"]], 해외상태=없이상태, 해외없음까닭=해외없이), None
    잰 = {읽개.열쇠(z) for d in 표들 for z in d.get("표") or []}
    if 옛["해외"] and not 잰 & {x["열쇠"] for x in 옛["해외"]}:
        return 옛, "같은 날 정한 명단의 해외 회사(%s)를 한 곳도 재지 못했다" % ", ".join(x["열쇠"] for x in 옛["해외"])
    return 옛, None


def 쌓아도되나(폴더, 국가):
    """공개 자료로만 하는 평가일 때만 공용 캐시에 남긴다(`쌓기.성격정하기` 와 같은 판정). 모르거나 이용자가 쌓기를 껐으면 남기지 않는다."""
    import 쌓기                                               # noqa: PLC0415
    if 쌓기.꺼졌나(폴더):
        return False, 끔글
    값, 까닭 = 쌓기.성격정하기(os.path.join(폴더, "_raw"), 국가)
    return 값 == "공개", 까닭


끔글 = "이용자가 「평가 설정」 에서 쌓기를 껐다"


def 놓기(폴더, 명, 저장=True):
    _쓰(os.path.join(폴더, "_raw", "peers", 이름), 명)
    글 = "썼다: _raw/peers/%s · 국내 %d곳 · 해외 %d곳(%s)" % (이름, len(명["국내"]), len(명["해외"]), 명["해외상태"])
    if 저장 and 명.get("해외없음까닭"):
        return 글 + " · 해외 자료가 없는 명단이라 저장하지 않는다(다음에 자료를 받으면 새로 뽑는다)"
    if 저장:
        되, 까닭 = 쌓아도되나(폴더, 명["열쇠"]["국가"])
        if not 되:
            return 글 + " · 공용 캐시에는 남기지 않음(%s)" % 까닭
        _쓰(저장자리(명["열쇠"]), 명)
        글 += " · 같은 날 다시 돌리면 이 명단을 쓴다"
    return 글


def 명단열쇠(명):
    """βU 표의 핵심 행과 견줄 회사 키 집합(동종명단의 국내 몫). 동종명단이 아니면 None 이고 부르는 쪽이 C1 핵심[] 을 쓴다(`판단모형` · `βU요약`)."""
    return {x["열쇠"] for x in 명.get("국내") or []} if isinstance(명, dict) and 명.get("형식") == 꼴 else None


def main(argv=None):
    ap = argparse.ArgumentParser(description="베타를 잴 비슷한 회사 명단을 규칙대로 자르고 같은 날에는 그대로 쓴다", allow_abbrev=False)
    sub = ap.add_subparsers(dest="명령", required=True)
    for 명 in ("찾기", "후보", "확정", "고치기"):
        s = sub.add_parser(명, allow_abbrev=False)
        s.add_argument("--폴더", default=None, help="평가 폴더(안 주면 환경변수 DCF_RUN_ROOT, 없으면 스크립트의 부모)")
        if 명 == "후보":
            s.add_argument("--후보표", action="append", default=[], required=True, help="sec_peer_사슬 --단계 후보표 산출(_raw/peers 아래 이름)")
        if 명 == "확정":
            s.add_argument("--표", action="append", default=[], required=True, help="βU 산출(국내 · 해외. _raw/peers 아래 이름)")
            s.add_argument("--못잼", action="append", default=[], help="시세나 재무를 받지 못한 회사 「코드=까닭」")
            s.add_argument("--해외없이", default=None, help="사람이 해외 자료 없이 가라고 한 까닭. 사람 답 파일(_raw/사람답/<날짜>_해외동종.md)이 있어야 한다")
        if 명 == "고치기":
            s.add_argument("--까닭", required=True)
            s.add_argument("--출처", required=True)
            s.add_argument("--넣기", default="")
    a = ap.parse_args(argv)
    폴더 = a.폴더 or os.environ.get("DCF_RUN_ROOT") or os.path.dirname(여기)
    peers = os.path.join(폴더, "_raw", "peers")
    h = _읽(os.path.join(peers, "핵심표본.json"))
    if not isinstance(h, dict):
        print("입력 오류: C1 산출(_raw/peers/핵심표본.json)이 없다")
        return 2
    길 = lambda x: x if os.path.isabs(x) else os.path.join(peers, x)            # noqa: E731
    try:
        열 = 열쇠짓기(h)
        import 쌓기                                           # noqa: PLC0415
        옛, 왜 = (None, 끔글) if 쌓기.꺼졌나(폴더) else 저장본(열)
        if a.명령 == "찾기":
            if not 옛:
                print("%s. 규칙대로 새로 뽑는다" % 왜)
                차, 표지, 밖 = 국내차례(h, None, 폴더)
                print("국내 차례(가까운 매출 순): %s%s" % (", ".join("%s(%s)" % (x["회사명"], x["열쇠"]) for x in 차) or "없음", " · " + 표지 if 표지 else ""))
                if 밖:
                    print("명단에 넣지 않는 국내 회사: %s. 띠를 넓히지 않는다. 해외가 채우고, 최소곳 밑일 때만 C1 핵심으로 보충한다" % ", ".join("%s(%s · %s)" % (x["회사명"], x["열쇠"], x["까닭"]) for x in 밖))
                return 1
            print(놓기(폴더, 옛, 저장=False) + " · %s 에 정한 같은 날의 명단이다. 새로 고르지 않는다" % 옛.get("만든날"))
            print("잴 회사: %s" % ", ".join(x["열쇠"] for x in 옛["국내"] + 옛["해외"]))
            return 0
        if a.명령 == "후보":
            행들 = []
            for p in a.후보표:
                d = _읽(길(p))
                if not isinstance(d, dict):
                    raise ValueError("후보표를 읽을 수 없다: %s" % p)
                행들 += d.get("행") or []
            틀 = 해외틀(h, peers, 행들, _읽(길(판정이름)))
            _쓰(길(판정이름), 틀)
            print("썼다: _raw/peers/%s · 띠 안 %d곳(가까운 순: %s) · 뺌 %d곳" % (판정이름, len(틀["회사"]), ", ".join(x["티커"] for x in 틀["회사"]) or "없음", len(틀["뺌"])))
            모름 = [x["티커"] for x in 틀["뺌"] if x["매출배"] is None]
            if 모름:
                print("매출을 확인하지 못해 뺀 %d곳: %s%s. 대상과 규모가 비슷할 수 있는 회사가 있으면 sec_peer_사슬.py --단계 싼층 으로 매출을 채우고 다시 돌린다" % (
                    len(모름), ", ".join(모름[:20]), " …" if len(모름) > 20 else ""))
            return 0
        if a.명령 == "고치기":
            명 = _읽(os.path.join(peers, 이름))
            if not isinstance(명, dict) or 명.get("열쇠") != 열:
                raise ValueError("고칠 명단(_raw/peers/%s)이 없다" % 이름)
            넣 = [x.strip().upper() for x in a.넣기.split(",") if x.strip()]
            if not 넣 or set(넣) & {x["열쇠"] for x in 명["국내"] + 명["해외"]}:
                raise ValueError("넣기를 확인한다")
            for k in 넣:
                명["뺌"] = [x for x in 명["뺌"] if x["열쇠"] != k]
                명["국내" if k.isdigit() or 열["국가"] == "US" else "해외"].append({"열쇠": k, "회사명": k, "로그거리": None, "까닭": "넣음: " + a.까닭})
            if 명["해외"]:
                명.update({"해외상태": "채움", "해외없음까닭": None})
            명.setdefault("고침", []).append({"날짜": time.strftime("%Y-%m-%d"), "넣기": 넣, "까닭": a.까닭, "출처": a.출처})
            print(놓기(폴더, 명))
            return 0
        표들 = [_읽(길(p)) for p in a.표]
        if any(not isinstance(d, dict) for d in 표들):
            raise ValueError("βU 표를 읽을 수 없다: %s" % ", ".join(p for p, d in zip(a.표, 표들) if not isinstance(d, dict)))
        if a.해외없이 and 열["국가"] != "US":
            답, 까 = 해외답(폴더)
            if not 답 or 답["고름"] != "국내만":
                raise ValueError("--해외없이 는 사람이 국내 회사만으로 가라고 답한 뒤에만 쓴다. %s" % (까 or ("마지막 답(%s)은 「고침」 이다" % 답["파일"] if 답 else "사람의 답 파일(_raw/사람답/<날짜>%s)이 없다" % 답꼬리)))
        못 = dict(x.split("=", 1) for x in a.못잼 if x.partition("=")[2].strip())
        if 옛:
            (명, 멈), 덜 = 저장본대로(옛, 표들, a.해외없이), []
        else:
            명, 덜, 멈 = 짓기(h, _읽(길(판정이름)), 표들, 못, a.해외없이, 폴더)
        if 명:
            거 = {*h.get("선언", {}).get("경로4", ())} - {x["열쇠"] for x in 명["국내"] + 명["뺌"] if x.get("까닭", 1)}
            if 거 - 못.keys():
                raise ValueError("거론 %s 명단 밖(--못잼 코드=까닭)" % sorted(거))
            명["뺌"] += [{"열쇠": k, "까닭": 못[k], "자리": "국내"} for k in 거]
    except ValueError as e:
        print("입력 오류: %s" % e)
        return 2
    for x in 덜:
        print(x)
    if 멈:
        print("멈춤: %s. 국내 회사만으로 가지 않는다. SEC 연락처(SEC_CONTACT_EMAIL)와 접속을 확인하고, 그래도 안 되면 사람에게 그대로 갈지 묻는다"
              "(그대로 가면 --해외없이 \"까닭\" · 레터에 그 사실이 실린다)" % 멈)
        return 3
    if 명 is None:
        return 1
    if 옛 and not 멈:
        print("%s 에 정한 같은 날의 명단이다. 새로 고르지 않는다" % 옛.get("만든날"))
    print(놓기(폴더, 명, 저장=not 옛 or bool(a.해외없이)))
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
