# -*- coding: utf-8 -*-
"""모델점검: 엑셀 없이 15번 검증 시트의 점검 154개를 판정한다(L1 카드 2 · 설계 10).

    python 스크립트/모델점검.py <가정.json> --격자 _raw/점검격자/부음.xlsx --출력 _raw/모델점검.json
                               [--대조 _raw/대조.txt] [--배포지문 <파일>]

기본 사슬(레터만 길)에서 워크북 마감 ⑥ 이 하던 판정을 엔진 장부와 붓기 결과 위에서 한다. 엑셀 앱 · LibreOffice · 엑셀 잠금을 쓰지 않는다.

  격자   붓기가 부은 내부 워크북(`_raw/점검격자/부음.xlsx`, 재계산 없음)을 openpyxl 로 읽는다.
         대조가 견주는 칸(`대조.견줄칸`)은 엔진 값으로 덮는다. 1번 결과 아홉 칸은 마감과 같은 `워크북마감.기입` 으로 채운다.
         15번 점검 줄의 수식(정의는 `생성기/납품시트/S15.jsonl` 하나)을 formulas 로 한 칸씩 풀고, 점검이 읽는 수식 칸(13번 소계 ·
         12번 입력 수식 · 방향점검 따위)은 따라가 푼다.
  격자 오류 칸  격자가 푼 칸 가운데 예외 · 엑셀 오류 값 · 순환 · 모르는 함수 · 여러 칸 배열 결과가 하나라도 있으면 판정 미완이다.
         점검 수식이 그 오류를 0 으로 받아도 막는다. 「못 풀었으니 통과」 길은 없다.
  판정   워크북 마감 ⑥ 과 같은 함수(`판정`)를 쓴다. 마감도 이 함수를 부른다.
  도구   (가) 엑셀 없이 뜻이 있는 다섯: I-152 일정 검산 · I-54 검증 시트 판 · I-51 격자 오류 값 · I-153 격자 순환 ·
         I-53 엔진 = 워크북(기본 사슬 formulas 대조 기록, `--대조`). 대조 기록이 없거나 어긋난 자리가 0 이 아니면 Error.
         (나) 넷(I-151 · I-52 · C-51 · I-154)은 워크북 파일 · 표지 · 의견 칸 · 문서 속성을 본다. 「워킹파일 길」 로 적고 숨기지 않는다.

해석기: formulas 판은 requirements.txt 에 고정한다. formulas 의 SEARCH 는 와일드카드(* ? ~)를 모른다. 엑셀 규칙의 SEARCH 로 갈아 끼운다
(빈칸은 글 ""). 갈음은 이 파일 `해석기준비` 한 곳이며 대조(formulas)도 같은 것을 부른다. 날짜 칸은 엑셀 일련번호(1899-12-30 기준)로 넣는다.

기록 `_raw/모델점검.json`(형식 「모델점검/1」)은 워크북 마감 기록과 같은 키(판정 · 가정 · 엔진 · 모델점검 · 미완목록 · 사람대기목록)를 쓴다.
넘긴몫 · 레터 · 게이트가 같은 코드로 읽는다. 곁에 실행 기록(`<출력>.실행.json`)을 남긴다. 받는 쪽은 `실행기록.점검받기`.
이름에 「마감」 을 넣지 않는다(`실행기록.마감후보` 의 `*마감*.json` 에 걸리지 않게).

종료 코드: 0 통과 · 1 미완 · 2 입력오류(파일 · JSON · 좌표 지도 · 엔진 · formulas 없음).
"""
import argparse
import collections
import copy
import datetime
import hashlib
import importlib
import io
import json
import os
import re
import subprocess
import sys
import time

여기 = os.path.dirname(os.path.abspath(__file__))
if 여기 not in sys.path:
    sys.path.insert(0, 여기)

import 좌표  # noqa: E402
from 종료코드 import 통과, 발견, 입력오류  # noqa: E402

형식 = "모델점검/1"
도구이름 = "모델점검"                    # 실행 기록의 도구 이름
시나리오목록 = ("비관", "기준", "낙관")
표시들 = ("OK", "Error", "Review", "N/A")
의견최소 = 15
의견한마디 = {"해당 없음", "확인함", "이상 없음", "상동", "-", "확인", "OK", "검토함", "문제 없음"}
투자자까닭 = "투자자 모드"                  # 사람대기목록 까닭: 투자자 모드라 의견을 적을 회계사가 없다(넘긴몫이 투자자 갈래로 가른다)
워킹파일몫 = {"도구": ["I-151", "I-52", "C-51", "I-154"],
           "마감": ["총괄 칸", "옛 판정 글", "링크 수 경보", "1번 기입 · 18번 · 쉬운 말 칸", "접은 줄 · 서식"],
           "게이트": ["평가 모델 파일 = 마감본"]}
엑셀만도구 = tuple(워킹파일몫["도구"])


class 점검오류(Exception):
    pass


# ───────────────────────────── 판정 공통(워크북마감 ⑥ 과 같은 함수) ─────────────────────────────
def 의견요건(글, 원=None, 회차=None):
    """검토 의견이 요건(15자 이상 · 한마디가 아님 · 보고됨이 아님)을 채우는가. 모자란 까닭 글(채우면 None).
    `원` = 가정 `검토의견.<번호>` 한 건(사람근거를 읽는다) · `회차` = 사람근거 · 출처를 잴 폴더. 에이전트가 판단 대기 · 보고로 적은 의견은 닫지 않는다(`닫힘판정.py`)."""
    글 = ("%s" % (글 or "")).strip()
    if not 글:
        return "검토 의견 없음"
    if 글 in 의견한마디:
        return "검토 의견이 한마디(「%s」)다" % 글
    if len(글) < 의견최소:
        return "검토 의견이 %d자다(%d자 이상)" % (len(글), 의견최소)
    _닫 = importlib.import_module("닫힘판정")
    판 = _닫.판정(글, _닫.사람근거주장(원), 회차=회차)
    if not 판["닫힘"]:
        return "검토 의견이 보고됨(미결)이다: %s. 사람 답(`넘긴몫.py 가정.json --사유 <번호> \"<답>\" --사람 --근거 _raw/사람답/<파일>`)이나 [원문 · 사실 종류] 사실 근거로 닫는다" % 판["까닭"]
    return None


def 사람줄연결(가정, 가정경로):
    """15번 검토사항 번호별로 그 번호를 가리키는 넘긴 몫 사람 몫 미결 줄 목록(V1~V4 사람이 볼 것 · critical · 멈춤 문항 …).
    그 줄이 미결이면 같은 항목의 15번 의견은 사람 답을 기다린다. 미완으로 다시 세지 않는다. 장부를 못 읽으면 빈 사전(종전대로 미완)."""
    try:
        넘 = importlib.import_module("넘긴몫")
        _n, 줄 = 넘.미결수(가정, 가정경로, 자체검사포함=False)
    except Exception:                                        # noqa: BLE001
        return {}
    낸 = {}
    for x in 줄:
        if x.get("종류") not in 넘.사람몫종류 or x.get("종류") == 넘.십오번대기종류:
            continue
        for r in set(re.findall(r"(?<![\w.-])(R-\d+)(?!\d)", "%s" % (x.get("글") or ""))):
            낸.setdefault(r, []).append(x)
    return 낸


def _금액글(v):
    if not isinstance(v, (int, float)) or isinstance(v, bool):
        return "%s" % (v if v not in (None, "") else "—")
    return "{:,.0f}".format(v) if abs(v) >= 100 else ("%.4g" % v)


def 판정(줄들, 가정, 가정경로, 빈자리=None):
    """15번 점검 줄의 결과로 미완 · 사람대기를 가른다(워크북 마감 ⑥ 의 본문. 마감과 모델점검이 같이 부른다).

    줄들 = [(점검 p, 판{시나리오: 값}, 표{시나리오: 값}, 의견, 값A, 값B)] (워크북에 없는 줄은 넣지 않는다)
    낸 것: (점검결과[], 미완[(갈래, 번호, 이름, 글)], 사람대기[], 셈 Counter, 모드글)
    판정 · 표시 칸 꼴이 틀리면 정합성 미완. 정합성 · 완결성이 울리면 미완. 검토사항이 울리면 의견 요건을 보고, 모자라면 보고됨 ·
    넘긴 몫 사람 줄 미결 · 투자자 모드는 사람대기, 그 밖은 미완."""
    빈자리 = 빈자리 or {}
    미완, 사람대기, 점검결과 = [], [], []
    셈 = collections.Counter()
    연결 = None
    try:                                   # 투자자 모드: 의견을 적을 회계사가 없다. 의견이 모자란 검토사항은 넘긴 몫으로 보낸다(레터 「평가의 한계」)
        모드 = importlib.import_module("판단모형").모드읽기(가정)
        모드글 = None
    except ValueError as e:                # 틀린 모드 값은 회계사 모드처럼 미완으로 둔다(게이트 ⑤ 가 모드 값을 따로 막는다)
        모드, 모드글 = None, "%s — 검토사항은 회계사 모드처럼 판정" % e
    for p, 판, 표, 의견, 값A, 값B in 줄들:
        울린 = [시 for 시 in 시나리오목록 if 판.get(시) in (1, 1.0)]
        한 = collections.OrderedDict([("id", p["id"]), ("구분", p["구분"]), ("이름", p["이름"]),
                                     ("판정", {시: 판.get(시) for 시 in 시나리오목록}), ("표시", {시: 표.get(시) for 시 in 시나리오목록}),
                                     ("값A", 값A), ("값B", 값B), ("의견", 의견)])
        점검결과.append(한)
        틀린표시 = [시 for 시 in 시나리오목록 if 표.get(시) not in 표시들]
        틀린판정 = [시 for 시 in 시나리오목록 if 판.get(시) not in (0, 1, 0.0, 1.0)]
        if 틀린표시 or 틀린판정:
            미완.append(("정합성", p["id"], p["이름"], "판정 %s · 표시 %s — 판정은 0 또는 1, 표시는 OK · Error · Review · N/A 다"
                       % (판.get(시나리오목록[0]), 표.get(시나리오목록[0]))))
            셈["표시"] += 1
            continue
        if not 울린:
            continue
        if p["구분"] in ("정합성", "완결성"):
            셈[p["구분"]] += 1
            자리글 = ""
            if 빈자리.get(p["id"]):
                x = 빈자리[p["id"]]
                자리글 = " — 빈 칸: %s%s" % (" · ".join(x[:8]), " 외 %d" % (len(x) - 8) if len(x) > 8 else "")
            미완.append((p["구분"], p["id"], p["이름"], "%s — 값 A %s · 값 B %s%s" % (" · ".join(울린), _금액글(값A), _금액글(값B), 자리글)))
        else:
            셈["검토 신호"] += 1
            _원의견 = (가정.get("검토의견") or {}).get(p["id"])
            모자람 = 의견요건(의견, _원의견, os.path.dirname(os.path.abspath(가정경로)))
            if 모자람:
                # 사람 판단 대기. 의견이 보고 · 판단 대기(닫힘판정 보고됨)거나, 같은 번호를 묻는 넘긴 몫 사람 몫 줄이 미결이다.
                # 미완에 넣지 않고 사람대기목록에 적는다. 닫는 길은 넘긴몫 사람 몫 줄(사람 답 파일)뿐이다. 에이전트 글로 닫히지 않는다
                if 연결 is None:
                    연결 = 사람줄연결(가정, 가정경로)
                대기줄 = 연결.get(p["id"]) or []
                if 모자람.startswith("검토 의견이 보고됨") or 대기줄 or 모드 == "투자자":
                    셈["사람 판단 대기"] += 1
                    사람대기.append(collections.OrderedDict([
                        ("번호", p["id"]), ("이름", p["이름"]),
                        ("까닭", "넘긴몫" if 대기줄 else ("보고됨" if 모자람.startswith("검토 의견이 보고됨") else 투자자까닭)),
                        ("넘긴몫키", [x["키"] for x in 대기줄]),
                        ("글", "%s: %s" % (" · ".join(울린), ("같은 항목을 묻는 넘긴 몫 줄 미결: " + " · ".join(
                            "%s %s" % (x["종류"], (x.get("글") or "")[:40]) for x in 대기줄[:3])) if 대기줄 else 모자람))]))
                    continue
                셈["검토사항"] += 1
                미완.append(("검토사항", p["id"], p["이름"], "%s — %s. 가정 파일 「검토의견」의 %s 에 적는다" % (" · ".join(울린), 모자람, p["id"])))
            else:
                셈["의견 기재"] += 1
    return 점검결과, 미완, 사람대기, 셈, 모드글


def 일정검산(가정, 가정경로):
    """I-152 굳힌 일정의 일치 낸 것: (판정 0/1/None, 글). `일정전개.py --검산` 의 종료 코드. 입력 오류(2)면 점검오류."""
    if not isinstance(가정.get("일정"), dict):
        return None, "일정 구획 없음"
    r = subprocess.run([sys.executable, os.path.join(여기, "일정전개.py"), 가정경로, "--검산"], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", env=dict(os.environ, PYTHONIOENCODING="utf-8"))
    if r.returncode == 2:
        raise 점검오류("일정전개 --검산 이 입력 오류로 끝났다:\n%s" % ((r.stdout or "") + (r.stderr or ""))[-1500:])
    return (0 if r.returncode == 0 else 1), "일정전개 --검산: %s(종료 코드 %d)" % (
        "굳힌 값 = 일정" if r.returncode == 0 else "가정 파일의 굳힌 값 · 지문이 일정 구획과 어긋난다", r.returncode)


def 판다른줄(wb, 지, 줄들):
    """I-54: 15번 번호 · 점검 항목이 점검목록과 다른 줄 목록(워크북마감과 같은 셈)."""
    판다른 = []
    이름 = 지.시트("15")
    for p, r, 자리 in 줄들:
        if r is None:
            판다른.append("%s 줄이 없다" % p["id"])
            continue
        번호값, 이름값 = wb[이름][자리["번호"]].value, wb[이름][자리["이름"]].value
        if 번호값 != p["id"] or 이름값 != p["이름"]:
            판다른.append("%s (워크북 %s · %s)" % (p["id"], 번호값, 이름값))
    return 판다른


# ───────────────────────────── 해석기(formulas) ─────────────────────────────
def 고정판():
    """requirements.txt 에 고정한 formulas 판(「formulas==1.3.4」). 없으면 None."""
    for p in (os.path.join(여기, "..", "requirements.txt"), os.path.join(여기, "requirements.txt")):
        try:
            for 줄 in io.open(p, encoding="utf-8"):
                m = re.match(r"^\s*formulas\s*==\s*([0-9][^\s;#]*)", 줄)
                if m:
                    return m.group(1)
        except OSError:
            continue
    return None


def _오류값인가(v):
    return "XlError" in type(v).__name__


def _찾기한(찾, 글, 시작=1):
    """엑셀 SEARCH 한 칸: 대소문자 무시, * 는 아무 글자열, ? 는 한 글자, ~ 는 다음 글자를 그대로. 못 찾으면 #VALUE!."""
    import schedula as sh                                   # noqa: PLC0415
    from formulas.tokens.operand import Error as _XE        # noqa: PLC0415
    for v in (찾, 글, 시작):
        if _오류값인가(v):
            return v
    빈 = lambda v: "" if (v is sh.EMPTY or v is None) else ("%s" % v)  # noqa: E731
    찾, 글 = 빈(찾), 빈(글)
    try:
        시작 = int(시작) if not (시작 is sh.EMPTY or 시작 is None) else 1
    except (TypeError, ValueError):
        return _XE.errors["#VALUE!"]
    if 시작 < 1 or 시작 > len(글) + 1:
        return _XE.errors["#VALUE!"]
    pat, i = "", 0
    while i < len(찾):
        c = 찾[i]
        if c == "~" and i + 1 < len(찾):
            pat += re.escape(찾[i + 1])
            i += 2
            continue
        pat += ".*?" if c == "*" else ("." if c == "?" else re.escape(c))
        i += 1
    m = re.compile(pat, re.I | re.S).search(글, 시작 - 1)
    return m.start() + 1 if m else _XE.errors["#VALUE!"]


def _SEARCH(찾, 글, 시작=1):
    import numpy as np                                      # noqa: PLC0415
    r = np.vectorize(_찾기한, otypes=[object])(찾, 글, 시작)
    return r.item() if r.shape == () else r


갈음함수 = {"SEARCH": _SEARCH}


def 해석기준비():
    """formulas 를 들여오고 갈음 함수를 끼운다 낸 것: {"이름", "판", "고정판", "갈음"}. formulas 가 없으면 점검오류."""
    try:
        import formulas                                     # noqa: PLC0415
    except ImportError as e:
        raise 점검오류("formulas 가 없다(키트 필수 패키지 · requirements.txt): %s" % e)
    표 = formulas.get_functions()
    for k, f in 갈음함수.items():
        표[k] = f
    return {"이름": "formulas", "판": getattr(formulas, "__version__", None), "고정판": 고정판(), "갈음": sorted(갈음함수)}


def 날짜수(v):
    """엑셀은 날짜를 일련번호로 셈한다. openpyxl 이 준 날짜를 같은 수로(1899-12-30 기준). 안 바꾸면 날짜 뺄셈이 #VALUE! 다(12번 G12)."""
    if isinstance(v, datetime.datetime):
        return (v - datetime.datetime(1899, 12, 30)).total_seconds() / 86400.0
    if isinstance(v, datetime.date):
        return float((v - datetime.date(1899, 12, 30)).days)
    return v


_주소꼴 = re.compile(r"^(?:'?(.+?)'?!)?(\$?[A-Z]+\$?\d+)(?::(\$?[A-Z]+\$?\d+))?$")


class 격자:
    """칸 하나씩 푸는 격자. 덮개 = {(시트 이름 대문자, 칸): 엔진 값}. 하나라도 못 풀면 `오류` 에 칸과 까닭이 남는다."""
    한칸범위함수 = ("COUNTBLANK(",)          # 한 칸 주소도 범위로 받아야 하는 함수

    def __init__(self, wb, 덮개, 식캐시, 주입=()):
        self.wb = wb
        self.덮개 = 덮개
        self.식캐시 = 식캐시
        self.주입 = set(주입)                      # 시험 전용: 이 칸을 풀 때 예외를 낸다
        self.값 = {}
        self.센 = collections.Counter()
        self.이름 = {n.upper(): n for n in wb.sheetnames}
        self.진행 = set()
        self.오류 = collections.OrderedDict()      # {(시트, 칸): 까닭}

    def _식(self, 글):
        f = self.식캐시.get(글)
        if f is None:
            import formulas                         # noqa: PLC0415
            f = formulas.Parser().ast(글)[1].compile()          # 모르는 함수 · 해석 실패는 예외로 올라가 격자 오류가 된다
            self.식캐시[글] = f
        return f

    def 칸(self, 시트, a):
        import schedula as sh                       # noqa: PLC0415
        from formulas.tokens.operand import Error as _XE     # noqa: PLC0415
        키 = (시트.upper(), a)
        if 키 in self.값:
            return self.값[키]
        if 시트.upper() not in self.이름:
            raise 점검오류("격자가 모르는 시트를 읽으려 했다: %s" % 시트)
        ws = self.wb[self.이름[시트.upper()]]
        if 키 in self.진행:                          # 순환. 빈칸으로 받지 않는다
            self.오류[(ws.title, a)] = "순환"
            return _XE.errors["#VALUE!"]
        if 키 in self.덮개:
            v = self.덮개[키]
            self.센["엔진"] += 1
            v = sh.EMPTY if v is None else v
        else:
            raw = ws[a].value
            if hasattr(raw, "text"):                 # ArrayFormula
                raw = raw.text
            if isinstance(raw, str) and raw.startswith("="):
                self.진행.add(키)
                try:
                    if 키 in self.주입:
                        raise RuntimeError("주입")
                    v = self.풀기(raw, ws.title)
                except RecursionError:
                    v = _XE.errors["#VALUE!"]
                    self.오류[(ws.title, a)] = "예외 RecursionError"
                except Exception as e:  # noqa: BLE001: 예외는 글이 아니라 엑셀 오류 값으로 넘기고 격자 오류로 센다
                    v = _XE.errors["#VALUE!"]
                    self.오류[(ws.title, a)] = "예외 %s: %s" % (type(e).__name__, ("%s" % e)[:80])
                self.진행.discard(키)
                if _오류값인가(v) and (ws.title, a) not in self.오류:
                    self.오류[(ws.title, a)] = "오류 값 %s" % v
                if not ws.title.split(".")[0] == "15":
                    self.센["수식:" + ws.title] += 1
            else:
                v = sh.EMPTY if raw is None else 날짜수(raw)
        self.값[키] = v
        return v

    def 풀기(self, 글, 시트):
        import numpy as np                                  # noqa: PLC0415
        from openpyxl.utils.cell import coordinate_from_string, column_index_from_string, get_column_letter  # noqa: PLC0415
        f = self._식(글)
        한칸배열 = any(x in 글.upper() for x in self.한칸범위함수)
        들 = []
        for ref in f.inputs:
            m = _주소꼴.match(ref)
            if not m:
                raise 점검오류("주소를 못 풀었다: %s" % ref)
            s = m.group(1) or 시트
            a = m.group(2).replace("$", "")
            b = (m.group(3) or m.group(2)).replace("$", "")
            if a == b and not 한칸배열:
                들.append(self.칸(s, a))
                continue
            ca, ra = coordinate_from_string(a)
            cb, rb = coordinate_from_string(b)
            c1, c2 = column_index_from_string(ca), column_index_from_string(cb)
            arr = np.empty((rb - ra + 1, c2 - c1 + 1), dtype=object)
            for i, r in enumerate(range(ra, rb + 1)):
                for j, c in enumerate(range(c1, c2 + 1)):
                    arr[i, j] = self.칸(s, "%s%d" % (get_column_letter(c), r))
            들.append(arr)
        v = f(*들)
        v = getattr(v, "value", v)
        if isinstance(v, np.ndarray):
            if v.size != 1:                                 # 한 칸 수식이 여러 칸 배열을 냈다. 첫 칸을 골라 쓰지 않는다
                raise 점검오류("한 칸 수식이 %s 배열을 냈다" % (v.shape,))
            v = v.ravel()[0]
            v = getattr(v, "value", v)
        if _오류값인가(v):
            return v
        if isinstance(v, np.bool_):
            v = bool(v)
        elif isinstance(v, (np.floating, np.integer)):
            v = v.item()
        return v


def 평범(v):
    import schedula as sh                                   # noqa: PLC0415
    if v is sh.EMPTY:
        return None
    if _오류값인가(v):
        return "%s" % v
    if isinstance(v, bool):
        return int(v)
    return v


# ───────────────────────────── 정의 · 가정 해시 ─────────────────────────────
def _해시(바이트):
    return hashlib.sha256(바이트).hexdigest()


def 파일해시(p):
    with open(p, "rb") as f:
        return _해시(f.read())


def 가정해시(가정):
    """워크북마감 · 레터 장부와 같은 셈(정렬한 키 · 공백 없는 JSON 의 sha256)."""
    return _해시(json.dumps(가정, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))


def 정의곳():
    """낸 것: {"S15": 경로, "점검목록": 경로}. S15 는 짓기와 같은 생성기 폴더(`스캐폴드짓기.생성기곳`)."""
    import 스캐폴드짓기                                       # noqa: PLC0415
    return {"S15": os.path.join(스캐폴드짓기.생성기곳(), "납품시트", "S15.jsonl"),
            "점검목록": os.path.join(여기, "점검목록.json")}


def 정의해시():
    """지금 키트의 점검 정의 해시 낸 것: {"S15": 해시, "점검목록": 해시, "점검목록판": 판}. 파일이 없으면 그 칸 None."""
    낸 = {}
    for k, p in 정의곳().items():
        낸[k] = 파일해시(p) if os.path.isfile(p) else None
    try:
        with io.open(정의곳()["점검목록"], encoding="utf-8") as f:
            낸["점검목록판"] = json.load(f).get("판")
    except (OSError, ValueError):
        낸["점검목록판"] = None
    return 낸


# ───────────────────────────── 본체 ─────────────────────────────
def _덮개(지, E, 시나리오시트, 시나리오칸, 시):
    import 대조                                               # noqa: PLC0415
    덮개 = {}
    for 시번, 칸번, v in 대조.견줄칸(지, E):
        이름, a = 지.자리(시번, 칸번)
        if a:
            덮개[(이름.upper(), a.replace("$", ""))] = v
    덮개[(시나리오시트.upper(), 시나리오칸)] = 시
    return 덮개


def 격자풀기(wb, 지, E전부, 줄들, 시나리오들=시나리오목록, 주입=()):
    """세 시나리오 격자를 풀어 낸 것: (결과 {id: {판정, 표시, 값A, 값B, 의견}}, 격자 오류 {(시트, 칸): (시나리오, 까닭)}, 센 칸)."""
    import 워크북마감 as _마                                  # noqa: PLC0415
    시나리오시트, 시나리오칸 = 지.자리(*_마.적용시나리오칸)
    S15 = 지.시트("15")
    식캐시 = {}
    결과 = collections.OrderedDict()
    오류 = collections.OrderedDict()
    센 = collections.Counter()
    for 시 in 시나리오들:
        g = 격자(wb, _덮개(지, E전부[시], 시나리오시트, 시나리오칸.replace("$", ""), 시), 식캐시, 주입)
        for p, r, 자리 in 줄들:
            if r is None:
                continue
            한 = 결과.setdefault(p["id"], {"판정": {}, "표시": {}, "값A": None, "값B": None, "의견": None})
            for 열, 키 in (("결과", "판정"), ("표시", "표시")):
                if 자리.get(열):
                    한[키][시] = 평범(g.칸(S15, 자리[열].replace("$", "")))
            if 시 == "기준":
                for 열 in ("값A", "값B", "의견"):
                    if 자리.get(열):
                        한[열] = 평범(g.칸(S15, 자리[열].replace("$", "")))
        센.update(g.센)
        for k, v in g.오류.items():
            오류.setdefault(k, (시, v))
    return 결과, 오류, 센


def 점검(가정경로, 격자워크북, 대조곳=None):
    """낸 것: (기록 dict, 화면 줄들, 종료 코드). 입력이 틀리면 점검오류."""
    시작 = time.time()
    try:
        with io.open(가정경로, encoding="utf-8") as f:
            가정 = json.load(f)
    except (OSError, ValueError) as e:
        raise 점검오류("가정 JSON 을 읽지 못했다: %s" % e)
    if not os.path.isfile(격자워크북):
        raise 점검오류("격자 워크북이 없다: %s (짓기 · 붓기를 `_raw/점검격자/` 로 먼저 돌린다)" % 격자워크북)
    해석기 = 해석기준비()
    import openpyxl                                          # noqa: PLC0415
    import 옛꼴다리                                           # noqa: PLC0415
    import 워크북마감 as _마                                  # noqa: PLC0415
    import 실행기록 as _기                                    # noqa: PLC0415
    import dcf엔진                                           # noqa: PLC0415
    새가정 = 옛꼴다리.새꼴가정(가정) if 옛꼴다리.옛판인가(가정) else 가정
    try:
        지 = 좌표.지도찾기(격자워크북)
    except 좌표.좌표오류 as e:
        raise 점검오류("%s" % e)
    목록 = _마.점검목록읽기()
    도구 = collections.OrderedDict()
    try:
        도구["I-152"] = 일정검산(가정, 가정경로)
    except 점검오류:
        raise
    E전부, 엔진값 = {}, collections.OrderedDict()
    for 시 in 시나리오목록:
        try:
            E전부[시] = dcf엔진.계산(새가정, 시)
        except Exception as e:                               # noqa: BLE001: 엔진이 못 읽는 가정은 점검할 수 없다
            raise 점검오류("엔진이 %s 시나리오를 계산하지 못했다: %s" % (시, e))
        엔진값[시] = collections.OrderedDict((k, E전부[시]["요약"][k]) for k in ("주당가치", "영업가치", "주주가치"))
    wb = openpyxl.load_workbook(격자워크북)
    try:
        지.확인(wb, 필수=True)                               # 이 워크북이 그 좌표 지도의 배치인가(지문). 아니면 엉뚱한 칸을 덮는다
    except 좌표.좌표오류 as e:
        raise 점검오류("%s" % e)
    _마.기입(wb, 지, 엔진값)                                  # 1번 결과 아홉 칸(마감과 같은 함수)
    _마.쉬운말칸(wb, 지)                                      # 설명 칸의 화면말(마감이 재계산 앞에 하는 것과 같다)
    줄들 = _마.점검줄들(wb, 지, 목록)
    빈자리 = _마.빈칸자리(wb, 지, 새가정)
    판다른 = 판다른줄(wb, 지, 줄들)
    t격 = time.time()
    결과, 격오류, 센 = 격자풀기(wb, 지, E전부, 줄들)
    격자초 = time.time() - t격
    입력줄 = [(p, 결과[p["id"]]["판정"], 결과[p["id"]]["표시"], 결과[p["id"]]["의견"], 결과[p["id"]]["값A"], 결과[p["id"]]["값B"])
            for p, r, _자리 in 줄들 if r is not None]
    점검결과, 미완, 사람대기, 셈, 모드글 = 판정(입력줄, 가정, 가정경로, 빈자리)
    for 한 in 점검결과:
        한["재료"] = "격자"
    # 도구 점검 (가)
    도구["I-54"] = (1 if 판다른 else 0, ("15번 점검 줄이 점검목록과 다르다: " + " · ".join(판다른[:5])) if 판다른
                   else "15번 점검 %d줄 = 점검목록" % len(목록["세운"]))
    순환 = [(k, v) for k, v in 격오류.items() if v[1] == "순환"]
    그밖 = [(k, v) for k, v in 격오류.items() if v[1] != "순환"]
    도구["I-153"] = (1 if 순환 else 0, ("격자 순환 %d칸: %s" % (len(순환), " · ".join("%s!%s" % k for k, _v in 순환[:4]))) if 순환
                    else "격자 순환 없음")
    도구["I-51"] = (1 if 그밖 else 0, ("격자 오류 칸 %d: %s" % (len(그밖), " · ".join("%s!%s(%s)" % (k[0], k[1], v[1][:30]) for k, v in 그밖[:3])))
                   if 그밖 else "격자 오류 값 칸 0")
    워크북해시 = 파일해시(격자워크북)
    대n, 대p, 대걸림 = _기.대조받기(os.path.dirname(os.path.abspath(가정경로)), 가정, 대조곳, 워크북해시)
    대기록 = None
    if 대p:
        try:
            with io.open(_기.기록곳(대p), encoding="utf-8") as f:
                대기록 = json.load(f)
        except (OSError, ValueError):
            대기록 = None
    if 대n is None:
        도구["I-53"] = (1, "엔진 = 워크북 대조 기록을 받지 못했다(대조가 끝까지 못 돌았거나 다른 워크북 · 다른 판): %s"
                       % ("; ".join(대걸림[:2]) if 대걸림 else "「어긋난 자리 N곳」 이 든 대조 결과가 없다"))
    elif 대n:
        도구["I-53"] = (1, "엔진 = 워크북 대조 어긋난 자리 %d곳(%s)" % (대n, os.path.basename(대p)))
    else:
        도구["I-53"] = (0, "엔진 = 워크북 대조 어긋난 자리 0곳(%s · %s)" % (
            os.path.basename(대p), ((대기록 or {}).get("요약") or {}).get("해석기") or "해석기 기록 없음"))
    for 번호, (판, 글) in 도구.items():
        if 판:
            미완.append(("도구", 번호, _마._도구이름(번호, 목록), 글))
    for (시트, 칸), (시, 까) in 격오류.items():
        미완.append(("격자", "%s!%s" % (시트, 칸), "격자 오류 칸", "%s · %s" % (시, 까)))
    판정글 = "통과" if not 미완 else "미완"
    정의 = 정의해시()
    정의["해석기"] = 해석기
    결 = collections.OrderedDict([
        ("형식", 형식), ("판정", 판정글), ("일시", datetime.datetime.now().isoformat(timespec="seconds")),
        ("가정", {"경로": os.path.abspath(가정경로), "해시": 가정해시(가정), "값해시": importlib.import_module("가정해시").값(가정)}),
        ("정의", 정의),
        ("격자", {"방식": "엔진 장부 값 + 붓기 결과 위에서 15번 수식만 formulas 로 푼다(재계산 없음 · 엑셀 · LibreOffice 없음)",
                "워크북": os.path.abspath(격자워크북), "워크북해시": 워크북해시,
                "좌표지도해시": 파일해시(지.경로) if 지.경로 and os.path.isfile(지.경로) else None, "센칸": dict(센), "초": round(격자초, 2)}),
        ("격자오류칸", {"수": len(격오류), "목록": [{"칸": "%s!%s" % k, "시나리오": v[0], "까닭": v[1]} for k, v in 격오류.items()]}),
        ("대조", {"경로": os.path.abspath(대p) if 대p else None, "해시": 파일해시(대p) if 대p else None, "어긋난자리": 대n,
                "견준칸": ((대기록 or {}).get("요약") or {}).get("견준칸"), "해석기": ((대기록 or {}).get("요약") or {}).get("해석기"),
                "해석기판": ((대기록 or {}).get("요약") or {}).get("해석기판"), "걸림": 대걸림[:3]}),
        ("엔진", 엔진값),
        ("도구점검", collections.OrderedDict(
            [(k, {"판정": v[0], "글": v[1]}) for k, v in 도구.items()]
            + [(k, {"판정": None, "글": "워킹파일 길"}) for k in 엑셀만도구])),
        ("모델점검", 점검결과),
        ("미완목록", [{"갈래": a, "번호": b, "이름": c, "글": d} for a, b, c, d in 미완]),
        ("사람대기목록", 사람대기),
        ("워킹파일몫", 워킹파일몫),
        ("초", round(time.time() - 시작, 1))])
    걸린 = [k for k in ("정합성", "완결성", "검토사항", "도구", "격자") if any(x[0] == k for x in 미완)]
    머리 = "모델 점검: 통과" if 판정글 == "통과" else "모델 점검: 미완 %d건 (%s)" % (
        len(미완), " · ".join("%s %d" % (k, sum(1 for x in 미완 if x[0] == k)) for k in 걸린))
    L = [머리,
         "  대상        %s · %s" % (os.path.basename(격자워크북), os.path.basename(가정경로)),
         "  해석기      formulas %s(고정 %s) · 갈음 %s · 엑셀 · LibreOffice 부르지 않음" % (해석기["판"], 해석기["고정판"] or "없음", " · ".join(해석기["갈음"])),
         "  모델 점검    정합성 오류 %d건 · 완결성 미비 %d건 · 검토사항 %d건 (의견 기재 %d건 · 미결 %d건)"
         % (셈["정합성"], 셈["완결성"], 셈["검토 신호"], 셈["의견 기재"], 셈["검토사항"])
         + (" · 사람 판단 대기 %d건(⑤ 넘긴 몫이 센다)" % len(사람대기) if 사람대기 else ""),
         "  도구 점검    " + " · ".join("%s %s" % (k, "N/A" if v[0] is None else ("OK" if v[0] == 0 else "Error")) for k, v in 도구.items())
         + " · 워킹파일 길 %s" % " · ".join(엑셀만도구),
         "  격자        엔진 덮은 칸 %d · 푼 수식 칸 %d · 격자 오류 칸 %d · %.1f초" % (센.get("엔진", 0), sum(v for k, v in 센.items() if k.startswith("수식:")), len(격오류), 격자초),
         "  주당가치     " + " · ".join("%s %s" % (시, "{:,.2f}".format(엔진값[시]["주당가치"])) for 시 in 시나리오목록)]
    if 모드글:
        L.append("  모드        %s" % 모드글)
    for 갈래, 번호, 이름, 글 in 미완:
        L.append("  [%s] %s %s: %s" % (갈래, 번호, 이름, 글))
    for x in 사람대기:
        L.append("  [%s] %s %s: %s" % ("넘긴 몫 · 투자자 모드" if x["까닭"] == 투자자까닭 else "사람 판단 대기", x["번호"], x["이름"], x["글"]))
    return 결, L, (통과 if 판정글 == "통과" else 발견)


def 기록쓰기(결, 출력, 가정):
    """기록과 실행 기록을 쓴다. 경로는 기록 곁에서 본 상대 경로로(사본 회차가 원 폴더 파일을 읽지 않게)."""
    import 실행기록 as _기                                    # noqa: PLC0415
    적 = copy.deepcopy(결)
    곁 = os.path.dirname(os.path.abspath(출력))
    for k in (("격자", "워크북"), ("대조", "경로")):
        v = (적.get(k[0]) or {}).get(k[1])
        if v:
            try:
                적[k[0]][k[1]] = os.path.relpath(v, 곁)
            except ValueError:
                pass
    os.makedirs(곁, exist_ok=True)
    with io.open(출력, "w", encoding="utf-8") as f:
        json.dump(적, f, ensure_ascii=False, indent=1, default=str)
    _기.남기기(도구이름, [출력], 가정,
             입력={"워크북해시": 결["격자"]["워크북해시"], "S15": 결["정의"].get("S15"), "점검목록": 결["정의"].get("점검목록")},
             요약={"판정": 결["판정"], "미완": len(결["미완목록"]), "사람대기": len(결["사람대기목록"]), "격자오류칸": 결["격자오류칸"]["수"]})


def 격자워크북곳(기록, 기록곳=None):
    """기록이 가리키는 격자 워크북 경로(상대 경로는 기록 곁에서 푼다)."""
    p = ((기록 or {}).get("격자") or {}).get("워크북")
    if not p:
        return None
    if not os.path.isabs(p) and 기록곳:
        p = os.path.join(os.path.dirname(os.path.abspath(기록곳)), p)
    return p if os.path.isfile(p) else None


def 같은판정(가, 나):
    """두 기록(모델점검 · 워크북 마감)의 154 × 3 판정 · 표시가 같은가 낸 것: 다른 것 목록[(id, 시나리오, 글)]."""
    나표 = {x.get("id"): x for x in (나.get("모델점검") or []) if isinstance(x, dict)}
    다름 = []
    for x in 가.get("모델점검") or []:
        y = 나표.get(x.get("id"))
        if y is None:
            다름.append((x.get("id"), None, "한쪽 기록에 없다"))
            continue
        for 시 in 시나리오목록:
            a, b = (x.get("판정") or {}).get(시), (y.get("판정") or {}).get(시)
            sa, sb = (x.get("표시") or {}).get(시), (y.get("표시") or {}).get(시)
            if (a in (1, 1.0)) != (b in (1, 1.0)) or (a in (0, 0.0)) != (b in (0, 0.0)) or sa != sb:
                다름.append((x.get("id"), 시, "판정 %s/%s · 표시 %s/%s" % (a, b, sa, sb)))
    for i in set(나표) - {x.get("id") for x in 가.get("모델점검") or []}:
        다름.append((i, None, "한쪽 기록에 없다"))
    return 다름


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(allow_abbrev=False, description="엑셀 없이 15번 점검을 판정한다(모델 점검)")
    ap.add_argument("가정")
    ap.add_argument("--격자", default=os.path.join("_raw", "점검격자", "부음.xlsx"), help="붓기가 부은 내부 워크북(재계산 없음)")
    ap.add_argument("--출력", default=os.path.join("_raw", "모델점검.json"))
    ap.add_argument("--대조", default=None, help="기본 사슬 formulas 대조 결과(.txt). 비우면 회차 _raw 의 대조 결과")
    ap.add_argument("--배포지문", default=None, help="배포 지문 파일(설치 없이 돌릴 때)")
    a = ap.parse_args()
    if a.배포지문:
        importlib.import_module("판단모형").명시받기(a.배포지문)
    try:
        결, L, rc = 점검(a.가정, a.격자, a.대조)
    except (점검오류, 좌표.좌표오류) as e:
        print("모델 점검: 입력오류\n  %s" % e)
        sys.exit(입력오류)
    with io.open(a.가정, encoding="utf-8") as f:
        가정 = json.load(f)
    기록쓰기(결, a.출력, 가정)
    L.append("  기록 %s" % a.출력)
    print("\n".join(L))
    sys.exit(rc)


if __name__ == "__main__":
    main()
