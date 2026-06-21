import type { InputHTMLAttributes } from "react";
import { cn } from "../../lib/utils";

export function Input({ className, ...props }: InputHTMLAttributes<HTMLInputElement>) {
  return (
    <input
      className={cn(
        "h-10 w-full rounded-2xl border border-ink/12 bg-white/70 px-3 text-sm text-foreground outline-none transition-all duration-300",
        "placeholder:text-muted-foreground/65 focus:border-accent/55 focus:bg-accent/5 focus:ring-2 focus:ring-accent/10",
        className,
      )}
      {...props}
    />
  );
}
