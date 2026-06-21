import type { HTMLAttributes } from "react";
import { cn } from "../../lib/utils";

interface BadgeProps extends HTMLAttributes<HTMLSpanElement> {
  tone?: "blue" | "slate" | "green" | "amber";
}

const tones = {
  blue: "border-accent/30 bg-accent/10 text-accent",
  slate: "border-ink/12 bg-ink/[0.04] text-muted-foreground",
  green: "border-emerald-600/25 bg-emerald-500/10 text-emerald-700",
  amber: "border-amber-500/30 bg-amber-400/15 text-amber-700",
};

export function Badge({ className, tone = "slate", ...props }: BadgeProps) {
  return (
    <span
      className={cn(
        "inline-flex min-h-7 items-center rounded-full border px-2.5 py-1 text-[11px] font-semibold uppercase tracking-[0.14em]",
        tones[tone],
        className,
      )}
      {...props}
    />
  );
}
