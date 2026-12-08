"""백테스트 엔진과 성과 지표."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .costs import Costs
from .strategies import Strategy

TRADING_DAYS = 252


def returns_from_position(df: pd.DataFrame, target: pd.Series, costs: Costs) -> pd.Series:
    """t일 종가 기준 목표 비중 → t+1일 시가에 체결 → t+1 시가부터 t+2 시가까지 보유.

    반환되는 수익률 r[d]는 d일 시가에서 다음 거래일 시가까지의 순수익률(비용 차감).
    """
    held = target.shift(1).fillna(0.0)  # d일 시가에 실제로 들고 있게 되는 비중
    open_ret = df["Open"].shift(-1) / df["Open"] - 1
    change = held.diff().fillna(held)
    cost = change.clip(lower=0) * costs.buy + (-change).clip(lower=0) * costs.sell
    return (held * open_ret - cost).dropna()


def returns_from_breakout(trades: pd.DataFrame, costs: Costs) -> pd.Series:
    gross = trades["exit"] / trades["entry"] - 1
    net = gross - costs.buy - costs.sell
    return net.where(trades["hit"], 0.0).loc[trades["exit"].notna()]


def strategy_returns(df: pd.DataFrame, strategy: Strategy, costs: Costs) -> pd.Series:
    out = strategy.run(df)
    if strategy.kind == "breakout":
        return returns_from_breakout(out, costs)
    return returns_from_position(df, out, costs)


def trade_count(df: pd.DataFrame, strategy: Strategy) -> int:
    out = strategy.run(df)
    if strategy.kind == "breakout":
        return int(out["hit"].sum())
    held = out.shift(1).fillna(0.0)
    return int((held.diff() > 0).sum() + (held.iloc[0] > 0))


def metrics(r: pd.Series) -> dict:
    if r.empty:
        return {}
    equity = (1 + r).cumprod()
    years = len(r) / TRADING_DAYS
    cagr = equity.iloc[-1] ** (1 / years) - 1 if years > 0 else np.nan
    mdd = (equity / equity.cummax() - 1).min()
    std = r.std()
    sharpe = r.mean() / std * np.sqrt(TRADING_DAYS) if std > 0 else np.nan
    active = r[r != 0]
    return {
        "총수익률": equity.iloc[-1] - 1,
        "연수익률(CAGR)": cagr,
        "최대낙폭(MDD)": mdd,
        "샤프지수": sharpe,
        "보유일 비율": (r != 0).mean(),
        "승률(보유일)": (active > 0).mean() if len(active) else np.nan,
    }


def compare(df: pd.DataFrame, strategies: list[Strategy], costs: Costs, split: str | None = None) -> pd.DataFrame:
    """전략별 성과표. split 날짜를 주면 그 이전(검증 전)·이후(검증 후) 구간도 따로 계산한다."""
    rows = []
    for s in strategies:
        r = strategy_returns(df, s, costs)
        periods = {"전체": r}
        if split:
            periods["~" + split] = r[r.index < split]
            periods[split + "~"] = r[r.index >= split]
        for label, part in periods.items():
            m = metrics(part)
            if m:
                rows.append({"전략": s.name, "구간": label, **m, "매수 횟수": trade_count(df, s) if label == "전체" else None})
    return pd.DataFrame(rows)
