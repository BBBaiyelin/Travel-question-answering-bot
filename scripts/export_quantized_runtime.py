from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Create a quantized runtime manifest for a local base model and optional LoRA adapter."
    )
    parser.add_argument("--base-model-path", required=True)
    parser.add_argument("--adapter-path", default="")
    parser.add_argument("--quantization", choices=["4bit", "8bit", "awq"], default="4bit")
    parser.add_argument("--output-dir", required=True)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    manifest = {
        "base_model_path": args.base_model_path,
        "adapter_path": args.adapter_path,
        "quantization": args.quantization,
        "usage": {
            "MODEL_PROVIDER": "local_transformers",
            "LOCAL_MODEL_PATH": args.base_model_path,
            "LOCAL_LORA_PATH": args.adapter_path,
            "LOCAL_QUANTIZATION": args.quantization if args.quantization in {"4bit", "8bit"} else "none",
        },
        "notes": [
            "8GB 显存优先推荐 4bit 或官方 AWQ 基座模型。",
            "LoRA 适配器不建议先 merge 再量化，优先采用量化基座 + LoRA 叠加推理。",
        ],
    }
    (output_dir / "runtime_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

