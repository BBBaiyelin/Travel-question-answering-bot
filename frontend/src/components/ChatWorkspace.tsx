import { Gauge, Layers3, Mountain, Settings2 } from "lucide-react";
import { useEffect, useRef } from "react";
import type { ChatMessage, QuickAction, RuntimeConfig } from "../types/chat";
import { Composer } from "./Composer";
import { MessageBubble } from "./MessageBubble";
import { Badge } from "./ui/badge";
import { Button } from "./ui/button";
import { GlassCard } from "./ui/glass-card";

interface ChatWorkspaceProps {
  title: string;
  summary: string;
  messages: ChatMessage[];
  runtimeConfig?: RuntimeConfig;
  sending: boolean;
  booting: boolean;
  onSend: (message: string) => Promise<void>;
  onQuickAction: (action: QuickAction) => Promise<void>;
  onOpenSettings: () => void;
}

export function ChatWorkspace({
  title,
  summary,
  messages,
  runtimeConfig,
  sending,
  booting,
  onSend,
  onQuickAction,
  onOpenSettings,
}: ChatWorkspaceProps) {
  const scrollerRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    const node = scrollerRef.current;
    if (!node) {
      return;
    }
    node.scrollTop = node.scrollHeight;
  }, [messages]);

  return (
    <section className="min-h-0 min-w-0 flex-1">
      <GlassCard className="relative flex h-full min-h-0 flex-col overflow-hidden bg-glass/60 backdrop-blur-sm p-5 md:p-6">
        <div className="absolute inset-x-0 top-0 h-28 bg-[radial-gradient(circle_at_top,rgba(74,107,90,0.08),transparent_68%)]" />
        <div className="relative z-10 flex min-h-0 flex-1 flex-col">
          <header className="mb-5 flex flex-wrap items-start justify-between gap-4">
            <div className="space-y-3">
              <div>
                <p className="text-[11px] uppercase tracking-[0.36em] text-accent/80">Taiyuan Travel</p>
                <h2 className="mt-2 font-display text-[2rem] tracking-[-0.02em] text-foreground">{title}</h2>
              </div>
              <div className="flex flex-wrap gap-2">
                <Badge tone="blue">
                  <Mountain className="mr-1 h-3 w-3" />
                  太原旅游问答
                </Badge>
                <Badge tone={runtimeConfig?.vector_store_exists ? "green" : "amber"}>
                  <Layers3 className="mr-1 h-3 w-3" />
                  知识库 {runtimeConfig?.vector_store_exists ? runtimeConfig.vector_store_chunks : "未构建"}
                </Badge>
                <Badge tone="slate">
                  <Gauge className="mr-1 h-3 w-3" />
                  阈值 {runtimeConfig?.confidence_threshold ?? "-"}
                </Badge>
              </div>
            </div>

            <Button variant="ghost" onClick={onOpenSettings}>
              <Settings2 className="h-4 w-4" />
              模型设置
            </Button>
          </header>

          {summary ? (
            <div className="mb-5 rounded-[1.35rem] border border-accent/15 bg-accent/5 px-4 py-3 text-sm leading-6 text-foreground/85">
              <span className="mr-2 text-[11px] uppercase tracking-[0.2em] text-accent/80">记忆</span>
              {summary}
            </div>
          ) : null}

          <div ref={scrollerRef} className="scroll-shell min-h-0 flex-1 space-y-4 overflow-y-auto pr-1">
            {messages.length ? (
              messages.map((message) => (
                <MessageBubble
                  key={message.id}
                  message={message}
                  onQuickAction={(action) => void onQuickAction(action)}
                />
              ))
            ) : (
              <div className="flex h-full min-h-[360px] items-center justify-center">
                <div className="max-w-md rounded-[1.5rem] border border-dashed border-accent/20 bg-white/50 px-6 py-8 text-center">
                  <p className="text-[11px] uppercase tracking-[0.34em] text-accent/80">太原旅游问答助手</p>
                  <h3 className="mt-3 font-display text-2xl tracking-[-0.01em] text-foreground">
                    {booting ? "正在为你准备太原行程…" : "问我太原的景点、门票、天气与行程"}
                  </h3>
                  <p className="mt-3 text-sm leading-6 text-muted-foreground">
                    优先用本地景点知识库回答，结合实时天气为你做景点推荐，知识库不足时自动联网补充并标注来源。
                  </p>
                </div>
              </div>
            )}
          </div>

          <div className="mt-5">
            <Composer disabled={sending} onSend={onSend} />
          </div>
        </div>
      </GlassCard>
    </section>
  );
}
