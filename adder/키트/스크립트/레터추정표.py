# -*- coding: utf-8 -*-
"""레터추정표 — 추정 근거표(`추정근거.py`)에서 블록마다 「가정과 결과」 표 한 장과 모델 설계 장 머리의 「추정 흐름」 표 한 장을 짓는다(레터 v27 6단계 B).

    표 = 가정결과표(근거, "매출")          # 마크다운 — 숫자 칸은 모두 장부 자리표시 {키|꼴} · {식:[…]|꼴} · {키|글}
    표 = 추정흐름표(근거)
    글 = 펴기(맥, 표)                       # 레터 맥락의 장부에 적으며 편다(게이트 ⑦ 이 같은 키를 엔진으로 다시 셈한다)

「가정과 결과」 표 — 줄의 차례가 계산의 차례다. 줄마다 가정 줄(계수 · 비율) → 밑 줄(그것이 곱해지는 값) → 결과 줄이 붙어 서고, 결과 줄의 이름은 굵게 쓴다.
열은 블록이 필요한 실적 열(`추정근거설정.json` 「실적열수」) · 예측 열 · 영구기간(할인율은 예측기간 · 영구기간 두 구간, 영구가치 · 브리지는 값 하나).
끝 칸은 그 줄의 주당가치 폭(가정만 시나리오 값 — 갈리지 않으면 기본 폭 — 으로 옮긴 주당가치 변화의 큰 쪽)이다. 레터 v27 —
가정 줄의 같은 정의를 실적 회계연도에서 잰 범위가 있으면(근거표의 「실적 이음」 대조 · 장부 키 「가:대조:<블록>:범위:<번호>:…」) 맨 오른쪽 「실적 범위」 칸에
「최저 ~ 최고 · 끝 값 · 범위 안/밖」 을 싣는다(HTML 은 이 칸을 띠 그래프로 그린다 · 본편 범위띠 그림을 대신한다 · 1.1.19 — 정의가 다르면
「최저 ~ 최고 · 정의 다름 — 까닭」 · 실적이 한 해면 「—」). 무게 표지(문턱 「무게문턱」 — 두 문단 ·
한 문단 · 표의 줄)는 쓰는 사람 몫이라 독자 표에 싣지 않고(근거표 · 원고 요건에만), 표의 줄(한 문단 문턱 아래) 줄은 가정 · 밑 줄을 접고 결과 줄만 둔다
(가정 값은 부록 가정 일람 — 1.1.20 부터 열 정의에서 부록 안내는 뺐다 · 원칙 3). 표 아래 열 정의 한 줄. 코드가 쓰는 글은 표 제목 · 열 이름 · 줄 이름 · 열 정의뿐이다(조립은 `레터본문.블록절`).
"""
from __future__ import annotations

import fnmatch
import json
import os
import re
import sys

여기 = os.path.dirname(os.path.abspath(__file__))
if 여기 not in sys.path:
    sys.path.insert(0, 여기)

import 추정근거 as 근                                          # noqa: E402

자리표 = re.compile(r"\{([^{}|]+)\|([^{}|]+)\}")
없음 = "—"


def 자리(키, 꼴):
    """장부 자리표시 한 칸 — 키(글) · 식(목록)."""
    if isinstance(키, list):
        return "{식:%s|%s}" % (json.dumps(키, ensure_ascii=False, separators=(",", ":")), 꼴)
    return "{%s|%s}" % (키, 꼴)


def _칸글(c):
    """표 칸의 글 — 자리표시 밖의 「|」 만 「·」 로 바꾼다(자리표시 안의 「|」 는 꼴을 가른다)."""
    조 = re.split(r"(\{[^{}]*\})", "%s" % c)
    return "".join(x if x.startswith("{") else x.replace("|", "·") for x in 조)


def _표(머리, 줄들):
    L = ["| " + " | ".join(머리) + " |", "|" + "---|" * len(머리)]
    for r in 줄들:
        L.append("| " + " | ".join(_칸글(c) for c in r) + " |")
    return L


def _열들(근거, 블록):
    """블록의 열 — [(열 ID, 머리 이름, 실적인가)]."""
    E = 근거["열"]
    이름 = E.get("이름") or {}
    if 블록["열"] == "구간":
        return [("예측값", "예측기간", False), ("영구값", "영구기간", False)]
    if 블록["열"] == "한값":
        return [("", "값", False)]
    실 = (E.get("실적열수") or {}).get(블록["키"]) or []
    return ([(c, 이름.get(c, c), True) for c in 실] + [(c, 이름.get(c, c), False) for c in E["예측"]]
            + ([(E["영구"], 이름.get(E["영구"], E["영구"]), False)] if E["영구"] else []))


def _값있나(원, 키):
    if 원 is None:
        return True
    import 레터 as L                                         # noqa: PLC0415
    try:
        v = L.식값(키, 원) if isinstance(키, list) else L.키풀기(키, 원)
    except Exception:                                        # noqa: BLE001
        return False
    return L._n(v) is not None if not isinstance(v, str) else bool(v)


def _칸(원, 꼴키, 열, 꼴, 실적):
    if not 꼴키:
        return 없음
    k = 근.펴키(꼴키, 열) if 열 else 꼴키
    if isinstance(k, str) and k.startswith("A:") and 실적:
        return 없음
    return 자리(k, 꼴) if _값있나(원, k) else 없음


def _가정칸(원, g, 열, 실적, 블록열, 첫열=None):
    if g["종류"] == "WACC":
        k = (g.get("키") or {}).get({"예측값": "예측", "영구값": "영구"}.get(열, ""))
        return 자리(k, g["꼴"]) if k and _값있나(원, k) else 없음
    if g["종류"] in ("한 값", "대조 기준값"):
        k = (g.get("키") or {}).get("값")
        if not k or 실적:
            return 없음
        if 열 and 첫열 and 열 != 첫열 and not (g["꼴"].startswith(("지수", "퍼", "배"))):
            return ""                                        # 기준 수준 · 연도 같은 한 값은 첫 예측 열에만(계수 · 율은 열마다 같은 값을 보인다)
        return 자리(k, g["꼴"]) if _값있나(원, k) else 없음
    if g["종류"] == "규칙":
        return _칸(원, g["키"]["규칙"], 열, g["꼴"], 실적 and False)
    꼴키 = g.get("표키꼴")
    if 실적 and 꼴키 and 꼴키.startswith("A:"):
        return 없음
    return _칸(원, 꼴키, 열, g["꼴"], 실적)


def _폭칸(줄):
    w = 줄.get("무게") or {}
    return 자리(w["식"], "퍼1") if w.get("식") else 없음


범위열 = "실적 범위"


def _범위대조(줄, 번):
    return next((x for x in 줄.get("대조") or [] if x.get("종류") == "실적 이음" and x.get("이름") == "범위.%s" % 번), None)


def _범위칸(원, 블록키, g, 줄):
    """가정 줄의 「실적 범위」 칸 — 「{최저} ~ {최고} · 끝 {끝} · 범위 {판정끝|글}」(장부 자리표시). 범위 대조가 없거나 값이 없으면 「—」.
    1.1.19 — 판정이 「정의 다름」(실적과 가정의 정의가 다르다 · 근거표 대조의 「정의다름」)이면 끝 값과 판정 대신 「{최저} ~ {최고} · {까닭|글}」
    (까닭 글은 「정의 다름 — …」 으로 연다 · HTML 은 띠를 그리지 않는다). 판정이 없는 줄(한 점 — 실적 값이 한 해)은 「—」."""
    번 = g.get("번호")
    if not 번 or g.get("종류") != "열별":
        return 없음
    d = _범위대조(줄, 번)
    if not d or d.get("한점"):
        return 없음
    b = "가:대조:%s:범위:%s" % (블록키, 번)
    꼴 = g.get("꼴") or "퍼1"
    if d.get("정의다름"):
        키 = {"최저": b + ":최저", "최고": b + ":최고", "까닭": d.get("까닭키") or b + ":까닭"}
        if not all(_값있나(원, k) for k in 키.values()):
            return 없음
        return "%s ~ %s · %s" % (자리(키["최저"], 꼴), 자리(키["최고"], 꼴), 자리(키["까닭"], "글"))
    키 = {"최저": b + ":최저", "최고": b + ":최고", "끝": b + ":끝", "판정": b + ":판정끝"}
    if not all(_값있나(원, k) for k in 키.values()):
        return 없음
    return "%s ~ %s · 끝 %s · 범위 %s" % (자리(키["최저"], 꼴), 자리(키["최고"], 꼴), 자리(키["끝"], 꼴), 자리(키["판정"], "글"))


def _범위표지(근거, 표지):
    """근거표의 범위 대조 가운데 표지(「정의다름」 · 「한점」)가 선 것이 있나 — 열 정의 문장에 그 뜻을 한 번 싣는다."""
    return any(d.get("종류") == "실적 이음" and ("%s" % d.get("이름") or "").startswith("범위.") and d.get(표지)
               for b in 근거["블록"] for z in b["줄"] if not 접나(z) for d in z.get("대조") or [])


def 접나(줄):
    """표의 줄(무게가 한 문단 문턱 아래) — 표에서 가정 · 밑 줄을 접고 결과 줄만 둔다."""
    return (줄.get("무게") or {}).get("표지") == "표의 줄"


영줄블록 = ("원가", "판관")                                    # 비용 줄을 이름으로 펴는 블록. 회사가 쓰지 않는 비용 줄이 설 수 있다


def 영줄인가(근거, 블, 줄, 원):
    """비용 줄 하나가 표의 모든 열에서 0 인가: 실적과 세 시나리오의 예측 · 영구기간 금액이 모두 0(또는 빈칸). 원(레터 원천)이 없으면 판정하지 않는다."""
    if 원 is None or 블["키"] not in 영줄블록 or not 줄.get("결과"):
        return False
    키꼴 = 줄["결과"][0].get("키꼴")
    if not isinstance(키꼴, str) or not 키꼴.startswith("R:기준:"):
        return False
    import 레터 as L                                         # noqa: PLC0415
    값들 = []
    for 시 in ("비관", "기준", "낙관"):
        for c, _h, _실 in _열들(근거, 블):
            k = 근.펴키(키꼴.replace("R:기준:", "R:%s:" % 시, 1), c)
            if _값있나(원, k):
                값들.append(L._n(L.키풀기(k, 원)))
    return bool(값들) and all(v == 0 for v in 값들)


재배분표지 = ("다시 나눈 값", "도구가 정한 몫으로 나눴")          # 컴파일이 원천근거(13번 571~577)에 적는 글(`사전컴파일._원가풀다시나눔` · 성격별 나눔)


추정상태 = "공시 미확인"                                       # 설계도 「실적.원천추정」 을 받은 원천 행의 확인 칸(사전컴파일)


def 추정배분인가(원, k):
    """원가 줄 k(1~7)의 실적 금액이 공시 금액이 아니라 정한 비율로 나눈 추정인가. 가정의 원천근거가 그렇게 밝힌 줄이다(1.4.0)."""
    칸 = (((원 or {}).get("가정") or {}).get("원천근거") or {}).get("57%s" % k)
    return isinstance(칸, list) and (추정상태 in 칸[1:] or "[추정]" in "%s" % (칸[0] if 칸 else ""))


def 실적머리(글, 추정=False):
    """「2025(실적)」. 낸다: 「2025 실적(추정 배분)」 · 「2025 실적(재배분)」."""
    return re.sub(r"\(실적\)$", " 실적(추정 배분)" if 추정 else " 실적(재배분)", 글)


def 공시금액(원, 자리말):
    """`자리말`(「원가줄6」 · 「재고변동」)에 대응하는 공시한 성격별 비용(`_raw/동인원천.json`). 낸다: (항목 이름, {열: 장부 키 또는 합 식}). 못 구하면 ("", {}).
    금액 단위가 가정과 같은 파일만 쓴다. 공시한 원가 줄 몫(재고 변동 포함)의 합이 가정의 실적 원가 줄 합과 맞는 열만 싣는다(설정 「재배분.검산차」)."""
    import 레터 as L                                         # noqa: PLC0415
    d = ((원 or {}).get("파일") or {}).get("동인원천") or {}
    성 = d.get("성격별비용") if isinstance(d.get("성격별비용"), dict) else {}
    가정 = (원 or {}).get("가정") or {}
    if not 성 or d.get("단위") != (가정.get("메타") or {}).get("금액단위"):
        return "", {}
    대응 = 성.get("대응") or {}
    전 = {이: v for 이, v in (성.get("항목") or {}).items() if isinstance(v, dict) and re.match(r"원가줄\d$|재고변동$", "%s" % 대응.get(이))}
    항 = {이: v for 이, v in 전.items() if 대응[이] == 자리말}
    if any(re.search(r"[:{}|]", 이) for 이 in 항):               # 장부 키가 가르는 기호가 든 이름은 부르지 못한다
        return "", {}
    차문, 원천 = 근.설정읽기()["재배분"]["검산차"], 가정.get("원천") or {}
    낸 = {}
    for c in sorted({c for v in 항.values() for c in v}):
        실 = [L._n((원천.get("57%d" % k) or {}).get(c)) for k in range(1, 8)]
        공 = sum(L._n(v.get(c)) or 0.0 for v in 전.values())
        합 = sum(x or 0.0 for x in 실)
        키들 = ["파일:동인원천:성격별비용:항목:%s:%s" % (이, c) for 이, v in 항.items() if L._n(v.get(c)) is not None]
        if 합 and abs(공 - 합) <= 차문 * abs(합) and 키들:
            낸[c] = 키들[0] if len(키들) == 1 else ["합"] + 키들
    선 = [이 for 이, v in 항.items() if any(L._n(v.get(c)) is not None for c in 낸)]
    if not 선:
        return "", {}
    큰 = re.sub(r"\s*\([^()]*\)", "", max(선, key=lambda 이: sum(abs(L._n(항[이].get(c)) or 0.0) for c in 낸))).strip()
    return 큰 if len(선) == 1 else "%s 등 %d개 항목" % (큰, len(선)), 낸


def 재배분인가(원, 줄, 열):
    """비용 줄의 실적 금액이 공시 금액이 아니라 다시 나눈 값인가. 낸다: (참 · 거짓, 공시 항목 이름, {열: 공시 금액 키}).
    공시한 성격별 금액이 있으면 그 값과 견주고, 없으면 컴파일이 원천근거에 적은 표지로 본다."""
    m = re.match(r"^(?:원가|판관)\.(\d)$", "%s" % 줄.get("id"))
    if not m or not isinstance(원, dict) or not isinstance(원.get("가정"), dict) or not 줄.get("결과"):
        return False, "", {}
    import 레터 as L                                         # noqa: PLC0415
    실열 = [c for c, _h, s in 열 if s]
    이름, 키 = 공시금액(원, "원가줄%s" % m.group(1))
    키 = {c: 키[c] for c in 실열 if c in 키}
    if 키:
        같음 = 근.설정읽기()["재배분"]["같음"]
        for c, k in 키.items():
            공, 실 = L._n(L.식값(k, 원) if isinstance(k, list) else L.키풀기(k, 원)), L._n(L.키풀기(근.펴키(줄["결과"][0]["키꼴"], c), 원))
            if 실 is not None and abs(공 - 실) > 같음 * max(abs(공), abs(실), 1e-9):
                return True, 이름, 키
        return False, "", {}
    if 추정배분인가(원, m.group(1)):
        return True, "", {}
    글 = ((원["가정"].get("원천근거") or {}).get("57%s" % m.group(1)) or [""])
    return any(w in " ".join("%s" % x for x in (글 if isinstance(글, list) else [글])) for w in 재배분표지), "", {}


def 줄이름들(이름들, 상한=3):
    """원가 줄 이름을 이어 적는다. 상한보다 많으면 첫 이름과 개수만(한 문장이 길어지지 않게)."""
    이름들 = list(이름들)
    return " · ".join(이름들) if len(이름들) <= 상한 else "%s 등 %d개 항목" % (이름들[0], len(이름들))


def 추정배분글(이름들):
    return ("「실적(추정 배분)」 열의 %s 금액은 공시 금액이 아니라 추정입니다. 공시한 비용 합계를 이 평가가 정한 비율로 항목마다 나눴습니다. "
            "비용 합계와 영업이익은 공시와 같습니다. 회사가 주석에 공시한 비슷한 이름의 비용과는 금액이 다를 수 있습니다." % 줄이름들(이름들))


def 가정결과표(근거, 블록키, 원=None, 정의=True):
    """블록 하나의 「가정과 결과」 표(마크다운 줄 목록). 원(레터 원천)을 주면 값이 없는 칸을 「—」 으로 둔다(없으면 모두 자리표시).
    정의 = False 면 표 아래 열 정의 줄을 싣지 않는다(레터는 열 정의를 첫 표에 한 번 — `첫열정의`)."""
    블 = next((b for b in 근거["블록"] if b["키"] == 블록키), None)
    if 블 is None or not (블["줄"] or 블["결과"]):
        return []
    영줄 = [z for z in 블["줄"] if 영줄인가(근거, 블, z, 원)]     # 쓰지 않는 비용 줄은 표에서 빼고 이름만 아래에 적는다(합계는 그대로 닫힌다)
    if 영줄:
        블 = dict(블, 줄=[z for z in 블["줄"] if not any(z is y for y in 영줄)])
    열 = _열들(근거, 블)
    재 = {줄["id"]: r for 줄, r in ((z, 재배분인가(원, z, 열)) for z in 블["줄"]) if r[0]}     # 1.4.0. 공시 금액이 아닌 실적은 열 이름에 적고 공시 금액 줄을 함께 둔다
    if 재:
        추정 = [z for z in 블["줄"] if z["id"] in 재 and not 재[z["id"]][2] and 추정배분인가(원, z["id"].split(".")[-1])]
        열 = [(c, 실적머리(h, bool(추정)) if s else h, s) for c, h, s in 열]
    머리 = ["줄", "구분"] + [h for _c, h, _s in 열] + ["주당가치 폭" if 블록키 != "브리지" else "주주가치 대비"]
    범위들 = {}                                               # v27 7단계 — 가정 줄의 실적 범위 칸(값이 서는 줄이 하나라도 있으면 열을 둔다)
    for 줄 in 블["줄"]:
        if 접나(줄):
            continue
        for g in 줄["가정"]:
            c = _범위칸(원, 블["키"], g, 줄)
            if c != 없음:
                범위들[id(g)] = c
    범위 = bool(범위들)
    if 범위:
        머리 = 머리 + [범위열]
    덧 = [없음] if 범위 else []
    줄들, 접은 = [], 0
    합줄 = [r for r in 블["결과"] if r.get("합")]                 # 합(줄 id 목록 · 「*」 는 접두)을 단 블록 결과는 그 줄들 바로 뒤에(표 구성 합 = 합계)
    마지막 = {}
    for i, 줄 in enumerate(블["줄"]):
        for r in 합줄:
            if any(fnmatch.fnmatch(줄["id"], p) for p in r["합"]):
                마지막[id(r)] = i

    끝재 = next((z["id"] for z in reversed(블["줄"]) if z["id"] in 재 and 재[z["id"]][2]), None)
    매원 = next((b for b in 근거["블록"] if b["키"] == "원가"), None)
    매원빔 = 매원 is None or all(영줄인가(근거, 매원, z, 원) for z in 매원["줄"])
    재고 = 공시금액(원, "재고변동") if 끝재 and 블록키 == ("판관" if 매원빔 else "원가") else ("", {})
    재고 = (재고[0], {c: k for c, k in 재고[1].items() if any(c == a and s for a, _h, s in 열)})

    def 공시줄(이, 키):
        return ["공시 금액: %s" % 이, "공시"] + [자리(키[c], "금액") if s and c in 키 else 없음 for c, _h, s in 열] + [없음] + 덧

    def 블록결과줄(r):
        이 = ("**%s**" % r["이름"]) if r.get("굵게") else r["이름"]
        return [이, "합계"] + [_칸(원, r.get("키꼴") or r.get("식꼴"), c, r["꼴"], s) for c, _h, s in 열] + [없음] + 덧
    for i, 줄 in enumerate(블["줄"]):
        접 = 접나(줄)
        접은 += 1 if 접 else 0
        if not 접:
            for g in 줄["가정"]:
                줄들.append([g["이름"], "규칙" if g["종류"] == "규칙" else "가정"] + [_가정칸(원, g, c, s, 블["열"], 근거["열"]["첫"]) for c, _h, s in 열]
                           + [없음] + ([범위들.get(id(g), 없음)] if 범위 else []))
            for b in 줄.get("밑") or []:
                줄들.append([b["이름"], "밑"] + [_칸(원, b["키꼴"], c, b.get("꼴") or "금액", s) for c, _h, s in 열] + [없음] + 덧)
        결 = 줄["결과"]
        굵은 = [i for i, r in enumerate(결) if r.get("굵게")]
        무게자리 = 굵은[-1] if 굵은 else len(결) - 1
        for i, r in enumerate(결):
            폭 = _폭칸(줄) if i == 무게자리 else 없음
            이 = ("**%s**" % r["이름"]) if r.get("굵게") else r["이름"]
            줄들.append([이, "결과"] + [_칸(원, r.get("키꼴") or r.get("식꼴"), c, r["꼴"], s) for c, _h, s in 열] + [폭] + 덧)
        if 줄["id"] in 재 and 재[줄["id"]][2]:
            줄들.append(공시줄(재[줄["id"]][1], 재[줄["id"]][2]))
            if 줄["id"] == 끝재 and 재고[1]:                     # 재고 변동은 공시가 따로 적은 줄이다. 이 줄까지 더해야 공시 금액의 합이 표의 합과 맞는다
                줄들.append(공시줄(*재고))
        if not 접:
            for r in 줄.get("식") or []:
                줄들.append([r["이름"], "결과"] + [_칸(원, r["식꼴"], c, r["꼴"], s) for c, _h, s in 열] + [없음] + 덧)
        for r in 합줄:
            if 마지막.get(id(r)) == i:
                줄들.append(블록결과줄(r))
    for r in 블["결과"]:
        if r.get("합") and id(r) in 마지막:
            continue
        줄들.append(블록결과줄(r))
    L = ["**표. %s — 가정과 결과(기준 시나리오)**" % 블["블록"], ""] + _표(머리, 줄들) + [""]
    if 영줄:
        L += ["실적과 예측에 금액이 없는 항목은 표에서 뺐습니다: %s." % ", ".join(z["이름"] for z in 영줄), ""]
    if 재 and 추정:
        L += [추정배분글([z["이름"] for z in 추정]), ""]
    if 재 and len(추정) < len(재):
        이름들 = [z["이름"] for z in 블["줄"] if z["id"] in 재 and not any(z is y for y in 추정)]
        L += ["「실적(재배분)」 열의 %s 금액은 공시한 금액이 아니라, 비용의 합계를 이 평가의 비율로 다시 나눈 값입니다. 비용 합계와 영업이익은 공시와 같습니다. %s" % (
            " · ".join(이름들), "회사가 공시한 금액은 「공시 금액」 줄에 있습니다." if any(r[2] for r in 재.values()) else "항목별 공시 금액은 구하지 못했습니다."), ""]
    if 정의:
        L.append(열정의(근거, 블, 접은))
    return L


증가율표제목 = "매출 — 가정과 결과(기준 시나리오): 증가율"
가정표제목 = "매출 — 가정과 결과(기준 시나리오): 물량과 가격"
금액표제목 = "매출 — 가정과 결과(기준 시나리오): 금액"


def 매출표들(근거, 원, t):
    """매출 블록의 「가정과 결과」 를 증가율(또는 물량과 가격) 표와 금액 표로 가른다. t = `레터매출.틀`(해마다의 열).
    실적은 세 해를 싣는다. 한 해 증가율은 석 달 열이 아니라 그 해 전체의 열에 적는다. 주당가치 폭이 작은 구분도 가정 값을 접지 않는다."""
    블 = next(b for b in 근거["블록"] if b["키"] == "매출")
    E, 이름 = 근거["열"], 근거["열"].get("이름") or {}
    수 = t.맥.표기
    실수 = len(t.실)
    보 = list(range(max(1, 실수 - int((근.설정읽기()["실적열수"] or {}).get("매출", 3))), 실수))
    해들 = [(i, 열들) for i, (_y, 열들) in enumerate(t.해) if i >= 실수]
    머해 = lambda y, 열들: "%d(실적 + 추정)" % y if t.남 in 열들 else 수(열들[-1])      # noqa: E731
    영 = [E["영구"]] if E["영구"] else []
    구 = {"매출.%d" % x["s"]: x for x in t.구분}
    증줄, 수줄, 금줄, 비줄 = [], [], [], []
    for z in 블["줄"]:
        x = 구.get(z["id"])
        if not x or x["경로"] == "합계":
            continue
        벌 = [(g, _범위칸(원, "매출", g, z)) for g in z["가정"]]
        if x["경로"] == "증가율":
            for k, (g, 범) in enumerate(벌):
                지난 = [자리(t.증가(x["금액"], i), "퍼1") if len(벌) == 1 and t.증가(x["금액"], i) else 없음 for i in 보]
                증줄.append(["%s 증가율" % x["이름"] if len(벌) == 1 and g["이름"].endswith("매출액 증가율") else g["이름"]] + 지난 + [_가정칸(원, g, 열들[-1], False, 블["열"], E["첫"]) for _i, 열들 in 해들] + [_가정칸(원, g, c, False, 블["열"], E["첫"]) for c in 영]
                          + [범, _폭칸(z) if k == len(벌) - 1 else 없음])
        else:
            열 = E["예측"] + 영
            줄들 = [[g["이름"], "규칙" if g["종류"] == "규칙" else "가정"] + [_가정칸(원, g, c, False, 블["열"], E["첫"]) for c in 열] + [없음] for g, _범 in 벌]
            줄들 += [[b["이름"], "밑"] + [_칸(원, b["키꼴"], c, b.get("꼴") or "금액", False) for c in 열] + [없음] for b in z.get("밑") or []]
            if 줄들:
                줄들[-1][-1] = _폭칸(z)
            수줄 += 줄들
    누남 = [t.누, t.남] if t.남 else []

    def 금(줄, 열들):
        k = t.한해(줄, 열들)
        return 자리(k, "금액") if t.값(k) is not None else 없음
    열 = [[c] for c in t.실[-int((근.설정읽기()["실적열수"] or {}).get("매출", 3)):]]
    if t.남:
        열 += [[t.누], [t.남], 누남]
    열 += [열들 for _i, 열들 in 해들 if t.남 not in 열들] + [[c] for c in 영]
    머 = ["%d(실적 + 추정)" % t.해[실수][0] if len(c) == 2 else 수(c[0]) for c in 열]
    for x in [y for y in t.구분 if any(t.값(t.한해(y["금액"], c)) for c in 열)]:
        금줄.append([("　" if x["하위"] else "") + x["이름"]] + [금(x["금액"], c) for c in 열])
        비줄.append(["　%s 비중" % x["이름"]] + [자리(["÷", t.한해(x["금액"], c), t.한해("54", c)], "퍼1") if t.값(["÷", t.한해(x["금액"], c), t.한해("54", c)]) is not None else 없음 for c in 열])
    온 = {tuple(열들): i for i, (_y, 열들) in enumerate(t.해)}
    증 = ["매출 증가율(회계연도)"] + [자리(t.증가("54", 온[tuple(c)]), "증1") if tuple(c) in 온 and t.증가("54", 온[tuple(c)]) else _칸(원, "R:기준:4.Sales:56:<열>", c[0], "증1", False) if c[0] in 영 else 없음 for c in 열]
    L = []
    if 증줄:
        L += ["**표. %s**" % 증가율표제목, ""] + _표(["매출 증가율"] + [수(t.실[i]) for i in 보] + [머해(t.해[i][0], 열들) for i, 열들 in 해들] + [이름.get(c, c) for c in 영] + [범위열, "주당가치 폭"], 증줄) + [""]
    if 수줄:
        L += ["**표. %s**" % 가정표제목, ""] + _표(["줄", "구분"] + [이름.get(c, c) for c in E["예측"] + 영] + ["주당가치 폭"], 수줄) + [""]
    if L:
        L += ["주당가치 폭은 그 줄의 가정만 비관 · 낙관 값(시나리오에서 같으면 기본 폭)으로 옮긴 주당가치 변화의 큰 쪽입니다." + (
            " 실적 범위는 회사의 지난 회계연도에서 잰 최저 ~ 최고와 마지막 예측 해의 값입니다." if any(r[-2] != 없음 for r in 증줄) else ""), ""]
    L += ["**표. %s**" % 금액표제목, ""] + _표(["매출"] + 머, 금줄 + [["**매출 합계**"] + [금("54", c) for c in 열], 증] + 비줄) + [""]
    return L


def 첫열정의(근거):
    """레터의 첫 「가정과 결과」 표 아래 한 번 싣는 열 정의(블록마다 되풀이하지 않는다 — 같은 문형 세 번 금지). 가치 브리지는 `브리지열정의`."""
    E = 근거["열"]
    짧은 = [c for c in E["예측"] if (E.get("개월") or {}).get(c) not in (None, 12)]
    조각 = []
    if 짧은:
        조각.append("%s 열은 그 기간의 금액이고, 그 열의 증가율은 회계연도 전체의 전년 대비입니다" % " · ".join((E.get("이름") or {}).get(c, c) for c in 짧은))
    조각.append("주당가치 폭은 그 줄의 가정만 비관 · 낙관 값(시나리오에서 같으면 기본 폭)으로 옮긴 주당가치 변화의 큰 쪽입니다")
    if any(접나(z) for b in 근거["블록"] for z in b["줄"]):
        조각.append("주당가치 폭이 %s 미만인 줄은 가정 값 없이 결과만 실었습니다" % 자리("상:%s" % 근거["문턱"]["한문단"], "퍼0"))
    if any(d.get("종류") == "실적 이음" and ("%s" % d.get("이름") or "").startswith("범위.") and not d.get("한점")     # 1.1.19 — 한 점뿐이면 범위 칸이 서지 않는다
           for b in 근거["블록"] for z in b["줄"] for d in z.get("대조") or []):
        조각.append("실적 범위는 그 가정과 같은 정의를 실적 회계연도에서 잰 최저 ~ 최고와 마지막 예측 해의 값입니다")     # v27 7단계 — 「가정과 결과」 표의 범위 칸
        if _범위표지(근거, "정의다름"):                          # 1.1.19 — 정의가 다른 줄은 판정하지 않고 까닭을 싣는다(`_범위칸`)
            조각.append("「정의 다름」은 실적 값과 가정의 정의가 달라 범위 안 · 밖을 판정하지 않은 줄이며, 실적 최저 ~ 최고 뒤에 그 까닭을 적었습니다")
        if _범위표지(근거, "한점"):
            조각.append("실적이 한 회계연도뿐인 줄은 범위가 아니므로 실적 범위를 「—」로 두었습니다")
    return "열 정의: %s." % ". ".join(조각)


def 브리지열정의():
    return "열 정의: 주주가치 대비는 그 줄의 금액을 주주가치로 나눈 비율입니다."


def 열정의(근거, 블, 접은=0):
    """표 아래 한 줄 — 열과 끝 칸의 뜻(합쇼체). 접은 줄이 있으면 그 뜻도."""
    E = 근거["열"]
    짧은 = [c for c in E["예측"] if (E.get("개월") or {}).get(c) not in (None, 12)]
    조각 = []
    if 블["열"] == "연도" and 짧은:
        조각.append("%s 열은 그 기간의 금액이고, 그 열의 증가율은 회계연도 전체의 전년 대비입니다" % " · ".join((E.get("이름") or {}).get(c, c) for c in 짧은))
    if 블["키"] == "브리지":
        조각.append("주주가치 대비는 그 줄의 금액을 주주가치로 나눈 비율입니다")
    else:
        조각.append("주당가치 폭은 그 줄의 가정만 비관 · 낙관 값(시나리오에서 같으면 기본 폭)으로 옮긴 주당가치 변화의 큰 쪽입니다")
    if 접은:
        조각.append("주당가치 폭이 %s 미만인 줄은 가정 값 없이 결과만 실었습니다" % 자리("상:%s" % 근거["문턱"]["한문단"], "퍼0"))
    return "열 정의: %s." % ". ".join(조각)


# ══════════════════════════════════════════════════════════════════ 추정 흐름(모델 설계 장 머리)

def _무거운줄(블, 뺄줄=()):
    남 = [z for z in 블["줄"] if not any(z is y for y in 뺄줄)] or 블["줄"]
    줄들 = [z for z in 남 if (z.get("무게") or {}).get("값") is not None]
    if 줄들:
        return max(줄들, key=lambda z: z["무게"]["값"])
    return 남[0] if 남 else None


def _가정값글(근거, g):
    키 = g.get("키") or {}
    if g["종류"] == "WACC":
        return " · ".join("%s %s" % ({"예측": "예측기간", "영구": "영구기간"}[k], 자리(키[k], g["꼴"])) for k in ("예측", "영구") if 키.get(k))
    if g["종류"] in ("한 값", "대조 기준값"):
        return 자리(키["값"], g["꼴"]) if 키.get("값") else 없음
    E = 근거["열"]
    if g["종류"] == "규칙":
        k = (g.get("키") or {}).get("규칙")
        if not k:
            return 없음
        if "<열>" not in k:
            return 자리(k, g["꼴"])
        return " · ".join("%s %s" % ((E.get("이름") or {}).get(c, c), 자리(근.펴키(k, c), g["꼴"])) for c in (E["끝"], E["영구"]) if c)
    이름 = E.get("이름") or {}
    조 = []
    for 칸, 열 in (("첫", E["첫"]), ("전환", None), ("끝", E["끝"]), ("영구", E["영구"])):
        k = 키.get(칸)
        if not k:
            continue
        c = k.split(":")[-1]
        조.append("%s %s" % (이름.get(c, c), 자리(k, g["꼴"])))
    return " · ".join(조) or 없음


def _넘김글(근거, 블):
    결 = next((r for r in 블["결과"] if r.get("굵게")), 블["결과"][0] if 블["결과"] else None)
    if not 결:
        return 없음
    E = 근거["열"]
    이름 = E.get("이름") or {}
    k = 결.get("키꼴") or 결.get("식꼴")
    if 블["열"] == "구간":
        return "%s 예측기간 %s · 영구기간 %s" % (결["이름"], 자리(근.펴키(k, "예측값"), 결["꼴"]), 자리(근.펴키(k, "영구값"), 결["꼴"]))
    if 블["열"] == "한값":
        return "%s %s" % (결["이름"], 자리(k, 결["꼴"]))
    조 = ["%s %s" % (이름.get(c, c), 자리(근.펴키(k, c), 결["꼴"])) for c in (E["끝"], E["영구"]) if c]
    return "%s %s" % (결["이름"], " · ".join(조))


def _갈림글(블):
    갈 = sorted({g["번호"] for z in 블["줄"] for g in z["가정"] if g.get("갈리나") and g.get("번호") and g["종류"] in ("열별", "한 값")},
               key=lambda x: (len(x), x))
    if not 갈:
        return "같음"
    묶 = "+".join(갈)
    return "%s ~ %s" % (자리("가:홀로:비관:%s" % 묶, "주당"), 자리("가:홀로:낙관:%s" % 묶, "주당"))


def _대조글(블):
    조, 본 = [], set()
    for 대 in list(블["대조"]) + [x for z in 블["줄"] for x in z["대조"]]:
        if not 대.get("판정키") or 대["종류"] in 본:
            continue
        본.add(대["종류"])
        조.append("%s %s" % (대["종류"], 자리(대["판정키"], "글")))
    return " · ".join(조[:3]) or 없음


def _딱지글(블):
    수 = {}
    for z in 블["줄"]:
        for d in ((z.get("관측") or {}).get("딱지") or []):
            수[d] = 수.get(d, 0) + 1
    return " · ".join(sorted(수, key=lambda d: (-수[d], d))) or 없음


def 추정흐름표(근거, 원=None):
    """모델 설계 장 머리의 「추정 흐름」 표 — 블록 열 줄 · 일곱 열(블록 · 무엇으로 셈했나 · 값을 정한 가정 · 근거의 종류 · 넘기는 값 ·
    시나리오에서 갈리나 · 대조)."""
    줄들 = []
    for 블 in 근거["블록"]:
        z = _무거운줄(블, [z for z in 블["줄"] if 영줄인가(근거, 블, z, 원)])
        if z is None and not 블["결과"]:
            continue
        if z is None:
            줄들.append(["**%s**" % 블["블록"], 없음, 없음, 없음, _넘김글(근거, 블), "같음", _대조글(블)])
            continue
        g = next((x for x in z["가정"] if x["종류"] != "규칙"), z["가정"][0])
        줄들.append(["**%s**" % 블["블록"], z["산식"]["말"], "%s %s" % (g["이름"], _가정값글(근거, g)), _딱지글(블), _넘김글(근거, 블),
                    _갈림글(블), _대조글(블)])
    머리 = ["블록", "무엇으로 셈했나", "값을 정한 가정", "근거의 종류", "넘기는 값", "시나리오에서 갈리나", "대조"]
    return (["**표. 추정 흐름 — 매출에서 주당가치까지**", ""] + _표(머리, 줄들) + [""] +
            ["열 정의: 「값을 정한 가정」은 그 블록에서 주당가치 폭이 가장 큰 줄의 가정입니다. 「시나리오에서 갈리나」는 그 블록의 가정만 비관 · 낙관 값으로 바꾼 "
             "주당가치이고, 「대조」는 종류마다 그 블록의 판정입니다."])


# ══════════════════════════════════════════════════════════════════ 펴기

def 펴기(맥, 글):
    """자리표시를 레터 맥락의 장부에 적으며 편다 — {키|꼴} 은 `맥.수`, {식:[…]|꼴} 은 `맥.식`, {키|글} 은 `맥.엔진글`."""
    if isinstance(글, list):
        글 = "\n".join(글)

    def 바꿈(m):
        안, 꼴 = m.group(1).strip(), m.group(2).strip()
        if 안.startswith("식:"):
            return 맥.식(json.loads(안[2:]), 꼴)
        if 꼴 == "글":
            v = 맥.엔진글(안)
            return v or 없음
        return 맥.수(안, 꼴)
    return 자리표.sub(바꿈, 글)


