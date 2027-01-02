# -*- coding: utf-8 -*-
"""시나리오점검. 시나리오의 이름과 해마다의 이익률 경로가 맞나. 값은 바꾸지 않는다.

  이익률경로(가정, 자리)   시나리오마다 연간 예측 해의 영업이익률과 회사 지난 실적(`갭해석.과거해`). 어긋남 둘을 찾는다
      실적최고   비관의 연간 예측 해 이익률이 지난 실적의 최고 + 「비관이익률최고여유」 보다 높다
      이름       시나리오 이름(`서술.이름`)이 이익률이 낮아진다(높아진다)고 말하는데 예측 해 평균이 마지막 연간 실적보다 높다(낮다)
    어긋난 시나리오는 가정 JSON 의 원가 줄 경로를 고치거나 `시나리오이야기.<쪽>.이익률까닭` 에 까닭을 적는다(자체검사 101 이 막는다)

문턱 · 낱말은 `판단경보문턱.json` 에만 둔다. 회사 · 업종 이름은 이 도구에 없다.

  python 스크립트/시나리오점검.py <가정.json>     # 표를 찍는다. 종료 코드 0 어긋남 없음(까닭 있음) · 1 까닭 없는 어긋남 · 2 입력 오류
"""
import io
import json
import math
import os
import re
import sys

여기 = os.path.dirname(os.path.abspath(__file__))
if 여기 not in sys.path:
    sys.path.insert(0, 여기)
from 엔진.계산 import 계산  # noqa: E402

시나리오들 = ("비관", "기준", "낙관")


def 문턱():
    with io.open(os.path.join(여기, "판단경보문턱.json"), encoding="utf-8") as f:
        d = json.load(f)
    return {k: (v.get("값") if isinstance(v, dict) else v) for k, v in d.items()}


def _n(x):
    return float(x) if isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) else None


def 연간예측(R):
    """전체가 예측인 회계연도 열. 돌려줌: [(열 ID, 회계연도)]. 잔여 기간 열은 계절 탓에 한 해 이익률과 견줄 수 없어 뺀다."""
    속 = R["기간"]["속성"]
    return [(c, int(속[c]["회계연도"])) for c in R["기간"]["열"]
            if (속.get(c) or {}).get("구분") == "예측" and 속[c].get("개월") == 12 and 속[c].get("회계연도") is not None]


def 까닭글(가정, 시):
    x = (가정.get("시나리오이야기") or {}).get(시)
    return ("%s" % ((x.get("이익률까닭") if isinstance(x, dict) else None) or "")).strip()


def 이익률경로(가정, 자리=None, 문=None, R들=None):
    """돌려줌: {"해": [회계연도], "시": {시나리오: {해: 이익률}}, "과거": {"해수", "최저", "최고", "마지막", "마지막해"} 또는 None,
          "어긋남": [{"시", "종류", "해", "까닭", "글"}]}. 「까닭」 은 가정에 적힌 까닭이 글자 수를 채웠나(참 · 거짓)."""
    import 평단역산 as _평                                    # noqa: PLC0415
    문 = 문 or 문턱()
    R들 = R들 or {s: 계산(가정, s) for s in 시나리오들}
    열 = 연간예측(R들["기준"])
    시 = {}
    for s in 시나리오들:
        D = R들[s]["2.DCF"]
        시[s] = {y: D["15"][c] / D["11"][c] for c, y in 열 if _n(D["11"].get(c)) and _n(D["15"].get(c)) is not None}
    과 = _평.과거(가정, R들["기준"], 자리)["이익률"]
    해들 = sorted(int(y) for y in 과)[-int(문["이익률경로실적해수"]):]
    낸 = {"해": [y for _c, y in 열], "시": 시, "과거": None, "어긋남": []}
    if len(해들) < int(문["이익률경로최소해수"]):
        return 낸
    값 = {y: 과[str(y)] for y in 해들}
    낸["과거"] = {"해수": len(해들), "최저": min(값.values()), "최고": max(값.values()), "마지막": 값[해들[-1]], "마지막해": 해들[-1]}

    def 더(s, 종류, 해, 글):
        낸["어긋남"].append({"시": s, "종류": 종류, "해": 해, "글": 글, "까닭": len(까닭글(가정, s)) >= int(문["이익률까닭최소글자"])})
    끝 = 낸["과거"]["최고"] + float(문["비관이익률최고여유"])
    넘 = [y for y, m in sorted(시["비관"].items()) if m > 끝 + 1e-9]
    if 넘:
        더("비관", "실적최고", 넘, "비관의 영업이익률이 %s 회사 지난 %d해 최고 %.1f%% 보다 높다" % (
            " · ".join("%d년 %.1f%%" % (y, 시["비관"][y] * 100) for y in 넘), len(해들), 낸["과거"]["최고"] * 100))
    이름들 = (가정.get("서술") or {}).get("이름") or {}
    여 = float(문["이익률이름여유"])
    for s in 시나리오들:
        이름, ms = "%s" % (이름들.get(s) or ""), list(시[s].values())
        if not 이름 or not ms:
            continue
        평, 마 = sum(ms) / len(ms), 낸["과거"]["마지막"]
        for 쪽, 어긋 in (("낮음", 평 > 마 + 여), ("높음", 평 < 마 - 여)):
            if 어긋 and re.search(문["이익률이름말"][쪽], 이름):
                더(s, "이름", sorted(시[s]), "%s의 이름 「%s」 은 이익률이 %s고 말하는데 예측 해 평균 %.1f%% 는 %d년 실적 %.1f%% 보다 %s" % (
                    s, 이름, "낮아진다" if 쪽 == "낮음" else "높아진다", 평 * 100, 낸["과거"]["마지막해"], 마 * 100, "높다" if 쪽 == "낮음" else "낮다"))
    return 낸


def main(argv=None):
    sys.stdout.reconfigure(encoding="utf-8")
    인 = argv if argv is not None else sys.argv[1:]
    try:
        with io.open(인[0], encoding="utf-8") as f:
            가정 = json.load(f)
        r = 이익률경로(가정, os.path.dirname(os.path.abspath(인[0])))
    except Exception as e:                                   # noqa: BLE001
        sys.stderr.write("시나리오 점검 입력 오류: %s\n" % e)
        return 2
    for s in 시나리오들:
        print("%s %s" % (s, " · ".join("%d년 %.1f%%" % (y, m * 100) for y, m in sorted(r["시"][s].items()))))
    for x in r["어긋남"]:
        print("%s %s" % ("까닭 있음" if x["까닭"] else "까닭 없음", x["글"]))
    return 1 if any(not x["까닭"] for x in r["어긋남"]) else 0


if __name__ == "__main__":
    sys.exit(main())
