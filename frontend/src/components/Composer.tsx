import { ArrowUp, Sparkles } from "lucide-react";
import { useState } from "react";
import { Textarea } from "./ui/textarea";
import { Button } from "./ui/button";

const quickPrompts = ["晋祠门票多少钱", "雨雪天去哪些室内景点", "帮我推荐一日游行程", "太原有什么特色小吃"];

interface ComposerProps {
  disabled?: boolean;
  onSend: (message: string) => Promise<void> | void;
}

export function Composer({ disabled, onSend }: ComposerProps) {
  const [draft, setDraft] = useState("");

  const submit = async (message: string) => {
    const cleaned = message.trim();
    if (!cleaned || disabled) {
      return;
    }

    setDraft("");
    await onSend(cleaned);
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap gap-2">
        {quickPrompts.map((prompt) => (
          <Button key={prompt} variant="ghost" size="sm" disabled={disabled} onClick={() => submit(prompt)}>
            <Sparkles className="h-3.5 w-3.5" />
            {prompt}
          </Button>
        ))}
      </div>

      <div className="liquid-input rounded-[2rem] border border-ink/12 bg-white/60 p-3">
        <Textarea
          value={draft}
          disabled={disabled}
          onChange={(event) => setDraft(event.target.value)}
          placeholder="问我太原的景点、门票、交通、天气，或让我帮你做行程推荐…"
          onKeyDown={(event) => {
            if (event.key === "Enter" && !event.shiftKey) {
              event.preventDefault();
              void submit(draft);
            }
          }}
          className="border-0 bg-transparent px-2 py-2 shadow-none focus:ring-0"
        />

        <div className="mt-2 flex items-center justify-between gap-3 px-2 pb-1">
          <p className="text-xs text-muted-foreground">Shift + Enter 换行，Enter 发送</p>
          <Button size="icon" disabled={disabled} onClick={() => submit(draft)} aria-label="发送消息">
            <ArrowUp className="h-4 w-4" />
          </Button>
        </div>
      </div>
    </div>
  );
}
