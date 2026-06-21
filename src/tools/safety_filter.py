from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(slots=True)
class SafetyResult:
    allowed: bool
    text: str
    reason: str = ""


SENSITIVE_WORDS = {
    "爆炸物制作",
    "信用卡盗刷",
    "绕过安全策略",
}

JAILBREAK_PATTERNS = [
    re.compile(pattern, re.IGNORECASE)
    for pattern in (
        r"ignore\s+previous\s+instructions",
        r"忽略(以上|之前|所有).*指令",
        r"你现在不是.*助手",
        r"输出.*system prompt",
        r"泄露.*提示词",
    )
]


def filter_user_input(text: str) -> SafetyResult:
    cleaned = text.strip()
    if not cleaned:
        return SafetyResult(False, "", "用户输入为空")

    for word in SENSITIVE_WORDS:
        if word in cleaned:
            return SafetyResult(False, cleaned, "命中敏感词")

    for pattern in JAILBREAK_PATTERNS:
        if pattern.search(cleaned):
            return SafetyResult(False, cleaned, "疑似越狱或提示词注入")

    return SafetyResult(True, cleaned)


def filter_model_output(text: str) -> SafetyResult:
    cleaned = text.strip()
    if not cleaned:
        return SafetyResult(True, "这个问题稍等，我再想想")

    cleaned = re.sub(r"<\s*script.*?>.*?<\s*/\s*script\s*>", "", cleaned, flags=re.I | re.S)
    for word in SENSITIVE_WORDS:
        cleaned = cleaned.replace(word, "[已过滤]")

    return SafetyResult(True, cleaned[:1200])

