from pathlib import Path

import pytest

from monitoring.collectors.registry import COLLECTORS


FIXTURE_DIR = Path(__file__).parents[1] / "fixtures" / "monitoring"


@pytest.mark.parametrize(
    ("source", "expected_platform", "expected_selector"),
    [
        ("baidu", "百度热搜", "article, .mainContent, .content"),
        ("toutiao", "今日头条", "article, .article-content"),
        ("thepaper", "澎湃新闻", "article, .index_cententWrap__Jv8jK"),
        ("cma", "中国气象局", "article, .article-content, .TRS_Editor"),
        ("weather_cn", "中国天气网", "article, .articleBody, .content"),
    ],
)
def test_each_collector_parses_saved_html(
    source,
    expected_platform,
    expected_selector,
):
    content = (FIXTURE_DIR / f"{source}.html").read_text(encoding="utf-8")
    items = COLLECTORS[source].parse(content)
    assert len(items) >= 1
    assert items[0].platform == expected_platform
    assert items[0].title
    assert items[0].publish_url.startswith("http")
    assert items[0].article_selector == expected_selector


def test_registry_includes_public_self_media_article_sources():
    assert "toutiao_articles" in COLLECTORS
    assert "baijiahao_articles" in COLLECTORS
    assert "sohu_articles" in COLLECTORS
    assert "netease_articles" in COLLECTORS
    assert "weibo_public" in COLLECTORS
