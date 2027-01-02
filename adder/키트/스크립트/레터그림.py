# -*- coding: utf-8 -*-
"""레터그림 — 3분 레터의 그림 셋을 그린다 (R1b · L3).

계산하지 않는다. 레터(마크다운)에 실린 그림 표의 글(장부의 숫자를 꼴대로 찍은 글)을 읽어 좌표로만 바꾼다.
그림의 숫자는 모두 그 표에 있고, 표의 숫자는 레터 게이트가 장부와 맞댄다(⑦). 표는 HTML 에서 그림 밑의 「그림의 숫자」로 접힌다.

  마크다운의 꼴 — 표지 줄 「<!-- 그림:길 -->」 · 「<!-- 그림:자 -->」 · 「<!-- 그림:신호 -->」, 그 아래 굵은 제목 줄, 그 아래 표(길은 둘)
  길(표들)     그림 1 — 가격 변수의 길(기준 기간 = 100). 첫 표: 머리 = 기간, 첫 줄 = 그리는 계열. 둘째 표: 가로선(이름 · 구분마다 값)
  자(표)       그림 2 — 주당가치와 그 값이 전제하는 정상 수준. 줄 = 이름 · 주당가치 · 구분마다 바닥(「—」 면 다른 가정까지 바뀐 시나리오의 점)
  신호(표)     그림 3 — 신호등. 줄 = 신호 · 문턱 · 켜지면 · 지금 · 상태(켜짐 · 다가감 · 꺼짐) — HTML 카드
  띠(표)       3분 레터 첫 화면의 요약 띠 — 줄 = 요약 · 값 · 덧말(1~4줄) — HTML(통독 v4 상-3)
글 자리(통독 v4) — 이름 · 값 글은 `_비켜놓기`(세로, 차례 보존 · 점과 짝인 글은 제자리) · `_가로놓기`(눈금 이름)로 겹치지 않게 놓고,
모든 글에 바탕색 테두리(halo)를 둘러 선 위에서도 읽힌다. 모션 프레임은 같은 함수에 진행 값만 주므로 자리 셈도 같다.

그림은 휴대폰 폭(약 360px)에 맞춰 그리고 넓은 화면에서는 늘어난다. 색은 페이지의 CSS 변수(--viz-*)를 따른다 — 밝은 · 어두운 화면 ·
인쇄가 같은 그림을 쓴다. 색은 dataviz 기준 팔레트의 1 · 2번(파랑 · 주황)과 상태색(좋음 · 주의 · 위험)이고 검사기를 지났다.
"""
from __future__ import annotations

import html
import math
import re
import hashlib

_수 = re.compile(r"([−\-+]?)(\d[\d,]*(?:\.\d+)?)\s*(만|억|조)?\s*(원|달러|엔|유로|%)?")


def 수읽기(글):
    """「130만 원」 → 1300000 · 「3.3만 원」 → 33000 · 「1,303,162원」 → 1303162 · 「38」 → 38 · 「—」 → None."""
    t = re.sub(r"<[^>]+>|\*", "", "%s" % (글 or "")).strip()
    m = _수.search(t)
    if not m or t in ("—", "-"):
        return None
    v = float(m.group(2).replace(",", ""))
    v *= {"만": 1e4, "억": 1e8, "조": 1e12}.get(m.group(3) or "", 1.0)
    return -v if m.group(1) in ("−", "-") else v


def _e(s):
    return html.escape("%s" % s, quote=True)


# ── 글 자리 잡기(통독 v4 디자이너 상-4 · 중-6 · 중-8) — 그림마다 따로 짜지 않고 같은 셈을 쓴다. 글자 폭은 어림(한글 1em · 숫자 0.58em)이다.
def _폭(글, 크기):
    """글의 어림 폭(그림 단위) — 한글 · 한자 1em, 숫자 · 라틴 0.58~0.62em, 공백 0.3em, 괄호 · 점 0.35em."""
    w = 0.0
    for ch in "%s" % 글:
        o = ord(ch)
        if ch == " ":
            w += 0.3
        elif 0xAC00 <= o <= 0xD7A3 or 0x3130 <= o <= 0x318F or 0x4E00 <= o <= 0x9FFF:
            w += 1.0
        elif ch in "()[]·,.:;'|!":
            w += 0.35
        elif ch.isdigit():
            w += 0.58
        else:
            w += 0.62
    return w * 크기


def _접기폭(글, 폭, 크기, 쪼갬=False):
    """낱말 사이에서 줄을 접는다 — 한 줄의 어림 폭이 폭(그림 단위)을 넘지 않게(한 낱말이 넘으면 그 낱말만 한 줄).
    쪼갬 = True 면 폭보다 긴 낱말을 나눈다(왼끝이 정해진 범례 · 줄 이름 — 한 낱말이 그림 밖으로 나가거나 막대를 덮지 않게).
    나눌 자리는 폭 안에서 여는 괄호 앞 · 가운뎃점 · 쉼표 · 빗금 뒤를 먼저 고르고, 없으면 글자 사이(1.3.1)."""
    낱 = ("%s" % 글).split()
    if 쪼갬:
        나눈 = []
        for w in 낱:
            while _폭(w, 크기) > 폭 and len(w) > 1:
                k = max(1, max(j for j in range(1, len(w) + 1) if j == 1 or _폭(w[:j], 크기) <= 폭))
                쉼 = [j for j in range(2, k + 1) if j < len(w) and (w[j] in "([" or w[j - 1] in "·,/")]
                k = 쉼[-1] if 쉼 else k
                나눈.append(w[:k])
                w = w[k:]
            나눈.append(w)
        낱 = 나눈
    줄, 지금 = [], ""
    for w in 낱:
        시험 = (지금 + " " + w).strip()
        if 지금 and _폭(시험, 크기) > 폭:
            줄.append(지금)
            지금 = w
        else:
            지금 = 시험
    return 줄 + ([지금] if 지금 else [])


def _비켜놓기(원함, 틈, 위=None, 아래=None):
    """세로 한 줄로 글 상자를 놓는다. 원함 = [(가운데 y, 순위, 높이)] → 놓은 가운데 y 목록.
    상자의 위아래 차례는 원래 자리의 차례 그대로 둔다(선과 이름의 차례가 뒤집히지 않게). 순위 0 인 상자는 제자리에 박고(점과 글의 짝 — 서로
    겹치면 뒤엣것은 박지 않는다) 나머지를 겹치지 않게(높이 반씩 + 틈) 밀어낸다. 위 · 아래 끝을 넘지 않게 되민다."""
    n = len(원함)
    if not n:
        return []
    차 = sorted(range(n), key=lambda k: (원함[k][0], 원함[k][1]))
    자리 = [float(원함[k][0]) for k in range(n)]
    h = [float(원함[k][2]) for k in range(n)]
    박 = set()
    for k in sorted(range(n), key=lambda k: 원함[k][1]):
        if 원함[k][1] == 0 and all(abs(자리[k] - 자리[j]) >= (h[k] + h[j]) / 2.0 + 틈 for j in 박):
            박.add(k)
    for _ in range(400):
        움직 = False
        for a, b in zip(차, 차[1:]):
            필요 = (h[a] + h[b]) / 2.0 + 틈
            겹 = 필요 - (자리[b] - 자리[a])
            if 겹 > 1e-6:
                if a in 박 and b not in 박:
                    자리[b] += 겹
                elif b in 박 and a not in 박:
                    자리[a] -= 겹
                else:
                    자리[a] -= 겹 / 2.0
                    자리[b] += 겹 / 2.0
                움직 = True
        for k in 차:
            if k in 박:
                continue
            if 위 is not None and 자리[k] - h[k] / 2.0 < 위 - 1e-6:
                자리[k] = 위 + h[k] / 2.0
                움직 = True
            if 아래 is not None and 자리[k] + h[k] / 2.0 > 아래 + 1e-6:
                자리[k] = 아래 - h[k] / 2.0
                움직 = True
        if not 움직:
            break
    겹침 = any((h[a] + h[b]) / 2.0 + 틈 - (자리[b] - 자리[a]) > 0.5 for a, b in zip(차, 차[1:]))
    if 박 and 겹침:                                        # 박은 자리로는 다 못 놓는다(끝에 막힘) — 박지 않고 덩어리로 다시
        return _덩어리놓기(원함, 틈, 위, 아래)
    return 자리


def _덩어리놓기(원함, 틈, 위=None, 아래=None):
    """겹치는 글 상자를 덩어리로 묶어 덩어리마다 원래 자리에 가장 가깝게(평균) 놓는다(차례 보존 · 위아래 끝 안)."""
    n = len(원함)
    차 = sorted(range(n), key=lambda k: (원함[k][0], 원함[k][1]))
    덩 = []                                               # [항목들, 위끝]

    def 맞춤(항):
        off, 앞h, 오프 = 0.0, None, []
        for k in 항:
            hk = 원함[k][2]
            off = hk / 2.0 if 앞h is None else off + (앞h + hk) / 2.0 + 틈
            오프.append(off)
            앞h = hk
        전체 = 오프[-1] + 원함[항[-1]][2] / 2.0
        T = sum(원함[k][0] - o for k, o in zip(항, 오프)) / len(항)
        if 아래 is not None:
            T = min(T, 아래 - 전체)
        if 위 is not None:
            T = max(T, 위)
        return T, 오프, 전체
    for k in 차:
        덩.append([k])
        while len(덩) > 1:
            T1, _o1, 전1 = 맞춤(덩[-2])
            T2, _o2, _전2 = 맞춤(덩[-1])
            if T1 + 전1 + 틈 > T2 + 1e-6:
                덩[-2:] = [덩[-2] + 덩[-1]]
            else:
                break
    자리 = [0.0] * n
    for 항 in 덩:
        T, 오프, _전 = 맞춤(항)
        for k, o in zip(항, 오프):
            자리[k] = T + o
    return 자리


def _가로놓기(항목, 왼=None, 오른=None, 틈=4.0):
    """가로 한 줄 글(눈금 이름)을 겹치지 않게 민다. 항목 = [(가운데 x, 폭)] → 가운데 x 목록(차례는 그대로, 양 끝 안)."""
    if not 항목:
        return []
    xs = [x for x, _w in 항목]
    for _ in range(40):
        움직 = False
        for i in range(len(항목) - 1):
            겹 = (xs[i] + 항목[i][1] / 2.0 + 틈) - (xs[i + 1] - 항목[i + 1][1] / 2.0)
            if 겹 > 0.01:
                xs[i] -= 겹 / 2.0
                xs[i + 1] += 겹 / 2.0
                움직 = True
        if 왼 is not None and xs[0] - 항목[0][1] / 2.0 < 왼:
            d = 왼 - (xs[0] - 항목[0][1] / 2.0)
            xs = [x + d for x in xs]
            움직 = True
        if 오른 is not None and xs[-1] + 항목[-1][1] / 2.0 > 오른:
            d = xs[-1] + 항목[-1][1] / 2.0 - 오른
            xs = [x - d for x in xs]
            움직 = True
        if not 움직:
            break
    return xs


def _상자겹침(a, b, 틈=1.0):
    """두 상자(x0, y0, x1, y1)가 겹치나."""
    return not (a[2] + 틈 <= b[0] or b[2] + 틈 <= a[0] or a[3] + 틈 <= b[1] or b[3] + 틈 <= a[1])


_돈꼴 = re.compile(r"(조 원|억 원|만 원|억 달러|만 달러|억 엔|억 유로)\**\s*$")
_돈배 = {"조": 1e12, "억": 1e8, "만": 1e4}


def 돈단위(글들, 기본=("조 원", 1e12)):
    """칸 글들의 돈 단위 — 가장 많이 쓴 단위(「조 원」 · 「억 달러」 …)와 그 배수. 눈금 글을 그 단위로 적는다(v4e — 「조 원」 이 박혀 있던 그림을
    다른 통화 · 규모의 회사에서도 맞게). 못 찾으면 기본."""
    셈 = {}
    for g in 글들:
        m = _돈꼴.search("%s" % g)
        if m:
            셈[m.group(1)] = 셈.get(m.group(1), 0) + 1
    if not 셈:
        return 기본
    단 = max(셈, key=lambda k: 셈[k])
    return 단, _돈배[단[0]]


def _눈금수(v):
    """눈금 글 — 0 아래는 레터 글과 같은 빼기표(「−50」 — v4f, 붙임표 「-」 가 아니다)."""
    a = abs(v)
    g = "{:,.0f}".format(v) if a >= 100 or a == 0 or abs(a - round(a)) < 1e-9 else ("{:,.1f}".format(v) if a >= 1 else "{:,.2f}".format(v))
    return "−" + g[1:] if g.startswith("-") else g


def _글상자(x, y, 글, 크기, 앵="start", 가운데=False):
    """글 상자(그림 단위) — 어림 폭 × 글자 높이(가운데 맞춤이면 위아래 반, 아니면 바탕선 위 0.8 · 아래 0.2)."""
    w = _폭(글, 크기)
    x0 = x - (w / 2.0 if 앵 == "middle" else (w if 앵 == "end" else 0.0))
    return (x0, y - 크기 / 2.0, x0 + w, y + 크기 / 2.0) if 가운데 else (x0, y - 0.8 * 크기, x0 + w, y + 0.2 * 크기)


def _안겹치게(후보, 놓인, 틈=1.0, 마크=()):
    """후보 [(상자, 무엇)] 를 차례로 — 이미 놓인 상자와 겹치거나 데이터 마크(`_마크덮나` — 점 · 선분 · 면)를 덮는 것은 버린다
    (차례 = 중요한 것부터). → 놓은 것들의 무엇."""
    낸 = []
    for 상, 무엇 in 후보:
        if any(_상자겹침(상, q, 틈) for q in 놓인) or _마크덮나(상, 마크):
            continue
        놓인.append(상)
        낸.append(무엇)
    return 낸


def _첫자리(후보, 놓인, 틈=1.0, 마크=()):
    """한 글의 자리 후보 [(상자, 무엇)] 가운데 놓인 글 · 마크를 덮지 않는 첫 자리 → 무엇(없으면 None). 고른 상자를 놓인 데 더한다."""
    for 상, 무엇 in 후보:
        if not any(_상자겹침(상, q, 틈) for q in 놓인) and not _마크덮나(상, 마크):
            놓인.append(상)
            return 무엇
    return None


def _선분상자(x1, y1, x2, y2, b):
    """선분이 상자(x0, y0, x1, y1) 안을 지나는가(Liang–Barsky)."""
    dx, dy = x2 - x1, y2 - y1
    u0, u1 = 0.0, 1.0
    for p, q in ((-dx, x1 - b[0]), (dx, b[2] - x1), (-dy, y1 - b[1]), (dy, b[3] - y1)):
        if abs(p) < 1e-12:
            if q < 0:
                return False
            continue
        t = q / p
        if p < 0:
            u0 = max(u0, t)
        else:
            u1 = min(u1, t)
        if u0 > u1:
            return False
    return True


def _마크덮나(상, 마크, 틈면=1.0, 틈선=2.0):
    """글 상자가 데이터 마크를 덮나 — 마크 = [("점", (cx, cy, r)) · ("선", (x1, y1, x2, y2)) · ("면", 상자)].
    (닿기만 한 것은 겹침이 아니다 — 면 · 점은 1, 선은 2 그림 단위 안쪽으로 줄여 잰다)."""
    for 종, g in 마크:
        s = 틈선 if 종 == "선" else 틈면
        b = (상[0] + s, 상[1] + s, 상[2] - s, 상[3] - s)
        if b[0] >= b[2] or b[1] >= b[3]:
            continue
        if 종 == "면":
            if b[0] < g[2] and g[0] < b[2] and b[1] < g[3] and g[1] < b[3]:
                return True
        elif 종 == "점":
            cx, cy, r = g
            nx, ny = min(max(cx, b[0]), b[2]), min(max(cy, b[1]), b[3])
            if (nx - cx) ** 2 + (ny - cy) ** 2 < r * r:
                return True
        elif _선분상자(g[0], g[1], g[2], g[3], b):
            return True
    return False


def _선분들(pts):
    """점 목록 → 선분 마크 목록."""
    return [("선", (a[0], a[1], b[0], b[1])) for a, b in zip(pts, pts[1:])]


def _범위눈금(lo, hi, 칸수=4):
    """y 축 눈금 — 음수를 품는 범위(lo ≤ 0 ≤ hi 또는 그 밖)를 깔끔한 간격으로. → (눈금 목록, 아래 끝, 위 끝)."""
    lo, hi = min(lo, 0.0), max(hi, 0.0)
    폭 = (hi - lo) or 1.0
    날 = 폭 / 칸수
    자 = 10 ** math.floor(math.log10(날))
    칸 = next(자 * k for k in (1, 2, 2.5, 5, 10) if 자 * k >= 날 - 1e-12)
    아 = math.floor(lo / 칸 + 1e-9) * 칸
    위 = math.ceil(hi / 칸 - 1e-9) * 칸
    n = int(round((위 - 아) / 칸))
    return [round(아 + 칸 * i, 10) for i in range(n + 1)], 아, 위


def _축(lo, hi, 칸수=4):
    """판의 세로 범위와 눈금 — 범위는 값에 맞춰 조금 띄우고(눈금 끝에 붙이지 않는다), 눈금은 그 안의 깔끔한 값만. → (눈금, 아래 끝, 위 끝)."""
    눈, _a, _b = _범위눈금(lo, hi, 칸수)
    위 = max(hi, 0.0) * 1.06 if hi > 0 else 0.0
    밑 = min(lo, 0.0) - (위 - min(lo, 0.0)) * 0.05 if lo < 0 else 0.0
    if 위 == 밑:
        위 = 밑 + 1.0
    return [g for g in 눈 if 밑 - 1e-9 <= g <= 위 + 1e-9], 밑, 위


def _눈금(최대):
    """y 축 눈금 — 0 부터 깔끔한 간격(10 · 20 · 25 · 50 …)으로 최대를 덮는다."""
    if 최대 <= 0:
        return [0, 1]
    날 = 최대 / 4
    자 = 10 ** math.floor(math.log10(날))
    for k in (1, 2, 2.5, 5, 10):
        if 자 * k >= 날:
            칸 = 자 * k
            break
    n = int(math.ceil(최대 / 칸 - 1e-9))
    return [round(칸 * i, 10) for i in range(n + 1)]


def _x말(머리):
    """기간 머리(「2026 하반기(추정)」 · 「2027(추정)」 · 「2032년~」 · 「2026년 2분기」) → 두 줄 눈금 글(해 · 덧말)."""
    t = re.sub(r"\((?:추정|실적)\)", "", 머리).strip()
    m = re.match(r"^(\d{4})년?\s*(.*)$", t)
    if not m:
        return t, ""
    덧 = m.group(2).strip()
    if 덧 == "~":
        덧 = "이후"
    return m.group(1), 덧





def _x축글(xs, 머리들, 크기, 왼, 오른):
    """기간 머리 → 두 줄 눈금 글(해는 바뀔 때 한 번 — 같은 해가 이어지면 가운데에 하나, 덧말은 칸마다). 겹치면 옆으로 민다. → [(x, 줄, 글)]."""
    말 = [_x말(h) for h in 머리들]
    낸 = []
    묶 = []
    for i, (해, _d) in enumerate(말):
        if 묶 and 묶[-1][0] == 해:
            묶[-1][1].append(i)
        else:
            묶.append((해, [i]))
    한 = [(sum(xs[i] for i in ix) / len(ix), _폭(해, 크기), 해) for 해, ix in 묶]
    if any(b[0] - a[0] < (a[1] + b[1]) / 2.0 + 4 for a, b in zip(한, 한[1:])):     # 붐비면 첫 해만 네 자리(「2026 · 27 · 28」)
        한 = [(x, _폭(g if k == 0 or not re.match(r"^\d{4}$", g) else g[2:], 크기), g if k == 0 or not re.match(r"^\d{4}$", g) else g[2:])
             for k, (x, _w, g) in enumerate(한)]
    한 = _솎기(한, 왼, 오른)
    for x, (_x0, _w, 글) in zip(_가로놓기([(a, w) for a, w, _g in 한], 왼, 오른), 한):
        낸.append((x, 1, 글))
    둘 = _솎기([(xs[i], _폭(d, 크기), d) for i, (_h, d) in enumerate(말) if d], 왼, 오른)
    for x, (_x0, _w, 글) in zip(_가로놓기([(a, w) for a, w, _g in 둘], 왼, 오른), 둘):
        낸.append((x, 2, 글))
    return 낸


def _솎기(항목, 왼, 오른, 틈=4.0):
    """눈금 글이 자리에 다 들지 않으면 하나 걸러, 둘 걸러 … 남긴다(처음 · 끝은 늘 남긴다 — v4e: 해가 많은 회사에서 글이 그림 밖으로 밀려났다)."""
    if len(항목) < 3:
        return 항목
    for k in range(1, len(항목)):
        고른 = [t for i, t in enumerate(항목) if i % k == 0 or i == len(항목) - 1]
        if len(고른) >= 2 and 고른[-1] is 항목[-1] and 고른[-2] is not 항목[-1] and (len(항목) - 1) % k:
            고른 = 고른[:-2] + [고른[-1]] if 고른[-1][0] - 고른[-2][0] < (고른[-1][1] + 고른[-2][1]) / 2.0 + 틈 else 고른
        if sum(w for _x, w, _g in 고른) + 틈 * (len(고른) - 1) <= (오른 - 왼) and                 all(b[0] - a[0] >= (a[1] + b[1]) / 2.0 + 틈 for a, b in zip(고른, 고른[1:])):
            return 고른
    return [항목[0], 항목[-1]]


_상태 = {"켜짐": "viz-st-on", "다가감": "viz-st-near", "꺼짐": "viz-st-off",
        "경보": "viz-st-on", "임계치 근접": "viz-st-near", "경보 없음": "viz-st-off"}     # 레터에 찍는 상태 말(레터궤적.신호상태말)
















def _작은눈(x):
    """x(> 0) 이하의 가장 큰 고른 수(1 · 2 · 2.5 · 5 × 10^k) — 0 아래 값에 다는 눈금 하나. x ≤ 0 이면 None."""
    if not x or x <= 0:
        return None
    k = 10 ** math.floor(math.log10(x))
    return next((m * k for m in (5, 2.5, 2, 1) if m * k <= x + 1e-12), None)


def 꺾인해(값들):
    """증가율 줄에서 「증가율 하락 시작」 의 해 — 증가율이 오르다가(앞의 최고를 넘은 해가 있고) 그때까지의 최고였던 해 바로 다음 해에 낮아지면
    그 해의 자리(없으면 None — 첫 값부터 내리기만 하는 줄은 꺾인 것이 아니다). 표의 값만 견준다(새 숫자를 만들지 않는다)."""
    보 = [(i, g) for i, g in enumerate(값들) if g is not None]
    최대, 오름 = None, False
    for (i0, g0), (i1, g1) in zip(보, 보[1:]):
        if 최대 is not None and g0 > 최대:
            오름 = True
        최대 = g0 if 최대 is None else max(최대, g0)
        if 오름 and i1 == i0 + 1 and g1 < g0 and g0 >= 최대:
            return i1
    return None


def 계단(표들, 제목="", 진행=None):
    """그림(R1c · L19 STAIRS · M5 짝 — 모션은 v4d 에 폐기, 정적) — 해마다 영업이익 막대(계단)와 증가율(아래 판 — 0 선 위아래). 표: 머리 = 구분 · 해 …,
    줄 「영업이익」 · 「증가율」(· 「영업이익과 증가율의 변화」 글 · 「그중 실적」). 두 판이 가로축을 함께 쓴다.
    v4f — ① 실적과 추정이 섞인 해(머리에 「추정」, 「그중 실적」 줄에 그해 실적 몫)는 막대를 실적(진한) · 추정(연한)으로 쌓는다
    ② 증가율이 0 아래로 가는데 0 아래 눈금이 없으면 고른 수 눈금 하나(「−50」)를 더하고, 눈금 글이 0 과 겹치지 않게 아래 판을 높인다(160 까지)
    ③ 오르던 증가율이 그때까지의 최고 바로 다음 해에 낮아지면 그 해에 「증가율 하락 시작」 주석 하나(그림의 결론 — 이익은 크고 증가율은 꺾인다).
    금액 · 증가율 값 글과 주석은 남의 글 · 막대 · 선 · 점을 덮지 않는 첫 자리에 달고, 자리가 없으면 달지 않는다(값은 「그림의 숫자」 표에 있다).
    진행(M5) = {"막대": 보이는 수(소수 — 마지막 막대가 자라는 몫), "표지": 그해의 변화 글을 적을 해의 자리}."""
    if not 표들:
        return ""
    머리, 줄들 = 표들[0]
    진행 = 진행 or {}
    해 = 머리[1:]
    이 = next((r for r in 줄들 if "영업이익" in r[0] and "률" not in r[0]), None)
    증 = next((r for r in 줄들 if "증가율" in r[0]), None)
    실 = next((r for r in 줄들 if re.sub(r"[*()\s]", "", r[0]).startswith("그중실적")), None)
    if not 이:
        return ""
    이값 = [수읽기(c) for c in 이[1:]]
    증값 = [수읽기(c) for c in 증[1:]] if 증 else [None] * len(이값)
    실값 = [수읽기(c) for c in 실[1:]] if 실 else [None] * len(이값)
    soft = ["추정" in h for h in 해]
    범례 = any(soft) and not all(soft)
    l, r_, t1, h1, gap, h2, b = 40, 12, 18, 120, 30, 70, 30 + (18 if 범례 else 0)
    t2 = t1 + h1 + gap
    W = 360
    n = len(해)
    칸 = (W - l - r_) / n
    이들 = [v for v in 이값 if v is not None] or [0.0]
    눈1, 밑1, 위1 = _축(min(이들), max(이들), 4)            # 통독 v4 중-9 — 음수 막대는 0 선 아래로
    증들 = [v for v in 증값 if v is not None] or [0.0]
    눈2, lo, hi = _축(min(증들), max(증들), 3)
    if min(증들) < 0 and not any(g < 0 for g in 눈2):      # ② 0 아래 증가율의 눈금
        n음 = _작은눈(-min(증들))
        if n음 and lo <= -n음 + 1e-9:
            필요 = 14.0 * (hi - lo) / n음                    # 0 과 −n음 의 눈금 글(12.5px)이 겹치지 않는 판 높이
            if 필요 <= 160:
                h2 = max(h2, 필요)
                눈2 = sorted(눈2 + [-n음])
    H = t2 + h2 + 12 + b
    폭 = (hi - lo) or 1.0
    돈, 배 = 돈단위(이[1:])
    l = max(l, int(max([_폭(_눈금수(g / 배), 12.5) for g in 눈1] + [_폭(_눈금수(g), 12.5) for g in 눈2] + [0.0]) + 9))     # 다섯 자리 눈금(「10,000」)이 그림 밖으로
    칸 = (W - l - r_) / n

    def X(i):
        return l + 칸 * (i + 0.5)

    def Y1(v):
        return t1 + h1 * (위1 - v) / ((위1 - 밑1) or 1.0)

    def Y2(v):
        return t2 + h2 * (hi - v) / 폭
    s = ['<svg class="viz" viewBox="0 0 %d %d" role="img" aria-label="%s" xmlns="http://www.w3.org/2000/svg">' % (W, H, _e(제목 or "그림"))]
    돈, 배 = 돈단위(이[1:])
    s.append('<text x="%d" y="%d" class="viz-tick">영업이익(%s)</text>' % (l, t1 - 6, 돈))
    s.append('<text x="%d" y="%d" class="viz-tick">증가율(%%)</text>' % (l, t2 - 8))
    for g in 눈1:
        s.append('<line x1="%d" x2="%d" y1="%.1f" y2="%.1f" class="%s"/>' % (l, W - r_, Y1(g), Y1(g), "viz-zero" if g == 0 and 밑1 < 0 else "viz-grid"))
        s.append('<text x="%d" y="%.1f" class="viz-tick" text-anchor="end" dominant-baseline="middle">%s</text>' % (l - 5, Y1(g), _눈금수(g / 배)))
    for g in 눈2:
        s.append('<line x1="%d" x2="%d" y1="%.1f" y2="%.1f" class="%s"/>' % (l, W - r_, Y2(g), Y2(g), "viz-axis" if g == 0 else "viz-grid"))
        s.append('<text x="%d" y="%.1f" class="viz-tick" text-anchor="end" dominant-baseline="middle">%s</text>' % (l - 5, Y2(g), _눈금수(g)))
    if 범례:                                                # 진한 막대 = 머리에 「추정」 이 없는 해(실적) · 연한 막대 = 「추정」 이 든 해
        ly = H - 8
        s.append('<rect x="%d" y="%d" width="12" height="9" rx="2" class="viz-bar"/>' % (l, ly - 8))
        s.append('<text x="%d" y="%d" class="viz-tick">실적</text>' % (l + 16, ly))
        x2 = l + 16 + _폭("실적", 12.5) + 14
        s.append('<rect x="%.1f" y="%d" width="12" height="9" rx="2" class="viz-bar viz-bar-soft"/>' % (x2, ly - 8))
        s.append('<text x="%.1f" y="%d" class="viz-tick">추정</text>' % (x2 + 16, ly))
    보일 = 진행.get("막대", n)                                  # M5 — 막대 수(소수면 마지막 막대가 그만큼 자란다)
    다 = int(math.floor(보일 + 1e-9))
    자람 = 보일 - 다
    pts = []
    막대마 = []                                              # v4f — 막대 상자(금액 글이 남의 막대를 덮지 않게)
    for i in range(n):
        v = 이값[i]
        bx0, bw = X(i) - min(18, 칸 * 0.36), min(36, 칸 * 0.72)
        if v is not None and (i < 다 or (i == 다 and 자람 > 1e-9)):
            a = 실값[i] if i < 다 else None
            if soft[i] and a is not None and a * v > 0 and abs(a) < abs(v):      # ① 실적 몫(진한) 위에 추정 몫(연한)
                for 끝0, 끝1, 갈, 말, 글 in ((0.0, a, "", "그중 실적", 실[i + 1]), (a, v, " viz-bar-soft", "", 이[i + 1])):
                    y0, y1_ = sorted((Y1(끝0), Y1(끝1)))
                    s.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="2" class="viz-bar%s"><title>%s %s</title></rect>' % (
                        bx0, y0, bw, max(y1_ - y0, 0.8), 갈, _e((해[i] + " " + 말).strip()), _e(글)))
                    막대마.append(("면", (bx0, y0, bx0 + bw, y0 + max(y1_ - y0, 0.8))))
            else:
                y = Y1(v * (1.0 if i < 다 else 자람))
                y0, y1_ = sorted((Y1(0), y))
                s.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="2" class="viz-bar%s"><title>%s %s</title></rect>' % (
                    bx0, y0, bw, max(y1_ - y0, 0.8), " viz-bar-soft" if soft[i] else "", _e(해[i]), _e(이[i + 1])))
                막대마.append(("면", (bx0, y0, bx0 + bw, y0 + max(y1_ - y0, 0.8))))
        g = 증값[i]
        if g is not None and i < 다:
            pts.append((X(i), Y2(g)))
    해글 = [_x말(h)[0] for h in 해]                            # v4e — 해가 많으면 첫 해만 네 자리(「2024 · 25 · 26」), 그래도 붐비면 하나 걸러
    if n and 칸 < _폭("2024", 12.5) + 4:
        해글 = [g if k == 0 or not re.match(r"^\d{4}$", g) else g[2:] for k, g in enumerate(해글)]
    걸러 = 2 if (n and 칸 < _폭("24", 12.5) + 8) else 1
    for i in range(n):
        if i % 걸러 == 0 or i == n - 1:
            s.append('<text x="%.1f" y="%d" class="viz-tick" text-anchor="middle">%s</text>' % (X(i), H - b + 14, _e(해글[i])))
    놓인 = [_글상자(l - 5, Y1(g), _눈금수(g / 배), 12.5, "end", True) for g in 눈1] +          [_글상자(l - 5, Y2(g), _눈금수(g), 12.5, "end", True) for g in 눈2]
    후보 = []                                                # v4d — 0 아래 막대(적자)는 금액 글을 막대 밑에(가장 깊은 것부터 — 겹치면 버린다)
    for i in sorted([i for i in range(min(n, 다)) if 이값[i] is not None and 이값[i] < 0], key=lambda i: 이값[i]):
        글 = 이[i + 1].strip()
        w = _폭(글, 12.5) * 1.04
        x = min(max(X(i), l + 4 + w / 2), W - r_ - w / 2)
        후보.append((_글상자(x, Y1(이값[i]) + 13, 글, 12.5, "middle"), (x, Y1(이값[i]) + 13, "middle", 글)))
    for x, y, 앵, 글 in _안겹치게(후보, 놓인, 마크=막대마):       # v4f — 남의 막대를 덮는 자리면 달지 않는다(값은 「그림의 숫자」 표에)
        s.append('<text x="%.1f" y="%.1f" class="viz-tick viz-value" text-anchor="%s" style="font-size:12.5px">%s</text>' % (x, y, 앵, _e(글)))
    if len(pts) >= 2:
        s.append('<polyline points="%s" class="viz-line-2"/>' % " ".join("%.1f,%.1f" % q for q in pts))
    for q in pts:
        s.append('<circle cx="%.1f" cy="%.1f" r="3" class="viz-dot-2"/>' % q)
    선마 = _선분들(pts) + [("점", (x, y, 3.0)) for x, y in pts]
    if 증 and 다 >= n:                                       # v4d — 증가율의 크기: 가장 높은 해와 0 아래인 해는 점 곁에 값 글(표의 글 그대로)
        보 = [(i, 증값[i]) for i in range(n) if 증값[i] is not None]
        if 보:
            최고 = max(보, key=lambda t: t[1])[0]
            for i, g in sorted(보, key=lambda t: (t[0] != 최고, t[1])):     # 가장 높은 해 먼저, 그다음 0 아래 해(깊은 것부터)
                글 = 증[i + 1].strip()
                px, py = X(i), Y2(g)
                if i == 최고 and g > 0:                      # v4f — 자리 후보 여럿(선 · 점 · 남의 글을 덮지 않는 첫 자리 — 없으면 달지 않는다)
                    자 = ([(px + 6, py + 4, "start")] if i < n - 1 else [(px - 6, py + 4, "end")]) + [
                        (px, py - 8, "middle"), (px + 6, py - 6, "start"), (px - 6, py - 6, "end"), (px - 6, py + 4, "end"), (px + 8, py + 12, "start"),
                        (px - 8, py + 12, "end")]
                elif g < 0:                                     # 점 밑 가운데 → 점 위 가운데 → 밑 오른쪽 · 왼쪽(왼쪽 끝 해는 눈금 글 곁에 붙어 한 글처럼 읽힌다)
                    자 = [(px, py + 14, "middle"), (px, py - 8, "middle"), (px + 6, py + 12, "start"), (px - 6, py + 12, "end")]
                else:
                    continue
                고른 = _첫자리([(_글상자(x, y, 글, 12.5, 앵), (x, y, 앵)) for x, y, 앵 in 자
                              if _글상자(x, y, 글, 12.5, 앵)[0] >= l - 2 and _글상자(x, y, 글, 12.5, 앵)[2] <= W - 2], 놓인, 마크=선마)
                if 고른:
                    s.append('<text x="%.1f" y="%.1f" class="viz-tick viz-value" text-anchor="%s" style="font-size:12.5px">%s</text>' % (
                        고른[0], 고른[1], 고른[2], _e(글)))
        꺾 = 꺾인해(증값)                                    # ③ 주석 하나 — 점 · 선 · 남의 글을 덮지 않는 자리(없으면 달지 않는다)
        if 꺾 is not None and 증값[꺾] is not None:
            말 = "증가율 하락 시작"
            px, py = X(꺾), Y2(증값[꺾])
            마 = _선분들(pts) + [("점", (x, y, 3.0)) for x, y in pts]
            후보 = []
            for x, y, 앵 in ((px + 8, py - 8, "start"), (px - 8, py - 8, "end"), (px + 8, py + 15, "start"), (px - 8, py + 15, "end"),
                            (px, py - 13, "middle"), (px, py + 18, "middle"), (px + 8, py - 20, "start"), (px - 8, py - 20, "end")):
                상 = _글상자(x, y, 말, 12.5, 앵)
                if 상[0] >= 2 and 상[2] <= W - 2 and 상[1] >= t2 - 4 and 상[3] <= t2 + h2 + 10:
                    후보.append((상, (x, y, 앵)))
            놓 = _첫자리(후보, 놓인, 마크=마)
            if 놓:
                x, y, 앵 = 놓
                s.append('<text x="%.1f" y="%.1f" class="viz-note-flag viz-strong" text-anchor="%s" style="font-size:12.5px">%s</text>' % (x, y, 앵, 말))
    표 = 진행.get("표지")                                       # M5 — 그해의 변화(표의 「영업이익과 증가율의 변화」 줄 글)를 위 오른쪽에. 정적 그림에는 없다
    변 = next((r for r in 줄들 if "변화" in r[0] or r[0].strip() == "국면"), None)
    if 표 is not None and 변 and 0 <= 표 < n and 표 + 1 < len(변) and 변[표 + 1].strip() not in ("", "—", "-"):   # 최종 레터는 빈칸이 「-」(용어.표빈칸)
        s.append('<text x="%d" y="%d" class="viz-label viz-strong" text-anchor="end">%s</text>' % (W - r_, t1 - 6, _e("%s · %s" % (_x말(해[표])[0], 변[표 + 1].strip()))))
        s.append('<rect x="%.1f" y="%d" width="%.1f" height="%d" rx="3" class="viz-mark"/>' % (X(표) - 칸 / 2 + 1, t1 - 2, 칸 - 2, H - b - t1 + 4))
    s.append("</svg>")
    return "".join(s)


def 시계(표들, 제목="", 진행=None):
    """그림(R1c · L21) — 사이클 시계. 표: 단계 · 해 · 지금(「◀ 지금」 표시가 든 줄이 지금의 자리). 단계를 시계 방향으로 둥글게 놓고
    지금의 자리에 바늘을 둔다. 해는 모델 경로의 해(장부)."""
    if not 표들:
        return ""
    import math
    머리, 줄들 = 표들[0]
    단 = [(r[0], r[1] if len(r) > 1 else "", any("지금" in c for c in r[2:])) for r in 줄들]
    if len(단) < 3:
        return ""
    W, H, cx, cy, R = 360, 300, 180, 150, 78
    s = ['<svg class="viz" viewBox="0 0 %d %d" role="img" aria-label="%s" xmlns="http://www.w3.org/2000/svg"><title>%s</title>' % (
        W, H, _e(제목 or "그림"), _e(제목 or "그림"))]
    s.append('<circle cx="%d" cy="%d" r="%d" class="viz-ring"/>' % (cx, cy, R))
    n = len(단)
    지금 = next((k for k, d in enumerate(단) if d[2]), None)
    for k, (이름, 해, 지) in enumerate(단):
        a = -math.pi / 2 + 2 * math.pi * k / n
        x, y = cx + R * math.cos(a), cy + R * math.sin(a)
        s.append('<circle cx="%.1f" cy="%.1f" r="%s" class="%s"/>' % (x, y, "7" if 지 else "5", "viz-dot-2" if 지 else "viz-dot"))
        lx, ly = cx + (R + 16) * math.cos(a), cy + (R + 16) * math.sin(a)
        anc = "start" if math.cos(a) > 0.2 else ("end" if math.cos(a) < -0.2 else "middle")
        dy = -4 if math.sin(a) < -0.5 else (12 if math.sin(a) > 0.5 else 0)
        여유 = (W - 4 - lx) if anc == "start" else ((lx - 4) if anc == "end" else 2 * min(lx - 4, W - 4 - lx))
        줄 = _접기폭(이름, max(60, min(여유, 130)), 13)
        n줄 = len(줄) + (1 if 해 else 0)                    # v4f — 해 줄까지 한 덩어리로(위쪽 단계의 해 줄이 점을 덮었다)
        if math.sin(a) < -0.5:
            dy -= 13 * (n줄 - 1)
        elif math.sin(a) <= 0.5:
            dy = 4 - 6.5 * (n줄 - 1)                         # 옆 단계 — 글 덩어리의 가운데를 점 높이에
        for j, t in enumerate(줄):
            s.append('<text x="%.1f" y="%.1f" class="viz-label%s" text-anchor="%s">%s</text>' % (lx, ly + dy + 13 * j, " viz-strong" if 지 else "", anc, _e(t)))
        if 해:
            s.append('<text x="%.1f" y="%.1f" class="viz-tick" text-anchor="%s">%s</text>' % (lx, ly + dy + 13 * len(줄), anc, _e(해)))
        a2 = -math.pi / 2 + 2 * math.pi * (k + 0.5) / n
        s.append('<path d="M %.1f %.1f L %.1f %.1f" class="viz-leader"/>' % (cx + (R - 6) * math.cos(a2), cy + (R - 6) * math.sin(a2),
                                                                       cx + (R + 6) * math.cos(a2), cy + (R + 6) * math.sin(a2)))
    if 지금 is not None:
        a = -math.pi / 2 + 2 * math.pi * 지금 / n
        s.append('<line x1="%d" y1="%d" x2="%.1f" y2="%.1f" class="viz-hand"/>' % (cx, cy, cx + (R - 14) * math.cos(a), cy + (R - 14) * math.sin(a)))
        s.append('<circle cx="%d" cy="%d" r="4" class="viz-dot-2"/>' % (cx, cy))
        s.append('<text x="%d" y="%d" class="viz-label viz-strong" text-anchor="middle">지금</text>' % (cx, cy + 22))
    s.append("</svg>")
    return "".join(s)


def _단계(이름):
    """계산 단계 줄의 셈 — 「(+) …」 더함 · 「(−) …」 뺌 · 「(÷) …」 나눔 · 「= …」 합 · 그 밖은 줄여 감(앞 줄에서 덜어 낸 남은 금액)."""
    t = 이름.strip()
    for 머, 셈 in (("(+)", "+"), ("(−)", "−"), ("(-)", "−"), ("(÷)", "÷"), ("=", "=")):
        if t.startswith(머):
            return 셈, t[len(머):].strip()
    return "", t


def 가치항(표들):
    """그림 「가치」 의 줄 → [{이름, 금액, 셈, a, b, 앞b, 빠짐}] — 셈: 「」 줄여 감(앞 줄 막대에서 줄어든다 · 줄어든 몫 = 유령) · + 쌓기 · − 덜기 ·
    = 0 부터 · ÷ 와 그 뒤는 막대 없이 글(돈의 눈금이 바뀐다). 빠짐 = 셋째 칸의 글(앞 단계에서 빠진 몫 — 「영업비용 57조 원」).
    주석 = 넷째 칸(머리 「비교」 — v4e: 레터 생성기가 장부 키로 셈한 비율 글 「매출 합계의 35%」)."""
    if not 표들:
        return []
    머리, 줄들 = 표들[0]
    i비 = next((i for i, h in enumerate(머리) if i >= 3 and h.strip() == "비교"), None)
    줄들 = [r for r in 줄들 if len(r) >= 2 and r[0].strip()]
    항 = []
    누, 막대끝, 앞b = 0.0, True, None
    for r in 줄들:
        셈, _이름 = _단계(r[0])
        v = 수읽기(r[1])
        빠짐 = r[2].strip() if len(r) > 2 and r[2].strip() not in ("", "—", "-") else ""
        주석 = r[i비].strip() if (i비 is not None and len(r) > i비 and r[i비].strip() not in ("", "—", "-")) else ""
        if 셈 == "÷":
            막대끝 = False
        if not 막대끝 or v is None:
            항.append({"이름": r[0].strip(), "금액": r[1].strip(), "셈": 셈, "a": None, "b": None, "앞b": None, "빠짐": "", "주석": 주석})
            continue
        if 셈 == "+":
            a, b2 = 누, 누 + v
            누 = b2
        elif 셈 == "−":
            a, b2 = 누 - v, 누
            누 = a
        else:
            a, b2 = 0.0, v
            누 = v
        항.append({"이름": r[0].strip(), "금액": r[1].strip(), "셈": 셈, "a": a, "b": b2,
                  "앞b": 앞b if (셈 == "" and 앞b is not None) else None, "빠짐": 빠짐 if 셈 == "" else "", "주석": 주석})
        앞b = b2
    return 항 if len(항) >= 3 else []



def 토네이도줄(표들):
    """그림 「토네이도」 의 줄 → (기준 값, 기준 글, [{이름, 범위, 낮, 높, 낮글, 높글, 낮율, 높율, 폭}]) — 폭(주당가치가 움직인 범위)이 큰 차례.
    표: 가정 · 옮긴 범위 · 낮은 쪽 · 높은 쪽(한쪽만 있으면 다른 칸 「—」)(· 낮은 쪽 변화율 · 높은 쪽 변화율 — v4e, 장부 키로 셈한 글),
    이름이 「기준」 으로 시작하는 줄이 기준."""
    if not 표들:
        return None, "", []
    머리, 줄들 = 표들[0]
    i율 = {쪽: next((i for i, h in enumerate(머리) if 쪽 in h and "변화율" in h), None) for 쪽 in ("낮", "높")}
    기, 기글, 줄 = None, "", []
    for r in 줄들:
        if not r or not r[0].strip():
            continue
        이름 = re.sub(r"\*", "", r[0]).strip()
        칸 = [c.strip() for c in r[1:]]
        if 이름.startswith("기준"):
            for c in 칸:
                if 수읽기(c) is not None:
                    기, 기글 = 수읽기(c), re.sub(r"\*", "", c)
                    break
            continue
        if len(칸) < 3:
            continue
        율 = {쪽 + "율": (re.sub(r"\*", "", r[i]).strip() if (i is not None and i < len(r) and 수읽기(r[i]) is not None) else "")
             for 쪽, i in i율.items()}
        줄.append(dict({"이름": 이름, "범위": 칸[0], "낮글": 칸[1], "높글": 칸[2], "낮": 수읽기(칸[1]), "높": 수읽기(칸[2])}, **율))
    if 기 is None:
        return None, "", []
    from 레터궤적 import 주당폭                            # noqa: PLC0415
    줄 = [d for d in 줄 if d["낮"] is not None or d["높"] is not None]
    for d in 줄:
        d["폭"] = 주당폭(기, (d["낮"], d["높"]))
    줄.sort(key=lambda d: -d["폭"])
    return 기, 기글, 줄






# 페이지에 넣는 CSS — v4e: 그림의 색은 본문 토큰 하나로 — 초점 --accent · 대비 --flag · 맥락선 --vz-ctx ·
# 면 맥락 --rule(+ 1px 맥락선 테두리) · 눈금선 --vz-grid · 글 --ink · --ink-2 · --muted. 회색은 본문과 같은 푸른 회색 하나.
# 맥락선은 #8B95A1 이 밝은 바탕 대비 2.94 라 그래픽 3:1(WCAG 1.4.11)을 못 넘어 #848E9A(3.21)로 한 칸 진하게 — 어두운 쪽 #5C6570(3.15) 은 그대로.
# 옛 이름(--viz-1 · --viz-2 · --viz-muted …)은 그대로 두고 토큰을 가리키게 했다(모든 그림이 같은 토큰).
# v4f — 화면 폭 420px 이하에서는 그림(SVG)만 본문 여백 쪽으로 나와 358px(390px 휴대폰의 그림 폭)를 쓴다.
# 375px 화면에서 본문 폭 343px 에 그대로 두면 한 판 그림(viewBox 360)의 눈금 글 12.5 가 11.9px 로 준다. 화면 끝과는 4px 이상 띄우고
# (360px 화면은 352px — 눈금 글 12.2px), 그림 판 · 글 자리는 그대로다(크기만 바뀐다). 인쇄 · 데스크톱은 그대로.
CSS = """
.viz-fig{margin:1.6rem 0}
.viz-fig .viz{display:block; width:100%; max-width:28rem; height:auto; margin:.4rem 0 .2rem}
@media screen and (max-width:420px){ .viz-fig .viz{width:max(100%, min(358px, 100vw - 8px)); max-width:none;
  margin-left:calc((100% - max(100%, min(358px, 100vw - 8px))) / 2)} }
.viz-fig figcaption{font-size:.9rem; color:var(--ink-2); margin:.2rem 0 .4rem}
.viz-fig figcaption strong{color:var(--ink)}
.viz-fig details{margin:.3rem 0 0; font-size:.85rem; color:var(--muted)}
.viz-fig details summary{cursor:pointer}
.viz-src{font-size:12px; line-height:1.5; color:var(--muted); margin:.25rem 0 0; max-width:560px}
:root{--vz-ctx:#8D8D8D; --vz-grid:#E8E8E8; --vz-c2:#1192E8; --vz-c4:#9F1853; --vz-c5:#6F6F6F; --vz-c6:#B28600;
  --viz-1:var(--s1); --viz-2:var(--s2); --viz-grid:var(--vz-grid); --viz-axis:var(--vz-ctx); --viz-muted:var(--muted);
  --viz-warn:#B7791F; --viz-crit:var(--flag)}
@media (prefers-color-scheme: dark){ :root:not([data-theme="light"]){--vz-ctx:#8D8D8D; --vz-grid:#393939; --vz-c2:#33B1FF; --vz-c4:#FF7EB6; --vz-c5:#A8A8A8; --vz-c6:#D2A106;
  --viz-warn:#D9A23A} }
:root[data-theme="dark"]{--vz-ctx:#8D8D8D; --vz-grid:#393939; --vz-c2:#33B1FF; --vz-c4:#FF7EB6; --vz-c5:#A8A8A8; --vz-c6:#D2A106; --viz-warn:#D9A23A}
.viz text{font-family:var(--sans); fill:var(--ink);
  paint-order:stroke; stroke:var(--paper); stroke-width:3px; stroke-linejoin:round}
.viz .viz-tick{font-size:12.5px; fill:var(--muted); font-variant-numeric:tabular-nums}
.viz .viz-label{font-size:13px; fill:var(--ink-2)}
.viz .viz-name{fill:var(--ink-2); font-size:12.5px}
.viz .viz-value{font-variant-numeric:tabular-nums}
.viz .viz-strong{font-weight:700; fill:var(--ink)}
.viz .viz-muted{fill:var(--muted)}
.viz .viz-note{fill:var(--ink-2)}
.viz .viz-note-flag{fill:var(--flag)}
.viz .viz-grid{stroke:var(--vz-grid); stroke-width:1}
.viz .viz-axis{stroke:var(--vz-ctx); stroke-width:1}
.viz .viz-axis-tick{stroke:var(--vz-ctx); stroke-width:1}
.viz .viz-zero{stroke:var(--ink-2); stroke-width:1}
.viz .viz-leader{stroke:var(--vz-ctx); stroke-width:1; fill:none}
.viz .viz-line{fill:none; stroke:var(--s1); stroke-width:2; stroke-linejoin:round; stroke-linecap:round}
.viz .viz-ref-1{stroke:var(--s1); stroke-width:2}
.viz .viz-ref-2{stroke:var(--s2); stroke-width:1.5}
.viz .viz-ref-3{stroke:var(--vz-ctx); stroke-width:1.2; stroke-dasharray:4 3}
.viz .viz-dot{fill:var(--s1); stroke:var(--paper); stroke-width:2}
.viz .viz-dot-soft{fill:var(--vz-ctx); stroke:var(--paper); stroke-width:2}
.viz .viz-dot-2{fill:var(--s2); stroke:var(--paper); stroke-width:2}
.viz .viz-dot-hollow{fill:var(--paper); stroke:var(--vz-ctx); stroke-width:2}
.viz .viz-hit{fill:transparent}
.viz .viz-line-thin{stroke-width:1.6}
.viz .viz-line-past{fill:none; stroke:var(--vz-ctx); stroke-width:1.6; stroke-dasharray:4 3}
.viz .viz-line-2{fill:none; stroke:var(--s2); stroke-width:2; stroke-linejoin:round; stroke-linecap:round}
.viz .viz-bar{fill:var(--s1)}
.viz .viz-bar-soft{fill:var(--s1-soft); stroke:var(--s1); stroke-width:1.5}
.viz .viz-total{fill:var(--ink-2)}
.viz .viz-band{fill:var(--paper-2)}
.viz .viz-mark{fill:var(--flag); opacity:.08}
.viz .viz-ring{fill:none; stroke:var(--vz-grid); stroke-width:10}
.viz .viz-hand{stroke:var(--ink); stroke-width:3; stroke-linecap:round}
.viz .vz-step{fill:var(--s1)}
.viz .vz-gone{fill:var(--rule); stroke:var(--vz-ctx); stroke-width:1}
.viz .vz-add{fill:var(--s1-soft); stroke:var(--s1); stroke-width:1.5}
.viz .vz-sum{fill:var(--ink)}
.viz .vz-band{fill:var(--paper-2)}
.viz .vz-past{fill:none; stroke:var(--vz-ctx); stroke-width:1.5; stroke-linejoin:round}
.viz .vz-past-dot{fill:var(--vz-ctx); stroke:var(--paper); stroke-width:1.5}
.viz .vz-path{fill:none; stroke:var(--s1); stroke-width:2.4; stroke-linejoin:round; stroke-linecap:round}
.viz .vz-dot-acc{fill:var(--s1); stroke:var(--paper); stroke-width:2}
.viz .vz-dot-ctx{fill:var(--vz-ctx); stroke:var(--paper); stroke-width:2}
.viz .vz-dot-hollow{fill:var(--paper); stroke:var(--vz-ctx); stroke-width:2}
.viz .vz-dot-flag{fill:var(--flag); stroke:var(--paper); stroke-width:2}
.viz .vz-trace{fill:var(--paper); stroke:var(--ink); stroke-width:2}
.viz .vz-tail{stroke:var(--ink); stroke-width:1.5}
.viz .vz-arrow{fill:var(--ink)}
.viz .vz-ref-flag{stroke:var(--flag); stroke-width:1.5}
.viz .vz-ref-ctx{stroke:var(--vz-ctx); stroke-width:1.2; stroke-dasharray:4 3}
.viz .vz-bracket{fill:none; stroke:var(--ink); stroke-width:1.2}
.viz .vz-track{stroke:var(--vz-ctx); stroke-width:1}
.viz .vz-base{fill:none; stroke:var(--ink); stroke-width:1.5}
h2 small.old{display:block; font-family:var(--sans); font-size:.82rem; font-weight:400; color:var(--muted);
  margin-top:.2rem; letter-spacing:0}
.viz .viz-up{fill:var(--s1)} .viz .viz-down{fill:var(--s2)}
.viz-signals{list-style:none; padding:0; margin:.6rem 0}
.viz-signals li{display:flex; gap:.7rem; padding:.7rem 0; border-top:1px solid var(--rule)}
.viz-signals li:last-child{border-bottom:1px solid var(--rule)}
.viz-signals p{margin:0; line-height:1.55}
.viz-light{flex:0 0 auto; width:.8rem; height:.8rem; margin-top:.35rem; border-radius:50%; background:var(--viz-axis); box-sizing:border-box}
.viz-st-on{background:var(--viz-crit)} .viz-st-near{background:var(--viz-warn)}
.viz-st-off{background:transparent; border:2px solid var(--viz-muted)}
.viz-sig-name{font-weight:700}
.viz-sig-state{font-weight:500; font-size:.85rem; color:var(--ink-2); margin-left:.5rem}
.viz-sig-row{font-size:.92rem; color:var(--ink-2); display:grid; grid-template-columns:3.2rem 1fr}
.viz-sig-key{color:var(--muted); font-size:.85rem; padding-top:.08rem}
.stat-row{display:grid; grid-template-columns:repeat(var(--n,3), minmax(0,1fr)); gap:1rem 1.2rem; margin:1.4rem 0 1.8rem;
  border-top:2px solid var(--ink); padding-top:.9rem}
.stat{min-width:0; display:grid; grid-row:span 3; grid-template-rows:subgrid; row-gap:0}
.stat .stat-k{display:block; font-size:.8rem; line-height:1.4; color:var(--muted); align-self:end}
.stat b{display:block; font:700 1.9rem/1.15 var(--sans); font-variant-numeric:tabular-nums;
  color:var(--ink); margin:.25rem 0 .2rem; letter-spacing:-.01em; word-break:keep-all}
.stat .stat-d{display:block; font-size:.8rem; line-height:1.45; color:var(--ink-2)}
@media (max-width:640px){ .stat-row{grid-template-columns:1fr 1fr} .stat:first-child{grid-column:1/-1} .stat b{font-size:1.65rem} }
@media print{ .viz-fig{break-inside:avoid} .viz-fig details{display:none} .viz-signals li{break-inside:avoid}
  .viz-fig .viz{max-height:95mm; width:auto; max-width:min(100%, 118mm)} .viz-src{font-size:7.5pt; margin:.1rem 0 0}
  .stat-row{gap:.4rem .9rem; margin:.5rem 0 .7rem; padding-top:.4rem; border-top-width:1.5px; break-inside:avoid}
  .stat b{font-size:15pt; margin:.08rem 0} .stat .stat-k, .stat .stat-d{font-size:7.5pt; line-height:1.3} }
"""















def _맑게(c):
    return re.sub(r"\*", "", "%s" % c).strip()


def _단위말(머리, 글들=()):
    """판의 눈금 단위 — 칸 글의 돈 단위(「조 원」 · 「억 달러」 …)가 있으면 그것(v4e — 판 이름에 박힌 「조 원」 보다 칸 글이 먼저),
    없으면 판 이름의 「(조 원 …)」 · 「(억 원 …)」."""
    if any(_돈꼴.search("%s" % g) for g in 글들):
        return 돈단위(글들)[0][0]
    return "조" if "조 원" in 머리 else ("억" if "억 원" in 머리 else "")


def _돈말(글들):
    """칸 글의 돈 단위 글(「억 달러」 · 「조 원」) — 없으면 빈 글(눈금 옆 「단위: …」)."""
    return 돈단위(글들)[0] if any(_돈꼴.search("%s" % g) for g in 글들) else ""


def _퍼말(글들):
    """칸 글이 모두 퍼센트면 눈금 글에 붙일 단위 — 「%p」 · 「%」(돈 · 수 그림은 빈 글)."""
    수칸 = [_맑게(g) for g in 글들 if re.search(r"\d", "%s" % g)]
    if 수칸 and all(re.search(r"%p$", g) for g in 수칸):
        return "%p"
    if 수칸 and all(re.search(r"%$", g) for g in 수칸):
        return "%"
    return ""


def _눈글(v, 단):
    if 단 == "조":
        v = v / 1e12
    elif 단 == "억":
        v = v / 1e8
    elif 단 == "만":
        v = v / 1e4
    return _눈금수(v)


def 연결(표들, 제목=""):
    if not 표들:
        return ""
    머리, 줄들 = 표들[0]
    줄들 = [[_맑게(c) for c in r] + [""] * (4 - len(r)) for r in 줄들 if r and _맑게(r[0])]
    if len(줄들) < 3:
        return ""

    def 상자(r, 갈=""):
        단, 변, 가, 값 = r[0], r[1], r[2], r[3]
        return ('<div class="flow-box%s"><span class="flow-tag">%s</span><b>%s</b>%s%s</div>' % (
            (" " + 갈) if 갈 else "", _e(단), _e(변), ('<span class="flow-a">%s</span>' % _e(가)) if 가 and 가 not in ("—", "-") else "",
            ('<span class="flow-v">%s</span>' % _e(값)) if 값 and 값 not in ("—", "-") else ""))
    낸 = ['<div class="flow" role="group" aria-label="%s">' % _e(제목 or "변수 연결도")]
    i = 0
    첫 = True
    while i < len(줄들):
        if 줄들[i][0] in ("물량", "가격"):
            짝들 = []
            while i < len(줄들) and 줄들[i][0] in ("물량", "가격"):
                if 줄들[i][0] == "물량" and i + 1 < len(줄들) and 줄들[i + 1][0] == "가격":
                    짝들.append((줄들[i], 줄들[i + 1]))
                    i += 2
                else:
                    짝들.append((줄들[i], None) if 줄들[i][0] == "물량" else (None, 줄들[i]))
                    i += 1
            if not 첫:
                낸.append('<div class="flow-arrow" aria-hidden="true"></div>')
            낸.append('<div class="flow-streams">')
            for 물, 가 in 짝들:
                낸.append('<div class="flow-pair">%s%s%s</div>' % (
                    상자(물) if 물 else "", '<span class="flow-times" aria-label="곱하기">×</span>' if (물 and 가) else "", 상자(가) if 가 else ""))
            낸.append("</div>")
        else:
            if not 첫:
                낸.append('<div class="flow-arrow" aria-hidden="true"></div>')
            낸.append(상자(줄들[i], "flow-main"))
            i += 1
        첫 = False
    낸.append("</div>")
    return "".join(낸)


_계열꼴 = {"기준": ("vz-s1", 0), "비관": ("vz-s2", 1), "낙관": ("vz-s3", 2), "실적": ("vz-act", 3)}


def _판들(줄들):
    """줄 이름 「판 · 계열」 → [(판, [(계열, 값들, 글들)])] (나온 차례)."""
    판 = []
    for r in 줄들:
        이 = _맑게(r[0])
        if " · " in 이:
            p, s = 이.rsplit(" · ", 1)
        else:
            p, s = 이, "기준"
        if not 판 or 판[-1][0] != p:
            판.append((p, []))
        판[-1][1].append((s, [수읽기(c) for c in r[1:]], [_맑게(c) for c in r[1:]]))
    return 판


def _선축(lo, hi, 칸수=3):
    """선만 그리는 판의 세로 범위 — 값의 최소 ~ 최대에 여백을 두고 0 을 끼우지 않는다(지수 선 · 막대 없음). → (눈금, 아래 끝, 위 끝)."""
    import math                                               # noqa: PLC0415
    폭 = (hi - lo) or abs(hi) * 0.1 or 1.0
    밑, 위 = lo - 폭 * 0.12, hi + 폭 * 0.12
    날 = (위 - 밑) / 칸수
    자 = 10 ** math.floor(math.log10(날))
    칸 = next(자 * k for k in (1, 2, 2.5, 5, 10) if 자 * k >= 날 - 1e-12)   # 레터그림._범위눈금 과 같은 간격(0 을 끼우지 않는다)
    g = math.ceil(밑 / 칸 - 1e-9) * 칸
    눈 = []
    while g <= 위 + 1e-9:
        눈.append(round(g, 10))
        g += 칸
    return 눈, 밑, 위


def 스트림(표들, 제목="", 바닥0=True, 원떼기=" 원"):
    """바닥0 이 거짓이면(지수 선 — 원가두선) 눈금이 값의 최소에서 선다(막대가 아니라 선이라 0 을 지키지 않는다)."""
    if not 표들:
        return ""
    머리, 줄들 = 표들[0]
    x머리 = [_맑게(h) for h in 머리[1:]]
    판들 = _판들(줄들)
    if not 판들:
        return ""
    n = len(x머리)
    끝글들 = ["%s %s" % (계, g.replace(원떼기, "")) for _p, 계들 in 판들 for 계, vs, gs in 계들 if 계 != "실적"
             for g in [next((gs[i] for i in range(len(vs) - 1, -1, -1) if vs[i] is not None), "")]]
    # 왼쪽 여백은 가장 긴 눈금 글을 품는다(「10,000」 같은 다섯 자리 눈금이 그림 밖으로 나갔다)
    눈글들 = []
    for _p, 계들 in 판들:
        값들 = [v for _s, vs, _g in 계들 for v in vs if v is not None]
        if 값들:
            단 = _단위말(_p, [g for _s, _v, gs in 계들 for g in gs])
            눈, _밑, _위 = _축(min(값들 + [0.0]) if min(값들) < 0 else 0.0, max(값들), 3) if 바닥0 else _선축(min(값들), max(값들))
            눈글들 += [_눈글(g, 단) for g in 눈]
    W, l = 360, max(38, int(max([_폭(x, 12.5) for x in 눈글들] + [0.0]) + 8))
    rr = max([_폭(x, 12.5) * 1.04 for x in 끝글들] + [60.0]) + 9         # v4e — 끝 이름이 그림 안에(값이 길면 여백이 118 을 넘어도 품는다 — 상한을 두면 긴 끝 이름이 그림 밖으로 나갔다)
    판높, 판틈, 위여백 = 112, 30, 24
    pw = W - l - rr
    H = 위여백 + len(판들) * (판높 + 판틈) + 30

    def X(i):
        return l + (pw * i / (n - 1) if n > 1 else pw / 2)
    s = ['<svg class="viz viz-stream" viewBox="0 0 %d %d" role="img" aria-label="%s" xmlns="http://www.w3.org/2000/svg">' % (W, H, _e(제목 or "그림"))]
    # 범례 — 선 모양과 이름(색만으로 가르지 않는다). 레터 v27 7단계 — 계열이 시나리오가 아니면(매출 · 매출원가 따위) 그 이름으로
    맞춤 = {}
    for _p, 계들 in 판들:
        for 계, _v, _g in 계들:
            if 계 not in _계열꼴 and 계 not in 맞춤 and len(맞춤) < 3:
                맞춤[계] = (("vz-s1", 0), ("vz-s2", 1), ("vz-s3", 2))[len(맞춤)]
    lx = l
    for 이, (cls, _k) in (list(맞춤.items()) if 맞춤 else (("기준", _계열꼴["기준"]), ("비관", _계열꼴["비관"]), ("낙관", _계열꼴["낙관"]))):
        s.append('<line x1="%d" x2="%d" y1="9" y2="9" class="%s"/>' % (lx, lx + 18, cls))
        s.append('<text x="%d" y="13" class="viz-tick">%s</text>' % (lx + 22, 이))
        lx += 22 + int(_폭(이, 12.5)) + 14
    if any(계 == "실적" for _p, 계들 in 판들 for 계, _v, _g in 계들):
        s.append('<circle cx="%d" cy="9" r="3.5" class="vz-act"/>' % (lx + 4))
        s.append('<text x="%d" y="13" class="viz-tick">실적</text>' % (lx + 12))
    for k, (판이름, 계들) in enumerate(판들):
        t = 위여백 + k * (판높 + 판틈) + 16
        h = 판높 - 16
        값들 = [v for _s, vs, _g in 계들 for v in vs if v is not None]
        if not 값들:
            continue
        단 = _단위말(판이름, [g for _s, _v, gs in 계들 for g in gs])
        눈, 밑, 위 = _축(min(값들 + [0.0]) if min(값들) < 0 else 0.0, max(값들), 3) if 바닥0 else _선축(min(값들), max(값들))

        def Y(v, t=t, h=h, 밑=밑, 위=위):
            return t + h * (1 - (v - 밑) / ((위 - 밑) or 1.0))
        돈 = _돈말([g for _s, _v, gs in 계들 for g in gs])               # 돈 판은 판 이름에 단위(눈금이 그 단위의 수다)
        판말 = 판이름 if (not 돈 or 돈 in 판이름) else (("%s, %s)" % (판이름[:-1], 돈)) if 판이름.endswith(")") else "%s(%s)" % (판이름, 돈))
        s.append('<text x="%d" y="%d" class="viz-label viz-strong" style="font-size:12.5px">%s</text>' % (l - 34, t - 12, _e(판말)))
        for g in 눈:
            s.append('<line x1="%d" x2="%.1f" y1="%.1f" y2="%.1f" class="viz-grid"/>' % (l, l + pw, Y(g), Y(g)))
            s.append('<text x="%d" y="%.1f" class="viz-tick" text-anchor="end" dominant-baseline="middle">%s</text>' % (l - 4, Y(g), _눈글(g, 단)))
        끝들 = []
        for 계, vs, gs in 계들:
            cls, 순 = _계열꼴.get(계) or 맞춤.get(계, ("vz-s1", 0))
            pts = [(X(i), Y(v)) for i, v in enumerate(vs) if v is not None]
            if not pts:
                continue
            if 계 == "실적":
                for (x, y), (i, v) in zip(pts, [(i, v) for i, v in enumerate(vs) if v is not None]):
                    s.append('<circle cx="%.1f" cy="%.1f" r="3.5" class="vz-act"><title>%s 실적 %s</title></circle>' % (x, y, _e(x머리[i]), _e(gs[i])))
                continue
            s.append('<polyline points="%s" class="%s"/>' % (" ".join("%.1f,%.1f" % p for p in pts), cls))
            for i, v in enumerate(vs):
                if v is not None:
                    s.append('<circle cx="%.1f" cy="%.1f" r="7" class="viz-hit"><title>%s %s %s</title></circle>' % (X(i), Y(v), _e(x머리[i]), 계, _e(gs[i])))
            i끝 = max(i for i, v in enumerate(vs) if v is not None)
            끝들.append((계, Y(vs[i끝]), 순, gs[i끝]))
        자리 = _비켜놓기([(y, 순, 13) for _c, y, 순, _g in 끝들], 1, t - 4, t + h + 8)
        for (계, y0, _순, 글), y in zip(끝들, 자리):
            s.append('<text x="%.1f" y="%.1f" class="viz-tick%s" dominant-baseline="middle">%s %s</text>' % (
                l + pw + 5, y, " viz-strong" if 계 == "기준" else "", 계, _e(글.replace(원떼기, ""))))
        if k == len(판들) - 1:
            for x, 줄, 글 in _x축글([X(i) for i in range(n)], x머리, 12.5, 2, l + pw + 4):
                s.append('<text x="%.1f" y="%.1f" class="viz-tick" text-anchor="middle" style="font-size:12.5px">%s</text>' % (x, t + h + (18 if 줄 == 1 else 31), _e(글)))
    s.append("</svg>")
    return "".join(s)


def 쌓기(표들, 제목=""):
    if not 표들:
        return ""
    머리, 줄들 = 표들[0]
    x머리 = [_맑게(h) for h in 머리[1:]]
    n = len(x머리)
    칸들 = [(_맑게(r[0]), [수읽기(c) for c in r[1:]], [_맑게(c) for c in r[1:]]) for r in 줄들 if r and not _맑게(r[0]).endswith("(선)")]
    선들 = [(re.sub(r"\s*\(선\)$", "", _맑게(r[0])), [수읽기(c) for c in r[1:]], [_맑게(c) for c in r[1:]]) for r in 줄들 if r and _맑게(r[0]).endswith("(선)")]
    if not 칸들 or n < 2:
        return ""
    위들, 아래들 = [], []
    for i in range(n):
        양 = sum(v[i] for _n2, v, _g in 칸들 if v[i] is not None and v[i] > 0)
        음 = sum(v[i] for _n2, v, _g in 칸들 if v[i] is not None and v[i] < 0)
        위들.append(양)
        아래들.append(음)
    for _n2, v, _g in 선들:
        위들 += [x for x in v if x is not None]
        아래들 += [x for x in v if x is not None]
    단 = _단위말("", [g for _n2, _v, gs in 칸들 + 선들 for g in gs])
    퍼 = _퍼말([g for _n2, _v, gs in 칸들 + 선들 for g in gs])         # 칸 글이 모두 % · %p 면 눈금 글에도 단위(동인 분해 · 매출 대비 비중)
    눈, 밑, 위 = _축(min(아래들 + [0.0]), max(위들 + [0.0]), 4)
    W, t, b = 360, 26, 40
    l = max(36.0, max(_폭(_눈글(g, 단) + 퍼, 12.5) * 1.04 for g in 눈) + 9)        # v4e — 눈금 글이 그림 안에
    끝이름 = [이 for 이, *_r in 칸들 + 선들]
    끝다 = max([_폭(x, 12.5) * 1.04 for x in 끝이름] + [0.0]) <= 120        # v4e — 끝 이름이 한 줄에 들 때만 막대 옆에(아니면 범례가 맡는다)
    rr = (max([_폭(x, 12.5) * 1.04 for x in 끝이름] + [40.0]) + 12) if 끝다 else 14.0
    범례 = []                                                # 범례 — 이름 폭대로 흘려 놓고 넘치면 다음 줄, 한 줄보다 긴 이름은 접는다(v4e)
    lx, ly = float(l), 4.0
    for k, (이, _v, _g) in enumerate(칸들 + 선들):
        줄 = _접기폭(이, W - 4 - l - 15, 12.5, 쪼갬=True) or [이]       # 긴 낱말도 글자 사이에서 접어 그림 안에
        w = 15 + max(_폭(z, 12.5) for z in 줄) * 1.04 + 14
        if lx + w > W - 4 and lx > l:
            lx, ly = float(l), ly + 17
        범례.append((k, 줄, lx, ly))
        lx += w
        if len(줄) > 1:
            lx, ly = float(l), ly + 17 * len(줄)
    t += ly + 13
    돈 = _돈말([g for _n2, _v, gs in 칸들 + 선들 for g in gs])          # 돈 그림은 눈금 위에 「단위: …」(가치 그림과 같은 꼴)
    H = t + 190 + b
    ph = H - t - b
    pw = W - l - rr
    칸폭 = pw / n

    def X(i):
        return l + 칸폭 * (i + 0.5)

    def Y(v):
        return t + ph * (1 - (v - 밑) / ((위 - 밑) or 1.0))
    s = ['<svg class="viz viz-stack" viewBox="0 0 %d %d" role="img" aria-label="%s" xmlns="http://www.w3.org/2000/svg">' % (W, H, _e(제목 or "그림"))]
    for k, 줄, x0, y0 in 범례:                              # 범례 — 칸마다 견본과 이름
        if k < len(칸들):
            s.append('<rect x="%.1f" y="%.1f" width="11" height="9" rx="2" class="vz-c%d"/>' % (x0, y0 + 2, k % 6 + 1))
        else:
            s.append('<line x1="%.1f" x2="%.1f" y1="%.1f" y2="%.1f" class="vz-ln"/>' % (x0, x0 + 11, y0 + 7, y0 + 7))
        for j, z in enumerate(줄):
            s.append('<text x="%.1f" y="%.1f" class="viz-tick">%s</text>' % (x0 + 15, y0 + 10 + 17 * j, _e(z)))
    if 돈:
        s.append('<text x="4" y="%.1f" class="viz-tick">단위: %s</text>' % (t - 13, _e(돈)))
    for g in 눈:
        s.append('<line x1="%d" x2="%.1f" y1="%.1f" y2="%.1f" class="%s"/>' % (l, l + pw, Y(g), Y(g), "viz-zero" if g == 0 and 밑 < 0 else "viz-grid"))
        s.append('<text x="%d" y="%.1f" class="viz-tick" text-anchor="end" dominant-baseline="middle">%s</text>' % (l - 4, Y(g), _눈글(g, 단) + 퍼))
    끝칸 = []
    for i in range(n):
        양, 음 = 0.0, 0.0
        bw = min(30.0, 칸폭 * 0.66)
        for k, (이, v, gs) in enumerate(칸들):
            x = v[i]
            if x is None or x == 0:
                continue
            if x > 0:
                a, b2 = 양, 양 + x
                양 = b2
            else:
                a, b2 = 음 + x, 음
                음 = a
            y1, y2 = sorted((Y(a), Y(b2)))
            s.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" class="vz-c%d"><title>%s %s %s</title></rect>' % (
                X(i) - bw / 2, y1, bw, max(y2 - y1, .6), k % 6 + 1, _e(x머리[i]), _e(이), _e(gs[i])))
            if i == n - 1:
                끝칸.append((이, (y1 + y2) / 2, k, gs[i]))
    for 이, v, gs in 선들:
        pts = [(X(i), Y(x)) for i, x in enumerate(v) if x is not None]
        if len(pts) >= 2:
            s.append('<polyline points="%s" class="vz-ln"/>' % " ".join("%.1f,%.1f" % p for p in pts))
        for (x, y), i in zip(pts, [i for i, x in enumerate(v) if x is not None]):
            s.append('<circle cx="%.1f" cy="%.1f" r="3" class="vz-ln-dot"><title>%s %s %s</title></circle>' % (x, y, _e(x머리[i]), _e(이), _e(gs[i])))
        if pts:
            끝칸.append((이, pts[-1][1], 99, gs[len(gs) - 1]))
    if not 끝다:
        끝칸 = []
    끝줄 = [_접기폭(이, rr - 10, 12.5) for 이, _y, _k, _g in 끝칸]
    자리 = _비켜놓기([(y, 0 if k == 99 else 1, 14 * len(z)) for (_i, y, k, _g), z in zip(끝칸, 끝줄)], 1, t, t + ph)
    for (이, y0, k, 글), y, z in zip(끝칸, 자리, 끝줄):
        if abs(y - y0) > 2:
            s.append('<line x1="%.1f" x2="%.1f" y1="%.1f" y2="%.1f" class="viz-leader"/>' % (l + pw - 2, l + pw + 3, y0, y))
        for j, g in enumerate(z):
            s.append('<text x="%.1f" y="%.1f" class="viz-tick%s" dominant-baseline="middle">%s</text>' % (
                l + pw + 5, y + 14 * (j - (len(z) - 1) / 2.0), " viz-strong" if k == 99 else "", _e(g)))
    for x, 줄, 글 in _x축글([X(i) for i in range(n)], x머리, 12.5, 2, l + pw):
        s.append('<text x="%.1f" y="%.1f" class="viz-tick" text-anchor="middle" style="font-size:12.5px">%s</text>' % (x, H - b + (18 if 줄 == 1 else 31), _e(글)))
    s.append("</svg>")
    return "".join(s)








def 시장막대(표들, 제목=""):
    """해마다의 시장 크기 가로 막대(그림 「시장크기」. `레터추정표.시장그림`). 「7조 1,244억원」 처럼 단위가 둘인 글을 읽고, 막대 옆 글은 원고 글 그대로다."""
    import 레터추정표                                         # noqa: PLC0415
    항 = [(_맑게(r[0]), 레터추정표.큰수(_맑게(r[1])), _맑게(r[1])) for r in (표들[0][1] if 표들 else []) if len(r) >= 2]
    if len(항) < 2 or any(v is None for _i, v, _g in 항) or max(v for _i, v, _g in 항) <= 0:      # 단위를 못 읽는 칸이 있으면 세우지 않는다
        return ""
    W, 크, 줄높 = 360, 12.5, 26                              # 값 글이 길어(「7조 1,244억원」) 글 폭만큼 오른쪽을 비운다
    l = max(_폭(이, 크) for 이, _v, _g in 항) * 1.06 + 10
    r = max(_폭(g, 크) for _i, _v, g in 항) * 1.06 + 12
    큰, H = max(v for _i, v, _g in 항), 줄높 * len(항) + 8
    s = ['<svg class="viz viz-fab" viewBox="0 0 %d %d" role="img" aria-label="%s" xmlns="http://www.w3.org/2000/svg">' % (W, H, _e(제목 or "그림"))]
    for i, (이, v, g) in enumerate(항):
        y, w = 4 + 줄높 * i, max((W - l - r) * v / 큰, 1.0)
        s.append('<text x="4" y="%.1f" class="viz-label" dominant-baseline="middle">%s</text>' % (y + 줄높 / 2, _e(이)))
        s.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%d" rx="2" class="viz-bar"/>' % (l, y + 5, w, 줄높 - 10))
        s.append('<text x="%.1f" y="%.1f" class="viz-label" dominant-baseline="middle">%s</text>' % (l + w + 6, y + 줄높 / 2, _e(g)))
    return "".join(s) + "</svg>"






def 곡선(표들, 제목=""):
    if not 표들:
        return ""
    머리, 줄들 = 표들[0]
    계열 = [_맑게(h) for h in 머리[1:]]
    xs = [수읽기(r[0]) for r in 줄들]
    ys = [[수읽기(c) for c in r[1:]] for r in 줄들]
    if len(xs) < 3 or any(x is None for x in xs):
        return ""
    선들 = []
    if len(표들) > 1:
        m2, r2 = 표들[1]
        for r in r2:
            선들.append((_맑게(r[0]), [수읽기(c) for c in r[1:]], [_맑게(c) for c in r[1:]]))
    세로 = []                                                  # 셋째 표(있으면): 세로선(이름 · 가로축 값 — 「종가」 의 자리)
    if len(표들) > 2:
        for r in 표들[2][1]:
            if len(r) >= 2 and 수읽기(r[1]) is not None:
                세로.append((_맑게(r[0]), 수읽기(r[1]), _맑게(r[1])))
    모든 = [v for r in ys for v in r if v is not None] + [v for _n2, vs, _g in 선들 for v in vs if v is not None]
    구이 = [re.sub(r"\s*정상 수준$", "", 이) for 이 in 계열]          # 끝 이름 — 구분 이름(「범용 DRAM」) · 가로선은 「범용 DRAM 기준 91」
    끝글 = 구이 + ["%s 기준 %s" % (구이[k] if k < len(구이) else "", g) for _n2, vs, gs in 선들 for k, g in enumerate(gs) if k < len(vs) and vs[k] is not None]
    밑0 = min(모든) if (세로 and min(모든) > 0 and min(모든) > 0.5 * max(모든)) else 0.0      # 세로선 판(증가율 경로의 역산 곡선)은 값 가까이에서 연다
    눈, 밑, 위 = _가까운축(min(모든), max(모든)) if 밑0 else _축(min(0.0, min(모든)), max(모든), 4)     # 음수 값이면 축이 0 아래로 연다(선 · 끝 이름이 그림 밖으로 나가지 않게)
    W = 360
    세로줄 = []                                                # 세로선 이름 줄(그림 위 띠) — 한 줄에 안 들면 이름 · 값 두 줄로 접는다
    for k, (이, v, g) in enumerate(세로):
        글 = "%s %s" % (이, g)
        세로줄 += [(k, 글)] if _폭(글, 12.5) <= W - 8 else [(k, x) for x in (이, g)]
    t, b = 14 + 16 * len(세로줄), 34
    가로글 = [_맑게(r[0]).replace(" 원", "") for r in 줄들]       # 가로축 눈금 글 — 왼쪽 끝 글의 반폭을 왼 여백이, 오른끝 글 반폭과 축 이름 「주가」 를 오른 여백이 품는다
    가반 = max([_폭(g, 12.5) / 2.0 for g in 가로글] + [0.0])
    l = max(34, int(max([_폭(_눈금수(g), 12.5) for g in 눈] + [0.0]) + 8), int(math.ceil(가반 + 4)))     # 눈금 글이 그림 안에(스트림과 같은 병)
    rr = max(max([_폭(x, 12.5) * 1.04 for x in 끝글] + [40.0]) + 10,       # v4e — 끝 이름이 그림 밖으로 나가지 않게
             가반 + 6 + _폭("주가", 12.5) + 4)
    H = 230 + 16 * len(세로줄)
    pw, ph = W - l - rr, H - t - b
    x0, x1 = min(xs + [v for _n2, v, _g in 세로]), max(xs + [v for _n2, v, _g in 세로])

    def X(v):
        return l + pw * (v - x0) / ((x1 - x0) or 1.0)

    def Y(v):
        return t + ph * (1 - (v - 밑) / ((위 - 밑) or 1.0))
    s = ['<svg class="viz viz-curve" viewBox="0 0 %d %d" role="img" aria-label="%s" xmlns="http://www.w3.org/2000/svg">' % (W, H, _e(제목 or "그림"))]
    for g in 눈:
        s.append('<line x1="%d" x2="%.1f" y1="%.1f" y2="%.1f" class="viz-grid"/>' % (l, l + pw, Y(g), Y(g)))
        s.append('<text x="%d" y="%.1f" class="viz-tick" text-anchor="end" dominant-baseline="middle">%s</text>' % (l - 4, Y(g), _눈금수(g)))
    끝 = []
    for k, 이 in enumerate(계열):
        pts = [(X(xs[i]), Y(ys[i][k])) for i in range(len(xs)) if k < len(ys[i]) and ys[i][k] is not None]
        cls = ("vz-s1", "vz-s2", "vz-s3")[k % 3]
        if len(pts) >= 2:
            s.append('<polyline points="%s" class="%s"/>' % (" ".join("%.1f,%.1f" % p for p in pts), cls))
            for i in range(len(xs)):
                if k < len(ys[i]) and ys[i][k] is not None:
                    s.append('<circle cx="%.1f" cy="%.1f" r="7" class="viz-hit"><title>주가 %s · %s %s</title></circle>' % (
                        X(xs[i]), Y(ys[i][k]), _e(_맑게(줄들[i][0])), _e(이), _e(_맑게(줄들[i][k + 1]))))
            끝.append((구이[k], pts[-1][1], k))
    for 이, vs, gs in 선들:
        for k, v in enumerate(vs):
            if v is None:
                continue
            s.append('<line x1="%d" x2="%.1f" y1="%.1f" y2="%.1f" class="vz-ref vz-ref%d"><title>%s %s %s</title></line>' % (
                l, l + pw, Y(v), Y(v), k % 3 + 1, _e(이), _e(계열[k] if k < len(계열) else ""), _e(gs[k])))
            끝.append(("%s 기준 %s" % (구이[k] if k < len(구이) else "", gs[k]), Y(v), 10 + k))
    자리 = _비켜놓기([(y, 0 if k < 10 else 1, 13) for _n2, y, k in 끝], 1, t, t + ph)
    for (이, y0, k), y in zip(끝, 자리):
        s.append('<text x="%.1f" y="%.1f" class="viz-tick%s" dominant-baseline="middle">%s</text>' % (l + pw + 5, y, " viz-strong" if k < 10 else "", _e(이)))
    for k, (이, v, g) in enumerate(세로):                       # 세로선 — 그 가로축 값(종가)의 자리 · 이름은 그림 위 띠에(선 · 곡선을 덮지 않게)
        xx = X(v)
        s.append('<line x1="%.1f" x2="%.1f" y1="%.1f" y2="%.1f" class="vz-ref vz-ref2"><title>%s %s</title></line>' % (xx, xx, t, t + ph, _e(이), _e(g)))
    for j, (k, 글) in enumerate(세로줄):
        w = _폭(글, 12.5)
        cx = min(max(X(세로[k][1]), 4 + w / 2.0), W - 4 - w / 2.0)
        s.append('<text x="%.1f" y="%d" class="viz-tick viz-strong" text-anchor="middle">%s</text>' % (cx, 12 + 16 * j, _e(글)))
    걸 = max(1, int(math.ceil(len(xs) / 5.0)))
    간 = pw * (max(xs) - min(xs)) / (((x1 - x0) or 1.0) * max(1, len(xs) - 1))            # 눈금 글 사이 평균 간격 — 글이 길면(「72.21달러」) 더 솎는다
    if 간 > 0:
        걸 = max(걸, int(math.ceil((max(_폭(_맑게(r[0]).replace(" 원", ""), 12.5) for r in 줄들) + 6) / 간)))
    끝글x = l
    for i, x in enumerate(xs):
        if i % 걸 == 0:
            g = _맑게(줄들[i][0]).replace(" 원", "")
            s.append('<text x="%.1f" y="%d" class="viz-tick" text-anchor="middle" style="font-size:12.5px">%s</text>' % (X(x), H - b + 18, _e(g)))
            끝글x = X(x) + _폭(g, 12.5) / 2.0
    s.append('<text x="%.1f" y="%d" class="viz-tick">주가</text>' % (max(l + pw + 5, 끝글x + 6), H - b + 18))     # v4f — 축 이름은 눈금 줄의 오른끝에(가운데 눈금 글 밑에 붙으면 「175만 주가」 로 읽혔다)
    s.append("</svg>")
    return "".join(s)


def _가까운축(lo, hi, 칸수=4):
    """0 을 품지 않는 축(값 가까이에서 연다 — 역산 곡선): 깔끔한 간격의 눈금과 그 범위를 조금 넓힌 끝."""
    폭 = (hi - lo) or abs(hi) or 1.0
    날 = 폭 / 칸수
    자 = 10 ** math.floor(math.log10(날))
    칸 = next(자 * k for k in (1, 2, 2.5, 5, 10) if 자 * k >= 날 - 1e-12)
    아 = math.floor(lo / 칸 + 1e-9) * 칸
    위 = math.ceil(hi / 칸 - 1e-9) * 칸
    n = int(round((위 - 아) / 칸))
    return [round(아 + 칸 * i, 10) for i in range(n + 1)], 아 - 0.04 * (위 - 아), 위 + 0.04 * (위 - 아)


def _분포끝글(xa, xb, y, 왼글, 오글, 왼끝, W, 크):
    """분포 띠 아래 10% · 90% 글(1.1.19). 띠가 두 글 폭보다 좁으면(이 평가의 점이 분포 밖 멀리 서 축이 늘면) 두 글이 겹친다 —
    그때는 「10%~90%」 한 글로 묶고, 그림 안에 들어가게 띠 왼끝(넘치면 띠 오른끝 · 그래도 넘치면 그림 오른끝)에 맞춘다. 폭은 그림검사 ② 와 같은 어림(`_폭`)."""
    틀 = '<text x="%.1f" y="%.1f" class="viz-tick" text-anchor="%s" dominant-baseline="middle">%s</text>'
    if xb - xa >= _폭(왼글, 크) + _폭(오글, 크) + 6:
        return [틀 % (xa, y, "start", _e(왼글)), 틀 % (xb, y, "end", _e(오글))]
    글 = "%s~%s" % (왼글, 오글)
    w = _폭(글, 크)
    if xa + w <= W - 2:
        return [틀 % (xa, y, "start", _e(글))]
    if xb - w >= 왼끝:
        return [틀 % (xb, y, "end", _e(글))]
    return [틀 % (W - 2, y, "end", _e(글))]


def 분포자리(표들, 제목=""):
    """그림 「분포자리」 — 가정 칸이 같은 집단 회사들의 분포에서 서는 자리.
    표: 항목 · 집단 · 10% · 25% · 50% · 75% · 90% · 기준 첫 · 기준 끝. 줄마다 띠(10~90% — 맥락) · 진한 띠(25~75%) · 중앙값 눈금 · 이 평가의 점 둘(첫 · 끝).
    줄마다 제 눈금(항목이 달라 한 축으로 못 놓는다). 숫자는 표의 글 그대로(장부의 글)."""
    if not 표들:
        return ""
    머리, 줄들 = 표들[0]
    줄들 = [[_맑게(c) for c in r] for r in 줄들 if r and len(r) >= 9 and _맑게(r[0])]
    if not 줄들:
        return ""
    W, lx, x0, x1 = 360, 4, 128, 346
    줄높, 크 = 46, 12.5
    H = 12 + 줄높 * len(줄들) + 6
    s = ['<svg class="viz viz-dist" viewBox="0 0 %d %d" role="img" aria-label="%s" xmlns="http://www.w3.org/2000/svg">' % (W, H, _e(제목 or "같은 집단에서 서는 자리"))]
    for n, r in enumerate(줄들):
        항, 집 = r[0], r[1]
        q = [수읽기(c) for c in r[2:7]]
        첫, 끝 = 수읽기(r[7]), 수읽기(r[8])
        y = 12 + 줄높 * n + 22
        s.append('<text x="%d" y="%.1f" class="viz-name" dominant-baseline="middle">%s</text>' % (lx, y - 8, _e(_접기폭(항, 118, 크)[0] if _접기폭(항, 118, 크) else 항)))
        집줄 = _접기폭(집, x0 - lx - 10, 12) or [집]        # 집단 이름이 길면(「같은 규모(…)(n곳)」) 두 줄로 — 띠를 덮지 않게(그림검사 ② · ⑤)
        집줄 = 집줄[:1] + ([" ".join(집줄[1:])] if len(집줄) > 1 else [])
        for k, t in enumerate(집줄):
            s.append('<text x="%d" y="%.1f" class="viz-tick" dominant-baseline="middle">%s</text>' % (lx, y + 8 + 12 * k, _e(t)))
        값들 = [v for v in q + [첫, 끝] if v is not None]
        if len(값들) < 3 or None in q:
            continue
        lo, hi = min(값들), max(값들)
        폭 = (hi - lo) or abs(hi) or 1.0
        lo, hi = lo - 0.08 * 폭, hi + 0.08 * 폭

        def X(v):
            return x0 + (x1 - x0) * (v - lo) / (hi - lo)
        s.append('<rect x="%.1f" y="%.1f" width="%.1f" height="12" rx="2" class="vz-band-ctx"><title>10~90%%: %s~%s</title></rect>' % (X(q[0]), y - 6, max(X(q[4]) - X(q[0]), 1.5), _e(r[2]), _e(r[6])))
        s.append('<rect x="%.1f" y="%.1f" width="%.1f" height="12" rx="2" class="vz-iqr"><title>25~75%%: %s~%s</title></rect>' % (X(q[1]), y - 6, max(X(q[3]) - X(q[1]), 1.5), _e(r[3]), _e(r[5])))
        s.append('<line x1="%.1f" x2="%.1f" y1="%.1f" y2="%.1f" class="vz-med"><title>중앙값 %s</title></line>' % (X(q[2]), X(q[2]), y - 8, y + 8, _e(r[4])))
        s += _분포끝글(X(q[0]), X(q[4]), y + 17, r[2], r[6], x0, W, 크)
        같음 = 첫 is not None and 끝 is not None and abs(X(첫) - X(끝)) < 3.0        # 첫 · 끝이 같은 값이면 점 하나(가려진 점을 만들지 않는다 — 검사 ④)
        if 첫 is not None and not 같음:
            s.append('<circle cx="%.1f" cy="%.1f" r="4" class="vz-dot-hollow"><title>기준 첫 예측 %s</title></circle>' % (X(첫), y, _e(r[7])))
        if 끝 is not None:
            s.append('<circle cx="%.1f" cy="%.1f" r="4.5" class="vz-dot-flag"><title>기준 %s예측 %s</title></circle>' % (X(끝), y, "첫 · 마지막 " if 같음 else "마지막 ", _e(r[8])))
            앵 = "end" if X(끝) > (x0 + x1) / 2 else "start"
            s.append('<text x="%.1f" y="%.1f" class="viz-tick viz-strong" text-anchor="%s" dominant-baseline="middle">%s</text>' % (X(끝) + (-7 if 앵 == "end" else 7), y - 13, 앵, _e(r[8])))
    s.append("</svg>")
    return "".join(s)


def _범례(이름들, 견본, 왼, W, 크=12.5, 견폭=15):
    """범례 — 이름마다 견본(svg 조각을 내는 함수(x, y))과 이름을 폭대로 흘려 놓고 넘치면 다음 줄. → (svg 조각들, 마지막 줄의 y)."""
    s, lx, ly = [], float(왼), 4.0
    for 이, f in zip(이름들, 견본):
        줄 = _접기폭(이, W - 4 - 왼 - 견폭, 크, 쪼갬=True) or [이]       # 왼끝(왼)에서 시작하는 줄이 그림 안에
        w = 견폭 + max(_폭(z, 크) for z in 줄) * 1.04 + 14
        if lx + w > W - 4 and lx > 왼:
            lx, ly = float(왼), ly + 17
        s.append(f(lx, ly))
        for j, z in enumerate(줄):
            s.append('<text x="%.1f" y="%.1f" class="viz-tick">%s</text>' % (lx + 견폭, ly + 10 + 17 * j, _e(z)))
        lx += w
        if len(줄) > 1:
            lx, ly = float(왼), ly + 17 * len(줄)
    return s, ly


def 가로쌓기(표들, 제목=""):
    """가로로 쌓은 막대(그림 「WACC」 — 자본비용을 쌓은 셈) — 표: 막대 · 칸 · 값. 「합계」 칸은 막대 끝의 글이다. 칸 이름이 같으면 막대가 달라도
    같은 색(무위험이자율 따위). 막대 아래에 그 막대의 셈(「4.22% + 3.52% = 7.74%」 — 표의 글)을 적는다. 0 이하의 칸은 막대에 싣지 않는다(셈 글에는 남는다)."""
    if not 표들:
        return ""
    _m, 줄들 = 표들[0]
    막대 = []
    for r in 줄들:
        if len(r) < 3:
            continue
        이, 칸, 글 = _맑게(r[0]), _맑게(r[1]), _맑게(r[2])
        if not 이 or not 칸:
            continue
        if not 막대 or 막대[-1][0] != 이:
            막대.append([이, [], None])
        v = 수읽기(글)
        if 칸 == "합계":
            막대[-1][2] = (v, 글)
        elif v is not None:
            막대[-1][1].append((칸, v, 글))
    막대 = [b for b in 막대 if b[1]]
    if not 막대:
        return ""
    칸이름 = list(dict.fromkeys(칸 for _b, 칸들, _t in 막대 for 칸, v, _g in 칸들 if v > 0))
    색 = {이: k % 6 + 1 for k, 이 in enumerate(칸이름)}
    W = 360
    끝글 = [(t[1] if t else "") for _b, _c, t in 막대]
    rr = max([_폭(g, 12.5) * 1.04 + 12 for g in 끝글] + [24.0])
    x0, x1 = 4.0, W - rr
    합들 = [sum(v for _c, v, _g in 칸들 if v > 0) for _b, 칸들, _t in 막대] + [t[0] for _b, _c, t in 막대 if t and t[0] is not None]
    최대 = max(합들 + [1e-12])

    def X(v):
        return x0 + (x1 - x0) * v / 최대
    범, ly = _범례(칸이름, [(lambda x, y, k=색[이]: '<rect x="%.1f" y="%.1f" width="11" height="9" rx="2" class="vz-c%d"/>' % (x, y + 2, k)) for 이 in 칸이름], x0, W)
    셈들 = []
    for _b, 칸들, 합 in 막대:
        셈 = " + ".join(g for _c, _v, g in 칸들) + ((" = " + 합[1]) if 합 else "")
        셈들.append(_접기폭(셈, W - 8, 12.5) or [셈])
    t = ly + 34
    높들 = [44 + 15 * len(z) for z in 셈들]
    H = int(t + sum(높들) - 12)
    s = ['<svg class="viz viz-hstack" viewBox="0 0 %d %d" role="img" aria-label="%s" xmlns="http://www.w3.org/2000/svg">' % (W, H, _e(제목 or "그림"))]
    s += 범
    y = t
    for (이, 칸들, 합), 셈, h in zip(막대, 셈들, 높들):
        s.append('<text x="%.1f" y="%.1f" class="viz-label viz-strong" style="font-size:12.5px">%s</text>' % (x0, y, _e(이)))
        누 = 0.0
        for 칸, v, g in 칸들:
            if v <= 0:
                continue
            s.append('<rect x="%.1f" y="%.1f" width="%.1f" height="16" class="vz-c%d"><title>%s %s %s</title></rect>' % (
                X(누), y + 6, max(X(누 + v) - X(누), 1.0), 색[칸], _e(이), _e(칸), _e(g)))
            누 += v
        if 합:
            s.append('<text x="%.1f" y="%.1f" class="viz-tick viz-strong" dominant-baseline="middle">%s</text>' % (X(max(누, 합[0] or 0.0)) + 6, y + 14, _e(합[1])))
        for j, z in enumerate(셈):
            s.append('<text x="%.1f" y="%.1f" class="viz-tick">%s</text>' % (x0, y + 38 + 15 * j, _e(z)))
        y += h
    s.append("</svg>")
    return "".join(s)


def 표본(표들, 제목=""):
    """표본 점(그림 「표본」 — 유사기업 베타 따위) — 표: 이름 · 값. 줄마다 점 하나, 「(선)」 으로 끝나는 줄은 세로 기준선(대표값 · 채택값 —
    이름은 그림 위 띠에 줄마다). 한 눈금(표본의 단위가 같다)."""
    if not 표들:
        return ""
    _m, 줄들 = 표들[0]
    점 = [(_맑게(r[0]), 수읽기(r[1]), _맑게(r[1])) for r in 줄들 if len(r) >= 2 and not _맑게(r[0]).endswith("(선)")]
    선 = [(re.sub(r"\s*\(선\)$", "", _맑게(r[0])), 수읽기(r[1]), _맑게(r[1])) for r in 줄들 if len(r) >= 2 and _맑게(r[0]).endswith("(선)")]
    점 = [x for x in 점 if x[1] is not None]
    선 = [x for x in 선 if x[1] is not None]
    if len(점) < 2:
        return ""
    W, lx, 크 = 360, 4, 12.5
    값폭 = max(_폭(g, 크) for _n2, _v, g in 점) * 1.04
    px0, px1 = 136.0, W - 4 - 값폭 - 12
    vs = [v for _n2, v, _g in 점 + 선]
    lo, hi = min(vs), max(vs)
    폭 = (hi - lo) or abs(hi) or 1.0
    lo, hi = lo - 0.08 * 폭, hi + 0.08 * 폭

    def X(v):
        return px0 + (px1 - px0) * (v - lo) / (hi - lo)
    위 = 12 + 16 * len(선) + 6
    줄 = [_접기폭(n2, px0 - lx - 10, 12) or [n2] for n2, _v, _g in 점]
    높 = [max(24, 14 * len(z) + 8) for z in 줄]
    H = int(위 + sum(높) + 8)
    s = ['<svg class="viz viz-sample" viewBox="0 0 %d %d" role="img" aria-label="%s" xmlns="http://www.w3.org/2000/svg">' % (W, H, _e(제목 or "그림"))]
    for k, (n2, v, g) in enumerate(선):
        xx = X(v)
        s.append('<line x1="%.1f" x2="%.1f" y1="%d" y2="%d" class="vz-ref vz-ref%d"><title>%s %s</title></line>' % (xx, xx, 위 - 2, H - 4, (k + 1) % 3 + 1, _e(n2), _e(g)))
        글 = "%s %s" % (n2, g)
        w = _폭(글, 크)
        cx = min(max(xx, lx + w / 2.0), W - 4 - w / 2.0)
        s.append('<text x="%.1f" y="%d" class="viz-tick viz-strong" text-anchor="middle">%s</text>' % (cx, 12 + 16 * k, _e(글)))
    y = 위
    for (n2, v, g), z, h in zip(점, 줄, 높):
        가 = y + h / 2.0
        for j, tt in enumerate(z):
            s.append('<text x="%d" y="%.1f" class="viz-name" dominant-baseline="middle">%s</text>' % (lx, 가 + 14 * (j - (len(z) - 1) / 2.0), _e(tt)))
        s.append('<line x1="%.1f" x2="%.1f" y1="%.1f" y2="%.1f" class="viz-grid"/>' % (px0, px1, 가, 가))
        s.append('<circle cx="%.1f" cy="%.1f" r="4.5" class="vz-dot-acc"><title>%s %s</title></circle>' % (X(v), 가, _e(n2), _e(g)))
        s.append('<text x="%d" y="%.1f" class="viz-tick viz-value" text-anchor="end" dominant-baseline="middle">%s</text>' % (W - 4, 가, _e(g)))
        y += h
    s.append("</svg>")
    return "".join(s)




def _자리꼴(이름):
    """범위띠 점의 꼴 — (순위, 갈래, 반지름): 가격 · 종가 = 대비색(가장 위) · 기준 · 채택 · 마지막 · 끝 = 초점색 · 첫 = 빈 점 · 그 밖 = 맥락색 작은 점."""
    if "가격" in 이름 or "종가" in 이름:
        return 3, "vz-dot-flag", 4.5
    if "첫" in 이름:
        return 1, "vz-dot-hollow", 4.0
    if any(w in 이름 for w in ("기준", "채택", "마지막", "끝", "이 평가")):
        return 2, "vz-dot-acc", 4.5
    return 0, "vz-dot-ctx", 3.5


_띠꼴 = ("vz-band-ctx", "vz-iqr", "vz-band-out")


def 범위띠(표들, 제목=""):
    """가정 칸이 범위의 어디에 서나(그림 「범위띠」 · 「역산자」) — 표: 항목 · 「○○ 아래」 · 「○○ 위」 짝(띠) · 그 밖의 열(점).
    띠는 짝마다 한 겹(첫째 회색 면 · 둘째 초점색 테두리 면 · 셋째 점선 테두리), 점은 열 이름으로 꼴을 고른다(`_자리꼴`). 줄마다 제 눈금(항목의
    단위가 다르다). 같은 자리에 겹치는 점은 순위가 높은 것만 그린다(가려진 점을 만들지 않는다 — 검사 ④). 점 글은 초점 · 대비 점에만(괄호 덧말은 뗀다)."""
    if not 표들:
        return ""
    머리, 줄들 = 표들[0]
    열 = [_맑게(h) for h in 머리[1:]]
    띠, 점 = [], []
    i = 0
    while i < len(열):
        if 열[i].endswith(" 아래") and i + 1 < len(열) and 열[i + 1] == 열[i][:-3] + " 위":
            띠.append((열[i][:-3], i, i + 1))
            i += 2
        else:
            점.append((열[i], i))
            i += 1
    줄들 = [[_맑게(c) for c in r] for r in 줄들 if r and _맑게(r[0])]
    if not 줄들 or not (띠 or len(점) >= 2):
        return ""
    W, lx, x0, x1, 크 = 360, 4, 132, 346, 12.5
    견 = [(lambda x, y, k=k: '<rect x="%.1f" y="%.1f" width="13" height="9" rx="2" class="%s"/>' % (x, y + 2, _띠꼴[min(k, 2)])) for k in range(len(띠))]
    견 += [(lambda x, y, c=_자리꼴(n2)[1], r=_자리꼴(n2)[2]: '<circle cx="%.1f" cy="%.1f" r="%.1f" class="%s"/>' % (x + 5.5, y + 6.5, r, c)) for n2, _j in 점]
    범, ly = _범례([n2 for n2, _a, _b in 띠] + [n2 for n2, _j in 점], 견, lx, W, 견폭=18)
    줄높 = 50
    위 = ly + 42
    글왼 = x0 - 6                                              # 값 글 · 띠 끝 글의 왼끝. 이름 칸(접은 줄의 오른끝 x0 - 10)을 덮지 않는다(게이트 ⑬ 라벨 겹침)
    이줄들 = [_접기폭(r[0], x0 - lx - 10, 크, 쪼갬=True) or [r[0]] for r in 줄들]   # N6 — 접힌 줄을 다 둔다(셋째 줄을 둘째에 이어 붙이면 띠를 덮었다).
    #                                         이름 칸보다 긴 한 낱말(「경상연구개발비(인건비·상각」)은 괄호 앞 · 가운뎃점 뒤에서 나눈다(띠 · 점 · 값 글을 덮었다 · 게이트 ⑬)
    높들 = [max(줄높, 14 * len(z) + 22) for z in 이줄들]                     # 이름 줄 수만큼 자리
    ys = [위 + sum(높들[:n]) + (높들[n] - 줄높) / 2.0 for n in range(len(줄들))]
    H = int(위 + sum(높들) - 18)
    s = ['<svg class="viz viz-range" viewBox="0 0 %d %d" role="img" aria-label="%s" xmlns="http://www.w3.org/2000/svg">' % (W, H, _e(제목 or "그림"))]
    s += 범
    for n, r in enumerate(줄들):
        y = ys[n]
        이줄 = 이줄들[n]
        for k, tt in enumerate(이줄):
            s.append('<text x="%d" y="%.1f" class="viz-name" dominant-baseline="middle">%s</text>' % (lx, y - 7 * max(1, len(이줄) - 1) + 14 * k, _e(tt)))

        def 칸(j, r=r):
            return r[1 + j] if 1 + j < len(r) else ""
        띠값 = [(n2, 수읽기(칸(a)), 수읽기(칸(b)), 칸(a), 칸(b), k) for k, (n2, a, b) in enumerate(띠)]
        띠값 = [x for x in 띠값 if x[1] is not None and x[2] is not None]
        점값 = [(n2, 수읽기(칸(j)), 칸(j)) for n2, j in 점]
        점값 = [x for x in 점값 if x[1] is not None]
        vs = [v for x in 띠값 for v in (x[1], x[2])] + [v for _n2, v, _g in 점값]
        if not vs:
            continue
        lo, hi = min(vs), max(vs)
        폭 = (hi - lo) or abs(hi) or 1.0
        lo, hi = lo - 0.08 * 폭, hi + 0.08 * 폭

        def X(v, lo=lo, hi=hi):
            return x0 + (x1 - x0) * (v - lo) / (hi - lo)
        s.append('<line x1="%d" x2="%d" y1="%.1f" y2="%.1f" class="viz-grid"/>' % (x0, x1, y, y))
        for n2, a, b, ga, gb, k in 띠값:
            a2, b2 = sorted((a, b))
            s.append('<rect x="%.1f" y="%.1f" width="%.1f" height="12" rx="2" class="%s"><title>%s: %s ~ %s</title></rect>' % (
                X(a2), y - 6, max(X(b2) - X(a2), 1.5), _띠꼴[min(k, 2)], _e(n2), _e(ga), _e(gb)))
        if 띠값:                                                # 첫 띠의 두 끝 글(띠 아래) — 겹치면 민다
            _n2, a, b, ga, gb, _k = 띠값[0]
            짝 = sorted(((X(a), re.sub(r"\([^()]*\)", "", ga).strip()), (X(b), re.sub(r"\([^()]*\)", "", gb).strip())))
            if 짝[0][1] == 짝[1][1]:
                짝 = 짝[:1]
            항 = [(짝[0][0] + _폭(짝[0][1], 12.5) / 2.0, _폭(짝[0][1], 12.5))] + ([(짝[1][0] - _폭(짝[1][1], 12.5) / 2.0, _폭(짝[1][1], 12.5))] if len(짝) > 1 else [])
            for xx, (_x, g) in zip(_가로놓기(항, 글왼, W - 4, 6.0), 짝):
                s.append('<text x="%.1f" y="%.1f" class="viz-tick" text-anchor="middle" dominant-baseline="middle" style="font-size:12.5px">%s</text>' % (xx, y + 17, _e(g)))
        놓인 = []
        for n2, v, g in sorted(점값, key=lambda t: -_자리꼴(t[0])[0]):
            순, 갈, rr = _자리꼴(n2)
            if any(abs(X(v) - X(v2)) < rr + r2 - 1.0 for _n3, v2, _g, _s, _c, r2 in 놓인):
                continue
            놓인.append((n2, v, g, 순, 갈, rr))
        for n2, v, g, 순, 갈, rr in sorted(놓인, key=lambda t: t[3]):
            s.append('<circle cx="%.1f" cy="%.1f" r="%.1f" class="%s"><title>%s %s</title></circle>' % (X(v), y, rr, 갈, _e(n2), _e(g)))
        고른 = [x for x in 놓인 if x[3] >= 2] or sorted(놓인, key=lambda t: -t[3])[:1]       # 초점 · 대비 점이 없으면 가장 높은 순위의 점 하나에 글
        글들 = sorted([(X(v), re.sub(r"\([^()]*\)", "", g).strip()) for _n2, v, g, _s, _c, _r in 고른], key=lambda t: t[0])
        if 글들:
            for xx, (_x, g) in zip(_가로놓기([(x, _폭(g, 크)) for x, g in 글들], 글왼, W - 4, 6.0), 글들):
                s.append('<text x="%.1f" y="%.1f" class="viz-tick viz-strong" text-anchor="middle">%s</text>' % (xx, y - 12, _e(g)))
    s.append("</svg>")
    return "".join(s)


def 범위(표들, 제목=""):
    """세 시나리오의 주당가치와 평가기준일 종가(그림 「범위」 — 3분 레터 결론 · 어느 회사에나). 표: 구분 · 주당가치. 「… 시나리오」 줄은 점
    (기준은 1계열 · 굵은 이름, 비관 · 낙관은 2계열), 비관에서 낙관까지 띠, 「종가」 가 든 줄은 세로선. 값 글은 점 위(시나리오) · 축 아래(종가)에
    겹치지 않게 놓는다. 숫자는 표의 글 그대로다.
    축은 세 시나리오에 맞춘다. 종가가 시나리오 폭의 1.5배 넘게 떨어져 있으면 축에 넣지 않고 그쪽 끝에 삼각 표지와 「그림 밖」 을 단다(종가 하나 때문에
    세 점이 한쪽에 몰려 서로 가리던 것). 점끼리 겹치면 기준을 축에 두고 다른 점을 축 아래로 비킨다."""
    if not 표들:
        return ""
    _머, 줄들 = 표들[0]
    점들, 종 = [], None
    for r in 줄들:
        if len(r) < 2:
            continue
        이, 글 = _맑게(r[0]), _맑게(r[1])
        v = 수읽기(글)
        if v is None:
            continue
        if "종가" in 이:
            종 = (이, 글, v)
        else:
            점들.append((이.replace(" 시나리오", ""), 글, v))
    if len(점들) < 2:
        return ""
    시값 = [v for _i, _g, v in 점들]
    폭 = (max(시값) - min(시값)) or abs(max(시값)) * 0.1 or 1.0
    종안 = bool(종) and min(시값) - 1.5 * 폭 <= 종[2] <= max(시값) + 1.5 * 폭
    값 = 시값 + ([종[2]] if 종안 else [])
    lo, hi = min(값), max(값)
    여 = (hi - lo) * 0.06 or (abs(hi) * 0.1) or 1.0
    lo, hi = lo - 여, hi + 여
    W, l, r_ = 360, 12, 12
    pw = W - l - r_
    # 시나리오 값 글 — 한 줄에 다 안 들면(값이 아주 길 때) 줄을 늘려 위로 쌓는다(기준이 축에 가까운 줄). 줄이 늘면 축과 그 아래가 함께 내려간다
    글들 = [("%s %s" % (i, g), v, 0 if i == "기준" else 1, i == "기준") for i, g, v in 점들]
    폭들 = [_폭(t, 12.5) * 1.06 for t, _v, _r, _b in 글들]
    글줄 = [0] * len(글들)
    줄폭 = []
    for k in sorted(range(len(글들)), key=lambda k: (글들[k][2], k)):
        z = next((j for j, a in enumerate(줄폭) if a + 8 + 폭들[k] <= pw), len(줄폭))
        if z == len(줄폭):
            줄폭.append(-8.0)
        줄폭[z] += 8 + 폭들[k]
        글줄[k] = z
    더 = 14 * (max(글줄) if 글줄 else 0)
    축y = 50 + 더
    H = (96 if 종 else 72) + 더

    def X(v):
        return l + (v - lo) / ((hi - lo) or 1.0) * pw
    s = ['<svg class="viz viz-range" viewBox="0 0 %d %d" role="img" aria-label="%s" xmlns="http://www.w3.org/2000/svg">' % (W, H, _e(제목 or "그림"))]
    s.append('<line x1="%d" x2="%d" y1="%d" y2="%d" class="viz-axis"/>' % (l, W - r_, 축y, 축y))
    시 = {i: v for i, _g, v in 점들}
    if "비관" in 시 and "낙관" in 시:
        a, b = sorted((X(시["비관"]), X(시["낙관"])))
        s.append('<rect x="%.1f" y="%d" width="%.1f" height="10" class="vz-band vz-band-s"/>' % (a, 축y - 5, max(2.0, b - a)))     # 장식 띠(대비 검사 밖 — 값은 점과 글이 싣는다)
    종x = None
    if 종 and 종안:
        종x = X(종[2])
        s.append('<line x1="%.1f" x2="%.1f" y1="%d" y2="%d" class="vz-close"/>' % (종x, 종x, 축y - 9, 축y + 12))
    elif 종:                                                   # 축 밖 — 그쪽 끝에 바깥을 가리키는 삼각 표지
        오른 = 종[2] > max(시값)
        종x = (W - r_) if 오른 else l
        d = 1 if 오른 else -1
        s.append('<path d="M%.1f %d L%.1f %d L%.1f %d Z" class="vz-close-mark"/>' % (종x - 7 * d, 축y - 6, 종x, 축y, 종x - 7 * d, 축y + 6))
    # 점 — 기준을 먼저 축에 놓고, 다른 점이 앞서 놓은 점과 겹치면 축 아래로 비킨다(늦게 그린 점이 앞 점을 가리지 않게)
    차례 = sorted(range(len(점들)), key=lambda k: (점들[k][0] != "기준", k))
    놓은 = []
    for k in 차례:
        i, _g, v = 점들[k]
        r = 5.5 if i == "기준" else 4.5
        x = X(v)
        cy = 축y
        for 후보 in (축y, 축y + 11, 축y + 22):
            if all(abs(x - px) >= r + pr + 1 or abs(후보 - py) >= r + pr + 1 for px, py, pr in 놓은):
                cy = 후보
                break
        놓은.append((x, cy, r))
        s.append('<circle cx="%.1f" cy="%d" r="%s" class="%s"/>' % (x, cy, r, "viz-dot" if i == "기준" else "viz-dot-2"))
    # 바라는 자리를 먼저 그림 안으로 당긴다(끝의 점 — 박은 기준 이름표가 그림 밖으로 나가던 것 · 생성글게이트 시험 ⑬)
    for z in sorted(set(글줄)):
        ks = [k for k in range(len(글들)) if 글줄[k] == z]
        자리 = _비켜놓기([(min(max(X(글들[k][1]), l + 폭들[k] / 2), W - r_ - 폭들[k] / 2), 글들[k][2], 폭들[k]) for k in ks], 8, l, W - r_)
        for k, x in zip(ks, 자리):
            t, _v, _순, 굵 = 글들[k]
            s.append('<text x="%.1f" y="%d" class="viz-label%s" text-anchor="middle">%s</text>' % (x, 축y - 16 - 14 * z, " viz-strong" if 굵 else "", _e(t)))
    if 종:
        t = "%s %s%s" % (종[0], 종[1], "" if 종안 else " · 그림 밖")
        w = _폭(t, 12.5) * 1.06
        x = min(max(종x, l + w / 2), W - r_ - w / 2)
        아래 = max([cy + r for _x, cy, r in 놓은] + [축y + 12])
        s.append('<text x="%.1f" y="%d" class="viz-label" text-anchor="middle">%s</text>' % (x, 아래 + 18, _e(t)))
        H = max(H, int(아래 + 18 + 8))
        s[0] = s[0].replace('viewBox="0 0 %d %d"' % (W, 96 + 더), 'viewBox="0 0 %d %d"' % (W, H))
    s.append("</svg>")
    return "".join(s)




def 비율추이(표들, 제목=""):
    """선 하나 · 여럿의 추이. 값이 좁은 폭에서 움직이므로 눈금을 0 에서 시작하지 않는다(막대가 아니라 선)."""
    return 스트림(표들, 제목, 바닥0=False)


_가W, _가주, _가보, _가축 = 560, 14.0, 12.5, 12.0


def _글(x, y, 글, 크기, 갈="viz-label", 앵="start"):
    return '<text x="%.1f" y="%.1f" class="%s" text-anchor="%s" dominant-baseline="middle" style="font-size:%gpx">%s</text>' % (x, y, 갈, 앵, 크기, _e(글))


def _접기(글, 폭, 크기):
    """괄호 안에서는 줄을 바꾸지 않는다."""
    낱, 묶 = [], None
    for w in ("%s" % 글).split():
        if 묶 is not None:
            묶 += " " + w
            if ")" in w:
                낱.append(묶)
                묶 = None
        elif "(" in w and ")" not in w.split("(", 1)[1]:
            묶 = w
        else:
            낱.append(w)
    if 묶 is not None:
        낱.append(묶)
    return [x.replace("\u00a0", " ") for x in _접기폭(" ".join(x.replace(" ", "\u00a0") for x in 낱), 폭, 크기)]


_단위꼴 = re.compile(r"^[−\-+]?[\d,.]+\s*(조 원|억 원|만 원|억 달러|만 달러|원|%|배)$")


def _공통단위(글들):
    단 = {(_단위꼴.match(_맑게(g)) or [None, None])[1] for g in 글들}
    return 단.pop() if len(단) == 1 and None not in 단 else ""


def _뗀(글, 단위):
    g = _맑게(글)
    return g[:-len(단위)].rstrip() if 단위 and g.endswith(단위) else g


def _이름말(이름):
    t = re.sub(r"\s*\([^()]*\)\s*$", "", 이름.strip())
    for 머, 부 in (("(+)", "+ "), ("(−)", "− "), ("(-)", "− "), ("(÷)", "÷ "), ("(±)", "± ")):
        if t.startswith(머):
            return 부 + t[len(머):].strip()
    return t


def _svg(갈, H, 제목, s):
    return ('<svg class="viz %s" viewBox="0 0 %d %d" role="img" aria-label="%s" xmlns="http://www.w3.org/2000/svg">' % (
        갈, _가W, int(round(H)), _e(제목 or "그림")) + "".join(s) + "</svg>")


def 가치(표들, 제목=""):
    """매출에서 주당가치까지. 줄마다 이름 · 금액 · 막대, 주식 수로 나누는 줄부터는 식 한 줄. 넷째 칸(비교)의 글은 그 줄의 주석."""
    항 = 가치항(표들)
    if not 항:
        return ""
    W, 주, 보 = _가W, _가주, _가보
    막 = [d for d in 항 if d["a"] is not None]
    단위 = _공통단위([d["금액"] for d in 막])
    x0, x1 = 4.0, W - 4.0
    최대 = max([d["b"] for d in 막] + [d["앞b"] for d in 막 if d["앞b"] is not None] + [1.0])

    def X(v):
        return x0 + (x1 - x0) * v / 최대
    m0 = re.search(r"\(([^()]*합계)\)\s*$", 항[0]["이름"])
    머 = " · ".join(x for x in ("단위: %s" % 단위 if 단위 else "", "위 넷은 %s" % m0.group(1) if m0 else "") if x)
    s, y = [], 6.0
    if 머:
        s.append(_글(x0, y + 8, 머, 보, "viz-tick"))
        y += 8 + 보 + 4 + 8
    나눔 = next((k for k, d in enumerate(항) if d["a"] is None), None)
    for d in 막:
        셈 = d["셈"]
        합 = 셈 == "="
        bh = 18.0 if 합 else 12.0
        값 = (셈 if 셈 in ("+", "−") else "") + _뗀(d["금액"], 단위)
        이 = _이름말(d["이름"])
        주석 = d.get("주석") or ""
        w값 = _폭(값, 주) * 1.04
        s.append(_글(x0, y + 9, 이, 주, "viz-label viz-strong" if 합 else "viz-label"))
        s.append(_글(x1, y + 9, 값, 주, "viz-label viz-value" + (" viz-strong" if 합 else ""), "end"))
        주석줄 = None
        if 주석:
            w주 = _폭(주석, 보) * 1.04
            if x0 + _폭(이, 주) * 1.04 + 16 + w주 <= x1 - w값 - 14:
                s.append(_글(x1 - w값 - 14, y + 9, 주석, 보, "viz-note", "end"))
            else:
                주석줄 = (주석,)
        y막, a, b2 = y + 22, d["a"], d["b"]
        if d["앞b"] is not None:  # 앞 줄 길이의 유령 안에 제 막대
            s.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%g" class="vz-gone"/>' % (X(0), y막, X(d["앞b"]) - X(0), bh))
            a = 0
        갈 = {"+": "vz-add", "−": "vz-gone", "=": "vz-sum"}.get(셈, "vz-step") if d["앞b"] is None else "vz-step"
        s.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%g" class="%s"/>' % (X(a), y막, max(X(b2) - X(a), 1.0), bh, 갈))
        y = y막 + bh
        줄수 = 0  # 막대 아래 — 빠진 몫, 그다음 주석
        if d["앞b"] is not None and d["빠짐"]:
            m = re.match(r"^(.*?)\s*([−\-]?[\d,]+(?:\.\d+)?\s*(?:조 원|억 원|만 원|억 달러|만 달러|원)?)$", d["빠짐"])
            말 = ("−%s %s" % (_뗀(m.group(2), 단위), m.group(1))) if m else d["빠짐"]
            s.append(_글(max(X(d["앞b"]), x0 + _폭(말, 보) * 1.04), y + 4 + 보 / 2, 말, 보, "viz-tick", "end"))
            줄수 = 1
        if 주석줄:
            s.append(_글(x0, y + 4 + 보 / 2 + (보 + 5) * 줄수, 주석줄[0], 보, "viz-note"))
            줄수 += 1
        y += 4 + (보 + 5) * 줄수 + 10
    if 나눔 is not None:  # 주식 수로 나누기는 식 한 줄
        뒤 = 항[나눔:]
        앞합 = next((d for d in reversed(항[:나눔]) if d["셈"] == "="), None)
        if len(뒤) == 2 and 뒤[0]["셈"] == "÷" and 뒤[1]["셈"] == "=" and 앞합 is not None:
            왼, 결, 큰 = "%s ÷ %s =" % (_맑게(앞합["금액"]), _맑게(뒤[0]["금액"])), _맑게(뒤[1]["금액"]), 18.0
            y += 4
            한줄 = _폭(왼, 주) * 1.04 + 8 + _폭(결, 큰) * 1.04 <= x1 - x0
            for j, 줄 in enumerate([왼] if 한줄 else _접기(왼, (x1 - x0) / 1.04, 주)):
                s.append(_글(x0, y + 11, 줄, 주))
                y += 0 if 한줄 else 주 + 5
            s.append(_글(x0 + _폭(왼, 주) * 1.04 + 8 if 한줄 else x0, y + 11 + (0 if 한줄 else 9), 결, 큰, "viz-label viz-strong viz-value"))
            y += 26 if 한줄 else 40
        else:
            for d in 뒤:
                s.append(_글(x0, y + 10, _이름말(d["이름"]), 주))
                s.append(_글(x1, y + 10, _맑게(d["금액"]), 주, "viz-label viz-value", "end"))
                y += 24
    return _svg("vz-value", y + 6, 제목, s)


def _토라벨(d, 기):
    """줄 하나의 끝 라벨을 기준선 왼쪽 · 오른쪽으로(값의 자리로). 한쪽에 두 끝이면 먼 끝만."""
    낸 = {}
    for 쪽, 든 in (("왼", lambda v: v < 기), ("오", lambda v: v >= 기)):
        끝 = [(d[k], re.sub(r"\([^()]*\)\s*$", "", d.get(k + "율") or "").strip(), _뗀(d[k + "글"], " 원")) for k in ("낮", "높")
             if d[k] is not None and 든(d[k])]
        낸[쪽] = max(끝, key=lambda t: abs(t[0] - 기)) if 끝 else (None, "", "")
    return 낸


def _눈범위(lo, hi, 칸수=5):
    폭 = (hi - lo) or abs(hi) or 1.0
    자 = 10 ** math.floor(math.log10(폭 / 칸수))
    칸 = next(자 * k for k in (1, 2, 2.5, 5, 10) if 자 * k >= 폭 / 칸수 - 1e-12)
    a, b = math.floor(lo / 칸 + 1e-9) * 칸, math.ceil(hi / 칸 - 1e-9) * 칸
    return [round(a + 칸 * i, 6) for i in range(int(round((b - a) / 칸)) + 1)]


def _눈금글(v, 단위, 칸=None):
    나눔, 꼬리 = {"만 원": (1e4, "만"), "조 원": (1e12, "조")}.get(단위, (1.0, ""))
    자리 = max(0, min(2, -int(math.floor(math.log10(칸 / 나눔) + 1e-9)))) if 칸 and 칸 > 0 else 0
    return ("{:,.%df}" % 자리).format(v / 나눔) + 꼬리


def 토네이도(표들, 제목=""):
    """가정 하나씩 근거 범위의 끝으로 옮겼을 때의 주당가치. 막대 끝 바깥에 변화율과 (금액)."""
    기, 기글, 줄 = 토네이도줄(표들)
    if 기 is None or not 줄:
        return ""
    W, 주, 보, 축 = _가W, _가주, _가보, _가축
    단위 = _공통단위([d["낮글"] for d in 줄 if d["낮"] is not None] + [d["높글"] for d in 줄 if d["높"] is not None] + [기글])
    눈 = _눈범위(min([기] + [v for d in 줄 for v in (d["낮"], d["높"]) if v is not None]),
               max([기] + [v for d in 줄 for v in (d["낮"], d["높"]) if v is not None]))
    lo, hi = 눈[0], 눈[-1]
    라들 = [_토라벨(d, 기) for d in 줄]
    라벨폭 = max([_폭(율, 주) for r in 라들 for v, 율, _g in r.values() if v is not None]
              + [_폭("(%s)" % g, 보) for r in 라들 for v, _율, g in r.values() if v is not None] + [40.0]) * 1.06 + 8
    이름폭 = 222.0
    px0, px1 = 4 + 이름폭 + 12 + 라벨폭, W - 4 - 라벨폭
    r기 = (기 - lo) / ((hi - lo) or 1.0)  # 「해당 없음」 이 넘지 않게 당긴다
    w없음 = _폭("높이는 경우 해당 없음", 보) * 1.04
    if any(r["오"][0] is None for r in 라들) and r기 > 0:
        px1 = min(px1, px0 + (W - 4 - 8 - w없음 - px0) / r기)
    if any(r["왼"][0] is None for r in 라들) and r기 < 1:
        px0 = max(px0, (4 + 이름폭 + 12 + 8 + w없음 - px1 * r기) / (1 - r기))

    def X(v):
        return px0 + (px1 - px0) * (v - lo) / ((hi - lo) or 1.0)
    s = [_글(4, 12, "변화율은 기준 대비%s" % ((", 괄호 안은 주당가치(%s)" % 단위) if 단위 else ""), 보, "viz-tick")]
    xb, 기말 = X(기), "기준 %s" % 기글
    w기 = _폭(기말, 주) * 1.04
    s.append(_글(min(max(xb, px0 + w기 / 2), W - 4 - w기 / 2), 34.0, 기말, 주, "viz-label viz-strong", "middle"))
    y = 위 = 48.0
    줄들 = []
    for d in 줄:
        이줄 = _접기(d["이름"], 이름폭, 주)
        범 = _접기(d["범위"], 이름폭, 보) if d["범위"] and d["범위"] not in ("—", "-") else []
        줄들.append((d, 이줄, 범, max((주 + 4) * len(이줄) + (보 + 4) * len(범) + 10, 2 * (주 + 4) + 14)))
    아래 = 위 + sum(h for *_r, h in 줄들)
    눈글 = [_눈금글(g, 단위, (눈[1] - 눈[0]) if len(눈) > 1 else None) for g in 눈]
    폭들 = [_폭(x, 축) * 1.04 for x in 눈글]
    xs = [X(g) for g in 눈]
    간 = next((k for k in range(1, len(xs) + 1) if all(xs[b] - 폭들[b] / 2 - (xs[a] + 폭들[a] / 2) >= 4
                                                    for a, b in zip(range(0, len(xs), k), range(k, len(xs), k)))), max(len(xs), 1))
    for i, g in enumerate(눈):  # 글은 겹치지 않는 간격으로만
        s.append('<line x1="%.1f" x2="%.1f" y1="%.1f" y2="%.1f" class="viz-grid"/>' % (xs[i], xs[i], 위 - 4, 아래))
        if i % 간 == 0:
            s.append(_글(xs[i], 아래 + 12, 눈글[i], 축, "viz-tick", "middle"))
    s.append('<line x1="%.1f" x2="%.1f" y1="%.1f" y2="%.1f" class="vz-base"/>' % (xb, xb, 위 - 8, 아래))
    for (d, 이줄, 범, h), 라 in zip(줄들, 라들):
        yy = y + (h - (주 + 4) * len(이줄) - (보 + 4) * len(범)) / 2.0 + 주 / 2
        for g in 이줄:
            s.append(_글(4, yy, g, 주))
            yy += 주 + 4
        for g in 범:
            s.append(_글(4, yy - 1, g, 보, "viz-tick"))
            yy += 보 + 4
        가 = y + h / 2.0
        값들 = [v for v in (d["낮"], d["높"]) if v is not None] + [기]
        xa, xz = X(min(값들)), X(max(값들))
        s.append('<rect x="%.1f" y="%.1f" width="%.1f" height="14" rx="2" class="vz-step"><title>%s %s ~ %s</title></rect>' % (
            xa, 가 - 7, max(xz - xa, 1.5), _e(d["이름"]), _e(d["낮글"]), _e(d["높글"])))
        for 쪽, (v, 율, 글) in 라.items():
            앵 = "end" if 쪽 == "왼" else "start"
            if v is None:
                s.append(_글(xb + (8 if 쪽 == "오" else -8), 가, "%s는 경우 해당 없음" % ("낮추" if 쪽 == "왼" else "높이"), 보, "viz-tick", 앵))
                continue
            xv = X(v) - 6 if 쪽 == "왼" else X(v) + 6
            if 율:
                s.append(_글(xv, 가 - 주 / 2 - 1, 율, 주, "viz-label viz-value", 앵))
                s.append(_글(xv, 가 + 보 / 2 + 2, "(%s)" % 글, 보, "viz-tick viz-value", 앵))
            else:
                s.append(_글(xv, 가, 글, 주, "viz-label viz-value", 앵))
        y += h
    return _svg("vz-tornado", 아래 + 22, 제목, s)


def 매출길(표들, 제목=""):
    """가장 큰 매출 구분의 지난 실적과 세 시나리오(1.4.0). 선 끝의 금액을 표의 글 그대로(「3,274억 원」) 적는다.
    「원」 을 떼면 쪽 틀이 레터에 없는 숫자로 읽어 그림 대신 값 표를 싣는다."""
    return 스트림(표들, 제목, 원떼기="\0")






CSS_본 = """
.viz .vz-s1{fill:none; stroke:var(--s1); stroke-width:2.4; stroke-linejoin:round; stroke-linecap:round}
.viz .vz-s2{fill:none; stroke:var(--s2); stroke-width:1.8; stroke-dasharray:6 3; stroke-linejoin:round}
.viz .vz-s3{fill:none; stroke:var(--vz-ctx); stroke-width:1.8; stroke-dasharray:2 3; stroke-linecap:round}
.viz .vz-act{fill:var(--ink); stroke:var(--paper); stroke-width:1.5}
.viz .vz-band-s{fill:var(--s1-soft)} .viz .vz-close{stroke:var(--ink); stroke-width:1.5} .viz .vz-close-mark{fill:var(--ink)}
.viz .vz-c1{fill:var(--s1)} .viz .vz-c2{fill:var(--vz-c2)} .viz .vz-c3{fill:var(--s2)}
.viz .vz-c4{fill:var(--vz-c4)} .viz .vz-c5{fill:var(--vz-c5)} .viz .vz-c6{fill:var(--vz-c6)}
.viz-stack rect[class^="vz-c"]{stroke:var(--paper); stroke-width:.8}
.viz .vz-ln{fill:none; stroke:var(--ink); stroke-width:1.8}
.viz .vz-ln-dot{fill:var(--ink); stroke:var(--paper); stroke-width:1.5}
.viz .vz-ref{stroke:var(--ink-2); stroke-width:1.3; stroke-dasharray:4 3}
.viz .vz-ref1{stroke:var(--s1)} .viz .vz-ref2{stroke:var(--s2)} .viz .vz-ref3{stroke:var(--vz-ctx)}
.viz .vz-hi{fill:var(--s1)} .viz .vz-lo{fill:var(--s2)}
.viz .vz-band-ctx{fill:var(--rule); stroke:var(--vz-ctx); stroke-width:1}
.viz .vz-iqr{fill:var(--s1-soft); stroke:var(--s1); stroke-width:1.2}
.viz .vz-med{stroke:var(--ink); stroke-width:2}
.viz .vz-base{fill:none; stroke:var(--ink); stroke-width:2}
.viz .vz-band-out{fill:none; stroke:var(--vz-ctx); stroke-width:1.2; stroke-dasharray:3 2}
.viz-hstack rect[class^="vz-c"], .viz-spread rect[class^="vz-c"]{stroke:var(--paper); stroke-width:.8}
.flow{display:flex; flex-direction:column; align-items:stretch; gap:0; margin:.6rem 0 .4rem; font-size:.84rem; line-height:1.45}
.flow-streams{display:flex; flex-direction:column; gap:.45rem}
.flow-pair{display:grid; grid-template-columns:minmax(0,1fr) auto minmax(0,1fr); gap:.4rem; align-items:stretch}
.flow-times{align-self:center; font-weight:700; color:var(--muted)}
.flow-box{border:1px solid var(--rule-2); border-left:3px solid var(--accent); border-radius:3px; background:var(--paper-2); padding:.4rem .55rem;
  display:flex; flex-direction:column; gap:.12rem; min-width:0}
.flow-box.flow-main{border-left-color:var(--ink-2)}
.flow-tag{font-size:.7rem; letter-spacing:.04em; color:var(--muted)}
.flow-box b{font-weight:700; color:var(--ink)}
.flow-a{color:var(--ink-2); font-size:.8rem; overflow-wrap:anywhere}
.flow-v{color:var(--accent); font-weight:500; font-variant-numeric:tabular-nums}
.flow-arrow{height:1.1rem; position:relative}
.flow-arrow::before{content:""; position:absolute; left:50%; top:.1rem; bottom:.25rem; border-left:1.5px solid var(--rule-2)}
.flow-arrow::after{content:""; position:absolute; left:calc(50% - 4px); bottom:0; border:4.5px solid transparent; border-top:6px solid var(--muted); border-bottom:0}
@media (max-width:640px){ .flow-pair{grid-template-columns:1fr} .flow-times{justify-self:center} }
@media (hover:hover) and (pointer:fine){
  .flow:has(.flow-box:hover) .flow-box, .flow:has(.flow-box:hover) .flow-arrow, .flow:has(.flow-box:hover) .flow-times{opacity:.35}
  .flow .flow-box:hover, .flow > .flow-box:hover ~ .flow-box, .flow > .flow-box:hover ~ .flow-arrow, .flow > .flow-box:hover ~ .flow-streams .flow-box,
  .flow-streams:has(.flow-box:hover) ~ .flow-box, .flow-streams:has(.flow-box:hover) ~ .flow-arrow{opacity:1}
  .flow .flow-box:hover{border-left-color:var(--flag)} }
@media print{ .flow{font-size:8pt} .flow-box{padding:.15rem .35rem; break-inside:avoid} .flow-arrow{height:.6rem} .flow-pair{grid-template-columns:minmax(0,1fr) auto minmax(0,1fr)} }
.viz .vz-step-line{stroke:var(--ink-2); stroke-width:1; stroke-dasharray:3 3}
.viz .vz-step-dot{stroke:var(--paper); stroke-width:2}
.viz .vz-step-dot1{fill:var(--s1)} .viz .vz-step-dot2{fill:var(--s2)} .viz .vz-step-dot3{fill:var(--vz-ctx)}
.step-ctl{display:flex; flex-wrap:wrap; align-items:center; gap:.3rem .7rem; max-width:28rem; margin:.3rem 0 .1rem; font-size:13px; color:var(--ink-2)}
.step-ctl label{display:flex; align-items:center; gap:.5rem; flex:1 1 12rem; min-width:0}
.step-ctl input[type=range]{flex:1; min-width:6rem; accent-color:var(--accent); min-height:28px}
.step-ctl output{font-variant-numeric:tabular-nums; color:var(--ink)}
@media (pointer:coarse){ .step-ctl input[type=range]{min-height:44px} }
@media print{ .step-ctl, .viz .vz-step-mark{display:none !important} }
"""














_판치수 = {"W": 560, "주": 14.0, "보": 12.5, "축": 12.0, "줄": 18.0}


def _가로선종류(이름, k):
    if "기준" in 이름:
        return "viz-ref-1"
    if "주가" in 이름 or "종가" in 이름:
        return "viz-ref-2"
    return "viz-ref-3" if k > 1 or any(m in 이름 for m in ("비관", "낙관", "바닥", "지난")) else ("viz-ref-1", "viz-ref-2")[k]


def _그릴줄(줄들, 제목):
    후보 = [r for r in 줄들 if r and not r[0].startswith("지난 사이클")]
    머 = re.split(r"\s—\s", re.sub(r"\*", "", 제목 or ""))[0]
    맞 = [r for r in 후보 if re.sub(r"\s*\(.*$", "", r[0]).strip() and re.sub(r"\s*\(.*$", "", r[0]).strip() in 머]
    if 맞:
        return max(맞, key=lambda r: len(re.sub(r"\s*\(.*$", "", r[0]).strip()))
    return 후보[0] if 후보 else None


def _길선들(표들, 제목=""):
    if not 표들:
        return None, [], []
    머리, 줄들 = 표들[0]
    계열 = _그릴줄(줄들, 제목)
    if not 계열:
        return None, [], []
    값 = [수읽기(c) for c in 계열[1:]]
    선들 = []
    if len(표들) > 1:
        머2, 줄2 = 표들[1]
        k = 1
        이름 = re.sub(r"\s*\(.*$", "", 계열[0]).strip()
        for i, h in enumerate(머2[1:], 1):
            if h.strip() == 이름:
                k = i
        for r in 줄2:
            v = 수읽기(r[k]) if len(r) > k else None
            if v is not None:
                선들.append({"이름": r[0].strip(), "값글": r[k].strip(), "v": v})
    끝 = next((v for v in reversed(값) if v is not None), None)
    경로됨 = False
    for k, d in enumerate(선들):
        d["cls"] = _가로선종류(d["이름"], k)
        d["경로"] = (not 경로됨 and d["cls"] == "viz-ref-1" and 끝 is not None and abs(d["v"] - 끝) <= max(0.5, abs(끝) * 0.005))
        경로됨 = 경로됨 or d["경로"]
    return 계열, 값, 선들


def 자종가(표들):
    if not 표들:
        return []
    return [k for k, r in enumerate(표들[0][1]) if r and "종가" in r[0] and len(r) > 1 and 수읽기(r[1]) is not None]


def _때(머리):
    실적 = "실적" in ("%s" % 머리) and "추정" not in ("%s" % 머리)
    t = re.sub(r"\((?:추정|실적)\)", "", 머리).strip()
    m = re.match(r"^(\d{4})년?\s*(.*)$", t)
    if not m:
        return None
    해, 덧 = int(m.group(1)), m.group(2).strip()
    if 덧 in ("~", "이후"):
        return 해 + 0.5, True
    q = re.match(r"^(\d)분기$", 덧)
    if q:
        return 해 + (int(q.group(1)) - 0.5) / 4.0, False
    if 덧 == "상반기":
        return 해 + 0.25, False
    if 덧 == "하반기":
        return 해 + 0.75, False
    if 덧 in ("", "평균", "연간"):
        return 해 + 0.5, False
    q = re.match(r"^(\d{1,2}(?:\.\d)?)\s?개월$", 덧)
    if q and 0 < float(q.group(1)) < 12:
        k = float(q.group(1))
        return (해 + k / 24.0) if 실적 else (해 + 1 - k / 24.0), False
    return None


_해평균 = re.compile(r"(\d{4})년 평균")


def 길자료(표들, 제목=""):
    계열, 값, 선들 = _길선들(표들, 제목)
    if not 계열:
        return None
    머리 = 표들[0][0][1:]
    때 = [_때(h) for h in 머리]
    if any(x is None for x in 때):
        때 = [(float(i), False) for i in range(len(머리))]
        달력 = False
    else:
        달력 = True
    경로 = [(때[i][0], v, 머리[i], 계열[i + 1]) for i, v in enumerate(값) if v is not None]
    실적 = []
    if 머리 and "추정" not in 머리[0] and not 때[0][1] and 값 and 값[0] is not None:
        실적.append((때[0][0], 값[0], 머리[0]))
    선 = []
    for i, d in enumerate(선들):
        m = _해평균.search(d["이름"])
        순수 = bool(re.match(r"^\d{4}년 평균$", d["이름"].strip()))
        if m and 달력:
            실적.append((int(m.group(1)) + 0.5, d["v"], d["이름"]))
        if 순수 and 달력:
            continue
        선.append(dict(d, i=i))
    실적.sort()
    이름 = re.sub(r"\s*\(.*$", "", 계열[0]).strip()
    주석 = None
    if len(표들) > 2:
        머3, 줄3 = 표들[2]
        k = next((j for j, h in enumerate(머3[1:], 1) if h.strip() == 이름), 1)
        for r in 줄3:
            if " ÷ " in r[0] and len(r) > k and 수읽기(r[k]) is not None:
                a, b = [x.strip() for x in r[0].split(" ÷ ", 1)]
                주석 = {"위": a, "아래": b, "글": _맑게(r[k])}
                break
    return {"계열": 계열, "경로": 경로, "실적": 실적, "선": 선, "주석": 주석, "영구": any(x[1] for x in 때), "달력": 달력,
            "끝값": next((v for v in reversed(값) if v is not None), None)}


def 길(표들, 제목=""):
    """경로와 기준선 : 가로축은 달력 시간에 비례(분기 · 반기 · 해의 가운데), 실적은 회색 선 · 점(맥락), 첫 실적 열 오른쪽은 「추정」 띠."""
    z = 길자료(표들, 제목)
    if not z or len(z["경로"]) < 2:
        return ""
    c = _판치수
    W, 주, 보, 축 = c["W"], c["주"], c["보"], c["축"]
    선 = z["선"]
    경로선 = next((d for d in 선 if d["경로"]), None)
    보이는선 = [d for d in 선 if not d["경로"]]
    ts = [t for t, *_r in z["경로"]] + [t for t, *_r in z["실적"]]
    t0, t1 = min(ts), max(ts)
    if z["달력"]:
        t0 = float(int(t0))
        t1 = float(int(t1)) + 1.0
    else:
        t0, t1 = t0 - 0.5, t1 + 0.5
    vs = [v for _t, v, *_r in z["경로"]] + [d["v"] for d in 선] + [v for _t, v, _n in z["실적"]]
    if min(vs) < 0:
        눈, 밑, top = _축(min(vs), max(vs) * 1.04 if max(vs) > 0 else max(vs), 4)
    else:
        눈 = _눈금(max(vs) * 1.04)
        if len(눈) <= 4:
            날 = (눈[1] - 눈[0]) / 2.0
            눈 = [round(날 * i, 10) for i in range(int(round(눈[-1] / 날)) + 1)]
        밑, top = 0.0, 눈[-1]
    l = 8 + max(_폭("{:,.0f}".format(g), 축) for g in 눈 + [top]) * 1.05
    값폭 = max([_폭(d["값글"], 주) * 1.04 for d in 선] + [0.0])
    이름폭 = 178.0
    pr = W - (값폭 + 8 + 이름폭) - 12
    pt, ph = 30.0, (W * 0.62)
    pb = pt + ph
    def X(t):
        return l + (pr - l) * (t - t0) / ((t1 - t0) or 1.0)
    def Y(v):
        return pb - ph * (v - 밑) / ((top - 밑) or 1.0)
    s = []
    m선 = "vzc" + hashlib.md5(("%s|%s|%s" % (제목, "넓은", 표들)).encode("utf-8")).hexdigest()[:10]
    글자리 = []
    def 축글(x, y, 글, 크기, 앵="start"):
        글자리.append(_글상자(x, y, 글, 크기, 앵, True))
        return _글(x, y, 글, 크기, "viz-tick", 앵)
    x추 = X(z["경로"][0][0]) if z["실적"] else None
    if x추 is not None:
        s.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" class="vz-band"/>' % (x추, pt - 16, pr - x추, ph + 16))
        s.append(축글(x추 + 5, pt - 8, "추정", 축))
    for g in 눈:
        s.append('<line x1="%.1f" x2="%.1f" y1="%.1f" y2="%.1f" class="viz-grid"/>' % (l, pr, Y(g), Y(g)))
        s.append(축글(l - 5, Y(g), "{:,.0f}".format(g), 축, "end"))
    if z["달력"]:
        해들 = list(range(int(t0), int(t1)))
        영구해 = int(z["경로"][-1][0]) if z["영구"] else None
        글들 = []
        for k, h in enumerate(해들):
            g = "%d" % h if k == 0 else ("%02d" % (h % 100) if len(해들) > 8 else "%d" % h)
            if 영구해 is not None and h == 영구해:
                g += "~"
            글들.append((X(h + 0.5), g))
        for x, g in 글들:
            s.append(축글(x, pb + 14, g, 축, "middle"))
        for h in 해들 + [int(t1)]:
            s.append('<line x1="%.1f" x2="%.1f" y1="%.1f" y2="%.1f" class="viz-axis-tick"/>' % (X(h), X(h), pb, pb + 4))
    else:
        for x, 줄, g in _x축글([X(t) for t, *_r in z["경로"]], [h for _t, _v, h, _g in z["경로"]], 축, 2, W - 2):
            s.append(축글(x, pb + (14 if 줄 == 1 else 27), g, 축, "middle"))
    s.append('<line x1="%.1f" x2="%.1f" y1="%.1f" y2="%.1f" class="viz-axis"/>' % (l, pr, pb, pb))
    실pts = [(X(t), Y(v)) for t, v, _n in z["실적"]]
    if len(z["실적"]) >= 2:
        s.append('<polyline points="%s" class="vz-past"/>' % " ".join("%.1f,%.1f" % p for p in 실pts))
    for t, v, n in z["실적"]:
        if abs(t - z["경로"][0][0]) < 1e-9 and abs(v - z["경로"][0][1]) < 1e-9:
            continue
        s.append('<circle cx="%.1f" cy="%.1f" r="3.5" class="vz-past-dot"><title>%s %s</title></circle>' % (X(t), Y(v), _e(n), "{:,.0f}".format(v)))
    if len(z["실적"]) >= 2:
        (ax, ay), (bx2, by2) = 실pts[-2], 실pts[-1]
        경pts = [(X(t), Y(v)) for t, v, *_r in z["경로"]] + ([(pr, Y(z["경로"][-1][1]))] if z["영구"] else [])
        마 = (_선분들(실pts) + _선분들(경pts) + [("점", (x, y, 3.5)) for x, y in 실pts] + [("점", (경pts[0][0], 경pts[0][1], 4.5))]
             + [("선", (l, Y(d["v"]), pr, Y(d["v"]))) for d in 보이는선])
        mx, my = (ax + bx2) / 2.0, (ay + by2) / 2.0
        후 = [(ax - 8, ay - 12, "end"), (mx - 6, my - 10, "end"), (mx + 6, my - 10, "start"), (ax + 8, ay - 12, "start"), (ax - 8, ay + 14, "end"),
             (ax + 8, ay + 14, "start"), (mx - 6, my + 12, "end"), (ax, ay - 16, "middle"), (mx, my - 22, "middle")]
        고른 = _첫자리([(_글상자(x, y, "실적", 보, 앵, True), (x, y, 앵)) for x, y, 앵 in 후
                       if 2 <= _글상자(x, y, "실적", 보, 앵, True)[0] and _글상자(x, y, "실적", 보, 앵, True)[2] <= pr - 2
                       and _글상자(x, y, "실적", 보, 앵, True)[3] <= pb - 1], 글자리, 마크=마) or 후[0]
        s.append(_글(고른[0], 고른[1], "실적", 보, "viz-tick", 고른[2]))
        글자리.append(_글상자(고른[0], 고른[1], "실적", 보, 고른[2], True))
    자 = []
    for d in 보이는선:
        강 = d["cls"] == "viz-ref-2"
        갈 = "vz-ref-flag" if 강 else "vz-ref-ctx"
        s.append('<line x1="%.1f" x2="%.1f" y1="%.1f" y2="%.1f" class="%s"%s><title>%s %s</title></line>' % (
            l, pr, Y(d["v"]), Y(d["v"]), 갈, "", _e(d["이름"]), _e(d["값글"])))
        자.append((Y(d["v"]), 1 if 강 else 2, d, "가로글:%d" % d["i"]))
    pts = [(X(t), Y(v)) for t, v, *_r in z["경로"]]
    if z["영구"]:
        pts.append((pr, pts[-1][1]))
    cx0 = pts[0][0] - 6
    s.append('<clipPath id="%s"><rect x="%.1f" y="0" width="%.1f" height="%.1f"%s/></clipPath>' % (
        m선, cx0, pr - cx0 + 8, pb + 20, ""))
    s.append('<polyline points="%s" class="vz-path" clip-path="url(#%s)"/>' % (" ".join("%.1f,%.1f" % p for p in pts), m선))
    s.append('<circle cx="%.1f" cy="%.1f" r="4.5" class="vz-dot-acc"><title>%s %s</title></circle>' % (
        pts[0][0], pts[0][1], _e(z["경로"][0][2]), _e(z["경로"][0][3])))
    for t, v, h, g in z["경로"][1:]:
        s.append('<circle cx="%.1f" cy="%.1f" r="8" class="viz-hit"><title>%s %s</title></circle>' % (X(t), Y(v), _e(h), _e(g)))
    if 경로선 is not None:
        자.append((pts[-1][1], 0, 경로선, "선글"))
    주석 = z["주석"]
    if 주석:
        위 = next((d for d in 선 if d["이름"] == 주석["위"]), None)
        아 = next((d for d in 선 if d["이름"] == 주석["아래"]), None)
        if 위 is not None and 아 is not None:
            ya, yb = Y(위["v"]), Y(아["v"])
            bx = pr - 10
            m주 = ""
            s.append('<path d="M%.1f %.1f h-5 V%.1f h5" class="vz-bracket"%s/>' % (bx, ya + 2, yb - 2, m주))
            말 = "약 %s" % 주석["글"]
            w말 = _폭(말, 주) * 1.04
            위끝, 아래끝 = min(ya, yb) + 주 / 2 + 1, max(ya, yb) - 주 / 2 - 1
            가 = (ya + yb) / 2.0
            후 = [가] + [y for k in range(1, 80) for y in (가 - 2 * k, 가 + 2 * k) if 위끝 <= y <= 아래끝] + [min(ya, yb) - 주 / 2 - 2, max(ya, yb) + 주 / 2 + 2]
            마크 = _선분들(pts) + [("점", (pts[0][0], pts[0][1], 4.5))] + [("선", (l, Y(d["v"]), pr, Y(d["v"]))) for d in 보이는선]



            def _빈자리(x끝, y):
                상 = (x끝 - w말, y - 주 / 2, x끝, y + 주 / 2)
                return not _마크덮나(상, 마크) and not any(_상자겹침(상, q) for q in 글자리)
            자리말 = next(((x끝, y) for x끝 in [bx - 9 - 6 * k for k in range(0, 200) if bx - 9 - 6 * k - w말 >= l + 2]
                         for y in 후 if _빈자리(x끝, y)), (bx - 9, 가))
            s.append(_글(자리말[0], 자리말[1], 말, 주, "viz-note viz-strong", "end", m주))
    블 = []
    for y0, 순, d, 키 in 자:
        이름 = d["이름"]
        줄 = _접기(이름, 이름폭, 보)
        블.append(dict(y0=y0, 순=순, d=d, 키=키, 줄=줄, h=max(주 + 3, (보 + 3) * max(1, len(줄)))))
    놓 = _비켜놓기([(b["y0"], b["순"], b["h"]) for b in 블], 3, pt - 12, pb + 6)
    vx = pr + 10 + 값폭
    for b, ty in zip(블, 놓):
        m = ""
        if abs(ty - b["y0"]) > 1.5:
            s.append('<polyline points="%.1f,%.1f %.1f,%.1f %.1f,%.1f" class="viz-leader"%s/>' % (pr + 1, b["y0"], pr + 4, b["y0"], pr + 8, ty, m))
        s.append(_글(vx, ty, b["d"]["값글"], 주, "viz-label viz-value", "end", m))
        y줄 = ty - (보 + 3) * (len(b["줄"]) - 1) / 2.0
        for j, g in enumerate(b["줄"]):
            s.append(_글(vx + 6, y줄 + (보 + 3) * j, g, 보, "viz-label", "start", m))
    H = pb + (26 if z["달력"] else 39)
    return ('<svg class="viz viz-%s vz-path-fig" viewBox="0 0 %d %d" role="img" aria-label="%s" xmlns="http://www.w3.org/2000/svg">' % (
        "wide", W, int(round(H)), _e(제목 or "그림")) + "".join(s) + "</svg>")


def _수준머리(h):
    return re.sub(r"\s*(?:정상 수준|바닥)$", "", h.strip())


def _자눈(lo, hi, 칸수=5):
    import math
    폭 = hi - lo
    if 폭 <= 0:
        return []
    날 = 폭 / 칸수
    k = 10 ** math.floor(math.log10(날))
    걸음 = next(m * k for m in (1, 2, 2.5, 5, 10) if m * k >= 날 - 1e-12)
    v = math.ceil(lo / 걸음 - 1e-9) * 걸음
    낸 = []
    while v <= hi + 1e-9:
        낸.append(v)
        v += 걸음
    return 낸


_말달 = {1: "한 달", 2: "두 달", 3: "석 달", 4: "넉 달", 5: "다섯 달", 6: "여섯 달"}


def _동안(앞, 뒤):
    import calendar
    m1 = re.search(r"(\d{4})년\s?(\d{1,2})월\s?(\d{1,2})일", "%s" % 앞)
    m2 = re.search(r"(\d{4})년\s?(\d{1,2})월\s?(\d{1,2})일", "%s" % 뒤)
    if not m1 or not m2:
        return ""
    y1, n1, d1 = (int(x) for x in m1.groups())
    y2, n2, d2 = (int(x) for x in m2.groups())
    달 = (y2 - y1) * 12 + (n2 - n1)
    말1 = d1 == calendar.monthrange(y1, n1)[1]
    말2 = d2 == calendar.monthrange(y2, n2)[1]
    if 달 <= 0 or not (d1 == d2 or (말1 and 말2)):
        return ""
    return _말달.get(달, "")


def _짧은날(이름, 해=None):
    m = re.search(r"(\d{1,2})월\s?(\d{1,2})일", "%s" % 이름)
    return "%d.%d" % (int(m.group(1)), int(m.group(2))) if m else ""


def _날이름(이름, 해=None):
    m = re.search(r"(?:(\d{4})년\s?)?(\d{1,2})월\s?(\d{1,2})일", "%s" % 이름)
    if not m:
        return "종가"
    y = m.group(1)
    return ("%s년 %s월 %s일 종가" % (y, m.group(2), m.group(3))) if (y and 해 and y != 해) else "%s월 %s일 종가" % (m.group(2), m.group(3))


def _해(이름):
    m = re.search(r"(\d{4})년", "%s" % 이름)
    return m.group(1) if m else None


def 자(표들, 제목=""):
    """주당가치와 그 값이 전제하는 정상 수준 : 가운데 세로 자에 시나리오 점, 그 왼쪽 따로 선 주가 트랙에 종가 표시(가림 없음)."""
    if not 표들:
        return ""
    머리, 줄들 = 표들[0]
    c = _판치수
    W, 주, 보 = c["W"], c["주"], c["보"]
    종 = 자종가(표들)
    길모드 = len(종) >= 3
    i대비 = next((i for i, h in enumerate(머리) if "대비" in h), None)
    수준칸 = [i for i in range(2, len(머리)) if i != i대비]
    점들 = []
    for k, r in enumerate(줄들):
        v = 수읽기(r[1]) if len(r) > 1 else None
        if v is None:
            continue
        바 = [(r[i].strip() if i < len(r) else "—") for i in 수준칸]
        빈 = all(수읽기(x) is None for x in 바)
        대비 = r[i대비].strip() if (i대비 is not None and i대비 < len(r) and 수읽기(r[i대비]) is not None) else ""
        점들.append({"이름": _맑게(r[0]), "값글": _맑게(r[1]), "값": v, "바": 바, "빈": 빈, "j": 종.index(k) if k in 종 else None, "대비": 대비})
    if not 점들:
        return ""
    lo, hi = min(p["값"] for p in 점들), max(p["값"] for p in 점들)
    폭 = (hi - lo) or abs(hi) or 1.0
    lo, hi = lo - 폭 * 0.05, hi + 폭 * 0.05
    종점 = sorted([p for p in 점들 if p["j"] is not None], key=lambda p: p["j"])
    끝해 = _해(종점[-1]["이름"]) if 종점 else None
    트x, 축x = 118.0, 142.0
    값x = 축x + 98
    열간 = max([60.0] + [_폭(_수준머리(머리[i]), 보) * 1.04 + 6 for i in 수준칸])
    열끝 = [W - 6 - 열간 * (len(수준칸) - 1 - k) for k in range(len(수준칸))]
    줄h = 주 + 6
    날글 = [_짧은날(p["이름"], 끝해) for p in 종점]
    날폭 = max([_폭(x, 보) * 1.04 for x in 날글] or [0.0])
    두줄 = False
    칸 = 0.0
    if 길모드:
        n = len(종점)
        한줄칸 = max(날폭 + 8, 22.0)
        두줄칸 = max(날폭 / 2.0 + 8, 22.0)
        이름폭 = max([_폭(_날이름(p["이름"], 끝해) if p["j"] is not None else p["이름"], 보) * 1.04 for p in 점들] or [0.0])
        수준폭 = max([_폭(b, 주) * 1.04 for p in 점들 for b in p["바"][:1] if b not in ("—", "-", "")] or [0.0])
        왼끝 = (열끝[0] - 수준폭 - 10) if 수준칸 else (W - 6)
        값한 = 왼끝 - 8 - 이름폭
        밀1 = max(0.0, 4 + 날폭 / 2.0 - (트x - (n - 1) * 한줄칸))
        if 값x + 밀1 <= 값한:
            칸 = 한줄칸
        else:
            칸, 두줄 = 두줄칸, True
        밀 = max(0.0, 4 + 날폭 / 2.0 - (트x - (n - 1) * 칸))
        트x, 축x, 값x = 트x + 밀, 축x + 밀, 값x + 밀
    t = 52.0
    n점 = len(점들)
    ph = max(260.0, 줄h * n점 * 1.25)
    빈있음 = any(p["빈"] for p in 점들)
    def Y(v):
        return t + ph * (1 - (v - lo) / (hi - lo))
    s = []
    for p in 점들:
        p["y"] = Y(p["값"])
    xs = [트x - (len(종점) - 1 - p["j"]) * 칸 for p in 종점] if 길모드 else [트x for _p in 종점]
    s.append(_글((xs[0] + xs[-1]) / 2.0 if 길모드 else 트x, 32, "주가", 보, "viz-tick", "middle"))
    s.append(_글(값x, 32, "주당가치", 보, "viz-tick", "end"))
    for x, i in zip(열끝, 수준칸):
        s.append(_글(x, 32, _수준머리(머리[i]), 보, "viz-tick", "end"))
    if len(수준칸) > 1:
        s.append(_글(열끝[-1], 13, "정상 수준", 보, "viz-tick", "end"))
        s.append('<line x1="%.1f" x2="%.1f" y1="21" y2="21" class="viz-grid"/>' % (열끝[0] - _폭(_수준머리(머리[수준칸[0]]), 보) * 1.04, 열끝[-1]))
    if not 길모드:
        s.append('<line x1="%.1f" x2="%.1f" y1="%.1f" y2="%.1f" class="vz-track"/>' % (트x, 트x, t - 6, t + ph + 6))
    s.append('<line x1="%.1f" x2="%.1f" y1="%.1f" y2="%.1f" class="viz-axis"/>' % (축x, 축x, t - 6, t + ph + 6))
    for v in _자눈(lo, hi):
        s.append('<line x1="%.1f" x2="%.1f" y1="%.1f" y2="%.1f" class="viz-axis-tick"/>' % (축x - 3, 축x + 3, Y(v), Y(v)))
    자리 = _비켜놓기([(p["y"], 0 if p["j"] is not None else (1 if "기준" in p["이름"] else 2), 줄h) for p in 점들], 3, t - 8, t + ph + 30)
    n종 = len(종)
    def 글키(p):
        if p["j"] is None:
            return None
        return "점0" if p["j"] == 0 else "글:%d" % p["j"]
    for p in sorted(점들, key=lambda p: ("기준" in p["이름"], -p["y"])):
        if p["j"] is not None:
            continue
        기준 = "기준" in p["이름"] and not p["빈"]
        cls = "vz-dot-hollow" if p["빈"] else ("vz-dot-acc" if 기준 else "vz-dot-ctx")
        s.append('<circle cx="%.1f" cy="%.1f" r="%s" class="%s"><title>%s %s</title></circle>' % (
            축x, p["y"], "5.5" if 기준 else "4.5", cls, _e(p["이름"]), _e(p["값글"])))
    글끝 = t + ph + 6
    for p, ty in zip(점들, 자리):
        글끝 = max(글끝, ty + 주 / 2)
        키 = 글키(p)
        m = "" if 키 else ""
        강 = p["j"] is not None and p["j"] == n종 - 1
        기준 = "기준" in p["이름"] and not p["빈"]
        끝x = 값x - _폭(p["값글"], 주) * 1.04 - 6
        y값 = ty
        if abs(ty - p["y"]) > 1.0:
            s.append('<polyline points="%.1f,%.1f %.1f,%.1f %.1f,%.1f" class="viz-leader"%s/>' % (축x + 6, p["y"], 축x + 10, p["y"], 끝x, y값, m))
        이름 = p["이름"]
        if p["j"] is not None:
            이름 = _날이름(이름, 끝해) if 길모드 else re.sub(r"^(?:\d{4}년\s)?\d{1,2}월 \d{1,2}일\s", "", 이름)
        갈값 = "viz-label viz-value" + (" viz-strong" if (강 or 기준) else "") +             (" viz-note-flag" if p["j"] is not None else (" viz-note" if 기준 else ""))
        if 길모드 and p["j"] is not None and not 강:
            s.append(_글(값x, ty, p["값글"], 주, 갈값, "end", m))
        else:
            s.append(_글(값x, ty, p["값글"], 주, 갈값, "end", m))
        s.append(_글(값x + 8, ty, 이름, 보, "viz-label" if not p["빈"] else "viz-tick", "start", m))
        for x, b in zip(열끝, p["바"]):
            if b not in ("—", "-", ""):
                s.append(_글(x, ty, b, 주, "viz-label viz-value", "end", m))
    if 종점 and 길모드:
        ys = [p["y"] for p in 종점]
        n = len(종점)
        yb = t + ph + 10
        s.append('<line x1="%.1f" x2="%.1f" y1="%.1f" y2="%.1f" class="viz-axis"/>' % (xs[0] - 8, xs[-1] + 8, yb, yb))
        for j in range(n):
            키 = "점0" if j == 0 else "글:%d" % j
            s.append('<line x1="%.1f" x2="%.1f" y1="%.1f" y2="%.1f" class="viz-axis-tick"/>' % (xs[j], xs[j], yb, yb + 3))
            s.append('<line x1="%.1f" x2="%.1f" y1="%.1f" y2="%.1f" class="viz-leader"%s/>' % (xs[j] + 7, 축x - 3, ys[j], ys[j], ""))
        for j in range(1, n):
            ax, ay, bx, by = xs[j - 1], ys[j - 1], xs[j], ys[j]
            dl = ((bx - ax) ** 2 + (by - ay) ** 2) ** 0.5 or 1.0
            ux, uy = (bx - ax) / dl, (by - ay) / dl
            sx, sy, ex, ey = ax + ux * 6.5, ay + uy * 6.5, bx - ux * 9, by - uy * 9
            s.append('<line x1="%.1f" x2="%.1f" y1="%.1f" y2="%.1f" class="vz-tail"%s/>' % (
                sx, ex, sy, ey, ""))
            s.append('<circle cx="%.1f" cy="%.1f" r="5.5" class="vz-trace"%s><title>%s %s</title></circle>' % (
                ax, ay, "", _e(종점[j - 1]["이름"]), _e(종점[j - 1]["값글"])))
        ax, ay, bx, by = xs[-2], ys[-2], xs[-1], ys[-1]
        dl = ((bx - ax) ** 2 + (by - ay) ** 2) ** 0.5 or 1.0
        ux, uy = (bx - ax) / dl, (by - ay) / dl
        nx, ny = -uy, ux
        끝x, 끝y = bx - ux * 4, by - uy * 4
        밑x, 밑y = bx - ux * 10, by - uy * 10
        s.append('<path d="M%.1f %.1f L%.1f %.1f L%.1f %.1f Z" class="vz-arrow"%s/>' % (
            밑x + nx * 4.5, 밑y + ny * 4.5, 밑x - nx * 4.5, 밑y - ny * 4.5, 끝x, 끝y, ""))
        s.append('<circle cx="%.1f" cy="%.1f" r="5.5" class="vz-dot-flag"%s><title>%s %s</title></circle>' % (
            xs[-1], ys[-1], "", _e(종점[-1]["이름"]), _e(종점[-1]["값글"])))
        y1 = yb + 5 + 보 / 2.0
        for j, p in enumerate(종점):
            키 = "점0" if j == 0 else "글:%d" % j
            yy = y1 + ((보 + 4) if (두줄 and j % 2) else 0.0)
            if j < n - 1:
                s.append(_글(xs[j], yy, 날글[j], 보, "viz-tick", "middle", ""))
            else:
                s.append(_글(xs[j], yy, 날글[j], 보, "viz-label viz-strong", "middle", ""))
            글끝 = max(글끝, yy + 보 / 2.0)
    elif 종점:
        ys = [p["y"] for p in 종점]
        for j in range(1, len(종점)):
            a, b = ys[j - 1], ys[j]
            d = 1 if b > a else -1
            끝y = b - d * 9
            s.append('<line x1="%.1f" x2="%.1f" y1="%.1f" y2="%.1f" class="vz-tail"%s/>' % (트x, 트x, a + d * 6, 끝y, ""))
            s.append('<circle cx="%.1f" cy="%.1f" r="5.5" class="vz-trace"%s><title>%s %s</title></circle>' % (
                트x, a, "", _e(종점[j - 1]["이름"]), _e(종점[j - 1]["값글"])))
        j끝 = len(종점) - 1
        if j끝 >= 1:
            a, b = ys[j끝 - 1], ys[j끝]
            d = 1 if b > a else -1
            m화 = ""
            s.append('<path d="M%.1f %.1f L%.1f %.1f L%.1f %.1f Z" class="vz-arrow"%s/>' % (
                트x - 4.5, b - d * 10, 트x + 4.5, b - d * 10, 트x, b - d * 4, m화))
            대 = 종점[j끝]["대비"]
            if 대:
                s.append(_글(트x - 10, (a + b) / 2.0, 대, 주, "viz-note-flag viz-strong", "end", m화))
                동안 = _동안(종점[j끝 - 1]["이름"], 종점[j끝]["이름"])
                y동 = (a + b) / 2.0 - 주 / 2.0 - 보 / 2.0 - 3
                아래끝 = 주 / 2.0
                위칸 = (min(a, b) + 아래끝 + 2, max(a, b) - 주 / 2.0 - 2)
                if 동안 and 위칸[0] <= y동 - 보 / 2.0 and (a + b) / 2.0 + 주 / 2.0 <= 위칸[1]:
                    s.append(_글(트x - 10, y동, 동안 + ",", 보, "viz-note-flag", "end", m화))
        s.append('<circle cx="%.1f" cy="%.1f" r="5.5" class="vz-dot-flag"%s><title>%s %s</title></circle>' % (
            트x, ys[-1], "", _e(종점[-1]["이름"]), _e(종점[-1]["값글"])))
        for p in 종점:
            j = p["j"]
            날 = re.search(r"(\d{1,2}월 \d{1,2}일)", p["이름"])
            말 = (날.group(1) if 날 else "종가") + " 종가"
            키 = "점0" if j == 0 else "글:%d" % j
            if j < len(종점) - 1:
                s.append(_글(트x - 12, p["y"], 말, 주, "viz-tick", "end", ""))
            else:
                s.append(_글(트x - 12, p["y"], 말, 주, "viz-label viz-strong", "end", ""))
    H = max(t + ph + 30, 글끝 + 보 / 2 + 10) if 빈있음 else max(t + ph + 30, 글끝 + 6)
    if 빈있음:
        y = H - 4
        s.append('<circle cx="%.1f" cy="%.1f" r="4.5" class="vz-dot-ctx"/>' % (8, y))
        s.append(_글(18, y, "정상 수준만 바꾼 값", 보, "viz-tick"))
        x2 = 18 + _폭("정상 수준만 바꾼 값", 보) * 1.04 + 22
        s.append('<circle cx="%.1f" cy="%.1f" r="4.5" class="vz-dot-hollow"/>' % (x2, y))
        s.append(_글(x2 + 10, y, "모든 가정을 바꾼 값", 보, "viz-tick"))
        H = y + 14
    return ('<svg class="viz viz-%s vz-ruler" viewBox="0 0 %d %d" role="img" aria-label="%s" xmlns="http://www.w3.org/2000/svg">' % (
        "wide", W, int(round(H)), _e(제목 or "그림")) + "".join(s) + "</svg>")






def _B():
    import 레터추정표 as B                                      # noqa: PLC0415 — 레터추정표가 이 모듈을 부른다(늦게 부른다)
    return B


def _n(x):
    try:
        return None if x is None or isinstance(x, bool) else float(x)
    except (TypeError, ValueError):
        return None


def _해_회(맥, c):
    try:
        return float(맥.년(c) or 0.0)
    except Exception:                                         # noqa: BLE001
        return 0.0


def _온해(맥, c):
    return _해_회(맥, c) >= 0.999


def 반기첫열(맥):
    """(누계 실적 열, 남은 기간 열) — 첫 예측 열이 한 해 미만이고 바로 앞 실적 열도 한 해 미만(같은 회계연도의 누계)일 때. 아니면 None."""
    예, 실 = list(맥.예측열 or []), list(맥.실적열 or [])
    if not 예 or not 실:
        return None
    남, 누 = 예[0], 실[-1]
    if _온해(맥, 남) or _온해(맥, 누) or _해_회(맥, 남) <= 0 or _해_회(맥, 누) <= 0:
        return None
    return 누, 남


def 범위그림(맥, 종가이름=None):
    """세 시나리오의 주당가치와 날짜를 붙인 종가 — 3분 레터 결론 표 바로 뒤(어느 회사에나). 숫자는 결론 표와 같은 장부 키 · 꼴(어림주당)."""
    B = _B()
    K = "R:%s:2.DCF:68"
    if any(_n(맥.값(K % s)) is None for s in ("비관", "기준", "낙관")):
        return []
    종말 = None
    with B._키기록(맥) as 키들:
        줄들 = [["%s 시나리오" % s, 맥.수(K % s, "어림주당")] for s in ("비관", "기준", "낙관")]
        종 = getattr(맥, "종가키", None)
        if 종 and _n(맥.값(종)) is not None:
            import 레터추정표 as _P                             # noqa: PLC0415 — 「종가」 는 어디서나 날짜와 함께(게이트 ⑫)
            종말 = 종가이름 or _P.종가말(맥)
            줄들.append([종말, 맥.수(종, "어림주당")])                 # 결론 표의 종가와 같은 꼴
    설 = "점은 세 시나리오의 주당가치이고 막대는 비관에서 낙관까지 이어집니다." + (" 세로선은 %s입니다." % 종말 if 종말 else "")
    제 = "세 시나리오의 주당가치" + ("와 %s" % 종말 if 종말 else "")
    return B._그림블록(맥, "범위", 제, 설, ["구분", "주당가치"], 줄들, ["l", "r"], 키들=키들)

# 본편(모델을 세운 순서)의 그림: 변수 연결도 · 매출 구분별 물량 · 가격 · 매출 · 쌓은 막대 · 비중 변화 · 공장 ROIC · 민감도 격자 · 주가 곡선
그림들 = {"계단": 계단, "시계": 시계, "매출구성": 쌓기, "시장크기": 시장막대, "판매경로": 쌓기, "이익률추이": 비율추이, "몫추이": 스트림, "주가추이": 스트림,
        "매출길": 매출길, "길": 길, "자": 자, "곡선": 곡선, "분포자리": 분포자리, "레버리지": 쌓기, "투자": 쌓기, "FCFF": 쌓기, "TV몫": 쌓기,
        "인원": 스트림, "회전": 스트림, "WACC": 가로쌓기, "표본": 표본, "역산자": 범위띠, "범위": 범위, "가치": 가치, "토네이도": 토네이도}
CSS += CSS_본
