"""Chart rendering helpers."""

from __future__ import annotations

from html import escape
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from detector import CupHandleCandidate


def render_monthly_candlestick(
    monthly: pd.DataFrame,
    ticker: str,
    output_path: Path,
    candidate: CupHandleCandidate | None = None,
) -> None:
    """Render a full-period monthly candlestick chart to an HTML file."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    figure = build_monthly_figure(monthly, ticker, candidate)
    figure.write_html(output_path, include_plotlyjs="cdn")


def build_monthly_figure(
    monthly: pd.DataFrame,
    ticker: str,
    candidate: CupHandleCandidate | None = None,
) -> go.Figure:
    """Build a monthly candlestick figure."""
    has_volume = "Volume" in monthly.columns
    figure = make_subplots(
        rows=2 if has_volume else 1,
        cols=1,
        shared_xaxes=True,
        row_heights=[0.75, 0.25] if has_volume else [1.0],
        vertical_spacing=0.03,
    )
    figure.add_trace(
        go.Candlestick(
            x=monthly.index,
            open=monthly["Open"],
            high=monthly["High"],
            low=monthly["Low"],
            close=monthly["Close"],
            name="Monthly OHLC",
            increasing_line_color="#22c55e",
            decreasing_line_color="#ef4444",
        ),
        row=1,
        col=1,
    )

    if has_volume:
        figure.add_trace(
            go.Bar(
                x=monthly.index,
                y=monthly["Volume"],
                name="Volume",
                marker_color="rgba(148, 163, 184, 0.35)",
            ),
            row=2,
            col=1,
        )

    if candidate is not None:
        _add_candidate_overlay(figure, candidate)

    figure.update_layout(
        title=f"{ticker} Full-period Monthly Chart"
        + (f" | {candidate.status} score={candidate.score}" if candidate else ""),
        template="plotly_dark",
        height=820,
        xaxis_title="Date",
        yaxis_title="Price",
        xaxis_rangeslider_visible=False,
        legend={"orientation": "h", "y": 1.02, "x": 0},
        margin={"l": 56, "r": 64, "t": 72, "b": 48},
    )
    return figure


def render_tabbed_monthly_charts(
    tabs: list[tuple[str, pd.DataFrame, CupHandleCandidate]],
    ticker: str,
    output_path: Path,
) -> None:
    """Render multiple candidate charts into one tabbed HTML page."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    tab_buttons: list[str] = []
    tab_panels: list[str] = []

    for index, (label, monthly, candidate) in enumerate(tabs):
        figure = build_monthly_figure(monthly, f"{ticker} {label}", candidate)
        plot_html = figure.to_html(
            full_html=False,
            include_plotlyjs="cdn" if index == 0 else False,
            div_id=f"chart-{index}",
        )
        active_class = " active" if index == 0 else ""
        display = "block" if index == 0 else "none"
        tab_buttons.append(
            f'<button class="tab-button{active_class}" data-tab="tab-{index}">{escape(label)}</button>'
        )
        tab_panels.append(
            f'<section id="tab-{index}" class="tab-panel" style="display: {display};">{plot_html}</section>'
        )

    html = f"""<!doctype html>
<html lang="ja">
<head>
  <meta charset="utf-8">
  <title>{escape(ticker)} historical Cup with Handle candidates</title>
  <style>
    body {{
      margin: 0;
      background: #111827;
      color: #e5e7eb;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    }}
    header {{
      padding: 16px 20px 10px;
      border-bottom: 1px solid #273244;
    }}
    h1 {{
      margin: 0 0 12px;
      font-size: 18px;
      font-weight: 650;
    }}
    .tabs {{
      display: flex;
      gap: 8px;
      overflow-x: auto;
      padding-bottom: 6px;
    }}
    .tab-button {{
      flex: 0 0 auto;
      border: 1px solid #334155;
      background: #1f2937;
      color: #cbd5e1;
      border-radius: 6px;
      padding: 8px 10px;
      cursor: pointer;
      font-size: 12px;
    }}
    .tab-button.active {{
      background: #0f766e;
      border-color: #14b8a6;
      color: #ffffff;
    }}
    .tab-panel {{
      padding: 0 10px 12px;
    }}
  </style>
</head>
<body>
  <header>
    <h1>{escape(ticker)} historical Cup with Handle candidates</h1>
    <nav class="tabs">
      {''.join(tab_buttons)}
    </nav>
  </header>
  <main>
    {''.join(tab_panels)}
  </main>
  <script>
    const buttons = document.querySelectorAll(".tab-button");
    const panels = document.querySelectorAll(".tab-panel");
    buttons.forEach((button) => {{
      button.addEventListener("click", () => {{
        buttons.forEach((item) => item.classList.remove("active"));
        panels.forEach((panel) => panel.style.display = "none");
        button.classList.add("active");
        document.getElementById(button.dataset.tab).style.display = "block";
        window.dispatchEvent(new Event("resize"));
      }});
    }});
  </script>
</body>
</html>
"""
    output_path.write_text(html, encoding="utf-8")


def _add_candidate_overlay(figure: go.Figure, candidate: CupHandleCandidate) -> None:
    key_dates = [
        candidate.left_peak_date,
        candidate.bottom_date,
        candidate.right_peak_date,
        candidate.handle_low_date,
        candidate.latest_date,
    ]
    key_prices = [
        candidate.left_peak_price,
        candidate.bottom_price,
        candidate.right_peak_price,
        candidate.handle_low_price,
        candidate.latest_close,
    ]
    key_labels = ["Left peak", "Cup bottom", "Right peak", "Handle low", "Latest"]

    figure.add_trace(
        go.Scatter(
            x=key_dates,
            y=key_prices,
            mode="lines+markers",
            name="Cup with Handle candidate",
            customdata=key_labels,
            hovertemplate="%{customdata}<br>%{x}<br>%{y:.2f}<extra></extra>",
            line={"color": "#facc15", "width": 2, "dash": "dot"},
            marker={"size": 9, "color": "#facc15"},
        ),
        row=1,
        col=1,
    )
    figure.add_shape(
        type="line",
        x0=candidate.left_peak_date,
        x1=candidate.latest_date,
        y0=candidate.neckline_price,
        y1=candidate.neckline_price,
        line={"color": "#38bdf8", "width": 2, "dash": "dash"},
    )
    figure.add_annotation(
        x=candidate.latest_date,
        y=candidate.neckline_price,
        text=f"Neckline: {candidate.neckline_price:g}",
        showarrow=False,
        xanchor="right",
        yanchor="bottom",
        yshift=10,
        font={"color": "#38bdf8"},
    )
    figure.add_annotation(
        x=candidate.bottom_date,
        y=candidate.bottom_price,
        text="Bottom",
        showarrow=True,
        arrowhead=2,
        ax=0,
        ay=42,
        bgcolor="rgba(15, 23, 42, 0.8)",
        bordercolor="rgba(250, 204, 21, 0.7)",
        font={"color": "#facc15", "size": 11},
    )
    figure.add_annotation(
        x=candidate.handle_low_date,
        y=candidate.handle_low_price,
        text="Handle low",
        showarrow=True,
        arrowhead=2,
        ax=48,
        ay=36,
        bgcolor="rgba(15, 23, 42, 0.8)",
        bordercolor="rgba(250, 204, 21, 0.7)",
        font={"color": "#facc15", "size": 11},
    )
