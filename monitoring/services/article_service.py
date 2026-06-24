from collections.abc import Awaitable, Callable

import httpx
from bs4 import BeautifulSoup

from monitoring.config.defaults import REQUEST_HEADERS, REQUEST_TIMEOUT_SECONDS
from monitoring.schemas.monitoring import ArticleResult, CollectedItem
from monitoring.services.content_cleaning_service import clean_article_html


class ArticleService:
    def __init__(
        self,
        fetcher: Callable[[str], Awaitable[str]] | None = None,
    ):
        self.fetcher = fetcher or self._fetch_html

    async def _fetch_html(self, url: str) -> str:
        async with httpx.AsyncClient(
            timeout=REQUEST_TIMEOUT_SECONDS,
            headers=REQUEST_HEADERS,
            follow_redirects=True,
        ) as client:
            response = await client.get(url)
            response.raise_for_status()
            return response.text

    def parse(self, html: str, selector: str = "article") -> ArticleResult:
        soup = BeautifulSoup(html, "html.parser")
        selectors = [
            selector,
            "article",
            ".article-content",
            ".content",
            ".detail-content",
        ]
        container = None
        for candidate in selectors:
            if not candidate:
                continue
            container = soup.select_one(candidate)
            if container:
                break

        if not container:
            return ArticleResult("", "", "failed", "未找到正文容器")

        text = clean_article_html(html, selector)
        time_node = (
            container.select_one("time")
            or container.select_one(".date")
            or container.select_one(".time")
            or soup.select_one("time")
            or soup.select_one(".date")
            or soup.select_one(".time")
        )
        publish_time = time_node.get_text(" ", strip=True) if time_node else ""
        if not publish_time:
            meta_time = soup.select_one(
                'meta[property="article:published_time"], '
                'meta[name="publishdate"], '
                'meta[name="pubdate"], '
                'meta[name="date"], '
                'meta[itemprop="datePublished"]'
            )
            if meta_time:
                publish_time = str(meta_time.get("content", "")).strip()

        if len(text) < 20:
            return ArticleResult(text, publish_time, "failed", "正文内容过短")
        return ArticleResult(text, publish_time, "success")

    async def fetch(self, item: CollectedItem) -> ArticleResult:
        fallback = f"{item.title}\n{item.summary}".strip()
        try:
            html = await self.fetcher(item.publish_url)
            result = self.parse(html, item.article_selector)
            if result.status == "success":
                return result
            return ArticleResult(
                fallback,
                item.publish_time or result.publish_time,
                "failed",
                result.message,
            )
        except Exception as exc:
            return ArticleResult(
                fallback,
                item.publish_time,
                "failed",
                f"正文获取失败: {exc}",
            )
