from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from src.models.llm import QwenLLM


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_LOCAL_MODEL_PATH = r"E:\models\Qwen3.5-2B"


def _load_env_file() -> None:
    """启动时加载项目根目录的 .env（best-effort，未安装 python-dotenv 时静默跳过）。"""
    try:
        from dotenv import load_dotenv
    except ImportError:
        return
    load_dotenv(PROJECT_ROOT / ".env")


_load_env_file()


@dataclass(frozen=True, slots=True)
class Settings:
    app_name: str = "太原旅游问答助手"
    host: str = "0.0.0.0"
    port: int = 8000
    model_provider: str = "openai_compatible"
    qwen_base_url: str = "https://api.siliconflow.cn/v1"
    qwen_model_name: str = "Qwen/Qwen3-8B"
    qwen_api_key: str = ""
    local_model_path: str = DEFAULT_LOCAL_MODEL_PATH
    local_lora_path: str = ""
    local_quantization: str = "none"
    local_device_map: str = "auto"
    model_timeout_seconds: int = 60
    default_temperature: float = 0.3
    default_max_tokens: int = 500
    confidence_threshold: float = 0.7
    knowledge_base_path: Path = PROJECT_ROOT / "knowledge_base"
    vector_store_path: Path = PROJECT_ROOT / "vector_store" / "rag_vectors.json"
    conversations_path: Path = PROJECT_ROOT / "data" / "conversations"
    memory_max_messages: int = 20
    memory_keep_recent_messages: int = 8
    memory_summary_max_chars: int = 1200
    web_search_timeout_seconds: int = 10
    tavily_api_key: str = ""
    web_search_mcp_url: str = ""
    web_search_mcp_token: str = ""
    weather_city: str = "太原"
    weather_mcp_url: str = ""
    modelscope_token: str = ""


@dataclass(frozen=True, slots=True)
class ModelConfigOverride:
    provider: str | None = None
    qwen_base_url: str | None = None
    qwen_model_name: str | None = None
    qwen_api_key: str | None = None
    local_model_path: str | None = None
    local_lora_path: str | None = None
    local_quantization: str | None = None
    local_device_map: str | None = None


@lru_cache
def get_settings() -> Settings:
    return Settings(
        host=os.getenv("APP_HOST", "0.0.0.0"),
        port=int(os.getenv("PORT", os.getenv("APP_PORT", "8000"))),
        model_provider=os.getenv("MODEL_PROVIDER", "openai_compatible"),
        qwen_base_url=os.getenv("QWEN_BASE_URL", "https://api.siliconflow.cn/v1"),
        qwen_model_name=os.getenv("QWEN_MODEL_NAME", "Qwen/Qwen2.5-7B-Instruct"),
        qwen_api_key=os.getenv("QWEN_API_KEY", ""),
        local_model_path=os.getenv("LOCAL_MODEL_PATH", DEFAULT_LOCAL_MODEL_PATH),
        local_lora_path=os.getenv("LOCAL_LORA_PATH", ""),
        local_quantization=os.getenv("LOCAL_QUANTIZATION", "none"),
        local_device_map=os.getenv("LOCAL_DEVICE_MAP", "auto"),
        model_timeout_seconds=int(os.getenv("MODEL_TIMEOUT_SECONDS", "60")),
        default_temperature=float(os.getenv("MODEL_TEMPERATURE", "0.3")),
        default_max_tokens=int(os.getenv("MODEL_MAX_TOKENS", "500")),
        confidence_threshold=float(os.getenv("RAG_CONFIDENCE_THRESHOLD", "0.7")),
        tavily_api_key=os.getenv("TAVILY_API_KEY", ""),
        web_search_mcp_url=os.getenv("WEB_SEARCH_MCP_URL", ""),
        web_search_mcp_token=os.getenv("WEB_SEARCH_MCP_TOKEN", ""),
        weather_city=os.getenv("WEATHER_CITY", "太原"),
        weather_mcp_url=os.getenv("WEATHER_MCP_URL", ""),
        modelscope_token=os.getenv("MODELSCOPE_TOKEN", ""),
    )


def _pick_override(value: str | None, fallback: str) -> str:
    if value is None:
        return fallback
    cleaned = value.strip()
    return cleaned or fallback


def get_llm(
    temperature: float | None = None,
    max_tokens: int | None = None,
    override: ModelConfigOverride | None = None,
):
    settings = get_settings()
    provider = _pick_override(override.provider if override else None, settings.model_provider)
    if provider == "local_transformers":
        from src.models.local_transformers import LocalTransformersLLM

        return LocalTransformersLLM(
            model_name_or_path=_pick_override(
                override.local_model_path if override else None,
                settings.local_model_path,
            ),
            adapter_path=_pick_override(
                override.local_lora_path if override else None,
                settings.local_lora_path,
            )
            or None,
            quantization=_pick_override(
                override.local_quantization if override else None,
                settings.local_quantization,
            ),
            device_map=_pick_override(
                override.local_device_map if override else None,
                settings.local_device_map,
            ),
            temperature=settings.default_temperature if temperature is None else temperature,
            max_tokens=settings.default_max_tokens if max_tokens is None else max_tokens,
        )

    return QwenLLM(
        base_url=_pick_override(override.qwen_base_url if override else None, settings.qwen_base_url),
        model_name=_pick_override(override.qwen_model_name if override else None, settings.qwen_model_name),
        api_key=_pick_override(override.qwen_api_key if override else None, settings.qwen_api_key),
        timeout=settings.model_timeout_seconds,
        temperature=settings.default_temperature if temperature is None else temperature,
        max_tokens=settings.default_max_tokens if max_tokens is None else max_tokens,
    )
