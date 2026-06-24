import httpx
import pytest

from monitoring.schemas.monitoring import CollectedItem
from monitoring.services.article_service import ArticleService


def test_extracts_article_paragraphs_and_publish_time():
    html = """
    <article>
      <time>2026-05-19</time>
      <p>海南省气象台发布海上雷雨大风黄色预警。</p>
      <p>风力达7至9级并伴有强雷电。</p>
    </article>
    """
    result = ArticleService().parse(html, "article")
    assert "海南省气象台" in result.text
    assert result.publish_time == "2026-05-19"
    assert result.status == "success"


def test_extracts_publish_time_from_article_meta_tag():
    html = """
    <html>
      <head>
        <meta property="article:published_time" content="2026-06-23T08:30:00+08:00">
      </head>
      <body>
        <article>
          <p>未来三天局地降雨将明显增多。</p>
          <p>部分自媒体声称暴雨会连续持续一个月。</p>
        </article>
      </body>
    </html>
    """

    result = ArticleService().parse(html, "article")

    assert result.publish_time == "2026-06-23T08:30:00+08:00"


@pytest.mark.asyncio
async def test_fetch_failure_returns_title_and_summary():
    async def broken_fetcher(url):
        raise httpx.ConnectError("offline")

    item = CollectedItem(
        title="台风预警",
        summary="沿海风力增强",
        platform="测试",
        publish_url="https://example.com/1",
    )
    result = await ArticleService(fetcher=broken_fetcher).fetch(item)
    assert result.text == "台风预警\n沿海风力增强"
    assert result.status == "failed"
