"""거래 비용 설정.

수수료·세금은 증권사와 시기에 따라 바뀐다. 실제 계좌를 연결하기 전에
토스증권 앱의 수수료 안내와 현행 세법으로 꼭 다시 확인할 것.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Costs:
    commission: float  # 매수·매도 각각 부과 (비율)
    sell_tax: float  # 매도 시에만 부과 (증권거래세 등)
    slippage: float  # 주문가와 체결가 차이 추정치 (매수·매도 각각)

    @property
    def buy(self) -> float:
        return self.commission + self.slippage

    @property
    def sell(self) -> float:
        return self.commission + self.sell_tax + self.slippage


# 국내 주식: 증권거래세 0.20%(2026년 코스피 기준, 농특세 포함) — 확인 필요
KR_STOCK = Costs(commission=0.00015, sell_tax=0.0020, slippage=0.0005)
# 국내 ETF: 매도 시 증권거래세 없음
KR_ETF = Costs(commission=0.00015, sell_tax=0.0, slippage=0.0005)
# 미국 주식: 해외주식 수수료 0.1% 가정, 환전 비용·양도소득세(연 250만원 초과분 22%)는 별도
US_STOCK = Costs(commission=0.001, sell_tax=0.0, slippage=0.0005)

ZERO = Costs(0.0, 0.0, 0.0)
