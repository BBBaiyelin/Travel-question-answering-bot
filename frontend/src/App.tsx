import { startTransition, useEffect, useState } from "react";
import { ChatWorkspace } from "./components/ChatWorkspace";
import { SkylineBackground } from "./components/SkylineBackground";
import { ModelSettings } from "./components/ModelSettings";
import { Sidebar } from "./components/Sidebar";
import { createId } from "./lib/utils";
import {
  getConversation,
  getConversations,
  getRuntimeConfig,
  rebuildVectorIndex,
  refreshModelList,
  removeConversation,
} from "./services/api";
import { streamLangChainResponse } from "./services/langchain-simulator";
import {
  defaultModelConfig,
  selectCurrentMessages,
  selectCurrentSummary,
  useChatStore,
} from "./store/chat-store";
import type { ChatMessage, ModelConfigForm, ModelListResponse, QuickAction, RuntimeConfig, ToolRecord } from "./types/chat";

function mergeRuntimeDefaults(savedConfig: ModelConfigForm, runtimeConfig: RuntimeConfig) {
  return {
    ...defaultModelConfig,
    ...savedConfig,
    provider: runtimeConfig.model_provider === "local_transformers" ? "local_transformers" : savedConfig.provider,
    api_base_url: runtimeConfig.qwen_base_url || savedConfig.api_base_url,
    api_model_name: runtimeConfig.qwen_model_name || savedConfig.api_model_name,
    local_model_path: runtimeConfig.local_model_path || savedConfig.local_model_path,
    local_lora_path: runtimeConfig.local_lora_path || savedConfig.local_lora_path,
    local_quantization:
      runtimeConfig.local_quantization === "none" ||
      runtimeConfig.local_quantization === "4bit" ||
      runtimeConfig.local_quantization === "8bit"
        ? runtimeConfig.local_quantization
        : savedConfig.local_quantization,
  };
}

function toChatMessages(sessionId: string, items: { role: "user" | "assistant"; content: string; created_at: string }[]): ChatMessage[] {
  return items.map((item, index) => ({
    id: `${sessionId}_${index}_${item.created_at}`,
    sessionId,
    role: item.role,
    content: item.content,
    createdAt: item.created_at,
  }));
}

export default function App() {
  const currentSessionId = useChatStore((state) => state.currentSessionId);
  const messages = useChatStore(selectCurrentMessages);
  const summary = useChatStore(selectCurrentSummary);
  const conversationPreviews = useChatStore((state) => state.conversationPreviews);
  const runtimeConfig = useChatStore((state) => state.runtimeConfig);
  const modelConfig = useChatStore((state) => state.modelConfig);
  const lastWeather = useChatStore((state) => state.lastWeather);

  const startConversation = useChatStore((state) => state.startConversation);
  const setCurrentSessionId = useChatStore((state) => state.setCurrentSessionId);
  const appendMessage = useChatStore((state) => state.appendMessage);
  const updateMessage = useChatStore((state) => state.updateMessage);
  const hydrateConversation = useChatStore((state) => state.hydrateConversation);
  const mergeConversations = useChatStore((state) => state.mergeConversations);
  const renameConversation = useChatStore((state) => state.renameConversation);
  const removeConversationLocal = useChatStore((state) => state.removeConversationLocal);
  const setRuntimeConfig = useChatStore((state) => state.setRuntimeConfig);
  const setModelConfig = useChatStore((state) => state.setModelConfig);
  const setLastWeather = useChatStore((state) => state.setLastWeather);
  const setConversationSummary = useChatStore((state) => state.setConversationSummary);

  const [booting, setBooting] = useState(true);
  const [sending, setSending] = useState(false);
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [rebuilding, setRebuilding] = useState(false);
  const [refreshingModels, setRefreshingModels] = useState(false);
  const [modelCatalog, setModelCatalog] = useState<ModelListResponse | undefined>();

  const activeTitle =
    conversationPreviews.find((item) => item.session_id === currentSessionId)?.title || "新对话";

  useEffect(() => {
    const bootstrap = async () => {
      try {
        const [runtime, conversations] = await Promise.all([getRuntimeConfig(), getConversations()]);
        setRuntimeConfig(runtime);
        setModelConfig(mergeRuntimeDefaults(useChatStore.getState().modelConfig, runtime));
        mergeConversations(conversations);
      } finally {
        setBooting(false);
      }
    };

    void bootstrap();
  }, [mergeConversations, setModelConfig, setRuntimeConfig]);

  useEffect(() => {
    if (!currentSessionId || messages.length) {
      return;
    }

    const loadSelectedConversation = async () => {
      try {
        const detail = await getConversation(currentSessionId);
        hydrateConversation(currentSessionId, toChatMessages(currentSessionId, detail.messages), detail.summary);
      } catch {
        // Local-only conversation or deleted server history can be kept in the persisted store.
      }
    };

    void loadSelectedConversation();
  }, [currentSessionId, hydrateConversation, messages.length]);

  const refreshConversations = async () => {
    const conversations = await getConversations();
    mergeConversations(conversations);
  };

  const handleSelectConversation = async (sessionId: string) => {
    startTransition(() => {
      setCurrentSessionId(sessionId);
    });

    try {
      const detail = await getConversation(sessionId);
      hydrateConversation(sessionId, toChatMessages(sessionId, detail.messages), detail.summary);
    } catch {
      // Local-only session keeps local state.
    }
  };

  const handleSend = async (message: string) => {
    if (sending) {
      return;
    }

    const sessionId = currentSessionId || startConversation();
    setCurrentSessionId(sessionId);
    setSending(true);

    const userMessage: ChatMessage = {
      id: createId("user"),
      sessionId,
      role: "user",
      content: message,
      createdAt: new Date().toISOString(),
    };

    const assistantMessageId = createId("assistant");
    const assistantMessage: ChatMessage = {
      id: assistantMessageId,
      sessionId,
      role: "assistant",
      content: "",
      createdAt: new Date().toISOString(),
      streaming: true,
      toolEvents: [],
    };

    appendMessage(sessionId, userMessage);
    appendMessage(sessionId, assistantMessage);

    try {
      for await (const event of streamLangChainResponse({
        query: message,
        sessionId,
        modelConfig,
        lastWeather,
      })) {
        if (event.type === "tool_call") {
          updateMessage(sessionId, assistantMessageId, (current) => ({
            ...current,
            toolEvents: [...(current.toolEvents || []), event.record],
          }));
        }

        if (event.type === "tool_result") {
          updateMessage(sessionId, assistantMessageId, (current) => ({
            ...current,
            toolEvents: (current.toolEvents || []).map((record: ToolRecord) =>
              record.id === event.recordId
                ? {
                    ...record,
                    status: "complete",
                    result: event.result,
                    completedAt: new Date().toISOString(),
                  }
                : record,
            ),
          }));
        }

        if (event.type === "token") {
          updateMessage(sessionId, assistantMessageId, (current) => ({
            ...current,
            content: `${current.content}${event.token}`,
          }));
        }

        if (event.type === "done") {
          updateMessage(sessionId, assistantMessageId, (current) => ({
            ...current,
            content: event.payload.answer,
            streaming: false,
            source: event.payload.source,
            confidence: event.payload.confidence,
            usedWebSearch: event.payload.usedWebSearch,
            quickActions: event.payload.quickActions,
          }));

          if (event.payload.memorySummary) {
            setConversationSummary(sessionId, event.payload.memorySummary);
          }

          if (event.payload.weather) {
            setLastWeather(event.payload.weather);
          }

          if (event.payload.source !== "天气工具" && event.payload.source !== "时间工具") {
            void refreshConversations();
          }
        }
      }
    } finally {
      setSending(false);
    }
  };

  const handleDeleteConversation = async (sessionId: string) => {
    const shouldDelete = window.confirm("确认删除这个对话吗？");
    if (!shouldDelete) {
      return;
    }

    try {
      await removeConversation(sessionId);
    } catch {
      // Local-only conversations do not exist on the backend.
    } finally {
      removeConversationLocal(sessionId);
    }
  };

  const handleQuickAction = async (action: QuickAction) => {
    await handleSend(action.prompt);
  };

  const handleRebuildIndex = async () => {
    setRebuilding(true);
    try {
      await rebuildVectorIndex();
      const runtime = await getRuntimeConfig();
      setRuntimeConfig(runtime);
      await refreshConversations();
    } finally {
      setRebuilding(false);
    }
  };

  const handleRefreshModels = async () => {
    setRefreshingModels(true);
    try {
      const catalog = await refreshModelList(useChatStore.getState().modelConfig);
      setModelCatalog(catalog);
    } finally {
      setRefreshingModels(false);
    }
  };

  return (
    <div className="relative h-screen overflow-hidden bg-background text-foreground">
      <SkylineBackground />

      <main className="relative z-10 mx-auto flex h-screen w-full max-w-[1600px] flex-col gap-4 overflow-hidden p-4 lg:flex-row">
        <Sidebar
          conversations={conversationPreviews}
          currentSessionId={currentSessionId}
          runtimeConfig={runtimeConfig}
          onNewConversation={() => {
            const sessionId = startConversation();
            setCurrentSessionId(sessionId);
          }}
          onSelectConversation={(sessionId) => void handleSelectConversation(sessionId)}
          onRenameConversation={renameConversation}
          onDeleteConversation={(sessionId) => void handleDeleteConversation(sessionId)}
          onRefresh={refreshConversations}
          onOpenSettings={() => setSettingsOpen(true)}
        />

        <ChatWorkspace
          title={activeTitle}
          summary={summary}
          messages={messages}
          runtimeConfig={runtimeConfig}
          sending={sending}
          booting={booting}
          onSend={handleSend}
          onQuickAction={handleQuickAction}
          onOpenSettings={() => setSettingsOpen(true)}
        />
      </main>

      <ModelSettings
        open={settingsOpen}
        rebuilding={rebuilding}
        refreshingModels={refreshingModels}
        runtimeConfig={runtimeConfig}
        modelConfig={modelConfig}
        modelCatalog={modelCatalog}
        onClose={() => setSettingsOpen(false)}
        onRebuildIndex={handleRebuildIndex}
        onRefreshModels={handleRefreshModels}
        onChange={setModelConfig}
      />
    </div>
  );
}
