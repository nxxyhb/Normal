"""실매매 한 사이클: 전략 신호 → 목표 수량 계산 → 안전장치 확인 → 주문.

이평 교차·RSI처럼 하루 한 번 판단하는 전략용이다. 장 마감 후 신호를 계산하고
다음 날 장 시작 직후 이 함수를 한 번 호출하는 방식으로 돌린다.
"""
from __future__ import annotations

import logging
from datetime import datetime
from pathlib import Path

import pandas as pd

from .broker import Broker, Order
from .risk import RiskBlocked, RiskGuard
from .strategies import Strategy

LOG_DIR = Path(__file__).resolve().parent.parent / "logs"
log = logging.getLogger("autotrader")


def setup_logging() -> None:
    LOG_DIR.mkdir(exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        handlers=[logging.FileHandler(LOG_DIR / f"{datetime.now():%Y%m%d}.log", encoding="utf-8"), logging.StreamHandler()],
    )


def rebalance(broker: Broker, guard: RiskGuard, symbol: str, history: pd.DataFrame, strategy: Strategy, budget: float) -> Order | None:
    """budget(이 종목에 쓸 금액) 안에서 전략이 원하는 비중을 맞춘다."""
    if strategy.kind != "position":
        raise ValueError("rebalance는 하루 한 번 판단하는 전략에만 씁니다.")
    weight = float(strategy.run(history).iloc[-1])
    price = broker.price(symbol)
    want = int(budget * weight // price)
    have = broker.position(symbol)
    diff = want - have
    log.info("%s %s 목표비중=%.0f%% 목표=%d주 보유=%d주 가격=%,.0f", strategy.name, symbol, weight * 100, want, have, price)
    if diff == 0:
        return None
    order = Order(symbol, "buy" if diff > 0 else "sell", abs(diff))
    equity = broker.cash() + have * price
    try:
        guard.check(order, price, equity)
    except RiskBlocked as e:
        log.warning("주문 차단: %s", e)
        return None
    order_id = broker.submit(order)
    log.info("주문 완료 %s %s %d주 (주문번호 %s)", order.side, symbol, order.qty, order_id)
    return order
