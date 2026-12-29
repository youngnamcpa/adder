# -*- coding: utf-8 -*-
"""레터 「업황과 경쟁」 절의 재료를 회사 공시 글에서 코드로 뽑는다. 네트워크를 쓰지 않는다. 가정을 바꾸지 않는다.

    python -X utf8 스크립트/산업재료.py <회차 폴더> [--가정 가정.json | --평가기준일 날짜]     # `_raw/산업재료.json`. 종료코드 0

  산업의특성  산업의 특성 · 성장성      경기변동  경기 변동 · 계절성      경쟁  경쟁 요소 · 시장점유율
  법령        관련 법령 · 정부의 규제   시장      시장의 특성 · 규모

문단을 원문 글자 그대로 옮기고 원문 파일과 줄 번호를 단다. 웹 조사가 끊겨도 산업 절은 이 재료로 선다. 머리 가르기는 `공시절.py` 가 한다.
블록의 글 속에 든 소제목(「ㄱ. 산업의 특성」 · 「□ 시장특성」 · 「(국내외 시장여건)」)에서도 칸을 가른다.
가장 새 정기보고서부터 본다. 그 보고서가 생략한 칸은 앞 보고서에서 찾는다. 못 찾은 칸은 비우고 까닭과 비슷한 줄의 번호를 「없음」 에 적는다.
시장 문단에 시장의 금액이 있으면 `금액`, 세계 시장의 크기나 증가율이 있으면 `세계`, 그것이 금액이면 `세계금액` 을 단다(레터가 그 줄을 뺄 수 없다)."""
from __future__ import annotations

import argparse
import io
import json
import os
import re
import sys

여기 = os.path.dirname(os.path.abspath(__file__))
if 여기 not in sys.path:
    sys.path.insert(0, 여기)
import 공시절  # noqa: E402

형식 = "산업재료/1"
파일이름 = "산업재료.json"
_접수꼴 = re.compile(r"(\d{14}|10[KQ]_\d{4,6})")
# 글 속 소제목의 머리. 네모 표지는 줄 어디서나, 나머지는 줄 앞이나 문장이 끝난 자리에서만 본다
_네모 = re.compile(r"[□■◆◇▶]\s*")
_매김 = re.compile(r"(?:[ㄱ-ㅎ]\s*[.)]|\(\s*(?:\d{1,2}|[가-하ㄱ-ㅎ])\s*\)|(?<![\d가-힣])(?:\d{1,2}|[가-하])\s*[.)](?!\d)|[①-⑳])\s*")
_묶음머리 = re.compile(r"[(\[<【〔]\s*([^()\[\]<>【】〔〕]{2,40}?)\s*[)\]>】〕]")
_법령머리 = re.compile(r"[^.]{0,20}?(?:법령|법률)[ ,/·]*(?:또는|및|규정)[^.]{0,20}?(?:규제|미치는\s*영향)")      # 「법률, 규정 등이 영업활동에 미치는 영향」
_문장끊기 = re.compile(r"(?<=[다요음함임]\.)\s*|(?<=[a-z]\.)\s+(?=[A-Z])")
_구절끊기 = re.compile(r",(?!\d)|;|(?<=[하되있었였했겠이며])(?:고|며|으며|으나|나|지만)\s")


def 설정():
    with io.open(os.path.join(여기, "산업절설정.json"), encoding="utf-8") as f:
        return json.load(f)


def 원문들(회차, T=None, F=None):
    """볼 정기보고서 [경로]. 새것이 앞이다. 평가기준일 뒤에 접수된 것은 뺀다. 미국은 10-K 가 앞이다(사업 설명이 거기에 있다)."""
    낸 = []
    for p, _종 in 공시절.원천고르기(회차, None, F, 모두=True):
        m = re.match(r"(\d{8})\d{6}\.", os.path.basename(p))
        if not (m and T and m.group(1) > T.replace("-", "")):
            낸.append(p)
    return 낸


def _머리들(b):
    return {x for x in [b.get("이름"), b.get("머리표준")] + list(b.get("머리표준들") or []) if x}


def _안볼블록(b, 설):
    """미국 연차보고서는 사업 항목(Item 1)만 본다(위험 요인의 머리마다 규제 · 경쟁이라는 말이 든다)."""
    큰 = b.get("큰절") or ""
    return bool("Item" in 큰 and not 큰.startswith("사업(Item 1 ") or (b.get("제목경로") or [""])[0] == "회사 소개" or "주석" in 큰 or re.search(설["뺄제목"], b.get("제목") or ""))


def _이름칸(이름들, 설):
    return next((k for k, v in 설["공시칸"].items() if set(이름들) & set(v)), None)


def _칸(b, 설):
    """블록의 머리가 드는 칸."""
    return None if _안볼블록(b, 설) else _이름칸(_머리들(b), 설)


def _차례(표):
    """소제목 표지 → (꼴, 몇째). 「(4)」 는 ("(1)", 4). 차례가 없는 표지면 None."""
    m = re.match(r"\s*(\(?)\s*(\d{1,2}|[가-하]|[ㄱ-ㅎ]|[①-⑳])\s*([.)]?)", 표 or "")
    if not m or not (m.group(3) or "①" <= m.group(2) <= "⑳"):
        return None
    가 = m.group(2)
    줄 = next((v for v in ("가나다라마바사아자차카타파하", "ㄱㄴㄷㄹㅁㅂㅅㅇㅈㅊㅋㅌㅍㅎ", "①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱⑲⑳") if 가 in v), None)
    return (m.group(1) + (줄[0] if 줄 else "1") + m.group(3), 줄.index(가) + 1 if 줄 else int(가)) if 줄 or 가.isdigit() else None


def _소제목들(t, 설):
    """줄글 하나에 든 소제목 [(자리, 표준 이름, 뒤 글, 차례)]. 이름을 모르는 것은 차례가 있을 때만 이름 없이 낸다."""
    낸, 우리 = {}, {x for v in 설["공시칸"].values() for x in v}
    앞끝 = lambda s: not t[:s].strip() or t[:s].rstrip()[-1] in ".]】"      # noqa: E731
    for 꼴, 어디나 in ((_네모, True), (_매김, False)):
        for m in 꼴.finditer(t):
            뒤 = t[m.end():]
            이, mm = 공시절._표준(뒤, 공시절.국내하위)
            if not 어디나 and _법령머리.match(뒤):
                이, mm = "관련 법령 · 규제", re.match("", 뒤)
            if 어디나 or 앞끝(m.start()) or (m.group(0)[0] in "(①②③④⑤⑥⑦⑧⑨" and 이 in 우리 and mm.start() == 0):
                차 = None if 어디나 else _차례(m.group(0))
                if 이 and mm.start() <= 7 and not _네모.match(뒤) and not re.match(r"[가-힣ㆍ· ]{0,25}에\s*관한\s*법률", 뒤):
                    낸[m.start()] = (이, 뒤, 차)
                elif 차:
                    낸[m.start()] = (None, 뒤, 차)
    for m in _묶음머리.finditer(t):
        이, mm = 공시절._표준(m.group(1), 공시절.국내하위, 앞만=True)
        if 이 and (m.group(0)[0] != "(" or 앞끝(m.start())) and not re.search(r"(법률|법)$", m.group(1)):
            낸[m.start()] = (이, m.group(1), None)
    if not 낸 and len(t) <= 20:                               # 표지 없이 이름만 선 줄(「산업특성」)
        이, mm = 공시절._표준(t, 공시절.국내하위)
        if 이 and mm.start() <= 4 and not 공시절._문장끝.search(t):
            낸[0] = (이, t, None)
    return [(s,) + 낸[s] for s in sorted(낸)]


def _가르기(문서, 설):
    """[(칸, 블록, 글)]. 블록의 머리가 바탕이고, 글 속 소제목을 만나면 그 칸으로 옮긴다. 딸린 블록(제 이름이 없는 것)은 앞 소제목을 잇는다.
    지금 대목의 바로 다음 차례(「(4)」 뒤의 「(5) 기타」)가 모르는 이름이면 그 대목은 끝난 것이다."""
    낸, 이음 = [], None
    for b in 문서["절"]:
        if _안볼블록(b, 설):
            이음 = None
            continue
        경 = list(b.get("제목경로") or [])
        바탕 = _칸(b, 설)
        if 이음 and not (len(경) > len(이음[0]) and 경[:len(이음[0])] == 이음[0]):
            이음 = None
        if 이음 and not b.get("머리표준"):
            바탕 = 이음[1]
        지금, 차례 = 바탕, _차례(b.get("제목")) if b.get("머리표준") else None
        for t in b.get("글") or []:
            if not 공시절._문단줄(t):
                continue
            소 = [] if "Item" in (b.get("큰절") or "") else _소제목들(t, 설)
            앞 = 0
            for s, 이름, 뒤, 차 in 소 + [(len(t), None, "", None)]:
                다음것 = bool(이름 is None and 차 and 차례 and 차 == (차례[0], 차례[1] + 1))
                if s < len(t) and not 이름 and not 다음것:
                    continue
                if 이름 == "환경" and not re.match(r".{0,7}?(?:%s)" % 설["뺄제목"], 뒤):
                    continue                                  # 「환경산업의 특성」 은 환경 대목이 아니다
                if t[앞:s].strip():
                    낸.append((지금, b, t[앞:s].strip()))
                앞 = s
                if 이름:
                    k = None if 이름 == "환경" else _이름칸([이름], 설)
                    지금, 차례 = k or (None if 이름 == "환경" else 바탕), 차
                    if s == 0 or k:
                        이음 = (경, k) if k else None
                elif 다음것:
                    지금, 차례 = None, 차
                    이음 = None
    return [(k, b, t) for k, b, t in 낸 if k and not (k == "법령" and any(re.search(설["뺄제목"] + "|" + 설["법령뺄경로"], x or "") for x in b.get("제목경로") or []))]


def _실을글(칸, t, 설):
    """재료로 실을 문단인가. 하한보다 짧은 줄(소제목)과 내용이 없다고만 적은 줄을 뺀다.
    법령 문단은 문장마다 본다. 규제가 없다는 말과 「다음과 같습니다」 를 빼고 남는 것이 없거나, 절반 넘게 공장 환경 글이면 뺀다."""
    if len(t) < 설["문단하한"] or (len(t) < 200 and re.search(설["없다는말"], t)):
        return False
    if 칸 != "법령":
        return True
    if re.search("[가-힣]", t) and not re.search(설["법령말"], t):
        return False
    문 = [x for x in _문장끊기.split(t) if x.strip()]
    환 = [x for x in 문 if re.search(설["법령뺄글"], x)]
    남 = [x for x in 문 if x not in 환 and not re.search(설["법령빈말"], x) and not re.search(설["없다는말"], x)]
    return sum(map(len, 남)) >= 설["문단하한"] and sum(map(len, 환)) * 2 < len(t)


def _묶기(줄들, 상한):
    """문단이 많은 공시(부문이 여럿인 회사)는 이어진 문단끼리 묶어 재료 수를 상한 안에 둔다. 버리지 않는다."""
    if len(줄들) <= 상한:
        return 줄들
    몫 = -(-len(줄들) // 상한)
    return [dict(줄들[i], 글="\n".join(x["글"] for x in 줄들[i:i + 몫])) for i in range(0, len(줄들), 몫)]


def _시장표지(글, 설):
    """시장 문단의 표지. 한 구절 안에 시장과 금액(또는 증가율)이 함께 있을 때만 단다. 남의 몫 · 판매량 · 회사 매출을 말한 구절은 세지 않는다."""
    꼴, 낸 = 설["시장꼴"], {}
    for 문 in _문장끊기.split(글):
        for 구 in _구절끊기.split(문):
            돈 = re.search(설["돈꼴"], 구)
            if not re.search(꼴["시장"], 구) or (re.search(꼴["뺄말"], 구) and not (돈 and re.search(꼴["크기말"], 구))):
                continue
            if 돈:
                낸["금액"] = True
            if re.search(꼴["세계"], 구) and (돈 or re.search(꼴["증가율"], 구)):
                낸["세계"] = True
                if 돈:
                    낸["세계금액"] = True
    return 낸


def _세계(글, 설):
    return bool(_시장표지(글, 설).get("세계"))


def _비슷한줄(줄들, 식):
    """그 대목의 이름이 앞쪽에 든 줄의 번호(1부터). 못 가른 소제목을 사람이 찾아가게 한다."""
    앞 = max([i for i, x in enumerate(줄들) if re.match(r"\s*(?:II|Ⅱ)\s*\.\s*사업의\s*내용", x)] or [0])
    뒤 = next((i for i in range(앞 + 1, len(줄들)) if re.match(r"\s*(?:III|Ⅲ)\s*\.\s*재무에\s*관한", 줄들[i])), len(줄들))
    밖 = re.compile(r"\s*(?:[가-하]\s*[.)]|\(?\d{1,2}[.)]|[□■])\s*(?:국내외\s*)?(?:%s)" % 식)      # 「사업의 내용」 밖(상세표)은 소제목 꼴만
    return [i + 1 for i, x in enumerate(줄들) if (앞 <= i < 뒤 and re.search(식, x[:30])) or (i >= 뒤 and len(x) <= 60 and 밖.match(x) and "정관" not in x)]


def _줄번호(원, 글, 앞):
    """문단이 원문 txt 의 몇째 줄인가(1부터). 못 찾으면 None."""
    조 = 공시절.정규(글)[:40]
    k = next((i for i in range(앞, len(원)) if 조 in 원[i]), None)
    return (next((i for i in range(len(원)) if 조 in 원[i]), None) if k is None else k)


def 짓기(회차, 가정=None, T=None):
    설 = 설정()
    메 = (가정 or {}).get("메타") or {}
    T, F = 메.get("평가기준일") or T, 메.get("재무기준일")
    낸 = {"형식": 형식, "평가기준일": T, "문단": [], "출처": {}, "없음": {}}
    남 = list(설["공시칸"])
    경로들, 비슷 = 원문들(회차, T, F), {}
    for p in 경로들:
        if not 남:
            break
        try:
            문서, _rc = 공시절.나누기(회차, [p], 기준일=F)
        except Exception as e:                               # noqa: BLE001 서식이 다른 보고서에서 레터를 멈추지 않는다(까닭을 남긴다)
            낸["없음"].update({k: "공시를 읽지 못했습니다(%s: %s)" % (type(e).__name__, ("%s" % e)[:80]) for k in 남})
            continue
        원 = 문서["원천"][0]
        곳 = os.path.join(회차, 원["파일"])
        with io.open(곳, encoding="utf-8", errors="ignore") as f:
            줄들 = [공시절.정규(x) for x in f.read().split("\n")]
        모, 커 = {}, 0
        for k, b, t in _가르기(문서, 설):
            if k not in 남 or not _실을글(k, t, 설):
                continue
            n = _줄번호(줄들, t, 커)
            커 = n if n is not None else 커
            모.setdefault(k, []).append({"제목": b.get("제목") or "", "줄": None if n is None else n + 1, "글": t})
        for k in 남:
            v = [] if k in 모 or k in 비슷 else _비슷한줄(줄들, 설["비슷한말"][k])
            if v:
                비슷[k] = "%s %s" % (원["파일"], " · ".join("%d줄" % n for n in v[:5]))
        for k, v in 모.items():
            남.remove(k)
            낸["없음"].pop(k, None)
            낸["출처"][k] = {"접수번호": 원["접수"], "기간끝": (원.get("기간") or {}).get("끝"), "파일": 원["파일"]}
            for i, x in enumerate(_묶기(v, 설["칸문단상한"])):
                x = dict(x, 번호="공시:%s:%d" % (k, i), 칸=k)
                if k in ("시장", "산업의특성"):               # 시장의 크기는 「산업의 성장성」 에도 적힌다
                    x.update(_시장표지(x["글"], 설))
                낸["문단"].append(x)
    for k in 남:
        낸["없음"].setdefault(k, "공시에서 이 대목의 글을 찾지 못했습니다" + (". 비슷한 줄이 있으니 원문을 엽니다: %s" % 비슷[k] if k in 비슷 else "") if 경로들 else "받아 둔 정기보고서 원문이 없습니다")
    return 낸


def main(argv=None):
    ap = argparse.ArgumentParser(description="레터 업황과 경쟁 절의 공시 재료 뽑기", allow_abbrev=False)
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
    셈 = {k: sum(1 for x in d["문단"] if x["칸"] == k) for k in 설정()["공시칸"]}
    print("산업재료: %s. 낸 곳 %s" % (" · ".join("%s %d문단" % kv for kv in 셈.items()), p))
    for k, v in d["없음"].items():
        print("  %s 없음: %s" % (k, v))
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
