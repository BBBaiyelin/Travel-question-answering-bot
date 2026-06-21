# 太原旅游问答助手

基于 FastAPI 的太原旅游问答与智能推荐机器人，自带网页聊天界面。

## 功能特性

- **知识库优先 RAG 问答**：太原景点门票、交通、开放时间、美食、住宿。
- **智能推荐系统**：综合「时间/季节 + 实时天气与温度 + 景点热度 + 室内外属性」给出景点推荐与理由。
- **可插拔天气数据源**：ModelScope 天气 MCP 优先，失败时自动降级网页搜索。
- **网页搜索兜底**：Bing 搜索 MCP 优先，降级 Tavily；低置信度问题自动触发。
- **会话记忆**：多会话隔离，超长历史自动摘要裁剪。
- **双模型模式**：OpenAI 兼容 API / 本地 Transformers，支持 LoRA 与量化，页面可实时切换。

> **安全提示**：所有密钥（`QWEN_API_KEY`、`MODELSCOPE_TOKEN`、`WEB_SEARCH_MCP_TOKEN`、`TAVILY_API_KEY`）只通过环境变量或 `.env` 注入，`.env` 已被 `.gitignore` 忽略，**不会进入仓库**。请勿把真实 Key 写入代码。

---

## 一、快速开始

### 1. 安装依赖

```powershell
cd E:\harness_one
conda activate qwen-chatbot          # 或自建 venv
python -m pip install -r requirements.txt
```

如需本地 Transformers 模型，再装：

```powershell
python -m pip install -r requirements-local-model.txt
```

### 2. 配置 `.env`（推荐方式）

在项目根目录复制 `.env.example` 为 `.env`，填入你的配置。启动时会自动加载，**无需手动设置环境变量**。

最小可用配置（以 ModelScope 为例）：

```ini
MODEL_PROVIDER=openai_compatible
QWEN_BASE_URL=https://api-inference.modelscope.cn/v1
QWEN_MODEL_NAME=ZhipuAI/GLM-5
QWEN_API_KEY=你的_ModelScope_Key
```

### 3. 构建知识库索引并启动

```powershell
python scripts/build_vector_store.py     # 生成 vector_store/rag_vectors.json
python -m src.main
```

浏览器打开 **http://localhost:8000** 即可使用。

> 仓库已包含前端编译产物（`src/web/static/`），clone 后无需安装 node 即可直接启动带界面的服务。仅当你修改了前端源码时才需要重新构建（见「前端开发」）。

---

## 二、模型配置

支持两种配置途径，**页面配置优先于 `.env` 默认值**，切换模型无需重启服务。

### 途径 A：网页页面配置

打开首页，在模型配置区选择：

- **API 接口**：填写「模型 API 地址 / 模型名称 / API Key」。Key 会以 `Authorization: Bearer <Key>` 发送；若已在 `.env` 配了 `QWEN_API_KEY`，页面可留空。
- **本地模型**：填写「本地模型目录 / LoRA 目录(可选) / 量化方式(none/4bit/8bit)」。

> 页面下拉的模型列表来自接口的 `/v1/models`，可能包含当前无推理后端的模型；若选中后报错降级，请换一个可用模型。

### 途径 B：`.env` 默认值

**OpenAI 兼容 API 模式：**

```ini
MODEL_PROVIDER=openai_compatible
QWEN_BASE_URL=https://api-inference.modelscope.cn/v1
QWEN_MODEL_NAME=ZhipuAI/GLM-5
QWEN_API_KEY=你的Key
```

**本地 Transformers 模式：**

```ini
MODEL_PROVIDER=local_transformers
LOCAL_MODEL_PATH=E:\models\Qwen3.5-2B
LOCAL_LORA_PATH=
LOCAL_QUANTIZATION=4bit
```

> 8G 显存建议使用轻量或量化模型；不建议在 8G 上做全参数微调，也不建议先 merge LoRA 再量化（优先量化基座 + LoRA 推理）。

---

## 三、天气与网页搜索（MCP）

助手会自动识别意图：普通问答走知识库；天气类问题调用天气 Skill；推荐类问题触发推荐系统；低置信度问题走网页搜索兜底。回答均标注来源：`[知识库]` / `[天气-YYYY-MM-DD]` / `[网页查询-YYYY-MM-DD]`。

### 天气数据源（可插拔 + 自动降级）

优先级：**天气 MCP → 网页搜索 → 仅按热度/季节**。

```ini
# ModelScope 天气 MCP（streamable_http）。此类网关 URL 自带鉴权，无需单独 token
WEATHER_MCP_URL=https://mcp.api-inference.modelscope.net/<你的id>/mcp
# 若你的 MCP 网关需要令牌，再填（自带鉴权的网关留空即可）
MODELSCOPE_TOKEN=
```

工具约定：`get_weather(city, units=metric, lang=zh_cn)`，返回结构化 JSON。

### 网页搜索

优先级：**Bing 搜索 MCP → Tavily → 失败兜底**。

```ini
# Bing 搜索 MCP（streamable_http），此网关需 Bearer token
WEB_SEARCH_MCP_URL=https://mcp.api-inference.modelscope.net/<你的id>/mcp
WEB_SEARCH_MCP_TOKEN=你的Key
# 可选：未配置 Bing MCP 时的降级搜索
TAVILY_API_KEY=
```

工具约定：`bing_search(query, count, offset)`，返回 `results[]`（title/url/snippet）。

通用 MCP 客户端见 `src/skills/mcp_client.py`（streamable_http 握手 + 工具调用，天气与搜索复用同一实现）。

---

## 四、知识库与推荐

### 知识库

默认目录 `knowledge_base/`，支持 `.md` / `.txt` / `.pdf`：

- `taiyuan_attractions.md`：核心景点（门票、交通、亮点、建议时长）
- `taiyuan_travel_tips.md`：季节、交通、美食、住宿、行程建议

新增/修改景点后需重建索引：

```powershell
python scripts/build_vector_store.py
```

> 新增景点时请同步更新 `src/recommend/attractions.py` 的结构化元数据，使推荐系统能为新景点打分。

### 推荐打分因子

实现见 `src/recommend/recommender.py`：景点热度（1–5）、季节适游期、实时天气（雨雪降权户外、加权室内）、实时温度（超出舒适区降权户外）。

---

## 五、环境变量清单

| 变量 | 默认值 | 说明 |
|------|--------|------|
| `PORT` / `APP_PORT` | `8000` | 监听端口，优先读平台注入的 `PORT` |
| `APP_HOST` | `0.0.0.0` | 监听地址 |
| `ALLOWED_ORIGINS` | `*` | CORS 来源，逗号分隔；为 `*` 时自动关闭 credentials |
| `MODEL_PROVIDER` | `openai_compatible` | `openai_compatible` 或 `local_transformers` |
| `QWEN_BASE_URL` | siliconflow | OpenAI 兼容接口地址 |
| `QWEN_MODEL_NAME` | — | 模型名，如 `ZhipuAI/GLM-5` |
| `QWEN_API_KEY` | 空 | 接口 Key（经环境变量注入） |
| `LOCAL_MODEL_PATH` | `E:\models\Qwen3.5-2B` | 本地模型目录 |
| `LOCAL_LORA_PATH` | 空 | LoRA 目录 |
| `LOCAL_QUANTIZATION` | `none` | `none` / `4bit` / `8bit` |
| `MODEL_TIMEOUT_SECONDS` | `60` | 推理超时 |
| `RAG_CONFIDENCE_THRESHOLD` | `0.7` | 检索置信度阈值，低于则走网页搜索 |
| `WEATHER_MCP_URL` | 空 | 天气 MCP 地址；留空降级网页搜索 |
| `MODELSCOPE_TOKEN` | 空 | 天气 MCP 令牌（网关自带鉴权时留空） |
| `WEB_SEARCH_MCP_URL` | 空 | Bing 搜索 MCP 地址；优先于 Tavily |
| `WEB_SEARCH_MCP_TOKEN` | 空 | Bing 搜索 MCP 的 Bearer token |
| `TAVILY_API_KEY` | 空 | 搜索兜底 Key |
| `WEATHER_CITY` | `太原` | 天气默认城市 |

完整示例见 `.env.example`。

---

## 六、Docker 与平台部署

```bash
docker build -t qwen-chatbot .
docker run -p 8000:8000 -e QWEN_API_KEY=你的Key qwen-chatbot
```

`docker-compose up` 亦可，密钥通过环境变量注入。监听端口优先读 `$PORT`，无需改代码即可适配 Render / Railway / Fly.io 等平台。前端与后端不同源时，把 `ALLOWED_ORIGINS` 设为具体域名。

---

## 七、前端开发

仅当修改前端源码（`frontend/`）时需要：

```powershell
cd frontend
npm install
npm run build      # 产物输出到 ../src/web/static，后端直接托管
```

本地热更新开发：`npm run dev`（默认 5173，已代理 `/api` 到 8000）。

---

## 八、LoRA 微调与量化（可选）

```powershell
python scripts/train_lora.py `
  --model-name-or-path E:\models\Qwen3.5-2B `
  --dataset-path E:\harness_one\data\finetune\taiyuan_travel_sample.jsonl `
  --output-dir E:\harness_one\artifacts\lora\qwen35_2b_travel `
  --use-4bit --gradient-checkpointing
```

导出量化运行清单：

```powershell
python scripts/export_quantized_runtime.py `
  --base-model-path E:\models\Qwen3.5-2B `
  --adapter-path E:\harness_one\artifacts\lora\qwen35_2b_travel `
  --quantization 4bit `
  --output-dir E:\harness_one\artifacts\runtime\qwen35_2b_4bit
```

---

## 九、常见问题

**Q：回答总是「降级 / 兜底」，没经过模型？**

1. 确认 `.env` 的 `QWEN_BASE_URL` / `QWEN_MODEL_NAME` / `QWEN_API_KEY` 正确。
2. 确认所选模型当前有推理后端（部分模型在列表里但调用报 `has no provider supported`）。
3. **ModelScope 免费推理按模型每日配额**，超额返回 429「exceeded today's quota」——换一个模型或次日再试。`llm.py` 对配额型 429 会快速失败，对空响应 / 5xx / 普通限流会自动重试。

**Q：前端显示的模型不对？** 页面配置会缓存在浏览器；刷新页面会优先采用后端 `/api/config` 的运行时默认值。

---

## 十、项目结构

```text
src/
├── api/          # FastAPI 路由、聊天接口、模型列表、重建索引
├── chain/        # 问答链路（含推荐/天气意图分支）
├── recommend/    # 推荐引擎与景点结构化元数据
├── retriever/    # 切分、向量构建、混合检索
├── skills/       # 网页搜索 / 天气 Skill / 通用 MCP 客户端
├── memory/       # 会话记忆与裁剪
├── models/       # 模型接入（OpenAI 兼容 / 本地 Transformers）
├── prompts/      # System Prompt 与 few-shot
├── tools/        # 安全过滤
├── config/       # 配置中心 settings.py
└── web/static/   # 前端编译产物（后端托管）
frontend/         # React + Vite + TS 前端源码
knowledge_base/   # 太原旅游知识库
scripts/          # 构建、下载、训练、量化脚本
tests/            # 单元测试
docs/             # API / ARCHITECTURE / SKILLS
```

核心文件：`src/api/server.py`、`src/chain/rag_chain.py`、`src/recommend/recommender.py`、`src/skills/weather.py`、`src/skills/web_search.py`、`src/skills/mcp_client.py`、`src/config/settings.py`。

---

## 十一、测试与验证

```powershell
python scripts/build_vector_store.py
python scripts/evaluate_retrieval.py
python -m pytest
python -m compileall src scripts tests
```
