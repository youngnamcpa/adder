# -*- coding: utf-8 -*-
"""발동장부. 갈래 서브에이전트가 실제로 발동해 끝났는지를 하네스 훅이 적고, 관문이 그 장부를 읽는다.

얼굴 넷.
  훅    플러그인 훅(`hooks/hooks.json`)이 부른다. 표준입력의 훅 JSON 을 읽어 평가 폴더 `_raw/_발동장부.jsonl` 에 한 줄 덧붙인다.
        막는 것은 넷이다. 본선이 갈래 산출을 Write · Edit · 셸로 쓰거나 누구든 장부를 손으로 쓰는 호출(세탁 막기 · 키트 도구와 읽기만 지나감),
        지난 평가의 기록(공용 캐시의 평가 서랍)을 여는 호출, 같은 갈래가 아직 도는데 다시 부르기와 멈춘 뒤 상한을 넘긴 다시 부르기,
        갈래 셸에서 오지 않는 입력을 기다리는 명령. 평가 폴더(`.claude/갈래/` 와 `스크립트/조사관문.py` 가 함께 있는 곳) 밖이면 아무것도 하지 않는다.
  점검  조사관문 · 레터게이트가 부른다. 관문 갈래마다 서브에이전트 발동 기록과 끝난 기록이 있는지 본다.
  요약  레터가 부록에 싣는 갈래별 발동 표.
  훅표지  준비점검(설정 「훅표지도구」)을 부르는 Bash 호출의 PreToolUse 에서 훅이 `~/.dcf캐시/발동장부/훅표지/<세션>.json` 에
        시각을 적는다. 준비점검 ⑱ 이 자기 실행 직전에 적힌 표지가 있는지 본다(`훅켜짐`).

    python -X utf8 스크립트/발동장부.py 훅 < 훅입력.json
    python -X utf8 스크립트/발동장부.py 점검 --조사폴더 _raw [--옛회차 사유]
    python -X utf8 스크립트/발동장부.py 보기 --조사폴더 _raw
    python -X utf8 스크립트/발동장부.py 기다리기 --조사폴더 _raw [--뒤 <앞 호출이 찍은 시각>] [--갈래 B1,C1]     셸 시간 제한 600000

  기다리기  어느 갈래든 끝나면 바로 돌아온다. 한 번에 설정 「기다리기.최대_분」(9)까지다. 끊긴 갈래(대화 기록과 산출이 「끊김_분」 동안 안 바뀜)나
        벽시계 상한(「벽시계_분」)을 넘긴 갈래가 보이면 종료 1 로 바로 돌아오고 멈출 번호를 찍는다. 읽기만 한다.

장부의 사건.
  개설  장부 첫 줄. 장부번호 · 폴더 · 키트판
  발동  PreToolUse(Agent · Task). 도구호출 번호, 종류, 설명, 프롬프트 해시, 갈래표식
  반환  PostToolUse(Agent · Task). 에이전트 번호, 상태, 도구 호출 수, 걸린 시간, 대화 기록 자리
  시작  SubagentStart.  종료  SubagentStop. 도구 호출 수, 첫 프롬프트 해시, 산출 지문(판단모형 J21 이 재료를 받는 근거)
        재개(SendMessage 로 같은 에이전트를 이어 쓴 판)도 시작 · 종료를 다시 적는다(종료에 재개: true)
  부름거부  훅이 막은 호출(세탁 막기 · 평가 서랍 · 새 껍데기를 옛 폴더에서 부름 · 도는 갈래를 멈추지 않고 다시 부름 · 입력을 기다리는 명령)
  멈춤시도 · 멈춤  본선이 TaskStop 으로 갈래를 멈추려 한 때와 멈춘 때. 멈춘 갈래에는 SubagentStop 이 오지 않아 이 줄이 끝을 대신한다
명령 글은 적지 않는다(인증값이 섞일 수 있다).

갈래표식은 갈래 지시서(`.claude/갈래/*.md`) 첫 줄의 `<!-- 갈래표식: B1 -->` 이다. 문턱은 `발동장부설정.json` 이다.
플러그인 껍데기(`adder:collect-company` 따위. 설정 「껍데기」)로 부른 갈래는 껍데기 이름이 표식을 정한다.
훅은 플러그인 것이라 플러그인을 올리는 순간 옛 평가 폴더에도 새 코드로 돈다. 새 거부 규칙과 새 관문 갈래(B2 · C2)는 폴더 판과 장부 첫 줄의 판이
모두 설정 「새규약판」 이상일 때만 선다(`새규약`). 하던 회차의 규칙은 중간에 바뀌지 않는다.
"""
from __future__ import annotations

import argparse
import datetime as dt
import fnmatch
import glob
import hashlib
import io
import json
import os
import re
import sys
import tempfile
import time
import unicodedata
import uuid

여기 = os.path.dirname(os.path.abspath(__file__))


설정곳 = os.path.join(여기, "발동장부설정.json")


표식꼴 = re.compile(r"갈래표식\s*[:：]\s*([A-Z][A-Z0-9]{0,3})")


경로꼴 = re.compile(r"(?:[A-Za-z]:[\\/]|/)[^\s`'\"<>|*?(){}\[\],]+")
키트도구명령 = re.compile(r"^\s*(?:[A-Za-z_]\w*=\S*\s+)*(?:\S*[/\\])?(?:python3?|py)(?:\.exe)?(?:\s+-[A-Za-z]+(?:\s+utf8)?)*\s+"
                        r"\"?(?:\S*[/\\])?스크립트[/\\][\w가-힣βΒ\-]+\.py\"?(?:\s|$)")

에이전트도구 = ("Agent", "Task")
쓰기도구 = ("Write", "Edit", "MultiEdit", "NotebookEdit")
장부낱말 = "_발동장부"


def 설정읽기(경로: str | None = None) -> dict:
    with io.open(경로 or 설정곳, encoding="utf-8") as f:
        return json.load(f)


def _지금() -> float:
    return time.time()


def _iso(t) -> str:
    try:
        return dt.datetime.fromtimestamp(float(t)).astimezone().isoformat(timespec="seconds")
    except (TypeError, ValueError, OSError):
        return "-"


def _해시(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8", "surrogatepass")).hexdigest()


def 표식들(글: str) -> list[str]:
    본 = []
    for m in 표식꼴.finditer(글 or ""):
        if m.group(1) not in 본:
            본.append(m.group(1))
    return 본


def _판(s) -> tuple:
    return tuple(int(x) for x in re.findall(r"\d+", str(s or ""))[:3]) or (0,)


# ── 껍데기와 판 ─────────────────────────────────────────────────

껍데기머리 = "adder:"


묶음꼴 = re.compile(r"(?<![A-Za-z0-9])G[1-9](?![0-9])")


def 껍데기표식(종류, 설정: dict) -> str | None:
    """플러그인 껍데기 이름(`adder:collect-company`)이면 그 갈래표식, 아니면 None."""
    s = str(종류 or "")
    return (설정.get("껍데기") or {}).get(s[len(껍데기머리):]) if s.startswith(껍데기머리) else None


def _새판(판, 설정: dict) -> bool:
    return bool(판) and _판(판) >= _판(설정.get("새규약판"))


def 새규약(폴더: str, 설정: dict) -> bool:
    """이 회차에 1.4 의 새 거부 규칙이 서는가. 폴더 판이 새 판이고, 장부가 이미 있으면 그 첫 줄(회차를 시작한 판)도 새 판이어야 한다."""
    p = 장부곳(폴더, 설정)
    return _새판(_키트판(폴더), 설정) and (not os.path.isfile(p) or _새판(_첫줄(p).get("키트판"), 설정))


def 관문갈래들(줄들: list[dict] | None, 설정: dict) -> list[str]:
    """관문이 발동을 요구하는 갈래. 새 판으로 시작한 회차에만 「새관문갈래」(B2 · C2)를 더한다. P(공시 카드)는 레터 몫이라 엔진이 읽지 않아 관문에 두지 않는다. 옛 장부는 옛 잣대다."""
    본 = list(설정.get("관문갈래") or [])
    if 줄들 and _새판(줄들[0].get("키트판"), 설정):
        본 += [g for g in 설정.get("새관문갈래") or [] if g not in 본]
    return 본


def _묶음(표: list, 설명: str, 프롬프트: str) -> str:
    """원고 갈래(표식 L)는 여덟이 한 표식으로 함께 돈다. 설명(없으면 프롬프트)의 묶음 이름 G1~G8 로 가른다."""
    if 표 != ["L"]:
        return ""
    m = 묶음꼴.search(설명 or "") or 묶음꼴.search(프롬프트 or "")
    return m.group(0) if m else ""


def _대화기록곳(본기록, 에이전트) -> str | None:
    """본선 대화 기록 경로에서 갈래 대화 기록의 자리. `<세션>.jsonl` 곁의 `<세션>/subagents/agent-<번호>.jsonl` 이다."""
    if not 본기록 or not 에이전트:
        return None
    return os.path.join(os.path.splitext(os.path.expanduser(str(본기록)))[0], "subagents", "agent-%s.jsonl" % _아이디(에이전트))


# ── 평가 폴더 찾기 ──────────────────────────────────────────────

def _키트원본인가(p: str) -> bool:
    """플러그인 설치 폴더나 저장소의 키트 원본이면 평가 폴더가 아니다."""
    뿌리 = os.environ.get("CLAUDE_PLUGIN_ROOT")
    if 뿌리:
        r = os.path.realpath(뿌리)
        if os.path.realpath(p) == r or os.path.realpath(p).startswith(r + os.sep):
            return True
    return os.path.isfile(os.path.join(os.path.dirname(p), ".claude-plugin", "plugin.json"))


def 평가폴더(시작: str | None, 깊이: int = 6) -> str | None:
    if not 시작:
        return None
    p = os.path.abspath(os.path.expanduser(시작))
    for _ in range(깊이):
        if (os.path.isdir(os.path.join(p, ".claude", "갈래"))
                and os.path.isfile(os.path.join(p, "스크립트", "조사관문.py"))):
            return None if _키트원본인가(p) else p
        q = os.path.dirname(p)
        if q == p:
            break
        p = q
    return None


def _글속폴더(글: str) -> str | None:
    본 = set()
    for m in 경로꼴.finditer(글 or ""):
        후 = m.group(0).rstrip(".:;")
        if 후 in 본:
            continue
        본.add(후)
        if len(본) > 40:
            break
        f = 평가폴더(후)
        if f:
            return f
    return None


def _가리킴곳(세션: str) -> str:
    return os.path.join(tempfile.gettempdir(), "adder_발동장부", re.sub(r"[^\w\-]", "_", 세션 or "세션없음") + ".json")


def _가리킴읽기(세션: str) -> list[str]:
    try:
        with io.open(_가리킴곳(세션), encoding="utf-8") as f:
            return [p for p in json.load(f).get("폴더", []) if os.path.isdir(p)]
    except (OSError, ValueError, AttributeError):
        return []


def _가리킴쓰기(세션: str, 폴더: str) -> None:
    목록 = _가리킴읽기(세션)
    if 폴더 in 목록:
        return
    p = _가리킴곳(세션)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with io.open(p, "w", encoding="utf-8") as f:
        json.dump({"폴더": 목록 + [폴더]}, f, ensure_ascii=False)


# ── 훅 표지 (준비점검 ⑱ 이 훅이 켜졌는지 보는 근거) ─────────────────

설치안내 = ("ADDER 플러그인 훅이 꺼져 있습니다. 클로드코드에서 `/plugin marketplace add youngnamcpa/adder` 와 "
        "`/plugin install adder@adder` 로 플러그인을 설치하고(설치했으면 `/plugin` 에서 adder 를 켜고, 옛 판이면 `/plugin marketplace update adder`) 클로드코드를 다시 연 뒤 "
        "`python -X utf8 스크립트/준비점검.py` 부터 다시 돌립니다. 갈래 발동 장부는 이 훅만 적습니다")


def 표지곳() -> str:
    return os.path.join(사본뿌리(), "훅표지")


def 표지이름(세션: str) -> str:
    return re.sub(r"[^\w\-]", "_", 세션 or "세션없음") + ".json"


def 표지쓰기(세션: str, 지금: float) -> None:
    os.makedirs(표지곳(), exist_ok=True)
    p = os.path.join(표지곳(), 표지이름(세션))
    with io.open(p, "w", encoding="utf-8") as f:
        json.dump({"시각": round(지금, 3), "때": _iso(지금), "세션": 세션,
                   "플러그인": os.environ.get("CLAUDE_PLUGIN_ROOT") or ""}, f, ensure_ascii=False)


def 훅켜짐(시작: float, 창_초: float, 세션: str, 곳: str | None = None) -> tuple[bool, str]:
    """(켜짐, 말). 이 세션(`세션` — 훅 입력의 session_id 와 같은 값)의 표지가 `시작`(준비점검 프로세스가 뜬 시각) 전 `창_초` 안에 있으면 켜짐.
    훅은 PreToolUse 에서 명령보다 먼저 돌므로 켜져 있으면 표지가 늘 그 창 안에 있다. 옛 표지와 다른 세션의 표지는 세지 않는다."""
    곳 = 곳 or 표지곳()
    최근 = None
    for p in [os.path.join(곳, 표지이름(세션))]:
        try:
            with io.open(p, encoding="utf-8") as f:
                d = json.load(f)
            t = float(d.get("시각"))
            if str(d.get("세션") or "") != 세션:
                continue
        except (OSError, ValueError, TypeError, AttributeError):
            continue
        if -2 <= 시작 - t <= 창_초 and (최근 is None or t > 최근):
            최근 = t
    if 최근 is not None:
        return True, "켜짐(이 점검 직전에 훅이 표지를 적었다)"
    return False, ("꺼짐(이 세션에서 이 점검을 부를 때 훅이 표지를 적지 않았다. 클로드가 Bash 도구로 부른 실행만 확인된다. "
                   "대화창 `!` 나 다른 셸로 돌렸으면 `/준비점검` 으로 다시 돌린다)")


# ── 장부 쓰기 · 읽기 ────────────────────────────────────────────

def 장부곳(폴더: str, 설정: dict) -> str:
    return os.path.join(폴더, "_raw", 설정.get("장부이름", "_발동장부.jsonl"))


def 사본뿌리() -> str:
    return os.environ.get("DCF_LEDGER_MIRROR") or os.path.join(os.path.expanduser("~"), ".dcf캐시", "발동장부")


def _폴더키(폴더: str) -> str:
    return os.path.normcase(os.path.realpath(폴더))


class _잠금:
    """파일 하나로 잡는 잠금(윈도우 · 맥 같은 꼴). 5초 안에 못 잡으면 잠금 없이 간다."""

    def __init__(self, p):
        self.p, self.fd = p, None

    def __enter__(self):
        끝 = time.time() + 5
        while True:
            try:
                self.fd = os.open(self.p, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                return self
            except FileExistsError:
                try:
                    if time.time() - os.path.getmtime(self.p) > 15:
                        os.remove(self.p)
                        continue
                except OSError:
                    pass
                if time.time() > 끝:
                    return self
                time.sleep(0.02)

    def __exit__(self, *a):
        if self.fd is not None:
            os.close(self.fd)
            try:
                os.remove(self.p)
            except OSError:
                pass


def _첫줄(p: str) -> dict:
    try:
        with io.open(p, encoding="utf-8", errors="replace") as f:
            d = json.loads(f.readline())
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def 덧붙이기(폴더: str, 줄: dict, 설정: dict) -> None:
    p = 장부곳(폴더, 설정)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with _잠금(os.path.join(os.path.dirname(p), "." + 장부낱말 + ".잠금")):
        글 = ""
        if not (os.path.isfile(p) and os.path.getsize(p)):
            글 = json.dumps({"시각": round(_지금(), 3), "때": _iso(_지금()), "사건": "개설", "장부번호": uuid.uuid4().hex,
                            "폴더": _폴더키(폴더), "키트판": _키트판(폴더)}, ensure_ascii=False) + "\n"
        with io.open(p, "a", encoding="utf-8") as f:
            f.write(글 + json.dumps(줄, ensure_ascii=False) + "\n")


def 장부읽기(조사폴더: str, 설정: dict) -> list[dict] | None:
    p = os.path.join(조사폴더, 설정.get("장부이름", "_발동장부.jsonl"))
    if not os.path.isfile(p):
        return None
    줄들 = []
    with io.open(p, encoding="utf-8", errors="replace") as f:
        for s in f:
            try:
                d = json.loads(s)
            except ValueError:
                d = {"사건": "깨짐", "글": s[:80]}
            if isinstance(d, dict):
                줄들.append(d)
    return 줄들


# ── 지문 ────────────────────────────────────────────────────────

def 지문(p: str) -> str | None:
    """JSON 이면 키 차례를 고른 내용의 해시(들여쓰기가 달라도 같은 내용이면 같다), 아니면 바이트 해시."""
    try:
        with io.open(p, "rb") as f:
            b = f.read()
    except OSError:
        return None
    try:
        return _해시(json.dumps(json.loads(b.decode("utf-8-sig")), ensure_ascii=False, sort_keys=True))
    except ValueError:
        return hashlib.sha256(b).hexdigest()


def _에이전트표식(줄들: list[dict], 에이전트) -> set:
    """장부에서 그 에이전트가 맡은 갈래표식. 발동 줄(반환으로 이은 에이전트 번호)과 종료 줄의 표식."""
    a = _아이디(에이전트)
    if not a:
        return set()
    본 = set()
    for q in 발동목록(줄들):
        if q["에이전트"] == a:
            본 |= set(q["표식"])
    for x in 줄들:
        if x.get("사건") in ("시작", "종료") and _아이디(x.get("에이전트")) == a:
            본 |= set(x.get("표식") or [])
    return 본


def _산출지문(폴더: str, 갈래들: list[str], 설정: dict) -> dict:
    본 = {}
    raw = os.path.join(폴더, "_raw")
    for g in 갈래들:
        for 이름 in list(설정.get("산출", {}).get(g, [])) + ([설정["보존본"][g]] if g in 설정.get("보존본", {}) else []):
            p = os.path.join(raw, 이름)
            if os.path.isfile(p):
                본[이름] = {"고친시각": os.path.getmtime(p), "크기": os.path.getsize(p), "지문": 지문(p)}
        # 덧지문: 이름이 표본마다 갈리는 갈래 산출(C2 `peers/βU_*.json`). 종료 지문을 남긴다. 소유 · 쓰기 막음은 `_주인` · `_겨눈산출` 이 무늬로 본다(변경 감시에는 넣지 않는다)
        for 무늬 in 설정.get("덧지문", {}).get(g, []):
            for p in sorted(glob.glob(os.path.join(raw, 무늬))):
                if os.path.isfile(p):
                    본[os.path.relpath(p, raw).replace(os.sep, "/")] = {"고친시각": os.path.getmtime(p), "크기": os.path.getsize(p), "지문": 지문(p)}
    return 본


def _키트판(폴더: str):
    try:
        with io.open(os.path.join(폴더, "버전.json"), encoding="utf-8") as f:
            return json.load(f).get("ADDER")
    except (OSError, ValueError):
        return None


# ── 서브에이전트 대화 셈 ─────────────────────────────────────────

def _글(c) -> str:
    if isinstance(c, str):
        return c
    if isinstance(c, list):
        return "\n".join(str(b.get("text") or "") for b in c if isinstance(b, dict) and b.get("type") == "text")
    return ""


def 대화셈(경로: str) -> dict:
    """서브에이전트 대화 기록의 도구 호출 수와 첫 프롬프트(해시 · 표식)."""
    본 = {"도구호출": 0, "첫프롬프트해시": None, "표식": []}
    try:
        f = io.open(os.path.expanduser(경로), encoding="utf-8", errors="replace")
    except (OSError, TypeError):
        본["읽기실패"] = True
        return 본
    with f:
        for s in f:
            try:
                d = json.loads(s)
            except ValueError:
                continue
            c = (d.get("message") or {}).get("content")
            if 본["첫프롬프트해시"] is None and d.get("type") == "user":
                t = _글(c)
                if t:
                    본["첫프롬프트해시"] = _해시(t)
                    본["표식"] = 표식들(t)
            if isinstance(c, list):
                본["도구호출"] += sum(1 for b in c if isinstance(b, dict) and b.get("type") == "tool_use" and b.get("name") != "SubagentHandback")
    return 본


def _자모(s) -> str:
    return unicodedata.normalize("NFC", str(s or ""))          # 맥은 한글 파일 이름을 자모로 풀어 주기도 한다


# ── 훅 ──────────────────────────────────────────────────────────

def _대상경로(inp: dict, 폴더: str) -> str:
    fp = str(inp.get("file_path") or inp.get("notebook_path") or "")
    if not fp:
        return ""
    return os.path.normpath(fp if os.path.isabs(fp) else os.path.join(폴더, fp))


def _거부(이유: str) -> dict:
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": 이유}}


# 세탁 막기: 본선은 갈래 산출을 손으로 쓰지 않고, 누구도 발동 장부를 손으로 쓰지 않는다. 키트 도구와 읽기만 하는 셸은 지나간다
def _감시이름(설정: dict) -> list[str]:
    return [n for 목록 in 설정.get("산출", {}).values() for n in 목록] + list(설정.get("보존본", {}).values())


def _덧무늬(설정: dict) -> list[str]:
    return [무.replace("\\", "/") for g, 목록 in (설정.get("덧지문") or {}).items()
            if not g.startswith("_") and isinstance(목록, list) for 무 in 목록]


def _덧맞음(설정: dict, 이름: str) -> bool:
    """이름(_raw 기준)이 덧지문 무늬(C2 `peers/βU_*.json`)에 맞는가. `*` 는 폴더 경계를 넘지 않는다."""
    n = 이름.replace("\\", "/").lower()
    return any(os.path.dirname(n) == os.path.dirname(무).lower() and fnmatch.fnmatchcase(os.path.basename(n), os.path.basename(무).lower())
               for 무 in _덧무늬(설정))


def _명령속덧이름(설정: dict, 명령: str) -> list[str]:
    본 = []
    for 무 in _덧무늬(설정):
        for 낱 in re.findall(r"[^\s'\"<>|;&=()]+", 명령):
            b = os.path.basename(낱.replace("\\", "/"))
            if fnmatch.fnmatchcase(b.lower(), os.path.basename(무).lower()) and b not in 본:
                본.append(b)
    return 본


def _겨눈산출(설정: dict, 경로: str, 폴더: str) -> list[str]:
    raw = os.path.join(폴더, "_raw")
    본 = [n for n in _감시이름(설정) if os.path.normcase(os.path.normpath(os.path.join(raw, n))).lower() == os.path.normcase(경로).lower()]
    상대 = os.path.relpath(os.path.normpath(경로), os.path.normpath(raw)).replace(os.sep, "/")
    if not 상대.startswith("..") and _덧맞음(설정, 상대) and 상대 not in 본:
        본.append(상대)
    return 본


def _장부글(명령: str) -> bool:
    return 장부낱말 in 명령


_변수 = r"\$\w+|\$\{\w+\}"
_셸글 = re.compile(r"'[^']*'|\"(?:\\[^$`]|%s|[^\"\\$`])*\"" % _변수)                  # 명령 치환이 없는 따옴표 글


def _읽기만(설정: dict, 명령: str, 폴더: str) -> bool:
    """셸 명령의 마디가 모두 키트 도구거나 읽기인가. 하나라도 확신할 수 없으면 거짓(막음)이다. 판정 중 예외도 거짓이다.
    돌리기(>. /dev/null 은 됨) · 히어독 · 명령 치환 · 뒤로 돌리기(&) · 괄호 · 주석 · 파이썬 코드는 읽기로 보지 않는다. cd 는 평가 폴더로만 받는다."""
    글들 = []

    def 빼기(m):
        글 = m.group(0)
        변수 = 글[0] == '"' and "$" in 글
        글들.append(글[1:-1] if 글[0] == "'" else re.sub(r'\\(["\\\n])', lambda k: k.group(1).strip("\n"), 글[1:-1]))
        if re.fullmatch(r"(?:[\w./-]|%s)+" % _변수 if 변수 else r"[\w./-]+", 글들[-1]):
            return 글들[-1]
        return "$_" * 변수 + "\0%d\0" % (len(글들) - 1)

    try:
        밖 = re.sub(r":\$PATH\b", "", _셸글.sub(빼기, 명령))
        밖 = re.sub(r"2>&1(?![^\s;|])|[12]?>\s*/dev/null(?![^\s;|])", " ", 밖)
        if not _장부글(명령):
            밖 = re.sub(_변수 + r"|\{[\w.,/-]+\}", "\1", 밖)
        if re.search("[\0\1\r]", 명령) or re.search(r"[<>$`\\\"'(){}!#]|(?<!&)&(?!&)|&&&", 밖):
            return False
        for 마디 in re.split(r"&&|\|\|?|;|\n", 밖):
            낱 = [re.sub("\0(\\d+)\0", lambda m: 글들[int(m.group(1))], t) for t in 마디.split()]
            if not 낱:
                continue
            머리, 뒤, 키트 = 낱[0], 낱[1:], 키트도구명령.match(마디)
            if 키트 and "\0" not in 키트.group(0):              # 따옴표 글(-c 의 코드)이 스크립트 경로 앞에 섞이면 키트 도구가 아니다
                됨 = not _장부글(" ".join(낱))
            elif "\1" in 마디:
                됨 = False
            elif 머리 == "cd":
                됨 = len(뒤) == 1 and os.path.realpath(os.path.join(폴더, 뒤[0])) == os.path.realpath(폴더)
            elif 머리 == "export":
                됨 = all(re.fullmatch(r"\w+=[\w./:-]*", t) for t in 뒤)
            elif 머리 == "sed":
                됨 = 뒤[0] == "-n" and re.fullmatch(r"(?:\d+(?:,(?:\d+|\$))?p;?)+", 뒤[1]) and not any(t[0] == "-" for t in 뒤[2:])
            elif 머리 in ("sort", "uniq"):
                됨 = all(re.fullmatch(r"-[a-np-zA-Z0-9,]+", t) for t in 뒤)
            else:
                됨 = 머리 in 설정["셸읽기"]["읽기명령"] and not any(t.startswith(o) for t in 뒤 for o in 설정["셸읽기"]["막는옵션"].get(머리, []))
            if not 됨:
                return False
        return True
    except Exception:                                        # noqa: BLE001  확신할 수 없으면 막는다
        return False


def _미리판정(설정: dict, 이름: str, inp: dict, 폴더: str, 에이전트) -> str | None:
    """PreToolUse 의 Write · Edit · Bash. 막을 까닭(막지 않으면 None)."""
    if 이름 in 쓰기도구:
        경로 = _대상경로(inp, 폴더)
        글 = " ".join(str(inp.get(k) or "") for k in ("content", "new_string"))
        if 경로 and 장부낱말 in os.path.basename(경로) or 장부낱말 in 글:
            return "발동 장부는 하네스 훅만 씁니다. 손으로 쓰거나 고치지 않고, 장부를 쓰는 코드도 만들지 않습니다"
        겨눔 = _겨눈산출(설정, 경로, 폴더) if 경로 and not 에이전트 else []
        if 겨눔:
            return ("갈래 산출(" + ", ".join(겨눔) + ")은 그 갈래 서브에이전트가 씁니다. 본선이 대신 쓰지 않습니다. "
                    "그 갈래의 껍데기(없으면 .claude/갈래/ 의 지시서를 프롬프트로)를 Agent 로 발동합니다")
        return None
    명령 = str(inp.get("command") or "")
    if _장부글(명령) and not _읽기만(설정, 명령, 폴더):
        return "발동 장부는 셸로 건드리지 않습니다. 읽기만 하는 명령은 됩니다. 보려면 python 스크립트/발동장부.py 보기 를 씁니다"
    if 에이전트:
        return None
    낮 = 명령.lower()                                         # 파일 시스템이 대소문자를 가리지 않는다
    이름들 = [n for n in _감시이름(설정) if os.path.basename(n).lower() in 낮] + _명령속덧이름(설정, 명령)
    if 이름들 and not _읽기만(설정, 명령, 폴더):
        return ("본선 셸 명령에 갈래 산출(" + ", ".join(이름들) + ") 이름이 보입니다. 본선은 갈래 산출을 셸로 쓰지 않습니다. "
                "읽기만 하는 셸 명령은 됩니다(>, 변수, 반복문, 파이썬 코드가 없는 것). 다루기는 키트 도구(python 스크립트/…py)로 합니다")
    return None


_따옴표글 = re.compile(r"'[^']*'|\"(?:\\.|[^\"\\])*\"")


_빈cat = re.compile(r"\s*cat(?:\s+-)?(?:\s*(?:\d?>{1,2}|&>)\s*[^\s<]+)*\s*")


_이어진줄 = re.compile(r"\|[ \t]*\\?\n\s*")                    # 앞 줄이 | 로 끝나면 다음 줄은 그 파이프의 뒤쪽이다


def 입력기다림(명령: str) -> bool:
    """오지 않는 입력을 기다리는 명령인가. 읽을 파일도 앞 파이프도 히어독도 없는 `cat`(`cat > /dev/null` 따위) 마디가 있으면 참.
    갈래의 셸에는 입력이 없어 시간 제한(기본 2분)까지 멈추고 함께 부른 명령도 멈춘다. 히어독 본문은 명령이 아니라 보지 않는다."""
    앞 = 명령.split("<<", 1)
    머리 = 앞[0] + ("<<" + 앞[1].split("\n", 1)[0] if len(앞) > 1 else "")
    for 줄 in re.split(r"&&|\|\||;|\n", _이어진줄.sub("| ", _따옴표글.sub("_", 머리))):
        if _빈cat.fullmatch(줄.split("|", 1)[0]):
            return True
    return False


def _평가서랍겨눔(이름: str, inp: dict, 폴더: str) -> bool:
    """읽기 · 쓰기 · 셸 명령이 공용 캐시의 평가 서랍(지난 평가의 가정과 값)을 겨누는가. 스크립트 안에 경로를 숨기면 못 잡는다."""
    import 쌓기잠금                                        # noqa: PLC0415
    서랍 = _자모(os.path.join(쌓기잠금.공용뿌리(), "평가")).replace("\\", "/").rstrip("/")
    if 이름 != "Bash":
        p = _대상경로(inp, 폴더)
        곳들 = {_자모(x).replace("\\", "/") for x in (p, os.path.realpath(p)) if p}
        뿌들 = {서랍, _자모(os.path.realpath(서랍)).replace("\\", "/")}
        return any((c + "/").lower().startswith(d.lower() + "/") or ".dcf캐시/평가/" in c + "/" for c in 곳들 for d in 뿌들)
    글 = re.sub(r"[\"'\\]", "", _자모(inp.get("command") or "").replace("\\", "/"))
    if re.search(r"(?:\.dcf캐시/평가|%s|DCF_(?:공용캐시|SHARED_CACHE)\}?/평가)(?!\w)" % re.escape(서랍), 글):
        return True
    return (".dcf캐시" in 글 or os.path.dirname(서랍) in 글) and bool(re.search(r"(?<![\w./])(?:\./)?평가/(?:KR|US|\*)|(?<![\w./])cd\s+(?:\./)?평가\b", 글))


평가서랍까닭 = ("지난 평가의 기록(공용 캐시의 평가 서랍)은 값을 잠그기 전에 열지 않습니다. 지난 값이 보이면 새 값이 그쪽으로 끌립니다. "
          "이번 회차의 공시와 조사로 값을 세웁니다")


def _마지막시작(줄들: list[dict], q: dict) -> float | None:
    """그 판의 에이전트가 마지막으로 시작한 때. 시작 줄이 없으면 배경 발동의 반환(번호를 받은 때). 시작한 적이 없으면 None."""
    때 = [x.get("시각", 0) for x in 줄들 if x.get("사건") == "시작" and q["에이전트"] and _아이디(x.get("에이전트")) == q["에이전트"]]
    if 때:
        return max(때)
    r = q.get("반환") or {}
    return r.get("시각") if r.get("에이전트") and r.get("상태") != "completed" else None


def 도는판(줄들: list[dict]) -> list[dict]:
    """시작했고 아직 끝나지도 멈추지도 않은 판. 시작 기록이 없는 부르기(하네스가 띄우지 못함)는 도는 판이 아니다."""
    return [dict(q, 마지막시작=t) for q in 발동목록(줄들) if q["끝"] is None for t in [_마지막시작(줄들, q)] if t is not None]


def 조용한분(폴더: str, 설정: dict, 줄들: list[dict], q: dict, 지금: float) -> float | None:
    """갈래의 대화 기록과 산출이 안 바뀐 지 몇 분인가. 대화 기록을 찾지 못하면 None(끊김을 말할 수 없다)."""
    기록 = next((x.get("대화기록") for x in reversed(줄들) if x.get("사건") in ("시작", "반환") and x.get("대화기록")
               and _아이디(x.get("에이전트")) == q["에이전트"]), None)
    try:
        때 = [os.path.getmtime(기록)]
    except (OSError, TypeError):
        return None
    for g in q["표식"]:
        for n in 설정.get("산출", {}).get(g, []):
            try:
                때.append(os.path.getmtime(os.path.join(폴더, "_raw", n)))
            except OSError:
                pass
    return max(0.0, (지금 - max(때 + [q.get("마지막시작") or 0])) / 60)


def _부르기판정(설정: dict, 폴더: str, 줄들: list[dict], 표: list, 묶음: str, 세션: str, 지금: float) -> str | None:
    """새 규약의 부르기 거부. 같은 갈래가 아직 돌면 멈춘 뒤에만, 멈추고 다시 부르기는 상한까지만 받는다."""
    if not 표 or (표 == ["L"] and not 묶음):
        return None

    def 같은(q):
        return bool(set(q["표식"]) & set(표)) and (q["발동"].get("묶음") or "") == 묶음
    이름 = ", ".join(표) + (" " + 묶음 if 묶음 else "")
    끊김 = float((설정.get("기다리기") or {}).get("끊김_분", 8))
    for q in 도는판(줄들):
        if not 같은(q):
            continue
        조용 = 조용한분(폴더, 설정, 줄들, q, 지금)
        if q["발동"].get("세션") != 세션 and (조용 is None or 조용 >= 끊김):
            continue                                        # 끊긴 옛 세션의 갈래다. 이 세션에서는 멈출 수도 없다
        시도 = any(x.get("사건") == "멈춤시도" and _아이디(x.get("에이전트")) == q["에이전트"] and x.get("시각", 0) >= q["마지막시작"] for x in 줄들)
        if 시도 and 조용 is not None and 조용 >= 끊김:
            continue                                        # 멈추려 했고 기록도 조용하다. 이미 죽은 갈래다
        return (f"{이름} 갈래({q['에이전트'][:10]})가 아직 돌고 있습니다. 둘이 한 산출을 함께 쓰지 않습니다. "
                f"기다리려면 python3 스크립트/발동장부.py 기다리기, 끊겼으면 TaskStop(task_id: {q['에이전트']})으로 멈춘 뒤 다시 부릅니다. "
                "멈추지 못하면 새로 부르지 않고 그 갈래를 실패로 닫습니다")
    멈춘 = sum(1 for q in 발동목록(줄들) if 같은(q) and q.get("멈춤"))
    if 멈춘 > 다시돌기상한:
        return f"{이름} 갈래를 이미 {멈춘}번 멈췄습니다. 다시 부르기는 {다시돌기상한}회까지입니다. 더 부르지 않고 그 갈래를 실패로 닫습니다"
    return None


def 훅(입력: dict, 설정: dict) -> dict | None:
    """훅 입력 하나를 장부에 적는다. 거부할 때는 훅 출력(JSON)을 돌려준다."""
    사건 = 입력.get("hook_event_name")
    세션 = str(입력.get("session_id") or "")
    이름 = str(입력.get("tool_name") or "")
    inp = 입력.get("tool_input") or {}
    if not isinstance(inp, dict):
        inp = {}
    폴더 = 평가폴더(입력.get("cwd")) or 평가폴더(os.environ.get("CLAUDE_PROJECT_DIR"))
    지금 = _지금()
    공통 = {"시각": round(지금, 3), "때": _iso(지금), "세션": 세션}
    에이전트 = 입력.get("agent_id")
    후보 = [폴더] if 폴더 else _가리킴읽기(세션)
    if 사건 == "PreToolUse" and (이름 in ("Read", "Bash") or 이름 in 쓰기도구):       # 본선과 갈래 모두. 1.4 로 시작한 회차에만
        for f in 후보:
            if 새규약(f, 설정) and _평가서랍겨눔(이름, inp, f):
                덧붙이기(f, dict(공통, 사건="부름거부", 에이전트=에이전트, 도구=이름, 까닭=평가서랍까닭[:160]), 설정)
                return _거부(평가서랍까닭)
    if 이름 == "Read":
        return None
    if 사건 == "PreToolUse" and (이름 in 쓰기도구 or 이름 == "Bash"):
        for f in 후보:
            try:
                까닭 = _미리판정(설정, 이름, inp, f, 에이전트)
            except Exception as e:                          # noqa: BLE001  판정이 죽으면 막는다(fail-closed)
                까닭 = "훅이 이 호출을 판정하지 못해 막습니다(%s). 갈래 산출은 Read 도구나 키트 도구로 다룹니다" % type(e).__name__
            if 까닭:
                덧붙이기(f, dict(공통, 사건="부름거부", 에이전트=에이전트, 도구=이름, 까닭=까닭[:160]), 설정)
                return _거부(까닭)

    if 사건 == "PreToolUse" and 이름 == "Bash":
        명령 = str(inp.get("command") or "")
        if any(x in 명령 for x in 설정.get("훅표지도구") or ["준비점검.py"]):
            try:
                표지쓰기(세션, 지금)
            except OSError:
                pass

    if 사건 == "PreToolUse" and 이름 in 에이전트도구:
        프롬프트 = str(inp.get("prompt") or "")
        if not 폴더:
            폴더 = _글속폴더(프롬프트)
            if not 폴더:
                return None
            _가리킴쓰기(세션, 폴더)
        종류, 설명 = inp.get("subagent_type") or "general-purpose", str(inp.get("description") or "")
        껍 = 껍데기표식(종류, 설정)
        표 = [껍] if 껍 else 표식들(프롬프트)
        묶음 = _묶음(표, 설명, 프롬프트)
        막음 = None
        if 껍 and not _새판(_키트판(폴더), 설정):
            막음 = (f"이 평가 폴더의 키트({_키트판(폴더) or '판 모름'})에는 껍데기 {종류} 가 읽을 지시서가 없습니다. "
                  "하던 회차는 지금까지처럼 .claude/갈래/ 의 지시서를 프롬프트로 부릅니다. 새 길을 쓰려면 /adder:키트갱신 으로 폴더를 새 판으로 바꿉니다")
        elif 새규약(폴더, 설정):
            막음 = _부르기판정(설정, 폴더, 장부읽기(os.path.join(폴더, "_raw"), 설정) or [], 표, 묶음, 세션, 지금)
        if 막음:
            덧붙이기(폴더, dict(공통, 사건="부름거부", 에이전트=에이전트, 도구=이름, 종류=종류, 표식=표, 까닭=막음[:160]), 설정)
            return _거부(막음)
        덧붙이기(폴더, dict(공통, 사건="발동", 도구호출번호=입력.get("tool_use_id"), 종류=종류, 설명=설명[:200], 묶음=묶음,
                          프롬프트해시=_해시(프롬프트), 표식=표, 배경=bool(inp.get("run_in_background")), 부른쪽=에이전트), 설정)
        return None

    if 이름 == "TaskStop":                                    # 갈래 멈추기. 갈래 번호가 장부에 있을 때만 적는다
        누구 = _아이디(inp.get("task_id"))
        for f in 후보:
            줄들 = 장부읽기(os.path.join(f, "_raw"), 설정) or []
            if 누구 and any(q["에이전트"] == 누구 for q in 발동목록(줄들)):
                덧붙이기(f, dict(공통, 사건="멈춤시도" if 사건 == "PreToolUse" else "멈춤", 에이전트=누구, 부른쪽=에이전트), 설정)
                return None
        return None

    if 사건 == "PreToolUse" and 이름 == "Bash" and 에이전트:
        명령 = str(inp.get("command") or "")
        for f in 후보:
            if 입력기다림(명령) and 새규약(f, 설정):
                까닭 = ("이 명령은 오지 않는 입력을 기다립니다(읽을 것이 없는 cat). 갈래의 셸에는 입력이 없어 시간 제한까지 멈춥니다. "
                      "그 마디를 지우고 다시 부릅니다. 히어독(cat > 파일 <<'EOF')은 그대로 됩니다")
                덧붙이기(f, dict(공통, 사건="부름거부", 에이전트=에이전트, 도구=이름, 까닭=까닭[:160], 명령해시=_해시(명령)), 설정)
                return _거부(까닭)
        return None

    if 사건 == "PostToolUse" and 이름 in 에이전트도구:
        r = 입력.get("tool_response")
        r = r if isinstance(r, dict) else {}
        번호 = 입력.get("tool_use_id")
        for f in 후보:
            줄들 = 장부읽기(os.path.join(f, "_raw"), 설정) or []
            if 폴더 or any(x.get("사건") == "발동" and x.get("도구호출번호") == 번호 for x in 줄들):
                덧붙이기(f, dict(공통, 사건="반환", 도구호출번호=번호, 에이전트=r.get("agentId"), 상태=r.get("status"),
                              대화기록=_대화기록곳(입력.get("transcript_path"), r.get("agentId")), 도구호출=r.get("totalToolUseCount"), 걸린ms=r.get("totalDurationMs")), 설정)
                return None
        return None

    if 사건 == "SubagentStart":
        if 폴더:
            껍 = 껍데기표식(입력.get("agent_type"), 설정)
            덧붙이기(폴더, dict(공통, 사건="시작", 에이전트=에이전트, 종류=입력.get("agent_type"), 표식=[껍] if 껍 else [],
                              대화기록=_대화기록곳(입력.get("transcript_path"), 에이전트)), 설정)
        return None

    if 사건 == "SubagentStop":
        셈 = 대화셈(입력.get("agent_transcript_path"))
        for f in 후보:
            줄들 = 장부읽기(os.path.join(f, "_raw"), 설정) or []
            if 폴더 or any(x.get("사건") == "발동" and x.get("프롬프트해시") == 셈.get("첫프롬프트해시") for x in 줄들):
                재개 = bool(에이전트) and any(x.get("사건") == "종료" and _아이디(x.get("에이전트")) == _아이디(에이전트) for x in 줄들)
                껍 = 껍데기표식(입력.get("agent_type"), 설정)
                표 = [껍] if 껍 else 셈.get("표식") or sorted(_에이전트표식(줄들, 에이전트))
                덧붙이기(f, dict(공통, 사건="종료", 에이전트=에이전트, 종류=입력.get("agent_type"), **dict(셈, 표식=표),
                              재개=재개, 산출지문=_산출지문(f, 표, 설정)), 설정)
                return None
        return None
    return None


def 훅실행() -> int:
    try:
        b = sys.stdin.buffer.read()
        입력 = json.loads(b.decode("utf-8", "replace") or "{}")
        if isinstance(입력, dict):
            나 = 훅(입력, 설정읽기())
            if 나:
                sys.stdout.write(json.dumps(나, ensure_ascii=False))
                sys.stdout.flush()
    except Exception as e:                                  # noqa: BLE001  훅이 죽어도 작업을 막지 않는다. 막는 것은 관문이다
        try:
            폴더 = 평가폴더(os.getcwd())
            if 폴더:
                with io.open(os.path.join(폴더, "_raw", "_발동장부_훅오류.txt"), "a", encoding="utf-8") as f:
                    f.write("%s %s: %s\n" % (_iso(_지금()), type(e).__name__, str(e)[:300]))
        except Exception:                                   # noqa: BLE001
            pass
    return 0


# ── 점검 ────────────────────────────────────────────────────────

def _아이디(x) -> str:
    return re.sub(r"^agent-", "", str(x or ""))


def 발동목록(줄들: list[dict]) -> list[dict]:
    """발동 줄마다 반환 · 종료를 붙인다.

    재개(같은 에이전트를 SendMessage 로 이어 쓰기)도 서브에이전트 구간이다. 첫 종료 뒤 같은 에이전트의 종료는 재개 종료로 묶는다.
    판의 「종료」 는 마지막 종료, 「종료들」 은 첫 종료부터 차례대로다. 재개 시작 뒤 아직 종료가 없으면 도는 중(끝 없음 · 재개중)이다.
    반환에 에이전트 번호가 없으면(앞에서 도는 발동) 발동 뒤 처음 시작한, 아직 짝 없는 에이전트를 그 발동의 에이전트로 본다.
    껍데기로 부른 발동은 종류(껍데기 이름)가 같은 시작하고만 짝짓는다. 여섯을 한꺼번에 띄워도 남의 갈래와 바뀌지 않는다.
    마지막 시작 뒤에 「멈춤」 줄이 있으면(TaskStop) 그때를 끝으로 보고 멈춤: true 를 단다. 멈춘 갈래에는 종료 줄이 없다.
    """
    반환 = {x.get("도구호출번호"): x for x in 줄들 if x.get("사건") == "반환" and x.get("도구호출번호")}
    종료들 = [x for x in 줄들 if x.get("사건") == "종료"]
    시작들 = [x for x in 줄들 if x.get("사건") == "시작"]
    짝 = {_아이디(r.get("에이전트")) for r in 반환.values() if r.get("에이전트")}
    본 = []
    쓴종료 = set()
    for x in 줄들:
        if x.get("사건") != "발동":
            continue
        r = 반환.get(x.get("도구호출번호")) or {}
        a = _아이디(r.get("에이전트"))
        if not a:
            for s in 시작들:
                b = _아이디(s.get("에이전트"))
                if s.get("종류") != x.get("종류") and any(str(k or "").startswith(껍데기머리) for k in (s.get("종류"), x.get("종류"))):
                    continue
                if b and b not in 짝 and s.get("시각", 0) >= x.get("시각", 0) - 1:
                    a = b
                    짝.add(b)
                    break
        끝 = None
        for i, s in enumerate(종료들):
            if i in 쓴종료:
                continue
            if (a and _아이디(s.get("에이전트")) == a) or (not a and s.get("첫프롬프트해시") and s.get("첫프롬프트해시") == x.get("프롬프트해시")
                                                         and s.get("시각", 0) >= x.get("시각", 0)):
                끝 = s
                쓴종료.add(i)
                break
        누구 = a or _아이디((끝 or {}).get("에이전트"))
        재개 = []
        if 끝 is not None and 누구:
            for i, s in enumerate(종료들):
                if i not in 쓴종료 and _아이디(s.get("에이전트")) == 누구 and s.get("시각", 0) >= 끝.get("시각", 0):
                    재개.append(s)
                    쓴종료.add(i)
        마지막 = 재개[-1] if 재개 else 끝
        끝시각 = (마지막 or {}).get("시각")
        if 끝시각 is None and r.get("상태") == "completed":
            끝시각 = r.get("시각")
        재개중 = False
        if 끝시각 is not None and 누구 and any(_아이디(s.get("에이전트")) == 누구 and s.get("시각", 0) > 끝시각 for s in 시작들):
            끝시각, 재개중 = None, True                      # 재개가 시작됐고 아직 끝나지 않았다
        멈춤때 = max((s.get("시각", 0) for s in 줄들 if s.get("사건") == "멈춤" and 누구 and _아이디(s.get("에이전트")) == 누구), default=None)
        멈춤 = 끝시각 is None and 멈춤때 is not None and not any(
            _아이디(s.get("에이전트")) == 누구 and s.get("시각", 0) > 멈춤때 for s in 시작들)
        if 멈춤:
            끝시각, 재개중 = 멈춤때, False
        본.append({"발동": x, "반환": r, "종료": 마지막, "첫종료": 끝, "종료들": ([끝] if 끝 else []) + 재개, "재개": len(재개),
                  "재개중": 재개중, "멈춤": 멈춤, "시작": x.get("시각"), "끝": 끝시각, "표식": list(x.get("표식") or []), "에이전트": 누구})
    return 본


def _옛회차인가(조사폴더: str, 설정: dict) -> tuple[bool, str]:
    """장부가 없는 폴더가 장부 도입 전 회차인가. 폴더의 키트 판이 도입 판보다 앞서거나, 갈래 산출이 도입 시각보다 앞서 처음 쓰였을 때만."""
    폴더 = os.path.dirname(os.path.abspath(조사폴더))
    판 = _키트판(폴더)
    도입판 = 설정.get("도입판")
    if 판 and 도입판 and _판(판) < _판(도입판):
        return True, f"키트 판 {판}(장부 도입 {도입판} 전)"
    시각들 = [os.path.getmtime(os.path.join(조사폴더, (설정.get("산출", {}).get(g) or [""])[0]))
            for g in 설정.get("관문갈래") or [] if os.path.isfile(os.path.join(조사폴더, (설정.get("산출", {}).get(g) or [""])[0]))]
    try:
        도입시각 = dt.datetime.fromisoformat(설정.get("도입시각")).timestamp()
    except (TypeError, ValueError):
        도입시각 = None
    if 시각들 and 도입시각 and min(시각들) < 도입시각:
        return True, f"갈래 산출 첫 시각 {_iso(min(시각들))}(장부 도입 {설정.get('도입시각')} 전)"
    return False, f"키트 판 {판 or '없음'} · 갈래 산출이 장부 도입 뒤에 쓰였습니다"


def 점검(조사폴더: str, 옛회차사유: str = "", 설정: dict | None = None) -> tuple[list[str], list[str]]:
    """(막는 까닭, 알림). 관문 갈래마다 서브에이전트로 발동했고 끝났는지 본다. 산출의 꼴은 조사관문이 본다."""
    설정 = 설정 or 설정읽기()
    막힘, 알림 = [], []
    줄들 = 장부읽기(조사폴더, 설정)
    if 줄들 is None:
        옛, 말 = _옛회차인가(조사폴더, 설정)
        if str(옛회차사유 or "").strip() and 옛:
            알림.append(f"갈래 발동 기록 없음(옛 회차: {말}). 사유: {옛회차사유}. 갈래가 실제로 발동했는지 확인하지 못했습니다. 레터 「평가의 한계」 에 적힙니다")
        elif str(옛회차사유 or "").strip():
            막힘.append(f"--옛회차 를 받을 수 없습니다. {말}. 장부 도입 뒤의 회차는 갈래를 서브에이전트로 발동해 장부를 남깁니다")
        else:
            막힘.append("갈래 발동 장부(_raw/" + 설정.get("장부이름", "_발동장부.jsonl") + ")가 없습니다. "
                      "갈래를 서브에이전트로 발동하지 않았거나 ADDER 플러그인 훅이 꺼져 있습니다. "
                      "훅이 꺼져 있었다면: " + 설치안내 + ". 훅을 켠 뒤 갈래를 다시 발동해야 장부가 생깁니다. "
                      "장부 도입 전의 옛 회차면 --옛회차 <사유> 를 줍니다")
        return 막힘, 알림
    if str(옛회차사유 or "").strip():
        알림.append("장부가 있는 회차라 --옛회차 는 쓰지 않았습니다")
    판들 = 발동목록(줄들)
    for g in 관문갈래들(줄들, 설정):
        내판 = [p for p in 판들 if g in p["표식"]]
        if not 내판:
            막힘.append(f"{g}: 발동 기록이 없습니다. 갈래를 서브에이전트로 발동하지 않고 본선이 채웠습니다"
                      f"(갈래표식 {g} 가 실린 Agent 호출이 장부에 없습니다)")
            continue
        if not any(q["끝"] is not None and not (q["멈춤"] and q["종료"] is None) for q in 내판):
            멈춘 = sum(1 for q in 내판 if q["멈춤"])
            막힘.append(f"{g}: 발동은 {len(내판)}번 있으나 끝난 기록이 없습니다"
                      + (f"(멈춘 것 {멈춘}번)" if 멈춘 else "(아직 도는 중이거나 훅이 종료를 못 적었습니다)"))
            continue
        이름 = (설정.get("산출", {}).get(g) or [None])[0]
        if g not in (설정.get("관문갈래") or []) and 이름 and not os.path.isfile(os.path.join(조사폴더, 이름)):
            막힘.append(f"{g}: 갈래는 끝났는데 산출 {이름} 이 없습니다")     # 다섯 갈래의 파일 없음은 조사관문이 막는다
    return 막힘, 알림


# ── 레터 부록 요약 ──────────────────────────────────────────────

조사이름 = {"A2": "재무제표 · 주석 검산", "A3": "원가 · 설비 · 운전자본 원천", "B1": "매출 조사", "C1": "유사기업 후보", "D": "외부 제약",
        "B2": "시장 · 경쟁 · 규제 조사", "C2": "유사기업 베타 · 운영 지표", "P": "공시에서 뽑은 회사 소개"}


def 요약(조사폴더: str, 설정: dict | None = None) -> dict:
    """레터 부록 표의 재료. {"장부": 있음 여부, "줄": [[조사, 작업 번호, 시작, 도구 호출, 산출 일치]]}"""
    설정 = 설정 or 설정읽기()
    줄들 = 장부읽기(조사폴더, 설정)
    if 줄들 is None:
        return {"장부": False, "줄": []}
    판들 = 발동목록(줄들)
    표 = []
    for g in 관문갈래들(줄들, 설정):
        이름 = (설정.get("산출", {}).get(g) or [None])[0]
        현 = 지문(os.path.join(조사폴더, 이름)) if 이름 else None
        내판 = [q for q in 판들 if g in q["표식"]]
        if not 내판:
            표.append([조사이름.get(g, g), "기록 없음", "-", "-", "-"])
            continue
        for q in 내판[-2:]:
            도구 = (q.get("종료") or {}).get("도구호출") or (q.get("반환") or {}).get("도구호출")
            스냅 = ((q.get("종료") or {}).get("산출지문") or {}).get(이름) or {}
            일치 = "끝나지 않음" if q["끝"] is None else ("일치" if 스냅.get("지문") and 스냅["지문"] == 현 else "불일치")
            표.append([조사이름.get(g, g), (q["에이전트"] or "-")[:10], _iso(q["시작"])[:16].replace("T", " "),
                      "-" if 도구 is None else "%s" % 도구, 일치])
    return {"장부": True, "줄": 표}


옛회차기록이름 = "_발동장부_옛회차.json"


def 옛회차기록(조사폴더: str, 사유: str) -> None:
    with io.open(os.path.join(조사폴더, 옛회차기록이름), "w", encoding="utf-8") as f:
        json.dump({"사유": 사유, "때": _iso(_지금())}, f, ensure_ascii=False)


def 옛회차읽기(조사폴더: str) -> dict | None:
    try:
        with io.open(os.path.join(조사폴더, 옛회차기록이름), encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else None
    except (OSError, ValueError):
        return None


옛회차한계문 = ("이 평가의 조사 자료는 조사 기록 장치를 도입하기 전에 만들었습니다. 조사를 따로 맡은 작업이 실제로 수행됐는지는 "
           "기계로 확인하지 못했습니다.")


# ── 다시 도는 길의 횟수 상한 ──────────────────────────────────────
# 이용자 실행에서 막음 · 멈춤 뒤 다시 도는 길(조사관문 막힘 뒤 갈래 재개 · 원고 누락 뒤 G 묶음 다시 띄우기 ·
# 넣기 멈춤 뒤 다시 넣기 · 교열 검사 거절 뒤 다시 검사 · 레터게이트 막힘 뒤 다시 돌기 · 보내기 전 쉬운 말 점검)은 이 상수 하나를 쓴다.
# 사전컴파일.구조재작업상한 과 같은 수다. 모든 시도를 센다(같은 내용으로 다시 돈 것도 센다).
# 상한에 닿으면 더 돌지 않고 지금의 막음 · 멈춤으로 끝난다. 새 점검이 아니다(종료코드 · 막음은 그대로, 글 한 줄과 기록만 더한다).
# 세는 것은 실제로 다시 돈 회차의 실행뿐이다. 사본 폴더 · 시험 출력(-o 가 회차 밖이거나 회차의 `_tmp` 아래)은 그 회차 기록에 적지 않는다(`회차안`).
다시돌기상한 = 2


시험곳 = "_tmp"                                  # 회차 폴더의 임시 폴더. 갈래의 시험 출력이 놓인다(본선 산출은 여기 두지 않는다)


다시돌기곳 = "다시돌기.jsonl"                     # _raw 아래 회차 기록. 줄마다 {형식, 길, 회, 때, 무엇}. 덧붙이기만 한다


def 다시돌기줄(raw: str, 길: str) -> list[dict]:
    """회차 기록에서 그 길의 줄들(적힌 차례)."""
    p = os.path.join(raw or "", 다시돌기곳)
    낸 = []
    try:
        with io.open(p, encoding="utf-8", errors="replace") as f:
            for s in f:
                try:
                    d = json.loads(s)
                except ValueError:
                    continue
                if isinstance(d, dict) and d.get("길") == 길:
                    낸.append(d)
    except OSError:
        pass
    return 낸


def 다시돌기적기(raw: str, 길: str, 무엇: str, 회: int | None = None) -> tuple[int, list[dict]]:
    """막음 · 멈춤 한 번을 회차 기록(`_raw/다시돌기.jsonl`)에 한 줄 덧붙인다. 돌려줌: (회, 그 길의 줄들).
    회는 그 막음까지 다시 돈 횟수다(첫 막음 0). 회를 주지 않으면 그 길의 앞 줄 수다(막음마다 센다. 내용이 같아도 센다).
    회를 주면(갈래 재개: 발동 장부가 센 시도 수) 앞 줄의 회보다 클 때만 새 줄을 적는다(같은 시도에 관문을 거듭 돌려도 한 번).
    raw 폴더가 없으면 적지 않고 (0, []) 이다(시험 · 견본 폴더를 더럽히지 않는다).
    raw 가 다른 폴더의 _raw 를 가리키는 링크면(`링크raw` · 사본 폴더에서 회차 _raw 를 이어 붙인 시험 실행) 적지 않고 (0, []) 이다.
    기록 파일 하나만 다른 회차의 것을 가리키는 링크여도(_raw 의 파일을 하나씩 이어 붙인 사본) 같다."""
    if not raw or not os.path.isdir(raw) or 링크raw(raw) or os.path.islink(os.path.join(raw, 다시돌기곳)):
        return 0, []
    줄들 = 다시돌기줄(raw, 길)
    if 회 is None:
        회 = len(줄들)
    elif 줄들 and int(줄들[-1].get("회") or 0) >= 회:
        return int(줄들[-1].get("회") or 0), 줄들
    x = {"형식": "다시돌기/1", "길": 길, "회": 회, "때": _iso(_지금()), "시각": _지금(), "무엇": str(무엇 or "")[:300]}
    try:
        with io.open(os.path.join(raw, 다시돌기곳), "a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(x, ensure_ascii=False) + "\n")
    except OSError:
        return 회, 줄들
    return 회, 줄들 + [x]


def _회차폴더인가(d: str) -> bool:
    """d 가 평가 회차 폴더인가(키트를 편 표지 `키트펴기.json` · `진행판.json` 또는 평가 가정 파일 `가정*.json`(예시 · 템플릿 빼고)이 있다)."""
    try:
        이름들 = os.listdir(d)
    except OSError:
        return False
    if "키트펴기.json" in 이름들 or "진행판.json" in 이름들:
        return True
    return any(n.startswith("가정") and n.endswith(".json") and "예시" not in n and "템플릿" not in n for n in 이름들)


def 링크raw(raw: str | None) -> bool:
    """raw 폴더가 **다른 회차 폴더의 _raw** 를 가리키는 링크인가(1.3.1 D1).
    갈래가 사본 폴더에 가정만 복사하고 `_raw` 를 회차 _raw 로 이어 붙여 시험 실행을 하면, 그 실행의 다시 돌기 기록이 회차 기록에 적혀
    본선의 실제 다시 돌기 횟수를 먼저 먹는다. 그런 실행은 회차 밖(`회차안` 거짓)과 같게 본다.
    회차 자신의 _raw 가 링크인 경우(_raw 를 다른 저장소에 두고 이어 붙인 회차)는 세는 쪽이다: 링크가 가리키는 곳의 부모 폴더가
    회차 폴더(`_회차폴더인가`)일 때만 사본으로 본다. 폴더째 링크(사본 폴더 = 회차 폴더)도 회차 안이다."""
    if not raw:
        return False
    a = os.path.abspath(raw)
    try:
        진 = os.path.realpath(a)
        if 진 == os.path.join(os.path.realpath(os.path.dirname(a)), os.path.basename(a)):
            return False
        return _회차폴더인가(os.path.dirname(진))
    except OSError:
        return False


def 회차안(산출: str | None, 회차: str | None) -> bool:
    """산출(이번 실행이 쓰거나 고칠 파일)이 회차 폴더 안인가. 다시 돌기 기록은 실제로 다시 돈 회차의 것만 센다.
    회차 밖(사본 폴더 · 시험 출력)의 실행은 그 회차 `_raw/다시돌기.jsonl` 에 적지 않는다(갈래의 연습이 본선 셈을 먹지 않게).
    회차의 임시 폴더(`_tmp`) 아래도 시험 출력이라 밖으로 본다(1.3.4. 원고 갈래가 `-o _tmp/…` 로 한 시험 넣기가 본선의 상한을 다 썼다).
    같은 자리의 다른 표기(상대 경로 · 링크 · NFC/NFD · 대소문자를 가리지 않는 파일 시스템의 대소문자)는 안으로 본다."""
    if not 산출 or not 회차:
        return False
    import unicodedata                                       # noqa: PLC0415
    s, h = (unicodedata.normalize("NFC", os.path.realpath(os.path.abspath(x))) for x in (산출, 회차))
    try:
        if os.path.commonpath([s, h]) == h:
            return os.path.relpath(s, h).split(os.sep)[0] != 시험곳
    except ValueError:
        pass
    if not os.path.isdir(회차):                               # 파일 시스템이 같은 폴더로 보는지(대소문자 · 정규화 별칭)
        return False
    d, 밑 = os.path.abspath(산출), ""
    while True:
        try:
            if os.path.exists(d) and os.path.samefile(d, 회차):
                return 밑.lower() != 시험곳
        except OSError:
            pass
        위 = os.path.dirname(d)
        if 위 == d:
            return False
        d, 밑 = 위, os.path.basename(d)


def 다시돌기글(이름: str, 회: int, 줄들: list[dict], 끝: str) -> str:
    """안내 글 한 줄. 상한 전이면 「<이름> n/2회」, 상한이면 더 돌지 않고 끝(「이 막음으로 끝납니다」 꼴 마디)과 시도한 것."""
    if 회 >= 다시돌기상한:
        시도 = " / ".join(("처음" if not x.get("회") else "%s회 뒤" % x.get("회")) + ": " + (x.get("무엇") or "")[:120]
                        for x in 줄들[-(다시돌기상한 + 1):])
        return (f"{이름} 상한 {다시돌기상한}/{다시돌기상한}회에 닿았습니다. 더 다시 돌지 않고 {끝}. "
                f"시도한 것(_raw/{다시돌기곳}): {시도}")
    return f"{이름} {회}/{다시돌기상한}회(기록 _raw/{다시돌기곳})"


def 갈래시도수(조사폴더: str, 표식: str, 설정: dict | None = None, 이후: float | None = None) -> int | None:
    """발동 장부가 센 그 갈래의 시도 수. 장부가 없으면 None.
    이후(시각)를 주면 그 뒤의 재발동(발동 시각) · 재개(재개 종료 시각)만 센다. 막음 뒤의 다시 띄우기만 세는 자리(관문 재개 셈)다.
    막음이 없을 때 정상으로 다시 띄운 것(C1 표본이 바뀌어 C2 를 다시 돌림 따위)은 세지 않는다. 막음 뒤의 시도는 내용과 무관하게 모두 센다.
    이후가 없으면 첫 발동을 뺀 모든 시도 수다(갈래 안 고리의 셈을 시도마다 가르는 번호)."""
    try:
        줄들 = 장부읽기(조사폴더, 설정 or 설정읽기())
    except (OSError, ValueError):
        return None
    if 줄들 is None:
        return None
    판들 = [q for q in 발동목록(줄들) if 표식 in (q.get("표식") or [])]
    if 이후 is None:
        return max(sum(1 + int(q.get("재개") or 0) for q in 판들) - 1, 0)
    n = 0
    for q in 판들:
        n += 1 if float((q.get("발동") or {}).get("시각") or 0) > 이후 else 0
        n += sum(1 for e in (q.get("종료들") or [])[1:] if float((e or {}).get("시각") or 0) > 이후)
    return n


def 첫멈춤(조사폴더: str, 표식: str, 설정: dict | None = None) -> float | None:
    """그 갈래를 처음 멈춘 때. 멈추고 다시 부른 것도 재개 · 재발동 상한에 든다(조사관문 재개안내가 이때부터 센다). 없으면 None."""
    try:
        줄들 = 장부읽기(조사폴더, 설정 or 설정읽기()) or []
    except (OSError, ValueError):
        return None
    누구 = {q["에이전트"] for q in 발동목록(줄들) if 표식 in (q.get("표식") or []) and q["에이전트"]}
    return min((x.get("시각", 0) for x in 줄들 if x.get("사건") == "멈춤" and _아이디(x.get("에이전트")) in 누구), default=None)


def raw찾기(경로: str) -> str | None:
    """경로가 든 회차의 `_raw` 폴더. 경로 위(여섯 칸까지)에 `_raw` 이름 폴더가 있으면 그것, 아니면 그 폴더 바로 곁의 `_raw`. 없으면 None."""
    p = os.path.abspath(경로 or ".")
    d0 = p if os.path.isdir(p) else os.path.dirname(p)
    d = d0
    for _ in range(6):
        if os.path.basename(d) == "_raw":
            return d
        위 = os.path.dirname(d)
        if 위 == d:
            break
        d = 위
    return os.path.join(d0, "_raw") if os.path.isdir(os.path.join(d0, "_raw")) else None


# 본선의 쉬운 말 점검 고리(확인 질문 안내 · 고침 안내 · 답안지를 보내기 전 `용어.py --쉬운말` 이 0 이 될 때까지 고친다).
# 같은 상한 · 같은 기록을 쓴다. 상한이면 새 멈춤 없이 글을 그대로 보내고 남은 말을 회차 기록에 남긴다(보내고 남은 말 표시).
# 셈은 파일 이름 단위다. 새 글(통지 정정 · 답안지)은 새 파일 이름에 써서 0 부터 센다(키트 규칙/공통.md 「보내기 전에 센다」).
# 같은 파일에 쓴 다음 글은 앞 글이 0 으로 통과해 셈이 닫혔을 때만 0 부터다. 상한 뒤 다시 세어도 상한 그대로다(셈을 코드로 다시 열지 않는다).
쉬운말고리끝 = "글을 그대로 보내고 남은 말을 회차 기록에 남깁니다(새 멈춤이 아닙니다)"


def 쉬운말고리(raw: str | None, 글이름: str, 남은: list[str]) -> str | None:
    """`용어.py --쉬운말` 한 번의 셈. 남은이 비면 통과(그 글의 셈을 닫고 None). 남았으면 기록 한 줄과 안내 글 한 줄.
    상한이면 「남은 말: …」 을 회차 기록(길 `쉬운말남은말:<글>`)에 따로 한 줄 더 남긴다."""
    판 = len(다시돌기줄(raw, "쉬운말통과:" + 글이름)) if raw else 0
    길 = "쉬운말:%s:%d" % (글이름, 판)
    if not 남은:
        if raw and 다시돌기줄(raw, 길):
            다시돌기적기(raw, "쉬운말통과:" + 글이름, "남은 말 0")
        return None
    무엇 = "남은 말: " + " · ".join(dict.fromkeys(남은))
    회, 줄들 = 다시돌기적기(raw, 길, 무엇)
    if 회 >= 다시돌기상한:
        다시돌기적기(raw, "쉬운말남은말:" + 글이름, 무엇)
    return 다시돌기글("쉬운 말 고쳐 다시 세기", 회, 줄들, 쉬운말고리끝)


def 보기(조사폴더: str, 설정: dict) -> None:
    줄들 = 장부읽기(조사폴더, 설정)
    if 줄들 is None:
        print("장부 없음")
        return
    for q in 발동목록(줄들):
        x = q["발동"]
        도구 = (q.get("종료") or {}).get("도구호출") or (q.get("반환") or {}).get("도구호출")
        print("%s  %-8s %-18s 끝 %s%s  도구 %s  %s" % (
            x.get("때"), ",".join(q["표식"]) or "-", (x.get("종류") or "")[:18], _iso(q["끝"]) if q["끝"] else "없음",
            (" (재개 %d)" % q["재개"] if q.get("재개") else "") + (" (멈춤)" if q["멈춤"] else ""), 도구, (x.get("설명") or "")[:40]))
    막은 = [x for x in 줄들 if x.get("사건") == "부름거부"]
    if 막은:
        print("훅이 막은 호출 %d건" % len(막은))


# ── 기다리기 ────────────────────────────────────────────────────

def 벽시계(설정: dict, 표식: list) -> float:
    표 = (설정.get("기다리기") or {}).get("벽시계_분") or {}
    return max([float(표[g]) for g in 표식 if g in 표] or [float(표.get("기본", 15))])


def 늦은판(폴더: str, 설정: dict, 줄들: list[dict], 도는: list[dict], 지금: float) -> list[tuple[dict, str]]:
    """멈추고 새로 부를 판과 까닭. 끊김(기록과 산출이 조용하다)과 너무 김(나아가지만 벽시계 상한을 넘었다)."""
    끊김 = float((설정.get("기다리기") or {}).get("끊김_분", 8))
    본 = []
    for q in 도는:
        조용, 분, 상한 = 조용한분(폴더, 설정, 줄들, q, 지금), (지금 - q["마지막시작"]) / 60, 벽시계(설정, q["표식"])
        if 조용 is not None and 조용 >= 끊김:
            본.append((q, "끊김. 대화 기록과 산출이 %.0f분 동안 안 바뀜(기준 %g분)" % (조용, 끊김)))
        elif 분 > 상한:
            본.append((q, "너무 김. %.0f분째 도는 중(상한 %g분)" % (분, 상한)))
    return 본


def 기다리기(조사폴더: str, 설정: dict, 뒤: float | None = None, 갈래: list | None = None, 최대분: float | None = None,
         시계=None, 잠=None) -> tuple[int, list[str]]:
    """어느 갈래든 `뒤` 뒤에 끝나면 돌아온다. 낸다: (종료코드, 찍을 줄들). `뒤` 가 없으면 지금 도는 갈래 가운데 가장 먼저 시작한 때다.
    함께 부른 갈래가 기다리기를 부르기 앞에 이미 끝났어도 놓치지 않는다. 이어 부를 때는 찍어 준 `--뒤` 를 준다.
    0 끝난 갈래가 있거나, 도는 갈래가 없거나, 한 번 기다릴 몫(최대_분)이 찼다 · 1 끊기거나 너무 긴 갈래가 있다 · 2 장부가 없다."""
    시계, 잠 = 시계 or _지금, 잠 or time.sleep
    표 = 설정.get("기다리기") or {}
    폴더, 부른때 = os.path.dirname(os.path.abspath(조사폴더)), 시계()
    끝 = 부른때 + 60 * min(float(표.get("최대_분", 9)), float("inf") if 최대분 is None else 최대분)

    def 이름(q):
        return (",".join(q["표식"]) or q["발동"].get("종류") or "-") + (" " + q["발동"]["묶음"] if q["발동"].get("묶음") else "")
    while True:
        줄들, 지금 = 장부읽기(조사폴더, 설정), 시계()
        if 줄들 is None:
            return 2, ["발동 장부가 없습니다. 갈래를 부른 뒤에 기다립니다"]
        판들 = [q for q in 발동목록(줄들) if not 갈래 or set(q["표식"]) & set(갈래)]
        번호 = {id(q["발동"]) for q in 판들}
        도는 = [q for q in 도는판(줄들) if id(q["발동"]) in 번호]
        if 뒤 is None:
            뒤 = min([q["마지막시작"] for q in 도는] or [부른때])
        끝난 = [q for q in 판들 if q["끝"] is not None and not q["멈춤"] and q["끝"] > 뒤]
        늦은 = 늦은판(폴더, 설정, 줄들, 도는, 지금)
        if 늦은 or 끝난 or not 도는 or 지금 >= 끝:
            break
        잠(max(0.05, min(float(표.get("살피는_초", 5)), 끝 - 지금)))
    낸 = ["끝남  %s (%s)" % (이름(q), _iso(q["끝"])[11:16]) for q in 끝난]
    늦은번호 = {q["에이전트"] for q, _ in 늦은}
    낸 += ["도는 중  %s %.0f분째" % (이름(q), (지금 - q["마지막시작"]) / 60) for q in 도는 if q["에이전트"] not in 늦은번호]
    for q, 까닭 in 늦은:
        낸.append(f"{이름(q)}  {까닭}. TaskStop(task_id: {q['에이전트']})으로 멈춘 뒤 새로 부릅니다. 다시 부르기는 재개와 합쳐 {다시돌기상한}회까지입니다. "
                 "멈추지 못하면 새로 부르지 않고 그 갈래를 실패로 닫습니다")
    if not 도는:
        낸.append("도는 갈래가 없습니다")
    else:
        if not 끝난 and not 늦은:
            낸.append("이번에 끝난 갈래가 없습니다")
        본때 = max([뒤] + [q["끝"] for q in 끝난])
        낸.append("이어 기다리기(셸 시간 제한 600000): python3 스크립트/발동장부.py 기다리기 --조사폴더 %s --뒤 %.3f%s"
                 % (조사폴더, 본때, " --갈래 " + ",".join(갈래) if 갈래 else ""))
    return (1 if 늦은 else 0), 낸


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="갈래 발동 장부(훅 · 점검 · 보기 · 기다리기)")
    ap.add_argument("명령", choices=("훅", "점검", "보기", "기다리기"))
    ap.add_argument("--조사폴더", default="_raw")
    ap.add_argument("--옛회차", default="", metavar="사유", help="장부 도입 전 회차. 장부가 없고 폴더 판 · 산출 시각이 도입 전일 때만 받는다")
    ap.add_argument("--뒤", type=float, default=None, metavar="시각", help="기다리기: 이 시각 뒤에 끝난 갈래를 찾는다(앞 호출이 찍어 준 값. 없으면 지금 도는 갈래가 처음 시작한 때)")
    ap.add_argument("--갈래", default="", metavar="표식", help="기다리기: 이 갈래만 본다(쉼표로 여럿)")
    a = ap.parse_args(argv)
    if a.명령 == "훅":
        return 훅실행()
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    설정 = 설정읽기()
    if a.명령 == "보기":
        보기(a.조사폴더, 설정)
        return 0
    if a.명령 == "기다리기":
        코드, 줄들 = 기다리기(a.조사폴더, 설정, a.뒤, [x.strip() for x in a.갈래.split(",") if x.strip()])
        print("\n".join(줄들))
        return 코드
    막힘, 알림 = 점검(a.조사폴더, a.옛회차, 설정)
    for x in 막힘:
        print("  막힘: " + x)
    for x in 알림:
        print("  알림: " + x)
    print("갈래 발동 점검 " + ("막힘 %d건" % len(막힘) if 막힘 else "통과"))
    return 1 if 막힘 else 0


if __name__ == "__main__":
    sys.exit(main())
