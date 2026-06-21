import type { Config } from "tailwindcss";

export default {
  darkMode: ["class"],
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        border: "hsl(var(--border))",
        background: "hsl(var(--background))",
        foreground: "hsl(var(--foreground))",
        muted: "hsl(var(--muted))",
        "muted-foreground": "hsl(var(--muted-foreground))",
        accent: "hsl(var(--accent))",
        "accent-foreground": "hsl(var(--accent-foreground))",
        "accent-warm": "hsl(var(--accent-warm))",
        glass: "hsl(var(--glass))",
        "glass-strong": "hsl(var(--glass-strong))",
        warning: "hsl(var(--warning))",
        paper: "hsl(var(--background))",
        ink: "hsl(var(--foreground))",
      },
      fontFamily: {
        display: ["Noto Serif SC", "Source Han Serif SC", "Songti SC", "serif"],
        body: ["Noto Sans SC", "Microsoft YaHei UI", "sans-serif"],
        mono: ["Cascadia Code", "JetBrains Mono", "monospace"],
      },
      boxShadow: {
        glass: "0 18px 50px rgba(60, 50, 30, 0.1)",
        bloom: "0 0 32px rgba(74, 107, 90, 0.18)",
      },
      animation: {
        "panel-in": "panel-in 640ms cubic-bezier(0.22, 1, 0.36, 1) both",
        shimmer: "shimmer 1.8s linear infinite",
        "soft-pulse": "soft-pulse 1.65s ease-in-out infinite",
        "mask-pass": "mask-pass 1.2s ease-out both",
      },
    },
  },
  plugins: [],
} satisfies Config;
