# -*- coding: utf-8 -*-
"""결합 분위 맞춤(1.3.1 D5). 비관 · 낙관을 「축마다 · 해마다의 끝」 이 아니라 주당가치 분포의 분위로 정한다.

  분포    회사 자신의 연간 매출 · 영업이익률 이력(「이력최소해수」 이상 이어진 해)으로 유사 경로를 만든다. 시작 해마다 원형 창을 잡아
          그 창의 (로그 매출 변화 − 평균 변화, 영업이익률 − 평균)을 같은 해에 함께 기준 경로에 얹는다. 매출과 이익률의 상관 · 사이클의 되돌림이
          이력 그대로 들어간다. 영구 열은 매출 편차를 마지막 해 수준으로 잇고 이익률 편차는 그 창 평균 + 구조 표준오차 점(정상 이익 추정의
          표준오차 = 연 표준편차 ÷ √해수, 3점 ±√3 · 무게 1/6 · 2/3 · 1/6)이다. 경로마다 엔진으로 기준 주당가치를 세고 무게 붙은 분위를 잡는다
  맞춤    시나리오마다 κ 하나가 두 축의 크기를 함께 정한다. 매출 축 칸 = 기준 + κ × (설계도 시나리오 편차)(`관측.결합분위.설계`),
          영업이익률은 목표 이익률 카드의 비관 · 낙관 목표 = 기준 목표 + κ × (규칙 띠 편차)(그 칸의 주인은 그 카드다. 바닥 · 꼭대기는 줄인 매출 편차를 따라간다).
          엔진 주당가치가 하위 · 상위 분위 값과 같게 [κ하한, κ상한] 에서 이분법으로 푼다. 모양은 남기고 크기만 맞춘다(값을 자르지 않는다)
  멈춤    맞춘 비관 · 기준 · 낙관이 비관 < 기준 < 낙관 · 비관 양수를 깨면 멈춘다
  되돌아감  창이 겹치거나(창상한비), 폭이 과거 10~90 분위보다 좁거나(판단모형), 이어진 이력이 모자라거나(동종 매출 · 이익률 시계열 원천이 키트에 없다), 유사 경로의 이익률에 원가 비율 줄로 닿지 못하거나,
          κ 해가 [κ하한, κ상한] 에 없으면(κ 밖 몫, 예: 근거리 설계도 이익률 · 영구 판가만으로 분위 밖) 결합 분위를 쓰지 않는다. 그 사실을 기록하고 앞 규칙(목표마진 띠)을 쓴다

판단값은 `사전컴파일기본값.json` 「결합분위」 · 「이력최소해수」 에만 있다. 난수를 쓰지 않는다(창을 열거한다).
한계: 이력에 없던 국면(새 제품 · 새 체제)은 구조 표준오차 한 항만 담는다. 이 폭은 아래쪽 경계로 읽는다.
"""
import copy
import io
import json
import math
import os
import statistics

import dcf엔진

시나리오들 = ("비관", "기준", "낙관")
_기본파일 = os.path.join(os.path.dirname(os.path.abspath(__file__)), "사전컴파일기본값.json")


def 기본():
    with io.open(_기본파일, encoding="utf-8") as fh:
        j = json.load(fh)
    낸 = copy.deepcopy(j["결합분위"]["값"])
    낸["최소해수"] = int(j["이력최소해수"]["값"])
    return 낸


def _수(v):
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def 이어진이력(해들):
    """[{해 · 매출 · 영업이익률}] 에서 매출 양수 · 이익률 있는 해의 가장 긴 이어진 구간(마지막 해 쪽을 먼저)."""
    xs = sorted([x for x in 해들 if isinstance(x.get("해"), int) and _수(x.get("매출")) and x["매출"] > 0 and _수(x.get("영업이익률")) is not None],
                key=lambda x: x["해"])
    best, cur = [], []
    for x in xs:
        if cur and x["해"] != cur[-1]["해"] + 1:
            cur = []
        cur.append(x)
        if len(cur) >= len(best):
            best = list(cur)
    return best


def 유사경로(해들, H, 구조점, 구조무게):
    """회사 이력으로 유사 경로를 만든다. 돌려줌: [{"매출": [D_1..D_H], "이익률": [m_1..m_H], "영구이익률": m_TV, "무게": w, "창": 시작 해}].
    D_j = 창 시작에서 j 해 뒤까지 로그 매출 변화 − j × 평균 변화(누적), m_j = 그 해 이익률 − 평균. 원형 창(마지막 해 뒤는 처음으로 잇는다)."""
    y = [math.log(x["매출"]) for x in 해들]
    m = [x["영업이익률"] for x in 해들]
    g = [y[i] - y[i - 1] for i in range(1, len(y))]          # 해 i 의 매출 변화(i = 1..n−1)
    mm = m[1:]                                                # 같은 해의 이익률
    n = len(g)
    gb, mb = sum(g) / n, sum(mm) / n
    se = statistics.stdev(m) / math.sqrt(len(m))
    낸 = []
    for t in range(n):
        D, M = [], []
        acc = 0.0
        for j in range(1, H + 1):
            k = (t + j - 1) % n
            acc += g[k] - gb
            D.append(acc)
            M.append(mm[k] - mb)
        평 = sum(M) / len(M)
        for z, w in zip(구조점, 구조무게):
            낸.append({"매출": list(D), "이익률": list(M), "영구이익률": 평 + z * se, "무게": w / n, "창": 해들[1 + t]["해"], "점": z})
    return 낸, {"평균변화": gb, "평균이익률": mb, "구조표준오차": se, "창수": n}


def 무게분위(값무게, q):
    """무게 붙은 값의 분위(누적 무게 중점 사이 직선 보간). 값무게 = [(값, 무게)]."""
    xs = sorted(값무게)
    W = sum(w for _, w in xs)
    c, 점 = 0.0, []
    for v, w in xs:
        점.append(((c + w / 2) / W, v))
        c += w
    if q <= 점[0][0]:
        return 점[0][1]
    if q >= 점[-1][0]:
        return 점[-1][1]
    for (p0, v0), (p1, v1) in zip(점, 점[1:]):
        if p0 <= q <= p1:
            return v0 + (v1 - v0) * ((q - p0) / (p1 - p0) if p1 > p0 else 0.0)
    return 점[-1][1]


def 무게자리(값무게, v):
    """무게분위의 거꿀셈: 값 v 가 무게 붙은 값들 가운데 몇 분위 자리인가(0~1, 같은 직선 보간)."""
    xs = sorted(값무게)
    W = sum(w for _, w in xs)
    c, 점 = 0.0, []
    for x, w in xs:
        점.append(((c + w / 2) / W, x))
        c += w
    if v <= 점[0][1]:
        return 점[0][0]
    if v >= 점[-1][1]:
        return 점[-1][0]
    for (p0, v0), (p1, v1) in zip(점, 점[1:]):
        if v0 <= v <= v1:
            return p0 + (p1 - p0) * ((v - v0) / (v1 - v0) if v1 > v0 else 0.0)
    return 점[-1][0]


def 판가줄(g):
    """매출 수준을 얹을 줄: 증가율 경로 구분의 단가 변동률(34 · 42 · 50 · 58 · 66) · 기타 매출 증가율(70) · 수준 경로 구분의 단가 변동률(6k3).
    기준 시나리오 칸이 있는 줄만."""
    A = g.get("가정") or {}
    줄 = []
    for s in ((g.get("구조") or {}).get("매출구분") or []):
        n = s.get("번호")
        if s.get("경로") == "증가율" and isinstance(n, int):
            줄.append("70" if n == 6 else str(34 + 8 * (n - 1)))
        elif s.get("경로") == "수준" and isinstance(n, int):
            줄.append(str(600 + 10 * n + 3))
    return [r for r in 줄 if isinstance((A.get(r) or {}).get("기준"), dict)]


def 열들(g):
    r = dcf엔진.계산(g, "기준")
    e = r["기간"]
    속 = e["속성"]
    연 = [c for c in e["열"] if 속[c].get("종류") == "연간예측"]
    return 연, e["자리"].get("영구"), r


def 경로값(g, 경로, 문):
    """기준 시나리오에 유사 경로 하나를 얹은 기준 주당가치. 매출은 판가 줄 변동률로 누적 편차 exp(D_j) 를 얹고(영구 열 변동률은 그대로라 마지막 해 수준이 이어진다),
    이익률은 원가 비율 줄을 열마다 한 배율로 맞춘다(판단 모형 `_맞추기`). 맞추지 못하면 (None, 까닭)."""
    import 판단모형 as _J                                     # noqa: PLC0415
    연, 영, r0 = 열들(g)
    h = copy.deepcopy(g)
    A = h["가정"]
    앞 = 0.0
    for j, c in enumerate(연):
        d = 경로["매출"][j] - 앞
        앞 = 경로["매출"][j]
        for 줄 in 판가줄(h):
            v = _수(A[줄]["기준"].get(c))
            if v is None:
                return None, "판가 줄 %s %s 칸 없음" % (줄, c)
            A[줄]["기준"][c] = (1 + v) * math.exp(d) - 1
    r1 = dcf엔진.계산(h, "기준")
    목표 = {}
    for j, c in enumerate(연):
        목표[c] = r0["2.DCF"]["15"][c] / r0["2.DCF"]["11"][c] + 경로["이익률"][j]
    if 영:
        목표[영] = r0["2.DCF"]["15"][영] / r0["2.DCF"]["11"][영] + 경로["영구이익률"]
    칸, _공, 못 = _J._맞추기(None, {"기준": 목표}, 문, 바탕=h)
    if 못:
        return None, 못
    for (줄, s, c), v in 칸.items():
        if "공통" in A[줄] and not isinstance(A[줄].get(s), dict):
            A[줄] = {ss: copy.deepcopy(A[줄]["공통"]) for ss in 시나리오들}
        A[줄][s][c] = v
    return _수(dcf엔진.계산(h, "기준")["요약"]["주당가치"]), None


def 값분포(g, 해들, 문):
    """기준 가정과 회사 이력으로 주당가치 분위. 돌려줌: dict(상태 「씀」 · 「되돌아감」)."""
    cfg = 기본()
    이 = 이어진이력(해들)
    if len(이) < cfg["최소해수"]:
        return {"상태": "되돌아감", "까닭": "이어진 연간 이력 %d해(최소 %d해 미만). 같은 업종 회사의 매출 · 이익률 시계열 원천이 키트에 없어 보충하지 못했다. "
                                         "앞 규칙(목표 이익률 띠)을 쓴다" % (len(이), cfg["최소해수"]), "해수": len(이)}
    연, 영, _r = 열들(g)
    if len(연) > cfg["창상한비"] * (len(이) - 1):
        return {"상태": "되돌아감", "까닭": "예측 %d해 > 이력 변화 %d개 × %s(창 겹침). 앞 규칙을 쓴다" % (len(연), len(이) - 1, cfg["창상한비"]), "해수": len(이)}
    경로들, 요 = 유사경로(이, len(연), cfg["구조점"], cfg["구조무게"])
    값 = []
    못 = []
    for p in 경로들:
        v, 까 = 경로값(g, p, 문)
        if v is None:
            못.append("%s 창 · %s" % (p["창"], 까))
            continue
        값.append((v, p["무게"]))
    if 못:
        return {"상태": "되돌아감", "까닭": "회사 이력 유사 경로 %d개를 평가 모형에 얹지 못했다(%s). 앞 규칙(목표 이익률 띠)을 쓴다" % (
            len(못), " / ".join(못[:3])), "해수": len(이)}
    분 = cfg["분위"]
    기준 = _수(dcf엔진.계산(g, "기준")["요약"]["주당가치"])
    return {"상태": "씀", "기준값": 기준, "기준자리": (무게자리(값, 기준) if 기준 is not None else None), "값무게": 값, "해수": len(이), "이력": [이[0]["해"], 이[-1]["해"]], "창수": 요["창수"], "구조표준오차": 요["구조표준오차"],
            "분위": 분, "하위": 무게분위(값, 분[0]), "상위": 무게분위(값, 분[1]), "중앙": 무게분위(값, 0.5),
            "최저": min(v for v, _ in 값), "최고": max(v for v, _ in 값)}


def 편차칸(설계):
    """`관측.결합분위.설계` = {줄: {시나리오: {열: 값}}} → {(줄, 시나리오, 열): 설계 시나리오 − 설계 기준}(0 이 아닌 칸만)."""
    낸 = {}
    for r, 벌 in sorted((설계 or {}).items()):
        b = 벌.get("기준") or {}
        for s in ("비관", "낙관"):
            for c, v in sorted((벌.get(s) or {}).items()):
                if _수(v) is not None and _수(b.get(c)) is not None and abs(v - b[c]) > 1e-15:
                    낸[(r, s, c)] = v - b[c]
    return 낸


def 짓기(g, 편, s, κ):
    """g 의 기준 칸 + κ × 편차로 그 시나리오 칸을 쓴 사본과 쓴 칸 {(줄, s, 열): 값}."""
    h = copy.deepcopy(g)
    A = h["가정"]
    칸 = {}
    for (r, ss, c), d in 편.items():
        if ss != s or r not in A or not isinstance(A[r].get("기준"), dict) or _수(A[r]["기준"].get(c)) is None:
            continue
        if not isinstance(A[r].get(s), dict):
            continue
        v = A[r]["기준"][c] + κ * d
        A[r][s][c] = v
        칸[(r, s, c)] = v
    return h, 칸


def 범위묶기(g, 편, s, 여유):
    """되돌아간 뒤 영구 이익률이 실적 [최저, 최고](기준이 밖이면 기준까지) 밖이면 κ 를 [0, 1] 에서 줄인다."""
    실 = [x["값"] for x in (g.get("관측") or {}).get("대상영업이익률") or [] if _수((x or {}).get("값")) is not None]
    _연, 영, r0 = 열들(g)
    률 = lambda R: {c: R["6.SG&A"]["22"][c] / R["4.Sales"]["54"][c] for c in [영] if c and R["4.Sales"]["54"].get(c)}
    기 = 률(r0)
    밖 = lambda k: any(not (min(min(실) - 여유, 기[c]) - 1e-9 <= m <= max(max(실) + 여유, 기[c]) + 1e-9) for c, m in 률(dcf엔진.계산(짓기(g, 편, s, k)[0], s)).items() if c in 기)
    if not 실 or not 밖(1.0):
        return None
    a, b = 0.0, 1.0
    for _ in range(40):
        a, b = (a, (a + b) / 2) if 밖((a + b) / 2) else ((a + b) / 2, b)
    a = round(a, 9)
    return a, 짓기(g, 편, s, a)[1]


def κ풀기(g, 편, s, 목표, κ상한, κ하한=0.0):
    """그 시나리오 주당가치가 목표와 같게 κ 를 [κ하한, κ상한] 에서 이분법으로 푼다. 돌려줌: (κ, 칸, 주당) 또는 (None, 까닭, None)."""
    def 값(k):
        h, _ = 짓기(g, 편, s, k)
        return _수(dcf엔진.계산(h, s)["요약"]["주당가치"])

    def f(k):
        v = 값(k)
        return (v - 목표) if v is not None else None
    lo, hi = float(κ하한), float(κ상한)
    flo, fhi = f(lo), f(hi)
    if flo is None or fhi is None:
        return None, "평가 모형이 서지 않는다", None
    if flo * fhi > 0:
        return None, "κ 를 %s~%s 로 옮겨도 %s 주당가치가 목표 %s 에 닿지 않는다(κ 밖 몫만으로 분위 밖)" % (κ하한, κ상한, s, "{:,.0f}".format(목표)), None
    for _ in range(100):
        mid = (lo + hi) / 2
        fm = f(mid)
        if fm is None:
            return None, "평가 모형이 서지 않는다", None
        if hi - lo < 1e-11:
            break
        if fm * flo > 0:
            lo, flo = mid, fm
        else:
            hi, fhi = mid, fm
    κ = round((lo + hi) / 2, 9)                               # 고정점 바퀴마다 같은 칸이 나오게 자리를 정한다
    _h, 칸 = 짓기(g, 편, s, κ)
    return κ, 칸, 값(κ)
