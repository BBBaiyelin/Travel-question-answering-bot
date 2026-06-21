from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any

from src.config.settings import get_settings
from src.recommend.recommender import WeatherInfo
from src.skills import mcp_client
from src.skills.web_search import BaseSkill, SkillResult, WebSearchSkill


# 从文本中抽取温度，如 "12℃" / "12度" / "-3°C" / "气温 5 摄氏度"。
_TEMP_PATTERN = re.compile(r"(-?\d{1,2})\s*(?:℃|°C|度|摄氏度)", re.IGNORECASE)

# 常见天气状况关键词，用于从搜索文本中抽取状况描述。
_CONDITION_KEYWORDS = (
    "晴", "多云", "阴", "小雨", "中雨", "大雨", "雷阵雨", "阵雨", "雨",
    "小雪", "中雪", "大雪", "雪", "雾", "霾", "沙尘", "大风", "冰雹",
)


class WeatherSkill(BaseSkill):
    """可插拔天气查询：优先走 ModelScope MCP，失败时降级到网页搜索。

    遵循 BaseSkill 接口（invoke -> SkillResult），同时提供 get_weather 返回
    结构化 WeatherInfo 供推荐引擎使用。任何一层失败都安全降级，保证默认可用。
    """

    name = "weather"
    description = "查询指定城市的实时天气与温度，带数据来源与抓取时间"

    def invoke(self, query: str) -> SkillResult:
        settings = get_settings()
        info = self.get_weather(settings.weather_city)
        fetched_at = info.fetched_at or _now_iso()
        if info.success:
            temp = f"{info.temp_c:.0f}℃" if info.temp_c is not None else "温度未知"
            content = f"{info.city}当前天气：{info.condition}，气温 {temp}。"
            return SkillResult(content=content, source=f"天气-{fetched_at[:10]}", fetched_at=fetched_at, success=True)
        return SkillResult(
            content=f"暂时无法获取{info.city}的实时天气，请稍后再试。",
            source=f"天气-{fetched_at[:10]}",
            fetched_at=fetched_at,
            success=False,
        )

    def get_weather(self, city: str | None = None) -> WeatherInfo:
        settings = get_settings()
        city = city or settings.weather_city
        fetched_at = _now_iso()

        # 主路径：MCP（配置了 URL 即尝试；部分 ModelScope 网关 URL 自带鉴权，无需单独 token）。
        if settings.weather_mcp_url:
            info = self._via_mcp(city, settings.weather_mcp_url, settings.modelscope_token, fetched_at)
            if info and info.success:
                return info

        # 降级路径：网页搜索抽取。
        info = self._via_search(city, fetched_at)
        if info.success:
            return info

        # 最终兜底：返回失败快照，推荐引擎将仅按热度+季节打分。
        return WeatherInfo(city=city, temp_c=None, condition="", fetched_at=fetched_at, success=False)

    def _via_mcp(self, city: str, mcp_url: str, token: str, fetched_at: str) -> WeatherInfo | None:
        """通过共享 MCP 客户端调用 get_weather；token 可选（网关自带鉴权时为空）。失败返回 None。"""
        settings = get_settings()
        text = mcp_client.call_tool(
            mcp_url,
            "get_weather",
            {"city": city},
            token=token,
            timeout=settings.web_search_timeout_seconds,
        )
        if not text:
            return None
        info = self._parse_weather_text(city, text, fetched_at)
        return info if info.success else None

    def _via_search(self, city: str, fetched_at: str) -> WeatherInfo:
        try:
            result = WebSearchSkill().invoke(f"{city}今天天气 温度")
        except Exception:  # noqa: BLE001 - 搜索失败安全降级
            return WeatherInfo(city=city, temp_c=None, condition="", fetched_at=fetched_at, success=False)
        if not result.success or not result.content:
            return WeatherInfo(city=city, temp_c=None, condition="", fetched_at=result.fetched_at or fetched_at, success=False)
        return self._parse_weather_text(city, result.content, result.fetched_at or fetched_at)

    def _parse_weather_text(self, city: str, text: str, fetched_at: str) -> WeatherInfo:
        # 优先解析结构化 JSON（MCP get_weather 返回形如
        # {"description": "多云", "temperature": 26.67, "humidity": 29, "city": "太原"}）。
        stripped = text.strip()
        if stripped.startswith("{"):
            import json

            try:
                data = json.loads(stripped)
            except json.JSONDecodeError:
                data = None
            if isinstance(data, dict):
                temp_c = _coerce_float(_first_present(data, ("temperature", "temp", "temp_c", "temperature_c")))
                condition = str(_first_present(data, ("description", "condition", "weather", "text")) or "").strip()
                humidity = _coerce_int(data.get("humidity"))
                if temp_c is not None or condition:
                    return WeatherInfo(
                        city=str(data.get("city") or city),
                        temp_c=temp_c,
                        condition=condition or "未知",
                        humidity=humidity,
                        fetched_at=fetched_at,
                        success=True,
                    )

        temp_c: float | None = None
        match = _TEMP_PATTERN.search(text)
        if match:
            try:
                temp_c = float(match.group(1))
            except ValueError:
                temp_c = None

        condition = ""
        for keyword in _CONDITION_KEYWORDS:
            if keyword in text:
                condition = keyword
                break

        success = temp_c is not None or bool(condition)
        return WeatherInfo(
            city=city,
            temp_c=temp_c,
            condition=condition or "未知",
            fetched_at=fetched_at,
            success=success,
        )


def _now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def _first_present(data: dict[str, Any], keys: tuple[str, ...]) -> Any:
    """返回 data 中首个存在且非 None 的键值（注意：0 / 0.0 视为有效值）。"""
    for key in keys:
        if key in data and data[key] is not None:
            return data[key]
    return None


def _coerce_float(value: Any) -> float | None:
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _coerce_int(value: Any) -> int | None:
    if value is None:
        return None
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return None
