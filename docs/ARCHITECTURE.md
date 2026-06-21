# 架构设计

本项目是一个基于 FastAPI 的太原旅游问答与推荐助手。核心链路为：安全过滤、意图识别（问候 / 推荐 / 天气 / 知识问答）、知识库检索、低置信度网页查询兜底、模型生成、安全过滤输出、会话记忆持久化。

## 核心模块

- `src/api/server.py`：HTTP API 与静态前端托管。
- `src/chain/rag_chain.py`：RAG 主流程编排，含推荐 / 天气意图分支。
- `src/recommend/recommender.py`：景点推荐引擎，结合热度、季节、天气与温度多因子打分。
- `src/recommend/attractions.py`：太原景点结构化元数据。
- `src/skills/weather.py`：天气查询 Skill，ModelScope MCP 优先，降级网页搜索。
- `src/retriever/vector_store.py`：知识库切分、哈希向量生成、向量检索。
- `src/retriever/hybrid_retriever.py`：向量相似度 + 关键词 / 标题混合重排。
- `src/memory/conversation_memory.py`：会话记忆，超过 20 条消息后摘要旧消息并保留最近消息。
- `src/tools/safety_filter.py`：统一输入输出安全过滤。
- `src/skills/web_search.py`：网页查询 Skill，返回结果包含爬取时间。

## 降级策略

模型接口超时或不可用时，链路不会直接报错给用户，而是返回基于检索上下文的短答案，或返回“这个问题稍等，我再想想”。

