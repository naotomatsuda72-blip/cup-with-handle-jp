#!/usr/bin/env python3
"""Scan multiple tickers for the latest Cup with Handle candidate."""

from __future__ import annotations

import argparse
import csv
import re
from pathlib import Path

import pandas as pd

from charting import render_monthly_candlestick
from detector import CANDIDATE_COLUMNS, detect_latest_cup_with_handle, save_candidate_csv
from market_data import adjusted_ohlcv, confirmed_monthly_bars, daily_to_monthly, fetch_daily_history, save_price_csv


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--tickers",
        default=str(PROJECT_ROOT / "data" / "tickers_sample.csv"),
        help="CSV with ticker,name,memo columns.",
    )
    parser.add_argument(
        "--charts",
        action="store_true",
        help="Render an HTML chart for each scanned ticker.",
    )
    args = parser.parse_args()

    rows = load_tickers(Path(args.tickers))
    results: list[dict[str, object]] = []

    for index, row in enumerate(rows, start=1):
        ticker = row["ticker"]
        name = row.get("name", "")
        print(f"[{index}/{len(rows)}] scanning {ticker} {name}")
        result = scan_one(ticker, name, row.get("memo", ""), render_chart=args.charts)
        results.append(result)

    output_path = PROJECT_ROOT / "reports" / "detections" / "latest_candidates.csv"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(results).to_csv(output_path, index=False)

    matched = sum(1 for result in results if result["status"] != "none")
    print(f"scanned={len(results)}")
    print(f"matched={matched}")
    print("output=reports/detections/latest_candidates.csv")
    return 0


def load_tickers(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        rows = [dict(row) for row in reader if row.get("ticker")]
    if not rows:
        raise ValueError(f"No tickers found in {path}")
    return rows


def scan_one(ticker: str, name: str, memo: str, *, render_chart: bool) -> dict[str, object]:
    ticker_slug = slugify_ticker(ticker)
    base_row: dict[str, object] = {"ticker": ticker, "name": name, "memo": memo, "error": ""}

    try:
        daily = fetch_daily_history(ticker)
        adjusted_daily = adjusted_ohlcv(daily)
        monthly = daily_to_monthly(adjusted_daily)
        confirmed_monthly = confirmed_monthly_bars(monthly)
        candidate = detect_latest_cup_with_handle(confirmed_monthly, ticker)

        save_price_csv(daily, PROJECT_ROOT / "data" / "raw" / f"{ticker_slug}_daily.csv")
        save_price_csv(
            adjusted_daily,
            PROJECT_ROOT / "data" / "processed" / f"{ticker_slug}_daily_adjusted.csv",
        )
        save_price_csv(monthly, PROJECT_ROOT / "data" / "processed" / f"{ticker_slug}_monthly.csv")
        save_price_csv(
            confirmed_monthly,
            PROJECT_ROOT / "data" / "processed" / f"{ticker_slug}_monthly_confirmed.csv",
        )
        save_candidate_csv(
            candidate,
            PROJECT_ROOT / "reports" / "detections" / f"{ticker_slug}_latest_candidate.csv",
        )

        if render_chart:
            render_monthly_candlestick(
                confirmed_monthly,
                ticker,
                PROJECT_ROOT / "reports" / "charts" / f"{ticker_slug}_monthly.html",
                candidate,
            )

        candidate_row = candidate.to_dict() if candidate else none_candidate_row(ticker)
        candidate_row.update(base_row)
        candidate_row["daily_rows"] = len(daily)
        candidate_row["monthly_rows"] = len(monthly)
        candidate_row["confirmed_monthly_rows"] = len(confirmed_monthly)
        return candidate_row
    except Exception as exc:
        error_row = none_candidate_row(ticker)
        error_row.update(base_row)
        error_row["error"] = str(exc)
        return error_row


def none_candidate_row(ticker: str) -> dict[str, object]:
    row = {column: "" for column in CANDIDATE_COLUMNS}
    row["ticker"] = ticker
    row["status"] = "none"
    row["score"] = 0
    return row


def slugify_ticker(ticker: str) -> str:
    return re.sub(r"[^A-Za-z0-9_-]+", "_", ticker).strip("_")


if __name__ == "__main__":
    raise SystemExit(main())
