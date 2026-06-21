import { Edit3, History, Plus, RefreshCcw, Settings2, Trash2 } from "lucide-react";
import { useState } from "react";
import { compactText, formatConversationTime } from "../lib/utils";
import type { ConversationPreview, RuntimeConfig } from "../types/chat";
import { Badge } from "./ui/badge";
import { Button } from "./ui/button";
import { GlassCard } from "./ui/glass-card";
import { Input } from "./ui/input";

interface SidebarProps {
  conversations: ConversationPreview[];
  currentSessionId: string;
  runtimeConfig?: RuntimeConfig;
  onNewConversation: () => void;
  onSelectConversation: (sessionId: string) => void;
  onRenameConversation: (sessionId: string, title: string) => void;
  onDeleteConversation: (sessionId: string) => void;
  onRefresh: () => Promise<void>;
  onOpenSettings: () => void;
}

export function Sidebar({
  conversations,
  currentSessionId,
  runtimeConfig,
  onNewConversation,
  onSelectConversation,
  onRenameConversation,
  onDeleteConversation,
  onRefresh,
  onOpenSettings,
}: SidebarProps) {
  const [search, setSearch] = useState("");
  const [editingId, setEditingId] = useState("");
  const [editingValue, setEditingValue] = useState("");

  const filtered = conversations.filter((item) => {
    const haystack = `${item.title} ${item.preview} ${item.session_id}`.toLowerCase();
    return haystack.includes(search.trim().toLowerCase());
  });

  const beginEdit = (conversation: ConversationPreview) => {
    setEditingId(conversation.session_id);
    setEditingValue(conversation.title);
  };

  const commitEdit = () => {
    if (!editingId || !editingValue.trim()) {
      setEditingId("");
      setEditingValue("");
      return;
    }

    onRenameConversation(editingId, compactText(editingValue.trim(), 24));
    setEditingId("");
    setEditingValue("");
  };

  return (
    <aside className="flex h-[38vh] min-h-0 w-full shrink-0 flex-col lg:h-full lg:w-[280px] lg:min-w-[280px]">
      <GlassCard className="flex min-h-0 flex-1 flex-col p-4">
        <div className="mb-4 flex items-center justify-between gap-3">
          <div>
            <p className="text-[11px] uppercase tracking-[0.28em] text-accent/80">History</p>
            <h2 className="mt-1 font-display text-2xl tracking-[-0.02em] text-foreground">历史对话</h2>
          </div>
          <div className="flex items-center gap-2">
            <Badge tone="blue">{runtimeConfig?.model_provider === "local_transformers" ? "Local" : "API"}</Badge>
            <Badge tone="slate">{filtered.length}/{conversations.length}</Badge>
          </div>
        </div>

        <div className="mb-4 grid gap-2">
          <Button size="lg" onClick={onNewConversation}>
            <Plus className="h-4 w-4" />
            新建对话
          </Button>
          <div className="flex gap-2">
            <Button variant="ghost" className="flex-1" onClick={() => void onRefresh()}>
              <RefreshCcw className="h-4 w-4" />
              刷新历史
            </Button>
            <Button variant="ghost" size="icon" onClick={onOpenSettings} aria-label="打开设置">
              <Settings2 className="h-4 w-4" />
            </Button>
          </div>
        </div>

        <label className="mb-4 block">
          <span className="mb-2 flex items-center gap-2 text-[11px] uppercase tracking-[0.24em] text-accent/80">
            <History className="h-3.5 w-3.5" />
            搜索对话
          </span>
          <Input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="输入标题或内容关键词" />
        </label>

        <div className="scroll-shell -mr-1 flex-1 space-y-2 overflow-y-auto pr-1">
          {filtered.length ? (
            filtered.map((conversation) => {
              const active = currentSessionId === conversation.session_id;
              const editing = editingId === conversation.session_id;

              return (
                <div
                  key={conversation.session_id}
                  onClick={() => onSelectConversation(conversation.session_id)}
                  onKeyDown={(event) => {
                    if (event.key === "Enter" || event.key === " ") {
                      event.preventDefault();
                      onSelectConversation(conversation.session_id);
                    }
                  }}
                  role="button"
                  tabIndex={0}
                  className={`w-full rounded-[1.25rem] border p-3 text-left transition-all duration-300 ${
                    active
                      ? "border-accent/45 bg-accent/10 shadow-bloom"
                      : "border-ink/10 bg-white/55 hover:border-accent/25 hover:bg-accent/5"
                  }`}
                >
                  <div className="flex items-start justify-between gap-3">
                    <div className="min-w-0 flex-1">
                      {editing ? (
                        <Input
                          value={editingValue}
                          autoFocus
                          onClick={(event) => event.stopPropagation()}
                          onChange={(event) => setEditingValue(event.target.value)}
                          onBlur={commitEdit}
                          onKeyDown={(event) => {
                            if (event.key === "Enter") {
                              commitEdit();
                            }
                            if (event.key === "Escape") {
                              setEditingId("");
                              setEditingValue("");
                            }
                          }}
                        />
                      ) : (
                        <p className="truncate text-sm font-semibold text-foreground">{conversation.title}</p>
                      )}
                      <p className="mt-1 line-clamp-2 text-xs leading-5 text-muted-foreground">{conversation.preview}</p>
                    </div>

                    <div className="flex shrink-0 gap-1">
                      <Button
                        type="button"
                        variant="ghost"
                        size="icon"
                        className="h-8 w-8"
                        onClick={(event) => {
                          event.stopPropagation();
                          beginEdit(conversation);
                        }}
                        aria-label="重命名对话"
                      >
                        <Edit3 className="h-3.5 w-3.5" />
                      </Button>
                      <Button
                        type="button"
                        variant="ghost"
                        size="icon"
                        className="h-8 w-8"
                        onClick={(event) => {
                          event.stopPropagation();
                          onDeleteConversation(conversation.session_id);
                        }}
                        aria-label="删除对话"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </Button>
                    </div>
                  </div>

                  <div className="mt-3 flex items-center justify-between gap-3 text-[11px] uppercase tracking-[0.14em] text-muted-foreground">
                    <span>{formatConversationTime(conversation.updated_at)}</span>
                    <span>{conversation.message_count} 条</span>
                  </div>
                </div>
              );
            })
          ) : (
            <div className="rounded-[1.3rem] border border-dashed border-ink/12 bg-white/45 px-4 py-6 text-sm text-muted-foreground">
              暂时没有匹配的历史记录，试试新建一个对话。
            </div>
          )}
        </div>
      </GlassCard>
    </aside>
  );
}
