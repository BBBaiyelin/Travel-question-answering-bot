import { Database, Gauge, RefreshCcw, ShieldCheck, X } from "lucide-react";
import type { ChangeEvent } from "react";
import type { ModelConfigForm, ModelListResponse, RuntimeConfig } from "../types/chat";
import { Badge } from "./ui/badge";
import { Button } from "./ui/button";
import { GlassCard } from "./ui/glass-card";
import { Input } from "./ui/input";

interface ModelSettingsProps {
  open: boolean;
  rebuilding: boolean;
  refreshingModels: boolean;
  runtimeConfig?: RuntimeConfig;
  modelConfig: ModelConfigForm;
  modelCatalog?: ModelListResponse;
  onClose: () => void;
  onRebuildIndex: () => Promise<void>;
  onRefreshModels: () => Promise<void>;
  onChange: (next: ModelConfigForm) => void;
}

const selectClassName =
  "h-10 w-full rounded-2xl border border-ink/12 bg-white/70 px-3 text-sm text-foreground outline-none transition-all duration-300 focus:border-accent/55 focus:bg-accent/5 focus:ring-2 focus:ring-accent/10";

export function ModelSettings({
  open,
  rebuilding,
  refreshingModels,
  runtimeConfig,
  modelConfig,
  modelCatalog,
  onClose,
  onRebuildIndex,
  onRefreshModels,
  onChange,
}: ModelSettingsProps) {
  if (!open) {
    return null;
  }

  const currentCatalog = modelCatalog?.provider === modelConfig.provider ? modelCatalog : undefined;

  const update = (key: keyof ModelConfigForm) => (event: ChangeEvent<HTMLInputElement | HTMLSelectElement>) => {
    onChange({
      ...modelConfig,
      [key]: event.target.value,
    });
  };

  return (
    <div className="fixed inset-0 z-40 flex justify-end bg-ink/25 p-4 backdrop-blur-sm">
      <GlassCard className="scroll-shell relative flex h-full w-full max-w-[420px] flex-col overflow-y-auto p-5">
        <div className="mb-5 flex items-start justify-between gap-4">
          <div className="space-y-2">
            <p className="text-[11px] uppercase tracking-[0.32em] text-accent/80">Model Console</p>
            <h2 className="font-display text-2xl tracking-[-0.02em] text-foreground">模型与索引配置</h2>
            <p className="text-sm text-muted-foreground">保留原有 FastAPI 模型切换能力，并把向量库状态集中到一个抽屉里。</p>
          </div>
          <Button variant="ghost" size="icon" onClick={onClose} aria-label="关闭设置">
            <X className="h-4 w-4" />
          </Button>
        </div>

        <div className="grid gap-3">
          <div className="flex flex-wrap gap-2">
            <Badge tone="blue">{runtimeConfig?.model_provider || modelConfig.provider}</Badge>
            <Badge tone={runtimeConfig?.vector_store_exists ? "green" : "amber"}>
              {runtimeConfig?.vector_store_exists ? `向量块 ${runtimeConfig.vector_store_chunks}` : "索引待构建"}
            </Badge>
            <Badge tone={runtimeConfig?.qwen_api_key_configured ? "green" : "slate"}>
              {runtimeConfig?.qwen_api_key_configured ? "API Key 已配置" : "API Key 未配置"}
            </Badge>
          </div>

          <div className="grid gap-3 rounded-[1.4rem] border border-ink/10 bg-white/55 p-4">
            <label className="grid gap-2 text-sm text-muted-foreground">
              <span className="flex items-center gap-2 text-xs uppercase tracking-[0.2em] text-muted-foreground">
                <Gauge className="h-3.5 w-3.5" />
                Provider
              </span>
              <select className={selectClassName} value={modelConfig.provider} onChange={update("provider")}>
                <option value="openai_compatible">API 接口</option>
                <option value="local_transformers">本地模型</option>
              </select>
            </label>

            {modelConfig.provider === "openai_compatible" ? (
              <>
                <label className="grid gap-2 text-sm text-muted-foreground">
                  <span className="text-xs uppercase tracking-[0.2em] text-muted-foreground">Base URL</span>
                  <Input value={modelConfig.api_base_url} onChange={update("api_base_url")} />
                </label>
                <label className="grid gap-2 text-sm text-muted-foreground">
                  <span className="text-xs uppercase tracking-[0.2em] text-muted-foreground">Model Name</span>
                  <Input value={modelConfig.api_model_name} onChange={update("api_model_name")} />
                </label>
                {currentCatalog?.models.length ? (
                  <label className="grid gap-2 text-sm text-muted-foreground">
                    <span className="text-xs uppercase tracking-[0.2em] text-muted-foreground">Model List</span>
                    <select className={selectClassName} value={modelConfig.api_model_name} onChange={update("api_model_name")}>
                      {currentCatalog.models.map((model) => (
                        <option key={model.id} value={model.id}>
                          {model.label}{model.available ? "" : "（不可用）"}
                        </option>
                      ))}
                    </select>
                  </label>
                ) : null}
                <label className="grid gap-2 text-sm text-muted-foreground">
                  <span className="flex items-center gap-2 text-xs uppercase tracking-[0.2em] text-muted-foreground">
                    <ShieldCheck className="h-3.5 w-3.5" />
                    API Key
                  </span>
                  <Input type="password" value={modelConfig.api_key} onChange={update("api_key")} />
                </label>
              </>
            ) : (
              <>
                <label className="grid gap-2 text-sm text-muted-foreground">
                  <span className="text-xs uppercase tracking-[0.2em] text-muted-foreground">Local Model Path</span>
                  <Input value={modelConfig.local_model_path} onChange={update("local_model_path")} />
                </label>
                {currentCatalog?.models.length ? (
                  <div className="grid gap-2 rounded-[1.1rem] border border-ink/10 bg-white/45 p-3">
                    <span className="text-xs uppercase tracking-[0.2em] text-muted-foreground">Local Model List</span>
                    {currentCatalog.models.map((model) => (
                      <button
                        key={model.id}
                        type="button"
                        className="rounded-xl border border-ink/10 bg-white/60 px-3 py-2 text-left text-xs text-foreground transition-colors duration-300 hover:border-accent/40"
                        onClick={() =>
                          onChange({
                            ...modelConfig,
                            local_model_path:
                              model.source === "local_model_path" ? model.id : modelConfig.local_model_path,
                            local_lora_path:
                              model.source === "local_lora_path" ? model.id : modelConfig.local_lora_path,
                          })
                        }
                      >
                        {model.label} · {model.available ? "可用" : "路径未检测到"}
                      </button>
                    ))}
                  </div>
                ) : null}
                <label className="grid gap-2 text-sm text-muted-foreground">
                  <span className="text-xs uppercase tracking-[0.2em] text-muted-foreground">LoRA Path</span>
                  <Input value={modelConfig.local_lora_path} onChange={update("local_lora_path")} />
                </label>
                <label className="grid gap-2 text-sm text-muted-foreground">
                  <span className="text-xs uppercase tracking-[0.2em] text-muted-foreground">Quantization</span>
                  <select
                    className={selectClassName}
                    value={modelConfig.local_quantization}
                    onChange={update("local_quantization")}
                  >
                    <option value="none">none</option>
                    <option value="4bit">4bit</option>
                    <option value="8bit">8bit</option>
                  </select>
                </label>
              </>
            )}
          </div>

          <div className="rounded-[1.4rem] border border-ink/10 bg-white/55 p-4 text-sm text-muted-foreground">
            <div className="mb-3 flex items-center justify-between gap-3">
              <div>
                <p className="text-xs uppercase tracking-[0.24em] text-accent/75">Model Registry</p>
                <p className="mt-1 text-xs">
                  {currentCatalog
                    ? `来源 ${currentCatalog.source}，刷新时间 ${currentCatalog.refreshed_at}`
                    : "点击刷新后会从后端读取模型列表。"}
                </p>
              </div>
              <Button variant="ghost" size="sm" disabled={refreshingModels} onClick={() => void onRefreshModels()}>
                <RefreshCcw className={`h-3.5 w-3.5 ${refreshingModels ? "animate-spin" : ""}`} />
                {refreshingModels ? "刷新中" : "刷新模型"}
              </Button>
            </div>
            {currentCatalog?.error ? (
              <p className="rounded-xl border border-amber-500/30 bg-amber-400/15 px-3 py-2 text-xs text-amber-700">
                刷新失败，已保留当前配置：{currentCatalog.error}
              </p>
            ) : null}
          </div>
        </div>

        <div className="mt-auto grid gap-3 pt-4">
          <div className="rounded-[1.4rem] border border-ink/10 bg-white/55 p-4 text-sm text-muted-foreground">
            <div className="mb-2 flex items-center gap-2 text-accent/75">
              <Database className="h-4 w-4" />
              <span className="text-xs uppercase tracking-[0.24em]">Runtime Snapshot</span>
            </div>
            <p>置信度阈值：{runtimeConfig?.confidence_threshold ?? "-"}</p>
            <p>知识库：{runtimeConfig?.knowledge_base_path || "未加载"}</p>
            <p>向量库：{runtimeConfig?.vector_store_path || "未加载"}</p>
          </div>

          <Button variant="primary" size="lg" disabled={rebuilding} onClick={onRebuildIndex}>
            {rebuilding ? "正在重建向量索引…" : "重建向量索引"}
          </Button>
        </div>
      </GlassCard>
    </div>
  );
}
