export type ChatRole = "user" | "assistant";

export type ToolStatus = "running" | "complete" | "error";

export interface ToolRecord {
  id: string;
  toolName: "planner" | "weather" | "time" | "knowledge_base";
  title: string;
  input: string;
  status: ToolStatus;
  result?: string;
  startedAt: string;
  completedAt?: string;
}

export interface QuickAction {
  id: "forecast" | "clothing" | "travel";
  label: string;
  prompt: string;
}

export interface ChatMessage {
  id: string;
  sessionId: string;
  role: ChatRole;
  content: string;
  createdAt: string;
  streaming?: boolean;
  source?: string;
  confidence?: number;
  usedWebSearch?: boolean;
  toolEvents?: ToolRecord[];
  quickActions?: QuickAction[];
}

export interface ConversationPreview {
  session_id: string;
  title: string;
  preview: string;
  updated_at: string;
  message_count: number;
  localOnly?: boolean;
}

export interface ConversationMessageModel {
  role: ChatRole;
  content: string;
  created_at: string;
}

export interface ConversationDetail {
  session_id: string;
  summary: string;
  messages: ConversationMessageModel[];
}

export interface RuntimeConfig {
  model_provider: "openai_compatible" | "local_transformers" | string;
  qwen_base_url: string;
  qwen_model_name: string;
  qwen_api_key_configured: boolean;
  local_model_path: string;
  local_lora_path: string;
  local_quantization: "none" | "4bit" | "8bit" | string;
  confidence_threshold: number;
  vector_store_exists: boolean;
  vector_store_chunks: number;
  knowledge_base_path: string;
  vector_store_path: string;
}

export interface ModelInfo {
  id: string;
  label: string;
  provider: string;
  source: string;
  available: boolean;
}

export interface ModelListResponse {
  provider: string;
  models: ModelInfo[];
  selected_model: string;
  api_base_url: string;
  api_key_configured: boolean;
  local_model_path: string;
  local_lora_path: string;
  local_quantization: string;
  refreshed_at: string;
  source: string;
  error?: string | null;
}

export interface ChatResponseModel {
  session_id: string;
  answer: string;
  source: string;
  confidence: number;
  used_web_search: boolean;
  memory_summary: string;
}

export interface ModelConfigForm {
  provider: "openai_compatible" | "local_transformers";
  api_base_url: string;
  api_model_name: string;
  api_key: string;
  local_model_path: string;
  local_lora_path: string;
  local_quantization: "none" | "4bit" | "8bit";
}

export interface WeatherPayload {
  city: string;
  condition: string;
  temperature: number;
  humidity: number;
  windDirection: string;
  windPower: string;
  dateLabel: string;
}

export interface ChainDonePayload {
  sessionId: string;
  answer: string;
  source: string;
  confidence: number;
  usedWebSearch: boolean;
  quickActions?: QuickAction[];
  weather?: WeatherPayload;
  memorySummary?: string;
}

export type ChainEvent =
  | {
      type: "tool_call";
      record: ToolRecord;
    }
  | {
      type: "tool_result";
      recordId: string;
      result: string;
    }
  | {
      type: "token";
      token: string;
    }
  | {
      type: "done";
      payload: ChainDonePayload;
    };
