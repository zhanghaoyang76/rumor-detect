from urllib.parse import urljoin

from bs4 import BeautifulSoup

from monitoring.collectors.base import BaseCollector
from monitoring.schemas.monitoring import CollectedItem


class ThePaperCollector(BaseCollector):
    source = "thepaper"
    platform = "澎湃新闻"
    url = "https://www.thepaper.cn/"

    def parse(self, content: str) -> list[CollectedItem]:
        soup = BeautifulSoup(content, "html.parser")
        items = []
        for node in soup.select(".news_li"):
            link = node.select_one("a[href]")
            if not link or not link.get_text(strip=True):
                continue
            summary = node.select_one("p")
            publish_time = node.select_one(".time")
            items.append(CollectedItem(
                title=link.get_text(" ", strip=True),
                summary=summary.get_text(" ", strip=True) if summary else "",
                platform=self.platform,
                publish_url=urljoin(self.url, link.get("href", "")),
                publish_time=publish_time.get_text(strip=True) if publish_time else "",
                article_selector="article, .index_cententWrap__Jv8jK",
            ))
        return items
