# Cup with Handle JP

日本株のCup with Handle候補を検出するためのプロトタイプ。

## Phase 1

1銘柄の全期間日足をyfinanceから取得し、調整済みOHLCVへ補正したうえで月足へ変換してチャートを出力する。

最新月が月末前の場合は未確定月として除外し、確定済み月足だけをCup with Handle判定に使う。

```bash
cd /Users/naotomatsuda/Desktop/cup-with-handle-jp
.venv/bin/python src/run_one_ticker.py --ticker 7203.T
open reports/charts/7203_T_monthly.html
```

## Phase 2

20〜30銘柄の検証リストを読み込み、各銘柄の最新Cup with Handle候補を一覧化する。

```bash
cd /Users/naotomatsuda/Desktop/cup-with-handle-jp
.venv/bin/python src/scan_tickers.py --tickers data/tickers_sample.csv --charts
open reports/detections/latest_candidates.csv
```

## Historical Scan

1銘柄について、過去の各月末時点でCup with Handle候補だったかを履歴スキャンする。

```bash
cd /Users/naotomatsuda/Desktop/cup-with-handle-jp
.venv/bin/python src/scan_history.py --ticker 7203.T --min-score 50
open reports/history/7203_T_history_candidates.csv
```

過去のYes候補を1つのHTML内のタブで確認する。

```bash
.venv/bin/python src/render_history_tabs.py --ticker 7203.T --min-score 50 --limit 10
open reports/charts/7203_T_history_tabs.html
```

## 開発ルール

コードを作成・修正するたびにレビューエージェントを通す。詳細は `docs/development_rules.md` を参照。

## GitHub Pages

現段階では、共有用の静的HTMLをGitHub Pagesで公開する。将来の銘柄検索つきWebアプリ本体は別URL/Vercelで運用する想定。

公開用トップページは `index.html`。

## 出力

- `data/raw/*_daily.csv`: yfinanceから取得した日足
- `data/processed/*_daily_adjusted.csv`: 調整済み日足OHLCV
- `data/processed/*_monthly.csv`: 調整済み月足OHLCV
- `data/processed/*_monthly_confirmed.csv`: 未確定月を除外した判定用月足OHLCV
- `reports/charts/*_monthly.html`: 全期間の月足チャート
- `reports/detections/*_latest_candidate.csv`: 暫定Cup with Handle候補
