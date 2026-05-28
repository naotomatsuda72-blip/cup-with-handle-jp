#!/usr/bin/env python3
"""Analyze public YouTube videos with Gemini and save a Markdown knowledge file."""

from __future__ import annotations

import argparse
import os
import subprocess
from pathlib import Path

from google import genai
from google.genai import types


DEFAULT_VIDEOS = [
    "https://youtu.be/eh9d_cRocc4",
    "https://youtu.be/5ZfredrJD-M",
]

DEFAULT_PROMPT = """\
You are supporting development of a Japanese stock chart scanner for the
Cup with Handle pattern.

Analyze the attached YouTube video directly. Extract only information useful
for building an automated detector.

Return Japanese Markdown with these sections:
- 動画概要
- Cup with Handleの判定条件
- チャート上の観察ポイント
- 数値化できるルール候補
- 出来高に関する条件
- ブレイクアウト判定
- 誤検知になりやすいケース
- Python実装に落とす場合の特徴量
- この動画から要件定義に追加すべきこと

When possible, include timestamps in MM:SS format. Do not give investment
advice. Treat this as technical research for pattern detection.
"""


def analyze_video(client: genai.Client, model: str, url: str) -> str:
    response = client.models.generate_content(
        model=model,
        contents=types.Content(
            parts=[
                types.Part(file_data=types.FileData(file_uri=url)),
                types.Part(text=DEFAULT_PROMPT),
            ]
        ),
    )
    return response.text or ""


def gcloud_config_value(key: str) -> str | None:
    try:
        result = subprocess.run(
            ["gcloud", "config", "get-value", key],
            check=False,
            capture_output=True,
            text=True,
        )
    except FileNotFoundError:
        return None
    value = result.stdout.strip()
    if not value or value == "(unset)":
        return None
    return value


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--model",
        default=os.environ.get("GEMINI_MODEL", "gemini-3.5-flash"),
        help="Gemini model name.",
    )
    parser.add_argument(
        "--output",
        default="/Users/naotomatsuda/Desktop/cup-with-handle-jp/docs/knowledge/youtube_cup_with_handle_gemini.md",
        help="Markdown output path.",
    )
    parser.add_argument(
        "--vertex",
        action="store_true",
        help="Use Vertex AI credentials instead of a Gemini API key.",
    )
    parser.add_argument(
        "--project",
        default=os.environ.get("GOOGLE_CLOUD_PROJECT") or gcloud_config_value("project"),
        help="Google Cloud project for Vertex AI.",
    )
    parser.add_argument(
        "--location",
        default=os.environ.get("GOOGLE_CLOUD_LOCATION", "global"),
        help="Google Cloud location for Vertex AI.",
    )
    parser.add_argument("urls", nargs="*", default=DEFAULT_VIDEOS)
    args = parser.parse_args()

    has_api_key = bool(os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY"))
    if not has_api_key and not args.vertex:
        raise SystemExit(
            "GEMINI_API_KEY or GOOGLE_API_KEY is required. "
            "Set it in the environment, or rerun with --vertex."
        )

    if args.vertex:
        if not args.project:
            raise SystemExit("--project is required when using --vertex.")
        client = genai.Client(vertexai=True, project=args.project, location=args.location)
    else:
        client = genai.Client()
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    sections = [
        "# YouTube動画分析ナレッジ: Cup with Handle",
        "",
        "Gemini APIにYouTube URLを直接渡して生成した分析メモ。",
        "",
        f"- Model: `{args.model}`",
        f"- Backend: `{'vertex' if args.vertex else 'gemini-api-key'}`",
        "",
    ]

    for index, url in enumerate(args.urls, start=1):
        sections.extend([f"## Video {index}", "", f"- URL: {url}", ""])
        sections.append(analyze_video(client, args.model, url).strip())
        sections.append("")

    output_path.write_text("\n".join(sections).rstrip() + "\n", encoding="utf-8")
    print(output_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
