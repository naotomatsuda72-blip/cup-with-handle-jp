"""Market data utilities for the Cup with Handle scanner."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import yfinance as yf


OHLCV_COLUMNS = ["Open", "High", "Low", "Close", "Adj Close", "Volume"]


def fetch_daily_history(ticker: str) -> pd.DataFrame:
    """Fetch full available daily OHLCV history from Yahoo Finance."""
    data = yf.download(
        ticker,
        period="max",
        interval="1d",
        auto_adjust=False,
        progress=False,
        threads=False,
    )
    if data.empty:
        raise ValueError(f"No price data returned for {ticker}")

    if isinstance(data.columns, pd.MultiIndex):
        data.columns = data.columns.get_level_values(0)

    data = data.loc[:, [column for column in OHLCV_COLUMNS if column in data.columns]]
    data = data.dropna(subset=["Open", "High", "Low", "Close"])
    data.index = pd.to_datetime(data.index)
    data.index.name = "Date"
    return data


def daily_to_monthly(daily: pd.DataFrame) -> pd.DataFrame:
    """Convert daily OHLCV data to monthly OHLCV bars."""
    aggregations = {
        "Open": "first",
        "High": "max",
        "Low": "min",
        "Close": "last",
        "Volume": "sum",
    }
    if "Adj Close" in daily.columns:
        aggregations["Adj Close"] = "last"

    monthly = daily.resample("ME").agg(aggregations)
    monthly = monthly.dropna(subset=["Open", "High", "Low", "Close"])
    monthly.index.name = "Date"
    return monthly


def adjusted_ohlcv(daily: pd.DataFrame) -> pd.DataFrame:
    """Create split/dividend-adjusted OHLCV using Adj Close as the factor."""
    required = {"Open", "High", "Low", "Close", "Adj Close"}
    if not required.issubset(daily.columns):
        return daily.copy()

    adjusted = daily.copy()
    factor = adjusted["Adj Close"] / adjusted["Close"]
    for column in ["Open", "High", "Low", "Close"]:
        adjusted[column] = adjusted[column] * factor
    return adjusted


def confirmed_monthly_bars(monthly: pd.DataFrame, as_of: pd.Timestamp | None = None) -> pd.DataFrame:
    """Drop the current incomplete month from monthly bars."""
    if monthly.empty:
        return monthly
    as_of = pd.Timestamp.today().normalize() if as_of is None else pd.Timestamp(as_of).normalize()
    current_month_end = as_of + pd.offsets.MonthEnd(0)
    if as_of < current_month_end:
        return monthly.loc[monthly.index < current_month_end].copy()
    return monthly.copy()


def save_price_csv(data: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    data.to_csv(path, index=True)
