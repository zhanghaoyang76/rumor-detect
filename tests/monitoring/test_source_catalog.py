from monitoring.collectors.registry import COLLECTORS
from monitoring.config.source_catalog import (
    ARTICLE_SOURCE_GROUPS,
    OFFICIAL_DOMAINS,
)


def test_catalog_covers_general_self_media_and_official_sites():
    assert {
        "general_news_articles",
        "self_media_articles",
        "official_weather_articles",
        "wechat_articles",
        "xiaohongshu_articles",
        "weibo_search_articles",
    }.issubset(ARTICLE_SOURCE_GROUPS)

    general_domains = set(ARTICLE_SOURCE_GROUPS["general_news_articles"]["domains"])
    assert {"qq.com", "sina.com.cn", "ifeng.com", "chinanews.com.cn"}.issubset(
        general_domains
    )

    self_media_domains = set(
        ARTICLE_SOURCE_GROUPS["self_media_articles"]["domains"]
    )
    assert {"toutiao.com", "baijiahao.baidu.com", "sohu.com", "163.com"}.issubset(
        self_media_domains
    )

    wechat_domains = set(ARTICLE_SOURCE_GROUPS["wechat_articles"]["domains"])
    assert {"mp.weixin.qq.com"}.issubset(wechat_domains)

    xiaohongshu_domains = set(
        ARTICLE_SOURCE_GROUPS["xiaohongshu_articles"]["domains"]
    )
    assert {"xiaohongshu.com", "xhslink.com"}.issubset(xiaohongshu_domains)

    weibo_domains = set(ARTICLE_SOURCE_GROUPS["weibo_search_articles"]["domains"])
    assert {"weibo.com", "m.weibo.cn"}.issubset(weibo_domains)

    official_domains = set(
        ARTICLE_SOURCE_GROUPS["official_weather_articles"]["domains"]
    )
    assert {"cma.gov.cn", "weather.com.cn", "piyao.org.cn"}.issubset(
        official_domains
    )


def test_registry_contains_configured_article_groups():
    assert set(ARTICLE_SOURCE_GROUPS).issubset(COLLECTORS)


def test_official_domain_catalog_marks_authoritative_sources():
    assert OFFICIAL_DOMAINS == {"www.cma.gov.cn", "m.nmc.cn"}
