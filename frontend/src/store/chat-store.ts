import { create } from "zustand";
import { createJSONStorage, persist } from "zustand/middleware";
import { compactText, createId } from "../lib/utils";
import type {
  ChatMessage,
  ConversationPreview,
  ModelConfigForm,
  RuntimeConfig,
  WeatherPayload,
} from "../types/chat";

interface ChatStoreState {
  currentSessionId: string;
  messagesBySession: Record<string, ChatMessage[]>;
  summariesBySession: Record<string, string>;
  conversationPreviews: ConversationPreview[];
  titleOverrides: Record<string, string>;
  runtimeConfig?: RuntimeConfig;
  modelConfig: ModelConfigForm;
  lastWeather?: WeatherPayload;
  startConversation: () => string;
  setCurrentSessionId: (sessionId: string) => void;
  appendMessage: (sessionId: string, message: ChatMessage) => void;
  updateMessage: (sessionId: string, messageId: string, updater: (message: ChatMessage) => ChatMessage) => void;
  hydrateConversation: (sessionId: string, messages: ChatMessage[], summary?: string) => void;
  mergeConversations: (items: ConversationPreview[]) => void;
  renameConversation: (sessionId: string, title: string) => void;
  removeConversationLocal: (sessionId: string) => void;
  setRuntimeConfig: (config: RuntimeConfig) => void;
  setModelConfig: (config: ModelConfigForm) => void;
  setLastWeather: (weather?: WeatherPayload) => void;
  setConversationSummary: (sessionId: string, summary: string) => void;
}

export const defaultModelConfig: ModelConfigForm = {
  provider: "openai_compatible",
  api_base_url: "https://api-inference.modelscope.cn/v1",
  api_model_name: "ZhipuAI/GLM-5.1",
  api_key: "",
  local_model_path: "E:\\models\\Qwen3.5-2B",
  local_lora_path: "",
  local_quantization: "4bit",
};

function nowIso() {
  return new Date().toISOString();
}

function previewFromMessages(
  sessionId: string,
  messages: ChatMessage[],
  previous?: ConversationPreview,
  titleOverride?: string,
): ConversationPreview {
  const firstUser = messages.find((item) => item.role === "user" && item.content.trim());
  const latest = [...messages].reverse().find((item) => item.content.trim());

  return {
    session_id: sessionId,
    title: titleOverride || previous?.title || compactText(firstUser?.content || "新对话", 18),
    preview: compactText(latest?.content || "等待开始对话", 44),
    updated_at: latest?.createdAt || previous?.updated_at || nowIso(),
    message_count: messages.length || previous?.message_count || 0,
    localOnly: previous?.localOnly ?? true,
  };
}

function sortConversations(items: ConversationPreview[]) {
  return [...items].sort((a, b) => {
    const left = new Date(a.updated_at).getTime();
    const right = new Date(b.updated_at).getTime();
    return right - left;
  });
}

export const useChatStore = create<ChatStoreState>()(
  persist(
    (set) => ({
      currentSessionId: "",
      messagesBySession: {},
      summariesBySession: {},
      conversationPreviews: [],
      titleOverrides: {},
      modelConfig: defaultModelConfig,
      startConversation: () => {
        const sessionId = createId("session");
        const preview = previewFromMessages(sessionId, []);
        set((state) => ({
          currentSessionId: sessionId,
          messagesBySession: {
            ...state.messagesBySession,
            [sessionId]: [],
          },
          conversationPreviews: sortConversations([preview, ...state.conversationPreviews]),
        }));
        return sessionId;
      },
      setCurrentSessionId: (sessionId) => {
        set({ currentSessionId: sessionId });
      },
      appendMessage: (sessionId, message) => {
        set((state) => {
          const nextMessages = [...(state.messagesBySession[sessionId] || []), message];
          const previous = state.conversationPreviews.find((item) => item.session_id === sessionId);
          const nextPreview = previewFromMessages(
            sessionId,
            nextMessages,
            previous,
            state.titleOverrides[sessionId],
          );
          const rest = state.conversationPreviews.filter((item) => item.session_id !== sessionId);

          return {
            messagesBySession: {
              ...state.messagesBySession,
              [sessionId]: nextMessages,
            },
            conversationPreviews: sortConversations([nextPreview, ...rest]),
          };
        });
      },
      updateMessage: (sessionId, messageId, updater) => {
        set((state) => {
          const nextMessages = (state.messagesBySession[sessionId] || []).map((message) =>
            message.id === messageId ? updater(message) : message,
          );
          const previous = state.conversationPreviews.find((item) => item.session_id === sessionId);
          const nextPreview = previewFromMessages(
            sessionId,
            nextMessages,
            previous,
            state.titleOverrides[sessionId],
          );
          const rest = state.conversationPreviews.filter((item) => item.session_id !== sessionId);

          return {
            messagesBySession: {
              ...state.messagesBySession,
              [sessionId]: nextMessages,
            },
            conversationPreviews: sortConversations([nextPreview, ...rest]),
          };
        });
      },
      hydrateConversation: (sessionId, messages, summary = "") => {
        set((state) => {
          const previous = state.conversationPreviews.find((item) => item.session_id === sessionId);
          const nextPreview = previewFromMessages(
            sessionId,
            messages,
            previous,
            state.titleOverrides[sessionId],
          );
          const rest = state.conversationPreviews.filter((item) => item.session_id !== sessionId);

          return {
            currentSessionId: sessionId,
            messagesBySession: {
              ...state.messagesBySession,
              [sessionId]: messages,
            },
            summariesBySession: {
              ...state.summariesBySession,
              [sessionId]: summary,
            },
            conversationPreviews: sortConversations([nextPreview, ...rest]),
          };
        });
      },
      mergeConversations: (items) => {
        set((state) => {
          const byId = new Map(state.conversationPreviews.map((item) => [item.session_id, item]));
          for (const item of items) {
            const local = byId.get(item.session_id);
            byId.set(item.session_id, {
              ...item,
              title: state.titleOverrides[item.session_id] || local?.title || item.title,
              localOnly: false,
            });
          }

          return {
            conversationPreviews: sortConversations([...byId.values()]),
          };
        });
      },
      renameConversation: (sessionId, title) => {
        const cleaned = title.trim();
        if (!cleaned) {
          return;
        }

        set((state) => ({
          titleOverrides: {
            ...state.titleOverrides,
            [sessionId]: cleaned,
          },
          conversationPreviews: state.conversationPreviews.map((item) =>
            item.session_id === sessionId ? { ...item, title: cleaned } : item,
          ),
        }));
      },
      removeConversationLocal: (sessionId) => {
        set((state) => {
          const messagesBySession = { ...state.messagesBySession };
          const summariesBySession = { ...state.summariesBySession };
          const titleOverrides = { ...state.titleOverrides };
          const conversationPreviews = state.conversationPreviews.filter((item) => item.session_id !== sessionId);
          delete messagesBySession[sessionId];
          delete summariesBySession[sessionId];
          delete titleOverrides[sessionId];

          return {
            currentSessionId: state.currentSessionId === sessionId ? conversationPreviews[0]?.session_id || "" : state.currentSessionId,
            messagesBySession,
            summariesBySession,
            titleOverrides,
            conversationPreviews,
          };
        });
      },
      setRuntimeConfig: (config) => {
        set({ runtimeConfig: config });
      },
      setModelConfig: (config) => {
        set({ modelConfig: config });
      },
      setLastWeather: (weather) => {
        set({ lastWeather: weather });
      },
      setConversationSummary: (sessionId, summary) => {
        set((state) => ({
          summariesBySession: {
            ...state.summariesBySession,
            [sessionId]: summary,
          },
        }));
      },
    }),
    {
      name: "harness-one-chat-state",
      storage: createJSONStorage(() => localStorage),
      partialize: (state) => ({
        currentSessionId: state.currentSessionId,
        messagesBySession: state.messagesBySession,
        summariesBySession: state.summariesBySession,
        conversationPreviews: state.conversationPreviews,
        titleOverrides: state.titleOverrides,
        modelConfig: state.modelConfig,
        lastWeather: state.lastWeather,
      }),
    },
  ),
);

export function selectCurrentMessages(state: ChatStoreState) {
  return state.currentSessionId ? state.messagesBySession[state.currentSessionId] || [] : [];
}

export function selectCurrentSummary(state: ChatStoreState) {
  return state.currentSessionId ? state.summariesBySession[state.currentSessionId] || "" : "";
}
