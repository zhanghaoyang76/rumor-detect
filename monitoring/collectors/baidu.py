from urllib.parse import urljoin

from bs4 import BeautifulSoup

from monitoring.collectors.base import BaseCollector
from monitoring.schemas.monitoring import CollectedItem


class BaiduCollector(BaseCollector):
    source = "baidu"
    platform = "百度热搜"
    url = "https://top.baidu.com/board?tab=realtime"

    def parse(self, content: str) -> list[CollectedItem]:
        soup = BeautifulSoup(content, "html.parser")
        items = []
        for node in soup.select(".category-wrap_iQLoo"):
            link = node.select_one("a[href]")
            title_node = node.select_one(".c-single-text-ellipsis")
            if not link or not title_node:
                continue
            summary = node.select_one(".hot-desc_1m_jR")
            items.append(CollectedItem(
                title=title_node.get_text(" ", strip=True),
                summary=summary.get_text(" ", strip=True) if summary else "",
                platform=self.platform,
                publish_url=urljoin(self.url, link.get("href", "")),
                article_selector="article, .mainContent, .content",
            ))
        return items
