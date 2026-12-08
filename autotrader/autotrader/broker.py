"""증권사 연결부.

전략·리스크 관리 코드는 Broker 인터페이스에만 의존한다. 그래서 증권사를 바꿀 때는
이 파일에 새 Broker 클래스 하나만 추가하면 된다.

- PaperBroker: 가상 계좌. 실제 주문 없이 로직을 점검할 때 쓴다.
- TossBroker: 토스증권 오픈 API 연결 자리. 공식 문서를 보고 채워야 한다
  (https://corp.tossinvest.com/ko/open-api). 블로그에 나온 주소를 추측해서 넣지 않는다.
"""
from __future__ import annotations

import os
from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class Order:
    symbol: str
    side: str  # "buy" | "sell"
    qty: int
    price: float | None = None  # None이면 시장가


class Broker(ABC):
    @abstractmethod
    def price(self, symbol: str) -> float: ...

    @abstractmethod
    def cash(self) -> float: ...

    @abstractmethod
    def position(self, symbol: str) -> int: ...

    @abstractmethod
    def submit(self, order: Order) -> str:
        """주문을 넣고 주문번호를 돌려준다."""


class PaperBroker(Broker):
    """메모리 안에서만 체결되는 가상 계좌."""

    def __init__(self, cash: float, prices: dict[str, float], fee: float = 0.00015):
        self._cash = cash
        self._prices = dict(prices)
        self._pos: dict[str, int] = {}
        self.fee = fee
        self.history: list[Order] = []

    def set_price(self, symbol: str, price: float) -> None:
        self._prices[symbol] = price

    def price(self, symbol: str) -> float:
        return self._prices[symbol]

    def cash(self) -> float:
        return self._cash

    def position(self, symbol: str) -> int:
        return self._pos.get(symbol, 0)

    def submit(self, order: Order) -> str:
        px = order.price or self.price(order.symbol)
        amount = px * order.qty
        if order.side == "buy":
            total = amount * (1 + self.fee)
            if total > self._cash:
                raise ValueError("현금 부족")
            self._cash -= total
            self._pos[order.symbol] = self.position(order.symbol) + order.qty
        else:
            if order.qty > self.position(order.symbol):
                raise ValueError("보유 수량 부족")
            self._cash += amount * (1 - self.fee)
            self._pos[order.symbol] -= order.qty
        self.history.append(order)
        return f"paper-{len(self.history)}"


class TossBroker(Broker):
    """토스증권 오픈 API. 키는 코드에 쓰지 말고 환경 변수로만 넘긴다.

    TOSS_CLIENT_ID, TOSS_CLIENT_SECRET, TOSS_ACCOUNT_NO
    """

    def __init__(self) -> None:
        self.client_id = os.environ.get("TOSS_CLIENT_ID")
        self.client_secret = os.environ.get("TOSS_CLIENT_SECRET")
        self.account = os.environ.get("TOSS_ACCOUNT_NO")
        if not (self.client_id and self.client_secret and self.account):
            raise RuntimeError("TOSS_CLIENT_ID / TOSS_CLIENT_SECRET / TOSS_ACCOUNT_NO 환경 변수를 설정하세요.")

    def _todo(self):
        raise NotImplementedError("토스증권 API 키 발급 후 공식 문서 기준으로 구현 예정")

    def price(self, symbol: str) -> float:
        self._todo()

    def cash(self) -> float:
        self._todo()

    def position(self, symbol: str) -> int:
        self._todo()

    def submit(self, order: Order) -> str:
        self._todo()
