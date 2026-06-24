from monitoring.services.claim_excerpt_service import extract_weather_claim


def test_extracts_weather_rumor_sentences_instead_of_unrelated_article_text():
    text = (
        "作者介绍了当地历史和旅游景点。"
        "网传人工增雨会破坏大气层并导致长期干旱。"
        "文章还称这种影响会持续几十年，千万不要相信专家。"
        "最后介绍了广告合作方式。"
    )

    excerpt = extract_weather_claim("人工增雨真相", text)

    assert "人工增雨会破坏大气层" in excerpt
    assert "几十年" in excerpt
    assert "旅游景点" not in excerpt
    assert "广告合作" not in excerpt


def test_excerpt_contains_at_most_two_sentences_and_150_characters():
    text = (
        "台风即将登陆并造成毁灭性灾害。"
        "网传这是气象武器控制天气的结果。"
        "据说暴雨还会连续持续一个月。"
    )

    excerpt = extract_weather_claim("台风谣言", text, max_sentences=2, max_chars=150)

    assert len(excerpt) <= 150
    assert sum(excerpt.count(mark) for mark in "。！？") <= 2


def test_excerpt_drops_navigation_noise_and_incomplete_fragments():
    text = (
        "审图号：GS（2021）6952号 历史列表 卫星 雷达 风场 测距 "
        "超强台风(Super TY) 强台风(STY) 台风(TY)。"
        "受副热带高压影响，"
    )

    assert extract_weather_claim("台风路径", text) == ""
