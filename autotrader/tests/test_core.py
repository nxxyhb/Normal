import numpy as np
import pandas as pd
import pytest

from autotrader.backtest import returns_from_breakout, returns_from_position, strategy_returns
from autotrader.broker import Order, PaperBroker
from autotrader.costs import ZERO, Costs
from autotrader.risk import RiskBlocked, RiskGuard
from autotrader.strategies import default_strategies, volatility_breakout_trades


def make_df(opens, highs=None, lows=None, closes=None):
    idx = pd.bdate_range("2024-01-01", periods=len(opens))
    o = pd.Series(opens, index=idx, dtype=float)
    return pd.DataFrame({
        "Open": o,
        "High": pd.Series(highs, index=idx, dtype=float) if highs else o * 1.01,
        "Low": pd.Series(lows, index=idx, dtype=float) if lows else o * 0.99,
        "Close": pd.Series(closes, index=idx, dtype=float) if closes else o,
        "Volume": 1.0,
    })


def test_buy_and_hold_matches_price_change():
    df = make_df([100, 110, 121, 133.1])
    r = returns_from_position(df, pd.Series(1.0, index=df.index), ZERO)
    # 첫날 종가 신호 → 둘째 날 시가 체결 → 마지막 시가까지 = 133.1/110
    assert (1 + r).prod() == pytest.approx(133.1 / 110)


def test_no_lookahead_signal_executes_next_open():
    df = make_df([100, 100, 200, 200])
    target = pd.Series([0, 1, 1, 1], index=df.index, dtype=float)  # 2일차 종가에 매수 결정
    r = returns_from_position(df, target, ZERO)
    # 3일차 시가(200)에 체결되므로 2→3일차 급등(100→200)은 수익이 아니어야 함
    assert (1 + r).prod() == pytest.approx(1.0)


def test_costs_charged_on_entry_and_exit():
    df = make_df([100] * 5)
    target = pd.Series([1, 1, 0, 0, 0], index=df.index, dtype=float)
    c = Costs(commission=0.001, sell_tax=0.002, slippage=0.0)
    r = returns_from_position(df, target, c)
    assert r.sum() == pytest.approx(-(0.001 + 0.003))


def test_breakout_entry_and_exit():
    # 1일차 변동폭 10, 2일차 시가 100 → 목표가 105, 고가 108 → 105 매수, 3일차 시가 110 매도
    df = make_df([100, 100, 110], highs=[105, 108, 111], lows=[95, 99, 109])
    t = volatility_breakout_trades(df, k=0.5)
    assert t["hit"].tolist() == [False, True, False]
    assert t["entry"].iloc[1] == 105
    r = returns_from_breakout(t, ZERO)
    assert r.iloc[1] == pytest.approx(110 / 105 - 1)


def test_all_strategies_run_on_random_walk():
    rng = np.random.default_rng(0)
    prices = 100 * np.exp(np.cumsum(rng.normal(0, 0.02, 300)))
    df = make_df(list(prices))
    for s in default_strategies():
        r = strategy_returns(df, s, ZERO)
        assert r.notna().all() and len(r) > 250, s.name


def test_paper_broker_and_risk_guard(tmp_path):
    b = PaperBroker(cash=1_000_000, prices={"X": 10_000})
    g = RiskGuard(max_order_amount=500_000, stop_file=tmp_path / "STOP")
    g.check(Order("X", "buy", 50), 10_000, 1_000_000)
    with pytest.raises(RiskBlocked):
        g.check(Order("X", "buy", 51), 10_000, 1_000_000)
    b.submit(Order("X", "buy", 50))
    assert b.position("X") == 50
    g.start_day(1_000_000)
    with pytest.raises(RiskBlocked):
        g.check(Order("X", "buy", 1), 10_000, 960_000)  # -4%
    (tmp_path / "STOP").touch()
    with pytest.raises(RiskBlocked):
        g.check(Order("X", "sell", 1), 10_000, 1_000_000)
