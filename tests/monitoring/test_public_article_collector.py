from pathlib import Path

from monitoring.collectors.public_articles import PublicArticleSearchCollector
from monitoring.config.defaults import ARTICLE_SEARCH_TERMS, DEFAULT_SOURCES
from monitoring.services.risk_priority_service import prioritize_items


FIXTURE = (
    Path(__file__).parents[1]
    / "fixtures"
    / "monitoring"
    / "public_article_search.xml"
)


def test_public_article_search_parses_only_target_platform_results():
    collector = PublicArticleSearchCollector(
        source="toutiao_articles",
        platform="今日头条文章",
        domains=("toutiao.com",),
    )

    items = collector.parse(FIXTURE.read_text(encoding="utf-8"))

    assert len(items) == 1
    assert items[0].platform == "今日头条文章"
    assert items[0].publish_url == "https://www.toutiao.com/article/1234567890/"
    assert "人工增雨" in items[0].title


def test_high_risk_wording_is_processed_before_normal_weather_news():
    collector = PublicArticleSearchCollector(
        source="toutiao_articles",
        platform="今日头条文章",
        domains=("toutiao.com",),
    )
    risky = collector.parse(FIXTURE.read_text(encoding="utf-8"))[0]
    normal = type(risky)(
        title="今日天气预报发布",
        summary="气象台预计局地有阵雨",
        platform="测试",
        publish_url="https://example.com/normal",
    )

    ordered = prioritize_items([normal, risky])

    assert ordered[0] is risky


def test_article_search_terms_cover_broad_weather_topics():
    assert "降雨" in ARTICLE_SEARCH_TERMS
    assert "升温" in ARTICLE_SEARCH_TERMS
    assert "降温" in ARTICLE_SEARCH_TERMS
    assert "台风路径" in ARTICLE_SEARCH_TERMS
    assert "天气预报" in ARTICLE_SEARCH_TERMS


def test_group_collector_builds_bounded_queries_across_domains():
    collector = PublicArticleSearchCollector(
        source="general_news_articles",
        platform="综合新闻文章",
        domains=("qq.com", "sina.com.cn", "ifeng.com"),
        max_queries=5,
    )

    queries = collector.build_queries()

    assert len(queries) == 5
    assert any("site:qq.com" in query for query in queries)
    assert any("site:sina.com.cn" in query for query in queries)
    assert any("site:ifeng.com" in query for query in queries)


def test_article_search_terms_include_social_rumor_queries():
    assert "人工增雨 谣言" in ARTICLE_SEARCH_TERMS
    assert "网传 气象" in ARTICLE_SEARCH_TERMS
    assert "气象武器" in ARTICLE_SEARCH_TERMS
    assert "小红书 天气 谣言" in ARTICLE_SEARCH_TERMS
    assert "微信公众号 气象 谣言" in ARTICLE_SEARCH_TERMS


def test_default_sources_include_public_social_article_fallbacks():
    assert "wechat_articles" in DEFAULT_SOURCES
    assert "xiaohongshu_articles" in DEFAULT_SOURCES
    assert "weibo_search_articles" in DEFAULT_SOURCES
