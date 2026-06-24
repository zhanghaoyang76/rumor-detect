from monitoring.services.weather_relevance_service import (
    is_weather_claim,
    is_weather_content,
)


def test_accepts_weather_warning():
    text = "海南省气象台发布海上雷雨大风黄色预警，风力达7至9级"
    assert is_weather_claim(text) is True


def test_accepts_weather_science_claim():
    assert is_weather_claim("人工增雨会造成长期干旱并破坏大气层") is True


def test_accepts_self_media_rumor_style_wording():
    assert is_weather_claim("网传气象武器可以控制台风，官方一直隐瞒真相") is True


def test_rejects_health_story_using_temperature_word():
    text = "男子没开空调在高温室内工作导致肾功能受损并住院治疗"
    assert is_weather_claim(text) is False


def test_rejects_sports_story():
    assert is_weather_claim("暴雨中球队坚持比赛并获得冠军") is False


def test_broad_weather_content_accepts_normal_forecast_for_raw_pool():
    assert is_weather_content("今日天气预报，白天晴间多云，气温25摄氏度")
