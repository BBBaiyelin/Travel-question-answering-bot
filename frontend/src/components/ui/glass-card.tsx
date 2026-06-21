import type { HTMLAttributes } from "react";
import { cn } from "../../lib/utils";

export function GlassCard({ className, ...props }: HTMLAttributes<HTMLDivElement>) {
  return (
    <div
      className={cn(
        "glass-card relative overflow-hidden rounded-[1.75rem] border border-ink/10 bg-glass/85 shadow-glass backdrop-blur-xl",
        className,
      )}
      {...props}
    />
  );
}
