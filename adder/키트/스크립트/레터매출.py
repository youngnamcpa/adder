# -*- coding: utf-8 -*-
"""레터 본편 「매출 추정」 절. 독자가 표의 숫자만으로 해마다의 매출을 따라 셈하고, 숫자마다 왜 그 값인지 읽게 한다.

소제목의 차례(`매출절설정.json`): 지난 실적 / 올해 남은 기간의 셈 / 해마다의 증가율과 금액, 고른 셈과 까닭 / 세 시나리오 / 모르는 것.
표와 그림의 숫자는 모두 코드가 셈한다. 원고(묶음 G2)는 까닭만 쓴다.

원고의 꼴
    Narrative.절글.매출        추정 블록의 꼴(`레터원고.블록요건`). 비중이 문턱을 넘는 구분은 모두 줄 문단을 쓴다
    관측.매출  {"산식": [{"가정": "30", "시나리오": "기준", "때": "남은기간" · "첫해" · "그뒤",
                        "지문": 요건표가 준 글, "밑값": 무엇을 밑값으로 삼았나, "견준값": [{"자": 코드가 셈하는 자} 또는 {"무엇", "값", "출처"} 둘],
                        "올린까닭": 더 낮게 잡지 않은 까닭, "낮춘까닭": 더 높게 잡지 않은 까닭, "빌려온자리": 숫자를 어디서 가져왔나(고른 값이면 그렇다고)}],
               "낙관낮은까닭": 글(요건표가 물을 때만), "재료도착": [{"재료": [번호], "처리": 실음 · 부록 · 버림, …}]}

마지막 값을 정한 쪽이 까닭을 싣는다. 주인은 가정 번호와 시나리오마다 따로다(`주인`). 규칙이 비관 · 낙관을 다시 지었어도 기준의 산식은 그대로 싣고,
규칙이 정한 시나리오에는 처음 고른 까닭을 싣지 않는다. 지문은 요건표를 낸 때의 값이다. 값이 바뀌면 지문이 달라져 까닭을 다시 묻는다."""
from __future__ import annotations

import copy
import hashlib
import io
import itertools
import json
import os
import re

import 레터회사 as C
import 추정근거 as 근
import 레터추정표 as Q

자리 = "관측.매출"
머리말 = "매출 추정"
시나리오들 = ("비관", "기준", "낙관")
때말 = {"남은기간": "올해 남은 기간", "첫해": "첫해", "그뒤": "그 뒤"}
견줌자 = {"지난최고": "지난 실적에서 가장 높은 해", "지난최저": "지난 실적에서 가장 낮은 해", "최근해": "마지막 실적 해", "올해누계": "올해 누계", "앞해": "바로 앞 해"}
산식칸 = ("밑값", "올린까닭", "낮춘까닭", "빌려온자리")
아는칸 = ("산식", "낙관낮은까닭", "재료도착")
실적제목 = "매출 구분별 지난 실적"
남은제목 = "올해 남은 기간의 매출 계산"
시나리오제목 = "세 시나리오의 해마다 매출"
셈제목 = "고른 값과 까닭"
_글 = C._글


def 설정():
    with io.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "매출절설정.json"), encoding="utf-8") as f:
        return json.load(f)


def _n(v):
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def _관(가정):
    return 가정.get("관측") if isinstance((가정 or {}).get("관측"), dict) else {}


def 원고(가정):
    v = _관(가정).get("매출")
    return v if isinstance(v, dict) else {}


def _줄들(v):
    return [x for x in v if isinstance(x, dict)] if isinstance(v, list) else []


def K(줄, c, 시="기준"):
    return "R:%s:4.Sales:%s:%s" % (시, 줄, c)


def _움직임(가정, 번):
    """그 가정에 0이 아닌 값이 하나라도 있나."""
    return any(abs(_n(v) or 0) > 1e-12 for 벌 in ((가정.get("가정") or {}).get(번) or {}).values() if isinstance(벌, dict) for v in 벌.values())


def _해글(해들):
    """[2029, 2030, 2031] → 「2029~2031년」. 이어지지 않으면 나눠 적는다."""
    묶 = []
    for y in sorted(set(해들)):
        if 묶 and y == 묶[-1][1] + 1:
            묶[-1][1] = y
        else:
            묶.append([y, y])
    return ", ".join("%d년" % a if a == b else "%d~%d년" % (a, b) for a, b in 묶)


def _합(키들):
    return 키들[0] if len(키들) == 1 else ["합"] + list(키들)


# ══════════════════════════════════════════════════════════ 매출 구분과 해

class 틀:
    """한 가정의 매출 구분과 해의 열. 해마다의 금액은 장부 식으로 낸다(누계와 남은 기간이 갈린 해는 둘의 합)."""

    def __init__(self, 맥):
        self.맥, self.원, self.가정 = 맥, 맥.원, 맥.가정
        import 레터회사그림 as F                               # noqa: PLC0415
        r = F.반기첫열(맥)
        self.누, self.남 = r if r else (None, None)
        self.실 = [c for c in 맥.FY실적 if self.값(K("54", c)) is not None]
        self.구분 = []
        for x in 맥.구.get("매출구분") or []:
            s = x.get("번호")
            if s not in 근.구분번호:
                continue
            q, p, 연간, 금액 = 근.구분번호[s]
            이 = 근.매출말(__import__("레터").구분이름(맥.구, s))
            self.구분.append({"s": s, "이름": 이, "금액": 금액, "연간": 연간, "q": "%d" % q, "p": "%d" % p if p else None, "경로": x.get("경로"), "하위": bool(x.get("상위"))})
        self.해 = [(맥.회계연도(c), [c]) for c in self.실]
        if self.남:
            self.해.append((맥.회계연도(self.남), [self.누, self.남]))
        self.해 += [(맥.회계연도(c), [c]) for c in 맥.예측열 if c != self.남]

    def 값(self, 키):
        try:
            return _n(self.맥.식값(키) if isinstance(키, list) else self.맥.값(키))
        except Exception:                                    # noqa: BLE001
            return None

    def 한해(self, 줄, 열들, 시="기준"):
        return _합([K(줄, c, 시) for c in 열들])

    def 증가(self, 줄, i, 시="기준"):
        """해 목록 i 번째 해의 앞 해보다 늘어난 비율 식. 앞 해가 없거나 0 이하면 None."""
        if i < 1:
            return None
        앞, 뒤 = self.한해(줄, self.해[i - 1][1], 시), self.한해(줄, self.해[i][1], 시)
        a = self.값(앞)
        return ["괴리", 뒤, 앞] if a is not None and a > 0 and self.값(뒤) is not None else None

    @property
    def 잎(self):
        return [x for x in self.구분 if x["경로"] != "합계" and self.값(K(x["금액"], self.해[-1][1][-1])) is not None]

    def 비중(self, x):
        낸 = []
        for 열들 in ([self.실[-1]] if self.실 else [], self.해[-1][1]):
            a, b = (self.값(self.한해(줄, 열들)) for 줄 in (x["금액"], "54")) if 열들 else (None, None)
            낸.append(a / b if a is not None and b else 0.0)
        return max(낸)

    def 큰구분(self, 설=None):
        """비중이 문턱을 넘는 구분들. 큰 차례."""
        문 = (설 or 설정())["작은구분비중"]
        return sorted((x for x in self.잎 if self.비중(x) > 문), key=lambda x: -self.비중(x))

    def 전년(self, s):
        """전년 같은 기간 누계의 장부 키. 없으면 None. 구분이 하나고 그 실적이 합계와 같으면 합계의 금액이 곧 그 구분의 금액이다."""
        k = "매:전년누계:%s" % s
        if self.누 and not self.값(k) and s != "합" and self.실 and len(self.잎) == 1 and self.잎[0]["s"] == s:
            맞 = [(self.값(K(self.잎[0]["금액"], c)), self.값(K("54", c))) for c in (self.실[-1], self.누)]
            if all(None not in z and abs(z[0] - z[1]) <= 1e-6 * abs(z[1]) for z in 맞):
                k = "매:전년누계:합"
        return k if self.누 and self.값(k) else None

    def 가격(self, x):
        """판매량과 따로 가격을 움직인 구분의 가격 가정 번호. 가격을 안 나눴거나 모두 0이면 None."""
        return x["p"] if x["경로"] == "증가율" and x["p"] and _움직임(self.가정, x["p"]) else None

    def 가정이름(self, x, 번):
        """구분 이름을 뗀 가정 이름(「판매량 증가율」 · 「판매단가 변동률」)."""
        L = __import__("레터")
        이, 앞 = L.가정이름(번, self.맥.구), L.구분이름(self.맥.구, x["s"])
        return 이[len(앞):].strip() if 이.startswith(앞) and 이 != 앞 else 이

    def 남은식(self, 줄, s):
        """(작년 남은 기간, 올해 남은 기간의 증가율) 식. 재료가 없으면 (None, None)."""
        전 = self.전년(s)
        if not 전 or not self.실:
            return None, None
        작 = ["−", K(줄, self.실[-1]), 전]
        a = self.값(작)
        return (작, ["괴리", K(줄, self.남), 작]) if a is not None and a > 0 else (작, None)


# ══════════════════════════════════════════════════════════ 전년 같은 기간

def _유형맞춤(가정, d, 설):
    """공시 유형별 매출 표(`원천_조립.json` 매출유형_주석)의 줄을 가정의 매출 구분에 맞댄다. 낸다: {구분: 전년 같은 기간 누계}.
    이름이 아니라 금액으로 고른다. 마지막 회계연도와 올해 누계가 둘 다 맞는 줄 묶음이 하나일 때만 쓴다."""
    import 도착점가드 as G                                     # noqa: PLC0415
    import 잔여기간 as R                                       # noqa: PLC0415
    v = d.get("매출유형_주석")
    열 = v.get("열이름") if isinstance(v, dict) and isinstance(v.get("열이름"), list) else []
    배 = G.단위풀기(v.get("단위") or "") if 열 else None
    환 = _n((가정.get("메타") or {}).get("환산배율")) or 1.0
    축 = R._축(가정)
    if not 배 or 축.누계 is None or not 축.FY실적:
        return {}
    누, 끝 = 축.ID[축.누계], 축.ID[축.FY실적[-1]]
    자 = [next((i for i, h in enumerate(열) if ("%s" % h).strip() in 이들), None) for 이들 in ((끝, 끝.rstrip("A")), ("당기", 누), ("전년동기",))]
    if None in 자:
        return {}
    줄 = [[_n(w[i]) for i in 자] for w in v.values() if isinstance(w, list) and w is not 열 and len(w) == len(열)]
    줄 = [[x * 배[1] / 환 for x in w] for w in 줄 if None not in w]
    원, 낸 = 가정.get("원천") or {}, {}
    for s, _경, _량, _가 in R.구분들(가정):
        벌 = 원.get("%d" % R.구분원천(s)) or {}
        목 = [_n(벌.get(끝)), _n(벌.get(누))]
        if None in 목 or min(목) <= 0:
            continue
        for k in range(1, min(4, len(줄) + 1)):                # 한 구분은 공시 줄 셋까지 묶는다
            맞 = [z for z in itertools.combinations(줄, k) if all(abs(sum(w[j] for w in z) - 목[j]) <= 설["맞대기오차"] * abs(목[j]) for j in (0, 1))]
            if 맞:
                if len(맞) == 1:
                    낸[s] = sum(w[2] for w in 맞[0])
                break
    return 낸


def 전년누계(원):
    """{"합" · 구분 번호: 전년 같은 기간 누계(가정의 금액 단위)}. 원천은 잔여 기간 도구와 같은 재료이고, 구분별 값이 없으면 공시 유형별 매출 표에서 찾는다."""
    if "_전년누계" in 원:
        return 원["_전년누계"]
    import 레터 as L                                         # noqa: PLC0415
    import 잔여기간 as R                                       # noqa: PLC0415
    가정, 낸 = 원["가정"], {}
    길 = L._가정파일(원.get("경로"), 가정) if 원.get("경로") else None
    try:
        재 = R.전년동기재료(가정, 길)
        낸 = {"%s" % s: v for s, v in 재["구분"].items()}
        if 재["합계"] is not None:
            낸["합"] = 재["합계"]
        d = C._읽기(os.path.join(os.path.dirname(os.path.abspath(길)), "_raw", "원천_조립.json")) if 길 and not 재["불일치"] else None
        for s, v in (_유형맞춤(가정, d, 설정()) if isinstance(d, dict) else {}).items():
            낸.setdefault("%s" % s, v)
    except Exception:                                        # noqa: BLE001
        pass
    원["_전년누계"] = 낸
    return 낸


# ══════════════════════════════════════════════════════════ 회사 매출 목표

_금액말 = r"(?:\d[\d,.]*\s*조\s*)?(?:\d[\d,.]*\s*(?:천억|백억|억|천만|백만|만)?\s*)?(?:원|달러)|\$\s?\d[\d,.]*\s*(?:trillion|billion|bn|million|mn)"
_목표식 = (re.compile(r"((?:[^\s,.·]+\s+)?)매출(?:액)?[^\d,.]{0,14}?(" + _금액말 + ")"), re.compile(r"((?:[^\s,.·]+\s+)?)(?<![\d,.])(" + _금액말 + r")(?:의)?\s*매출"))


def 목표읽기(글, 뒤해):
    """회사 전체 매출 목표가 든 글 → {"해", "통화", "값"}. 앞날의 해와 매출에 붙은 금액이 함께 있어야 한다. 없으면 None."""
    import 본선넘김 as N                                       # noqa: PLC0415
    글, 설 = _글(글), 설정()
    for 식 in _목표식:
        for m in 식.finditer(글):
            돈, 뒤 = N.금액읽기(m.group(2)), 글[m.end():]
            앞말 = re.search(r"([^\s,.·]*)\s*$", 글[:m.end(1)]).group(1)       # 붙여 쓴 「로봇매출」 의 「로봇」 도 잡는다
            if not 돈 or not re.fullmatch(설["목표앞말"], 앞말) or re.search(설["목표아닌말"], m.group(0)) or re.match(r"\s*(?:늘|증가|추가|더\s)", 뒤):
                continue
            때 = re.findall(r"(?<!\d)20\d\d(?!\d)|올해|금년|내년|작년|지난해|전년", 글[:m.start(2)])      # 금액 바로 앞의 때. 없으면 금액 뒤의 「(2030년)」
            끝 = re.match(r"[^\d]{0,12}\(?\s*(20\d\d)", 뒤)
            해 = 때[-1] if 때 else 끝.group(1) if 끝 else ""
            if 해.isdigit() and int(해) > 뒤해:
                return {"해": int(해), "통화": 돈[0], "값": 돈[1]}
    return None


def _끝실적(가정):
    """(마지막 실적 회계연도 열, 해)."""
    열 = sorted(c for c in ((가정.get("원천") or {}).get("62") or {}) if re.fullmatch(r"FY\d{4}A", c))
    return (열[-1], int(열[-1][2:6])) if 열 else (None, None)


def _작은목표(가정, g):
    """목표가 마지막 실적보다 크지 않은가. 회사 전체 목표로 읽을 수 없어 필요한 속도를 셈하지 않는다. 통화가 다르면 견주지 않는다."""
    메, (열, _끝) = 가정.get("메타") or {}, _끝실적(가정)
    실 = _n(((가정.get("원천") or {}).get("62") or {}).get(열))
    return g["통화"] == (메.get("표시통화") or "KRW") and 실 is not None and g["값"] / (_n(메.get("환산배율")) or 1.0) <= 실


def 목표들(가정, 전망=()):
    """{처분 줄 차례: 목표}. 처분 줄의 글에서 먼저 읽고, 없으면 그 줄이 묶은 조사 전망에서 읽는다."""
    import 본선넘김 as N                                       # noqa: PLC0415
    표, (_c, 끝), 낸 = {r["번호"]: r for r in 전망}, _끝실적(가정), {}
    for i, x in enumerate(N.조정줄들(가정)):
        if 끝 and x.get("처분"):
            for t in [x.get("회사계획"), x.get("항목")] + [표[b]["글"] for b in x.get("전망") or [] if b in 표]:
                g = 목표읽기(t, 끝)
                if g and g["통화"] == ((가정.get("메타") or {}).get("표시통화") or "KRW") and not _작은목표(가정, g):
                    낸[i] = g
                    break
    return 낸


def 빠진목표(가정, 전망):
    """조사에 있는 회사 매출 목표 가운데 회사 계획 표에 줄이 없는 것 [글]."""
    import 본선넘김 as N                                       # noqa: PLC0415
    _c, 끝 = _끝실적(가정)
    닫 = {b for x in N.조정줄들(가정) if x.get("처분") for b in x.get("전망") or []}
    return [r["글"] for r in 전망 if 끝 and r["번호"] not in 닫 for g in [목표읽기(r["글"], 끝)] if g and not _작은목표(가정, g)]


# ══════════════════════════════════════════════════════════ 장부 키 「매:」

def _처음매출(원):
    """누적 폭 규칙이 다시 짓기 전 경로의 {시나리오: {열: 매출}}. 규칙이 걸리지 않았으면 빈 것."""
    if "_처음매출" not in 원:
        기, 낸 = _관(원["가정"]).get("누적폭") or {}, {}
        if 기.get("다시지음") and 기.get("전"):
            import dcf엔진                                    # noqa: PLC0415
            a = copy.deepcopy(원["가정"])
            for r, 벌 in 기["전"].items():
                for s, 열 in (벌 or {}).items():
                    if s in 기["다시지음"] and isinstance((a["가정"].get(r) or {}).get(s), dict):
                        a["가정"][r][s].update(열)
            낸 = {s: dcf엔진.계산(a, s)["4.Sales"]["54"] for s in 기["다시지음"]}
        원["_처음매출"] = 낸
    return 원["_처음매출"]


def 장부값(부, 원):
    """전년누계:<구분 · 합> / 처음:<시나리오>:<열> / 목표:<처분 줄>:<금액 · 해 · 연증가율>. 없으면 KeyError."""
    if 부[0] == "전년누계":
        return 전년누계(원)[부[1]]
    if 부[0] == "처음":
        return _처음매출(원)[부[1]][부[2]]
    if 부[0] == "목표":
        가정 = 원["가정"]
        g, (열, 끝) = 목표들(가정, _전망(원))[int(부[1])], _끝실적(가정)
        금 = g["값"] / (_n((가정.get("메타") or {}).get("환산배율")) or 1.0)
        if 부[2] == "금액":
            return 금
        if 부[2] == "해":
            return float(g["해"])
        return (금 / 원["R"]["기준"]["4.Sales"]["54"][열]) ** (1.0 / (g["해"] - 끝)) - 1
    raise KeyError(":".join(부))


def _전망(원, 원줄=False):
    import 레터 as L                                         # noqa: PLC0415
    import 본선넘김 as N                                       # noqa: PLC0415
    길 = L._가정파일(원.get("경로"), 원["가정"]) if 원.get("경로") else None
    raw = os.path.join(os.path.dirname(os.path.abspath(길)), "_raw") if 길 else None
    return N.전망모으기(raw, 원줄) if raw and os.path.isdir(raw) else []


# ══════════════════════════════════════════════════════════ 주인

def _다른열(벌, 바탕):
    return [c for c, v in (바탕 or {}).items() if _n(v) is not None and _n(벌.get(c)) is not None and abs(벌[c] - v) > 1e-9]


def 규칙열(가정, 번, 시):
    """{규칙 번호: 그 규칙이 마지막 값을 정한 열들}. 규칙이 안 건드린 열은 어디에도 없다. 두 규칙이 한 열을 바꿨으면 나중 것이 갖는다.
    목표 영업이익률: 컴파일이 판가를 얹은 해(`판가.얹은해`)와, 컴파일 끝 값(`사전컴파일.판가바탕기록` · `후값`)에서 다시 맞춘 해. 다른 규칙: 설계도 값(`결합분위.설계`)과 다른 해.
    견줄 기록이 없으면 그 시나리오의 모든 열."""
    import 사전컴파일 as S                                     # noqa: PLC0415
    import 시나리오전파 as SP                                  # noqa: PLC0415
    번, 관 = "%s" % 번, _관(가정)
    벌 = ((가정.get("가정") or {}).get(번) or {}).get(시) or {}
    기, 판 = 관.get("누적폭") or {}, (관.get("목표영업이익률") or {}).get("판가") or {}
    설계 = (((관.get("결합분위") or {}).get("설계") or {}).get(번) or {}).get(시)
    누 = _다른열(벌, ((기.get("전") or {}).get(번) or {}).get(시)) if 시 in (기.get("다시지음") or []) else []
    머 = (가정.get("근거") or {}).get(번)
    머, 낸 = "%s" % 머[0] if isinstance(머, list) and 머 else "", {}
    for r in SP._바꾼규칙(가정, [번], 시):
        if r == "M-누적폭":
            continue
        바탕 = dict((((S.판가바탕기록(가정).get("원가전부") or {}).get(번) or {}).get(시)) or {}, **((((판.get("후값") or {}).get(번) or {}).get(시)) or {})) if r == "M-목표마진" else {}
        if 바탕:
            다시 = _다른열(벌, 바탕)
            얹 = ((판.get("얹은해") or {}).get(번) or []) if 판.get("씀") else []
            열 = [c for c in 벌 if c in 얹 or c in 다시] if r in 머 else [c for c in 벌 if c in 얹 and c not in 다시]     # 규칙 뒤에 사람이 고친 칸은 규칙 것이 아니다
            누 = [c for c in 누 if c not in 열]
        else:
            열 = [c for c in (_다른열(벌, 설계) if 설계 else sorted(벌)) if c not in 누]
        열 = [c for c in 열 if not any(c in v for v in 낸.values())]
        if 열:
            낸[r] = 열
    return dict({"M-누적폭": 누} if 누 else {}, **낸)


def 주인(가정, 번, 시, 열들=None):
    """그 가정 번호 · 그 시나리오의 마지막 값을 정한 쪽. 낸다: {"누구": "조각"(처음 고른 값 그대로) 또는 규칙 번호, "열": 규칙이 바꾼 열들}. 열들을 주면 그 열만 본다.
    번호 하나에 주인 하나를 두면, 비관 · 낙관을 규칙이 지은 회사에서 기준의 까닭까지 빠지거나 덮인 옛 까닭이 실린다."""
    for r, 열 in 규칙열(가정, 번, 시).items():
        if 열들 is None or set(열) & set(열들):
            return {"누구": r, "열": 열}
    return {"누구": "조각", "열": []}


# ══════════════════════════════════════════════════════════ 산식 줄

def 산식줄들(t, 설=None):
    """까닭을 물을 줄 [{"가정", "시나리오", "때", "구분", "해들", "지문", "주인"}]. 기준은 큰 구분마다 때마다, 비관 · 낙관은 규칙이 정하지 않고
    기준과 갈린 가장 큰 구분의 첫해만. 「그뒤」 의 몇 해만 규칙이 바꿨으면 줄을 가른다(처음 고른 해의 까닭은 그대로 묻는다)."""
    설, 낸 = 설 or 설정(), []
    큰 = t.큰구분(설)
    새로 = [i for i, (_y, 열들) in enumerate(t.해) if any(c in t.맥.예측열 for c in 열들)]
    온 = [i for i in 새로 if not (t.남 and t.남 in t.해[i][1])]
    for k, x in enumerate(큰):
        번들 = [b for b in (x["q"], x["p"]) if b and _움직임(t.가정, b)] if x["경로"] == "증가율" else _수준가정(t, x)
        for 번 in 번들:
            for 시 in 시나리오들:
                if 시 != "기준" and (k or 번 != 번들[0] or _같은벌(t.가정, 번, 시)):
                    continue
                때들 = ([("남은기간", [i for i in 새로 if i not in 온])] if t.남 and 시 == "기준" else []) + ([("첫해", 온[:1])] if 온 else []) + ([("그뒤", 온[1:])] if 온[1:] and 시 == "기준" else [])
                갈 = [(때, [i for i in 해들 if 주인(t.가정, 번, 시, [t.해[i][1][-1]])["누구"] == 누]) for 때, 해들 in 때들
                      for 누 in dict.fromkeys(["조각"] + [주인(t.가정, 번, 시, [t.해[i][1][-1]])["누구"] for i in 해들])]
                for 때, 해들 in [y for y in 갈 if y[1]]:
                    열들 = [t.해[i][1][-1] for i in 해들]
                    벌 = (t.가정.get("가정") or {}).get(번) or {}
                    if 시 != "기준" and (벌.get(시) or {}).get(열들[0]) == (벌.get("기준") or {}).get(열들[0]):
                        continue
                    주 = 주인(t.가정, 번, 시, 열들)
                    값들 = [round(_n((((t.가정.get("가정") or {}).get(번) or {}).get(시) or {}).get(c)) or 0.0, 4) for c in 열들]
                    if 때 == "남은기간" and x["경로"] == "증가율" and not t.가격(x):
                        값들.append(round(t.값(t.남은식(x["금액"], x["s"])[1] or ["합", 0]) or 0.0, 4))
                    낸.append({"가정": 번, "시나리오": 시, "때": 때, "구분": x["s"], "이름": x["이름"], "해들": 해들, "주인": 주["누구"],
                               "지문": hashlib.sha256(json.dumps([번, 시, 때, 열들, 값들]).encode()).hexdigest()[:8]})
    return 낸


def _같은벌(가정, 번, 시):
    벌 = (가정.get("가정") or {}).get(번) or {}
    return "공통" in 벌 or 벌.get(시) == 벌.get("기준")


def _수준가정(t, x):
    """물량과 가격으로 세운 구분에서 까닭을 물을 가정. 시나리오에서 갈리는 열별 가정 가운데 주당가치를 가장 크게 움직이는 하나."""
    import 레터원고 as W                                       # noqa: PLC0415
    z = next((z for _b, z in W.블록줄들(W.근거표(t.맥) or {}, ("매출",)) if z["id"] == "매출.%d" % x["s"]), None)
    후 = [g["번호"] for g in (z or {}).get("가정") or [] if g.get("번호") and g["종류"] == "열별"]
    갈 = [b for b in 후 if not _같은벌(t.가정, b, "비관") or not _같은벌(t.가정, b, "낙관")]
    return sorted(갈 or 후, key=lambda b: -(abs((t.값("가:홀로:낙관:%s" % b) or 0) - (t.값("가:홀로:비관:%s" % b) or 0))))[:1]


def _견줌식(t, x, r, 자):
    """코드가 셈하는 견준 값 (말, 식). 셈할 수 없으면 None. 가격을 따로 둔 구분은 실적이 매출로만 있어 「매출 증가율」 이라고 적는다. 앞 해가 예측이면 같은 가정끼리 견준다."""
    덧 = " 매출 증가율" if t.가격(x) else ""
    if 자 == "앞해":
        i = r["해들"][0]
        번, 시 = r["가정"], r["시나리오"]
        if r["때"] == "남은기간":
            return None
        if x["경로"] != "증가율":
            앞열 = t.해[i - 1][1][-1]
            return ("%d년" % t.해[i - 1][0], "A:%s:%s:%s" % (번, 시, 앞열)) if t.값("A:%s:%s:%s" % (번, 시, 앞열)) is not None else None
        앞열 = t.해[i - 1][1][-1]
        if 덧 and 앞열 in t.맥.예측열 and t.값("A:%s:%s:%s" % (번, 시, 앞열)) is not None:
            return "%d년 %s" % (t.해[i - 1][0], t.가정이름(x, 번)), "A:%s:%s:%s" % (번, 시, 앞열)
        식 = t.증가(x["금액"], i - 1, 시)
        return ("%d년%s" % (t.해[i - 1][0], 덧), 식) if 식 else None
    if x["경로"] != "증가율":
        return None
    if 자 == "올해누계":
        전 = t.전년(x["s"])
        return ("올해 누계" + 덧, ["괴리", K(x["금액"], t.누), 전]) if 전 else None
    후 = [("%d년%s" % (t.해[i][0], 덧), t.증가(x["금액"], i)) for i in range(1, len(t.실))]
    후 = [(h, s, t.값(s)) for h, s in 후 if s and t.값(s) is not None]
    if not 후:
        return None
    고 = 후[-1] if 자 == "최근해" else (max if 자 == "지난최고" else min)(후, key=lambda y: y[2])
    return 고[0], 고[1]


# ══════════════════════════════════════════════════════════ 재료와 요건

def 재료들(폴더, 설=None):
    """매출 조사 가운데 매출에 닿는 줄. 회사 · 산업 절의 도착표와 같은 꼴이다."""
    설 = 설 or 설정()
    d = C._읽기(os.path.join(폴더, "_raw", "매출스트림_웹조사.json")) if 폴더 else None
    if not isinstance(d, dict):
        return []
    낸 = []
    for x in C.조사재료(폴더, {"조사칸": 설["조사칸"]}, 카드=False):
        _머, 칸, i = x["번호"].split(":")
        말 = " ".join("%s" % (d[칸][int(i)].get(k) or "") for k in 설["조사말칸"])
        if re.search(설["조사말"], re.sub(설["조사뺄말"], "", 말)):
            낸.append(x)
    return 낸


def 요건(맥):
    설, t = 설정(), 틀(맥)
    재 = 재료들(C.회차(맥), 설)
    줄 = 산식줄들(t, 설)
    for r in 줄:
        x = next(y for y in t.구분 if y["s"] == r["구분"])
        꼴 = __import__("레터").가정꼴(r["가정"], 맥.구)
        r["고른값"] = " · ".join("%s %s" % (맥.표기(t.해[i][1][-1]), _찍(맥, t.값("A:%s:%s:%s" % (r["가정"], r["시나리오"], t.해[i][1][-1])), 꼴)) for i in r["해들"])
        if r["때"] == "남은기간" and x["경로"] == "증가율":
            g = t.값(t.남은식(x["금액"], x["s"])[1] or "없음")
            r["고른값"] += "" if g is None else (" (판매량과 가격을 합친 남은 기간 매출은 작년 같은 때보다 %s. 고른 값이 아니라 결과다)" if t.가격(x) else " (남은 기간만 작년 같은 때보다 %s)") % _찍(맥, g, "퍼1")
        if t.가격(x):
            r["함께곱하는값"] = " / ".join("%s %s" % (t.가정이름(x, b), " · ".join(_찍(맥, t.값("A:%s:%s:%s" % (b, r["시나리오"], t.해[i][1][-1])), "퍼1") for i in r["해들"])) for b in (x["q"], x["p"]) if b != r["가정"])
        r["셈할수있는자"] = {k: "%s %s" % (v[0], _찍(맥, t.값(v[1]), "퍼1" if x["경로"] == "증가율" else 꼴)) for k in 견줌자 for v in [_견줌식(t, x, r, k)] if v}
    낮 = 낙관낮은칸(t)
    return {"자리": 자리, "절": "매출", "꼴": "매출절", "묶음": "G2",
            "무엇": "고른 값마다의 산식 칸과 재료 도착표. 산식은 이 줄 「산식」 의 가정 · 시나리오 · 때마다 한 줄이고 지문을 그대로 옮긴다. 숫자는 코드가 셈한다. 까닭에 「범위 안」 만 적지 않는다. "
                    "주인이 규칙인 줄은 쓰지 않는다. 모은 재료 %d건은 하나도 빠짐없이 적는다" % len(재),
            "산식": 줄, "재료": 재, "낙관낮은칸": [y["글"] for y in 낮 if y["주인"] == "조각"]}


def _찍(맥, v, 꼴):
    return __import__("레터").꼴글(v, 꼴, 맥.메타) if v is not None else "없음"


def 낙관낮은칸(t):
    """낙관인데 기준보다 증가율이 낮은 큰 구분과 해. 값은 고치지 않고 레터가 까닭을 적는다."""
    낸 = []
    for x in t.큰구분():
        if x["경로"] != "증가율":
            continue
        for i, (y, 열들) in enumerate(t.해):
            c = 열들[-1]
            if c not in t.맥.예측열:
                continue
            a, b = (t.값("A:%s:%s:%s" % (x["q"], s, c)) for s in ("낙관", "기준"))
            if a is not None and b is not None and round(b, 3) - round(a, 3) > 1e-9:
                금 = [t.값(t.한해(x["금액"], 열들, s)) for s in ("낙관", "기준")]
                낸.append({"구분": x, "해": y, "열": c, "주인": 주인(t.가정, x["q"], "낙관", [c])["누구"], "금액많음": 금[0] >= 금[1], "글": "%s %d년" % (__import__("레터").가정이름(x["q"], t.맥.구) if t.가격(x) else x["이름"], y)})
    return 낸


def 꼴걸림(v):
    if not isinstance(v, dict):
        return "{칸: 값} 객체로 적는다"
    모 = [k for k in v if not k.startswith("_") and k not in 아는칸]
    if 모:
        return "모르는 칸 %s(칸은 %s)" % (" · ".join(모), " · ".join(아는칸))
    for k in ("산식", "재료도착"):
        if k in v and not (isinstance(v[k], list) and all(isinstance(x, dict) for x in v[k])):
            return "%s 는 객체 목록이다" % k
    return "낙관낮은까닭 은 글이다" if not isinstance(v.get("낙관낮은까닭", ""), str) else ""


def _줄이름(r):
    return "산식 %s번 %s %s(%s)" % (r["가정"], r["시나리오"], 때말.get(r["때"], r["때"]), r["이름"])


def _산식찾기(v, r):
    return [x for x in _줄들(v.get("산식")) if (("%s" % x.get("가정")).replace("A-", ""), x.get("시나리오") or "기준", x.get("때")) == (r["가정"], r["시나리오"], r["때"])]


def _산식걸림(x, r, 설, 실림):
    if x.get("지문") != r["지문"]:
        return ["지문이 다르다(지금 %s). 까닭을 쓴 뒤 값이 바뀌었다. 까닭이 지금 값에 맞는지 다시 보고 옮긴다" % r["지문"]]
    걸 = []
    for k in 산식칸:
        g = _글(x.get(k))
        if not g:
            걸.append("「%s」 칸이 비었다" % k)
        elif k != "밑값" and len(re.sub(r"\s", "", re.sub(설["범위꼴"], "", g))) < 설["까닭하한"]:
            걸.append("「%s」 이 까닭이 못 된다(「범위 안」 이라는 말을 빼고 %d자 이상). 그 범위의 다른 숫자가 아니라 왜 이 값인가" % (k, 설["까닭하한"]))
        elif not 실림(g):
            걸.append("「%s」 이 문체 검수에 걸린다" % k)
    견, 본 = _줄들(x.get("견준값")), set()
    for y in 견:
        자 = y.get("자")
        if 자 is not None:
            if 자 not in (r.get("셈할수있는자") or {}):
                걸.append("견준값의 자 「%s」 는 이 줄에서 셈할 수 없다(있는 자: %s)" % (자, " · ".join(r.get("셈할수있는자") or {}) or "없음"))
            else:
                본.add(자)
        elif not re.search(r"\d|\{", _글(y.get("값"))) or not all(실림(_글(y.get(k))) for k in ("무엇", "값", "출처")):
            걸.append("견준값은 {자} 또는 {무엇, 값(수), 출처} 다")
        else:
            본.add((_글(y["무엇"]), _글(y["값"])))
    if len(본) < 설["견준값수"]:
        걸.append("견준 값이 %d개다(서로 다른 것 %d개 이상)" % (len(본), 설["견준값수"]))
    return 걸


def 걸림(가정, r, 실림=lambda t: bool(_글(t))):
    """원고 요건 「매출절」 의 걸린 까닭들."""
    설, v = 설정(), 원고(가정)
    if not v:
        return ["원고가 없다(묶음 G2 가 관측.매출 을 쓴다)"]
    꼴 = 꼴걸림(v)
    if 꼴:
        return [꼴]
    걸, 쓴 = [], []
    for z in r.get("산식") or []:
        것 = _산식찾기(v, z)
        쓴 += 것
        if z["주인"] != "조각":
            것 = [] if any(y["주인"] == "조각" and all(y[k] == z[k] for k in ("가정", "시나리오", "때")) for y in r["산식"]) else 것      # 같은 때의 다른 해는 처음 고른 값이다
            걸 += ["%s: 규칙(%s)이 정한 값이다. 처음 고른 까닭을 적지 않는다" % (_줄이름(z), z["주인"])] if 것 else []
        elif len(것) != 1:
            걸.append("%s: 줄이 %s. 고른 값 %s" % (_줄이름(z), "없다" if not 것 else "%d개다" % len(것), z.get("고른값") or ""))
        else:
            걸 += ["%s: %s" % (_줄이름(z), k) for k in _산식걸림(것[0], z, 설, 실림)]
    남 = [x for x in _줄들(v.get("산식")) if not any(x is y for y in 쓴)]
    if 남:
        걸.append("요건표에 없는 산식 줄 %d개(%s)" % (len(남), " · ".join("%s번 %s %s" % (x.get("가정"), x.get("시나리오"), x.get("때")) for x in 남[:3])))
    if r.get("낙관낮은칸") and not (len(_글(v.get("낙관낮은까닭"))) >= 설["까닭하한"] and 실림(_글(v["낙관낮은까닭"]))):
        걸.append("낙관인데 기준보다 증가율이 낮은 칸(%s)의 까닭이 없다(낙관낮은까닭)" % " · ".join(r["낙관낮은칸"][:4]))
    for i, x in enumerate(_줄들(v.get("재료도착"))):
        if isinstance(x.get("재료"), list) and len(x["재료"]) > 설["한줄재료상한"]:
            걸.append("재료도착 %d번 줄: 재료 %d건을 한 줄에 묶었다(상한 %d건)" % (i + 1, len(x["재료"]), 설["한줄재료상한"]))
    return 걸 + C.도착걸림(v.get("재료도착"), r.get("재료") or [], C._원고글모두(가정), 설)


def 대조조사(폴더, 설=None):
    """조사가 해마다 모은 공급 · 수요 자료 가운데 해가 가장 많은 지표 {"지표", "방향", "해"}. 해가 모자라면 None."""
    설 = 설 or 설정()
    d = C._읽기(os.path.join(폴더, "_raw", "매출스트림_웹조사.json")) if 폴더 else None
    묶 = {}
    for x in _줄들((d or {}).get("반대_대조") if isinstance(d, dict) else None):
        m = re.fullmatch(r"\s*((?:19|20)\d{2})\s*년?\s*", "%s" % (x.get("연도") or ""))
        if m and _글(x.get("지표")) and re.search(r"\d", "%s" % (x.get("값") or "")) and x.get("기준일뒤") is not True:
            묶.setdefault((_글(x["지표"]), x.get("방향")), set()).add(int(m.group(1)))
    if not 묶:
        return None
    (지, 방), 해 = max(묶.items(), key=lambda y: len(y[1]))
    return {"지표": 지, "방향": 방, "해": sorted(해)} if len(해) >= 설["대조최소해"] else None


# ══════════════════════════════════════════════════════════ 표

def _증찍(t, 식):
    return t.맥.식(식, "퍼1") if 식 else "—"


def _돈(t, 키):
    if t.값(키) is None:
        return "—"
    return t.맥.식(키, "금액") if isinstance(키, list) else t.맥.수(키, "금액")


def 실적표(t):
    """구분마다 지난 해의 금액과 증가율, 올해와 작년 같은 기간의 누계, 비중."""
    if not t.실:
        return []
    맥, 해 = t.맥, range(max(0, len(t.실) - 설정()["실적해수"]), len(t.실))
    누말 = 맥.열말(t.누) if t.누 else ""
    전말 = re.sub(r"(\d{4})", lambda m: "%d" % (int(m.group(1)) - 1), 누말)
    전있 = bool(t.누 and any(t.전년(x["s"]) for x in t.잎))
    머 = ["매출 구분"] + [맥.표기(t.실[i]) for i in 해] + ([전말] if 전있 else []) + ([누말] if t.누 else []) + ["%s 비중" % re.sub(r"\(.*", "", 맥.표기(t.실[-1]))]
    줄들, 없 = [], []
    for x in [y for y in t.구분 if t.값(K(y["금액"], t.실[-1])) is not None] + [{"s": "합", "이름": "**매출 합계**", "금액": "54"}]:
        칸 = []
        for i in 해:
            증 = t.증가(x["금액"], i)
            칸.append(_돈(t, K(x["금액"], t.실[i])) + ("(%s)" % 맥.식(증, "증1") if 증 else ""))
        전 = t.전년(x["s"])
        if 전있:
            칸.append(_돈(t, 전) if 전 else "—")
            없 += [] if 전 else [x["이름"].strip("*")]
        if t.누:
            증 = ["괴리", K(x["금액"], t.누), 전] if 전 else None
            칸.append(_돈(t, K(x["금액"], t.누)) + ("(%s)" % 맥.식(증, "증1") if 증 and t.값(증) is not None else ""))
        줄들.append([("　" if x.get("하위") else "") + x["이름"]] + 칸 + [맥.식(["÷", K(x["금액"], t.실[-1]), K("54", t.실[-1])], "퍼1")])
    P = C._P()
    글 = "괄호 안은 앞 해보다 늘거나 줄어든 비율입니다." + (" %s의 괄호는 작년 같은 기간과 견준 것입니다." % 누말 if 전있 else "")
    if t.누 and not 전있:
        글 += " 작년 같은 기간의 구분별 금액은 공시에서 찾지 못했습니다."
    elif 없:
        글 += " %s의 작년 같은 기간 금액은 찾지 못했습니다." % " · ".join(없)
    return ["**표. %s**" % 실적제목, ""] + P._표(머, 줄들, ["l"] + ["r"] * (len(머) - 1)) + ["", 글, ""]


def 남은표(t):
    """구분마다 작년 남은 기간에 고른 증가율을 곱해 올해 한 해가 되는 셈. 표의 왼쪽에서 오른쪽으로 읽으면 셈이 끝난다."""
    if not t.남 or not t.실:
        return []
    맥, P = t.맥, C._P()
    누말, 남말 = 맥.열말(t.누), 맥.열말(t.남)
    작 = lambda s: re.sub(r"\d{4}년?\s*", "", s).strip()        # noqa: E731
    결과 = lambda x: x["경로"] != "증가율" or bool(t.가격(x))      # noqa: E731  판매량과 가격을 따로 고른 구분의 매출 증가율은 고른 값이 아니다
    머 = ["매출 구분", "작년 한 해(①)", "작년 %s(②)" % 작(누말), "작년 %s(① − ②)" % 작(남말), "증가율(③)" if any(결과(x) for x in t.잎) else "고른 증가율(③)", "올해 %s 추정(④)" % 작(남말), "올해 %s 실적(⑤)" % 작(누말), "올해 한 해(④ + ⑤)", "작년보다"]
    줄들, 없 = [], []
    for x in t.잎 + [{"s": "합", "이름": "**매출 합계**", "금액": "54"}]:
        전, (작식, 율) = t.전년(x["s"]), t.남은식(x["금액"], x["s"])
        if not 전:
            없.append(x["이름"].strip("*"))
        한 = t.한해(x["금액"], [t.누, t.남])
        a = t.값(K(x["금액"], t.실[-1]))
        끝말 = "(더한 결과)" if x["s"] == "합" else "(합친 결과)" if 결과(x) else ""      # 합계의 비율은 구분의 비율을 더한 값이 아니다
        율글 = lambda 식: _증찍(t, 식) + (끝말 if 식 else "")        # noqa: E731
        줄들.append([x["이름"], _돈(t, K(x["금액"], t.실[-1])), _돈(t, 전) if 전 else "—", _돈(t, 작식) if 작식 else "—", 율글(율), _돈(t, K(x["금액"], t.남)), _돈(t, K(x["금액"], t.누)), _돈(t, 한),
                    율글(["괴리", 한, K(x["금액"], t.실[-1])] if a and a > 0 else None)])
    글 = "올해 %s 매출(④)은 작년 같은 기간의 매출(① − ②)에 %s(③)만큼을 더한 금액입니다. 합계 줄의 증가율은 고른 값이 아니라 구분을 더해 나온 값입니다." % (작(남말), "증가율" if any(결과(x) for x in t.잎) else "고른 증가율")
    합친 = [x["이름"] for x in t.잎 if 결과(x)]
    if 합친:
        글 += " 「(합친 결과)」가 붙은 구분 %d개의 증가율도 고른 값이 아닙니다. 판매량과 가격을 따로 고른 뒤 올해 한 해 매출에서 이미 나온 실적을 뺀 결과입니다." % len(합친)
    if 없:
        글 += " 작년 같은 기간 금액이 「—」인 구분 %d개는 그 금액을 찾지 못해 남은 기간의 증가율을 셈하지 못했습니다. 올해 한 해의 증가율에서 이미 나온 실적을 빼서 구했습니다." % len(없)
    연 = P.잔여연환산글(맥)
    return ["**표. %s(기준 시나리오)**" % 남은제목, ""] + P._표(머, 줄들, ["l"] + ["r"] * 8) + ["", 글, ""] + ([연, ""] if 연 else [])


def 고른표(t, x, 설):
    """큰 구분 하나의 고른 셈과 까닭. 주인이 규칙인 줄은 규칙의 글을 싣는다."""
    import 레터 as L                                         # noqa: PLC0415
    import 레터이야기 as N                                     # noqa: PLC0415
    맥, v, P, 가 = t.맥, 원고(t.가정), C._P(), t.가격(x)
    줄들, 빌, 규, 여러해 = [], [], {}, False
    for r in [z for z in 산식줄들(t, 설) if z["구분"] == x["s"]]:
        if r["주인"] != "조각":
            if r["시나리오"] == "기준":
                규[r["가정"]] = 규칙글(t, x, r["가정"], "기준")       # 가정마다 한 번
            continue
        것 = _산식찾기(v, r)
        if len(것) != 1 or 것[0].get("지문") != r["지문"]:
            continue
        y, i0, 끝 = 것[0], r["해들"][0], r["해들"][-1]
        글 = lambda s: N.펴기(맥, _글(s), 자리 + ".산식")           # noqa: E731
        꼴 = L.가정꼴(r["가정"], 맥.구)

        def 고른(번):
            A = lambda i: 맥.수("A:%s:%s:%s" % (번, r["시나리오"], t.해[i][1][-1]), 꼴)      # noqa: E731
            벌 = {round(t.값("A:%s:%s:%s" % (번, r["시나리오"], t.해[i][1][-1])) or 0, 6) for i in r["해들"]}
            return A(i0) if i0 == 끝 else "해마다 %s" % A(i0) if len(벌) == 1 else "%s에서 %s까지" % (A(i0), A(끝))
        고, 해말, 여러해 = 고른(r["가정"]), _해글(t.해[i][0] for i in r["해들"]), 여러해 or i0 != 끝
        밑 = 밑금 = 셈 = ""
        if x["경로"] == "증가율":
            작, 율 = t.남은식(x["금액"], x["s"]) if r["때"] == "남은기간" and not 가 else (None, None)
            if 율:
                해말 = "%s" % 맥.열말(t.남)
                밑금, 고, 셈 = _돈(t, 작), _증찍(t, 율), _돈(t, K(x["금액"], t.남))
            else:
                밑금 = _돈(t, t.한해(x["금액"], t.해[i0 - 1][1], r["시나리오"]))
                셈 = _돈(t, t.한해(x["금액"], t.해[끝][1], r["시나리오"]))
        밑 = " ".join(z for z in (글(y.get("밑값")), 밑금) if z)
        견 = []
        for w in _줄들(y.get("견준값")):
            if w.get("자"):
                식 = _견줌식(t, x, r, w["자"])
                if 식:
                    꼴2 = "퍼1" if x["경로"] == "증가율" else 꼴
                    견.append("%s %s" % (식[0], 맥.식(식[1], 꼴2) if isinstance(식[1], list) else 맥.수(식[1], 꼴2)))
            else:
                견.append("%s %s(%s)" % (글(w.get("무엇")), 글(w.get("값")), 글(w.get("출처"))))
        이 = (L.가정이름(r["가정"], 맥.구) + " · " if 가 or x["경로"] != "증가율" or r["가정"] != x["q"] else "") + 해말 + (" · %s" % r["시나리오"] if r["시나리오"] != "기준" else "")
        줄들.append([이, 밑 or "—"] + ([고른(x["q"]), 고른(가)] if 가 else [고]) + [셈 or "—", " / ".join(견) or "—", 글(y.get("올린까닭")) or "—", 글(y.get("낮춘까닭")) or "—"])
        b = 글(y.get("빌려온자리"))
        if b:
            빌.append((이, b.rstrip(".") + "."))
    L_ = []
    if 줄들:
        L_ = ["**표. %s — %s**" % (x["이름"], 셈제목), ""] + P._표(["언제", "출발한 금액"] + ([t.가정이름(x, x["q"]), t.가정이름(x, 가)] if 가 else ["고른 값"]) + ["셈한 매출", "견준 값", "더 낮게 잡지 않은 까닭", "더 높게 잡지 않은 까닭"],
                                                                           줄들, ["l", "l"] + ["r"] * (3 if 가 else 2) + ["l", "l", "l"]) + [""]
        if 가:
            L_ += ["셈한 매출은 출발한 금액 × (1 + %s) × (1 + %s)입니다.%s" % (t.가정이름(x, x["q"]), t.가정이름(x, 가), " 여러 해를 묶은 줄은 이 곱셈을 해마다 되풀이한 금액입니다. 해마다의 값은 위의 증가율 표에 있습니다." if 여러해 else ""), ""]
        묶 = {}
        for 이, b in 빌:                                      # 같은 말은 한 번만 적는다
            묶.setdefault(b, []).append(이)
        if len(묶) == 1:
            L_ += ["고른 값을 가져온 자리입니다. " + next(iter(묶)), ""]
        elif 묶:                                             # 1.6 16가 — 가정 이름을 줄글로 늘어놓으면 문장이 길어져 키트 문장 점검에 막힌다. 표로 싣는다
            L_ += ["**표. %s — 고른 값을 가져온 자리**" % x["이름"], ""] + P._표(["가정", "가져온 자리"], [[" · ".join(이들), b] for b, 이들 in 묶.items()], ["l", "l"]) + [""]
    return L_ + [z for g in 규.values() if g for z in (g, "")]


def 규칙글(t, x, 번, 시):
    """규칙이 마지막 값을 정한 시나리오의 글. 가정의 이름, 바뀐 해, 규칙이 한 일. 규칙마다 한 문장이다."""
    import 레터 as L                                         # noqa: PLC0415
    import 레터이야기 as N                                     # noqa: PLC0415
    맥, 규, P = t.맥, 규칙열(t.가정, 번, 시), C._P()
    이 = P.은(N.가정말(맥, 번, 줄이름=True) if x["경로"] != "증가율" else L.가정이름(번, 맥.구) if t.가격(x) else x["이름"] + " 증가율")
    꼴, 글 = L.가정꼴(번, 맥.구), []
    if 규.get("M-누적폭"):
        기 = _관(t.가정)["누적폭"]
        c = max((c for c in 규["M-누적폭"] if c in 맥.예측열), key=lambda c: (c != t.남, abs(기["전"][번][시][c] - t.가정["가정"][번][시][c])), default=None)
        if c is not None:
            창 = re.search(r"FY(\d{4})~FY(\d{4})", json.dumps(기.get("출처") or {}, ensure_ascii=False))
            폭 = "이 회사의 매출이 %s 실제로 벌어진 만큼만 남겨" % ("%s~%s년에" % 창.groups() if 창 else "지난 실적에서")
            글.append("%s 시나리오의 %s %s 값을 처음에 %s로 세웠다가, %s %s로 바꿨습니다." % (시, 이, 맥.열말(c), 맥.수("G:관측:누적폭:전:%s:%s:%s" % (번, 시, c), 꼴), 폭, 맥.수("A:%s:%s:%s" % (번, 시, c), 꼴)))
    남 = {맥.회계연도(c) for c in 맥.예측열} - {맥.회계연도(c) for 열 in 규.values() for c in 열 if c in 맥.예측열}
    for r, 열 in 규.items():
        해 = [맥.회계연도(c) for c in 열 if c in 맥.예측열]
        if r != "M-누적폭" and 해:
            글.append("%s 시나리오의 %s %s 값을 %s 다시 정했습니다.%s" % (시, 이, _해글(해), N._맞춘까닭.get(r, "이 평가의 규칙으로"), " %s 값은 처음 고른 그대로입니다." % _해글(남) if 남 else ""))
    return " ".join(글)


def 시나리오표(t):
    """세 시나리오의 해마다 매출. 규칙이 다시 지은 시나리오는 처음 세운 길도 함께."""
    맥, P = t.맥, C._P()
    해 = [t.해[len(t.실) - 1]] * bool(t.실) + t.해[len(t.실):]
    머 = ["시나리오"] + [("%d(실적)" if k == 0 and t.실 else "%d(실적 + 추정)" if t.남 in 열들 else "%d(추정)") % y for k, (y, 열들) in enumerate(해)] + ["해마다 평균"]
    줄들 = []

    def 처음(시):
        칸 = [_돈(t, K("54", 열들[0])) if t.실 and 열들 == 해[0][1] else _돈(t, _합([("매:처음:%s:%s" % (시, c)) for c in 열들])) for _y, 열들 in 해]
        끝 = ["CAGR", "매:처음:%s:%s" % (시, 해[-1][1][-1]), K("54", 해[0][1][-1]), 해[-1][0] - 해[0][0]]
        return ["%s, 처음 세운 길" % 시] + 칸 + [맥.식(끝, "퍼1") if t.실 and t.값(끝) is not None else "—"]
    전 = _처음매출(t.원)
    for 시 in 시나리오들:
        if 시 == "비관" and 시 in 전:
            줄들.append(처음(시))
        끝 = ["CAGR", K("54", 해[-1][1][-1], 시), K("54", 해[0][1][-1]), 해[-1][0] - 해[0][0]]
        줄들.append(["**%s**" % 시] + [_돈(t, t.한해("54", 열들, 시)) for _y, 열들 in 해] + [맥.식(끝, "퍼1") if t.실 and t.값(끝) is not None else "—"])
        if 시 == "낙관" and 시 in 전:
            줄들.append(처음(시))
    return ["**표. %s**" % 시나리오제목, ""] + P._표(머, 줄들, ["l"] + ["r"] * (len(머) - 1)) + [""]


def 구분그림(t):
    """매출이 가장 큰 구분 하나의 지난 실적과 세 시나리오. 막대가 아니라 선이고 해마다 한 해 전체의 금액이다."""
    큰 = t.큰구분()
    if not 큰:
        return []
    맥, x = t.맥, 큰[0]
    B = __import__("레터본문")
    해 = t.해[max(0, len(t.실) - 설정()["그림실적해수"]):]
    n실 = min(len(t.실), 설정()["그림실적해수"])
    머 = ["그림의 값"] + ["%d(%s)" % (y, "실적" if i < n실 else "실적 + 추정" if t.남 in 열들 else "추정") for i, (y, 열들) in enumerate(해)]
    with B._키기록(맥) as 키들:
        줄 = [["매출 · 실적"] + [맥.식(["합", K(x["금액"], 열들[0])], "어림금액") if i < n실 else "—" for i, (_y, 열들) in enumerate(해)]]
        for 시 in 시나리오들:
            줄.append(["매출 · %s" % 시] + [맥.식(["합"] + [K(x["금액"], c, 시) for c in 열들], "어림금액") if i >= n실 else "—" for i, (_y, 열들) in enumerate(해)])
    return B._그림블록(맥, "매출길", "%s의 지난 실적과 세 시나리오" % x["이름"], "해마다 한 해 전체의 매출입니다. 굵은 선이 기준, 긴 점선이 비관, 짧은 점선이 낙관입니다.", 머, 줄, 키들=키들)


def 비관글(t):
    """비관의 첫해 증가율이 지난 실적의 가장 높은 해보다 높으면 그 사실과 더 나쁜 경우의 값. 아니면 빈 목록."""
    큰 = [x for x in t.큰구분() if x["경로"] == "증가율"][:1]
    if not 큰 or len(t.실) < 3:
        return []
    맥, x, P = t.맥, 큰[0], C._P()
    i = next((k for k, (_y, 열들) in enumerate(t.해) if 열들[-1] in 맥.예측열 and t.남 not in 열들), None)
    후 = [(k, t.증가(x["금액"], k)) for k in range(1, len(t.실))]
    후 = [(k, s) for k, s in 후 if s and t.값(s) is not None]
    비 = t.증가(x["금액"], i, "비관") if i else None
    if not 후 or not 비 or t.값(비) is None:
        return []
    k, 높 = max(후, key=lambda y: t.값(y[1]))
    if t.값(비) <= t.값(높):
        return []
    글 = ["비관 시나리오도 지난 실적보다 빠르게 느는 경우입니다. %d년 %s %s 늘어난다고 두었는데, %d~%d년에 가장 많이 늘어난 해가 %d년의 %s입니다." % (
        t.해[i][0], P.이(x["이름"]), 맥.식(비, "퍼1"), t.해[후[0][0]][0], t.해[후[-1][0]][0], t.해[k][0], 맥.식(높, "퍼1"))]
    매번 = {b for y in t.구분 for b in (y["q"], y["p"]) if b} | {"%d" % b for b in range(600, 660)}
    후 = []
    for j, w in enumerate(_줄들(_관(t.가정).get("위험"))):
        값 = t.값("위:%d" % j) if w.get("바꿈") else None
        if 값 is not None:
            후.append((not any(("%s" % b.get("가정")) in 매번 for b in w["바꿈"] if isinstance(b, dict)), 값, j, w))
    나쁨 = [y for y in 후 if y[1] < (t.값("R:비관:2.DCF:68") or 0)]
    if 나쁨:
        _s, _v, j, w = min(나쁨, key=lambda y: y[:3])
        이 = 맥.원고글(_글(w.get("위험") or w.get("항목")), "관측.위험")
        글.append("이보다 나쁜 경우도 따로 셈했습니다. %s 주당가치는 %s으로, 비관 시나리오의 %s보다 낮습니다." % (
            "「%s」 위험이 현실이 되면" % 이.rstrip(".") if 이 else "그 위험이 현실이 되면", 맥.수("위:%d" % j, "주당"), 맥.수("R:비관:2.DCF:68", "주당")))
    else:
        글.append("매출이 이보다 덜 느는 경우의 주당가치는 따로 셈하지 않았습니다.")
    return [" ".join(글), ""]


def 낙관글(t):
    낮 = 낙관낮은칸(t)
    if not 낮:
        return []
    맥 = t.맥
    말 = ", ".join("%s %s(기준 %s)" % (y["글"], 맥.수("A:%s:낙관:%s" % (y["구분"]["q"], y["열"]), "퍼1"), 맥.수("A:%s:기준:%s" % (y["구분"]["q"], y["열"]), "퍼1")) for y in 낮[:4])
    글 = "낙관 시나리오인데 증가율이 기준보다 낮은 해가 있습니다. %s%s." % (말, " 등 %d개" % len(낮) if len(낮) > 4 else "")
    규 = [y for y in 낮 if y["주인"] != "조각"]
    if 규:
        글 += " 앞 해에 더 늘려 두고, 벌어진 폭을 지난 실적에 맞춰 다시 나눈 결과입니다." if 규[0]["주인"] == "M-누적폭" else " 규칙이 다시 정한 값입니다."
        글 += " 금액은 모두 기준보다 많거나 같습니다." if all(y["금액많음"] for y in 규) else " 금액도 모두 기준보다 적습니다." if not any(y["금액많음"] for y in 규) else " %s 금액도 기준보다 적습니다." % C._P().은(" · ".join(y["글"] for y in 규 if not y["금액많음"]))
    까 = 맥.원고글(_글(원고(t.가정).get("낙관낮은까닭")), 자리) if any(y["주인"] == "조각" for y in 낮) else ""
    return [글 + (" " + 까.rstrip(".") + "." if 까 else ""), ""]


# ══════════════════════════════════════════════════════════ 절

def 본문(맥, 번, 근표, 둘째표, 그림, 원고놓기):
    """블록 머리 문단 뒤에 서는 줄들(`레터본문.블록절` 이 부른다). 그림 = [(종류, 줄들)], 원고놓기(자리들, 줄 id) = 그 자리의 원고 줄들."""
    P, D = C._P(), __import__("레터본편덧")
    설, t = 설정(), 틀(맥)
    소, L = 설["소제목"], []

    def 그(*종들):
        return [z for 종, 덩 in 그림 if 종 in 종들 for z in 덩]

    def 단락(키, 몸):
        return (["### %s" % 소[키], ""] + 몸) if [z for z in 몸 if z.strip()] else []
    L += 단락("구성", 실적표(t) + 원고놓기(("연결",)))
    L += 단락("남은기간", 남은표(t) + 그("남은기간"))
    몸 = Q.펴기(맥, Q.매출표들(근표, 맥.원, t)).split("\n") + [""]
    맥._블록열정의 = False                                      # 열 정의는 다음 블록의 첫 표에 선다(이 절의 표는 읽는 법을 표 아래에 적었다)
    if not t.남:
        연 = P.잔여연환산글(맥)
        몸 += [연, ""] if 연 else []
    맥._잔여연환산 = True
    몸 += P.판가맞춤사실(맥)
    차례 = {x["s"]: x for x in t.구분}
    큰 = [x["s"] for x in t.큰구분(설)]
    for s in 큰 + [s for s in 차례 if s not in 큰]:
        몸 += 원고놓기(("줄",), "매출.%d" % s) + (고른표(t, 차례[s], 설) if s in 큰 else [])
    몸 += D.방향반대글(맥) + 원고놓기(("대조",)) + list(둘째표 or [])
    L += 단락("해마다", 몸)
    몸 = 구분그림(t) + 시나리오표(t)
    if 큰:
        x = 차례[큰[0]]
        for 시 in ("비관", "낙관"):
            for 번 in [b for b in (x["q"], t.가격(x)) if b] if x["경로"] == "증가율" else _수준가정(t, x):
                g = 규칙글(t, x, 번, 시)
                몸 += [g, ""] if g else []
    몸 += 비관글(t) + 낙관글(t) + 원고놓기(("시나리오",)) + [z for 종, 덩 in 그림 if 종 not in ("남은기간",) for z in 덩]
    L += 단락("시나리오", 몸)
    L += 단락("한계", 원고놓기(("한계", "표", "인건비")))
    return L


def 부록(맥):
    """본편에 싣지 않고 부록으로 보낸 매출 재료의 표."""
    return C.부록표(맥, 원고(맥.가정).get("재료도착"), 자리, "매출자료", "본편에 싣지 않은 매출 자료")


# ══════════════════════════════════════════════════════════ 게이트(편집본)

def 편집점검(편, 가정, 원=None):
    """편집본의 매출 절. 따라 셈할 표가 남아 있나, 고른 까닭이 지워지지 않았나, 회사 매출 목표가 계획 표 맨 위에 있나. 원고에 매출 칸이 있을 때만 본다."""
    v = 원고(가정)
    if not v:
        return []
    표들 = C.표줄(편, 머리말)
    if not 표들:
        return ["매출 절: 본편에 「%s」 절이나 그 표가 없다" % 머리말]
    걸 = []
    축 = __import__("잔여기간")._축(가정)
    필요 = [실적제목, 시나리오제목, Q.금액표제목] + ([남은제목] if 축.잔여 is not None and 축.누계 is not None else [])
    for 제 in 필요:
        if not any(k.startswith(제) and 줄 for k, 줄 in 표들.items()):
            걸.append("매출 절: 「%s」 표가 없다" % 제)
    산 = {x.get("가정") for x in _줄들(v.get("산식"))}
    n = sum(k.endswith(셈제목) and bool(줄) for k, 줄 in 표들.items())
    구분 = {s for s, (q, p, _a, _b) in 근.구분번호.items() if {"%d" % q, "%s" % p} & {"%s" % b for b in 산}}
    if n < max(len(구분), 1 if 산 else 0):
        걸.append("매출 절: 「%s」 표가 %d개다(산식을 쓴 매출 구분 %d개)" % (셈제목, n, max(len(구분), 1)))
    전 = _전망(원) if 원 else []
    for g in 빠진목표(가정, 전):
        걸.append("매출 절: 조사에 있는 회사 매출 목표가 「회사가 밝힌 계획」 표에 없다: %s" % g[:60])
    if 원 and 목표들(가정, 전):
        줄 = next((줄 for 제, 줄 in (C.표줄(편, "이야기") or {}).items() if 제.startswith("회사가 밝힌 계획")), [])
        if not 줄 or not re.search(r"%", " ".join(줄[0][-2:])):
            걸.append("매출 절: 「회사가 밝힌 계획」 표의 맨 위 줄이 회사 매출 목표가 아니다")
    return 걸

