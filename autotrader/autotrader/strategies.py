"""매매 전략.

모든 전략은 같은 규칙을 따른다: **t일 장 마감까지의 정보로만 판단하고,
t+1일 시가에 체결한다.** 그래야 미래 데이터를 몰래 쓰는(look-ahead) 실수가 없다.

전략은 날짜별 목표 보유 비중(0 = 현금, 1 = 전액 매수)을 돌려준다.
단, 변동성 돌파는 장중에 사고 다음 날 시가에 파는 구조라 따로 수익률을 계산한다.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

import pandas as pd


def rsi(close: pd.Series, period: int = 14) -> pd.Series:
    """Wilder 방식 RSI."""
    delta = close.diff()
    gain = delta.clip(lower=0).ewm(alpha=1 / period, adjust=False, min_periods=period).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1 / period, adjust=False, min_periods=period).mean()
    rs = gain / loss
    return 100 - 100 / (1 + rs)


def buy_and_hold(df: pd.DataFrame) -> pd.Series:
    return pd.Series(1.0, index=df.index)


def ma_cross(df: pd.DataFrame, short: int = 20, long: int = 60) -> pd.Series:
    """단기 이동평균이 장기 이동평균보다 위면 보유."""
    s = df["Close"].rolling(short).mean()
    l = df["Close"].rolling(long).mean()
    return (s > l).astype(float).where(l.notna(), 0.0)


def rsi_reversion(df: pd.DataFrame, period: int = 14, low: float = 30, high: float = 70) -> pd.Series:
    """RSI가 low 아래로 내려가면 매수, high 위로 올라가면 매도. 그 사이에선 직전 상태 유지."""
    r = rsi(df["Close"], period)
    signal = pd.Series(float("nan"), index=df.index)
    signal[r < low] = 1.0
    signal[r > high] = 0.0
    return signal.ffill().fillna(0.0)


def volatility_breakout_trades(df: pd.DataFrame, k: float = 0.5, ma_filter: int | None = None) -> pd.DataFrame:
    """변동성 돌파: 오늘 고가가 (시가 + 전일 변동폭 × k)를 넘으면 그 가격에 사서 다음 날 시가에 판다.

    ma_filter를 주면 전일 종가가 그 기간 이동평균 위일 때만 진입한다(하락장 회피).
    반환: 날짜별 진입 여부(hit), 진입가(entry), 청산가(exit).
    """
    prev_range = (df["High"] - df["Low"]).shift(1)
    target = df["Open"] + k * prev_range
    hit = (df["High"] >= target) & prev_range.notna()
    if ma_filter:
        ok = df["Close"].shift(1) > df["Close"].rolling(ma_filter).mean().shift(1)
        hit &= ok
    # 시가가 이미 목표가 위로 갭상승했으면 시가에 체결된 것으로 본다
    entry = target.where(df["Open"] < target, df["Open"])
    exit_ = df["Open"].shift(-1)
    hit &= exit_.notna()
    return pd.DataFrame({"hit": hit, "entry": entry, "exit": exit_})


@dataclass
class Strategy:
    name: str
    kind: str  # "position" 또는 "breakout"
    fn: Callable[..., pd.Series | pd.DataFrame]
    params: dict = field(default_factory=dict)

    def run(self, df: pd.DataFrame):
        return self.fn(df, **self.params)


def default_strategies() -> list[Strategy]:
    """비교할 전략 후보 목록. 여기에 추가하면 비교표에 자동으로 들어간다."""
    return [
        Strategy("매수 후 보유", "position", buy_and_hold),
        Strategy("이평 교차 5/20", "position", ma_cross, {"short": 5, "long": 20}),
        Strategy("이평 교차 20/60", "position", ma_cross, {"short": 20, "long": 60}),
        Strategy("RSI 30/70", "position", rsi_reversion, {"period": 14, "low": 30, "high": 70}),
        Strategy("변동성 돌파 k=0.5", "breakout", volatility_breakout_trades, {"k": 0.5}),
        Strategy("변동성 돌파 k=0.5 + 5일선", "breakout", volatility_breakout_trades, {"k": 0.5, "ma_filter": 5}),
    ]
