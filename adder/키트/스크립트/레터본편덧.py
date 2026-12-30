# -*- coding: utf-8 -*-
"""레터 본편에 더하는 표 · 문장 · 그림과 그것이 빠지지 않았는지 보는 검사(1.3.6 카드 8).

  2절 회사        제품군 표(원고 `관측.제품군`) · 매출 구성 그림(1.4.0 부터 `레터회사.py` 가 부른다)
  3절 업황과 경쟁  시장 크기 한 줄(원고 `관측.시장규모` 의 옛 꼴. 절은 `레터산업.py` 가 짓는다) · 업계 매출에서 차지하는 비중 그림
  4절 추정 구조    영업이익 · 순이익 방향이 다를 때의 까닭 · 영업이익률 그림
  5절 매출 추정    가정한 증가율의 방향이 최근 실적과 반대인 매출 구분
  16절 역산       주가 추이 그림

숫자는 `_raw/본편재료.json`(장부 키 「파일:본편재료:…」)과 엔진 결과에서만 읽는다. 원천이 없으면 「확인 불가」 로 적고, 그림은 싣지 않는다."""
from __future__ import annotations

import re

제품군머리 = "### 제품과 고객"
위험머리 = "### 주요 위험과 전파 경로"
시장머리 = "시장 크기와 성장률:"
반대머리 = "### 반대 논거"
확인불가 = "확인 불가"
제품군칸 = (("제품군", "제품군"), ("제품", "대표 제품"), ("쓰임", "쓰임"), ("고객", "사는 고객"), ("판매경로", "파는 길"), ("자회사", "자회사 역할"), ("출처", "출처"))
제품군필수 = ("제품군", "제품", "쓰임", "고객", "판매경로", "출처")
시장칸 = ("시장", "크기", "성장률", "출처")
_K = "파일:본편재료:%s"


def _B():
    import 레터본문                                           # noqa: PLC0415 레터본문이 이 모듈을 부른다(늦게 부른다)
    return 레터본문


def _P():
    import 레터1부                                            # noqa: PLC0415
    return 레터1부


def _근():
    import 추정근거                                           # noqa: PLC0415
    return 추정근거


def _n(x):
    return float(x) if isinstance(x, (int, float)) and not isinstance(x, bool) and x == x else None


def 재(맥, 칸):
    return (((getattr(맥, "원", None) or {}).get("파일") or {}).get("본편재료") or {}).get(칸)


def 불가글(v):
    """원고 칸의 {확인불가: 까닭} 의 까닭 글(아니면 빈 글). 까닭이 열 글자에 못 미치면 빈 핑계로 본다."""
    g = v.get("확인불가") if isinstance(v, dict) else None
    return g.strip() if isinstance(g, str) and len(g.strip()) >= 10 else ""


def _관(맥, 키):
    관 = 맥.가정.get("관측")
    return 관.get(키) if isinstance(관, dict) else None


def _불가줄(맥, 머, v, 자리):
    글 = 맥.원고글(불가글(v), 자리) if 불가글(v) else ""
    return "%s: %s. %s" % (머, 확인불가, 글 or "원고에 적힌 자료가 없습니다.")


# ══════════════════════════════════════════════════════════ 원고 칸의 꼴(요건 · 넣기가 함께 쓴다)

def 원고걸림(키, v):
    """관측.<키> 원고의 꼴을 보고 걸린 까닭(없으면 빈 글)."""
    if 불가글(v):
        return ""
    if 키 == "순이익까닭":
        return "" if isinstance(v, dict) and all(isinstance(v.get(k), str) and v[k].strip() for k in ("글", "출처")) else "{글, 출처} 또는 {확인불가: 까닭} 이 아니다"
    if not (isinstance(v, list) and v and all(isinstance(x, dict) for x in v)):
        return "줄 목록이거나 {확인불가: 까닭} 이어야 한다(까닭은 열 글자 이상)"
    필 = {"제품군": 제품군필수, "시장규모": 시장칸, "방향까닭": ("구분", "글")}[키]
    import 레터산업 as _산                                    # noqa: PLC0415
    for i, x in enumerate(v):
        if 키 == "시장규모" and _산.연도줄인가(x):            # 1.4.0. 해마다의 금액이 있는 줄
            까 = _산.연도줄걸림(x, _산.설정())
            if 까:
                return "%d번 줄 %s" % (i + 1, 까)
            continue
        빈 = [k for k in 필 if not ("%s" % (x.get(k) or "")).strip()]
        if 빈:
            return "%d번 줄 %s 이 비었다(모르면 「%s」)" % (i + 1, " · ".join(빈), 확인불가)
    return ""


# ══════════════════════════════════════════════════════════ 2절 · 3절

def 제품군표(맥):
    P, v = _P(), _관(맥, "제품군")
    줄 = [x for x in v if isinstance(x, dict) and x.get("제품군")] if isinstance(v, list) else []
    L = [제품군머리, ""]
    if not 줄:
        return L + [_불가줄(맥, "제품군별 설명", v, "관측.제품군"), ""]
    칸들 = [(k, h) for k, h in 제품군칸 if any(("%s" % (x.get(k) or "")).strip() for x in 줄)]
    줄, 칸들, 모름 = _모르는칸(맥, 줄, 칸들)
    출 = {("%s" % (x.get("출처") or "")).strip() for x in 줄}
    끝 = []
    if len(출) == 1 and "" not in 출:                         # 출처가 하나면 표 아래 한 줄로(칸이 좁아지지 않게)
        칸들 = [c for c in 칸들 if c[0] != "출처"]
        끝 = ["출처: %s." % 맥.원고글(출.pop(), "관측.제품군"), ""]
    L += ["**표. 제품군마다의 제품, 쓰임, 고객과 파는 길**", ""]
    return L + P._표([h for _k, h in 칸들], [[맥.원고글(x.get(k) or "—", "관측.제품군") or "—" for k, _h in 칸들] for x in 줄], ["l"] * len(칸들)) + [""] + 끝 + 모름


def _모르는칸(맥, 줄, 칸들):
    """「확인 불가」 를 표 칸에 늘어놓지 않는다(1.4.0). 반 넘게 모르는 칸은 표에서 빼고, 남은 빈칸은 줄표로 둔다. 뺀 칸만 표 아래 한 문장으로 적는다."""
    import 레터회사 as _회                                    # noqa: PLC0415
    P, 몫 = _P(), _회.설정()["표확인불가몫"]
    모 = lambda x, k: ("%s" % (x.get(k) or "")).strip().startswith(확인불가)      # noqa: E731
    남, 글 = [], []
    for k, h in 칸들:
        빈 = [x for x in 줄 if k not in ("제품군", "출처") and 모(x, k)]
        if len(빈) > 몫 * len(줄):
            글.append("%s 제품군마다 나눈 자료를 찾지 못해 표에 싣지 않았습니다." % P.은(h))
            continue
        남.append((k, h))
    줄 = [{k: ("" if k not in ("제품군", "출처") and 모(x, k) else v) for k, v in x.items()} for x in 줄]
    return 줄, 남, ([" ".join(글), ""] if 글 else [])


def 시장규모줄(맥):
    """해마다의 금액이 없는 옛 꼴의 시장 크기 한 줄. 연도 표는 `레터산업.시장표` 가 짓는다."""
    v = _관(맥, "시장규모")
    줄 = [x for x in v if isinstance(x, dict) and x.get("시장")] if isinstance(v, list) else []
    if not 줄:
        return [_불가줄(맥, 시장머리.rstrip(":"), v, "관측.시장규모"), ""]
    문 = ["%s %s, 성장률 %s(%s)" % tuple(맥.원고글(x.get(k), "관측.시장규모") or 확인불가 for k in 시장칸) for x in 줄]
    return ["%s %s." % (시장머리, ". ".join(문)), ""]


# ══════════════════════════════════════════════════════════ 4절 재무

_다리이름 = {"금융수익": "금융수익(이자와 금융상품에서 번 돈)", "금융비용": "금융비용(이자와 금융상품에서 잃은 돈)", "기타수익": "영업 밖의 기타수익", "기타비용": "영업 밖의 기타비용",
         "지분법이익": "지분을 가진 회사에서 온 이익", "지분법손실": "지분을 가진 회사에서 온 손실", "법인세비용": "법인세비용"}


def 실적에잇기(맥, 줄):
    """실적 표(와 그 표 주석) 바로 뒤에 영업이익 · 순이익 방향이 다를 때의 까닭과 영업이익률 그림을 잇는다.
    순이익 · 현금흐름 · 배당 표는 싣지 않는다(값에 닿지 않는 표)."""
    덧 = (방향어긋남글(맥, 재(맥, "재무")) if 재(맥, "재무") else []) + 이익률그림(맥)
    i = next((k for k, x in enumerate(줄) if x.startswith("|")), None)
    if i is None:
        return 줄 + 덧
    while i < len(줄) and 줄[i].startswith("|"):
        i += 1
    if i + 1 < len(줄) and not 줄[i].strip() and 줄[i + 1].endswith("동안의 실적입니다."):
        i += 2
    return 줄[:i] + [""] + 덧 + [x for k, x in enumerate(줄[i:]) if k or x.strip()]


def 방향어긋남글(맥, d):
    어 = d.get("방향어긋남")
    if not 어:
        return []
    P, 키 = _P(), _K % "재무:방향어긋남:"
    누 = d.get("누계") or {}
    때 = "%d년 %d개월 누계에서 " % (누["해"], 누["개월"]) if 어["곳"] == "누계" else "%d년에 " % d["해"][-1]

    def 폭(k):
        a, b = 어["앞"][k], 어["뒤"][k]
        말 = "늘었" if b > a else "줄었"
        if a > 0 and b > 0:
            return "%s %s" % (맥.식(["절대", ["괴리", 키 + "뒤:" + k, 키 + "앞:" + k]], "퍼1"), 말)
        return "%s에서 %s %s" % (맥.수(키 + "앞:" + k, "금액"), P.으로(맥.수(키 + "뒤:" + k, "금액")), 말)
    문 = ["%s영업이익은 %s지만 순이익은 %s습니다." % (때, 폭("영업이익"), 폭("순이익"))]
    큰 = 어.get("큰항목")
    if 큰 and 어.get("닫힘"):
        문.append("순이익을 반대쪽으로 가장 크게 움직인 항목은 %s입니다. %s에서 %s %s습니다." % (
            _다리이름.get(큰["이름"], 큰["이름"]), 맥.수(키 + "큰항목:앞", "금액"), P.으로(맥.수(키 + "큰항목:뒤", "금액")), "늘었" if 큰["뒤"] > 큰["앞"] else "줄었"))
    v = _관(맥, "순이익까닭")
    글 = 맥.원고글(v.get("글"), "관측.순이익까닭") if isinstance(v, dict) and v.get("글") else ""
    문.append("%s(%s)." % (글.rstrip("."), 맥.원고글(v.get("출처"), "관측.순이익까닭") or "출처 " + 확인불가) if 글 else
             "그렇게 된 까닭: %s. %s" % (확인불가, (맥.원고글(불가글(v), "관측.순이익까닭") if 불가글(v) else "") or "공시에서 까닭을 확인하지 못했습니다."))
    if 글 and len(문) > 2:
        문[1] = 문[1].split(". ")[0] + "."                # 까닭 글과 겹치는 금액 문장은 뺀다(항목 이름은 둔다)
    return [" ".join(문), ""]


# ══════════════════════════════════════════════════════════ 5절 방향

def _방향문턱():
    import 레터정합                                           # noqa: PLC0415
    return float((레터정합.설정().get("방향반대") or {}).get("최소변화") or 0.005)


def 방향반대들(맥):
    """[(구분 번호, 실적 식, 예측 식, 실적 해 열, 예측 해 열)] 마지막 회계연도 증가율과 첫 온전한 예측 연도 증가율의 부호가 반대인 매출 구분."""
    P = _P()
    실 = [c for c in 맥.FY실적 if _n(맥.값("R:기준:4.Sales:54:%s" % c)) is not None]
    예 = [c for c in 맥.예측열 if (_n(맥.속성.get(c, {}).get("개월")) or 12) == 12]
    if len(실) < 2 or not 예:
        return []
    끝, 첫 = 실[-1], 예[0]
    전해 = (맥.회계연도(첫) or 0) - 1
    밑열 = [c for c in 맥.실적열 + 맥.예측열 if 맥.회계연도(c) == 전해]
    if not 밑열:
        return []
    문, 낸 = _방향문턱(), []
    for x in 맥.구.get("매출구분") or []:
        줄 = P._금액줄.get(x.get("번호"))
        if not 줄 or x.get("상위"):
            continue
        K = "R:기준:4.Sales:%s:%%s" % 줄
        값 = {c: _n(맥.값(K % c)) for c in {실[-2], 끝, 첫, *밑열}}
        if any(v is None for v in 값.values()) or min(값[실[-2]], sum(값[c] for c in 밑열)) <= 0:
            continue
        a, b = 값[끝] / 값[실[-2]] - 1, 값[첫] / sum(값[c] for c in 밑열) - 1
        if a * b < 0 and min(abs(a), abs(b)) >= 문:
            밑 = K % 밑열[0] if len(밑열) == 1 else ["합"] + [K % c for c in 밑열]
            낸.append((x["번호"], ["괴리", K % 끝, K % 실[-2]], ["괴리", K % 첫, 밑], 끝, 첫, a))
    return 낸


def 방향반대글(맥):
    들 = 방향반대들(맥)
    if not 들:
        return []
    import 레터 as _L                                         # noqa: PLC0415
    P, v = _P(), _관(맥, "방향까닭")
    까 = {("%s" % x.get("구분")).strip(): x for x in v if isinstance(x, dict)} if isinstance(v, list) else {}
    문 = []
    for s, 실식, 예식, 끝, 첫, a in 들:
        이 = _근().매출말(_L.구분이름(맥.구, s))
        문.append("%s %s에 %s %s지만 %s에는 %s %s고 가정했습니다." % (
            P.은(이), 맥.열말(끝), 맥.식(["절대", 실식], "퍼1"), "줄었" if a < 0 else "늘었", 맥.열말(첫), 맥.식(["절대", 예식], "퍼1"), "늘어난다" if a < 0 else "줄어든다"))
        글 = 맥.원고글((까.get(_L.구분이름(맥.구, s)) or {}).get("글"), "관측.방향까닭")
        문.append(글 if 글.endswith(".") else 글 + "." if 글 else "방향을 바꿔 가정한 까닭: %s." % 확인불가)
    return ["최근 실적과 방향이 반대인 가정이 있습니다. " + " ".join(문), ""]


# ══════════════════════════════════════════════════════════ 그림 넷

def 매출구성그림(맥):
    """지난 회계연도 셋까지와 마지막 예측 연도의 구분별 매출. 구분이 하나면 싣지 않는다."""
    import 레터 as _L                                         # noqa: PLC0415
    B, P = _B(), _P()
    구 = [(x["번호"], P._금액줄[x["번호"]]) for x in 맥.구.get("매출구분") or [] if P._금액줄.get(x.get("번호")) and not x.get("상위")]
    열 = [c for c in 맥.FY실적 if _n(맥.값("R:기준:4.Sales:54:%s" % c)) is not None][-3:]
    if len(구) < 2 or len(열) < 2:
        return []
    열 = 열 + [맥.끝예측]
    with B._키기록(맥) as 키들:
        줄들 = [[_근().매출말(_L.구분이름(맥.구, s))] + [맥.수("R:기준:4.Sales:%s:%s" % (z, c), "금액") if (_n(맥.값("R:기준:4.Sales:%s:%s" % (z, c))) or 0) > 0 else "—"
                                        for c in 열] for s, z in 구]
    줄들 = [r for r in 줄들 if any(c != "—" for c in r[1:])]
    if len(줄들) < 2:
        return []
    return B._그림블록(맥, "매출구성", "매출 구분별 금액", "막대는 해마다의 매출을 매출 구분별로 쌓은 것입니다. 마지막 막대는 기준 시나리오의 추정입니다.",
                    ["그림의 값"] + [맥.표기(c) for c in 열], 줄들, 키들=키들)


def 이익률그림(맥):
    d = 재(맥, "이익률")
    if not d or len(d["해"]) < 3:
        return []
    B = _B()
    with B._키기록(맥) as 키들:
        줄 = ["영업이익률 · 회사 공시"] + [맥.수(_K % ("이익률:값:%d" % i), "퍼1") for i in range(len(d["해"]))]
    return B._그림블록(맥, "이익률추이", "회계연도마다의 영업이익률(%)", "선은 회사 공시의 한 해 영업이익을 매출로 나눈 값입니다. 분기 누계는 넣지 않았습니다.",
                    ["그림의 값"] + ["%d년" % y for y in d["해"]], [줄], 키들=키들)


def _기간출처(k):
    """기간 이름의 괄호 안 출처(「2025년(IDC)」 은 IDC). 괄호가 없으면 빈 글."""
    m = re.search(r"[(（]([^()（）]*)[)）]\s*$", "%s" % k)
    return re.sub(r"\s+", "", m.group(1)).lower() if m else ""


def 몫그림(맥):
    """업계 매출에서 차지하는 비중(원고 `관측.경쟁` 의 점유율)의 추이. 대상회사와 값이 가장 많이 선 경쟁사 둘까지.
    조사기관이 다른 값은 한 선으로 잇지 않는다. 기간이 가장 많은(같으면 더 최근까지 선) 출처 하나의 값으로만 그리고, 세 기간이 안 되면 그림을 뺀다."""
    v = _관(맥, "경쟁")
    줄 = [x for x in v if isinstance(x, dict) and isinstance(x.get("점유율"), dict)] if isinstance(v, list) else []
    수꼴 = re.compile(r"^\s*\d+(?:\.\d+)?\s*%\s*$")
    대상 = next((x for x in 줄 if x.get("대상") is True), None)
    묶음 = {}
    for k in sorted(k for k, g in (대상 or {}).get("점유율", {}).items() if 수꼴.match("%s" % g)):
        묶음.setdefault(_기간출처(k), []).append(k)
    기간 = max(묶음.values(), key=lambda v: (len(v), v[-1]), default=[])[-6:]
    if len(기간) < 3:
        return []
    남 = sorted((x for x in 줄 if x is not 대상 and sum(1 for k in 기간 if 수꼴.match("%s" % x["점유율"].get(k))) >= 2),
               key=lambda x: -sum(1 for k in 기간 if 수꼴.match("%s" % x["점유율"].get(k))))[:2]
    줄들 = [["비중 · " + (맥.원고글(x["회사"], "관측.경쟁") or "대상회사")] + [맥.원고글("%s" % x["점유율"][k], "관측.경쟁") if 수꼴.match("%s" % x["점유율"].get(k)) else "—" for k in 기간] for x in [대상] + 남]
    return ["<!-- 그림:몫추이 -->", "**그림. 업계 매출에서 차지하는 비중의 추이(%)** — 선은 회사마다 업계 매출에서 차지하는 비중입니다. 출처: 경쟁사 비교 표에 적은 자료.", ""] \
        + _P()._표(["그림의 값"] + ["%s" % k for k in 기간], 줄들) + [""]


def 주가그림(맥):
    d = 재(맥, "주가")
    if not d or len(d) < 4:
        return []
    B = _B()
    with B._키기록(맥) as 키들:
        줄 = ["주가 · 분기 끝"] + [맥.수(_K % ("주가:%d:값" % i), "주당") for i in range(len(d))]
    return B._그림블록(맥, "주가추이", "분기 끝 주가와 마지막 날 주가", "선은 분기 마지막 거래일의 주가를 이은 것이고 마지막 점은 자료가 있는 마지막 날의 주가입니다.",
                    ["그림의 값"] + [x["이름"] for x in d], [줄], 키들=키들)


# ══════════════════════════════════════════════════════════ 17절 다음 발표

# 글에 적힌 해. 견주는 밑으로만 쓴 해(「2025년 대비」 · 「2025년 4분기보다」)는 재는 해가 아니다
_글해 = re.compile(r"(?<!\d)(20\d\d)(?=\s*(?:년|상반기|하반기|[1-4]분기))(?!\s*년?\s*(?:[1-4]분기|상반기|하반기|말|연간)?\s*(?:대비|보다|수준))|FY\s*(20\d\d)(?!\d)")


def _신호해(맥, x):
    """신호 기준선이 재는 회계연도. 문턱값의 열, 없으면 문턱 글, 그다음 신호 글에 적힌 해(여럿이면 마지막 해). 모르면 None."""
    c = (x.get("문턱값") or {}).get("열") if isinstance(x.get("문턱값"), dict) else None
    해 = 맥.회계연도(c) if c else None
    if 해 is not None:
        return 해
    for k in ("문턱", "신호"):
        해들 = [int(a or b) for a, b in _글해.findall(re.sub(r"\{[^{}]*\}", " ", "%s" % (x.get(k) or "")))]
        if 해들:
            return max(해들)
    return None


# ══════════════════════════════════════════════════════════ 머리 문장과 딸린 표 · 목록(쪽 배치 · 게이트가 함께 쓴다)

_이끄는끝 = re.compile(r"(?::|다음과 같습니다\.|다음 항목은 [^.]*\.|아래 표와 같습니다\.|아래와 같습니다\.)\s*$")
# 표가 없으면 뜻이 서지 않는 문장(표 읽는 법 · 표에서 뺀 것). 앞의 표와 함께 옮긴다
_표주석 = re.compile(r"^(?:한가운데 값|실적과 예측에 금액이 없는 |열 정의|표의 |이 표|위 표|구분은 |출처:|「[^」]+」(?:은|는) |가정 하나만 바꾸고 |가정을 하나씩 바꾼 결과|"
                 r"그 가정을 범위의 |두 가정을 함께 범위의 |EV는 |금액은 최종 예측|순이익은 지배주주|기간별 가정은 시나리오|괄호 안은 )")


def 이끄는문장인가(글):
    """바로 뒤의 표 · 목록을 여는 문장인가."""
    return bool(_이끄는끝.search((글 or "").strip()))


def 한묶음(블들):
    """절의 블록 목록(`레터쪽.블록나누기`)의 묶음 번호 목록. 여는 문장과 바로 뒤의 표 · 목록, 표와 바로 뒤의 읽는 법 문장이 같은 번호다."""
    낸, k, 표짝 = [], -1, None                                 # 표짝: 읽는 법 문장이 기댈 표의 묶음 번호(사이에 그림 · 다른 읽는 법 문장만 있을 때)
    for i, b in enumerate(블들):
        앞 = 블들[i - 1] if i else None
        if b.get("소제목") or 앞 is not None and b.get("고지") != 앞.get("고지"):
            표짝 = None
        주석 = b["종류"] == "문단" and 표짝 is not None and bool(_표주석.match(b.get("글") or ""))
        if 주석:
            낸.append(표짝)
            continue
        if not (b["종류"] in ("표", "목록") and 앞 is not None and 앞["종류"] == "문단" and b.get("고지") == 앞.get("고지") and 이끄는문장인가(앞.get("글"))):
            k += 1
        낸.append(k)
        표짝 = k if b["종류"] == "표" else 표짝 if b["종류"] == "그림" else None
    return 낸


def 잘림들(블들, 남김=None):
    """여는 문장만 남고 딸린 표 · 목록이 없는 자리의 글. 남김(블록 id 모음)을 주면 그 블록만 남은 것으로 본다."""
    남 = [b for b in 블들 if 남김 is None or b["id"] in 남김]
    걸 = []
    짝 = dict(zip([b["id"] for b in 블들], 한묶음(블들)))
    표있음 = {짝[b["id"]] for b in 남 if b["종류"] == "표"}
    표묶음 = {짝[b["id"]] for b in 블들 if b["종류"] == "표"}
    걸 += [(b.get("글") or "")[:60] for b in 남 if b["종류"] == "문단" and 짝[b["id"]] in 표묶음 - 표있음 and _표주석.match(b.get("글") or "")]
    for i, b in enumerate(남):
        뒤 = 남[i + 1] if i + 1 < len(남) else None
        if b["종류"] == "문단" and 이끄는문장인가(b.get("글")) and (뒤 is None or 뒤["종류"] not in ("표", "목록", "그림") or 뒤.get("소제목")):
            걸.append((b.get("글") or "")[-60:])
        if b["종류"] == "소제목":
            걸.append("소제목 「%s」 아래에 글이 없다" % b.get("글"))
    return 걸


def 영표인가(b):
    """값이 모두 0 이거나 빈칸인 표. 숫자 칸이 하나도 없는 글 표는 아니다."""
    if b.get("종류") != "표":
        return False
    수 = 0
    for _머, _정, 행 in b.get("표들") or []:
        for r in 행:
            for c in r[1:]:
                c = re.sub(r"[*\s]", "", c)
                if c in ("", "-", "—", "합계", "가정", "결과", "밑"):
                    continue
                if not re.match(r"^[-−+]?0(?:\.0+)?(?:%p?|원|억원|조원|달러|배|일)?$", c):
                    return False
                수 += 1
    return 수 > 0


def 본편검사(편, 반대필요):
    """게이트. 본편에 위험 표 · 반대 논거 표가 있나(원천이 없으면 「확인 불가」 로 적은 줄), 여는 문장만 남은 자리가 없나를 보고 걸린 글을 낸다."""
    import 레터쪽 as _쪽                                      # noqa: PLC0415
    나 = _쪽.문서나누기(편)
    걸 = []
    if not 나["절"]:
        return 걸
    절블 = [(절, _쪽.블록나누기(절["줄"], 절["번"])) for 절 in 나["절"]]
    for 머, 말, 필 in ((위험머리, "위험 표", True), (반대머리, "반대 논거 표", 반대필요)):
        말머 = 머.lstrip("# ")
        묶 = [b for _절, 블 in 절블 for b in 블 if (b.get("맥락") or "").startswith(말머)]
        if 필 and not any(b["종류"] == "표" or 확인불가 in (b.get("글") or "") for b in 묶):
            걸.append("본편: %s가 없다(소제목 「%s」 아래에 표를 두거나, 원천이 없으면 「%s」 와 까닭을 적는다)" % (말, 말머, 확인불가))
    for 절, 블 in 절블:
        걸 += ["본편 %s절: 여는 문장 뒤에 표나 목록이 없다 「%s」" % (절["번"], g) for g in 잘림들(블)]
    return 걸
