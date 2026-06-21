from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.config.settings import get_settings
from src.retriever.vector_store import build_vector_store


def main() -> None:
    settings = get_settings()
    chunks = build_vector_store(settings.knowledge_base_path, settings.vector_store_path)
    print(f"built {len(chunks)} chunks -> {settings.vector_store_path}")


if __name__ == "__main__":
    main()
