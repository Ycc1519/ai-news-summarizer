"""產生或檢查作品頁使用的真實模型輸出。

產生（需本機 Ollama）：uv run python scripts/generate_demo.py
檢查已保存的檔案：      uv run python scripts/generate_demo.py --check
"""

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import urlopen

from ai_news_summarizer import DEFAULT_MODEL, summarize

ROOT = Path(__file__).resolve().parent.parent
NEWS_FILE = ROOT / "scripts" / "demo_news.txt"
OUTPUT_FILE = ROOT / "docs" / "data" / "demo-summary.json"


def ollama_version() -> str:
    try:
        with urlopen("http://localhost:11434/api/version", timeout=10) as response:
            return json.load(response).get("version", "unknown")
    except Exception:
        return "unknown"


def generate(model: str) -> None:
    lines = NEWS_FILE.read_text(encoding="utf-8").strip().splitlines()
    news_title = lines[0].strip()
    news_body = "\n".join(lines[1:]).strip()
    print(f"使用 {model} 產生摘要……")
    result = summarize(f"{news_title}\n\n{news_body}", model)
    data = {
        "model": model,
        "ollama_version": ollama_version(),
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "generator": "scripts/generate_demo.py（呼叫 ai_news_summarizer.summarize）",
        "input": {"title": news_title, "body": news_body},
        "output": result,
    }
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_FILE.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"已保存：{OUTPUT_FILE.relative_to(ROOT)}")
    print(json.dumps(result, ensure_ascii=False, indent=2))


def check() -> None:
    """確認保存的模型輸出存在且格式正確，供 GitHub Actions 部署前檢查。"""
    data = json.loads(OUTPUT_FILE.read_text(encoding="utf-8"))
    output = data["output"]
    errors = []
    if not data.get("model") or not data.get("generated_at"):
        errors.append("缺少 model 或 generated_at")
    if not isinstance(output.get("title"), str) or not output["title"].strip():
        errors.append("標題為空")
    points = output.get("points")
    if not isinstance(points, list) or len(points) != 3 or not all(
        isinstance(p, str) and p.strip() for p in points
    ):
        errors.append("重點必須恰好三個且非空")
    summary = output.get("summary")
    if not isinstance(summary, str) or not summary.strip() or len(summary) > 100:
        errors.append("摘要必須非空且不超過 100 字")
    news = NEWS_FILE.read_text(encoding="utf-8").strip()
    if data["input"]["title"] not in news or data["input"]["body"] not in news:
        errors.append("保存的輸入與 scripts/demo_news.txt 不一致，請重新產生")
    if errors:
        for error in errors:
            print(f"錯誤：{error}", file=sys.stderr)
        raise SystemExit(1)
    print(f"模型輸出檢查通過（{data['model']}，{data['generated_at']}）")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--model", default=DEFAULT_MODEL, help="Ollama 模型名稱")
    parser.add_argument("--check", action="store_true", help="只檢查已保存的輸出")
    args = parser.parse_args()
    try:
        check() if args.check else generate(args.model)
    except ValueError as exc:
        print(f"錯誤：{exc}", file=sys.stderr)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
