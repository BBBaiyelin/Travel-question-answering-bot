from __future__ import annotations

from dataclasses import asdict
from datetime import datetime
import json
import logging
import os
from pathlib import Path
from typing import Any, Literal

import httpx
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from src.chain.rag_chain import RAGChain
from src.config.settings import ModelConfigOverride, get_settings
from src.memory.conversation_memory import ConversationPreview, Message
from src.retriever.faiss_retriever import FaissRetriever
from src.tools.safety_filter import filter_model_output


settings = get_settings()
app = FastAPI(title=settings.app_name)
chain = RAGChain()
logger = logging.getLogger(__name__)

_allowed_origins_raw = os.getenv("ALLOWED_ORIGINS", "*").strip()
_allowed_origins = [origin.strip() for origin in _allowed_origins_raw.split(",") if origin.strip()] or ["*"]
_allow_all_origins = _allowed_origins == ["*"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=_allowed_origins,
    allow_credentials=not _allow_all_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)

STATIC_DIR = Path(__file__).resolve().parents[1] / "web" / "static"
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


class ChatModelConfig(BaseModel):
    provider: Literal["openai_compatible", "local_transformers"] | None = None
    api_base_url: str | None = Field(default=None, max_length=500)
    api_model_name: str | None = Field(default=None, max_length=200)
    api_key: str | None = Field(default=None, max_length=1000)
    local_model_path: str | None = Field(default=None, max_length=500)
    local_lora_path: str | None = Field(default=None, max_length=500)
    local_quantization: Literal["none", "4bit", "8bit"] | None = None
    local_device_map: str | None = Field(default=None, max_length=100)

    def to_override(self) -> ModelConfigOverride:
        return ModelConfigOverride(
            provider=self._clean(self.provider),
            qwen_base_url=self._clean(self.api_base_url),
            qwen_model_name=self._clean(self.api_model_name),
            qwen_api_key=self._clean(self.api_key),
            local_model_path=self._clean(self.local_model_path),
            local_lora_path=self._clean(self.local_lora_path),
            local_quantization=self._clean(self.local_quantization),
            local_device_map=self._clean(self.local_device_map),
        )

    @staticmethod
    def _clean(value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    session_id: str | None = None
    llm_config: ChatModelConfig | None = None


class ChatResponseModel(BaseModel):
    session_id: str
    answer: str
    source: str
    confidence: float
    used_web_search: bool
    memory_summary: str


class ConversationMessageModel(BaseModel):
    role: str
    content: str
    created_at: str


class ConversationPreviewModel(BaseModel):
    session_id: str
    title: str
    preview: str
    updated_at: str
    message_count: int


class ConversationDetailModel(BaseModel):
    session_id: str
    summary: str
    messages: list[ConversationMessageModel]


class RuntimeConfigModel(BaseModel):
    model_provider: str
    qwen_base_url: str
    qwen_model_name: str
    qwen_api_key_configured: bool
    local_model_path: str
    local_lora_path: str
    local_quantization: str
    confidence_threshold: float
    vector_store_exists: bool
    vector_store_chunks: int
    knowledge_base_path: str
    vector_store_path: str


class ModelInfoModel(BaseModel):
    id: str
    label: str
    provider: str
    source: str
    available: bool = True


class ModelListRequest(BaseModel):
    llm_config: ChatModelConfig | None = None


class ModelListResponseModel(BaseModel):
    provider: str
    models: list[ModelInfoModel]
    selected_model: str
    api_base_url: str
    api_key_configured: bool
    local_model_path: str
    local_lora_path: str
    local_quantization: str
    refreshed_at: str
    source: str
    error: str | None = None


class RebuildIndexResponseModel(BaseModel):
    status: str
    chunks: int
    vector_store_path: str


class DeleteConversationResponseModel(BaseModel):
    status: str
    session_id: str


def vector_store_chunk_count(path: Path) -> int:
    if not path.exists():
        return 0
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return 0
    return len(payload.get("chunks", []))


def _clean_override(value: str | None, fallback: str) -> str:
    if value is None:
        return fallback
    cleaned = value.strip()
    return cleaned or fallback


def _effective_model_config(model_config: ChatModelConfig | None) -> dict[str, str]:
    override = model_config.to_override() if model_config else ModelConfigOverride()
    return {
        "provider": _clean_override(override.provider, settings.model_provider),
        "api_base_url": _clean_override(override.qwen_base_url, settings.qwen_base_url),
        "api_model_name": _clean_override(override.qwen_model_name, settings.qwen_model_name),
        "api_key": _clean_override(override.qwen_api_key, settings.qwen_api_key),
        "local_model_path": _clean_override(override.local_model_path, settings.local_model_path),
        "local_lora_path": _clean_override(override.local_lora_path, settings.local_lora_path),
        "local_quantization": _clean_override(override.local_quantization, settings.local_quantization),
    }


def _model_list_url(base_url: str) -> str:
    cleaned = base_url.rstrip("/")
    if cleaned.endswith("/v1"):
        return f"{cleaned}/models"
    return f"{cleaned}/v1/models"


def _model_label(model_id: str) -> str:
    return model_id.rstrip("/").split("/")[-1] or model_id


def _parse_openai_models(payload: dict[str, Any]) -> list[str]:
    ids: list[str] = []
    seen: set[str] = set()
    items = payload.get("data", [])
    if not isinstance(items, list):
        return ids

    for item in items:
        model_id = ""
        if isinstance(item, str):
            model_id = item
        elif isinstance(item, dict):
            raw_id = item.get("id") or item.get("root") or item.get("name")
            model_id = raw_id if isinstance(raw_id, str) else ""
        model_id = model_id.strip()
        if model_id and model_id not in seen:
            seen.add(model_id)
            ids.append(model_id)

    return ids


def _configured_model_info(model_id: str, provider: str, source: str, available: bool = True) -> ModelInfoModel:
    return ModelInfoModel(
        id=model_id,
        label=_model_label(model_id),
        provider=provider,
        source=source,
        available=available,
    )


def _openai_compatible_models(config: dict[str, str]) -> tuple[list[ModelInfoModel], str, str | None]:
    selected_model = config["api_model_name"]
    headers = {}
    if config["api_key"]:
        headers["Authorization"] = f"Bearer {config['api_key']}"

    try:
        with httpx.Client(timeout=min(settings.model_timeout_seconds, 10)) as client:
            response = client.get(_model_list_url(config["api_base_url"]), headers=headers)
            response.raise_for_status()
            payload = response.json()
    except Exception as exc:  # noqa: BLE001 - model list refresh should not break config editing
        fallback = [_configured_model_info(selected_model, "openai_compatible", "configured", available=False)]
        return fallback, "configured_fallback", str(exc)

    model_ids = _parse_openai_models(payload)
    models = [_configured_model_info(model_id, "openai_compatible", "api") for model_id in model_ids]
    if selected_model and selected_model not in {item.id for item in models}:
        models.insert(0, _configured_model_info(selected_model, "openai_compatible", "configured"))

    if not models and selected_model:
        models.append(_configured_model_info(selected_model, "openai_compatible", "configured", available=False))

    return models, "openai_compatible_api", None


def _local_models(config: dict[str, str]) -> tuple[list[ModelInfoModel], str, str | None]:
    models = [
        _configured_model_info(
            config["local_model_path"],
            "local_transformers",
            "local_model_path",
            available=Path(config["local_model_path"]).exists(),
        )
    ]
    if config["local_lora_path"]:
        models.append(
            _configured_model_info(
                config["local_lora_path"],
                "local_transformers",
                "local_lora_path",
                available=Path(config["local_lora_path"]).exists(),
            )
        )
    return models, "local_configuration", None


@app.get("/")
def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/config", response_model=RuntimeConfigModel)
def runtime_config() -> RuntimeConfigModel:
    return RuntimeConfigModel(
        model_provider=settings.model_provider,
        qwen_base_url=settings.qwen_base_url,
        qwen_model_name=settings.qwen_model_name,
        qwen_api_key_configured=bool(settings.qwen_api_key),
        local_model_path=settings.local_model_path,
        local_lora_path=settings.local_lora_path,
        local_quantization=settings.local_quantization,
        confidence_threshold=settings.confidence_threshold,
        vector_store_exists=settings.vector_store_path.exists(),
        vector_store_chunks=vector_store_chunk_count(settings.vector_store_path),
        knowledge_base_path=str(settings.knowledge_base_path),
        vector_store_path=str(settings.vector_store_path),
    )


@app.post("/api/models/refresh", response_model=ModelListResponseModel)
def refresh_models(request: ModelListRequest) -> ModelListResponseModel:
    config = _effective_model_config(request.llm_config)
    if config["provider"] == "local_transformers":
        models, source, error = _local_models(config)
        selected_model = config["local_model_path"]
    else:
        models, source, error = _openai_compatible_models(config)
        selected_model = config["api_model_name"]

    return ModelListResponseModel(
        provider=config["provider"],
        models=models,
        selected_model=selected_model,
        api_base_url=config["api_base_url"],
        api_key_configured=bool(config["api_key"]),
        local_model_path=config["local_model_path"],
        local_lora_path=config["local_lora_path"],
        local_quantization=config["local_quantization"],
        refreshed_at=datetime.now().isoformat(timespec="seconds"),
        source=source,
        error=error,
    )


@app.get("/api/conversations", response_model=list[ConversationPreviewModel])
def conversations() -> list[ConversationPreviewModel]:
    previews: list[ConversationPreview] = chain.memory.list_sessions()
    return [ConversationPreviewModel(**asdict(item)) for item in previews]


@app.get("/api/conversations/{session_id}", response_model=ConversationDetailModel)
def conversation_detail(session_id: str) -> ConversationDetailModel:
    state = chain.memory.load(session_id)
    if not state.messages:
        raise HTTPException(status_code=404, detail="conversation not found")

    messages: list[Message] = state.messages
    return ConversationDetailModel(
        session_id=state.session_id,
        summary=state.summary,
        messages=[ConversationMessageModel(**asdict(item)) for item in messages],
    )


@app.delete("/api/conversations/{session_id}", response_model=DeleteConversationResponseModel)
def delete_conversation(session_id: str) -> DeleteConversationResponseModel:
    deleted = chain.memory.delete(session_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="conversation not found")
    return DeleteConversationResponseModel(status="deleted", session_id=session_id)


@app.post("/api/chat", response_model=ChatResponseModel)
def chat(request: ChatRequest) -> ChatResponseModel:
    try:
        model_config = request.llm_config.to_override() if request.llm_config else None
        response = chain.invoke(request.message, request.session_id, model_config)
        return ChatResponseModel(**asdict(response))
    except Exception:  # noqa: BLE001 - unexpected request failures must degrade safely
        logger.exception("Chat request failed")
        session_id = request.session_id or chain.memory.new_session_id()
        safe_answer = filter_model_output("抱歉，服务暂时不可用，请稍后重试，或查询景区官方信息。").text
        try:
            memory_summary = chain.memory.load(session_id).summary
        except Exception:  # noqa: BLE001 - fallback response should not fail on memory reads
            memory_summary = ""

        return ChatResponseModel(
            session_id=session_id,
            answer=safe_answer,
            source="系统降级",
            confidence=0.0,
            used_web_search=False,
            memory_summary=memory_summary,
        )


@app.post("/api/rebuild-index", response_model=RebuildIndexResponseModel)
def rebuild_index() -> RebuildIndexResponseModel:
    count = FaissRetriever().build()
    return RebuildIndexResponseModel(status="ok", chunks=count, vector_store_path=str(settings.vector_store_path))
