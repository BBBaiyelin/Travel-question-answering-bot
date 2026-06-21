import { cn } from "../lib/utils";

interface HighlightTypewriterProps {
  text: string;
  kicker: string;
  subtext: string;
  className?: string;
}

export function HighlightTypewriter({ text, kicker, subtext, className }: HighlightTypewriterProps) {
  return (
    <div className={cn("space-y-3", className)}>
      <p className="text-[11px] font-semibold uppercase tracking-[0.38em] text-accent/80">{kicker}</p>
      <h1 className="max-w-[11ch] font-display text-[2.1rem] leading-[0.92] tracking-[-0.02em] text-foreground">
        {Array.from(text).map((char, index) => (
          <span
            key={`${char}-${index}`}
            className={cn(
              "typewriter-char inline-block whitespace-pre text-foreground/30",
              char === " " && "w-[0.3em]",
            )}
            style={{ ["--char-index" as string]: index }}
          >
            {char}
          </span>
        ))}
      </h1>
      <p className="max-w-[24ch] text-sm leading-6 text-muted-foreground">{subtext}</p>
    </div>
  );
}
