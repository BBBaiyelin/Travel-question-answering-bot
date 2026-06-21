from src.skills import web_search as web_search_module
from src.skills.web_search import WebSearchSkill


def test_format_bing_results_extracts_title_snippet_url():
    text = (
        '{"query": "太原天气", "results": ['
        '{"title": "太原天气预报", "snippet": "今天多云 27℃", "url": "http://a.com"},'
        '{"title": "太原旅游", "snippet": "晋祠值得去", "url": "http://b.com"}'
        ']}'
    )
    content = WebSearchSkill._format_bing_results(text)
    assert "太原天气预报" in content
    assert "今天多云 27℃" in content
    assert "http://a.com" in content
    assert "晋祠值得去" in content


def test_format_bing_results_empty_returns_blank():
    assert WebSearchSkill._format_bing_results('{"results": []}') == ""


def test_invoke_uses_bing_mcp_when_configured(monkeypatch):
    # 配置了 Bing MCP URL 时优先走 MCP。
    class FakeSettings:
        web_search_mcp_url = "http://mcp"
        web_search_mcp_token = "tok"
        web_search_timeout_seconds = 10
        tavily_api_key = ""

    monkeypatch.setattr(web_search_module, "get_settings", lambda: FakeSettings())
    monkeypatch.setattr(
        web_search_module.mcp_client,
        "call_tool",
        lambda *a, **k: '{"results": [{"title": "T", "snippet": "S", "url": "U"}]}',
    )

    result = WebSearchSkill().invoke("太原景点")
    assert result.success
    assert "T" in result.content and "S" in result.content


def test_invoke_falls_back_to_failure_when_nothing_configured(monkeypatch):
    class FakeSettings:
        web_search_mcp_url = ""
        web_search_mcp_token = ""
        web_search_timeout_seconds = 10
        tavily_api_key = ""

    monkeypatch.setattr(web_search_module, "get_settings", lambda: FakeSettings())
    result = WebSearchSkill().invoke("太原景点")
    assert result.success is False
