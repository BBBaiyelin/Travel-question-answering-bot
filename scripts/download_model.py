from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


RECOMMENDED_MODELS = {
    "qwen25_3b_instruct": "Qwen/Qwen2.5-3B-Instruct",
    "qwen25_7b_instruct": "Qwen/Qwen2.5-7B-Instruct",
    "qwen25_7b_awq": "Qwen/Qwen2.5-7B-Instruct-AWQ",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Download a Qwen model snapshot to a local folder.")
    parser.add_argument(
        "--model",
        default="qwen25_3b_instruct",
        choices=sorted(RECOMMENDED_MODELS),
        help="Shortcut key for the recommended official model.",
    )
    parser.add_argument(
        "--output-dir",
        default=str(PROJECT_ROOT / "models"),
        help="Directory where the model snapshot will be stored.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    model_id = RECOMMENDED_MODELS[args.model]
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    try:
        from huggingface_hub import snapshot_download
    except ImportError as exc:
        raise SystemExit("Please install requirements-local-model.txt first.") from exc

    local_path = snapshot_download(repo_id=model_id, local_dir=str(output_dir / args.model))
    meta = {"model_key": args.model, "model_id": model_id, "local_path": local_path}
    print(json.dumps(meta, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

