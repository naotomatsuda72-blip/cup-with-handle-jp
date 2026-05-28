#!/usr/bin/env python3
"""Render historical Cup with Handle candidates into one tabbed HTML file."""

from __future__ import annotations

import argparse
import re
from pathlib import Path

import pandas as pd

from charting import render_tabbed_monthly_charts
from detector import CupHandleCandidate, detect_latest_cup_with_handle
from scan_history import load_or_fetch_monthly


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--ticker", default="7203.T")
    parser.add_argument("--min-score", type=float, default=50.0)
    parser.add_argument("--limit", type=int, default=10)
    parser.add_argument(
        "--include-duplicates",
        action="store_true",
        help="Show repeated monthly signals for the same left/bottom/right pattern.",
    )
    args = parser.parse_args()

    monthly = load_or_fetch_monthly(args.ticker, refresh=False)
    candidates = collect_history_candidates(monthly, args.ticker, min_score=args.min_score)
    if not args.include_duplicates:
        candidates = unique_patterns(candidates)
    candidates = sorted(candidates, key=lambda item: item[0].score, reverse=True)[: args.limit]

    if not candidates:
        raise SystemExit(f"No historical candidates found for {args.ticker} at min_score={args.min_score}")

    tabs = []
    for candidate, window in candidates:
        label = (
            f"{candidate.latest_date} {candidate.status} "
            f"score {candidate.score:g}"
        )
        tabs.append((label, window, candidate))

    ticker_slug = slugify_ticker(args.ticker)
    output_path = PROJECT_ROOT / "reports" / "charts" / f"{ticker_slug}_history_tabs.html"
    render_tabbed_monthly_charts(tabs, args.ticker, output_path)

    print(f"ticker={args.ticker}")
    print(f"tabs={len(tabs)}")
    print(f"output=reports/charts/{ticker_slug}_history_tabs.html")
    return 0


def collect_history_candidates(
    monthly: pd.DataFrame,
    ticker: str,
    *,
    min_score: float,
) -> list[tuple[CupHandleCandidate, pd.DataFrame]]:
    results: list[tuple[CupHandleCandidate, pd.DataFrame]] = []
    for end_index in range(24, len(monthly)):
        window = monthly.iloc[: end_index + 1].copy()
        candidate = detect_latest_cup_with_handle(window, ticker)
        if candidate is None or candidate.score < min_score:
            continue
        results.append((candidate, window))
    return results


def unique_patterns(
    candidates: list[tuple[CupHandleCandidate, pd.DataFrame]]
) -> list[tuple[CupHandleCandidate, pd.DataFrame]]:
    best_by_pattern: dict[tuple[str, str, str], tuple[CupHandleCandidate, pd.DataFrame]] = {}
    for candidate, window in candidates:
        key = (candidate.left_peak_date, candidate.bottom_date, candidate.right_peak_date)
        current = best_by_pattern.get(key)
        if current is None or candidate.score > current[0].score:
            best_by_pattern[key] = (candidate, window)
    return list(best_by_pattern.values())


def slugify_ticker(ticker: str) -> str:
    return re.sub(r"[^A-Za-z0-9_-]+", "_", ticker).strip("_")


if __name__ == "__main__":
    raise SystemExit(main())
