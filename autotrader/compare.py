"""여러 전략을 여러 종목에 대해 백테스트로 비교한다.

사용법:
    python compare.py                       # 기본 종목들
    python compare.py 005930 AAPL --split 2023-01-01

결과: reports/ 폴더에 비교표(CSV)와 종목별 수익 곡선(PNG)
"""
from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from autotrader.backtest import compare, strategy_returns
from autotrader.costs import KR_ETF, KR_STOCK, US_STOCK
from autotrader.data import is_korean, load_prices
from autotrader.strategies import default_strategies

DEFAULT = {
    "005930": ("삼성전자", KR_STOCK),
    "000660": ("SK하이닉스", KR_STOCK),
    "035420": ("NAVER", KR_STOCK),
    "069500": ("KODEX 200", KR_ETF),
    "SPY": ("S&P500 ETF", US_STOCK),
    "QQQ": ("나스닥100 ETF", US_STOCK),
}
REPORT_DIR = Path(__file__).resolve().parent / "reports"

plt.rcParams["axes.unicode_minus"] = False
for font in ("NanumGothic", "AppleGothic", "Malgun Gothic", "Noto Sans CJK KR"):
    if any(font == f.name for f in matplotlib.font_manager.fontManager.ttflist):
        plt.rcParams["font.family"] = font
        break


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("symbols", nargs="*", default=list(DEFAULT))
    p.add_argument("--start", default="2016-01-01")
    p.add_argument("--split", default="2023-01-01", help="이 날짜 전후로 성과를 나눠서 본다(과최적화 점검)")
    p.add_argument("--refresh", action="store_true", help="캐시 무시하고 다시 받기")
    args = p.parse_args()

    REPORT_DIR.mkdir(exist_ok=True)
    strategies = default_strategies()
    tables = []
    for sym in args.symbols:
        name, costs = DEFAULT.get(sym, (sym, KR_STOCK if is_korean(sym) else US_STOCK))
        df = load_prices(sym, args.start, args.refresh)
        t = compare(df, strategies, costs, args.split)
        t.insert(0, "종목", f"{name}({sym})")
        tables.append(t)

        fig, ax = plt.subplots(figsize=(10, 5))
        for s in strategies:
            (1 + strategy_returns(df, s, costs)).cumprod().plot(ax=ax, label=s.name, logy=True)
        ax.axvline(pd.Timestamp(args.split), color="gray", ls="--", lw=1)
        ax.set_title(f"{name}({sym}) 전략별 자산 곡선 (로그, 비용 차감)")
        ax.legend(fontsize=8)
        fig.tight_layout()
        fig.savefig(REPORT_DIR / f"equity_{sym}.png", dpi=110)
        plt.close(fig)

    result = pd.concat(tables, ignore_index=True)
    result.to_csv(REPORT_DIR / "comparison.csv", index=False, encoding="utf-8-sig")

    # 화면 출력: 전체 구간만, 보기 좋게
    view = result[result["구간"] == "전체"].copy()
    for c in ["총수익률", "연수익률(CAGR)", "최대낙폭(MDD)", "보유일 비율", "승률(보유일)"]:
        view[c] = view[c].map(lambda v: f"{v:.1%}")
    view["샤프지수"] = view["샤프지수"].map(lambda v: f"{v:.2f}")
    pd.set_option("display.width", 200)
    print(view.drop(columns=["구간"]).to_string(index=False))

    # 종목을 통틀어 전략별 평균 (검증 후 구간)
    oos = result[result["구간"] == f"{args.split}~"]
    summary = oos.groupby("전략", sort=False)[["연수익률(CAGR)", "최대낙폭(MDD)", "샤프지수"]].mean()
    print(f"\n[{args.split} 이후 구간, 종목 평균]")
    print(summary.to_string(float_format=lambda v: f"{v:.2f}"))
    print(f"\n저장 위치: {REPORT_DIR}")


if __name__ == "__main__":
    main()
