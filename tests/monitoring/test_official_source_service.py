from monitoring.services.official_source_service import find_official_url


def test_detects_authoritative_publish_url():
    assert (
        find_official_url("https://www.cma.gov.cn/article/123", "")
        == "https://www.cma.gov.cn/article/123"
    )
    assert (
        find_official_url("https://m.nmc.cn/publish/forecast.html", "")
        == "https://m.nmc.cn/publish/forecast.html"
    )


def test_detects_only_configured_authoritative_link_inside_article_text():
    text = "原文参考：https://m.nmc.cn/publish/weather.html"
    assert find_official_url("https://example.com/post", text).startswith(
        "https://m.nmc.cn/"
    )


def test_other_news_and_official_sites_still_require_doubao():
    assert find_official_url("https://www.xinhuanet.com/weather.html", "") == ""
    assert find_official_url("https://www.weather.com.cn/news/1.shtml", "") == ""
    assert find_official_url("https://www.piyao.org.cn/weather.html", "") == ""
    assert find_official_url("https://cma.gov.cn/article/123", "") == ""
