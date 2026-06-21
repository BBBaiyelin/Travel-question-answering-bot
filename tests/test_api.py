from pathlib import Path
from uuid import uuid4

from fastapi.testclient import TestClient

from src.api import server
from src.chain.rag_chain import ChatResponse
from src.memory.conversation_memory import ConversationMemory


client = TestClient(server.app)


def project_test_dir() -> Path:
    path = Path("data") / "test_runs" / uuid4().hex
    path.mkdir(parents=True, exist_ok=True)
    return path


def test_chat_returns_fallback_response_when_chain_fails(monkeypatch):
    def raise_error(message: str, session_id: str | None = None, model_config=None):
        raise RuntimeError("boom")

    monkeypatch.setattr(server.chain, "invoke", raise_error)

    response = client.post("/api/chat", json={"message": "测试异常降级"})

    assert response.status_code == 200
    payload = response.json()
    assert payload["answer"]
    assert payload["source"] == "系统降级"
    assert payload["confidence"] == 0.0
    assert payload["used_web_search"] is False
    assert payload["session_id"]


def test_chat_passes_request_model_config_to_chain(monkeypatch):
    captured = {}

    def fake_invoke(message: str, session_id: str | None = None, model_config=None):
        captured["message"] = message
        captured["session_id"] = session_id
        captured["model_config"] = model_config
        return ChatResponse(
            session_id="session-1",
            answer="ok",
            source="知识库",
            confidence=0.9,
            used_web_search=False,
            memory_summary="",
        )

    monkeypatch.setattr(server.chain, "invoke", fake_invoke)

    response = client.post(
        "/api/chat",
        json={
            "message": "切换到本地模型",
            "session_id": "abc123",
            "llm_config": {
                "provider": "local_transformers",
                "local_model_path": "E:\\models\\Qwen3.5-2B",
                "local_lora_path": "E:\\harness_one\\artifacts\\lora\\demo",
                "local_quantization": "4bit",
            },
        },
    )

    assert response.status_code == 200
    assert captured["message"] == "切换到本地模型"
    assert captured["session_id"] == "abc123"
    assert captured["model_config"].provider == "local_transformers"
    assert captured["model_config"].local_model_path == "E:\\models\\Qwen3.5-2B"
    assert captured["model_config"].local_lora_path == "E:\\harness_one\\artifacts\\lora\\demo"
    assert captured["model_config"].local_quantization == "4bit"


def test_chat_passes_api_key_model_config_to_chain(monkeypatch):
    captured = {}

    def fake_invoke(message: str, session_id: str | None = None, model_config=None):
        captured["model_config"] = model_config
        return ChatResponse(
            session_id="session-2",
            answer="ok",
            source="知识库",
            confidence=0.9,
            used_web_search=False,
            memory_summary="",
        )

    monkeypatch.setattr(server.chain, "invoke", fake_invoke)

    response = client.post(
        "/api/chat",
        json={
            "message": "使用 API Key",
            "llm_config": {
                "provider": "openai_compatible",
                "api_base_url": "https://api.siliconflow.cn/v1",
                "api_model_name": "qwen2.5-7b",
                "api_key": "sk-test",
            },
        },
    )

    assert response.status_code == 200
    assert captured["model_config"].provider == "openai_compatible"
    assert captured["model_config"].qwen_base_url == "https://api.siliconflow.cn/v1"
    assert captured["model_config"].qwen_model_name == "qwen2.5-7b"
    assert captured["model_config"].qwen_api_key == "sk-test"


def test_conversation_history_endpoints(monkeypatch):
    memory = ConversationMemory(storage_path=project_test_dir())
    session_id = "history-demo"
    memory.append(session_id, "user", "晋祠门票多少钱")
    memory.append(session_id, "assistant", "晋祠旺季约 80 元，淡季约 65 元。 [知识库]")

    monkeypatch.setattr(server.chain, "memory", memory)

    list_response = client.get("/api/conversations")
    assert list_response.status_code == 200
    history = list_response.json()
    assert history
    assert history[0]["session_id"] == session_id
    assert history[0]["message_count"] == 2

    detail_response = client.get(f"/api/conversations/{session_id}")
    assert detail_response.status_code == 200
    detail = detail_response.json()
    assert detail["session_id"] == session_id
    assert len(detail["messages"]) == 2
    assert detail["messages"][0]["role"] == "user"

    delete_response = client.delete(f"/api/conversations/{session_id}")
    assert delete_response.status_code == 200
    assert delete_response.json()["status"] == "deleted"
    assert client.get(f"/api/conversations/{session_id}").status_code == 404


def test_conversation_detail_returns_404_for_missing_session():
    response = client.get("/api/conversations/not-found-session")
    assert response.status_code == 404


def test_runtime_config_endpoint():
    response = client.get("/api/config")

    assert response.status_code == 200
    payload = response.json()
    assert payload["model_provider"]
    assert "vector_store_exists" in payload
    assert "vector_store_chunks" in payload
    assert "qwen_api_key_configured" in payload
    assert "qwen_api_key" not in payload
    assert payload["knowledge_base_path"]
    assert payload["vector_store_path"]


def test_refresh_model_list_preserves_api_config_and_hides_key(monkeypatch):
    captured = {}

    class FakeResponse:
        def raise_for_status(self):
            return None

        def json(self):
            return {
                "data": [
                    {"id": "qwen2.5-7b"},
                    {"id": "qwen2.5-14b"},
                ]
            }

    class FakeClient:
        def __init__(self, timeout):
            captured["timeout"] = timeout

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, traceback):
            return False

        def get(self, url, headers=None):
            captured["url"] = url
            captured["headers"] = headers or {}
            return FakeResponse()

    monkeypatch.setattr(server.httpx, "Client", FakeClient)

    response = client.post(
        "/api/models/refresh",
        json={
            "llm_config": {
                "provider": "openai_compatible",
                "api_base_url": "https://models.example/v1",
                "api_model_name": "qwen2.5-7b",
                "api_key": "sk-page",
            }
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert captured["url"] == "https://models.example/v1/models"
    assert captured["headers"]["Authorization"] == "Bearer sk-page"
    assert payload["provider"] == "openai_compatible"
    assert payload["api_base_url"] == "https://models.example/v1"
    assert payload["selected_model"] == "qwen2.5-7b"
    assert payload["api_key_configured"] is True
    assert payload["models"][0]["id"] == "qwen2.5-7b"
    assert payload["models"][1]["id"] == "qwen2.5-14b"
    assert "api_key" not in payload


def test_rebuild_index_returns_structured_response(monkeypatch):
    class FakeRetriever:
        def build(self) -> int:
            return 5

    monkeypatch.setattr(server, "FaissRetriever", FakeRetriever)

    response = client.post("/api/rebuild-index")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["chunks"] == 5
    assert payload["vector_store_path"]


def test_index_serves_react_application_shell():
    response = client.get("/")

    assert response.status_code == 200
    assert '<div id="root"></div>' in response.text
    assert "/static/assets/" in response.text
