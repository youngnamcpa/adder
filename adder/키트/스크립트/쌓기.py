# -*- coding: utf-8 -*-
"""쌓기. 회차가 받은 자료를 공용 캐시에 쌓고, 다음 회차가 시작할 때 씨앗으로 뿌린다(1.4.0). 회차마다 저절로 돈다(`회차실행.py` 의 쌓기씨앗 · 쌓기사실 · 쌓기평가).

서랍은 셋이다. 누가 다시 해도 같은 값이면 사실, 고른 것이면 판단이다.
  가 사실   `원천/` · `유사기업대장/`      공시 원천, 유사기업 시세와 재무 재료. 다음 평가의 재료
           `사실/` · `발언/`              원문과 견준 사실 줄, 회사가 앞날을 두고 한 말(`사실뽑기.py`)
  나 조사   `조사/` · `매핑후보/`          갈래 산출 가운데 `씨앗허용.json` 이 적은 칸만. 그 갈래의 지도
  다 평가   `평가/`                        가정 · 세 값 · 신호 · 갈래가 고른 기본값과 표본. 값을 정하는 동안 아무도 읽지 못한다(훅이 막는다)

  python -X utf8 스크립트/쌓기.py 씨앗 --국가 KR --종목 123456 --평가기준일 2026-12-21     # A1 받기 앞. 원천은 _raw 로, 조사는 _raw/씨앗/<갈래>/ 로
  python -X utf8 스크립트/쌓기.py 넣기 --사실      # 원천 · 조사 · 사실 줄 · 발언 · 유사기업 재료 · 계정 매핑 후보
  python -X utf8 스크립트/쌓기.py 넣기 --평가      # 레터 게이트를 지난 뒤 평가 기록
  python -X utf8 스크립트/쌓기.py 성격 | 점검 [--까지 씨앗|사실|평가]

한 일은 `_raw/쌓기장부.json` 에 남는다. 관문은 장부를 믿지 않고 캐시의 목록과 파일을 다시 읽어 해시를 견준다(`점검`).
빠뜨린 것은 막는다. 해 봤으나 안 된 것(자리 없음 · 권한 · 꼴)은 한 번 더 해 보고, 또 안 되면 까닭을 적고 지나간다. 캐시 때문에 레터가 막히지 않는다.

자료성격(`_raw/자료성격.json`)은 도구가 정한다. 사람이나 갈래가 적지 않는다. 공개일 때만 조사와 평가를 쌓는다. 비공개거나 모르면 공시 원천만 쌓는다.
이용자가 끄는 법: 평가 폴더 `CLAUDE.md` 「평가 설정」 에 `- 쌓기: 끔`. 끄면 읽지도 쌓지도 않는다. 헤드리스 측정 모드(`회차실행.py --헤드리스`)도 끈다.

씨앗에서 빼는 것
  평가기준일 뒤에 나온 자료(판정은 `기준일뒤.py`). 나온 날을 모르면 싣지 않고 센다
  `씨앗허용.json` 에 없는 칸. 옛 캐시에 이미 든 베타와 표본도 뿌릴 때 다시 거른다
  `틀림` 칸이 참인 줄(사람이 캐시에서 표시한 줄)
씨앗은 갈래 산출 자리에 쓰지 않는다. 씨앗이 있어도 갈래는 돈다.

회사 · 업종 이름은 이 도구에 없다. 종료 코드: 0 됨(실패를 적고 지나간 것도 0) · 1 점검에서 빠짐 · 2 입력 오류."""
from __future__ import annotations

import argparse
import datetime
import fnmatch
import glob
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:                                    # noqa: BLE001
    pass
여기 = os.path.dirname(os.path.abspath(__file__))
if 여기 not in sys.path:
    sys.path.insert(0, 여기)
from 종료코드 import 통과, 발견, 입력오류  # noqa: E402
import 기준일뒤 as _뒤  # noqa: E402
import 쌓기잠금  # noqa: E402

형식, 기록형식, 평가형식 = "쌓기장부/1", "평가기록/1", "평가목록/1"
장부이름, 성격이름, 씨앗곳, 상태이름, 납품이름 = "쌓기장부.json", "자료성격.json", "씨앗", "쌓기상태.json", "납품완료.json"
공용뿌리 = 쌓기잠금.공용뿌리


# ══════════════════════════════════════════════════════════ 작은 도구

def _지금():
    return datetime.datetime.now().replace(microsecond=0).isoformat()


def _읽기(p, 기본=None):
    try:
        with io.open(p, encoding="utf-8-sig") as f:
            return json.load(f)
    except (OSError, ValueError):
        return 기본


def _쓰기(p, d):
    os.makedirs(os.path.dirname(os.path.abspath(p)), exist_ok=True)
    t = p + ".쓰는중"
    with io.open(t, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    os.replace(t, p)


def _해시(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for 덩 in iter(lambda: f.read(1 << 20), b""):
            h.update(덩)
    return h.hexdigest()


def _상대(p):
    return os.path.relpath(p, 공용뿌리()).replace(os.sep, "/")


_허용 = None


def 허용읽기():
    global _허용
    if _허용 is None:
        with io.open(os.path.join(여기, "씨앗허용.json"), encoding="utf-8") as f:
            _허용 = json.load(f)
    return _허용


def _키트판():
    return (_읽기(os.path.join(os.path.dirname(여기), "버전.json")) or {}).get("ADDER")


def _일(v):
    return v.isoformat() if v else None


# ══════════════════════════════════════════════════════════ 회차(폴더 · 회사 · 날짜)

class 회차:
    """평가 폴더 하나. 국가 · 종목 · 날짜는 인자, 가정, 쌓기장부, 공시 개황 차례로 찾는다."""

    def __init__(self, raw, 국가=None, 종목=None, 평가기준일=None, 재무기준일=None, 가정=None):
        self.raw = os.path.abspath(raw)
        self.폴더 = os.path.dirname(self.raw)
        self.가정곳 = 가정 or self._가정찾기()
        g = _읽기(self.가정곳) if self.가정곳 else None
        self.가정 = g if isinstance(g, dict) else None
        메타 = (self.가정 or {}).get("메타") or {}
        장 = self.장부()
        개황, 제출 = self._개황(), self._있나("submissions.json") or self._있나("companyfacts.json")
        self.국가 = (국가 or {"KRW": "KR", "USD": "US"}.get(메타.get("표시통화")) or 장.get("국가") or ("KR" if 개황 else "US" if 제출 else "")).upper() or None
        self.종목 = ("%s" % (종목 or 메타.get("종목코드") or 메타.get("티커") or 장.get("종목") or (개황 or {}).get("stock_code")
                        or (개황 or {}).get("corp_code") or "")).strip() or None
        self.T = 평가기준일 or 메타.get("평가기준일") or 장.get("평가기준일")
        self.F = 재무기준일 or 메타.get("재무기준일") or 장.get("재무기준일") or (self.T if self.가정 else None)

    def _가정찾기(self):
        후보 = [p for p in sorted(glob.glob(os.path.join(glob.escape(self.폴더), "가정*.json")))
              if not re.match(r"가정_(예시|템플릿|스키마)", os.path.basename(p))]
        return 후보[0] if len(후보) == 1 else None

    def _있나(self, 이름):
        return os.path.isfile(os.path.join(self.raw, 이름))

    def _개황(self):
        d = _읽기(os.path.join(self.raw, "dart_기업개황.json"))
        return d if isinstance(d, dict) else None

    def 장부(self):
        d = _읽기(os.path.join(self.raw, 장부이름))
        return d if isinstance(d, dict) and d.get("형식") == 형식 else {}

    def 적기(self, 걸음, 줄):
        """장부에 걸음 하나를 적는다. 줄 = {상태: 됨 | 안함 | 실패 | 끔, 까닭, …}."""
        d = self.장부() or {"형식": 형식, "걸음": {}, "이력": []}
        for k, v in (("폴더", self.폴더), ("국가", self.국가), ("종목", self.종목), ("평가기준일", self.T), ("재무기준일", self.F), ("키트판", _키트판())):
            if v:
                d[k] = v
        줄 = dict(줄, 때=_지금())
        d["걸음"][걸음] = 줄
        d["이력"] = (d["이력"] + [{"걸음": 걸음, "상태": 줄["상태"], "까닭": 줄.get("까닭"), "때": 줄["때"]}])[-60:]
        _쓰기(os.path.join(self.raw, 장부이름), d)
        return 줄

    @property
    def 회사자리(self):
        import 원천축적 as _원                                  # noqa: PLC0415
        return "%s/%s" % (self.국가, re.sub(r'[\\/:*?"<>|\s]+', "_", _원.종목정리(self.국가, self.종목)))


def 꺼졌나(폴더):
    """이용자가 「평가 설정」 에 `쌓기: 끔` 을 적었나. 헤드리스 측정 모드(`DCF_헤드리스` — `회차실행.py --헤드리스`)도 끈 것으로 본다(1.7 A0 · 씨앗 없음)."""
    import 헤드리스                                             # noqa: PLC0415
    if 헤드리스.켜짐():
        return True
    try:
        with io.open(os.path.join(폴더, "CLAUDE.md"), encoding="utf-8", errors="replace") as f:
            return bool(re.search(r"^\s*[-*]\s*\**쌓기\**\s*[:：]\s*\**\s*끔", f.read(), re.M))
    except OSError:
        return False


def 서는가(raw):
    """1.4 로 시작한 회차인가(발동 장부의 첫 줄 판). 관문은 그런 회차에만 선다."""
    import 발동장부                                         # noqa: PLC0415
    설정 = 발동장부.설정읽기()
    폴더 = os.path.dirname(os.path.abspath(raw))
    return os.path.isfile(발동장부.장부곳(폴더, 설정)) and 발동장부.새규약(폴더, 설정)


# ══════════════════════════════════════════════════════════ 자료성격

_훑을산출 = ("원천_조립.json", "동인원천.json", "매출스트림_웹조사.json", "매출스트림_심화.json", "외부제약.json", "투자능력.json", "peers/핵심표본.json")
_정기양식 = ("10-K", "10-Q", "10-K/A", "10-Q/A", "10-KT", "20-F", "40-F", "20-F/A")


def _비공개출처(raw):
    """접수번호도 웹 주소도 없는 출처 글 가운데 이용자나 회사가 준 자료라고 적힌 첫 글 | None."""
    꼴 = re.compile(허용읽기()["비공개출처"])
    곳들 = [os.path.join(raw, x) for x in _훑을산출] + sorted(glob.glob(os.path.join(glob.escape(raw), "재료", "*.json")))

    def 훑(x):
        if isinstance(x, dict):
            글 = x.get("출처")
            글들 = [글] if isinstance(글, str) else [v for v in 글 if isinstance(v, str)] if isinstance(글, list) else []
            공시 = any(x.get(k) for k in ("접수번호", "원문접수", "접수", "url", "URL", "주소"))
            for t in 글들:
                if not 공시 and not re.search(r"https?://|(?<!\d)\d{14}(?!\d)", t) and 꼴.search(t):
                    return t
            for v in x.values():
                r = 훑(v)
                if r:
                    return r
        elif isinstance(x, list):
            for v in x:
                r = 훑(v)
                if r:
                    return r
        return None
    for p in 곳들:
        r = 훑(_읽기(p)) if os.path.isfile(p) else None
        if r:
            return "%s 의 출처 「%s」" % (os.path.basename(p), r[:60])
    return None


def 성격정하기(raw, 국가=None):
    """낸다: (공개 | 비공개 | 모름, 까닭). 위 차례가 먼저다."""
    곳 = os.path.join(raw, "이용자자료")
    준 = [f for _d, _s, fs in os.walk(곳) for f in fs if not f.startswith(".")] if os.path.isdir(곳) else []
    if 준:
        return "비공개", "이용자가 준 파일 %d개(_raw/이용자자료)" % len(준)
    글 = _비공개출처(raw)
    if 글:
        return "비공개", "공시도 웹 자료도 아닌 출처가 있다: " + 글
    개황, 제출 = _읽기(os.path.join(raw, "dart_기업개황.json")), _읽기(os.path.join(raw, "submissions.json"))
    if 국가 != "US" and isinstance(개황, dict):
        코드 = ("%s" % (개황.get("stock_code") or "")).strip()
        return ("공개", "상장 종목코드 %s" % 코드) if 코드 else ("비공개", "공시 기업개황에 상장 종목코드가 없다(비상장)")
    if 국가 != "KR" and isinstance(제출, dict):
        양식 = ((제출.get("filings") or {}).get("recent") or {}).get("form") or []
        있 = next((x for x in 양식 if x in _정기양식), None)
        return ("공개", "정기 보고 %s 제출 이력" % 있) if 있 else ("비공개", "정기 보고 제출 이력이 없다")
    return "모름", "공시 기업개황(dart_기업개황.json)이나 제출 이력(submissions.json)이 없다. A1 받기 뒤에 정해진다"


def 성격(회):
    값, 까닭 = 성격정하기(회.raw, 회.국가)
    d = {"형식": "자료성격/1", "값": 값, "까닭": 까닭}
    p = os.path.join(회.raw, 성격이름)
    옛 = _읽기(p) or {}
    if {k: 옛.get(k) for k in d} != d:                      # 같은 값이면 다시 쓰지 않는다
        _쓰기(p, dict(d, 때=_지금()))
    return 값, 까닭


def 성격값(raw, 국가=None):
    """컴파일러가 `메타.자료성격` 에 옮기는 값. 파일이 없으면 None(옛 회차)."""
    if not raw or not os.path.isfile(os.path.join(raw, 성격이름)):
        return None
    return 성격정하기(raw, 국가)[0]


# ══════════════════════════════════════════════════════════ 허용 목록으로 거르기

def _막힘(이름, 허):
    return ("%s" % 이름) in 허["막는칸"]


def _속(v, 허):
    """통째로 싣는 값의 속에서 막는 칸을 뺀다."""
    if isinstance(v, dict):
        return {k: _속(x, 허) for k, x in v.items() if not _막힘(k, 허)}
    if isinstance(v, list):
        return [_속(x, 허) for x in v]
    return v


_기간꼴 = re.compile(r"^(FY|CY)?\d{4}(A|E|Q[1-4])?$|^\d{1,2}[QHM]\d{2}[AE]?$")


def _줄값(v, 칸들):
    """줄 안의 값. 사전이면 허용 칸과 기간 열쇠만 남긴다."""
    if isinstance(v, dict):
        return {k: _줄값(x, 칸들) for k, x in v.items() if k in 칸들 or _기간꼴.match("%s" % k)}
    if isinstance(v, list):
        return [_줄값(x, 칸들) for x in v]
    return v


def _접수날(*글들):
    """글 속 국내 접수번호(14자리)의 접수일 가운데 가장 늦은 날 | None."""
    날들 = [_뒤.날(m[:8]) for t in 글들 for m in re.findall(r"(?<!\d)(20\d{12})(?!\d)", "%s" % (t or ""))]
    날들 = [d for d in 날들 if d]
    return max(날들) if 날들 else None


def 줄판정(줄, T, 조사일=None, F=None):
    """줄 하나가 이번 평가기준일에 알 수 있던 것인가. 낸다: 안 | 뒤 | 모름. 판정은 `기준일뒤` 의 것이다."""
    if not T:
        return "안"
    공 = next((d for d in (_뒤.공표날(줄.get(k)) for k in ("공표일", "발행일", "날짜")) if d), None)
    공 = 공 or _접수날(줄.get("접수번호"), 줄.get("원문접수"), 줄.get("출처") if isinstance(줄.get("출처"), str) else None)
    if 공:                                                    # 나온 날을 알면 그것이 정한다. 글이 뒤의 해를 말해도 그날 알 수 있던 말이다
        return "뒤" if _뒤.날판정(공, T) == "뒤" else "안"
    판 = _뒤.항목판정({k: v for k, v in 줄.items() if not k.startswith("기준일")}, T, 조사일, F)[0]
    if 판 in ("뒤", "섞임"):
        return "뒤"
    if 판 != "모름":
        return "안"
    기 = _뒤.공표날(("%s" % (줄.get("시행일") or 줄.get("기준일") or ""))[:10])
    return "모름" if 기 is None else "뒤" if _뒤.날판정(기, T) == "뒤" else "안"


def _줄들(목록, 칸들, T, 조사일, F, 셈, 뺀):
    낸 = []
    for x in 목록 if isinstance(목록, list) else []:
        if not isinstance(x, dict):
            continue
        if x.get("틀림"):
            셈["틀림"] += 1
            continue
        판 = 줄판정(x, T, 조사일, F)
        if 판 != "안":
            셈[판] += 1
            continue
        남 = {k: _줄값(v, 칸들) for k, v in x.items() if k in 칸들}
        뺀값 = {k: v for k, v in x.items() if k not in 칸들}
        if 뺀값:
            뺀.append(dict(뺀값, _줄=("%s" % next((x[k] for k in ("항목", "이름", "내용", "지표", "시장", "정의", "제품") if x.get(k)), ""))[:80]))
        if 남:
            낸.append(dict(남, **({"온곳": "씨앗", "다시확인": None} if T else {})))
            셈["실음"] += 1
    return 낸


def _파일날(d, 조사일, 길):
    """줄마다 날짜가 없는 산출이 담은 가장 늦은 공시의 날 | 조사일."""
    if 길 == "통째":
        날들 = [_뒤.날(r.get("제출일")) for r in d.get("원문읽음") or [] if isinstance(r, dict)]
        날들 += [_접수날(json.dumps({k: d.get(k) for k in ("원문읽음", "원천근거", "열출처", "출처시점")}, ensure_ascii=False))]
        날들 = [x for x in 날들 if x]
        if 날들:
            return max(날들)
    return _뒤.날(조사일)


def _드러난칸빼기(모음, 뽑힌, 비):
    """뽑힌 회사에만 채워진 칸과, 그 칸이 빠지면 코드가 안 남는 회사(손으로 더한 해외 회사 따위)를 뺀다."""
    안, 밖 = [z for c, z in 모음.items() if c in 뽑힌], [z for c, z in 모음.items() if c not in 뽑힌]
    if not 안 or not 밖:
        return 모음
    for k in {k for z in 안 for k in z}:
        if sum(k in z for z in 밖) / len(밖) < 비 * sum(k in z for z in 안) / len(안):
            for z in 모음.values():
                z.pop(k, None)
    return {c: z for c, z in 모음.items() if z.get("종목코드") or z.get("티커")}


def _후보들(d, 규, 허, T, 조사일, 셈):
    """C1 산출. 낸다: 회사 이름 · 종목코드 · 사업 확인 근거만. 뽑힌 표본 · 순위 · 탈락 표시는 지우고 종목코드 차례로 다시 늘어놓는다.
    사업 확인 근거는 뽑힌 회사의 글(접점근거)이 아니라 확인한 회사 모두의 공시 제품표(`peers/C1확인/`)에서 온다."""
    모음, 확인 = {}, d.get("_확인") or {}
    뽑힌 = {"%s" % (x.get("종목코드") or x.get("티커") or x.get("회사명")) for k in ("핵심", "예비") for x in d.get(k) or [] if isinstance(x, dict)}
    조날 = _뒤.날(조사일)
    for 칸 in 규["칸"]:
        for x in d.get(칸) or []:
            if not isinstance(x, dict):
                continue
            코드 = "%s" % (x.get("종목코드") or x.get("티커") or x.get("회사명") or "")
            if not 코드 or x.get("틀림"):
                continue
            줄 = 모음.setdefault(코드, {})
            for k in 허["후보칸"]:
                if x.get(k) not in (None, "", []) and k not in 줄:
                    줄[k] = x[k]
            if x.get("주요제품") and "사업한줄" not in 줄:       # 같은 뜻의 칸이 목록마다 이름이 다르다. 하나로 모아야 어느 목록에서 왔는지 안 드러난다
                줄["사업한줄"] = x["주요제품"]
            if 확인.get(코드):
                줄["사업확인근거"] = 확인[코드]
    모음 = _드러난칸빼기(모음, 뽑힌, 허["후보칸드러남"])
    낸 = []
    for 코드 in sorted(모음):
        줄 = 모음[코드]
        근 = 줄.get("사업확인근거")
        if T:                                                # 줄의 공시 날짜가 있으면 그것으로, 없으면 조사한 날로 본다
            날들 = [x for x in (_접수날(근, 줄.get("출처"), 줄.get("접수번호")), _뒤.날(줄.get("상장일"))) if x]
            근날 = _접수날(근, 줄.get("출처"), 줄.get("접수번호")) or 조날
            if any(_뒤.날판정(x, T) == "뒤" for x in 날들):
                셈["뒤"] += 1
                continue
            if 근날 is None or _뒤.날판정(근날, T) == "뒤":
                셈["모름"] += 1
                continue
            줄.update(온곳="씨앗", 다시확인=None)
        셈["실음"] += 1
        낸.append(줄)
    return 낸


def 거르기(갈래, 파일, d, T=None, F=None, 조사일=None):
    """갈래 산출 하나를 허용 목록으로 거른다. 낸다: (실을 것 | None, 뺀 것, 셈, 새 파일 이름). T 를 주면 평가기준일 뒤 줄도 뺀다(뿌릴 때)."""
    허 = 허용읽기()
    표 = (허["갈래"].get(갈래) or {}).get("산출") or {}
    열쇠 = next((k for k in 표 if fnmatch.fnmatchcase(파일, k)), None)
    셈 = {"실음": 0, "뒤": 0, "모름": 0, "틀림": 0}
    if 열쇠 is None or not isinstance(d, dict):
        return None, d, 셈, None
    규 = 표[열쇠]
    조사일 = next((d[k] for k in ("조사일", "조회일", "끝난시각") if isinstance(d.get(k), str) and _뒤.날(d[k])), None) or 조사일
    머 = {k: d[k] for k in 허["머리칸"] if k in d and not isinstance(d[k], (dict, list))}
    새이름, 뺀, 본 = 규.get("이름") or 파일, {}, {}
    if 규["길"] == "줄":
        for k in 규["칸"]:
            if k in d:
                뺀줄 = []
                본[k] = _줄들(d[k], set(허["줄칸"]), T, 조사일, F, 셈, 뺀줄)
                if 뺀줄:
                    뺀[k] = 뺀줄
        뺀.update({k: v for k, v in d.items() if k not in 규["칸"] and k not in 머})
    elif 규["길"] == "법령":
        제 = d.get("제약") if isinstance(d.get("제약"), dict) else {}
        본["제약"] = {}
        for k in 규["칸"]:
            뺀줄 = []
            줄들 = _줄들(제.get(k), set(허["법령줄칸"]), T, 조사일, F, 셈, 뺀줄)
            if 줄들:
                본["제약"][k] = 줄들
            if 뺀줄:
                뺀[k] = 뺀줄
        뺀.update({k: v for k, v in 제.items() if k not in 규["칸"]})
        뺀.update({k: v for k, v in d.items() if k != "제약" and k not in 머})
    elif 규["길"] == "후보":
        본["후보"] = _후보들(d, 규, 허, T, 조사일, 셈)
        뺀 = {k: v for k, v in d.items() if k not in 머 and k != "_확인"}
    else:
        칸들 = 허["조문칸"] if 규["길"] == "조문" else 규["칸"]
        나날 = _뒤.공표날(d.get("공포일") or d.get("시행일")) if 규["길"] == "조문" else _파일날(d, 조사일, "통째")
        if T and (나날 is None or _뒤.날판정(나날, T) == "뒤"):
            셈["모름" if 나날 is None else "뒤"] += 1
            return None, d, 셈, 새이름
        본 = {k: _속(d[k], 허) for k in 칸들 if k in d and d[k] not in (None, [], {})}
        뺀 = {k: v for k, v in d.items() if k not in 칸들 and k not in 머}
        셈["실음"] += len(본)
    담긴 = any(본.get(k) for k in 본)
    return (dict(머, **본) if 담긴 else None), 뺀, 셈, 새이름


# ══════════════════════════════════════════════════════════ 씨앗

_내용날꼴 = re.compile(r'"(?:rcept_dt|rcept_no|filed|filingDate|접수일|접수번호|제출일)"\s*:\s*"?(20\d\d)-?(\d\d)-?(\d\d)')
_시세날꼴 = re.compile(r'"(20\d\d)-?(\d\d)-?(\d\d)"')


def _큰날(꼴, 글):
    날들 = [_뒤.날("%s-%s-%s" % m) for m in set(꼴.findall(글))]
    날들 = [d for d in 날들 if d]
    return max(날들) if 날들 else None


def 원천거름(국가, 종목, T):
    """원천 씨앗의 거름. 파일마다 담은 자료가 나온 가장 늦은 날을 보고 평가기준일 뒤면 까닭을 낸다."""
    import 원천축적 as _원                                      # noqa: PLC0415
    제출 = {}
    if 국가 == "US":
        r = ((_읽기(os.path.join(_원.회사자리(국가, 종목), "원천", "submissions.json")) or {}).get("filings") or {}).get("recent") or {}
        for a, b, c in zip(r.get("accessionNumber") or [], r.get("filingDate") or [], r.get("reportDate") or []):
            제출[a] = max(b or "", 제출.get(a, ""))
            if c:
                제출[c[:7]] = max(b or "", 제출.get(c[:7], ""))

    def 나온날(칸, v, src):
        이 = os.path.basename(칸)
        m = re.match(r"^(20\d{6})\d{6}", 이) or re.match(r"^6K_(20\d{6})_", 이)
        if m:
            return _뒤.날(m.group(1))
        m = re.match(r"^(?:신고서_[A-Za-z0-9\-]+_)?(\d{10}-\d{2}-\d{6})", 이)
        if m and 제출.get(m.group(1)):
            return _뒤.날(제출[m.group(1)])
        m = re.match(r"^(?:10K|10Q|20F|40F|10KT)_(\d{4})(\d{2})\.", 이)
        if m and 제출.get("%s-%s" % m.groups()):
            return _뒤.날(제출["%s-%s" % m.groups()])
        받 = _뒤.날(v.get("받은날"))
        if 받 and 받 <= _뒤.날(T):                            # 평가기준일까지 받은 파일에는 그 뒤 자료가 있을 수 없다
            return 받
        with io.open(src, encoding="utf-8", errors="replace") as f:
            글 = f.read()
        if 이 == "submissions.json":
            r = ((json.loads(글).get("filings") or {}).get("recent") or {}).get("filingDate") or []
            return _뒤.날(max(r)) if r else None
        return _큰날(_시세날꼴 if v.get("분류") == "시세" else _내용날꼴, 글)

    def 거름(칸, v, src):
        try:
            d = 나온날(칸, v, src)
        except (OSError, ValueError):
            d = None
        if d is None:
            return "공표일 모름"
        return "평가기준일 뒤(%s)" % d if _뒤.날판정(d, T) == "뒤" else None
    return 거름


def 낡음판정(갈래, g, T, F, 새공시=None, 시행일들=()):
    """쌓인 갈래 산출이 이번 회차에 낡았나. 낸다: 까닭 목록(비면 새것). g = 조사 목록의 갈래 줄."""
    허 = 허용읽기()
    낸 = []
    조, 티 = _뒤.날(g.get("조사일")), _뒤.날(T)
    옛F = g.get("재무기준일") or g.get("평가기준일")
    for 길 in 허["낡는길"].get(갈래) or []:
        if 길 == "재무기준일" and F and 옛F != F:
            낸.append("재무기준일이 다르다(%s, 이번 %s)" % (옛F or "모름", F))
        elif 길 == "재무기준일" and not F and 새공시 != []:           # 새 정기공시가 없다고 확인됐으면 재무기준일도 그대로다
            낸.append("새 정기공시가 있다" if 새공시 else "재무기준일을 아직 모른다. %s 이면 그대로다" % (옛F or "모름"))
        elif 길 == "실적발표" and (새공시 or (F and 옛F and 옛F != F)):
            낸.append("그 뒤에 새 실적이 나왔다")
        elif 길 == "날수" and (조 is None or (티 and (티 - 조).days > 허["낡음일"])):
            낸.append("조사한 지 %s일" % ((티 - 조).days if 조 and 티 else "?"))
        elif 길 == "시행일" and 조 and 티:
            for s in 시행일들:
                if 조 < s <= 티:
                    낸.append("%s 에 시행된 법령이 있다" % s)
                    break
    return 낸


def _조사뿌리기(회, 새공시):
    """조사 캐시에서 갈래마다 허용 칸만 `_raw/씨앗/<갈래>/` 로. 낸다: {갈래: {파일, 낡음, 셈}}."""
    import 조사축적 as _조                                      # noqa: PLC0415
    허 = 허용읽기()
    곳 = os.path.join(회.raw, 씨앗곳)
    if os.path.isdir(곳):                                      # 이 도구만 쓰는 자리다
        shutil.rmtree(곳)
    자리 = _조.회사자리(회.국가, 회.종목)
    목 = _읽기(os.path.join(자리, "목록.json")) or {}
    if 목 and 목.get("형식") != _조.형식:
        raise ValueError("조사 캐시의 꼴을 모른다(%s). 읽지 않는다" % 목.get("형식"))
    낸 = {}
    for 갈 in 허["갈래"]:
        g = (목.get("갈래") or {}).get(갈)
        if not g:
            continue
        셈합, 파일들, 시행 = {"실음": 0, "뒤": 0, "모름": 0, "틀림": 0}, [], []
        있는 = set(g.get("파일") or {})
        for 상 in sorted(있는):
            규 = next((v for k, v in 허["갈래"][갈]["산출"].items() if fnmatch.fnmatchcase(상, k)), None)
            if not 규:
                continue
            읽을 = 규.get("앞산출") if 규.get("앞산출") in 있는 else 상
            d = _읽기(os.path.join(자리, 갈, 읽을.replace("/", os.sep)))
            실, _뺀, 셈, 새이름 = 거르기(갈, 상, d, 회.T, 회.F, g.get("조사일"))
            for k in 셈합:
                셈합[k] += 셈[k]
            if 실 is None:
                continue
            시행 += [x for x in (_뒤.날(m) for m in re.findall(r"20\d\d-\d\d-\d\d", json.dumps([r.get("시행일") for v in (실.get("제약") or {}).values() for r in v]
                                                                                     + [실.get("시행일")], ensure_ascii=False))) if x]
            _쓰기(os.path.join(곳, 갈, 새이름.split("/")[-1]), dict(실, _씨앗="공용 캐시에서 가져왔다. 이 회차가 조사한 것이 아니다. 다시 확인한 줄만 산출에 옮긴다"))
            파일들.append(새이름.split("/")[-1])
        낡 = 낡음판정(갈, g, 회.T, 회.F, 새공시, 시행)
        표 = {"조사일": g.get("조사일"), "출처asof": g.get("출처asof"), "재무기준일": g.get("재무기준일") or g.get("평가기준일"), "낡음": 낡, "셈": 셈합}
        if 파일들:
            _쓰기(os.path.join(곳, 갈, "낡음.json"), dict(표, 이어볼곳="출처 날짜 %s 뒤" % g.get("출처asof"), 파일=파일들))
        낸[갈] = dict(표, 파일=파일들)
    매 = _매핑뿌리기(회, 곳)
    if 매:
        낸.setdefault("A2", {"파일": [], "낡음": [], "셈": {}})["파일"].append(매)
    return 낸


def 씨앗(회, 망=True):
    """A1 받기 앞. 원천은 `_raw` 로, 조사는 `_raw/씨앗/<갈래>/` 로 뿌리고 장부에 적는다. 캐시가 비어도 줄은 남는다."""
    if 꺼졌나(회.폴더):
        return 회.적기("씨앗", {"상태": "끔", "까닭": "이용자가 「평가 설정」 에서 쌓기를 껐다"})
    값, 까닭 = 성격(회)
    if not 회.국가 or not 회.종목 or not _뒤.날(회.T):
        return 회.적기("씨앗", {"상태": "안함", "까닭": "국가 · 종목 · 평가기준일 가운데 모르는 것이 있어 캐시를 찾지 못했다", "자료성격": 값})
    if os.path.isfile(os.path.join(회.raw, "원천_조립.json")):
        장 = 회.장부()
        옛 = (장.get("걸음") or {}).get("씨앗") or {}
        if 옛.get("상태") == "됨" and 장.get("평가기준일") == 회.T:       # 받기 앞에 이미 뿌렸다. 그 줄을 덮지 않는다
            return 옛
        return 회.적기("씨앗", {"상태": "안함", "까닭": "받기 앞에 안 돌았다", "자료성격": 값})

    def 하기():
        import 원천축적 as _원                                  # noqa: PLC0415
        줄 = {"상태": "됨", "자료성격": 값}
        새, 자리 = None, _원.회사자리(회.국가, 회.종목)
        목 = _읽기(os.path.join(자리, "목록.json"))
        if 목:
            if 망:                                             # 새 정기공시가 있는지만 묻는다. 받는 것은 A1 이다
                r = _원.이어받기(회.국가, 회.종목, 확인만=True, 조용=True, 평가기준일=회.T)
                새 = r.get("새공시") if r.get("rc") == 통과 else None
                줄["새공시"] = {"수": len(새 or []) if r.get("rc") == 통과 else None, "까닭": r.get("까닭")}
            기 = _원.씨앗(회.국가, 회.종목, 회.raw, 종목풀=회.T, 조용=True, 기준일=회.F, 거름=원천거름(회.국가, 회.종목, 회.T)) or {}
            뺌 = 기.get("뺌") or []
            줄["원천"] = {"옮김": len(기.get("옮김") or []), "이미있음": 기.get("이미있어둠", 0), "뒤": sum(x["까닭"].startswith("평가기준일 뒤") for x in 뺌),
                       "모름": sum(x["까닭"] == "공표일 모름" for x in 뺌), "asof": (목.get("asof") or {}).get("접수일"),
                       "경보": (기.get("기준일대조") or {}).get("경보") or []}
        조 = _조사뿌리기(회, 새)
        if 조:
            줄["조사"] = 조
        지난 = [x for x in (_읽기(os.path.join(공용뿌리(), "평가", 회.회사자리, "목록.json")) or {}).get("기록") or [] if (x.get("평가기준일") or "") <= 회.T]
        if 지난:
            줄["지난평가"] = {"건": len(지난), "글": "지난 평가 기록이 있다. 값은 잠금 뒤에 본다"}
        if not (줄.get("원천") or 조):
            줄["까닭"] = "빈 캐시"
        return 줄
    return 회.적기("씨앗", _두번(회, "씨앗", 하기))


# ══════════════════════════════════════════════════════════ 실패를 세기

def _상태곳():
    return os.path.join(공용뿌리(), 상태이름)


def _상태적기(회, 걸음, 까닭):
    """걸음의 실패를 캐시에 센다. 됐으면 지운다. 같은 회차가 다시 해 본 것은 한 번이다. 캐시에 못 쓰면 준비점검 ⑬ 이 따로 알린다."""
    try:
        d = _읽기(_상태곳()) or {}
        if not 까닭 and 걸음 not in (d.get("실패") or {}):
            return
        with 쌓기잠금.잠금("쌓기상태", 10):
            d = _읽기(_상태곳()) or {"형식": "쌓기상태/1", "실패": {}}
            옛 = d["실패"].pop(걸음, None)
            if 까닭:
                열쇠 = "%s|%s" % (회.폴더, 회.T)
                갈 = 까닭.split(":")[0]
                줄 = 옛 if 옛 and 옛.get("까닭갈래") == 갈 else {"까닭갈래": 갈, "회차들": [], "처음": _지금()}
                줄["회차들"] = [x for x in 줄["회차들"] if x != 열쇠] + [열쇠]
                줄.update(까닭=까닭, 마지막=_지금(), 고치는법=_고치는법(까닭))
                d["실패"][걸음] = 줄
            _쓰기(_상태곳(), d)
    except (OSError, ValueError, AttributeError, KeyError):
        pass


def _고치는법(까닭):
    if "권한" in 까닭 or "자리" in 까닭:
        return "캐시 폴더 %s 에 쓸 수 있는지와 디스크 빈자리를 본다" % 공용뿌리()
    if "꼴" in 까닭:
        return "캐시의 목록 파일이 깨졌거나 다른 판의 것이다. 그 폴더를 다른 이름으로 옮기고 다시 돈다(지우지 않는다)"
    return "평가 폴더에서 python3 스크립트/쌓기.py 넣기 --사실 을 돌려 까닭을 본다"


def _까닭글(e):
    if isinstance(e, PermissionError):
        return "권한 없음: %s" % (e.filename or e)
    if isinstance(e, OSError):
        return "%s: %s" % ("자리 없음" if e.errno in (28, 69, 122) else "캐시에 못 씀" if e.errno else "잠금", e)
    if isinstance(e, (ValueError, KeyError, AttributeError, TypeError)):
        return "꼴이 다르다: %s: %s" % (type(e).__name__, e)
    return "%s: %s" % (type(e).__name__, e)


def _두번(회, 걸음, 하기):
    """해 보고 안 되면 한 번 더. 또 안 되면 까닭을 적은 「실패」 줄을 낸다. 멈추지 않는다."""
    까닭 = ""
    for _ in range(2):
        try:
            줄 = 하기()
            _상태적기(회, 걸음, None)
            return 줄
        except Exception as e:                                 # noqa: BLE001 (캐시 때문에 레터가 막히면 안 된다)
            까닭 = _까닭글(e)
    _상태적기(회, 걸음, 까닭[:200])
    return {"상태": "실패", "까닭": 까닭[:200]}


def 이어실패():
    """같은 까닭으로 회차 둘 이상이 이어 실패한 걸음. 낸다: [글]. 준비점검이 첫 줄에 띄운다."""
    낸 = []
    for 걸음, x in sorted(((_읽기(_상태곳()) or {}).get("실패") or {}).items()):
        if len(x.get("회차들") or []) >= 허용읽기()["이어실패알림"]:
            낸.append("평가 자료 쌓기(%s)가 %d회차 이어 실패했다. 까닭: %s. 고치는 법: %s" % (걸음, len(x["회차들"]), x.get("까닭"), x.get("고치는법")))
    return 낸


def 쌓인글():
    """준비점검이 보이는 한 줄. 공용 캐시에 회사 몇 곳의 자료가 있나."""
    def 수(서랍):
        return len(glob.glob(os.path.join(glob.escape(공용뿌리()), 서랍, "*", "*", "목록.json")))
    원, 조, 평 = 수("원천"), 수("조사"), 수("평가")
    return "쌓인 자료: 공시 원천 %d곳 · 조사 %d곳 · 평가 기록 %d곳" % (원, 조, 평) if 원 + 조 + 평 else "쌓인 자료: 없음. 이번 평가부터 이 기기에 쌓인다"


# ══════════════════════════════════════════════════════════ 넣기: 사실

def _원천넣기(회):
    import 원천축적 as _원                                      # noqa: PLC0415
    칸들 = [("시세/" if 분 == "시세" else "원천/") + 상 for 상, 분 in _원.원천목록(회.raw, 회.국가, 회.종목)]
    if not 칸들:
        return {"상태": "안함", "까닭": "_raw 에 공시 원천이 없다"}
    r = _원.넣기(회.국가, 회.종목, 회.raw, 도구="쌓기 %s" % (_키트판() or ""), 조용=True)
    return {"상태": "됨", "수": len(칸들), "더함": r["더함"], "바꿈": r["바꿈"], "같음": r["같음"], "목록": _상대(os.path.join(r["자리"], "목록.json")), "칸": 칸들}


def _확인글들(raw):
    """C1 이 사업을 확인한 회사마다 공시 이름 · 접수번호 · 큰 제품. 낸다: {종목코드: 글}. 판정과 슬롯 몫은 싣지 않는다."""
    낸 = {}
    for p in glob.glob(os.path.join(glob.escape(raw), "peers", "C1확인", "*.json")):
        d = _읽기(p)
        if isinstance(d, dict) and d.get("종목코드") and d.get("접수번호"):
            제 = [re.sub(r"\s*·\s*슬롯.*$", "", "%s" % x) for x in d.get("큰제품") or []]
            낸["%s" % d["종목코드"]] = " · ".join([("%s" % (d.get("보고서") or "공시")).strip(), "%s" % d["접수번호"]] + 제[:3])
    return 낸


def 거른사본(회, 곳):
    """허용 칸만 남긴 갈래 산출을 `곳/_raw` 에 짓는다. 낸다: ({갈래: [파일]}, {갈래: 뺀 것}). 원본의 고친 시각을 잇는다(조사일을 모르는 산출은 그 시각으로 잰다)."""
    허 = 허용읽기()
    된, 뺀 = {}, {}
    for 갈, 표 in 허["갈래"].items():
        for 무늬, 규 in 표["산출"].items():
            for p in sorted(glob.glob(os.path.join(glob.escape(회.raw), 무늬.replace("/", os.sep)))):
                상 = os.path.relpath(p, 회.raw).replace(os.sep, "/")
                앞 = os.path.join(회.raw, 규["앞산출"]) if 규.get("앞산출") else None
                읽을 = 앞 if 앞 and os.path.isfile(앞) else p
                d = _읽기(읽을)
                if 규["길"] == "후보" and 상 == "peers/후보명단.json":
                    continue
                if not isinstance(d, dict) or ("%s" % d.get("status")).startswith("실패"):
                    continue
                if 규["길"] == "후보":
                    d = dict(d, _확인=_확인글들(회.raw))
                실, 빠, _셈, 새이름 = 거르기(갈, 상, d)
                if 빠:
                    뺀.setdefault(갈, {})[상] = 빠
                if 실 is None:
                    continue
                q = os.path.join(곳, "_raw", 새이름.replace("/", os.sep))
                _쓰기(q, 실)
                st = os.stat(읽을)
                os.utime(q, (st.st_atime, st.st_mtime))
                된.setdefault(갈, []).append(새이름)
    return 된, 뺀


def _조사넣기(회):
    import 조사축적 as _조                                      # noqa: PLC0415
    os.makedirs(공용뿌리(), exist_ok=True)
    곳 = tempfile.mkdtemp(prefix="_쌓는중_", dir=공용뿌리())
    try:
        된, _뺀 = 거른사본(회, 곳)
        if not 된:
            return {"상태": "안함", "까닭": "끝난 갈래 산출이 없다"}
        r = _조.넣기(회.국가, 회.종목, os.path.join(곳, "_raw"), 조용=True, 넣은곳=회.raw)
    finally:
        shutil.rmtree(곳, ignore_errors=True)
    자리 = r["자리"]
    재료 = {상: _해시(p) for _갈, 상, 분, p in _조.표본거름(_조.갈래목록(회.raw), _조.회차표본(os.path.join(회.raw, "peers"), 회.종목))[0] if 분 == "재료"}
    if 재료:                                                  # 재료 파일은 유사기업대장 한 곳에만 둔다. 여기에는 무엇을 썼는지만 적는다
        _쓰기(os.path.join(자리, "재료해시.json"), {"평가기준일": 회.T, "때": _지금(), "파일": 재료})
    return {"상태": "됨", "수": len(된), "갈래": {g: {"조사일": (r["갈래"].get(g) or {}).get("조사일"), "파일": fs} for g, fs in 된.items()},
            "목록": _상대(os.path.join(자리, "목록.json"))}


def _재료넣기(회):
    """유사기업 시세 · 재무 재료를 유사기업대장에. 표본 이름이 아니라 원재료만 간다."""
    import 유사기업대장 as _대                                   # noqa: PLC0415
    peer = os.path.join(회.raw, "peers")
    있 = [f for f in os.listdir(peer) if f.startswith(_대.분기접두 + _대.무기한접두)] if os.path.isdir(peer) else []
    if not 있:
        return {"상태": "안함", "까닭": "유사기업 재료가 없다"}
    시장들 = {회.국가.lower()} | _대.회차시장(peer)              # 해외 동종을 함께 본 회차는 두 번 부른다. 그 도구가 회사 열쇠로 시장을 갈라 제 칸에만 넣는다
    환 = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1", DCF_공용캐시=공용뿌리())
    끝줄 = {}
    for 시장 in sorted(시장들):
        with 쌓기잠금.잠금("유사기업대장_%s" % 시장):
            r = subprocess.run([sys.executable, "-X", "utf8", os.path.join(여기, "유사기업대장.py"), "넣기", "--회차", 회.폴더, "--시장", 시장, "--기준일", 회.T],
                               capture_output=True, text=True, encoding="utf-8", errors="replace", env=환, timeout=600)
        if r.returncode:
            raise RuntimeError("유사기업대장 넣기: " + ((r.stderr or r.stdout).strip().splitlines() or ["?"])[-1][:160])
        끝줄[시장] = next((x for x in r.stdout.splitlines() if x.startswith("넣기 완료")), "").split(" \u2192")[0]
    return {"상태": "됨", "수": len(있), "끝줄": 끝줄}


def _매핑곳(회):
    return os.path.join(공용뿌리(), "매핑후보", *회.회사자리.split("/"))


def _매핑넣기(회):
    """계정 매핑의 이번 회차 추가분을 후보로. 공용 매핑표로 올리는 것은 사람이 한다."""
    p = next((q for q in (os.path.join(회.폴더, "계정매핑_추가분.json"), os.path.join(회.raw, "계정매핑_추가분.json")) if os.path.isfile(q)), None)
    d = _읽기(p) if p else None
    if not d:
        return {"상태": "안함", "까닭": "계정 매핑 추가분이 없다"}
    q = os.path.join(_매핑곳(회), "%s.json" % (회.F or 회.T))
    _쓰기(q, {"형식": "매핑후보/1", "재무기준일": 회.F, "평가기준일": 회.T, "키트판": _키트판(), "때": _지금(), "후보": d})
    return {"상태": "됨", "수": len(d), "목록": _상대(q)}


def _매핑뿌리기(회, 곳):
    후 = [d for d in (_읽기(p) for p in sorted(glob.glob(os.path.join(glob.escape(_매핑곳(회)), "*.json")))) if isinstance(d, dict) and d.get("형식") == "매핑후보/1"
         and (d.get("평가기준일") or "9999") <= 회.T]
    if not 후:
        return None
    _쓰기(os.path.join(곳, "A2", "계정매핑_후보.json"), {"_씨앗": "지난 회차가 남긴 후보다. 원문으로 다시 확인한 것만 쓴다", "재무기준일": 후[-1]["재무기준일"], "후보": 후[-1]["후보"]})
    return "계정매핑_후보.json"


def _사실줄넣기(회, 성격):
    """재료의 사실을 원문과 견줘 `사실/` 에, 회사의 말을 `발언/` 에. 낸다: {사실: 줄, 발언: 줄}."""
    import 사실뽑기                                             # noqa: PLC0415
    return 사실뽑기.넣기(회, 성격)


def _막는까닭(회):
    """조사와 평가를 쌓지 않는 까닭 | None. 자료성격을 다시 정한다."""
    값, 까닭 = 성격(회)
    return None if 값 == "공개" else ("비공개 자료라서(%s)" if 값 == "비공개" else "자료성격을 몰라서(%s)") % 까닭


def 사실넣기(회):
    """이음검사 뒤(물러설 판에서는 컴파일 뒤). 원천 · 조사 · 유사기업 재료 · 매핑 후보 · 사실 줄 · 발언."""
    if 꺼졌나(회.폴더):
        return 회.적기("사실", {"상태": "끔", "까닭": "이용자가 「평가 설정」 에서 쌓기를 껐다"})
    if not 회.국가 or not 회.종목 or not _뒤.날(회.T):
        return 회.적기("사실", {"상태": "실패", "까닭": "국가 · 종목 · 평가기준일 가운데 모르는 것이 있다. --국가 --종목 --평가기준일 을 준다"})
    안 = _막는까닭(회)
    줄 = {"상태": "됨", "자료성격": _읽기(os.path.join(회.raw, 성격이름))["값"], "원천": _두번(회, "원천", lambda: _원천넣기(회))}
    for 이름, 하기 in (("조사", _조사넣기), ("유사기업재료", _재료넣기), ("매핑후보", _매핑넣기)):
        줄[이름] = {"상태": "안함", "까닭": 안} if 안 else _두번(회, 이름, lambda f=하기: f(회))
    뽑 = {"상태": "안함", "까닭": 안} if 안 else _두번(회, "사실", lambda: _사실줄넣기(회, 줄["자료성격"]))
    줄.update({k: 뽑.get(k) or 뽑 for k in ("사실", "발언")})
    return 회.적기("사실", 줄)


# ══════════════════════════════════════════════════════════ 넣기: 평가 기록

def _비밀들(회):
    """이용자의 보유 내용 글과 매입가. 낸다: 글 목록. 가정의 다른 칸에 옮겨 적혔어도 지우려고 모은다."""
    낸 = set()
    보 = (((회.가정 or {}).get("메타") or {}).get("이해관계") or {})
    if isinstance(보, dict) and len(("%s" % (보.get("보유내용") or "")).strip()) >= 4:
        낸.add(보["보유내용"].strip())
    for x in (_읽기(os.path.join(회.raw, "역산_독자.json")) or {}).get("목록") or []:
        값 = x.get("주가") if isinstance(x, dict) else None
        if isinstance(값, (int, float)) and (x.get("종류") == "평단" or re.search(허용읽기()["숨길글"] + "|산 가격", "%s" % (x.get("근거") or ""))):
            낸 |= {"%g" % 값 if 값 < 1e6 else "%.0f" % 값, format(값, ",.0f"), format(값, ".0f"), format(값, ",.2f")}
    return sorted((x for x in 낸 if len(x) >= 3), key=len, reverse=True)


def 숨기기(x, 비밀=()):
    """보유 내용 칸을 빼고, 다른 글에 든 보유 내용 · 매입가를 지운다."""
    허 = 허용읽기()
    칸꼴 = re.compile(허["숨길칸"])
    글꼴 = re.compile("|".join(r"(?<![\d,.])%s(?![\d,])" % re.escape(s) if s[0].isdigit() else re.escape(s) for s in 비밀)) if 비밀 else None

    def 돌(v):
        if isinstance(v, dict):
            return {k: 돌(y) for k, y in v.items() if not 칸꼴.match("%s" % k)}
        if isinstance(v, list):
            return [돌(y) for y in v]
        if isinstance(v, str) and 글꼴:
            return 글꼴.sub("(뺌)", v)
        return v
    return 돌(x)


def _레터글(회):
    """(게이트 기록, 레터 요지 다섯 줄, 레터 파일). 게이트 기록이 여럿이면 가장 늦게 쓴 것."""
    후 = sorted(glob.glob(os.path.join(glob.escape(회.폴더), "레터_*.게이트.json")), key=os.path.getmtime)
    게 = _읽기(후[-1]) if 후 else None
    p = os.path.join(회.폴더, "%s" % ((게 or {}).get("출력") or ""))
    줄들 = []
    if 게 and os.path.isfile(p):
        with io.open(p, encoding="utf-8") as f:
            글 = f.read()
        m = re.search(r"^#+\s*결론\s*$(.*?)(?=^#+\s|\Z)", 글, re.M | re.S)
        표 = [x.strip() for x in (m.group(1) if m else "").splitlines() if x.strip().startswith("|")]
        줄들 = [" : ".join(c.strip() for c in x.strip("|").split("|")) for x in 표 if not re.match(r"^\|[\s:|\-]+\|$", x)][1:]
        줄들 = [x for x in 줄들 if not re.search(허용읽기()["숨길글"], x)][:5]
    return 게, 줄들, p


def _모델들(회):
    """회차를 돈 모델 이름. 발동 장부가 적은 대화 기록의 첫 응답에서 읽는다. 못 읽으면 빈 목록(「모름」)."""
    낸 = {x.get("모델") for x in (_읽기(os.path.join(회.폴더, "진행판.json")) or {}).get("판단구간") or [] if x.get("모델")}
    본 = set()
    try:
        import 발동장부                                         # noqa: PLC0415
        for x in 발동장부.장부읽기(회.raw, 발동장부.설정읽기()) or []:
            p = x.get("대화기록")
            if not p or p in 본 or not os.path.isfile(p):
                continue
            본.add(p)
            with io.open(p, encoding="utf-8", errors="replace") as f:
                for _i, 글 in zip(range(40), f):
                    m = re.search(r'"model"\s*:\s*"([\w.\-]+)"', 글)
                    if m:
                        낸.add(m.group(1))
                        break
    except Exception:                                          # noqa: BLE001
        pass
    return sorted(낸)


def _평가내용(회, 게, 요지):
    g, 관 = 회.가정, 회.가정.get("관측") or {}
    엔 = _읽기(os.path.join(회.raw, "엔진_결과.json")) or {}
    값 = {s: (엔.get(s) or {}).get("주당가치") for s in ("비관", "기준", "낙관")}
    if not all(isinstance(v, (int, float)) for v in 값.values()):
        raise ValueError("엔진 결과에 세 시나리오의 주당가치가 없다")
    import 기준일 as _기                                        # noqa: PLC0415
    import 실행기록                                             # noqa: PLC0415
    종 = _기.평가기준일종가(회.폴더, g) or {}
    되 = os.path.join(회.raw, "되돌림.jsonl")
    넘 = ((_읽기(os.path.join(회.raw, "넘긴몫.json")) or {}).get("요약") or {}).get("AI대리답")
    import 조사관문                                             # noqa: PLC0415
    옛날 = (datetime.date.today() - _뒤.날(회.T)).days > 조사관문.평가기준일_최대일수      # 관문이 과거 시점 평가의 사유를 묻는 그 문턱
    해시 = 실행기록.가정해시들(g)["해시"]
    기록 = {"형식": 기록형식, "국가": 회.국가, "종목": 회.종목, "회사명": (g.get("메타") or {}).get("회사명"), "키트판": _키트판(), "모델": _모델들(회) or ["모름"],
          "평가기준일": 회.T, "재무기준일": 회.F, "통화": (g.get("메타") or {}).get("표시통화"), "가정해시": 해시, "세값": 값,
          "종가": {k: 종.get(k) for k in ("종가", "날짜")} if 종 else None, "신호": g.get("신호"), "지켜볼것": 관.get("모니터링"), "발언처분": 관.get("계획조정"),
          "되돌림수": sum(1 for x in io.open(되, encoding="utf-8") if x.strip()) if os.path.isfile(되) else None,
          "게이트": {"판정": 게.get("판정"), "항목수": len(게.get("항목") or [])}, "레터요지": 요지, "시점시험": 옛날, "대리답": 넘, "넣은날": _지금()}
    곳 = tempfile.mkdtemp(prefix="_쌓는중_", dir=공용뿌리())
    try:
        _된, 뺀 = 거른사본(회, 곳)
    finally:
        shutil.rmtree(곳, ignore_errors=True)
    뺀["C2"] = {n: d for n, d in ((os.path.basename(p), _읽기(p)) for p in sorted(glob.glob(os.path.join(glob.escape(회.raw), "peers", "C2_*.json"))
                                                                           + glob.glob(os.path.join(glob.escape(회.raw), "peers", "βU_*.json")))) if d}
    낸 = {"기록.json": 기록, "가정.json": g, "갈래판단.json": 뺀}
    연 = _읽기(os.path.join(회.raw, "연결장부.json"))
    if 연:
        낸["연결장부.json"] = 연
    비밀 = _비밀들(회)
    return {k: 숨기기(v, 비밀) for k, v in 낸.items()}, 해시


def _평가넣기(회):
    게, 요지, _p = _레터글(회)
    if not 게 or 게.get("판정") != "통과":
        return {"상태": "안함", "까닭": "레터 게이트를 지난 기록이 없다"}
    if not 회.가정:
        return {"상태": "안함", "까닭": "가정 파일을 하나로 정하지 못했다. --가정 을 준다"}
    os.makedirs(공용뿌리(), exist_ok=True)
    내용, 해시 = _평가내용(회, 게, 요지)
    if 게.get("가정해시") and 게["가정해시"] != 해시:
        return {"상태": "안함", "까닭": "레터 게이트를 지난 뒤 가정이 바뀌었다"}
    이름 = "%s_%s" % (회.T, 해시[:8])
    자리 = os.path.join(공용뿌리(), "평가", 회.회사자리)
    with 쌓기잠금.잠금("평가_%s" % 회.회사자리):
        목p = os.path.join(자리, "목록.json")
        목 = _읽기(목p) or {"형식": 평가형식, "기록": []}
        if 목.get("형식") != 평가형식:
            raise ValueError("평가 목록의 꼴을 모른다(%s)" % 목.get("형식"))
        옛 = next((x for x in 목["기록"] if x.get("폴더") == 이름), None)
        if not (옛 and all(os.path.isfile(os.path.join(자리, 이름, f)) and _해시(os.path.join(자리, 이름, f)) == h for f, h in 옛["파일"].items())):
            for f, d in 내용.items():                          # 한 번 선 기록은 다시 고치지 않는다. 깨졌거나 없을 때만 쓴다
                _쓰기(os.path.join(자리, 이름, f), d)
            줄 = {"폴더": 이름, "평가기준일": 회.T, "재무기준일": 회.F, "키트판": _키트판(), "시점시험": 내용["기록.json"]["시점시험"], "넣은날": _지금(),
                 "파일": {f: _해시(os.path.join(자리, 이름, f)) for f in 내용}}
            목["기록"] = sorted([x for x in 목["기록"] if x.get("폴더") != 이름] + [줄], key=lambda x: (x["평가기준일"], x["넣은날"]))
            _쓰기(목p, 목)
    return {"상태": "됨", "수": 1, "목록": _상대(목p), "폴더": 이름, "가정해시": 해시, "글": "이미 있다" if 옛 else "새로 넣었다"}


def 평가넣기(회):
    """레터 게이트를 지난 뒤. 가정 · 세 값 · 신호 · 갈래가 고른 것을 평가 서랍에."""
    if 꺼졌나(회.폴더):
        return 회.적기("평가", {"상태": "끔", "까닭": "이용자가 「평가 설정」 에서 쌓기를 껐다"})
    if not 회.국가 or not 회.종목 or not _뒤.날(회.T):
        return 회.적기("평가", {"상태": "실패", "까닭": "국가 · 종목 · 평가기준일 가운데 모르는 것이 있다"})
    안 = _막는까닭(회)
    return 회.적기("평가", {"상태": "안함", "까닭": 안, "성격막음": True} if 안 else _두번(회, "평가", lambda: _평가넣기(회)))


# ══════════════════════════════════════════════════════════ 점검(G11) · 화면 한 줄

_명령 = {"씨앗": "python3 스크립트/회차실행.py --단계 쌓기씨앗 --국가 <KR|US> --종목 <종목> --평가기준일 <평가기준일>",
       "사실": "python3 스크립트/회차실행.py --단계 쌓기사실", "평가": "python3 스크립트/회차실행.py --단계 쌓기평가"}


def _실물(걸음, 줄, 회):
    """장부가 넣었다는 것이 캐시에 정말 있나. 낸다: 어긋남 글 | None."""
    목p = os.path.join(공용뿌리(), "%s" % 줄.get("목록"))
    목 = _읽기(목p)
    if not isinstance(목, dict):
        return "%s: 장부에는 넣었다는데 캐시에 목록이 없다(%s)" % (걸음, 줄.get("목록"))
    자리 = os.path.dirname(목p)
    if 걸음 == "원천":
        볼 = [(k, os.path.join(자리, k.replace("/", os.sep)), ((목.get("파일") or {}).get(k) or {}).get("sha256")) for k in 줄.get("칸") or []]
    elif 걸음 == "조사":
        볼 = []
        for 갈 in 줄.get("갈래") or {}:                         # 더 새 조사가 들어왔으면 파일이 바뀌었을 수 있다. 지금 목록의 것을 본다
            g = (목.get("갈래") or {}).get(갈)
            if not g or (g.get("조사일") or "") < (줄["갈래"][갈].get("조사일") or ""):
                return "조사: 캐시 목록에 %s 가 없거나 더 옛것이다" % 갈
            볼 += [("%s/%s" % (갈, f), os.path.join(자리, 갈, f.replace("/", os.sep)), v.get("sha256")) for f, v in (g.get("파일") or {}).items()]
    elif 걸음 in ("사실", "발언"):
        볼 = [(줄.get("파일"), os.path.join(자리, "%s" % 줄.get("파일")), ((목.get("파일") or {}).get(줄.get("파일")) or {}).get("sha256"))]
    elif 걸음 == "평가":
        x = next((x for x in 목.get("기록") or [] if x.get("폴더") == 줄.get("폴더")), None)
        볼 = [(f, os.path.join(자리, 줄["폴더"], f), h) for f, h in x["파일"].items()] if x else [(줄.get("폴더"), "", None)]
    else:
        return None
    for 이름, p, h in 볼:
        if not h or not os.path.isfile(p) or _해시(p) != h:
            return "%s: 장부에는 넣었다는데 캐시의 실물이 없거나 다르다(%s)" % (걸음, 이름)
    return None


def _줄어긋남(이름, 장, 회):
    """사실 · 평가 줄 하나의 어긋남. 낸다: [글]."""
    줄 = (장.get("걸음") or {}).get(이름)
    if not 줄:
        return ["%s 넣기를 하지 않았다" % 이름]
    if 줄.get("상태") in ("끔", "실패"):
        return ["%s 넣기를 하지 못했다: %s" % (이름, 줄.get("까닭"))] if 이름 == "사실" and "모르는 것" in (줄.get("까닭") or "") else []
    if 이름 == "평가":
        if 줄.get("상태") == "됨":
            return [x for x in [_실물("평가", 줄, 회)] if x]
        return [] if 줄.get("성격막음") else ["평가 넣기를 하지 않았다: %s" % 줄.get("까닭")]
    return [x for x in (_실물(k, 줄.get(k) or {}, 회) for k in ("원천", "조사", "사실", "발언") if (줄.get(k) or {}).get("상태") == "됨") if x]


def 베낀산출(raw):
    """씨앗을 글자까지 그대로 낸 갈래 산출. 낸다: [이름]. 갈래가 한 일이 없다는 뜻이다."""
    씨 = {_해시(p) for p in glob.glob(os.path.join(glob.escape(raw), 씨앗곳, "*", "*.json"))}
    return [x for x in _훑을산출 if 씨 and os.path.isfile(os.path.join(raw, x)) and _해시(os.path.join(raw, x)) in 씨]


def _씨앗못씀(장):
    """씨앗을 뿌리지 못한 까닭 | None. 납품은 막지 않고 점검의 알림과 「쌓음」 줄에 보인다."""
    줄 = (장.get("걸음") or {}).get("씨앗") or {}
    return (줄.get("까닭") or 줄["상태"]) if 줄.get("상태") in ("안함", "실패") else None


def 점검(raw, 까지="평가"):
    """낸다: (막힘, 알림). 까지 = 씨앗(조사관문 G1) | 사실(레터 초안 앞) | 평가(납품). 1.4 앞에 시작한 회차에는 서지 않는다."""
    if not 서는가(raw):
        return [], []
    회 = 회차(raw)
    장 = 회.장부()
    막, 알 = [], []
    if not (장.get("걸음") or {}).get("씨앗"):
        막.append("쌓기 씨앗 단계를 돌지 않았다. 캐시가 비어 있어도 돌아야 한다: %s" % _명령["씨앗"])
    elif _씨앗못씀(장):
        알.append("씨앗을 못 썼다(%s). 지난 회차에 쌓은 조사가 있어도 이번 갈래는 보지 못했다" % _씨앗못씀(장))
    if 장.get("평가기준일") and 회.T and 장["평가기준일"] != 회.T:
        막.append("쌓기 장부의 평가기준일(%s)이 이 회차(%s)와 다르다. 다시 돈다: %s" % (장["평가기준일"], 회.T, _명령["씨앗"]))
    for x in 베낀산출(raw):
        막.append("%s 이 씨앗과 글자까지 같다. 갈래가 다시 확인하지 않았다. 그 갈래를 재개해 다시 확인하게 한다" % x)
    값, 까닭 = 성격(회)
    if 값 == "모름":
        알.append("자료성격을 정하지 못했다: %s. 조사와 평가는 쌓지 않는다" % 까닭)
    for 이름 in {"씨앗": (), "사실": ("사실",), "평가": ("사실", "평가")}[까지]:
        막 += ["%s. 고치는 법: %s" % (x, _명령[이름]) for x in _줄어긋남(이름, 장, 회)]
    return 막, 알


def 쌓음줄(raw):
    """화면과 실행요약에 늘 싣는 한 줄. 「쌓음: 원천 49 · 조사 6 · 사실 312 · 평가 1」 이거나 「안 쌓음: 까닭」."""
    장 = 회차(raw).장부()
    걸 = 장.get("걸음") or {}
    사, 평 = 걸.get("사실") or {}, 걸.get("평가") or {}
    if "끔" in (사.get("상태"), 평.get("상태")):
        return "안 쌓음: 이용자가 껐다"
    됨, 안 = [], {}
    for 이름, x in (("원천", 사.get("원천")), ("조사", 사.get("조사")), ("사실", 사.get("사실")), ("평가", 평)):
        if (x or {}).get("상태") == "됨":
            됨.append("%s %d" % (이름, x.get("수") or 0))
        else:
            안.setdefault((x or {}).get("까닭") or 사.get("까닭") or "넣기를 돌지 않았다", []).append(이름)
    글 = ["쌓음: " + " · ".join(됨)] if 됨 else []
    글 += ["안 쌓음: %s" % " / ".join("%s %s" % (" · ".join(v), k) for k, v in 안.items())] if 안 else []
    글 += ["씨앗: 못 씀(%s)" % _씨앗못씀(장)] if _씨앗못씀(장) else []
    return ". ".join(글)


def 납품표지(raw):
    """점검을 지나고 쌓음 한 줄이 있을 때만 찍는다. 아니면 옛 표지를 치운다. 낸다: 막힘 목록."""
    막, _알 = 점검(raw)
    p = os.path.join(raw, 납품이름)
    게, _요, 레 = _레터글(회차(raw))
    if 막 or not 게 or 게.get("판정") != "통과" or not os.path.isfile(레):
        if os.path.isfile(p):
            os.remove(p)
        return 막 or ["레터 게이트를 지난 레터가 없다"]
    _쓰기(p, {"형식": "납품완료/1", "때": _지금(), "레터": os.path.basename(레), "레터해시": _해시(레), "쌓음": 쌓음줄(raw)})
    return []


def 씨앗글(줄):
    """씨앗 결과를 화면에. 낸다: [글]."""
    if 줄.get("상태") != "됨" or 줄.get("까닭"):
        return ["씨앗: %s" % (줄.get("까닭") or 줄["상태"])]
    원, 새 = 줄.get("원천") or {}, 줄.get("새공시") or {}
    L = []
    if 원:
        L.append("씨앗 원천: 옮김 %d · 이미 있음 %d · 평가기준일 뒤라 뺌 %d · 공표일 모름 %d · 마지막 정기공시 접수 %s" % (원["옮김"], 원["이미있음"], 원["뒤"], 원["모름"], 원["asof"]))
        L.append("  새 정기공시: %s" % ("%d건(%s)" % (새["수"], 새["까닭"]) if 새.get("수") is not None else "확인 못 함(%s)" % (새.get("까닭") or "묻지 않음")))
        L += ["  경보: %s" % x for x in 원["경보"]]
    for 갈, x in (줄.get("조사") or {}).items():
        s = x.get("셈") or {}
        L.append("씨앗 %s: _raw/씨앗/%s (%s) · 줄 %d · 뒤 %d · 공표일 모름 %d%s" % (갈, 갈, " · ".join(x["파일"]) or "실은 것 없음", s.get("실음", 0), s.get("뒤", 0), s.get("모름", 0),
                                                                          " · 낡음: " + " · ".join(x["낡음"]) if x.get("낡음") else ""))
    if 줄.get("지난평가"):
        L.append(줄["지난평가"]["글"])
    return L


def main(argv=None):
    ap = argparse.ArgumentParser(allow_abbrev=False, description="쌓기: 씨앗 뿌리기, 사실과 평가 기록 넣기, 점검")
    ap.add_argument("명령", choices=("성격", "씨앗", "넣기", "점검"))
    ap.add_argument("--폴더", default=".", help="평가 폴더(기본 지금 폴더)")
    ap.add_argument("--국가", type=str.upper, choices=("KR", "US"))
    ap.add_argument("--종목")
    import os as _os, sys as _sys                       # 기준일 공통 파서(YYYY-MM-DD · YYYYMMDD → 한 꼴 · 잘못된 날은 종료 2)
    _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))   # -I 로 돌려도 키트 스크립트 폴더에서 찾는다
    import 기준일인자 as _날짜인자
    ap.add_argument("--평가기준일", type=_날짜인자.인자형("iso"))
    ap.add_argument("--재무기준일", type=_날짜인자.인자형("iso"))
    ap.add_argument("--가정")
    ap.add_argument("--사실", action="store_true")
    ap.add_argument("--평가", action="store_true")
    ap.add_argument("--까지", default="평가", choices=("씨앗", "사실", "평가"))
    ap.add_argument("--망없이", action="store_true", help="새 정기공시가 있는지 묻지 않는다")
    a = ap.parse_args(argv)
    raw = os.path.join(os.path.abspath(a.폴더), "_raw")
    for k in ("평가기준일", "재무기준일"):
        if getattr(a, k) and not _뒤.날(getattr(a, k)):
            print("입력 오류: --%s 는 YYYY-MM-DD 꼴이다" % k)
            return 입력오류
    if a.명령 == "넣기" and a.사실 == a.평가:
        print("입력 오류: 넣기 에는 --사실 이나 --평가 가운데 하나를 준다")
        return 입력오류
    if not os.path.isdir(os.path.dirname(raw)) or (a.명령 != "씨앗" and not os.path.isdir(raw)):
        print("입력 오류: _raw 가 없다(%s)" % raw)
        return 입력오류
    os.makedirs(raw, exist_ok=True)
    회 = 회차(raw, a.국가, a.종목, a.평가기준일, a.재무기준일, a.가정)
    if a.명령 == "성격":
        print("자료성격: %s. %s" % 성격(회))
        return 통과
    if a.명령 == "씨앗":
        print("\n".join(씨앗글(씨앗(회, 망=not a.망없이))))
        return 통과
    if a.명령 == "넣기":
        (사실넣기 if a.사실 else 평가넣기)(회)
        print(쌓음줄(raw))
        return 통과
    막, 알 = 점검(raw, a.까지)
    for x in 막:
        print("막힘: " + x)
    for x in 알:
        print("알림: " + x)
    print("쌓기 점검: %s" % ("막힘 %d" % len(막) if 막 else "통과"))
    return 발견 if 막 else 통과


if __name__ == "__main__":
    sys.exit(main())
