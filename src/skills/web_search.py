from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

import httpx

from src.config.settings import get_settings
from src.skills import mcp_client


@dataclass(slots=True)
class SkillResult:
    content: str
    source: str
    fetched_at: str
    success: bool = True


class BaseSkill:
    name: str
    description: str

    def invoke(self, query: str) -> SkillResult:
        raise NotImplementedError


class WebSearchSkill(BaseSkill):
    name = "web_search"
    description = "查询网页实时信息，并返回带爬取时间的结果"

    def invoke(self, query: str) -> SkillResult:
        settings = get_settings()
        fetched_at = datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")

        # 主路径：Bing 搜索 MCP（配置 URL 即尝试）。
        if settings.web_search_mcp_url:
            result = self._search_bing_mcp(query, settings, fetched_at)
            if result and result.success:
                return result

        # 降级路径：Tavily。
        if settings.tavily_api_key:
            return self._search_tavily(query, settings.tavily_api_key, fetched_at)

        return SkillResult(
            content="未配置网页搜索（Bing MCP / Tavily），无法执行实时网页查询。",
            source=f"网页查询-{fetched_at[:10]}",
            fetched_at=fetched_at,
            success=False,
        )

    def _search_bing_mcp(self, query: str, settings, fetched_at: str) -> SkillResult | None:
        text = mcp_client.call_tool(
            settings.web_search_mcp_url,
            "bing_search",
            {"query": query, "count": 5},
            token=settings.web_search_mcp_token,
            timeout=settings.web_search_timeout_seconds,
        )
        if not text:
            return None

        content = self._format_bing_results(text)
        if not content:
            return None
        return SkillResult(
            content=content[:2000],
            source=f"网页查询-{fetched_at[:10]}",
            fetched_at=fetched_at,
            success=True,
        )

    @staticmethod
    def _format_bing_results(text: str) -> str:
        """把 bing_search 返回的 JSON（含 results[]：title/url/snippet）整理成可读上下文。"""
        try:
            data = json.loads(text)
        except json.JSONDecodeError:
            return text.strip()
        results = data.get("results") if isinstance(data, dict) else None
        if not isinstance(results, list) or not results:
            return ""
        lines = []
        for item in results[:5]:
            if not isinstance(item, dict):
                continue
            title = str(item.get("title", "")).strip()
            snippet = str(item.get("snippet", "")).strip()
            url = str(item.get("url", "")).strip()
            line = f"{title}: {snippet} {url}".strip()
            if line:
                lines.append(line)
        return "\n".join(lines).strip()

    def _search_tavily(self, query: str, api_key: str, fetched_at: str) -> SkillResult:
        settings = get_settings()
        payload: dict[str, Any] = {
            "api_key": api_key,
            "query": query,
            "search_depth": "basic",
            "max_results": 3,
            "include_answer": True,
        }
        try:
            with httpx.Client(timeout=settings.web_search_timeout_seconds) as client:
                response = client.post("https://api.tavily.com/search", json=payload)
                response.raise_for_status()
                data = response.json()
        except Exception as exc:  # noqa: BLE001 - skill failures are degraded
            return SkillResult(
                content=f"网页查询失败：{exc}",
                source=f"网页查询-{fetched_at[:10]}",
                fetched_at=fetched_at,
                success=False,
            )

        answer = data.get("answer") or ""
        results = data.get("results") or []
        snippets = []
        for item in results[:3]:
            title = item.get("title", "网页结果")
            content = item.get("content", "")
            url = item.get("url", "")
            snippets.append(f"{title}: {content} {url}".strip())
        content = "\n".join(part for part in [answer, *snippets] if part).strip()
        if not content:
            content = "网页查询没有返回可用信息。"

        return SkillResult(
            content=content[:2000],
            source=f"网页查询-{fetched_at[:10]}",
            fetched_at=fetched_at,
            success=True,
        )

