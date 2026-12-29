# -*- coding: utf-8 -*-
"""준비점검 — 이 컴퓨터에서 키트(ADDER)를 돌릴 준비가 됐는지 한 번에 본다.

    python -X utf8 스크립트/준비점검.py                       # 여섯 항목을 끝까지 보고 표 한 장
    python -X utf8 스크립트/준비점검.py --언어 en             # 영문 표 · 안내(templates/en)
    python -X utf8 스크립트/준비점검.py --설치                # 미비한 키(DART · SEC)를 하나씩 묻고 저장(터미널에서만 — 화면에 보이지 않는다)
    python -X utf8 스크립트/준비점검.py --저장 OPENDART_API_KEY   # 값 하나를 받아 저장(표준 입력 · getpass — 인자로 받지 않는다)
                                                              # 받는 이름: OPENDART_API_KEY · SEC_CONTACT_EMAIL · LAW_OC · ECOS_API_KEY · KOSIS_API_KEY

점검 여섯(멈추지 않고 끝까지 돈 뒤 표 한 장. 번호는 옛 열여덟 번호를 그대로 쓴다)
  ① 파이썬 ≥ 3.11(필수)  ② requests · openpyxl · formulas(필수. formulas 판이 고정 판과 다르면 경보를 붙인다. 없으면 키트 가상환경
  `~/.dcf캐시/venv` 를 만드는 세 줄을 안내한다)  ⑥ OPENDART_API_KEY(한국 회사면 필요)
  ⑦ SEC_CONTACT_EMAIL(미국 회사면 필요 · 없으면 한국 회사도 해외 동종이 빠진다)  ⑬ 쓰기 자리(이 폴더의 `_raw` · 공용 캐시 — 필수)
  ⑱ ADDER 훅(필수) — 갈래 발동 장부를 적는 플러그인 훅이 켜져 있는가. 훅은 이 도구를 부르는 Bash 호출 직전에 표지를 적는다
  (`발동장부.py` 「훅표지」). 이 프로세스가 뜨기 전 창(`발동장부설정.json` 「훅표지창_초」) 안의 표지가 없으면 미비다.
  플러그인 없이 돌리면 갈래를 다 돌린 뒤 조사관문에서야 막히므로 여기서 먼저 막는다. 클로드코드 밖(터미널)에서 돌리면
  훅이 돌 수 없어 「건너뜀」 으로 적고 막지 않는다(환경 변수 CLAUDECODE 로 가린다). 표지는 이 세션(CLAUDE_CODE_SESSION_ID)의 것만 센다.
  세션 값이 없으면 「확인못함」 으로 적고 막지 않는다(통과로 세지 않는다)
  ⑥ · ⑦ 은 하나만 있어도 통과다 — 다른 나라 회사는 처음 부를 때 다시 묻는다(「나중에」 는 `보류` 로 적는다).
  첫 시작 안내 — ⑥ · ⑦ 이 둘 다 없고 둘 다 「나중에」도 아니면 표 앞에 첫 시작 안내(대본 `첫시작`)를 띄우고
  종료 1(발견)로 멈춘다. 발급 · 설치 절차는 키트 폴더의 `시작하기_인증키.md`. 배포본에는 어떤 키도 넣지 않는다.

값을 적지 않는다 — 키 · 연락처의 값은 화면 · 로그 · `준비점검.json` 어디에도 쓰지 않는다(있음 · 길이 · 저장한 곳만). 네트워크는 쓰지 않는다.

내는 것 — 지금 폴더의 `_raw/준비점검.json`(`--곳` 으로 바꾼다): {형식 · 만든날 · 키트버전 · 언어 · 항목[{번호 · 이름 · 필수 · 상태 · 말}] · 보류 · 신호}.
  신호파일 목록(`신호파일.py`)에 들어 있어 자체검사 51 이 읽는다 — 신호 등급은 늘 「참고」(닫힘 판정을 막지 않는다). 날짜 키는 `만든날` 뿐이다.
종료 코드(키트 규약) — 0 통과 · 1 발견(필수 항목 미비) · 2 입력 오류.
"""
from __future__ import annotations

import argparse
import datetime
import getpass
import io
import importlib.util
import json
import os
import re
import sys
import tempfile
import time

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:                                    # noqa: BLE001
    pass
여기 = os.path.dirname(os.path.abspath(__file__))
키트 = os.path.dirname(여기)
if 여기 not in sys.path:
    sys.path.insert(0, 여기)
from 종료코드 import 통과, 발견, 입력오류  # noqa: E402

형식 = "준비점검/1"
번호글 = {1: "①", 2: "②", 6: "⑥", 7: "⑦", 13: "⑬", 18: "⑱"}
시작시각 = time.time()                               # 이 프로세스가 뜬 시각. ⑱ 은 이보다 앞서 훅이 적은 표지만 센다
필수번호 = (1, 2, 13, 18)
키이름 = {6: "OPENDART_API_KEY", 7: "SEC_CONTACT_EMAIL", 14: "LAW_OC", 16: "ECOS_API_KEY", 17: "KOSIS_API_KEY"}   # 14 · 16 · 17 은 --저장 만 받는다(점검 항목이 아니다)
키빠짐 = {6: "한국 회사를 볼 때 필요하다",
        7: "미국 회사를 볼 때 필요하다. 한국 회사 평가에서도 해외 동종(SEC 공시 유사기업)이 빠진다"}
안내문서 = "시작하기_인증키.md"
# ────────────────────────────────────────────────── 글

def 대본(언어="ko"):
    for l in (언어, "ko"):
        p = os.path.join(키트, "templates", l, "준비점검.json")
        if os.path.exists(p):
            with open(p, encoding="utf-8") as f:
                return json.load(f)
    raise FileNotFoundError("templates/%s/준비점검.json 이 없다" % 언어)


def 버전읽기():
    p = os.path.join(키트, "버전.json")
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except Exception:                                # noqa: BLE001
        return {}


def _항목(번호, 상태, 말="", 다음=None):
    return {"번호": 번호, "필수": 번호 in 필수번호, "상태": 상태, "말": 말, "다음": 다음}


# ────────────────────────────────────────────────── 점검 하나씩

# 키트 파이썬은 한 길이다. 키트 전용 가상환경(사용자 집 폴더 `.dcf캐시/venv`)이 있으면 그 파이썬, 없으면 python3 · python.
# 플러그인 훅(`hooks/키트파이썬.sh`)이 같은 자리를 먼저 보고, 세션 시작 훅이 평가 폴더의 Bash 명령 PATH 맨 앞에 그 폴더를 둔다.
# 시스템 · 홈브루 파이썬에 pip install 하지 않는다(홈브루는 PEP 668 로 막는다). ② 가 빠지면 이 가상환경을 만드는 명령을 낸다
def 키트가상환경():
    return os.path.join(os.path.expanduser("~"), ".dcf캐시", "venv")


def 가상환경파이썬(뿌리=None):
    뿌리 = 뿌리 or 키트가상환경()
    return os.path.join(뿌리, "Scripts", "python.exe") if os.name == "nt" else os.path.join(뿌리, "bin", "python")


def 가상환경인가(뿌리=None):
    뿌리 = os.path.realpath(뿌리 or 키트가상환경())
    return os.path.realpath(sys.prefix) == 뿌리


def _명령글(p):
    if os.name == "nt":
        return '"%s"' % p if " " in p else p
    import shlex                                     # noqa: PLC0415
    return shlex.quote(p)


def _이곳기준(p):
    """지금 폴더 아래면 상대 경로(사람이 읽기 쉽게), 아니면 절대 경로."""
    a = os.path.abspath(p)
    r = os.path.relpath(a, os.getcwd()) if os.path.splitdrive(a)[0] == os.path.splitdrive(os.getcwd())[0] else a
    return a if r.startswith("..") else r


def 설치명령():
    """키트 전용 가상환경을 만들고 패키지를 넣고 그 파이썬으로 준비점검을 다시 돌리는 세 줄. AI 가 그대로 따라 친다."""
    바탕 = getattr(sys, "_base_executable", None) if 가상환경인가() else None
    바탕 = 바탕 or sys.executable or ("python" if os.name == "nt" else "python3")
    v = 키트가상환경()
    vp = _명령글(가상환경파이썬(v))
    선택 = " ".join(이름 for 이름, _m, _뜻 in 선택패키지)
    return {"만들기": "%s -m venv %s" % (_명령글(바탕), _명령글(v)),
            "넣기": "%s -m pip install -r %s %s" % (vp, _명령글(_이곳기준(os.path.join(키트, "requirements.txt"))), 선택),
            "다시": "%s -X utf8 %s" % (vp, _명령글(_이곳기준(os.path.abspath(__file__)))),
            "가상파이썬": vp,
            "키트파이썬": vp if os.path.exists(가상환경파이썬(v)) else _명령글(sys.executable or "python3")}


def 외부관리():
    """지금 파이썬이 PEP 668 로 pip 를 막는가(가상환경 밖 · stdlib 곁 EXTERNALLY-MANAGED). 홈브루 · 데비안 파이썬."""
    if sys.prefix != getattr(sys, "base_prefix", sys.prefix):
        return False
    import sysconfig                                 # noqa: PLC0415
    try:
        return os.path.exists(os.path.join(sysconfig.get_path("stdlib"), "EXTERNALLY-MANAGED"))
    except Exception:                                # noqa: BLE001
        return False


def 가상길(필수없음=False):
    """pip 안내를 지금 파이썬이 아니라 키트 가상환경 세 줄로 내야 하는가. 가상환경이 아직 없고, 필수가 빠졌거나 지금 파이썬이 pip 를 막을 때."""
    return not os.path.exists(가상환경파이썬()) and (필수없음 or 외부관리())


def 점검_파이썬():
    v = sys.version_info
    글 = "%d.%d.%d" % (v[0], v[1], v[2]) + (" · 키트 가상환경" if 가상환경인가() else "")
    return _항목(1, "통과" if v >= (3, 11) else "미비", 글)


def _있나(모듈):
    try:
        return importlib.util.find_spec(모듈) is not None
    except Exception:                                # noqa: BLE001
        return False


선택패키지 = (("truststore", ("truststore",), "KIRS 리포트 인증서"), ("pymupdf", ("pymupdf", "fitz"), "PDF 글 뽑기 · 인쇄용 레터 PDF"))
필수패키지 = ("requests", "openpyxl", "formulas")       # formulas 는 L1 카드 2(H10)부터 필수다. 기본 사슬의 모델 점검과 엔진 = 워크북 대조가 쓴다


def 점검_패키지():
    """② 필수 셋(requests · openpyxl · formulas). 선택 둘(truststore · pymupdf)은 상태를 바꾸지 않고 말에 싣는다.
    맥 평가 폴더 venv 에 선택 패키지가 없어 KIRS 0건 · PDF 글 못 뽑음이 늦게 드러났다. 첫 실행에서 설치 줄을 보인다."""
    없음 = [m for m in 필수패키지 if not _있나(m)]
    선택없음 = [이름 for 이름, 모듈들, _뜻 in 선택패키지 if not any(_있나(m) for m in 모듈들)]
    말 = ("없음: " + " · ".join(없음)) if 없음 else ""
    if 선택없음 and not 없음:                         # 필수가 빠졌으면 ② 안내의 세 줄이 선택 셋까지 넣는다
        명 = 설치명령()
        설치 = "%s 뒤 %s" % (명["만들기"], 명["넣기"]) if 가상길() else "%s -m pip install %s" % (명["키트파이썬"], " ".join(선택없음))
        말 += "선택 없음: %s(%s). 설치: %s" % (" · ".join(선택없음), " · ".join(뜻 for 이름, _m, 뜻 in 선택패키지 if 이름 in 선택없음), 설치)
    elif 선택없음:
        말 += " / 선택 없음: %s" % " · ".join(선택없음)
    판말 = 수식판말() if "formulas" not in 없음 else ""
    if 판말.startswith("경보"):                         # 모델 점검 · 대조의 판정이 formulas 판에 기댄다
        말 += (" / " if 말 else "") + 판말
    return _항목(2, "미비" if 없음 else "통과", 말, 다음=2 if 없음 else None)


def 수식판말():
    """formulas 판이 requirements.txt 고정 판과 다르면 경보 글(같으면 판만). 모델 점검 · 대조의 판정이 해석기 판에 기댄다(L1 카드 2)."""
    try:
        import importlib.metadata as _md             # noqa: PLC0415
        판 = _md.version("formulas")
    except Exception:                                # noqa: BLE001
        return ""
    고정 = None
    try:
        for 줄 in io.open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "requirements.txt"), encoding="utf-8"):
            m = re.match(r"^\s*formulas\s*==\s*([0-9][^\s;#]*)", 줄)
            if m:
                고정 = m.group(1)
    except OSError:
        pass
    if 고정 and 판 != 고정:
        return "경보: formulas %s 이 고정 판 %s 과 다르다(키트 가상환경에 고정 판을 다시 설치한다)" % (판, 고정)
    return "formulas %s" % 판


def 키꼴(번호, 값):
    """키 · 연락처 꼴 — (맞나, 까닭). 값은 돌려주지 않는다."""
    if 번호 == 6:
        if len(값) != 40:
            return False, "길이 %d자 — 40자여야 한다" % len(값)
        if not re.fullmatch(r"[0-9A-Za-z]{40}", 값):
            return False, "영문 · 숫자 40자가 아니다"
        return True, ""
    if 번호 == 7:
        if "@" not in 값 or len(값) < 5 or " " in 값.strip():
            return False, "이메일 꼴이 아니다"
        return True, ""
    if 번호 in (14, 16, 17):                            # 꼴이 공개되지 않은 값 — 빈칸 · 공백 · 지나친 길이만 막는다
        if not 값 or re.search(r"\s", 값):
            return False, "빈칸이나 공백이 들어 있다"
        if len(값) > 200:
            return False, "길이 %d자 — 너무 길다" % len(값)
        return True, ""
    return True, ""


def 점검_키(번호, 보류=()):
    이 = 키이름[번호]
    v = os.environ.get(이) or ""
    if not v:
        if 이 in 보류:
            return _항목(번호, "보류", "없음 — 나중에 하기로 했다%s" % ("(해외 동종이 빠진다)" if 번호 == 7 else ""), 다음=번호)
        return _항목(번호, "선택없음", "없음 — %s" % 키빠짐[번호], 다음=번호)
    ok, 까닭 = 키꼴(번호, v.strip())
    if not ok:
        return _항목(번호, "미비", "저장돼 있으나 꼴이 틀렸다(%s)" % 까닭, 다음=번호)
    return _항목(번호, "통과", "저장됨(%d자)" % len(v.strip()))


def 첫시작막힘(항목들, 보류=()):
    """⑥ · ⑦ 이 둘 다 없고 둘 다 「나중에」 도 아니면 참 — 첫 시작 안내를 띄우고 종료 1 로 멈춘다(어느 나라 회사도 받을 수 없다)."""
    상 = {h["번호"]: h["상태"] for h in 항목들}
    return (상.get(6) == "선택없음" and 상.get(7) == "선택없음"
            and 키이름[6] not in 보류 and 키이름[7] not in 보류)


def 공용캐시():
    return os.environ.get("DCF_공용캐시") or os.environ.get("DCF_SHARED_CACHE") or os.path.join(os.path.expanduser("~"), ".dcf캐시")


def 점검_쓰기(곳):
    안됨 = []
    for 자리 in (os.path.join(곳, "_raw"), 공용캐시()):
        try:
            os.makedirs(자리, exist_ok=True)
            fd, p = tempfile.mkstemp(prefix="준비점검_", dir=자리)
            os.close(fd)
            os.remove(p)
        except Exception:                            # noqa: BLE001
            안됨.append(자리)
    return _항목(13, "미비" if 안됨 else "통과", ("쓸 수 없음: " + " · ".join(안됨)) if 안됨 else "", 다음=13 if 안됨 else None)


# ────────────────────────────────────────────────── 저장(값은 어디에도 찍지 않는다)

def rc줄바꾸기(경로, 이름, 값):
    """Mac/Linux — 셸 시작 파일 끝에 `export 이름='값'`(이미 있으면 같은 이름 줄을 모두 제자리에서 바꾼다. 줄을 지우지 않는다 —
    if/else 가지에 나뉜 줄을 지우면 셸 문법이 깨진다). 앞 들여쓰기는 그대로 둔다. 값 안의 작은따옴표는 '\\'' 로.
    파일이 없으면 주인만 읽고 쓰는 권한(0600)으로 새로 만든다. 있는 파일의 권한은 바꾸지 않는다."""
    줄 = "export %s='%s'\n" % (이름, 값.replace("'", "'\\''"))
    글 = ""
    있음 = os.path.exists(경로)
    if 있음:
        with open(경로, encoding="utf-8", errors="replace") as f:
            글 = f.read()
    줄들 = 글.splitlines(keepends=True)
    바꿈 = False
    for i, x in enumerate(줄들):
        m = re.match(r"(\s*)export\s+%s=" % re.escape(이름), x)
        if m:
            줄들[i] = m.group(1) + 줄
            바꿈 = True
    if not 바꿈:
        if 줄들 and not 줄들[-1].endswith("\n"):
            줄들[-1] += "\n"
        줄들.append(줄)
    if not 있음:
        os.close(os.open(경로, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600))
    with open(경로, "w", encoding="utf-8") as f:
        f.write("".join(줄들))
    return 경로


def _윈도우저장(이름, 값):
    """Windows — 사용자 환경 변수(HKCU\\Environment)에 쓰고 설정 바뀜을 알린다(setx 처럼, 값을 명령줄에 싣지 않는다)."""
    import winreg                                    # noqa: PLC0415
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment", 0, winreg.KEY_SET_VALUE) as k:
        winreg.SetValueEx(k, 이름, 0, winreg.REG_SZ, 값)
    try:
        import ctypes                                # noqa: PLC0415
        결 = ctypes.c_ulong()
        ctypes.windll.user32.SendMessageTimeoutW(0xFFFF, 0x001A, 0, "Environment", 0x0002, 5000, ctypes.byref(결))
    except Exception:                                # noqa: BLE001
        pass
    return "사용자 환경 변수"


def rc파일들(집=None, 셸=None):
    """Mac/Linux — 값을 쓸 셸 시작 파일들. 대화형 셸 파일 하나와, 대화형이 아닌 셸(헤드리스 `claude -p` · 에이전트 Bash)이 읽는 파일 하나.
    zsh: `.zshrc` + `.zshenv`(zsh 는 대화형이 아니어도 늘 `.zshenv` 를 읽는다).
    bash: `.bashrc` + 로그인 파일(`.bash_profile` · `.bash_login` 중 있는 첫 파일, 둘 다 없으면 `.profile`).
    로그인 파일을 새로 만들어 기존 `.profile` 을 가리지 않으려고, 있는 파일을 먼저 고른다."""
    집 = 집 or os.path.expanduser("~")
    셸 = 셸 if 셸 is not None else (os.environ.get("SHELL") or "")
    if 셸.endswith("zsh"):
        return [os.path.join(집, ".zshrc"), os.path.join(집, ".zshenv")]
    로그인 = next((os.path.join(집, n) for n in (".bash_profile", ".bash_login") if os.path.exists(os.path.join(집, n))),
                os.path.join(집, ".profile"))
    return [os.path.join(집, ".bashrc"), 로그인]


def 저장(이름, 값, rc경로=None):
    """값을 사용자 환경에 저장하고 지금 프로세스에도 넣는다 → 저장한 곳(글 · 파일 이름만). 값은 돌려주지 않는다.
    rc경로 를 주면 그 파일 하나에만 쓴다(시험용)."""
    if os.name == "nt" and rc경로 is None:
        곳 = _윈도우저장(이름, 값)
    else:
        곳 = " · ".join(os.path.basename(rc줄바꾸기(rc, 이름, 값)) for rc in ([rc경로] if rc경로 else rc파일들()))
    os.environ[이름] = 값
    return 곳


def 값받기(물음):
    if sys.stdin.isatty():
        return getpass.getpass(물음)
    return (sys.stdin.readline() or "").strip()


# ────────────────────────────────────────────────── 기록 · 표

def 이전보류(곳):
    p = os.path.join(곳, "_raw", "준비점검.json")
    try:
        with open(p, encoding="utf-8") as f:
            return list((json.load(f) or {}).get("보류") or [])
    except Exception:                                # noqa: BLE001
        return []


def 기록(곳, 항목들, 언어, 보류, 첫시작=False):
    글 = 대본(언어)
    신호 = []
    for h in 항목들:
        if h["상태"] in ("미비", "보류", "확인못함") or (h["상태"] == "선택없음" and h["번호"] in (6, 7)):
            신호.append({"출처": "준비점검", "종류": "준비", "대상": 글["항목"]["%d" % h["번호"]], "값": None, "문턱": None,
                       "글": "%s %s — %s" % (번호글[h["번호"]], 글["항목"]["%d" % h["번호"]], h["말"] or h["상태"]), "등급": "참고"})
    d = {"형식": 형식, "만든날": datetime.date.today().isoformat(), "키트버전": 버전읽기().get("ADDER"), "언어": 언어,
         "항목": [{"번호": h["번호"], "이름": 글["항목"]["%d" % h["번호"]], "필수": h["필수"], "상태": h["상태"], "말": h["말"]} for h in 항목들],
         "보류": sorted(set(보류)), "첫시작": bool(첫시작), "신호": 신호}
    p = os.path.join(곳, "_raw", "준비점검.json")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
    return p, d


def _폭(글):
    import unicodedata                               # noqa: PLC0415
    return sum(2 if unicodedata.east_asian_width(c) in ("W", "F") else 1 for c in 글)


def _채움(글, 폭):
    return 글 + " " * max(1, 폭 - _폭(글))


def _안내(글, 키):
    """대본 안내 글. 「{만들기}」 · 「{넣기}」 · 「{다시}」 · 「{가상파이썬}」 · 「{키트파이썬}」 자리에 이 컴퓨터의 명령을 넣는다."""
    t = 글["안내"].get("%s" % 키, "")
    if "{" in t:
        for k, v in 설치명령().items():
            t = t.replace("{%s}" % k, v)
    return t


def 표(항목들, 언어, 첫시작=False):
    글 = 대본(언어)
    v = 버전읽기().get("ADDER", "?")
    필 = [h for h in 항목들 if h["필수"]]
    선 = [h for h in 항목들 if not h["필수"]]
    줄 = ["%s  %s  ADDER v%s            %s %d/%d · %s %d/%d" % (
        글["제목"], datetime.date.today().isoformat(), v, "필수" if 언어 == "ko" else "required", sum(h["상태"] == "통과" for h in 필), len(필),
        "선택" if 언어 == "ko" else "optional", sum(h["상태"] == "통과" for h in 선), len(선))]
    if 첫시작:
        줄 += list(글.get("첫시작") or [])
    줄 += ["%s %s" % (번호글[h["번호"]], _안내(글, h["다음"])) for h in 항목들 if h.get("첫머리")]
    for h in 항목들:
        이 = 글["항목"]["%d" % h["번호"]]
        상 = 글["상태말"].get(h["상태"], h["상태"])
        줄.append("%s %s%s%s" % (번호글[h["번호"]], _채움(이, 30), 상, (" — " + h["말"]) if h["말"] else ""))
    다음 = [h for h in 항목들 if h.get("다음") and h["상태"] in ("미비", "보류", "선택없음", "확인못함") and (h["필수"] or h["번호"] in (6, 7, 18))]
    if not 다음:
        줄.append(글["다음"]["없음"])
    else:
        줄.append(글["다음"]["있음"])
        for h in 다음:
            줄.append("  %s %s" % (번호글[h["번호"]], _안내(글, h["다음"])))
    return "\n".join(줄)


def 쌓기줄(언어="ko"):
    """공용 캐시에 쌓인 자료의 한 줄과, 회차 둘 이상 이어 실패한 쌓기의 알림을 낸다(알림 목록, 한 줄). 알림은 표의 첫 줄에 선다."""
    if 언어 != "ko":
        return [], None
    try:
        import 쌓기                                      # noqa: PLC0415
        return 쌓기.이어실패(), 쌓기.쌓인글()
    except Exception:                                # noqa: BLE001 (준비점검은 이것 때문에 멈추지 않는다)
        return [], None


def 점검_훅(시작=None, 환경=None, 곳=None, 언어="ko"):
    """⑱ — ADDER 플러그인 훅이 켜져 있나. 근거는 훅이 이 도구를 부르는 Bash 호출 직전에 적는 표지(`발동장부.훅켜짐`).
    클로드코드 밖이면 훅이 돌 수 없으므로 「건너뜀」(필수에서 뺀다 · 막지 않는다). 이 세션의 표지만 센다(환경 변수 CLAUDE_CODE_SESSION_ID).
    세션 값이 없으면 「확인못함」(통과가 아니다 · 필수에서 빼고 다음 할 일에 싣는다)."""
    환경 = os.environ if 환경 is None else 환경
    말 = 대본(언어).get("훅말") or 대본("ko")["훅말"]
    if not 환경.get("CLAUDECODE"):
        h = _항목(18, "건너뜀", 말["건너뜀"])
        h["필수"] = False
        return h
    세션 = (환경.get("CLAUDE_CODE_SESSION_ID") or "").strip()
    if not 세션:                                     # 세션을 못 가리면 남의 세션 표지로 통과할 수 있다. 통과시키지 않되 막지도 않는다(거짓 막힘 쪽이 더 크다)
        h = _항목(18, "확인못함", 말["확인못함"], 다음="18확인못함")
        h["필수"] = False
        return h
    import 발동장부                                   # noqa: PLC0415
    설정 = 발동장부.설정읽기()
    켜짐, _ = 발동장부.훅켜짐(시작시각 if 시작 is None else 시작, float(설정.get("훅표지창_초", 120)), 세션, 곳)
    return _항목(18, "통과" if 켜짐 else "미비", 말["통과" if 켜짐 else "꺼짐"], 다음=None if 켜짐 else 18)


def 점검(곳=".", 보류=(), 언어="ko"):
    훅 = 점검_훅(언어=언어)
    return [점검_파이썬(), 점검_패키지(), 점검_키(6, 보류), 점검_키(7, 보류), 점검_쓰기(곳), 훅]


def main(argv=None):
    ap = argparse.ArgumentParser(allow_abbrev=False, description="키트(ADDER) 준비 점검 — 여섯 항목 · 값은 적지 않는다(발급 안내: 시작하기_인증키.md)")
    ap.add_argument("--언어", default="ko", choices=("ko", "en"))
    ap.add_argument("--조용히", action="store_true", help="표 대신 한 줄 요약")
    ap.add_argument("--설치", action="store_true", help="미비한 키를 하나씩 묻고 저장(터미널에서만)")
    ap.add_argument("--저장", choices=sorted(키이름.values()), help="값 하나를 표준 입력으로 받아 저장")
    ap.add_argument("--곳", default=".", help="`_raw/준비점검.json` 을 둘 폴더(기본 지금 폴더)")
    ap.add_argument("--json", action="store_true", help="표 대신 준비점검.json 내용을 찍는다")
    a = ap.parse_args(argv)
    try:
        글 = 대본(a.언어)
    except Exception as e:                           # noqa: BLE001
        print("입력 오류 — %s" % e)
        return 입력오류
    곳 = os.path.abspath(a.곳)
    보류 = 이전보류(곳)

    if a.저장:
        번 = [k for k, v in 키이름.items() if v == a.저장][0]
        값 = 값받기(글["저장"]["물음"]).strip()
        if not 값:
            보류.append(a.저장)
            print(글["저장"]["보류"])
        else:
            ok, 까닭 = 키꼴(번, 값)
            if not ok:
                print(글["저장"]["꼴틀림"].format(까닭=까닭))
                return 입력오류
            곳글 = 저장(a.저장, 값)
            보류 = [x for x in 보류 if x != a.저장]
            print(글["저장"]["됨"].format(곳=곳글))
        값 = None

    항목들 = 점검(곳, 보류=보류, 언어=a.언어)
    if a.설치 and sys.stdin.isatty():
        for 번 in (6, 7):
            if next(h for h in 항목들 if h["번호"] == 번)["상태"] == "통과":
                continue
            print("\n" + 글["안내"]["%d" % 번])
            값 = getpass.getpass(글["저장"]["물음"]).strip()
            if not 값:
                보류.append(키이름[번])
                print(글["저장"]["보류"])
                continue
            ok, 까닭 = 키꼴(번, 값)
            if not ok:
                print(글["저장"]["꼴틀림"].format(까닭=까닭))
                continue
            곳글 = 저장(키이름[번], 값)
            보류 = [x for x in 보류 if x != 키이름[번]]
            print(글["저장"]["됨"].format(곳=곳글))
            값 = None
        항목들 = 점검(곳, 보류=보류, 언어=a.언어)
    막힘 = 첫시작막힘(항목들, 보류)
    실패들, 쌓인 = 쌓기줄(a.언어)
    if not a.json and 실패들:
        print("\n".join(실패들))
    p, d = 기록(곳, 항목들, a.언어, 보류, 첫시작=막힘)
    if a.json:
        print(json.dumps(d, ensure_ascii=False, indent=2))
    elif a.조용히:
        필 = [h for h in 항목들 if h["필수"]]
        print("준비점검 — 필수 %d/%d · 선택 %d/%d · %s%s" % (sum(h["상태"] == "통과" for h in 필), len(필),
              sum(h["상태"] == "통과" for h in 항목들 if not h["필수"]), sum(1 for h in 항목들 if not h["필수"]), p,
              (" · 첫 시작 — 인증키가 하나도 없다(%s)" % 안내문서) if 막힘 else ""))
    else:
        print(표(항목들, a.언어, 첫시작=막힘))
        if 쌓인:
            print(쌓인)
    return 발견 if (막힘 or any(h["필수"] and h["상태"] != "통과" for h in 항목들)) else 통과


if __name__ == "__main__":
    sys.exit(main())
