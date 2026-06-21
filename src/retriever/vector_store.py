from __future__ import annotations

import hashlib
import json
import math
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable


VECTOR_DIM = 384


@dataclass(slots=True)
class DocumentChunk:
    id: str
    source: str
    text: str
    vector: list[float]


@dataclass(slots=True)
class SearchResult:
    source: str
    text: str
    score: float


def tokenize(text: str) -> list[str]:
    ascii_words = re.findall(r"[A-Za-z0-9_]+", text.lower())
    cjk_chars = re.findall(r"[\u4e00-\u9fff]", text)
    cjk_bigrams = ["".join(cjk_chars[i : i + 2]) for i in range(max(0, len(cjk_chars) - 1))]
    cjk_trigrams = ["".join(cjk_chars[i : i + 3]) for i in range(max(0, len(cjk_chars) - 2))]
    return ascii_words + cjk_chars + cjk_bigrams + cjk_trigrams


def embed_text(text: str, dim: int = VECTOR_DIM) -> list[float]:
    vector = [0.0] * dim
    for token in tokenize(text):
        digest = hashlib.md5(token.encode("utf-8")).digest()
        index = int.from_bytes(digest[:4], "big") % dim
        sign = 1.0 if digest[4] % 2 == 0 else -1.0
        vector[index] += sign

    norm = math.sqrt(sum(value * value for value in vector))
    if norm == 0:
        return vector
    return [value / norm for value in vector]


def cosine_similarity(left: list[float], right: list[float]) -> float:
    if not left or not right or len(left) != len(right):
        return 0.0
    return sum(a * b for a, b in zip(left, right))


def chunk_text(text: str, size: int = 700, overlap: int = 120) -> list[str]:
    normalized = text.replace("\r\n", "\n").strip()
    if not normalized:
        return []

    semantic_chunks = _split_markdown_sections(normalized)
    if semantic_chunks:
        return _fit_chunk_size(semantic_chunks, size=size, overlap=overlap)

    normalized = re.sub(r"\s+", " ", normalized).strip()
    chunks: list[str] = []
    start = 0
    while start < len(normalized):
        end = min(len(normalized), start + size)
        chunks.append(normalized[start:end])
        if end == len(normalized):
            break
        start = max(0, end - overlap)
    return chunks


def _split_markdown_sections(text: str) -> list[str]:
    sections: list[str] = []
    current: list[str] = []

    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("#") and current:
            section = _normalize_chunk("\n".join(current))
            if section:
                sections.append(section)
            current = [stripped]
        elif stripped:
            current.append(stripped)

    if current:
        section = _normalize_chunk("\n".join(current))
        if section:
            sections.append(section)

    return sections


def _fit_chunk_size(chunks: list[str], size: int, overlap: int) -> list[str]:
    fitted: list[str] = []
    for chunk in chunks:
        if len(chunk) <= size:
            fitted.append(chunk)
            continue

        start = 0
        while start < len(chunk):
            end = min(len(chunk), start + size)
            fitted.append(chunk[start:end])
            if end == len(chunk):
                break
            start = max(0, end - overlap)
    return fitted


def _normalize_chunk(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def read_document(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix in {".md", ".txt"}:
        return path.read_text(encoding="utf-8")
    if suffix == ".pdf":
        try:
            from pypdf import PdfReader
        except ImportError:
            return ""
        reader = PdfReader(str(path))
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    return ""


def iter_knowledge_files(knowledge_base_path: Path) -> Iterable[Path]:
    for pattern in ("*.md", "*.txt", "*.pdf"):
        yield from knowledge_base_path.rglob(pattern)


def build_vector_store(knowledge_base_path: Path, output_path: Path) -> list[DocumentChunk]:
    chunks: list[DocumentChunk] = []
    for file_path in sorted(iter_knowledge_files(knowledge_base_path)):
        text = read_document(file_path)
        for index, chunk in enumerate(chunk_text(text)):
            chunk_id = hashlib.sha1(f"{file_path}:{index}:{chunk}".encode("utf-8")).hexdigest()
            chunks.append(
                DocumentChunk(
                    id=chunk_id,
                    source=str(file_path.relative_to(knowledge_base_path)),
                    text=chunk,
                    vector=embed_text(chunk),
                )
            )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {"version": 1, "dim": VECTOR_DIM, "chunks": [asdict(chunk) for chunk in chunks]}
    output_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return chunks


def load_vector_store(path: Path) -> list[DocumentChunk]:
    if not path.exists():
        return []
    payload = json.loads(path.read_text(encoding="utf-8"))
    return [DocumentChunk(**item) for item in payload.get("chunks", [])]


def search_vector_store(path: Path, query: str, top_k: int = 4) -> list[SearchResult]:
    chunks = load_vector_store(path)
    query_vector = embed_text(query)
    scored = [
        SearchResult(source=chunk.source, text=chunk.text, score=max(0.0, cosine_similarity(query_vector, chunk.vector)))
        for chunk in chunks
    ]
    scored.sort(key=lambda item: item.score, reverse=True)
    return scored[:top_k]
