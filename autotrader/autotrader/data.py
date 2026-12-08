"""시세 데이터 불러오기.

- 국내 종목(6자리 숫자 코드): FinanceDataReader (네이버 차트)
- 미국 종목(영문 티커): yfinance (야후 파이낸스)

받아온 데이터는 data_cache/ 폴더에 CSV로 저장해서 다음 실행 때 재사용한다.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

CACHE_DIR = Path(__file__).resolve().parent.parent / "data_cache"
COLUMNS = ["Open", "High", "Low", "Close", "Volume"]


def is_korean(symbol: str) -> bool:
    return symbol.isdigit() and len(symbol) == 6


def _fetch(symbol: str, start: str) -> pd.DataFrame:
    if is_korean(symbol):
        import FinanceDataReader as fdr

        df = fdr.DataReader(symbol, start)
    else:
        import yfinance as yf

        df = yf.download(symbol, start=start, progress=False, auto_adjust=True)
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
    if df.empty:
        raise RuntimeError(f"{symbol} 시세를 받지 못했습니다.")
    df = df[COLUMNS].astype(float)
    df.index = pd.to_datetime(df.index).tz_localize(None)
    df.index.name = "Date"
    # 거래정지일 등 시가가 0인 행은 제외
    return df[(df["Open"] > 0) & (df["Close"] > 0)]


def load_prices(symbol: str, start: str = "2016-01-01", refresh: bool = False) -> pd.DataFrame:
    CACHE_DIR.mkdir(exist_ok=True)
    path = CACHE_DIR / f"{symbol}_{start}.csv"
    if path.exists() and not refresh:
        return pd.read_csv(path, index_col="Date", parse_dates=True)
    df = _fetch(symbol, start)
    df.to_csv(path)
    return df
