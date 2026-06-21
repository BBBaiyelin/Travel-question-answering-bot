from __future__ import annotations

import json
import re
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path

from src.config.settings import get_settings


@dataclass(slots=True)
class Message:
    role: str
    content: str
    created_at: str = field(default_factory=lambda: datetime.now().isoformat(timespec="seconds"))


@dataclass(slots=True)
class ConversationState:
    session_id: str
    summary: str = ""
    messages: list[Message] = field(default_factory=list)


@dataclass(slots=True)
class ConversationPreview:
    session_id: str
    title: str
    preview: str
    updated_at: str
    message_count: int


class ConversationMemory:
    """Persistent session memory with automatic pruning after 20 messages."""

    def __init__(self, storage_path: Path | None = None) -> None:
        settings = get_settings()
        self.storage_path = storage_path or settings.conversations_path
        self.storage_path.mkdir(parents=True, exist_ok=True)

    def new_session_id(self) -> str:
        return uuid.uuid4().hex

    def load(self, session_id: str) -> ConversationState:
        path = self._path(session_id)
        if not path.exists():
            return ConversationState(session_id=session_id)

        payload = json.loads(path.read_text(encoding="utf-8"))
        return ConversationState(
            session_id=session_id,
            summary=payload.get("summary", ""),
            messages=[Message(**item) for item in payload.get("messages", [])],
        )

    def append(self, session_id: str, role: str, content: str) -> ConversationState:
        state = self.load(session_id)
        state.messages.append(Message(role=role, content=content.strip()))
        state = self._prune_if_needed(state)
        self.save(state)
        return state

    def save(self, state: ConversationState) -> None:
        payload = {
            "session_id": state.session_id,
            "summary": state.summary,
            "messages": [asdict(message) for message in state.messages],
        }
        self._path(state.session_id).write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    def delete(self, session_id: str) -> bool:
        path = self._path(session_id)
        if not path.exists():
            return False
        path.unlink()
        return True

    def context_for_prompt(self, session_id: str) -> tuple[str, list[dict[str, str]]]:
        state = self.load(session_id)
        keep_recent = max(1, get_settings().memory_keep_recent_messages)
        recent = [{"role": item.role, "content": item.content} for item in state.messages[-keep_recent:]]
        return state.summary, recent

    def list_sessions(self, limit: int = 30) -> list[ConversationPreview]:
        previews: list[ConversationPreview] = []
        for path in sorted(self.storage_path.glob("*.json"), key=lambda item: item.stat().st_mtime, reverse=True):
            try:
                payload = json.loads(path.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                continue

            messages = [Message(**item) for item in payload.get("messages", [])]
            if not messages:
                continue

            previews.append(
                ConversationPreview(
                    session_id=payload.get("session_id") or path.stem,
                    title=self._session_title(messages),
                    preview=self._preview_text(messages),
                    updated_at=messages[-1].created_at,
                    message_count=len(messages),
                )
            )

        previews.sort(key=lambda item: (item.updated_at, item.session_id), reverse=True)
        return previews[:limit]

    def _prune_if_needed(self, state: ConversationState) -> ConversationState:
        settings = get_settings()
        if len(state.messages) <= settings.memory_max_messages:
            return state

        keep = max(2, settings.memory_keep_recent_messages)
        old_messages = state.messages[:-keep]
        state.messages = state.messages[-keep:]
        extracted = self._extract_main_points(old_messages)
        combined = "\n".join(part for part in [state.summary, extracted] if part).strip()
        state.summary = combined[-settings.memory_summary_max_chars :]
        return state

    def _extract_main_points(self, messages: list[Message]) -> str:
        points: list[str] = []
        for message in messages:
            text = re.sub(r"\s+", " ", message.content).strip()
            if not text:
                continue
            prefix = "用户" if message.role == "user" else "助手"
            points.append(f"{prefix}: {text[:140]}")

        if not points:
            return ""
        return "历史主要内容:\n" + "\n".join(points[-12:])

    def _session_title(self, messages: list[Message]) -> str:
        first_user_message = next((item.content for item in messages if item.role == "user" and item.content.strip()), "")
        if not first_user_message:
            return "未命名会话"
        return self._compact_text(first_user_message, 18)

    def _preview_text(self, messages: list[Message]) -> str:
        latest_message = next((item.content for item in reversed(messages) if item.content.strip()), "")
        if not latest_message:
            return "暂无内容"
        return self._compact_text(latest_message, 40)

    def _compact_text(self, text: str, limit: int) -> str:
        cleaned = re.sub(r"\s+", " ", text).strip()
        if len(cleaned) <= limit:
            return cleaned
        return cleaned[: max(1, limit - 1)] + "…"

    def _path(self, session_id: str) -> Path:
        safe_session_id = re.sub(r"[^a-zA-Z0-9_-]", "", session_id) or self.new_session_id()
        return self.storage_path / f"{safe_session_id}.json"
