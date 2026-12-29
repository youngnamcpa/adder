# -*- coding: utf-8 -*-
"""판단모형: 규칙표(`판단규칙표.json`)의 카드를 가정 · 원천 · 도구 산출에 결정론으로 대어 값을 내고 장부에 적는다.

  python 스크립트/판단모형.py 가정.json            # 보기. 카드별 결과표를 찍고 아무것도 쓰지 않는다
  python 스크립트/판단모형.py 가정.json --적용     # 덮어쓰기 · 사람 값이 없는 칸만 가정에 쓰고 _raw/판단모형장부.json 을 쓴다
  python 스크립트/판단모형.py 가정.json --장부만   # 가정은 쓰지 않고 장부만 지금 가정 · 재료로 다시 잰다(적용전은 앞 장부에서 잇는다)
  python 스크립트/판단모형.py 가정.json --대사     # 공개 문구를 틀로 다시 짓고, 문구 속 숫자를 엔진 · 가정 값과 맞댄다
  python 스크립트/판단모형.py 가정.json --낼 표.json  # 보기 결과를 파일로도 낸다

판단값은 규칙표에만 있다. 이 파일은 규칙 이름에 붙은 셈법만 가진다(문턱 · 배율 · 선택지 기본은 규칙표에서 읽는다).
쓰는 칸
  카드의 `쓰기` 가 「가정칸」 인 카드만 쓴다. 가정 `판단모형.덮어쓰기.<번호>` 가 있으면 쓰지 않는다(덮어씀).
  칸의 근거 글이 사람 답(「사람 답」 · 「멈춤 답」 · `_raw/사람답/`)을 가리키면 그 칸은 쓰지 않는다(사람 값 우선). 둘 다 차이를 경보한다.
  쓰기는 고정점까지 되풀이한다(앞 카드가 쓴 값이 뒤 카드의 입력이 되므로). 장부는 마지막 바퀴(쓸 것이 없는 바퀴)에서 짓는다.
  한 판단 두 칸: 구조 선언이 두 구간을 같게 두라고 하면(`같음선언` — `구조.할인.영구WACC = 예측과같음`) 앞 구간 칸을 쓸 때 짝 구간 칸에도
  같은 값을 쓴다. 규칙 값이면 짝 칸도 맡은 칸이 되고, 덮어쓰기 · 사람 값이면 앞 칸의 사람 값을 짝 칸에 옮긴다. 「따로」 면 앞 칸만 쓴다.
  βU 현금보정 표식: J21 은 `구조.할인.베타현금보정` 칸을 쓰지 않는다. βU 를 쓰면 βU 표 재료의 그 경로 `현금보정`(후 · 전)을 근거 10 의
  지금 값 글에 기계 표식(`[현금보정: 후]`)으로 단다. 표식의 뜻은 엔진 `구조.현금보정판정` 이 βU 의 출처로 그때그때 정한다(규칙이 쓴 βU 면
  이 기계 표식, 사람 · 설계도가 정한 βU 면 적힌 칸). 그래서 사람이 뒤에 βU 를 정해도 규칙 표식이 남지 않고 실행 순서와 무관하다.
장부(`판단모형장부/1`) 줄 하나
  규칙 · 규칙표판 · 규칙표해시 · 도구판 · 입력(규칙이 읽은 키와 값 · `_raw` 파일 해시) · 입력해시 · 결과(판정 · 값 · 맡은칸) · 적용 ·
  사람칸 · 차이 · 문구값 · 문구 · 근거강도 · 시각.
모형 닫힘 확인(`다시재기`) 은 읽을 때마다 다시 잰다. 규칙표 판 · 해시가 키트 사본 밖 배포 지문(adder 플러그인 뿌리의 `배포지문.json`.
  찾는 순서는 `배포지문` 함수 설명)과 같고, 장부의 규칙표 · 도구 해시가 지금 파일과 같고,
  지금 재료로 다시 모은 입력해시가 같고, 규칙을 다시 돌린 결과가 장부 결과 · 가정 칸 값과 같아야 한다(상대오차 1e-9). 덮어쓴 칸 · 사람 값
  칸 · 재료 없음 · 확인 불가 멈춤 결과는 모형 닫힘이 아니다. `닫힘판정.py` 가 부른다.
재료 지문: 카드 `재료지문` 의 _raw 파일은 발동장부의 갈래 종료 지문과 같을 때만 입력으로 받는다(꾸민 재료로 모형 닫힘을 세우는 길을 막는다).
  J21 은 C2 요약이 없으면 C2 조립기 산출 `_raw/peers/βU_*.json` 을 같은 지문 규칙으로 받는다(발동장부설정 「덧지문」 이 C2 종료 때 지문을 남긴다).
사람 값: 근거 글의 사람 답 표시 · 멈춤기록 사람 답 대상 · 넘긴 몫 장부의 사람 사유 · 사람근거 · 카드에 닿는 검토 의견의 사람 닫힘을 모두 본다.
  규칙이 칸을 쓰면 그 줄의 근거 글도 규칙 문구로 바꾼다(근거와 값이 어긋나지 않게).
해자 · 사이클(Q3 · Q4): 가정 `판단모형.사람답.해자 · 사이클` = {"답", "근거": "_raw/사람답/<파일>"}. 칸이 있을 때만 M-목표마진이 목표 영업이익률
  경로를 셈한다(칸이 없으면 보이기만 · 옛 동작). 카드 쓰기는 가정칸이지만 `가정칸대상` 사이클이라 완결 사이클 평균이 선 사이클 회사만 쓴다(`카드쓰기`).
  완결 사이클이 없는 사이클 회사는 `영구열대상` 으로 영구기간 열만 쓴다(관측 전 해 매출가중 정상 · 1.3.1 D3).
  경로는 판매단가로만 맞춘다. 닿지 못하면 원가 비율 줄을 옮기지 않고 결과 이익률을 쓴다(1.5.0 · `원가율안옮김`). 1.4 까지의 판이 지은 가정은 옛 셈 그대로다.
  M-결과순서는 목표 영업이익률의 시나리오 순서를 본다. 목표에 맞추느라 뒤집힌 원가율은 받아들이지 않고 멈춘다(1.5.0 · 카드 `닿는글` 로 그 R-35 줄만 닿는다).
  답은 사람 답 파일로만 받고 파일 해시를 입력에 적는다.
근거 범위 관문: 쓰려는 값이 E 동인진단(`_raw/동인진단.json`)의 그 판단 칸 범위 밖이면 쓰지 않는다. 적용 「범위 밖 권장만」 · 「일부 범위 밖」.
공시 · 법령 칸: 근거 첫 칸이 [공시] · [법령] 이고 접수번호가 적힌 칸(`공시칸인가`)은 쓰지 않는다. 적용 「공시 값 우선」 · 「일부 공시 값 우선」.
회사 전망 칸: 처분 「반영」 인 칸(`본선넘김.지킨열`)도 쓰지 않는다. 적용 「전망 값 우선」 · 「일부 전망 값 우선」. M-목표마진은 판가 줄을 지킨 열을 근거리 해처럼 두고 뒤 열부터 목표로 간다. 지킨 원가 비율 줄은 그 줄만 빼고 맞춘다.
투자자 모드(가정 `메타.모드`): `갈래찾기` 가 넘긴 몫 줄 · 경보를 카드나 네 질문으로 보내고(카드 닿는칸 · 닿는검토, 다음 규칙표
  `투자자.문항갈래`), `투자자판정` 이 모형 · 정하지 못함 · 멈춤 · 사람 값 · 확인 실패 · 카드 없음으로 가른다. `--멈춤문항` 이 네 질문을 찍는다.
「ADDER 가 정한 것」(`정한것요약` · `--정한것`): 장부 줄마다 누가 정했나와 값 영향. `--적용` 이 줄마다 `적용전`(규칙을 대기 전 값)을 남기고
  값 영향은 그 카드의 칸만 적용전으로 돌린 엔진 기준 주당가치와 지금 값의 차다. 레터 부록 E · 투자자 듀엣 · 워크북 18번이 같은 함수를 부른다.
  문구 · 문구값 · 판정 · 경보는 장부 글이 아니라 지금 가정으로 규칙을 다시 돌린 것이다(엔진 결과가 든 글이 장부를 쓴 때의 값에 머물지 않게.
  레터 게이트 ⑦ 이 같은 함수로 다시 풀어 레터 글과 맞댄다).
`--장부만`: 사슬의 「판단장부」 단계가 다시맞춤 · 넣기 · 신호 · 모순앞 뒤에 부른다. 판단모형 적용(B2 차례 맨 앞) 뒤에 가정과 재료가 바뀌어도
  장부의 입력해시 · 결과 · 문구가 최종 가정과 같게 한다. 이 가정의 장부가 없으면 쓰지 않는다.
도구판은 이 파일과 규칙이 셈을 빌리는 정상화.py · 엔진/민감도.py · 닫힘판정.py 의 해시다.
`--대사` 는 (1) 장부 문구를 규칙표 틀과 장부 문구값으로 다시 지어 글자 그대로 같은지 (2) 문구 속 숫자가 카드 `대사` 원천(엔진 결과 · 가정)과
  표시 자릿수 안에서 같은지 본다. 레터 · 듀엣 · 워크북에 실린 문구 대조는 이 판에 없다.
한계: 로컬 파일은 모두 꾸밀 수 있다. 마지막 확인은 부록 E 의 규칙표 해시를 공개 배포 지문(저장소 배포 판 기록)과 사람이 대조하는 것이다.
종료 코드: 0 통과 · 1 대사 어긋남 · 2 입력 오류
"""
import argparse
import contextlib
import copy
import datetime
import glob
import hashlib
import io
import json
import math
import os
import re
import statistics
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:                                    # noqa: BLE001
    pass
여기 = os.path.dirname(os.path.abspath(__file__))
if 여기 not in sys.path:
    sys.path.insert(0, 여기)
from 종료코드 import 통과, 발견, 입력오류                # noqa: E402
import 미사용                                              # noqa: E402

규칙표경로 = os.path.join(여기, "판단규칙표.json")
경보문턱경로 = os.path.join(여기, "판단경보문턱.json")
장부이름 = "판단모형장부.json"
장부형식 = "판단모형장부/1"
배포지문이름 = "배포지문.json"
시나리오들 = ("비관", "기준", "낙관")
허용 = 1e-9
_사람말 = re.compile(r"사람 답|멈춤 답|사람답/")


# ── 해시 · 경로 ──────────────────────────────────────────

def 정규해시(x):
    return hashlib.sha256(json.dumps(x, sort_keys=True, ensure_ascii=False, separators=(",", ":"), default=str)
                          .encode("utf-8")).hexdigest()[:16]


def 규칙표읽기(경로=None):
    p = 경로 or 규칙표경로
    표 = json.load(io.open(p, encoding="utf-8"))
    return 표, 정규해시(표)


도구파일 = ("판단모형.py", "정상화.py", os.path.join("엔진", "민감도.py"), "닫힘판정.py")   # 규칙이 셈을 빌리는 파일. 하나라도 바뀌면 모형 닫힘이 깨진다


def 도구해시():
    h = hashlib.sha256()
    for 이름 in 도구파일:
        with io.open(os.path.join(여기, 이름), "rb") as f:
            h.update(이름.encode("utf-8") + b"\0" + f.read().replace(b"\r\n", b"\n"))
    return h.hexdigest()[:16]


명시배포지문 = None   # 개발 · 회귀 전용. `--배포지문 <경로>` 로만 선다(협업/회귀.py 가 준다)


def 명시받기(경로):
    """다른 도구(레터 · 레터게이트 · 넘긴몫 · 회차실행)가 받은 `--배포지문` 을 이 모듈에 넘긴다(같은 프로세스의 모형 닫힘 · ㉒ 가 쓴다)."""
    global 명시배포지문
    if 경로:
        명시배포지문 = 경로


def 설치기록곳들():
    """Claude Code 의 플러그인 설치 기록 파일 후보. CLAUDE_CONFIG_DIR 이 있으면 그 아래, 없으면 ~/.claude 아래의
    plugins/installed_plugins.json · 옛 plugins/installed_plugins_v2.json."""
    뿌리 = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude")
    return [os.path.join(뿌리, "plugins", n) for n in ("installed_plugins.json", "installed_plugins_v2.json")]


def _설치항목들(d):
    """설치 기록에서 (키, 항목) 을 꺼낸다. 최상위 꼴을 모를 때도 방어적으로 읽는다.
    꼴: {"plugins": {"adder@마켓": [항목 …] 또는 항목}} · {"adder@마켓": …} · [항목(키는 name · plugin · id)]. 항목 칸 installPath · lastUpdated · version · scope."""
    낸 = []
    if isinstance(d, dict) and isinstance(d.get("plugins"), (dict, list)):
        d = d["plugins"]
    if isinstance(d, dict):
        for 키, v in d.items():
            for x in (v if isinstance(v, list) else [v]):
                if isinstance(x, dict):
                    낸.append(("%s" % 키, x))
    elif isinstance(d, list):
        for x in d:
            if isinstance(x, dict):
                낸.append(("%s" % (x.get("plugin") or x.get("name") or x.get("id") or ""), x))
    return 낸


def 설치뿌리():
    """설치 기록에 적힌 adder 플러그인 설치 경로 하나(키 `adder@<마켓>`). 여럿이면 lastUpdated · version 이 가장 늦은 것. 돌려줌: (경로 · None, 까닭)."""
    판들, 본 = [], []
    for p in 설치기록곳들():
        try:
            d = json.load(io.open(p, encoding="utf-8"))
        except (OSError, ValueError):
            continue
        본.append(p)
        for 키, x in _설치항목들(d):
            if 키.split("@")[0] != "adder" or not isinstance(x.get("installPath"), str):
                continue
            판들.append(("%s" % (x.get("lastUpdated") or x.get("installedAt") or ""), "%s" % (x.get("version") or ""), x["installPath"]))
    if not 본:
        return None, "설치 기록 %s 이 없다" % " · ".join(설치기록곳들())
    if not 판들:
        return None, "설치 기록에 adder 가 없다"
    return sorted(판들)[-1][2], "설치 기록"


찾는스크립트곳 = None   # 시험 전용. 스크립트 자리를 바꿔 본다(없으면 이 파일의 자리)


def _adder뿌리(뿌리):
    """뿌리가 adder 플러그인 뿌리(`.claude-plugin/plugin.json` 의 name 이 adder)이고 `배포지문.json` 이 있는가."""
    return bool(뿌리) and _플러그인이름판(뿌리)[0] == "adder" and os.path.isfile(os.path.join(뿌리, 배포지문이름))


def 배포뿌리(스크립트곳=None):
    """명시 인자가 없을 때 adder 플러그인 뿌리를 찾는다. 돌려줌: (뿌리 · None, 갈래, 본 자리 목록).
    순서 (1) 플러그인 뿌리 환경변수 CLAUDE_PLUGIN_ROOT (2) 스크립트 자리: 키트가 펴진 사본이 아니면(키트에 `키트펴기.json` 없음) 키트의 부모
    (설치본 · `--plugin-dir`) (3) 평가 폴더 사본: 펴진 사본이면 `키트펴기.json` 「원본」(펴 온 플러그인 키트)의 부모 (4) Claude Code 설치 기록.
    (2) 와 (3) 은 함께 서지 않는다. 펴진 사본의 부모 폴더는 보지 않는다."""
    키트곳 = os.path.dirname(os.path.abspath(스크립트곳 or 찾는스크립트곳 or 여기))
    본 = []
    v = os.environ.get("CLAUDE_PLUGIN_ROOT")
    if v:
        본.append("플러그인 뿌리 환경변수")
        if _adder뿌리(v):
            return os.path.abspath(v), "플러그인 뿌리 환경변수", 본
    펴기기록 = os.path.join(키트곳, "키트펴기.json")
    if not os.path.isfile(펴기기록):
        본.append("스크립트 자리")
        if _adder뿌리(os.path.dirname(키트곳)):
            return os.path.dirname(키트곳), "스크립트 자리", 본
    else:
        본.append("평가 폴더 사본(키트펴기 원본)")
        try:
            원 = json.load(io.open(펴기기록, encoding="utf-8")).get("원본")
        except (OSError, ValueError, AttributeError):
            원 = None
        if isinstance(원, str) and _adder뿌리(os.path.dirname(os.path.abspath(원))):
            return os.path.dirname(os.path.abspath(원)), "평가 폴더 사본", 본
    뿌리, 까닭 = 설치뿌리()
    본.append("설치 기록")
    if 뿌리:
        return 뿌리, "설치 기록", 본
    본[-1] = "설치 기록(%s)" % 까닭
    return None, None, 본


def 배포지문(회차=None):
    """키트 사본 밖 배포 지문. 돌려줌: (지문 dict · None, 출처 글, 표시 글).
    찾는 순서. (가) 명시 인자 `--배포지문 <경로>`(개발 · 회귀) (나) 그 밖은 `배포뿌리` 가 찾은 adder 플러그인 뿌리의 `배포지문.json`
    (플러그인 뿌리 환경변수 · 스크립트 자리 · 평가 폴더 사본의 원본 · 설치 기록 차례).
    회차 폴더 안의 파일은 받지 않는다. 한계: 로컬 파일은 모두 꾸밀 수 있다. 마지막 확인은 부록 E 의 규칙표 해시를 공개 배포 지문과 사람이 대조하는 것이다."""
    if 명시배포지문:
        q, 갈래, 표시 = os.path.abspath(명시배포지문), "명시 인자", "명시 인자"
    else:
        뿌리, 갈래, 본 = 배포뿌리()
        if not 뿌리:
            return None, ("배포 지문 확인 못 함(본 자리: %s). 플러그인을 설치(/plugin install adder)하거나 /adder:키트갱신 으로 키트를 새 판으로 편 뒤 "
                          "판단모형.py --적용 을 다시 돌린다" % " · ".join(본)), None
        q = os.path.join(뿌리, 배포지문이름)
        _, 판 = _플러그인이름판(뿌리)
        표시 = "%s · adder %s" % ("설치 기록" if 갈래 == "설치 기록" else "플러그인 뿌리", 판 or "판 모름")
    회 = os.path.realpath(회차) if 회차 else None
    rq = os.path.realpath(q)
    if 회 and rq.startswith(회 + os.sep):
        return None, "배포 지문 확인 못 함(%s 가 회차 안이다)" % 갈래, None
    try:
        d = json.load(io.open(q, encoding="utf-8"))
    except (OSError, ValueError):
        return None, ("배포 지문 확인 못 함(%s 의 %s 를 못 읽었다). /adder:키트갱신 · 플러그인 갱신 뒤 다시 돌린다" % (갈래, 배포지문이름)), None
    if not (isinstance(d, dict) and isinstance(d.get("판단규칙표"), dict)):
        return None, "배포 지문 확인 못 함(%s 의 꼴이 다르다)" % 갈래, None
    return d, "%s(%s)" % (갈래, q), 표시


def _플러그인이름판(뿌리):
    try:
        d = json.load(io.open(os.path.join(뿌리, ".claude-plugin", "plugin.json"), encoding="utf-8"))
    except (OSError, ValueError):
        return None, None
    return (d.get("name"), d.get("version")) if isinstance(d, dict) else (None, None)


def 규칙표배포확인(표, 표해시, 회차=None):
    """지금 규칙표 판 · 해시가 배포 지문과 같은가. 돌려줌: (참거짓, 까닭)."""
    d, 출처, _ = 배포지문(회차)
    if not d:
        return False, 출처
    기 = d["판단규칙표"]
    if 기.get("판") != 표.get("판") or 기.get("해시") != 표해시:
        return False, "규칙표 판 %s · 해시 %s 가 배포 지문 판 %s · 해시 %s 와 다르다(%s)" % (
            표.get("판"), 표해시, 기.get("판"), 기.get("해시"), 출처)
    return True, 출처


def 규칙표문장(판, 해시, 같음, 회차=None):
    """레터 부록 E 에 싣는 문장. 지문을 찾은 길(명시 인자 · 설치 기록과 플러그인 판)을 함께 싣는다. 로컬 경로는 싣지 않는다."""
    표시 = 배포지문(회차)[2] or "확인 못 함"
    return "판단 규칙표 판 %s · 확인 번호 %s이고, 공개된 배포 기록(%s)과 %s." % (판, 해시[:12], 표시, "같습니다" if 같음 else "다릅니다")   # 쉬운 말


def 한계문장(판):
    """부록 E 의 한계 문장과 사람이 대조할 공개 위치."""
    try:
        저장소 = json.load(io.open(os.path.join(os.path.dirname(여기), "버전.json"), encoding="utf-8")).get("저장소") or "확인 불가"
    except (OSError, ValueError):
        저장소 = "확인 불가"
    return ("내 컴퓨터의 파일은 누구든 고칠 수 있습니다. 마지막 확인은 위 규칙표 확인 번호를 공개된 배포 기록과 사람이 견주어 보는 것입니다. "
            "견줄 곳은 깃허브 %s 저장소의 배포 기록(규칙표 판 %s 이 실린 판의 adder/배포지문.json)입니다." % (저장소, 판))


def 파일해시(p):
    try:
        with io.open(p, "rb") as f:
            return hashlib.sha256(f.read()).hexdigest()[:16]
    except OSError:
        return None


class _없음:
    def __repr__(self):
        return "없음"


없음 = _없음()


def 얻기(d, 자리):
    for k in 자리:
        if isinstance(d, dict) and k in d:
            d = d[k]
        else:
            return 없음
    return d


def 놓기(d, 자리, v):
    for k in 자리[:-1]:
        d = d.setdefault(k, {})
    d[자리[-1]] = v


# 한 판단을 두 칸에 같이 쓰는 구조 선언(종류 전체). (선언 칸, 같다는 값, 선언이 없을 때의 값(엔진 구조 기본), 앞 구간, 짝 구간).
# 선언 값이 「같다는 값」 이면 앞 구간의 칸을 쓸 때 짝 구간의 같은 이름 칸에도 같은 값을 쓴다(엔진 `구조확인` 이 두 구간이 같기를 요구한다)
같음선언 = ((("구조", "할인", "영구WACC"), "예측과같음", "예측과같음", ("WACC", "예측기간"), ("WACC", "영구기간")),)


def 짝칸(가정, 자리):
    """앞 구간 칸 자리 → 같은 값을 받아야 할 짝 칸 자리 목록. 선언이 「따로」 거나 짝 구간 블록이 없으면 빈 목록."""
    자리 = list(자리)
    낸 = []
    for 선언, 같음값, 기본값, 앞, 짝 in 같음선언:
        if len(자리) != len(앞) + 1 or tuple(자리[:len(앞)]) != 앞:
            continue
        값 = 얻기(가정, 선언)
        if (기본값 if 값 is 없음 or 값 in (None, "") else 값) != 같음값:
            continue
        if isinstance(얻기(가정, 짝), dict):
            낸.append(list(짝) + [자리[-1]])
    return 낸


def 수(x):
    if isinstance(x, bool) or x is None or x is 없음:
        return None
    if isinstance(x, (int, float)):
        return float(x) if math.isfinite(x) else None
    return None


def 같은가(a, b):
    """규칙 결과 · 가정 칸 비교. 숫자는 상대오차 1e-9, 나머지는 그대로."""
    if isinstance(a, dict) and isinstance(b, dict):
        return set(a) == set(b) and all(같은가(a[k], b[k]) for k in a)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(같은가(x, y) for x, y in zip(a, b))
    na, nb = 수(a), 수(b)
    if na is not None and nb is not None:
        return math.isclose(na, nb, rel_tol=허용, abs_tol=1e-12)
    if a is 없음 or b is 없음:
        return a is b
    return a == b


# ── 문구 ────────────────────────────────────────────────

_자리표 = re.compile(r"\{([^{}:]+):([^{}]+)\}")


def 꼴(v, 형):
    if 형 == "글":                                     # 글 자리는 화면말로(「추세B」 · 「현행」 같은 내부 값은 문구값에 그대로 남는다)
        return "확인 불가" if v is None or v is 없음 else _화면값("%s" % v)
    n = 수(v)
    if n is None:
        return "확인 불가"
    if 형 in ("증감1", "증감2"):                         # 증가율을 일상어로(괄호 음수 대신 「3.0% 줄어듦」)
        t = "%.*f%%" % (int(형[2]), abs(n) * 100)
        if t.strip("0.%") == "":
            return "%s 그대로" % t
        return "%s %s" % (t, "줄어듦" if n < 0 else "늘어남")
    if 형 in ("%1", "%2"):
        t = "%.*f%%" % (int(형[1]), abs(n) * 100)
    elif 형 in ("f1", "f2", "f3"):
        t = "%.*f" % (int(형[1]), abs(n))
    elif 형 == "n0":
        t = "{:,.0f}".format(abs(n))
    elif 형 == "정수":
        t = "%d" % int(round(abs(n)))
    else:
        raise ValueError("모르는 꼴 %s" % 형)
    음 = n < 0 and t.strip("0.,%") != ""
    return "(%s)" % t if 음 else t


def _화면값(t):
    """공개 문구의 글 자리를 사용자 화면 말로(`용어.화면값`). 용어표를 못 읽으면 그대로."""
    try:
        import 용어                                    # noqa: PLC0415
        return 용어.화면값(t)
    except Exception:                                  # noqa: BLE001
        return t


def 문구짓기(틀, 값들):
    return _자리표.sub(lambda m: 꼴((값들 or {}).get(m.group(1)), m.group(2)), 틀)


def 문구풀기(틀, 문구):
    """문구에서 자리표마다 실린 글을 되찾는다. 돌려줌: {이름: 글} · 꼴이 틀과 안 맞으면 None."""
    조각, 이름들, 끝 = [], [], 0
    for m in _자리표.finditer(틀):
        조각.append(re.escape(틀[끝:m.start()]))
        조각.append("(.*?)")
        이름들.append(m.group(1))
        끝 = m.end()
    조각.append(re.escape(틀[끝:]))
    m = re.fullmatch("".join(조각), 문구, re.S)
    return dict(zip(이름들, m.groups())) if m else None


# ── 맥락: 가정 · 엔진 · _raw 를 읽고 읽은 것을 입력으로 적는다 ──

def _엔진모듈():
    import dcf엔진                                    # noqa: PLC0415
    return dcf엔진


def _보정():
    import 기저율보정                                  # noqa: PLC0415
    return 기저율보정


class 맥락:
    def __init__(self, 가정, 가정경로, 표=None, 표해시=None):
        self.가정 = 가정
        self.가정경로 = os.path.abspath(가정경로)
        self.회차 = os.path.dirname(self.가정경로)
        self.raw = os.path.join(self.회차, "_raw")
        if 표 is None:
            표, 표해시 = 규칙표읽기()
        self.표, self.표해시 = 표, 표해시 or 정규해시(표)
        self._엔진 = {}

    def 엔진(self, 가정=None):
        """돌려줌: (세 시나리오 결과 · None, 오류 글). 가정 값이 같으면 다시 셈하지 않는다. `가정` 을 주면 그 사본으로 셈한다."""
        원 = self.가정 if 가정 is None else 가정
        k = 정규해시(원)
        if k not in self._엔진:
            e = _엔진모듈()
            g = copy.deepcopy(원)
            try:
                with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                    e.검증하고죽기(g, 경보출력=False)
                    전부 = e.세시나리오(g)
                self._엔진[k] = (전부, "")
            except Exception as x:                       # noqa: BLE001
                self._엔진[k] = (None, "%s: %s" % (type(x).__name__, ("%s" % x).split("\n")[0][:160]))
        return self._엔진[k]

    def 비우기(self):
        self._엔진 = {}

    def 열(self):
        """엔진 기간 축. 돌려줌: {"자리", "속성", "열"} · 엔진이 안 돌면 None."""
        전부, _ = self.엔진()
        if not 전부:
            return None
        return 전부["기준"]["기간"]

    def 원천값(self, 원천):
        """`대사` 원천 글의 값(기록하지 않는다). 「엔진:<시나리오>:<경로…>」 · 「가정:<경로…>」. 엔진이 안 돌면 (None, "엔진")."""
        종, _, 나머지 = 원천.partition(":")
        if 종 == "가정":
            v = 얻기(self.가정, 나머지.split(":"))
            return (None if v is 없음 else v), ""
        if 종 == "엔진":
            전부, 오류 = self.엔진()
            if not 전부:
                return None, "엔진"
            시, _, 길 = 나머지.partition(":")
            return 엔진값(전부[시], 길.split(":")), ""
        if 종 == "매출성장":                              # 「매출성장:<시나리오>:<a>:<b>」 연간 축 a 번째 해에서 b 번째 해까지 매출 연평균(0 = 앞 회계연도 · 끝)
            전부, 오류 = self.엔진()
            if not 전부:
                return None, "엔진"
            시, a, b = 나머지.split(":")
            return _보정().성장(전부[시], a, b), ""
        raise ValueError("모르는 원천 %s" % 원천)


def 엔진값(결과, 자리):
    """엔진 한 시나리오 결과에서 값 하나. 마지막 조각이 첫예측 · 끝예측 · 합예측 · 기준일이면 열 줄에서 고른다."""
    자 = 결과["기간"]["자리"]
    속성 = 결과["기간"]["속성"]
    끝 = 자리[-1]
    if 끝 in ("첫예측", "끝예측", "합예측", "기준일"):
        줄 = 얻기(결과, 자리[:-1])
        if not isinstance(줄, dict):
            return None
        if 끝 == "합예측":
            값들 = [수(줄.get(c)) for c, a in 속성.items() if a.get("구분") == "예측"]
            return sum(x for x in 값들 if x is not None) if any(x is not None for x in 값들) else None
        c = {"첫예측": 자.get("예측.첫"), "끝예측": 자.get("예측.끝"), "기준일": 자.get("기준일")}[끝]
        v = 줄.get(c) if c else None
        return None if v is 없음 else v
    v = 얻기(결과, 자리)
    return None if v is 없음 else v


class 기록:
    """규칙 하나가 읽은 것. 입력해시가 이것으로 선다."""

    def __init__(self, 맥):
        self.맥 = 맥
        self.입력 = {}

    def 가(self, *자리):
        v = 얻기(self.맥.가정, 자리)
        v = None if v is 없음 else copy.deepcopy(v)
        self.입력["가정:" + ":".join(자리)] = v
        return v

    def 엔(self, 시, *자리):
        전부, 오류 = self.맥.엔진()
        if not 전부:
            self.입력["엔진"] = "못 돎(%s)" % 오류
            return None
        v = 엔진값(전부[시], list(자리))
        self.입력["엔진:%s:%s" % (시, ":".join(자리))] = v
        return v

    def 엔진됨(self):
        전부, 오류 = self.맥.엔진()
        self.입력["엔진"] = "돎" if 전부 else "못 돎(%s)" % 오류
        return 전부 is not None

    def 열(self):
        e = self.맥.열()
        if e is None:
            return None
        self.입력["엔진:기간자리"] = e["자리"]
        return e

    def 원(self, 이름, 지문검사=False):
        p = os.path.join(self.맥.raw, 이름)
        h = 파일해시(p)
        self.입력["원료:" + 이름] = h or "없음"
        if not h:
            return None
        if 지문검사:
            됨, 까닭 = 재료인정(self.맥.raw, 이름)
            self.입력["원료인정:" + 이름] = 까닭
            if not 됨:
                return None
        try:
            return json.load(io.open(p, encoding="utf-8"))
        except (OSError, ValueError):
            return None

    def 무늬(self, 무늬):
        낸 = sorted(os.path.relpath(p, self.맥.raw) for p in glob.glob(os.path.join(self.맥.raw, 무늬)))
        self.입력["원료무늬:" + 무늬] = 낸
        return 낸

    def 값(self, 이름, v):
        self.입력["셈:" + 이름] = v
        return v


def 재료인정(raw, 이름):
    """갈래 산출 재료가 발동장부의 갈래 종료 지문과 같은가. 돌려줌: (참거짓, 까닭). 장부가 없으면 받지 않는다."""
    try:
        import 발동장부 as _발                               # noqa: PLC0415
        줄들 = _발.장부읽기(raw, _발.설정읽기())
        if 줄들 is None:
            return False, "발동장부 없음"
        현 = _발.지문(os.path.join(raw, 이름))
    except Exception as e:                                   # noqa: BLE001
        return False, "발동장부를 못 읽었다(%s)" % type(e).__name__
    for x in 줄들:
        if x.get("사건") == "종료" and ((x.get("산출지문") or {}).get(이름) or {}).get("지문") == 현:
            return True, "갈래 종료 지문과 같음"
    return False, "발동장부에 이 내용의 갈래 지문이 없다"


# ── 규칙 셈 도우미 ───────────────────────────────────────

def _선택(맥, 카드):
    s = 카드.get("선택지")
    if not s:
        return None
    고름 = 얻기(맥.가정, ("판단모형", "선택", "%s.%s" % (카드["번호"], s["키"])))
    return 고름 if 고름 in s["값들"] else s["기본"]


def _실적FY(입):
    e = 입.열()
    if not e:
        return []
    return [c for c in e["열"] if e["속성"][c].get("종류") == "FY실적"]


def _줄칸(맥, 줄, 시나리오=None, 열=None):
    """가정 열별 줄의 칸 자리들. 있는 키에만 쓴다(열 · 줄을 새로 만들지 않는다). 공통 줄은 세 시나리오 모두일 때만."""
    원 = 얻기(맥.가정, ("가정", 줄))
    if not isinstance(원, dict):
        return []
    시 = list(시나리오 or 시나리오들)
    낸 = []
    if "공통" in 원:
        if set(시) != set(시나리오들):
            return []
        묶 = [("공통", 원["공통"])]
    else:
        묶 = [(s, 원[s]) for s in 시 if isinstance(원.get(s), dict)]
    for s, 칸 in 묶:
        for c in (칸 if isinstance(칸, dict) else {}):
            if 열 is None or c in 열:
                낸.append(["가정", 줄, s, c])
    return 낸


def _시점칸(맥, 번):
    원 = 얻기(맥.가정, ("시점가정", 번))
    if 원 is 없음:
        return []
    if isinstance(원, dict):
        return [["시점가정", 번, s] for s in 시나리오들 if s in 원]
    return [["시점가정", 번]]


def _첫값(맥, 줄, 열=None):
    원 = 얻기(맥.가정, ("가정", 줄))
    if not isinstance(원, dict):
        return None
    칸 = 원.get("공통") if "공통" in 원 else 원.get("기준")
    if not isinstance(칸, dict):
        return None
    if 열 and 열 in 칸:
        return 칸[열]
    for c, v in 칸.items():
        if c != "TV":
            return v
    return None


def _중앙(xs):
    xs = [x for x in xs if x is not None]
    return statistics.median(xs) if xs else None


def _결과(판정, 값=None, 쓸칸=None, 경보=None, 문구값=None, 멈춤=False, 칸=None, 자료없음=None, 관문값=None):
    """멈춤 = 참이면 재료가 없거나 확인 불가 멈춤인 결과다. 모형 닫힘이 서지 않는다.
    칸 = 규칙이 값을 내지 못해도 이 카드가 맡는 가정 칸 자리(덮어쓰기 · 사람 답이 가는 칸). 구조 선언의 짝 칸 맞추기만 읽는다.
    자료없음 = 멈춤 가운데 구할 수 없는 자료 때문에 멈춘 것(`자료없음멈춤` 부류)의 독자 글: 무엇을 못 구했고 그래서 어떤 값을 그대로 두었나.
    투자자 모드는 이 멈춤으로 막지 않고 「ADDER 가 정하지 못한 것」 에 이 글을 싣는다(`투자자판정`). 값 · 사람 판단이 빠진 멈춤은 비워 둔다"""
    # 관문값 = {가정 번호: 값}. 줄의 칸이 마지막 실적에서 목적 값으로 잇는 길이면, 근거 범위 관문은 길 위의 칸(실적과 목적 값의 사이)이 아니라 목적 값을 본다
    낸 = {"판정": 판정, "값": 값 or {}, "쓸칸": 쓸칸 or [], "경보": 경보 or [], "문구값": 문구값 or {}, "멈춤": 멈춤, "칸": 칸 or [], "관문값": 관문값 or {}}
    if 멈춤 and 자료없음:
        낸["자료없음"] = 자료없음
    return 낸


def 카드쓰기(카, 값=None):
    """카드가 이번 결과로 가정 칸을 쓰는 꼴. 규칙표 카드 `가정칸대상` 이 「사이클」 이면 결과 값의 사이클과 완결사이클이 둘 다 참일 때만
    「가정칸」 이고 아니면 「권장만」 이다(1.3.1 M-목표마진: 완결 사이클 평균으로 회사 정상 이익이 선 사이클 회사만 쓴다.
    완결 블록이 없어 관측 전 해 평균으로 정상을 세운 사이클 회사는 권장만). 그 밖의 카드는 `쓰기` 그대로.
    1.3.1 D3: 카드 `영구열대상` 이 「사이클」 이면 그 사이클 회사도 결과 값 `영구만` 이 참일 때 「가정칸」 이다(영구 열 칸만 쓴다.
    예측 기간 칸은 그대로 완결 사이클 회사만)."""
    쓰 = 카["쓰기"]
    if 쓰 == "가정칸" and 카.get("가정칸대상") == "사이클" and not (
            isinstance(값, dict) and 값.get("사이클") is True and 값.get("완결사이클") is True):
        if 카.get("영구열대상") == "사이클" and isinstance(값, dict) and 값.get("사이클") is True and 값.get("영구만") is True:
            return 쓰
        return "권장만"
    return 쓰


def E범위들(입):
    """E 동인진단(`_raw/동인진단.json`)의 판단 칸 범위 {가정 번호: 칸}. 범위의 정본은 E 산출이고 여기서 새로 정하지 않는다.
    두 끝이 수인 칸만 쓰고, 척도가 다른 칸(`척도오류`) · 구조를 바꾼 판의 칸은 뺀다. 기저는 「엔진자」(칸이 없으면 엔진자)만 받는다.
    거친 바퀴는 「모름」 을 순위에 남기지만, 값을 막는 관문은 엔진이 읽는 자로 쟀는지 모르는 범위로 서지 않는다."""
    진 = 입.원("동인진단.json")
    if not isinstance(진, dict):
        return {}
    import 거친바퀴 as _바                                    # noqa: PLC0415
    from 엔진.투자 import 상각밑글                            # noqa: PLC0415
    낸 = {}
    단위들 = _바._진단단위(os.path.join(os.path.dirname(입.맥.raw), "가정.json")) if getattr(입.맥, "raw", None) else None
    for _노드, 칸 in _바._판단칸모음(None, 진):
        칸 = _바.금액칸맞춤(입.맥.가정, dict(칸), 단위들) if isinstance(칸, dict) else 칸
        번 = _바._번호꼴(칸.get("번호", "")) if isinstance(칸, dict) else ""
        범 = 칸.get("범위") if isinstance(칸, dict) else None
        if not 번.isdigit() or not isinstance(범, (list, tuple)) or len(범) != 2 or any(수(x) is None for x in 범):
            continue
        if 번 == "156" and 칸.get("자") != 상각밑글:              # 옛 동인진단의 상각률 범위는 분모가 달라 견주지 않는다(동인진단을 다시 돌리면 선다)
            continue
        if 칸.get("구조변경") or ("%s" % (칸.get("기저") or "엔진자")).strip() != "엔진자" or _바.척도오류(칸, 번)[0]:
            continue
        낸[번] = 칸
    return 낸


def 범위밖칸(쓸칸, 범위들):
    """규칙이 쓰려는 값 가운데 그 가정 줄의 E 근거 범위 밖인 줄 {번호: {"값", "범위", "이름"}}(값 = 범위에서 가장 먼 값).
    끝에서 `거친바퀴.범위끝허용` 안은 안으로 본다(같은 범위를 두 도구가 다른 자로 읽지 않는다)."""
    from 거친바퀴 import 범위안                                # noqa: PLC0415
    낸 = {}
    for 자리, v in 쓸칸:
        칸 = 범위들.get("%s" % 자리[1]) if 자리[0] in ("가정", "시점가정") and len(자리) >= 2 else None
        x = 수(v)
        if 칸 is None or x is None:
            continue
        lo, hi = sorted(수(b) for b in 칸["범위"])
        if 범위안(x, lo, hi, 칸.get("척도")):
            continue
        먼 = 낸.get("%s" % 자리[1])
        if 먼 is None or max(lo - x, x - hi) > max(lo - 먼["값"], 먼["값"] - hi):
            낸["%s" % 자리[1]] = {"값": x, "범위": [lo, hi], "이름": 칸.get("이름") or "%s" % 자리[1]}
    return 낸


def _딱지확인(근거, 딱지들):
    첫 = ("%s" % (근거[0] if isinstance(근거, list) and 근거 else (근거 or ""))).strip()
    return any(첫.startswith(d) for d in 딱지들)


# ── 규칙들(결정규칙 이름과 셈법) ─────────────────────────

def _추세B읽기(맥, 입):
    """J29 · J03-R 이 같이 쓰는 최근 세 분기 흐름(추세 B). `기저율보정._추세B` 한 곳에서 센다:
    관측.근거리추세.추세B 가 있으면 그 값, 없으면 자체검사 근거리추세(누계 열 · companyfacts). 돌려줌: (값, 출처)."""
    입.가("관측", "근거리추세")
    tB, 출 = _보정()._추세B(맥.가정, 맥.가정경로)
    tB = 수(tB)
    입.값("추세B원천", [tB, 출])
    return tB, 출


잔고사람몫 = "옮길 칸이 없음. 사람이 볼 것: 받아 둔 주문을 더 빨리 매출로 바꾸는 것인가, 새 주문이 느는 것인가"


def _을를(말):
    """말 뒤 목적격 조사(을 · 를). 키트의 조사 함수(`레터.조사`: 한글 받침 · 숫자 읽는 소리 · 영문 음가 · 용어표 받침)를 쓴다."""
    try:
        import 레터                                    # noqa: PLC0415
        return 레터.조사(말, "을", "를")
    except Exception:                                  # noqa: BLE001
        끝 = ("%s" % 말).rstrip()[-1:]
        return "를" if ("가" <= 끝 <= "힣" and (ord(끝) - 0xAC00) % 28 == 0) else "을"


def 옮김경보(무엇, 오류, 볼해="첫 해"):
    """권장 값을 가정에 옮기지 못했을 때 독자에게 닿는 경보 한 줄(합쇼체 · 쉬운 말 점검을 지나는 말). 내부 까닭 글은 값.못옮긴까닭 에만 둔다.
    무엇 = 「첫 해 매출 하한」(J29) · 「첫 두 해 매출 근거」(J03-R). 볼해 = 사람이 확인할 해(「첫 해」 · 「첫 두 해」). 조사는 받침에 맞춘다."""
    대상 = 무엇 + _을를(무엇)
    if 오류 == 잔고사람몫:
        return ("이 회사는 받아 둔 주문을 줄여 가며 매출을 냅니다. 그래서 규칙이 %s 가정에 옮기지 않았습니다. "
                "직접 확인할 것: 받아 둔 주문을 더 빨리 매출로 바꾸는 것인지, 새 주문이 느는 것인지 봅니다." % 대상)
    return ("규칙이 %s 가정에 옮기지 못했습니다. 매출 짜임이 규칙이 고칠 수 있는 꼴이 아니거나 고친 값으로 평가 모형이 서지 않았습니다. "
            "직접 확인할 것: %s 매출이 얼마나 늘지 봅니다." % (대상, 볼해))


잔고사람몫경보 = 옮김경보("첫 해 매출 하한", 잔고사람몫)


def _첫두해칸(맥, 목):
    """첫 두 해 증가율 목표 {t: g}(t = 연간 예측 해 차례, 1 = 첫 연간 예측 해)에 닿는 가정 칸. 가정 파일은 쓰지 않는다.
    매출 구분 줄에 해마다 배율을 곱한다(`기저율보정.배선` 과 같은 셈. 기준 시나리오로 찾고 세 시나리오에 같이 쓴다).
    받아 둔 주문을 줄여 가며 매출을 내는 구분(판매량산정 저량 · 판매량꼴 유량)이 있으면 칸을 내지 않는다(사람 몫):
    그 해 매출만 옮기는 칸은 소진율뿐인데, 소진율을 올리면 잔고를 앞당겨 빼서 둘째 해부터 매출과 주당가치가 내려간다.
    첫 해 하한의 뜻(너무 느린 첫 해를 올림)과 반대로 가므로 규칙이 정하지 않는다.
    능력 · 저량 구분도 배선이 옮기지 않는다(Q2-보정과 같음).
    돌려줌: (쓸칸 [[자리, 값]] · 값이 바뀌는 칸만, 달성 {t: 증가율}, 못 옮긴 까닭 글)."""
    for x in ((맥.가정.get("구조") or {}).get("매출구분") or []):
        if isinstance(x, dict) and x.get("경로") == "수준" and x.get("판매량산정") == "저량" and (x.get("판매량꼴") or "유량") == "유량":
            return [], {}, 잔고사람몫
    g, 칸, 달, _, 오류 = _보정().배선(맥.가정, 목, _엔진부름(맥))
    if g is None:
        return [], 달, 오류
    return [[자리, v] for 자리, v in 칸 if not 같은가(v, 얻기(맥.가정, 자리))], 달, ""


def 규칙_근거리진입(맥, 카, 입):
    문 = 카["문턱"]
    tB, tB출 = _추세B읽기(맥, 입)
    입.가("구조", "매출구분")
    g1 = None
    e = 입.열()
    if e:
        줄 = 입.엔("기준", "4.Sales", "54") or {}
        해 = {}
        for c, a in e["속성"].items():
            if a.get("구분") == "영구기간" or a.get("회계연도") is None:
                continue
            해[int(a["회계연도"])] = 해.get(int(a["회계연도"]), 0.0) + (수(줄.get(c)) or 0.0)
        연간 = [c for c, a in e["속성"].items() if a.get("종류") == "연간예측"]
        if 연간:
            Y1 = int(e["속성"][연간[0]]["회계연도"])
            if 해.get(Y1 - 1):
                g1 = 해[Y1] / 해[Y1 - 1] - 1
    if tB is None:
        판 = "추세 B 재료 없음. 기준 증가율 그대로"
    elif tB <= 0:
        판 = "추세 B 가 0 이하라 규칙을 두지 않는다"
    elif g1 is None:
        판 = "첫 해 증가율을 못 셌다(평가 모형)"
    elif g1 < 문["비율"] * tB:
        판 = "하한 권고 %s" % 꼴(문["비율"] * tB, "%1")
    else:
        판 = "통과"
    값 = {"추세B": tB, "추세B출처": tB출, "첫해": g1}
    쓸, 경보 = [], []
    공판 = 판
    if 판.startswith("하한"):
        쓸, 달, 오류 = _첫두해칸(맥, {1: 문["비율"] * tB})
        값.update(권장칸=쓸, 권장달성=달.get(1), 못옮긴까닭=오류)   # 칸 수 · 까닭은 값에 둔다(판정은 공개 문구로 간다)
        공판 = "첫 해 매출이 적어도 %s 는 늘 것으로 보길 권함" % 꼴(문["비율"] * tB, "%1")   # 개인투자자 말(판정 키는 그대로)
        경보 = [카["덮어쓸때경고"]]
        if 오류:                                       # 못 옮긴 까닭을 경보 한 줄로(사람에게 닿게)
            경보.append(옮김경보("첫 해 매출 하한", 오류))
            값["사람경보"] = [경보[-1]]                   # 정한것요약 · 레터 부록 E 가 싣는다
    return _결과(판, 값, 쓸, 문구값={"비율": 문["비율"], "추세": tB, "첫해": g1, "판정": 공판}, 경보=경보)


def 규칙_운전자본분류(맥, 카, 입):
    사전 = 카["문턱"]["라벨사전"]
    조 = 입.원("원천_조립.json")
    if not isinstance(조, dict):
        return _결과("재료 없음(_raw/원천_조립.json). 운전자본 기타 그대로", 문구값={"기타": None, "투자": None, "이자": None, "못함": None})
    라벨 = []
    for v in (조.get("태그") or {}).values():
        for t in (v if isinstance(v, list) else [v]):
            m = re.search(r"\(([^()]+)\)\s*$", "%s" % t)
            라벨.append(m.group(1) if m else "%s" % t)
    셈 = {"운전자본 기타": 0, "투자": 0, "이자부부채": 0}
    못 = 0
    for l in 라벨:
        걸림 = None
        for 류 in ("이자부부채", "투자", "운전자본 기타"):          # 좁은 낱말부터 본다
            if any(w in l for w in 사전[류]):
                걸림 = 류
                break
        if 걸림:
            셈[걸림] += 1
        elif "부채" in l or "미지급" in l:
            못 += 1
    판 = "분류 못 함 %d줄 공개" % 못 if 못 else "모두 분류"
    return _결과(판, dict(셈, 못함=못), 문구값={"기타": 셈["운전자본 기타"], "투자": 셈["투자"], "이자": 셈["이자부부채"], "못함": 못})


def 규칙_정상수준(맥, 카, 입):
    문 = 카["문턱"]
    if 해자사이클칸있나(맥.가정):                            # 해자 · 사이클 답 칸이 있으면 정상 이익과 영구 이익률은 목표 이익률 카드와 같은 셈
        return _정상수준_해자사이클(맥, 카, 입)
    해들 = _실적FY(입)
    마, 이력 = [], []
    매합 = 영합 = 0.0
    e = 입.열()
    for c in 해들:
        m, o = 수((입.엔("기준", "2.DCF", "11") or {}).get(c)), 수((입.엔("기준", "2.DCF", "15") or {}).get(c))
        if m and o is not None:
            마.append(o / m)
            매합 += m
            영합 += o
            시 = (e["속성"].get(c) or {}) if e else {}
            이력.append({"해": int(round(시["시작"] + 시["년"])) if 수(시.get("시작")) is not None and 수(시.get("년")) is not None else None,
                       "영업이익률": o / m, "매출": m})
    영구 = {s: 수(입.엔(s, "요약", "영구기간영업이익률")) for s in ("비관", "기준")}
    문구값 = {"해수": len(마), "정상": (영합 / 매합) if 매합 else None, "최저": min(마) if 마 else None,
           "최고": max(마) if 마 else None, "영구비관": 영구["비관"], "영구기준": 영구["기준"]}
    경 = []
    if 영구["비관"] is not None and 영구["비관"] < 문["영구하한"]:
        경.append("비관 영구 영업이익률이 하한 아래다. 원인 규칙(J11 폐기)을 먼저 대고 그래도 음수면 하한")
    if len(마) < 문["관측최소년"]:
        return _결과("관측 %d해가 %d해보다 적다. 이 판에는 운영 동종 · 업종 분포 재료가 없어 쓰지 않는다" % (len(마), 문["관측최소년"]),
                   {"관측해수": len(마)}, 경보=경, 문구값=문구값)
    정 = 영합 / 매합
    # 1.3.1 D5 결함 ①: 비관 · 낙관은 한 해 극값이 아니라 여러 해 평균의 흩어짐(목표 이익률 카드와 같은 `_영구띠` · 문턱은 그 카드의 것)
    목문 = next(c for c in 맥.표["카드"] if c["결정규칙"] == "목표이익률")["문턱"]
    if not all(x["해"] for x in 이력):
        이력 = [dict(x, 해=i) for i, x in enumerate(이력)]
    ρ, _근 = _사이클지속({"창": 이력}, 정, 목문)
    띠 = _영구띠(이력, 정, 목문, ρ)
    비, 낙 = (띠[0], 띠[1]) if 띠 else (정, 정)
    값 = {"비관": max(문["영구하한"], min(비, 정)), "기준": max(문["영구하한"], 정), "낙관": max(낙, 정)}
    쓸 = []
    for 자리 in _시점칸(맥, "213"):
        쓸.append([자리, 값[자리[2]] if len(자리) == 3 else 값["기준"]])
    return _결과("관측 매출가중 정상 이익", 값, 쓸, 경, 문구값)


def _정상수준_해자사이클(맥, 카, 입):
    """해자 · 사이클 답 칸이 있을 때. 목표 이익률 카드와 같은 셈의 영구 목표를 213(대조 기준값)에 둔다.
    목표 이익률 카드가 이번 결과로 가정 칸을 쓰고(`카드쓰기` = 가정칸) 그 결과가 멈춤이 아니며 업종 기저가 있거나 완결 사이클 회사이거나
    영구 열만 쓰는 사이클 회사(`영구만` · 1.3.1 D3)일 때만 쓴다(사이클 회사의 목표는 회사 정상 이익이라 기저를 쓰지 않는다). 아니면 권장만."""
    목카 = next(c for c in 맥.표["카드"] if c["결정규칙"] == "목표이익률")
    r = 규칙_목표이익률(맥, 목카, 입, 맞춤=False)
    값 = r["값"]
    영구 = {s: 수(입.엔(s, "요약", "영구기간영업이익률")) if 입.엔진됨() else None for s in ("비관", "기준")}
    문구값 = {"해수": 값.get("해수"), "정상": 값.get("정상"), "최저": 값.get("최저"), "최고": 값.get("최고"),
           "영구비관": 영구["비관"], "영구기준": 영구["기준"]}
    목표 = 값.get("목표")
    if not 목표 or r.get("멈춤"):
        return _결과("정상 이익 · 영구 목표를 쓰지 않는다(%s)" % r["판정"], 경보=r["경보"], 문구값=문구값, 멈춤=True,
                   자료없음=r.get("자료없음"))
    if 카드쓰기(목카, 값) != "가정칸" or (값.get("기저") is None and not 값.get("완결사이클") and not 값.get("영구만")):
        return _결과("권장만. 영구 목표 기준 %s" % 꼴(목표["기준"], "%1"), 목표, 문구값=문구값)
    쓸 = [[자리, 목표[자리[2]] if len(자리) == 3 else 목표["기준"]] for 자리 in _시점칸(맥, "213")]
    return _결과("해자 · 사이클 답의 영구 목표 이익률(정상 이익 %s)" % 꼴(값["정상"], "%1"), 목표, 쓸, 문구값=문구값)


def 정상폐기율(c, n):
    """Jennergren(2011) 정상상태: 코호트가 해마다 c 로 늘고 수명 n 년이면 폐기 ÷ 전년 총 취득원가 = (1+c)^-(n-1) ÷ Σ_{v=0}^{n-1}(1+c)^-v."""
    n = int(n)
    F = sum((1.0 + c) ** -v for v in range(n))
    return (1.0 + c) ** -(n - 1) / F


def 수명풀기(c, r, 범위):
    """정상폐기율(c, n) 이 r 에 가장 가까운 정수 n(같으면 짧은 쪽)."""
    lo, hi = int(범위[0]), int(범위[1])
    return min(range(lo, hi + 1), key=lambda n: (abs(정상폐기율(c, n) - r), n))


def _원천열(맥, 번):
    v = 얻기(맥.가정, ("원천", "%s" % 번))
    return v if isinstance(v, dict) else {}


def 폐기실적(맥, 입, g, 문):
    """기준 자산군 g 의 실적 폐기 관측. 돌려줌: (관측 [{해, 기간, 기초, 기말, 상각, 폐기, 율, 뺌}], 재료 글).
    1) 가정 관측.설비폐기.관측[](공시 원문에서 옮긴 줄) 2) 가정 원천 56g · 56(g+3) · 59(g+6)(누계 = 취득원가 - 순장부, 처분 장부 0).
    폐기(총액 기준) = 기초 누계 + 상각 - 기말 누계 + 처분 장부금액. 처분 · 폐기 줄이 없으면 처분 장부 0(다 상각한 설비는 장부 0 으로 나간다)."""
    관 = 입.가("관측", "설비폐기")
    줄들 = []
    if isinstance(관, dict) and isinstance(관.get("관측"), list) and 관["관측"]:
        재료 = "공시 설비 표"
        입.값("폐기재료자리", "관측.설비폐기(%s)" % (관.get("출처") or "출처 미기재"))
        for x in 관["관측"]:
            if not isinstance(x, dict):
                continue
            G0, G1 = 수(x.get("기초취득원가")), 수(x.get("기말취득원가"))
            A0, A1, 상 = 수(x.get("기초누계")), 수(x.get("기말누계")), 수(x.get("상각"))
            y = 수(x.get("기간")) or 1.0
            폐 = 수(x.get("폐기"))
            if 폐 is None and None not in (A0, A1, 상):
                폐 = A0 + 상 - A1 + (수(x.get("처분장부")) or 0.0)
            줄들.append({"해": "%s" % x.get("해"), "기간": y, "기초": G0, "기말": G1, "상각": 상, "폐기": 폐,
                       "사업결합": 수(x.get("사업결합")) or 0.0, "출처": x.get("출처") or 관.get("출처")})
    else:
        재료 = "회사 재무제표의 설비 총액 · 장부가 · 상각"
        입.값("폐기재료자리", "원천 %d · %d · %d(누계 = 취득원가 - 순장부, 처분 장부 0)" % (560 + g, 563 + g, 596 + g))
        총, 순, 상 = _원천열(맥, 560 + g), _원천열(맥, 563 + g), _원천열(맥, 596 + g)
        입.값("원천폐기재료", {"총": 총, "순": 순, "상": 상})
        e = 입.열()
        속 = e["속성"] if e else {}
        실 = [c for c in (e["열"] if e else []) if 속[c].get("구분") == "실적"]
        for 앞, 지 in zip(실, 실[1:]):
            if 속[앞].get("종료일") is None or 속[지].get("시작일") is None:
                continue
            이어짐 = datetime.date.fromisoformat(속[앞]["종료일"]) + datetime.timedelta(days=1) == datetime.date.fromisoformat(속[지]["시작일"])
            G0, G1, N0, N1, D = 수(총.get(앞)), 수(총.get(지)), 수(순.get(앞)), 수(순.get(지)), 수(상.get(지))
            if not 이어짐 or G0 is None:
                continue
            폐 = (G0 - N0) + D - (G1 - N1) if None not in (G1, N0, N1, D) else None
            줄들.append({"해": 지, "기간": float(속[지].get("년") or 1.0), "기초": G0, "기말": G1, "상각": D, "폐기": 폐, "사업결합": 0.0,
                       "출처": "원천"})
    for x in 줄들:
        G0 = x["기초"]
        x["율"] = (x["폐기"] / G0 / x["기간"]) if (x["폐기"] is not None and G0) else None
        x["뺌"] = ""
        if x["율"] is None:
            x["뺌"] = "누계 · 상각 실적이 없다"
        elif G0 and x["사업결합"] / G0 > float(문["사업결합제외비"]):
            x["뺌"] = "사업결합 편입이 기초 취득원가의 %.1f%%" % (x["사업결합"] / G0 * 100)
        elif x["율"] < 0 and 문["음수실적"] == "뺌":
            x["뺌"] = "음수(환율 · 손상 되돌림 잡음)"
    return 줄들, 재료


def 폐기율경로(맥, 입, g, 문, 예측, 속):
    """돌려줌: ({시나리오: {열: 율}}, 문구값 조각, 글) · 재료가 없으면 (None, 조각, 까닭)."""
    줄들, 재료 = 폐기실적(맥, 입, g, 문)
    쓸 = [x for x in 줄들 if not x["뺌"]][-int(문["실적해수"]):]
    입.값("폐기관측", [{k: x[k] for k in ("해", "기간", "율", "뺌")} for x in 줄들])
    성 = 입.가("시점가정", "212")
    gs = {s: 수(성.get(s)) if isinstance(성, dict) else 수(성) for s in 시나리오들}
    if any(v is None for v in gs.values()):
        return None, {}, "영구성장률(시점가정 212)이 없다"
    범 = 문["수명범위"]
    조 = {"실적율": None, "실적글": "", "수명": None, "정상율": None}
    if 쓸:
        r0 = _중앙([x["율"] for x in 쓸]) if 문["실적모음"] == "중앙" else sum(x["율"] for x in 쓸) / len(쓸)
        곱, 년 = 1.0, 0.0
        for x in 쓸:
            if x["기말"] and x["기초"]:
                곱 *= x["기말"] / x["기초"]
                년 += x["기간"]
        c = 곱 ** (1.0 / 년) - 1.0 if 년 > 0 else 0.0
        n = 수명풀기(c, r0, 범)
        조.update(실적율=r0, 실적글="%s 최근 %d해%s: %s" % (재료, len(쓸), " 가운데 값" if len(쓸) > 1 else "", " · ".join("%s %.2f%%" % (x["해"], x["율"] * 100) for x in 쓸)),
                 수명=n, 실적증가=c)
        길 = "실적에서 정상상태로"
    else:
        후 = [x for x in 줄들 if x["기초"] and x["상각"]]
        if not 후:
            return None, 조, "폐기 실적도 취득원가 · 상각 실적도 없다(%s)" % 재료
        x = 후[-1]
        n = max(int(범[0]), min(int(범[1]), int(round(x["기초"] / (x["상각"] / x["기간"])))))
        r0 = None
        조.update(실적글="버린 실적 없음. 수명은 %s %s 의 설비 총액 ÷ 해마다 상각" % (재료, x["해"]), 수명=n)
        길 = "정상상태만"
    경로 = {}
    m = len(예측) - 1
    for s in 시나리오들:
        rS = 정상폐기율(gs[s], n)
        경로[s] = {c: (rS if r0 is None else (r0 if m == 0 else r0 + (rS - r0) * i / m)) for i, c in enumerate(예측)}
    조["정상율"] = 정상폐기율(gs["기준"], n)
    return 경로, 조, 길


def _규칙이쓴(맥, 줄, 번호):
    근 = 얻기(맥.가정, ("근거", 줄))
    return 규칙근거인가(근, 번호)


def 규칙_폐기(맥, 카, 입):
    문 = 카["문턱"]
    투 = 입.가("구조", "투자") or {}
    경 = []
    옛 = 얻기(맥.가정, ("판단모형", "선택", "J11.폐기적용"))
    if 옛 is not 없음:
        경.append("옛 선택 J11.폐기적용(%s)은 더 읽지 않는다. 폐기 규칙은 세 시나리오 공통이다" % 옛)
    g = int(투.get("유지기준자산군") or 1)
    줄, 편입줄, 기초줄 = "82%d" % g, "3%d4" % g, "3%d1" % g
    전부, _ = 맥.엔진()
    현 = {k: (수(엔진값(전부["기준"], ["8.CapEx", 번, "첫예측"])) if 전부 else None) for k, 번 in (("기준첫폐기", "3%d5" % g), ("기준첫편입", 편입줄))}
    빈 = dict({"길": "", "실적율": None, "실적글": "없음", "수명": None, "정상율": None}, **현)
    if 투.get("유지규칙") != "취득원가비율":
        return _결과("해당 없음(유지규칙 %s)" % (투.get("유지규칙") or "없음"), 경보=경,
                   문구값=dict(빈, 길="해당 없음(이 모형은 설비 총액으로 유지 투자를 세지 않는다)"))
    지금 = 얻기(맥.가정, ("가정", 줄))
    값있음 = isinstance(지금, dict) and any(수(v) for 칸 in 지금.values() if isinstance(칸, dict) for v in 칸.values())
    if 값있음 and not 사람값인가(맥, ["가정", 줄]) and not _규칙이쓴(맥, 줄, 카["번호"]):
        return _결과("폐기액이 이미 있다(빈칸 아님). 규칙을 대지 않는다", {"줄": 줄}, 경보=경, 문구값=dict(빈, 길="모형에 적힌 폐기 금액을 그대로 씀"))
    if not 입.엔진됨():
        return _결과("엔진이 안 돌아 고정점을 못 셌다", 경보=경, 문구값=dict(빈, 길="확인 불가(모형이 돌지 않음)"))
    e = 입.열()
    예측 = [c for c, a in e["속성"].items() if a.get("구분") == "예측"]
    경로, 조, 길 = 폐기율경로(맥, 입, g, 문, 예측, e["속성"])
    문구값 = dict(빈, **{k: v for k, v in 조.items() if k in 빈})
    if 경로 is None:
        경.append("폐기 재료가 없어 폐기를 0 으로 둔다. %s" % 카["덮어쓸때경고"])
        return _결과("재료 없음: %s" % 길, {"줄": 줄}, 경보=경, 문구값=dict(문구값, 길="자료 없음(설비 총액 · 상각 실적이 없어 버리는 몫을 0 으로 둠)"))
    문구값["길"] = "세 시나리오 같음, %s" % ("최근 실적에서 설비 수명에 맞는 속도로 옮겨 감" if 길 == "실적에서 정상상태로" else "최근 실적이 없어 설비 수명에 맞는 속도만 씀")
    입.값("폐기율경로", 경로)
    밑 = copy.deepcopy(맥.가정)
    밑.setdefault("가정", {}).pop(줄, None)
    입.값("밑가정해시", 정규해시(밑))
    eng = _엔진모듈()
    시험 = copy.deepcopy(밑)
    시험["가정"][줄] = {s: {c: 0.0 for c in 예측} for s in 시나리오들}
    년 = {c: float(e["속성"][c].get("년") or 1.0) for c in 예측}
    수렴 = False
    for _ in range(int(문["고정점최대"])):
        바뀜 = 0.0
        for s in 시나리오들:
            try:
                with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                    r = eng.계산(copy.deepcopy(시험), s)
            except Exception as x:                       # noqa: BLE001
                return _결과("고정점 셈 중 엔진 오류(%s)" % type(x).__name__, 경보=경, 문구값=dict(문구값, 길="확인 불가(모형 오류)", **현))
            기 = r["8.CapEx"].get(기초줄) or {}
            for c in 예측:
                새 = 경로[s][c] * (수(기.get(c)) or 0.0) * 년[c]
                옛값 = 시험["가정"][줄][s][c]
                바뀜 = max(바뀜, abs(새 - 옛값) / max(1.0, abs(새)))
                시험["가정"][줄][s][c] = 새
        if 바뀜 <= 문["고정점허용"]:
            수렴 = True
            break
    if not 수렴:
        return _결과("고정점이 맞지 않아 쓰지 않는다", 경보=경, 문구값=dict(문구값, 길="쓰지 않음(셈이 한 값으로 모이지 않음)", **현))
    값 = 시험["가정"][줄]
    쓸 = []
    if isinstance(지금, dict) and "공통" not in 지금 and all(isinstance(지금.get(s), dict) for s in 시나리오들):
        for s in 시나리오들:
            for c in 예측:
                쓸.append([["가정", 줄, s, c], 값[s][c]])
    else:
        쓸.append([["가정", 줄], 값])                       # 빈칸이거나 공통 줄이면 줄을 통째로 둔다(첫 예측 열부터)
    첫 = 예측[0] if 예측 else None
    try:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            r = eng.계산(copy.deepcopy(시험), "기준")
        문구값.update(기준첫폐기=수((r["8.CapEx"].get("3%d5" % g) or {}).get(첫)), 기준첫편입=수((r["8.CapEx"].get(편입줄) or {}).get(첫)))
    except Exception:                                    # noqa: BLE001
        pass
    return _결과("폐기율 %s(세 시나리오 공통 · %s부터)" % (길, 첫), {"줄": 줄, "율": 경로, "수명": 조.get("수명"), "실적율": 조.get("실적율")},
               쓸, 경, 문구값)


def 규칙_원가성격(맥, 카, 입):
    문 = 카["문턱"]
    진 = 입.원("동인진단.json")
    줄들 = 입.가("구조", "원가줄") or []
    성격들, 셈 = [], {"가름": 0, "초안": 0, "기본": 0}
    값 = {}
    항목 = {x.get("노드"): x for x in ((진 or {}).get("항목") or []) if isinstance(x, dict)}
    초안 = {x.get("노드"): x.get("초안") for x in ((진 or {}).get("성격확인") or []) if isinstance(x, dict)}
    for 줄 in 줄들:
        노드 = "원가줄%s" % 줄.get("번호")
        성 = None
        for 후 in ((항목.get(노드) or {}).get("후보") or []):
            t = 후.get("탄력성") if 후.get("동인") == "매출액" else None
            if not isinstance(t, dict) or not isinstance(t.get("신뢰구간"), list):
                continue
            lo, hi = t["신뢰구간"]
            if (t.get("쌍수") or 0) < 문["최소쌍"] or hi - lo > 문["구간폭상한"]:
                continue
            if lo >= 문["변동하한"]:
                성 = "변동"
            elif hi <= 문["고정상한"]:
                성 = "고정"
            elif lo >= 문["고정상한"] and hi <= 문["변동하한"]:
                성 = "준변동"
        if 성:
            셈["가름"] += 1
            길 = "탄력성"
        elif 초안.get(노드):
            성 = 초안[노드]
            셈["초안"] += 1
            길 = "초안"
        else:
            성 = 카["실패시보수기본"]["값"]
            셈["기본"] += 1
            길 = "기본"
        값[노드] = 성
        성격들.append("%s %s(%s)" % (노드, 성, 길))
    return _결과("원가 줄 %d개 성격 권장" % len(줄들), 값,
               문구값=dict(셈, 성격들=" · ".join(성격들) if 성격들 else "원가 줄 없음"))


def 규칙_원가이음(맥, 카, 입):
    문 = 카["문턱"]
    e = 입.열()
    if not e:
        return _결과("엔진이 안 돌아 못 셌다", 문구값={"허용": 문["이음허용"]})
    def 율(c):
        m = 수((입.엔("기준", "2.DCF", "11") or {}).get(c))
        o = 수((입.엔("기준", "2.DCF", "15") or {}).get(c))
        return (1 - o / m) if m and o is not None else None
    실, 첫 = 율(e["자리"].get("기준일")), 율(e["자리"].get("예측.첫"))
    차 = (첫 - 실) if 실 is not None and 첫 is not None else None
    판 = "이음 허용 밖" if 차 is not None and abs(차) > 문["이음허용"] else ("이음" if 차 is not None else "못 셈")
    return _결과(판, {"차": 차}, 경보=[카["덮어쓸때경고"]] if 판 == "이음 허용 밖" else [],
               문구값={"실적원가율": 실, "첫원가율": 첫, "차": 차, "허용": 문["이음허용"]})


def _엔진부름(맥):
    """기저율보정 모듈에 넘길 엔진 함수(맥락 캐시를 쓴다). 못 돌면 예외."""
    def f(g):
        전부, 오류 = 맥.엔진(g)
        if 전부 is None:
            raise RuntimeError(오류)
        return 전부
    return f


def _보정입력(맥, 입):
    """기저율보정 카드 둘(J03-R · Q2-보정)이 읽는 가정 칸을 입력에 적는다."""
    for 자리 in (("판단모형", "사람답", "매출성장"), ("판단모형", "선택"), ("관측", "가이던스"), ("관측", "수주잔고"),
               ("관측", "근거리추세"), ("구조", "매출구분")):
        입.가(*자리)


def 규칙_근거리닻(맥, 카, 입):
    보 = _보정()
    _보정입력(맥, 입)
    if not 입.엔진됨():
        return _결과("평가 모형이 돌지 않아 첫 두 해 근거를 못 셌다", 멈춤=True, 문구값={"닻1": "확인 불가", "닻2": "확인 불가"})
    닻, 원료 = 보.닻만(맥.가정, 맥.가정경로, 맥.표, 맥.엔진()[0])
    for k, v in 원료.items():
        입.입력["원료:" + k] = v
    입.값("추세B", list(닻["추세B"]) + [닻["추세B해"], 닻["추세B쓰임"]])
    값 = {"%d" % t: 닻.get(t) for t in (1, 2)}
    엔진둘째 = 보.성장(맥.엔진()[0]["기준"], 1, 2)
    if (값["1"] or {}).get("종류") == "추세B" and (값["2"] or {}).get("값") is None and 엔진둘째 is not None:
        # 실패시보수기본: 둘째 해 보정값(Q2 답)이 없으면 평가 모형의 그 해 증가율 쪽으로 감쇠한다(재료 없는 해의 뜻과 같다)
        tB = 값["1"]["값"]
        값["2"] = {"값": tB + float(카["문턱"]["감쇠"]) * (엔진둘째 - tB), "종류": "추세B 감쇠",
                  "출처": "%s · 둘째 해 투자자 답이 없어 평가 모형의 그 해 증가율 쪽으로" % 값["1"]["출처"]}
    입.값("닻", 값)
    종 = [(값["%d" % t] or {}).get("종류") for t in (1, 2)]
    판 = "첫 두 해 재료 없음" if all(x is None or x in 보.자료없는종류 for x in 종) else "첫 해 %s · 둘째 해 %s" % (종[0] or "없음", 종[1] or "없음")
    목 = {t: 값["%d" % t]["값"] for t in (1, 2)
         if (값["%d" % t] or {}).get("값") is not None and 값["%d" % t].get("종류") not in 보.자료없는종류}
    쓸, 오류 = [], ""
    if 목:
        쓸, 달, 오류 = _첫두해칸(맥, 목)
    경보 = [옮김경보("첫 두 해 매출 근거", 오류, "첫 두 해")] if 오류 else []    # J29 와 같은 까닭 한 줄(잔고 소진 회사 · 옮기지 못함)
    return _결과(판, {"닻": 값, "추세B": 닻["추세B"][0], "권장목표": {"%d" % t: v for t, v in 목.items()}, "권장칸": 쓸, "못옮긴까닭": 오류,
                    "사람경보": 경보}, 쓸, 경보=경보,
               문구값={"닻1": (값["1"] or {}).get("종류") or "확인 불가", "g1": (값["1"] or {}).get("값"),
                     "닻2": (값["2"] or {}).get("종류") or "확인 불가", "g2": (값["2"] or {}).get("값"), "추세B": 닻["추세B"][0],
                     "쓰임": 닻["추세B쓰임"]})


def 규칙_매출구분답(맥, 카, 입):
    입.가("판단모형", "사람답", "매출구분")
    입.가("구조", "매출구분")
    r = _보정().매출구분답(맥.가정, 맥.회차, 맥.표)
    for k, v in r["원료"].items():
        입.입력["원료:" + k] = v
    return _결과(r["판정"], {"답": r["답"]}, 멈춤=r["멈춤"], 경보=[카["덮어쓸때경고"]] if r["답"] != 카["문턱"]["기본"] else [],
               문구값={"답": r["답"], "구분수": r["구분수"], "판정": r["판정"]})


def 규칙_연구개발분리(맥, 카, 입):
    낱 = 카["문턱"]["낱말"]
    줄들 = [x for x in (입.가("구조", "원가줄") or []) if any(w in ("%s" % x.get("이름", "")) for w in 낱)]
    자본화 = (입.가("구조", "투자") or {}).get("연구개발자본화") or "아니오"
    if not 줄들:
        판 = "연구개발 줄 없음"
    else:
        판 = "앵커 항등 재료가 없어 판관비 묶음 권장"
    경 = ["자본화 스위치는 끈다"] if 자본화 == "예" else []
    return _결과(판, {"줄수": len(줄들), "자본화": 자본화}, 경보=경, 문구값={"줄": len(줄들), "자본화": 자본화, "판정": 판})


def 규칙_상각률(맥, 카, 입):
    투 = 입.가("구조", "투자") or {}
    if (투.get("상각방식") or "상각률") != "상각률":
        return _결과("해당 없음(상각방식 %s)" % 투.get("상각방식"), 문구값={"적용": None})
    from 엔진.투자 import 관측상각률                          # noqa: PLC0415  재는 분모 = 엔진이 156 을 곱하는 분모
    비 = []
    for c in _실적FY(입):
        기초, 취득, 대체, 상 = (수((입.엔("기준", "8.CapEx", r) or {}).get(c)) for r in ("16", "17", "18", "19"))
        율 = 관측상각률(상, 기초, 취득, 대체)
        if 율 is not None:
            비.append(율)
    n = int(카["문턱"]["년"])
    쓸비 = 비[-n:]
    규 = _중앙(쓸비)
    e = 입.열()
    적용 = _첫값(맥, "156", e["자리"].get("예측.첫") if e else None)
    if 규 is None:
        return _결과("실적 상각률을 못 세웠다. 지금 값 그대로", 문구값={"해수": len(쓸비), "규칙": None, "적용": 적용})
    쓸 = [[자리, 규] for 자리 in _줄칸(맥, "156")]
    return _결과("상각률 실적 중앙", {"상각률": 규}, 쓸, 문구값={"해수": len(쓸비), "규칙": 규, "적용": 적용})


def 규칙_리스(맥, 카, 입):
    지금 = 입.가("스위치", "리스부채포함")
    규 = 카["문턱"]["포함값"]
    쓸 = [[["스위치", "리스부채포함"], 규]] if 지금 is not None else []
    return _결과("리스부채 %s" % 규, {"리스부채포함": 규}, 쓸, 문구값={"규칙": 규, "지금": 지금})


def 규칙_세율(맥, 카, 입):
    문 = 카["문턱"]
    법 = 입.가("구조", "법인세") or {}
    한계 = 수(입.가("WACC", "예측기간", "한계세율"))
    e = 입.열()
    쓸, 경, 판 = [], [], []
    실적 = None
    if e:
        fy = _실적FY(입)
        실적 = 수((입.엔("기준", "10.Tax", "21") or {}).get(fy[-1])) if fy else None
    lo, hi = 문["유효세율범위"]
    if 실적 is not None and not (lo <= 실적 <= hi):
        실적 = None
    if (법.get("세율방식") or "단일") != "단일":
        판.append("196 해당 없음(세율방식 %s)" % 법.get("세율방식"))
    elif 한계 is None:
        판.append("196 못 셈(한계세율 없음)")
    else:
        쓸 += [[자리, 한계] for 자리 in _줄칸(맥, "196")]
        판.append("196 한계세율 %s" % 꼴(한계, "%1"))
        if 실적 is not None and abs(실적 - 한계) > 문["경보차"]:
            경.append(카["덮어쓸때경고"])
    근200 = 입.가("근거", "200")
    if _줄칸(맥, "200"):
        공시 = next((r for r in _회사전망(맥, 입) if r["갈래"] == "공제"), None)
        if _딱지확인(근200, 문["확인딱지"]):
            공 = "원문 확인 그대로"
        elif 공시 and 공시["처분"] not in ("반영 안 함", "확인 불가"):
            공 = "공시 공제가 있어 0 을 쓰지 않음(%s)" % ("회사 전망 장부가 넣음" if 공시["처분"] == "반영" else "처분 전")
            if 공시["처분"] != "반영":
                경.append("공시된 세액공제가 있는데 회사 전망 장부에 처분이 없다. 넣거나 넣지 않는 까닭을 적는다")
        else:
            공 = "원문 미확인이라 0"
            쓸 += [[자리, 0] for 자리 in _줄칸(맥, "200")]
    else:
        공 = "해당 없음"
    판.append("200 %s" % 공)
    적용끝 = _첫값(맥, "196", e["자리"].get("예측.끝")) if e else None
    return _결과(" · ".join(판), {"실적": 실적, "한계": 한계}, 쓸, 경,
               {"실적": 실적, "끝": 한계, "적용끝": 적용끝, "공제": 공})


def 규칙_결손금(맥, 카, 입):
    문 = 카["문턱"]
    근 = 입.가("근거", "204")
    이연 = ((입.가("구조", "가치조정") or {}).get("이연법인세")) or "아니오"
    칸 = _줄칸(맥, "204")
    확인 = _딱지확인(근, 문["확인딱지"])
    쓸 = [] if 확인 else [[자리, 0] for 자리 in 칸]
    판 = "해당 없음(204 줄 없음)" if not 칸 else ("공시 확인 그대로" if 확인 else "확인 안 됨이라 0")
    e = 입.열()
    합 = None
    if 칸 and e:
        예측 = [c for c, a in e["속성"].items() if a.get("구분") == "예측"]
        원 = 얻기(맥.가정, ("가정", "204"))
        줄 = 원.get("공통") if "공통" in 원 else 원.get("기준")
        합 = sum(수((줄 or {}).get(c)) or 0.0 for c in 예측)
    경 = ["이연법인세 자산 · 부채는 브리지에 넣지 않는다(지금 넣음)"] if 이연 == "예" else []
    return _결과(판, {"확인": 확인}, 쓸, 경, {"판정": 판, "합": 합, "이연": "넣음" if 이연 == "예" else "넣지 않음"})


def 규칙_이자부부채(맥, 카, 입):
    차 = 수(입.엔("기준", "2.DCF", "61")) if 입.엔진됨() else None
    return _결과("키트 판정 규칙 결과", {"차감": 차}, 문구값={"차감": 차})


def 규칙_사이자본거래(맥, 카, 입):
    원 = 입.가("관측", "사이자본거래")
    목 = 원 if isinstance(원, list) else ((원 or {}).get("사건") if isinstance(원, dict) else None) or []
    목 = [x for x in 목 if isinstance(x, dict)]
    확 = sum(1 for x in 목 if any(("결과" in k) and x.get(k) for k in x))
    일 = sum(1 for x in 목 if "자기주식" in json.dumps(x, ensure_ascii=False) and not any(("결과" in k) and x.get(k) for k in x))
    return _결과("사건 %d건" % len(목), {"건수": len(목)}, 문구값={"건수": len(목), "확인": 확, "일할": 일})


def 규칙_시나리오축(맥, 카, 입):
    이 = 입.가("시나리오이야기") or {}
    축 = []
    for s in 시나리오들:
        for d in ((이.get(s) or {}).get("driver") or []) if isinstance(이.get(s), dict) else []:
            if d not in 축:
                축.append(d)
    값 = {s: (수(입.엔(s, "요약", "주당가치")) if 입.엔진됨() else None) for s in 시나리오들}
    return _결과("축 칸 %d개" % len(축), {"축": 축}, 문구값=dict(값, 축=" · ".join("%s" % x for x in 축) or "없음"))


def 규칙_성과급(맥, 카, 입):
    인 = 입.가("구조", "인건비") or {}
    율 = [k for k in 카["문턱"]["율키"] if 인.get(k) not in (None, "", "없음")]
    판 = "성과급 분리" if 율 else "실적 인건비율에 성과급을 품은 채 둔다"
    return _결과(판, {"분리": bool(율)}, 문구값={"산정": 인.get("산정방식") or "확인 불가", "성과급": "분리" if 율 else "품음"})


def 규칙_물가임금(맥, 카, 입):
    문 = 카["문턱"]
    통 = 입.가("메타", "표시통화")
    나 = 문["통화나라"].get(통)
    e = 입.열()
    첫 = e["자리"].get("예측.첫") if e else None
    문구값 = {"나라": 나 or "모름", "적용물가": _첫값(맥, "106", 첫), "적용임금": _첫값(맥, "504", 첫)}
    if not 나:
        return _결과("해당 없음(표시통화 %s)" % 통, 문구값=문구값)
    목 = 문["목표"][나]
    문구값.update(물가=목, 임금=목)
    경 = []
    파일나라 = {re.sub(r"^시장데이터_([A-Z]+)_.*$", r"\1", os.path.basename(p)) for p in 입.무늬("시장데이터_*_*.json")}
    if 파일나라 and 나 not in 파일나라:
        경.append(카["덮어쓸때경고"])
    쓸 = []
    for 줄 in ("106", "504"):
        쓸 += [[자리, 목] for 자리 in _줄칸(맥, 줄) if 자리[3] != "TV"]
    return _결과("물가 · 임금 %s 목표" % 나, {"물가": 목, "임금": 목}, 쓸, 경, 문구값)


def _순투자비(입, 열들):
    낸 = []
    앞 = None
    for c in 열들:
        m = 수((입.엔("기준", "2.DCF", "11") or {}).get(c))
        capex = 수((입.엔("기준", "8.CapEx", "31") or {}).get(c))
        상 = 수((입.엔("기준", "8.CapEx", "34") or {}).get(c))
        if 앞 is not None and m is not None and capex is not None and 상 is not None and capex - 상 > 0:
            낸.append((m - 앞) / (capex - 상))
        앞 = m
    return 낸


def _회사전망(맥, 입):
    """회사 전망 장부(`본선넘김.전망모으기`)의 줄에 처분을 붙인 것. 조사 산출 파일을 입력으로 적는다."""
    import 본선넘김 as _넘                                   # noqa: PLC0415
    for 이름 in ("매출스트림_웹조사.json", "투자능력.json", "동인원천.json"):
        입.입력["원료:" + 이름] = 파일해시(os.path.join(맥.raw, 이름)) or "없음"
    조정 = 입.가("관측", "계획조정") or []
    처 = {b: x for x in 조정 if isinstance(x, dict) for b in x.get("전망") or []}
    return [dict(r, 처분=(처.get(r["번호"]) or {}).get("처분"), 줄=처.get(r["번호"]) or {}) for r in _넘.전망모으기(맥.raw) if r["막음"]]


def 규칙_성장투자(맥, 카, 입):
    투 = 입.가("구조", "투자") or {}
    e = 입.열()
    적용 = _첫값(맥, "859", e["자리"].get("예측.첫") if e else None)
    계 = [r for r in _회사전망(맥, 입) if r["갈래"] == "투자"]
    세 = sum(1 for r in 계 if r["처분"] == "반영" and any("구조.투자.프로젝트" in "%s" % k.get("자리") for k in ((r["줄"].get("칸") or []) + ((r["줄"].get("다리") or {}).get("유출") or [])) if isinstance(k, dict)))
    계획 = "없음" if not 계 else "%d건 가운데 프로젝트로 세움 %d · 세우지 않음 %d" % (len(계), 세, len(계) - 세)
    if 투.get("프로젝트"):
        return _결과("프로젝트 CAPEX", 문구값={"방식": "프로젝트 CAPEX", "규칙": None, "적용": 적용, "계획": 계획})
    if 투.get("성장규칙") != "매출자본비율":
        return _결과("해당 없음(성장규칙 %s)" % (투.get("성장규칙") or "없음"), 문구값={"방식": "해당 없음", "규칙": None, "적용": 적용, "계획": 계획})
    비 = _순투자비(입, _실적FY(입))[-int(카["문턱"]["년"]):]
    규 = _중앙(비)
    if 규 is None:
        return _결과("실적 매출자본비율을 못 세웠다(업종 재료 없음)", 문구값={"방식": "매출자본비율", "규칙": None, "적용": 적용, "계획": 계획})
    if 투.get("성장대상") == "불변가격":
        return _결과("권장만(성장 투자는 판매단가를 뺀 매출을 보는데 실적 비율은 판매단가가 섞인 매출로 잰 값이다)", {"859": 규},
                   문구값={"방식": "매출자본비율(물량)", "규칙": 규, "적용": 적용, "계획": 계획})
    쓸 = [[자리, 규] for 자리 in _줄칸(맥, "859") if 자리[3] != "TV"]
    return _결과("매출자본비율 실적 중앙", {"859": 규}, 쓸, 문구값={"방식": "매출자본비율", "규칙": 규, "적용": 적용, "계획": 계획})


def 규칙_자본생산성(맥, 카, 입):
    실 = _순투자비(입, _실적FY(입))[-int(카["문턱"]["구간"]):]
    e = 입.열()
    연간 = [c for c, a in e["속성"].items() if a.get("종류") == "연간예측"] if e else []
    예 = _순투자비(입, 연간)
    a, b = (max(실) if 실 else None), (max(예) if 예 else None)
    판 = "못 셈" if a is None or b is None else ("실적 최대로 묶기 권고" if b > a else "통과")
    return _결과(판, {"실적최대": a, "예측최대": b}, 경보=[카["덮어쓸때경고"]] if 판.startswith("실적 최대") else [],
               문구값={"실적최대": a, "예측최대": b, "판정": 판})


# ── 사람 답 Q3 해자 · Q4 사이클 ───────────────────────────
_재료파일 = ("dart_앵커시계열.json", "앵커_시계열.json", "동인원천.json", "변화점.json", "국면.json")


def 해자사이클칸있나(가정):
    """가정 `판단모형.사람답` 에 해자 · 사이클 칸이 하나라도 있나. 없으면 해자 · 사이클 규칙은 권장만 한다(옛 동작)."""
    import 닫힘판정 as _닫                                   # noqa: PLC0415
    d = 얻기(가정, ("판단모형", "사람답"))
    return isinstance(d, dict) and any(k in d for k in _닫.사람칸선택)


def _사람답(맥, 입, 키):
    """`판단모형.사람답.<키>` = {"답", "근거": "_raw/사람답/<파일>"}. 돌려줌: (답 · None, 출처 글, 경보 목록).
    답이 「모름」 · 비었거나 선택지 밖이거나 사람 답 파일이 꼴을 못 갖추면 None(기본을 쓴다). 읽는 규칙은 `닫힘판정.사람칸읽기` 하나다."""
    import 닫힘판정 as _닫                                   # noqa: PLC0415
    원 = 입.가("판단모형", "사람답", 키)
    답, 근거, 상태, 경 = _닫.사람칸읽기(원, 맥.회차, 키)
    if 상태 == "못 받음":
        입.값("사람답근거:" + 키, "못 받음")
    if 답 is None:
        return None, ("칸 없음" if 상태 == "칸 없음" else "무응답"), ([경] if 경 else [])
    if 근거.get("줄해시"):                                 # 그 질문의 답 줄만 입력으로 센다(같은 파일에 다른 답 줄을 더해도 모형 닫힘이 다시 열리지 않는다)
        입.값("사람답근거:" + 키, {"파일": 근거["파일"], "답줄": 근거["답줄"], "줄해시": 근거["줄해시"]})
    else:
        입.값("사람답근거:" + 키, {"파일": 근거["파일"], "해시": 근거["해시"]})
    누가 = "AI 대리 답" if _닫.대리인가(근거) else "사람 답"
    if _닫.대리인가(근거):
        입.값("사람답대리:" + 키, _닫.대리표지)
    return 답, "%s %s" % (누가, os.path.basename(근거["파일"])), []


def _해자(맥, 입, 기본):
    답, 출처, 경 = _사람답(맥, 입, "해자")
    if 답 is None:
        return 입.값("해자", 기본), "기본값", 경
    return 입.값("해자", 답), 출처, 경


def 규칙_예측창(맥, 카, 입):
    문 = 카["문턱"]
    해자, _출, 경 = _해자(맥, 입, 문["해자기본"])
    권 = max(문["기본"], 문["해자소멸"].get(해자, 문["기본"]))
    상, 렴 = 입.가("기간", "상세추정연수"), 입.가("기간", "수렴연수")
    지금 = (수(상) or 0) + (수(렴) or 0)
    판 = "권장 %d년 · 지금 %d년" % (권, 지금)
    return _결과(판, {"권장": 권}, 경보=경 + ([] if 지금 >= 권 else ["예측 창이 권장보다 짧다(연장은 `연장.py`)"]),
               문구값={"권장": 권, "상세": 상, "수렴": 렴})


def _도구사이클(맥, 입):
    try:
        import 정상화 as _정                                 # noqa: PLC0415
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            r = _정.사이클판정(copy.deepcopy(맥.가정), 맥.가정경로)
        v = r.get("사이클")
    except Exception:                                        # noqa: BLE001
        v = None
    for p in _재료파일:
        입.입력["원료:" + p] = 파일해시(os.path.join(맥.raw, p)) or "없음"
    return 입.값("도구사이클", v)


def _사이클(맥, 입, 출처=False):
    """사람 사이클 답(사람 답 파일이 선 것)이 있으면 그 답, 없으면 `정상화.사이클판정`. 돌려줌: 참 · 거짓 · None(재료 없음).
    `출처` 가 참이면 (값, 출처 글, 경보, 도구 판정)."""
    답, 출처글, 경 = _사람답(맥, 입, "사이클")
    도구 = _도구사이클(맥, 입)
    if 답 is not None:
        v = 입.값("사이클", 답 == "예")
    else:
        v = 입.값("사이클", 도구)
        출처글 = "도구 판정" if 도구 is not None else "도구 판정 재료 없음"
    return (v, 출처글, 경, 도구) if 출처 else v


def _정상재료(맥, 입, 문, 사이클):
    """회사 정상 이익 · 관측 창 · 업종 기저. 정상화.py 표를 읽는다(네트워크 없음). 돌려줌: dict(못 세우면 정상 None)."""
    for k in (("관측", "대상영업이익률"), ("관측", "구조블록시작연도"), ("관측", "운영동종"), ("메타", "생애주기"),
              ("원천", "62"), ("원천", "66")):
        입.가(*k)
    for p in _재료파일:
        입.입력["원료:" + p] = 파일해시(os.path.join(맥.raw, p)) or "없음"
    try:
        import 정상화 as _정                                 # noqa: PLC0415
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            t = _정.정상화표(copy.deepcopy(맥.가정), 맥.가정경로)
    except Exception as x:                                   # noqa: BLE001
        return {"정상": None, "정상법": "정상화 표를 못 셌다(%s)" % type(x).__name__, "해수": 0}
    동곳 = t.get("운영동종출처")
    if 동곳 and 동곳 != "관측.운영동종":                       # 폴더의 운영 동종 파일을 이었으면 그 파일도 입력 지문에 남긴다
        try:
            이름 = os.path.relpath(동곳, 맥.raw).replace("\\", "/")
        except ValueError:                                   # 다른 드라이브(윈도)
            이름 = os.path.basename(동곳)
        입.입력["원료:" + 이름] = 파일해시(동곳) or "없음"
    시작 = t.get("구조블록시작연도")
    해들 = sorted((x for x in t["시계열"]["해"] if x.get("해") and 수(x.get("영업이익률")) is not None
                 and (not 시작 or x["해"] >= 시작)), key=lambda x: x["해"])
    n = int(문["관측최소년"])

    def 평균(창):
        if all(수(x.get("매출")) for x in 창):
            합 = sum(x["매출"] for x in 창)
            if 합 > 0:
                return sum(x["매출"] * x["영업이익률"] for x in 창) / 합, "매출가중"
        return sum(x["영업이익률"] for x in 창) / len(창), "산술"
    낸 = {"정상": None, "정상법": "확인 불가", "창": [], "블록평균": []}
    완결 = [b["매출가중영업이익률"] for b in t.get("블록") or [] if b.get("완결") and 수(b.get("매출가중영업이익률")) is not None]
    if 사이클 and t.get("사이클평균") is not None:
        낸.update(정상=t["사이클평균"], 정상법="사이클 평균(완결 블록 %d개)" % len(완결), 창=해들, 블록평균=완결)
    elif len(해들) >= n:
        창 = 해들 if 사이클 else 해들[-n:]
        v, 법 = 평균(창)
        낸.update(정상=v, 정상법="%s %d해 %s" % ("관측 전 해" if 사이클 else "최근", len(창), 법), 창=창)
    elif t.get("운영동종정상마진") is not None:
        낸.update(정상=t["운영동종정상마진"], 정상법="운영 동종 정상 영업이익률 중앙(%d곳)" % t.get("운영동종수", 0), 창=해들)
    mm = [x["영업이익률"] for x in 낸["창"]]
    낸["최저"], 낸["최고"] = (min(mm), max(mm)) if mm else (None, None)
    낸["해수"] = len(mm)
    곳 = "%s" % ((t.get("시계열") or {}).get("출처") or "")
    if "이음" in 곳 and 낸["정상"] is not None:              # 관측 키 앞 해를 다른 원천으로 이었으면 정상 이익 근거에 드러낸다
        m = re.search(r"앞 해 (\d+)개 이음", 곳)             # 공개 문구는 쉬운 말. 원천 키 · 파일 이름은 가정 근거 칸(정상화.py)에 남는다
        낸["정상법"] += (". 관측 해 일부%s를 다른 공시 실적 자료에서 이어 붙임. 기준(연결 · 별도)과 계정 범위가 같은지 확인"
                       % ("(앞 해 %s개)" % m.group(1) if m else ""))
    if t.get("운영동종정상마진") is not None:
        낸["기저"], 낸["기저법"] = t["운영동종정상마진"], "운영 동종 정상 영업이익률 중앙(%d곳)" % t.get("운영동종수", 0)
        낸["기저수"] = int(t.get("운영동종수") or 0)
    else:                                                    # 회사 자기 관측은 기저율이 아니다. 대용을 만들지 않는다
        낸["기저"], 낸["기저법"] = None, "업종 기저율 확인 불가"
        못씀 = t.get("운영동종못씀") or []
        if 못씀:                                             # 재료가 폴더에 있는데 안 썼으면 까닭을 근거에 남긴다
            낸["운영동종못씀"] = 못씀
            낸["기저법"] += (". 운영 동종 파일 %d개가 있으나 쓰지 않음(%s). 하나를 골라 `관측.운영동종` 에 옮겨 적는다"
                          % (len(못씀), " · ".join("%s: %s" % (x["파일"], x["까닭"]) for x in 못씀[:4])))
    입.값("정상재료", {k: 낸.get(k) for k in ("정상", "정상법", "최저", "최고", "해수", "기저", "기저법", "블록평균")})
    return 낸


def _사이클지속(재, 정, 문):
    """사이클 회사의 목표 수렴 속도 ρ(1.3.1 D3). 문턱 「로출처」 가 회사지속성이면 회사 영업이익률 편차(관측 해 이익률 − 정상 이익)의
    1차 자기상관 r 을 관측 쌍 수 n 만큼 기저율(사이클로) 쪽으로 수축한다: ρ = (n·r + k·ρ0) ÷ (n + k), k = 「수축표본」. 음수면 0(편차가 한 해 안에 사라짐).
    쌍이 둘 미만이거나 편차가 모두 0 이면 기저율. 돌려줌: (ρ, 근거 dict · None)."""
    ρ0 = 문["사이클로"]
    if 문.get("로출처") != "회사지속성":
        return ρ0, None
    e = [x["영업이익률"] - 정 for x in sorted(재.get("창") or [], key=lambda x: x.get("해") or 0) if 수(x.get("영업이익률")) is not None]
    n = len(e) - 1
    분모 = sum(x * x for x in e)
    if n < 2 or 분모 <= 0:
        return ρ0, {"출처": "기저율(관측 쌍 %d개)" % max(n, 0), "r": None, "n": max(n, 0), "k": 문["수축표본"], "기저": ρ0}
    r = sum(e[i] * e[i - 1] for i in range(1, len(e))) / 분모
    k = float(문["수축표본"])
    ρ = max(0.0, (n * r + k * ρ0) / (n + k))
    return ρ, {"출처": "회사지속성", "r": r, "n": n, "k": k, "기저": ρ0}


def _창평균(창):
    """여러 해 창의 평균 영업이익률. 매출이 모두 양수면 매출가중, 아니면 산술."""
    if all(수(x.get("매출")) and x["매출"] > 0 for x in 창):
        합 = sum(x["매출"] for x in 창)
        return sum(x["매출"] * x["영업이익률"] for x in 창) / 합
    return sum(x["영업이익률"] for x in 창) / len(창)


def _영구띠(해들, 정, 문, ρ):
    """영구 이익률 비관 · 낙관 띠(1.3.1 D5 결함 ①). 영구 이익률은 앞으로 모든 사이클의 평균이라, 그 흔들림은 한 해 극값이 아니라 여러 해 평균의 흩어짐이다.
    띠 = 정상 ∓ z(분위) × (「영구띠창」 해 이동 평균 이익률의 표준편차). 이어진 해 창이 「영구띠최소창」 개 이상이면 창 평균들의 표본 표준편차(이력에서 잰 값),
    모자라면 연 표준편차 ÷ √창 × √((1 + ρ) ÷ (1 − ρ))(1차 자기상관 ρ 인 해들의 평균 흔들림. ρ 는 이 카드의 수렴 속도). 관측이 두 해 미만이면 None.
    돌려줌: (비관, 낙관, 기록) · None."""
    from statistics import NormalDist                       # noqa: PLC0415
    L, q, 최소 = int(문["영구띠창"]), float(문["영구띠분위"]), int(문["영구띠최소창"])
    해 = sorted([x for x in 해들 if 수(x.get("영업이익률")) is not None], key=lambda x: x.get("해") or 0)
    if len(해) < 2:
        return None
    z = NormalDist().inv_cdf(q)
    창들 = [해[i:i + L] for i in range(len(해) - L + 1)
          if all(해[i + k].get("해") and 해[i + k + 1].get("해") == 해[i + k]["해"] + 1 for k in range(L - 1))]
    if len(창들) >= 최소:
        평 = [_창평균(c) for c in 창들]
        sd, 법 = statistics.stdev(평), "%d해 이동 평균 %d개의 표준편차" % (L, len(창들))
    else:
        연 = statistics.stdev([x["영업이익률"] for x in 해])
        r = min(max(float(ρ or 0.0), 0.0), float(문["영구띠자기상관상한"]))
        sd = 연 / math.sqrt(L) * math.sqrt((1 + r) / (1 - r))
        법 = "%d해 이동 평균 창 %d개(최소 %d개 미만). 연 표준편차 ÷ √%d × √((1 + ρ) ÷ (1 − ρ)), ρ %.2f" % (L, len(창들), 최소, L, r)
    return 정 - z * sd, 정 + z * sd, {"법": 법, "창": L, "창수": len(창들), "표준편차": sd, "분위": q, "z": z}


def _이익률매출기울기(해들, 최소):
    """회사 이력의 Δ영업이익률 ÷ Δ로그매출 기울기(이어진 해 쌍의 원점 지나는 최소제곱이 아니라 평균을 뺀 최소제곱). 쌍이 `최소` 개 미만이거나 매출이 0 이하면 None."""
    해 = sorted([x for x in 해들 if 수(x.get("영업이익률")) is not None and 수(x.get("매출")) and x["매출"] > 0], key=lambda x: x.get("해") or 0)
    쌍 = [(math.log(b["매출"] / a["매출"]), b["영업이익률"] - a["영업이익률"]) for a, b in zip(해, 해[1:])
          if a.get("해") and b.get("해") == a["해"] + 1]
    if len(쌍) < 최소:
        return None
    mx, my = sum(x for x, _ in 쌍) / len(쌍), sum(y for _, y in 쌍) / len(쌍)
    sxx = sum((x - mx) ** 2 for x, _ in 쌍)
    return (sum((x - mx) * (y - my) for x, y in 쌍) / sxx, len(쌍)) if sxx > 0 else None


def _영구판가(가정, 영구열, 문):
    """사이클 회사 영구 열 판가 수준(1.3.1 D3 · 문턱 「영구판가수준」). 「기준」 이면 비관 · 낙관의 판가 변동률 줄 영구 열을, 마지막 예측 해까지 쌓인
    판가 수준이 기준 시나리오 수준으로 돌아오게 둔다: (1 + 기준 영구 열) × 기준 누적 ÷ 그 시나리오 누적 − 1. 물량 차이만 영구에 남는다.
    판가는 사이클을 따라 평균으로 돌아온다는 뜻이다. 판가 줄 = 증가율 경로 구분의 단가 변동률 줄 · 수준 경로 구분의 단가 변동률 줄(영구 열이 있는 줄만).
    돌려줌: {(줄, 시나리오, 영구열): 값}. 「그대로」 거나 영구 열이 없으면 빈 사전."""
    if 문.get("영구판가수준") != "기준" or not 영구열:
        return {}
    A = 가정.get("가정") or {}
    줄 = []
    for s in ((가정.get("구조") or {}).get("매출구분") or []):
        n = s.get("번호")
        if not isinstance(n, int) or not 1 <= n <= 5:
            continue
        줄.append(str(30 + 8 * (n - 1) + 4) if s.get("경로") == "증가율" else str(600 + 10 * n + 3) if s.get("경로") == "수준" else None)
    낸 = {}
    for r in [x for x in 줄 if x]:
        벌 = A.get(r) or {}
        if not all(isinstance(벌.get(s), dict) and 수(벌[s].get(영구열)) is not None for s in 시나리오들):
            continue
        열 = [c for c in 벌["기준"] if c != 영구열]
        if any(수(벌[s].get(c)) is None for s in 시나리오들 for c in 열):
            continue
        누 = {s: math.prod(1 + 수(벌[s][c]) for c in 열) for s in 시나리오들}
        if any(v <= 0 for v in 누.values()):
            continue
        for s in ("비관", "낙관"):
            낸[(r, s, 영구열)] = (1 + 수(벌["기준"][영구열])) * 누["기준"] / 누[s] - 1
    return 낸


def _원가비율칸(가정):
    from 엔진.민감도 import _원가비율줄들                    # noqa: PLC0415
    return _원가비율줄들(가정)


def _마진들(eng, g, 시, 열들):
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        r = eng.계산(copy.deepcopy(g), 시)
    d = r["2.DCF"]
    낸 = {}
    for c in 열들:
        m, o = 수(d["11"].get(c)), 수(d["15"].get(c))
        낸[c] = (o / m) if m and o is not None else None
    return 낸


def _맞추기(맥, 목표경로, 문, 바탕=None):
    """원가 비율 줄(매출액비율 · 설비 계수 · 지표 계수)을 열마다 한 배율로 맞춰 영업이익률이 목표 경로가 되게 한다(엔진으로 뉴턴).
    돌려줌: ({(줄, 시, 열): 값}, 공통줄 집합, 못 맞춘 까닭 · None). 판단값을 만들지 않는다. 경로는 규칙이 정했고 이것은 칸 옮기기다."""
    eng = _엔진모듈()
    g = copy.deepcopy(맥.가정 if 바탕 is None else 바탕)        # 바탕 = 같은 규칙이 먼저 고친 칸(영구 판가)을 얹은 사본
    줄들 = _원가비율칸(g)
    if not 줄들:
        return {}, set(), "원가 비율 줄(매출액비율 · 설비 계수 · 지표 계수)이 없다"
    import 본선넘김 as _넘                                   # noqa: PLC0415
    지킨 = _넘.지킨열(맥.가정) if 맥 is not None else {}        # 1.3.3. 회사 전망을 넣은 칸은 빼고 나머지 줄로 맞춘다(맥 없이 부르는 분포 셈은 가정을 쓰지 않아 모든 줄로)
    공통 = set()
    for r in 줄들:
        if "공통" in g["가정"][r]:
            공통.add(r)
            g["가정"][r] = {s: copy.deepcopy(g["가정"][r]["공통"]) for s in 시나리오들}
    낸 = {}
    for s, 경 in 목표경로.items():
        열들 = list(경)
        칸 = {c: [r for r in 줄들 if 수((g["가정"][r].get(s) or {}).get(c)) and c not in 지킨.get((r, s), ())] for c in 열들}
        없는 = [c for c in 열들 if not 칸[c]]
        if 없는:
            return {}, 공통, "%s %s 열에 %s" % (s, 없는[0], "옮길 원가 비율 줄이 없다(모두 회사 전망을 넣은 칸)" if any(없는[0] in 지킨.get((r, s), ()) for r in 줄들)
                                              else "원가 비율 값이 없다")
        for _ in range(int(문["맞춤최대"])):
            지금 = _마진들(eng, g, s, 열들)
            if any(지금[c] is None for c in 열들):
                return {}, 공통, "%s 엔진 영업이익률을 못 셌다" % s
            차 = {c: 경[c] - 지금[c] for c in 열들}
            if max(abs(x) for x in 차.values()) <= 문["맞춤허용"]:
                break
            h = 1e-4
            시험 = copy.deepcopy(g)
            for c in 열들:
                for r in 칸[c]:
                    시험["가정"][r][s][c] *= (1 + h)
            옮 = _마진들(eng, 시험, s, 열들)
            for c in 열들:
                기울 = (옮[c] - 지금[c]) / h if 옮[c] is not None else None
                if not 기울 or 기울 >= 0:
                    return {}, 공통, "%s %s 열 영업이익률이 원가 비율에 반응하지 않는다" % (s, c)
                f = 1 + 차[c] / 기울
                if f <= 0:
                    return {}, 공통, "%s %s 열 목표 이익률 %s 에 원가 비율 줄만으로 닿지 못한다" % (s, c, 꼴(경[c], "%1"))
                for r in 칸[c]:
                    g["가정"][r][s][c] *= f
        else:
            return {}, 공통, "%s 맞춤이 수렴하지 않았다" % s
        for c in 열들:
            for r in 칸[c]:
                낸[(r, s, c)] = g["가정"][r][s][c]
    return 낸, 공통, None


def _칸놓기(g, 칸, 공통=()):
    """{(줄, 시, 열): 값} 을 g 에 놓는다. 공통 줄은 세 시나리오 벌로 편다(`_맞추기` 가 공통 줄을 펴서 맞춘 것과 같은 꼴)."""
    for (r, s, c), v in 칸.items():
        if r in 공통 and not isinstance(g["가정"][r].get(s), dict):
            g["가정"][r] = {ss: copy.deepcopy(g["가정"][r]["공통"]) for ss in 시나리오들}
        g["가정"][r][s][c] = v


def _줄펴기(g, 줄):
    """줄 값 사본 {번호: {시: {열: 값}}}(공통 줄은 세 시나리오로 편다). 실적 범위 판정의 맞춤 앞 값."""
    A = g.get("가정") or {}
    낸 = {}
    for r in 줄:
        v = A.get(r)
        if isinstance(v, dict) and "공통" in v:
            낸[r] = {s: copy.deepcopy(v["공통"]) for s in 시나리오들}
        elif isinstance(v, dict):
            낸[r] = copy.deepcopy(v)
    return 낸


def _판가참조(맥, 번호):
    """M-목표마진 이 판가 길 · 원가율 길을 고르는 바탕(1.3.1 D7): 이 카드가 쓴 줄(근거가 이 카드의 규칙 근거인 원가 비율 줄 · 판가 줄)을
    컴파일 끝 값(`사전컴파일.판가바탕기록` 의 원가전부)으로 돌린 사본. 그래서 고정점 다음 바퀴 · 다시 재기에서도 같은 바탕에서 같은 길을 고른다.
    기록이 없으면(판가 축이 없는 회사 · 옛 가정) 지금 가정. 맥이 더한 비용을 뺀 판(`_비용뺀맥`)이면 바탕에서도 뺀다."""
    if getattr(맥, "원맥", None) is not None:
        import 본선넘김 as _넘                               # noqa: PLC0415
        g = _판가참조(맥.원맥, 번호)
        return 맥.가정 if g is 맥.원맥.가정 else _넘.더한비용뺀(g)
    import 사전컴파일 as S                                   # noqa: PLC0415
    원 = S.판가바탕기록(맥.가정).get("원가전부")
    if not 원:
        return 맥.가정
    g = None
    for r, v in sorted(원.items()):
        if 규칙근거인가(얻기(맥.가정, ("근거", r)), 번호) and 얻기(맥.가정, ("가정", r)) != v:
            if g is None:
                g = copy.deepcopy(맥.가정)
            g["가정"][r] = copy.deepcopy(v)
    return g if g is not None else 맥.가정


def _원가범위밖(참, 후, 칸값):
    """원가 비율 맞춤(칸값)이 원가 줄을 실적 범위(사전컴파일 `맞춤범위밖` · D2b 와 같은 문턱) 밖으로 밀었나. 참 = 판정 바탕(맞춤 앞), 후 = 맞춘 가정."""
    import 사전컴파일 as S                                   # noqa: PLC0415
    줄 = sorted({k[0] for k in 칸값})
    return S.맞춤범위밖(후, 줄, _줄펴기(참, 줄)) if 줄 else []


def 원가율안옮김(가정):
    """목표 이익률에 맞추려고 원가 비율 줄을 옮기지 않는 판인가(1.5.0 · 사람 결정 2026-12-26). 컴파일과 같은 설정(`사전컴파일기본값.json`
    「목표이익률맞춤」 방식 인원)을 읽는다. 1.4 까지의 판이 지은 가정(목표 기록에 「길」 이 없거나, 원가 비율 줄의 근거가 M-목표마진 임)은
    그 판의 셈 그대로다. 1.5.0 부터 이 카드는 원가 비율 줄을 쓰지 않으므로 그 근거는 옛 판이 옮긴 값이라는 뜻이다."""
    import 사전컴파일 as S                                   # noqa: PLC0415
    m = 얻기(가정, ("관측", "목표영업이익률"))
    옛판 = (isinstance(m, dict) and bool(m.get("목표")) and not m.get("길")) or any(규칙근거인가(얻기(가정, ("근거", r)), "M-목표마진") for r in _원가비율칸(가정))
    return (S._기본("목표이익률맞춤") or {}).get("방식") == "인원" and not 옛판


def _판가되돌릴칸(맥, 번호, 영구열, 결합열):
    """이 카드가 앞서 옮긴 판가 칸 가운데 컴파일 끝 값과 다른 칸 {(줄, 시, 열): 컴파일 값}(1.5.0). 판가 길을 쓰지 않게 되면 앞 판의 값이 남지 않게 돌린다.
    결합 분위가 맡은 비관 · 낙관 예측 칸은 뺀다(한 칸의 주인은 하나)."""
    import 사전컴파일 as S                                   # noqa: PLC0415
    참 = _판가참조(맥, 번호)
    if 참 is 맥.가정:
        return {}
    결합줄 = set(얻기(맥.가정, ("관측", "결합분위", "줄")) or []) if 결합열 else set()
    return {(r, s, c): v for r in S.판가바탕기록(맥.가정).get("줄") or [] if 규칙근거인가(얻기(맥.가정, ("근거", r)), 번호)
            for s in 시나리오들 for c, v in (얻기(참, ("가정", r, s)) or {}).items()
            if not (r in 결합줄 and s != "기준" and c != 영구열) and not 같은가(얻기(맥.가정, ("가정", r, s, c)), v)}


def _판가길(맥, 카, 맞출, 문, 영구열, 결합열, 되돌림시=(), 판가만=False):
    """M-목표마진 판가 길(1.3.1 D7). 컴파일 판가 길(사전컴파일 `판가맞춤` · D6)과 같은 차례: 판가 축이 있는 회사는 판가 줄로 이익률 경로를 먼저
    맞추고(열마다 판가 수준 배율 하나 · 원가 비율 줄은 그대로 · 근거리 해 판가 칸은 그대로), 맞춘 판가 수준이 회사 판가 이력 범위 밖으로 밀리거나
    닿지 못하면 원가율 길로 간다. 재료 · 범위 · 근거리 해는 컴파일과 같은 함수(`판가길재료` · `판가범위밖` · `판가얹을열`)다.
    결합 분위가 비관 · 낙관 판가 예측 칸을 맡은 판(결합열)이면 그 시나리오는 영구 열만 판가로 맞추고 나머지 열은 원가 비율로 맞춘다(한 칸의 주인은 하나).
    되돌림시(1.3.1 D7 · D3 영구판가수준 = 기준): 그 시나리오의 영구 열은 판가로 맞추지 않는다. 예측 열을 판가로 맞춘 뒤 영구 열 판가를
    기준 시나리오 수준으로 되돌리고(`_영구판가` · 물량 차이만 영구에 남김) 영구 열 이익률은 원가 비율로 맞춘다.
    판가만(1.5.0 · `원가율안옮김`): 판가로 맞추지 않는 열은 원가 비율로도 맞추지 않고 그대로 둔다(그 열의 이익률은 결과다).
    판정은 `_판가참조` 바탕에서 한다. 돌려줌: None(판가 축 없음 · 꺼짐 · 판가 길을 끈 셈) · {"씀": False, "까닭"}(맞춰 보지 못했으면 독자에게 보일 까닭 「글」 도) · {"씀": True, 판칸, 원칸, 공통, 기록, 되돌림}."""
    import 사전컴파일 as S                                   # noqa: PLC0415
    if 얻기(맥.가정, ("관측", "목표영업이익률", "판가", "끔")) is True:
        return None
    재, 까 = S.판가길재료(맥.가정)
    if 재 is None:
        return None
    if 까:
        return {"씀": False, "까닭": 까, "글": "회사의 지난 판매단가 흐름을 셈할 실적이 없습니다"}
    if not S.판가바탕기록(맥.가정):
        return {"씀": False, "까닭": "컴파일 끝 원가 · 판가 줄 기록(관측.목표영업이익률.판가.원가전부 · 관측.판가판정바탕)이 없어 판가 길의 판정 바탕을 세울 수 없다(설계도에서 다시 지으면 선다)",
                "글": "맞추기 앞의 판매단가 기록이 가정에 남아 있지 않습니다"}
    사표 = 사람표(맥)
    줄 = [r for r in 재["줄"] if not 공시칸인가(맥, ["가정", r]) and not 사람값인가(맥, ["가정", r], 사표)]
    if not 줄:
        return {"씀": False, "까닭": "판가 줄이 모두 접수번호 있는 공시 칸 · 사람 값 칸이라 판가로 맞추지 않는다", "글": "판매단가가 모두 공시 값이거나 사람이 정한 값이라 옮기지 않습니다"}
    얹 = {c for cs in S.판가얹을열(copy.deepcopy(맥.가정), 줄).values() for c in cs}     # 엔진이 받은 가정을 고칠 수 있어 사본으로
    성장 = any(r not in S._판가기준기간대비줄(맥.가정) for r in 줄)
    결합줄 = set(얻기(맥.가정, ("관측", "결합분위", "줄")) or []) if 결합열 else set()
    F = {}
    for s, 목 in 맞출.items():
        F[s] = [c for c in 목 if c in 얹 or (c == 영구열 and 성장)]
        if s != "기준" and 결합줄 & set(줄):
            F[s] = [c for c in F[s] if c == 영구열]
        if s in 되돌림시:
            F[s] = [c for c in F[s] if c != 영구열]
    if not any(F.values()):
        return {"씀": False, "까닭": "근거리 해 뒤에 판가로 맞출 열이 없다", "글": "판매단가를 따로 옮길 수 있는 해가 없습니다"}
    남 = {} if 판가만 else {s: {c: t for c, t in 목.items() if c not in F[s]} for s, 목 in 맞출.items()}
    참 = _판가참조(맥, 카["번호"])
    마지막 = [c for c in 얹 if c != 영구열]
    마지막 = max(마지막, key=lambda c: (_해(c) or 0)) if 마지막 else None
    되 = (영구열, set(되돌림시), 마지막) if 되돌림시 and 영구열 else None
    # 1.3.1 D8. 사이클 판가 줄 지수의 연 변동 띠(그 줄 구분이 대표비중 이상일 때만 · 아니면 경보만)와 영구 열 판가 이음 문턱
    띠 = S.판가연변동띠(맥.가정, 줄)
    재 = dict(재, 띠=띠 if 띠.get("건다") else None, 영구열=영구열, 마지막=마지막,
             이음문턱=float(((S._기본("목표이익률맞춤") or {}).get("판가길") or {})["영구판가이음문턱"]))
    결 = _판가길한번(맥, 참, 맞출, F, 남, 줄, 문, 재, 판정=True, 되=되)
    if 결.get("까닭"):
        return {"씀": False, "까닭": 결["까닭"]}
    if 결.get("되뺌"):                                          # 판정 바탕에서 마개로 되돌리지 않기로 한 시나리오는 영구 열을 판가로
        F = 결["F"]
        남 = {s: {c: t for c, t in 목.items() if c not in F.get(s, [])} for s, 목 in 맞출.items()}
        되 = (영구열, set(되돌림시) - set(결["되뺌"]), 마지막) if 되 else None
    if 참 is not 맥.가정:                                     # 판정은 바탕에서, 쓸 값은 지금 가정에서(이미 맞춘 칸이면 그대로 선다)
        뺌 = 결.get("되뺌")
        결 = _판가길한번(맥, 맥.가정, 맞출, F, 남, 줄, 문, 재, 판정=False, 되=되)
        if not 결.get("까닭") and 뺌:
            결["기록"]["되돌림뺌"] = 뺌
        if 결.get("까닭"):
            return {"씀": False, "까닭": 결["까닭"]}
    결["기록"].update(줄=줄, 열={s: list(v) for s, v in F.items() if v})
    return dict(결, 씀=True)


def _판가사실(맥, 판길):
    """1.3.1 D8 사실 기록(값을 쓰지 않는다): 사이클 판가 줄 구분 판정(K3) · 연 판가 변동 띠와 막힌 몫 넘김(K2) · 이력 밖 근거리 해(K2-3 (라)).
    판가 축 후보 줄이 없으면 None. 띠를 걸지 않는 회사(표본 부족 · 대표비중 미만, 사람 결정 H4)와 근거리 · 잔여 열이 이력 범위나 띠 밖인 칸은 경보로 남긴다.
    돌려줌: {구분판정, 연변동(넘김 포함), 근거리밖, 경보}."""
    import 사전컴파일 as S                                   # noqa: PLC0415
    후보 = S.판가축후보줄(맥.가정)
    if not 후보:
        return None
    구분 = S.판가구분판정(맥.가정, 후보)
    줄 = [r for r in 후보 if 구분[r]["사이클"]]
    띠 = S.판가연변동띠(맥.가정, 줄)
    넘 = list(((판길 or {}).get("기록") or {}).get("넘김") or []) if 판길 and 판길.get("씀") else []
    재, _ = S.판가길재료(맥.가정)
    근 = S.판가근거리밖(맥.가정, 재, 띠) if isinstance(재, dict) and 재.get("이력") else []
    경 = []
    if not 띠.get("건다"):
        경.append("연 판가 변동 띠를 걸지 않았다(%s). 사이클 판가 줄의 연 변동은 고치지 않고 이 경보와 레터 사실 문장만 남긴다" % 띠.get("까닭"))
    for x in 근:
        if x["무엇"] == "범위":
            경.append("%s %s 판가 수준 %.3f 이 회사 판가 이력 %s 끝(%s %.3f) 밖이다. 고치지 않는다(근거 꼴 %s)" % (
                x["시나리오"], x["열"], x["수준"], x["쪽"], x["끝열"], x["끝"], x["근거꼴"]))
        else:
            경.append("%s %s %s번 줄 판가 연 변동 %+.1f%% 가 회사 연 변동 띠 %+.1f%% ~ %+.1f%% 밖이다. 고치지 않는다(근거 꼴 %s)" % (
                x["시나리오"], x["열"], x["줄"], math.expm1(x["로그변동"]) * 100, math.expm1(x["띠"][0]) * 100, math.expm1(x["띠"][1]) * 100, x["근거꼴"]))
    for x in 넘:
        받 = x.get("받은로그변동")
        경.append("%s %s %s번 줄 판가 연 변동이 회사 연 변동 띠 밖이라 띠 끝에 두고 막힌 로그 변동 %.4f 를 %s 로 넘겼다. %s 은 이익률 경로에 다시 맞추어 실제로 받은 로그 변동은 %s 다(그 해 영업이익률은 경로와 다르다)" % (
            x["시나리오"], x["열"], x["줄"], x["막힌로그변동"], x["받은열"], x["받은열"], "%.4f" % 받 if 받 is not None else "잴 수 없음"))
    return {"구분판정": 구분, "연변동": dict(띠, 넘김=넘), "근거리밖": 근, "경보": 경}


def _띠넘김(w, 줄, F, 영구열, 띠, 마지막):
    """사이클 판가 줄 지수의 연 변동을 띠 [하, 상](로그) 안에 둔다(1.3.1 D8 (나) · 사람 결정 H3). 판가 길 열(F 의 연간 예측 열) 차례로
    로그 변동 + 앞에서 넘어온 몫이 띠 밖이면 그 해를 띠 끝에 두고 남은 몫을 다음 열 판가에 더한다. 이 함수 안에서는 막힌 해부터 받은 해까지
    로그 변동 합이 그대로다. 그러나 `_판가길한번` 은 다음 바퀴에 받은 열을 M-목표마진 경로 이익률에 다시 맞춘다(사람 결정 H7, K2-6 앞세움).
    받은 열 이익률은 앞 해 매출 · 설비 · 감가상각에도 걸리므로 받은 열이 실제로 받는 몫은 막힌 몫과 다르다. 실제로 받은 몫은
    `_판가길한번` 이 최종 판가에서 다시 재어 넘김 기록 「받은로그변동」 에 싣는다. 넘김을 받는 열은 마지막 연간 예측 열(마지막 수렴 열) 앞 열까지다.
    마지막 열에 몫이 남거나 그 열 변동이 띠 밖이면 못 넘김.
    돌려줌: ({(줄, 시, 열): 값}, 넘김 [{시나리오, 줄, 열, 막힌로그변동, 받은열, 받은열넘김앞로그변동}], {시: 막힌 열 묶음}, 못 넘긴 까닭 또는 None)."""
    import 사전컴파일 as S                                   # noqa: PLC0415
    lo, hi = 띠
    누 = S._판가기준기간대비줄(w)
    칸, 넘, 막 = {}, [], {}
    for s, cs in F.items():
        대상 = [c for c in cs if c != 영구열]
        if not 대상:
            continue
        for r in 줄:
            ix = S.판가줄지수(w, r, s)
            차례 = list(ix)
            열 = [c for c in 차례 if c in 대상]
            if not 열 or 차례.index(열[0]) == 0:
                continue
            앞수 = ix[차례[차례.index(열[0]) - 1]]
            d = []
            prev = 앞수
            for c in 열:
                if ix[c] <= 0 or prev <= 0:
                    return {}, [], {}, "%s %s 줄 %s 판가 지수가 0 이하라 연 변동을 잴 수 없다" % (s, r, c)
                d.append(math.log(ix[c] / prev))
                prev = ix[c]
            끝 = 열.index(마지막) if 마지막 in 열 else len(열) - 1
            몫, 새 = 0.0, list(d)
            for i, c in enumerate(열):
                x = d[i] + 몫
                if i >= 끝:                                    # 마지막 연간 예측 열은 넘김을 받지 않는다(늘 목표에 닿는 열)
                    if abs(몫) > 1e-12 or not (lo - 1e-12 <= d[i] <= hi + 1e-12):
                        return {}, [], {}, ("%s %s 줄 연 판가 변동이 띠 %.1f%% ~ %+.1f%% 밖이고 마지막 수렴 열 %s 앞까지 넘겨도 남는다(남은 로그 변동 %.4f)"
                                            % (s, r, math.expm1(lo) * 100, math.expm1(hi) * 100, c, x if abs(몫) > 1e-12 else d[i]))
                    새[i] = d[i]
                    continue
                if x < lo - 1e-12 or x > hi + 1e-12:
                    e = lo if x < lo else hi
                    새[i], 몫 = e, x - e
                    넘.append({"시나리오": s, "줄": r, "열": c, "막힌로그변동": round(몫, 12), "받은열": 열[i + 1],
                               "받은열넘김앞로그변동": round(d[i + 1], 12)})
                    막.setdefault(s, set()).add(c)
                else:
                    새[i], 몫 = x, 0.0
            if 새 == d:
                continue
            lv = 앞수
            for i, c in enumerate(열):
                lv_새 = lv * math.exp(새[i])
                if r in 누:
                    칸[(r, s, c)] = lv_새 - 1
                else:
                    칸[(r, s, c)] = math.exp(새[i]) - 1
                lv = lv_새
    return 칸, 넘, 막, None


def _되돌림막힘(g0, w, 칸, 문, 마지막):
    """되돌린 시나리오 영구 열 원가 비율 칸(칸 = {(줄, 시, 영구열): 값})이 되돌림을 지우는 마개인가(1.3.1 D5 · 1.3.1 D7).
    마지막 예측 열 원가 비율의 「영구원가율이음배」 넘게 뛰거나, 원가 줄 실적 범위(사전컴파일 `맞춤범위밖` 과 같은 문턱) 밖으로 g0 보다 더 밀리거나 0 밑이면
    (배수, 까닭 글), 아니면 None."""
    import 사전컴파일 as S                                   # noqa: PLC0415
    import 자체검사 as JJ                                    # noqa: PLC0415
    실 = JJ.원가줄실적율(w)
    하비 = float(JJ._판단경보문턱()["원가줄실적대비하한"])
    상비 = float(S._기본("목표이익률맞춤")["실적대비상한"])
    배, 밖 = [], []
    for (r, s, c), v in 칸.items():
        앞 = 수((((w["가정"].get(r) or {}).get(s)) or {}).get(마지막)) if 마지막 else None
        if 앞 and v and 앞 > 0 and v > 0:
            배.append(max(v / 앞, 앞 / v))
        k = next((k for k, rr in S.COST_RATIO_ROW.items() if str(rr) == r), None)
        if k in 실 and 실[k][1]:
            율 = 실[k][1]
            a = 수((((g0["가정"].get(r) or {}).get(s) or (g0["가정"].get(r) or {}).get("공통") or {})).get(c))
            if v < 0 or (not 율 * 하비 <= v <= 율 * 상비 and (a is None or abs(v - 율) > abs(a - 율) + 1e-12)):
                밖.append("%s %s %s %.2f%%(실적의 %.2f배)" % (S.원가율이름(w, r), s, c, v * 100, v / 율))
    큰 = max(배) if 배 else None
    if 큰 is not None and 큰 > 문["영구원가율이음배"]:
        return 큰, "영구 열 원가 비율이 마지막 예측 열의 %.2f 배(문턱 %s 배)" % (큰, 문["영구원가율이음배"])
    if 밖:
        return 큰, "영구 열 원가 비율이 실적 범위 밖(%s)" % " · ".join(밖[:3])
    return None


def _받은몫(w, x):
    """넘김 기록 하나에 받은 열이 실제로 받은 로그 변동을 싣는다(1.3.1 D8 사람 결정 H7). 최종 판가(w)에서 받은 열 로그 변동을 다시 재고
    넘김 앞 받은 열 로그 변동을 뺀다. 기록만 하고 값을 고치지 않는다. 판단값 없음."""
    import 사전컴파일 as S                                   # noqa: PLC0415
    y = dict(x)
    ix = S.판가줄지수(w, x["줄"], x["시나리오"])
    a, b = ix.get(x["열"]), ix.get(x["받은열"])
    if a and b and a > 0 and b > 0 and x.get("받은열넘김앞로그변동") is not None:
        y["받은열최종로그변동"] = round(math.log(b / a), 12)
        y["받은로그변동"] = round(y["받은열최종로그변동"] - x["받은열넘김앞로그변동"], 12)
    return y


def _판가길한번(맥, g0, 맞출, F, 남, 줄, 문, 재, 판정=True, 되=None):
    """g0 에서 판가 열 맞춤(F 열) · 남은 열 원가 비율 맞춤(남)을 번갈아 닿을 때까지 하고, 판정이면 판가 수준 · 원가 줄 실적 범위를 본다.
    되 = (영구열, 시나리오 묶음, 마지막 예측 열): 판가 열 맞춤 뒤 그 시나리오 영구 열 판가를 기준 수준으로 되돌리고(`_영구판가`, 쓸 수 있는 판가 줄만)
    영구 열 이익률은 원가 비율로 맞춘다. 판정이면 되돌린 시나리오의 영구 열 원가 비율이 마개(`_되돌림막힘`)인지 보고, 마개면 그 시나리오만
    되돌리지 않고 영구 열을 판가로 맞춘다(되뺌 · D5 결함 ⑥ 과 같은 마개). 판정이 아니면 넘겨받은 되 묶음 그대로 한다."""
    import 사전컴파일 as S                                   # noqa: PLC0415
    eng = _엔진모듈()
    허, 최대 = float(문["맞춤허용"]), int(문["맞춤최대"])
    w = copy.deepcopy(g0)
    F = {s: list(v) for s, v in F.items()}
    판칸, 원칸, 공통, 되돌린, 되뺌 = {}, {}, set(), {}, {}
    되시 = set(되[1]) if 되 else set()
    판목 = {s: {c: 맞출[s][c] for c in F[s]} for s in F if F[s]}
    남목 = {s: dict(m) for s, m in 남.items() if m}
    넘김기록, 막힌 = {}, {}                                    # 1.3.1 D8: 한 번 띠 끝에 둔 열은 뒤 바퀴에서 다시 맞추지 않는다(막힌 열 · 그 열 판가 칸 고정)
    for _ in range(8):                                       # 남은 열의 원가가 판가 열 이익률을 조금 옮길 수 있어 번갈아 맞춘다
        판목지금 = {s: {c: t for c, t in m.items() if c not in 막힌.get(s, ())} for s, m in 판목.items()}
        칸, _L, 못 = S.판가열맞춤(w, {s: m for s, m in 판목지금.items() if m}, 줄, 허, 최대, 재["배율찾기"])
        if 못:
            return {"까닭": "판가 길로 닿지 못함: %s" % 못}
        _칸놓기(w, 칸)
        판칸.update(칸)
        if 재.get("띠"):                                      # 1.3.1 D8. 연 판가 변동 띠 밖 해는 띠 끝에 두고 남은 몫을 다음 해로 넘긴다
            칸3, 넘3, 막3, 못3 = _띠넘김(w, 줄, {s_: list(F.get(s_, ())) for s_ in 판목}, 재.get("영구열"), 재["띠"]["띠"], 재.get("마지막"))
            if 못3:
                return {"까닭": "판가 길의 연 판가 변동 띠 넘김: %s" % 못3}
            _칸놓기(w, 칸3)
            판칸.update(칸3)
            for x in 넘3:                                     # 처음 막힌 때의 막힌 몫을 장부에 남긴다(뒤 바퀴는 그 열을 띠 끝에 고정)
                넘김기록.setdefault((x["시나리오"], x["줄"], x["열"]), x)
            for s_, cs in 막3.items():
                막힌.setdefault(s_, set()).update(cs)
        if 되시:
            돌 = {k: v for k, v in _영구판가(w, 되[0], 문).items() if k[1] in 되시 and k[0] in 줄}
            _칸놓기(w, 돌)
            판칸.update(돌)
            되돌린.update(돌)
        if not 남목 and not 막힌:
            break
        if 남목:                                              # 1.3.1 D8: 띠 넘김이 막힌 열을 옮기면 감가상각 따위 열 사이 이음으로 다른 열 이익률도 옮아 수렴 판정까지 간다
            칸2, 공2, 못2 = _맞추기(맥, 남목, 문, w)
            if 못2:
                return {"까닭": "판가 길에서 판가로 맞추지 않는 열을 원가 비율로 맞추지 못함: %s" % 못2}
            공통 |= 공2
            _칸놓기(w, 칸2, 공2)
            원칸.update(칸2)
            if 판정 and 되시:
                막 = {s: _되돌림막힘(g0, w, {k: v for k, v in 칸2.items() if k[1] == s and k[2] == 되[0]}, 문, 되[2]) for s in sorted(되시)}
                막 = {s: x for s, x in 막.items() if x}
                if 막:
                    for s, x in 막.items():                      # 그 시나리오는 되돌리지 않는다: 영구 열 원가 비율 · 판가를 g0 로 돌리고 영구 열을 판가로 맞춘다
                        되뺌[s] = {"배": round(x[0], 4) if x[0] else None, "까닭": x[1]}
                        되시.discard(s)
                        for k in [k for k in 원칸 if k[1] == s and k[2] == 되[0]]:
                            r = k[0]
                            _칸놓기(w, {k: 수((((g0["가정"].get(r) or {}).get(s) or (g0["가정"].get(r) or {}).get("공통") or {})).get(k[2]))})
                            del 원칸[k]
                        for k in [k for k in 되돌린 if k[1] == s]:
                            _칸놓기(w, {k: 얻기(g0, ("가정", k[0], s, k[2]))})
                            del 되돌린[k]
                            판칸.pop(k, None)
                        판목.setdefault(s, {})[되[0]] = 맞출[s][되[0]]
                        F.setdefault(s, []).append(되[0])
                        남목.get(s, {}).pop(되[0], None)
                        if s in 남목 and not 남목[s]:
                            del 남목[s]
                    continue
        if all(abs(맞출[s][c] - v) <= 허 for s in 판목 for c, v in _마진들(eng, w, s, [c_ for c_ in 판목[s] if c_ not in 막힌.get(s, ())]).items()
               if v is not None):
            break
    else:
        return {"까닭": "판가 · 원가 비율 번갈아 맞춤이 수렴하지 않았다"}
    # 1.3.1 D8 (가) · K1. 영구 판가는 마지막 연간 예측 열을 잇는다: 영구 열 판가 수준 ÷ 마지막 연간 예측 열 판가 수준(전체 · 판가 줄 지수)이
    # 1 에서 영구판가이음문턱 넘게 벗어나면 판가 길을 쓰지 않는다(값을 자르지 않고 까닭)
    if 재.get("이음문턱") is not None and 재.get("영구열") and 재.get("마지막"):
        영, 끝, 문턱 = 재["영구열"], 재["마지막"], 재["이음문턱"]
        밖 = []
        for s in 판목:
            if 영 not in F.get(s, ()):
                continue
            L = S._판가수준(w, s)
            if L.get(영) and L.get(끝) and abs(L[영] / L[끝] - 1) > 문턱:
                밖.append("%s 전체 %.4f" % (s, L[영] / L[끝]))
            for r in 줄:
                ix = S.판가줄지수(w, r, s)
                if ix.get(영) and ix.get(끝) and abs(ix[영] / ix[끝] - 1) > 문턱:
                    밖.append("%s %s 줄 %.4f" % (s, r, ix[영] / ix[끝]))
        if 밖:
            return {"까닭": "영구 열 판가 수준이 마지막 연간 예측 열 %s 과 이어지지 않는다(영구 ÷ 마지막 %s · 문턱 ±%s)" % (끝, " · ".join(밖), 문턱)}
    후수준 = {s: {c: v for c, v in S._판가수준(w, s).items() if c in F.get(s, ())} for s in 시나리오들}
    if 판정:
        전수준 = {s: S._판가수준(copy.deepcopy(g0), s) for s in 시나리오들}
        밖 = S.판가범위밖(전수준, 후수준, 재["하"], 재["상"], 열=F)
        if 밖:
            return {"까닭": "판가 줄로 이익률 경로를 맞추면 " + S.판가범위밖글(밖, 재["하"], 재["상"], 재["이력글"])}
        원밖 = _원가범위밖(g0, w, 원칸)
        if 원밖:
            return {"까닭": "판가로 맞추지 않는 열의 원가 비율 맞춤이 " + " / ".join(S._범위밖글(x) for x in 원밖)}
    기록 = {"씀": True, "수준": {s: {c: round(v, 6) for c, v in 후수준[s].items()} for s in 시나리오들 if 후수준[s]},
          "범위": [round(재["하"], 6), round(재["상"], 6)], "이력원천": 재["이력글"]}
    if 되뺌:
        기록["되돌림뺌"] = 되뺌
    기록["넘김"] = [_받은몫(w, x) for _k, x in sorted(넘김기록.items())]
    return {"판칸": 판칸, "원칸": 원칸, "공통": 공통, "기록": 기록, "되돌림": 되돌린, "되뺌": 되뺌, "F": F}


다시맞춤적용 = "씀(다시맞춤)"


def 다시맞춤닫음(가정, 번호, 목표=None):
    """사전컴파일 `--다시맞춤` 이 이 카드의 목표로 영구기간 영업이익률을 닫았나(`관측.목표영업이익률.닫음`).
    목표를 주면 남은 맞춤 목표가 그 값과 같을 때만 참이다(답이 바뀌어 규칙 목표가 달라졌으면 닫힘이 아니다).
    닫음에 「시나리오」 가 있으면(순서 묶음 영구 적자 시나리오만 닫음) 그 시나리오만 맞댄다."""
    m = 얻기(가정, ("관측", "목표영업이익률"))
    닫 = m.get("닫음") if isinstance(m, dict) else None
    if not isinstance(닫, dict) or 닫.get("규칙") != 번호:
        return False
    if 목표 is None:
        return True
    남 = m.get("목표") or {}
    return all(isinstance(남.get(s), (int, float)) and 목표.get(s) is not None and abs(float(남[s]) - float(목표[s])) <= 1e-9
               for s in 닫음시나리오(닫))


def 닫음시나리오(닫):
    """다시맞춤이 판단 모형 목표로 닫은 시나리오. 「시나리오」 칸이 없으면 세 시나리오 모두(설계도 목표에 맞춤 줄이 닿지 못해 닫은 경우)."""
    시 = (닫 or {}).get("시나리오") if isinstance(닫, dict) else None
    return [x for x in 시나리오들 if x in 시] if isinstance(시, list) and 시 else list(시나리오들)


def _지킨해(맥):
    """회사 전망을 넣은 열(`본선넘김.지킨열`) 가운데 M-목표마진 이 따로 볼 것 두 벌 {시나리오: {열}}.
    돌려줌: (판가 축 줄을 지킨 열, 값 있는 원가 비율 줄이 모두 묶인 열). 원가 줄 몇 개만 지킨 열은 어느 쪽도 아니다(나머지 줄 · 판가로 맞춘다)."""
    import 본선넘김 as _넘                                   # noqa: PLC0415
    import 사전컴파일 as S                                   # noqa: PLC0415
    지 = _넘.지킨열(맥.가정)
    if not 지:
        return {s: set() for s in 시나리오들}, {s: set() for s in 시나리오들}
    원, A = _원가비율칸(맥.가정), 맥.가정["가정"]
    판 = {s: {c for r in S.판가축줄(copy.deepcopy(맥.가정)) for c in 지.get((r, s), ())} for s in 시나리오들}
    묶 = {s: {c for c in set().union(*(지.get((r, s), ()) for r in 원))
             if all(c in 지.get((r, s), ()) for r in 원 if 수((A[r].get(s) or A[r].get("공통") or {}).get(c)))} for s in 시나리오들}
    return 판, 묶


def _비용뺀맥(맥):
    """회사 계획으로 더한 비용을 뺀 판의 맥락(`본선넘김.더한비용뺀`). 더한 비용이 없으면 맥 그대로."""
    import 본선넘김 as _넘                                   # noqa: PLC0415
    g = _넘.더한비용뺀(맥.가정)
    if g is 맥.가정:
        return 맥
    본 = 맥락(g, 맥.가정경로, 표=맥.표, 표해시=맥.표해시)
    본.원맥 = 맥
    return 본


def _지킴어김(지킨, 가정, 자리, v):
    """자리에 v 를 쓰면 회사 전망을 넣은 칸(지킨 = `본선넘김.지킨열`)이 바뀌나. 자리 = [가정, 번호] 또는 [가정, 번호, 시나리오, 열]."""
    if not 지킨 or 자리[0] != "가정":
        return False
    for (r, s), 열 in 지킨.items():
        if r != "%s" % 자리[1] or (len(자리) > 2 and 자리[2] not in (s, "공통")):
            continue
        for c in 열:
            if len(자리) > 3 and 자리[3] != c:
                continue
            새 = v if len(자리) > 3 else v.get(c) if len(자리) == 3 else (v.get(s) or v.get("공통") or {}).get(c)
            벌 = 얻기(가정, ("가정", r))
            if not 같은가(새, ((벌.get(s) or 벌.get("공통") or {}) if isinstance(벌, dict) else {}).get(c)):
                return True
    return False


def 규칙_목표이익률(맥, 카, 입, 맞춤=True, 배율=None):
    """`_목표이익률셈` 의 결과에 공개 문구의 적용 표기(`적용글`)를 붙이고, 비슷한 회사 기준의 회사 수가 분위표 공개 문턱(`공개문턱.회사`)에 못 미치면 문구의 그 숫자를 「확인 불가」 로 둔다.
    값 · 경로 · 멈춤은 셈 그대로다(문구값만 고친다)."""
    r = _목표이익률셈(맥, 카, 입, 맞춤, 배율)
    if 카드쓰기(카, r.get("값")) != "가정칸":               # 권장만 내는 회사는 이 목표에 맞추려 한 적이 없다
        for d in (r["값"], r["문구값"]):
            d.pop("결과이익률", None)
            d.pop("결과까닭", None)
    v = r["문구값"]
    if v:
        수_, 최소 = v.pop("_기저수", None), _기저최소관측(맥)
        if v.get("기저") is not None and 수_ is not None and 최소 is not None and 수_ < 최소:
            v["기저"] = None
            v["기저법"] = "운영 동종 %d곳뿐이라 싣지 않음. 비슷한 회사 통계는 %d곳 이상일 때만 싣는다" % (수_, 최소)
        결, 글 = v.pop("결과이익률", None), v.pop("결과까닭", None)
        v["적용글"] = _목표적용글(맥, v)
        if 결:
            v["적용글"] += " %s 원가 비율을 옮기지 않고 결과를 그대로 썼습니다(%s)." % (
                "판매단가를 목표에 따로 맞추지 못했습니다. %s. 그래서" % 글 if 글 else "판매단가로 목표에 닿지 못한 시나리오는",
                " · ".join("%s 목표 %s, 결과 %s" % (s, 꼴(x["목표"], "%1"), 꼴(x["결과"], "%1")) for s, x in 결.items()))
    return r


def _기저최소관측(맥):
    """비슷한 회사 통계를 공개 문구에 싣는 최소 회사 수 — 키트 분위표(`기저율표_KR.json`)에 이미 있는 `공개문턱.회사`
    (새 문턱을 만들지 않는다). 표를 못 읽으면 None(숨기지 않음)."""
    import 기저율표 as T                                     # noqa: PLC0415
    n = 수(((T.표읽기() or {}).get("공개문턱") or {}).get("회사"))
    return int(n) if n is not None else None


def _목표적용글(맥, v):
    """M-목표마진 공개 문구의 적용 표기. 이번 값에 쓰지 않았으면(권장만 · 멈춤 · 못 맞춤) 답이 반영되지 않았다고 적고,
    다시맞춤이 닫았으면 설계도 목표 셋을 이 목표로 바꾼 사실을 적는다. 답이 없으면(기본값 · 무응답) 빈 글."""
    적 = "%s" % (v.get("적용") or "")
    if 적 == 다시맞춤적용:
        닫 = 얻기(맥.가정, ("관측", "목표영업이익률", "닫음"))
        설 = ((닫 or {}).get("설계도목표") if isinstance(닫, dict) else None) or {}
        설 = 설 if isinstance(설, dict) else {}
        닫시 = 닫음시나리오(닫)
        if len(닫시) < len(시나리오들) and all(수(설.get(s)) is not None for s in 닫시):
            return (" 설계도 목표 영업이익률 %s 는 원가 순서를 지키면 영구 적자라 이 목표로 바꿨고, 나머지 시나리오는 설계도 목표를 그대로 두었습니다."
                    % " · ".join("%s %s" % (s, 꼴(설[s], "%1")) for s in 닫시))
        if all(수(설.get(s)) is not None for s in 시나리오들):
            return (" 설계도 목표 영업이익률 비관 %s · 기준 %s · 낙관 %s 를 세 시나리오 모두 이 목표로 바꿨습니다."
                    % tuple(꼴(설[s], "%1") for s in 시나리오들))
        return " 설계도 목표 영업이익률을 세 시나리오 모두 이 목표로 바꿨습니다."
    if 적 == "씀":
        return ""
    답있음 = any("%s" % (v.get(k) or "").startswith(("사람 답", "AI 대리 답")) for k in ("해자출처", "사이클출처"))
    return " 해자 · 사이클 답은 이번 값에 반영되지 않았습니다." if 답있음 else ""


def _재료없음뿐(재):
    """`_정상재료` 결과가 재료가 없어서만 비었나. 운영 동종 파일이 있는데 못 쓴 경우(읽기 실패 · 날짜 다름 · 사람이 고를 파일 여럿)와
    정상화 표 예외(도구 실패)는 자료 부족이 아니다. 그 멈춤에는 「자료없음」 을 달지 않아 투자자 모드에서도 그대로 막는다."""
    return not 재.get("운영동종못씀") and not ("%s" % (재.get("정상법") or "")).startswith("정상화 표를 못 셌다")


def _결과이익률(전부, 목표, 영구열, 시들):
    """영구기간 영업이익률이 목표에 닿지 않은 시나리오의 두 값 {시: {목표, 결과}}(1.5.0). 닿았거나 엔진이 안 서면 빈 사전."""
    import 자체검사 as _검                                   # noqa: PLC0415
    낸 = {}
    for s in 시들 if 전부 and 영구열 else ():
        o, n = (수(전부[s]["2.DCF"][r].get(영구열)) for r in ("15", "11"))
        if n and o is not None and abs(o / n - 목표[s]) > _검.목표허용():
            낸[s] = {"목표": 목표[s], "결과": o / n}
    return 낸


def _목표이익률셈(맥, 카, 입, 맞춤=True, 배율=None, 묶음=False):
    """해자 · 사이클 답이 목표 영업이익률 · 수렴 속도 · 비관 바닥을 정하고, 판매단가를 그 경로에 맞춘다. 닿지 못하면 결과 이익률을 쓴다(1.5.0).
    1.4 까지의 판이 지은 가정과 「측정」 셈은 판매단가로 닿지 못하면 원가 비율 줄을 맞춘다.
    가정에 `판단모형.사람답` 의 해자 · 사이클 칸이 없으면 값을 보이기만 한다(옛 동작).
    `맞춤` = False 면 경로까지만, 「측정」 이면 업종 기저가 없어도(기저 = 회사 정상) 맞춘 칸을 낸다(사후 대조 셈 전용. 가정에 쓰지 않는다).
    1.3.1 D5 결합 분위: 비관 · 낙관 목표의 기준 목표 대비 편차에 배율 {시나리오: κ} 를 곱한다. 배율을 주지 않으면 결합 분위가 켜진 회사에서
    `_결합풀이` 가 푼 κ 를 쓴다(결합 분위 카드가 매출 축에 곱한 것과 같은 κ. 이익률 칸의 주인은 그대로 이 카드다).
    1.3.3 회사 전망을 넣은 칸: 판가 줄을 지킨 해만 근거리 해처럼 둔다. 원가 비율 줄로 맞춰야 하는데 그 줄이 모두 묶인 해가 있으면
    `묶음` = True 로 다시 셈해 그 해도 근거리 해처럼 둔다. 계획으로 더한 비용은 뺀 판에서 맞추고, 그 비용만큼 그 해 이익률이 낮게 남는다."""
    반응셈 = 배율 is not None                               # 1.3.1 D8. 결합 분위 풀이의 반응 셈(κ 로 줄인 사본)에서는 사실 기록을 세지 않는다
    문 = 카["문턱"]
    켜짐 = 입.값("해자사이클칸", 해자사이클칸있나(맥.가정))
    창카 = next((c for c in 맥.표["카드"] if c["번호"] == 문["소멸카드"]), None)
    해자, 해출, 경 = _해자(맥, 입, 창카["문턱"]["해자기본"] if 창카 else 문["해자기본"])
    사, 사출, 경2, 도구 = _사이클(맥, 입, 출처=True)
    경 = 경 + 경2
    사 = bool(사)
    if 사출 == "도구 판정 재료 없음":
        경.append("사이클 판정 재료가 없어 사이클 아님으로 본다")
    소멸 = 창카["문턱"]["해자소멸"].get(해자) if 창카 else None
    재 = _정상재료(맥, 입, 문, 사)
    완 = 사 and bool(재.get("블록평균")) and ("%s" % (재.get("정상법") or "")).startswith("사이클 평균")   # 완결 사이클 평균으로 정상이 섰다
    # 1.3.1 D3. 완결 사이클이 없는 사이클 회사는 관측 전 해 매출가중 평균을 정상으로 영구 열만 쓴다(카드 `영구열대상` · 예측 기간 칸은 쓰지 않는다)
    영구만 = (사 and not 완 and 카.get("영구열대상") == "사이클"
           and ("%s" % (재.get("정상법") or "")).startswith("관측 전 해") and "매출가중" in ("%s" % (재.get("정상법") or "")))
    영구 = {s: (수(입.엔(s, "요약", "영구기간영업이익률")) if 입.엔진됨() else None) for s in 시나리오들}
    문구값 = {"해자": 해자, "해자출처": 해출, "사이클": "예" if 사 else "아니오", "사이클출처": 사출,
           "정상": 재.get("정상"), "정상법": 재.get("정상법"), "기저": 재.get("기저"), "기저법": 재.get("기저법"),
           "목표비관": None, "목표기준": None, "목표낙관": None, "로": None, "소멸": 소멸, "바닥": None,
           "적용": ("씀" if 카드쓰기(카, {"사이클": 사, "완결사이클": 완, "영구만": 영구만}) == "가정칸" else "권장만") if 켜짐 else "권장만(가정에 해자 · 사이클 답 칸이 없다)",
           "영구비관": 영구["비관"], "영구기준": 영구["기준"], "영구낙관": 영구["낙관"], "_기저수": 재.get("기저수")}
    if 사출.startswith("사람") and not 사 and 도구:              # 도구는 사이클인데 사람은 아니라 했다. 경보로 넘기지 않고 사람 재확인을 받는다
        return _결과("멈춤: 지난 실적은 사이클 모양이다(도구 판정 사이클). 사람 답 「아니오」 를 다시 확인받는다(사람 재확인)",
                   {"해자": 해자, "사이클": 사, "도구사이클": 도구}, 경보=경, 문구값=dict(문구값, 적용="멈춤(사람 재확인)"), 멈춤=True)
    if 재.get("운영동종못씀"):
        경.append(재["기저법"])
    if 재.get("정상") is None:
        return _결과("회사 정상 이익을 못 세웠다(관측 %s해 · %s)" % (재.get("해수", 0), "운영 동종 파일 %d개 안 씀. 까닭은 경보" % len(재["운영동종못씀"])
                                                         if 재.get("운영동종못씀") else "운영 동종 없음"),
                   {"해자": 해자, "사이클": 사}, 경보=경, 문구값=문구값, 멈춤=켜짐,
                   자료없음=_재료없음뿐(재) and "구하지 못한 자료: 회사 정상 이익률을 세울 만큼의 지난 실적(관측 %s해)과 비슷한 회사 영업 자료. "
                          "그래서 영구기간 목표 영업이익률은 규칙으로 정하지 않았고 가정에 적힌 이익률 경로를 그대로 두었습니다." % 재.get("해수", 0))
    정, 기 = 재["정상"], 재["기저"]
    기저없음 = 기 is None
    if 기저없음 and 영구만:                                   # 사이클 회사의 목표 = 정상 이익이라 기저를 쓰지 않는다. 영구 열만 쓴다
        경.append("업종 기저율(업종 이익률 분포 중앙) 확인 불가. 완결 사이클이 없는 사이클 회사라 영구 열 목표는 관측 전 해 매출가중 정상 이익으로 서고 기저는 쓰지 않는다")
    elif 기저없음 and not 완:
        경.append("업종 기저율(업종 이익률 분포 중앙) 확인 불가. 대용을 만들지 않는다. 목표 이익률은 보이기만 하고 가정 칸을 쓰지 않는다")
    elif 기저없음:                                            # 완결 사이클 회사는 목표 = 정상 이익(완결 사이클 평균)이라 기저를 쓰지 않는다
        경.append("업종 기저율(업종 이익률 분포 중앙) 확인 불가. 완결 사이클 회사라 목표는 회사 정상 이익으로 서고 기저는 쓰지 않는다")
    경.append("업종 상한(q90) 재료 없음. 목표 이익률 상한을 두지 않았다")
    if 사:                                                   # 사이클 회사의 기준은 정상 이익(완결 사이클 평균). 해자 감액을 겹치지 않는다
        목 = 정
    else:
        밑 = 정 if 기저없음 else 기
        if 정 < 밑:
            목 = 정 + 문["하한가중"] * (밑 - 정)
            if 해자 == "넓음":
                경.append("해자 답과 실적이 맞지 않는다(넓음인데 회사 정상 이익률이 기저 아래)")
        else:
            목 = 밑 + 문["해자가중"][해자] * (정 - 밑)
    로근거 = None
    if 사:
        로, 로근거 = _사이클지속(재, 정, 문)
    else:
        덧 = 얻기(맥.가정, ("메타", "생애주기", "덧표지"))
        덧 = ["%s" % x for x in 덧] if isinstance(덧, list) else []
        형 = next((문["덧표지형"][x] for x in 덧 if x in 문["덧표지형"]), "그밖")
        로 = 문["로형"][형]
        if 해자 == "없음":
            로 = min(로, 문["없음로상한"])
    # 비관 · 낙관 폭은 정상 이익에 앵커(설계 4절). 1.3.1 D5 결함 ①: 한 해 극값 · 완결 블록 최소 · 최대가 아니라 여러 해 평균의 흩어짐(`_영구띠`)
    띠 = _영구띠(재.get("창") or [], 정, 문, 로)
    if 띠:
        비, 낙, 띠기록 = 띠
    else:
        비, 낙, 띠기록 = 정, 정, {"법": "관측 두 해 미만이라 띠 없음(비관 · 낙관 = 정상)"}
    날목표 = {"비관": min(비, 목), "기준": 목, "낙관": max(낙, 목)}
    목표 = {s: max(문["영구하한"], v) for s, v in 날목표.items()}
    if 배율 is None and 켜짐 and isinstance(얻기(맥.가정, ("관측", "결합분위")), dict):
        풀 = _결합풀이(맥)
        배율 = 풀.get("κ") if 풀.get("상태") == "씀" else None
    if 배율:
        입.값("결합배율", {s: 배율.get(s) for s in ("비관", "낙관")})
        목표 = dict(목표, **{s: max(문["영구하한"], 목표["기준"] + 배율[s] * (목표[s] - 목표["기준"])) for s in ("비관", "낙관") if 수(배율.get(s)) is not None})
    문구값.update(목표비관=목표["비관"], 목표기준=목표["기준"], 목표낙관=목표["낙관"], 로=로)
    if 켜짐 and 다시맞춤닫음(맥.가정, 카["번호"], 목표):      # 사전컴파일 다시맞춤이 이 목표로 영구 이익률을 닫았다(관측.목표영업이익률.닫음)
        문구값["적용"] = 다시맞춤적용
    if not 입.엔진됨():
        return _결과("엔진이 안 돌아 경로를 못 셌다", {"목표": 목표}, 경보=경, 문구값=문구값, 멈춤=켜짐)
    e = 입.열()
    속 = e["속성"]
    끝실 = e["자리"].get("FY실적.끝")
    o0 = 수((입.엔("기준", "2.DCF", "15") or {}).get(끝실))
    매0 = 수((입.엔("기준", "2.DCF", "11") or {}).get(끝실))
    if not 매0 or o0 is None:
        return _결과("마지막 실적 회계연도 영업이익률을 못 셌다", {"목표": 목표}, 경보=경, 문구값=문구값, 멈춤=켜짐)
    m0 = o0 / 매0
    t0 = 속[끝실]["시작"] + 속[끝실]["년"]
    예측 = [c for c in e["열"] if 속[c].get("구분") == "예측"]
    τ = {c: 속[c]["시작"] + 속[c]["년"] - t0 for c in 예측}
    근거리 = [c for c in 예측 if τ[c] <= 문["근거리년"] + 1e-9]   # 첫 두 해는 실적 · 추세(기존 칸)에서 잇는다. 쓰지 않는다
    뒤 = [c for c in 예측 if c not in 근거리]
    영구열 = e["자리"].get("영구")
    # 1.3.3. 회사 전망을 넣은 판가 칸(처분 「반영」)이 있으면 그 열을 그 시나리오의 근거리 해처럼 둔다. 앞에서부터 이어진 열만 받는다
    지킴, 묶인 = _지킨해(맥)
    if 묶음:
        지킴 = {s: 지킴[s] | 묶인[s] for s in 시나리오들}
    본 = _비용뺀맥(맥)                                        # 계획으로 더한 비용을 뺀 판. 이익률 경로와 맞춤은 이 판에서 선다
    if 본 is not 맥:
        입.값("더한비용뺀판", 정규해시(본.가정.get("가정")))
        if 본.엔진()[0] is None:
            return _결과("멈춤: 회사 계획으로 더한 비용(더한값)을 뺀 가정으로 엔진이 서지 않는다(%s)" % 본.엔진()[1], {"목표": 목표}, 경보=경, 문구값=dict(문구값, 적용="멈춤"), 멈춤=True)

    def 이익률(s_, c_, 판=본):
        읽 = 입.엔 if 판 is 맥 else (lambda s__, *자: 엔진값(본.엔진()[0][s__], list(자)))
        o_, m_ = 수((읽(s_, "2.DCF", "15") or {}).get(c_)), 수((읽(s_, "2.DCF", "11") or {}).get(c_))
        return o_ / m_ if m_ and o_ is not None else None
    가까 = {}
    for s in 시나리오들:
        가까[s] = list(근거리)
        for c in 뒤:
            if c not in 지킴[s] or c == 영구열:
                break
            가까[s].append(c)
    상세 = {s: [c for c in 뒤 if c not in 가까[s] and 속[c].get("구간") != "수렴"] for s in 시나리오들}
    수렴 = {s: [c for c in 뒤 if c not in 가까[s] and 속[c].get("구간") == "수렴"] for s in 시나리오들}
    if any(지킴.values()):
        입.값("지킨해", {s: sorted(v) for s, v in 지킴.items() if v})
    # 1.3.1 D5 결합 분위: 이 카드 경로가 닿지 않는 예측 열(근거리 해 · 영구 열만 쓰는 회사의 예측 열)의 비관 · 낙관 이익률도 같은 κ 로 줄인다.
    # 목표 = 지금 기준 이익률 + κ × (컴파일이 남긴 설계 시나리오 이익률 - 설계 기준 이익률)(`관측.결합분위.이익률`)
    결합열 = {}
    설이 = 얻기(맥.가정, ("관측", "결합분위", "이익률")) if 배율 else 없음
    if 배율 and isinstance(설이, dict):
        기마 = {c: 이익률("기준", c) for c in 예측}

        def 설계차(s_, c_):                                  # 설계 이익률에는 더한 비용이 들어 있다. 시나리오마다 다른 몫은 뺀 판에 맞게 뺀다
            d = 설이[s_][c_] - 설이["기준"][c_]
            return d if 본 is 맥 else d - sum(부 * ((이익률(x, c_, 맥) or 0.0) - (이익률(x, c_) or 0.0)) for x, 부 in ((s_, 1), ("기준", -1)))
        for s in ("비관", "낙관"):
            k_ = 수(배율.get(s))
            if k_ is None:
                continue
            결합열[s] = {c: 기마[c] + k_ * 설계차(s, c) for c in 예측
                       if c != 영구열 and c not in 지킴[s] | 묶인[s] and 기마[c] is not None and 수((설이.get(s) or {}).get(c)) is not None
                       and 수((설이.get("기준") or {}).get(c)) is not None}
    경로, 출발 = {}, {}
    for s in 시나리오들:
        T = 목표[s]
        if 가까[s] and 가까[s][-1] in 결합열.get(s, {}):
            ms, τs = 결합열[s][가까[s][-1]], τ[가까[s][-1]]
        elif 가까[s]:
            c0 = 가까[s][-1]
            m = 이익률(s, c0)
            ms, τs = (m if m is not None else m0), τ[c0]
        else:
            ms, τs = m0, 0.0
        출발[s] = ms
        경로[s] = {c: T + (ms - T) * 로 ** (τ[c] - τs) for c in 상세[s]}
    # 1.3.1 D5 결함 ②: 사이클 회사의 바닥 · 꼭대기는 매출과 함께 움직인다. 비관은 기준 대비 매출 편차가 가장 깊은 해, 낙관은 가장 높은 해에
    # 기준 경로 + β × 그 해 로그 매출 편차를 두고(β = 회사 이력 Δ영업이익률 ÷ Δ로그매출 기울기) 그 뒤 ρ 로 목표에 돌아온다. 평소 경로보다 바깥일 때만 둔다
    바닥 = {}
    기울 = _이익률매출기울기(재.get("창") or [], int(문["바닥최소쌍"])) if 사 and any(상세.values()) else None
    # 1.3.1 D7. 매출 편차는 이 카드가 쓴 칸을 컴파일 값으로 돌린 바탕(`_판가참조`)에서 잰다. 판가 길은 매출을 옮기므로 지금 가정으로 재면
    # 다음 바퀴 목표가 이 카드의 앞 바퀴 값에 끌려 간다(고정점이 서지 않는다). 바탕이 지금 가정과 같으면 지금처럼 입력 기록으로 읽는다
    참 = _판가참조(맥, 카["번호"])
    if 참 is not 맥.가정:
        입.값("판가참조", 정규해시(참.get("가정")))
        참엔 = 맥.엔진(참)[0] or {}

        def 매출(s_, c_):
            return 수(((참엔.get(s_) or {}).get("2.DCF") or {}).get("11", {}).get(c_))
    else:
        def 매출(s_, c_):
            return 수((입.엔(s_, "2.DCF", "11") or {}).get(c_))
    if 기울:
        β = 기울[0]
        for s in ("비관", "낙관"):
            D = {}
            for c in 상세[s] + [c for c in 가까[s] if c not in 근거리]:   # 1.3.3. 지킨 해도 꼭대기 · 바닥일 수 있다
                a, b = 매출(s, c), 매출("기준", c)
                if a and b and a > 0 and b > 0:
                    D[c] = math.log(a / b)
            if not D:
                continue
            cs = (min if s == "비관" else max)(D, key=lambda c: (D[c], τ[c]))
            if cs not in 상세[s]:                            # 꼭대기 · 바닥이 지킨 해면 새로 세우지 않는다. 경로는 이미 지킨 해의 이익률에서 목표로 간다
                continue
            기율 = 경로["기준"].get(cs)
            if 기율 is None:                                 # 기준 시나리오가 회사 전망을 넣어 지킨 해면 지금 기준 이익률에서 잰다
                기율 = 이익률("기준", cs)
                if 기율 is None:
                    continue
            X = 기율 + β * D[cs]
            if (X < 경로[s][cs]) if s == "비관" else (X > 경로[s][cs]):
                T = 목표[s]
                for c in 상세[s]:
                    if τ[c] >= τ[cs]:
                        경로[s][c] = T + (X - T) * 로 ** (τ[c] - τ[cs])
                바닥[s] = {"열": cs, "이익률": X, "매출편차": D[cs], "β": β, "쌍": 기울[1]}
    for s in 시나리오들:
        T, p = 목표[s], 경로[s]
        끝 = p[상세[s][-1]] if 상세[s] else 출발[s]
        for i, c in enumerate(수렴[s], 1):
            p[c] = 끝 + (T - 끝) * i / len(수렴[s])
        if 영구열:
            p[영구열] = T
    if "비관" in 바닥:
        문구값["바닥"] = 바닥["비관"]["이익률"]
    값 = {"해자": 해자, "사이클": 사, "완결사이클": 완, "영구만": 영구만, "정상": 정, "기저": 기, "출발": m0, "근거리끝": 출발, "목표": 목표, "로": 로, "소멸": 소멸,
         "경로": 경로, "최저": 재.get("최저"), "최고": 재.get("최고"), "해수": 재.get("해수"), "영구띠": 띠기록,
         "바닥꼭대기": 바닥 if 바닥 else ("이력 기울기 없음(이어진 해 쌍 %s개 미만)" % 문["바닥최소쌍"] if 사 and any(상세.values()) else None)}
    if any(지킴.values()):
        값["지킨해"] = {s: sorted(v) for s, v in 지킴.items() if v}
    if 로근거:
        값["로근거"] = 로근거
    if 결합열:
        값["결합배율"] = {s: 배율.get(s) for s in ("비관", "낙관")}
        값["결합열"] = sorted({c for s in 결합열 for c in 결합열[s] if 영구만 or c not in (경로.get(s) or {})})
    창 = (수(입.가("기간", "상세추정연수")) or 0) + (수(입.가("기간", "수렴연수")) or 0)
    if 소멸 and 창 < 소멸:
        경.append("예측 창 %d년이 해자 소멸 기간 %d년보다 짧다(창 연장은 J14 · `연장.py`)" % (창, 소멸))
    if not 켜짐:
        return _결과("권장만. 목표 이익률 기준 %s(해자 %s · %s)" % (꼴(목, "%1"), 해자, 해출), 값, 경보=경, 문구값=문구값)
    if m0 > 0 and any(v <= 문["영구하한"] for v in 날목표.values()):   # 이익 나는 계속기업에 영구 이익률 0 을 두지 않는다
        return _결과("멈춤: 마지막 실적 이익률 %s 인데 영구기간 목표 이익률이 하한(%s) 이하다. 구조 단절이면 단절 뒤 관측만 쓴다(관측.구조블록시작연도)"
                   % (꼴(m0, "%1"), 꼴(min(날목표.values()), "%1")), 값, 경보=경, 문구값=dict(문구값, 적용="멈춤"), 멈춤=True)
    if not 맞춤:
        return _결과("권장만. 목표 이익률 기준 %s(해자 %s · %s)" % (꼴(목, "%1"), 해자, 해출), 값, 경보=경, 문구값=문구값)
    if not 영구만:                                            # 영구 열만 쓰는 회사는 예측 열을 건드리지 않아 이어짐을 보지 않는다
        import 사전컴파일 as _S                              # noqa: PLC0415
        for s in 시나리오들:
            끊 = [c for c in 뒤 if c in 지킴[s] and c not in 가까[s] and c != 영구열]
            if 끊:
                return _결과("멈춤: " + _S.지킨해멈춤글(s, 끊, [c for c in 뒤 if c not in 가까[s]]), 값, 경보=경, 문구값=dict(문구값, 적용="멈춤"), 멈춤=True)
    if 기저없음 and not 완 and not 영구만 and 맞춤 != "측정":            # 완결 사이클 회사는 기저 없이 목표가 선다(1.3.1). 그 밖은 기저 없으면 권장만
        # 다시맞춤이 순서 묶음 영구 적자 시나리오만 이 목표로 닫았으면(`다시맞춤닫음` · 닫음 「시나리오」) 적용과 자료없음 글이 그 사실을 적는다
        닫시 = 닫음시나리오(얻기(맥.가정, ("관측", "목표영업이익률", "닫음"))) if 문구값["적용"] == 다시맞춤적용 else []
        return _결과("권장만. 업종 기저율 확인 불가(목표 기준 %s 는 기저 = 회사 정상으로 본 값)" % 꼴(목, "%1"), 값, 경보=경,
                   문구값=dict(문구값, 적용=다시맞춤적용 if 닫시 else "권장만(업종 기저율 확인 불가)"), 멈춤=True,
                   자료없음=_재료없음뿐(재) and "구하지 못한 자료: 같은 업종 회사들의 영업이익률 분포. " + (
                       "그래서 목표 영업이익률은 권장만 냈고, 원가 순서를 지키면 영구 적자가 되는 %s 시나리오만 이 목표(지난 실적으로 셈한 값)로 맞췄습니다. "
                       "나머지 시나리오는 가정에 적힌 이익률 경로를 그대로 두었습니다." % " · ".join(닫시) if 닫시 else
                       "그래서 목표 영업이익률은 권장만 냈고 가정에 적힌 이익률 경로를 그대로 두었습니다."))
    안옮김 = 맞춤 != "측정" and 원가율안옮김(맥.가정)                       # 1.5.0. 판가로만 맞춘다. 영구 판가 되돌림은 원가 비율로 이익률을 맞추는 셈이라 함께 쓰지 않는다
    판가칸 = _영구판가(맥.가정, 영구열, 문) if 사 and not 안옮김 else {}       # 1.3.1 D3. 사이클 회사 영구 열 판가 수준은 기준 시나리오로(물량 차이만 영구에 남긴다)
    if 영구만 and not 영구열:
        return _결과("권장만. 영구기간 열이 없어 영구 열 목표를 쓰지 않는다", 값, 경보=경, 문구값=dict(문구값, 적용="권장만"))
    맞출 = {s: ({영구열: p[영구열]} if 영구만 else dict(p)) for s, p in 경로.items()}   # 영구만: 영구 열 칸만 맞춘다(예측 기간 칸은 그대로)
    for s, 열목 in 결합열.items():                            # 결합 분위: 경로가 닿지 않는 예측 열도 κ 로 줄인 이익률에 맞춘다
        for c, v in 열목.items():
            맞출[s].setdefault(c, v)

    def 짓기(판):
        바 = copy.deepcopy(본.가정)
        for (r, s, c), v in 판.items():
            바["가정"][r][s][c] = v
        return (바,) + _맞추기(본, 맞출, 문, 바)
    # 1.3.1 D7. 판가 축 회사는 판가 길 먼저(컴파일 판가 길과 같은 차례 · 같은 재료).
    # 1.3.1 D7: D3 영구 판가 되돌림은 판가 길 위에서도 그대로다. 비관 · 낙관 영구 열 판가는 기준 수준으로 되돌리고 영구 열 이익률은 원가 비율로 맞춘다.
    # 되돌린 시나리오의 영구 열 원가 비율이 마지막 예측 열의 「영구원가율이음배」 넘게 뛰면(마개) 그 시나리오만 되돌리지 않고 판가로 맞춘다(장부 · 정한 것 표에 남김)
    되시 = sorted({k[1] for k in 판가칸})
    판길 = _판가길(본, 카, 맞출, 문, 영구열, 결합열, 되시, 판가만=안옮김)
    if 안옮김 and not (판길 and 판길.get("씀")):               # 1.5.0. 판가로 닿지 못하면 원가 비율을 옮기지 않고 결과 이익률을 둔다
        까 = 판길["까닭"] if 판길 else "판매단가를 움직이지 않는 회사다"
        글 = 판길.get("글") if 판길 else "이 평가에는 해마다 따로 움직이는 판매단가 가정이 없습니다"      # 맞춰 보지도 못한 까닭. 맞춰 봤으나 닿지 못했으면 None
        값["판가길"] = dict({"씀": False, "까닭": 까}, **({"글": 글} if 글 else {}))
        돌릴 = _판가되돌릴칸(맥, 카["번호"], 영구열, 결합열)
        쓸 = [[["가정", r, s, c], v] for (r, s, c), v in sorted(돌릴.items())]
        판 = copy.deepcopy(맥.가정)
        _칸놓기(판, 돌릴)
        값["결과이익률"] = _결과이익률(맥.엔진(판)[0], 목표, 영구열, 시나리오들)
        return _결과("결과 이익률을 쓴다. 판매단가%s 원가 비율은 옮기지 않는다" % ("를 목표 이익률 경로에 맞춰 보지 못했고" if 글 else "로 목표 이익률 경로에 닿지 못했고"),
                   값, 쓸, 경 + ["판가 길: %s" % 까], dict(문구값, 적용="권장만", 결과이익률=값["결과이익률"], 결과까닭=글))
    if not (판길 and 판길.get("씀")) and not 묶음 and any(c in 묶인[s] and c != 영구열 for s in 맞출 for c in 맞출[s]):
        return _목표이익률셈(맥, 카, 입, 맞춤, 배율, 묶음=True)      # 원가 비율 줄로 맞출 차례인데 그 줄이 모두 묶인 해가 있다
    판칸 = {}
    D8 = None if 반응셈 else _판가사실(맥, 판길)
    if D8:
        값.update(판가구분판정=D8["구분판정"], 판가연변동=D8["연변동"], 판가근거리밖=D8["근거리밖"])
        경 += D8["경보"]
    if 판길 and 판길.get("씀"):
        판가칸, 판칸, 칸값, 공통 = {}, 판길["판칸"], 판길["원칸"], 판길["공통"]
        바탕 = copy.deepcopy(맥.가정)
        _칸놓기(바탕, 판칸)
        값["판가길"] = 판길["기록"]
        if 판길.get("되돌림"):
            값["영구판가"] = {"%s:%s" % (r, s): v for (r, s, c), v in sorted(판길["되돌림"].items())}
        if 판길["기록"].get("되돌림뺌"):
            뺌 = 판길["기록"]["되돌림뺌"]
            값["판가되돌림뺌"] = {s: x["배"] for s, x in 뺌.items()}
            경.append("영구 판가를 기준 수준으로 돌리면 %s 시나리오는 판가를 되돌리지 않고 영구 열을 판가로 맞췄다"
                     % " · ".join("%s(%s)" % (s, x["까닭"]) for s, x in sorted(뺌.items())))
    else:
        바탕, 칸값, 공통, 못 = 짓기(판가칸)
        if 못:
            return _결과("못 맞춤: %s. 쓰지 않는다" % 못, 값, 경보=경 + [못] + (["판가 길: %s" % 판길["까닭"]] if 판길 else []),
                       문구값=dict(문구값, 적용="못 맞춤"), 멈춤=True)
        if 판길:
            값["판가길"] = {"씀": False, "까닭": 판길["까닭"]}
    # 1.3.1 D5 결함 ⑥: 영구 판가를 기준 수준으로 돌린 시나리오에서 영구 열 원가 비율이 마지막 예측 열보다 「영구원가율이음배」 넘게 뛰면
    # 원가 비율이 판가 되돌림을 지우는 마개다(판가가 오른 만큼 원가율이 따라 올라 이익률을 다시 내린다). 그 시나리오는 판가를 되돌리지 않고 다시 맞춘다
    if 판가칸 and 영구열:
        마지막 = 예측[-1] if 예측 else None
        뺌 = {}
        for s in sorted({k[1] for k in 판가칸}):
            배 = []
            for (r, ss, c), v in 칸값.items():
                if ss != s or c != 영구열 or not 마지막:
                    continue
                앞 = 칸값.get((r, s, 마지막), 수(((바탕["가정"].get(r) or {}).get(s) or {}).get(마지막)))
                if 앞 and v and 앞 > 0 and v > 0:
                    배.append(max(v / 앞, 앞 / v))
            if 배 and max(배) > 문["영구원가율이음배"]:
                뺌[s] = max(배)
        if 뺌:
            새판 = {k: v for k, v in 판가칸.items() if k[1] not in 뺌}
            바2, 칸2, 공2, 못2 = 짓기(새판)
            if not 못2:
                판가칸, 바탕, 칸값, 공통 = 새판, 바2, 칸2, 공2
                값["판가되돌림뺌"] = {s: round(b, 4) for s, b in 뺌.items()}
                경.append("영구 판가를 기준 수준으로 돌리면 영구 열 원가 비율이 마지막 예측 열의 %s 배까지 뛰어(문턱 %s 배) %s 시나리오는 판가를 되돌리지 않았다"
                         % (" · ".join("%.2f" % b for b in 뺌.values()), 문["영구원가율이음배"], " · ".join(뺌)))
    if 본 is not 맥 and not 판칸:                             # 맞춤이 끝났다. 아래 판정과 회전일수는 더한 비용이 든 지금 가정에서 본다
        바탕 = copy.deepcopy(맥.가정)
        _칸놓기(바탕, 판가칸)
    if not 판칸:
        # 1.3.1 D7. 원가율 길도 컴파일(D2b)과 같은 실적 범위를 본다. 맞춤이 원가 줄을 실적 풀링의 [원가줄실적대비하한, 실적대비상한] 배 밖으로 밀면
        # 값을 자르지 않고 쓰지 않는다(못 맞춤 · 까닭). 판정 바탕은 판가 길과 같다(`_판가참조`)
        후 = copy.deepcopy(바탕)
        _칸놓기(후, 칸값, 공통)
        원밖 = _원가범위밖(_판가참조(맥, 카["번호"]), 후, 칸값)
        if 원밖:
            import 사전컴파일 as S                           # noqa: PLC0415
            글 = "원가 비율 줄로 목표 이익률 경로에 맞추면 " + " / ".join(S._범위밖글(x) for x in 원밖) + "이라 원가율을 실적 범위 밖으로 옮겨야 닿는다"
            값["원가범위밖"] = [{k: (round(v, 6) if isinstance(v, float) else v) for k, v in x.items()} for x in 원밖]
            return _결과("못 맞춤: %s%s. 쓰지 않는다" % (글, (". 판가 길도 닿지 못했다: %s" % 판길["까닭"]) if 판길 else ""), 값,
                       경보=경 + [글] + (["판가 길: %s" % 판길["까닭"]] if 판길 else []), 문구값=dict(문구값, 적용="못 맞춤"), 멈춤=True)
    if 판가칸:
        값["영구판가"] = {"%s:%s" % (r, s): v for (r, s, c), v in sorted(판가칸.items())}
    # 1.3.1 D5 결함 ⑦: 원가 비율로 이익률을 맞추면 매출원가가 뛰고, 재고 · 매입채무 회전 기준이 매출원가면 운전자본이 따라 부푼다.
    # 이익률 경로는 판가 · 물량의 결과를 원가율로 옮긴 것이라 재고 실물은 그대로다. 그 열의 회전일수에 (맞춤 전 ÷ 맞춤 뒤 매출원가)를 곱해 금액을 맞춤 전과 같게 둔다
    일수칸 = {}
    운 = 얻기(맥.가정, ("구조", "운전자본"))
    운 = 운 if isinstance(운, dict) else {}
    일수줄 = [줄 for 줄, 키 in (("182", "재고회전기준"), ("186", "매입채무회전기준")) if (운.get(키) or "매출원가") == "매출원가"]
    if 칸값 and 일수줄:
        후 = copy.deepcopy(바탕)
        for (r, s, c), v in 칸값.items():
            if r in 공통:
                if not isinstance(후["가정"][r].get(s), dict):
                    후["가정"][r] = {ss: copy.deepcopy(후["가정"][r]["공통"]) for ss in 시나리오들}
            후["가정"][r][s][c] = v
        전부전, _ = 맥.엔진(바탕)
        전부후, _ = 맥.엔진(후)
        # 바탕(이번 바퀴 맞춤 전)의 매출원가에서 맞춤 뒤로 바뀐 몫만 일수에 되먹인다. 다음 바퀴에는 맞춤 전 = 맞춤 뒤라 같은 값이 나온다(고정점)
        if 전부전 and 전부후:
            for 줄 in 일수줄:
                원 = 얻기(맥.가정, ("가정", 줄))
                if not isinstance(원, dict) or "공통" in 원:
                    if isinstance(원, dict):
                        경.append("가정.%s 회전일수가 세 시나리오 공통이라 원가 맞춤의 매출원가 변화에 맞춰 시나리오마다 다르게 둘 수 없다(그대로 둠)" % 줄)
                    continue
                for s, c in sorted({(k[1], k[2]) for k in 칸값}):
                    d = 수((원.get(s) or {}).get(c))
                    a = 수((전부전[s]["5.COGS"].get("18") or {}).get(c))
                    b = 수((전부후[s]["5.COGS"].get("18") or {}).get(c))
                    if a and b and a > 0 and b > 0 and d is not None:
                        일수칸[(줄, s, c)] = d * a / b
        if 일수칸:
            값["회전일수맞춤"] = {"%s:%s:%s" % k: v for k, v in sorted(일수칸.items())}
    시험 = copy.deepcopy(맥.가정)
    쓸 = []
    for r in sorted({k[0] for k in 칸값}):
        if r in 공통:
            줄 = {s: dict(얻기(맥.가정, ("가정", r, "공통"))) for s in 시나리오들}
            for (rr, s, c), v in 칸값.items():
                if rr == r:
                    줄[s][c] = v
            쓸.append([["가정", r], 줄])
        else:
            쓸 += [[["가정", r, s, c], v] for (rr, s, c), v in sorted(칸값.items()) if rr == r]
    쓸 += [[["가정", r, s, c], v] for (r, s, c), v in sorted(판가칸.items())]
    쓸 += [[["가정", r, s, c], v] for (r, s, c), v in sorted(판칸.items())]
    쓸 += [[["가정", r, s, c], v] for (r, s, c), v in sorted(일수칸.items())]
    if D8 and isinstance(얻기(맥.가정, ("관측", "목표영업이익률", "판가")), dict):   # 1.3.1 D8. 레터 · 판정이 읽는 사실 기록(최종 가정 기준)
        쓸 += [[["관측", "목표영업이익률", "판가", k], D8[k]] for k in ("구분판정", "연변동", "근거리밖")]
    for 자리, v in 쓸:
        놓기(시험, 자리, copy.deepcopy(v))
    전부, _오 = 맥.엔진(시험)
    주 = {s: 수(전부[s]["요약"]["주당가치"]) for s in 시나리오들} if 전부 else {}
    값["맞춘주당가치"] = 주
    if 안옮김:                                               # 영구 열을 판가로 맞추지 않은 시나리오만(맞춘 시나리오는 목표에 닿았다)
        값["결과이익률"] = _결과이익률(전부, 목표, 영구열, [s for s in 시나리오들 if 영구열 not in (판길["기록"]["열"].get(s) or ())])
        if 값["결과이익률"]:
            값["판가길"]["글"] = "영구기간 판매단가는 마지막 예측 해의 수준을 그대로 잇습니다"
        문구값 = dict(문구값, 결과이익률=값["결과이익률"], 결과까닭=값["판가길"].get("글"))
    if 본 is not 맥 and 전부:                                 # 경로는 더한 비용을 뺀 판의 이익률이다. 실제 이익률과의 차(더한 비용의 몫)를 함께 남긴다
        몫 = {s: {c: 수(전부[s]["2.DCF"]["15"].get(c)) / 수(전부[s]["2.DCF"]["11"].get(c)) - 맞출[s][c] for c in 맞출[s] if 수(전부[s]["2.DCF"]["11"].get(c))}
             for s in 시나리오들}
        값["더한비용몫"] = {s: {c: round(v, 6) for c, v in x.items() if abs(v) > 1e-6} for s, x in 몫.items()}
    if m0 > 0 and any(v is not None and v < 0 for v in 주.values()):
        return _결과("멈춤: 이익 나는 계속기업인데 맞춘 경로의 주당가치가 음수다(%s)" % " · ".join(
            "%s %s" % (s, 꼴(주[s], "n0")) for s in 시나리오들 if 주.get(s) is not None),
            값, 경보=경, 문구값=dict(문구값, 적용="멈춤"), 멈춤=True)
    무엇 = "영구 열 목표 이익률(완결 사이클 없음 · 관측 전 해 매출가중 정상)" if 영구만 else "목표 이익률 경로"
    if 판칸:
        return _결과("%s에 판가 줄을 맞춤(판가 %d칸%s)" % (무엇, len(판칸), " · 판가로 맞추지 않는 열 원가 비율 %d칸" % len(칸값) if 칸값 else ""),
                   값, 쓸, 경, 문구값)
    return _결과("%s에 원가 비율 줄을 맞춤(%d칸)%s" % (무엇, len(칸값), " · 영구 판가 수준 기준으로 %d칸" % len(판가칸) if 판가칸 else ""),
               값, 쓸, 경, 문구값)


def 규칙_회전일수(맥, 카, 입):
    n = int(카["문턱"]["년"])
    해들 = _실적FY(입)[-n:]
    e = 입.열()
    사 = _사이클(맥, 입)
    사글 = {True: "사이클", False: "사이클 아님", None: "재료 없음"}[사]
    쓸, 값, 문구값 = [], {}, {"해수": len(해들), "사이클": 사글}
    첫 = e["자리"].get("예측.첫") if e else None
    기준일 = e["자리"].get("기준일") if e else None
    예측 = [c for c in e["열"] if e["속성"][c].get("구분") == "예측"] if e else []
    못잼 = []
    for 가줄, 엔줄, 잔줄, 이름 in (("178", "21", "10", "매출채권"), ("182", "22", "11", "재고자산"), ("186", "23", "12", "매입채무")):
        행 = 입.엔("기준", "9.WC", 엔줄) or {}
        # 실적 잔액이 있는데 일수가 0 이면 회전 기준액(매출 · 원가 실적)이 빈 해다. 0 일을 관측값으로 쓰지 않고 멈춘다
        잔액 = 입.엔("기준", "9.WC", 잔줄) or {}
        빈해 = [c for c in 해들 + ([기준일] if 기준일 else []) if 수(잔액.get(c)) and not 수(행.get(c))]
        if 빈해:
            못잼.append("%s(%s)" % (이름, " · ".join(dict.fromkeys(빈해))))
            값[가줄] = {"못잼": 빈해}
            문구값["규칙" + 가줄], 문구값["적용" + 가줄] = None, _첫값(맥, 가줄, 첫)
            continue
        규 = _중앙([수(행.get(c)) for c in 해들])
        시작 = 수(행.get(기준일)) if 기준일 else None
        값[가줄] = {"중앙": 규, "실적끝": 시작}
        문구값["규칙" + 가줄] = 규
        문구값["적용" + 가줄] = _첫값(맥, 가줄, 첫)
        if 규 is None or 사 is not False or 시작 is None or not 예측:
            continue
        m = len(예측)
        경로 = {c: (시작 + (규 - 시작) * i / (m - 1)) if m > 1 else 시작 for i, c in enumerate(예측)}
        경로["TV"] = 규
        쓸 += [[자리, 경로[자리[3]]] for 자리 in _줄칸(맥, 가줄) if 자리[3] in 경로]
    if 못잼:
        return _결과("멈춤: 실적 잔액이 있는데 회전일수를 못 쟀다. %s" % " · ".join(못잼), 값, 문구값=문구값, 멈춤=True,
                   경보=["실적 잔액이 있는데 회전일수가 0 이다(%s). 회전 기준(구조.운전자본)이 읽는 원가 실적이 비었다. "
                       "매출원가를 따로 표시하지 않는 회사면 재고는 발생원가, 매입채무는 재료비및경비를 고른다" % " · ".join(못잼)])
    if 사 is not False:
        판 = "%s라 권장만(국면 권고 값을 시나리오에 옮기는 일은 사람 · 다른 규칙)" % 사글
    else:
        판 = "실적 %d해 중앙 · 첫 열 실적 이음" % len(해들) if 해들 else "실적 재료 없음"
    return _결과(판, 값, 쓸, 문구값=문구값, 관문값={k: v["중앙"] for k, v in 값.items() if v.get("중앙") is not None})


def 규칙_비지배(맥, 카, 입):
    배 = 카["문턱"]["배율"]
    e = 입.열()
    원 = 입.가("원천", "57") or {}
    기 = e["자리"].get("기준일") if e else None
    장 = 수(원.get(기)) if isinstance(원, dict) and 기 else None
    if not 장:
        return _결과("해당 없음(비지배 장부 0 · 없음)", 문구값={"장부": 장, "배율": None, "차감": 0.0 if e else None})
    지금 = 얻기(맥.가정, ("시점가정", "220"))
    지 = 지금.get("기준") if isinstance(지금, dict) else (None if 지금 is 없음 else 지금)
    지배 = 1.0 if 지 is None else 수(지)
    쓸 = [[자리, 배] for 자리 in _시점칸(맥, "220")]
    return _결과("장부 × %s 차감" % 배, {"배율": 배}, 쓸,
               문구값={"장부": 장, "배율": 지배, "차감": (장 * 지배) if 지배 is not None else None})


def 규칙_전환증권(맥, 카, 입):
    목 = 입.가("관측", "전환증권") or []
    목 = [x for x in (목 if isinstance(목, list) else []) if isinstance(x, dict)]
    if not 목:
        return _결과("해당 없음", 문구값={"건수": 0, "판정": "해당 없음"})
    경 = 카["문턱"]["경계"]
    판들 = []
    for x in 목:
        종, 전 = 수(x.get("평가기준일종가")), 수(x.get("전환가"))
        if not 종 or not 전:
            판들.append(카["실패시보수기본"]["값"])
            continue
        m = 종 / 전 - 1
        판들.append("전환" if m > 경 else ("부채" if m < -경 else "두 값 공개 · 낮은 값"))
    return _결과(" · ".join(판들), {"판정": 판들}, 문구값={"건수": len(목), "판정": " · ".join(판들)})


def 규칙_비영업지분(맥, 카, 입):
    원 = 입.가("관측", "종속기업")
    목 = [x for x in (원 if isinstance(원, list) else []) if isinstance(x, dict)]
    시 = sum(1 for x in 목 if x.get("상장") and 수(x.get("시가총액")) is not None)
    판 = "해당 없음" if not 목 else "상장 시가 %d건 · 나머지 장부" % 시
    return _결과(판, {"시가": 시}, 문구값={"건수": len(목), "시가": 시, "장부": len(목) - 시, "할인": 카["문턱"]["지주할인"]})


def _k범위(k지평, 문=None):
    """셋째 해부터 k_h 의 범위 글(「0.20」 · 「0.20 ~ 0.35」). 없으면 확인 불가. 모든 해가 문턱 하한 · 상한에 걸렸으면 그 사실을 붙인다(「0.20(정한 하한)」)."""
    vs = [v for h, v in sorted((k지평 or {}).items()) if int(h) >= 3]
    if not vs:
        return "확인 불가"
    lo, hi = min(vs), max(vs)
    글 = "%.2f" % lo if abs(hi - lo) < 0.005 else "%.2f ~ %.2f" % (lo, hi)
    걸 = _k문턱걸림(k지평, 문)
    return 글 + ("(정한 하한)" if 걸 == "k하한" else "(정한 상한)" if 걸 == "k상한" else "")


def _k문턱걸림(k지평, 문):
    """셋째 해부터 k_h 가 모두 문턱 「k하한」 또는 「k상한」 에 걸렸으면 그 문턱 이름(값을 자료가 아니라 문턱이 정했다). 아니면 None."""
    vs = [v for h, v in sorted((k지평 or {}).items()) if int(h) >= 3]
    if not vs or not isinstance(문, dict):
        return None
    for 이름 in ("k하한", "k상한"):
        t = 수(문.get(이름))
        if t is not None and all(abs(v - t) < 1e-12 for v in vs):
            return 이름
    return None


def 문턱강도(카, 이름):
    """값을 정한 문턱(「k하한」 따위)의 근거 강도 — 카드 출처 가운데 그 문턱을 적은 줄의 확인 상태로 낮춘다(새 문턱 · 새 판정 없음).
    원문 · 초록 확인이면 카드 강도 그대로, 그 밖(확인 못 함 · 근거 없음(정한 값) …)이면 「약」. 그 문턱을 적은 출처 줄이 없으면 카드 강도."""
    머 = re.sub(r"\s+", "", "%s" % 이름)
    줄 = next((x for x in 카.get("출처") or [] if isinstance(x, dict) and re.sub(r"\s+", "", "%s" % x.get("글")).startswith(머)), None)
    if 줄 is None:
        return 카["근거강도"]
    return 카["근거강도"] if "%s" % 줄.get("확인") in ("원문 확인", "초록 확인") else "약"


def _답출처글(맥, 키, 근거경로):
    """투자자 질문 답 파일의 답한 이(「AI 대리 답」 · 「사람 답」). 근거가 없으면 「근거 없음」."""
    if not 근거경로:
        return "근거 없음"
    import 닫힘판정 as _닫                                   # noqa: PLC0415
    누 = _닫.답한이(os.path.join(맥.회차, "%s" % 근거경로), _닫.질문번호(키))
    return "AI 대리 답" if 누 == _닫.대리표지 else "사람 답"


def 규칙_기저율보정(맥, 카, 입):
    """사람 매출 성장 답을 기저율 쪽으로 당기고 구분 줄로 옮긴다(셈은 `기저율보정.py`). 답이 없으면 칸을 쓰지 않는다(옛 동작)."""
    보 = _보정()
    고름 = 입.값("선택", _선택(맥, 카))
    _보정입력(맥, 입)
    if not 입.엔진됨():
        return _결과("엔진이 돌지 않아 보정을 못 셌다", 멈춤=True, 문구값={"적용": 고름})
    요 = 보.셈(맥.가정, 맥.가정경로, 맥.표, 엔진=_엔진부름(맥))
    for k, v in 요["원료"].items():
        입.입력["원료:" + k] = v
    사, 부 = 요["사람"], 요["부류"]
    입.값("부류", {k: 부.get(k) for k in ("출처", "이름", "관측수", "q", "기저", "연기저")})
    입.값("k", 요["k"])
    입.값("k지평", {"%d" % h: v for h, v in sorted((요.get("k지평") or {}).items())})
    입.값("사람값", 사["사람값"])
    입.값("닻", {"%d" % t: 요["닻"].get(t) for t in (1, 2)})
    두 = 보.두값(요)
    문구값 = {"적용": 고름, "사람": 사["사람값"], "답꼴": 사["답꼴"] or "답 없음", "부류": 부.get("이름"), "기저": 부.get("기저"),
            "k": 요["k"], "k범위": _k범위(요.get("k지평"), 카["문턱"]), "보정": 요["보정값"], "엔진첫": 요["엔진"].get("첫해"), "엔진뒤": 요["엔진"].get("뒤"),
            "V엔진": 두["엔진"], "V보정": 두["보정"][1], "V사람": 두["사람"],
            "답출처": _답출처글(맥, "매출성장", 사.get("근거")) if 사["있음"] else "답 없음",
            "적용글": " 이 답은 이번 값에 반영되지 않았습니다." if 사["있음"] and 카["쓰기"] != "가정칸" else ""}
    경보 = list(사["경보"])
    if not 사["있음"]:
        return _결과("사람 답 없음. 칸을 쓰지 않는다(옛 동작)", {"적용": 고름}, 문구값=문구값)
    없는시장 = _분위표없는시장(맥, 카, 부)
    if 없는시장 and 카드쓰기(카) == "가정칸":
        # 1.3.1 준비(이 판 Q2-보정은 권장만이라 닿지 않는다): 키트 분위표가 없는 시장(국내표 통화 밖 · 회차 패널 없음)이면 책 값으로 칸을 쓰지 않고
        # 구할 수 없는 자료로 멈춘다. 투자자 모드는 막지 않고 「ADDER 가 정하지 못한 것」 에 이 글을 싣는다
        return _결과("권장만. 분위표 없는 시장(표시통화 %s)이라 책 값으로 칸을 쓰지 않는다" % 없는시장, {"적용": 고름}, 멈춤=True, 경보=경보,
                   문구값=문구값, 자료없음="구하지 못한 자료: 표시통화 %s 시장 상장사들의 매출 성장 분포(분위표). 그래서 매출 성장 답을 보정하지 않았고 "
                                      "가정에 적힌 매출 경로를 그대로 두었습니다." % 없는시장)
    if 사["멈춤"] or 사["사람값"] is None:
        return _결과(사["판정"], {"적용": 고름}, 멈춤=True, 경보=경보, 문구값=문구값)
    한 = 요["변형"].get(고름) or {}
    if 한.get("오류"):
        return _결과("%s 배선 실패: %s" % (고름, 한["오류"]), {"적용": 고름}, 멈춤=True, 경보=경보, 문구값=문구값)
    if 고름 != "미적용" and 요["보정값"] is not None and abs(사["사람값"] - 부["기저"]) > 0:
        쪽 = "높게" if 사["사람값"] > 부["기저"] else "낮게"
        경보.append("보정값이 사람 답보다 기저 쪽이다. 사람 답을 기저보다 %s 잡았다. 보정값 %s · 사람 답 %s · 기저 %s"
                  % (쪽, 꼴(요["보정값"], "%1"), 꼴(사["사람값"], "%1"), 꼴(부["기저"], "%1")))
    if 고름 == "미적용" and 요["보정값"] is not None and abs(사["사람값"] - 부["기저"]) > 0:
        경보.append(카["덮어쓸때경고"].replace("높게(낮게)", "높게" if 사["사람값"] > 부["기저"] else "낮게")
                  .replace("낙관(비관)", "낙관" if 사["사람값"] > 부["기저"] else "비관"))
    값 = {"적용": 고름, "목표": {("%s" % k): v for k, v in (한.get("목표") or {}).items()}, "사람값": 사["사람값"], "보정값": 요["보정값"],
         "k": 요["k"], "k지평": {"%d" % h: v for h, v in sorted((요.get("k지평") or {}).items())}, "기저": 부.get("기저"), "주당가치": {"엔진": 두["엔진"], "보정": 두["보정"][1], "사람": 두["사람"]},
         "값정한문턱": _k문턱걸림(요.get("k지평"), 카["문턱"])}
    return _결과("%s · 사람 답 %s · 보정값 %s" % (고름, 꼴(사["사람값"], "%1"), 꼴(요["보정값"], "%1")), 값,
               쓸칸=요["선택칸"], 경보=경보, 문구값=문구값)


def _분위표없는시장(맥, 카, 부):
    """Q2-보정 기준 부류가 키트 분위표 없는 시장에서 책 값(또는 없음)으로 섰나. 표시통화가 규칙표 문턱 `국내표.통화` 밖이고 회차 패널도
    국내표도 쓰지 않았으면 그 통화 글, 아니면 None. 국내표 통화 회사가 판 · 줄이 없어 책으로 간 것은 분위표 없는 시장이 아니다."""
    if (부 or {}).get("출처") not in ("책", "없음"):
        return None
    통 = ("%s" % ((맥.가정.get("메타") or {}).get("표시통화") or "")).upper()
    국 = ("%s" % (((카.get("문턱") or {}).get("국내표") or {}).get("통화") or "")).upper()
    return (통 or "모름") if 통 != 국 else None


_등급 = re.compile(r"(?<![A-Za-z])(AAA|AA[+\-0]?|A[+\-0]?|BBB[+\-0]?|BB[+\-0]?|B[+\-0]?|CCC)(?![A-Za-z])")


def 규칙_Kd등급(맥, 카, 입):
    공 = 입.가("관측", "신용등급")
    글 = " ".join("%s" % x for x in (입.가("WACC근거", "21") or []))
    m = _등급.search(json.dumps(공, ensure_ascii=False) if 공 else 글)
    if 공:
        경로 = "공시"
    elif m and re.search(r"공시|신용평가|평가사", 글):
        경로 = "공시(근거 글)"
    else:
        경로 = "합성"
    W = 입.가("WACC", "예측기간") or {}
    세전 = 수(W.get("회사채수익률"))
    if 세전 is None:
        rf = 수(W.get("Rf"))
        if rf is None and 수(W.get("국채수익률")) is not None:
            rf = 수(W.get("국채수익률")) - (수(W.get("부도스프레드")) or 0.0)
        세전 = (rf + 수(W.get("스프레드"))) if rf is not None and 수(W.get("스프레드")) is not None else None
    t = 수(W.get("한계세율"))
    kd = 세전 * (1 - t) if 세전 is not None and t is not None else None
    return _결과("%s 경로" % 경로, {"경로": 경로, "등급": m.group(1) if m else None},
               문구값={"경로": 경로, "등급": m.group(1) if m else "확인 불가", "kd": kd})


def _βU행키(z):
    return "%s" % (z.get("종목코드") or z.get("티커") or z.get("회사명") or "")


def βU표요약(이름, d):
    """C2 βU 표 하나(`_raw/peers/βU_*.json`)를 C2 요약(`C2_CP2_βU요약.json`)과 같은 꼴로 줄인다. 꼴이 아니면 None.
    본값 표본은 조립기 `대체순서` 가 받은 행과 같다(구분이 있으면 핵심 행, 본값에서 빠지지 않고 βU_본 이 선 회사).
    업종 · 대상 자체 후보는 그 파일 `본값.순서.후보` 를 그대로 쓴다. 동종 값(업종 쪽으로 당긴 값)은 그 표의 행으로 `βU본값.동종보강` 을 다시 돌려 낸다. J21 의 둘째 자리와 `βU요약.py`(C2 가 요약을 짓는 도구)가 함께 쓴다.
    돌려줌: (요약 dict(+ `_출처`) 또는 None, 표의 핵심 행 키 집합, 이 표가 병합 입력으로 삼은 파일 이름 집합)."""
    if not isinstance(d, dict) or not isinstance(d.get("본값"), dict):
        return None, set(), set()
    표 = [z for z in d.get("표") or [] if isinstance(z, dict)]
    핵 = [z for z in 표 if z.get("핵심")] if any(z.get("구분") for z in 표) else 표
    본 = [z for z in 핵 if not z.get("본값제외") and isinstance(z.get("βU_본"), (int, float))]
    r2 = [z["R2"] for z in 본 if isinstance(z.get("R2"), (int, float))]
    순 = d["본값"].get("순서") or {}
    후 = 순.get("후보") or {}
    업, 대 = 후.get("업종") or {}, 후.get("대상자체") or {}
    # 경로별 현금보정 상태(조립기가 후보마다 단 칸, 없으면 순서 전체의 칸). J21 이 βU 를 쓸 때 근거 10 에 기계 표식으로 단다
    현 = {경: (후.get(키) or {}).get("현금보정") or 순.get("현금보정") for 경, 키 in (("본값", "본값"), ("업종", "업종"), ("대상회귀", "대상자체"))}
    현["동종보강"] = "후"                                      # βU_본(현금보정 후)과 업종 현금보정 βU 로만 셈한다
    대캡 = (d["본값"].get("대상자체") or {}).get("시가총액") if isinstance(d["본값"].get("대상자체"), dict) else None
    머 = d.get("머리") if isinstance(d.get("머리"), dict) else {}
    # 동종 규모 재료는 대상 시가총액의 통화로 맞춘다(βU본값.동종규모 와 같은 환산 · 표 머리의 평가기준일 환율). 통화가 다른데 환율이 없으면 None
    import βU본값 as _B
    규 = _B.동종규모(본, d["본값"].get("대상자체"), None, 머.get("환율")) if 대캡 else None
    _대통 = 규.get("대상통화") if 규 else None
    동캡 = [z.get("시가총액") if (not 규 or _B.시총통화(z) == _대통) else ((x * 대캡) if isinstance(x, (int, float)) else None)
          for z, x in zip(본, 규["비들"] if 규 else [None] * len(본))]
    중, r2중 = _B.동종대표([z["βU_본"] for z in 본]) if 본 else None, statistics.median(r2) if r2 else None
    까 = _B.보강까닭(len(본), 중, r2중, 규["글"] if 규 and 규["소형다수"] else None)
    보 = _B.동종보강(본, _B.해외보강행(표), 업, 까)
    _없 = (머.get("동종명단") or {}).get("해외없음까닭") if isinstance(머.get("동종명단"), dict) else None
    if 보 and _없:
        보["해외"]["없음까닭"] = _없
    입력 = {os.path.basename("%s" % x.get("파일")) for x in 머.get("입력") or [] if isinstance(x, dict) and x.get("파일")}
    return ({"핵심": {"표본수": len(본), "βU": 중, "R2중앙": r2중},
             "동종보강": 보,
             "축소기본값": {"업종": 업.get("값"), "업종판일": 업.get("판")},
             "업종DE": next(({"값": x["DE"], "줄": x.get("줄"), "지역": x.get("지역")} for x in (d["본값"].get("산업대조") or {}).get("산업") or []       # 영구 베타 규칙(J22)의 부채비율
                           if isinstance(x, dict) and x.get("지역") == 업.get("지역") and x.get("줄") == 업.get("줄") and isinstance(x.get("DE"), (int, float))), None),
             "대상자체": {"βU_본": 대.get("값") if 대.get("쓸수있나", True) else None},
             # 동종 규모 재료(같은 βU 표의 시가총액 칸 · 대상 통화로 맞춘 값). 대상 시가총액이 없으면 규모를 보지 않는다
             "규모": dict({"대상시가총액": 대캡, "동종시가총액": 동캡}, **({"환산": 규["환산"]} if 규 and 규.get("환산") else {})),
             "현금보정": 현,
             "_출처": 이름}, {_βU행키(z) for z in 표 if z.get("핵심")}, 입력)


def βU표정본(받은, 명단):
    """C2 βU 표 여럿 가운데 정본 하나를 고른다. βU 표 정본을 정하는 곳은 여기 하나다(J21 둘째 자리 · `βU요약.py` 가 함께 쓴다).
    받은: [(요약, 핵심 행 키 집합, 병합 입력 이름 집합)] (`βU표요약`). 명단: 핵심 회사 키 집합(동종명단의 국내 몫 · 없으면 C1 핵심[] · 둘 다 없으면 None). 빈 집합은 국내 0곳이다.
    차례: (1) 명단이 있으면 핵심 행이 명단과 같은 표만 남긴다. 명단이 없으면 받은 표 전부.
    (2) 남은 표 가운데 다른 남은 표(`peer_병합.py` 산출)가 머리 `입력` 으로 삼은 표는 뺀다. 병합 표가 그 입력을 한 표로 합친 정본이다(C2 지시서 「한 βU 표와 본값」).
    (3) 그래도 둘 이상이고 본값 · 결정계수 · 후보가 서로 갈리면 확인 불가.
    돌려줌: (요약 또는 None, 까닭 글 또는 None)."""
    if not 받은:
        return None, None
    if 명단 is not None:
        고를 = [x for x in 받은 if x[1] == 명단 and (명단 or x[2])]      # 국내 0곳이면 병합 표만 본다(핵심 행이 없는 넓은 표본 · 해외 표도 빈 집합이라 섞인다)
        if not 고를:
            return None, "핵심 표본(%d곳)과 핵심 행이 같은 βU 표가 없다(%s)" % (len(명단), " · ".join(x[0]["_출처"] for x in 받은))
    else:
        고를 = list(받은)
    병합입력 = set().union(*(x[2] for x in 고를))
    남 = [x for x in 고를 if os.path.basename(x[0]["_출처"]) not in 병합입력]
    고를 = 남 or 고를

    def 뜻(x):
        return json.dumps({k: x[0][k] for k in ("핵심", "축소기본값", "대상자체")}, sort_keys=True, default=str)
    if len({뜻(x) for x in 고를}) > 1:
        return None, "βU 표 %d개가 서로 갈린다(%s). C2 가 정한 핵심 표본 파일을 가릴 근거가 없다" % (len(고를), " · ".join(x[0]["_출처"] for x in 고를))
    return 고를[0][0], None


def _βU표재료(입):
    """J21 재료의 둘째 자리. C2 요약(`C2_CP2_βU요약.json`)이 없을 때 C2 조립기 산출 `_raw/peers/βU_*.json` 을 읽는다.
    발동장부 지문이 맞는 파일만 받는다(`입.원(…, 지문검사=True)` · C2 요약과 같은 규칙). 표 하나의 요약은 `βU표요약`,
    정본 고르기는 `βU표정본`(C1 핵심 명단과 핵심 행이 같은 표 · 병합 표가 입력으로 삼은 표는 빼고 · 그래도 갈리면 확인 불가).
    돌려줌: (C2 요약과 같은 꼴의 dict(+ `_출처`) 또는 None, 까닭 글)."""
    받은 = []
    for 이름 in 입.무늬(os.path.join("peers", "βU_*.json")):
        이름 = 이름.replace(os.sep, "/")
        x = βU표요약(이름, 입.원(이름, 지문검사=True))
        if x[0] is not None:
            받은.append(x)
    if not 받은:
        return None, None
    c1 = 입.원(os.path.join("peers", "핵심표본.json").replace(os.sep, "/"), 지문검사=True)
    명단 = {_βU행키(z) for z in (c1 or {}).get("핵심") or [] if isinstance(z, dict)} if isinstance(c1, dict) else set()
    명단.discard("")
    명단 = 명단 or None
    import 동종명단 as _명                                    # noqa: PLC0415  도구가 자른 명단이 있으면 핵심은 그 국내 몫이다
    명파일 = 입.원("peers/" + _명.이름, 지문검사=True)
    요, 까 = βU표정본(받은, 명단 if _명.명단열쇠(명파일) is None else _명.명단열쇠(명파일))
    if 명파일 is None and isinstance(요, dict):               # C2 가 동종명단.py 를 건너뛰면 C1 명단으로 조용히 가지 않고 경보를 단다
        요["명단없음"] = "C2 동종명단(peers/동종명단.json)이 없어 C1 핵심 명단으로 βU 표를 골랐다. 해외 동종을 건너뛰었는지 확인"
    return 요, 까


def 규칙_예측베타(맥, 카, 입):
    문 = 카["문턱"]
    lo, hi = 문["띠"]
    적용 = 수(입.가("WACC", "예측기간", "베타u"))
    import βU본값 as _B                                       # noqa: PLC0415
    맡칸 = [["WACC", "예측기간", "베타u"]] if 적용 is not None else []     # 멈춤이어도 덮어쓰기 · 사람 답이 가는 칸
    요 = None
    for 이름 in 카.get("재료지문") or []:
        요 = 입.원(이름, 지문검사=True)
    표까닭 = None
    if not isinstance(요, dict):
        요, 표까닭 = _βU표재료(입)
    if not isinstance(요, dict):
        인정 = next((v for k, v in 입.입력.items() if k.startswith("원료인정:")), None)
        까닭 = 표까닭 or 인정 or "파일 없음"
        # 재료 파일이 아예 없을 때만 「구할 수 없는 자료」 부류다. 지문 불일치(인정 안 됨) · βU 표가 서로 갈림은 확인 실패라 그대로 막는다
        없음글 = None if (표까닭 or 인정) else (
            "구하지 못한 자료: 비슷한 회사들의 주가로 잰 빚 영향을 뺀 베타 표. 그래서 예측기간 빚 영향을 뺀 베타는 규칙으로 고르지 않았고 %s"
            % ("가정에 적힌 값 %s를 그대로 두었습니다." % 꼴(적용, "f3") if 적용 is not None else "가정 칸도 비어 있습니다."))
        return _결과("재료 없음 · 인정 안 됨(%s). 확인 불가 멈춤" % 까닭, 문구값={"경로": "재료 없음", "규칙": None, "적용": 적용},
                   경보=[] if 적용 is None or lo <= 적용 <= hi else ["지금 βU 가 띠 밖이다"], 멈춤=True, 칸=맡칸, 자료없음=없음글)
    T = "%s" % (입.가("메타", "평가기준일") or "")
    def 업종():
        판일 = None
        for 키 in 문["업종판키"]:
            판일 = 판일 or (요.get("축소기본값") or {}).get(키) or 요.get(키)
        if not 판일 or not T or "%s" % 판일 > T:
            return None, "업종 βU 판 시점 확인 불가" if not 판일 else "업종 βU 판이 평가기준일 뒤"
        return 수((요.get("축소기본값") or {}).get("업종")), ""
    핵 = 요.get("핵심") or {}
    # 표본 설명력: 본값 표본의 회귀 결정계수 중앙값(C2 요약 `핵심.R2중앙`)이 문턱 밑이면 경보한다. 길은 바꾸지 않는다(βU본값.대체순서 와 같은 규칙)
    r2중, r2문 = 수(핵.get("R2중앙")), 문.get("본값결정계수중앙")
    설명력낮음 = r2중 is not None and r2문 is not None and r2중 < r2문
    입.값("본값R2중앙", r2중)
    # 동종 규모: 본값 표본의 시가총액 ÷ 대상 시가총액이 규모비 밑인 곳이 소형다수비를 넘으면(과반) 경보한다(βU본값.동종규모 와 같은 규칙).
    # 재료는 C2 요약의 `규모`(또는 `핵심.규모`) · βU 표의 시가총액 칸을 대상 통화로 맞춘 값(`βU표요약`). 대상 시가총액이 없으면 규모를 보지 않는다
    규재 = 요.get("규모") if isinstance(요.get("규모"), dict) else (핵.get("규모") if isinstance(핵.get("규모"), dict) else {})
    대캡 = 수(규재.get("대상시가총액"))
    동캡 = [수(c) for c in (규재.get("동종시가총액") or [])]
    규비, 다비 = 문.get("규모비"), 문.get("소형다수비")
    소형다수, 규모글, 작은 = False, None, 0
    if 대캡 and 대캡 > 0 and 동캡 and 규비 is not None and 다비 is not None:
        작은 = sum(1 for c in 동캡 if c is not None and c > 0 and c / 대캡 < 규비)
        소형다수 = 작은 / len(동캡) > 다비
        규모글 = "동종 다수가 대상보다 훨씬 작음(본값 표본 %d곳 가운데 %d곳이 대상 시가총액의 %s배 미만)" % (len(동캡), 작은, 꼴(규비, "f2"))
    입.값("동종규모", {"대상": 대캡, "동종": 동캡})

    까닭 = _B.보강까닭(핵.get("표본수") or 0, 수(핵.get("βU")), r2중, 규모글 if 소형다수 else None,
                      {"βU본값최소곳": 문["본값최소"], "βU본값결정계수중앙": r2문, "βU띠": [lo, hi]})
    보 = 요.get("동종보강") if isinstance(요.get("동종보강"), dict) else None
    if 보 is not None and 보.get("규칙판") != _B.보강규칙판:
        보 = None                                             # 옛 셈(문턱 위에서 안 당김 · 창 고르기)으로 지은 요약
    if 보 is None and (핵.get("표본수") or 0) > 0 and 요.get("_출처") is None:
        # 옛 요약에는 보강 칸이 없거나 옛 셈이다. 같은 지문 규칙의 βU 표에서 다시 셈한다
        표요, _왜 = _βU표재료(입)
        if 표요 and 수((표요.get("핵심") or {}).get("βU")) == 수(핵.get("βU")):
            보 = 표요.get("동종보강")
    if 보 is None and (핵.get("표본수") or 0) > 0:
        # 동종이 있는데 업종 βU 로 건너가지 않는다. 확인 불가로 멈추고 요약을 다시 짓게 한다
        return _결과("동종 보강 재료 없음(%s). C2 가 βU요약.py 를 새 키트로 다시 돌린다. 확인 불가 멈춤" % (" · ".join(까닭) or "업종 쪽으로 당긴 값이 없다"),
                   {"보강까닭": 까닭, "설명력낮음": 설명력낮음, "R2중앙": r2중}, 문구값={"경로": "확인 불가", "규칙": None, "적용": 적용}, 멈춤=True, 칸=맡칸)
    보요 = {k: 보.get(k) for k in ("값", "방식", "켠까닭", "보강값", "축소", "남은까닭")} if 보 else None
    if 보요:
        보요["해외"] = [x.get("회사") for x in (보.get("해외") or {}).get("더함") or []]
        보요["창"] = (보.get("창") or {}).get("고른")
        보요["해외없음"] = (보.get("해외") or {}).get("없음까닭")
    입.값("동종보강", 보요)

    def 보강():
        return (수(보["값"]), "") if 보요 else (None, "동종 0곳")
    길들 = {"동종보강": 보강,
          "업종": 업종,
          "대상회귀": lambda: (수((요.get("대상자체") or {}).get("βU_본")), "")}
    후보 = {"본값": 수(핵.get("βU")), "동종보강": 수(보요["값"]) if 보요 else None, "업종": 업종()[0], "대상회귀": 길들["대상회귀"]()[0]}
    재출 = 요.get("_출처") or 카["재료지문"][0]
    # 동종 벌어짐: 본값 평균이 대상 자체 회귀 · 업종 βU 와 벌어짐폭 넘게 다르면 경로는 그대로 두고 경보 · 사람경보에 남긴다
    폭 = 문.get("벌어짐폭")
    벌어짐 = [{"이름": 말, "값": 후보[k], "차": 후보[k] - 후보["본값"]} for k, 말 in (("대상회귀", "대상 자체 회귀"), ("업종", "업종"))
           if 폭 is not None and 후보["본값"] is not None and 후보[k] is not None and abs(후보[k] - 후보["본값"]) > 폭]
    벌어짐글 = ("동종 βU 와 대상 · 업종 βU 가 크게 다름(동종 본값 평균 %s · %s · 폭 %s)" % (
        꼴(후보["본값"], "f3"), " · ".join("%s %s" % (x["이름"], 꼴(x["값"], "f3")) for x in 벌어짐), 꼴(폭, "f2"))) if 벌어짐 else None
    덧값 = {"보강": 보요, "보강까닭": 까닭, "소형다수": 소형다수, "규모글": 규모글, "벌어짐": 벌어짐, "벌어짐글": 벌어짐글}
    건넘 = []
    경보 = []
    for 이름 in 문["경로순서"]:
        v, 왜 = 길들[이름]()
        if v is not None and (lo <= v <= hi or 이름 == "동종보강"):   # 동종 값은 띠 밖이어도 업종으로 건너가지 않고 경보를 단다
            쓸 = [[["WACC", "예측기간", "베타u"], v]] if 적용 is not None else []     # 영구기간 칸은 `실행` 이 구조 선언(같음선언)으로 붙인다
            if 이름 == "동종보강" and r2중 is None and r2문 is not None and (핵.get("표본수") or 0) > 0:
                경보.append("본값 표본의 결정계수 중앙값이 재료에 없어 표본 설명력을 확인하지 못했다(C2 요약 `핵심.R2중앙`)")
            if 까닭 or (보 and 보.get("축소못한까닭")):
                경보.append("%s. %s" % (" · ".join(까닭) or "업종 βU 쪽으로 당기지 못했다", _B.보강글(보) if 이름 == "동종보강" else "동종을 한 곳도 세우지 못해 %s 경로로 갔다" % 이름))
            if not lo <= v <= hi:
                경보.append("고른 βU %s 이 띠 [%s, %s] 밖이다" % (꼴(v, "f3"), 꼴(lo, "f1"), 꼴(hi, "f1")))
            if 요.get("명단없음"):
                경보.append(요["명단없음"])
            사람경보 = []
            if 설명력낮음 and 보요:
                축 = 보요.get("축소")
                사람경보.append("비슷한 회사 %d곳의 주가는 시장과 함께 움직인 정도가 약해 그 베타 평균(%s)을 그대로 쓰지 않았습니다. %s"
                            % (핵.get("표본수") or 0, 꼴(후보["본값"], "f3"),
                               ("비슷한 회사 값(%s)에 %s, 업종 평균(%s)에 나머지 무게를 두어 %s%s 썼습니다."
                                % (꼴(보요["보강값"]["값"], "f3"), 꼴(축["w"], "%1"), 꼴(축["업종"], "f3"), 꼴(v, "f3"), _을를(꼴(v, "f3")))) if 축 else
                               "업종 평균을 구하지 못해 비슷한 회사들의 가운데 값 %s%s 썼습니다." % (꼴(v, "f3"), _을를(꼴(v, "f3")))))
            if 보요 and 보요.get("해외없음"):
                사람경보.append("해외의 비슷한 회사 자료를 받지 못해 국내 회사만으로 베타를 쟀습니다. 까닭: %s" % 보요["해외없음"])
            # 독자에게 닿는 경보(레터 부록 E · 듀엣). 합쇼체 · 쉬운 말. 「」 안의 이름은 근거 · 경보와 같은 낱말이다
            if 소형다수:
                사람경보.append("「동종 다수가 대상보다 훨씬 작음」 비슷한 회사 %d곳 가운데 %d곳이 이 회사 시가총액의 %s배에 못 미칩니다. "
                            "%s"
                            % (len(동캡), 작은, 꼴(규비, "f2"),
                               ("더할 해외 회사가 없어 그 회사들의 베타 평균(%s)을 그대로 썼습니다." % 꼴(후보["본값"], "f3")) if v == 후보["본값"] else
                               "그 회사들의 베타 평균(%s) 대신 %s(%s)%s 썼습니다." % (꼴(후보["본값"], "f3"), _베타경로말.get(이름, 이름), 꼴(v, "f3"),
                                                                        _을를(_베타경로말.get(이름, 이름)))))
            if 벌어짐글:
                사람경보.append("「동종 βU 와 대상 · 업종 βU 가 크게 다름」 비슷한 회사들로 잰 베타(%s)와 %s 사이의 차가 %s 보다 큽니다. "
                            "지금 %s(%s)%s 썼습니다."
                            % (꼴(후보["본값"], "f3"), " · ".join("%s %s" % ({"대상 자체 회귀": "이 회사 자신의 주가로 잰 값", "업종": "업종 평균"}[x["이름"]],
                                                                   꼴(x["값"], "f3")) for x in 벌어짐), 꼴(폭, "f2"),
                               _베타경로말.get(이름, 이름), 꼴(v, "f3"), _을를(_베타경로말.get(이름, 이름))))
            경보 += 사람경보
            현 = 요.get("현금보정")                               # 그 경로 βU 의 현금보정 상태(후 · 전). 재료에 없으면 None(옛 동작)
            현 = 현.get(이름) if isinstance(현, dict) else 현
            return _결과("%s %s" % (이름, 꼴(v, "f3")), dict({"βU": v, "경로": 이름, "건넘": 건넘, "설명력낮음": 설명력낮음, "R2중앙": r2중,
                                                          "후보": 후보, "재료": 재출, "사람경보": 사람경보,
                                                          "현금보정": 현 if 현 in 현금보정표식 else None}, **덧값), 쓸,
                       경보=경보, 문구값={"경로": 이름, "규칙": v, "적용": 적용})
        건넘.append("%s(%s)" % (이름, 왜 or ("값 없음" if v is None else "띠 밖")))
    return _결과("모든 경로가 띠 밖이거나 비었다(%s). 확인 불가 멈춤" % " · ".join(건넘), dict({"건넘": 건넘, "설명력낮음": 설명력낮음, "R2중앙": r2중,
                                                                            "후보": 후보, "재료": 재출}, **덧값),
               문구값={"경로": "확인 불가", "규칙": None, "적용": 적용}, 멈춤=True, 칸=맡칸)


def _업종DE(입):
    """영구 베타 규칙의 부채비율 = J21 이 쓴 업종 βU 와 같은 줄의 D/E(C2 요약 `업종DE` · 없으면 βU 표 · 그도 없으면 원고 `관측.업종성숙`). 돌려줌: (값, 출처 글) 또는 (None, None)."""
    요 = 입.원("peers/C2_CP2_βU요약.json", 지문검사=True)
    if not (isinstance(요, dict) and isinstance(요.get("업종DE"), dict)):
        요, _왜 = _βU표재료(입)
    업 = 요.get("업종DE") if isinstance(요, dict) else None
    if isinstance(업, dict) and 수(업.get("값")) is not None:
        return 수(업["값"]), "업종 평균(%s · %s)" % (업.get("줄") or "업종", 업.get("지역") or "-")
    관 = 입.가("관측", "업종성숙") or {}
    return (수(관["DE"]), "업종 평균(관측.업종성숙)") if isinstance(관, dict) and 수(관.get("DE")) is not None else (None, None)


def 규칙_영구베타(맥, 카, 입):
    """1.4.0. 영구 차입 베타 = 가중 × 예측 차입 베타 + (1 − 가중) × 기준값(1.0). 모든 회사에 돈다(「영구 WACC 를 따로」 인지 묻지 않는다).
    셈은 `안정성장.영구베타규칙` 하나다(사전컴파일 · 영구베타 견줌 표와 같은 함수). 연도별WACC 는 「미사용」 으로 맞춘다(할인율은 예측기간 동안 하나다)."""
    import 안정성장 as _안                                    # noqa: PLC0415
    from 엔진.구조 import 현금보정판정                         # noqa: PLC0415
    문 = 카["문턱"]
    적용 = 수(입.가("WACC", "영구기간", "베타u"))
    w = 수(입.엔("기준", "요약", "영구기간WACC")) if 입.엔진됨() else None
    ke = 수(입.엔("기준", "3.WACC", "16", "영구값")) if 입.엔진됨() else None
    표 = 입.가("구조", "할인", "베타출처") == "유사기업표"
    예β = 수(입.엔("기준", "3.WACC", "10", "예측값")) if 표 and 입.엔진됨() else 수(입.가("WACC", "예측기간", "베타u"))
    t = 수(입.가("WACC", "영구기간", "한계세율"))
    보정됨 = 입.값("현금보정", 현금보정판정(맥.가정)[0]) == "보정됨"
    c예, c영 = ((0.0 if 보정됨 else 수(입.가("WACC", 구간, "현금비중")) or 0.0) for 구간 in ("예측기간", "영구기간"))
    de, 출처 = _업종DE(입)
    쓸 = []
    if de is not None:
        쓸.append([["WACC", "영구기간", "DE"], de])
    else:
        예de = 수(입.가("WACC", "예측기간", "DE"))
        de, 출처 = 수(입.가("WACC", "영구기간", "DE")), "가정에 적힌 영구기간 값"
        if de is None and 예de is not None:
            de, 출처 = 예de, "예측기간 값(업종 줄 없음)"
            쓸.append([["WACC", "영구기간", "DE"], de])
        elif de is None and 입.엔진됨():
            de, 출처 = 수(입.엔("기준", "WACC", "예측기간", "DE")), "평가기준일 값(업종 줄 없음)"
    if None in (예β, t, de) or 적용 is None or c예 >= 1:
        return _결과("예측기간 베타 · 세율 · 부채비율 가운데 빈 것이 있어 영구 베타를 셈하지 못했다", {"βU": None}, 문구값={"규칙": None, "적용": 적용, "영구WACC": w, "영구Ke": ke})
    규 = _안.영구베타규칙(예β / (1 - c예), de, t, 수(입.가("WACC", "영구기간", "부채베타")), {"영구베타": {"가중": 문["가중"], "기준값": 문["기준값"]}})
    β = 규["βU"] * (1 - c영)
    쓸 = [[["구조", "할인", "영구WACC"], "따로"], [["구조", "할인", "연도별WACC"], "미사용"], [["WACC", "영구기간", "베타u"], β]] + 쓸
    글 = "영구 βU %s(차입 베타 %s = %s × 예측 %s + %s × %s · 부채비율 %s %s)" % (
        꼴(β, "f3"), 꼴(규["영구βL"], "f3"), 꼴(규["가중"], "f2"), 꼴(규["예측βL"], "f3"), 꼴(1 - 규["가중"], "f2"), 꼴(규["기준값"], "f1"), 출처, 꼴(de, "%1"))
    return _결과(글, {"βU": β, "예측βL": 규["예측βL"], "영구βL": 규["영구βL"], "DE": de, "DE출처": 출처}, 쓸, 문구값={"규칙": β, "적용": 적용, "영구WACC": w, "영구Ke": ke})


def 규칙_영구RONIC(맥, 카, 입):
    가산 = 카["문턱"]["가산"]
    w = 수(입.엔("기준", "요약", "영구기간WACC")) if 입.엔진됨() else None
    값 = None if 가산 == 0 else (w + 가산 if w is not None else None)
    if 가산 != 0 and 값 is None:
        return _결과("영구 WACC 를 못 셌다", 문구값={"가산": 가산, "적용": None, "영구WACC": None})
    쓸 = [[자리, 값] for 자리 in _시점칸(맥, "219")]
    지금 = 얻기(맥.가정, ("시점가정", "219"))
    지 = 지금.get("기준") if isinstance(지금, dict) else (None if 지금 is 없음 else 지금)
    적용 = 수(지) if 지 is not None else w
    return _결과("영구 RONIC = 영구 WACC + %s" % 꼴(가산, "%1"), {"219": 값}, 쓸, 문구값={"가산": 가산, "적용": 적용, "영구WACC": w})


_판글 = re.compile(r"(20\d{2})년\s*(\d{1,2})월\s*판")


def 규칙_자료시점(맥, 카, 입):
    T = "%s" % (입.가("메타", "평가기준일") or "")
    판들 = set()
    for 블록 in ("WACC근거", "근거", "원천근거"):
        for m in _판글.finditer(json.dumps(입.가(블록) or {}, ensure_ascii=False)):
            판들.add((int(m.group(1)), int(m.group(2))))
    try:
        ty, tm = int(T[:4]), int(T[5:7])
    except ValueError:
        return _결과("평가기준일을 못 읽었다", 문구값={"판수": len(판들), "위반": None})
    위 = sorted(p for p in 판들 if p > (ty, tm))
    return _결과("위반 %d" % len(위), {"위반": ["%d-%02d" % p for p in 위]}, 경보=["평가기준일 뒤 판을 썼다"] if 위 else [],
               문구값={"판수": len(판들), "위반": len(위)}, 멈춤=bool(위))


def 규칙_기록칸(맥, 카, 입):
    근 = 입.가("근거") or {}
    번들 = sorted(set(list((입.가("가정") or {}).keys()) + list((입.가("시점가정") or {}).keys())))
    빈 = [b for b in 번들 if not 근.get(b) or not ("%s" % (근[b][0] if isinstance(근[b], list) else 근[b])).strip()]
    return _결과("빈칸 %d" % len(빈), {"빈칸": 빈}, 문구값={"줄수": len(번들), "빈칸": len(빈)})


def 규칙_누적폭(맥, 카, 입):
    """시나리오 축 누적 폭(1.3.1 D3) 기록 카드. 사전컴파일 `누적폭짓기` 가 설계도 경로 컴파일 때 비관 · 낙관 매출 축 경로를 회사 여러 해 누적 변화
    분포의 분위 폭에 맞춰 다시 지은 사실(`관측.누적폭`)을 장부와 「ADDER 가 정한 것」 표에 싣는다. 값을 쓰지 않는다(쓰기 없음).
    값 영향은 다시 지은 줄만 설계도 값(`관측.누적폭.전`)으로 돌린 기준 주당가치와의 차다(`되돌림` · 정한것요약)."""
    기 = 입.가("관측", "누적폭")
    if not isinstance(기, dict):
        return _결과("기록 없음", {}, 문구값={"요지": "매출 경로 누적 폭 기록이 없습니다(설계도 컴파일 기록 없음). 매출 경로는 가정에 적힌 그대로입니다."})
    분 = 기.get("분위") or [None, None]
    다 = [s for s in ("비관", "낙관") if s in (기.get("다시지음") or [])]
    if not 다:
        return _결과("다시 지은 시나리오 없음", {"다시지음": []}, 문구값={"요지": "비관 · 낙관 매출 경로의 여러 해 누적 폭이 회사 지난 매출의 누적 변화 폭 안이라 설계도 값 그대로 두었습니다."})
    끝 = sorted((기.get("분위폭") or {}).get(다[0]) or {"0": 0}, key=int)[-1]
    def 편(묶, s):
        v = 수(((기.get(묶) or {}).get(s) or {}).get(끝))
        return math.expm1(v) if v is not None else None
    아래, 위 = (100 - int(round(100 * 분[1])) if 분[1] is not None else None), (int(round(100 * 분[0])) if 분[0] is not None else None)
    요지 = ("비관 · 낙관 매출 경로를 회사 지난 매출의 여러 해 누적 변화 가운데 아래 %s%% · 위 %s%% 자리 폭에 맞춰 다시 지었습니다. "
          "마지막 예측 해 매출(기준 대비)은 설계도 %s 에서 규칙 %s 입니다. 그 폭보다 넓은 해만 좁혔고 나머지 해는 설계도 값 그대로입니다." % (
              위, 아래, " · ".join("%s %s" % (s, 꼴(편("설계도", s), "%1")) for s in 다), " · ".join("%s %s" % (s, 꼴(편("규칙값", s), "%1")) for s in 다)))
    되 = [[["가정", r, s, c], v, True] for r, 벌 in sorted((기.get("전") or {}).items()) for s, 열 in sorted((벌 or {}).items())
         for c, v in sorted((열 or {}).items())]
    return _결과("다시 지음 %s" % " · ".join(다), {"다시지음": 다, "되돌림": 되}, 문구값={"요지": 요지})


_결합캐시 = {}


def _결합풀이(맥):
    """결합 분위 풀이(1.3.1 D5 안A). 회사 이력 유사 경로로 기준 주당가치 분포의 하위 · 상위 분위를 잡고, 시나리오마다 κ 하나를 푼다.
    κ 는 매출 축 칸(기준 + κ × 설계도 편차)과 목표 이익률 카드의 비관 · 낙관 목표 편차(같은 κ 를 `_목표이익률셈` 배율로) 둘 다에 곱한다.
    결합 분위 카드(매출 축 칸)와 목표 이익률 카드(이익률 칸)가 같은 풀이를 읽는다. 결정론이고, 두 카드가 쓰는 칸을 뺀 가정이 같으면 같은 답이다.
    돌려줌: {상태(기록없음 · 엔진 · 되돌아감 · 씀) · 까닭 · 분 · κ · 칸(매출 축) · 주당 · 줄}."""
    import 결합분위 as _결                                   # noqa: PLC0415
    import 정상화 as _정                                     # noqa: PLC0415
    g = 맥.가정
    기 = 얻기(g, ("관측", "결합분위"))
    if not isinstance(기, dict) or not 기.get("설계"):
        return {"상태": "기록없음", "까닭": "설계도 매출 축 편차 기록이 없다"}
    목카 = next((c for c in 맥.표["카드"] if c["결정규칙"] == "목표이익률"), None)
    바 = {k: copy.deepcopy(v) for k, v in g.items() if k not in ("근거", "독자근거", "서술", "검토의견", "원천근거", "WACC근거")}
    뺄줄 = set(기.get("줄") or []) | set(_원가비율칸(g) or []) | {"182", "186"}
    for r in 뺄줄:
        for s_ in ("비관", "낙관"):
            if isinstance((바["가정"].get(r) or {}).get(s_), dict):
                바["가정"][r][s_] = None
    열쇠 = 정규해시([맥.가정경로, 맥.표해시, 바])
    if 열쇠 in _결합캐시:
        return copy.deepcopy(_결합캐시[열쇠])
    낸 = _결합풀이셈(맥, 기, 목카, _결, _정)
    _결합캐시[열쇠] = copy.deepcopy(낸)
    return 낸


def _결합풀이셈(맥, 기, 목카, _결, _정):
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        해 = _정.관측시계열(copy.deepcopy(맥.가정), 맥.가정경로).get("해") or []
    시작 = 수(얻기(맥.가정, ("관측", "구조블록시작연도")))
    해들 = [{"해": x["해"], "매출": 수(x.get("매출")), "영업이익률": 수(x.get("영업이익률"))} for x in 해
           if isinstance(x, dict) and isinstance(x.get("해"), int) and (not 시작 or x["해"] >= 시작)]
    if 맥.엔진()[0] is None:
        return {"상태": "엔진", "까닭": "엔진이 돌지 않아 결합 분위를 재지 못했다"}
    _, 영, _r = _결.열들(맥.가정)
    import 본선넘김 as _넘                                   # noqa: PLC0415
    둘 = _넘.안좁힐열(맥.가정, 기.get("줄") or [])              # 1.3.3. 회사 전망을 넣은 열 · 누적폭예외 열은 설계도 값 그대로다(κ 를 곱하지 않는다)
    편 = {k: d for k, d in _결.편차칸(기["설계"]).items() if k[2] != 영 and k[2] not in 둘[k[1]]}
    줄 = sorted({k[0] for k in 편})
    목문 = next(c for c in 맥.표["카드"] if c["번호"] == "M-목표마진")["문턱"]

    def 반응(h, s, k):
        """매출 칸을 κ 로 줄인 사본에 목표 이익률 카드가 같은 κ 로 이익률 편차를 줄여 쓸 칸을 얹는다(바닥 · 꼭대기는 줄인 매출 편차를 따라간다)."""
        if 목카 is None:
            return h
        맥2 = 맥락(h, 맥.가정경로, 표=맥.표, 표해시=맥.표해시)
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            r2 = 규칙_목표이익률(맥2, 목카, 기록(맥2), 배율={"비관": k, "낙관": k})
        if 카드쓰기(목카, r2.get("값")) != "가정칸" or r2.get("멈춤"):
            return h
        for 자리, v in r2["쓸칸"]:
            놓기(h, list(자리), copy.deepcopy(v))
        return h
    # 분포의 바탕은 목표 이익률 카드가 기준 칸을 쓴 뒤의 기준이다(고정점 바퀴 차례와 무관하게 같은 바탕)
    바탕 = 반응(copy.deepcopy(맥.가정), "기준", 1.0)
    분 = _결.값분포(바탕, 해들, 목문)
    if 분["상태"] != "씀":
        return {"상태": "되돌아감", "까닭": 분["까닭"], "해수": 분.get("해수"), "줄": 줄}
    cfg = _결.기본()
    κ, 칸, 주당, 못 = {}, {}, {}, []
    for s, 목 in (("비관", 분["하위"]), ("낙관", 분["상위"])):
        k_, c_, v_ = _결.κ풀기(바탕, 편, s, 목, cfg["κ상한"], 반응, cfg.get("κ하한", 0.0))
        if k_ is None:
            못.append("%s: %s" % (s, c_))
            continue
        κ[s], 주당[s] = k_, v_
        칸.update(c_)
    낸 = {"상태": "씀" if not 못 else "되돌아감", "분": 분, "κ": κ, "칸": 칸, "주당": 주당, "줄": 줄, "해수": 분["해수"]}
    if 못:
        낸["까닭"] = ("회사 이력으로 센 주당가치 분포(아래 %d%% %s · 위 %d%% %s)에 매출 · 이익률 편차의 크기를 함께 바꿔도 닿지 못했다(%s)" % (
            round(100 * 분["분위"][0]), 꼴(분["하위"], "n0"), round(100 * (1 - 분["분위"][1])), 꼴(분["상위"], "n0"), " · ".join(못)))
    return 낸


def 규칙_결합분위(맥, 카, 입):
    """결합 분위(1.3.1 D5 안A). 비관 · 낙관 매출 축 칸을 「기준 + κ × 설계도 편차」 로 쓴다. κ 는 `_결합풀이` 가 푼 값이고, 같은 κ 가
    목표 이익률 카드의 비관 · 낙관 목표 편차에도 곱해진다(그 칸은 그 카드가 쓴다). 그 시나리오 주당가치가 회사 이력 유사 경로로 센
    기준 주당가치 분포의 하위 · 상위 분위와 같다. 이력이 모자라거나 κ 해가 없으면(κ 밖 몫만으로 분위 밖) 쓰지 않고 앞 규칙 값 그대로 두며
    까닭을 장부 · 경보에 남긴다. 맡는 칸: 관측.결합분위.줄(매출 축 줄)의 비관 · 낙관 예측 열(영구 열은 목표 이익률 카드 몫이라 뺀다)."""
    기 = 입.가("관측", "결합분위")
    if not isinstance(기, dict) or not 기.get("설계"):
        return _결과("기록 없음", {}, 문구값={"요지": "설계도 매출 축 편차 기록이 없어 결합 분위를 쓰지 않았습니다. 비관 · 낙관 매출 경로는 앞 규칙 값 그대로입니다."})
    for k in (("관측", "대상영업이익률"), ("관측", "구조블록시작연도")):
        입.가(*k)
    for p in _재료파일:
        입.입력["원료:" + p] = 파일해시(os.path.join(맥.raw, p)) or "없음"
    if not 입.엔진됨():
        return _결과("엔진이 안 돌아 결합 분위를 못 셌다", {}, 멈춤=True, 문구값={"요지": "엔진이 돌지 않아 결합 분위를 재지 못했습니다."})
    풀 = _결합풀이(맥)
    입.값("결합풀이", {k: 풀.get(k) for k in ("상태", "κ", "해수")})
    if 풀["상태"] != "씀":
        return _결과("결합 분위를 쓰지 않음(%s)" % 풀["상태"], {"상태": 풀["상태"], "해수": 풀.get("해수"), "κ": 풀.get("κ")},
                   경보=[풀["까닭"]], 문구값={"요지": "%s. 비관 · 낙관은 앞 규칙 값 그대로입니다." % 풀["까닭"]})
    분, κ, 주당 = 풀["분"], 풀["κ"], 풀["주당"]
    기준주당 = 수(입.엔("기준", "요약", "주당가치"))
    값 = {"상태": "씀", "해수": 분["해수"], "이력": 분["이력"], "창수": 분["창수"], "구조표준오차": round(분["구조표준오차"], 9),
         "분위": 분["분위"], "하위": round(분["하위"], 6), "상위": round(분["상위"], 6), "중앙": round(분["중앙"], 6),
         "κ": κ, "줄": 풀["줄"], "기준주당": 기준주당,
         "기준자리": (round(분["기준자리"], 6) if 분.get("기준자리") is not None else None)}
    import 결합분위 as _결                                   # noqa: PLC0415
    띠 = _결.기본().get("기준자리띠") or [0.0, 1.0]
    자경 = []
    if 값["기준자리"] is not None and not (띠[0] <= 값["기준자리"] <= 띠[1]):
        자경.append("기준 시나리오 주당가치 %s 가 회사 이력으로 센 분포(한가운데 50번째 %s원)를 낮은 값부터 100칸 줄 세운 %d번째 자리로, 기본값 띠 %d~%d 밖이다. "
                  "기준 경로가 회사 지난 흐름의 가운데와 떨어져 있다는 기록이다(막지 않음)" % (
                      꼴(기준주당, "n0"), 꼴(분["중앙"], "n0"), round(100 * 값["기준자리"]), round(100 * 띠[0]), round(100 * 띠[1])))
    if not (주당["비관"] > 0 and 주당["비관"] < (기준주당 or 0) < 주당["낙관"]):
        return _결과("멈춤: 결합 분위 순서 · 비관 양수가 깨진다", 값, 멈춤=True,
                   문구값={"요지": "결합 분위로 맞춘 비관 %s · 기준 %s · 낙관 %s 가 비관 < 기준 < 낙관 · 비관 양수를 지키지 못해 멈췄습니다." % (
                       꼴(주당["비관"], "n0"), 꼴(기준주당, "n0"), 꼴(주당["낙관"], "n0"))})
    쓸 = [(["가정", r, s, c], v) for (r, s, c), v in sorted(풀["칸"].items())]
    요지 = ("비관 · 낙관을 회사 지난 %d해(%s~%s) 매출 · 영업이익률이 함께 움직인 길 %d개로 센 주당가치 분포의 아래 %d%% · 위 %d%% 자리에 맞췄습니다. "
          "설계도 매출 편차와 영업이익률 띠 편차의 모양은 그대로 두고 크기만 비관 %.2f배 · 낙관 %.2f배로 함께 바꿨습니다. 정상 이익 추정의 표준오차도 분포에 넣었습니다." % (
              분["해수"], 분["이력"][0], 분["이력"][1], 분["창수"], round(100 * 분["분위"][0]), round(100 * (1 - 분["분위"][1])), κ["비관"], κ["낙관"]))
    if 값["기준자리"] is not None:
        요지 += (" 회사 지난 흐름으로 만든 값들을 낮은 값부터 100칸으로 줄 세우면, 한가운데인 50번째는 %s원이고 기준 시나리오 값은 %d번째 자리입니다." % (
            꼴(분["중앙"], "n0"), round(100 * 값["기준자리"])))
    return _결과("씀(κ 비관 %.3f · 낙관 %.3f)" % (κ["비관"], κ["낙관"]), 값, 쓸, 경보=자경, 문구값={"요지": 요지})


def 규칙_설비수준(맥, 카, 입):
    """설비투자 수준(1.3.1 D5) 기록 카드. 사전컴파일 `설비수준짓기` 가 예측 CAPEX ÷ 매출이 회사 실적 범위를 크게 벗어나 유지 CAPEX 를
    매출연동(실적 감가상각비 ÷ 매출 중앙)으로 다시 지은 사실(`관측.설비수준`)을 장부와 「ADDER 가 정한 것」 표에 싣는다. 값을 쓰지 않는다(쓰기 없음).
    값 영향은 유지규칙 · 851 을 다시 짓기 전으로 돌린 기준 주당가치와의 차다(`되돌림`)."""
    기 = 입.가("관측", "설비수준")
    if not isinstance(기, dict):
        return _결과("기록 없음", {}, 문구값={"요지": "설비투자 수준 기록이 없습니다(설계도 컴파일 기록 없음). 설비투자는 가정에 적힌 그대로입니다."})
    범 = 기.get("범위") or [None, None]
    if not 기.get("다시지음"):
        return _결과("다시 짓지 않음", {"다시지음": False, "경보": bool(기.get("경보"))}, 경보=[기["판정"]] if 기.get("경보") else [],
                   문구값={"요지": "%s." % (기.get("판정") or "")})
    전 = 기.get("전") or {}
    되 = [[["구조", "투자", "유지규칙"], 전.get("유지규칙"), True], [["가정", "851"], 전.get("851"), 전.get("851") is not None]]
    요지 = ("예측 설비투자 ÷ 매출이 회사 지난 실적 범위(%s~%s) 밖인 칸 %d개만 닳은 설비를 다시 사는 몫을 매출과 함께 움직이게(지난 감가상각비 ÷ 매출 중앙 %s) 다시 지었습니다. "
          "매출이 늘어도 설비투자가 따라 늘지 않는 꼴을 막는 규칙입니다." % (꼴(범[0], "%1"), 꼴(범[1], "%1"), len(기.get("범위밖") or []), 꼴(기.get("유지율"), "%1")))
    return _결과("다시 지음(유지 CAPEX 매출연동 %s)" % 꼴(기.get("유지율"), "%1"), {"다시지음": True, "되돌림": 되}, 문구값={"요지": 요지})


비용비율줄 = (80, 84, 88, 92, 112, 116, 120)               # 원가 줄 k 의 12번 매출액 대비 비율 줄(자체검사.비용비율행과 같은 표)


def 규칙_결과순서(맥, 카, 입):
    """목표 영업이익률의 시나리오 순서(1.3.1 D3 · 1.5.0). 둘을 본다.
    1) 결과 순서 규칙이 설계도 목표를 기준 쪽으로 바꾼 시나리오(`관측.목표영업이익률.결과순서`): 전후를 싣고, 영구기간 결과 이익률이 비관 ≤ 기준 ≤ 낙관이고
       바꾼 목표에 닿았는지 엔진으로 다시 잰다. 어긋나면 멈춘다. 인원 길(1.5.0)이 실적 인건비율 범위에 닿아 남긴 차이는 결과 이익률이라 견주지 않는다.
    2) 목표 이익률에 맞추느라 뒤집힌 원가율(`역전` · 순서기준 결과): 받아들이지 않고 멈춘다(1.5.0). 1.4 까지의 판이 지은 가정에만 있다. 다시 컴파일하면 풀린다.
       목표 이익률 카드가 원가 비율 줄을 모두 맡은 판(완결 사이클)은 그 카드가 값을 다시 썼으므로 멈추지 않는다(순서는 자체검사 102 가 막는다)."""
    m = 입.가("관측", "목표영업이익률")
    역 = (m.get("역전") if isinstance(m, dict) else None) or {}
    결열 = {s: [c for c in (b.get("열") or [])] for s, b in sorted(역.items())
          if s in ("비관", "낙관") and isinstance(b, dict) and b.get("순서기준") == "결과" and b.get("열")}
    결순 = {s: {"설계도목표": 수((m.get("목표") or {}).get(s)), "결과목표": 수((b or {}).get("목표"))}
          for s, b in sorted(((m.get("결과순서") if isinstance(m, dict) and not m.get("규칙맡음") else None) or {}).items())
          if s in ("비관", "낙관") and 수((b or {}).get("목표")) is not None and 수((m.get("목표") or {}).get(s)) is not None}
    if not 결열 and not 결순:
        return _결과("결과 순서 맞춤이 뒤집은 열 없음", {}, 문구값={"요지": "결과 이익률 순서 맞춤이 원가율 순서를 뒤집은 열이 없습니다."})
    목카 = next((c for c in 맥.표["카드"] if c["결정규칙"] == "목표이익률"), None)
    if 목카 is not None and 결열:
        r목 = 규칙_목표이익률(맥, 목카, 입, 맞춤=False)
        v목 = r목.get("값") or {}
        if not r목.get("멈춤") and 카드쓰기(목카, v목) == "가정칸" and v목.get("완결사이클"):
            return _결과("목표 이익률 카드가 원가 비율 줄을 맡음", {"역전": 결열, "결과순서": 결순},
                       문구값={"요지": "원가 비율 줄은 목표 이익률 규칙(M-목표마진)이 맡았습니다."})
    if 결열:
        return _결과("멈춤: 목표 이익률에 맞추느라 원가율 순서가 뒤집혔다(%s). 설계도에서 다시 컴파일한다" % " · ".join("%s %d열" % (s, len(x)) for s, x in 결열.items()),
                   {"역전": 결열, "결과순서": 결순}, 멈춤=True,
                   문구값={"요지": "원가율이 비관에서 낮고 낙관에서 높게 뒤집혀 있어 규칙으로 정하지 않았습니다. 설계도에서 다시 컴파일해야 합니다."})
    바꾼글 = " ".join("설계도 %s 목표 영업이익률 %s 를 기준 %s 영업이익률 %s 로 다시 지었습니다(결과 이익률 순서 규칙)." % (
        s, 꼴(v["설계도목표"], "%1"), "목표" if m.get("길") else "결과 영구", 꼴(v["결과목표"], "%1")) for s, v in 결순.items())
    if not 입.엔진됨():
        return _결과("엔진이 안 돌아 결과 이익률 순서를 못 쟀다", {"결과순서": 결순}, 멈춤=True, 문구값={"요지": "엔진이 돌지 않아 결과 이익률 순서를 재지 못했습니다."})
    허 = float(카["문턱"]["목표허용"])                        # 맞춤 수렴 허용과 같은 폭(결과 순서 맞춤은 이 폭 안에서 목표에 닿는다)
    영구열 = (입.열() or {}).get("자리", {}).get("영구")

    def 율(s, c):
        o, n = 수((입.엔(s, "2.DCF", "15") or {}).get(c)), 수((입.엔(s, "2.DCF", "11") or {}).get(c))
        return (o / n) if n and o is not None else None
    마진 = {s: 율(s, 영구열) for s in 시나리오들} if 영구열 else {}
    어긋 = []
    if 영구열:
        비, 기, 낙 = (마진[x] for x in 시나리오들)
        if None in (비, 기, 낙) or 비 > 기 + 허 or 기 > 낙 + 허:
            어긋.append("영구기간 열 결과 영업이익률 비관 %s · 기준 %s · 낙관 %s" % (꼴(비, "%1"), 꼴(기, "%1"), 꼴(낙, "%1")))
        for s, v in 결순.items():                              # 바꾼 목표에 결과 영구 영업이익률이 닿았나(맞춤 수렴 허용 5e-4 와 같은 폭). 인원 · 결과 길은 남는 차이를 결과로 둔다
            if m.get("길") not in ("인원", "결과") and (마진[s] is None or abs(마진[s] - v["결과목표"]) > 허):
                어긋.append("%s 영구기간 열 결과 영업이익률 %s 가 다시 지은 목표 %s 와 다르다" % (s, 꼴(마진[s], "%1"), 꼴(v["결과목표"], "%1")))
    값 = {"결과순서": 결순, "마진": {영구열: {s: (round(v, 9) if v is not None else None) for s, v in 마진.items()}} if 영구열 else {}, "칸수": 0}
    if 어긋:
        return _결과("멈춤: 결과 영업이익률 순서가 어긋난다(%s)" % " · ".join(어긋[:4]), 값, 멈춤=True,
                   문구값={"요지": "결과 영업이익률 순서가 어긋나 규칙으로 정하지 않았습니다(%s)." % " · ".join(어긋[:2])})
    return _결과("설계도 목표를 다시 지은 시나리오 %s(결과 영업이익률 순서 지켜짐)" % " · ".join(결순), 값, [], 문구값={"요지": 바꾼글})


def 규칙_도구결함(맥, 카, 입):
    장 = 입.원("모순장부.json") or {}
    n = sum(1 for x in (장.get("항목") or []) if isinstance(x, dict) and ("%s" % x.get("등급", "")).lower() == "critical"
            and x.get("상태") != "해소" and not x.get("승격"))
    판 = "도구 결함 멈춤" if n else "없음"
    return _결과(판, {"건수": n}, 문구값={"건수": n, "판정": 판}, 멈춤=bool(n))


def 규칙_열람기록(맥, 카, 입):
    파 = []
    for 무 in 카["문턱"]["파일무늬"]:
        파 += 입.무늬(무)
    return _결과("파일 %d" % len(파), {"파일": 파}, 문구값={"파일수": len(파)})


def 규칙_원문확인대기(맥, 카, 입):
    낱 = 카["문턱"]["낱말"]
    n = 0
    for 블록 in ("근거", "WACC근거", "원천근거"):
        for v in (입.가(블록) or {}).values():
            if 낱 in json.dumps(v, ensure_ascii=False):
                n += 1
    return _결과("확인 불가 %d건" % n, {"건수": n}, 문구값={"건수": n})


규칙함수 = {
    "근거리진입": 규칙_근거리진입, "운전자본분류": 규칙_운전자본분류, "정상수준": 규칙_정상수준, "폐기": 규칙_폐기,
    "원가성격": 규칙_원가성격, "원가이음": 규칙_원가이음, "근거리닻": 규칙_근거리닻, "연구개발분리": 규칙_연구개발분리,
    "상각률": 규칙_상각률, "리스": 규칙_리스, "세율": 규칙_세율, "결손금": 규칙_결손금, "이자부부채": 규칙_이자부부채,
    "사이자본거래": 규칙_사이자본거래, "시나리오축": 규칙_시나리오축, "성과급": 규칙_성과급, "물가임금": 규칙_물가임금,
    "성장투자": 규칙_성장투자, "자본생산성": 규칙_자본생산성, "예측창": 규칙_예측창, "회전일수": 규칙_회전일수,
    "비지배": 규칙_비지배, "전환증권": 규칙_전환증권, "비영업지분": 규칙_비영업지분, "기저율보정": 규칙_기저율보정,
    "매출구분답": 규칙_매출구분답,
    "Kd등급": 규칙_Kd등급, "예측베타": 규칙_예측베타, "영구베타": 규칙_영구베타, "영구RONIC": 규칙_영구RONIC, "목표이익률": 규칙_목표이익률,
    "자료시점": 규칙_자료시점, "기록칸": 규칙_기록칸, "누적폭": 규칙_누적폭, "설비수준": 규칙_설비수준, "결합분위": 규칙_결합분위, "결과순서": 규칙_결과순서, "도구결함": 규칙_도구결함, "열람기록": 규칙_열람기록,
    "원문확인대기": 규칙_원문확인대기,
}


# ── 한 카드 돌리기 ──────────────────────────────────────

def _근거키(자리):
    """쓸 칸 자리의 근거 칸. 돌려줌: (근거 블록, 키) · 없으면 None."""
    if 자리[0] in ("가정", "시점가정") and len(자리) >= 2:
        return ("근거", 자리[1])
    if 자리[0] == "WACC" and 자리[-1] == "베타u" and "영구기간" not in 자리:      # 1.4.0. 영구기간 칸은 근거 10 의 지금 값(예측기간)이 아니다. 근거 10 · 14 끝에 한 토막으로 잇는다(`영구근거잇기`)
        return ("WACC근거", "10")
    return None


_사람누가 = re.compile(r"^(사람|사용자|회계사)")


def _쪼갬(번호):
    return {x.replace("A-", "").strip() for x in re.split(r"[+·,\s]+", "%s" % (번호 or "")) if x.strip()}


def 사람표(맥):
    """사람 답이 닿은 번호(가정 칸 · WACC근거 번호)와 검토 의견 번호. 돌려줌: (번호 집합, R-n 집합).
    멈춤기록 답(누가가 사람 · 사용자 · 회계사이거나 사람근거) · 넘긴 몫 장부의 사람 사유 · 사람근거 · 가정 검토의견의 사람근거 · 누가 사람.
    주장만 있고 근거 파일이 확인되지 않아도 사람 값으로 본다(쓰지 않는 쪽이 보수다)."""
    def 읽(이름):
        try:
            return json.load(io.open(os.path.join(맥.raw, 이름), encoding="utf-8"))
        except (OSError, ValueError):
            return None
    번, 검 = set(), set()
    기 = 읽("멈춤기록.json")
    for a in ((기 or {}).get("답") or []) if isinstance(기, dict) else []:
        if isinstance(a, dict) and (a.get("사람근거") or _사람누가.match("%s" % (a.get("누가") or ""))):
            대 = a.get("대상")
            번 |= set().union(*[_쪼갬(y) for y in (대 if isinstance(대, list) else [대])]) if 대 else set()
    넘 = 읽("넘긴몫.json")
    for x in ((넘 or {}).get("줄") or []) if isinstance(넘, dict) else []:
        if isinstance(x, dict) and (x.get("사람근거") or x.get("사유쪽") == "사람"):
            번 |= _쪼갬(x.get("번호"))
    for k, v in (맥.가정.get("검토의견") or {}).items() if isinstance(맥.가정.get("검토의견"), dict) else []:
        if isinstance(v, dict) and (v.get("사람근거") or _사람누가.match("%s" % (v.get("누가") or ""))):
            검.add(k)
    return 번, 검


def 고친이(맥, 카, 줄):
    """사람 값으로 선 카드의 값을 누가 정했나. 낸다: 「AI 대리」 · 「사람」. 그 카드에 닿는 검토 의견 · 덮어쓰기 · 넘긴 몫 줄의 답 파일이 모두 AI 대리 답이면 「AI 대리」(1.4.0).
    근거 파일을 못 찾으면 「사람」 으로 두지 않고 기록의 `답한이` 를 믿는다. 근거가 하나도 없으면(근거 칸 글만 사람 값) 「사람」."""
    import 닫힘판정 as _닫                                   # noqa: PLC0415
    원들 = [(맥.가정.get("검토의견") or {}).get(k) for k in 카.get("닿는검토") or []] + [얻기(맥.가정, ("판단모형", "덮어쓰기", 카["번호"]))]
    번들 = {(_근거키(x) or (None, None))[1] for x in 줄.get("사람칸") or []} | set(카.get("닿는검토") or [])
    try:
        with io.open(os.path.join(맥.raw, "넘긴몫.json"), encoding="utf-8") as f:
            원들 += [x for x in json.load(f).get("줄") or [] if isinstance(x, dict) and (_쪼갬(x.get("번호")) | {x.get("번호")}) & 번들]
    except (OSError, ValueError, AttributeError):
        pass
    누들 = []
    for v in 원들:
        근 = v.get("사람근거") if isinstance(v, dict) else None
        if isinstance(근, dict):
            길 = os.path.join(os.path.dirname(맥.raw), "%s" % (근.get("파일") or ""))
            누들.append(_닫.대리표지 if _닫.대리인가(근) or _닫.답한이(길, 근.get("답줄")) == _닫.대리표지 else "사람")
    return _닫.대리표지 if 누들 and all(x == _닫.대리표지 for x in 누들) else "사람"


def 사람값인가(맥, 자리, 표=None):
    k = _근거키(자리)
    if not k:
        return False
    번, _ = 표 if 표 is not None else 사람표(맥)
    if k[1] in 번:
        return True
    v = 얻기(맥.가정, k)
    return v is not 없음 and bool(_사람말.search(json.dumps(v, ensure_ascii=False)))


공시칸딱지 = ("[공시]", "[법령]")
_접수번호 = None


def 공시칸인가(맥, 자리):
    """접수번호가 적힌 공시 · 법령 칸인가(1.3.1). 그 칸의 근거 첫 칸이 [공시] · [법령] 이고 근거 글에 공시 접수번호가 있으면 참이다.
    규칙이 쓴 근거(규칙 머리)는 아니다. 판단 모형은 이 칸을 덮지 않는다(사람 값과 같이 두고 차이만 경보).
    기준은 사전컴파일 `닫을근거꼴` 과 같다(접수번호 정규식은 기본값표지 한 곳). 그 함수는 [판단] · 근거 없음만 닫고 판단 밖 근거는 두었다."""
    global _접수번호
    k = _근거키(자리)
    if not k:
        return False
    v = 얻기(맥.가정, k)
    if not isinstance(v, list) or not v or 규칙근거인가(v):
        return False
    if not any(("%s" % (v[0] or "")).strip().startswith(d) for d in 공시칸딱지):
        return False
    if _접수번호 is None:
        from 기본값표지 import 접수번호 as _접                  # noqa: PLC0415
        _접수번호 = _접
    return bool(_접수번호.search(" ".join("%s" % x for x in v[1:] if x is not None)))


# 규칙 근거의 머리 글은 엔진 `구조` 와 한 벌이다(엔진이 근거 10 의 지금 값 글에서 βU 현금보정 표식의 뜻을 읽는다 · `현금보정판정`)
from 엔진.구조 import (규칙근거머리, 규칙전근거머리 as 원래근거머리, 옛규칙전근거머리 as _옛원래근거머리,  # noqa: E402
                     쓴값머리, 현금보정표식, 근거현금보정표식, 근거지금글, 규칙근거인가)


def _값짧게(v):
    """근거 글에 싣는 값 한 토막. 수는 소수 셋째 자리까지, 시나리오 벌은 기준(없으면 첫 값)의 첫 열."""
    if isinstance(v, dict):
        for k in ("기준", "공통"):
            if k in v:
                return _값짧게(v[k])
        return _값짧게(next(iter(v.values()))) if v else "확인 불가"
    n = 수(v)
    return ("%.3f" % n).rstrip("0").rstrip(".") if n is not None else ("%s" % v)


def _현금보정말하나(줄):
    """이 규칙 결과가 βU 의 현금보정 상태를 스스로 말하는가(결과 값에 `현금보정` 칸이 있다 · J21). 말하지 않는 규칙(J22 영구 목표 βU)은
    근거 10 을 다시 쓸 때 앞 규칙 근거의 기계 표식을 잇는다."""
    v = (((줄 or {}).get("결과") or {}).get("값") or {})
    return isinstance(v, dict) and "현금보정" in v


def _규칙현금보정(줄, 옛=None):
    """규칙 근거에 실을 βU 현금보정 상태(「후」 · 「전」 · None). J21 은 βU 표 재료의 그 경로 `현금보정`(결과 값)을 싣는다.
    현금보정을 말하지 않는 규칙은 옛 근거가 규칙 근거이면 그 지금 값 글의 기계 표식을 잇는다(표식은 구조 전체 한 칸 · 근거 10 도 두 구간
    βU 에 한 칸이라, 영구 βU 를 쓴 규칙이 덮어도 예측 βU 를 쓴 규칙의 표식이 남는다. 순서 · 되풀이와 무관)."""
    if _현금보정말하나(줄):
        s = 줄["결과"]["값"].get("현금보정")
        return s if s in 현금보정표식 else None
    if 규칙근거인가(옛):
        return 근거현금보정표식(근거지금글(옛))
    return None


영구토막머리 = " ‖ 영구기간: "


def _영구토막떼기(글):
    """근거 글에서 J22 가 이은 영구기간 토막(머리부터 「규칙 전 근거」 앞 또는 글 끝까지)을 뗀다."""
    if 영구토막머리 not in 글:
        return 글
    앞, 뒤 = 글.split(영구토막머리, 1)
    자리 = 뒤.find(원래근거머리)
    return 앞 + (뒤[자리:] if 자리 >= 0 else "")


def 영구근거잇기(맥, 카, 줄):
    """영구 베타 규칙이 쓴 값의 까닭을 WACC근거 10(베타) · 14(자본구조)의 넷째 칸 끝에 잇는다. 예측기간 값의 근거를 덮지 않는다. 다시 돌려도 같다."""
    결 = (줄.get("결과") or {})
    if not any(list(자리)[:2] == ["WACC", "영구기간"] for 자리, _v in 결.get("맡은칸") or []):
        return
    토 = "%s%s %s %s. %s" % (영구토막머리, 규칙근거머리, 카["번호"], 카["이름"], 결["판정"])
    for 번 in ("10", "14"):
        근 = (맥.가정.get("WACC근거") or {}).get(번)
        if not isinstance(근, list) or len(근) < 4:
            continue
        글 = _영구토막떼기("%s" % (근[3] if 근[3] is not None else ""))
        자 = 글.find(원래근거머리)
        근[3] = 글 + 토 if 자 < 0 else 글[:자] + 토 + 글[자:]


def 규칙딱지(카, 줄=None, 칸=None):
    """규칙 근거 첫 칸 맨 앞에 다는 출처 딱지(「[계산] 」 꼴 · 자체검사 `_딱지` 목록 안). 규칙표 카드 `출처딱지` 가 정한다.
    글 하나면 그 딱지, 객체면 결과 경로(`경로`) · 근거 칸 번호(`칸`) · `기본` 차례로 고른다. 카드에 없으면 빈 글."""
    d = 카.get("출처딱지")
    if isinstance(d, dict):
        경 = (((줄 or {}).get("결과") or {}).get("값") or {}).get("경로")
        번 = "%s" % 칸[1] if isinstance(칸, (list, tuple)) and len(칸) > 1 else None
        d = (d.get("경로") or {}).get(경) or (d.get("칸") or {}).get(번) or d.get("기본")
    return "[%s] " % d if d else ""


def 규칙근거(맥, 카, 옛=None, 새값=없음, 옛값=없음, 줄=None, 칸=None):
    """규칙이 쓴 칸의 근거 글(근거와 값이 어긋나지 않게). 첫 칸 = 출처 딱지(`규칙딱지`) · 규칙 머리 · 카드. 넷째 칸 = 규칙글 · 쓴 값 · 판정 · 사람경보,
    끝에 규칙 전 근거(그 칸에 먼저 있던 글과 값)를 「지금 값의 근거가 아니다」 머리와 함께 남긴다. 이미 규칙 근거면 그 안의 규칙 전 근거를 잇는다
    (겹쳐 쌓지 않는다). 시각 없이 짓는다(다시 돌려도 같다). 칸 = 근거 자리(블록, 번호)."""
    원래 = ""
    if isinstance(옛, list) and 옛:
        옛 = [_영구토막떼기(x) if isinstance(x, str) else x for x in 옛]
        if 규칙근거인가(옛):
            끝 = "%s" % (옛[3] if len(옛) > 3 else "")
            for 머 in (원래근거머리,) + _옛원래근거머리:
                if 머 in 끝:
                    원래 = 끝.split(머, 1)[1]
                    break
        else:
            원래 = " | ".join("%s" % x for x in 옛 if "%s" % x)
            if 옛값 is not 없음 and 옛값 is not None:
                원래 = "값 %s. %s" % (_값짧게(옛값), 원래)
    elif 옛 not in (None, "", 없음):
        원래 = "%s" % 옛
    덧 = ""
    if 새값 is not 없음:
        덧 += "%s%s" % (쓴값머리, _값짧게(새값))
    결 = (줄 or {}).get("결과") or {}
    if 결.get("판정"):
        덧 += " · 판정 %s" % 결["판정"]
    표 = _규칙현금보정(줄, 옛)
    if 표:                                                  # βU 의 현금보정 상태(재료 후 · 전). 엔진이 표식의 뜻으로 읽는다(`현금보정판정`)
        덧 += " · 현금보정 %s %s" % (표, 현금보정표식[표])
    사경 = [w for w in ((결.get("값") or {}).get("사람경보") or []) if isinstance(w, str) and w]
    if 사경:
        덧 += " · 경보: %s" % " / ".join(사경)
    return ["%s%s %s %s" % (규칙딱지(카, 줄, 칸), 규칙근거머리, 카["번호"], 카["이름"]), "%s" % (얻기(맥.가정, ("메타", "평가기준일")) or ""),
            "규칙표 판 %s" % 맥.표["판"], 카["규칙글"] + 덧 + ((원래근거머리 + 원래) if 원래 else "")]


# 판단모형이 가정 칸을 쓰면 그 칸을 풀어 쓴 독자 글(레터 · 16번 시트)도 값과 맞춘다. 블록 이름은 가정 스키마의 독자층 글이다.
# 숫자만 갈아 끼우면 앞 글이 말하던 출처(예: 동종 상향식)에 다른 출처의 값(예: 업종 평균)이 붙는다. 그래서 글을 규칙이 정한 값과 출처로 다시 짓는다
독자글블록 = ("독자근거", "서사연결")
독자글덧 = "판단 모형이 「%s」 항목으로 정한 값입니다"


def _독자글키(자리):
    """쓴 칸 자리의 독자 글 키(가정 · 시점가정 번호, WACC 칸은 「WACC」). 없으면 None."""
    if 자리[0] in ("가정", "시점가정") and len(자리) >= 2:
        return "%s" % 자리[1]
    if 자리[0] == "WACC":
        return "WACC"
    return None


def _수잎(v, 길=()):
    """값의 수 잎 {경로: 수}. 시나리오 벌 · 열 dict 를 따라 내려간다."""
    if isinstance(v, dict):
        낸 = {}
        for k, x in v.items():
            낸.update(_수잎(x, 길 + (k,)))
        return 낸
    n = 수(v)
    return {길: n} if n is not None and not isinstance(v, bool) else {}


def _표기들(n):
    """수 하나를 글에 적는 꼴들 [(무늬, 꼴 이름)]. 비율은 %, 그 밖은 소수 둘 · 셋째 자리."""
    return [("%.3f" % n, "f3"), ("%.2f" % n, "f2"), ("%.2f%%" % (100 * n), "%2"), ("%.1f%%" % (100 * n), "%1")]


def _표기있음(글, 무, 형):
    뒤 = r"(?![\d%])" if not 형.startswith("%") else r"(?!\d)"
    return re.search(r"(?<![\d.])" + re.escape(무) + 뒤, 글) is not None


def _바뀐잎(옛값, 새값):
    """[(길, 옛 수, 새 수)] 값이 바뀐 수 잎."""
    옛잎, 새잎 = _수잎(옛값), _수잎(새값)
    return [(길, o, 새잎[길]) for 길, o in 옛잎.items() if 새잎.get(길) is not None and abs(새잎[길] - o) >= 1e-12]


def _독자글끝(카, 줄):
    판 = ((줄 or {}).get("결과") or {}).get("판정")
    return (독자글덧 % 카["이름"]) + (("(%s)." % 꼴(판, "글")) if 판 else ".")


def _WACC독자글(맥, 카, 줄, 옛글, 서사):
    """WACC 독자 글을 지금 WACC 칸 값과 βU 출처로 다시 짓는다. 출처는 βU 규칙의 경로(본값 · 업종 · 대상회귀),
    경로가 없는 규칙이면 앞 글의 출처 말(「…무차입베타」 앞)을 잇고, 그것도 없으면 판단 모형이 정했다고만 적는다."""
    W = 맥.가정.get("WACC") or {}
    예, 영 = W.get("예측기간") or {}, W.get("영구기간") or {}
    βf, βt, sp = 수(예.get("베타u")), 수(영.get("베타u")), 수(예.get("스프레드"))
    경로 = ((((줄 or {}).get("결과") or {}).get("값")) or {}).get("경로")
    if 경로 in _베타경로말:
        출처 = "%s 경로의 무차입베타" % _베타경로말[경로]
    elif "무차입베타(" in 옛글:
        출처 = 옛글.split("무차입베타(", 1)[0].strip() + " 무차입베타"
    else:
        출처 = "판단 모형이 정한 무차입베타"
    글 = "%s(%s)" % (출처, "%.2f" % βf if βf is not None else "확인 불가")
    if βt is not None and βf is not None and "%.2f" % βt != "%.2f" % βf:
        글 += ", 영구기간 무차입베타(%.2f)" % βt
    글 += "에 평가기준일 자본구조" + (("와 신용스프레드(%.2f%%p)" % (100 * sp)) if sp is not None else "")
    글 += "를 반영합니다." if 서사 else "를 반영해 산출했습니다."
    if 카.get("결정규칙") == "영구베타":                       # 영구 베타 규칙은 예측 베타의 출처를 바꾸지 않는다. 앞 규칙이 적은 끝 문장을 그대로 두고, 셈은 근거 칸에만 남긴다
        i = 옛글.find("판단 모형이 「")
        return 글 + " " + (옛글[i:] if i >= 0 else (독자글덧 % 카["이름"]) + ".")
    return 글 + " " + _독자글끝(카, 줄)


def 독자글맞추기(맥, 카, 자리, 옛값, 새값, 줄=None):
    """쓴 칸의 독자 글(`독자글블록` 의 같은 키)이 옛 값을 말하면 그 글을 규칙이 정한 값과 출처로 다시 짓는다. 숫자만 바꾸지 않는다.
    WACC 글은 βU 를 말하는 글(옛 값 표기 또는 베타 · βU 낱말)이면 `_WACC독자글` 틀로, 다른 칸 글은 바뀐 값의 표기(옛 글과 같은 꼴)와
    규칙 한 줄로 갈아 쓴다. 옛 값을 말하지 않는 글은 두지 않는다. 앞 값의 근거는 근거 칸 「규칙 전 근거」 에 남는다. 돌려줌: 고친 [(블록, 키)]."""
    키 = _독자글키(자리)
    if 키 is None:
        return []
    바뀐 = _바뀐잎(옛값, 새값)
    if not 바뀐:
        return []
    고친 = []
    for 블 in 독자글블록:
        d = 맥.가정.get(블)
        if not isinstance(d, dict) or not isinstance(d.get(키), str):
            continue
        옛글 = d[키]
        말함 = [(길, nv, 형) for 길, o, nv in 바뀐 for 무, 형 in _표기들(o) if _표기있음(옛글, 무, 형)]
        if 키 == "WACC":
            베타글 = 자리[-1] == "베타u" and ("베타" in 옛글 or "βU" in 옛글 or "βu" in 옛글)
            if not 말함 and not 베타글:
                continue
            글 = _WACC독자글(맥, 카, 줄, 옛글, 블 == "서사연결")
        else:
            if not 말함:
                continue
            본 = []
            for 길, nv, 형 in 말함:
                t = ("%s " % " ".join("%s" % x for x in 길) if 길 else "") + dict((f, m) for m, f in _표기들(nv))[형]
                if t not in 본:
                    본.append(t)
            글 = "값 %s. %s" % (" · ".join(본), _독자글끝(카, 줄))
        if 글 != 옛글:
            d[키] = 글
            고친.append((블, 키))
    return 고친


def 실행(맥, 카):
    입 = 기록(맥)
    함 = 규칙함수[카["결정규칙"]]
    r = 함(맥, 카, 입)
    쓰기 = 카드쓰기(카, r.get("값"))
    사표 = 사람표(맥)
    카사람 = bool(set(카.get("닿는검토") or []) & 사표[1])        # 이 카드에 닿는 검토 의견을 사람이 닫았다
    덮 = 얻기(맥.가정, ("판단모형", "덮어쓰기", 카["번호"]))
    덮 = None if 덮 is 없음 else 덮
    맡은, 사람칸, 공시칸, 전망칸, 범위칸, 차이 = [], [], [], [], [], []
    import 본선넘김 as _넘                                   # noqa: PLC0415
    지킨 = _넘.지킨열(맥.가정)
    쓸칸 = [[list(자리), v] for 자리, v in r["쓸칸"]]
    for 자리, v in list(쓸칸):                         # 한 판단 두 칸: 구조 선언이 같게 두라는 짝 칸에도 같은 값(규칙이 이미 적은 짝은 그대로)
        for 짝 in 짝칸(맥.가정, 자리):
            if not any(x[0] == 짝 for x in 쓸칸):
                쓸칸.append([짝, v])
    # 근거 범위 관문: 규칙이 쓰려는 값이 E 가 실적에서 잰 범위 밖이면 쓰지 않고 권장만 남긴다. 여러 줄이 한 답인 규칙은 한 줄만 밖이어도 모두 쓰지 않는다.
    # 줄마다 따로 서는 규칙(규칙표 카드 `범위밖처리` = 줄)은 그 줄만 뺀다
    밖 = 범위밖칸([[자리, r["관문값"].get("%s" % 자리[1], v)] for 자리, v in 쓸칸], E범위들(입)) if 쓰기 == "가정칸" and any(x[0][0] in ("가정", "시점가정") for x in 쓸칸) else {}
    for 자리, v in 쓸칸:
        지금 = 얻기(맥.가정, 자리)
        지금 = None if 지금 is 없음 else 지금
        다름 = not 같은가(v, 지금)
        if 쓰기 != "가정칸":
            continue
        if 덮 is not None or 카사람 or 사람값인가(맥, 자리, 사표):
            사람칸.append(자리)
            if 다름:
                차이.append({"자리": 자리, "규칙값": v, "지금값": 지금})
            continue
        if 공시칸인가(맥, 자리):                           # 접수번호 있는 공시 · 법령 칸은 덮지 않는다(1.3.1)
            공시칸.append(자리)
            if 다름:
                차이.append({"자리": 자리, "규칙값": v, "지금값": 지금})
            continue
        if _지킴어김(지킨, 맥.가정, 자리, v):               # 회사 전망을 넣은 칸은 덮지 않는다(1.3.3). 규칙 값과의 차이만 남긴다
            전망칸.append(자리)
            차이.append({"자리": 자리, "규칙값": v, "지금값": 지금})
            continue
        if 밖 and (카.get("범위밖처리") != "줄" or "%s" % 자리[1] in 밖):
            범위칸.append(자리)
            if 다름:
                차이.append({"자리": 자리, "규칙값": v, "지금값": 지금})
            continue
        맡은.append([자리, v])
        if 다름:
            차이.append({"자리": 자리, "규칙값": v, "지금값": 지금})
    보류 = None
    바꿀 = [(자리, v) for 자리, v in 맡은 if not 같은가(v, 얻기(맥.가정, 자리))]
    if 바꿀 and 맥.엔진()[0] is not None:            # 쓰면 엔진이 서지 않는 값은 쓰지 않는다(지금 엔진이 설 때만 본다)
        시험 = copy.deepcopy(맥.가정)
        for 자리, v in 바꿀:
            놓기(시험, 자리, copy.deepcopy(v))
        됨, 오류 = 맥.엔진(시험)
        if 됨 is None:
            보류 = 오류
            맡은 = []
    if 쓰기 != "가정칸":
        적용 = "권장만" if 쓰기 == "권장만" else "없음"
    elif 보류:
        적용 = "보류"
    elif 덮 is not None:
        적용 = "덮어씀"
    elif 사람칸 and not 맡은:
        적용 = "사람 값 우선"
    elif 사람칸:
        적용 = "일부 사람 값 우선"
    elif 범위칸 and not 맡은:
        적용 = "범위 밖 권장만"
    elif 범위칸:
        적용 = "일부 범위 밖"
    elif 공시칸 and not 맡은:
        적용 = "공시 값 우선"
    elif 공시칸:
        적용 = "일부 공시 값 우선"
    elif 전망칸:
        적용 = "일부 전망 값 우선" if 맡은 else "전망 값 우선"
    elif 맡은:
        적용 = "씀"
    else:
        적용 = "쓸 칸 없음"
    경보 = list(r["경보"])
    if 사람칸 and 차이:
        경보.append("사람 값과 규칙 값이 다르다(%d칸). %s" % (len(차이), 카["덮어쓸때경고"]))
    elif 공시칸 and 차이:
        경보.append("접수번호 있는 공시 · 법령 칸이라 규칙 값을 쓰지 않았다(%d칸 · 규칙 값과 다른 칸 %d)" % (len(공시칸), len(차이)))
    if 전망칸:
        경보.append("회사 전망을 넣은 칸이라 규칙 값을 쓰지 않았다(%d칸 · %s)" % (len(전망칸), " · ".join("%s번 %s" % (x[1], " ".join("%s" % y for y in x[2:])) for x in 전망칸[:4])))
    if 범위칸:
        경보.append("실적에서 잰 근거 범위 밖이라 규칙 값을 쓰지 않고 권장만 남겼다(%s)" % " · ".join(
            "%s 규칙 값 %.4g · 범위 %.4g ~ %.4g" % (x["이름"], x["값"], x["범위"][0], x["범위"][1]) for x in 밖.values()))
    if 보류:
        경보.append("규칙 값을 쓰면 엔진이 서지 않아 쓰지 않았다(%s)" % 보류)
    # 한 판단 두 칸의 앞 칸: 규칙이 쓸 칸 · 사람 값 칸, 그리고 규칙이 멈췄어도 덮어쓰기 · 사람 값이 든 이 카드의 칸
    짝원천 = [list(x) for x, _ in 맡은] + [list(x) for x in 사람칸] + [list(x) for x in 공시칸]
    if 쓰기 == "가정칸":
        짝원천 += [list(x) for x in r.get("칸") or [] if list(x) not in 짝원천
                 and (덮 is not None or 카사람 or 사람값인가(맥, x, 사표))]
    결과 = {"판정": r["판정"], "값": r["값"], "맡은칸": 맡은, "멈춤": bool(r.get("멈춤"))}
    if r.get("자료없음"):                                    # 구할 수 없는 자료로 멈춤(`_결과` 설명). 투자자 모드 판정이 읽는다
        결과["자료없음"] = r["자료없음"]
    return {"규칙": 카["번호"], "이름": 카["이름"], "규칙표판": 맥.표["판"], "규칙표해시": 맥.표해시, "도구판": 도구해시(),
            "입력": 입.입력, "입력해시": 정규해시(입.입력), "결과": 결과, "적용": 적용, "사람칸": 사람칸, "공시칸": 공시칸, "범위칸": 범위칸, **({"전망칸": 전망칸} if 전망칸 else {}),
            "덮어쓰기": 덮, "차이": 차이, "경보": 경보, "문구값": r["문구값"], "짝원천": 짝원천,
            "문구": 문구짓기(카["공개문구틀"], r["문구값"]),
            "근거강도": 문턱강도(카, (r.get("값") or {}).get("값정한문턱")) if (r.get("값") or {}).get("값정한문턱") else 카["근거강도"]}


def 카드들(표):
    차례 = {k: i for i, k in enumerate(표.get("묶음순서") or [])}
    return sorted(표["카드"], key=lambda c: 차례.get(c["근거강도"], 99))


def 카드찾기(표, 번호=None, 종류=None, 출처=None, 글=None):
    """넘긴 몫 줄 번호(「219」 · 「R-64」 · 「178+182」) · 종류 · 출처가 닿는 카드(없으면 None).
    카드에 `닿는글`(무늬 목록)이 있으면 줄 글이 그 무늬에 맞을 때만 닿는다(1.3.1 D3. 같은 검토 번호의 줄 가운데 그 카드가 다루는 줄만)."""
    조각 = [x.replace("A-", "").strip() for x in re.split(r"[+·,\s]+", "%s" % (번호 or "")) if x.strip()]
    for 카 in 표["카드"]:
        if 카.get("닫지못함"):
            continue
        if 카.get("닿는글") and not (글 and any(re.search(w, "%s" % 글) for w in 카["닿는글"])):
            continue
        if 종류 and 종류 in (카.get("닿는종류") or []):
            return 카
        if 출처 and "WACC근거" in 출처:
            if set(조각) & set(카.get("닿는WACC근거") or []):
                return 카
            continue
        if set(조각) & set(카.get("닿는칸") or []) or set(조각) & set(카.get("닿는검토") or []):
            return 카
    return None


def 돌리기(맥):
    return [실행(맥, 카) for 카 in 카드들(맥.표)]


def 적용하기(맥, 최대=6):
    """고정점까지 쓴다. 돌려줌: (마지막 바퀴 줄들, 쓴 칸 수). 가정은 맥.가정 에서 바뀐다."""
    쓴 = 0
    for _ in range(최대):
        바뀜 = 0
        for 카 in 카드들(맥.표):
            줄 = 실행(맥, 카)
            for 자리, v in 줄["결과"]["맡은칸"]:
                지금 = 얻기(맥.가정, 자리)
                k = _근거키(자리)
                if k and 지금 is not 없음 and 같은가(v, 지금):
                    # 값은 같은데 근거의 βU 현금보정 표식이 이 카드가 실을 것과 다르면(앞 판 근거 · 재료 갈림) 근거만 다시 쓴다.
                    # 이 카드가 쓴 근거, 또는 이 카드가 현금보정을 스스로 말하고(J21) 근거가 다른 규칙 근거(J22 가 이은 표식)일 때
                    옛근 = 얻기(맥.가정, k)
                    if (규칙근거인가(옛근)
                            and (규칙근거인가(옛근, 카["번호"]) or _현금보정말하나(줄))
                            and 근거현금보정표식(근거지금글(옛근)) != _규칙현금보정(줄, 옛근)):
                        맥.가정.setdefault(k[0], {})[k[1]] = 규칙근거(맥, 카, 옛근, v, 없음, 줄, k)
                        바뀜 += 1
                if 지금 is 없음 or not 같은가(v, 지금):
                    옛값 = 지금 if 지금 is 없음 else copy.deepcopy(지금)
                    놓기(맥.가정, 자리, copy.deepcopy(v))
                    # 값과 글이 어긋나지 않게 그 칸의 근거 글을 다시 쓰고(쓴 값 · 판정 · 경보 · 규칙 전 근거) 독자 글의 옛 값 표기를 새 값으로
                    if k:
                        블 = 맥.가정.setdefault(k[0], {})
                        블[k[1]] = 규칙근거(맥, 카, 블.get(k[1]), v, 옛값, 줄, k)
                    독자글맞추기(맥, 카, 자리, 옛값, v, 줄)
                    바뀜 += 1
                else:                                    # 값은 같아도 이미 규칙이 쓴 근거 글이면 지금 규칙표의 글로 맞춘다(규칙글 · 판이 바뀐 뒤 낡은 글이 남지 않게)
                    k = _근거키(자리)
                    블 = 맥.가정.get(k[0]) if k else None
                    옛근 = 블.get(k[1]) if isinstance(블, dict) else None
                    if 규칙근거인가(옛근):
                        새근 = 규칙근거(맥, 카, 옛근, v, 지금, 줄, k)
                        if 새근 != 옛근:
                            블[k[1]] = 새근
            if 카["결정규칙"] == "영구베타":
                영구근거잇기(맥, 카, 줄)
            # 한 판단 두 칸: 덮어쓰기 · 사람 값 칸이면 규칙은 쓰지 않지만, 구조 선언이 같게 두라는 짝 칸은 앞 칸의 그 값을 받는다
            for 자리 in 줄["짝원천"]:
                앞값 = 얻기(맥.가정, 자리)
                if 앞값 is 없음:
                    continue
                for 짝 in 짝칸(맥.가정, 자리):
                    if 얻기(맥.가정, 짝) != 앞값:
                        놓기(맥.가정, 짝, copy.deepcopy(앞값))
                        바뀜 += 1
        쓴 += 바뀜
        if not 바뀜:
            break
    else:
        raise RuntimeError("고정점에 닿지 못했다")
    미사용.선언맞추기(맥.가정)                                 # 비어 있던 213 을 채웠으면 「미사용」 선언도 거둔다
    return 돌리기(맥), 쓴


def 장부경로(회차):
    return os.path.join(회차, "_raw", 장부이름)


보정전곳 = os.path.join("_raw", "보정전")
보정전카드 = {"M-결합분위": "결합분위", "Q2-보정": "기저율보정", "M-누적폭": "누적폭"}


def 보정전남기기(맥, 원, 줄들):
    """1.7 A0-2. A4 절제 시험 재료 — 보정을 대기 직전 값을 `_raw/보정전/` 에 남긴다(값은 바꾸지 않는다).
      가정_판단모형앞.json  `--적용` 이 규칙을 대기 전 가정 전체(사전컴파일이 지은 설계도 값 · 누적폭 뒤)
      결합분위.json         M-결합분위 줄의 적용전(κ 를 곱하기 전 비관 · 낙관 매출 축 칸) · 결과 값(κ · 분위) · 관측.결합분위(설계 편차)
      기저율보정.json       Q2-보정 줄의 값(기저 · 사람값 · 보정값 — 이 카드는 권장만이라 가정 칸을 쓰지 않는다)
      누적폭.json           관측.누적폭(사전컴파일 누적폭짓기 — 「전」 이 좁히기 전 설계도 값)
    수축(수축.py)은 `_raw/수축.json` 에 제안만 내고 값 칸을 쓰지 않아 여기에 없다.
    한계: 결합분위의 「적용전」 은 장부 줄의 적용전(`적용전짓기`)이라 **모든 규칙 앞 값**이다. 결합분위 바로 앞 값이 아니다.
    같은 칸을 앞 규칙(누적폭 · 목표 이익률 띠 등)이 먼저 쓰면 결합분위 직전 값과 어긋난다. 절제 시험은 이 점을 감안해 읽는다."""
    곳 = os.path.join(맥.회차, 보정전곳)
    os.makedirs(곳, exist_ok=True)

    def 쓰기(이름, 것):
        p = os.path.join(곳, 이름)
        io.open(p + ".쓰는중", "w", encoding="utf-8").write(json.dumps(것, ensure_ascii=False, indent=1, default=str))
        os.replace(p + ".쓰는중", p)
    쓰기("가정_판단모형앞.json", 원)
    관 = 원.get("관측") if isinstance(원.get("관측"), dict) else {}
    for 카드, 이름 in 보정전카드.items():
        줄 = next((x for x in 줄들 if isinstance(x, dict) and x.get("규칙") == 카드), None)
        것 = {"카드": 카드, "장부줄": bool(줄)}
        if 줄:
            결 = 줄.get("결과") or {}
            것.update(판정=결.get("판정"), 값=결.get("값"), 적용전=줄.get("적용전"), 맡은칸=결.get("맡은칸"))
        if 이름 == "결합분위":
            것["관측"] = 관.get("결합분위")
        if 이름 == "누적폭":
            것["관측"] = 관.get("누적폭")
        쓰기(이름 + ".json", 것)
    return 곳


def 장부쓰기(맥, 줄들, 모드="회계사"):
    시각 = datetime.datetime.now().isoformat(timespec="seconds")
    for x in 줄들:
        x["시각"] = 시각
    장부 = {"형식": 장부형식, "규칙표판": 맥.표["판"], "규칙표해시": 맥.표해시, "도구판": 도구해시(),
          "가정": os.path.basename(맥.가정경로), "모드": 모드, "작성": 시각, "줄": 줄들}
    try:                                                            # 1.7 A0-3. 사후대조 보정표 상태 — 없거나 낡으면 「보정 없음」 을 장부에(값은 그대로)
        import 자체검사 as _검                                       # noqa: PLC0415
        판 = _검.보정표상태(맥.가정)
        if 판 is not None:
            장부["사후대조보정"] = {"상태": 판[0], "글": ("보정 없음(보정표 %s) — " % 판[0] if 판[0] != "있음" else "") + 판[1]}
    except Exception:                                               # noqa: BLE001
        pass
    p = 장부경로(맥.회차)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    임시 = p + ".쓰는중"
    io.open(임시, "w", encoding="utf-8").write(json.dumps(장부, ensure_ascii=False, indent=1, default=str))
    os.replace(임시, p)
    return p


def 장부읽기(회차):
    try:
        d = json.load(io.open(장부경로(회차), encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return d if isinstance(d, dict) and d.get("형식") == 장부형식 else None


# ── 모형 닫힘 확인(닫힘판정.py 가 부른다) ─────────────────

_다시잰것 = {}


def 다시재기(회차, 규칙):
    """돌려줌: (참거짓, 까닭, 장부 문구). 넷을 모두 지나야 참: 장부 줄 · 해시 셋 · 입력해시 · 다시 돈 결과와 가정 칸."""
    장부 = 장부읽기(회차)
    if not 장부:
        return False, "판단모형 장부가 없다", None
    줄 = [x for x in (장부.get("줄") or []) if isinstance(x, dict) and x.get("규칙") == 규칙]
    if not 줄:
        return False, "장부에 %s 줄이 없다" % 규칙, None
    줄 = 줄[-1]
    try:
        표, 표해시 = 규칙표읽기()
    except (OSError, ValueError) as e:
        return False, "규칙표를 못 읽었다(%s)" % type(e).__name__, None
    배, 배까닭 = 규칙표배포확인(표, 표해시, 회차)
    if not 배:
        return False, "규칙표가 배포 지문과 다르다(%s)" % 배까닭, None
    if 줄.get("규칙표해시") != 표해시 or 줄.get("도구판") != 도구해시():
        return False, "장부의 규칙표 · 도구 해시가 지금 파일과 다르다", None
    가정경로 = os.path.join(회차, "%s" % 장부.get("가정"))
    try:
        가정 = json.load(io.open(가정경로, encoding="utf-8"))
    except (OSError, ValueError):
        return False, "장부가 가리킨 가정 파일을 못 읽었다", None
    k = (os.path.abspath(회차), 규칙, 정규해시(가정), 표해시, 정규해시(줄))
    if k in _다시잰것:
        return _다시잰것[k]
    카 = next((c for c in 표["카드"] if c["번호"] == 규칙), None)
    if 카 is None:
        return False, "규칙표에 %s 카드가 없다" % 규칙, None
    맥 = 맥락(가정, 가정경로, 표, 표해시)
    지금 = 실행(맥, 카)
    if 지금["입력해시"] != 줄.get("입력해시"):
        낸 = (False, "입력해시가 장부와 다르다(재료가 바뀌었다)", None)
    elif not 같은가(지금["결과"], 줄.get("결과")):
        낸 = (False, "규칙을 다시 돌린 결과가 장부와 다르다", None)
    elif 지금["적용"] in ("덮어씀", "사람 값 우선", "일부 사람 값 우선"):
        낸 = (False, "덮어쓴 칸 · 사람 값 칸은 모형 닫힘이 아니다", None)
    elif 지금["결과"].get("멈춤"):
        낸 = (False, "재료 없음 · 확인 불가 멈춤인 결과는 모형 닫힘이 아니다", None)
    elif 지금["결과"]["맡은칸"] and ("적용전" not in 줄 or "적용전해시" not in 줄):
        낸 = (False, "맡은 칸이 있는 줄에 적용전 · 적용전해시가 없다(지웠거나 옛 장부다. --적용 을 다시 돌린다)", None)
    elif "적용전" in 줄 and 적용전해시(줄) != 줄.get("적용전해시"):
        낸 = (False, "적용전 값이 장부 줄 해시와 다르다(손으로 고쳤다)", None)
    elif 지금["적용"] == "보류":
        낸 = (False, "규칙 값을 쓰지 못한 카드(보류)는 모형 닫힘이 아니다", None)
    elif 지금["적용"] == "범위 밖 권장만":
        낸 = (False, "규칙 값이 실적에서 잰 근거 범위 밖이라 쓰지 않았다(모형 닫힘이 아니다)", None)
    elif 지금["적용"] == "전망 값 우선":
        낸 = (False, "회사 전망을 넣은 칸이라 규칙이 쓰지 않았다(모형 닫힘이 아니다)", None)
    elif 지금["적용"] == "공시 값 우선":
        낸 = (False, "접수번호 있는 공시 · 법령 칸이라 규칙이 쓰지 않았다(모형 닫힘이 아니다)", None)
    elif any(not 같은가(v, 얻기(가정, 자리)) for 자리, v in 지금["결과"]["맡은칸"]):
        낸 = (False, "가정 칸 값이 규칙 결과와 다르다", None)
    else:
        낸 = (True, "규칙 %s 다시 셈 일치(규칙표 %s)" % (규칙, 표["판"]), 지금["문구"])
    _다시잰것[k] = 낸
    return 낸


# ── 투자자 모드 ─────────────────────────────

모드들 = ("회계사", "투자자")
사람값적용 = ("덮어씀", "사람 값 우선", "일부 사람 값 우선")
질문번호 = ("Q1", "Q2", "Q3", "Q4")


def 모드읽기(가정):
    """가정 `메타.모드` ∈ {투자자, 회계사}. 없으면 회계사(지금 동작). 모르는 값은 ValueError."""
    메 = (가정 or {}).get("메타") if isinstance((가정 or {}).get("메타"), dict) else {}
    v = 메.get("모드")
    if v in (None, ""):
        return "회계사"
    if v not in 모드들:
        raise ValueError("메타.모드 는 %s 가운데 하나다(받은 값 %r)" % (" · ".join(모드들), v))
    return v


def 투자자표(표=None):
    return ((표 if 표 is not None else 규칙표읽기()[0]).get("투자자")) or {}


def 질문들(표=None):
    return list(투자자표(표).get("질문") or [])


def 갈래찾기(표, 번호=None, 종류=None, 출처=None, 글=None):
    """넘긴 몫 줄 하나가 어디로 가나. 돌려줌: (가는곳, 어떻게). 가는곳 = 카드 번호 · Q1~Q4 · None(카드 없음).
    차례: critical 은 J32 · 카드 닿는칸 · 닿는검토 · 닿는종류(회계사 모드 권장과 같은 셈) · 규칙표 `투자자.문항갈래`(첫 맞음)."""
    if 종류 == "critical":
        return "J32", "critical"
    카 = 카드찾기(표, 번호, 종류, 출처, 글)
    if 카:
        return 카["번호"], "카드 닿는칸"
    조각 = sorted(_쪼갬(번호) | set(re.findall(r"A-0*(\d+)", "%s" % (글 or ""))))   # 줄 글 속 가정 번호(A-030)도 번호 조각이다
    for g in 투자자표(표).get("문항갈래") or []:
        if any(re.search(m, c) for m in g.get("무늬") or [] for c in 조각):
            return g["가는곳"], "번호 무늬"
        if 글 and any(re.search(m, "%s" % 글) for m in g.get("낱말") or []):
            return g["가는곳"], "낱말"
    return None, "닿는 카드 없음"


def _장부줄(회차, 규칙):
    장 = 장부읽기(회차)
    줄 = [x for x in ((장 or {}).get("줄") or []) if isinstance(x, dict) and x.get("규칙") == 규칙]
    return 줄[-1] if 줄 else None


def 투자자판정(회차, 가는곳, 표=None, 줄판정=True):
    """가는곳 하나의 투자자 모드 판정. 돌려줌: {"갈래", "규칙", "이름", "까닭", "권장"}.
    갈래: 모형(다시 잰 모형 닫힘) · 정하지 못함(권장만 카드 · 보류 · 구할 수 없는 자료로 멈춘 결과. 이때 「자료없음」 칸에 독자 글) · 멈춤(그 밖의 멈춤 결과 · 닫지못함 카드) · 사람 값(덮어씀 · 사람 값 칸) ·
    확인 실패(장부 · 해시 · 배포 지문 · 다시 셈이 어긋남) · 카드 없음 · Q1~Q4(그 질문 답으로 닫힌다)."""
    표 = 표 if 표 is not None else 규칙표읽기()[0]
    if 가는곳 is None:
        return {"갈래": "카드 없음", "규칙": None, "이름": None, "까닭": "닿는 카드도 네 질문도 없다", "권장": None}
    if 가는곳 in 질문번호:
        q = next((x for x in 질문들(표) if x["번호"] == 가는곳), {})
        return {"갈래": 가는곳, "규칙": 가는곳, "이름": q.get("이름"), "까닭": "%s 답으로 닫힌다" % 가는곳, "권장": None}
    카 = next((c for c in 표["카드"] if c["번호"] == 가는곳), None)
    if 카 is None:
        return {"갈래": "카드 없음", "규칙": 가는곳, "이름": None, "까닭": "규칙표에 %s 카드가 없다" % 가는곳, "권장": None}
    낸 = {"규칙": 카["번호"], "이름": 카["이름"], "권장": None}
    if 카.get("닫지못함"):
        return dict(낸, 갈래="멈춤", 까닭="%s 는 모형도 닫지 못한다(원인을 고친다)" % 카["번호"])
    줄 = _장부줄(회차, 카["번호"]) if 회차 else None
    if 줄:
        낸["권장"] = 줄.get("문구")
    if 카["쓰기"] == "없음" and 줄판정:                     # 사실 · 기록 카드는 낱말로 들어온 줄을 닫지 못한다(카드 결과가 그 줄을 잡지 않는다). 막는다
        return dict(낸, 갈래="카드 없음", 까닭="%s 는 사실 · 기록 카드라 이 줄을 정하지 못한다(원인을 고치거나 카드를 더한다)" % 카["번호"])
    if 카["쓰기"] == "없음":
        pass                                              # 장부 표(정한것요약): 사실 카드 자신의 결과는 다시 재어 정함으로 센다
    elif 카드쓰기(카, ((줄 or {}).get("결과") or {}).get("값")) not in (투자자표(표).get("닫는쓰기") or ("가정칸",)):
        return dict(낸, 갈래="정하지 못함", 까닭="%s 카드는 권장만 낸다(가정 칸을 쓰지 않는다)" % 카["번호"])
    if 줄 and (줄.get("결과") or {}).get("멈춤") and (줄.get("결과") or {}).get("자료없음"):
        # 구할 수 없는 자료로 생긴 멈춤은 막지 않는다. 가정 값을 그대로 두고 레터 「ADDER 가 정하지 못한 것」 에 무엇을 못 구했는지 싣는다
        return dict(낸, 갈래="정하지 못함", 자료없음=줄["결과"]["자료없음"],
                    까닭="%s 자료를 구하지 못해 규칙 값을 내지 못했다(%s)" % (카["번호"], 줄["결과"].get("판정")))
    if 줄 and (줄.get("결과") or {}).get("멈춤"):
        return dict(낸, 갈래="멈춤", 까닭="%s 결과가 재료 없음 · 확인 불가 멈춤이다(%s)" % (카["번호"], (줄.get("결과") or {}).get("판정")))
    if 줄 and 줄.get("적용") == "보류":
        return dict(낸, 갈래="정하지 못함", 까닭="%s 규칙 값을 쓰면 엔진이 서지 않아 쓰지 않았다" % 카["번호"])
    if 줄 and 줄.get("적용") == "범위 밖 권장만":
        return dict(낸, 갈래="정하지 못함", 까닭="%s 규칙 값이 실적에서 잰 근거 범위 밖이라 쓰지 않았다" % 카["번호"])
    if 줄 and 줄.get("적용") == "공시 값 우선":
        return dict(낸, 갈래="정하지 못함", 까닭="%s 가 덮는 칸이 접수번호 있는 공시 · 법령 칸이라 규칙 값을 쓰지 않았다" % 카["번호"])
    if 줄 and 줄.get("적용") == "전망 값 우선":
        return dict(낸, 갈래="정하지 못함", 까닭="%s 가 덮는 칸이 회사 전망을 넣은 칸이라 규칙 값을 쓰지 않았다" % 카["번호"])
    if 줄 and 줄.get("적용") in 사람값적용:
        return dict(낸, 갈래="사람 값", 까닭="%s 칸에 사람 값(덮어쓰기 · 사람 답)이 있다" % 카["번호"])
    참, 까닭, 문구 = 다시재기(회차, 카["번호"]) if 회차 else (False, "회차 폴더를 모른다", None)
    if 참:
        return dict(낸, 갈래="모형", 까닭=까닭, 권장=문구)
    return dict(낸, 갈래="확인 실패", 까닭="모형근거 확인 실패(%s)" % 까닭)


# ── 「ADDER 가 정한 것」 표(레터 · 듀엣 · 18번 시트가 같은 함수로 부른다) ──

갈래차례 = ("정함", "사람", "정하지 못함", "멈춤", "확인 실패")


def _주당(전부):
    try:
        v = 전부["기준"]["요약"].get("주당가치")
        return float(v) if v is not None and math.isfinite(float(v)) else None
    except (TypeError, ValueError, KeyError):
        return None


def 적용전해시(줄):
    """적용전 값을 그 장부 줄의 규칙 · 입력해시 · 결과 · 규칙표 · 도구 해시에 묶는다. 손으로 고친 적용전은 다시 재기에서 확인 실패다."""
    return 정규해시({"규칙": 줄.get("규칙"), "입력해시": 줄.get("입력해시"), "결과": 줄.get("결과"), "규칙표해시": 줄.get("규칙표해시"),
                  "도구판": 줄.get("도구판"), "적용전": 줄.get("적용전")})


def 적용전짓기(원가정, 줄들, 옛장부=None):
    """`--적용` 이 쓴 칸의 규칙을 대기 전 값. 다시 적용해 지금 값이 이미 규칙 값이면 옛 장부의 적용전을 잇는다.
    돌려줌: 줄마다 `적용전` = [[자리, 값, 있음]] (값 영향 셈이 그 카드만 이 값으로 돌린다)."""
    옛 = {}
    for x in ((옛장부 or {}).get("줄") or []):
        for 자리, v, 있 in (x.get("적용전") or []) if isinstance(x, dict) else []:
            옛[(x.get("규칙"), tuple(자리))] = (v, 있)
    for 줄 in 줄들:
        낸 = []
        for 자리, v in (줄.get("결과") or {}).get("맡은칸") or []:
            원 = 얻기(원가정, 자리)
            있 = 원 is not 없음
            if 있 and 같은가(원, v) and (줄["규칙"], tuple(자리)) in 옛:
                원, 있 = 옛[(줄["규칙"], tuple(자리))]
            낸.append([list(자리), copy.deepcopy(원) if 있 else None, 있])
        줄["적용전"] = 낸
        줄["적용전해시"] = 적용전해시(줄)
    return 줄들


def _되돌린가정(가정, 적용전, 규칙=None):
    """그 카드의 칸만 적용전 값으로 돌린 사본(값 영향 셈). 규칙(현금보정을 스스로 말하는 카드)을 주면 칸의 규칙 근거도 규칙 전 글로 돌린다
    (규칙 근거의 βU 현금보정 기계 표식이 돌린 βU 에 붙지 않게 · 엔진 `현금보정판정`)."""
    g = copy.deepcopy(가정)
    for 자리, v, 있 in 적용전:
        k = _근거키(자리) if 규칙 else None
        근 = 얻기(g, k) if k else 없음
        if 규칙근거인가(근):     # 이 카드 근거 · 이 카드 표식을 이은 다른 규칙 근거(J22)
            끝 = "%s" % (근[3] if len(근) > 3 else "")
            원래 = next((끝.split(머, 1)[1] for 머 in (원래근거머리,) + _옛원래근거머리 if 머 in 끝), "")
            놓기(g, k, [원래] if 원래 else [])
        if 있:
            놓기(g, 자리, copy.deepcopy(v))
        else:
            d = 얻기(g, 자리[:-1])
            if isinstance(d, dict):
                d.pop(자리[-1], None)
    return g


_정한것칸 = {}


def 정한것요약(가정, 경로):
    """장부 줄마다 「누가 정했나」 · 값 영향. 장부가 없거나 다른 가정의 장부면 None.
    값 영향 = 지금 기준 주당가치 - 그 카드가 쓴 칸만 규칙을 대기 전 값(장부 `적용전`)으로 돌린 기준 주당가치. 둘 다 엔진으로 센다.
    장부 밖 줄: 사전컴파일이 목표 영업이익률을 판가 길로 맞췄으면(`관측.목표영업이익률.판가.씀`) 「S-판가맞춤」 줄 하나를 더한다(`판가맞춤줄` · 덧줄수).
    돌려줌: {"모드", "규칙표판", "주당가치", "장부줄수", "덧줄수", "줄": [{번호, 이름, 강도, 갈래, 적용, 문구, 판정, V돌림, 차, 비, 덮어쓰기, 까닭, 경보}]}. 경보 = 독자에게 닿을 경보(결과 값.사람경보).
    M-결합분위 줄만 분포가운데(주당가치 분포의 50 분위) · 기준자리(기준 주당가치의 분위 × 100, 정수)를 더 단다.
    줄 차례: 정함 · 사람 · 정하지 못함 · 멈춤 · 확인 실패 묶음 안에서 근거 없음 · 약 · 중 · 강 · 해당 없음, 같은 강도는 값 영향 절댓값이 큰 순서."""
    p = os.path.join(경로, "가정.json") if os.path.isdir(경로) else 경로
    회차 = os.path.dirname(os.path.abspath(p))
    장 = 장부읽기(회차)
    if not 장 or 장.get("가정") != os.path.basename(p):
        return None
    표, 해시 = 규칙표읽기()
    k = (os.path.abspath(p), 정규해시(가정), 정규해시(장), 해시)
    if k in _정한것칸:
        return _정한것칸[k]
    맥 = 맥락(가정, p, 표, 해시)
    전부, 오류 = 맥.엔진()
    V = _주당(전부) if 전부 else None
    표카 = {c["번호"]: c for c in 표["카드"]}
    강차례 = {s: i for i, s in enumerate(표.get("묶음순서") or [])}
    줄들 = []
    for r in 장.get("줄") or []:
        if not isinstance(r, dict):
            continue
        카 = 표카.get(r.get("규칙"))
        판 = 투자자판정(회차, r.get("규칙"), 표, 줄판정=False)
        if 카 is not None:                                   # 글은 지금 가정으로 다시 돌린 규칙에서(장부 글은 장부를 쓴 때의 엔진 값이다)
            지금 = 실행(맥, 카)
            r = dict(r, 문구=지금["문구"], 문구값=지금["문구값"], 근거강도=지금["근거강도"],
                     결과=dict(r.get("결과") or {}, 판정=지금["결과"]["판정"], 값=지금["결과"]["값"]))
        if 카 is None:
            갈 = "확인 실패"
        elif 카.get("닫지못함") and not (r.get("결과") or {}).get("멈춤"):   # 도구 결함 카드가 결함 0 을 냈다(사실 줄)
            갈 = "정함"
            판 = dict(판, 까닭="결함 없음")
        elif 판["갈래"] == "모형":
            갈 = "정함"
        elif 판["갈래"] == "사람 값":
            갈 = "사람"
        elif 판.get("자료없음"):
            갈 = "멈춤"                                      # 구할 수 없는 자료로 멈춘 줄. 막지는 않지만 표에서는 「자료가 없어 보류」 묶음이다
        elif 판["갈래"] == "정하지 못함" and (r.get("문구값") or {}).get("적용") == 다시맞춤적용:
            갈 = "정함"                                      # 권장만 카드지만 다시맞춤이 그 목표로 값을 닫았다(적용 칸이 지금 가정으로 다시 잰 판)
            판 = dict(판, 까닭="다시맞춤이 이 규칙의 목표 영업이익률로 영구기간 이익률을 닫았다(관측.목표영업이익률.닫음)")
        else:
            갈 = 판["갈래"]
        닫힘 = 갈 == "정함" and (r.get("문구값") or {}).get("적용") == 다시맞춤적용
        x = {"번호": r.get("규칙"), "이름": r.get("이름") or (카 or {}).get("이름"), "강도": r.get("근거강도") or (카 or {}).get("근거강도"),
             "갈래": 갈, "고친이": 고친이(맥, 카, r) if 갈 == "사람" and 카 is not None else None, "적용": r.get("적용"), "문구": r.get("문구") or "", "판정": (r.get("결과") or {}).get("판정"),
             "V돌림": None, "차": None, "비": None, "까닭": 판["까닭"],
             "덮어쓰기": ("판단모형.덮어쓰기.%s" % r.get("규칙")) if 카 is not None and 카드쓰기(카, (r.get("결과") or {}).get("값")) == "가정칸"
                         else ("설계도 동인가정.목표영업이익률" if 닫힘 else None),
             "틀": (카 or {}).get("공개문구틀") or "", "문구값": r.get("문구값") or {},
             "경보": [w for w in (((r.get("결과") or {}).get("값") or {}).get("사람경보") or []) if isinstance(w, str) and w]}   # 독자에게 닿을 경보(레터 부록 E · 듀엣)
        if r.get("규칙") == "M-결합분위":                     # 결합 분포의 가운데(50 분위) · 기준 시나리오 자리(낮은 값부터 100칸 줄 세운 순번). 레터 한계 줄 · 듀엣이 읽는다
            _v = (r.get("결과") or {}).get("값") or {}
            x["분포가운데"] = _v.get("중앙") if _v.get("상태") == "씀" else None
            x["기준자리"] = round(100 * _v["기준자리"]) if _v.get("상태") == "씀" and isinstance(_v.get("기준자리"), (int, float)) else None
        if r.get("규칙") == "M-목표마진":                     # 1.5.0. 목표에 닿지 못해 결과 이익률을 쓴 시나리오의 두 값. 레터 한계 줄이 읽는다
            _값 = (r.get("결과") or {}).get("값") or {}
            _v, x["결과까닭"] = _값.get("결과이익률") or {}, (_값.get("판가길") or {}).get("글")      # 판매단가를 맞춰 보지 못한 까닭(맞춰 봤으면 None)
            x.update({"%s%s" % (k, s): (_v.get(s) or {}).get(k) for k in ("목표", "결과") for s in 시나리오들})
        되 = [t for t in (r.get("적용전") or []) if isinstance(t, list) and len(t) == 3]
        if not 되 and 카 is not None and 카.get("쓰기") == "없음":       # 값을 쓰지 않는 기록 카드가 앞 단계(사전컴파일)의 규칙 전 값을 낸 경우(M-누적폭)
            되 = [t for t in ((((r.get("결과") or {}).get("값")) or {}).get("되돌림") or []) if isinstance(t, list) and len(t) == 3]
        if 갈 == "정함" and V is not None and 되 and any(not t[2] or not 같은가(t[1], 얻기(가정, t[0])) for t in 되):
            # 근거도 돌리는 것은 현금보정을 스스로 말하는 규칙(J21)뿐. 이은 표식은 앞 규칙 몫이라 그대로 둔다
            돌, 오 = 맥.엔진(_되돌린가정(가정, 되, r.get("규칙") if _현금보정말하나(r) else None))
            v2 = _주당(돌) if 돌 else None
            if v2 is not None:
                x.update(V돌림=v2, 차=V - v2, 비=((V - v2) / abs(v2)) if v2 else None)
        elif 갈 == "정함" and V is not None and (r.get("결과") or {}).get("맡은칸") and not 되:
            x.update(갈래="확인 실패", 까닭="맡은 칸이 있는데 적용전이 없어 값 영향을 셀 수 없다")
        elif 갈 == "정함" and V is not None and not 닫힘:     # 다시맞춤 닫힘은 규칙 전 값(설계도 목표)에 엔진이 닿지 못해 값 영향을 세지 않는다
            x.update(V돌림=V, 차=0.0, 비=0.0)
        줄들.append(x)
    덧 = 판가맞춤줄(가정, 맥, V, 장)                              # 1.3.1 D6. 사전컴파일 판가 길(장부 밖 컴파일 규칙 줄)
    줄들 += 덧
    줄들.sort(key=lambda x: (갈래차례.index(x["갈래"]) if x["갈래"] in 갈래차례 else 9, 강차례.get(x["강도"], 9),
                           -abs(x["비"] or 0.0), "%s" % x["번호"]))
    낸 = {"모드": 장.get("모드") or 모드읽기(가정), "규칙표판": 표["판"], "주당가치": V, "엔진오류": 오류 or None,
          "장부줄수": len([r for r in 장.get("줄") or [] if isinstance(r, dict)]), "덧줄수": len(덧), "줄": 줄들}
    _정한것칸[k] = 낸
    return 낸


판가맞춤번호 = "S-판가맞춤"
판가맞춤틀 = ("판가 수준 배율(비관 {배율비관:f3} · 기준 {배율기준:f3} · 낙관 {배율낙관:f3})을 {얹은해:글} 판가 변동률에 고르게 나눠 얹음. "
          "기준 시나리오 영구기간 판가 수준(마지막 실적 해 = 1) {전수준:f3}에서 {후수준:f3}. 까닭: 장기 목표 영업이익률 맞춤(이 맞춤은 원가 비율 줄을 옮기지 않음). "
          "{다른길:글}")
# 컴파일 뒤에 판가 칸이 다시 쓰인 회사의 틀(1.3.1 D7): 배율은 처음 맞춤으로만 적고 끝 수준은 최종 가정에서 읽는다
판가맞춤다시틀 = ("처음 맞춤: 판가 수준 배율(비관 {배율비관:f3} · 기준 {배율기준:f3} · 낙관 {배율낙관:f3})을 {얹은해:글} 판가 변동률에 얹음. {다시글:글}"
            "기준 시나리오 영구기간 판가 수준(마지막 실적 해 = 1) 처음 맞춤 앞 {전수준:f3}, 최종 가정 {후수준:f3}. {큰글:글}"
            "까닭: 장기 목표 영업이익률 맞춤(처음 맞춤은 원가 비율 줄을 옮기지 않음). {원가글:글}{다른길:글}")


def _해(열):
    m = re.search(r"(\d{4})", "%s" % 열)
    return int(m.group(1)) if m else None


def _판가끈가정(가정, p, 맥, 장=None):
    """판가 길을 끈 셈(원가율 길)의 최종 가정. 컴파일 기록(`관측.목표영업이익률.판가` 전값 · 후값 · 원가값 · 다른길.원가값)과 판단 모형 장부로 짓는다.
    1) 장부 줄마다 `적용전` 으로 판단 모형이 쓴 칸을 컴파일 값으로 돌린다(장부가 없으면 건너뜀).
    2) 얹은 판가 칸 가운데 판가 길 맞춤 값인 칸은 맞춤 앞 값으로, 원가 비율 칸 가운데 판가 길 컴파일 값인 칸은 원가율 길 컴파일 값으로 바꾼다.
    3) 장부가 있으면 그 가정에 `관측.목표영업이익률.판가.끔` 을 켜고 판단 모형 규칙을 같은 차례로 다시 대어(`적용하기`, 메모리 안 · 파일과 장부는 쓰지 않는다) 원가율 길 최종 가정을 짓는다.
    돌려줌: (가정 사본 또는 None, 까닭 글)."""
    다 = p.get("다른길") or {}
    원, 다원 = p.get("원가값") or {}, 다.get("원가값") or {}
    되 = [t for x in ((장 or {}).get("줄") or []) if isinstance(x, dict) for t in (x.get("적용전") or []) if isinstance(t, list) and len(t) == 3]
    g = _되돌린가정(가정, 되) if 되 else copy.deepcopy(가정)
    for r, 시들 in (p.get("전값") or {}).items():
        for s, 칸 in (시들 or {}).items():
            for c, v in (칸 or {}).items():
                if 같은가(얻기(g, ["가정", r, s, c]), (((p.get("후값") or {}).get(r) or {}).get(s) or {}).get(c, 없음)):
                    놓기(g, ["가정", r, s, c], v)
    for r, 칸 in 원.items():
        지금 = ((g.get("가정") or {}).get(r) or {}).get("기준") or {}
        for c, v in 칸.items():
            if c in 지금 and c in (다원.get(r) or {}) and 같은가(지금[c], v):
                지금[c] = 다원[r][c]
    if 다.get("인원값"):                                       # 1.5.0. 판가 길을 끄면 인원 증가율로 맞춘다(컴파일이 남긴 값)
        놓기(g, ["가정", "501"], copy.deepcopy(다["인원값"]))
    if 되 and getattr(맥, "가정경로", None):
        놓기(g, ["관측", "목표영업이익률", "판가", "끔"], True)     # 1.3.1 D7. 판가 길을 끈 셈이라 M-목표마진도 원가율 길로(`_판가길`)
        맥2 = 맥락(g, 맥.가정경로, 맥.표, 맥.표해시)
        try:
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                적용하기(맥2)
        except Exception as x:                               # noqa: BLE001
            return None, "판단 모형 규칙을 다시 대지 못했다(%s: %s)" % (type(x).__name__, ("%s" % x)[:120])
        g = 맥2.가정
    return g, ""


판가끈칸이름 = "판가끈셈.json"      # 회차 `_raw/` 의 판가 길을 끈 셈 칸(1.3.1 D7). 열쇠가 같을 때만 읽는다
_도구해시칸 = {}


def _도구해시():
    """판가 길을 끈 셈을 짓는 도구 글(판단모형 · 사전컴파일 · 평가 모형 엔진)과 그 셈이 읽는 설정(사전컴파일기본값 · 판단경보문턱)의 해시. 바뀌면 칸을 다시 센다."""
    if "값" not in _도구해시칸:
        여기 = os.path.dirname(os.path.abspath(__file__))
        곳들 = [os.path.join(여기, x) for x in ("판단모형.py", "사전컴파일.py", "dcf엔진.py",
                                               "사전컴파일기본값.json", "판단경보문턱.json")]   # 판가길 · 실적 범위 설정도 열쇠에(1.3.1 D7)
        곳들 += sorted(glob.glob(os.path.join(여기, "엔진", "*.py")))
        h = hashlib.sha256()
        for q in 곳들:
            try:
                h.update(open(q, "rb").read())
            except OSError:
                h.update(b"-")
        _도구해시칸["값"] = h.hexdigest()[:16]
    return _도구해시칸["값"]


def _판가끈값(가정, p, 맥, 장=None):
    """판가 길을 끈 셈의 기준 주당가치 → (값 또는 None, 까닭). 판단 모형 규칙을 다시 대는 셈이라 무겁다(1.3.1 D7: 9초가 66초).
    회차가 있으면 한 번 센 값을 `_raw/판가끈셈.json` 에 열쇠(가정 해시 · 판단모형장부 해시 · 규칙표 해시 · 도구 해시)와 함께 두고,
    열쇠가 같으면 그 값을 읽는다(도구 해시에 설정 JSON 둘도 든다). 열쇠가 하나라도 다르면 다시 센다. 칸은 값의 근거가 아니라 셈을 아끼는 사본이다."""
    곳 = os.path.join(맥.raw, 판가끈칸이름) if getattr(맥, "raw", None) else None
    열쇠 = 정규해시([정규해시(가정), 정규해시(장), getattr(맥, "표해시", None), _도구해시()]) if 곳 else None
    if 곳 and os.path.exists(곳):
        try:
            d = json.load(io.open(곳, encoding="utf-8"))
        except (OSError, ValueError):
            d = None
        if isinstance(d, dict) and d.get("열쇠") == 열쇠 and "값" in d:
            return d["값"], d.get("까닭") or ""
    g2, 까 = _판가끈가정(가정, p, 맥, 장)
    돌 = 맥.엔진(g2)[0] if g2 is not None else None
    v2 = _주당(돌) if 돌 else None
    if 곳 and os.path.isdir(맥.raw):
        try:
            with io.open(곳, "w", encoding="utf-8") as f:
                json.dump({"형식": "판가끈셈/1", "열쇠": 열쇠, "값": v2, "까닭": 까}, f, ensure_ascii=False, indent=1)
        except OSError:
            pass
    return v2, 까


def _첫까닭(글):
    """멈춤 까닭(원가 줄마다 「 / 」 로 이은 글)의 첫 줄 · 나머지 줄 수."""
    조 = [t for t in ("%s" % (글 or "")).split(" / ") if t.strip()]
    return (조[0] + (" 외 %d줄" % (len(조) - 1) if len(조) > 1 else "")) if 조 else "까닭 없음"


def _시글(시들):
    """바뀐 시나리오를 앞에 다는 글. 셋 다면 빈 글."""
    return "" if len(시들) == len(시나리오들) else "%s 시나리오의 " % " · ".join(시들)


def _판가최종(가정, p):
    """판가 길로 맞춘 뒤 판가 칸 · 원가 비율 칸이 다시 쓰였나를 최종 가정에서 본다(1.3.1 D7. M-목표마진이 판가 칸을 열마다 다시 쓴다).
    견줌 바탕은 컴파일 끝 기록 `원가전부`(세 시나리오 · 모든 열)이고, 얹은 판가 칸은 맞춤 직후 값 `후값` 이 앞선다(다시맞춤은 후값만 새로 적는다).
    기준만 보지 않는다. 시나리오마다 따로 본다. 돌려줌:
      판가시 · 원가시 = 칸이 바뀐 시나리오 목록, 판가규칙 · 원가규칙 = 바뀐 줄의 근거가 모두 M-목표마진 인가, 판가열 = 판가가 바뀐 열,
      수준 = 최종 가정의 판가 수준 {시: {열: 값}}(판가 칸이 바뀌었거나 수준이 기록과 다를 때만. 아니면 None), 큰 = 다시 쓰인 해(판가 칸은
      그대로인데 수준만 다르면 연간 예측 해 전부) 가운데 판가 수준이 앞 기간보다 가장 크게 움직인 (시, 열, 변동률) 또는 None."""
    import 사전컴파일 as S                                   # noqa: PLC0415
    판줄 = set(p.get("줄") or p.get("얹은해") or [])
    바탕 = _줄펴기({"가정": p.get("원가전부") or {}}, list(p.get("원가전부") or {}))
    for r, 시들 in (p.get("후값") or {}).items():
        for s, 칸 in (시들 or {}).items():
            바탕.setdefault(r, {}).setdefault(s, {}).update(칸 or {})
    for r, 칸 in (p.get("원가값") or {}).items():
        바탕.setdefault(r, {}).setdefault("기준", {}).update(칸 or {})
    지금 = _줄펴기(가정, list(바탕))
    바뀜 = [(r, s, c) for r in 바탕 for s in 시나리오들 for c, v in (바탕[r].get(s) or {}).items()
          if not 같은가(((지금.get(r) or {}).get(s) or {}).get(c, 없음), v)]

    def 규칙(줄):
        return bool(줄) and all(규칙근거인가(얻기(가정, ("근거", r)), "M-목표마진") for r in 줄)
    판, 원 = [x for x in 바뀜 if x[0] in 판줄], [x for x in 바뀜 if x[0] not in 판줄]
    낸 = {"판가시": [s for s in 시나리오들 if any(x[1] == s for x in 판)], "원가시": [s for s in 시나리오들 if any(x[1] == s for x in 원)],
         "판가규칙": 규칙({x[0] for x in 판}), "원가규칙": 규칙({x[0] for x in 원}), "판가열": {x[2] for x in 판}, "수준": None, "큰": None}
    기록 = p.get("수준") or {}
    수준 = {s: S._판가수준(copy.deepcopy(가정), s, 잔여=True) for s in 시나리오들}
    if not 판 and all(c not in 수준[s] or round(수준[s][c], 6) == round(v, 6)
                     for s in 시나리오들 for c, v in ((기록.get(s) or {}).get("후") or {}).items()):
        return 낸
    낸["수준"] = 수준
    변, 판칸 = [], {(s, c) for _, s, c in 판}
    for s in ("기준", "비관", "낙관"):                        # 크기가 같으면 기준, 앞 열이 먼저
        앞 = 1.0                                             # 마지막 실적 해 = 1
        for c, v in 수준[s].items():
            # 연간 예측 해만 센다(잔여 열은 다음 해의 앞 기간으로만 · 영구기간은 해가 아니다). 판가 칸이 다시 쓰였으면 그 칸의 해만(설계도 값 그대로인 해는 뺀다)
            if _해(c) and c in ((기록.get(s) or {}).get("후") or {}) and 앞 > 0 and (not 판칸 or (s, c) in 판칸):
                변.append((s, c, v / 앞 - 1))
            앞 = v
    낸["큰"] = max(변, key=lambda x: round(abs(x[2]), 9)) if 변 else None
    return 낸


def 판가맞춤줄(가정, 맥, V, 장=None):
    """1.3.1 D6. 사전컴파일이 목표 영업이익률을 판가 길로 맞췄으면 「ADDER 가 정한 것」 표의 한 줄(판단규칙표 카드가 아닌 컴파일 규칙 ·
    값은 `관측.목표영업이익률.판가`). 시나리오별 배율 · 얹은 해 · 기준 영구기간 판가 수준 전후 · 까닭 · 판가 길을 끈 셈과의 견줌.
    값 영향 = 지금 기준 주당가치 - 판가 길을 끈 셈(원가율 길 컴파일에 판단 모형 규칙을 다시 댄 최종 가정 · `_판가끈가정`)의 기준 주당가치. 그 길이 컴파일에서 멈췄으면 숫자를 내지 않고
    멈춤과 까닭을 문구에 싣는다. 원가바뀜 = 원가 비율 줄이 판가 길 컴파일 값에서 뒤 규칙으로 바뀌었나(세 시나리오). 판가 길을 쓰지 않았으면 빈 목록.
    컴파일 뒤에 판가가 다시 쓰였으면(1.3.1 D7 · `_판가최종`) 후수준은 최종 가정의 판가 수준이고 배율은 처음 맞춤으로만 적는다(판가맞춤다시틀).
    표 문구 · 레터 문장 · 장부 키가 모두 이 줄의 같은 칸을 읽는다."""
    p = (((가정 or {}).get("관측") or {}).get("목표영업이익률") or {}).get("판가") or {}
    if not p.get("씀") or not isinstance(p.get("얹은해"), dict):
        return []
    배 = p.get("배율") or {}
    해들 = sorted({h for cs in p["얹은해"].values() for h in (_해(c) for c in cs) if h is not None})
    수준 = (p.get("수준") or {}).get("기준") or {}
    영 = next((c for c in (수준.get("후") or {}) if not _해(c)), None) or "TV"
    다 = p.get("다른길") if isinstance(p.get("다른길"), dict) else None
    값 = {"배율비관": 배.get("비관"), "배율기준": 배.get("기준"), "배율낙관": 배.get("낙관"),
          "얹은해": ("%d~%d년" % (해들[0], 해들[-1]) if len(해들) > 1 else "%d년" % 해들[0]) if 해들 else None,
          "첫해": 해들[0] if 해들 else None, "끝해": 해들[-1] if 해들 else None,
          "전수준": (수준.get("전") or {}).get(영), "후수준": (수준.get("후") or {}).get(영),
          "다른길": ("다른 길(판가 맞춤을 끈 셈)은 멈췄음: %s" % _첫까닭(다.get("까닭"))) if 다 and 다.get("멈춤")
                  else "값 영향은 다른 길(판가 맞춤을 끈 셈)의 기준 주당가치와 견줌" if 다
                  else "다른 길(판가 맞춤을 끈 셈) 기록이 없어 값 영향을 세지 않음"}
    지킨 = [h for h in (_해(c) for c in (수준.get("후") or {})) if h is not None and 해들 and h < 해들[0]]
    끝 = _판가최종(가정, p)
    바뀐해 = [h for h in (_해(c) for c in 끝["판가열"]) if h is not None]
    지킨 = [h for h in 지킨 if not 바뀐해 or h < min(바뀐해)]      # 뒤에 다시 쓰인 해부터는 설계도 값 그대로가 아니다
    값["지킨끝해"] = max(지킨) if 지킨 else None                  # 판가 칸을 그대로 둔 근거리 해 가운데 마지막 해
    값["원가바뀜"] = 1 if 끝["원가시"] else None
    값["원가시글"] = "" if "기준" in 끝["원가시"] else _시글(끝["원가시"]) if 끝["원가시"] else None
    값["원가규칙"] = 1 if 끝["원가규칙"] else None
    틀 = 판가맞춤틀
    if 끝["수준"] is not None:
        틀, 큰 = 판가맞춤다시틀, 끝["큰"]
        값.update(후수준=끝["수준"]["기준"].get(영), 수준다시=1, 판가바뀜=1 if 끝["판가시"] else None, 판가규칙=1 if 끝["판가규칙"] else None,
                 판가시글=_시글(끝["판가시"]) if 끝["판가시"] else None,
                 큰시=큰[0] if 큰 else None, 큰해=_해(큰[1]) if 큰 else None, 큰률=큰[2] if 큰 else None)
        뒤 = {1: "그 뒤 목표 영업이익률 경로 규칙이 해마다 다시 맞춤. ", None: "처음 맞춤 뒤에 바뀜. "}
        값["다시글"] = "%s판가 변동률은 %s" % (값["판가시글"], 뒤[값["판가규칙"]]) if 값["판가바뀜"] else ""
        값["큰글"] = "%s 해 가운데 전체 판가 수준이 앞 기간보다 가장 크게 움직인 해는 %s 시나리오 %d년, %s. " % (
            "다시 쓰인" if 값["판가바뀜"] else "예측", 값["큰시"], 값["큰해"], 꼴(값["큰률"], "증감1")) if 큰 else ""
        값["원가글"] = "%s원가 비율은 %s" % (값["원가시글"], 뒤[값["원가규칙"]]) if 값["원가바뀜"] else ""
    값["다른길멈춤"] = 1 if 다 and 다.get("멈춤") else None
    값.update(_판가D8값(가정, p))
    x = {"번호": 판가맞춤번호, "이름": "목표 영업이익률 판가 맞춤", "강도": "약", "갈래": "정함", "적용": "씀",
         "문구": 문구짓기(틀, 값), "판정": "씀", "V돌림": None, "차": None, "비": None,
         "까닭": "사전컴파일이 장기 목표 영업이익률을 판가 수준 배율로 맞췄다(관측.목표영업이익률.판가)",
         "덮어쓰기": "설계도 동인가정.목표영업이익률", "틀": 틀, "문구값": 값, "경보": []}
    x.update({k: v for k, v in 값.items() if k not in ("얹은해", "다른길", "다시글", "큰글", "원가글")})
    if V is not None and 다 and not 다.get("멈춤"):
        v2, 까 = _판가끈값(가정, p, 맥, 장)
        if v2 is not None:
            x.update(V돌림=v2, 차=V - v2, 비=((V - v2) / abs(v2)) if v2 else None)
        else:
            x["까닭"] += " · 판가 길을 끈 셈을 엔진으로 세지 못했다%s" % (("(%s)" % 까) if 까 else "")
    return [x]


def _판가D8값(가정, p):
    """1.3.1 D8 레터 사실 값(최종 가정에서 다시 잰다 · 장부 키 「정:S-판가맞춤:…」): 비관 · 낙관 영구 열 판가 수준 ÷ 마지막 연간 예측 열 판가 수준 - 1
    (이음비관 · 이음낙관), 사이클 수렴 구간(창연수 · 수렴연수), 근거리 · 잔여 해 판가 이력 밖 첫 사실(밖…), 연 판가 변동 띠를 걸지 않은 판(띠없음 · 띠까닭),
    띠 넘김 건수(넘김수)."""
    import 사전컴파일 as S                                   # noqa: PLC0415
    낸 = {}
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        자 = _엔진모듈().계산(copy.deepcopy(가정), "기준")["기간"]["자리"]
    영, 끝 = 자.get("영구"), 자.get("예측.끝")
    for s in ("비관", "낙관"):
        L = S._판가수준(가정, s, 잔여=True)
        낸["이음" + s] = (L[영] / L[끝] - 1) if L.get(영) and L.get(끝) else None
    기 = 가정.get("기간") or {}
    k = int(기.get("수렴연수") or 0)
    낸["수렴연수"] = k or None
    낸["창연수"] = (int(기.get("상세추정연수") or 0) + k) if k else None
    밖 = next(iter(p.get("근거리밖") or []), None)
    if isinstance(밖, dict):
        낸.update(밖시=밖.get("시나리오"), 밖열=밖.get("열"), 밖해=_해(밖.get("열")), 밖무엇=밖.get("무엇"), 밖꼴=밖.get("근거꼴"),
                 밖수준=밖.get("수준"), 밖끝=밖.get("끝"), 밖끝열=밖.get("끝열"), 밖쪽=밖.get("쪽"),
                 밖변동=math.expm1(밖["로그변동"]) if isinstance(밖.get("로그변동"), (int, float)) else None)
    연 = p.get("연변동") if isinstance(p.get("연변동"), dict) else {}
    낸["띠없음"] = 1 if 연 and not 연.get("건다") else None
    낸["띠까닭"] = 연.get("까닭") if 낸["띠없음"] else None
    낸["띠없음꼴"] = ("대표" if 연.get("띠") else "이력") if 낸["띠없음"] else None    # 띠는 섰으나 구분 비중 미달 · 공시 긴 이력 표본 부족
    낸["넘김수"] = len(연.get("넘김") or []) or None
    return 낸


def 정한것줄(요, 번호):
    for x in (요 or {}).get("줄") or []:
        if x["번호"] == 번호:
            return x
    raise KeyError(번호)


# ── 대사 ────────────────────────────────────────────────

def 대사(맥, 장부=None):
    """돌려줌: (어긋남 목록, 못 맞댄 목록)."""
    어긋, 못 = [], []
    배, 배까닭 = 규칙표배포확인(맥.표, 맥.표해시, 맥.회차)
    if not 배:
        어긋.append("규칙표가 배포 지문과 다르다: %s(규칙표를 고쳤으면 판을 올리고 플러그인 뿌리 `배포지문.json` 도 고친다)" % 배까닭)
    try:
        경문 = json.load(io.open(경보문턱경로, encoding="utf-8"))
        카 = {c["번호"]: c for c in 맥.표["카드"]}
        짝 = [("J21", "띠", "βU띠"), ("J21", "본값최소", "βU본값최소곳"), ("J21", "본값결정계수중앙", "βU본값결정계수중앙"),
             ("J21", "벌어짐폭", "βU벌어짐폭"), ("J21", "규모비", "βU규모비"), ("J21", "소형다수비", "βU소형다수비"), ("J29", "비율", "속도비문턱")]
        for 번, k, 경k in 짝:
            if 카[번]["문턱"][k] != 경문[경k]["값"]:
                어긋.append("%s.%s 가 판단경보문턱.%s 와 다르다" % (번, k, 경k))
    except (OSError, ValueError, KeyError) as e:
        못.append("판단경보문턱 짝을 못 맞댔다(%s)" % type(e).__name__)
    if 장부 is not None and 장부.get("가정") != os.path.basename(맥.가정경로):
        장부 = None
    줄들 = 장부["줄"] if 장부 else 돌리기(맥)
    표카 = {c["번호"]: c for c in 맥.표["카드"]}
    for 줄 in 줄들:
        카 = 표카.get(줄.get("규칙"))
        if 카 is None:
            어긋.append("%s: 규칙표에 없는 카드" % 줄.get("규칙"))
            continue
        다시 = 문구짓기(카["공개문구틀"], 줄.get("문구값"))
        if 다시 != 줄.get("문구"):
            어긋.append("%s: 문구가 틀과 문구값으로 다시 지은 것과 다르다" % 카["번호"])
            continue
        조각 = 문구풀기(카["공개문구틀"], 줄["문구"])
        if 조각 is None:
            어긋.append("%s: 문구를 틀로 풀지 못했다" % 카["번호"])
            continue
        꼴들 = {m.group(1): m.group(2) for m in _자리표.finditer(카["공개문구틀"])}
        for 이름, 원천 in (카.get("대사") or {}).items():
            v, 왜 = 맥.원천값(원천)
            if 왜 == "엔진":
                못.append("%s.%s: 엔진이 안 돌아 못 맞댔다" % (카["번호"], 이름))
                continue
            기대 = 꼴(v, 꼴들[이름])
            if 조각.get(이름) != 기대:
                어긋.append("%s.%s: 문구 「%s」 대 %s 「%s」" % (카["번호"], 이름, 조각.get(이름), 원천, 기대))
    return 어긋, 못


# ── 보기 ────────────────────────────────────────────────

def 표찍기(줄들):
    print("%-8s %-4s %-14s %-4s %s" % ("카드", "강도", "적용", "차이", "판정 / 문구"))
    for x in 줄들:
        print("%-8s %-4s %-14s %-4d %s" % (x["규칙"], x["근거강도"], x["적용"], len(x["차이"]), x["결과"]["판정"]))
        print("%s  %s" % (" " * 8, x["문구"]))
        for d in x["차이"][:3]:
            print("%s  차이 %s 규칙 %s · 지금 %s" % (" " * 8, ":".join(d["자리"]), _짧게(d["규칙값"]), _짧게(d["지금값"])))
        if len(x["차이"]) > 3:
            print("%s  차이 외 %d칸" % (" " * 8, len(x["차이"]) - 3))
        for w in x["경보"]:
            print("%s  경보 %s" % (" " * 8, w))


def 정한것찍기(요):
    print("모드 %s · 규칙표 판 %s · 기준 주당가치 %s · 장부 줄 %d" % (요["모드"], 요["규칙표판"], _짧게(요["주당가치"]), 요["장부줄수"]))
    print("%-8s %-4s %-10s %-14s %-14s %-12s %s" % ("카드", "강도", "갈래", "규칙 전", "규칙 뒤", "값 영향", "이름 / 문구"))
    for x in 요["줄"]:
        영 = "-" if x["비"] is None else "%+.2f%%" % (x["비"] * 100)
        전 = "-" if x.get("V돌림") is None else _짧게(x["V돌림"])          # 1.3.1. 규칙 전 값(그 카드만 돌린 기준 주당가치)과 규칙 값(지금)을 나란히
        뒤 = "-" if x.get("V돌림") is None else _짧게(요["주당가치"])
        print("%-8s %-4s %-10s %-14s %-14s %-12s %s" % (x["번호"], x["강도"], x["갈래"], 전, 뒤, 영, x["이름"]))
        print("%s  %s" % (" " * 8, x["문구"]))
        if x["갈래"] not in ("정함",):
            print("%s  까닭 %s" % (" " * 8, x["까닭"]))
    셈 = {}
    for x in 요["줄"]:
        셈[x["갈래"]] = 셈.get(x["갈래"], 0) + 1
    print("갈래별 %s" % " · ".join("%s %d" % kv for kv in 셈.items()))


_베타경로말 = {"본값": "동종 본값 평균", "동종보강": "업종 평균을 섞은 동종 값", "업종": "업종 평균", "대상회귀": "이 회사 자신의 주가 회귀"}


AI몫머리 = "  [AI 몫 · 안내에 넣지 않음] "            # 답을 적을 때 AI 가 보는 줄(가정 칸 · 적는 꼴 · 적는 명령). 사용자 안내 파일에는 쓰지 않는다


def 멈춤문항글(표, 맥=None):
    """투자자 모드 확인 질문 안내. 돌려줌: [(줄, 사용자 글인가)].
    사용자 글 줄은 쉬운 말(`용어.py --쉬운말` 0)이고, AI 몫 줄(가정 칸 키 · 적는 꼴 · 적는 명령)은 `AI몫머리` 를 달아 화면에만 찍는다."""
    낸 = [("# 확인 질문 안내", True), ("", True),
          ("투자자 모드라 네 가지만 여쭙니다. 나머지는 ADDER 의 자동 판단 규칙이 정합니다.", True)]
    for q in 질문들(표):
        낸 += [("", True), ("%s %s" % (q["번호"], q["이름"]), True), ("  질문: %s" % q["질문"], True),
               ("  답: %s" % q["답꼴"], True), ("  답하지 않으면: %s" % q["무응답"], True)]
        낸 += [(줄, True) for 줄 in _질문표(맥, q) + _답닿음(맥, q)]
        낸.append((AI몫머리 + "답이 가는 칸: %s (사람 답 파일 `_raw/사람답/` 근거)" % q["가는칸"], False))
        if q.get("적는꼴"):
            낸.append((AI몫머리 + "가정에 적는 꼴: %s" % q["적는꼴"], False))
        낸.append((AI몫머리 + "적는 명령: python3 스크립트/넘긴몫.py 가정.json --사유 %s \"<답>\" --사람 --근거 _raw/사람답/<파일>"
                   " (가정 칸에 답과 근거를 적고 이 줄을 닫는다. 덧칸은 --덧 '<JSON 객체>')" % q["번호"], False))
    return 낸


def 멈춤문항찍기(표, 모드, 맥=None, 낼=None):
    """화면에는 사용자 글과 AI 몫 줄을 모두 찍는다. `낼` 을 주면 그 파일(확인 질문 안내 `_raw/멈춤_문항통지.md`)에 사용자 글 줄만 쓴다."""
    if 모드 != "투자자":
        print("회계사 모드다. 멈춤 문항은 지금처럼 거친 바퀴 한 표 · 기본 셋 · 뼈대 판단으로 낸다(넘긴 몫 줄에 모형 권장이 붙는다)")
        return
    줄들 = 멈춤문항글(표, 맥)
    for 줄, _ in 줄들:
        print(줄)
    if 낼:
        with io.open(낼, "w", encoding="utf-8", newline=chr(10)) as f:
            f.write("\n".join(줄 for 줄, 사용자 in 줄들 if 사용자) + "\n")
        print("")
        print("확인 질문 안내(사용자 글 줄만)를 썼다: %s" % 낼)


# ── 멈춤 문항 화면: 질문이 가리키는 표 · 답이 값에 쓰이는지(판단 기록에서 읽는다. 새 판정 없음) ─────

_적용말 = {"씀": "값에 씀", "일부 사람 값 우선": "값에 씀(일부 칸은 사람이 적은 값이 앞섬)",
          "덮어씀": "직접 고친 값이 앞섬(이 답으로 쓰지 않음)", "사람 값 우선": "사람이 적은 값이 앞섬(이 답으로 쓰지 않음)",
          "범위 밖 권장만": "실적에서 본 범위 밖이라 쓰지 않음", "일부 범위 밖": "값에 씀(실적에서 본 범위 밖인 칸은 뺌)",
          "보류": "쓰면 평가 모형이 서지 않아 쓰지 않음", "쓸 칸 없음": "값에 쓰는 규칙이지만 지금은 쓴 칸 없음",
          "권장만": "참고로 보이기만 함(값에 쓰지 않음)", "없음": "기록만 함(값에 쓰지 않음)"}
_값에쓴적용 = ("씀", "일부 사람 값 우선", "일부 범위 밖")


def 답적용(가정경로, 키):
    """질문 답 칸 하나(`판단모형.사람답.<키>`)가 이번 값에 쓰였나. 질문 화면 · 듀엣 · 레터가 같이 부르는 한 곳이다.
    판단 기록(`_raw/판단모형장부.json`) 줄 가운데 입력에 그 답 칸(`가정:판단모형:사람답:<키>`)이 있는 규칙과 그 규칙의 적용 상태를 그대로 옮긴다(새 판정 없음).
    돌려줌: {"기록": 이 가정의 판단 기록이 있나, "때", "씀", "다시맞춤", "줄": [(규칙, 이름, 적용말)]}. 기록이 없으면 씀 = False 이고 기록 = False."""
    p = os.path.abspath(가정경로)
    if os.path.isdir(p):
        p = os.path.join(p, "가정.json")
    장 = 장부읽기(os.path.dirname(p))
    낸 = {"기록": False, "때": None, "씀": False, "다시맞춤": False, "줄": []}
    if not 장 or 장.get("가정") != os.path.basename(p):
        return 낸
    낸.update(기록=True, 때=장.get("작성") or "때 모름")
    칸 = "가정:판단모형:사람답:%s" % 키
    for x in 장.get("줄") or []:
        if not isinstance(x, dict) or 칸 not in (x.get("입력") or {}):
            continue
        적 = "%s" % (x.get("적용") or "")
        if (x.get("문구값") or {}).get("적용") == 다시맞춤적용:
            말 = "값에 씀(다시 맞춤 단계가 이 규칙의 영업이익률 경로를 씀)"
            낸.update(씀=True, 다시맞춤=True)
        else:
            말 = _적용말.get(적, 적 or "적용 상태 없음")
            if 적 in _값에쓴적용:
                낸["씀"] = True
        낸["줄"].append((x.get("규칙"), x.get("이름") or x.get("규칙"), 말))
    return 낸


def _답닿음(맥, q):
    """질문 답이 이번 값에 쓰이는지(`답적용` 을 글로). 기록이 없거나 다른 가정의 기록이면 적지 못했다고 쓴다."""
    if 맥 is None:
        return []
    d = 답적용(맥.가정경로, q.get("키"))
    if not d["기록"]:
        return ["  이 답이 이번 값에 쓰이나: 아직 이 가정의 판단 기록이 없어 적지 못했습니다(자동 판단 규칙을 적용한 뒤 다시 찍으면 적힙니다)"]
    if not d["줄"]:
        return ["  이 답이 이번 값에 쓰이나: 쓰이지 않음. 지금 판단 기록(%s)에 이 답을 읽는 규칙이 없습니다" % d["때"]]
    머리 = ("  이 답이 이번 값에 쓰이나: 씀. 지금 판단 기록(%s)에서 아래 규칙이 이 답을 읽어 값에 썼습니다" % d["때"] if d["씀"] else
           "  이 답이 이번 값에 쓰이나: 쓰이지 않음. 지금 판단 기록(%s)에서 이 답을 읽는 규칙은 값에 쓰지 않았습니다. 답은 참고로 보이기만 합니다" % d["때"])
    return [머리] + ["    - %s: %s" % (_화면값(이름), 말) for _규, 이름, 말 in d["줄"]]


def _해말(k):
    m = re.fullmatch(r"FY(\d{4})A?", "%s" % k)
    if m:
        return "%s년" % m.group(1)
    m = re.fullmatch(r"(\d{1,2})M(\d{2})A?", "%s" % k)
    return "20%s년 %s개월 누계" % (m.group(2), m.group(1)) if m else "%s" % k


def _질문표(맥, q):
    """질문문이 「아래」 라고 가리키는 자료(Q1 매출 구분과 비중 · Q2 다섯 구간 · Q4 지난 실적)를 표로. 판단 모형이 그 답을 읽을 때 쓰는 같은 자료다."""
    if 맥 is None or q.get("번호") not in ("Q1", "Q2", "Q4"):
        return []
    try:
        return {"Q1": _표매출구분, "Q2": _표다섯구간, "Q4": _표지난실적}[q["번호"]](맥, q)
    except Exception as e:                                   # noqa: BLE001
        return ["  (아래 표를 만들지 못했습니다: %s)" % ("%s" % e).split("\n")[0][:120]]


def _공시갈래표(맥, 갈, 모델수):
    """공시가 나눈 매출 갈래(`_raw/매출구분판정.json`)와 늘어난 매출에서 갈래마다의 몫. 금액 자료(공시갈래실적)가 없으면 이름만 보이고 없다고 적는다."""
    실, 이름들 = 갈["실적"], 갈["이름"]
    낸 = ["  아래 표: 공시가 나눈 매출 갈래 %d개(%s). 이 평가는 지금 %d개로 합쳐 셈합니다" % (len(이름들), 갈["출처"] or "출처 미기재", 모델수)]
    열 = [k for k in next(iter(실.values()), {}) if all(수((실.get(n) or {}).get(k)) is not None for n in 이름들)][-2:] if 실 else []
    if not 열:
        return 낸 + ["    %s" % n for n in 이름들] + ["    (갈래마다의 금액은 조사 산출에 옮겨지지 않아 비중과 늘어난 몫을 보이지 못합니다)"]
    합 = {k: sum(수(실[n][k]) for n in 이름들) for k in 열}
    늘 = 합[열[-1]] - 합[열[0]] if len(열) == 2 else 0.0
    낸.append("    %-18s %s%s" % ("갈래", "   ".join("%s 금액(비중)" % _해말(k) for k in 열), "   전체 증감 가운데 몫" if 늘 else ""))
    for n in 이름들:
        낸.append("    %-18s %s%s" % (n, "   ".join("%s(%.1f%%)" % (format(수(실[n][k]), ",.0f"), 100 * 수(실[n][k]) / 합[k]) if 합[k] else format(수(실[n][k]), ",.0f") for k in 열),
                                      "   %+.1f%%" % (100 * (수(실[n][열[-1]]) - 수(실[n][열[0]])) / 늘) if 늘 else ""))
    return 낸


def _표매출구분(맥, q):
    try:
        from 엔진 import 매출 as M                           # noqa: PLC0415
        원천번호 = {s + 1: M.매출구분[s][0] for s in range(len(M.매출구분))}
    except Exception:                                        # noqa: BLE001
        원천번호 = {1: 86, 2: 87, 3: 88, 4: 89, 5: 90, 6: 91}
    원천 = 맥.가정.get("원천") or {}
    구분 = [x for x in ((맥.가정.get("구조") or {}).get("매출구분") or []) if isinstance(x, dict) and x.get("번호") and not x.get("상위")]
    갈 = _보정().공시갈래(맥.가정, 맥.회차)
    if len(갈["이름"]) > len(구분):                          # 모델이 공시보다 적게 나눴으면 공시 갈래로 보인다(모델 한 줄 100% 를 공시라고 부르지 않는다)
        return _공시갈래표(맥, 갈, len(구분))
    무 = re.compile(r"^(FY\d{4}A?|\d{1,2}M\d{2}A?)$")
    줄 = []
    for x in 구분:
        행 = 원천.get("%d" % 원천번호.get(int(x["번호"]), 0)) or {}
        줄.append((int(x["번호"]), "%s" % (x.get("이름") or "구분 %s" % x["번호"]), {k: 수(v) for k, v in 행.items() if 무.match("%s" % k)} if isinstance(행, dict) else {}))
    열 = []
    for _, _, v in 줄:
        열 += [k for k in v if k not in 열]
    열 = 열[-3:]
    if not 줄 or not 열:
        return ["  아래 표: 공시 매출 구분 금액이 아직 가정에 없습니다(매출 구분이 정해진 뒤 찍힙니다)"]
    단 = (맥.가정.get("메타") or {}).get("금액단위") or ""
    낸 = ["  아래 표: 공시에 나온 매출 구분과 비중(금액 단위 %s)" % 단 if 단 else "  아래 표: 공시에 나온 매출 구분과 비중",
          "    %-4s %-18s %s" % ("번호", "구분", "   ".join("%s 금액(비중)" % _해말(k) for k in 열))]
    합 = {k: sum(v.get(k) or 0.0 for _, _, v in 줄 if v.get(k) is not None) for k in 열}
    for n, 이름, v in 줄:
        칸 = []
        for k in 열:
            a = v.get(k)
            칸.append("자료 없음" if a is None else "%s(%.1f%%)" % (format(a, ",.0f"), a / 합[k] * 100) if 합[k] else format(a, ",.0f"))
        낸.append("    %-4s %-18s %s" % (n, 이름, "   ".join(칸)))
    return 낸


def _표다섯구간(맥, q):
    카 = next((c for c in 맥.표["카드"] if c["번호"] == "Q2-보정"), None)
    if 카 is None:
        return ["  아래 표: 규칙표에 매출 성장 카드가 없어 다섯 구간을 찍지 못했습니다"]
    부 = _보정().기준부류(맥.가정, 맥.회차, 맥.표)
    띠 = 카["문턱"].get("띠분위") or {}
    값들 = 부.get("q") or {}
    낸 = ["  아래 표: 비슷한 크기 회사들이 실제로 보인 5년 매출 성장(연 평균) 다섯 구간",
          "    비교 집단: %s%s" % (부.get("이름") or "없음", " · 회사 %s곳" % 부["관측수"] if 부.get("관측수") else "")]
    for c in q.get("선택지") or []:
        k = 띠.get(c.get("값"))
        if not k:
            continue
        v = 수(값들.get(k))
        낸.append("    %s %-10s %s" % (c.get("표"), c.get("글"), "자료 없음" if v is None else "연 %+.1f%%" % (v * 100)))
    return 낸


def _표지난실적(맥, q):
    import 정상화 as _정                                     # noqa: PLC0415
    해들 = [x for x in (_정.관측시계열(맥.가정, 맥.가정경로).get("해") or []) if isinstance(x, dict) and x.get("해")]
    해들 = 해들[-10:]
    if not 해들:
        return ["  아래 표: 지난 실적이 아직 없습니다"]
    낸 = ["  아래 표: 지난 실적(자동 판단 규칙이 오르내림을 볼 때 쓰는 같은 실적)",
          "    %-6s %-14s %s" % ("해", "매출 증감", "영업이익률")]
    앞 = None
    for x in 해들:
        m, o = 수(x.get("매출")), 수(x.get("영업이익률"))
        증 = "-" if not (m and 앞) else "%+.1f%%" % ((m / 앞 - 1) * 100)
        낸.append("    %-6s %-14s %s" % (x["해"], 증, "자료 없음" if o is None else "%.1f%%" % (o * 100)))
        앞 = m
    return 낸


def _짧게(v):
    if isinstance(v, float):
        return "%.6g" % v
    t = json.dumps(v, ensure_ascii=False, default=str)
    return t if len(t) <= 60 else t[:57] + "..."


def main(argv=None):
    ap = argparse.ArgumentParser(allow_abbrev=False, description="판단 모형 규칙 카드")
    ap.add_argument("가정")
    ap.add_argument("--적용", action="store_true", help="덮어쓰기 · 사람 값이 없는 칸만 가정에 쓰고 장부를 쓴다")
    ap.add_argument("--대사", action="store_true", help="공개 문구 숫자와 엔진 · 가정 값을 맞댄다")
    ap.add_argument("--낼", default=None, help="보기 · 적용 결과 줄을 이 파일에도 쓴다. --멈춤문항 과 함께면 확인 질문 안내(사용자 글 줄만)를 이 파일에 쓴다")
    ap.add_argument("--모드", default=None, choices=["회계사", "투자자"], help="장부에 적는 모드. 안 주면 가정 `메타.모드`(없으면 회계사). 메타와 다르면 입력 오류")
    ap.add_argument("--장부만", action="store_true", help="가정은 쓰지 않고 장부만 지금 가정 · 재료로 다시 잰다(적용전은 앞 장부에서 잇는다)")
    ap.add_argument("--정한것", action="store_true", help="「ADDER 가 정한 것」 표(장부 줄마다 누가 정했나 · 값 영향)를 찍는다. 쓰지 않는다")
    ap.add_argument("--멈춤문항", action="store_true", help="투자자 모드 멈춤 통지의 네 질문(쉬운 말 질문문 · 답 꼴 · 무응답 기본)을 찍는다")
    ap.add_argument("--배포지문", default=None, help="배포 지문 파일을 명시로 준다(개발 · 회귀 전용. 안 주면 플러그인 뿌리 환경변수 · 스크립트 자리 · 평가 폴더 사본 원본 · 설치 기록 차례로 찾는다)")
    ap.add_argument("--지문", action="store_true", help="지금 규칙표 판 · 해시와 배포 지문을 찍는다(개발용)")
    a = ap.parse_args(argv)
    명시받기(a.배포지문)
    try:
        가정 = json.load(io.open(a.가정, encoding="utf-8"))
        표, 표해시 = 규칙표읽기()
    except (OSError, ValueError) as e:
        sys.stderr.write("가정 · 규칙표를 못 읽었다: %s\n" % e)
        return 입력오류
    try:
        모드 = 모드읽기(가정)
    except ValueError as e:
        sys.stderr.write("%s\n" % e)
        return 입력오류
    if a.모드 and a.모드 != 모드:
        sys.stderr.write("--모드 %s 가 가정 메타.모드(%s)와 다르다. 모드는 가정 `메타.모드` 에 적는다\n" % (a.모드, 모드))
        return 입력오류
    맥 = 맥락(가정, a.가정, 표, 표해시)
    if not (a.멈춤문항 or a.정한것):                        # 1.3.1. 첫 줄에 모드(사용자 글을 찍는 두 일은 뺀다)
        print("모드 %s%s" % (모드, "" if ((가정.get("메타") or {}).get("모드")) not in (None, "") else "(메타.모드 비어 있음 · 기본)"))
    if a.멈춤문항:
        멈춤문항찍기(표, 모드, 맥, a.낼)
        return 통과
    if a.정한것:
        요 = 정한것요약(가정, a.가정)
        if 요 is None:
            sys.stderr.write("이 가정의 판단모형 장부가 없다(--적용 을 먼저 돌린다)\n")
            return 입력오류
        정한것찍기(요)
        return 통과
    if a.지문:
        됨, 까닭 = 규칙표배포확인(표, 표해시, 맥.회차)
        print("규칙표 판 %s · 해시 %s · 배포 지문 %s(%s)" % (표["판"], 표해시, "같음" if 됨 else "다름", 까닭))
        return 통과 if 됨 else 발견
    if a.대사:
        어긋, 못 = 대사(맥, 장부읽기(맥.회차))
        for x in 못:
            print("못 맞댐 %s" % x)
        for x in 어긋:
            print("어긋남 %s" % x)
        print("대사 어긋남 %d · 못 맞댐 %d" % (len(어긋), len(못)))
        return 발견 if 어긋 else 통과
    if a.장부만:
        if a.적용:
            sys.stderr.write("--장부만 과 --적용 은 함께 쓰지 않는다\n")
            return 입력오류
        옛장부 = 장부읽기(맥.회차)
        if not 옛장부 or 옛장부.get("가정") != os.path.basename(a.가정):
            print("장부만: 이 가정의 판단모형 장부가 없어 다시 재지 않았다(--적용 이 장부를 쓴다)")
            return 통과
        줄들 = 돌리기(맥)
        적용전짓기(맥.가정, 줄들, 옛장부)
        p = 장부쓰기(맥, 줄들, 모드)
        print("장부만: 가정은 쓰지 않고 장부를 지금 가정 · 재료로 다시 쟀다 · 장부 %s" % p)
    elif a.적용:
        원 = copy.deepcopy(가정)
        옛장부 = 장부읽기(맥.회차)
        줄들, 쓴 = 적용하기(맥)
        적용전짓기(원, 줄들, 옛장부 if (옛장부 or {}).get("가정") == os.path.basename(a.가정) else None)
        import 온톨로지_하네스 as _온                            # noqa: PLC0415
        _온.연장대조갱신(맥.가정, _엔진모듈())                    # 249 · 250 은 컴파일 때 값이다. 규칙이 가정을 바꾼 뒤 최종 값으로
        if not 같은가(원, 맥.가정):
            임시 = a.가정 + ".쓰는중"
            io.open(임시, "w", encoding="utf-8").write(json.dumps(맥.가정, ensure_ascii=False, indent=1))
            os.replace(임시, a.가정)
        p = 장부쓰기(맥, 줄들, 모드)
        보정전남기기(맥, 원, 줄들)
        print("적용: 가정 칸 %d개를 썼다 · 장부 %s · 보정 전 값 %s" % (쓴, p, 보정전곳))
    else:
        줄들 = 돌리기(맥)
    표찍기(줄들)
    if a.낼:
        io.open(a.낼, "w", encoding="utf-8").write(json.dumps(줄들, ensure_ascii=False, indent=1, default=str))
    return 통과


if __name__ == "__main__":
    sys.exit(main())
