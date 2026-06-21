import type { ButtonHTMLAttributes } from "react";
import { cn } from "../../lib/utils";

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: "primary" | "ghost" | "danger" | "metal";
  size?: "sm" | "md" | "lg" | "icon";
}

const variants = {
  primary:
    "border-accent/50 bg-accent text-accent-foreground shadow-bloom hover:brightness-105",
  ghost:
    "border-ink/12 bg-white/60 text-foreground hover:border-accent/40 hover:bg-accent/10",
  danger:
    "border-red-400/40 bg-red-500/10 text-red-700 hover:border-red-400/70 hover:bg-red-500/15",
  metal:
    "border-accent-warm/40 bg-accent-warm/10 text-foreground hover:bg-accent-warm/15",
};

const sizes = {
  sm: "h-8 px-3 text-xs",
  md: "h-10 px-4 text-sm",
  lg: "h-12 px-5 text-base",
  icon: "h-9 w-9 p-0",
};

export function Button({ className, variant = "primary", size = "md", ...props }: ButtonProps) {
  return (
    <button
      className={cn(
        "inline-flex items-center justify-center gap-2 rounded-full border font-semibold tracking-[0.02em] transition-all duration-300",
        "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/70 disabled:pointer-events-none disabled:opacity-55",
        "hover:-translate-y-0.5 active:translate-y-0",
        variants[variant],
        sizes[size],
        className,
      )}
      {...props}
    />
  );
}
