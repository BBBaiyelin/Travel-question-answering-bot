import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function formatConversationTime(value: string) {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) {
    return value;
  }

  return new Intl.DateTimeFormat("zh-CN", {
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  }).format(date);
}

export function compactText(text: string, limit = 42) {
  const cleaned = text.replace(/\s+/g, " ").trim();
  if (cleaned.length <= limit) {
    return cleaned || "新对话";
  }

  return `${cleaned.slice(0, Math.max(1, limit - 1))}…`;
}

export function createId(prefix: string) {
  const raw = typeof crypto !== "undefined" && "randomUUID" in crypto ? crypto.randomUUID() : `${Date.now()}`;
  return `${prefix}_${raw.replace(/-/g, "")}`;
}
