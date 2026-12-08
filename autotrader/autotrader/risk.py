"""주문 전에 반드시 거치는 안전장치.

1. 비상 정지: STOP 파일이 있으면 모든 주문 거부
2. 1회 주문 금액 상한
3. 하루 손실 한도: 장 시작 대비 평가금액이 한도 이상 줄면 그날 신규 매수 중단
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .broker import Order

STOP_FILE = Path(__file__).resolve().parent.parent / "STOP"


class RiskBlocked(Exception):
    pass


@dataclass
class RiskGuard:
    max_order_amount: float = 1_000_000  # 1회 주문 최대 100만원
    daily_loss_limit: float = 0.03  # 하루 -3%면 매수 중단
    start_equity: float | None = None
    stop_file: Path = STOP_FILE

    def start_day(self, equity: float) -> None:
        self.start_equity = equity

    def check(self, order: Order, price: float, equity: float) -> None:
        if self.stop_file.exists():
            raise RiskBlocked(f"비상 정지 파일이 있습니다: {self.stop_file}")
        amount = price * order.qty
        if amount > self.max_order_amount:
            raise RiskBlocked(f"1회 주문 한도 초과: {amount:,.0f} > {self.max_order_amount:,.0f}")
        if order.side == "buy" and self.start_equity:
            loss = 1 - equity / self.start_equity
            if loss >= self.daily_loss_limit:
                raise RiskBlocked(f"하루 손실 한도 도달: -{loss:.1%}")
