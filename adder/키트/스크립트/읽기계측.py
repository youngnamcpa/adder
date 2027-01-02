# -*- coding: utf-8 -*-
"""읽기계측 — 회차마다 AI(본선 · 갈래)가 읽으라고 지시받는 문서와 글자 수를 정적으로 센다(1.7 A0-2 R0 · 값을 바꾸지 않는다).

    python 스크립트/읽기계측.py [--폴더 .] [--출력 _회차실행/읽기계측.json]

센 것
  본선  CLAUDE.md(저절로 실림) + `모형조립_빠른가이드.md`. 규칙 파일은 빠른가이드 끝 표의 조건이 걸릴 때만 연다
  갈래  `.claude/갈래/*.md` 지시서 하나마다 — 지시서 자신 + 지시서 글에 백틱으로 적힌 키트 안 문서(.md) 가운데 있는 것
  껍데기 `.claude/agents/*.md` 하나마다 — 같은 방식
한계  정적 추출이다. 「읽어라」 는 지시와 단순 언급을 가리지 않고, 실제로 읽었는지는 재지 않는다(실제 읽음은 발동 장부가 잰다).
      한 단계만 따라간다(지시서가 가리킨 문서가 다시 가리키는 문서는 세지 않는다).
가리킴  백틱이 없어도 센다: `<경로>.md`, 「규칙/<이름>」, `.claude/갈래` 문서 이름(업종기법 등), 「<이름> 스킬」(2026-12-31 셈 넓힘)
종료 코드 — 0 통과 · 2 입력 오류(키트가 펴진 폴더가 아니다).
"""
from __future__ import annotations

import argparse
import datetime
import glob
import io
import json
import os
import re
import sys

여기 = os.path.dirname(os.path.abspath(__file__))
if 여기 not in sys.path:
    sys.path.insert(0, 여기)

형식 = "읽기계측/1"
문서꼴 = re.compile(r"(?<![\w.-])((?:\.claude/)?(?:[\w-]+/)*[\w.-]*[\w-]\.md)|규칙/([\w-]+)|([\w-]+)` ?스킬|스킬 `/?([\w-]+)")


def _글자(p):
    try:
        with io.open(p, encoding="utf-8") as f:
            return len(f.read())
    except OSError:
        return None


def _문서(뿌리, 상):
    return {"경로": 상, "글자": _글자(os.path.join(뿌리, *상.split("/")))}


def _가리킨(뿌리, p):
    """문서 p 의 글이 가리킨 키트 안 .md 가운데 있는 것(상대 경로). 백틱 유무를 가리지 않는다."""
    try:
        글 = io.open(p, encoding="utf-8").read()
    except OSError:
        return []
    낸 = []
    이름 = [os.path.basename(x)[:-3] for x in glob.glob(os.path.join(뿌리, ".claude", "갈래", "*.md"))]
    for 상 in [m.group(1) or ("규칙/" + m.group(2) + ".md" if m.group(2) else ".claude/skills/%s/SKILL.md" % (m.group(3) or m.group(4)))
              for m in 문서꼴.finditer(글)] + [".claude/갈래/%s.md" % x for x in 이름 if x in 글]:
        상 = 상[2:] if 상.startswith("./") else 상
        for 후보 in (상, "규칙/" + 상, ".claude/갈래/" + 상):
            if os.path.isfile(os.path.join(뿌리, *후보.split("/"))) and 후보 not in 낸:
                낸.append(후보)
                break
    return 낸


def _묶음(문서들):
    return {"문서": 문서들, "문서수": len(문서들), "글자": sum(x["글자"] or 0 for x in 문서들)}


def 재기(뿌리):
    """키트가 펴진 폴더 → 계측 dict. CLAUDE.md 가 없으면 None."""
    if not os.path.isfile(os.path.join(뿌리, "CLAUDE.md")):
        return None
    본 = ["CLAUDE.md", "모형조립_빠른가이드.md"]
    낸 = {"형식": 형식, "잰때": datetime.datetime.now().isoformat(timespec="seconds"), "방식": "정적 추출(백틱 .md 한 단계)",
         "상한": "상한 값이다 — 정적 추출이라 언급과 읽기를 가리지 못하고, 큰 문서도 절 단위가 아니라 통째로 센다. 실제로 읽은 양은 발동 장부가 잰다",
         "본선": _묶음([_문서(뿌리, x) for x in dict.fromkeys(본)]), "갈래": {}, "껍데기": {}}
    for 칸, 곳 in (("갈래", (".claude", "갈래")), ("껍데기", (".claude", "agents"))):
        for p in sorted(glob.glob(os.path.join(뿌리, *곳, "*.md"))):
            상 = "/".join(곳) + "/" + os.path.basename(p)
            낸[칸][os.path.basename(p)[:-3]] = _묶음([_문서(뿌리, 상)] + [_문서(뿌리, x) for x in _가리킨(뿌리, p) if x != 상])
    낸["합"] = {"본선글자": 낸["본선"]["글자"], "갈래글자": sum(x["글자"] for x in 낸["갈래"].values()),
              "껍데기글자": sum(x["글자"] for x in 낸["껍데기"].values())}
    return 낸


def 쓰기(뿌리, 출력):
    d = 재기(뿌리)
    if d is None:
        return None
    os.makedirs(os.path.dirname(os.path.abspath(출력)), exist_ok=True)
    with io.open(출력 + ".쓰는중", "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    os.replace(출력 + ".쓰는중", 출력)
    return d


def main(argv=None):
    ap = argparse.ArgumentParser(description="읽기계측 — AI 가 읽으라고 지시받는 문서 · 글자 수(정적)")
    ap.add_argument("--폴더", default=".")
    ap.add_argument("--출력", default=None)
    a = ap.parse_args(argv)
    뿌리 = os.path.abspath(a.폴더)
    d = 쓰기(뿌리, a.출력 or os.path.join(뿌리, "_회차실행", "읽기계측.json"))
    if d is None:
        print("입력 오류 — 키트가 펴진 폴더가 아니다(CLAUDE.md 없음): %s" % 뿌리)
        return 2
    print("읽기계측 — 본선 %d문서 %d자 · 갈래 %d개 %d자 · 껍데기 %d개 %d자" % (
        d["본선"]["문서수"], d["합"]["본선글자"], len(d["갈래"]), d["합"]["갈래글자"], len(d["껍데기"]), d["합"]["껍데기글자"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
