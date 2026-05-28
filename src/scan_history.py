#!/usr/bin/env python3
"""Run historical month-end Cup with Handle detection for one ticker."""

from __future__ import annotations

import argparse
import re
from pathlib import Path

import pandas as pd

from detector import CANDIDATE_COLUMNS, detect_latest_cup_with_handle
from market_data import adjusted_ohlcv, confirmed_monthly_bars, daily_to_monthly, fetch_daily_history, save_price_csv


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--ticker", default="7203.T")
    parser.add_argument(
        "--min-score",
        type=float,
        default=50.0,
        help="Only keep historical candidates whose score is at least this value.",
    )
    parser.add_argument(
        "--refresh",
        action="store_true",
        help="Fetch data again instead of using cached monthly data when available.",
    )
    args = parser.parse_args()

    monthly = load_or_fetch_monthly(args.ticker, refresh=args.refresh)
    rows = scan_history(monthly, args.ticker, min_score=args.min_score)

    ticker_slug = slugify_ticker(args.ticker)
    output_path = PROJECT_ROOT / "reports" / "history" / f"{ticker_slug}_history_candidates.csv"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_columns = CANDIDATE_COLUMNS + ["signal_month", "months_available"]
    pd.DataFrame(rows, columns=output_columns).to_csv(output_path, index=False)

    print(f"ticker={args.ticker}")
    print(f"monthly_rows={len(monthly)}")
    print(f"history_candidates={len(rows)}")
    print(f"output=reports/history/{ticker_slug}_history_candidates.csv")
    return 0


def load_or_fetch_monthly(ticker: str, *, refresh: bool) -> pd.DataFrame:
    ticker_slug = slugify_ticker(ticker)
    cached_path = PROJECT_ROOT / "data" / "processed" / f"{ticker_slug}_monthly_confirmed.csv"
    if cached_path.exists() and not refresh:
        monthly = pd.read_csv(cached_path, parse_dates=["Date"]).set_index("Date")
        monthly.index.name = "Date"
        return monthly

    daily = fetch_daily_history(ticker)
    adjusted_daily = adjusted_ohlcv(daily)
    monthly = daily_to_monthly(adjusted_daily)
    confirmed_monthly = confirmed_monthly_bars(monthly)

    save_price_csv(daily, PROJECT_ROOT / "data" / "raw" / f"{ticker_slug}_daily.csv")
    save_price_csv(adjusted_daily, PROJECT_ROOT / "data" / "processed" / f"{ticker_slug}_daily_adjusted.csv")
    save_price_csv(monthly, PROJECT_ROOT / "data" / "processed" / f"{ticker_slug}_monthly.csv")
    save_price_csv(confirmed_monthly, cached_path)
    return confirmed_monthly


def scan_history(monthly: pd.DataFrame, ticker: str, *, min_score: float) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for end_index in range(24, len(monthly)):
        window = monthly.iloc[: end_index + 1]
        candidate = detect_latest_cup_with_handle(window, ticker)
        if candidate is None or candidate.score < min_score:
            continue

        row = candidate.to_dict()
        row["signal_month"] = window.index[-1].date().isoformat()
        row["months_available"] = len(window)
        rows.append(row)

    return rows


def slugify_ticker(ticker: str) -> str:
    return re.sub(r"[^A-Za-z0-9_-]+", "_", ticker).strip("_")


if __name__ == "__main__":
    raise SystemExit(main())
