from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from src.recommend.attractions import Attraction, all_attractions


@dataclass(slots=True)
class WeatherInfo:
    """天气快照，供推荐引擎做天气/温度适配打分。"""

    city: str
    temp_c: float | None
    condition: str  # 原始天气描述文本，如 "小雨" / "晴" / "多云"
    humidity: int | None = None
    fetched_at: str = ""
    success: bool = False


@dataclass(slots=True)
class Recommendation:
    name: str
    score: float
    reason: str
    category: str
    indoor: bool
    suggest_hours: float
    area: str


# 旺季月份（华北出行高峰：五一、暑期、国庆、春节前后），用于错峰提示。
PEAK_MONTHS = frozenset({2, 5, 7, 8, 10})

# 判定"恶劣户外天气"的关键词。
BAD_WEATHER_KEYWORDS = ("雨", "雪", "雾", "霾", "沙尘", "冰雹", "暴", "大风")


def _is_bad_outdoor_weather(condition: str) -> bool:
    return any(keyword in condition for keyword in BAD_WEATHER_KEYWORDS)


class Recommender:
    """结合时间、天气、温度与景点静态热度的可解释推荐引擎。

    打分完全基于规则，每条推荐附带 reason 说明命中的因子，便于 LLM 组织自然语言
    并向用户解释推荐依据。
    """

    def __init__(self, attractions: tuple[Attraction, ...] | None = None) -> None:
        self.attractions = attractions or all_attractions()

    def recommend(
        self,
        weather: WeatherInfo | None,
        when: datetime,
        top_k: int = 5,
    ) -> list[Recommendation]:
        month = when.month
        bad_weather = bool(weather and weather.success and _is_bad_outdoor_weather(weather.condition))
        temp = weather.temp_c if (weather and weather.success) else None

        scored: list[Recommendation] = []
        for item in self.attractions:
            score, reasons = self._score(item, month, bad_weather, temp)
            scored.append(
                Recommendation(
                    name=item.name,
                    score=round(score, 4),
                    reason="；".join(reasons),
                    category=item.category,
                    indoor=item.indoor,
                    suggest_hours=item.suggest_hours,
                    area=item.area,
                )
            )

        scored.sort(key=lambda rec: rec.score, reverse=True)
        return scored[:top_k]

    def _score(
        self,
        item: Attraction,
        month: int,
        bad_weather: bool,
        temp: float | None,
    ) -> tuple[float, list[str]]:
        reasons: list[str] = []

        # 基础分：热度（占主导）。
        score = item.popularity / 5.0
        if item.popularity >= 5:
            reasons.append("热门必去")
        elif item.popularity >= 4:
            reasons.append("人气较高")

        # 季节匹配。
        if month in item.best_months:
            score += 0.25
            reasons.append("当前为适游季节")
        else:
            score -= 0.1
            reasons.append("非最佳季节")

        # 天气适配。
        if bad_weather:
            if item.indoor:
                score += 0.3
                reasons.append("室内场馆，雨雪天首选")
            elif item.weather_sensitivity == "高":
                score -= 0.45
                reasons.append("户外且天气敏感，恶劣天气不宜")
            else:
                score -= 0.15
                reasons.append("户外，恶劣天气体验下降")
        else:
            if not item.indoor:
                score += 0.05
                reasons.append("天气适宜户外")

        # 温度适配（仅对户外景点生效）。
        if temp is not None and not item.indoor:
            low, high = item.temp_friendly
            if temp < low:
                score -= 0.25
                reasons.append(f"当前{temp:.0f}℃偏冷，户外体验受影响")
            elif temp > high:
                score -= 0.25
                reasons.append(f"当前{temp:.0f}℃偏热，注意防暑")
            else:
                score += 0.1
                reasons.append(f"当前{temp:.0f}℃体感舒适")

        # 旺季错峰提示（不大幅改变排序，仅附说明）。
        if month in PEAK_MONTHS and item.popularity >= 4:
            reasons.append("旺季热门，建议错峰早到")

        return max(0.0, score), reasons
