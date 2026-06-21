from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.config.settings import get_settings
from src.retriever.hybrid_retriever import HybridRetriever
from src.retriever.vector_store import build_vector_store


@dataclass(frozen=True, slots=True)
class RetrievalCase:
    query: str
    expected_text: str


CASES = [
    RetrievalCase("晋祠门票多少钱", "晋祠"),
    RetrievalCase("山西博物院要预约吗", "山西博物院"),
    RetrievalCase("雨雪天太原推荐哪些室内景点", "室内"),
    RetrievalCase("太原有什么好吃的小吃", "小吃"),
    RetrievalCase("太原最佳旅游季节是什么时候", "季节"),
]


def main() -> int:
    settings = get_settings()
    if not settings.vector_store_path.exists():
        build_vector_store(settings.knowledge_base_path, settings.vector_store_path)

    retriever = HybridRetriever()
    failures: list[str] = []
    print("query | expected | top_score | matched_source")
    print("-" * 64)
    for case in CASES:
        results = retriever.retrieve(case.query, top_k=1)
        top = results[0] if results else None
        matched = bool(top and case.expected_text in top.text and top.score >= settings.confidence_threshold)
        if not matched:
            failures.append(case.query)
        score = f"{top.score:.3f}" if top else "0.000"
        source = top.source if top else "-"
        print(f"{case.query} | {case.expected_text} | {score} | {source}")

    if failures:
        print(f"\n未通过问题: {', '.join(failures)}")
        return 1
    print("\n检索评估通过")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
