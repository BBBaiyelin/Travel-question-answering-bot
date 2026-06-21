import { Bot, User2 } from "lucide-react";
import { formatConversationTime } from "../lib/utils";
import type { ChatMessage, QuickAction } from "../types/chat";
import { GeometricLogo } from "./GeometricLogo";
import { ToolTimeline } from "./ToolTimeline";
import { Badge } from "./ui/badge";
import { Button } from "./ui/button";

interface MessageBubbleProps {
  message: ChatMessage;
  onQuickAction: (action: QuickAction) => void;
}

export function MessageBubble({ message, onQuickAction }: MessageBubbleProps) {
  const assistant = message.role === "assistant";

  return (
    <article className={`animate-panel-in ${assistant ? "pr-8" : "pl-8"}`}>
      <div className={`flex gap-4 ${assistant ? "" : "flex-row-reverse"}`}>
        <div className="mt-1 flex h-12 w-12 shrink-0 items-center justify-center rounded-[1.2rem] border border-ink/10 bg-white/70">
          {assistant ? (
            <GeometricLogo className="h-8 w-8" />
          ) : (
            <User2 className="h-5 w-5 text-accent" />
          )}
        </div>

        <div className={`max-w-[min(760px,100%)] space-y-2 ${assistant ? "" : "items-end text-right"}`}>
          <div
            className={`rounded-[1.6rem] border px-5 py-4 shadow-glass transition-all duration-300 ${
              assistant
                ? "border-ink/10 bg-white/75 text-foreground"
                : "border-accent/25 bg-accent/10 text-foreground"
            }`}
          >
            <div className="mb-3 flex items-center justify-between gap-3">
              <div className="flex items-center gap-2">
                <Bot className={`h-4 w-4 ${assistant ? "text-accent/80" : "hidden"}`} />
                <span className="text-xs uppercase tracking-[0.22em] text-muted-foreground">
                  {assistant ? "助手" : "你"}
                </span>
              </div>
              <span className="text-xs text-muted-foreground">{formatConversationTime(message.createdAt)}</span>
            </div>

            <p className="whitespace-pre-wrap text-sm leading-7 text-foreground/90">
              {message.content || (message.streaming ? "正在生成回答…" : "")}
              {message.streaming ? <span className="ml-1 inline-block h-4 w-2 animate-soft-pulse rounded-full bg-accent/70" /> : null}
            </p>

            {assistant && message.toolEvents?.length ? <ToolTimeline events={message.toolEvents} /> : null}

            {assistant && message.quickActions?.length ? (
              <div className="mt-4 flex flex-wrap gap-2">
                {message.quickActions.map((action) => (
                  <Button key={action.id} variant="ghost" size="sm" onClick={() => onQuickAction(action)}>
                    {action.label}
                  </Button>
                ))}
              </div>
            ) : null}
          </div>

          {assistant && (message.source || typeof message.confidence === "number") ? (
            <div className="flex flex-wrap gap-2">
              {message.source ? <Badge tone="blue">{message.source}</Badge> : null}
              {typeof message.confidence === "number" ? (
                <Badge tone="slate">置信度 {message.confidence.toFixed(2)}</Badge>
              ) : null}
              {message.usedWebSearch ? <Badge tone="amber">网页兜底</Badge> : null}
            </div>
          ) : null}
        </div>
      </div>
    </article>
  );
}
