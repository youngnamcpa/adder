# -*- coding: utf-8 -*-
"""회차실행 — 회사 폴더 하나에서 결정적 사슬(도구만 도는 단계)을 단계 이름으로 고르거나 차례로 돈다.

판단 구간(A2 보정 · 조사 갈래 · 가정 판단 · 레터 원고 · 교열 검토 · 검토 의견)은 사람 · 에이전트가 한다. 이 실행기는 그 사이를 잇는 도구 단계만
돌리고, 단계마다 무엇을 넣어 무엇이 나왔는지를 회사 폴더의 `진행판.json` 에 적는다. 이 실행기는 값을 정하지 않는다 — 키트 도구를 부를 뿐이다.
사슬 앞의 A1 받기(`dart_fetch.py` · `sec_fetch.py`)는 본선이 회차 맨 앞에서 한다. 사슬의 첫 단계 IR 은 그 바로 뒤, 갈래 B1 · C1 · D 와 같은 때에 돈다.

    python -X utf8 스크립트/회차실행.py                       # 기본 사슬을 차례로(끝난 단계는 건너뛴다)
    python -X utf8 스크립트/회차실행.py --단계 엔진,점검격자,점검   # 고른 단계만(사슬 차례로)
    python -X utf8 스크립트/회차실행.py --부터 점검격자 --까지 게이트
    python -X utf8 스크립트/회차실행.py --단계 워킹파일          # 레터 뒤 질문에 「예」 일 때: 엑셀 워킹파일(짓기 · 붓기 · 마감 · 대조 · 게이트 ⑥ 재판정)
    python -X utf8 스크립트/회차실행.py --다시 원천             # 판단 산출(A2 보정본 따위)을 알고 덮는다 — 이 이름을 준 단계만
    python -X utf8 스크립트/회차실행.py --새로                  # 같은 입력이어도 다시 돈다(판단 산출은 여전히 덮지 않는다)
    python -X utf8 스크립트/회차실행.py --보기                  # 돌지 않고 무엇을 할지만
    python -X utf8 스크립트/회차실행.py 목록 | 상태
    python -X utf8 스크립트/회차실행.py 기록 --단계 가정 --토큰 120000 --호출 4 --초 900 --기록자 본선
    python -X utf8 스크립트/회차실행.py --기록 레터원고 --토큰 … --호출 … --초 … --기록자 …   # 같은 일(깃발 꼴)
    python -X utf8 스크립트/회차실행.py --꾸러미                # 꾸러미 내보내기 자리(미구현 — 종료 코드 3)

인자 — 날짜는 박지 않는다. 평가기준일 T · 재무기준일 F · 결산월은 `--평가기준일` · `--재무기준일` · `--결산월` 이 먼저이고, 없으면 가정 파일
(`기준일.py` — 메타.평가기준일 · 메타.재무기준일(없으면 F = T) · 기간.결산월)에서 읽는다. 인자와 가정이 다르면 인자를 쓰고 경보한다.
관할은 `--국가 KR|US`(또는 `--미국`)가 먼저이고, 없으면 가정의 메타.표시통화(KRW → KR · USD → US), 그다음 `_raw/companyfacts.json` 유무.
가정 파일은 `--가정` 이 먼저이고, 없으면 폴더의 `가정_*.json` 하나(예시 · 템플릿은 뺀다). 여럿이면 `--가정` 을 묻는다.
종목은 `--종목` 이 먼저이고, 없으면 가정의 메타.종목코드(컴파일이 설계도 · `_raw/dart_기업개황.json` stock_code 에서 잇는다).

규칙
  · 건너뛰기 — 같은 입력 해시로 끝난(통과 · 허용된 발견) 단계는 산출이 남아 있으면 다시 돌지 않는다. 입력 해시는 입력 파일 · 도구 파일 ·
    키트 판(`버전.json`) · 명령 인자를 묶는다. 가정 파일은 단계마다 「값」(엔진이 읽는 값만 — `가정해시.값`) 또는 「전체」로 잰다.
    `_raw/` 를 통째로 읽는 단계는 `_raw/` 맨 위 파일을 모두 재되, 이 단계와 뒤 단계가 쓰는 파일(선언 · 지난 실행에서 잰 부산출)은 뺀다.
  · 멈춤 — 단계의 종료 코드가 허용 밖이면 그 자리에서 멈추고 그 코드를 돌려준다. 검사 도구의 「발견」(1)은 단계마다 허용을 정했다
    (자체검사 · 대조 · 넘긴 몫처럼 게이트 ⑤ 나 모델 점검이 다시 보는 것). 워킹대조는 0 만. `--엄격` 이면 0 만 허용한다.
  · 덮기 금지 — 판단 산출(A2 보정본 · 동인 원천 · 매출 구분 판정 · 동인 진단)은 이 실행기가 지은 그대로가 아니면
    (기록이 없거나 해시가 바뀌었으면) 돌지 않고 「보호」로 적는다. 덮으려면 `--다시 <단계>` 를 준다. 가정 파일 · 레터 원고 묶음은
    어느 단계의 산출도 아니다(시작할 때 점검한다).
  · 기본 사슬과 워킹파일 길(L1 카드 2). 기본 사슬은 엑셀 앱 재계산을 돌리지 않는다. 짓기 · 붓기는 내부 작업 파일(`_raw/점검격자/`)로(점검격자),
    엔진 = 워크북 대조는 formulas 한 번 읽기(대조), 15번 판정은 모델점검(점검 · `_raw/모델점검.json`). 게이트를 지나면 마지막에
    워킹파일 질문을 찍고 `_raw/워킹파일_질문.json` 에 적는다. 「예」 면 `--단계 워킹파일`(짓기 · 붓기 · 마감 · 워킹대조 · 워킹게이트)
  · 레터는 HTML 하나다(L1 카드 4). 「레터쪽」 이 게이트의 레터 HTML 에 A4 쪽 틀을 인쇄 전용으로 끼운다(PDF 없음). PDF 는 질문에
    「예」 일 때 `--단계 PDF`(레터 PDF · 부록 PDF · pymupdf 필수)
  · 잠금: 엑셀 · 워크북 파일을 쓰는 워킹파일 단계(짓기 · 붓기 · 마감 · 워킹대조)는 기계 하나에서 한 번에 하나만 돈다(잠금 파일: `DCF_회차잠금` 폴더 ·
    없으면 공용 캐시 · 없으면 사용자 임시 폴더). 같은 회사 폴더에서 실행기 둘이 함께 돌지 않는다.
  · 생성기 판 — 짓기를 고르면 먼저 생성기를 본다(`생성기점검`). 생성기 폴더의 표지 `_본체판.json`(본체에서 갈아 끼운 도구가 남김)의
    본체와 코드 지문이 다르거나, 생성기와 키트가 이 가정에서 낸 구조 지문이 다르면 경보한다(짓기가 rc 1 로 멈출 자리를 미리 알린다).
  · 판단 구간 계측 —`진행판.json` 의 `판단구간[]` 에 단계 · 토큰 · 호출 · 초 · 기록자를 바깥(본선 · 워크플로)이 `기록` 으로 적는다.

헤드리스 측정 모드(`--헤드리스` · 1.7 A0 · 값을 바꾸지 않는다) — 재실행 · 백테스트에서 가정 · 엔진 경로만 같은 조건으로 잰다.
  · `--평가기준일` 이 있어야 한다(없으면 종료 코드 2). 필수 인증키(SEC_CONTACT_EMAIL · 국내면 OPENDART_API_KEY)가 없으면 시작하지 않는다(2)
  · 쌓기를 끈다(씨앗 없음 — 쌓기씨앗 · 쌓기사실 · 쌓기평가를 돌리지 않고, 하위 도구는 `쌓기.꺼졌나` 가 참).
    공용 캐시(`DCF_공용캐시` — 기저율 패널 · 전 상장사 C1 · 상세변수 · 산업베타 xls · 동종명단 · 무차입세율)는 그대로 읽는다.
    사후대조 층 1 보정표도 공용 캐시에서 읽는다(없거나 낡으면 일반 모드와 같이 보정 없이 돌고 상태 · 지문을 기록). 회사별 축적(원천 · 조사 · 쌓기 잠금 · 유사기업대장)만 `DCF_축적캐시` · `DCF_유사기업대장` 으로 회차 전용 폴더
    `_회차실행/헤드리스캐시` 에 돌린다. 공용 캐시 지문(파일 목록 + 크기 + 수정시각 해시)을 시작과 끝에 `_회차실행/헤드리스기록.json` 에 남긴다.
    기저율 패널이 없으면 시작하지 않는다(2)
  · 기준일표지 단계(헤드리스에서만)가 회차 _raw 조사 산출에 평가기준일 뒤 표지를 달고 뒤 · 안 · 모름 수를 헤드리스 기록에 남긴다.
    축 근거 범위에 뒤 출처가 섞여 남으면 2. 표지 뒤 뒤 출처 항목은 _raw 본체에서 뺀다(원본은 `_회차실행/기준일표지_원본/`).
    `--백테스트`(헤드리스와 함께만)면 날짜 모름 웹 출처도 뺀다
  · 갈래 「부분」은 멈추지 않고 헤드리스기록 「갈래부분」 에 사유와 함께 적는다. SEC · DART 수신 실패(peer_운영지표 · 원천축적 · peer_후보조립_국내 · 산업베타)는 헤드리스에서 2
  · 모드와 관계없이 판단모형 --적용 은 보정 전 값을 `_raw/보정전/` 에, 돌기는 AI 읽기 문서 계측을 `_회차실행/읽기계측.json` 에 남긴다
  · 레터 산문 · 교열 · 도표 · 파생 보고서 단계(`헤드리스건너뜀`)를 돌리지 않는다
  · 하위 도구에 `DCF_헤드리스=1` 을 넘긴다(ASCII 별칭 `DCF_HEADLESS` · `DCF_ACCUM_CACHE` · `DCF_PEER_LEDGER` 도 함께 쓴다 — zsh 는 한글 환경변수 이름을 넘기지 못한다 · `헤드리스.환경`). 동인원천이 벽시계 상한에 닿아 「부분」 으로 끝나거나, 필수 인증키가 없어 표본이 조용히 줄어드는
    길(산업베타 · peer_후보조립_국내 · peer_운영지표 · 원천축적)에 들면 그 도구가 종료 코드 2 로 멈춘다(`헤드리스.py`)
  끄면(기본) 지금과 같다.

종료 코드 — 0 통과 · 1 발견(허용 밖) · 2 입력 오류 · 3 미구현. 멈춘 단계의 종료 코드를 그대로 돌려준다.
도구가 처리하지 못한 예외로 끝나면(파이썬 종료 1 · 출력 끝이 Traceback) 「발견」 이 아니라 「실패」(rc 2)로 센다(1.7 A0).
회사 · 업종 이름은 이 도구에 없다(범용).
"""
from __future__ import annotations

import argparse
import datetime
import glob
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import time

try:
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)   # 1.1.10 — 줄마다 내보낸다(백그라운드 로그가 버퍼에 쌓여 사슬이 멈춘 듯 보였다)
    sys.stderr.reconfigure(encoding="utf-8", line_buffering=True)
except Exception:                                    # noqa: BLE001
    pass

여기 = os.path.dirname(os.path.abspath(__file__))
if 여기 not in sys.path:
    sys.path.insert(0, 여기)

형식 = "회차실행 진행판 1"
판이름 = "진행판.json"
작업곳 = "_회차실행"
통과, 발견, 입력오류, 미구현 = 0, 1, 2, 3
끝난상태 = ("통과", "발견")
이력상한 = 500
잠금파일 = "ADDER_엑셀.lock"


# ══════════════════════════════════════════════════════════ 작은 도구

def _지금():
    return datetime.datetime.now().replace(microsecond=0).isoformat()


def _쓰기(p, d):
    """JSON 을 임시 파일에 쓴 뒤 바꿔 넣는다(반쯤 쓴 파일이 남지 않게)."""
    os.makedirs(os.path.dirname(os.path.abspath(p)), exist_ok=True)
    t = p + ".쓰는중"
    with io.open(t, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1, default=str)
    os.replace(t, p)


def _읽기(p, 기본=None):
    try:
        with io.open(p, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return 기본


def _sha(b):
    return hashlib.sha256(b).hexdigest()


_해시기억 = {}


def 파일해시(p):
    """파일 sha256(없으면 None). 폴더면 그 안 파일(상대 경로 · 해시)의 해시. 같은 실행 안에서는 (크기 · 시각)이 같으면 다시 재지 않는다."""
    if os.path.isdir(p):
        줄 = []
        for 뿌리, _d, fs in os.walk(p):
            for f in sorted(fs):
                q = os.path.join(뿌리, f)
                줄.append("%s=%s" % (os.path.relpath(q, p).replace("\\", "/"), 파일해시(q)))
        return _sha("\n".join(sorted(줄)).encode("utf-8"))
    try:
        st = os.stat(p)
    except OSError:
        return None
    열쇠 = (os.path.abspath(p), st.st_size, st.st_mtime_ns)
    if 열쇠 in _해시기억:
        return _해시기억[열쇠]
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for 조각 in iter(lambda: f.read(1 << 20), b""):
            h.update(조각)
    _해시기억[열쇠] = h.hexdigest()
    return _해시기억[열쇠]


def 가정해시(p, 모드):
    """가정 파일 해시 — 「값」 은 엔진이 읽지 않는 글 블록을 뺀 해시(`가정해시.값`), 「전체」 는 파일 전부."""
    g = _읽기(p)
    if g is None:
        return 파일해시(p)
    if 모드 in ("값", "값검토"):
        try:
            import 가정해시 as _가                                     # noqa: PLC0415
            h = "값:" + _가.값(g)
            if 모드 == "값검토":                                       # 1.1.4(P-08) — 붓기 · 마감은 검토의견을 15번에 싣는다: 의견만 고쳐도 다시 돈다
                h += "|검토:" + _sha(json.dumps(g.get("검토의견"), sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))
            return h
        except ImportError:                                            # 옛 키트 사본 — 값 해시가 없으면 전체로(더 자주 돌 뿐 틀리지 않는다)
            pass
    return "전체:" + _sha(json.dumps(g, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))


def 끝줄(글):
    줄 = [x for x in 글.splitlines() if x.strip()]
    return (줄[-1].strip() if 줄 else "")[:220]


def 안전이름(s):
    return re.sub(r'[\\/:*?"<>|\s]+', "_", ("%s" % s).strip()) or "회사"


# ══════════════════════════════════════════════════════════ 잠금

class 잠금시간초과(Exception):
    pass


class 잠금:
    """파일 잠금 — 운영체제의 바이트 잠금이라 잡은 프로세스가 죽으면 저절로 풀린다(낡은 잠금 파일을 지울 일이 없다).
    잡은 쪽의 설명은 곁의 `.누구` 파일에 적는다(기다리는 쪽이 누구를 기다리는지 알린다)."""

    def __init__(self, 경로, 대기초=3600.0, 누구="", 쉼=0.25):
        self.경로, self.대기초, self.누구, self.쉼 = 경로, float(대기초), 누구, 쉼
        self.fd = None

    def _잡기(self):
        if os.name == "nt":
            import msvcrt                                               # noqa: PLC0415
            os.lseek(self.fd, 0, 0)
            msvcrt.locking(self.fd, msvcrt.LK_NBLCK, 1)
        else:
            import fcntl                                                # noqa: PLC0415
            fcntl.flock(self.fd, fcntl.LOCK_EX | fcntl.LOCK_NB)

    def _풀기(self):
        if os.name == "nt":
            import msvcrt                                               # noqa: PLC0415
            os.lseek(self.fd, 0, 0)
            msvcrt.locking(self.fd, msvcrt.LK_UNLCK, 1)
        else:
            import fcntl                                                # noqa: PLC0415
            fcntl.flock(self.fd, fcntl.LOCK_UN)

    def __enter__(self):
        os.makedirs(os.path.dirname(os.path.abspath(self.경로)), exist_ok=True)
        self.fd = os.open(self.경로, os.O_RDWR | os.O_CREAT)
        끝 = time.time() + self.대기초
        알림 = False
        while True:
            try:
                self._잡기()
                break
            except OSError:
                if time.time() >= 끝:
                    os.close(self.fd)
                    self.fd = None
                    raise 잠금시간초과("%s — %.0f초 기다렸다(잡은 쪽: %s)" % (self.경로, self.대기초, self.잡은쪽()))
                if not 알림 and self.대기초 > 1:
                    print("  잠금 기다림 — %s" % self.잡은쪽(), flush=True)
                    알림 = True
                time.sleep(self.쉼)
        try:
            with io.open(self.경로 + ".누구", "w", encoding="utf-8") as f:
                f.write("%s · pid %d · %s" % (self.누구, os.getpid(), _지금()))
        except OSError:
            pass
        return self

    def 잡은쪽(self):
        try:
            return io.open(self.경로 + ".누구", encoding="utf-8").read().strip() or "?"
        except OSError:
            return "?"

    def __exit__(self, *e):
        if self.fd is not None:
            try:
                self._풀기()
            except OSError:
                pass
            os.close(self.fd)
            self.fd = None
        return False


def 엑셀잠금곳(지정=None):
    """엑셀 잠금 파일 — 지정 > 환경변수 DCF_회차잠금(폴더) > 공용 캐시(DCF_공용캐시 · DCF_SHARED_CACHE · 있으면 ~/.dcf캐시) > 사용자 임시 폴더."""
    for d in (지정, os.environ.get("DCF_회차잠금"), os.environ.get("DCF_공용캐시"), os.environ.get("DCF_SHARED_CACHE")):
        if d:
            return os.path.join(d, 잠금파일)
    집 = os.path.join(os.path.expanduser("~"), ".dcf캐시")
    if os.path.isdir(집):
        return os.path.join(집, 잠금파일)
    return os.path.join(tempfile.gettempdir(), 잠금파일)


# ══════════════════════════════════════════════════════════ 판(이 회차의 맥락)

class 판:
    """회사 폴더 하나의 맥락 — 경로 · 관할 · 날짜 둘 · 결산월 · 표기 · 옵션."""

    def __init__(self, 폴더, 가정=None, 국가=None, 평가기준일=None, 재무기준일=None, 결산월=None, 표기=None, 종목=None, 종가=None,
                 해수=None, 도구=None, **옵션):
        self.폴더 = os.path.abspath(폴더)
        self.도구 = os.path.abspath(도구) if 도구 else os.path.join(self.폴더, "스크립트")
        self.경보 = []
        self.가정 = 가정찾기(self.폴더, 가정)
        self.가정자료 = _읽기(self.상(self.가정), {}) if self.가정 else {}
        메타 = self.가정자료.get("메타") if isinstance(self.가정자료.get("메타"), dict) else {}
        기간 = self.가정자료.get("기간") if isinstance(self.가정자료.get("기간"), dict) else {}
        self.국가 = (국가 or "").upper() or None
        if not self.국가:
            통화 = (메타.get("표시통화") or "").upper()
            self.국가 = {"KRW": "KR", "USD": "US"}.get(통화)
        if not self.국가 and os.path.isfile(self.상("_raw/companyfacts.json")):
            self.국가 = "US"
        gT = gF = None
        if self.가정자료:
            try:
                import 기준일 as _기                                    # noqa: PLC0415 — 날짜의 정본
                gT = _기.평가기준일(self.가정자료).isoformat()
                gF = _기.재무기준일(self.가정자료).isoformat()
            except ImportError:                                        # 날짜 둘 이전의 옛 키트 사본 — 메타 두 칸을 그대로(F 가 없으면 F = T)
                gT = 메타.get("평가기준일") or None
                gF = 메타.get("재무기준일") or gT
                self.경보.append("기준일.py 가 없는 옛 키트다 — 메타의 날짜 칸을 그대로 읽었다")
            except Exception:                                          # noqa: BLE001
                gT = gF = None
        self.T = 평가기준일 or gT
        self.F = 재무기준일 or gF or self.T
        for 이름, 인, 가 in (("평가기준일", 평가기준일, gT), ("재무기준일", 재무기준일, gF)):
            if 인 and 가 and 인 != 가:
                self.경보.append("--%s %s 이(가) 가정의 %s 와 다르다 — 인자를 쓴다" % (이름, 인, 가))
        g결산 = 기간.get("결산월")
        self.결산월 = int(결산월) if 결산월 else (int(g결산) if g결산 else None)
        if 결산월 and g결산 and int(결산월) != int(g결산):
            self.경보.append("--결산월 %s 이(가) 가정의 기간.결산월 %s 와 다르다 — 인자를 쓴다" % (결산월, g결산))
        self.해수 = int(해수) if 해수 else (int(기간["실적연도수"]) if 기간.get("실적연도수") else None)
        self.표기 = 안전이름(표기 or 메타.get("회사명") or os.path.basename(self.폴더))
        self.금액단위 = 메타.get("금액단위")
        self._종목 = ("%s" % (종목 or "")).strip() or None
        self.종가 = 종가
        self.옵션 = 옵션

    @property
    def 종목(self):
        """`--종목` 인자, 없으면 가정 메타 종목코드(컴파일이 설계도 · 공시 기업개황에서 잇는다). 회차 중 컴파일이 가정을 다시 쓰므로 읽을 때마다 파일을 본다"""
        if self._종목:
            return self._종목
        g = _읽기(self.상(self.가정)) if self.가정 else None
        m = g.get("메타") if isinstance(g, dict) and isinstance(g.get("메타"), dict) else {}
        return ("%s" % (m.get("종목코드") or "")).strip() or None

    def 상(self, p):
        return p if os.path.isabs(p) else os.path.join(self.폴더, p)

    def 있나(self, p):
        return os.path.exists(self.상(p))

    @property
    def 워크북(self):
        return "짓기/%s_DCF.xlsx" % self.표기

    @property
    def 레터(self):
        return "레터_%s.md" % self.표기

    def 키트판(self):
        v = _읽기(os.path.join(self.폴더, "버전.json")) or _읽기(os.path.join(os.path.dirname(self.도구), "버전.json")) or {}
        return {k: v[k] for k in sorted(v) if not k.startswith("_")}


def 가정찾기(폴더, 지정=None):
    """가정 파일(폴더 상대) — 지정이 먼저, 없으면 `가정_*.json` 하나(예시 · 템플릿 · 스키마는 뺀다). 여럿이면 입력 오류."""
    if 지정:
        return os.path.relpath(os.path.abspath(지정), 폴더) if os.path.isabs(지정) else 지정
    후보 = [os.path.basename(p) for p in glob.glob(os.path.join(폴더, "가정_*.json"))
          if not re.match(r"가정_(예시|템플릿|스키마)", os.path.basename(p))]
    if len(후보) > 1:
        raise 입력문제("가정 파일이 여럿이다(%s) — --가정 으로 하나를 고른다" % " · ".join(sorted(후보)))
    return 후보[0] if 후보 else None


class 입력문제(Exception):
    pass


# ══════════════════════════════════════════════════════════ 단계

class 단계:
    """단계 하나의 선언.

    명령(판) → [도구 파일 이름, 인자 …](도구 폴더 상대) | None        내부(판, 쓰기) → rc  — 명령 대신 실행기 안에서 하는 일
    입력(판) → [(경로, 모드, 필수)]  모드: 파일 · 값 · 전체(가정 파일)   산출 · 보호 · 부산출(판) → [경로]
    해당(판) → None | 까닭(해당없음)   다시필요(판) → None | 까닭(--다시 를 줘야 돈다)   보호표지(판, 경로) → 까닭 | None
    앞(판, 쓰기) — 돌기 직전(지난 산출 치우기 · 가정 칸 다시 붓기)   뒤(판, rc, 쓰기) → rc — 돈 뒤(짝 파일 · 요건 대조)
    """

    def __init__(self, 이름, 설명, 명령=None, 내부=None, 입력=None, 산출=None, 보호=None, 부산출=None, 허용=(0,), 엑셀=False,
                 raw전체=False, 해당=None, 다시필요=None, 보호표지=None, 앞=None, 뒤=None, 기본=True, 별명=()):
        self.이름, self.설명 = 이름, 설명
        self._명령, self._내부 = 명령, 내부
        self._입력 = 입력 or (lambda 판: [])
        self._산출 = 산출 or (lambda 판: [])
        self._보호 = 보호 or (lambda 판: [])
        self._부산출 = 부산출 or (lambda 판: [])
        self.허용 = tuple(허용)
        self.엑셀, self.raw전체, self.기본, self.별명 = 엑셀, raw전체, 기본, tuple(별명)
        self._해당, self._다시필요, self._보호표지 = 해당, 다시필요, 보호표지
        self._앞, self._뒤 = 앞, 뒤

    def 명령(self, 판):
        return self._명령(판) if self._명령 else None

    def 입력(self, 판):
        return list(self._입력(판))

    def 산출(self, 판):
        return list(self._산출(판))

    def 보호(self, 판):
        return list(self._보호(판))

    def 부산출(self, 판):
        return list(self._부산출(판))

    def 해당(self, 판):
        return self._해당(판) if self._해당 else None

    def 다시필요(self, 판):
        return self._다시필요(판) if self._다시필요 else None

    def 보호표지(self, 판, p):
        return self._보호표지(판, p) if self._보호표지 else None


def _가(판, 모드="전체"):
    return [(판.가정, 모드, True)] if 판.가정 else [("가정 파일", 모드, True)]


def _A2보정표지(판, p):
    d = _읽기(판.상(p))
    if isinstance(d, dict) and (d.get("갈래") == "A2" or "보정" in d or "원천근거" in d):
        return "A2 보정본(갈래 · 보정 칸)"
    if 판.있나("_raw/도구원본/원천_조립.json"):
        return "도구 원본을 `_raw/도구원본/` 으로 옮긴 보정본"
    return None


def _원천명령(판):
    if 판.국가 == "US":
        a = ["sec_원천.py", "--기준일", 판.F, "--평가기준일", 판.T, "--출력", "_raw/원천_조립.json"]
        if 판.결산월:
            a += ["--결산월", "%d" % 판.결산월]
            if int(판.F[5:7]) != 판.결산월:
                a += ["--반기"]
        return a
    a = ["dart_원천.py", "--기준일", 판.F, "--평가기준일", 판.T, "--출력", "_raw/원천_조립.json"]
    if 판.해수:
        a += ["--해수", "%d" % 판.해수]
    return a


# ── 원천 단계의 경고 종료 ────────────────────────────────────────
# 조립 도구는 조립을 끝내고 `경고`(안 읽은 이자부 줄 · 이중 계상 의심 · 묶음 재작성 · 중단영업)가 있으면 `원천경고종료`(4)로 끝낸다.
# 1 은 SystemExit(글) · 처리 안 된 예외 · 회사 불일치 멈춤과 같은 코드라 발견으로 받지 않는다(입력 오류로 바꾼다).
# 4 는 이번 실행에서 원천_조립.json 을 새로 썼고 그 안에 `경고` 가 있을 때만 발견(1)이 된다. 국내 · 미국 도구가 같은 규약을 따른다
원천경고종료 = 4
_원천시작 = {}


def _원천앞(판, 쓰기=None):
    _원천시작[판.폴더] = time.time()


def _원천뒤(판, rc, 쓰기):
    if rc == 0:
        return rc
    if rc != 원천경고종료:
        쓰기("조립 도구가 rc %s 로 끝났다(경고 종료 %d 가 아니다), 오류로 본다" % (rc, 원천경고종료))
        return 입력오류 if rc == 발견 else rc
    길 = 판.상("_raw/원천_조립.json")
    try:
        새로 = os.path.getmtime(길) >= _원천시작.get(판.폴더, 0) - 1
        경고 = (json.load(io.open(길, encoding="utf-8")).get("경고") or []) if 새로 else []
    except (OSError, ValueError):
        새로, 경고 = False, []
    if not (새로 and 경고):
        쓰기("경고 종료인데 이번 실행의 원천_조립.json 에 `경고` 가 없다, 오류로 본다")
        return 입력오류
    쓰기("경고 %d건, A2 가 보정한다: %s" % (len(경고), str(경고[0]).replace("**", "")[:160]))
    return 발견


def _원천해당(판):
    if 판.국가 not in ("KR", "US"):
        return "관할을 모른다 — --국가 KR|US"
    if not (판.F and 판.T):
        return "날짜를 모른다 — 가정 파일 또는 --평가기준일 · --재무기준일"
    return None


def _동인원천명령(판):
    if 판.국가 == "US":
        a = ["동인원천.py", "--미국", "_raw/companyfacts.json", "--가정", 판.가정]
        if 판.금액단위 in ("달러", "천달러", "백만달러"):
            a += ["--원천통화단위", 판.금액단위]
        return a
    return ["동인원천.py", "--가정", 판.가정]


def _동인원천뒤(판, rc, 쓰기):
    """1.7 A0. 헤드리스 측정이면 「부분」(벽시계 상한에 닿아 일부만 모음)은 실패다. 도구도 종료 코드 2 로 멈추지만 옛 도구 사본 · 손으로 돌린 산출도 막는다."""
    if rc != 0 or not 판.옵션.get("헤드리스"):
        return rc
    d = _읽기(판.상("_raw/동인원천.json"))
    if isinstance(d, dict) and d.get("status") == "부분":
        쓰기("헤드리스 측정 모드 — 동인원천이 「부분」 으로 끝났다(%s). 실패로 센다" % ((d.get("사유") or "")[:160]))
        return 입력오류
    return rc


def _마감앞(판, 쓰기=None):
    for p in ("짓기/워크북마감.json", "짓기/워크북마감.txt", 판.워크북, 판.워크북 + ".좌표지도.json"):   # 짝 지도도 — 구조를 바꾼 뒤 옛 지도가 남지 않게(N5)
        if 판.있나(p):
            os.remove(판.상(p))


def _마감뒤(판, rc, 쓰기):
    짝 = 판.상(판.워크북 + ".좌표지도.json")
    원 = 판.상("짓기/부음.xlsx.좌표지도.json")
    if 판.있나(판.워크북) and not os.path.exists(짝) and os.path.exists(원):
        with open(원, "rb") as f:
            b = f.read()
        with open(짝, "wb") as f:
            f.write(b)
        쓰기("짝 좌표 지도를 워크북 곁에 두었다 — %s" % os.path.basename(짝))
    return rc


# ── L1 카드 2: 기본 사슬은 엑셀 앱 재계산 없이 돈다. 짓기 · 붓기는 내부 작업 파일(`_raw/점검격자/`, 이용자에게 안 냄)로,
#    15번 판정은 모델점검(격자), 엔진 = 워크북 대조는 formulas 한 번 읽기. 엑셀 워킹파일(짓기 · 붓기 · 마감 · 대조)은 레터 뒤
#    질문에 「예」 일 때 `--단계 워킹파일` 로만 돈다
격자곳 = "_raw/점검격자"
격자책 = 격자곳 + "/부음.xlsx"
점검기록 = "_raw/모델점검.json"
워킹곳 = "_raw/워킹파일"
질문파일 = "_raw/워킹파일_질문.json"


def _격자내부(판, 쓰기):
    """짓기 · 붓기를 `_raw/점검격자/` 로 돌린다(재계산 없음 · 엑셀 잠금 없음). 붓기 경보(rc 1)는 지나간다(점검이 다시 본다)."""
    os.makedirs(판.상(격자곳), exist_ok=True)
    for p in (격자책, 격자책 + ".좌표지도.json"):
        if 판.있나(p):
            os.remove(판.상(p))
    r = 도구돌기(판, ["스캐폴드짓기.py", 판.가정, 격자곳])
    쓰기(r["글"].rstrip())
    if r["rc"] != 0:
        return r["rc"] if isinstance(r["rc"], int) else 발견
    인자 = ["붓기.py", 격자곳 + "/DCF_워크북_스캐폴드.xlsx", 판.가정, 격자책] + (["--경보무시"] if 판.옵션.get("붓기경보무시") else [])
    r = 도구돌기(판, 인자)
    쓰기(r["글"].rstrip())
    return r["rc"] if isinstance(r["rc"], int) else 발견


def _점검앞(판, 쓰기=None):
    for p in (점검기록, 점검기록 + ".실행.json"):          # 지난 기록이 남아 새 판정 대신 읽히지 않게
        if 판.있나(p):
            os.remove(판.상(p))


def _점검입력(판):
    생 = 생성기곳(판) or 판.상("생성기")
    return _가(판, "전체") + [(격자책, "파일", True), (os.path.join(생, "납품시트", "S15.jsonl"), "파일", True),
                             (os.path.join(판.도구, "점검목록.json"), "파일", True), ("_raw/대조.txt", "파일", False),
                             ("_raw/판단모형장부.json", "파일", False)]


질문글기본 = "평가 모델 파일(엑셀 워킹파일)이나 인쇄용 PDF 도 뽑아 드릴까요?"


def 질문글(판):
    """레터 뒤 고정 질문(`레터고정문.json` 「질문」 의 「워킹파일」). 못 읽으면 기본 문구."""
    d = _읽기(os.path.join(판.도구, "레터고정문.json")) or {}
    for x in d.get("질문") or []:
        if isinstance(x, dict) and x.get("종류") == "워킹파일" and x.get("글"):
            return x["글"]
    return 질문글기본


def 질문남기기(판, 알림):
    """게이트를 지난 레터 뒤 워킹파일 질문을 `_raw/워킹파일_질문.json` 에 적고 찍는다(기계가 확인할 수 있는 자국). 답 칸은 비운다.
    헤드리스 측정(레터를 짓지 않는다)이면 묻지 않는다(1.7 A0-2)."""
    if 판.옵션.get("헤드리스"):
        return
    글 = 질문글(판)
    _쓰기(판.상(질문파일), {"형식": "워킹파일 질문 1", "질문": 글, "낸시각": _지금(), "답": None,
                       "예이면": "python -X utf8 스크립트/회차실행.py --단계 워킹파일",
                       "PDF 이면": "python -X utf8 스크립트/회차실행.py --단계 PDF"})
    알림("질문: %s (엑셀이면 `회차실행.py --단계 워킹파일` · PDF 면 `회차실행.py --단계 PDF` · 자국 %s)" % (글, 질문파일))


def _워킹게이트명령(판):
    a = ["레터게이트.py", "레터_초안.md", "-o", 워킹곳 + "/" + os.path.basename(판.레터), "--가정", 판.가정,
         "--점검", 점검기록, "--마감", "짓기/워크북마감.json"]
    # --엑셀 은 주지 않는다. 주면 게이트가 마감본을 자체검사 라벨 출처로 써서 기본 사슬 게이트(라벨 없이 센 자체검사)와 다른 경보 글을 맞댄다.
    # 마감본은 마감 기록을 받을 때 이미 맞댄다(`실행기록.마감본맞대기` · 파일 해시와 저장값)
    return a


_넣기방식 = {"거꾸로": "--거꾸로", "가정우선": "--가정우선", "묶음우선": "--묶음우선"}


def _종가입력(판):
    """판단모형 단계가 붓는 평가기준일 종가의 원천(`기준일.평가기준일종가` 가 읽는 시세 파일). 새로 받으면 판단모형부터 다시 돈다."""
    g = _읽기(판.상(판.가정)) if 판.가정 else None
    종목 = ((g or {}).get("메타") or {}).get("종목코드") if isinstance(g, dict) else None
    try:
        import 기준일 as _기                                        # noqa: PLC0415
        일봉 = _기.대상일봉파일(판.폴더, 종목)
    except Exception:                                              # noqa: BLE001
        일봉 = []
    return [("레터_주가.csv", "파일", False)] + [(os.path.relpath(p, 판.폴더).replace("\\", "/"), "파일", False) for p in 일봉]


def _재무기준일종가(폴더, g):
    """날짜 둘 회차의 재무기준일 종가가 회차 폴더에 있나(갭해석이 읽는 길과 같다)."""
    import 기준일 as _기                                            # noqa: PLC0415
    return _기.거래일종가(폴더, g, _기.재무기준일(g).isoformat())


def _종가앞(판, 쓰기):
    """가정 13번 99 기준일 열(평가기준일 종가)을 시세 파일의 T 값으로 다시 붓는다(`사전컴파일.py --평가종가`). 엔진 앞 · 가정을 쓰는 첫 단계.
    컴파일 뒤에 주가 단계 · C2 · 본선이 시세 파일을 받은 경우도 사슬 한 번에 들어간다. 시세 파일이 없으면 가정을 건드리지 않는다."""
    r = 도구돌기(판, ["사전컴파일.py", 판.가정, "--평가종가"], 담기=True)
    쓰기(끝줄(r["글"]) or "평가기준일 종가 붓기 rc %s" % r["rc"])
    if r["rc"] != 0:
        raise RuntimeError("평가기준일 종가 붓기 rc %s · %s" % (r["rc"], 끝줄(r["글"])))


def _다시맞춤해당(판):
    g = _읽기(판.상(판.가정)) if 판.가정 else None
    m = ((g or {}).get("관측") or {}).get("목표영업이익률") if isinstance(g, dict) else None
    return None if m else "관측.목표영업이익률 이 없다(목표 영업이익률 맞춤을 쓰지 않은 가정)"


def _원천붓기해당(판):
    return None if 판.있나("_raw/원천_조립.json") else "A2 원천 조립(_raw/원천_조립.json)이 없다"


def _원천붓기뒤(판, rc, 쓰기):
    """원천붓기 rc 1 = 차이(가정 값 ≠ A2) 또는 소계 어긋남. 값 · 분류 차이와 소계 어긋남은 덮지 않고 멈춘다(입력 오류로 바꾼다 · 사람이 원문으로 본다).
    근거 글만 다른 차이(컴파일 · 정렬이 다듬은 출처 글 · `원천붓기.차이가름`)는 발견으로 두고 사슬은 간다. 가름 줄을 못 읽으면 멈춘다."""
    if rc != 발견:
        return rc
    try:
        글 = io.open(판.상(os.path.join(작업곳, "로그", "원천붓기.txt")), encoding="utf-8", errors="replace").read()
    except OSError:
        글 = ""
    가 = re.search(r"차이 가름: 값 · 분류 (\d+) · 근거 글만 (\d+)", 글)
    소 = re.search(r"소계 대조\([^)]*\): \d+건 · 어긋남 (\d+)건", 글)
    어긋 = int(소.group(1)) if 소 else 0
    if 가 and int(가.group(1)) == 0 and 어긋 == 0:
        쓰기("근거 글만 다른 차이 %s칸(컴파일 · 정렬이 다듬은 출처 글). 값 · 분류 차이 0 · 소계 어긋남 0 이라 사슬은 간다" % 가.group(2))
        return 발견
    쓰기("멈춤: 가정 13번에 적힌 값 · 분류와 A2 보정본이 다르다(또는 소계 어긋남 %d). 덮지 않았다. 원문으로 어느 쪽이 맞는지 보고 "
       "A2 가 맞으면 `원천붓기.py --가정 <가정> --덮기`, 가정이 맞으면 A2 갈래가 보정본을 고친다" % 어긋)
    return 입력오류


def _엔진뒤(판, rc, 쓰기):
    """가정을 쓰는 마지막 단계 바로 뒤. 근거 칸의 「미사용」 글과 선언이 다르면 여기서 멈춘다(두면 워크북 마감 I-52 가 끝에서 막는다)."""
    import 미사용 as _미                                             # noqa: PLC0415
    어 = _미.짝어긋남(_읽기(판.상(판.가정)) or {})
    if rc == 0 and 어:
        쓰기("멈춤: 「미사용」 글과 선언이 다르다 · " + " / ".join(어[:6]))
        return 1
    return rc


def _본선넘김뒤(판, rc, 쓰기):
    """본선넘김 붓기 rc 1 은 다섯 가운데 하나다. 판단 대기(판단모형 · 사람이 닫는다 · 사슬은 간다) · 차이 · 단위다름 · 꼴 오류 · 처분 없는 회사 전망(멈춘다).
    장부(_raw/본선넘김.json)의 상태로 가른다."""
    if rc != 발견:
        return rc
    d = _읽기(판.상("_raw/본선넘김.json"))
    항 = (d.get("항목") or []) if isinstance(d, dict) else []
    막 = [r for r in 항 if isinstance(r, dict) and r.get("상태") in ("차이", "단위다름", "자리충돌")]
    꼴 = (d.get("꼴오류") or []) if isinstance(d, dict) else []
    if not isinstance(d, dict):
        쓰기("본선넘김 장부를 읽지 못했다. 멈춘다")
        return 입력오류
    전망 = [r for r in d.get("전망") or [] if isinstance(r, dict) and r.get("상태") == "처분 없음"]
    if 전망:                                                        # 1.3.3. 회사가 밝힌 전망에 넣은 칸도 넣지 않은 까닭도 없다(투자자 모드에서도 멈춘다)
        쓰기("멈춤: 처분이 없는 회사 전망 %d건(%s). 설계도 계획조정[](가정 관측.계획조정[])에 반영 · 반영 안 함 · 확인 불가 가운데 하나와 까닭을 적는다"
           % (len(전망), " · ".join("%s" % r.get("번호") for r in 전망[:6])))
        return 입력오류
    if 막 or 꼴:
        쓰기("멈춤: 본선넘김 %s%s. 덮지 않았다. 원문으로 어느 쪽이 맞는지 보고 넘긴 값이 맞으면 `본선넘김.py 붓기 --가정 <가정> --덮기`"
           % (" · ".join("%s %s" % (r.get("번호"), r.get("상태")) for r in 막[:6]), (" · 꼴오류 %d" % len(꼴)) if 꼴 else ""))
        return 입력오류
    return 발견                                                     # 판단 대기 · 보고됨만. 판단모형 · 넘긴몫이 다시 본다


def _넣기명령(판):
    a = ["레터원고.py", "넣기", 판.가정, "--덮어쓰기"]
    m = 판.옵션.get("넣기방식")
    if m in _넣기방식:
        a.append(_넣기방식[m])
    return a


def _넣기다시(판):
    """판단 산출(레터 원고 묶음)을 덮는 넣기만 `--다시 넣기` 를 요구한다. 1.1.3(H29) — `--옵션 넣기방식=묶음우선` 은 그 옵션이 곧 「묶음 글로 가정 쪽 원고를
    덮는다」 는 뜻이라 매 실행 `--다시 넣기` 를 다시 묻지 않는다(사슬이 넣기 · 엔진 · 게이트 세 번으로 갈리던 자리). 거꾸로(가정 → 묶음)는 그대로 묻는다."""
    m = 판.옵션.get("넣기방식")
    if m == "거꾸로":
        return "넣기 --거꾸로 는 가정 쪽 글을 레터 원고 묶음에 옮겨 쓴다(원고 묶음을 덮는다)"
    return None


def _원고묶음(판):
    """넣을 원고 묶음(`_raw/레터원고/*.json` — 「_」 로 시작하는 파일은 뺀다 · 넣기와 같은 고르기) 경로 목록."""
    return sorted(p for p in glob.glob(판.상(os.path.join("_raw", "레터원고", "*.json"))) if not os.path.basename(p).startswith("_"))


def _넣기해당(판):
    """넣기는 판단모형 · 다시맞춤 바로 뒤, 엔진 · 워크북 마감 앞에 돈다(가정을 바꾸는 단계를 마감 앞에 모은다).
    원고 묶음이 아직 없으면(레터 원고 갈래 앞의 첫 바퀴) 해당없음이다. 원고가 없다는 멈춤은 「원고요건」 단계가 그 자리에서 한다."""
    return None if _원고묶음(판) else "넣을 원고 묶음이 아직 없다(_raw/레터원고/*.json — 레터 원고 갈래 뒤에 돈다)"


def _원고요건내부(판, 쓰기):
    """원고 요건 대조(종전 넣기 단계의 뒤 일). 원고 묶음이 없으면 종전 넣기처럼 입력 오류로 멈춘다(초안이 원고 없이 서지 않게)."""
    if not _원고묶음(판):
        쓰기("넣을 원고가 없다(_raw/레터원고/*.json) — 레터 원고 갈래 뒤 `--부터 넣기` 로 다시 돈다")
        return 입력오류
    r = 도구돌기(판, ["레터.py", 판.가정, "--원고요건", "--json"], 담기=True)
    try:
        d = json.loads(r["글"][r["글"].index("{"):])
    except ValueError:
        쓰기("원고 요건을 읽지 못했다 — %s" % 끝줄(r["글"]))
        return 입력오류
    _쓰기(판.상("_raw/원고요건.json"), d)
    누락 = d.get("누락") or []
    쓰기("원고 요건 %d · 누락 %d" % (len(d.get("요건") or []), len(누락)))
    if 누락:
        쓰기("원고 누락 %d곳 — 판단 구간(레터 원고)으로 돌아간다: %s" % (
            len(누락), " · ".join("%s" % (x.get("자리") if isinstance(x, dict) else x) for x in 누락)[:400]))
        # 다시 띄우기 횟수 상한(`발동장부.다시돌기상한`). 누락으로 멈출 때마다 센다(모든 시도). 상한이면 더 띄우지 않고 이 멈춤으로 끝난다
        import 발동장부 as _발                                 # noqa: PLC0415
        묶 = sorted({str(x.get("묶음")) for x in 누락 if isinstance(x, dict) and x.get("묶음")})
        회, 줄들 = _발.다시돌기적기(판.상("_raw"), "원고묶음", "묶음 %s · 누락 %d곳" % (" · ".join(묶) or "모름", len(누락)))
        쓰기(_발.다시돌기글("누락 묶음(%s)만 다시 띄우기" % (" · ".join(묶) or "모름"), 회, 줄들, "이 멈춤(원고요건 누락)으로 끝납니다"))
        return 발견
    return 통과


def _게이트명령(판):
    return ["레터게이트.py", "레터_초안.md", "-o", 판.레터, "--가정", 판.가정, "--점검", 점검기록]


# ── 내부 단계

def _교열내부(판, 쓰기):
    """교열 검토는 판단 구간(교열자 · `.claude/갈래/L2_레터교열.md`)이다. 이 단계는 기록만 확인한다(`레터교열.확인`):
    표시 · 원고 묶음 고침 · 남은 목록이 섰나. 덜 섰으면 멈춘다(교열 없이 게이트로 가지 않는다)."""
    try:
        import 레터교열 as _교                                # noqa: PLC0415
        rc, 줄 = _교.확인(판.상("."))
    except Exception as e:                                       # noqa: BLE001
        쓰기("교열 기록을 읽지 못했다 — %s: %s" % (type(e).__name__, e))
        return 발견
    for x in 줄:
        쓰기(x)
    _쓰기(판.상("_raw/교열/확인.json"), {"rc": rc, "줄": 줄})
    return 발견 if rc else 통과


def _쪽브라우저():
    try:
        import 레터쪽 as _쪽                                    # noqa: PLC0415
        return _쪽.브라우저()
    except Exception:                                         # noqa: BLE001
        return None


def _쪽해당(판):
    if not _쪽브라우저():
        return ("크롬 · 엣지 브라우저를 찾지 못해 A4 쪽 틀을 재지 못했다. 레터 HTML(화면판)은 게이트가 낸 그대로다. "
                "크롬이나 엣지를 설치하거나 환경변수 ADDER_브라우저 에 실행 파일 경로를 적고 `--단계 레터쪽` 으로 다시 돈다")
    return None


def _쪽입력(판):
    밑 = 판.레터[:-3]
    return [(판.레터, "파일", True), (밑 + ".html", "파일", True), (밑 + ".게이트.json", "파일", True),
            ("레터_초안.장부.json", "파일", True)]


def _PDF산출(판):
    밑 = 판.레터[:-3]
    return [밑 + ".pdf", 밑 + "_부록.pdf"]


def pymupdf있나():
    import importlib.util                                     # noqa: PLC0415
    try:
        return importlib.util.find_spec("pymupdf") is not None
    except (ImportError, ValueError):
        return False


def _PDF내부(판, 쓰기):
    if not pymupdf있나():
        쓰기("멈춤: 레터 PDF 를 내려면 pymupdf 가 있어야 한다(PDF 를 다시 읽어 쪽 수 · 글자 · 칸을 검사한다 · 키트에 싣지 않는다).")
        쓰기('설치: "%s" -m pip install pymupdf' % sys.executable)
        쓰기("설치한 뒤 `회차실행.py --단계 PDF` 로 이 단계만 다시 돈다. 레터 HTML(브라우저 인쇄로 A4)은 PDF 없이도 그대로 쓴다")
        return 입력오류
    r = 도구돌기(판, ["레터쪽.py", ".", "--PDF", "--쪽그림", "1,2,끝"])
    쓰기(r["글"].rstrip())
    return r["rc"] if isinstance(r["rc"], int) else 발견


def _주가내부(판, 쓰기):
    if 판.국가 == "US":
        return _미국주가(판, 쓰기)
    if 판.국가 != "KR":
        쓰기("미구현 — 관할 %s 의 일봉을 받는 길이 없다. 레터_주가.csv(「#」 주석 · date,close)를 따로 둔다" % 판.국가)
        return 미구현
    if not 판.종목:
        쓰기("--종목(국내 6자리)도 가정 메타 종목코드도 없다")
        return 입력오류
    기 = datetime.date.fromisoformat(판.T)
    시작 = (기 - datetime.timedelta(days=int(판.옵션.get("주가일수") or 430))).strftime("%Y%m%d")
    # 1.1.2(P5) — 창 끝은 평가기준일(T)이다. 오늘로 받으면 T 뒤 거래일이 레터_주가.csv 에 섞여 평가기준일 뒤 정보가 레터에 든다.
    #   T 뒤 주가가 필요한 회차(평가기준일 뒤의 주가 경로를 일부러 싣는 판)만 `--옵션 주가뒤포함=1`
    뒤포함 = ("%s" % (판.옵션.get("주가뒤포함") or "")).strip() not in ("", "0", "아니오", "false")
    끝 = (datetime.date.today() if 뒤포함 else min(datetime.date.today(), 기)).strftime("%Y%m%d")
    r = 도구돌기(판, ["naver_price.py", "--ticker", 판.종목, "--domestic", "--일봉", "--부터", 시작, "--까지", 끝], 담기=True)
    쓰기(r["글"].rstrip()[-400:])
    p = 판.상(os.path.join("_raw", "peers", "sise_%s_day_%s_%s.json" % (판.종목, 시작, 끝)))
    줄 = _읽기(p)
    if 줄 and not 뒤포함:
        T8 = 기.strftime("%Y%m%d")
        줄 = [x for x in 줄 if ("%s" % x[0]).replace("-", "")[:8] <= T8]
    if not 줄:
        쓰기("주가를 받지 못했다 — 비슷한 값으로 메우지 않는다")
        return 발견
    with io.open(판.상("레터_주가.csv"), "w", encoding="utf-8-sig") as f:
        f.write("# %s 일별 시세. 출처 api.finance.naver.com/siseJson.naver?symbol=%s (일봉 · 수정주가). 조회일 %s\n"
                % (판.종목, 판.종목, datetime.date.today().isoformat()))
        f.write("date,close\n")
        for d, c in 줄:
            f.write("%s,%s\n" % (d, c))
    쓰기("레터_주가.csv — %d일 (%s ~ %s)" % (len(줄), 줄[0][0], 줄[-1][0]))
    return 통과


def _주가급변내부(판, 쓰기):
    """1.3.3. 조사 전 주가 급변 감지(`주가점검.py 급변`). 국내는 시세 파일이 없으면 대상 일봉을 `_raw/시세` 에 먼저 받는다.
    미국은 `주가` 단계가 받은 레터_주가.csv 를 읽는다. 급변이 있거나 시세를 못 읽으면 발견(사슬은 간다)."""
    import 주가점검 as _점                                   # noqa: PLC0415
    기 = datetime.date.fromisoformat(판.T)
    if 판.국가 == "KR" and not _점.대상등락(판.폴더, 판.종목, 기):
        r = 도구돌기(판, ["naver_price.py", "--ticker", 판.종목, "--domestic", "--일봉", "--부터", (기 - datetime.timedelta(days=430)).strftime("%Y%m%d"),
                        "--까지", 기.strftime("%Y%m%d"), "--출력", 판.상("_raw/시세")], 담기=True)
        쓰기(r["글"].rstrip()[-400:])
    r = 도구돌기(판, ["주가점검.py", "급변", "--종목", 판.종목, "--평가기준일", 판.T, "--폴더", 판.폴더], 담기=True)
    쓰기(r["글"].rstrip())
    return r["rc"] if isinstance(r["rc"], int) else 발견


def _지수해당(판):
    if not (판.F and 판.T) or 판.F >= 판.T:
        return "날짜 하나 판(재무기준일 = 평가기준일) — 시장 변동을 견줄 사이 기간이 없다"
    if 판.국가 not in ("KR", "US"):
        return "관할을 모른다 — --국가 KR|US"
    return None


def _미국주가(판, 쓰기):
    """1.1.11 — 미국 종목 일봉(야후 차트 창구 — 대표 지수와 같은 창구 · `갭해석.지수받기`)을 레터_주가.csv 에. 창은 평가기준일 앞 430일 ~ 평가기준일
    (T 뒤 거래일은 싣지 않는다 — `주가뒤포함=1` 이면 오늘까지). 레터는 이 파일로 평가 종가가 평가기준일 앞 마지막 거래일의 값인지 보고 그 날을 적는다
    받지 못하면 발견(비슷한 값으로 메우지 않는다)."""
    import urllib.parse                                         # noqa: PLC0415
    import urllib.request                                       # noqa: PLC0415
    if not 판.종목:
        쓰기("--종목(미국 티커)도 가정 메타 종목코드도 없다")
        return 입력오류
    기 = datetime.date.fromisoformat(판.T)
    시작 = 기 - datetime.timedelta(days=int(판.옵션.get("주가일수") or 430))
    뒤포함 = ("%s" % (판.옵션.get("주가뒤포함") or "")).strip() not in ("", "0", "아니오", "false")
    끝 = datetime.date.today() if 뒤포함 else min(datetime.date.today(), 기)
    p1 = int(datetime.datetime(시작.year, 시작.month, 시작.day, tzinfo=datetime.timezone.utc).timestamp())
    p2 = int(datetime.datetime(끝.year, 끝.month, 끝.day, tzinfo=datetime.timezone.utc).timestamp()) + 86400
    u = "https://query1.finance.yahoo.com/v8/finance/chart/%s?period1=%d&period2=%d&interval=1d" % (urllib.parse.quote(판.종목), p1, p2)
    try:
        d = json.loads(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=30).read().decode("utf-8"))
    except Exception as e:                                       # noqa: BLE001
        쓰기("주가를 받지 못했다 — %s (비슷한 값으로 메우지 않는다)" % e)
        return 발견
    r = ((d.get("chart") or {}).get("result") or [None])[0] or {}
    ts, cl = r.get("timestamp") or [], (((r.get("indicators") or {}).get("quote") or [{}])[0].get("close") or [])
    줄 = sorted((datetime.datetime.fromtimestamp(t, datetime.timezone.utc).date().isoformat(), float(c)) for t, c in zip(ts, cl) if c is not None)
    줄 = [x for x in 줄 if x[0] <= 끝.isoformat()]
    if not 줄:
        쓰기("주가를 받지 못했다 — 빈 응답(비슷한 값으로 메우지 않는다)")
        return 발견
    with io.open(판.상("레터_주가.csv"), "w", encoding="utf-8-sig", newline="\n") as f:
        f.write("# %s 일별 시세. 출처 query1.finance.yahoo.com/v8/finance/chart/%s (일봉 · 장 마감 값). 조회일 %s\n"
                % (판.종목, 판.종목, datetime.date.today().isoformat()))
        f.write("date,close\n")
        for 날, 값 in 줄:
            f.write("%s,%s\n" % (날, 값))
    쓰기("레터_주가.csv — %d일 · 마지막 %s %s" % (len(줄), 줄[-1][0], 줄[-1][1]))
    return 통과


def _지수내부(판, 쓰기):
    """1.1.3(A1) — 표시통화 시장의 대표 지수 일봉(국내 KOSPI · 미국 S&P 500 — 갭해석설정.json)을 회사 폴더의 레터_지수.csv 에. 받지 못하면 발견(비슷한 값으로 메우지 않는다)."""
    try:
        import 갭해석 as _G                                     # noqa: PLC0415
        with io.open(판.상(판.가정), encoding="utf-8") as f:
            가 = json.load(f)
        p, n = _G.지수받기(가, 판.상("."))
    except Exception as e:                                       # noqa: BLE001
        쓰기("지수를 받지 못했다 — %s" % e)
        return 발견
    쓰기("레터_지수.csv — %d일 → %s" % (n, p))
    return 통과


def _배수띠해당(판):
    if 판.국가 == "KR" and not 판.있나("_raw/dart_앵커시계열.json"):
        return "공시 이익 시계열(_raw/dart_앵커시계열.json)이 없다"
    if 판.국가 == "US" and not 판.있나("_raw/companyfacts.json"):
        return "공시 이익(_raw/companyfacts.json)이 없다"
    if 판.국가 not in ("KR", "US"):
        return "관할을 모른다 — --국가 KR|US"
    return None


def _배수띠내부(판, 쓰기):
    """회사 자신의 과거 연말 배수(월봉 결산월 종가 × 공시 이익 · 지난 10해)를 `_raw/자기배수.json` 에(`갭해석.배수띠받기`).
    네트워크(작은 호출 한 번). 받지 못하면 발견(비슷한 값으로 메우지 않는다) — 레터는 그 소절을 싣지 않는다."""
    try:
        import 갭해석 as _G                                     # noqa: PLC0415
        with io.open(판.상(판.가정), encoding="utf-8") as f:
            가 = json.load(f)
        p, n = _G.배수띠받기(가, 판.상("."))
    except Exception as e:                                       # noqa: BLE001
        쓰기("과거 배수 자료를 받지 못했다 — %s" % e)
        return 발견
    쓰기("자기배수 — %d해 → %s" % (n, p))
    return 통과


def _쌓기회차(판):
    import 쌓기                                                 # noqa: PLC0415
    F = 판.F if 판.가정 or 판.F != 판.T else None                   # 가정도 인자도 없으면 판은 F = T 로 둔다. 아직 모르는 것이다
    return 쌓기, 쌓기.회차(판.상("_raw"), 판.국가, 판._종목, 판.T, F, 판.상(판.가정) if 판.가정 else None)


def _쌓기씨앗해당(판):
    """이 회차의 씨앗을 이미 뿌렸으면 다시 뿌리지 않는다(새 정기공시를 한 번만 묻는다). 이 단계를 이름으로 불러도 같다."""
    쌓기, 회 = _쌓기회차(판)
    장 = 회.장부()
    줄 = (장.get("걸음") or {}).get("씨앗")
    return "이 회차의 씨앗을 이미 돌았다(%s · %s)" % (줄.get("상태"), 줄.get("때")) if 줄 and 줄.get("상태") in ("됨", "끔") and 장.get("평가기준일") == 회.T else None


def _쌓기씨앗내부(판, 쓰기):
    쌓기, 회 = _쌓기회차(판)
    os.makedirs(회.raw, exist_ok=True)
    for x in 쌓기.씨앗글(쌓기.씨앗(회)):
        쓰기(x)
        print("  " + x)                                        # 새 정기공시 · 낡은 갈래 · 뺀 수는 본선이 받기 앞에 봐야 한다
    return 통과


def _쌓기사실내부(판, 쓰기):
    """원천 · 조사 · 재료를 캐시에. 못 쌓은 것은 까닭을 적고 지나간다. 장부와 캐시 실물이 어긋나면 한 번 더 넣는다."""
    쌓기, 회 = _쌓기회차(판)
    for _ in range(2):
        쌓기.사실넣기(회)
        막 = [x for x in 쌓기.점검(회.raw, "사실")[0] if "쌓기사실" in x]
        if not 막:
            break
    for x in 막:
        쓰기("막힘: " + x)
    쓰기(쌓기.쌓음줄(회.raw))
    return 발견 if 막 else 통과


def _쌓기평가내부(판, 쓰기):
    """평가 기록을 캐시에 넣고, 쌓기 점검을 지나면 납품 완료 표지를 찍는다. 마지막 줄이 화면에 나가는 「쌓음」 한 줄이다."""
    쌓기, 회 = _쌓기회차(판)
    쌓기.평가넣기(회)
    막 = 쌓기.납품표지(회.raw)
    if 막 and any("쌓기사실" in x for x in 막):                   # 캐시가 그 사이 지워졌거나 바뀌었다. 한 번 더 넣는다
        쌓기.사실넣기(회)
        막 = 쌓기.납품표지(회.raw)
    for x in 막:
        쓰기("막힘: " + x)
    쓰기(쌓기.쌓음줄(회.raw))
    return 발견 if 막 and 쌓기.서는가(회.raw) else 통과


def _쌓기앞(판, 쓰기):
    """레터 초안 앞. 1.4 로 시작한 회차는 사실을 쌓은 줄이 있어야 레터 단계가 열린다. 고치는 법은 명령 한 줄이다."""
    쌓기, 회 = _쌓기회차(판)
    막 = 쌓기.점검(회.raw, "사실")[0]
    if 막:
        raise RuntimeError(" / ".join(막))


def _쌓기목록들(판):
    """공용 캐시의 목록 파일(폴더 밖). 다른 회차가 지우거나 바꾸면 쌓기 단계가 다시 돈다."""
    쌓기, 회 = _쌓기회차(판)
    if not 회.국가 or not 회.종목:
        return []
    곳들 = [(서, "목록.json") for 서 in ("원천", "조사", "사실", "발언", "평가")] + [("사실", "%s.jsonl" % (회.F or 회.T)), ("발언", "발언.jsonl")]
    return [(os.path.join(쌓기.공용뿌리(), 서, *회.회사자리.split("/"), 이름), "파일", False) for 서, 이름 in 곳들]


def _꾸러미내부(판, 쓰기):
    쓰기("지금 쓸 수 있는 것: 쌓기사실 · 쌓기평가 단계가 공용 캐시에 쌓는다.")
    쓰기("미구현 — 꾸러미 내보내기(회사 × 기준일 단위 · 원천 · 조사 갈래 산출 · 시장 자료 · 매크로 · 리포트 축 · 목록.json)는 규격 v0 만 섰다(종료 코드 3)")
    return 미구현


def _종목필요(판):
    if not 판.종목:
        return "--종목(국내 6자리 · 미국 티커)도 가정 메타 종목코드도 없다"
    if 판.국가 not in ("KR", "US"):
        return "관할을 모른다 — --국가 KR|US"
    return None


# 신호 도구 가운데 거친바퀴 · 민감도격자 · 결합민감도 산출을 읽는 것(`신호단계.json` 의 산출 이름). 「신호」 단계는 건너뛰고 「신호뒤」 단계가 돌린다
_신호뒤도구 = ("동인그래프", "정보가치", "닫힘검사", "변수카드")
_판단앞신호 = ("기저율", "지속성")         # 1.3.1. 판단모형이 읽는 신호 재료. 판단모형 앞 「기저율」 단계가 돌린다


def _판단앞신호낡음(판):
    """판단모형 앞에서 지은 기저율 · 지속성이 지금 가정 값보다 낡았나(1.3.1).
    판단모형 --적용 · 다시맞춤이 가정 값을 바꾸면 `_raw/기저율.json` 에 찍힌 가정값해시가 지금 가정과 달라진다.
    그때 「신호」 단계가 둘을 최종 가정으로 다시 지어, 판단장부 · 게이트 다시재기 · 레터가 같은 최종 파일을 읽게 한다.
    지속성은 가정 예측 열을 읽으므로 기저율과 함께 다시 짓는다. 기저율 파일이 없거나 해시를 못 보면 낡음으로 본다(패널이 없으면 도구가 다시 건너뛴다)."""
    if not 판.가정:
        return True
    p = 판.상("_raw/기저율.json")
    if not os.path.exists(p):
        return True
    try:
        import 신호파일                                          # noqa: PLC0415
        d = _읽기(p)
        if not (isinstance(d, dict) and d.get(신호파일.값해시키)):
            return True
        return 신호파일.낡음(p, 판.상(판.가정), d)
    except Exception:                                           # noqa: BLE001
        return True


def _신호명령(판):
    빼기 = ("결합민감도", "민감도격자") + _신호뒤도구 + (() if _판단앞신호낡음(판) else _판단앞신호)
    return ["신호돌리기.py", 판.가정, "--건너뛰기", ",".join(빼기)]


# 1.7 A0. 헤드리스 측정 모드에서 돌리지 않는 단계 — 쌓기(씨앗 · 캐시 넣기), 레터 산문 · 재료 · 교열 · 도표 · 파생 보고서, 워킹파일 · 꾸러미.
# 가정을 고치는 단계 가운데 「넣기」(레터 원고의 글 칸)만 여기에 든다. 값 칸을 고치는 단계는 돈다
헤드리스건너뜀 = ("쌓기씨앗", "쌓기사실", "쌓기평가",
             "회사재료", "산업재료", "넣기", "주가", "지수", "배수띠", "본편재료", "역산",
             "원고요건", "초안", "교열", "게이트", "레터쪽", "PDF",
             "짓기", "붓기", "마감", "워킹대조", "워킹게이트", "꾸러미")
헤드리스캐시곳 = "헤드리스캐시"              # `_회차실행/` 아래 회차 전용 축적 캐시 뿌리(`DCF_축적캐시`)


def _기준일표지해당(판):
    return None if 판.옵션.get("헤드리스") else "헤드리스 측정에서만 돈다(보통 회차는 쌓기씨앗이 쌓인 조사에 표지를 단다)"


def _출처셈(j, T, 조사일, F):
    """조사 산출의 출처 항목마다 판정 → {뒤 · 안 · 모름 · 사이 · 섞임 · 이미뒤} 수. 값은 바꾸지 않는다."""
    import 기준일뒤 as _뒤                                            # noqa: PLC0415
    셈 = {"뒤": 0, "안": 0, "모름": 0, "사이": 0, "섞임": 0, "이미뒤": 0}

    def 걷기(x):
        if isinstance(x, dict):
            if _뒤._잎출처인가(x):
                if x.get("기준일뒤") is True:
                    셈["이미뒤"] += 1
                else:
                    상 = _뒤.항목판정(x, T, 조사일, F)[0]
                    셈[상 if 상 in 셈 else "모름"] += 1
                return
            for k, v in x.items():
                if k not in ("근거범위", "근거범위_기준일뒤", "보강_B2"):
                    걷기(v)
        elif isinstance(x, list):
            for v in x:
                걷기(v)
    걷기(j)
    return 셈


def _웹출처(x):
    """출처 항목이 웹 글인가(주소가 있다) — 공시 접수번호만 있는 항목은 아니다."""
    import 기준일뒤 as _뒤                                            # noqa: PLC0415
    return any(isinstance(x.get(k), str) and re.search(r"https?://|www\.", x.get(k)) for k in _뒤.출처칸)


def _빈출처(x, 왜):
    """사전 칸에 놓인 출처 항목을 뺄 때 남기는 빈 출처 — 항목의 꼴(근거.출처 칸)은 지키고 글 · 숫자 · 주소는 남기지 않는다."""
    return {"출처": "(평가기준일 뒤 정보라 헤드리스 측정에서 뺐다)" if 왜 == "뒤" else "(날짜를 모르는 웹 출처라 백테스트에서 뺐다)",
            "기준일뒤": True if 왜 == "뒤" else x.get("기준일뒤", False), "뺌": 왜,
            "기준일뒤_사유": x.get("기준일뒤_사유")}


def _뒤빼기(d, T, 조사일, F, 백테스트=False):
    """표지를 단 조사 산출에서 평가기준일 뒤 정보를 **뺀다**(제자리) → 셈 dict.
    빼는 것은 **출처 항목(잎)만**이다. 잎이 아닌 사전(근거범위를 품은 축 · 여러 칸을 가진 항목)은 원소째 빼지 않는다.
      원소째  목록의 원소가 곧 출처 항목이면 그 원소를 뺀다(회사 발언 한 줄처럼 글과 출처가 한 사전)
      잎      항목 안의 출처 사전을 뺀다. 그 항목은 남는다. 사전 값 자리(예: 본선넘김 줄의 「근거」)는 꼴을 지키려 빈 출처(`_빈출처`)로 바꾸고,
              목록 원소 자리(축의 출처 목록)는 빼낸다
      축칸    축의 `근거범위_기준일뒤` · `근거범위_밴드_기준일뒤` 칸, 그리고 근거 출처를 모두 잃은 근거범위(None 으로 비우고 까닭을 적는다)
    빼는 잎 — `기준일뒤: true`(뒤) · 백테스트면 날짜를 모르는 웹 출처(모름웹). 근거범위 사전의 「출처」 글도 백테스트면 같은 판정을 받는다.
    백테스트에서 축 근거 출처 가운데 모름웹만 빠지고 다른 출처가 남으면 그 축은 `축모름웹섞임`(부르는 쪽이 축섞임처럼 막는다).
    LLM 이 `_raw` 를 읽어도 뒤 정보의 글 · 숫자를 보지 못하게 하는 자리다(표지만 달면 본문이 남는다). 원본은 부르는 쪽이 따로 둔다."""
    import 기준일뒤 as _뒤                                            # noqa: PLC0415
    셈 = {"원소째": 0, "잎": 0, "축칸": 0, "뒤": 0, "모름웹": 0, "축모름웹섞임": []}

    def 뺄까(x):                                                    # 출처 항목 하나 → None(두기) · 「뒤」 · 「모름웹」
        if x.get("기준일뒤") is True:
            return "뒤"
        if 백테스트 and _웹출처(x) and _뒤.항목판정(x, T, 조사일, F)[0] == "모름":
            return "모름웹"
        return None

    def 걷기(x, 축셈=None):
        """축셈 = 이 걸음이 든 축의 {"남": 남은 출처 수, "뺌": {까닭: 수}}."""
        if isinstance(x, dict):
            for k in list(x.keys()):
                if k in ("근거범위_기준일뒤", "근거범위_밴드_기준일뒤"):
                    x.pop(k)
                    셈["축칸"] += 1
                    continue
                if k == "근거범위":
                    continue
                v = x[k]
                if isinstance(v, dict) and _뒤._잎출처인가(v):
                    왜 = 뺄까(v)
                    if 왜:
                        x[k] = _빈출처(v, 왜)                        # 칸 꼴(근거.출처)은 남기고 글 · 숫자만 지운다
                        셈["잎"] += 1
                        셈[왜] += 1
                        if 축셈 is not None:
                            축셈["뺌"][왜] = 축셈["뺌"].get(왜, 0) + 1
                    elif 축셈 is not None:
                        축셈["남"] += 1
                    continue
                if isinstance(v, dict) and "근거범위" in v and 축셈 is None:
                    축하나(v)
                    continue
                걷기(v, 축셈)
        elif isinstance(x, list):
            남 = []
            for v in x:
                if isinstance(v, dict) and _뒤._잎출처인가(v):
                    왜 = 뺄까(v)
                    if 왜:
                        셈["원소째" if 축셈 is None else "잎"] += 1
                        셈[왜] += 1
                        if 축셈 is not None:
                            축셈["뺌"][왜] = 축셈["뺌"].get(왜, 0) + 1
                        continue
                    if 축셈 is not None:
                        축셈["남"] += 1
                elif isinstance(v, dict) and "근거범위" in v:
                    축하나(v)
                else:
                    걷기(v, 축셈)
                남.append(v)
            x[:] = 남

    def 축하나(ax):
        축셈 = {"남": 0, "뺌": {}}
        r = ax.get("근거범위")
        if isinstance(r, dict) and isinstance(r.get("출처"), str) and r["출처"].strip():
            웹 = bool(re.search(r"https?://|www\.", r["출처"]))
            if 백테스트 and 웹 and _뒤.글판정(r["출처"], T, 조사일, F)[0] == "모름":
                축셈["뺌"]["모름웹"] = 축셈["뺌"].get("모름웹", 0) + 1
                셈["모름웹"] += 1
                r = None
            else:
                축셈["남"] += 1
        걷기(ax, 축셈)
        if 축셈["뺌"] and not 축셈["남"] and ax.get("근거범위") is not None:
            ax["근거범위"] = None
            ax["근거범위_까닭"] = "근거 출처를 모두 뺐다(평가기준일 뒤 · 날짜 모름 웹) — 기준일 안 출처로 다시 잡는다(1.7 A0)"
            셈["축칸"] += 1
        elif 축셈["뺌"].get("모름웹") and 축셈["남"]:
            셈["축모름웹섞임"].append("%s" % (ax.get("축") or ax.get("이름") or ax.get("id") or "?"))

    for ax in (d.get("scenario_axes") or []) if isinstance(d, dict) else []:
        if isinstance(ax, dict):
            축하나(ax)
    if isinstance(d, dict):
        for k in list(d.keys()):
            if k != "scenario_axes":
                v = d[k]
                if isinstance(v, dict) and _뒤._잎출처인가(v):
                    왜 = 뺄까(v)
                    if 왜:
                        d[k] = _빈출처(v, 왜)
                        셈["잎"] += 1
                        셈[왜] += 1
                    continue
                if isinstance(v, dict) and "근거범위" in v:
                    축하나(v)
                else:
                    걷기(v)
    return 셈


def _기준일표지내부(판, 쓰기):
    """1.7 A0. 헤드리스 측정에서 회차 `_raw` 의 조사 산출(B1 · B2 · D · A3 · F · C1)에 「평가기준일 뒤 정보」 표지를 단다(`기준일뒤.표지`).
    쌓기씨앗을 끄므로 쌓인 조사에 다는 표지가 회차에 오지 않는다 — 그 자리를 여기서 같은 규칙으로 채운다. 바꾼 파일의 옛것은
    `_회차실행/기준일표지_원본/` 에 둔다. 출처의 뒤 · 안 · 모름 수를 헤드리스 기록에 남긴다.
    1.7 A0-2: 표지를 단 뒤 `_raw` 본체에서 뒤 출처 항목을 뺀다(`_뒤빼기`). `--백테스트` 면 날짜 모름 웹 출처도 뺀다. 뺀 수도 기록에.
    축 근거 범위에 평가기준일 뒤 출처가 섞여 남으면(옮길 수 없는 「섞임」) 값 재료에 뒤 정보가 든 것이라 입력 오류(2)."""
    import 기준일뒤 as _뒤                                            # noqa: PLC0415
    import 조사축적 as _조                                            # noqa: PLC0415
    T = 판.T
    F = 판.F if 판.F and T and 판.F < T else None
    raw = 판.상("_raw")
    합 = {"파일": 0, "바꾼파일": 0, "출처": {"뒤": 0, "안": 0, "모름": 0, "사이": 0, "섞임": 0, "이미뒤": 0},
         "새표지": 0, "축옮김": 0, "축섞임": 0, "밴드옮김": 0, "뺌": {"원소째": 0, "잎": 0, "축칸": 0, "뒤": 0, "모름웹": 0}, "축모름웹섞임": [],
         "백테스트": bool(판.옵션.get("백테스트")), "파일별": {}}
    섞인 = []
    보존 = set((_읽기(os.path.join(os.path.dirname(os.path.abspath(__file__)), "발동장부설정.json"), {}) or {}).get("보존본", {}).values())
    for 갈, 상, 분류, p in _조.갈래목록(raw):
        if 분류 != "조사" or 갈 not in _조.표지갈래 or not p.lower().endswith(".json") or 상 in 보존:   # 보존본은 갈래가 낸 그대로 둔다
            continue
        d = _읽기(p)
        if not isinstance(d, dict):
            continue
        조사일 = ("%s" % (d.get("조사일") or ""))[:10] or None
        셈 = _출처셈(d, T, 조사일, F)
        c = _뒤.표지(d, T, 조사일, F, 결산월=판.결산월)
        합["파일"] += 1
        for k, v in 셈.items():
            합["출처"][k] += v
        for k in ("새표지", "축옮김", "축섞임", "밴드옮김"):
            합[k] += c.get(k, 0)
        합["파일별"][상] = dict(셈, 축옮김=c.get("축옮김", 0), 축섞임=c.get("축섞임", 0))
        if c.get("축섞임"):
            섞인.append(상)
        뺌 = _뒤빼기(d, T, 조사일, F, 백테스트=bool(판.옵션.get("백테스트")))
        for k, v in 뺌.items():
            if k == "축모름웹섞임":
                합["축모름웹섞임"] += ["%s:%s" % (상, x) for x in v]
            else:
                합["뺌"][k] += v
        합["파일별"][상]["뺌"] = 뺌
        if c.get("바뀜") or any(뺌.values()):
            옛 = os.path.join(판.폴더, 작업곳, "기준일표지_원본", 상.replace("^", "_뿌리_").replace("/", os.sep))
            if not os.path.exists(옛):
                os.makedirs(os.path.dirname(옛), exist_ok=True)
                with io.open(p, "rb") as a, io.open(옛, "wb") as b:
                    b.write(a.read())
            with io.open(p + ".쓰는중", "w", encoding="utf-8") as f:
                json.dump(d, f, ensure_ascii=False, indent=1)
            os.replace(p + ".쓰는중", p)
            합["바꾼파일"] += 1
    _헤드리스기록(판, {"기준일표지": 합})
    o = 합["출처"]
    쓰기("기준일뒤 표지 — 조사 산출 %d · 바꾼 파일 %d · 출처 뒤 %d(이미 %d) · 안 %d · 모름 %d · 사이 %d · 섞임 %d · 축 근거 범위 옮김 %d · 섞임 %d" % (
        합["파일"], 합["바꾼파일"], o["뒤"], o["이미뒤"], o["안"], o["모름"], o["사이"], o["섞임"], 합["축옮김"], 합["축섞임"]))
    쓰기("기준일뒤 빼기 — 뒤 출처 %d · 날짜 모름 웹 출처 %d%s · 축의 뒤 칸 %d (원본은 _회차실행/기준일표지_원본/)" % (
        합["뺌"]["뒤"], 합["뺌"]["모름웹"], "" if 합["백테스트"] else "(백테스트 아님 — 빼지 않음)", 합["뺌"]["축칸"]))
    쓰기("  뺀 자리 — 원소째 %d · 잎 %d · 축칸 %d" % (합["뺌"]["원소째"], 합["뺌"]["잎"], 합["뺌"]["축칸"]))
    if 섞인:
        쓰기("헤드리스 측정 모드 — 축 근거 범위에 평가기준일 뒤 출처가 섞여 남았다(%s). 값 재료에 뒤 정보가 든다 — 실패로 센다" % " · ".join(섞인[:6]))
        return 입력오류
    if 합["축모름웹섞임"]:
        쓰기("헤드리스 백테스트 — 축 근거 범위에 날짜 모름 웹 출처가 섞여 있었다(%s). 남은 출처만으로 범위가 서는지 모른다 — 실패로 센다"
           % " · ".join(합["축모름웹섞임"][:6]))
        return 입력오류
    return 통과


def 처리안된예외(글):
    """도구 출력이 파이썬의 처리하지 못한 예외로 끝났나 — Traceback 이 있고 마지막 줄이 「예외이름」 또는 「예외이름: 글」 이다.
    그 도구는 종료 1 을 내지만 「발견」 이 아니다(1.7 A0)."""
    글 = "%s" % (글 or "")
    if "Traceback (most recent call last):" not in 글:
        return False
    뒤 = 글[글.rindex("Traceback (most recent call last):"):]
    끝 = [x for x in 뒤.rstrip().splitlines() if x.strip()]
    if len(끝) < 3 or not any(x.startswith('  File "') for x in 끝[1:]):
        return False
    return re.match(r"^[^\W\d][\w.]*(: .*)?$", 끝[-1].strip()) is not None


def 단계표():
    """사슬의 단계 — 이 차례가 정본이다(고른 단계도 이 차례로 돈다)."""
    W = lambda 판: 판.워크북                                            # noqa: E731
    return [
        단계("주가급변", "주가 급변 감지(주가점검 급변. A1 받기 바로 뒤 · 갈래 B1 을 던지기 앞. 문턱을 넘으면 _raw/주가급변.json 이 서고 B1 이 까닭을 조사한다 · 1.3.3)",
             내부=_주가급변내부, 해당=lambda 판: _종목필요(판) or (None if 판.T else "평가기준일을 모른다"), 허용=(0, 1), 입력=_종가입력, 부산출=lambda 판: ["_raw/주가급변.json"]),
        # 1.4.0. 회차의 맨 앞(A1 받기 앞)에 `--단계 쌓기씨앗` 으로 따로 돈다. 기본 사슬에서는 이미 돌았으면 지나간다
        단계("쌓기씨앗", "공용 캐시에서 씨앗 뿌리기(쌓기 씨앗. 원천은 _raw 로, 조사는 허용 칸만 _raw/씨앗/<갈래>/ 로. 새 정기공시가 있는지 묻는다)",
             내부=_쌓기씨앗내부, 해당=_쌓기씨앗해당, 부산출=lambda 판: ["_raw/쌓기장부.json", "_raw/자료성격.json", "_raw/원천축적_씨앗.json"]),
        단계("IR", "최신 실적 IR 묶음 받기(IR묶음 — 미국 8-K 2.02 첨부 · 국내 잠정실적 · 기업설명회) — A1 받기 바로 뒤, 갈래 B1 · C1 · D 와 같은 때. 콜 전사 · 읽음 표지는 이어 적는다(1.1.11)",
             명령=lambda 판: ["IR묶음.py", "받기"] + (["--가정", 판.가정] if 판.가정 else ["--기준일", 판.F or "", "--평가기준일", 판.T or ""]), raw전체=True, 입력=lambda 판: _가(판) if 판.가정 else [],
             산출=lambda 판: ["_raw/IR묶음.json"], 별명=("IR묶음",)),
        단계("원천", "A2 원천 조립 도구(dart_원천 · sec_원천) — 보정본이 있으면 보호",
             명령=_원천명령, 해당=_원천해당, raw전체=True,
             입력=lambda 판: ([("_raw/companyfacts.json", "파일", True)] if 판.국가 == "US" else []),
             산출=lambda 판: ["_raw/원천_조립.json"], 보호=lambda 판: ["_raw/원천_조립.json"], 보호표지=_A2보정표지, 별명=("A2",),
             앞=_원천앞, 뒤=_원천뒤, 허용=(0, 1)),    # 1 은 `_원천뒤` 가 확인한 경고만(도구의 rc 1 오류는 입력 오류로 바꾼다). `--엄격` 이면 멈춘다
        단계("동인원천", "A3 동인 원천 도구 — 갈래가 고친 산출이면 보호",
             명령=_동인원천명령, 해당=_원천해당, raw전체=True, 입력=lambda 판: _가(판),
             산출=lambda 판: ["_raw/동인원천.json"], 보호=lambda 판: ["_raw/동인원천.json"], 별명=("A3",), 뒤=_동인원천뒤),
        단계("합류", "매출 구분 판정 초안(매출구분초안) — 본선이 고쳤으면 보호",
             명령=lambda 판: ["매출구분초안.py", "--가정", 판.가정], raw전체=True, 입력=lambda 판: _가(판),
             산출=lambda 판: ["_raw/매출구분판정.json"], 보호=lambda 판: ["_raw/매출구분판정.json"]),
        단계("동인진단", "E 동인 진단 도구 — 갈래가 고친 산출이면 보호",
             명령=lambda 판: ["동인진단.py", "--가정", 판.가정, "--매출구분판정", "_raw/매출구분판정.json"], raw전체=True,
             입력=lambda 판: _가(판), 산출=lambda 판: ["_raw/동인진단.json"], 보호=lambda 판: ["_raw/동인진단.json"], 별명=("E",)),
        단계("동인지도", "동인 지도 짓기(--덮기 — 정정 · 멈춤 · 성격 확정은 잇는다)",
             명령=lambda 판: ["동인지도짓기.py", 판.가정, "--덮기"], raw전체=True, 입력=lambda 판: _가(판),
             산출=lambda 판: ["_raw/동인지도.json"]),
        # 1.7 A0. 헤드리스 측정에서만 — 쌓기씨앗을 끈 자리에 회차 _raw 조사 산출의 기준일뒤 표지(값을 붓는 단계 앞)
        단계("기준일표지", "[헤드리스] 회차 _raw 조사 산출에 평가기준일 뒤 정보 표지(기준일뒤 · 뒤 · 안 · 모름 수를 헤드리스 기록에 · 축 근거 범위 섞임이면 2)",
             내부=_기준일표지내부, 해당=_기준일표지해당, raw전체=True),  # 뒤 출처는 표지 뒤 본체에서 뺀다(A0-2)
        # 1.3.1. 판단모형 앞 차례(모형조립_빠른가이드 「가정이 서면」 과 같다): A2 보정본 붓기, 본선넘김 붓기, 정렬 컴파일, 기저율 · 지속성.
        #   붓기 둘은 --덮기 없이 돈다(빈 칸만 채운다). 가정에 적힌 값과 다르면(차이) 멈춘다. 어느 쪽이 맞는지는 원문으로 사람이 본다
        #   기저율 · 지속성(신호 도구 가운데 둘)은 판단모형이 읽는 재료라 판단모형 앞에서 돈다. 판단장부 · 다시재기가 같은 재료를 본다
        단계("원천붓기", "A2 보정본을 가정 13번에 붓기(원천붓기. --덮기 없이 · 빈 칸만. 가정 값과 다르면 멈춘다)",
             명령=lambda 판: ["원천붓기.py", "--가정", 판.가정], 해당=_원천붓기해당, 뒤=_원천붓기뒤, 허용=(0, 1), raw전체=True,
             입력=lambda 판: _가(판) + [("_raw/원천_조립.json", "파일", True)]),
        # 1.3.1 D2. 공시채움(원천을 다 옮긴 뒤 한 번 · 매출_2.md). 빈 칸만 채우고 값이 있는 칸은 건드리지 않는다.
        #   이월 판(재무기준일 ≠ 평가기준일)이면 `_raw/사이자본거래.json` 의 반영 사건을 13번 131~135 와 `관측.사이자본거래` 에 옮긴다(배당 · 자기주식).
        #   이 단계가 없으면 공시에서 모은 사이 자본거래가 이월 다리에 들지 않는다. 레터 사건 표의 반영 칸은 그 장부를 읽는다
        단계("공시채움", "공시에 있는데 도구가 안 채운 13번 칸 채우기(공시채움 --적기. 빈 칸만 · 이월 판이면 사이 자본거래 131~135 와 관측.사이자본거래)",
             명령=lambda 판: ["공시채움.py", 판.가정, "--적기"], raw전체=True,
             입력=lambda 판: _가(판) + [("_raw/사이자본거래.json", "파일", False), ("_raw/원천_조립.json", "파일", False),
                                       ("_raw/동인원천.json", "파일", False), ("_raw/부문매출.json", "파일", False)],
             산출=lambda 판: ["_raw/공시채움.json"]),
        단계("본선넘김", "갈래 본선넘김[] 값 붓기(본선넘김 붓기. --덮기 없이 · 빈 칸만. 가정 값과 다르면 멈춘다 · 판단 대기는 판단모형이 닫는다)",
             명령=lambda 판: ["본선넘김.py", "붓기", "--가정", 판.가정], 뒤=_본선넘김뒤, 허용=(0, 1), raw전체=True,
             입력=lambda 판: _가(판), 산출=lambda 판: ["_raw/본선넘김.json"]),
        단계("정렬", "붓기 뒤 정렬 컴파일(사전컴파일 --정렬. 필수 원천행 · 소비처 · 방향 선언 제자리. Tier 1 은 판단모형 앞이라 발견으로 둔다)",
             명령=lambda 판: ["사전컴파일.py", 판.가정, "--정렬"], 허용=(0, 1), raw전체=True, 입력=lambda 판: _가(판)),
        # 1.4.0. 컴파일을 지난 조사와 원천을 공용 캐시에. 못 쌓아도 까닭을 적고 지나간다(쌓기장부 · 캐시의 쌓기상태)
        단계("쌓기사실", "원천 · 조사 · 사실 줄 · 발언 · 유사기업 재료 · 매핑 후보를 공용 캐시에(쌓기 넣기 --사실)", 내부=_쌓기사실내부, 별명=("원천넣기", "조사넣기"),
             입력=lambda 판: _쌓기목록들(판) + [("_raw/" + f, "파일", False) for f in ("원천_조립.json", "동인원천.json", "매출스트림_웹조사.json", "매출스트림_심화.json",
                                                                         "외부제약.json", "peers/핵심표본.json", "peers/C2_상태.json", "dart_제출이력.json", "submissions.json", "투자능력.json", "연결장부.json")]
             + [("계정매핑_추가분.json", "파일", False), ("CLAUDE.md", "파일", False)],
             산출=lambda 판: ["_raw/쌓기장부.json"], 부산출=lambda 판: ["_raw/자료성격.json"]),
        단계("기저율", "기저율 · 지속성(신호 도구 둘. 판단모형이 읽는 재료. 공용 패널이 없으면 건너뛴다)",
             명령=lambda 판: ["신호돌리기.py", 판.가정, "--만", ",".join(_판단앞신호), "--낼", "_raw/신호돌리기_앞.json"],
             허용=(0, 1), raw전체=True, 입력=lambda 판: _가(판, "값"), 산출=lambda 판: ["_raw/신호돌리기_앞.json"]),
        # 1.4.0 카드 8마. 회사 절의 표 재료. 원고 요건(재료 도착표 · 비울 수 없는 칸)도 이 산출을 읽어 원고 갈래 앞에 선다
        단계("회사재료", "레터 회사 절의 표 재료(회사재료. 주주 · 자회사 · 큰 고객 · 파는 길 · 연구개발 · 직원 · 배당 · 네트워크 없음)", raw전체=True,
             명령=lambda 판: ["회사재료.py", ".", "--가정", 판.가정], 입력=lambda 판: _가(판), 산출=lambda 판: ["_raw/회사재료.json"]),
        # 1.4.0 카드 8바. 산업 절의 공시 재료(A2 도 부른다). 원고 요건의 재료 도착표와 게이트의 규제 · 세계 시장 검사가 읽는다
        단계("산업재료", "레터 업황과 경쟁 절의 공시 재료(산업재료. 산업의 특성 · 경기 변동 · 경쟁 · 관련 법령 · 시장의 특성 · 네트워크 없음)", raw전체=True,
             명령=lambda 판: ["산업재료.py", ".", "--가정", 판.가정], 입력=lambda 판: _가(판), 산출=lambda 판: ["_raw/산업재료.json"]),
        # 가정을 고쳐 쓰는 단계의 공식 차례: 판단모형 적용 → 다시맞춤 → 넣기 → (엔진 · 짓기 · 붓기) → 마감. 마감 뒤에는 가정을 쓰는 단계가 없다
        # 판단모형은 돌기 앞에 평가기준일 종가(13번 99 기준일 열)를 시세 파일 값으로 다시 붓는다(`_종가앞`)
        # 엔진과 짓기 사이의 단계(주가 · 지수 · 배수띠 · 신호 · 격자 · 결합 · 거친바퀴 · 신호뒤 · 모순앞 · 판단장부)는 가정을 쓰지 않는다. 붓기 · 마감이 그 산출을 읽는다
        # 판단모형은 다시맞춤 앞에서 엔진을 돌려 장부를 적는다. 판단장부가 최종 가정으로 장부를 다시 재야 레터 · 듀엣 · 워크북의 「정한 것」 이 엔진 결과와 같다
        단계("판단모형", "판단 모형 규칙 카드 적용(판단모형 --적용 — 덮어쓰기 · 사람 값 칸은 두고, 구조 선언이 같게 두라는 짝 칸에도 같은 값)",
             명령=lambda 판: ["판단모형.py", 판.가정, "--적용"], raw전체=True, 입력=lambda 판: _가(판) + _종가입력(판),
             산출=lambda 판: ["_raw/판단모형장부.json"], 앞=_종가앞),
        단계("다시맞춤", "목표 영업이익률 · 잔여 기간 맞춤 다시 셈(사전컴파일 --다시맞춤 — 판단모형이 원가 칸을 바꾼 뒤)",
             명령=lambda 판: ["사전컴파일.py", 판.가정, "--다시맞춤"], 해당=_다시맞춤해당, 입력=lambda 판: _가(판)),
        단계("넣기", "레터 원고 넣기(원고 묶음 → 가정 글 칸 · 마감 앞) — 원고 요건 대조는 「원고요건」 단계",
             명령=_넣기명령, 다시필요=_넣기다시, 해당=_넣기해당,
             입력=lambda 판: _가(판) + [("_raw/레터원고", "파일", False)]),
        단계("엔진", "계산 엔진(dcf엔진) — 가정 값만 읽는다",
             명령=lambda 판: ["dcf엔진.py", 판.가정, "_raw/엔진_결과.json"], 입력=lambda 판: _가(판, "값"),
             산출=lambda 판: ["_raw/엔진_결과.json"], 뒤=_엔진뒤),
        단계("주가", "레터 주가 파일(레터_주가.csv — 국내 · 미국 일봉 · 1.1.11)", 기본=False, 내부=_주가내부, 해당=_종목필요,
             입력=lambda 판: [], 산출=lambda 판: ["레터_주가.csv"]),
        단계("지수", "대표 지수 일봉(레터_지수.csv — 날짜 둘 회차의 시장 변동 · 1.1.3)", 내부=_지수내부, 해당=_지수해당, 허용=(0, 1),
             입력=lambda 판: _가(판, "값"), 산출=lambda 판: ["레터_지수.csv"]),
        단계("배수띠", "회사 과거 연말 배수(월봉 결산월 종가 × 공시 이익 · 지난 10해 → _raw/자기배수.json — 역산 절 교차 확인)",
             내부=_배수띠내부, 해당=_배수띠해당, 허용=(0, 1),
             입력=lambda 판: _가(판, "값") + [("_raw/dart_앵커시계열.json", "파일", False), ("_raw/companyfacts.json", "파일", False)],
             산출=lambda 판: ["_raw/자기배수.json"]),
        # 신호 · 통계 도구는 두 단계로 돈다. 격자 · 결합 · 거친바퀴가 신호 산출(통계범위 · 안정성장)을 읽고,
        # 신호 도구 가운데 `_신호뒤도구` 는 그 셋의 산출을 읽는다(읽는 산출을 만드는 단계가 먼저 돈다)
        단계("신호", "신호 · 통계 도구 앞 · 뒤 · 끝(신호돌리기 — 엔진 뒤 · 짓기 앞. 격자 · 결합 · 거친바퀴와 그 산출을 읽는 도구는 따로 선 단계)",
             허용=(0, 1), raw전체=True,
             명령=_신호명령,      # 기저율 · 지속성은 판단모형 앞 산출이 최종 가정 값과 같을 때만 건너뛴다(`_판단앞신호낡음`)
             입력=lambda 판: _가(판, "값") + _종가입력(판) + [("레터_지수.csv", "파일", False)],
             산출=lambda 판: ["_raw/신호돌리기.json"]),
        단계("격자", "민감도 격자(레터 재료)", raw전체=True, 별명=("재료",),
             명령=lambda 판: ["민감도격자.py", 판.가정], 입력=lambda 판: _가(판), 산출=lambda 판: ["_raw/민감도격자.json"]),
        단계("결합", "결합 민감도(레터 재료)", 허용=(0, 1), raw전체=True, 별명=("재료",),
             명령=lambda 판: ["결합민감도.py", 판.가정], 입력=lambda 판: _가(판), 산출=lambda 판: ["_raw/결합민감도.json"]),
        단계("거친바퀴", "거친 바퀴(민감도 순위 — 동인 지도에 되적는다)", 허용=(0, 1), raw전체=True,
             명령=lambda 판: ["거친바퀴.py", 판.가정, "--json", "_raw/거친바퀴.json"], 입력=lambda 판: _가(판),
             산출=lambda 판: ["_raw/거친바퀴.json"], 부산출=lambda 판: ["_raw/동인지도.json"]),
        단계("신호뒤", "거친 바퀴 · 격자 · 결합 산출을 읽는 신호 도구(신호돌리기 --만 %s)" % " · ".join(_신호뒤도구), 허용=(0, 1), raw전체=True,
             명령=lambda 판: ["신호돌리기.py", 판.가정, "--만", ",".join(_신호뒤도구), "--낼", "_raw/신호돌리기_뒤.json"],
             입력=lambda 판: _가(판, "값"), 산출=lambda 판: ["_raw/신호돌리기_뒤.json"]),
        단계("모순앞", "모순 장부(신호 · 결합 뒤 · 짓기 앞 — 마감 · 자체검사가 지금 장부를 읽게)", 허용=(0, 1), raw전체=True,
             명령=lambda 판: ["모순장부.py", 판.가정], 입력=lambda 판: _가(판), 산출=lambda 판: ["_raw/모순장부.json"]),
        단계("판단장부", "판단모형 장부 다시 재기(판단모형 --장부만. 가정을 쓰지 않는다. 다시맞춤 · 넣기 뒤 최종 가정과 신호 · 모순앞 산출로 "
             "장부의 입력 · 결과 · 문구를 다시 적는다. 마감 · 넘긴몫 · 레터 · 듀엣이 이 장부를 읽는다)", raw전체=True,
             명령=lambda 판: ["판단모형.py", 판.가정, "--장부만"], 입력=lambda 판: _가(판),
             산출=lambda 판: ["_raw/판단모형장부.json"]),
        단계("점검격자", "모델 점검 재료: 짓기 · 붓기를 내부 작업 파일(_raw/점검격자/, 재계산 없음 · 엑셀 잠금 없음 · 이용자에게 안 냄)로",
             내부=_격자내부, 허용=(0, 1), 별명=("격자짓기",),
             입력=lambda 판: _가(판, "전체") + [(os.path.join(판.도구, f), "파일", True) for f in ("스캐폴드짓기.py", "붓기.py", "좌표.py")]
             + [("DCF_워크북_좌표지도.json", "파일", False)],
             산출=lambda 판: [격자책], 부산출=lambda 판: [격자곳 + "/DCF_워크북_스캐폴드.xlsx",
                                                                           격자곳 + "/DCF_워크북_좌표지도.json", 격자책 + ".좌표지도.json"]),
        단계("자체검사", "자체 검사", 허용=(0, 1), raw전체=True,
             명령=lambda 판: ["자체검사.py", 판.가정, "--출력", "_raw/자체검사.txt"], 입력=lambda 판: _가(판),
             산출=lambda 판: ["_raw/자체검사.txt"]),
        단계("대조", "엔진 = 워크북 대조(formulas 한 번 읽기 · 내부 워크북 _raw/점검격자/부음.xlsx · 엑셀 · LibreOffice 없음)", 허용=(0, 1), raw전체=True,
             명령=lambda 판: ["대조.py", 격자책, 판.가정, "--재계산", "formulas", "--출력", "_raw/대조.txt"],
             입력=lambda 판: _가(판) + [(격자책, "파일", True)], 산출=lambda 판: ["_raw/대조.txt"]),
        단계("점검", "모델 점검(15번 154 점검을 엑셀 없이 · 격자 오류 칸 0 · 대조 기록으로 I-53). 기록 _raw/모델점검.json", 허용=(0, 1), raw전체=True,
             별명=("모델점검",), 명령=lambda 판: ["모델점검.py", 판.가정, "--격자", 격자책, "--출력", 점검기록, "--대조", "_raw/대조.txt"],
             입력=_점검입력, 산출=lambda 판: [점검기록], 앞=_점검앞),
        단계("모순장부", "모순 장부(대조 뒤 다시)", 허용=(0, 1), raw전체=True,
             명령=lambda 판: ["모순장부.py", 판.가정], 입력=lambda 판: _가(판), 산출=lambda 판: ["_raw/모순장부.json"]),
        단계("넘긴몫", "넘긴 몫 장부(미결이 있으면 발견 — 게이트 ⑤ 가 다시 본다)", 허용=(0, 1), raw전체=True,
             명령=lambda 판: ["넘긴몫.py", 판.가정], 입력=lambda 판: _가(판), 산출=lambda 판: ["_raw/넘긴몫.json"]),
        단계("괴리점검", "주가와 평가값의 괴리 점검(주가점검 괴리. 문턱을 넘을 때만 점검표를 돌린다. 오류는 게이트 ⑭ 가 막는다 · 1.3.3)", 허용=(0, 1), raw전체=True,
             명령=lambda 판: ["주가점검.py", "괴리", 판.가정], 입력=lambda 판: _가(판), 산출=lambda 판: ["_raw/괴리점검.json"]),
        단계("본편재료", "레터 본편 재료(본편재료. 세 해 재무 · 이익률 · 주가 · 다음 발표 · 큰 한계 · 네트워크 없음 · 1.3.6)", raw전체=True,
             명령=lambda 판: ["본편재료.py", 판.가정], 입력=lambda 판: _가(판), 산출=lambda 판: ["_raw/본편재료.json"]),
        단계("역산", "역산(그 가격이 성립하려면) — --종가 를 줄 때만", 기본=False, raw전체=True,
             명령=lambda 판: ["역산.py", 판.가정, "--주가", "%s" % 판.종가, "--날짜", 판.T],
             해당=lambda 판: None if 판.종가 else "--종가 가 없다", 입력=lambda 판: _가(판),
             산출=lambda 판: ["_raw/역산_독자.json"]),
        단계("원고요건", "원고 요건 대조(넣은 원고의 누락이면 멈춘다 · 원고 묶음이 없으면 멈춘다)", 내부=_원고요건내부,
             입력=lambda 판: _가(판) + [("_raw/레터원고", "파일", False)], 산출=lambda 판: ["_raw/원고요건.json"]),
        단계("초안", "레터 초안 · 숫자 장부(모델 점검 기록 · 워크북 없이)", 허용=(0, 1), raw전체=True,
             명령=lambda 판: ["레터.py", 판.가정, "--점검", 점검기록, "-o", "레터_초안.md"],
             입력=lambda 판: _가(판) + [(점검기록, "파일", True)], 앞=_쌓기앞,
             산출=lambda 판: ["레터_초안.md", "레터_초안.장부.json"]),
        단계("교열", "교열 기록 확인(판단 구간 — 교열자 표시 · 원고 묶음 고침 · 남은 목록 · `레터교열.py`). 기록이 없으면 멈춘다", 허용=(0,),
             내부=_교열내부, 입력=lambda 판: [("레터_초안.md", "파일", True)]
             + [("_raw/교열/%s.json" % x, "파일", False) for x in ("고침_1", "남은목록")],
             산출=lambda 판: ["_raw/교열/확인.json"]),
        단계("게이트", "레터 게이트(배포 조건 판정 · 최종 레터)", raw전체=True,
             명령=_게이트명령,
             입력=lambda 판: _가(판) + [("레터_초안.md", "파일", True),
                                       ("레터_초안.장부.json", "파일", True), (점검기록, "파일", True)],
             산출=lambda 판: [판.레터, 판.레터[:-3] + ".html"]),
        단계("레터쪽", "레터 HTML 한 장을 A4 쪽 틀 화면판으로 짓는다(쪽 사이 화면 쪽에 움직이는 그림 · 키트 레터쪽.py · 크롬 · 엣지로 칸 · 화면 검사 · PDF 없음 · 걸림 0 이어야 지난다)",
             명령=lambda 판: ["레터쪽.py", "."], 해당=_쪽해당, 입력=_쪽입력,
             산출=lambda 판: [판.레터[:-3] + ".html", "_raw/레터쪽/검사.json", "_raw/레터쪽/배치.json", "_raw/레터쪽/최종.json"]),
        단계("쌓기평가", "평가 기록을 공용 캐시에 · 쌓기 점검 · 납품 완료 표지(쌓기 넣기 --평가)", 내부=_쌓기평가내부,
             입력=lambda 판: _가(판) + _쌓기목록들(판) + [(판.레터, "파일", True), (판.레터[:-3] + ".게이트.json", "파일", True), ("CLAUDE.md", "파일", False)],
             산출=lambda 판: ["_raw/납품완료.json"], 부산출=lambda 판: ["_raw/쌓기장부.json", "_raw/자료성격.json"]),
        단계("PDF", "[질문 「예」] 레터 PDF · 부록 PDF(별권). 키트 레터쪽.py --PDF · pymupdf 필수 · 인쇄판과 쪽 수 · 글 맞대기",
             내부=_PDF내부, 해당=_쪽해당, 기본=False, 입력=_쪽입력, 산출=_PDF산출),
        # 워킹파일 길(레터 뒤 질문에 「예」 일 때만 · `--단계 워킹파일`). 짓기 · 붓기 · 마감(엑셀 재계산) · 대조(마감본) · 게이트 ⑥ 재판정
        단계("짓기", "[워킹파일] 스캐폴드 짓기(생성기). 가정의 기간 · 구조로", 엑셀=True, 기본=False, 별명=("워킹파일",),
             명령=lambda 판: ["스캐폴드짓기.py", 판.가정, "짓기"], 입력=lambda 판: _가(판, "값"),
             산출=lambda 판: ["짓기/DCF_워크북_스캐폴드.xlsx", "짓기/DCF_워크북_좌표지도.json"]),
        단계("붓기", "[워킹파일] 가정을 스캐폴드에 붓기", 엑셀=True, 허용=(0, 1), 기본=False, 별명=("워킹파일",),
             명령=lambda 판: ["붓기.py", "짓기/DCF_워크북_스캐폴드.xlsx", 판.가정, "짓기/부음.xlsx"]
             + (["--경보무시"] if 판.옵션.get("붓기경보무시") else []),
             입력=lambda 판: _가(판, "값검토") + [("짓기/DCF_워크북_스캐폴드.xlsx", "파일", True), ("짓기/DCF_워크북_좌표지도.json", "파일", True)],
             산출=lambda 판: ["짓기/부음.xlsx"], 부산출=lambda 판: ["짓기/부음.xlsx.좌표지도.json"]),
        단계("마감", "[워킹파일] 워크북 마감(재계산 · 판정 · 도구 기입 · 서식 · I-155 모델 점검과 같은 판정). 평가 모델 파일을 낸다", 엑셀=True,
             허용=(0, 1), 별명=("재계산", "워킹파일"), 기본=False,
             명령=lambda 판: ["워크북마감.py", "짓기/부음.xlsx", 판.가정, "--낼", W(판), "--출력", "짓기/워크북마감.txt", "--점검", 점검기록],
             # 가정은 「전체」 로 잰다. 마감 기록은 가정 전체 해시를 적고 게이트가 그 해시로 맞댄다(글 칸만 바뀌어도 다시 마감한다)
             입력=lambda 판: _가(판, "전체") + [("짓기/부음.xlsx", "파일", True), (점검기록, "파일", True)],
             산출=lambda 판: [W(판), "짓기/워크북마감.json", "짓기/워크북마감.txt"], 부산출=lambda 판: [W(판) + ".좌표지도.json"],
             앞=_마감앞, 뒤=_마감뒤),
        단계("워킹대조", "[워킹파일] 마감본과 엔진 대조", 엑셀=True, 허용=(0,), raw전체=True, 기본=False, 별명=("워킹파일",),
             명령=lambda 판: ["대조.py", W(판), 판.가정, "--경보무시", "--출력", 워킹곳 + "/대조.txt"],
             입력=lambda 판: _가(판) + [(W(판), "파일", True)], 산출=lambda 판: [워킹곳 + "/대조.txt"], 앞=lambda 판, 쓰기=None: os.makedirs(판.상(워킹곳), exist_ok=True)),
        단계("워킹게이트", "[워킹파일] 레터 게이트 ⑥ 재판정(모델 점검 · 워크북 마감 기록의 가정 해시와 판정). 내부 기록만 쓴다",
             raw전체=True, 기본=False, 별명=("워킹파일",), 명령=_워킹게이트명령,
             입력=lambda 판: _가(판) + [("레터_초안.md", "파일", True), ("레터_초안.장부.json", "파일", True),
                                       (점검기록, "파일", True), ("짓기/워크북마감.json", "파일", True), (W(판), "파일", True)],
             산출=lambda 판: [워킹곳 + "/" + os.path.basename(판.레터)]),
        단계("꾸러미", "분기 데이터 꾸러미 내보내기(미구현 — 종료 코드 3)", 기본=False, 내부=_꾸러미내부),
    ]


def 판단산출(판):
    """어느 단계도 산출로 쓰면 안 되는 판단 파일(보호로 선언한 자리는 예외)."""
    낸 = ["_raw/레터원고"]
    if 판.가정:
        낸.append(판.가정)
    return 낸


def 산출점검(단계들, 판):
    """단계 선언이 판단 파일을 산출로 적지 않았나 → 걸린 것[]."""
    금 = [os.path.normcase(os.path.normpath(판.상(p))) for p in 판단산출(판)]
    걸림 = []
    for s in 단계들:
        try:
            쓰는 = s.산출(판) + s.부산출(판)
        except Exception:                                              # noqa: BLE001 — 맥락이 모자라 선언을 못 푸는 단계는 넘긴다
            continue
        for p in 쓰는:
            q = os.path.normcase(os.path.normpath(판.상(p)))
            if any(q == g or q.startswith(g + os.sep) for g in 금):
                걸림.append("%s — %s" % (s.이름, p))
    return 걸림


def 고르기(단계들, 이름들=None, 부터=None, 까지=None):
    """이름(별명 포함) → 사슬 차례의 단계 목록. 모르는 이름은 입력문제."""
    색 = {}
    for s in 단계들:
        색.setdefault(s.이름, []).append(s)
        for b in s.별명:
            색.setdefault(b, []).append(s)
    def 찾(n):
        if n not in 색:
            raise 입력문제("모르는 단계: %s (있는 단계: %s)" % (n, " · ".join(s.이름 for s in 단계들)))
        return 색[n]
    if 이름들:
        고른 = set()
        for n in 이름들:
            고른.update(id(s) for s in 찾(n))
        return [s for s in 단계들 if id(s) in 고른]
    차례 = [s for s in 단계들 if s.기본]
    for n in (부터, 까지):
        if n and not any(x in 차례 for x in 찾(n)):
            raise 입력문제("--부터 · --까지 는 기본 사슬의 단계만 받는다: %s" % n)
    i = min(차례.index(x) for x in 찾(부터) if x in 차례) if 부터 else 0
    j = max(차례.index(x) for x in 찾(까지) if x in 차례) if 까지 else len(차례) - 1
    if i > j:
        raise 입력문제("--부터 %s 가 --까지 %s 보다 뒤다" % (부터, 까지))
    return 차례[i:j + 1]


# ══════════════════════════════════════════════════════════ 진행판

def 판경로(판):
    return os.path.join(판.폴더, 판이름)


def 판읽기(판):
    d = _읽기(판경로(판))
    if not isinstance(d, dict):
        d = {"형식": 형식, "만든때": _지금()}
    d.setdefault("단계", {})
    d.setdefault("이력", [])
    d.setdefault("판단구간", [])
    return d


def _모드(판):
    """가정 메타.모드(`판단모형.모드읽기`. 비면 그 기본). 가정이 없거나 읽지 못하면 None."""
    g = _읽기(판.상(판.가정)) if 판.가정 else None
    if not isinstance(g, dict):
        return None
    try:
        import 판단모형 as _판                                     # noqa: PLC0415
        return _판.모드읽기(g)
    except Exception:                                              # noqa: BLE001
        return None


def 판고치기(판, 고침):
    """진행판을 잠그고 다시 읽어 고친 뒤 쓴다(바깥의 `기록` 과 함께 돌아도 서로 덮지 않는다)."""
    with 잠금(os.path.join(판.폴더, 작업곳, "진행판.lock"), 대기초=120, 누구="진행판"):
        d = 판읽기(판)
        고침(d)
        d["형식"] = 형식
        d["고친때"] = _지금()
        d["회사"] = {"표기": 판.표기, "국가": 판.국가, "평가기준일": 판.T, "재무기준일": 판.F, "결산월": 판.결산월,
                   "가정": 판.가정, "종목": 판.종목, "모드": _모드(판)}      # 1.3.1. 회차 결과 기록에 모드(통과율을 모드별로 센다)
        d["이력"] = d["이력"][-이력상한:]
        _쓰기(판경로(판), d)
        return d


# ══════════════════════════════════════════════════════════ 돌기

def 바깥돌기(판, 명령, 로그=None, 담기=False, 상한초=None):
    """명령을 회사 폴더에서 돌린다 → {rc, 글}. 로그가 있으면 출력 전문을 거기에."""
    환 = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1")
    if 판.옵션.get("생성기"):
        환["DCF_GENERATOR"] = os.path.abspath(판.옵션["생성기"])
    상한 = 상한초 or float(판.옵션.get("상한초") or 3600)
    try:
        r = subprocess.run(명령, cwd=판.폴더, capture_output=True, text=True, encoding="utf-8", errors="replace", env=환, timeout=상한)
        rc, 글 = r.returncode, (r.stdout or "") + (r.stderr or "")
    except subprocess.TimeoutExpired as e:
        앞글 = e.stdout or ""
        if isinstance(앞글, bytes):
            앞글 = 앞글.decode("utf-8", "replace")
        rc, 글 = "시간초과", 앞글 + "\n시간초과 — %.0f초" % 상한
    if 로그:
        with io.open(로그, "a", encoding="utf-8") as f:
            f.write(글)
    return {"rc": rc, "글": 글}


배포지문도구 = ("판단모형.py", "넘긴몫.py", "레터.py", "레터게이트.py", "워크북마감.py", "듀엣투자자.py")      # --배포지문 을 받는 도구(모형 닫힘 · 정한 것 표)


def 도구돌기(판, 인자, 로그=None, 담기=False):
    도 = os.path.join(판.도구, 인자[0])
    if 판.옵션.get("배포지문") and 인자[0] in 배포지문도구 and "--배포지문" not in 인자:
        인자 = list(인자) + ["--배포지문", 판.옵션["배포지문"]]
    return 바깥돌기(판, [sys.executable, "-X", "utf8", 도] + list(인자[1:]), 로그=로그, 담기=담기)


def _raw목록(판):
    """_raw 맨 위 파일 → {상대 경로: (크기, 시각)}."""
    d = 판.상("_raw")
    낸 = {}
    if os.path.isdir(d):
        for f in os.listdir(d):
            p = os.path.join(d, f)
            if os.path.isfile(p) and not f.endswith(".쓰는중"):
                st = os.stat(p)
                낸["_raw/" + f] = (st.st_size, st.st_mtime_ns)
    return 낸


def _norm(p):
    return p.replace("\\", "/").lstrip("./")


def 입력해시(판, s, 단계들, 기록판, 명령, 덤뺄=()):
    """→ (해시, {경로: 해시}, raw 파일 수, 빠진 필수[]). 덤뺄 — 방금 돈 단계가 새로 쓴 부산출(기록 전이라 기록판에 아직 없다)."""
    줄, 쪽, 빠짐 = [], {}, []
    for p, 모드, 필수 in s.입력(판):
        if not 판.있나(p):
            if 필수:
                빠짐.append(p)
            쪽[_norm(p)] = None
            continue
        h = 가정해시(판.상(p), 모드) if 모드 in ("값", "값검토", "전체") else 파일해시(판.상(p))
        쪽[_norm(p)] = h
    nraw = 0
    if s.raw전체:
        뺄 = set()
        i = [x.이름 for x in 단계들].index(s.이름)
        for x in 단계들[i:]:
            try:
                뺄.update(_norm(p) for p in x.산출(판) + x.부산출(판))
            except Exception:                                          # noqa: BLE001
                pass
            뺄.update(_norm(p) for p in ((기록판.get("단계") or {}).get(x.이름) or {}).get("자동산출") or [])
        뺄.update(_norm(p) for p, _m, _f in s.입력(판))
        뺄.update(_norm(p) for p in 덤뺄)
        raw줄 = []
        for p in sorted(_raw목록(판)):
            if p in 뺄:
                continue
            raw줄.append("%s=%s" % (p, 파일해시(판.상(p))))
        nraw = len(raw줄)
        쪽["_raw/*"] = _sha("\n".join(raw줄).encode("utf-8"))
    도구파일 = os.path.join(판.도구, 명령[0]) if 명령 else None
    줄.append("도구=%s" % (파일해시(도구파일) if 도구파일 else "내부:%s" % s.이름))
    줄.append("명령=%s" % json.dumps(명령 or [], ensure_ascii=False))
    줄.append("판=%s" % json.dumps(판.키트판(), sort_keys=True, ensure_ascii=False))
    import 헤드리스 as _헤                                            # noqa: PLC0415 — #14. 켰다 끄면 다시 돈다(끔이면 줄 없음, 옛 해시 그대로)
    if (_헤.환경("DCF_참고신호") or "").strip().lower() in _헤._참글:
        줄.append("참고신호=켬")
    for k in sorted(쪽):
        줄.append("%s=%s" % (k, 쪽[k]))
    return _sha("\n".join(줄).encode("utf-8")), 쪽, nraw, 빠짐


def 산출해시(판, s):
    return {_norm(p): 파일해시(판.상(p)) for p in s.산출(판)}


# ══════════════════════════════════════════════════════════ 생성기 판

생성기표지 = "_본체판.json"          # 생성기를 본체에서 갈아 끼운 도구가 남기는 표지 — {"본체": 경로, "지문": 코드 지문, "적은때"}
_생성기뺄곳 = ("산출", "__pycache__")


def 생성기지문(곳):
    """생성기 폴더의 코드 지문 — 산출 · 캐시 · 표지를 뺀 모든 파일(상대 경로 + 내용)의 sha1 앞 16자. 폴더가 없으면 None."""
    if not 곳 or not os.path.isdir(곳):
        return None
    h = hashlib.sha1()
    for 뿌, 폴더들, 파일들 in os.walk(곳):
        폴더들[:] = sorted(d for d in 폴더들 if d not in _생성기뺄곳)
        for f in sorted(파일들):
            if f == 생성기표지 or f.endswith(".pyc"):
                continue
            p = os.path.join(뿌, f)
            h.update(os.path.relpath(p, 곳).replace("\\", "/").encode("utf-8") + b"\x00")
            with open(p, "rb") as g:
                h.update(hashlib.sha1(g.read()).digest())
    return h.hexdigest()[:16]


def 생성기곳(판):
    """짓기가 쓸 생성기 폴더 — 스캐폴드짓기와 같은 차례(--생성기 · 환경 변수 · 키트 안 · 키트 곁). 못 찾으면 None."""
    후보 = [판.옵션.get("생성기"), os.environ.get("DCF_생성기"), os.environ.get("DCF_GENERATOR"),
          os.path.join(판.폴더, "생성기"), os.path.join(os.path.dirname(판.폴더), "생성기")]
    for c in 후보:
        if c and os.path.isfile(os.path.join(c, "키트에넣기.py")):
            return os.path.abspath(c)
    return None


def 생성기점검(판):
    """짓기 앞 — 생성기 판을 본다 → 경보 글 목록(막지 않는다 · 짓기가 구조 지문으로 다시 막는다).

    ① 표지(`_본체판.json`)가 있으면 지금 코드 지문을 본체의 지금 지문(본체 폴더가 있을 때)이나 적힌 지문과 견준다 — 다르면 판이 다르다.
    ② 생성기와 키트가 이 가정에서 낸 구조 지문을 견준다 — 다르면 짓기가 「두 쪽의 셈이 갈렸습니다」(rc 1)로 멈춘다."""
    곳 = 생성기곳(판)
    if not 곳:
        return []
    경 = []
    표 = _읽기(os.path.join(곳, 생성기표지)) or {}
    지금 = 생성기지문(곳)
    본체 = 표.get("본체")
    if 본체 and os.path.isfile(os.path.join(본체, "키트에넣기.py")) and os.path.abspath(본체) != 곳:
        본지문 = 생성기지문(본체)
        if 본지문 != 지금:
            경.append("생성기 판이 본체와 다르다 — %s(%s) ≠ 본체 %s(%s) · 본체에서 다시 갈아 끼우거나 --생성기 로 본체를 준다"
                     % (곳, 지금, 본체, 본지문))
    elif 표.get("지문") and 표["지문"] != 지금:
        경.append("생성기가 본체에서 갈아 끼운 뒤 고쳐졌다 — %s(%s ≠ 적힌 %s)" % (곳, 지금, 표["지문"]))
    if 판.가정자료:
        경 += _구조지문견주기(판, 곳)
    return 경


def _구조지문견주기(판, 곳):
    """생성기의 `좌표지도.가정구조지문` 과 키트의 `좌표.가정구조지문` 을 같은 가정 · 같은 좌표 지도 자료로 견준다 → 경보 목록."""
    지도p = os.path.join(판.폴더, "DCF_워크북_좌표지도.json")
    if not os.path.isfile(지도p) or not os.path.isfile(os.path.join(곳, "좌표지도.py")):
        return []
    sys.path.insert(0, 판.도구)
    try:
        import 좌표 as _좌                                              # noqa: PLC0415
        import 스캐폴드짓기 as _짓                                       # noqa: PLC0415
        온 = _짓._새꼴(판.가정자료)
        if 온 is None:
            return []
        키트쪽 = _좌.가정구조지문(온, _읽기(지도p) or {})
    except Exception as e:                                             # noqa: BLE001 — 점검은 막지 않는다
        return ["생성기 구조 지문 점검을 못 했다(키트 쪽) — %s: %s" % (type(e).__name__, str(e)[:120])]
    finally:
        try:
            sys.path.remove(판.도구)
        except ValueError:
            pass
    with tempfile.TemporaryDirectory() as d:
        gp = os.path.join(d, "가정.json")
        with io.open(gp, "w", encoding="utf-8") as f:
            json.dump(온, f, ensure_ascii=False)
        코드 = ("import json,sys; sys.path.insert(0, sys.argv[1]); import 좌표지도; "
              "print(좌표지도.가정구조지문(json.load(open(sys.argv[2], encoding='utf-8')), json.load(open(sys.argv[3], encoding='utf-8'))))")
        환 = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1")
        if not 환.get("기간축곳") and os.path.isfile(os.path.join(판.도구, "기간축.py")):
            환["기간축곳"] = os.path.abspath(os.path.join(판.도구, "기간축.py"))   # 생성기가 이 키트의 기간축으로 열을 짓게
        try:
            r = subprocess.run([sys.executable, "-X", "utf8", "-c", 코드, 곳, gp, 지도p], cwd=곳, capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=120, env=환)
        except subprocess.TimeoutExpired:
            return ["생성기 구조 지문 점검이 120초 안에 끝나지 않았다"]
    낸 = (r.stdout or "").strip().splitlines()
    if r.returncode != 0 or not 낸:
        return ["생성기가 구조 지문을 내지 못했다(옛 판일 수 있다) — %s" % 끝줄((r.stderr or r.stdout or "").strip())[:160]]
    if 낸[-1].strip() != 키트쪽:
        return ["생성기와 키트의 구조 지문 셈이 갈린다 — 생성기 %s ≠ 키트 %s · 이대로 짓기는 rc 1 로 멈춘다(생성기 판이 키트와 다르다)"
                % (낸[-1].strip(), 키트쪽)]
    return []


def 실행(판, 단계들, 고른, 다시=(), 새로=False, 엄격=False, 보기=False, 잠금곳=None, 잠금대기=3600.0, 알림=print):
    """고른 단계를 사슬 차례로 돈다 → 종료 코드(멈춘 단계의 코드 · 다 돌았으면 0)."""
    다시 = set(다시 or ())
    if any(s.이름 in ("짓기", "점검격자") for s in 고른) and not 판.옵션.get("생성기점검끔"):
        판.경보 += [w for w in 생성기점검(판) if w not in 판.경보]
    for w in 판.경보:
        알림("경보 — " + w)
    걸림 = 산출점검(단계들, 판)
    if 걸림:
        알림("입력 오류 — 판단 파일을 산출로 적은 단계 선언: " + " · ".join(걸림))
        return 입력오류
    로그곳 = os.path.join(판.폴더, 작업곳, "로그")
    if 보기:                                                          # 보기는 회사 폴더에 아무것도 쓰지 않는다
        return _실행(판, 단계들, 고른, 다시, 새로, 엄격, 보기, 잠금곳, 잠금대기, 알림, 로그곳)
    os.makedirs(로그곳, exist_ok=True)
    try:
        폴더잠금 = 잠금(os.path.join(판.폴더, 작업곳, "실행.lock"), 대기초=0, 누구="회차실행 %s" % 판.표기)
        폴더잠금.__enter__()
    except 잠금시간초과 as e:
        알림("입력 오류 — 이 회사 폴더에서 다른 회차실행이 돈다(%s)" % e)
        return 입력오류
    try:
        남 = 남의표식(판, 고른)                                       # 1.1.15 — 폴더 잠금을 잡은 뒤라 같은 폴더의 다른 회차실행은 없다
        if 남 and not 판.옵션.get("표식인수"):
            알림("입력 오류 — 돌 단계의 산출에 다른 회차의 표식이 있다(%s). 도구는 그 파일을 피해 다른 이름으로 쓰고 사슬은 옛 파일을 읽게 된다. "
                 "다른 폴더에서 복사해 온 회차면 `--표식인수` 로 이 회차의 산출로 받고, 아니면 그 파일을 `_기록/` 로 옮긴 뒤 돈다"
                 % " · ".join("%s(회차 %s)" % (p, r) for p, r in 남[:6]))
            return 입력오류
        if 남:
            표식인수(판, 남)
            알림("표식 인수 — %d개를 이 회차(%s)의 산출로 받았다: %s" % (len(남), 이회차(판), " · ".join(p for p, _r in 남[:6])))
        return _실행(판, 단계들, 고른, 다시, 새로, 엄격, 보기, 잠금곳, 잠금대기, 알림, 로그곳)
    finally:
        폴더잠금.__exit__()


def 이회차(판):
    """하위 도구가 보는 회차 이름 — 도구는 회차 폴더에서 돌므로 `DCF_회차`(`DCF_ROUND`)가 없으면 회차 폴더 이름(`산출물.회차`)."""
    import 산출물                                              # noqa: PLC0415
    v = (os.environ.get("DCF_회차") or os.environ.get("DCF_ROUND") or "").strip()
    return 산출물._안전한이름(v or os.path.basename(os.path.abspath(판.폴더)) or "기본")


def 남의표식(판, 고른):
    """1.1.15 — 고른 단계의 산출 · 부산출 가운데 다른 회차의 표식(`<파일>.표식.json` — `산출물` 규약)이 붙은 파일 → [(상대 경로, 표식의 회차)].
    다른 폴더에서 복사해 온 회차에서 생긴다."""
    import 산출물                                              # noqa: PLC0415
    나 = 이회차(판)
    낸, 본 = [], set()
    for s in 고른:
        for p in list(s.산출(판)) + list(s.부산출(판)):
            k = _norm(p)
            if k in 본 or not 판.있나(p):
                continue
            본.add(k)
            m = 산출물._표식읽기(판.상(p))
            if isinstance(m, dict) and m.get("회차") and m.get("회차") != 나:
                낸.append((p, m.get("회차")))
    return 낸


def 표식인수(판, 남):
    """다른 회차 표식을 이 회차 것으로 고쳐 쓴다(쓴 시각은 지금 — 이어 도는 도구 프로세스가 시작하기 전이라 그 도구의 것으로 읽힌다)."""
    import 산출물                                              # noqa: PLC0415
    for p, _r in 남:
        m = dict(산출물.나의표식(), 회차=이회차(판), 폴더=판.폴더, 인수=_r)
        with io.open(판.상(p) + 산출물.표식꼬리, "w", encoding="utf-8") as f:
            f.write(json.dumps(m, ensure_ascii=False))


def _실행(판, 단계들, 고른, 다시, 새로, 엄격, 보기, 잠금곳, 잠금대기, 알림, 로그곳):
    발견수 = 0
    첫문제 = []                                                       # 보기 — 문제를 적고 끝까지 훑은 뒤 첫 코드를 돌려준다

    def 멈(s, rc, 글):
        if 보기:
            알림("%-10s 문제 rc=%s — %s" % (s.이름, rc, 글))
            첫문제.append(rc)
            return None
        return _멈춤(판, s, rc, 글, 알림)

    for s in 고른:
        기록판 = 판읽기(판)
        rec = (기록판.get("단계") or {}).get(s.이름)
        시작 = time.time()
        해당 = ("헤드리스 측정 모드 — 쌓기 · 레터 · 도표 · 파생 보고서 단계는 돌리지 않는다"
              if 판.옵션.get("헤드리스") and s.이름 in 헤드리스건너뜀 else s.해당(판))
        if 해당:
            알림("%-10s 해당없음 — %s" % (s.이름, 해당))
            if not 보기:
                _기록(판, s, {"상태": "해당없음", "rc": 0, "끝줄": 해당, "시작": _지금(), "끝": _지금(), "초": 0.0})
            continue
        if s._명령 is None and s._내부 is None:
            알림("%-10s 해당없음 — 명령이 없다" % s.이름)
            continue
        try:
            명령 = s.명령(판)
        except Exception as e:                                         # noqa: BLE001
            명령, 문제 = None, "명령을 짓지 못했다: %s" % e
        else:
            문제 = None
            if 명령 and any(a is None for a in 명령):
                문제 = "명령에 빈 자리가 있다(가정 · 날짜 · 관할) — %s" % 명령
            elif 명령 and not os.path.isfile(os.path.join(판.도구, 명령[0])):
                문제 = "도구가 없다 — %s/%s" % (os.path.basename(판.도구), 명령[0])
            elif s.다시필요(판) and s.이름 not in 다시:
                문제 = "%s — 알고 덮으려면 --다시 %s" % (s.다시필요(판), s.이름)
        if 문제:
            r = 멈(s, 입력오류, 문제)
            if r is None:
                continue
            return r
        h, 쪽, nraw, 빠짐 = 입력해시(판, s, 단계들, 기록판, 명령)
        if 빠짐:
            r = 멈(s, 입력오류, "입력이 없다 — %s" % " · ".join(빠짐))
            if r is None:
                continue
            return r
        # 덮기 금지 — 판단 산출
        if s.이름 not in 다시:
            막 = []
            for p in s.보호(판):
                if not 판.있나(p):
                    continue
                표지 = s.보호표지(판, p)
                지난 = ((rec or {}).get("산출") or {}).get(_norm(p))
                if 표지:
                    막.append("%s(%s)" % (p, 표지))
                elif 지난 is None:
                    막.append("%s(이 실행기가 지은 기록이 없다)" % p)
                elif 지난 != 파일해시(판.상(p)):
                    막.append("%s(지은 뒤 고쳐졌다)" % p)
            if 막:
                글 = "판단 산출이 있다 — 덮지 않는다: %s · 덮으려면 --다시 %s" % (" · ".join(막), s.이름)
                알림("%-10s 보호 — %s" % (s.이름, 글))
                if not 보기:
                    _기록(판, s, {"상태": "보호", "rc": 0, "끝줄": 글[:220], "시작": _지금(), "끝": _지금(), "초": 0.0,
                                "입력해시": h, "보호산출": 산출해시(판, s)})
                continue
        # 건너뛰기 — 같은 입력으로 끝났고 산출이 남아 있다
        if (not 새로 and s.이름 not in 다시 and rec and rec.get("상태") in 끝난상태
                and not (엄격 and rec.get("rc") != 0)
                and h in (rec.get("입력해시"), rec.get("끝입력해시"))
                and all(판.있나(p) for p in s.산출(판))):
            알림("%-10s 건너뜀 — 같은 입력(%s · %s)" % (s.이름, h[:10], rec.get("끝")))
            continue
        if 보기:
            알림("%-10s 돈다 — %s%s" % (s.이름, " ".join(명령) if 명령 else "(내부)", " [엑셀 잠금]" if s.엑셀 else ""))
            continue
        # 돈다
        로그 = os.path.join(로그곳, "%s.txt" % s.이름)
        io.open(로그, "w", encoding="utf-8").write("# %s · %s · %s\n" % (s.이름, _지금(), " ".join(명령) if 명령 else "(내부)"))
        def 쓰기(t, 로그=로그):
            with io.open(로그, "a", encoding="utf-8") as f:
                f.write(t + "\n")
        시작때 = _지금()
        앞목록 = _raw목록(판)
        기다림 = 0.0
        try:
            잠 = 잠금(엑셀잠금곳(잠금곳), 대기초=잠금대기, 누구="%s · %s" % (판.표기, s.이름)) if s.엑셀 else None
            if 잠:
                기 = time.time()
                잠.__enter__()
                기다림 = time.time() - 기
            try:
                시작 = time.time()
                if s._앞:
                    s._앞(판, 쓰기)
                if s._내부:
                    rc = s._내부(판, 쓰기)
                else:
                    돈 = 도구돌기(판, 명령, 로그=로그)
                    rc = 돈["rc"]
                    if rc == 발견 and 처리안된예외(돈["글"]):     # 1.7 A0. 도구 붕괴(파이썬 종료 1)는 「발견」 이 아니다
                        쓰기("처리하지 못한 예외로 끝났다(파이썬 종료 1) — 「발견」 이 아니라 실패로 센다(rc %d)" % 입력오류)
                        rc = 입력오류
                if s._뒤 and isinstance(rc, int):
                    rc = s._뒤(판, rc, 쓰기)
            finally:
                if 잠:
                    잠.__exit__()
        except 잠금시간초과 as e:
            return _멈춤(판, s, 입력오류, "엑셀 잠금을 잡지 못했다 — %s" % e, 알림)
        except KeyboardInterrupt:
            _멈춤(판, s, 입력오류, "중단(사용자)", 알림)
            raise
        except Exception as e:                                         # noqa: BLE001 — 실행기 안 단계(내부 · 앞 · 뒤)의 오류도 기록하고 멈춘다
            쓰기("%s: %s" % (type(e).__name__, e))
            return _멈춤(판, s, 입력오류, "단계 안에서 오류 — %s: %s" % (type(e).__name__, str(e)[:160]), 알림)
        초 = time.time() - 시작
        뒤목록 = _raw목록(판)
        자동 = sorted(p for p, v in 뒤목록.items() if 앞목록.get(p) != v and _norm(p) not in {_norm(x) for x in s.산출(판)})
        _해시기억.clear()
        h끝, _쪽2, _n2, _b2 = 입력해시(판, s, 단계들, 판읽기(판), 명령, 덤뺄=자동)
        글 = io.open(로그, encoding="utf-8", errors="replace").read()
        허용 = (0,) if 엄격 else s.허용
        상태 = ("통과" if rc == 0 else "발견") if rc in 허용 else ("시간초과" if rc == "시간초과" else ("미구현" if rc == 미구현 else "실패"))
        rec새 = {"상태": 상태, "rc": rc, "시작": 시작때, "끝": _지금(), "초": round(초, 1), "잠금기다림초": round(기다림, 1), "판": 판.키트판(),
                "입력해시": h, "끝입력해시": h끝, "입력": 쪽, "raw파일수": nraw, "산출": 산출해시(판, s),
                "산출해시": _sha(json.dumps(산출해시(판, s), sort_keys=True).encode("utf-8")), "자동산출": 자동,
                "끝줄": 끝줄(글), "로그": os.path.relpath(로그, 판.폴더).replace("\\", "/"), "명령": 명령 or ["(내부)"]}
        _기록(판, s, rec새)
        알림("%-10s %s rc=%s %6.1f초  %s" % (s.이름, 상태, rc, 초, rec새["끝줄"]))
        if rc not in 허용:
            알림("멈춤 — %s (rc %s) · 로그 %s" % (s.이름, rc, rec새["로그"]))
            return rc if isinstance(rc, int) else 발견
        if rc != 0:
            발견수 += 1
    if 첫문제:
        return 첫문제[0]
    if 발견수:
        알림("다 돌았다 — 허용된 발견 %d단계(게이트가 다시 본다)" % 발견수)
    # 레터 뒤 워킹파일 질문(설계 5.1). 이 실행이 게이트를 골랐고 게이트가 지났으며 워킹파일 길을 돌지 않았을 때만
    if not 보기 and any(s.이름 == "게이트" for s in 고른) and not any(s.이름 in ("마감", "워킹게이트") for s in 고른):
        r = (판읽기(판).get("단계") or {}).get("게이트") or {}
        if r.get("상태") == "통과" or (r.get("마지막판정") or {}).get("상태") == "통과":
            질문남기기(판, 알림)
    return 통과


def _기록(판, s, rec):
    def 고침(d):
        지난 = d["단계"].get(s.이름) or {}
        if rec.get("상태") in ("보호", "해당없음") and 지난.get("상태") in 끝난상태:
            지난 = dict(지난, 마지막판정=rec)                          # 끝난 기록은 두고 판정만 덧붙인다
            d["단계"][s.이름] = 지난
        else:
            d["단계"][s.이름] = rec
        d["이력"].append({"단계": s.이름, "상태": rec.get("상태"), "rc": rec.get("rc"), "시작": rec.get("시작"),
                        "초": rec.get("초"), "입력해시": (rec.get("입력해시") or "")[:16]})
    판고치기(판, 고침)


def _멈춤(판, s, rc, 글, 알림):
    알림("%-10s 실패 rc=%s — %s" % (s.이름, rc, 글))
    _기록(판, s, {"상태": "실패", "rc": rc, "끝줄": 글[:220], "시작": _지금(), "끝": _지금(), "초": 0.0})
    알림("멈춤 — %s (rc %s)" % (s.이름, rc))
    return rc


# ══════════════════════════════════════════════════════════ 기록 · 상태 · 목록

def 판단기록(판, 단계이름, 토큰, 호출, 초, 기록자, 모델=None, 메모=None):
    """판단 구간 한 줄을 진행판 `판단구간[]` 에 더한다 → 그 줄."""
    for 이름, v in (("토큰", 토큰), ("호출", 호출)):
        if v is None or int(v) < 0:
            raise 입력문제("%s 은(는) 0 이상의 정수다" % 이름)
    if 초 is None or float(초) < 0:
        raise 입력문제("초 는 0 이상의 수다")
    if not 단계이름 or not 기록자:
        raise 입력문제("단계 · 기록자 가 있어야 한다")
    줄 = {"단계": 단계이름, "토큰": int(토큰), "호출": int(호출), "초": round(float(초), 1), "기록자": 기록자, "때": _지금(),
         "키트판": 판.키트판().get("ADDER")}
    if 모델:
        줄["모델"] = 모델
    if 메모:
        줄["메모"] = 메모
    판고치기(판, lambda d: d["판단구간"].append(줄))
    return 줄


def 상태글(판, 단계들):
    d = 판읽기(판)
    L = ["진행판 — %s · %s · T %s · F %s · 결산월 %s · 모드 %s" % (판.표기, 판.국가, 판.T, 판.F, 판.결산월, _모드(판) or "-")]
    for s in 단계들:
        r = d["단계"].get(s.이름)
        if not r:
            if s.기본:
                L.append("  %-10s -" % s.이름)
            continue
        L.append("  %-10s %-6s rc=%-4s %7s초  %s  %s" % (s.이름, r.get("상태"), r.get("rc"), r.get("초"), r.get("끝") or "", r.get("끝줄") or ""))
    합 = {}
    for x in d["판단구간"]:
        a = 합.setdefault(x["단계"], [0, 0, 0.0, 0])
        a[0] += x["토큰"]; a[1] += x["호출"]; a[2] += x["초"]; a[3] += 1
    if 합:
        L.append("판단 구간")
        for k, (t, c, sec, n) in 합.items():
            L.append("  %-10s 토큰 %s · 호출 %d · %.0f초 · %d줄" % (k, format(t, ","), c, sec, n))
    기 = sum(r.get("초") or 0 for r in d["단계"].values() if isinstance(r, dict))
    L.append("도구 구간 합 %.0f초 · 판단 구간 합 %.0f초" % (기, sum(x["초"] for x in d["판단구간"])))
    return "\n".join(L)


재실행차례 = (
    ("판 올리기", "`/adder:키트갱신`(또는 키트 사본 갈기) — 스크립트 · 생성기를 새 판으로. 회사 폴더의 가정 · 원고 · _raw 는 그대로"),
    ("원천 리스구분(미국 · US GAAP)", "A2 보정본이 보호돼 원천 단계가 다시 돌지 않는다 — `sec_원천.py` 를 다른 출력으로 돌려 「리스구분」 칸만 보정본에 옮긴 뒤 `리스판정.py <가정> --고치기`"),
    ("βU 재료", "`βU다시셈.py 축소 <T 창 산출> --비교 <F 창 산출> --가정 <가정>`(창 이동 폭 · 서열 하한 · 미국 대상 자체) — 판단으로 받으면 가정 3번 10 · 근거에. "
               "βU 재료가 여럿이면 `구조.할인.유사기업파일` 에 쓴 판을 적는다(없으면 창 끝 날짜로 고른다)"),
    ("영구기간 자본비용 · 안정 성장 정합(1.4.0)", "영구기간 베타의 규칙은 하나다(영구 차입 베타 = 0.67 × 예측 차입 베타 + 0.33 · 부채비율은 업종 평균 · 모든 회사). 판단 모형을 다시 돌리면 J22 가 적는다. 손으로 돌리면 "
                                         "`안정성장.py <가정> --쓰기 규칙`(WACC 부터 전면 · 자체검사 54). 견주는 판 셋은 같은 도구가 표로 낸다. 재투자 방향 요건이 서면 판단대장에 「재투자 방향」 줄, 연장 트리거 경보는 원고 관측 또는 검토의견 R-171(56)"),
    ("RONIC 정의 · 고객 경로(1.1.6)", "`안정성장.py <가정>` 의 ⑦ RONIC 정합이 경보면 판단대장에 「RONIC 기준」 줄(어느 투하자본 기준으로 정했나). "
                                        "레짐 기대값 표는 1.7 에서 배선을 끊었다(값을 바꾸지 않는 참고 도구 · 레터에 싣지 않는다). 고객 수 · 고객당 매출이 공시된 회차는 최상위 "
                                        "`고객경로` → `고객경로.py <가정> --쓰기`(원가가 판매량에 연동하면 `--원가 매출` · 가리키는 자리는 `--걷기` — 62) → 짓기부터"),
    ("첫 장 지렛대 · 그림 상한(1.1.7)", "격자 · 결합 재료를 다시 지은 뒤 초안 — 첫 장 「갈림」 줄이 대안 사양까지 같은 잣대로 잰 폭 1위를 고르고(선언이 좁으면 선언한 가정의 폭을 나란히), "
                                              "본편 그림이 상한(정합설정 「그림.본편상한」)을 넘으면 부록으로 옮긴다"),
    ("원천 조립 태그 · 넣기 · 지렛대 그림(1.1.8)", "원천 조립(국내 `dart_원천` · 미국 `sec_원천`)이 흔한 계정 태그 · 회계연도 말 재무기준일을 새로 안다 — A2 보정본은 보호되니 "
                                             "그대로 두고, 원천부터 다시 도는 회차만 새 조립을 본다(미국 Other current assets 는 13 → 15 · 값 영향). 원고 묶음에 "
                                             "`자본비용` · `관측.실측분포` 를 썼으면 `--다시 넣기`(종전에는 넣기가 버렸다). 초안을 다시 지으면 지렛대 그림이 본편에 남는다"),
    ("52/53주 회계연도 · βU 재료(1.1.9)", "재무기준일이 월말이 아닌 52/53주 회사는 기간 축이 가장 가까운 월말로 선다 — 가정의 소수 개월 열 키(8.9M26A 따위)를 "
                                     "`가정열맞춤.py <가정> --옛ID` 로 새 ID(9M26A · 4Q26E)로 옮긴 뒤 `--새로 --부터 점검격자`(워킹파일을 낸 회차는 `--새로 --단계 워킹파일` 도 · 결산월이 어긋나면 기간 축이 오류로 바른 결산월을 알린다). "
                                     "월말 재무기준일 회사는 축 · 값이 그대로다. 레터 Peer 표는 채택 βU 와 같은 값을 내는 재료를 고른다(초안부터). "
                                     "1.1.20 — 열을 옮기면 엔진으로 셈해 둔 재료(`Narrative.자료` · 원고가 「파일:」 로 부르는 `_raw/<이름>.json` — 대안 · 반대 논거의 "
                                     "주당가치 따위)는 옛 열 · 옛 엔진 값이다. 도구가 `_raw/열옮김.json` 에 낡음을 표시하니 지금 가정으로 다시 셈해 넣는다"
                                     "(열 · 엔진과 무관한 재료는 `--재료확인 <키>`)"),
    ("추정 블록의 꼴(1.1.14)", "`추정근거.py <가정>` → 원고 갈래가 블록 원고를 다시 쓴다(요건판 5 — 옛 꼴 원고는 넣기가 누락으로 멈춘다) → 넣기 → 초안 → 교열"),
    ("옛 판 빈 자리(1.1.19)", "앞 판 회차는 새 판이 읽는 칸이 비어 있을 수 있다 — 부록 B 「채택」 줄의 근거 · `관측.외부범위` 줄의 「독립」 · "
                          "`WACC근거` 의 템플릿 자리표시 · 원고 요건이 까닭을 묻는 줄의 근거 셋째 칸. 아래 「할 일」 이 자리만 알린다(값 · 글은 짓지 않는다 — "
                          "판단대장 · 조사 산출의 글을 옮겨 채운다). 교열 단계는 고침 기록과 남은 목록이 서야 통과다"),
    ("넣기 차례", "앞 판에서 게이트를 맞추며 가정 쪽에서 고친 원고가 있으면 `레터원고.py 넣기 --거꾸로` 로 묶음에 먼저 옮기고 묶음을 고친 뒤 `--넣기방식 묶음우선`"),
    ("주가 · 지수", "날짜 둘 회차는 `--단계 주가,지수` 를 신호 앞에 — 주가를 다시 받았으면 초안 · 게이트를 그 뒤에 다시"),
    ("짓기부터", "생성기 · 명세 지문이 바뀐 판이면 `--새로` 로 짓기부터(붓기 · 마감은 검토의견만 고쳐도 다시 돈다 — 1.1.4)"),
    ("레터", "편집 단계는 없다. 키트갱신 뒤 레터는 원고 · 넣기부터 새로 쓴다. 옛 `레터_편집.md` · `_raw/편집목록.json` 은 읽지 않는다"),
    ("게이트", "판단 변경 전파 관문 — 앞 판 장부(`레터_초안.장부.옛.json` · 레터.py 가 남긴다)의 바뀐 값이 원고 · 검토의견에 남았으면 막는다. "
             "원고의 글자 숫자는 「{키|꼴}」 자리표시로 바꾼다. 버린 판단의 글은 `관측.판단변경[].옛` 에 적어 두면 같은 관문이 본다"),
)


def 재실행안내(폴더, 가정경로=None):
    """1.1.4 — 앞 판으로 완주한 회차를 새 판으로 다시 돌 때의 차례와, 이 폴더에서 걸릴 자리 → 글 줄 목록."""
    줄 = ["재실행 차례 — 앞 판으로 완주한 회차(판단 산출이 있는 폴더)"]
    for i, (이름, 글) in enumerate(재실행차례, 1):
        줄.append("  %d. %s — %s" % (i, 이름, 글))
    본 = []
    if os.path.exists(os.path.join(폴더, "레터_편집.md")):
        본.append("레터_편집.md 가 있다 — 편집 단계는 없어 읽지 않는다. 레터는 원고 · 넣기부터 새로 쓴다")
    피 = glob.glob(os.path.join(폴더, "_raw", "peers", "βU_*.json"))
    if len(피) > 1:
        try:
            import 피어경로                                     # noqa: PLC0415
            g = _읽기(가정경로) if 가정경로 else None
            r = 피어경로.βU재료고르기(폴더, g if isinstance(g, dict) else None)
            본.append("βU 재료 %d판 — 레터 · 갭해석이 고르는 판: %s(%s)" % (len(피), r["상대"] if r else "없음", r["까닭"] if r else "-"))
        except Exception:                                    # noqa: BLE001
            pass
    try:
        g = _읽기(가정경로) if 가정경로 else None
        if isinstance(g, dict) and (((g.get("구조") or {}).get("할인") or {}).get("영구WACC") or "예측과같음") == "예측과같음":
            본.append("영구기간 자본비용이 예측기간과 같다(수렴 없음). 1.4.0 규칙은 예측기간 베타를 1 쪽으로 3분의 1 옮긴 값이다(판단 모형 J22 · 손으로는 `안정성장.py <가정> --쓰기 규칙` · 자체검사 54)")
    except Exception:                                        # noqa: BLE001
        pass
    try:
        g = _읽기(가정경로) if 가정경로 else None
        if isinstance(g, dict):
            a = _읽기(os.path.join(폴더, "_raw", "안정성장.json")) or {}
            if (a.get("RONIC정합") or {}).get("경보"):
                본.append("영구 RONIC 과 예측기간의 투하자본 정의가 갈린다 — 판단대장 「RONIC 기준」 줄(1.1.6)")
            import 고객경로 as _고                             # noqa: PLC0415
            for 선 in _고.선언들(g):
                x = _고._구분(g, int(선["구분"])) or {}
                if not (x.get("경로") == "수준" and x.get("판매량꼴") == "저량"):
                    본.append("고객경로 구분 %s 선언이 있는데 엔진 칸에 옮기지 않았다 — `고객경로.py <가정> --쓰기`(1.1.6)" % 선["구분"])
    except Exception:                                        # noqa: BLE001
        pass
    if glob.glob(os.path.join(폴더, "*.장부.옛.json")):
        본.append("옛 장부가 있다 — 게이트 ⑱ 판단 변경 전파 관문이 원고 · 검토의견의 옛 값을 본다")
    try:                                                     # 1.1.20 — 열을 옮긴 뒤 다시 셈하지 않은 재료(`가정열맞춤` 의 낡음 표시)
        g = _읽기(가정경로) if 가정경로 else None
        import 가정열맞춤 as _열                               # noqa: PLC0415
        낡 = _열.낡은재료(g if isinstance(g, dict) else None, 폴더)
        if 낡:
            본.append("열을 옮긴 뒤 다시 셈하지 않은 재료 %d개를 원고가 부른다 — %s. 옛 열 · 옛 엔진 값이니 지금 가정으로 다시 셈해 넣는다"
                      "(재료를 지은 스크립트를 다시 돈 뒤 `--다시 넣기` · 초안부터). 열 · 엔진과 무관하면 "
                      "`가정열맞춤.py <가정> --재료확인 <키>`" % (len(낡), " · ".join(x["키"] for x in 낡[:8])))
    except Exception:                                        # noqa: BLE001
        pass
    try:
        g = _읽기(가정경로) if 가정경로 else None
        if isinstance(g, dict) and ((g.get("메타") or {}).get("재무기준일") not in (None, "", (g.get("메타") or {}).get("평가기준일"))) \
                and not _재무기준일종가(폴더, g):
            본.append("날짜 둘 회차인데 재무기준일 종가가 없다(레터_주가.csv 와 대상 일봉) — `--단계 주가` 를 신호 앞에")
    except Exception:                                        # noqa: BLE001
        pass
    if 본:
        줄.append("이 폴더에서 볼 것")
        줄 += ["  · " + x for x in 본]
    try:
        할 = 빈자리할일(폴더, 가정경로)
    except Exception as e:                                   # noqa: BLE001
        할 = ["빈 자리를 다 보지 못했다 — %s: %s" % (type(e).__name__, ("%s" % e)[:120])]
    if 할:
        줄.append("할 일 — 옛 판 회차의 빈 자리(값 · 글은 짓지 않는다 — 자리만 알린다)")
        줄 += ["  · " + x for x in 할]
    return 줄


# 자체검사 할인율 ⑬(1.1.15)과 같은 꼴 — 템플릿의 「(출처 — …)」 · 「(기준일 — …)」 · 「(비고)」
_틀자리꼴 = re.compile(r"\((?:출처|기준일)\s*—[^)]*\)|^\(비고(?:\s*—[^)]*)?\)$")


def _묶음들(폴더):
    """원고 묶음(`_raw/레터원고/*.json` — 「_」 로 시작하는 파일은 뺀다 · 넣기와 같은 고르기) → [(파일 이름, dict)]."""
    낸 = []
    for p in sorted(glob.glob(os.path.join(폴더, "_raw", "레터원고", "*.json"))):
        if os.path.basename(p).startswith("_"):
            continue
        d = _읽기(p)
        if isinstance(d, dict):
            낸.append((os.path.basename(p), d))
    return 낸


def 빈자리할일(폴더, 가정경로=None):
    """1.1.19 — 앞 판으로 완주한 회차에서 새 판이 읽는 칸이 빈 자리 → [글]. 값 · 글을 짓지 않고 자리만 알린다.
      ① 부록 B 「채택」 줄의 근거(가정 · 원고 묶음 · 레터부록의 `자본비용` — 대안이 있는데 `채택.근거` 가 비면 게이트 ⑱ 이 막는다)
      ② `관측.외부범위` 줄의 「독립」(비우면 추정 근거표가 독립 대조로 센다 — 가정 · 원고 묶음)
      ③ `WACC근거` 의 템플릿 자리표시(Unlevered Beta 10 은 언제나 · 다른 줄은 사실 글과 섞였을 때 — 자체검사 ⑬ 과 같은 꼴)
      ④ 추정 근거표(`_raw/추정근거.json` — 지금 가정과 해시가 같을 때)의 원고 요건 줄(무게 한 문단 이상) 가운데 까닭이 빈 줄 ·
         근거 칸이 없는 규칙 줄 · 범위 판정을 하지 않은 줄(정의 다름 · 한 점) · 근거 칸 글 안의 숫자 알림. 해시가 다르거나 없으면 다시 지으라고 알린다"""
    g = _읽기(가정경로) if 가정경로 else None
    if not isinstance(g, dict):
        return []
    낸 = []
    묶 = _묶음들(폴더)
    # ① 자본비용 「채택」 근거 — 묶음에 자본비용이 있으면 넣기가 그것을 가정으로 옮긴다
    자 = next(((n, d["자본비용"]) for n, d in 묶 if isinstance(d.get("자본비용"), dict)), None)
    if 자 is None and isinstance(g.get("자본비용"), dict):
        자 = (os.path.basename(가정경로), g["자본비용"])
    if 자 is None:
        try:
            import 자본비용옮기기 as _자                        # noqa: PLC0415
            부 = _자.부록읽기(가정경로).get("자본비용")
            if isinstance(부, dict):
                자 = ("레터부록.json", 부)
        except Exception:                                    # noqa: BLE001
            pass
    if 자 is not None:
        채 = 자[1].get("채택")
        if not (isinstance(채, dict) and ("%s" % (채.get("근거") or "")).strip()):
            낸.append("부록 B 「채택」 줄 근거가 비었다(%s `자본비용.채택` %s) — 채택 사양 · 근거 글(판단대장의 자본비용 판단)을 적는다(게이트 ⑱)"
                     % (자[0], "없음" if not isinstance(채, dict) else "의 근거 빔"))
    # ② 외부 범위 「독립」
    없는 = []
    for n, d in [(os.path.basename(가정경로), g)] + 묶:
        for i, x in enumerate(((d.get("관측") or {}) if isinstance(d.get("관측"), dict) else {}).get("외부범위") or []):
            if isinstance(x, dict) and not isinstance(x.get("독립"), bool):
                없는.append("%s 관측.외부범위[%d] %s" % (n, i, ("%s" % (x.get("항목") or x.get("이름") or ""))[:30]))
    if 없는:
        낸.append("`관측.외부범위` 줄에 「독립」 이 없다 — 그 범위를 가정을 정하는 데 썼으면 거짓 · 따로 잰 대조면 참(%s)" % " · ".join(없는[:4]))
    # ③ WACC근거 템플릿 자리표시
    for 번, v in sorted(((g.get("WACC근거") or {}) if isinstance(g.get("WACC근거"), dict) else {}).items(), key=lambda kv: "%s" % kv[0]):
        칸 = [("%s" % x).strip() for x in (v if isinstance(v, (list, tuple)) else [v]) if x]
        걸 = [c for c in 칸 if _틀자리꼴.search(c)]
        섞임 = [c for c in 걸 if len(_틀자리꼴.sub("", c).strip(" /—-·")) > 0]
        if 걸 and ("%s" % 번 == "10" or 섞임):
            넷 = list(v) if isinstance(v, (list, tuple)) else [v]
            빈칸 = "" if len(넷) >= 3 and ("%s" % (넷[2] or "")).strip() else " · 셋째 칸(까닭) 빔"
            낸.append("`WACC근거.%s` 에 템플릿 자리표시 「%s」%s — 판단대장 · `자본비용.채택.근거` 의 글을 옮겨 근거 넷(관측 · 기준일 · 까닭 · 비고)을 "
                     "사실로 채운다(채우는 도구 없음 · 값은 그대로)" % (번, _틀자리꼴.search((섞임 or 걸)[0]).group(0)[:30], 빈칸))
    # ④ 추정 근거표
    낸 += _근거표할일(폴더, 가정경로, g)
    return 낸


def _근거표할일(폴더, 가정경로, g):
    p = os.path.join(os.path.dirname(os.path.abspath(가정경로)), "_raw", "추정근거.json")
    근 = _읽기(p)
    다시 = "`추정근거.py %s` 를 다시 돌려 근거표의 빈 까닭 · 범위 판정 · 근거 칸 숫자 알림을 본다" % os.path.basename(가정경로)
    if not isinstance(근, dict):
        return ["추정 근거표(_raw/추정근거.json)가 없다 — " + 다시]
    try:
        import 레터 as _L                                     # noqa: PLC0415
        if 근.get("가정해시") != _L._해시(g):
            return ["추정 근거표가 지금 가정과 다르다(가정 해시) — " + 다시]
    except Exception:                                        # noqa: BLE001
        pass
    낸 = []
    빔, 규칙 = [], []
    for b in 근.get("블록") or []:
        for z in b.get("줄") or []:
            if (z.get("무게") or {}).get("표지") not in ("두문단", "한문단"):
                continue
            출 = z.get("까닭출처")
            if 출 is None:                                    # 1.1.19 전 근거표 — 빈자리 · 가정 종류로 가른다
                if z.get("까닭"):
                    출 = "근거 칸"
                else:
                    출 = "빔" if any(x.get("번호") and x.get("종류") != "규칙" for x in z.get("가정") or []) else "근거 칸 없음"
            if 출 == "빔":
                빔.append(z.get("id"))
            elif 출 == "근거 칸 없음":
                규칙.append(z.get("id"))
    if 빔:
        낸.append("원고 요건 줄의 근거 셋째 칸(까닭)이 비었다 — %s(근거 칸에 까닭 글을 옮긴다 · 넣기가 누락으로 멈춘다)" % " · ".join(빔[:8]))
    if 규칙:
        낸.append("근거 칸이 없는 규칙 · 장부 줄이 원고 요건에 선다 — %s(문단이 규칙을 쓴 까닭을 적는다 · 근거 칸 글이 없다)" % " · ".join(규칙[:8]))
    없음 = 근.get("범위판정없음") or []
    if 없음:
        낸.append("실적 범위를 판정하지 않은 줄 %d(정의 다름 · 한 점 — 「범위 밖」 을 쓰지 않는다): %s" % (
            len(없음), " · ".join("%s %s" % (x.get("줄"), x.get("대조")) for x in 없음[:6])))
    알 = 근.get("알림") or []
    if 알:
        낸.append("근거 칸 글 안의 숫자가 지금 값과 다른 자리 %d(값은 그대로 · 원고는 장부 키로 부른다 — 근거 글을 고칠지 본다): %s" % (
            len(알), " / ".join(알[:3])))
    return 낸


# 1.7 A0. 헤드리스 스냅샷에서 빼는 공용 캐시 맨 위 이름 — 회사별 축적(회차 전용 폴더로 돌린다) · 실행 환경 · 잠금 · 다른 회차가 쓰는 장부
헤드리스스냅샷뺌 = ("venv", ".venv", "__pycache__", "잠금", "원천", "조사", "평가", "사실", "발언", "유사기업대장", "매핑후보",
               "발동장부", "보관판", "쌓기상태.json")
헤드리스기록이름 = "헤드리스기록.json"


def 공용캐시뿌리():
    return (os.environ.get("DCF_공용캐시") or os.environ.get("DCF_SHARED_CACHE")
            or os.path.join(os.path.expanduser("~"), ".dcf캐시"))


def 캐시스냅샷(뿌리):
    """공용 캐시(패널류)의 읽기 전용 지문 → {자리, 파일, 바이트, 해시}. 파일 목록 + 크기 + 수정시각(ns)을 줄로 세워 sha256.
    회사별 축적 · venv · 잠금 · 쓰는 중 임시 파일은 뺀다(`헤드리스스냅샷뺌`). 내용은 읽지 않는다."""
    h = hashlib.sha256()
    n = 크기 = 0
    if not os.path.isdir(뿌리):
        return {"자리": 뿌리, "파일": 0, "바이트": 0, "해시": None}
    본 = set()                                                        # 1.7 A0-4. 이미 걸은 폴더 (st_dev, st_ino) — 링크가 돌아도 끝난다
    for 뿌, ds, fs in os.walk(뿌리, followlinks=True):               # 연결(심볼릭 링크)로 묶은 캐시도 따라간다
        try:
            sd = os.stat(뿌)
        except OSError:
            ds[:] = []
            continue
        if (sd.st_dev, sd.st_ino) in 본:                              # 링크로 다시 들어온 폴더 — 한 번만 센다
            ds[:] = []
            continue
        본.add((sd.st_dev, sd.st_ino))
        상 = os.path.relpath(뿌, 뿌리)
        if 상 == ".":
            ds[:] = [d for d in ds if d not in 헤드리스스냅샷뺌]
            fs = [x for x in fs if x not in 헤드리스스냅샷뺌]
        ds[:] = sorted(d for d in ds if not d.startswith("_쌓는중_") and d != "__pycache__")
        for x in sorted(fs):
            if ".lock" in x or x.endswith(".쓰는중") or x.startswith("_쌓는중_"):
                continue
            p = os.path.join(뿌, x)
            try:
                st = os.stat(p)
            except OSError:
                continue
            r = os.path.relpath(p, 뿌리).replace(os.sep, "/")
            h.update(("%s\t%d\t%d\n" % (r, st.st_size, st.st_mtime_ns)).encode("utf-8"))
            n += 1
            크기 += st.st_size
    return {"자리": 뿌리, "파일": n, "바이트": 크기, "해시": h.hexdigest()}


def _헤드리스기록(판, 고침):
    p = os.path.join(판.폴더, 작업곳, 헤드리스기록이름)
    d = _읽기(p, {}) or {}
    d.update(고침)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with io.open(p + ".쓰는중", "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    os.replace(p + ".쓰는중", p)
    return p


def 헤드리스준비(판):
    """1.7 A0. 헤드리스 측정 모드의 환경을 세운다 → 막는 까닭 글(세웠으면 None).
    필수 인증키를 보고(SEC_CONTACT_EMAIL 은 늘 — 없으면 국내 회사도 해외 동종이 빠진다 · 국내면 OPENDART_API_KEY), 기저율 패널이
    공용 캐시에 있는지 본다(없으면 판단모형 · 기저율 보정 재료가 조용히 빠지므로 막는다).
    공용 캐시(`DCF_공용캐시` — 기저율 패널 · 전 상장사 C1 · 상세변수 · 산업베타 xls · 동종명단 · 무차입세율)는 그대로 읽고 바꾸지 않는다.
    회사별 축적(원천 · 조사 · 쌓기 잠금 · 평가 · 사실 · 유사기업대장)만 `DCF_축적캐시` · `DCF_유사기업대장` 으로
    회차 전용 폴더 `_회차실행/헤드리스캐시` 에 돌린다. 공용 캐시 스냅샷 지문을 `_회차실행/헤드리스기록.json` 에 남긴다. 값은 찍지 않는다."""
    빠진 = [k for k in ("SEC_CONTACT_EMAIL",) + (("OPENDART_API_KEY",) if 판.국가 != "US" else ())
          if not (os.environ.get(k) or "").strip()]
    if 빠진:
        return "필수 인증키가 환경변수에 없다(%s) — 표본이 조용히 줄어든다. `python 스크립트/준비점검.py` 로 넣는다" % " · ".join(빠진)
    try:
        import 신호돌리기 as _신                                          # noqa: PLC0415
        g = dict(판.가정자료 or {})
        메 = dict(g.get("메타") if isinstance(g.get("메타"), dict) else {})
        if not (메.get("표시통화") or "").strip() and 판.국가 in ("KR", "US"):          # 가정이 아직 없으면 --국가 로 패널 국가를 고른다
            메["표시통화"] = {"KR": "KRW", "US": "USD"}[판.국가]
        g["메타"] = 메
        있음, 글 = _신.패널있음(g)
    except Exception as e:                                          # noqa: BLE001
        있음, 글 = False, "패널을 보지 못했다(%s)" % e
    if not 있음:
        return "기저율 패널이 없다 — %s. 판단모형 · 기저율 보정 재료가 빠진 채 재면 회차끼리 견줄 수 없다" % 글
    try:                                                            # 1.7 A0-2. 층 1 보정표(공용 · 읽기 전용) — 없거나 낡으면 일반 모드와 다른 모형을 잰다
        import 기저율 as _기                                             # noqa: PLC0415
        import 사후대조 as _사                                           # noqa: PLC0415
        국 = _기.국가맞춤(g, _기.설정읽기())[0]
        _표, 보상, 보글 = _사.보정표읽기(국, _기.패널자리(_기.국가설정(_기.설정읽기(), 국)))
    except Exception as e:                                          # noqa: BLE001
        보상, 보글 = "깨짐", "보정표를 보지 못했다(%s)" % e
    보지문 = None                                                    # 1.7 A0-3. 보정표가 없거나 낡아도 멈추지 않는다 — 일반 모드와 같이 보정 없이 돌고 기록만
    try:
        _p = os.path.join(_사.공용뿌리(), "사후대조", "보정표_%s.json" % 국)
        if os.path.isfile(_p):
            with io.open(_p, "rb") as _f:
                보지문 = hashlib.sha256(_f.read()).hexdigest()
    except Exception:                                               # noqa: BLE001
        pass
    if 보상 != "있음":
        보글 = "보정 없음(보정표 %s) — %s" % (보상, 보글)
        print("  헤드리스 — %s. 일반 모드와 같이 보정 없이 잰다" % 보글)
    곳 = os.path.join(판.폴더, 작업곳, 헤드리스캐시곳)
    os.makedirs(곳, exist_ok=True)
    import 헤드리스 as _헤                                            # noqa: PLC0415 — 1.7 A0-4. 한글 이름과 ASCII 별칭을 함께 쓴다
    _헤.환경쓰기("DCF_헤드리스", "1")
    _헤.환경쓰기("DCF_축적캐시", 곳)
    _헤.환경쓰기("DCF_유사기업대장", os.path.join(곳, "유사기업대장"))
    _헤드리스기록(판, {"형식": "헤드리스기록/1", "시작": datetime.datetime.now().isoformat(timespec="seconds"),
                    "평가기준일": 판.T, "재무기준일": 판.F, "축적캐시": 곳, "기저율패널": 글, "사후대조보정표": 보글, "사후대조보정상태": 보상, "사후대조보정표지문": 보지문,
                    "공용캐시_시작": 캐시스냅샷(공용캐시뿌리()), "스냅샷뺌": list(헤드리스스냅샷뺌)})
    return None


def 헤드리스마침(판):
    """돌기가 끝나면 공용 캐시 지문을 다시 재 기록에 붙인다. 시작과 다르면 이 회차나 같은 때 돈 다른 회차가 공용 캐시에 썼다는 뜻이다(경보만)."""
    p = os.path.join(판.폴더, 작업곳, 헤드리스기록이름)
    d = _읽기(p, {}) or {}
    끝 = 캐시스냅샷(공용캐시뿌리())
    같음 = (d.get("공용캐시_시작") or {}).get("해시") == 끝["해시"]
    r = os.path.join(판.폴더, "_raw")
    국 = (_읽기(os.path.join(r, "매출스트림_웹조사.json"), {}) or {}).get("국면") or {}
    부분 = {k: {"상태": 국[k], "사유": ("%s" % ((_읽기(os.path.join(r, f), {}) or {}).get("사유") or ""))[:120]}
          for k, f in (("B1", "매출스트림_웹조사.json"), ("B2", "매출스트림_심화.json")) if "부분" in ("%s" % (국.get(k) or ""))}
    _헤드리스기록(판, {"끝": datetime.datetime.now().isoformat(timespec="seconds"), "공용캐시_끝": 끝, "공용캐시_같음": 같음, "갈래부분": 부분})
    if not 같음:
        print("  경보 — 헤드리스 측정 중 공용 캐시 지문이 바뀌었다(%s)" % 헤드리스기록이름)


def 목록글(단계들):
    L = []
    for s in 단계들:
        L.append("%-10s %s%s%s%s" % (s.이름, "" if s.기본 else "[고를 때만] ", "[엑셀 잠금] " if s.엑셀 else "",
                                    ("[별명 %s] " % "·".join(s.별명)) if s.별명 else "", s.설명))
    return "\n".join(L)


# ══════════════════════════════════════════════════════════ 명령줄

def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--기록" in argv:                                               # 깃발 꼴 — `--기록 <단계>` = `기록 --단계 <단계>`
        i = argv.index("--기록")
        if i + 1 >= len(argv):
            print("입력 오류 — --기록 뒤에 단계 이름")
            return 입력오류
        argv = ["기록", "--단계", argv[i + 1]] + argv[:i] + argv[i + 2:]
    if "--꾸러미" in argv:
        argv = [x for x in argv if x != "--꾸러미"] + ["--단계", "꾸러미"]
    ap = argparse.ArgumentParser(allow_abbrev=False, description="회차실행 — 결정적 사슬을 단계 이름으로 고르거나 차례로 돈다")
    ap.add_argument("명령", nargs="?", default="돌기", choices=("돌기", "목록", "상태", "기록", "재실행"))
    ap.add_argument("--폴더", default=".", help="회사 폴더(키트가 펴진 곳 · 기본 지금 폴더)")
    ap.add_argument("--가정", default=None)
    ap.add_argument("--국가", default=None, type=str.upper, choices=("KR", "US"))
    ap.add_argument("--미국", action="store_true", help="--국가 US 와 같다")
    import os as _os, sys as _sys                       # 기준일 공통 파서(YYYY-MM-DD · YYYYMMDD → 한 꼴 · 잘못된 날은 종료 2)
    _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))   # -I 로 돌려도 키트 스크립트 폴더에서 찾는다
    import 기준일인자 as _날짜인자
    ap.add_argument("--평가기준일", default=None, help="평가기준일 T YYYY-MM-DD — 비우면 가정", type=_날짜인자.인자형("iso"))
    ap.add_argument("--재무기준일", default=None, help="재무기준일 F YYYY-MM-DD — 비우면 가정(없으면 F = T)", type=_날짜인자.인자형("iso"))
    ap.add_argument("--결산월", type=int, default=None)
    ap.add_argument("--해수", type=int, default=None, help="A2 실적 회계연도 열 수 — 비우면 가정의 기간.실적연도수")
    ap.add_argument("--표기", default=None, help="파일 이름의 회사 표기 — 비우면 가정의 메타.회사명")
    ap.add_argument("--종목", default=None, help="국내 6자리 · 미국 티커(주가 · 캐시 넣기). 없으면 가정 메타 종목코드")
    ap.add_argument("--종가", type=float, default=None, help="역산 단계의 가격")
    ap.add_argument("--단계", default=None, help="쉼표 — 고른 단계만(사슬 차례로)")
    ap.add_argument("--부터", default=None)
    ap.add_argument("--까지", default=None)
    ap.add_argument("--다시", nargs="+", action="extend", default=[], help="판단 산출을 알고 덮는다. 이 단계들만(같은 입력이어도 돈다). 여러 번 주면 모두 모은다")
    ap.add_argument("--새로", action="store_true", help="같은 입력이어도 다시 돈다(판단 산출은 덮지 않는다)")
    ap.add_argument("--엄격", action="store_true", help="발견(1)도 멈춘다")
    ap.add_argument("--보기", action="store_true", help="돌지 않고 할 일만")
    ap.add_argument("--넣기방식", default=None, choices=("기본", "거꾸로", "가정우선", "묶음우선"))
    ap.add_argument("--붓기경보무시", action="store_true")
    ap.add_argument("--생성기", default=None, help="스캐폴드 생성기 폴더(환경변수 DCF_GENERATOR 로 넘긴다)")
    ap.add_argument("--표식인수", action="store_true",
                    help="돌 단계의 산출에 다른 회차의 표식이 있으면(다른 폴더에서 복사해 온 회차) 그 표식을 이 회차 것으로 고쳐 쓰고 돈다")
    ap.add_argument("--PDF도구", default=None, help=argparse.SUPPRESS)      # 1.3.1 부터 쓰지 않는다(키트 안 레터쪽.py). 옛 명령줄이 깨지지 않게 받기만 한다
    ap.add_argument("--배포지문", default=None, help="배포 지문 파일(설치 없이 돌릴 때). 판단모형 · 넘긴몫 · 레터 · 레터게이트 · 워크북마감 · 듀엣투자자에 넘긴다")
    ap.add_argument("--잠금곳", default=None, help="엑셀 잠금 파일 폴더")
    ap.add_argument("--잠금대기", type=float, default=3600.0, help="엑셀 잠금 기다림(초)")
    ap.add_argument("--상한분", type=float, default=60.0, help="단계 하나의 벽시계 상한(분)")
    ap.add_argument("--도구", default=None, help="도구 폴더(기본 <폴더>/스크립트)")
    ap.add_argument("--토큰", type=int, default=None)
    ap.add_argument("--호출", type=int, default=None)
    ap.add_argument("--초", type=float, default=None)
    ap.add_argument("--기록자", default=None)
    ap.add_argument("--모델", default=None)
    ap.add_argument("--메모", default=None)
    ap.add_argument("--헤드리스", action="store_true",
                    help="재실행 · 백테스트 측정 모드(1.7 A0): --평가기준일 필수 · 필수 인증키 · 기저율 패널 필수 · 사후대조 보정표 상태 기록 · 쌓기 끔 · "
                         "회사별 축적만 회차 전용 폴더 · 레터 · 도표 · 파생 보고서 단계 건너뜀 · 받기 실패는 종료 코드 2 · 갈래 부분은 기록만")
    ap.add_argument("--백테스트", action="store_true",
                    help="헤드리스 백테스트(1.7 A0-2): 기준일표지가 날짜 모름 웹 출처도 _raw 에서 뺀다. --헤드리스 와 함께만")
    ap.add_argument("--참고신호", action="store_true", help="신호단계.json 「기본끔」 참고 신호 도구도 돌린다(#14 · 주당가치는 같다)")
    a = ap.parse_args(argv)
    단계들 = 단계표()
    if a.명령 == "목록":
        print(목록글(단계들))
        return 통과
    폴더 = os.path.abspath(a.폴더)
    if a.명령 == "재실행":                                    # 1.1.4 — 앞 판 회차를 새 판으로 다시 돌 때의 차례(돌지 않는다)
        가 = a.가정 or next((p for p in sorted(glob.glob(os.path.join(폴더, "가정_*.json"))) if not re.search(r"예시|템플릿", os.path.basename(p))), None)
        print("\n".join(재실행안내(폴더, 가)))
        return 통과
    if os.path.isdir(os.path.join(폴더, "배포틀")) and os.path.isdir(os.path.join(폴더, "회귀기준선")):
        print("입력 오류 — 키트 본체에서는 돌지 않는다(회사 폴더에 키트를 펴고 거기서 돈다)")
        return 입력오류
    import 헤드리스 as _헤                                            # noqa: PLC0415 — ASCII 별칭(DCF_HEADLESS · DCF_ACCUM_CACHE)도
    if not a.헤드리스:                                                # 1.7 A0. 물려받은 헤드리스 환경변수가 보통 회차에 새지 않게
        for k in ("DCF_헤드리스", "DCF_축적캐시"):
            _헤.환경지우기(k)
    _헤.환경쓰기("DCF_참고신호", "1") if a.참고신호 else _헤.환경지우기("DCF_참고신호")    # #14. 참고 신호는 이 인자로만 켠다
    if a.백테스트 and not a.헤드리스:
        print("입력 오류 — --백테스트 는 --헤드리스 와 함께만 쓴다")
        return 입력오류
    if a.헤드리스 and a.명령 == "돌기" and not a.평가기준일:
        print("입력 오류 — 헤드리스 측정 모드는 --평가기준일 이 있어야 한다(가정 파일의 날짜로 대신하지 않는다)")
        return 입력오류
    try:
        p = 판(폴더, 가정=a.가정, 국가=("US" if a.미국 else a.국가), 평가기준일=a.평가기준일, 재무기준일=a.재무기준일, 결산월=a.결산월,
              표기=a.표기, 종목=a.종목, 종가=a.종가, 해수=a.해수, 도구=a.도구,
              넣기방식=a.넣기방식, 붓기경보무시=a.붓기경보무시, 생성기=a.생성기, 배포지문=os.path.abspath(a.배포지문) if a.배포지문 else None, 상한초=a.상한분 * 60,
              표식인수=a.표식인수, 헤드리스=a.헤드리스, 백테스트=a.백테스트)
    except 입력문제 as e:
        print("입력 오류 — %s" % e)
        return 입력오류
    if a.명령 == "기록":
        try:
            줄 = 판단기록(p, a.단계, a.토큰, a.호출, a.초, a.기록자, a.모델, a.메모)
        except (입력문제, ValueError, TypeError) as e:
            print("입력 오류 — %s" % e)
            return 입력오류
        print("기록했다 — 판단구간 %s" % json.dumps(줄, ensure_ascii=False))
        return 통과
    if a.명령 == "상태":
        print(상태글(p, 단계들))
        return 통과
    if not os.path.isdir(p.도구):
        print("입력 오류 — 도구 폴더가 없다(회사 폴더에 키트가 펴져 있나): %s" % os.path.basename(p.도구))
        return 입력오류
    if a.헤드리스:
        막 = 헤드리스준비(p)
        if 막:
            print("입력 오류 — 헤드리스 측정 모드를 시작하지 않는다: %s" % 막)
            return 입력오류
    try:
        고른 = 고르기(단계들, [x.strip() for x in a.단계.split(",") if x.strip()] if a.단계 else None, a.부터, a.까지)
        모르는다시 = [x for x in a.다시 if x not in {s.이름 for s in 단계들}]
        if 모르는다시:
            raise 입력문제("--다시 의 모르는 단계: %s" % " · ".join(모르는다시))
    except 입력문제 as e:
        print("입력 오류 — %s" % e)
        return 입력오류
    for x in a.다시:                                                  # --다시 준 단계는 고른 것에 든다
        if x not in {s.이름 for s in 고른}:
            고른 = [s for s in 단계들 if s in 고른 or s.이름 == x]
    print("회차실행 — %s · %s · T %s · F %s · 결산월 %s · 단계 %d%s%s" % (p.표기, p.국가, p.T, p.F, p.결산월, len(고른), " (보기)" if a.보기 else "",
                                                                 " · 헤드리스 측정 모드(쌓기 끔 · 회사별 축적 %s/%s)" % (작업곳, 헤드리스캐시곳) if a.헤드리스 else ""))
    if a.명령 == "돌기" and not a.보기:                              # 1.7 A0-2 R0. AI 가 읽으라고 지시받는 문서 · 글자 수(정적 · 값 불변)
        try:
            import 읽기계측 as _읽                                       # noqa: PLC0415
            _읽.쓰기(p.폴더, os.path.join(p.폴더, 작업곳, "읽기계측.json"))
        except Exception as e:                                      # noqa: BLE001
            print("  경보 — 읽기계측을 남기지 못했다(%s)" % type(e).__name__)
    rc = 실행(p, 단계들, 고른, 다시=a.다시, 새로=a.새로, 엄격=a.엄격, 보기=a.보기, 잠금곳=a.잠금곳, 잠금대기=a.잠금대기)
    if a.헤드리스:
        헤드리스마침(p)
    return rc


if __name__ == "__main__":
    sys.exit(main())
