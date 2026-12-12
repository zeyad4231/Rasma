"""Run `understand` on a local page with your real key and print the PageContent as JSON.

Usage (from the repo root):
    uv run python scripts/try_understand.py evals/private/page.png
    uv run python scripts/try_understand.py evals/private/chapter.pdf --page 12
"""

import argparse
import sys
from pathlib import Path

from rasma.llm import LLM
from rasma.pipeline.ingest import ingest
from rasma.pipeline.understand import understand


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("path", type=Path, help="PDF, PNG, JPEG or WEBP file")
    parser.add_argument("--page", type=int, default=None, help="PDF page number (1-based)")
    args = parser.parse_args()

    sys.stdout.reconfigure(encoding="utf-8")  # Windows consoles default to cp1252
    page = ingest(args.path.read_bytes(), page=args.page)
    result = understand(page, LLM())
    print(result.parsed.model_dump_json(indent=2))
    print(
        f"\nmodel={result.model} tokens in/out={result.input_tokens}/{result.output_tokens} "
        f"cost=${result.cost_usd:.4f} latency={result.latency_ms} ms",
        file=sys.stderr,
    )


if __name__ == "__main__":
    main()
