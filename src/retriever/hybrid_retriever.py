from __future__ import annotations

from collections import Counter
from pathlib import Path
import re

from src.retriever.faiss_retriever import FaissRetriever
from src.retriever.vector_store import SearchResult, tokenize


QUERY_STOP_WORDS = {
    "请",
    "问",
    "一下",
    "什么",
    "怎么",
    "怎样",
    "如何",
    "是否",
    "可以",
    "能否",
    "吗",
    "呢",
}

FAQ_HEADING_HINTS = (
    (("门票", "票价", "多少钱", "收费", "免费"), "门票"),
    (("交通", "怎么去", "地铁", "公交", "自驾", "路线"), "交通"),
    (("开放", "几点", "营业时间", "开门", "关门"), "开放时间"),
    (("季节", "什么时候", "几月", "最佳", "适合"), "最佳季节"),
    (("美食", "小吃", "吃什么", "特色"), "美食"),
    (("住宿", "酒店", "住哪", "民宿"), "住宿"),
    (("雨", "雪", "下雨", "下雪", "室内", "极端天气", "恶劣天气"), "雨雪天"),
)


class HybridRetriever:
    """Combines vector similarity with lightweight keyword overlap."""

    def __init__(self, vector_store_path: Path | None = None) -> None:
        self.vector_retriever = FaissRetriever(vector_store_path=vector_store_path)

    def retrieve(self, query: str, top_k: int = 4) -> list[SearchResult]:
        vector_results = self.vector_retriever.retrieve(query, top_k=max(top_k * 3, 8))
        normalized_query = self._normalize_query(query)
        query_terms = Counter(tokenize(normalized_query))
        reranked: list[SearchResult] = []

        for result in vector_results:
            doc_terms = Counter(tokenize(result.text))
            overlap = sum(min(query_terms[token], doc_terms[token]) for token in query_terms)
            keyword_score = overlap / max(1, sum(query_terms.values()))
            phrase_score = self._phrase_score(normalized_query, result.text)
            heading_score = self._heading_score(normalized_query, result.text)
            # Keyword coverage is more reliable for short Chinese FAQ queries.
            score = min(1.0, max(phrase_score, heading_score, result.score * 0.35 + keyword_score * 0.65))
            reranked.append(SearchResult(source=result.source, text=result.text, score=score))

        reranked.sort(key=lambda item: item.score, reverse=True)
        return reranked[:top_k]

    def _phrase_score(self, query: str, text: str) -> float:
        normalized = re.sub(r"\s+", "", query)
        if len(normalized) >= 2 and normalized in re.sub(r"\s+", "", text):
            return 0.92
        return 0.0

    def _heading_score(self, query: str, text: str) -> float:
        headings = re.findall(r"#+\s*([^\s。；;：:]+)", text)
        normalized_query = re.sub(r"\s+", "", query)
        for heading in headings:
            normalized_heading = re.sub(r"\s+", "", heading)
            if normalized_heading and normalized_heading in normalized_query:
                return 0.96

        for keywords, expected_heading in FAQ_HEADING_HINTS:
            if expected_heading in text and any(keyword in normalized_query for keyword in keywords):
                return 0.9
        return 0.0

    def _normalize_query(self, query: str) -> str:
        normalized = re.sub(r"[？?！!。，、；;：:]", " ", query)
        for word in QUERY_STOP_WORDS:
            normalized = normalized.replace(word, " ")
        return re.sub(r"\s+", " ", normalized).strip() or query.strip()
