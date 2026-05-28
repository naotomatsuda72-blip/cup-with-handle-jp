"""Heuristic Cup with Handle detector for monthly OHLCV data."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path

import pandas as pd


@dataclass(frozen=True)
class CupHandleCandidate:
    ticker: str
    status: str
    score: float
    left_peak_date: str
    bottom_date: str
    right_peak_date: str
    handle_low_date: str
    latest_date: str
    left_peak_price: float
    bottom_price: float
    right_peak_price: float
    handle_low_price: float
    latest_close: float
    neckline_price: float
    cup_depth_pct: float
    handle_depth_pct: float
    cup_months: int
    handle_months: int
    volume_ratio: float | None

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


CANDIDATE_COLUMNS = list(CupHandleCandidate.__dataclass_fields__.keys())


def detect_latest_cup_with_handle(
    monthly: pd.DataFrame,
    ticker: str,
    *,
    min_cup_months: int = 18,
    max_cup_months: int = 180,
    max_handle_months: int = 18,
) -> CupHandleCandidate | None:
    """Detect the best current Cup with Handle candidate in monthly data.

    This first version is intentionally heuristic. It focuses on patterns whose
    handle or breakout is near the latest monthly bar.
    """
    data = monthly.dropna(subset=["High", "Low", "Close"]).copy()
    if len(data) < min_cup_months + 4:
        return None

    latest_idx = len(data) - 1
    candidates: list[CupHandleCandidate] = []

    first_right_idx = max(min_cup_months, latest_idx - max_handle_months)
    for right_idx in range(first_right_idx, latest_idx):
        handle = data.iloc[right_idx + 1 : latest_idx + 1]
        if handle.empty:
            continue

        if not _is_local_high(data, right_idx):
            continue

        for left_idx in range(max(0, right_idx - max_cup_months), right_idx - min_cup_months + 1):
            if not _is_local_high(data, left_idx):
                continue

            cup = data.iloc[left_idx : right_idx + 1]
            if len(cup) < min_cup_months:
                continue

            left_peak_price = float(data["High"].iloc[left_idx])
            right_peak_price = float(data["High"].iloc[right_idx])
            peak_price = min(left_peak_price, right_peak_price)
            neckline_price = (left_peak_price + right_peak_price) / 2

            if peak_price <= 0:
                continue

            bottom_offset = int(cup["Low"].argmin())
            bottom_idx = left_idx + bottom_offset
            if bottom_idx <= left_idx + 2 or bottom_idx >= right_idx - 2:
                continue
            if not _has_rounded_bottom(data, left_idx, bottom_idx, right_idx, peak_price):
                continue

            bottom_price = float(data["Low"].iloc[bottom_idx])
            cup_depth_pct = (peak_price - bottom_price) / peak_price * 100
            peak_gap_pct = abs(left_peak_price - right_peak_price) / peak_price * 100

            if not 12 <= cup_depth_pct <= 50:
                continue
            if peak_gap_pct > 25:
                continue
            if _has_premature_breakout(data, bottom_idx, right_idx, neckline_price):
                continue

            handle_low_idx = right_idx + 1 + int(handle["Low"].argmin())
            handle_low_price = float(data["Low"].iloc[handle_low_idx])
            handle_depth_pct = (neckline_price - handle_low_price) / neckline_price * 100
            cup_mid_price = bottom_price + (peak_price - bottom_price) / 2

            if handle_low_price < cup_mid_price:
                continue
            if not 0 <= handle_depth_pct <= 15:
                continue
            if latest_close_breaks_handle(data, latest_idx, handle_low_price):
                continue

            latest_close = float(data["Close"].iloc[latest_idx])
            latest_volume = float(data["Volume"].iloc[latest_idx]) if "Volume" in data else None
            avg_volume = (
                float(data["Volume"].iloc[max(0, latest_idx - 6) : latest_idx].mean())
                if "Volume" in data and latest_idx > 0
                else None
            )
            volume_ratio = (
                latest_volume / avg_volume if latest_volume is not None and avg_volume and avg_volume > 0 else None
            )

            if latest_close >= neckline_price * 1.01:
                status = "breakout_confirmed"
            elif latest_close >= neckline_price * 0.95:
                status = "near_breakout"
            else:
                status = "handle_forming"

            score = _score_candidate(
                cup_depth_pct=cup_depth_pct,
                handle_depth_pct=handle_depth_pct,
                peak_gap_pct=peak_gap_pct,
                handle_months=latest_idx - right_idx,
                volume_ratio=volume_ratio,
                status=status,
            )

            candidates.append(
                CupHandleCandidate(
                    ticker=ticker,
                    status=status,
                    score=round(score, 1),
                    left_peak_date=_date_str(data.index[left_idx]),
                    bottom_date=_date_str(data.index[bottom_idx]),
                    right_peak_date=_date_str(data.index[right_idx]),
                    handle_low_date=_date_str(data.index[handle_low_idx]),
                    latest_date=_date_str(data.index[latest_idx]),
                    left_peak_price=round(left_peak_price, 4),
                    bottom_price=round(bottom_price, 4),
                    right_peak_price=round(right_peak_price, 4),
                    handle_low_price=round(handle_low_price, 4),
                    latest_close=round(latest_close, 4),
                    neckline_price=round(neckline_price, 4),
                    cup_depth_pct=round(cup_depth_pct, 2),
                    handle_depth_pct=round(handle_depth_pct, 2),
                    cup_months=right_idx - left_idx + 1,
                    handle_months=latest_idx - right_idx,
                    volume_ratio=round(volume_ratio, 2) if volume_ratio is not None else None,
                )
            )

    if not candidates:
        return None
    return max(candidates, key=lambda candidate: candidate.score)


def save_candidate_csv(candidate: CupHandleCandidate | None, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = [candidate.to_dict()] if candidate else []
    pd.DataFrame(rows, columns=CANDIDATE_COLUMNS).to_csv(path, index=False)


def _score_candidate(
    *,
    cup_depth_pct: float,
    handle_depth_pct: float,
    peak_gap_pct: float,
    handle_months: int,
    volume_ratio: float | None,
    status: str,
) -> float:
    score = 40.0
    score += max(0.0, 25.0 - abs(cup_depth_pct - 25.0) * 1.2)
    score += max(0.0, 20.0 - abs(handle_depth_pct - 8.0) * 2.0)
    score += max(0.0, 12.0 - peak_gap_pct * 0.6)
    score += max(0.0, 8.0 - abs(handle_months - 4) * 1.2)

    if status == "near_breakout":
        score += 6.0
    elif status == "breakout_confirmed":
        score += 8.0
        if volume_ratio is not None and volume_ratio >= 1.2:
            score += 6.0

    return min(score, 100.0)


def _date_str(value: object) -> str:
    return pd.Timestamp(value).date().isoformat()


def _is_local_high(data: pd.DataFrame, index: int, window: int = 2) -> bool:
    start = max(0, index - window)
    end = min(len(data), index + window + 1)
    value = float(data["High"].iloc[index])
    return value >= float(data["High"].iloc[start:end].max())


def _has_rounded_bottom(
    data: pd.DataFrame,
    left_idx: int,
    bottom_idx: int,
    right_idx: int,
    peak_price: float,
) -> bool:
    bottom_price = float(data["Low"].iloc[bottom_idx])
    if peak_price <= bottom_price:
        return False

    cup_height = peak_price - bottom_price
    bottom_zone = bottom_price + cup_height * 0.25
    lows = data["Low"].iloc[left_idx : right_idx + 1]
    months_near_bottom = int((lows <= bottom_zone).sum())

    left_months = bottom_idx - left_idx
    right_months = right_idx - bottom_idx
    balance = min(left_months, right_months) / max(left_months, right_months)

    return months_near_bottom >= 3 and balance >= 0.25


def _has_premature_breakout(
    data: pd.DataFrame,
    bottom_idx: int,
    right_idx: int,
    neckline_price: float,
    tolerance: float = 1.0,
) -> bool:
    """Reject cups that already broke well above the neckline before the right peak."""
    if right_idx - bottom_idx <= 2:
        return False
    recovery = data["High"].iloc[bottom_idx + 1 : right_idx]
    return bool((recovery > neckline_price * tolerance).any())


def latest_close_breaks_handle(data: pd.DataFrame, latest_idx: int, handle_low_price: float) -> bool:
    latest_close = float(data["Close"].iloc[latest_idx])
    return latest_close < handle_low_price * 0.97
