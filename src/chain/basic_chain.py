from __future__ import annotations

from src.config.settings import get_llm
from src.models.llm import LLMError
from src.tools.safety_filter import filter_model_output


def answer_without_rag(question: str) -> str:
    llm = get_llm()
    try:
        answer = llm.invoke(
            [
                {"role": "system", "content": "你是太原旅游问答助手，熟悉太原景点、美食与交通，语气友好专业。回答不超过 200 字。"},
                {"role": "user", "content": question},
            ]
        )
    except LLMError:
        answer = "这个问题稍等，我再想想"
    return filter_model_output(answer).text

