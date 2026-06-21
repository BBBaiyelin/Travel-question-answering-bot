from src.models.llm import QwenLLM


def test_qwen_llm_retries_on_empty_choices(monkeypatch):
    """ModelScope 偶发返回 choices=null，应自动重试并最终成功。"""
    calls = {"n": 0}

    class FakeResponse:
        def __init__(self, payload):
            self._payload = payload
            self.status_code = 200

        def raise_for_status(self):
            return None

        def json(self):
            return self._payload

    class FakeClient:
        def __init__(self, timeout):
            pass

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, traceback):
            return None

        def post(self, url, json, headers):
            calls["n"] += 1
            if calls["n"] == 1:
                return FakeResponse({"choices": None})
            return FakeResponse({"choices": [{"message": {"content": "ok"}}]})

    monkeypatch.setattr("src.models.llm.httpx.Client", FakeClient)

    answer = QwenLLM(
        base_url="https://api-inference.modelscope.cn/v1",
        model_name="ZhipuAI/GLM-5.1",
        retry_backoff=0,
    ).invoke([{"role": "user", "content": "你好"}])

    assert answer == "ok"
    assert calls["n"] == 2


def test_qwen_llm_uses_bearer_api_key_and_v1_base_url(monkeypatch):
    captured = {}

    class FakeResponse:
        def raise_for_status(self):
            return None

        def json(self):
            return {"choices": [{"message": {"content": "ok"}}]}

    class FakeClient:
        def __init__(self, timeout):
            captured["timeout"] = timeout

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, traceback):
            return None

        def post(self, url, json, headers):
            captured["url"] = url
            captured["json"] = json
            captured["headers"] = headers
            return FakeResponse()

    monkeypatch.setattr("src.models.llm.httpx.Client", FakeClient)

    answer = QwenLLM(
        base_url="https://api.siliconflow.cn/v1",
        model_name="qwen2.5-7b",
        api_key="sk-test",
        timeout=30,
    ).invoke([{"role": "user", "content": "你好"}])

    assert answer == "ok"
    assert captured["url"] == "https://api.siliconflow.cn/v1/chat/completions"
    assert captured["headers"] == {"Authorization": "Bearer sk-test"}
    assert captured["json"]["model"] == "qwen2.5-7b"
    assert captured["timeout"] == 30


def test_qwen_llm_appends_v1_for_root_base_url(monkeypatch):
    captured = {}

    class FakeResponse:
        def raise_for_status(self):
            return None

        def json(self):
            return {"choices": [{"message": {"content": "ok"}}]}

    class FakeClient:
        def __init__(self, timeout):
            pass

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, traceback):
            return None

        def post(self, url, json, headers):
            captured["url"] = url
            captured["headers"] = headers
            return FakeResponse()

    monkeypatch.setattr("src.models.llm.httpx.Client", FakeClient)

    QwenLLM(base_url="http://localhost:8001", model_name="qwen2.5-7b").invoke(
        [{"role": "user", "content": "你好"}]
    )

    assert captured["url"] == "http://localhost:8001/v1/chat/completions"
    assert captured["headers"] == {}
