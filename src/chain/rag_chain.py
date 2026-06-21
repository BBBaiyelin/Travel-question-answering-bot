from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from src.config.settings import ModelConfigOverride, get_llm, get_settings
from src.memory.conversation_memory import ConversationMemory
from src.models.llm import LLMError
from src.models.local_transformers import LocalModelError
from src.prompts.system_prompt import build_system_prompt
from src.recommend.recommender import Recommender, WeatherInfo
from src.retriever.hybrid_retriever import HybridRetriever
from src.skills.weather import WeatherSkill
from src.skills.web_search import WebSearchSkill
from src.tools.safety_filter import filter_model_output, filter_user_input


@dataclass(slots=True)
class ChatResponse:
    session_id: str
    answer: str
    source: str
    confidence: float
    used_web_search: bool
    memory_summary: str


class RAGChain:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.retriever = HybridRetriever()
        self.web_search = WebSearchSkill()
        self.weather = WeatherSkill()
        self.recommender = Recommender()
        self.memory = ConversationMemory()

    def invoke(
        self,
        question: str,
        session_id: str | None = None,
        model_config: ModelConfigOverride | None = None,
    ) -> ChatResponse:
        session_id = session_id or self.memory.new_session_id()
        safety = filter_user_input(question)
        if not safety.allowed:
            answer = f"抱歉，这个问题无法处理：{safety.reason}。如需帮助可咨询景区官方或当地文旅服务热线。"
            self.memory.append(session_id, "user", question)
            state = self.memory.append(session_id, "assistant", answer)
            return ChatResponse(session_id, answer, "安全过滤", 0.0, False, state.summary)

        question = safety.text
        self.memory.append(session_id, "user", question)

        intent = self._detect_intent(question)
        if intent == "greeting":
            answer = "你好，我是太原旅游问答助手。可以问我景点、门票、交通、美食，或让我帮你做行程推荐。"
            state = self.memory.append(session_id, "assistant", answer)
            return ChatResponse(session_id, answer, "系统", 1.0, False, state.summary)
        if intent == "handoff":
            answer = "你的问题可能涉及预订、投诉或官方业务，建议联系景区官方或当地文旅服务热线进一步处理。"
            state = self.memory.append(session_id, "assistant", answer)
            return ChatResponse(session_id, answer, "官方渠道", 1.0, False, state.summary)
        if intent == "weather":
            return self._handle_weather(session_id, question, model_config)
        if intent == "recommend":
            return self._handle_recommend(session_id, question, model_config)

        results = self.retriever.retrieve(question)
        best_score = results[0].score if results else 0.0
        used_web_search = False
        source = "知识库"

        if results and best_score >= self.settings.confidence_threshold:
            context = self._format_knowledge_context(results)
        else:
            skill_result = self.web_search.invoke(question)
            used_web_search = True
            source = skill_result.source
            context = f"[{skill_result.source} | 爬取时间: {skill_result.fetched_at}]\n{skill_result.content}"
            if not skill_result.success and results:
                context += "\n\n低置信度知识库候选：\n" + self._format_knowledge_context(results)

        summary, recent_messages = self.memory.context_for_prompt(session_id)
        system_prompt = build_system_prompt(summary, context)
        messages = [{"role": "system", "content": system_prompt}, *recent_messages, {"role": "user", "content": question}]

        try:
            raw_answer = get_llm(override=model_config).invoke(messages)
        except (LLMError, LocalModelError):
            raw_answer = self._degraded_answer(question, context, source)

        answer = filter_model_output(raw_answer).text
        state = self.memory.append(session_id, "assistant", answer)
        return ChatResponse(
            session_id=session_id,
            answer=answer,
            source=source,
            confidence=round(best_score, 4),
            used_web_search=used_web_search,
            memory_summary=state.summary,
        )

    def _handle_weather(
        self,
        session_id: str,
        question: str,
        model_config: ModelConfigOverride | None,
    ) -> ChatResponse:
        info = self.weather.get_weather()
        used_web_search = bool(info.success and not self.settings.weather_mcp_url)
        if info.success:
            temp = f"{info.temp_c:.0f}℃" if info.temp_c is not None else "温度未知"
            src_tag = "天气-MCP" if self.settings.weather_mcp_url else f"网页查询-{info.fetched_at[:10]}"
            context = f"[{src_tag} | 抓取时间: {info.fetched_at}]\n{info.city}天气：{info.condition}，气温 {temp}，湿度 {info.humidity if info.humidity is not None else '未知'}。"
            source = src_tag
        else:
            context = f"暂时无法获取{info.city}的实时天气数据。"
            source = "天气查询失败"

        answer = self._generate(session_id, question, context, model_config, fallback=context)
        state = self.memory.append(session_id, "assistant", answer)
        return ChatResponse(
            session_id=session_id,
            answer=answer,
            source=source,
            confidence=1.0 if info.success else 0.0,
            used_web_search=used_web_search,
            memory_summary=state.summary,
        )

    def _handle_recommend(
        self,
        session_id: str,
        question: str,
        model_config: ModelConfigOverride | None,
    ) -> ChatResponse:
        info = self.weather.get_weather()
        now = datetime.now()
        recommendations = self.recommender.recommend(info, now, top_k=5)

        weather_line = self._weather_line(info)
        rec_lines = [
            f"{idx}. {rec.name}（{rec.category}，{rec.area}，建议{rec.suggest_hours:g}小时）— {rec.reason}"
            for idx, rec in enumerate(recommendations, start=1)
        ]
        context = (
            f"当前时间：{now.strftime('%Y-%m-%d')}（{now.month}月）。\n"
            f"天气：{weather_line}\n\n"
            f"基于热度、季节、天气与温度的候选推荐（按适配度排序）：\n" + "\n".join(rec_lines)
        )

        answer = self._generate(session_id, question, context, model_config, fallback=self._rec_fallback(recommendations, weather_line))
        used_web_search = bool(info.success and not self.settings.weather_mcp_url)
        state = self.memory.append(session_id, "assistant", answer)
        return ChatResponse(
            session_id=session_id,
            answer=answer,
            source="推荐系统",
            confidence=1.0,
            used_web_search=used_web_search,
            memory_summary=state.summary,
        )

    def _generate(
        self,
        session_id: str,
        question: str,
        context: str,
        model_config: ModelConfigOverride | None,
        fallback: str,
    ) -> str:
        summary, recent_messages = self.memory.context_for_prompt(session_id)
        system_prompt = build_system_prompt(summary, context)
        messages = [{"role": "system", "content": system_prompt}, *recent_messages, {"role": "user", "content": question}]
        try:
            raw_answer = get_llm(override=model_config).invoke(messages)
        except (LLMError, LocalModelError):
            raw_answer = fallback
        return filter_model_output(raw_answer).text

    @staticmethod
    def _weather_line(info: WeatherInfo) -> str:
        if not info.success:
            return "实时天气暂不可用，按季节与热度推荐。"
        temp = f"{info.temp_c:.0f}℃" if info.temp_c is not None else "温度未知"
        return f"{info.city} {info.condition}，气温 {temp}（抓取时间 {info.fetched_at}）"

    @staticmethod
    def _rec_fallback(recommendations, weather_line: str) -> str:
        names = "、".join(rec.name for rec in recommendations[:3])
        return f"结合当前条件（{weather_line}），推荐：{names}。[推荐系统]"

    def _format_knowledge_context(self, results) -> str:
        parts = []
        for index, result in enumerate(results, start=1):
            parts.append(f"[知识库:{result.source} score={result.score:.3f}]\n{index}. {result.text}")
        return "\n\n".join(parts)

    def _degraded_answer(self, question: str, context: str, source: str) -> str:
        if not context or "无可用资料" in context:
            return "这个问题稍等，我再想想"
        cleaned = context
        cleaned = cleaned.replace("低置信度知识库候选：", "")
        cleaned = cleaned.replace("未配置网页搜索（Bing MCP / Tavily），无法执行实时网页查询。", "")
        cleaned = cleaned.replace("未配置 TAVILY_API_KEY，无法执行实时网页查询。请配置搜索 API 后重试。", "")
        cleaned = " ".join(cleaned.split())
        cleaned = cleaned.replace("##", "。").replace("#", "")
        import re

        cleaned = re.sub(r"\[[^\]]+\]", "", cleaned)
        cleaned = re.sub(r"\b\d+\.", "", cleaned)
        candidates = [part.strip(" ：:") for part in re.split(r"[。；;]", cleaned) if part.strip()]
        query_terms = set(question.replace("是什么", "").replace("什么", ""))
        best = max(candidates, key=lambda item: len(query_terms.intersection(set(item))), default=cleaned)
        compact = best[:180]
        source_label = source if source.startswith("网页查询") else "知识库"
        return f"{compact} [{source_label}]"

    def _detect_intent(self, question: str) -> str:
        normalized = question.strip().lower()
        greetings = {"你好", "您好", "hello", "hi", "在吗"}
        if normalized in greetings:
            return "greeting"
        if any(word in question for word in ("投诉", "举报", "预订", "退票", "改签", "官方热线")):
            return "handoff"
        if any(word in question for word in ("推荐", "去哪", "玩什么", "适合去", "值得去", "行程", "攻略", "怎么玩", "去哪儿")):
            return "recommend"
        if any(word in question for word in ("天气", "气温", "温度", "下雨", "下雪", "冷不冷", "热不热", "穿什么")):
            return "weather"
        return "question"
