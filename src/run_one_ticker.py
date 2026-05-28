#!/usr/bin/env python3
"""Fetch one Japanese stock and render a full-period monthly chart."""

from __future__ import annotations

import argparse
import re
from pathlib import Path

from charting import render_monthly_candlestick
from detector import detect_latest_cup_with_handle, save_candidate_csv
from market_data import adjusted_ohlcv, confirmed_monthly_bars, daily_to_monthly, fetch_daily_history, save_price_csv


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--ticker",
        default="7203.T",
        help="Yahoo Finance ticker symbol. Japanese stocks use the .T suffix.",
    )
    args = parser.parse_args()

    ticker_slug = slugify_ticker(args.ticker)
    daily = fetch_daily_history(args.ticker)
    adjusted_daily = adjusted_ohlcv(daily)
    monthly = daily_to_monthly(adjusted_daily)
    confirmed_monthly = confirmed_monthly_bars(monthly)
    candidate = detect_latest_cup_with_handle(confirmed_monthly, args.ticker)

    save_price_csv(daily, PROJECT_ROOT / "data" / "raw" / f"{ticker_slug}_daily.csv")
    save_price_csv(adjusted_daily, PROJECT_ROOT / "data" / "processed" / f"{ticker_slug}_daily_adjusted.csv")
    save_price_csv(monthly, PROJECT_ROOT / "data" / "processed" / f"{ticker_slug}_monthly.csv")
    save_price_csv(
        confirmed_monthly,
        PROJECT_ROOT / "data" / "processed" / f"{ticker_slug}_monthly_confirmed.csv",
    )
    save_candidate_csv(
        candidate,
        PROJECT_ROOT / "reports" / "detections" / f"{ticker_slug}_latest_candidate.csv",
    )
    render_monthly_candlestick(
        confirmed_monthly,
        args.ticker,
        PROJECT_ROOT / "reports" / "charts" / f"{ticker_slug}_monthly.html",
        candidate,
    )

    print(f"ticker={args.ticker}")
    print(f"daily_rows={len(daily)}")
    print(f"monthly_rows={len(monthly)}")
    print(f"confirmed_monthly_rows={len(confirmed_monthly)}")
    print(f"first_month={confirmed_monthly.index.min().date()}")
    print(f"last_confirmed_month={confirmed_monthly.index.max().date()}")
    if candidate:
        print(f"candidate_status={candidate.status}")
        print(f"candidate_score={candidate.score}")
        print(f"neckline_price={candidate.neckline_price}")
    else:
        print("candidate_status=none")
    print(f"chart=reports/charts/{ticker_slug}_monthly.html")
    return 0


def slugify_ticker(ticker: str) -> str:
    return re.sub(r"[^A-Za-z0-9_-]+", "_", ticker).strip("_")


if __name__ == "__main__":
    raise SystemExit(main())
