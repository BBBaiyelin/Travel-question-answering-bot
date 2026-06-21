from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class Attraction:
    """太原核心景点的结构化元数据，供推荐引擎打分使用。

    字段与 knowledge_base/taiyuan_attractions.md 中的景点一一对应。
    """

    name: str
    category: str  # 类别：人文古迹 / 自然山水 / 博物馆 / 城市街区 / 公园
    indoor: bool  # True 表示主要为室内游览，受天气影响小
    popularity: int  # 旅游热度 1-5，5 最热门
    best_months: frozenset[int]  # 最佳游览月份（1-12）
    suggest_hours: float  # 建议游览时长（小时）
    weather_sensitivity: str  # 天气敏感度：高 / 中 / 低
    temp_friendly: tuple[int, int]  # 适宜游览的体感温度区间（摄氏度）
    area: str  # 所在区域
    tags: tuple[str, ...] = field(default_factory=tuple)


# 太原核心景点元数据（15 个）。best_months 以华北气候与景点特性为依据。
ATTRACTIONS: tuple[Attraction, ...] = (
    Attraction(
        name="晋祠",
        category="人文古迹",
        indoor=False,
        popularity=5,
        best_months=frozenset({4, 5, 6, 9, 10}),
        suggest_hours=4.0,
        weather_sensitivity="高",
        temp_friendly=(10, 30),
        area="晋源区",
        tags=("古建", "园林", "宋代彩塑", "亲子", "必去"),
    ),
    Attraction(
        name="山西博物院",
        category="博物馆",
        indoor=True,
        popularity=5,
        best_months=frozenset(range(1, 13)),
        suggest_hours=3.5,
        weather_sensitivity="低",
        temp_friendly=(-10, 40),
        area="万柏林区",
        tags=("文物", "历史", "免费", "雨天首选", "亲子"),
    ),
    Attraction(
        name="太原古县城",
        category="城市街区",
        indoor=False,
        popularity=4,
        best_months=frozenset(range(1, 13)),
        suggest_hours=3.0,
        weather_sensitivity="中",
        temp_friendly=(0, 32),
        area="晋源区",
        tags=("古城", "夜游", "美食", "民俗", "拍照"),
    ),
    Attraction(
        name="蒙山大佛",
        category="人文古迹",
        indoor=False,
        popularity=4,
        best_months=frozenset({4, 5, 6, 7, 8, 9, 10}),
        suggest_hours=3.5,
        weather_sensitivity="高",
        temp_friendly=(12, 30),
        area="晋源区",
        tags=("摩崖大佛", "登山", "自然", "古迹"),
    ),
    Attraction(
        name="天龙山石窟",
        category="人文古迹",
        indoor=False,
        popularity=4,
        best_months=frozenset({4, 5, 6, 9, 10}),
        suggest_hours=4.0,
        weather_sensitivity="高",
        temp_friendly=(12, 28),
        area="晋源区",
        tags=("石窟", "登山", "盘山公路", "自然"),
    ),
    Attraction(
        name="双塔寺",
        category="人文古迹",
        indoor=False,
        popularity=3,
        best_months=frozenset({4, 5, 6, 9, 10}),
        suggest_hours=2.0,
        weather_sensitivity="中",
        temp_friendly=(8, 32),
        area="迎泽区",
        tags=("双塔", "明代古建", "牡丹", "太原地标"),
    ),
    Attraction(
        name="晋商博物院",
        category="博物馆",
        indoor=True,
        popularity=4,
        best_months=frozenset(range(1, 13)),
        suggest_hours=2.5,
        weather_sensitivity="低",
        temp_friendly=(-8, 38),
        area="杏花岭区",
        tags=("督军府旧址", "晋商文化", "近代建筑", "雨天可选"),
    ),
    Attraction(
        name="山西地质博物馆",
        category="博物馆",
        indoor=True,
        popularity=4,
        best_months=frozenset(range(1, 13)),
        suggest_hours=2.5,
        weather_sensitivity="低",
        temp_friendly=(-10, 40),
        area="万柏林区",
        tags=("恐龙", "矿物", "免费", "亲子", "雨天首选"),
    ),
    Attraction(
        name="纯阳宫",
        category="博物馆",
        indoor=True,
        popularity=3,
        best_months=frozenset(range(1, 13)),
        suggest_hours=1.5,
        weather_sensitivity="低",
        temp_friendly=(-5, 36),
        area="迎泽区",
        tags=("道教古建", "艺术博物馆", "市中心", "雨天可选"),
    ),
    Attraction(
        name="崇善寺",
        category="人文古迹",
        indoor=False,
        popularity=3,
        best_months=frozenset(range(1, 13)),
        suggest_hours=1.0,
        weather_sensitivity="中",
        temp_friendly=(0, 34),
        area="迎泽区",
        tags=("明代寺院", "免费", "市中心", "清幽"),
    ),
    Attraction(
        name="太山龙泉寺",
        category="自然山水",
        indoor=False,
        popularity=3,
        best_months=frozenset({4, 5, 6, 9, 10}),
        suggest_hours=3.0,
        weather_sensitivity="高",
        temp_friendly=(12, 28),
        area="晋源区",
        tags=("登山", "唐代地宫", "红叶", "自然"),
    ),
    Attraction(
        name="汾河公园",
        category="公园",
        indoor=False,
        popularity=3,
        best_months=frozenset({4, 5, 6, 7, 8, 9, 10}),
        suggest_hours=1.5,
        weather_sensitivity="高",
        temp_friendly=(12, 32),
        area="滨河沿线",
        tags=("滨河", "散步", "夜景", "免费", "骑行"),
    ),
    Attraction(
        name="迎泽公园",
        category="公园",
        indoor=False,
        popularity=3,
        best_months=frozenset({3, 4, 5, 6, 7, 8, 9, 10}),
        suggest_hours=1.5,
        weather_sensitivity="高",
        temp_friendly=(10, 32),
        area="迎泽区",
        tags=("城市公园", "免费", "亲子", "散步"),
    ),
    Attraction(
        name="食品街",
        category="城市街区",
        indoor=False,
        popularity=4,
        best_months=frozenset(range(1, 13)),
        suggest_hours=1.5,
        weather_sensitivity="中",
        temp_friendly=(0, 34),
        area="鼓楼街一带",
        tags=("美食", "小吃", "夜市", "古风街区"),
    ),
    Attraction(
        name="钟楼街",
        category="城市街区",
        indoor=False,
        popularity=4,
        best_months=frozenset(range(1, 13)),
        suggest_hours=2.0,
        weather_sensitivity="中",
        temp_friendly=(0, 34),
        area="迎泽区",
        tags=("百年商街", "购物", "美食", "夜游", "拍照"),
    ),
)


def all_attractions() -> tuple[Attraction, ...]:
    return ATTRACTIONS
