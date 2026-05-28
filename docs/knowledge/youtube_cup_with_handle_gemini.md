# YouTube動画分析ナレッジ: Cup with Handle

## 状態

未分析。

Gemini APIにYouTube URLを直接渡して分析する前提で準備済み。ローカル環境に `GEMINI_API_KEY` または `GOOGLE_API_KEY` が見つからなかったため、このファイルにはまだ動画内容の抽出結果を反映していない。

## 対象動画

- https://youtu.be/eh9d_cRocc4
- https://youtu.be/5ZfredrJD-M

## 実行方法

```bash
cd /Users/naotomatsuda/Desktop/cup-with-handle-jp
GEMINI_API_KEY=... python3 src/analyze_youtube_with_gemini.py
```

## 取得したい観点

- Cup with Handleの定義と成立条件
- カップ部分の深さ、期間、左右高値差
- ハンドル部分の深さ、期間、位置
- 出来高の減少・増加条件
- ブレイクアウト判定
- 誤検知になりやすいチャート
- Python実装で特徴量化できる条件
