import { Activity, CheckCircle2, Sparkles, Workflow } from "lucide-react";
import { formatConversationTime } from "../lib/utils";
import type { ToolRecord } from "../types/chat";

const iconByTool = {
  planner: Workflow,
  weather: Sparkles,
  time: Activity,
  knowledge_base: Workflow,
};

export function ToolTimeline({ events }: { events: ToolRecord[] }) {
  if (!events.length) {
    return null;
  }

  return (
    <div className="mt-4 space-y-2 rounded-[1.15rem] border border-ink/10 bg-ink/[0.03] p-3">
      {events.map((event) => {
        const Icon = iconByTool[event.toolName];
        const running = event.status === "running";

        return (
          <div
            key={event.id}
            className="flex items-start gap-3 rounded-[1rem] border border-ink/8 bg-white/60 px-3 py-2"
          >
            <div
              className={`mt-0.5 flex h-8 w-8 items-center justify-center rounded-full border ${
                running
                  ? "border-accent/30 bg-accent/10 text-accent"
                  : "border-emerald-600/30 bg-emerald-500/10 text-emerald-700"
              }`}
            >
              {running ? <Icon className="h-4 w-4 animate-soft-pulse" /> : <CheckCircle2 className="h-4 w-4" />}
            </div>
            <div className="min-w-0 flex-1">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <p className="font-mono text-[11px] uppercase tracking-[0.18em] text-accent">{event.title}</p>
                <span className="text-[11px] text-muted-foreground">{formatConversationTime(event.startedAt)}</span>
              </div>
              <p className="mt-1 text-xs text-muted-foreground">输入: {event.input}</p>
              {event.result ? <p className="mt-1 text-sm text-foreground/85">{event.result}</p> : null}
            </div>
          </div>
        );
      })}
    </div>
  );
}
