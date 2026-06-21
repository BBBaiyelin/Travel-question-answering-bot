import type { TextareaHTMLAttributes } from "react";
import { cn } from "../../lib/utils";

export function Textarea({ className, ...props }: TextareaHTMLAttributes<HTMLTextAreaElement>) {
  return (
    <textarea
      className={cn(
        "min-h-[64px] w-full resize-none rounded-[1.4rem] border border-ink/12 bg-white/70 px-4 py-3 text-sm leading-6 text-foreground outline-none transition-all duration-300",
        "placeholder:text-muted-foreground/65 focus:border-accent/55 focus:bg-accent/5 focus:ring-2 focus:ring-accent/10",
        className,
      )}
      {...props}
    />
  );
}
