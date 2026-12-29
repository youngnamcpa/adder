# -*- coding: utf-8 -*-
"""쌓기잠금. 공용 캐시의 목록 파일을 고칠 때 잡는 잠금(1.4.0). 두 회차가 같은 목록을 함께 고치면 뒤의 것이 앞의 것을 지우기 때문이다.

자리 `<공용>/잠금/<이름>.lock`. 원천은 회사마다 하나(`원천_KR_000000`), 조사는 하나(`조사`. 유니버스 교차가 다른 회사의 파일도 고친다),
유사기업대장은 시장마다 하나, 평가 기록은 회사마다 하나다. 같은 프로세스 안에서는 겹쳐 잡아도 된다(넣기가 표지 달기를 부른다).
잠금은 운영체제의 것이라 잡은 프로세스가 죽으면 저절로 풀린다(`회차실행.잠금`)."""
from __future__ import annotations

import contextlib
import functools
import os
import re

대기초 = 120.0
_잡음: dict = {}


def 공용뿌리():
    # 1.7 A0: 회사별 축적 자리. 헤드리스 측정은 `DCF_축적캐시` 로 회차 전용 폴더에 돌린다(패널류 공용 캐시는 그대로)
    import 헤드리스                                             # noqa: PLC0415 — 1.7 A0-4. ASCII 별칭 DCF_ACCUM_CACHE 도 읽는다
    return (헤드리스.환경("DCF_축적캐시") or os.environ.get("DCF_공용캐시") or os.environ.get("DCF_SHARED_CACHE")
            or os.path.join(os.path.expanduser("~"), ".dcf캐시"))


@contextlib.contextmanager
def 잠금(이름, 대기=None):
    """이름 하나를 잡는다. 기다려도 못 잡으면 OSError(부르는 쪽이 까닭을 적는다)."""
    import 회차실행 as _회                                  # noqa: PLC0415
    p = os.path.join(공용뿌리(), "잠금", re.sub(r'[\\/:*?"<>|\s]+', "_", "%s" % 이름) + ".lock")
    열쇠 = (os.getpid(), p)
    if 열쇠 in _잡음:                                       # 이 프로세스가 이미 잡았다
        yield p
        return
    잠 = _회.잠금(p, 대기초=대기초 if 대기 is None else 대기, 누구=이름)
    try:
        잠.__enter__()
    except _회.잠금시간초과 as e:
        raise OSError("캐시 잠금을 잡지 못했다: %s" % e) from e
    _잡음[열쇠] = 잠
    try:
        yield p
    finally:
        _잡음.pop(열쇠, None)
        잠.__exit__()


def 잡고(이름짓기):
    """함수를 잠금 안에서 돌린다. 이름짓기(*인자) 가 잠금 이름을 낸다."""
    def 싸기(f):
        @functools.wraps(f)
        def 돌기(*a, **k):
            with 잠금(이름짓기(*a, **k)):
                return f(*a, **k)
        return 돌기
    return 싸기
