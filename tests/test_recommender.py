from datetime import datetime

from src.recommend.attractions import Attraction
from src.recommend.recommender import Recommender, WeatherInfo


def _indoor() -> Attraction:
    return Attraction(
        name="测试博物馆",
        category="博物馆",
        indoor=True,
        popularity=4,
        best_months=frozenset(range(1, 13)),
        suggest_hours=2.0,
        weather_sensitivity="低",
        temp_friendly=(-10, 40),
        area="测试区",
    )


def _outdoor() -> Attraction:
    return Attraction(
        name="测试登山",
        category="自然山水",
        indoor=False,
        popularity=4,
        best_months=frozenset({4, 5, 9, 10}),
        suggest_hours=4.0,
        weather_sensitivity="高",
        temp_friendly=(12, 28),
        area="测试区",
    )


def test_rain_demotes_outdoor_and_promotes_indoor():
    attractions = (_indoor(), _outdoor())
    rec = Recommender(attractions=attractions)
    rainy = WeatherInfo(city="太原", temp_c=15, condition="小雨", success=True)

    results = rec.recommend(rainy, datetime(2026, 5, 1), top_k=2)

    # 雨天室内场馆应排在户外敏感景点之前。
    assert results[0].name == "测试博物馆"
    assert results[0].score > results[1].score
    assert "雨雪天首选" in results[0].reason


def test_clear_weather_in_season_favors_outdoor():
    attractions = (_indoor(), _outdoor())
    rec = Recommender(attractions=attractions)
    clear = WeatherInfo(city="太原", temp_c=20, condition="晴", success=True)

    results = rec.recommend(clear, datetime(2026, 5, 1), top_k=2)
    by_name = {r.name: r for r in results}

    # 晴天且在适游季节、温度舒适，户外景点拿到季节+天气+温度加分。
    assert by_name["测试登山"].score > by_name["测试博物馆"].score
    assert "当前为适游季节" in by_name["测试登山"].reason


def test_popularity_orders_when_no_weather():
    high = Attraction(
        name="高热度",
        category="人文古迹",
        indoor=True,
        popularity=5,
        best_months=frozenset(range(1, 13)),
        suggest_hours=2.0,
        weather_sensitivity="低",
        temp_friendly=(-10, 40),
        area="区",
    )
    low = Attraction(
        name="低热度",
        category="公园",
        indoor=True,
        popularity=2,
        best_months=frozenset(range(1, 13)),
        suggest_hours=1.0,
        weather_sensitivity="低",
        temp_friendly=(-10, 40),
        area="区",
    )
    rec = Recommender(attractions=(low, high))

    # 无天气数据（None）时仅按热度+季节打分，高热度在前。
    results = rec.recommend(None, datetime(2026, 5, 1), top_k=2)
    assert results[0].name == "高热度"


def test_cold_temperature_demotes_outdoor():
    rec = Recommender(attractions=(_outdoor(),))
    cold = WeatherInfo(city="太原", temp_c=-5, condition="晴", success=True)

    results = rec.recommend(cold, datetime(2026, 5, 1), top_k=1)
    assert "偏冷" in results[0].reason
