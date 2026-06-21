from src.skills import weather as weather_module
from src.skills.weather import WeatherSkill
from src.skills.web_search import SkillResult


def test_parse_weather_text_extracts_temp_and_condition():
    skill = WeatherSkill()
    info = skill._parse_weather_text("太原", "太原今天小雨，气温 12℃，湿度较高。", "2026-06-17T10:00:00")

    assert info.success
    assert info.temp_c == 12
    assert info.condition == "小雨"


def test_get_weather_falls_back_to_search(monkeypatch):
    # 显式关闭 MCP，验证搜索降级路径（不依赖运行环境的 .env）。
    monkeypatch.setattr(weather_module.WeatherSkill, "_via_mcp", lambda self, *a, **k: None)

    def fake_invoke(self, query):
        return SkillResult(content="太原今天晴，气温 25℃。", source="网页查询-2026-06-17", fetched_at="2026-06-17T10:00:00", success=True)

    monkeypatch.setattr(weather_module.WebSearchSkill, "invoke", fake_invoke)

    info = WeatherSkill().get_weather("太原")
    assert info.success
    assert info.temp_c == 25
    assert info.condition == "晴"


def test_get_weather_returns_failure_when_search_fails(monkeypatch):
    monkeypatch.setattr(weather_module.WeatherSkill, "_via_mcp", lambda self, *a, **k: None)

    def fake_invoke(self, query):
        return SkillResult(content="", source="网页查询-2026-06-17", fetched_at="2026-06-17T10:00:00", success=False)

    monkeypatch.setattr(weather_module.WebSearchSkill, "invoke", fake_invoke)

    info = WeatherSkill().get_weather("太原")
    assert info.success is False
    assert info.temp_c is None


def test_via_mcp_parses_structured_json(monkeypatch):
    # 共享 MCP 客户端返回结构化 JSON，_via_mcp 应解析成功。
    monkeypatch.setattr(
        weather_module.mcp_client,
        "call_tool",
        lambda *a, **k: '{"description": "晴", "temperature": 30.5, "humidity": 40, "city": "太原"}',
    )
    info = WeatherSkill()._via_mcp("太原", "http://mcp", "", "2026-06-21T10:00:00")
    assert info is not None and info.success
    assert info.temp_c == 30.5
    assert info.condition == "晴"


def test_via_mcp_returns_none_on_empty(monkeypatch):
    monkeypatch.setattr(weather_module.mcp_client, "call_tool", lambda *a, **k: None)
    assert WeatherSkill()._via_mcp("太原", "http://mcp", "", "2026-06-21T10:00:00") is None


def test_parse_weather_text_parses_structured_json():
    # MCP get_weather 返回结构化 JSON（裸数字温度、无单位）。
    skill = WeatherSkill()
    text = '{"description": "阴，多云", "temperature": 26.67, "humidity": 29, "city": "太原"}'
    info = skill._parse_weather_text("太原", text, "2026-06-21T10:00:00")
    assert info.success
    assert info.temp_c == 26.67
    assert info.condition == "阴，多云"
    assert info.humidity == 29


def test_invoke_returns_skill_result(monkeypatch):
    monkeypatch.setattr(weather_module.WeatherSkill, "_via_mcp", lambda self, *a, **k: None)

    def fake_invoke(self, query):
        return SkillResult(content="太原今天多云，气温 18℃。", source="网页查询-2026-06-17", fetched_at="2026-06-17T10:00:00", success=True)

    monkeypatch.setattr(weather_module.WebSearchSkill, "invoke", fake_invoke)

    result = WeatherSkill().invoke("太原天气")
    assert result.success
    assert "18℃" in result.content
    assert "多云" in result.content
