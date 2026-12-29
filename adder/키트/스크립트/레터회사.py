# -*- coding: utf-8 -*-
"""레터 본편 「회사」 절. 무엇을 팔아 누구에게서 돈을 버나를 가정 이야기보다 먼저 푼다.

소제목 여덟(무엇을 파나, 누가 사나, 어떻게 파나, 자회사, 경쟁 우위, 연구개발, 주주와 배당, 연혁)과 글자 하한은 `회사절설정.json` 에 있다.
글은 원고 묶음 G8 이 `관측.회사` 에 쓴다. 표와 그림은 코드가 공시 표(`회사재료.py` 의 `_raw/회사재료.json`)에서 짓는다.

원고의 꼴(`관측.회사`)
    {"무엇을파나": {"글": [문단 …], "제품군풀이": [{"제품군": 이름, "글": 글} …], "출처": 글},
     "누가사나" · "어떻게파나" · "자회사" · "경쟁우위" · "연구개발" · "주주와배당" · "연혁": {"글": [문단 …], "출처": 글},
     "재료도착": [{"재료": [번호 …], "처리": "실음", "글조각": 원고에 있는 글 그대로}
                | {"재료": [번호 …], "처리": "부록", "글": 부록에 실을 문장, "출처": 글}
                | {"재료": [번호 …], "처리": "버림", "까닭": 글} …]}
    칸 하나를 비우는 길은 둘이다. {"해당없음": 까닭}(소제목을 세우지 않는다)과 {"확인불가": 까닭, "찾은곳": 어디를 찾았나}(그대로 싣는다).
    공시 표가 이미 있는 칸은 둘 다 받지 않는다.
    공시 표가 원문과 다르게 읽혔으면 물린다. "표물림": [{"표": 고객집중 …, "까닭": 무엇이 틀렸나, "원문자리": 어느 문서의 어디}]. 물린 표는 레터에 안 실리고 그 칸도 비울 수 있다."""
from __future__ import annotations

import glob
import io
import json
import os
import re

자리 = "관측.회사"
머리말 = "회사"
_K = "파일:회사재료:%s"
# 칸 키 → 그 칸이 비어서는 안 된다는 증거가 되는 공시 표
표짝 = {"누가사나": ("고객집중",), "어떻게파나": ("판매경로",), "자회사": ("자회사",), "연구개발": ("연구개발",), "주주와배당": ("주주", "배당"), "연혁": ("연혁",)}
처리들 = ("실음", "부록", "버림")
물릴표 = ("고객집중", "판매경로", "자회사", "연구개발", "주주", "배당", "연혁", "직원")


def 설정():
    with io.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "회사절설정.json"), encoding="utf-8") as f:
        return json.load(f)


def _읽기(p):
    try:
        with io.open(p, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def _글(x):
    return x.strip() if isinstance(x, str) else ""


def _글들(v):
    """문단 목록(글 하나도 받는다)."""
    return [t for t in (_글(x) for x in (v if isinstance(v, list) else [v])) if t]


def _빼기(t):
    """견주는 글. 장부 자리표시 · 굵은 표시 · 빈칸을 걷는다."""
    return re.sub(r"\s+|\*\*", "", re.sub(r"\{[^{}]*\}", "", t or ""))


def 글자수(글들):
    """공백을 뺀 산문 글자 수. 장부 자리표시는 네 글자로 센다(펴면 숫자가 된다)."""
    return sum(len(re.sub(r"\s+|\*\*", "", re.sub(r"\{[^{}]*\}", "0000", t))) for t in 글들)


def 칸글들(v):
    """칸 하나의 산문 문단 모두(제품군 풀이까지)."""
    if not isinstance(v, dict):
        return []
    return _글들(v.get("글")) + [_글(x.get("글")) for x in v.get("제품군풀이") or [] if isinstance(x, dict) and _글(x.get("글"))]


def 빈까닭(v):
    """칸을 비운 까닭 (종류, 까닭). 비우지 않았으면 None."""
    for k in ("해당없음", "확인불가"):
        if isinstance(v, dict) and k in v:
            return k, _글(v.get(k))
    return None


# ══════════════════════════════════════════════════════════ 재료

def 회차(맥):
    p = getattr(맥, "경로", None)
    return (p if os.path.isdir(p) else os.path.dirname(os.path.abspath(p))) if p else None


def 물린표(v, 설=None):
    """원고가 까닭과 원문 자리를 적어 물린 공시 표의 이름들. 둘 가운데 하나라도 없으면 물린 것이 아니다."""
    설, 줄 = 설 or 설정(), v.get("표물림") if isinstance(v, dict) else None
    return {x["표"] for x in (줄 if isinstance(줄, list) else []) if isinstance(x, dict) and x.get("표") in 물릴표
            and all(len(_글(x.get(k))) >= 설["까닭하한"] for k in ("까닭", "원문자리"))}


def 물림걸림(v, 설):
    """꼴이 모자란 표물림 줄과, 물린 표의 숫자를 아직 부르는 글."""
    물, 걸 = 물린표(v, 설), []
    for i, x in enumerate(v.get("표물림") or []):
        if x.get("표") not in 물릴표:
            걸.append("표물림 %d번 줄: 표는 %s 가운데 하나다" % (i + 1, " · ".join(물릴표)))
        elif any(len(_글(x.get(k))) < 설["까닭하한"] for k in ("까닭", "원문자리")):
            걸.append("표물림 %d번 줄(%s): 까닭과 원문자리를 저마다 %d자 이상 적는다" % (i + 1, x["표"], 설["까닭하한"]))
    글 = "\n".join(t for x in 설["칸"] for t in 칸글들(v.get(x["키"])))
    return 걸 + ["물린 표 「%s」 의 숫자를 글이 아직 부른다({%s…})" % (k, _K % k) for k in sorted(물) if _K % k in 글]


def 표재료(맥, 칸):
    """공시 표에서 뽑은 재료. 금액 단위가 지금 가정과 다르거나(회사재료를 다시 돌린다) 원고가 물린 표는 쓰지 않는다."""
    관 = 맥.가정.get("관측") if isinstance(맥.가정.get("관측"), dict) else {}
    if 칸 in 물린표(관.get("회사")):
        return None
    return _뽑은표(맥, 칸)


def _뽑은표(맥, 칸):
    d = ((getattr(맥, "원", None) or {}).get("파일") or {}).get("회사재료") or {}
    배 = float((맥.가정.get("메타") or {}).get("환산배율") or 1)
    return d.get(칸) if d and abs(float(d.get("배율") or 0) - 배) <= 1e-9 * 배 else None


def 조사재료(폴더, 설=None, 카드=True):
    """회차가 모은 회사 재료 [{"번호", "이름", "글"}]. 매출 조사의 회사 칸과 공시 카드다. 공시 표는 코드가 늘 싣는다(여기에 없다).
    산업 절(`레터산업.py`)은 제 조사칸을 주고 카드 = False 로 부른다."""
    설 = 설 or 설정()
    if not 폴더:
        return []
    낸 = []
    d = _읽기(os.path.join(폴더, "_raw", "매출스트림_웹조사.json"))
    for 칸, 꼴 in 설["조사칸"].items():
        v = d.get(칸) if isinstance(d, dict) else None
        for i, x in enumerate(v if isinstance(v, list) else []):
            if not isinstance(x, dict):
                continue
            이 = next((_글(x.get(k)) for k in 꼴["이름"] if _글(x.get(k))), "")
            if 이:
                낸.append({"번호": "조사:%s:%d" % (칸, i), "이름": 이[:60], "글": " ".join(_글(x.get(k)) for k in 꼴["글"])[:160]})
    c = _읽기(os.path.join(폴더, "_raw", "카드", "공시.json")) if 카드 else None
    for x in (c.get("카드") or []) if isinstance(c, dict) else []:
        if isinstance(x, dict) and _글(x.get("id")):
            낸.append({"번호": "카드:%s" % x["id"], "이름": _글(x.get("주장"))[:60], "글": _글(x.get("주장"))[:160]})
    return 낸


def 설계도글(폴더, 회사명=""):
    """설계도 「서사와근거」 에 본선이 값을 세우려고 적은 글들. {칸: 글}. 설계도가 없으면 빈 것."""
    if not 폴더:
        return {}
    for p in sorted(glob.glob(os.path.join(폴더, "설계도*.json"))):
        d = _읽기(p)
        s = d.get("서사와근거") if isinstance(d, dict) else None
        이 = _글((d.get("회사") or {}).get("회사명")) if isinstance(s, dict) and isinstance(d.get("회사"), dict) else ""
        if isinstance(s, dict) and (not 회사명 or not 이 or 이 == 회사명):
            낸 = {k: _글(s.get(k)) for k in ("한줄", "정체성", "우위", "그러나", "값으로") if _글(s.get(k))}
            try:                                              # 컴파일러가 말끝을 합쇼체로 바꿔 가정에 옮긴 꼴도 같은 글이다
                import 사전컴파일                             # noqa: PLC0415
                낸.update({k + ":합쇼체": 사전컴파일._to_hapsyoche(v) for k, v in list(낸.items())})
            except Exception:                                 # noqa: BLE001
                pass
            return 낸
    return {}


def _문장들(t):
    return [_빼기(x) for x in re.split(r"(?<=[.!?])\s+", t or "") if _빼기(x)]


def 같은글(글들, 설계, 하한):
    """설계도 문장이 그대로 든 자리 [문장]. 앞에 덧말을 붙여도(「핵심 경쟁 우위는 …」) 문장이 통째로 들었으면 같은 글이다."""
    본 = _빼기(" ".join(글들))
    return [s for t in 설계.values() for s in _문장들(t) if len(s) >= 하한 and s.rstrip(".") in 본]


# ══════════════════════════════════════════════════════════ 원고 요건

def 요건(맥):
    설 = 설정()
    폴 = 회차(맥)
    군 = _군이름(맥.가정, 설)
    return {"자리": 자리, "절": "회사", "꼴": "회사절", "묶음": "G8",
            "무엇": "회사 절의 여덟 칸(%s)과 재료 도착표. 칸마다 글자 하한(공백 뺀 산문): %s. 새로 쓴 제품군 표의 앞 %d(지금 가정에 있는 이름: %s)은 풀이 문단이 있어야 한다. 모은 재료 %d건은 하나도 빠짐없이 실음 · 부록 · 버림을 적는다. 번호는 `--원고요건 --json` 의 이 줄 「재료」 에 있다" % (
                " · ".join(x["소제목"] for x in 설["칸"]), " · ".join("%s %d" % (x["키"], x["하한"]) for x in 설["칸"]),
                설["큰제품군"]["수"], " · ".join(군) or "아직 없음", len(조사재료(폴, 설))),
            "칸": [{k: x[k] for k in ("키", "소제목", "하한", "무엇")} for x in 설["칸"]],
            "재료": 조사재료(폴, 설),
            "공시표": [k for k in 표짝 if any(_뽑은표(맥, t) for t in 표짝[k])],
            "있는표": [t for ts in 표짝.values() for t in ts if _뽑은표(맥, t)],
            "설계도": 설계도글(폴, (맥.가정.get("메타") or {}).get("회사명") or "")}


def _군이름(가정, 설):
    v = (가정.get("관측") or {}).get("제품군") if isinstance(가정.get("관측"), dict) else None
    return [_글(x.get("제품군")) for x in v if isinstance(x, dict) and _글(x.get("제품군"))][:설["큰제품군"]["수"]] if isinstance(v, list) else []


def 꼴걸림(v):
    """넣기가 보는 꼴. 없으면 빈 글."""
    if not isinstance(v, dict):
        return "{칸: {글, 출처}} 객체로 적는다"
    칸들 = {x["키"] for x in 설정()["칸"]}
    모름 = [k for k in v if not k.startswith("_") and k not in 칸들 | {"재료도착", "표물림"}]
    if 모름:
        return "모르는 칸 %s(칸은 %s · 재료도착 · 표물림)" % (" · ".join(모름), " · ".join(sorted(칸들)))
    if any(not isinstance(v[k], dict) for k in 칸들 if k in v):
        return "칸마다 {글, 출처} · {해당없음} · {확인불가, 찾은곳} 가운데 하나다"
    if "재료도착" in v and not (isinstance(v["재료도착"], list) and all(isinstance(x, dict) for x in v["재료도착"])):
        return "재료도착은 [{재료, 처리, …}] 목록이다"
    if "표물림" in v and not (isinstance(v["표물림"], list) and all(isinstance(x, dict) for x in v["표물림"])):
        return "표물림은 [{표, 까닭, 원문자리}] 목록이다"
    return ""


def _칸걸림(x, v, r, 군, 설, 실림, 물=frozenset()):
    키, 이 = x["키"], x["소제목"]
    if not isinstance(v, dict) or not v:
        return ["「%s」 칸이 비었다" % 이]
    빈 = 빈까닭(v)
    if 빈:
        종, 까 = 빈
        if 키 in ("무엇을파나", "경쟁우위"):
            return ["「%s」 은 비울 수 없다" % 이]
        if 키 in (r.get("공시표") or []) and any(t not in 물 for t in 표짝[키] if t in (r.get("있는표") or 표짝[키])):
            return ["「%s」 은 공시에 표가 있다. %s 로 비우지 않고 그 표를 풀어 쓴다(표가 원문과 다르면 「표물림」 에 까닭과 원문 자리를 적는다)" % (이, 종)]
        if len(까) < 설["까닭하한"]:
            return ["「%s」 %s 의 까닭이 %d자에 못 미친다" % (이, 종, 설["까닭하한"])]
        if 종 == "확인불가" and len(_글(v.get("찾은곳"))) < 설["까닭하한"]:
            return ["「%s」 확인불가에 찾은 곳이 없다(어느 문서의 어디를 봤나)" % 이]
        return []
    글들, 걸 = 칸글들(v), []
    못 = [t[:30] for t in 글들 if not 실림(t)]
    if 못:
        걸.append("「%s」 에 문체 검수에 걸리는 문단: %s" % (이, " · ".join(못[:3])))
    n = 글자수(글들)
    if n < x["하한"]:
        걸.append("「%s」 이 짧다(%d자, 하한 %d자)" % (이, n, x["하한"]))
    if not _글(v.get("출처")):
        걸.append("「%s」 의 출처가 비었다" % 이)
    elif len(_글(v["출처"])) > 설["출처상한"]:
        걸.append("「%s」 의 출처가 길다(%d자, 상한 %d자). 문서 이름과 접수번호만 적고 자세한 것은 근거대장에 둔다" % (이, len(_글(v["출처"])), 설["출처상한"]))
    if 키 == "무엇을파나":
        풀 = {_글(y.get("제품군")): 글자수([_글(y.get("글"))]) for y in v.get("제품군풀이") or [] if isinstance(y, dict)}
        걸 += ["제품군 「%s」 의 풀이 문단이 없거나 %d자에 못 미친다" % (g, 설["큰제품군"]["문단하한"]) for g in 군 if 풀.get(g, 0) < 설["큰제품군"]["문단하한"]]
    return 걸


def 도착걸림(줄들, 재료, 본글, 설, 처리들=처리들):
    """재료 도착표에서 빠졌거나 까닭 없이 버린 재료. 「실음」 은 적은 글 조각이 원고에 실제로 있어야 한다."""
    걸, 온 = [], {}
    아는 = {x["번호"]: x["이름"] for x in 재료}
    for i, x in enumerate(줄들 or []):
        번들 = [y for y in (x.get("재료") if isinstance(x.get("재료"), list) else [x.get("재료")]) if y]
        처 = x.get("처리")
        곳 = "재료도착 %d번 줄(%s)" % (i + 1, " · ".join("%s" % b for b in 번들[:3]) or "번호 없음")
        모 = [b for b in 번들 if b not in 아는]
        if 모:
            걸.append("%s: 모르는 재료 번호 %s" % (곳, " · ".join("%s" % b for b in 모[:3])))
        if 처 not in 처리들:
            걸.append("%s: 처리는 %s 가운데 하나다" % (곳, " · ".join(처리들)))
            continue
        if 처 == "실음" and (len(_빼기(x.get("글조각"))) < 설["글조각하한"] or _빼기(x.get("글조각")) not in 본글):
            걸.append("%s: 「실음」 인데 글조각이 원고에 없다 「%s」" % (곳, _글(x.get("글조각"))[:40]))
        if 처 == "부록" and (len(_글(x.get("글"))) < 설["까닭하한"] or not _글(x.get("출처"))):
            걸.append("%s: 「부록」 은 부록에 실을 글과 출처를 적는다" % 곳)
        if 처 == "버림" and len(_글(x.get("까닭"))) < 설["까닭하한"]:
            걸.append("%s: 까닭 없이 버렸다(%d자 이상 적는다)" % (곳, 설["까닭하한"]))
        for b in 번들:
            온[b] = 처
    빠 = [x for x in 재료 if x["번호"] not in 온]
    if 빠:
        걸.append("재료 도착표에 없는 재료 %d건: %s" % (len(빠), " · ".join("%s(%s)" % (x["번호"], x["이름"][:20]) for x in 빠[:6])))
    return 걸


def _원고글모두(가정):
    """실음을 확인할 원고 글. 재료 도착표와 표물림의 까닭은 뺀다."""
    낸 = []

    def 훑(v):
        if isinstance(v, str):
            낸.append(v)
        elif isinstance(v, dict):
            for k, y in v.items():
                if k not in ("재료도착", "표물림"):
                    훑(y)
        elif isinstance(v, list):
            for y in v:
                훑(y)
    훑(가정.get("Narrative"))
    훑(가정.get("관측"))
    return _빼기("\n".join(낸))


def 걸림(가정, r, 실림=lambda t: bool(_글(t))):
    """원고 요건 「회사절」 의 걸린 까닭들. r 은 `요건(맥)` 의 줄이다."""
    설 = 설정()
    관 = 가정.get("관측") if isinstance(가정.get("관측"), dict) else {}
    v = 관.get("회사")
    if not isinstance(v, dict) or not v:
        return ["원고가 없다(묶음 G8 이 여덟 칸을 쓴다)"]
    꼴 = 꼴걸림(v)
    if 꼴:
        return [꼴]
    걸, 군, 물 = 물림걸림(v, 설), _군이름(가정, 설), 물린표(v, 설)
    for x in 설["칸"]:
        걸 += _칸걸림(x, v.get(x["키"]), r, 군, 설, 실림, 물)
    같 = 같은글([t for x in 설["칸"] for t in 칸글들(v.get(x["키"]))], r.get("설계도") or {}, 설["같은글"]["문장하한"])
    if 같:
        걸.append("설계도 글을 그대로 옮긴 문장 %d개(독자에게 새로 쓴다): 「%s」" % (len(같), 같[0][:40]))
    return 걸 + 도착걸림(v.get("재료도착"), r.get("재료") or [], _원고글모두(가정), 설)


# ══════════════════════════════════════════════════════════ 표와 그림

_표이름 = {"주주": "주주에 관한 사항", "자회사": "타법인출자 현황", "고객집중": "연결 주석의 주요 고객", "판매경로": "판매경로", "연구개발": "연구개발비용", "배당": "주요배당지표"}


def _접수(맥, 칸):
    d = ((getattr(맥, "원", None) or {}).get("파일") or {}).get("회사재료") or {}
    x = (d.get("출처") or {}).get(칸) or {}
    return "출처: 정기보고서 「%s」(접수번호 %s, 기준일 %s)." % (_표이름[칸], x.get("접수번호"), x.get("기간끝")) if x else ""


def _P():
    import 레터1부                                            # noqa: PLC0415
    return 레터1부


def _B():
    import 레터본문                                           # noqa: PLC0415
    return 레터본문


def _표블록(맥, 칸, 제목, 머, 줄들, 덧="", 정렬=None):
    return ["**표. %s**" % 제목, ""] + _P()._표(머, 줄들, 정렬) + ["", " ".join(x for x in (_접수(맥, 칸), 덧) if x), ""]


def 고객표(맥):
    d = 표재료(맥, "고객집중")
    if not d:
        return []
    줄 = [[맥.바깥글(x["이름"]), 맥.수(_K % ("고객집중:줄:%d:금액" % i), "금액"), 맥.수(_K % ("고객집중:줄:%d:몫" % i), "퍼1")] for i, x in enumerate(d["줄"])]
    if len(줄) > 1:
        줄.append(["합계", 맥.식(["합"] + [_K % ("고객집중:줄:%d:금액" % i) for i in range(len(d["줄"]))], "금액"), 맥.수(_K % "고객집중:합몫", "퍼1")])
    return _표블록(맥, "고객집중", "매출의 10%%를 넘는 고객(%s)" % d["기간"], ["고객", "매출", "전체 매출에서 차지하는 몫"], 줄, "이름은 회사가 공시한 그대로입니다.")


def 경로그림(맥):
    d = 표재료(맥, "판매경로")
    if not d or len(d["기간"]) < 2:
        return []
    B, 차 = _B(), list(range(len(d["기간"])))[::-1]             # 공시는 새 기간이 앞이고 그림은 옛 기간이 앞이다
    with B._키기록(맥) as 키들:
        줄 = [[맥.바깥글(x["이름"])] + [맥.수(_K % ("판매경로:줄:%d:금액:%d" % (i, k)), "금액") if x["금액"][k] else "—" for k in 차] for i, x in enumerate(d["줄"])]
    return B._그림블록(맥, "판매경로", "파는 길마다의 매출", "막대는 기간마다의 매출을 파는 길로 나눠 쌓은 것입니다. 달수가 적힌 막대는 그 달수만큼의 매출입니다.",
                    ["그림의 값"] + [d["기간"][k] for k in 차], 줄, 키들=키들)


def 경로표(맥):
    d = 표재료(맥, "판매경로")
    if not d:
        return []
    줄 = [[맥.바깥글(x["이름"])] + [맥.수(_K % ("판매경로:줄:%d:몫:%d" % (i, k)), "퍼1") if x["금액"][k] else "—" for k in range(len(d["기간"]))] for i, x in enumerate(d["줄"])]
    return _표블록(맥, "판매경로", "파는 길마다 매출에서 차지하는 몫", ["파는 길"] + d["기간"], 줄)


def 자회사표(맥):
    d = 표재료(맥, "자회사")
    if not d:
        return []
    칸 = lambda i, k: 맥.수(_K % ("자회사:줄:%d:%s" % (i, k)), "금액") if d["줄"][i].get(k) is not None else "—"      # noqa: E731
    줄 = [[맥.바깥글(x["이름"]), 맥.수(_K % ("자회사:줄:%d:지분율" % i), "퍼1"), 칸(i, "장부가액"), 칸(i, "총자산"), 칸(i, "순손익")] for i, x in enumerate(d["줄"])]
    덧 = "자산과 순손익은 그 회사의 최근 사업연도 값입니다."
    if d["모두"] > len(d["줄"]):
        덧 += " 이 밖에도 지분을 가진 회사가 더 있어 장부가액이 큰 곳부터 실었습니다."
    return _표블록(맥, "자회사", "자회사와 지분을 가진 회사", ["회사", "지분율", "장부가액", "총자산", "순손익"], 줄, 덧)


def 연구표(맥):
    d = 표재료(맥, "연구개발")
    if not d:
        return []
    기 = range(len(d["기간"]))
    줄 = [["연구개발비"] + [맥.수(_K % ("연구개발:금액:%d" % k), "금액") if d["금액"][k] is not None else "—" for k in 기],
         ["매출에서 차지하는 몫"] + [맥.수(_K % ("연구개발:몫:%d" % k), "퍼1") if d["몫"][k] is not None else "—" for k in 기]]
    return _표블록(맥, "연구개발", "연구개발비", ["구분"] + d["기간"], 줄)


def 주주표(맥):
    d = 표재료(맥, "주주")
    if not d:
        return []
    줄 = [[맥.바깥글(x["이름"]), x["관계"], 맥.수(_K % ("주주:줄:%d:지분율" % i), "퍼2")] for i, x in enumerate(d["줄"])]
    덧 = "최대주주와 특수관계인의 지분을 모두 더하면 %s입니다." % 맥.수(_K % "주주:최대주주쪽합", "퍼2") if d.get("최대주주쪽합") else ""
    return _표블록(맥, "주주", "주요 주주와 지분율", ["주주", "관계", "지분율"], 줄, 덧, ["l", "l", "r"])


def 주주그림(맥):
    d = 표재료(맥, "주주")
    if not d or len(d["줄"]) < 3:
        return []
    B = _B()
    with B._키기록(맥) as 키들:
        줄 = [[맥.바깥글(x["이름"]), 맥.수(_K % ("주주:줄:%d:지분율" % i), "퍼1")] for i, x in enumerate(d["줄"])]
    return B._그림블록(맥, "주주구성", "주요 주주의 지분율(%)", "막대는 공시에 이름이 오른 주주와 회사가 가진 자기주식의 지분율입니다.", ["그림의 값", "지분율"], 줄, 키들=키들)


def 배당표(맥):
    d = 표재료(맥, "배당")
    if not d or not any(d["주당"]):
        return []
    기 = [k for k in range(len(d["기간"])) if d["주당"][k]]
    칸 = lambda k, 이, 꼴: 맥.수(_K % ("배당:%s:%d" % (이, k)), 꼴) if d[이][k] is not None else "—"      # noqa: E731
    줄 = [["주당 배당금"] + [칸(k, "주당", "주당") for k in 기], ["배당금 총액"] + [칸(k, "총액", "금액") for k in 기],
         ["순이익에서 배당으로 나간 몫"] + [칸(k, "성향", "퍼1") for k in 기]]
    빈 = [x[0] for x in 줄 if all(c == "—" for c in x[1:])]          # 1.6 16가 — 적자 해는 공시도 배당성향을 「-」 로 적는다. 빈 줄은 싣지 않고 까닭을 적는다
    줄 = [x for x in 줄 if x[0] not in 빈]
    덧 = " ".join(([("순이익이 적자인 해는 공시가 배당성향을 적지 않아 그 줄을 뺐습니다.")] if "순이익에서 배당으로 나간 몫" in 빈 else [])
                 + (["공시에 값이 없는 줄(%s)은 뺐습니다." % ", ".join(x for x in 빈 if x != "순이익에서 배당으로 나간 몫")]
                    if any(x != "순이익에서 배당으로 나간 몫" for x in 빈) else []))      # 1.6 16가 검토 — 적자 문구는 성향 줄을 뺐을 때만
    return _표블록(맥, "배당", "지난 배당", ["구분"] + [d["기간"][k] for k in 기], 줄, 덧)


def _제품표(맥):
    import 레터본편덧 as D                                    # noqa: PLC0415
    return D.제품군표(맥)[2:] + D.매출구성그림(맥)            # 앞 두 줄은 소제목이다. 소제목은 이 절이 단다


칸표 = {"무엇을파나": _제품표, "누가사나": 고객표, "어떻게파나": lambda 맥: 경로그림(맥) + 경로표(맥), "자회사": 자회사표, "연구개발": 연구표,
      "주주와배당": lambda 맥: 주주그림(맥) + 주주표(맥) + 배당표(맥)}


# ══════════════════════════════════════════════════════════ 절

def _출처줄(맥, v, 곳):
    t = 맥.원고글(_글(v.get("출처")), 곳) if _글(v.get("출처")) else ""
    return ["출처: %s." % re.sub(r"^출처:\s*", "", t).rstrip("."), ""] if t else []


def 절(맥, 번):
    import 레터이야기 as N                                     # noqa: PLC0415
    L = _B().머리("회사", 번)
    관 = 맥.가정.get("관측") if isinstance(맥.가정.get("관측"), dict) else {}
    원 = 관.get("회사") if isinstance(관.get("회사"), dict) else {}
    for x in 설정()["칸"]:
        키, 곳 = x["키"], "%s.%s" % (자리, x["키"])
        v = 원.get(키) if isinstance(원.get(키), dict) else {}
        빈, 표 = 빈까닭(v), (칸표[키](맥) if 키 in 칸표 else [])
        몸 = []
        if 빈 and not 표:
            if 빈[0] == "해당없음":
                continue
            몸 = ["확인 불가. %s 찾은 곳: %s." % ((맥.원고글(빈[1], 곳) or "").rstrip(".") + ".", (맥.원고글(_글(v.get("찾은곳")), 곳) or "적지 않음").rstrip(".")), ""]
        for t in _글들(v.get("글")):
            g = N.펴기(맥, t, 곳 + ".글")
            몸 += [g, ""] if g else []
        for i, y in enumerate(v.get("제품군풀이") or []):
            g = N.펴기(맥, y.get("글"), "%s.제품군풀이[%d]" % (곳, i)) if isinstance(y, dict) else ""
            if g:
                몸 += ["**%s.** %s" % (맥.원고글(_글(y.get("제품군")), 곳) or "제품군", g), ""]
        몸 += _출처줄(맥, v, 곳) if 몸 and not 빈 else []
        if 몸 or 표:
            L += ["### %s" % x["소제목"], ""] + 몸 + 표
    맥.서술("회사")
    return L


def 부록(맥):
    """본편에 싣지 않고 부록으로 보낸 회사 재료의 표(재료 도착표의 「부록」 줄)."""
    관 = 맥.가정.get("관측") if isinstance(맥.가정.get("관측"), dict) else {}
    v = 관.get("회사") if isinstance(관.get("회사"), dict) else {}
    return 부록표(맥, v.get("재료도착"), 자리, "회사자료", "본편에 싣지 않은 회사 자료")


def 부록표(맥, 도착, 자리, 열쇠, 제목):
    줄 = []
    for i, x in enumerate(도착 or []):
        if isinstance(x, dict) and x.get("처리") == "부록":
            g = 맥.원고글(_글(x.get("글")), "%s.재료도착[%d]" % (자리, i))
            if g:
                줄.append([g, 맥.원고글(_글(x.get("출처")), 자리) or "—"])
    if not 줄:
        return []
    글자 = chr(ord(max(맥.부록글.values())) + 1)
    맥.부록글[열쇠] = 글자
    return ["## 부록 %s. %s" % (글자, 제목), ""] + _P()._표(["내용", "출처"], 줄, ["l", "l"]) + [""]


# ══════════════════════════════════════════════════════════ 게이트(편집본)

def _절블록(편, 머리말):
    import 레터쪽 as _쪽                                      # noqa: PLC0415
    절들 = [x for x in _쪽.문서나누기(편)["절"] if _쪽.절머리말(x["제목"]) == 머리말]
    return _쪽.블록나누기(절들[0]["줄"], 절들[0]["번"]) if 절들 else None


def 표줄(편, 머리말):
    """편집본 한 절의 {표 제목: [행 …]}. 제목의 「표.」 · 번호 · 굵은 표시는 걷는다."""
    return {re.sub(r"^표\s*\d*\s*\.\s*", "", (b.get("제목") or "").replace("*", "").strip()): b["표들"][0][2] for b in _절블록(편, 머리말) or [] if b["종류"] == "표"}


def 산문(편, 머리말=머리말):
    """편집본 한 절(기본은 회사 절)의 {소제목: [문단 …]}. 절이 없으면 None. 표 · 그림 · 출처 줄은 뺀다."""
    블 = _절블록(편, 머리말)
    if 블 is None:
        return None
    낸 = {}
    for b in 블:
        키 = (b.get("맥락") or "").strip()
        낸.setdefault(키, [])
        if b["종류"] in ("문단", "목록") and _글(b.get("글")) and not b["글"].startswith("출처:"):
            낸[키].append(b["글"])
    return 낸


def 편집점검(편, 가정):
    """교열이 회사 절을 지우거나 줄이지 않았나. 원고에 회사 칸이 있을 때만 본다(옛 회차의 레터는 요건판이 가른다)."""
    관 = (가정 or {}).get("관측") if isinstance((가정 or {}).get("관측"), dict) else {}
    v = 관.get("회사")
    if not isinstance(v, dict) or not v:
        return []
    설, 산 = 설정(), 산문(편)
    if 산 is None:
        return ["회사 절: 본편에 「%s」 절이 없다" % 머리말]
    걸, 바탕 = [], 0
    for x in 설["칸"]:
        빈 = 빈까닭(v.get(x["키"]))
        if 빈 and 빈[0] == "해당없음":
            continue
        if x["소제목"] not in 산:
            걸.append("회사 절: 소제목 「%s」 이 없다" % x["소제목"])
        elif not 빈:
            바탕 += x["하한"]
    n = 글자수([t for ts in 산.values() for t in ts])
    if n < 바탕 * 설["편집뒤몫"]:
        걸.append("회사 절: 편집본의 산문이 %d자다(원고 하한 %d자의 %d%% 아래). 교열이 줄였으면 되살린다" % (n, 바탕, round(설["편집뒤몫"] * 100)))
    return 걸
