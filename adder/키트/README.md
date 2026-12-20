# 애더(ADDER) — 클로드코드로 하는 DCF 기업가치평가

공시(한국 DART · 미국 SEC)에서 원천을 모아 **가정 JSON → 계산 엔진 → 엑셀 워크북 → 평가 레터**까지 내는 키트입니다.
키트는 값을 정하지 않습니다. 숫자마다 근거(출처 · 조회일 · 접수번호)와 근거로 본 범위를 남기고, 판단은 사람이 합니다.
레터는 매수 · 매도를 말하지 않습니다.
**금융회사(은행 · 보험 · 증권 등)는 지원하지 않습니다.** 예금 · 보험계약부채가 영업 그 자체라 이 키트의 현금흐름할인 틀로는 값을 낼 수 없습니다.

## 시작

1. 설치 — 클로드코드 입력창에 두 줄을 차례로 넣습니다(플러그인 저장소 등록 → 설치).
   - `/plugin marketplace add youngnamcpa/adder`
   - `/plugin install adder@adder`
   평가할 회사마다 빈 폴더를 만들고 그 폴더에서 `/adder:시작` 을 입력하면 키트(이 README 가 든 파일들)가 그 폴더에 펴집니다.
   클로드코드를 그 폴더에서 새로 열어야 `CLAUDE.md` 의 규칙이 읽힙니다.
2. **처음이면 `/준비점검`**(영문 `/preflight`). 열여덟 항목을 보고 빠진 것만 하나씩 묻습니다.
   인증키가 하나도 없으면 [시작하기_인증키.md](시작하기_인증키.md) 를 가리키며 멈춥니다 — 키는 본인이 직접 받습니다(배포본에는 키가 없습니다).
   터미널에서 직접: `python3 -X utf8 스크립트/준비점검.py`
   ② 패키지가 없으면 준비점검이 키트 전용 가상환경(`~/.dcf캐시/venv`)을 만드는 세 줄을 찍습니다. 클로드는 그 세 줄을 그대로 돌립니다. 그 뒤로는 ADDER 훅이 이 가상환경을 찾아 `python3` · `python` 명령과 훅이 모두 그 파이썬으로 돌아갑니다. 시스템 · 홈브루 파이썬에 `pip install` 하지 않습니다.
3. 「○○ 회사 평가해 줘」 로 시작합니다. 절차는 `CLAUDE.md` 와 `모델링_프롬프트_집대성.md` 가 정본입니다.

## 준비물

| 무엇 | 필요할 때 | 넣는 법 |
|---|---|---|
| 파이썬 3.11 이상 · 필수 패키지(`requirements.txt`) | 늘 | 파이썬은 직접 설치. 패키지는 준비점검 ② 안내 세 줄로 키트 가상환경 `~/.dcf캐시/venv` 에 넣습니다 |
| `OPENDART_API_KEY` | 한국 회사 | opendart.fss.or.kr 무료 발급(40자) → `python3 -X utf8 스크립트/준비점검.py --저장 OPENDART_API_KEY` |
| `SEC_CONTACT_EMAIL` | 미국 회사 · 해외 동종 | 본인 이메일 → `--저장 SEC_CONTACT_EMAIL`(없으면 한국 회사도 해외 동종이 빠집니다) |
| `LAW_OC` · `ECOS_API_KEY` · `KOSIS_API_KEY` | 선택(세율표 · 조문 원문 / 통계) | 법제처 · 한국은행 · 국가통계포털에서 직접 신청 → `--저장 <이름>` |
| Excel + pywin32 또는 `formulas` | 워크북 수식 재계산 | 준비점검 ③ 이 고릅니다 |
| Edge 또는 Chrome · ffmpeg | 레터 PDF · 영상 | 선택 |

받는 곳 · 누를 메뉴 · 승인 시간 · 한도는 [시작하기_인증키.md](시작하기_인증키.md) 에 있습니다.
키 · 연락처의 값은 화면 · 로그 · 파일 어디에도 적지 않습니다(있음 · 길이만). 키를 남과 나누거나 저장소에 올리지 않습니다.
공용 캐시 자리는 `DCF_공용캐시`(또는 `DCF_SHARED_CACHE`) · 유사기업 캐시 `DCF_PEER_CACHE` 로 바꿀 수 있습니다.

## DART MCP(한국 회사면 필요)

ADDER는 DART MCP로 공시를 찾아 씁니다. `/준비점검` 의 ⑩ 이 이 연결이 살아 있는지 봅니다(한국 회사를 볼 때 필요 — ⑥ DART 인증키와 같은 등급).
`.mcp.json` 에 DART MCP 서버(`dart`)를 넣고 클로드를 다시 엽니다(꼴은 `.mcp.예시.json`). 이 키트의 `.mcp.json` 은 지금 비어 있습니다 — 배포용 서버는 서버 쪽 준비(독자 키를 헤더로 받기 · 저자 키 폴백 제거)가 끝나면 채웁니다.
숫자마다 출처를 남기기 위해, 가정의 원천 칸에 적는 숫자는 `dart_fetch.py` · `sec_fetch.py` 직접 호출이 받은 원문에서 옮깁니다.

## 버전

`버전.json` 의 `ADDER` 가 플러그인 버전입니다. 새 판은 `/plugin marketplace update adder` 로 받은 뒤 작업 폴더에서 `/adder:키트갱신` 을 입력합니다.
가정 파일 · 워킹파일 · 레터 · `_raw` 는 그대로 두고 키트 파일만 바꾸며, 바뀌는 파일은 `_raw/` 아래에 먼저 사본을 둡니다.
주 — 가정 JSON 스키마가 깨질 때 · 부 — 도구 · 규칙 · 시트 추가 · 수 — 수정. 판마다 바뀐 것은 [판기록.md](판기록.md) 에 적습니다.

## 책 부록 F 와 이 판의 차이

책 『그대들은 무엇을 믿고 주식을 사는 것인가』 부록 F 는 ADDER 의 보조 기법 16가지를 소개합니다. 이 판의 코드와 다른 곳을 적습니다. 코드 쪽이 기준입니다.

- **결합 민감도는 확률이 아닙니다.** 근거 범위 안에서 가정 여럿을 함께 움직인 조합(기본 300개 이상)의 주당가치 폭입니다. 과거 오차를 다시 뽑는 부트스트랩 · 몬테카를로가 아닙니다. 「하위 10% 확률」 로 읽지 않습니다.
- **비교기업은 사업 부문 자리(슬롯) · 매출 규모 · 제품이 실제로 겹치는지로 정합니다.** 사업보고서 글이 닮은 정도(글자 조각 TF-IDF)는 참고 열로만 싣고 선정에 쓰지 않습니다. 텍스트 임베딩이나 군집은 없습니다. 글 닮음 비교는 국내 사업보고서에서만 돌아갑니다.
- **기저율 보정은 지금 권장값만 보여 줍니다.** 같은 규모 상장사 분포에서 내 가정이 어디쯤인지와 권장값을 보여 주지만 주당가치는 바꾸지 않습니다. 상장사 패널과 자동으로 맞대는 점검은 공용 패널을 미리 받아 두어야 돌아갑니다. 미국 회사는 미국 패널을 따로 받지 않으면 책 The Base Rate Book 의 값으로 대신합니다.
- **머신러닝 라이브러리나 학습된 모형은 없습니다.** 표준 파이썬으로 짠 통계 계산(칼만 필터, 은닉 마르코프 모형, 변화점 탐지, 경험적 베이즈 등)과 분위표 조회입니다.
- **주당가치를 바꾸는 보조 기법은 베타 회귀 하나입니다.** 나머지는 참고 신호와 근거 범위 후보만 냅니다.
- 계절성 분리는 STL 이 아니라 칼만 필터로 추세와 계절을 나누는 모형입니다. 분기 매출이 없으면 건너뜁니다.
- 코호트 분석은 가입자 · 점포처럼 쌓이는 고객의 잔존만 봅니다. 수주 연도별 매출 전환은 없고, 수주는 계약 기간에 고르게 나눕니다.
- 회사 발언과 실제 실적의 대조는 기록만 쌓습니다. 표현을 숫자로 바꾸는 눈금을 회사마다 다시 맞추지 않습니다. 조사 단계에서 회사 발언을 뽑아 둔 파일이 있어야 돌아갑니다. 숨은 물량 · 단가 복원도 같습니다.
- 보고서 문장 비교는 뜻이 아니라 글자 조각이 닮은 정도로 봅니다. 뜻이 같고 표현이 다르면 바뀐 문장으로 잡힙니다.
- 베타용 주가는 국내는 네이버 금융 시세, 미국은 Yahoo 주봉에서 받습니다. 한국거래소 자료가 아닙니다.

## 라이선스

ADDER 는 김영남(Youngnam Kim)이 만들었고 [PolyForm Noncommercial License 1.0.0](LICENSE.md) 을 따릅니다(효력은 영문 원문). 저작자 고지와 추가 허락은 [NOTICE.md](NOTICE.md) 에 있습니다.
공부 · 연구 · 비영리 사용과 **개인이 자기 계좌의 투자를 분석하는 데** 쓸 수 있습니다. 다른 사람에게 건넬 때는 라이선스 원문과 `Required Notice:` 줄을 함께 건넵니다. 유료 서비스 · 유료 자문이나 보고서 · 유료 강의 · 회사 업무에 쓰려면 별도 허락이 필요합니다.

---

## ADDER in English (short)

ADDER is a Claude Code kit for DCF valuation from public filings (Korea DART, US SEC): assumptions JSON → engine → Excel workbook → valuation letter.
It records evidence and ranges for every number and never states a value judgment, a buy or a sell.

1. Install with `/plugin marketplace add youngnamcpa/adder` and `/plugin install adder@adder`, make an empty folder per company, run `/adder:시작` there, and reopen Claude Code in that folder.
2. Run `/preflight` first (18 checks, including the ADDER hook; asks only for what is missing, one item at a time). If ② packages are missing it prints three lines that create the kit's own virtual environment `~/.dcf캐시/venv`; Claude runs them as they are, and from then on the ADDER hook makes `python3` · `python` and the hooks use that Python. Do not pip install into the system or Homebrew Python. If you have no key at all, it stops and points to `시작하기_인증키.md` (how to apply for each key — the kit ships with no keys).
3. Korean companies need a free OpenDART API key (`OPENDART_API_KEY`); US companies need an SEC contact e-mail (`SEC_CONTACT_EMAIL`).
   Store them with `python3 -X utf8 스크립트/준비점검.py --저장 <NAME>` — values are never printed or written to logs.
4. Then ask “value <company> for me”.

Workbook labels and the variable cards are planned in English; the valuation letter itself is written in Korean for now.

License: ADDER is made by Youngnam Kim and licensed under the [PolyForm Noncommercial License 1.0.0](LICENSE.md). Individuals may also use it to analyze investments for their own account ([NOTICE.md](NOTICE.md)). Commercial use requires a separate license.
