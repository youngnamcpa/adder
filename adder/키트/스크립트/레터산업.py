# -*- coding: utf-8 -*-
"""레터 본편 「업황과 경쟁」 절. 산업을 먼저 풀고, 그래서 매출을 어떻게 보았는지는 절 끝 표 하나로 모은다.

소제목 여섯(무엇을 파나, 시장, 수요, 좋을 때와 나쁠 때, 경쟁, 값)과 글자 하한은 `산업절설정.json` 에 있다. 글은 원고 묶음 G7 이 쓴다.

원고의 꼴
    Narrative.절글.업황 · 절글.경쟁   [{"요소": 산업구조 · 시장 · 수요동력 · 사이클 / 경쟁 · 판가전가, "글": 문단}]. 가정 번호와 가정 값은 쓰지 않는다
    관측.시장규모                     [{"시장", "지역": 국내 · 세계 · 그 밖, "정의", "금액": {"2024년": "7조 1,244억원"}, "증가율": {"2024년": "15.9%"}, "출처"}]
                                      금액을 밝히지 않은 자료는 증가율만 적는다. 여러 해의 연평균이면 {"2022~2027년": "11.0%"}
    관측.경쟁[]                       경쟁사 줄에 "소개"(어떤 회사인가), 외국 회사면 "해외": true, 대상회사 줄에 "점유율정의"
    관측.산업  {"출처": {요소: 글},
               "확인불가": {요소: {"까닭", "찾은곳"}},
               "규제표": [{"이름", "내용", "시행시기", "사는고객", "닿는매출구분", "출처"}] 또는 {"해당없음": 까닭, "찾은곳": 글},
               "판가이력": [{"날짜", "누가", "무엇", "폭", "뒤매출", "뒤이익률", "출처"}] 또는 {"확인불가": 까닭, "찾은곳": 글},
               "시장없음": {"세계" · "국내" · "세해": 까닭}, "해외경쟁사없음": 까닭, "고유명사": [회사 · 제품 이름],
               "가정연결": [{"알게된것", "요소", "가정": [번호], "반영": 글}],
               "재료도착": [{"재료": [번호], "처리": 실음 · 부록 · 버림 · 잘못읽음, …}]}

재료는 공시 문단(`산업재료.py`)과 매출 조사의 시장 · 경쟁 · 규제 칸이다. 공시에 규제나 세계 시장의 크기 · 증가율이 있으면 그 줄을 비울 수 없다."""
from __future__ import annotations

import io
import json
import os
import re

import 레터회사 as C

자리 = "관측.산업"
머리말 = "업황과 경쟁"
처리들 = C.처리들 + ("잘못읽음",)
아는칸 = ("출처", "확인불가", "규제표", "판가이력", "시장없음", "해외경쟁사없음", "고유명사", "가정연결", "재료도착")
규제칸 = (("이름", "제도"), ("내용", "무엇을 시키나"), ("시행시기", "언제부터"), ("사는고객", "누가 돈을 쓰나"), ("닿는매출구분", "달라지는 매출"), ("출처", "출처"))
판가칸 = (("날짜", "언제"), ("누가", "누가"), ("무엇", "무엇의 값을"), ("폭", "얼마나"), ("뒤매출", "그 뒤 매출"), ("뒤이익률", "그 뒤 이익률"), ("출처", "출처"))
시장제목 = "시장 크기와 증가율"
규제제목 = "수요를 바꾸는 제도와 규제"
판가제목 = "값을 올리거나 내린 이력"
연결제목 = "산업에서 알게 된 것과 매출 가정"
_글 = C._글


def 설정():
    with io.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "산업절설정.json"), encoding="utf-8") as f:
        return json.load(f)


def _관(가정):
    return 가정.get("관측") if isinstance(가정, dict) and isinstance(가정.get("관측"), dict) else {}


def 원고(가정):
    v = _관(가정).get("산업")
    return v if isinstance(v, dict) else {}


def _칸글(v):
    return " · ".join(_칸글(x) for x in v) if isinstance(v, list) else _글("%s" % v if v is not None else "")


def _줄들(v):
    return [x for x in v if isinstance(x, dict)] if isinstance(v, list) else []


# ══════════════════════════════════════════════════════════ 원고 읽기

def 조각들(가정, 설=None):
    """[(소제목 키, 절글 키, 차례, 조각)]. 옛 요소 이름은 새 소제목에 댄다. 표 조각과 모르는 요소는 뺀다."""
    설 = 설 or 설정()
    N = 가정.get("Narrative") if isinstance(가정.get("Narrative"), dict) else {}
    절글 = N.get("절글") if isinstance(N.get("절글"), dict) else {}
    아는, 낸 = {x["키"] for x in 설["칸"]}, []
    for k in ("업황", "경쟁"):
        for i, x in enumerate(절글.get(k) if isinstance(절글.get(k), list) else []):
            y = x if isinstance(x, dict) else {"글": x}
            요 = y.get("요소")
            요들 = 요 if isinstance(요, list) else [요]
            키 = next((e for e in (설["옛요소"].get(z, z) if isinstance(z, str) else None for z in 요들) if e in 아는), None)
            if not isinstance(y.get("표"), dict):
                낸.append((키 or ("수요동력" if k == "업황" else "경쟁"), k, i, y))
    return 낸


def 칸글들(가정, 키, 설=None):
    return [_글(x.get("글")) for q, _k, _i, x in 조각들(가정, 설) if q == 키 and _글(x.get("글"))]


def 비운요소(가정):
    """확인 불가로 비운 요소들(까닭과 찾은 곳을 다 적은 것만)."""
    v = 원고(가정).get("확인불가")
    하 = 설정()["까닭하한"]
    return {k for k, x in (v if isinstance(v, dict) else {}).items() if isinstance(x, dict) and all(len(_글(x.get(y))) >= 하 for y in ("까닭", "찾은곳"))}


_돈마디 = re.compile(r"\s*(\d[\d,]*(?:\.\d+)?)\s*(천|백|십)?\s*(조|억|만)?(?:\s*(billion|million|trillion|bn|mn|tn)(?![A-Za-z]))?", re.I)
_작은배 = {"천": 1e3, "백": 1e2, "십": 1e1, None: 1.0}
_돈배 = {"조": 1e12, "억": 1e8, "만": 1e4, "trillion": 1e12, "tn": 1e12, "billion": 1e9, "bn": 1e9, "million": 1e6, "mn": 1e6}
_화폐 = (("원", r"원|KRW|₩"), ("달러", r"달러|불|USD|\$"), ("유로", r"유로|EUR|€"), ("위안", r"위안|CNY|RMB"), ("엔", r"엔|JPY|¥"), ("파운드", r"파운드|GBP|£"))
_셈단위 = re.compile(r"\s*(?:원|달러|불|유로|엔|위안|파운드|USD|KRW|EUR|JPY|CNY|GBP|대|톤|개|명|건|장|척|[kMGT]Wh?|TEU|CGT|DWT)", re.I)


def _한금액(t):
    """(값, 마지막 자리의 반, 끝난 자리). 「1조 2천억」 · 「95,704백만」 · 「110.5 billion」. 단위를 못 읽으면 None."""
    합, 작, 반, 끝, 열린 = 0.0, 0.0, 0.0, 0, False
    while True:
        m = _돈마디.match(t, 끝)
        if not m:
            break
        if 열린 and not 작배:                                  # 단위 없는 수 뒤에 또 수가 온다
            return None
        작배, 큰 = m.group(2), (m.group(4) or m.group(3) or "").lower() or None
        배 = _작은배[작배]
        작 += float(m.group(1).replace(",", "")) * 배
        자리 = 배 * 10.0 ** -len(m.group(1).partition(".")[2]) / 2
        끝, 열린 = m.end(), 큰 is None
        if 큰:
            합, 작, 반 = 합 + 작 * _돈배[큰], 0.0, 자리 * _돈배[큰]
        else:
            반 = 자리
    if not 끝 or (열린 and not _셈단위.match(t, 끝)):
        return None
    return 합 + 작, 반, 끝


def 금액읽기(글):
    """시장 크기 글 → {"값", "반": 적은 자릿수의 반, "단위": 화폐나 대 · 톤(안 적었으면 빈 글), "소수": 소수로 적었나}. 「3조~4조원」 은 가운데 값이고 폭을 「반」 에 넣는다. 단위를 못 읽으면 None."""
    t = re.sub(r"\([^)]*\)", "", "%s" % (글 or ""))
    t = re.sub(r"['’]?(?:19|20)?\d{2}\s*년(?:\s*\d{1,2}\s*월)?(?:\s*말)?", " ", t)      # 「2024년 7조원」 의 해
    m = re.search(r"\d", t)
    if not m:
        return None
    앞, t = t[:m.start()], t[m.start():]
    물 = re.match(r"(\d[\d,.]*[\s천백십조억만]*(?:원|달러|불)?)\s*[~∼–-]\s*(?=\d)", t)
    뒤 = _한금액(t[물.end():]) if 물 else None
    if 물:
        왼 = 물.group(1).strip()
        꼬 = re.match(r"[\d,.]+\s*([천백십조억만]*)", t[물.end():]).group(1)
        왼값 = _한금액(왼 if re.search("[조억만]", 왼) else re.sub(r"\s", "", 왼) + 꼬 + "원")
        if not 뒤 or not 왼값 or 왼값[0] >= 뒤[0]:
            return None
        한 = ((왼값[0] + 뒤[0]) / 2, (뒤[0] - 왼값[0]) / 2 + 뒤[1], 물.end() + 뒤[2])
    else:
        한 = _한금액(t)
    if not 한 or re.match(r"\s*(?:%|퍼센트|배)", t[한[2]:]):
        return None
    곁, 셈 = 앞 + " " + t[한[2]:한[2] + 8], _셈단위.match(t, 한[2])
    return {"값": 한[0], "반": 한[1], "단위": next((k for k, 식 in _화폐 if re.search(식, 곁)), 셈.group(0).strip() if 셈 else ""), "소수": bool(물) or bool(re.search(r"\.\d", t[:한[2]]))}


def 큰수(글):
    """「7조 1,244억원」 → 7124400000000. 못 읽으면 None."""
    x = 금액읽기(글)
    return x and x["값"]


def _해(k):
    m = re.fullmatch(r"\s*((?:19|20)\d{2})\s*년?\s*(?:\(?\s*(?:예상|전망|추정)\s*\)?)?\s*", "%s" % k)
    return int(m.group(1)) if m else None


def _기간해(k):
    """「2022~2027년(연평균)」 → (2022, 2027). 여러 해를 묶은 증가율의 이름이다."""
    m = re.fullmatch(r"\s*((?:19|20)\d{2})\s*년?\s*[~∼–-]\s*((?:19|20)\d{2})\s*년?\s*(?:\(?[^()\d]*\)?)?\s*", "%s" % k)
    return (int(m.group(1)), int(m.group(2))) if m and int(m.group(1)) < int(m.group(2)) else None


def _퍼(글):
    m = re.search(r"([-−+]?)\s*(\d[\d,]*(?:\.\d+)?)\s*%", "%s" % (글 or ""))
    if not m:
        return None
    v = float(m.group(2).replace(",", "")) / 100
    return -v if m.group(1) in ("-", "−") or re.search(r"감소|줄", "%s" % 글) else v


def 연도줄인가(x):
    """해마다의 금액이나 증가율이 있는 줄. 크기를 밝히지 않은 자료는 증가율만으로 선다."""
    return isinstance(x, dict) and any(isinstance(x.get(k), dict) and x[k] for k in ("금액", "증가율"))


def _금액칸(x):
    return x["금액"] if isinstance(x.get("금액"), dict) else {}


def _증가율맞나(앞, 뒤, 해수, 퍼, 오차):
    """적은 증가율이 두 금액에서 나올 수 있나. 금액의 자릿수만큼 넓힌 (낮은 값, 높은 값) 안이면 참."""
    셈 = lambda a, b: (b / a) ** (1.0 / 해수) - 1 if a > 0 and b > 0 else None      # noqa: E731
    낮, 높 = 셈(앞[0] + 앞[1], 뒤[0] - 뒤[1]), 셈(앞[0] - 앞[1], 뒤[0] + 뒤[1])
    return (낮 is None or 퍼 >= 낮 - 오차) and (높 is None or 퍼 <= 높 + 오차)


def 연도줄걸림(x, 설):
    """시장 연도 표 한 줄의 걸린 까닭(없으면 빈 글). 적은 증가율은 두 해 금액으로 다시 셈해 맞댄다. 오차는 적은 금액의 자릿수로 넓힌다."""
    시 = 설["시장"]
    빈 = [k for k in ("시장", "지역", "정의", "출처") if not _글(x.get(k))]
    if 빈:
        return "%s 이 비었다" % " · ".join(빈)
    if x["지역"] not in 시["지역"]:
        return "지역은 %s 가운데 하나다" % " · ".join(시["지역"])
    증 = x.get("증가율") if isinstance(x.get("증가율"), dict) else {}
    금칸 = _금액칸(x)
    모 = [k for k in 금칸 if _해(k) is None] + [k for k in 증 if _해(k) is None and _기간해(k) is None]
    if 모:
        return "연도로 읽지 못하는 칸 「%s」(「2024년」 · 「2026년(전망)」 처럼 적는다. 여러 해의 연평균 증가율은 「2022~2027년」)" % 모[0]
    읽 = {k: 금액읽기(v) for k, v in 금칸.items()}
    못 = [v for k, v in 금칸.items() if not 읽[k]]
    if 못:
        return "금액의 수나 단위를 읽지 못하는 칸 「%s」(「1조 2,000억원」 · 「957억달러」 처럼 적는다. 모르는 해는 적지 않는다)" % 못[0]
    if any(_퍼(v) is None for v in 증.values()):
        return "증가율에 수가 없는 칸이 있다(모르는 해는 적지 않는다)"
    단 = sorted({r["단위"] for r in 읽.values()} - {""})
    if len(단) > 1:
        return "한 줄에 단위가 섞였다(%s). 한 단위로 적거나 줄을 가른다" % " · ".join(단)
    고운 = min((r["반"] for r in 읽.values()), default=0.0)       # 「1조원」 의 자릿수는 같은 줄에서 가장 곱게 적은 칸을 따른다
    금 = {_해(k): (r["값"], r["반"] if r["소수"] else min(r["반"], 고운)) for k, r in 읽.items()}
    for k, v in 증.items():
        앞해, 뒤해 = (_해(k) - 1, _해(k)) if _해(k) else _기간해(k)
        if 앞해 in 금 and 뒤해 in 금 and not _증가율맞나(금[앞해], 금[뒤해], 뒤해 - 앞해, _퍼(v), 시["증가율오차"]):
            return "%s 증가율 %s 이 두 해 금액으로 셈한 값 %.1f%% 와 다르다. 정의가 다른 두 자료면 줄을 가른다" % (k, v, ((금[뒤해][0] / 금[앞해][0]) ** (1.0 / (뒤해 - 앞해)) - 1) * 100)
    return ""


# ══════════════════════════════════════════════════════════ 재료와 요건

def 공시재료(폴더):
    d = C._읽기(os.path.join(폴더, "_raw", "산업재료.json")) if 폴더 else None
    return d if isinstance(d, dict) else {}


def 재료들(폴더, 설=None):
    """도착표가 셀 재료 [{"번호", "이름", "글", …}]. 공시 문단과 매출 조사의 시장 · 경쟁 · 규제 칸이다."""
    설 = 설 or 설정()
    if not 폴더:
        return []
    낸 = [{"번호": x["번호"], "이름": (x.get("제목") or x["글"])[:60], "글": x["글"][:160], "줄": x.get("줄"), "칸": x["칸"], "세계": bool(x.get("세계")),
            **{k: True for k in ("금액", "세계금액") if x.get(k)}}
         for x in 공시재료(폴더).get("문단") or []]
    조 = C.조사재료(폴더, {"조사칸": 설["조사칸"]}, 카드=False)
    크기 = (C._읽기(os.path.join(폴더, "_raw", "매출스트림_웹조사.json")) or {}).get("market_size") if any(x["번호"].startswith("조사:market_size:") for x in 조) else None
    for x in 조:                                               # 시장 크기 조사에 금액이 있나(증가율만 찾은 줄도 있다)
        if x["번호"].startswith("조사:market_size:"):
            y = 크기[int(x["번호"].rsplit(":", 1)[1])]
            if _금액칸(y) or re.search(설["돈꼴"], _칸글(y.get("값"))):
                x["금액"] = True
    return 낸 + 조


def 요건(맥):
    설, 폴 = 설정(), C.회차(맥)
    재 = 재료들(폴, 설)
    return {"자리": 자리, "절": "업황", "꼴": "산업절", "묶음": "G7",
            "무엇": "산업 절의 표와 재료 도착표, 여섯 소제목(%s)의 글자 하한(공백 뺀 산문: %s). 글은 절글.업황 · 절글.경쟁 에 요소를 달아 쓰고 가정 번호와 가정 값은 쓰지 않는다. "
                    "가정은 「가정연결」 표에 모은다. 모은 재료 %d건은 하나도 빠짐없이 적는다. 번호는 `--원고요건 --json` 의 이 줄 「재료」 에 있고 공시 문단 전체는 `_raw/산업재료.json` 에 있다" % (
                        " · ".join(x["소제목"] for x in 설["칸"]), " · ".join("%s %d" % (x["키"], x["하한"]) for x in 설["칸"]), len(재)),
            "칸": [{k: x[k] for k in ("키", "절글", "소제목", "하한", "무엇")} for x in 설["칸"]],
            "재료": 재, "공시없음": 공시재료(폴).get("없음") or {},
            "공시칸": sorted({설["공시칸요소"][x["칸"]] for x in 재 if x.get("칸")})}


def 꼴걸림(v):
    """넣기가 보는 꼴. 없으면 빈 글."""
    if not isinstance(v, dict):
        return "{칸: 값} 객체로 적는다"
    모름 = [k for k in v if not k.startswith("_") and k not in 아는칸]
    if 모름:
        return "모르는 칸 %s(칸은 %s)" % (" · ".join(모름), " · ".join(아는칸))
    for k in ("출처", "확인불가", "시장없음"):
        if k in v and not isinstance(v[k], dict):
            return "%s 는 {이름: 값} 객체다" % k
    for k in ("규제표", "판가이력"):
        if k in v and not isinstance(v[k], dict) and not (isinstance(v[k], list) and all(isinstance(x, dict) for x in v[k])):
            return "%s 는 줄 목록이거나 {해당없음 · 확인불가: 까닭, 찾은곳} 이다" % k
    for k in ("가정연결", "재료도착"):
        if k in v and not (isinstance(v[k], list) and all(isinstance(x, dict) for x in v[k])):
            return "%s 는 객체 목록이다" % k
    if "고유명사" in v and not (isinstance(v["고유명사"], list) and all(isinstance(x, str) for x in v["고유명사"])):
        return "고유명사는 이름 목록이다"
    return ""


def _비움(v, 하한):
    """표를 비운 까닭이 다 섰나. 비우지 않았으면 None, 모자라면 False."""
    빈 = C.빈까닭(v)
    return None if not 빈 else len(빈[1]) >= 하한 and len(_글(v.get("찾은곳"))) >= 하한


def _살아있는(재료, 도착):
    """원고가 잘못 뽑혔다고(까닭과 원문 자리를 적어) 물린 재료를 뺀 것."""
    하 = 설정()["까닭하한"]
    물 = {b for x in _줄들(도착) if x.get("처리") == "잘못읽음" and all(len(_글(x.get(k))) >= 하 for k in ("까닭", "원문자리"))
         for b in (x.get("재료") if isinstance(x.get("재료"), list) else [x.get("재료")])}
    return [x for x in 재료 if x["번호"] not in 물]


def _표걸림(이름, v, 칸들, 재료있음, 설, 실림):
    빔 = _비움(v, 설["까닭하한"])
    if 빔 is not None:
        if 재료있음:
            return ["%s: 모은 재료에 있는데 비웠다(%s). 매출에 잇지 못하면 줄을 두고 그렇다고 적는다" % (이름, " · ".join(재료있음[:3]))]
        if not 빔:
            return ["%s: 비운 까닭과 찾은 곳을 저마다 %d자 이상 적는다" % (이름, 설["까닭하한"])]
        return [] if 실림(C.빈까닭(v)[1]) and 실림(_글(v["찾은곳"])) else ["%s: 비운 까닭이나 찾은 곳이 문체 검수에 걸린다" % 이름]
    줄 = _줄들(v)
    if not 줄:
        return ["%s 이 비었다(찾지 못했으면 까닭과 찾은 곳을 적는다)" % 이름]
    걸 = []
    for i, x in enumerate(줄):
        빈 = [k for k, _h in 칸들 if not _칸글(x.get(k))]
        못 = [k for k, _h in 칸들 if k not in 빈 and not 실림(_칸글(x[k]))]
        if 빈 or 못:
            걸.append("%s %d번 줄: %s" % (이름, i + 1, " · ".join((["빈 칸 " + " · ".join(빈)] if 빈 else []) + (["문체 검수에 걸리는 칸 " + " · ".join(못)] if 못 else []))))
    return 걸


def _이름꼴(s):
    return re.sub(r"\s|\([^)]*\)|㈜|주식회사", "", s or "")


def 전문어걸림(글, 앞글="", 이름들=(), 설=None):
    """글에 처음 나오는데 풀이가 없는 전문어들. 앞글(먼저 읽힌 글)에 풀이가 있으면 지난다."""
    전 = (설 or 설정())["전문어"]
    아는 = set(전["아는말"])
    이 = " ".join(이름들)
    후 = []
    for m in list(re.finditer(전["약어꼴"], 글)) + [m for w in 전["말"] for m in re.finditer(re.escape(w), 글)]:
        if m.group(0) not in 아는 and not re.search(r"(?<![A-Za-z0-9가-힣])%s(?![A-Za-z0-9])" % re.escape(m.group(0)), 이) and m.group(0) not in [w for w, _s in 후]:
            후.append((m.group(0), m.start()))
    return [w for w, s in sorted(후, key=lambda x: x[1]) if not (_풀린자리(글, s, w, 전["풀이하한"]) or any(_풀린자리(앞글, m.start(), w, 전["풀이하한"]) for m in re.finditer(re.escape(w), 앞글)))]


def _풀린자리(글, s, w, 하):
    뒤, 앞 = 글[s + len(w):], 글[:s]
    if re.match(r"\s?\([^()]{%d,}\)" % 하, 뒤):                # 말(풀이)
        return True
    m = re.search(r"\(([^()]*)$", 앞)
    if m and re.match(r"[^()]*\)", 뒤):                        # 풀이(말)
        문앞 = re.split(r"[.!?]\s+|\n", 앞[:m.start()])[-1]
        return len(re.sub(r"\s", "", 문앞)) >= 하 and bool(re.search(r"[가-힣]\s?$", 문앞))
    return bool(re.match(r"(?:이란|란|은|는)\s[^.!?\n]{%d,}?(?:입니다|뜻합니다|말합니다|가리킵니다)" % (하 * 2), 뒤))


def _이름들(가정):
    """전문어로 세지 않을 회사 · 제품 이름."""
    v = 원고(가정).get("고유명사")
    return [x for x in (v if isinstance(v, list) else []) if isinstance(x, str)] + [_글(x.get("회사")) for x in _줄들(_관(가정).get("경쟁"))] + [_글((가정.get("메타") or {}).get("회사명"))]


def _앞글(가정):
    """이 절보다 먼저 읽히는 회사 절의 글(제품군 표 포함)."""
    관 = _관(가정)
    회 = 관.get("회사") if isinstance(관.get("회사"), dict) else {}
    return "\n".join([t for v in 회.values() for t in C.칸글들(v)] + [_칸글(x.get(k)) for x in _줄들(관.get("제품군")) for k in ("제품", "쓰임")])


def _시장걸림(가정, v, 재료, 설):
    시, 규 = 설["시장"], _관(가정).get("시장규모")
    없 = v.get("시장없음") if isinstance(v.get("시장없음"), dict) else {}
    줄 = [x for x in _줄들(규) if 연도줄인가(x)]
    시재, 세 = [x["번호"] for x in 재료 if x.get("금액")], [x["번호"] for x in 재료 if x.get("세계")]
    if not 줄:                                                 # 크기도 세계 시장 증가율도 없는 문단은 비울 수 없는 근거가 아니다
        if not 시재 and not 세 and isinstance(규, dict) and len(_글(규.get("확인불가"))) >= 설["까닭하한"]:
            return []
        return ["시장 연도 표(관측.시장규모 의 {시장, 지역, 정의, 금액{해: 글}, 증가율, 출처})가 없다" + (". 모은 재료 %s%s" % (" · ".join((시재 or 세)[:4]), "" if 시재 else "(증가율만 있으면 금액 없이 증가율만 적는다)") if 시재 or 세 else "")]
    걸 = ["시장 연도 표 %d번 줄: %s" % (i + 1, 까) for i, 까 in enumerate(연도줄걸림(x, 설) if 연도줄인가(x) else "해마다의 금액도 증가율도 없다" for x in _줄들(규)) if 까]
    if 시재 and not any(_금액칸(x) for x in 줄):
        걸.append("모은 재료에 시장의 금액이 있는데 금액을 적은 줄이 없다(%s)" % " · ".join(시재[:3]))
    세금 = [x["번호"] for x in 재료 if x.get("세계금액")]
    for 지 in ("국내", "세계"):
        것 = [x for x in 줄 if x.get("지역") == 지]
        if 것:
            if 지 == "세계" and 세금 and not any(_금액칸(x) for x in 것):
                걸.append("공시에 세계 시장의 금액이 있는데 세계 줄에 금액이 없다(%s)" % " · ".join(세금[:3]))
            continue
        if 지 == "세계" and 세:
            걸.append("공시에 세계 시장 크기나 증가율이 있는데 세계 줄이 없다(%s). 증가율만 있으면 금액 없이 적는다" % " · ".join(세[:3]))
        elif len(_글(없.get(지))) < 설["까닭하한"]:
            걸.append("%s 시장 줄이 없다(찾지 못했으면 시장없음.%s 에 무엇을 봤고 왜 없나)" % (지, 지))
    if max(len(_금액칸(x)) for x in 줄) < 시["최소해"] and len(_글(없.get("세해"))) < 설["까닭하한"]:
        걸.append("금액이 %d해 이상인 시장 줄이 없다(찾지 못했으면 시장없음.세해 에 까닭)" % 시["최소해"])
    return 걸


def _경쟁걸림(가정, v, 설):
    줄 = _줄들(_관(가정).get("경쟁"))
    상대 = [x for x in 줄 if x.get("대상") is not True and _글(x.get("회사"))]
    걸 = []
    if any(isinstance(x.get("점유율"), dict) and x["점유율"] and not _글(x.get("점유율정의")) for x in 줄 if x.get("대상") is True):
        걸.append("경쟁 표 대상회사 줄에 「점유율정의」 가 없다(무엇을 무엇으로 나눈 비율인가. 제품 점유율이 아니면 아니라고 적는다)")
    if not 상대:                                               # 조사 공백은 경쟁표 요건이 본다
        return 걸
    없 = [x["회사"] for x in 상대 if not _글(x.get("소개"))]
    if 없:
        걸.append("경쟁사 소개(「소개」. 어떤 회사인가 한 줄)가 없다: %s" % " · ".join(없[:5]))
    글 = _이름꼴(" ".join(칸글들(가정, "경쟁", 설)))
    못 = [x["회사"] for x in 상대 if _이름꼴(x["회사"]) not in 글]
    if 못:
        걸.append("표에 실은 경쟁사를 글에서 풀지 않았다: %s" % " · ".join(못[:5]))
    if not any(x.get("해외") is True for x in 상대) and len(_글(v.get("해외경쟁사없음"))) < 설["까닭하한"]:
        걸.append("외국 경쟁사 줄이 없다(찾지 못했거나 겨루지 않으면 해외경쟁사없음 에 까닭)")
    return 걸


def _가정번호(b):
    return ("%s" % b).strip().replace("A-", "")


def _연결걸림(가정, v, 설, 실림):
    줄, 키들 = _줄들(v.get("가정연결")), {x["키"] for x in 설["칸"]}
    값번호 = set((가정.get("가정") or {}).keys()) | set((가정.get("시점가정") or {}).keys()) | {"WACC"}
    걸 = []
    for i, x in enumerate(줄):
        번 = [_가정번호(b) for b in x.get("가정") or []]
        모 = [b for b in 번 if b not in 값번호]
        if not 실림(_글(x.get("알게된것"))) or not 실림(_글(x.get("반영"))):
            걸.append("가정연결 %d번 줄: 알게된것 · 반영(어떻게 넣었나, 안 넣었으면 왜)이 비었거나 문체 검수에 걸린다" % (i + 1))
        elif x.get("요소") not in 키들:
            걸.append("가정연결 %d번 줄: 요소는 %s 가운데 하나다" % (i + 1, " · ".join(k["키"] for k in 설["칸"])))
        elif 모:
            걸.append("가정연결 %d번 줄: 값이 없는 가정 번호 %s" % (i + 1, " · ".join(모)))
    if not any({_가정번호(b) for b in x.get("가정") or []} & 값번호 for x in 줄):
        걸.append("산업에서 알게 된 것이 간 가정이 하나도 없다(가정연결 [{알게된것, 요소, 가정: [번호], 반영}])")
    return 걸


def 걸림(가정, r, 실림=lambda t: bool(_글(t))):
    """원고 요건 「산업절」 의 걸린 까닭들. r 은 `요건(맥)` 의 줄이다."""
    설, v = 설정(), 원고(가정)
    if not v:
        return ["원고가 없다(묶음 G7 이 관측.산업 을 쓴다)"]
    꼴 = 꼴걸림(v)
    if 꼴:
        return [꼴]
    재, 걸 = _살아있는(r.get("재료") or [], v.get("재료도착")), []
    있는칸 = {설["공시칸요소"][x["칸"]] for x in 재 if x.get("칸") and (x["칸"] != "시장" or x.get("금액") or x.get("세계"))}
    비, 출 = 비운요소(가정), v.get("출처") if isinstance(v.get("출처"), dict) else {}
    모두 = []
    for x in 설["칸"]:
        키, 이, 글들 = x["키"], x["소제목"], 칸글들(가정, x["키"], 설)
        if not 글들:
            if 키 not in (v.get("확인불가") or {}):
                걸.append("「%s」 칸이 비었다(요소 %s 를 단 문단)" % (이, 키))
            elif 키 in 설["못비움"] or 키 in 있는칸:
                걸.append("「%s」 은 비울 수 없다%s" % (이, "(공시에 그 대목이 있다. `_raw/산업재료.json`)" if 키 in 있는칸 else ""))
            elif 키 not in 비:
                걸.append("「%s」 확인불가에 까닭과 찾은곳을 저마다 %d자 이상 적는다" % (이, 설["까닭하한"]))
            continue
        모두 += 글들
        못 = [t[:30] for t in 글들 if not 실림(t)]
        if 못:
            걸.append("「%s」 에 문체 검수에 걸리는 문단: %s" % (이, " · ".join(못[:3])))
        n = C.글자수(글들)
        if n < x["하한"]:
            걸.append("「%s」 이 짧다(%d자, 하한 %d자)" % (이, n, x["하한"]))
        if not _글(출.get(키)):
            걸.append("「%s」 의 출처가 비었다(관측.산업.출처.%s)" % (이, 키))
        elif len(_글(출[키])) > 설["출처상한"]:
            걸.append("「%s」 의 출처가 길다(%d자, 상한 %d자)" % (이, len(_글(출[키])), 설["출처상한"]))
    if any(re.search(r"\{[^{}]*(?:A|S|가|R):", t) for t in 모두) or any(y.get("가정") for _q, _k, _i, y in 조각들(가정, 설)):
        걸.append("소제목 글에 가정 번호나 가정 값이 있다. 문단마다 붙이지 않고 가정연결 표에 모은다")
    말 = 전문어걸림("\n".join(모두), _앞글(가정), _이름들(가정), 설)
    if 말:
        걸.append("풀이 없이 처음 나오는 전문어: %s. 「하는 일 풀이(말)」 로 적는다. 회사 · 제품 이름이면 고유명사에 적는다" % " · ".join(말[:8]))
    걸 += _시장걸림(가정, v, 재, 설) + _경쟁걸림(가정, v, 설)
    걸 += _표걸림("규제 표", v.get("규제표"), 규제칸, [x["번호"] for x in 재 if x.get("칸") == "법령" or x["번호"].startswith("조사:규제_표:")], 설, 실림)
    걸 += _표걸림("판가 이력 표", v.get("판가이력"), 판가칸, [x["번호"] for x in 재 if x["번호"].startswith("조사:판가_이력:")], 설, 실림)
    걸 += _연결걸림(가정, v, 설, 실림)
    for i, x in enumerate(_줄들(v.get("재료도착"))):
        if x.get("처리") == "잘못읽음" and any(len(_글(x.get(k))) < 설["까닭하한"] for k in ("까닭", "원문자리")):
            걸.append("재료도착 %d번 줄: 「잘못읽음」 은 까닭과 원문자리를 저마다 %d자 이상 적는다" % (i + 1, 설["까닭하한"]))
        if isinstance(x.get("재료"), list) and len(x["재료"]) > 설["한줄재료상한"] and x.get("처리") != "잘못읽음":
            걸.append("재료도착 %d번 줄: 재료 %d건을 한 줄에 묶었다(상한 %d건)" % (i + 1, len(x["재료"]), 설["한줄재료상한"]))
    return 걸 + C.도착걸림(v.get("재료도착"), r.get("재료") or [], C._원고글모두(가정), 설, 처리들)


# ══════════════════════════════════════════════════════════ 표와 그림

def _줄표(맥, 제목, 칸들, 줄, 곳):
    """줄마다 같은 칸을 가진 원고 표. 출처가 모두 같으면 표 아래 한 줄로 뺀다."""
    import 레터이야기 as N                                     # noqa: PLC0415
    출 = {_칸글(x.get("출처")) for x in 줄}
    끝 = []
    if len(출) == 1:
        칸들 = [c for c in 칸들 if c[0] != "출처"]
        g = 맥.원고글(출.pop(), 곳)
        끝 = ["출처: %s." % g.rstrip("."), ""] if g else []
    몸 = [[N.펴기(맥, _칸글(x.get(k)), 곳) or "—" for k, _h in 칸들] for x in 줄]
    return ["**표. %s**" % 제목, ""] + C._P()._표([h for _k, h in 칸들], 몸, ["l"] * len(칸들)) + [""] + 끝


def _비운줄(맥, 제목, v, 곳):
    """표를 비운 까닭 한 문장."""
    빈 = C.빈까닭(v)
    if not 빈:
        return []
    까, 찾 = (맥.원고글(_글(t), 곳).rstrip(".") if _글(t) else "" for t in (빈[1], v.get("찾은곳")))
    return [" ".join(x for x in ("%s: %s" % (제목, "확인 불가." if 빈[0] == "확인불가" else "해당하는 것이 없습니다."), "%s." % 까 if 까 else "", "찾은 곳: %s." % 찾 if 찾 else "") if x), ""]


def 시장표(맥):
    """정의가 같은 줄끼리 한 표. 칸마다 금액과 그해 증가율을 함께 적는다. 해마다의 금액이 없는 옛 꼴이면 None."""
    줄 = [x for x in _줄들(_관(맥.가정).get("시장규모")) if 연도줄인가(x)]
    if not 줄:
        return None
    곳, 묶, L = "관측.시장규모", {}, []
    글 = lambda t: 맥.원고글(_칸글(t), 곳) or "—"                # noqa: E731
    for x in 줄:
        묶.setdefault(_글(x.get("정의")), []).append(x)
    for 정, 것 in 묶.items():
        해들, 기간들 = {}, {}
        for x in 것:
            for k in list(_금액칸(x)) + list(x.get("증가율") or {}):
                if _기간해(k):
                    기간들.setdefault(_기간해(k), "%d~%d년 연평균" % _기간해(k))
                y = _해(k)
                if y and (y not in 해들 or len(k) > len(해들[y])):     # 「2026년(전망)」 이 「2026년」 보다 먼저다
                    해들[y] = k
        해들.update(기간들)
        순 = sorted(y for y in 해들 if y not in 기간들) + sorted(기간들)

        def 칸(x, y):
            if y in 기간들:
                증 = next((v for k, v in (x.get("증가율") or {}).items() if _기간해(k) == y), "")
                return 글(증) if 증 else "—"
            금 = next((v for k, v in _금액칸(x).items() if _해(k) == y), "")
            증 = next((v for k, v in (x.get("증가율") or {}).items() if _해(k) == y), "")
            return "—" if not (금 or 증) else "%s%s" % (글(금) if 금 else "금액 모름", "(%s)" % 글(증) if 증 else "")
        L += ["**표. %s: %s**" % (시장제목, 글(정)), ""]
        L += C._P()._표(["시장", "지역"] + [글(해들[y]) for y in 순] + ["출처"], [[글(x["시장"]), 글(x["지역"])] + [칸(x, y) for y in 순] + [글(x["출처"])] for x in 것],
                       ["l", "l"] + ["r"] * len(순) + ["l"]) + [""]
    L += ["괄호 안은 앞 해보다 늘어난 비율입니다." + (" 「연평균」 칸은 그 기간에 해마다 늘어난 비율의 평균입니다." if any(_기간해(k) for x in 줄 for k in x.get("증가율") or {}) else "") + (" 표가 여럿인 것은 조사마다 시장으로 세는 범위가 달라서입니다. 서로 더하거나 빼지 않습니다." if len(묶) > 1 else ""), ""]
    return L


def 시장그림(맥):
    """해가 가장 많은 국내 시장 줄(없으면 다른 줄)의 막대."""
    시 = 설정()["시장"]
    def 그릴(x):
        """해가 모자라거나, 단위를 못 읽는 칸이나 다른 단위가 섞이면 그리지 않는다(막대의 길이가 틀린다)."""
        읽 = [금액읽기(v) for k, v in _금액칸(x).items() if _해(k) is not None]
        return len(읽) >= 시["그림최소해"] and all(읽) and len({r["단위"] for r in 읽} - {""}) <= 1
    후 = [x for x in _줄들(_관(맥.가정).get("시장규모")) if 그릴(x)]
    if not 후:
        return []
    x = max(후, key=lambda y: (y.get("지역") == "국내", len(y["금액"])))
    키들 = sorted((k for k in x["금액"] if _해(k) is not None), key=_해)[-시["그림최대해"]:]
    글 = lambda t: 맥.원고글(_칸글(t), "관측.시장규모") or "—"     # noqa: E731
    제 = "%s 시장의 크기" % re.sub(r"\s*시장$", "", 글(x["시장"]))
    return ["<!-- 그림:시장크기 -->", "**그림. %s** — 막대는 해마다의 시장 크기입니다. 출처: %s." % (제, 글(x["출처"]).rstrip(".")), ""] \
        + C._P()._표(["그림의 값", "시장 크기"], [[글(k), 글(x["금액"][k])] for k in 키들]) + [""]


def 연결표(맥):
    줄 = _줄들(원고(맥.가정).get("가정연결"))
    if not 줄:
        return []
    import 레터본문 as B                                       # noqa: PLC0415
    import 레터이야기 as N                                     # noqa: PLC0415
    소 = {x["키"]: x["소제목"] for x in 설정()["칸"]}
    몸 = []
    for x in 줄:
        번 = [_가정번호(b) for b in x.get("가정") or []]
        번 = [b for b in 번 if b == "WACC" or B.값있나(맥, b)]
        가 = " · ".join(dict.fromkeys(B.이름(맥, b) for b in 번)) or "넣지 않음"
        값 = " · ".join(dict.fromkeys(B.가정값글(맥, b) for b in 번 if b != "WACC")) or "—"
        몸.append([N.펴기(맥, x.get("알게된것"), 자리 + ".가정연결") or "—", 소.get(x.get("요소"), "—"), 가, 값, N.펴기(맥, x.get("반영"), 자리 + ".가정연결") or "—"])
    return ["**표. %s**" % 연결제목, ""] + C._P()._표(["알게 된 것", "풀이한 자리", "이 판단을 넣은 가정", "기준 시나리오의 값", "어떻게 반영했나"], 몸, ["l"] * 5) + [""]


def 연결가정(가정):
    """가정연결 표가 가리키는 가정 번호들(절 결론의 주당가치 폭이 읽는다)."""
    return [_가정번호(b) for x in _줄들(원고(가정).get("가정연결")) for b in x.get("가정") or []]


# ══════════════════════════════════════════════════════════ 절

def _칸블록(맥, 키):
    """소제목 하나에 딸린 표와 그림."""
    import 레터본문 as B                                       # noqa: PLC0415
    import 레터본편덧 as D                                     # noqa: PLC0415
    import 레터원고 as W                                       # noqa: PLC0415
    v = 원고(맥.가정)
    if 키 == "시장":
        return (시장표(맥) or D.시장규모줄(맥)) + 시장그림(맥)
    if 키 == "수요동력":
        규 = _줄들(v.get("규제표"))
        return (_줄표(맥, 규제제목, 규제칸, 규, 자리 + ".규제표") if 규 else _비운줄(맥, 규제제목, v.get("규제표"), 자리 + ".규제표")) + B.업황지표표(맥)
    if 키 == "사이클":
        return B.과거사이클표(맥) + (B.출처붙여(맥, B.M.시계그림, 맥, 외부=True) if W.업황지표충분(맥.가정) else [])
    if 키 == "경쟁":
        return B.경쟁표(맥) + D.몫그림(맥) + B.조사공백목록(맥)     # 찾지 못한 것은 찾은 것 뒤에
    if 키 == "판가전가":
        판 = _줄들(v.get("판가이력"))
        return _줄표(맥, 판가제목, 판가칸, 판, 자리 + ".판가이력") if 판 else _비운줄(맥, 판가제목, v.get("판가이력"), 자리 + ".판가이력")
    return []


def 절(맥, 번):
    """소제목마다 풀이 글이 먼저, 표와 그림이 뒤. 가정으로 간 것은 절 끝 표 하나다."""
    import 레터본문 as B                                       # noqa: PLC0415
    import 레터이야기 as N                                     # noqa: PLC0415
    설, v = 설정(), 원고(맥.가정)
    L, 조 = B.머리("업황", 번), 조각들(맥.가정, 설)
    출 = v.get("출처") if isinstance(v.get("출처"), dict) else {}
    불 = v.get("확인불가") if isinstance(v.get("확인불가"), dict) else {}
    for x in 설["칸"]:
        키, 몸 = x["키"], []
        for q, k, i, y in 조:
            g = N.펴기(맥, y.get("글"), "Narrative.절글.%s[%d]" % (k, i)) if q == 키 else ""
            if not g:
                continue
            몸 += [g, ""]
            if isinstance(getattr(맥, "원고자리", None), dict):    # 게이트 ⑭. 편집본에서 이 문단이 살아 있는지(요소마다)
                맥.원고자리["%s[%d]" % (k, i)] = {"글": g, "요소": [키]}
        if not 몸 and 키 in 비운요소(맥.가정):
            몸 = ["확인 불가. %s. 찾은 곳: %s." % tuple((맥.원고글(_글(불[키][z]), 자리) or "적지 않음").rstrip(".") for z in ("까닭", "찾은곳")), ""]
        elif 몸 and _글(출.get(키)):
            g = 맥.원고글(re.sub(r"^출처:\s*", "", _글(출[키])), 자리 + ".출처")
            몸 += ["출처: %s." % g.rstrip("."), ""] if g else []
        몸 += _칸블록(맥, 키)
        if 몸:
            L += ["### %s" % x["소제목"], ""] + 몸
    끝 = 연결표(맥)
    return L + (["### %s" % 설["연결소제목"], ""] + 끝 if 끝 else [])


def 부록(맥):
    """본편에 싣지 않고 부록으로 보낸 산업 재료의 표(재료 도착표의 「부록」 줄)."""
    return C.부록표(맥, 원고(맥.가정).get("재료도착"), 자리, "산업자료", "본편에 싣지 않은 산업 자료")


# ══════════════════════════════════════════════════════════ 게이트(편집본)

def 풀이들(편):
    """편집본 이 절의 {소제목: [풀이 문단 …]}. 풀이는 첫 표 · 그림 앞에 선 문단이다. 뒤의 문단은 표에 딸린 말이라 세지 않는다."""
    블 = C._절블록(편, 머리말)
    if 블 is None:
        return None
    낸, 막힘 = {}, set()
    for b in 블:
        키 = (b.get("맥락") or "").strip()
        낸.setdefault(키, [])
        if b["종류"] != "문단":
            막힘.add(키)
        elif 키 not in 막힘 and _글(b.get("글")) and not b["글"].startswith("출처:"):
            낸[키].append(b["글"])
    return 낸


def 편집점검(편, 가정, 원=None):
    """편집본의 산업 절. 경쟁 풀이가 본편에 있나, 규제와 세계 시장이 빠지지 않았나, 전문어를 풀었나, 교열이 줄이지 않았나. 원고에 산업 칸이 있을 때만 본다."""
    v = 원고(가정)
    if not v:
        return []
    설, 산 = 설정(), 풀이들(편)
    if 산 is None:
        return ["산업 절: 본편에 「%s」 절이 없다" % 머리말]
    걸, 바탕, 비 = [], 0, 비운요소(가정)
    for x in 설["칸"]:
        if x["소제목"] not in 산:
            걸.append("산업 절: 소제목 「%s」 이 없다" % x["소제목"])
        elif x["키"] not in 비:
            바탕 += x["하한"]
            if not 산[x["소제목"]]:
                걸.append("산업 절: 「%s」 의 풀이 문단이 본편에 0개다" % x["소제목"])
    n = C.글자수([t for ts in 산.values() for t in ts])
    if n < 바탕 * 설["편집뒤몫"]:
        걸.append("산업 절: 편집본의 산문이 %d자다(원고 하한 %d자의 %d%% 아래). 교열이 줄였으면 되살린다" % (n, 바탕, round(설["편집뒤몫"] * 100)))
    재 = _살아있는(((((원 or {}).get("파일") or {}).get("산업재료")) or {}).get("문단") or [], v.get("재료도착"))
    표들 = C.표줄(편, 머리말)
    if (any(x["칸"] == "법령" for x in 재) or _줄들(v.get("규제표"))) and not 표들.get(규제제목):
        걸.append("산업 절: 모은 재료에 규제가 있는데 「%s」 표가 0줄이다" % 규제제목)
    시 = [r for 제, 줄 in 표들.items() if 제.startswith(시장제목) for r in 줄]
    if any(x.get("세계") for x in 재) and not any("세계" in r[1:2] for r in 시):
        걸.append("산업 절: 공시에 세계 시장 크기나 증가율이 있는데 시장 표에 세계 줄이 없다")
    앞 = "\n".join(t for h in ("회사", "이야기") for ts in (C.산문(편, h) or {}).values() for t in ts)
    말 = 전문어걸림("\n".join(t for ts in 산.values() for t in ts), 앞 + "\n" + _앞글(가정), _이름들(가정), 설)
    if 말:
        걸.append("산업 절: 풀이 없이 처음 나오는 전문어 %s" % " · ".join(말[:8]))
    return 걸
