# 주식 자동매매 프로젝트 — 에이전트 작업 지침

이 파일은 Antigravity 같은 코딩 에이전트가 이 프로젝트를 이어서 작업할 때 먼저 읽는 안내서입니다.
작업을 시작하기 전에 이 파일과 `README.md`를 끝까지 읽으세요.

## 1. 목표
토스증권 오픈 API로 국내·미국 주식을 자동으로 사고파는 Python 프로그램을 만든다.
**실제 돈이 오가므로, 빠르게 만드는 것보다 잘못된 주문이 나가지 않는 것이 우선이다.**

## 2. 현재 상태
| 부분 | 파일 | 상태 |
|---|---|---|
| 시세 받기 (국내: FinanceDataReader, 미국: yfinance) | `autotrader/data.py` | 완료 |
| 전략 6종 (보유, 이평 5/20·20/60, RSI 30/70, 변동성 돌파 2종) | `autotrader/strategies.py` | 완료 |
| 백테스트·성과 지표 (수익률, 최대낙폭, 샤프지수) | `autotrader/backtest.py` | 완료 |
| 수수료·세금 설정 | `autotrader/costs.py` | 완료 (수치는 확인 필요) |
| 안전장치 (1회 주문 상한, 하루 손실 한도, STOP 파일) | `autotrader/risk.py` | 완료 |
| 가상 계좌 `PaperBroker` | `autotrader/broker.py` | 완료 |
| **토스 연결 `TossBroker`** | `autotrader/broker.py` | **미구현. 메서드가 NotImplementedError를 던짐** |
| 하루 한 번 비중 맞추기 `rebalance` | `autotrader/trader.py` | 완료 |
| 매일 자동 실행 | 없음 | 미구현 |
| 전략 비교 실행 | `compare.py` → `reports/` | 완료 |
| 테스트 | `tests/test_core.py` (6개 통과) | 완료 |

**백테스트 결론 (2016~2026, 6종목):** 수익률은 모든 종목에서 매수 후 보유가 가장 높았다.
이동평균 교차는 최대낙폭을 줄이는 용도로만 의미가 있었다. 변동성 돌파는 수수료 때문에 탈락했다.

## 3. 반드시 지킬 규칙
1. **API 주소와 형식을 추측하지 않는다.** 토스증권 API의 엔드포인트, 요청·응답 형식, 오류 코드는
   공식 개발자 문서(https://developers.tossinvest.com)에서 확인한 것만 쓴다.
   블로그에만 나온 내용이면 코드 주석에 "출처: 블로그, 공식 확인 필요"라고 적는다.
2. **키를 코드·로그·커밋에 넣지 않는다.** 환경 변수 `TOSS_CLIENT_ID`, `TOSS_CLIENT_SECRET`,
   `TOSS_ACCOUNT_NO`로만 읽는다. `.env` 파일을 쓴다면 `.gitignore`에 들어 있는지 확인한다(이미 포함됨).
3. **모든 주문은 `RiskGuard.check()`를 거친다.** 안전장치를 우회하는 코드 경로를 만들지 않는다.
4. **미래 데이터를 쓰지 않는다.** 전략은 t일 종가까지의 정보로 판단하고 t+1일 시가에 체결한다.
5. **기본값은 실주문이 아니다.** 실주문은 `--live` 같은 명시적 옵션을 줬을 때만 나간다.
   옵션이 없으면 주문 내용을 로그에만 남긴다(dry-run).
6. 코드를 바꾸면 `python -m pytest -q tests`를 돌려서 통과를 확인한다.
7. 사용자에게 하는 설명은 한국어로, 쉬운 말로 한다.

## 4. 맥에서 처음 세팅하기
```bash
git clone https://github.com/nxxyhb/normal.git
cd normal
git checkout claude/affectionate-babbage-85c8q0
cd autotrader
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m pytest -q tests      # 6 passed가 나와야 정상
python compare.py              # reports/ 폴더에 비교표·그래프 생성
```
- 그래프의 한글은 맥 기본 폰트(AppleGothic)로 자동 설정된다.
- `.venv/`는 커밋하지 않는다. 필요하면 `.gitignore`에 추가한다.

## 5. 다음 작업 (순서대로)

### 작업 A. TossBroker 구현
- **할 일**
  - 공식 문서를 보고 `TossBroker`의 네 메서드를 구현한다: `price`, `cash`, `position`, `submit`.
  - 인증은 OAuth 2.0 Client Credentials 방식으로 알려져 있다. 토큰을 저장해 두고, 만료되면 새로 받는다.
  - 국내 종목(6자리 숫자)과 미국 티커를 구분해서 호출한다.
- **알려진 사항** (블로그 기준, 공식 확인 필요)
  - 허용 IP를 등록하지 않으면 403 오류가 난다.
  - 호출 제한: 주문 초당 6회, 계좌 조회 초당 1회, 시세 조회 초당 10회
  - 모의투자 환경이 있는지는 미확인
- **완료 기준**
  - 조회 기능(`price`, `cash`, `position`)이 실제 계좌 값과 일치한다. 사용자가 앱 화면과 직접 대조한다.
  - `submit`은 실제 테스트 전에 사용자에게 먼저 확인받는다. 첫 실주문은 1주짜리 저가 종목 지정가 주문으로 한다.
  - 응답 형식이 바뀌어도 테스트할 수 있게, 공식 문서의 응답 예시로 단위 테스트를 추가한다.

### 작업 B. 실행 스크립트 `run_live.py`
- **할 일**
  - 설정 파일(`config.yaml` 또는 `.toml`) 하나로 종목, 전략, 종목당 예산, 안전장치 한도를 받는다.
  - 순서: 시세 조회 → 전략 신호 계산 → `rebalance` 호출 → 결과를 `logs/`에 기록
  - 기본은 dry-run이고, `--live`를 줬을 때만 실주문한다.
- **완료 기준**: dry-run으로 하루 치를 돌렸을 때 주문 예정 내역이 로그에 정확히 남는다.

### 작업 C. 맥 자동 실행
- 맥의 `launchd`(plist)로 평일 장 시작 직후에 `run_live.py`를 실행한다.
  - 국내: 09:05
  - 미국: 한국 시간 23:35 (서머타임에는 22:35)
- 맥이 잠자기에 들어가면 실행되지 않는다는 점을 사용자에게 안내한다.
- **완료 기준**: 다음 거래일에 로그 파일이 자동으로 생긴다.

### 작업 D. 알림 (선택)
- 주문 체결, 안전장치 차단, 오류가 생기면 텔레그램 봇으로 메시지를 보낸다.
- 봇 토큰도 환경 변수로만 읽는다.

## 6. 파일 구조
```
autotrader/
├── AGENTS.md          ← 이 파일
├── README.md          ← 사용자용 설명
├── compare.py         ← 전략 비교 실행
├── requirements.txt
├── autotrader/
│   ├── data.py        ← 시세 (data_cache/에 CSV로 저장)
│   ├── strategies.py  ← 전략 추가는 default_strategies()에
│   ├── backtest.py
│   ├── costs.py
│   ├── broker.py      ← TossBroker를 여기에 구현
│   ├── risk.py
│   └── trader.py
├── tests/test_core.py
└── reports/           ← 비교 결과
```

## 7. 확인이 필요한 사실
- 토스증권 국내·해외 수수료율. `costs.py`에는 국내 0.015%, 해외 0.1%로 가정되어 있다.
- 증권거래세. `costs.py`에는 2026년 코스피 기준 0.20%로 가정되어 있다.
- 토스 오픈 API의 모의투자 지원 여부와 실시간 시세 제공 방식(REST 조회만 되는지, 웹소켓이 있는지)
