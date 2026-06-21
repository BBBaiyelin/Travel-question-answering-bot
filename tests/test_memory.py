from pathlib import Path
from uuid import uuid4

from src.memory.conversation_memory import ConversationMemory


def project_test_dir() -> Path:
    path = Path("data") / "test_runs" / uuid4().hex
    path.mkdir(parents=True, exist_ok=True)
    return path


def test_memory_prunes_after_threshold():
    memory = ConversationMemory(storage_path=project_test_dir())
    session_id = memory.new_session_id()

    for index in range(25):
        memory.append(session_id, "user", f"问题 {index}")

    state = memory.load(session_id)
    assert len(state.messages) <= 20
    assert "历史主要内容" in state.summary


def test_memory_lists_latest_sessions():
    memory = ConversationMemory(storage_path=project_test_dir())
    memory.append("session-a", "user", "第一个会话")
    memory.append("session-a", "assistant", "收到")
    memory.append("session-b", "user", "第二个会话")

    sessions = memory.list_sessions()

    assert len(sessions) == 2
    assert sessions[0].session_id == "session-b"
    assert sessions[0].title == "第二个会话"


def test_memory_deletes_session_file():
    memory = ConversationMemory(storage_path=project_test_dir())
    session_id = "delete-demo"
    memory.append(session_id, "user", "需要删除的会话")

    assert memory.delete(session_id) is True
    assert memory.load(session_id).messages == []
    assert memory.delete(session_id) is False
