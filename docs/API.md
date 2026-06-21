# API 文档

## `GET /`

返回前端聊天页面。

## `GET /health`

健康检查。

响应：

```json
{"status": "ok"}
```

## `GET /api/config`

读取运行配置和知识库索引状态，前端会用它展示当前模型默认值、检索阈值和索引片段数。

响应：

```json
{
  "model_provider": "openai_compatible",
  "qwen_base_url": "http://localhost:8001",
  "qwen_model_name": "qwen2.5-7b",
  "qwen_api_key_configured": false,
  "local_model_path": "",
  "local_lora_path": "",
  "local_quantization": "none",
  "confidence_threshold": 0.7,
  "vector_store_exists": true,
  "vector_store_chunks": 5,
  "knowledge_base_path": "E:\\harness_one\\knowledge_base",
  "vector_store_path": "E:\\harness_one\\vector_store\\rag_vectors.json"
}
```

## `POST /api/chat`

发送一条用户消息。

请求：

```json
{
  "message": "晋祠门票多少钱？",
  "session_id": null,
  "llm_config": {
    "provider": "openai_compatible",
    "api_base_url": "https://api.siliconflow.cn/v1",
    "api_model_name": "qwen2.5-7b",
    "api_key": "你的模型 API Key"
  }
}
```

响应：

```json
{
  "session_id": "session id",
  "answer": "回答内容",
  "source": "知识库",
  "confidence": 0.82,
  "used_web_search": false,
  "memory_summary": ""
}
```

## `POST /api/models/refresh`

刷新模型配置界面中的可选模型列表。请求可以携带当前页面的 `llm_config`，后端会基于这些临时配置查询 OpenAI 兼容 `/models` 接口或检查本地模型路径。响应会保留 Base URL、当前模型名、本地模型路径等配置状态，但不会返回 API Key 明文。

请求：
```json
{
  "llm_config": {
    "provider": "openai_compatible",
    "api_base_url": "https://api.siliconflow.cn/v1",
    "api_model_name": "qwen2.5-7b",
    "api_key": "你的模型 API Key",
    "local_model_path": "E:\\models\\Qwen3.5-2B",
    "local_lora_path": "",
    "local_quantization": "4bit"
  }
}
```

响应：
```json
{
  "provider": "openai_compatible",
  "models": [
    {
      "id": "qwen2.5-7b",
      "label": "qwen2.5-7b",
      "provider": "openai_compatible",
      "source": "api",
      "available": true
    }
  ],
  "selected_model": "qwen2.5-7b",
  "api_base_url": "https://api.siliconflow.cn/v1",
  "api_key_configured": true,
  "local_model_path": "E:\\models\\Qwen3.5-2B",
  "local_lora_path": "",
  "local_quantization": "4bit",
  "refreshed_at": "2026-04-21T10:30:00",
  "source": "openai_compatible_api",
  "error": null
}
```

## `POST /api/rebuild-index`

重新读取 `knowledge_base/` 并生成 `vector_store/rag_vectors.json`。

响应：

```json
{
  "status": "ok",
  "chunks": 5,
  "vector_store_path": "E:\\harness_one\\vector_store\\rag_vectors.json"
}
```

## `GET /api/conversations`

读取历史会话列表，按最近更新时间倒序返回。

## `GET /api/conversations/{session_id}`

读取某个会话的摘要和消息明细。

## `DELETE /api/conversations/{session_id}`

删除指定历史会话。

响应：

```json
{
  "status": "deleted",
  "session_id": "history-demo"
}
```
