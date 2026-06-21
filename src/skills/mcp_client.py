"""通用 streamable_http MCP 客户端（best-effort）。

封装一次完整调用：initialize（从响应头取 mcp-session-id）-> notifications/initialized
-> tools/call，返回工具输出的文本。任何异常返回 None，便于上层安全降级。

ModelScope 托管的 MCP 网关：部分 URL 自带鉴权（无需 token），部分需要
`Authorization: Bearer <token>`，因此 token 为可选项。
"""

from __future__ import annotations

import json
from typing import Any

import httpx


def call_tool(
    url: str,
    tool_name: str,
    arguments: dict[str, Any],
    *,
    token: str = "",
    timeout: int = 10,
) -> str | None:
    """调用指定 MCP 工具并返回文本结果；失败或工具报错时返回 None。"""
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"

    try:
        with httpx.Client(timeout=timeout, headers=headers) as client:
            init_resp = client.post(url, json={
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {},
                    "clientInfo": {"name": "taiyuan-travel-bot", "version": "1.0"},
                },
            })
            init_resp.raise_for_status()
            session_id = init_resp.headers.get("mcp-session-id")
            if session_id:
                client.headers["mcp-session-id"] = session_id
                client.post(url, json={"jsonrpc": "2.0", "method": "notifications/initialized", "params": {}})

            call_resp = _rpc(client, url, "tools/call", {"name": tool_name, "arguments": arguments})
            if not call_resp or call_resp.get("isError"):
                return None
            return _extract_text(call_resp)
    except Exception:  # noqa: BLE001 - MCP 失败必须安全降级
        return None


def _rpc(client: httpx.Client, url: str, method: str, params: dict[str, Any]) -> dict[str, Any] | None:
    response = client.post(url, json={"jsonrpc": "2.0", "id": 2, "method": method, "params": params})
    response.raise_for_status()
    return _parse_jsonrpc(response)


def _parse_jsonrpc(response: httpx.Response) -> dict[str, Any] | None:
    """解析 JSON-RPC 响应，兼容 application/json 与 text/event-stream(SSE)。"""
    content_type = response.headers.get("content-type", "")
    if "text/event-stream" in content_type:
        for line in response.text.splitlines():
            line = line.strip()
            if line.startswith("data:"):
                chunk = line[len("data:"):].strip()
                if not chunk or chunk == "[DONE]":
                    continue
                try:
                    data = json.loads(chunk)
                except json.JSONDecodeError:
                    continue
                if isinstance(data, dict) and "result" in data:
                    return data["result"]
        return None
    data = response.json()
    if isinstance(data, dict):
        return data.get("result")
    return None


def _extract_text(call_resp: dict[str, Any]) -> str:
    content = call_resp.get("content")
    if isinstance(content, list):
        parts = [item.get("text", "") for item in content if isinstance(item, dict) and item.get("type") == "text"]
        text = "\n".join(part for part in parts if part).strip()
        if text:
            return text
    if isinstance(call_resp.get("structuredContent"), dict):
        return json.dumps(call_resp["structuredContent"], ensure_ascii=False)
    return ""
