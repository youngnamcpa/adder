# -*- coding: utf-8 -*-
"""사실뽑기. 재료의 사실을 한 줄씩 풀어 공용 캐시의 `사실/` 과 `발언/` 서랍에 넣는다(1.4.0). `쌓기.py 넣기 --사실` 이 부른다.

  python -X utf8 스크립트/사실뽑기.py [--폴더 .]            # 쓰지 않고 무엇을 뽑는지와 대조 결과를 센다
  python -X utf8 스크립트/사실뽑기.py --보기 KR 123456       # 캐시에 쌓인 줄을 센다

사실   `사실/<국가>/<종목>/<재무기준일>.jsonl`. 한 줄이 값 하나다(여러 해가 한 줄인 재료는 해마다 푼다). 꼴은 「사실/1」
발언   `발언/<국가>/<종목>/발언.jsonl`. 회사가 앞날을 두고 한 말. 같은 말은 `사건` 열쇠로 한 줄이고 다시 나온 글은 `출처들` 에 더한다. 꼴은 「발언/1」
곁의 `목록.json` 에 줄 수 · 파일 해시 · 키트 판이 있다.

무엇을 담나   `씨앗허용.json` 이 적은 칸의 사실만. 갈래의 판단(판단거리 · 본선넘김 · 축 · 표본 · 베타)은 담지 않는다. 처분도 담지 않는다(평가 서랍 몫)
대조         공시 숫자만. 접수번호의 원문을 다시 열어 적힌 자리에서 숫자를 찾는다: 같음 · 자리에 없음 · 원문 없음. 그 밖은 「대조 안 함」
             숫자가 그 자리에 있다는 것까지만 본다. 연결과 별도, 누계와 분기, 부호를 바꿔 읽은 것은 모른다
공유         기본은 「불가」. 공시 숫자이고 자료성격이 공개이고 대조가 「같음」 이면 「가능」
또 온 줄     같은 번호(또는 같은 칸 · 이름) · 기간 · 접수번호에 값이 같으면 안 더한다. 값이 다르면 둘 다 두고 `어긋남` 을 단다.
             접수번호가 다르면 새 줄이고, 먼저 나온 공시의 줄에 `이력` 을 단다. 지우지 않는다. 다만 원문과 「같음」 인 줄은 「같음」 인 줄만 이력으로 보낸다
판 올림       칸을 더하면 판은 그대로다. 이름이나 뜻을 바꾸면 판을 올리고 `옮김` 에 앞 판을 옮겨 적는 함수를 넣는다. 모르는 판의 줄은 읽지 않고 센다. 파일에는 그대로 남긴다

회사 · 업종 이름은 이 도구에 없다. 종료 코드: 0 됨 · 1 재료를 묶지 못함 · 2 입력 오류."""
from __future__ import annotations

import argparse
import bisect
import collections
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
from 종료코드 import 통과, 발견, 입력오류  # noqa: E402
import 기준일뒤 as _뒤  # noqa: E402
import 본선넘김 as _넘  # noqa: E402
import 쌓기 as _쌓  # noqa: E402
import 쌓기잠금  # noqa: E402
import 재료묶음 as _재  # noqa: E402

사실형식, 발언형식, 목록형식 = "사실/1", "발언/1", "사실목록/1"
# 앞 판을 다음 판으로 옮겨 적는 함수. 「사실/2」 로 올리면 여기에 「사실/1」 을 옮기는 함수를 넣는다. 지금은 첫 판이라 비어 있다
옮김: dict = {}

_수 = _넘._수
_해열 = re.compile(r"^(?:FY|CY)(\d{4})[AE]?$")
_기간열 = re.compile(r"^(?:(?:FY|CY)?\d{4}[AE]?|\d{1,2}[QHM]\d{2}[AE]?|\d{4}-\d{2}-\d{2}|당기(?:\(.*\))?)$")
_접수꼴 = re.compile(r"(?<!\d)(20\d{12})(?!\d)|(?<!\d)(\d{10}-\d{2}-\d{6})(?!\d)")
_숫자꼴 = re.compile(r"\d[\d,]*(?:\.\d+)?")
_표제목꼴 = re.compile(r"재무상태표|포괄손익계산서|손익계산서|현금흐름표|자본변동표|Balance Sheets?|Statements? of (?:Consolidated )?(?:Operations|Income|Earnings|Cash Flows)", re.I)
_셈단위 = ("비율", "연 비율", "매출 대비", "일", "배")              # 갈래 도구가 셈한 값의 단위. 원문에 그 수가 없다
_돈단위 = {u: 배 for 표 in _재._단위배.values() for u, 배 in 표.items()}

_설정 = None


def 설정읽기():
    global _설정
    if _설정 is None:
        with io.open(os.path.join(여기, "사실뽑기설정.json"), encoding="utf-8") as f:
            _설정 = json.load(f)
    return _설정


def _맨(s):
    """이름과 제목을 견줄 때 쓰는 글. 빈칸과 문장부호를 뺀 소문자."""
    return re.sub(r"[\s·ㆍ,./()\[\]「」:：\-–—_*]+", "", "%s" % (s or "")).lower()


# ══════════════════════════════════════════════════════════ 원문

class 원문하나:
    """벗긴 공시 원문 하나. 줄과, 줄마다 적힌 수를 크기 차례로 든다."""

    def __init__(self, p, 상대):
        import 조항추출 as _조항                                # noqa: PLC0415
        self.상대, self.해시 = 상대, "sha256:" + _쌓._해시(p)
        self.줄 = _조항.원문글(p).split("\n")
        self.맨줄 = [_맨(x) for x in self.줄]
        수들 = []
        for i, x in enumerate(self.줄):
            for m in _숫자꼴.finditer(x):
                글 = m.group(0).replace(",", "")
                try:
                    수들.append((float(글), i, len(글.replace(".", "").strip("0"))))
                except ValueError:
                    pass
        수들.sort()
        self._표들 = None
        self.수들, self.크기 = 수들, [x[0] for x in 수들]
        self.머리 = [(i, int(m.group(1)), "별도" if "별도" in x else "연결" if "연결" in x else None)
                   for i, x in enumerate(self.줄) for m in [re.match(r"^\s*(?:Note\s+)?(\d{1,2})\s*[.:]\s*[^\d\s]", x)] if m and len(x) < 120]

    def 찾기(self, 값들):
        """[(줄, 유효 숫자 수)]. 값은 열두 자리까지만 정확하다(재료가 금액단위로 바꿔 적었다)."""
        낸 = []
        for v in 값들:
            v = abs(v)
            a, b = bisect.bisect_left(self.크기, v * (1 - 6e-12)), bisect.bisect_right(self.크기, v * (1 + 6e-12))
            낸 += [(i, 자) for _v, i, 자 in self.수들[a:b]]
        return 낸

    def 자리(self, 글):
        """출처 글이 가리키는 자리. 낸다: [(첫 줄, 끝 줄)] | None(글에 자리가 없거나 원문에서 못 찾음)."""
        폭 = 설정읽기()["자리폭"]
        낸 = []
        for m in re.finditer(r"(?:주석|Note)\s*(\d{1,2})(?:\s*-\s*\d+)?", 글, re.I):
            번 = int(m.group(1))
            곳 = [k for k, (_i, n, _연) in enumerate(self.머리) if n == 번]
            별 = "별도" in 글
            맞 = [k for k in 곳 if self.머리[k][2] == ("별도" if 별 else "연결")] or 곳
            for k in 맞:
                끝 = next((i for i, n, _연 in self.머리[k + 1:] if n == 번 + 1), None)
                낸.append((self.머리[k][0], 끝 if 끝 is not None else self.머리[k][0] + 폭))
        제목들 = [_맨(x) for x in re.findall(r"「([^」]+)」", 글)]
        제목들 += [_맨(x) for x in _표제목꼴.findall(글)]
        for 제 in [x for x in 제목들 if len(x) >= 3]:
            for i, x in enumerate(self.맨줄):
                if 제 in x and len(x) < len(제) + 40:
                    낸.append((i, i + 폭))
        return 낸 or None

    def 재무제표(self):
        """재무제표 본문 표의 자리들. 제목 줄에서 다음 표 제목까지. 수가 적은 곳은 목차나 감사보고서의 언급이라 뺀다."""
        if self._표들 is None:
            설 = 설정읽기()
            제 = [i for i, x in enumerate(self.줄) if len(x) < 90 and _표제목꼴.search(x)]
            구 = [(a, min(b, a + 2 * 설["자리폭"])) for a, b in zip(제, 제[1:] + [len(self.줄)])]
            수줄 = sorted(i for _v, i, _자 in self.수들)
            self._표들 = [(a, b) for a, b in 구 if bisect.bisect_left(수줄, b) - bisect.bisect_left(수줄, a) >= 설["표수개수"]]
        return self._표들

    def 이름곁(self, i, 이름들):
        """줄 i 가 항목 이름이 적힌 줄의 표 줄 안인가."""
        폭 = 설정읽기()["이름줄폭"]
        return any(n in x for x in self.맨줄[max(0, i - 폭):i + 1] for n in 이름들)


class 원문들:
    """회차의 공시 원문. 접수번호로 파일을 찾고, 기간으로 그 기간을 실은 보고서를 찾는다."""

    def __init__(self, raw, 국가, F):
        self.raw, self.F, self._연 = raw, F, {}
        self.파일 = collections.defaultdict(list)                # 접수번호: [경로]. 본문이 첨부보다 먼저다
        self.끝날, self.낸날, self.연차 = {}, {}, set()             # 접수번호: 기간 끝 · 나온 날
        self.API = {}                                          # 사업연도: 접수번호(원문은 안 받고 재무제표 API 만 받은 해)
        import 원천축적 as _원                                   # noqa: PLC0415
        목 = [상 for 상, 분 in _원.원천목록(raw, 국가 or "KR") if 분 == "원천" and 상.endswith((".txt", ".htm"))]
        if 국가 != "US":                                         # 원천 서랍이 모르는 이름의 폴더에 받은 원문도 본다
            목 += [상 for 상 in (os.path.relpath(p, raw).replace(os.sep, "/") for p in glob.glob(os.path.join(glob.escape(raw), "*", "20*.txt"))) if 상 not in 목 and 상.split("/")[0] != "peers"]
        if 국가 == "US":
            self._미국(목)
        else:
            for 상 in sorted(목, key=lambda x: (len(os.path.basename(x)), x)):
                m = re.match(r"^(20\d{12})", os.path.basename(상))
                if m:
                    self.파일[m.group(1)].append(상)
                    y = re.match(r"^사업(\d{4})/", 상)
                    if y:
                        self.끝날.setdefault(m.group(1), y.group(1))
                        self.연차.add(m.group(1))
            self._국내()

    def _국내(self):
        d = _쌓._읽기(os.path.join(self.raw, "동인원천.json")) or {}
        for r in d.get("원문읽음") or []:
            if isinstance(r, dict) and r.get("접수"):
                self.끝날[r["접수"]] = r.get("기간끝") or ""
                if r.get("종류") == "사업":
                    self.연차.add(r["접수"])
        for x in (_쌓._읽기(os.path.join(self.raw, "dart_앵커시계열.json")) or {}).get("해") or []:
            번 = next((y.get("rcept_no") for y in x.get("list") or [] if y.get("rcept_no")), None)
            if 번:
                self.API["%s" % x.get("사업연도")] = 번
        for 번 in list(self.파일) + list(self.끝날) + list(self.API.values()):
            self.낸날[번] = "%s-%s-%s" % (번[:4], 번[4:6], 번[6:8])

    def _미국(self, 목):
        r = ((_쌓._읽기(os.path.join(self.raw, "submissions.json")) or {}).get("filings") or {}).get("recent") or {}
        달 = collections.defaultdict(list)
        for 상 in 목:
            m = re.match(r"^(10K|10Q|20F|40F|10KT)_(\d{4})(\d{2})\.htm$", 상)
            if m:
                달[(m.group(1), "%s-%s" % m.group(2, 3))].append(상)
        for 번, 양, 낸, 끝 in zip(r.get("accessionNumber") or [], r.get("form") or [], r.get("filingDate") or [], r.get("reportDate") or []):
            꼴 = ("%s" % 양).replace("-", "").split("/")[0]
            if 꼴 not in ("10K", "10Q", "20F", "40F", "10KT"):
                continue
            self.낸날[번], self.끝날[번] = 낸, 끝
            if 꼴 != "10Q":
                self.연차.add(번)
            if "/" not in 양:                                    # 받아 둔 원문 이름에 접수번호가 없다. 양식과 기간 끝의 달로 잇는다
                self.파일[번] += 달.get((꼴, 끝[:7]), [])

    def 앞선(self, 번, 끝):
        """그 공시가 기간 끝보다 먼저 나왔나. 나온 날이나 기간 끝을 모르면 거짓."""
        날 = self.낸날.get(번) or ("%s-%s-%s" % (번[:4], 번[4:6], 번[6:8]) if re.match(r"^20\d{12}$", 번 or "") else None)
        return bool(날 and 끝 and 날 < 끝)

    def 열기(self, 번):
        낸 = []
        for 상 in self.파일.get(번) or []:
            if 상 not in self._연:
                try:
                    self._연[상] = 원문하나(os.path.join(self.raw, 상.replace("/", os.sep)), 상)
                except OSError:
                    self._연[상] = None
            if self._연[상]:
                낸.append(self._연[상])
        return 낸

    def 기간것(self, 기간):
        """그 기간을 실은 보고서의 접수번호를 가까운 것부터. 그해 보고서, 다음 해 보고서의 비교 열, 그다음 해 차례다."""
        m = _해열.match(기간 or "")
        if m:
            해 = int(m.group(1))
            낸 = []
            for y in (해, 해 + 1, 해 + 2):
                그해 = sorted((b for b in self.연차 if self.끝날.get(b, "")[:4] == "%d" % y), key=lambda b: (b not in self.파일, self.낸날.get(b, "")))
                낸 += 그해 or ([self.API["%d" % y]] if y == 해 and "%d" % y in self.API else [])
            return 낸
        날 = re.search(r"\d{4}-\d{2}-\d{2}", 기간 or "")
        끝 = 날.group(0) if 날 else self.F
        맞 = [b for b, e in self.끝날.items() if e and 끝 and e[:7] == 끝[:7]]
        return sorted(맞, key=lambda b: (b not in self.파일, self.낸날.get(b, "")))


def _토막들(글):
    """출처 글을 접수번호마다 가른다. 낸다: [(기간 | None, 접수번호, 그 토막)]. 「FY2024A: 사업보고서 …(접수 …) 「…」」 꼴과 「사업2024 …」 꼴을 읽는다."""
    낸 = []
    for 토 in re.split(r"\s·\s(?=[^·]*(?:20\d{12}|\d{10}-\d{2}-\d{6}))", 글 or ""):
        m = _접수꼴.search(토)
        if not m:
            continue
        기 = re.search(r"((?:FY|CY)\d{4}A?|\d{1,2}[QHM]\d{2}A?)\s*:", 토) or re.search(r"^\s*사업()(\d{4})\b", 토)
        기 = (("FY" + 기.group(2)) if 기.lastindex == 2 else 기.group(1)) if 기 else None
        낸.append((기간이름(기), m.group(1) or m.group(2), 토[:m.end()] + 토[m.end():].split(" · ")[0]))      # 뒤에 이어진 설명은 다른 보고서의 자리일 수 있다
    return 낸


def 기간이름(k):
    """열 이름의 실적 표지 A 를 뗀다(FY2025A, FY2025). 나머지는 그대로."""
    return re.sub(r"^((?:FY|CY)\d{4}|\d{1,2}[QHM]\d{2})A$", r"\1", k) if isinstance(k, str) else None


def 결산월(회, 원):
    """회사의 결산월. 가정에 없으면 연차 보고서의 기간 끝에서, 그것도 없으면 12."""
    월 = ((회.가정 or {}).get("기간") or {}).get("결산월")
    if isinstance(월, int) and 1 <= 월 <= 12:
        return 월
    import 기간축 as _축                                        # noqa: PLC0415
    끝들 = sorted(원.끝날[b] for b in 원.연차 if re.match(r"^\d{4}-\d{2}-\d{2}$", 원.끝날.get(b) or ""))
    말 = _축.가까운월말(끝들[-1]) if 끝들 else None
    return 말[0].month if 말 else 12


def 기간끝(기간, F, 월):
    """기간의 끝 날(YYYY-MM-DD). 모르는 꼴이면 None. 예측 열(E)은 None."""
    글 = 기간 or ""
    날 = re.search(r"\d{4}-\d{2}-\d{2}", 글)
    if 날:
        return 날.group(0)
    if 글.startswith("당기"):
        return F
    if 글.startswith("전년동기"):
        return "%d%s" % (int(F[:4]) - 1, F[4:]) if F else None
    m = _해열.match(글)
    if m:
        해, 달 = int(m.group(1)), 12
    else:
        m = re.match(r"^(\d{1,2})([QHM])(\d{2})(?![\dE])", 글)
        if not m:
            return None
        해, 달 = 2000 + int(m.group(3)), int(m.group(1)) * {"Q": 3, "H": 6, "M": 1}[m.group(2)]
    if 글.endswith("E") or not 1 <= 달 <= 12:
        return None
    수 = 해 * 12 + 월 - 1 - (12 - 달)
    return "%s" % _뒤._달끝(수 // 12, 수 % 12 + 1)


def _볼값들(값, 단위, 원문단위):
    """원문에 적혔을 수 있는 꼴의 수. 금액은 원문이 천원 · 백만원으로 적기도 한다."""
    if 단위 == "원문" and 원문단위 in _돈단위:
        단위 = 원문단위
    if 단위 in _돈단위:
        밑 = 값 * _돈단위[단위]
        표 = next(t for t in _재._단위배.values() if 단위 in t)
        return [밑 / 배 for 배 in 표.values() if abs(밑 / 배) >= 1]
    return [값]


def 대조하기(원, 줄, 토막, 오늘):
    """공시 숫자 줄을 원문에서 다시 찾는다. 낸다: (대조, 접수번호, 원문 파일, 원문 해시).
    토막 = [(접수번호, 자리 글)] 를 볼 차례대로. 앞의 보고서에 없으면 다음 보고서의 비교 열을 본다."""
    설 = 설정읽기()
    값들 = _볼값들(줄["값"], 줄["단위"], 줄.get("원문단위"))
    이름들 = [n for n in {_맨(re.sub(r"^\d+\s+", "", 줄["이름"])), _맨(re.sub(r"\([^)]*\)", "", re.sub(r"^\d+\s+", "", 줄["이름"])))} if len(n) >= 2]
    첫 = None
    for 번, 자리글 in 토막:
        for 문 in 원.열기(번):
            곳 = 문.자리(자리글)
            맞 = 문.찾기(값들)
            어디 = None
            if 곳 is not None:
                안 = [(i, 자) for i, 자 in 맞 if any(a <= i < b for a, b in 곳)]
                if any(자 >= 설["짧은수자릿수"] or 문.이름곁(i, 이름들) for i, 자 in 안):
                    어디 = "적힌 자리"
            elif any(문.이름곁(i, 이름들) for i, _자 in 맞):
                어디 = "항목 이름 줄"
            elif any(자 >= 설["짧은수자릿수"] and any(a <= i < b for a, b in 문.재무제표()) for i, 자 in 맞):
                어디 = "재무제표 표"
            elif any(자 >= 설["긴수자릿수"] for _i, 자 in 맞):
                어디 = "원문 전체"
            if 어디:
                return {"방법": "원문에서 다시 읽음", "날": 오늘, "결과": "같음", "어디": 어디}, 번, 문.상대, 문.해시
            첫 = 첫 or ({"방법": "원문에서 다시 읽음", "날": 오늘, "결과": "자리에 없음", "까닭": "적힌 자리에 그 수가 없다" if 곳 is not None else "자리를 몰라 같은 수가 있어도 믿지 않는다" if 맞 else "그 수가 원문에 없다"}, 번, 문.상대, 문.해시)
    return 첫 or ({"방법": "원문에서 다시 읽음", "날": 오늘, "결과": "원문 없음"}, 토막[0][0] if 토막 else None, None, None)


# ══════════════════════════════════════════════════════════ 재료에서 줄로

def _허용칸():
    """{산출 파일: 담는 칸}. 씨앗으로 물려줄 수 있는 칸과 같다."""
    낸 = {}
    for 갈 in _쌓.허용읽기()["갈래"].values():
        for 파일, 규 in 갈["산출"].items():
            if 규["길"] in ("줄", "법령", "통째"):
                낸[파일] = (set(규["칸"]), 규["길"])
    for 파일, 칸들 in 설정읽기()["더하는칸"].items():
        if not 파일.startswith("_"):
            낸[파일][0].update(칸들)
    return 낸


def _칸이름(자리):
    파일, _, 뒤 = 자리.partition("#")
    return 파일, [x for x in re.split(r"[.\[\]]+", 뒤) if x]


def _거른내용(내용, 길):
    허 = _쌓.허용읽기()
    if 길 == "통째":
        return _쌓._속(내용, 허) or None
    칸들 = set(허["줄칸"] if 길 == "줄" else 허["법령줄칸"])
    return {k: _쌓._줄값(v, 칸들) for k, v in (내용 or {}).items() if k in 칸들} or None


def _푼값(s, 배, 금액단위):
    """재료의 사실 하나를 (이름, 기간, 값, 단위, 원문단위) 줄들로 푼다."""
    v, 이름, 기 = s["값"], s["이름"], s.get("기간")
    if 기 is None and s["번호"].startswith("A2:전년동기:"):      # 한 해 앞 같은 기간의 누계. 기간을 안 적으면 올해 값으로 읽힌다
        기 = "전년동기"
    if 기 is None and _기간열.match("%s" % 이름):                # 해마다 한 줄인 공시 표는 이름 칸에 기간이 온다
        이름, 기 = s["번호"].split(":")[1], 이름
    if isinstance(v, dict) and v and all(_기간열.match("%s" % k) for k in v) and all(x is None or _수(x) is not None for x in v.values()):
        return [(이름, k, x, s["단위"], s.get("원문단위")) for k, x in v.items() if x is not None]
    열 = next((v[k] for k in ("열이름", "잔액일") if isinstance(v.get(k), list)), None) if isinstance(v, dict) else None
    if 열:                                                    # {열이름: [기간], 항목: [수]} 꼴의 주석 표
        줄 = [(k, x) for k, x in v.items() if isinstance(x, list) and x is not 열 and len(x) == len(열) and all(a is None or _수(a) is not None for a in x)]
        단 = v.get("단위")
        if 줄:
            환 = 단 in 배
            return [("%s %s" % (이름, k), "%s" % 열[i], float("%.12g" % (a * 배[단] / 배[금액단위])) if 환 else a, 금액단위 if 환 else 단 or s["단위"], 단 if 환 else None)
                    for k, x in 줄 for i, a in enumerate(x) if a is not None]
    return [(이름, 기, v, s["단위"], s.get("원문단위"))]


def _볼것(s, 글, 토막, 기, 기간, 홑, 열출처, 원, 끝):
    """이 값을 다시 찾을 보고서를 볼 차례대로. 낸다: [(접수번호, 자리 글)].
    기간을 밝힌 출처, 열마다 적은 출처, 홑값의 출처, 그 기간을 실은 보고서 차례다. 여러 해가 한 줄인 재료의 접수번호는 마지막 해의 것이라 다른 해에는 안 쓴다.
    기간 끝보다 먼저 나온 공시에는 그 값이 있을 수 없다. 볼 차례에 안 넣는다."""
    적힘 = bool(토막)
    토막 = [x for x in 토막 if not 원.앞선(x[1], 끝)]
    낸 = [(번, 토) for 기2, 번, 토 in 토막 if 기간 and 기2 == 기간]
    if 낸:
        return 낸
    이번 = not _해열.match(기간 or "")
    열 = 열출처.get(기간) or (열출처.get("당기") if (기 or "").startswith("당기") else None)
    낸 = [(번, "") for 번 in dict.fromkeys(b for t in (열.values() if isinstance(열, dict) else [열]) if t for _k, b, _t in _토막들(t)) if not 원.앞선(번, 끝)] if 열 else []
    실은 = [b for b in (원.기간것(기) if 기 else []) if not 원.앞선(b, 끝)]
    if 홑 or (이번 and not 낸):
        적은 = [(번, 토) for 기2, 번, 토 in 토막 if 기2 is None and not 글.startswith("{")]
        낸 += ([x for x in 적은 if 이번 and x[0] in 실은] or 적은)[:1]      # 여러 보고서를 적었으면 이 기간을 실은 것부터
    if 홑 and not 낸 and s.get("접수번호") and not 원.앞선(s["접수번호"], 끝):
        낸 = [(s["접수번호"], 글)]
    아는 = {b for b, _t in 낸}
    return 낸 + [(b, 글 if 이번 and not 적힘 else "") for b in 실은 if b not in 아는]


def 재료읽기(회):
    """재료묶음이 읽는 사실 모두. `재료/*.json` 에서 길이 때문에 빠진 것까지 있게 같은 도구로 다시 읽는다. 번호는 같다. 낸다: 묶개."""
    단 = (_쌓._읽기(os.path.join(회.raw, "재료", "뼈대.json")) or {}).get("금액단위") or ((회.가정 or {}).get("메타") or {}).get("금액단위")
    if 단 not in _돈단위:
        단 = None
    꼴 = _재.꼴읽기()
    try:
        m = _재.묶개(회.raw, 꼴, 단)
    except _재.입력틀림:
        if 단 is None:
            raise
        m = _재.묶개(회.raw, 꼴)                                # 가정의 단위가 산출의 통화와 다르다
    m.사실만()
    return m


def 뽑기(회, 성격):
    """낸다: (사실 줄들, 발언 줄들, 셈). 파일을 쓰지 않는다."""
    m = 재료읽기(회)
    설, 허 = 설정읽기(), _허용칸()
    원 = 원문들(회.raw, 회.국가, 회.F)
    오늘, 판 = _쌓._지금()[:10], _쌓._키트판()
    배 = _재._단위배[m.통화]
    회사 = {"국가": 회.국가, "종목": 회.회사자리.split("/")[1]}
    월 = 결산월(회, 원)
    사실들, 셈 = [], collections.Counter({"글이빈줄": len(m.틀림)})
    for s in m.사실.values():
        머 = s["번호"].split(":")
        파일, 칸들 = _칸이름(s["자리"])
        if s["종류"] == "전망" and ":".join(머[:2]) in 설["발언칸"]:
            continue
        칸, 길 = 허.get(파일, ((), None))
        볼 = 칸들[1] if 길 == "법령" and len(칸들) > 1 else 칸들[0]
        if 머[0] in 설["안보는갈래"] or 볼 not in 칸:
            셈["안담음"] += 1
            continue
        글 = s.get("출처") or ""
        토막 = _토막들(글)
        열출처 = (m.표["A2"]["값"].get("열출처") or {}) if 머[0] == "A2" else {}
        이칸 = _쌓._속(s["값"], _쌓.허용읽기()) if isinstance(s["값"], (dict, list)) else s["값"]
        줄들 = _푼값(dict(s, 값=이칸), 배, m.금액단위)
        for 이름, 기, 값, 단, 원단 in 줄들:
            기간 = 기간이름(기) if 기 else None
            홑 = len(줄들) == 1
            공시 = 머[0] in ("A2", "A3") or bool(s.get("접수번호")) or bool(토막)
            줄 = {"형식": 사실형식, "회사": 회사, "번호": s["번호"], "사건": s.get("사건"), "종류": s["종류"], "이름": 이름, "기간": 기간, "값": 값, "단위": 단, "원문단위": 원단}
            끝 = 기간끝(기, 회.F, 월) if 공시 and (s["종류"] not in ("전망", "제약") or (기 or "").endswith("A")) else None
            if 끝 and 끝 > (회.T or 회.F or ""):                   # 만기나 예정일이다. 앞서 나온 공시에 있는 것이 맞다
                끝 = None
            볼것 = _볼것(s, 글, 토막, 기, 기간, 홑, 열출처, 원, 끝) if 공시 else []
            번, 원파일, 해시 = 볼것[0][0] if 볼것 else None, None, None
            if 공시 and _수(값) and 단 not in _셈단위:              # 0 은 줄이 없다는 뜻이기도 해서 찾지 않는다
                대, 번, 원파일, 해시 = 대조하기(원, 줄, 볼것, 오늘)
            else:
                대 = {"방법": "대조 안 함", "날": None, "결과": "대조 안 함"}
                문 = 원.열기(번)[:1] if 번 else []
                if 문:
                    원파일, 해시 = 문[0].상대, 문[0].해시
            셈[대["결과"]] += 1
            재날 = s.get("공표일") if 번 in (None, s.get("접수번호")) else None
            if 재날 and 끝 and 재날 < 끝:                         # 재료가 적은 날도 앞선 보고서의 것이다
                재날 = None
            자리글 = next((토 for b, 토 in 볼것 if b == 번 and 토), None) or 글
            줄["출처"] = {"갈래": "공시" if 공시 else "웹" if s.get("주소") or "://" in 글 else "그밖", "접수번호": 번, "주소": s.get("주소"), "자리": 자리글[:200] or None,
                        "공표일": 원.낸날.get(번) or 재날, "조회일": s.get("조회일")}
            if 원파일:
                줄["출처"]["원문파일"] = 원파일
            줄.update({"원문해시": 해시 or _받은글해시(회.raw, s), "대조": 대, "키트판": 판,
                      "공유": "가능" if 공시 and 성격 == "공개" and 대["결과"] == "같음" and 대.get("어디") != "원문 전체" else "불가",
                      "확인상태": s.get("확인상태"), "평가기준일": 회.T})
            내 = _거른내용(s.get("내용"), 길)
            if 내:
                줄["내용"] = 내
            사실들.append(줄)
    return 사실들, _발언들(회, m, 원, 회사, 판), 셈


_받은글표: dict = {}


def _받은글해시(raw, s):
    """웹 자료를 받아 둔 글이 있으면(IR 묶음의 첨부) 그 글의 해시. 없으면 빈 값."""
    if raw not in _받은글표:
        표 = {}

        def 훑(x):
            if isinstance(x, dict):
                p = x.get("파일")
                for u in (x.get("주소"), x.get("url")):
                    if u and isinstance(p, str):
                        표[u.rstrip("/")] = p
                for v in x.values():
                    훑(v)
            elif isinstance(x, list):
                for v in x:
                    훑(v)
        훑(_쌓._읽기(os.path.join(raw, "IR묶음.json")))
        _받은글표[raw] = 표
    p = next((_받은글표[raw][u.rstrip("/")] for u in _재._주소들(s) if u.rstrip("/") in _받은글표[raw]), None)
    p = os.path.join(os.path.dirname(os.path.abspath(raw)), p.replace("/", os.sep)) if p else None
    return "sha256:" + _쌓._해시(p) if p and os.path.isfile(p) else None


# ══════════════════════════════════════════════════════════ 발언

def _말종류(번호, 종류, 글):
    """회사 발언 칸의 말은 낱말로 가른다. 한 종류의 낱말만 있을 때만 안다. 모르면 None."""
    if 종류 and 번호.split(":")[1] != "company_voice":
        return 종류
    맞 = [k for k, 꼴 in 설정읽기()["발언종류낱말"].items() if re.search(꼴, 글 or "", re.I)]
    return 맞[0] if len(맞) == 1 else None


def _열쇠(종류, 금, 기간):
    """같은 말로 볼 수 있는 `사건` 열쇠. 종류 · 금액 · 끝나는 해 가운데 하나라도 모르면 애매하므로 None."""
    return "사건:%s:%s:%d:%d" % (종류, 금["통화"], round(금["값"]), 기간[1]) if 종류 and 금 and 기간 else None


def _발언들(회, m, 원, 회사, 판):
    일 = {t["번호"]: t for t in m.일감}
    낸 = []
    for s in m.사실.values():
        t = 일.get(s["번호"])                                    # 회사 전망 장부의 줄만
        if s["종류"] != "전망" or not t or ":".join(s["번호"].split(":")[:2]) not in 설정읽기()["발언칸"]:
            continue
        금 = {"통화": t["금액"][0], "값": t["금액"][1]} if t.get("금액") else None
        기 = list(t["기간"]) if t.get("기간") else None
        종 = _말종류(s["번호"], t.get("종류"), s["이름"])
        번 = s.get("접수번호")
        문 = 원.열기(번)[:1] if 번 else []
        낸.append({"형식": 발언형식, "회사": 회사, "번호": s["번호"], "사건": _열쇠(종, 금, 기), "종류": 종 or "모름", "이름": s["이름"], "말한날": s.get("공표일"),
                  "대상기간": 기, "기간": s.get("기간"), "금액": 금, "내용": _거른내용(s.get("내용"), "줄"),
                  "출처들": [{"번호": s["번호"], "글": s["이름"], "갈래": "공시" if 번 else "웹" if s.get("주소") or "://" in (s.get("출처") or "") else "그밖", "접수번호": 번,
                           "주소": s.get("주소"), "자리": (s.get("출처") or "")[:200] or None, "공표일": s.get("공표일"), "조회일": s.get("조회일"),
                           "확인상태": s.get("확인상태"), "원문해시": 문[0].해시 if 문 else _받은글해시(회.raw, s)}],
                  "같은일후보": [], "실현": None, "키트판": 판})
    return 낸


def _판정들(raw):
    """연결 장부가 정한 같은 일. 낸다: ({번호 짝: 같은 일 | 다른 일}). 장부가 없으면 빈 표."""
    낸 = {}
    for x in (_쌓._읽기(os.path.join(raw, "연결장부.json")) or {}).get("사건") or []:
        줄 = [b for b in x.get("줄") or [] if isinstance(b, str)]
        for a in 줄:
            for b in 줄:
                if a != b and x.get("판정") in ("같은 일", "다른 일"):
                    낸[(a, b)] = x["판정"]
    return 낸


def _번호들(x):
    return {x["번호"]} | {y.get("번호") for y in x.get("출처들") or []}


def _글자리들(x):
    """그 말이 실린 기사 주소와 공시 접수번호. 주소 칸이 비면 출처 글에 적힌 주소를 본다."""
    낸 = set()
    for y in x["출처들"]:
        낸 |= {u.rstrip("/") for u in ([y["주소"]] if y.get("주소") else re.findall(r"https?://[^\s)」,]+", y.get("자리") or ""))}
        낸 |= {y["접수번호"]} if y.get("접수번호") else set()
    return 낸


def _견줌(a, b, 판정, 다른회차=False):
    """두 발언이 같은 말인가. 낸다: 같음 | 후보 | None. 같은 기사나 공시에서 온 것은 다른 회차에서 온 줄끼리만 후보로 본다."""
    if _번호들(a) & _번호들(b):
        return "같음"
    정 = {판정[(x, y)] for x in _번호들(a) for y in _번호들(b) if (x, y) in 판정}
    if 정:
        return "같음" if 정 == {"같은 일"} else None
    if b["번호"] in (a.get("다른일") or []) or a["번호"] in (b.get("다른일") or []):
        return None
    if a.get("사건") and a["사건"] == b.get("사건"):
        return "같음"
    금a, 금b, 기a, 기b = a.get("금액"), b.get("금액"), a.get("대상기간"), b.get("대상기간")
    금같 = 금a and 금b and 금a["통화"] == 금b["통화"] and abs(금a["값"] - 금b["값"]) <= 1e-6 * max(금a["값"], 금b["값"])
    if ((금같 or (다른회차 and _글자리들(a) & _글자리들(b)))
            and (a["종류"] == b["종류"] or "모름" in (a["종류"], b["종류"])) and (not 기a or not 기b or (기a[0] <= 기b[1] and 기b[0] <= 기a[1]))):
        return "후보"
    return None


def _합침(옛, 새):
    """새 글을 옛 줄의 출처로 더한다. 실현과 사람이 단 표지는 그대로다. 낸다: 바뀌었나."""
    def 표(y):
        return y.get("번호"), y.get("주소") or y.get("자리"), y.get("공표일")
    있 = {표(y) for y in 옛["출처들"]}
    더 = [y for y in 새["출처들"] if 표(y) not in 있]
    옛["출처들"] += 더
    날들 = [y["공표일"] for y in 옛["출처들"] if y.get("공표일")]
    옛["말한날"] = min(날들) if 날들 else None
    if 옛["종류"] == "모름" or not 옛.get("대상기간"):
        for k in ("종류", "대상기간", "사건"):
            옛[k] = 새[k] if not 옛.get(k) or 옛[k] == "모름" else 옛[k]
    return bool(더)


def _후보잇기(x, y):
    for a, b in ((x, y), (y, x)):
        a["같은일후보"] = sorted(set(a.get("같은일후보") or []) | {b["번호"]})


def 발언모으기(옛들, 새들, 판정=None):
    """새 발언을 옛 줄에 더한다. 낸다: (줄들, 더한 줄 수, 출처를 더한 수)."""
    판정 = 판정 or {}
    줄들, 더, 출 = [dict(x) for x in 옛들], 0, 0
    for a, b in {k for k, v in 판정.items() if v == "다른 일"}:        # 사람이나 뼈대가 다른 일이라 했다. 후보를 푼다
        for x in 줄들:
            if a in _번호들(x):
                남의 = {y["번호"] for y in 줄들 if y is not x and b in _번호들(y)}
                x["같은일후보"] = [n for n in x.get("같은일후보") or [] if n not in 남의]
                x["다른일"] = sorted(set(x.get("다른일") or []) | 남의)
    새줄 = []
    for 새 in 새들:
        새 = dict(새)
        같 = [x for x in 줄들 if _견줌(x, 새, 판정) == "같음"]
        if 같:
            출 += _합침(같[0], 새)
            for x in 같[1:]:                                    # 두 줄이 이제 같은 일로 정해졌다. 실현이 적힌 줄은 남긴다
                if not x.get("실현"):
                    _합침(같[0], x)
                    같[0]["같은일후보"] = sorted(set(같[0].get("같은일후보") or []) | set(x.get("같은일후보") or []) - {같[0]["번호"]})
                    줄들.remove(x)
                    for y in 줄들:
                        if x["번호"] in (y.get("같은일후보") or []):
                            y["같은일후보"] = sorted(({같[0]["번호"]} | set(y["같은일후보"])) - {x["번호"], y["번호"]})
        else:
            줄들.append(새)
            새줄.append(새)
            더 += 1
            같 = [새]
        for x in 줄들:
            if x is not 같[0] and _견줌(x, 같[0], 판정) == "후보":
                _후보잇기(x, 같[0])
    이번 = {n for x in 새들 for n in _번호들(x)}
    for x in [x for x in 줄들 if not _번호들(x) & 이번]:              # 앞 회차에만 있는 줄. 이번 회차의 새 줄이 같은 기사의 다른 옮김일 수 있다
        for y in 새줄:
            if any(y is z for z in 줄들) and _견줌(x, y, 판정, 다른회차=True) == "후보":
                _후보잇기(x, y)
    있는 = {x["번호"] for x in 줄들}
    for x in 줄들:
        x["같은일후보"] = [n for n in x.get("같은일후보") or [] if n in 있는 and n != x["번호"]]
    return 줄들, 더, 출


def 발언세기(줄들):
    """발언이 몇 건인가. 같은 일 후보로 이어진 줄은 풀릴 때까지 한 건으로 센다. 기저율이 이것으로 센다."""
    표 = {x["번호"]: x for x in 줄들}
    본, 수 = set(), 0
    for n in 표:
        if n in 본:
            continue
        수 += 1
        볼 = [n]
        while 볼:
            a = 볼.pop()
            if a in 본 or a not in 표:
                continue
            본.add(a)
            볼 += 표[a].get("같은일후보") or []
    return 수


# ══════════════════════════════════════════════════════════ 서랍

def 옮겨적기(d, 지금):
    """줄 하나를 지금 판으로. 모르는 판이면 None."""
    for _ in range(50):
        if not isinstance(d, dict) or d.get("형식") == 지금:
            return d if isinstance(d, dict) else None
        f = 옮김.get(d.get("형식"))
        if f is None:
            return None
        d = f(dict(d))
    return None


def _파일읽기(p, 형식):
    """낸다: (줄들, 읽지 못한 글들). 모르는 판과 깨진 줄은 글 그대로 돌려준다."""
    줄들, 모르는 = [], []
    if os.path.isfile(p):
        with io.open(p, encoding="utf-8") as f:
            for 글 in f:
                if not 글.strip():
                    continue
                try:
                    d = 옮겨적기(json.loads(글), 형식)
                except ValueError:
                    d = None
                if d is None:
                    모르는.append(글.rstrip("\n"))
                else:
                    줄들.append(d)
    return 줄들, 모르는


def 서랍곳(서랍, 국가, 종목):
    import 원천축적 as _원                                      # noqa: PLC0415
    return os.path.join(쌓기잠금.공용뿌리(), 서랍, 국가, re.sub(r'[\\/:*?"<>|\s]+', "_", _원.종목정리(국가, 종목)))


def 읽기(서랍, 국가, 종목, T=None, 재무기준일=None):
    """쌓인 줄을 읽는다. 낸다: (줄들, 셈). 이력 · 틀림 줄은 빼고, T 를 주면 그 뒤에 나왔거나 나온 날을 모르는 줄도 뺀다.
    셈 = {모르는판, 이력, 틀림, 뒤, 공표일모름}."""
    셈, 낸 = collections.Counter(), []
    형식 = {"사실": 사실형식, "발언": 발언형식}[서랍]
    for p in sorted(glob.glob(os.path.join(glob.escape(서랍곳(서랍, 국가, 종목)), "*.jsonl"))):
        if 재무기준일 and os.path.basename(p) != "%s.jsonl" % 재무기준일:
            continue
        줄들, 모르는 = _파일읽기(p, 형식)
        셈["모르는판"] += len(모르는)
        for x in 줄들:
            if x.get("이력") or x.get("틀림"):
                셈["이력" if x.get("이력") else "틀림"] += 1
                continue
            if T:
                if 서랍 == "발언":                               # 그날까지 나온 글만 남긴다
                    남 = [y for y in x["출처들"] if y.get("공표일") and _뒤.날판정(_뒤.공표날(y["공표일"]), T) != "뒤"]
                    판 = "안" if 남 else "뒤" if any(y.get("공표일") for y in x["출처들"]) else "공표일모름"
                    x = dict(x, 출처들=남)
                else:
                    날 = _뒤.공표날(x["출처"].get("공표일"))
                    판 = "공표일모름" if 날 is None else "뒤" if _뒤.날판정(날, T) == "뒤" else "안"
                if 판 != "안":
                    셈[판] += 1
                    continue
            낸.append(x)
    return 낸, dict(셈)


def _적기(자리, 이름, 줄들, 모르는):
    """jsonl 과 목록을 적는다. 읽지 못한 줄은 글 그대로 뒤에 남긴다."""
    os.makedirs(자리, exist_ok=True)
    p, 목p = os.path.join(자리, 이름), os.path.join(자리, "목록.json")
    목 = _쌓._읽기(목p) if os.path.isfile(목p) else {"형식": 목록형식, "파일": {}}
    if not isinstance(목, dict) or 목.get("형식") != 목록형식:
        raise ValueError("%s 의 꼴을 모른다" % _쌓._상대(목p))
    with io.open(p + ".쓰는중", "w", encoding="utf-8") as f:
        for x in 줄들:
            f.write(json.dumps(x, ensure_ascii=False) + "\n")
        for 글 in 모르는:
            f.write(글 + "\n")
    os.replace(p + ".쓰는중", p)
    목["파일"][이름] = {"줄": len(줄들), "모르는줄": len(모르는), "sha256": _쌓._해시(p), "키트판": _쌓._키트판(), "넣은날": _쌓._지금()}
    _쌓._쓰기(목p, 목)
    return 목p


def _뜻(x):
    """번호가 달라도 같은 것을 말하는 줄인가를 보는 열쇠. 번호의 지문은 값까지 섞은 것이라 값이 바뀌면 번호도 바뀐다."""
    return (":".join(x["번호"].split(":")[:2]), x["이름"], x.get("기간"), json.dumps(x.get("내용"), ensure_ascii=False, sort_keys=True) if x.get("내용") else "")


def _값같음(a, b):
    if _수(a.get("값")) is not None and _수(b.get("값")) is not None:
        ua, ub = _돈단위.get(a.get("단위")), _돈단위.get(b.get("단위"))
        x, y = (a["값"] * ua, b["값"] * ub) if ua and ub else (a["값"], b["값"])
        return abs(x - y) <= 1e-9 * max(abs(x), abs(y)) and (bool(ua and ub) or a.get("단위") == b.get("단위"))
    return a.get("값") == b.get("값") and a.get("단위") == b.get("단위")


def 사실모으기(옛들, 새들):
    """새 사실을 옛 줄에 더한다. 낸다: (줄들, 더한 수, 어긋남 수)."""
    def 맞(x):
        return x["대조"]["결과"] == "같음"

    줄들, 더, 어 = [dict(x) for x in 옛들], 0, 0
    번표, 뜻표 = collections.defaultdict(list), collections.defaultdict(list)
    for x in 줄들:
        번표[(x["번호"], x["이름"], x.get("기간"))].append(x)
        뜻표[_뜻(x)].append(x)
    새뜻 = collections.Counter((_뜻(x), x["출처"].get("접수번호")) for x in 새들)
    for 새 in 새들:
        새, 접, 뜻 = dict(새), 새["출처"].get("접수번호"), _뜻(새)
        곁 = list(번표[(새["번호"], 새["이름"], 새.get("기간"))])
        if 새뜻[(뜻, 접)] == 1:                                  # 한 회차 안에서 이름이 겹치는 줄은 서로 다른 줄이다. 번호로만 본다
            곁 += [x for x in 뜻표[뜻] if all(x is not y for y in 곁)]
        같은곳 = [x for x in 곁 if x["출처"].get("접수번호") == 접]
        if any(_값같음(x, 새) for x in 같은곳):
            continue
        갈린 = list(같은곳)
        if 접 and (not 같은곳 or 맞(새)):                         # 정정이나 다음 보고서. 먼저 나온 공시의 줄이 이력이 된다
            for x in [x for x in 곁 if x["출처"].get("접수번호") not in (None, 접) and not x.get("이력")]:
                앞, 뒤 = sorted((x, 새), key=lambda y: (y["출처"].get("공표일") or "", y["출처"]["접수번호"]))
                if 맞(앞) and not 맞(뒤):                         # 원문에서 못 찾은 값이 찾은 값을 밀어내지 않는다
                    갈린 += [] if _값같음(앞, 뒤) else [x]
                else:
                    앞["이력"] = {"때": _쌓._지금(), "새접수번호": 뒤["출처"]["접수번호"]}
        if 갈린:
            for x in 갈린 + [새]:
                x["어긋남"] = True
            어 += 1
        줄들.append(새)
        번표[(새["번호"], 새["이름"], 새.get("기간"))].append(새)
        뜻표[뜻].append(새)
        더 += 1
    return 줄들, 더, 어


def 넣기(회, 성격):
    """재료에서 뽑아 두 서랍에 넣는다. 낸다: {사실: 장부 줄, 발언: 장부 줄}."""
    try:
        사, 발, 셈 = 뽑기(회, 성격)
    except (_재.입력틀림, _재.꼴어긋남) as e:                        # 캐시 탓이 아니다. 까닭을 적고 지나간다
        까 = "재료를 묶지 못했다: %s" % ("%s" % e).split("\n")[0][:140]
        return {k: {"상태": "안함", "까닭": 까} for k in ("사실", "발언")}
    낸 = {}
    이름 = "%s.jsonl" % (회.F or 회.T)
    자리 = 서랍곳("사실", 회.국가, 회.종목)
    if 사:
        with 쌓기잠금.잠금("사실_%s" % 회.회사자리):
            옛, 모 = _파일읽기(os.path.join(자리, 이름), 사실형식)
            줄들, 더, 어 = 사실모으기(옛, 사)
            목 = _적기(자리, 이름, 줄들, 모)
        낸["사실"] = {"상태": "됨", "수": len(사), "더함": 더, "어긋남": 어, "파일": 이름, "목록": _쌓._상대(목), "모르는판": len(모), "글이빈줄": 셈["글이빈줄"],
                    "대조": {k: 셈[k] for k in ("같음", "자리에 없음", "원문 없음", "대조 안 함")}}
    else:
        낸["사실"] = {"상태": "안함", "까닭": "재료에 담을 사실이 없다"}
    자리 = 서랍곳("발언", 회.국가, 회.종목)
    if 발:
        with 쌓기잠금.잠금("발언_%s" % 회.회사자리):
            옛, 모 = _파일읽기(os.path.join(자리, "발언.jsonl"), 발언형식)
            줄들, 더, 출 = 발언모으기(옛, 발, _판정들(회.raw))
            목 = _적기(자리, "발언.jsonl", 줄들, 모)
        낸["발언"] = {"상태": "됨", "수": len(발), "더함": 더, "출처더함": 출, "건": 발언세기(줄들), "파일": "발언.jsonl", "목록": _쌓._상대(목), "모르는판": len(모)}
    else:
        낸["발언"] = {"상태": "안함", "까닭": "회사가 앞날을 두고 한 말이 없다"}
    return 낸


def main(argv=None):
    ap = argparse.ArgumentParser(allow_abbrev=False, description="재료에서 사실 줄과 발언 줄을 뽑는다")
    ap.add_argument("--폴더", default=".", help="평가 폴더(기본 지금 폴더)")
    ap.add_argument("--낼", help="뽑은 줄을 적어 볼 파일(jsonl). 캐시에는 쓰지 않는다")
    ap.add_argument("--보기", nargs=2, metavar=("국가", "종목"))
    a = ap.parse_args(argv)
    if a.보기:
        for 서 in ("사실", "발언"):
            줄들, 셈 = 읽기(서, a.보기[0].upper(), a.보기[1])
            print("%s: %d줄%s%s" % (서, len(줄들), " · %d건" % 발언세기(줄들) if 서 == "발언" else "", "".join(" · %s %d" % kv for kv in 셈.items() if kv[1])))
        return 통과
    raw = os.path.join(os.path.abspath(a.폴더), "_raw")
    if not os.path.isdir(raw):
        print("입력 오류: _raw 가 없다(%s)" % raw)
        return 입력오류
    회 = _쌓.회차(raw)
    if not 회.국가 or not 회.종목:
        print("입력 오류: 국가나 종목을 모른다")
        return 입력오류
    try:
        사, 발, 셈 = 뽑기(회, _쌓.성격정하기(raw, 회.국가)[0])
    except (_재.입력틀림, _재.꼴어긋남) as e:
        print("재료를 묶지 못했다: %s" % e)
        return 발견
    if a.낼:
        with io.open(a.낼, "w", encoding="utf-8") as f:
            f.writelines(json.dumps(x, ensure_ascii=False) + "\n" for x in 사 + 발)
    print("사실 %d줄(담지 않은 재료 %d) · 발언 %d줄" % (len(사), 셈["안담음"], len(발)))
    print("대조: " + " · ".join("%s %d" % (k, 셈[k]) for k in ("같음", "자리에 없음", "원문 없음", "대조 안 함")))
    return 통과


if __name__ == "__main__":
    sys.exit(main())
