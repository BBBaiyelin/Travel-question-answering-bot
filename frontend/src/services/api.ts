import type {
  ChatResponseModel,
  ConversationDetail,
  ConversationPreview,
  ModelListResponse,
  ModelConfigForm,
  RuntimeConfig,
} from "../types/chat";

declare global {
  interface Window {
    __APP_CONFIG__?: {
      apiBaseUrl?: string;
    };
  }
}

const DEV_FRONTEND_PORTS = new Set(["3000", "4173", "5000", "5173", "5500"]);

function resolveBackendBaseUrl() {
  const configured =
    window.__APP_CONFIG__?.apiBaseUrl ||
    document.querySelector<HTMLMetaElement>('meta[name="api-base-url"]')?.content ||
    localStorage.getItem("qwen-chat-api-base-url") ||
    "";

  if (configured) {
    return configured.replace(/\/$/, "");
  }

  const { protocol, hostname, port } = window.location;
  if (!port || port === "8000") {
    return "";
  }

  if (DEV_FRONTEND_PORTS.has(port)) {
    return `${protocol}//${hostname}:8000`;
  }

  return "";
}

const backendBaseUrl = resolveBackendBaseUrl();

async function parseError(response: Response) {
  const contentType = response.headers.get("content-type") || "";
  if (contentType.includes("application/json")) {
    const data = (await response.json()) as { detail?: string };
    return data.detail || JSON.stringify(data);
  }

  const text = (await response.text()).trim();
  return text || `HTTP ${response.status}`;
}

async function fetchJson<T>(path: string, options: RequestInit = {}) {
  const response = await fetch(`${backendBaseUrl}${path}`, options);
  if (!response.ok) {
    throw new Error(await parseError(response));
  }

  return (await response.json()) as T;
}

function cleanModelConfig(config: ModelConfigForm) {
  if (config.provider === "local_transformers") {
    return {
      provider: config.provider,
      local_model_path: config.local_model_path.trim(),
      local_lora_path: config.local_lora_path.trim(),
      local_quantization: config.local_quantization,
    };
  }

  return {
    provider: config.provider,
    api_base_url: config.api_base_url.trim(),
    api_model_name: config.api_model_name.trim(),
    api_key: config.api_key.trim(),
  };
}

function fullModelConfig(config: ModelConfigForm) {
  return {
    provider: config.provider,
    api_base_url: config.api_base_url.trim(),
    api_model_name: config.api_model_name.trim(),
    api_key: config.api_key.trim(),
    local_model_path: config.local_model_path.trim(),
    local_lora_path: config.local_lora_path.trim(),
    local_quantization: config.local_quantization,
  };
}

export function getRuntimeConfig() {
  return fetchJson<RuntimeConfig>("/api/config");
}

export function getConversations() {
  return fetchJson<ConversationPreview[]>("/api/conversations");
}

export function getConversation(sessionId: string) {
  return fetchJson<ConversationDetail>(`/api/conversations/${encodeURIComponent(sessionId)}`);
}

export function removeConversation(sessionId: string) {
  return fetchJson<{ status: string; session_id: string }>(`/api/conversations/${encodeURIComponent(sessionId)}`, {
    method: "DELETE",
  });
}

export function rebuildVectorIndex() {
  return fetchJson<{ status: string; chunks: number; vector_store_path: string }>("/api/rebuild-index", {
    method: "POST",
  });
}

export function refreshModelList(modelConfig: ModelConfigForm) {
  return fetchJson<ModelListResponse>("/api/models/refresh", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      llm_config: fullModelConfig(modelConfig),
    }),
  });
}

export function sendBackendChat(message: string, sessionId: string, modelConfig: ModelConfigForm) {
  return fetchJson<ChatResponseModel>("/api/chat", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      message,
      session_id: sessionId,
      llm_config: cleanModelConfig(modelConfig),
    }),
  });
}
