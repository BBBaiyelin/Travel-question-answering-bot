from pathlib import Path
from uuid import uuid4

from src.retriever.hybrid_retriever import HybridRetriever
from src.retriever.vector_store import build_vector_store, chunk_text, search_vector_store


def project_test_dir() -> Path:
    path = Path("data") / "test_runs" / uuid4().hex
    path.mkdir(parents=True, exist_ok=True)
    return path


def test_build_and_search_vector_store():
    base_path = project_test_dir()
    kb = base_path / "knowledge_base"
    kb.mkdir()
    (kb / "faq.md").write_text("晋祠门票：晋祠旺季约 80 元，淡季约 65 元，以景区当日公告为准。", encoding="utf-8")
    output = base_path / "vectors.json"

    chunks = build_vector_store(kb, output)
    results = search_vector_store(output, "晋祠门票多少钱")

    assert chunks
    assert results
    assert "晋祠" in results[0].text


def test_chunk_text_preserves_markdown_sections():
    text = """# 太原旅游

## 晋祠门票

晋祠旺季约 80 元，淡季约 65 元。

## 交通指南

太原市区乘 804 路公交可直达晋祠。
"""

    chunks = chunk_text(text)

    assert len(chunks) == 3
    assert "晋祠门票" in chunks[1]
    assert "交通指南" in chunks[2]


def test_hybrid_retriever_prioritizes_travel_sections():
    base_path = project_test_dir()
    kb = base_path / "knowledge_base"
    kb.mkdir()
    (kb / "attractions.md").write_text(
        """# 太原核心景点

## 晋祠门票

晋祠旺季约 80 元，淡季约 65 元，具体以景区当日公告为准。

## 晋祠交通

太原市区乘 804、856 路公交可达，自驾约 40 分钟。

## 最佳季节

太原春秋两季最适合游览，秋季天龙山红叶最美。

## 美食推荐

太原特色小吃有刀削面、过油肉、头脑、羊杂割。

## 住宿建议

市中心钟楼街一带交通便利，晋源区靠近晋祠适合集中游览。
""",
        encoding="utf-8",
    )
    output = base_path / "vectors.json"
    build_vector_store(kb, output)
    retriever = HybridRetriever(vector_store_path=output)

    cases = [
        ("晋祠门票多少钱", "门票"),
        ("晋祠交通怎么走", "交通"),
        ("太原最佳旅游季节", "最佳季节"),
        ("太原美食有哪些", "美食"),
        ("太原住宿推荐", "住宿"),
    ]

    for query, expected in cases:
        results = retriever.retrieve(query, top_k=1)
        assert results, query
        assert expected in results[0].text
        assert results[0].score >= 0.7
