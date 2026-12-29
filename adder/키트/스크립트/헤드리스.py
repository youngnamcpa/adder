# -*- coding: utf-8 -*-
"""헤드리스 — 재실행 · 백테스트용 측정 모드의 공통 판정(1.7 A0 · 값을 바꾸지 않는다).

`회차실행.py --헤드리스` 가 켠다. 켜면 환경변수 `DCF_헤드리스=1` 이 하위 도구에 넘어간다. 도구는 이 모듈로 켜졌는지 보고,
조용히 표본이 줄거나 일부만 모으고 정상 종료하던 자리(필수 인증키 없음 · 벽시계 상한 「부분」)에서 종료 코드 2 로 멈춘다.
꺼져 있으면(일반 레터 모드) 아무것도 바꾸지 않는다. 경보 한 줄만 표준 오류에 낼 수 있다.

    켜짐()                  지금 프로세스가 헤드리스 측정 모드인가
    인증키멈춤(이름, 자리)    헤드리스면 「필수 인증키 없음」 을 적고 종료 코드 2. 꺼져 있으면 경보 한 줄만(돌려준다)
    받기멈춤(자리, 까닭)      헤드리스면 「필수 원천 받기 실패(네트워크 · 응답)」 를 적고 종료 코드 2. 꺼져 있으면 경보 한 줄만
    입력멈춤(자리, 까닭)      헤드리스면 「필수 입력 없음(캐시 식별자 따위)」 을 적고 종료 코드 2. 꺼져 있으면 경보 한 줄만
    환경(이름)              키트가 읽는 한글 환경변수와 그 ASCII 별칭을 함께 읽는다(1.7 A0-4 · 아래 `별칭`). 둘이 다르면 종료 코드 2
    환경쓰기(이름, 값) · 환경지우기(이름)   한글 이름과 ASCII 별칭을 함께 쓰고 지운다(하위 도구가 어느 이름으로 읽든 같은 값)

zsh 같은 셸은 한글 환경변수 이름을 넘기지 못한다. 그래서 `env DCF_HEADLESS=1 DCF_ACCUM_CACHE=… ` 처럼 ASCII 별칭으로도 켠다.
"""
from __future__ import annotations

import os
import sys

환경이름 = "DCF_헤드리스"
입력오류 = 2
# 1.7 A0-4. 키트가 읽는 한글 환경변수 → ASCII 별칭. 읽는 곳은 `환경()` 하나다(공용 캐시는 예전부터 `DCF_공용캐시` · `DCF_SHARED_CACHE`)
별칭 = {"DCF_헤드리스": "DCF_HEADLESS", "DCF_축적캐시": "DCF_ACCUM_CACHE", "DCF_유사기업대장": "DCF_PEER_LEDGER", "DCF_참고신호": "DCF_REF_SIGNALS"}
_참글 = ("1", "켬", "on", "true", "yes")


def _같은값(이름, a, b):
    if 이름 in (환경이름, "DCF_참고신호"):                       # 켜기 글은 뜻으로 견준다(1 과 on 은 같다)
        return (a.strip().lower() in _참글) == (b.strip().lower() in _참글)
    return a.strip() == b.strip()


def 환경(이름, 기본=None):
    """한글 환경변수 `이름` 과 ASCII 별칭(`별칭[이름]`)을 함께 읽는다 → 값(빈 글은 없는 것) 또는 `기본`.
    둘 다 있고 값이 다르면 어느 쪽을 믿을지 모르므로 표준 오류에 적고 종료 코드 2(SystemExit)."""
    a = os.environ.get(이름) or None
    b = os.environ.get(별칭[이름]) or None
    if a is not None and b is not None and not _같은값(이름, a, b):
        sys.stderr.write("입력 오류(종료 코드 2) — 환경변수 %s=%r 와 %s=%r 가 다르다. 하나만 두거나 같은 값으로 맞춘다\n" % (이름, a, 별칭[이름], b))
        raise SystemExit(입력오류)
    return a if a is not None else (b if b is not None else 기본)


def 환경쓰기(이름, 값):
    """한글 이름과 ASCII 별칭에 같은 값을 쓴다."""
    os.environ[이름] = 값
    os.environ[별칭[이름]] = 값


def 환경지우기(이름):
    os.environ.pop(이름, None)
    os.environ.pop(별칭[이름], None)


def 켜짐():
    """`DCF_헤드리스`(또는 `DCF_HEADLESS`) 가 1 · 켬 · on · true 면 참."""
    return (환경(환경이름) or "").strip().lower() in _참글


def 인증키멈춤(이름, 자리):
    """필수 인증키(`SEC_CONTACT_EMAIL` 따위)가 없어 표본 · 원천이 조용히 줄어드는 자리.
    헤드리스면 표준 오류에 적고 종료 코드 2(SystemExit — 도구의 `except Exception` 에 걸리지 않는다). 꺼져 있으면 경보만 내고 돌아간다."""
    글 = "%s 이(가) 환경변수에 없다 — %s" % (이름, 자리)
    if 켜짐():
        sys.stderr.write("헤드리스 측정 모드 멈춤(종료 코드 2) — %s. 표본이 조용히 줄어드는 길은 측정에서 막는다\n" % 글)
        raise SystemExit(입력오류)
    sys.stderr.write("경보 — %s\n" % 글)


def 받기멈춤(자리, 까닭):
    """필수 원천(SEC 회사 명부 따위)을 네트워크 · 응답 문제로 못 받아 표본이 조용히 줄어드는 자리. 헤드리스면 종료 코드 2(SystemExit)."""
    글 = "%s — %s" % (자리, 까닭)
    if 켜짐():
        sys.stderr.write("헤드리스 측정 모드 멈춤(종료 코드 2) — 받지 못했다: %s. 표본이 조용히 줄어드는 길은 측정에서 막는다\n" % 글)
        raise SystemExit(입력오류)
    sys.stderr.write("경보 — 받지 못했다: %s\n" % 글)


def 입력멈춤(자리, 까닭):
    """필수 입력(캐시의 회사 식별자 따위)이 없어 그 길을 돌 수 없는 자리. 헤드리스면 종료 코드 2(SystemExit). 꺼져 있으면 경보만."""
    글 = "%s — %s" % (자리, 까닭)
    if 켜짐():
        sys.stderr.write("헤드리스 측정 모드 멈춤(종료 코드 2) — 필수 입력 없음: %s\n" % 글)
        raise SystemExit(입력오류)
    sys.stderr.write("경보 — 필수 입력 없음: %s\n" % 글)
