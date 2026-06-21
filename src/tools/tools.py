from __future__ import annotations

from src.skills.web_search import SkillResult, WebSearchSkill


def web_search_tool(query: str) -> SkillResult:
    return WebSearchSkill().invoke(query)

