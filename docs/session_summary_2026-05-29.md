# 作業まとめ 2026-05-29

## プロジェクト概要

日本株の月足チャートからCup with Handle候補を自動検出するプロトタイプ。最終的には全銘柄スキャン、銘柄検索、Discord通知まで拡張する想定。現段階では、検出ロジックの精度検証を優先している。

## 現在の公開URL

GitHub Pagesで、トヨタ自動車 `7203.T` の過去候補チャート上位5件を共有中。

- 公開URL: https://naotomatsuda72-blip.github.io/cup-with-handle-jp/
- GitHub repo: https://github.com/naotomatsuda72-blip/cup-with-handle-jp

## 現在のローカル作業場所

```bash
cd /Users/naotomatsuda/Desktop/cup-with-handle-jp
```

## 実装済み

- `yfinance` で日本株の全期間日足を取得
- `Adj Close / Close` の係数で調整済みOHLCVを生成
- 調整済み日足から月足OHLCVを生成
- 未確定月を除外した確定月足を判定に使用
- Cup with Handle候補をスコア化
- 候補チャートをPlotly HTMLで表示
- 過去月末ごとの履歴スキャン
- 過去Yes候補を同一HTML内のタブで表示
- 20〜30銘柄検証用のサンプル銘柄CSV
- GitHub Pages公開

## 主要ファイル

- `src/market_data.py`: yfinance取得、調整済みOHLCV、月足変換
- `src/detector.py`: Cup with Handle検出ロジック
- `src/charting.py`: Plotlyチャート生成、タブ付きHTML生成
- `src/run_one_ticker.py`: 1銘柄の取得・判定・チャート生成
- `src/scan_history.py`: 1銘柄の過去月末履歴スキャン
- `src/render_history_tabs.py`: 過去候補をタブ付きHTMLで表示
- `src/scan_tickers.py`: 複数銘柄の最新候補スキャン
- `data/tickers_sample.csv`: 30銘柄の検証用リスト
- `docs/development_rules.md`: コード変更時のレビュー必須ルール
- `docs/data_source_comparison.md`: yfinance / 株探 / J-Quants比較
- `docs/requirements.md`: 要件メモ

## 現在の判定条件

暫定条件:

- 基本時間軸: 月足
- 対象範囲: 取得できる全期間チャート
- 価格系列: 調整済みOHLCV
- カップ期間: 18か月以上
- カップ深さ: 12〜50%
- 左右高値差: 25%以内
- 底値圏滞在: 3か月以上
- ハンドル深さ: 15%以内
- ハンドル位置: カップ上半分
- カップ形成中に右高値前でネックラインを上抜けた場合は除外
- 最新終値がハンドル安値を大きく割り込んだ場合は除外

ステータス:

- `handle_forming`: ハンドル形成中
- `near_breakout`: ネックライン接近
- `breakout_confirmed`: ネックライン上抜け確定

履歴確認では、現時点で `score >= 50` をYes候補として表示している。

## 今日の重要な精度調整

トヨタの履歴候補を目視しながら、以下を修正した。

1. カップ形成中に株価がネックラインを上抜けている候補を除外
   - 例: 2016-10の高スコア候補は除外された

2. 月足カップ期間の下限を12か月から18か月へ変更
   - 短すぎて見た目が他と違う候補を減らすため

3. ハンドル深さ上限を22%から15%へ変更
   - ハンドルとして深すぎる押しを除外するため

これにより、問題視した古い候補:

- 2004-02-29
- 2012-12-31
- 2016-10-31

は除外済み。

## データソース方針

現段階:

- 検出ロジック検証: `yfinance`
- 目視確認: 株探
- 本番運用候補: J-Quants

依頼人は、より正確性の高い長期データを求めている。今後確認すべき点:

- 必要な長期範囲: 10年 / 20年 / 上場来 / 1990年以降など
- 調整済み株価の定義
- 上場廃止銘柄を含めるか
- 予算感
- J-Quants Premiumで足りるか、JPX有料ヒストリカル / QUICK / Nikkei NEEDS等が必要か

## 共有用資料

作成済み:

- Cup with Handle判定基準の1枚画像
- Yahoo Finance / 株探 / J-Quants比較の1枚画像
- `docs/data_source_comparison.md`

画像はローカル生成済みだが、GitHub Pagesにはまだ載せていない。必要なら次回、公開ページに画像リンクを追加する。

## 開発ルール

コードを作成・修正するたび、必ずレビューエージェントを通す。

基本フロー:

```text
実装 → 構文チェック/動作確認 → レビューエージェント → 指摘反映 → 必要なら再レビュー → 完了報告
```

レビューエージェントにはコード編集させず、指摘のみ返してもらう。

## 明日の再開候補

優先順:

1. GitHub Pagesの公開ページに、判定基準画像とデータソース比較画像を追加する
2. トヨタの上位5候補を依頼人に送って、目視評価をもらう
3. 目視評価をもとに検出条件を調整する
4. 他銘柄でも履歴タブHTMLを生成する
5. 複数銘柄の履歴候補をまとめるUI/HTMLを検討する
6. 長期・高精度データソースの要件を依頼人に確認する

## よく使うコマンド

1銘柄最新チャート:

```bash
.venv/bin/python src/run_one_ticker.py --ticker 7203.T
open reports/charts/7203_T_monthly.html
```

トヨタ履歴候補CSV:

```bash
.venv/bin/python src/scan_history.py --ticker 7203.T --min-score 50
open reports/history/7203_T_history_candidates.csv
```

トヨタ履歴候補タブHTML:

```bash
.venv/bin/python src/render_history_tabs.py --ticker 7203.T --min-score 50 --limit 5
open reports/charts/7203_T_history_tabs.html
```

30銘柄最新スキャン:

```bash
.venv/bin/python src/scan_tickers.py --tickers data/tickers_sample.csv
open reports/detections/latest_candidates.csv
```

GitHub Pages用トップページ更新:

```bash
cp reports/charts/7203_T_history_tabs.html index.html
git add .
git commit -m "Update published Toyota candidate charts"
git push
```

## 注意

- `.venv/`、`data/raw/`、`data/processed/`、`reports/detections/`、`reports/history/` はGit管理対象外。
- GitHub Pages公開用トップは `index.html`。
- yfinanceは検証用。長期・高精度の本番データとしてはJ-Quantsや有料データを検討する。
