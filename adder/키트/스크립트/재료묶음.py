# -*- coding: utf-8 -*-
"""재료 묶음. 갈래 산출에서 조각마다 필요한 것만 뽑아 `_raw/재료/<조각>.json` 에 적는다. 네트워크 0 · 값을 고르지 않는다.

  python 스크립트/재료묶음.py                       # _raw 를 읽어 _raw/재료/ 에 조각마다 하나씩
  python 스크립트/재료묶음.py --raw 다른/_raw --출력 다른/재료 [--금액단위 억원]

어느 칸이 어느 조각으로 가는지, 칸의 꼴과 주인은 모두 `조각꼴.json` 에 있다. 이 도구는 회사 · 업종을 모른다.
  사실      갈래가 적은 줄 하나가 사실 하나다. 번호 = 갈래:칸:글 지문. 회사 전망은 `본선넘김.전망모으기` 의 번호 그대로다
  금액      가정의 금액단위로 바꿔 싣고 원문 단위를 남긴다. 적힌 단위는 두 산출의 매출을 맞대어 자릿수를 확인한다
  같은 일   뼈대 묶음의 `같은일후보`. 종류 · 통화 · 금액이 같고 기간이 겹치거나(모르거나) 기사가 같은 줄끼리다. 후보일 뿐이다
  판단거리  갈래가 넘긴 판단. 갈래가 적은 기본은 「갈래의견」 이다
  더있음    길어서 뺐거나 재료표에 없는 칸의 자리. 뺀 사실의 번호도 적는다. 값을 중간에서 자르지 않는다
평가기준일 뒤 자료는 싣지 않는다.

종료코드 0 = 묶음을 적었다, 1 = 산출의 꼴이 어긋나 적지 않았다, 2 = 산출이 없거나 읽을 수 없다.
"""
from __future__ import annotations

import argparse
import fnmatch
import glob
import io
import json
import os
import re
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:                                            # noqa: BLE001
    pass
여기 = os.path.dirname(os.path.abspath(__file__))
if 여기 not in sys.path:
    sys.path.insert(0, 여기)
from 종료코드 import 통과, 발견, 입력오류                      # noqa: E402
import 본선넘김 as _넘                                       # noqa: E402
import 도착점가드 as _가드                                    # noqa: E402  단위 낱말 읽기

_단위배 = {"KRW": {"원": 1.0, "천원": 1e3, "백만원": 1e6, "억원": 1e8, "십억원": 1e9}, "USD": {"달러": 1.0, "천달러": 1e3, "백만달러": 1e6, "십억달러": 1e9}}
_접수꼴 = re.compile(r"(?<!\d)(20\d{12})(?!\d)|(?<!\d)(\d{10}-\d{2}-\d{6})(?!\d)")
_없는글 = re.compile(r"^(확인\s*불가|해당\s*없음|없음|못\s*봤다)")
_근거칸 = ("출처", "url", "URL", "주소", "접수번호", "원문접수", "접수", "공표일", "조회일", "확인상태", "온곳", "다시확인", "원천등급",
        "기준일뒤", "기준일사이", "기준일사이_사유")
_수낱말 = {w: i for i, w in enumerate("one two three four five six seven eight nine ten".split(), start=1)}


class 입력틀림(Exception):
    """산출이 없거나 읽을 수 없다(종료 2)."""


class 꼴어긋남(Exception):
    """산출의 꼴이 어긋나 묶지 않는다(종료 1)."""


def 꼴읽기():
    with io.open(os.path.join(여기, "조각꼴.json"), encoding="utf-8") as f:
        return json.load(f)


def 주인(칸, 꼴=None):
    """설계도 칸(`동인가정.인원증가율` 꼴)의 주인 조각. 표에 없으면 None."""
    for 무늬, 조각 in (꼴 or 꼴읽기())["주인"]:
        if fnmatch.fnmatchcase(칸, 무늬) or 칸.startswith(무늬 + "."):
            return 조각
    return None


def 자리의주인(자리, 갈래, 꼴):
    """갈래가 넘긴 항목(본선넘김)의 가정 자리가 어느 조각들로 가나."""
    m = re.match(r"^(?:가정|시점가정|근거|표)\.(\d+)", 자리 or "")
    if m:
        for a, b, 조각 in 꼴["가정번호주인"]:
            if a <= int(m.group(1)) <= b:
                return [조각]
    for 무늬, 조각들 in 꼴["자리주인"] if 자리 else []:
        if fnmatch.fnmatchcase(자리, 무늬):
            return list(조각들)
    return list(꼴["기본주인"].get(갈래) or [])


# ── 작은 도구 ─────────────────────────────────────────────────────────

_수 = _넘._수


def _글(v):
    return v if isinstance(v, str) else json.dumps(v, ensure_ascii=False, sort_keys=True)


def _빈값(v):
    return v is None or v == [] or v == {} or (isinstance(v, str) and not v.strip())


def _잇(머, k):
    return "%s.%s" % (머, k) if 머 else "%s" % k


def _맞나(이름, 무늬들):
    return any(fnmatch.fnmatchcase(이름, m) for m in 무늬들)


def _곱(v, 배):
    """수 · {기간: 수} · 목록 안의 수를 모두 바꾼다. 글과 참거짓은 그대로."""
    if _수(v) is not None:
        return float("%.12g" % (v * 배))
    if isinstance(v, dict):
        return {k: _곱(x, 배) for k, x in v.items()}
    return [_곱(x, 배) for x in v] if isinstance(v, list) else v


def _접수(*글들):
    for g in 글들:
        m = _접수꼴.search("%s" % (g or ""))
        if m:
            return m.group(1) or m.group(2)
    return None


def _주소들(x):
    return set(re.findall(r"https?://[^\s\"'<>)\]]+", " ".join("%s" % (x.get(k) or "") for k in ("url", "URL", "주소", "출처"))))


def 대상기간(글, 공표일=None):
    """글이 말하는 대상 기간 (첫해, 끝해). 모르면 None. 「3년」 은 공표일(또는 글이 적은 시작 해)부터 센다."""
    글, 공 = "%s" % (글 or ""), re.search(r"20\d{2}", "%s" % (공표일 or ""))
    공 = int(공.group(0)) if 공 else None
    해들 = [int(y) for y in re.findall(r"(?<!\d)(20\d{2})(?!\d)", 글)]
    해들 += [2000 + int(y) for y in re.findall(r"(?<![\d'’])['’](\d{2})(?=[.년])", 글)] + [2000 + int(y) for y in re.findall(r"FY\s?(\d{2})(?!\d)", 글)]
    # 「2027년 계획」 의 27 은 햇수가 아니다. 숫자나 「'」 에 붙은 두 자리는 잡지 않는다
    m = (re.search(r"(?<![\d'’])(\d{1,2})\s*(?:개\s*)?년\s*(?:간|동안|에\s*걸쳐|이내|안에|내에|계획)", 글)
         or re.search(r"(?:향후|앞으로|부터)\s*(\d{1,2})\s*(?:개\s*)?년", 글) or re.search(r"^\s*(\d{1,2})\s*(?:개\s*)?년\s*$", 글)
         or re.search(r"(?:next|over|within)\s+(?:the\s+)?(?:next\s+)?(\d{1,2}|%s)[\s-]+years?" % "|".join(_수낱말), 글, re.I))
    if m and (해들 or 공):
        n = int(m.group(1)) if m.group(1).isdigit() else _수낱말[m.group(1).lower()]
        앞 = min([y for y in 해들 if not 공 or y >= 공] or [공 or min(해들)])
        return 앞, max([앞 + n] + [y for y in 해들 if y > 앞])
    뒤 = [y for y in 해들 if not 공 or y >= 공]                       # 지난해와 견준 말의 해는 대상이 아니다
    if not 뒤:
        return None
    if len(set(뒤)) == 1 and 공 and re.search(r"까지|by\s|through\s|until\s", 글, re.I):
        return min(공, 뒤[0]), 뒤[0]
    return min(뒤), max(뒤)


# ── 산출 읽기 ─────────────────────────────────────────────────────────

def _읽은산출(raw, 꼴):
    """낸다: [{"산출", "갈래", "파일", "값"}]. 재료표의 `산출` 이름마다 파일 하나(시장데이터는 나라마다 하나)."""
    낸, 없는 = [], []
    for 산, d in 꼴["산출들"].items():
        길들 = sorted(glob.glob(os.path.join(glob.escape(raw), *d["파일"].split("/"))))
        if not 길들 and d.get("필수"):
            raise 입력틀림("%s 가 없다. 수집 갈래가 끝난 뒤에 돌린다" % d["파일"])
        if not 길들:
            없는.append(d["파일"])
        for p in 길들:
            v = _넘._읽기(p)
            if not isinstance(v, dict) or not v:
                raise 입력틀림("%s 를 읽을 수 없거나 비었다" % os.path.relpath(p, raw))
            낸.append({"산출": 산, "갈래": d.get("갈래", 산), "파일": os.path.relpath(p, raw).replace(os.sep, "/"), "값": v})
    표 = {x["산출"]: x for x in 낸}
    for x in list(낸):
        곳 = 꼴["산출들"][x["산출"]].get("합쳐진곳")
        if 곳 and 꼴["산출들"][x["산출"]]["합침표지"] in 표[곳]["값"]:
            낸.remove(x)
    return 낸, 없는


def _장부날(raw):
    """발동 장부가 적은 갈래마다 끝난 날. 산출이 조회일을 안 적었을 때 쓴다."""
    try:
        import 발동장부 as _장                               # noqa: PLC0415
        줄들 = _장.장부읽기(raw, _장.설정읽기()) or []
    except Exception:                                        # noqa: BLE001
        줄들 = []
    return {g: ("%s" % x.get("때"))[:10] for x in 줄들 if x.get("사건") == "종료" and x.get("때") for g in x.get("표식") or []}


class 묶개:
    def __init__(자, raw, 꼴, 금액단위=None):
        자.raw, 자.꼴 = raw, 꼴
        자.산출, 자.없는 = _읽은산출(raw, 꼴)
        자.표 = {}
        for x in 자.산출:
            자.표.setdefault(x["산출"], x)
        자.틀림, 자.알림 = [], []
        자.장부 = _장부날(raw)
        자._머리()
        자._금액(금액단위)
        자.담 = {j: [] for j in 꼴["조각들"]}                     # 조각마다 [(칸 열쇠, 사실)]
        자.빈 = {j: [] for j in 꼴["조각들"]}
        자.더 = {j: [] for j in 꼴["조각들"]}
        자.판단 = {j: [] for j in 꼴["조각들"]}
        자.사실 = {}                                             # 번호로 찾는 사실
        자.일감 = []                                             # 같은 일 후보를 볼 줄
        자.뺀것 = 0

    # ── 머리와 단위 ──
    def _머리(자):
        앞 = [자.표["A3"]] + 자.산출
        자.머리 = {k: next((x["값"][k] for x in 앞 if not _빈값(x["값"].get(k))), None) for k in ("회사", "평가기준일", "재무기준일")}
        for x in [x for x in 자.산출 if "*" in 자.꼴["산출들"][x["산출"]]["파일"] and x["값"].get("평가기준일") != 자.머리["평가기준일"]]:
            자.산출.remove(x)                                     # 다른 날의 시장데이터가 폴더에 남아 있을 수 있다
            자.알림.append("%s 는 평가기준일이 달라 싣지 않았다" % x["파일"])
        for k, v in 자.머리.items():
            if _빈값(v):
                자.틀림.append("산출의 머리 어디에도 %s 이 없다" % k)
        for x in 자.산출:
            for k in ("평가기준일", "재무기준일"):
                v = x["값"].get(k)
                if v and 자.머리[k] and ("%s" % v)[:10] != ("%s" % 자.머리[k])[:10]:
                    자.틀림.append("%s 의 %s 이 %s 다. 다른 산출은 %s 다" % (x["파일"], k, v, 자.머리[k]))

    def _금액(자, 금액단위):
        a2, a3 = 자.표["A2"]["값"], 자.표["A3"]["값"]
        단2 = "%s" % (a2.get("단위") or "")
        통 = a2.get("통화") or ("USD" if "USD" in 단2 or "달러" in 단2 else "KRW" if 단2 else None)
        if 통 is None:                                            # 옛 산출은 통화를 안 적었다. 국내 공시 태그가 있으면 원이다
            통 = "KRW" if re.search(r"ifrs-full|dart_", _글(a2.get("태그") or "")) else "USD"
            자.알림.append("%s 에 통화가 없다. 태그를 보고 %s 로 읽었다" % (자.표["A2"]["파일"], 통))
        if 통 not in _단위배:
            raise 입력틀림("표시통화 %s 는 아직 옮기지 못한다(%s)" % (통, " · ".join(_단위배)))
        배표 = _단위배[통]
        자.통화 = 통
        자.금액단위 = 금액단위 or 자.꼴["금액단위기본"][통]
        if 자.금액단위 not in 배표:
            raise 입력틀림("금액단위 %s 를 모른다(%s 가운데 하나)" % (자.금액단위, " · ".join(배표)))
        자.A2배 = 배표.get(단2, 1.0)                               # 원천 조립은 원 · 달러로 적는다
        적힌 = "%s" % (a3.get("단위") or "")
        매2 = [v * 자.A2배 for v in (a2.get("원천") or {}).get("62") or [] if _수(v)]
        매3 = [x["매출"] for x in (a3.get("재무시계열") or {}).values() if isinstance(x, dict) and _수(x.get("매출"))]
        폭 = 자.꼴["단위대조폭"]
        맞 = [u for u, b in 배표.items() if any(1 / 폭 <= x * b / y <= 폭 for x in 매3 for y in 매2)]
        자.A3단위 = 적힌 if 적힌 in 배표 else None
        if 적힌 not in 맞 and len(맞) == 1:
            자.A3단위 = 맞[0]
            자.알림.append("%s 의 단위는 「%s」 라 적혔으나 원천 조립의 매출과 맞대면 %s 다. %s 로 읽었다" % (자.표["A3"]["파일"], 적힌, 맞[0], 맞[0]))
        elif 자.A3단위 is None:
            자.틀림.append("%s 의 금액 단위(「%s」)를 읽을 수 없고 원천 조립의 매출과도 맞출 수 없다" % (자.표["A3"]["파일"], 적힌))
        elif 매2 and 매3 and 적힌 not in 맞:
            자.알림.append("%s 와 원천 조립의 매출이 크게 다르다. 단위는 적힌 대로 「%s」 로 읽었다. 연결과 별도가 섞였는지 본다" % (자.표["A3"]["파일"], 적힌))
        자.A3배 = 배표.get(자.A3단위, 1.0)

    def 바꿈(자, v, 산):
        원 = 자.A2배 if 산 == "A2" else 자.A3배
        return _곱(v, 원 / _단위배[자.통화][자.금액단위])

    def 원단위(자, 산):
        return ("원" if 자.통화 == "KRW" else "달러") if 산 == "A2" else 자.A3단위

    # ── 근거 네 칸 ──
    def 파일근거(자, x):
        """줄에 출처가 없을 때 쓰는 산출 전체의 출처: (글, 접수번호)."""
        밑 = 자.꼴["산출들"][x["산출"]].get("밑산출") if x["산출"] in 자.꼴["산출들"] else None
        if 밑:                                                    # 다른 산출에서 셈한 값. 원문은 밑 산출이 읽었다
            글, 접 = 자.파일근거(자.표[밑])
            return "%s 에서 셈한 값%s" % (자.표[밑]["파일"], " · " + 글 if 글 else ""), 접
        d = x["값"]
        읽 = d.get("원문읽음") if isinstance(d.get("원문읽음"), list) else []
        읽 = [r for r in 읽 if isinstance(r, dict) and r.get("접수")]
        if 읽:
            읽.sort(key=lambda r: "%s" % r.get("기간끝"), reverse=True)
            return "%s보고서 %s%s" % (읽[0].get("종류") or "", 읽[0].get("기간끝") or "", " 등 %d건" % len(읽) if len(읽) > 1 else ""), 읽[0]["접수"]
        열 = d.get("열출처")
        if isinstance(열, dict) and 열:                            # 원천 조립: 열마다 읽은 보고서. 마지막 열이 이번 기준일이다
            글 = " · ".join(sorted({_글(v) for v in (열[list(열)[-1]] or {}).values()})) if isinstance(열[list(열)[-1]], dict) else _글(열[list(열)[-1]])
            return 글, _접수(글)
        g = d.get("도구") if isinstance(d.get("도구"), str) else None
        return g, None

    def 조회일(자, 줄, x):
        d = x["값"]
        for v in (줄.get("조회일"), d.get("조회일"), d.get("조사일"), d.get("조사일_B2"), 자.장부.get(x["갈래"]), d.get("끝난시각"), d.get("생성시각"), d.get("갱신시각"), d.get("생성일")):
            t = _넘._날(v)
            if t:
                return t
        return None

    def 근거채움(자, 실, 줄, x, 출처=None):
        """출처 · 접수번호 · 공표일 · 조회일 · 확인상태. 빈 칸은 `빈근거` 에 이름을 적는다."""
        상태표 = 자.꼴["확인상태"]
        출 = next((줄[k] for k in ("출처", "점유율_출처", "점유율출처", "보고서", "문서", "위치") if not _빈값(줄.get(k))), None)
        if 출 and 출 == 줄.get("문서") and 줄.get("위치"):
            출 = "%s %s" % (출, 줄["위치"])
        if 출 is None and isinstance(줄.get("식별자"), (dict, str)):
            출 = " ".join("%s" % v for v in ([줄.get("발행사"), 줄.get("발행일")] + (list(줄["식별자"].values()) if isinstance(줄["식별자"], dict) else [줄["식별자"]])) if v)
        if 출 is None:                                            # 축 · 충돌처럼 안쪽 칸에 출처를 둔 줄, 근거 글이 곧 출처인 줄
            안 = [v.get("출처") for v in [줄.get("근거범위")] + (줄["값들"] if isinstance(줄.get("값들"), list) else []) if isinstance(v, dict) and v.get("출처")]
            출 = 안 or 출처 or (줄.get("근거") if isinstance(줄.get("근거"), str) and 줄["근거"].strip() else None)
        접 = _접수(줄.get("접수번호"), 줄.get("원문접수"), 줄.get("접수"), _글(출) if 출 else "")
        파출, 파접 = 자.파일근거(x)
        if 출 is None:
            출, 접 = 파출, 접 or 파접
        elif not 접 and re.search(r"DART 재무제표 API", _글(출)):         # 재무제표 API 의 값은 읽은 보고서에서 왔다
            접 = 파접
        출 = " · ".join(_글(v) for v in 출) if isinstance(출, list) else (_글(출) if 출 is not None else None)
        공시 = bool(접) or 줄.get("원천등급") == "공시" or bool(re.search(자.꼴["공시낱말"], 출 or ""))
        조 = 자.조회일(줄, x)
        빈 = [k for k, v in (("출처", 출), ("조회일", 조), ("접수번호", 접 if 공시 else True)) if not v]
        실["출처"], 실["접수번호"] = 출, 접
        실["공표일"] = _넘._날(줄.get("공표일") or 줄.get("발행일") or 줄.get("날짜")) or ("%s-%s-%s" % (접[:4], 접[4:6], 접[6:8]) if 접 and "-" not in 접 else None)
        실["조회일"] = 조
        온 = 줄.get("온곳")
        실["확인상태"] = (상태표["없음"] if 빈 else 상태표["씨앗"] if 온 in 자.꼴["온곳"][1:] and not 줄.get("다시확인")
                     else 줄.get("확인상태") or (상태표["공시"] if 공시 else 상태표["그밖"]))
        주 = sorted(_주소들(줄) | (set(re.findall(r"https?://[^\s\"'<>)\]]+", 출 or ""))))
        for k, v in (("빈근거", 빈), ("주소", 주[0] if 주 and 주[0] not in (출 or "") else None), ("원천등급", 줄.get("원천등급")),
                     ("온곳", 온 if 온 and 온 != 자.꼴["온곳"][0] else None), ("다시확인", 줄.get("다시확인"))):
            if v:
                실[k] = v
        return 실

    def 뒤인가(자, 줄):
        T = _넘._날(자.머리["평가기준일"])
        return 줄.get("기준일뒤") is True or bool(T and _넘._날(줄.get("공표일")) > T)

    # ── 사실 하나 ──
    def 넣기(자, 조각들, x, 표이름, 자리, 이름, 값, 종류, 단위, 줄=None, 출처=None, 번호=None, 칸열쇠=None, **덧):
        줄 = 줄 or {}
        if 자.뒤인가(줄):
            자.뺀것 += 1
            return None
        if 번호 is None:
            if _빈값(이름) or (_빈값(값) and _빈값(덧.get("내용")) and _빈값(줄)):
                자.틀림.append("%s#%s 의 글이 비었다. 번호를 만들 수 없다" % (x["파일"], 자리))
                return None
            번호 = _넘._전망번호("%s:%s" % (x["갈래"], 표이름), 이름, 덧.get("기간"), _글(값) if 값 is not None else "", _글(덧["내용"]) if 덧.get("내용") else "")
        if 번호 not in 자.사실:
            실 = {"번호": 번호, "종류": 종류, "이름": 이름, "값": 값, "단위": 단위}
            실.update({k: v for k, v in 덧.items() if not _빈값(v)})
            자.근거채움(실, 줄, x, 출처)
            if 자.뒤인가(실):                                      # 발행일이나 접수번호로 채운 공표일
                자.뺀것 += 1
                return None
            실["자리"] = "%s#%s" % (x["파일"], 자리)
            자.사실[번호] = 실
        for j in 조각들:
            if not any(s is 자.사실[번호] for _k, s in 자.담[j]):
                자.담[j].append((칸열쇠 or "%s#%s" % (x["파일"], re.sub(r"\[\d+\]$", "", 자리)), 자.사실[번호]))
        return 자.사실[번호]

    # ── 회사 전망 ──
    def 전망(자):
        자.전망원줄 = set()
        x1 = 자.표["B1"]
        빈 = _넘.전망빈글(x1["값"])
        자.틀림 += ["%s: 회사 전망 줄의 글이 비었다. %s" % (x1["파일"], b) for b in 빈]
        for r in _넘.전망모으기(자.raw, 원줄=True):
            갈, 칸 = r["번호"].split(":")[:2]
            x, 원 = 자.표[갈], r["원줄"]
            자.전망원줄.add(_글(원))
            금 = r.get("금액")
            종 = None if 칸 in 자.꼴["사건"]["종류모르는칸"] else r["갈래"]
            같은통화 = 금 and 금["통화"] == 자.통화
            값 = _곱(금["값"], 1 / _단위배[자.통화][자.금액단위]) if 같은통화 else (금["값"] if 금 else None)
            덧내용 = {k: v for k, v in 원.items() if k not in _근거칸 + ("기간", "때") and not _빈값(v) and v != r["글"]}
            실 = 자.넣기(자.꼴["전망주인"][종 or "모름"], x, 칸, r["자리"], r["글"], 값, "전망",
                      (자.금액단위 if 같은통화 else "원문") if 금 else "글", dict(원, 출처=원.get("출처") or r.get("출처")), 번호=r["번호"], 칸열쇠="전망",
                      기간=원.get("기간"), 내용=덧내용, 원문단위=(금["통화"] if 금 else None), 처분필요=r["막음"] or None)
            if 실:
                글 = " ".join("%s" % 원.get(k) for k in ("기간", "완공", "착공") if 원.get(k)) or r["글"]
                자.일감.append({"번호": r["번호"], "종류": 종, "금액": (금["통화"], 금["값"]) if 금 else None,
                             "기간": 대상기간(글, 원.get("공표일")) or 대상기간(r["글"], 원.get("공표일")), "실": 실})

    def 일감넣기(자, 규, 실, 줄, 값, 기간글, 산):
        """주석 약정 · 공시 투자계획 줄을 같은 일 후보에 넣는다."""
        사 = 규["사건"]
        if 줄.get(사.get("성격") or "") in 자.꼴["사건"]["안맞대는성격"]:
            return
        금 = next((_수(줄.get(k)) for k in 사.get("금액") or [] if _수(줄.get(k))), None) if 줄 else 값
        통 = 줄.get("통화") or 자.통화
        배 = 자.A3배 if 통 == 자.통화 else {"백만": 1e6, "천": 1e3, "억": 1e8}.get("%s" % (줄.get("단위글") or "").split(" ")[-1])
        종 = 사.get("종류") or 자.꼴["사건"]["약정종류"].get(줄.get(사.get("성격") or ""))
        자.일감.append({"번호": 실["번호"], "종류": 종, "금액": (통, 금 * 배) if 금 and 배 else None, "기간": 대상기간(기간글, 실.get("공표일")), "실": 실})

    # ── 재료표 한 줄 ──
    def _마디(자, x, 규):
        """재료표 줄이 가리키는 마디들: [(자리, 이름, 값, 어미)]."""
        칸, d = 규["칸"], x["값"]
        if 칸 == "*":
            안 = 자.꼴["안싣는칸"]
            임 = {r["칸"].split(".")[0] for r in 자.꼴["재료표"] if r["산출"] == 규["산출"]}
            return [(k, k, v, d) for k, v in d.items() if k not in 임 and not _맞나(k, 안["모두"] + 안.get(규["산출"], []))]
        어 = d
        for k in 칸.split("."):
            어, d = d, (d.get(k) if isinstance(d, dict) else None)
        끝 = 칸.split(".")[-1]
        if "속" not in 규:
            return [(칸, 끝, d, 어)]
        if not isinstance(d, dict):
            return [(칸, 끝, d, 어)]
        속 = 규["속"]
        if 속 == "나머지":
            딴 = {r["칸"][len(칸) + 1:].split(".")[0] for r in 자.꼴["재료표"] if r["산출"] == 규["산출"] and r["칸"].startswith(칸 + ".")}
            속 = [k for k in d if k not in 딴]
        elif 속 == "모두":
            속 = [k for k in d if not k.startswith("_")]
        return [(_잇(칸, k), k, d[k], d) for k in 속 if k in d]

    def 규칙(자, x, 규):
        산, 조각들, 꼴 = 규["산출"], 규["조각"], 규["꼴"]
        표이름 = 규.get("표") or 규["칸"].split(".")[-1]
        for 자리, 이름, v, 어미 in 자._마디(x, 규):
            if _빈값(v):
                continue
            if 꼴 == "빈자리" or (isinstance(v, str) and _없는글.match(v)):
                for g in v if isinstance(v, list) else [v]:
                    글 = " · ".join(_글(t) for t in g.values() if not _빈값(t)) if isinstance(g, dict) else _글(g)
                    for j in 조각들:
                        자.빈[j].append({"자리": "%s#%s" % (x["파일"], 자리), "글": 글})
                continue
            이름 = "%s %s" % (x["값"]["국가"], 이름) if 산 == "시장" and x["값"].get("국가") else 이름      # 나라마다 같은 이름의 지표가 있다
            표 = 표이름 if 규["칸"] != "*" else 이름
            출처 = 자._어미출처(x, 산, 자리, 이름, 어미)
            돈 = 규.get("돈") is True
            단 = 자.금액단위 if 돈 else 규.get("단위")
            원문 = 자.원단위(산) if 돈 and 자.원단위(산) != 자.금액단위 else None
            열쇠 = "%s#%s" % (x["파일"], 자리)
            인 = dict(표이름=표, 출처=출처, 칸열쇠=열쇠)
            if 꼴 == "목록" and isinstance(v, list):
                for i, 줄 in enumerate(v):
                    자._목록줄(x, 규, 산, 조각들, "%s[%d]" % (자리, i), 줄, 표, 출처, "%s[%d]" % (열쇠, i) if 규.get("줄마다") else 열쇠)
            elif 꼴 == "기간" and isinstance(v, dict):
                실 = 자.넣기(조각들, x, 자리=자리, 이름=이름, 값=자.바꿈(v, 산) if 돈 else v, 종류=규["종류"], 단위=단, 원문단위=원문, **인)
                if 실 and 규.get("사건"):
                    뒤 = sorted((k for k in v if _수(v[k])), key=lambda k: re.sub(r"\D", "", k)[-2:])
                    if 뒤:
                        자.일감넣기(규, 실, {}, _수(v[뒤[-1]]), "", 산)
            elif 꼴 == "기간행" and isinstance(v, dict):
                자._기간행(x, 규, 산, 조각들, 자리, v, 인, 돈, 단, 원문)
            elif 꼴 == "원천줄" and isinstance(v, dict):
                자._원천줄(x, 규, 조각들, 자리, v, 인, 원문)
            elif 꼴 == "값출처" and isinstance(v, dict) and "값" in v:
                자.넣기(조각들, x, 자리=자리, 이름=이름, 값=v["값"], 종류=규["종류"], 단위=v.get("단위") or 규.get("단위") or "원문", 줄=v,
                      내용={k: t for k, t in v.items() if k not in ("값", "단위") + _근거칸 and not _빈값(t)}, **인)
            else:                                                # 묶음, 또는 갈래가 다른 꼴로 적은 칸. 통째로 싣는다
                글인가 = isinstance(v, str)
                자.넣기(조각들, x, 자리=자리, 이름=이름, 값=v, 종류=규["종류"], 단위="글" if 글인가 else (규.get("단위") or "원문"),
                      원문단위=None if 글인가 or 규.get("단위") else ((v.get("단위") if isinstance(v, dict) else None) or x["값"].get("단위")),
                      줄=v if isinstance(v, dict) and "출처" in v else None, **인)

    def _어미출처(자, x, 산, 자리, 이름, 어미):
        """줄이 출처를 따로 안 적은 칸의 출처. 가까운 칸부터 본다."""
        if 산 == "A3":
            근 = x["값"]["원천근거"].get(이름) if isinstance(x["값"].get("원천근거"), dict) else None
            if isinstance(근, list) and 근:
                return 근[0]
            곁 = 어미.get(이름 + "출처") if isinstance(어미, dict) else None
            if isinstance(곁, dict):
                return " · ".join(sorted({"%s" % t for t in 곁.values()}))
        출 = (어미 or {}).get("출처") if 어미 is not x["값"] else None
        if 출 is None and "." in 자리:
            맨 = x["값"].get(자리.split(".")[0])
            출 = 맨.get("출처") if isinstance(맨, dict) else None
        return 출 if isinstance(출, str) else None

    def _목록줄(자, x, 규, 산, 조각들, 자리, 줄, 표, 출처, 열쇠):
        if not isinstance(줄, dict):
            if not _빈값(줄):
                자.넣기(조각들, x, 표, 자리, _글(줄), None, 규["종류"], "글", {"글": 줄}, 출처, 칸열쇠=열쇠)
            return
        거 = 규.get("거름")
        if (거 and not re.search(거[1], "%s" % (줄.get(거[0]) or ""))) or _글(줄) in 자.전망원줄:
            return
        이칸 = next((k for k in 규.get("이름칸") or [] if not _빈값(줄.get(k))), None)
        값칸 = next((k for k in 규.get("값칸") or [] if not _빈값(줄.get(k))), None)
        줄2 = dict(줄)
        통 = 줄.get("통화") or 자.통화
        돈칸 = [k for k in 규.get("돈칸") or [] if not _빈값(줄.get(k))]
        같은통화 = 통 == 자.통화
        if 같은통화:
            for k in 돈칸:
                줄2[k] = 자.바꿈(줄[k], 산)
        내용 = {k: v for k, v in 줄2.items() if k not in _근거칸 + (이칸, 값칸, 규.get("단위칸"), "기간") + tuple(규.get("뺄칸") or ()) and not _빈값(v)}
        이름 = _글(줄[이칸]) if 이칸 else (표 if 내용 or 값칸 else None)
        값 = 줄2[값칸] if 값칸 else None
        if 값칸 in 돈칸:
            단, 원문 = (자.금액단위, 자.원단위(산)) if 같은통화 else ("원문", 줄.get("단위글") or 통)
        else:
            단 = 규.get("단위") or 줄.get(규.get("단위칸") or "") or ("글" if 값 is None or isinstance(값, str) else "원문")
            원문 = 자.원단위(산) if 돈칸 and 같은통화 else None
        실 = 자.넣기(조각들, x, 표, 자리, 이름, 값, 규["종류"], 단, 줄, 출처, 칸열쇠=열쇠, 기간=줄.get("기간"), 내용=내용, 원문단위=원문 if 원문 != 단 else None)
        if 실 and 규.get("사건"):
            기글 = " ".join("%s" % 줄.get(k) for k in ("기간", "문장", "글") if 줄.get(k))
            자.일감넣기(규, 실, 줄, None, 기글, 산)

    def _기간행(자, x, 규, 산, 조각들, 자리, v, 인, 돈, 단, 원문):
        줄 = {}
        for 기, 칸들 in v.items():
            for k, t in 칸들.items() if isinstance(칸들, dict) else []:
                for k2, t2 in ([("%s.%s" % (k, a), b) for a, b in t.items()] if isinstance(t, dict) else [(k, t)]):
                    if _수(t2) is not None:
                        줄.setdefault(k2, {})[기] = t2
        for k, t in 줄.items():
            if not 규.get("항목") or k in 규["항목"]:
                자.넣기(조각들, x, 자리=_잇(자리, k), 이름=k, 값=자.바꿈(t, 산) if 돈 else t, 종류=규["종류"], 단위=단, 원문단위=원문, **인)

    def _원천줄(자, x, 규, 조각들, 자리, v, 인, 원문):
        import dart_원천                                      # noqa: PLC0415  13번 시트 줄 이름의 정본
        d = x["값"]
        열 = d.get("열이름") or d.get("잔액일") or []
        for 번, t in v.items():
            수들 = t if isinstance(t, list) else [t]
            if all(not _수(a) for a in 수들) or (규.get("번호") and not any(a <= int(번) <= b for a, b in 규["번호"] if 번.isdigit())):
                continue                                         # 전부 0 이거나 빈 줄, 이 조각이 안 보는 줄
            이 = dart_원천.행이름.get(int(번)) if 번.isdigit() else None
            근 = d["원천근거"].get(번) if isinstance(d.get("원천근거"), dict) else None
            근 = 근 if isinstance(근, list) else [근]
            값 = 자.바꿈(t, "A2")
            if isinstance(t, list) and len(열) == len(t):
                값 = {(("당기(%s)" % 자.머리["재무기준일"]) if 열[i] == "당기" else "%s" % 열[i]): a for i, a in enumerate(값)}
            소 = d["소비처"].get(번) if isinstance(d.get("소비처"), dict) else None
            출 = 근[0] or _글(d.get("열출처") or "") or None
            자.넣기(조각들, x, 인["표이름"], _잇(자리, 번), "%s%s" % (번, " " + 이 if 이 else ""), 값, 규["종류"], 자.금액단위,
                  {"확인상태": 근[2] if len(근) > 2 and isinstance(근[2], str) else None}, 출, 칸열쇠=인["칸열쇠"], 원문단위=원문,
                  내용={"소비처": 소} if 소 and 자리 == "원천" else None)

    # ── 판단거리와 갈래가 넘긴 값 ──
    def 넘김(자):
        항목, 틀린 = _넘.모으기(자.raw)
        자.틀림 += ["%s 본선넘김 %s 의 꼴이 어긋난다: %s" % (t["파일"], t.get("번호") or "", " · ".join(t["틀림"])) for t in 틀린]
        파일표 = {x["파일"]: x for x in 자.산출}
        for y in 항목:
            갈 = y["번호"].split("-")[0]
            조각들 = 자리의주인(y.get("자리"), 갈, 자.꼴)
            x = 파일표.get(y["파일"]) or {"산출": 갈, "갈래": 갈, "파일": y["파일"], "값": _넘._읽기(os.path.join(자.raw, *y["파일"].split("/"))) or {}}
            근 = y["근거"]
            if y["종류"] == "값" and y["자리"] == "관측.운영동종" and isinstance(y["값"], dict) and isinstance(y["값"].get("지표"), dict):
                자._운영동종(x, y, 근)
                continue
            if y["종류"] == "값":
                자.넣기(조각들, x, "본선넘김", "본선넘김.%s" % y["번호"], y["자리"], y["값"], "동종" if 갈 in ("C1", "C2") else "실적", y.get("단위") or "원문",
                      dict(근, 공표일=근.get("공표일")), 번호="%s:본선넘김:%s" % (갈, y["번호"]), 내용={k: v for k, v in 근.items() if k in ("원문", "기준일") and v})
                continue
            for j in 조각들:
                자.판단[j].append({"번호": y["번호"], "질문": y["질문"], "선택지": y["선택지"], "기본": None, "갈래의견": y.get("기본"), "자리": y.get("자리"),
                                "근거": {k: v for k, v in 근.items() if not _빈값(v) and not k.startswith("기준일사이")}, "주인": 조각들})

    def _운영동종(자, x, y, 근):
        """동종 운영 지표 표는 지표마다 사실 하나로 가른다. 회사마다의 값은 {이름: 값} 으로 줄인다. 지표를 쓰는 조각과 영구 조각이 읽는다."""
        for 지, d in y["값"]["지표"].items():
            줄들 = [v for v in (d.get("값") if isinstance(d, dict) else None) or [] if isinstance(v, dict) and v.get("이름")]
            if not 줄들:
                continue
            조각 = next(j for 무늬, j in 자.꼴["운영동종지표주인"] if fnmatch.fnmatchcase(지, 무늬))
            덧 = {k: v for k, v in d.items() if k != "값" and not _빈값(v)}
            덧.update({k: v for k, v in y["값"].items() if k not in ("지표", "출처") and not _빈값(v)})
            예비 = [v["이름"] for v in 줄들 if v.get("핵심") is False]
            if 예비:
                덧["예비"] = 예비
            자.넣기(sorted({조각, "영구"}), x, "운영동종", "본선넘김.%s.지표.%s" % (y["번호"], 지), 지, {v["이름"]: v.get("값") for v in 줄들}, "동종",
                  "일" if "일수" in 지 else "배" if "상각" in 지 else "비율", 근, y["값"].get("출처"), 칸열쇠="운영동종", 내용=덧)

    # ── 재료표에 없는 칸 ──
    def 남은칸(자):
        꼴, 안 = 자.꼴, 자.꼴["안싣는칸"]
        규칙들 = 꼴["재료표"] + 꼴["가리킴"]
        for x in 자.산출:
            산 = x["산출"]
            아는 = {r["칸"].split(".")[0] for r in 규칙들 if r["산출"] in (산, 꼴["산출들"][산].get("합쳐진곳"))}
            if "*" in 아는:
                continue
            무늬 = 안["모두"] + 안.get(산, []) + 안.get(꼴["산출들"][산].get("합쳐진곳"), [])
            남 = [k for k, v in x["값"].items() if k not in 아는 and not _맞나(k, 무늬) and not _빈값(v)]
            if not 남:
                continue
            조각들 = 꼴["기본주인"].get(x["갈래"]) or []
            if 꼴["산출들"][산].get("나머지") == "한줄":
                for j in 조각들:
                    자.더[j].append({"자리": x["파일"], "까닭": "고른 과정의 기록. 칸 %d개: %s" % (len(남), " · ".join(남))})
                continue
            자.알림.append("%s 에 재료표가 모르는 칸이 있다: %s" % (x["파일"], " · ".join(남)))
            for j in 조각들:
                자.더[j] += [{"자리": "%s#%s" % (x["파일"], k), "까닭": "재료표에 없는 칸", "글자": len(_글(x["값"][k]))} for k in 남]
        for r in 꼴["가리킴"]:
            x = 자.표.get(r["산출"])
            v = x and x["값"]
            for k in r["칸"].split("."):
                v = v.get(k) if isinstance(v, dict) else None
            if not _빈값(v) and not (isinstance(v, str) and _없는글.match(v)):
                for j in r["조각"]:
                    자.더[j].append({"자리": "%s#%s" % (x["파일"], r["칸"]), "까닭": r["까닭"], "글자": len(_글(v))})

    # ── 같은 일 후보 ──
    def 같은일(자):
        """후보 묶기. 종류 · 통화 · 금액이 같고 기간이 겹치거나 한쪽을 모르면 한 묶음이다. 같은 기사 · 같은 수시 공시도 후보다. 낸다: 후보[].
        금액이 있는 줄에는 혼자라도 `사건` 열쇠를 단다. 글만 같은 줄에는 달지 않는다. 한 기사의 다른 말 둘이 하나로 세어진다."""
        일 = {t["번호"]: t for t in 자.일감}
        번들 = list(일)
        정기 = re.compile(자.꼴["사건"]["정기보고서"])

        def 금같(a, b):
            return (a["금액"] and b["금액"] and a["금액"][0] == b["금액"][0] and abs(a["금액"][1] - b["금액"][1]) <= 1e-6 * max(a["금액"][1], b["금액"][1])
                    and (a["종류"] is None or b["종류"] is None or a["종류"] == b["종류"])
                    and (a["기간"] is None or b["기간"] is None or (a["기간"][0] <= b["기간"][1] and b["기간"][0] <= a["기간"][1])))

        def 곳(t):
            s = t["실"]
            if 정기.search(s.get("출처") or ""):
                return set()
            return {("기사", u.rstrip("/")) for u in _주소들(s)} | ({("공시", s["접수번호"])} if s.get("접수번호") else set())

        def 묶(짝인가):
            남, 낸 = list(번들), []
            while 남:
                무리, 볼 = [], [남.pop(0)]
                while 볼:
                    a = 볼.pop()
                    무리.append(a)
                    새 = [b for b in 남 if 짝인가(일[a], 일[b])]
                    남 = [b for b in 남 if b not in 새]
                    볼 += 새
                낸.append(sorted(무리, key=번들.index))
            return 낸

        후보 = []
        for 무 in 묶(금같):
            줄 = [일[b] for b in 무]
            if not 줄[0]["금액"]:
                continue
            종 = next((t["종류"] for t in 줄 if t["종류"]), "모름")
            끝 = [t["기간"][1] for t in 줄 if t["기간"]]
            열쇠 = "사건:%s:%s:%d:%s" % (종, 줄[0]["금액"][0], round(줄[0]["금액"][1]), max(끝) if 끝 else "모름")
            for t in 줄:
                t["실"]["사건"] = 열쇠
            if len(무) > 1:
                모름 = [t["번호"] for t in 줄 if t["기간"] is None]
                후보.append({"열쇠": 열쇠, "줄": 무, "까닭": "통화와 금액이 같다. " + ("대상 기간을 모르는 줄이 있다: %s" % " · ".join(모름) if 모름 else "대상 기간이 겹친다")})
        for 무 in 묶(lambda a, b: bool(곳(a) & 곳(b))):
            if len(무) > 1 and not any(set(무) <= set(h["줄"]) for h in 후보):
                같 = sorted(곳(일[무[0]]) & 곳(일[무[1]]) or 곳(일[무[0]]))
                열쇠 = "사건:같은글:" + _넘._전망번호("", *["%s" % (g,) for g in 같]).split(":")[-1]
                후보.append({"열쇠": 열쇠, "줄": 무, "까닭": "같은 %s에서 왔다: %s" % (같[0][0], 같[0][1])})
        return 후보

    # ── 짜기 ──
    def 표읽기(자):
        for 규 in 자.꼴["재료표"]:
            for x in 자.산출:
                if x["산출"] == 규["산출"] or 자.꼴["산출들"][x["산출"]].get("합쳐진곳") == 규["산출"]:
                    자.규칙(x, 규)

    def 사실만(자):
        """본선넘김을 읽지 않고 사실만 모은다(사실뽑기). 머리나 단위가 어긋나면 멈추고, 글이 빈 줄은 그 줄만 빠진다. 낸다: 빠진 줄의 글."""
        if 자.틀림:
            raise 꼴어긋남("\n".join(자.틀림))
        자.전망()
        자.표읽기()
        자.같은일()
        return 자.틀림

    def 짜기(자):
        자.전망()
        자.넘김()
        자.표읽기()
        자.남은칸()
        후보 = 자.같은일()
        if 자.틀림:
            raise 꼴어긋남("\n".join(자.틀림))
        return {j: 자._묶음(j, 후보) for j in 자.꼴["조각들"]}

    def _묶음(자, j, 후보):
        """글자 목표 안에 드는 묶음. 뺀 칸의 자리 글도 글자를 쓰므로 넘친 만큼 한도를 줄여 다시 담는다."""
        목표 = 한 = 자.꼴["글자목표"]
        for _ in range(20):
            d = 자._담기(j, 후보, 한)
            넘 = len(적을글(d)) - 목표
            if 넘 <= 0:
                break
            한 -= 넘 + 200
        return d

    def _담기(자, j, 후보, 한):
        머 = dict({"형식": "재료/1", "조각": j}, **자.머리)
        머["금액단위"] = 자.금액단위
        if j == "뼈대":
            머["같은일후보"] = 후보
        머.update(판단거리=자.판단[j], 사실=[], 빈자리=[], 더있음=[])
        칸들, 빈칸 = {}, {}
        for 열쇠, s in 자.담[j]:
            칸들.setdefault(열쇠, []).append(s)
        for b in 자.빈[j]:
            빈칸.setdefault(b["자리"], []).append(b["글"])
        쓴 = len(적을글(머)) + sum(len(적을글(d)) + 4 for d in 자.더[j])

        def 담(칸, d들, 자리, 꼭=False, **덧):
            """통째로 싣거나, 넘치면 자리만 적는다. 자리 글보다 짧은 것은 그냥 싣는다."""
            nonlocal 쓴
            길이 = sum(len(적을글(d)) + 4 for d in d들)
            가리 = dict({"자리": 자리, "까닭": "길이", "글자": 길이}, **덧)
            짧 = len(적을글(가리)) + 4
            if 꼭 or 길이 <= 짧 or 쓴 + 길이 <= 한:
                머[칸] += d들
                쓴 += 길이
            else:
                머["더있음"].append(가리)
                쓴 += 짧

        def 빈자리들(주의):
            for 자리, 글들 in 빈칸.items():
                if 자리.endswith("#주의") is 주의:
                    담("빈자리", [{"자리": 자리, "글": 글들}], 자리)

        빈자리들(True)                                            # 수를 잘못 읽지 않게 하는 글이라 먼저 싣는다
        for 열쇠, 실들 in 칸들.items():
            담("사실", 실들, 열쇠, 꼭=열쇠 == "전망", 번호=[s["번호"] for s in 실들])
        빈자리들(False)
        머["더있음"] += 자.더[j]
        return 머


def 적을글(d):
    """목록의 줄마다 한 줄. 나눠 읽기 좋고 글자를 아낀다."""
    if not (isinstance(d, dict) and "형식" in d):
        return json.dumps(d, ensure_ascii=False)
    낸 = []
    for k, v in d.items():
        머 = " %s: " % json.dumps(k, ensure_ascii=False)
        낸.append(머 + ("[\n  " + ",\n  ".join(json.dumps(x, ensure_ascii=False) for x in v) + "\n ]" if isinstance(v, list) and v else json.dumps(v, ensure_ascii=False)))
    return "{\n" + ",\n".join(낸) + "\n}\n"


def 묶기(raw, 금액단위=None):
    """낸다: ({조각: 묶음}, 묶개). 파일을 쓰지 않는다. 꼴이 어긋나면 `꼴어긋남`, 산출이 없으면 `입력틀림`."""
    if not os.path.isdir(raw):
        raise 입력틀림("조사 폴더가 없다: %s" % raw)
    m = 묶개(raw, 꼴읽기(), 금액단위)
    return m.짜기(), m


def main(argv=None):
    ap = argparse.ArgumentParser(description="갈래 산출에서 조각마다 읽을 재료를 묶는다")
    ap.add_argument("--raw", default="_raw", help="조사 폴더(기본 _raw)")
    ap.add_argument("--출력", default=None, help="적을 폴더(기본 <raw>/재료)")
    ap.add_argument("--금액단위", default=None, help="가정의 금액단위. 안 주면 통화별 기본(조각꼴.json)")
    a = ap.parse_args(argv)
    try:
        묶음, m = 묶기(a.raw, a.금액단위)
    except 입력틀림 as e:
        print("재료를 묶지 못했다: %s" % e)
        return 입력오류
    except 꼴어긋남 as e:
        print("산출의 꼴이 어긋나 재료를 묶지 않았다. 고친 뒤 다시 돌린다\n" + "\n".join("  - " + s for s in ("%s" % e).split("\n")))
        return 발견
    곳 = a.출력 or os.path.join(a.raw, "재료")
    os.makedirs(곳, exist_ok=True)
    for j, d in 묶음.items():
        글 = 적을글(d)
        p = os.path.join(곳, j + ".json")
        with io.open(p + ".쓰는중", "w", encoding="utf-8") as f:
            f.write(글)
        os.replace(p + ".쓰는중", p)
        print("  %-6s 글자 %6d · 사실 %3d · 판단거리 %2d · 더있음 %2d" % (j, len(글), len(d["사실"]), len(d["판단거리"]), len(d["더있음"])))
    print("  같은 일 후보 %d묶음 · 평가기준일 뒤라 뺀 줄 %d" % (len(묶음["뼈대"]["같은일후보"]), m.뺀것))
    for s in m.알림 + (["없는 산출(있으면 더 싣는다): " + " · ".join(m.없는)] if m.없는 else []):
        print("  알림: " + s)
    return 통과


if __name__ == "__main__":
    sys.exit(main())
