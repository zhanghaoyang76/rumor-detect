import html
from urllib.parse import urlparse
from xml.etree import ElementTree

import httpx

from monitoring.config.defaults import (
    ARTICLE_SEARCH_TERMS,
    REQUEST_TIMEOUT_SECONDS,
)
from monitoring.collectors.base import CollectorError
from monitoring.schemas.monitoring import CollectedItem
from monitoring.services.risk_priority_service import prioritize_items


class PublicArticleSearchCollector:
    search_url = "https://www.bing.com/search"
    article_selector = (
        "article, .article-content, .article, .content, "
        ".main-content, .post-content, #content"
    )

    def __init__(
        self,
        *,
        source: str,
        platform: str,
        domains: tuple[str, ...],
        max_items: int = 40,
        max_queries: int = 24,
    ):
        self.source = source
        self.platform = platform
        self.domains = domains
        self.max_items = max_items
        self.max_queries = max_queries

    def build_queries(self) -> list[str]:
        queries = []
        term_index = 0
        while len(queries) < self.max_queries:
            added = False
            for domain in self.domains:
                if len(queries) >= self.max_queries:
                    break
                search_term = ARTICLE_SEARCH_TERMS[
                    term_index % len(ARTICLE_SEARCH_TERMS)
                ]
                queries.append(f'site:{domain} "{search_term}"')
                term_index += 1
                added = True
            if not added:
                break
        return queries

    def _matches_domain(self, url: str) -> bool:
        host = urlparse(url).netloc.lower()
        return any(host == domain or host.endswith(f".{domain}") for domain in self.domains)

    def parse(self, content: str) -> list[CollectedItem]:
        root = ElementTree.fromstring(content)
        items = []
        for node in root.findall(".//item"):
            title = html.unescape(node.findtext("title", "")).strip()
            url = html.unescape(node.findtext("link", "")).strip()
            if not title or not url or not self._matches_domain(url):
                continue
            summary = html.unescape(node.findtext("description", "")).strip()
            publish_time = node.findtext("pubDate", "").strip()
            items.append(
                CollectedItem(
                    title=title,
                    summary=summary,
                    platform=self.platform,
                    publish_url=url,
                    publish_time=publish_time,
                    article_selector=self.article_selector,
                )
            )
        return items

    async def collect(self) -> list[CollectedItem]:
        collected = []
        seen_urls = set()
        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 Chrome/126.0 Safari/537.36"
            )
        }
        try:
            async with httpx.AsyncClient(
                timeout=REQUEST_TIMEOUT_SECONDS,
                headers=headers,
                follow_redirects=True,
            ) as client:
                for query in self.build_queries():
                    response = await client.get(
                        self.search_url,
                        params={
                            "q": query,
                            "format": "rss",
                            "count": "20",
                            "setlang": "zh-hans",
                            "cc": "CN",
                        },
                    )
                    response.raise_for_status()
                    for item in self.parse(response.text):
                        if item.publish_url in seen_urls:
                            continue
                        seen_urls.add(item.publish_url)
                        collected.append(item)
                    if len(collected) >= self.max_items:
                        break
        except (httpx.HTTPError, ElementTree.ParseError, ValueError) as exc:
            raise CollectorError(f"{self.platform}采集失败: {exc}") from exc

        return prioritize_items(collected)[: self.max_items]
